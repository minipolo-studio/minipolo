"""Pick the 4 Short windows (~30 s each) from the timing: all 4 rendered natively in portrait (their own camera, layout and caption safe area).
("cut" stays in the file, empty, for old readers; the workflow only crops the main video as a safety net.)
  python engine/shorts_plan.py work/timing.json work/shorts.json"""
import json, sys
T = json.load(open(sys.argv[1])); dur = T["duration"]; L = 30.0
chor = [l["start"] for l in T["lines"] if l.get("chorus")]
starts = [l["start"] for l in T["lines"]]
cands = sorted(set([max(0.0, c - 1.0) for c in chor] + [max(0.0, s - 1.0) for s in starts[::4]] + [0.0]))
picked = []
for c in cands:
    c = min(c, max(0.0, dur - L - 0.5))
    if all(abs(c - p) >= L * 0.8 for p in picked):
        picked.append(round(c, 2))
while len(picked) < 4:  # short songs: overlapping windows are fine
    picked.append(round(min(dur - L - 0.5, (len(picked) * 0.27) * dur), 2))
picked = picked[:4]
vert = sorted(picked[:4]); cut = []
json.dump({"len": L, "vertical": vert, "cut": cut}, open(sys.argv[2], "w"))
print("shorts:", {"vertical": vert, "cut": cut})
