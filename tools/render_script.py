import bpy, sys, os, json, math, time, random, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import character as C

NL = chr(10)
C.FACES["blink"] = dict(eye=(1.2, 0.08), mouth=(1, 1), brow=0.0, bdz=0.0)

p = argparse.ArgumentParser()
p.add_argument("--script", required=True)
p.add_argument("--start", type=int, required=True)
p.add_argument("--end", type=int, default=0)
p.add_argument("--samples", type=int, default=16)
a = p.parse_args(sys.argv[1:])

S = json.load(open(a.script))
fps = S.get("fps", 30)
total = int(round(sum(sh["duration"] for sh in S["shots"]) * fps))
end = min(a.end if a.end > 0 else total, total)
if a.start > total:
    print("Nothing to render for this chunk")
    sys.exit(0)
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = a.samples
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 3
sc.cycles.diffuse_bounces = 2
sc.cycles.glossy_bounces = 1
sc.cycles.transmission_bounces = 0
sc.cycles.volume_bounces = 0
sc.cycles.transparent_max_bounces = 0
sc.render.resolution_x, sc.render.resolution_y = 540, 960
sc.render.fps = fps
sc.render.image_settings.file_format = "PNG"
sc.frame_start, sc.frame_end = a.start, end
sc.render.filepath = "frames/f_"
if S.get("motion_blur", False):
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
    try:
        sc.cycles.motion_blur_position = "START"
    except Exception:
        pass

try:
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass

sky = S.get("sky", [0.12, 0.16, 0.32])
w = bpy.data.worlds.new("w")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (sky[0], sky[1], sky[2], 1)
sc.world = w

_mc = {}
def mat(c):
    k = (round(c[0], 4), round(c[1], 4), round(c[2], 4))
    if k not in _mc:
        m = bpy.data.materials.new("m")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (c[0], c[1], c[2], 1)
        _mc[k] = m
    return _mc[k]

def box(pos, size, color):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.scale = size
    o.location = pos
    o.data.materials.append(mat(color))
    return o

box((0, 0, -0.1), (80, 80, 0.2), S.get("floor", [0.3, 0.3, 0.38]))

ck = S.get("checker")
if ck:
    n_ = ck.get("n", 6)
    sz = ck.get("size", 2)
    for ix in range(-n_, n_ + 1):
        for iy in range(-n_, n_ + 1):
            col = ck["a"] if (ix + iy) % 2 == 0 else ck["b"]
            box((ix * sz, iy * sz, 0.025), (sz, sz, 0.05), col)

cp = S.get("carpet")
if cp:
    x = cp["x0"]
    i = 0
    while x < cp["x1"]:
        col = cp["a"] if i % 2 == 0 else cp["b"]
        box((x + cp["seg"] / 2, 0, 0.06), (cp["seg"], cp["w"], 0.02), col)
        x += cp["seg"]
        i += 1

cl = S.get("ceiling")
if cl:
    o = box((0, -3.5, cl["z"] + 0.15), (25, 17.5, 0.3), cl["color"])
    try:
        o.visible_shadow = False
    except Exception:
        pass

for px in S.get("pillar_xs", []):
    box((px, 4.3, 4), (0.9, 0.9, 8), S.get("pillar_color", [0.78, 0.78, 0.8]))

g = S.get("gallery")
if g:
    for i, gx in enumerate(g["xs"]):
        box((gx, 4.7, 3.4), (2, 0.12, 2.6), [0.8, 0.65, 0.2])
        box((gx, 4.62, 3.4), (1.6, 0.14, 2.2), g["colors"][i % len(g["colors"])])
        box((gx - 0.3, 4.52, 3.9), (0.5, 0.12, 0.5), [0.95, 0.85, 0.3])
        box((gx + 0.2, 4.52, 3.0), (0.8, 0.12, 0.3), [0.12, 0.12, 0.18])

for pr in S.get("props", []):
    box(pr["pos"], pr["size"], pr["color"])

for tx in S.get("texts", []):
    bpy.ops.object.text_add(location=tx["pos"], rotation=(math.radians(90), 0, 0))
    o = bpy.context.object
    o.data.body = tx["body"]
    o.data.size = tx.get("size", 1)
    o.data.extrude = tx.get("extrude", 0.1)
    o.data.align_x = "CENTER"
    o.data.materials.append(mat(tx["color"]))

chars = {}
holds_obj = {}
for c in S["characters"]:
    pos = c.get("pos", [0, 0])
    nm = c["name"]
    chars[nm] = C.build(sc, c, (pos[0], pos[1], 0))
    k = c.get("eye_scale", 1.0)
    if k != 1.0:
        fc = chars[nm]["face"]
        ne = []
        for o, bs, bl in fc["eyes"]:
            nb = (bs[0] * k, bs[1], bs[2] * k)
            o.scale = nb
            ne.append((o, nb, bl))
        fc["eyes"] = ne
        nbw = []
        for o, bs, bl in fc["brows"]:
            nb = (bs[0] * k, bs[1], bs[2])
            o.scale = nb
            nbw.append((o, nb, bl))
        fc["brows"] = nbw
    h = c.get("holds")
    if h:
        arm = chars[nm]["limbs"]["armR0"]
        alen = c.get("torso_size", [1, 0.5, 1.2])[2]
        parts = []
        for pt in h["parts"]:
            o = box((0, 0, 0), pt["size"], pt["color"])
            o.parent = arm
            o.location = (pt["pos"][0], -0.35 + pt["pos"][1], -alen * 0.95 + pt["pos"][2])
            parts.append(o)
        holds_obj[nm] = parts
last_face = {n: "neutral" for n in chars}

bpy.ops.object.light_add(type="SUN", location=(4, -6, 8))
bpy.context.object.data.energy = S.get("sun", 4)
for L in S.get("lights", []):
    bpy.ops.object.light_add(type=L.get("type", "POINT"), location=L["pos"])
    lo = bpy.context.object
    lo.data.energy = L.get("energy", 1000)
    lo.data.color = L.get("color", [1, 1, 1])
    if L.get("type") == "SPOT":
        lo.data.spot_size = L.get("spot", 0.9)

bpy.ops.object.camera_add(location=(0, -10, 2.5), rotation=(math.radians(88), 0, 0))
cam = bpy.context.object
cam.data.lens = 28
cam.data.clip_start = 0.01
sc.camera = cam

def clip_run(ch, f0, f1, dx):
    r = ch["root"]
    x, y, z = r.location
    sgn = 1 if dx >= 0 else -1
    frames = list(range(f0, f1 + 1, 2))
    if frames[-1] != f1:
        frames.append(f1)
    for f in frames:
        t = (f - f0) / max(1, f1 - f0)
        ph = 2 * math.pi * (f - f0) / 12
        r.location = (x + dx * t, y, 0.3 * abs(math.sin(ph)))
        r.rotation_euler = (0.45, 0, math.radians(90 * sgn))
        C._k(r, "location", f)
        C._k(r, "rotation_euler", f)
        sw = 1.3 * math.sin(ph)
        for nm, s in (("legL", 1), ("legR", -1), ("armL0", -1), ("armR0", 1)):
            C._limb(ch, nm, (s * sw, 0, 0), f)

def ts(s):
    ms = int(round(s * 1000))
    return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)

def ats(s):
    cs = int(round(s * 100))
    return "%d:%02d:%02d.%02d" % (cs // 360000, cs // 6000 % 60, cs // 100 % 60, cs % 100)

subs = []
cuts = set()
f = 1
for sh in S["shots"]:
    n = int(round(sh["duration"] * fps))
    f0, f1 = f, f + n - 1
    cuts.add(f1)
    acts = {x["who"]: x for x in sh.get("actions", [])}
    line = sh.get("line")
    for name, ch in chars.items():
        act = acts.get(name, {"do": "idle"})
        d = act.get("do", "idle")
        r = ch["root"]
        if f0 > 1:
            r.keyframe_insert("location", frame=f0 - 1)
            r.keyframe_insert("rotation_euler", frame=f0 - 1)
            C.set_face(ch, last_face[name], f0 - 1)
        if "start" in act:
            r.location = (act["start"][0], act["start"][1], 0)
        else:
            r.location = (r.location.x, r.location.y, 0)
        if d not in ("walk", "run", "cower"):
            r.rotation_euler = (0, 0, 0)
            C._k(r, "rotation_euler", f0)
        face = act.get("face", last_face[name])
        C.set_face(ch, face, f0)
        prev = face
        for fc in act.get("face_changes", []):
            fr = f0 + int(round(fc["at"] * fps))
            if fr > f0:
                C.set_face(ch, prev, fr - 1)
            C.set_face(ch, fc["face"], fr)
            prev = fc["face"]
        last_face[name] = prev
        if name in holds_obj:
            for ho in holds_obj[name]:
                ho.hide_render = not act.get("holding", False)
                ho.keyframe_insert("hide_render", frame=f0)
        if d == "walk":
            C.clip_walk(ch, f0, f1, act.get("dx", 2))
        elif d == "run":
            clip_run(ch, f0, f1, act.get("dx", 3))
        elif d == "wave":
            C._k(r, "location", f0)
            C.clip_wave(ch, f0, f1)
        elif d == "jump":
            C.clip_jump(ch, f0, f1)
        elif d == "cower":
            C.clip_cower(ch, f0, f1)
        else:
            C.clip_idle(ch, f0, f1)
        if line and line["who"] == name:
            C.talk(ch, f0 + 1, f1)
    if line:
        subs.append((f0 / fps, (f1 + 1) / fps - 0.03, line["text"], line.get("style", "Default")))
    cs = sh.get("camera", {})
    c0 = cs.get("from", [0, -10, 2.5])
    c1 = cs.get("to", c0)
    shake = cs.get("shake", 0)
    sr = cs.get("shake_rot", 0)
    tilt = math.radians(cs.get("tilt", 88))
    roll = math.radians(cs.get("roll", 0))
    yaw = math.radians(cs.get("yaw", 0))
    lens = cs.get("lens", 28)
    lens_to = cs.get("lens_to", lens)
    for i, fr in enumerate(range(f0, f1 + 1)):
        t = i / max(1, n - 1)
        loc = [c0[k] + (c1[k] - c0[k]) * t for k in range(3)]
        if shake:
            loc = [loc[k] + random.uniform(-shake, shake) for k in range(3)]
        cam.location = loc
        cam.keyframe_insert("location", frame=fr)
        jx = math.radians(random.uniform(-sr, sr)) if sr else 0
        jy = math.radians(random.uniform(-sr, sr)) * 0.6 if sr else 0
        jz = math.radians(random.uniform(-sr, sr)) if sr else 0
        cam.rotation_euler = (tilt + jx, roll + jy, yaw + jz)
        cam.keyframe_insert("rotation_euler", frame=fr)
    cam.data.lens = lens
    cam.data.keyframe_insert("lens", frame=f0)
    cam.data.lens = lens_to
    cam.data.keyframe_insert("lens", frame=f1)
    f += n

def hold_cuts(obj):
    ad = obj.animation_data
    if not ad or not ad.action:
        return
    try:
        fcs = ad.action.fcurves
    except Exception:
        return
    for fc in fcs:
        for kp in fc.keyframe_points:
            if int(round(kp.co[0])) in cuts:
                kp.interpolation = "CONSTANT"

try:
    hold_cuts(cam)
    hold_cuts(cam.data)
    for ch in chars.values():
        hold_cuts(ch["root"])
except Exception as e:
    print("hold_cuts skipped", e)

for fr in (198, 230, 260):
    if a.start <= fr <= end:
        sc.frame_set(fr)
        bpy.context.view_layer.update()
        gx = chars["guard"]["root"].matrix_world.translation
        mx = chars["monster"]["root"].matrix_world.translation
        print("DBG", fr, "guard", [round(v, 2) for v in gx], "monster", [round(v, 2) for v in mx],
              "cam", [round(v, 2) for v in cam.location], round(cam.data.lens, 1))

if a.start == 1:
    os.makedirs("frames", exist_ok=True)
    out = []
    for i, (t0, t1, tx, st) in enumerate(subs, 1):
        out.append(str(i))
        out.append(ts(t0) + " --> " + ts(t1))
        out.append(tx)
        out.append("")
    with open("frames/subs.srt", "w") as fh:
        fh.write(NL.join(out) + NL)
    fmt = "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding"
    ass = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 540",
        "PlayResY: 960",
        "WrapStyle: 0",
        "",
        "[V4+ Styles]",
        fmt,
        "Style: Default,DejaVu Sans,42,&H00FFFFFF,&H000000FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,4,1,2,40,40,240,1",
        "Style: Low,DejaVu Sans,42,&H00FFFFFF,&H000000FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,4,1,2,40,40,130,1",
        "Style: Big,DejaVu Sans,100,&H0000FFFF,&H000000FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,6,1,2,40,40,220,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for t0, t1, tx, st in subs:
        ass.append("Dialogue: 0," + ats(t0) + "," + ats(t1) + "," + st + ",,0,0,0,," + tx)
    with open("frames/subs.ass", "w") as fh:
        fh.write(NL.join(ass) + NL)

t = time.time()
bpy.ops.render.render(animation=True)
nf = end - a.start + 1
tt = time.time() - t
print("CHUNK %d-%d frames=%d total=%.1fs per_frame=%.2fs" % (a.start, end, nf, tt, tt / nf))
