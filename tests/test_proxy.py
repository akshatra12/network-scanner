"""
test_proxy.py - Unit tests for recon.proxy

Tests cover:
    - Parsing valid HTTP/HTTPS/SOCKS4/SOCKS5 proxy URLs
    - Rejecting unsupported schemes
    - Rejecting empty proxy URLs
    - build_session() with and without a proxy config
    - ProxyConfig dataclass fields
"""

import pytest
import requests

from recon.exceptions import ProxyError
from recon.proxy import ProxyConfig, build_session, parse_proxy_url


# ──────────────────────────────────────────────────────────────────────────────
# parse_proxy_url
# ──────────────────────────────────────────────────────────────────────────────

class TestParseProxyUrl:
    """Tests for parse_proxy_url()."""

    def test_http_proxy(self):
        cfg = parse_proxy_url("http://127.0.0.1:8080")
        assert cfg.scheme == "http"
        assert cfg.url == "http://127.0.0.1:8080"

    def test_https_proxy_classified_as_http(self):
        """HTTPS proxy URLs use the same scheme class as HTTP."""
        cfg = parse_proxy_url("https://proxy.example.com:8080")
        assert cfg.scheme == "http"

    def test_socks4_proxy(self):
        cfg = parse_proxy_url("socks4://127.0.0.1:1080")
        assert cfg.scheme == "socks4"

    def test_socks5_proxy(self):
        cfg = parse_proxy_url("socks5://127.0.0.1:9050")
        assert cfg.scheme == "socks5"

    def test_socks5h_proxy(self):
        """socks5h:// (remote DNS resolution) should be classified as socks5."""
        cfg = parse_proxy_url("socks5h://127.0.0.1:9050")
        assert cfg.scheme == "socks5"

    def test_url_preserved(self):
        """The original URL string should be stored unchanged."""
        url = "socks5://tor-proxy.internal:9050"
        cfg = parse_proxy_url(url)
        assert cfg.url == url

    def test_empty_url_raises_proxy_error(self):
        with pytest.raises(ProxyError, match="empty"):
            parse_proxy_url("")

    def test_unsupported_scheme_raises_proxy_error(self):
        with pytest.raises(ProxyError, match="Unsupported"):
            parse_proxy_url("ftp://127.0.0.1:21")

    def test_no_scheme_raises_proxy_error(self):
        with pytest.raises(ProxyError):
            parse_proxy_url("127.0.0.1:8080")

    def test_case_insensitive_scheme_matching(self):
        """Scheme matching should be case-insensitive."""
        cfg = parse_proxy_url("HTTP://127.0.0.1:8080")
        assert cfg.scheme == "http"


# ──────────────────────────────────────────────────────────────────────────────
# build_session
# ──────────────────────────────────────────────────────────────────────────────

class TestBuildSession:
    """Tests for build_session()."""

    def test_returns_requests_session(self):
        session = build_session()
        assert isinstance(session, requests.Session)

    def test_no_proxy_session_has_no_proxies(self):
        session = build_session(None)
        assert session.proxies == {}

    def test_http_proxy_configured_in_session(self):
        cfg = ProxyConfig(url="http://127.0.0.1:8080", scheme="http")
        session = build_session(cfg)
        assert session.proxies.get("http") == "http://127.0.0.1:8080"
        assert session.proxies.get("https") == "http://127.0.0.1:8080"

    def test_socks5_proxy_configured_in_session(self):
        cfg = ProxyConfig(url="socks5://127.0.0.1:9050", scheme="socks5")
        session = build_session(cfg)
        assert "socks5" in session.proxies.get("http", "")
        assert "socks5" in session.proxies.get("https", "")

    def test_session_is_independent_instance(self):
        """Each call to build_session should return a different object."""
        s1 = build_session()
        s2 = build_session()
        assert s1 is not s2


# ──────────────────────────────────────────────────────────────────────────────
# ProxyConfig dataclass
# ──────────────────────────────────────────────────────────────────────────────

class TestProxyConfig:
    """Validates ProxyConfig dataclass behaviour."""

    def test_fields_stored_correctly(self):
        cfg = ProxyConfig(url="http://1.2.3.4:3128", scheme="http")
        assert cfg.url == "http://1.2.3.4:3128"
        assert cfg.scheme == "http"

    def test_equality(self):
        a = ProxyConfig(url="socks5://x:9050", scheme="socks5")
        b = ProxyConfig(url="socks5://x:9050", scheme="socks5")
        assert a == b


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
