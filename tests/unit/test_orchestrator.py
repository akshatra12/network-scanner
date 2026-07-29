"""
tests/unit/test_orchestrator.py — Unit tests for recon/core/orchestrator.py

Tests cover:
  - OrchestratorConfig defaults
  - EnumerationRouter routes HTTP ports
  - EnumerationRouter routes HTTPS ports (HTTP + TLS)
  - EnumerationRouter routes banner-only ports
  - Per-port enumeration errors do not crash other ports
  - run_multi_host_scan() returns ScanSummary
  - run_multi_host_scan() handles one-host failure gracefully
  - Empty targets raises OrchestrationError
  - Metrics are aggregated correctly
"""

from unittest.mock import MagicMock, patch

import pytest
import requests

from recon.core.models import (
    HostState,
    PortResult,
    PortState,
    ScanResult,
    ScanStatus,
    ServiceInfo,
    Target,
    TargetType,
)
from recon.core.orchestrator import (
    EnumerationRouter,
    OrchestratorConfig,
    run_multi_host_scan,
)
from recon.core.scanner import ScanConfig
from recon.config import AppConfig
from recon.exceptions import OrchestrationError


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _make_target(ip: str = "127.0.0.1") -> Target:
    return Target(raw=ip, host=ip, target_type=TargetType.IPV4, ip=ip)


def _make_config(ports=None, do_banner=False, do_http=False, do_tls=False,
                 do_dns=False, do_discovery=False) -> OrchestratorConfig:
    return OrchestratorConfig(
        scan_config=ScanConfig(ports=ports or [], timeout=1.0, workers=5),
        app_config=AppConfig(),
        do_banner=do_banner,
        do_http=do_http,
        do_tls=do_tls,
        do_dns=do_dns,
        do_discovery=do_discovery,
        host_workers=2,
    )


def _make_port_result(port: int, service: str = "Unknown") -> PortResult:
    return PortResult(port=port, state=PortState.OPEN,
                      service=ServiceInfo(name=service))


# ──────────────────────────────────────────────────────────────────────────────
# OrchestratorConfig tests
# ──────────────────────────────────────────────────────────────────────────────

class TestOrchestratorConfig:
    def test_defaults(self):
        cfg = OrchestratorConfig()
        assert cfg.do_discovery is True
        assert cfg.do_banner is True
        assert cfg.do_http is True
        assert cfg.do_dns is True
        assert cfg.do_tls is True
        assert cfg.host_workers == 5

    def test_custom_values(self):
        cfg = OrchestratorConfig(do_banner=False, host_workers=10)
        assert cfg.do_banner is False
        assert cfg.host_workers == 10


# ──────────────────────────────────────────────────────────────────────────────
# EnumerationRouter tests
# ──────────────────────────────────────────────────────────────────────────────

class TestEnumerationRouter:
    def _make_router(self, **kwargs) -> EnumerationRouter:
        cfg = OrchestratorConfig(
            scan_config=ScanConfig(),
            app_config=AppConfig(),
            **kwargs
        )
        session = requests.Session()
        return EnumerationRouter(cfg, session)

    def test_banner_populated_when_enabled(self):
        router = self._make_router(do_banner=True, do_http=False, do_tls=False)
        pr = _make_port_result(22)
        with patch("recon.core.orchestrator.grab_banner") as mock_banner:
            mock_result = MagicMock()
            mock_result.raw = b"SSH-2.0-OpenSSH"
            mock_result.decoded = "SSH-2.0-OpenSSH"
            mock_result.service_hint = "SSH"
            mock_banner.return_value = mock_result
            router.route(pr, ip="127.0.0.1", host="127.0.0.1")
        assert pr.banner == "SSH-2.0-OpenSSH"

    def test_service_set_from_banner_hint(self):
        router = self._make_router(do_banner=True, do_http=False, do_tls=False)
        pr = _make_port_result(22)
        with patch("recon.core.orchestrator.grab_banner") as mock_banner:
            mock_result = MagicMock()
            mock_result.raw = b"SSH-2.0-OpenSSH"
            mock_result.decoded = "SSH-2.0-OpenSSH"
            mock_result.service_hint = "SSH"
            mock_banner.return_value = mock_result
            router.route(pr, ip="127.0.0.1", host="127.0.0.1")
        assert pr.service.name == "SSH"
        assert pr.service.confidence == "banner"

    def test_http_enumerated_for_port_80(self):
        router = self._make_router(do_banner=False, do_http=True, do_tls=False)
        pr = _make_port_result(80)
        with patch("recon.core.orchestrator.enumerate_http") as mock_http:
            mock_result = MagicMock()
            mock_result.url = "http://127.0.0.1:80"
            mock_result.status_code = 200
            mock_result.server = "nginx"
            mock_result.title = "Home"
            mock_result.headers = {}
            mock_result.technologies = []
            mock_result.redirect_chain = []
            mock_result.cookies = []
            mock_result.error = None
            mock_http.return_value = mock_result
            router.route(pr, ip="127.0.0.1", host="127.0.0.1")
        assert pr.http is not None
        assert pr.http.status_code == 200

    def test_tls_enumerated_for_port_443(self):
        router = self._make_router(do_banner=False, do_http=True, do_tls=True)
        pr = _make_port_result(443, service="HTTPS")
        with patch("recon.core.orchestrator.enumerate_http") as mock_http, \
             patch("recon.core.orchestrator.enumerate_ssl") as mock_ssl:
            mock_http.return_value = MagicMock(
                url="", status_code=200, server=None, title=None,
                headers={}, technologies=[], redirect_chain=[],
                cookies=[], error=None
            )
            mock_ssl.return_value = MagicMock(
                subject={}, issuer={}, common_name="example.com",
                sans=[], not_before=None, not_after=None,
                days_remaining=365, expired=False, expiry_warning=False,
                tls_version="TLSv1.3", cipher=None, error=None
            )
            router.route(pr, ip="127.0.0.1", host="127.0.0.1")
        assert pr.tls is not None
        assert pr.tls.common_name == "example.com"

    def test_banner_error_does_not_crash(self):
        router = self._make_router(do_banner=True, do_http=False, do_tls=False)
        pr = _make_port_result(22)
        with patch("recon.core.orchestrator.grab_banner",
                   side_effect=Exception("connection refused")):
            # Should not raise
            router.route(pr, ip="127.0.0.1", host="127.0.0.1")
        assert pr.banner is None

    def test_no_banner_when_disabled(self):
        router = self._make_router(do_banner=False, do_http=False, do_tls=False)
        pr = _make_port_result(22)
        with patch("recon.core.orchestrator.grab_banner") as mock_banner:
            router.route(pr, ip="127.0.0.1", host="127.0.0.1")
            mock_banner.assert_not_called()


# ──────────────────────────────────────────────────────────────────────────────
# run_multi_host_scan tests
# ──────────────────────────────────────────────────────────────────────────────

class TestRunMultiHostScan:
    def test_empty_targets_raises(self):
        cfg = _make_config()
        with pytest.raises(OrchestrationError):
            run_multi_host_scan([], cfg)

    def test_returns_scan_summary(self, tcp_server_factory):
        from recon.core.models import ScanSummary
        srv = tcp_server_factory()
        target = _make_target()
        cfg = _make_config(ports=[srv.port])
        summary = run_multi_host_scan([target], cfg)
        assert isinstance(summary, ScanSummary)

    def test_single_host_scanned(self, tcp_server_factory):
        srv = tcp_server_factory()
        target = _make_target()
        cfg = _make_config(ports=[srv.port])
        summary = run_multi_host_scan([target], cfg)
        assert len(summary.results) == 1

    def test_open_port_in_summary(self, tcp_server_factory):
        srv = tcp_server_factory()
        target = _make_target()
        cfg = _make_config(ports=[srv.port])
        summary = run_multi_host_scan([target], cfg)
        assert summary.total_open_ports() >= 1

    def test_multiple_hosts_scanned(self, tcp_server_factory):
        srv = tcp_server_factory()
        targets = [_make_target(), _make_target("127.0.0.1")]
        cfg = _make_config(ports=[srv.port])
        summary = run_multi_host_scan(targets, cfg)
        # Both targets point to 127.0.0.1 but are different Target objects
        assert len(summary.results) == 2

    def test_metrics_populated(self, tcp_server_factory):
        srv = tcp_server_factory()
        target = _make_target()
        cfg = _make_config(ports=[srv.port])
        summary = run_multi_host_scan([target], cfg)
        assert summary.metrics.total_duration > 0
        assert summary.metrics.hosts_processed == 1

    def test_one_host_failure_does_not_stop_others(self, tcp_server_factory):
        """A failed host should produce a FAILED ScanResult, not crash the run."""
        srv = tcp_server_factory()
        good_target = _make_target()
        bad_target = Target(raw="bad.host", host="bad.host",
                            target_type=TargetType.HOSTNAME)
        cfg = _make_config(ports=[srv.port])
        # bad_target has no IP — resolution will fail
        summary = run_multi_host_scan([good_target, bad_target], cfg)
        # Both results should be present
        assert len(summary.results) == 2
        statuses = {r.status for r in summary.results}
        assert ScanStatus.SUCCESS in statuses or ScanStatus.PARTIAL in statuses
        assert ScanStatus.FAILED in statuses

    def test_started_at_set(self, tcp_server_factory):
        srv = tcp_server_factory()
        target = _make_target()
        cfg = _make_config(ports=[srv.port])
        summary = run_multi_host_scan([target], cfg)
        assert summary.started_at != ""

    def test_finished_at_set(self, tcp_server_factory):
        srv = tcp_server_factory()
        target = _make_target()
        cfg = _make_config(ports=[srv.port])
        summary = run_multi_host_scan([target], cfg)
        assert summary.finished_at != ""
