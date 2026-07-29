"""
tests/integration/test_full_workflow.py — Full scan pipeline integration test

Tests the complete Phase 3 workflow:
  parse_targets → scan_host → storage → report → compare

All tests use local TCP test servers — no real network access.
Marked with @pytest.mark.integration to allow selective execution.
"""

import os
import json
import tempfile
import pytest

from recon.core.models import PortState, ScanStatus, HostState, TargetType
from recon.core.targets import parse_targets
from recon.core.scanner import ScanConfig, scan_host
from recon.storage.database import init_db
from recon.storage.repository import ScanRepository
from recon.storage.history import compare_scans


pytestmark = pytest.mark.integration


# ──────────────────────────────────────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def in_memory_repo():
    conn = init_db(":memory:")
    yield ScanRepository(conn)
    conn.close()


# ──────────────────────────────────────────────────────────────────────────────
# Full workflow tests
# ──────────────────────────────────────────────────────────────────────────────

class TestFullScanWorkflow:
    def test_parse_and_scan_single_host(self, tcp_server_factory):
        """Parse target → scan → verify open port in result."""
        srv = tcp_server_factory()
        targets = parse_targets(["127.0.0.1"])
        assert len(targets) == 1

        cfg = ScanConfig(ports=[srv.port], timeout=2.0, workers=5)
        result = scan_host(targets[0], cfg)

        assert result.status in (ScanStatus.SUCCESS, ScanStatus.PARTIAL)
        assert srv.port in result.open_port_numbers()

    def test_scan_and_persist(self, tcp_server_factory, in_memory_repo):
        """Scan a host, persist the result, retrieve it."""
        srv = tcp_server_factory()
        targets = parse_targets(["127.0.0.1"])
        cfg = ScanConfig(ports=[srv.port], timeout=2.0, workers=5)
        result = scan_host(targets[0], cfg)

        scan_id = in_memory_repo.save_scan(result)
        assert scan_id == result.scan_id

        fetched = in_memory_repo.get_scan(scan_id)
        assert fetched is not None
        assert fetched["scan_id"] == scan_id

    def test_scan_ports_retrievable(self, tcp_server_factory, in_memory_repo):
        """After saving, open ports should be retrievable."""
        srv = tcp_server_factory()
        targets = parse_targets(["127.0.0.1"])
        cfg = ScanConfig(ports=[srv.port], timeout=2.0, workers=5)
        result = scan_host(targets[0], cfg)

        in_memory_repo.save_scan(result)
        ports = in_memory_repo.get_scan_ports(result.scan_id)
        port_nums = {p["port"] for p in ports}
        assert srv.port in port_nums

    def test_two_scans_comparison(self, tcp_server_factory, in_memory_repo):
        """Scan twice with different open ports, compare should show NEW/REMOVED."""
        srv1 = tcp_server_factory()
        srv2 = tcp_server_factory()

        # First scan: only srv1 open
        cfg1 = ScanConfig(ports=[srv1.port, srv2.port], timeout=2.0, workers=5)
        targets = parse_targets(["127.0.0.1"])
        result1 = scan_host(targets[0], cfg1)
        # Override to simulate only srv1 being open
        from recon.core.models import PortResult
        result1.open_ports = [p for p in result1.open_ports if p.port == srv1.port]
        id1 = in_memory_repo.save_scan(result1)

        # Second scan: both srv1 and srv2 open
        result2 = scan_host(targets[0], cfg1)
        id2 = in_memory_repo.save_scan(result2)

        comparison = compare_scans(id1, id2, in_memory_repo)
        # srv2 was not in scan1 but is in scan2 → NEW
        new_port_nums = {p.port for p in comparison.new_ports}
        assert srv2.port in new_port_nums

    def test_cidr_expansion_integration(self, tcp_server_factory):
        """CIDR /30 should expand to 2 valid Target objects."""
        targets = parse_targets(["192.168.1.0/30"])
        assert len(targets) == 2
        for t in targets:
            assert t.target_type.value == "cidr"
            assert t.ip is not None

    def test_target_raw_preserved(self, tcp_server_factory):
        """Target.raw should store the original user input."""
        targets = parse_targets(["127.0.0.1"])
        assert targets[0].raw == "127.0.0.1"

    def test_scan_result_has_scan_id(self, tcp_server_factory):
        srv = tcp_server_factory()
        targets = parse_targets(["127.0.0.1"])
        cfg = ScanConfig(ports=[srv.port], timeout=2.0, workers=5)
        result = scan_host(targets[0], cfg)
        import uuid
        uuid.UUID(result.scan_id)  # raises if not a valid UUID

    def test_scan_duration_positive(self, tcp_server_factory):
        srv = tcp_server_factory()
        targets = parse_targets(["127.0.0.1"])
        cfg = ScanConfig(ports=[srv.port], timeout=2.0, workers=5)
        result = scan_host(targets[0], cfg)
        assert result.duration >= 0.0

    def test_port_result_has_response_time(self, tcp_server_factory):
        srv = tcp_server_factory()
        targets = parse_targets(["127.0.0.1"])
        cfg = ScanConfig(ports=[srv.port], timeout=2.0, workers=5)
        result = scan_host(targets[0], cfg)
        open_port = result.get_port(srv.port)
        assert open_port is not None
        assert open_port.response_time is not None

    def test_history_list_integration(self, tcp_server_factory, in_memory_repo):
        """Save 3 scans and list them — should return 3 results."""
        for _ in range(3):
            srv = tcp_server_factory()
            cfg = ScanConfig(ports=[srv.port], timeout=2.0, workers=5)
            targets = parse_targets(["127.0.0.1"])
            result = scan_host(targets[0], cfg)
            in_memory_repo.save_scan(result)

        scans = in_memory_repo.list_scans()
        assert len(scans) == 3
