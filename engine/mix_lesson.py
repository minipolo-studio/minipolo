"""Lesson audio: Polo's voice over the soft 'bouncy learn' kid-pop bed, ducked under every word.
  python engine/mix_lesson.py <core> work/   (voice.wav in, music.wav + audio.wav out)"""
import sys, pathlib
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
core, w = sys.argv[1], pathlib.Path(sys.argv[2])
sys.path.insert(0, f"{core}/scripts")
import score
v, sr = sf.read(w / "voice.wav", dtype="float32")
v = resample_poly(v, score.SR // 1000, sr // 1000).astype("float32") if sr != score.SR else v
n = len(v)
m = score.make(n / score.SR + 0.5, 4, "kp_bouncy_learn")[:n]
sf.write(w / "music.wav", m, score.SR)
win = int(0.3 * score.SR); c = np.cumsum(np.concatenate([[0.0], np.abs(v)])); e = (c[win:] - c[:-win]) / win
e = np.concatenate([e, np.zeros(n - len(e))]); act = np.clip(e / 0.035, 0, 1)
k = int(0.35 * score.SR); c2 = np.cumsum(np.concatenate([[0.0], act])); act = np.concatenate([(c2[k:] - c2[:-k]) / k, np.zeros(k)])[:n]
mix = m * (0.42 - 0.27 * act)[:, None] + (v * 1.0)[:, None]
mix /= max(1.0, float(np.abs(mix).max()) / 0.97)
sf.write(w / "audio.wav", mix, score.SR)
print(f"lesson audio {n / score.SR:.1f}s")
