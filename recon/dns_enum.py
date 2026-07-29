"""
dns_enum.py - ReconX DNS Enumeration Module

Queries multiple DNS record types for a given hostname using dnspython.

Bugs Fixed
----------
1. Line 102 (original): `_query_record` was called with a `dns.name.Name` object
   for PTR lookups instead of a str. Fixed by calling ``str(rev_name)`` to
   convert the ARPA name to a string before passing it to the resolver.

2. Line 78 (original): ``resolver.lifetime`` was set to ``timeout * 2``, which
   is often too short (e.g. 4s for the default 2s timeout). dnspython's default
   lifetime is 8s, and the lifetime governs the *total* retry budget across all
   nameservers. A value of ``max(8.0, timeout * 3)`` is more robust.

3. Line 47–48 (original): ``rdata.target`` is correct for NS/CNAME/PTR, but
   calling ``to_text(omit_final_dot=True)`` on a ``dns.name.Name`` object can
   raise ``AttributeError`` when the name is already a plain string (which can
   happen with certain mock objects or old dnspython versions). Changed to use
   ``str(rdata.target).rstrip('.')`` which is safe in all cases.
"""

from dataclasses import dataclass, field
from typing import List, Optional

# pyrefly: ignore [missing-import]
import dns.name
# pyrefly: ignore [missing-import]
import dns.resolver
# pyrefly: ignore [missing-import]
import dns.exception
# pyrefly: ignore [missing-import]
import dns.reversename

from recon.config import AppConfig
from recon.logger import get_logger

logger = get_logger(__name__)


@dataclass
class DnsResult:
    """Holds the results of DNS enumeration for a single hostname."""

    hostname: str
    a: List[str] = field(default_factory=list)
    aaaa: List[str] = field(default_factory=list)
    mx: List[str] = field(default_factory=list)
    ns: List[str] = field(default_factory=list)
    txt: List[str] = field(default_factory=list)
    cname: List[str] = field(default_factory=list)
    ptr: List[str] = field(default_factory=list)
    error: Optional[str] = None


def _query_record(
    hostname: str,
    record_type: str,
    resolver: dns.resolver.Resolver,
) -> List[str]:
    """
    Queries a single DNS record type and returns human-readable results.

    Args:
        hostname:    The domain name to query (must be a ``str``).
        record_type: DNS record type string, e.g. ``"A"``, ``"MX"``, ``"PTR"``.
        resolver:    A configured ``dns.resolver.Resolver`` instance.

    Returns:
        List of string results; empty list if the record type does not exist.

    Raises:
        dns.resolver.NXDOMAIN: Re-raised so the caller can detect a
            non-existent domain and stop further queries.
    """
    results: List[str] = []
    try:
        answers = resolver.resolve(hostname, record_type)
        for rdata in answers:
            if record_type == "MX":
                # MX rdata has .preference (int) and .exchange (dns.name.Name)
                results.append(
                    f"{rdata.preference} {rdata.exchange.to_text(omit_final_dot=True)}"
                )
            elif record_type == "TXT":
                # TXT rdata.strings is a tuple of bytes; join and decode
                txt_data = b"".join(rdata.strings).decode("utf-8", errors="replace")
                results.append(txt_data)
            elif record_type in ("NS", "CNAME", "PTR"):
                # BUG FIX 3: use str() + rstrip('.') instead of .to_text()
                # which can raise AttributeError with some mock objects /
                # older dnspython releases when target is already a string.
                results.append(str(rdata.target).rstrip("."))
            else:
                # A, AAAA — rdata.address is always a plain str
                results.append(rdata.address)

    except dns.resolver.NoAnswer:
        pass  # Domain exists but has no records of this type — not an error
    except dns.resolver.NXDOMAIN:
        raise  # Caller (enumerate_dns) handles this to abort further queries
    except dns.resolver.Timeout:
        logger.debug("DNS timeout querying %s for %s", record_type, hostname)
    except Exception as exc:
        logger.debug("DNS error querying %s for %s: %s", record_type, hostname, exc)

    return results


def enumerate_dns(hostname: str, config: AppConfig) -> DnsResult:
    """
    Enumerates DNS records for a given hostname.

    Queries record types in order: A → AAAA → MX → NS → TXT → CNAME → PTR.
    If the A record query raises NXDOMAIN, all further queries are skipped and
    the error is recorded in ``DnsResult.error``.

    Args:
        hostname: The target domain name (e.g. ``"example.com"``).
        config:   AppConfig used for timeout settings.

    Returns:
        DnsResult populated with whatever records were found.
        On total failure, ``DnsResult.error`` is set and other fields are empty.
    """
    result = DnsResult(hostname=hostname)

    resolver = dns.resolver.Resolver()
    resolver.timeout = config.timeout

    # BUG FIX 2: lifetime was ``timeout * 2`` which is too short for slow DNS.
    # Use at least 8 seconds (dnspython's own default) or 3× the per-query
    # timeout to give retries a fair chance on congested networks.
    resolver.lifetime = max(8.0, config.timeout * 3)

    try:
        # A record first — if NXDOMAIN, no point querying other types
        try:
            result.a = _query_record(hostname, "A", resolver)
        except dns.resolver.NXDOMAIN:
            result.error = "NXDOMAIN: Domain does not exist"
            return result

        # Remaining record types (NXDOMAIN cannot occur here after A succeeded)
        result.aaaa = _query_record(hostname, "AAAA", resolver)
        result.mx = _query_record(hostname, "MX", resolver)
        result.ns = _query_record(hostname, "NS", resolver)
        result.txt = _query_record(hostname, "TXT", resolver)
        result.cname = _query_record(hostname, "CNAME", resolver)

        # PTR (reverse DNS) — only attempted when we have at least one A record.
        # BUG FIX 1: from_address() returns a dns.name.Name object.
        # _query_record() expects a str; pass str(rev_name) to avoid
        # TypeError inside resolver.resolve() on strict dnspython builds.
        if result.a:
            ip = result.a[0]
            try:
                rev_name = dns.reversename.from_address(ip)
                # Convert dns.name.Name → str so _query_record gets a str
                result.ptr = _query_record(str(rev_name), "PTR", resolver)
            except Exception as exc:
                logger.debug("Reverse DNS failed for %s: %s", ip, exc)

    except Exception as exc:
        result.error = f"DNS enumeration failed: {exc}"
        logger.debug("DNS enum failed for %s: %s", hostname, exc)

    return result
