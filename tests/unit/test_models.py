"""
tests/unit/test_models.py — Unit tests for recon/core/models.py

Tests cover:
  - Target dataclass construction and display_name()
  - PortResult defaults and optional fields
  - ScanResult convenience methods
  - ScanSummary aggregation helpers
  - ComparisonResult summary helpers
  - Enum string values
  - dataclasses.asdict() round-trip (JSON serialisability)
"""

import json
import uuid
from dataclasses import asdict

import pytest

from recon.core.models import (
    ComparisonResult,
    DnsInfo,
    HostState,
    HttpInfo,
    PortChange,
    PortResult,
    PortState,
    ScanMetrics,
    ScanResult,
    ScanStatus,
    ScanSummary,
    ServiceInfo,
    Target,
    TargetType,
    TlsInfo,
)


# ──────────────────────────────────────────────────────────────────────────────
# Target tests
# ──────────────────────────────────────────────────────────────────────────────

class TestTarget:
    def test_hostname_display_name(self):
        t = Target(raw="example.com", host="example.com", target_type=TargetType.HOSTNAME)
        assert t.display_name() == "example.com"

    def test_ipv4_display_name(self):
        t = Target(raw="192.168.1.1", host="192.168.1.1", target_type=TargetType.IPV4,
                   ip="192.168.1.1")
        assert t.display_name() == "192.168.1.1"

    def test_cidr_display_name(self):
        t = Target(raw="192.168.1.0/24", host="192.168.1.0",
                   target_type=TargetType.CIDR, cidr="192.168.1.0/24")
        assert "192.168.1.0" in t.display_name()
        assert "192.168.1.0/24" in t.display_name()

    def test_ip_defaults_to_none(self):
        t = Target(raw="example.com", host="example.com", target_type=TargetType.HOSTNAME)
        assert t.ip is None

    def test_cidr_defaults_to_none_for_hostname(self):
        t = Target(raw="example.com", host="example.com", target_type=TargetType.HOSTNAME)
        assert t.cidr is None

    def test_target_type_enum_values(self):
        assert TargetType.HOSTNAME == "hostname"
        assert TargetType.IPV4 == "ipv4"
        assert TargetType.CIDR == "cidr"


# ──────────────────────────────────────────────────────────────────────────────
# PortResult tests
# ──────────────────────────────────────────────────────────────────────────────

class TestPortResult:
    def test_default_protocol_is_tcp(self):
        pr = PortResult(port=80)
        assert pr.protocol == "tcp"

    def test_default_state_is_open(self):
        pr = PortResult(port=80)
        assert pr.state == PortState.OPEN

    def test_default_service_is_unknown(self):
        pr = PortResult(port=80)
        assert pr.service.name == "Unknown"

    def test_port_number_preserved(self):
        pr = PortResult(port=8080)
        assert pr.port == 8080

    def test_banner_optional(self):
        pr = PortResult(port=22)
        assert pr.banner is None

    def test_http_info_attached(self):
        http = HttpInfo(url="http://localhost:80", status_code=200)
        pr = PortResult(port=80, http=http)
        assert pr.http is not None
        assert pr.http.status_code == 200

    def test_tls_info_attached(self):
        tls = TlsInfo(common_name="example.com")
        pr = PortResult(port=443, tls=tls)
        assert pr.tls.common_name == "example.com"

    def test_port_state_values(self):
        assert PortState.OPEN == "open"
        assert PortState.CLOSED == "closed"
        assert PortState.FILTERED == "filtered"
        assert PortState.ERROR == "error"


# ──────────────────────────────────────────────────────────────────────────────
# ServiceInfo tests
# ──────────────────────────────────────────────────────────────────────────────

class TestServiceInfo:
    def test_defaults(self):
        s = ServiceInfo()
        assert s.name == "Unknown"
        assert s.version is None
        assert s.confidence == "port"

    def test_custom_service(self):
        s = ServiceInfo(name="SSH", version="OpenSSH_9.6", confidence="banner")
        assert s.name == "SSH"
        assert s.confidence == "banner"


# ──────────────────────────────────────────────────────────────────────────────
# ScanResult tests
# ──────────────────────────────────────────────────────────────────────────────

class TestScanResult:
    def _make_target(self) -> Target:
        return Target(raw="127.0.0.1", host="127.0.0.1", target_type=TargetType.IPV4,
                      ip="127.0.0.1")

    def test_scan_id_is_uuid(self):
        sr = ScanResult(target=self._make_target())
        # Should not raise
        parsed = uuid.UUID(sr.scan_id)
        assert str(parsed) == sr.scan_id

    def test_scan_id_unique_per_instance(self):
        t = self._make_target()
        sr1 = ScanResult(target=t)
        sr2 = ScanResult(target=t)
        assert sr1.scan_id != sr2.scan_id

    def test_open_port_numbers_empty(self):
        sr = ScanResult(target=self._make_target())
        assert sr.open_port_numbers() == []

    def test_open_port_numbers_sorted(self):
        t = self._make_target()
        sr = ScanResult(target=t)
        sr.open_ports = [PortResult(port=443), PortResult(port=22), PortResult(port=80)]
        assert sr.open_port_numbers() == [22, 80, 443]

    def test_get_port_found(self):
        t = self._make_target()
        sr = ScanResult(target=t)
        pr = PortResult(port=80)
        sr.open_ports = [pr, PortResult(port=443)]
        assert sr.get_port(80) is pr

    def test_get_port_not_found(self):
        sr = ScanResult(target=self._make_target())
        assert sr.get_port(9999) is None

    def test_default_status_is_success(self):
        sr = ScanResult(target=self._make_target())
        assert sr.status == ScanStatus.SUCCESS

    def test_host_state_default_unknown(self):
        sr = ScanResult(target=self._make_target())
        assert sr.host_state == HostState.UNKNOWN

    def test_errors_default_empty(self):
        sr = ScanResult(target=self._make_target())
        assert sr.errors == []


# ──────────────────────────────────────────────────────────────────────────────
# ScanSummary tests
# ──────────────────────────────────────────────────────────────────────────────

class TestScanSummary:
    def _make_result(self, n_open: int, status: ScanStatus = ScanStatus.SUCCESS) -> ScanResult:
        t = Target(raw="127.0.0.1", host="127.0.0.1", target_type=TargetType.IPV4)
        sr = ScanResult(target=t, status=status)
        sr.open_ports = [PortResult(port=p) for p in range(80, 80 + n_open)]
        return sr

    def test_total_open_ports(self):
        ss = ScanSummary()
        ss.results = [self._make_result(2), self._make_result(3)]
        assert ss.total_open_ports() == 5

    def test_successful_hosts_excludes_failed(self):
        ss = ScanSummary()
        r_ok = self._make_result(1, ScanStatus.SUCCESS)
        r_fail = self._make_result(0, ScanStatus.FAILED)
        r_partial = self._make_result(1, ScanStatus.PARTIAL)
        ss.results = [r_ok, r_fail, r_partial]
        ok = ss.successful_hosts()
        assert r_ok in ok
        assert r_partial in ok
        assert r_fail not in ok

    def test_summary_id_is_uuid(self):
        ss = ScanSummary()
        uuid.UUID(ss.summary_id)  # raises if invalid


# ──────────────────────────────────────────────────────────────────────────────
# ComparisonResult tests
# ──────────────────────────────────────────────────────────────────────────────

class TestComparisonResult:
    def test_has_changes_true_new_ports(self):
        cr = ComparisonResult(scan_a_id="a", scan_b_id="b", target="host")
        cr.new_ports = [PortChange(port=443, protocol="tcp", service_name="HTTPS", change="new")]
        assert cr.has_changes() is True

    def test_has_changes_true_removed_ports(self):
        cr = ComparisonResult(scan_a_id="a", scan_b_id="b", target="host")
        cr.removed_ports = [PortChange(port=23, protocol="tcp", service_name="Telnet", change="removed")]
        assert cr.has_changes() is True

    def test_has_changes_false_unchanged_only(self):
        cr = ComparisonResult(scan_a_id="a", scan_b_id="b", target="host")
        cr.unchanged_ports = [PortChange(port=22, protocol="tcp", service_name="SSH", change="unchanged")]
        assert cr.has_changes() is False

    def test_summary_line_format(self):
        cr = ComparisonResult(scan_a_id="a", scan_b_id="b", target="host")
        cr.new_ports = [PortChange(port=443, protocol="tcp", service_name="HTTPS", change="new")]
        cr.unchanged_ports = [
            PortChange(port=22, protocol="tcp", service_name="SSH", change="unchanged"),
            PortChange(port=80, protocol="tcp", service_name="HTTP", change="unchanged"),
        ]
        line = cr.summary_line()
        assert "NEW=1" in line
        assert "REMOVED=0" in line
        assert "UNCHANGED=2" in line


# ──────────────────────────────────────────────────────────────────────────────
# JSON serialisability (asdict round-trip)
# ──────────────────────────────────────────────────────────────────────────────

class TestJsonSerialisation:
    def test_port_result_asdict_json(self):
        pr = PortResult(
            port=80,
            state=PortState.OPEN,
            service=ServiceInfo(name="HTTP"),
            http=HttpInfo(url="http://localhost:80", status_code=200),
        )
        d = asdict(pr)
        # Should not raise
        serialised = json.dumps(d)
        assert "\"port\": 80" in serialised or "port" in serialised

    def test_scan_result_asdict_json(self):
        t = Target(raw="127.0.0.1", host="127.0.0.1", target_type=TargetType.IPV4)
        sr = ScanResult(target=t)
        d = asdict(sr)
        serialised = json.dumps(d)
        assert "scan_id" in serialised

    def test_scan_summary_asdict_json(self):
        ss = ScanSummary(profile="quick")
        d = asdict(ss)
        serialised = json.dumps(d)
        assert "quick" in serialised

    def test_comparison_result_asdict_json(self):
        cr = ComparisonResult(scan_a_id="a", scan_b_id="b", target="host")
        d = asdict(cr)
        serialised = json.dumps(d)
        assert "scan_a_id" in serialised


# ──────────────────────────────────────────────────────────────────────────────
# DnsInfo and TlsInfo basic tests
# ──────────────────────────────────────────────────────────────────────────────

class TestDnsInfo:
    def test_defaults(self):
        d = DnsInfo()
        assert d.a == []
        assert d.mx == []
        assert d.error is None

    def test_hostname_stored(self):
        d = DnsInfo(hostname="example.com", a=["1.2.3.4"])
        assert d.hostname == "example.com"
        assert d.a == ["1.2.3.4"]


class TestTlsInfo:
    def test_defaults(self):
        t = TlsInfo()
        assert t.expired is False
        assert t.common_name is None

    def test_expiry_warning(self):
        t = TlsInfo(days_remaining=10, expiry_warning=True)
        assert t.expiry_warning is True
        assert t.days_remaining == 10
