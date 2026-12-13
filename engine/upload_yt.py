"""
Upload a Mini Polo video and its Shorts to YouTube, always marked "made for kids" (COPPA).
  python engine/upload_yt.py work/   (main.mp4, thumb.jpg, short_*.mp4, plan.json) -> work/uploaded.json
Long video: public now, thumbnail, added to its series playlist. Shorts: scheduled ~2 h apart, each linking
to the full video. Playlists are created on first use and remembered in state/playlists.json.
"""
import json, os, pathlib, sys, time, datetime as dt
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError

ROOT = pathlib.Path(__file__).resolve().parent.parent
W = pathlib.Path(sys.argv[1])
CFG = json.loads((ROOT / "config.json").read_text())
plan = json.loads((W / "plan.json").read_text(encoding="utf-8"))
c = Credentials.from_authorized_user_info(json.loads(os.environ["YT_TOKEN_JSON"]))
if c.expired and c.refresh_token:
    try:
        c.refresh(Request())
    except Exception as e:  # noqa: BLE001
        sys.exit(f"YouTube refused the login ({e}). If the Google Cloud app is still in 'Testing', logins die after 7 days: "
                 "publish it ('In production'), run get_token.py --channel kids again and update the YT_TOKEN_JSON secret.")
yt = build("youtube", "v3", credentials=c, cache_discovery=False)
clean = lambda s: (s or "").replace("<", "").replace(">", "")


def upload(path, title, desc, tags, publish_at=None):
    status = {"selfDeclaredMadeForKids": CFG["made_for_kids"], "embeddable": True, "license": "youtube"}
    if publish_at:
        status.update(privacyStatus="private", publishAt=publish_at.strftime("%Y-%m-%dT%H:%M:%SZ"))
    else:
        status["privacyStatus"] = os.environ.get("YT_PRIVACY", "public")
    body = {"snippet": {"title": clean(title)[:100], "description": clean(desc)[:4900], "tags": tags[:30], "categoryId": CFG["category_id"],
                        "defaultLanguage": CFG["language"], "defaultAudioLanguage": CFG["language"]}, "status": status}
    for attempt in range(4):
        try:
            req = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(str(path), chunksize=16 * 1024 * 1024, resumable=True))
            resp = None
            while resp is None:
                _, resp = req.next_chunk()
            return resp["id"]
        except HttpError as e:
            if "uploadLimitExceeded" in str(e) or attempt == 3:
                raise
            time.sleep(20 * (attempt + 1))


def playlist_id(key):
    f = ROOT / "state" / "playlists.json"
    known = json.loads(f.read_text()) if f.exists() else {}
    if key in known:
        return known[key]
    title = CFG["playlists"].get(key, CFG["playlists"]["rhymes"])
    pl = yt.playlists().insert(part="snippet,status", body={"snippet": {"title": title, "description": f"{title} - new videos every day.",
                                                                       "defaultLanguage": CFG["language"]},
                                                           "status": {"privacyStatus": "public"}}).execute()
    known[key] = pl["id"]; f.write_text(json.dumps(known, indent=1))
    return pl["id"]


done = json.loads((W / "uploaded.json").read_text()) if (W / "uploaded.json").exists() else {}
if "long" not in done:
    done["long"] = upload(W / "main.mp4", plan["yt_title"], plan["description"], plan["tags"])
    (W / "uploaded.json").write_text(json.dumps(done))
    print("long video:", f"https://youtu.be/{done['long']}")
    try:
        yt.thumbnails().set(videoId=done["long"], media_body=MediaFileUpload(str(W / "thumb.jpg"))).execute()
    except HttpError as e:
        print("thumbnail skipped (phone-verify the channel to allow custom thumbnails):", str(e)[:160])
    try:
        yt.playlistItems().insert(part="snippet", body={"snippet": {"playlistId": playlist_id(plan["playlist"]),
                                                                    "resourceId": {"kind": "youtube#video", "videoId": done["long"]}}}).execute()
    except HttpError as e:
        print("playlist skipped:", str(e)[:160])
shorts = sorted(W.glob("short_*.mp4"))[: CFG["daily"]["yt_shorts_per_video"]]
base = dt.datetime.utcnow().replace(second=0, microsecond=0)
for k, s in enumerate(shorts):
    key = f"short{k}"
    if key in done:
        continue
    when = base + dt.timedelta(hours=1 + 2 * k)
    title = f"{plan['title']} 🎵 #shorts" if k % 2 == 0 else f"{plan['title']} with Polo! #shorts"
    desc = f"Watch the full video: https://youtu.be/{done['long']}\n\n{plan['learn']}\n#MiniPolo #KidsSongs #shorts"
    try:
        done[key] = upload(s, title, desc, plan["tags"][:15] + ["shorts"], publish_at=when)
        print("short:", done[key], "at", when.isoformat())
    except HttpError as e:
        print("short upload stopped:", str(e)[:200]); break
    (W / "uploaded.json").write_text(json.dumps(done))
