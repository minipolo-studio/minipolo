"""
When does everything happen? Beats from the music, words from the voice, and the known lines placed on them.
  python engine/timing.py --music <audio> --voice <audio> --plan work/plan.json [--line-times work/line_times.json] --out work/timing.json
Songs: music = voice = the sung song. Lessons: music = the music bed, voice = the spoken voice track, and the
exact line times come from the voice builder (--line-times), so captions are perfect.
Output: {bpm, beats, words:[{w,start,end}], lines:[{text,start,end,chorus}], duration}
"""
import argparse, json, re
import numpy as np, librosa
from faster_whisper import WhisperModel

ap = argparse.ArgumentParser()
ap.add_argument("--music"); ap.add_argument("--voice"); ap.add_argument("--plan"); ap.add_argument("--line-times"); ap.add_argument("--out")
a = ap.parse_args()
plan = json.load(open(a.plan, encoding="utf-8"))
y, sr = librosa.load(a.music, sr=22050, mono=True)
dur = len(y) / sr
tempo, beats = librosa.beat.beat_track(y=y, sr=sr, units="time", start_bpm=plan.get("bpm", 115))
tempo = float(np.atleast_1d(tempo)[0])
norm = lambda s: re.sub(r"[^a-z0-9']", "", s.lower())
m = WhisperModel("small.en", device="cpu", compute_type="int8")
voice16, _ = librosa.load(a.voice, sr=16000, mono=True)   # hand Whisper the samples (no PyAV version issues)
segs, _ = m.transcribe(voice16.astype(np.float32), language="en", word_timestamps=True, beam_size=5,
                       initial_prompt=" ".join(plan.get("hint_words", []))[:200] or None)
words = [{"w": norm(w.word), "start": round(w.start, 2), "end": round(w.end, 2)} for s in segs for w in (s.words or []) if norm(w.word)]
print(f"{len(beats)} beats at ~{tempo:.0f} bpm, {len(words)} words heard")

# the known lines, with their section ([Chorus] etc.)
lines, section = [], ""
for raw in plan["lyrics"].splitlines():
    raw = raw.strip()
    if raw.startswith("["):
        section = raw.lower(); continue
    if raw:
        lines.append({"text": raw, "chorus": "chorus" in section, "key": [norm(t) for t in raw.split() if norm(t)]})

if a.line_times:
    lt = json.load(open(a.line_times))
    placed = [{"text": l["text"], "start": l["start"], "end": l["end"], "chorus": l.get("chorus", False)} for l in lt]
else:
    pos, hits_at = 0, []
    for ln in lines:
        best = None
        for i in range(pos, min(len(words), pos + 45)):
            h = sum(1 for k, tk in enumerate(ln["key"][:4]) if i + k < len(words) and words[i + k]["w"] == tk)
            if h >= min(2, len(ln["key"])) and (best is None or h > best[1]):
                best = (i, h)
                if h >= 3:
                    break
        hits_at.append(best[0] if best else None)
        if best:
            pos = best[0] + max(1, len(ln["key"]) - 1)
    starts = [words[i]["start"] if i is not None else None for i in hits_at]
    heard = sum(1 for s in starts if s is not None)
    for k in range(len(lines)):  # missed lines: spread between heard neighbours
        if starts[k] is None:
            pa = next((q for q in range(k - 1, -1, -1) if starts[q] is not None), None)
            pb = next((q for q in range(k + 1, len(lines)) if starts[q] is not None), None)
            ta = starts[pa] if pa is not None else 1.0
            tb = starts[pb] if pb is not None else dur - 3
            na = pa if pa is not None else -1
            nb = pb if pb is not None else len(lines)
            starts[k] = round(ta + (tb - ta) * (k - na) / (nb - na), 2)
    placed = []
    for k, ln in enumerate(lines):
        nxt = starts[k + 1] if k + 1 < len(lines) else dur - 1
        placed.append({"text": ln["text"], "start": starts[k], "end": round(max(starts[k] + 1.0, nxt - 0.08), 2), "chorus": ln["chorus"]})
    print(f"{heard}/{len(lines)} lyric lines heard (the rest placed between them)")
json.dump({"bpm": tempo, "beats": [round(float(b), 3) for b in beats], "words": words, "lines": placed, "duration": round(dur, 2),
           "heard_ratio": round(sum(1 for l in placed) and (len(words) / max(1, sum(len(l["key"]) for l in lines))), 2)},
          open(a.out, "w"), indent=1)
