"""H26, the herb farmer north of the herb field (work pack 2026-12-01 B-150h, batch A). Lot 7 x 5 m at (-27, -44), front -Y (south-east,
towards the field), one storey.

E1 (front, 56 m): a shallow porch on two posts with a tiled roof, carved lattice double doors and a lattice window, a big round sieve and a
basket at the door, two long chilli strings and corn, a bamboo trellis with a climber beside it, a jar and a ladder. K2 (back, 32 m): a climber
over the plaster and a warm lattice window. E2 and P2 see it hidden. The rest by the chosen three-view, H26-cand-2: the trellis at the front's
west corner and another across the west gable.
Roof joinery qx_roof.py; parts and materials qx_house.py, qx_h04.py, qx_h05.py (lean-to porch, double door); walls as qx_h24.py.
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
X0, X1, YF, YB = -2.75, 2.75, -1.3, 1.3            # outer faces (a shallower house: the porch stays inside the 5 m lot)
CX, CY, PL, WTOP = 0., 0., .3, 3.1
FOOT = .6
ROOF = dict(z0=2.9, rise=1.45, depth_front=2.28, depth_back=2.28, xh=3.05, lift_eave=.06, lift_end=.02)
DOOR_X, DOOR_W, DOOR_H = .55, 1.35, 2.15
WIN_X = -1.45
PORCH_X, PORCH_W, PORCH_D = .75, 3.3, .92          # the porch: centre x, width, depth out from the wall


def under(x, y): return VR.z(x - CX, min(1., abs(y - CY) / ROOF['depth_front'])) + RF.UNDER_TOP - RF.UNDER_T


SPEC = {
    'Front': ((CX, YF), 0., X1 - X0, [(DOOR_X, DOOR_W, PL, DOOR_H, 'door2'), (WIN_X, .9, 1.15, 2.05, 'window')], 1),
    'Back': ((CX, YB), math.pi, X1 - X0, [(.45, 1.25, 1.05, 2.15, 'window')], 1),
    'East': ((X1, CY), math.pi / 2, YB - YF - 2 * WT - .02, [], 0),
    'West': ((X0, CY), -math.pi / 2, YB - YF - 2 * WT - .02, [], 0),
}
HOODS = {'Back': {'Win': (.45, 1.7, .5)}}         # cand-2: a small tiled hood over the back window


def door2(P, R, cx, w, head):
    """E1: carved double doors: H5's plank pair with a lattice over the upper half of each leaf and a sunk panel frame below."""
    H5.door2(P, R, cx, w, head)
    lw = w / 2 - .02; z0, z1 = PL + .06 + (head - PL) * .42, head - .14
    for s in (-1, 1):
        xc = cx + s * w / 4
        for x in (xc - lw / 2 + .04, xc + lw / 2 - .04): box('Leaf_Lattice_Stile', (x, .055, (z0 + z1) / 2), (.05, .03, z1 - z0), P['timber'], bevel=.004, seg=1, group='Wood', grain='z')
        for z in (z0, z1): box('Leaf_Lattice_Rail', (xc, .055, z), (lw - .04, .03, .05), P['timber'], bevel=.004, seg=1, group='Wood', grain='x')
        for j in range(1, 5): box('Leaf_Lattice_Bar', (xc - lw / 2 + .04 + j * (lw - .08) / 5, .057, (z0 + z1) / 2), (.018, .024, z1 - z0 - .05), P['timber'], bevel=0., group='Wood', grain='z', detail=1)
        for j in range(1, 7): box('Leaf_Lattice_Bar_Rail', (xc, .057, z0 + j * (z1 - z0) / 7), (lw - .1, .024, .018), P['timber'], bevel=0., group='Wood', grain='x', detail=1)
        za, zb = PL + .32, z0 - .2                                       # the sunk panel's frame below
        for z in (za, zb): box('Leaf_Panel_Rail', (xc, .058, z), (lw - .16, .026, .035), P['timber'], bevel=.003, seg=1, group='Wood', grain='x', detail=1)
        for x in (xc - lw / 2 + .08, xc + lw / 2 - .08): box('Leaf_Panel_Stile', (x, .058, (za + zb) / 2), (.035, .026, zb - za), P['timber'], bevel=.003, seg=1, group='Wood', grain='z', detail=1)


def walls(P, R):
    box('House_Core', (CX, CY, PL / 2 - .02), (X1 - X0 - .06, YB - YF - .06, PL - .04), P['mortar'], bevel=0., uvw=.12)
    for name, (c, ang, L, ops, lng) in SPEC.items():
        full = YB - YF if not lng else L
        with xf(T(c[0], c[1], 0.) @ RZ(ang)):
            slab(f'Wall_{name}', full - .004 if not lng else L - .02, ops, PL - .02, WTOP - (.14 if lng else 0.), 0., WT, P['plaster'], P['plaster_in'])
            box(f'Wall_Plate_{name}', (0., .1 if lng else .17, WTOP - .07), (L + (.14 if lng else -.2), .26, .14), P['timber'], bevel=.012, seg=2, group='Wood', grain='x')
            xa, xb = -full / 2 + .1, full / 2 - .1; spans = [(xa, xb, FOOT + .18)]
            for cx, w, sill, hd, kind in ops:
                if kind.startswith('door'): spans = [(xa, cx - w / 2 - .12, FOOT + .18), (cx - w / 2 - .12, cx + w / 2 + .12, PL), (cx + w / 2 + .12, xb, FOOT + .18)]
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
                    if kind == 'door2': door2(P, R, cx, w, hd)
                    else: Q.door1(P, R, cx, w, hd)
            for tag, (cx, w, dep) in HOODS.get(name, {}).items():      # cand-1: a small tiled hood over the door and over each lattice window
                hd = max(o[3] for o in ops if abs(o[0] - cx) < w / 2)
                H2.hood(P, R, f'{name}_{tag}', cx, hd + .05, W=w, dep=dep)
    k = 0
    for cx, cy, sx, sy in ((X0, YF, -1, -1), (X1, YF, 1, -1), (X0, YB, -1, 1), (X1, YB, 1, 1)):
        z = 0.; top = R.uniform(.7, 1.1); turn = R.randrange(2)
        while z < top:
            h = R.uniform(.2, .3); a, b = R.uniform(.36, .52), R.uniform(.24, .32)
            lx, ly = (a, b) if turn else (b, a); o = Q.foot_proud(z + h / 2) + R.uniform(.02, .035) if z < FOOT - .05 else R.uniform(.014, .02)
            H4.corner_stone((cx + sx * (o - lx / 2), cy + sy * (o - ly / 2), z + h / 2), (lx, ly, h + .004), R.choice(P['wall_stone']), random.Random(2600 + k))
            k += 1; z += h; turn = 1 - turn
    for nm, p0, p1, mat, t in (('Eave_Infill_Front', (X0 + .06, YF), (X1 - .06, YF), 'timber', .1), ('Eave_Infill_Back', (X1 - .06, YB), (X0 + .06, YB), 'timber', .1),
                               ('Gable_East', (X1, YF), (X1, YB), 'plaster', .16), ('Gable_West', (X0, YB), (X0, YF), 'plaster', .16)):
        Q.infill(P, nm, p0, p1, WTOP + (.0098 if mat == 'plaster' else 0.), P[mat], n=24, t=t, top=under)
    for x, sx in ((X0, -1), (X1, 1)):
        for y in (CY, CY - .8, CY + .8):
            box('Purlin_End', (x + sx * .09, y, under(x, y) - .2), (.3, .17, .19), P['timber'], bevel=.014, seg=2, group='Wood', grain='x')
        RF.sweep_box('Gable_Rake', [(x + sx * .06, y, under(x, y) - .001) for y in [YF + (YB - YF) * j / 16 for j in range(17)]], .16, .14, P['timber'], group='Wood', grain='y')


def trellis(P, R, tag, x0, x1, y, top, vines):
    """A bamboo trellis in a wall's local frame (face y = 0, out -y): poles and rails lashed square, a climber up it with pale flowers."""
    n = max(3, int((x1 - x0) / .32) + 1)
    for i in range(n):
        x = x0 + (x1 - x0) * i / (n - 1); along(f'{tag}_Pole', (x, y, 0.), (x + R.uniform(-.02, .02), y + .01, top + R.uniform(-.05, .05)), .017, P['pole'], verts=6, group='Main', grain='z')
    z = .4
    while z < top - .05:
        along(f'{tag}_Rail', (x0 - .08, y - .02, z), (x1 + .08, y - .02, z + R.uniform(-.02, .02)), .012, P['pole'], verts=6, group='Main', grain='x'); z += .4
    with xf(T(0., y + .02, 0.)):
        for k, (main, shoots) in enumerate(vines): H2.vine(P, R, f'{tag}_{k}', main, shoots)
    for i in range(6):
        H5.blooms(P, R, f'{tag}_Flowers_{i}', (R.uniform(x0, x1), y - .08, R.uniform(.3, top - .5) - .55), .4, n=6)


def props(P, R):
    rbox('Door_Step', (DOOR_X, YF - .33, PL / 4), (1.6, .46, PL / 2), P['stone'][0], r=.02, amp=.004, freq=3., hew=1, chips=1, seed=2630, div=.25, flat='zZ', group='Stone')
    with xf(T(PORCH_X, YF, 0.)): H5.lean(P, 'Porch', PORCH_W, PORCH_D, 2.85, 2.52, -PORCH_D + .1)
    with xf(T(0., YF, 0.)):                                          # cand-2: the trellis at the front's west corner
        trellis(P, R, 'Front_Trellis', -2.62, -2.08, -.28, 2.2, [([(-2.5, .03), (-2.3, .8), (-2.45, 1.5), (-2.25, 2.1)], [(1, [(-2.05, 1.1)]), (2, [(-2.6, 1.8)])]),
                                                                  ([(-2.15, .03), (-2.25, .9), (-2.1, 1.7)], [(1, [(-2.45, 1.3)])])])
    with xf(T(X0, CY, 0.) @ RZ(-math.pi / 2)):                       # cand-2: a trellis across the west gable (local x = -global y)
        trellis(P, R, 'Gable_Trellis', -.95, .95, -.3, 2.3, [([(-.7, .03), (-.5, .8), (-.8, 1.5), (-.4, 2.2)], [(1, [(-.1, 1.1), (.2, 1.3)]), (2, [(-.95, 1.9)])]),
                                                             ([(.6, .03), (.75, .9), (.5, 1.6), (.8, 2.2)], [(1, [(.2, .9)]), (2, [(.95, 1.8), (.3, 2.0)])])])
    with xf(T(CX, YB, 0.) @ RZ(math.pi)):                            # K2: the climber over the back wall round the window
        H2.vine(P, R, 'Back_A', [(-1.6, .03), (-1.4, .8), (-1.7, 1.5), (-1.2, 2.2), (-.4, 2.65), (.6, 2.75)], [(1, [(-2.1, 1.1), (-2.4, 1.5)]), (2, [(-.9, 1.4), (-.5, 1.7)]), (4, [(1.2, 2.5)]), (3, [(-2.0, 2.4)])])
        H2.vine(P, R, 'Back_B', [(1.5, .03), (1.7, .8), (1.4, 1.6), (1.8, 2.4)], [(1, [(2.2, 1.1)]), (2, [(2.3, 2.0), (2.5, 2.4)]), (3, [(1.1, 2.3)])])
        H2.vine(P, R, 'Back_C', [(2.55, .03), (2.45, 1.0), (2.6, 1.9)], [(1, [(2.2, 1.6)])])
    with xf(T(WIN_X, YF - .22, .02) @ RZ(.08)): bamboo_tray(P, (0., 0., .45), R=.42, tilt=math.radians(78))     # E1: the big sieve at the wall
    bamboo_basket(P, 'Door_Basket', (-.5, YF - .38, 0.), s=1.05); bamboo_basket(P, 'Small_Basket_0', (-.12, YF - .55, 0.), s=.55)
    bamboo_basket(P, 'Small_Basket_1', (1.45, YF - .62, .15), s=.5)
    yp = YF - .12                                                    # two long chilli strings left of the door, corn right of it
    for x in (-.45, -.22):
        cyl('Peg', (x, YF - .07, 2.42), .016, .14, P['timber'], axis='y', verts=8, group='Wood', detail=1)
        H4.chilli_string(P, (x, yp, 2.4), 1.2, R)
    cyl('Peg', (1.48, YF - .07, 2.42), .018, .16, P['timber'], axis='y', verts=8, group='Wood')
    for dx, dz in ((-.04, 2.38), (.05, 2.38), (0., 2.12), (-.02, 1.86)): H4.corn_bunch(P, (1.48 + dx, yp - .01, dz), R, n=4)
    for s in (-1, 1):                                                # a ladder leant on the wall
        along('Ladder_Rail', (1.95 + s * .19, YF - .62, 0.), (1.95 + s * .19, YF - .1, 2.05), .025, P['pole'], verts=8, group='Main', grain='z')
    for k in range(6):
        t = (k + .6) / 6.6; along('Ladder_Rung', (1.76, YF - .62 + .52 * t, 2.05 * t), (2.14, YF - .62 + .52 * t, 2.05 * t), .016, P['pole'], verts=6, group='Main', grain='x', detail=1)
    clay_jar(P, 'Door_Jar', (2.5, YF - .4, 0.), .72, lid=True, seed=5.3)
    H4.potted(P, R, 'Pot_0', (-.95, YF - .55, 0.), .7)
    for _ in range(56):
        x, y = R.choice(((X1 + .24, R.uniform(YF, YB)), (X0 - .45, R.uniform(YF, YB)), (R.uniform(X0, X1), YB + .22), (R.uniform(X0, X1), YF - .2)))
        if y < YF and (-.3 < x < 1.4 or -2.7 < x < -2.0): continue
        FP.grass_tuft('Base_Weed', (x, y, 0.), R.randint(4, 8), R.uniform(.12, .32), P['grass'] if R.random() < .7 else P['dry'], R, lean=.3, detail=1, spread=.025)


def collision():
    V, F = [], []
    def prism(x0, x1, y0, y1, z0, z1): FP.hull_loft(V, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    prism(X0 - .13, X1 + .13, YF - .13, YB + .13, 0., WTOP)
    prism(DOOR_X - .8, DOOR_X + .8, YF - .58, YF - .13, 0., PL / 2)
    yp = YF - PORCH_D + .1
    for x in (PORCH_X - PORCH_W / 2 + .12, PORCH_X + PORCH_W / 2 - .12): prism(x - .14, x + .14, yp - .14, yp + .14, 0., 2.3)   # porch posts
    prism(-2.72, -1.98, YF - .36, YF - .13, 0., 2.2)                  # the front trellis
    prism(X0 - .36, X0 - .13, -1.0, 1.0, 0., 2.3)                     # the gable trellis
    prism(-1.95, -.95, YF - .5, YF - .13, 0., .9)                     # the sieve
    prism(-.95, .15, YF - .72, YF - .13, 0., .55)                     # baskets and pot
    prism(1.7, 2.85, YF - .75, YF - .13, 0., .8)                      # ladder foot and jar
    return V, F


def build(P):
    R = random.Random('H26'); Q.PL = PL; Q.FOOT_TOP = FOOT
    VR.configure(**ROOF)
    walls(P, R)
    def cell(kind, side, x, k, r):         # K2, E1: old dark tiles, mossy
        patch = math.sin(x * 1.5 + side * .8) * math.sin(k * .8 + x * .6 + side) + .5 * math.sin(x * 3.6 + k * 1.2)
        return (2 if patch > .4 + r * .45 or (k < 2 and r < .4) else 3 if r > .9 else 1 if r < .33 else 0) + (4 if kind == 'roll' else 0)
    with xf(T(CX, CY, 0.)): QR.build(P, R, cell=cell)
    props(P, R); H4.lighten(P)
    socket('Socket_Door', (DOOR_X, YF - .15, PL), rot=(0, 0, math.pi))
    S['collision_mesh'] = collision(); S['prop'] = dict(kind='qxh26')
    __import__('vl_house').occluded_uvw()


NOTE = ('青溪村 H26 藥田北藥農（工作包 2026-12-01 A 批）：7 × 5 m 地塊，一層，屋脊順長邊，正面朝藥田（東南）。E1（56 m）：淺前廊兩柱瓦簷、雙扇雕花格門與格窗、門口大竹篩與竹籃、兩長串辣椒與玉米、竹架爬藤、陶甕與竹梯（照做）。'
        'K2 背面（32 m）：爬藤沿牆、一扇暖光格窗（照做）。E2、P2 被擋住。其餘照三視圖 cand-2：正面西角與西山牆各一座竹架爬藤。房子進深縮到 2.6 m，前廊才收得進 5 m 地塊。'
        '屋頂接合同 H08（qx_roof.py），瓦用 QX2_RoofTiles。碰撞：屋體、門階、廊柱、兩座竹架、竹篩、竹籃花盆、竹梯與陶甕。')


def register(ASSETS):
    common = {k: v for k, v in ASSETS['H04_TreeYard'].items() if k not in ('zh', 'ver', 'palette', 'build', 'limit', 'box', 'ref', 'reference', 'slot_xy', 'rot_z_deg', 'note')}
    common.update(kind='qxh26', method=common['method'].replace('qx_h04.py on', 'qx_h26.py on qx_h24.py, qx_h02.py, qx_h05.py, qx_h04.py,'))
    ASSETS['H26_HerbFarmer'] = dict(common, ver='v001', zh='青溪民居 H26 藥田北藥農', palette=H5.palette, build=build, limit=(7., 5., 6.), box=((-3.5, -2.5, 0.), (3.5, 2.5, 6.)),
                                    ref='H26/H26-cand-2', reference='art/references/H26/ (AI three-view, Codex image_gen; proportions from the work pack)',
                                    slot_xy=(-27., -44.), rot_z_deg=22.62, note=NOTE)


def qx_checks(aid, check, cfg):
    from vl_checks import _bvh
    body = _bvh([o for g, o in S['lods'][0].items() if not g.startswith('Detail_')])
    down = lambda x, y, z=12.: (lambda h: round(h[0].z, 3) if h else None)(body((x, y, z), (0, 0, -1)))
    hit = lambda p, d, ax: (lambda h: round(h[0][ax], 3) if h else None)(body(p, d))
    ridge = [down(x, CY) for x in (X0 + .4, CX + .3, X1 - .4)]
    check('ridge_along_front', all(ridge) and max(ridge) - min(ridge) < .15 and min(ridge) > 4.2, {'ridge_top_m': ridge})
    ee = hit((2.2, 12., ROOF['z0'] + ROOF['lift_eave']), (0, -1, 0), 1)
    check('back_eave_overhang_about_1m', ee is not None and .9 < ee - YB < 1.12, {'back_eave_y_m': ee, 'back_wall_y_m': YB})
    d = hit((DOOR_X + .3, -12., PL + 1.), (0, 1, 0), 1); check('front_door', d is not None and abs(d - YF) < .2, {'door_y_m': d})
    pz = down(PORCH_X, YF - .5, 2.8); check('porch_roof_over_door', pz is not None and 2.4 < pz < 2.95, {'porch_top_m': pz})
    tr = hit((-8., 0., 1.2), (1, 0, 0), 0); check('gable_trellis', tr is not None and X0 - .45 < tr < X0 - .1, {'trellis_x_m': tr})
    holes = [(round(x, 2), round(y, 2)) for x in [X0 + .1 + (X1 - X0 - .2) * i / 24 for i in range(25)] for y in [YF + (YB - YF) * j / 14 for j in range(15)] if (down(x, y) or 0) < 2.7]
    check('no_holes_in_roof', not holes, {'low_points': holes[:10]})
    return {'ridge_m': ridge}
