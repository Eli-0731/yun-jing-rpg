"""H21, west of the road 1 (work pack 2026-12-01 B-150h, batch A). Lot 8 x 6 m at (-7.26, -45.83), front -Y (towards the road), one storey.

H1 sees its front close (40 m, nothing in between on the plan): a bamboo pole on two pegs with two long red chilli strings and a row of corn,
a lean-to woodshed with a plank roof full of split logs below. K2 (back, 38 m): a climber over the plaster and a lattice window glowing warm
under a small tile hood, pots of hydrangea. E1, E2 (side) see it far off behind the lantern. The rest by the chosen three-view, H21-cand-1:
plank door on the left under a small hood, a lattice window under a hood, plain gables.
Roof joinery qx_roof.py; parts and materials qx_house.py, qx_h04.py, qx_h05.py; walls as qx_h09.py; hoods and climber as qx_h02.py.
"""
import math, random
from ti_core import S, box, socket, xf, T, RZ, cyl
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
import qx_h02 as H2
from vh_court import along, slab, clay_jar, bamboo_tray, bamboo_basket

WT = .3
X0, X1, YF, YB = -3.0, 3.0, -1.5, 1.5             # outer faces
CX, CY, PL, WTOP = 0., 0., .3, 3.15
FOOT = .7
ROOF = dict(z0=2.95, rise=1.55, depth_front=2.55, depth_back=2.55, xh=3.3, lift_eave=.06, lift_end=.02)
DOOR_X, DOOR_W, DOOR_H = -2.05, .95, 2.1
WIN_X = -.55
SH = (.8, 2.75, YF - .8)                          # the woodshed along the front: x from, x to, its front line
SH_T, SH_L = 1.45, 1.2                            # its roof at the wall and at the front


def under(x, y): return VR.z(x - CX, min(1., abs(y - CY) / ROOF['depth_front'])) + RF.UNDER_TOP - RF.UNDER_T


SPEC = {
    'Front': ((CX, YF), 0., X1 - X0, [(DOOR_X, DOOR_W, PL, DOOR_H, 'door'), (WIN_X, 1.1, 1.05, 2.0, 'window')], 1),
    'Back': ((CX, YB), math.pi, X1 - X0, [(1.2, 1.0, 1.05, 2.0, 'window')], 1),
    'East': ((X1, CY), math.pi / 2, YB - YF - 2 * WT - .02, [], 0),
    'West': ((X0, CY), -math.pi / 2, YB - YF - 2 * WT - .02, [], 0),
}
HOODS = {'Front': {'Door': (DOOR_X, 1.35), 'Win': (WIN_X, 1.45)}, 'Back': {'Win': (1.2, 1.4)}}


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
            for tag, (cx, w) in HOODS.get(name, {}).items():      # cand-1: a small tiled hood over the door and over each lattice window
                hd = max(o[3] for o in ops if abs(o[0] - cx) < .05)
                H2.hood(P, R, f'{name}_{tag}', cx, hd + .05, W=w, dep=.5)
    k = 0
    for cx, cy, sx, sy in ((X0, YF, -1, -1), (X1, YF, 1, -1), (X0, YB, -1, 1), (X1, YB, 1, 1)):
        z = 0.; top = R.uniform(.7, 1.1); turn = R.randrange(2)
        while z < top:
            h = R.uniform(.2, .3); a, b = R.uniform(.36, .52), R.uniform(.24, .32)
            lx, ly = (a, b) if turn else (b, a); o = Q.foot_proud(z + h / 2) + R.uniform(.02, .035) if z < FOOT - .05 else R.uniform(.014, .02)
            H4.corner_stone((cx + sx * (o - lx / 2), cy + sy * (o - ly / 2), z + h / 2), (lx, ly, h + .004), R.choice(P['wall_stone']), random.Random(2100 + k))
            k += 1; z += h; turn = 1 - turn
    for nm, p0, p1, mat, t in (('Eave_Infill_Front', (X0 + .06, YF), (X1 - .06, YF), 'timber', .1), ('Eave_Infill_Back', (X1 - .06, YB), (X0 + .06, YB), 'timber', .1),
                               ('Gable_East', (X1, YF), (X1, YB), 'plaster', .16), ('Gable_West', (X0, YB), (X0, YF), 'plaster', .16)):
        Q.infill(P, nm, p0, p1, WTOP + (.0098 if mat == 'plaster' else 0.), P[mat], n=24, t=t, top=under)
    for x, sx in ((X0, -1), (X1, 1)):
        for y in (CY, CY - .85, CY + .85):
            box('Purlin_End', (x + sx * .09, y, under(x, y) - .2), (.3, .17, .19), P['timber'], bevel=.014, seg=2, group='Wood', grain='x')
        RF.sweep_box('Gable_Rake', [(x + sx * .06, y, under(x, y) - .001) for y in [YF + (YB - YF) * j / 16 for j in range(17)]], .16, .14, P['timber'], group='Wood', grain='y')


def shed(P, R):
    """H1: a lean-to woodshed against the front wall: two posts, a plank roof on rafters, split logs stacked to the roof."""
    xa, xb, yf = SH; zt = lambda y: SH_T + (SH_L - SH_T) * (YF - y) / (YF - yf); sl = math.atan2(SH_T - SH_L, YF - yf)
    for x in (xa + .08, xb - .08):
        rbox('Shed_Post_Pad', (x, yf + .08, .06), (.22, .22, .12), P['stone'][1], r=.02, amp=.004, freq=3., hew=1, chips=1, seed=int(x * 10) + 2150, div=.25, flat='zZ', group='Stone')
        box('Shed_Post', (x, yf + .08, (.12 + zt(yf + .08) - .1) / 2), (.11, .11, zt(yf + .08) - .22), P['timber'], bevel=.01, seg=2, group='Wood', grain='z')
    box('Shed_Ledger', ((xa + xb) / 2, YF - .07, SH_T - .12), (xb - xa, .12, .12), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
    box('Shed_Beam', ((xa + xb) / 2, yf + .08, zt(yf + .08) - .1), (xb - xa + .1, .12, .12), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
    L = (YF - yf + .2) / math.cos(sl); ym = (YF + yf - .2) / 2
    for i in range(5): box('Shed_Rafter', (xa + .05 + (xb - xa - .1) * i / 4, ym, zt(ym) - .04), (.07, L, .08), P['timber'], bevel=.006, seg=1, rot=(sl, 0, 0), group='Wood', grain='y')
    for i in range(7):                                                   # the roof: loose planks side by side, a little uneven
        w = (xb - xa + .2) / 7; x = xa - .1 + w * (i + .5)
        box('Shed_Plank', (x, ym, zt(ym) + .015 + R.uniform(-.006, .006)), (w - .012, L + R.uniform(-.04, .04), .03), P['boards'], bevel=.004, seg=1, rot=(sl, R.uniform(-.02, .02), 0), group='Wood', grain='y')
    for y in (YF - .15, yf + .2): along('Firewood_Sleeper', (xa + .15, y, .1), (xb - .15, y, .1), .03, P['timber'], verts=8, group='Wood', grain='x')
    vw.stack('Firewood', xa + .2, xb - .2, YF - .04, 0., .13, SH_L - .15, P['firewood'], R, R=(.07, .095), L=.6, stagger=True, cut=.015, uvw=1.2)
    cyl('Chopping_Block', (xb + .1, yf - .15, .22), .19, .44, P['plank'], axis='z', verts=16, bevel=.012, grain='z', group='Wood')


def front(P, R):
    rbox('Door_Step', (DOOR_X, YF - .33, PL / 4), (1.2, .46, PL / 2), P['stone'][0], r=.02, amp=.004, freq=3., hew=1, chips=1, seed=2130, div=.25, flat='zZ', group='Stone')
    zp = 2.45; yp = YF - .1                                             # H1: the pole over the shed, two chilli strings and the corn
    for x in (.2, 2.35): cyl('Peg', (x, YF - .06, zp - .03), .018, .16, P['timber'], axis='y', verts=8, group='Wood')
    along('Chili_Pole', (.1, yp, zp), (2.5, yp, zp), .022, P['pole'], verts=8, group='Main', grain='x')
    for x, L in ((.35, 1.1), (.6, 1.0)): H4.chilli_string(P, (x, yp - .02, zp - .01), L, R)
    for i in range(7): H4.corn_bunch(P, (1.15 + i * .14 + R.uniform(-.01, .01), yp - .02, zp - .015 - R.uniform(0, .03)), R, n=4)
    shed(P, R)
    clay_jar(P, 'Door_Jar', (-2.75, YF - .4, 0.), .6, lid=True, seed=2.3)


def back(P, R):
    """K2: the climber over the back wall left of the window, three pots of hydrangea under the window (wall frame: local x = -global x)."""
    with xf(T(CX, YB, 0.) @ RZ(math.pi)):
        H2.vine(P, R, 'Back_A', [(-1.9, .03), (-1.75, .7), (-2.0, 1.3), (-1.6, 1.9), (-1.2, 2.5), (-.4, 2.6)], [(1, [(-2.3, 1.1), (-2.5, 1.5)]), (2, [(-1.1, 1.5), (-.8, 1.8)]), (3, [(-2.2, 2.2)]), (4, [(.1, 2.45), (.45, 2.2)])])
        H2.vine(P, R, 'Back_B', [(2.4, .03), (2.5, .8), (2.3, 1.5), (2.5, 2.3)], [(1, [(2.1, 1.1)]), (2, [(2.0, 2.0), (1.85, 2.3)])])
        H2.vine(P, R, 'Back_C', [(-.6, .03), (-.4, .8), (-.7, 1.5), (-.2, 2.2), (.3, 2.75), (1.2, 2.85)], [(1, [(-1.0, 1.1), (-1.3, 1.6)]), (2, [(.0, 1.6), (.2, 1.9)]), (4, [(.6, 2.4)]), (3, [(-.9, 2.5)])])
        H2.vine(P, R, 'Back_D', [(-2.6, .03), (-2.5, .9), (-2.7, 1.8), (-2.4, 2.7)], [(1, [(-2.2, 1.3)]), (2, [(-2.2, 2.3), (-1.9, 2.6)])])
        for i, (x, s) in enumerate(((.55, 1.0), (1.05, .85), (1.6, .95))):
            H5.hydrangea(P, R, f'Back_Hydrangea_{i}', (x, -.38, 0.), s, heads=7)
    for _ in range(54):
        x, y = R.choice(((X1 + .24, R.uniform(YF, YB)), (X0 - .24, R.uniform(YF, YB)), (R.uniform(X0, X1), YB + .22), (R.uniform(DOOR_X + .7, SH[0] - .1), YF - .2)))
        FP.grass_tuft('Base_Weed', (x, y, 0.), R.randint(4, 8), R.uniform(.12, .32), P['grass'] if R.random() < .7 else P['dry'], R, lean=.3, detail=1, spread=.025)


def collision():
    V, F = [], []
    def prism(x0, x1, y0, y1, z0, z1): FP.hull_loft(V, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    prism(X0 - .13, X1 + .13, YF - .13, YB + .13, 0., WTOP)
    prism(DOOR_X - .62, DOOR_X + .62, YF - .58, YF - .13, 0., PL / 2)
    prism(SH[0], SH[1], SH[2], YF - .13, 0., SH_L)                   # the woodshed and its stack
    prism(SH[1] - .1, SH[1] + .32, SH[2] - .38, SH[2] + .1, 0., .44)  # the chopping block
    prism(-3.0, -2.45, YF - .7, YF - .13, 0., .6)                      # the jar
    prism(-1.85, -.3, YB + .13, YB + .65, 0., .7)                      # the hydrangea pots (local x .55..1.6 -> global -1.6..-.55)
    return V, F


def build(P):
    R = random.Random('H21'); Q.PL = PL; Q.FOOT_TOP = FOOT
    VR.configure(**ROOF)
    walls(P, R)
    def cell(kind, side, x, k, r):         # H1, K2: dark old tiles, moss in patches
        patch = math.sin(x * 1.4 + side * .7) * math.sin(k * .8 + x * .5 + side) + .5 * math.sin(x * 3.5 + k * 1.2)
        return (2 if patch > .45 + r * .45 or (k < 2 and r < .3) else 3 if r > .9 else 1 if r < .32 else 0) + (4 if kind == 'roll' else 0)
    with xf(T(CX, CY, 0.)): QR.build(P, R, cell=cell)
    front(P, R); back(P, R); H4.lighten(P)
    socket('Socket_Door', (DOOR_X, YF - .15, PL), rot=(0, 0, math.pi))
    S['collision_mesh'] = collision(); S['prop'] = dict(kind='qxh21')
    __import__('vl_house').occluded_uvw()


NOTE = ('青溪村 H21 路西1（工作包 2026-12-01 A 批）：8 × 6 m 地塊，一層，屋脊順長邊，正面朝路。H1 近景（40 m，無遮擋）：牆上竹竿架在兩根木釘上，掛兩長串紅辣椒和一排玉米，下面一個木板頂柴棚堆滿劈柴（照做）。'
        'K2 背面（38 m）：爬藤沿牆、一扇木格窗上有小瓦簷、窗下三盆繡球花。E1、E2 遠景。其餘照三視圖 cand-1：左邊單扇木門與木格窗各有一道小瓦簷，山牆素面。'
        '屋頂接合同 H08（qx_roof.py），瓦用 QX2_RoofTiles。碰撞：屋體、門階、柴棚與柴堆、劈柴墩、陶甕、背面花盆。')


def register(ASSETS):
    common = {k: v for k, v in ASSETS['H04_TreeYard'].items() if k not in ('zh', 'ver', 'palette', 'build', 'limit', 'box', 'ref', 'reference', 'slot_xy', 'rot_z_deg', 'note')}
    common.update(kind='qxh21', method=common['method'].replace('qx_h04.py on', 'qx_h21.py on qx_h09.py, qx_h02.py, qx_h05.py, qx_h04.py,'))
    ASSETS['H21_RoadWest1'] = dict(common, ver='v002', zh='青溪民居 H21 路西1', palette=H5.palette, build=build, limit=(8., 6., 6.), box=((-4., -3., 0.), (4., 3., 6.)),
                                   ref='H21/H21-cand-1', reference='art/references/H21/ (AI three-view, Codex image_gen; proportions from the work pack)',
                                   slot_xy=(-7.26, -45.83), rot_z_deg=81.48, note=NOTE)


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
    sz = [down(x, YF - .4, 2.) for x in (1.2, 1.8, 2.4)]
    check('woodshed_roof_below_chillies', all(z is not None and SH_L - .1 < z < SH_T + .1 for z in sz), {'shed_roof_m': sz})
    holes = [(round(x, 2), round(y, 2)) for x in [X0 + .1 + (X1 - X0 - .2) * i / 24 for i in range(25)] for y in [YF + (YB - YF) * j / 14 for j in range(15)] if (down(x, y) or 0) < 2.8]
    check('no_holes_in_roof', not holes, {'low_points': holes[:10]})
    return {'ridge_m': ridge}
