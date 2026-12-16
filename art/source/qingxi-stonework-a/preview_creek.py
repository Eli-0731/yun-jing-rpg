# Creek preview for QW crossings / washing steps: two banks (top z = 0) with a creek bed (z = -0.7) between them, running along Y,
# and a translucent water sheet at z = -0.4. Player-height views. Same light as preview_channel.py.
#   blender -b --factory-startup -P preview_creek.py -- <out dir> <tag> <glb> <creek x0> <creek x1> [bank side: both|minusY]
import bpy, sys, os, math
from mathutils import Vector
AV = sys.argv[sys.argv.index('--') + 1:]
OUT, TAG, GLB, X0, X1 = AV[0], AV[1], AV[2], float(AV[3]), float(AV[4]); MODE = AV[5] if len(AV) > 5 else 'both'
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=GLB)
for o in bpy.data.objects:
    if o.type == 'MESH' and ('LOD1' in o.name or 'LOD2' in o.name or 'Collision' in o.name): o.hide_render = True
BED, WATER = -.7, -.4
gm = bpy.data.materials.new('soil'); gm.use_nodes = True
B = next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); B.inputs['Base Color'].default_value = (.16, .13, .09, 1); B.inputs['Roughness'].default_value = .95
bm_ = bpy.data.materials.new('bed'); bm_.use_nodes = True
B = next(n for n in bm_.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); B.inputs['Base Color'].default_value = (.08, .075, .06, 1); B.inputs['Roughness'].default_value = .6
wm = bpy.data.materials.new('water'); wm.use_nodes = True
B = next(n for n in wm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); B.inputs['Base Color'].default_value = (.05, .09, .08, 1); B.inputs['Roughness'].default_value = .05
B.inputs['Transmission Weight'].default_value = .85; B.inputs['IOR'].default_value = 1.33


def box(x0, x1, y0, y1, z0, z1, m):
    bpy.ops.mesh.primitive_cube_add(size=1); b = bpy.context.object
    b.scale = (x1 - x0, y1 - y0, z1 - z0); b.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2); b.data.materials.append(m)


if MODE == 'both':                       # creek along Y between x0..x1
    box(-12, X0, -8, 8, BED - .3, 0, gm); box(X1, 12, -8, 8, BED - .3, 0, gm)
    box(X0, X1, -8, 8, BED - .4, BED, bm_); box(X0, X1, -8, 8, BED, WATER, wm)
else:                                    # bank on +Y side of y = X0 (X1 unused), creek on -Y
    box(-8, 8, X0, 8, BED - .3, 0, gm); box(-8, 8, -8, X0, BED - .4, BED, bm_); box(-8, 8, -8, X0, BED, WATER, wm)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 96; sc.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'CUDA'; pr.get_devices()
    for d in pr.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print('CPU', e)
sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.62, .74, .9, 1); bg.inputs[1].default_value = .75
s = bpy.data.lights.new('Sun', 'SUN'); s.energy = 5; s.angle = .02; s.color = (1, .95, .86)
so = bpy.data.objects.new('Sun', s); so.rotation_euler = (math.radians(48), math.radians(8), math.radians(-38)); sc.collection.objects.link(so)
cd = bpy.data.cameras.new('C'); co = bpy.data.objects.new('C', cd); sc.collection.objects.link(co); sc.camera = co
sc.render.resolution_x, sc.render.resolution_y = 1536, 1024
if MODE == 'both':
    views = {'player': ((-4.0, -3.2, 1.6), (0, 0, -.2), 35), 'creek': ((0, -5.5, .9), (0, 0, -.3), 35),
             'deck': ((-3.2, .4, 1.6), (1.5, 0, 0), 40), 'close': ((-1.0, -1.6, .2), (0, 0, -.2), 40)}
else:
    views = {'player': ((-3.2, X0 + 3.2, 1.6), (0, X0 - .5, -.4), 35), 'creek': ((.3, X0 - 4.5, .5), (0, X0 - .4, -.3), 35),
             'top': ((2.6, X0 + 2.0, 2.4), (0, X0 - .6, -.4), 40), 'close': ((1.6, X0 - 1.8, .1), (.5, X0 - .7, -.35), 40)}
for k, (p, t, lens) in views.items():
    co.location = p; cd.lens = lens
    co.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, f'{TAG}_{k}.png'); bpy.ops.render.render(write_still=True)
print('PREVIEW DONE')
