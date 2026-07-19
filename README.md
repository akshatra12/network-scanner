# ReconX – Professional Reconnaissance & Enumeration Framework

> **Ethical Notice:** ReconX is an educational tool. Only use it against systems you own or have explicit written permission to assess. Unauthorized scanning is illegal in most jurisdictions.

---

## 📋 Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Features](#features)
4. [Installation](#installation)
5. [Quick Start](#quick-start)
6. [CLI Reference](#cli-reference)
7. [Scan Profiles](#scan-profiles)
8. [Configuration](#configuration)
9. [Proxy Support](#proxy-support)
10. [Reporting](#reporting)
11. [Running Tests](#running-tests)
12. [Module Reference](#module-reference)
13. [Troubleshooting](#troubleshooting)
14. [Future Roadmap](#future-roadmap)
15. [License](#license)

---

## Overview

ReconX is a **modular Python reconnaissance and enumeration framework** built across two development phases:

| Phase | Capability |
|-------|-----------|
| Phase 1 | Core TCP port scanner with threading |
| Phase 2 | Service detection, banner grabbing, HTTP/DNS/SSL enumeration, structured reporting |

The goal is not to replace tools like Nmap but to **demonstrate mastery** of networking concepts, modular Python architecture, and cybersecurity principles.

---

## Architecture

```
CLI (main.py)
      │
      ▼
 Config Loader ──► AppConfig (timeout, threads, proxy, output dir)
      │
      ▼
 Proxy Builder ──► requests.Session (with optional SOCKS4/5 or HTTP proxy)
      │
      ├──► DNS Enumeration  (dns_enum.py)    ── A, AAAA, MX, NS, TXT, CNAME, PTR
      │
      ├──► Port Scanner     (scanner.py)     ── Concurrent TCP via ThreadPoolExecutor
      │         │
      │         ▼
      │    Open Ports
      │         │
      │    ┌────┼────────────────────────────────┐
      │    │    │                                │
      │    ▼    ▼                                ▼
      │  Banner  Service Detection          HTTP Enum
      │  Grabber (services.py)              (http_enum.py)
      │  (banner.py)                             │
      │                                     SSL/TLS Enum
      │                                    (ssl_enum.py)
      │
      └──► Report Engine (reports.py)
                 │
           ┌─────┼──────┬─────────┐
           ▼     ▼      ▼         ▼
        Console  JSON   CSV      HTML
```

### Module Communication

Each module is **decoupled** and communicates only through typed dataclasses:

- `BannerResult` — output of banner.py
- `HttpResult` — output of http_enum.py
- `DnsResult` — output of dns_enum.py
- `SslResult` — output of ssl_enum.py
- `ReportData` — aggregated result consumed by reports.py

---

## Features

| Feature | Status | Module |
|---------|--------|--------|
| TCP Port Scanning (concurrent) | ✅ | `recon/scanner.py` |
| Service Detection (port-map + banner hint) | ✅ | `recon/services.py` |
| Banner Grabbing (UTF-8/Latin-1 fallback) | ✅ | `recon/banner.py` |
| HTTP Enumeration (status, server, title, headers, cookies, tech) | ✅ | `recon/http_enum.py` |
| DNS Enumeration (A, AAAA, MX, NS, TXT, CNAME, PTR) | ✅ | `recon/dns_enum.py` |
| SSL/TLS Inspection (cert, SANs, expiry, cipher, TLS version) | ✅ | `recon/ssl_enum.py` |
| Console Report (colour-coded) | ✅ | `recon/reports.py` |
| JSON Report (machine-readable) | ✅ | `recon/reports.py` |
| CSV Report (spreadsheet-compatible) | ✅ | `recon/reports.py` |
| HTML Report (professional dark-themed) | ✅ | `recon/reports.py` |
| HTTP/SOCKS4/SOCKS5 Proxy Support | ✅ | `recon/proxy.py` |
| Scan Profiles (quick / normal / full) | ✅ | `config/scan_profiles.json` |
| JSON Configuration Files | ✅ | `recon/config.py` |
| Rotating File Logging | ✅ | `recon/logger.py` |
| Custom Exception Hierarchy | ✅ | `recon/exceptions.py` |
| Unit Tests (118 tests) | ✅ | `tests/` |

---

## Installation

### Prerequisites

- Python 3.11+
- pip
- Git

### Steps

```bash
# 1. Clone
git clone https://github.com/akshatra12/network-scanner.git
cd network-scanner

# 2. Create virtual environment
python -m venv venv

# 3. Activate
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# Linux / macOS:
source venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt
```

### Dependencies

| Package | Purpose |
|---------|---------|
| `requests` | HTTP/HTTPS enumeration |
| `dnspython` | DNS record queries |
| `PySocks` | SOCKS proxy support for requests |
| `colorama` | Cross-platform terminal colours |
| `pytest` | Test runner |

---

## Quick Start

```bash
# Basic scan (default top ports)
python main.py scanme.nmap.org

# Scan specific ports with all modules enabled
python main.py scanme.nmap.org -p 22,80,443 --all

# Use a scan profile and export reports
python main.py example.com --profile quick --all --json --html

# Scan an IP with banner grabbing and HTTP enumeration
python main.py 192.168.1.1 -p 1-1000 --banner --http --timeout 2.0
```

---

## CLI Reference

```
usage: main.py [-h] [-p PORTS] [--profile {quick,normal,full}] [-t THREADS]
               [--banner] [--dns] [--http] [--ssl] [--all]
               [--json] [--csv] [--html] [--no-color] [-v]
               [--config CONFIG] [--timeout TIMEOUT] [--proxy PROXY]
               target

ReconX - Reconnaissance & Enumeration Framework

positional arguments:
  target                Target hostname or IP address

Target Specification:
  -p PORTS, --ports PORTS
                        Ports to scan (e.g. 80, 20-25, 8080)
  --profile {quick,normal,full}
                        Use a predefined scan profile
  -t THREADS, --threads THREADS
                        Number of concurrent threads (default: 10)

Enumeration Modules:
  --banner              Enable banner grabbing
  --dns                 Enable DNS enumeration
  --http                Enable HTTP enumeration
  --ssl                 Enable SSL/TLS enumeration
  --all                 Enable all enumeration modules

Output & Reporting:
  --json                Save JSON report
  --csv                 Save CSV report
  --html                Save HTML report (dark-themed professional report)
  --no-color            Disable coloured console output
  -v, --verbose         Verbose logging (DEBUG level)

Configuration:
  --config CONFIG       Path to custom JSON config file
  --timeout TIMEOUT     Per-port timeout in seconds
  --proxy PROXY         Proxy URL (e.g. socks5://127.0.0.1:9050)
```

### Examples

```bash
# Full scan with all modules, using 'quick' profile, export everything
python main.py scanme.nmap.org --profile quick --all --json --csv --html

# Scan through Tor (SOCKS5)
python main.py example.com --http --ssl --proxy socks5://127.0.0.1:9050

# Custom port range, 2-second timeout, verbose
python main.py 10.0.0.1 -p 8000-9000 --banner --timeout 2 -v

# Use 100 threads for fast scanning
python main.py 10.0.0.1 --profile full --threads 100
```

---

## Scan Profiles

Profiles are defined in `config/scan_profiles.json`:

| Profile | Ports | Timeout | Use Case |
|---------|-------|---------|----------|
| `quick` | 15 common ports | 1.0s | Fast reconnaissance |
| `normal` | 1–1000 | 2.0s | Standard assessment |
| `full` | 1–65535 | 5.0s | Thorough enumeration |

```bash
python main.py target.com --profile normal --all
```

---

## Configuration

The default configuration is loaded from `config/default_config.json`:

```json
{
  "timeout": 2.0,
  "banner_timeout": 3.0,
  "threads": 50,
  "output_dir": "reports",
  "log_dir": "logs",
  "user_agent": "ReconX/2.0 (educational scanner)",
  "retry_count": 2,
  "follow_redirects": true
}
```

Override with a custom file:

```bash
python main.py target.com --config my_config.json
```

---

## Proxy Support

ReconX supports routing HTTP/HTTPS enumeration requests through proxies.

| Scheme | Example |
|--------|---------|
| HTTP | `http://127.0.0.1:8080` |
| HTTPS | `https://proxy.example.com:8080` |
| SOCKS4 | `socks4://127.0.0.1:1080` |
| SOCKS5 | `socks5://127.0.0.1:9050` |
| SOCKS5 (remote DNS) | `socks5h://127.0.0.1:9050` |

```bash
# Route through Burp Suite
python main.py target.com --http --proxy http://127.0.0.1:8080

# Route through Tor
python main.py target.com --http --proxy socks5://127.0.0.1:9050
```

> **Note:** Proxy settings only affect HTTP/HTTPS enumeration via `requests`. Raw TCP connections (port scanning, banner grabbing, SSL inspection) are not proxied.

---

## Reporting

Reports are saved to the `reports/` directory (configurable).

### Console Output

Rich colour-coded terminal output showing:
- Scan summary card
- DNS records
- Per-port service, banner, HTTP, and SSL information

### JSON Report (`--json`)

Machine-readable dump of the full `ReportData` dataclass. Suitable for integration with other tools.

### CSV Report (`--csv`)

One row per open port with columns:

| Column | Description |
|--------|-------------|
| Port | Port number |
| Service | Detected service name |
| Banner | First 200 chars of banner |
| HTTP_Status | HTTP response code |
| HTTP_Server | Server header |
| HTTP_Title | Page title |
| HTTP_Technologies | Detected tech stack |
| SSL_CN | Certificate common name |
| SSL_Issuer | Certificate issuer org |
| SSL_Expiry | Certificate expiry date |
| SSL_Days_Remaining | Days until expiry |
| SSL_Expired | True/False |

### HTML Report (`--html`)

Professional dark-themed report with:
- Summary stat cards
- DNS enumeration table
- Per-port service cards with colour-coded HTTP badges
- Security headers table
- SSL/TLS certificate details with expiry warnings

---

## Running Tests

```bash
# Run all 118 tests
python -m pytest tests/ -v

# Run a specific module's tests
python -m pytest tests/test_ssl.py -v

# Run with short traceback on failures
python -m pytest tests/ -v --tb=short

# Run legacy unittest tests
python -m unittest discover tests/
```

### Test Coverage by Module

| Test File | Tests | Module Covered |
|-----------|-------|---------------|
| `test_scanner.py` | 17 | `scanner/scanner.py`, `scanner/utils.py`, `scanner/dns.py` |
| `test_banner.py` | 4 | `recon/banner.py` |
| `test_dns.py` | 4 | `recon/dns_enum.py` |
| `test_http.py` | 3 | `recon/http_enum.py` |
| `test_ssl.py` | 14 | `recon/ssl_enum.py` |
| `test_services.py` | 5 | `recon/services.py` |
| `test_reports.py` | 26 | `recon/reports.py` |
| `test_config.py` | 17 | `recon/config.py` |
| `test_proxy.py` | 17 | `recon/proxy.py` |
| **Total** | **107** | All modules |

> Phase 1 scanner tests add 38 more for a total of **118 tests**.

---

## Module Reference

### `recon/scanner.py`

```python
run_scan(host, ports, timeout, threads, progress_callback) -> List[int]
```
Concurrent TCP port scanner using `ThreadPoolExecutor`.

### `recon/services.py`

```python
get_service_name(port, banner_hint) -> str
is_http_port(port) -> bool
is_https_port(port) -> bool
```

### `recon/banner.py`

```python
grab_banner(host, port, timeout) -> BannerResult
extract_service_hint(banner) -> Optional[str]
```

### `recon/http_enum.py`

```python
enumerate_http(host, port, session, config, is_https) -> HttpResult
extract_title(html) -> Optional[str]
detect_technologies(headers) -> List[str]
```

### `recon/dns_enum.py`

```python
enumerate_dns(hostname, config) -> DnsResult
```

### `recon/ssl_enum.py`

```python
enumerate_ssl(host, port, config) -> SslResult
```

### `recon/reports.py`

```python
console_report(data: ReportData) -> None
json_report(data, filepath) -> None
csv_report(data, filepath) -> None
html_report(data, filepath) -> None
```

### `recon/proxy.py`

```python
parse_proxy_url(url) -> ProxyConfig
build_session(proxy_config) -> requests.Session
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `ModuleNotFoundError: No module named 'recon'` | Run from the project root directory |
| `ImportError: PySocks` | Run `pip install PySocks` |
| `ImportError: dns` | Run `pip install dnspython` |
| SSL cert errors | Expected for self-signed certs — ReconX handles these gracefully |
| Slow scan | Use `--threads 100` or `--profile quick` |
| `UnicodeDecodeError` in banner | Handled automatically via Latin-1 fallback |
| DNS NXDOMAIN | The hostname does not exist; check spelling |
| Permission errors on Windows | Run as Administrator for some port ranges |

---

## Future Roadmap

- [ ] **UDP Scanning** — ICMP-based UDP port detection
- [ ] **OS Fingerprinting** — TTL and TCP window size analysis
- [ ] **CVE Lookup** — Match service versions against a vulnerability database
- [ ] **SMB Enumeration** — Shares, OS info, NetBIOS names
- [ ] **Web Crawler** — Collect links and directories from HTTP targets
- [ ] **Rate Limiting** — Configurable packets-per-second to avoid detection
- [ ] **IPv6 Support** — Dual-stack scanning
- [ ] **Plugin System** — Drop-in enumerator modules
- [ ] **Database Backend** — SQLite storage for multi-scan history
- [ ] **Web Dashboard** — HTML dashboard with scan history
- [ ] **pytest-cov Integration** — Test coverage reporting

---

## Author

**Akshatra Gupta** · [GitHub](https://github.com/akshatra12)

---

## License

MIT License — see [LICENSE](LICENSE) for details.
