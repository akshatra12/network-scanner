"""
exceptions.py - ReconX Exception Hierarchy

Defines custom exceptions for the ReconX framework. This allows callers
to handle specific errors without catching a generic Exception.

Phase 1/2 exceptions are preserved for backward compatibility.
Phase 3 adds target validation, storage, orchestration, and reporting errors.
"""


# ──────────────────────────────────────────────────────────────────────────────
# Base
# ──────────────────────────────────────────────────────────────────────────────

class ReconXError(Exception):
    """Base exception for all ReconX errors."""
    pass


# ──────────────────────────────────────────────────────────────────────────────
# Phase 1 / 2 exceptions (preserved for backward compatibility)
# ──────────────────────────────────────────────────────────────────────────────

class ScanError(ReconXError):
    """Raised when the core TCP scanner encounters a critical failure."""
    pass

class BannerError(ReconXError):
    """Raised when banner grabbing fails or encounters a protocol error."""
    pass

class HttpEnumError(ReconXError):
    """Raised when HTTP enumeration fails (e.g., connection refused, malformed response)."""
    pass

class DnsEnumError(ReconXError):
    """Raised when DNS enumeration encounters a critical error (not just a missing record)."""
    pass

class SslEnumError(ReconXError):
    """Raised when SSL/TLS inspection fails (e.g., handshake failure)."""
    pass

class ConfigError(ReconXError):
    """Raised when configuration files are missing, malformed, or invalid."""
    pass

# Alias used in Phase 3 config validation for consistency
ConfigurationError = ConfigError

class ProxyError(ReconXError):
    """Raised when proxy parsing or connection fails."""
    pass


# ──────────────────────────────────────────────────────────────────────────────
# Phase 3 exceptions
# ──────────────────────────────────────────────────────────────────────────────

class TargetValidationError(ReconXError):
    """Raised when a target string is malformed, invalid, or exceeds safety limits.

    Examples:
        - Not a valid hostname, IPv4 address, or CIDR notation
        - CIDR prefix too large (e.g. /8 when limit is /24)
        - Empty or whitespace-only target
    """
    pass

class ResolutionError(ReconXError):
    """Raised when DNS resolution of a hostname fails.

    Distinct from DnsEnumError: this is about resolving a target to an IP
    before scanning begins, not about enumerating DNS records.
    """
    pass

class EnumerationError(ReconXError):
    """Raised when an enumeration module encounters an unrecoverable error.

    Individual enumeration results (banner, HTTP, DNS, TLS) store their
    own error strings; this exception is reserved for orchestrator-level
    failures that should surface to the caller.
    """
    pass

class ReportError(ReconXError):
    """Raised when report generation or file I/O fails."""
    pass

class StorageError(ReconXError):
    """Raised when SQLite database operations fail.

    Examples:
        - Database file cannot be created
        - Schema migration failure
        - Query error on read/write
    """
    pass

class DiscoveryError(ReconXError):
    """Raised when the host discovery phase encounters a configuration or
    socket-level failure that prevents any probe from being sent."""
    pass

class OrchestrationError(ReconXError):
    """Raised when the multi-host orchestrator encounters a fatal scheduling
    or configuration error (distinct from per-host scan failures, which are
    captured inside ScanResult.errors)."""
    pass
