"""H05, the old couple's house north-east of the square (work pack 2026-12-01 B-150h, batch B). Lot 8 x 6 m at (13.65, 16.71), front -Y.

N1 (nothing in between on the placement plan) shows the long back of a low house, ridge along its length: a lattice window, corn and
chillies on the wall to its right, jars and wood below, and at the right-hand (west) end a low tiled lean-to on posts over a shelf of jars.
P4 and P1 fall on a foreground stall and the tree's roots; the front is by the pack's text (a timber porch with a lantern, flowers at the
door) and the chosen three-view. Roof joinery qx_roof.py; parts and materials qx_house.py, qx_h04.py, qx_h02.py.
"""
import math, random
from mathutils import Vector, Matrix
from ti_core import S, box, mesh, socket, xf, T, RZ, lathe, cyl
from cr_parts import rbox
import fr_parts as FP
import vl_roof as RF
import vh_roof as VR
import vh_wood as vw
import qx_roof as QR
import qx_rubble as QB
import qx_house as Q
import qx_h04 as H4
import qx_h02 as H2
from vh_court import along, slab, clay_jar, bamboo_tray, bamboo_basket

WT = .3
X0, X1, YF, YB = -2.75, 3.3, -1.35, 1.9            # outer faces
CX, CY, PL, WTOP = .275, .275, .3, 2.95
FOOT = .62
ROOF = dict(z0=2.75, rise=1.55, depth_front=2.605, depth_back=2.605, xh=3.33, lift_eave=.06, lift_end=.02)
DOOR_X, DOOR_W, DOOR_H = 1.35, 1.25, 2.15           # world x
WIN_L = -1.05
PW, PD, PZT, PZE = 2.5, 1.46, 2.55, 2.17           # porch: width, depth, top at the wall, top at its eave
PYP = YF - 1.18                                     # porch posts' line
LW, LD, LZT, LZE, LYC = 2.5, 1.06, 2.36, 2.02, CY   # west lean-to
LXP = X0 - .84                                      # its posts' line
BW = -.15                                           # back window, world x


def zroof(x, y): return VR.z(x - CX, min(1., abs(y - CY) / ROOF['depth_front']))
def under(x, y): return zroof(x, y) + RF.UNDER_TOP - RF.UNDER_T


SPEC = {
    'Front': ((CX, YF), 0., X1 - X0, [(DOOR_X - CX, DOOR_W, PL, DOOR_H, 'door'), (WIN_L - CX, 1.25, 1.05, 2.05, 'window')], 1),
    'Back': ((CX, YB), math.pi, X1 - X0, [(CX - BW, 1.15, 1.1, 2.05, 'window')], 1),
    'East': ((X1, CY), math.pi / 2, YB - YF - 2 * WT - .02, [(0., .75, 1.25, 2.05, 'window')], 0),
    'West': ((X0, CY), -math.pi / 2, YB - YF - 2 * WT - .02, [(.15, .7, 1.2, 1.95, 'window')], 0),
}


def door2(P, R, cx, w, head):
    for x in (cx - w / 2 - .06, cx + w / 2 + .06):
        box('Door_Jamb', (x, -.02, (PL - .01 + head) / 2), (.13, .2, head - PL + .01), P['timber'], bevel=.012, seg=2, group='Wood', grain='z')
    rbox('Door_Threshold', (cx, .05, PL + .03), (w + .14, .22, .06), P['stone'][1], r=.01, amp=.002, freq=3., hew=0, seed=7, div=.25, flat='zZ', group='Stone')
    for s in (-1, 1):
        vw.plank_leaf(f'Door_Leaf_{"LR"[s > 0]}', cx + s * w / 4, .1, PL + .06, w / 2 - .012, head - PL - .08, .05, P['door'], R, battens=(PL + .45, head - .45), nails=P['iron'], uvw=1.4)
        x = cx + s * .09; zr = 1.35
        cyl('Door_Ring_Plate', (x, .07, zr), .034, .01, P['iron'], axis='y', verts=12, bevel=.002)
        H4.torus('Door_Ring', (x, .058, zr - .038), .044, .0065, P['iron'], rot=(math.pi / 2, 0, 0), major=16, minor=6)


def lean(P, tag, w, dep, zt0, ze, yp, pad_z=0., log=True):
    """In a wall's local frame (face y = 0, out -y, x along the eave): a tiled lean-to on two log posts at y = yp."""
    sl = math.atan2(zt0 - ze, dep); zt = lambda y: zt0 + (ze - zt0) * (-y) / dep; L = dep / math.cos(sl); ym = -dep / 2
    for x in (-w / 2 + .12, w / 2 - .12):
        rbox(f'{tag}_Post_Pad', (x, yp, pad_z + .06), (.28, .28, .12), P['stone'][1], r=.025, amp=.006, freq=3., hew=1, chips=1, seed=int(x * 10) + 560 + len(tag), div=.25, flat='zZ', group='Stone')
        pts = [(x + .012 * math.sin(q * 1.7 + x), yp + .01 * math.sin(q * 2.3), pad_z + .11 + (zt(yp) - .24 - pad_z - .11) * q / 5) for q in range(6)]
        Q.tube(f'{tag}_Post', pts, .075, P['timber'], radii=[1.08, 1.02, .98, .97, .95, .93], res=8, group='Wood', grain='z')
        s = 1 if x < 0 else -1
        along(f'{tag}_Brace', (x, yp, zt(yp) - .66), (x + s * .4, yp, zt(yp) - .22), .032, P['timber'], verts=6, group='Wood', grain='z', detail=1)
        box(f'{tag}_Tie', (x, yp / 2, zt(yp) - .24), (.085, -yp, .09), P['timber'], bevel=.008, seg=1, group='Wood', grain='y')
    box(f'{tag}_Beam', (0., yp, zt(yp) - .13), (w + .06, .13, .13), P['timber'], bevel=.012, seg=2, group='Wood', grain='x')
    box(f'{tag}_Ledger', (0., -.06, zt(-.06) - .15), (w, .12, .12), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
    n = max(5, int(w / .42) + 1)
    for i in range(n): box(f'{tag}_Rafter', (-w / 2 + .06 + (w - .12) * i / (n - 1), ym, zt(ym) - .07), (.065, L, .08), P['timber'], bevel=.007, seg=1, rot=(sl, 0, 0), group='Wood', grain='y')
    box(f'{tag}_Boards', (0., ym, zt(ym) - .016), (w + .14, L, .03), P['boards'], bevel=.004, seg=1, rot=(sl, 0, 0), group='Wood', grain='y')
    box(f'{tag}_Fascia', (0., -dep + .02, ze - .06), (w + .14, .03, .11), P['timber'], bevel=.005, seg=1, group='Wood', grain='x')
    QR.mono_tiles(P, tag, (0., -dep, ze), (0., -math.cos(sl), -math.sin(sl)), (1., 0., 0.), L - .02, w + .14,
                  cell=lambda kind, k, r: (2 if (r < .3 and k < 2) or r < .1 else 0 if r < .65 else 1) + (4 if kind == 'roll' else 0))
    box(f'{tag}_Flashing', (0., -.035, zt0 + .1), (w + .1, .09, .1), P['ridge_mortar'], bevel=.02, seg=2, grain='x')


def lantern(P, p, r=.17):
    """P4: a round bamboo lantern, paper inside a split-bamboo frame, hung on a cord from the porch beam; p: top of the cord."""
    x, y, z = p; zc = z - .2 - r * 1.05
    along('Lantern_Cord', (x, y, z), (x, y, zc + r * 1.02), .006, P['twine'], verts=5, group='Main')
    prof = [(math.sin(math.pi * q / 10) * r * .94 if 0 < q < 10 else 0., -math.cos(math.pi * q / 10) * r) for q in range(11)]
    prof = [(max(a, r * .4), b) for a, b in prof[1:-1]]; prof = [(0., prof[0][1])] + prof + [(0., prof[-1][1])]
    lathe('Lantern_Paper', prof, (x, y, zc), P['lantern_paper'], seg=24, uvw=1.)
    for q in range(14):
        a = math.tau * q / 14
        Q.tube('Lantern_Rib', [(x + math.cos(a) * rr * 1.03, y + math.sin(a) * rr * 1.03, zc + zz) for rr, zz in prof[1:-1]], .0065, P['hoop'], res=3, uvw=.4)
    for rr, zz in prof[2:-2]: H4.torus('Lantern_Hoop', (x, y, zc + zz), rr * 1.035, .006, P['hoop'], major=24, minor=4, group='Main', detail=1)
    for s in (-1, 1): cyl('Lantern_Cap', (x, y, zc + s * (r + .0)), r * .45, .035, P['timber'], axis='z', verts=16, bevel=.006)


def blooms(P, R, name, p, s, n=26):
    """Small five-petalled flowers over a pot's leaves."""
    V, F = [], []
    for q in range(n):
        a = q * 2.39996; t = math.sqrt((q + .5) / n); c = Vector((p[0] + math.cos(a) * t * .27 * s, p[1] + math.sin(a) * t * .25 * s, p[2] + .17 + R.uniform(.34, .64) * (1.1 - .45 * t) * s))
        r = R.uniform(.026, .042) * s; tx, ty = R.uniform(-.5, .5), R.uniform(-.5, .5); b = len(V)
        for k in range(10):
            w = k * math.tau / 10; rr = r if k % 2 == 0 else r * .74; dx, dy = math.cos(w) * rr, math.sin(w) * rr
            V.append((c.x + dx, c.y + dy, c.z + dx * tx + dy * ty))
        V.append((c.x, c.y, c.z - r * .3)); F += [(b + 10, b + k, b + (k + 1) % 10) for k in range(10)]
    mesh(name, V, F, P['flower'], group='Main', detail=1, grain='z', solid=.002, uvw=.3)


def hydrangea(P, R, name, p, s, heads=9, pot=True):
    """A round flowering shrub (N1, cand-2): a mound of broad leaves with ball-shaped pink-purple heads, in a clay pot or the ground."""
    x, y, z = p; z0 = z
    if pot:
        lathe(name, [(0., 0.), (.13, 0.), (.19, .06), (.22, .2), (.2, .3), (.215, .33), (.18, .33), (.17, .27), (0., .27)], p, P['clay'], seg=20, uvw=1.); z0 = z + .34
    else: z0 = z + .2 * s
    V, F = [], []
    for q in range(230):
        a = q * 2.39996; t = 1 - 1.25 * (q + .5) / 230; h = math.sqrt(1 - t * t); o = Vector((math.cos(a) * h, math.sin(a) * h, t)); k = R.uniform(.72, 1.02)
        c = Vector((x, y, z0)) + Vector((o.x * .36, o.y * .32, o.z * .42)) * s * k; ln = R.uniform(.1, .15) * s
        c.z = max(c.z, z + .1); d = (o + Vector((0, 0, R.uniform(-.35, .25)))).normalized(); v = d.cross(Vector((R.uniform(-.3, .3), R.uniform(-.3, .3), 1))).normalized() * ln * .36; n = d.cross(v).normalized() * ln * .12; b = len(V)
        V += [tuple(c), tuple(c + d * ln * .45 + v + n), tuple(c + d * ln), tuple(c + d * ln * .45 - v + n), tuple(c + d * ln * .5)]
        F += [(b, b + 4, b + 1), (b + 1, b + 4, b + 2), (b, b + 3, b + 4), (b + 3, b + 2, b + 4)]
    mesh(name + '_Leaves', V, F, P['pot_leaf'], group='Main', detail=1, grain='z', solid=.002, uvw=.4)
    V, F = [], []
    for i in range(heads):
        a = i * 2.39996 + .6; t = math.sqrt((i + .4) / heads) * .85; o = Vector((math.cos(a) * t, math.sin(a) * t, math.sqrt(1 - t * t)))
        c = Vector((x, y, z0)) + Vector((o.x * .38, o.y * .34, o.z * .46)) * s; rr = R.uniform(.075, .1) * s
        for q in range(64):
            u = 1 - 2 * (q + .5) / 64; h = math.sqrt(1 - u * u); w = q * 2.39996; n = Vector((math.cos(w) * h, math.sin(w) * h, u)); e = n.orthogonal().normalized(); g = n.cross(e); m = rr * R.uniform(.22, .29); lift = rr * R.uniform(.92, 1.08); b = len(V); n = (n + Vector((R.uniform(-.25, .25), R.uniform(-.25, .25), R.uniform(-.25, .25)))).normalized(); ph = R.uniform(0, 1.5)
            for k in range(4):
                th = ph + k * math.pi / 2; V.append(tuple(c + n * lift + (e * math.cos(th) + g * math.sin(th)) * m))
            V.append(tuple(c + n * (lift - m * .45))); F += [(b + 4, b + k, b + (k + 1) % 4) for k in range(4)]
    mesh(name + '_Heads', V, F, P['hydrangea'], group='Main', detail=1, grain='z', solid=.002, uvw=.3)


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
                    box(f'Lintel_{name}', (cx, -.03, hd + .06), (w + .36, .16, .16), P['timber'], bevel=.01, seg=2, group='Wood', grain='x')
                    door2(P, R, cx, w, hd)
    k = 0
    for cx, cy, sx, sy in ((X0, YF, -1, -1), (X1, YF, 1, -1), (X0, YB, -1, 1), (X1, YB, 1, 1)):
        z = 0.; top = R.uniform(.7, 1.1); turn = R.randrange(2)
        while z < top:
            h = R.uniform(.2, .3); a, b = R.uniform(.36, .52), R.uniform(.24, .32)
            lx, ly = (a, b) if turn else (b, a); o = Q.foot_proud(z + h / 2) + R.uniform(.02, .035) if z < FOOT - .05 else R.uniform(.014, .02)
            H4.corner_stone((cx + sx * (o - lx / 2), cy + sy * (o - ly / 2), z + h / 2), (lx, ly, h + .004), R.choice(P['wall_stone']), random.Random(1050 + k))
            k += 1; z += h; turn = 1 - turn
    for nm, p0, p1, mat, t in (('Eave_Infill_Front', (X0 + .06, YF), (X1 - .06, YF), 'timber', .1), ('Eave_Infill_Back', (X1 - .06, YB), (X0 + .06, YB), 'timber', .1),
                               ('Gable_East', (X1, YF), (X1, YB), 'plaster', .16), ('Gable_West', (X0, YB), (X0, YF), 'plaster', .16)):
        Q.infill(P, nm, p0, p1, WTOP + (.0098 if mat == 'plaster' else 0.), P[mat], n=24, t=t, top=under)
    for x, sx in ((X0, -1), (X1, 1)):
        for y in (CY, CY - .9, CY + .9):
            box('Purlin_End', (x + sx * .09, y, under(x, y) - .2), (.3, .17, .19), P['timber'], bevel=.014, seg=2, group='Wood', grain='x')
        RF.sweep_box('Gable_Rake', [(x + sx * .06, y, under(x, y) - .001) for y in [YF + (YB - YF) * j / 16 for j in range(17)]], .16, .14, P['timber'], group='Wood', grain='y')


def annexes(P, R):
    with xf(T(DOOR_X, YF, 0.)): lean(P, 'Porch', PW, PD, PZT, PZE, PYP - YF)
    with xf(T(X0, LYC, 0.) @ RZ(-math.pi / 2)): lean(P, 'Shed', LW, LD, LZT, LZE, LXP - X0)
    zp = PZE + (PZT - PZE) * (PYP - YF + PD) / PD
    lantern(P, (DOOR_X + .6, PYP + .02, zp - .19), r=.19)
    box('Shed_Floor', (X0 - .56, LYC, .02), (.84, LW - .1, .04), P['shed_earth'], bevel=.01, seg=1, uvw=.3)
    with xf(T(X0, LYC, 0.) @ RZ(-math.pi / 2)):        # the shelf against the gable (N1): two boards on four legs
        for x in (-.95, .95):
            for y in (-.2, -.52): box('Shelf_Leg', (x, y, .47), (.06, .06, .86), P['timber'], bevel=.006, seg=1, group='Wood', grain='z')
        for z in (.3, .86):
            for x in (-.95, .95): box('Shelf_Bearer', (x, -.36, z - .035), (.05, .4, .05), P['timber'], bevel=.005, seg=1, group='Wood', grain='y')
            for j in range(3): box('Shelf_Plank', (0., -.2 - j * .155, z + .012 + .002 * (j % 2)), (2.06 + .03 * (j % 2), .148, .035), P['plank'], bevel=.006, seg=1, group='Wood', grain='x')
        for i, (x, s) in enumerate(((-.78, .34), (-.46, .28), (.82, .32))): clay_jar(P, f'Shelf_Jar_{i}', (x, -.36, .892), s, lid=i != 1, seed=3. + i)
        bamboo_basket(P, 'Shelf_Basket_0', (.42, -.36, .892), s=.62); bamboo_basket(P, 'Shelf_Basket_1', (-.55, -.36, .332), s=.7)
        for i, (x, s) in enumerate(((.1, .4), (.55, .46))): clay_jar(P, f'Shelf_Low_Jar_{i}', (x, -.36, .332), s, lid=i == 0, seed=6. + i)


def steps(P, R):
    for j, (d, w, seed) in enumerate(((.42, 1.75, 310), (.0, 1.5, 312))):
        h = PL * (1 + j) / 2 - .02; dep = .4
        for half, (a, b) in ((0, (-w / 2, .1)), (1, (.1, w / 2))):
            rbox('Step', (DOOR_X + (a + b) / 2, YF - .13 - dep / 2 - d * .8, h / 2), (b - a - .014, dep, h), R.choice(P['wall_stone']), r=.03, amp=.008, freq=3., hew=1, chips=1, seed=seed + half, div=.25, flat='zZ', group='Stone')


def props(P, R):
    hydrangea(P, R, 'Front_Hydrangea_0', (-2.3, YF - .5, 0.), 1.15); hydrangea(P, R, 'Front_Hydrangea_1', (2.98, YF - .55, 0.), .95, heads=7)
    for i, (x, y, s) in enumerate(((-1.75, YF - .42, .9), (-.15, YF - .42, 1.1), (2.45, YF - .36, .9))): H4.potted(P, R, f'Pot_{i}', (x, y, 0.), s)
    blooms(P, R, 'Pot_1_Flowers', (-.15, YF - .42, 0.), 1.1)
    clay_jar(P, 'Front_Jar_0', (.25, YF - .4, 0.), .5, lid=False, seed=.9)
    bx = -1.05; by = YF - .62                          # a stone bench under the window
    for x in (bx - .45, bx + .45): rbox('Bench_Leg', (x, by, .18), (.22, .34, .36), P['stone'][1], r=.025, amp=.008, freq=3., hew=1, chips=1, seed=int(x * 10) + 640, div=.25, flat='zZ', group='Stone')
    rbox('Bench_Top', (bx, by, .41), (1.35, .42, .11), P['stone'][0], r=.025, amp=.008, freq=3., hew=1, chips=2, seed=650, div=.25, flat='zZ', group='Stone')
    zb = 2.32; yb = YB + .14; xa, xb = BW - .82, X0 + .22      # back (N1): a pole on pegs, corn then chillies towards the west
    for x in (xa - .12, xb + .12): cyl('Peg', (x, YB + .07, zb - .02), .018, .18, P['timber'], axis='y', verts=8, group='Wood')
    along('Back_Pole', (xa, yb, zb), (xb, yb, zb), .02, P['pole'], verts=8, group='Main', grain='x')
    for i in range(5):
        with xf(T(xa - .16 - i * .2, yb + .02, zb - .015 - R.uniform(0, .05)) @ Matrix.Scale(1.4, 4)): H4.corn_bunch(P, (0., 0., 0.), R)
    for i in range(2): H4.chilli_string(P, (xb + .06 + i * .2, yb + .02, zb - .01), R.uniform(.78, .9), R)
    with xf(T(-1.85, YB + .16, 0.) @ RZ(math.pi)):      # N1, cand-2: a low stand under the corn, round logs on it, a jar and a basket below
        for x in (-.68, .68):
            for y in (-.1, -.44): box('Stand_Leg', (x, y, .33), (.06, .06, .66), P['timber'], bevel=.006, seg=1, group='Wood', grain='z')
            box('Stand_Bearer', (x, -.27, .62), (.05, .42, .05), P['timber'], bevel=.005, seg=1, group='Wood', grain='y')
        for j in range(3): box('Stand_Plank', (0., -.11 - j * .16, .665 + .002 * (j % 2)), (1.5 + .03 * (j % 2), .15, .035), P['plank'], bevel=.006, seg=1, group='Wood', grain='x')
        for row, n in ((0, 10), (1, 8)):
            for i in range(n):
                lr = R.uniform(.058, .066); cyl('Log', (-.6 + row * .13 + i * .133, -.27 + R.uniform(-.02, .02), .685 + lr + row * .112), lr, R.uniform(.42, .47), P['firewood'], axis='y', verts=10, bevel=.006, grain='y', group='Wood', detail=1 if row else 0)
        clay_jar(P, 'Stand_Jar', (-.32, -.27, 0.), .6, lid=True, seed=8.)
        bamboo_basket(P, 'Stand_Basket', (.28, -.27, 0.), s=1.05)
    for i in range(5):                                   # poles leaning on the wall between the stand and the window
        x = -1.03 + i * .035; along('Lean_Pole', (x + .1, YB + .5 - .03 * (i % 2), .01), (x - .02 + .02 * (i % 3), YB + .045, R.uniform(1.0, 1.35)), R.uniform(.018, .026), P['timber'], verts=7, group='Wood', grain='z')
    clay_jar(P, 'Back_Jar', (.1, YB + .42, 0.), .5, lid=False, seed=9.)
    bamboo_basket(P, 'Back_Basket', (.42, YB + .42, 0.), s=1.)
    with xf(T(1.85, YB + .1, .46) @ RZ(math.pi)): bamboo_tray(P, (0., 0., 0.), R=.36, tilt=math.radians(80))
    hydrangea(P, R, 'Back_Hydrangea_0', (2.75, YB + .5, 0.), 1.3, pot=False); hydrangea(P, R, 'Back_Hydrangea_1', (1.05, YB + .46, 0.), 1.1, heads=7, pot=False)
    for _ in range(44):
        x, y = R.choice(((X1 + .24, R.uniform(YF, YB)), (X0 - .95, R.uniform(LYC - 1.1, LYC + 1.1)), (R.uniform(X0, -.95), YF - .2), (R.uniform(0., X1), YB + .22), (R.uniform(2.5, X1), YF - .2)))
        FP.grass_tuft('Base_Weed', (x, y, 0.), R.randint(4, 8), R.uniform(.12, .3), P['grass'] if R.random() < .7 else P['dry'], R, lean=.3, detail=1, spread=.025)


def collision():
    V, F = [], []
    def prism(x0, x1, y0, y1, z0, z1): FP.hull_loft(V, F, [[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])
    prism(X0 - .13, X1 + .13, YF - .13, YB + .13, 0., WTOP)
    prism(DOOR_X - .875, DOOR_X + .875, YF - .87, YF - .13, 0., PL / 2 - .02); prism(DOOR_X - .75, DOOR_X + .75, YF - .53, YF - .13, 0., PL - .02)
    for x in (DOOR_X - PW / 2 + .12, DOOR_X + PW / 2 - .12): prism(x - .14, x + .14, PYP - .14, PYP + .14, 0., PZE - .1)
    for y in (LYC - LW / 2 + .12, LYC + LW / 2 - .12): prism(LXP - .14, LXP + .14, y - .14, y + .14, 0., LZE - .1)
    prism(X0 - .6, X0 - .13, LYC - 1.03, LYC + 1.03, 0., 1.2)
    prism(-2.55, -1.6, YF - .75, YF - .13, 0., .5); prism(-1.74, -.36, YF - .84, YF - .4, 0., .46); prism(-.36, .42, YF - .62, YF - .13, 0., .45)
    prism(2.28, 3.2, YF - .77, YF - .13, 0., .45)
    prism(-2.65, -.85, YB + .13, YB + .66, 0., .9); prism(-.1, .7, YB + .13, YB + .7, 0., .5); prism(.8, 3.2, YB + .13, YB + .78, 0., .5)
    return V, F


def palette():
    P = H4.palette()
    P['lantern_paper'] = Q.cm.paper('Lantern_Paper', base=(.66, .42, .17), edge=(.4, .22, .08), age=.35)
    P['hydrangea'] = Q.cm.weed_leaf('Hydrangea_Pink', (.4, .15, .26), (.6, .29, .42), (.7, .44, .54))
    return P


def build(P):
    R = random.Random('H05'); Q.PL = PL; Q.FOOT_TOP = FOOT
    VR.configure(**ROOF)
    walls(P, R); annexes(P, R)
    def cell(kind, side, x, k, r):
        patch = math.sin(x * 1.6 + side * 1.3) * math.sin(k * .7 + x * .8 + side) + .5 * math.sin(x * 3.9 + k * 1.5)
        return (2 if patch > .45 + r * .5 or (k < 2 and r < .25) else 3 if r > .88 else 1 if r < .36 else 0) + (4 if kind == 'roll' else 0)
    with xf(T(CX, CY, 0.)): QR.build(P, R, cell=cell)
    steps(P, R); props(P, R); H4.lighten(P)
    socket('Socket_Door', (DOOR_X, YF - .15, PL), rot=(0, 0, math.pi))
    S['collision_mesh'] = collision(); S['prop'] = dict(kind='qxh05')
    __import__('vl_house').occluded_uvw()


NOTE = ('青溪村 H05 廣場東北老夫婦（工作包 2026-12-01 B 批）：8 × 6 m 地塊，一層矮屋，屋脊順長邊（N1 無遮擋）。背面一扇格窗、窗右玉米與辣椒、木架圓木陶罐、花叢，西端低矮瓦披簷＋木架陶罐（N1）；'
        '正面雙扇木門、兩根圓木柱瓦木棚掛竹燈籠（工作包 P4 文字）、紫粉花叢盆栽、石凳。竹叢屬環境，不在這件裡；燈籠不發光。屋頂接合同 H08（qx_roof.py），瓦用 QX2_RoofTiles。碰撞：屋體、門階、棚柱、木架、盆罐、石凳、柴架。')


def register(ASSETS):
    common = {k: v for k, v in ASSETS['H04_TreeYard'].items() if k not in ('zh', 'ver', 'palette', 'build', 'limit', 'box', 'ref', 'reference', 'slot_xy', 'rot_z_deg', 'note')}
    common.update(kind='qxh05', method=common['method'].replace('qx_h04.py on', 'qx_h05.py on qx_h02.py, qx_h04.py,'))
    ASSETS['H05_OldCouple'] = dict(common, ver='v002', zh='青溪民居 H05 廣場東北老夫婦', palette=palette, build=build, limit=(8., 6., 6.), box=((-4., -3., 0.), (4., 3., 6.)),
                                   ref='H05/H05-cand-2', reference='art/references/H05/ (AI three-view, Codex image_gen; proportions from the work pack)',
                                   slot_xy=(13.65, 16.71), rot_z_deg=-31.01, note=NOTE)


def qx_checks(aid, check, cfg):
    from vl_checks import _bvh
    body = _bvh([o for g, o in S['lods'][0].items() if not g.startswith('Detail_')])
    down = lambda x, y, z=12.: (lambda h: round(h[0].z, 3) if h else None)(body((x, y, z), (0, 0, -1)))
    hit = lambda p, d, ax: (lambda h: round(h[0][ax], 3) if h else None)(body(p, d))
    ridge = [down(x, CY) for x in (X0 + .4, CX + .3, X1 - .4)]
    check('ridge_along_front', all(ridge) and max(ridge) - min(ridge) < .15 and min(ridge) > 4.4, {'ridge_top_m': ridge})
    ee = hit((2.9, 12., ROOF['z0'] + ROOF['lift_eave']), (0, -1, 0), 1)
    check('back_eave_overhang_about_1m', ee is not None and .9 < ee - YB < 1.12, {'back_eave_y_m': ee, 'back_wall_y_m': YB})
    d = hit((DOOR_X + .3, -12., PL + .7), (0, 1, 0), 1); check('front_door', d is not None and abs(d - YF) < .2, {'door_y_m': d})
    pz, sz = down(DOOR_X, YF - 1.35), down(X0 - .8, LYC)
    check('porch_and_lean_to_roofs', pz is not None and 2.1 < pz < 2.6 and sz is not None and 1.95 < sz < 2.4, {'porch_top_m': pz, 'lean_to_top_m': sz})
    holes = [(round(x, 2), round(y, 2)) for x in [X0 + .1 + (X1 - X0 - .2) * i / 24 for i in range(25)] for y in [YF + (YB - YF) * j / 14 for j in range(15)] if (down(x, y) or 0) < 2.6]
    check('no_holes_in_roof', not holes, {'low_points': holes[:10]})
    return {'ridge_m': ridge}
