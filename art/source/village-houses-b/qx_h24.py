"""H24, east of the road 2 (work pack 2026-12-01 B-150h, batch A). Lot 7 x 5 m at (5.8, -67.18), front -Y (towards the road), one storey.

The pack: H3 (back, 43 m) two lattice windows side by side under one tiled hood on braces; E1 (side, 33 m) corn hung at the door and stone
steps. A2 (42 m) shows a small one-storey house like it: lattice window, plank door, a bar with chilli and herb bundles, jars at the wall.
E3 sees only the foreground roof. On the plan H3 looks at the back, E1 from the road side; the rest by the chosen three-view, H24-cand-2:
window left, plank door with two stone steps, corn by the door, a bar of chilli and three herb bundles, two big jars at the left corner.
Roof joinery qx_roof.py; parts and materials qx_house.py, qx_h04.py, qx_h05.py; walls as qx_h21.py; hoods as qx_h02.py.
"""
import math, random
from ti_core import S, box, socket, xf, T, RZ, cyl
from cr_parts import rbox
import fr_parts as FP
import vl_roof as RF
import vh_roof as VR
import qx_roof as QR
import qx_rubble as QB
import qx_house as Q
import qx_h04 as H4
import qx_h05 as H5
import qx_h02 as H2
from vh_court import along, slab, clay_jar

WT = .3
X0, X1, YF, YB = -2.75, 2.75, -1.45, 1.45          # outer faces
CX, CY, PL, WTOP = 0., 0., .3, 3.0
FOOT = .65
ROOF = dict(z0=2.8, rise=1.5, depth_front=2.43, depth_back=2.43, xh=3.05, lift_eave=.06, lift_end=.02)
DOOR_X, DOOR_W, DOOR_H = -.05, .95, 2.1
WIN_X = -1.75
BACK_WIN = (-.75, .75)                              # H3: two lattice windows side by side (back wall frame: local x = -global x)


def under(x, y): return VR.z(x - CX, min(1., abs(y - CY) / ROOF['depth_front'])) + RF.UNDER_TOP - RF.UNDER_T


SPEC = {
    'Front': ((CX, YF), 0., X1 - X0, [(DOOR_X, DOOR_W, PL, DOOR_H, 'door'), (WIN_X, 1.2, 1.15, 1.95, 'window')], 1),
    'Back': ((CX, YB), math.pi, X1 - X0, [(x, .95, 1.05, 2.0, 'window') for x in BACK_WIN], 1),
    'East': ((X1, CY), math.pi / 2, YB - YF - 2 * WT - .02, [], 0),
    'West': ((X0, CY), -math.pi / 2, YB - YF - 2 * WT - .02, [], 0),
}
HOODS = {'Back': {'Win': (0., 3.3, .62)}}           # one hood over both back windows


def walls(P, R):
    box('House_Core', (CX, CY, PL / 2 - .02), (X1 - X0 - .06, YB - YF - .06, PL - .04), P['mortar'], bevel=0., uvw=.12)
    for name, (c, ang, L, ops, lng) in SPEC.items():
        full = YB - YF if not lng else L
        with xf(T(c[0], c[1], 0.) @ RZ(ang)):
            slab(f'Wall_{name}', full - .004 if not lng else L - .02, ops, PL - .02, WTOP - (.14 if lng else 0.), 0., WT, P['plaster'], P['plaster_in'])
            box(f'Wall_Plate_{name}', (0., .1 if lng else .17, WTOP - .07), (L + (.14 if lng else -.2), .26, .14), P['timber'], bevel=.012, seg=2, group='Wood', grain='x')
            xa, xb = -full / 2 + .1, full / 2 - .1; spans = [(xa, xb, FOOT + .18)]
            for cx, w, sill, hd, kind in ops:
                if kind == 'door': spans = [(xa, cx - w / 2 - .12, FOOT + .18), (cx - w / 2 - .12, cx + w / 2 + .12, PL), (cx + w / 2 + .12, xb, FOOT + .18)]
            ph = R.uniform(0, 6.28)
            for i, (a, b, t) in enumerate(spans):
                low = t <= PL
                keep = (lambda x, z: True) if low else (lambda x, z: z < FOOT - .12 or z < FOOT + .05 * math.sin(x * 2.3 + ph))
                QB.bed(f'Foot_Bed_{name}_{i}', a, b, 0., PL - .015 if low else FOOT - .1, P['mortar'], Q.foot_proud)
                QB.panel(f'Foot_Stone_{name}_{i}', R, a, b, 0., t, P['wall_stone'], Q.foot_proud, size=(.44, .26), keep=keep)
            for cx, w, sill, hd, kind in ops:
                if kind == 'window': Q.lattice_window(P, R, f'Window_{name}_{cx:+.1f}', cx, sill, w, hd - sill)
                else:
                    box(f'Lintel_{name}', (cx, -.03, hd + .06), (w + .34, .16, .16), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
                    Q.door1(P, R, cx, w, hd)
            for tag, (cx, w, dep) in HOODS.get(name, {}).items():      # cand-1: a small tiled hood over the door and over each lattice window
                hd = max(o[3] for o in ops if abs(o[0] - cx) < w / 2)
                H2.hood(P, R, f'{name}_{tag}', cx, hd + .05, W=w, dep=dep)
    k = 0
    for cx, cy, sx, sy in ((X0, YF, -1, -1), (X1, YF, 1, -1), (X0, YB, -1, 1), (X1, YB, 1, 1)):
        z = 0.; top = R.uniform(.7, 1.1); turn = R.randrange(2)
        while z < top:
            h = R.uniform(.2, .3); a, b = R.uniform(.36, .52), R.uniform(.24, .32)
            lx, ly = (a, b) if turn else (b, a); o = Q.foot_proud(z + h / 2) + R.uniform(.02, .035) if z < FOOT - .05 else R.uniform(.014, .02)
            H4.corner_stone((cx + sx * (o - lx / 2), cy + sy * (o - ly / 2), z + h / 2), (lx, ly, h + .004), R.choice(P['wall_stone']), random.Random(2400 + k))
            k += 1; z += h; turn = 1 - turn
    for nm, p0, p1, mat, t in (('Eave_Infill_Front', (X0 + .06, YF), (X1 - .06, YF), 'timber', .1), ('Eave_Infill_Back', (X1 - .06, YB), (X0 + .06, YB), 'timber', .1),
                               ('Gable_East', (X1, YF), (X1, YB), 'plaster', .16), ('Gable_West', (X0, YB), (X0, YF), 'plaster', .16)):
        Q.infill(P, nm, p0, p1, WTOP + (.0098 if mat == 'plaster' else 0.), P[mat], n=24, t=t, top=under)
    for x, sx in ((X0, -1), (X1, 1)):
        for y in (CY, CY - .8, CY + .8):
            box('Purlin_End', (x + sx * .09, y, under(x, y) - .2), (.3, .17, .19), P['timber'], bevel=.014, seg=2, group='Wood', grain='x')
        RF.sweep_box('Gable_Rake', [(x + sx * .06, y, under(x, y) - .001) for y in [YF + (YB - YF) * j / 16 for j in range(17)]], .16, .14, P['timber'], group='Wood', grain='y')


def front(P, R):
    for j, (d, w, h) in enumerate(((.42, 1.5, PL / 2), (.0, 1.25, PL - .02))):      # E1: two stone steps up to the door
        rbox('Step', (DOOR_X, YF - .13 - .2 - d * .8, h / 2), (w, .4, h), R.choice(P['wall_stone']), r=.03, amp=.008, freq=3., hew=1, chips=1, seed=2410 + j, div=.25, flat='zZ', group='Stone')
    yp = YF - .1
    cyl('Peg', (.72, YF - .07, 2.12), .018, .16, P['timber'], axis='y', verts=8, group='Wood')     # E1: corn hung by the door
    for dx, dz in ((-.04, 2.08), (.05, 2.08), (0., 1.83), (-.02, 1.58)): H4.corn_bunch(P, (.72 + dx, yp - .01, dz), R, n=4)
    zp = 2.2                                                           # A2 / cand-2: a bar on two pegs, one chilli string and three herb bundles
    for x in (1.0, 2.45): cyl('Peg', (x, YF - .06, zp - .03), .018, .16, P['timber'], axis='y', verts=8, group='Wood')
    along('Herb_Bar', (.95, yp, zp), (2.55, yp, zp), .02, P['pole'], verts=8, group='Main', grain='x')
    H4.chilli_string(P, (1.18, yp - .02, zp - .01), .62, R)
    for i, (x, mat) in enumerate(((1.55, 'herb_green'), (1.9, 'herb_green'), (2.25, 'herb_purple'))):
        Q.herb_bundle(P, f'Bar_Herb_{i}', (x, yp - .03, zp - .02), .52, P[mat], R, w=.17)
    H4.potted(P, R, 'Pot_0', (-1.05, YF - .36, 0.), .9); H5.blooms(P, R, 'Pot_0_Flowers', (-1.05, YF - .36, 0.), .9, n=14)    # A2: a pot by the jars
    clay_jar(P, 'Jar_0', (-2.35, YF - .45, 0.), .95, lid=True, seed=4.1); clay_jar(P, 'Jar_1', (-1.7, YF - .42, 0.), .75, lid=False, seed=4.7)
    for i in range(9):                                                # A2: loose stones along the wall foot right of the door
        x = R.uniform(.75, 2.55); sz = (R.uniform(.22, .4), R.uniform(.18, .3), R.uniform(.14, .26))
        rbox('Foot_Loose_Stone', (x, YF - .14 - sz[1] / 2, sz[2] * .5 + .005), sz, R.choice(P['wall_stone']), r=.03, amp=.012, freq=3., chips=2, seed=2440 + i, div=.1,
             rot=(R.uniform(-.06, .06), R.uniform(-.06, .06), R.uniform(-.4, .4)), group='Stone', detail=1 if i % 3 else 0)      # sat on the ground, barely tilted: no corner digs in past the clamp limit
    for _ in range(54):
        x, y = R.choice(((X1 + .24, R.uniform(YF, YB)), (X0 - .24, R.uniform(YF, YB)), (R.uniform(X0, X1), YB + .22), (R.uniform(DOOR_X + .85, X1), YF - .2), (R.uniform(-1.3, DOOR_X - .85), YF - .2)))
        FP.grass_tuft('Base_Weed', (x, y, 0.), R.randint(4, 8), R.uniform(.12, .32), P['grass'] if R.random() < .7 else P['dry'], R, lean=.3, detail=1, spread=.025)


def collision():
    V, F = [], []
    def prism(x0, x1, y0, y1, z0, z1): FP.hull_loft(V, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    prism(X0 - .13, X1 + .13, YF - .13, YB + .13, 0., WTOP)
    prism(DOOR_X - .75, DOOR_X + .75, YF - .87, YF - .13, 0., PL / 2 - .02); prism(DOOR_X - .62, DOOR_X + .62, YF - .53, YF - .13, 0., PL - .02)
    prism(-2.75, -1.35, YF - .85, YF - .13, 0., .9)                    # the two jars
    prism(-1.3, -.8, YF - .62, YF - .13, 0., .45)                      # the pot
    return V, F


def build(P):
    R = random.Random('H24'); Q.PL = PL; Q.FOOT_TOP = FOOT
    VR.configure(**ROOF)
    walls(P, R)
    def cell(kind, side, x, k, r):         # H3: dark tiles, moss on the lower courses
        patch = math.sin(x * 1.5 + side * .8) * math.sin(k * .8 + x * .6 + side) + .5 * math.sin(x * 3.6 + k * 1.2)
        return (2 if patch > .5 + r * .45 or (k < 2 and r < .35) else 3 if r > .9 else 1 if r < .33 else 0) + (4 if kind == 'roll' else 0)
    with xf(T(CX, CY, 0.)): QR.build(P, R, cell=cell)
    front(P, R); H4.lighten(P)
    socket('Socket_Door', (DOOR_X, YF - .15, PL), rot=(0, 0, math.pi))
    S['collision_mesh'] = collision(); S['prop'] = dict(kind='qxh24')
    __import__('vl_house').occluded_uvw()


NOTE = ('青溪村 H24 路東2（工作包 2026-12-01 A 批）：7 × 5 m 地塊，一層，屋脊順長邊，正面朝路。H3 背面（43 m）：兩扇並排深木格窗、上方一道小瓦簷（木斜撐）（照做）。'
        'E1 側面（33 m）：門口掛玉米、門前石階（照做：兩級石階、門右一長串玉米）。A2 遠景同型小屋：格窗、木門、橫桿掛辣椒草藥、牆腳陶甕。E3 被前景屋頂擋住。'
        '其餘照三視圖 cand-2：窗在左、門居中、橫桿一串辣椒三束草藥、左角兩個大陶甕與一盆花、門右牆腳幾塊散石，山牆素面。屋頂接合同 H08（qx_roof.py），瓦用 QX2_RoofTiles。碰撞：屋體、兩級石階、陶甕、花盆。')


def register(ASSETS):
    common = {k: v for k, v in ASSETS['H04_TreeYard'].items() if k not in ('zh', 'ver', 'palette', 'build', 'limit', 'box', 'ref', 'reference', 'slot_xy', 'rot_z_deg', 'note')}
    common.update(kind='qxh24', method=common['method'].replace('qx_h04.py on', 'qx_h24.py on qx_h21.py, qx_h02.py, qx_h05.py, qx_h04.py,'))
    ASSETS['H24_RoadEast2'] = dict(common, ver='v002', zh='青溪民居 H24 路東2', palette=H5.palette, build=build, limit=(7., 5., 6.), box=((-3.5, -2.5, 0.), (3.5, 2.5, 6.)),
                                   ref='H24/H24-cand-2', reference='art/references/H24/ (AI three-view, Codex image_gen; proportions from the work pack)',
                                   slot_xy=(5.8, -67.18), rot_z_deg=-83.64, note=NOTE)


def qx_checks(aid, check, cfg):
    from vl_checks import _bvh
    body = _bvh([o for g, o in S['lods'][0].items() if not g.startswith('Detail_')])
    down = lambda x, y, z=12.: (lambda h: round(h[0].z, 3) if h else None)(body((x, y, z), (0, 0, -1)))
    hit = lambda p, d, ax: (lambda h: round(h[0][ax], 3) if h else None)(body(p, d))
    ridge = [down(x, CY) for x in (X0 + .4, CX + .3, X1 - .4)]
    check('ridge_along_front', all(ridge) and max(ridge) - min(ridge) < .15 and min(ridge) > 4.2, {'ridge_top_m': ridge})
    ee = hit((2.2, 12., ROOF['z0'] + ROOF['lift_eave']), (0, -1, 0), 1)
    check('back_eave_overhang_about_1m', ee is not None and .9 < ee - YB < 1.12, {'back_eave_y_m': ee, 'back_wall_y_m': YB})
    d = hit((DOOR_X, -12., PL + 1.), (0, 1, 0), 1); check('front_door', d is not None and abs(d - YF) < .2, {'door_y_m': d})
    st = [down(DOOR_X, YF - y, 1.) for y in (.33, .67)]
    check('two_steps_to_door', st[0] is not None and st[1] is not None and st[0] - st[1] > .08, {'step_tops_m': st})
    bw = [hit((x, 12., 1.5), (0, -1, 0), 1) for x in (-.75, .75)]
    check('two_back_windows', all(v is not None and abs(v - YB) < .2 for v in bw), {'back_window_y_m': bw})
    holes = [(round(x, 2), round(y, 2)) for x in [X0 + .1 + (X1 - X0 - .2) * i / 24 for i in range(25)] for y in [YF + (YB - YF) * j / 14 for j in range(15)] if (down(x, y) or 0) < 2.6]
    check('no_holes_in_roof', not holes, {'low_points': holes[:10]})
    return {'ridge_m': ridge}
