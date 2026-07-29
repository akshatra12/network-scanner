#!/usr/bin/env python3
"""
examples/basic_scan.py — ReconX Phase 3 Basic Usage Example

Demonstrates the minimal API to scan a single host and print results.
Run only on systems you own or have explicit permission to test.

Usage:
    python examples/basic_scan.py
"""

from recon.core.targets import parse_targets
from recon.core.scanner import ScanConfig, scan_host

TARGET = "127.0.0.1"
PORTS = [22, 80, 443, 8080, 3389]

targets = parse_targets([TARGET])
target = targets[0]

print(f"[*] Scanning {target.host} on ports {PORTS}")

config = ScanConfig(ports=PORTS, timeout=1.5, workers=10, profile="custom")
result = scan_host(target, config)

print(f"[+] Scan complete in {result.duration:.2f}s")
print(f"[+] Open ports: {result.open_port_numbers()}")
for pr in result.open_ports:
    print(f"    {pr.port}/tcp  {pr.service.name}  ({pr.response_time*1000:.0f}ms)")
