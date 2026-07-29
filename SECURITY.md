# Security Policy

## Scope and Intended Use

ReconX is designed for:
- **Authorised security assessments** on systems you own or have explicit written permission to test
- **Controlled lab environments**
- **Cybersecurity education** and research

**Use of this framework against systems without authorisation is illegal and unethical.**

## Out of Scope

The following capabilities are explicitly excluded from ReconX to prevent misuse:

| Category | Examples |
|----------|---------|
| Exploitation | Shellcode execution, buffer overflows |
| Credential Attacks | Password brute-forcing, dictionary attacks |
| Denial of Service | Flooding, resource exhaustion attacks |
| Social Engineering | Phishing, payload delivery |
| Malware | Trojans, reverse shells, C2 frameworks |

## Data Handling

ReconX is designed to minimise sensitive data exposure:

- **Cookie values** are never stored or logged (only cookie names).
- **Proxy credentials** are sanitised from log output (`socks5://user:pass@...` → `socks5://***@...`).
- **Authentication tokens** are never transmitted or stored.
- **Scan results** (the SQLite database) should be treated as sensitive data — protect accordingly.

## Reporting Vulnerabilities

If you discover a vulnerability in ReconX itself, please do not open a public GitHub issue.
Instead, contact the maintainer privately.

## Legal Notice

The developers assume no liability for misuse of this software.
Always obtain written authorisation before scanning any target.
