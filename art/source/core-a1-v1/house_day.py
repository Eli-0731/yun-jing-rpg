# 白天看一棟房子：blender -b --factory-startup -P house_day.py -- <blend> <輸出前綴> [side=front|back|left|right] [close]
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; path, out = a[:2]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene
with bpy.data.libraries.load(path, link=False) as (s, d):
    d.objects = [n for n in s.objects if not n.startswith(('Plane', 'Cube', 'Camera', 'Light', 'Sun', 'Point', 'Ground', 'Floor'))]
for o in d.objects:
    if o and o.type in ('MESH', 'CURVE', 'EMPTY'): sc.collection.objects.link(o)
import os
for im in bpy.data.images:
    if im.filepath and not os.path.exists(bpy.path.abspath(im.filepath)):
        q = 'D:/chengtian/4-素材與快取/polyhaven-village/' + os.path.basename(im.filepath.replace(chr(92), '/'))
        if os.path.exists(q): im.filepath = q; im.reload()
bpy.context.view_layer.update()
import json
_pj = path[:-6] + '_props.json'; _C = {}
if os.path.exists(_pj):
    from mathutils import Matrix
    for rel, loc, rz, sc_, tilt in json.load(open(_pj)):
        if rel not in _C:
            b4 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath='D:/chengtian/4-素材與快取/a1-scene/team-assets/' + rel); bpy.context.view_layer.update(); _C[rel] = []
            for o in [o for o in bpy.data.objects if o not in b4]:
                if o.type == 'MESH' and not any(k in o.name for k in ('LOD1', 'LOD2', 'UCX', 'Collision')): _C[rel].append((o.data, o.matrix_world.copy()))
                bpy.data.objects.remove(o)
        M = Matrix.Translation(loc) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(tilt, 4, 'X') @ Matrix.Scale(sc_, 4)
        for me, mw in _C[rel]:
            o = bpy.data.objects.new('prop', me); sc.collection.objects.link(o); o.matrix_world = M @ mw
if 'roof' in a:      # 12/05 新屋頂試看
    exec(open('D:/chengtian/4-素材與快取/a1-scene/house_roof.py', encoding='utf-8').read())
    from mathutils import Matrix
    reroof([o for o in d.objects if o and o.type == 'MESH'], Matrix(), int(os.path.basename(path)[1:3])); bpy.context.view_layer.update()
if 'plinth' in a:      # 12/06 石牆腳試看
    exec(open('D:/chengtian/4-素材與快取/a1-scene/house_plinth.py', encoding='utf-8').read())
    from mathutils import Matrix
    plinth([o for o in d.objects if o and o.type == 'MESH'], Matrix(), int(os.path.basename(path)[1:3])); bpy.context.view_layer.update()
ws = [o for o in d.objects if o and o.type == 'MESH' and o.name[4:] in ('Front', 'Back', 'L', 'R', 'GableL', 'GableR')] or [o for o in d.objects if o and o.type == 'MESH']
pts = [o.matrix_world @ Vector(c) for o in ws for c in o.bound_box]
mn = [min(p[i] for p in pts) for i in range(3)]; mx = [max(p[i] for p in pts) for i in range(3)]
W, D, H = mx[0] - mn[0], mx[1] - mn[1], mx[2]
bpy.ops.mesh.primitive_plane_add(size=80); g = bpy.data.materials.new('g'); g.use_nodes = True
next(n for n in g.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.20, .17, .12, 1); bpy.context.object.data.materials.append(g)
sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.62, .76, .95, 1); bg.inputs[1].default_value = 1.0
bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object; sun.data.energy = 4.5; sun.data.color = (1, .95, .86); sun.data.angle = .012
sc.render.engine = 'CYCLES'; sc.cycles.samples = 72; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
try:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for x in p.devices: x.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print(e)
bpy.ops.object.camera_add(); c = bpy.context.object; sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = 1400, 950
ang = {'front': 0, 'right': 90, 'back': 180, 'left': 270}
for sd in next((x[5:] for x in a if x.startswith('side=')), 'front,back').split(','):
    r = math.radians(ang[sd]); R = lambda x, y: (x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r))
    w, dp = (W, D) if sd in ('front', 'back') else (D, W)
    sun.rotation_euler = (math.radians(47), 0, math.radians(-34) + r)
    dist = max(w * 1.0, H * 1.15) + dp / 2 + 3
    x, y = R(-w * .42, -dist); c.location = (x, y, 2.2); c.data.lens = 30; tx, ty = R(0, -dp / 4); c.rotation_euler = (Vector((tx, ty, H * .42)) - c.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{out}_{sd}.png'; bpy.ops.render.render(write_still=True)
    if 'rf' in a:
        x, y = R(-w * .62, -dp / 2 - 3.2); c.location = (x, y, H * .62); c.data.lens = 34; tx, ty = R(w * .05, 0); c.rotation_euler = (Vector((tx, ty, H * .62)) - c.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f'{out}_{sd}_rf.png'; bpy.ops.render.render(write_still=True)
    if 'close' in a:
        x, y = R(w * .05, -dp / 2 - 3.4); c.location = (x, y, 1.75); c.data.lens = 28; tx, ty = R(w * .12, -dp / 2); c.rotation_euler = (Vector((tx, ty, 1.75)) - c.location).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f'{out}_{sd}_close.png'; bpy.ops.render.render(write_still=True)
print('DAY DONE')
