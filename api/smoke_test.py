from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.request


def _req(method: str, url: str, body: dict | None = None) -> object:
    data = None
    headers = {"Content-Type": "application/json"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=5) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> int:
    root = os.path.dirname(os.path.abspath(__file__))
    py = os.path.join(root, "..", ".venv", "Scripts", "python.exe")
    py = os.path.abspath(py)

    env = os.environ.copy()
    env["DATA_DIR"] = os.path.abspath(os.path.join(root, "..", "data"))
    env["DB_PATH"] = os.path.abspath(os.path.join(root, "..", "data", "app.sqlite"))
    env["CORS_ORIGINS"] = "http://localhost:5173"

    proc = subprocess.Popen(
        [py, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=root,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        for _ in range(40):
            try:
                health = _req("GET", "http://127.0.0.1:8000/api/health")
                if isinstance(health, dict) and health.get("status") == "ok":
                    break
            except Exception:
                time.sleep(0.1)
        else:
            raise RuntimeError("server did not start")

        note_a = _req(
            "POST",
            "http://127.0.0.1:8000/api/notes",
            {"title": "Test Note A", "body_md": "Link to [[Test Note B]] and tag #test"},
        )
        note_b = _req(
            "POST",
            "http://127.0.0.1:8000/api/notes",
            {"title": "Test Note B", "body_md": "Backlink target"},
        )
        backlinks = _req("GET", f"http://127.0.0.1:8000/api/notes/{note_b['id']}/backlinks")
        exported = _req("GET", "http://127.0.0.1:8000/api/export/json")

        out = {
            "health": "ok",
            "noteA": note_a["id"],
            "noteB": note_b["id"],
            "backlinksCount": len(backlinks) if isinstance(backlinks, list) else None,
            "exportNotes": len(exported.get("notes", [])) if isinstance(exported, dict) else None,
        }
        print(json.dumps(out, ensure_ascii=True))
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    raise SystemExit(main())
