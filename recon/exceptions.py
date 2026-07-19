"""
exceptions.py - ReconX Exception Hierarchy

Defines custom exceptions for the ReconX framework. This allows callers
to handle specific errors without catching a generic Exception.
"""

class ReconXError(Exception):
    """Base exception for all ReconX errors."""
    pass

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

class ProxyError(ReconXError):
    """Raised when proxy parsing or connection fails."""
    pass
