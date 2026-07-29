# ReconX — Modular Python Reconnaissance Framework

<div align="center">

```
 ____                         __  __
|  _ \ ___  ___ ___  _ __   \ \/ /
| |_) / _ \/ __/ _ \| '_ \   \  /
|  _ <  __/ (_| (_) | | | |  /  \
|_| \_\___|\___\___/|_| |_| /_/\_\
```

**v3.0.0** · by Akshatra Gupta

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python)](https://python.org)
[![Tests](https://img.shields.io/badge/Tests-476%20passing-brightgreen)](tests/)
[![Coverage](https://img.shields.io/badge/Coverage-79%25-green)](htmlcov/)
[![License](https://img.shields.io/badge/License-MIT-blue)](LICENSE)
[![Ethical Use](https://img.shields.io/badge/Use-Authorised%20Only-red)](#ethical-use)

*A professional-grade, modular TCP reconnaissance and enumeration framework built in pure Python.*

</div>

---

> ⚠️ **Ethical Notice:** ReconX is designed for **authorised** security assessments, controlled lab environments, and cybersecurity education. Only use it against systems you own or have **explicit written permission** to test. Unauthorised scanning is illegal in most jurisdictions.

---

## Table of Contents

1. [What is ReconX](#what-is-reconx)
2. [Key Features](#key-features)
3. [Architecture](#architecture)
4. [Installation](#installation)
5. [Quick Start](#quick-start)
6. [CLI Reference](#cli-reference)
7. [OS Detection](#os-detection)
8. [Scan Profiles](#scan-profiles)
9. [Output & Reports](#output--reports)
10. [Scan History & Comparison](#scan-history--comparison)
11. [Configuration](#configuration)
12. [Proxy Support](#proxy-support)
13. [Running Tests](#running-tests)
14. [Project Structure](#project-structure)
15. [Security Policy](#security-policy)
16. [License](#license)

---

## What is ReconX

ReconX is a **three-phase modular network reconnaissance framework** built entirely in Python with no external C libraries or root/admin requirements.

| Phase | Focus | Key Deliverable |
|-------|-------|----------------|
| **Phase 1** | Core Scanner | TCP socket port scanner with DNS resolution |
| **Phase 2** | Enumeration Engine | HTTP, DNS, SSL/TLS, Banner grabbing modules |
| **Phase 3** | Production Framework | Multi-host orchestration, SQLite persistence, full CLI, OS detection |

**Inspired by tools like nmap** — built from scratch to understand and demonstrate how network reconnaissance works at the socket level.

---

## Key Features

### 🔍 Scanning
- **TCP Port Scanning** — concurrent scanning via `ThreadPoolExecutor`
- **Multi-host support** — scan hostname, IPv4, or CIDR ranges (`192.168.1.0/24`)
- **Scan profiles** — `quick` (15 ports, 1s), `normal` (1000 ports), `full` (65535 ports)
- **Top-N ports** — `--top-ports 100` scans the 100 most common ports (nmap-style)
- **Host discovery** — TCP-probe based (no ICMP, no admin/root required)

### 🖥️ OS Detection (`--os`)
Passive OS fingerprinting using four independent signals:
- **Banner analysis** — extracts OS hints from service banners
- **Hostname patterns** — `LAPTOP-XXXXXXXX` → Windows 10/11
- **TTL analysis** — ping TTL=128 → Windows, TTL=64 → Linux
- **Port profile** — SMB/RDP open → Windows; SSH only → Linux

```
OS Detection Results:
  Target     : 192.168.0.112
  OS         : Windows 10/11
  Family     : Windows
  Confidence : 90%  [##################--]
  Evidence   : Banner 'LAPTOP-7ETOL9FM' on port 3306
```

### 📡 Enumeration
- **Banner Grabbing** (`--banner`) — raw service banners from open ports
- **HTTP/HTTPS** (`--http`) — status code, server, title, technologies, headers
- **DNS Records** (`--dns`) — A, AAAA, MX, NS, TXT, CNAME, PTR
- **SSL/TLS** (`--ssl`) — certificate CN, issuer, expiry, SANs, cipher

### 💾 Storage & History
- **SQLite persistence** — every scan saved automatically with UUID
- **Scan history** — `reconx history` lists all past scans
- **Scan comparison** — `reconx compare <id-a> <id-b>` shows port changes (NEW/REMOVED/UNCHANGED)

### 📊 Reports
- **Console** — coloured terminal output
- **JSON** (`--json`) — machine-readable structured output
- **CSV** (`--csv`) — spreadsheet-compatible
- **HTML** (`--html`) — full styled browser report

### 🔒 Security-First Design
- All SQL via parameterised queries — no SQL injection possible
- Proxy credentials never stored or logged
- Cookie names stored — never values
- No raw sockets — no admin/root required on Windows or Linux

---

## Architecture

```
Terminal
  → reconx scan <target> [options]
       │
       ├─ recon/cli/parser.py       argparse + coloured startup banner
       └─ recon/cli/commands.py     subcommand handlers
              │
              ├─ recon/core/targets.py      parse_targets (IPv4/CIDR/hostname)
              ├─ recon/core/discovery.py    TCP-probe host discovery
              ├─ recon/core/scanner.py      concurrent port scan
              ├─ recon/core/os_detect.py    passive OS fingerprinting
              └─ recon/core/orchestrator.py multi-host ThreadPoolExecutor
                     │
                     ├─ recon/banner.py     banner grabbing
                     ├─ recon/http_enum.py  HTTP/HTTPS enumeration
                     ├─ recon/dns_enum.py   DNS record enumeration
                     └─ recon/ssl_enum.py   TLS certificate inspection
                              │
                         recon/core/models.py   (15 typed dataclasses)
                              │
                     recon/storage/database.py   SQLite WAL schema
                     recon/storage/repository.py CRUD operations
                     recon/storage/history.py    compare_scans()
                              │
                         recon/reports.py    (console/json/csv/html)
```

---

## Installation

### Requirements
- Python 3.11+
- Windows, Linux, or macOS
- No admin/root required

### Install from source

```bash
git clone https://github.com/akshatra12/network-scanner.git
cd network-scanner

# Create virtual environment
python -m venv venv

# Activate (Windows)
.\venv\Scripts\Activate.ps1

# Activate (Linux/macOS)
source venv/bin/activate

# Install with dev dependencies
pip install -e ".[dev]"
```

### Verify installation

```bash
reconx --version
# ReconX 3.0.0
```

---

## Quick Start

```bash
# Quick scan of your router
reconx scan 192.168.1.1 --profile quick

# Full enumeration with OS detection
reconx scan 192.168.1.1 --profile normal --os --banner --http --dns --ssl

# Scan top 100 ports with OS detection
reconx scan 192.168.1.1 --top-ports 100 --os --banner

# Scan entire home network
reconx scan 192.168.1.0/24 --profile quick --os

# Save HTML report
reconx scan 192.168.1.1 --profile normal --os --banner --html

# View scan history
reconx history

# Compare two scans
reconx compare <scan-id-a> <scan-id-b>
```

---

## CLI Reference

```
 ____                         __  __
|  _ \ ___  ___ ___  _ __   \ \/ /
| |_) / _ \/ __/ _ \| '_ \   \  /
|  _ <  __/ (_| (_) | | | |  /  \
|_| \_\___|\___\___/|_| |_| /_/\_\

  v3.0.0  by Akshatra Gupta
  For authorised use only. Unauthorised scanning is illegal.
```

### Global Flags

| Flag | Description |
|------|-------------|
| `--verbose` | Enable DEBUG logging (must come **before** subcommand) |
| `--no-color` | Disable coloured output |
| `--config PATH` | Custom JSON configuration file |
| `--version` / `-V` | Show version and exit |

> ⚠️ `--verbose` must go **before** the subcommand:
> ```bash
> reconx --verbose scan 192.168.1.1 --profile quick   ✅
> reconx scan 192.168.1.1 --verbose                   ❌
> ```

### `reconx scan`

```
reconx scan <target> [options]
```

**Target examples:**
```bash
reconx scan 192.168.1.1          # Single IPv4
reconx scan example.com          # Hostname
reconx scan 192.168.1.0/24       # CIDR range
```

**Port selection (pick one):**

| Flag | Example | Description |
|------|---------|-------------|
| `--profile PROFILE` | `--profile quick` | Use a scan profile |
| `-p PORTS` | `-p 22,80,443` or `-p 1-1000` | Specific ports |
| `--top-ports N` | `--top-ports 100` | Top N common ports |

**Enumeration flags:**

| Flag | Description |
|------|-------------|
| `--os` | Passive OS detection (Windows/Linux/macOS/Android...) |
| `--banner` | Grab service banners |
| `--http` | HTTP/HTTPS enumeration |
| `--dns` | DNS record enumeration |
| `--ssl` | TLS certificate inspection |
| `--all` | Enable all of the above |
| `--skip-discovery` | Skip host probe, scan directly |

**Output flags:**

| Flag | Description |
|------|-------------|
| `--json` | Save JSON report to `reports/` |
| `--csv` | Save CSV report to `reports/` |
| `--html` | Save HTML report to `reports/` |
| `--output-dir DIR` | Custom reports directory |

**Performance flags:**

| Flag | Description |
|------|-------------|
| `--workers N` / `-w N` | Concurrent threads (default: 50) |
| `--timeout S` / `-T S` | Per-port TCP timeout in seconds |
| `--proxy URL` | SOCKS5/HTTP proxy |

### `reconx history`

```bash
reconx history                     # List last 20 scans
reconx history --target 192.168.1.1  # Filter by target
reconx history --limit 50          # Show last 50 scans
```

### `reconx show`

```bash
reconx show <scan-id>   # Full details of a specific scan
```

### `reconx compare`

```bash
reconx compare <scan-id-a> <scan-id-b>   # Show port changes between two scans
```

Output shows:
- 🟢 **NEW** — ports that opened since the first scan
- 🔴 **REMOVED** — ports that closed
- ⚪ **UNCHANGED** — ports present in both

---

## OS Detection

ReconX uses **passive OS fingerprinting** — no raw sockets, no special privileges required.

### How it works

| Signal | Method | Confidence |
|--------|--------|-----------|
| **Service Banner** | Extracts OS name from MySQL, SSH, HTTP banners | High (85–90%) |
| **Hostname Pattern** | `LAPTOP-XXXXXXXX` / `DESKTOP-XXXXXXXX` → Windows | High (85–90%) |
| **TTL Analysis** | Ping TTL=128 → Windows, TTL=64 → Linux | Medium (55–65%) |
| **Port Profile** | SMB/RDP (135,139,445,3389) open → Windows | Medium (65%) |

### TTL Reference

| TTL Observed | Initial TTL | OS Family |
|-------------|-------------|-----------|
| 120–128 | 128 | **Windows** |
| 60–70 | 64 | **Linux / Android** |
| 50–60 | 64 | **macOS** |
| 248–255 | 255 | **Network Device (Router/Switch)** |

### Detectable OS families

`Windows` · `Linux` · `Ubuntu Linux` · `Kali Linux` · `Debian Linux` · `CentOS` · `macOS` · `Android` · `iOS` · `BSD` · `Network Device` · `MikroTik RouterOS` · `Cisco IOS`

### Example

```bash
reconx scan 192.168.0.112 -p 3306 --os --banner
```

```
OS Detection Results:
  Target     : 192.168.0.112
  OS         : Windows 10/11
  Family     : Windows
  Confidence : 90%  [##################--]
  TTL        : 128
  Evidence:
    • Banner on port 3306: 'LAPTOP-7ETOL9FM is not allowed to connect...'
  Methods: banner-analysis, hostname-pattern, ttl-analysis, port-profile
```

---

## Scan Profiles

| Profile | Ports | Timeout | Workers | Best For |
|---------|-------|---------|---------|---------|
| `quick` | Top 15 | 1.0s | 100 | Fast host overview |
| `normal` | 1–1000 | 2.0s | 50 | Standard assessment |
| `full` | 1–65535 | 5.0s | 25 | Thorough scan |
| `custom` | User-defined | 2.0s | 50 | Specific targets |

```bash
reconx scan 192.168.1.1 --profile quick    # ~2 seconds
reconx scan 192.168.1.1 --profile normal   # ~45 seconds
reconx scan 192.168.1.1 --profile full     # ~5 minutes
reconx scan 192.168.1.1 --top-ports 100   # ~15 seconds
```

---

## Output & Reports

### Console Output (default)

```
═════════════════════════════════════════════════════════════════
  ReconX Scan Report  ·  192.168.1.1
═════════════════════════════════════════════════════════════════
  Target IP:     192.168.1.1
  Scan Time:     2026-07-29T18:59:09+00:00
  Duration:      2.03s
  Ports Scanned: 50 total, 3 open

─── Discovered Services ─────────────────────────────────────────
  [+] Port 22/tcp    —  SSH
      Banner: SSH-2.0-OpenSSH_8.9p1 Ubuntu-3ubuntu0.6
  [+] Port 80/tcp    —  HTTP
  [+] Port 443/tcp   —  HTTPS
═════════════════════════════════════════════════════════════════
```

### HTML Report

```bash
reconx scan 192.168.1.1 --profile normal --html
start reports\reconx_192_168_1_1_<timestamp>.html
```

### JSON Report (for scripting)

```bash
reconx scan 192.168.1.1 --profile quick --json
cat reports\reconx_192_168_1_1_<timestamp>.json
```

---

## Scan History & Comparison

Every scan is automatically saved to SQLite (`data/reconx.db`).

```bash
# List all saved scans
reconx history

# Output:
# SCAN ID          TARGET          PROFILE   STATUS    PORTS  DATE
# abc123...        192.168.1.1     normal    success   3      2026-07-29

# Show full details
reconx show abc123

# Compare two scans (track changes over time)
reconx compare abc123 def456
```

**Comparison output:**
```
Port Changes: 192.168.1.1 (scan-a → scan-b)
  [NEW]       Port 8080/tcp  —  HTTP-Alt
  [REMOVED]   Port 23/tcp    —  Telnet
  [UNCHANGED] Port 22/tcp    —  SSH
  [UNCHANGED] Port 80/tcp    —  HTTP
```

---

## Configuration

Create a custom config file (JSON) and pass with `--config`:

```json
{
  "timeout": 3.0,
  "workers": 75,
  "data_dir": "my_scans",
  "output_dir": "my_reports",
  "log_dir": "logs",
  "banner_timeout": 3.0
}
```

### Configuration Precedence (highest → lowest)

```
CLI flags  >  --config file  >  --profile  >  default_config.json  >  AppConfig defaults
```

---

## Proxy Support

```bash
# SOCKS5
reconx scan 192.168.1.1 --proxy socks5://127.0.0.1:9050

# SOCKS5 with authentication
reconx scan 192.168.1.1 --proxy socks5://user:pass@proxy.example.com:1080

# HTTP proxy
reconx scan 192.168.1.1 --proxy http://127.0.0.1:8080
```

> Proxy credentials are **never stored in the database or written to log files**.

---

## Running Tests

```bash
# Activate virtual environment first
.\venv\Scripts\Activate.ps1   # Windows
source venv/bin/activate       # Linux/macOS

# Run full test suite
pytest tests/ -v

# Run with coverage report
pytest tests/ --cov=recon --cov=scanner --cov-report=term-missing

# Run unit tests only (no network, fast)
pytest tests/unit/ -v

# Run integration tests
pytest tests/integration/ -v

# Run a specific test file
pytest tests/unit/test_models.py -v

# Run with HTML coverage report
pytest tests/ --cov=recon --cov-report=html
start htmlcov\index.html
```

### Test Results

```
476 / 476 PASSED
Coverage: 79.02%  (minimum: 70%)
Runtime:  ~20 seconds
```

### Test Suite Breakdown

| File | Tests | Coverage Focus |
|------|------:|---------------|
| `test_models.py` | 40 | Typed data models |
| `test_targets.py` | 30 | IPv4/hostname/CIDR parsing |
| `test_discovery.py` | 15 | TCP probe host discovery |
| `test_scanner_v3.py` | 16 | Concurrent scan engine |
| `test_orchestrator.py` | 17 | Multi-host orchestration |
| `test_storage.py` | 28 | SQLite CRUD |
| `test_repository_extended.py` | 15 | DNS deserialization, ordering |
| `test_comparison.py` | 17 | Scan diff logic |
| `test_cli.py` | 32 | CLI argument parsing |
| `test_commands.py` | 17 | Command handlers (mocked) |
| `test_config_phase3.py` | 41 | Config validation |
| `test_logger.py` | 24 | Logging + sanitisation |
| `test_utils.py` | 29 | Port parsing, IP validation |
| Integration tests | 19 | End-to-end pipeline |
| Phase 1+2 legacy | 96 | All prior phases |

---

## Project Structure

```
network-scanner/
├── recon/
│   ├── core/                    # Phase 3 typed pipeline
│   │   ├── models.py            # 15 typed dataclasses
│   │   ├── targets.py           # Target parser (IPv4/CIDR/hostname)
│   │   ├── discovery.py         # TCP host discovery (no ICMP)
│   │   ├── scanner.py           # Concurrent port scanner
│   │   ├── orchestrator.py      # Multi-host ThreadPoolExecutor
│   │   └── os_detect.py         # Passive OS fingerprinting
│   ├── storage/                 # Persistence layer
│   │   ├── database.py          # SQLite schema (WAL mode)
│   │   ├── repository.py        # CRUD operations
│   │   └── history.py           # Scan comparison engine
│   ├── cli/                     # Command-line interface
│   │   ├── parser.py            # argparse + startup banner
│   │   └── commands.py          # Subcommand handlers
│   ├── banner.py                # Banner grabbing
│   ├── http_enum.py             # HTTP/HTTPS enumeration
│   ├── dns_enum.py              # DNS record collection
│   ├── ssl_enum.py              # TLS certificate inspection
│   ├── config.py                # AppConfig + profiles
│   ├── logger.py                # Structured logging
│   ├── reports.py               # Console/JSON/CSV/HTML reports
│   ├── proxy.py                 # Proxy support
│   └── utils.py                 # Shared utilities
├── scanner/                     # Phase 1 core (preserved)
│   ├── scanner.py
│   ├── banner.py
│   ├── dns.py
│   └── services.py
├── tests/
│   ├── unit/                    # 380 unit tests
│   └── integration/             # 19 integration tests
├── config/
│   ├── default_config.json      # Default settings
│   └── scan_profiles.json       # quick/normal/full/custom
├── docs/
│   ├── installation.md
│   └── cli-reference.md
├── examples/
│   ├── basic_scan.py
│   └── multi_host_scan.py
├── data/                        # SQLite database (auto-created)
├── reports/                     # Generated reports (auto-created)
├── .github/workflows/tests.yml  # CI/CD pipeline
├── pyproject.toml               # Package config + entrypoint
├── SECURITY.md
├── CONTRIBUTING.md
└── CHANGELOG.md
```

---

## Security Policy

See [SECURITY.md](SECURITY.md) for the full policy.

**Intended for:**
- Authorised penetration testing
- Controlled lab environments (e.g. Kali VM, Metasploitable)
- Cybersecurity education and CTF practice
- Your own devices and networks

**Out of scope — will never be implemented:**
- Automated exploitation or shellcode delivery
- Credential brute-forcing or password attacks
- Denial-of-service techniques
- Malware, reverse shells, or C2 frameworks
- Stealth scanning to bypass firewalls on unauthorised targets

---

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for full version history.

### v3.0.0 (2026-07-29)
- Multi-host orchestration with CIDR support
- SQLite persistent scan history
- Passive OS detection (`--os`) — Windows/Linux/macOS/Android
- Top-N port scanning (`--top-ports N`)
- Full CLI with startup banner (`reconx scan / history / show / compare`)
- 476 tests, 79% coverage, GitHub Actions CI

### v2.0.0
- HTTP, DNS, SSL/TLS, Banner enumeration modules
- Proxy support (SOCKS4/5/HTTP)
- JSON, CSV, HTML reports

### v1.0.0
- Core TCP port scanner
- DNS resolution, service identification

---

## License

MIT License — see [LICENSE](LICENSE)

---

<div align="center">
Built with Python · No root required · For authorised use only
</div>
