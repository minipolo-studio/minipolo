"""
Turn the AI reviewer's local problems (work/qa.json "patch_targets": [{clip, start_s, end_s}, ...]) into the exact
list of render-matrix targets that need re-rendering ("main-6", "v0-1", ...), using the same chunking math as the
render job in make-video.yml:
  - Blender's internal timeline runs at 24 "frames" a second; clay_show.py renders it "on twos"
    (scene.frame_step = 2), so a chunk spanning PER raw frames produces PER/2 actual images, and the finished
    video runs those images at 12 a second (ffmpeg -framerate 12 ... -vf fps=24).
  - The main video is split into 14 chunks of PER raw frames each (PER = 2*ceil(ceil(duration*24)/14/2)),
    i.e. PER/2 images = PER/24 seconds of video per chunk.
  - Each native Short (short_0, short_1) is 30 s split into 3 parts of 240 raw frames = 120 images = 10 s each.
  - short_2/short_3 are cropped straight out of the finished main.mp4 (not separately rendered), so a problem
    there is translated into the matching stretch of "main" instead - patching main and reassembling fixes them.
  python engine/patch_targets.py work/   -> prints a comma list, e.g. "main-6,v1-1"
"""
import json, math, pathlib, sys

W = pathlib.Path(sys.argv[1])
timing = json.loads((W / "timing.json").read_text())
shorts = json.loads((W / "shorts.json").read_text())
qa = json.loads((W / "qa.json").read_text())
PAD = 1.0  # extra seconds either side, so the patch covers a touch more than the AI's estimate

D = timing["duration"]
TOTAL_RAW = math.ceil(D * 24)
PER = 2 * math.ceil(math.ceil(TOTAL_RAW) / 14 / 2)      # raw frames per main chunk
IMAGES_PER_CHUNK = PER // 2                              # actual PNGs per main chunk (what the log calls "frames")
N_CHUNKS = math.ceil(TOTAL_RAW / PER)                     # = 14
IMAGES_PER_PART = 240 // 2                                # PNGs per Short part = 120 -> 10 s of video


def main_chunks(t0, t1):
    c0 = max(0, int((t0 - PAD) * 12 // IMAGES_PER_CHUNK))
    c1 = min(N_CHUNKS - 1, int((t1 + PAD) * 12 // IMAGES_PER_CHUNK))
    return [f"main-{c}" for c in range(c0, c1 + 1)]


def short_parts(t0, t1):
    p0 = max(0, int((t0 - PAD) * 12 // IMAGES_PER_PART))
    p1 = min(2, int((t1 + PAD) * 12 // IMAGES_PER_PART))
    return range(p0, p1 + 1)


targets = set()
for p in qa.get("patch_targets", []):
    clip, a, b = p.get("clip", "main"), float(p.get("start_s", 0)), float(p.get("end_s", p.get("start_s", 0)) or 0)
    if b < a:
        a, b = b, a
    if clip == "main":
        targets.update(main_chunks(a, b))
    elif clip in ("short_0", "short_1"):
        k = int(clip[-1])
        for part in short_parts(a, b):
            targets.add(f"v{k}-{part}")
    elif clip in ("short_2", "short_3"):
        k = int(clip[-1]) - 2
        c0 = shorts["cut"][k]
        targets.update(main_chunks(c0 + a, c0 + b))

print(",".join(sorted(targets)))
