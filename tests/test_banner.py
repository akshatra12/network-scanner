"""
test_banner.py - Unit tests for recon.banner
"""
import pytest
import threading
import socket
import time

from recon.banner import grab_banner, extract_service_hint

class MockBannerServer:
    def __init__(self, banner_bytes=b""):
        self.banner_bytes = banner_bytes
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind(("127.0.0.1", 0))
        self.port = self.server_socket.getsockname()[1]
        self._running = False
        
    def start(self):
        self.server_socket.listen(5)
        self._running = True
        self._thread = threading.Thread(target=self._accept_loop, daemon=True)
        self._thread.start()
        time.sleep(0.05)
        
    def _accept_loop(self):
        self.server_socket.settimeout(1)
        while self._running:
            try:
                conn, _ = self.server_socket.accept()
                if self.banner_bytes:
                    conn.sendall(self.banner_bytes)
                # Wait a tiny bit to see if client sends a probe
                conn.settimeout(0.5)
                try:
                    conn.recv(1024)
                    # If client sent something, maybe send more, but we keep it simple
                except (socket.timeout, OSError):
                    pass
                conn.close()
            except (socket.timeout, OSError):
                pass
                
    def stop(self):
        self._running = False
        self.server_socket.close()

@pytest.fixture
def mock_server():
    server = MockBannerServer(b"SSH-2.0-MockServer\r\n")
    server.start()
    yield server
    server.stop()

@pytest.fixture
def mock_server_empty():
    server = MockBannerServer(b"")
    server.start()
    yield server
    server.stop()

def test_extract_service_hint():
    assert extract_service_hint("SSH-2.0-OpenSSH_9.6") == "SSH"
    assert extract_service_hint("220 FTP Server Ready") == "FTP"
    assert extract_service_hint("220 mail.example.com ESMTP Postfix") == "SMTP"
    assert extract_service_hint("HTTP/1.1 400 Bad Request") == "HTTP"
    assert extract_service_hint("Something completely unknown") is None

def test_grab_banner_success(mock_server):
    result = grab_banner("127.0.0.1", mock_server.port, timeout=1.0)
    assert result.error is None
    assert b"SSH-2.0-MockServer" in result.raw
    assert "SSH" in result.decoded
    assert result.service_hint == "SSH"

def test_grab_banner_no_banner(mock_server_empty):
    result = grab_banner("127.0.0.1", mock_server_empty.port, timeout=0.5)
    # The server accepts connection but sends nothing.
    # The client will send a probe (\r\n) and server closes or times out.
    assert result.raw == b""
    assert "No banner received" in result.error

def test_grab_banner_connection_refused():
    # Find a free port that isn't listening
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(('127.0.0.1', 0))
    free_port = s.getsockname()[1]
    s.close()
    
    result = grab_banner("127.0.0.1", free_port, timeout=0.5)
    assert result.error is not None
    assert "Connection refused or timed out" in result.error
