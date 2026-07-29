"""
tests/unit/test_config_phase3.py — Phase 3 unit tests for recon/config.py

Tests cover:
  - AppConfig defaults and Phase 3 fields
  - AppConfig.effective_db_path(): custom vs auto-generated path
  - apply_profile(): timeout, workers, profile name applied correctly
  - apply_profile(): unknown profile raises ConfigError
  - validate_config(): valid config passes silently
  - validate_config(): negative timeout raises ConfigurationError
  - validate_config(): zero workers raises ConfigurationError
  - validate_config(): excessive workers raises warning (ConfigurationError)
  - validate_config(): multiple errors aggregated into one exception
  - load_config(): missing user config path raises ConfigError
"""

import json
import os
import tempfile

import pytest

from recon.config import AppConfig, apply_profile, load_config, validate_config
from recon.exceptions import ConfigError, ConfigurationError


# ── AppConfig defaults ────────────────────────────────────────────────────────

class TestAppConfigDefaults:
    def test_workers_default(self):
        cfg = AppConfig()
        assert cfg.workers == 50

    def test_max_hosts_default(self):
        cfg = AppConfig()
        assert cfg.max_hosts == 10

    def test_data_dir_default(self):
        cfg = AppConfig()
        assert cfg.data_dir == "data"

    def test_db_path_default_empty(self):
        cfg = AppConfig()
        assert cfg.db_path == ""

    def test_max_cidr_hosts_default(self):
        cfg = AppConfig()
        assert cfg.max_cidr_hosts == 256

    def test_skip_discovery_default(self):
        cfg = AppConfig()
        assert cfg.skip_discovery is False

    def test_profile_default(self):
        cfg = AppConfig()
        assert cfg.profile == "custom"

    def test_timeout_default(self):
        cfg = AppConfig()
        assert cfg.timeout == 2.0

    def test_retry_count_default(self):
        cfg = AppConfig()
        assert cfg.retry_count == 2


# ── effective_db_path ─────────────────────────────────────────────────────────

class TestEffectiveDbPath:
    def test_returns_default_when_empty(self):
        cfg = AppConfig()
        path = cfg.effective_db_path()
        assert path == os.path.join("data", "reconx.db")

    def test_returns_custom_db_path(self):
        cfg = AppConfig(db_path="/custom/path/mydb.sqlite")
        assert cfg.effective_db_path() == "/custom/path/mydb.sqlite"

    def test_custom_data_dir_used(self):
        cfg = AppConfig(data_dir="my_data")
        path = cfg.effective_db_path()
        assert "my_data" in path
        assert "reconx.db" in path

    def test_custom_db_path_wins_over_data_dir(self):
        cfg = AppConfig(data_dir="my_data", db_path="direct/path.db")
        assert cfg.effective_db_path() == "direct/path.db"


# ── apply_profile ─────────────────────────────────────────────────────────────

class TestApplyProfile:
    """Uses the real scan_profiles.json in config/."""

    def test_quick_profile_sets_timeout(self):
        cfg = AppConfig()
        updated = apply_profile(cfg, "quick")
        assert updated.timeout > 0

    def test_quick_profile_sets_workers(self):
        cfg = AppConfig()
        updated = apply_profile(cfg, "quick")
        assert updated.workers >= 1

    def test_profile_name_stored(self):
        cfg = AppConfig()
        updated = apply_profile(cfg, "quick")
        assert updated.profile == "quick"

    def test_case_insensitive_profile(self):
        cfg = AppConfig()
        updated = apply_profile(cfg, "QUICK")
        assert updated.profile == "quick"

    def test_normal_profile_applied(self):
        cfg = AppConfig()
        updated = apply_profile(cfg, "normal")
        assert updated.profile == "normal"

    def test_full_profile_applied(self):
        cfg = AppConfig()
        updated = apply_profile(cfg, "full")
        assert updated.profile == "full"

    def test_custom_profile_applied(self):
        cfg = AppConfig()
        updated = apply_profile(cfg, "custom")
        assert updated.profile == "custom"

    def test_unknown_profile_raises(self):
        cfg = AppConfig()
        with pytest.raises(ConfigError):
            apply_profile(cfg, "nonexistent_profile_xyz")

    def test_workers_synced_to_threads(self):
        """Phase 2 alias 'threads' stays in sync with workers after profile apply."""
        cfg = AppConfig()
        updated = apply_profile(cfg, "quick")
        assert updated.threads == updated.workers

    def test_custom_profiles_path_not_found_raises(self):
        cfg = AppConfig()
        with pytest.raises(ConfigError):
            apply_profile(cfg, "quick", profiles_path="nonexistent/path.json")


# ── validate_config ───────────────────────────────────────────────────────────

class TestValidateConfig:
    def test_valid_config_no_exception(self):
        cfg = AppConfig(timeout=2.0, workers=50, max_hosts=10, max_cidr_hosts=256)
        validate_config(cfg)  # Should not raise

    def test_zero_timeout_raises(self):
        cfg = AppConfig(timeout=0.0)
        with pytest.raises(ConfigurationError, match="timeout"):
            validate_config(cfg)

    def test_negative_timeout_raises(self):
        cfg = AppConfig(timeout=-1.0)
        with pytest.raises(ConfigurationError, match="timeout"):
            validate_config(cfg)

    def test_excessive_timeout_raises(self):
        cfg = AppConfig(timeout=61.0)
        with pytest.raises(ConfigurationError, match="timeout"):
            validate_config(cfg)

    def test_zero_workers_raises(self):
        cfg = AppConfig(workers=0)
        with pytest.raises(ConfigurationError, match="workers"):
            validate_config(cfg)

    def test_negative_workers_raises(self):
        cfg = AppConfig(workers=-5)
        with pytest.raises(ConfigurationError, match="workers"):
            validate_config(cfg)

    def test_excessive_workers_raises(self):
        cfg = AppConfig(workers=501)
        with pytest.raises(ConfigurationError, match="workers"):
            validate_config(cfg)

    def test_zero_max_hosts_raises(self):
        cfg = AppConfig(max_hosts=0)
        with pytest.raises(ConfigurationError, match="max_hosts"):
            validate_config(cfg)

    def test_zero_max_cidr_hosts_raises(self):
        cfg = AppConfig(max_cidr_hosts=0)
        with pytest.raises(ConfigurationError, match="max_cidr_hosts"):
            validate_config(cfg)

    def test_negative_retry_count_raises(self):
        cfg = AppConfig(retry_count=-1)
        with pytest.raises(ConfigurationError, match="retry_count"):
            validate_config(cfg)

    def test_multiple_errors_aggregated(self):
        cfg = AppConfig(timeout=-1.0, workers=0)
        with pytest.raises(ConfigurationError) as exc_info:
            validate_config(cfg)
        msg = str(exc_info.value)
        assert "timeout" in msg
        assert "workers" in msg

    def test_boundary_workers_1_ok(self):
        cfg = AppConfig(workers=1, timeout=0.5)
        validate_config(cfg)  # Should not raise

    def test_boundary_workers_500_ok(self):
        cfg = AppConfig(workers=500, timeout=0.5)
        validate_config(cfg)  # Should not raise

    def test_boundary_timeout_60_raises(self):
        cfg = AppConfig(timeout=60.01)
        with pytest.raises(ConfigurationError):
            validate_config(cfg)

    def test_exactly_timeout_60_is_valid(self):
        # 60.0 is NOT flagged — the check is > 60, not >= 60.
        cfg = AppConfig(timeout=60.0)
        validate_config(cfg)  # Should NOT raise


# ── load_config error paths ───────────────────────────────────────────────────

class TestLoadConfigErrorPaths:
    def test_missing_user_config_raises(self):
        with pytest.raises(ConfigError, match="not found"):
            load_config(config_path="/nonexistent/path/config.json")

    def test_invalid_json_raises(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("{ this is not valid json }")
            fname = f.name
        try:
            with pytest.raises(ConfigError):
                load_config(config_path=fname)
        finally:
            os.unlink(fname)

    def test_valid_user_config_overrides_default(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json",
                                         delete=False, encoding="utf-8") as f:
            json.dump({"timeout": 9.9, "workers": 77}, f)
            fname = f.name
        try:
            cfg = load_config(config_path=fname)
            assert abs(cfg.timeout - 9.9) < 0.01
            assert cfg.workers == 77
        finally:
            os.unlink(fname)
