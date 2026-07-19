#!/usr/bin/env python3
"""
ReconX - Phase 2 Enumeration Engine
Command Line Interface
"""

import argparse
import sys
import time
import os
import logging
from concurrent.futures import ThreadPoolExecutor

import colorama
from colorama import Fore, Style

from recon import (
    load_config, get_profile, parse_proxy_url, build_session,
    run_scan, get_service_name, is_http_port, is_https_port,
    grab_banner, enumerate_http, enumerate_dns, enumerate_ssl,
    ReportData, console_report, json_report, csv_report, html_report,
    setup_logger
)
from recon.utils import is_hostname, parse_port_arg

colorama.init(autoreset=True)

def main():
    parser = argparse.ArgumentParser(
        description="ReconX - Reconnaissance & Enumeration Framework",
        formatter_class=argparse.RawTextHelpFormatter
    )
    
    parser.add_argument("target", help="Target hostname or IP address")
    
    # Target Specification
    target_group = parser.add_argument_group("Target Specification")
    target_group.add_argument("-p", "--ports", help="Ports to scan (e.g. 80, 20-25, 8080)")
    target_group.add_argument("--profile", choices=["quick", "normal", "full"], 
                              help="Use a predefined scan profile")
    target_group.add_argument("-t", "--threads", type=int, default=10, help="Number of concurrent threads (default: 10)")
                              
    # Enumeration Modules
    enum_group = parser.add_argument_group("Enumeration Modules")
    enum_group.add_argument("--banner", action="store_true", help="Enable banner grabbing")
    enum_group.add_argument("--dns", action="store_true", help="Enable DNS enumeration")
    enum_group.add_argument("--http", action="store_true", help="Enable HTTP enumeration")
    enum_group.add_argument("--ssl", action="store_true", help="Enable SSL/TLS enumeration")
    enum_group.add_argument("--all", action="store_true", help="Enable all enumeration modules")
    
    # Output & Reporting
    out_group = parser.add_argument_group("Output & Reporting")
    out_group.add_argument("--json", action="store_true", help="Save JSON report")
    out_group.add_argument("--csv", action="store_true", help="Save CSV report")
    out_group.add_argument("--html", action="store_true", help="Save HTML report")
    out_group.add_argument("--no-color", action="store_true", help="Disable colored console output")
    out_group.add_argument("-v", "--verbose", action="store_true", help="Verbose logging")
    
    # Configuration
    conf_group = parser.add_argument_group("Configuration")
    conf_group.add_argument("--config", help="Path to custom JSON config file")
    conf_group.add_argument("--timeout", type=float, help="Per-port timeout in seconds")
    conf_group.add_argument("--proxy", help="Proxy URL (e.g. socks5://127.0.0.1:9050)")
    
    args = parser.parse_args()
    
    # 1. Configuration & Logging setup
    if args.no_color:
        # Simplistic way to disable colors: empty the colorama variables
        for attr in dir(Fore):
            if not attr.startswith("_"): setattr(Fore, attr, "")
        for attr in dir(Style):
            if not attr.startswith("_"): setattr(Style, attr, "")
            
    try:
        config = load_config(args.config)
    except Exception as e:
        print(f"{Fore.RED}[!] Config Error: {e}{Style.RESET_ALL}")
        sys.exit(1)
        
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logger = setup_logger("reconx", config.log_dir, log_level)
    
    logger.info(f"Starting ReconX scan against {args.target}")
    
    # Overrides from CLI flags
    if args.timeout is not None:
        config.timeout = args.timeout
    if hasattr(args, 'threads') and args.threads is not None:
        config.threads = args.threads
        
    # Proxy setup
    proxy_config = None
    if args.proxy:
        try:
            proxy_config = parse_proxy_url(args.proxy)
            logger.info(f"Using proxy: {proxy_config.url}")
        except Exception as e:
            logger.error(f"Proxy setup failed: {e}")
            sys.exit(1)
            
    session = build_session(proxy_config)
    
    # Port Selection
    ports_to_scan = []
    if args.profile:
        try:
            prof = get_profile(args.profile)
            ports_raw = prof.get("ports", [])
            
            if isinstance(ports_raw, str):
                ports_to_scan = parse_port_arg(ports_raw)
            else:
                ports_to_scan = sorted([int(p) for p in ports_raw])
                
            if "timeout" in prof and args.timeout is None:
                config.timeout = prof["timeout"]
                
            logger.info(f"Loaded profile '{args.profile}' ({len(ports_to_scan)} ports)")
        except Exception as e:
            logger.error(f"Profile Error: {e}")
            sys.exit(1)
    elif args.ports:
        ports_to_scan = parse_port_arg(args.ports)
    else:
        # Default to a small set if nothing specified
        ports_to_scan = parse_port_arg("21,22,23,25,53,80,110,143,443,445,3389,8080")
        logger.info("No ports specified. Scanning default top ports.")
        
    if not ports_to_scan:
        logger.error("No valid ports to scan.")
        sys.exit(1)
        
    # Module flags
    do_banner = args.banner or args.all
    do_dns = args.dns or args.all
    do_http = args.http or args.all
    do_ssl = args.ssl or args.all
    
    # Initialize report data
    start_t = time.time()
    start_time_str = time.strftime('%Y-%m-%d %H:%M:%S')
    
    # If the target is a hostname, we'll try to resolve it first using socket
    # (The DNS enum module is separate and gathers full records)
    import socket
    target_ip = args.target
    if is_hostname(args.target):
        try:
            target_ip = socket.gethostbyname(args.target)
            logger.info(f"Resolved {args.target} to {target_ip}")
        except socket.gaierror:
            logger.error(f"Could not resolve hostname: {args.target}")
            sys.exit(1)
            
    report = ReportData(
        target=args.target,
        ip=target_ip,
        start_time=start_time_str,
        duration=0.0,
        total_ports_scanned=len(ports_to_scan)
    )
    
    # 2. DNS Enumeration (Runs before port scan if target is a hostname)
    if do_dns and is_hostname(args.target):
        print(f"{Fore.BLUE}[*] Starting DNS enumeration...{Style.RESET_ALL}")
        dns_res = enumerate_dns(args.target, config)
        report.dns_data = dns_res.__dict__
        if dns_res.error:
            logger.error(f"DNS Enum Error: {dns_res.error}")
        else:
            logger.info("DNS enumeration completed")
            
    # 3. Port Scanning
    print(f"{Fore.BLUE}[*] Starting port scan on {len(ports_to_scan)} ports...{Style.RESET_ALL}")
    
    def scan_progress(port, is_open):
        if is_open:
            print(f"    {Fore.GREEN}[+] Port {port} is open{Style.RESET_ALL}")
            
    report.open_ports = run_scan(
        target_ip, ports_to_scan, config.timeout,
        threads=config.threads, progress_callback=scan_progress
    )
    
    # 4. Service Enumeration
    if report.open_ports:
        print(f"{Fore.BLUE}[*] Starting service enumeration...{Style.RESET_ALL}")
        
        for port in report.open_ports:
            # Banner grabbing
            banner_hint = None
            if do_banner:
                b_res = grab_banner(target_ip, port, config.banner_timeout)
                if b_res.raw:
                    report.banners[port] = b_res.__dict__
                    banner_hint = b_res.service_hint
                    
            # Determine service name
            service_name = get_service_name(port, banner_hint)
            report.services[port] = service_name
            
            # HTTP/HTTPS enumeration
            if do_http and (is_http_port(port) or is_https_port(port) or service_name in ("HTTP", "HTTPS")):
                is_ssl = is_https_port(port) or service_name == "HTTPS"
                h_res = enumerate_http(target_ip, port, session, config, is_https=is_ssl)
                report.http_data[port] = h_res.__dict__
                
            # SSL enumeration
            if do_ssl and (is_https_port(port) or service_name == "HTTPS"):
                s_res = enumerate_ssl(target_ip, port, config)
                report.ssl_data[port] = s_res.__dict__
                
    report.duration = time.time() - start_t
    
    # 5. Reporting
    console_report(report)
    
    target_clean = args.target.replace(".", "_")
    base_out = os.path.join(config.output_dir, f"reconx_{target_clean}_{int(start_t)}")
    
    if args.json:
        json_report(report, f"{base_out}.json")
    if args.csv:
        csv_report(report, f"{base_out}.csv")
    if args.html:
        html_report(report, f"{base_out}.html")
        
    logger.info("Scan complete.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{Fore.RED}[!] Scan interrupted by user.{Style.RESET_ALL}")
        sys.exit(130)