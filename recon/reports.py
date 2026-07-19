"""
reports.py - ReconX Reporting Engine

Handles the generation of scan reports in four formats:

  - Console  : Rich, colour-coded terminal output via colorama
  - JSON     : Machine-readable structured output (full dataclass dump)
  - CSV      : Spreadsheet-compatible summary (one row per port)
  - HTML     : Professional, dark-themed report with summary cards and tables

Design Principles
-----------------
- Each format function is independent and idempotent.
- No format function mutates the ReportData object.
- File I/O errors are logged and re-raised so callers can handle them.
- The JSON encoder handles bytes objects that may appear in banner raw data.
"""

import csv
import json
import os
import textwrap
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

import colorama
from colorama import Fore, Style

from recon.logger import get_logger
from recon.utils import elapsed_str

logger = get_logger(__name__)

# Initialise colorama once at import time (autoreset avoids forgetting resets)
colorama.init(autoreset=True)


# ──────────────────────────────────────────────────────────────────────────────
# Data Model
# ──────────────────────────────────────────────────────────────────────────────

@dataclass
class ReportData:
    """Consolidated data structure for an entire scan result.

    All enumeration results are stored as plain dicts (produced by
    ``dataclass.__dict__`` or ``asdict()``) so the report functions stay
    format-agnostic and JSON serialisation is straightforward.
    """

    target: str
    ip: str
    start_time: str
    duration: float
    total_ports_scanned: int
    open_ports: List[int] = field(default_factory=list)
    services: Dict[int, str] = field(default_factory=dict)
    banners: Dict[int, Any] = field(default_factory=dict)
    http_data: Dict[int, Any] = field(default_factory=dict)
    ssl_data: Dict[int, Any] = field(default_factory=dict)
    dns_data: Optional[Any] = None
    errors: List[str] = field(default_factory=list)


# ──────────────────────────────────────────────────────────────────────────────
# Console Report
# ──────────────────────────────────────────────────────────────────────────────

def console_report(data: ReportData) -> None:
    """Prints a rich, colour-coded summary to the terminal.

    Sections printed (only when data is present):
        - Scan summary (target, IP, time, duration, ports)
        - DNS records
        - Per-port services, banners, HTTP info, and SSL info
    """
    W = 65  # column width

    def _banner(title: str) -> None:
        print(f"\n{Fore.CYAN}{'═' * W}")
        print(f"{Fore.CYAN}{Style.BRIGHT}  {title}")
        print(f"{Fore.CYAN}{'═' * W}{Style.RESET_ALL}")

    def _section(title: str) -> None:
        print(f"\n{Fore.YELLOW}{'─' * 3} {title} {'─' * (W - len(title) - 5)}{Style.RESET_ALL}")

    def _kv(key: str, value: Any, indent: int = 2) -> None:
        pad = " " * indent
        print(f"{pad}{Style.BRIGHT}{key:<20}{Style.RESET_ALL}{value}")

    _banner(f"ReconX Scan Report  ·  {data.target}")

    _kv("Target IP:", data.ip)
    _kv("Scan Time:", data.start_time)
    _kv("Duration:", elapsed_str(data.duration))
    _kv(
        "Ports Scanned:",
        f"{data.total_ports_scanned} total, "
        f"{Fore.GREEN}{len(data.open_ports)} open{Style.RESET_ALL}"
    )

    # ── DNS ───────────────────────────────────────────────────────────────────
    dns = data.dns_data or {}
    if dns and not dns.get("error"):
        _section("DNS Enumeration")
        record_types = [("A", "A"), ("aaaa", "AAAA"), ("mx", "MX"),
                        ("ns", "NS"), ("txt", "TXT"), ("cname", "CNAME"),
                        ("ptr", "PTR")]
        for key, label in record_types:
            vals = dns.get(key, [])
            if vals:
                print(f"  {Style.BRIGHT}{label:<8}{Style.RESET_ALL}{', '.join(str(v) for v in vals)}")
    elif dns and dns.get("error"):
        print(f"  {Fore.RED}DNS Error: {dns['error']}{Style.RESET_ALL}")

    # ── Port / Service Results ────────────────────────────────────────────────
    if data.open_ports:
        _section(f"Discovered Services ({len(data.open_ports)} open ports)")

        for port in sorted(data.open_ports):
            service = data.services.get(port, "Unknown")
            print(
                f"\n  {Fore.GREEN}[+]{Style.RESET_ALL} "
                f"{Style.BRIGHT}Port {port}/tcp{Style.RESET_ALL}  —  "
                f"{Fore.GREEN}{service}{Style.RESET_ALL}"
            )

            # Banner
            banner = data.banners.get(port) or {}
            if banner.get("decoded"):
                snippet = banner["decoded"][:120].replace("\n", " ").replace("\r", "")
                print(f"      {Fore.MAGENTA}Banner:{Style.RESET_ALL} {snippet}")

            # HTTP info
            http = data.http_data.get(port) or {}
            if http and not http.get("error"):
                status = http.get("status_code", "?")
                server = http.get("server") or "—"
                title = http.get("title") or "—"
                print(
                    f"      {Fore.BLUE}HTTP:{Style.RESET_ALL}   "
                    f"Status={status}  Server={server}"
                )
                print(f"      {Fore.BLUE}Title:{Style.RESET_ALL}  {title}")
                techs = http.get("technologies", [])
                if techs:
                    print(f"      {Fore.BLUE}Tech:{Style.RESET_ALL}   {', '.join(techs)}")
                redir = http.get("redirect_chain", [])
                if redir:
                    print(
                        f"      {Fore.BLUE}Redirect chain:{Style.RESET_ALL} "
                        + " → ".join(redir)
                    )
            elif http and http.get("error"):
                print(f"      {Fore.RED}HTTP Error: {http['error']}{Style.RESET_ALL}")

            # SSL info
            ssl_info = data.ssl_data.get(port) or {}
            if ssl_info and not ssl_info.get("error"):
                cn = ssl_info.get("common_name") or "—"
                tls = ssl_info.get("tls_version") or "—"
                days = ssl_info.get("days_remaining")
                expired = ssl_info.get("expired", False)
                warn = ssl_info.get("expiry_warning", False)
                issuer_dict = ssl_info.get("issuer", {})
                issuer = issuer_dict.get("O") or issuer_dict.get("CN") or "—"

                days_str = (
                    f"{Fore.RED}EXPIRED{Style.RESET_ALL}" if expired
                    else f"{Fore.YELLOW}{days}d remaining{Style.RESET_ALL}" if warn
                    else f"{days}d remaining" if days is not None
                    else "—"
                )
                print(
                    f"      {Fore.CYAN}SSL/TLS:{Style.RESET_ALL} "
                    f"TLS={tls}  CN={cn}  Issuer={issuer}  {days_str}"
                )
                sans = ssl_info.get("sans", [])
                if sans:
                    print(f"      {Fore.CYAN}SANs:{Style.RESET_ALL}    {', '.join(sans[:5])}"
                          + (" ..." if len(sans) > 5 else ""))
            elif ssl_info and ssl_info.get("error"):
                print(f"      {Fore.RED}SSL Error: {ssl_info['error']}{Style.RESET_ALL}")

    else:
        print(f"\n  {Fore.RED}No open ports discovered.{Style.RESET_ALL}")

    # ── Errors ────────────────────────────────────────────────────────────────
    if data.errors:
        _section("Errors / Warnings")
        for err in data.errors:
            print(f"  {Fore.RED}[!]{Style.RESET_ALL} {err}")

    print(f"\n{Fore.CYAN}{'═' * W}{Style.RESET_ALL}\n")


# ──────────────────────────────────────────────────────────────────────────────
# JSON Report
# ──────────────────────────────────────────────────────────────────────────────

class _ReconXEncoder(json.JSONEncoder):
    """Custom JSON encoder that handles bytes objects from raw banner data."""

    def default(self, obj: Any) -> Any:
        if isinstance(obj, bytes):
            return obj.decode("utf-8", errors="replace")
        return super().default(obj)


def json_report(data: ReportData, filepath: str) -> None:
    """Serialises the full ReportData to a pretty-printed JSON file.

    Args:
        data:     The scan result to serialise.
        filepath: Destination file path (parent directories are created).

    Raises:
        OSError: If the file cannot be written.
    """
    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as fh:
        json.dump(asdict(data), fh, indent=4, cls=_ReconXEncoder)
    logger.info("JSON report saved → %s", filepath)


# ──────────────────────────────────────────────────────────────────────────────
# CSV Report
# ──────────────────────────────────────────────────────────────────────────────

_CSV_HEADERS = [
    "Port", "Service", "Banner",
    "HTTP_Status", "HTTP_Server", "HTTP_Title", "HTTP_Technologies",
    "SSL_CN", "SSL_Issuer", "SSL_Expiry", "SSL_Days_Remaining", "SSL_Expired",
]


def csv_report(data: ReportData, filepath: str) -> None:
    """Exports a per-port summary to a spreadsheet-compatible CSV file.

    Args:
        data:     The scan result to export.
        filepath: Destination file path (parent directories are created).

    Raises:
        OSError: If the file cannot be written.
    """
    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)

    with open(filepath, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(_CSV_HEADERS)

        for port in data.open_ports:
            service = data.services.get(port, "")
            banner_decoded = (data.banners.get(port) or {}).get("decoded", "")

            http = data.http_data.get(port) or {}
            http_status = http.get("status_code", "")
            http_server = http.get("server", "")
            http_title = http.get("title", "")
            http_techs = ", ".join(http.get("technologies", []))

            ssl_info = data.ssl_data.get(port) or {}
            ssl_cn = ssl_info.get("common_name", "")
            ssl_issuer_dict = ssl_info.get("issuer", {})
            ssl_issuer = ssl_issuer_dict.get("O") or ssl_issuer_dict.get("CN", "")
            ssl_expiry = ssl_info.get("not_after", "")
            ssl_days = ssl_info.get("days_remaining", "")
            ssl_expired = ssl_info.get("expired", "")

            writer.writerow([
                port, service, (banner_decoded or "")[:200],
                http_status, http_server, http_title, http_techs,
                ssl_cn, ssl_issuer, ssl_expiry, ssl_days, ssl_expired,
            ])

    logger.info("CSV report saved → %s", filepath)


# ──────────────────────────────────────────────────────────────────────────────
# HTML Report
# ──────────────────────────────────────────────────────────────────────────────

def _esc(text: Any) -> str:
    """HTML-escapes a value for safe inline rendering."""
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _badge(text: str, colour: str = "#3b82f6") -> str:
    """Returns an inline HTML badge span."""
    return (
        f'<span style="background:{colour};color:#fff;padding:2px 8px;'
        f'border-radius:4px;font-size:0.78rem;font-weight:600">{_esc(text)}</span>'
    )


def html_report(data: ReportData, filepath: str) -> None:
    """Generates a professional dark-themed HTML report.

    The report includes:
        - A summary hero card (target, IP, time, duration, open-port count)
        - DNS enumeration table (when present)
        - Per-port service cards with banner, HTTP, SSL sub-sections
        - Errors section (when present)

    Args:
        data:     The scan result to render.
        filepath: Destination file path (parent directories are created).

    Raises:
        OSError: If the file cannot be written.
    """
    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)

    # ── CSS ───────────────────────────────────────────────────────────────────
    css = textwrap.dedent("""
        :root {
            --bg: #0f172a;
            --surface: #1e293b;
            --surface2: #263348;
            --border: #334155;
            --text: #e2e8f0;
            --muted: #94a3b8;
            --accent: #38bdf8;
            --green: #4ade80;
            --red: #f87171;
            --yellow: #fbbf24;
            --purple: #c084fc;
            --font: 'Segoe UI', system-ui, -apple-system, sans-serif;
        }
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            background: var(--bg); color: var(--text);
            font-family: var(--font); font-size: 14px;
            line-height: 1.6; padding: 32px 24px;
        }
        a { color: var(--accent); }
        h1 { font-size: 1.7rem; font-weight: 700; color: var(--accent);
             border-bottom: 2px solid var(--border); padding-bottom: 12px;
             margin-bottom: 24px; }
        h2 { font-size: 1.1rem; font-weight: 600; color: var(--accent);
             margin: 28px 0 12px; }
        h3 { font-size: 0.95rem; font-weight: 600; color: var(--text);
             margin: 12px 0 6px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit,minmax(180px,1fr));
                gap: 16px; margin-bottom: 28px; }
        .card { background: var(--surface); border: 1px solid var(--border);
                border-radius: 10px; padding: 18px 20px; }
        .card-label { color: var(--muted); font-size: 0.8rem;
                      text-transform: uppercase; letter-spacing: .06em; }
        .card-value { font-size: 1.3rem; font-weight: 700; margin-top: 4px; }
        .card-value.open { color: var(--green); }
        table { width: 100%; border-collapse: collapse; background: var(--surface);
                border: 1px solid var(--border); border-radius: 8px;
                overflow: hidden; margin-bottom: 20px; }
        th { background: var(--surface2); padding: 10px 14px; text-align: left;
             font-size: 0.8rem; text-transform: uppercase; color: var(--muted);
             letter-spacing: .05em; border-bottom: 1px solid var(--border); }
        td { padding: 9px 14px; border-bottom: 1px solid var(--border);
             vertical-align: top; word-break: break-word; }
        tr:last-child td { border-bottom: none; }
        tr:hover td { background: var(--surface2); }
        .port-card { background: var(--surface); border: 1px solid var(--border);
                     border-radius: 10px; margin-bottom: 16px;
                     border-left: 4px solid var(--green); }
        .port-card-header { padding: 14px 20px; display: flex; align-items: center;
                            gap: 12px; border-bottom: 1px solid var(--border); }
        .port-number { font-size: 1.1rem; font-weight: 700; color: var(--green); }
        .port-body { padding: 14px 20px; }
        .sub-section { margin-top: 10px; }
        .label { color: var(--muted); font-size: 0.78rem; font-weight: 600;
                 text-transform: uppercase; letter-spacing: .06em; }
        .val { margin-top: 2px; font-family: 'Cascadia Code','Consolas',monospace;
               font-size: 0.88rem; word-break: break-all; }
        .badge { display: inline-block; padding: 2px 8px; border-radius: 4px;
                 font-size: 0.75rem; font-weight: 600; margin: 2px; }
        .badge-blue { background: #1d4ed8; color: #fff; }
        .badge-green { background: #15803d; color: #fff; }
        .badge-red { background: #b91c1c; color: #fff; }
        .badge-yellow { background: #a16207; color: #fff; }
        .badge-purple { background: #7e22ce; color: #fff; }
        .error-card { background: #2d1515; border: 1px solid #7f1d1d;
                      border-radius: 8px; padding: 12px 16px; margin-bottom: 8px;
                      color: var(--red); }
        .footer { text-align: center; color: var(--muted); margin-top: 40px;
                  font-size: 0.8rem; border-top: 1px solid var(--border);
                  padding-top: 20px; }
    """)

    # ── Helpers ───────────────────────────────────────────────────────────────
    def _stat_card(label: str, value: str, extra_class: str = "") -> str:
        return (
            f'<div class="card">'
            f'<div class="card-label">{_esc(label)}</div>'
            f'<div class="card-value {extra_class}">{_esc(value)}</div>'
            f'</div>'
        )

    def _row(cells: list) -> str:
        return "<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"

    # ── DNS table ─────────────────────────────────────────────────────────────
    dns_section = ""
    dns = data.dns_data or {}
    if dns and not dns.get("error"):
        dns_rows = ""
        record_types = [
            ("a", "A"), ("aaaa", "AAAA"), ("mx", "MX"),
            ("ns", "NS"), ("txt", "TXT"), ("cname", "CNAME"), ("ptr", "PTR"),
        ]
        for key, label in record_types:
            vals = dns.get(key, [])
            if vals:
                dns_rows += _row([
                    f'<span class="badge badge-blue">{_esc(label)}</span>',
                    "<br>".join(_esc(v) for v in vals),
                ])
        if dns_rows:
            dns_section = (
                "<h2>🌐 DNS Enumeration</h2>"
                "<table><thead><tr><th>Type</th><th>Records</th></tr></thead>"
                f"<tbody>{dns_rows}</tbody></table>"
            )

    # ── Port cards ────────────────────────────────────────────────────────────
    port_cards_html = ""
    for port in sorted(data.open_ports):
        service = data.services.get(port, "Unknown")

        # — Banner ————————————————————————————————————————————————————————
        banner = data.banners.get(port) or {}
        banner_html = ""
        if banner.get("decoded"):
            snippet = _esc(banner["decoded"][:300])
            banner_html = (
                '<div class="sub-section">'
                '<div class="label">Banner</div>'
                f'<div class="val">{snippet}</div>'
                "</div>"
            )

        # — HTTP ──────────────────────────────────────────────────────────
        http = data.http_data.get(port) or {}
        http_html = ""
        if http and not http.get("error"):
            status_color = (
                "badge-green" if str(http.get("status_code", "")).startswith("2")
                else "badge-yellow" if str(http.get("status_code", "")).startswith("3")
                else "badge-red"
            )
            tech_badges = " ".join(
                f'<span class="badge badge-purple">{_esc(t)}</span>'
                for t in (http.get("technologies") or [])
            )
            redirect_html = ""
            redir = http.get("redirect_chain", [])
            if redir:
                redirect_html = (
                    '<div class="label" style="margin-top:8px">Redirect Chain</div>'
                    f'<div class="val">{_esc(" → ".join(redir))}</div>'
                )

            sec_headers = {
                k: v for k, v in (http.get("headers") or {}).items()
                if k.lower() in {
                    "strict-transport-security", "content-security-policy",
                    "x-frame-options", "x-content-type-options", "referrer-policy",
                }
            }
            sec_rows = "".join(
                f'<tr><td>{_esc(k)}</td><td>{_esc(v[:80])}</td></tr>'
                for k, v in sec_headers.items()
            )
            sec_table = (
                '<table style="font-size:0.82rem;margin-top:8px">'
                '<thead><tr><th>Security Header</th><th>Value</th></tr></thead>'
                f'<tbody>{sec_rows}</tbody></table>'
            ) if sec_rows else ""

            http_html = f"""
            <div class="sub-section">
                <div class="label">HTTP Enumeration</div>
                <div style="margin-top:6px">
                    <span class="badge {status_color}">{_esc(str(http.get('status_code','?')))}</span>
                    <strong style="margin-left:8px">{_esc(http.get('server') or '—')}</strong>
                </div>
                <div style="margin-top:6px;color:#94a3b8">Title: {_esc(http.get('title') or '—')}</div>
                <div style="margin-top:6px">{tech_badges}</div>
                {redirect_html}
                {sec_table}
            </div>
            """

        # — SSL ───────────────────────────────────────────────────────────
        ssl_info = data.ssl_data.get(port) or {}
        ssl_html = ""
        if ssl_info and not ssl_info.get("error"):
            cn = _esc(ssl_info.get("common_name") or "—")
            issuer_dict = ssl_info.get("issuer") or {}
            issuer = _esc(issuer_dict.get("O") or issuer_dict.get("CN") or "—")
            tls = _esc(ssl_info.get("tls_version") or "—")
            cipher = _esc(ssl_info.get("cipher") or "—")
            days = ssl_info.get("days_remaining")
            expired = ssl_info.get("expired", False)
            warn = ssl_info.get("expiry_warning", False)

            if expired:
                days_badge = '<span class="badge badge-red">EXPIRED</span>'
            elif warn:
                days_badge = f'<span class="badge badge-yellow">{days}d remaining ⚠</span>'
            elif days is not None:
                days_badge = f'<span class="badge badge-green">{days}d remaining</span>'
            else:
                days_badge = "—"

            sans = ssl_info.get("sans", [])
            sans_html = (
                f'<div style="margin-top:4px;color:#94a3b8;font-size:0.82rem">'
                f'SANs: {_esc(", ".join(sans[:8]))}'
                + (" +" + str(len(sans) - 8) + " more" if len(sans) > 8 else "")
                + "</div>"
            ) if sans else ""

            ssl_html = f"""
            <div class="sub-section">
                <div class="label">SSL / TLS</div>
                <table style="font-size:0.82rem;margin-top:6px">
                    <tbody>
                    <tr><td style="color:#94a3b8;width:130px">Common Name</td><td>{cn}</td></tr>
                    <tr><td style="color:#94a3b8">Issuer</td><td>{issuer}</td></tr>
                    <tr><td style="color:#94a3b8">TLS Version</td><td>{tls}</td></tr>
                    <tr><td style="color:#94a3b8">Cipher</td><td>{cipher}</td></tr>
                    <tr><td style="color:#94a3b8">Expiry</td><td>{_esc(ssl_info.get('not_after') or '—')}</td></tr>
                    <tr><td style="color:#94a3b8">Status</td><td>{days_badge}</td></tr>
                    </tbody>
                </table>
                {sans_html}
            </div>
            """

        port_cards_html += f"""
        <div class="port-card">
            <div class="port-card-header">
                <span class="port-number">{_esc(str(port))}/tcp</span>
                <span class="badge badge-green">{_esc(service)}</span>
            </div>
            <div class="port-body">
                {banner_html}
                {http_html}
                {ssl_html}
            </div>
        </div>
        """

    # ── Errors ────────────────────────────────────────────────────────────────
    errors_html = ""
    if data.errors:
        err_items = "".join(
            f'<div class="error-card">⚠ {_esc(e)}</div>'
            for e in data.errors
        )
        errors_html = f"<h2>⚠ Errors</h2>{err_items}"

    # ── Final render ──────────────────────────────────────────────────────────
    html = textwrap.dedent(f"""\
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8"/>
            <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
            <title>ReconX Report — {_esc(data.target)}</title>
            <style>{css}</style>
        </head>
        <body>
            <h1>🛡 ReconX Scan Report</h1>

            <div class="grid">
                {_stat_card("Target", data.target)}
                {_stat_card("IP Address", data.ip)}
                {_stat_card("Scan Time", data.start_time)}
                {_stat_card("Duration", elapsed_str(data.duration))}
                {_stat_card("Ports Scanned", str(data.total_ports_scanned))}
                {_stat_card("Open Ports", str(len(data.open_ports)), "open")}
            </div>

            {dns_section}

            <h2>🔍 Discovered Services</h2>
            {port_cards_html or '<p style="color:#94a3b8">No open ports discovered.</p>'}

            {errors_html}

            <div class="footer">
                Generated by <strong>ReconX v2.0</strong> &mdash;
                For authorised use on systems you own or have explicit permission to test.
            </div>
        </body>
        </html>
    """)

    with open(filepath, "w", encoding="utf-8") as fh:
        fh.write(html)
    logger.info("HTML report saved → %s", filepath)
