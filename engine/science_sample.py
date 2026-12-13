"""
Sample builder for the Polo Labs science short.
  python engine/science_sample.py voice  <out_dir>   -> voice.wav, timing.json (spoken words + car times), cap.ass, music.wav   (needs kokoro)
  python engine/science_sample.py assemble <frames_dir> <voice_dir> <out.mp4>
"""
import json, os, re, shutil, subprocess, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SENT = ["How long would it take to drive to the Moon?",
        "The Moon is about three hundred eighty-four thousand kilometers away.",
        "Drive at one hundred kilometers an hour, day and night, without stopping.",
        "It would take about one hundred sixty days.",
        "That is more than five months in the car! Pack lots of snacks."]
CAPS = {1: "The Moon is 384,400 km away.", 2: "At 100 km/h, day and night, non-stop...", 3: "It would take about 160 days.", 4: "More than 5 months in the car! Pack snacks."}
KEYS = {"moon", "384400", "km", "100", "kmh", "160", "days", "months", "snacks", "5"}
W, H, FPS, DUR = 720, 1280, 24, 24.0
sh = lambda *a, **k: subprocess.run(*a, check=True, **k)


def ts(t):
    h, r = divmod(max(0, t), 3600); m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def voice(out):
    os.makedirs(out, exist_ok=True)
    import soundfile as sf
    try:
        import espeakng_loader
        dp = espeakng_loader.get_data_path()
        if len(dp) > 120:
            short = os.path.join(tempfile.gettempdir(), "espeak-ng-data-mhv")
            if not os.path.isdir(short):
                shutil.copytree(dp, short)
            espeakng_loader.get_data_path = lambda: short
    except Exception:  # noqa: BLE001
        pass
    from kokoro import KPipeline
    pipe = KPipeline(lang_code="a"); SR = 24000
    for speed in (1.0, 1.08, 1.16):
        parts, sent_t, t = [np.zeros(int(0.5 * SR), np.float32)], [], 0.5
        for s in SENT:
            a = np.concatenate([np.asarray(x.numpy() if hasattr(x, "numpy") else x, np.float32) for _, _, x in pipe(s, voice="af_heart", speed=speed)])
            sent_t.append((t, t + len(a) / SR)); parts += [a, np.zeros(int(0.4 * SR), np.float32)]; t += len(a) / SR + 0.4
        if t + 1.2 <= DUR:
            break
    print("sentences", [f"{a:.1f}-{b:.1f}" for a, b in sent_t], "speed", speed, flush=True)
    sf.write(f"{out}/voice_raw.wav", np.concatenate(parts), SR)
    words = []
    for s, (a, b) in zip(SENT, sent_t):
        ws = s.split(); tot = sum(len(w) + 2 for w in ws); tt = a
        for w in ws:
            d = (b - a) * (len(w) + 2) / tot
            words.append({"w": re.sub(r"[^a-z0-9']", "", w.lower()), "start": round(tt, 2), "end": round(tt + d * 0.85, 2)}); tt += d
    json.dump({"words": words, "duration": DUR, "car_start": round(sent_t[2][0] - 0.3, 2), "car_end": round(sent_t[3][1] + 0.4, 2), "sent": sent_t}, open(f"{out}/timing.json", "w"))
    # captions
    ass = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2", "", "[V4+ Styles]",
           "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding",
           "Style: Default,Anton,64,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,1,0,1,4,4,2,60,125,300,1", "", "[Events]",
           "Format: Layer,Start,End,Style,Name,Effect,Text"]
    for i, s in enumerate(SENT):
        a, b = sent_t[i]; words_ = CAPS.get(i, s).split()
        chunks, cur = [], []
        for w in words_:
            cur.append(w)
            if len(cur) >= 3 or sum(len(x) for x in cur) > 14 or re.search(r"[.?!,]$", w):
                chunks.append(cur); cur = []
        if cur: chunks.append(cur)
        wts = [sum(len(w) + 2 for w in c) for c in chunks]; tot = sum(wts); tt = a
        for c, wt in zip(chunks, wts):
            d = (b - a) * wt / tot
            txt = " ".join(("{\\c&H3FD2FF&}" + w.upper() + "{\\r}") if re.sub(r"[^a-z0-9]", "", w.lower()) in KEYS else w.upper() for w in c)
            ass.append(f"Dialogue: 0,{ts(tt)},{ts(tt + d)},Default,,0,0,0,,{{\\fscx88\\fscy88\\t(0,120,\\fscx100\\fscy100)\\fad(40,30)}}{txt}")
            tt += d
    open(f"{out}/cap.ass", "w", encoding="utf-8").write("\n".join(ass))
    sh([sys.executable, os.path.join(os.environ["CORE"], "scripts", "music.py"), f"{out}/music.wav", str(int(DUR + 2)), "5", "happy"])


def assemble(frames, vdir, out):
    fonts = os.path.join(os.environ["CORE"], "src", "fonts")
    sh(["ffmpeg", "-v", "error", "-y", "-i", f"{vdir}/voice_raw.wav", "-af", "highpass=f=80,acompressor=threshold=-20dB:ratio=3,aresample=48000", f"{vdir}/voice.wav"])
    sh(["ffmpeg", "-v", "error", "-y", "-framerate", "12", "-pattern_type", "glob", "-i", f"{frames}/f_*.png", "-i", f"{vdir}/voice.wav", "-i", f"{vdir}/music.wav",
        "-filter_complex",
        f"[0:v]fps=24,subtitles={vdir}/cap.ass:fontsdir={fonts},format=yuv420p[v];[1:a]apad,asplit[v1][v2];[2:a]volume=0.5[m];[m][v1]sidechaincompress=threshold=0.02:ratio=8:attack=15:release=400[md];[md][v2]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]",
        "-map", "[v]", "-map", "[a]", "-t", str(DUR), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out])


if sys.argv[1] == "voice":
    voice(sys.argv[2])
else:
    assemble(sys.argv[2], sys.argv[3], sys.argv[4])
