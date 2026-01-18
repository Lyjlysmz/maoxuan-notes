# AGENTS.md

This file is for agentic coding assistants working in this repo.

Repo: `maoxuan-notes` (monorepo)
- `api/` = FastAPI + SQLite backend
- `maoxuan-notes/` = Vite + React + TypeScript frontend

## Quick Orientation
- Root `docker-compose.yml` runs `api` (8000) + `web` (5173).
- Backend stores data in `data/app.sqlite` (SQLite WAL + FTS5).
- Frontend talks to API via `VITE_API_BASE` (default `http://localhost:8000/api`).

## Commands

### Docker (recommended for “it just runs”)
From repo root:

```bash
docker compose up -d
# Web: http://localhost:5173
# API: http://localhost:8000/api/health

docker compose down
```

### Frontend (local dev)
Workdir: `maoxuan-notes/`

```bash
npm install
npm run dev
npm run build     # tsc -b && vite build
npm run lint      # eslint .
npm run preview
```

Notes:
- Package manager: `npm` (repo contains `maoxuan-notes/package-lock.json`).
- ESLint config: `maoxuan-notes/eslint.config.js` (flat config).
- TypeScript build uses project references (`tsc -b`).

### Backend (local dev)
Workdir: repo root (or `api/` when editing backend code).

Install deps:

```bash
pip install -r api/requirements.txt
```

Run server (matches `README.md`):

```bash
C:\Users\Jack\Documents\maoxuan-notes\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Environment variables:
- `DATA_DIR` and/or `DB_PATH` can override SQLite location (see `api/app/main.py`).
- `CORS_ORIGINS` defaults to `http://localhost:5173`.

### Tests
There is no formal unit-test runner configured (no `pytest`, `vitest`, `jest`).
Instead, use the provided smoke tests:

Local-process smoke test (starts its own temporary server):

```bash
C:\Users\Jack\Documents\maoxuan-notes\.venv\Scripts\python.exe api/smoke_test.py
```

Docker smoke test (requires `docker compose up -d` first):

```bash
python api/smoke_test_docker.py
```

#### Running a single test
- Python: smoke tests are standalone scripts; “single test” = run one script.
  - `api/smoke_test.py` or `api/smoke_test_docker.py`
- Frontend: no test framework currently; prefer adding one only if requested.

## Code Style / Conventions

### General
- Prefer small, targeted changes; avoid opportunistic refactors.
- Keep I/O boundaries explicit (API calls in `maoxuan-notes/src/lib/api.ts`).
- Avoid adding new dependencies unless necessary.

### TypeScript / React (frontend)
Reference files:
- `maoxuan-notes/eslint.config.js`
- `maoxuan-notes/tsconfig.app.json`, `maoxuan-notes/tsconfig.node.json`
- Representative code: `maoxuan-notes/src/components/Workspace.tsx`, `maoxuan-notes/src/lib/api.ts`

Conventions observed / enforced:
- **ES modules**: `"type": "module"` in `maoxuan-notes/package.json`.
- **Strict typing**: `"strict": true`, `noUnusedLocals/Parameters: true`.
- **Imports**:
  - Use `import type { ... }` for type-only imports (see `maoxuan-notes/src/lib/api.ts`).
  - Keep imports at top; keep relative imports consistent (`../lib/...`).
- **Formatting**:
  - 2-space indentation.
  - No trailing semicolons in most TS/TSX files; follow existing file style.
- **Component naming**:
  - Components: `PascalCase` exports (e.g., `Workspace`, `Reader`).
  - Hooks/state variables: `camelCase`.
- **CSS**:
  - CSS classes use `mx` prefix (e.g., `.mxWorkspace`, `.mxReaderTop`).
  - Component CSS typically lives alongside component (`Reader.tsx` + `Reader.css`).
- **State & effects**:
  - Prefer `useMemo` for derived values (see `Workspace.tsx`).
  - Guard async `useEffect` flows with a `cancelled` flag.
  - Avoid swallowing errors silently; if you must, add a TODO or minimal logging.
- **Cross-component events**:
  - A custom event `mx:open-note` is used for navigation; keep event names stable.

### Python / FastAPI (backend)
Reference file: `api/app/main.py`

Conventions observed:
- **Typing**:
  - Uses `from __future__ import annotations`.
  - Type hints are used broadly (`Iterator`, `Dict`, `List`, `Optional`, `Tuple`).
- **Naming**:
  - Functions/vars: `snake_case`.
  - Pydantic models: `PascalCase` (e.g., `NoteOut`, `CitationCreate`).
  - Private helpers prefixed with `_`.
- **DB access**:
  - Uses `sqlite3` directly with `row_factory = sqlite3.Row`.
  - Connection lifecycle is via `@contextmanager db_conn()`.
  - PRAGMAs: `foreign_keys=ON`, `journal_mode=WAL`, `synchronous=NORMAL`, `busy_timeout=5000`.
- **Error handling**:
  - API errors via `fastapi.HTTPException` with explicit status codes.
  - Catch specific DB errors where needed (e.g., `sqlite3.OperationalError` for invalid FTS queries).
- **SQL style**:
  - Use `?` parameters (never string interpolation).
  - Prefer `executescript` only for schema init; normal queries via `execute`.

## Cursor / Copilot Rules
- No Cursor rules found under `.cursor/rules/` and no `.cursorrules` present.
- No Copilot instructions found at `.github/copilot-instructions.md`.

## Agent Workflow Expectations
- Prefer using existing patterns in nearby files.
- Before committing behavior changes, run:
  - Frontend: `npm run lint` and `npm run build` (from `maoxuan-notes/`).
  - Backend: `api/smoke_test.py` (and Docker smoke test if Docker flow touched).
