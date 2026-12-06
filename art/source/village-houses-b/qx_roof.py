"""QX roof joinery (work pack 2026-12-01 B-150h, Qingxi village 16 houses): what the VH roof lacked against the concept art and the
core team's example (docs/execution/2026-12-01/images/EXAMPLE_屋頂接合.jpg).

  - darker tiles: the eight VL tile cells baked again in a darker, warmer charcoal (黛黑) with yellow-green lichen, to their own shared
    1024 texture (exports/village-houses-b/QX_Shared/Textures/QX_RoofTiles_*). Same cell layout and UVs as VL_Shared.
  - rafters whose square tails stop just behind a fascia board (封簷板) nailed across them under the first tile course;
  - drip tiles (滴水): a pointed lip hanging from the eave end of every pan, between the round eave caps (瓦當) on the rolls;
  - gable edge tiles (山牆封邊瓦): a run of roll tiles down each gable edge over the barge board, course by course, on a bed of
    flat tiles laid across the edge;
  - a high ridge (三層疊瓦屋脊): a mortar bed, three courses of flat tiles stepping in, a row of tiles set on edge, a round cap; the ends
    rise in short stacked blocks.
  - mono_tiles(): pan-and-roll tiles on any flat slope (door canopies, lean-to sheds) on the same cells, so small roofs match.

Everything is built in the VH roof's local frame (ridge along x at y = 0, slopes to -y and +y, vh_roof.CFG); the caller wraps it in xf().
"""
import math
import numpy as np
from pathlib import Path
from mathutils import Vector
import vl_roof as RF
import vh_roof as VR
import cr_mats as cm
from ti_core import S, box, cyl, mesh, extrude_profile

ART = Path(__file__).resolve().parents[2]
QX_DIR = ART / 'exports' / 'village-houses-b' / 'QX_Shared' / 'Textures'
# old, dark firing, mossy, newer: charcoal tiles with a warm brown cast (the concept's 黛黑), the moss a yellow-green lichen
DRY = dict(rough=.82, ao_dark=(.34, .29, .24))          # matt, warm in the hollows: a smoother, blue-shaded tile mirrors the sky in Unity and the shaded slope goes blue-black
QX_CELLS = (dict(base=(.071, .060, .046), light=(.177, .146, .110), moss=.25, edge_amt=.45, **DRY),
            dict(base=(.049, .041, .034), light=(.124, .105, .083), moss=.15, edge_amt=.4, **DRY),
            dict(base=(.074, .062, .041), light=(.184, .155, .092), moss=2.1, edge_amt=.35, **DRY),
            dict(base=(.098, .067, .043), light=(.207, .147, .095), moss=0., edge_amt=.45, **DRY))
RIDGE_TILE = dict(base=(.067, .055, .044), light=(.159, .133, .103), edge_amt=.35, **DRY)
EAVE_CAP = dict(base=(.115, .097, .074), light=(.265, .224, .172), edge_amt=.6, **DRY)          # the pale worn faces of the eave caps (cand-1)


def lighter(k=1.5):
    """Switch this run to the second QX tile set (QX2_RoofTiles): same cells, hollows opened up and every fired colour k times lighter, for slopes
    that face away from the village sun. The first set (QX_RoofTiles, H08) stays as baked."""
    global PREFIX, QX_CELLS, RIDGE_TILE
    up = lambda d, kk: dict(d, base=tuple(c * kk for c in d['base']), light=tuple(c * kk for c in d['light']), ao_dark=(.5, .46, .4))
    PREFIX = 'QX2_RoofTiles'; QX_CELLS = tuple(up(d, k) for d in QX_CELLS); RIDGE_TILE = up(RIDGE_TILE, k)


PREFIX = 'QX_RoofTiles'


def use_qx_tiles():
    """Point vl_roof at the QX tile texture (baked on first use) and return the roof material."""
    RF.TILE_DIR = QX_DIR; RF.TILE_PREFIX = PREFIX; RF.CELL_TILES = QX_CELLS
    RF.ROLL_H, RF.ROLL_HW = .075, .076                   # fuller rolls: the concept's heavy half-round tiles
    return RF.roof_material()


def ridge_tile_mat(moss=.7):
    return cm.tile('QX_Ridge_Tile', moss=moss, **RIDGE_TILE)


def eave_cap_mat():
    return cm.tile('QX_Eave_Cap', moss=.35, **EAVE_CAP)


# ------------------------------------------------------------------ eave: rafters, fascia, drip tiles, eave caps
def eave(P, side, spacing=.36, rafter=(.075, .09), fascia=(.035, .15), keep=lambda x: True):
    D = VR.CFG['depth'][side]; z = VR.z
    X = abs(VR.CFG['x0']) + .12                               # the eave runs out to the barge boards
    yf = side * (D - .02)                                     # fascia board's centre line, just inside the eave line
    # rafters: from 1.1 m inside the eave to the back of the fascia
    n = int(2 * (X - .1) / spacing) + 1
    for i in range(n):
        x = -(X - .1) + i * 2 * (X - .1) / (n - 1)
        if not keep(x): continue
        t0, t1 = (D - 1.1) / D, (D - .04 - fascia[0] / 2) / D
        pts = [(x, side * t * D, z(x, t) + RF.UNDER_TOP - RF.UNDER_T + .005) for t in np.linspace(t0, t1, 5)]
        RF.sweep_box(f'Eave_Rafter_{side}', pts, rafter[0], rafter[1], P['timber'], group='Wood', grain='y', uvw=.6)
    # fascia board: along the eave, its top tucked under the first course, its face square to the slope's foot
    runs, run = [], []                                        # keep(x) False (a caved-in stretch, H13): the board stops either side of it
    for x in np.linspace(-X, X, 33):
        if keep(x): run.append((x, yf, z(x, 1. - .02 / D) + RF.UNDER_TOP - .012))
        elif run: runs.append(run); run = []
    if run: runs.append(run)
    for pts in runs:
        if len(pts) > 1: RF.sweep_box(f'Fascia_{side}', pts, fascia[0], fascia[1], P['timber'], up=(0, 0, 1), group='Wood', grain='x')
    # drip tiles under every pan's eave end, tipped out and down; eave caps on the rolls
    t = 1.
    prof = [(-.105, 0.), (.105, 0.), (.098, -.035), (.06, -.07), (.022, -.092), (0., -.098), (-.022, -.092), (-.06, -.07), (-.098, -.035)]
    V, F = [], []
    for j in range(RF.N_PAN):
        x = RF.pan_x(j)
        if not keep(x): continue
        o = Vector((x, side * (D + .006), z(x, t) + RF.LIFT - RF.PAN_SAG * .7 - .012))
        a = math.radians(28)
        base = len(V)
        for dy in (-.008, .008):
            for u, w in prof:
                # the shield hangs in the plane of the eave, its foot swung out by a
                yy = side * (w * -math.sin(a)) + dy
                V.append(tuple(o + Vector((u, yy, w * math.cos(a)))))
        n_ = len(prof)
        F.append(tuple(base + k for k in range(n_)))
        F.append(tuple(base + n_ + k for k in reversed(range(n_))))
        for k in range(n_):
            k2 = (k + 1) % n_
            F.append((base + k, base + k2, base + n_ + k2, base + n_ + k))
    o = mesh(f'Drip_Tiles_{side}', V, F, P['ridge_tile'], grain='x', group='Stone', uvw=.5)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    for i in range(RF.N_ROLL):
        x = RF.roll_x(i)
        if not keep(x): continue
        cyl('Eave_Cap', (x, side * (D + .006), z(x, 1.) + RF.ROLL_BASE + RF.LIFT + .03), .074, .024, P['eave_cap'], axis='y', verts=14, bevel=.005, group='Stone')
        cyl('Eave_Cap_Boss', (x, side * (D + .02), z(x, 1.) + RF.ROLL_BASE + RF.LIFT + .03), .03, .014, P['ridge_tile'], axis='y', verts=8, bevel=.004, group='Stone', detail=1)


# ------------------------------------------------------------------ gable edges
def verge(P):
    """At each gable: a bed of flat tiles across the edge and a run of rolls down it, course by course (each course's foot lifted)."""
    z = VR.z; xe = abs(VR.CFG['x0']) + .13
    for sx in (-1, 1):
        x = sx * xe
        for side in (-1, 1):
            D = VR.CFG['depth'][side]
            bed = [(x, side * t * D, z(x, t) + RF.UNDER_TOP + .012) for t in np.linspace(0., 1., 25)]
            RF.sweep_box(f'Verge_Bed_{sx}_{side}', bed, .3, .045, P['ridge_tile'], up=(0, 0, 1), group='Stone', grain='y')
            V, F = [], []; seg = 7; r = .072
            for k in range(RF.N_COURSE):
                ta, tb = RF.course_t(k)
                ring0 = len(V)
                for q, (t, lift) in enumerate(((ta, .022), (tb, 0.))):
                    c = Vector((x, side * t * D, z(x, t) + RF.UNDER_TOP + .012 + lift))
                    for s in range(seg + 1):
                        a = math.pi * s / seg
                        V.append(tuple(c + Vector((r * math.cos(a), 0., r * .8 * math.sin(a)))))
                for s in range(seg):
                    F.append((ring0 + s, ring0 + s + 1, ring0 + seg + 1 + s + 1, ring0 + seg + 1 + s))
                # the lifted foot: a short lip down onto the course below
                c = Vector((x, side * ta * D, z(x, ta) + RF.UNDER_TOP + .012))
                lip0 = len(V)
                for s in range(seg + 1):
                    a = math.pi * s / seg
                    V.append(tuple(c + Vector((r * math.cos(a), side * .002, r * .8 * math.sin(a) - .004))))
                for s in range(seg):
                    F.append((lip0 + s + 1, lip0 + s, ring0 + s, ring0 + s + 1))
            mesh(f'Verge_Rolls_{sx}_{side}', V, F, P['ridge_tile'], smooth=True, solid=.012, group='Stone', grain='y')
            # end cap where the run meets the eave
            cyl('Verge_End_Cap', (x, side * (D + .006), z(x, 1.) + RF.UNDER_TOP + .012 + .03), .068, .02, P['ridge_tile'], axis='y', verts=10, bevel=0., group='Stone')


# ------------------------------------------------------------------ ridge
def ridge(P, R, end_rise=.16):
    x1 = abs(VR.CFG['x0']) + .2; xs = np.linspace(-x1, x1, 41)
    zr = lambda x: VR.z(x, 0.)
    # the mortar bed over both slopes' top courses, then three courses of stacked tiles, each a little narrower, every tile laid by
    # itself (short lengths, joints broken, a little sag and shift) and a run of round cap tiles over the top
    RF.sweep_box('Ridge_Bed', [(x, 0., zr(x) + .1) for x in xs], .36, .12, P['ridge_mortar'], up=(0, 0, 1), grain='x', group='Main', uvw=.6)
    h = .068
    ztop = lambda x: zr(x) + .155 + 3 * h
    RF.sweep_box('Ridge_Core', [(x, 0., zr(x) + .155 + 1.5 * h) for x in xs if abs(x) < x1 - .06], .2, 3 * h, P['ridge_mortar'], up=(0, 0, 1), grain='x', group='Main', uvw=.4)
    for k, w in enumerate((.37, .32, .27)):
        L = .25; x = -x1 + .04 - (L / 2 if k % 2 else 0.)
        while x < x1 - .04:
            xa, xb = max(x, -x1 + .04), min(x + L, x1 - .04)
            if xb - xa > .06:
                c = (xa + xb) / 2
                for sy in (-1, 1):          # a bullnosed tile each side, its nose out over the course below
                    nose = w / 2 + R.uniform(-.006, .006); zc = zr(c) + .155 + k * h + R.uniform(-.003, .003)
                    prof = [(sy * .06, 0.), (sy * (nose - .02), 0.), (sy * nose, .016), (sy * nose, .036), (sy * (nose - .022), .056), (sy * .06, .06)]
                    V = [(q, y, zc + z_) for q in (xa + .004, xb - .004) for y, z_ in prof]; n_ = len(prof)
                    F = [tuple(range(n_)), tuple(range(2 * n_ - 1, n_ - 1, -1))] + [(q, n_ + q, n_ + (q + 1) % n_, (q + 1) % n_) for q in range(n_)]
                    if sy > 0: F = [tuple(reversed(f)) for f in F]
                    o = mesh('Ridge_Tile', V, F, P['ridge_tile'], grain='x', group='Stone')
                    import bmesh
                    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
            x += L
    x, L = -x1 + .08, .3
    while x < x1 - .1:                      # round caps, each one's lip over the next
        xb = min(x + L + .03, x1 - .06); V, F = [], []; seg = 8
        for q_, (xx, r) in enumerate(((x, .088), (x + .035, .088), (x + .036, .078), (xb, .076))):
            for q in range(seg + 1):
                a = math.pi * q / seg
                V.append((xx, r * math.cos(a), ztop(xx) - .012 + r * .85 * math.sin(a)))
        for k in range(3):
            for q in range(seg):
                a = k * (seg + 1) + q
                F.append((a, a + seg + 1, a + seg + 2, a + 1))
        mesh('Ridge_Cap', V, F, P['ridge_tile'], smooth=False, grain='x', solid=.012, group='Stone')
        x += L
    # the ends: a short stack of tiles stepping out and up, closed by a round end tile like the eave caps
    for sx in (-1, 1):
        x = sx * x1
        for k in range(3):
            box('Ridge_End_Stack', (x - sx * (.11 - k * .03), 0., ztop(x) + .02 + k * .042), (.24, .2 - k * .03, .036), P['ridge_tile'], bevel=.01, seg=1,
                rot=(0., math.radians(-sx * (4 + k * 5)), 0.), group='Stone', grain='x')
        cyl('Ridge_End_Disc', (x + sx * .012, 0., ztop(x) - .09), .12, .03, P['eave_cap'], axis='x', verts=16, bevel=.006, group='Stone')
        cyl('Ridge_End_Boss', (x + sx * .03, 0., ztop(x) - .09), .05, .016, P['ridge_tile'], axis='x', verts=10, bevel=.004, group='Stone', detail=1)


def build(P, R, cell=None, hole=lambda side, x, k: False):
    """The whole roof in the VH frame: tiles and boards from vh_roof, then the QX eave, verge and ridge."""
    for side in (-1, 1):
        RF.tiles(P, side, hole=hole, cell=cell)
        VR.underlay(P, side)
        eave(P, side)
    VR.barge_boards(P)
    verge(P)
    for sx in (-1, 1):           # the gable pendant (懸魚) over the barge boards' joint under the ridge
        x = sx * (abs(VR.CFG['x0']) + .182); zt = VR.z(x, 0.) - .02
        extrude_profile('Gable_Pendant', [(-.14, 0.), (-.15, -.16), (-.08, -.2), (-.1, -.3), (0., -.42), (.1, -.3), (.08, -.2), (.15, -.16), (.14, 0.)], .035, P['timber'], plane='yz', p=(x, 0., zt), bevel=.004, group='Wood', grain='z')
    ridge(P, R)


# ------------------------------------------------------------------ small single-slope roofs on the same tile cells
def mono_tiles(P, name, eave_mid, down, across, length, width, cell=lambda kind, k, r: 0, R=None, n_course=None, eave_caps=True, drips=True):
    """Pan-and-roll tiles on a flat slope. eave_mid: centre of the eave line (top of the boards); down: unit vector down the slope;
    across: unit vector along the eave; length up the slope, width along the eave. Courses ~0.24 m (the VL courses). Built per LOD."""
    eave_mid, down, across = Vector(eave_mid), Vector(down).normalized(), Vector(across).normalized()
    up_n = across.cross(-down).normalized()
    if up_n.z < 0: up_n = -up_n
    nc = n_course or max(2, int(round(length / .24)))
    c = length / nc
    npan = max(2, int(round(width / RF.PITCH)))
    xs = [(-(npan - 1) / 2 + j) * width / npan for j in range(npan)]
    pitch = width / npan
    def place(x0):
        return lambda dx, t, dz: tuple(eave_mid - down * ((1 - t) * RF.N_COURSE * c) + across * (x0 + dx * pitch / RF.PITCH) + up_n * (dz + RF.UNDER_TOP * 0 + .035))
    import random
    R = R or random.Random(name)
    ks = list(range(nc))
    for lod, (nu_p, nu_r, grp, mask) in enumerate(((4, 4, 1, 1), (2, 2, 1, 2), (1, 2, 3, 4))):
        V, F, UV, M = [], [], [], []
        for j, x0 in enumerate(xs):
            RF.strip(V, F, UV, M, place(x0), 'pan', nu_p, ks, lambda k, j=j: cell('pan', k, ((j * 7 + k * 3) % 10) / 10), lambda k: k % 3, mask, grp)
        for i in range(npan + 1):
            x0 = xs[0] - pitch / 2 + i * pitch
            RF.strip(V, F, UV, M, place(x0), 'roll', nu_r, ks, lambda k, i=i: cell('roll', k, ((i * 5 + k * 3) % 10) / 10), lambda k: (k + 1) % 3, mask, grp)
        RF.uv_part(f'{name}_Tiles_LOD{lod}', V, F, UV, M, P['roof'])
    if eave_caps:
        for i in range(npan + 1):
            x0 = xs[0] - pitch / 2 + i * pitch
            p = eave_mid + across * x0 + down * .006 + up_n * (.035 + RF.ROLL_BASE + RF.LIFT + .02)
            ax = 'y' if abs(down.y) > abs(down.x) else 'x'
            cyl(f'{name}_Eave_Cap', tuple(p), .064, .02, P['eave_cap'], axis=ax, verts=12, bevel=.005, group='Stone', detail=1)
    if drips:
        prof = [(-.1, 0.), (.1, 0.), (.09, -.035), (.055, -.066), (.02, -.085), (-.02, -.085), (-.055, -.066), (-.09, -.035)]
        V, F = [], []; n_ = len(prof); k = pitch / RF.PITCH; out = Vector((down.x, down.y, 0.)).normalized()
        for x0 in xs:
            o = eave_mid + across * x0 + down * .012 + up_n * .012; b = len(V)
            for d_ in (.008, -.008):
                V += [tuple(o + across * (u * k) + out * (d_ - w * .5) + Vector((0, 0, w * .87))) for u, w in prof]
            F += [tuple(b + q for q in range(n_)), tuple(b + n_ + q for q in reversed(range(n_)))]
            F += [(b + q, b + (q + 1) % n_, b + n_ + (q + 1) % n_, b + n_ + q) for q in range(n_)]
        o = mesh(f'{name}_Drip', V, F, P['ridge_tile'], grain='x', group='Stone', uvw=.5)
        import bmesh
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    return up_n
