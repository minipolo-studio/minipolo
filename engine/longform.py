"""
Full-length rhymes. A short nursery rhyme is sung 2-4 times with a dance break (and a short intro and outro), so the
video runs about 2.5-3 minutes like other kids' rhyme channels, and the song model is given enough time per line:
when a line has less than ~5 s the model starts SKIPPING lines (seen in tests), so the length of every song is derived from its lyrics.
"""
import re


def lyric_lines(lyrics):
    return [l for l in lyrics.splitlines() if l.strip() and not l.strip().startswith("[")]


def seconds_for(lyrics, bpm):
    """how long the song must be so that no line is squeezed (5.3-6 s per line at slow tempos, 4.8 s at fast ones)"""
    spl = max(4.8, min(6.0, 8 * 60.0 / max(60, bpm)))
    n = len(lyric_lines(lyrics))
    breaks = len(re.findall(r"^\s*\[(instrumental|break|dance[^\]]*)\]", lyrics, flags=re.I | re.M))
    return int(round(min(200, max(80, 16 + spl * n + 8 * breaks))))


def extend(core, target_lines=26, max_reps=4):
    if len(lyric_lines(core)) <= 4:
        max_reps = 6
    """core rhyme text (with its own [Verse]/[Chorus] tags) -> the full song text"""
    n = len(lyric_lines(core))
    reps = max(1, min(max_reps, round(target_lines / max(1, n))))
    body = core.strip()
    parts = ["[Intro]"]
    for r in range(reps):
        parts.append(body)
        if r == (reps - 1) // 2 and reps > 1:
            parts.append("[Instrumental]")
    parts.append("[Outro]")
    return "\n\n".join(parts)
