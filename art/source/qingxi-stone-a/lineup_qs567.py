# QS05-07 lineup: bridge-head posts + rail, a run of low rubble walls along a road, a flower bed. Same light as the other checks.
#   blender -b --factory-startup -P lineup_qs567.py -- <build dir> <out dir>
import bpy, sys, os, math
from mathutils import Vector
BD, OUT = sys.argv[sys.argv.index('--') + 1:][:2]
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene


def put(sid, loc, rz=0):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.import_scene.gltf(filepath=os.path.join(BD, sid, f'{sid}_v001.glb'))
    for o in list(bpy.context.selected_objects):
        if o.type == 'MESH' and (o.name.endswith('LOD0') or 'Detail' in o.name):
            o.parent = None; o.location = loc; o.rotation_euler = (0, 0, rz)
        elif o.type != 'MESH' or 'LOD' in o.name or 'Collision' in o.name:
            bpy.data.objects.remove(o, do_unlink=True)


# bridge head: posts 1.95 m apart (rail 1.5 between 0.45 posts), rail between, second post pair + short post
put('QS05_Post_A', (-9.0, -1.2, 0)); put('QS05_Rail_A', (-9.0 + .975, -1.2, 0)); put('QS05_Post_B', (-9.0 + 1.95, -1.2, 0))
put('QS05_Rail_B', (-9.0 + 1.95 + .975, -1.2, 0)); put('QS05_Post_Chipped', (-9.0 + 3.9, -1.2, 0)); put('QS05_Post_Short', (-9.0 + 5.0, -1.6, 0))
# walls along the back of the road (+Y), 4 m pieces end to end
for i, sid in enumerate(['QS06_Straight_A', 'QS06_Collapsed', 'QS06_Straight_C', 'QS06_Straight_B']):
    put(sid, (-2 + i * 4.0, 1.6, 0))
put('QS06_End', (13.0, 1.6, 0)); put('QS06_Corner', (-4.2, 1.4, 0), math.pi / 2)
# flower bed in front: two corners + straights, soil inside
put('QS07_Straight_A', (3.0, -2.4, 0), math.pi); put('QS07_Corner_A', (5.0 - 1.1, -2.5, 0), math.pi)
put('QS07_Straight_B', (1.0, -2.4, 0), math.pi); put('QS07_End', (-.5, -2.4, 0), math.pi)


def flat(name, col, size, z, rough=.95):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z)); o = bpy.context.object; o.name = name
    m = bpy.data.materials.new(name); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; o.data.materials.append(m); return o
flat('Soil', (.12, .10, .07), 80, 0)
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
for nm, loc, tg, ln in (('lineup_front', (2, -16, 3.2), (2, 0, .4), 32), ('lineup_player', (-12.5, -6.5, 1.65), (-2, .5, .4), 26)):
    c.location = loc; cd.lens = ln; c.rotation_euler = (Vector(tg) - c.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, f'QS567_{nm}.png'); bpy.ops.render.render(write_still=True)
print('LINEUP DONE')
