"""
After rendering: is the finished video actually good? (automatic, no AI)
  python engine/qa.py work/      -> work/qa.json {ok, problems}
- length matches the audio (no missing chunk of frames)
- frames are not black, blank or frozen (brightness + detail + change over time on 12 samples)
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
stats = []
for k in range(12):
    t = max(0.5, v * (k + 0.5) / 12)
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(W / "main.mp4"), "-frames:v", "1", "-vf",
                        "scale=160:90,format=gray", "-f", "rawvideo", "-"], capture_output=True)
    px = list(r.stdout)
    if not px:
        problems.append(f"could not read a frame at {t:.0f}s"); continue
    mean = sum(px) / len(px); var = sum((p - mean) ** 2 for p in px) / len(px)
    stats.append((t, mean, var, px))
    if mean < 25:
        problems.append(f"frame at {t:.0f}s is almost black")
    if var < 60:
        problems.append(f"frame at {t:.0f}s is blank (no detail)")
frozen = sum(1 for (_, _, _, p1), (_, _, _, p2) in zip(stats, stats[1:]) if sum(abs(x - y) for x, y in zip(p1, p2)) / len(p1) < 0.6)
if frozen > 6:
    problems.append(f"the picture hardly changes ({frozen} of 11 sample pairs identical)")
r = subprocess.run(["ffmpeg", "-i", str(W / "main.mp4"), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
lufs = float(m[-1]) if m else None
if lufs is not None and not (-20 <= lufs <= -10):
    problems.append(f"loudness {lufs} LUFS is outside -20..-10")
out = {"ok": not problems, "problems": problems, "video_s": v, "audio_s": a, "lufs": lufs}
(W / "qa.json").write_text(json.dumps(out, indent=1))
print("QA:", "OK" if out["ok"] else "PROBLEMS", problems)
