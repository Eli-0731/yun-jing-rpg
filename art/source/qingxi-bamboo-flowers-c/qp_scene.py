"""The batch-one check scene the pack asks for (each bamboo fence joined into a run; the field stakes with their ropes),
built from the EXPORTED assets (LOD0 with the baked atlases), so it shows what Unity gets.

  blender -b --factory-startup -P art/source/qingxi-bamboo-flowers-c/qp_scene.py -- <out dir>

Runs (the joints are 2 m apart; a run starts with the End mirrored, scale x = -1):
  QP04a  End(mirrored) + Straight_A + Straight_C + End        8 m
  QP04b  End(mirrored) + Vine_A + Straight_B + End            8 m
  QP04c  End(mirrored) + Straight_A + Gap + End               8 m
  QP07   Stake_A ... Stake_E 2 m apart, Rope_A / Rope_B between them at mountOffsetZ
  corner Corner + Straight_B on the +x arm + Straight_A turned -90 degrees on the +y arm
Writes overview.png, one view per run, joint closeups and corner.png into <out dir>.
"""
from pathlib import Path
import json
import math
import sys
import bpy
from mathutils import Vector, Matrix

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
EXP = REPO / 'art/exports/qingxi-bamboo-flowers-c'
out = Path(sys.argv[sys.argv.index('--') + 1])
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
_cache = {}


def asset(aid):
    """The asset's LOD0 objects (appended once, then copied)."""
    if aid not in _cache:
        pre = aid.split('_')[0]
        path = EXP / pre / aid / f'{aid}.blend'
        with bpy.data.libraries.load(str(path), link=False) as (a, b):
            b.objects = [n for n in a.objects if n.endswith('_LOD0')]
        _cache[aid] = [o for o in b.objects if o]
        info = json.loads((path.parent / 'model_info.json').read_text(encoding='utf-8'))
        _cache[aid + ':info'] = info
    return _cache[aid], _cache[aid + ':info']


def place(aid, x=0.0, y=0.0, z=0.0, rot=0.0, mirror=False):
    objs, info = asset(aid)
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rot), 4, 'Z')
    if mirror:
        M = M @ Matrix.Scale(-1, 4, (1, 0, 0))
    for o in objs:
        c = o.copy()
        c.parent = None
        c.matrix_world = M
        sc.collection.objects.link(c)
    return info


RUNS = {
    'QP04a': ('QP04a_End', 'QP04a_Straight_A', 'QP04a_Straight_C', 'QP04a_End'),
    'QP04b': ('QP04b_End', 'QP04b_Vine_A', 'QP04b_Straight_B', 'QP04b_End'),
    'QP04c': ('QP04c_End', 'QP04c_Straight_A', 'QP04c_Gap', 'QP04c_End'),
}
ROW_Y = {'QP07': -3.0, 'QP04a': 0.0, 'QP04b': 3.0, 'QP04c': 6.0}
for run, ids in RUNS.items():
    for k, aid in enumerate(ids):
        place(aid, x=-3 + 2 * k, y=ROW_Y[run], mirror=(k == 0))
for k, s in enumerate('ABCDE'):
    place(f'QP07_Stake_{s}', x=-4 + 2 * k, y=ROW_Y['QP07'])
for k in range(4):
    aid = 'QP07_Rope_A' if k % 2 == 0 else 'QP07_Rope_B'
    _, info = asset(aid)
    place(aid, x=-3 + 2 * k, y=ROW_Y['QP07'], z=info['mountOffsetZ'])
# the corner, apart from the runs
CX, CY = 9.0, 0.0
place('QP04a_Corner', x=CX, y=CY)
place('QP04a_Straight_B', x=CX + 2.0, y=CY)
place('QP04a_Straight_A', x=CX, y=CY + 2.0, rot=-90)

# light, ground, camera
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (0.62, 0.74, 0.90, 1); bg.inputs[1].default_value = 0.75
sd = bpy.data.lights.new('Sun', 'SUN'); sd.energy = 5.0; sd.angle = 0.02; sd.color = (1.0, 0.95, 0.86)
so = bpy.data.objects.new('Sun', sd); so.rotation_euler = (math.radians(48), math.radians(8), math.radians(-38)); sc.collection.objects.link(so)
bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, -0.0005))
gm = bpy.data.materials.new('Ground'); gm.use_nodes = True
gb = next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
gb.inputs['Base Color'].default_value = (0.24, 0.20, 0.15, 1); gb.inputs['Roughness'].default_value = 0.95
bpy.context.object.data.materials.append(gm)
# a 1.75 m figure next to each run
hm = bpy.data.materials.new('Human'); hm.use_nodes = True
next(n for n in hm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (0.25, 0.35, 0.6, 1)
for yy in ROW_Y.values():
    for r, z, d in ((0.19, 0.78, 1.1), (0.11, 1.62, 0.26)):
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=(-5.2, yy - 0.5, z))
        bpy.context.object.data.materials.append(hm)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 96; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'
cd = bpy.data.cameras.new('Cam'); co = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(co); sc.camera = co
cd.clip_start = 0.02


def shot(name, target, dist, az, el, lens, res=(1600, 900)):
    t = Vector(target)
    d = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), -math.cos(math.radians(az)) * math.cos(math.radians(el)),
                math.sin(math.radians(el))))
    co.location = t + d * dist
    co.rotation_euler = (t - co.location).to_track_quat('-Z', 'Y').to_euler()
    cd.lens = lens
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = str(out / f'{name}.png')
    bpy.ops.render.render(write_still=True)


shot('overview', (0.0, 1.5, 0.4), 14.0, -28, 24, 35)
for run in ('QP04a', 'QP04b', 'QP04c'):
    shot(f'{run}_run', (0.0, ROW_Y[run], 0.55), 6.6, -24, 12, 40)
    shot(f'{run}_joint', (-1.0, ROW_Y[run], 0.5), 1.2, -30, 14, 50, res=(1200, 900))
shot('QP07_run', (0.0, ROW_Y['QP07'], 0.6), 7.0, -22, 12, 40)
shot('QP07_closeup', (0.0, ROW_Y['QP07'], 0.85), 1.4, -28, 14, 50, res=(1200, 900))
shot('corner', (CX + 0.6, CY + 0.6, 0.35), 4.2, -40, 22, 40)
print('QP_SCENE_DONE', out)
