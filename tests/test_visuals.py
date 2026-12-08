"""Higgsfield flow with the HTTP layer faked: submit, poll, download,
the AI-seconds budget, and the Pexels fallback."""
from types import SimpleNamespace

import pipeline.visuals as v
from pipeline.config import Secrets, load_config


class Resp:
    def __init__(self, data=None, content=b"mp4"):
        self._d, self._c = data, content
    def raise_for_status(self): pass
    def json(self): return self._d
    def iter_content(self, n): yield self._c
    def __enter__(self): return self
    def __exit__(self, *a): pass


def test_budget_and_fallback(tmp_path, monkeypatch):
    cfg = load_config()
    cfg["video"]["format"] = "short"
    cfg["visuals"]["higgsfield"]["max_ai_seconds_per_video"] = 10
    secrets = Secrets(*(["x"] * 8))
    posts, polls = [], {"n": 0}

    def post(url, headers, json, timeout):
        posts.append((url, json))
        assert headers["Authorization"] == "Key x:x"
        return Resp({"status": "queued", "request_id": "r1", "status_url": "https://hf/status"})

    def get(url, headers=None, params=None, timeout=None, stream=False):
        if url == "https://hf/status":
            polls["n"] += 1
            return Resp({"status": "in_progress"} if polls["n"] == 1 else {"status": "completed", "video": {"url": "https://hf/out.mp4"}})
        if url == v.PEXELS_SEARCH:
            return Resp({"videos": [{"id": 7, "video_files": [{"file_type": "video/mp4", "width": 1920, "height": 1080, "link": "https://px/a.mp4"}]}]})
        return Resp()

    monkeypatch.setattr(v.requests, "post", post)
    monkeypatch.setattr(v.requests, "get", get)
    monkeypatch.setattr(v.time, "sleep", lambda s: None)

    scenes = [SimpleNamespace(visual_prompt=f"shot {i}", visual_query=f"q{i}") for i in range(3)]
    paths = v.fetch_scene_clips(scenes, [4.2, 4.0, 6.0], ["fallback"], cfg, secrets, tmp_path)

    assert len(paths) == 3 and all(p.exists() for p in paths)
    # 5s + 4s fit the 10s budget; the third scene (6s) falls back to stock
    assert [p[1]["duration"] for p in posts] == [5, 4]
    assert posts[0][0].endswith("/kling-video/v3.0/std/text-to-video")
    assert posts[0][1]["aspect_ratio"] == "9:16" and posts[0][1]["sound"] == "off"
