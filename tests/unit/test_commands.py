"""
tests/unit/test_commands.py — Unit tests for recon/cli/commands.py

All tests mock external dependencies (network, storage, orchestrator) so
no real TCP connections are made. Tests verify command handler logic,
argument handling, return codes, and output formatting.

Coverage targets:
  - cmd_history(): no results, with results, filter, database error
  - cmd_show(): not found, found with ports and DNS
  - cmd_compare(): success path, comparison error
"""

import pytest
from unittest.mock import MagicMock, patch

from recon.cli.commands import cmd_history, cmd_show, cmd_compare
from recon.config import AppConfig
from recon.exceptions import StorageError


# ── Fixtures ──────────────────────────────────────────────────────────────────

def _make_args(**kwargs):
    """Build a minimal argparse Namespace."""
    from argparse import Namespace
    defaults = {
        "target": None, "profile": None, "ports": None,
        "timeout": None, "workers": None, "proxy": None,
        "all": False, "banner": False, "dns": False,
        "http": False, "ssl": False, "json": False, "csv": False,
        "html": False, "output_dir": None, "skip_discovery": False,
        "limit": 20,
    }
    defaults.update(kwargs)
    return Namespace(**defaults)


def _make_scan_row(**overrides):
    row = {
        "scan_id": "abc-123",
        "target": "10.0.0.1",
        "resolved_ip": "10.0.0.1",
        "hostname": "10.0.0.1",
        "started_at": "2026-07-25T10:00:00",
        "finished_at": "2026-07-25T10:00:05",
        "duration": 5.0,
        "profile": "quick",
        "status": "success",
        "ports_scanned": 100,
        "open_port_count": 3,
        "host_state": "alive",
        "errors_json": "[]",
    }
    row.update(overrides)
    return row


def _make_port_row(port=80, service="HTTP"):
    return {
        "port": port, "protocol": "tcp", "state": "open",
        "service_name": service, "service_confidence": "port",
        "banner": None, "response_time": 0.05,
        "http_status": 200, "http_server": "nginx",
        "http_title": "Home", "http_technologies": "Nginx",
        "tls_cn": None, "tls_version": None,
        "tls_expired": 0, "tls_days_remaining": None, "error": None,
    }


# ── cmd_history ───────────────────────────────────────────────────────────────

class TestCmdHistory:
    def test_no_scans_returns_zero(self, capsys):
        args = _make_args()
        config = AppConfig()
        with patch("recon.cli.commands._get_repo") as mock_get_repo:
            mock_repo = MagicMock()
            mock_repo.list_scans.return_value = []
            mock_get_repo.return_value = mock_repo
            result = cmd_history(args, config)
        assert result == 0

    def test_no_scans_prints_message(self, capsys):
        args = _make_args()
        config = AppConfig()
        with patch("recon.cli.commands._get_repo") as mock_get_repo:
            mock_repo = MagicMock()
            mock_repo.list_scans.return_value = []
            mock_get_repo.return_value = mock_repo
            cmd_history(args, config)
        out = capsys.readouterr().out
        assert "No scans" in out

    def test_with_scans_returns_zero(self, capsys):
        args = _make_args(limit=20)
        config = AppConfig()
        with patch("recon.cli.commands._get_repo") as mock_get_repo:
            mock_repo = MagicMock()
            mock_repo.list_scans.return_value = [_make_scan_row()]
            mock_get_repo.return_value = mock_repo
            result = cmd_history(args, config)
        assert result == 0

    def test_with_scans_prints_table(self, capsys):
        args = _make_args(limit=20)
        config = AppConfig()
        with patch("recon.cli.commands._get_repo") as mock_get_repo:
            mock_repo = MagicMock()
            mock_repo.list_scans.return_value = [_make_scan_row()]
            mock_get_repo.return_value = mock_repo
            cmd_history(args, config)
        out = capsys.readouterr().out
        assert "10.0.0.1" in out
        assert "quick" in out

    def test_storage_error_returns_one(self, capsys):
        args = _make_args()
        config = AppConfig()
        with patch("recon.cli.commands._get_repo") as mock_get_repo:
            mock_repo = MagicMock()
            mock_repo.list_scans.side_effect = StorageError("db error")
            mock_get_repo.return_value = mock_repo
            result = cmd_history(args, config)
        assert result == 1

    def test_target_filter_forwarded(self, capsys):
        args = _make_args(target="10.0.0.1", limit=10)
        config = AppConfig()
        with patch("recon.cli.commands._get_repo") as mock_get_repo:
            mock_repo = MagicMock()
            mock_repo.list_scans.return_value = []
            mock_get_repo.return_value = mock_repo
            cmd_history(args, config)
        mock_repo.list_scans.assert_called_once_with(target="10.0.0.1", limit=10)


# ── cmd_show ──────────────────────────────────────────────────────────────────

class TestCmdShow:
    def test_scan_not_found_returns_one(self, capsys):
        args = _make_args(scan_id="nonexistent-id")
        config = AppConfig()
        with patch("recon.cli.commands._get_repo") as mock_get_repo:
            mock_repo = MagicMock()
            mock_repo.get_scan.return_value = None
            mock_get_repo.return_value = mock_repo
            result = cmd_show(args, config)
        assert result == 1

    def test_scan_not_found_prints_error(self, capsys):
        args = _make_args(scan_id="nonexistent-id")
        config = AppConfig()
        with patch("recon.cli.commands._get_repo") as mock_get_repo:
            mock_repo = MagicMock()
            mock_repo.get_scan.return_value = None
            mock_get_repo.return_value = mock_repo
            cmd_show(args, config)
        out = capsys.readouterr().out
        assert "not found" in out

    def test_scan_found_returns_zero(self, capsys):
        args = _make_args(scan_id="abc-123")
        config = AppConfig()
        with patch("recon.cli.commands._get_repo") as mock_get_repo:
            mock_repo = MagicMock()
            mock_repo.get_scan.return_value = _make_scan_row()
            mock_repo.get_scan_ports.return_value = [_make_port_row()]
            mock_repo.get_scan_dns.return_value = None
            mock_get_repo.return_value = mock_repo
            result = cmd_show(args, config)
        assert result == 0

    def test_scan_found_prints_target(self, capsys):
        args = _make_args(scan_id="abc-123")
        config = AppConfig()
        with patch("recon.cli.commands._get_repo") as mock_get_repo:
            mock_repo = MagicMock()
            mock_repo.get_scan.return_value = _make_scan_row()
            mock_repo.get_scan_ports.return_value = [_make_port_row(80, "HTTP")]
            mock_repo.get_scan_dns.return_value = None
            mock_get_repo.return_value = mock_repo
            cmd_show(args, config)
        out = capsys.readouterr().out
        assert "10.0.0.1" in out

    def test_scan_shows_open_ports(self, capsys):
        args = _make_args(scan_id="abc-123")
        config = AppConfig()
        with patch("recon.cli.commands._get_repo") as mock_get_repo:
            mock_repo = MagicMock()
            mock_repo.get_scan.return_value = _make_scan_row()
            mock_repo.get_scan_ports.return_value = [_make_port_row(443, "HTTPS")]
            mock_repo.get_scan_dns.return_value = None
            mock_get_repo.return_value = mock_repo
            cmd_show(args, config)
        out = capsys.readouterr().out
        assert "443" in out
        assert "HTTPS" in out

    def test_scan_with_dns_shows_dns(self, capsys):
        args = _make_args(scan_id="abc-123")
        config = AppConfig()
        with patch("recon.cli.commands._get_repo") as mock_get_repo:
            mock_repo = MagicMock()
            mock_repo.get_scan.return_value = _make_scan_row()
            mock_repo.get_scan_ports.return_value = []
            mock_repo.get_scan_dns.return_value = {
                "hostname": "example.com",
                "a_records": ["1.2.3.4"],
            }
            mock_get_repo.return_value = mock_repo
            cmd_show(args, config)
        out = capsys.readouterr().out
        assert "example.com" in out

    def test_storage_error_returns_one(self, capsys):
        args = _make_args(scan_id="abc-123")
        config = AppConfig()
        with patch("recon.cli.commands._get_repo") as mock_get_repo:
            mock_repo = MagicMock()
            mock_repo.get_scan.side_effect = StorageError("db error")
            mock_get_repo.return_value = mock_repo
            result = cmd_show(args, config)
        assert result == 1


# ── cmd_compare ───────────────────────────────────────────────────────────────

class TestCmdCompare:
    def _make_comparison(self):
        from recon.core.models import ComparisonResult, PortChange
        return ComparisonResult(
            scan_a_id="id-a",
            scan_b_id="id-b",
            target="10.0.0.1",
            new_ports=[PortChange(port=443, protocol="tcp",
                                  service_name="HTTPS", change="new")],
            removed_ports=[],
            unchanged_ports=[PortChange(port=22, protocol="tcp",
                                        service_name="SSH", change="unchanged")],
            compared_at="2026-07-25T10:00:00+00:00",
        )

    def test_successful_compare_returns_zero(self, capsys):
        args = _make_args(scan_a="id-a", scan_b="id-b")
        config = AppConfig()
        with patch("recon.cli.commands._get_repo") as mock_get_repo, \
             patch("recon.cli.commands.compare_scans") as mock_compare:
            mock_compare.return_value = self._make_comparison()
            result = cmd_compare(args, config)
        assert result == 0

    def test_compare_output_contains_new_port(self, capsys):
        args = _make_args(scan_a="id-a", scan_b="id-b")
        config = AppConfig()
        with patch("recon.cli.commands._get_repo") as mock_get_repo, \
             patch("recon.cli.commands.compare_scans") as mock_compare:
            mock_compare.return_value = self._make_comparison()
            cmd_compare(args, config)
        out = capsys.readouterr().out
        assert "443" in out

    def test_compare_storage_error_returns_one(self, capsys):
        args = _make_args(scan_a="id-a", scan_b="id-b")
        config = AppConfig()
        with patch("recon.cli.commands._get_repo") as mock_get_repo, \
             patch("recon.cli.commands.compare_scans") as mock_compare:
            mock_compare.side_effect = StorageError("scan not found")
            result = cmd_compare(args, config)
        assert result == 1

    def test_compare_calls_compare_scans_with_ids(self, capsys):
        args = _make_args(scan_a="scan-id-a", scan_b="scan-id-b")
        config = AppConfig()
        with patch("recon.cli.commands._get_repo") as mock_get_repo, \
             patch("recon.cli.commands.compare_scans") as mock_compare:
            mock_compare.return_value = self._make_comparison()
            cmd_compare(args, config)
        mock_compare.assert_called_once()
        call_args = mock_compare.call_args[0]
        assert call_args[0] == "scan-id-a"
        assert call_args[1] == "scan-id-b"
