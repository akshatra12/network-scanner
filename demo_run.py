"""
demo_run.py - Phase 1 Demo (non-interactive)

Runs three scan demonstrations without requiring user input:
  1. DNS resolution test
  2. Single-port scan of scanme.nmap.org:80 (HTTP)
  3. Top-20 common ports scan on scanme.nmap.org
"""

import time
from scanner.dns import resolve_hostname
from scanner.scanner import scan_port, scan_ports
from scanner.utils import print_banner, print_open_port, print_summary

TARGET = "scanme.nmap.org"
TIMEOUT = 1.0

COMMON_PORTS = [
    21, 22, 23, 25, 53, 80, 110, 143, 443, 445,
    3306, 3389, 5432, 5900, 6379, 8080, 8443, 8888, 9200, 27017,
]

print()
print("=" * 55)
print("   NETWORK SCANNER - Phase 1 Demo")
print("=" * 55)

# ── Demo 1: DNS Resolution ────────────────────────────────────
print("\n[Demo 1] DNS Resolution")
print(f"  Resolving '{TARGET}'...")
ip = resolve_hostname(TARGET)
print(f"  [OK] Resolved to: {ip}")

# ── Demo 2: Single Port Scan ──────────────────────────────────
print("\n[Demo 2] Single Port Scan - Port 80 (HTTP)")
print_banner(TARGET, ip, "80", TIMEOUT)

t0 = time.time()
is_open = scan_port(ip, 80, timeout=TIMEOUT)
elapsed = time.time() - t0

open_ports = [80] if is_open else []
if is_open:
    print_open_port(80, elapsed)
print_summary(open_ports, elapsed)

# ── Demo 3: Top-20 Common Ports ───────────────────────────────
print("\n[Demo 3] Top-20 Common Ports Scan")
print_banner(TARGET, ip, "Top 20 common ports", TIMEOUT)

t0 = time.time()
open_ports = scan_ports(ip, COMMON_PORTS, timeout=TIMEOUT)
total_elapsed = time.time() - t0

print_summary(open_ports, total_elapsed)
