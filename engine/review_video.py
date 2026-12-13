"""
The AI reviewer looks at the FINISHED video, just before publishing (after the automatic checks in qa.py).
  python engine/review_video.py work/   -> adds its verdict to work/qa.json
It sees picture sheets of the whole main video (one frame every 2 s, with captions) and of every Short,
plus the lyrics, and decides:  publish | remake (something looks broken) | dump (the topic itself is wrong).
If the AI can't be reached, the automatic checks alone decide (never blocks a good video forever).
"""
import json, pathlib, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from llm import llm_json

W = pathlib.Path(sys.argv[1])
plan = json.loads((W / "plan.json").read_text())
qa = json.loads((W / "qa.json").read_text()) if (W / "qa.json").exists() else {"ok": True, "problems": []}


def sheet(src, out, step, size, tile, start=0, frames=None):
    vf = f"fps=1/{step},scale={size},drawtext=text='%{{pts\\:hms}}':x=4:y=4:fontsize=14:fontcolor=yellow:box=1:boxcolor=black@0.6,tile={tile}"
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(start), "-i", str(src)]
    if frames:
        cmd += ["-t", str(frames)]
    subprocess.run(cmd + ["-vf", vf, "-q:v", "5", str(out).replace(".jpg", "_%02d.jpg")], check=False)


tmp = W / "review_sheets"; tmp.mkdir(exist_ok=True)
sheet(W / "main.mp4", tmp / "main.jpg", 2, "320:180", "6x5")          # 60 s per sheet
for sh in sorted(W.glob("short_*.mp4")):
    sheet(sh, tmp / f"{sh.stem}.jpg", 1.5, "135:240", "10x2")          # a whole Short per sheet
files = sorted(tmp.glob("*.jpg"))
names = [f.name for f in files]
lyrics = plan.get("lyrics_core") or plan.get("lyrics") or plan.get("script", "")
try:
    d = llm_json(f"""You are the final reviewer of a children's (ages 1-6) clay-animation video before it goes public on YouTube.
Title: {plan.get('yt_title')}
Pictures (in this order): {names}. "main_*" sheets show the main video, one frame every 2 seconds (time stamp top-left);
"short_*" sheets show each vertical Short. Song/lesson text:
{str(lyrics)[:2500]}
Automatic checks found: {qa.get('problems') or 'nothing'}

Look carefully at EVERY frame. Report anything abnormal: black/dark or glitched frames, the camera inside an object,
a missing or broken character, objects floating or cut in half, garbled or misspelled captions, captions not from the
text above, anything scary, unsafe or unsuitable for small children. A night scene being darker is normal.
JSON: {{"verdict": "publish" | "remake" | "dump", "problems": ["short plain sentences with the time"], "note": "one sentence"}}
remake = something in the picture is broken (making it again will fix it). dump = the topic/content itself is unsuitable.""",
                 temperature=0.2, images=[f.read_bytes() for f in files])
    v = d.get("verdict", "publish")
    qa["ai_review"] = d
    if v != "publish":
        qa["ok"] = False
        qa["problems"] = qa.get("problems", []) + [f"AI reviewer ({v}): {p}" for p in d.get("problems", [])] or [f"AI reviewer: {v}"]
        if v == "dump":
            qa["dump"] = True
    print("AI picture review:", v, d.get("problems"), d.get("note"))
except Exception as e:  # noqa: BLE001
    qa["ai_review"] = {"verdict": "unavailable", "error": str(e)[:200]}
    print("AI picture review unavailable - automatic checks decide:", str(e)[:200])
(W / "qa.json").write_text(json.dumps(qa, indent=1))
