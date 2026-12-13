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
f = ROOT / "state" / "progress.json"; st = json.loads(f.read_text()) if f.exists() else {}
k = plan["kind"]; s = plan["series"]
st[f"{k}_turn"] = int(st.get(f"{k}_turn", 0)) + 1
ptr = "rhymes" if s == "rhymes" else f"{s}_{k}"
st[ptr] = int(st.get(ptr, 0)) + 1 + int(plan.get("skipped", 0))   # rejected items are passed over for good
f.write_text(json.dumps(st, indent=1))
log = ROOT / "state" / "published.json"; L = json.loads(log.read_text()) if log.exists() else []
L.append({"id": plan["id"], "date": dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M"), "kind": k, "series": s, "title": plan["yt_title"],
          "youtube": up["long"], "shorts": [v for kk, v in up.items() if kk.startswith("short")], "instagram": up.get("instagram", []),
          "duration": json.loads((W / "timing.json").read_text())["duration"]})
log.write_text(json.dumps(L, indent=1, ensure_ascii=False))
print("recorded", plan["id"])
