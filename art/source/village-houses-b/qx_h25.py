"""H25, the yard house north-east of the village (work pack 2026-12-01 B-150h, batch B). Lot 8 x 6 m at (36, 20), front -Y.

No concept view shows it: on the placement plan N1's and H1's boxes fall on near houses, P4's on a foreground lantern, and P1 sees it
only far off, past the tree (a one-storey house, a door, potted flowers, a stone bench). The pack's text says "a yard, distant", so: a
low one-room house, ridge along its length, a shallow front yard inside waist-high dry-stone walls with an open gateway, flowers, a
bench, a sieve on a stand; the chosen three-view for the rest. Roof joinery qx_roof.py; parts and materials qx_house.py, qx_h04.py,
qx_h05.py.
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
X0, X1, YF, YB = -2.9, 2.7, -.95, 1.95             # outer faces
CX, CY, PL, WTOP = -.1, .5, .3, 2.95
FOOT = .62
ROOF = dict(z0=2.75, rise=1.5, depth_front=2.43, depth_back=2.43, xh=3.13, lift_eave=.06, lift_end=.02)
DOOR_X, DOOR_W, DOOR_H = 1.0, .95, 2.15
WIN_X = -1.25
YW, XW0, XW1, WH, WTH = -2.72, X0 + .16, X1 - .16, .8, .38   # yard walls: front line, side lines, height, thickness
GATE = (DOOR_X - .62, DOOR_X + .62)


def under(x, y): return VR.z(x - CX, min(1., abs(y - CY) / ROOF['depth_front'])) + RF.UNDER_TOP - RF.UNDER_T


SPEC = {
    'Front': ((CX, YF), 0., X1 - X0, [(DOOR_X - CX, DOOR_W, PL, DOOR_H, 'door'), (WIN_X - CX, 1.2, 1.05, 2.05, 'window')], 1),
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
            if name == 'Front': Q.door_hood(P, R, DOOR_X - CX, DOOR_H, W=1.5, dep=.55)
    k = 0
    for cx, cy, sx, sy in ((X0, YF, -1, -1), (X1, YF, 1, -1), (X0, YB, -1, 1), (X1, YB, 1, 1)):
        z = 0.; top = R.uniform(.7, 1.1); turn = R.randrange(2)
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


def yard_wall(P, R, name, p0, p1, end0=True, end1=True):
    """A free-standing dry-stone wall from p0 to p1 (centre line): a mortar core, field stones on both faces, flat cap stones."""
    (ax, ay), (bx, by) = p0, p1; L = math.hypot(bx - ax, by - ay); ang = math.atan2(by - ay, bx - ax)
    with xf(T((ax + bx) / 2, (ay + by) / 2, 0.) @ RZ(ang)):
        box(f'{name}_Core', (0., 0., (WH - .1) / 2), (L - .06, WTH - .12, WH - .1), P['mortar'], bevel=0., uvw=.2, group='Stone')
        prf = lambda z: .045 - .02 * min(1., z / WH)
        for side, M in (('A', T(0., -WTH / 2 + .05, 0.)), ('B', T(0., WTH / 2 - .05, 0.) @ RZ(math.pi))):
            with xf(M): QB.panel(f'{name}_Stone_{side}', R, -L / 2 + .02, L / 2 - .02, 0., WH - .1, P['wall_stone'], prf, size=(.3, .16))
        for e, on in ((-1, end0), (1, end1)):
            if on:
                with xf(T(e * (L / 2 - .05), 0., 0.) @ RZ(-e * math.pi / 2)): QB.panel(f'{name}_End', R, -WTH / 2 + .03, WTH / 2 - .03, 0., WH - .1, P['wall_stone'], prf, size=(.24, .16))
        x = -L / 2 + .02; i = 0
        while x < L / 2 - .05:
            w = min(R.uniform(.34, .5), L / 2 - x); h = R.uniform(.08, .11)
            rbox(f'{name}_Cap', (x + w / 2, R.uniform(-.02, .02), WH - .1 + h / 2), (w - .025, WTH + R.uniform(.0, .05), h), R.choice(P['stone']),
                 r=.03, amp=.012, freq=2.6, hew=1, chips=2, seed=700 + i + len(name) * 31, div=.22, flat='z', group='Stone')
            x += w; i += 1


def yard(P, R):
    yard_wall(P, R, 'Yard_Wall_Front_W', (XW0 - WTH / 2, YW), (GATE[0], YW))
    yard_wall(P, R, 'Yard_Wall_Front_E', (GATE[1], YW), (XW1 + WTH / 2, YW))
    yard_wall(P, R, 'Yard_Wall_West', (XW0, YF - .05), (XW0, YW + WTH / 2), end0=True, end1=False)
    yard_wall(P, R, 'Yard_Wall_East', (XW1, YW + WTH / 2), (XW1, YF - .05), end0=False, end1=True)
    rbox('Gate_Sill', (DOOR_X, YW, .03), (GATE[1] - GATE[0], WTH, .06), P['stone'][0], r=.02, amp=.006, freq=3., hew=1, chips=1, seed=771, div=.25, flat='zZ', group='Stone')
    box('Yard_Floor', ((XW0 + XW1) / 2, (YW + YF) / 2, .01), (XW1 - XW0 - WTH, YF - YW - WTH / 2 - .02, .02), P['shed_earth'], bevel=.005, seg=1, uvw=.3)
    for j, (yy, w) in enumerate(((YF - .62, 1.45), (YF - .22, 1.25))):     # two steps at the door
        h = PL * (1 + j) / 2 - .02
        for half, (a, b) in ((0, (-w / 2, .08)), (1, (.08, w / 2))):
            rbox('Step', (DOOR_X + (a + b) / 2, yy, h / 2), (b - a - .014, .4, h), R.choice(P['wall_stone']), r=.03, amp=.008, freq=3., hew=1, chips=1, seed=320 + j * 2 + half, div=.25, flat='zZ', group='Stone')

    bx, by = WIN_X, YW + .5                             # stone bench along the front wall, under the window line
    for x in (bx - .5, bx + .5): rbox('Bench_Leg', (x, by, .18), (.22, .32, .36), P['stone'][1], r=.025, amp=.008, freq=3., hew=1, chips=1, seed=int(x * 10) + 640, div=.25, flat='zZ', group='Stone')
    rbox('Bench_Top', (bx, by, .41), (1.45, .4, .11), P['stone'][0], r=.025, amp=.008, freq=3., hew=1, chips=2, seed=650, div=.25, flat='zZ', group='Stone')
    H5.hydrangea(P, R, 'Yard_Hydrangea_0', (-2.3, YF - .5, 0.), 1.); H5.hydrangea(P, R, 'Yard_Hydrangea_1', (2.2, YW + .5, 0.), .9, heads=7)
    for i, (x, y, s) in enumerate(((-1.65, YF - .42, .95), (.1, YF - .42, 1.05), (2.15, YF - .4, .9))): H4.potted(P, R, f'Pot_{i}', (x, y, 0.), s)
    H5.blooms(P, R, 'Pot_1_Flowers', (.1, YF - .42, 0.), 1.05); H5.blooms(P, R, 'Pot_2_Flowers', (2.15, YF - .4, 0.), .9)
    H4.potted(P, R, 'Pot_3', (.45, YW + .5, 0.), 1.1); H5.blooms(P, R, 'Pot_3_Flowers', (.45, YW + .5, 0.), 1.1)
    clay_jar(P, 'Yard_Jar', (-.55, YF - .4, 0.), .6, lid=True, seed=1.4)
    sx, sy = 1.95, YF - 1.12                             # a sieve on a three-legged stand
    for q in range(3):
        a = q * math.tau / 3 + .4; along('Sieve_Leg', (sx + math.cos(a) * .36, sy + math.sin(a) * .36, 0.), (sx + math.cos(a) * .18, sy + math.sin(a) * .18, .74), .02, P['pole'], verts=6, group='Main', grain='z')
    bamboo_tray(P, (sx, sy, .76), R=.42, tilt=0.)
    with xf(T(X0 - .16, .85, 0.) @ RZ(-math.pi / 2)):   # firewood along the west gable
        for ys in (-.08, -.36): along('Firewood_Sleeper', (-.8, ys, .031), (.8, ys, .031), .03, P['timber'], verts=8, group='Wood', grain='x')
        for x in (-.8, .8): box('Rack_Stake', (x, -.22, .55), (.06, .06, 1.1), P['timber'], bevel=.006, seg=1, group='Wood', grain='z')
        vw.stack('Firewood', -.75, .75, 0., 0., .065, .9, P['firewood'], R, R=(.07, .095), L=.42, stagger=True, cut=.015, uvw=1.2)
    zb = 2.2                                            # a chilli string by the window
    cyl('Peg', (WIN_X - .78, YF - .07, zb), .018, .16, P['timber'], axis='y', verts=8, group='Wood')
    H4.chilli_string(P, (WIN_X - .78, YF - .15, zb - .01), .85, R)
    bamboo_basket(P, 'Back_Basket', (1.3, YB + .4, 0.), s=1.)
    clay_jar(P, 'Back_Jar', (1.9, YB + .4, 0.), .6, lid=False, seed=5.)
    for _ in range(46):
        x, y = R.choice(((X1 + .24, R.uniform(YF, YB)), (R.uniform(X0, X1), YB + .22), (XW0 - WTH / 2 - .08, R.uniform(YW, YF)), (XW1 + WTH / 2 + .08, R.uniform(YW, YF)), (R.uniform(XW0 + .3, XW1 - .3), YW + WTH / 2 + .08)))
        FP.grass_tuft('Base_Weed', (x, y, 0.), R.randint(4, 8), R.uniform(.12, .3), P['grass'] if R.random() < .7 else P['dry'], R, lean=.3, detail=1, spread=.025)


def collision():
    V, F = [], []
    def prism(x0, x1, y0, y1, z0, z1): FP.hull_loft(V, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    prism(X0 - .13, X1 + .13, YF - .13, YB + .13, 0., WTOP)
    prism(DOOR_X - .725, DOOR_X + .725, YF - .82, YF - .13, 0., PL / 2 - .02); prism(DOOR_X - .625, DOOR_X + .625, YF - .42, YF - .13, 0., PL - .02)
    t = WTH / 2 + .05
    prism(XW0 - t, GATE[0] + .02, YW - t, YW + t, 0., WH + .1); prism(GATE[1] - .02, XW1 + t, YW - t, YW + t, 0., WH + .1)
    prism(XW0 - t, XW0 + t, YW, YF - .05, 0., WH + .05); prism(XW1 - t, XW1 + t, YW, YF - .05, 0., WH + .05)
    prism(WIN_X - .75, WIN_X + .75, YW + .28, YW + .72, 0., .47); prism(.2, .7, YW + .25, YW + .75, 0., .4)
    prism(-2.75, .45, YF - .7, YF - .13, 0., .5); prism(1.75, 2.55, YF - .62, YF - .13, 0., .45)
    prism(1.55, 2.4, YF - 1.55, YF - .7, 0., .8); prism(1.85, 2.55, YW + .2, YW + .85, 0., .6)
    prism(X0 - .62, X0 - .13, .0, 1.7, 0., 1.0)
    prism(.9, 2.3, YB + .13, YB + .68, 0., .5)
    return V, F


def build(P):
    R = random.Random('H25'); Q.PL = PL; Q.FOOT_TOP = FOOT
    VR.configure(**ROOF)
    walls(P, R)
    def cell(kind, side, x, k, r):
        patch = math.sin(x * 1.7 + side * .9) * math.sin(k * .75 + x * .6 + side) + .5 * math.sin(x * 4.1 + k * 1.3)
        return (2 if patch > .5 + r * .5 or (k < 2 and r < .22) else 3 if r > .88 else 1 if r < .36 else 0) + (4 if kind == 'roll' else 0)
    with xf(T(CX, CY, 0.)): QR.build(P, R, cell=cell)
    yard(P, R); H4.lighten(P)
    socket('Socket_Door', (DOOR_X, YF - .15, PL), rot=(0, 0, math.pi)); socket('Socket_Gate', (DOOR_X, YW, 0.), rot=(0, 0, math.pi))
    S['collision_mesh'] = collision(); S['prop'] = dict(kind='qxh25')
    __import__('vl_house').occluded_uvw()


NOTE = ('青溪村 H25 東北院子（工作包 2026-12-01 B 批）：8 × 6 m 地塊，一層，屋脊順長邊。設計圖沒有清楚看到這棟（N1、H1 框落在近處別棟，P4 是前景燈籠，P1 只見遠景），照工作包文字與三視圖：'
        '屋前淺院、三面齊腰乾砌亂石矮牆、正中院口；單扇木門小瓦披簷、門左格窗、窗旁辣椒；院裡石凳、花叢盆花、竹篩曬架；西山牆柴架。屋頂接合同 H08（qx_roof.py），瓦用 QX2_RoofTiles。碰撞：屋體、門階、院牆、石凳、曬架、柴架。')


def register(ASSETS):
    common = {k: v for k, v in ASSETS['H04_TreeYard'].items() if k not in ('zh', 'ver', 'palette', 'build', 'limit', 'box', 'ref', 'reference', 'slot_xy', 'rot_z_deg', 'note')}
    common.update(kind='qxh25', method=common['method'].replace('qx_h04.py on', 'qx_h25.py on qx_h05.py, qx_h04.py,'))
    ASSETS['H25_NorthEastYard'] = dict(common, ver='v001', zh='青溪民居 H25 東北院子', palette=H5.palette, build=build, limit=(8., 6., 6.), box=((-4., -3., 0.), (4., 3., 6.)),
                                       ref='H25/H25-cand-1', reference='art/references/H25/ (AI three-view, Codex image_gen; proportions from the work pack)',
                                       slot_xy=(36., 20.), rot_z_deg=-49.4, note=NOTE)


def qx_checks(aid, check, cfg):
    from vl_checks import _bvh
    body = _bvh([o for g, o in S['lods'][0].items() if not g.startswith('Detail_')])
    down = lambda x, y, z=12.: (lambda h: round(h[0].z, 3) if h else None)(body((x, y, z), (0, 0, -1)))
    hit = lambda p, d, ax: (lambda h: round(h[0][ax], 3) if h else None)(body(p, d))
    ridge = [down(x, CY) for x in (X0 + .4, CX + .3, X1 - .4)]
    check('ridge_along_front', all(ridge) and max(ridge) - min(ridge) < .15 and min(ridge) > 4.2, {'ridge_top_m': ridge})
    ee = hit((-2., 12., ROOF['z0'] + ROOF['lift_eave']), (0, -1, 0), 1)
    check('back_eave_overhang_about_1m', ee is not None and .9 < ee - YB < 1.12, {'back_eave_y_m': ee, 'back_wall_y_m': YB})
    d = hit((DOOR_X + .2, -12., PL + .7), (0, 1, 0), 1); check('front_door_through_gateway', d is not None and abs(d - YF) < .2, {'door_y_m': d})
    w = [max((down(x + dx, YW) or 0.) for dx in (-.12, -.06, 0., .06, .12)) for x in (-2.5, -.5, 2.4)]   # a few probes each: the 2.5 cm joints between cap stones show the core
    check('yard_wall_waist_high', all(w) and all(.7 < z < 1.0 for z in w), {'wall_top_m': w})
    holes = [(round(x, 2), round(y, 2)) for x in [X0 + .1 + (X1 - X0 - .2) * i / 24 for i in range(25)] for y in [YF + (YB - YF) * j / 14 for j in range(15)] if (down(x, y) or 0) < 2.5]
    check('no_holes_in_roof', not holes, {'low_points': holes[:10]})
    return {'ridge_m': ridge}
