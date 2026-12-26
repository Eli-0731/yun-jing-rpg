"""QN04a 陶器店殼的新構件：角落的木樓梯（Stair）和一樓頂上的木樓板（UpperFloor，取代屋架，留樓梯口）。
殼的其他部分用 QN01 套件拼（build_qn04a_layout.py）。對照 art/references/QN04a/ 的 stair-three-view-cand-1.png、
upperfloor-three-view-cand-3.png 與 prompt.txt。

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn04a.py -- Stair UpperFloor
  build(<件>) 在目前場景建好，回傳 (root, main_objs, detail_objs, meta)。

Stair：原點在樓梯投影的底部中心，往 +Y 爬升 3.411 m（樓板面），寬 0.8 m；兩根梯梁夾 14 階踏板（不封踢面、每階中間踩凹），
+X 那側扶手和三支立柱。UpperFloor：原點在房間地面中心的正上方、z = 0 在橫梁下緣（安裝高度 3.17 m）；擱柵 12 × 18 cm 沿 Y 向每 0.6 m
一根，兩端伸到牆中線；上面沿 X 鋪 3 cm 木地板；後左角 1.0 × 2.25 m 樓梯口、四周托梁框。
"""
from pathlib import Path
import math
import random
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import qn_furn as F       # noqa: E402
import build_qn03b as qb  # noqa: E402

BLEND_DIR = HERE / 'blend'
FLOOR_TOP = 3.20 + 0.181 + 0.030   # wall top + joist (+1 mm) + board: the upper floor surface
RISE, RUN, WIDTH, STEPS = FLOOR_TOP, 2.20, 0.80, 14
# the upper floor of the 8 x 6 m shop (inside 7.3 x 5.3, walls 0.35): its stair opening, room coordinates
ROOM_X, ROOM_Y = 3.65, 2.65
OPEN = (-ROOM_X + 0.06, -ROOM_X + 1.06, ROOM_Y - 2.25, ROOM_Y)     # x0, x1, y0, y1 of the opening


def build_stair():
    root = F.make_empty('QN04a_Stair_Root')
    m = qb.teahouse_wood('M_QN04a_StairWood', stain=(0.42, 0.33, 0.25))
    parts = []
    sec = (0.060, 0.240)
    for i, sx in enumerate((-1, 1)):   # stringers from the floor to the floor trimmer
        x = sx * (WIDTH / 2 - sec[0] / 2)
        bot = Vector((x, -RUN / 2, 0.0))
        top = Vector((x, RUN / 2, RISE - 0.02))
        o = qb.leg_between(f'Stringer_{i}', root, m, top, bot, sec, seed=1000 + i, cut_z=0.0)
        parts.append(o)
    ax = Vector((0, RUN, RISE - 0.02)).normalized()
    nrm = Vector((0, -ax.z, ax.y))                 # the stringer's top edge direction (up the slope, out of its face)
    tread_t, tread_d = 0.040, 0.215
    for k in range(STEPS):
        z = RISE * (k + 1) / (STEPS + 1)
        y = -RUN / 2 + RUN * (k + 1) / (STEPS + 1)
        parts.append(qb.slab(f'Tread_{k}', root, m, (WIDTH - 2 * sec[0] + 0.03, tread_d, tread_t), (0, y, z - tread_t / 2),
                             grain='X', round_r=0.008, step=0.04, seed=1010 + k, dip=0.007,
                             wear_fn=lambda co: 0.9 if co.z > 0 else 0.0))
    # handrail on the open side (+X): three posts on the outer stringer and a rail along the slope
    xr = WIDTH / 2 + 0.022   # the posts bite 3 mm into the outside of the stringer
    posts = []
    for k, f in enumerate((0.07, 0.50, 0.93)):
        base = Vector((xr, -RUN / 2 + RUN * f, (RISE - 0.02) * f))
        top = base + Vector((0, 0, 0.92))
        o = F.hewn_timber(root, f'Post_{k}', ((base + top) / 2).to_tuple(), (0.05, 0.05, (top - base).length + 0.16), m,
                          grain_axis='Z', bevel=0.005, wobble=0.0012, seed=1040 + k)
        o.location.z -= 0.08                       # the foot runs 8 cm down the outside of the stringer
        posts.append(o)
        parts.append(o)
    p0 = Vector((xr, -RUN / 2 + RUN * 0.07, (RISE - 0.02) * 0.07 + 0.92))
    p1 = Vector((xr, -RUN / 2 + RUN * 0.93, (RISE - 0.02) * 0.93 + 0.92))
    parts.append(qb.leg_between('Handrail', root, m, p1, p0, (0.045, 0.055), seed=1050, cut_z=-1.0))
    meta = {'origin_axis': 'origin on the stair centre line; the handrail and its posts stand out to +X', 'name_zh': '陶器店木樓梯（上到樓板口）', 'size': f'{WIDTH:.2f} m wide, {RUN:.2f} m run, {RISE:.3f} m rise to the upper floor surface, {STEPS} treads',
            'note': '兩根梯梁夾 14 階踏板、不封踢面，每階中間踩凹 7 mm；開放的 +X 側三支立柱和扶手；頂端搭在樓板口的托梁框上。',
            'origin': f'bottom centre of the stair run; it climbs toward +Y to the upper floor surface ({RISE:.3f} m)',
            'collision': True}
    return root, parts, [], meta


def build_upper_floor():
    root = F.make_empty('QN04a_UpperFloor_Root')
    m = qb.teahouse_wood('M_QN04a_FloorWood', stain=(0.38, 0.30, 0.23))
    parts = []
    jw, jh = 0.12, 0.18
    ox0, ox1, oy0, oy1 = OPEN
    ylen = 2 * (ROOM_Y + 0.175)                    # joists bear to the wall centre lines
    xs = []
    x = -ROOM_X + 0.10
    while x < ROOM_X - 0.05:
        xs.append(x)
        x += 0.60
    # every member keeps its own height band (the hewn wobble and bevels move faces up to ~1 cm): joists 0..0.18 with
    # the boards on them, trimmers -0.015..0.181 (the short boards beside the opening rest on them), the header -0.030..0.155 (deeper, below the joists' line); Z0 lifts the
    # piece so its lowest point is z = 0
    Z0 = 0.030
    tw = 0.15
    trim_x = (ox0 - tw / 2, ox1 + tw / 2)
    k = 0
    for x in xs:
        if any(abs(x - tx) < (tw + jw) / 2 + 0.01 for tx in trim_x):
            continue                               # a trimmer stands where this joist would be
        if ox0 - jw / 2 < x < ox1 + jw / 2:        # trimmed joists: stop inside the header in front of the opening
            y0, y1 = -ylen / 2, oy0 - 0.06
        else:
            y0, y1 = -ylen / 2, ylen / 2
        parts.append(F.hewn_timber(root, f'Joist_{k}', (x, (y0 + y1) / 2, Z0 + jh / 2), (jw, y1 - y0, jh), m, grain_axis='Y', bevel=0.010,
                                   wobble=0.003, seed=1100 + k, tv=0.3 + 0.4 * random.Random(k).random()))
        k += 1
    for i, x in enumerate(trim_x):   # trimmers either side of the opening, from inside the header to the back wall
        parts.append(F.hewn_timber(root, f'Trimmer_{i}', (x, (oy0 - 0.10 + ylen / 2) / 2, Z0 + (-0.015 + 0.181) / 2),   # top meets the boards beside the opening
                                   (tw, ylen / 2 - oy0 + 0.10, 0.196), m, grain_axis='Y', bevel=0.010, wobble=0.003, seed=1150 + i))
    parts.append(F.hewn_timber(root, 'Header', ((ox0 + ox1) / 2, oy0 - 0.065, Z0 + (-0.030 + 0.155) / 2),
                               (ox1 - ox0 + tw, 0.13, 0.185), m, grain_axis='X', bevel=0.010, wobble=0.003, seed=1160))
    # Continuous rim beams close the daylight slit between wall and floor.
    # They bear near the outside of the joist ends, clear of the stair opening.
    for i,sign in enumerate((-1,1)):
        parts.append(F.hewn_timber(root,f'WallPlateX_{i}',(0,sign*2.765,.113),
            (7.63,.082,.224),m,grain_axis='X',bevel=.005,wobble=.001,seed=1180+i))
        parts.append(F.hewn_timber(root,f'WallPlateY_{i}',(sign*3.781,0,.116),
            (.064,5.49,.207),m,grain_axis='Y',bevel=.005,wobble=.001,seed=1190+i))
    # boards on top, along X, 25 cm wide with 3 mm gaps; boards over the opening are cut back to its edges
    bt, bwid = 0.030, 0.25
    y = -ROOM_Y - 0.175
    i = 0
    while y < ROOM_Y + 0.175 - 0.02:
        w = min(bwid, ROOM_Y + 0.175 - y)
        yc = y + w / 2
        runs = [(-ROOM_X - 0.175, ROOM_X + 0.175)]
        if y + w > oy0 - 0.13 + 0.13 and y < oy1:   # boards crossing the opening stop at its sides
            runs = [(-ROOM_X - 0.175, ox0 - 0.004), (ox1 + 0.004, ROOM_X + 0.175)]
        for r0, r1 in runs:
            if r1 - r0 > 0.05:
                parts.append(qb.slab(f'Board_{i}', root, m, (r1 - r0, w - 0.003, bt), ((r0 + r1) / 2, yc, Z0 + 0.181 + bt / 2),
                                     grain='X', round_r=0.004, step=0.10, seed=1200 + i))
                i += 1
        y += w
    meta = {'name_zh': '陶器店一樓頂上的木樓板（含樓梯口）', 'size': '7.65 x 5.65 m (to the wall centre lines), 0.24 m deep',
            'note': '取代一樓的屋架：擱柵 12 × 18 cm 沿 Y 每 0.6 m 一根、伸到牆中線；上面沿 X 鋪 3 cm 木地板；後左角 1.0 × 2.25 m 樓梯口，'
                    '兩根托梁和一根橫梁圍著，四周增設封邊木樑；被樓梯口截斷的擱柵頂在橫梁上。只做到樓板面，二樓不做。',
            'origin': 'room centre; z = 0 is the underside of the deep header round the stair opening; mount at z = 3.17 m so the joists bear on the wall tops (3.2 m)',
            'mountOffsetZ': 3.17,
            'collision': False, 'collision_note': 'overhead, never in the way'}
    return root, parts, [], meta


ITEMS = {'Stair': build_stair, 'UpperFloor': build_upper_floor}


def build(item):
    return ITEMS[item]()


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(ITEMS)
    for v in args:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        root, parts, det, meta = build(v)
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(c) for o in parts for c in o.bound_box]
        print('CHECK', v, 'min', [round(min(p[i] for p in pts), 3) for i in range(3)], 'max',
              [round(max(p[i] for p in pts), 3) for i in range(3)], 'tris', sum(len(o.data.polygons) for o in parts))
        BLEND_DIR.mkdir(exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / f'QN04a_{v}.blend'))
