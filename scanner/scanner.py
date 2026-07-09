import socket
import time

from scanner.utils import validate_port


def scan_port(host: str, port: int, timeout: float = 5.0) -> bool:
    """
    Scan a single TCP port on the given host.

    This function attempts a TCP connection to (host, port) using connect_ex(),
    which returns 0 if the connection succeeds (port is OPEN) or a non-zero OS
    error code if the connection is refused or times out (port is CLOSED/FILTERED).

    The socket is always closed in the finally block — this is critical!
    Without try-finally, if an exception occurs between socket creation and
    socket.close(), the file descriptor would leak. Over many scans this
    would exhaust OS resources.

    connect_ex() vs connect():
        - connect()    raises an OSError exception on failure
        - connect_ex() returns an integer error code (0 = success)
    We use connect_ex() so we can handle open and closed ports without
    try-except on every port.

    Timeouts: A firewalled port does not send a RST packet; the OS waits
    indefinitely. timeout= limits how long we wait per port.

    TCP Three-Way Handshake (when port is OPEN):
        Client --> SYN
        Server <-- SYN-ACK
        Client --> ACK
        connect_ex() returns 0 after this completes.

    Args:
        host    (str):   Target IP address or hostname. Should be pre-resolved.
        port    (int):   Port number to scan (1-65535).
        timeout (float): Seconds to wait for a connection. Default: 5.0.

    Returns:
        bool: True if the port is open, False if closed, filtered, or errored.

    Raises:
        ValueError: If port is outside the valid range (1-65535).
    """
    if not validate_port(port):
        raise ValueError(f"Invalid port: {port}. Must be between 1 and 65535.")

    # AF_INET  = IPv4 address family
    # SOCK_STREAM = TCP (as opposed to SOCK_DGRAM for UDP)
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    try:
        client_socket.settimeout(timeout)
        result = client_socket.connect_ex((host, port))
        return result == 0

    except socket.error:
        return False

    finally:
        # This ALWAYS runs — socket is closed whether or not an exception occurred
        client_socket.close()


def scan_ports(host: str, ports, timeout: float = 5.0) -> list:
    """
    Scan multiple TCP ports on the given host sequentially.

    Iterates over each port in the provided list or range, calling scan_port()
    for each. Only open ports are collected and returned.

    Args:
        host    (str):        Target IP address or hostname.
        ports   (range|list): Ports to scan. Example: range(1, 1025) or [22, 80, 443]
        timeout (float):      Per-port timeout in seconds. Default: 5.0.

    Returns:
        list: A sorted list of open port numbers. Empty list if none are open.
    """
    open_ports = []
    ports = list(ports)
    total = len(ports)

    for i, port in enumerate(ports, start=1):
        print(f"  Scanning port {port:<6} ({i}/{total}) ...", end="\r")

        start_time = time.time()
        is_open = scan_port(host, port, timeout)
        elapsed = time.time() - start_time

        if is_open:
            print(" " * 60, end="\r")
            from scanner.utils import print_open_port
            print_open_port(port, elapsed)
            open_ports.append(port)

    print(" " * 60, end="\r")
    return sorted(open_ports)
