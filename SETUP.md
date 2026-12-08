# Accounts and API keys you need to create

You only do this once. At the end you will have 6 values to paste into
GitHub (step 6). Keep them private: anyone with them can post to your channel
or spend your credits.

| # | What | Cost | Needed for |
|---|------|------|-----------|
| 1 | YouTube channel (verified) | Free | Somewhere to post |
| 2 | Google Cloud project + OAuth | Free | Uploading, captions, analytics |
| 3 | Anthropic API key | Pay per use | Topic choice and scripts |
| 4 | Pexels API key | Free | Stock footage |
| 5 | ElevenLabs API key (optional) | Free tier, then paid | Better-sounding voice |
| 6 | GitHub secrets | Free | Running it automatically |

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

## 3. Anthropic API key

1. Go to <https://platform.claude.com/> (the Claude Console) and create an
   account. This is separate from a claude.ai subscription.
2. **Settings > Billing**: add a payment method and some credits (start with $5-10).
3. **Settings > API keys > Create key**. Name it `yt-pipeline`. Copy it now
   (it's shown once). This is `ANTHROPIC_API_KEY`.
4. Optional: **Settings > Limits** lets you set a monthly spend cap.

## 4. Pexels API key (stock footage)

1. Create a free account at <https://www.pexels.com/join/>.
2. Go to <https://www.pexels.com/api/new/>, fill in the short form
   (project: "personal YouTube automation"), and submit.
3. Your key appears on that page. This is `PEXELS_API_KEY`.
   The free limit is generous (around 200 requests/hour); one video uses ~10-20.

## 5. Voice (TTS)

**Default: free.** The pipeline uses Microsoft Edge neural voices via
`edge-tts`; no account or key. Change the voice in `config/channel.yaml`
(`voice.edge_voice`). It's an unofficial endpoint, so it can occasionally break.

**Upgrade: ElevenLabs** (more natural, more reliable):
1. Sign up at <https://elevenlabs.io/>.
2. Profile icon > **API Keys** > **Create API key**. This is `ELEVENLABS_API_KEY`.
3. **Voices** > pick a voice > copy its **Voice ID**.
4. In `config/channel.yaml` set `voice.provider: elevenlabs` and
   `voice.elevenlabs_voice_id: <id>`.
The free tier is ~10k characters/month (about 10 minutes of speech); a
daily 8-minute video needs a paid plan.

## 6. Put the keys into GitHub

1. Open the repository on GitHub > **Settings > Secrets and variables > Actions**.
2. Under **Secrets**, click **New repository secret** for each:
   `ANTHROPIC_API_KEY`, `PEXELS_API_KEY`, `YOUTUBE_CLIENT_ID`,
   `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN`, and
   `ELEVENLABS_API_KEY` if you use it.
3. Test it: **Actions > Publish video > Run workflow**, untick "Upload",
   and give it a topic. Download the `output` artifact to watch the video.
4. When you're happy, go to the **Variables** tab and add
   `PIPELINE_ENABLED` = `true`. The daily schedule then runs on its own.

## For local runs

```bash
cp .env.example .env      # paste the same values in
pip install -r requirements.txt
python -m pipeline.run --no-upload --topic "why octopuses have three hearts"
```
You also need FFmpeg installed (`brew install ffmpeg`, `winget install ffmpeg`, or `apt install ffmpeg`).
