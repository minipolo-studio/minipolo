"""Lab: how well does the speech recogniser hear sung lyrics, and how well does the aligner place the lines?
  python engine/align_lab.py <audio> <plan_or_song.json> <model> <prompt: none|hint|lyrics>"""
import json, os, sys, time, re
import numpy as np, librosa
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from faster_whisper import WhisperModel
from align import align_lyrics
audio, js, model, mode = sys.argv[1:5]
song = json.load(open(js, encoding="utf-8"))
y, _ = librosa.load(audio, sr=16000, mono=True); dur = len(y) / 16000
prompt = None
if mode == "hint":
    prompt = "Polo, Mini Polo"
elif mode == "lyrics":
    prompt = " ".join(l for l in song["lyrics"].replace("\n", " ").split() if not l.startswith("["))[:220]
t0 = time.time()
m = WhisperModel(model, device="cpu", compute_type="int8")
segs, _ = m.transcribe(y.astype(np.float32), language="en", word_timestamps=True, beam_size=5, condition_on_previous_text=False, initial_prompt=prompt)
words = [{"w": re.sub(r"[^a-z0-9'-]", "", w.word.lower()).strip("-"), "start": round(w.start, 2), "end": round(w.end, 2), "p": round(w.probability, 2)} for s in segs for w in (s.words or [])]
words = [w for w in words if w["w"]]
print(f"=== {os.path.basename(audio)} | model {model} | prompt {mode} | {dur:.0f}s audio | {time.time() - t0:.0f}s | {len(words)} words heard")
print("heard:", " ".join(f"{w['w']}@{w['start']:.0f}" for w in words)[:1800])
lines, tok, q = align_lyrics(song["lyrics"], words, dur)
print("quality:", q)
for l in lines:
    print(f"  {l['conf']:6} {l['start']:6.1f}-{l['end']:6.1f}  {l['text']}")
