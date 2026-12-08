"""Stage 3: voiceover. One audio file per scene, with word timings for captions.

Providers:
  edge        - Microsoft Edge neural voices via edge-tts. Free, no key.
  elevenlabs  - ElevenLabs API (more natural; needs ELEVENLABS_API_KEY).
"""
from __future__ import annotations

import asyncio
import base64
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

import requests

from .config import Secrets


@dataclass
class Word:
    text: str
    start: float  # seconds, relative to the start of the scene audio
    end: float


@dataclass
class SceneAudio:
    path: Path
    duration: float
    words: list[Word]


def probe_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(json.loads(out.stdout)["format"]["duration"])


async def _edge(text: str, voice: str, out: Path) -> list[Word]:
    import edge_tts

    words: list[Word] = []
    comm = edge_tts.Communicate(text, voice, boundary="WordBoundary")
    with open(out, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 1e7  # 100-nanosecond units
                words.append(Word(chunk["text"], start, start + chunk["duration"] / 1e7))
    return words


def _elevenlabs(text: str, cfg: dict, secrets: Secrets, out: Path) -> list[Word]:
    secrets.require("elevenlabs_api_key")
    voice_id = cfg["voice"]["elevenlabs_voice_id"]
    r = requests.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/with-timestamps",
        headers={"xi-api-key": secrets.elevenlabs_api_key},
        json={"text": text, "model_id": cfg["voice"]["elevenlabs_model"]},
        timeout=300,
    )
    r.raise_for_status()
    data = r.json()
    out.write_bytes(base64.b64decode(data["audio_base64"]))
    a = data["alignment"]
    words, cur, start = [], "", None
    for ch, s, e in zip(a["characters"], a["character_start_times_seconds"], a["character_end_times_seconds"]):
        if ch.isspace():
            if cur:
                words.append(Word(cur, start, prev_end))
            cur, start = "", None
            continue
        if start is None:
            start = s
        cur += ch
        prev_end = e
    if cur:
        words.append(Word(cur, start, prev_end))
    return words


def synthesize(text: str, cfg: dict, secrets: Secrets, out: Path) -> SceneAudio:
    provider = cfg["voice"]["provider"]
    if provider == "edge":
        words = asyncio.run(_edge(text, cfg["voice"]["edge_voice"], out))
    elif provider == "elevenlabs":
        words = _elevenlabs(text, cfg, secrets, out)
    else:
        raise ValueError(f"Unknown voice provider: {provider}")
    return SceneAudio(out, probe_duration(out), words)
