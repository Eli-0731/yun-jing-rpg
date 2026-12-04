"""H17, village north 2 (work pack 2026-12-01 B-150h, batch B). Lot 9 x 6 m at (12.48, 46.5), front -Y (west, towards the lane), two storeys.

N1 (14-21 m, nothing in between on the placement plan) sees its north gable (local -x) as the tall wall at the picture's left edge: lime
plaster peeling over stone, a high rubble foot, a lattice window under a small tiled hood, a woody climber up the wall, deep eaves on
timber brackets. The pack's text says "two storeys, distant"; the rest is the chosen three-view: a door between two windows below, three
small windows above, a timber floor band all round, a small tiled hood over the door, a climber up the front's west corner (cand-2).
Roof joinery qx_roof.py; parts and materials qx_house.py, qx_h04.py, qx_h05.py, qx_h16.py; climber and hoods as qx_h02.py.
"""
import math, random
from mathutils import Vector
from ti_core import S, box, mesh, socket, xf, T, RZ, cyl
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
import qx_h16 as H16
from vh_court import along, slab, clay_jar, bamboo_tray, bamboo_basket

WT = .3
X0, X1, YF, YB = -3.75, 3.75, -1.85, 1.85          # outer faces
CX, CY, PL, WTOP = 0., 0., .3, 5.55
FOOT = .95                                         # N1: a high rubble foot
FLOOR = 2.95                                       # the upper floor's beam line
ROOF = dict(z0=5.35, rise=1.75, depth_front=2.85, depth_back=2.85, xh=4.1, lift_eave=.06, lift_end=.02)
DOOR_X, DOOR_W, DOOR_H = 0., .95, 2.15
UP_S, UP_H = 3.8, 4.65                              # upper windows' sill and head


def under(x, y): return VR.z(x - CX, min(1., abs(y - CY) / ROOF['depth_front'])) + RF.UNDER_TOP - RF.UNDER_T


SPEC = {
    'Front': ((CX, YF), 0., X1 - X0, [(DOOR_X, DOOR_W, PL, DOOR_H, 'door'), (-2.15, 1.15, 1.1, 2.1, 'window'), (2.15, 1.15, 1.1, 2.1, 'window'),
                                       (-2.3, .9, UP_S, UP_H, 'window'), (0., .9, UP_S, UP_H, 'window'), (2.3, .9, UP_S, UP_H, 'window')], 1),
    'Back': ((CX, YB), math.pi, X1 - X0, [(-1.3, .95, 1.2, 2.05, 'window'), (-1.6, .8, UP_S + .05, UP_H - .05, 'window'), (1.6, .8, UP_S + .05, UP_H - .05, 'window')], 1),
    'East': ((X1, CY), math.pi / 2, YB - YF - 2 * WT - .02, [(0., .75, 1.25, 2.05, 'window'), (0., .7, UP_S, UP_H - .05, 'window')], 0),
    'West': ((X0, CY), -math.pi / 2, YB - YF - 2 * WT - .02, [(.25, .75, 1.25, 2.05, 'window'), (.25, .7, UP_S, UP_H - .05, 'window')], 0),
}


def walls(P, R):
    box('House_Core', (CX, CY, PL / 2 - .02), (X1 - X0 - .06, YB - YF - .06, PL - .04), P['mortar'], bevel=0., uvw=.12)
    for name, (c, ang, L, ops, lng) in SPEC.items():
        full = YB - YF if not lng else L
        with xf(T(c[0], c[1], 0.) @ RZ(ang)):
            slab(f'Wall_{name}', full - .004 if not lng else L - .02, ops, PL - .02, WTOP - (.14 if lng else 0.), 0., WT, P['plaster'], P['plaster_in'])
            box(f'Wall_Plate_{name}', (0., .1 if lng else .17, WTOP - .07), (L + (.14 if lng else -.2), .26, .14), P['timber'], bevel=.012, seg=2, group='Wood', grain='x')
            if True:                # the floor beam shows as a timber band all round (cand-2)
                box(f'Floor_Band_{name}', (0., -.035, FLOOR), (full - .12, .1, .17), P['timber'], bevel=.012, seg=2, group='Wood', grain='x')
                for x in (-full / 2 + .5, 0., full / 2 - .5) if lng else (0.,):
                    if not any(abs(x - o[0]) < o[1] / 2 + .15 and o[2] < FLOOR < o[3] for o in ops):
                        box('Joist_End', (x, -.07, FLOOR + .02), (.13, .12, .13), P['timber'], bevel=.012, seg=2, group='Wood', grain='y')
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
                if kind == 'window': Q.lattice_window(P, R, f'Window_{name}_{cx:+.1f}_{sill:.0f}', cx, sill, w, hd - sill)
                else:
                    box(f'Lintel_{name}', (cx, -.03, hd + .06), (w + .34, .16, .16), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
                    Q.door1(P, R, cx, w, hd)
            if name == 'Front':     # cand-2: a small tiled hood over the door, a climber up the front's west corner (N1's wall carries one too)
                H2.hood(P, R, 'Door', DOOR_X, DOOR_H, W=1.7, dep=.6)
                with xf(T(X0 - CX + 2.55, 0., 0.)):
                    H2.vine(P, R, 'Front', [(-2.3, .03), (-2.15, .9), (-2.35, 1.7), (-2.1, 2.6), (-2.3, 3.4), (-2.05, 4.3), (-2.25, 5.0)],
                            [(2, [(-1.85, 1.9), (-1.6, 2.1)]), (4, [(-1.8, 3.6)]), (5, [(-1.7, 4.6), (-1.4, 4.85)]), (6, [(-2.0, 5.3), (-1.5, 5.35)])])
            if not lng:             # N1: the gable windows sit under small tiled hoods
                for cx, w, sill, hd, kind in ops: H2.hood(P, R, f'{name}_{sill:.0f}', cx, hd, W=w + .5, dep=.42)
            if name == 'West':      # N1: a woody climber up the north gable
                H2.vine(P, R, 'West', [(-1.45, .03), (-1.3, .8), (-1.5, 1.5), (-1.2, 2.3), (-1.35, 3.0), (-1.05, 3.8), (-1.2, 4.6), (-.8, 5.2)],
                        [(2, [(-1.0, 1.7), (-.6, 1.95)]), (3, [(-1.6, 2.6)]), (4, [(-.7, 3.2), (-.45, 3.45)]), (6, [(-1.55, 4.9)]), (7, [(-.35, 5.3), (.1, 5.35)])])
                H2.vine(P, R, 'West_B', [(1.5, .03), (1.35, .7), (1.55, 1.4), (1.3, 2.1), (1.5, 2.7)], [(2, [(1.1, 1.6), (.95, 1.75)]), (3, [(1.6, 2.2)]), (4, [(1.05, 2.95)])])
    k = 0
    for cx, cy, sx, sy in ((X0, YF, -1, -1), (X1, YF, 1, -1), (X0, YB, -1, 1), (X1, YB, 1, 1)):
        z = 0.; top = R.uniform(1.1, 1.5); turn = R.randrange(2)
        while z < top:
            h = R.uniform(.2, .3); a, b = R.uniform(.36, .52), R.uniform(.24, .32)
            lx, ly = (a, b) if turn else (b, a); o = Q.foot_proud(z + h / 2) + R.uniform(.02, .035) if z < FOOT - .05 else R.uniform(.014, .02)
            H4.corner_stone((cx + sx * (o - lx / 2), cy + sy * (o - ly / 2), z + h / 2), (lx, ly, h + .004), R.choice(P['wall_stone']), random.Random(1750 + k))
            k += 1; z += h; turn = 1 - turn
    for nm, p0, p1, mat, t in (('Eave_Infill_Front', (X0 + .06, YF), (X1 - .06, YF), 'timber', .1), ('Eave_Infill_Back', (X1 - .06, YB), (X0 + .06, YB), 'timber', .1),
                               ('Gable_East', (X1, YF), (X1, YB), 'plaster', .16), ('Gable_West', (X0, YB), (X0, YF), 'plaster', .16)):
        Q.infill(P, nm, p0, p1, WTOP + (.0098 if mat == 'plaster' else 0.), P[mat], n=24, t=t, top=under)
    for x, sx in ((X0, -1), (X1, 1)):
        for y in (CY, CY - 1., CY + 1.):
            box('Purlin_End', (x + sx * .09, y, under(x, y) - .2), (.3, .17, .19), P['timber'], bevel=.014, seg=2, group='Wood', grain='x')
        RF.sweep_box('Gable_Rake', [(x + sx * .06, y, under(x, y) - .001) for y in [YF + (YB - YF) * j / 16 for j in range(17)]], .16, .14, P['timber'], group='Wood', grain='y')


def props(P, R):
    rbox('Door_Step', (DOOR_X, YF - .33, PL / 4), (1.2, .46, PL / 2), P['stone'][0], r=.02, amp=.004, freq=3., hew=1, chips=1, seed=1730, div=.25, flat='zZ', group='Stone')
    for i, (x, s) in enumerate(((-3.3, .95), (-1.05, .9))): H4.potted(P, R, f'Pot_{i}', (x, YF - .38, 0.), s)
    H5.blooms(P, R, 'Pot_0_Flowers', (-3.3, YF - .38, 0.), 1.)
    clay_jar(P, 'Front_Jar', (1.0, YF - .42, 0.), .66, lid=True, seed=3.1)
    bamboo_basket(P, 'Front_Basket', (3.25, YF - .42, 0.), s=1.15)
    zb = FLOOR - .14                  # chillies and corn hung on pegs under the floor band
    cyl('Peg', (-1.3, YF - .07, zb), .018, .16, P['timber'], axis='y', verts=8, group='Wood')
    H4.corn_bunch(P, (-1.3, YF - .16, zb - .02), R, n=4)
    H4.chilli_string(P, (1.3, YF - .16, zb), 1.0, R)
    cyl('Peg', (1.3, YF - .07, zb + .02), .018, .16, P['timber'], axis='y', verts=8, group='Wood')
    with xf(T(1.2, YB + .1, .55) @ RZ(math.pi)): bamboo_tray(P, (0., 0., 0.), R=.42, tilt=math.radians(80))
    bamboo_basket(P, 'Back_Basket', (-.2, YB + .42, 0.), s=1.)
    lr = .07                          # a short firewood stack along the east gable
    with xf(T(X1 + .36, .2, 0.) @ RZ(math.pi / 2)):
        for row in range(5):
            n = 9 - (row // 2)
            for i in range(n):
                x = -n * lr + lr + i * 2 * lr + (lr if row % 2 else 0.) + R.uniform(-.012, .012); z = lr + row * lr * 1.72
                cyl('Log', (x, R.uniform(-.04, .04), z), lr * R.uniform(.82, 1.08), R.uniform(.52, .62), P['firewood'], axis='y', verts=10, bevel=.006, grain='y', group='Wood', detail=1 if row > 2 else 0)
    for _ in range(60):
        x, y = R.choice(((X1 + .24, R.uniform(YF, -.6)), (X1 + .24, R.uniform(1.0, YB)), (X0 - .24, R.uniform(YF, YB)), (R.uniform(X0, X1), YB + .22), (R.uniform(X0, X1), YF - .2)))
        if abs(x - DOOR_X) < .75 and y < YF: continue
        FP.grass_tuft('Base_Weed', (x, y, 0.), R.randint(4, 8), R.uniform(.12, .32), P['grass'] if R.random() < .7 else P['dry'], R, lean=.3, detail=1, spread=.025)
    for i, y in enumerate((-1.2, -.3, .9)):         # N1: white flowers at the foot of the north gable
        FP.grass_tuft('Gable_Flower_Leaf', (X0 - .3, y, 0.), R.randint(12, 18), R.uniform(.22, .34), P['grass'], R, lean=.4, detail=1, spread=.07)
        H5.blooms(P, R, f'Gable_Flowers_{i}', (X0 - .3, y, -.12), .48, n=14)


def collision():
    V, F = [], []
    def prism(x0, x1, y0, y1, z0, z1): FP.hull_loft(V, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    prism(X0 - .13, X1 + .13, YF - .13, YB + .13, 0., WTOP)
    prism(DOOR_X - .62, DOOR_X + .62, YF - .58, YF - .13, 0., PL / 2)
    prism(-3.7, -2.85, YF - .62, YF - .13, 0., .45); prism(-1.45, -.65, YF - .62, YF - .13, 0., .45)
    prism(.62, 1.4, YF - .8, YF - .13, 0., .6); prism(2.9, 3.6, YF - .8, YF - .13, 0., .6)
    prism(X1 + .13, X1 + .75, -.5, .9, 0., .75)
    prism(-.6, .2, YB + .13, YB + .75, 0., .5); prism(.7, 1.7, YB + .13, YB + .35, 0., 1.)
    return V, F


def palette():
    return H16.palette()


def build(P):
    R = random.Random('H17'); Q.PL = PL; Q.FOOT_TOP = FOOT
    VR.configure(**ROOF)
    walls(P, R)
    def cell(kind, side, x, k, r):         # N1: mossy, a little less than H16
        patch = math.sin(x * 1.3 + side * .9) * math.sin(k * .6 + x * .4 + side) + .5 * math.sin(x * 3.1 + k * 1.2)
        return (2 if patch > .45 + r * .45 or (k < 2 and r < .35) else 3 if r > .9 else 1 if r < .3 else 0) + (4 if kind == 'roll' else 0)
    with xf(T(CX, CY, 0.)): QR.build(P, R, cell=cell)
    props(P, R); H4.lighten(P)
    socket('Socket_Door', (DOOR_X, YF - .15, PL), rot=(0, 0, math.pi))
    S['collision_mesh'] = collision(); S['prop'] = dict(kind='qxh17')
    __import__('vl_house').occluded_uvw()


NOTE = ('青溪村 H17 村北2（工作包 2026-12-01 B 批）：9 × 6 m 地塊，兩層，屋脊順長邊，正面朝西邊巷子。N1 看到北山牆（畫面左緣高牆）：剝落石灰牆、高亂石牆基、帶小瓦簷的格窗、爬藤、出簷木托（照做）；'
        '其餘照工作包「兩層，遠景」與三視圖：一樓單門兩窗、二樓三扇小窗、兩層之間一道木樑線、門上小瓦簷、正面西角爬藤、門口踏石、盆花陶罐竹簍、樑下玉米辣椒、東山牆柴堆。屋頂接合同 H08（qx_roof.py），瓦用 QX2_RoofTiles。碰撞：屋體、踏石、盆罐、柴堆、竹器。')


def register(ASSETS):
    common = {k: v for k, v in ASSETS['H04_TreeYard'].items() if k not in ('zh', 'ver', 'palette', 'build', 'limit', 'box', 'ref', 'reference', 'slot_xy', 'rot_z_deg', 'note')}
    common.update(kind='qxh17', method=common['method'].replace('qx_h04.py on', 'qx_h17.py on qx_h16.py, qx_h02.py, qx_h05.py, qx_h04.py,'))
    ASSETS['H17_NorthRoad2'] = dict(common, ver='v001', zh='青溪民居 H17 村北2', palette=palette, build=build, limit=(9., 6., 8.), box=((-4.5, -3., 0.), (4.5, 3., 8.)),
                                    ref='H17/H17-cand-2', reference='art/references/H17/ (AI three-view, Codex image_gen; proportions from the work pack)',
                                    slot_xy=(12.48, 46.5), rot_z_deg=-86.17, note=NOTE)


def qx_checks(aid, check, cfg):
    from vl_checks import _bvh
    body = _bvh([o for g, o in S['lods'][0].items() if not g.startswith('Detail_')])
    down = lambda x, y, z=12.: (lambda h: round(h[0].z, 3) if h else None)(body((x, y, z), (0, 0, -1)))
    hit = lambda p, d, ax: (lambda h: round(h[0][ax], 3) if h else None)(body(p, d))
    ridge = [down(x, CY) for x in (X0 + .4, CX + .3, X1 - .4)]
    check('ridge_along_front', all(ridge) and max(ridge) - min(ridge) < .15 and min(ridge) > 6.6, {'ridge_top_m': ridge})
    ee = hit((-2., 12., ROOF['z0'] + ROOF['lift_eave']), (0, -1, 0), 1)
    check('back_eave_overhang_about_1m', ee is not None and .9 < ee - YB < 1.12, {'back_eave_y_m': ee, 'back_wall_y_m': YB})
    d = hit((DOOR_X + .2, -12., PL + .7), (0, 1, 0), 1); check('front_door', d is not None and abs(d - YF) < .2, {'door_y_m': d})
    hz = down(DOOR_X, YF - .3, 4.); check('door_hood_over_door', hz is not None and DOOR_H + .2 < hz < DOOR_H + .75, {'door_hood_top_m': hz})
    u = hit((0., -12., (UP_S + UP_H) / 2), (0, 1, 0), 1); check('upper_window_on_second_floor', u is not None and abs(u - YF) < .25, {'upper_window_y_m': u})
    holes = [(round(x, 2), round(y, 2)) for x in [X0 + .1 + (X1 - X0 - .2) * i / 24 for i in range(25)] for y in [YF + (YB - YF) * j / 14 for j in range(15)] if (down(x, y) or 0) < 5.]
    check('no_holes_in_roof', not holes, {'low_points': holes[:10]})
    return {'ridge_m': ridge}
