"""
dns.py - DNS Resolution Module

Converts hostnames (e.g. 'scanme.nmap.org') into IPv4 addresses
using Python's standard socket library.

Concepts:
    - DNS (Domain Name System): Translates human-readable hostnames into
      IP addresses that computers use to communicate.
    - socket.gethostbyname(): Queries the OS DNS resolver to perform
      the lookup. Returns an IPv4 address as a string.
"""

import socket


def resolve_hostname(host: str) -> str:
    """
    Resolve a hostname to its IPv4 address.

    If the host is already an IP address, it is returned unchanged.
    If the hostname cannot be resolved, a clear error is raised.

    Args:
        host (str): The target hostname or IP address.
                    Examples: 'scanme.nmap.org', 'localhost', '192.168.1.1'

    Returns:
        str: The resolved IPv4 address as a string (e.g. '45.33.32.156').


    Raises:
        ValueError: If the hostname cannot be resolved via DNS.

    Example:
        >>> ip = resolve_hostname('localhost')
        >>> print(ip)  # '127.0.0.1'
    """
    # Strip leading/trailing whitespace to be safe
    host = host.strip()

    if not host:
        raise ValueError("Host cannot be empty.")

    try:
        # socket.gethostbyname() performs a DNS lookup.
        # If `host` is already an IP, it is returned as-is.
        ip_address = socket.gethostbyname(host)
        return ip_address

    except socket.gaierror:
        # gaierror = "getaddrinfo error" - raised when DNS lookup fails
        raise ValueError(
            f"Could not resolve hostname '{host}'.\n"
            "Please check that:\n"
            "  1. The hostname is spelled correctly.\n"
            "  2. You have an active internet/network connection.\n"
            "  3. The target host exists."
        )
