"""Subscription mode: the brief is written and a plan file round-trips."""
import json

import pipeline.brief as b
from pipeline.config import Secrets, load_config


def test_brief_and_plan(tmp_path, monkeypatch):
    monkeypatch.setattr(b, "CURRENT", tmp_path)
    monkeypatch.setattr(b, "BRIEF", tmp_path / "brief.md")
    monkeypatch.setattr(b, "PLAN", tmp_path / "plan.json")
    monkeypatch.setattr(b, "OUTPUT_DIR", tmp_path.parent)
    cfg = load_config()
    cfg["channel"]["niche"] = "space facts"
    brief = b.write_brief(cfg, Secrets(*([None] * 8)))  # no YouTube keys: research degrades gracefully
    text = brief.read_text()
    assert "space facts" in text and '"visual_prompt"' in text and "plan.json" in text

    plan = {
        "topic": {"topic": "t", "angle": "a", "working_title": "w", "why_now": "n", "search_keywords": ["k"]},
        "script": {"title": "T", "description": "D", "tags": ["x"], "hook": "H", "thumbnail_text": "TT",
                   "scenes": [{"narration": "N", "visual_prompt": "P", "visual_query": "Q"}]},
    }
    (tmp_path / "plan.json").write_text(json.dumps(plan))
    assert b.read_plan().script.scenes[0].visual_prompt == "P"
