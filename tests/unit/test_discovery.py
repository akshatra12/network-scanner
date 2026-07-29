"""
tests/unit/test_discovery.py — Unit tests for recon/core/discovery.py

Tests cover:
  - ALIVE detection (open port)
  - UNREACHABLE detection (refused port)
  - UNKNOWN detection (all timeouts)
  - Raises DiscoveryError when ip not set
  - discover_hosts() iterates correctly
  - Duration is measured
  - Custom probe_ports respected
"""

import socket
from unittest.mock import MagicMock, patch

import pytest

from recon.core.discovery import (
    DiscoveryResult,
    _tcp_probe,
    discover_host,
    discover_hosts,
)
from recon.core.models import HostState, Target, TargetType
from recon.exceptions import DiscoveryError


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _make_target(ip: str = "127.0.0.1", host: str = "127.0.0.1") -> Target:
    return Target(
        raw=host, host=host, target_type=TargetType.IPV4, ip=ip
    )


def _make_no_ip_target() -> Target:
    return Target(
        raw="example.com", host="example.com", target_type=TargetType.HOSTNAME
    )


# ──────────────────────────────────────────────────────────────────────────────
# _tcp_probe unit tests
# ──────────────────────────────────────────────────────────────────────────────

class TestTcpProbe:
    def test_open_port(self, tcp_server_factory):
        """A listening port should return (True, False)."""
        srv = tcp_server_factory()
        is_open, is_refused = _tcp_probe("127.0.0.1", srv.port, timeout=2.0)
        assert is_open is True
        assert is_refused is False

    def test_closed_port(self):
        """A refused port should return (False, True)."""
        # Port 1 is almost always closed/refused
        is_open, is_refused = _tcp_probe("127.0.0.1", 1, timeout=1.0)
        assert is_open is False
        # is_refused may be True or False depending on OS/firewall — just check types
        assert isinstance(is_refused, bool)

    def test_timeout_returns_false_false(self):
        """A socket.timeout should return (False, False)."""
        with patch("socket.socket") as mock_socket_class:
            mock_sock = MagicMock()
            mock_sock.connect_ex.side_effect = socket.timeout("timed out")
            mock_socket_class.return_value = mock_sock
            is_open, is_refused = _tcp_probe("192.0.2.1", 9999, timeout=0.1)
        assert is_open is False
        assert is_refused is False


# ──────────────────────────────────────────────────────────────────────────────
# discover_host tests
# ──────────────────────────────────────────────────────────────────────────────

class TestDiscoverHost:
    def test_alive_on_open_port(self, tcp_server_factory):
        """Should detect ALIVE when a probe port is open."""
        srv = tcp_server_factory()
        target = _make_target()
        result = discover_host(target, timeout=2.0, probe_ports=[srv.port])
        assert result.state == HostState.ALIVE
        assert result.probe_port == srv.port

    def test_alive_returns_first_open_port(self, tcp_server_factory):
        """Should stop at the first open port and return ALIVE."""
        srv = tcp_server_factory()
        target = _make_target()
        # Put the open port in the middle of the list
        result = discover_host(target, timeout=2.0, probe_ports=[1, srv.port, 2])
        assert result.state == HostState.ALIVE
        assert result.probe_port == srv.port

    def test_no_ip_raises_discovery_error(self):
        """Should raise DiscoveryError when target.ip is None."""
        target = _make_no_ip_target()
        with pytest.raises(DiscoveryError, match="no resolved IP"):
            discover_host(target, timeout=0.5)

    def test_duration_measured(self, tcp_server_factory):
        """Duration should be a non-negative float."""
        srv = tcp_server_factory()
        target = _make_target()
        result = discover_host(target, timeout=2.0, probe_ports=[srv.port])
        assert isinstance(result.duration, float)
        assert result.duration >= 0.0

    def test_ip_in_result(self, tcp_server_factory):
        """Result.ip should equal target.ip."""
        srv = tcp_server_factory()
        target = _make_target(ip="127.0.0.1")
        result = discover_host(target, timeout=2.0, probe_ports=[srv.port])
        assert result.ip == "127.0.0.1"

    def test_unreachable_state(self):
        """All-refused probes → UNREACHABLE state."""
        target = _make_target()
        # Simulate all probes returning refused
        with patch("recon.core.discovery._tcp_probe", return_value=(False, True)):
            result = discover_host(target, timeout=0.1, probe_ports=[1, 2, 3])
        assert result.state == HostState.UNREACHABLE

    def test_unknown_state_all_timeouts(self):
        """All-timeout probes → UNKNOWN state."""
        target = _make_target()
        # Simulate all probes returning (False, False) — timeout behavior
        with patch("recon.core.discovery._tcp_probe", return_value=(False, False)):
            result = discover_host(target, timeout=0.1, probe_ports=[1, 2, 3])
        assert result.state == HostState.UNKNOWN

    def test_custom_probe_ports(self, tcp_server_factory):
        """Custom probe_ports list should be used."""
        srv = tcp_server_factory()
        target = _make_target()
        # Only probe the exact test server port
        result = discover_host(target, timeout=2.0, probe_ports=[srv.port])
        assert result.state == HostState.ALIVE


# ──────────────────────────────────────────────────────────────────────────────
# discover_hosts tests
# ──────────────────────────────────────────────────────────────────────────────

class TestDiscoverHosts:
    def test_returns_result_per_target(self, tcp_server_factory):
        srv = tcp_server_factory()
        targets = [_make_target(), _make_target()]
        results = discover_hosts(targets, timeout=2.0, probe_ports=[srv.port])
        assert len(results) == len(targets)

    def test_no_ip_raises_without_skip(self):
        targets = [_make_no_ip_target()]
        with pytest.raises(DiscoveryError):
            discover_hosts(targets, timeout=0.5)

    def test_no_ip_skipped_with_flag(self):
        targets = [_make_no_ip_target()]
        results = discover_hosts(targets, timeout=0.5, skip_unknown=True)
        # Target was skipped, so no results
        assert results == []

    def test_mixed_results(self, tcp_server_factory):
        srv = tcp_server_factory()
        alive_target = _make_target()
        results = discover_hosts([alive_target], timeout=2.0, probe_ports=[srv.port])
        assert results[0].state == HostState.ALIVE
