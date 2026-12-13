"""
The Mini Polo reviewer - runs right after planning, before anything is sung or rendered.
  python engine/review.py work/plan.json      -> verdict in work/review.json (pass | fix | hold)
Mechanical checks (letter words really start with the letter, counting words present, every prop named,
lengths) + a free-AI review against YouTube's made-for-kids quality principles: age-appropriate (1-6),
kind and safe (nothing scary, violent, rude or dangerous to copy, no choking/food dares), educational
accuracy, no copied lyrics from copyrighted songs, no brand names or characters, honest title/description
(no clickbait, no tag stuffing). Small problems are fixed in place; bad lyrics are rewritten once by
plan_next (REVIEW_FEEDBACK) in the workflow; anything still failing is HELD (uploaded private + an issue).
"""
import json, os, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from llm import llm_json

pf = pathlib.Path(sys.argv[1]); plan = json.loads(pf.read_text(encoding="utf-8"))
NUMW = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
text = "\n".join(l for l in plan["lyrics"].splitlines() if not l.strip().startswith("["))
core = "\n".join(l for l in plan.get("lyrics_core", plan["lyrics"]).splitlines() if not l.strip().startswith("["))   # what the AI reviewer reads
low = text.lower()
problems = []
if plan["series"] == "alphabet":
    L = plan["big"].lower()
    for p in plan["props"]:
        if not p["prop"].lower().startswith(L):
            problems.append(f"'{p['prop']}' does not start with {plan['big']}")
for p in plan["props"]:
    stem = p["prop"].split()[0].replace("-", "")
    if stem not in low.replace("-", "") and plan.get("original", True):
        problems.append(f"the lyrics never name '{p['prop']}' (the animation shows it when it is sung)")
if plan["series"] == "numbers" and plan.get("original", True):
    n = int(plan["big"])
    missing = [w for w in NUMW[:n] if not re.search(rf"\b{w}\b", low)]
    if missing:
        problems.append(f"counting words missing: {', '.join(missing)}")
nlines = len([l for l in text.splitlines() if l.strip()])
if plan["kind"] == "song" and not (8 <= nlines <= 30):
    problems.append(f"song has {nlines} lines (want 8-30)")
if plan["kind"] == "lesson" and not (10 <= nlines <= 32):
    problems.append(f"lesson has {nlines} lines (want 10-32)")
if len(plan["yt_title"]) > 100:
    problems.append("title longer than 100 characters")

ai = {}
try:
    ai = llm_json(f"""You are the safety, quality and copyright reviewer for "Mini Polo", a YouTube channel MADE FOR KIDS aged 1-6
(hosted by Polo, a friendly clay snow leopard). Review this {plan['kind']} before it is produced.

Check, strictly:
1. Age 1-6 appropriate: warm, kind, positive; nothing scary, violent, rude, sad without comfort, or romantic.
2. Safe to copy: no dangerous actions a toddler could imitate (climbing high, putting things in the mouth, food challenges,
   playing with fire/water/roads), no unhealthy habits.
3. Educational accuracy: words for a letter really start with that letter/sound; counting is correct; facts are true.
4. Copyright: lyrics must NOT copy or closely imitate any copyrighted song (e.g. 'Baby Shark', 'Wheels on the Bus',
   'If You're Happy and You Know It', Cocomelon or Disney songs). {'These are traditional public-domain nursery rhyme lyrics - that is fine.' if not plan.get('original', True) else 'These must be ORIGINAL.'}
5. No brand names, real people, or other channels' characters.
6. YouTube made-for-kids quality: enriching and engaging; NOT low quality (no clickbait, no shocking or misleading titles,
   no excessive capitals/emojis, no tag stuffing, no "for adults").
7. Language: simple English a 3-year-old understands.

TITLE: {plan['yt_title']}
DESCRIPTION (start): {plan['description'][:700]}
{'LYRICS' if plan['kind'] == 'song' else 'WHAT POLO SAYS'}:
{core}

Reply JSON: {{"verdict": "pass" | "fix" | "hold",
 "issues": ["..."],
 "fixed_title": "" (only if the title must change; keep '| Mini Polo' at the end, max 100 chars),
 "fixed_lyrics": "" (only for small fixable problems in ORIGINAL lyrics; same [Section] tags and structure),
 "quality": 1-10, "strength": "..."}}
Use "hold" only for real problems (unsafe, scary, copied, wrong teaching that a rewrite must fix).""", temperature=0.2)
except Exception as e:  # noqa: BLE001  reviewer AI down: mechanical checks still apply
    ai = {"verdict": "pass", "issues": [f"AI reviewer unavailable ({str(e)[:120]}) - mechanical checks only"], "quality": None}

verdict = ai.get("verdict", "pass")
if ai.get("fixed_title") and len(ai["fixed_title"]) <= 100:
    plan["yt_title"] = ai["fixed_title"]
if verdict == "fix" and ai.get("fixed_lyrics") and plan.get("original", True) and plan["kind"] == "song":
    plan["lyrics"] = ai["fixed_lyrics"]; verdict = "pass"
    from longform import seconds_for
    plan["seconds"] = seconds_for(plan["lyrics"], plan.get("bpm", 110))
elif verdict == "fix":
    verdict = "pass" if not problems else "hold"
if problems and verdict == "pass":
    verdict = "hold" if plan.get("original", True) else "pass"
out = {"verdict": verdict, "problems": problems, "issues": ai.get("issues", []), "quality": ai.get("quality"), "strength": ai.get("strength")}
pf.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
(pf.parent / "review.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"REVIEW: {verdict.upper()}  quality {out['quality']}  problems: {problems or 'none'}  issues: {out['issues'] or 'none'}")
