"""YP01 vegetable plot (C's 11/28 A1 pack, batch C; concepts 2, 4, 6), on Josh's village-houses-b kit.

Work pack: one 2 x 3 m plot (ridges, Chinese cabbage, spring onions, bean seedlings on bamboo supports); the three crops can be swapped;
the bamboo supports are A-frames. Three-view: art/references/YP01/ (picked candidate in prompt.txt).

Swappable crops: YP01_01 is the earth alone, three rounded ridges along Y with their crowns at x = -0.62, 0, +0.62 m (z = 0.26 m). Each
crop row (YP01_02 - _07) is its own piece, origin on the ground under the ridge centre line, and carries a thin hilled-soil cap that
follows the ridge exactly and sits 4-9 mm proud of it, so any row drops onto any ridge (place it at x = -0.62, 0 or +0.62 m on the bed)
and hides the bare ridge under it. YP01_08 is the whole plot as in the three-view (cabbage, spring onions, beans), for quick placing.
Origin: footprint centre, z = 0 on the ground. Long axis Y.
"""
import math, random
from mathutils import Vector, Quaternion
from ti_core import S, cyl, socket
from cr_parts import pole, xlash, rope
import fr_parts as FP
import ti_mats as tm
import cr_mats as cm
import mk_mats as mm
from yc_common import Acc, smooth, nz, veg_leaf, stalk

BW, BL = 2.0, 3.0                 # bed width (X) and length (Y)
RX = (-.62, 0., .62)              # ridge centre lines
BASE, RID = .06, .2               # furrow floor and ridge rise (crown at BASE + RID = 0.26)
RHW = .285                        # ridge half width
REND = (1.2, 1.37)                # ridges round off between these |y|
CAPW = .25                        # crop cap half width
CAPL = 1.40                       # crop cap half length
V = {}


# ------------------------------------------------------------------ the earth
def ridge(d, y):
    """Height of a ridge at d metres from its centre line, at y; the same for all three ridges (so a crop cap fits any of them)."""
    pr = math.cos(math.pi / 2 * min(abs(d) / RHW, 1.)) ** .85
    end = 1 - smooth(REND[0], REND[1], abs(y))
    return BASE + (RID * pr + .006 * nz(d * 5, y * 3.5, 1.7) * pr) * end


def bed_h(x, y):
    m = min(BW / 2 - abs(x), BL / 2 - abs(y)) - .05 * abs(nz(x * 2.2, y * 2.2, 4.1))
    edge = smooth(0., .09, m)
    d = min((x - c for c in RX), key=abs)
    pr = math.cos(math.pi / 2 * min(abs(d) / RHW, 1.)) ** .85
    clod = .009 * nz(x * 9, y * 9, 2.3) * (1 - pr) + .004 * nz(x * 23, y * 23, 7.7)
    return max(.0, edge * (ridge(d, y) + clod))


def cap_h(d, y):
    return ridge(d, y) + .013 * math.cos(math.pi / 2 * min(abs(d) / CAPW, 1.)) - .004


def earth_mesh(name, hfn, x0, x1, y0, y1, nx, ny, mat, **kw):
    """Top grid z = hfn(x, y) with a skirt down to z = 0 round the outline (the bed sits on the ground; no bottom face)."""
    a = Acc()
    a.grid(lambda u, v: (x0 + (x1 - x0) * u, y0 + (y1 - y0) * v, hfn(x0 + (x1 - x0) * u, y0 + (y1 - y0) * v)), nx, ny)
    cu = nx + 1
    ring = [i for i in range(cu)] + [j * cu + nx for j in range(1, ny + 1)] + [ny * cu + i for i in range(nx - 1, -1, -1)] + [j * cu for j in range(ny - 1, 0, -1)]
    n = len(a.V)
    for k in ring:
        x, y, _ = a.V[k]; a.V.append((x, y, 0.)); a.C.append((a.C[k][0], a.C[k][1], 1.))
    for i in range(len(ring)):
        p, q = ring[i], ring[(i + 1) % len(ring)]
        a.F.append((q, p, n + i, n + (i + 1) % len(ring)))
    return a.build(name, mat, grain='z', **kw)


def bed(P, R):
    earth_mesh('Bed_Earth', bed_h, -BW / 2, BW / 2, -BL / 2, BL / 2, 58, 70, P['soil'], group='Main')
    # small stones and weeds round the edge, a few weeds in the furrows
    for k in range(16):           # small stones along the foot of the edge slope
        t = R.uniform(.05, .95); side = R.randrange(4); o = R.uniform(-.01, .03)
        x, y = [(-BW / 2 + t * BW, -BL / 2 + o), (BW / 2 - o, -BL / 2 + t * BL), (-BW / 2 + t * BW, BL / 2 - o), (-BW / 2 + o, -BL / 2 + t * BL)][side]
        FP.pebble('Edge_Stone', (x, y, .01), R.uniform(.03, .06), P['stone'], seed=R.randrange(999), flat=.5, seg=10, ring=6, group='Detail_Small', detail=1)
    for k in range(26):
        t = R.uniform(0, 1); side = R.randrange(4)
        x, y = [(-BW / 2 + t * BW, -BL / 2 + .02), (BW / 2 - .02, -BL / 2 + t * BL), (-BW / 2 + t * BW, BL / 2 - .02), (-BW / 2 + .02, -BL / 2 + t * BL)][side]
        FP.grass_tuft('Edge_Weed', (x, y, bed_h(x, y) + .005), R.randint(4, 7), R.uniform(.08, .18), P['grass'], R, lean=.4, detail=1, spread=.04)
    for k in range(6):
        x = R.choice((-.31, .31)) + R.uniform(-.02, .02); y = R.uniform(-1.2, 1.2)
        FP.grass_tuft('Furrow_Weed', (x, y, bed_h(x, y) + .004), R.randint(3, 5), R.uniform(.05, .1), P['grass'], R, lean=.4, detail=2, spread=.02)


def cap(P, x0):
    """Hilled soil over one ridge, its rims 4 mm under the bare ridge, with a skirt down to z = 0 inside the bed."""
    earth_mesh('Row_Soil', lambda x, y: cap_h(x - x0, y), x0 - CAPW, x0 + CAPW, -CAPL, CAPL, 10, 46, P['soil'], group='Main')


def crown(y):
    return cap_h(0., y) - .006


# ------------------------------------------------------------------ crops
def cabbage(acc_o, acc_i, P, R, c, s=1.):
    """Napa cabbage: an upright oblong head of wrapped pale leaves with thick white stalks, ringed by spreading outer leaves."""
    c = Vector(c); H, Rh = .3 * s, .14 * s
    acc_o.at(c); acc_i.at(c)
    g0 = R.uniform(0, math.tau)
    for k in range(7):                                  # head: wrapped leaves, outer ones larger
        sk = .8 + .2 * k / 6; th0 = g0 + k * 2.4; span = 2.3
        Hk = H * (.86 + .14 * sk)
        def fn(u, v, th0=th0, sk=sk, Hk=Hk, k=k):
            th = th0 + (u - .5) * span
            pr = .55 + .5 * math.sin(math.pi * (.12 + .72 * v))
            if v > .78: pr *= 1 - (v - .78) * 1.6
            r = Rh * sk * pr * (1 - .07 * (2 * u - 1) ** 2) + .012 * s * v ** 3 * math.sin(u * 17 + k) + .004 * s * math.sin(v * 21 + u * 5 + k)
            return c + Vector((math.cos(th) * r, math.sin(th) * r, v * Hk))
        acc_i.grid(fn, 6, 6)
    for k in range(11):                                 # outer leaves: the inner ones hug the head, the outer ones flop out
        a = g0 + k * math.tau / 11 * 2.9 + R.uniform(-.2, .2); d = Vector((math.cos(a), math.sin(a), 0)); sd = Vector((-d.y, d.x, 0))
        Lo = R.uniform(.24, .31) * s * (1 + .08 * (k % 2)); W = R.uniform(.18, .22) * s * R.uniform(.88, 1.12); f0 = (.04 if k < 3 else .1 + .037 * k) + R.uniform(-.04, .04); f1 = R.uniform(.45, .85) + .06 * k
        b0 = c + d * Rh * .5 + Vector((0, 0, .005))
        def spine(v, b0=b0, d=d, Lo=Lo, f0=f0, f1=f1):
            ang = f0 + f1 * v
            return b0 + d * (Lo * (v * math.sin(f0) + .5 * v * v * (math.sin(ang) - math.sin(f0)))) + Vector((0, 0, Lo * (v * math.cos(f0) - .5 * v * v * (math.cos(f0) - math.cos(ang)))))
        acc_o.leaf(spine, sd, lambda v, W=W: W * math.sin(math.pi * (.1 + .84 * v)) ** .6, nu=4, nv=6, cup=.45, ruffle=.018 * s, seed=R.uniform(0, 9))


def young_cabbage(acc, P, R, c, s=1.):
    c = Vector(c); g0 = R.uniform(0, math.tau); acc.at(c)
    for k in range(7):
        a = g0 + k * 2.4; d = Vector((math.cos(a), math.sin(a), 0)); sd = Vector((-d.y, d.x, 0))
        Lo = (.06 + .012 * k) * s; W = Lo * .42; f0 = .35 + .08 * k
        def spine(v, d=d, Lo=Lo, f0=f0):
            ang = f0 + .6 * v
            return c + d * (Lo * v * math.sin(ang)) + Vector((0, 0, Lo * v * math.cos(ang) * .9))
        acc.leaf(spine, sd, lambda v, W=W: W * math.sin(math.pi * (.08 + .86 * v)) ** .7, nu=3, nv=5, cup=.4, ruffle=.002, seed=k)


def stump(acc_o, acc_s, P, R, c):
    """A cut cabbage: a short white stalk with a pale cut top, two or three outer leaves left wilting flat on the soil."""
    c = Vector(c); acc_o.at(c)
    acc_s.tube([c - Vector((0, 0, .01)), c + Vector((0, 0, .02)), c + Vector((0, 0, .034))], [.032, .03, .028], sides=9)
    for k in range(R.randint(2, 3)):
        a = R.uniform(0, math.tau); d = Vector((math.cos(a), math.sin(a), 0)); sd = Vector((-d.y, d.x, 0))
        Lo = R.uniform(.18, .24); W = R.uniform(.06, .08)
        def spine(v, d=d, Lo=Lo):
            return c + d * (.02 + Lo * v) + Vector((0, 0, .012 + .02 * math.sin(math.pi * v * .6) - .01 * v))
        acc_o.leaf(spine, sd, lambda v, W=W: W * math.sin(math.pi * (.08 + .86 * v)) ** .7, nu=4, nv=6, cup=.2, ruffle=.006, seed=k)


def scallion(acc, acc_w, P, R, c, s=1.):
    """A clump of spring onions: 10-14 hollow tapering leaves from a white base, mostly upright, a few tips bent over."""
    c = Vector(c)
    acc_w.tube([c - Vector((0, 0, .012)), c + Vector((0, 0, .03 * s)), c + Vector((0, 0, .07 * s))], [.022 * s, .021 * s, .016 * s], sides=8)
    n = R.randint(18, 24)
    for k in range(n):
        a = R.uniform(0, math.tau); lean = R.uniform(.02, .3); L = R.uniform(.28, .44) * s
        d = Vector((math.cos(a), math.sin(a), 0)); b0 = c + d * R.uniform(0, .011) + Vector((0, 0, .04 * s))
        droop = R.uniform(.0, .5) if R.random() < .35 else 0.
        pts = []
        for i in range(6):
            t = i / 5; ang = lean + droop * t * t
            pts.append(b0 + d * (L * t * math.sin(ang)) + Vector((0, 0, L * t * math.cos(ang))))
        acc.tube(pts, [.0052 * s, .0055 * s, .005 * s, .0042 * s, .003 * s, .0007], sides=4)


def trellis(P, R, x0, sprouts=False):
    """A-frame bean supports along the ridge: pairs of thin bamboo poles from both sides of the ridge, crossed and tied near the top,
    one ridge pole laid in the crossings; climbing beans wound up the poles (or, sprouts=True, only young bean sprouts at the feet)."""
    ys = [-1.2 + i * .4 for i in range(7)]
    zc, half = 1.18, .37                         # crossing height, pole foot offset from the ridge centre
    tops = []
    for i, y in enumerate(ys):
        y += R.uniform(-.02, .02); feet = []
        for sx in (-1, 1):
            fx = x0 + sx * half + R.uniform(-.015, .015); fz = cap_h(fx - x0, y) - .06
            top = Vector((x0 - sx * .033, y + R.uniform(-.01, .01), zc + .13 + R.uniform(-.03, .06)))   # crossing at about zc
            foot = Vector((fx, y, fz))
            pole(f'Bean_Pole_{i}{sx}', tuple(foot), tuple(top), .022, .015, P['culm'], node_gap=.32, seed=R.randrange(999), seg=6, group='Wood')
            feet.append((foot, top))
        cpt = Vector((x0, y, zc))
        a1 = (feet[0][1] - feet[0][0]).normalized(); a2 = (feet[1][1] - feet[1][0]).normalized()
        xlash(f'Bean_Lash_{i}', tuple(cpt), tuple(a1), .022, tuple(a2), .022, .0048, P['twine'], seg=4, step=.02)
        tops.append((y, feet))
    rz = zc + .03
    pole('Bean_Ridge_Pole', (x0 + .005, ys[0] - .22, rz), (x0 - .005, ys[-1] + .22, rz + .01), .021, .017, P['culm'], node_gap=.38, seed=5, seg=7, group='Wood')
    vine, leaves, sp = Acc(), Acc(), Acc()
    for y, feet in tops:
        for foot, top in feet:
            ax = (top - foot); Lp = ax.length; ax.normalize()
            if sprouts:
                c = Vector((foot.x + (x0 - foot.x) * .25, y + R.uniform(-.03, .03), cap_h(foot.x - x0, y) - .004)); leaves.at(c)
                for j in range(2):
                    stem = [c + Vector((0, 0, .0)), c + Vector((0, 0, .05)), c + Vector((R.uniform(-.01, .01), 0, .09 + .02 * j))]
                    vine.tube(stem, [.0025, .0022, .0018], sides=4)
                    for q in range(2):
                        a = R.uniform(0, math.tau); d = Vector((math.cos(a), math.sin(a), 0)); b0 = stem[-1]
                        Ll = R.uniform(.035, .05)
                        leaves.leaf(lambda v, b0=b0, d=d, Ll=Ll: b0 + d * (Ll * v) + Vector((0, 0, .012 * math.sin(math.pi * v))), Vector((-d.y, d.x, 0)),
                                    lambda v, Ll=Ll: Ll * .42 * math.sin(math.pi * v ** .75), nu=2, nv=4, cup=.3)
                continue
            # a vine winding up the pole to 0.75-1.05 of its length
            leaves.at(foot + ax * (Lp * .5))          # leaves face out from their pole
            top_t = R.uniform(.72, 1.0); turns = R.uniform(2.5, 3.5); ph = R.uniform(0, math.tau)
            u_ = ax.cross(Vector((0, 0, 1))).normalized(); w_ = ax.cross(u_).normalized()
            pts = []
            for k in range(21):
                t = k / 20 * top_t; a = ph + t * turns * math.tau
                pts.append(foot + ax * (Lp * t) + (u_ * math.cos(a) + w_ * math.sin(a)) * .017)
            vine.tube(pts, [.0028] * 20 + [.0012], sides=3, cap=False)
            for k in range(3, 20):     # (none in the lowest stretch: the wider-set feet would push those leaves into the soil)
                if R.random() < .02 + .06 * k / 20 or (k + 5 * (y > 0) + int(foot.x * 7)) % 13 == 4: continue   # a few bare stretches of pole
                b0 = pts[k]; out = (b0 - (foot + ax * ax.dot(b0 - foot))).normalized()
                for side in ((0., 1.25 if k % 2 else -1.25, -2.3 if k % 2 else 2.3) if k > 5 else (0., 1.25 if k % 2 else -1.25)):          # a leaf on each side of the node, the vine reads leafy
                    o2 = Quaternion(ax, side) @ out
                    d = (o2 * .8 + Vector((0, 0, -.25)) + Vector((R.uniform(-.3, .3), R.uniform(-.3, .3), 0))).normalized()
                    Ll = R.uniform(.105, .14) * (1.15 - .3 * k / 20) * (1. if side == 0. else .85)
                    sd = d.cross(Vector((0, 0, 1))).normalized()
                    leaves.leaf(lambda v, b0=b0, d=d, Ll=Ll: b0 + d * (Ll * v) + Vector((0, 0, .01 * math.sin(math.pi * v))), sd,
                                lambda v, Ll=Ll: Ll * .5 * math.sin(math.pi * min(.06 + v, 1.) ** .72), nu=2, nv=4, cup=.25, ruffle=.002, seed=k + side)
    if not sprouts:          # a few runners have reached the ridge pole and trail along it, their leaves hanging down between the frames
        for i in range(len(ys) - 1):
            if R.random() < .08: continue
            y0_ = ys[i] + R.uniform(.02, .08); y1_ = y0_ + R.uniform(.25, .38)
            pts = [Vector((x0 + .022 * math.sin(k * 1.7 + i), y0_ + (y1_ - y0_) * k / 10, rz + .018 + .012 * math.sin(k * 1.3 + i))) for k in range(11)]
            vine.tube(pts, [.0026] * 10 + [.0012], sides=3, cap=False); leaves.at(Vector((x0, (y0_ + y1_) * .5, rz)))
            for k in range(1, 10):
                b0 = pts[k]; a = R.uniform(0, math.tau)
                d = Vector((math.cos(a) * .7, math.sin(a) * .35, -.6)).normalized(); Ll = R.uniform(.09, .125)
                sd = d.cross(Vector((0, 0, 1))).normalized()
                leaves.leaf(lambda v, b0=b0, d=d, Ll=Ll: b0 + d * (Ll * v) + Vector((0, 0, .01 * math.sin(math.pi * v))), sd,
                            lambda v, Ll=Ll: Ll * .5 * math.sin(math.pi * min(.06 + v, 1.) ** .72), nu=2, nv=4, cup=.25, ruffle=.002, seed=k)
    vine.build('Bean_Vine', P['vine'], group='Main', detail=1, rows=True)
    leaves.build('Bean_Leaf', P['bean_leaf'], solid=.0015, group='Main', detail=1, back_w=.3, rim_w=.04, rows=True, seen_w=1.5)


def row(P, R, x0, kind):
    cap(P, x0)
    if kind in ('cabbage', 'young', 'cut'):
        ao, ai, ast = Acc(), Acc(), Acc()
        n = {'cabbage': 6, 'young': 8, 'cut': 6}[kind]
        for i in range(n):
            y = -1.15 + 2.3 * i / (n - 1) + R.uniform(-.03, .03); x = x0 + R.uniform(-.015, .015)
            c = (x, y, crown(y) - .004)
            if kind == 'cabbage': cabbage(ao, ai, P, R, c, R.uniform(.92, 1.06))
            elif kind == 'young': young_cabbage(ao, P, R, c, R.uniform(.85, 1.1))
            elif i in (1, 2, 4): stump(ao, ast, P, R, c)
            else: cabbage(ao, ai, P, R, c, R.uniform(.92, 1.04))
        ao.build('Cabbage_Leaf', P['cabbage'], solid=.002, group='Main', back_w=.1, rim_w=.04, rows=True, seen_w=1.5)
        ai.build('Cabbage_Head', P['heart'], solid=.002, group='Main', back_w=.1, rim_w=.04, rows=True, seen_w=1.5)
        ast.build('Cabbage_Stump', P['stump'], group='Main', rows=True)
    elif kind == 'scallion':
        a, w = Acc(), Acc()
        for i in range(9):
            y = -1.2 + 2.4 * i / 8 + R.uniform(-.03, .03)
            scallion(a, w, P, R, (x0 + R.uniform(-.02, .02), y, crown(y) - .004), R.uniform(.9, 1.08))
        a.build('Scallion_Leaf', P['scallion'], group='Main', rows=True)
        w.build('Scallion_Base', P['scallion_w'], group='Main', rows=True)
    elif kind in ('beans', 'sprouts'):
        trellis(P, R, x0, sprouts=kind == 'sprouts')


# ------------------------------------------------------------------ build
def palette():
    P = {}
    P['soil'] = cm.packed_earth('Garden_Soil', dark=(.022, .013, .007), light=(.07, .042, .024), rough=.9, crumb=1., wet_top=-1., wet_low=-1.1,
                                dry_low=.17, dry_top=.26, strata_amt=0.)
    P['stone'] = cm.stone('Edge_Stone', light=(.13, .12, .1), dark=(.055, .05, .042), ochre=(.2, .16, .11), moss=.8, lichen=.4, crack=.4)
    P['grass'] = cm.weed_leaf('Edge_Weed', (.03, .06, .02), (.1, .17, .045), (.2, .24, .07))
    # napa cabbage after a photo: broad white midribs tapering up the leaf, white side veins branching out to the rim, a puckered
    # bright yellow-green lamina, paler and yellower toward the ruffled top; the spreading outer leaves are a deeper green
    P['cabbage'] = veg_leaf('Cabbage_Leaf', (.2, .34, .07), (.12, .29, .035), (.2, .37, .05), rib=(.74, .78, .6), rib_w=.04, rib_taper=8.,
                            rim=(.28, .42, .07), crinkle=1.1, rough=.55, age=.18, var=.2, veins=1., vein_freq=22., vein_slope=.8,
                            branch=.7, pucker=.7, cells=1.2, vein_w=.42)
    P['heart'] = veg_leaf('Cabbage_Heart', (.36, .5, .14), (.27, .46, .075), (.42, .58, .1), rib=(.82, .85, .7), rib_w=.045, rib_taper=8.,
                          rim=(.52, .64, .14), crinkle=1.3, rough=.5, age=0., young=.3, var=.14, net=.8, veins=1., vein_freq=22., vein_slope=.8,
                          branch=.8, pucker=.85, cells=1.3, vein_w=.42)
    P['stump'] = stalk('Cabbage_Stump', (.45, .44, .3), (.55, .56, .42), (.62, .62, .5), rough=.6)
    P['scallion'] = stalk('Scallion_Leaf', (.42, .45, .3), (.06, .17, .03), (.07, .2, .04), rough=.4, var=.16, dry=.4, bloom=.18)
    P['scallion_w'] = stalk('Scallion_Base', (.3, .26, .18), (.46, .47, .37), (.3, .4, .17), rough=.45)
    P['culm'] = cm.culm('Bean_Pole_Culm', green=(.11, .095, .035), straw=(.34, .24, .095), mud_h=.1)
    P['twine'] = mm.hemp('Bean_Twine', (.2, .14, .065), twist=220.0)
    P['vine'] = stalk('Bean_Vine', (.08, .1, .03), (.1, .16, .04), (.12, .2, .05), rough=.6)
    P['bean_leaf'] = veg_leaf('Bean_Leaf', (.05, .13, .025), (.09, .2, .04), (.13, .25, .05), rib=(.14, .24, .07), rib_w=.05, rim=(.07, .16, .03), crinkle=.4, spots=.15, age=.12)
    return P


VAR = {1: ('bed',), 2: ('cabbage',), 3: ('scallion',), 4: ('beans',), 5: ('young',), 6: ('cut',), 7: ('sprouts',), 8: ('plot',)}


def collision_bed():
    Vv, F = [], []
    FP.hull_loft(Vv, F, [[(-BW / 2 + .06, -BL / 2 + .06, z), (BW / 2 - .06, -BL / 2 + .06, z), (BW / 2 - .06, BL / 2 - .06, z), (-BW / 2 + .06, BL / 2 - .06, z)]
                         for z in (0., .12)])
    return Vv, F


def collision_trellis(Vv, F, x0):
    FP.hull_loft(Vv, F, [[(x0 - .39, -1.45, z), (x0 + .39, -1.45, z), (x0 + .39, 1.45, z), (x0 - .39, 1.45, z)] for z in (0., 1.3)])


def build_for(var):
    def build(P):
        V.clear(); V['var'] = var; kind = VAR[var][0]
        R = random.Random(f'YP01_0{var}')
        if kind in ('bed', 'plot'):
            bed(P, R)
            for i, x in enumerate(RX): socket(f'Socket_Ridge_{"LCR"[i]}', (x, 0., ridge(0., 0.)))
        if kind == 'plot':
            row(P, R, RX[0], 'cabbage'); row(P, R, RX[1], 'scallion'); row(P, R, RX[2], 'beans')
            Vv, F = collision_bed(); collision_trellis(Vv, F, RX[2]); S['collision_mesh'] = (Vv, F)
        elif kind == 'bed':
            S['collision_mesh'] = collision_bed()
        else:
            row(P, R, 0., kind)
            if kind in ('beans', 'sprouts'):
                Vv, F = [], []; collision_trellis(Vv, F, 0.); S['collision_mesh'] = (Vv, F)
        S['prop'] = dict(kind='yp01')
    return build


def checks(aid, check, cfg):
    from vl_checks import _bvh
    objs = [o for g, o in S['lods'][0].items() if not g.startswith('Detail_')]
    cast = _bvh(objs)
    kind = VAR[int(aid[5:7])][0]
    xs = RX if kind in ('bed', 'plot') else (0.,)
    tops = []
    for x in xs:
        yp = .2 if kind in ('beans', 'sprouts') or (kind == 'plot' and x == RX[2]) else 0.   # between two A-frames (one stands at y = 0)
        h = cast((x + .2, yp, 3.), (0, 0, -1)) if kind != 'bed' else cast((x, 0., 3.), (0, 0, -1))
        tops.append(round(h[0].z, 3) if h else None)
    if kind == 'bed':
        ok = all(t is not None and abs(t - (BASE + RID)) < .02 for t in tops)
        check('ridge_crowns_at_x_-0p62_0_0p62', ok, {'crown_z_m': tops, 'design_m': BASE + RID, 'tolerance_m': .02})
    else:
        # beside the plants (0.2 m off the centre line) the probe lands on the cap: it must lie on top of the bare ridge, within 1.5 cm
        ref = [round(ridge(.2, .2), 3)] * len(xs)
        ok = all(t is not None and -.002 < t - r < .03 for t, r in zip(tops, ref))
        check('crop_cap_on_ridge', ok, {'cap_z_at_0p2_m': tops, 'bare_ridge_z_m': ref, 'note': 'the cap rims sit 4 mm under the bare ridge, its crown 9 mm over it'})
    return {'ridge_x_m': list(RX), 'ridge_crown_z_m': round(BASE + RID, 3)}


NOTES = {
    1: '菜圃的土（三條空壟）：2 × 3 m，沿長邊三條圓頂的壟（中線 x = −0.62、0、+0.62 m，壟頂 0.26 m），壟溝有土塊，四周不規則地斜到地面；邊上小石、雜草。作物是另外的件，可以放到任一條壟上（壟上有 Socket_Ridge_L／C／R）。',
    2: '一排白菜（6 棵）：直立的長圓形包心白菜，白色厚梗、淡綠起皺的葉，外圈 11 片葉子（內圈貼著菜頭、外圈往外攤）；放在 YP01_01 的任一條壟上（原點在壟中線下的地面，自帶一層培土蓋住空壟）。',
    3: '一排蔥（9 叢）：每叢 18–24 根中空的蔥葉，白色蔥白，大多直立、少數尖端垂下；放法同 YP01_02。',
    4: '一排豆苗竹支架（A 字形）：7 對細竹竿從壟的兩側插入、在 1.18 m 處交叉綁麻繩，上面擱一根橫竿；豆藤繞著竹竿往上爬，心形葉。放法同 YP01_02；這一排有碰撞（竹架擋路）。',
    5: '一排白菜苗（8 棵）：剛種下的小白菜，6–7 片小葉攤開；放法同 YP01_02。',
    6: '一排收過一半的白菜：3 棵還在，3 棵割掉只剩白色菜頭和兩三片攤在土上的老葉；放法同 YP01_02。',
    7: '一排剛搭好的 A 字竹架：同 YP01_04 的竹架，豆子剛發芽，竿腳只有兩片葉的小苗；放法同 YP01_02；有碰撞。',
    8: '整塊菜圃（照三視圖）：YP01_01 的土，左壟白菜、中壟蔥、右壟豆苗 A 字竹架，一件擺好。',
}
NAMES = {1: 'VegBed', 2: 'RowCabbage', 3: 'RowScallion', 4: 'RowBeanTrellis', 5: 'RowCabbageYoung', 6: 'RowCabbageCut', 7: 'RowTrellisSprouts', 8: 'VegPlot'}
ZH = {1: '菜圃的土', 2: '一排白菜', 3: '一排蔥', 4: '一排豆苗竹支架', 5: '一排白菜苗', 6: '一排收過的白菜', 7: '一排竹支架與豆芽', 8: '整塊菜圃'}


def register(ASSETS):
    common = dict(kind='yp01', palette=palette, tex=1024, ver='v001', ref='YP01/YP01-cand-1', slot='A1_QingxiVillage_VegPlot', minTier='standard', clamp_max=.03,
                  atlases={'Main': ['Main', 'Wood', 'Stone', 'Detail_Small']},
                  origin='footprint centre, z = 0 on the ground; crop rows: origin on the ground under the ridge centre line (place at x = -0.62, 0 or +0.62 m on YP01_01)',
                  based_on='three-view YP01 and concepts 2, 4 and 6 (vegetable beds behind the fences); materials and part builders from art/source/village-houses-b/ (Josh)',
                  method='procedural mesh construction (art/source/a1-yard-props-c/yp01.py on the village-houses-b kit); procedural shaders baked to one 1024 atlas')
    for var in range(1, 9):
        kind = VAR[var][0]
        if kind in ('bed', 'plot'):
            box = ((-1.2, -1.6, 0.), (1.2, 1.6, 1.5 if kind == 'plot' else .4)); lim = (2.4, 3.2, 1.5 if kind == 'plot' else .4)
        elif kind in ('beans', 'sprouts'):
            box = ((-.56, -1.5, 0.), (.56, 1.5, 1.45)); lim = (1.12, 3.0, 1.45)
        else:
            box = ((-.4, -1.5, 0.), (.4, 1.5, .8)); lim = (.8, 3.0, .8)
        extra = {} if kind in ('bed', 'plot', 'beans', 'sprouts') else {'no_collision': True}
        ASSETS[f'YP01_0{var}_{NAMES[var]}'] = dict(common, zh=ZH[var], build=build_for(var), box=box, limit=lim, note=NOTES[var], **extra)
