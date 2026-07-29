"""
recon/storage/database.py — ReconX SQLite Schema Management

Responsible only for:
  - Creating the database file and parent directory.
  - Creating tables if they don't exist (idempotent).
  - Returning a database connection.

Schema
------
  scans          : One row per scan run (per host).
  port_results   : One row per open port in a scan.
  dns_records    : DNS enumeration results per scan.

Security notes
--------------
  - Cookie values, authentication tokens, and proxy credentials
    are never stored.
  - All user-controlled strings are stored as parameterised values,
    never interpolated into SQL statements.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Optional

from recon.exceptions import StorageError
from recon.logger import get_logger

logger = get_logger(__name__)

# ──────────────────────────────────────────────────────────────────────────────
# Schema DDL
# ──────────────────────────────────────────────────────────────────────────────

_CREATE_SCANS = """
CREATE TABLE IF NOT EXISTS scans (
    scan_id      TEXT PRIMARY KEY,
    target       TEXT NOT NULL,
    resolved_ip  TEXT NOT NULL,
    hostname     TEXT NOT NULL,
    started_at   TEXT,
    finished_at  TEXT,
    duration     REAL,
    profile      TEXT,
    status       TEXT,
    ports_scanned INTEGER,
    open_port_count INTEGER,
    host_state   TEXT,
    errors_json  TEXT,
    created_at   TEXT DEFAULT (datetime('now'))
);
"""

_CREATE_PORT_RESULTS = """
CREATE TABLE IF NOT EXISTS port_results (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_id      TEXT NOT NULL REFERENCES scans(scan_id) ON DELETE CASCADE,
    port         INTEGER NOT NULL,
    protocol     TEXT NOT NULL DEFAULT 'tcp',
    state        TEXT NOT NULL,
    service_name TEXT,
    service_confidence TEXT,
    banner       TEXT,
    response_time REAL,
    http_status  INTEGER,
    http_server  TEXT,
    http_title   TEXT,
    http_technologies TEXT,
    tls_cn       TEXT,
    tls_version  TEXT,
    tls_expired  INTEGER,
    tls_days_remaining INTEGER,
    error        TEXT
);
"""

_CREATE_DNS_RECORDS = """
CREATE TABLE IF NOT EXISTS dns_records (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_id      TEXT NOT NULL REFERENCES scans(scan_id) ON DELETE CASCADE,
    hostname     TEXT,
    a_records    TEXT,
    aaaa_records TEXT,
    mx_records   TEXT,
    ns_records   TEXT,
    txt_records  TEXT,
    cname_records TEXT,
    ptr_records  TEXT,
    error        TEXT
);
"""

_INDEXES = [
    "CREATE INDEX IF NOT EXISTS idx_scans_target ON scans(target);",
    "CREATE INDEX IF NOT EXISTS idx_scans_started_at ON scans(started_at);",
    "CREATE INDEX IF NOT EXISTS idx_port_results_scan_id ON port_results(scan_id);",
]

_SCHEMA_VERSION = 1

_CREATE_SCHEMA_VERSION = """
CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY,
    applied_at TEXT DEFAULT (datetime('now'))
);
"""


# ──────────────────────────────────────────────────────────────────────────────
# Public API
# ──────────────────────────────────────────────────────────────────────────────

def get_connection(db_path: str) -> sqlite3.Connection:
    """Open (and if necessary create) a SQLite database connection.

    The database file and parent directories are created automatically.
    Foreign key enforcement is enabled per connection.

    Args:
        db_path: Absolute or relative path to the .db file.

    Returns:
        sqlite3.Connection with row_factory set to sqlite3.Row.

    Raises:
        StorageError: If the file/directory cannot be created or opened.
    """
    try:
        db_dir = os.path.dirname(os.path.abspath(db_path))
        os.makedirs(db_dir, exist_ok=True)
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        return conn
    except Exception as exc:
        raise StorageError(f"Cannot open database at '{db_path}': {exc}") from exc


def init_db(db_path: str) -> sqlite3.Connection:
    """Initialise the database schema (idempotent).

    Creates all tables and indexes if they don't exist. Safe to call
    multiple times — uses CREATE TABLE IF NOT EXISTS.

    Args:
        db_path: Path to the SQLite database file.

    Returns:
        Open sqlite3.Connection ready for use.

    Raises:
        StorageError: If schema creation fails.
    """
    try:
        conn = get_connection(db_path)
        with conn:
            conn.execute(_CREATE_SCHEMA_VERSION)
            conn.execute(_CREATE_SCANS)
            conn.execute(_CREATE_PORT_RESULTS)
            conn.execute(_CREATE_DNS_RECORDS)
            for idx_sql in _INDEXES:
                conn.execute(idx_sql)
            # Record schema version if not already present
            conn.execute(
                "INSERT OR IGNORE INTO schema_version (version) VALUES (?)",
                (_SCHEMA_VERSION,),
            )
        logger.debug("Database initialised at %s (schema v%d)", db_path, _SCHEMA_VERSION)
        return conn
    except StorageError:
        raise
    except Exception as exc:
        raise StorageError(f"Failed to initialise database at '{db_path}': {exc}") from exc
