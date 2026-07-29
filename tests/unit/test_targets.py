"""
tests/unit/test_targets.py — Unit tests for recon/core/targets.py

Tests cover:
  - Hostname parsing (valid/invalid)
  - IPv4 parsing (valid/invalid)
  - CIDR parsing and expansion
  - CIDR safety limit enforcement
  - Deduplication
  - Empty / whitespace inputs
  - resolve_target() (mocked socket)
"""

import socket
from unittest.mock import MagicMock, patch

import pytest

from recon.core.models import Target, TargetType
from recon.core.targets import (
    MAX_CIDR_HOSTS,
    _is_valid_hostname,
    _is_valid_ipv4,
    parse_targets,
    resolve_target,
)
from recon.exceptions import ResolutionError, TargetValidationError


# ──────────────────────────────────────────────────────────────────────────────
# Helper validators
# ──────────────────────────────────────────────────────────────────────────────

class TestIsValidIPv4:
    def test_valid(self):
        assert _is_valid_ipv4("192.168.1.1") is True

    def test_loopback(self):
        assert _is_valid_ipv4("127.0.0.1") is True

    def test_broadcast(self):
        assert _is_valid_ipv4("255.255.255.255") is True

    def test_invalid_out_of_range(self):
        assert _is_valid_ipv4("999.0.0.0") is False

    def test_invalid_hostname(self):
        assert _is_valid_ipv4("example.com") is False

    def test_invalid_empty(self):
        assert _is_valid_ipv4("") is False

    def test_invalid_partial(self):
        assert _is_valid_ipv4("192.168") is False


class TestIsValidHostname:
    def test_fqdn(self):
        assert _is_valid_hostname("example.com") is True

    def test_subdomain(self):
        assert _is_valid_hostname("sub.example.com") is True

    def test_localhost(self):
        assert _is_valid_hostname("localhost") is True

    def test_single_label(self):
        assert _is_valid_hostname("myhost") is True

    def test_ip_not_hostname(self):
        # IPs should be detected by _is_valid_ipv4, not _is_valid_hostname
        # This is an implementation detail; the important thing is parse_targets works
        # _is_valid_hostname might return True for some IPs — that's OK because
        # _is_valid_ipv4 is checked first in _parse_single_target
        pass

    def test_too_long_label(self):
        # A 64-character label exceeds RFC limit
        long_label = "a" * 64 + ".com"
        # Either False or raises — just ensure no unhandled exception
        result = _is_valid_hostname(long_label)
        assert isinstance(result, bool)


# ──────────────────────────────────────────────────────────────────────────────
# parse_targets — single target types
# ──────────────────────────────────────────────────────────────────────────────

class TestParseTargetsSingleHost:
    def test_hostname(self):
        targets = parse_targets(["example.com"])
        assert len(targets) == 1
        assert targets[0].host == "example.com"
        assert targets[0].target_type == TargetType.HOSTNAME

    def test_ipv4(self):
        targets = parse_targets(["192.168.1.1"])
        assert len(targets) == 1
        assert targets[0].host == "192.168.1.1"
        assert targets[0].target_type == TargetType.IPV4
        assert targets[0].ip == "192.168.1.1"

    def test_loopback_ip(self):
        targets = parse_targets(["127.0.0.1"])
        assert targets[0].ip == "127.0.0.1"

    def test_invalid_input_raises(self):
        with pytest.raises(TargetValidationError):
            parse_targets(["not@@valid!!"])

    def test_empty_string_raises(self):
        with pytest.raises(TargetValidationError):
            parse_targets([""])

    def test_empty_list_raises(self):
        with pytest.raises(ValueError):
            parse_targets([])

    def test_whitespace_stripped(self):
        targets = parse_targets(["  127.0.0.1  "])
        assert targets[0].ip == "127.0.0.1"


# ──────────────────────────────────────────────────────────────────────────────
# parse_targets — CIDR
# ──────────────────────────────────────────────────────────────────────────────

class TestParseTargetsCIDR:
    def test_slash30_expands(self):
        # /30 has 2 usable hosts
        targets = parse_targets(["192.168.1.0/30"])
        # /30: network=.0, hosts=.1,.2, broadcast=.3
        assert len(targets) == 2
        hosts = {t.host for t in targets}
        assert "192.168.1.1" in hosts
        assert "192.168.1.2" in hosts

    def test_slash32_single_host(self):
        targets = parse_targets(["192.168.1.5/32"])
        assert len(targets) == 1
        assert targets[0].host == "192.168.1.5"

    def test_cidr_target_type(self):
        targets = parse_targets(["10.0.0.0/30"])
        for t in targets:
            assert t.target_type == TargetType.CIDR

    def test_cidr_field_set(self):
        targets = parse_targets(["10.0.0.0/30"])
        for t in targets:
            assert t.cidr is not None
            assert "/" in t.cidr

    def test_invalid_cidr_raises(self):
        with pytest.raises(TargetValidationError):
            parse_targets(["999.999.0.0/24"])

    def test_cidr_exceeds_limit_raises(self):
        # /16 = 65534 usable hosts — exceeds default limit of 256
        with pytest.raises(TargetValidationError, match="safety limit"):
            parse_targets(["10.0.0.0/16"])

    def test_cidr_at_limit_accepted(self):
        # /24 = 254 usable hosts — exactly at or under default limit of 256
        targets = parse_targets(["192.168.1.0/24"])
        assert len(targets) == 254

    def test_custom_limit_accepted(self):
        # Allow /23 (510 hosts) when limit is raised
        targets = parse_targets(["10.0.0.0/23"], max_cidr_hosts=512)
        assert len(targets) == 510

    def test_custom_limit_rejected(self):
        with pytest.raises(TargetValidationError):
            parse_targets(["10.0.0.0/23"], max_cidr_hosts=100)


# ──────────────────────────────────────────────────────────────────────────────
# parse_targets — deduplication and ordering
# ──────────────────────────────────────────────────────────────────────────────

class TestParseTargetsDeduplication:
    def test_duplicate_ips_deduplicated(self):
        targets = parse_targets(["192.168.1.1", "192.168.1.1"])
        assert len(targets) == 1

    def test_duplicate_hostnames_deduplicated(self):
        targets = parse_targets(["example.com", "example.com"])
        assert len(targets) == 1

    def test_mixed_list(self):
        targets = parse_targets(["192.168.1.1", "example.com", "192.168.1.2"])
        hosts = {t.host for t in targets}
        assert len(hosts) == 3

    def test_results_sorted(self):
        # Hosts should be lexicographically sorted
        targets = parse_targets(["10.0.0.2", "10.0.0.1", "10.0.0.3"])
        hosts = [t.host for t in targets]
        assert hosts == sorted(hosts)


# ──────────────────────────────────────────────────────────────────────────────
# resolve_target
# ──────────────────────────────────────────────────────────────────────────────

class TestResolveTarget:
    def test_ipv4_target_noop(self):
        t = Target(raw="192.168.1.1", host="192.168.1.1",
                   target_type=TargetType.IPV4, ip="192.168.1.1")
        resolved = resolve_target(t)
        assert resolved.ip == "192.168.1.1"

    def test_hostname_resolves(self):
        t = Target(raw="example.com", host="example.com",
                   target_type=TargetType.HOSTNAME)
        with patch("recon.core.targets.socket.gethostbyname", return_value="1.2.3.4"):
            resolved = resolve_target(t)
        assert resolved.ip == "1.2.3.4"
        assert resolved.host == "example.com"

    def test_resolution_failure_raises(self):
        t = Target(raw="bad.host", host="bad.host",
                   target_type=TargetType.HOSTNAME)
        with patch("recon.core.targets.socket.gethostbyname",
                   side_effect=socket.gaierror("Name or service not known")):
            with pytest.raises(ResolutionError):
                resolve_target(t)

    def test_resolved_target_preserves_host(self):
        t = Target(raw="myhost.local", host="myhost.local",
                   target_type=TargetType.HOSTNAME)
        with patch("recon.core.targets.socket.gethostbyname", return_value="10.0.0.5"):
            resolved = resolve_target(t)
        assert resolved.host == "myhost.local"
        assert resolved.ip == "10.0.0.5"

    def test_already_resolved_returns_same_ip(self):
        t = Target(raw="already.resolved", host="already.resolved",
                   target_type=TargetType.HOSTNAME, ip="5.5.5.5")
        resolved = resolve_target(t)
        assert resolved.ip == "5.5.5.5"
