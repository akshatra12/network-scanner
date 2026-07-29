"""
recon/cli/commands.py — ReconX Phase 3 CLI Command Handlers

Each function here handles one CLI subcommand:

  cmd_scan()    — reconx scan <target> [options]
  cmd_history() — reconx history [--target X] [--limit N]
  cmd_show()    — reconx show <scan-id>
  cmd_compare() — reconx compare <scan-a> <scan-b>

Design rules
------------
- No networking logic inside command handlers.
- Each command loads config, calls application services, formats output.
- Return codes: 0 = success, 1 = error, 2 = partial/warning.
- All output goes through the reporter or print() — not logger.
"""

from __future__ import annotations

import os
import sys
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import colorama
from colorama import Fore, Style

from recon.config import AppConfig, apply_profile, validate_config
from recon.core.models import ScanResult, ScanSummary, TargetType
from recon.core.orchestrator import OrchestratorConfig, run_multi_host_scan
from recon.core.os_detect import detect_os
from recon.core.scanner import ScanConfig
from recon.core.targets import parse_targets
from recon.exceptions import (
    ConfigError,
    OrchestrationError,
    StorageError,
    TargetValidationError,
)
from recon.logger import get_logger, setup_logger
from recon.proxy import build_session, parse_proxy_url
from recon.reports import ReportData, console_report, csv_report, html_report, json_report
from recon.storage.database import init_db
from recon.storage.history import compare_scans, format_comparison_console
from recon.storage.repository import ScanRepository
from recon.utils import elapsed_str, parse_port_arg

# Top-N most common ports (nmap-style ordering by frequency)
_TOP_PORTS = [
    80, 23, 443, 21, 22, 25, 3389, 110, 445, 139, 143, 53, 135,
    3306, 8080, 1723, 111, 995, 993, 5900, 1025, 587, 8888, 199,
    1720, 465, 548, 113, 81, 6001, 10000, 514, 5060, 179, 1026,
    2000, 8443, 8000, 32768, 554, 26, 1433, 49152, 2001, 515, 8008,
    49154, 1027, 5666, 646, 5000, 5631, 631, 49153, 8081, 2049,
    88, 79, 5800, 106, 2121, 1110, 49155, 6000, 513, 990, 5357,
    427, 49156, 543, 544, 5101, 144, 7, 389, 8009, 3128, 444, 9999,
    5009, 7070, 5190, 3000, 5432, 1900, 3986, 13, 1029, 9, 5051,
    6646, 49157, 1028, 873, 1755, 2717, 4899, 9100, 119, 37,
]

colorama.init(autoreset=True)


def _get_repo(config: AppConfig) -> ScanRepository:
    """Return an initialised ScanRepository for the configured database path."""
    db_path = config.effective_db_path()
    conn = init_db(db_path)
    return ScanRepository(conn)


def _confidence_bar(confidence: int, width: int = 20) -> str:
    """Render an ASCII confidence bar, e.g. [##########----------] 50%"""
    filled = int(width * confidence / 100)
    bar = "#" * filled + "-" * (width - filled)
    return f"[{bar}]"



def _scan_result_to_report_data(result: ScanResult, total_ports: int) -> ReportData:
    """Adapt a Phase 3 ScanResult to a Phase 2 ReportData for rendering."""
    report = ReportData(
        target=result.hostname or result.resolved_ip,
        ip=result.resolved_ip,
        start_time=result.started_at,
        duration=result.duration,
        total_ports_scanned=total_ports,
        open_ports=[p.port for p in result.open_ports],
        errors=result.errors,
    )

    for pr in result.open_ports:
        report.services[pr.port] = pr.service.name
        if pr.banner:
            report.banners[pr.port] = {"decoded": pr.banner, "raw": b""}
        if pr.http:
            report.http_data[pr.port] = {
                "url": pr.http.url,
                "status_code": pr.http.status_code,
                "server": pr.http.server,
                "title": pr.http.title,
                "headers": pr.http.headers,
                "technologies": pr.http.technologies,
                "redirect_chain": pr.http.redirect_chain,
                "error": pr.http.error,
            }
        if pr.tls:
            report.ssl_data[pr.port] = {
                "common_name": pr.tls.common_name,
                "issuer": pr.tls.issuer,
                "subject": pr.tls.subject,
                "sans": pr.tls.sans,
                "not_before": pr.tls.not_before,
                "not_after": pr.tls.not_after,
                "days_remaining": pr.tls.days_remaining,
                "expired": pr.tls.expired,
                "expiry_warning": pr.tls.expiry_warning,
                "tls_version": pr.tls.tls_version,
                "cipher": pr.tls.cipher,
                "error": pr.tls.error,
            }

    if result.dns:
        dns = result.dns
        report.dns_data = {
            "hostname": dns.hostname,
            "a": dns.a,
            "aaaa": dns.aaaa,
            "mx": dns.mx,
            "ns": dns.ns,
            "txt": dns.txt,
            "cname": dns.cname,
            "ptr": dns.ptr,
            "error": dns.error,
        }

    return report


# ──────────────────────────────────────────────────────────────────────────────
# reconx scan
# ──────────────────────────────────────────────────────────────────────────────

def cmd_scan(args: Any, config: AppConfig) -> int:
    """Handle: reconx scan <target> [options]

    Args:
        args:   Parsed argparse Namespace.
        config: Pre-loaded AppConfig.

    Returns:
        Exit code (0 = success, 1 = error, 2 = partial).
    """
    logger = get_logger("reconx.scan")

    # ── Apply profile ─────────────────────────────────────────────────────────
    if args.profile:
        try:
            config = apply_profile(config, args.profile)
            logger.info("Applied profile: %s", args.profile)
        except ConfigError as exc:
            print(f"{Fore.RED}[!] Profile error: {exc}{Style.RESET_ALL}")
            return 1

    # ── CLI overrides (highest precedence) ────────────────────────────────────
    if args.timeout is not None:
        config.timeout = args.timeout
    if getattr(args, "workers", None) is not None:
        config.workers = args.workers

    # ── Validate config ───────────────────────────────────────────────────────
    try:
        validate_config(config)
    except Exception as exc:
        print(f"{Fore.RED}[!] Invalid configuration: {exc}{Style.RESET_ALL}")
        return 1

    # ── Parse ports (--top-ports N overrides everything) ──────────────────────
    ports: List[int] = []
    top_ports_n = getattr(args, "top_ports", None)
    if top_ports_n is not None and top_ports_n > 0:
        ports = sorted(_TOP_PORTS[:top_ports_n])
        logger.info("Using top %d ports", top_ports_n)
    elif args.profile and not getattr(args, "ports", None):
        from recon.config import get_profile
        try:
            profile_data = get_profile(args.profile)
            ports_raw = profile_data.get("ports", [])
            if isinstance(ports_raw, str):
                ports = parse_port_arg(ports_raw)
            else:
                ports = sorted(int(p) for p in ports_raw)
        except Exception as exc:
            print(f"{Fore.RED}[!] Profile port load error: {exc}{Style.RESET_ALL}")
            return 1
    elif getattr(args, "ports", None):
        ports = parse_port_arg(args.ports)
    else:
        ports = parse_port_arg("21,22,23,25,53,80,110,143,443,445,3389,8080")
        logger.info("No ports specified — using default top ports")

    if not ports:
        print(f"{Fore.RED}[!] No valid ports to scan.{Style.RESET_ALL}")
        return 1

    # ── Parse targets ─────────────────────────────────────────────────────────
    raw_targets = [args.target] if hasattr(args, "target") else []
    if not raw_targets:
        print(f"{Fore.RED}[!] No target specified.{Style.RESET_ALL}")
        return 1

    try:
        targets = parse_targets(raw_targets, max_cidr_hosts=config.max_cidr_hosts)
        logger.info("Parsed %d target(s)", len(targets))
    except (TargetValidationError, ValueError) as exc:
        print(f"{Fore.RED}[!] Target error: {exc}{Style.RESET_ALL}")
        return 1

    # ── Proxy setup ───────────────────────────────────────────────────────────
    proxy_config = None
    if getattr(args, "proxy", None):
        try:
            proxy_config = parse_proxy_url(args.proxy)
            logger.info("Using proxy: %s", proxy_config.url)
        except Exception as exc:
            print(f"{Fore.RED}[!] Proxy error: {exc}{Style.RESET_ALL}")
            return 1

    # ── Enumeration flags ─────────────────────────────────────────────────────
    do_all = getattr(args, "all", False)
    do_banner = getattr(args, "banner", False) or do_all
    do_http = getattr(args, "http", False) or do_all
    do_dns = getattr(args, "dns", False) or do_all
    do_tls = getattr(args, "ssl", False) or do_all
    do_os = getattr(args, "os_detect", False) or do_all
    do_discovery = not getattr(args, "skip_discovery", False)

    # ── Build orchestrator config ─────────────────────────────────────────────
    scan_cfg = ScanConfig(
        ports=ports,
        timeout=config.timeout,
        workers=config.workers,
        profile=config.profile,
        banner_timeout=config.banner_timeout,
    )
    orch_cfg = OrchestratorConfig(
        scan_config=scan_cfg,
        app_config=config,
        do_discovery=do_discovery,
        do_banner=do_banner,
        do_http=do_http,
        do_dns=do_dns,
        do_tls=do_tls,
        host_workers=config.max_hosts,
        proxy_config=proxy_config,
    )

    # ── Run scan ──────────────────────────────────────────────────────────────
    print(f"\n{Fore.CYAN}[*] ReconX scanning {len(targets)} target(s)...{Style.RESET_ALL}\n")

    def progress(host: str, msg: str) -> None:
        print(f"  {Fore.BLUE}[{host}]{Style.RESET_ALL} {msg}")

    try:
        summary = run_multi_host_scan(targets, orch_cfg, progress_callback=progress)
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}[!] Scan interrupted by user.{Style.RESET_ALL}")
        return 2
    except OrchestrationError as exc:
        print(f"{Fore.RED}[!] Orchestration error: {exc}{Style.RESET_ALL}")
        return 1

    # ── Persist results ───────────────────────────────────────────────────────
    scan_ids: List[str] = []
    try:
        repo = _get_repo(config)
        for result in summary.results:
            sid = repo.save_scan(result)
            scan_ids.append(sid)
            logger.info("Saved scan %s", sid)
    except StorageError as exc:
        print(f"{Fore.YELLOW}[!] Could not save scan to database: {exc}{Style.RESET_ALL}")

    # ── OS Detection (after scan so we have banners + open ports) ────────────
    if do_os:
        print(f"  {Fore.CYAN}{'─' * 50}")
        print(f"  {Fore.CYAN}OS Detection Results:{Style.RESET_ALL}")
        for result in summary.results:
            banners_map: Dict[int, str] = {
                p.port: p.banner
                for p in result.open_ports
                if p.banner
            }
            os_info = detect_os(
                host=result.resolved_ip or result.hostname,
                open_ports=result.open_port_numbers(),
                banners=banners_map,
                hostname=result.hostname,
                ping_ttl=True,
                timeout=config.timeout,
            )
            result.os_info = os_info

            # ── Display OS result ─────────────────────────────────────────
            host_label = result.hostname or result.resolved_ip
            if os_info.os_name == "Unknown":
                os_color = Fore.YELLOW
            elif os_info.confidence >= 80:
                os_color = Fore.GREEN
            else:
                os_color = Fore.CYAN

            print(f"\n  Target : {Fore.WHITE}{host_label}{Style.RESET_ALL}")
            print(f"  OS     : {os_color}{os_info.os_version}{Style.RESET_ALL}")
            print(f"  Family : {os_color}{os_info.os_name}{Style.RESET_ALL}")
            conf_bar = _confidence_bar(os_info.confidence)
            print(f"  Confidence: {os_color}{os_info.confidence}%{Style.RESET_ALL}  {conf_bar}")
            if os_info.ttl is not None:
                print(f"  TTL    : {os_info.ttl}")
            if os_info.evidence:
                print(f"  Evidence:")
                for ev in os_info.evidence:
                    print(f"    • {ev}")
            if os_info.methods_used:
                print(f"  Methods: {', '.join(os_info.methods_used)}")
        print()

    # ── Report ────────────────────────────────────────────────────────────────
    output_dir = config.output_dir
    os.makedirs(output_dir, exist_ok=True)

    for result in summary.results:
        report_data = _scan_result_to_report_data(result, len(ports))
        console_report(report_data)

        target_clean = result.hostname.replace(".", "_")
        ts = int(time.time())
        base = os.path.join(output_dir, f"reconx_{target_clean}_{ts}")

        if getattr(args, "json", False):
            try:
                json_report(report_data, f"{base}.json")
                print(f"  {Fore.GREEN}JSON report → {base}.json{Style.RESET_ALL}")
            except Exception as exc:
                print(f"{Fore.YELLOW}[!] JSON report failed: {exc}{Style.RESET_ALL}")

        if getattr(args, "csv", False):
            try:
                csv_report(report_data, f"{base}.csv")
                print(f"  {Fore.GREEN}CSV report  → {base}.csv{Style.RESET_ALL}")
            except Exception as exc:
                print(f"{Fore.YELLOW}[!] CSV report failed: {exc}{Style.RESET_ALL}")

        if getattr(args, "html", False):
            try:
                html_report(report_data, f"{base}.html")
                print(f"  {Fore.GREEN}HTML report → {base}.html{Style.RESET_ALL}")
            except Exception as exc:
                print(f"{Fore.YELLOW}[!] HTML report failed: {exc}{Style.RESET_ALL}")

    # ── Metrics summary ───────────────────────────────────────────────────────
    m = summary.metrics
    print(f"\n{Fore.CYAN}{'─' * 55}")
    print(f"  Scan complete in {elapsed_str(m.total_duration)}")
    print(f"  Hosts: {m.hosts_processed} processed, {m.hosts_alive} alive")
    print(f"  Ports: {m.ports_attempted} probed, "
          f"{summary.total_open_ports()} open")
    if scan_ids:
        print(f"  Scan IDs saved: {', '.join(s[:8] for s in scan_ids)}...")
    print(f"{'─' * 55}{Style.RESET_ALL}\n")

    return 0 if not summary.errors else 2


# ──────────────────────────────────────────────────────────────────────────────
# reconx history
# ──────────────────────────────────────────────────────────────────────────────

def cmd_history(args: Any, config: AppConfig) -> int:
    """Handle: reconx history [--target X] [--limit N]"""
    try:
        repo = _get_repo(config)
        target = getattr(args, "target", None)
        limit = getattr(args, "limit", 20)
        scans = repo.list_scans(target=target, limit=limit)
    except StorageError as exc:
        print(f"{Fore.RED}[!] Database error: {exc}{Style.RESET_ALL}")
        return 1

    if not scans:
        print("No scans found in history.")
        return 0

    print(f"\n{'─' * 80}")
    print(f"{'SCAN ID':36} {'TARGET':20} {'PROFILE':8} {'STATUS':8} {'OPEN':5} {'STARTED AT'}")
    print(f"{'─' * 80}")
    for s in scans:
        print(
            f"{s['scan_id']:36} "
            f"{(s['target'] or '')[:20]:20} "
            f"{(s['profile'] or ''):8} "
            f"{(s['status'] or ''):8} "
            f"{s.get('open_port_count', 0):5} "
            f"{(s['started_at'] or '')[:19]}"
        )
    print(f"{'─' * 80}\n")
    return 0


# ──────────────────────────────────────────────────────────────────────────────
# reconx show
# ──────────────────────────────────────────────────────────────────────────────

def cmd_show(args: Any, config: AppConfig) -> int:
    """Handle: reconx show <scan-id>"""
    scan_id = args.scan_id
    try:
        repo = _get_repo(config)
        scan = repo.get_scan(scan_id)
        if not scan:
            print(f"{Fore.RED}[!] Scan '{scan_id}' not found.{Style.RESET_ALL}")
            return 1
        ports = repo.get_scan_ports(scan_id)
        dns = repo.get_scan_dns(scan_id)
    except StorageError as exc:
        print(f"{Fore.RED}[!] Database error: {exc}{Style.RESET_ALL}")
        return 1

    print(f"\n{'═' * 60}")
    print(f"  Scan: {scan['scan_id']}")
    print(f"  Target:   {scan['target']} ({scan['resolved_ip']})")
    print(f"  Profile:  {scan['profile']}")
    print(f"  Status:   {scan['status']}")
    print(f"  Started:  {(scan['started_at'] or '')[:19]}")
    print(f"  Finished: {(scan['finished_at'] or '')[:19]}")
    print(f"  Duration: {elapsed_str(scan['duration'] or 0)}")
    print(f"  Ports:    {scan['ports_scanned']} scanned, "
          f"{scan['open_port_count']} open")

    if ports:
        print(f"\n  {'PORT':6} {'PROTOCOL':8} {'SERVICE':12} {'HTTP':5} {'TLS':4}")
        print(f"  {'─' * 40}")
        for p in ports:
            http_status = str(p.get("http_status") or "")
            tls_cn = (p.get("tls_cn") or "")[:12]
            print(f"  {p['port']:<6} {p['protocol']:<8} "
                  f"{(p.get('service_name') or 'Unknown'):<12} "
                  f"{http_status:<5} {tls_cn}")

    if dns:
        print(f"\n  DNS: {dns.get('hostname', '')}")
        if dns.get("a_records"):
            print(f"    A: {', '.join(dns['a_records'])}")

    print(f"{'═' * 60}\n")
    return 0


# ──────────────────────────────────────────────────────────────────────────────
# reconx compare
# ──────────────────────────────────────────────────────────────────────────────

def cmd_compare(args: Any, config: AppConfig) -> int:
    """Handle: reconx compare <scan-a> <scan-b>"""
    try:
        repo = _get_repo(config)
        comparison = compare_scans(args.scan_a, args.scan_b, repo)
    except StorageError as exc:
        print(f"{Fore.RED}[!] Comparison error: {exc}{Style.RESET_ALL}")
        return 1

    print(format_comparison_console(comparison))
    return 0
