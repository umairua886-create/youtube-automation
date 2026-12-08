"""Stage 4: visuals. Free stock footage from Pexels (attribution not required,
but we credit Pexels in the description anyway)."""
from __future__ import annotations

from pathlib import Path

import requests

from .config import Secrets

PEXELS_SEARCH = "https://api.pexels.com/videos/search"


def find_clip(query: str, cfg: dict, secrets: Secrets, used: set[int]) -> dict | None:
    secrets.require("pexels_api_key")
    vertical = cfg["video"]["format"] == "short"
    r = requests.get(
        PEXELS_SEARCH,
        headers={"Authorization": secrets.pexels_api_key},
        params={"query": query, "per_page": 15, "orientation": "portrait" if vertical else "landscape"},
        timeout=30,
    )
    r.raise_for_status()
    min_w = cfg["visuals"]["min_clip_width"]
    for video in r.json().get("videos", []):
        if video["id"] in used:
            continue
        files = [
            f for f in video["video_files"]
            if f.get("file_type") == "video/mp4" and (min(f["width"], f["height"]) if vertical else f["width"]) >= (720 if vertical else min_w)
        ]
        if not files:
            continue
        best = min(files, key=lambda f: f["width"] * f["height"])  # smallest that meets the bar
        used.add(video["id"])
        return {"id": video["id"], "url": best["link"], "author": video["user"]["name"]}
    return None


def download(url: str, out: Path) -> Path:
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(out, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    return out


def fetch_scene_clips(queries: list[str], fallback: list[str], cfg: dict, secrets: Secrets, workdir: Path) -> list[Path]:
    used: set[int] = set()
    paths = []
    for i, q in enumerate(queries):
        clip = None
        for attempt in [q, *fallback]:
            clip = find_clip(attempt, cfg, secrets, used)
            if clip:
                break
        if not clip:
            raise RuntimeError(f"No stock footage found for scene {i}: {q!r}")
        paths.append(download(clip["url"], workdir / f"clip_{i:03d}.mp4"))
    return paths
