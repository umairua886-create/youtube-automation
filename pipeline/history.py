"""Tiny JSON store of every video produced, plus its analytics.

On GitHub Actions the workflow commits data/history.json back to the repo,
so the feedback loop survives between runs.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from .config import HISTORY_FILE


def load() -> list[dict]:
    if HISTORY_FILE.exists():
        return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    return []


def save(items: list[dict]) -> None:
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")


def add(entry: dict) -> None:
    items = load()
    entry.setdefault("created_at", datetime.now(timezone.utc).isoformat())
    items.append(entry)
    save(items)


def recent_topics(n: int = 50) -> list[str]:
    return [i["topic"] for i in load()[-n:] if i.get("topic")]


def top_performers(n: int = 5) -> list[dict]:
    with_stats = [i for i in load() if i.get("stats", {}).get("views") is not None]
    return sorted(with_stats, key=lambda i: i["stats"].get("views", 0), reverse=True)[:n]
