"""Post the next unposted short to YouTube.

  python pipeline/post_youtube.py next             # prints the next script path (or nothing)
  python pipeline/post_youtube.py upload <script>  # uploads renders/<id>.mp4 and records it in posted.json

Needs env vars YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (GitHub secrets).
Optional YT_PRIVACY (public | unlisted | private, default public).
Scripts are posted in filename order. Set "skip": true in a script to hold it back.
"""
import glob
import json
import os
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(ROOT, "posted.json")


def load_ledger():
    if os.path.exists(LEDGER):
        with open(LEDGER) as fh:
            return json.load(fh)
    return {"youtube": []}


def next_script():
    done = {e["id"] for e in load_ledger().get("youtube", [])}
    for path in sorted(glob.glob(os.path.join(ROOT, "scripts", "*.json"))):
        with open(path) as fh:
            s = json.load(fh)
        if s["id"] not in done and not s.get("skip"):
            return os.path.relpath(path, ROOT)
    return None


def upload(script_path):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    with open(os.path.join(ROOT, script_path)) as fh:
        s = json.load(fh)
    post = s["post"]
    video = os.path.join(ROOT, "renders", s["id"] + ".mp4")

    tags = [h.lstrip("#") for h in post.get("hashtags", [])]
    hashtags = " ".join(post.get("hashtags", []) + ["#Shorts"])
    body = {
        "snippet": {
            "title": post["title"][:100],
            "description": f'{post["description"]}\n\n{hashtags}',
            "tags": tags,
            "categoryId": "27",  # Education
        },
        "status": {
            "privacyStatus": os.environ.get("YT_PRIVACY", "public"),
            "selfDeclaredMadeForKids": False,
        },
    }

    creds = Credentials(
        token=None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"],
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        token_uri="https://oauth2.googleapis.com/token",
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    req = yt.videos().insert(
        part="snippet,status",
        body=body,
        media_body=MediaFileUpload(video, mimetype="video/mp4", chunksize=-1, resumable=True),
    )
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    print(f"Uploaded {s['id']} -> https://youtube.com/shorts/{vid} ({resp['status']['privacyStatus']})")

    ledger = load_ledger()
    ledger.setdefault("youtube", []).append({
        "id": s["id"],
        "video_id": vid,
        "posted_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    })
    with open(LEDGER, "w") as fh:
        json.dump(ledger, fh, indent=2)
        fh.write("\n")


if __name__ == "__main__":
    if sys.argv[1:2] == ["next"]:
        print(next_script() or "")
    elif sys.argv[1:2] == ["upload"] and len(sys.argv) == 3:
        upload(sys.argv[2])
    else:
        sys.exit(__doc__)
