"""A rejected plan is never produced or published: log why, so the next item in the curriculum is made instead.
  python engine/reject.py work/plan.json work/review.json"""
import json, pathlib, sys, datetime as dt
ROOT = pathlib.Path(__file__).resolve().parent.parent
plan = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")); rev = json.loads(pathlib.Path(sys.argv[2]).read_text(encoding="utf-8"))
f = ROOT / "state" / "rejections.json"; rows = json.loads(f.read_text()) if f.exists() else []
rows.append({"id": plan["id"], "title": plan["title"], "reasons": (rev.get("problems", []) + rev.get("issues", []))[:6], "date": dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M")})
f.parent.mkdir(exist_ok=True); f.write_text(json.dumps(rows[-100:], indent=1, ensure_ascii=False))
print("rejected:", plan["title"])
