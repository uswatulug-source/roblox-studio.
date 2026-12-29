import bpy, sys, time, math

engine = sys.argv[-1] if sys.argv[-1] in ("CYCLES", "BLENDER_EEVEE_NEXT") else "CYCLES"
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = engine
scene.render.resolution_x = 540
scene.render.resolution_y = 960
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = f"out_{engine}.png"
if engine == "CYCLES":
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = False

def box(name, size, loc, color):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = size
    m = bpy.data.materials.new(name)
    m.diffuse_color = color
    o.data.materials.append(m)
    return o

box("floor", (10, 10, 0.2), (0, 0, -0.1), (0.2, 0.6, 0.3, 1))
box("torso", (1, 0.5, 1.2), (0, 0, 1.6), (0.1, 0.4, 0.9, 1))
box("head", (0.9, 0.9, 0.9), (0, 0, 2.65), (1.0, 0.8, 0.2, 1))
box("legL", (0.45, 0.5, 1.0), (-0.25, 0, 0.5), (0.2, 0.7, 0.2, 1))
box("legR", (0.45, 0.5, 1.0), (0.25, 0, 0.5), (0.2, 0.7, 0.2, 1))

bpy.ops.object.light_add(type="SUN", location=(4, -4, 6))
bpy.context.object.data.energy = 4
bpy.ops.object.camera_add(location=(0, -7, 2.3), rotation=(math.radians(88), 0, 0))
scene.camera = bpy.context.object

t = time.time()
bpy.ops.render.render(write_still=True)
print(f"ENGINE={engine} RENDER_SECONDS={time.time()-t:.1f}")
