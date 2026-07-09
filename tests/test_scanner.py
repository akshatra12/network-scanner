"""
test_scanner.py - Unit Tests for Phase 1 Network Scanner

Tests every module in the scanner package:
    - scanner.dns     : DNS resolution
    - scanner.utils   : Input validation
    - scanner.scanner : TCP port scanning

Run with:
    python -m pytest tests/ -v
    python -m unittest discover tests/

Concepts:
    - Unit tests: Test individual functions in isolation.
    - unittest: Python's built-in testing framework (no extra packages needed).
    - Test cases: Each test method focuses on one specific behaviour.
    - setUp / tearDown: Run before/after each test (used for socket server).
"""

import unittest
import socket
import threading
import time

# Import modules under test
from scanner.dns import resolve_hostname
from scanner.utils import validate_port, validate_port_range
from scanner.scanner import scan_port, scan_ports


# ─── Helpers ──────────────────────────────────────────────────────────────────

class SimpleServer:
    """
    A minimal TCP server that listens on a random available port.
    Used in tests to simulate an 'open' port without relying on the network.

    The server runs on a background thread and is stopped via stop().
    """

    def __init__(self):
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # SO_REUSEADDR lets us reuse a port immediately after a test finishes
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        # Bind to port 0 — OS assigns a random available port
        self.server_socket.bind(("127.0.0.1", 0))
        self.port = self.server_socket.getsockname()[1]
        self._running = False
        self._thread = None

    def start(self):
        """Start accepting connections in a background thread."""
        self.server_socket.listen(5)
        self._running = True
        self._thread = threading.Thread(target=self._accept_loop, daemon=True)
        self._thread.start()
        # Small delay to ensure the server is ready before tests connect
        time.sleep(0.05)

    def _accept_loop(self):
        """Accept and immediately close connections (we only need port to be open)."""
        self.server_socket.settimeout(1)
        while self._running:
            try:
                conn, _ = self.server_socket.accept()
                conn.close()
            except (socket.timeout, OSError):
                pass

    def stop(self):
        """Stop the server and close the socket."""
        self._running = False
        self.server_socket.close()


# ─── DNS Tests ────────────────────────────────────────────────────────────────

class TestDNSResolution(unittest.TestCase):
    """Tests for scanner/dns.py — resolve_hostname()"""

    def test_localhost_resolves(self):
        """'localhost' should always resolve to 127.0.0.1."""
        ip = resolve_hostname("localhost")
        self.assertEqual(ip, "127.0.0.1")

    def test_ip_address_passthrough(self):
        """An IP address string should be returned unchanged."""
        ip = resolve_hostname("127.0.0.1")
        self.assertEqual(ip, "127.0.0.1")

    def test_invalid_hostname_raises(self):
        """An unresolvable hostname should raise a ValueError."""
        with self.assertRaises(ValueError):
            resolve_hostname("this.definitely.does.not.exist.xyzxyzxyz")

    def test_empty_host_raises(self):
        """An empty string should raise a ValueError."""
        with self.assertRaises(ValueError):
            resolve_hostname("")

    def test_whitespace_stripped(self):
        """Leading/trailing whitespace should be stripped before resolution."""
        ip = resolve_hostname("  localhost  ")
        self.assertEqual(ip, "127.0.0.1")


# ─── Validation Tests ─────────────────────────────────────────────────────────

class TestValidatePort(unittest.TestCase):
    """Tests for scanner/utils.py — validate_port()"""

    def test_valid_port_80(self):
        """Port 80 (HTTP) should be valid."""
        self.assertTrue(validate_port(80))

    def test_valid_port_min(self):
        """Port 1 is the minimum valid port."""
        self.assertTrue(validate_port(1))

    def test_valid_port_max(self):
        """Port 65535 is the maximum valid port."""
        self.assertTrue(validate_port(65535))

    def test_port_zero_invalid(self):
        """Port 0 is reserved and should be invalid."""
        self.assertFalse(validate_port(0))

    def test_port_too_large(self):
        """Port 65536 exceeds the maximum and should be invalid."""
        self.assertFalse(validate_port(65536))

    def test_negative_port(self):
        """Negative ports should be invalid."""
        self.assertFalse(validate_port(-1))


class TestValidatePortRange(unittest.TestCase):
    """Tests for scanner/utils.py — validate_port_range()"""

    def test_valid_range(self):
        """A standard range like 1–1024 should be valid."""
        self.assertTrue(validate_port_range(1, 1024))

    def test_single_port_range(self):
        """A range where start == end is valid (scans exactly one port)."""
        self.assertTrue(validate_port_range(80, 80))

    def test_start_greater_than_end(self):
        """Start > end is an invalid range."""
        self.assertFalse(validate_port_range(100, 80))

    def test_invalid_start_port(self):
        """A range starting at port 0 should be invalid."""
        self.assertFalse(validate_port_range(0, 1024))

    def test_invalid_end_port(self):
        """A range ending at port 65536 should be invalid."""
        self.assertFalse(validate_port_range(1, 65536))


# ─── Scanner Tests ────────────────────────────────────────────────────────────

class TestScanPort(unittest.TestCase):
    """Tests for scanner/scanner.py — scan_port()"""

    def setUp(self):
        """Start a local TCP server before each test that needs an open port."""
        self.server = SimpleServer()
        self.server.start()

    def tearDown(self):
        """Stop the local TCP server after each test."""
        self.server.stop()

    def test_open_port_returns_true(self):
        """
        scan_port() should return True when the port is open.
        We connect to our local test server which we know is listening.
        """
        result = scan_port("127.0.0.1", self.server.port, timeout=2.0)
        self.assertTrue(result)

    def test_closed_port_returns_false(self):
        """
        scan_port() should return False for a port that nothing is listening on.
        Port 1 is almost certainly closed on any machine.
        """
        result = scan_port("127.0.0.1", 1, timeout=1.0)
        self.assertFalse(result)

    def test_invalid_port_raises_value_error(self):
        """scan_port() should raise ValueError for an out-of-range port."""
        with self.assertRaises(ValueError):
            scan_port("127.0.0.1", 99999)

    def test_returns_bool(self):
        """scan_port() should always return a bool (True or False)."""
        result = scan_port("127.0.0.1", self.server.port, timeout=2.0)
        self.assertIsInstance(result, bool)


class TestScanPorts(unittest.TestCase):
    """Tests for scanner/scanner.py — scan_ports()"""

    def setUp(self):
        self.server = SimpleServer()
        self.server.start()

    def tearDown(self):
        self.server.stop()

    def test_returns_list(self):
        """scan_ports() should always return a list."""
        result = scan_ports("127.0.0.1", [1], timeout=1.0)
        self.assertIsInstance(result, list)

    def test_finds_open_port(self):
        """scan_ports() should include the test server's open port in results."""
        result = scan_ports("127.0.0.1", [self.server.port], timeout=2.0)
        self.assertIn(self.server.port, result)

    def test_no_open_ports_returns_empty(self):
        """
        scan_ports() on a list of closed ports should return an empty list.
        Port 1 is almost certainly closed on any machine.
        """
        result = scan_ports("127.0.0.1", [1], timeout=1.0)
        self.assertEqual(result, [])

    def test_results_are_sorted(self):
        """scan_ports() results should be sorted in ascending order."""
        # Scan two known-closed ports — result should still be sorted (empty)
        result = scan_ports("127.0.0.1", [500, 200, 100], timeout=0.5)
        self.assertEqual(result, sorted(result))


# ─── Entry Point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # Run tests directly with: python tests/test_scanner.py
    unittest.main(verbosity=2)
