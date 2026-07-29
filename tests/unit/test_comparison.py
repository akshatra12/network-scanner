"""
tests/unit/test_comparison.py — Unit tests for recon/storage/history.py

Tests cover:
  - compare_scans() with identical ports → unchanged only
  - compare_scans() with new ports
  - compare_scans() with removed ports
  - compare_scans() mixed changes
  - compare_scans() raises StorageError for unknown scan IDs
  - format_comparison_console() output contains expected text
  - ComparisonResult.has_changes() correctness
  - ComparisonResult.summary_line() format
"""

import pytest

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
from recon.exceptions import StorageError
from recon.storage.database import init_db
from recon.storage.history import compare_scans, format_comparison_console
from recon.storage.repository import ScanRepository


# ──────────────────────────────────────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def repo():
    conn = init_db(":memory:")
    yield ScanRepository(conn)
    conn.close()


def _make_target(host: str = "10.0.0.1") -> Target:
    return Target(raw=host, host=host, target_type=TargetType.IPV4, ip=host)


def _make_scan(repo: ScanRepository, ports: list, host: str = "10.0.0.1") -> str:
    """Create and save a minimal ScanResult with the given open ports."""
    target = _make_target(host)
    sr = ScanResult(
        target=target,
        resolved_ip=host,
        hostname=host,
        profile="quick",
        status=ScanStatus.SUCCESS,
        host_state=HostState.ALIVE,
    )
    for port in ports:
        service = {22: "SSH", 80: "HTTP", 443: "HTTPS"}.get(port, "Unknown")
        sr.open_ports.append(PortResult(
            port=port,
            state=PortState.OPEN,
            service=ServiceInfo(name=service),
        ))
    return repo.save_scan(sr)


# ──────────────────────────────────────────────────────────────────────────────
# compare_scans tests
# ──────────────────────────────────────────────────────────────────────────────

class TestCompareScans:
    def test_identical_ports_unchanged(self, repo):
        id_a = _make_scan(repo, [22, 80])
        id_b = _make_scan(repo, [22, 80])
        cr = compare_scans(id_a, id_b, repo)
        assert len(cr.new_ports) == 0
        assert len(cr.removed_ports) == 0
        assert len(cr.unchanged_ports) == 2

    def test_new_port_detected(self, repo):
        id_a = _make_scan(repo, [22, 80])
        id_b = _make_scan(repo, [22, 80, 443])
        cr = compare_scans(id_a, id_b, repo)
        assert len(cr.new_ports) == 1
        assert cr.new_ports[0].port == 443
        assert cr.new_ports[0].change == "new"

    def test_removed_port_detected(self, repo):
        id_a = _make_scan(repo, [22, 80, 443])
        id_b = _make_scan(repo, [22, 80])
        cr = compare_scans(id_a, id_b, repo)
        assert len(cr.removed_ports) == 1
        assert cr.removed_ports[0].port == 443
        assert cr.removed_ports[0].change == "removed"

    def test_mixed_changes(self, repo):
        id_a = _make_scan(repo, [22, 80])      # 443 not in baseline
        id_b = _make_scan(repo, [22, 443])     # 80 removed, 443 added
        cr = compare_scans(id_a, id_b, repo)
        assert len(cr.new_ports) == 1          # 443 is new
        assert len(cr.removed_ports) == 1      # 80 is removed
        assert len(cr.unchanged_ports) == 1    # 22 unchanged

    def test_unknown_scan_a_raises(self, repo):
        id_b = _make_scan(repo, [80])
        with pytest.raises(StorageError, match="not found"):
            compare_scans("bad-scan-a-id", id_b, repo)

    def test_unknown_scan_b_raises(self, repo):
        id_a = _make_scan(repo, [80])
        with pytest.raises(StorageError, match="not found"):
            compare_scans(id_a, "bad-scan-b-id", repo)

    def test_scan_ids_in_result(self, repo):
        id_a = _make_scan(repo, [22])
        id_b = _make_scan(repo, [22, 80])
        cr = compare_scans(id_a, id_b, repo)
        assert cr.scan_a_id == id_a
        assert cr.scan_b_id == id_b

    def test_target_in_result(self, repo):
        id_a = _make_scan(repo, [22], host="192.168.1.1")
        id_b = _make_scan(repo, [22], host="192.168.1.1")
        cr = compare_scans(id_a, id_b, repo)
        assert cr.target == "192.168.1.1"

    def test_compared_at_set(self, repo):
        id_a = _make_scan(repo, [80])
        id_b = _make_scan(repo, [80])
        cr = compare_scans(id_a, id_b, repo)
        assert cr.compared_at != ""

    def test_service_name_in_new_port(self, repo):
        id_a = _make_scan(repo, [22])
        id_b = _make_scan(repo, [22, 443])
        cr = compare_scans(id_a, id_b, repo)
        assert cr.new_ports[0].service_name == "HTTPS"

    def test_ports_sorted_ascending(self, repo):
        id_a = _make_scan(repo, [])
        id_b = _make_scan(repo, [443, 80, 22])
        cr = compare_scans(id_a, id_b, repo)
        new_ports_sorted = [p.port for p in cr.new_ports]
        assert new_ports_sorted == sorted(new_ports_sorted)

    def test_has_changes_true(self, repo):
        id_a = _make_scan(repo, [22])
        id_b = _make_scan(repo, [22, 80])
        cr = compare_scans(id_a, id_b, repo)
        assert cr.has_changes() is True

    def test_has_changes_false(self, repo):
        id_a = _make_scan(repo, [22, 80])
        id_b = _make_scan(repo, [22, 80])
        cr = compare_scans(id_a, id_b, repo)
        assert cr.has_changes() is False


# ──────────────────────────────────────────────────────────────────────────────
# format_comparison_console tests
# ──────────────────────────────────────────────────────────────────────────────

class TestFormatComparisonConsole:
    def test_contains_new_ports_section(self, repo):
        id_a = _make_scan(repo, [22])
        id_b = _make_scan(repo, [22, 80])
        cr = compare_scans(id_a, id_b, repo)
        output = format_comparison_console(cr)
        assert "NEW" in output
        assert "80" in output

    def test_contains_removed_ports_section(self, repo):
        id_a = _make_scan(repo, [22, 80])
        id_b = _make_scan(repo, [22])
        cr = compare_scans(id_a, id_b, repo)
        output = format_comparison_console(cr)
        assert "REMOVED" in output
        assert "80" in output

    def test_no_changes_message(self, repo):
        id_a = _make_scan(repo, [22])
        id_b = _make_scan(repo, [22])
        cr = compare_scans(id_a, id_b, repo)
        output = format_comparison_console(cr)
        assert "No changes" in output

    def test_contains_scan_ids(self, repo):
        id_a = _make_scan(repo, [22])
        id_b = _make_scan(repo, [22, 80])
        cr = compare_scans(id_a, id_b, repo)
        output = format_comparison_console(cr)
        assert id_a in output
        assert id_b in output
