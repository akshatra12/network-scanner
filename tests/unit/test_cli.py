"""
tests/unit/test_cli.py — Unit tests for recon/cli/parser.py

Tests cover:
  - build_parser() creates a valid ArgumentParser
  - 'reconx scan' subcommand parses target correctly
  - 'reconx scan' profile flag accepted
  - 'reconx scan' port flags parsed
  - 'reconx history' flags parsed
  - 'reconx show' scan_id parsed
  - 'reconx compare' both scan IDs parsed
  - Unknown command raises SystemExit
  - --version flag exits cleanly
  - --help flag exits cleanly
"""

import pytest
import sys
from unittest.mock import patch, MagicMock

from recon.cli.parser import build_parser, main


# ──────────────────────────────────────────────────────────────────────────────
# Parser construction tests
# ──────────────────────────────────────────────────────────────────────────────

class TestBuildParser:
    def test_returns_argument_parser(self):
        import argparse
        parser = build_parser()
        assert isinstance(parser, argparse.ArgumentParser)

    def test_prog_is_reconx(self):
        parser = build_parser()
        assert parser.prog == "reconx"


# ──────────────────────────────────────────────────────────────────────────────
# Subcommand parsing tests
# ──────────────────────────────────────────────────────────────────────────────

class TestScanSubcommand:
    def _parse(self, *args):
        return build_parser().parse_args(["scan"] + list(args))

    def test_target_parsed(self):
        args = self._parse("example.com")
        assert args.target == "example.com"

    def test_ip_target_parsed(self):
        args = self._parse("192.168.1.1")
        assert args.target == "192.168.1.1"

    def test_cidr_target_parsed(self):
        args = self._parse("192.168.1.0/24")
        assert args.target == "192.168.1.0/24"

    def test_profile_flag(self):
        args = self._parse("example.com", "--profile", "quick")
        assert args.profile == "quick"

    def test_ports_flag(self):
        args = self._parse("example.com", "-p", "22,80,443")
        assert args.ports == "22,80,443"

    def test_all_flag(self):
        args = self._parse("example.com", "--all")
        assert args.all is True

    def test_banner_flag(self):
        args = self._parse("example.com", "--banner")
        assert args.banner is True

    def test_dns_flag(self):
        args = self._parse("example.com", "--dns")
        assert args.dns is True

    def test_ssl_flag(self):
        args = self._parse("example.com", "--ssl")
        assert args.ssl is True

    def test_http_flag(self):
        args = self._parse("example.com", "--http")
        assert args.http is True

    def test_json_flag(self):
        args = self._parse("example.com", "--json")
        assert args.json is True

    def test_csv_flag(self):
        args = self._parse("example.com", "--csv")
        assert args.csv is True

    def test_html_flag(self):
        args = self._parse("example.com", "--html")
        assert args.html is True

    def test_workers_flag(self):
        args = self._parse("example.com", "--workers", "25")
        assert args.workers == 25

    def test_timeout_flag(self):
        args = self._parse("example.com", "--timeout", "1.5")
        assert args.timeout == pytest.approx(1.5)

    def test_proxy_flag(self):
        args = self._parse("example.com", "--proxy", "socks5://127.0.0.1:9050")
        assert args.proxy == "socks5://127.0.0.1:9050"

    def test_skip_discovery_flag(self):
        args = self._parse("example.com", "--skip-discovery")
        assert args.skip_discovery is True

    def test_default_no_discovery_skip(self):
        args = self._parse("example.com")
        assert args.skip_discovery is False

    def test_output_dir_flag(self):
        args = self._parse("example.com", "--output-dir", "my_reports")
        assert args.output_dir == "my_reports"

    def test_verbose_flag(self):
        args = build_parser().parse_args(["-v", "scan", "example.com"])
        assert args.verbose is True


class TestHistorySubcommand:
    def _parse(self, *args):
        return build_parser().parse_args(["history"] + list(args))

    def test_no_args(self):
        args = self._parse()
        assert args.command == "history"

    def test_target_filter(self):
        args = self._parse("--target", "example.com")
        assert args.target == "example.com"

    def test_limit_flag(self):
        args = self._parse("--limit", "5")
        assert args.limit == 5

    def test_default_limit(self):
        args = self._parse()
        assert args.limit == 20


class TestShowSubcommand:
    def _parse(self, *args):
        return build_parser().parse_args(["show"] + list(args))

    def test_scan_id_parsed(self):
        args = self._parse("abc-123-def")
        assert args.scan_id == "abc-123-def"


class TestCompareSubcommand:
    def _parse(self, *args):
        return build_parser().parse_args(["compare"] + list(args))

    def test_both_ids_parsed(self):
        args = self._parse("scan-id-a", "scan-id-b")
        assert args.scan_a == "scan-id-a"
        assert args.scan_b == "scan-id-b"


# ──────────────────────────────────────────────────────────────────────────────
# Error cases
# ──────────────────────────────────────────────────────────────────────────────

class TestParserErrors:
    def test_no_subcommand_exits(self):
        with pytest.raises(SystemExit):
            build_parser().parse_args([])

    def test_scan_no_target_exits(self):
        with pytest.raises(SystemExit):
            build_parser().parse_args(["scan"])

    def test_invalid_profile_exits(self):
        with pytest.raises(SystemExit):
            build_parser().parse_args(["scan", "example.com", "--profile", "invalid"])


# ──────────────────────────────────────────────────────────────────────────────
# main() entry point tests
# ──────────────────────────────────────────────────────────────────────────────

class TestMainEntryPoint:
    def test_version_exits_zero(self):
        with pytest.raises(SystemExit) as exc_info:
            main(["--version"])
        assert exc_info.value.code == 0

    def test_help_exits_zero(self):
        with pytest.raises(SystemExit) as exc_info:
            main(["--help"])
        assert exc_info.value.code == 0

    def test_scan_help_exits_zero(self):
        with pytest.raises(SystemExit) as exc_info:
            main(["scan", "--help"])
        assert exc_info.value.code == 0
