"""
test_dns.py - Unit tests for recon.dns_enum
"""
import pytest
from unittest.mock import patch, MagicMock
import dns.resolver

from recon.config import AppConfig
from recon.dns_enum import enumerate_dns, _query_record

class MockAnswer:
    def __init__(self, items):
        self.items = items
    def __iter__(self):
        return iter(self.items)

@pytest.fixture
def mock_resolver():
    with patch("dns.resolver.Resolver") as MockResolverClass:
        mock_instance = MockResolverClass.return_value
        yield mock_instance

def test_query_record_a():
    # Mock A record answer
    mock_rdata = MagicMock()
    mock_rdata.address = "192.168.1.100"
    
    resolver = MagicMock()
    resolver.resolve.return_value = MockAnswer([mock_rdata])
    
    results = _query_record("example.com", "A", resolver)
    assert results == ["192.168.1.100"]

def test_query_record_mx():
    mock_rdata = MagicMock()
    mock_rdata.preference = 10
    mock_rdata.exchange.to_text.return_value = "mail.example.com"
    
    resolver = MagicMock()
    resolver.resolve.return_value = MockAnswer([mock_rdata])
    
    results = _query_record("example.com", "MX", resolver)
    assert results == ["10 mail.example.com"]

def test_enumerate_dns_nxdomain(mock_resolver):
    mock_resolver.resolve.side_effect = dns.resolver.NXDOMAIN
    config = AppConfig()
    
    result = enumerate_dns("nonexistent.xyzxyz", config)
    assert "NXDOMAIN" in result.error
    assert len(result.a) == 0

def test_enumerate_dns_success(mock_resolver):
    # Setup mock to return data for A and TXT, but NoAnswer for others
    def side_effect(host, record_type):
        if record_type == "A":
            m = MagicMock()
            m.address = "10.0.0.1"
            return MockAnswer([m])
        elif record_type == "TXT":
            m = MagicMock()
            m.strings = [b"v=spf1 -all"]
            return MockAnswer([m])
        else:
            raise dns.resolver.NoAnswer
            
    mock_resolver.resolve.side_effect = side_effect
    
    # Also mock reverse DNS
    with patch("dns.reversename.from_address") as mock_rev:
        mock_rev.return_value = "1.0.0.10.in-addr.arpa"
        
        config = AppConfig()
        result = enumerate_dns("example.com", config)
        
        assert result.error is None
        assert result.a == ["10.0.0.1"]
        assert result.txt == ["v=spf1 -all"]
        assert len(result.mx) == 0
