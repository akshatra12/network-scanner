"""
recon/core/orchestrator.py — ReconX Phase 3 Enumeration Orchestrator

Provides two main capabilities:

1. EnumerationRouter
   Routes each open PortResult to the appropriate enumeration module:
     - HTTP ports   → http_enum.enumerate_http()
     - HTTPS ports  → http_enum.enumerate_http() + ssl_enum.enumerate_ssl()
     - SSH/FTP/SMTP → banner.grab_banner()
     - Unknown      → generic safe banner attempt

2. run_multi_host_scan()
   Orchestrates a full scan pipeline across multiple targets:
     Target List
       → (optional) discovery
       → concurrent host scans (ThreadPoolExecutor)
       → per-host enumeration
       → ScanSummary

Design principles
-----------------
- A failure against one host must not terminate scans of other hosts.
- Enumeration errors are captured per-port in PortResult.error.
- Ctrl+C (KeyboardInterrupt) stops scheduling new work, lets in-progress
  scans complete, saves partial results, and returns a ScanSummary.
- No SQL or report code here — the orchestrator only produces ScanSummary.
"""

from __future__ import annotations

import signal
import time
from concurrent.futures import FIRST_EXCEPTION, Future, ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable, Dict, List, Optional

import requests

from recon.banner import grab_banner
from recon.config import AppConfig
from recon.core.discovery import DiscoveryResult, discover_host
from recon.core.models import (
    DnsInfo,
    HostState,
    HttpInfo,
    PortResult,
    ScanMetrics,
    ScanResult,
    ScanStatus,
    ScanSummary,
    ServiceInfo,
    Target,
    TlsInfo,
)
from recon.core.scanner import ScanConfig, scan_host
from recon.core.targets import resolve_target
from recon.dns_enum import enumerate_dns
from recon.exceptions import EnumerationError, OrchestrationError
from recon.http_enum import enumerate_http
from recon.logger import get_logger
from recon.proxy import ProxyConfig, build_session
from recon.services import get_service_name, is_http_port, is_https_port
from recon.ssl_enum import enumerate_ssl

logger = get_logger(__name__)


# ──────────────────────────────────────────────────────────────────────────────
# Orchestrator configuration
# ──────────────────────────────────────────────────────────────────────────────

@dataclass
class OrchestratorConfig:
    """Full configuration for a multi-host scan run.

    Attributes:
        scan_config:      Port scanning parameters.
        app_config:       AppConfig (timeout, user-agent, etc.) for enumeration.
        do_discovery:     Whether to run host discovery before scanning.
        do_banner:        Enable banner grabbing.
        do_http:          Enable HTTP enumeration.
        do_dns:           Enable DNS enumeration (hostname targets only).
        do_tls:           Enable TLS certificate inspection.
        host_workers:     Maximum concurrent host scans.
        proxy_config:     Optional proxy for HTTP enumeration.
        discovery_timeout: Timeout for discovery probes.
    """
    scan_config: ScanConfig = field(default_factory=ScanConfig)
    app_config: AppConfig = field(default_factory=AppConfig)
    do_discovery: bool = True
    do_banner: bool = True
    do_http: bool = True
    do_dns: bool = True
    do_tls: bool = True
    host_workers: int = 5
    proxy_config: Optional[ProxyConfig] = None
    discovery_timeout: float = 1.0


# ──────────────────────────────────────────────────────────────────────────────
# Enumeration router
# ──────────────────────────────────────────────────────────────────────────────

class EnumerationRouter:
    """Routes open ports to the appropriate enumeration modules.

    Modifies PortResult objects in-place by populating .service, .banner,
    .http, and .tls fields as appropriate.
    """

    def __init__(
        self,
        config: OrchestratorConfig,
        session: requests.Session,
    ) -> None:
        self._cfg = config
        self._session = session

    def route(self, port_result: PortResult, ip: str, host: str) -> None:
        """Route a single open port to the right enumerators.

        Args:
            port_result: The PortResult to populate (modified in-place).
            ip:          Resolved IPv4 of the target.
            host:        Hostname (used for TLS SNI and HTTP Host header).
        """
        port = port_result.port
        app_cfg = self._cfg.app_config

        # ── Banner grabbing ───────────────────────────────────────────────────
        banner_hint: Optional[str] = None
        if self._cfg.do_banner:
            try:
                b_res = grab_banner(ip, port, app_cfg.banner_timeout)
                if b_res.raw:
                    port_result.banner = b_res.decoded
                    banner_hint = b_res.service_hint
                    logger.debug("Banner grabbed on port %d: %s",
                                 port, (b_res.decoded or "")[:60])
            except Exception as exc:
                logger.debug("Banner grab failed on port %d: %s", port, exc)

        # ── Service identification ────────────────────────────────────────────
        service_name = get_service_name(port, banner_hint)
        confidence = "banner" if banner_hint else "port"
        port_result.service = ServiceInfo(
            name=service_name,
            version=None,
            confidence=confidence,
        )

        # ── HTTP enumeration ──────────────────────────────────────────────────
        is_ssl = is_https_port(port) or service_name == "HTTPS"
        is_http = is_http_port(port) or service_name in ("HTTP", "HTTPS")

        if self._cfg.do_http and is_http:
            try:
                h_res = enumerate_http(ip, port, self._session, app_cfg, is_https=is_ssl)
                port_result.http = HttpInfo(
                    url=h_res.url,
                    status_code=h_res.status_code,
                    server=h_res.server,
                    title=h_res.title,
                    headers=h_res.headers,
                    technologies=h_res.technologies,
                    redirect_chain=h_res.redirect_chain,
                    cookie_names=[c.name for c in h_res.cookies],
                    error=h_res.error,
                )
                logger.debug("HTTP enum done for port %d: status=%s",
                             port, h_res.status_code)
            except Exception as exc:
                logger.debug("HTTP enum failed on port %d: %s", port, exc)
                port_result.http = HttpInfo(error=str(exc))

        # ── TLS enumeration ───────────────────────────────────────────────────
        if self._cfg.do_tls and is_ssl:
            try:
                s_res = enumerate_ssl(host, port, app_cfg)
                port_result.tls = TlsInfo(
                    subject=s_res.subject,
                    issuer=s_res.issuer,
                    common_name=s_res.common_name,
                    sans=s_res.sans,
                    not_before=s_res.not_before,
                    not_after=s_res.not_after,
                    days_remaining=s_res.days_remaining,
                    expired=s_res.expired,
                    expiry_warning=s_res.expiry_warning,
                    tls_version=s_res.tls_version,
                    cipher=s_res.cipher,
                    error=s_res.error,
                )
                logger.debug("TLS enum done for port %d: CN=%s",
                             port, s_res.common_name)
            except Exception as exc:
                logger.debug("TLS enum failed on port %d: %s", port, exc)
                port_result.tls = TlsInfo(error=str(exc))


# ──────────────────────────────────────────────────────────────────────────────
# Single-host pipeline
# ──────────────────────────────────────────────────────────────────────────────

def _scan_and_enumerate_host(
    target: Target,
    config: OrchestratorConfig,
    session: requests.Session,
) -> ScanResult:
    """Full scan + enumeration pipeline for a single host.

    This function is designed to be called from a ThreadPoolExecutor worker.
    All exceptions are caught and recorded in ScanResult.errors so one
    host failure never propagates to the caller.
    """
    started_at = datetime.now(timezone.utc).isoformat()

    # ── Resolve ───────────────────────────────────────────────────────────────
    try:
        target = resolve_target(target, timeout=config.app_config.timeout)
    except Exception as exc:
        err_msg = f"Resolution failed for '{target.host}': {exc}"
        logger.warning(err_msg)
        # Return a failed placeholder result
        sr = ScanResult(target=target, started_at=started_at,
                        hostname=target.host, profile=config.scan_config.profile)
        sr.status = ScanStatus.FAILED
        sr.errors.append(err_msg)
        sr.finished_at = datetime.now(timezone.utc).isoformat()
        return sr

    ip = target.ip
    host = target.host

    # ── Discovery ─────────────────────────────────────────────────────────────
    host_state = HostState.UNKNOWN
    if config.do_discovery:
        try:
            disc = discover_host(target, timeout=config.discovery_timeout)
            host_state = disc.state
            logger.info("Host %s discovery state: %s", host, host_state.value)
        except Exception as exc:
            logger.warning("Discovery failed for %s: %s", host, exc)

    # ── Port scan ─────────────────────────────────────────────────────────────
    try:
        result = scan_host(
            target=target,
            config=config.scan_config,
            started_at=started_at,
            host_state=host_state,
        )
    except Exception as exc:
        err_msg = f"Port scan failed for '{host}': {exc}"
        logger.error(err_msg)
        sr = ScanResult(target=target, started_at=started_at,
                        resolved_ip=ip or "", hostname=host,
                        profile=config.scan_config.profile)
        sr.status = ScanStatus.FAILED
        sr.errors.append(err_msg)
        sr.finished_at = datetime.now(timezone.utc).isoformat()
        return sr

    # ── DNS enumeration ───────────────────────────────────────────────────────
    from recon.core.models import TargetType
    if config.do_dns and target.target_type == TargetType.HOSTNAME:
        try:
            dns_res = enumerate_dns(host, config.app_config)
            result.dns = DnsInfo(
                hostname=dns_res.hostname,
                a=dns_res.a,
                aaaa=dns_res.aaaa,
                mx=dns_res.mx,
                ns=dns_res.ns,
                txt=dns_res.txt,
                cname=dns_res.cname,
                ptr=dns_res.ptr,
                error=dns_res.error,
            )
            logger.debug("DNS enum done for %s", host)
        except Exception as exc:
            logger.debug("DNS enum failed for %s: %s", host, exc)
            result.errors.append(f"DNS enum failed: {exc}")

    # ── Enumeration routing ───────────────────────────────────────────────────
    if result.open_ports:
        enum_start = time.monotonic()
        router = EnumerationRouter(config=config, session=session)
        for port_result in result.open_ports:
            try:
                router.route(port_result, ip=ip, host=host)
            except Exception as exc:
                logger.debug("Enum routing failed for port %d: %s",
                             port_result.port, exc)
                port_result.error = str(exc)
        logger.debug("Enumeration complete for %s in %.2fs",
                     host, time.monotonic() - enum_start)

    result.finished_at = datetime.now(timezone.utc).isoformat()
    return result


# ──────────────────────────────────────────────────────────────────────────────
# Multi-host orchestrator
# ──────────────────────────────────────────────────────────────────────────────

def run_multi_host_scan(
    targets: List[Target],
    config: OrchestratorConfig,
    progress_callback: Optional[Callable[[str, str], None]] = None,
) -> ScanSummary:
    """Run the complete scan pipeline across multiple targets concurrently.

    Args:
        targets:           List of resolved/unresolved Target objects.
        config:            Full OrchestratorConfig.
        progress_callback: Optional ``callback(host, status_message)`` for UI.

    Returns:
        ScanSummary aggregating per-host ScanResult objects.

    Notes:
        - KeyboardInterrupt stops scheduling new hosts. In-progress host scans
          are allowed to finish (or timeout) before the function returns.
        - Partial results from completed hosts are always included.
    """
    started_at = datetime.now(timezone.utc).isoformat()
    overall_start = time.monotonic()

    summary = ScanSummary(
        profile=config.scan_config.profile,
        started_at=started_at,
    )

    if not targets:
        raise OrchestrationError("No targets provided to run_multi_host_scan().")

    session = build_session(config.proxy_config)
    results: List[ScanResult] = []
    interrupted = False

    logger.info("Starting multi-host scan: %d targets, %d host workers",
                len(targets), config.host_workers)

    try:
        with ThreadPoolExecutor(max_workers=config.host_workers) as executor:
            future_to_target: Dict[Future, Target] = {
                executor.submit(
                    _scan_and_enumerate_host, t, config, session
                ): t
                for t in targets
            }

            for future in as_completed(future_to_target):
                tgt = future_to_target[future]
                try:
                    result = future.result()
                    results.append(result)
                    if progress_callback:
                        progress_callback(
                            tgt.host,
                            f"Done — {len(result.open_ports)} open ports"
                        )
                    logger.info("Host %s complete — status=%s",
                                tgt.host, result.status.value)
                except KeyboardInterrupt:
                    raise
                except Exception as exc:
                    error_msg = f"Unexpected error for host '{tgt.host}': {exc}"
                    logger.error(error_msg)
                    summary.errors.append(error_msg)
                    if progress_callback:
                        progress_callback(tgt.host, f"Error: {exc}")

    except KeyboardInterrupt:
        interrupted = True
        logger.warning("Scan interrupted by user. Saving %d completed results.",
                       len(results))

    total_duration = time.monotonic() - overall_start
    finished_at = datetime.now(timezone.utc).isoformat()

    # ── Aggregate metrics ─────────────────────────────────────────────────────
    metrics = ScanMetrics(
        total_duration=total_duration,
        hosts_processed=len(results),
        hosts_alive=sum(1 for r in results if r.host_state == HostState.ALIVE),
        hosts_unreachable=sum(1 for r in results if r.host_state == HostState.UNREACHABLE),
        ports_attempted=sum(r.ports_scanned for r in results),
        successful_connections=sum(r.successful_connections for r in results),
        timeout_count=sum(r.timeout_count for r in results),
    )

    # Average port response time across all open ports
    all_response_times = [
        p.response_time
        for r in results
        for p in r.open_ports
        if p.response_time is not None
    ]
    if all_response_times:
        metrics.avg_port_response_ms = (
            sum(all_response_times) / len(all_response_times)
        ) * 1000

    summary.results = results
    summary.metrics = metrics
    summary.finished_at = finished_at

    if interrupted:
        summary.errors.append("Scan was interrupted by user (Ctrl+C). Results are partial.")

    logger.info(
        "Multi-host scan complete: %d hosts, %d total open ports, %.2fs",
        len(results), summary.total_open_ports(), total_duration,
    )

    return summary
