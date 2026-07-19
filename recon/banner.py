"""
banner.py - ReconX Banner Grabbing Module

Connects to open ports, sends a basic probe, and attempts to read the service banner.
Handles timeouts, decoding fallback, and errors gracefully.
"""

import socket
from dataclasses import dataclass
from typing import Optional

from recon.logger import get_logger
from recon.exceptions import BannerError

logger = get_logger(__name__)

@dataclass
class BannerResult:
    """Holds the result of a banner grabbing attempt."""
    raw: bytes
    decoded: Optional[str]
    service_hint: Optional[str]
    encoding: Optional[str]
    error: Optional[str]

def extract_service_hint(banner: str) -> Optional[str]:
    """
    Attempts to guess the service name from the banner text.
    
    Examples:
        "SSH-2.0-OpenSSH_9.6" -> "SSH"
        "220 FTP Server Ready" -> "FTP"
        "220 mail.example.com ESMTP Postfix" -> "SMTP"
        "HTTP/1.1 400 Bad Request" -> "HTTP"
    """
    banner_upper = banner.upper()
    if "SSH-" in banner_upper:
        return "SSH"
    if "FTP" in banner_upper:
        return "FTP"
    if "SMTP" in banner_upper or "ESMTP" in banner_upper:
        return "SMTP"
    if "HTTP/" in banner_upper:
        return "HTTP"
    if "POP3" in banner_upper:
        return "POP3"
    if "IMAP" in banner_upper:
        return "IMAP"
        
    return None

def grab_banner(host: str, port: int, timeout: float = 3.0) -> BannerResult:
    """
    Attempts to grab the banner from a service.
    
    Args:
        host: Target IP or hostname
        port: Target port
        timeout: Connection and read timeout in seconds
        
    Returns:
        BannerResult: The captured banner and any derived metadata
    """
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_socket.settimeout(timeout)
    
    raw_data = b""
    error_msg = None
    
    try:
        # Try to connect
        result = client_socket.connect_ex((host, port))
        if result != 0:
            raise BannerError("Connection refused or timed out")
            
        # First, try to receive any greeting banner the server sends immediately (e.g. SSH, FTP)
        try:
            raw_data = client_socket.recv(1024)
        except socket.timeout:
            pass # No greeting sent
            
        # If we got nothing, send a probe (\r\n) to try and elicit a response (e.g. HTTP)
        if not raw_data:
            try:
                client_socket.sendall(b"\r\n\r\n")
                raw_data = client_socket.recv(1024)
            except (socket.timeout, socket.error):
                pass
                
    except BannerError as e:
        error_msg = str(e)
    except Exception as e:
        error_msg = f"Unexpected error: {e}"
    finally:
        client_socket.close()
        
    if not raw_data:
        if not error_msg:
            error_msg = "No banner received"
        return BannerResult(b"", None, None, None, error_msg)
        
    # Attempt decoding
    decoded = None
    encoding_used = None
    
    try:
        decoded = raw_data.decode("utf-8").strip()
        encoding_used = "utf-8"
    except UnicodeDecodeError:
        try:
            decoded = raw_data.decode("latin-1").strip()
            encoding_used = "latin-1"
        except Exception:
            # Fallback: ignore errors
            decoded = raw_data.decode("utf-8", errors="ignore").strip()
            encoding_used = "utf-8 (ignore errors)"
            
    # Extract hint
    hint = extract_service_hint(decoded) if decoded else None
    
    return BannerResult(
        raw=raw_data,
        decoded=decoded,
        service_hint=hint,
        encoding=encoding_used,
        error=None
    )
