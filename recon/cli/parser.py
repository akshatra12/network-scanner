"""
recon/cli/parser.py — ReconX Phase 3 CLI Entry Point

Defines the argparse-based CLI with subcommands:

  reconx scan <target> [options]
  reconx history [--target X] [--limit N]
  reconx show <scan-id>
  reconx compare <scan-a> <scan-b>
  reconx --version
  reconx --help

This module only handles argument parsing, logging setup, and config
loading. No networking, scanning, or SQL code belongs here.

Entry point
-----------
Registered in pyproject.toml as:
  [project.scripts]
  reconx = "recon.cli.parser:main"
"""

from __future__ import annotations

import argparse
import logging
import sys

# Force UTF-8 output on Windows terminals so banners and special
# characters render correctly regardless of system codepage.
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass  # Python < 3.7 — no reconfigure

import colorama
from colorama import Fore, Style

from recon import __version__
from recon.cli.commands import cmd_compare, cmd_history, cmd_scan, cmd_show
from recon.config import load_config
from recon.logger import setup_logger

colorama.init(autoreset=True)


# ──────────────────────────────────────────────────────────────────────────────
# Parser construction
# ──────────────────────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    """Build and return the full ReconX argument parser."""

    parser = argparse.ArgumentParser(
        prog="reconx",
        description=(
            "ReconX — Modular Python Reconnaissance Framework\n"
            "For authorised use on systems you own or have explicit permission to test."
        ),
        formatter_class=argparse.RawTextHelpFormatter,
        epilog=(
            "Examples:\n"
            "  reconx scan example.com\n"
            "  reconx scan 192.168.1.0/24 --profile quick\n"
            "  reconx scan example.com -p 22,80,443 --all --json --html\n"
            "  reconx history --target example.com\n"
            "  reconx show <scan-id>\n"
            "  reconx compare <scan-a-id> <scan-b-id>\n"
        ),
    )

    parser.add_argument(
        "--version", "-V",
        action="version",
        version=f"ReconX {__version__}",
    )

    # Global flags (before subcommand)
    parser.add_argument(
        "--config",
        metavar="PATH",
        help="Path to a custom JSON configuration file.",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose (DEBUG) logging.",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable coloured console output.",
    )

    subparsers = parser.add_subparsers(
        dest="command",
        title="commands",
        metavar="<command>",
    )
    subparsers.required = True

    # ── scan ──────────────────────────────────────────────────────────────────
    scan_parser = subparsers.add_parser(
        "scan",
        help="Scan one or more targets.",
        description="Perform a TCP port scan with optional enumeration.",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    scan_parser.add_argument(
        "target",
        help="Target to scan: hostname, IPv4 address, or CIDR (e.g. 192.168.1.0/24).",
    )

    scan_target_grp = scan_parser.add_argument_group("Target")
    scan_target_grp.add_argument(
        "-p", "--ports",
        metavar="PORTS",
        help="Ports to scan: e.g. '80', '20-25', '22,80,443'.",
    )
    scan_target_grp.add_argument(
        "--profile",
        choices=["quick", "normal", "full", "custom"],
        metavar="PROFILE",
        help="Scan profile: quick | normal | full | custom.",
    )
    scan_target_grp.add_argument(
        "--skip-discovery",
        action="store_true",
        dest="skip_discovery",
        help="Skip host discovery (probe) before scanning.",
    )

    scan_enum_grp = scan_parser.add_argument_group("Enumeration")
    scan_enum_grp.add_argument(
        "--banner", action="store_true",
        help="Enable banner grabbing.",
    )
    scan_enum_grp.add_argument(
        "--dns", action="store_true",
        help="Enable DNS enumeration (hostname targets only).",
    )
    scan_enum_grp.add_argument(
        "--http", action="store_true",
        help="Enable HTTP/HTTPS enumeration.",
    )
    scan_enum_grp.add_argument(
        "--ssl", action="store_true",
        help="Enable SSL/TLS certificate inspection.",
    )
    scan_enum_grp.add_argument(
        "--os", action="store_true",
        dest="os_detect",
        help="Enable passive OS detection (TTL, banner, hostname, port profile).",
    )
    scan_enum_grp.add_argument(
        "--all", action="store_true",
        help="Enable all enumeration modules (banner + dns + http + ssl + os).",
    )
    scan_enum_grp.add_argument(
        "--top-ports",
        type=int,
        metavar="N",
        dest="top_ports",
        help="Scan the top N most common ports (e.g. --top-ports 100).",
    )

    scan_perf_grp = scan_parser.add_argument_group("Performance")
    scan_perf_grp.add_argument(
        "--workers", "-w",
        type=int,
        metavar="N",
        help="Concurrent worker threads for port scanning (default: from profile/config).",
    )
    scan_perf_grp.add_argument(
        "--timeout", "-T",
        type=float,
        metavar="SECONDS",
        help="Per-port TCP timeout in seconds.",
    )

    scan_out_grp = scan_parser.add_argument_group("Output")
    scan_out_grp.add_argument(
        "--json", action="store_true",
        help="Save JSON report.",
    )
    scan_out_grp.add_argument(
        "--csv", action="store_true",
        help="Save CSV report.",
    )
    scan_out_grp.add_argument(
        "--html", action="store_true",
        help="Save HTML report.",
    )
    scan_out_grp.add_argument(
        "--output-dir",
        metavar="DIR",
        dest="output_dir",
        help="Directory for report files (default: reports/).",
    )

    scan_proxy_grp = scan_parser.add_argument_group("Proxy")
    scan_proxy_grp.add_argument(
        "--proxy",
        metavar="URL",
        help="Proxy URL for HTTP enumeration: http://host:port or socks5://host:port.",
    )

    # ── history ───────────────────────────────────────────────────────────────
    history_parser = subparsers.add_parser(
        "history",
        help="List previous scan results.",
        description="Query the local scan history database.",
    )
    history_parser.add_argument(
        "--target", "-t",
        metavar="HOST",
        help="Filter by target hostname or IP.",
    )
    history_parser.add_argument(
        "--limit", "-n",
        type=int,
        default=20,
        metavar="N",
        help="Maximum number of results to show (default: 20).",
    )

    # ── show ──────────────────────────────────────────────────────────────────
    show_parser = subparsers.add_parser(
        "show",
        help="Show details of a specific scan.",
        description="Display full details of a stored scan by ID.",
    )
    show_parser.add_argument(
        "scan_id",
        help="Scan UUID to display (from 'reconx history').",
    )

    # ── compare ───────────────────────────────────────────────────────────────
    compare_parser = subparsers.add_parser(
        "compare",
        help="Compare two stored scans.",
        description="Show port changes between two stored scans.",
    )
    compare_parser.add_argument(
        "scan_a",
        help="Baseline (earlier) scan UUID.",
    )
    compare_parser.add_argument(
        "scan_b",
        help="Current (later) scan UUID.",
    )

    return parser


# ──────────────────────────────────────────────────────────────────────────────
# Startup banner
# ──────────────────────────────────────────────────────────────────────────────

_BANNER = r"""
 ____                         __  __
|  _ \ ___  ___ ___  _ __   \ \/ /
| |_) / _ \/ __/ _ \| '_ \   \  /
|  _ <  __/ (_| (_) | | | |  /  \
|_| \_\___|\___\___/|_| |_| /_/\_\
"""


def print_banner(no_color: bool = False) -> None:
    """Print the ReconX startup banner to stdout.

    Displayed once per invocation before any subcommand output.
    Suppressed automatically when stdout is not a TTY (e.g. piped output).

    Args:
        no_color: If True, print without ANSI colour codes.
    """
    import sys
    from recon import __version__, __author__

    # Suppress banner when piped / redirected
    if not sys.stdout.isatty() and not no_color:
        return

    if no_color:
        print(_BANNER)
        print(f"  v{__version__} | by {__author__}")
        print("  For authorised use only.")
        print()
        return

    banner_color   = Fore.CYAN
    version_color  = Fore.GREEN
    warning_color  = Fore.YELLOW
    reset          = Style.RESET_ALL

    print(f"{banner_color}{_BANNER}{reset}", end="")
    print(
        f"  {version_color}v{__version__}{reset}  "
        f"by {version_color}{__author__}{reset}"
    )
    print(
        f"  {warning_color}For authorised use only. "
        f"Unauthorised scanning is illegal.{reset}"
    )
    print()


# ──────────────────────────────────────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────────────────────────────────────

def main(argv=None) -> int:
    """Main CLI entry point.

    Args:
        argv: Argument list (defaults to sys.argv[1:] when None).

    Returns:
        Integer exit code (0 = success, 1 = error, 2 = partial/interrupt).
    """
    # ── Banner ────────────────────────────────────────────────────────────────
    # Peek at argv for --no-color before full parsing so the banner
    # is correctly coloured / plain from the very first line of output.
    _no_color_early = "--no-color" in (argv or sys.argv[1:])
    print_banner(no_color=_no_color_early)

    parser = build_parser()
    args = parser.parse_args(argv)

    # ── No-color mode ─────────────────────────────────────────────────────────
    if args.no_color:
        for attr in dir(Fore):
            if not attr.startswith("_"):
                setattr(Fore, attr, "")
        for attr in dir(Style):
            if not attr.startswith("_"):
                setattr(Style, attr, "")

    # ── Configuration ─────────────────────────────────────────────────────────
    try:
        config = load_config(getattr(args, "config", None))
    except Exception as exc:
        print(f"{Fore.RED}[!] Config error: {exc}{Style.RESET_ALL}", file=sys.stderr)
        return 1

    # ── Output dir override ───────────────────────────────────────────────────
    if getattr(args, "output_dir", None):
        config.output_dir = args.output_dir

    # ── Logging setup ─────────────────────────────────────────────────────────
    log_level = logging.DEBUG if args.verbose else logging.INFO
    setup_logger("reconx", config.log_dir, log_level)

    # ── Dispatch command ──────────────────────────────────────────────────────
    try:
        if args.command == "scan":
            return cmd_scan(args, config)
        elif args.command == "history":
            return cmd_history(args, config)
        elif args.command == "show":
            return cmd_show(args, config)
        elif args.command == "compare":
            return cmd_compare(args, config)
        else:
            parser.print_help()
            return 1
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}[!] Interrupted.{Style.RESET_ALL}")
        return 2
    except Exception as exc:
        print(f"\n{Fore.RED}[!] Unexpected error: {exc}{Style.RESET_ALL}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
