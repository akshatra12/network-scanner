"""
recon/core/models.py — ReconX Phase 3 Central Data Models

Defines the typed dataclass hierarchy used across all Phase 3 modules.
All scanning, enumeration, storage, and reporting code should consume
these models rather than passing loose dicts between modules.

Design principles
-----------------
- All models are immutable-friendly dataclasses (no mutable defaults via field()).
- Models are JSON-serialisable via dataclasses.asdict().
- The hierarchy mirrors the scan pipeline:
    Target → ScanResult → PortResult → ServiceInfo / HttpInfo / DnsInfo / TlsInfo
- ScanSummary aggregates multiple ScanResult instances for multi-host reporting.
- ComparisonResult captures the diff between two scans.

Backward compatibility
----------------------
ReportData (in reports.py) remains for Phase 2 code. A ScanResult can be
converted to a ReportData via the adapter function in reports.py.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING, Any, Dict, List, Optional

if TYPE_CHECKING:
    from recon.core.os_detect import OsInfo


# ──────────────────────────────────────────────────────────────────────────────
# Enumerations
# ──────────────────────────────────────────────────────────────────────────────

class TargetType(str, Enum):
    """Classification of how the target was specified."""
    HOSTNAME = "hostname"
    IPV4 = "ipv4"
    CIDR = "cidr"


class PortState(str, Enum):
    """Observed TCP port state."""
    OPEN = "open"
    CLOSED = "closed"
    FILTERED = "filtered"    # No response within timeout
    ERROR = "error"          # Socket error, not a clean refused


class HostState(str, Enum):
    """Result of host discovery probe."""
    ALIVE = "alive"
    UNREACHABLE = "unreachable"
    UNKNOWN = "unknown"      # No response — could be firewall or truly down


class ScanStatus(str, Enum):
    """Overall status of a completed ScanResult."""
    SUCCESS = "success"
    PARTIAL = "partial"      # Some errors but results obtained
    FAILED = "failed"        # Could not scan (e.g., resolution failure)


# ──────────────────────────────────────────────────────────────────────────────
# Target
# ──────────────────────────────────────────────────────────────────────────────

@dataclass
class Target:
    """A single validated and normalised scan target.

    Attributes:
        raw:         Original user-supplied string (e.g. "example.com", "192.168.1.0/24").
        host:        Hostname or IP string to use for scanning.
        ip:          Resolved IPv4 address (populated after DNS resolution).
        target_type: Whether this is a hostname, single IPv4, or CIDR expansion.
        cidr:        Original CIDR notation (only when target_type == CIDR).
    """
    raw: str
    host: str
    target_type: TargetType
    ip: Optional[str] = None
    cidr: Optional[str] = None

    def display_name(self) -> str:
        """Returns a human-readable label for logs and reports."""
        if self.target_type == TargetType.CIDR:
            return f"{self.host} ({self.cidr})"
        return self.host


# ──────────────────────────────────────────────────────────────────────────────
# Per-port enumeration results
# ──────────────────────────────────────────────────────────────────────────────

@dataclass
class ServiceInfo:
    """Identified service on an open port.

    Attributes:
        name:       Human-readable service name (e.g. "SSH", "HTTP", "Unknown").
        version:    Version string extracted from banner, if available.
        confidence: "banner" (from banner grab) or "port" (from port-number lookup).
    """
    name: str = "Unknown"
    version: Optional[str] = None
    confidence: str = "port"   # "banner" | "port"


@dataclass
class HttpInfo:
    """HTTP/HTTPS enumeration results for a single port.

    Fields mirror HttpResult from recon/http_enum.py but are typed as a
    dedicated model so the rest of the framework does not import from reports.
    """
    url: str = ""
    status_code: Optional[int] = None
    server: Optional[str] = None
    title: Optional[str] = None
    headers: Dict[str, str] = field(default_factory=dict)
    technologies: List[str] = field(default_factory=list)
    redirect_chain: List[str] = field(default_factory=list)
    # Cookie names only — never cookie values
    cookie_names: List[str] = field(default_factory=list)
    error: Optional[str] = None

    # Classification metadata
    observed: bool = True   # True = directly measured
    # (inferred fields would be annotated separately in reports)


@dataclass
class DnsInfo:
    """DNS enumeration results for a single hostname.

    Fields mirror DnsResult from recon/dns_enum.py.
    """
    hostname: str = ""
    a: List[str] = field(default_factory=list)
    aaaa: List[str] = field(default_factory=list)
    mx: List[str] = field(default_factory=list)
    ns: List[str] = field(default_factory=list)
    txt: List[str] = field(default_factory=list)
    cname: List[str] = field(default_factory=list)
    ptr: List[str] = field(default_factory=list)
    error: Optional[str] = None


@dataclass
class TlsInfo:
    """SSL/TLS certificate inspection results for a single port.

    Fields mirror SslResult from recon/ssl_enum.py.
    """
    subject: Dict[str, str] = field(default_factory=dict)
    issuer: Dict[str, str] = field(default_factory=dict)
    common_name: Optional[str] = None
    sans: List[str] = field(default_factory=list)
    not_before: Optional[str] = None
    not_after: Optional[str] = None
    days_remaining: Optional[int] = None
    expired: bool = False
    expiry_warning: bool = False
    tls_version: Optional[str] = None
    cipher: Optional[str] = None
    error: Optional[str] = None


@dataclass
class PortResult:
    """Result for a single scanned port.

    Attributes:
        port:          Port number (1–65535).
        protocol:      Transport protocol (always "tcp" for now).
        state:         Observed port state (OPEN / CLOSED / FILTERED / ERROR).
        service:       Identified service (name, version, confidence).
        banner:        Raw decoded banner string, if grabbed.
        response_time: Seconds taken for the TCP handshake to complete.
        http:          HTTP enumeration results (populated for HTTP/HTTPS ports).
        tls:           TLS enumeration results (populated for HTTPS ports).
        error:         Error message if scanning/enumeration partially failed.
    """
    port: int
    protocol: str = "tcp"
    state: PortState = PortState.OPEN
    service: ServiceInfo = field(default_factory=ServiceInfo)
    banner: Optional[str] = None
    response_time: Optional[float] = None
    http: Optional[HttpInfo] = None
    tls: Optional[TlsInfo] = None
    error: Optional[str] = None


# ──────────────────────────────────────────────────────────────────────────────
# Per-host result
# ──────────────────────────────────────────────────────────────────────────────

@dataclass
class ScanResult:
    """Complete scan result for a single host.

    Attributes:
        scan_id:       Unique identifier (UUID4 string) assigned at creation.
        target:        The Target this result belongs to.
        resolved_ip:   IPv4 address used during scanning.
        hostname:      Hostname (may equal resolved_ip for bare-IP targets).
        started_at:    ISO-8601 UTC timestamp when scanning began.
        finished_at:   ISO-8601 UTC timestamp when scanning completed.
        duration:      Total scan duration in seconds.
        profile:       Profile name used (quick/normal/full/custom).
        status:        Overall scan status.
        ports_scanned: Total number of ports probed.
        open_ports:    List of PortResult for open ports only.
        dns:           DNS enumeration results (hostname targets only).
        host_state:    Result of host discovery probe.
        errors:        List of non-fatal error messages recorded during the scan.
    """
    target: Target
    resolved_ip: str = ""
    hostname: str = ""
    started_at: str = ""
    finished_at: str = ""
    duration: float = 0.0
    profile: str = "custom"
    status: ScanStatus = ScanStatus.SUCCESS
    ports_scanned: int = 0
    open_ports: List[PortResult] = field(default_factory=list)
    dns: Optional[DnsInfo] = None
    host_state: HostState = HostState.UNKNOWN
    errors: List[str] = field(default_factory=list)
    scan_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    # Performance counters
    timeout_count: int = 0
    successful_connections: int = 0

    # OS detection (populated when --os flag is used)
    os_info: Optional[Any] = None   # OsInfo — Any to avoid circular import

    def open_port_numbers(self) -> List[int]:
        """Convenience: returns sorted list of open port numbers."""
        return sorted(p.port for p in self.open_ports)

    def get_port(self, port_number: int) -> Optional[PortResult]:
        """Looks up a PortResult by port number."""
        for p in self.open_ports:
            if p.port == port_number:
                return p
        return None


# ──────────────────────────────────────────────────────────────────────────────
# Multi-host aggregation
# ──────────────────────────────────────────────────────────────────────────────

@dataclass
class ScanMetrics:
    """Performance metrics for a completed scan run.

    Attributes:
        total_duration:        Wall-clock seconds for the entire run.
        hosts_processed:       Number of hosts that were scanned.
        hosts_alive:           Hosts that passed discovery.
        hosts_unreachable:     Hosts that failed discovery.
        ports_attempted:       Total port probes sent.
        successful_connections: TCP connections that succeeded.
        timeout_count:         Ports that timed out.
        enumeration_duration:  Total seconds spent in enumeration modules.
        avg_port_response_ms:  Average response time in milliseconds (open ports).
    """
    total_duration: float = 0.0
    hosts_processed: int = 0
    hosts_alive: int = 0
    hosts_unreachable: int = 0
    ports_attempted: int = 0
    successful_connections: int = 0
    timeout_count: int = 0
    enumeration_duration: float = 0.0
    avg_port_response_ms: Optional[float] = None


@dataclass
class ScanSummary:
    """Aggregated result across multiple hosts.

    Attributes:
        summary_id:  Unique identifier for this multi-host run.
        results:     Per-host ScanResult list.
        metrics:     Aggregate performance metrics.
        profile:     Profile used for the run.
        started_at:  ISO-8601 UTC start timestamp.
        finished_at: ISO-8601 UTC end timestamp.
        errors:      Fatal errors that prevented scheduling (not per-host errors).
    """
    results: List[ScanResult] = field(default_factory=list)
    metrics: ScanMetrics = field(default_factory=ScanMetrics)
    profile: str = "custom"
    started_at: str = ""
    finished_at: str = ""
    errors: List[str] = field(default_factory=list)
    summary_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def total_open_ports(self) -> int:
        """Sum of open ports across all hosts."""
        return sum(len(r.open_ports) for r in self.results)

    def successful_hosts(self) -> List[ScanResult]:
        """Returns hosts with status SUCCESS or PARTIAL."""
        return [r for r in self.results
                if r.status in (ScanStatus.SUCCESS, ScanStatus.PARTIAL)]


# ──────────────────────────────────────────────────────────────────────────────
# Scan comparison
# ──────────────────────────────────────────────────────────────────────────────

@dataclass
class PortChange:
    """Describes a single port that appeared, disappeared, or remained in two scans."""
    port: int
    protocol: str
    service_name: str
    change: str   # "new" | "removed" | "unchanged"


@dataclass
class ComparisonResult:
    """Result of comparing two stored scans for the same target.

    Attributes:
        scan_a_id:   ID of the earlier (baseline) scan.
        scan_b_id:   ID of the later scan.
        target:      Target hostname or IP being compared.
        new_ports:   Ports open in scan_b but not in scan_a.
        removed_ports: Ports open in scan_a but not in scan_b.
        unchanged_ports: Ports open in both scans.
        compared_at: ISO-8601 UTC timestamp of comparison.
    """
    scan_a_id: str
    scan_b_id: str
    target: str
    new_ports: List[PortChange] = field(default_factory=list)
    removed_ports: List[PortChange] = field(default_factory=list)
    unchanged_ports: List[PortChange] = field(default_factory=list)
    compared_at: str = ""

    def has_changes(self) -> bool:
        """Returns True if any ports were added or removed."""
        return bool(self.new_ports or self.removed_ports)

    def summary_line(self) -> str:
        """Returns a one-line summary string."""
        return (
            f"NEW={len(self.new_ports)}  "
            f"REMOVED={len(self.removed_ports)}  "
            f"UNCHANGED={len(self.unchanged_ports)}"
        )
