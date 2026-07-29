"""
logger.py - ReconX Logging Module (Phase 3)

Provides structured logging to both the console and a rotating log file.

Security notes
--------------
- Never log credentials, proxy passwords, cookie values, or auth tokens.
- Use sanitise_url() before logging URLs that may contain credentials.

Lifecycle events
----------------
Helper functions for standard lifecycle log messages:
  log_scan_started(), log_scan_complete(), log_dns_resolved(),
  log_discovery(), log_enumeration_error(), log_report_saved(),
  log_db_operation()
"""

import logging
from logging.handlers import RotatingFileHandler
import os
import sys
from typing import Optional


def setup_logger(
    name: str,
    log_dir: str = "logs",
    level: int = logging.INFO,
) -> logging.Logger:
    """Set up a logger that writes to both console and a rotating file.

    Args:
        name:    Name of the logger (usually __name__ or 'reconx').
        log_dir: Directory to save log files.
        level:   Logging level for the console handler (default INFO).
                 The file handler always captures DEBUG and above.

    Returns:
        logging.Logger: Configured logger instance.
    """
    logger = logging.getLogger(name)

    # Avoid adding duplicate handlers when called multiple times
    if logger.handlers:
        return logger

    logger.setLevel(logging.DEBUG)

    # ── File formatter (detailed) ─────────────────────────────────────────────
    file_formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # ── Console formatter (concise) ───────────────────────────────────────────
    console_formatter = logging.Formatter("%(levelname)s: %(message)s")

    # ── Console handler ───────────────────────────────────────────────────────
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # ── Rotating file handler ─────────────────────────────────────────────────
    try:
        os.makedirs(log_dir, exist_ok=True)
        log_file = os.path.join(log_dir, "reconx.log")
        # 5 MB max per file, keep 3 backups
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=5 * 1024 * 1024,
            backupCount=3,
            encoding="utf-8",
        )
        file_handler.setLevel(logging.DEBUG)  # Always DEBUG to file
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
    except Exception as exc:
        logger.warning("Failed to set up file logging: %s", exc)

    return logger


def get_logger(name: str) -> logging.Logger:
    """Convenience shortcut to retrieve an existing logger by name.

    Args:
        name: Logger name (typically __name__).

    Returns:
        logging.Logger instance.
    """
    return logging.getLogger(name)


# ──────────────────────────────────────────────────────────────────────────────
# Lifecycle event helpers
# ──────────────────────────────────────────────────────────────────────────────

def sanitise_url(url: str) -> str:
    """Remove userinfo from a URL before logging to prevent credential leakage.

    Example:
        sanitise_url("socks5://user:pass@proxy.internal:1080")
        → "socks5://***@proxy.internal:1080"
    """
    import re
    return re.sub(r"(://)[^@/]+@", r"\1***@", url)


def log_scan_started(logger: logging.Logger, host: str, port_count: int) -> None:
    """Log that a port scan has started for a host."""
    logger.info("SCAN STARTED — host=%s ports=%d", host, port_count)


def log_scan_complete(
    logger: logging.Logger,
    host: str,
    open_count: int,
    duration: float,
) -> None:
    """Log that a port scan has completed."""
    logger.info(
        "SCAN COMPLETE — host=%s open_ports=%d duration=%.2fs",
        host, open_count, duration,
    )


def log_dns_resolved(logger: logging.Logger, hostname: str, ip: str) -> None:
    """Log that a hostname was successfully resolved."""
    logger.info("DNS RESOLVED — %s → %s", hostname, ip)


def log_discovery(logger: logging.Logger, host: str, state: str) -> None:
    """Log the result of a host discovery probe."""
    logger.info("DISCOVERY — host=%s state=%s", host, state)


def log_enumeration_error(
    logger: logging.Logger,
    module: str,
    host: str,
    port: int,
    error: str,
) -> None:
    """Log a non-fatal enumeration error."""
    logger.warning("ENUM ERROR — module=%s host=%s port=%d error=%s",
                   module, host, port, error)


def log_report_saved(logger: logging.Logger, format_: str, path: str) -> None:
    """Log that a report has been saved to disk."""
    logger.info("REPORT SAVED — format=%s path=%s", format_, path)


def log_db_operation(logger: logging.Logger, operation: str, detail: str) -> None:
    """Log a database read or write operation (no sensitive data)."""
    logger.debug("DB — operation=%s detail=%s", operation, detail)
