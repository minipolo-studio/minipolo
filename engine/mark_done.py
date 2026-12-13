"""After a successful upload: advance the curriculum pointers and log the video.  python engine/mark_done.py work/"""
import json, pathlib, sys, datetime as dt
ROOT = pathlib.Path(__file__).resolve().parent.parent
W = pathlib.Path(sys.argv[1])
plan = json.loads((W / "plan.json").read_text(encoding="utf-8")); up = json.loads((W / "uploaded.json").read_text())
if up.get("dumped"):   # the AI reviewer threw this topic away: pass over it for good, publish nothing
    f = ROOT / "state" / "progress.json"; st = json.loads(f.read_text()) if f.exists() else {}
    s = plan["series"]; ptr = "rhymes" if s == "rhymes" else f"{s}_{plan['kind']}"
    st[ptr] = int(st.get(ptr, 0)) + 1 + int(plan.get("skipped", 0)); f.write_text(json.dumps(st, indent=1))
    sys.exit(print("dumped - moved on to the next topic") or 0)
if "long" not in up:
    sys.exit(print("not uploaded - pointers unchanged (the next run retries this item)") or 0)
import os
HELD = os.environ.get("HELD") == "true"      # uploaded as PRIVATE because the final check or the reviewer held it
log = ROOT / "state" / "published.json"; L = json.loads(log.read_text()) if log.exists() else []
prior = [e for e in L if e["id"] == plan["id"]]
f = ROOT / "state" / "progress.json"; st = json.loads(f.read_text()) if f.exists() else {}
k = plan["kind"]; s = plan["series"]
ptr = "rhymes" if s == "rhymes" else f"{s}_{k}"
# the pointer moves on when the video is out for good - or when the same item was already held once before
# (an item that keeps failing is passed over, not retried forever). Re-publishing an item that was already
# counted never moves the pointer a second time. A first-time hold leaves it, so the next run makes the item again.
advance = (not prior and not HELD) or (HELD and prior and all(e.get("held") for e in prior))
if os.environ.get("BUFFERED") == "true":   # the fill run already moved the pointers when it stored this video
    advance = False
if advance:
    st[f"{k}_turn"] = int(st.get(f"{k}_turn", 0)) + 1
    st[ptr] = int(st.get(ptr, 0)) + 1 + int(plan.get("skipped", 0))   # rejected items are passed over for good
f.write_text(json.dumps(st, indent=1))
if prior and not HELD:                         # a good copy replaces the held private one: delete the old copies (best effort)
    old_ids = [i for e in prior for i in ([e.get("youtube")] + list(e.get("shorts", []))) if i]
    try:
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        yt = build("youtube", "v3", credentials=Credentials.from_authorized_user_info(json.loads(os.environ["YT_TOKEN_JSON"])), cache_discovery=False)
        for i in old_ids:
            try:
                yt.videos().delete(id=i).execute(); print("deleted the old private copy", i)
            except Exception as e:  # noqa: BLE001
                print("could not delete", i, str(e)[:100], "- delete it by hand in YouTube Studio")
    except Exception as e:  # noqa: BLE001
        print("old copies not deleted:", str(e)[:100])
L = [e for e in L if e["id"] != plan["id"]]
L.append({"id": plan["id"], "date": dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M"), "kind": k, "series": s, "title": plan["yt_title"],
          "youtube": up["long"], "shorts": [v for kk, v in up.items() if kk.startswith("short")], "instagram": up.get("instagram", []),
          "duration": json.loads((W / "timing.json").read_text())["duration"], "held": HELD})
log.write_text(json.dumps(L, indent=1, ensure_ascii=False))
print("recorded", plan["id"], "(held)" if HELD else "")
