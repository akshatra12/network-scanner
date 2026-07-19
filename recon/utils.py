"""
utils.py - ReconX Utility Functions

Shared helpers for IP validation, port parsing, and formatting.
"""

import socket
from typing import List

def is_valid_ip(host: str) -> bool:
    """Checks if a string is a valid IPv4 address."""
    try:
        socket.inet_aton(host)
        # inet_aton can sometimes accept weird formats like "1", so we check for 4 octets
        return len(host.split('.')) == 4
    except socket.error:
        return False

def is_hostname(host: str) -> bool:
    """Checks if a string looks like a hostname rather than an IP."""
    return not is_valid_ip(host)

def parse_port_arg(spec: str) -> List[int]:
    """
    Parses a port specification string into a list of integers.
    
    Examples:
        "80" -> [80]
        "80,443" -> [80, 443]
        "20-25" -> [20, 21, 22, 23, 24, 25]
        "80,443,8080-8081" -> [80, 443, 8080, 8081]
    """
    ports = set()
    parts = spec.split(',')
    
    for part in parts:
        part = part.strip()
        if not part:
            continue
            
        if '-' in part:
            try:
                start_str, end_str = part.split('-', 1)
                start = int(start_str)
                end = int(end_str)
                if 1 <= start <= end <= 65535:
                    for p in range(start, end + 1):
                        ports.add(p)
            except ValueError:
                pass # Ignore malformed ranges
        else:
            try:
                p = int(part)
                if 1 <= p <= 65535:
                    ports.add(p)
            except ValueError:
                pass # Ignore malformed numbers
                
    return sorted(list(ports))

def elapsed_str(seconds: float) -> str:
    """Formats a float in seconds to a human-readable string."""
    if seconds < 1:
        return f"{seconds * 1000:.1f}ms"
    elif seconds < 60:
        return f"{seconds:.2f}s"
    else:
        mins = int(seconds // 60)
        secs = seconds % 60
        return f"{mins}m {secs:.1f}s"
