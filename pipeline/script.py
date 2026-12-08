"""Stage 2: Claude writes the script, split into scenes, plus upload metadata."""
from __future__ import annotations

from pydantic import BaseModel

from . import history
from .llm import ask_structured
from .research import TopicChoice


class Scene(BaseModel):
    narration: str
    visual_prompt: str  # 1-3 sentence shot description for AI video generation
    visual_query: str   # 2-5 words to search stock footage (fallback)


class VideoScript(BaseModel):
    title: str            # <= 100 chars, no clickbait lies
    description: str      # 2-4 short paragraphs, ends with 3 hashtags
    tags: list[str]
    hook: str             # first line spoken, must grab attention in 3 seconds
    scenes: list[Scene]
    thumbnail_text: str   # 2-4 punchy words


SYSTEM = """You write scripts for a faceless narrated YouTube channel.
Write for the ear: short sentences, concrete facts, no stage directions,
no "[music]" cues, no emojis in narration. Every claim must be accurate and
well established; if unsure, leave it out. Never invent statistics."""


def build_prompt(cfg: dict, topic_block: str) -> str:
    ch, v = cfg["channel"], cfg["video"]
    words = int(v["target_length_seconds"] * 2.5)  # ~150 spoken words per minute
    learnings = "\n".join(
        f"- '{w['title']}' kept {w['stats'].get('averageViewPercentage', '?')}% of viewers"
        for w in history.top_performers(cfg["analytics"]["top_n_for_feedback"])
    ) or "- none yet"
    return f"""{topic_block}
Niche: {ch['niche']}  |  Audience: {ch['audience']}  |  Tone: {ch['tone']}
Language: {ch['language']}
Format: {v['format']} ({'vertical Short, under 60 seconds' if v['format'] == 'short' else 'landscape'})
Target narration length: about {words} words in total.

What has held viewers best on this channel:
{learnings}

Write the full script as scenes of 1-3 sentences each. The first scene is the
hook. The last scene ends with a one-line call to subscribe.
For each scene:
- visual_prompt: one cinematic shot for an AI video model. Describe subject,
  setting, camera movement, lighting and mood. One continuous shot, no
  on-screen text, no logos, no real people's names or likenesses.
- visual_query: 2-5 generic words to find matching stock footage."""


def write_script(cfg: dict, topic: TopicChoice) -> VideoScript:
    block = f"Topic: {topic.topic}\nAngle: {topic.angle}\nWorking title: {topic.working_title}"
    return ask_structured(cfg, SYSTEM, build_prompt(cfg, block), VideoScript)
