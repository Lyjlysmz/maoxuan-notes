from __future__ import annotations

import os
import re
import sqlite3
from contextlib import contextmanager
from typing import Iterator
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("DATA_DIR", os.path.join(APP_DIR, "..", "..", "data"))
DB_PATH = os.environ.get("DB_PATH", os.path.join(DATA_DIR, "app.sqlite"))

# Local dev: allow Vite dev server
ALLOWED_ORIGINS = [
    o.strip()
    for o in os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(",")
    if o.strip()
]


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


@contextmanager
def db_conn() -> Iterator[sqlite3.Connection]:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")
    conn.execute("PRAGMA busy_timeout = 5000")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with db_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS notes (
              id INTEGER PRIMARY KEY,
              title TEXT NOT NULL,
              body_md TEXT NOT NULL,
              created_at TEXT NOT NULL,
              updated_at TEXT NOT NULL
            );

            CREATE VIRTUAL TABLE IF NOT EXISTS notes_fts USING fts5(
              title,
              body_md,
              content='notes',
              content_rowid='id',
              tokenize='unicode61',
              prefix='2 3'
            );

            CREATE TRIGGER IF NOT EXISTS notes_ai AFTER INSERT ON notes BEGIN
              INSERT INTO notes_fts(rowid, title, body_md)
              VALUES (new.id, new.title, new.body_md);
            END;

            CREATE TRIGGER IF NOT EXISTS notes_ad AFTER DELETE ON notes BEGIN
              INSERT INTO notes_fts(notes_fts, rowid, title, body_md)
              VALUES('delete', old.id, old.title, old.body_md);
            END;

            CREATE TRIGGER IF NOT EXISTS notes_au AFTER UPDATE ON notes BEGIN
              INSERT INTO notes_fts(notes_fts, rowid, title, body_md)
              VALUES('delete', old.id, old.title, old.body_md);
              INSERT INTO notes_fts(rowid, title, body_md)
              VALUES (new.id, new.title, new.body_md);
            END;

            CREATE TABLE IF NOT EXISTS tags (
              id INTEGER PRIMARY KEY,
              name TEXT NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS note_tags (
              note_id INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
              tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
              PRIMARY KEY (note_id, tag_id)
            );

            CREATE TABLE IF NOT EXISTS concepts (
              id INTEGER PRIMARY KEY,
              name TEXT NOT NULL UNIQUE,
              description TEXT
            );

            CREATE TABLE IF NOT EXISTS note_concepts (
              note_id INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
              concept_id INTEGER NOT NULL REFERENCES concepts(id) ON DELETE CASCADE,
              PRIMARY KEY (note_id, concept_id)
            );

            CREATE TABLE IF NOT EXISTS note_links (
              id INTEGER PRIMARY KEY,
              source_note_id INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
              target_title TEXT NOT NULL,
              target_note_id INTEGER REFERENCES notes(id) ON DELETE SET NULL,
              anchor TEXT,
              label TEXT,
              created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS note_links_source_idx ON note_links(source_note_id);
            CREATE INDEX IF NOT EXISTS note_links_target_title_idx ON note_links(target_title);
            CREATE INDEX IF NOT EXISTS note_links_target_note_idx ON note_links(target_note_id);

            CREATE TABLE IF NOT EXISTS source_docs (
              id INTEGER PRIMARY KEY,
              volume TEXT NOT NULL,
              essay TEXT NOT NULL,
              section TEXT NOT NULL,
              title TEXT NOT NULL,
              body_text TEXT,
              file_path TEXT,
              UNIQUE(volume, essay, section)
            );

            CREATE TABLE IF NOT EXISTS note_citations (
              id INTEGER PRIMARY KEY,
              note_id INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
              source_doc_id INTEGER REFERENCES source_docs(id) ON DELETE SET NULL,
              volume TEXT NOT NULL,
              essay TEXT NOT NULL,
              section TEXT NOT NULL,
              locator TEXT NOT NULL,
              user_summary TEXT NOT NULL,
              created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS note_citations_note_idx ON note_citations(note_id);
            CREATE INDEX IF NOT EXISTS note_citations_source_idx ON note_citations(source_doc_id);
            """
        )

        # Seed a minimal source catalog (placeholders only)
        existing = conn.execute("SELECT COUNT(1) AS c FROM source_docs").fetchone()["c"]
        if existing == 0:
            conn.execute(
                """
                INSERT INTO source_docs(volume, essay, section, title, body_text)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    "V1",
                    "[Essay Placeholder]",
                    "[Section Placeholder]",
                    "[Source Placeholder Title]",
                    "[Source text placeholder. Provide your own licensed text externally; do not paste long copyrighted excerpts here.]\n\n§1 [Paragraph placeholder]\n\n§2 [Paragraph placeholder]\n\n§3 [Paragraph placeholder]",
                ),
            )


WIKILINK_RE = re.compile(r"\[\[([^\]|#]+)(?:#([^\]|]+))?(?:\|([^\]]+))?\]\]")


def parse_wikilinks(md: str) -> List[Tuple[str, Optional[str], Optional[str]]]:
    out: List[Tuple[str, Optional[str], Optional[str]]] = []
    for m in WIKILINK_RE.finditer(md):
        target = m.group(1).strip()
        anchor = (m.group(2) or "").strip() or None
        label = (m.group(3) or "").strip() or None
        if target:
            out.append((target, anchor, label))
    return out


def parse_tags(md: str) -> List[str]:
    tags: List[str] = []
    for token in md.split():
        if token.startswith("#") and len(token) > 1:
            tag = token[1:].strip().strip(",.;:()[]{}\"'“”‘’")
            if tag and tag not in tags and len(tag) <= 32:
                tags.append(tag)
    return tags


def upsert_tags(conn: sqlite3.Connection, names: List[str]) -> List[int]:
    ids: List[int] = []
    for name in names:
        conn.execute("INSERT OR IGNORE INTO tags(name) VALUES (?)", (name,))
        row = conn.execute("SELECT id FROM tags WHERE name = ?", (name,)).fetchone()
        if row is not None:
            ids.append(int(row["id"]))
    return ids


def resolve_link_targets(conn: sqlite3.Connection, links: List[Tuple[str, Optional[str], Optional[str]]]) -> Dict[str, Optional[int]]:
    # Best-effort resolution by title
    mapping: Dict[str, Optional[int]] = {}
    for target_title, _, _ in links:
        if target_title in mapping:
            continue
        row = conn.execute("SELECT id FROM notes WHERE title = ?", (target_title,)).fetchone()
        mapping[target_title] = int(row["id"]) if row is not None else None
    return mapping


class NoteUpsert(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body_md: str = Field(default="")


class NoteOut(BaseModel):
    id: int
    title: str
    body_md: str
    created_at: str
    updated_at: str


class SearchHit(BaseModel):
    id: int
    title: str
    updated_at: str
    snippet: str


class CitationCreate(BaseModel):
    source_doc_id: Optional[int] = None
    volume: str
    essay: str
    section: str
    locator: str
    user_summary: str = Field(min_length=1, max_length=2000)


class CitationOut(BaseModel):
    id: int
    note_id: int
    source_doc_id: Optional[int]
    volume: str
    essay: str
    section: str
    locator: str
    user_summary: str
    created_at: str


class SourceDocOut(BaseModel):
    id: int
    volume: str
    essay: str
    section: str
    title: str
    body_text: Optional[str]


app = FastAPI(title="maoxuan-notes API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"] ,
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup() -> None:
    init_db()


@app.get("/api/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/api/notes", response_model=List[NoteOut])
def list_notes(limit: int = Query(default=50, ge=1, le=200)) -> List[NoteOut]:
    with db_conn() as conn:
        rows = conn.execute(
            "SELECT id, title, body_md, created_at, updated_at FROM notes ORDER BY updated_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [NoteOut(**dict(r)) for r in rows]


@app.post("/api/notes", response_model=NoteOut)
def create_note(payload: NoteUpsert) -> NoteOut:
    now = _utc_now_iso()
    with db_conn() as conn:
        conn.execute(
            "INSERT INTO notes(title, body_md, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (payload.title.strip(), payload.body_md, now, now),
        )
        note_id = int(conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"])

        _reindex_note_relations(conn, note_id, payload.body_md)

        # Resolve existing "ghost" links pointing to this title
        conn.execute(
            "UPDATE note_links SET target_note_id = ? WHERE target_note_id IS NULL AND target_title = ?",
            (note_id, payload.title.strip()),
        )

        row = conn.execute(
            "SELECT id, title, body_md, created_at, updated_at FROM notes WHERE id = ?",
            (note_id,),
        ).fetchone()
        return NoteOut(**dict(row))


@app.get("/api/notes/{note_id}", response_model=NoteOut)
def get_note(note_id: int) -> NoteOut:
    with db_conn() as conn:
        row = conn.execute(
            "SELECT id, title, body_md, created_at, updated_at FROM notes WHERE id = ?",
            (note_id,),
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="note not found")
        return NoteOut(**dict(row))


@app.put("/api/notes/{note_id}", response_model=NoteOut)
def update_note(note_id: int, payload: NoteUpsert) -> NoteOut:
    now = _utc_now_iso()
    with db_conn() as conn:
        exists = conn.execute("SELECT 1 FROM notes WHERE id = ?", (note_id,)).fetchone()
        if exists is None:
            raise HTTPException(status_code=404, detail="note not found")
        conn.execute(
            "UPDATE notes SET title = ?, body_md = ?, updated_at = ? WHERE id = ?",
            (payload.title.strip(), payload.body_md, now, note_id),
        )
        _reindex_note_relations(conn, note_id, payload.body_md)
        row = conn.execute(
            "SELECT id, title, body_md, created_at, updated_at FROM notes WHERE id = ?",
            (note_id,),
        ).fetchone()
        return NoteOut(**dict(row))


@app.delete("/api/notes/{note_id}")
def delete_note(note_id: int) -> Dict[str, Any]:
    with db_conn() as conn:
        conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    return {"ok": True}


@app.get("/api/notes/{note_id}/backlinks")
def backlinks(note_id: int) -> List[Dict[str, Any]]:
    with db_conn() as conn:
        rows = conn.execute(
            """
            SELECT nl.id AS link_id, nl.source_note_id, n.title AS source_title, nl.anchor, nl.label
            FROM note_links nl
            JOIN notes n ON n.id = nl.source_note_id
            WHERE nl.target_note_id = ?
            ORDER BY n.updated_at DESC
            """,
            (note_id,),
        ).fetchall()
        return [dict(r) for r in rows]


@app.get("/api/search", response_model=List[SearchHit])
def search(q: str = Query(min_length=1, max_length=200), limit: int = Query(default=50, ge=1, le=200)) -> List[SearchHit]:
    with db_conn() as conn:
        try:
            rows = conn.execute(
                """
                SELECT n.id, n.title, n.updated_at,
                       snippet(notes_fts, 1, '[', ']', '...', 12) AS snippet
                FROM notes_fts
                JOIN notes n ON n.id = notes_fts.rowid
                WHERE notes_fts MATCH ?
                ORDER BY bm25(notes_fts)
                LIMIT ?
                """,
                (q, limit),
            ).fetchall()
        except sqlite3.OperationalError as e:
            raise HTTPException(status_code=400, detail=f"invalid search query: {e}")

        return [SearchHit(**dict(r)) for r in rows]


@app.get("/api/sources", response_model=List[SourceDocOut])
def list_sources(limit: int = Query(default=200, ge=1, le=500)) -> List[SourceDocOut]:
    with db_conn() as conn:
        rows = conn.execute(
            "SELECT id, volume, essay, section, title, body_text FROM source_docs ORDER BY volume, essay, section LIMIT ?",
            (limit,),
        ).fetchall()
        return [SourceDocOut(**dict(r)) for r in rows]


@app.get("/api/sources/{source_id}", response_model=SourceDocOut)
def get_source(source_id: int) -> SourceDocOut:
    with db_conn() as conn:
        row = conn.execute(
            "SELECT id, volume, essay, section, title, body_text FROM source_docs WHERE id = ?",
            (source_id,),
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="source not found")
        return SourceDocOut(**dict(row))


@app.get("/api/notes/{note_id}/citations", response_model=List[CitationOut])
def list_citations(note_id: int) -> List[CitationOut]:
    with db_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, note_id, source_doc_id, volume, essay, section, locator, user_summary, created_at
            FROM note_citations
            WHERE note_id = ?
            ORDER BY created_at DESC
            """,
            (note_id,),
        ).fetchall()
        return [CitationOut(**dict(r)) for r in rows]


@app.post("/api/notes/{note_id}/citations", response_model=CitationOut)
def create_citation(note_id: int, payload: CitationCreate) -> CitationOut:
    now = _utc_now_iso()
    with db_conn() as conn:
        exists = conn.execute("SELECT 1 FROM notes WHERE id = ?", (note_id,)).fetchone()
        if exists is None:
            raise HTTPException(status_code=404, detail="note not found")

        conn.execute(
            """
            INSERT INTO note_citations(note_id, source_doc_id, volume, essay, section, locator, user_summary, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                note_id,
                payload.source_doc_id,
                payload.volume,
                payload.essay,
                payload.section,
                payload.locator,
                payload.user_summary,
                now,
            ),
        )
        cid = int(conn.execute("SELECT last_insert_rowid() AS id").fetchone()["id"])
        row = conn.execute(
            """
            SELECT id, note_id, source_doc_id, volume, essay, section, locator, user_summary, created_at
            FROM note_citations WHERE id = ?
            """,
            (cid,),
        ).fetchone()
        return CitationOut(**dict(row))


@app.get("/api/export/json")
def export_json() -> Dict[str, Any]:
    with db_conn() as conn:
        notes = [dict(r) for r in conn.execute("SELECT * FROM notes ORDER BY updated_at DESC").fetchall()]
        tags = [dict(r) for r in conn.execute("SELECT * FROM tags ORDER BY name").fetchall()]
        concepts = [dict(r) for r in conn.execute("SELECT * FROM concepts ORDER BY name").fetchall()]
        note_tags = [dict(r) for r in conn.execute("SELECT * FROM note_tags").fetchall()]
        note_concepts = [dict(r) for r in conn.execute("SELECT * FROM note_concepts").fetchall()]
        note_links = [dict(r) for r in conn.execute("SELECT * FROM note_links").fetchall()]
        sources = [dict(r) for r in conn.execute("SELECT * FROM source_docs").fetchall()]
        citations = [dict(r) for r in conn.execute("SELECT * FROM note_citations").fetchall()]

    return {
        "schema_version": 1,
        "exported_at": _utc_now_iso(),
        "notes": notes,
        "tags": tags,
        "concepts": concepts,
        "note_tags": note_tags,
        "note_concepts": note_concepts,
        "note_links": note_links,
        "sources": sources,
        "citations": citations,
    }


def _reindex_note_relations(conn: sqlite3.Connection, note_id: int, body_md: str) -> None:
    # tags
    tags = parse_tags(body_md)
    tag_ids = upsert_tags(conn, tags)
    conn.execute("DELETE FROM note_tags WHERE note_id = ?", (note_id,))
    for tid in tag_ids:
        conn.execute("INSERT OR IGNORE INTO note_tags(note_id, tag_id) VALUES (?, ?)", (note_id, tid))

    # links
    links = parse_wikilinks(body_md)
    resolved = resolve_link_targets(conn, links)
    conn.execute("DELETE FROM note_links WHERE source_note_id = ?", (note_id,))
    now = _utc_now_iso()
    for target_title, anchor, label in links:
        conn.execute(
            """
            INSERT INTO note_links(source_note_id, target_title, target_note_id, anchor, label, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                note_id,
                target_title,
                resolved.get(target_title),
                anchor,
                label,
                now,
            ),
        )
