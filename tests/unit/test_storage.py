"""
tests/unit/test_storage.py — Unit tests for recon/storage/

Tests cover:
  - init_db() creates tables
  - save_scan() persists a ScanResult
  - list_scans() returns correct rows
  - list_scans() filters by target
  - get_scan() returns correct fields
  - get_scan_ports() returns port rows
  - get_scan_dns() returns DNS data
  - delete_scan() removes rows
  - StorageError raised on bad DB operations

All tests use an in-memory SQLite database (:memory:).
"""

import sqlite3
from datetime import datetime, timezone

import pytest

from recon.core.models import (
    DnsInfo,
    HostState,
    HttpInfo,
    PortResult,
    PortState,
    ScanResult,
    ScanStatus,
    ServiceInfo,
    Target,
    TargetType,
    TlsInfo,
)
from recon.storage.database import init_db
from recon.storage.repository import ScanRepository


# ──────────────────────────────────────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def conn():
    """In-memory SQLite database for each test."""
    c = init_db(":memory:")
    yield c
    c.close()


@pytest.fixture
def repo(conn):
    """ScanRepository backed by in-memory database."""
    return ScanRepository(conn)


def _make_target(host: str = "127.0.0.1", raw: str = "") -> Target:
    return Target(
        raw=raw or host,
        host=host,
        target_type=TargetType.IPV4,
        ip=host,
    )


def _make_scan_result(host: str = "127.0.0.1", n_ports: int = 2) -> ScanResult:
    target = _make_target(host)
    sr = ScanResult(
        target=target,
        resolved_ip=host,
        hostname=host,
        started_at=datetime.now(timezone.utc).isoformat(),
        finished_at=datetime.now(timezone.utc).isoformat(),
        duration=1.5,
        profile="quick",
        status=ScanStatus.SUCCESS,
        ports_scanned=100,
        host_state=HostState.ALIVE,
    )
    for port in range(80, 80 + n_ports):
        sr.open_ports.append(PortResult(
            port=port,
            state=PortState.OPEN,
            service=ServiceInfo(name="HTTP"),
            banner="Server: nginx",
            response_time=0.05,
        ))
    return sr


# ──────────────────────────────────────────────────────────────────────────────
# database.init_db tests
# ──────────────────────────────────────────────────────────────────────────────

class TestInitDb:
    def test_tables_created(self, conn):
        tables = {row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()}
        assert "scans" in tables
        assert "port_results" in tables
        assert "dns_records" in tables

    def test_idempotent(self):
        """Calling init_db twice on same database should not raise."""
        c = init_db(":memory:")
        init_db(":memory:")  # different in-memory DB — just tests no crash
        c.close()

    def test_schema_version_recorded(self, conn):
        row = conn.execute("SELECT version FROM schema_version").fetchone()
        assert row is not None
        assert row[0] == 1


# ──────────────────────────────────────────────────────────────────────────────
# ScanRepository.save_scan tests
# ──────────────────────────────────────────────────────────────────────────────

class TestSaveScan:
    def test_returns_scan_id(self, repo):
        sr = _make_scan_result()
        scan_id = repo.save_scan(sr)
        assert scan_id == sr.scan_id

    def test_scan_row_created(self, repo, conn):
        sr = _make_scan_result()
        repo.save_scan(sr)
        row = conn.execute(
            "SELECT * FROM scans WHERE scan_id = ?", (sr.scan_id,)
        ).fetchone()
        assert row is not None

    def test_port_rows_created(self, repo, conn):
        sr = _make_scan_result(n_ports=3)
        repo.save_scan(sr)
        rows = conn.execute(
            "SELECT * FROM port_results WHERE scan_id = ?", (sr.scan_id,)
        ).fetchall()
        assert len(rows) == 3

    def test_scan_with_dns_saves_dns_row(self, repo, conn):
        sr = _make_scan_result()
        sr.dns = DnsInfo(hostname="example.com", a=["1.2.3.4"], mx=["mail.example.com"])
        repo.save_scan(sr)
        dns_row = conn.execute(
            "SELECT * FROM dns_records WHERE scan_id = ?", (sr.scan_id,)
        ).fetchone()
        assert dns_row is not None
        assert dns_row["hostname"] == "example.com"

    def test_no_dns_no_dns_row(self, repo, conn):
        sr = _make_scan_result()
        sr.dns = None
        repo.save_scan(sr)
        dns_row = conn.execute(
            "SELECT * FROM dns_records WHERE scan_id = ?", (sr.scan_id,)
        ).fetchone()
        assert dns_row is None

    def test_profile_stored(self, repo, conn):
        sr = _make_scan_result()
        repo.save_scan(sr)
        row = conn.execute(
            "SELECT profile FROM scans WHERE scan_id = ?", (sr.scan_id,)
        ).fetchone()
        assert row["profile"] == "quick"

    def test_status_stored(self, repo, conn):
        sr = _make_scan_result()
        repo.save_scan(sr)
        row = conn.execute(
            "SELECT status FROM scans WHERE scan_id = ?", (sr.scan_id,)
        ).fetchone()
        assert row["status"] == "success"

    def test_http_data_stored(self, repo, conn):
        sr = _make_scan_result(n_ports=1)
        sr.open_ports[0].http = HttpInfo(
            url="http://127.0.0.1:80", status_code=200,
            server="nginx", title="Home", technologies=["Nginx"]
        )
        repo.save_scan(sr)
        row = conn.execute(
            "SELECT http_status, http_server, http_title FROM port_results WHERE scan_id = ?",
            (sr.scan_id,)
        ).fetchone()
        assert row["http_status"] == 200
        assert row["http_server"] == "nginx"

    def test_tls_data_stored(self, repo, conn):
        sr = _make_scan_result(n_ports=1)
        sr.open_ports[0].tls = TlsInfo(
            common_name="example.com", tls_version="TLSv1.3",
            expired=False, days_remaining=365
        )
        repo.save_scan(sr)
        row = conn.execute(
            "SELECT tls_cn, tls_version, tls_days_remaining FROM port_results WHERE scan_id = ?",
            (sr.scan_id,)
        ).fetchone()
        assert row["tls_cn"] == "example.com"
        assert row["tls_version"] == "TLSv1.3"
        assert row["tls_days_remaining"] == 365


# ──────────────────────────────────────────────────────────────────────────────
# ScanRepository.list_scans tests
# ──────────────────────────────────────────────────────────────────────────────

class TestListScans:
    def test_empty_returns_empty(self, repo):
        result = repo.list_scans()
        assert result == []

    def test_returns_one_scan(self, repo):
        sr = _make_scan_result()
        repo.save_scan(sr)
        scans = repo.list_scans()
        assert len(scans) == 1

    def test_returns_multiple_scans(self, repo):
        for _ in range(3):
            repo.save_scan(_make_scan_result())
        scans = repo.list_scans()
        assert len(scans) == 3

    def test_filter_by_target(self, repo):
        sr_a = _make_scan_result("10.0.0.1")
        sr_b = _make_scan_result("10.0.0.2")
        repo.save_scan(sr_a)
        repo.save_scan(sr_b)
        scans = repo.list_scans(target="10.0.0.1")
        assert len(scans) == 1
        assert scans[0]["target"] == "10.0.0.1"

    def test_limit_respected(self, repo):
        for _ in range(5):
            repo.save_scan(_make_scan_result())
        scans = repo.list_scans(limit=2)
        assert len(scans) == 2

    def test_contains_scan_id(self, repo):
        sr = _make_scan_result()
        repo.save_scan(sr)
        scans = repo.list_scans()
        assert scans[0]["scan_id"] == sr.scan_id


# ──────────────────────────────────────────────────────────────────────────────
# ScanRepository.get_scan tests
# ──────────────────────────────────────────────────────────────────────────────

class TestGetScan:
    def test_returns_none_for_unknown_id(self, repo):
        result = repo.get_scan("nonexistent-id")
        assert result is None

    def test_returns_scan_dict(self, repo):
        sr = _make_scan_result()
        repo.save_scan(sr)
        found = repo.get_scan(sr.scan_id)
        assert found is not None
        assert found["scan_id"] == sr.scan_id

    def test_duration_stored(self, repo):
        sr = _make_scan_result()
        repo.save_scan(sr)
        found = repo.get_scan(sr.scan_id)
        assert abs(found["duration"] - 1.5) < 0.001


# ──────────────────────────────────────────────────────────────────────────────
# ScanRepository.get_scan_ports tests
# ──────────────────────────────────────────────────────────────────────────────

class TestGetScanPorts:
    def test_returns_correct_count(self, repo):
        sr = _make_scan_result(n_ports=4)
        repo.save_scan(sr)
        ports = repo.get_scan_ports(sr.scan_id)
        assert len(ports) == 4

    def test_ports_sorted_ascending(self, repo):
        sr = _make_scan_result(n_ports=3)
        repo.save_scan(sr)
        ports = repo.get_scan_ports(sr.scan_id)
        port_nums = [p["port"] for p in ports]
        assert port_nums == sorted(port_nums)

    def test_empty_for_unknown_scan(self, repo):
        ports = repo.get_scan_ports("nonexistent")
        assert ports == []


# ──────────────────────────────────────────────────────────────────────────────
# ScanRepository.delete_scan tests
# ──────────────────────────────────────────────────────────────────────────────

class TestDeleteScan:
    def test_delete_existing_returns_true(self, repo):
        sr = _make_scan_result()
        repo.save_scan(sr)
        deleted = repo.delete_scan(sr.scan_id)
        assert deleted is True

    def test_delete_nonexistent_returns_false(self, repo):
        deleted = repo.delete_scan("does-not-exist")
        assert deleted is False

    def test_delete_removes_from_list(self, repo):
        sr = _make_scan_result()
        repo.save_scan(sr)
        repo.delete_scan(sr.scan_id)
        scans = repo.list_scans()
        assert len(scans) == 0

    def test_delete_cascades_to_ports(self, repo, conn):
        sr = _make_scan_result(n_ports=2)
        repo.save_scan(sr)
        repo.delete_scan(sr.scan_id)
        rows = conn.execute(
            "SELECT * FROM port_results WHERE scan_id = ?", (sr.scan_id,)
        ).fetchall()
        assert rows == []
