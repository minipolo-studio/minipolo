"""Test timing without audio: lines every ~2.6 s, words spread inside them, beats at the plan's bpm.
  python engine/fake_timing.py work/plan.json work/timing.json"""
import json, re, sys
plan = json.load(open(sys.argv[1], encoding="utf-8")); bpm = plan.get("bpm", 116); beat = 60 / bpm
lines, words, t, sec = [], [], 3.0, ""
for raw in plan["lyrics"].splitlines():
    raw = raw.strip()
    if raw.startswith("["):
        sec = raw.lower(); continue
    if not raw:
        continue
    toks = [re.sub(r"[^a-z0-9']", "", w.lower()) for w in raw.split()]
    toks = [w for w in toks if w]
    d = max(1.6, 0.36 * len(toks))
    for i, w in enumerate(toks):
        words.append({"w": w, "start": round(t + d * i / len(toks), 2), "end": round(t + d * (i + 0.8) / len(toks), 2)})
    lines.append({"text": raw, "start": round(t, 2), "end": round(t + d, 2), "chorus": "chorus" in sec})
    t += d + 0.6
dur = t + 3
json.dump({"bpm": bpm, "beats": [round(i * beat, 3) for i in range(int(dur / beat))], "words": words, "lw": words, "lines": lines, "duration": round(dur, 2),
           "heard_ratio": 1.0}, open(sys.argv[2], "w"), indent=1)
print(f"fake timing: {len(lines)} lines, {dur:.0f}s")
