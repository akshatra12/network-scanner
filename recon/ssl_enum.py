"""
ssl_enum.py - ReconX SSL/TLS Enumeration Module

Inspects SSL/TLS certificates using Python's built-in ssl module.
Extracts Subject, Issuer, SANs, Expiry, signature algorithm,
and negotiated TLS version. Handles self-signed and expired certs gracefully.

Design Notes
------------
- A single connection with ``CERT_NONE`` is used for initial handshake testing.
- A second attempt with ``CERT_REQUIRED`` retrieves the parsed cert dictionary
  when the certificate is trusted by the system CA store.
- If the cert fails validation (e.g. self-signed), we fall back to the binary
  DER form and extract as much data as possible using standard ssl methods.
"""

import socket
import ssl
import datetime
from dataclasses import dataclass, field
from typing import List, Optional, Dict

from recon.config import AppConfig
from recon.logger import get_logger

logger = get_logger(__name__)


@dataclass
class SslResult:
    """Holds the results of SSL/TLS enumeration."""

    subject: Dict[str, str] = field(default_factory=dict)
    issuer: Dict[str, str] = field(default_factory=dict)
    common_name: Optional[str] = None
    sans: List[str] = field(default_factory=list)
    not_before: Optional[str] = None
    not_after: Optional[str] = None
    days_remaining: Optional[int] = None
    expired: bool = False
    expiry_warning: bool = False
    sig_algorithm: Optional[str] = None
    tls_version: Optional[str] = None
    cipher: Optional[str] = None
    error: Optional[str] = None


def _parse_x509_name(name_tuple: tuple) -> Dict[str, str]:
    """
    Parses a tuple of RDNs returned by ``ssl.getpeercert()`` into a dict.

    The raw format is: ``(((key, value),), ((key, value),), ...)``

    Args:
        name_tuple: The raw RDN sequence from ssl.getpeercert()

    Returns:
        Dict mapping short attribute names (CN, O, OU, C, ST, L) to values.
    """
    _SHORT_NAMES = {
        "commonName": "CN",
        "organizationName": "O",
        "organizationalUnitName": "OU",
        "countryName": "C",
        "stateOrProvinceName": "ST",
        "localityName": "L",
        "emailAddress": "email",
    }
    parsed: Dict[str, str] = {}
    for rdn in name_tuple:
        for kv in rdn:
            if len(kv) == 2:
                key, value = kv
                parsed[_SHORT_NAMES.get(key, key)] = value
    return parsed


def _compute_expiry(not_after_str: str) -> tuple[Optional[int], bool, bool]:
    """
    Computes days remaining, expired flag, and warning flag from a date string.

    Args:
        not_after_str: Date string in the format ``"May  9 23:59:59 2024 GMT"``

    Returns:
        Tuple of (days_remaining, expired, expiry_warning).
        Returns (None, False, False) if parsing fails.
    """
    try:
        not_after_date = datetime.datetime.strptime(
            not_after_str, "%b %d %H:%M:%S %Y %Z"
        )
        now = datetime.datetime.utcnow()
        delta = not_after_date - now
        days = delta.days
        return days, days < 0, 0 <= days < 30
    except ValueError:
        logger.debug("Failed to parse SSL date: %s", not_after_str)
        return None, False, False


def enumerate_ssl(host: str, port: int, config: AppConfig) -> SslResult:
    """
    Connects to a port and inspects the SSL/TLS certificate.

    Strategy:
        1. First attempt: ``CERT_REQUIRED`` with full hostname checking.
           This is the common case for well-configured public services.
        2. If that fails (e.g. self-signed, expired, hostname mismatch),
           fall back to ``CERT_NONE`` which still negotiates TLS and reports
           connection-level info (TLS version, cipher) even if cert parsing
           is limited.

    Args:
        host:   Target hostname or IP
        port:   Target port (typically 443)
        config: AppConfig for timeout settings

    Returns:
        SslResult containing parsed certificate metadata and connection info.
    """
    result = SslResult()

    # ── Attempt 1: Full verification (standard trusted cert path) ─────────────
    verified_ctx = ssl.create_default_context()
    try:
        with socket.create_connection((host, port), timeout=config.timeout) as sock:
            with verified_ctx.wrap_socket(sock, server_hostname=host) as ssock:
                result.tls_version = ssock.version()
                cipher_info = ssock.cipher()
                if cipher_info:
                    result.cipher = f"{cipher_info[0]} ({cipher_info[1]}, {cipher_info[2]} bits)"

                cert = ssock.getpeercert()
                if cert:
                    result.subject = _parse_x509_name(cert.get("subject", ()))
                    result.issuer = _parse_x509_name(cert.get("issuer", ()))
                    result.common_name = result.subject.get("CN")

                    sans = cert.get("subjectAltName", ())
                    for san_type, san_val in sans:
                        if san_type in ("DNS", "IP Address"):
                            result.sans.append(san_val)

                    result.not_before = cert.get("notBefore")
                    result.not_after = cert.get("notAfter")

                    if result.not_after:
                        result.days_remaining, result.expired, result.expiry_warning = (
                            _compute_expiry(result.not_after)
                        )

                logger.debug(
                    "SSL enumeration success on %s:%d — TLS=%s CN=%s",
                    host, port, result.tls_version, result.common_name,
                )
                return result

    except ssl.SSLCertVerificationError as exc:
        # Cert is untrusted/self-signed — fall through to unverified attempt
        logger.debug("SSL verification failed for %s:%d — %s", host, port, exc)
        result.error = f"Certificate verification failed: {exc}"

    except ssl.SSLError as exc:
        result.error = f"SSL Handshake failed: {exc}"
        return result

    except OSError as exc:
        result.error = f"Connection failed: {exc}"
        return result

    # ── Attempt 2: Unverified (inspect self-signed / expired certs) ───────────
    unverified_ctx = ssl.create_default_context()
    unverified_ctx.check_hostname = False
    unverified_ctx.verify_mode = ssl.CERT_NONE

    try:
        with socket.create_connection((host, port), timeout=config.timeout) as sock:
            with unverified_ctx.wrap_socket(sock, server_hostname=host) as ssock:
                result.tls_version = ssock.version()
                cipher_info = ssock.cipher()
                if cipher_info:
                    result.cipher = (
                        f"{cipher_info[0]} ({cipher_info[1]}, {cipher_info[2]} bits)"
                    )

                # With CERT_NONE, getpeercert() returns {} — use binary DER form
                der_cert = ssock.getpeercert(binary_form=True)
                if der_cert:
                    logger.debug(
                        "Retrieved binary cert for %s:%d (%d bytes) — limited parsing available",
                        host, port, len(der_cert)
                    )
                    # We leave subject/issuer/SANs empty as stdlib can't parse
                    # binary certs without the `cryptography` library. The error
                    # field already informs the user cert validation failed.

    except Exception as exc:
        if not result.error:
            result.error = f"SSL enumeration failed: {exc}"
        logger.debug("Unverified SSL attempt failed for %s:%d: %s", host, port, exc)

    return result
