"""Offline smoke test: builds a short video from generated clips and a tone,
with burned-in captions. Needs ffmpeg, no API keys."""
import subprocess
from pathlib import Path

from pipeline.assemble import assemble, concat_audio, frame_size, render_scene, thumbnail
from pipeline.captions import write_ass, write_srt
from pipeline.config import load_config
from pipeline.tts import Word, probe_duration


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def test_end_to_end_assembly(tmp_path: Path):
    cfg = load_config()
    cfg["video"]["format"] = "short"
    w, h = frame_size(cfg)

    clips, audios = [], []
    for i in range(2):
        clip = tmp_path / f"clip{i}.mp4"
        ff("-f", "lavfi", "-i", "testsrc=size=640x360:rate=25:duration=1", clip.as_posix())
        audio = tmp_path / f"a{i}.mp3"
        ff("-f", "lavfi", "-i", f"sine=frequency={440 + i * 220}:duration=1.5", audio.as_posix())
        clips.append(clip)
        audios.append(audio)

    words = [Word(t, i * 0.4, i * 0.4 + 0.35) for i, t in enumerate("hello there this is a quick test.".split())]
    srt = write_srt(words, tmp_path / "c.srt")
    ass = write_ass(words, tmp_path / "c.ass", w, h, 3)
    assert "00:00:00,000 --> " in srt.read_text()

    narration = concat_audio(audios, tmp_path / "n.wav")
    scenes = [render_scene(c, 1.5, tmp_path / f"s{i}.mp4", w, h, 30) for i, c in enumerate(clips)]
    final = assemble(scenes, narration, tmp_path / "final.mp4", cfg, ass)
    assert abs(probe_duration(final) - 3.0) < 0.3
    assert thumbnail(final, "Test: it's ok", tmp_path / "t.jpg", cfg).exists()
