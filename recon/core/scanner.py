"""
recon/core/scanner.py — ReconX Phase 3 Core Scanner

Provides a typed, per-host scanning function that wraps the Phase 2
concurrent scanner (recon.scanner.run_scan) and returns structured
PortResult objects instead of a bare list of integers.

Design
------
- scan_host() is the primary entry point.
- It resolves the target, runs the port scan, and returns a ScanResult
  skeleton (open_ports list populated, enumeration fields empty).
- The orchestrator (orchestrator.py) fills in the enumeration fields after
  calling scan_host().
- Per-port response time is measured by timing individual scan_port() calls
  inside a custom probe. The Phase 2 run_scan() is used for concurrency.
- Worker count, timeout, and port list come from ScanConfig.
"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from typing import Callable, List, Optional

from recon.core.models import (
    HostState,
    PortResult,
    PortState,
    ScanResult,
    ScanStatus,
    ServiceInfo,
    Target,
)
from recon.exceptions import ResolutionError, ScanError
from recon.logger import get_logger

# Phase 1 core — single port probe
from scanner.scanner import scan_port

logger = get_logger(__name__)


# ──────────────────────────────────────────────────────────────────────────────
# Configuration
# ──────────────────────────────────────────────────────────────────────────────

@dataclass
class ScanConfig:
    """Configuration for a single-host port scan.

    Attributes:
        ports:         List of port numbers to scan.
        timeout:       Per-port TCP connect timeout in seconds.
        workers:       Maximum concurrent threads in the ThreadPoolExecutor.
        profile:       Profile name for metadata (does not affect scan behaviour).
        banner_timeout: Timeout for banner-grabbing attempts.
    """
    ports: List[int] = field(default_factory=list)
    timeout: float = 2.0
    workers: int = 50
    profile: str = "custom"
    banner_timeout: float = 3.0


# ──────────────────────────────────────────────────────────────────────────────
# Internal probe
# ──────────────────────────────────────────────────────────────────────────────

def _probe_port(
    ip: str,
    port: int,
    timeout: float,
) -> tuple[int, bool, float]:
    """Probe a single port, measuring response time.

    Returns:
        (port, is_open, response_time_seconds)
    """
    start = time.monotonic()
    try:
        is_open = scan_port(ip, port, timeout)
    except ValueError:
        # Invalid port number — treat as closed
        is_open = False
    except Exception as exc:
        logger.debug("Probe error on %s:%d — %s", ip, port, exc)
        is_open = False
    elapsed = time.monotonic() - start
    return port, is_open, elapsed


# ──────────────────────────────────────────────────────────────────────────────
# Public API
# ──────────────────────────────────────────────────────────────────────────────

def scan_host(
    target: Target,
    config: ScanConfig,
    started_at: str = "",
    host_state: HostState = HostState.UNKNOWN,
    progress_callback: Optional[Callable[[int, bool], None]] = None,
) -> ScanResult:
    """Perform a concurrent TCP port scan against a single host.

    Wraps Phase 1 scan_port() inside a bounded ThreadPoolExecutor.
    Returns a ScanResult with open_ports populated as PortResult objects.
    Enumeration fields (http, tls, dns, banner) are left None — the
    orchestrator fills those in after this function returns.

    Args:
        target:            Resolved Target (must have ip field set).
        config:            ScanConfig with ports, timeout, and workers.
        started_at:        ISO-8601 UTC timestamp string (for metadata).
        host_state:        Result of prior discovery probe.
        progress_callback: Optional ``callback(port, is_open)`` for UI updates.

    Returns:
        ScanResult with open_ports, metrics, and status set.

    Raises:
        ScanError: If target.ip is None (unresolved target).
    """
    if not target.ip:
        raise ScanError(
            f"Target '{target.host}' has no resolved IP. "
            "Resolve the target before calling scan_host()."
        )

    ip = target.ip
    ports = config.ports

    logger.info(
        "Scanning %s (%s) — %d ports, %d workers, %.1fs timeout",
        target.host, ip, len(ports), config.workers, config.timeout,
    )

    result = ScanResult(
        target=target,
        resolved_ip=ip,
        hostname=target.host,
        started_at=started_at,
        profile=config.profile,
        ports_scanned=len(ports),
        host_state=host_state,
    )

    open_ports: List[PortResult] = []
    timeout_count = 0
    successful_connections = 0
    response_times: List[float] = []

    scan_start = time.monotonic()

    try:
        with ThreadPoolExecutor(max_workers=config.workers) as executor:
            future_map = {
                executor.submit(_probe_port, ip, p, config.timeout): p
                for p in ports
            }

            for future in as_completed(future_map):
                try:
                    port, is_open, response_time = future.result()
                except Exception as exc:
                    logger.debug("Future raised for host %s: %s", ip, exc)
                    continue

                if is_open:
                    successful_connections += 1
                    response_times.append(response_time)
                    open_ports.append(PortResult(
                        port=port,
                        protocol="tcp",
                        state=PortState.OPEN,
                        service=ServiceInfo(name="Unknown", confidence="port"),
                        response_time=response_time,
                    ))
                    logger.debug("Port %d OPEN on %s (%.0fms)",
                                 port, ip, response_time * 1000)
                else:
                    # Approximate: if response_time >= timeout, count as timeout
                    if response_time >= config.timeout * 0.95:
                        timeout_count += 1

                if progress_callback:
                    try:
                        progress_callback(port, is_open)
                    except Exception:
                        pass  # Never let UI callback crash the scan

    except Exception as exc:
        error_msg = f"Scan executor failed: {exc}"
        logger.error(error_msg)
        result.errors.append(error_msg)
        result.status = ScanStatus.PARTIAL

    scan_duration = time.monotonic() - scan_start

    # Sort by port number
    open_ports.sort(key=lambda p: p.port)

    result.open_ports = open_ports
    result.duration = scan_duration
    result.timeout_count = timeout_count
    result.successful_connections = successful_connections

    if result.errors and not open_ports:
        result.status = ScanStatus.FAILED
    elif result.errors:
        result.status = ScanStatus.PARTIAL
    else:
        result.status = ScanStatus.SUCCESS

    logger.info(
        "Scan complete for %s — %d open ports in %.2fs",
        ip, len(open_ports), scan_duration,
    )

    return result
