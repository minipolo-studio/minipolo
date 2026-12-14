"""
Mini Polo clay show: one Blender scene for every song and lesson.
  blender -b --python engine/clay_show.py -- <out_dir> <full|stills>
env:
  CORE        path of the You-factory checkout (its scripts/clay_scene.py builds the clay world)
  PLAN        work/plan.json  {big: "B" | "3" | "", props: [{prop, count}], scene: day|night, kind}
  TIMING      work/timing.json (song_timing.py: beats, sung/spoken words, lyric lines)
  CLAY_START/CLAY_END   frame chunk;  CLAY_VERTICAL=1 + CLAY_T0 + CLAY_LEN for a vertical Short
Polo dances on every beat with dance moves that change every 4 bars, claps/jumps/cheers on the words,
(rhymes: a richer choreography - 12 moves that change every 2 bars and blend into each other, camera shots that change,
animal friends who dance in, and a dance break wherever the music has no singing)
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
LW = T.get("lw") or WORDS          # every lyric word with a time (heard in the audio, or spread inside its line): actions never depend on the recogniser hearing a word
LINES = T["lines"]
DUR = T["duration"]
RICH = P.get("series") == "rhymes" or os.environ.get("FORCE_RICH") == "1"
FORCE_MOVE = os.environ.get("FORCE_MOVE")
NUMW = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]


def times(*keys):
    ks = set(keys)
    return [w["start"] for w in LW if w["w"] in ks]


def near(ts, t, before=0.12, after=0.35):
    return any(s - before <= t <= s + after for s in ts)


CLAPS, JUMPS = times("clap", "claps"), times("jump", "jumps", "hop")
CHEERS = times("hooray", "yay", "proud", "go", "loud", "wow")
SPINS = times("spin", "turn", "around")
LOOKUP = times("star", "stars", "sky", "high", "moon", "up", "wonder", "diamond", "light")
CHORUS = [(l["start"] - 0.2, l["end"] + 0.3) for l in LINES if l.get("chorus")]
FIRST = LINES[0]["start"] if LINES else 3.0
LASTE = LINES[-1]["end"] if LINES else DUR - 3
BREAKS = [(a["end"] + 0.3, b["start"] - 0.3) for a, b in zip(LINES, LINES[1:]) if b["start"] - a["end"] >= 3.0]   # music without singing = dance break
if RICH:
    CHORUS = CHORUS + BREAKS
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
    return i, min(1.5, max(0.0, (t - b0) / max(1e-3, b1 - b0)))   # before the first beat the phase is 0, never negative


# ---------------------------------------------------------------- the big letter / number
bpy.data.objects["Text"].data.body = BIG or " "
if not BIG:
    letter_root.location.z = -50
# the old A-song props from clay_scene are not part of the show
apple_root.location.z = -50

# ---------------------------------------------------------------- the cast
SLOTS = ([(2.2, 0.45), (-2.4, 0.1), (1.6, -0.95), (-2.0, -0.9), (2.7, -0.35)] if BIG else
         [(0.8, 0.2), (2.1, -0.25), (-2.4, 0.1), (1.3, -1.0), (-2.0, -0.9)])
if VERT:   # inside the narrow portrait frame, in front of / beside Polo and the letter
    # with a big letter the props stand IN FRONT: behind Polo and the letter they were hidden (reviewer: ant and alligator missing)
    SLOTS = ([(-0.02, -1.15), (-0.6, -0.7), (0.4, -0.55), (0.65, -1.2), (-0.65, -1.3)] if BIG else
             [(0.85, 0.15), (1.05, -0.85), (-0.1, -1.1), (-1.15, -0.9), (1.2, 0.9)])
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
            x, y = SLOTS[k % len(SLOTS)]; sc = 1.0 if not VERT else (0.55 if BIG else 0.85); at = first_t
        else:  # counting: a row in front, one more on each counting word
            row, col = divmod(j, 5)            # two neat rows of up to 5, right of Polo
            x, y = (0.25 + col * 0.55, -0.75 - row * 0.5) if not VERT else (-0.25 + col * 0.34, -1.0 - row * 0.42); sc = 0.45 if not VERT else 0.34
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
XS = 0.55 if VERT else 1.0   # portrait is only ~3 units wide: Polo, the big letter and the props all move in towards the middle


# ---------------------------------------------------------------- the choreography (rhymes)
def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def mode_at(t):
    if t < FIRST - 0.3:
        return "intro"
    if t > LASTE + 0.3:
        return "outro"
    if any(a_ <= t <= b_ for a_, b_ in BREAKS):
        return "break"
    return "sing"


def line_index(t):
    k_ = 0
    for i_, l_ in enumerate(LINES):
        if l_["start"] <= t:
            k_ = i_
    return k_


MOOD = P.get("mood", "bouncy")
AMP = 0.7 if MOOD in ("lullaby", "gentle") else 1.0
SEQ = {"lullaby": [5, 8, 4, 1, 5, 11, 0, 8], "gentle": [5, 4, 1, 2, 0, 8, 11, 3],
       "bouncy": [0, 4, 6, 7, 3, 1, 10, 9, 2, 11], "party": [0, 9, 6, 7, 4, 10, 3, 1, 2, 11]}.get(MOOD, [0, 4, 6, 7, 3, 1, 10, 9, 2, 11])
SEQ_MODE = {"intro": [4, 1], "outro": [4, 1], "break": [6, 11, 9, 7, 10, 1]}


def block_start(blk):
    i_ = blk * 8
    return BEATS[i_] if i_ < len(BEATS) else i_ * 0.5


def move_for_block(blk):
    tb = block_start(blk)
    md = mode_at(tb)
    if md == "sing":
        return SEQ[(blk * 5 + line_index(tb) * 3) % len(SEQ)]
    return SEQ_MODE[md][blk % len(SEQ_MODE[md])]


def mv(m, ph, bi):
    """One dance move at beat phase ph -> [armL xyz, armR xyz, legL, legR, lean, tilt, hop, spin, neck x, neck z]. 12 moves."""
    s1 = math.sin(math.pi * ph); s2 = math.sin(math.pi * ph / 2); a1 = abs(s1); up = (bi % 2 == 0)
    aL = [0, -0.15, 0]; aR = [0, 0.15, 0]; lL = lR = lean = tilt = hop = spin = nx = nz = 0.0
    if m == 0:      # disco: one arm up, the other down, switching
        aL = [0, -(0.4 + 2.0 * (1 if up else 0.15)), 0]; aR = [0, 0.4 + 2.0 * (0.15 if up else 1), 0]; lean = 0.1 * s2; tilt = 0.05 * s2
    elif m == 1:    # both arms up and sway
        aL = [0, -2.5 - 0.3 * s2, 0]; aR = [0, 2.5 - 0.3 * s2, 0]; lean = 0.14 * s2; tilt = 0.06 * s2; hop = 0.04 * a1
    elif m == 2:    # march on the spot
        lL = 0.5 * s1; lR = -0.5 * s1; aL = [-0.6 * s1, -0.15, 0]; aR = [0.6 * s1, 0.15, 0]; lean = 0.08 * s1
    elif m == 3:    # point out, hand on hip
        aL = [0, -0.5, 0]; aR = [-1.2 * (1 if up else 0.6), 1.2, 0]; lean = -0.1 * s2
    elif m == 4:    # wave both paws overhead
        aL = [0.55 * s1, -2.4, 0]; aR = [-0.55 * s1, 2.4, 0]; lean = 0.1 * s2; nz = 0.15 * s1
    elif m == 5:    # rock the baby: arms cradled, whole body rocking
        aL = [-1.15, 0.35, 0]; aR = [-1.15, -0.35, 0]; lean = 0.22 * s2; tilt = 0.1 * s2; nx = 0.1; nz = 0.2 * s2
    elif m == 6:    # twist
        aL = [0, -1.5, 0]; aR = [0, 1.5, 0]; lean = 0.5 * s1; hop = 0.05 * a1
    elif m == 7:    # bunny hops, paws in front
        aL = [-0.9, -0.3, 0]; aR = [-0.9, 0.3, 0]; hop = 0.22 * a1; lean = 0.05 * s1
    elif m == 8:    # point up at the sky, alternating arms, looking up
        left = (int(ph // 2) % 2 == 0)
        aL = [0, -2.7 if left else -0.3, 0]; aR = [0, 0.3 if left else 2.7, 0]; nx = -0.3; lean = (0.1 if left else -0.1) * (0.5 + 0.5 * a1)
    elif m == 9:    # wiggle
        f = math.sin(4 * math.pi * ph)
        aL = [0.4 * f, -0.9 - 0.4 * f, 0]; aR = [-0.4 * f, 0.9 - 0.4 * f, 0]; lean = 0.12 * f; hop = 0.03
    elif m == 10:   # stomp: hands on hips, big steps
        lL = 0.8 * max(0.0, s1); lR = 0.8 * max(0.0, -s1); aL = [0, -0.45, 0]; aR = [0, 0.45, 0]; lean = 0.1 * s1; hop = 0.05 * a1
    else:           # twirl: a full turn every 4 beats, arms out
        spin = math.tau * smooth((ph / 4.0) % 1.0); aL = [0, -1.6, 0]; aR = [0, 1.6, 0]
    return aL + aR + [lL, lR, lean, tilt, hop, spin, nx, nz]


SHOTS = [(-0.2, -6.3, 1.5, -0.1, 0.3, 0.8), (-0.7, -4.4, 1.15, -0.6, 0.2, 0.85), (1.2, -5.8, 1.4, 0.4, 0.3, 0.85),
         (-1.6, -4.8, 0.55, -0.8, 0.3, 1.0), (-0.9, -3.6, 1.05, -0.9, 0.2, 0.9)]
SHOT_SEQ = [0, 1, 2, 0, 3, 1, 0, 4]


def shot_for_block(q):   # q = 4-bar block
    i_ = q * 16
    tq = BEATS[i_] if i_ < len(BEATS) else i_ * 0.5
    md = mode_at(tq)
    return 0 if md in ("intro", "break") else SHOT_SEQ[q % len(SHOT_SEQ)]


FRIENDS = []
if RICH:
    taken = {i_["prop"] for i_ in P.get("props", [])}
    pool = [n_ for n_ in ["cat", "dog", "rabbit", "duck", "pig", "sheep", "frog", "bear", "lion", "owl", "cow", "turtle"] if n_ not in taken and n_ in PROPS]
    rr_ = random.Random(sum(map(ord, str(P.get("id", "x")))))
    rr_.shuffle(pool)
    for k_, (x_, y_, sc_) in enumerate([(-3.0, 1.3, 0.85), (-1.8, 2.1, 0.7), (3.1, 1.1, 0.85)] if not VERT else [(-1.15, 1.3, 0.6), (0.1, 2.1, 0.5), (1.2, 1.4, 0.6)]):
        if k_ >= len(pool):
            break
        build_, _an = PROPS[pool[k_]]
        r0 = empty(f"friend_{k_}", (x_, y_, 0)); in0 = empty(f"fmodel_{k_}", (0, 0, 0), r0); build_(in0)
        FRIENDS.append((r0, FIRST + 10 + 9 * k_, rr_.uniform(0, 6), sc_))


def pose(frame):
    t = T0 + (math.floor((frame - 1) / 2) * 2) / FPS
    k = math.floor((frame - 1) / 2); rnd = random.Random(k)
    bi, u = beat_at(t)
    bar_i = bi // 4
    ph = bi + u
    move = (bar_i // 4) % 4 if not NIGHT else 9
    cw = chorus_w(t)
    land = math.exp(-u * 9)
    sway = math.sin(math.pi * (bi + u) / 2)
    bounce = (0.07 + 0.05 * cw) * math.sin(math.pi * min(1, u)) if not NIGHT else 0.02 * math.sin(math.pi * u)
    if RICH:
        bounce = (0.05 + 0.05 * cw) * AMP * math.sin(math.pi * min(1, u))
    hop = 0.0
    for j in JUMPS:
        if j - 0.05 <= t <= j + 0.45:
            hop = max(hop, 0.38 * math.sin(math.pi * (t - j + 0.05) / 0.5))
    spin = 0.0
    for s_ in SPINS:
        if s_ <= t <= s_ + 0.8:
            spin = math.tau * (t - s_) / 0.8
    if RICH:
        blk = bi // 8
        m_ = int(FORCE_MOVE) if FORCE_MOVE not in (None, "") else move_for_block(blk)
        vec = mv(m_, ph, bi)
        if blk > 0 and FORCE_MOVE in (None, ""):
            w_ = smooth((t - block_start(blk)) / 0.3)
            if w_ < 1:
                pv = mv(move_for_block(blk - 1), ph, bi)
                vec = [p_ * (1 - w_) + c_ * w_ for p_, c_ in zip(pv, vec)]
        aL, aR = vec[0:3], vec[3:6]
        lgL, lgR, lean_, tilt_, hop_, spin_, nx_, nz_ = vec[6:14]
        root.location = ((-1.0 if not NIGHT else -0.4) * XS, 0.0, bounce + hop + hop_ * AMP)
        root.rotation_euler = (0, tilt_ + 0.03 * sway, lean_ + spin + spin_)
        sq = 1 - (0.1 if not NIGHT else 0.06) * land + (0.06 if (hop + hop_) > 0.05 else 0)
        sq = max(0.5, sq)
        squash.scale = (1 / math.sqrt(sq), 1 / math.sqrt(sq), sq)
        legs["L"].rotation_euler = (lgL, 0, 0); legs["R"].rotation_euler = (lgR, 0, 0)
        neck_extra = (nx_, 0.1 * sway, nz_ + 0.15 * math.sin(math.pi * (bar_i + (bi % 4 + u) / 4)))
    else:
        root.location = ((-1.0 if not NIGHT else -0.4) * XS, 0.0, bounce + hop)
        root.rotation_euler = (0, (0.06 if not NIGHT else 0.09) * sway, (0.12 if not NIGHT else 0.05) * sway + spin)
        sq = 1 - (0.1 if not NIGHT else 0.03) * land + (0.06 if hop > 0.05 else 0)
        sq = max(0.5, sq)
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
        neck_extra = (0.0, 0.1 * sway, 0.25 * math.sin(math.pi * (bar_i + (bi % 4 + u) / 4)) if not NIGHT else 0.1 * sway)
    if near(CLAPS, t, 0.1, 0.25):
        aL = [-1.35, -0.55, 0]; aR = [-1.35, 0.55, 0]
    elif near(CLAPS, t, 0.35, 0.6):
        aL = [-1.25, -0.95, 0]; aR = [-1.25, 0.95, 0]
    if near(CHEERS, t, 0.1, 0.8) or hop > 0.1:
        aL = [0, -2.7, 0]; aR = [0, 2.7, 0]
    arms["L"].rotation_euler = aL; arms["R"].rotation_euler = aR
    look_up = near(LOOKUP, t, 0.3, 1.4)
    neck.rotation_euler = (neck_extra[0] - (0.28 if look_up else 0.0), neck_extra[1], neck_extra[2])
    tail.rotation_euler = (0.1 * math.sin(t * 3), 0, 0.4 * sway)
    for e in eyes:
        e.scale.z = 0.12 if (k % 37 == 0 or k % 53 == 0) else 1.15
    voiced = any(w["start"] - 0.05 <= t <= w["end"] + 0.02 for w in LW)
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
        if VERT:
            ls = tuple(v * 0.75 for v in ls)
        letter_root.location.x, letter_root.location.y = 1.05 * XS, 0.6 if any(i.get("count", 1) > 1 for i in P.get("props", [])) else 0.15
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
    for r0, at_, ph_, sc_ in FRIENDS:
        if t < at_:
            r0.scale = (0.001,) * 3; continue
        d_ = t - at_
        s2_ = sc_ * max(0.001, min(1.25, 1 - math.exp(-d_ * 7) * math.cos(d_ * 13)))
        r0.scale = (s2_ * (1 + 0.05 * land), s2_ * (1 + 0.05 * land), s2_ * (1 - 0.07 * land))
        r0.location.z = (0.08 + 0.2 * cw) * abs(math.sin(math.pi * (bi + u + ph_)))
        r0.rotation_euler = (0, 0.1 * math.sin(math.pi * (bi + u) / 2 + ph_), 0.2 * math.sin(t * 1.1 + ph_))
    if RICH and not VERT:   # camera shots that change every 4 bars, eased
        q = bi // 16
        cur = SHOTS[shot_for_block(q)]
        pre = SHOTS[shot_for_block(q - 1)] if q > 0 else cur
        w_ = smooth((t - (BEATS[q * 16] if q * 16 < len(BEATS) else 0)) / 0.9)
        c_ = [p_ * (1 - w_) + n_ * w_ for p_, n_ in zip(pre, cur)]
        cam.location = (c_[0] + 0.15 * math.sin(t * 0.15) + (0.3 if NIGHT else 0), c_[1] + 0.5 * cw + 0.15 * math.sin(t * 0.1), c_[2] - 0.05 * cw + (0.3 if NIGHT else 0))
        target.location = (c_[3], c_[4], c_[5] + (0.45 if NIGHT else 0))
    elif VERT:   # portrait: tighter on Polo and the big letter
        cam.location = (-0.02 + 0.06 * math.sin(t * 0.2), -4.0 + 0.25 * cw, 1.4)
        target.location = (-0.02, 0.3, 0.6 if BIG and cast else 1.05)   # aim lower: front props stay above the captions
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
    if RICH:   # a look at the camera shots and the animal friends too
        marks = sorted({2.0, FIRST + 4, FIRST + 14, FIRST + 24, FIRST + 31} | {BEATS[16 * q] + 1.2 for q in range(1, 4) if 16 * q < len(BEATS)})
    for sec in [m for m in marks if T0 <= m < T0 + TLEN][:8]:
        scene.frame_set(int((sec - T0) * FPS) + 1)
        scene.render.filepath = os.path.join(OUT, f"still_{'v' if VERT else 'h'}_{sec:05.1f}.png"); bpy.ops.render.render(write_still=True)
        print("still", sec, flush=True)
elif MODE == "poses":   # contact sheet: every dance move on an even and an odd beat
    scene.render.resolution_x, scene.render.resolution_y = 480, 270
    scene.cycles.samples = 8
    for m_ in range(12):
        FORCE_MOVE = str(m_)
        for tag, b_ in (("a", 8), ("b", 9)):
            t_ = BEATS[b_] + 0.4 * (BEATS[b_ + 1] - BEATS[b_])
            scene.frame_set(int(t_ * FPS) + 1)
            scene.render.filepath = os.path.join(OUT, f"pose_{m_:02d}_{tag}.png"); bpy.ops.render.render(write_still=True)
        print("pose", m_, flush=True)
else:
    if not VERT:
        scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.cycles.samples = int(os.environ.get("CLAY_SAMPLES", "16"))
    scene.frame_step = 2
    scene.frame_start = int(os.environ.get("CLAY_START", "1"))
    scene.frame_end = min(int(os.environ.get("CLAY_END", str(total_frames))), total_frames)
    scene.render.filepath = os.path.join(OUT, "f_")
    bpy.ops.render.render(animation=True)
