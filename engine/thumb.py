"""YouTube thumbnail: a bright clay frame + a huge rounded title + the Mini Polo badge.
  python engine/thumb.py <frame.png> work/plan.json <core> out.jpg"""
import json, sys, textwrap
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
frame, plan, core, out = sys.argv[1], json.load(open(sys.argv[2], encoding="utf-8")), sys.argv[3], sys.argv[4]
im = Image.open(frame).convert("RGB").resize((1280, 720))
im = ImageEnhance.Color(im).enhance(1.25); im = ImageEnhance.Contrast(im).enhance(1.08)
d = ImageDraw.Draw(im)
F = f"{core}/src/fonts/ComicRelief-Bold.ttf"
if plan["kind"] == "song" and plan["series"] == "alphabet":
    big = f"Letter {plan['big']}"; small = "SONG"
elif plan["series"] == "numbers":
    big = f"Count to {plan['big']}" if plan["kind"] == "song" else f"Number {plan['big']}"; small = "SONG" if plan["kind"] == "song" else "LEARN"
elif plan["kind"] == "compilation":
    big = plan["title"].split(" of ")[0]; small = "SING ALONG"
elif plan["kind"] == "lesson":
    big = f"Letter {plan['big']}"; small = "LEARN"
else:
    big = plan["title"]; small = "SING ALONG"
cols = [(232, 60, 60), (243, 160, 18), (39, 174, 96), (46, 134, 222), (142, 68, 173)]
lines = textwrap.wrap(big, 12)[:2]
y = 40
for li, line in enumerate(lines):
    size = 150 if len(line) <= 8 else 118
    f = ImageFont.truetype(F, size)
    x = 1280 - 60 - d.textlength(line, font=f)
    for ci, ch in enumerate(line):
        d.text((x, y), ch, font=f, fill=cols[(ci + li) % 5], stroke_width=12, stroke_fill="white")
        x += d.textlength(ch, font=f)
    y += size + 10
fb = ImageFont.truetype(F, 56)
w = d.textlength(small, font=fb)
d.rounded_rectangle((1280 - 60 - w - 40, y + 10, 1280 - 40, y + 90), 30, fill=(255, 210, 63), outline="white", width=6)
d.text((1280 - 60 - w - 20 + 0, y + 18), small, font=fb, fill=(60, 40, 20))
fl = ImageFont.truetype(F, 46)
d.rounded_rectangle((28, 24, 330, 100), 36, fill="white", outline=(255, 210, 63), width=6)
d.text((50, 32), "mini", font=fl, fill=(243, 156, 18)); d.text((150, 32), "Polo", font=fl, fill=(46, 134, 222))
im.save(out, quality=92)
print("thumbnail", out)
