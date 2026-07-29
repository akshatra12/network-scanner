"""
config.py - ReconX Configuration Module

Handles loading and merging of configuration files, including runtime settings,
proxy configuration, and scan profiles.

Configuration Precedence (highest → lowest priority):
  1. CLI arguments  (applied externally after load_config)
  2. User config file (--config path)
  3. Scan profile   (--profile quick/normal/full/custom)
  4. Default config file (config/default_config.json)
  5. AppConfig dataclass defaults

Phase 3 adds: workers, max_hosts, data_dir, db_path, max_cidr_hosts,
skip_discovery, and validate_config().
"""

import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from recon.exceptions import ConfigError, ConfigurationError


@dataclass
class AppConfig:
    """Holds all runtime settings for the application.

    Phase 2 fields are preserved for backward compatibility.
    Phase 3 fields are appended at the end.
    """
    # ── Phase 2 fields ────────────────────────────────────────────────────────
    timeout: float = 2.0
    banner_timeout: float = 3.0
    threads: int = 50          # Phase 2 alias — use workers in Phase 3 code
    output_dir: str = "reports"
    log_dir: str = "logs"
    user_agent: str = "ReconX/3.0 (educational scanner)"
    retry_count: int = 2
    follow_redirects: bool = True

    # These are typically set via CLI or profiles, but we store them here
    ports_to_scan: List[int] = field(default_factory=list)
    proxy_url: Optional[str] = None

    # ── Phase 3 fields ────────────────────────────────────────────────────────
    workers: int = 50          # Concurrent port-scan threads per host
    max_hosts: int = 10        # Maximum concurrent host scans in orchestrator
    data_dir: str = "data"     # Directory for SQLite database and persistent data
    db_path: str = ""          # SQLite file path (defaults to data/reconx.db if empty)
    max_cidr_hosts: int = 256  # Maximum number of hosts expanded from a CIDR
    skip_discovery: bool = False  # Skip host discovery when True
    profile: str = "custom"    # Active scan profile name

    def effective_db_path(self) -> str:
        """Returns the resolved database file path."""
        if self.db_path:
            return self.db_path
        return os.path.join(self.data_dir, "reconx.db")


def load_config(
    config_path: Optional[str] = None,
    default_path: str = "config/default_config.json",
) -> AppConfig:
    """Load configuration from JSON files.

    Merges default config with an optional user-provided config file.
    CLI overrides are applied separately by the caller.

    Precedence within this function:
        default_config.json → user_config (user_config keys win on overlap)

    Args:
        config_path:  Path to user-specific config file (optional).
        default_path: Path to default config file.

    Returns:
        AppConfig: The merged configuration object.

    Raises:
        ConfigError: If a file cannot be read or parsed.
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


def get_profile(
    profile_name: str,
    profiles_path: str = "config/scan_profiles.json",
) -> Dict[str, Any]:
    """Load a specific scan profile.

    Args:
        profile_name:  Name of the profile (e.g., 'quick', 'full', 'custom').
        profiles_path: Path to the profiles JSON file.

    Returns:
        Dict containing profile settings ('ports', 'timeout', 'workers', etc.)

    Raises:
        ConfigError: If profile doesn't exist or file cannot be read.
    """
    if not os.path.exists(profiles_path):
        raise ConfigError(f"Scan profiles file not found: {profiles_path}")

    try:
        with open(profiles_path, "r", encoding="utf-8") as f:
            profiles = json.load(f)
    except Exception as e:
        raise ConfigError(f"Failed to load scan profiles '{profiles_path}': {e}")

    # Case-insensitive profile lookup
    profile_name_lower = profile_name.lower()
    profiles_lower = {k.lower(): v for k, v in profiles.items()}

    if profile_name_lower not in profiles_lower:
        available = ", ".join(profiles.keys())
        raise ConfigError(
            f"Profile '{profile_name}' not found. Available: {available}"
        )

    return profiles_lower[profile_name_lower]


def apply_profile(config: AppConfig, profile_name: str,
                  profiles_path: str = "config/scan_profiles.json") -> AppConfig:
    """Apply a scan profile's settings to an AppConfig.

    CLI arguments should be applied AFTER this function. This function
    implements the precedence level: profile settings override defaults
    but can be overridden by explicit CLI arguments.

    Args:
        config:        Existing AppConfig (loaded from defaults + user config).
        profile_name:  Profile to apply.
        profiles_path: Path to scan profiles JSON.

    Returns:
        New AppConfig with profile settings applied.

    Raises:
        ConfigError: If the profile cannot be loaded.
    """
    profile = get_profile(profile_name, profiles_path)

    # Apply profile fields that exist in AppConfig
    if "timeout" in profile:
        config.timeout = float(profile["timeout"])
    if "workers" in profile:
        config.workers = int(profile["workers"])
        config.threads = config.workers   # keep Phase 2 alias in sync
    if "threads" in profile:
        config.threads = int(profile["threads"])
        config.workers = config.threads

    config.profile = profile_name.lower()
    return config


def validate_config(config: AppConfig) -> None:
    """Validate configuration values before starting network operations.

    Raises:
        ConfigurationError: If any value is out of acceptable range.
    """
    errors: List[str] = []

    if config.timeout <= 0:
        errors.append(f"timeout must be > 0, got {config.timeout}")
    if config.timeout > 60:
        errors.append(f"timeout > 60s is unusually large: {config.timeout}")

    if config.workers < 1:
        errors.append(f"workers must be >= 1, got {config.workers}")
    if config.workers > 500:
        errors.append(f"workers > 500 may cause resource exhaustion: {config.workers}")

    if config.max_hosts < 1:
        errors.append(f"max_hosts must be >= 1, got {config.max_hosts}")

    if config.max_cidr_hosts < 1:
        errors.append(f"max_cidr_hosts must be >= 1, got {config.max_cidr_hosts}")

    if config.retry_count < 0:
        errors.append(f"retry_count must be >= 0, got {config.retry_count}")

    if errors:
        raise ConfigurationError(
            "Configuration validation failed:\n" + "\n".join(f"  - {e}" for e in errors)
        )
