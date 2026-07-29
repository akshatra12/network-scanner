"""
ReconX - Advanced Reconnaissance & Enumeration Framework

Phase 1: Core TCP scanner (scanner/)
Phase 2: Enumeration engine (recon/ flat modules)
Phase 3: Multi-host orchestration, storage, CLI (recon/core/, recon/storage/, recon/cli/)
"""

__version__ = "3.0.0"
__author__ = "Akshatra Gupta"

# ── Phase 2 backward-compatible exports ───────────────────────────────────────
from recon.scanner import run_scan
from recon.banner import grab_banner
from recon.http_enum import enumerate_http
from recon.dns_enum import enumerate_dns
from recon.ssl_enum import enumerate_ssl
from recon.services import get_service_name, is_http_port, is_https_port
from recon.proxy import parse_proxy_url, build_session
from recon.config import load_config, get_profile, apply_profile, validate_config
from recon.reports import ReportData, console_report, json_report, csv_report, html_report
from recon.logger import setup_logger

# ── Phase 3 exports ───────────────────────────────────────────────────────────
from recon.core.models import (
    Target, TargetType, PortResult, PortState, ServiceInfo,
    HttpInfo, DnsInfo, TlsInfo, ScanResult, ScanSummary,
    ScanStatus, HostState, ComparisonResult, ScanMetrics,
)
from recon.core.targets import parse_targets, resolve_target
from recon.core.discovery import discover_host, DiscoveryResult
from recon.core.scanner import scan_host, ScanConfig
from recon.core.orchestrator import run_multi_host_scan, OrchestratorConfig, EnumerationRouter
from recon.storage.database import init_db
from recon.storage.repository import ScanRepository
from recon.storage.history import compare_scans, format_comparison_console

__all__ = [
    # Phase 2
    "run_scan",
    "grab_banner",
    "enumerate_http",
    "enumerate_dns",
    "enumerate_ssl",
    "get_service_name",
    "is_http_port",
    "is_https_port",
    "parse_proxy_url",
    "build_session",
    "load_config",
    "get_profile",
    "apply_profile",
    "validate_config",
    "ReportData",
    "console_report",
    "json_report",
    "csv_report",
    "html_report",
    "setup_logger",
    # Phase 3 models
    "Target",
    "TargetType",
    "PortResult",
    "PortState",
    "ServiceInfo",
    "HttpInfo",
    "DnsInfo",
    "TlsInfo",
    "ScanResult",
    "ScanSummary",
    "ScanStatus",
    "HostState",
    "ComparisonResult",
    "ScanMetrics",
    # Phase 3 operations
    "parse_targets",
    "resolve_target",
    "discover_host",
    "DiscoveryResult",
    "scan_host",
    "ScanConfig",
    "run_multi_host_scan",
    "OrchestratorConfig",
    "EnumerationRouter",
    # Phase 3 storage
    "init_db",
    "ScanRepository",
    "compare_scans",
    "format_comparison_console",
]
