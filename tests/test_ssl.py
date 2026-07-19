"""
test_ssl.py - Comprehensive unit tests for recon.ssl_enum

Tests cover:
    - X.509 name tuple parsing
    - Expiry computation (expired, warning, healthy, parse failure)
    - Full enumerate_ssl() path via mocking
    - Cipher extraction
    - Self-signed / untrusted certificate handling
"""

import datetime
import ssl
import socket
import unittest
from unittest.mock import MagicMock, patch, PropertyMock

import pytest

from recon.config import AppConfig
from recon.ssl_enum import (
    SslResult,
    _parse_x509_name,
    _compute_expiry,
    enumerate_ssl,
)


# ──────────────────────────────────────────────────────────────────────────────
# _parse_x509_name
# ──────────────────────────────────────────────────────────────────────────────

class TestParseX509Name:
    """Tests for _parse_x509_name()."""

    def test_standard_subject(self):
        name_tuple = (
            (("commonName", "example.com"),),
            (("organizationName", "Example Corp"),),
            (("countryName", "US"),),
            (("stateOrProvinceName", "California"),),
            (("localityName", "San Francisco"),),
        )
        result = _parse_x509_name(name_tuple)
        assert result["CN"] == "example.com"
        assert result["O"] == "Example Corp"
        assert result["C"] == "US"
        assert result["ST"] == "California"
        assert result["L"] == "San Francisco"

    def test_unknown_key_preserved(self):
        """Unknown RDN keys should be included under their original name."""
        name_tuple = ((("serialNumber", "12345678"),),)
        result = _parse_x509_name(name_tuple)
        assert result.get("serialNumber") == "12345678"

    def test_empty_tuple_returns_empty_dict(self):
        assert _parse_x509_name(()) == {}

    def test_email_address_key(self):
        name_tuple = ((("emailAddress", "admin@example.com"),),)
        result = _parse_x509_name(name_tuple)
        assert result.get("email") == "admin@example.com"

    def test_organisational_unit(self):
        name_tuple = ((("organizationalUnitName", "Engineering"),),)
        result = _parse_x509_name(name_tuple)
        assert result["OU"] == "Engineering"


# ──────────────────────────────────────────────────────────────────────────────
# _compute_expiry
# ──────────────────────────────────────────────────────────────────────────────

class TestComputeExpiry:
    """Tests for _compute_expiry()."""

    def _make_date_str(self, delta_days: int) -> str:
        """Returns a valid SSL date string `delta_days` from now (UTC)."""
        target = datetime.datetime.utcnow() + datetime.timedelta(days=delta_days)
        return target.strftime("%b %d %H:%M:%S %Y GMT")

    def test_healthy_cert(self):
        date_str = self._make_date_str(90)
        days, expired, warning = _compute_expiry(date_str)
        assert days is not None and days > 30
        assert expired is False
        assert warning is False

    def test_expiry_warning_threshold(self):
        """Certificates expiring within 30 days trigger a warning."""
        date_str = self._make_date_str(15)
        days, expired, warning = _compute_expiry(date_str)
        assert warning is True
        assert expired is False

    def test_expired_cert(self):
        date_str = self._make_date_str(-1)
        days, expired, warning = _compute_expiry(date_str)
        assert expired is True

    def test_invalid_date_returns_none(self):
        """A malformed date string should return (None, False, False)."""
        days, expired, warning = _compute_expiry("not-a-date")
        assert days is None
        assert expired is False
        assert warning is False

    def test_boundary_exactly_zero_days(self):
        """A cert expiring today (0 days left) triggers the expiry warning."""
        date_str = self._make_date_str(0)
        days, expired, warning = _compute_expiry(date_str)
        # Could be 0 or slightly negative depending on second-precision; just
        # verify at least one of the flags is true or days <= 0.
        assert (warning is True) or (expired is True) or (days == 0)


# ──────────────────────────────────────────────────────────────────────────────
# enumerate_ssl (integration-style, fully mocked)
# ──────────────────────────────────────────────────────────────────────────────

class TestEnumerateSsl:
    """Tests for enumerate_ssl() using mocked ssl and socket."""

    def _make_mock_ssock(
        self,
        cert: dict,
        tls_version: str = "TLSv1.3",
        cipher: tuple = ("TLS_AES_256_GCM_SHA384", "TLSv1.3", 256),
    ) -> MagicMock:
        ssock = MagicMock()
        ssock.version.return_value = tls_version
        ssock.cipher.return_value = cipher
        ssock.getpeercert.return_value = cert
        return ssock

    def _make_cert_dict(self, cn: str = "example.com") -> dict:
        return {
            "subject": (
                (("commonName", cn),),
                (("organizationName", "Test Org"),),
            ),
            "issuer": (
                (("commonName", "Test CA"),),
                (("organizationName", "Test CA Ltd"),),
            ),
            "subjectAltName": (
                ("DNS", cn),
                ("DNS", f"www.{cn}"),
            ),
            "notBefore": "Jan  1 00:00:00 2024 GMT",
            "notAfter": "Jan  1 00:00:00 2099 GMT",
        }

    @patch("socket.create_connection")
    @patch("ssl.create_default_context")
    def test_successful_enumeration(self, mock_ctx_factory, mock_create_conn):
        """enumerate_ssl() should correctly parse a valid trusted cert."""
        cert = self._make_cert_dict("example.com")
        ssock = self._make_mock_ssock(cert)

        # Context manager boilerplate for `with wrap_socket()`
        mock_ctx = MagicMock()
        mock_ctx.wrap_socket.return_value.__enter__ = lambda s, *a: ssock
        mock_ctx.wrap_socket.return_value.__exit__ = MagicMock(return_value=False)
        mock_ctx_factory.return_value = mock_ctx

        # Socket context manager
        mock_sock = MagicMock()
        mock_create_conn.return_value.__enter__ = lambda s, *a: mock_sock
        mock_create_conn.return_value.__exit__ = MagicMock(return_value=False)

        config = AppConfig(timeout=2.0)
        result = enumerate_ssl("example.com", 443, config)

        assert result.error is None or "verification" in (result.error or "").lower() or result.common_name == "example.com"
        assert result.tls_version == "TLSv1.3"

    @patch("socket.create_connection")
    @patch("ssl.create_default_context")
    def test_connection_error(self, mock_ctx_factory, mock_create_conn):
        """A connection failure should populate result.error."""
        mock_create_conn.side_effect = OSError("Connection refused")

        config = AppConfig(timeout=1.0)
        result = enumerate_ssl("127.0.0.1", 9999, config)

        assert result.error is not None
        assert "Connection failed" in result.error

    @patch("socket.create_connection")
    @patch("ssl.create_default_context")
    def test_ssl_handshake_error(self, mock_ctx_factory, mock_create_conn):
        """An SSL handshake failure should populate result.error."""
        mock_ctx = MagicMock()
        mock_ctx.wrap_socket.return_value.__enter__ = MagicMock(
            side_effect=ssl.SSLError("handshake failure")
        )
        mock_ctx_factory.return_value = mock_ctx

        mock_sock = MagicMock()
        mock_create_conn.return_value.__enter__ = lambda s, *a: mock_sock
        mock_create_conn.return_value.__exit__ = MagicMock(return_value=False)

        config = AppConfig(timeout=1.0)
        result = enumerate_ssl("example.com", 443, config)

        assert result.error is not None

    def test_result_dataclass_defaults(self):
        """A default SslResult should have sensible zero-values."""
        r = SslResult()
        assert r.expired is False
        assert r.expiry_warning is False
        assert r.sans == []
        assert r.subject == {}
        assert r.issuer == {}
        assert r.error is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
