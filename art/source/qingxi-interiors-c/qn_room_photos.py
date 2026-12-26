"""Photos of an assembled batch-two room (the three the work pack asks for), after build_qn02a_photos.py.

  blender -b art/exports/qingxi-interiors-c/<QN0xa>/<ID>/<ID>.blend -P art/source/qingxi-interiors-c/qn_room_photos.py -- <ID>

  <ID>_door_view.png  from the doorway into the shop, eye height 1.6 m
  <ID>_top_view.png   from above with the roof / upper floor hidden, a 1.75 m figure and the 0.9 m walkways drawn on the floor
  <ID>_closeup.png    one corner the shop is about (the stove, the shelves)
Cameras per room in SHOTS. The lights (sun through the openings, warm points at the lamp and fire markers, a soft fill)
are for the photos only; nothing is baked into the textures.
"""
from pathlib import Path
import json
import math
import sys
import bpy
import os as _qos, sys as _qsys
_qsys.path.insert(0, _qos.path.dirname(_qos.path.abspath(__file__)))
import qn_gpu   # 12-15：Cycles 用顯示卡
from mathutils import Vector

SHOTS = {
    # r4: the close-up is now the counter, the tea shelf and the stove (the serving side); two extra views for the rest
    'QN03a_TeaHouse': dict(door=((0.0, -2.75, 1.6), (0.6, 1.6, 1.0), 16), close=((0.75, -1.05, 1.6), (3.6, 1.2, 1.05), 20),
                           extra={'leftwall': ((-1.2, -1.3, 1.6), (-4.1, 1.0, 1.25), 20),
                                  'watercorner': ((-0.2, 0.2, 1.6), (2.0, 2.4, 0.8), 22),
                                  'counter': ((1.05, -1.75, 1.6), (2.55, 0.55, 0.9), 26),   # r5: the counter facing the door
                                  'stove': ((1.75, 1.25, 1.6), (3.25, 2.80, 1.95), 24)},    # r5 (12-18): the smoked wall over the stove
                           hide=('QN01_Roof',), fig=(0.0, -1.9), ortho=9.6, sun=(61, 0, -23),
                           floor=((-1.25, -0.95, 1.05), (-0.75, -2.55, 0.0), 24)),
    'QN04a_PotteryShop': dict(door=((0.0, -2.55, 1.6), (0.4, 1.6, 1.2), 16), close=((-0.4, 0.4, 1.5), (2.2, 2.3, 1.0), 22),
                              # r4 (12-17): the new counter and the packing corner
                              extra={'counter': ((-0.35, -0.55, 1.6), (1.95, -1.75, 0.85), 26),
                                     'packing': ((0.55, -0.35, 1.6), (-1.75, 0.35, 0.35), 30)},
                              hide=('QN04a_UpperFloor',), fig=(0.0, -1.6), ortho=8.6, sun=(63, 0, 26),
                              floor=((-1.05, -1.15, 1.05), (-0.45, -2.6, 0.0), 24)),
}
ID = sys.argv[sys.argv.index('--') + 1]
S = SHOTS[ID]
ROOT = Path(__file__).resolve().parents[3]
PREV = ROOT / f'art/previews/qingxi-interiors-c/{ID[:5]}'
PREV.mkdir(parents=True, exist_ok=True)
lay = json.loads((Path(bpy.data.filepath).parent / f'{ID}_Layout.json').read_text(encoding='utf-8'))
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
qn_gpu.use_gpu(sc)
sc.cycles.samples = 48
sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('W')
sc.world = w
w.use_nodes = True
nt = w.node_tree
bg = next((n for n in nt.nodes if n.type == 'BACKGROUND'), None) or nt.nodes.new('ShaderNodeBackground')
wo = next((n for n in nt.nodes if n.type == 'OUTPUT_WORLD'), None) or nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(bg.outputs[0], wo.inputs[0])
bg.inputs[0].default_value = (0.62, 0.70, 0.80, 1)
bg.inputs[1].default_value = 0.9
sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
sun.data.energy = 6.2
sun.data.angle = math.radians(2)
sun.rotation_euler = tuple(math.radians(a) for a in S['sun'])
sc.collection.objects.link(sun)
for o in [o for o in bpy.data.objects if o.type == 'EMPTY' and o.name.startswith('Light_')]:
    if 'Lamp' in o.name or 'Fire' in o.name:
        L = bpy.data.objects.new(o.name + '_photo', bpy.data.lights.new(o.name + '_photo', 'POINT'))
        L.data.energy = 18 if 'Fire' in o.name else 50
        L.data.color = (1.0, 0.55, 0.25) if 'Fire' in o.name else (1.0, 0.78, 0.5)
        L.location = o.location
        sc.collection.objects.link(L)
fill = bpy.data.objects.new('Fill', bpy.data.lights.new('Fill', 'AREA'))
fill.data.energy = 410
fill.data.size = 5
fill.location = (0, -0.5, 2.9)
sc.collection.objects.link(fill)


def bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


def cam(name, loc, look, lens=20, ortho=None):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    sc.collection.objects.link(c)
    c.location = loc
    c.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    c.data.lens = lens
    if ortho:
        c.data.type = 'ORTHO'
        c.data.ortho_scale = ortho
    return c


def shot(c, path, res=(1600, 1000)):
    sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


(dl, dk, dlens), (cl, ck, clens) = S['door'], S['close']
shot(cam('DoorCam', dl, dk, lens=dlens), PREV / f'{ID}_door_view.png')
shot(cam('CloseCam', cl, ck, lens=clens), PREV / f'{ID}_closeup.png')
if 'floor' in S:   # r3: the floor by the door and the front wall foot, where the grit collects (qn_grit.py)
    fl, fk, flens = S['floor']
    shot(cam('FloorCam', fl, fk, lens=flens), PREV / f'{ID}_floor_closeup.png')
for nm, (el, ek, elens) in S.get('extra', {}).items():   # r4: more corners of a busier room
    shot(cam(f'Cam_{nm}', el, ek, lens=elens), PREV / f'{ID}_{nm}.png')
for o in bpy.data.objects:   # top view: the roof / upper floor off, a figure, the walkway strips
    if o.type == 'MESH' and any(h in o.name for h in S['hide']):
        o.hide_render = True
fx, fy = S['fig']
# Render-only clearance gauge. From above, show the 44 cm shoulder span,
# facing direction and head, so its scale is readable against the green paths.
m = bpy.data.materials.new('FigureMat')
m.use_nodes = True
bsdf(m).inputs['Base Color'].default_value = (0.8, 0.15, 0.1, 1)
for name, x, y, z, radii in (
        ('Head', 0, .026, 1.631, (.092, .111, .119)),
        ('Shoulders', 0, 0, 1.414, (.22, .124, .10)),
        ('Body', 0, 0, 1.147, (.169, .113, .342)),
        ('LegL', -.087, .018, .469, (.074, .08, .469)),
        ('LegR', .087, -.018, .469, (.074, .08, .469))):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, location=(fx+x, fy+y, z))
    fig = bpy.context.active_object
    fig.name = 'Figure_1.75m_' + name
    fig.scale = radii
    fig.data.materials.append(m)
g = bpy.data.materials.new('WalkMat')
g.use_nodes = True
bsdf(g).inputs['Base Color'].default_value = (0.15, 0.75, 0.3, 1)
bsdf(g).inputs['Emission Color'].default_value = (0.15, 0.75, 0.3, 1)
bsdf(g).inputs['Emission Strength'].default_value = 0.6
for k, v in lay['walkways'].items():
    x0, y0, x1, y1 = v['rect_m']
    bpy.ops.mesh.primitive_plane_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, 0.012))
    p = bpy.context.active_object
    p.scale = (max(0.01, x1 - x0) * 0.96, max(0.01, y1 - y0) * 0.96, 1)
    p.data.materials.append(g)
shot(cam('TopCam', (0.0, 0.0, 9.0), (0.0, 0.0, 0.0), ortho=S['ortho']), PREV / f'{ID}_top_view.png', res=(1600, 1200))
print('PHOTOS DONE', ID)
