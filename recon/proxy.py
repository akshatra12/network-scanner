"""
proxy.py - ReconX Proxy Configuration Module

Handles proxy parsing and provides a configured requests.Session.
Isolates proxy logic from enumeration modules.
"""

from dataclasses import dataclass
from typing import Optional
import requests

from recon.logger import get_logger
from recon.exceptions import ProxyError

logger = get_logger(__name__)

@dataclass
class ProxyConfig:
    """Holds proxy configuration details."""
    url: str
    scheme: str

def parse_proxy_url(url: str) -> ProxyConfig:
    """
    Parses a proxy URL and determines the scheme.
    
    Args:
        url: Proxy URL (e.g., 'http://127.0.0.1:8080', 'socks5://127.0.0.1:9050')
        
    Returns:
        ProxyConfig: Parsed proxy configuration
        
    Raises:
        ProxyError: If the URL scheme is unsupported or malformed
    """
    if not url:
        raise ProxyError("Proxy URL cannot be empty")
        
    url_lower = url.lower()
    
    if url_lower.startswith("http://") or url_lower.startswith("https://"):
        scheme = "http"
    elif url_lower.startswith("socks4://"):
        scheme = "socks4"
    elif url_lower.startswith("socks5://") or url_lower.startswith("socks5h://"):
        scheme = "socks5"
    else:
        raise ProxyError(f"Unsupported proxy scheme in URL: {url}. Supported: http, https, socks4, socks5")
        
    return ProxyConfig(url=url, scheme=scheme)

def build_session(proxy_config: Optional[ProxyConfig] = None) -> requests.Session:
    """
    Builds a requests.Session, configuring proxies if provided.
    
    Args:
        proxy_config: Optional ProxyConfig object
        
    Returns:
        requests.Session: A configured session ready for requests
    """
    session = requests.Session()
    
    if proxy_config:
        try:
            # For requests, we set both http and https to the same proxy URL
            proxies = {
                "http": proxy_config.url,
                "https": proxy_config.url
            }
            session.proxies.update(proxies)
            logger.debug(f"Configured session with proxy: {proxy_config.url}")
        except Exception as e:
            raise ProxyError(f"Failed to configure session proxies: {e}")
            
    return session
