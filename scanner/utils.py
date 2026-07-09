"""
utils.py - Utility Functions Module

Contains input validation and display helpers for the Network Scanner.
Keeps all user-facing formatting in one place (separation of concerns).

Concepts:
    - Input validation: Always validate user input before using it.
      Invalid ports crash the scanner or produce misleading results.
    - Separation of concerns: Display/UI logic lives here, not in scanner.py.
"""

import time


# ─── Constants ────────────────────────────────────────────────────────────────

MIN_PORT = 1
MAX_PORT = 65535


# ─── Validation ───────────────────────────────────────────────────────────────

def validate_port(port: int) -> bool:
    """
    Check whether a port number is in the valid TCP/UDP range (1–65535).

    Port 0 is technically reserved, and ports 1–1023 are 'well-known' ports.
    All ports in the range 1–65535 are valid for scanning purposes.

    Args:
        port (int): The port number to validate.

    Returns:
        bool: True if the port is valid, False otherwise.

    Example:
        >>> validate_port(80)    # True
        >>> validate_port(0)     # False
        >>> validate_port(99999) # False
    """
    return MIN_PORT <= port <= MAX_PORT


def validate_port_range(start: int, end: int) -> bool:
    """
    Check whether a port range [start, end] is valid.

    Both ports must be individually valid AND start must be <= end.

    Args:
        start (int): The first port of the range (inclusive).
        end (int):   The last port of the range (inclusive).

    Returns:
        bool: True if both ports are valid and start <= end.

    Example:
        >>> validate_port_range(1, 1024)  # True
        >>> validate_port_range(80, 79)   # False — start > end
        >>> validate_port_range(0, 1024)  # False — port 0 is invalid
    """
    return validate_port(start) and validate_port(end) and start <= end


# ─── Display Helpers ──────────────────────────────────────────────────────────

def print_banner(host: str, ip: str, port_range: str, timeout: float) -> None:
    """
    Print a formatted header before the scan begins.

    Args:
        host     (str):   The original hostname entered by the user.
        ip       (str):   The resolved IP address.
        port_range (str): A human-readable description of the ports being scanned.
        timeout  (float): The timeout per port in seconds.
    """
    width = 55
    print("\n" + "=" * width)
    print("       NETWORK SCANNER  -  Phase 1 (Core)")
    print("=" * width)
    print(f"  Target   : {host}")
    print(f"  IP       : {ip}")
    print(f"  Ports    : {port_range}")
    print(f"  Timeout  : {timeout}s per port")
    print(f"  Started  : {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * width)
    print()


def print_open_port(port: int, elapsed: float = 0.0) -> None:
    """
    Print a single open port result in a consistent format.

    Args:
        port    (int):   The port number that is open.
        elapsed (float): Time taken to detect this port (seconds).
    """
    print(f"  [OPEN]  Port {port:<6}  ({elapsed:.3f}s)")


def print_summary(open_ports: list, elapsed_time: float) -> None:
    """
    Print a summary after all ports have been scanned.

    Args:
        open_ports  (list):  List of open port numbers.
        elapsed_time (float): Total scan duration in seconds.
    """
    width = 55
    print()
    print("=" * width)
    print("  SCAN COMPLETE")
    print("=" * width)

    if open_ports:
        print(f"  Open ports found : {len(open_ports)}")
        print(f"  Ports            : {', '.join(str(p) for p in open_ports)}")
    else:
        print("  No open ports found in the scanned range.")

    print(f"  Time elapsed     : {elapsed_time:.2f} seconds")
    print("=" * width)
    print()


def get_int_input(prompt: str) -> int:
    """
    Prompt the user for an integer input, retrying on invalid input.

    Args:
        prompt (str): The message to display to the user.

    Returns:
        int: A valid integer entered by the user.
    """
    while True:
        try:
            return int(input(prompt))
        except ValueError:
            print("  [!] Please enter a whole number.")


def get_float_input(prompt: str, default: float) -> float:
    """
    Prompt the user for a float input, using a default if they press Enter.

    Args:
        prompt  (str):   The message to display to the user.
        default (float): The value to use if the user presses Enter.

    Returns:
        float: The user's input (or the default value).
    """
    raw = input(prompt).strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        print(f"  [!] Invalid input — using default ({default}s).")
        return default
