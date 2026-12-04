"""H19, the hunter's house west of the creek (work pack 2026-12-01 B-150h, batch B). Lot 7 x 5 m at (-65.71, -28.96), front -Y (the gable,
towards the creek), one storey.

K3 (34 m) and K5 (53 m) see it small and far, nothing in between on the placement plan. The pack's text: "K3 front = the gable towards the
creek, thick moss on the tiles, one door, one window, a wooden rack by the door". So the ridge runs front to back and the gable is the
front: an old double plank door under a heavy lintel, a lattice window left of it, right of it a rack on the wall with a hide, a bow and
strips of dried meat, a basket and split wood under it (cand-1). The house is built in the usual frame (ridge along local x, gables at
local -x / +x) and the whole of it turned a quarter round, so the local west gable is the front.
Roof joinery qx_roof.py; parts and materials qx_house.py, qx_h04.py, qx_h05.py, qx_h16.py.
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
import qx_h16 as H16
from vh_court import along, slab, bamboo_basket

WT = .3
X0, X1, YF, YB = -1.92, 1.92, -2.0, 2.0            # outer faces, local frame (ridge along x); world = local turned +90 deg about z
CX, CY, PL, WTOP = 0., 0., .3, 2.8
FOOT = .55
ROOF = dict(z0=2.6, rise=1.45, depth_front=2.95, depth_back=2.95, xh=2.2, lift_eave=.06, lift_end=.02)
TURN = RZ(math.pi / 2)
DOOR_C, DOOR_W, DOOR_H = .3, 1.1, 2.1               # on the front gable, wall frame x (viewer's right +)
WIN_C = -1.1


def under(x, y): return VR.z(x - CX, min(1., abs(y - CY) / ROOF['depth_front'])) + RF.UNDER_TOP - RF.UNDER_T
def world(x, y): return (-y, x)                     # local -> world (the quarter turn)


SPEC = {   # name: (centre, angle, length, openings, long side?)
    'Side_E': ((CX, YF), 0., X1 - X0, [(.25, .7, 1.15, 1.95, 'window')], 1),            # world east long side (cand-1: one window, wood below)
    'Side_W': ((CX, YB), math.pi, X1 - X0, [(-.4, .6, 1.25, 1.9, 'window')], 1),
    'Back': ((X1, CY), math.pi / 2, YB - YF - 2 * WT - .02, [(0., .72, 1.2, 2.0, 'window')], 0),
    'Front': ((X0, CY), -math.pi / 2, YB - YF - 2 * WT - .02, [(DOOR_C, DOOR_W, PL, DOOR_H, 'door'), (WIN_C, .72, 1.15, 1.95, 'window')], 0),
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
                QB.panel(f'Foot_Stone_{name}_{i}', R, a, b, 0., t, P['wall_stone'], Q.foot_proud, size=(.42, .25), keep=keep)
            for cx, w, sill, hd, kind in ops:
                if kind == 'window': Q.lattice_window(P, R, f'Window_{name}_{cx:+.1f}', cx, sill, w, hd - sill)
                else:
                    rbox('Door_Lintel', (cx, -.05, hd + .09), (w + .5, .2, .2), P['timber'], r=.015, amp=.006, freq=2., hew=1, seed=1901, div=.1, group='Wood')
                    H5.door2(P, R, cx, w, hd)
            if name == 'Front': rack(P, R)
    k = 0
    for cx, cy, sx, sy in ((X0, YF, -1, -1), (X1, YF, 1, -1), (X0, YB, -1, 1), (X1, YB, 1, 1)):
        z = 0.; top = R.uniform(.6, 1.); turn = R.randrange(2)
        while z < top:
            h = R.uniform(.2, .3); a, b = R.uniform(.36, .5), R.uniform(.24, .32)
            lx, ly = (a, b) if turn else (b, a); o = Q.foot_proud(z + h / 2) + R.uniform(.02, .035) if z < FOOT - .05 else R.uniform(.014, .02)
            H4.corner_stone((cx + sx * (o - lx / 2), cy + sy * (o - ly / 2), z + h / 2), (lx, ly, h + .004), R.choice(P['wall_stone']), random.Random(1950 + k))
            k += 1; z += h; turn = 1 - turn
    for nm, p0, p1, mat, t in (('Eave_Infill_E', (X0 + .06, YF), (X1 - .06, YF), 'timber', .1), ('Eave_Infill_W', (X1 - .06, YB), (X0 + .06, YB), 'timber', .1),
                               ('Gable_Back', (X1, YF), (X1, YB), 'plaster', .16), ('Gable_Front', (X0, YB), (X0, YF), 'plaster', .16)):
        Q.infill(P, nm, p0, p1, WTOP + (.0098 if mat == 'plaster' else 0.), P[mat], n=24, t=t, top=under)
    for x, sx in ((X0, -1), (X1, 1)):
        for y in (CY, CY - .9, CY + .9):
            box('Purlin_End', (x + sx * .09, y, under(x, y) - .2), (.3, .17, .19), P['timber'], bevel=.014, seg=2, group='Wood', grain='x')
        RF.sweep_box('Gable_Rake', [(x + sx * .06, y, under(x, y) - .001) for y in [YF + (YB - YF) * j / 16 for j in range(17)]], .16, .14, P['timber'], group='Wood', grain='y')


def hide(P, R, name, top, w, h):
    """A stretched hide, hung by its neck: an irregular outline with four leg lobes, bellied out a little from the wall."""
    x0, z0 = top; V, F = [], []
    n = 28; rim = []
    for i in range(n):
        a = math.tau * i / n; r = 1. + .22 * max(0., math.cos(4 * (a - math.pi / 4))) ** 3 + R.uniform(-.04, .04)
        rim.append((math.sin(a) * w / 2 * r, -math.cos(a) * h / 2 * r * (.92 if math.cos(a) > 0 else 1.)))
    c = len(V); V.append((x0, -.06, z0 - h / 2))
    for q in (.5, 1.):
        for (u, v) in rim: V.append((x0 + u * q, -.03 - .035 * (1 - q * q) - .012 * math.sin(u * 9), z0 - h / 2 + v * q))
    F += [(c, c + 1 + i, c + 1 + (i + 1) % n) for i in range(n)]
    F += [(c + 1 + i, c + 1 + n + i, c + 1 + n + (i + 1) % n, c + 1 + (i + 1) % n) for i in range(n)]
    mesh(name, V, F, P['hide'], group='Main', grain='z', solid=.006, uvw=.6)
    along('Hide_Cord', (x0, -.05, z0 + .02), (x0, -.06, z0 - .06), .006, P['twine'], verts=4, group='Main', detail=1)


def rack(P, R):
    """In the front gable's frame, right of the door (cand-1): two battens on the wall, two rails with pegs; a hide, a bow, strips of
    dried meat on a cord; a basket and split wood at its foot."""
    xa, xb = DOOR_C + DOOR_W / 2 + .3, 1.82
    for x in (xa, xb): box('Rack_Batten', (x, -.04, 1.45), (.07, .07, 1.3), P['timber'], bevel=.008, seg=1, group='Wood', grain='z')
    for z in (1.2, 2.0): along('Rack_Rail', (xa - .1, -.1, z), (xb + .1, -.1, z), .026, P['pole'], verts=6, group='Main', grain='x')
    for x in (xa + .1, (xa + xb) / 2, xb - .08): cyl('Rack_Peg', (x, -.16, 2.0), .014, .12, P['timber'], axis='y', verts=6, group='Wood', detail=1)
    hide(P, R, 'Hide', (xa + .26, 1.98), .46, .7)
    pts = [(xb - .08 + .1 * math.sin(math.pi * q / 12), -.15, 2.02 - 1.15 * q / 12) for q in range(13)]       # the bow, hung by its grip
    Q.tube('Bow', pts, .013, P['timber'], radii=[.7, .85, 1., 1., 1.1, 1.2, 1.25, 1.2, 1.1, 1., 1., .85, .7], res=6, group='Wood', grain='z')
    along('Bow_String', pts[0], pts[-1], .0025, P['twine'], verts=3, group='Main', detail=1)
    along('Meat_Cord', ((xa + xb) / 2 + .06, -.16, 1.98), ((xa + xb) / 2 + .06, -.16, 1.38), .004, P['twine'], verts=4, group='Main', detail=1)
    for i in range(5):
        z = 1.9 - i * .12; ln = R.uniform(.16, .22)
        box('Dried_Meat', ((xa + xb) / 2 + .06 + R.uniform(-.02, .02), -.17, z - ln / 2), (.05, .02, ln), P['meat'], bevel=.008, seg=1, group='Main', grain='z', detail=1,
            rot=(0, R.uniform(-.25, .25), 0))
    bamboo_basket(P, 'Rack_Basket', (xa + .12, -.3, 0.), s=.85)
    lr = .06
    for row in range(3):
        n = 4 - row
        for i in range(n):
            cyl('Split_Wood', (xa + .55, -.28 + -n * lr + lr + i * 2 * lr + (lr if row % 2 else 0.) + .2, lr + row * lr * 1.72), lr * R.uniform(.85, 1.05), .42, P['firewood'], axis='x', verts=7, bevel=.005, grain='x', group='Wood')


def props(P, R):
    rbox('Door_Step', (X0 - .3, -DOOR_C, PL / 4), (.42, 1.4, PL / 2), P['stone'][0], r=.02, amp=.004, freq=3., hew=1, chips=1, seed=1930, div=.25, flat='zZ', group='Stone')
    lr = .075                         # cand-1: firewood stacked along the east long side, under its window
    with xf(T(.2, YF - .42, 0.)):
        for row in range(5):
            n = 10 - row
            for i in range(n):
                x = -n * lr + lr + i * 2 * lr + (lr if row % 2 else 0.) + R.uniform(-.012, .012); z = lr + row * lr * 1.72
                cyl('Log', (x, R.uniform(-.04, .04), z), lr * R.uniform(.82, 1.08), R.uniform(.55, .66), P['firewood'], axis='y', verts=10, bevel=.006, grain='y', group='Wood', detail=1 if row > 2 else 0)
    bamboo_basket(P, 'Side_Basket', (-1.5, YF - .4, 0.), s=1.1)
    cyl('Chopping_Block', (1.4, YF - .6, .2), .21, .4, P['firewood'], axis='z', verts=14, bevel=.02, grain='z', group='Wood')     # a hunter splits his own wood
    along('Axe_Handle', (1.36, YF - .62, .4), (1.12, YF - .78, .88), .02, P['timber'], verts=6, group='Wood', grain='z')
    box('Axe_Head', (1.38, YF - .6, .43), (.16, .035, .08), P['iron'], bevel=.006, seg=1, rot=(0., -.45, -.6), group='Main')
    for i in range(4): cyl('Chip', (1.4 + R.uniform(-.4, .4), YF - .6 + R.uniform(-.3, .25), .01), R.uniform(.02, .04), .02, P['firewood'], axis='z', verts=5, bevel=.004, grain='z', group='Wood', detail=1)
    for _ in range(54):
        x, y = R.choice(((X1 + .22, R.uniform(YF, YB)), (X0 - .22, R.uniform(.4, YB)), (X0 - .22, R.uniform(YF, -1.55)), (R.uniform(X0, X1), YB + .22), (R.uniform(X0, -.65), YF - .2), (R.uniform(.95, X1), YF - .2)))
        FP.grass_tuft('Base_Weed', (x, y, 0.), R.randint(4, 8), R.uniform(.12, .32), P['grass'] if R.random() < .7 else P['dry'], R, lean=.3, detail=1, spread=.025)


def collision():
    V, F = [], []
    def prism(x0, x1, y0, y1, z0, z1):
        FP.hull_loft(V, F, [[world(*p) + (z,) for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))] for z in (z0, z1)])
    prism(X0 - .13, X1 + .13, YF - .13, YB + .13, 0., WTOP)
    prism(X0 - .55, X0 - .13, -DOOR_C - .72, -DOOR_C + .72, 0., PL / 2)
    prism(X0 - .55, X0 - .13, -1.95, -.95, 0., .6)                   # basket and split wood under the rack
    prism(-.65, 1.05, YF - .8, YF - .13, 0., .8)                    # the log stack
    prism(-1.8, -1.2, YF - .7, YF - .13, 0., .5)
    prism(1.15, 1.65, YF - .85, YF - .35, 0., .45)
    return V, F


def palette():
    P = H16.palette()
    tm = __import__('ti_mats')
    P['hide'] = tm.plain('QX_Hide', (.2, .12, .065), rough=.85, noise=.55, scale=30., bump=.6)
    P['meat'] = tm.plain('QX_Dried_Meat', (.17, .045, .028), rough=.55, noise=.45, scale=60., bump=.5)
    return P


def build(P):
    R = random.Random('H19'); Q.PL = PL; Q.FOOT_TOP = FOOT
    VR.configure(**ROOF)
    with xf(TURN):
        walls(P, R)
        def cell(kind, side, x, k, r):         # K3 / pack: thick yellow-green moss
            patch = math.sin(x * 1.6 + side * .7) * math.sin(k * .8 + x * .5 + side) + .5 * math.sin(x * 3.3 + k * 1.3)
            return (2 if patch > -.25 + r * .5 or (k < 3 and r < .6) else 3 if r > .88 else 1 if r < .25 else 0) + (4 if kind == 'roll' else 0)
        with xf(T(CX, CY, 0.)): QR.build(P, R, cell=cell)
        props(P, R)
        socket('Socket_Door', (X0 - .15, -DOOR_C, PL), rot=(0, 0, math.pi / 2))
    H4.lighten(P)
    S['collision_mesh'] = collision(); S['prop'] = dict(kind='qxh19')
    __import__('vl_house').occluded_uvw()


NOTE = ('青溪村 H19 溪西獵戶（工作包 2026-12-01 B 批）：7 × 5 m 地塊，一層，山牆朝溪做正面（落點圖紅邊），屋脊前後走向。K3、K5 都只看到遠處小屋；照工作包文字與三視圖 cand-1：'
        '瓦上黃綠苔多、雙扇舊木板門與厚木楣、門左格窗、門右牆上木架掛獸皮弓與乾肉、架下竹簍與劈柴；東側長邊一扇窗、窗下柴堆。屋頂接合同 H08（qx_roof.py），瓦用 QX2_RoofTiles。碰撞：屋體、踏石、柴堆、竹簍。')


def register(ASSETS):
    common = {k: v for k, v in ASSETS['H04_TreeYard'].items() if k not in ('zh', 'ver', 'palette', 'build', 'limit', 'box', 'ref', 'reference', 'slot_xy', 'rot_z_deg', 'note')}
    common.update(kind='qxh19', method=common['method'].replace('qx_h04.py on', 'qx_h19.py on qx_h16.py, qx_h05.py, qx_h04.py,'))
    ASSETS['H19_CreekHunter'] = dict(common, ver='v001', zh='青溪民居 H19 溪西獵戶', palette=palette, build=build, limit=(7., 5., 6.), box=((-3.5, -2.5, 0.), (3.5, 2.5, 6.)),
                                     ref='H19/H19-cand-1', reference='art/references/H19/ (AI three-view, Codex image_gen; proportions from the work pack)',
                                     slot_xy=(-65.71, -28.96), rot_z_deg=190.01, note=NOTE)


def qx_checks(aid, check, cfg):
    from vl_checks import _bvh
    body = _bvh([o for g, o in S['lods'][0].items() if not g.startswith('Detail_')])
    down = lambda x, y, z=12.: (lambda h: round(h[0].z, 3) if h else None)(body((x, y, z), (0, 0, -1)))
    hit = lambda p, d, ax: (lambda h: round(h[0][ax], 3) if h else None)(body(p, d))
    ridge = [down(0., y) for y in (X0 + .4, 0., X1 - .4)]                 # world: the ridge runs along y
    check('ridge_front_to_back', all(ridge) and max(ridge) - min(ridge) < .15 and min(ridge) > 3.8, {'ridge_top_m': ridge})
    ee = hit((12., -.5, ROOF['z0'] + ROOF['lift_eave']), (-1, 0, 0), 0)
    check('side_eave_overhang_about_1m', ee is not None and .85 < ee + YF < 1.1, {'side_eave_x_m': ee, 'side_wall_x_m': -YF})
    d = hit((DOOR_C + .2, -12., PL + .7), (0, 1, 0), 1); check('front_door_in_gable', d is not None and abs(d - X0) < .2, {'door_y_m': d})
    holes = [(round(x, 2), round(y, 2)) for y in [X0 + .1 + (X1 - X0 - .2) * i / 20 for i in range(21)] for x in [YF + (YB - YF) * j / 14 for j in range(15)] if (down(x, y) or 0) < 2.5]
    check('no_holes_in_roof', not holes, {'low_points': holes[:10]})
    return {'ridge_m': ridge}
