# Contributing to ReconX

Thank you for your interest in contributing!

## Development Setup

```bash
git clone https://github.com/akshatra12/network-scanner.git
cd network-scanner
pip install -e ".[dev]"
```

## Development Cycle

For every new feature or bug fix, follow this incremental process:

1. **Requirement** — Define what the feature should do.
2. **Design** — Update `docs/architecture.md` if the design changes.
3. **Implement** — Write the code.
4. **Unit Test** — Write unit tests in `tests/unit/`.
5. **Integration Test** — Write integration tests in `tests/integration/`.
6. **Review** — Self-review the diff.
7. **Commit** — Commit with a descriptive message.
8. **Document** — Update the relevant docs page.

## Running Tests

```bash
# Unit tests only (fast)
pytest tests/unit/ -v

# With coverage
pytest tests/unit/ --cov=recon --cov-report=term-missing

# Integration tests (may do real network/disk I/O)
pytest tests/integration/ -v -m integration

# All tests
pytest tests/ -v
```

## Lint

```bash
ruff check recon/ scanner/ tests/
ruff format recon/ scanner/ tests/
```

## Branching

- `main` — Production-ready code.
- `develop` — Ongoing development.
- Feature branches: `feature/short-description`.

## What is Out of Scope

Do not add:
- Exploitation capabilities
- Credential brute-forcing
- Denial of service tools
- Anything that requires administrator/root to run by default

## Code Style

- Python 3.12+, type-annotated.
- Docstrings for all public functions.
- Use `from __future__ import annotations` in all new files.
- No `print()` inside library modules — use `logging`.
- Parameterised SQL queries only — never f-strings in SQL.
