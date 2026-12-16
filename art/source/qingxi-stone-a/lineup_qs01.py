# QS01 lineup check: all 12 stones along a 12 m mock creek bank + pile 1, daylight. Water at z=.30 (the shared waterline).
#   blender -b --factory-startup -P lineup_qs01.py -- <build dir> <out dir>
import bpy, sys, os, math, glob
from mathutils import Vector
BD, OUT = sys.argv[sys.argv.index('--') + 1:][:2]
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
ORDER = ['QS01_L1', 'QS01_S2', 'QS01_M1', 'QS01_S4', 'QS01_L2', 'QS01_M3', 'QS01_S3', 'QS01_M2', 'QS01_L3', 'QS01_S5', 'QS01_M4', 'QS01_S1']
x = -6.0
for i, sid in enumerate(ORDER):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.import_scene.gltf(filepath=os.path.join(BD, sid, f'{sid}_v001.glb'))
    keep = None
    for o in list(bpy.context.selected_objects):
        if o.type != 'MESH' or not o.name.endswith('LOD0'):
            bpy.data.objects.remove(o, do_unlink=True)
        else:
            keep = o
    w = keep.dimensions.x
    keep.location = (x + w / 2, (.25 if i % 2 else -.2), 0); keep.rotation_euler.z = math.radians(i * 37 % 90 - 45)
    x += w * .8
def flat(name, col, size, z, rough=.95, trans=0):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z)); o = bpy.context.object; o.name = name
    m = bpy.data.materials.new(name); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Transmission Weight'].default_value = trans
    o.data.materials.append(m); return o
flat('Soil', (.12, .10, .07), 60, 0)
w = flat('Water', (.5, .6, .58), 60, .22, .03, 1.0); w.location.y = 31.2              # creek on +Y side, surface below the old waterline (now)
sc.world = bpy.data.worlds.new('W'); sc.world.use_nodes = True
bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.62, .74, .9, 1); bg.inputs[1].default_value = .75
s = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); s.data.energy = 5; s.data.angle = .02; s.data.color = (1, .95, .86)
s.rotation_euler = (math.radians(48), math.radians(8), math.radians(-38)); sc.collection.objects.link(s)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 96; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'CUDA'; p.get_devices()
for d in p.devices: d.use = True
sc.cycles.device = 'GPU'
cd = bpy.data.cameras.new('C'); c = bpy.data.objects.new('C', cd); sc.collection.objects.link(c); sc.camera = c
sc.render.resolution_x, sc.render.resolution_y = 2400, 1000
for nm, loc, tg, ln in (('lineup_front', (0, -13, 2.4), (0, 0, .5), 40), ('lineup_player', (-7.5, -5.5, 1.65), (-1, .5, .5), 28)):
    c.location = loc; cd.lens = ln; c.rotation_euler = (Vector(tg) - c.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, f'QS01_{nm}.png'); bpy.ops.render.render(write_still=True)
print('LINEUP DONE')
