"""Weekly compilation: the latest song videos joined into one long sing-along (no new rendering).
  python engine/compile.py <core> work/    (needs GH_TOKEN; reads the 'library' release)"""
import json, os, pathlib, subprocess, sys, datetime as dt
ROOT = pathlib.Path(__file__).resolve().parent.parent
core, W = sys.argv[1], pathlib.Path(sys.argv[2]); W.mkdir(parents=True, exist_ok=True)
REPO = os.environ["GITHUB_REPOSITORY"]
pub = [p for p in json.loads((ROOT / "state" / "published.json").read_text()) if p["kind"] == "song"]
if len(pub) < 8:
    sys.exit(print(f"only {len(pub)} songs so far - a compilation needs 8+") or 0)
pick, total = [], 0.0
for p in reversed(pub):  # newest first, up to ~30 minutes
    pick.append(p); total += p.get("duration", 120)
    if total >= 30 * 60:
        break
pick.reverse()
lst = []
for p in pick:
    f = W / f"{p['id']}.mp4"
    subprocess.run(["gh", "release", "download", "library", "-R", REPO, "-p", f"{p['id']}.mp4", "-D", str(W), "--clobber"], check=True)
    g = W / f"n_{p['id']}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-vf", "scale=1280:720,fps=24,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "21", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k", str(g)], check=True)
    lst.append(f"file '{g.resolve()}'")
(W / "list.txt").write_text("\n".join(lst))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(W / "list.txt"), "-c", "copy", str(W / "main.mp4")], check=True)
mins = round(total / 60)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "20", "-i", str(W / f"n_{pick[0]['id']}.mp4"), "-frames:v", "1", str(W / "frame.png")], check=True)
chapters, t = [], 0.0
for p in pick:
    chapters.append(f"{int(t // 60):02d}:{int(t % 60):02d} {p['title'].split(' | ')[0]}"); t += p.get("duration", 120)
plan = {"id": f"{dt.datetime.utcnow():%Y%m%d}-compilation", "kind": "compilation", "series": "compilation", "playlist": "compilation",
        "title": f"{mins} Minutes of Sing-Along Songs", "big": "", "props": [],
        "yt_title": f"ABC Songs & Nursery Rhymes for Kids | {mins} Minutes | Mini Polo", "learn": "Letters, numbers and rhymes - sing along!",
        "description": "Sing, clap and dance with Polo, the friendly clay snow leopard! 🐾\n\n" + "\n".join(chapters) +
                       "\n\nFor ages 1-6. Made with the help of AI tools.\n#MiniPolo #KidsSongs #NurseryRhymes",
        "tags": ["mini polo", "kids songs", "nursery rhymes", "abc song", "songs for kids compilation", "toddler songs"]}
(W / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1))
subprocess.run([sys.executable, str(ROOT / "engine" / "thumb.py"), str(W / "frame.png"), str(W / "plan.json"), core, str(W / "thumb.jpg")], check=True)
print("compilation:", mins, "min from", len(pick), "songs")
