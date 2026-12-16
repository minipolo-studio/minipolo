"""Called by the heartbeat every 10 minutes: keep the backup buffer filling until it holds BUFFER_TARGET
videos of each kind. One video at a time (so it never takes render machines from a slot run), and a kind
whose fill started in the last 3 h waits, so a fill that keeps failing cannot loop."""
import datetime as dt, json, os
from buffer import assets, run

runs = json.loads(run("gh", "run", "list", "-w", "make-video.yml", "-L", "40", "--json",
                      "displayTitle,status,createdAt").stdout)


def recently(kind):
    since = (dt.datetime.utcnow() - dt.timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return any(r["displayTitle"].startswith(f"buffer fill [{kind}]") and r["createdAt"] > since for r in runs)


if any(r["status"] != "completed" for r in runs):
    print("top-up: a video is being made - waiting")
else:
    target = int(os.environ.get("BUFFER_TARGET") or 4)
    stored = assets()
    kinds = json.load(open("config.json"))["daily"].get("buffer_kinds", ["song", "lesson"])   # only the kinds that are scheduled
    have = {k: sum(n.startswith(k + "__") for n in stored) for k in kinds}
    print("top-up: buffer " + ", ".join(f"{k} {n}/{target}" for k, n in have.items()))
    for kind in sorted(have, key=have.get):   # the emptiest kind first
        if have[kind] < target and not recently(kind):
            run("gh", "workflow", "run", "make-video.yml", "--ref", "main", "-f", f"kind={kind}", "-f", "fill=1")
            print(f"top-up: started a {kind} fill")
            break
