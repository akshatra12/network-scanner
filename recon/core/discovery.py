"""
recon/core/discovery.py — ReconX Phase 3 Host Discovery

Provides a lightweight host discovery mechanism that determines whether
a target is likely reachable before committing to a full port scan.

Implementation strategy
-----------------------
ICMP ping requires raw sockets which need administrator/root privileges
on most operating systems (including Windows). To keep ReconX portable
and runnable without elevated permissions, discovery uses TCP probes
instead:

    1. Attempt TCP connection to a list of common ports.
    2. If any connection succeeds → ALIVE.
    3. If all connections are refused (RST received) → UNREACHABLE.
    4. If all connections time out → UNKNOWN.

The UNKNOWN state is intentional: a firewall that drops packets silently
cannot be distinguished from a truly powered-off host via TCP probes.
This is documented as a known limitation — do not treat UNKNOWN as proof
that the host does not exist.

Usage
-----
    from recon.core.discovery import discover_host, DiscoveryResult
    from recon.core.models import HostState

    result = discover_host(target, timeout=1.0)
    if result.state == HostState.ALIVE:
        # proceed with full scan
"""

from __future__ import annotations

import socket
import time
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from recon.core.models import HostState, Target
from recon.exceptions import DiscoveryError
from recon.logger import get_logger

logger = get_logger(__name__)

# Ports probed in order. First success → ALIVE.
# Chosen to cover servers with very different default open ports.
_DEFAULT_PROBE_PORTS: List[int] = [80, 443, 22, 8080, 21, 25]


@dataclass
class DiscoveryResult:
    """Result of a host discovery probe.

    Attributes:
        target:       The Target that was probed.
        ip:           The IP address that was probed.
        state:        ALIVE / UNREACHABLE / UNKNOWN.
        probe_port:   The port that determined ALIVE (None if not alive).
        duration:     Wall-clock seconds the discovery attempt took.
        error:        Error message if discovery raised an exception.
    """
    target: Target
    ip: str
    state: HostState = HostState.UNKNOWN
    probe_port: Optional[int] = None
    duration: float = 0.0
    error: Optional[str] = None


def _tcp_probe(ip: str, port: int, timeout: float) -> Tuple[bool, bool]:
    """Attempt a TCP connection to ip:port.

    Returns:
        (is_open, is_refused)
        - is_open:    True if the TCP handshake completed (port responded).
        - is_refused: True if the connection was actively refused (RST).
        Both False means the connection timed out or had another socket error.
    """
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        result = sock.connect_ex((ip, port))
        if result == 0:
            return True, False
        # errno 111 = Connection refused (Linux), errno 61 = macOS, 10061 = Windows
        import errno as _errno
        if result in (_errno.ECONNREFUSED, 61, 10061):
            return False, True
        return False, False
    except socket.timeout:
        return False, False
    except OSError:
        return False, False
    finally:
        sock.close()


def discover_host(
    target: Target,
    timeout: float = 1.0,
    probe_ports: Optional[List[int]] = None,
) -> DiscoveryResult:
    """Probe a host to determine whether it appears reachable.

    Probes each port in *probe_ports* in order. Returns ALIVE immediately
    upon the first successful TCP connection. Returns UNREACHABLE if at
    least one connection is actively refused (RST). Returns UNKNOWN if all
    probes time out (possible firewall or truly offline host).

    Args:
        target:      Target to probe (must have an ip field set).
        timeout:     Per-probe TCP timeout in seconds.
        probe_ports: Ordered list of ports to try. Defaults to _DEFAULT_PROBE_PORTS.

    Returns:
        DiscoveryResult with state set to ALIVE, UNREACHABLE, or UNKNOWN.

    Raises:
        DiscoveryError: If target.ip is not set (caller forgot to resolve).
    """
    if not target.ip:
        raise DiscoveryError(
            f"Target '{target.host}' has no resolved IP. "
            "Call resolve_target() before discover_host()."
        )

    ports = probe_ports or _DEFAULT_PROBE_PORTS
    ip = target.ip
    start = time.monotonic()

    any_refused = False

    logger.debug("Starting discovery for %s (%s) — probing %d ports",
                 target.host, ip, len(ports))

    for port in ports:
        is_open, is_refused = _tcp_probe(ip, port, timeout)

        if is_open:
            duration = time.monotonic() - start
            logger.debug("Host %s ALIVE — port %d responded", ip, port)
            return DiscoveryResult(
                target=target,
                ip=ip,
                state=HostState.ALIVE,
                probe_port=port,
                duration=duration,
            )

        if is_refused:
            # RST received — host is up but port is closed; mark for UNREACHABLE label
            # but keep probing other ports in case one is open
            any_refused = True
            logger.debug("Port %d refused on %s — host appears up", port, ip)

    duration = time.monotonic() - start

    if any_refused:
        logger.debug("Host %s UNREACHABLE — all probes refused", ip)
        return DiscoveryResult(
            target=target,
            ip=ip,
            state=HostState.UNREACHABLE,
            duration=duration,
        )

    logger.debug("Host %s UNKNOWN — all probes timed out (firewall?)", ip)
    return DiscoveryResult(
        target=target,
        ip=ip,
        state=HostState.UNKNOWN,
        duration=duration,
    )


def discover_hosts(
    targets: List[Target],
    timeout: float = 1.0,
    probe_ports: Optional[List[int]] = None,
    skip_unknown: bool = False,
) -> List[DiscoveryResult]:
    """Run host discovery across multiple targets sequentially.

    Args:
        targets:      List of Target objects (must have ip fields set).
        timeout:      Per-probe TCP timeout.
        probe_ports:  Ports to try. Defaults to _DEFAULT_PROBE_PORTS.
        skip_unknown: If True, skips targets whose ip is not set (logs warning).

    Returns:
        List of DiscoveryResult objects in the same order as *targets*.
    """
    results: List[DiscoveryResult] = []
    for target in targets:
        if not target.ip:
            if skip_unknown:
                logger.warning("Skipping %s — no IP resolved", target.host)
                continue
            raise DiscoveryError(
                f"Target '{target.host}' has no IP. Resolve before discovery."
            )
        result = discover_host(target, timeout=timeout, probe_ports=probe_ports)
        results.append(result)
    return results
