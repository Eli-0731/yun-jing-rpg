"""H11, lane 4 (work pack 2026-12-01 B-150h, batch A). Lot 8 x 6 m at (41.4, -50.9), front -Y (west, to the lane).

H2 sees its west gable close (25 m, nothing in between on the placement plan): a lattice window with a board over it pushed out on two
sticks, a long chilli string beside it, flowering weeds at the foot. A2 (front, 67 m): lattice window, flowers in front, a dry-stone foot,
heavy moss. The rest by the chosen three-view, H11-cand-2: the door in the middle, two windows, plank planter boxes, jars and pots.
Roof joinery qx_roof.py; parts and materials qx_house.py, qx_h04.py, qx_h05.py; walls as qx_h09.py.
"""
import math, random
from ti_core import S, box, socket, xf, T, RZ, RX, cyl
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
X0, X1, YF, YB = -3.0, 3.0, -1.5, 1.5             # outer faces
CX, CY, PL, WTOP = 0., 0., .3, 2.85
FOOT = .78                                          # A2: a taller dry-stone foot
ROOF = dict(z0=2.65, rise=1.5, depth_front=2.55, depth_back=2.55, xh=3.3, lift_eave=.06, lift_end=.02)
DOOR_X, DOOR_W, DOOR_H = 0., .95, 2.15
WIN = (-1.85, 1.85)
SH_W, SH_SILL, SH_HEAD = .95, 1.15, 2.05          # the west gable window with the prop-out board (H2)


def under(x, y): return VR.z(x - CX, min(1., abs(y - CY) / ROOF['depth_front'])) + RF.UNDER_TOP - RF.UNDER_T


# (centre, angle, length, openings (local cx, w, sill, head, kind), eave wall); local +y into the house
SPEC = {
    'Front': ((CX, YF), 0., X1 - X0, [(DOOR_X, DOOR_W, PL, DOOR_H, 'door')] + [(x, 1.1, 1.1, 2.05, 'window') for x in WIN], 1),
    'Back': ((CX, YB), math.pi, X1 - X0, [(.6, .8, 1.25, 2.0, 'window')], 1),
    'East': ((X1, CY), math.pi / 2, YB - YF - 2 * WT - .02, [(0., .7, 1.25, 2.0, 'window')], 0),
    'West': ((X0, CY), -math.pi / 2, YB - YF - 2 * WT - .02, [(0., SH_W, SH_SILL, SH_HEAD, 'window')], 0),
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
            H4.corner_stone((cx + sx * (o - lx / 2), cy + sy * (o - ly / 2), z + h / 2), (lx, ly, h + .004), R.choice(P['wall_stone']), random.Random(2100 + k))
            k += 1; z += h; turn = 1 - turn
    for nm, p0, p1, mat, t in (('Eave_Infill_Front', (X0 + .06, YF), (X1 - .06, YF), 'timber', .1), ('Eave_Infill_Back', (X1 - .06, YB), (X0 + .06, YB), 'timber', .1),
                               ('Gable_East', (X1, YF), (X1, YB), 'plaster', .16), ('Gable_West', (X0, YB), (X0, YF), 'plaster', .16)):
        Q.infill(P, nm, p0, p1, WTOP + (.0098 if mat == 'plaster' else 0.), P[mat], n=24, t=t, top=under)
    for x, sx in ((X0, -1), (X1, 1)):
        for y in (CY, CY - .85, CY + .85):
            box('Purlin_End', (x + sx * .09, y, under(x, y) - .2), (.3, .17, .19), P['timber'], bevel=.014, seg=2, group='Wood', grain='x')
        RF.sweep_box('Gable_Rake', [(x + sx * .06, y, under(x, y) - .001) for y in [YF + (YB - YF) * j / 16 for j in range(17)]], .16, .14, P['timber'], group='Wood', grain='y')


def shutter(P, R):
    """H2: over the west gable's window a lattice board hinged at its head, pushed out and held by two sticks; a chilli string left of it."""
    with xf(T(X0, CY, 0.) @ RZ(-math.pi / 2)):                       # the west wall's frame: local -y out of the wall
        hd = SH_HEAD + .08; L = SH_HEAD - SH_SILL + .14; a = math.radians(52)
        with xf(T(0., -.12, hd) @ RX(-a)):
            for x in (-SH_W / 2 - .02, SH_W / 2 + .02): box('Shutter_Stile', (x, 0., -L / 2), (.06, .045, L), P['timber'], bevel=.008, seg=1, group='Wood', grain='z')
            for z in (-.03, -L + .03): box('Shutter_Rail', (0., 0., z), (SH_W + .1, .045, .06), P['timber'], bevel=.008, seg=1, group='Wood', grain='x')
            n = 7
            for j in range(1, n): box('Shutter_Bar', (-SH_W / 2 + j * SH_W / n, 0., -L / 2), (.022, .03, L - .08), P['timber'], bevel=0., group='Wood', grain='z', detail=1)
            for j in range(1, 6): box('Shutter_Bar_Rail', (0., 0., -.03 - j * (L - .06) / 6), (SH_W, .03, .022), P['timber'], bevel=0., group='Wood', grain='x', detail=1)
        tip = lambda x: (x, -.12 - L * math.sin(a), hd - L * math.cos(a))
        for x in (-SH_W / 2 + .08, SH_W / 2 - .08):
            along('Shutter_Prop', (x, -.14, SH_SILL - .02), tip(x), .016, P['pole'], verts=6, group='Main', grain='z')
        cyl('Peg', (-SH_W / 2 - .32, -.06, 2.2), .018, .16, P['timber'], axis='y', verts=8, group='Wood')
        H4.chilli_string(P, (-SH_W / 2 - .32, -.15, 2.19), 1.15, R)
        for i, x in enumerate((-1.1, -.55, .65, 1.15)):             # flowering weeds at the gable foot (H2)
            FP.grass_tuft('Gable_Grass', (x, -.32, 0.), R.randint(10, 16), R.uniform(.25, .4), P['grass'], R, lean=.4, detail=1, spread=.07)
            H5.blooms(P, R, f'Gable_Flowers_{i}', (x, -.32, -.12), .5, n=12)


def planter_box(P, R, name, x0, x1, y):
    """cand-2: a plank box of earth on the ground against the front wall, flowers in it."""
    h, d = .34, .38; xc = (x0 + x1) / 2
    for yy in (y - d / 2 + .02, y + d / 2 - .02): box(f'{name}_Side', (xc, yy, h / 2), (x1 - x0, .04, h), P['plank'], bevel=.006, seg=1, group='Wood', grain='x')
    for xx in (x0 + .02, x1 - .02): box(f'{name}_End', (xx, y, h / 2), (.04, d - .08, h), P['plank'], bevel=.006, seg=1, group='Wood', grain='y')
    for xx in (x0 + .02, x1 - .02):
        for yy in (y - d / 2 + .02, y + d / 2 - .02): box(f'{name}_Post', (xx, yy, h / 2 + .01), (.06, .06, h + .02), P['timber'], bevel=.006, seg=1, group='Wood', grain='z')
    box(f'{name}_Earth', (xc, y, h - .05), (x1 - x0 - .06, d - .06, .04), P['shed_earth'], bevel=.005, seg=1, uvw=.3)
    n = max(2, int((x1 - x0) / .32))
    for i in range(n):
        x = x0 + (i + .5) * (x1 - x0) / n
        H4.potted(P, R, f'{name}_Plant_{i}', (x + R.uniform(-.03, .03), y, h - .25), R.uniform(.9, 1.15))
        H5.blooms(P, R, f'{name}_Flowers_{i}', (x, y, h - .25), R.uniform(.9, 1.1), n=18)


def front(P, R):
    for j, (d, w, h) in enumerate(((.42, 1.5, PL / 2), (.0, 1.25, PL - .02))):
        rbox('Step', (DOOR_X, YF - .13 - .2 - d * .8, h / 2), (w, .4, h), R.choice(P['wall_stone']), r=.03, amp=.008, freq=3., hew=1, chips=1, seed=1110 + j, div=.25, flat='zZ', group='Stone')
    y = YF - .34
    planter_box(P, R, 'Planter_W', -2.55, -1.15, y); planter_box(P, R, 'Planter_E', 1.05, 2.45, y)
    clay_jar(P, 'Jar_W', (-2.82, y - .02, 0.), .62, lid=False, seed=1.1); clay_jar(P, 'Jar_E', (2.78, y - .02, 0.), .66, lid=True, seed=2.6)
    H4.potted(P, R, 'Pot_0', (-.8, y, 0.), .9); H5.blooms(P, R, 'Pot_0_Flowers', (-.8, y, 0.), .9)
    H4.potted(P, R, 'Pot_1', (.75, y, 0.), .85)
    H5.hydrangea(P, R, 'Gable_Hydrangea', (X0 - .45, YF + .2, 0.), .95, heads=8)      # H2: pink heads at the gable's front corner
    bamboo_basket(P, 'Back_Basket', (-1.9, YB + .42, 0.), s=1.)
    with xf(T(1.7, YB + .1, .5) @ RZ(math.pi)): bamboo_tray(P, (0., 0., 0.), R=.36, tilt=math.radians(80))
    for _ in range(44):
        x, y_ = R.choice(((X1 + .24, R.uniform(YF, YB)), (R.uniform(X0, X1), YB + .22), (R.uniform(X0, X1), YF - .62)))
        FP.grass_tuft('Base_Weed', (x, y_, 0.), R.randint(4, 8), R.uniform(.12, .3), P['grass'] if R.random() < .7 else P['dry'], R, lean=.3, detail=1, spread=.025)


def collision():
    V, F = [], []
    def prism(x0, x1, y0, y1, z0, z1): FP.hull_loft(V, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    prism(X0 - .13, X1 + .13, YF - .13, YB + .13, 0., WTOP)
    prism(DOOR_X - .75, DOOR_X + .75, YF - .87, YF - .13, 0., PL / 2 - .02); prism(DOOR_X - .62, DOOR_X + .62, YF - .53, YF - .13, 0., PL - .02)
    prism(-3.1, -1.0, YF - .58, YF - .13, 0., .55); prism(X0 - .8, X0 - .13, YF - .1, YF + .55, 0., .7); prism(.6, 3.08, YF - .58, YF - .13, 0., .55)      # planter boxes, pots and jars
    prism(-2.3, -1.5, YB + .13, YB + .7, 0., .5); prism(1.25, 2.15, YB + .13, YB + .35, 0., .9)
    return V, F


def build(P):
    R = random.Random('H11'); Q.PL = PL; Q.FOOT_TOP = FOOT
    VR.configure(**ROOF)
    walls(P, R)
    def cell(kind, side, x, k, r):         # A2: thick moss
        patch = math.sin(x * 1.4 + side * .8) * math.sin(k * .7 + x * .55 + side) + .5 * math.sin(x * 3.5 + k * 1.2)
        return (2 if patch > .2 + r * .45 or (k < 3 and r < .45) else 3 if r > .9 else 1 if r < .3 else 0) + (4 if kind == 'roll' else 0)
    with xf(T(CX, CY, 0.)): QR.build(P, R, cell=cell)
    shutter(P, R); front(P, R); H4.lighten(P)
    socket('Socket_Door', (DOOR_X, YF - .15, PL), rot=(0, 0, math.pi))
    S['collision_mesh'] = collision(); S['prop'] = dict(kind='qxh11')
    __import__('vl_house').occluded_uvw()


NOTE = ('青溪村 H11 巷4（工作包 2026-12-01 A 批）：8 × 6 m 地塊，一層，屋脊順長邊，正面朝西。H2 近景（25 m，無遮擋）看到西山牆：木格窗上方用兩根木桿撐開的推窗板、窗左長串辣椒、牆腳開花草（照做）；'
        'A2 正面（67 m）：格窗、窗前花草、乾砌石基、瓦上苔厚。其餘照三視圖 cand-2：門居中、兩扇格窗、門前兩級石階、窗前兩個木箱花台與陶罐盆栽、背面一扇小窗。'
        '屋頂接合同 H08（qx_roof.py），瓦用 QX2_RoofTiles。碰撞：屋體、門階、花台盆罐、背面竹器。')


def register(ASSETS):
    common = {k: v for k, v in ASSETS['H04_TreeYard'].items() if k not in ('zh', 'ver', 'palette', 'build', 'limit', 'box', 'ref', 'reference', 'slot_xy', 'rot_z_deg', 'note')}
    common.update(kind='qxh11', method=common['method'].replace('qx_h04.py on', 'qx_h11.py on qx_h09.py, qx_h05.py, qx_h04.py,'))
    ASSETS['H11_Lane4'] = dict(common, ver='v001', zh='青溪民居 H11 巷4', palette=H5.palette, build=build, limit=(8., 6., 6.), box=((-4., -3., 0.), (4., 3., 6.)),
                               ref='H11/H11-cand-2', reference='art/references/H11/ (AI three-view, Codex image_gen; proportions from the work pack)',
                               slot_xy=(41.4, -50.9), rot_z_deg=-75.94, note=NOTE)


def qx_checks(aid, check, cfg):
    from vl_checks import _bvh
    body = _bvh([o for g, o in S['lods'][0].items() if not g.startswith('Detail_')])
    down = lambda x, y, z=12.: (lambda h: round(h[0].z, 3) if h else None)(body((x, y, z), (0, 0, -1)))
    hit = lambda p, d, ax: (lambda h: round(h[0][ax], 3) if h else None)(body(p, d))
    ridge = [down(x, CY) for x in (X0 + .4, CX + .3, X1 - .4)]
    check('ridge_along_front', all(ridge) and max(ridge) - min(ridge) < .15 and min(ridge) > 4.2, {'ridge_top_m': ridge})
    ee = hit((.2, 12., ROOF['z0'] + ROOF['lift_eave']), (0, -1, 0), 1)
    check('back_eave_overhang_about_1m', ee is not None and .9 < ee - YB < 1.12, {'back_eave_y_m': ee, 'back_wall_y_m': YB})
    d = hit((DOOR_X + .2, -12., PL + 1.), (0, 1, 0), 1); check('front_door', d is not None and abs(d - YF) < .2, {'door_y_m': d})
    sh = hit((-12., CY, SH_HEAD - .25), (1, 0, 0), 0)
    check('west_shutter_propped_out', sh is not None and X0 - sh > .35, {'shutter_x_m': sh, 'west_wall_x_m': X0})
    holes = [(round(x, 2), round(y, 2)) for x in [X0 + .1 + (X1 - X0 - .2) * i / 24 for i in range(25)] for y in [YF + (YB - YF) * j / 14 for j in range(15)] if (down(x, y) or 0) < 2.5]
    check('no_holes_in_roof', not holes, {'low_points': holes[:10]})
    return {'ridge_m': ridge}
