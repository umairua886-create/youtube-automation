"""Run the whole pipeline end to end.

    python -m pipeline.run                 # research -> script -> voice -> visuals -> video -> upload
    python -m pipeline.run --no-upload     # everything except the upload (safe test)
    python -m pipeline.run --topic "..."   # skip trend research
    python -m pipeline.run --analytics     # only refresh analytics
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone

from . import analytics, history
from .assemble import assemble, concat_audio, frame_size, render_scene, thumbnail
from .captions import write_ass, write_srt
from .config import OUTPUT_DIR, Secrets, load_config
from .research import TopicChoice, choose_topic
from .script import write_script
from .tts import Word, synthesize
from .upload import upload_video
from .visuals import fetch_scene_clips


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:50] or "video"


def make_video(cfg: dict, secrets: Secrets, topic_override: str | None, upload: bool) -> dict:
    secrets.require("anthropic_api_key")
    if cfg["visuals"]["provider"] == "higgsfield":
        secrets.require("higgsfield_api_key_id", "higgsfield_api_key_secret")
    else:
        secrets.require("pexels_api_key")

    # 1. research
    if topic_override:
        topic = TopicChoice(topic=topic_override, angle="", working_title=topic_override,
                            why_now="manual", search_keywords=[topic_override])
    else:
        topic = choose_topic(cfg, secrets)
    print(f"[research] topic: {topic.topic}")

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    work = OUTPUT_DIR / f"{stamp}-{slug(topic.topic)}"
    work.mkdir(parents=True, exist_ok=True)

    # 2. script
    script = write_script(cfg, topic)
    (work / "script.json").write_text(script.model_dump_json(indent=2), encoding="utf-8")
    print(f"[script] {script.title} ({len(script.scenes)} scenes)")

    # 3. voice, scene by scene so each clip matches its narration length
    audios, all_words, offset = [], [], 0.0
    for i, scene in enumerate(script.scenes):
        a = synthesize(scene.narration, cfg, secrets, work / f"voice_{i:03d}.mp3")
        audios.append(a)
        all_words += [Word(w.text, w.start + offset, w.end + offset) for w in a.words]
        offset += a.duration
    narration = concat_audio([a.path for a in audios], work / "narration.wav")
    print(f"[voice] {offset:.0f}s of narration")

    # 4. visuals
    clips = fetch_scene_clips(script.scenes, [a.duration for a in audios], topic.search_keywords, cfg, secrets, work)

    # 5. captions + assembly
    w, h = frame_size(cfg)
    srt = write_srt(all_words, work / "captions.srt")
    ass = write_ass(all_words, work / "burn.ass", w, h, cfg["video"]["caption_words_per_line"]) \
        if cfg["video"]["burn_in_captions"] else None
    scenes = [render_scene(c, a.duration, work / f"scene_{i:03d}.mp4", w, h, cfg["video"]["fps"])
              for i, (c, a) in enumerate(zip(clips, audios))]
    final = assemble(scenes, narration, work / "final.mp4", cfg, ass)
    thumb = thumbnail(final, script.thumbnail_text, work / "thumbnail.jpg", cfg)
    print(f"[assemble] {final}")

    entry = {"topic": topic.topic, "title": script.title, "workdir": str(work.name), "duration": round(offset, 1)}

    # 6. upload
    if upload:
        entry["video_id"] = upload_video(final, srt, thumb, script, cfg, secrets)
    history.add(entry)
    return entry


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--config", default=None)
    p.add_argument("--topic", default=None)
    p.add_argument("--no-upload", action="store_true")
    p.add_argument("--analytics", action="store_true", help="only refresh analytics")
    args = p.parse_args()

    cfg, secrets = load_config(args.config), Secrets.from_env()
    if args.analytics:
        analytics.refresh(cfg, secrets)
        return
    if "TODO" in cfg["channel"]["niche"] and not args.topic:
        raise SystemExit("Set channel.niche in config/channel.yaml first (or pass --topic).")
    for _ in range(cfg["schedule"]["videos_per_run"]):
        print(json.dumps(make_video(cfg, secrets, args.topic, upload=not args.no_upload), indent=2))


if __name__ == "__main__":
    main()
