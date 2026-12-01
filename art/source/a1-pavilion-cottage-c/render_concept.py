"""Render a finished piece (its saved .blend, LOD0 only) at the camera angle of an A1 concept image, in a warm low morning sun like the
concept art, for the side-by-side comparison the 11/28 standard asks for (section 7, 對圖).

  blender -b <art/source/a1-pavilion-cottage-c/blend/ID_v001.blend> -P render_concept.py -- --out <png> --dir x,y,z [--lens 50]
      [--sun az,el] [--res 900x900] [--samples 96] [--frame 1.15] [--target z]

--dir: from the model towards the camera (Blender axes, -Y is the front). The model is framed whole; a warm ground and a sky-blue
world stand in for the scene. No extra objects are added to the model.
"""
import bpy, sys, math
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
def opt(k, d=None): return a[a.index(k) + 1] if k in a else d
out = opt('--out'); d = Vector([float(x) for x in opt('--dir').split(',')]).normalized()
lens = float(opt('--lens', 50)); az, el = [math.radians(float(x)) for x in opt('--sun', '-130,24').split(',')]
rx, ry = [int(x) for x in opt('--res', '900x900').split('x')]; samples = int(opt('--samples', 96)); pad = float(opt('--frame', 1.15))

sc = bpy.context.scene
keep = [o for o in sc.objects if o.type == 'MESH' and (o.name.endswith('_LOD0')) and 'Collision' not in o.name]
if '--parts' in a:   # a --preview .blend (parts not merged into LODs yet): every visible mesh
    keep = [o for o in sc.objects if o.type == 'MESH' and not o.hide_render and 'Collision' not in o.name and 'LOD1' not in o.name and 'LOD2' not in o.name]
for o in sc.objects:
    o.hide_render = o not in keep
pts = [o.matrix_world @ Vector(c) for o in keep for c in o.bound_box]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
c = (lo + hi) / 2
if opt('--target'): c.z = float(opt('--target'))
r = (hi - lo).length / 2 * pad

bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -.002)); g = bpy.context.object
gm = bpy.data.materials.new('Ground'); gm.use_nodes = True; bs = next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
bs.inputs['Base Color'].default_value = (.23, .17, .1, 1); bs.inputs['Roughness'].default_value = .95; g.data.materials.append(gm)

w = sc.world or bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.42, .55, .72, 1); bg.inputs['Strength'].default_value = .9
sun_d = bpy.data.lights.new('Sun', 'SUN'); sun_d.energy = float(opt('--energy', 6.5)); sun_d.color = (1., .82, .6); sun_d.angle = math.radians(3)
sun = bpy.data.objects.new('Sun', sun_d); sc.collection.objects.link(sun)
sdir = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
sun.rotation_euler = (-sdir).to_track_quat('-Z', 'Y').to_euler()

cd = bpy.data.cameras.new('Cam'); cd.lens = lens; cam = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(cam); sc.camera = cam
fov = 2 * math.atan(18 / lens) if rx >= ry else 2 * math.atan(18 / lens * rx / ry)
dist = r / math.sin(fov / 2)
cam.location = c + d * dist; cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
cd.clip_start = .05; cd.clip_end = dist * 4

sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
try:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for dv in p.devices: dv.use = True
    sc.cycles.device = 'GPU'
except Exception:
    pass
sc.render.resolution_x, sc.render.resolution_y = rx, ry; sc.render.film_transparent = False
sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = float(opt('--exposure', .8))
sc.render.filepath = out; bpy.ops.render.render(write_still=True)
print('CONCEPT_RENDER', out)
