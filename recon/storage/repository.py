"""
recon/storage/repository.py — ReconX Scan Repository

Provides CRUD operations for scan results using SQLite.
All SQL queries are isolated here. No other module should contain SQL.

The ScanRepository class accepts an open sqlite3.Connection, making it
easy to use an in-memory database (:memory:) in tests.

Never stored:
  - Cookie values
  - Authentication tokens
  - Proxy credentials
  - Full response bodies
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict
from typing import Any, Dict, List, Optional

from recon.core.models import (
    DnsInfo,
    HostState,
    HttpInfo,
    PortResult,
    PortState,
    ScanResult,
    ScanStatus,
    ServiceInfo,
    Target,
    TargetType,
    TlsInfo,
)
from recon.exceptions import StorageError
from recon.logger import get_logger

logger = get_logger(__name__)


# ──────────────────────────────────────────────────────────────────────────────
# Serialisation helpers
# ──────────────────────────────────────────────────────────────────────────────

def _list_to_json(lst: List[Any]) -> str:
    """Serialise a list to a compact JSON string for storage."""
    return json.dumps(lst, ensure_ascii=False)


def _json_to_list(text: Optional[str]) -> List[str]:
    """Deserialise a JSON string back to a list. Returns [] on failure."""
    if not text:
        return []
    try:
        result = json.loads(text)
        return result if isinstance(result, list) else []
    except Exception:
        return []


def _techs_str(http: Optional[HttpInfo]) -> Optional[str]:
    if http and http.technologies:
        return ", ".join(http.technologies)
    return None


# ──────────────────────────────────────────────────────────────────────────────
# Repository
# ──────────────────────────────────────────────────────────────────────────────

class ScanRepository:
    """Data access layer for scan results.

    All methods use parameterised queries to prevent SQL injection.
    The connection is assumed to already be initialised by database.init_db().

    Args:
        conn: Open sqlite3.Connection (use database.init_db() to obtain one).
    """

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    # ── Write ─────────────────────────────────────────────────────────────────

    def save_scan(self, result: ScanResult) -> str:
        """Persist a ScanResult to the database.

        Saves the scan summary row, all PortResult rows, and the DNS record
        row (if DNS enumeration was performed).

        Args:
            result: The ScanResult to save.

        Returns:
            scan_id of the saved scan.

        Raises:
            StorageError: If the database write fails.
        """
        try:
            with self._conn:
                # ── scans row ─────────────────────────────────────────────────
                self._conn.execute(
                    """
                    INSERT OR REPLACE INTO scans (
                        scan_id, target, resolved_ip, hostname,
                        started_at, finished_at, duration, profile,
                        status, ports_scanned, open_port_count,
                        host_state, errors_json
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
                    """,
                    (
                        result.scan_id,
                        result.target.raw,
                        result.resolved_ip,
                        result.hostname,
                        result.started_at,
                        result.finished_at,
                        result.duration,
                        result.profile,
                        result.status.value,
                        result.ports_scanned,
                        len(result.open_ports),
                        result.host_state.value,
                        _list_to_json(result.errors),
                    ),
                )

                # ── port_results rows ─────────────────────────────────────────
                for pr in result.open_ports:
                    http = pr.http
                    tls = pr.tls
                    self._conn.execute(
                        """
                        INSERT INTO port_results (
                            scan_id, port, protocol, state,
                            service_name, service_confidence,
                            banner, response_time,
                            http_status, http_server, http_title, http_technologies,
                            tls_cn, tls_version, tls_expired, tls_days_remaining,
                            error
                        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                        """,
                        (
                            result.scan_id,
                            pr.port,
                            pr.protocol,
                            pr.state.value,
                            pr.service.name,
                            pr.service.confidence,
                            pr.banner,
                            pr.response_time,
                            http.status_code if http else None,
                            http.server if http else None,
                            http.title if http else None,
                            _techs_str(http),
                            tls.common_name if tls else None,
                            tls.tls_version if tls else None,
                            1 if (tls and tls.expired) else 0,
                            tls.days_remaining if tls else None,
                            pr.error,
                        ),
                    )

                # ── dns_records row ───────────────────────────────────────────
                if result.dns:
                    dns = result.dns
                    self._conn.execute(
                        """
                        INSERT INTO dns_records (
                            scan_id, hostname,
                            a_records, aaaa_records, mx_records,
                            ns_records, txt_records, cname_records, ptr_records,
                            error
                        ) VALUES (?,?,?,?,?,?,?,?,?,?)
                        """,
                        (
                            result.scan_id,
                            dns.hostname,
                            _list_to_json(dns.a),
                            _list_to_json(dns.aaaa),
                            _list_to_json(dns.mx),
                            _list_to_json(dns.ns),
                            _list_to_json(dns.txt),
                            _list_to_json(dns.cname),
                            _list_to_json(dns.ptr),
                            dns.error,
                        ),
                    )

            logger.debug("Saved scan %s for target %s", result.scan_id, result.target.raw)
            return result.scan_id

        except StorageError:
            raise
        except Exception as exc:
            raise StorageError(f"Failed to save scan {result.scan_id}: {exc}") from exc

    # ── Read ──────────────────────────────────────────────────────────────────

    def list_scans(
        self,
        target: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """List stored scans as lightweight summary dicts.

        Args:
            target: Optional filter by target string (exact match).
            limit:  Maximum number of results (most recent first).

        Returns:
            List of dicts with keys: scan_id, target, resolved_ip, hostname,
            started_at, finished_at, duration, profile, status,
            ports_scanned, open_port_count, host_state.
        """
        try:
            if target:
                rows = self._conn.execute(
                    """
                    SELECT scan_id, target, resolved_ip, hostname,
                           started_at, finished_at, duration, profile,
                           status, ports_scanned, open_port_count, host_state
                    FROM scans
                    WHERE target = ?
                    ORDER BY started_at DESC
                    LIMIT ?
                    """,
                    (target, limit),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    """
                    SELECT scan_id, target, resolved_ip, hostname,
                           started_at, finished_at, duration, profile,
                           status, ports_scanned, open_port_count, host_state
                    FROM scans
                    ORDER BY started_at DESC
                    LIMIT ?
                    """,
                    (limit,),
                ).fetchall()
            return [dict(row) for row in rows]
        except Exception as exc:
            raise StorageError(f"Failed to list scans: {exc}") from exc

    def get_scan(self, scan_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a single scan summary by ID.

        Args:
            scan_id: UUID string of the scan.

        Returns:
            Dict of scan fields, or None if not found.
        """
        try:
            row = self._conn.execute(
                "SELECT * FROM scans WHERE scan_id = ?", (scan_id,)
            ).fetchone()
            return dict(row) if row else None
        except Exception as exc:
            raise StorageError(f"Failed to get scan {scan_id}: {exc}") from exc

    def get_scan_ports(self, scan_id: str) -> List[Dict[str, Any]]:
        """Retrieve all port results for a given scan.

        Args:
            scan_id: UUID string of the scan.

        Returns:
            List of dicts, one per port result row.
        """
        try:
            rows = self._conn.execute(
                """
                SELECT port, protocol, state, service_name, service_confidence,
                       banner, response_time, http_status, http_server, http_title,
                       http_technologies, tls_cn, tls_version, tls_expired,
                       tls_days_remaining, error
                FROM port_results
                WHERE scan_id = ?
                ORDER BY port ASC
                """,
                (scan_id,),
            ).fetchall()
            return [dict(row) for row in rows]
        except Exception as exc:
            raise StorageError(f"Failed to get ports for scan {scan_id}: {exc}") from exc

    def get_scan_dns(self, scan_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve DNS records for a given scan.

        Args:
            scan_id: UUID string of the scan.

        Returns:
            Dict of DNS fields, or None if no DNS data was recorded.
        """
        try:
            row = self._conn.execute(
                "SELECT * FROM dns_records WHERE scan_id = ?", (scan_id,)
            ).fetchone()
            if not row:
                return None
            d = dict(row)
            # Deserialise JSON list fields
            for field in ("a_records", "aaaa_records", "mx_records",
                          "ns_records", "txt_records", "cname_records", "ptr_records"):
                d[field] = _json_to_list(d.get(field))
            return d
        except Exception as exc:
            raise StorageError(f"Failed to get DNS for scan {scan_id}: {exc}") from exc

    def delete_scan(self, scan_id: str) -> bool:
        """Delete a scan and all related data (cascading).

        Args:
            scan_id: UUID string of the scan to delete.

        Returns:
            True if a row was deleted, False if scan_id not found.
        """
        try:
            with self._conn:
                cursor = self._conn.execute(
                    "DELETE FROM scans WHERE scan_id = ?", (scan_id,)
                )
            return cursor.rowcount > 0
        except Exception as exc:
            raise StorageError(f"Failed to delete scan {scan_id}: {exc}") from exc
