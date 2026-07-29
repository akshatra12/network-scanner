"""
tests/unit/test_utils.py — Unit tests for recon/utils.py

Tests cover:
  - is_valid_ip(): valid/invalid IPv4
  - is_hostname(): hostname vs IP detection
  - parse_port_arg(): single port, range, comma-separated, mixed, edge cases
  - elapsed_str(): sub-second, seconds, minutes formatting
"""

import pytest
from recon.utils import is_valid_ip, is_hostname, parse_port_arg, elapsed_str


# ── is_valid_ip ───────────────────────────────────────────────────────────────

class TestIsValidIp:
    def test_valid_loopback(self):
        assert is_valid_ip("127.0.0.1") is True

    def test_valid_private(self):
        assert is_valid_ip("192.168.1.100") is True

    def test_valid_broadcast(self):
        assert is_valid_ip("255.255.255.255") is True

    def test_valid_zeros(self):
        assert is_valid_ip("0.0.0.0") is True

    def test_invalid_hostname(self):
        assert is_valid_ip("example.com") is False

    def test_invalid_empty(self):
        assert is_valid_ip("") is False

    def test_invalid_partial(self):
        assert is_valid_ip("192.168") is False

    def test_invalid_out_of_range(self):
        assert is_valid_ip("999.999.999.999") is False

    def test_invalid_letters(self):
        assert is_valid_ip("abc.def.ghi.jkl") is False

    def test_invalid_five_octets(self):
        assert is_valid_ip("1.2.3.4.5") is False


# ── is_hostname ───────────────────────────────────────────────────────────────

class TestIsHostname:
    def test_ip_returns_false(self):
        assert is_hostname("127.0.0.1") is False

    def test_hostname_returns_true(self):
        assert is_hostname("example.com") is True

    def test_localhost_returns_true(self):
        assert is_hostname("localhost") is True

    def test_subdomain_returns_true(self):
        assert is_hostname("scan.target.internal") is True


# ── parse_port_arg ────────────────────────────────────────────────────────────

class TestParsePortArg:
    def test_single_port(self):
        assert parse_port_arg("80") == [80]

    def test_comma_separated(self):
        assert parse_port_arg("22,80,443") == [22, 80, 443]

    def test_range(self):
        assert parse_port_arg("20-25") == [20, 21, 22, 23, 24, 25]

    def test_mixed_range_and_single(self):
        result = parse_port_arg("22,80,8080-8082")
        assert result == [22, 80, 8080, 8081, 8082]

    def test_result_is_sorted(self):
        result = parse_port_arg("443,80,22")
        assert result == sorted(result)

    def test_duplicates_deduplicated(self):
        result = parse_port_arg("80,80,80")
        assert result.count(80) == 1

    def test_port_1(self):
        assert parse_port_arg("1") == [1]

    def test_port_65535(self):
        assert parse_port_arg("65535") == [65535]

    def test_port_0_ignored(self):
        # Port 0 is invalid (below 1)
        assert 0 not in parse_port_arg("0")

    def test_port_65536_ignored(self):
        # Port 65536 exceeds maximum
        assert 65536 not in parse_port_arg("65536")

    def test_malformed_ignored(self):
        # Malformed tokens should be silently skipped
        result = parse_port_arg("80,abc,443")
        assert result == [80, 443]

    def test_empty_string(self):
        assert parse_port_arg("") == []

    def test_whitespace_stripped(self):
        result = parse_port_arg(" 80 , 443 ")
        assert 80 in result
        assert 443 in result

    def test_top_ports(self):
        result = parse_port_arg("21,22,23,25,53,80,110,143,443,445,3389,8080")
        assert len(result) == 12

    def test_range_reversed_ignored(self):
        # Range where start > end should be ignored
        result = parse_port_arg("9000-8000")
        assert result == []


# ── elapsed_str ───────────────────────────────────────────────────────────────

class TestElapsedStr:
    def test_sub_second(self):
        result = elapsed_str(0.5)
        assert "ms" in result
        assert "500.0" in result

    def test_sub_second_small(self):
        result = elapsed_str(0.001)
        assert "ms" in result

    def test_one_second(self):
        result = elapsed_str(1.0)
        assert "s" in result
        assert "1.00" in result

    def test_thirty_seconds(self):
        result = elapsed_str(30.5)
        assert "s" in result
        assert "30.50" in result

    def test_one_minute(self):
        result = elapsed_str(60.0)
        assert "m" in result
        assert "1m" in result

    def test_ninety_seconds(self):
        result = elapsed_str(90.0)
        assert "1m" in result
        assert "30.0s" in result

    def test_zero(self):
        result = elapsed_str(0.0)
        assert "ms" in result

    def test_two_minutes(self):
        result = elapsed_str(120.0)
        assert "2m" in result
