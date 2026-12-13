"""
Post Mini Polo Shorts as Instagram Reels (for parents; Instagram is 13+), spaced out so Meta never sees a burst.
  python engine/upload_ig.py work/    needs IG_ACCESS_TOKEN, IG_USER_ID, GH_TOKEN, GITHUB_REPOSITORY
Files are hosted on a temporary GitHub release so Meta can fetch them, then the release is deleted.
"""
import json, os, pathlib, subprocess, sys, time, urllib.parse, urllib.request, urllib.error

ROOT = pathlib.Path(__file__).resolve().parent.parent
W = pathlib.Path(sys.argv[1]); CFG = json.loads((ROOT / "config.json").read_text())
TOKEN, ACCT, REPO = os.environ.get("IG_ACCESS_TOKEN"), os.environ.get("IG_USER_ID"), os.environ["GITHUB_REPOSITORY"]
if not (TOKEN and ACCT):
    sys.exit(print("Instagram not connected yet (IG_ACCESS_TOKEN / IG_USER_ID) - skipped") or 0)
GRAPH = "https://graph.facebook.com/v21.0" if TOKEN.startswith("EAA") else "https://graph.instagram.com/v21.0"
plan = json.loads((W / "plan.json").read_text(encoding="utf-8"))
up = json.loads((W / "uploaded.json").read_text()) if (W / "uploaded.json").exists() else {}


def api(method, path, **params):
    q = urllib.parse.urlencode({**{k: v for k, v in params.items() if v is not None}, "access_token": TOKEN})
    req = urllib.request.Request(f"{GRAPH}/{path}?{q}") if method == "GET" else urllib.request.Request(f"{GRAPH}/{path}", data=q.encode(), method="POST")
    for a in range(4):
        try:
            return json.loads(urllib.request.urlopen(req, timeout=90).read())
        except urllib.error.HTTPError as e:
            d = e.read().decode("utf-8", "replace")[:600]
            if e.code >= 500 and a < 3:
                time.sleep(15 * (a + 1)); continue
            raise RuntimeError(f"Instagram API {e.code}: {d}")


def gh(*a, check=True):
    return subprocess.run(["gh", *a, "-R", REPO], capture_output=True, text=True, check=check)


reels = sorted(W.glob("short_*.mp4"))[: CFG["daily"]["ig_reels_per_video"]]
tag = f"ig-{plan['id']}"
if gh("release", "view", tag, check=False).returncode != 0:
    gh("release", "create", tag, "--title", f"temp host {plan['id']}", "--latest=false", "--notes", "Temporary, deleted after posting.")
gh("release", "upload", tag, *[str(r) for r in reels], "--clobber")
urls = {a["name"]: a["url"] for a in json.loads(gh("release", "view", tag, "--json", "assets").stdout)["assets"]}
posted = []
try:
    for k, r in enumerate(reels):
        cap = (f"{plan['title']} 🎶 Sing and dance along with Polo, the clay snow leopard! Full video on YouTube: Mini Polo.\n"
               f"For little ones aged 1-6 - watch together! 💛\n.\n.\n#minipolo #kidssongs #nurseryrhymes #toddleractivities #preschool "
               f"#learningisfun #phonics #claymation #kidsmusic #parenting")
        cid = api("POST", f"{ACCT}/media", media_type="REELS", video_url=urls[r.name], caption=cap, share_to_feed="true")["id"]
        for _ in range(90):
            s = api("GET", cid, fields="status_code").get("status_code")
            if s == "FINISHED":
                break
            if s in ("ERROR", "EXPIRED"):
                raise RuntimeError(f"Instagram could not process {r.name}")
            time.sleep(10)
        posted.append(api("POST", f"{ACCT}/media_publish", creation_id=cid)["id"])
        print("reel posted:", posted[-1])
        if k + 1 < len(reels):
            time.sleep(600)
finally:
    gh("release", "delete", tag, "--yes", "--cleanup-tag", check=False)
up["instagram"] = posted
(W / "uploaded.json").write_text(json.dumps(up))
