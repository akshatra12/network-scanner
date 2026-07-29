"""
recon/storage/history.py — ReconX Scan Comparison

Provides functions to:
  - Query scan history from a ScanRepository.
  - Compare two stored scans and produce a ComparisonResult.

Comparison operates on structured data from the database (PortResult dicts),
not on text report output.

Example
-------
    from recon.storage.database import init_db
    from recon.storage.repository import ScanRepository
    from recon.storage.history import compare_scans

    conn = init_db("data/reconx.db")
    repo = ScanRepository(conn)

    comparison = compare_scans("scan-uuid-1", "scan-uuid-2", repo)
    print(comparison.summary_line())
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List, Optional, Set

from recon.core.models import ComparisonResult, PortChange
from recon.exceptions import StorageError
from recon.logger import get_logger
from recon.storage.repository import ScanRepository

logger = get_logger(__name__)


def compare_scans(
    scan_a_id: str,
    scan_b_id: str,
    repo: ScanRepository,
) -> ComparisonResult:
    """Compare two stored scans and return their port differences.

    Determines which ports are:
      - NEW: open in scan_b but not in scan_a
      - REMOVED: open in scan_a but not in scan_b
      - UNCHANGED: open in both scans

    Args:
        scan_a_id: ID of the baseline (earlier) scan.
        scan_b_id: ID of the current (later) scan.
        repo:      ScanRepository providing access to stored data.

    Returns:
        ComparisonResult with new_ports, removed_ports, unchanged_ports.

    Raises:
        StorageError: If either scan_id is not found in the database.
    """
    # Fetch scan summaries to determine target
    scan_a_meta = repo.get_scan(scan_a_id)
    if not scan_a_meta:
        raise StorageError(f"Scan '{scan_a_id}' not found in database.")

    scan_b_meta = repo.get_scan(scan_b_id)
    if not scan_b_meta:
        raise StorageError(f"Scan '{scan_b_id}' not found in database.")

    target = scan_a_meta.get("target", scan_a_meta.get("hostname", "unknown"))

    # Fetch port results
    ports_a = repo.get_scan_ports(scan_a_id)
    ports_b = repo.get_scan_ports(scan_b_id)

    # Build port → service_name maps
    map_a: Dict[int, str] = {
        row["port"]: (row.get("service_name") or "Unknown")
        for row in ports_a
        if row.get("state") == "open"
    }
    map_b: Dict[int, str] = {
        row["port"]: (row.get("service_name") or "Unknown")
        for row in ports_b
        if row.get("state") == "open"
    }

    ports_in_a: Set[int] = set(map_a.keys())
    ports_in_b: Set[int] = set(map_b.keys())

    new_ports: List[PortChange] = [
        PortChange(
            port=p,
            protocol="tcp",
            service_name=map_b[p],
            change="new",
        )
        for p in sorted(ports_in_b - ports_in_a)
    ]

    removed_ports: List[PortChange] = [
        PortChange(
            port=p,
            protocol="tcp",
            service_name=map_a[p],
            change="removed",
        )
        for p in sorted(ports_in_a - ports_in_b)
    ]

    unchanged_ports: List[PortChange] = [
        PortChange(
            port=p,
            protocol="tcp",
            service_name=map_a[p],  # service from baseline
            change="unchanged",
        )
        for p in sorted(ports_in_a & ports_in_b)
    ]

    compared_at = datetime.now(timezone.utc).isoformat()

    result = ComparisonResult(
        scan_a_id=scan_a_id,
        scan_b_id=scan_b_id,
        target=target,
        new_ports=new_ports,
        removed_ports=removed_ports,
        unchanged_ports=unchanged_ports,
        compared_at=compared_at,
    )

    logger.info(
        "Comparison %s vs %s: %s",
        scan_a_id[:8], scan_b_id[:8], result.summary_line()
    )

    return result


def format_comparison_console(comparison: ComparisonResult) -> str:
    """Format a ComparisonResult as a human-readable console string.

    Args:
        comparison: The ComparisonResult to format.

    Returns:
        Multi-line string suitable for printing to the terminal.
    """
    lines: List[str] = [
        "",
        "═" * 60,
        f"  Scan Comparison — {comparison.target}",
        "═" * 60,
        f"  Baseline scan : {comparison.scan_a_id}",
        f"  Current scan  : {comparison.scan_b_id}",
        f"  Compared at   : {comparison.compared_at}",
        "",
    ]

    if comparison.new_ports:
        lines.append("  [+] NEW PORTS")
        for pc in comparison.new_ports:
            lines.append(f"      {pc.port}/tcp  —  {pc.service_name}")

    if comparison.removed_ports:
        lines.append("  [-] REMOVED PORTS")
        for pc in comparison.removed_ports:
            lines.append(f"      {pc.port}/tcp  —  {pc.service_name}")

    if comparison.unchanged_ports:
        lines.append("  [=] UNCHANGED PORTS")
        for pc in comparison.unchanged_ports:
            lines.append(f"      {pc.port}/tcp  —  {pc.service_name}")

    if not comparison.has_changes():
        lines.append("  No changes detected between scans.")

    lines.append("═" * 60)
    lines.append("")
    return "\n".join(lines)
