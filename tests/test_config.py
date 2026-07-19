"""
test_config.py - Unit tests for recon.config

Tests cover:
    - Loading default config from JSON
    - Merging user config over defaults
    - Handling missing/malformed config files
    - Scan profile loading (valid, invalid profile name, missing file)
    - AppConfig dataclass defaults
"""

import json
import os
import pytest

from recon.config import AppConfig, load_config, get_profile
from recon.exceptions import ConfigError


# ──────────────────────────────────────────────────────────────────────────────
# AppConfig defaults
# ──────────────────────────────────────────────────────────────────────────────

class TestAppConfigDefaults:
    """Validates AppConfig dataclass field defaults."""

    def test_default_timeout(self):
        config = AppConfig()
        assert config.timeout == 2.0

    def test_default_banner_timeout(self):
        config = AppConfig()
        assert config.banner_timeout == 3.0

    def test_default_threads(self):
        config = AppConfig()
        assert config.threads == 50

    def test_default_output_dir(self):
        config = AppConfig()
        assert config.output_dir == "reports"

    def test_default_follow_redirects(self):
        config = AppConfig()
        assert config.follow_redirects is True

    def test_default_proxy_url_is_none(self):
        config = AppConfig()
        assert config.proxy_url is None

    def test_default_ports_is_empty_list(self):
        config = AppConfig()
        assert config.ports_to_scan == []


# ──────────────────────────────────────────────────────────────────────────────
# load_config
# ──────────────────────────────────────────────────────────────────────────────

class TestLoadConfig:
    """Tests for load_config()."""

    def test_loads_defaults_from_file(self, tmp_path):
        default_cfg = tmp_path / "default.json"
        default_cfg.write_text(json.dumps({"timeout": 5.0, "threads": 100}))

        config = load_config(default_path=str(default_cfg))
        assert config.timeout == 5.0
        assert config.threads == 100

    def test_user_config_overrides_defaults(self, tmp_path):
        default_cfg = tmp_path / "default.json"
        user_cfg = tmp_path / "user.json"

        default_cfg.write_text(json.dumps({"timeout": 2.0, "threads": 10}))
        user_cfg.write_text(json.dumps({"timeout": 10.0}))

        config = load_config(config_path=str(user_cfg), default_path=str(default_cfg))
        assert config.timeout == 10.0   # user overrides
        assert config.threads == 10     # default preserved

    def test_unknown_keys_are_ignored(self, tmp_path):
        cfg = tmp_path / "cfg.json"
        cfg.write_text(json.dumps({"timeout": 3.0, "unknown_field": "ignored"}))

        # Should not raise
        config = load_config(default_path=str(cfg))
        assert config.timeout == 3.0
        assert not hasattr(config, "unknown_field")

    def test_missing_default_file_returns_defaults(self, tmp_path):
        non_existent = str(tmp_path / "does_not_exist.json")
        config = load_config(default_path=non_existent)
        # Should return all dataclass defaults without raising
        assert config.timeout == 2.0

    def test_missing_user_config_raises_config_error(self, tmp_path):
        non_existent = str(tmp_path / "missing_user.json")
        with pytest.raises(ConfigError, match="not found"):
            load_config(config_path=non_existent)

    def test_malformed_json_raises_config_error(self, tmp_path):
        bad_cfg = tmp_path / "bad.json"
        bad_cfg.write_text("{ this is not: valid json }")
        with pytest.raises(ConfigError):
            load_config(default_path=str(bad_cfg))

    def test_loads_actual_project_defaults(self):
        """Smoke test: project's own default_config.json should load cleanly."""
        config = load_config()  # uses default path "config/default_config.json"
        assert config.timeout > 0
        assert config.threads > 0


# ──────────────────────────────────────────────────────────────────────────────
# get_profile
# ──────────────────────────────────────────────────────────────────────────────

class TestGetProfile:
    """Tests for get_profile()."""

    def _write_profiles(self, tmp_path: object, content: dict) -> str:
        p = tmp_path / "profiles.json"
        p.write_text(json.dumps(content))
        return str(p)

    def test_valid_profile_returns_dict(self, tmp_path):
        profiles_file = self._write_profiles(
            tmp_path,
            {"quick": {"ports": [80, 443], "timeout": 1.0}}
        )
        profile = get_profile("quick", profiles_path=profiles_file)
        assert profile["timeout"] == 1.0
        assert 80 in profile["ports"]

    def test_missing_profile_name_raises_config_error(self, tmp_path):
        profiles_file = self._write_profiles(
            tmp_path,
            {"quick": {"ports": [80]}}
        )
        with pytest.raises(ConfigError, match="not found"):
            get_profile("nonexistent", profiles_path=profiles_file)

    def test_missing_profiles_file_raises_config_error(self, tmp_path):
        non_existent = str(tmp_path / "no_file.json")
        with pytest.raises(ConfigError, match="not found"):
            get_profile("quick", profiles_path=non_existent)

    def test_malformed_profiles_file_raises_config_error(self, tmp_path):
        bad = tmp_path / "bad_profiles.json"
        bad.write_text("not json {{")
        with pytest.raises(ConfigError):
            get_profile("quick", profiles_path=str(bad))

    def test_actual_quick_profile_loads(self):
        """Smoke test: project's own scan_profiles.json should load quick."""
        profile = get_profile("quick")
        assert "ports" in profile

    def test_actual_normal_profile_loads(self):
        profile = get_profile("normal")
        assert "timeout" in profile

    def test_actual_full_profile_loads(self):
        profile = get_profile("full")
        assert "ports" in profile


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
