"""The Instagram feed post (a swipeable carousel of 5 square cards) and the Story (one tall card) for a finished video.
  python engine/ig_cards.py work/ <core>        needs work/main.mp4, thumb.jpg, plan.json, timing.json
Writes work/post_1.jpg .. post_5.jpg (1080x1080) and work/story.jpg (1080x1920)."""
import json, pathlib, subprocess, sys, textwrap
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W = pathlib.Path(sys.argv[1]); core = sys.argv[2]
plan = json.loads((W / "plan.json").read_text(encoding="utf-8")); T = json.loads((W / "timing.json").read_text())
F = f"{core}/src/fonts/ComicRelief-Bold.ttf"
COLS = [(232, 60, 60), (243, 160, 18), (39, 174, 96), (46, 134, 222), (142, 68, 173)]
dur = T["duration"]


def frame(t, out):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(W / "main.mp4"), "-frames:v", "1", str(out)], check=True)
    return Image.open(out).convert("RGB")


def square(im):
    w, h = im.size; s = min(w, h); x = (w - s) // 2
    return im.crop((x, 0, x + s, s)).resize((1080, 1080), Image.LANCZOS)


def outlined(d, xy, text, size, fill, w=10):
    f = ImageFont.truetype(F, size)
    d.text(xy, text, font=f, fill=fill, stroke_width=w, stroke_fill="white")


# post: card 1 = the thumbnail, cards 2-5 = a moment from the video with the line being sung
cards = [square(Image.open(W / "thumb.jpg").convert("RGB"))]
lines = T["lines"]
picks = [lines[int(len(lines) * q)] for q in (0.12, 0.35, 0.58, 0.8)] if len(lines) >= 4 else [{"text": plan["title"], "start": dur * q} for q in (0.15, 0.4, 0.6, 0.8)]
for k, ln in enumerate(picks):
    t = min(dur - 1, ln["start"] + 0.6)
    im = square(frame(t, W / f"_f{k}.png")); d = ImageDraw.Draw(im)
    txt = "\n".join(textwrap.wrap(ln["text"], 20)[:3]); f = ImageFont.truetype(F, 66)
    box = d.multiline_textbbox((0, 0), txt, font=f, align="center", stroke_width=8)
    bw, bh = box[2] - box[0], box[3] - box[1]
    d.rounded_rectangle((540 - bw / 2 - 36, 1040 - bh - 70, 540 + bw / 2 + 36, 1040 - 14), 40, fill=(255, 255, 255), outline=COLS[k % 5], width=8)
    d.multiline_text((540 - bw / 2, 1040 - bh - 52), txt, font=f, fill=COLS[(k + 2) % 5], align="center")
    cards.append(im)
for i, im in enumerate(cards[:5], 1):
    im.save(W / f"post_{i}.jpg", quality=92)

# story: the video's picture on a blurred copy of itself, with "NEW VIDEO"
base = frame(dur * 0.4, W / "_fs.png")
bg = base.resize((1080, 1920), Image.LANCZOS).filter(ImageFilter.GaussianBlur(28))
fg = base.resize((1080, int(1080 * base.size[1] / base.size[0])), Image.LANCZOS)
bg.paste(fg, (0, (1920 - fg.size[1]) // 2))
d = ImageDraw.Draw(bg)
outlined(d, (60, 190), "NEW VIDEO!", 150, COLS[0], 14)
f = ImageFont.truetype(F, 76)
title = "\n".join(textwrap.wrap(plan["title"], 18)[:3])
d.multiline_text((60, 1280), title, font=f, fill=(255, 255, 255), stroke_width=9, stroke_fill=COLS[3], spacing=10)
d.rounded_rectangle((60, 1640, 1020, 1760), 60, fill=(255, 210, 63), outline="white", width=8)
d.text((120, 1662), "Watch on YouTube: Mini Polo", font=ImageFont.truetype(F, 62), fill=(60, 40, 20))
bg.save(W / "story.jpg", quality=92)
print("cards:", len(cards[:5]), "+ story")
