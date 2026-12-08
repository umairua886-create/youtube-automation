"""Build authorized YouTube clients from a stored OAuth refresh token."""
from __future__ import annotations

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from .config import Secrets

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",   # captions + search
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]


def credentials(secrets: Secrets) -> Credentials:
    secrets.require("youtube_client_id", "youtube_client_secret", "youtube_refresh_token")
    return Credentials(
        token=None,
        refresh_token=secrets.youtube_refresh_token,
        client_id=secrets.youtube_client_id,
        client_secret=secrets.youtube_client_secret,
        token_uri="https://oauth2.googleapis.com/token",
        scopes=SCOPES,
    )


def youtube(secrets: Secrets):
    return build("youtube", "v3", credentials=credentials(secrets), cache_discovery=False)


def analytics(secrets: Secrets):
    return build("youtubeAnalytics", "v2", credentials=credentials(secrets), cache_discovery=False)
