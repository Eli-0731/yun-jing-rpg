"""QN02a: the Qingxi pharmacy shell (H01, outside 8 x 6 m, inside 7.3 x 5.3 m) put together from the QN01 kit,
with the QN02b-e furniture placed in it.

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn02a_layout.py

Writes art/exports/qingxi-interiors-c/QN02a/QN02a_Pharmacy/:
  QN02a_Pharmacy_Layout.json  every piece: asset, files, location (m), rotation about Z (deg); the light markers;
                              the walkway check
  QN02a_Pharmacy.blend        the room assembled from the exported LOD0 pieces (for looking at; the game builds the
                              room from the layout, it is not a merged mesh)
and the three photos in art/previews/qingxi-interiors-c/QN02a/ (door view at eye height 1.6 m, top view with a
1.75 m figure and the 0.9 m walkways, a close-up).

Room origin: centre of the room floor, z = 0 is the floor surface, front (door) toward -Y. The flagstone floor slabs
sit 0.15 m down (the floor is 0.15 m above the street); walls stand on the floor line; windows at z = 1.0; the roof
frame on the wall top at z = 3.2. Lights are empties only, nothing is baked into the textures.
"""
from pathlib import Path
import json
import math
import bpy
from mathutils import Vector, Matrix

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EXP = ROOT / 'art/exports/qingxi-interiors-c'
OUT = EXP / 'QN02a/QN02a_Pharmacy'
PREV = ROOT / 'art/previews/qingxi-interiors-c/QN02a'
OUT.mkdir(parents=True, exist_ok=True)
PREV.mkdir(parents=True, exist_ok=True)

P = []   # (asset, x, y, z, rot_deg)


def put(asset, x, y, z=0.0, rot=0.0):
    P.append((asset, round(x, 4), round(y, 4), round(z, 4), rot))


# --- shell: walls on their centre lines (front/back y = +-2.825, sides x = +-3.825), 1 m grid ---
yf, yb, xl, xr = -2.825, 2.825, -3.825, 3.825
put('QN01_Wall_Corner_Old', -3.5, -2.5, 0, 0)
put('QN01_Wall_Corner_Old', 3.5, -2.5, 0, 90)
put('QN01_Wall_Corner_New', 3.5, 2.5, 0, 180)
put('QN01_Wall_Corner_New', -3.5, 2.5, 0, 270)
for x, a in ((-2.5, 'QN01_Wall_Solid_Old'), (-1.5, 'QN01_Wall_Window_Old'), (0.0, 'QN01_Wall_Door_Old'),
             (1.5, 'QN01_Wall_Window_Old'), (2.5, 'QN01_Wall_Solid_Old')):
    put(a, x, yf, 0, 0)
for x in (-2.5, -1.5, 1.5, 2.5):         # back wall: 1 + 1 + 0.5 + window 1 + 0.5 + 1 + 1 = 6 m, window centred at x = 0
    put('QN01_Wall_Solid_New', x, yb, 0, 180)
for x in (-0.75, 0.75):
    put('QN01_Wall_Half_New', x, yb, 0, 180)
put('QN01_Wall_Window_New', 0.0, yb, 0, 180)
for y in (-1.5, -0.5, 0.5, 1.5):
    put('QN01_Wall_Solid_Old', xl, y, 0, 270)
    put('QN01_Wall_Solid_Old', xr, y, 0, 90)
put('QN01_Door_B', 0.0, yf, 0, 0)
put('QN01_Window_A', -1.5, yf, 1.0, 0)
put('QN01_Window_A', 1.5, yf, 1.0, 0)
put('QN01_Window_B', 0.0, yb, 1.0, 180)
for x in (-3, -1, 1, 3):
    for y in (-2, 0, 2):
        put('QN01_Floor_Flagstone', x, y, -0.15, 0)
put('QN01_Roof_8x6', 0, 0, 3.2, 0)

# --- furniture ---
xfull, xhalf = -1.85, 1.85                     # the two cabinets stand 0.2 m clear of the centred back window
put('QN02b_Full', xfull, 2.415, 0, 0)          # the medicine wall behind the counter
put('QN02b_Half', xhalf, 2.415, 0, 0)
xs, ys = -1.0, 0.45                           # counter: straight + return (return at (0.9, 0.9) turned 90 deg)
put('QN02c_Counter_Straight', xs, ys, 0, 0)
put('QN02c_Counter_Return', xs + 0.9, ys + 0.9, 0, 90)
put('QN02e_Sickbed', 3.18, -0.40, 0, -90)     # bed along the right wall, head toward the front, table on the room side
put('QN02d_Scale', -0.1, 1.70, 1.0, 90)
put('QN02d_Packets', -1.9, 0.52, 1.0, 10)
put('QN02d_Jar_A', -0.1, 1.15, 1.0, 0)
put('QN02d_Jar_B', -0.12, 1.42, 1.0, 30)
put('QN02d_Jar_C', 3.25, 1.78, 0, 0)
put('QN02d_Jar_D', 2.95, 1.86, 0, 40)
put('QN02d_Grinder', -3.15, 1.45, 0, 90)
tie_x = -3.65 + 7.3 / 3                        # first tie beam of QN01_Roof_8x6 (its underside at z = 3.2)
for y, a, h in ((1.15, 'QN02d_Herb_A', 0.4622), (1.45, 'QN02d_Herb_B', 0.5751), (1.75, 'QN02d_Herb_C', 0.4352)):
    put(a, tie_x, y, 3.2 - h, 0)

LIGHTS = {
    'Light_Window_FrontL': (-1.5, -3.0, 1.45), 'Light_Window_FrontR': (1.5, -3.0, 1.45), 'Light_Window_Back': (0.0, 3.0, 1.45),
    'Light_Door_Front': (0.0, -3.2, 1.05), 'Light_Lamp_Counter': (-1.0, 0.45, 2.3), 'Light_Lamp_Bed': (2.46, -1.10, 1.4),
}


def files(asset):
    d = next(EXP.glob(f'*/{asset}'))
    blend = next(d.glob(f'{asset}*.blend'))
    return d, blend


# --- footprints and the walkway check ---
def footprint(asset, x, y, rot):
    mi = json.loads((files(asset)[0] / 'model_info.json').read_text(encoding='utf-8'))
    lo, hi = mi['bounds_min_m'], mi['bounds_max_m']
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    pts = [(x + px * c - py * s, y + px * s + py * c) for px in (lo[0], hi[0]) for py in (lo[1], hi[1])]
    return [min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)]


fps = {f'{a}@{x},{y}': footprint(a, x, y, r) for a, x, y, z, r in P if a.startswith('QN02') and z < 0.5}


def clear(rect):
    x0, y0, x1, y1 = rect
    hits = [k for k, (a, b, c, d) in fps.items() if a < x1 and c > x0 and b < y1 and d > y0]
    return hits


counter = fps[f'QN02c_Counter_Straight@{xs},{ys}']
walk = {
    'door_to_counter': {'rect_m': [-0.45, -2.65, 0.45, counter[1]], 'width_axis': 'x'},
    'in_front_of_counter': {'rect_m': [counter[0], counter[1] - 0.9, counter[2], counter[1]], 'width_axis': 'y'},
    'door_to_bed': {'rect_m': [0.45, -2.65, fps['QN02e_Sickbed@3.18,-0.4'][0], -1.75], 'width_axis': 'y', 'note': 'from the door along the front wall to the bed side'},
    'behind_counter_aisle': {'rect_m': [counter[0], counter[3], counter[2] - 0.6, fps[f'QN02b_Full@{xfull},2.415'][1]], 'width_axis': 'y'},
    'staff_entry_left_of_counter': {'rect_m': [-3.65, counter[1], counter[0], counter[3]], 'width_axis': 'x', 'note': 'the gap between the left wall and the counter end'},
}
for k, v in walk.items():
    r = v['rect_m']
    v['size_m'] = [round(r[2] - r[0], 3), round(r[3] - r[1], 3)]
    v['blocked_by'] = clear(r)
    v['width_m'] = v['size_m'][0 if v['width_axis'] == 'x' else 1]   # the walkway's width across the way you walk
    v['pass'] = not v['blocked_by'] and v['width_m'] >= 0.9 - 1e-6

layout = {
    'asset': 'QN02a_Pharmacy', 'name_zh': '青溪藥鋪室內（H01）', 'house': 'H01, outside 8 x 6 m, walls 0.35 m, inside 7.3 x 5.3 m',
    'origin': 'room floor centre, z = 0 on the floor surface, front (door) -Y; floor 0.15 m above the street',
    'units': 'metres, Blender Z up; rotation is about Z in degrees, counter-clockwise seen from above',
    'note': 'the back window is centred (x = 0) with a QN01_Wall_Half_New (0.5 m) on each side',
    'pieces': [{'asset': a, 'files': {k: str((files(a)[0] / f).relative_to(ROOT)).replace('\\', '/') for k, f in
                                      (('fbx', next(files(a)[0].glob('*.fbx')).name), ('glb', next(files(a)[0].glob('*.glb')).name))},
                'location_m': [x, y, z], 'rotation_z_deg': r} for a, x, y, z, r in P],
    'lights': {k: {'location_m': list(v), 'kind': 'window daylight' if 'Window' in k or 'Door' in k else 'oil lamp'} for k, v in LIGHTS.items()},
    'walkways': walk,
}
(OUT / 'QN02a_Pharmacy_Layout.json').write_text(json.dumps(layout, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('WALKWAYS', json.dumps({k: (v['size_m'], v['pass'], v['blocked_by']) for k, v in walk.items()}, ensure_ascii=False))

# --- assemble the preview .blend ---
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
root = bpy.data.objects.new('QN02a_Pharmacy', None)
sc.collection.objects.link(root)
for i, (a, x, y, z, r) in enumerate(P):
    _, blend = files(a)
    with bpy.data.libraries.load(str(blend), link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n.endswith('_LOD0')]
    holder = bpy.data.objects.new(f'{a}_{i:02d}', None)
    sc.collection.objects.link(holder)
    holder.parent = root
    holder.location = (x, y, z)
    holder.rotation_euler = (0, 0, math.radians(r))
    for o in dst.objects:
        if o is None:
            continue
        sc.collection.objects.link(o)
        o.parent = holder
        o.matrix_parent_inverse = Matrix.Identity(4)
for k, v in LIGHTS.items():
    e = bpy.data.objects.new(k, None)
    e.empty_display_type = 'SPHERE'
    e.empty_display_size = 0.15
    e.location = v
    e.parent = root
    sc.collection.objects.link(e)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'QN02a_Pharmacy.blend'))
print('SAVED', OUT / 'QN02a_Pharmacy.blend')
