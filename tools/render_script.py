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
sc.render.resolution_x, sc.render.resolution_y = 540, 960
sc.render.fps = fps
sc.render.image_settings.file_format = "PNG"
sc.frame_start, sc.frame_end = a.start, end
sc.render.filepath = "frames/f_"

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

box((0, 0, -0.1), (60, 60, 0.2), S.get("floor", [0.3, 0.3, 0.38]))
ck = S.get("checker")
if ck:
    n_ = ck.get("n", 6)
    sz = ck.get("size", 2)
    for ix in range(-n_, n_ + 1):
        for iy in range(-n_, n_ + 1):
            col = ck["a"] if (ix + iy) % 2 == 0 else ck["b"]
            box((ix * sz, iy * sz, 0.025), (sz, sz, 0.05), col)
for pr in S.get("props", []):
    box(pr["pos"], pr["size"], pr["color"])

chars = {}
for c in S["characters"]:
    pos = c.get("pos", [0, 0])
    chars[c["name"]] = C.build(sc, c, (pos[0], pos[1], 0))
    h = c.get("holds")
    if h:
        arm = chars[c["name"]]["limbs"]["armR0"]
        alen = c.get("torso_size", [1, 0.5, 1.2])[2]
        o = box((0, 0, 0), h["size"], h["color"])
        o.parent = arm
        o.location = (0, -0.35, -alen * 0.95)
last_face = {n: "neutral" for n in chars}

bpy.ops.object.light_add(type="SUN", location=(4, -6, 8))
bpy.context.object.data.energy = S.get("sun", 4)
for L in S.get("lights", []):
    bpy.ops.object.light_add(type=L.get("type", "POINT"), location=L["pos"])
    lo = bpy.context.object
    lo.data.energy = L.get("energy", 1000)
    lo.data.color = L.get("color", [1, 1, 1])

bpy.ops.object.camera_add(location=(0, -10, 2.5), rotation=(math.radians(88), 0, 0))
cam = bpy.context.object
cam.data.lens = 28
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
        ph = 2 * math.pi * (f - f0) / 14
        r.location = (x + dx * t, y, 0.18 * abs(math.sin(ph)))
        r.rotation_euler = (0.25, 0, math.radians(90 * sgn))
        C._k(r, "location", f)
        C._k(r, "rotation_euler", f)
        sw = math.sin(ph)
        for nm, s in (("legL", 1), ("legR", -1), ("armL0", -1), ("armR0", 1)):
            C._limb(ch, nm, (s * sw, 0, 0), f)

def ts(s):
    ms = int(round(s * 1000))
    return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)

subs = []
f = 1
for sh in S["shots"]:
    n = int(round(sh["duration"] * fps))
    f0, f1 = f, f + n - 1
    acts = {x["who"]: x for x in sh.get("actions", [])}
    line = sh.get("line")
    for name, ch in chars.items():
        act = acts.get(name, {"do": "idle"})
        d = act.get("do", "idle")
        r = ch["root"]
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
        subs.append((f0 / fps, (f1 + 1) / fps, line["text"]))
    cs = sh.get("camera", {})
    c0 = cs.get("from", [0, -10, 2.5])
    c1 = cs.get("to", c0)
    shake = cs.get("shake", 0)
    tilt = math.radians(cs.get("tilt", 88))
    yaw = math.radians(cs.get("yaw", 0))
    for i, fr in enumerate(range(f0, f1 + 1)):
        t = i / max(1, n - 1)
        loc = [c0[k] + (c1[k] - c0[k]) * t for k in range(3)]
        if shake:
            loc = [loc[k] + random.uniform(-shake, shake) for k in range(3)]
        cam.location = loc
        cam.keyframe_insert("location", frame=fr)
    cam.rotation_euler = (tilt, 0, yaw)
    cam.keyframe_insert("rotation_euler", frame=f0)
    cam.keyframe_insert("rotation_euler", frame=f1)
    f += n

if a.start == 1:
    os.makedirs("frames", exist_ok=True)
    out = []
    for i, (t0, t1, tx) in enumerate(subs, 1):
        out.append(str(i))
        out.append(ts(t0) + " --> " + ts(t1))
        out.append(tx)
        out.append("")
    with open("frames/subs.srt", "w") as fh:
        fh.write(NL.join(out) + NL)

t = time.time()
bpy.ops.render.render(animation=True)
nf = end - a.start + 1
tt = time.time() - t
print("CHUNK %d-%d frames=%d total=%.1fs per_frame=%.2fs" % (a.start, end, nf, tt, tt / nf))
