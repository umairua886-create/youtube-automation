"""Stage 1: trend research.

Pulls recent high-view videos for the niche from YouTube, mixes in what has
worked on our own channel, and lets Claude pick one fresh topic.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from pydantic import BaseModel

from . import history
from .config import Secrets
from .llm import ask_structured
from .youtube_auth import youtube


class TopicChoice(BaseModel):
    topic: str
    angle: str
    working_title: str
    why_now: str
    search_keywords: list[str]


def fetch_trending(cfg: dict, secrets: Secrets) -> list[dict]:
    """Recent popular videos for the niche keywords (search.list costs 100 quota units)."""
    ch, rs = cfg["channel"], cfg["research"]
    yt = youtube(secrets)
    since = (datetime.now(timezone.utc) - timedelta(days=rs["lookback_days"])).strftime("%Y-%m-%dT%H:%M:%SZ")
    query = " | ".join(ch.get("seed_keywords") or [ch["niche"]])
    found = yt.search().list(
        part="snippet", q=query, type="video", order="viewCount",
        publishedAfter=since, maxResults=rs["candidates_to_consider"],
        relevanceLanguage=ch.get("language", "en"),
    ).execute()
    ids = [i["id"]["videoId"] for i in found.get("items", [])]
    if not ids:
        return []
    stats = yt.videos().list(part="snippet,statistics", id=",".join(ids)).execute()
    return [
        {
            "title": v["snippet"]["title"],
            "channel": v["snippet"]["channelTitle"],
            "views": int(v["statistics"].get("viewCount", 0)),
        }
        for v in stats.get("items", [])
    ]


def build_prompt(cfg: dict, secrets: Secrets, trending: list[dict] | None = None) -> str:
    ch = cfg["channel"]
    if trending is None:
        try:
            trending = fetch_trending(cfg, secrets)
        except (Exception, SystemExit) as e:  # research is best-effort; Claude can still pick a topic
            print(f"[research] trend fetch failed, continuing without it: {e}")
            trending = []

    winners = history.top_performers(cfg["analytics"]["top_n_for_feedback"])
    trend_lines = "\n".join(f"- {t['title']} ({t['views']:,} views, {t['channel']})" for t in trending) or "- (none fetched)"
    win_lines = "\n".join(
        f"- {w['title']}: {w['stats'].get('views', 0):,} views, "
        f"{w['stats'].get('averageViewPercentage', '?')}% avg viewed"
        for w in winners
    ) or "- (no published history yet)"
    past = "\n".join(f"- {t}" for t in history.recent_topics()) or "- (none)"

    prompt = f"""Pick the next video topic for a faceless YouTube channel.

Niche: {ch['niche']}
Audience: {ch['audience']}
Format: {cfg['video']['format']} video, about {cfg['video']['target_length_seconds']} seconds

Trending in this niche over the last {cfg['research']['lookback_days']} days:
{trend_lines}

Our best-performing videos so far:
{win_lines}

Topics we already covered (do not repeat):
{past}

Choose one topic with real search demand that we have not covered, with a
distinct angle rather than a copy of a trending video. search_keywords are
3-6 short phrases for finding stock footage."""
    return prompt


SYSTEM = "You are a YouTube content strategist."


def choose_topic(cfg: dict, secrets: Secrets, trending: list[dict] | None = None) -> TopicChoice:
    return ask_structured(cfg, SYSTEM, build_prompt(cfg, secrets, trending), TopicChoice)
