"""
Match the KNOWN lyrics to what was actually heard in the sung audio, so captions and dance moves land on the real singing.

  lines, tok, quality = align_lyrics(lyrics_text, heard_words, duration)

heard_words: [{w, start, end}] from the speech recogniser (it misses and mangles sung words - that is expected).
The lyric words and the heard words are lined up with a global alignment (like diff, but fuzzy), so a missed or
mangled word costs only that word. Each lyric line then gets:
  conf = "heard"  - at least 40% of its words were really heard: times come from the audio
         "guess"  - not heard, but there is room for it between two heard lines: placed in the gap
         "hidden" - not heard and no room: it is NOT captioned (a caption for singing that is not there would be a lie)
tok: every lyric word with a time {w, start, end, line, src}: the audio time if it was heard, else spread inside its line.
quality: {heard_lines, guess_lines, hidden_lines, lines, word_recall, score}   (score 0..1: share of lines solidly heard)
"""
import difflib, re

TOKEN = re.compile(r"[a-z0-9']+")


def toks(s):
    return TOKEN.findall(s.lower().replace("’", "'"))


def parse_lyrics(text):
    lines, section = [], ""
    for raw in text.splitlines():
        raw = raw.strip()
        if raw.startswith("["):
            section = raw.strip("[]").lower(); continue
        if raw:
            lines.append({"text": raw, "section": section, "chorus": "chorus" in section, "key": toks(raw)})
    return [l for l in lines if l["key"]]


_cache = {}


def _sim(a, b):
    if a == b:
        return 2.0
    k = (a, b)
    if k not in _cache:
        r = difflib.SequenceMatcher(None, a, b).ratio()
        _cache[k] = 2.0 * r - 0.5 if (r >= 0.75 and min(len(a), len(b)) >= 3) else -1.2
    return _cache[k]


def _align(L, H, gap_l=-0.8, gap_h=-0.4):
    """semi-global alignment: extra heard words before/after the song are free. Returns for each lyric token the heard index or None."""
    n, m = len(L), len(H)
    S = [[0.0] * (m + 1) for _ in range(n + 1)]
    B = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        S[i][0] = i * gap_l; B[i][0] = 1
    for i in range(1, n + 1):
        Si, Sp, Bi, Li = S[i], S[i - 1], B[i], L[i - 1]
        for j in range(1, m + 1):
            d = Sp[j - 1] + _sim(Li, H[j - 1])
            u = Sp[j] + gap_l
            l_ = Si[j - 1] + gap_h
            if d >= u and d >= l_:
                Si[j] = d; Bi[j] = 0
            elif u >= l_:
                Si[j] = u; Bi[j] = 1
            else:
                Si[j] = l_; Bi[j] = 2
    j = max(range(m + 1), key=lambda jj: S[n][jj])
    pairs = [None] * n
    i = n
    while i > 0:
        if j > 0 and B[i][j] == 0:
            if _sim(L[i - 1], H[j - 1]) > 0:
                pairs[i - 1] = j - 1
            i -= 1; j -= 1
        elif B[i][j] == 1 or j == 0:
            i -= 1
        else:
            j -= 1
    return pairs


def align_lyrics(lyrics_text, heard, duration, min_cover=0.4):
    lines = parse_lyrics(lyrics_text)
    H, HT = [], []
    for w in heard:   # a heard word like "e-i-e-i-o" becomes several tokens sharing its time
        parts = toks(w["w"]) if re.search(r"[^a-z0-9']", w["w"]) else ([w["w"]] if w["w"] else [])
        for q, p in enumerate(parts):
            s, e = w["start"], w["end"]
            HT.append((s + (e - s) * q / len(parts), s + (e - s) * (q + 1) / len(parts))); H.append(p)
    L, owner = [], []
    for k, ln in enumerate(lines):
        for t in ln["key"]:
            L.append(t); owner.append(k)
    pairs = _align(L, H) if L and H else [None] * len(L)

    placed = []
    for k, ln in enumerate(lines):
        idx = [i for i, o in enumerate(owner) if o == k]
        got = [(p, pairs[i]) for p, i in enumerate(idx) if pairs[i] is not None]
        # the words of one sung line sit close together in time: keep the biggest such group, drop strays
        # (a repeated line like "Twinkle, twinkle, little star" can otherwise grab words from a different repetition)
        limit = 0.9 * len(idx) + 2.2
        best = []
        for a_ in range(len(got)):
            grp = [got[a_]]
            for b_ in range(a_ + 1, len(got)):
                if HT[got[b_][1]][1] - HT[got[a_][1]][0] <= limit and HT[got[b_][1]][0] - HT[grp[-1][1]][1] <= 3.0:
                    grp.append(got[b_])
            if len(grp) > len(best):
                best = grp
        for p_, j_ in got:
            if (p_, j_) not in best:
                pairs[idx[p_]] = None
        got = best
        need = max(1, int(len(idx) * min_cover + 0.999))
        rec = {"text": ln["text"], "chorus": ln["chorus"], "section": ln["section"], "n": len(idx), "got": len(got), "conf": "hidden", "start": None, "end": None}
        if len(got) >= need:
            (p0, j0), (p1, j1) = got[0], got[-1]
            span = HT[j1][1] - HT[j0][0]
            per = min(1.2, max(0.25, span / (p1 - p0 + 1))) if p1 > p0 else 0.45
            rec["start"] = max(0.0, HT[j0][0] - p0 * per)
            rec["end"] = HT[j1][1] + (len(idx) - 1 - p1) * per
            rec["conf"] = "heard"
            if len(idx) >= 4 and rec["end"] - rec["start"] < 1.3:   # four or more words squeezed into a blink = a mis-match, not singing
                rec["conf"], rec["start"], rec["end"] = "hidden", None, None
                for p_, j_ in got:
                    pairs[idx[p_]] = None
        placed.append(rec)

    # keep them in order and never overlapping
    last_end = 0.0
    for r in placed:
        if r["conf"] != "heard":
            continue
        r["start"] = max(r["start"], last_end - 0.4)
        r["end"] = max(r["end"], r["start"] + 0.8)
        last_end = r["end"]
    for a, b in zip(placed, placed[1:]):
        if a["conf"] == "heard" and b["conf"] == "heard" and a["end"] > b["start"]:
            mid = (a["end"] + b["start"]) / 2
            a["end"], b["start"] = mid - 0.02, mid

    # lines not heard: if there is room between the heard neighbours, place them there ("guess"); else leave them out
    k = 0
    while k < len(placed):
        if placed[k]["conf"] == "heard":
            k += 1; continue
        k2 = k
        while k2 < len(placed) and placed[k2]["conf"] != "heard":
            k2 += 1
        ta = placed[k - 1]["end"] if k > 0 else 0.5
        tb = placed[k2]["start"] if k2 < len(placed) else duration - 1.0
        grp = placed[k:k2]
        want = sum(0.45 * r["n"] + 0.6 for r in grp)
        room = tb - ta
        if room >= 0.7 * want:
            cur = ta + (room - min(room, want * 1.25)) / 2 if k > 0 and k2 < len(placed) else ta
            span = min(room, want * 1.25)
            for r in grp:
                share = (0.45 * r["n"] + 0.6) / want * span
                r["start"], r["end"], r["conf"] = cur, cur + share - 0.1, "guess"; cur += share
        k = k2

    # a time for every lyric word: the audio's own time if heard, otherwise spread inside its line
    tok = []
    for k, r in enumerate(placed):
        idx = [i for i, o in enumerate(owner) if o == k]
        if r["conf"] == "hidden":
            continue
        a, b = r["start"], max(r["end"], r["start"] + 0.5)
        wts = [len(L[i]) + 1.5 for i in idx]; tot = sum(wts); cum = 0.0
        for i, wt in zip(idx, wts):
            s0, s1 = a + (b - a) * cum / tot, a + (b - a) * (cum + wt) / tot; cum += wt
            if pairs[i] is not None and r["conf"] == "heard":
                s0 = HT[pairs[i]][0]; s1 = max(s0 + 0.12, min(HT[pairs[i]][1], s0 + 1.0))
            tok.append({"w": L[i], "start": round(s0, 2), "end": round(s1, 2), "line": k, "src": "heard" if pairs[i] is not None else "lyric"})

    out = []
    for r in placed:
        if r["conf"] == "hidden":
            continue
        out.append({"text": r["text"], "start": round(r["start"], 2), "end": round(r["end"], 2), "chorus": r["chorus"], "section": r["section"], "conf": r["conf"]})
    nh = sum(1 for r in placed if r["conf"] == "heard"); ng = sum(1 for r in placed if r["conf"] == "guess")
    q = {"lines": len(placed), "heard_lines": nh, "guess_lines": ng, "hidden_lines": len(placed) - nh - ng,
         "word_recall": round(sum(1 for p in pairs if p is not None) / max(1, len(L)), 2), "score": round(nh / max(1, len(placed)), 2)}
    return out, tok, q
