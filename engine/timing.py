"""
When does everything happen? Beats from the music, words from the voice, and the known lines placed on them.
  python engine/timing.py --music <audio> --voice <audio> --plan work/plan.json [--line-times work/line_times.json] --out work/timing.json
Songs: music = voice = the sung song. Lessons: music = the music bed, voice = the spoken voice track, and the
exact line times come from the voice builder (--line-times), so captions are perfect.
Output: {bpm, beats, words:[{w,start,end}], lines:[{text,start,end,chorus}], duration}
"""
import argparse, json, os, re, sys
import numpy as np, librosa
from faster_whisper import WhisperModel
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from align import align_lyrics, parse_lyrics

ap = argparse.ArgumentParser()
ap.add_argument("--music"); ap.add_argument("--voice"); ap.add_argument("--plan"); ap.add_argument("--line-times"); ap.add_argument("--out")
a = ap.parse_args()
plan = json.load(open(a.plan, encoding="utf-8"))
y, sr = librosa.load(a.music, sr=22050, mono=True)
dur = len(y) / sr
tempo, beats = librosa.beat.beat_track(y=y, sr=sr, units="time", start_bpm=plan.get("bpm", 115))
tempo = float(np.atleast_1d(tempo)[0])
norm = lambda s: re.sub(r"[^a-z0-9'-]", "", s.lower()).strip("-")
MODEL = os.environ.get("WHISPER_MODEL", "small.en")
m = WhisperModel(MODEL, device="cpu", compute_type="int8")
voice16, _ = librosa.load(a.voice, sr=16000, mono=True)   # hand Whisper the samples (no PyAV version issues)
segs, _ = m.transcribe(voice16.astype(np.float32), language="en", word_timestamps=True, beam_size=5,
                       condition_on_previous_text=False, initial_prompt=" ".join(plan.get("hint_words", []))[:200] or None)
words = [{"w": norm(w.word), "start": round(w.start, 2), "end": round(w.end, 2)} for s in segs for w in (s.words or []) if norm(w.word)]
print(f"{len(beats)} beats at ~{tempo:.0f} bpm, {len(words)} words heard")
print("heard:", " ".join(f"{w['w']}@{w['start']:.0f}" for w in words)[:2500])


if a.line_times:   # lessons: the exact line times come from the voice builder
    lt = json.load(open(a.line_times))
    lines = parse_lyrics(plan["lyrics"])
    placed = [{"text": l["text"], "start": l["start"], "end": l["end"], "chorus": l.get("chorus", False), "conf": "heard"} for l in lt]
    from align import toks
    tok = []
    for k, l in enumerate(placed):
        ws = toks(l["text"]); d = (l["end"] - l["start"]) / max(1, len(ws))
        tok += [{"w": w, "start": round(l["start"] + d * i, 2), "end": round(l["start"] + d * (i + 0.85), 2), "line": k, "src": "voice"} for i, w in enumerate(ws)]
    q = {"lines": len(placed), "heard_lines": len(placed), "guess_lines": 0, "hidden_lines": 0, "word_recall": 1.0, "score": 1.0}
else:
    placed, tok, q = align_lyrics(plan["lyrics"], words, dur)
print(f"lyric lines: {q['heard_lines']} heard, {q['guess_lines']} placed between heard lines, {q['hidden_lines']} not captioned (of {q['lines']}); word recall {q['word_recall']}")
for l in placed:
    print(f"  {l['conf']:6} {l['start']:7.2f}-{l['end']:7.2f}  {l['text']}")
# a long silent tail (the song model pads songs it did not fill with lyrics) is cut off: end 9 s after the last sung line
trim_to = None
if placed and not a.line_times and dur - (placed[-1]["end"] + 9.0) > 4.0:
    trim_to = round(placed[-1]["end"] + 9.0, 2)
    dur = trim_to
    beats = [b for b in beats if b <= trim_to]
    words = [w for w in words if w["start"] < trim_to]
    print(f"cutting the empty ending: song {trim_to:.0f} s")
json.dump({"bpm": tempo, "beats": [round(float(b), 3) for b in beats], "words": words, "lw": tok, "lines": placed, "duration": round(dur, 2), "trim_to": trim_to,
           "heard_ratio": q["word_recall"], "quality": q}, open(a.out, "w"), indent=1)
