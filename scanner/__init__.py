"""
Network Scanner - Phase 1 (Core Scanner)

A modular Python TCP port scanner.

Modules:
    scanner  - Core TCP scanning logic
    dns      - DNS hostname resolution
    utils    - Input validation and display helpers
"""

from scanner.scanner import scan_port, scan_ports
from scanner.dns import resolve_hostname
from scanner.utils import validate_port, validate_port_range

__version__ = "1.0.0"
__author__ = "Akshatra Gupta"

__all__ = [
    "scan_port",
    "scan_ports",
    "resolve_hostname",
    "validate_port",
    "validate_port_range",
]
