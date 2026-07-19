"""
test_services.py - Unit tests for recon.services
"""
import pytest
import os
import json

from recon.services import get_service_name, is_http_port, is_https_port, _SERVICE_MAP, load_service_map

@pytest.fixture(autouse=True)
def setup_teardown():
    # Force reload of map for tests
    global _MAP_LOADED
    import recon.services
    recon.services._MAP_LOADED = False
    
    # Create a temporary config file for tests if needed, or rely on the actual one
    # We will rely on the actual config/services.json assuming it exists, 
    # but we can also mock it. Let's just use the real one for these basic tests.
    yield

def test_get_service_name_known_port():
    assert get_service_name(80) == "HTTP"
    assert get_service_name(443) == "HTTPS"
    assert get_service_name(22) == "SSH"

def test_get_service_name_unknown_port():
    assert get_service_name(99999) == "Unknown"

def test_get_service_name_with_banner_hint():
    # Banner hint overrides port
    assert get_service_name(80, banner_hint="CustomSSH") == "CustomSSH"
    assert get_service_name(99999, banner_hint="Telnet") == "Telnet"

def test_is_http_port():
    assert is_http_port(80) is True
    assert is_http_port(8080) is True
    assert is_http_port(22) is False

def test_is_https_port():
    assert is_https_port(443) is True
    assert is_https_port(8443) is True
    assert is_https_port(80) is False
