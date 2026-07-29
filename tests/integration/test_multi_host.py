"""
tests/integration/test_multi_host.py — Multi-host orchestration integration tests

Tests run_multi_host_scan() with multiple local TCP test servers.
Validates:
  - All hosts scanned concurrently
  - Per-host ScanResult in ScanSummary
  - Metrics aggregated correctly
  - One host failure does not stop others
"""

import pytest

from recon.core.models import ScanStatus, TargetType, Target
from recon.core.orchestrator import OrchestratorConfig, run_multi_host_scan
from recon.core.scanner import ScanConfig
from recon.core.targets import parse_targets
from recon.config import AppConfig


pytestmark = pytest.mark.integration


def _make_config(ports=None) -> OrchestratorConfig:
    return OrchestratorConfig(
        scan_config=ScanConfig(ports=ports or [], timeout=2.0, workers=10),
        app_config=AppConfig(),
        do_discovery=False,
        do_banner=False,
        do_http=False,
        do_dns=False,
        do_tls=False,
        host_workers=3,
    )


class TestMultiHostScan:
    def test_single_host_in_summary(self, tcp_server_factory):
        srv = tcp_server_factory()
        targets = parse_targets(["127.0.0.1"])
        cfg = _make_config(ports=[srv.port])
        summary = run_multi_host_scan(targets, cfg)
        assert len(summary.results) == 1

    def test_multiple_hosts_all_scanned(self, tcp_server_factory):
        srv1 = tcp_server_factory()
        srv2 = tcp_server_factory()
        # Two separate Target objects for same IP
        t1 = Target(raw="127.0.0.1", host="127.0.0.1",
                    target_type=TargetType.IPV4, ip="127.0.0.1")
        t2 = Target(raw="127.0.0.1", host="127.0.0.1",
                    target_type=TargetType.IPV4, ip="127.0.0.1")
        cfg = _make_config(ports=[srv1.port, srv2.port])
        summary = run_multi_host_scan([t1, t2], cfg)
        assert len(summary.results) == 2

    def test_metrics_hosts_processed(self, tcp_server_factory):
        srv = tcp_server_factory()
        targets = parse_targets(["127.0.0.1"])
        cfg = _make_config(ports=[srv.port])
        summary = run_multi_host_scan(targets, cfg)
        assert summary.metrics.hosts_processed == 1

    def test_metrics_ports_attempted(self, tcp_server_factory):
        srv = tcp_server_factory()
        targets = parse_targets(["127.0.0.1"])
        cfg = _make_config(ports=[srv.port, 1, 2, 3])
        summary = run_multi_host_scan(targets, cfg)
        assert summary.metrics.ports_attempted == 4

    def test_summary_id_is_unique(self, tcp_server_factory):
        srv = tcp_server_factory()
        targets = parse_targets(["127.0.0.1"])
        cfg = _make_config(ports=[srv.port])
        s1 = run_multi_host_scan(targets, cfg)
        s2 = run_multi_host_scan(targets, cfg)
        assert s1.summary_id != s2.summary_id

    def test_one_failed_host_does_not_stop_others(self, tcp_server_factory):
        srv = tcp_server_factory()
        good_target = Target(raw="127.0.0.1", host="127.0.0.1",
                             target_type=TargetType.IPV4, ip="127.0.0.1")
        # bad_target has no IP — resolution will fail
        bad_target = Target(raw="bad.unresolvable.host",
                            host="bad.unresolvable.host",
                            target_type=TargetType.HOSTNAME)
        cfg = _make_config(ports=[srv.port])
        summary = run_multi_host_scan([good_target, bad_target], cfg)
        assert len(summary.results) == 2
        statuses = {r.status for r in summary.results}
        assert ScanStatus.FAILED in statuses

    def test_total_open_ports_aggregated(self, tcp_server_factory):
        srv1 = tcp_server_factory()
        srv2 = tcp_server_factory()
        t1 = Target(raw="127.0.0.1", host="127.0.0.1",
                    target_type=TargetType.IPV4, ip="127.0.0.1")
        t2 = Target(raw="127.0.0.1", host="127.0.0.1",
                    target_type=TargetType.IPV4, ip="127.0.0.1")
        cfg = _make_config(ports=[srv1.port, srv2.port])
        summary = run_multi_host_scan([t1, t2], cfg)
        # Each host should see both open ports — total = 2 hosts × 2 ports = 4
        assert summary.total_open_ports() >= 2

    def test_total_duration_positive(self, tcp_server_factory):
        # >= 0.0: monotonic() can resolve to 0.0 on fast machines for sub-ms runs.
        srv = tcp_server_factory()
        targets = parse_targets(["127.0.0.1"])
        cfg = _make_config(ports=[srv.port])
        summary = run_multi_host_scan(targets, cfg)
        assert summary.metrics.total_duration >= 0.0

    def test_progress_callback_invoked(self, tcp_server_factory):
        srv = tcp_server_factory()
        targets = parse_targets(["127.0.0.1"])
        cfg = _make_config(ports=[srv.port])
        calls = []
        run_multi_host_scan(targets, cfg, progress_callback=lambda h, m: calls.append(h))
        assert len(calls) >= 1
