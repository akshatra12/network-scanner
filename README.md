# Network Scanner

A Python-based network scanner designed to discover hosts and gather basic network information. This project is being developed as part of my cybersecurity learning journey and focuses on understanding networking concepts through practical implementation.

## Features

* Host Discovery
* Port Scanning
* DNS Lookup
* Banner Grabbing
* Service Detection
* Report Generation (Planned)

## Project Structure

```text
Network-Scanner/
│
├── scanner/
│   ├── scanner.py
│   ├── ports.py
│   ├── banner.py
│   ├── dns.py
│   ├── services.py
│   └── utils.py
│
├── reports/
├── tests/
│
├── main.py
├── README.md
├── requirements.txt
└── .gitignore
```

## Technologies

* Python 3
* Socket Programming
* Networking
* Cybersecurity Fundamentals

## Installation

Clone the repository:

```bash
git clone https://github.com/akshatra12/network-scanner.git
```

Move into the project directory:

```bash
cd network-scanner
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate the virtual environment.

**Windows PowerShell**

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

Run the application:

```bash
python main.py
```

## Learning Objectives

This project is intended to strengthen practical skills in:

* Python programming
* Socket programming
* TCP/IP networking
* DNS resolution
* Port scanning techniques
* Secure software development

## Future Improvements

* Multi-threaded scanning
* Custom port ranges
* Service version detection
* Operating system fingerprinting
* Export reports to JSON and CSV
* Command-line argument support

## Author

**Akshatra Gupta**

GitHub: https://github.com/akshatra12

## License

This project is licensed under the MIT License.
