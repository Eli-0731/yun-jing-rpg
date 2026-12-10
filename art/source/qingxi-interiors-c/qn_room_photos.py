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
from mathutils import Vector

SHOTS = {
    'QN03a_TeaHouse': dict(door=((0.0, -2.75, 1.6), (0.6, 1.6, 1.0), 16), close=((1.2, 0.1, 1.5), (3.0, 2.2, 0.7), 22),
                           hide=('QN01_Roof',), fig=(0.0, -1.9), ortho=9.6, sun=(55, 0, -15)),
    'QN04a_PotteryShop': dict(door=((0.0, -2.55, 1.6), (0.4, 1.6, 1.2), 16), close=((-0.4, 0.4, 1.5), (2.2, 2.3, 1.0), 22),
                              hide=('QN04a_UpperFloor',), fig=(0.0, -1.6), ortho=8.6, sun=(55, 0, -25)),
    'QN05a_Grocery': dict(door=((-1.05, -2.45, 1.6), (0.2, 2.0, 1.4), 16), close=((-2.0, 0.6, 1.45), (-0.9, 2.3, 1.3), 20),
                          hide=('QN01_Roof',), fig=(-1.05, -1.6), ortho=10.2, sun=(55, 0, -10)),
    # batch three: the sun stands behind the back-right corner so it comes in through the roof hole; a thin haze shows the shaft
    'QN06_EmptyHouse': dict(door=((-0.2, -2.55, 1.6), (1.5, 1.9, 1.8), 16), close=((0.1, -0.6, 1.35), (2.3, 1.8, 0.55), 20),
                            hide=('QN06_RoofBroken',), fig=(0.0, -1.6), ortho=7.6, sun=(-38, 0, -32), haze=0.009, sun_e=12.0, world=0.25, fill=110),
    'QN07_EmptyHouse': dict(door=((-0.2, -2.55, 1.6), (1.5, 1.9, 1.8), 16), close=((0.0, -0.2, 1.4), (2.2, 1.8, 2.9), 18),
                            hide=('QN06_RoofBroken', 'QN07_MatCover'), fig=(0.0, -1.6), ortho=7.6, sun=(-38, 0, -32), sun_e=7.0, world=0.45, fill=320),
}
ID = sys.argv[sys.argv.index('--') + 1]
S = SHOTS[ID]
ROOT = Path(__file__).resolve().parents[3]
PREV = ROOT / f'art/previews/qingxi-interiors-c/{ID.split("_")[0]}'
PREV.mkdir(parents=True, exist_ok=True)
lay = json.loads((Path(bpy.data.filepath).parent / f'{ID}_Layout.json').read_text(encoding='utf-8'))
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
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
bg.inputs[1].default_value = S.get('world', 0.9)
sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
sun.data.energy = S.get('sun_e', 4.0)
sun.data.angle = math.radians(2)
sun.rotation_euler = tuple(math.radians(a) for a in S['sun'])
sc.collection.objects.link(sun)
for o in [o for o in bpy.data.objects if o.type == 'EMPTY' and o.name.startswith('Light_')]:
    if 'Lamp' in o.name or 'Fire' in o.name:
        L = bpy.data.objects.new(o.name + '_photo', bpy.data.lights.new(o.name + '_photo', 'POINT'))
        L.data.energy = 60 if 'Fire' in o.name else 120
        L.data.color = (1.0, 0.55, 0.25) if 'Fire' in o.name else (1.0, 0.78, 0.5)
        L.location = o.location
        sc.collection.objects.link(L)
if S.get('haze'):   # dust in the air, only for the photos: a box of thin volume filling the room
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 2.3))
    hz = bpy.context.active_object
    hz.name = 'PhotoHaze'
    hz.scale = (6.25, 5.25, 4.55)
    vm = bpy.data.materials.new('PhotoHaze')
    vm.use_nodes = True
    vn = vm.node_tree.nodes
    vn.remove(next(n for n in vn if n.type == 'BSDF_PRINCIPLED'))
    pv = vn.new('ShaderNodeVolumePrincipled')
    pv.inputs['Density'].default_value = S['haze']
    pv.inputs['Color'].default_value = (0.95, 0.9, 0.82, 1)
    vm.node_tree.links.new(pv.outputs[0], next(n for n in vn if n.type == 'OUTPUT_MATERIAL').inputs['Volume'])
    hz.data.materials.append(vm)
fill = bpy.data.objects.new('Fill', bpy.data.lights.new('Fill', 'AREA'))
fill.data.energy = S.get('fill', 1000)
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
for o in bpy.data.objects:   # top view: the roof / upper floor off, a figure, the walkway strips
    if o.type == 'MESH' and (any(h in o.name for h in S['hide']) or o.name == 'PhotoHaze'):
        o.hide_render = True
fx, fy = S['fig']
bpy.ops.mesh.primitive_cylinder_add(radius=0.22, depth=1.75, location=(fx, fy, 0.875))
fig = bpy.context.active_object
fig.name = 'Figure_1.75m'
m = bpy.data.materials.new('FigureMat')
m.use_nodes = True
bsdf(m).inputs['Base Color'].default_value = (0.8, 0.15, 0.1, 1)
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
