"""
Mini Polo clay show: one Blender scene for every song and lesson.
  blender -b --python engine/clay_show.py -- <out_dir> <full|stills>
env:
  CORE        path of the You-factory checkout (its scripts/clay_scene.py builds the clay world)
  PLAN        work/plan.json  {big: "B" | "3" | "", props: [{prop, count}], scene: day|night, kind}
  TIMING      work/timing.json (song_timing.py: beats, sung/spoken words, lyric lines)
  CLAY_START/CLAY_END   frame chunk;  CLAY_VERTICAL=1 + CLAY_T0 + CLAY_LEN for a vertical Short
Polo dances on every beat with dance moves that change every 4 bars, claps/jumps/cheers on the words,
the big letter or number drops in when first said, each prop pops in the first time its word is heard
(counting songs: one more prop on every counting word), animals hop on the beat, confetti in choruses.
"""
import bpy, json, math, os, random, re, sys

CORE = os.environ["CORE"]
src = open(os.path.join(CORE, "scripts", "clay_scene.py"), encoding="utf-8").read()
exec(src.split("# ---------------------------------------------------------------- animation")[0])  # the clay world
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "props.py"), encoding="utf-8").read())

P = json.load(open(os.environ["PLAN"], encoding="utf-8"))
T = json.load(open(os.environ["TIMING"], encoding="utf-8"))
NIGHT = P.get("scene") == "night"
VERT = os.environ.get("CLAY_VERTICAL") == "1"
T0 = float(os.environ.get("CLAY_T0", "0")); TLEN = float(os.environ.get("CLAY_LEN", "0")) or T["duration"]
BEATS = T["beats"] or [i * 0.5 for i in range(int(T["duration"] * 2))]
WORDS = T["words"]
DUR = T["duration"]
NUMW = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]


def times(*keys):
    ks = set(keys)
    return [w["start"] for w in WORDS if w["w"] in ks]


def near(ts, t, before=0.12, after=0.35):
    return any(s - before <= t <= s + after for s in ts)


CLAPS, JUMPS = times("clap", "claps"), times("jump", "jumps", "hop")
CHEERS = times("hooray", "yay", "proud", "go", "loud", "wow")
SPINS = times("spin", "turn", "around")
LOOKUP = times("star", "stars", "sky", "high", "moon", "up", "wonder", "diamond", "light")
CHORUS = [(l["start"] - 0.2, l["end"] + 0.3) for l in T["lines"] if l.get("chorus")]
BIG = str(P.get("big") or "")
big_word = BIG.lower()
T_BIG = min(4.0, (times(big_word, *(NUMW[int(BIG) - 1:int(BIG)] if BIG.isdigit() and 0 < int(BIG) <= 10 else []))[:1] or [2.5])[0])


def chorus_w(t):
    w = 0.0
    for a, b in CHORUS:
        w = max(w, min(1, max(0, (t - a + 0.8) / 0.8)) * min(1, max(0, (b + 0.8 - t) / 0.8)))
    return w


def beat_at(t):
    i = max(0, sum(1 for b in BEATS if b <= t) - 1)
    b0 = BEATS[i] if BEATS else 0
    b1 = BEATS[i + 1] if i + 1 < len(BEATS) else b0 + 0.5
    return i, (t - b0) / max(1e-3, b1 - b0)


# ---------------------------------------------------------------- the big letter / number
bpy.data.objects["Text"].data.body = BIG or " "
if not BIG:
    letter_root.location.z = -50
# the old A-song props from clay_scene are not part of the show
apple_root.location.z = -50

# ---------------------------------------------------------------- the cast
SLOTS = ([(2.2, 0.45), (-2.4, 0.1), (1.6, -0.95), (-2.0, -0.9), (2.7, -0.35)] if BIG else
         [(0.8, 0.2), (2.1, -0.25), (-2.4, 0.1), (1.3, -1.0), (-2.0, -0.9)])
cast = []   # (root, appear_time, is_animal, base_scale)
rs = random.Random(5)
count_times = [w["start"] for w in WORDS if w["w"] in NUMW]
for k, item in enumerate(P.get("props", [])[:5]):
    name = item["prop"]
    if name not in PROPS:
        continue
    build, animal = PROPS[name]
    n = max(1, min(10, int(item.get("count", 1))))
    first_t = (times(*words_for(name))[:1] or [3.0 + 4 * k])[0]
    for j in range(n):
        if n == 1:
            x, y = SLOTS[k % len(SLOTS)]; sc = 1.0; at = first_t
        else:  # counting: a row in front, one more on each counting word
            row, col = divmod(j, 5)            # two neat rows of up to 5, right of Polo
            x, y = 0.25 + col * 0.55, -0.75 - row * 0.5; sc = 0.45
            later = [c for c in count_times if c >= first_t - 1]
            at = later[j] if j < len(later) else first_t + 0.6 * j
        root_ = empty(f"slot_{name}_{j}", (x, y, 0))
        inner = empty(f"model_{name}_{j}", (0, 0, 0), root_)
        build(inner)
        cast.append((root_, at, animal, sc, rs.uniform(0, 6)))

confetti = []
for k in range(70):
    c = sphere("confetti", (random.uniform(-3.5, 3.5), random.uniform(-0.6, 1.6), 5), random.uniform(0.04, 0.07), (1, 1, 0.35),
               random.choice(["#ff6b9a", "#ffd23f", "#4fc3f7", "#7cd67c", "#b58cff", "#ff8f4a"]), sub=0, seg=10)
    confetti.append((c, random.uniform(0, 5), random.uniform(0.7, 1.2), random.uniform(0, math.tau)))

stars = []
if NIGHT:
    bd.data.materials[0] = clay("#1c2858", 0.85); g.data.materials[0] = clay("#3d7d45")
    for o in bpy.data.objects:
        if o.name.startswith(("sun", "ray", "cloud")) and o.parent is None:
            o.hide_render = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.05, 0.07, 0.18, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.5
    bpy.data.objects["key"].data.energy = 520; bpy.data.objects["key"].data.color = (0.75, 0.82, 1.0)
    bpy.data.objects["fill"].data.energy = 260; bpy.data.objects["fill"].data.color = (1.0, 0.85, 0.6)
    sphere("moon", (2.9, 6.6, 3.0), 0.62, (1, 0.3, 1), "#fff1b8")
    sphere("moonbite", (3.2, 6.45, 3.12), 0.56, (1, 0.3, 1), "#1c2858")
    r2 = random.Random(3)
    for k in range(16):
        x, z = r2.uniform(-6, 6), r2.uniform(1.6, 3.9)
        if 2.2 < x < 3.6 and z > 2.4:
            continue
        holder = empty(f"skystar{k}", (x, 6.5, z - 0.55))
        star(holder); holder.scale = (r2.uniform(0.25, 0.5),) * 3
        stars.append((holder, r2.uniform(0, math.tau), r2.uniform(1.5, 3.0)))

if VERT:
    scene.render.resolution_x, scene.render.resolution_y = 720, 1280
    cam.data.lens = 32


def pose(frame):
    t = T0 + (math.floor((frame - 1) / 2) * 2) / FPS
    k = math.floor((frame - 1) / 2); rnd = random.Random(k)
    bi, u = beat_at(t)
    bar_i = bi // 4
    move = (bar_i // 4) % 4 if not NIGHT else 9
    cw = chorus_w(t)
    land = math.exp(-u * 9)
    sway = math.sin(math.pi * (bi + u) / 2)
    bounce = (0.07 + 0.05 * cw) * math.sin(math.pi * min(1, u)) if not NIGHT else 0.02 * math.sin(math.pi * u)
    hop = 0.0
    for j in JUMPS:
        if j - 0.05 <= t <= j + 0.45:
            hop = max(hop, 0.38 * math.sin(math.pi * (t - j + 0.05) / 0.5))
    spin = 0.0
    for s_ in SPINS:
        if s_ <= t <= s_ + 0.8:
            spin = math.tau * (t - s_) / 0.8
    root.location = (-1.0 if not NIGHT else -0.4, 0.0, bounce + hop)
    root.rotation_euler = (0, (0.06 if not NIGHT else 0.09) * sway, (0.12 if not NIGHT else 0.05) * sway + spin)
    sq = 1 - (0.1 if not NIGHT else 0.03) * land + (0.06 if hop > 0.05 else 0)
    squash.scale = (1 / math.sqrt(sq), 1 / math.sqrt(sq), sq)
    stepping = move == 2
    sw = 0.45 * math.sin(math.pi * (bi + u)) if stepping else 0.0
    legs["L"].rotation_euler = (sw, 0, 0); legs["R"].rotation_euler = (-sw, 0, 0)
    up = (bi % 2 == 0)
    if move == 0:
        aL = [0, -(0.4 + 2.0 * (1 if up else 0.15)), 0]; aR = [0, 0.4 + 2.0 * (0.15 if up else 1), 0]
    elif move == 1:
        aL = [0, -2.5 - 0.3 * sway, 0]; aR = [0, 2.5 - 0.3 * sway, 0]
    elif move == 2:
        aL = [-0.6 * math.sin(math.pi * (bi + u)), -0.15, 0]; aR = [0.6 * math.sin(math.pi * (bi + u)), 0.15, 0]
    elif move == 3:   # point to the beat: one arm out, the other on the hip
        aL = [0, -0.5, 0]; aR = [-1.2 * (1 if up else 0.6), 1.2, 0]
    else:
        aL = [0.25 * sway, -0.25, 0]; aR = [-0.25 * sway, 0.25, 0]
    if near(CLAPS, t, 0.1, 0.25):
        aL = [-1.35, -0.55, 0]; aR = [-1.35, 0.55, 0]
    elif near(CLAPS, t, 0.35, 0.6):
        aL = [-1.25, -0.95, 0]; aR = [-1.25, 0.95, 0]
    if near(CHEERS, t, 0.1, 0.8) or hop > 0.1:
        aL = [0, -2.7, 0]; aR = [0, 2.7, 0]
    arms["L"].rotation_euler = aL; arms["R"].rotation_euler = aR
    look_up = near(LOOKUP, t, 0.3, 1.4)
    neck.rotation_euler = (-0.28 if look_up else 0.0, 0.1 * sway, 0.25 * math.sin(math.pi * (bar_i + (bi % 4 + u) / 4)) if not NIGHT else 0.1 * sway)
    tail.rotation_euler = (0.1 * math.sin(t * 3), 0, 0.4 * sway)
    for e in eyes:
        e.scale.z = 0.12 if (k % 37 == 0 or k % 53 == 0) else 1.15
    voiced = any(w["start"] - 0.05 <= t <= w["end"] + 0.02 for w in WORDS)
    mouth.scale = (1.4, 0.35, 0.35 + (0.55 * abs(math.sin(t * 18)) if voiced else 0.15) + (0.4 if near(CHEERS, t, 0.1, 0.8) else 0))
    # big letter / number: drops in when first said, then bounces on the beat
    if BIG:
        f = t - (T_BIG - 0.7)
        if f < 0:
            letter_root.location.z = 7; ls = (1, 1, 1)
        elif f < 0.7:
            letter_root.location.z = max(0, 6 - 0.5 * 24.5 * f * f); ls = (0.93, 0.93, 1.12)
        else:
            b_ = f - 0.7
            hopz = 0.45 * math.exp(-b_ * 2.5) * abs(math.sin(b_ * math.pi / 0.4))
            letter_root.location.z = hopz
            ls = (1 + 0.07 * land, 1 + 0.07 * land, 1 - 0.1 * land) if b_ > 1.2 else (1.1, 1.1, 0.85) if hopz < 0.05 else (1, 1, 1)
        letter_root.location.x, letter_root.location.y = 1.05, 0.6 if any(i.get("count", 1) > 1 for i in P.get("props", [])) else 0.15
        letter_root.scale = ls
        letter_root.rotation_euler = (0, 0.05 * sway if f > 2 else 0, 0)
    # the cast: pop in when named, then live on the beat
    for root_, at, animal, sc, ph in cast:
        if t < at:
            root_.scale = (0.001,) * 3; continue
        d = t - at
        pop = min(1.25, 1 - math.exp(-d * 7) * math.cos(d * 13))
        hopz = 0.12 * abs(math.sin(math.pi * (bi + u))) if animal and (bi + int(ph)) % 4 < 2 else 0.0
        s_ = sc * max(0.001, pop)
        root_.scale = (s_ * (1 + 0.05 * land), s_ * (1 + 0.05 * land), s_ * (1 - 0.07 * land))
        root_.location.z = hopz
        root_.rotation_euler = (0, 0.06 * math.sin(math.pi * (bi + u) / 2 + ph), 0.15 * math.sin(t * 0.8 + ph) if animal else 0)
    for c, ph, sp, rot in confetti:
        c.location.z = (4.6 - ((t * sp + ph) % 5)) if cw > 0.3 else -10
        c.rotation_euler = (rot + t * 2, rot, t * 1.5)
    for holder, ph, sp in stars:
        tw = 0.5 + 0.5 * math.sin(t * sp + ph)
        holder.rotation_euler = (0, 0.2 * math.sin(t * 0.7 + ph), 0)
        s0 = holder.get("s0") or holder.scale.x
        holder["s0"] = s0
        holder.scale = (s0 * (0.85 + 0.3 * tw),) * 3
    if VERT:   # portrait: tighter on Polo and the big letter
        cam.location = (-0.5 + 0.12 * math.sin(t * 0.2), -4.3 + 0.35 * cw, 1.15)
        target.location = (-0.4, 0.3, 0.85)
    else:
        cam.location = (-0.2 + 0.35 * math.sin(t * 0.15) + (0.3 if NIGHT else 0), -6.3 + 0.9 * cw + 0.25 * math.sin(t * 0.1),
                        1.5 - 0.1 * cw + (0.3 if NIGHT else 0))
        target.location = (-0.1, 0.3, 0.8 + (0.45 if NIGHT else 0))
    for mp in MAPPINGS:
        mp.inputs["Location"].default_value = (rnd.uniform(-0.004, 0.004), rnd.uniform(-0.004, 0.004), 0)


bpy.app.handlers.frame_change_pre.append(lambda sc, *_: pose(sc.frame_current))

scene.render.engine = "CYCLES"; scene.cycles.device = "CPU"; scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4; scene.cycles.diffuse_bounces = 2; scene.cycles.glossy_bounces = 2
scene.cycles.transmission_bounces = 0; scene.cycles.caustics_reflective = False; scene.cycles.caustics_refractive = False
scene.render.use_persistent_data = True; scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"; scene.view_settings.exposure = -0.15 if not NIGHT else 0.2
try:
    scene.view_settings.look = "AgX - Punchy"
except Exception:  # noqa: BLE001
    pass
total_frames = int(TLEN * FPS)
if MODE == "stills":
    if not VERT:
        scene.render.resolution_x, scene.render.resolution_y = 960, 540
    scene.cycles.samples = 16
    marks = sorted({2.0, T_BIG + 0.3} | {at + 0.6 for _, at, _, _, _ in cast[:3]} | {a + 1.0 for a, _ in CHORUS[:1]})
    for sec in [m for m in marks if T0 <= m < T0 + TLEN][:6]:
        scene.frame_set(int((sec - T0) * FPS) + 1)
        scene.render.filepath = os.path.join(OUT, f"still_{'v' if VERT else 'h'}_{sec:05.1f}.png"); bpy.ops.render.render(write_still=True)
        print("still", sec, flush=True)
else:
    if not VERT:
        scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.cycles.samples = int(os.environ.get("CLAY_SAMPLES", "16"))
    scene.frame_step = 2
    scene.frame_start = int(os.environ.get("CLAY_START", "1"))
    scene.frame_end = min(int(os.environ.get("CLAY_END", str(total_frames))), total_frames)
    scene.render.filepath = os.path.join(OUT, "f_")
    bpy.ops.render.render(animation=True)
