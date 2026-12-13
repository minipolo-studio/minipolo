"""Two versions of every song are sung at once; keep the one whose lines were sung best.
  python engine/pick.py cands/ work/      (cands/cand-a/, cands/cand-b/ each hold audio.wav, timing.json, plan.json ...)"""
import json, pathlib, shutil, sys
cands, work = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
rows = []
for d in sorted(cands.glob("cand-*")):
    f = d / "timing.json"
    if not f.exists():
        continue
    q = json.loads(f.read_text()).get("quality", {})
    rows.append((q.get("score", 0), q.get("word_recall", 0), q.get("guess_lines", 0) * -1, d, q))
    print(f"{d.name}: lines heard {q.get('heard_lines')}/{q.get('lines')}, placed {q.get('guess_lines')}, not sung {q.get('hidden_lines')}, word recall {q.get('word_recall')}")
if not rows:
    sys.exit("no candidate produced a finished song")
rows.sort(key=lambda r: r[:3], reverse=True)
best = rows[0]
print("keeping", best[3].name)
work.mkdir(exist_ok=True, parents=True)
for p in best[3].iterdir():
    if p.is_dir():
        shutil.copytree(p, work / p.name, dirs_exist_ok=True)
    else:
        shutil.copy2(p, work / p.name)
plan = json.loads((work / "plan.json").read_text(encoding="utf-8"))
q = best[4]
plan["sing_quality"] = q
if q.get("score", 1) < 0.5:   # most lines missing from the singing: a human should look before this goes public
    plan["hold"] = True
    plan.setdefault("hold_reasons", []).append(f"only {q.get('heard_lines')} of {q.get('lines')} lyric lines were actually sung")
(work / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
