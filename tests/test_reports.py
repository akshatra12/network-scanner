"""
test_reports.py - Unit tests for recon.reports

Tests cover:
    - JSON report generation and content
    - CSV report generation with all columns
    - HTML report generation and key content validation
    - console_report() does not raise exceptions
    - ReportData dataclass defaults
    - Edge cases: empty open_ports, bytes in banners (JSON encoder)
"""

import csv
import io
import json
import os
import sys
import pytest

from recon.reports import ReportData, console_report, csv_report, html_report, json_report


# ──────────────────────────────────────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def full_report():
    """A ReportData object populated with representative data."""
    return ReportData(
        target="example.com",
        ip="93.184.216.34",
        start_time="2026-07-10 12:00:00",
        duration=5.5,
        total_ports_scanned=100,
        open_ports=[80, 443],
        services={80: "HTTP", 443: "HTTPS"},
        banners={
            80: {"decoded": "Apache/2.4.41", "raw": b"Apache/2.4.41"},
        },
        http_data={
            80: {
                "status_code": 200,
                "server": "Apache/2.4.41 (Ubuntu)",
                "title": "Example Domain",
                "technologies": ["Apache", "PHP"],
                "redirect_chain": [],
                "headers": {
                    "Server": "Apache/2.4.41",
                    "Strict-Transport-Security": "max-age=31536000",
                    "X-Frame-Options": "DENY",
                },
                "cookies": [],
                "error": None,
            }
        },
        ssl_data={
            443: {
                "common_name": "example.com",
                "issuer": {"O": "DigiCert Inc", "CN": "DigiCert CA"},
                "tls_version": "TLSv1.3",
                "cipher": "TLS_AES_256_GCM_SHA384 (TLSv1.3, 256 bits)",
                "not_after": "Jul  1 00:00:00 2099 GMT",
                "days_remaining": 26280,
                "expired": False,
                "expiry_warning": False,
                "sans": ["example.com", "www.example.com"],
                "error": None,
            }
        },
        dns_data={
            "hostname": "example.com",
            "a": ["93.184.216.34"],
            "aaaa": ["2606:2800:220:1:248:1893:25c8:1946"],
            "mx": [],
            "ns": ["a.iana-servers.net", "b.iana-servers.net"],
            "txt": [],
            "cname": [],
            "ptr": [],
            "error": None,
        },
        errors=[],
    )


@pytest.fixture
def empty_report():
    """A ReportData with no open ports (edge case)."""
    return ReportData(
        target="192.168.1.1",
        ip="192.168.1.1",
        start_time="2026-07-10 09:00:00",
        duration=1.2,
        total_ports_scanned=15,
    )


# ──────────────────────────────────────────────────────────────────────────────
# ReportData dataclass
# ──────────────────────────────────────────────────────────────────────────────

class TestReportDataDefaults:
    def test_open_ports_default_empty(self):
        r = ReportData(target="t", ip="1.2.3.4", start_time="", duration=0, total_ports_scanned=0)
        assert r.open_ports == []

    def test_errors_default_empty(self):
        r = ReportData(target="t", ip="1.2.3.4", start_time="", duration=0, total_ports_scanned=0)
        assert r.errors == []

    def test_dns_data_default_none(self):
        r = ReportData(target="t", ip="1.2.3.4", start_time="", duration=0, total_ports_scanned=0)
        assert r.dns_data is None


# ──────────────────────────────────────────────────────────────────────────────
# JSON Report
# ──────────────────────────────────────────────────────────────────────────────

class TestJsonReport:
    def test_file_is_created(self, full_report, tmp_path):
        out = str(tmp_path / "report.json")
        json_report(full_report, out)
        assert os.path.exists(out)

    def test_target_in_output(self, full_report, tmp_path):
        out = str(tmp_path / "report.json")
        json_report(full_report, out)
        with open(out) as fh:
            data = json.load(fh)
        assert data["target"] == "example.com"

    def test_open_ports_in_output(self, full_report, tmp_path):
        out = str(tmp_path / "report.json")
        json_report(full_report, out)
        with open(out) as fh:
            data = json.load(fh)
        assert data["open_ports"] == [80, 443]

    def test_duration_preserved(self, full_report, tmp_path):
        out = str(tmp_path / "report.json")
        json_report(full_report, out)
        with open(out) as fh:
            data = json.load(fh)
        assert data["duration"] == pytest.approx(5.5)

    def test_bytes_in_banner_are_encoded(self, full_report, tmp_path):
        """Bytes in banner.raw must not crash the JSON serialiser."""
        out = str(tmp_path / "report_bytes.json")
        json_report(full_report, out)
        # If no exception raised, bytes were handled
        assert os.path.exists(out)

    def test_empty_report_serialises(self, empty_report, tmp_path):
        out = str(tmp_path / "empty.json")
        json_report(empty_report, out)
        with open(out) as fh:
            data = json.load(fh)
        assert data["open_ports"] == []


# ──────────────────────────────────────────────────────────────────────────────
# CSV Report
# ──────────────────────────────────────────────────────────────────────────────

class TestCsvReport:
    def test_file_is_created(self, full_report, tmp_path):
        out = str(tmp_path / "report.csv")
        csv_report(full_report, out)
        assert os.path.exists(out)

    def test_row_count(self, full_report, tmp_path):
        """Header + one row per open port."""
        out = str(tmp_path / "report.csv")
        csv_report(full_report, out)
        with open(out, newline="") as fh:
            rows = list(csv.reader(fh))
        assert len(rows) == 3  # header + port 80 + port 443

    def test_header_row_correct(self, full_report, tmp_path):
        out = str(tmp_path / "report.csv")
        csv_report(full_report, out)
        with open(out, newline="") as fh:
            header = next(csv.reader(fh))
        assert "Port" in header
        assert "Service" in header
        assert "SSL_CN" in header

    def test_http_data_in_row(self, full_report, tmp_path):
        out = str(tmp_path / "report.csv")
        csv_report(full_report, out)
        with open(out, newline="") as fh:
            reader = csv.DictReader(fh)
            rows = list(reader)
        port_80 = next(r for r in rows if r["Port"] == "80")
        assert port_80["HTTP_Status"] == "200"
        assert "Apache" in port_80["HTTP_Technologies"]

    def test_ssl_cn_in_row(self, full_report, tmp_path):
        out = str(tmp_path / "report.csv")
        csv_report(full_report, out)
        with open(out, newline="") as fh:
            reader = csv.DictReader(fh)
            rows = list(reader)
        port_443 = next(r for r in rows if r["Port"] == "443")
        assert port_443["SSL_CN"] == "example.com"

    def test_empty_report_only_header(self, empty_report, tmp_path):
        out = str(tmp_path / "empty.csv")
        csv_report(empty_report, out)
        with open(out, newline="") as fh:
            rows = list(csv.reader(fh))
        assert len(rows) == 1  # header only


# ──────────────────────────────────────────────────────────────────────────────
# HTML Report
# ──────────────────────────────────────────────────────────────────────────────

class TestHtmlReport:
    def test_file_is_created(self, full_report, tmp_path):
        out = str(tmp_path / "report.html")
        html_report(full_report, out)
        assert os.path.exists(out)

    def test_target_in_title(self, full_report, tmp_path):
        out = str(tmp_path / "report.html")
        html_report(full_report, out)
        content = open(out, encoding="utf-8").read()
        assert "example.com" in content

    def test_port_numbers_present(self, full_report, tmp_path):
        out = str(tmp_path / "report.html")
        html_report(full_report, out)
        content = open(out, encoding="utf-8").read()
        assert "80" in content
        assert "443" in content

    def test_ssl_cn_present(self, full_report, tmp_path):
        out = str(tmp_path / "report.html")
        html_report(full_report, out)
        content = open(out, encoding="utf-8").read()
        assert "example.com" in content

    def test_dns_section_present(self, full_report, tmp_path):
        out = str(tmp_path / "report.html")
        html_report(full_report, out)
        content = open(out, encoding="utf-8").read()
        assert "93.184.216.34" in content

    def test_no_open_ports_message(self, empty_report, tmp_path):
        out = str(tmp_path / "empty.html")
        html_report(empty_report, out)
        content = open(out, encoding="utf-8").read()
        assert "No open ports" in content

    def test_html_structure_valid(self, full_report, tmp_path):
        """Basic sanity: output should start with <!DOCTYPE html>."""
        out = str(tmp_path / "report.html")
        html_report(full_report, out)
        content = open(out, encoding="utf-8").read()
        assert content.strip().startswith("<!DOCTYPE html>")


# ──────────────────────────────────────────────────────────────────────────────
# Console Report
# ──────────────────────────────────────────────────────────────────────────────

class TestConsoleReport:
    def test_does_not_raise_with_full_data(self, full_report, capsys):
        console_report(full_report)  # should not raise

    def test_does_not_raise_with_empty_data(self, empty_report, capsys):
        console_report(empty_report)

    def test_target_printed(self, full_report, capsys):
        console_report(full_report)
        captured = capsys.readouterr()
        assert "example.com" in captured.out

    def test_no_open_ports_message(self, empty_report, capsys):
        console_report(empty_report)
        captured = capsys.readouterr()
        assert "No open ports" in captured.out


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
