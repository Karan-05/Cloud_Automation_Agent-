# Contributing

Thanks for helping keep Cloud Console Manager production-ready.

## Dev setup

1. Install toolchains: Node 20+, Python 3.11+, Docker Desktop.
2. Copy `.env.example` to `.env` and `.env.frontend` as needed.
3. Bootstrap the stack:
   ```bash
   make dev              # backend, frontend, agent containers
   # or run layers individually
   uv venv --python 3.11 --seed .venv
   uv pip sync backend/requirements-dev.txt
   uv run python backend/manage.py runserver
   cd frontend && npm install && npm run dev
   ```

## Tests & quality gates

- Backend (fast slice): `uv run pytest backend/tests/test_core_utils.py`
- Backend (full): `docker compose run --rm backend pytest`
- Frontend: `cd frontend && npm test`
- Static analysis: `pre-commit run --all-files`

CI mirrors these checks via `.github/workflows/ci.yml`.

## Pull request checklist

- Update READMEs/docs when adding new features or flags.
- Include demo notes (screens/CLI logs) for UX-altering PRs.
- Tag new env vars in `.env.example`.
- Keep commits scoped (docs vs code vs infra).
