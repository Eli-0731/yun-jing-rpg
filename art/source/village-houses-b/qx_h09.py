"""H09, lane 2 (work pack 2026-12-01 B-150h, batch A). Lot 7 x 5 m at (32.85, -34.38), front -Y (towards the lane, south-west).

H1 sees it close (29 m, nothing in between on the placement plan): a lime-plastered one-storey house, ridge along the wall in view, a lattice
window with a row of corn on a pole left of it and a long chilli string right of it, a plank door to the right, and along the wall under
the window a low dry-stone planter with a jar, small baskets, a round sieve leant on it, herbs and grass. On the plan H1 looks at the east
gable; the picture shows a long wall with the door, which the pack's text calls the front ("白牆一層屋、窗旁掛玉米辣椒、單扇木門、門口竹篩"),
so that wall is built as the front, as with H19. T2 (back, 56 m): a long mossy roof. The rest by the chosen three-view, H09-cand-2.
Roof joinery qx_roof.py; parts and materials qx_house.py, qx_h04.py, qx_h05.py; walls as qx_h02.py (same lot size).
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
from vh_court import along, slab, clay_jar, bamboo_tray, bamboo_basket

WT = .3
X0, X1, YF, YB = -2.75, 2.75, -1.45, 1.45          # outer faces
CX, CY, PL, WTOP = 0., 0., .3, 2.8
FOOT = .6
ROOF = dict(z0=2.6, rise=1.5, depth_front=2.43, depth_back=2.43, xh=3.05, lift_eave=.06, lift_end=.02)
DOOR_X, DOOR_W, DOOR_H = 1.35, .95, 2.15
WIN_X = -1.05
BX0, BX1, BY, BH = -2.62, .3, YF - .6, .44         # the planter under the window: x span, outer face line, height


def under(x, y): return VR.z(x - CX, min(1., abs(y - CY) / ROOF['depth_front'])) + RF.UNDER_TOP - RF.UNDER_T


# (centre, angle, length, openings (local cx, w, sill, head, kind), eave wall); local +y into the house
SPEC = {
    'Front': ((CX, YF), 0., X1 - X0, [(DOOR_X, DOOR_W, PL, DOOR_H, 'door'), (WIN_X, 1.2, 1.1, 2.05, 'window')], 1),
    'Back': ((CX, YB), math.pi, X1 - X0, [(-1.2, .85, 1.2, 2.0, 'window'), (1.2, .85, 1.2, 2.0, 'window')], 1),
    'East': ((X1, CY), math.pi / 2, YB - YF - 2 * WT - .02, [(0., .7, 1.25, 2.0, 'window')], 0),
    'West': ((X0, CY), -math.pi / 2, YB - YF - 2 * WT - .02, [(0., .7, 1.25, 2.0, 'window')], 0),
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
            H4.corner_stone((cx + sx * (o - lx / 2), cy + sy * (o - ly / 2), z + h / 2), (lx, ly, h + .004), R.choice(P['wall_stone']), random.Random(1900 + k))
            k += 1; z += h; turn = 1 - turn
    for nm, p0, p1, mat, t in (('Eave_Infill_Front', (X0 + .06, YF), (X1 - .06, YF), 'timber', .1), ('Eave_Infill_Back', (X1 - .06, YB), (X0 + .06, YB), 'timber', .1),
                               ('Gable_East', (X1, YF), (X1, YB), 'plaster', .16), ('Gable_West', (X0, YB), (X0, YF), 'plaster', .16)):
        Q.infill(P, nm, p0, p1, WTOP + (.0098 if mat == 'plaster' else 0.), P[mat], n=24, t=t, top=under)
    for x, sx in ((X0, -1), (X1, 1)):
        for y in (CY, CY - .8, CY + .8):
            box('Purlin_End', (x + sx * .09, y, under(x, y) - .2), (.3, .17, .19), P['timber'], bevel=.014, seg=2, group='Wood', grain='x')
        RF.sweep_box('Gable_Rake', [(x + sx * .06, y, under(x, y) - .001) for y in [YF + (YB - YF) * j / 16 for j in range(17)]], .16, .14, P['timber'], group='Wood', grain='y')


def planter(P, R):
    """H1 / cand-2: a low dry-stone planter along the front wall under the window, earth on top with herbs, a jar and small baskets on it,
    a round sieve leant against it."""
    d = YF - .1 - BY                                                  # depth, from its face to the wall foot
    box('Planter_Core', ((BX0 + BX1) / 2, BY + d / 2 + .02, (BH - .1) / 2), (BX1 - BX0 - .08, d - .06, BH - .1), P['mortar'], bevel=0., uvw=.2, group='Stone')
    prf = lambda z: .035
    with xf(T(0., BY + .04, 0.)): QB.panel('Planter_Stone_Front', R, BX0 + .02, BX1 - .02, 0., BH - .08, P['wall_stone'], prf, size=(.3, .15))
    for x, e in ((BX0 + .04, -1), (BX1 - .04, 1)):
        with xf(T(x, BY + d / 2, 0.) @ RZ(-e * math.pi / 2)): QB.panel('Planter_Stone_End', R, -d / 2 + .03, d / 2 - .06, 0., BH - .08, P['wall_stone'], prf, size=(.24, .15))
    x = BX0; i = 0
    while x < BX1 - .05:                                              # flat cap stones on the face and ends only; the earth shows between
        w = min(R.uniform(.32, .46), BX1 - x)
        rbox('Planter_Cap', (x + w / 2, BY + .1 + R.uniform(-.01, .01), BH - .08 + .04), (w - .02, .24, .08), R.choice(P['stone']), r=.025, amp=.01, freq=2.6, hew=1, chips=2, seed=900 + i, div=.22, flat='z', group='Stone')
        x += w; i += 1
    for x in (BX0 + .12, BX1 - .12):
        rbox('Planter_Cap_End', (x, BY + d / 2 + .06, BH - .04), (.22, d - .26, .08), R.choice(P['stone']), r=.025, amp=.01, freq=2.6, hew=1, chips=1, seed=930 + int(x * 10), div=.22, flat='z', group='Stone')
    box('Planter_Earth', ((BX0 + BX1) / 2, BY + d / 2 + .08, BH - .07), (BX1 - BX0 - .4, d - .28, .06), P['shed_earth'], bevel=.01, seg=1, uvw=.3)
    yc = BY + d / 2 + .06; zt = BH - .04
    for i, x in enumerate((-2.38, -2.1, -1.75)):                      # H1: a herb clump at the left end, tall and leafy
        H4.potted(P, R, f'Planter_Herb_{i}', (x + R.uniform(-.04, .04), yc, zt - .25), R.uniform(1.15, 1.45))
    clay_jar(P, 'Planter_Jar', (-1.15, yc, zt), .5, lid=False, seed=3.1)
    bamboo_basket(P, 'Planter_Basket_0', (-1.5, yc - .02, zt), s=.55); bamboo_basket(P, 'Planter_Basket_1', (-.8, yc + .02, zt), s=.5)
    with xf(T(-.25, BY - .1, .02) @ RZ(.12)): bamboo_tray(P, (0., 0., .4), R=.36, tilt=math.radians(76))      # the sieve leant against the planter (H1)
    for x in (-2.45, -1.95, -.55, .05):
        FP.grass_tuft('Planter_Grass', (x, BY - .1, 0.), R.randint(8, 14), R.uniform(.22, .36), P['grass'], R, lean=.4, detail=1, spread=.06)
    for i, x in enumerate((-1.9, -.45)): H5.blooms(P, R, f'Planter_Flowers_{i}', (x, BY - .1, -.12), .45, n=12)


def front(P, R):
    rbox('Door_Step', (DOOR_X, YF - .33, PL / 4), (1.2, .46, PL / 2), P['stone'][0], r=.02, amp=.004, freq=3., hew=1, chips=1, seed=930, div=.25, flat='zZ', group='Stone')
    zp = 2.24; yp = YF - .1                                            # one pole on two pegs across the window head: corn left, chillies right
    for x in (-2.35, .1): cyl('Peg', (x, YF - .06, zp - .03), .018, .16, P['timber'], axis='y', verts=8, group='Wood')
    along('Corn_Pole', (-2.5, yp, zp), (.25, yp, zp), .02, P['pole'], verts=8, group='Main', grain='x')
    for i in range(7): H4.corn_bunch(P, (-2.36 + i * .125 + R.uniform(-.01, .01), yp - .02, zp - .015 - R.uniform(0, .03)), R, n=4)
    for x, L in ((-.26, 1.05), (-.02, .9)): H4.chilli_string(P, (x, yp - .02, zp - .01), L, R)     # E1: two strings
    clay_jar(P, 'Door_Jar', (2.35, YF - .42, 0.), .58, lid=True, seed=1.7)
    bamboo_basket(P, 'Back_Basket', (-1.6, YB + .42, 0.), s=1.)
    with xf(T(.4, YB + .1, .5) @ RZ(math.pi)): bamboo_tray(P, (0., 0., 0.), R=.36, tilt=math.radians(80))
    for _ in range(44):
        x, y = R.choice(((X1 + .24, R.uniform(YF, YB)), (X0 - .24, R.uniform(YF, YB)), (R.uniform(X0, X1), YB + .22), (R.uniform(BX1 + .1, DOOR_X - .7), YF - .2), (R.uniform(DOOR_X + .7, X1), YF - .2)))
        FP.grass_tuft('Base_Weed', (x, y, 0.), R.randint(4, 8), R.uniform(.12, .3), P['grass'] if R.random() < .7 else P['dry'], R, lean=.3, detail=1, spread=.025)


def collision():
    V, F = [], []
    def prism(x0, x1, y0, y1, z0, z1): FP.hull_loft(V, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    prism(X0 - .13, X1 + .13, YF - .13, YB + .13, 0., WTOP)
    prism(DOOR_X - .62, DOOR_X + .62, YF - .58, YF - .13, 0., PL / 2)
    prism(BX0 - .02, BX1 + .02, BY - .04, YF - .13, 0., BH)            # the planter (a low wall: the walker stops at it)
    prism(2.05, 2.65, YF - .72, YF - .13, 0., .6)
    prism(-2.0, -1.2, YB + .13, YB + .7, 0., .5); prism(-.05, .85, YB + .13, YB + .35, 0., .9)
    return V, F


def build(P):
    R = random.Random('H09'); Q.PL = PL; Q.FOOT_TOP = FOOT
    VR.configure(**ROOF)
    walls(P, R)
    def cell(kind, side, x, k, r):         # T2: a mossy roof
        patch = math.sin(x * 1.6 + side * .9) * math.sin(k * .75 + x * .6 + side) + .5 * math.sin(x * 3.9 + k * 1.3)
        return (2 if patch > .35 + r * .45 or (k < 3 and r < .35) else 3 if r > .9 else 1 if r < .3 else 0) + (4 if kind == 'roll' else 0)
    with xf(T(CX, CY, 0.)): QR.build(P, R, cell=cell)
    planter(P, R); front(P, R); H4.lighten(P)
    socket('Socket_Door', (DOOR_X, YF - .15, PL), rot=(0, 0, math.pi))
    S['collision_mesh'] = collision(); S['prop'] = dict(kind='qxh09')
    __import__('vl_house').occluded_uvw()


NOTE = ('青溪村 H09 巷2（工作包 2026-12-01 A 批）：7 × 5 m 地塊，一層，屋脊順長邊，正面朝巷（西南）。H1 近景（29 m，無遮擋）：白牆、木格窗、窗左橫桿掛玉米、窗右長串辣椒、右邊單扇木門、'
        '窗下矮石砌花台放陶罐小竹籃、靠一面竹篩、草藥與小花（照做；H1 依落點看的是東山牆，但畫面是帶門的長邊，照工作包文字做成正面）。T2 背面：苔多。其餘照三視圖 cand-2：兩端山牆小格窗、背面兩扇小格窗。'
        '屋頂接合同 H08（qx_roof.py），瓦用 QX2_RoofTiles。碰撞：屋體、門階、花台、陶罐、竹器。')


def register(ASSETS):
    common = {k: v for k, v in ASSETS['H04_TreeYard'].items() if k not in ('zh', 'ver', 'palette', 'build', 'limit', 'box', 'ref', 'reference', 'slot_xy', 'rot_z_deg', 'note')}
    common.update(kind='qxh09', method=common['method'].replace('qx_h04.py on', 'qx_h09.py on qx_h05.py, qx_h04.py,'))
    ASSETS['H09_Lane2'] = dict(common, ver='v001', zh='青溪民居 H09 巷2', palette=H5.palette, build=build, limit=(7., 5., 6.), box=((-3.5, -2.5, 0.), (3.5, 2.5, 6.)),
                               ref='H09/H09-cand-2', reference='art/references/H09/ (AI three-view, Codex image_gen; proportions from the work pack)',
                               slot_xy=(32.85, -34.38), rot_z_deg=-57.26, note=NOTE)


def qx_checks(aid, check, cfg):
    from vl_checks import _bvh
    body = _bvh([o for g, o in S['lods'][0].items() if not g.startswith('Detail_')])
    down = lambda x, y, z=12.: (lambda h: round(h[0].z, 3) if h else None)(body((x, y, z), (0, 0, -1)))
    hit = lambda p, d, ax: (lambda h: round(h[0][ax], 3) if h else None)(body(p, d))
    ridge = [down(x, CY) for x in (X0 + .4, CX + .3, X1 - .4)]
    check('ridge_along_front', all(ridge) and max(ridge) - min(ridge) < .15 and min(ridge) > 4.2, {'ridge_top_m': ridge})
    ee = hit((.2, 12., ROOF['z0'] + ROOF['lift_eave']), (0, -1, 0), 1)
    check('back_eave_overhang_about_1m', ee is not None and .9 < ee - YB < 1.12, {'back_eave_y_m': ee, 'back_wall_y_m': YB})
    d = hit((DOOR_X, -12., PL + 1.), (0, 1, 0), 1); check('front_door', d is not None and abs(d - YF) < .2, {'door_y_m': d})
    pz = max((down(x, BY + .1, 1.2) or 0.) for x in (-2.2, -2.0, -1.0, -.5, 0.))
    check('planter_knee_high', .38 < pz < .6, {'planter_top_m': pz})
    holes = [(round(x, 2), round(y, 2)) for x in [X0 + .1 + (X1 - X0 - .2) * i / 24 for i in range(25)] for y in [YF + (YB - YF) * j / 14 for j in range(15)] if (down(x, y) or 0) < 2.5]
    check('no_holes_in_roof', not holes, {'low_points': holes[:10]})
    return {'ridge_m': ridge}
