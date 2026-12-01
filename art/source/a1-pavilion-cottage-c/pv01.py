"""PV01 hexagonal tiled-roof pavilion (C's 11/28 A1 pack, batch A), on Josh's village-houses-b kit.

Three-view: art/references/PV01/PV01-cand-1.png (picked 91/100 in prompt.txt); the grey model (build_pv.py) fixed the proportions.
Work pack: 4 m across the corners, 4.5 m to the finial. Origin: the pavilion's centre axis at ground level; the entrance (steps) faces -Y.

Platform 4.0 m across the corners and 0.42 m high: rubble mortar core, hewn kerb stones round the six sides with corner blocks, stone
paving slabs on top. Six round timber columns (0.27 m) on drum stone bases on a 3.24 m ring; ring beam and tie beam between the column
heads with a hanging lattice (gua luo) between them; low railings with a plank bench on five sides, the sixth open to the steps.
Roof: a six-sided pyramidal (cuanjian) roof on a concave curve, eave 2.77 m, apex 3.98 m, the eave corners swept up and out; the
VL pan-and-roll tiles in columns on each face (the shared VL tile texture, own UVs, built per LOD), board underlay, radiating rafters,
an eave fascia, six hip ridges with a round cap tile and a curled end at each corner, a clay finial (a ball on a stepped base) to 4.50 m.
PV01_01 (creekside, (-28, 14)): a round stone table and three drum stools, two steps. PV01_02 (tea pavilion on the exit road): three
steps, a long plank tea table, a small clay stove with a kettle, two low stools.
Materials: vl_mats 'elderly' (old timber, mossy stone), vh_wood timber, the VL tiles and ridge tile, so it sits with the VL/VH houses.
"""
import math, random
import bmesh
from mathutils import Vector
from ti_core import S, box, cyl, mesh, lathe, socket, xf, T, RZ, sphere
from cr_parts import rbox
import fr_parts as FP
import vl_mats
import vl_roof as RF
import vh_wood as vw
from vh_court import along, clay_jar

R_PLAT, H_PLAT = 2.0, .42
R_COL, COL_R = 1.62, .135
R_EAVE = 2.15
TIP_OUT, TIP_UP = .14, .22
Z_E, Z_A, Z_TOP = 2.77, 3.98, 4.50
ENTRY = 4                                   # side facing -Y (side k: between corners k and k+1, mid angle 60k + 30 degrees)
A_E = R_EAVE * math.cos(math.radians(30))   # eave apothem
COURSE = .27                                # tile course length along the slope
VAR = {'PV01_01': dict(tea=False, steps=2), 'PV01_02': dict(tea=True, steps=3)}
V = {}


def ang(k): return math.radians(60 * k + 30)
def nvec(k): return Vector((math.cos(ang(k)), math.sin(ang(k)), 0.))
def lvec(k): return Vector((-math.sin(ang(k)), math.cos(ang(k)), 0.))
def corner(i, r, z=0.): a = math.radians(60 * i); return Vector((r * math.cos(a), r * math.sin(a), z))
def side_frame(k, apo): return T(*(nvec(k) * apo)) @ RZ(ang(k) + math.pi / 2)      # local x along the side, local +y into the pavilion
def half(s): return A_E * (1 - s) * math.tan(math.radians(30))


def roof_pt(k, s, lat, dz=0.):
    """Roof surface of side k at s (0 eave .. 1 apex) and lateral offset lat (metres along the side); dz up."""
    r = A_E * (1 - s)
    h = max(half(s), 1e-6); q = min(abs(lat) / h, 1.)
    sweep = q ** 4 * max(1 - s, 0.) ** 2.2
    p = nvec(k) * r + lvec(k) * lat
    rad = Vector((p.x, p.y, 0.)); rad = rad.normalized() if rad.length > 1e-6 else nvec(k)
    p = p + rad * TIP_OUT * sweep
    z = Z_E + (Z_A - Z_E) * max(s, 0.) ** 1.12 + TIP_UP * sweep
    return Vector((p.x, p.y, z + dz))


def slope_len():
    return sum((roof_pt(0, (i + 1) / 40, 0) - roof_pt(0, i / 40, 0)).length for i in range(40))


def palette():
    P = vl_mats.palette('elderly')
    vw.apply(P, 'elderly')
    P['roof'] = RF.roof_material()
    cm = __import__('cr_mats')
    P['kerb'] = [cm.stone('Kerb_Stone', light=(.2, .19, .165), dark=(.085, .08, .07), ochre=(.24, .2, .14), moss=.9, lichen=.6, crack=.6)] + P['stone']
    P['pave'] = cm.stone('Paving_Stone', light=(.23, .22, .2), dark=(.11, .105, .095), ochre=(.2, .18, .14), moss=.5, lichen=.3, crack=.5)
    P['finial'] = cm.clay('Finial_Clay', body=(.09, .1, .1), glaze=(.05, .058, .06))
    P['col'] = vw.old_wood('Column_Timber', (.06, .03, .016), (.16, .085, .045), weather=(.13, .115, .1), grey=.4, ground_h=.05, period=.05)   # the warm red-brown of the three-view, aged
    return P


# ------------------------------------------------------------------ platform, steps
def clip(poly, k_apo):
    """Clip a convex polygon (list of (x, y)) to the hexagon of apothem k_apo (Sutherland-Hodgman)."""
    out = poly
    for k in range(6):
        n = nvec(k); inside = lambda p: p[0] * n.x + p[1] * n.y <= k_apo
        src, out = out, []
        for i, p in enumerate(src):
            q = src[i - 1]
            if inside(p):
                if not inside(q): out.append(_cut(q, p, n, k_apo))
                out.append(p)
            elif inside(q): out.append(_cut(q, p, n, k_apo))
        if not out: break
    return out


def _cut(a, b, n, d):
    da = a[0] * n.x + a[1] * n.y - d; db = b[0] * n.x + b[1] * n.y - d; t = da / (da - db)
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def platform(P, R):
    apo = R_PLAT * math.cos(math.radians(30))
    hexp = lambda r, z: [tuple(corner(i, r, z)) for i in range(6)]
    Vv, F = [], []
    FP.hull_loft(Vv, F, [hexp(R_PLAT - .06, z) for z in (.0, H_PLAT - .03)])
    mesh('Platform_Core', Vv, F, P['mortar'], group='Stone', grain='z', uvw=.15)
    # kerb stones round each side (two courses), corner blocks
    for k in range(6):
        with xf(side_frame(k, apo)):
            for c, (za, zb) in enumerate(((0., .2), (.2, H_PLAT))):
                x = -R_PLAT / 2 + .2 + (.18 if c else 0.)
                while x < R_PLAT / 2 - .22:
                    L = min(R.uniform(.45, .7), R_PLAT / 2 - .2 - x)
                    if L < .15: break
                    rbox('Kerb_Stone', (x + L / 2, .15, (za + zb) / 2), (L - .015, .3, zb - za - .012), R.choice(P['kerb']), r=.02, amp=.005, freq=2.6,
                         hew=1, chips=1, seed=R.randrange(9999), div=.25, flat='z' if c else 'Z', group='Stone')
                    x += L
    for i in range(6):
        c = corner(i, R_PLAT - .16)
        rbox('Kerb_Corner', (c.x, c.y, H_PLAT / 2), (.34, .34, H_PLAT - .01), P['kerb'][0], r=.025, amp=.006, freq=2.4, hew=1, chips=1, seed=40 + i, div=.25,
             rot=(0, 0, math.radians(60 * i)), flat='zZ', group='Stone')
    # paving: a 0.55 m grid, rotated a little, clipped to the hexagon inside the kerb
    inner = apo - .3; g = .55; rot = math.radians(8)
    cs, sn = math.cos(rot), math.sin(rot)
    for i in range(-5, 6):
        for j in range(-5, 6):
            sq = [((i + a) * g, (j + b) * g) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
            sq = [(x * cs - y * sn, x * sn + y * cs) for x, y in sq]
            poly = clip(sq, inner)
            if len(poly) < 3: continue
            cx = sum(p[0] for p in poly) / len(poly); cy = sum(p[1] for p in poly) / len(poly)
            poly = [(cx + (x - cx) * .985 - .004 * (1 if x > cx else -1), cy + (y - cy) * .985 - .004 * (1 if y > cy else -1)) for x, y in poly]
            area = .5 * abs(sum(poly[a][0] * poly[a - 1][1] - poly[a - 1][0] * poly[a][1] for a in range(len(poly))))
            if area < .01: continue
            zt = H_PLAT + R.uniform(-.006, .004); n = len(poly)
            vs = [(x, y, zt - .07) for x, y in poly] + [(x, y, zt) for x, y in poly]
            fs = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(a, (a + 1) % n, n + (a + 1) % n, n + a) for a in range(n)]
            o = mesh('Paving_Slab', vs, fs, P['pave'], group='Stone', grain='x', uvw=.9)
            m = o.modifiers.new('Soft_edges', 'BEVEL'); m.width = .008; m.segments = 1; m.limit_method = 'ANGLE'
    # steps out from the entrance side
    with xf(side_frame(ENTRY, apo)):
        n = V['steps']; depth = .34
        for i in range(n):                       # i = 0 the outermost, lowest; n + 1 equal risers up to the paving
            h = H_PLAT * (i + 1) / (n + 1); y0 = -(n - i) * depth
            rbox('Step_Stone', (0., (y0 + .06) / 2, h / 2), (1.5 - .05 * i, .06 - y0, h), P['kerb'][0], r=.02, amp=.004, freq=3.,
                 hew=1, chips=1, seed=300 + i, div=.25, flat='zZ', group='Stone')


def column_base(P, i):
    c = corner(i, R_COL, H_PLAT)
    prof = [(.235, 0.), (.25, .03), (.26, .1), (.245, .2), (.21, .26), (.17, .285), (0., .285)]
    lathe('Column_Base', prof, tuple(c), P['kerb'][0], seg=24, group='Stone')
    return c


# ------------------------------------------------------------------ timber frame
def frame(P, R):
    for i in range(6):
        c = column_base(P, i)
        zb = H_PLAT + .28; zt = 2.82
        cyl('Column', (c.x, c.y, (zb + zt) / 2), COL_R, zt - zb, P['col'], verts=20, r2=COL_R * .93, bevel=.008, group='Wood', grain='z')
    apo_c = R_COL * math.cos(math.radians(30)); L = R_COL
    for k in range(6):
        with xf(side_frame(k, apo_c)):
            box('Ring_Beam', (0., 0., 2.7), (L + .1, .2, .26), P['timber'], bevel=.014, seg=2, group='Wood', grain='x')
            box('Eave_Plate', (0., -.08, 2.87), (L + .4, .3, .09), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
            box('Tie_Beam', (0., 0., 2.38), (L - .1, .12, .12), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
            # hanging lattice (gua luo): a frame under the tie beam with a stepped fret, little corner brackets at the columns
            x0, x1 = -L / 2 + .16, L / 2 - .16; zt, zb = 2.32, 2.08
            box('Fret_Bottom', (0., 0., zb), (x1 - x0, .045, .035), P['timber'], bevel=.004, seg=1, group='Wood', grain='x', detail=1)
            for x in (x0, x1):
                box('Fret_Side', (x, 0., (zb + zt) / 2), (.04, .045, zt - zb), P['timber'], bevel=.004, seg=1, group='Wood', grain='z', detail=1)
                box('Fret_Drop', (x, 0., zb - .14), (.04, .045, .28), P['timber'], bevel=.004, seg=1, group='Wood', grain='z', detail=1)
            n = 6
            for q in range(1, n):
                x = x0 + (x1 - x0) * q / n
                hz = (zt - zb) * (.45 if q % 2 else .8)
                box('Fret_Bar', (x, 0., zt - hz / 2), (.028, .035, hz), P['timber'], bevel=0., group='Wood', grain='z', detail=2)
            for q in range(n):
                xa = x0 + (x1 - x0) * q / n; xb = x0 + (x1 - x0) * (q + 1) / n
                zz = zb + (zt - zb) * (.55 if q % 2 else .2)
                box('Fret_Rail', ((xa + xb) / 2, 0., zz), (xb - xa, .035, .028), P['timber'], bevel=0., group='Wood', grain='x', detail=2)
            for sx in (-1, 1):
                box('Fret_Bracket', (sx * (L / 2 - .12), 0., zb - .05), (.12, .05, .05), P['timber'], bevel=.004, seg=1, rot=(0, sx * math.radians(40), 0), group='Wood', grain='x', detail=1)


def railings(P, R):
    apo_c = R_COL * math.cos(math.radians(30)); L = R_COL
    for k in range(6):
        if k == ENTRY: continue
        with xf(side_frame(k, apo_c)):
            x0, x1 = -L / 2 + COL_R, L / 2 - COL_R; Lr = x1 - x0; z0 = H_PLAT
            box('Rail_Top', (0., 0., z0 + .55), (Lr, .08, .06), P['timber'], bevel=.008, seg=2, group='Wood', grain='x')
            box('Rail_Mid', (0., 0., z0 + .43), (Lr, .05, .04), P['timber'], bevel=.005, seg=1, group='Wood', grain='x')
            box('Rail_Bottom', (0., 0., z0 + .07), (Lr, .07, .06), P['timber'], bevel=.006, seg=1, group='Wood', grain='x')
            n = 9
            for q in range(n):
                x = x0 + Lr * (q + .5) / n
                box('Baluster', (x, 0., z0 + .25), (.035, .035, .3), P['timber'], bevel=.004, seg=1, group='Wood', grain='z', detail=1 if q % 2 else 0)
            # bench seat inside: two planks on brackets
            for d, w in ((.12, .17), (.29, .15)):
                box('Bench_Plank', (0., d, z0 + .45 + R.uniform(-.003, .003)), (Lr - .02, w - .01, .04), P['plank'], bevel=.006, seg=2, group='Wood', grain='x')
            for x in (x0 + .25, 0., x1 - .25):
                box('Bench_Bracket', (x, .2, z0 + .22), (.06, .05, .42), P['timber'], bevel=.005, seg=1, group='Wood', grain='z')
                box('Bench_Arm', (x, .19, z0 + .405), (.06, .36, .05), P['timber'], bevel=.005, seg=1, group='Wood', grain='y')


# ------------------------------------------------------------------ roof
def tiles(P):
    sl = slope_len()
    sfac = sl / (12. * COURSE)                                    # t (course_t, 12 slots per unit) -> s: one course = COURSE metres
    R = random.Random('pv-tiles')
    cell = lambda kind, r: (0 if r < .55 else 1 if r < .82 else 2) + (4 if kind == 'roll' else 0)
    jits = {}
    for lod, (nu_p, nu_r, grp, mask) in enumerate(((4, 4, 1, 1), (2, 2, 1, 2), (1, 2, 3, 4))):
        Vv, F, UV, M = [], [], [], []
        for k in range(6):
            for kind, offs, hw in (('pan', 0., RF.PAN_HW), ('roll', .5, RF.ROLL_HW)):
                for j in range(-6, 7):
                    lat0 = (j + offs) * RF.PITCH
                    def s_of(t): return (1 - t) / sfac
                    ks = []
                    for kk in range(12):
                        ta, tb = RF.course_t(kk)
                        if s_of(tb) > .985: break
                        if abs(lat0) + hw * .6 <= half(s_of(tb)) + .03: ks.append(kk)
                    if lod == 2: ks = [kk for kk in ks if all(q in ks for q in range(kk - kk % 3, kk - kk % 3 + 3))]
                    if not ks: continue
                    key = (k, kind, j)
                    if lod == 0: jits[key] = {kk: R.random() for kk in range(12)}
                    rs = jits.get(key) or {kk: .5 for kk in range(12)}
                    place = lambda dx, t, dz, k=k, lat0=lat0: tuple(roof_pt(k, s_of(t), lat0 + dx, dz))
                    RF.strip(Vv, F, UV, M, place, kind, nu_p if kind == 'pan' else nu_r, ks, lambda kk, rs=rs, kind=kind: cell(kind, rs[kk]),
                             (lambda kk: kk % 3) if kind == 'pan' else (lambda kk: (kk + 1) % 3), mask, grp,
                             jit=lambda kk, rs=rs: ((rs[kk] - .5) * .005, 0.))
        RF.uv_part(f'Roof_Tiles_LOD{lod}', Vv, F, UV, M, P['roof'])


def underlay(P):
    for k in range(6):
        nq, ns = 12, 20
        top = lambda i, j, k=k: tuple(roof_pt(k, min(j / ns, .995), (-1 + 2 * i / nq) * half(min(j / ns, .995)) * 1.02, RF.UNDER_TOP))
        bot = lambda i, j, k=k: tuple(roof_pt(k, min(j / ns, .995), (-1 + 2 * i / nq) * half(min(j / ns, .995)) * 1.02, RF.UNDER_TOP - RF.UNDER_T))
        RF.slab_grid(f'Roof_Boards_{k}', nq, ns, top, bot, lambda i, j: True, P['timber'], group='Wood', grain='y')


def rafters_fascia(P):
    s_in = 1 - (R_COL * math.cos(math.radians(30)) - .25) / A_E
    for k in range(6):
        for q in range(-3, 4):
            lat = q * .3
            if abs(lat) > half(0.) - .12: continue
            pts = [tuple(roof_pt(k, s, lat * (1 - s), RF.UNDER_TOP - RF.UNDER_T + .01)) for s in [s_in * a / 4 for a in range(4, -1, -1)]]
            RF.sweep_box('Eave_Rafter', pts, .075, .09, P['timber'], bevel=False, group='Wood', grain='y', uvw=.6)
        pts = [tuple(roof_pt(k, 0., (-1 + 2 * i / 16) * half(0.) * 1.0, RF.UNDER_TOP + .005)) for i in range(17)]
        RF.sweep_box(f'Eave_Fascia_{k}', pts, .05, .2, P['timber'], up=(0, 0, 1), group='Wood', grain='x')


def hips(P):
    for i in range(6):
        k = (i - 1) % 6                                              # corner i is the +lat end of side i-1
        ss = [x / 24 * .96 for x in range(25)]
        body = [tuple(roof_pt(k, s, half(s), .14)) for s in ss]
        RF.sweep_box(f'Hip_Ridge_{i}', body, .2, .17, P['tile'], up=(0, 0, 1), grain='y', group='Stone')
        # round cap tile on top
        Vv, F = [], []; seg = 8
        for s in ss:
            p = roof_pt(k, s, half(s), .14); d = (roof_pt(k, min(s + .02, 1), half(min(s + .02, 1)), .14) - p).normalized()
            side = d.cross(Vector((0, 0, 1))).normalized(); up = side.cross(d).normalized()
            for q in range(seg + 1):
                a = math.pi * q / seg
                Vv.append(tuple(p + side * (.06 * math.cos(a)) + up * (.055 * math.sin(a))))
        for a_ in range(len(ss) - 1):
            for q in range(seg):
                b = a_ * (seg + 1) + q
                F.append((b, b + seg + 1, b + seg + 2, b + 1))
        mesh(f'Hip_Cap_{i}', Vv, F, P['tile'], smooth=True, grain='y', solid=.012, group='Stone')
        # curled end at the eave corner
        p0 = roof_pt(k, 0., half(0.), .14); p1 = roof_pt(k, .06, half(.06), .14); out = (p0 - p1).normalized()
        out.z = 0; out.normalize()
        curl = [p1, p0, p0 + out * .06 + Vector((0, 0, .025)), p0 + out * .11 + Vector((0, 0, .07)), p0 + out * .14 + Vector((0, 0, .13))]
        RF.sweep_box(f'Hip_Curl_{i}', [tuple(c) for c in curl], .15, .11, P['tile'], up=(0, 0, 1), grain='y', group='Stone')
    # finial: stepped base, neck, ball, short tip
    prof = [(.3, Z_A - .12), (.3, Z_A - .02), (.22, Z_A + .03), (.2, Z_A + .1), (.12, Z_A + .14), (.1, Z_A + .18), (0., Z_A + .18)]
    lathe('Finial_Base', prof, (0, 0, 0), P['finial'], seg=24, group='Stone')
    sphere('Finial_Ball', (0, 0, Z_A + .33), .16, P['finial'], seg=20, ring=12, group='Stone')
    lathe('Finial_Tip', [(.06, Z_A + .46), (.04, Z_A + .5), (.0, Z_TOP)], (0, 0, 0), P['finial'], seg=12, group='Stone')
    # round tile ends along the eaves (one per roll column)
    for k in range(6):
        for j in range(-6, 7):
            lat = (j + .5) * RF.PITCH
            if abs(lat) > half(0.) - .05: continue
            p = roof_pt(k, -.004, lat, RF.ROLL_BASE + RF.LIFT + .02)
            cyl('Eave_Cap', tuple(p), .056, .016, P['tile'], rot=(math.pi / 2, 0, ang(k) - math.pi / 2), verts=8, bevel=0., detail=1, group='Stone')


# ------------------------------------------------------------------ furniture, growth
def furniture(P, R):
    z = H_PLAT
    if not V['tea']:
        lathe('Stone_Table', [(.2, z), (.24, z + .04), (.17, z + .12), (.14, z + .5), (.18, z + .62), (.43, z + .66), (.46, z + .7), (.45, z + .75), (0., z + .75)],
              (0, 0, 0), P['pave'], seg=28, group='Stone')
        for q in range(3):
            a = math.radians(120 * q + 90); x, y = .74 * math.cos(a), .74 * math.sin(a)
            lathe('Stone_Stool', [(.16, z), (.19, z + .06), (.2, z + .2), (.18, z + .38), (.15, z + .42), (0., z + .42)], (x, y, 0), P['pave'], seg=20, group='Stone')
    else:
        box('Tea_Table_Top', (0., .25, z + .4), (1.25, .5, .05), P['plank'], bevel=.008, seg=2, group='Wood', grain='x')
        for sx in (-1, 1):
            box('Tea_Table_Leg', (sx * .52, .25, z + .19), (.07, .4, .38), P['timber'], bevel=.006, seg=1, group='Wood', grain='z')
        box('Tea_Table_Stretcher', (0., .25, z + .08), (1.0, .05, .05), P['timber'], bevel=.004, seg=1, group='Wood', grain='x', detail=1)
        for sx in (-.35, .35):
            box('Low_Stool', (sx, -.35, z + .16), (.36, .26, .04), P['plank'], bevel=.006, seg=2, group='Wood', grain='x')
            for dx in (-.14, .14):
                box('Low_Stool_Leg', (sx + dx, -.35, z + .07), (.04, .22, .14), P['timber'], bevel=.004, seg=1, group='Wood', grain='z')
        clay_jar(P, 'Tea_Stove', (-.95, -.15, z), .45, seed=.3)
        cyl('Kettle', (-.95, -.15, z + .33 + .07), .1, .14, P['iron'], verts=16, r2=.07, group='Main', grain='z')
        along('Kettle_Spout', (-.87, -.15, z + .43), (-.78, -.15, z + .5), .014, P['iron'], verts=8, group='Main', detail=1)
        for q in range(3):
            cyl('Tea_Cup', (-.2 + q * .16, .3, z + .425 + .025), .035, .05, P['clay'], verts=12, r2=.028, group='Main', detail=1)


def growth(P, R):
    for _ in range(36):
        a = R.uniform(0, math.tau); r = R_PLAT + R.uniform(.05, .3)
        x, y = r * math.cos(a), r * math.sin(a)
        if y < -1.5 and abs(x) < 1.0: continue
        FP.grass_tuft('Base_Weed', (x, y, 0.), R.randint(4, 8), R.uniform(.12, .3), P['grass'] if R.random() < .7 else P['dry'], R, lean=.3, detail=1, spread=.025)


def collision():
    Vv, F = [], []
    hexp = lambda r, z: [tuple(corner(i, r, z)) for i in range(6)]
    FP.hull_loft(Vv, F, [hexp(R_PLAT, z) for z in (0., H_PLAT)])
    apo = R_PLAT * math.cos(math.radians(30))
    n = nvec(ENTRY); l = lvec(ENTRY)
    for s in range(V['steps'] - 1):
        d0 = apo + s * .34; d1 = apo + (s + 1) * .34 + .01; h = H_PLAT * (V['steps'] - 1 - s) / V['steps']
        pts = lambda d, z: [tuple(n * d + l * w + Vector((0, 0, z))) for w in (-.75, .75)]
        sec = lambda z: [*pts(d0, z), *pts(d1, z)[::-1]]
        FP.hull_loft(Vv, F, [sec(0.), sec(h)])
    for i in range(6):
        c = corner(i, R_COL)
        FP.hull_loft(Vv, F, [[(c.x + dx, c.y + dy, z) for dx, dy in ((-.15, -.15), (.15, -.15), (.15, .15), (-.15, .15))] for z in (H_PLAT, 2.8)])
    apo_c = R_COL * math.cos(math.radians(30))
    for k in range(6):
        if k == ENTRY: continue
        a = corner(k, R_COL); b = corner(k + 1, R_COL); inn = -nvec(k) * .42
        sec = lambda z: [(a.x, a.y, z), (b.x, b.y, z), (b.x + inn.x, b.y + inn.y, z), (a.x + inn.x, a.y + inn.y, z)]
        FP.hull_loft(Vv, F, [sec(H_PLAT), sec(H_PLAT + .6)])
    if not V['tea']:
        FP.hull_loft(Vv, F, [[(.45 * math.cos(math.radians(60 * q)), .45 * math.sin(math.radians(60 * q)), z) for q in range(6)] for z in (H_PLAT, H_PLAT + .75)])
    else:
        FP.hull_loft(Vv, F, [[(x, y, z) for x, y in ((-.63, 0.), (.63, 0.), (.63, .5), (-.63, .5))] for z in (H_PLAT, H_PLAT + .43)])
    return Vv, F


def build_for(aid):
    def build(P):
        V.clear(); V.update(VAR[aid])
        R = random.Random(aid)
        platform(P, R); frame(P, R); railings(P, R)
        tiles(P); underlay(P); rafters_fascia(P); hips(P)
        furniture(P, R); growth(P, R)
        apo = R_PLAT * math.cos(math.radians(30))
        e = nvec(ENTRY) * (apo + .34 * V['steps'])
        socket('Socket_Entrance', (e.x, e.y, 0.), rot=(0, 0, math.pi))
        socket('Socket_Centre', (0., 0., H_PLAT))
        S['collision_mesh'] = collision()
        S['prop'] = dict(kind='pv01')
        __import__('vl_house').occluded_uvw()
    return build


NOTE = {
    'PV01_01': ('六角瓦頂涼亭（三視圖 PV01-cand-1，溪邊 (−28, 14)）：台基對角 4.0 m、高 0.42 m，亂石芯、四周鑿面條石與角石、頂上鋪石板，入口兩級石階朝 −Y。'
                '六根 0.27 m 圓木柱立在鼓形石礎上（柱圈對角 3.24 m），柱頭一圈額枋和穿枋，枋下一排掛落；五面矮欄杆內側有兩片木板座，入口那面敞開。'
                '屋頂六角攢尖，凹曲面，簷口 2.77 m，屋角往上往外翹，頂 3.98 m，寶頂到 4.50 m；VL 的筒瓦板瓦逐列鋪在六個面（共用 VL 瓦片貼圖），'
                '下有望板、椽子、封簷板，六條戧脊加圓脊瓦、角上捲起，寶頂是台座加圓珠。亭中一張石桌、三個石鼓凳。'
                '材質用 Josh 的 VL／VH 民居（舊木、長苔的石頭、VL 瓦），柱子是帶紅褐的舊木。碰撞：台基、台階、六柱、五面欄杆、石桌。'),
    'PV01_02': ('六角瓦頂涼亭第二種（出口路的茶亭）：亭身同 PV01_01，入口三級石階；亭中改成一張長木茶几、兩張矮凳、一個陶爐上坐鐵壺、三個茶杯。'),
}
NAME = {'PV01_01': 'PV01_01_CreeksidePavilion', 'PV01_02': 'PV01_02_TeaPavilion'}


def register(ASSETS):
    for vid, aid in NAME.items():
        ASSETS[aid] = dict(
            zh='六角瓦頂涼亭', kind='pv01', palette=palette, build=build_for(vid), limit=(5.2, 5.2, 4.55), tex=2048, ver='v001',
            box=((-2.6, -2.95, 0.), (2.6, 2.5, 4.55)), ref='PV01/PV01-cand-1', slot='A1_QingxiVillage_Pavilion', minTier='standard', clamp_max=.03, uv_shape='CONVEX',
            atlases={'Stone': ['Stone', 'Main', 'Detail_Small'], 'Wood': ['Wood']},   # the few Main parts (grass, iron, cups) share the stone atlas
            origin="the pavilion's centre axis at ground level (z = 0 under the platform), entrance steps toward -Y",
            method=('procedural mesh construction (art/source/a1-pavilion-cottage-c/pv01.py on the village-houses-b kit: vl_roof tile strips laid on a '
                    'six-sided pyramidal roof, cr_parts stones, vh_wood timber); procedural shaders baked to two 2048 atlases (Stone with the small Main parts, Wood); '
                    'roof tiles on the shared 1024 VL tile texture (VL_Shared)'),
            based_on='three-view PV01-cand-1, the grey model (build_pv.py) and the work pack sizes; materials, tile cells and part builders from art/source/village-houses-b/ (Josh)',
            note=NOTE[vid])
