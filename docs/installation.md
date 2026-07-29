# Installation

## Requirements

- Python 3.12 or newer
- pip 23+

## Install from source (recommended for development)

```bash
# Clone the repository
git clone https://github.com/akshatra12/network-scanner.git
cd network-scanner

# Install with development dependencies
pip install -e ".[dev]"

# Verify installation
reconx --version
```

## Install runtime only

```bash
pip install -r requirements.txt
```

## Verify dependencies are installed

```bash
python -c "import requests, dns, socks, colorama; print('OK')"
```

## Platform notes

| Platform | Notes |
|----------|-------|
| Windows | Fully supported. No admin rights needed (TCP probes used, not ICMP). |
| Linux / macOS | Fully supported. |
| Python 3.12 | Minimum required version (uses `from __future__ import annotations`). |
