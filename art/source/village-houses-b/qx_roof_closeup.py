"""Roof close-up of an exported house (glb, LOD0, baked textures; or a preview / source .blend): the reviewer's first check is the tile material at arm's length.

blender -b -P qx_roof_closeup.py -- file=<house.glb> out=<png> [az=-30] [el=28] [dist=5.5] [aim=.82] [lens=50] [samples=96]
az: camera bearing in degrees round from the house front (-Y); el: camera height angle; aim: aim point height as a fraction of the house top.
"""
import sys, math
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
A = {a.split('=')[0]: a.split('=', 1)[1] for a in argv if '=' in a}
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
if A['file'].lower().endswith('.blend'):
    with bpy.data.libraries.load(A['file'], link=False) as (s_, d_): d_.objects = [n for n in s_.objects]
    for o in d_.objects:
        if o is not None and o.type == 'MESH' and not o.hide_render: sc.collection.objects.link(o)
else: bpy.ops.import_scene.gltf(filepath=A['file'])
for o in list(bpy.data.objects):
    if any(k in o.name for k in ('LOD1', 'LOD2', 'UCX', 'Collision')): bpy.data.objects.remove(o, do_unlink=True)
pts = [o.matrix_world @ Vector(c) for o in bpy.data.objects if o.type == 'MESH' for c in o.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
aim = Vector(((lo.x + hi.x) / 2 + float(A.get('ax', 0)), (lo.y + hi.y) / 2, hi.z * float(A.get('aim', .82))))
az, el, d = math.radians(float(A.get('az', -30))), math.radians(float(A.get('el', 28))), float(A.get('dist', 5.5))
loc = aim + Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * d
bpy.ops.object.camera_add(location=loc); c = bpy.context.object; c.data.lens = float(A.get('lens', 50))
c.rotation_euler = (aim - loc).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c
bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, -.01))
g = bpy.context.object; gm = bpy.data.materials.new('Ground'); gm.use_nodes = True
next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.2, .14, .09, 1); g.data.materials.append(gm)
bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 4.5; s.data.color = (1, .78, .55)
sa = az + math.radians(55); se = math.radians(32)
s.rotation_euler = Vector((math.sin(sa) * math.cos(se), -math.cos(sa) * math.cos(se), math.sin(se))).to_track_quat('Z', 'Y').to_euler()
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.55, .62, .72, 1); bg.inputs['Strength'].default_value = .9
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(A.get('samples', 96)); sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
sc.render.filepath = A['out']
bpy.ops.render.render(write_still=True)
print('CLOSEUP', A['out'])
