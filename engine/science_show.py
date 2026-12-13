"""
Polo Labs clay science explainer (sample): one narrated fact, a clay night sky, a host who talks and points.
  blender -b --python engine/science_show.py -- <out_dir> <full|stills>
env: CORE (You-factory checkout, builds the clay world), TIMING (work/timing.json with the spoken words),
     CLAY_START / CLAY_END (raw frame chunk), SCI_LEN (seconds, default 24)
Scene: Polo on a hill at night, a big clay Moon with a face, a ringed planet, twinkling clay stars, a dotted road in the sky
and a little car that drives all the way up to the Moon while the numbers are said. Always vertical 720x1280.
"""
import bpy, json, math, os, random, sys

CORE = os.environ["CORE"]
src = open(os.path.join(CORE, "scripts", "clay_scene.py"), encoding="utf-8").read()
exec(src.split("# ---------------------------------------------------------------- animation")[0])
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "props.py"), encoding="utf-8").read())

T = json.load(open(os.environ["TIMING"], encoding="utf-8"))
WORDS = T["words"]
DUR = float(os.environ.get("SCI_LEN", "24"))
T_CAR0, T_CAR1 = float(T.get("car_start", 5.0)), float(T.get("car_end", 20.0))


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


bpy.data.objects["Text"].data.body = " "
letter_root.location.z = -50
apple_root.location.z = -50
for o in bpy.data.objects:
    if o.name.startswith(("sun", "ray", "cloud")) and o.parent is None:
        o.hide_render = True
bd.data.materials[0] = clay("#1a2554", 0.85); g.data.materials[0] = clay("#3d7d45")
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.04, 0.06, 0.17, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.5
bpy.data.objects["key"].data.energy = 560; bpy.data.objects["key"].data.color = (0.75, 0.82, 1.0)
bpy.data.objects["fill"].data.energy = 280; bpy.data.objects["fill"].data.color = (1.0, 0.85, 0.6)
scene.render.resolution_x, scene.render.resolution_y = 720, 1280
cam.data.lens = 32

# ---------------------------------------------------------------- the sky
moon_root = empty("moonroot", (0.85, 3.6, 3.15))
sphere("moonball", (0, 0, 0), 1.0, (1, 1, 1), "#fff1b8", moon_root, sub=2, seg=32)
for cx, cz, r in ((-0.45, 0.35, 0.2), (0.38, 0.5, 0.15), (0.1, -0.35, 0.26), (-0.5, -0.4, 0.12), (0.55, -0.15, 0.1)):
    y = -math.sqrt(max(0.05, 1 - cx * cx - cz * cz)) * 0.98
    sphere("crater", (cx, y, cz), r, (1, 0.3, 1), "#e6d38f", moon_root, sub=1, seg=16)
face(moon_root, 0.0, -0.99, 0.02, 0.22, 0.07)
planet = empty("planetroot", (-1.55, 5.2, 3.7))
sphere("planetball", (0, 0, 0), 0.5, (1, 1, 1), "#f2b36d", planet, sub=2, seg=24)
torus("ring", (0, 0, 0), 0.85, 0.07, "#ffd8a0", planet, rot=(math.radians(72), 0, math.radians(-20)), scale=(1, 1, 1))
stars = []
r2 = random.Random(4)
for k in range(26):
    x, z = r2.uniform(-2.8, 2.8), r2.uniform(1.4, 5.0)
    if abs(x - 0.85) < 1.5 and 1.9 < z < 4.4:
        continue
    holder = empty(f"skystar{k}", (x, 6.5, z - 0.55))
    star(holder); holder.scale = (r2.uniform(0.25, 0.5),) * 3
    stars.append((holder, r2.uniform(0, math.tau), r2.uniform(1.5, 3.0)))

# ---------------------------------------------------------------- the road in the sky and the car
P0, P1 = (0.62, 0.35, 0.04), (0.78, 3.0, 2.55)


def road(s):
    return (P0[0] + (P1[0] - P0[0]) * s + 0.55 * math.sin(math.pi * s), P0[1] + (P1[1] - P0[1]) * s, P0[2] + (P1[2] - P0[2]) * s)


dashes = []
for k in range(18):
    s = (k + 0.5) / 18
    x, y, z = road(s)
    dd = sphere(f"dash{k}", (x, y, z), 0.085, (1.5, 1.5, 0.55), "#fff1b8", None, sub=1, seg=12)
    dashes.append((dd, s))
car_root = empty("carroot", road(0)); car_in = empty("carin", (0, 0, -0.16), car_root); car(car_in)
car_root.scale = (0.001,) * 3

# ---------------------------------------------------------------- the host
def voiced(t):
    return any(w["start"] - 0.05 <= t <= w["end"] + 0.02 for w in WORDS)


def pose(frame):
    k = math.floor((frame - 1) / 2); t = (k * 2) / FPS
    prog = smooth((t - T_CAR0) / (T_CAR1 - T_CAR0))
    bob = 0.025 * math.sin(t * 2.2)
    root.location = (-0.42, 0.0, bob + (0.18 * abs(math.sin((t - 0.2) * 6)) if t < 2.4 else 0))   # a little hop of hello
    root.rotation_euler = (0, 0.03 * math.sin(t * 0.9), 0.08 * math.sin(t * 0.7))
    sq = 1 - 0.02 * math.sin(t * 2.2)
    squash.scale = (1 / math.sqrt(sq), 1 / math.sqrt(sq), sq)
    legs["L"].rotation_euler = (0, 0, 0); legs["R"].rotation_euler = (0, 0, 0)
    if t < 2.6:      # hello wave
        aL = [0, -0.15, 0]; aR = [0.5 * math.sin(t * 9), 2.3, 0]
    elif t < T_CAR0 + 1:   # pointing up at the Moon
        aL = [0, -0.15, 0]; aR = [0, 2.0 + 0.1 * math.sin(t * 3), 0]
    elif t < T_CAR1 + 1.5:   # watching the car, arms swinging gently
        aL = [0.15 * math.sin(t * 2), -0.5, 0]; aR = [-0.15 * math.sin(t * 2), 0.5, 0]
    else:            # cheer
        aL = [0, -2.6 + 0.2 * math.sin(t * 8), 0]; aR = [0, 2.6 - 0.2 * math.sin(t * 8), 0]
    arms["L"].rotation_euler = aL; arms["R"].rotation_euler = aR
    look = 0.3 if 2.6 < t < T_CAR1 + 1.5 else 0.0
    neck.rotation_euler = (-look, 0.05 * math.sin(t * 1.3), 0.08 * math.sin(t * 1.7))
    tail.rotation_euler = (0.1 * math.sin(t * 3), 0, 0.3 * math.sin(t * 1.5))
    for e in eyes:
        e.scale.z = 0.12 if (k % 37 == 0 or k % 53 == 0) else 1.15
    mouth.scale = (1.4, 0.35, 0.35 + (0.55 * abs(math.sin(t * 18)) if voiced(t) else 0.12) + (0.3 if t > T_CAR1 + 1.5 else 0))
    # moon, planet and stars
    moon_root.location = (0.85 + 0.05 * math.sin(t * 0.5), 3.6, 3.15 + 0.06 * math.sin(t * 0.7))
    moon_root.scale = (1 + 0.025 * math.sin(t * 2), 1, 1 + 0.025 * math.sin(t * 2))
    planet.rotation_euler = (0, 0.15 * math.sin(t * 0.6), 0.1 * math.sin(t * 0.4))
    for holder, ph, sp in stars:
        tw = 0.5 + 0.5 * math.sin(t * sp + ph)
        s0 = holder.get("s0") or holder.scale.x
        holder["s0"] = s0
        holder.scale = (s0 * (0.85 + 0.3 * tw),) * 3
        holder.rotation_euler = (0, 0.2 * math.sin(t * 0.7 + ph), 0)
    for dd, s in dashes:
        pulse = 0.5 + 0.5 * math.sin(t * 4 - s * 9)
        a = 1.0 + 0.5 * pulse * (1 if t > T_CAR0 - 1 else 0)
        dd.scale = (1.5 * a, 1.5 * a, 0.55 * a)
    # the car
    if t < T_CAR0 - 1:
        car_root.scale = (0.001,) * 3
    else:
        d = t - (T_CAR0 - 1)
        pop = max(0.001, min(1.2, 1 - math.exp(-d * 6) * math.cos(d * 12)))
        s = prog
        x, y, z = road(s)
        x2, y2, z2 = road(min(1.0, s + 0.02))
        car_root.location = (x, y, z + 0.02 * math.sin(t * 9))
        yaw = math.atan2(y2 - y, x2 - x); pitch = math.atan2(z2 - z, math.hypot(x2 - x, y2 - y))
        car_root.rotation_euler = (0, -pitch * 0.6, yaw)
        car_root.scale = (0.8 * pop,) * 3
    # camera: starts on Polo, rises with the car, ends looking at the Moon
    cam.location = (-0.02 + 0.05 * math.sin(t * 0.2), -4.2 + 0.4 * prog, 1.4 + 0.3 * prog)
    target.location = (0.15 + 0.15 * prog, 0.5 + 1.2 * prog, 1.05 + 1.15 * prog)


bpy.app.handlers.frame_change_pre.append(lambda sc, *_: pose(sc.frame_current))

scene.render.engine = "CYCLES"; scene.cycles.device = "CPU"; scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4; scene.cycles.diffuse_bounces = 2; scene.cycles.glossy_bounces = 2
scene.cycles.transmission_bounces = 0; scene.cycles.caustics_reflective = False; scene.cycles.caustics_refractive = False
scene.render.use_persistent_data = True; scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"; scene.view_settings.exposure = 0.2
try:
    scene.view_settings.look = "AgX - Punchy"
except Exception:  # noqa: BLE001
    pass
total_frames = int(DUR * FPS)
if MODE == "stills":
    scene.cycles.samples = 16
    for sec in (1.2, 4.0, 9.0, 14.0, 19.0, 22.5):
        scene.frame_set(int(sec * FPS) + 1)
        scene.render.filepath = os.path.join(OUT, f"still_{sec:05.1f}.png"); bpy.ops.render.render(write_still=True)
        print("still", sec, flush=True)
else:
    scene.cycles.samples = int(os.environ.get("CLAY_SAMPLES", "24"))
    scene.frame_step = 2
    scene.frame_start = int(os.environ.get("CLAY_START", "1"))
    scene.frame_end = min(int(os.environ.get("CLAY_END", str(total_frames))), total_frames)
    scene.render.filepath = os.path.join(OUT, "f_")
    bpy.ops.render.render(animation=True)
