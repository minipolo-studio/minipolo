"""
Mini Polo clay prop library (Blender). Exec'd inside clay_show.py after the clay world is built, so the
world's helpers are in scope: sphere, cyl, capsule, empty, clay, finish, bpy, math.
Each builder makes a ~1 unit tall clay object whose root empty sits on the ground, facing the camera (-Y).
PROPS maps a word to (builder, is_animal). Words the song may sing are listed in WORDS (plural forms too).
"""
import bpy, math


def _add(op, name, parent, loc, col, sub=2, **kw):
    op(**kw)
    o = bpy.context.active_object; o.name = name; o.parent = parent; o.location = loc
    return finish(o, col, sub=sub)


def cone(name, loc, r1, r2, depth, col, parent, rot=(0, 0, 0)):
    o = _add(bpy.ops.mesh.primitive_cone_add, name, parent, loc, col, vertices=32, radius1=r1, radius2=r2, depth=depth)
    o.rotation_euler = rot
    return o


def torus(name, loc, R, r, col, parent, rot=(0, 0, 0), scale=(1, 1, 1)):
    o = _add(bpy.ops.mesh.primitive_torus_add, name, parent, loc, col, sub=1, major_radius=R, minor_radius=r)
    o.rotation_euler = rot; o.scale = scale
    return o


def box(name, loc, size, col, parent, rot=(0, 0, 0), bevel=0.05):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object; o.name = name; o.parent = parent; o.location = loc; o.scale = size; o.rotation_euler = rot
    return finish(o, col, sub=2, bevel=bevel)


def face(p, x, y, z, sep=0.09, r=0.05, smile=True, mouth_col="#7a2430"):
    for s in (1, -1):
        sphere("eye", (x + sep * s, y, z), r, (1, 0.7, 1.1), "#1d1a1a", p, gloss=True, sub=1, seg=16)
        sphere("glint", (x + sep * s + r * 0.35, y - r * 0.6, z + r * 0.4), r * 0.3, (1, 1, 1), "#ffffff", p, gloss=True, sub=0, seg=10)
    if smile:
        sphere("smile", (x, y - 0.01, z - r * 2.2), r * 0.9, (1.6, 0.4, 0.5), mouth_col, p, sub=0, seg=12)


W = "#ffffff"; BLK = "#2a2626"


def apple(p):
    sphere("apple", (0, 0, 0.42), 0.42, (1.05, 1, 0.92), "#e8332e", p)
    cyl("stem", (0.02, 0, 0.84), 0.025, 0.2, "#7a4a22", p, rot=(0, 0.15, 0), bevel=0)
    sphere("leaf", (0.15, 0, 0.88), 0.12, (1.2, 0.35, 0.55), "#3fb54a", p)


def ant(p):
    for x, r in ((-0.22, 0.11), (0, 0.09), (0.2, 0.12)):
        sphere("antb", (x, 0, 0.16), r, (1.1, 0.9, 0.9), "#5a3418", p)
    for k in range(3):
        for s in (1, -1):
            capsule("antleg", (-0.05 + 0.1 * (k - 1), 0.06 * s, 0.12), 0.12, 0.018, "#3a2210", p)
    face(p, 0.26, -0.08, 0.2, 0.05, 0.025, False)
    p.scale = (1.6, 1.6, 1.6)


def alligator(p):
    sphere("gbody", (0, 0, 0.28), 0.34, (1.9, 0.95, 0.8), "#4caf50", p)
    sphere("gtail", (-0.72, 0, 0.18), 0.2, (1.8, 0.6, 0.45), "#46a346", p)
    sphere("snout", (0.72, 0, 0.34), 0.2, (1.9, 0.75, 0.38), "#5cbf5c", p)
    sphere("jaw", (0.7, 0, 0.22), 0.17, (1.9, 0.7, 0.3), "#3f9a3f", p)
    for s in (1, -1):
        sphere("geye", (0.55, 0.13 * s, 0.5), 0.07, (1, 1, 1), W, p); sphere("gp", (0.58, 0.15 * s - 0.03, 0.52), 0.035, (1, 1, 1), BLK, p, gloss=True)
    p.rotation_euler = (0, 0, -0.5)


def ball(p):
    sphere("ball", (0, 0, 0.4), 0.4, (1, 1, 1), "#ff5a5a", p)
    torus("stripe", (0, 0, 0.4), 0.4, 0.06, "#ffd23f", p, rot=(math.pi / 2, 0, 0.4))
    torus("stripe2", (0, 0, 0.4), 0.4, 0.06, "#4fc3f7", p, rot=(0.3, 0, 0))


def balloon(p):
    sphere("balloon", (0, 0, 1.0), 0.35, (1, 1, 1.2), "#ff6b9a", p)
    cone("knot", (0, 0, 0.6), 0.05, 0.0, 0.08, "#ff6b9a", p, rot=(math.pi, 0, 0))
    capsule("string", (0, 0, 0.56), 0.55, 0.01, "#ffffff", p)


def banana(p):
    for k in range(9):
        a = -0.9 + k * 0.225
        sphere("ban", (0.5 * math.sin(a), 0, 0.35 - 0.35 * math.cos(a) + 0.3), 0.12 - 0.04 * abs(a), (1, 1, 1), "#ffe14a", p)
    sphere("tip", (0.5 * math.sin(1.05), 0, 0.65 - 0.35 * math.cos(1.05) + 0.02), 0.04, (1, 1, 1), "#5a3a1a", p)


def bee(p):
    sphere("beebody", (0, 0, 0.55), 0.28, (1.25, 1, 1), "#ffd23f", p)
    for x in (-0.1, 0.1):
        torus("stripe", (x, 0, 0.55), 0.26, 0.04, BLK, p, rot=(0, math.pi / 2, 0), scale=(1, 1, 0.98))
    for s in (1, -1):
        sphere("wing", (0, 0.08 * s, 0.85), 0.16, (0.7, 0.25, 1), "#e8f7ff", p)
    face(p, 0.27, -0.18, 0.6, 0.07, 0.04)


def bear(p):
    sphere("bearb", (0, 0, 0.42), 0.36, (1, 0.9, 1.05), "#a0673a", p)
    sphere("bearh", (0, 0, 0.92), 0.26, (1, 0.95, 0.95), "#a0673a", p)
    for s in (1, -1):
        sphere("ear", (0.2 * s, 0, 1.14), 0.08, (1, 0.6, 1), "#8a5530", p)
    sphere("snout", (0, -0.23, 0.88), 0.1, (1.2, 0.8, 0.8), "#e0b48a", p)
    face(p, 0, -0.22, 1.0, 0.09, 0.04, False)


def boat(p):
    sphere("hull", (0, 0, 0.22), 0.45, (1.6, 0.8, 0.45), "#3d7be0", p)
    cyl("mast", (0, 0, 0.75), 0.03, 0.9, "#8b5a2b", p, bevel=0)
    cone("sail", (0.18, 0, 0.8), 0.32, 0.0, 0.7, "#ffffff", p, rot=(0, 0, 0))


def cake(p):
    cyl("cake1", (0, 0, 0.22), 0.45, 0.4, "#ffb6d0", p)
    cyl("cake2", (0, 0, 0.55), 0.32, 0.3, "#fff1e0", p)
    sphere("cherry", (0, 0, 0.82), 0.09, (1, 1, 1), "#e8332e", p)
    for k in range(8):
        a = k * math.tau / 8
        sphere("cream", (0.42 * math.cos(a), 0.42 * math.sin(a), 0.43), 0.07, (1, 1, 0.7), "#ffffff", p, sub=0, seg=12)


def car(p, col="#e8413c"):
    box("carbody", (0, 0, 0.32), (1.1, 0.55, 0.32), col, p)
    box("cabin", (-0.05, 0, 0.6), (0.6, 0.5, 0.3), col, p)
    for x in (-0.35, 0.35):
        for s in (1, -1):
            cyl("wheel", (x, 0.3 * s, 0.16), 0.15, 0.08, BLK, p, rot=(math.pi / 2, 0, 0))
    box("window", (-0.05, -0.26, 0.62), (0.45, 0.02, 0.18), "#9fd8ff", p, bevel=0.01)
    face(p, 0.56, -0.05, 0.36, 0.1, 0.04)


def van(p):
    car(p, "#4fc3f7")


def carrot(p):
    cone("carrot", (0, 0, 0.45), 0.16, 0.02, 0.8, "#ff8f2a", p, rot=(math.pi, 0, 0))
    for k in range(3):
        sphere("top", (0.05 * (k - 1), 0, 0.92), 0.06, (0.6, 0.6, 1.6), "#3fb54a", p)


def cat(p, col="#ffb062"):
    sphere("catb", (0, 0, 0.38), 0.32, (1, 0.85, 1.05), col, p)
    sphere("cath", (0, 0, 0.82), 0.25, (1.1, 0.95, 0.9), col, p)
    for s in (1, -1):
        cone("ear", (0.15 * s, 0, 1.04), 0.08, 0.0, 0.14, col, p)
    capsule("tail", (0.25, 0.25, 0.5), 0.45, 0.05, col, p)
    face(p, 0, -0.22, 0.86, 0.08, 0.04)
    sphere("nose", (0, -0.25, 0.8), 0.025, (1, 1, 1), "#ef7a8a", p)


def clock(p):
    cyl("clock", (0, 0, 0.55), 0.45, 0.15, "#ffd23f", p, rot=(math.pi / 2, 0, 0))
    cyl("dial", (0, -0.07, 0.55), 0.37, 0.04, "#ffffff", p, rot=(math.pi / 2, 0, 0))
    box("hand1", (0, -0.1, 0.68), (0.04, 0.02, 0.26), BLK, p)
    box("hand2", (0.09, -0.1, 0.55), (0.2, 0.02, 0.04), BLK, p)
    for s in (1, -1):
        sphere("foot", (0.25 * s, 0, 0.06), 0.08, (1, 1, 0.7), "#e0a030", p)


def cow(p):
    sphere("cowb", (0, 0, 0.5), 0.38, (1.5, 0.9, 0.9), "#ffffff", p)
    for x, z in ((-0.25, 0.6), (0.2, 0.45), (0.0, 0.75)):
        sphere("spot", (x, -0.3, z), 0.1, (1, 0.4, 1), BLK, p, sub=0, seg=12)
    sphere("cowh", (0.55, 0, 0.75), 0.22, (1, 0.9, 1), "#ffffff", p)
    sphere("muzzle", (0.6, -0.16, 0.66), 0.13, (1.1, 0.7, 0.7), "#ffb6c8", p)
    for s in (1, -1):
        cone("horn", (0.5, 0.12 * s, 0.98), 0.04, 0.0, 0.12, "#fff1c8", p)
        capsule("leg", (0.3 * s, 0, 0.25), 0.22, 0.07, "#ffffff", p); capsule("leg", (-0.3 * s, 0.1, 0.25), 0.22, 0.07, "#ffffff", p)
    face(p, 0.55, -0.2, 0.83, 0.08, 0.035, False)


def crown(p):
    cyl("crownband", (0, 0, 0.2), 0.36, 0.3, "#ffd23f", p)
    for k in range(5):
        a = k * math.tau / 5
        cone("point", (0.34 * math.cos(a), 0.34 * math.sin(a), 0.47), 0.09, 0.0, 0.25, "#ffd23f", p)
        sphere("jewel", (0.37 * math.cos(a), 0.37 * math.sin(a), 0.22), 0.05, (1, 1, 1), ["#e8413c", "#4fc3f7", "#7cd67c"][k % 3], p, gloss=True)


def dog(p):
    cat(p, "#c8955a")
    for o in [c for c in p.children if c.name.startswith("ear")]:
        o.scale = (1, 0.6, 1.4); o.rotation_euler = (0, 2.6, 0)


def drum(p):
    cyl("drum", (0, 0, 0.35), 0.4, 0.6, "#e8413c", p)
    cyl("skin", (0, 0, 0.66), 0.4, 0.04, "#fff1e0", p)
    for s in (1, -1):
        capsule("stick", (0.25 * s, -0.2, 1.05), 0.4, 0.03, "#c8955a", p)


def duck(p):
    sphere("duckb", (0, 0, 0.32), 0.32, (1.3, 0.95, 0.85), "#ffd23f", p)
    sphere("duckh", (0.25, 0, 0.72), 0.2, (1, 1, 1), "#ffd23f", p)
    sphere("beak", (0.46, -0.02, 0.68), 0.09, (1.4, 0.9, 0.45), "#ff8f2a", p)
    face(p, 0.32, -0.15, 0.78, 0.07, 0.035, False)


def egg(p):
    sphere("egg", (0, 0, 0.5), 0.36, (1, 1, 1.35), "#fff6e8", p)


def fish(p):
    sphere("fishb", (0, 0, 0.5), 0.3, (1.5, 0.6, 1), "#ff8f4a", p)
    cone("tail", (-0.5, 0, 0.5), 0.22, 0.0, 0.3, "#ff6b3a", p, rot=(0, math.pi / 2, 0))
    face(p, 0.25, -0.17, 0.58, 0.06, 0.04)


def flower(p):
    cyl("stem", (0, 0, 0.4), 0.03, 0.8, "#3f9a3f", p, bevel=0)
    for k in range(6):
        a = k * math.tau / 6
        sphere("petal", (0.16 * math.cos(a), -0.02, 0.85 + 0.16 * math.sin(a)), 0.1, (1, 0.4, 1), "#ff6b9a", p)
    sphere("centre", (0, -0.05, 0.85), 0.09, (1, 0.6, 1), "#ffd23f", p)


def frog(p):
    sphere("frogb", (0, 0, 0.3), 0.34, (1.15, 1, 0.8), "#5cbf5c", p)
    for s in (1, -1):
        sphere("eyeball", (0.15 * s, -0.08, 0.6), 0.11, (1, 1, 1), "#6fd06f", p)
    face(p, 0, -0.17, 0.6, 0.15, 0.05, False)
    sphere("smile", (0, -0.31, 0.3), 0.06, (2.4, 0.4, 0.4), "#2f6b2f", p)


def gift(p):
    box("gift", (0, 0, 0.32), (0.6, 0.6, 0.6), "#b58cff", p)
    box("ribbon1", (0, 0, 0.32), (0.12, 0.62, 0.62), "#ffd23f", p, bevel=0.02)
    box("ribbon2", (0, 0, 0.32), (0.62, 0.12, 0.62), "#ffd23f", p, bevel=0.02)
    for s in (1, -1):
        sphere("bow", (0.1 * s, 0, 0.68), 0.09, (1.2, 0.6, 0.8), "#ffd23f", p)


def grapes(p):
    k = 0
    for row, n in enumerate((4, 3, 2, 1)):
        for i in range(n):
            sphere("grape", ((i - (n - 1) / 2) * 0.17, -0.02 * (i % 2), 0.9 - row * 0.15), 0.09, (1, 1, 1), "#8e44ad", p, sub=1, seg=14)
    sphere("leaf", (0.05, 0, 1.05), 0.1, (1.3, 0.4, 0.6), "#3fb54a", p)


def hat(p):
    cyl("brim", (0, 0, 0.05), 0.48, 0.06, "#4f6be0", p)
    cyl("top", (0, 0, 0.35), 0.3, 0.55, "#4f6be0", p)
    cyl("band", (0, 0, 0.16), 0.31, 0.1, "#ffd23f", p)


def heart(p):
    for s in (1, -1):
        sphere("lobe", (0.15 * s, 0, 0.72), 0.22, (1, 0.6, 1), "#ff4d7a", p)
    cone("point", (0, 0, 0.42), 0.36, 0.0, 0.5, "#ff4d7a", p, rot=(math.pi, 0, 0))


def icecream(p):
    cone("cone", (0, 0, 0.35), 0.2, 0.02, 0.65, "#e0a860", p, rot=(math.pi, 0, 0))
    sphere("scoop1", (0, 0, 0.75), 0.2, (1, 1, 0.9), "#ffb6d0", p)
    sphere("scoop2", (0, 0, 1.0), 0.17, (1, 1, 0.9), "#bde8ff", p)
    sphere("cherry", (0, 0, 1.18), 0.05, (1, 1, 1), "#e8332e", p)


def key(p):
    torus("keyring", (0, 0, 0.75), 0.16, 0.05, "#ffd23f", p, rot=(math.pi / 2, 0, 0))
    box("shaft", (0, 0, 0.35), (0.08, 0.06, 0.6), "#ffd23f", p, bevel=0.02)
    box("tooth", (0.08, 0, 0.12), (0.12, 0.06, 0.07), "#ffd23f", p, bevel=0.02)


def kite(p):
    import bmesh
    me = bpy.data.meshes.new("kite"); bm = bmesh.new()
    vs = [bm.verts.new(v) for v in ((0, 0, 1.2), (0.3, 0, 0.85), (0, 0, 0.35), (-0.3, 0, 0.85))]
    bm.faces.new(vs); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("kite", me); bpy.context.scene.collection.objects.link(o); o.parent = p
    s = o.modifiers.new("sol", "SOLIDIFY"); s.thickness = 0.06
    finish(o, "#ff6b9a", sub=1)
    for k in range(4):
        sphere("bow", (0.05 * math.sin(k * 2), 0, 0.28 - k * 0.09), 0.04, (1.4, 0.6, 0.8), ["#ffd23f", "#4fc3f7"][k % 2], p, sub=0, seg=10)


def lemon(p):
    sphere("lemon", (0, 0, 0.35), 0.3, (1.35, 1, 1), "#ffe14a", p)
    for s in (1, -1):
        sphere("tip", (0.4 * s, 0, 0.35), 0.06, (1, 1, 1), "#ffe14a", p)


def leaf(p):
    sphere("leaf", (0, 0, 0.5), 0.3, (0.7, 0.2, 1.2), "#3fb54a", p)
    capsule("vein", (0, -0.06, 0.85), 0.6, 0.015, "#2f8a2f", p)


def lion(p):
    for k in range(12):
        a = k * math.tau / 12
        sphere("mane", (0.32 * math.cos(a), 0.02, 0.85 + 0.32 * math.sin(a)), 0.13, (1, 0.7, 1), "#d9822b", p)
    sphere("lionh", (0, -0.05, 0.85), 0.27, (1, 0.9, 1), "#ffc15a", p)
    sphere("lionb", (0, 0.1, 0.35), 0.3, (1, 0.9, 1.1), "#ffc15a", p)
    sphere("snout", (0, -0.27, 0.8), 0.1, (1.3, 0.7, 0.7), "#fff1c8", p)
    face(p, 0, -0.26, 0.93, 0.1, 0.04, False)


def moon(p):
    sphere("moon", (0, 0, 0.6), 0.45, (1, 0.35, 1), "#fff1b8", p)
    face(p, -0.08, -0.16, 0.65, 0.1, 0.04)


def mouse(p):
    sphere("mouseb", (0, 0, 0.25), 0.25, (1.3, 0.9, 0.9), "#b0b0b8", p)
    sphere("mouseh", (0.28, 0, 0.38), 0.15, (1.2, 0.9, 0.9), "#b0b0b8", p)
    for s in (1, -1):
        sphere("ear", (0.24, 0.1 * s, 0.55), 0.09, (0.5, 1, 1), "#ffb6c8", p)
    capsule("tail", (-0.3, 0, 0.25), 0.35, 0.02, "#ffb6c8", p)
    face(p, 0.34, -0.12, 0.42, 0.05, 0.03, False)
    p.scale = (1.4, 1.4, 1.4)


def nest(p):
    torus("nest", (0, 0, 0.18), 0.32, 0.13, "#8b5a2b", p, scale=(1, 1, 0.7))
    for k in range(3):
        sphere("egg", (0.13 * (k - 1), 0, 0.28), 0.1, (1, 1, 1.3), "#bde8ff", p)


def orange(p):
    sphere("orange", (0, 0, 0.4), 0.4, (1, 1, 1), "#ff9a1f", p)
    sphere("leaf", (0.08, 0, 0.82), 0.09, (1.3, 0.4, 0.6), "#3fb54a", p)


def owl(p):
    sphere("owlb", (0, 0, 0.5), 0.36, (1, 0.9, 1.2), "#8b5a2b", p)
    sphere("belly", (0, -0.2, 0.45), 0.24, (1, 0.5, 1.1), "#e0b48a", p)
    for s in (1, -1):
        sphere("eyering", (0.13 * s, -0.27, 0.72), 0.11, (1, 0.4, 1), W, p)
        cone("tuft", (0.2 * s, 0, 0.98), 0.07, 0.0, 0.14, "#8b5a2b", p)
    face(p, 0, -0.32, 0.72, 0.13, 0.05, False)
    cone("beak", (0, -0.33, 0.6), 0.04, 0.0, 0.09, "#ff9a1f", p, rot=(math.pi, 0, 0))


def pail(p):
    cone("pail", (0, 0, 0.3), 0.26, 0.34, 0.55, "#4fc3f7", p)
    torus("handle", (0, 0, 0.6), 0.32, 0.025, "#7d7f86", p, rot=(math.pi / 2, 0, 0), scale=(1, 1, 1))


def pear(p):
    sphere("pearb", (0, 0, 0.32), 0.32, (1, 1, 1), "#b8e04a", p)
    sphere("peart", (0, 0, 0.66), 0.2, (1, 1, 1.1), "#b8e04a", p)
    cyl("stem", (0, 0, 0.9), 0.02, 0.14, "#7a4a22", p, bevel=0)


def pig(p):
    sphere("pigb", (0, 0, 0.4), 0.36, (1.3, 1, 1), "#ffb6c8", p)
    sphere("pigh", (0.38, 0, 0.62), 0.24, (1, 1, 1), "#ffb6c8", p)
    cyl("snout", (0.58, -0.05, 0.58), 0.09, 0.08, "#ff8fb1", p, rot=(0, math.pi / 2, 0.3))
    for s in (1, -1):
        cone("ear", (0.35, 0.13 * s, 0.86), 0.07, 0.0, 0.12, "#ffb6c8", p)
        capsule("leg", (0.2 * s, 0.1, 0.18), 0.15, 0.07, "#ffb6c8", p); capsule("leg", (-0.2 * s, 0, 0.18), 0.15, 0.07, "#ffb6c8", p)
    face(p, 0.47, -0.16, 0.7, 0.08, 0.035, False)


def rabbit(p):
    sphere("rabb", (0, 0, 0.35), 0.3, (1, 0.9, 1.1), "#ffffff", p)
    sphere("rabh", (0, 0, 0.78), 0.22, (1, 0.95, 0.95), "#ffffff", p)
    for s in (1, -1):
        sphere("ear", (0.09 * s, 0, 1.15), 0.07, (0.8, 0.5, 3), "#ffffff", p)
        sphere("earin", (0.09 * s, -0.03, 1.15), 0.04, (0.8, 0.4, 2.6), "#ffb6c8", p)
    face(p, 0, -0.19, 0.82, 0.08, 0.035, False)
    sphere("nose", (0, -0.21, 0.75), 0.025, (1, 1, 1), "#ff8fb1", p)


def rainbow(p):
    for k, col in enumerate(("#ff4d4d", "#ff9a1f", "#ffd23f", "#5cbf5c", "#4fa3f7", "#8e6bdf")):
        torus("band", (0, 0, 0.0), 0.75 - k * 0.09, 0.05, col, p, rot=(math.pi / 2, 0, 0))
    for s in (1, -1):
        for d in (0, 0.18):
            sphere("cloud", (s * (0.5 + d), -0.05, 0.08), 0.18, (1, 0.7, 0.8), W, p)


def rocket(p):
    cyl("rbody", (0, 0, 0.6), 0.22, 0.8, "#ffffff", p)
    cone("nose", (0, 0, 1.12), 0.22, 0.0, 0.3, "#e8413c", p)
    cyl("window", (0, -0.2, 0.75), 0.09, 0.04, "#9fd8ff", p, rot=(math.pi / 2, 0, 0))
    for k in range(3):
        a = k * math.tau / 3
        box("fin", (0.25 * math.cos(a), 0.25 * math.sin(a), 0.28), (0.06, 0.18, 0.3), "#e8413c", p, rot=(0, 0, a))


def sheep(p):
    for k in range(10):
        a = k * math.tau / 10
        sphere("wool", (0.3 * math.cos(a), 0.15 * math.sin(a), 0.5 + 0.12 * math.sin(2 * a)), 0.18, (1, 1, 1), "#ffffff", p)
    sphere("woolc", (0, 0, 0.55), 0.3, (1.2, 0.9, 0.9), "#ffffff", p)
    sphere("sheeph", (0.42, -0.05, 0.62), 0.17, (1, 0.9, 1.1), "#3a3030", p)
    for s in (1, -1):
        capsule("leg", (0.18 * s, 0.05, 0.3), 0.22, 0.05, "#3a3030", p)
    face(p, 0.47, -0.18, 0.68, 0.06, 0.03, False)


def snail(p):
    sphere("body", (0, 0, 0.12), 0.15, (3, 1, 0.8), "#c8e070", p)
    for k in range(3):
        torus("shell", (-0.05, 0, 0.42), 0.26 - k * 0.08, 0.07, "#d9822b", p, rot=(math.pi / 2, 0, 0))
    for s in (1, -1):
        capsule("stalk", (0.42, 0.05 * s, 0.45), 0.2, 0.02, "#c8e070", p)
    face(p, 0.4, -0.1, 0.22, 0.05, 0.03)


def spider(p):
    sphere("spb", (0, 0, 0.3), 0.24, (1, 1, 0.9), "#5b4a8a", p)
    for k in range(4):
        for s in (1, -1):
            o = capsule("spleg", (0.2 * s, -0.1 + 0.07 * k, 0.3), 0.35, 0.025, "#3a2e5a", p)
            o.rotation_euler = (0, -0.9 * s, 0)
    face(p, 0, -0.21, 0.35, 0.07, 0.04)


def star(p):
    import bmesh
    me = bpy.data.meshes.new("star"); bm = bmesh.new(); r = 0.5
    ring = [bm.verts.new(((r if k % 2 == 0 else r * 0.45) * math.cos(math.pi / 2 + k * math.pi / 5), 0,
                          0.55 + (r if k % 2 == 0 else r * 0.45) * math.sin(math.pi / 2 + k * math.pi / 5))) for k in range(10)]
    f, b = bm.verts.new((0, -0.18, 0.55)), bm.verts.new((0, 0.18, 0.55))
    for k in range(10):
        bm.faces.new((ring[k], ring[(k + 1) % 10], f)); bm.faces.new((ring[(k + 1) % 10], ring[k], b))
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("star", me); bpy.context.scene.collection.objects.link(o); o.parent = p
    finish(o, "#ffd23f", sub=2)
    face(p, 0, -0.2, 0.6, 0.08, 0.04)


def sun(p):
    sphere("sunb", (0, 0, 0.6), 0.36, (1, 0.5, 1), "#ffd23f", p)
    for k in range(10):
        a = k * math.tau / 10
        sphere("ray", (0.52 * math.cos(a), 0, 0.6 + 0.52 * math.sin(a)), 0.07, (1, 0.6, 1), "#ffb02e", p)
    face(p, 0, -0.17, 0.66, 0.1, 0.045)


def tree(p):
    cyl("trunk", (0, 0, 0.3), 0.1, 0.6, "#8b5a2b", p)
    sphere("crown", (0, 0, 0.85), 0.38, (1, 1, 1.1), "#4fae4a", p)


def turtle(p):
    sphere("shell", (0, 0, 0.3), 0.36, (1.2, 1, 0.75), "#5cbf5c", p)
    for x, y in ((0.12, -0.3), (-0.15, -0.28), (0.0, -0.33)):
        sphere("plate", (x, y, 0.38), 0.08, (1, 0.4, 1), "#3f9a3f", p, sub=0, seg=12)
    sphere("head", (0.5, -0.05, 0.3), 0.14, (1.1, 1, 1), "#9fe07a", p)
    face(p, 0.56, -0.14, 0.35, 0.05, 0.03)
    for s in (1, -1):
        sphere("leg", (0.25 * s, 0.2, 0.08), 0.08, (1.2, 1, 0.6), "#9fe07a", p)


def umbrella(p):
    sphere("canopy", (0, 0, 0.9), 0.5, (1, 1, 0.5), "#e8413c", p)
    capsule("handle", (0, 0, 0.9), 0.75, 0.03, "#7a4a22", p)
    torus("hook", (0.06, 0, 0.13), 0.07, 0.03, "#7a4a22", p, rot=(math.pi / 2, 0, 0))


def watermelon(p):
    sphere("rind", (0, 0, 0.3), 0.42, (1.2, 0.5, 0.7), "#3f9a3f", p)
    sphere("flesh", (0, -0.12, 0.33), 0.36, (1.15, 0.2, 0.62), "#ff5a6e", p)
    for k in range(5):
        sphere("seed", (-0.25 + 0.12 * k, -0.2, 0.36 + 0.06 * (k % 2)), 0.02, (1, 1, 1.4), BLK, p, sub=0, seg=8)


def whale(p):
    sphere("whaleb", (0, 0, 0.4), 0.4, (1.6, 1, 0.9), "#4f8be0", p)
    sphere("belly", (0.05, -0.2, 0.3), 0.3, (1.4, 0.5, 0.6), "#bde8ff", p)
    cone("tail", (-0.7, 0, 0.55), 0.18, 0.0, 0.3, "#4f8be0", p, rot=(0, -math.pi / 2 + 0.5, 0))
    face(p, 0.45, -0.3, 0.5, 0.08, 0.04)
    for k in range(3):
        sphere("spout", (0.2, 0, 0.9 + 0.12 * k), 0.06 - 0.01 * k, (1, 1, 1), "#bde8ff", p)


def xylophone(p):
    for k, col in enumerate(("#ff4d4d", "#ff9a1f", "#ffd23f", "#5cbf5c", "#4fa3f7", "#8e6bdf")):
        box("bar", (-0.45 + k * 0.18, 0, 0.2), (0.14, 0.5 - k * 0.05, 0.06), col, p, bevel=0.02)
    for s in (1, -1):
        capsule("mallet", (0.3 * s, -0.3, 0.75), 0.4, 0.025, "#c8955a", p)
        sphere("head", (0.3 * s, -0.3, 0.78), 0.06, (1, 1, 1), "#e8413c", p)


def yoyo(p):
    for s in (1, -1):
        cyl("half", (0, 0.07 * s, 0.4), 0.3, 0.1, "#e8413c", p, rot=(math.pi / 2, 0, 0))
    capsule("string", (0, 0, 1.1), 0.7, 0.01, "#ffffff", p)


def zebra(p):
    sphere("zb", (0, 0, 0.55), 0.3, (1.6, 0.85, 0.85), "#ffffff", p)
    for k in range(5):
        torus("stripe", (-0.3 + 0.15 * k, 0, 0.55), 0.27, 0.025, BLK, p, rot=(0, math.pi / 2, 0), scale=(1, 0.85, 1))
    sphere("zh", (0.5, 0, 0.85), 0.17, (1.4, 0.8, 0.9), "#ffffff", p)
    sphere("mane", (0.38, 0, 0.98), 0.06, (2.5, 0.5, 0.8), BLK, p)
    for s in (1, -1):
        capsule("leg", (0.3 * s, 0.1, 0.3), 0.3, 0.05, "#ffffff", p); capsule("leg", (-0.3 * s, -0.05, 0.3), 0.3, 0.05, "#ffffff", p)
    face(p, 0.6, -0.13, 0.9, 0.07, 0.03, False)


def cloud(p):
    for dx, dz, r in ((0, 0.5, 0.3), (0.3, 0.42, 0.22), (-0.3, 0.42, 0.22)):
        sphere("cloud", (dx, 0, dz), r, (1, 0.7, 0.85), W, p)
    face(p, 0, -0.2, 0.5, 0.1, 0.04)


def cup(p):
    cyl("cup", (0, 0, 0.3), 0.26, 0.55, "#4fc3f7", p)
    torus("handle", (0.3, 0, 0.32), 0.12, 0.04, "#4fc3f7", p, rot=(math.pi / 2, 0, 0))


def nut(p):
    sphere("nut", (0, 0, 0.3), 0.26, (1, 1, 1.2), "#a0673a", p)
    sphere("cap", (0, 0, 0.55), 0.24, (1, 1, 0.5), "#6b4524", p)


PROPS = {
    "apple": (apple, False), "ant": (ant, True), "alligator": (alligator, True), "ball": (ball, False), "balloon": (balloon, False),
    "banana": (banana, False), "bee": (bee, True), "bear": (bear, True), "boat": (boat, False), "cake": (cake, False), "car": (car, False),
    "carrot": (carrot, False), "cat": (cat, True), "clock": (clock, False), "cow": (cow, True), "crown": (crown, False), "cup": (cup, False),
    "dog": (dog, True), "drum": (drum, False), "duck": (duck, True), "egg": (egg, False), "fish": (fish, True), "flower": (flower, False),
    "frog": (frog, True), "gift": (gift, False), "grapes": (grapes, False), "hat": (hat, False), "heart": (heart, False),
    "ice cream": (icecream, False), "key": (key, False), "kite": (kite, False), "lemon": (lemon, False), "leaf": (leaf, False),
    "lion": (lion, True), "moon": (moon, False), "mouse": (mouse, True), "nest": (nest, False), "nut": (nut, False), "orange": (orange, False),
    "owl": (owl, True), "pail": (pail, False), "pear": (pear, False), "pig": (pig, True), "rabbit": (rabbit, True), "rainbow": (rainbow, False),
    "rocket": (rocket, False), "sheep": (sheep, True), "snail": (snail, True), "spider": (spider, True), "star": (star, False), "sun": (sun, False),
    "tree": (tree, False), "turtle": (turtle, True), "umbrella": (umbrella, False), "van": (van, False), "watermelon": (watermelon, False),
    "whale": (whale, True), "xylophone": (xylophone, False), "yo-yo": (yoyo, False), "zebra": (zebra, True), "cloud": (cloud, False),
}


def words_for(name):
    base = name.replace("-", "").replace(" ", "")
    w = {name.replace("-", "").split()[0], base, base + "s", base + "es"}
    extra = {"ice cream": {"ice", "icecream", "cream"}, "mouse": {"mice"}, "sheep": {"sheep"}, "fish": {"fish", "fishes"},
             "yo-yo": {"yoyo", "yo"}, "grapes": {"grape", "grapes"}, "pail": {"pail", "bucket"}}
    return w | extra.get(name, set())
