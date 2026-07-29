#!/usr/bin/env python3
"""
examples/multi_host_scan.py — ReconX Phase 3 Multi-Host Example

Demonstrates the multi-host orchestrator, storage, and scan comparison.
Run only on systems you own or have explicit permission to test.

Usage:
    python examples/multi_host_scan.py
"""

from recon.core.targets import parse_targets
from recon.core.orchestrator import OrchestratorConfig, run_multi_host_scan
from recon.core.scanner import ScanConfig
from recon.config import AppConfig
from recon.storage.database import init_db
from recon.storage.repository import ScanRepository
from recon.storage.history import compare_scans, format_comparison_console

# ── Configuration ─────────────────────────────────────────────────────────────
TARGETS = ["127.0.0.1"]
PORTS = [22, 80, 443, 8080]
DB_PATH = "data/reconx.db"

# ── Orchestrator ──────────────────────────────────────────────────────────────
targets = parse_targets(TARGETS)
config = OrchestratorConfig(
    scan_config=ScanConfig(ports=PORTS, timeout=2.0, workers=25, profile="custom"),
    app_config=AppConfig(),
    do_discovery=False,
    do_banner=False,
    do_http=False,
    do_dns=False,
    do_tls=False,
    host_workers=3,
)

print(f"[*] Scanning {len(targets)} target(s): {', '.join(t.host for t in targets)}")
summary = run_multi_host_scan(targets, config)

# ── Store results ─────────────────────────────────────────────────────────────
conn = init_db(DB_PATH)
repo = ScanRepository(conn)

scan_ids = [repo.save_scan(r) for r in summary.results]
print(f"[+] Saved {len(scan_ids)} scan(s) to {DB_PATH}")

for result in summary.results:
    print(f"    {result.hostname}: {len(result.open_ports)} open ports — {result.status.value}")

# ── Metrics ───────────────────────────────────────────────────────────────────
m = summary.metrics
print(f"\n[*] Metrics:")
print(f"    Duration : {m.total_duration:.2f}s")
print(f"    Hosts    : {m.hosts_processed} processed")
print(f"    Ports    : {m.ports_attempted} probed, {summary.total_open_ports()} open")
