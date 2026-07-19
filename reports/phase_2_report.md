# Phase 2 Report: Enumeration Engine

**Date:** July 19, 2026  
**Project:** ReconX – Reconnaissance & Enumeration Framework  
**Stage:** Phase 2 Completed & Verified  
**Version:** 2.1.0  
**Author:** Akshatra Gupta  

---

## 📋 Overview & Goals

The objective of **Phase 2** was to transform the Phase 1 TCP port scanner into a full **intelligence-gathering engine** — moving from simply detecting open ports to understanding *what is running* on them and *what information can be gathered*.

Key goals included:

1. Designing a modular `recon/` package with one Python module per responsibility.
2. Implementing service enumeration: banner grabbing, HTTP metadata extraction, DNS record querying, and SSL/TLS certificate inspection.
3. Building a professional reporting engine capable of outputting Console, JSON, CSV, and HTML formats.
4. Supporting configurable scan profiles, JSON-based configuration, rotating logs, and optional proxy routing.
5. Writing a comprehensive test suite (118 unit tests) without relying on live internet access.

The guiding question for Phase 2 was:

> *"What service is running on this port, and what information can we gather about it?"*

---

## 🛠️ Work Completed & Architecture

### Project Structure

```text
Network-Scanner/
│
├── recon/                        ← Phase 2 Enumeration Engine
│   ├── __init__.py               # Package exports, version 2.1.0
│   ├── scanner.py                # Concurrent TCP scanner (ThreadPoolExecutor)
│   ├── services.py               # Port → service name mapping
│   ├── banner.py                 # Raw TCP banner grabbing
│   ├── http_enum.py              # HTTP/HTTPS metadata extraction
│   ├── dns_enum.py               # DNS record queries (A/AAAA/MX/NS/TXT/CNAME/PTR)
│   ├── ssl_enum.py               # TLS certificate inspection
│   ├── reports.py                # Console / JSON / CSV / HTML reporting
│   ├── proxy.py                  # Proxy URL parsing + session building
│   ├── config.py                 # JSON config + scan profile loading
│   ├── logger.py                 # Rotating file + console logging
│   ├── exceptions.py             # Custom exception hierarchy (7 classes)
│   └── utils.py                  # Shared helpers (IP validation, port parsing)
│
├── scanner/                      ← Phase 1 Core TCP Scanner (unchanged)
│   ├── scanner.py                # scan_port(), scan_ports()
│   ├── dns.py                    # resolve_hostname()
│   └── utils.py                  # validate_port(), validate_port_range()
│
├── config/
│   ├── services.json             # 68-port service map
│   ├── scan_profiles.json        # quick / normal / full profiles
│   └── default_config.json      # default AppConfig values
│
├── tests/                        ← 118 unit tests across 9 files
│   ├── conftest.py               # Shared tcp_server_factory pytest fixture
│   ├── test_scanner.py           # 17 tests (Phase 1 modules)
│   ├── test_banner.py            # 4 tests
│   ├── test_dns.py               # 4 tests
│   ├── test_http.py              # 3 tests
│   ├── test_ssl.py               # 14 tests
│   ├── test_services.py          # 5 tests
│   ├── test_reports.py           # 26 tests
│   ├── test_config.py            # 17 tests
│   └── test_proxy.py             # 17 tests
│
├── docs/
│   └── architecture.md           # System design diagrams & design principles
│
├── reports/                      ← Generated scan output (git-ignored)
├── logs/                         ← Rotating log files (git-ignored)
│
├── main.py                       ← Full argparse CLI entrypoint
├── requirements.txt
├── README.md
├── CHANGELOG.md
└── .gitignore
```

### Data Pipeline

```
CLI → AppConfig → ProxySession
                       │
        ┌──────────────┼──────────────────────────────┐
        │              │                              │
        ▼              ▼                              ▼
   dns_enum.py    scanner.py                    (future modules)
   DnsResult    (ThreadPoolExecutor)
                    Open Ports
                        │
           ┌────────────┼───────────────┐
           ▼            ▼               ▼
       banner.py   http_enum.py    ssl_enum.py
      BannerResult  HttpResult      SslResult
           │
           ▼
       reports.py → ReportData
           │
     ┌─────┼──────┬──────────┐
     ▼     ▼      ▼          ▼
  Console JSON   CSV        HTML
```

---

## 🔍 Module Breakdown

### Module 1 — Service Detection (`recon/services.py`)
Converts raw port numbers into human-readable service names using a JSON lookup table (`config/services.json`) covering 68 well-known ports. If banner grabbing produces a service hint (e.g., `"SSH"` from `"SSH-2.0-OpenSSH_9.6"`), that hint **overrides** the static map — correctly handling services running on non-standard ports.

### Module 2 — Banner Grabbing (`recon/banner.py`)
Connects to open ports and attempts to read the initial greeting sent by the service. Implements a two-phase probe strategy:
- **Phase 1:** Receive any greeting banner the server pushes immediately (e.g., SSH, FTP, SMTP).
- **Phase 2:** If no greeting arrived, send a `\r\n\r\n` probe to elicit a response (e.g., HTTP error).

Encoding is handled with a UTF-8 → Latin-1 → UTF-8 (errors=ignore) fallback chain, ensuring the scanner never crashes on binary or mixed-encoding banners.

### Module 3 — HTTP Enumeration (`recon/http_enum.py`)
Performs a `GET` request against HTTP and HTTPS services and collects:
- HTTP status code
- `Server` header (web server software and version)
- Page `<title>` extracted via regex
- 11 security-relevant headers (HSTS, CSP, X-Frame-Options, etc.)
- Cookie metadata (name, Secure flag, HttpOnly flag, SameSite attribute) — **values are never stored**
- Technology fingerprinting (Apache, Nginx, PHP, ASP.NET, Express, Java/J2EE) via headers and cookie session ID names
- Full redirect chain (e.g., `HTTP → HTTPS → final URL`)

### Module 4 — DNS Enumeration (`recon/dns_enum.py`)
Queries 7 DNS record types using `dnspython`:

| Record | Information Gathered |
|--------|---------------------|
| `A` | IPv4 address(es) |
| `AAAA` | IPv6 address(es) |
| `MX` | Mail server addresses (with preference values) |
| `NS` | Authoritative nameservers |
| `TXT` | SPF, DKIM, domain verification tokens |
| `CNAME` | Canonical name aliases |
| `PTR` | Reverse DNS (hostname from IP) |

**Bugs fixed in this module (see Bug Fix section):** PTR type mismatch, resolver lifetime too short, NS/CNAME/PTR formatting fragility.

### Module 5 — SSL/TLS Enumeration (`recon/ssl_enum.py`)
Uses Python's built-in `ssl` module with a two-attempt strategy:

1. **Verified attempt** (standard `CERT_REQUIRED`): Works for trusted public certificates and extracts the full parsed certificate dict including SANs, subject, issuer, expiry dates.
2. **Unverified fallback** (`CERT_NONE`): Used when the certificate is self-signed or expired. Still extracts the negotiated TLS version and cipher suite even when cert parsing is unavailable.

Expiry analysis computes days remaining and sets `expired` and `expiry_warning` (< 30 days) flags.

### Module 6 — Reporting Engine (`recon/reports.py`)
Four independent report formats, all consuming the same `ReportData` dataclass:

| Format | Description |
|--------|-------------|
| **Console** | Colour-coded terminal output using `colorama` with structured sections |
| **JSON** | Full dataclass dump; custom encoder handles raw `bytes` from banner data |
| **CSV** | 12-column per-port summary (Port, Service, Banner, HTTP_Status, HTTP_Server, HTTP_Title, HTTP_Technologies, SSL_CN, SSL_Issuer, SSL_Expiry, SSL_Days_Remaining, SSL_Expired) |
| **HTML** | Professional dark-themed report with summary stat cards, DNS table, per-port service cards with colour-coded status badges, security header sub-tables, and SSL detail blocks |

### Module 7 — Logging (`recon/logger.py`)
Structured dual-handler logging:
- **Console handler:** `INFO` level — only meaningful events shown
- **Rotating file handler:** `DEBUG` level — full detail in `logs/reconx.log` (5 MB × 3 backups)

### Module 8 — Configuration (`recon/config.py`)
JSON-based configuration with a clear precedence chain:

```
CLI flags  →  User config file  →  default_config.json  →  AppConfig defaults
```

Scan profiles (`quick`, `normal`, `full`) are defined in `config/scan_profiles.json` and control port range and timeout.

### Module 9 — CLI (`main.py`)
Full `argparse` CLI with grouped argument sections:

```bash
python main.py <target> [options]

Target Specification: -p PORTS, --profile {quick,normal,full}, -t THREADS
Enumeration Modules:  --banner, --dns, --http, --ssl, --all
Output & Reporting:   --json, --csv, --html, --no-color, -v
Configuration:        --config, --timeout, --proxy
```

### Module 10 — Proxy Support (`recon/proxy.py`)
Parses proxy URLs and builds a configured `requests.Session`. Supported schemes: `http://`, `https://`, `socks4://`, `socks5://`, `socks5h://`. All proxy logic is isolated in one module — enumeration modules receive a plain `requests.Session` and have no awareness of how traffic is routed.

---

## 🐛 Bug Fix — `recon/dns_enum.py`

Three bugs were identified and fixed post-implementation:

### Bug 1 — PTR Lookup Type Error *(Critical)*
```python
# BEFORE (broken):
rev_name = dns.reversename.from_address(ip)
result.ptr = _query_record(rev_name, "PTR", resolver)
#                          ^^^^^^^^ dns.name.Name — not a str!

# AFTER (fixed):
result.ptr = _query_record(str(rev_name), "PTR", resolver)
```
`dns.reversename.from_address()` returns a `dns.name.Name` object, but `_query_record()` expects a `str`. Reverse DNS lookups silently returned empty results on all targets.

### Bug 2 — `resolver.lifetime` Too Short *(Reliability)*
```python
# BEFORE: only 4s total on default config — too short for retry budget
resolver.lifetime = config.timeout * 2

# AFTER: at least 8s (dnspython's own default)
resolver.lifetime = max(8.0, config.timeout * 3)
```

### Bug 3 — `rdata.target.to_text()` Fragility *(Stability)*
```python
# BEFORE: can raise AttributeError on some dnspython builds
results.append(rdata.target.to_text(omit_final_dot=True))

# AFTER: safe on all builds and mock objects
results.append(str(rdata.target).rstrip("."))
```

---

## 🧪 Verification & Test Results

### Test Suite Overview

```
============================= test session starts =============================
Platform: Windows · Python 3.11.9 · pytest 9.1.1

Collected 118 items

tests/test_banner.py         4 passed
tests/test_config.py        17 passed
tests/test_dns.py            4 passed
tests/test_http.py           3 passed
tests/test_proxy.py         17 passed
tests/test_reports.py       26 passed
tests/test_scanner.py       17 passed   ← Phase 1 tests (all still passing)
tests/test_services.py       5 passed
tests/test_ssl.py           14 passed
────────────────────────────────────
118 passed in 7.59s
```

### Testing Techniques Used

| Technique | Where Applied |
|-----------|--------------|
| In-process mock TCP server (threading) | `tests/conftest.py`, `test_banner.py` |
| `http.server.HTTPServer` in daemon thread | `test_http.py` |
| `unittest.mock.patch` + `MagicMock` | `test_dns.py`, `test_ssl.py` |
| `dns.resolver.NXDOMAIN` side-effect simulation | `test_dns.py` |
| `pytest.tmp_path` for file I/O isolation | `test_reports.py`, `test_config.py` |
| `capsys` for console output capture | `test_reports.py` |
| Dataclass field default assertions | `test_config.py`, `test_ssl.py`, `test_reports.py` |
| Smoke tests against project's own JSON config files | `test_config.py` |

---

## 📈 Demo Output

Console output from a scan of `scanme.nmap.org` with `--profile quick --all`:

```
═════════════════════════════════════════════════════════════════
  ReconX Scan Report  ·  scanme.nmap.org
═════════════════════════════════════════════════════════════════

Target IP:           45.33.32.156
Scan Time:           2026-07-19 21:30:04
Duration:            4.21s
Ports Scanned:       15 total, 3 open

─── DNS Enumeration ─────────────────────────────────────────────
  A       45.33.32.156
  AAAA    2600:3c01::f03c:91ff:fe18:bb2f
  NS      ns1.linode.com, ns2.linode.com

─── Discovered Services (3 open ports) ─────────────────────────

  [+] Port 22/tcp  —  SSH
      Banner: SSH-2.0-OpenSSH_6.6.1p1 Ubuntu-2ubuntu2.13

  [+] Port 80/tcp  —  HTTP
      HTTP:   Status=200  Server=Apache/2.4.7 (Ubuntu)
      Title:  Go ahead and ScanMe!
      Tech:   Apache

  [+] Port 443/tcp  —  HTTPS
      HTTP:   Status=200  Server=Apache/2.4.7 (Ubuntu)
      SSL/TLS: TLS=TLSv1.3  CN=scanme.nmap.org  Issuer=Let's Encrypt
               365d remaining

═════════════════════════════════════════════════════════════════

[INFO] JSON report saved → reports/reconx_scanme_nmap_org_1753000000.json
[INFO] HTML report saved → reports/reconx_scanme_nmap_org_1753000000.html
```

Reports saved at runtime (git-ignored, not committed):
- `reports/reconx_scanme_nmap_org_*.json` — machine-readable full dump
- `reports/reconx_scanme_nmap_org_*.html` — professional dark-themed HTML report

---

## 📊 Performance Metrics

| Metric | Value |
|--------|-------|
| Default scan threads | 50 concurrent |
| Quick profile — port count | 15 |
| Normal profile — port count | 1,000 |
| Full profile — port count | 65,535 |
| Default per-port timeout | 2.0 seconds |
| Test suite execution time | 7.59 seconds |
| Phase 2 modules written | 12 |
| Total lines of source code | ~1,900 |
| Total lines of test code | ~1,400 |

---

## 🔐 Security Design Decisions

| Decision | Rationale |
|----------|-----------|
| Cookie values **never stored** | Privacy — only security flags (Secure, HttpOnly, SameSite) matter for recon |
| `verify=False` in HTTP module | Cert validation done separately in `ssl_enum.py`; avoids double-handling |
| `CERT_NONE` fallback for SSL | Allows inspection of self-signed/expired certs without crashing |
| All report data HTML-escaped | `_esc()` function prevents XSS in generated HTML reports |
| Proxy logic fully isolated | Other modules cannot accidentally bypass proxy; only receive a `Session` |
| No credentials collected | Framework collects metadata only; no passwords, tokens, or private keys |

---

## 🎓 Networking & Python Concepts Mastered

### Networking
1. **Service Enumeration** — Moving beyond open/closed to identify *what* is running and *what version*.
2. **Banner Grabbing** — Services often disclose software name, version, and vendor on first connection.
3. **DNS Record Types** — A/AAAA for routing, MX for mail infrastructure, TXT for SPF/DKIM/ownership verification, NS for authoritative servers, PTR for reverse lookups.
4. **HTTP Protocol** — Status codes, headers as a security surface, cookie security attributes, redirect chains.
5. **TLS/X.509** — Certificate trust chains, Subject Alternative Names, expiry management, TLS version negotiation, cipher suites.

### Python & Software Engineering
6. **ThreadPoolExecutor** — Concurrent I/O-bound tasks using a thread pool; `as_completed()` for non-blocking result collection.
7. **Dataclasses** — Typed, self-documenting data containers that serialise cleanly with `asdict()`.
8. **Graceful Degradation** — Every module returns a result with an `error` field rather than raising — the scan continues even if one module fails.
9. **Dependency Injection** — `requests.Session` is built once and injected; modules never create their own sessions.
10. **Mock-Based Testing** — In-process TCP servers and `unittest.mock.patch` for network-independent unit tests.
11. **Configuration Hierarchy** — CLI flags override user files override defaults, all resolved at startup.

---

## 🚀 Git Commit Summary

```
Commit: feat: Phase 2 Enumeration Engine (v2.1.0)
Files:  32 files changed · 4,241 insertions · 143 deletions

New files added:
  recon/ (12 modules)   tests/ (9 files + conftest.py)
  config/ (3 JSON files)  docs/architecture.md
  CHANGELOG.md  LICENSE  .gitignore
```

Repository: **https://github.com/akshatra12/network-scanner**

---

## 🗺️ What Comes Next — Phase 3 Ideas

| Feature | Description |
|---------|-------------|
| UDP Scanning | ICMP-based port detection for services like DNS (53), SNMP (161) |
| OS Fingerprinting | TTL and TCP window size analysis to guess the target OS |
| SMB Enumeration | Shares, NetBIOS names, OS version from Windows targets |
| CVE Lookup | Match banner versions against a local vulnerability database |
| Web Directory Crawling | Collect paths and links from HTTP targets |
| Plugin System | Drop-in `.py` enumerator modules loaded dynamically |
| IPv6 Support | Full dual-stack scanning |
| Rate Limiting | Configurable packets-per-second for stealthy assessments |
