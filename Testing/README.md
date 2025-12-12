# Testing Guide

The Cloud Console Manager uses three required suites that every contribution must keep green. All commands assume you are in the repository root with a Python 3.11+ toolchain.

## 1. Environment Setup

```bash
uv venv --python 3.11
source .venv/bin/activate
uv pip install -r backend/requirements.txt
```

> The requirements file installs Django, Channels, DRF, cryptography, and the pytest toolchain used by all suites.

## 2. Test Suites

| Suite  | Marker / Tool | Description | Command |
|--------|---------------|-------------|---------|
| Unit   | `unit`        | Fast, isolated backend tests (task queue, serializers, etc.). | `uv run pytest -c backend/pytest.ini backend/tests -m unit` |
| Smoke  | `smoke`       | Backend availability checks (e.g., `/api/health`). | `uv run pytest -c backend/pytest.ini backend/tests -m smoke` |
| Sanity | `sanity`      | Minimal backend flows that must always succeed. | `uv run pytest -c backend/pytest.ini backend/tests -m sanity` |
| Frontend | Vitest     | Component/service tests for the Electron/Next stack. | `cd frontend && npm install && npm test` |
| Full   | _n/a_         | Runs the entire backend test suite (recommended before release). | `uv run pytest -c backend/pytest.ini backend/tests` |

All suites run against SQLite in-memory DBs and use pytest-django fixtures defined in `backend/tests/conftest.py`.

## 3. Submission Checklist

1. **Format & Lint:** `uv run ruff format && uv run ruff check`.
2. **Unit Suite:** `uv run pytest -c backend/pytest.ini backend/tests -m unit`.
3. **Smoke & Sanity:** `uv run pytest -c backend/pytest.ini backend/tests -m "smoke or sanity"`.
4. **Frontend Tests:** `cd frontend && npm install && npm test`.
5. **Full Regression (CI/Release):** `uv run pytest -c backend/pytest.ini backend/tests`.
6. **Pre-commit (if installed):** `uv run pre-commit run --all-files`.

Document the results (including passed commands and relevant commit hash) in PR descriptions to ensure reviewers can trace validation evidence.
