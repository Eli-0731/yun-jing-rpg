"""H20, the fisherman's house west of the creek (work pack 2026-12-01 B-150h, batch B). Lot 8 x 6 m at (-63, 4), front -Y (east, towards
the creek), one storey.

OV3 (77 m, from the air), K5 (74 m) and K4 (76 m) all see it tiny and far, nothing in between on the placement plan; the pack's text is only
"a small distant house". The crops show mossy tiles, a timber-posted porch, a rolled bamboo blind, a round sieve and a dried bundle hung on
the plaster, lattice windows and flowers. So (cand-1): the front slope runs on over a porch on four posts; under it a half-lowered bamboo
blind on the left bay, a rack of drying fish, the door, two lattice windows, a sieve and a net on the wall, an oar, a fish trap, pink
flowers; an old boat turned over on two logs by the west gable.
Roof joinery qx_roof.py (front slope longer than the back); parts and materials qx_house.py, qx_h04.py, qx_h05.py, qx_h16.py.
"""
import math, random
from mathutils import Vector
from ti_core import S, box, mesh, socket, xf, T, RZ, RX, cyl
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
from vh_court import along, slab, clay_jar, bamboo_tray, bamboo_basket

WT = .3
X0, X1, YF, YB = -2.95, 3.35, -.95, 1.95            # outer faces
CX, CY, PL, WTOP = .2, .5, .3, 2.95
FOOT = .55
ROOF = dict(z0=2.75, rise=1.6, depth_front=3.3, depth_back=2.42, xh=3.5, lift_eave=.06, lift_end=.02)
DOOR_X, DOOR_W, DOOR_H = -.35, .95, 2.15
YP = -2.35                                           # porch posts' line
POSTS = (X0 + .12, -1.05, 1.25, X1 - .12)
BOAT = (X0 - .58, .5)                                # the boat by the west gable: centre x, y


def under(x, y):
    d = ROOF['depth_front'] if y < CY else ROOF['depth_back']
    return VR.z(x - CX, min(1., abs(y - CY) / d)) + RF.UNDER_TOP - RF.UNDER_T


SPEC = {
    'Front': ((CX, YF), 0., X1 - X0, [(DOOR_X - CX, DOOR_W, PL, DOOR_H, 'door'), (-1.95 - CX, 1.0, 1.05, 2.0, 'window'), (1.95 - CX, .8, 1.1, 2.0, 'window'), (2.8 - CX, .8, 1.1, 2.0, 'window')], 1),
    'Back': ((CX, YB), math.pi, X1 - X0, [(CX - .4, 1.0, 1.15, 2.0, 'window')], 1),
    'East': ((X1, CY), math.pi / 2, YB - YF - 2 * WT - .02, [(0., .7, 1.25, 2.0, 'window')], 0),
    'West': ((X0, CY), -math.pi / 2, YB - YF - 2 * WT - .02, [(0., .65, 1.3, 2.0, 'window')], 0),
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
                    box(f'Lintel_{name}', (cx, -.03, hd + .06), (w + .34, .16, .16), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
                    Q.door1(P, R, cx, w, hd)
    k = 0
    for cx, cy, sx, sy in ((X0, YF, -1, -1), (X1, YF, 1, -1), (X0, YB, -1, 1), (X1, YB, 1, 1)):
        z = 0.; top = R.uniform(.6, 1.); turn = R.randrange(2)
        while z < top:
            h = R.uniform(.2, .3); a, b = R.uniform(.36, .5), R.uniform(.24, .32)
            lx, ly = (a, b) if turn else (b, a); o = Q.foot_proud(z + h / 2) + R.uniform(.02, .035) if z < FOOT - .05 else R.uniform(.014, .02)
            H4.corner_stone((cx + sx * (o - lx / 2), cy + sy * (o - ly / 2), z + h / 2), (lx, ly, h + .004), R.choice(P['wall_stone']), random.Random(2050 + k))
            k += 1; z += h; turn = 1 - turn
    for nm, p0, p1, mat, t in (('Eave_Infill_Front', (X0 + .06, YF), (X1 - .06, YF), 'timber', .1), ('Eave_Infill_Back', (X1 - .06, YB), (X0 + .06, YB), 'timber', .1),
                               ('Gable_East', (X1, YF), (X1, YB), 'plaster', .16), ('Gable_West', (X0, YB), (X0, YF), 'plaster', .16)):
        Q.infill(P, nm, p0, p1, WTOP + (.0098 if mat == 'plaster' else 0.), P[mat], n=24, t=t, top=under)
    for x, sx in ((X0, -1), (X1, 1)):
        for y in (CY, CY - .95, CY + .95):
            box('Purlin_End', (x + sx * .09, y, under(x, y) - .2), (.3, .17, .19), P['timber'], bevel=.014, seg=2, group='Wood', grain='x')
        RF.sweep_box('Gable_Rake', [(x + sx * .06, y, under(x, y) - .001) for y in [YF + (YB - YF) * j / 16 for j in range(17)]], .16, .14, P['timber'], group='Wood', grain='y')


def porch(P, R):
    """The front slope carried on over a porch: four round posts on stone pads, a beam and ties back to the wall, the gable ends of the porch
    closed by the rake; a packed-earth floor with a stone kerb."""
    zb = lambda x: under(x, YP) - .02
    for i, x in enumerate(POSTS):
        rbox('Porch_Post_Pad', (x, YP, .07), (.3, .3, .14), P['stone'][1], r=.025, amp=.006, freq=3., hew=1, chips=1, seed=2010 + i, div=.25, flat='zZ', group='Stone')
        pts = [(x + .012 * math.sin(q * 1.7 + x), YP + .01 * math.sin(q * 2.3), .13 + (zb(x) - .16 - .13) * q / 5) for q in range(6)]
        Q.tube('Porch_Post', pts, .08, P['timber'], radii=[1.08, 1.02, .98, .97, .95, .93], res=8, group='Wood', grain='z')
        box('Porch_Tie', (x, (YP + YF) / 2, zb(x) - .2), (.09, YF - YP, .1), P['timber'], bevel=.008, seg=1, group='Wood', grain='y')
        if 0 < i < len(POSTS) - 1:
            for s in (-1, 1): along('Porch_Brace', (x, YP, zb(x) - .72), (x + s * .42, YP, zb(x) - .2), .032, P['timber'], verts=6, group='Wood', grain='z', detail=1)
    box('Porch_Beam', ((X0 + X1) / 2, YP, zb(0.) - .1), (X1 - X0 + .1, .14, .15), P['timber'], bevel=.012, seg=2, group='Wood', grain='x')
    rbox('Porch_Floor', ((X0 + X1) / 2, (YP - .22 + YF) / 2, .06), (X1 - X0 + .3, YF - YP + .22, .12), P['shed_earth'], r=.03, amp=.008, freq=2.5, seed=2040, div=.3, flat='zZ', group='Stone')
    for x in [X0 - .1 + .42 * i for i in range(16)]:
        if x > X1 + .1: break
        rbox('Porch_Kerb', (x + .2, YP - .2, .07), (.4, .2, .15), R.choice(P['stone']), r=.03, amp=.01, freq=3., hew=1, chips=1, seed=int(x * 50) + 2060, div=.2, group='Stone')


def blind(P, R, x0, x1, z_top, drop):
    """A bamboo blind hung from the porch beam, let down part way, the rest rolled at its foot, tied with two cords."""
    w = x1 - x0; y = YP + .1; zc = z_top - drop / 2
    n = int(w / .028)
    V, F = [], []
    for i in range(n):
        x = x0 + (i + .5) * w / n; b = len(V); r = .011
        for z in (z_top, z_top - drop):
            for a in range(4): V.append((x + math.cos(a * math.pi / 2) * r, y + math.sin(a * math.pi / 2) * r * .6, z))
        F += [(b + a, b + (a + 1) % 4, b + 4 + (a + 1) % 4, b + 4 + a) for a in range(4)]
    mesh('Blind_Slats', V, F, P['blind'], group='Main', grain='z', uvw=.5)
    cyl('Blind_Roll', ((x0 + x1) / 2, y, z_top - drop - .07), .075, w + .04, P['blind'], axis='x', verts=12, bevel=.01, grain='x', group='Main')
    for x in (x0 + .18, x1 - .18):
        along('Blind_Cord', (x, y - .03, z_top + .02), (x, y - .085, z_top - drop - .12), .005, P['twine'], verts=4, group='Main', detail=1)
    box('Blind_Batten', ((x0 + x1) / 2, y, z_top + .01), (w + .06, .04, .05), P['timber'], bevel=.006, seg=1, group='Wood', grain='x')


def fish_rack(P, R, x0, x1, y):
    """Two A-frames of poles with a bar across; small fish hung by the tail in a row."""
    for x in (x0, x1):
        for s in (-1, 1): along('Fish_Rack_Leg', (x, y + s * .28, 0.), (x, y + s * .03, 1.42), .022, P['pole'], verts=6, group='Main', grain='z')
        along('Fish_Rack_Tie', (x, y - .2, .45), (x, y + .2, .45), .014, P['pole'], verts=5, group='Main', grain='y', detail=1)
    along('Fish_Rack_Bar', (x0 - .08, y, 1.4), (x1 + .08, y, 1.4), .02, P['pole'], verts=6, group='Main', grain='x')
    V, F = [], []
    n = 7
    for i in range(n):
        x = x0 + .12 + (x1 - x0 - .24) * i / (n - 1); ln = R.uniform(.26, .34); tw = R.uniform(-.25, .25)
        prof = [(0., .012), (.08, .035), (.35, .055), (.7, .045), (.92, .02), (1., .0)]   # nose (t=0) down to the tail (t=1) at the bar
        b = len(V)
        for t, r in prof:
            z = 1.36 - ln * (1 - t)
            for a in range(6):
                ang = a * math.tau / 6; dx, dy = math.cos(ang) * r, math.sin(ang) * r * .5
                V.append((x + dx * math.cos(tw) - dy * math.sin(tw), y + dx * math.sin(tw) + dy * math.cos(tw), z))
        for j in range(len(prof) - 1):
            F += [(b + j * 6 + a, b + j * 6 + (a + 1) % 6, b + j * 6 + 6 + (a + 1) % 6, b + j * 6 + 6 + a) for a in range(6)]
        F.append(tuple(b + a for a in reversed(range(6))))
        along('Fish_Cord', (x, y, 1.4), (x, y, 1.34), .003, P['twine'], verts=3, group='Main', detail=1)
    mesh('Dried_Fish', V, F, P['fish'], group='Main', grain='z', smooth=True, uvw=.4)


def net(P, R, x0, x1, z_top, drop):
    """A fishing net hung from two pegs on the wall, gathered and sagging: a diamond mesh of thin cords."""
    V, F = [], []
    nx, nz = 14, 12; y0 = -.05
    pt = lambda u, v: Vector((x0 + (x1 - x0) * (.5 + (u - .5) * (1 - .45 * v)), y0 - .04 * math.sin(math.pi * u) * v, z_top - drop * v - .1 * math.sin(math.pi * u) * (1 - v)))
    def cord(a, b, r=.0035):
        d = (b - a).normalized(); s = d.cross(Vector((0, 1, 0))).normalized() * r; k = len(V)
        V.extend([tuple(a - s), tuple(a + s), tuple(b + s), tuple(b - s)]); F.append((k, k + 1, k + 2, k + 3))
    for i in range(nx + 1):
        for j in range(nz):
            u, v = i / nx, j / nz
            if i < nx: cord(pt(u, v), pt(u + 1 / nx, v + 1 / nz))
            if i > 0: cord(pt(u, v), pt(u - 1 / nx, v + 1 / nz))
    mesh('Fishing_Net', V, F, P['twine'], group='Main', grain='z', solid=.003, uvw=.3, detail=1)
    for x in (x0, x1): cyl('Net_Peg', (x, -.07, z_top + .02), .016, .16, P['timber'], axis='y', verts=6, group='Wood', detail=1)


def boat(P, R):
    """An old flat-bottomed boat turned over on two logs by the west gable, bow to the back."""
    bx, by = BOAT; Ln, B, D = 2.7, .8, .3
    V, F = [], []; secs = 17
    for i in range(secs):
        t = i / (secs - 1); y = by - Ln / 2 + Ln * t
        e = abs(2 * t - 1); w = B / 2 * (1 - e ** (2.6 if t > .5 else 1.8)) + .025; sheer = .16 * e ** 2; keel = .12 * e ** 3
        ring = [(-w, D + sheer), (-w * .97, D * .62), (-w * .82, .14 + keel), (-w * .45, .03 + keel), (0., .015 + keel), (w * .45, .03 + keel), (w * .82, .14 + keel), (w * .97, D * .62), (w, D + sheer)]
        for u, d in ring: V.append((bx + u, y, .27 + D - d))      # upside down: the bottom on top, the gunwale on the logs, bow and stern dip
    m = 9
    for i in range(secs - 1): F += [(i * m + a, i * m + a + 1, (i + 1) * m + a + 1, (i + 1) * m + a) for a in range(m - 1)]
    mesh('Boat_Hull', V, F, P['boards'], group='Wood', grain='y', solid=.025, uvw=.8)
    for y in (by - .7, by + .75): cyl('Boat_Log', (bx, y, .13), .13, B + .1, P['firewood'], axis='x', verts=10, bevel=.01, grain='x', group='Wood')
    top = lambda t: .27 + D - (.015 + .12 * abs(2 * t - 1) ** 3)
    Q.tube('Boat_Keel', [(bx, by - Ln / 2 + Ln * t, top(t) + .02) for t in [.04 + .92 * q / 12 for q in range(13)]], .028, P['timber'], res=6, group='Wood', grain='y')
    for u in (-.5, .5):          # plank seams: battens along the bottom where the strakes meet
        Q.tube('Boat_Seam', [(bx + u * (B / 2 * (1 - abs(2 * t - 1) ** 2) + .02), by - Ln / 2 + Ln * t, top(t) - .01) for t in [.12 + .76 * q / 10 for q in range(11)]], .012, P['timber'], res=5, group='Wood', grain='y', detail=1)


def props(P, R):
    rbox('Door_Step', (DOOR_X, YF - .3, PL / 4 + .06), (1.15, .4, PL / 2), P['stone'][0], r=.02, amp=.004, freq=3., hew=1, chips=1, seed=2030, div=.25, flat='zZ', group='Stone')
    blind(P, R, X0 + .25, -1.2, under(-2., YP) - .3, .75)
    fish_rack(P, R, -2.65, -1.55, YP + .55)
    with xf(T(.55, YF, 0.)):
        with xf(T(0., -.08, 1.55) @ RX(math.radians(90))): bamboo_tray(P, (0., 0., 0.), R=.36, tilt=0.)
    with xf(T(1.2, YF, 0.)): net(P, R, -.26, .26, 2.35, 1.05)
    xo = X1 - .3                      # an oar leant on the end post
    along('Oar_Loom', (xo, YP + .2, .12), (X1 - .14, YP + .07, 2.2), .024, P['timber'], verts=8, group='Wood', grain='z')
    box('Oar_Blade', (xo - .004, YP + .2, .42), (.16, .025, .58), P['timber'], bevel=.01, seg=1, rot=(math.radians(-3.5), math.radians(-4), 0.), group='Wood', grain='z')
    cyl('Fish_Trap', (-2.2, YP + .3, .14), .14, .75, P['blind'], axis='x', verts=12, bevel=.02, grain='x', group='Main', r2=.06)
    bamboo_basket(P, 'Porch_Basket', (-1.05, YF - .5, .12), s=.9)
    clay_jar(P, 'Porch_Jar', (.55, YF - .45, .12), .55, lid=True, seed=4.4)
    for i, x in enumerate((1.95, 2.8)): H5.hydrangea(P, R, f'Hydrangea_{i}', (x, YF - .5, .12), .75, heads=7, pot=False)
    boat(P, R)
    for _ in range(60):
        x, y = R.choice(((X1 + .22, R.uniform(YF, YB)), (X0 - .22, R.uniform(YF, YB)), (R.uniform(X0, X1), YB + .22), (R.uniform(X0 - .2, X1 + .2), YP - .42)))
        if abs(x - BOAT[0]) < .55 and y > BOAT[1] - 1.5: continue
        FP.grass_tuft('Base_Weed', (x, y, 0.), R.randint(4, 8), R.uniform(.12, .32), P['grass'] if R.random() < .7 else P['dry'], R, lean=.3, detail=1, spread=.025)


def collision():
    V, F = [], []
    def prism(x0, x1, y0, y1, z0, z1): FP.hull_loft(V, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    prism(X0 - .13, X1 + .13, YF - .13, YB + .13, 0., WTOP)
    prism(X0 - .2, X1 + .2, YP - .32, YF - .13, 0., .12)                       # the porch floor and kerb, one 0.12 m step up
    prism(DOOR_X - .6, DOOR_X + .6, YF - .52, YF - .13, 0., PL / 2 + .06)
    for x in POSTS: prism(x - .15, x + .15, YP - .15, YP + .15, 0., 2.4)
    prism(-2.8, -1.4, YP + .2, YP + .9, 0., 1.45)                              # fish rack and trap
    prism(1.55, 3.2, YF - .8, YF - .13, 0., .9)                                # flowers
    prism(BOAT[0] - .5, BOAT[0] + .5, BOAT[1] - 1.4, BOAT[1] + 1.4, 0., .75)
    return V, F


def palette():
    P = H16.palette()
    tm = __import__('ti_mats')
    P['blind'] = __import__('mk_mats').bamboo('QX_Bamboo_Blind', green=(.3, .26, .13), straw=(.4, .31, .16))
    P['fish'] = tm.plain('QX_Dried_Fish', (.2, .17, .12), rough=.45, noise=.5, scale=80., bump=.4)
    return P


def build(P):
    R = random.Random('H20'); Q.PL = PL; Q.FOOT_TOP = FOOT
    VR.configure(**ROOF)
    walls(P, R)
    def cell(kind, side, x, k, r):         # the crops: dark tiles with moss
        patch = math.sin(x * 1.4 + side * .8) * math.sin(k * .7 + x * .45 + side) + .5 * math.sin(x * 3.4 + k * 1.1)
        return (2 if patch > .2 + r * .45 or (k < 2 and r < .4) else 3 if r > .9 else 1 if r < .3 else 0) + (4 if kind == 'roll' else 0)
    with xf(T(CX, CY, 0.)): QR.build(P, R, cell=cell)
    porch(P, R); props(P, R); H4.lighten(P)
    socket('Socket_Door', (DOOR_X, YF - .15, PL), rot=(0, 0, math.pi))
    S['collision_mesh'] = collision(); S['prop'] = dict(kind='qxh20')
    __import__('vl_house').occluded_uvw()


NOTE = ('青溪村 H20 溪西漁戶（工作包 2026-12-01 B 批）：8 × 6 m 地塊，一層，屋脊順長邊，正面朝東邊的溪（落點圖紅邊）。OV3、K5、K4 都只看到 75 m 外的小屋，放大可見苔瓦、木柱簷廊、竹簾、牆上竹篩與乾草束、格窗、花；'
        '照工作包「遠景小屋」與三視圖 cand-1：前坡延伸成四柱簷廊、左間半放竹簾、曬魚架、單門與格窗、牆上竹篩與魚網、木槳、竹魚簍、粉色繡球；西山牆邊兩根圓木上倒扣一艘舊木船。屋頂接合同 H08（qx_roof.py），前坡較長，瓦用 QX2_RoofTiles。碰撞：屋體、簷廊地坪與柱、踏石、曬魚架、花叢、木船。')


def register(ASSETS):
    common = {k: v for k, v in ASSETS['H04_TreeYard'].items() if k not in ('zh', 'ver', 'palette', 'build', 'limit', 'box', 'ref', 'reference', 'slot_xy', 'rot_z_deg', 'note')}
    common.update(kind='qxh20', method=common['method'].replace('qx_h04.py on', 'qx_h20.py on qx_h16.py, qx_h05.py, qx_h04.py,'))
    ASSETS['H20_CreekFisher'] = dict(common, ver='v001', zh='青溪民居 H20 溪西漁戶', palette=palette, build=build, limit=(8., 6., 6.), box=((-4., -3., 0.), (4., 3., 6.)),
                                     ref='H20/H20-cand-1', reference='art/references/H20/ (AI three-view, Codex image_gen; proportions from the work pack)',
                                     slot_xy=(-63., 4.), rot_z_deg=81.25, note=NOTE)


def qx_checks(aid, check, cfg):
    from vl_checks import _bvh
    body = _bvh([o for g, o in S['lods'][0].items() if not g.startswith('Detail_')])
    down = lambda x, y, z=12.: (lambda h: round(h[0].z, 3) if h else None)(body((x, y, z), (0, 0, -1)))
    hit = lambda p, d, ax: (lambda h: round(h[0][ax], 3) if h else None)(body(p, d))
    ridge = [down(x, CY) for x in (X0 + .4, CX + .3, X1 - .4)]
    check('ridge_along_front', all(ridge) and max(ridge) - min(ridge) < .15 and min(ridge) > 4.2, {'ridge_top_m': ridge})
    ee = hit((-.5, 12., ROOF['z0'] + ROOF['lift_eave']), (0, -1, 0), 1)
    check('back_eave_overhang_about_1m', ee is not None and .9 < ee - YB < 1.12, {'back_eave_y_m': ee, 'back_wall_y_m': YB})
    pz = down(.3, (YP + YF) / 2, 2.4)
    check('porch_floor_under_the_front_slope', pz is not None and pz < .2 and (down(.3, YP - .1) or 0) > 2.3, {'porch_floor_m': pz, 'roof_over_posts_m': down(.3, YP - .1)})
    d = hit((DOOR_X + .2, YF - 1.0, PL + .7), (0, 1, 0), 1); check('front_door_under_porch', d is not None and abs(d - YF) < .2, {'door_y_m': d})
    holes = [(round(x, 2), round(y, 2)) for x in [X0 + .1 + (X1 - X0 - .2) * i / 24 for i in range(25)] for y in [YF + (YB - YF) * j / 14 for j in range(15)] if (down(x, y) or 0) < 2.5]
    check('no_holes_in_roof', not holes, {'low_points': holes[:10]})
    return {'ridge_m': ridge}
