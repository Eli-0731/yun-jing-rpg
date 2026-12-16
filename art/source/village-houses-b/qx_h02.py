"""H02, the small house west of the square (work pack 2026-12-01 B-150h, batch B). Lot 7 x 5 m at (-16.01, -26.49), front -Y.

v002: a one-room cottage, ridge along its long side: E1, the one view with nothing in between on the placement plan, shows the long back
wall with a window on the left and the west gable with a small window on the right. Front by the pack's text (P1: small, one door, one
window, potted plants) and H02-cand-1. v001 copied K1's gable house; on the plan that house stands by the creek, in front of H02's box.
Roof joinery qx_roof.py; parts and materials qx_house.py and qx_h04.py.
"""
import math, random, re
import bpy
from mathutils import Vector
from ti_core import S, box, mesh, socket, xf, T, RZ
from cr_parts import rbox
import fr_parts as FP
import vl_roof as RF
import vh_roof as VR
import vh_wood as vw
import qx_roof as QR
import qx_rubble as QB
import qx_house as Q
import qx_h04 as H4
from vh_court import along, slab, clay_jar, bamboo_tray, bamboo_basket

WT = .3
X0, X1, YF, YB = -2.75, 2.75, -1.45, 1.45          # outer faces
CX, CY, PL, WTOP = 0., 0., .3, 2.8
FOOT = .6
ROOF = dict(z0=2.6, rise=1.5, depth_front=2.43, depth_back=2.43, xh=3.05, lift_eave=.06, lift_end=.02)
DOOR_X, WIN_X = 1.25, -1.0


def zroof(x, y): return VR.z(x - CX, min(1., abs(y - CY) / ROOF['depth_front']))
def under(x, y): return zroof(x, y) + RF.UNDER_TOP - RF.UNDER_T


# (centre, angle, length, openings (local cx, w, sill, head, kind), eave wall); local +y into the house
SPEC = {
    'Front': ((CX, YF), 0., X1 - X0, [(DOOR_X, .9, PL, 2.15, 'door'), (WIN_X, 1.15, 1.05, 2.05, 'window')], 1),
    'Back': ((CX, YB), math.pi, X1 - X0, [(-.2, .9, 1.15, 2.0, 'window')], 1),
    'East': ((X1, CY), math.pi / 2, YB - YF - 2 * WT - .02, [(0., .7, 1.2, 2.0, 'window')], 0),
    'West': ((X0, CY), -math.pi / 2, YB - YF - 2 * WT - .02, [(0., .7, 1.2, 2.0, 'window')], 0),
}


def hood(P, R, tag, *a, **k):
    Q.door_hood(P, R, *a, **k)
    for o in S['parts']:
        m = re.fullmatch(r'Hood_Tiles_LOD(\d)(\.\d+)?', o.name)
        if m: o.name = f'Hood_{tag}_Tiles_LOD{m.group(1)}'


def vine(P, R, tag, main, shoots):
    """K1's climber, in a wall's local frame: thin woody stems that wander, large single leaves on them with bare plaster between."""
    def wander(pts):
        out = []
        for (xa, za), (xb, zb) in zip(pts, pts[1:]):
            n = max(2, int(math.hypot(xb - xa, zb - za) / .16))
            for q in range(n):
                t = q / n; out.append(Vector((xa + (xb - xa) * t + .035 * math.sin(7 * t + za * 3), -.035, za + (zb - za) * t)))
        out.append(Vector((pts[-1][0], -.035, pts[-1][1]))); return out
    runs = [(wander(main), .016, 1.)] + [(wander([main[i]] + pts), .009, .85) for i, pts in shoots]
    V, F = [], []
    for pts, r, dens in runs:
        tube_ = [tuple(p) for p in pts]
        Q.tube('Vine_Stem', tube_, r, P['vine_stem'], radii=[r * (1 - .55 * q / (len(tube_) - 1)) for q in range(len(tube_))], res=5, uvw=.4)
        for a, b in zip(pts, pts[1:]):
            for _ in range(R.randint(3, 6)):
                if R.random() > dens: continue
                s = R.uniform(.085, .15); c = a.lerp(b, R.random()) + Vector((R.uniform(-.13, .13), -R.uniform(.015, .07), R.uniform(-.1, .1)))
                c.z = max(c.z, .2); c.x = min(max(c.x, -2.66), 2.66)
                w = R.uniform(-.7, .7); d = Vector((math.sin(w), -.25, -math.cos(w))).normalized(); u = Vector((math.cos(w), R.uniform(-.2, .2), math.sin(w))); n = u.cross(d); k = len(V)
                # a heart: notch at the stalk, two shoulders, a point, the midrib a little lower than the lobes
                for x, y, z in ((0., 0., 0.), (.42, -.14, .05), (.5, .28, .06), (.26, .66, .03), (0., 1., -.03), (-.26, .66, .03), (-.5, .28, .06), (-.42, -.14, .05), (0., .42, -.02)):
                    V.append(tuple(c + (u * x + d * y + n * z) * s))
                F += [(k + i, k + (i + 1) % 8, k + 8) for i in range(8)]
    mesh(f'Vine_{tag}_Leaves', V, F, P['vine_leaf'], group='Main', detail=1, grain='z', solid=.002, uvw=.5)


def cage(P, x, y, r, h):
    """K1: a tall open bamboo cage, upright slats drawn together at the top, three hoops."""
    prof = ((.0, 1.), (.5, 1.), (.78, .82), (.93, .5), (1., .18)); n = 16
    for i in range(n):
        a = math.tau * i / n
        Q.tube('Cage_Slat', [(x + math.cos(a) * r * k, y + math.sin(a) * r * k, h * t + .012) for t, k in prof], .009, P['hoop'], res=3, uvw=.4)
    for t, k in ((.03, 1.), (.3, 1.01), (.56, .97), (.8, .79), (.98, .24)): H4.torus('Cage_Hoop', (x, y, h * t + .012), r * k, .012, P['hoop'], major=20, minor=5, group='Main')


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
                    Q.door1(P, R, cx, w, hd); 
            if name == 'Front':
                hood(P, R, 'Front', WIN_X, 2.02, W=1.6, dep=.42)
                vine(P, R, 'A', [(-2.45, .03), (-2.3, .7), (-2.5, 1.3), (-2.2, 1.9), (-2.1, 2.45)], [(2, [(-2.05, 1.6), (-1.85, 1.75)]), (3, [(-2.6, 2.3)]), (4, [(-1.7, 2.6), (-1.2, 2.62)])])
            if name in ('East', 'West'): hood(P, R, name, 0., 1.98, W=1.1, dep=.34)
    k = 0
    for cx, cy, sx, sy in ((X0, YF, -1, -1), (X1, YF, 1, -1), (X0, YB, -1, 1), (X1, YB, 1, 1)):
        z = 0.; top = R.uniform(.7, 1.1); turn = R.randrange(2)
        while z < top:
            h = R.uniform(.2, .3); a, b = R.uniform(.36, .52), R.uniform(.24, .32)
            lx, ly = (a, b) if turn else (b, a); o = Q.foot_proud(z + h / 2) + R.uniform(.02, .035) if z < FOOT - .05 else R.uniform(.014, .02)
            H4.corner_stone((cx + sx * (o - lx / 2), cy + sy * (o - ly / 2), z + h / 2), (lx, ly, h + .004), R.choice(P['wall_stone']), random.Random(950 + k))
            k += 1; z += h; turn = 1 - turn
    for nm, p0, p1, mat, t in (('Eave_Infill_Front', (X0 + .06, YF), (X1 - .06, YF), 'timber', .1), ('Eave_Infill_Back', (X1 - .06, YB), (X0 + .06, YB), 'timber', .1),
                               ('Gable_East', (X1, YF), (X1, YB), 'plaster', .16), ('Gable_West', (X0, YB), (X0, YF), 'plaster', .16)):
        Q.infill(P, nm, p0, p1, WTOP + (.0098 if mat == 'plaster' else 0.), P[mat], n=24, t=t, top=under)
    for x, sx in ((X0, -1), (X1, 1)):
        for y in (CY, CY - .8, CY + .8):
            box('Purlin_End', (x + sx * .09, y, under(x, y) - .2), (.3, .17, .19), P['timber'], bevel=.014, seg=2, group='Wood', grain='x')
        RF.sweep_box('Gable_Rake', [(x + sx * .06, y, under(x, y) - .001) for y in [YF + (YB - YF) * j / 16 for j in range(17)]], .16, .14, P['timber'], group='Wood', grain='y')


def steps(P, R):
    for j, (d, w, seed) in enumerate(((.42, 1.5, 310), (.0, 1.2, 312))):
        h = PL * (1 + j) / 2 - .02; dep = .4
        for half, (a, b) in ((0, (-w / 2, .08)), (1, (.08, w / 2))):
            rbox('Step', (DOOR_X + (a + b) / 2, YF - .13 - dep / 2 - d * .8 + (.0 if j else .0), h / 2), (b - a - .014, dep, h), R.choice(P['wall_stone']),
                 r=.03, amp=.008, freq=3., hew=1, chips=1, seed=seed + half, div=.25, flat='zZ', group='Stone')


def props(P, R):
    clay_jar(P, 'Front_Jar_0', (-2.1, YF - .42, 0.), .75, lid=True, seed=.9); clay_jar(P, 'Front_Jar_1', (-.12, YF - .4, 0.), .55, lid=False, seed=2.)
    for i, (x, y, s) in enumerate(((-1.5, YF - .42, 1.05), (-.95, YF - .4, .9), (.32, YF - .4, 1.), (2.25, YF - .42, 1.2))): H4.potted(P, R, f'Pot_{i}', (x, y, 0.), s)
    bamboo_basket(P, 'Front_Basket', (2.72, YF - .4, 0.), s=.8)
    with xf(T(-1.75, YB + .16, 0.) @ RZ(math.pi)):      # firewood rack against the back wall
        for ys in (-.08, -.36): along('Firewood_Sleeper', (-.66, ys, .031), (.66, ys, .031), .03, P['timber'], verts=8, group='Wood', grain='x')
        for x in (-.66, .66): box('Rack_Stake', (x, -.22, .5), (.06, .06, 1.), P['timber'], bevel=.006, seg=1, group='Wood', grain='z')
        vw.stack('Firewood', -.61, .61, 0., 0., .065, .78, P['firewood'], R, R=(.07, .095), L=.42, stagger=True, cut=.015, uvw=1.2)
    with xf(T(1.3, YB + .1, .45) @ RZ(math.pi)): bamboo_tray(P, (0., 0., 0.), R=.36, tilt=math.radians(80))
    bamboo_basket(P, 'Back_Basket', (1.95, YB + .42, 0.), s=1.)
    for _ in range(40):
        x, y = R.choice(((X1 + .24, R.uniform(YF, YB)), (X0 - .24, R.uniform(YF, YB)), (R.uniform(X0, .5), YF - .2), (R.uniform(-.9, X1), YB + .22)))
        FP.grass_tuft('Base_Weed', (x, y, 0.), R.randint(4, 8), R.uniform(.12, .3), P['grass'] if R.random() < .7 else P['dry'], R, lean=.3, detail=1, spread=.025)


def collision():
    V, F = [], []
    def prism(x0, x1, y0, y1, z0, z1): FP.hull_loft(V, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    prism(X0 - .13, X1 + .13, YF - .13, YB + .13, 0., WTOP)
    prism(DOOR_X - .75, DOOR_X + .75, YF - .87, YF - .13, 0., PL / 2 - .02); prism(DOOR_X - .6, DOOR_X + .6, YF - .53, YF - .13, 0., PL - .02)
    prism(-2.45, .5, YF - .72, YF - .13, 0., .45); prism(2.05, 2.98, YF - .68, YF - .13, 0., .4)
    prism(-2.45, -1.05, YB + .13, YB + .64, 0., .85); prism(1.0, 2.25, YB + .13, YB + .7, 0., .35)
    return V, F


def build(P):
    R = random.Random('H02'); Q.PL = PL; Q.FOOT_TOP = FOOT
    VR.configure(**ROOF)
    walls(P, R)
    def cell(kind, side, x, k, r):
        patch = math.sin(x * 1.9 + side) * math.sin(k * .8 + x * .7 + side * 2.) + .5 * math.sin(x * 4.3 + k * 1.7)
        return (2 if patch > .55 + r * .5 or (k < 2 and r < .2) else 3 if r > .88 else 1 if r < .36 else 0) + (4 if kind == 'roll' else 0)
    with xf(T(CX, CY, 0.)): QR.build(P, R, cell=cell)
    steps(P, R); props(P, R); H4.lighten(P)
    socket('Socket_Door', (DOOR_X, YF - .15, PL), rot=(0, 0, math.pi))
    S['collision_mesh'] = collision(); S['prop'] = dict(kind='qxh02')
    __import__('vl_house').occluded_uvw()


NOTE = ('青溪村 H02 廣場西小屋（工作包 2026-12-01 B 批）：7 × 5 m 地塊，一層，屋脊順長邊（E1 無遮擋）。正面單扇木門、一扇帶瓦披簷的格窗、門口盆栽陶罐（工作包 P1 文字、cand-1）；兩端山牆小格窗；'
        '背面一扇小格窗、柴架、竹匾。屋頂接合同 H08（qx_roof.py），瓦用 QX2_RoofTiles。v001（山牆朝前後）誤照 K1 溪邊近景屋，已由 v002 取代。碰撞：屋體、門階、盆罐、柴架、竹器。')


def register(ASSETS):
    common = {k: v for k, v in ASSETS['H04_TreeYard'].items() if k not in ('zh', 'ver', 'palette', 'build', 'limit', 'box', 'ref', 'reference', 'slot_xy', 'rot_z_deg', 'note')}
    common.update(kind='qxh02', method=common['method'].replace('qx_h04.py on', 'qx_h02.py on qx_h04.py,'))
    ASSETS['H02_SquareWest'] = dict(common, ver='v003', zh='青溪民居 H02 廣場西小屋', palette=H4.palette, build=build, limit=(7., 5., 6.), box=((-3.5, -2.5, 0.), (3.5, 2.5, 6.)),
                                    ref='H02/H02-cand-1', reference='art/references/H02/ (AI three-view, Codex image_gen; proportions from the work pack)',
                                    slot_xy=(-16.01, -26.49), rot_z_deg=142.0, note=NOTE)


def qx_checks(aid, check, cfg):
    from vl_checks import _bvh
    body = _bvh([o for g, o in S['lods'][0].items() if not g.startswith('Detail_')])
    down = lambda x, y, z=12.: (lambda h: round(h[0].z, 3) if h else None)(body((x, y, z), (0, 0, -1)))
    hit = lambda p, d, ax: (lambda h: round(h[0][ax], 3) if h else None)(body(p, d))
    ridge = [down(x, CY) for x in (X0 + .4, CX + .3, X1 - .4)]
    check('ridge_along_front', all(ridge) and max(ridge) - min(ridge) < .15 and min(ridge) > 4.2, {'ridge_top_m': ridge})
    ee = hit((.2, -12., ROOF['z0'] + ROOF['lift_eave']), (0, 1, 0), 1)
    check('front_eave_overhang_about_1m', ee is not None and .9 < YF - ee < 1.12, {'front_eave_y_m': ee, 'front_wall_y_m': YF})
    d = hit((DOOR_X, -12., PL + 1.), (0, 1, 0), 1); check('front_door', d is not None and abs(d - YF) < .2, {'door_y_m': d})
    holes = [(round(x, 2), round(y, 2)) for x in [X0 + .1 + (X1 - X0 - .2) * i / 24 for i in range(25)] for y in [YF + (YB - YF) * j / 14 for j in range(15)] if (down(x, y) or 0) < 2.5]
    check('no_holes_in_roof', not holes, {'low_points': holes[:10]})
    return {'ridge_m': ridge}
