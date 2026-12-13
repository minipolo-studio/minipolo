"""
After rendering: is the finished video actually good? (automatic, no AI)
  python engine/qa.py work/      -> work/qa.json {ok, problems}
- length matches the audio (no missing chunk of frames)
- frames are not black, blank or frozen: the whole video every second and every Short every half second
  (a frame much darker than the rest of the video counts too, so night scenes are fine but a dark glitch is not)
- loudness in a comfortable range for children (-20 .. -10 LUFS)
"""
import json, pathlib, re, subprocess, sys
W = pathlib.Path(sys.argv[1])
problems = []


def probe(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                                capture_output=True, text=True).stdout.strip() or 0)


v, a = probe(W / "main.mp4"), probe(W / "audio.wav")
if abs(v - a) > 2.5:
    problems.append(f"video is {v:.1f}s but the song is {a:.1f}s (frames missing?)")
def gray_frames(f, step):
    """every `step` seconds, a tiny grey picture (one ffmpeg call)"""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-vf", f"fps=1/{step},scale=80:45,format=gray",
                        "-f", "rawvideo", "-"], capture_output=True)
    n = 80 * 45
    return [list(r.stdout[i:i + n]) for i in range(0, len(r.stdout) - n + 1, n)]


def check(f, label, step):
    fr = gray_frames(f, step)
    if not fr:
        problems.append(f"{label}: could not read the picture"); return []
    means = [sum(p) / len(p) for p in fr]
    med = sorted(means)[len(means) // 2]
    bad = []
    for i, (p, m) in enumerate(zip(fr, means)):
        var = sum((x - m) ** 2 for x in p) / len(p)
        if m < 25 or m < 0.45 * med or var < 60:
            bad.append(round(i * step + step / 2, 1))
    if bad:
        problems.append(f"{label}: dark or blank picture at {bad[:8]} s")
    return fr


# the whole main video every second (catches a dark start, a missing chunk, a broken stretch anywhere)
fr = check(W / "main.mp4", "main video", 1.0)
pairs = [(a_, b_) for a_, b_ in zip(fr[::10], fr[10::10])]
frozen = sum(1 for a_, b_ in pairs if sum(abs(x - y) for x, y in zip(a_, b_)) / len(a_) < 0.6)
if pairs and frozen > len(pairs) * 0.5:
    problems.append(f"the picture hardly changes ({frozen} of {len(pairs)} 10-second steps identical)")
# every Short, every half second
for sh in sorted(W.glob("short_*.mp4")):
    check(sh, sh.stem, 0.5)
    d = probe(sh)
    if not (10 <= d <= 61):
        problems.append(f"{sh.stem} is {d:.0f} s long")
r = subprocess.run(["ffmpeg", "-i", str(W / "main.mp4"), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
lufs = float(m[-1]) if m else None
if lufs is not None and not (-20 <= lufs <= -10):
    problems.append(f"loudness {lufs} LUFS is outside -20..-10")
out = {"ok": not problems, "problems": problems, "video_s": v, "audio_s": a, "lufs": lufs}
(W / "qa.json").write_text(json.dumps(out, indent=1))
print("QA:", "OK" if out["ok"] else "PROBLEMS", problems)
