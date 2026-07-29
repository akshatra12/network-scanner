# Changelog

All notable changes to this project will be documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

---

## [3.0.0] – 2026-07-23

### Added – Phase 3 Advanced Reconnaissance Framework

#### Central Data Models (`recon/core/models.py`)
- Typed dataclass hierarchy: `Target`, `PortResult`, `ServiceInfo`, `HttpInfo`, `DnsInfo`, `TlsInfo`, `ScanResult`, `ScanSummary`, `ScanMetrics`, `ComparisonResult`, `PortChange`
- Enumerations: `TargetType`, `PortState`, `HostState`, `ScanStatus`
- `ScanResult.open_port_numbers()`, `ScanResult.get_port()` convenience methods
- `ScanSummary.total_open_ports()`, `ScanSummary.successful_hosts()` aggregation helpers
- All models JSON-serialisable via `dataclasses.asdict()`

#### Exception Hierarchy (`recon/exceptions.py`)
- Added: `TargetValidationError`, `ResolutionError`, `EnumerationError`, `ReportError`, `StorageError`, `DiscoveryError`, `OrchestrationError`
- Added: `ConfigurationError` alias for `ConfigError`
- Phase 1/2 exceptions preserved for backward compatibility

#### Target Parser (`recon/core/targets.py`)
- `parse_targets()`: supports hostname, IPv4, CIDR; deduplication; sorted output
- CIDR safety cap (default 256 hosts, configurable via `max_cidr_hosts`)
- `resolve_target()`: DNS resolution helper with `ResolutionError` on failure
- `_is_valid_ipv4()`, `_is_valid_hostname()` internal validators

#### Host Discovery (`recon/core/discovery.py`)
- TCP-probe based discovery (no ICMP — no admin rights required)
- `discover_host()`: returns `DiscoveryResult` with `ALIVE / UNREACHABLE / UNKNOWN` state
- `discover_hosts()`: multi-host sequential discovery
- UNKNOWN state correctly used for all-timeout results (firewall ambiguity documented)

#### Core Scanner (`recon/core/scanner.py`)
- `ScanConfig` dataclass: ports, timeout, workers, profile, banner_timeout
- `scan_host()`: concurrent TCP scan using Phase 1 `scan_port()`, returns typed `ScanResult`
- Per-port response time measured
- `progress_callback(port, is_open)` support
- All failures captured in `ScanResult.errors`, not raised

#### Enumeration Orchestrator (`recon/core/orchestrator.py`)
- `EnumerationRouter`: routes open ports to banner/HTTP/TLS/DNS modules
- `OrchestratorConfig` dataclass: full scan pipeline configuration
- `run_multi_host_scan()`: concurrent host-level orchestration via `ThreadPoolExecutor`
- Ctrl+C / `KeyboardInterrupt` handled: partial results saved, clean exit
- Per-host failure isolation: one host failure does not stop others
- Aggregate `ScanMetrics` populated after all hosts complete

#### Extended Scan Profiles (`config/scan_profiles.json`)
- Added `workers`, `enumerate`, `description` fields to all profiles
- Added `custom` profile (empty ports — user-defined)

#### Configuration Precedence (`recon/config.py`)
- Added Phase 3 fields to `AppConfig`: `workers`, `max_hosts`, `data_dir`, `db_path`, `max_cidr_hosts`, `skip_discovery`, `profile`
- `apply_profile()`: applies profile settings to `AppConfig`
- `validate_config()`: validates all fields before scan start
- `AppConfig.effective_db_path()`: resolves database path
- Case-insensitive profile lookup

#### SQLite Persistent Storage (`recon/storage/`)
- `database.py`: `init_db()` creates schema idempotently; WAL mode + FK enforcement
- Schema: `scans`, `port_results`, `dns_records`, `schema_version`
- `repository.py`: `ScanRepository` with `save_scan`, `list_scans`, `get_scan`, `get_scan_ports`, `get_scan_dns`, `delete_scan`
- All SQL queries parameterised; no SQL in scanner/orchestrator
- Cookie values and credentials never stored

#### Scan Comparison (`recon/storage/history.py`)
- `compare_scans()`: NEW / REMOVED / UNCHANGED port detection from stored data
- `format_comparison_console()`: human-readable comparison output
- `ComparisonResult` with `has_changes()`, `summary_line()`

#### CLI Subcommands (`recon/cli/`)
- `reconx scan <target>` — full scan pipeline
- `reconx history [--target X] [--limit N]` — list stored scans
- `reconx show <scan-id>` — detailed scan view
- `reconx compare <id-a> <id-b>` — scan comparison
- `reconx --version`, `reconx --help`
- Global `--verbose`, `--no-color`, `--config` flags
- Configuration precedence fully implemented in `cmd_scan()`

#### Logging V2 (`recon/logger.py`)
- Structured lifecycle helpers: `log_scan_started`, `log_scan_complete`, `log_dns_resolved`, `log_discovery`, `log_enumeration_error`, `log_report_saved`, `log_db_operation`
- `sanitise_url()`: removes credentials from URLs before logging
- Console handler uses `DEBUG` base level (level override passed in)

#### Package Export (`recon/__init__.py`)
- Version updated to `3.0.0`
- All Phase 3 models, functions, and classes exported in `__all__`
- Full backward compatibility with Phase 1/2 imports

#### Packaging (`pyproject.toml`)
- `[project.scripts]` entry: `reconx = "recon.cli.parser:main"`
- `[tool.pytest.ini_options]` with integration/slow test markers
- `[tool.coverage.report]` with 70% `fail_under`
- `[tool.ruff]` linting configuration

#### CI Pipeline (`.github/workflows/tests.yml`)
- Triggers on push to `main`/`develop` and pull requests
- Matrix: Python 3.12
- Steps: install → ruff lint → unit tests with coverage → integration tests → codecov upload

#### Test Suite (Phase 3 additions)
- `tests/unit/__init__.py`
- `tests/unit/test_models.py` — 40+ tests for all data models and JSON serialisation
- `tests/unit/test_targets.py` — 30+ tests: hostname/IP/CIDR parsing, safety limits, deduplication, resolve_target
- `tests/unit/test_discovery.py` — 14 tests: ALIVE/UNREACHABLE/UNKNOWN, error handling, custom probe ports
- `tests/unit/test_scanner_v3.py` — 14 tests: scan_host(), ScanConfig, result structure, callbacks
- `tests/unit/test_orchestrator.py` — 18 tests: EnumerationRouter routing, multi-host, failure isolation
- `tests/unit/test_storage.py` — 28 tests: schema creation, CRUD operations, cascade delete
- `tests/unit/test_comparison.py` — 18 tests: comparison logic, format_comparison_console
- `tests/unit/test_cli.py` — 28 tests: all subcommands, all flags, error cases
- `tests/integration/test_full_workflow.py` — 10 end-to-end tests
- `tests/integration/test_multi_host.py` — 9 multi-host orchestration tests

#### Documentation
- `docs/installation.md`
- `docs/cli-reference.md`
- `SECURITY.md`
- `CONTRIBUTING.md`
- `data/.gitkeep`
- `examples/basic_scan.py`
- `examples/multi_host_scan.py`

### Changed
- `recon/__init__.py`: version `2.1.0` → `3.0.0`, Phase 3 exports added
- `recon/config.py`: Phase 3 fields added; `apply_profile()`, `validate_config()` added
- `config/scan_profiles.json`: Added `workers`, `enumerate`, `description` and `custom` profile
- `recon/logger.py`: Added lifecycle event helpers and `sanitise_url()`
- `requirements.txt`: Added `pytest-cov>=5.0.0`, `ruff>=0.4.0`

### Fixed
- Profile lookup is now case-insensitive (no more `ConfigError` for `"QUICK"` vs `"quick"`)

---

## [2.1.0] – 2026-07-19

### Added – Phase 2 Improvements

#### Concurrent Port Scanner
- `recon/scanner.py`: Replaced sequential loop with `ThreadPoolExecutor` for concurrent scanning
- Added `threads` parameter to `run_scan()` (default: 50)
- Connected `config.threads` setting and new `--threads` CLI argument end-to-end
- Port progress callbacks remain functional with concurrent execution

#### SSL/TLS Module Overhaul (`recon/ssl_enum.py`)
- Added dedicated `_compute_expiry()` helper with clean return tuple `(days, expired, warning)`
- Expanded `_parse_x509_name()` to handle `emailAddress` and `organizationalUnitName` fields
- Added `cipher` field to `SslResult` dataclass (e.g. `"TLS_AES_256_GCM_SHA384 (TLSv1.3, 256 bits)"`)
- Removed placeholder `pass` blocks and duplicate connection boilerplate
- Two-attempt strategy now cleanly separated (verified → unverified fallback)
- Comprehensive debug logging at every decision point

#### Premium HTML Report (`recon/reports.py`)
- Complete rewrite of `html_report()` with a professional dark-themed design
  - Summary stat cards (target, IP, time, duration, ports scanned, open ports)
  - DNS enumeration table with record-type badges
  - Per-port service cards with colour-coded HTTP status badges
  - Security headers sub-table (HSTS, CSP, X-Frame-Options, etc.)
  - SSL/TLS certificate detail block with expiry warning badges
  - Responsive CSS layout with `--bg: #0f172a` dark theme
- Improved `console_report()` with structured sections, alignment, and better SSL output
- Expanded `csv_report()` from 6 to 12 columns (added HTTP_Server, HTTP_Technologies, SSL_Issuer, SSL_Expiry, SSL_Days_Remaining, SSL_Expired)
- Fixed `os.makedirs()` to use `os.path.abspath()` for reliable directory creation
- Added `_ReconXEncoder` as a named class (was previously an anonymous inner class)

#### Test Suite Expansion (45 → 118 tests)
- **`tests/conftest.py`** [NEW]: Shared `tcp_server_factory` fixture available to all tests
- **`tests/test_ssl.py`**: Expanded from 2 to 14 tests
  - Added `TestParseX509Name` class (5 tests)
  - Added `TestComputeExpiry` class (5 tests: healthy, warning, expired, invalid date, boundary)
  - Added `TestEnumerateSsl` class (4 tests: success via mock, connection error, SSL handshake error, defaults)
- **`tests/test_reports.py`**: Expanded from 3 to 26 tests
  - `TestReportDataDefaults` (3 tests)
  - `TestJsonReport` (6 tests including bytes encoding)
  - `TestCsvReport` (6 tests including column content validation)
  - `TestHtmlReport` (7 tests including `<!DOCTYPE html>` structure check)
  - `TestConsoleReport` (4 tests)
- **`tests/test_config.py`** [NEW]: 17 tests covering `AppConfig` defaults, `load_config()`, and `get_profile()`
- **`tests/test_proxy.py`** [NEW]: 17 tests covering all proxy schemes, error cases, `build_session()`, and `ProxyConfig`

#### Documentation
- **`README.md`**: Complete rewrite with architecture diagram, feature matrix, full CLI reference, module API reference, test coverage table, proxy documentation, troubleshooting table
- **`docs/architecture.md`**: New detailed design document with data flow diagrams, design principles, exception hierarchy, logging architecture, threading model rationale

### Changed
- `main.py`: Wired `args.threads` → `config.threads` → `run_scan(threads=config.threads)`
- `main.py`: Added `-t/--threads` CLI argument

### Fixed
- `ssl_enum.py`: `sig_algorithm` no longer silently unset (documented as stdlib limitation)
- `reports.py`: HTML file properly written with `encoding="utf-8"` (prevents Windows cp1252 issues)
- `reports.py`: `os.makedirs` now uses `os.path.abspath()` to handle relative paths correctly

---

## [2.0.0] – 2026-07-10

### Added – Phase 2 Enumeration Engine

- Phase 2: Modular Enumeration Engine implementation
- `recon/` package: `scanner.py`, `services.py`, `banner.py`, `http_enum.py`, `dns_enum.py`, `ssl_enum.py`, `reports.py`, `proxy.py`, `config.py`, `logger.py`, `exceptions.py`, `utils.py`
- TCP Banner Grabbing module with UTF-8/Latin-1 fallback
- HTTP/HTTPS Enumeration module: status code, server header, title, cookies, technology detection, redirect chain
- DNS Enumeration module: A, AAAA, MX, NS, TXT, CNAME, PTR records via dnspython
- SSL/TLS Enumeration module: certificate inspection, SANs, expiry warnings
- Proxy support: HTTP, SOCKS4, SOCKS5 via PySocks + requests
- JSON configuration engine with scan profiles (quick, normal, full)
- Reporting engine: Console, JSON, CSV, HTML
- Structured logging with RotatingFileHandler
- Full argparse CLI
- Initial test suite covering all Phase 2 modules

### Changed
- Replaced the Phase 1 interactive `main.py` with a full CLI
- Integrated Phase 1 TCP scanner as `recon.scanner` wrapper

---

## [1.0.0] – 2026-07-09

### Added – Phase 1 Core TCP Scanner

- Core TCP port scanner (`scanner/scanner.py`) using `socket.connect_ex()`
- DNS resolution (`scanner/dns.py`) with hostname validation
- Input validation (`scanner/utils.py`): port range, port number, IP address
- Basic interactive CLI
- Unit tests: `TestDNSResolution`, `TestValidatePort`, `TestValidatePortRange`, `TestScanPort`, `TestScanPorts`
