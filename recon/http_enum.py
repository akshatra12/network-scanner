"""
http_enum.py - ReconX HTTP Enumeration Module

Collects status codes, headers, titles, cookies, and detects server technologies.
"""

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any

import requests

from recon.config import AppConfig
from recon.logger import get_logger
from recon.exceptions import HttpEnumError

logger = get_logger(__name__)

@dataclass
class CookieInfo:
    """Holds information about a single cookie (without the value)."""
    name: str
    secure: bool
    httponly: bool
    samesite: Optional[str]

@dataclass
class HttpResult:
    """Holds the result of HTTP enumeration."""
    url: str
    status_code: Optional[int] = None
    server: Optional[str] = None
    title: Optional[str] = None
    headers: Dict[str, str] = field(default_factory=dict)
    cookies: List[CookieInfo] = field(default_factory=list)
    technologies: List[str] = field(default_factory=list)
    redirect_chain: List[str] = field(default_factory=list)
    error: Optional[str] = None

def extract_title(html: str) -> Optional[str]:
    """Extracts the <title> tag content from HTML."""
    match = re.search(r"<title[^>]*>([^<]+)</title>", html, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return None

def detect_technologies(headers: requests.structures.CaseInsensitiveDict) -> List[str]:
    """
    Attempts to identify frameworks or technologies based on headers.
    """
    techs = set()
    
    # Check Server header
    server = headers.get("Server", "").lower()
    if "apache" in server:
        techs.add("Apache")
    if "nginx" in server:
        techs.add("Nginx")
    if "iis" in server or "microsoft" in server:
        techs.add("Microsoft-IIS")
    if "caddy" in server:
        techs.add("Caddy")
        
    # Check X-Powered-By
    powered_by = headers.get("X-Powered-By", "").lower()
    if "php" in powered_by:
        techs.add("PHP")
    if "asp.net" in powered_by:
        techs.add("ASP.NET")
    if "express" in powered_by:
        techs.add("Express")
        
    # Check Cookies for common session IDs
    cookies = headers.get("Set-Cookie", "").lower()
    if "phpsessid" in cookies:
        techs.add("PHP")
    if "jsessionid" in cookies:
        techs.add("Java/J2EE")
    if "aspsessionid" in cookies:
        techs.add("ASP")
        
    return sorted(list(techs))

def extract_cookie_info(cookie_jar) -> List[CookieInfo]:
    """Extracts metadata from a requests cookie jar without saving values."""
    info = []
    for c in cookie_jar:
        # requests.Cookie object
        # Note: requests doesn't always easily expose SameSite/HttpOnly if they were
        # malformed, but we can check the _rest dict for extension attributes
        secure = c.secure
        # _rest is a dict of the unparsed cookie attributes
        rest = getattr(c, "_rest", {})
        httponly = "httponly" in [k.lower() for k in rest.keys()]
        
        # SameSite check
        samesite = None
        for k, v in rest.items():
            if k.lower() == "samesite":
                samesite = v
                break
                
        info.append(CookieInfo(
            name=c.name,
            secure=secure,
            httponly=httponly,
            samesite=samesite
        ))
    return info

def enumerate_http(
    host: str, 
    port: int, 
    session: requests.Session, 
    config: AppConfig,
    is_https: bool = False
) -> HttpResult:
    """
    Enumerates an HTTP/HTTPS service.
    
    Args:
        host: Target hostname or IP
        port: Target port
        session: Configured requests.Session (with proxies if applicable)
        config: AppConfig containing timeout, user-agent, etc.
        is_https: True if connecting via HTTPS
        
    Returns:
        HttpResult containing the gathered metadata
    """
    scheme = "https" if is_https else "http"
    url = f"{scheme}://{host}:{port}"
    result = HttpResult(url=url)
    
    headers = {
        "User-Agent": config.user_agent
    }
    
    try:
        # We use GET to retrieve the title, but we could use HEAD to save bandwidth.
        # However, HEAD doesn't give us the HTML body.
        response = session.get(
            url, 
            headers=headers, 
            timeout=config.timeout, 
            allow_redirects=config.follow_redirects,
            verify=False # We handle SSL cert inspection separately, ignore validation here
        )
        
        result.status_code = response.status_code
        
        # Store redirect chain
        if response.history:
            for resp in response.history:
                result.redirect_chain.append(f"{resp.status_code} {resp.url}")
            result.redirect_chain.append(f"{response.status_code} {response.url}")
            
        # Store specific response headers
        headers_to_collect = [
            "Server", "Content-Type", "Content-Length", "Cache-Control", 
            "Location", "Set-Cookie", "Referrer-Policy", "Strict-Transport-Security",
            "Content-Security-Policy", "X-Frame-Options", "X-Content-Type-Options",
            "X-Powered-By"
        ]
        
        for h in headers_to_collect:
            # Case-insensitive lookup
            if h in response.headers:
                result.headers[h] = response.headers[h]
                
        result.server = result.headers.get("Server")
        result.title = extract_title(response.text)
        result.technologies = detect_technologies(response.headers)
        result.cookies = extract_cookie_info(response.cookies)
        
    except requests.exceptions.Timeout:
        result.error = "HTTP request timed out"
    except requests.exceptions.ConnectionError:
        result.error = "HTTP connection failed"
    except Exception as e:
        result.error = f"HTTP enumeration error: {e}"
        logger.debug(f"HTTP enum error for {url}: {e}")
        
    return result
