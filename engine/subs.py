"""Sing-along captions (ASS): big rounded letters with a thick colourful outline, one line at a time.
  python engine/subs.py work/timing.json out.ass [--vertical] [--t0 S --len S]"""
import json, sys
T = json.load(open(sys.argv[1])); out = sys.argv[2]
vert = "--vertical" in sys.argv
t0 = float(sys.argv[sys.argv.index("--t0") + 1]) if "--t0" in sys.argv else 0.0
ln = float(sys.argv[sys.argv.index("--len") + 1]) if "--len" in sys.argv else 1e9
W, H, size, mv = (720, 1280, 50, 330) if vert else (1280, 720, 56, 40)
# Reels/Shorts cover the right edge (like, comment, share buttons) and the bottom (name, title) and the phone crops the
# sides a little: keep the words inside that safe area
ml, mr = (95, 175) if vert else (50, 50)
cols = ["&H003C3CE8&", "&H0012A0F3&", "&H0060AE27&", "&H00DE862E&", "&H00AD448E&"]
ts = lambda x: "%d:%02d:%05.2f" % (int(max(0, x) // 3600), int(max(0, x) % 3600 // 60), max(0, x) % 60)
o = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0", "", "[V4+ Styles]",
     "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
     # outline is always solid black for guaranteed contrast on any background (grass, sky, confetti...);
     # the per-line rainbow color goes on the shadow instead, as a soft colour behind the black-outlined white text
     f"Style: Kid,Comic Relief,{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,1,0,1,5,4,2,{ml},{mr},{mv},1", "",
     "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
for i, l in enumerate(T["lines"]):
    a, b = l["start"] - 0.15 - t0, l["end"] - t0
    if b <= 0 or a >= ln:
        continue
    o.append(f"Dialogue: 0,{ts(a)},{ts(min(b, ln))},Kid,,0,0,0,,{{\\4c{cols[i % 5]}\\fad(120,120)\\t(0,180,\\fscx112\\fscy112)\\t(180,320,\\fscx100\\fscy100)}}{l['text']}")
open(out, "w", encoding="utf-8").write("\n".join(o) + "\n")
