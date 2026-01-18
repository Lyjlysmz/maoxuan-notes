from __future__ import annotations

import json
import urllib.request

BASE = "http://127.0.0.1:8000/api"


def _req(method: str, path: str, body: dict | None = None) -> object:
    data = None
    headers = {"Content-Type": "application/json"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(f"{BASE}{path}", data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=5) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> int:
    health = _req("GET", "/health")
    note_a = _req(
        "POST",
        "/notes",
        {"title": "Docker Note A", "body_md": "Link to [[Docker Note B]] #dock"},
    )
    note_b = _req(
        "POST",
        "/notes",
        {"title": "Docker Note B", "body_md": "target"},
    )
    backlinks = _req("GET", f"/notes/{note_b['id']}/backlinks")

    out = {
        "health": health.get("status"),
        "noteA": note_a["id"],
        "noteB": note_b["id"],
        "backlinksCount": len(backlinks) if isinstance(backlinks, list) else None,
    }
    print(json.dumps(out, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
