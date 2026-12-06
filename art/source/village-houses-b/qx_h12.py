"""H12, lane 5 (work pack 2026-12-01 B-150h, batch A). Lot 8 x 6 m at (25.16, -68.1), front -Y (south-east, to the lane), two storeys.

H3 sees it close (30 m, nothing in between on the placement plan): upstairs a wide lattice window with both leaves swung open and a pot of
flowers on the sill, a small window beside it; along the ground floor's front a tiled lean-to on bracketed beams with two lanterns under it,
a lattice window and a plank door. The pack's table says one storey; its text and H3 say two, which this follows. H2 (back corner): a
round sieve on the wall, a bamboo trellis with a flowering gourd vine. A2: two big jars at the door, herbs on the wall. Rest: H12-cand-1.
Roof joinery qx_roof.py; parts and materials qx_house.py, qx_h04.py, qx_h05.py; walls as qx_h17.py; vine and hood as qx_h02.py.
"""
import math, random
from mathutils import Vector
from ti_core import S, box, mesh, socket, xf, T, RZ, cyl, lathe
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
from vh_court import along, slab, clay_jar, bamboo_tray, bamboo_basket

WT = .3
X0, X1, YF, YB = -3.0, 3.0, -1.45, 1.45          # outer faces
CX, CY, PL, WTOP = 0., 0., .3, 5.25
FOOT = .7
FLOOR = 3.0                                        # the upper floor's beam line
ROOF = dict(z0=5.05, rise=1.6, depth_front=2.45, depth_back=2.45, xh=3.33, lift_eave=.06, lift_end=.02)
DOOR_X, DOOR_W, DOOR_H = .65, 1.0, 2.15
UP_S, UP_H = 3.6, 4.5                              # upper windows' sill and head
WIDE_X, WIDE_W = .75, 1.6                          # H3: the wide upper window, its two leaves open, a pot on the sill
HOOD_HEAD = 2.25                                   # the lean-to along the ground floor's front


def under(x, y): return VR.z(x - CX, min(1., abs(y - CY) / ROOF['depth_front'])) + RF.UNDER_TOP - RF.UNDER_T


SPEC = {
    'Front': ((CX, YF), 0., X1 - X0, [(DOOR_X, DOOR_W, PL, DOOR_H, 'door'), (-1.65, 1.15, 1.05, 2.05, 'window'),
                                       (-1.9, .8, UP_S + .05, UP_H - .05, 'window'), (WIDE_X, WIDE_W, UP_S, UP_H, 'window')], 1),
    'Back': ((CX, YB), math.pi, X1 - X0, [(-1.2, .8, UP_S + .05, UP_H - .05, 'window')], 1),
    'East': ((X1, CY), math.pi / 2, YB - YF - 2 * WT - .02, [(0., .7, 1.25, 2.05, 'window'), (0., .7, UP_S, UP_H - .05, 'window')], 0),
    'West': ((X0, CY), -math.pi / 2, YB - YF - 2 * WT - .02, [(0., .7, 1.25, 2.05, 'window'), (0., .7, UP_S, UP_H - .05, 'window')], 0),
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
            if name == 'Front':     # H3: one lean-to along the ground floor's front on bracketed beams, two lanterns under it
                H2.hood(P, R, 'Front', 0., HOOD_HEAD, W=X1 - X0 - .3, dep=.95)
                z_wall, z_out = HOOD_HEAD + .55, HOOD_HEAD + .3; dep = .95; slope = math.atan2(z_wall - z_out, dep)
                for x in (-1.0, 1.55):
                    box('Hood_Beam', (x, -dep / 2 - .02, (z_wall + z_out) / 2 - .1), (.09, dep + .12, .11), P['timber'], bevel=.008, seg=2, rot=(slope, 0, 0), group='Wood', grain='y')
                    along('Hood_Brace', (x, -.02, z_out - .69), (x, -dep + .15, z_out - .14), .042, P['timber'], verts=6, group='Wood', grain='z')
                for x in (-.15, 1.6): H5.lantern(P, (x, -.72, z_out - .12), r=.15)
                # the wide upper window's two leaves, swung out flat against the wall's face at about 70 degrees
                for e in (-1, 1):
                    hx = WIDE_X + e * (WIDE_W / 2 + .06); lw = WIDE_W / 2 - .02; a = e * math.radians(68)
                    with xf(T(hx, -.1, 0.) @ RZ(a)):
                        cx_ = -e * lw / 2; zc = (UP_S + UP_H) / 2; hh = UP_H - UP_S - .04
                        for x in (cx_ - lw / 2 + .03, cx_ + lw / 2 - .03): box('Leaf_Stile', (x, 0., zc), (.05, .04, hh), P['timber'], bevel=.006, seg=1, group='Wood', grain='z')
                        for z in (UP_S + .05, UP_H - .05, UP_S + hh * .3): box('Leaf_Rail', (cx_, 0., z), (lw, .04, .05), P['timber'], bevel=.006, seg=1, group='Wood', grain='x')
                        box('Leaf_Panel', (cx_, .005, UP_S + hh * .15 + .03), (lw - .06, .02, hh * .26), P['door'], bevel=.003, seg=1, group='Wood', grain='x')
                        for j in range(1, 4): box('Leaf_Bar', (cx_ - lw / 2 + j * lw / 4, 0., UP_S + hh * .65), (.018, .026, hh * .66), P['timber'], bevel=0., group='Wood', grain='z', detail=1)
                        for j in range(1, 5): box('Leaf_Bar_Rail', (cx_, 0., UP_S + hh * .3 + j * hh * .66 / 5), (lw - .06, .026, .018), P['timber'], bevel=0., group='Wood', grain='x', detail=1)
                H4.potted(P, R, 'Sill_Pot', (WIDE_X + .1, -.1, UP_S + .01), .7); H5.blooms(P, R, 'Sill_Pot_Flowers', (WIDE_X + .1, -.1, UP_S + .01), .7, n=16)
    k = 0
    for cx, cy, sx, sy in ((X0, YF, -1, -1), (X1, YF, 1, -1), (X0, YB, -1, 1), (X1, YB, 1, 1)):
        z = 0.; top = R.uniform(.8, 1.2); turn = R.randrange(2)
        while z < top:
            h = R.uniform(.2, .3); a, b = R.uniform(.36, .52), R.uniform(.24, .32)
            lx, ly = (a, b) if turn else (b, a); o = Q.foot_proud(z + h / 2) + R.uniform(.02, .035) if z < FOOT - .05 else R.uniform(.014, .02)
            H4.corner_stone((cx + sx * (o - lx / 2), cy + sy * (o - ly / 2), z + h / 2), (lx, ly, h + .004), R.choice(P['wall_stone']), random.Random(1250 + k))
            k += 1; z += h; turn = 1 - turn
    for nm, p0, p1, mat, t in (('Eave_Infill_Front', (X0 + .06, YF), (X1 - .06, YF), 'timber', .1), ('Eave_Infill_Back', (X1 - .06, YB), (X0 + .06, YB), 'timber', .1),
                               ('Gable_East', (X1, YF), (X1, YB), 'plaster', .16), ('Gable_West', (X0, YB), (X0, YF), 'plaster', .16)):
        Q.infill(P, nm, p0, p1, WTOP + (.0098 if mat == 'plaster' else 0.), P[mat], n=24, t=t, top=under)
    for x, sx in ((X0, -1), (X1, 1)):
        for y in (CY, CY - .85, CY + .85):
            box('Purlin_End', (x + sx * .09, y, under(x, y) - .2), (.3, .17, .19), P['timber'], bevel=.014, seg=2, group='Wood', grain='x')
        RF.sweep_box('Gable_Rake', [(x + sx * .06, y, under(x, y) - .001) for y in [YF + (YB - YF) * j / 16 for j in range(17)]], .16, .14, P['timber'], group='Wood', grain='y')


def trellis(P, R):
    """H2: on the back wall a round sieve hung on a peg, and at its foot a bamboo trellis with a gourd vine, yellow flowers, two gourds."""
    with xf(T(CX, YB, 0.) @ RZ(math.pi)):                                 # the back wall's frame: local -y out of the wall
        cyl('Peg', (-1.9, -.06, 1.92), .018, .16, P['timber'], axis='y', verts=8, group='Wood')
        with xf(T(-1.9, -.12, 1.55)): bamboo_tray(P, (0., 0., 0.), R=.36, tilt=math.radians(88))
        xa, xb, y = -.9, 1.9, -.38
        for i in range(6):
            x = xa + (xb - xa) * i / 5; along('Trellis_Pole', (x, y, 0.), (x + R.uniform(-.03, .03), y + .02, 1.75 + R.uniform(-.06, .06)), .018, P['pole'], verts=6, group='Main', grain='z')
        for z in (.45, .9, 1.35, 1.7): along('Trellis_Rail', (xa - .1, y - .02, z), (xb + .1, y - .02, z + R.uniform(-.03, .03)), .013, P['pole'], verts=6, group='Main', grain='x')
        with xf(T(0., y + .01, 0.)):
            H2.vine(P, R, 'Gourd_A', [(-.75, .03), (-.6, .5), (-.8, .95), (-.4, 1.3), (.1, 1.42)], [(1, [(-.3, .7), (.05, .85)]), (2, [(-1.0, 1.2)]), (3, [(-.1, 1.0)])])
            H2.vine(P, R, 'Gourd_B', [(.9, .03), (1.05, .55), (.8, 1.0), (1.2, 1.3), (1.7, 1.4)], [(1, [(.5, .7), (.25, .9)]), (2, [(1.5, .85), (1.8, 1.0)]), (3, [(.6, 1.35)])])
        for i, (x, z) in enumerate(((-.5, .62), (.3, 1.0), (1.1, .7), (1.5, 1.15), (-.85, 1.1))):
            H5.blooms(dict(P, flower=P['squash_flower']), R, f'Gourd_Flower_{i}', (x, y - .06, z - .55), .4, n=5)
        for x, z in ((-.2, .55), (1.3, .45)):
            lathe('Gourd', [(0., 0.), (.03, -.02), (.055, -.09), (.06, -.17), (.045, -.24), (0., -.26)], (x, y - .06, z), P['gourd'], seg=12, uvw=.9, detail=1)


def props(P, R):
    rbox('Door_Step', (DOOR_X, YF - .33, PL / 4), (1.25, .46, PL / 2), P['stone'][0], r=.02, amp=.004, freq=3., hew=1, chips=1, seed=1230, div=.25, flat='zZ', group='Stone')
    clay_jar(P, 'Door_Jar_0', (1.75, YF - .45, 0.), .82, lid=True, seed=1.3); clay_jar(P, 'Door_Jar_1', (2.35, YF - .42, 0.), .62, lid=False, seed=2.9)
    cyl('Peg', (1.45, YF - .07, 1.95), .018, .16, P['timber'], axis='y', verts=8, group='Wood')
    Q.herb_bundle(P, 'Wall_Herb', (1.45, YF - .14, 1.94), .62, P['herb_green'], R, w=.2)
    H4.potted(P, R, 'Pot_0', (-2.6, YF - .38, 0.), 1.); H5.blooms(P, R, 'Pot_0_Flowers', (-2.6, YF - .38, 0.), 1.)
    trellis(P, R)
    for _ in range(50):
        x, y = R.choice(((X1 + .24, R.uniform(YF, YB)), (X0 - .24, R.uniform(YF, YB)), (R.uniform(X0, X1), YF - .2)))
        if abs(x - DOOR_X) < .75 and y < YF: continue
        FP.grass_tuft('Base_Weed', (x, y, 0.), R.randint(4, 8), R.uniform(.12, .32), P['grass'] if R.random() < .7 else P['dry'], R, lean=.3, detail=1, spread=.025)


def collision():
    V, F = [], []
    def prism(x0, x1, y0, y1, z0, z1): FP.hull_loft(V, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    prism(X0 - .13, X1 + .13, YF - .13, YB + .13, 0., WTOP)
    prism(DOOR_X - .64, DOOR_X + .64, YF - .58, YF - .13, 0., PL / 2)
    prism(1.3, 2.7, YF - .9, YF - .13, 0., .8)                       # the two big jars
    prism(-3.0, -2.2, YF - .62, YF - .13, 0., .45)
    prism(-1.95, 1.05, YB + .13, YB + .5, 0., 1.8)                   # the trellis (local back frame turned: x -> -x)
    return V, F


def palette():
    P = H5.palette()
    P['squash_flower'] = Q.cm.weed_leaf('Squash_Flower', (.55, .38, .03), (.82, .62, .08), (.95, .8, .2))
    P['gourd'] = Q.cm.weed_leaf('Gourd_Green', (.12, .2, .06), (.22, .32, .1), (.4, .45, .18))
    return P


def build(P):
    R = random.Random('H12'); Q.PL = PL; Q.FOOT_TOP = FOOT
    VR.configure(**ROOF)
    walls(P, R)
    def cell(kind, side, x, k, r):         # H3: dark tiles, light moss
        patch = math.sin(x * 1.5 + side * .9) * math.sin(k * .7 + x * .5 + side) + .5 * math.sin(x * 3.3 + k * 1.1)
        return (2 if patch > .7 + r * .45 or (k < 2 and r < .25) else 3 if r > .88 else 1 if r < .34 else 0) + (4 if kind == 'roll' else 0)
    with xf(T(CX, CY, 0.)): QR.build(P, R, cell=cell)
    props(P, R); H4.lighten(P)
    socket('Socket_Door', (DOOR_X, YF - .15, PL), rot=(0, 0, math.pi))
    S['collision_mesh'] = collision(); S['prop'] = dict(kind='qxh12')
    __import__('vl_house').occluded_uvw()


NOTE = ('青溪村 H12 巷5（工作包 2026-12-01 A 批）：8 × 6 m 地塊，兩層（工作包文字與 H3 畫面都是兩層；落點表寫 1 層，照文字與設計圖），屋脊順長邊，正面朝東南。'
        'H3 近景（30 m，無遮擋）：二樓一扇寬格窗兩扇窗扇外開、窗台盆花，旁一扇小格窗；一樓整道瓦披簷、木斜撐、簷下兩盞燈籠、格窗與木門（照做；依落點 H3 看的是東山牆，畫面是長邊，照工作包做成正面）。'
        'H2 側背面：牆上圓竹篩、牆腳竹架瓜藤開黃花（做在背面）。A2：門口兩個大甕、牆上掛草藥。其餘照三視圖 cand-1。屋頂接合同 H08（qx_roof.py），瓦用 QX2_RoofTiles。碰撞：屋體、門階、大甕、盆栽、瓜架。')


def register(ASSETS):
    common = {k: v for k, v in ASSETS['H04_TreeYard'].items() if k not in ('zh', 'ver', 'palette', 'build', 'limit', 'box', 'ref', 'reference', 'slot_xy', 'rot_z_deg', 'note')}
    common.update(kind='qxh12', method=common['method'].replace('qx_h04.py on', 'qx_h12.py on qx_h17.py, qx_h02.py, qx_h05.py, qx_h04.py,'))
    ASSETS['H12_Lane5'] = dict(common, ver='v002', zh='青溪民居 H12 巷5', palette=palette, build=build, limit=(8., 6., 8.), box=((-4., -3., 0.), (4., 3., 8.)),
                               ref='H12/H12-cand-1', reference='art/references/H12/ (AI three-view, Codex image_gen; proportions from the work pack)',
                               slot_xy=(25.16, -68.1), rot_z_deg=57.3, note=NOTE)


def qx_checks(aid, check, cfg):
    from vl_checks import _bvh
    body = _bvh([o for g, o in S['lods'][0].items() if not g.startswith('Detail_')])
    down = lambda x, y, z=12.: (lambda h: round(h[0].z, 3) if h else None)(body((x, y, z), (0, 0, -1)))
    hit = lambda p, d, ax: (lambda h: round(h[0][ax], 3) if h else None)(body(p, d))
    ridge = [down(x, CY) for x in (X0 + .4, CX + .3, X1 - .4)]
    check('ridge_along_front', all(ridge) and max(ridge) - min(ridge) < .15 and min(ridge) > 6.3, {'ridge_top_m': ridge})
    ee = hit((-2., 12., ROOF['z0'] + ROOF['lift_eave']), (0, -1, 0), 1)
    check('back_eave_overhang_about_1m', ee is not None and .9 < ee - YB < 1.12, {'back_eave_y_m': ee, 'back_wall_y_m': YB})
    d = hit((DOOR_X + .2, -12., PL + .7), (0, 1, 0), 1); check('front_door', d is not None and abs(d - YF) < .2, {'door_y_m': d})
    hz = down(-.5, YF - .5, 4.); check('lean_to_over_ground_floor', hz is not None and HOOD_HEAD + .25 < hz < HOOD_HEAD + .8, {'lean_to_top_m': hz})
    u = hit((-1.9, -12., (UP_S + UP_H) / 2), (0, 1, 0), 1); check('upper_window_on_second_floor', u is not None and abs(u - YF) < .25, {'upper_window_y_m': u})
    holes = [(round(x, 2), round(y, 2)) for x in [X0 + .1 + (X1 - X0 - .2) * i / 24 for i in range(25)] for y in [YF + (YB - YF) * j / 14 for j in range(15)] if (down(x, y) or 0) < 5.]
    check('no_holes_in_roof', not holes, {'low_points': holes[:10]})
    return {'ridge_m': ridge}
