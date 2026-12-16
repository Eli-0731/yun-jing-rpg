# 屋頂和牆的接合處特寫（三個角度）：blender -b -P roof_check.py -- file=gen/H10.blend tag=x
import bpy, sys, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
arg = {a.split('=')[0]: a.split('=', 1)[1] for a in argv if '=' in a}
A1 = 'D:/chengtian/4-素材與快取/a1-scene/'
bpy.ops.wm.open_mainfile(filepath=A1 + arg['file'])
sc = bpy.context.scene
ms = [o for o in sc.objects if o.type == 'MESH']
mn = Vector((min((o.matrix_world @ Vector(c)).x for o in ms for c in o.bound_box), min((o.matrix_world @ Vector(c)).y for o in ms for c in o.bound_box), 0))
mx = Vector((max((o.matrix_world @ Vector(c)).x for o in ms for c in o.bound_box), max((o.matrix_world @ Vector(c)).y for o in ms for c in o.bound_box), max((o.matrix_world @ Vector(c)).z for o in ms for c in o.bound_box)))
bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 4.5; s.data.color = (1, .8, .6); s.rotation_euler = (math.radians(55), 0, math.radians(-40))
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.6, .66, .75, 1); bg.inputs['Strength'].default_value = .8
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -.01))
sc.render.engine = 'CYCLES'
try:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = True
    sc.cycles.device = 'GPU'
except Exception: pass
sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
sc.render.resolution_x, sc.render.resolution_y = 900, 700
W = mx.x - mn.x; H = mx.z
EV = float(arg.get('eave', 3.0))
shots = [('a', (mn.x + 1.5, mn.y - 2.2, EV - 1.3), (mn.x + 3.5, mn.y + 1.2, EV + .2), 24),     # 前左角往上看簷口
         ('b', (mn.x - 4.5, (mn.y + mx.y) / 2 - 1, H * .55), (mn.x, (mn.y + mx.y) / 2, H * .75), 35),   # 山牆側面
         ('c', (0, mn.y - 9, H * .9), (0, 0, H * .65), 35)]
for code, loc, tgt, lens in shots:
    bpy.ops.object.camera_add(location=loc); c = bpy.context.object; c.data.lens = lens
    c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c
    sc.render.filepath = A1 + f'roofcheck/{arg["tag"]}_{code}.png'; bpy.ops.render.render(write_still=True)
