"""
recon/core/targets.py — ReconX Phase 3 Target Parser

Parses, validates, normalises, and deduplicates scan targets.

Supported input formats
-----------------------
  hostname   : example.com, localhost
  IPv4       : 192.168.1.1
  IPv4 CIDR  : 192.168.1.0/24

Safety limits
-------------
CIDR expansion is capped at MAX_CIDR_HOSTS (default 256, i.e. a /24).
Larger networks are rejected unless the caller explicitly raises the limit
or passes force_large=True.

Usage example
-------------
    from recon.core.targets import parse_targets

    targets = parse_targets(["example.com", "192.168.1.0/24"])
    for t in targets:
        print(t.host)
"""

from __future__ import annotations

import ipaddress
import re
import socket
from typing import List, Optional, Set

from recon.core.models import Target, TargetType
from recon.exceptions import TargetValidationError

# Default maximum number of hosts expanded from a CIDR range.
# Raising this limit requires an explicit caller decision.
MAX_CIDR_HOSTS: int = 256

# Simple hostname pattern (RFC 1123)
_HOSTNAME_RE = re.compile(
    r"^(?:[a-zA-Z0-9]"        # first char
    r"(?:[a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?"  # middle
    r"\.)+"                    # label separator
    r"[a-zA-Z]{2,}$"          # TLD
)

# Also allow "localhost" and single-label names for lab use
_SINGLE_LABEL_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9\-]{0,62}$")


def _is_valid_ipv4(text: str) -> bool:
    """Returns True if *text* is a valid dotted-decimal IPv4 address."""
    try:
        ipaddress.IPv4Address(text)
        return True
    except ipaddress.AddressValueError:
        return False


def _is_valid_hostname(text: str) -> bool:
    """Returns True if *text* looks like a DNS hostname (not an IP, not CIDR)."""
    if len(text) > 253:
        return False
    # Accept multi-label hostnames and single-label names (e.g. "localhost")
    return bool(_HOSTNAME_RE.match(text)) or bool(_SINGLE_LABEL_RE.match(text))


def _is_cidr(text: str) -> bool:
    """Returns True if *text* contains a CIDR prefix notation."""
    return "/" in text


def _parse_single_target(raw: str, max_cidr_hosts: int) -> List[Target]:
    """Parse a single raw target string into one or more Target objects.

    Args:
        raw:           The raw input string (stripped).
        max_cidr_hosts: Maximum number of hosts to expand from a CIDR.

    Returns:
        List of Target objects (always at least one for non-CIDR inputs,
        potentially many for CIDR inputs).

    Raises:
        TargetValidationError: If the input cannot be parsed or is unsafe.
    """
    if not raw:
        raise TargetValidationError("Target string cannot be empty.")

    # ── CIDR ─────────────────────────────────────────────────────────────────
    if _is_cidr(raw):
        try:
            network = ipaddress.IPv4Network(raw, strict=False)
        except ValueError as exc:
            raise TargetValidationError(
                f"Invalid CIDR notation '{raw}': {exc}"
            ) from exc

        host_count = network.num_addresses
        # Subtract network and broadcast addresses for usable hosts
        usable = max(host_count - 2, 1)  # /32 and /31 have 1 usable

        if usable > max_cidr_hosts:
            raise TargetValidationError(
                f"CIDR '{raw}' would expand to {usable} hosts, "
                f"exceeding the safety limit of {max_cidr_hosts}. "
                f"Use a smaller prefix (e.g. /24) or increase MAX_CIDR_HOSTS."
            )

        targets: List[Target] = []
        # For /32, only the single host
        if network.prefixlen == 32:
            ip_str = str(network.network_address)
            targets.append(Target(
                raw=raw,
                host=ip_str,
                target_type=TargetType.CIDR,
                ip=ip_str,
                cidr=raw,
            ))
        else:
            # hosts() yields all usable addresses (excludes network + broadcast)
            for ip in network.hosts():
                ip_str = str(ip)
                targets.append(Target(
                    raw=raw,
                    host=ip_str,
                    target_type=TargetType.CIDR,
                    ip=ip_str,
                    cidr=str(network),
                ))
        return targets

    # ── IPv4 ──────────────────────────────────────────────────────────────────
    if _is_valid_ipv4(raw):
        return [Target(
            raw=raw,
            host=raw,
            target_type=TargetType.IPV4,
            ip=raw,
        )]

    # ── Hostname ──────────────────────────────────────────────────────────────
    if _is_valid_hostname(raw):
        return [Target(
            raw=raw,
            host=raw,
            target_type=TargetType.HOSTNAME,
        )]

    raise TargetValidationError(
        f"'{raw}' is not a valid hostname, IPv4 address, or CIDR notation."
    )


def parse_targets(
    raw_inputs: List[str],
    max_cidr_hosts: int = MAX_CIDR_HOSTS,
) -> List[Target]:
    """Parse a list of raw target strings into deduplicated Target objects.

    Processes each input, expands CIDRs into individual hosts, deduplicates
    by host string, and returns a sorted list.

    Args:
        raw_inputs:     List of raw target strings from the user or CLI.
        max_cidr_hosts: Maximum number of hosts to expand from any single CIDR.
                        Defaults to MAX_CIDR_HOSTS (256).

    Returns:
        Sorted list of unique Target objects.

    Raises:
        TargetValidationError: If any input is invalid or exceeds safety limits.
        ValueError:            If raw_inputs is empty.
    """
    if not raw_inputs:
        raise ValueError("At least one target must be provided.")

    seen: Set[str] = set()
    results: List[Target] = []

    for raw in raw_inputs:
        stripped = raw.strip()
        if not stripped:
            continue

        parsed = _parse_single_target(stripped, max_cidr_hosts)
        for target in parsed:
            # Deduplicate by host string
            if target.host not in seen:
                seen.add(target.host)
                results.append(target)

    if not results:
        raise TargetValidationError("No valid targets found after parsing.")

    # Sort by host (lexicographic for hostnames, works for IPs too)
    results.sort(key=lambda t: t.host)
    return results


def resolve_target(target: Target, timeout: float = 5.0) -> Target:
    """Resolve a hostname target to an IPv4 address.

    For IPv4 and CIDR-expanded targets the ip field is already set;
    this function is a no-op for those. For HOSTNAME targets, attempts
    DNS resolution and returns a new Target with the ip field populated.

    Args:
        target:  Target to resolve (hostname type).
        timeout: Socket resolution timeout (not directly settable via stdlib,
                 but the parameter is kept for interface consistency).

    Returns:
        Target with ip field set.

    Raises:
        TargetValidationError: If resolution fails.
    """
    if target.ip is not None:
        return target

    try:
        ip = socket.gethostbyname(target.host)
    except socket.gaierror as exc:
        from recon.exceptions import ResolutionError
        raise ResolutionError(
            f"Could not resolve '{target.host}': {exc}"
        ) from exc

    # Return a new Target with the ip field set
    return Target(
        raw=target.raw,
        host=target.host,
        target_type=target.target_type,
        ip=ip,
        cidr=target.cidr,
    )
