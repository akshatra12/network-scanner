"""
config.py - ReconX Configuration Module

Handles loading and merging of configuration files, including runtime settings,
proxy configuration, and scan profiles.
"""

import json
import os
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any

from recon.exceptions import ConfigError

@dataclass
class AppConfig:
    """Holds all runtime settings for the application."""
    timeout: float = 2.0
    banner_timeout: float = 3.0
    threads: int = 50
    output_dir: str = "reports"
    log_dir: str = "logs"
    user_agent: str = "ReconX/2.0 (educational scanner)"
    retry_count: int = 2
    follow_redirects: bool = True
    
    # These are typically set via CLI or profiles, but we store them here
    ports_to_scan: List[int] = field(default_factory=list)
    proxy_url: Optional[str] = None

def load_config(config_path: Optional[str] = None, default_path: str = "config/default_config.json") -> AppConfig:
    """
    Loads configuration from JSON files.
    Merges default config with an optional user-provided config file.
    
    Args:
        config_path: Path to user-specific config file (optional)
        default_path: Path to default config file
        
    Returns:
        AppConfig: The merged configuration object
        
    Raises:
        ConfigError: If a file cannot be read or parsed
    """
    config_dict: Dict[str, Any] = {}
    
    # Load defaults
    if os.path.exists(default_path):
        try:
            with open(default_path, "r", encoding="utf-8") as f:
                config_dict.update(json.load(f))
        except Exception as e:
            raise ConfigError(f"Failed to load default config '{default_path}': {e}")
            
    # Merge user config if provided
    if config_path:
        if not os.path.exists(config_path):
            raise ConfigError(f"Config file not found: {config_path}")
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                config_dict.update(json.load(f))
        except Exception as e:
            raise ConfigError(f"Failed to load user config '{config_path}': {e}")
            
    # Map to dataclass, ignoring unknown keys
    valid_keys = {f.name for f in AppConfig.__dataclass_fields__.values()}
    filtered_dict = {k: v for k, v in config_dict.items() if k in valid_keys}
    
    return AppConfig(**filtered_dict)

def get_profile(profile_name: str, profiles_path: str = "config/scan_profiles.json") -> Dict[str, Any]:
    """
    Loads a specific scan profile.
    
    Args:
        profile_name: Name of the profile (e.g., 'quick', 'full')
        profiles_path: Path to the profiles JSON file
        
    Returns:
        Dict containing profile settings ('ports', 'timeout', etc.)
        
    Raises:
        ConfigError: If profile doesn't exist or file cannot be read
    """
    if not os.path.exists(profiles_path):
        raise ConfigError(f"Scan profiles file not found: {profiles_path}")
        
    try:
        with open(profiles_path, "r", encoding="utf-8") as f:
            profiles = json.load(f)
    except Exception as e:
        raise ConfigError(f"Failed to load scan profiles '{profiles_path}': {e}")
        
    if profile_name not in profiles:
        raise ConfigError(f"Profile '{profile_name}' not found in {profiles_path}")
        
    return profiles[profile_name]
