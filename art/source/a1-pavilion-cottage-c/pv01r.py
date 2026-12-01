"""PV01_03 rectangular hip-and-gable (xieshan) creekside pavilion (C's 11/28 A1 pack, batch A, added to match concept 1), on Josh's
village-houses-b kit and PV01's materials.

Concept 1 draws the creekside pavilion at (-28, 14) as a rectangular pavilion with a hip-and-gable roof, while the work pack text says
hexagonal; PV01_01 (hexagonal) stays as the pack asks, this one follows concept 1 so the core group can pick.
Three-view: art/references/PV01/PV01-rect-cand-3.png (picked 92/100 in prompt.txt).

Plan (metres; origin on the centre at ground level, entrance steps toward -Y): platform 4.4 x 3.0, 0.45 high (rubble core, kerb stones,
corner blocks, paving); six round columns (three along the front, three along the back: x = -1.88, 0, 1.88; y = +-0.95) on drum stone
bases; ring beams, tie beams with a hanging lattice in each bay, a cross beam over the middle; low railings with plank benches in five
bays, the front-left bay open to three steps. Roof: single eave hip-and-gable, eave line 5.4 x 3.5 at 2.85 m, the four corners swept up
and out; front and back slopes to the main ridge (3.70 m), the end slopes rise to a small timber gable at x = +-1.65 m; VL pan-and-roll
tiles laid course by course on all four slopes (shared VL tile texture, own UVs, per LOD), board underlay, rafters, fascia; four hip
ridges with curled ends, the gable rake ridges, the main ridge with scrolled ends, a small hanging-fish board on each gable.
"""
import math, random
from mathutils import Vector
from ti_core import S, box, cyl, mesh, lathe, socket, xf, T, RZ
from cr_parts import rbox
import fr_parts as FP
import vl_roof as RF
from vh_court import along
import pv01

PX, PY, H_PLAT = 2.2, 1.5, .45              # platform half sizes, height
CX, CY, COL_R = 1.88, .95, .13              # column lines
X_E, Y_E = 2.7, 1.75                       # eave line half sizes
Z_E, RISE = 2.85, .85                      # eave height, rise to the main ridge
X_G = 1.65                                  # gable plane (end slopes stop here)
OV = .15                                    # front/back slopes run past the gable by this
D_G = X_E - X_G                             # depth of the end slopes
S_G = D_G / Y_E                             # s of the gable foot
TIP_OUT, TIP_UP = .22, .33
COURSE = .27
N = {0: Vector((0, -1, 0)), 1: Vector((1, 0, 0)), 2: Vector((0, 1, 0)), 3: Vector((-1, 0, 0))}     # slope k: front, east, back, west
L = {k: Vector((-n.y, n.x, 0)) for k, n in N.items()}                                              # lateral (counter-clockwise)
EAVE = {0: Y_E, 1: X_E, 2: Y_E, 3: X_E}
SMAX = {0: .995, 1: S_G, 2: .995, 3: S_G}
STEPS = 3
ENTRY_X = -CX / 2                           # the open bay


def ang(k): return math.atan2(N[k].y, N[k].x)


def half(k, s):
    d = s * Y_E
    if k in (0, 2): return max(X_E - d, X_G + OV)
    return max(Y_E - d, 1e-6)


def zf(s): return Z_E + RISE * max(s, 0.) ** 1.35


def roof_pt(k, s, lat, dz=0.):
    """Roof surface of slope k at s (0 eave .. 1 ridge; the end slopes stop at S_G) and lateral offset lat; dz up."""
    d = s * Y_E
    h = half(k, s); q = min(abs(lat) / h, 1.)
    sweep = q ** 2.6 * max(1 - s / S_G, 0.) ** 2.2          # a long eave curve, the whole eave rising toward the corners (concept 1)
    p = N[k] * (EAVE[k] - d) + L[k] * lat
    out = (N[k] + L[k] * (1 if lat >= 0 else -1) * q)
    out = out.normalized() if out.length > 1e-6 else N[k]
    p = p + out * TIP_OUT * sweep
    return Vector((p.x, p.y, zf(s) + TIP_UP * sweep + dz))


def slope_len():
    return sum((roof_pt(0, (i + 1) / 40, 0) - roof_pt(0, i / 40, 0)).length for i in range(40))


# ------------------------------------------------------------------ platform, steps
def platform(P, R):
    box('Platform_Core', (0., 0., (H_PLAT - .03) / 2), (2 * PX - .12, 2 * PY - .12, H_PLAT - .03), P['mortar'], bevel=0., group='Stone', grain='z', uvw=.15)
    for k in range(4):
        E = PY if k in (0, 2) else PX; Ls = 2 * (PX if k in (0, 2) else PY)
        with xf(T(*(N[k] * E)) @ RZ(ang(k) + math.pi / 2)):
            for c, (za, zb) in enumerate(((0., .22), (.22, H_PLAT))):
                x = -Ls / 2 + .2 + (.18 if c else 0.)
                while x < Ls / 2 - .22:
                    Lk = min(R.uniform(.45, .75), Ls / 2 - .2 - x)
                    if Lk < .15: break
                    rbox('Kerb_Stone', (x + Lk / 2, .15, (za + zb) / 2), (Lk - .015, .3, zb - za - .012), R.choice(P['kerb']), r=.02, amp=.005, freq=2.6,
                         hew=1, chips=1, seed=R.randrange(9999), div=.25, flat='z' if c else 'Z', group='Stone')
                    x += Lk
    for sx in (-1, 1):
        for sy in (-1, 1):
            rbox('Kerb_Corner', (sx * (PX - .17), sy * (PY - .17), H_PLAT / 2), (.34, .34, H_PLAT - .01), P['kerb'][0], r=.025, amp=.006, freq=2.4, hew=1, chips=1,
                 seed=40 + sx + 3 * sy, div=.25, flat='zZ', group='Stone')
    # paving: staggered courses of slabs inside the kerb
    xi, yi = PX - .3, PY - .3; g = .55; row = 0; y = -yi
    while y < yi - .05:
        h = min(R.uniform(.42, .6), yi - y); x = -xi - (g / 2 if row % 2 else 0.)
        while x < xi - .05:
            w = R.uniform(.45, .7); a, b = max(x, -xi), min(x + w, xi)
            if b - a > .1:
                zt = H_PLAT + R.uniform(-.006, .004)
                box('Paving_Slab', ((a + b) / 2, y + h / 2, zt - .035), (b - a - .012, h - .012, .07), P['pave'], bevel=.008, seg=1, group='Stone', grain='x', uvw=.9)
            x += w
        y += h; row += 1
    for i in range(STEPS):                       # i = 0 the outermost, lowest
        hh = H_PLAT * (i + 1) / (STEPS + 1); y0 = -PY - (STEPS - i) * .32
        rbox('Step_Stone', (ENTRY_X, (y0 - PY + .06) / 2, hh / 2), (1.6 - .05 * i, -PY + .06 - y0, hh), P['kerb'][0], r=.02, amp=.004, freq=3.,
             hew=1, chips=1, seed=300 + i, div=.25, flat='zZ', group='Stone')


# ------------------------------------------------------------------ timber frame
COLS = [(x, y) for y in (-CY, CY) for x in (-CX, 0., CX)]
Z_COL = 2.9


def fret(P, Lb):
    """A hanging lattice (gua luo) under a tie beam in a local frame (x along the bay, centred), as PV01."""
    x0, x1 = -Lb / 2 + .16, Lb / 2 - .16; zt, zb = 2.4, 2.16
    box('Fret_Bottom', (0., 0., zb), (x1 - x0, .045, .035), P['timber'], bevel=.004, seg=1, group='Wood', grain='x', detail=1)
    for x in (x0, x1):
        box('Fret_Side', (x, 0., (zb + zt) / 2), (.04, .045, zt - zb), P['timber'], bevel=.004, seg=1, group='Wood', grain='z', detail=1)
        box('Fret_Drop', (x, 0., zb - .14), (.04, .045, .28), P['timber'], bevel=.004, seg=1, group='Wood', grain='z', detail=1)
    n = 6
    for q in range(1, n):
        x = x0 + (x1 - x0) * q / n; hz = (zt - zb) * (.45 if q % 2 else .8)
        box('Fret_Bar', (x, 0., zt - hz / 2), (.028, .035, hz), P['timber'], bevel=0., group='Wood', grain='z', detail=2)
    for q in range(n):
        xa = x0 + (x1 - x0) * q / n; xb = x0 + (x1 - x0) * (q + 1) / n
        box('Fret_Rail', ((xa + xb) / 2, 0., zb + (zt - zb) * (.55 if q % 2 else .2)), (xb - xa, .035, .028), P['timber'], bevel=0., group='Wood', grain='x', detail=2)
    for sx in (-1, 1):
        box('Fret_Bracket', (sx * (Lb / 2 - .12), 0., zb - .05), (.12, .05, .05), P['timber'], bevel=.004, seg=1, rot=(0, sx * math.radians(40), 0), group='Wood', grain='x', detail=1)


def bays():
    """(name, centre, angle, length, railed): local +y points into the pavilion."""
    out = []
    for xa in (-CX, 0.):
        xc = xa + CX / 2
        out.append(('Front', (xc, -CY), 0., CX, abs(xc - ENTRY_X) > .1))
        out.append(('Back', (xc, CY), math.pi, CX, True))
    out.append(('East', (CX, 0.), math.pi / 2, 2 * CY, True))
    out.append(('West', (-CX, 0.), -math.pi / 2, 2 * CY, True))
    return out


def frame(P, R):
    for x, y in COLS:
        prof = [(.235, 0.), (.25, .03), (.26, .1), (.245, .2), (.21, .26), (.17, .285), (0., .285)]
        lathe('Column_Base', prof, (x, y, H_PLAT), P['kerb'][0], seg=24, group='Stone')
        zb = H_PLAT + .28
        cyl('Column', (x, y, (zb + Z_COL) / 2), COL_R, Z_COL - zb, P['col'], verts=20, r2=COL_R * .93, bevel=.008, group='Wood', grain='z')
    for sy in (-1, 1):
        box('Ring_Beam', (0., sy * CY, 2.76), (2 * CX + .12, .2, .26), P['timber'], bevel=.014, seg=2, group='Wood', grain='x')
        box('Eave_Plate', (0., sy * (CY + .06), 2.93), (2 * CX + .5, .3, .09), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
    for sx in (-1, 1):
        box('Ring_Beam', (sx * CX, 0., 2.76), (.2, 2 * CY - .1, .26), P['timber'], bevel=.014, seg=2, group='Wood', grain='y')
        box('Eave_Plate', (sx * (CX + .06), 0., 2.93), (.3, 2 * CY + .5, .09), P['timber'], bevel=.01, seg=2, group='Wood', grain='y')
    box('Cross_Beam', (0., 0., 2.86), (.18, 2 * CY + .1, .22), P['timber'], bevel=.012, seg=2, group='Wood', grain='y')
    for sx in (-1, 1):                             # beams carrying the gables
        box('Gable_Beam', (sx * X_G, 0., 2.98), (.16, 2 * CY + .6, .16), P['timber'], bevel=.012, seg=2, group='Wood', grain='y')
    box('Ridge_Post', (0., 0., (2.97 + zf(1.) - .14) / 2), (.14, .14, zf(1.) - .14 - 2.97), P['timber'], bevel=.01, seg=2, group='Wood', grain='z')
    for name, (cx, cy), a, Lb, railed in bays():
        with xf(T(cx, cy, 0.) @ RZ(a)):
            box('Tie_Beam', (0., 0., 2.46), (Lb - .1, .12, .12), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
            fret(P, Lb)


def railings(P, R):
    for name, (cx, cy), a, Lb, railed in bays():
        if not railed: continue
        with xf(T(cx, cy, 0.) @ RZ(a)):
            x0, x1 = -Lb / 2 + COL_R, Lb / 2 - COL_R; Lr = x1 - x0; z0 = H_PLAT
            box('Rail_Top', (0., 0., z0 + .55), (Lr, .08, .06), P['timber'], bevel=.008, seg=2, group='Wood', grain='x')
            box('Rail_Mid', (0., 0., z0 + .43), (Lr, .05, .04), P['timber'], bevel=.005, seg=1, group='Wood', grain='x')
            box('Rail_Bottom', (0., 0., z0 + .07), (Lr, .07, .06), P['timber'], bevel=.006, seg=1, group='Wood', grain='x')
            n = max(5, int(round(Lr / .18)))
            for q in range(n):
                box('Baluster', (x0 + Lr * (q + .5) / n, 0., z0 + .25), (.035, .035, .3), P['timber'], bevel=.004, seg=1, group='Wood', grain='z', detail=1 if q % 2 else 0)
            for d, w in ((.12, .17), (.29, .15)):
                box('Bench_Plank', (0., d, z0 + .45 + R.uniform(-.003, .003)), (Lr - .02, w - .01, .04), P['plank'], bevel=.006, seg=2, group='Wood', grain='x')
            for x in (x0 + .25, 0., x1 - .25):
                box('Bench_Bracket', (x, .2, z0 + .22), (.06, .05, .42), P['timber'], bevel=.005, seg=1, group='Wood', grain='z')
                box('Bench_Arm', (x, .19, z0 + .405), (.06, .36, .05), P['timber'], bevel=.005, seg=1, group='Wood', grain='y')


# ------------------------------------------------------------------ roof
def tiles(P):
    sl = slope_len(); sfac = sl / (12. * COURSE)
    R = random.Random('pv01r-tiles')
    cell = lambda kind, r: (0 if r < .45 else 1 if r < .72 else 2) + (4 if kind == 'roll' else 0)     # concept 1: plenty of moss
    jits = {}
    for lod, (nu_p, nu_r, grp, mask) in enumerate(((4, 4, 1, 1), (2, 2, 1, 2), (1, 2, 3, 4))):
        Vv, F, UV, M = [], [], [], []
        for k in range(4):
            jn = 12 if k in (0, 2) else 8
            for kind, offs, hw in (('pan', 0., RF.PAN_HW), ('roll', .5, RF.ROLL_HW)):
                for j in range(-jn, jn + 1):
                    lat0 = (j + offs) * RF.PITCH
                    s_of = lambda t: (1 - t) / sfac
                    ks = []
                    for kk in range(12):
                        ta, tb = RF.course_t(kk)
                        if s_of(tb) > SMAX[k] - (.01 if k in (0, 2) else -.02): break
                        if abs(lat0) + hw * .6 <= half(k, s_of(tb)) + .03: ks.append(kk)
                    if lod == 2: ks = [kk for kk in ks if all(q in ks for q in range(kk - kk % 3, kk - kk % 3 + 3))]
                    if not ks: continue
                    key = (k, kind, j)
                    if lod == 0: jits[key] = {kk: R.random() for kk in range(12)}
                    rs = jits.get(key) or {kk: .5 for kk in range(12)}
                    place = lambda dx, t, dz, k=k, lat0=lat0, s_of=s_of: tuple(roof_pt(k, s_of(t), lat0 + dx, dz))
                    RF.strip(Vv, F, UV, M, place, kind, nu_p if kind == 'pan' else nu_r, ks, lambda kk, rs=rs, kind=kind: cell(kind, rs[kk]),
                             (lambda kk: kk % 3) if kind == 'pan' else (lambda kk: (kk + 1) % 3), mask, grp,
                             jit=lambda kk, rs=rs: ((rs[kk] - .5) * .005, 0.))
        RF.uv_part(f'Roof_Tiles_LOD{lod}', Vv, F, UV, M, P['roof'])


def underlay(P):
    for k in range(4):
        nq, ns = (16 if k in (0, 2) else 10), 20
        sj = lambda j, k=k: min(j / ns * SMAX[k], SMAX[k])
        top = lambda i, j, k=k: tuple(roof_pt(k, sj(j), (-1 + 2 * i / nq) * half(k, sj(j)) * 1.01, RF.UNDER_TOP))
        bot = lambda i, j, k=k: tuple(roof_pt(k, sj(j), (-1 + 2 * i / nq) * half(k, sj(j)) * 1.01, RF.UNDER_TOP - RF.UNDER_T))
        RF.slab_grid(f'Roof_Boards_{k}', nq, ns, top, bot, lambda i, j: True, P['timber'], group='Wood', grain='y')


def rafters_fascia(P):
    for k in range(4):
        col = CY if k in (0, 2) else CX
        s_in = min((EAVE[k] - col + .3) / Y_E, SMAX[k] - .02)
        for q in range(-9, 10):
            lat = q * .32
            if abs(lat) > half(k, s_in) - .1: continue
            pts = [tuple(roof_pt(k, s, lat, RF.UNDER_TOP - RF.UNDER_T + .01)) for s in [s_in * a / 4 for a in range(4, -1, -1)]]
            RF.sweep_box('Eave_Rafter', pts, .075, .09, P['timber'], bevel=False, group='Wood', grain='y', uvw=.6)
        pts = [tuple(roof_pt(k, 0., (-1 + 2 * i / 24) * half(k, 0.), RF.UNDER_TOP + .005)) for i in range(25)]
        RF.sweep_box(f'Eave_Fascia_{k}', pts, .05, .2, P['timber'], up=(0, 0, 1), group='Wood', grain='x')


def cap_tile(name, pts, P, r=.06):
    """A round cap tile along pts (half cylinder on top)."""
    Vv, F = [], []; seg = 8
    for a_, p in enumerate(pts):
        d = (pts[min(a_ + 1, len(pts) - 1)] - pts[max(a_ - 1, 0)]).normalized()
        side = d.cross(Vector((0, 0, 1))).normalized(); up = side.cross(d).normalized()
        for q in range(seg + 1):
            a = math.pi * q / seg
            Vv.append(tuple(p + side * (r * math.cos(a)) + up * (r * .92 * math.sin(a))))
    for a_ in range(len(pts) - 1):
        for q in range(seg):
            b = a_ * (seg + 1) + q
            F.append((b, b + seg + 1, b + seg + 2, b + 1))
    mesh(name, Vv, F, P['tile'], smooth=True, grain='y', solid=.012, group='Stone')


def ridges(P):
    zr = zf(1.)
    # main ridge between the gables, scrolled ends
    x1 = X_G + OV + .02
    RF.sweep_box('Ridge_Body', [(x, 0., zr + .2) for x in [(-x1 + 2 * x1 * i / 20) for i in range(21)]], .3, .24, P['tile'], up=(0, 0, 1), grain='x', group='Stone')
    cap_tile('Ridge_Cap', [Vector((x, 0., zr + .2)) for x in [(-x1 + 2 * x1 * i / 20) for i in range(21)]], P, r=.085)
    for sx in (-1, 1):
        x = sx * x1; z0 = zr + .2
        loop = [(x - sx * .3, 0., z0), (x - sx * .05, 0., z0 + .01), (x + sx * .06, 0., z0 + .06), (x + sx * .1, 0., z0 + .14), (x + sx * .09, 0., z0 + .22),
                (x + sx * .04, 0., z0 + .27), (x - sx * .03, 0., z0 + .28), (x - sx * .08, 0., z0 + .24)]
        RF.sweep_box(f'Ridge_Scroll_{sx}', [(p[0], p[1] + .08, p[2]) for p in loop], .11, .16, P['tile'], up=(0, 1, 0), grain='x', group='Stone')
        box('Ridge_Scroll_Foot', (x - sx * .14, 0., z0 - .02), (.36, .26, .1), P['tile'], bevel=.01, seg=1, group='Stone', grain='x')
    # gable rake ridges along the front/back slopes at the gable, from the gable foot to the main ridge
    for k in (0, 2):
        for sgn in (-1, 1):
            lat = sgn * (X_G + OV - .08)
            ss = [S_G - .03 + (1. - S_G + .03) * i / 12 for i in range(13)]
            pts = [roof_pt(k, s, lat, .12) for s in ss]
            RF.sweep_box('Rake_Ridge', [tuple(p) for p in pts], .17, .15, P['tile'], up=(0, 0, 1), grain='y', group='Stone')
            cap_tile('Rake_Cap', pts, P, r=.05)
    # hip ridges from the gable foot down to the four eave corners, curled ends
    for k in (0, 2):
        for sgn in (-1, 1):
            ss = [S_G * (1 - i / 16) for i in range(17)]
            pts = [roof_pt(k, s, sgn * half(k, s), .13) for s in ss]
            RF.sweep_box('Hip_Ridge', [tuple(p) for p in pts], .2, .17, P['tile'], up=(0, 0, 1), grain='y', group='Stone')
            cap_tile('Hip_Cap', pts, P, r=.06)
            p0 = pts[-1]; p1 = pts[-3]; out = (p0 - p1); out.z = 0; out.normalize()
            curl = [p1, p0, p0 + out * .07 + Vector((0, 0, .035)), p0 + out * .13 + Vector((0, 0, .1)), p0 + out * .15 + Vector((0, 0, .19)),
                    p0 + out * .11 + Vector((0, 0, .26))]
            RF.sweep_box('Hip_Curl', [tuple(c) for c in curl], .15, .11, P['tile'], up=(0, 0, 1), grain='y', group='Stone')
    # round tile ends along the eaves
    for k in range(4):
        jn = 12 if k in (0, 2) else 8
        for j in range(-jn, jn + 1):
            lat = (j + .5) * RF.PITCH
            if abs(lat) > half(k, 0.) - .1: continue
            p = roof_pt(k, -.004, lat, RF.ROLL_BASE + RF.LIFT + .02)
            cyl('Eave_Cap', tuple(p), .056, .016, P['tile'], rot=(math.pi / 2, 0, ang(k) - math.pi / 2), verts=8, bevel=0., detail=1, group='Stone')


def gables(P):
    """The small timber gables at x = +-X_G above the end slopes: a board face under the rake, a sill beam, barge boards and a hanging
    fish board at the apex."""
    w = Y_E - D_G; zb = zf(S_G) + RF.UNDER_TOP - RF.UNDER_T
    for sx in (-1, 1):
        x = sx * X_G
        Vv, F = [], []; n = 16
        ys = [-w + 2 * w * i / n for i in range(n + 1)]
        top = lambda y: zf(1 - abs(y) / Y_E) + RF.UNDER_TOP - RF.UNDER_T - .01
        for y in ys:
            for t in (-.03, .03):
                Vv.append((x + t, y, zb - .02)); Vv.append((x + t, y, top(y)))
        for i in range(n):
            a = i * 4; b = a + 4
            F += [(a, b, b + 1, a + 1), (a + 2, a + 3, b + 3, b + 2), (a + 1, b + 1, b + 3, a + 3), (a, a + 2, b + 2, b)]
        F += [(0, 1, 3, 2), (n * 4, n * 4 + 2, n * 4 + 3, n * 4 + 1)]
        o = mesh('Gable_Board', Vv, F, P['boards'], group='Wood', grain='z', uvw=.6)
        import bmesh
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
        for q in range(-3, 4):                        # board joints
            y = q * w / 3.5
            if abs(y) > w - .08: continue
            box('Gable_Batten', (x + sx * .04, y, (zb + top(y)) / 2), (.025, .04, top(y) - zb - .04), P['timber'], bevel=.004, seg=1, group='Wood', grain='z', detail=1)
        box('Gable_Sill', (x + sx * .03, 0., zb + .02), (.1, 2 * w + .1, .12), P['timber'], bevel=.01, seg=2, group='Wood', grain='y')
        xo = sx * (X_G + OV - .02)
        for k in (0, 2):
            ss = [S_G - .05 + (1. - S_G + .05) * i / 14 for i in range(15)]
            RF.sweep_box('Barge_Board', [tuple(roof_pt(k, s, (1 if k == 0 else -1) * xo, RF.UNDER_TOP - .005)) for s in ss], .045, .2, P['timber'],
                         up=(0, 0, 1), group='Wood', grain='y')
        zt = zf(1.) + RF.UNDER_TOP - .2
        box('Hanging_Fish', (xo + sx * .03, 0., zt - .16), (.04, .16, .34), P['timber'], bevel=.01, seg=2, group='Wood', grain='z')
        box('Hanging_Fish_Tail', (xo + sx * .03, 0., zt - .35), (.04, .26, .07), P['timber'], bevel=.01, seg=2, group='Wood', grain='y', detail=1)


# ------------------------------------------------------------------ furniture, growth, collision
TABLE = (.9, .05)


def furniture(P, R):
    z = H_PLAT; tx, ty = TABLE
    lathe('Stone_Table', [(.2, z), (.24, z + .04), (.17, z + .12), (.14, z + .5), (.18, z + .62), (.43, z + .66), (.46, z + .7), (.45, z + .75), (0., z + .75)],
          (tx, ty, 0), P['pave'], seg=28, group='Stone')
    for q in range(3):
        a = math.radians(120 * q + 30); x, y = tx + .72 * math.cos(a), ty + .66 * math.sin(a)
        lathe('Stone_Stool', [(.16, z), (.19, z + .06), (.2, z + .2), (.18, z + .38), (.15, z + .42), (0., z + .42)], (x, y, 0), P['pave'], seg=20, group='Stone')


def growth(P, R):
    for _ in range(40):
        side = R.random()
        if side < .5: x, y = R.uniform(-PX, PX), R.choice((-1, 1)) * (PY + R.uniform(.05, .3))
        else: x, y = R.choice((-1, 1)) * (PX + R.uniform(.05, .3)), R.uniform(-PY, PY)
        if y < 0 and abs(x - ENTRY_X) < .95: continue
        FP.grass_tuft('Base_Weed', (x, y, 0.), R.randint(4, 8), R.uniform(.12, .3), P['grass'] if R.random() < .7 else P['dry'], R, lean=.3, detail=1, spread=.025)


def collision():
    Vv, F = [], []
    def prism(x0, x1, y0, y1, z0, z1):
        FP.hull_loft(Vv, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    prism(-PX, PX, -PY, PY, 0., H_PLAT)
    for s in range(STEPS):
        hh = H_PLAT * (STEPS - s) / (STEPS + 1); prism(ENTRY_X - .8, ENTRY_X + .8, -PY - (s + 1) * .32 - .01, -PY - s * .32, 0., hh)
    for x, y in COLS:
        prism(x - .15, x + .15, y - .15, y + .15, H_PLAT, Z_COL)
    for name, (cx, cy), a, Lb, railed in bays():
        if not railed: continue
        c, s_ = math.cos(a), math.sin(a)
        pts = lambda z: [(cx + c * u - s_ * v, cy + s_ * u + c * v, z) for u, v in ((-Lb / 2, -.04), (Lb / 2, -.04), (Lb / 2, .42), (-Lb / 2, .42))]
        FP.hull_loft(Vv, F, [pts(H_PLAT), pts(H_PLAT + .6)])
    tx, ty = TABLE
    FP.hull_loft(Vv, F, [[(tx + .45 * math.cos(math.radians(60 * q)), ty + .45 * math.sin(math.radians(60 * q)), z) for q in range(6)] for z in (H_PLAT, H_PLAT + .75)])
    return Vv, F


def build(P):
    R = random.Random('PV01_03')
    platform(P, R); frame(P, R); railings(P, R)
    tiles(P); underlay(P); rafters_fascia(P); ridges(P); gables(P)
    furniture(P, R); growth(P, R)
    socket('Socket_Entrance', (ENTRY_X, -PY - .32 * STEPS, 0.), rot=(0, 0, math.pi))
    socket('Socket_Centre', (0., 0., H_PLAT))
    S['collision_mesh'] = collision()
    S['prop'] = dict(kind='pv01r')
    __import__('vl_house').occluded_uvw()


NOTE = ('長方形歇山涼亭（溪邊，照概念圖 1；三視圖 PV01-rect-cand-3）：工作包寫六角，但概念圖 1 的溪邊亭是長方形歇山頂，所以多做這一件讓核心組選；'
        'PV01_01 六角照工作包保留。台基 4.4 × 3.0 m、高 0.45 m（亂石芯、四周條石與角石、鋪石板），前面左跨三級石階。'
        '六根 0.26 m 圓木柱（前三後三，開間 1.88 m、進深 1.9 m）立在鼓形石礎上，柱頭額枋一圈，每跨穿枋下一排掛落；五跨矮欄杆內側有木板座，左前跨敞開。'
        '屋頂單簷歇山：簷口 5.4 × 3.5 m、高 2.85 m，四個屋角往上往外翹；前後坡到正脊 3.70 m，兩端的歇山坡上到 x = ±1.65 m 的小山花（木板、博風板、懸魚）；'
        'VL 筒瓦板瓦逐列鋪四個坡（共用 VL 瓦片貼圖、苔多一點），下有望板、椽子、封簷板；四條戧脊加圓脊瓦、角上捲起，兩側垂脊，正脊兩端捲尾（到約 4.2 m）。'
        '亭中石桌、三個石鼓凳。材質同 PV01（Josh 的 VL／VH 民居：舊木、長苔的石頭、VL 瓦，柱子是帶紅褐的舊木）。'
        '碰撞：台基、台階、六柱、五跨欄杆、石桌。')


def register(ASSETS):
    ASSETS['PV01_03_CreeksidePavilionRect'] = dict(
        zh='長方形歇山涼亭', kind='pv01r', palette=pv01.palette, build=build, limit=(6.3, 4.8, 4.3), tex=2048, ver='v001',
        box=((-3.15, -2.55, 0.), (3.15, 2.25, 4.3)), ref='PV01/PV01-rect-cand-3', slot='A1_QingxiVillage_Pavilion', minTier='standard', clamp_max=.03,
        uv_shape='CONVEX', atlases={'Stone': ['Stone', 'Main', 'Detail_Small'], 'Wood': ['Wood']},
        origin="the pavilion's centre at ground level (z = 0 under the platform), entrance steps toward -Y",
        method=('procedural mesh construction (art/source/a1-pavilion-cottage-c/pv01r.py on the village-houses-b kit: vl_roof tile strips laid on a '
                'hip-and-gable roof, cr_parts stones, vh_wood timber); procedural shaders baked to two 2048 atlases (Stone with the small Main parts, Wood); '
                'roof tiles on the shared 1024 VL tile texture (VL_Shared)'),
        based_on='concept 1 (creekside pavilion), three-view PV01-rect-cand-3 and the PV01 sizes; materials, tile cells and part builders from art/source/village-houses-b/ (Josh)',
        note=NOTE)
