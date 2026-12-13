"""
Polo speaks a lesson (Chatterbox, af_sky reference, excited - the owner-approved voice).
  <chatterbox venv>/bin/python engine/lesson_voice.py work/plan.json <ref.wav> work/
-> work/voice.wav (24 kHz) + work/line_times.json. Questions get a longer pause so little viewers can answer.
"""
import json, os, re, sys, zlib, pathlib
import numpy as np, soundfile as sf, torch
from chatterbox.tts import ChatterboxTTS

plan = json.load(open(sys.argv[1], encoding="utf-8")); ref = sys.argv[2]; out = pathlib.Path(sys.argv[3])
cfg = json.load(open(pathlib.Path(__file__).resolve().parent.parent / "config.json"))["voice"]
torch.set_num_threads(os.cpu_count() or 4)
m = ChatterboxTTS.from_pretrained(device="cpu")
LEAD = 3.0
parts, t, times = [np.zeros(int(m.sr * LEAD), "float32")], LEAD, []
for line in plan["lines"]:
    torch.manual_seed(zlib.crc32(line.encode()))
    w = m.generate(line, audio_prompt_path=ref, exaggeration=cfg["exaggeration"], cfg_weight=cfg["cfg"]).squeeze(0).numpy().astype("float32")
    idx = np.where(np.abs(w) > 0.015)[0]
    if len(idx):
        w = w[max(0, idx[0] - 240): idx[-1] + 480]
    times.append({"text": line, "start": round(t, 2), "end": round(t + len(w) / m.sr, 2), "chorus": bool(re.search(r"(?i)clap", line))})
    gap = 1.3 if line.rstrip().endswith("?") else 0.45
    parts += [w, np.zeros(int(m.sr * gap), "float32")]
    t += len(w) / m.sr + gap
    print(f"{times[-1]['start']:6.1f}s  {line}", flush=True)
parts.append(np.zeros(int(m.sr * 2.5), "float32"))
sf.write(out / "voice.wav", np.concatenate(parts), m.sr)
json.dump(times, open(out / "line_times.json", "w"), indent=1)
