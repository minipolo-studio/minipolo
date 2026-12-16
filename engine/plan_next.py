"""
What does Mini Polo make next?  python engine/plan_next.py <song|lesson> work/plan.json
Follows the rotations in config.json and the pointers in state/progress.json (advanced only after a
successful upload, so a failed day simply retries the same item). Writes lyrics (original songs and
lessons via a free LLM, nursery rhymes from curriculum/rhymes.json), titles, description and the cast.
"""
import json, os, pathlib, re, sys, datetime as dt

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engine"))
from llm import llm_json  # noqa: E402
from longform import extend, seconds_for  # noqa: E402

CFG = json.loads((ROOT / "config.json").read_text())
RHY = json.loads((ROOT / "curriculum" / "rhymes.json").read_text())
STATE = ROOT / "state" / "progress.json"
kind, out = sys.argv[1], pathlib.Path(sys.argv[2])
st = json.loads(STATE.read_text()) if STATE.exists() else {}
get = lambda k: int(st.get(k, 0))
NUMW = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
LETTERS = sorted(CFG["letters"])
SOUNDS = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "ah buh kuh duh eh fff guh huh ih juh kuh lll mmm nnn oh puh kwuh rrr sss tuh uh vvv wuh ks yuh zzz".split()))

rot = CFG["daily"][f"{kind}_rotation"]
series = rot[get(f"{kind}_turn") % len(rot)]
SKIP = int(os.environ.get("PLAN_SKIP", "0") or 0)   # the reviewer rejected the item(s) before: use the next one in the curriculum
FORCE = os.environ.get("PLAN_FORCE", "")          # tests: "rhymes:old_macdonald", "alphabet:B", "numbers:5"
if FORCE:
    series = FORCE.split(":")[0]
today = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d")

SYSTEM = ("You write for Mini Polo, a gentle, joyful YouTube channel for children aged 1-6 hosted by Polo, a friendly clay "
          "snow-leopard explorer. Language: very simple English a 3-year-old understands, short lines, lots of repetition, "
          "warm and encouraging, never scary, never sarcastic, no brand names, no real people, no violence, no food dares, "
          "nothing a child could copy dangerously. Return JSON only.")


FEEDBACK = os.environ.get("REVIEW_FEEDBACK", "")


def ask(prompt, fallback):
    if FEEDBACK:
        prompt += f"\nA reviewer rejected the previous version for these reasons - make sure the new one fixes all of them: {FEEDBACK}"
    try:
        j = llm_json(prompt, SYSTEM)
        if j and (j.get("lyrics") or j.get("lines")):
            return j
    except Exception as e:  # noqa: BLE001
        print("LLM unavailable, using the built-in template:", str(e)[:200])
    return fallback


def song_template(big, things, sound=None, counting=None):
    t = things or ["jump"]
    a = t[0]; b = t[1] if len(t) > 1 else t[0]
    return ("[Verse 1]\n" + (f"{big}, {big}, what starts with {big}?\n" if sound else f"Let's count with Polo, here we go!\n") +
            f"{a.title()}! {b.title()}! Hooray, hooray!\nClap your hands and jump with me,\n" +
            (f"{big} says {sound}, one, two, three!\n" if sound else f"Count them all: {', '.join(counting or ['one', 'two', 'three'])}!\n") +
            f"\n[Chorus]\nClap, clap, clap with Polo!\nJump, jump, jump with Polo!\nSing it loud and sing it proud,\nMini Polo, say it loud!\n"
            f"\n[Verse 2]\nI see " + ", ".join(f"a {x}" for x in t) + ",\nPolo loves them, so do we!\nSpin around and touch the ground,\n{big}, {big}, {big}, what a sound!\n"
            f"\n[Chorus]\nClap, clap, clap with Polo!\nJump, jump, jump with Polo!\nSing it loud and sing it proud,\nMini Polo, say it loud!\n\n[Outro]\nHooray for {big}!")


def theme_template(title, things):
    t = list(things) + list(things)
    return ("[Verse 1]\nLet's sing with Polo, here we go!\n" + f"I see a {t[0]}, I see a {t[1]},\nClap your hands and jump up high,\nWave to the {t[2]}, hooray, hooray!\n"
            "\n[Chorus]\nClap, clap, clap with Polo!\nJump, jump, jump with Polo!\nSing it loud and sing it proud,\nMini Polo, say it loud!\n"
            f"\n[Verse 2]\nHello {t[3]}, hello {t[0]},\nPolo loves them, so do we!\nSpin around and touch the ground,\nSing along, hooray!\n"
            "\n[Chorus]\nClap, clap, clap with Polo!\nJump, jump, jump with Polo!\nSing it loud and sing it proud,\nMini Polo, say it loud!\n\n[Outro]\nHooray for " + title + "!")


def lesson_template(big, things, counting=None):
    L = ["Hello friends! Welcome to Mini Polo!", f"Today we are learning {big}!", f"Look! Here is big {big}!"]
    if counting:
        L += ["Let's count together!"] + [w.title() + "!" for w in counting] + ["How many?", f"{counting[-1].title()}! Hooray!"]
    else:
        L += [f"Say it with me. {big}! {big}! {big}!", f"Let's draw {big} in the air. Ready? Go!"]
        for t_ in things:
            L += ["What's this?", f"It's a {t_}! Can you say {t_}?", f"{t_.title()}! Great job!"]
    L += ["Clap with me! Clap, clap, clap!", "You did so well today!", "See you next time on Mini Polo!"]
    return {"title": f"Learn {big} with Polo", "lines": L}


def tidy(t):
    return re.sub(r"\s+", " ", t).strip()


plan = {"kind": kind, "series": series, "scene": "day", "props": [], "big": "", "bpm": 116, "mood": "party", "skipped": SKIP}

if kind == "song" and series == "rhymes":
    key = FORCE.split(":")[1] if FORCE else CFG["rhyme_order"][(get("rhymes") + SKIP) % len(CFG["rhyme_order"])]
    r = RHY[key]
    plan.update(item=key, title=r["title"], lyrics=extend(r["lyrics"]), lyrics_core=r["lyrics"], scene=r.get("scene", "day"), big=r.get("big", ""), bpm=r.get("bpm", 104),
                mood=r.get("mood", "bouncy"), props=[{"prop": p, "count": 1} for p in r["props"]], original=False)
    plan["yt_title"] = f"{r['title']} | Nursery Rhymes for Kids | Mini Polo"
    plan["learn"] = "Sing along with a classic nursery rhyme - rhythm, rhyme and new words."

elif kind == "song" and series == "themes":
    TH = CFG["themes"]
    th = next((t for t in TH if FORCE and t["id"] == FORCE.split(":")[1]), None) or TH[(get("themes_song") + SKIP) % len(TH)]
    props = th["props"]; names = ", ".join(p.title() for p in props)
    plan.update(item=th["id"], big="", props=[{"prop": p, "count": 1} for p in props], original=True, scene=th.get("scene", "day"),
                mood=th.get("mood", "bouncy"), bpm=th.get("bpm", 110))
    j = ask(
        f"Write an ORIGINAL, catchy sing-along song for toddlers called '{th['title']}' about {th['brief']}. Name these things, spelled "
        f"exactly like this, each at least once in Verse 1 and again later: {', '.join(props)}. Use simple, repeating words a 2-year-old can "
        "copy, and include one easy action for each verse (clap, jump, spin, wave). Include the words 'clap', 'jump' and 'hooray' somewhere "
        "and the name 'Mini Polo' once in the chorus. Do not copy or imitate any existing song. Structure with tags on their own lines: "
        "[Verse 1] (4 lines), [Chorus] (4 lines), [Verse 2] (4 lines), [Chorus] (same 4 lines), [Outro] (1-2 lines). Lines of 4-8 words. "
        'JSON: {"title": "...", "lyrics": "..."}',
        {"title": th["title"], "lyrics": theme_template(th["title"], props)})
    plan.update(title=tidy(j.get("title") or th["title"]), lyrics=j["lyrics"])
    plan["yt_title"] = f"{plan['title']} | {names} | Songs for Kids | Mini Polo"
    plan["learn"] = th["learn"]

elif series == "alphabet":
    L = FORCE.split(":")[1] if FORCE else LETTERS[(get(f"alphabet_{kind}") + SKIP) % 26]
    props = CFG["letters"][L]
    plan.update(item=L, big=L, props=[{"prop": p, "count": 1} for p in props], original=True)
    names = ", ".join(p.title() for p in props)
    if kind == "song":
        j = ask(
            f"Write an ORIGINAL, catchy phonics song for the letter {L} ({L.lower()}). Name these things, spelled exactly like this, "
            f"each at least once in Verse 1: {', '.join(props) or '(no objects - use action words that start with ' + L + ')'}. "
            f"Teach the letter's sound (for example '{L} says ...'). Include the words 'clap' and 'jump' and 'hooray' somewhere, "
            "and the name 'Mini Polo' once in the chorus. Structure with tags on their own lines: [Verse 1] (4 lines), [Chorus] (4 lines), "
            "[Verse 2] (4 lines), [Chorus] (same 4 lines), [Outro] (1-2 lines). Lines of 4-8 words. "
            'JSON: {"title": "...", "lyrics": "..."}', {"title": f"The Letter {L} Song", "lyrics": song_template(L, props, SOUNDS.get(L, L.lower()))})
        plan.update(title=tidy(j.get("title") or f"The Letter {L} Song"), lyrics=j["lyrics"])
        plan["yt_title"] = f"Letter {L} Song" + (f" | {names}" if names else "") + " | ABC Phonics Song for Kids | Mini Polo"
        plan["learn"] = f"The letter {L}: its sound, and words that start with {L}."
    else:
        j = ask(
            f"Write a 2-minute spoken lesson where Polo teaches the letter {L}. 18-24 short lines for Polo to say, in order: "
            f"greet the kids and say 'Welcome to Mini Polo!'; show big {L} (never mention the small/lowercase letter: only the capital is on screen); say the sound three times; draw {L} in the air "
            f"together step by step; then for each of these, ask 'What's this?' on one line and answer it on the next line, spelled exactly: "
            f"{', '.join(props) or '(no objects - use jump and other actions)'}; ask the kids to say each word with Polo; one clap-along line "
            "('Clap with me! Clap, clap, clap!'); a quick recap; and a goodbye ('See you next time on Mini Polo!'). "
            'JSON: {"title": "...", "lines": ["...", "..."]}', lesson_template(L, props))
        lines = [tidy(x) for x in j["lines"] if tidy(x)]
        plan.update(title=tidy(j.get("title") or f"Learn the Letter {L}"), lines=lines, lyrics="[Lesson]\n" + "\n".join(lines), mood="learn", bpm=100)
        plan["yt_title"] = f"Learn the Letter {L} with Polo" + (f" | {names}" if names else "") + " | Phonics for Toddlers | Mini Polo"
        plan["learn"] = f"Recognise the letter {L}, say its sound, and learn {L} words."

elif series == "numbers":
    n = int(FORCE.split(":")[1]) if FORCE else (get(f"numbers_{kind}") + SKIP) % 10 + 1
    prop = CFG["numbers"][str(n)]
    plural = {"fish": "fish", "sheep": "sheep", "mouse": "mice"}.get(prop, prop + ("es" if prop.endswith(("sh", "ch")) else "s"))
    plan.update(item=str(n), big=str(n), props=[{"prop": prop, "count": n}], original=True)
    counting = ", ".join(NUMW[:n])
    if kind == "song":
        j = ask(
            f"Write an ORIGINAL, catchy counting song about counting {n} {plural if n > 1 else prop}. In Verse 1 count them out loud "
            f"exactly like this, one word per item: '{counting}'. Use the word '{prop}' and the number word '{NUMW[n - 1]}' often. Include 'clap', "
            "'jump' and 'hooray' somewhere and 'Mini Polo' once in the chorus. Tags on their own lines: [Verse 1], [Chorus] (4 lines), [Verse 2], "
            '[Chorus] (same), [Outro]. Lines of 4-8 words. JSON: {"title": "...", "lyrics": "..."}', {"title": f"Count to {n}", "lyrics": song_template(str(n), [prop], counting=NUMW[:n])})
        plan.update(title=tidy(j.get("title") or f"Count to {n}"), lyrics=j["lyrics"], mood="bouncy", bpm=110)
        plan["yt_title"] = f"Count to {n} Song | Counting {plural.title()} | Numbers Song for Kids | Mini Polo"
        plan["learn"] = f"Counting from 1 to {n} with {plural}."
    else:
        j = ask(
            f"Write a 2-minute spoken lesson where Polo teaches the number {n}. 18-24 short lines, in order: greet ('Welcome to Mini Polo!'); "
            f"show the number {n}; count {plural} together slowly, one number word per line: {counting}; hold up fingers; ask 'How many?' and "
            "answer; a clap-along that claps the number of times; a recap; goodbye ('See you next time on Mini Polo!'). "
            'JSON: {"title": "...", "lines": ["...", "..."]}', lesson_template(str(n), [prop], NUMW[:n]))
        lines = [tidy(x) for x in j["lines"] if tidy(x)]
        plan.update(title=tidy(j.get("title") or f"Learn the Number {n}"), lines=lines, lyrics="[Lesson]\n" + "\n".join(lines), mood="learn", bpm=100)
        plan["yt_title"] = f"Learn the Number {n} with Polo | Counting {plural.title()} | Numbers for Toddlers | Mini Polo"
        plan["learn"] = f"Recognise the number {n} and count to {n}."

plan["id"] = f"{today}-{kind}-{series}-{str(plan.get('item', 'x')).lower().replace(' ', '-')}"
plan["yt_title"] = plan["yt_title"][:100]
plan["playlist"] = series + ("_lesson" if kind == "lesson" and series != "rhymes" else "")
plan["caption"] = CFG["ace_caption"].get(plan["mood"], CFG["ace_caption"]["bouncy"]) + (", traditional nursery rhyme" if not plan.get("original", True) else "")
plan["hint_words"] = ["Polo", "Mini Polo"] + [p["prop"] for p in plan["props"]] + ([plan["big"]] if plan["big"] else [])
words = plan.get("lyrics_core", plan["lyrics"])
plain = "\n".join(l for l in words.splitlines() if not l.strip().startswith("["))
if kind == "song":   # as long as the lyrics need: ~5 s a line, or the song model skips lines
    plan["seconds"] = seconds_for(plan["lyrics"], plan["bpm"])
credit = ("Original song written for Mini Polo." if plan.get("original", True) and kind == "song" else
          "Traditional nursery rhyme (public domain) with brand-new music by Mini Polo." if kind == "song" else "A Mini Polo lesson.")
plan["description"] = (f"{plan['title']} with Polo, the friendly clay snow leopard! 🐾\n\n"
                       f"What your little one learns: {plan['learn']}\n\nSing and move along: clap, jump and dance with Polo!\n\n"
                       f"{'Lyrics' if kind == 'song' else 'What Polo says'}:\n{plain}\n\n{credit}\nMade with the help of AI tools, in Mini Polo's clay world.\n\n"
                       "For ages 1-6. Watch together, sing together! New songs and lessons every day.\n#MiniPolo #KidsSongs #NurseryRhymes #Phonics")
plan["tags"] = ["mini polo", "kids songs", "nursery rhymes", "phonics song", "abc song", "learning for toddlers", "preschool learning",
                "songs for children", "clay animation", "counting song"] + [p["prop"] for p in plan["props"]]
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: plan[k] for k in ("id", "title", "yt_title", "big", "props")} | {"seconds": plan.get("seconds")}, ensure_ascii=False))
print(plan["lyrics"])
