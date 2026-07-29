# ReconX CLI Reference

## Command Overview

```
reconx <command> [options]
```

| Command | Description |
|---------|-------------|
| `reconx scan <target>` | Scan a host, IP, or CIDR range |
| `reconx history` | List previous scan results |
| `reconx show <scan-id>` | Show details of a stored scan |
| `reconx compare <id-a> <id-b>` | Compare two stored scans |
| `reconx --version` | Print version |
| `reconx --help` | Print help |

---

## Global Flags

| Flag | Description |
|------|-------------|
| `--config PATH` | Custom JSON config file |
| `-v, --verbose` | Enable DEBUG logging |
| `--no-color` | Disable coloured output |
| `-V, --version` | Print version and exit |

---

## `reconx scan`

```
reconx scan <target> [options]
```

### Arguments

| Argument | Description |
|----------|-------------|
| `target` | Hostname, IPv4, or CIDR (e.g. `192.168.1.0/24`) |

### Target Options

| Flag | Description |
|------|-------------|
| `-p, --ports PORTS` | Ports to scan: `80`, `20-25`, `22,80,443` |
| `--profile PROFILE` | `quick` / `normal` / `full` / `custom` |
| `--skip-discovery` | Skip host reachability probe |

### Enumeration Options

| Flag | Description |
|------|-------------|
| `--banner` | Enable banner grabbing |
| `--dns` | Enable DNS enumeration |
| `--http` | Enable HTTP/HTTPS enumeration |
| `--ssl` | Enable TLS certificate inspection |
| `--all` | Enable all enumeration modules |

### Performance Options

| Flag | Description |
|------|-------------|
| `-w, --workers N` | Concurrent worker threads |
| `-T, --timeout SECONDS` | Per-port TCP timeout |

### Output Options

| Flag | Description |
|------|-------------|
| `--json` | Save JSON report |
| `--csv` | Save CSV report |
| `--html` | Save HTML report |
| `--output-dir DIR` | Report output directory |
| `--proxy URL` | Proxy for HTTP enumeration |

### Examples

```bash
# Basic scan of top ports
reconx scan example.com

# Full enumeration scan of a CIDR
reconx scan 192.168.1.0/24 --profile quick

# Custom port range with all enumeration
reconx scan example.com -p 22,80,443,8080 --all --json --html

# Use a scan profile with proxy
reconx scan example.com --profile normal --proxy socks5://127.0.0.1:9050

# Fast scan, no discovery, verbose
reconx scan 10.0.0.1 -p 1-1000 --skip-discovery -v
```

---

## `reconx history`

```
reconx history [--target HOST] [--limit N]
```

| Flag | Description |
|------|-------------|
| `--target HOST` | Filter by target hostname or IP |
| `--limit N` | Maximum results to show (default: 20) |

### Examples

```bash
# Show last 20 scans
reconx history

# Show last 5 scans for a specific host
reconx history --target example.com --limit 5
```

---

## `reconx show`

```
reconx show <scan-id>
```

Shows full details of a stored scan, including open ports, service names,
HTTP status codes, and TLS certificate info.

```bash
reconx show 3f7a2b1c-1234-5678-abcd-ef1234567890
```

---

## `reconx compare`

```
reconx compare <scan-a-id> <scan-b-id>
```

Compares two stored scans and shows:
- **NEW** ports: open in scan-b but not scan-a
- **REMOVED** ports: open in scan-a but not scan-b
- **UNCHANGED** ports: open in both

```bash
# Compare baseline to current scan
reconx compare 3f7a2b1c-... e9d8c7b6-...
```

---

## Configuration Precedence

Settings are applied in order (highest to lowest priority):

1. **CLI arguments** (e.g. `--timeout 3`)
2. **User config file** (`--config path/to/config.json`)
3. **Scan profile** (`--profile quick`)
4. **Default config** (`config/default_config.json`)
5. **AppConfig defaults** (hardcoded defaults in `config.py`)

---

## Profiles

| Profile | Ports | Timeout | Workers | Enumerate |
|---------|-------|---------|---------|-----------|
| `quick` | Top 15 ports | 1.0s | 100 | No |
| `normal` | 1–1000 | 2.0s | 50 | Yes |
| `full` | 1–65535 | 5.0s | 25 | Yes |
| `custom` | User-defined | 2.0s | 50 | Yes |

Profiles are defined in `config/scan_profiles.json`.

---

## Target Formats

| Format | Example |
|--------|---------|
| Hostname | `example.com` |
| IPv4 | `192.168.1.1` |
| CIDR | `192.168.1.0/24` |

> **CIDR Safety Limit**: By default, CIDR expansion is capped at 256 hosts (`/24`).
> Configure `max_cidr_hosts` in your config file to change this limit.
