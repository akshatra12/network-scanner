"""
recon/core/os_detect.py — Passive OS Detection Engine

Identifies the operating system of a scanned host using only
passive, non-privileged techniques — no raw sockets, no admin rights,
no ICMP crafting required.

Detection signals (in order of reliability):
  1. Banner strings   — service banners often contain OS name/version
  2. Hostname pattern — Windows auto-names: LAPTOP-XXXXXXXX, DESKTOP-XXXXXXXX
  3. TTL analysis     — ping TTL reveals OS family (Windows=128, Linux=64)
  4. Port profile     — open ports characteristic of specific OS families

Output: OsInfo dataclass with os_name, confidence score (0-100), and evidence list.

Usage:
    from recon.core.os_detect import detect_os
    os_info = detect_os(host="192.168.0.112", open_ports=[3306],
                        banners={3306: "Host 'LAPTOP-7ETOL9FM' is not allowed..."})
    print(os_info.os_name)       # "Windows"
    print(os_info.os_version)    # "Windows 10/11"
    print(os_info.confidence)    # 90
"""

from __future__ import annotations

import platform
import re
import subprocess
from dataclasses import dataclass, field
from typing import Dict, List, Optional


# ─────────────────────────────────────────────────────────────────────────────
# OsInfo dataclass
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class OsInfo:
    """OS detection result for a single host.

    Attributes:
        os_name:           Primary OS family: "Windows", "Linux", "macOS",
                           "Android", "iOS", "BSD", "Network Device", "Unknown"
        os_version:        More specific version string, e.g. "Ubuntu Linux",
                           "Windows 10/11", "Kali Linux".
        confidence:        Detection confidence 0–100.
                           ≥80 = high (banner/hostname), 50–79 = medium (TTL),
                           <50 = low (port-profile only).
        ttl:               Raw TTL value observed from ping (None if ping failed).
        methods_used:      Which detection methods contributed to the result.
        evidence:          Human-readable list of clues that led to the result.
    """
    os_name: str = "Unknown"
    os_version: str = "Unknown"
    confidence: int = 0
    ttl: Optional[int] = None
    methods_used: List[str] = field(default_factory=list)
    evidence: List[str] = field(default_factory=list)

    def summary(self) -> str:
        """One-line human-readable summary."""
        if self.os_name == "Unknown":
            return "OS: Unknown (insufficient data)"
        return (
            f"OS: {self.os_version}  "
            f"[confidence: {self.confidence}%]"
        )


# ─────────────────────────────────────────────────────────────────────────────
# TTL → OS mapping
# ─────────────────────────────────────────────────────────────────────────────

# Initial TTL values by OS.  Each router hop decrements TTL by 1.
# On a LAN (0–2 hops) observed TTL is very close to initial value.
_TTL_RANGES = [
    # (min_ttl, max_ttl, os_family, os_version, confidence)
    (120, 129, "Windows",       "Windows 10/11",           60),
    (108, 119, "Windows",       "Windows (older/VPN)",      50),
    (60,  70,  "Linux/Unix",    "Linux",                    60),
    (48,  59,  "Linux/Unix",    "Linux (behind NAT/hops)",  40),
    (250, 256, "Network Device","Router / Network Device",  55),
    (240, 249, "Network Device","Cisco / Network Device",   50),
    (50,  59,  "macOS",         "macOS",                    45),
]


def _ttl_to_os(ttl: int):
    """Return (os_family, os_version, confidence) for a given TTL, or None."""
    for min_t, max_t, family, version, conf in _TTL_RANGES:
        if min_t <= ttl <= max_t:
            return family, version, conf
    return None


# ─────────────────────────────────────────────────────────────────────────────
# Hostname pattern → OS
# ─────────────────────────────────────────────────────────────────────────────

_HOSTNAME_PATTERNS = [
    # (regex, os_family, os_version, confidence)
    (re.compile(r'^LAPTOP-[A-Z0-9]{8}$',  re.I), "Windows", "Windows 10/11",   90),
    (re.compile(r'^DESKTOP-[A-Z0-9]{8}$', re.I), "Windows", "Windows 10/11",   90),
    (re.compile(r'^WIN-[A-Z0-9]+$',       re.I), "Windows", "Windows Server",  85),
    (re.compile(r'^PC-[A-Z0-9]+$',        re.I), "Windows", "Windows",         70),
    (re.compile(r'ubuntu',                re.I), "Linux",   "Ubuntu Linux",    85),
    (re.compile(r'kali',                  re.I), "Linux",   "Kali Linux",      85),
    (re.compile(r'debian',                re.I), "Linux",   "Debian Linux",    85),
    (re.compile(r'fedora',                re.I), "Linux",   "Fedora Linux",    85),
    (re.compile(r'centos',                re.I), "Linux",   "CentOS Linux",    85),
    (re.compile(r'parrot',                re.I), "Linux",   "Parrot OS",       85),
    (re.compile(r'raspberrypi',           re.I), "Linux",   "Raspberry Pi OS", 85),
    (re.compile(r'android',               re.I), "Android", "Android",         80),
    (re.compile(r'iphone|ipad',           re.I), "iOS",     "Apple iOS",       80),
]


def _hostname_to_os(hostname: str):
    """Return (os_family, os_version, confidence) for a hostname, or None."""
    for pattern, family, version, conf in _HOSTNAME_PATTERNS:
        if pattern.search(hostname):
            return family, version, conf
    return None


# ─────────────────────────────────────────────────────────────────────────────
# Banner string → OS
# ─────────────────────────────────────────────────────────────────────────────

_BANNER_PATTERNS = [
    # (regex, os_family, os_version, confidence)
    (re.compile(r'LAPTOP-[A-Z0-9]{6,}',    re.I), "Windows",       "Windows 10/11",       90),
    (re.compile(r'DESKTOP-[A-Z0-9]{6,}',   re.I), "Windows",       "Windows 10/11",       90),
    (re.compile(r'Microsoft',              re.I), "Windows",       "Windows",             85),
    (re.compile(r'Windows',               re.I), "Windows",       "Windows",             90),
    (re.compile(r'OpenSSH.*Ubuntu',       re.I), "Linux",         "Ubuntu Linux",        90),
    (re.compile(r'OpenSSH.*Debian',       re.I), "Linux",         "Debian Linux",        90),
    (re.compile(r'OpenSSH.*Kali',         re.I), "Linux",         "Kali Linux",          90),
    (re.compile(r'OpenSSH.*CentOS',       re.I), "Linux",         "CentOS Linux",        90),
    (re.compile(r'Ubuntu',                re.I), "Linux",         "Ubuntu Linux",        85),
    (re.compile(r'Debian',                re.I), "Linux",         "Debian Linux",        85),
    (re.compile(r'CentOS',                re.I), "Linux",         "CentOS Linux",        85),
    (re.compile(r'Red Hat',               re.I), "Linux",         "Red Hat Linux",       85),
    (re.compile(r'Fedora',                re.I), "Linux",         "Fedora Linux",        85),
    (re.compile(r'Kali',                  re.I), "Linux",         "Kali Linux",          85),
    (re.compile(r'FreeBSD',               re.I), "BSD",           "FreeBSD",             90),
    (re.compile(r'OpenBSD',               re.I), "BSD",           "OpenBSD",             90),
    (re.compile(r'Darwin',                re.I), "macOS",         "macOS",               85),
    (re.compile(r'Android',               re.I), "Android",       "Android",             85),
    (re.compile(r'MikroTik',              re.I), "Network Device","MikroTik RouterOS",   90),
    (re.compile(r'Cisco',                 re.I), "Network Device","Cisco IOS",           85),
    (re.compile(r'OpenWrt',               re.I), "Network Device","OpenWrt (Linux)",     90),
    (re.compile(r'DD-WRT',                re.I), "Network Device","DD-WRT (Linux)",      90),
]


def _banner_to_os(banner: str):
    """Return (os_family, os_version, confidence) from a banner string, or None."""
    for pattern, family, version, conf in _BANNER_PATTERNS:
        if pattern.search(banner):
            return family, version, conf
    return None


# ─────────────────────────────────────────────────────────────────────────────
# Port profile → OS
# ─────────────────────────────────────────────────────────────────────────────

# Ports strongly associated with specific OS families
_WINDOWS_PORTS   = {135, 139, 445, 3389, 5985, 5986, 49152, 49153}
_LINUX_PORTS     = {22}
_MACOS_PORTS     = {548, 5900, 88}
_ANDROID_PORTS   = {5555}   # ADB debug
_IOS_PORTS       = {62078}
_PRINTER_PORTS   = {9100, 631}
_ROUTER_PORTS    = {23, 161, 162, 179, 520}    # Telnet, SNMP, BGP, RIP


def _ports_to_os(open_ports: List[int]):
    """Heuristic OS guess from open port profile. Returns (family, version, conf) or None."""
    port_set = set(open_ports)

    if port_set & _WINDOWS_PORTS:
        matched = sorted(port_set & _WINDOWS_PORTS)
        return "Windows", "Windows", 65, matched

    if port_set & _IOS_PORTS:
        return "iOS", "Apple iOS", 70, list(port_set & _IOS_PORTS)

    if port_set & _ANDROID_PORTS:
        return "Android", "Android (ADB enabled)", 70, list(port_set & _ANDROID_PORTS)

    if port_set & _MACOS_PORTS:
        return "macOS", "macOS", 55, list(port_set & _MACOS_PORTS)

    if port_set & _PRINTER_PORTS:
        return "Printer", "Network Printer", 60, list(port_set & _PRINTER_PORTS)

    if port_set & _ROUTER_PORTS:
        return "Network Device", "Router / Switch", 55, list(port_set & _ROUTER_PORTS)

    return None


# ─────────────────────────────────────────────────────────────────────────────
# Ping TTL helper
# ─────────────────────────────────────────────────────────────────────────────

def _ping_ttl(host: str, timeout: float = 2.0) -> Optional[int]:
    """Ping the host once and return the observed TTL, or None on failure."""
    try:
        is_windows = platform.system().lower() == "windows"
        if is_windows:
            cmd = ["ping", "-n", "1", "-w", str(int(timeout * 1000)), host]
        else:
            cmd = ["ping", "-c", "1", "-W", str(int(timeout)), host]

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout + 3,
        )
        match = re.search(r'[Tt][Tt][Ll]=(\d+)', result.stdout)
        if match:
            return int(match.group(1))
    except Exception:
        pass
    return None


# ─────────────────────────────────────────────────────────────────────────────
# Main detection function
# ─────────────────────────────────────────────────────────────────────────────

def detect_os(
    host: str,
    open_ports: Optional[List[int]] = None,
    banners: Optional[Dict[int, str]] = None,
    hostname: Optional[str] = None,
    ping_ttl: bool = True,
    timeout: float = 2.0,
) -> OsInfo:
    """Detect the OS of a remote host using passive techniques.

    Combines multiple signals: banner strings, hostname patterns, TTL,
    and open port profiles. Returns the highest-confidence result.

    Args:
        host:       IP address or hostname to analyse.
        open_ports: List of open port numbers from the scan.
        banners:    Dict of {port: banner_string} from banner grabbing.
        hostname:   Hostname observed during scanning (if any).
        ping_ttl:   Whether to ping the host to get TTL (default True).
        timeout:    Socket/ping timeout in seconds.

    Returns:
        OsInfo with the best OS guess and confidence score.
    """
    open_ports = open_ports or []
    banners    = banners or {}
    candidates: list[tuple[int, str, str, list[str]]] = []
    # Each candidate: (confidence, os_family, os_version, evidence_list)

    # ── Signal 1: Banner strings (highest confidence) ──────────────────────
    for port, banner in banners.items():
        if not banner:
            continue
        result = _banner_to_os(banner)
        if result:
            family, version, conf = result
            candidates.append((
                conf, family, version,
                [f"Banner on port {port}: '{banner[:80]}'"]
            ))

    # ── Signal 2: Hostname patterns ────────────────────────────────────────
    names_to_check = []
    if hostname:
        names_to_check.append(hostname)
    if host and not host.replace(".", "").isdigit():
        names_to_check.append(host)

    for name in names_to_check:
        result = _hostname_to_os(name)
        if result:
            family, version, conf = result
            candidates.append((
                conf, family, version,
                [f"Hostname pattern: '{name}'"]
            ))

    # ── Signal 3: TTL from ping ────────────────────────────────────────────
    ttl_value: Optional[int] = None
    if ping_ttl:
        ttl_value = _ping_ttl(host, timeout)
        if ttl_value is not None:
            result = _ttl_to_os(ttl_value)
            if result:
                family, version, conf = result
                candidates.append((
                    conf, family, version,
                    [f"TTL={ttl_value} (initial TTL ≈ {_nearest_initial_ttl(ttl_value)})"]
                ))

    # ── Signal 4: Port profile ────────────────────────────────────────────
    if open_ports:
        result = _ports_to_os(open_ports)
        if result:
            family, version, conf, matched_ports = result
            candidates.append((
                conf, family, version,
                [f"Port profile match: {matched_ports}"]
            ))

    # ── Merge candidates: pick highest confidence, aggregate evidence ──────
    if not candidates:
        return OsInfo(
            os_name="Unknown",
            os_version="Unknown",
            confidence=0,
            ttl=ttl_value,
            methods_used=["banner", "hostname", "ttl", "port-profile"],
            evidence=["Insufficient signals to determine OS"],
        )

    # Sort by confidence descending
    candidates.sort(key=lambda x: x[0], reverse=True)
    best_conf, best_family, best_version, best_evidence = candidates[0]

    # Boost confidence if multiple independent signals agree
    agreeing = [c for c in candidates if c[1] == best_family]
    if len(agreeing) >= 2:
        best_conf = min(best_conf + 10, 98)

    # Collect all evidence
    all_evidence: List[str] = []
    seen = set()
    for _, _, _, ev_list in candidates:
        for ev in ev_list:
            if ev not in seen:
                all_evidence.append(ev)
                seen.add(ev)

    methods = []
    if banners:
        methods.append("banner-analysis")
    if names_to_check:
        methods.append("hostname-pattern")
    if ping_ttl:
        methods.append("ttl-analysis")
    if open_ports:
        methods.append("port-profile")

    return OsInfo(
        os_name=best_family,
        os_version=best_version,
        confidence=best_conf,
        ttl=ttl_value,
        methods_used=methods,
        evidence=all_evidence,
    )


def _nearest_initial_ttl(observed: int) -> int:
    """Guess the initial TTL value from the observed (decremented) TTL."""
    standards = [32, 64, 128, 255]
    for s in standards:
        if observed <= s:
            return s
    return 255
