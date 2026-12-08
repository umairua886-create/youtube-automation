# Accounts and API keys you need to create

You only do this once. At the end you will have 7 values to paste into
GitHub (step 7). Keep them private: anyone with them can post to your channel
or spend your credits.

| # | What | Pay? | Needed for |
|---|------|------|-----------|
| 1 | YouTube channel (verified) | Free | Somewhere to post |
| 2 | Google Cloud project + OAuth | Free | Uploading, captions, analytics |
| 3 | Claude subscription token | Your existing Claude plan | Topic choice and scripts |
| 4 | Higgsfield **API** balance + key | **Paid**, prepaid | AI video clips |
| 5 | Pexels API key | Free | Stock footage fallback |
| 6 | Voice | Free (Edge voices) | Narration |
| 7 | GitHub secrets | Free | Running it automatically |

## What it costs (Shorts, one a day)

Prices checked December 2026. Check the linked pages before you budget.

| Service | Price | Per Short (estimate) |
|---|---|---|
| Claude | Your existing plan, through Claude Code in GitHub Actions. Each run uses some of your plan's usage limits | $0 extra |
| [Higgsfield API](https://higgsfield.ai/pricing) | Prepaid dollar balance, $5 minimum, funds last 1 year. Kling 3.0 Standard 720p, no sound: about $0.07 per second | about $4-5 for a fully AI 55-second Short |
| Edge TTS (voice) | Free | $0 |
| Pexels | Free | $0 |
| YouTube Data + Analytics API | Free (daily quota) | $0 |
| GitHub Actions | Private repos get 2,000 free minutes a month | A run is about 10-25 minutes, so daily posting fits |

Rough monthly total for one Short a day: about **$120-150**, almost all
Higgsfield. To spend less, lower `visuals.higgsfield.max_ai_seconds_per_video`
in `config/channel.yaml` (the rest of each Short then uses free stock
footage), or try the cheaper `wan/v2.7/text-to-video` model.

**Higgsfield plans vs the API.** The Higgsfield website plans (Pro, Ultra,
Business and so on) and their credits only work on the website. Higgsfield
says the API is "a separate product with separate billing" and "runs on its
own account balance in US dollars", and a plan "changes nothing about API
access or rates". The pipeline uses the API, so it needs an API balance. Buy
a website plan only if you also want to make videos by hand.

---

## 1. YouTube channel

1. Sign in to YouTube with the Google account that should own the channel.
   A separate Google account just for this channel is a good idea.
2. Create the channel: profile picture, then **Create a channel**.
3. Verify it with your phone at <https://www.youtube.com/verify>. This unlocks
   videos longer than 15 minutes and custom thumbnails.

## 2. Google Cloud project (YouTube Data API + OAuth)

1. Go to <https://console.cloud.google.com/> and sign in with the **same**
   Google account as the channel.
2. Top bar, project picker, **New project**. Name it e.g. `yt-automation`. Create, then select it.
3. Left menu **APIs & Services > Library**. Search and **Enable** both:
   - **YouTube Data API v3**
   - **YouTube Analytics API**
4. Left menu **APIs & Services > OAuth consent screen** (it may be called
   **Google Auth Platform**). Click **Get started**:
   - App name: anything, e.g. `yt-automation`. Support email: your email.
   - Audience: **External**.
   - Contact email: your email. Agree and **Create**.
5. In **Audience**, under Test users, **Add users** and add the channel's Gmail address.
6. Still in **Audience**, click **Publish app** and confirm.
   This matters: while an app is in "Testing", Google expires the sign-in
   after 7 days and the pipeline would stop. You do **not** need Google's
   app verification for your own use; you'll just see an "unverified app"
   warning when you sign in, which is expected.
7. Go to **Clients** (or **Credentials**) > **Create client** (or **Create
   credentials > OAuth client ID**). Application type: **Desktop app**.
   Name: `pipeline`. Create, then **Download JSON**. Save it as
   `client_secret.json` (do not commit it; .gitignore already blocks it).
8. On your own computer, get the refresh token:
   ```bash
   pip install google-auth-oauthlib
   python scripts/get_youtube_token.py client_secret.json
   ```
   A browser opens. Sign in with the channel account. If it says "Google
   hasn't verified this app", click **Advanced > Go to yt-automation
   (unsafe)**; it's your own app. If you have several channels, pick this
   one. Tick all the permission boxes and continue.
   The script prints `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET` and
   `YOUTUBE_REFRESH_TOKEN`. Copy all three.

### Important: the API audit (uploads stay private until you pass it)

Google locks every video uploaded through an **unaudited** API project to
**Private**. To post publicly you have to request an audit:

1. Open the YouTube API Services form:
   <https://support.google.com/youtube/contact/yt_api_form> and choose the
   audit / quota extension request.
2. Describe it honestly: an internal tool that uploads videos to **your own
   channel only**, with the AI disclosure flag set. Link your channel.
3. Approval can take days to weeks. Until then the pipeline still works; the
   videos simply land as Private, so you can check quality first.

Default API quota is 10,000 units/day, enough for a few uploads a day.
The pipeline's cost per video is roughly: one upload, one caption upload,
one thumbnail, and one search for trend research.

## 3. Claude: use your existing subscription

The script and research step runs Claude Code inside GitHub Actions, signed
in with your Claude plan (Pro, Max, Team or Enterprise), so there's no
separate API bill. This is Anthropic's documented setup for the Claude Code
GitHub Action.

1. Install Claude Code on your computer: <https://code.claude.com/docs/en/setup>.
2. In a terminal, run:
   ```bash
   claude setup-token
   ```
   Sign in with the Claude account that has your plan. It prints a
   long-lived token. That's `CLAUDE_CODE_OAUTH_TOKEN`.
3. Install the Claude GitHub App on this repo if you haven't already:
   <https://github.com/apps/claude>.

Each video uses a small share of your plan's usage limits. If you hit the
limit, that day's run fails and the next scheduled run tries again.

**Alternative: pay-per-use API key.** Set `script.backend: api` in
`config/channel.yaml`, create a key at <https://platform.claude.com/>
(Settings > API keys, after adding billing credits), and save it as
`ANTHROPIC_API_KEY`. That costs about $0.10-0.30 per video.

## 4. Higgsfield API key (AI video)

1. Go to <https://higgsfield.ai/> and sign up or sign in.
2. Open the API / developer area (<https://open.higgsfield.ai/>; also
   linked from <https://docs.higgsfield.ai/>).
3. **Add balance**: top up at least $5 (about $130 covers a month of daily
   Shorts). This API balance is separate from the website plans; plan
   credits can't pay for API calls. Only successful generations are charged.
4. **Create an API key**. You get two parts, a **Key ID** and a **Key
   Secret**. These are `HIGGSFIELD_API_KEY_ID` and `HIGGSFIELD_API_KEY_SECRET`.
5. The model is set in `config/channel.yaml` under `visuals.higgsfield.endpoint`
   (default Kling 3.0 Standard text-to-video). The cap
   `max_ai_seconds_per_video` keeps each video's spend predictable; scenes
   over the cap, and any failed generations, use free Pexels footage.

## 5. Pexels API key (stock footage fallback)

1. Create a free account at <https://www.pexels.com/join/>.
2. Go to <https://www.pexels.com/api/new/>, fill in the short form
   (project: "personal YouTube automation"), and submit.
3. Your key appears on that page. This is `PEXELS_API_KEY`.
   The free limit is generous (around 200 requests/hour); one video uses ~10-20.

## 6. Voice (TTS)

Nothing to set up. The pipeline uses free Microsoft Edge neural voices
through `edge-tts`. Change the voice in `config/channel.yaml`
(`voice.edge_voice`). It's an unofficial endpoint, so it can occasionally
fail; ElevenLabs support is built in if you ever want to switch
(`voice.provider: elevenlabs` plus an `ELEVENLABS_API_KEY` secret).

## 7. Put the keys into GitHub

1. Open the repository on GitHub > **Settings > Secrets and variables > Actions**.
2. Under **Secrets**, click **New repository secret** for each:
   `CLAUDE_CODE_OAUTH_TOKEN`, `HIGGSFIELD_API_KEY_ID`,
   `HIGGSFIELD_API_KEY_SECRET`, `PEXELS_API_KEY`, `YOUTUBE_CLIENT_ID`,
   `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN`.
3. Test it: **Actions > Publish video > Run workflow**, untick "Upload",
   and give it a topic. Download the `output` artifact to watch the video.
4. When you're happy, go to the **Variables** tab and add
   `PIPELINE_ENABLED` = `true`. The daily schedule then runs on its own.

## For local runs

```bash
cp .env.example .env      # paste the same values in
pip install -r requirements.txt
python -m pipeline.run --stage brief --topic "why octopuses have three hearts"
claude -p "Read output/current/brief.md and follow it exactly." --allowedTools "Read,Write"   # writes output/current/plan.json
python -m pipeline.run --stage produce --no-upload --topic "why octopuses have three hearts"
```
You also need FFmpeg installed (`brew install ffmpeg`, `winget install ffmpeg`, or `apt install ffmpeg`).
