import bpy, math

def _mat(c):
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (c[0], c[1], c[2], 1)
    return m

def _box(size, loc, color, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.scale = size
    o.data.materials.append(_mat(color))
    if parent:
        o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    return o

def _empty(sc, loc, parent=None):
    e = bpy.data.objects.new("e", None)
    sc.collection.objects.link(e)
    if parent:
        e.parent = parent
    e.location = loc
    return e

def build(sc, spec, at=(0, 0, 0)):
    s = spec.get("scale", 1.0)
    root = _empty(sc, at)
    root.name = spec["name"]
    root.scale = (s, s, s)
    hs = spec.get("head_size", [0.9, 0.9, 0.9])
    tw = spec.get("torso_size", [1, 0.5, 1.2])
    ll = spec.get("leg_len", 1.0)
    skin, tor, leg = spec["skin"], spec["torso"], spec["legs"]
    top = ll + tw[2]
    hz = top + hs[2] / 2
    _box(tw, (0, 0, ll + tw[2] / 2), tor, root)
    _box(hs, (0, 0, hz), skin, root)
    limbs = {}
    for n, x in (("legL", -tw[0] / 4), ("legR", tw[0] / 4)):
        pv = _empty(sc, (x, 0, ll), root)
        _box((tw[0] * 0.45, 0.5, ll), (0, 0, -ll / 2), leg, pv)
        limbs[n] = pv
    arm_len = tw[2]
    for i in range(1 + spec.get("extra_arm_pairs", 0)):
        z = top - 0.1 - i * 0.6
        hand = skin if i == 0 else spec.get("extra_arm_color", [c * 0.6 for c in skin])
        sleeve = tor if i == 0 else [c * 0.8 for c in tor]
        px = tw[0] / 2 + 0.25 + 0.36 * i
        dep = 0.5 if i == 0 else 0.46
        for side, sx in (("L", -1), ("R", 1)):
            pv = _empty(sc, (sx * px, 0, z), root)
            _box((0.5, dep, arm_len * 0.6), (0, 0, -arm_len * 0.3), sleeve, pv)
            _box((0.5, dep, arm_len * 0.4), (0, 0, -arm_len * 0.8), hand, pv)
            limbs[f"arm{side}{i}"] = pv
            if i > 0:
                w = px - tw[0] / 2 + 0.1
                _box((w, 0.4, 0.35), (sx * (tw[0] / 2 + w / 2 - 0.05), 0, z - 0.05), sleeve, root)
    fy = -hs[1] / 2 - 0.01
    dark = (0.02, 0.02, 0.02)
    eyes, brows, mouth = [], [], []
    for sx in (-1, 1):
        sc_e, loc_e = (0.14, 0.04, 0.18), (sx * hs[0] * 0.22, fy, hz + hs[2] * 0.1)
        eyes.append((_box(sc_e, loc_e, dark, root), sc_e, loc_e))
        sc_b, loc_b = (0.22, 0.04, 0.05), (sx * hs[0] * 0.22, fy, hz + hs[2] * 0.28)
        brows.append((_box(sc_b, loc_b, dark, root), sc_b, loc_b))
    sc_m, loc_m = (0.3, 0.04, 0.06), (0, fy, hz - hs[2] * 0.25)
    mouth.append((_box(sc_m, loc_m, dark, root), sc_m, loc_m))
    acc = spec.get("accessory", "none")
    ac = spec.get("accessory_color", [0.5, 0.5, 0.5])
    ht = hz + hs[2] / 2
    if acc == "hat":
        _box((hs[0] * 1.15, hs[1] * 1.15, 0.2), (0, 0, ht + 0.1), ac, root)
        _box((hs[0] * 0.7, hs[1] * 0.7, 0.35), (0, 0, ht + 0.375), ac, root)
    elif acc == "antenna":
        _box((0.06, 0.06, 0.5), (0, 0, ht + 0.25), ac, root)
        _box((0.18, 0.18, 0.18), (0, 0, ht + 0.55), ac, root)
    elif acc == "horns":
        for sx in (-1, 1):
            _box((0.15, 0.15, 0.45), (sx * 0.3, 0, ht + 0.2), ac, root, (0, sx * 0.4, 0))
    return {"root": root, "limbs": limbs, "face": {"eyes": eyes, "brows": brows, "mouth": mouth}}

FACES = {
    "neutral": dict(eye=(1, 1), mouth=(1, 1), brow=0.0, bdz=0.0),
    "happy": dict(eye=(1, 0.5), mouth=(1.8, 1.6), brow=0.0, bdz=0.03),
    "scared": dict(eye=(1.2, 1.7), mouth=(0.7, 2.6), brow=-0.7, bdz=0.1),
    "terrified": dict(eye=(1.6, 2.1), mouth=(1.3, 3.6), brow=-0.7, bdz=0.14),
    "shocked": dict(eye=(1.4, 1.9), mouth=(0.8, 3.5), brow=0.0, bdz=0.12),
    "angry": dict(eye=(1, 0.6), mouth=(1.2, 0.6), brow=0.5, bdz=-0.04),
}

def _k(o, path, f):
    o.keyframe_insert(path, frame=f)

def set_face(ch, expr, f):
    p, fc = FACES[expr], ch["face"]
    for o, bs, bl in fc["eyes"]:
        o.scale = (bs[0] * p["eye"][0], bs[1], bs[2] * p["eye"][1])
        _k(o, "scale", f)
    for o, bs, bl in fc["mouth"]:
        o.scale = (bs[0] * p["mouth"][0], bs[1], bs[2] * p["mouth"][1])
        _k(o, "scale", f)
    for i, (o, bs, bl) in enumerate(fc["brows"]):
        o.rotation_euler = (0, p["brow"] * (1 if i == 0 else -1), 0)
        o.location = (bl[0], bl[1], bl[2] + p["bdz"])
        _k(o, "rotation_euler", f)
        _k(o, "location", f)

def talk(ch, f0, f1):
    for i, f in enumerate(range(f0, f1 + 1, 3)):
        for o, bs, bl in ch["face"]["mouth"]:
            o.scale = (bs[0], bs[1], bs[2] * (1 + 2.5 * (i % 2)))
            _k(o, "scale", f)

def _limb(ch, name, rot, f):
    p = ch["limbs"][name]
    p.rotation_euler = rot
    _k(p, "rotation_euler", f)

def clip_idle(ch, f0, f1):
    r = ch["root"]
    x, y, _ = r.location
    for f in range(f0, f1 + 1, 3):
        ph = 2 * math.pi * (f - f0) / 45
        a = 0.25 * math.sin(ph)
        r.location = (x, y, 0.06 * abs(math.sin(ph)))
        _k(r, "location", f)
        for n in ch["limbs"]:
            if n.startswith("arm"):
                _limb(ch, n, (a if "L" in n else -a, 0, 0), f)
            else:
                _limb(ch, n, (0, 0, 0), f)

def clip_wave(ch, f0, f1):
    for f in range(f0, f1 + 1, 2):
        w = 0.35 * math.sin(2 * math.pi * (f - f0) / 12)
        for n in ch["limbs"]:
            if n == "armR0":
                _limb(ch, n, (0, -2.4 + w, 0), f)
            else:
                _limb(ch, n, (0, 0, 0), f)

def clip_jump(ch, f0, f1):
    r = ch["root"]
    x, y, _ = r.location
    for f in range(f0, f1 + 1, 2):
        t = (f - f0) / 30
        r.location = (x, y, 0.9 * abs(math.sin(math.pi * t)))
        _k(r, "location", f)
        a = -0.9 * abs(math.sin(math.pi * t))
        for n in ch["limbs"]:
            if n.startswith("arm"):
                _limb(ch, n, (a, 0, 0), f)

def clip_cower(ch, f0, f1):
    r = ch["root"]
    x, y, z = r.location
    for f in range(f0, f1 + 1):
        t = f - f0
        k = min(t / 8, 1.0)
        s = 1 if t % 2 == 0 else -1
        r.location = (x + 0.06 * s * k, y + 0.1 * k, z - 0.2 * k)
        r.rotation_euler = (0.5 * k, 0, 0.03 * s)
        _k(r, "location", f)
        _k(r, "rotation_euler", f)
        for n in ch["limbs"]:
            if n.startswith("arm"):
                inward = 0.55 if n.endswith("0") else 0.95
                zr = inward * k if "L" in n else -inward * k
                _limb(ch, n, (-2.3 * k + 0.1 * s, 0, zr), f)
            else:
                _limb(ch, n, (0.15 * s * k, 0, 0), f)

def clip_walk(ch, f0, f1, dx):
    r = ch["root"]
    x, y, z = r.location
    r.rotation_euler = (0, 0, math.radians(90 if dx >= 0 else -90))
    _k(r, "rotation_euler", f0)
    r.location = (x, y, z)
    _k(r, "location", f0)
    r.location = (x + dx, y, z)
    _k(r, "location", f1)
    for f in range(f0, f1 + 1, 2):
        a = 0.6 * math.sin(2 * math.pi * (f - f0) / 30)
        for n, s in (("legL", 1), ("legR", -1), ("armL0", -1), ("armR0", 1)):
            _limb(ch, n, (s * a, 0, 0), f)
