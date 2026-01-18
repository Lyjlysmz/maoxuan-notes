# maoxuan-notes

Local-first knowledge notes manager centered on *Selected Works* style source reading: citations are stored as structured locators plus your own summaries (do not paste long excerpts).

## What You Get (MVP)

- Split workspace:
  - Source reader (left) with paragraph anchors (`§1`, `§2`, ...)
  - Notes list + editor (middle)
  - Context panel (right): Backlinks + Citations
- Notes CRUD
  - Body is Markdown-like text
  - On save, the API indexes `[[Wikilink]]` and `#tag`
- Backlinks
  - Create note A with `[[Note B]]` first
  - Create note B later
  - Backlink to A appears on B automatically
- Full-text search (SQLite FTS5)
- Export to JSON (`/api/export/json`)

## Tech

- Frontend: Vite + React + TypeScript
- Backend: FastAPI + SQLite (WAL) + FTS5
- Deployment: Docker Compose (local)

## Repo Layout

- `api/` FastAPI service
- `maoxuan-notes/` frontend app
- `data/` local SQLite file (created at runtime)
- `docker-compose.yml` runs `api` and `web`

## Run (Docker)

From `C:\Users\Jack\Documents\maoxuan-notes`:

```bash
docker compose up -d
```

Open:

- Web: http://localhost:5173
- API: http://localhost:8000/api/health

Stop:

```bash
docker compose down
```

## Run (Non-Docker dev)

Frontend:

```bash
cd maoxuan-notes
npm install
npm run dev
```

API:

```bash
# from repo root
C:\Users\Jack\Documents\maoxuan-notes\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

## API Quick Checks

- Health:

```bash
curl http://127.0.0.1:8000/api/health
```

- List sources:

```bash
curl http://127.0.0.1:8000/api/sources
```

- List notes:

```bash
curl http://127.0.0.1:8000/api/notes
```

## Smoke Tests

- Local-process smoke test (starts its own temporary server):

```bash
C:\Users\Jack\Documents\maoxuan-notes\.venv\Scripts\python.exe api/smoke_test.py
```

- Docker smoke test (requires `docker compose up -d` first):

```bash
python api/smoke_test_docker.py
```

## Content / Copyright

This app is designed to store:
- Source locators (volume/essay/section/locator/paragraph)
- Your own summaries and analysis

Avoid storing long verbatim excerpts unless you have explicit rights.
