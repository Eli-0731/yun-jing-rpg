"""GD30 roadside tea stall (C, 12/21 A2 pack, item 3, north-east of the tea pavilion).

A plank counter, room to stand, a rack with two shelves; over it one piece of faded red cloth laid over two bamboo poles, the front one on two
upright bamboo poles, and at the right a taller pole with a banner: a long pale cloth with a dark red border, a painted tea sprig, no writing.
The counter's top is left empty for GD31, the tea stove. Concept picture T1; three-view, details and banner: art/references/GD30 (no. 2 of each).

Everything is laid out round the middle of the stall and moved by (SX, SY) at the end, so the origin lies in the middle of its box.
"""
from math import sin, cos, acos, pi, sqrt, atan2, erf, exp
import random
import bpy
import numpy as np
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import convex_hull_2d
import gd22
import gd23
import gd_drape as D
import gd_mats as G
import gd_parts as P

V = Vector
SX, SY = -0.218, -0.034                                  # the stall's middle -> the origin
# counter: its body, its top
CX, CY0, CY1 = 1.080, -0.800, -0.230                     # outer faces of the corner posts
CP = 0.080
TOP, TT = 0.920, 0.058
TX, TY0, TY1 = 1.120, -0.868, -0.196
# rack
UX, UY, UW, UH = 1.165, 0.800, 0.094, 2.440
SHELF, SH = (1.020, 1.400), 0.028
# poles: (y, z) of the two the cloth lies on, their radius; the uprights in front; the banner's
YB, ZB = UY - UW / 2 - 0.0285, 2.345
YF, ZF = -0.8545, 1.985
RP = 0.0275
FX, FY, FR = 1.156, -0.800, 0.0265
BX, BY, BR, BH = 1.1645, -0.270, 0.0245, 2.780
# the banner: its yard crosses the pole at height YZ and rises by YS per metre; the cloth's left edge, its width flat and as it hangs, its lower hem
YZ, YS, YR, YX = 2.600, 0.222, 0.0135, (1.104, 1.703)
WX0, WW, WS, ZLOW = 1.286, 0.424, 0.400, 1.835
BAND, TAB, TABW, TABM = 0.050, 0.108, 0.060, 0.008         # its border; the four tabs below: length, width, how far in from the corners
# the cloth, flat
NS, NC = 8, 14                                           # scallops, columns of each
CW, HALF = 2.360, 1.095                                  # its width, and half of what it covers between the uprights
LIT_THROUGH = True                                       # the cloth's back has its front's normals in the export (gd_drape.lit_through)


# ------------------------------------------------------------------ poles and rope
class Poles(gd23.Bamboo):
    N = 10


def section(kind, r, d, n0=0.0):
    """Points of a cross-section in the plane (d along, n up). kind 'rod': ellipse r / |d| long and r high; 'post': rectangle."""
    if kind == 'rod':
        return [(r / max(0.2, abs(d)) * cos(a), n0 + r * sin(a)) for a in (2 * pi * k / 28 for k in range(28))]
    a, c = r[0] / max(0.2, abs(d)), r[1]
    q = min(0.006, c)
    return [(sx * (a - e), n0 + sz * (c - f)) for sx in (-1, 1) for sz in (-1, 1) for e, f in ((0, q), (q * .3, q * .3), (q, 0))]


def loop(b, c, u, n, pts, r, side, lift=0.0, seed=1, step=0.0125):
    """One turn of rope drawn tight round the points pts of the plane (u, n) through c, moved along the third axis by side."""
    h = [V(pts[i]) for i in convex_hull_2d([V(p) for p in pts])]
    if sum(p.x * q.y - q.x * p.y for p, q in zip(h, h[1:] + h[:1])) < 0:
        h.reverse()
    o = P.inset(h, -(r * 0.82 + lift))
    o = P.resample(o, step)
    k = len(o)
    o = [(o[i - 1] + o[i] * 2 + o[(i + 1) % k]) / 4 for i in range(k)]                     # it does not turn on a point
    u, n = V(u).normalized(), V(n).normalized()
    s = u.cross(n)
    rng = random.Random(seed)
    f = rng.uniform(0, 6)
    P.tube(b, [V(c) + u * p.x + n * p.y + s * (side + 0.0012 * sin(f + 9 * i / k)) for i, p in enumerate(o)], r, 5, rng.uniform(.35, .7), u0=rng.uniform(0, 1), close=True)


def ends(b, p, out, seed, n=2, ln=0.085, r=0.0044):
    """The knot's loose ends, frayed, hanging down."""
    rng = random.Random(seed)
    p, out = V(p), V(out).normalized()
    s = out.cross(V((0, 0, 1))).normalized()
    for i in range(n):
        g = (-1) ** i * rng.uniform(.3, .8)
        L = ln * rng.uniform(.7, 1.25)
        q = p + s * g * 0.012
        pts = P.smooth_line([q - out * 0.004, q + out * 0.012 + s * g * .010, q + out * .017 + s * g * .024 - V((0, 0, L * .35)), q + out * .010 + s * g * .030 - V((0, 0, L))], 3)
        P.tube(b, pts, lambda t: r * (1 - 0.35 * t), 5, 0.5, u0=rng.uniform(0, 1))


def knot(b, p, out, seed, r=0.0105, ph=0.5):
    """A lump of rope: two small turns across each other."""
    p, out = V(p), V(out).normalized()
    s = out.cross(V((0, 0, 1))).normalized()
    for k, (a, c) in enumerate(((s, V((0, 0, 1))), ((s + V((0, 0, .7))).normalized(), out))):
        P.tube(b, [p + a * r * cos(2 * pi * i / 9 + ph * k) + c * r * .62 * sin(2 * pi * i / 9 + ph * k) + out * .0045 * k for i in range(9)], 0.0050, 5, 0.5, u0=seed * .13 + k, close=True)


def cross_lash(b, c, a, e, n, ra, post, dn, seed, turns=3, r=0.0046):
    """Two pieces crossing at c, tied with an X of rope: rod along a (radius ra) in front (+n) of a post along e, whose middle lies dn behind."""
    a, e, n = V(a).normalized(), V(e).normalized(), V(n).normalized()
    for k, sg in enumerate((1, -1)):
        u = (a + e * sg).normalized()
        da, de = (sqrt(max(0.0, 1 - u.dot(q) ** 2)) for q in (a, e))
        pts = section('rod', ra, da) + (section('rod', post, de, -dn) if isinstance(post, float) else section('post', post, de, -dn))
        for t in range(turns):
            loop(b, c, u, n, pts, r, (t - (turns - 1) / 2) * r * 2.04, k * r * 1.7, seed + 7 * k + t)
    f = V(c) + n * (ra + r * 3.4) - V((0, 0, .010))
    knot(b, f, n, seed)
    ends(b, f, n, seed)


def lash(b, c, a, e, n, ra, rb, dn, seed, turns=4, r=0.0040):
    """Two thin poles that meet at a slant at c, tied with turns of rope the short way round both: a (radius ra) in front (+n) of e, dn behind."""
    a, e, n = V(a).normalized(), V(e).normalized(), V(n).normalized()
    u = (a - e if a.dot(e) > 0 else a + e).normalized()
    s = u.cross(n)
    for t in range(turns):
        side = (t - (turns - 1) / 2) * r * 2.04
        pts = []
        for q, rq, z in ((a, ra, 0.0), (e, rb, -dn)):
            pts += [(x + side * q.dot(u) / q.dot(s), y) for x, y in section('rod', rq, sqrt(1 - u.dot(q) ** 2), z)]
        loop(b, c, u, n, pts, r, side, 0.0, seed + t)
    f = V(c) + n * (ra + r * 1.9) - V((0, 0, .004))
    knot(b, f, n, seed, .0088)
    ends(b, f, n, seed, 2, .070, .0038)


def side_lash(b, z, rod, post, seed, turns=4, r=0.0046, out=(0, -1, 0)):
    """An upright pole tied to the corner post it stands beside: rod = (x, y, radius), post = (x0, y0, x1, y1)."""
    c = V((rod[0], rod[1], z))
    pts = [(rod[2] * cos(q), rod[2] * sin(q)) for q in (2 * pi * k / 24 for k in range(24))] + [(x - rod[0], y - rod[1]) for x in (post[0], post[2]) for y in (post[1], post[3])]
    for t in range(turns):
        loop(b, c + V((0, 0, (t - (turns - 1) / 2) * r * 2.04)), (1, 0, 0), (0, 1, 0), pts, r, 0.0, 0.0, seed + t, 0.016)
    o = V(out).normalized()
    f = c + o * (rod[2] + r * 1.95)
    knot(b, f, o, seed)
    ends(b, f, o, seed + 3)


def tie(b, c, r, seed, out, q=0.0040):
    """The cloth laced to its pole: two turns of cord through a hole in the cloth, a knot, two ends over the cloth. Always the same mesh."""
    rng = random.Random(seed)
    c, out = V(c), V(out).normalized()
    up = V((1, 0, 0)).cross(out)
    tw = rng.uniform(-.004, .004)
    for t in (-.5, .5):
        P.tube(b, [c + V((t * q * 2.35 + tw * sin(2 * pi * k / 14) * (1 if t > 0 else .6), 0, 0)) + (out * cos(2 * pi * k / 14) + up * sin(2 * pi * k / 14)) * (r + .0012 * noise.noise(V((k, seed, t)))) for k in range(14)], q, 5, .5, u0=rng.random(), close=True, ref=(1, 0, 0))       # edge on: none of its five sides lies flat on the cloth
    f = c + out * (r + .0035)
    knot(b, f, out, seed, .0084)
    ends(b, f + out * .0034, out, seed, 2, .062, .0036)


def tree(o):
    """(BVH, face normals) of an object, for flat_on."""
    me = o.data
    me.calc_loop_triangles()
    v, t = [q.co.copy() for q in me.vertices], [tuple(q.vertices) for q in me.loop_triangles]
    return BVHTree.FromPolygons(v, t), [(v[b_] - v[a]).cross(v[c] - v[a]).normalized() for a, b_, c in t]


def flat_on(make, near):
    """How many faces of the part make(buffer) lie flat on that surface, within 1.2 mm: they would flicker."""
    b, (T, nn), n = P.Buf(), near, 0
    make(b)
    v = [V(q) for q in b.v]
    for f in b.f:
        for t in [(f[0], f[k], f[k + 1]) for k in range(1, len(f) - 1)] + ([(f[1], f[2], f[3]), (f[1], f[3], f[0])] if len(f) == 4 else []):      # split either way
            a, c, d = (v[i] for i in t)
            m, nf = (a + c + d) / 3, (c - a).cross(d - a).normalized()
            n += any(abs(nf.dot(nn[j])) > .9985 for q in (m, m.lerp(a, .6), m.lerp(c, .6), m.lerp(d, .6)) for _, _, j, _ in T.find_nearest_range(q, .0012))
    return n


# ------------------------------------------------------------------ cloth
def gather(f, a=0.42, w=0.10):
    """Where a point f (0-1) of a scallop's cloth sits between its two cords: the cords bunch it, the slack is all next to them."""
    q = lambda t: t - a * w * sqrt(pi) / 2 * (erf(t / w) - erf((1 - t) / w) + erf(1 / w))
    return q(f) / q(1.0)


def awning():
    """The cloth over its two poles: held where it is laced on, and left to hang between them. Returns (points, flat cloth)."""
    nx = NS * NC + 1
    R = RP + 0.0022
    dy, dz = YB - YF, ZB - ZF
    span, sl = sqrt(dy * dy + dz * dz), atan2(dz, dy)
    nb, nf, ns, nv = 5, 5, 54, 9                             # rows: round the back pole, round the front pole, between them, below
    arc_b, arc_f = pi / 2 + sl, pi / 2 - sl
    rows = [('b', 0.052, -1.0), ('b', 0.026, -0.5)] + [('B', arc_b * k / nb, 0) for k in range(nb + 1)]
    t = [0.0, 0.026] + [0.052 + R * arc_b * k / nb for k in range(nb + 1)]
    slack = 1.0125                                          # what makes it sag
    for k in range(1, ns):
        rows.append(('s', k / ns, 0)); t.append(t[1 + nb + 1] + span * slack * k / ns)
    t0 = 0.052 + R * arc_b + span * slack
    rows += [('F', arc_f * k / nf, 0) for k in range(nf + 1)]
    t += [t0 + R * arc_f * k / nf for k in range(nf + 1)]
    tv = t[-1]
    rng = random.Random(30)
    amp = [rng.uniform(0.65, 1.25) for _ in range(NS)], [rng.uniform(0.65, 1.25) for _ in range(NS)]
    X, rest, held = np.zeros((nx, len(rows) + nv, 3)), np.zeros((nx, len(rows) + nv, 2)), np.zeros((nx, len(rows) + nv), bool)
    def across(i):                                          # column i (halves too) -> scallop, place in it (closer together where two meet), place on the flat cloth
        n = min(NS - 1, int(i // NC))
        f = i / NC - n
        f = 0.45 * f + 0.55 * (0.5 - 0.5 * cos(pi * f))
        return n, f, CW * (n + f) / NS
    drop = lambda f, s: 0.108 + 0.098 * max(0.0, 1 - (2 * f - 1) ** 2) ** 0.62 + 0.006 * noise.noise(V((s * 9, 0, 1)))       # how far the valance hangs
    for i in range(nx):
        n, f, s = across(i)
        x = -HALF + 2 * HALF * (n + gather(f)) / NS
        pf = [h * a[n] * sin(pi * f) ** 2 * (1 + 0.4 * sin(2 * pi * f + n)) for a, h in zip(amp, (0.019, 0.005))]
        fold = 0.0095 * (exp(-((f - .095) / .045) ** 2) * (1.2 + .4 * sin(n * 2.1)) + exp(-((f - .905) / .045) ** 2) * (1.2 + .4 * sin(n * 3.3 + 1)))      # and folds beside every cord
        pf[1] += fold; pf[0] += fold * .7       # between two cords it stands off the pole
        for j, (kind, a, _) in enumerate(rows):
            rest[i, j] = s, t[j]
            if kind == 'b':
                X[i, j] = x, YB + R + pf[0] * 0.8, ZB - a
            elif kind == 'B':
                r = R + pf[0] * (0.8 + 0.2 * a / arc_b)
                X[i, j] = x, YB + r * cos(a), ZB + r * sin(a)
            elif kind == 'F':
                r = R + pf[1]
                w = pi / 2 + sl + a
                X[i, j] = x, YF + r * cos(w), ZF + r * sin(w)
            else:
                y0, z0 = YB + R * cos(pi / 2 + sl), ZB + R * sin(pi / 2 + sl)
                X[i, j] = x, y0 - dy * a, z0 - dz * a - 0.11 * 4 * a * (1 - a) + 0.004 * noise.noise(V((x * 5, a * 4, 3)))
            held[i, j] = kind in 'bBF'
        m = len(rows)
        d = drop(f, s)
        for k in range(1, nv + 1):
            rest[i, m + k - 1] = s, tv + d * k / nv
            X[i, m + k - 1] = x, YF - R - pf[1] + 0.013 * (k / nv) * sin(x * 23 + 2 * noise.noise(V((x * 3, 0, 5)))), ZF - d * k / nv
    rng2 = np.random.default_rng(4)
    X[~held] += rng2.normal(0, 0.0008, (int((~held).sum()), 3))
    wind = lambda Y, n: np.stack([np.zeros(Y.shape[:2]), 0.45 * np.sin(Y[..., 0] * 3.1 + 1.0) + 0.25 * np.sin(Y[..., 0] * 7.7), np.zeros(Y.shape[:2])], -1) * (n < 260)
    X = D.settle(X, rest, held, steps=430, iters=24, wind=wind, rods=((YB, ZB, R), (YF, ZF, R)))
    print(f'AWNING lowest between the poles {X[:, 8:54, 2].min():.3f}, over the counter {X[:, 40:49, 2].min():.3f}, valance {X[..., 2].min():.3f}; flat {CW} x {rest[..., 1].max():.3f}; rows {X.shape[1]}, front pole at v = {t0:.3f}')
    keep = [j for j, (kind, a, _) in enumerate(rows) if kind != 's' or round(a * ns) % 2 == 0]       # the slope is smooth from pole to pole: every other row will do
    fine = [across(i / 2) for i in range(2 * nx - 1)]          # and twice the columns, so the scallops are round
    X, rest = D.resample(X, rest, np.array([s for _, _, s in fine]), np.array([[t[j] for j in keep] + [tv + drop(f, s) * k / nv for k in range(1, nv + 1)] for _, f, s in fine]))
    return X, rest, t0


def yard_z(x):
    return YZ + (x - BX) * YS


def fringe(b, X, rest, at, seed, ln=(.010, .024), per=3):
    """The frayed lower end of a cloth: strips of every length, some torn deeper."""
    nx = X.shape[0]
    N, up = D.normals(X), np.roll(X, 1, 1)
    rng = random.Random(seed)
    v0 = float(rest[0, -1, 1])
    for i in range(nx - 1):
        for h in range(per):
            a0, a1 = i + h / per, i + (h + 1) / per
            on = lambda q, A: V(A[i, -1]).lerp(V(A[i + 1, -1]), q - i)
            p0, p1 = on(a0, X), on(a1, X)
            dn = (p0 - on(a0, up)).normalized()
            nn = V(N[i, -1])
            l = rng.uniform(*ln) * (1.4 if rng.random() < .2 else 1)
            w = p1 - p0
            sk = rng.uniform(-.25, .25)
            q0, q1 = p0 + dn * l * .55 + w * (.10 + sk * .2) + nn * rng.uniform(-.002, .003), p0 + dn * l * .55 + w * (.80 + sk * .2) + nn * rng.uniform(-.002, .003)
            tip = p0 + dn * l + w * (.45 + sk) + nn * rng.uniform(-.004, .005)
            s0, s1 = (float(np.interp(q, range(nx), rest[:, 0, 0])) for q in (a0, a1))
            uv = [(s0, v0), (s0 + .001, v0 + l * .55), ((s0 + s1) / 2, v0 + l), (s1 - .001, v0 + l * .55), (s1, v0)]
            for sg in (1, -1):
                o = nn * 0.0009 * sg
                vv = [b.vert(p + o, 0.4, 0, 0.03, moss=0.0 if sg > 0 else 1.0) for p in (p0, q0, tip, q1, p1)]
                bu = [(at + (0 if sg > 0 else 20) + q[0], v0 - q[1] - .2) for q in uv]
                for f in ((0, 1, 3, 4), (1, 2, 3)):
                    f = f if sg > 0 else f[::-1]
                    b.face([vv[k] for k in f], [uv[k] for k in f], buv=[bu[k] for k in f], small=1.0 if sg > 0 else 0.6)
    return per * (nx - 1) * 10


def banner(b):
    """The tea banner: a long cloth whose upper end is sewn into a sleeve round the slanting yard, four tabs under its lower hem. Returns what
    its material has to know, and for coarser() the sheets it is made of."""
    S_ = np.concatenate([np.linspace(0, BAND, 5), np.linspace(BAND, WW - BAND, 17)[1:-1], np.linspace(WW - BAND, WW, 5)])
    xs = WX0 + S_ * WS / WW
    R, y0 = 0.0178, BY - BR * .90 - 0.0130
    # across the yard: up behind it, over it, down in front, where both layers are sewn together
    pb, pf = (0.0036, -0.046), (-0.0020, -0.046)
    qb, qf = atan2(pb[1], pb[0]) + acos(R / sqrt(pb[0] ** 2 + pb[1] ** 2)), 2 * pi + atan2(pf[1], pf[0]) - acos(R / sqrt(pf[0] ** 2 + pf[1] ** 2))
    arc = [(R * cos(q), R * sin(q)) for q in (qb + (qf - qb) * k / 8 for k in range(9))]
    mid = lambda p, q: ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    sec = [pb, mid(pb, arc[0])] + arc + [mid(arc[-1], pf), pf]
    run = [0.0]
    for p, q in zip(sec, sec[1:]):
        run.append(run[-1] + sqrt((q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2))
    m, nf = len(sec), 28
    nx, ny = len(S_), m + nf
    X, rest, held = np.zeros((nx, ny, 3)), np.zeros((nx, ny, 2)), np.zeros((nx, ny), bool)
    fall = [yard_z(x) + pf[1] - ZLOW for x in xs]                # from the seam to the lower hem: longer where the yard is higher
    rip = lambda s, t: 0.0052 * sin(2 * pi * s / .106 + .9 + .8 * sin(9 * s)) * (1 + 1.3 * t) + 0.0040 * noise.noise(V((s * 9, t * 3, 2)))
    for i, (s, x) in enumerate(zip(S_, xs)):
        v0 = max(fall) - fall[i]
        for j, (dy, dz) in enumerate(sec):
            k = 1 + 0.0011 * (1 + sin(2 * pi * s / .047 + 1)) / R    # gathered a little on the yard
            t = min(1.0, max(0.0, -dz / 0.046))
            X[i, j] = x, y0 + dy * k + rip(s, 0) * t, yard_z(x) + (dz * k if dz > 0 else dz)
            rest[i, j] = s, v0 + run[j]
            held[i, j] = True
        for k in range(1, nf + 1):
            X[i, m + k - 1] = x, y0 + pf[0] + rip(s, k / nf), yard_z(x) + pf[1] - fall[i] * k / nf
            rest[i, m + k - 1] = s, v0 + run[-1] + fall[i] * k / nf
    wind = lambda Y, n: np.stack([0.25 * np.ones(Y.shape[:2]), -0.10 + 0.50 * np.sin(Y[..., 0] * 15 + Y[..., 2] * 3.1), np.zeros(Y.shape[:2])], -1)
    X = D.settle(X, rest, held, steps=430, iters=26, wind=wind, bend=0.03)
    t = np.clip((np.arange(ny) - m + 1) / nf, 0, 1)[None, :] ** .8       # the folds it has kept from being rolled up, deeper towards the free end
    s = S_[:, None]
    q = np.clip(np.minimum(s, WW - s) / .110, 0, 1)                  # the border is two layers thick and stiffer: next to it they are shallow
    X[..., 1] += t * (.12 + .88 * q * q * (3 - 2 * q)) * (.0105 * np.sin(2 * pi * s / .137 + 1.0 + 1.3 * t) + .0028 * np.sin(2 * pi * s / .062 + 2.2 - 2.0 * t))
    X[..., 0] = WX0 + WS / 2 + (X[..., 0] - WX0 - WS / 2) * (1 - .030 * t)
    D.mesh(b, X, rest, 0.5, thick=0.0022, hem=0.0012, hem_w=0.010, at=(9.0, 1.2), dens=((1.0, 0.75),) * 2)
    foot = float(rest[0, -1, 1])
    sheets = [dict(nx=nx, ny=ny, open_last=False, n=2 * nx * ny)]
    gap = (WW - 2 * TABM - 4 * TABW) / 3
    tabs = [(TABM + k * (TABW + gap), TABM + k * (TABW + gap) + TABW) for k in range(4)]
    for k, (a, c) in enumerate(tabs):                            # each sewn on behind the lower hem
        s = np.linspace(a, c, 5)
        v = np.concatenate([[foot - .012, foot + .001], foot + .001 + (TAB - .001) * np.arange(1, 8) / 7])
        T, rt = np.zeros((5, 9, 3)), np.stack(np.meshgrid(s, v, indexing='ij'), -1)
        top, _ = D.resample(X, rest, s, np.repeat(np.array([[foot - .026, foot - .012, foot]]), 5, 0))
        T[:, :2] = top[:, 1:] - D.normals(top)[:, 1:] * 0.0045
        T[:, 1, 2] -= .001
        for j in range(2, 9):
            T[:, j] = T[:, 1] + np.array([0, 0, -1.0]) * (v[j] - v[1])
            T[:, j, 1] += .004 * np.sin(s * 60 + 1.7 * k) * (j - 1) / 7
        h = np.zeros((5, 9), bool); h[:, :2] = True
        blow = lambda Y, n, k=k: np.stack([.5 * sin(2.4 * k + .6) * np.ones(Y.shape[:2]), .55 * np.sin(Y[..., 0] * 34 + 2.1 * k) + .5 * cos(1.9 * k), np.zeros(Y.shape[:2])], -1)
        T = D.settle(T, rt, h, steps=300, iters=20, wind=blow, bend=0.10)
        turn, curl = (-.10, .07, -.06, .02)[k], (.0050, .0035, .0055, .0030)[k]      # narrow strips turn and curl as they dry
        for j in range(2, 9):
            q = ((j - 1) / 7) ** 1.3
            d = T[:, j] - T[2, j]
            ca, sa = cos(turn * q), sin(turn * q)
            T[:, j] = T[2, j] + np.stack([d[:, 0] * ca - d[:, 1] * sa, d[:, 0] * sa + d[:, 1] * ca - curl * q * (1 - (np.arange(5) / 2 - 1) ** 2), d[:, 2]], -1)
        D.mesh(b, T, rt, 0.5, thick=0.0022, hem=0.0, hem_w=0.004, at=(20.0 + k, 1.2), dens=((1.0, 0.75),) * 2, skip_last=True)
        n = fringe(b, T, rt, 60.0 + k, 60 + k)
        sheets.append(dict(nx=5, ny=9, open_last=True, n=2 * 5 * 9 + n, fray=n))
    seam = tuple(float(q) for q in rest[[0, -1], m - 1, 1])
    print(f'BANNER flat {WW} x {foot:.3f}, hangs {np.ptp(X[..., 0]):.3f} wide, y {X[..., 1].min():.3f} to {X[..., 1].max():.3f}, lowest {ZLOW - TAB:.3f}; seam at v = {seam[0]:.3f}, {seam[1]:.3f}')
    return dict(size=(WW, foot + TAB + .036), foot=foot, seam=seam, tabs=tabs), sheets


# ------------------------------------------------------------------ joinery
def boards(M, spec, name, seed, nail_z):
    """Upright boards nailed to a frame. spec = (from, to, how many, place(across, depth), z0, z1): widths and ends uneven, gaps dark."""
    a0, a1, n, place, z0, z1 = spec
    rng = random.Random(seed)
    w = [rng.uniform(0.72, 1.35) for _ in range(n)]
    k = (a1 - a0) / sum(w)
    out, heads = [], P.Buf()
    x = a0
    for i, q in enumerate(w):
        q *= k
        gap = rng.uniform(0.0012, 0.0036)
        hw, H = q / 2 - gap, (z1 - z0)
        c = x + q / 2
        lo0, lo1 = rng.uniform(0, .006), rng.uniform(0, .006)
        t0, t1 = rng.uniform(-.002, .002), rng.uniform(-.002, .002)
        ol = [(lo0, -hw + t0), (H, -hw + t1), (H, hw - t1), (lo1, hw - t0)]
        if rng.random() < .5:                                   # it has split from its foot
            m, ln = rng.uniform(-.5, .5) * hw, rng.uniform(.06, .22)
            g = rng.uniform(.0012, .0026)
            ol += [(lo1, m + g), (ln * .5, m + g * .7 + .003), (ln, m + .004), (ln * .5, m - g * .7 + .003), (lo0, m - g)]
        else:
            ol += [(rng.uniform(.001, .009), rng.uniform(-.5, .5) * hw)]
        d0 = rng.uniform(0, .0035)
        o = P.plank(f'{name}{i}', M['board'][rng.randrange(3)], [(p, -r) for p, r in ol][::-1], 0.020, lambda u, d, r, c=c, d0=d0: V((*place(c - r, d + d0), z0 + u)), seed=seed * 10 + i,
                    tv=rng.uniform(.18, .85), warp=0.0032, cup=rng.uniform(-.002, .003), grid=0.066, arris=0.0045)
        P.unseen(o, lambda p, place=place, c=c: (V(place(c, 0)) - V(place(c, .02))).dot(p.normal.xy) < -0.5, 0.5)
        out.append(o)
        tree = BVHTree.FromPolygons([v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons])
        dv = (V(place(c, .02)) - V(place(c, 0))).normalized().to_3d()
        for z in nail_z:
            for s in ((-1, 1) if q > .115 else (rng.choice((-.3, .3)),)):
                e = c + s * hw * rng.uniform(.52, .68)
                hit = tree.ray_cast(V((*place(e, -.2), z + rng.uniform(-.012, .012))), dv)[0]
                if hit:
                    P.nail(heads, hit - dv * .0008, -dv + V((0, 0, .04)), 0.0050, 0.0040, rng.randrange(9999))
        x += q
    out.append(P.outward(heads.obj(f'{name}Nails', M['iron'], 30)))
    return out


def counter(M):
    T, o = P.timber, []
    fw = V((0, 1, 0))
    xm, ym0, ym1 = CX - CP / 2, CY0 + CP / 2, CY1 - CP / 2
    for i, (x, y) in enumerate(((-xm, ym0), (xm, ym0), (xm, ym1), (-xm, ym1))):
        q = T(f'Corner{i}', M['post'], [(x, y, 0.052), (x + .001, y, 0.45), (x, y, TOP - TT + .002)], CP, CP, ch=0.007, seg=0.085, seed=501 + i, tv=(.45, .6, .35, .55)[i], up=fw, rough=0.0045, corner=3)
        o.append(q)
    for i, y in enumerate((CY0 + 0.036, CY1 - 0.036)):          # sills
        o.append(P.split_uv(T(f'Sill{i}', M['post'], [(-xm + CP / 2 - .006, y, 0.108), (0, y, 0.106), (xm - CP / 2 + .006, y, 0.108)], 0.078, 0.082, ch=0.010, seg=0.085, seed=511 + i, tv=.35 + .15 * i, rough=0.0065, corner=3), (0.0,), 0))
    for i, x in enumerate((-CX + 0.038, CX - 0.038)):
        o.append(T(f'EndSill{i}', M['post'], [(x, ym0 + CP / 2 - .006, 0.107), (x, ym1 - CP / 2 + .006, 0.107)], 0.076, 0.080, ch=0.010, seg=0.085, seed=515 + i, tv=.4, rough=0.006, corner=3))
    zr = TOP - TT - 0.032                                       # rails under the top
    for i, y in enumerate((CY0 + 0.060, CY1 - 0.026)):
        q = T(f'Rail{i}', M['rail'], [(-xm + CP / 2 - .006, y, zr), (xm - CP / 2 + .006, y, zr)], 0.042, 0.062, ch=0.005, seg=0.12, seed=521 + i, tv=.5, rough=0.003)
        o.append(P.split_uv(q if i else P.unseen(q, lambda p: p.normal.y < .5, .4), (0.0,), 0))
    for i, x in enumerate((-CX + 0.060, CX - 0.060)):
        o.append(P.unseen(T(f'EndRail{i}', M['rail'], [(x, ym0 + CP / 2 - .006, zr), (x, ym1 - CP / 2 + .006, zr)], 0.042, 0.062, ch=0.005, seg=0.12, seed=525 + i, tv=.5, rough=0.003), lambda p: True, .5))
    z0, z1 = 0.140, TOP - TT + 0.001
    fy = CY0 + 0.0135
    nz = (0.170, zr)
    o += boards(M, (-xm + CP / 2 + .001, xm - CP / 2 - .001, 13, lambda a, d: V((a, fy + d)), z0, z1), 'Front', 61, nz)
    o += boards(M, (ym0 + CP / 2 + .001, ym1 - CP / 2 - .001, 3, lambda a, d: V((-CX + .0135 + d, -a + ym0 + ym1)), z0, z1), 'Left', 62, nz)
    o += boards(M, (ym0 + CP / 2 + .001, ym1 - CP / 2 - .001, 3, lambda a, d: V((CX - .0135 - d, a)), z0, z1), 'Right', 63, nz)
    # the top: three thick planks, the front one's edge rubbed round
    ws, y = (0.232, 0.205, 0.229), TY0
    for i, w in enumerate(ws):
        yc = y + w / 2
        y += w + 0.003

        def wear(q, i=i):
            e = max(0.0, 1 - abs(q.y - TY0) / .050) if i == 0 else 0.0
            return min(1.0, .75 * e * (.55 + .8 * noise.noise(V((q.x * 3.1, 2, 0)))) + max(0.0, .55 * noise.noise(V((q.x * 1.9, q.y * 4.0, 7))) + .14))
        dx = (0.0, -0.006, 0.004)[i]
        q = T(f'Top{i}', M['top'], [(-TX + dx, yc, TOP - TT / 2 + .001), (-.4, yc + .001, TOP - TT / 2 - .001), (.5, yc, TOP - TT / 2 - .001), (TX + dx, yc, TOP - TT / 2 + .0005)], w, TT, ch=(0.017, 0.008, 0.011)[i], seg=0.055, seed=531 + i,
              tv=(.62, .40, .52)[i], rough=0.0042, corner=4, wear=wear)
        if i == 0:                                              # its front corners rubbed round in plan
            R = 0.045

            def rub(p):
                cx, cy = TX - R, TY0 + R
                if abs(p.x) > cx and p.y < cy:
                    d = V((abs(p.x) - cx, p.y - cy))
                    if d.length > R:
                        d *= R / d.length
                        return V(((cx + d.x) * (1 if p.x > 0 else -1), cy + d.y, p.z))
                return p
            P.shift(q, rub)
        P.split_uv(q, (0.0,), 0)
        o.append(P.unseen(q, lambda p: p.normal.z < -.6, .45))
    return o


def rack(M):
    T, o = P.timber, []
    fw = V((0, 1, 0))
    for k, s in enumerate((-1, 1)):
        x = s * UX
        q = T(f'Upright{k}', M['rack'], [(x, UY, 0.075), (x + .003 * s, UY, 1.2), (x, UY + .002, UH)], UW, UW, ch=0.009, seg=0.095, seed=551 + k, tv=.42 + .16 * k, up=fw, rough=0.0060, corner=3)
        o.append(P.split_uv(q, (0.86, 1.66)))
        o.append(T(f'Foot{k}', M['rack'], [(x, 0.395, 0.094), (x, 0.70, 0.093), (x, 0.985, 0.094)], 0.090, 0.078, ch=0.010, seg=0.085, seed=555 + k, tv=.35 + .2 * k, rough=0.006, corner=3))
        o.append(T(f'Brace{k}', M['rail'], [(x, 0.455, 0.112), (x, UY - UW / 2 + .012, 0.560)], 0.044, 0.050, ch=0.006, seg=0.10, seed=559 + k, tv=.55, up=V((1, 0, 0)), rough=0.004))
        for j, z in enumerate(SHELF):
            za = z - SH / 2 - 0.0215
            o.append(T(f'Arm{k}{j}', M['rail'], [(x, 0.452, za), (x, UY - UW / 2 + .010, za)], 0.046, 0.043, ch=0.005, seg=0.08, seed=563 + 2 * k + j, tv=.5, rough=0.003))
            o.append(T(f'Knee{k}{j}', M['rail'], [(x, 0.500, za - .008), (x, UY - UW / 2 + .008, za - .222)], 0.036, 0.040, ch=0.005, seg=0.08, seed=567 + 2 * k + j, tv=.45, up=V((1, 0, 0)), rough=0.003))
    q = T('Tie', M['rack'], [(-UX - .085, UY, 0.330), (0, UY, 0.327), (UX + .085, UY, 0.330)], 0.040, 0.078, ch=0.006, seg=0.11, seed=575, tv=.5, rough=0.004)
    o.append(P.split_uv(q, (-0.42, 0.42), 0))
    for j, z in enumerate(SHELF):
        sag = 0.009
        L = UX + .052
        y = 0.442
        for i, w in enumerate((0.150, 0.1515)):
            yc = y + w / 2
            y += w + .0025
            q = T(f'Shelf{j}{i}', M['shelf'], [(-L + .004 * i, yc, z), (-.55, yc, z - sag * .75), (0, yc, z - sag), (.55, yc, z - sag * .75), (L - .006 * i, yc, z)], w, SH, ch=0.005, seg=0.11, seed=581 + 2 * j + i, tv=(.35, .6, .55, .3)[2 * j + i],
                  rough=0.0032, wear=lambda p, i=i: (.35 * max(0.0, 1 - abs(p.y - .442) / .02) if i == 0 else 0.0))
            o.append(P.unseen(P.split_uv(q, (-0.42, 0.42), 0), lambda p, j=j: p.normal.z < -.6, .7 if j else .5))
        q = T(f'Rail{j}', M['shelf'], [(-UX + UW / 2 - .008, UY + .004, z + .058), (0, UY + .004, z + .056), (UX - UW / 2 + .008, UY + .004, z + .058)], 0.022, 0.098, ch=0.004, seg=0.12, seed=591 + j, tv=.45 + .2 * j, rough=0.003)
        o.append(P.split_uv(q, (-0.42, 0.42), 0))
    return o


def build():
    a = lambda n, b_, w, **k: G.timber(n, base=b_, open_air=True, weather=w, **k)
    M = dict(post=a('GD_StallPost', (0.240, 0.152, 0.080), .30, foot=0.0, old=.6, climb=.55, few=.7, rings=.9), top=a('GD_StallTop', (0.268, 0.160, 0.080), .22, old=.8, few=.7, bowls=1.0, rings=1.0),
             board=[a(f'GD_StallBoard{i}', b_, w, foot=0.0, climb=.52, old=.75, few=.80) for i, (b_, w) in enumerate((((0.272, 0.162, 0.082), .22), ((0.330, 0.212, 0.120), .42), ((0.300, 0.182, 0.096), .28)))],
             rail=a('GD_StallRail', (0.235, 0.148, 0.078), .22, old=.4, few=.8), rack=a('GD_StallRack', (0.232, 0.146, 0.076), .28, foot=0.0, old=.8, climb=.50, few=.7, rings=.9), shelf=a('GD_StallShelf', (0.262, 0.160, 0.082), .24, old=.6, few=.75, rings=.9),
             iron=G.iron('GD_Iron'), culm=G.culm('GD_Culm', base=(0.375, 0.232, 0.082)), hemp=G.hemp('GD_Hemp', base=(0.300, 0.222, 0.125)),
             stone=G.granite('GD_FieldStone', cols=((0.098, 0.078, 0.054), (0.270, 0.215, 0.150)), moss=0.9, foot_moss=0.75, dressed=False), earth=G.joint_earth('GD_Trodden'), blade=G.blade('GD_Blade'))
    X, rest, t0 = awning()
    M['cloth'] = G.cloth('GD_Awning', size=(CW, float(rest[..., 1].max())), patch=(0.405, 0.560, 0.112, 0.098, 0.05), front_t=t0, through=(0.80, 0.68, 0.64))
    b = P.Buf()
    cut = dict(split=X.shape[1] - 15, mid=X.shape[0] // 2)    # what hangs in front of the eyes is the sharpest; the slope is only seen from above
    D.mesh(b, X, rest, 0.5, at=(0.0, 0.0), dens=((0.70, 0.62), (1.0, 0.62)), **cut)
    cl = [b.obj('Awning', M['cloth'], 0)]
    b = P.Buf()
    fl, sheets = banner(b)
    w, h = fl['size']
    vm = (sum(fl['seam']) / 2 + fl['foot'] - BAND) / 2             # the middle of the pale field
    M['banner'] = G.cloth('GD_Banner', base=(0.400, 0.298, 0.182), faded=(0.560, 0.450, 0.300), size=(w, h), seams=0, fade=0.9, through=(0.88, 0.80, 0.68), motif=G.sprig_mask(w=w, h=h, k=0.86, at=(0.0, h / 2 - vm + .012)),
                          ink=(0.024, 0.017, 0.013), thread=(0.520, 0.390, 0.235), sewn=G.flag_sewing(w, h, fl['foot'], fl['seam'], BAND, fl['tabs']), trim=((0.190, 0.041, 0.034), (0.330, 0.112, 0.084)),
                          crest=(fl['seam'][0] - .070, (fl['seam'][1] - fl['seam'][0]) / w))
    cl.append(b.obj('Banner', M['banner'], 0))
    # ---------------------------------------------------------------- bamboo
    bam, rope = Poles(), P.Buf()
    fw = V((0, -1, 0))
    for k, s in enumerate((-1, 1)):
        bam.pole([(s * (FX + .004), FY + .004, 0.0), (s * (FX + .002), FY, .9), (s * FX, FY - .001, ZF), (s * (FX - .002), FY - .001, 2.105 + .02 * k)], FR, 610 + k, 'a', .52 + .12 * k, .255, up=fw, taper=.14)
    bam.pole([(-1.262, YF, ZF + .003), (0, YF, ZF - .002), (1.258, YF, ZF + .002)], RP, 612, 'a', .60, .30, taper=.05)
    bam.pole([(1.258, YB, ZB + .002), (0, YB, ZB - .002), (-1.262, YB, ZB + .003)], RP, 613, 'a', .48, .31, taper=.05)
    bam.pole([(BX + .003, BY + .003, 0.0), (BX, BY, .9), (BX + .001, BY, 1.9), (BX - .002, BY - .001, BH)], BR, 614, 'a', .62, .30, up=fw, taper=.24)
    ys = BY - BR * .90 - 0.0130
    bam.pole([(x, ys, yard_z(x)) for x in (YX[0], 1.40, YX[1])], YR, 615, 'a', .55, .20, taper=.10)
    sx, sr = 1.257, 0.0086                                     # the strut: tied to the pole's front, goes up behind the yard
    sa, sb = V((1.158, BY - BR * .92 - sr, 2.424)), V((sx, ys + YR + sr, yard_z(sx)))
    sd = (sb - sa).normalized()
    bam.pole([sa - sd * .026, sb + sd * .024], sr, 616, 'a', .50, .16, taper=.08)
    pol = bam.objs(M['culm'], dict(a=999))
    # ---------------------------------------------------------------- rope
    up, xx, n0 = (0, 0, 1), (1, 0, 0), (0, -1, 0)
    for k, s in enumerate((-1, 1)):
        cross_lash(rope, (s * FX, YF, ZF), xx, up, n0, RP, FR * .97, FY - YF, 620 + 20 * k)
        cross_lash(rope, (s * UX, YB, ZB), xx, up, n0, RP, (UW / 2, UW / 2), UY - YB, 660 + 20 * k)
        post = lambda y: (min(s * CX, s * (CX - CP)), y - CP / 2, max(s * CX, s * (CX - CP)), y + CP / 2)
        side_lash(rope, 0.790, (s * (FX + .002), FY, FR), post(CY0 + CP / 2), 700 + 20 * k)
        side_lash(rope, 0.245, (s * (FX + .003), FY + .003, FR * 1.04), post(CY0 + CP / 2), 708 + 20 * k, 3)
    yd = V((1, 0, YS)).normalized()
    cross_lash(rope, (BX - .002, ys, yard_z(BX - .002)), yd, up, n0, YR, BR * .90, BY - ys, 741, 3, 0.0040)
    lash(rope, (sa.x + .004, sa.y, sa.z + .008), (sd.x, 0, sd.z), up, n0, sr, BR * .92, BY - sa.y, 765, 4, 0.0037)
    lash(rope, (sx, ys, yard_z(sx)), yd, (sd.x, 0, sd.z), n0, YR, sr, sb.y - ys, 779, 3, 0.0037)
    pb = (CX - CP, CY1 - CP, CX, CY1)
    side_lash(rope, 0.800, (BX, BY, BR), pb, 781, out=(1, -.35, 0))
    side_lash(rope, 0.250, (BX + .002, BY + .002, BR * 1.05), pb, 789, 3, out=(1, -.35, 0))
    ro = [P.outward(rope.obj('Ropes', M['hemp'], 0))]
    ties, near = P.Buf(), tree(cl[0])
    n = 0
    for i in range(NS + 1):                                     # the cloth is laced on at every point of the scallops
        x = -HALF + 2 * HALF * i / NS
        x += .010 if i == 0 else -.010 if i == NS else 0
        for y, z, tail, sd in ((YF, ZF - .001, (0, -1, .15), 0), (YB, ZB - .001, (0, 1, -.1), 50)):
            one = lambda b, q: tie(b, V((x, y, z)), RP + (.0056, .0051, .0061, .0046, .0066)[q % 5], 800 + i + sd + 100 * (q // 5), V(tail))
            best = (99, 0)                                      # how far off the pole it lies and how its ends fall: until nothing of it is flat on the cloth
            for q in range(60):
                best = min(best, (flat_on(lambda b: one(b, q), near), q))
                if not best[0]:
                    break
            one(ties, best[1])
            n += 1
    t = P.outward(ties.obj('Ties', M['hemp'], 0))
    lp = len(t.data.loops) // n
    ro.append(gd23.share(t, lp, {'a': list(range(n))}, dict(a=9), 3))
    # ---------------------------------------------------------------- what it stands on
    rng = random.Random(77)
    sp, grass, earth = [], [], []
    FEET = [(-1.035, -.745, .235, .165, 8), (0.02, -.770, .250, .150, -6), (1.030, -.750, .220, .175, 14), (-1.03, -.268, .210, .165, -10), (.05, -.270, .220, .140, 5), (1.035, -.262, .205, .160, 22),
            (-UX, .460, .170, .150, 12), (-UX + .01, .900, .200, .165, -8), (UX, .470, .165, .155, -14), (UX - .01, .905, .195, .170, 10)]
    for i, (x, y, a_, c_, deg) in enumerate(FEET):
        h = rng.uniform(.100, .118)
        sp.append((x, y, 0.071 - h / 2, a_, c_, h, deg, 2100 + 13 * i, rng.uniform(.2, .85)))
    for x, y, r in ((-FX - .004, FY, .100), (FX + .004, FY, .100), (BX + .01, BY, .095)):       # packed round the poles' feet
        earth.append(P.mound(f'Earth{x:.2f}{y:.2f}', M['earth'], x, y, r * 1.15, .030, 7 + len(earth), ry=r))
    ped = [(-FX - .075, FY - .040, .080, .062, .060, 20), (-FX - .010, FY - .088, .075, .060, .050, -12), (FX + .078, FY - .020, .078, .066, .062, 70), (FX + .020, FY - .090, .070, .058, .048, 8), (BX + .072, BY + .035, .075, .060, .056, 55), (BX + .060, BY - .060, .066, .056, .046, -20)]
    sp += [(x, y, h * .20, a_, c_, h, deg, 2400 + 7 * i, rng.uniform(.2, .8)) for i, (x, y, a_, c_, h, deg) in enumerate(ped)]
    for _ in range(64):
        f = rng.random()
        if f < .42:
            x, y, o = rng.uniform(-1.1, 1.1), CY0 - rng.uniform(.002, .05), (0, -.4)
        elif f < .60:
            s = rng.choice((-1, 1))
            x, y, o = s * (CX + rng.uniform(.01, .06)), rng.uniform(CY0, CY1), (.5 * s, 0)
        elif f < .85:
            s = rng.choice((-1, 1))
            x, y, o = s * (UX + rng.choice((-1, 1)) * rng.uniform(.06, .11)), rng.uniform(.38, .96), (.3 * s, 0)
        else:
            s, q = rng.choice((-1, 1)), rng.uniform(0, 2 * pi)
            x, y, o = s * FX + .11 * cos(q), FY + .11 * sin(q), (.5 * cos(q), .5 * sin(q))
        if x < -1.20:                                           # the whole stall keeps within 3 m
            x, o = -1.20, (max(o[0], -.10), o[1])
        grass.append((x, y, .002, rng.randint(5, 10), rng.uniform(.05, .15), .012, o))
    stones = P.field_stones('FeetStones', M['stone'], sp)
    g = P.grass('Grass', M['blade'], grass, 9)
    # ---------------------------------------------------------------- the cloth from farther away
    nx, ny, n1, n2 = X.shape[0], X.shape[1], len(cl[0].data.vertices), len(cl[1].data.vertices)
    s0 = 8                                                      # rows: 2 hang behind, 6 go round the back pole, 26 between, 6 round the front pole, 9 below
    low = [(list(range(0, nx, 2)), list(range(ny))), (sorted({2 * (n * NC + k) for n in range(NS) for k in (0, 2, 4, 7, 10, 12)} | {nx - 1}), [0, 2, 5, 7] + list(range(s0 + 2, s0 + 24, 3)) + [ny - 15, ny - 12, ny - 10, ny - 7, ny - 4, ny - 1])]
    assert n2 == sum(q['n'] for q in sheets) and (sheets[0]['nx'], sheets[0]['ny']) == (25, 41)
    slv = [0, 2, 4, 6, 8, 10, 12]                               # the sleeve keeps clear of the yard in every level
    flag = [(list(range(0, 25, 2)), slv + list(range(14, 41, 2))), (list(range(0, 25, 4)), slv + [17, 22, 27, 32, 36, 40])]
    tab = [([0, 2, 4], [0, 1, 3, 5, 8]), ([0, 4], [0, 4, 8])]
    def lods(m):
        got = [D.coarser(m, f'Cloth_L{k + 1}', [dict(nx=nx, ny=ny, cols=low[k][0], rows=low[k][1], open_last=False, n=n1, **cut)] + [dict(q, cols=(tab if i else flag)[k][0], rows=(tab if i else flag)[k][1]) for i, q in enumerate(sheets)]) for k in (0, 1)]
        D.lit_through(m, got[0][1])
        return tuple(o for o, _ in got)
    groups = {'Counter': counter(M), 'Rack': rack(M), 'Poles': pol + ro + [stones] + earth, 'Cloth': cl}
    for o in [q for v in groups.values() for q in v] + [g]:
        P.shift(o, lambda q: V((q.x + SX, q.y + SY, q.z)))
    box = lambda x0, y0, z0, x1, y1, z1: ((x0 + SX, y0 + SY, z0), (x1 + SX, y1 + SY, z1))
    sock = {'Socket_TeaStove': (0.30 + SX, -0.530 + SY, TOP)}
    return dict(asset='GD30_TeaStall', name_zh='茶攤', groups=groups, detail={'Grass': [g]}, detail_group={'Grass': 'Poles'}, blades=('Grass',),
                lod_make={'Cloth': lods}, lod_ratio={'Poles': (0.5, 0.17), 'Counter': (0.5, 0.17), 'Rack': (0.5, 0.17)}, sharpen={'Counter': .5, 'Rack': .5, 'Cloth': .35, 'Poles': .3},
                ao_floor={'Counter': .28, 'Rack': .28, 'Poles': .30}, ao_lift={'Cloth': .52}, ao_distance=0.45,
                boxes=[box(-TX, TY0, 0, TX, TY1, TOP), box(-UX - .05, .440, 0, UX + .05, UY + .05, 1.50), box(-UX - .05, UY - .05, 1.50, -UX + .05, UY + .05, UH), box(UX - .05, UY - .05, 1.50, UX + .05, UY + .05, UH),
                       box(-FX - .03, YF - .02, 0, -FX + .03, FY + .03, 2.1), box(FX - .03, YF - .02, 0, FX + .03, FY + .03, 2.1), box(BX - .03, BY - .03, 0, BX + .03, BY + .03, BH)],
                sockets=sock, info=dict(sockets={k: [round(q, 4) for q in p] for k, p in sock.items()}),
                origin='整件外框中間，z=0 貼地；正面 -Y（櫃台、扇形布邊那面，對著路）', note='布幌和布棚都沒有文字；櫃台上留空，Socket_TeaStove 放 GD31 茶爐組；茶碗、陶甕、竹簍不含在內',
                reference='art/references/GD30/tea-stall-three-view-cand-2.png')


VIEWS = {
    'T1': dict(warm=True, sun=-62, loc=(4.4, -9.4, 1.75), look=(0.05, 0, 1.36), lens=95, res=(1550, 1225)),
    'three': dict(loc=(-2.9, -4.3, 1.62), look=(0.06, -.1, 1.30), lens=38, res=(1500, 1200)),
    'right': dict(loc=(3.4, -3.7, 1.62), look=(0.05, 0, 1.30), lens=36, res=(1500, 1200)),
    'front': dict(loc=(0, -11.0, 1.40), look=(0, 0, 1.40), lens=110, res=(1400, 1300)),
    'side': dict(sun=20, loc=(11.0, 0, 1.40), look=(0, 0, 1.40), lens=110, res=(1000, 1300)),
    'back': dict(sun=142, loc=(0, 11.0, 1.40), look=(0, 0, 1.40), lens=110, res=(1400, 1300)),
    'top': dict(loc=(-1.6, -3.4, 3.7), look=(-0.2, 0, 1.95), lens=42, res=(1500, 1100)),
    'valance': dict(loc=(-0.75, -2.15, 1.72), look=(-0.45, -.85, 1.92), lens=50, res=(1500, 1000)),
    'under': dict(exposure=0.7, loc=(0.35, -0.02, 1.45), look=(-0.55, -.55, 2.14), lens=26, res=(1500, 1000)),
    'corner': dict(loc=(-2.05, -1.75, 1.35), look=(-1.18, -.72, 0.80), lens=48, res=(1500, 1000)),
    'topboard': dict(loc=(-0.25, -1.75, 1.62), look=(-0.15, -.55, 0.90), lens=34, res=(1500, 1000)),
    'foot': dict(loc=(-0.75, -2.00, 0.72), look=(-0.85, -.8, 0.17), lens=42, res=(1500, 1000)),
    'flag': dict(loc=(1.05, -2.0, 1.75), look=(1.18, -.3, 2.25), lens=46, res=(1200, 1200)),
    'flagfront': dict(loc=(1.24, -8.0, 2.22), look=(1.24, 0, 2.22), lens=235, res=(1000, 1300)),
    'flagback': dict(sun=142, loc=(1.75, 1.90, 1.85), look=(1.20, -.3, 2.24), lens=50, res=(1200, 1200)),
    'flagtop': dict(loc=(1.32, -1.35, 2.42), look=(1.22, -.3, 2.56), lens=62, res=(1500, 1000)),
    'rack': dict(exposure=0.35, loc=(-0.70, -0.62, 1.62), look=(-1.22, .72, 1.42), lens=30, res=(1500, 1000)),
    'lash': dict(sun=142, loc=(1.75, 1.75, 1.95), look=(0.95, .75, 2.20), lens=50, res=(1500, 1000)),
}
