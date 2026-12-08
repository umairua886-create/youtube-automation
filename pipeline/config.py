"""Load channel config and secrets."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "output"
HISTORY_FILE = DATA_DIR / "history.json"


def load_config(path: str | os.PathLike | None = None) -> dict:
    path = Path(path) if path else ROOT / "config" / "channel.yaml"
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


@dataclass
class Secrets:
    anthropic_api_key: str | None
    pexels_api_key: str | None
    elevenlabs_api_key: str | None
    higgsfield_api_key_id: str | None
    higgsfield_api_key_secret: str | None
    youtube_client_id: str | None
    youtube_client_secret: str | None
    youtube_refresh_token: str | None

    @classmethod
    def from_env(cls) -> "Secrets":
        try:  # local runs can use a .env file; GitHub Actions uses repo secrets
            from dotenv import load_dotenv

            load_dotenv(ROOT / ".env")
        except ImportError:
            pass
        g = os.environ.get
        return cls(
            anthropic_api_key=g("ANTHROPIC_API_KEY"),
            pexels_api_key=g("PEXELS_API_KEY"),
            elevenlabs_api_key=g("ELEVENLABS_API_KEY"),
            higgsfield_api_key_id=g("HIGGSFIELD_API_KEY_ID"),
            higgsfield_api_key_secret=g("HIGGSFIELD_API_KEY_SECRET"),
            youtube_client_id=g("YOUTUBE_CLIENT_ID"),
            youtube_client_secret=g("YOUTUBE_CLIENT_SECRET"),
            youtube_refresh_token=g("YOUTUBE_REFRESH_TOKEN"),
        )

    def require(self, *names: str) -> None:
        missing = [n for n in names if not getattr(self, n)]
        if missing:
            raise SystemExit(
                "Missing secrets: " + ", ".join(n.upper() for n in missing)
                + ". See SETUP.md."
            )
