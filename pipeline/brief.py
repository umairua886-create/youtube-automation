"""Subscription mode: Claude Code (in GitHub Actions) plans the video.

Stage "brief" writes output/current/brief.md with everything Claude needs.
The claude-code-action step reads it and writes output/current/plan.json.
Stage "produce" validates plan.json and builds the video from it.
"""
from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel

from . import research, script
from .config import OUTPUT_DIR, Secrets
from .research import TopicChoice
from .script import VideoScript

CURRENT = OUTPUT_DIR / "current"
BRIEF = CURRENT / "brief.md"
PLAN = CURRENT / "plan.json"


class VideoPlan(BaseModel):
    topic: TopicChoice
    script: VideoScript


def write_brief(cfg: dict, secrets: Secrets, topic_override: str | None = None) -> Path:
    CURRENT.mkdir(parents=True, exist_ok=True)
    PLAN.unlink(missing_ok=True)
    if topic_override:
        part1 = f"The topic is fixed: {topic_override!r}. Fill `topic` for it (angle, working_title, why_now, search_keywords)."
    else:
        part1 = research.build_prompt(cfg, secrets)
    part2 = script.build_prompt(cfg, "Use the topic, angle and working title you chose in part 1.")
    schema = json.dumps(VideoPlan.model_json_schema(), indent=2)
    BRIEF.write_text(f"""# Video brief

You are planning one video for an automated faceless YouTube channel.
Do both parts, then write the result as a single JSON object to
`{PLAN.relative_to(OUTPUT_DIR.parent)}`. Write only that file. Do not edit
any other file and do not run commands.

## Part 1: choose the topic ({research.SYSTEM})

{part1}

## Part 2: write the script

{script.SYSTEM}

{part2}

## Output format

The file must be valid JSON matching this JSON Schema exactly
(`topic` is part 1, `script` is part 2):

```json
{schema}
```
""", encoding="utf-8")
    print(f"[brief] wrote {BRIEF}")
    return BRIEF


def read_plan() -> VideoPlan:
    if not PLAN.exists():
        raise SystemExit(f"{PLAN} was not created. Check the Claude step's log.")
    return VideoPlan.model_validate_json(PLAN.read_text(encoding="utf-8"))
