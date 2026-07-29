"""
tests/unit/test_scanner_v3.py — Unit tests for recon/core/scanner.py

Tests cover:
  - ScanConfig defaults
  - scan_host() returns ScanResult
  - Open ports appear in result
  - Closed ports not in result
  - scan_id is unique per call
  - No IP raises ScanError
  - Progress callback invoked
  - Errors don't crash the scan
  - PortResult has expected fields
"""

import time
from unittest.mock import MagicMock, patch

import pytest

from recon.core.models import HostState, PortState, ScanStatus, Target, TargetType
from recon.core.scanner import ScanConfig, scan_host
from recon.exceptions import ScanError


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _make_target(ip: str = "127.0.0.1") -> Target:
    return Target(
        raw=ip, host=ip, target_type=TargetType.IPV4, ip=ip
    )


def _make_no_ip_target() -> Target:
    return Target(
        raw="example.com", host="example.com", target_type=TargetType.HOSTNAME
    )


# ──────────────────────────────────────────────────────────────────────────────
# ScanConfig tests
# ──────────────────────────────────────────────────────────────────────────────

class TestScanConfig:
    def test_defaults(self):
        cfg = ScanConfig()
        assert cfg.timeout == 2.0
        assert cfg.workers == 50
        assert cfg.ports == []
        assert cfg.profile == "custom"

    def test_custom_values(self):
        cfg = ScanConfig(ports=[80, 443], timeout=1.0, workers=10, profile="quick")
        assert cfg.ports == [80, 443]
        assert cfg.workers == 10


# ──────────────────────────────────────────────────────────────────────────────
# scan_host tests
# ──────────────────────────────────────────────────────────────────────────────

class TestScanHost:
    def test_no_ip_raises_scan_error(self):
        target = _make_no_ip_target()
        cfg = ScanConfig(ports=[80])
        with pytest.raises(ScanError, match="no resolved IP"):
            scan_host(target, cfg)

    def test_returns_scan_result(self, tcp_server_factory):
        srv = tcp_server_factory()
        target = _make_target()
        cfg = ScanConfig(ports=[srv.port], timeout=2.0, workers=5)
        result = scan_host(target, cfg)
        from recon.core.models import ScanResult
        assert isinstance(result, ScanResult)

    def test_open_port_in_result(self, tcp_server_factory):
        srv = tcp_server_factory()
        target = _make_target()
        cfg = ScanConfig(ports=[srv.port], timeout=2.0, workers=5)
        result = scan_host(target, cfg)
        assert srv.port in result.open_port_numbers()

    def test_closed_port_not_in_result(self):
        target = _make_target()
        # Port 1 is virtually always closed
        cfg = ScanConfig(ports=[1], timeout=0.5, workers=5)
        result = scan_host(target, cfg)
        assert 1 not in result.open_port_numbers()

    def test_ports_scanned_count(self, tcp_server_factory):
        srv = tcp_server_factory()
        target = _make_target()
        cfg = ScanConfig(ports=[srv.port, 1, 2], timeout=0.5, workers=5)
        result = scan_host(target, cfg)
        assert result.ports_scanned == 3

    def test_scan_id_unique(self, tcp_server_factory):
        srv = tcp_server_factory()
        target = _make_target()
        cfg = ScanConfig(ports=[srv.port], timeout=2.0, workers=5)
        r1 = scan_host(target, cfg)
        r2 = scan_host(target, cfg)
        assert r1.scan_id != r2.scan_id

    def test_duration_positive(self, tcp_server_factory):
        # Use >= 0 because on fast machines time.monotonic() may resolve to 0.0
        # for sub-millisecond scans. The important thing is it's measured, not negative.
        srv = tcp_server_factory()
        target = _make_target()
        cfg = ScanConfig(ports=[srv.port], timeout=2.0, workers=5)
        result = scan_host(target, cfg)
        assert result.duration >= 0.0

    def test_open_ports_sorted(self, tcp_server_factory):
        srv1 = tcp_server_factory()
        srv2 = tcp_server_factory()
        target = _make_target()
        cfg = ScanConfig(ports=[srv1.port, srv2.port], timeout=2.0, workers=5)
        result = scan_host(target, cfg)
        nums = result.open_port_numbers()
        assert nums == sorted(nums)

    def test_status_success_when_no_errors(self, tcp_server_factory):
        srv = tcp_server_factory()
        target = _make_target()
        cfg = ScanConfig(ports=[srv.port], timeout=2.0, workers=5)
        result = scan_host(target, cfg)
        assert result.status == ScanStatus.SUCCESS

    def test_progress_callback_invoked(self, tcp_server_factory):
        srv = tcp_server_factory()
        target = _make_target()
        cfg = ScanConfig(ports=[srv.port], timeout=2.0, workers=5)
        calls = []
        scan_host(target, cfg, progress_callback=lambda p, o: calls.append((p, o)))
        assert len(calls) == 1
        assert calls[0][0] == srv.port

    def test_port_result_has_state_open(self, tcp_server_factory):
        srv = tcp_server_factory()
        target = _make_target()
        cfg = ScanConfig(ports=[srv.port], timeout=2.0, workers=5)
        result = scan_host(target, cfg)
        pr = result.get_port(srv.port)
        assert pr is not None
        assert pr.state == PortState.OPEN

    def test_port_result_has_response_time(self, tcp_server_factory):
        srv = tcp_server_factory()
        target = _make_target()
        cfg = ScanConfig(ports=[srv.port], timeout=2.0, workers=5)
        result = scan_host(target, cfg)
        pr = result.get_port(srv.port)
        assert pr.response_time is not None
        assert pr.response_time >= 0.0

    def test_empty_ports_list_no_crash(self):
        target = _make_target()
        cfg = ScanConfig(ports=[], timeout=1.0, workers=5)
        result = scan_host(target, cfg)
        assert result.open_ports == []

    def test_host_state_preserved(self, tcp_server_factory):
        srv = tcp_server_factory()
        target = _make_target()
        cfg = ScanConfig(ports=[srv.port], timeout=2.0, workers=5)
        result = scan_host(target, cfg, host_state=HostState.ALIVE)
        assert result.host_state == HostState.ALIVE
