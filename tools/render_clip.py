import bpy, sys, time, math, argparse

p = argparse.ArgumentParser()
p.add_argument("--start", type=int, required=True)
p.add_argument("--end", type=int, required=True)
p.add_argument("--samples", type=int, default=16)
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
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.45, 0.7, 1.0, 1)
sc.world = w

def mat(c):
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = c
    return m

def box(size, loc, color, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.scale = size
    o.data.materials.append(mat(color))
    if parent:
        o.parent = parent
    o.location = loc
    return o

def pivot(loc, parent):
    e = bpy.data.objects.new("pivot", None)
    sc.collection.objects.link(e)
    e.parent = parent
    e.location = loc
    return e

box((12, 12, 0.2), (0, 0, -0.1), (0.25, 0.6, 0.3, 1))

root = bpy.data.objects.new("root", None)
sc.collection.objects.link(root)
root.rotation_euler = (0, 0, math.radians(-90))

box((1, 0.5, 1.2), (0, 0, 1.6), (0.1, 0.4, 0.9, 1), root)
box((0.9, 0.9, 0.9), (0, 0, 2.65), (1.0, 0.8, 0.2, 1), root)

limbs = {}
for name, x, z, h, col in [
    ("legL", -0.25, 1.0, 1.0, (0.2, 0.7, 0.2, 1)),
    ("legR", 0.25, 1.0, 1.0, (0.2, 0.7, 0.2, 1)),
    ("armL", -0.75, 2.2, 1.2, (1.0, 0.8, 0.2, 1)),
    ("armR", 0.75, 2.2, 1.2, (1.0, 0.8, 0.2, 1)),
]:
    pv = pivot((x, 0, z), root)
    box((0.45 if "leg" in name else 0.5, 0.5, h), (0, 0, -h / 2), col, pv)
    limbs[name] = pv

for f in range(1, 91, 2):
    ang = 0.6 * math.sin(2 * math.pi * f / 30)
    for n, s in [("legL", 1), ("legR", -1), ("armL", -1), ("armR", 1)]:
        limbs[n].rotation_euler = (s * ang, 0, 0)
        limbs[n].keyframe_insert("rotation_euler", frame=f)

root.location = (-1.5, 0, 0)
root.keyframe_insert("location", frame=1)
root.location = (1.5, 0, 0)
root.keyframe_insert("location", frame=90)
for fc in root.animation_data.action.fcurves:
    for k in fc.keyframe_points:
        k.interpolation = "LINEAR"

bpy.ops.object.light_add(type="SUN", location=(4, -4, 6))
bpy.context.object.data.energy = 4
bpy.ops.object.camera_add(location=(0, -7, 2.3), rotation=(math.radians(88), 0, 0))
bpy.context.object.data.lens = 28
sc.camera = bpy.context.object

t = time.time()
bpy.ops.render.render(animation=True)
n = a.end - a.start + 1
tt = time.time() - t
print(f"CHUNK {a.start}-{a.end} frames={n} total={tt:.1f}s per_frame={tt/n:.2f}s")
