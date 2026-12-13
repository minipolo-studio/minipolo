"""
The AI reviewer looks at the FINISHED video, just before publishing (after the automatic checks in qa.py).
  python engine/review_video.py work/   -> adds its verdict + patch targets to work/qa.json
It sees picture sheets of the whole main video (one frame every 2 s, with captions) and of every Short,
plus the lyrics, and decides:
  publish - goes out as is
  patch   - one or two short, local problems (a glitch, a frozen bit) that re-rendering just that
            stretch would fix; the rest of the video is kept
  remake  - something is wrong throughout, or in a way a small patch can't fix; start over
  dump    - the topic/content itself is unsuitable; skip it for good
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
Pictures (in this order): {names}. "main_*" sheets show the main video, one frame every 2 seconds (time stamp top-left,
in that SHEET's own clip - "main" is the main video, "short_0".."short_3" is that Short, each its own clock starting at 0);
"short_*" sheets show each vertical Short. Song/lesson text:
{str(lyrics)[:2500]}
Automatic checks found: {qa.get('problems') or 'nothing'}

How to read the pictures: every sheet is a GRID of many small frames in time order (left to right, top to bottom), each
with its own yellow time stamp. The same title/banner/logo repeating in every tile is normal - it is one banner on every
frame, NOT a glitch. Only call something a layout problem if a single tile looks broken on its own.
The singing voice sometimes skips a lyric line; the video then deliberately shows NO caption for that line. A line missing
from the captions is therefore normal and NOT a problem (only report it if the picture or the length is cut).

Judge the WHOLE thing: picture quality, how good and lively the animation looks (camera, dancing, friends popping in),
whether the captions track the song, and the overall premium feel - not just whether anything is technically broken.
Report anything abnormal too: black/dark or glitched frames, the camera inside an object, a missing or broken character,
objects floating or cut in half, garbled or misspelled captions, captions not from the text above, anything scary,
unsafe or unsuitable for small children. A night scene being darker than a day scene is normal, not a problem.

JSON: {{"verdict": "publish" | "patch" | "remake" | "dump",
"problems": [{{"clip": "main" | "short_0" | "short_1" | "short_2" | "short_3", "start_s": 12.0, "end_s": 15.0,
"what": "one plain sentence"}}],
"note": "one sentence overall"}}
Pick "patch" ONLY when the rest of the video is good and the problem(s) are each a few seconds in ONE place that
re-rendering just that stretch would fix (e.g. one glitch, one frozen or overlapping moment). Give every "patch"
problem an accurate start_s/end_s in that clip's own time - re-rendering is done by that window alone.
Pick "remake" when something is wrong broadly (the whole thing looks flat, lifeless or low-effort, bad pacing or
dancing throughout, repeated glitches in different places, or a problem not tied to a short window).
Pick "dump" when the topic or content itself is unsuitable, not the rendering.
If there is no real problem and the video is good quality, pick "publish" even if the automatic checks above found
something very minor.""",
                 temperature=0.2, images=[f.read_bytes() for f in files])
    v = d.get("verdict", "publish")
    probs = d.get("problems") or []
    qa["ai_review"] = d
    if v != "publish":
        qa["ok"] = False
        qa["problems"] = qa.get("problems", []) + [
            f"AI reviewer ({v}): {p.get('clip', '?')} {p.get('start_s', '?')}-{p.get('end_s', '?')}s: {p.get('what', '')}"
            for p in probs
        ] or [f"AI reviewer: {v} - {d.get('note', '')}"]
        if v == "dump":
            qa["dump"] = True
        if v == "patch" and probs:
            qa["patch_targets"] = probs
        elif v == "patch":
            v = qa["ai_review"]["verdict"] = "remake"   # said "patch" but gave nothing to patch - treat as remake
    print("AI picture review:", v, probs, d.get("note"))
except Exception as e:  # noqa: BLE001
    qa["ai_review"] = {"verdict": "unavailable", "error": str(e)[:200]}
    print("AI picture review unavailable - automatic checks decide:", str(e)[:200])
(W / "qa.json").write_text(json.dumps(qa, indent=1))
