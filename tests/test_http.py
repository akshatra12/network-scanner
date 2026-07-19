"""
test_http.py - Unit tests for recon.http_enum
"""
import pytest
import threading
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
import requests

from recon.config import AppConfig
from recon.http_enum import enumerate_http, extract_title, detect_technologies

class MockHTTPRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Server", "Apache/2.4.41 (Ubuntu)")
        self.send_header("X-Powered-By", "PHP/7.4.3")
        self.send_header("Set-Cookie", "PHPSESSID=12345; Secure; HttpOnly; SameSite=Strict")
        self.end_headers()
        
        html = b"<html><head><title>Mock Admin Portal</title></head><body>Hello</body></html>"
        self.wfile.write(html)
        
    def log_message(self, format, *args):
        pass # Suppress logging during tests

class MockHTTPServer:
    def __init__(self):
        self.server = HTTPServer(("127.0.0.1", 0), MockHTTPRequestHandler)
        self.port = self.server.server_port
        self._thread = None
        
    def start(self):
        self._thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self._thread.start()
        time.sleep(0.1)
        
    def stop(self):
        self.server.shutdown()
        self.server.server_close()

@pytest.fixture
def http_server():
    server = MockHTTPServer()
    server.start()
    yield server
    server.stop()

def test_extract_title():
    html1 = "<html><head><title>Admin Dashboard</title></head><body></body></html>"
    assert extract_title(html1) == "Admin Dashboard"
    
    html2 = "<html><body>No title here</body></html>"
    assert extract_title(html2) is None
    
    html3 = "<TITLE>  Uppercase Space  </TITLE>"
    assert extract_title(html3) == "Uppercase Space"

def test_detect_technologies():
    from requests.structures import CaseInsensitiveDict
    headers = CaseInsensitiveDict({
        "Server": "nginx/1.18.0",
        "X-Powered-By": "Express",
        "Set-Cookie": "JSESSIONID=abcxyz"
    })
    
    techs = detect_technologies(headers)
    assert "Nginx" in techs
    assert "Express" in techs
    assert "Java/J2EE" in techs

def test_enumerate_http(http_server):
    session = requests.Session()
    config = AppConfig(timeout=2.0)
    
    result = enumerate_http("127.0.0.1", http_server.port, session, config)
    
    assert result.error is None
    assert result.status_code == 200
    assert result.title == "Mock Admin Portal"
    assert "Apache/2.4.41 (Ubuntu)" in result.server
    
    # Check headers
    assert "Apache/2.4.41 (Ubuntu)" in result.headers.get("Server")
    assert result.headers.get("X-Powered-By") == "PHP/7.4.3"
    
    # Check tech detection
    assert "Apache" in result.technologies
    assert "PHP" in result.technologies
    
    # Check cookies
    assert len(result.cookies) > 0
    cookie = result.cookies[0]
    assert cookie.name == "PHPSESSID"
    assert cookie.secure is True
    assert cookie.httponly is True
    assert cookie.samesite.lower() == "strict"
