# Faceless YouTube automation

A hands-off pipeline that researches a topic, writes a script with Claude,
voices it, generates AI video (Higgsfield) with stock footage as fallback, burns in captions, uploads
to YouTube with an SRT caption track and AI disclosure, and learns from
analytics. GitHub Actions runs it on a schedule.

**First time? Read [SETUP.md](SETUP.md)** for the accounts and keys.

## Pipeline

| Stage | File | What it does |
|---|---|---|
| 1. Research | `pipeline/research.py` | Recent top videos in the niche + our best performers; Claude picks a fresh topic |
| 2. Script | `pipeline/script.py`, `brief.py` | Claude writes scenes, AI shot prompts, title, description, tags, thumbnail text. Runs through Claude Code with your Claude plan (default) or the Claude API |
| 3. Voice | `pipeline/tts.py` | Edge TTS (free) or ElevenLabs, per scene, with word timings |
| 4. Visuals | `pipeline/visuals.py` | Higgsfield AI video per scene (capped per video), Pexels stock as fallback |
| 5. Assembly | `pipeline/assemble.py`, `captions.py` | FFmpeg: crop/loop clips, narration, burned captions, thumbnail |
| 6. Upload | `pipeline/upload.py` | YouTube Data API: video, metadata, `containsSyntheticMedia`, SRT, thumbnail |
| 7. Analytics | `pipeline/analytics.py` | YouTube Analytics into `data/history.json`, fed back to stages 1-2 |

Orchestrator: `python -m pipeline.run [--stage brief|produce] [--no-upload] [--topic "..."] [--analytics]`

## Configuration

Everything is in [`config/channel.yaml`](config/channel.yaml): niche, tone,
long vs Shorts, length, voice, privacy, category, Claude model and effort.
Posting frequency is the cron line in `.github/workflows/publish.yml`.

## Schedules

- `publish.yml`: daily 14:00 UTC, plus a manual **Run workflow** button.
- `analytics.yml`: daily 06:00 UTC.
- Both stay off until the repo variable `PIPELINE_ENABLED` is `true`.
- `test.yml`: offline FFmpeg smoke test on every push.

## Things to know

- Unaudited API projects can only upload **Private** videos. See SETUP.md.
- `containsSyntheticMedia: true` is set on every upload (YouTube's altered or
  synthetic content disclosure). Leave it on while the voice is AI.
- YouTube's monetization rules penalise mass-produced, repetitive content.
  Varied topics and real information matter more than volume.
