# ReconX – Architecture & Design Guide

## System Architecture

```
┌──────────────────────────────────────────────────────────────────────────────────┐
│                              main.py  (CLI Entrypoint)                           │
│  argparse → AppConfig → ProxySession → Run Scan → Enumerate → Generate Reports  │
└──────────────────────────┬───────────────────────────────────────────────────────┘
                           │
            ┌──────────────▼──────────────┐
            │      recon/config.py        │  Loads JSON config + profiles
            │      AppConfig dataclass    │  Validates + merges settings
            └──────────────┬──────────────┘
                           │
            ┌──────────────▼──────────────┐
            │      recon/proxy.py         │  Parses proxy URL
            │      build_session()        │  Returns requests.Session
            └──────────────┬──────────────┘
                           │
         ┌─────────────────┼─────────────────────────────────┐
         │                 │                                 │
         ▼                 ▼                                 ▼
┌────────────────┐ ┌───────────────────┐         ┌──────────────────────┐
│ recon/         │ │ recon/scanner.py  │         │ recon/dns_enum.py    │
│ scanner.py     │ │ ThreadPoolExecutor│         │ dnspython queries    │
│ run_scan()     │ │ Concurrent TCP    │         │ A/AAAA/MX/NS/TXT    │
└────────┬───────┘ └────────┬──────────┘         │ CNAME/PTR records   │
         │                  │                    └──────────┬───────────┘
         │             Open Ports                           │
         │                  │                              ▼
         │         ┌────────┴─────────────────┐  DnsResult dataclass
         │         │  Service Enumeration Loop │
         │         └────────┬─────────────────┘
         │                  │
    ┌────┴──┐  ┌────────────┴──────────┐  ┌──────────────────┐
    │       │  │                       │  │                  │
    ▼       ▼  ▼                       ▼  ▼                  ▼
┌──────────────────┐  ┌─────────────────────┐  ┌────────────────────┐
│ recon/banner.py  │  │ recon/http_enum.py  │  │ recon/ssl_enum.py  │
│ grab_banner()    │  │ enumerate_http()    │  │ enumerate_ssl()    │
│ BannerResult     │  │ HttpResult          │  │ SslResult          │
└────────┬─────────┘  └──────────┬──────────┘  └─────────┬──────────┘
         │                       │                        │
         └───────────────────────┴────────────────────────┘
                                 │
                        ┌────────▼────────┐
                        │ recon/reports.py│
                        │   ReportData    │
                        └───────┬─────────┘
                                │
              ┌─────────────────┼──────────────────┐
              ▼                 ▼                  ▼
        console_report()  json_report()     csv_report()
                                           html_report()
```

---

## Data Flow

### 1. Input Validation

```
main.py receives: "scanme.nmap.org -p 80,443 --all --json"
                         │
                 is_hostname() == True
                         │
               socket.gethostbyname()
                         │
               target_ip = "45.33.32.156"
```

### 2. Port Scanning (Phase 1 Core)

```
run_scan(host="45.33.32.156", ports=[80, 443], threads=50)
       │
       ▼
ThreadPoolExecutor(max_workers=50)
       │
       ├── Future: scan_port("45.33.32.156", 80, 2.0)  → True
       └── Future: scan_port("45.33.32.156", 443, 2.0) → True
       │
       ▼
sorted([80, 443])  → open_ports
```

### 3. Service Enumeration (Phase 2)

For each open port:

```
port = 80
  │
  ├── grab_banner(host, 80, timeout=3.0)
  │       socket.connect_ex() → recv(1024)
  │       → BannerResult(decoded="Apache/2.4.41", service_hint="HTTP")
  │
  ├── get_service_name(80, banner_hint="HTTP")
  │       → "HTTP"
  │
  ├── is_http_port(80) == True → enumerate_http(...)
  │       session.get("http://host:80", ...)
  │       → HttpResult(status_code=200, server="Apache", title="Test")
  │
  └── is_https_port(80) == False → skip SSL
```

### 4. Report Generation

```
ReportData(
    target = "scanme.nmap.org",
    ip = "45.33.32.156",
    open_ports = [80, 443],
    services = {80: "HTTP", 443: "HTTPS"},
    banners = {80: {...}},
    http_data = {80: {...}},
    ssl_data = {443: {...}},
    dns_data = {...}
)
         │
    console_report() → coloured terminal output
    json_report()    → reports/reconx_scanme_...json
    csv_report()     → reports/reconx_scanme_...csv
    html_report()    → reports/reconx_scanme_...html
```

---

## Design Principles

### 1. Single Responsibility Principle (SRP)

Each module does exactly one thing:

| Module | Responsibility |
|--------|---------------|
| `scanner.py` | Concurrent TCP connection testing |
| `services.py` | Port-to-service name mapping |
| `banner.py` | Raw TCP banner extraction |
| `http_enum.py` | HTTP metadata extraction |
| `dns_enum.py` | DNS record querying |
| `ssl_enum.py` | TLS certificate inspection |
| `proxy.py` | Proxy session configuration |
| `config.py` | Configuration loading and merging |
| `logger.py` | Log handler setup |
| `reports.py` | Report rendering in all formats |
| `exceptions.py` | Typed error hierarchy |
| `utils.py` | Shared helpers (IP validation, port parsing) |

### 2. Dataclass-Based Interfaces

All module outputs are typed Python `@dataclass` objects:

```python
@dataclass
class HttpResult:
    url: str
    status_code: Optional[int]
    server: Optional[str]
    title: Optional[str]
    headers: Dict[str, str]
    cookies: List[CookieInfo]
    technologies: List[str]
    redirect_chain: List[str]
    error: Optional[str]
```

This ensures:
- **Type safety** — IDE autocomplete and static analysis work
- **Serialisability** — `asdict()` converts directly to JSON-compatible dicts
- **Testability** — Easy to construct test doubles without mocking entire APIs
- **Self-documentation** — The dataclass itself is the API contract

### 3. Passive vs Active Enumeration

ReconX clearly separates:

| Category | Modules | Description |
|----------|---------|-------------|
| **Active** | `scanner.py`, `banner.py`, `ssl_enum.py` | Establishes TCP connections to target |
| **Semi-active** | `http_enum.py` | Sends HTTP GET requests to target |
| **Passive** | `dns_enum.py` | Queries public DNS resolvers, not target directly |

This distinction matters for:
- **Stealth assessments** — DNS-only analysis leaves no server logs
- **Scope creep prevention** — Know exactly what network activity you're generating

### 4. Graceful Degradation

Every module follows the pattern:

```python
result = XResult()  # initialise with safe defaults
try:
    # attempt operation
    ...
except SpecificError as e:
    result.error = str(e)
    logger.debug("error detail")
except Exception as e:
    result.error = f"Unexpected: {e}"
return result  # always returns a result, never raises to caller
```

The `error` field tells the report engine what happened without crashing the entire scan.

---

## Exception Hierarchy

```
ReconXError (base)
├── ScanError        — TCP scanner critical failure
├── BannerError      — Banner grab connection failure
├── HttpEnumError    — HTTP request failure
├── DnsEnumError     — DNS query critical failure
├── SslEnumError     — SSL handshake failure
├── ConfigError      — Config file missing/malformed
└── ProxyError       — Proxy URL invalid or connection failed
```

---

## Logging Architecture

```
setup_logger("reconx", log_dir="logs", level=INFO)
       │
       ├── StreamHandler(stdout)   → level: INFO
       │       format: "INFO: message"
       │
       └── RotatingFileHandler     → level: DEBUG
               file: logs/reconx.log
               max: 5 MB × 3 backups
               format: "2026-01-01 12:00:00 | DEBUG | module | message"
```

### What Gets Logged

| Event | Level |
|-------|-------|
| Scan start/completion | INFO |
| Resolved hostname → IP | INFO |
| Profile loaded | INFO |
| Report saved | INFO |
| Open port found | DEBUG |
| DNS timeout | DEBUG |
| Banner connection refused | DEBUG |
| SSL verification failed | DEBUG |
| All errors with tracebacks | DEBUG |

---

## Configuration Precedence

```
CLI flags (highest priority)
       ↓
User config file (--config path.json)
       ↓
Default config (config/default_config.json)
       ↓
AppConfig dataclass defaults (lowest priority)
```

---

## Threading Model

```
main thread
    │
    └── ThreadPoolExecutor(max_workers=N)
              │
              ├── Worker 1: scan_port(host, port_1, timeout)
              ├── Worker 2: scan_port(host, port_2, timeout)
              ├── ...
              └── Worker N: scan_port(host, port_N, timeout)
              │
          as_completed() — results collected as they finish
              │
          progress_callback(port, is_open) — called per result
```

> **Why threads, not asyncio?**
> `socket.connect_ex()` is a blocking OS call. While asyncio could work with async socket libraries, threading integrates cleanly with the Phase 1 `scan_port()` function without requiring a rewrite.
