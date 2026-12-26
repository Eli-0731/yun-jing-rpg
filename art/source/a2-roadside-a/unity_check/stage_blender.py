# stage_blender.py <stage.json> <out_dir> <out_root>: A2 items on plain ground, same cameras / sun as the Unity preview
import bpy, json, math, os, sys
from mathutils import Vector, Euler
AV = sys.argv[sys.argv.index('--') + 1:]; S = json.load(open(AV[0])); OUT = AV[1]; SRC = AV[2]; ONLY = AV[3:]
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
s2l = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
for p in S['place']:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f"{SRC}/{p['pid']}/{p['pid']}_v001.glb")
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new('ROOT_' + p['pid'], None); sc.collection.objects.link(root)
    for o in new:
        if any(t in o.name for t in ('_LOD1', '_LOD2', 'Collision')): bpy.data.objects.remove(o, do_unlink=True); continue
        if o.parent is None: o.parent = root
    root.location = p['pos']; root.rotation_euler = (0, 0, math.radians(p['rotZ']))
bpy.ops.mesh.primitive_plane_add(size=600, location=(120, 0, -.002)); g = bpy.context.object
m = bpy.data.materials.new('Ground'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (*[s2l(c) for c in S['ground']], 1); b.inputs['Roughness'].default_value = .95; g.data.materials.append(m)
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']
bg.inputs[0].default_value = (*S['sky'], 1); bg.inputs[1].default_value = 1.0
sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 4.0; sun.angle = math.radians(1.5); so = bpy.data.objects.new('Sun', sun); sc.collection.objects.link(so)
so.rotation_euler = Vector((0, 0, -1)).rotation_difference(Vector(S['sunDir'])).to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
sc.render.resolution_x, sc.render.resolution_y = 1600, 900; sc.view_settings.view_transform = 'AgX'
cd = bpy.data.cameras.new('C'); cd.sensor_fit = 'VERTICAL'; co = bpy.data.objects.new('C', cd); sc.collection.objects.link(co); sc.camera = co
for c in S['cameras']:
    if ONLY and not any(c['name'].startswith(o) for o in ONLY): continue
    cd.angle_y = math.radians(c['vfov']); co.location = c['pos']
    co.rotation_euler = (Vector(c['target']) - Vector(c['pos'])).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f"{OUT}/blender_{c['name']}.png"; bpy.ops.render.render(write_still=True); print('SHOT', c['name'], flush=True)
