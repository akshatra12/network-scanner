import socket


def scan_port(host, port):
    # Create a TCP socket using IPv4
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    # BUG FIX 1: Use try-finally so the socket is ALWAYS closed,
    # even if an exception occurs. Without this, client_socket.close()
    # would never be reached (it was placed after the return statements).
    try:
        client_socket.settimeout(5)

        # BUG FIX 2: Print BEFORE scanning, not after connect_ex() already ran.
        print(f"\nScanning Target..... {host}:{port}")

        result = client_socket.connect_ex((host, port))

        if result == 0:
            return True
        else:
            return False

    finally:
        # This ALWAYS runs — whether result was 0 or not, or an error occurred.
        client_socket.close()


# BUG FIX 3: Guard with if __name__ == "__main__" so this code only runs
# when you execute this file directly, not when it's imported elsewhere.
if __name__ == "__main__":
    host = input("Enter Target Host : ")
    port = int(input("Enter Port       : "))

    status = scan_port(host, port)

    # BUG FIX 4: Print a meaningful result instead of just True/False
    print()
    if status:
        print(f"  Port {port} is OPEN")
    else:
        print(f"  Port {port} is CLOSED")
    print()