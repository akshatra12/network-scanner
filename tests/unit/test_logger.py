"""
tests/unit/test_logger.py — Unit tests for recon/logger.py

Tests cover:
  - setup_logger(): returns a Logger, adds handlers, idempotent on repeat calls
  - get_logger(): returns Logger by name
  - sanitise_url(): credential stripping from proxy URLs
  - log_scan_started(), log_scan_complete(): lifecycle helpers log at INFO
  - log_dns_resolved(), log_discovery(): lifecycle helpers
  - log_enumeration_error(): logs at WARNING
  - log_report_saved(), log_db_operation(): log without error
"""

import logging
import os
import tempfile

import pytest

from recon.logger import (
    get_logger,
    log_db_operation,
    log_discovery,
    log_dns_resolved,
    log_enumeration_error,
    log_report_saved,
    log_scan_complete,
    log_scan_started,
    sanitise_url,
    setup_logger,
)


# ── setup_logger ──────────────────────────────────────────────────────────────

class TestSetupLogger:
    def _unique_name(self, suffix=""):
        """Generate a unique logger name for each test to avoid shared state."""
        import uuid
        return f"test_logger_{uuid.uuid4().hex[:8]}{suffix}"

    def test_returns_logger(self):
        name = self._unique_name()
        logger = setup_logger(name, log_dir=tempfile.mkdtemp())
        assert isinstance(logger, logging.Logger)

    def test_has_console_handler(self):
        name = self._unique_name()
        logger = setup_logger(name, log_dir=tempfile.mkdtemp())
        types = [type(h).__name__ for h in logger.handlers]
        assert "StreamHandler" in types

    def test_has_file_handler(self):
        name = self._unique_name()
        log_dir = tempfile.mkdtemp()
        logger = setup_logger(name, log_dir=log_dir)
        types = [type(h).__name__ for h in logger.handlers]
        assert "RotatingFileHandler" in types

    def test_log_file_created(self):
        name = self._unique_name()
        log_dir = tempfile.mkdtemp()
        setup_logger(name, log_dir=log_dir)
        assert os.path.exists(os.path.join(log_dir, "reconx.log"))

    def test_idempotent_on_repeat_calls(self):
        name = self._unique_name()
        log_dir = tempfile.mkdtemp()
        setup_logger(name, log_dir=log_dir)
        setup_logger(name, log_dir=log_dir)
        logger = logging.getLogger(name)
        # Handlers should not be duplicated
        assert len(logger.handlers) == 2   # 1 console + 1 file

    def test_debug_level_set(self):
        name = self._unique_name()
        logger = setup_logger(name, log_dir=tempfile.mkdtemp())
        assert logger.level == logging.DEBUG

    def test_console_handler_level(self):
        name = self._unique_name()
        logger = setup_logger(name, log_dir=tempfile.mkdtemp(), level=logging.WARNING)
        stream_handlers = [h for h in logger.handlers
                           if type(h).__name__ == "StreamHandler"]
        assert stream_handlers[0].level == logging.WARNING


# ── get_logger ────────────────────────────────────────────────────────────────

class TestGetLogger:
    def test_returns_logger(self):
        logger = get_logger("recon.test.unit")
        assert isinstance(logger, logging.Logger)

    def test_name_matches(self):
        logger = get_logger("recon.test.name_check")
        assert logger.name == "recon.test.name_check"


# ── sanitise_url ──────────────────────────────────────────────────────────────

class TestSanitiseUrl:
    def test_strips_user_and_password(self):
        url = "socks5://user:password@proxy.internal:1080"
        result = sanitise_url(url)
        assert "user" not in result
        assert "password" not in result
        assert "***" in result

    def test_preserves_host_and_port(self):
        url = "socks5://user:pass@proxy.internal:1080"
        result = sanitise_url(url)
        assert "proxy.internal" in result
        assert "1080" in result

    def test_http_proxy_stripped(self):
        url = "http://admin:secret@proxy.company.com:8080"
        result = sanitise_url(url)
        assert "admin" not in result
        assert "secret" not in result

    def test_no_credentials_unchanged(self):
        url = "http://proxy.example.com:3128"
        result = sanitise_url(url)
        assert result == url

    def test_url_with_only_user(self):
        url = "http://username@proxy.example.com"
        result = sanitise_url(url)
        assert "username" not in result

    def test_plain_url_no_credentials(self):
        url = "https://example.com/path"
        result = sanitise_url(url)
        assert result == url


# ── Lifecycle event helpers ───────────────────────────────────────────────────

class TestLifecycleHelpers:
    """Verify lifecycle helpers emit log records without raising."""

    @pytest.fixture
    def captured_logger(self):
        """Returns a Logger with a list-capturing handler."""
        name = f"capture_{id(self)}"
        logger = logging.getLogger(name)
        logger.setLevel(logging.DEBUG)
        records = []

        class ListHandler(logging.Handler):
            def emit(self, record):
                records.append(record)

        handler = ListHandler()
        logger.addHandler(handler)
        logger.records = records
        return logger

    def test_log_scan_started(self, captured_logger):
        log_scan_started(captured_logger, "192.168.1.1", 100)
        assert len(captured_logger.records) == 1
        assert "SCAN STARTED" in captured_logger.records[0].getMessage()
        assert captured_logger.records[0].levelno == logging.INFO

    def test_log_scan_complete(self, captured_logger):
        log_scan_complete(captured_logger, "192.168.1.1", 5, 1.23)
        assert len(captured_logger.records) == 1
        msg = captured_logger.records[0].getMessage()
        assert "SCAN COMPLETE" in msg
        assert "5" in msg

    def test_log_dns_resolved(self, captured_logger):
        log_dns_resolved(captured_logger, "example.com", "93.184.216.34")
        msg = captured_logger.records[0].getMessage()
        assert "DNS RESOLVED" in msg
        assert "example.com" in msg

    def test_log_discovery(self, captured_logger):
        log_discovery(captured_logger, "10.0.0.1", "ALIVE")
        msg = captured_logger.records[0].getMessage()
        assert "DISCOVERY" in msg
        assert "ALIVE" in msg

    def test_log_enumeration_error(self, captured_logger):
        log_enumeration_error(captured_logger, "http", "10.0.0.1", 80, "timeout")
        assert captured_logger.records[0].levelno == logging.WARNING
        msg = captured_logger.records[0].getMessage()
        assert "ENUM ERROR" in msg
        assert "timeout" in msg

    def test_log_report_saved(self, captured_logger):
        log_report_saved(captured_logger, "json", "/tmp/report.json")
        msg = captured_logger.records[0].getMessage()
        assert "REPORT SAVED" in msg
        assert "json" in msg

    def test_log_db_operation(self, captured_logger):
        log_db_operation(captured_logger, "INSERT", "scan_id=abc")
        assert captured_logger.records[0].levelno == logging.DEBUG
        msg = captured_logger.records[0].getMessage()
        assert "INSERT" in msg

    def test_scan_started_contains_port_count(self, captured_logger):
        log_scan_started(captured_logger, "host.example", 256)
        msg = captured_logger.records[0].getMessage()
        assert "256" in msg

    def test_scan_complete_contains_duration(self, captured_logger):
        log_scan_complete(captured_logger, "host.example", 3, 9.99)
        msg = captured_logger.records[0].getMessage()
        assert "9.99" in msg
