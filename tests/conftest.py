"""
conftest.py - Shared pytest fixtures for the ReconX test suite

Fixtures defined here are automatically available to all test modules
without explicit imports. This avoids code duplication across test files.
"""

import socket
import threading
import time

import pytest


# ──────────────────────────────────────────────────────────────────────────────
# Generic TCP Server Fixture
# ──────────────────────────────────────────────────────────────────────────────

class _TcpServer:
    """Minimal TCP server that accepts connections on a random port.

    The server runs in a daemon thread and closes every accepted connection
    immediately (optionally sending a banner first). It is used to simulate
    open ports and service banners in unit tests without hitting the network.
    """

    def __init__(self, banner: bytes = b""):
        self.banner = banner
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind(("127.0.0.1", 0))
        self.port: int = self._sock.getsockname()[1]
        self._running = False

    def start(self) -> "_TcpServer":
        self._sock.listen(5)
        self._running = True
        t = threading.Thread(target=self._loop, daemon=True)
        t.start()
        time.sleep(0.05)  # allow the thread to reach accept()
        return self

    def _loop(self) -> None:
        self._sock.settimeout(1.0)
        while self._running:
            try:
                conn, _ = self._sock.accept()
                if self.banner:
                    conn.sendall(self.banner)
                conn.settimeout(0.3)
                try:
                    conn.recv(256)
                except (socket.timeout, OSError):
                    pass
                conn.close()
            except (socket.timeout, OSError):
                pass

    def stop(self) -> None:
        self._running = False
        self._sock.close()


@pytest.fixture
def tcp_server_factory():
    """
    Factory fixture that creates and yields _TcpServer instances.

    Usage in a test::

        def test_something(tcp_server_factory):
            server = tcp_server_factory(b"SSH-2.0-Test\\r\\n")
            # server.port is the port number
            ...
    """
    servers = []

    def factory(banner: bytes = b"") -> _TcpServer:
        srv = _TcpServer(banner=banner)
        srv.start()
        servers.append(srv)
        return srv

    yield factory

    for srv in servers:
        srv.stop()
