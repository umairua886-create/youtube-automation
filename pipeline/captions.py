"""Build caption files from TTS word timings.

- captions.srt: sentence-length cues, uploaded to YouTube as the caption track.
- burn.ass:     short punchy cues (a few words) burned into the video.
"""
from __future__ import annotations

from pathlib import Path

from .tts import Word


def _ts_srt(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def _ts_ass(t: float) -> str:
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360_000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02}:{s:02}.{cs:02}"


def _chunks(words: list[Word], max_words: int, break_on_punct: bool) -> list[list[Word]]:
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or (break_on_punct and w.text[-1:] in ".?!"):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def write_srt(words: list[Word], path: Path, max_words: int = 12) -> Path:
    lines = []
    for i, c in enumerate(_chunks(words, max_words, True), 1):
        lines += [str(i), f"{_ts_srt(c[0].start)} --> {_ts_srt(c[-1].end)}", " ".join(w.text for w in c), ""]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def write_ass(words: list[Word], path: Path, width: int, height: int, words_per_line: int) -> Path:
    font_size = int(height * (0.045 if width > height else 0.055))
    margin_v = int(height * (0.08 if width > height else 0.25))
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,{font_size},&H00FFFFFF,&H0000FFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,4,1,2,60,60,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    chunks = _chunks(words, words_per_line, True)
    for i, c in enumerate(chunks):
        # hold each cue until the next one starts so captions don't flicker
        end = chunks[i + 1][0].start if i + 1 < len(chunks) else c[-1].end
        text = " ".join(w.text for w in c).replace("{", "(").replace("}", ")")
        events.append(f"Dialogue: 0,{_ts_ass(c[0].start)},{_ts_ass(end)},Default,,0,0,0,,{text}")
    path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return path
