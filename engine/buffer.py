"""Backup buffer: fill runs store finished videos in the release buffer-minipolo, slot runs publish the oldest first.
  python engine/buffer.py take <song|lesson>     -> work/ (the oldest stored video of that kind, if any)
  python engine/buffer.py store work/ [--test]   -> store a finished video and move the curriculum past it
  python engine/buffer.py drop                   -> remove the taken video once it is on YouTube
  python engine/buffer.py refill <song|lesson>   -> start one fill run if the buffer is below BUFFER_TARGET"""
import datetime as dt, json, os, pathlib, subprocess, sys, tarfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
TAG = "buffer-minipolo"


def run(*a, check=True):
    return subprocess.run(a, capture_output=True, text=True, check=check, cwd=ROOT)


def load(path, default):
    f = ROOT / path
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else default


def output(**kv):
    with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a") as f:
        f.writelines(f"{k}={v}\n" for k, v in kv.items())


def assets(tag=TAG):
    r = run("gh", "release", "view", tag, "--json", "assets", check=False)
    return sorted(a["name"] for a in json.loads(r.stdout)["assets"]) if r.returncode == 0 else []


def published_titles(days=20):
    since = (dt.datetime.utcnow() - dt.timedelta(days=days)).strftime("%Y-%m-%d")
    return {e["title"] for e in load("state/published.json", []) if not e.get("held") and e["date"] >= since}


def item(video_id):
    """'20261215-song-alphabet-d' -> 'alphabet-d': the letter / number / rhyme / theme, whatever format it was made in."""
    return video_id.split("-", 2)[-1]


def public_log():
    return [e for e in load("state/published.json", []) if not e.get("held")]


def recent_items(days=20):
    since = (dt.datetime.utcnow() - dt.timedelta(days=days)).strftime("%Y-%m-%d")
    return {item(e["id"]) for e in public_log() if e["date"] >= since}


def order(names):
    """Oldest first, but alternate: after a letter song comes a rhyme / theme / numbers song, and the other way round."""
    last = next((e for e in reversed(public_log()) if e.get("kind") == "song"), None)
    had_letter = bool(last) and last.get("series") == "alphabet"
    return sorted(names, key=lambda n: (("-alphabet-" in n) == had_letter, n))


def take(kind):
    # names are <kind>__<UTC stamp>__<id>.tar, so sorting = oldest first
    for name in order([n for n in assets() if n.startswith(kind + "__")]):
        if item(name[:-4].split("__")[-1]) in recent_items():
            print("this letter / song was already posted, leaving it in the buffer:", name)
            continue
        run("gh", "release", "download", TAG, "-p", name, "-D", "/tmp", "--clobber")
        with tarfile.open(f"/tmp/{name}") as t:
            t.extractall(ROOT, filter="data")
        plan = load("work/plan.json", {})
        if plan.get("yt_title") in published_titles():
            print("already published, dropping", name)
            run("gh", "release", "delete-asset", TAG, name, "-y", check=False)
            run("rm", "-rf", "work")
            continue
        print("publishing from the buffer:", name)
        return output(have="true", asset=name)
    print(f"no stored {kind} video - making one now")


def drop():
    run("gh", "release", "delete-asset", TAG, os.environ["ASSET"], "-y")


def pointers(plan, st):
    s, k = plan["series"], plan["kind"]
    return f"{k}_turn", "rhymes" if s == "rhymes" else f"{s}_{k}"


def store(work, test=False):
    work = pathlib.Path(work)
    plan = json.loads((work / "plan.json").read_text(encoding="utf-8"))
    tag = "buffer-test" if test else TAG
    if not test:
        run("git", "pull", "-q", "--rebase", "--autostash", "origin", "main")
        before = json.loads((work / "progress_at_plan.json").read_text()) if (work / "progress_at_plan.json").exists() else {}
        now = load("state/progress.json", {})
        if any(now.get(p, 0) != before.get(p, 0) for p in pointers(plan, now)):
            return print("another run already used this item - not stored")
    stamp = dt.datetime.utcnow().strftime("%Y%m%d%H%M%S")
    name = f"{plan['kind']}__{stamp}__{plan['id']}.tar"
    with tarfile.open(f"/tmp/{name}", "w") as t:
        for pattern in ("plan.json", "timing.json", "review.json", "qa.json", "main.mp4", "thumb.jpg", "short_*.mp4", "post_*.jpg", "story.jpg"):
            for f in sorted(work.glob(pattern)):
                t.add(f, arcname=f"work/{f.name}")
    if run("gh", "release", "view", tag, check=False).returncode:
        run("gh", "release", "create", tag, "--title", "Backup videos", "--latest=false",
            "--notes", "Finished videos waiting for their slot. Taken oldest-first by make-video.")
    run("gh", "release", "upload", tag, f"/tmp/{name}", "--clobber")
    print("stored", name, "in", tag)
    if test:
        return
    for attempt in range(3):   # the next fill must plan the NEXT item
        st = load("state/progress.json", {})
        turn, ptr = pointers(plan, st)
        st[turn] = int(st.get(turn, 0)) + 1
        st[ptr] = int(st.get(ptr, 0)) + 1 + int(plan.get("skipped", 0))
        (ROOT / "state" / "progress.json").write_text(json.dumps(st, indent=1))
        run("git", "add", "state/progress.json")
        run("git", "-c", "user.name=mini-polo-bot", "-c", "user.email=mini-polo-bot@users.noreply.github.com",
            "commit", "-q", "-m", f"buffered {plan['id']}")
        if run("git", "pull", "-q", "--rebase", "origin", "main", check=False).returncode == 0 and \
           run("git", "push", "-q", "origin", "HEAD:main", check=False).returncode == 0:
            break
        run("git", "rebase", "--abort", check=False)
        run("git", "reset", "-q", "--hard", "HEAD~1")
        run("git", "pull", "-q", "--rebase", "origin", "main", check=False)
    else:
        sys.exit("stored, but could not save the curriculum pointer")
    output(stored="true")


def refill(kind):
    if not (ROOT / "state" / "LIVE").exists():
        return
    target = int(os.environ.get("BUFFER_TARGET") or 4)   # per kind (song, lesson)
    have = sum(n.startswith(kind + "__") for n in assets())
    runs = json.loads(run("gh", "run", "list", "-w", "make-video.yml", "-L", "40", "--json", "databaseId,displayTitle,status").stdout)
    busy = sum(r["displayTitle"].startswith(f"buffer fill [{kind}]") and r["status"] != "completed"
               and str(r["databaseId"]) != os.environ.get("GITHUB_RUN_ID") for r in runs)
    print(f"{kind} buffer: {have}/{target} (fills running: {busy})")
    if have + busy < target:
        run("gh", "workflow", "run", "make-video.yml", "--ref", "main", "-f", f"kind={kind}", "-f", "fill=1")
        print("queued a buffer fill")


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "store":
        store(args[0], "--test" in args)
    else:
        {"take": take, "drop": drop, "refill": refill}[cmd](*args)
