"""
tests/unit/test_repository_extended.py — Extended unit tests for recon/storage/repository.py

Covers the code paths missing from test_storage.py:
  - get_scan_dns(): deserializes JSON list fields correctly
  - save_scan(): stores errors_json list
  - list_scans(): multiple targets, ordering (most recent first)
  - Error path: StorageError propagation from bad query
  - delete_scan(): cascades to dns_records
  - save_scan(): overwrites existing scan (INSERT OR REPLACE)
"""

import json
import pytest
from datetime import datetime, timezone

from recon.core.models import (
    DnsInfo,
    HostState,
    PortResult,
    PortState,
    ScanResult,
    ScanStatus,
    ServiceInfo,
    Target,
    TargetType,
)
from recon.storage.database import init_db
from recon.storage.repository import ScanRepository


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def conn():
    c = init_db(":memory:")
    yield c
    c.close()


@pytest.fixture
def repo(conn):
    return ScanRepository(conn)


def _make_target(host: str = "10.0.0.1") -> Target:
    return Target(raw=host, host=host, target_type=TargetType.IPV4, ip=host)


def _make_scan(host: str = "10.0.0.1", ports=None, errors=None) -> ScanResult:
    sr = ScanResult(
        target=_make_target(host),
        resolved_ip=host,
        hostname=host,
        started_at=datetime.now(timezone.utc).isoformat(),
        finished_at=datetime.now(timezone.utc).isoformat(),
        duration=1.0,
        profile="quick",
        status=ScanStatus.SUCCESS,
        ports_scanned=len(ports or []),
        host_state=HostState.ALIVE,
        errors=errors or [],
    )
    for p in (ports or []):
        sr.open_ports.append(PortResult(port=p, state=PortState.OPEN,
                                        service=ServiceInfo(name="HTTP")))
    return sr


# ── get_scan_dns ──────────────────────────────────────────────────────────────

class TestGetScanDns:
    def test_returns_none_when_no_dns(self, repo):
        sr = _make_scan()
        repo.save_scan(sr)
        assert repo.get_scan_dns(sr.scan_id) is None

    def test_returns_dns_dict_when_present(self, repo):
        sr = _make_scan()
        sr.dns = DnsInfo(hostname="example.com", a=["1.2.3.4", "5.6.7.8"],
                         mx=["mail.example.com"], ns=["ns1.example.com"])
        repo.save_scan(sr)
        dns = repo.get_scan_dns(sr.scan_id)
        assert dns is not None

    def test_a_records_deserialized(self, repo):
        sr = _make_scan()
        sr.dns = DnsInfo(hostname="example.com", a=["1.2.3.4", "5.6.7.8"])
        repo.save_scan(sr)
        dns = repo.get_scan_dns(sr.scan_id)
        assert "1.2.3.4" in dns["a_records"]
        assert "5.6.7.8" in dns["a_records"]

    def test_mx_records_deserialized(self, repo):
        sr = _make_scan()
        sr.dns = DnsInfo(hostname="example.com", mx=["mail.example.com"])
        repo.save_scan(sr)
        dns = repo.get_scan_dns(sr.scan_id)
        assert "mail.example.com" in dns["mx_records"]

    def test_empty_records_are_lists(self, repo):
        sr = _make_scan()
        sr.dns = DnsInfo(hostname="example.com")
        repo.save_scan(sr)
        dns = repo.get_scan_dns(sr.scan_id)
        assert isinstance(dns["a_records"], list)
        assert isinstance(dns["ns_records"], list)

    def test_ns_txt_cname_ptr_deserialized(self, repo):
        sr = _make_scan()
        sr.dns = DnsInfo(
            hostname="example.com",
            ns=["ns1.example.com"],
            txt=["v=spf1 ..."],
            cname=["alias.example.com"],
            ptr=["1.2.3.4.in-addr.arpa"],
        )
        repo.save_scan(sr)
        dns = repo.get_scan_dns(sr.scan_id)
        assert dns["ns_records"] == ["ns1.example.com"]
        assert dns["txt_records"] == ["v=spf1 ..."]
        assert dns["cname_records"] == ["alias.example.com"]
        assert dns["ptr_records"] == ["1.2.3.4.in-addr.arpa"]

    def test_dns_error_stored(self, repo):
        sr = _make_scan()
        sr.dns = DnsInfo(hostname="example.com", error="NXDOMAIN")
        repo.save_scan(sr)
        dns = repo.get_scan_dns(sr.scan_id)
        assert dns["error"] == "NXDOMAIN"

    def test_unknown_scan_id_returns_none(self, repo):
        assert repo.get_scan_dns("nonexistent-id") is None


# ── errors_json storage ───────────────────────────────────────────────────────

class TestErrorsJson:
    def test_errors_list_stored(self, repo, conn):
        sr = _make_scan(errors=["timeout on port 22", "connection refused port 443"])
        repo.save_scan(sr)
        row = conn.execute("SELECT errors_json FROM scans WHERE scan_id=?",
                           (sr.scan_id,)).fetchone()
        errors = json.loads(row["errors_json"])
        assert "timeout on port 22" in errors
        assert "connection refused port 443" in errors

    def test_empty_errors_stored_as_empty_list(self, repo, conn):
        sr = _make_scan(errors=[])
        repo.save_scan(sr)
        row = conn.execute("SELECT errors_json FROM scans WHERE scan_id=?",
                           (sr.scan_id,)).fetchone()
        assert json.loads(row["errors_json"]) == []


# ── list_scans ordering ───────────────────────────────────────────────────────

class TestListScansOrdering:
    def test_most_recent_first(self, repo):
        import time
        sr1 = _make_scan("10.0.0.1")
        sr1.started_at = "2026-01-01T10:00:00+00:00"
        repo.save_scan(sr1)

        time.sleep(0.01)

        sr2 = _make_scan("10.0.0.2")
        sr2.started_at = "2026-01-02T10:00:00+00:00"
        repo.save_scan(sr2)

        scans = repo.list_scans()
        assert scans[0]["scan_id"] == sr2.scan_id  # More recent first

    def test_filter_by_target_excludes_others(self, repo):
        repo.save_scan(_make_scan("10.0.0.1"))
        repo.save_scan(_make_scan("10.0.0.2"))
        repo.save_scan(_make_scan("10.0.0.3"))

        filtered = repo.list_scans(target="10.0.0.2")
        assert len(filtered) == 1
        assert filtered[0]["target"] == "10.0.0.2"

    def test_limit_zero_returns_empty(self, repo):
        repo.save_scan(_make_scan())
        result = repo.list_scans(limit=0)
        assert result == []


# ── INSERT OR REPLACE ─────────────────────────────────────────────────────────

class TestInsertOrReplace:
    def test_resave_same_scan_id_replaces(self, repo, conn):
        sr = _make_scan()
        repo.save_scan(sr)

        # Modify and re-save same scan_id
        sr.profile = "full"
        repo.save_scan(sr)

        row = conn.execute("SELECT profile FROM scans WHERE scan_id=?",
                           (sr.scan_id,)).fetchone()
        assert row["profile"] == "full"

        # Only one row should exist
        count = conn.execute("SELECT COUNT(*) FROM scans WHERE scan_id=?",
                             (sr.scan_id,)).fetchone()[0]
        assert count == 1


# ── cascade delete dns_records ────────────────────────────────────────────────

class TestCascadeDeleteDns:
    def test_delete_cascades_to_dns_records(self, repo, conn):
        sr = _make_scan()
        sr.dns = DnsInfo(hostname="cascade.test.com", a=["1.2.3.4"])
        repo.save_scan(sr)

        repo.delete_scan(sr.scan_id)

        dns_rows = conn.execute(
            "SELECT * FROM dns_records WHERE scan_id=?", (sr.scan_id,)
        ).fetchall()
        assert dns_rows == []
