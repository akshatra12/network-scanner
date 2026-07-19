# Changelog

All notable changes to this project will be documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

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
