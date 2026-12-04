"""H16, village north 1 (work pack 2026-12-01 B-150h, batch B). Lot 8 x 6 m at (-1.61, 50.49), front -Y (towards the north road, east).

N1 sees it near (17 m, nothing in between on the placement plan), cut by the right edge of the picture: thick mossy tiles, lime plaster
over a rubble foot, and off the front's north corner (local +x) a low stake-and-rail fence round a stack of round firewood, a big bamboo
basket, white flowers at the fence foot. The rest is the pack's text ("a simple one-storey house") and the chosen three-view.
Roof joinery qx_roof.py; parts and materials qx_house.py, qx_h04.py, qx_h05.py; walls as qx_h25.py.
"""
import math, random
from mathutils import Vector
from ti_core import S, box, mesh, socket, xf, T, RZ, cyl
from cr_parts import rbox
import fr_parts as FP
import vl_roof as RF
import vh_roof as VR
import vh_wood as vw
import qx_roof as QR
import qx_rubble as QB
import qx_house as Q
import qx_h04 as H4
import qx_h05 as H5
from vh_court import along, slab, clay_jar, bamboo_tray, bamboo_basket

WT = .3
X0, X1, YF, YB = -3.1, 2.9, -1.5, 1.5             # outer faces
CX, CY, PL, WTOP = -.1, 0., .3, 2.95
FOOT = .62
ROOF = dict(z0=2.75, rise=1.5, depth_front=2.55, depth_back=2.55, xh=3.33, lift_eave=.06, lift_end=.02)
DOOR_X, DOOR_W, DOOR_H = -.35, .95, 2.15
WIN_X, WIN_X2 = -1.95, 1.05
FX0, FX1, FY = 1.75, 3.75, -2.74       # firewood pen: x span, outer fence line


def under(x, y): return VR.z(x - CX, min(1., abs(y - CY) / ROOF['depth_front'])) + RF.UNDER_TOP - RF.UNDER_T


SPEC = {
    'Front': ((CX, YF), 0., X1 - X0, [(DOOR_X - CX, DOOR_W, PL, DOOR_H, 'door'), (WIN_X - CX, 1.15, 1.05, 2.05, 'window'), (WIN_X2 - CX, 1.0, 1.1, 2.05, 'window')], 1),
    'Back': ((CX, YB), math.pi, X1 - X0, [(CX - .35, 1.0, 1.15, 2.0, 'window')], 1),
    'East': ((X1, CY), math.pi / 2, YB - YF - 2 * WT - .02, [(0., .7, 1.25, 2.0, 'window')], 0),
    'West': ((X0, CY), -math.pi / 2, YB - YF - 2 * WT - .02, [(.1, .7, 1.25, 2.0, 'window')], 0),
}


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
    k = 0
    for cx, cy, sx, sy in ((X0, YF, -1, -1), (X1, YF, 1, -1), (X0, YB, -1, 1), (X1, YB, 1, 1)):
        z = 0.; top = R.uniform(.7, 1.1); turn = R.randrange(2)
        while z < top:
            h = R.uniform(.2, .3); a, b = R.uniform(.36, .52), R.uniform(.24, .32)
            lx, ly = (a, b) if turn else (b, a); o = Q.foot_proud(z + h / 2) + R.uniform(.02, .035) if z < FOOT - .05 else R.uniform(.014, .02)
            H4.corner_stone((cx + sx * (o - lx / 2), cy + sy * (o - ly / 2), z + h / 2), (lx, ly, h + .004), R.choice(P['wall_stone']), random.Random(1350 + k))
            k += 1; z += h; turn = 1 - turn
    for nm, p0, p1, mat, t in (('Eave_Infill_Front', (X0 + .06, YF), (X1 - .06, YF), 'timber', .1), ('Eave_Infill_Back', (X1 - .06, YB), (X0 + .06, YB), 'timber', .1),
                               ('Gable_East', (X1, YF), (X1, YB), 'plaster', .16), ('Gable_West', (X0, YB), (X0, YF), 'plaster', .16)):
        Q.infill(P, nm, p0, p1, WTOP + (.0098 if mat == 'plaster' else 0.), P[mat], n=24, t=t, top=under)
    for x, sx in ((X0, -1), (X1, 1)):
        for y in (CY, CY - .85, CY + .85):
            box('Purlin_End', (x + sx * .09, y, under(x, y) - .2), (.3, .17, .19), P['timber'], bevel=.014, seg=2, group='Wood', grain='x')
        RF.sweep_box('Gable_Rake', [(x + sx * .06, y, under(x, y) - .001) for y in [YF + (YB - YF) * j / 16 for j in range(17)]], .16, .14, P['timber'], group='Wood', grain='y')


def pen(P, R):
    """N1: a low fence of split stakes and two rails, round the firewood stacked against the front wall at the north corner, open to the house;
    the stack is capped with a few weathered boards (cand-2) and white wildflowers grow along the fence foot (N1)."""
    pts = [(FX0, YF - .05), (FX0, FY), (FX1, FY), (FX1, YF + .3)]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        L = math.hypot(bx - ax, by - ay); n = max(2, int(L / .36))
        for i in range(n + (1 if (bx, by) == pts[-1] else 0)):
            t = i / n; x, y = ax + (bx - ax) * t, ay + (by - ay) * t; h = R.uniform(.66, .84)
            along('Fence_Stake', (x, y, 0.), (x + R.uniform(-.025, .025), y + R.uniform(-.02, .02), h), R.uniform(.026, .036), P['timber'], verts=6, group='Wood', grain='z')
        for z in (.3, .6):
            along('Fence_Rail', (ax, ay, z + R.uniform(-.02, .02)), (bx, by, z + R.uniform(-.02, .02)), .024, P['pole'], verts=6, group='Main', grain='x')
    lr = .075; top = 0.
    with xf(T((FX0 + FX1) / 2 + .1, YF - .48, 0.)):     # the stack, round logs end-on to the yard (N1)
        for row in range(6):
            n = 11 - (row // 2)
            for i in range(n):
                x = -n * lr + lr + i * 2 * lr + (lr if row % 2 else 0.) + R.uniform(-.012, .012); z = lr + row * lr * 1.72
                cyl('Log', (x, R.uniform(-.04, .04), z), lr * R.uniform(.82, 1.08), R.uniform(.6, .72), P['firewood'], axis='y', verts=10, bevel=.006, grain='y', group='Wood', detail=1 if row > 2 else 0)
                top = max(top, z + lr * 1.08)
        for j, (x, w, d, dy, tl) in enumerate(((-.66, .3, .78, .02, 4), (-.3, .26, .7, -.05, -6), (.1, .32, .8, .03, 3), (.5, .24, .62, -.06, -8))):   # a few odd weathered boards laid loose over the top, gaps between
            box('Stack_Board', (x + R.uniform(-.02, .02), dy, top + .03 + j % 2 * .025), (w, d, .03), P['timber'], bevel=.008, seg=1, group='Wood', grain='y', rot=(math.radians(-9 + R.uniform(-3, 3)), math.radians(tl), math.radians(R.uniform(-9, 9))))
        rbox('Stack_Stone', (-.32, .08, top + .1), (.17, .13, .09), P['stone'][0], r=.035, amp=.01, freq=4., seed=161, div=.05, group='Stone')
    bamboo_basket(P, 'Pen_Basket', (FX1 - .3, FY + .3, 0.), s=1.2)
    for i, x in enumerate((FX0 - .1, FX0 + .3, FX0 + .75, FX0 + 1.2, FX1 - .6, FX1 - .2)):      # wildflowers at the fence foot, inside the lot edge
        y = FY - .13 + R.uniform(-.02, .02)
        FP.grass_tuft('Fence_Flower_Leaf', (x, y, 0.), R.randint(14, 20), R.uniform(.22, .34), P['grass'], R, lean=.4, detail=1, spread=.07)
        H5.blooms(P, R, f'Fence_Flowers_{i}', (x, y, -.12), .48, n=14)


def front(P, R):
    rbox('Door_Step', (DOOR_X, YF - .33, PL / 4), (1.15, .46, PL / 2), P['stone'][0], r=.02, amp=.004, freq=3., hew=1, chips=1, seed=330, div=.25, flat='zZ', group='Stone')
    for i, (x, s) in enumerate(((-2.75, .9), (-1.25, 1.0))): H4.potted(P, R, f'Pot_{i}', (x, YF - .38, 0.), s)
    H5.blooms(P, R, 'Pot_1_Flowers', (-1.25, YF - .38, 0.), 1.)
    clay_jar(P, 'Front_Jar', (.45, YF - .4, 0.), .62, lid=True, seed=2.2)
    bamboo_basket(P, 'Back_Basket', (-1.6, YB + .42, 0.), s=1.)
    with xf(T(-.4, YB + .1, .5) @ RZ(math.pi)): bamboo_tray(P, (0., 0., 0.), R=.38, tilt=math.radians(80))
    zb = 2.2
    cyl('Peg', (WIN_X - .78, YF - .07, zb), .018, .16, P['timber'], axis='y', verts=8, group='Wood')
    H4.corn_bunch(P, (WIN_X - .78, YF - .16, zb - .02), R, n=4)
    for _ in range(46):
        x, y = R.choice(((X1 + .24, R.uniform(YF, YB)), (X0 - .24, R.uniform(YF, YB)), (R.uniform(X0, X1), YB + .22), (R.uniform(X0, FX0 - .1), YF - .2), (R.uniform(FX0, FX1), FY - .16), (FX1 + .12, R.uniform(FY, YF))))
        FP.grass_tuft('Base_Weed', (x, y, 0.), R.randint(4, 8), R.uniform(.12, .3), P['grass'] if R.random() < .7 else P['dry'], R, lean=.3, detail=1, spread=.025)


def collision():
    V, F = [], []
    def prism(x0, x1, y0, y1, z0, z1): FP.hull_loft(V, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    prism(X0 - .13, X1 + .13, YF - .13, YB + .13, 0., WTOP)
    prism(DOOR_X - .6, DOOR_X + .6, YF - .58, YF - .13, 0., PL / 2)
    prism(FX0 - .06, FX1 + .06, FY - .06, YF - .13, 0., 1.)            # the pen with the stack inside
    prism(-3.1, -.95, YF - .62, YF - .13, 0., .45); prism(.15, .8, YF - .72, YF - .13, 0., .55)
    prism(-2.0, -1.2, YB + .13, YB + .7, 0., .5); prism(-.85, .05, YB + .13, YB + .35, 0., .9)
    return V, F


def palette():
    P = H5.palette()
    P['firewood'] = vw.firewood('QX_Firewood_Aged', bark=((.045, .034, .024), (.1, .078, .054)), split=((.11, .072, .04), (.25, .17, .095)), heart=(.17, .095, .045))
    return P


def build(P):
    R = random.Random('H16'); Q.PL = PL; Q.FOOT_TOP = FOOT
    VR.configure(**ROOF)
    walls(P, R)
    def cell(kind, side, x, k, r):         # N1: heavy moss
        patch = math.sin(x * 1.5 + side * .7) * math.sin(k * .7 + x * .5 + side) + .5 * math.sin(x * 3.7 + k * 1.4)
        return (2 if patch > .25 + r * .45 or (k < 3 and r < .4) else 3 if r > .9 else 1 if r < .3 else 0) + (4 if kind == 'roll' else 0)
    with xf(T(CX, CY, 0.)): QR.build(P, R, cell=cell)
    pen(P, R); front(P, R); H4.lighten(P)
    socket('Socket_Door', (DOOR_X, YF - .15, PL), rot=(0, 0, math.pi))
    S['collision_mesh'] = collision(); S['prop'] = dict(kind='qxh16')
    __import__('vl_house').occluded_uvw()


NOTE = ('青溪村 H16 村北1（工作包 2026-12-01 B 批）：8 × 6 m 地塊，一層，屋脊順長邊，正面朝北路。N1 近景只露屋角：瓦上苔厚、石灰牆、亂石牆基、北端屋角外矮木籬笆圍圓木柴堆、大竹簍、白色小花（照做）；'
        '其餘照工作包「簡單一層屋」與三視圖：單扇木門、兩扇格窗、門口踏石、盆花陶罐。屋頂接合同 H08（qx_roof.py），瓦用 QX2_RoofTiles。碰撞：屋體、踏石、籬笆柴堆、盆罐、竹器。')


def register(ASSETS):
    common = {k: v for k, v in ASSETS['H04_TreeYard'].items() if k not in ('zh', 'ver', 'palette', 'build', 'limit', 'box', 'ref', 'reference', 'slot_xy', 'rot_z_deg', 'note')}
    common.update(kind='qxh16', method=common['method'].replace('qx_h04.py on', 'qx_h16.py on qx_h25.py, qx_h05.py, qx_h04.py,'))
    ASSETS['H16_NorthRoad1'] = dict(common, ver='v001', zh='青溪民居 H16 村北1', palette=palette, build=build, limit=(8., 6., 6.), box=((-4., -3., 0.), (4., 3., 6.)),
                                    ref='H16/H16-cand-1', reference='art/references/H16/ (AI three-view, Codex image_gen; proportions from the work pack)',
                                    slot_xy=(-1.61, 50.49), rot_z_deg=93.83, note=NOTE)


def qx_checks(aid, check, cfg):
    from vl_checks import _bvh
    body = _bvh([o for g, o in S['lods'][0].items() if not g.startswith('Detail_')])
    down = lambda x, y, z=12.: (lambda h: round(h[0].z, 3) if h else None)(body((x, y, z), (0, 0, -1)))
    hit = lambda p, d, ax: (lambda h: round(h[0][ax], 3) if h else None)(body(p, d))
    ridge = [down(x, CY) for x in (X0 + .4, CX + .3, X1 - .4)]
    check('ridge_along_front', all(ridge) and max(ridge) - min(ridge) < .15 and min(ridge) > 4.2, {'ridge_top_m': ridge})
    ee = hit((-2., 12., ROOF['z0'] + ROOF['lift_eave']), (0, -1, 0), 1)
    check('back_eave_overhang_about_1m', ee is not None and .9 < ee - YB < 1.12, {'back_eave_y_m': ee, 'back_wall_y_m': YB})
    d = hit((DOOR_X + .2, -12., PL + .7), (0, 1, 0), 1); check('front_door', d is not None and abs(d - YF) < .2, {'door_y_m': d})
    holes = [(round(x, 2), round(y, 2)) for x in [X0 + .1 + (X1 - X0 - .2) * i / 24 for i in range(25)] for y in [YF + (YB - YF) * j / 14 for j in range(15)] if (down(x, y) or 0) < 2.5]
    check('no_holes_in_roof', not holes, {'low_points': holes[:10]})
    return {'ridge_m': ridge}
