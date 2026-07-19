"""
services.py - ReconX Service Detection Module

Converts raw port numbers into human-readable service names based on config
and banner hints.
"""

import json
import os
from typing import Dict, Optional

from recon.logger import get_logger

logger = get_logger(__name__)

# Global cache for loaded service map
_SERVICE_MAP: Dict[int, str] = {}
_MAP_LOADED = False

def load_service_map(path: str = "config/services.json") -> Dict[int, str]:
    """Loads the port-to-service mapping from a JSON file."""
    global _SERVICE_MAP, _MAP_LOADED
    
    if _MAP_LOADED:
        return _SERVICE_MAP
        
    if not os.path.exists(path):
        logger.warning(f"Service map not found at {path}. Using empty map.")
        _SERVICE_MAP = {}
        _MAP_LOADED = True
        return _SERVICE_MAP
        
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw_map = json.load(f)
            
        # Convert string keys back to integers
        _SERVICE_MAP = {int(k): v for k, v in raw_map.items()}
        _MAP_LOADED = True
        logger.debug(f"Loaded {_SERVICE_MAP.__len__()} service mappings")
    except Exception as e:
        logger.error(f"Failed to load service map: {e}")
        _SERVICE_MAP = {}
        _MAP_LOADED = True
        
    return _SERVICE_MAP

def get_service_name(port: int, banner_hint: Optional[str] = None, map_path: str = "config/services.json") -> str:
    """
    Returns the human-readable service name for a given port.
    
    If a banner hint is provided (e.g., from grab_banner()), it takes precedence
    over the static port mapping.
    
    Args:
        port: The port number (e.g., 22)
        banner_hint: An optional hint derived from the banner (e.g., "OpenSSH")
        map_path: Path to the JSON service map
        
    Returns:
        str: Service name (e.g., "SSH", "HTTP", or "Unknown")
    """
    if banner_hint:
        return banner_hint
        
    service_map = load_service_map(map_path)
    return service_map.get(port, "Unknown")

def is_http_port(port: int) -> bool:
    """Returns True if the port is typically used for HTTP."""
    # List of common HTTP ports
    return port in {80, 8000, 8008, 8080, 8888, 9000}

def is_https_port(port: int) -> bool:
    """Returns True if the port is typically used for HTTPS."""
    # List of common HTTPS ports
    return port in {443, 8443}
