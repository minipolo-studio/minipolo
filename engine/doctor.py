"""
The Mini Polo doctor - called by every failed make-video run.
  python engine/doctor.py <run_id>
Reads the failing step's log and asks a free AI what happened, then:
  transient / quota  -> re-runs the video once
  needs_user         -> opens an issue that says exactly what you must do (e.g. a login expired)
  bug                -> writes a code fix (engine/*.py or config.json only), checks it compiles, commits it,
                        re-runs the video, and opens an issue describing the patch. At most 3 patches a day,
                        never twice for the same run; if the retry fails again you get an issue instead.
Every decision is logged in state/doctor.json.
"""
import json, os, pathlib, py_compile, re, subprocess, sys, time, datetime as dt
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engine"))
from llm import llm_json

REPO = os.environ["GITHUB_REPOSITORY"]
RUN = sys.argv[1]
LOG = ROOT / "state" / "doctor.json"


def sh(*a, check=True):
    return subprocess.run(list(a), capture_output=True, text=True, check=check)


def issue(title, body):
    title = "[escalate] " + title   # a scheduled Claude check-in picks these up and fixes them
    sh("gh", "issue", "create", "-R", REPO, "--title", title, "--body", body, check=False)


for _ in range(60):  # the failing run calls us before it has fully finished
    if json.loads(sh("gh", "run", "view", RUN, "-R", REPO, "--json", "status").stdout)["status"] == "completed":
        break
    time.sleep(30)
info = json.loads(sh("gh", "run", "view", RUN, "-R", REPO, "--json", "displayTitle,jobs,url").stdout)
title = info["displayTitle"]; url = info["url"]
kind = "lesson" if title.startswith("lesson") else "song"
is_retry = "(retry)" in title
failed = [f"{j['name']} / {s['name']}" for j in info["jobs"] if j.get("conclusion") == "failure"
          for s in j.get("steps", []) if s.get("conclusion") == "failure"]
logtail = sh("gh", "run", "view", RUN, "-R", REPO, "--log-failed", check=False).stdout
logtail = re.sub(r"\x1b\[[0-9;]*m", "", "\n".join(l.split("\t", 2)[-1] for l in logtail.splitlines()))[-7000:]
hist = json.loads(LOG.read_text()) if LOG.exists() else []
if any(str(h.get("run")) == RUN for h in hist):
    sys.exit(print("already handled") or 0)
today = dt.datetime.utcnow().strftime("%Y-%m-%d")
patches_today = sum(1 for h in hist if h.get("date", "").startswith(today) and h.get("action", "").startswith("patched"))
files = sorted(str(p.relative_to(ROOT)) for p in list((ROOT / "engine").glob("*.py")) + [ROOT / "config.json"])
entry = {"run": RUN, "date": dt.datetime.utcnow().strftime("%Y-%m-%d %H:%M"), "failed": failed}


def retry(note):
    if is_retry:
        issue(f"Mini Polo: {kind} video failed twice", f"{note}\n\nRun: {url}\nThe next scheduled run will try again.")
        return "already a retry - opened an issue"
    sh("gh", "workflow", "run", "make-video.yml", "-R", REPO, "--ref", "main", "-f", f"kind={kind}", "-f", "retry=1", check=False)
    return "re-ran the video once"


# jobs that GitHub refused to start never have a log: read GitHub's own note on them
notes = []
for j in info["jobs"]:
    if j.get("conclusion") == "failure" and not j.get("steps"):
        jid = str(j.get("databaseId") or "")
        r = sh("gh", "api", f"repos/{REPO}/check-runs/{jid}/annotations", "--jq", ".[].message", check=False) if jid else None
        notes.append(f"{j['name']}: {(r.stdout.strip() if r else '') or 'did not start'}")
billing = [n for n in notes if re.search(r"spending limit|payments have failed|billing", n, re.I)]
if billing:
    entry.update(kind="needs_user", summary="GitHub would not start the job: " + billing[0][:200], action="opened an issue for you")
    issue("Mini Polo is stopped: GitHub Actions minutes",
          f"GitHub refused to start a job: {billing[0]}\n\n**What to do:** check that github.com/{REPO} is **public** "
          "(Settings - General - Danger Zone - Change visibility). Public repositories run free with no limit; "
          f"private ones have 2,000 minutes a month.\n\nRun: {url}")
    hist.append(entry); LOG.write_text(json.dumps(hist[-200:], indent=1))
    sys.exit(0)
if notes and not logtail.strip():
    logtail = "Jobs did not start: " + "; ".join(notes)

try:
    d = llm_json(f"""A GitHub Actions run that makes a children's video failed. Diagnose it.
Failed steps: {failed}
Code files you may change: {files} (workflow .yml files can NOT be changed by you)
Log (end):
{logtail}
JSON: {{"kind": "transient" | "quota" | "needs_user" | "bug", "summary": "one or two sentences, plain words",
"user_action": "only for needs_user: exact steps for the owner", "files": ["engine/...py"] (only for bug: the files to fix)}}
transient = network hiccup, runner lost, a download/timeout that would likely work on a retry.
quota = a free service's daily limit. needs_user = an expired/missing login, token or secret, or a setting only the owner can change.
bug = our code is wrong and a code change in the listed files would fix it.""", temperature=0.1)
except Exception as e:  # noqa: BLE001
    d = {"kind": "transient", "summary": f"the doctor's AI was unavailable ({str(e)[:100]}); retrying once"}
k = d.get("kind", "transient"); entry.update(kind=k, summary=d.get("summary", ""))
print(f"diagnosis: {k}: {entry['summary']}")

if k in ("transient", "quota"):
    entry["action"] = retry(entry["summary"])
elif k == "needs_user":
    entry["action"] = "opened an issue for you"
    issue(f"Mini Polo needs you: {entry['summary'][:80]}", f"**What happened:** {entry['summary']}\n\n**What to do:** {d.get('user_action', 'see the run log')}\n\nRun: {url}")
elif patches_today >= 3 or is_retry:
    entry["action"] = "bug - patch limit reached or already a retry: opened an issue"
    issue(f"Mini Polo bug needs a look: {entry['summary'][:80]}", f"{entry['summary']}\n\nRun: {url}\n```\n{logtail[-2500:]}\n```")
else:
    targets = [f for f in d.get("files", []) if f in files][:3]
    src = "\n\n".join(f"=== {f} ===\n{(ROOT / f).read_text(encoding='utf-8')[:30000]}" for f in targets)
    try:
        fix = llm_json(f"""Fix this bug with the smallest safe change. Diagnosis: {entry['summary']}
Log (end):
{logtail[-4000:]}
Files:
{src}
JSON: {{"edits": [{{"file": "engine/x.py", "find": "exact existing text (unique in the file)", "replace": "new text"}}],
"explanation": "what was wrong and what you changed, in plain words"}}""", temperature=0.1)
    except Exception as e:  # noqa: BLE001
        fix = {"edits": [], "explanation": f"no fix proposed ({str(e)[:100]})"}
    changed, ok = [], True
    backup = {}
    for ed in fix.get("edits", []):
        f = ROOT / ed.get("file", "")
        if ed.get("file") not in files or not f.exists():
            ok = False; break
        t = backup.setdefault(ed["file"], f.read_text(encoding="utf-8"))
        cur = f.read_text(encoding="utf-8")
        if cur.count(ed.get("find", "\0")) != 1:
            ok = False; break
        f.write_text(cur.replace(ed["find"], ed["replace"]), encoding="utf-8"); changed.append(ed["file"])
    for c in set(changed) if ok else []:
        try:
            if c.endswith(".py"):
                py_compile.compile(str(ROOT / c), doraise=True)
            else:
                json.loads((ROOT / c).read_text())
        except Exception:  # noqa: BLE001
            ok = False
    if ok and changed:
        sh("git", "add", *set(changed))
        sh("git", "-c", "user.name=mini-polo-doctor", "-c", "user.email=mini-polo-doctor@users.noreply.github.com",
           "commit", "-q", "-m", f"doctor: {fix.get('explanation', entry['summary'])[:180]}")
        for _ in range(3):
            if sh("git", "pull", "-q", "--rebase", "origin", "main", check=False).returncode == 0 and \
               sh("git", "push", "-q", "origin", "HEAD:main", check=False).returncode == 0:
                break
            time.sleep(5)
        entry["action"] = f"patched {sorted(set(changed))} and re-ran"
        entry["patch"] = fix.get("explanation", "")
        issue(f"Doctor patched Mini Polo: {entry['summary'][:70]}",
              f"**Problem:** {entry['summary']}\n\n**Fix:** {fix.get('explanation', '')}\n\nFiles: {sorted(set(changed))}\nRun: {url}\n"
              "The video was re-run with the fix. Close this issue if all is well.")
        retry(entry["summary"])
    else:
        for name, t in backup.items():
            (ROOT / name).write_text(t, encoding="utf-8")
        entry["action"] = "could not make a safe fix - opened an issue"
        issue(f"Mini Polo bug needs a look: {entry['summary'][:80]}", f"{entry['summary']}\n\nRun: {url}\n```\n{logtail[-2500:]}\n```")
hist.append(entry)
LOG.write_text(json.dumps(hist[-100:], indent=1, ensure_ascii=False))
print("doctor:", entry["action"])
