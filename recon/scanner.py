"""
scanner.py - ReconX Scanner Wrapper (Phase 2)

Wraps the Phase 1 core TCP scanner (scanner/scanner.py) and adds
concurrent multi-threaded scanning via ThreadPoolExecutor for significantly
improved performance on large port ranges.
"""

from typing import List, Callable, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

# Import the core logic from Phase 1
from scanner.scanner import scan_port

from recon.logger import get_logger

logger = get_logger(__name__)


def run_scan(
    host: str,
    ports: List[int],
    timeout: float = 2.0,
    threads: int = 50,
    progress_callback: Optional[Callable[[int, bool], None]] = None
) -> List[int]:
    """
    Scans a list of ports concurrently using a thread pool.

    Using ThreadPoolExecutor significantly reduces scan time for large port
    ranges. For example, scanning 1,000 ports sequentially at a 2s timeout
    could take up to 33 minutes in the worst case (all filtered), whereas
    threading with 50 workers brings this down to ~40 seconds.

    Args:
        host:              Target IP or hostname (pre-resolved)
        ports:             List of integer ports to scan
        timeout:           Timeout per port in seconds
        threads:           Number of concurrent worker threads
        progress_callback: Optional function called as ``callback(port, is_open)``

    Returns:
        List[int]: Sorted list of open ports
    """
    open_ports: List[int] = []
    logger.debug(
        "Starting threaded scan on %s — %d ports, %d threads, %.1fs timeout",
        host, len(ports), threads, timeout
    )

    def _probe(port: int) -> tuple[int, bool]:
        """Probe a single port; returns (port, is_open)."""
        try:
            is_open = scan_port(host, port, timeout)
        except Exception as exc:
            logger.debug("Error scanning port %d: %s", port, exc)
            is_open = False
        return port, is_open

    with ThreadPoolExecutor(max_workers=threads) as executor:
        future_map = {executor.submit(_probe, p): p for p in ports}

        for future in as_completed(future_map):
            port, is_open = future.result()
            if is_open:
                open_ports.append(port)
                logger.debug("Port %d is OPEN", port)

            if progress_callback:
                progress_callback(port, is_open)

    return sorted(open_ports)
