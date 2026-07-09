# Professional Network Scanner

A modular Python-based TCP network scanner designed to discover open ports, resolve domain names, validate inputs, and handle networking tasks cleanly. This project is structured as a professional, production-ready tool to teach secure socket programming, exception handling, and core networking architectures.

🚀 **Phase 1 (Core Scanner Foundation) is fully implemented and tested!**

---

## 🛠️ Features

*   **DNS Resolution:** Resolves human-readable hostnames (e.g. `scanme.nmap.org`) to IPv4 addresses automatically. Includes validation for missing or invalid hosts.
*   **TCP Port Scanning:** Scans single ports or sequential port ranges using Python's low-level `socket` library.
*   **Robust Socket Management:** Utilizes standard `try-finally` lifecycle guards to guarantee sockets are closed, preventing file descriptor leaks under all execution paths.
*   **Detailed Console UI:** Prints a clean scan banner, real-time scanning progress, and a final summary showing run-time, count of open ports, and which ports are listening.
*   **Input Validation:** Validates port ranges and individual ports strictly against the standard TCP boundary (`[1, 65535]`).
*   **Comprehensive Test Suite:** Includes 24 automated unit tests that run mock local TCP servers to verify scanner behavior reliably without live internet dependencies.

---

## 📂 Project Structure

```text
Network-Scanner/
│
├── scanner/
│   ├── __init__.py      # Package constructor and module exposed objects
│   ├── scanner.py       # Core TCP scanning logic (single & multi-port)
│   ├── dns.py           # Hostname to IPv4 DNS resolution
│   ├── utils.py         # Port validation and console UI helpers
│   ├── banner.py        # Service banner grabbing (Phase 2/3)
│   ├── ports.py         # Port configuration (Phase 2/3)
│   └── services.py      # Common service port mapping (Phase 2/3)
│
├── reports/
│   └── phase_1_report.md # Phase 1 summary, test logs, and concepts report
│
├── tests/
│   ├── __init__.py
│   └── test_scanner.py  # Unit tests for DNS, validation, and scanning
│
├── main.py              # CLI entry point (interactive scan)
├── demo_run.py          # Auto-run demo script (scans scanme.nmap.org)
├── requirements.txt     # Developer tools (e.g., pytest)
└── .gitignore           # Ignores venv/ and compiler caches
```

---

## 💻 Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/akshatra12/network-scanner.git
   cd network-scanner
   ```

2. **Set up a virtual environment:**
   ```bash
   python -m venv venv
   ```

3. **Activate the virtual environment:**
   *   **Windows PowerShell:**
       ```powershell
       .\venv\Scripts\Activate.ps1
       ```
   *   **Linux/macOS:**
       ```bash
       source venv/bin/activate
       ```

4. **Install dependencies:**
   *There are no external dependencies required to run the core scanner or tests (only standard library is used). Optional developer dependencies like `pytest` can be installed via:*
   ```bash
   pip install -r requirements.txt
   ```

---

## 🚀 Usage

You can run the scanner in three different ways:

### 1. Interactive Scanner (`main.py`)
Run the CLI program, which prompts you for a target host and a target port:
```bash
python main.py
```
*Example input/output:*
```text
Enter Target Host : google.com
Enter Port       : 80

Scanning Target..... google.com:80

  Port 80 is OPEN
```

### 2. Auto-Run Demonstration (`demo_run.py`)
Executes an automated, non-interactive sequence demonstrating hostname resolution, single port scans, and top-20 common ports scan of `scanme.nmap.org`:
```bash
python demo_run.py
```

### 3. Running Unit Tests
Validate scanner functionality locally:
```bash
# Run using Python's built-in unittest
python -m unittest discover tests/

# Run using pytest (if installed)
pytest tests/ -v
```

---

## 📚 Concepts Mastered in Phase 1

*   **TCP Three-Way Handshake:** Initiating a connection using `socket.connect_ex()`. Understanding that a return code of `0` means success (`SYN` -> `SYN-ACK` -> `ACK`), while other values signal a closed or filtered port.
*   **Preventing File Descriptor Leaks:** Keeping network connections scoped within `try-finally` blocks to guarantee socket resource cleanup.
*   **Configuring Socket Timeouts:** Customizing the time-limit of connection attempts using `settimeout()` to prevent the tool from hanging on firewalled hosts.
*   **Separation of Concerns:** Breaking up console input/output logic, DNS resolution, core networking logic, and validation into separate modules.

---

## 🗺️ Roadmap & Future Phases

### 🚀 Phase 2: Concurrent Scanning & Performance (Upcoming)
*   Integrate a multi-port command-line parser (`argparse`) supporting range/comma formats (e.g. `20-80,443`).
*   Implement concurrency utilizing `ThreadPoolExecutor` or `asyncio` to dramatically decrease scan time.
*   Incorporate basic banner grabbing to identify service types.

### 🛡️ Phase 3: Advanced Scanning & Service Fingerprinting
*   Add OS fingerprinting and service version detection.
*   Write reports to CSV and JSON formats.
*   Implement ICMP ping scanning to perform host discovery.

---

## 👤 Author

*   **Akshatra Gupta** - [GitHub Profile](https://github.com/akshatra12)

---

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.
