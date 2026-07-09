# Phase 1 Report: Core Scanner Foundation

**Date:** July 9, 2026  
**Project:** Professional Network Scanner  
**Stage:** Phase 1 Completed & Verified  
**Author:** Akshatra Gupta  

---

## 📋 Overview & Goals

The objective of **Phase 1** was to lay a robust, modular foundation for a professional-grade TCP port scanner. Key goals included:
1. Understanding low-level networking (sockets, TCP 3-way handshake, DNS).
2. Implementing safe socket and file descriptor lifecycle management (`try-finally`).
3. Designing a modular package structure separating scanner logic, DNS lookup, utilities, and testing.
4. Implementing reliable inputs validation and exception handling.

---

## 🛠️ Work Completed & Architecture

We designed a clean, packaging-friendly structure for the project:

```text
Network-Scanner/
│
├── scanner/
│   ├── __init__.py      # Package entrypoint & imports
│   ├── scanner.py       # Core TCP scanning logic (single & multi-port)
│   ├── dns.py           # DNS lookup (hostname -> IP resolution)
│   └── utils.py         # UI formatting & port validation helpers
│
├── tests/
│   ├── __init__.py
│   └── test_scanner.py  # Comprehensive unit test suite
│
├── reports/
│   └── phase_1_report.md # This report
│
├── main.py              # CLI interactive entrypoint
├── demo_run.py          # Automatic verification script
└── requirements.txt     # Virtual environment requirements
```

### 1. Core Scanning Logic (`scanner/scanner.py`)
- **Three-Way Handshake Hook:** Uses `socket.connect_ex()` to initiate a TCP connection.
- **Resource Protection:** Socket creation and destruction are wrapped in a strict `try-finally` block. This guarantees that file descriptors are closed and returned to the OS even if a scan times out or crashes.
- **Timeouts:** Implements configurable socket timeout thresholds to prevent infinite blocking on firewalled ports.

### 2. DNS Resolution (`scanner/dns.py`)
- Resolves target hostnames (e.g., `scanme.nmap.org`) to IPv4 addresses using `socket.gethostbyname()`.
- Strips whitespace and provides high-quality error reporting (e.g., catching `socket.gaierror` when DNS resolution fails due to network loss or incorrect domains).

### 3. Utility Suite (`scanner/utils.py`)
- Validates port numbers strictly against the official TCP range: `[1, 65535]`.
- Implements pretty-print functions for scanning banners, status updates, and scan duration summaries.

---

## 🧪 Verification & Test Results

### Automated Unit Tests
We built a comprehensive unit test suite in `tests/test_scanner.py` using Python's standard `unittest` library. It includes:
* **DNS Resolution tests:** Verifies successful lookups, whitespace cleaning, and failure handling.
* **Input validation tests:** Verifies port validation bounds (`[1, 65535]`) and ranges.
* **Functional scanning tests:** Launches a background thread running a mock TCP listener to simulate open and closed ports locally, verifying scanning accuracy without needing internet access.

**Test Run Output:**
```text
Ran 24 tests in 4.996s

OK
```

---

## 📈 Scan Demonstration & Output

We verified the scanner's performance by running a live scan on `scanme.nmap.org`:

```text
=======================================================
   NETWORK SCANNER - Phase 1 Demo
=======================================================

[Demo 1] DNS Resolution
  Resolving 'scanme.nmap.org'...
  [OK] Resolved to: 45.33.32.156

[Demo 2] Single Port Scan - Port 80 (HTTP)

=======================================================
       NETWORK SCANNER  -  Phase 1 (Core)
=======================================================
  Target   : scanme.nmap.org
  IP       : 45.33.32.156
  Ports    : 80
  Timeout  : 1.0s per port
  Started  : 2026-07-09 19:02:12
=======================================================

  [OPEN]  Port 80      (0.281s)

=======================================================
  SCAN COMPLETE
=======================================================
  Open ports found : 1
  Ports            : 80
  Time elapsed     : 0.28 seconds
=======================================================


[Demo 3] Top-20 Common Ports Scan

=======================================================
       NETWORK SCANNER  -  Phase 1 (Core)
=======================================================
  Target   : scanme.nmap.org
  IP       : 45.33.32.156
  Ports    : Top 20 common ports
  Timeout  : 1.0s per port
  Started  : 2026-07-09 19:02:12
=======================================================

  [OPEN]  Port 21      (0.032s)
  [OPEN]  Port 22      (0.731s)
  [OPEN]  Port 80      (0.302s)

=======================================================
  SCAN COMPLETE
=======================================================
  Open ports found : 3
  Ports            : 21, 22, 80
  Time elapsed     : 18.19 seconds
=======================================================
```

---

## 🎓 Networking Concepts Mastered

1. **TCP 3-Way Handshake:**
   - **SYN:** Client sends synchronization request.
   - **SYN-ACK:** Listening server replies with acknowledgment.
   - **ACK:** Client confirms connection.
   - If the port is open, `connect_ex` returns `0`. If closed, it returns an error code (such as `10061` on Windows / `ECONNREFUSED` on Unix).
2. **Resource Leaks:** Learnt how uncaught exceptions or early `return` statements can leave file descriptors open, leading to starvation under large scan scopes. Addressed using Python's `try-finally` construct.
3. **Socket Timeouts:** Firewalled ports don't return TCP resets (`RST`), meaning the socket hangs waiting for a timeout. Setting a short, explicit timeout prevents our scanner from stalling indefinitely.
