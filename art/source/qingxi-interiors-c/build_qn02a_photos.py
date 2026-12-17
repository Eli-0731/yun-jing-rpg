"""QN02a photos: the three shots the work pack asks for, from the assembled QN02a_Pharmacy.blend.

  blender -b art/exports/qingxi-interiors-c/QN02a/QN02a_Pharmacy/QN02a_Pharmacy.blend -P art/source/qingxi-interiors-c/build_qn02a_photos.py

  QN02a_door_view.png  from the doorway into the shop, eye height 1.6 m
  QN02a_top_view.png   from above with the roof hidden, a 1.75 m figure and the 0.9 m walkways from the layout drawn on the floor
  QN02a_closeup.png    counter and medicine wall from the customer side
  QN02a_ref_view.png   from the front-left corner toward the back-right, the same way as the user's reference image 2
The lights here (sun through the openings, two warm points at the lamp markers) are for the photos only.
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

ROOT = Path(__file__).resolve().parents[3]
PREV = ROOT / 'art/previews/qingxi-interiors-c/QN02a'
lay = json.loads((Path(bpy.data.filepath).parent / 'QN02a_Pharmacy_Layout.json').read_text(encoding='utf-8'))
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
sun.data.energy = 4.0
sun.data.angle = math.radians(2)
sun.rotation_euler = (math.radians(55), 0, math.radians(-25))   # morning light in through the front openings
sc.collection.objects.link(sun)
for k in ('Light_Lamp_Counter', 'Light_Lamp_Bed'):
    L = bpy.data.objects.new(k + '_photo', bpy.data.lights.new(k + '_photo', 'POINT'))
    L.data.energy = 120
    L.data.color = (1.0, 0.78, 0.5)
    L.location = bpy.data.objects[k].location
    sc.collection.objects.link(L)
fill = bpy.data.objects.new('Fill', bpy.data.lights.new('Fill', 'AREA'))   # soft daylight bounce inside
fill.data.energy = 900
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


if '--top-only' not in sys.argv:
    shot(cam('DoorCam', (0.0, -2.35, 1.6), (-0.7, 1.6, 1.25), lens=16), PREV / 'QN02a_door_view.png')
    shot(cam('CloseCam', (-0.2, -0.85, 1.45), (-1.4, 1.9, 1.05), lens=24), PREV / 'QN02a_closeup.png')
    # r3d：和使用者給的參考圖二同方向（左前角看向右後：背牆藥櫃、右牆多寶格與匾）
    shot(cam('RefCam', (-2.7, -2.3, 1.6), (1.3, 1.7, 1.45), lens=18), PREV / 'QN02a_ref_view.png')

# top view: hide the roof, add the figure and the walkway strips
for o in bpy.data.objects:
    if o.type == 'MESH' and 'QN01_Roof' in o.name:
        o.hide_render = True
bpy.ops.mesh.primitive_cylinder_add(radius=0.22, depth=1.75, location=(0.0, -1.6, 0.875))
fig = bpy.context.active_object
fig.name = 'Figure_1.75m'
m = bpy.data.materials.new('FigureMat')
m.diffuse_color = (0.8, 0.15, 0.1, 1)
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
shot(cam('TopCam', (0.0, 0.0, 9.0), (0.0, 0.0, 0.0), ortho=8.6), PREV / 'QN02a_top_view.png', res=(1600, 1200))
print('PHOTOS DONE')
