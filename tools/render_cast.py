import bpy, sys, os, json, math, time, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import character as C

p = argparse.ArgumentParser()
p.add_argument("--start", type=int, required=True)
p.add_argument("--end", type=int, required=True)
p.add_argument("--samples", type=int, default=16)
p.add_argument("--cast", nargs="+", required=True)
a = p.parse_args(sys.argv[1:])

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = a.samples
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 540, 960
sc.render.fps = 30
sc.render.image_settings.file_format = "PNG"
sc.frame_start, sc.frame_end = a.start, a.end
sc.render.filepath = "frames/f_"

w = bpy.data.worlds.new("w")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.12, 0.16, 0.32, 1)
sc.world = w

bpy.ops.mesh.primitive_cube_add(size=1)
fl = bpy.context.object
fl.scale = (30, 30, 0.2)
fl.location = (0, 0, -0.1)
m = bpy.data.materials.new("fl")
m.use_nodes = True
m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.3, 0.3, 0.38, 1)
fl.data.materials.append(m)

xs = [-2.6, 0, 2.3]
chars = []
for path, x in zip(a.cast, xs):
    spec = json.load(open(path))
    chars.append(C.build(sc, spec, (x, 0, 0)))

g, r, mo = chars
C.clip_wave(g, 1, 90)
C.set_face(g, "happy", 1)
C.set_face(g, "happy", 45)
C.talk(g, 46, 90)
C.clip_cower(r, 1, 90)
C.set_face(r, "shocked", 1)
C.set_face(r, "terrified", 25)
C.clip_idle(mo, 1, 90)
C.set_face(mo, "angry", 1)
C.set_face(mo, "angry", 45)
C.talk(mo, 46, 90)

bpy.ops.object.light_add(type="SUN", location=(4, -6, 8))
bpy.context.object.data.energy = 4

bpy.ops.object.camera_add(location=(0, -14, 2.5), rotation=(math.radians(88), 0, 0))
cam = bpy.context.object
cam.data.lens = 28
sc.camera = cam
cam.location = (0, -14, 2.5)
cam.keyframe_insert("location", frame=1)
cam.location = (0, -12.5, 2.4)
cam.keyframe_insert("location", frame=90)

t = time.time()
bpy.ops.render.render(animation=True)
n = a.end - a.start + 1
tt = time.time() - t
print(f"CHUNK {a.start}-{a.end} frames={n} total={tt:.1f}s per_frame={tt/n:.2f}s")
