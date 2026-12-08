"""Stage 6: upload to YouTube with metadata, synthetic-content disclosure,
an SRT caption track, and a thumbnail."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

from .config import Secrets
from .script import VideoScript
from .youtube_auth import youtube


def upload_video(video: Path, srt: Path | None, thumb: Path | None, script: VideoScript,
                 cfg: dict, secrets: Secrets) -> str:
    up, sched = cfg["upload"], cfg["schedule"]
    yt = youtube(secrets)

    status = {
        "privacyStatus": sched["privacy_status"],
        "selfDeclaredMadeForKids": up["made_for_kids"],
        # YouTube's "altered or synthetic content" disclosure (AI voice / AI visuals).
        "containsSyntheticMedia": up["contains_synthetic_media"],
    }
    delay = sched.get("publish_delay_hours") or 0
    if delay > 0:
        status["privacyStatus"] = "private"  # required for scheduled publishing
        status["publishAt"] = (datetime.now(timezone.utc) + timedelta(hours=delay)).strftime("%Y-%m-%dT%H:%M:%SZ")

    description = script.description.strip() + "\n\nVisuals: AI-generated and stock footage (Pexels.com). Voice: AI narration."
    body = {
        "snippet": {
            "title": script.title[:100],
            "description": description[:5000],
            "tags": list(dict.fromkeys(up.get("default_tags", []) + script.tags))[:30],
            "categoryId": up["category_id"],
            "defaultLanguage": cfg["channel"]["language"],
            "defaultAudioLanguage": cfg["channel"]["language"],
        },
        "status": status,
    }
    request = yt.videos().insert(
        part="snippet,status", body=body,
        media_body=MediaFileUpload(str(video), mimetype="video/mp4", chunksize=8 << 20, resumable=True),
    )
    response = None
    while response is None:
        progress, response = request.next_chunk()
        if progress:
            print(f"[upload] {int(progress.progress() * 100)}%")
    video_id = response["id"]
    print(f"[upload] done: https://youtu.be/{video_id}")

    if srt and up.get("upload_captions", True):
        yt.captions().insert(
            part="snippet",
            body={"snippet": {"videoId": video_id, "language": cfg["channel"]["language"], "name": "", "isDraft": False}},
            media_body=MediaFileUpload(str(srt), mimetype="application/octet-stream"),
        ).execute()
        print("[upload] captions attached")

    if thumb:
        try:  # custom thumbnails need a phone-verified channel
            yt.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(str(thumb))).execute()
        except HttpError as e:
            print(f"[upload] thumbnail skipped: {e}")
    return video_id
