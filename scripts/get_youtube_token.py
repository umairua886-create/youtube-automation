"""One-time helper: sign in with the channel's Google account and print a
refresh token for the YOUTUBE_REFRESH_TOKEN secret.

    pip install google-auth-oauthlib
    python scripts/get_youtube_token.py path/to/client_secret.json

Run this on your own computer (it opens a browser).
"""
import sys

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]

if len(sys.argv) != 2:
    sys.exit("usage: python scripts/get_youtube_token.py client_secret.json")

flow = InstalledAppFlow.from_client_secrets_file(sys.argv[1], SCOPES)
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
print("\nYOUTUBE_CLIENT_ID     =", creds.client_id)
print("YOUTUBE_CLIENT_SECRET =", creds.client_secret)
print("YOUTUBE_REFRESH_TOKEN =", creds.refresh_token)
print("\nPaste these three into GitHub > Settings > Secrets and variables > Actions.")
