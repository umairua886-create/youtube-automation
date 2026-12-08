"""Stage 7: analytics feedback loop.

Pulls per-video stats from the YouTube Analytics API into data/history.json.
research.py and script.py read the top performers back on the next run.
"""
from __future__ import annotations

from datetime import date, timedelta

from . import history
from .config import Secrets
from .youtube_auth import analytics

METRICS = "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,subscribersGained"


def refresh(cfg: dict, secrets: Secrets) -> int:
    items = history.load()
    ids = [i["video_id"] for i in items if i.get("video_id")]
    if not ids:
        print("[analytics] no uploaded videos yet")
        return 0
    api = analytics(secrets)
    end = date.today()
    start = end - timedelta(days=max(cfg["analytics"]["lookback_days"], 365))
    stats: dict[str, dict] = {}
    for i in range(0, len(ids), 200):
        batch = ids[i:i + 200]
        resp = api.reports().query(
            ids="channel==MINE", startDate=start.isoformat(), endDate=end.isoformat(),
            metrics=METRICS, dimensions="video", filters="video==" + ",".join(batch),
            maxResults=200,
        ).execute()
        cols = [c["name"] for c in resp.get("columnHeaders", [])]
        for row in resp.get("rows", []):
            rec = dict(zip(cols, row))
            stats[rec.pop("video")] = rec
    for item in items:
        if item.get("video_id") in stats:
            item["stats"] = stats[item["video_id"]]
    history.save(items)
    print(f"[analytics] updated {len(stats)} videos")
    return len(stats)
