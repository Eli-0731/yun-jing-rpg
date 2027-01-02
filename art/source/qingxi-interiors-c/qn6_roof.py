"""QN06 / QN07: the empty house's roof with its back right corner fallen in, fifth round. Built in room coordinates (floor z = 0, front -Y), then set on
z = 0; model_info's mountOffsetZ lifts it back. References: art/references/QN06/roofhole-r5-cand-2.png and ruin-r5-cand-2.png.

Two trusses, five purlins, a rafter every 24 cm, grey tiles lying hollow side up between the rafters, one over the next, and a second layer over the joints.
At the corner the purlin has broken, the tiles there have slid down and lie along the tops of the two walls, and the rafters hang with torn ends.
Tiles are real pieces; those out of reach of the hole are laid without the faces nobody sees.
"""
from math import sin, cos, pi, hypot, sqrt, exp, atan
import random
from mathutils import noise, Matrix
import qn5_kit as K
from qn5_kit import V, P, G
import qn5_mats as MM
import qn6_walls as QW

ID = 'QN06'
REF = 'art/references/QN06/roofhole-r5-cand-2.png'
RISE, TOPZ = .4142, 4.812                                                                    # rafter centre over the ridge, and how fast it falls
PITCH, N_R, EXPO, LT = 6.65 / 28, 28, .115, .190
YQ = 1.4125
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(max(0.0, min(1.0, (x - a) / (b - a))))


def in_hole(x, y):
    d = sqrt(((x - 3.30) / 2.02) ** 2 + ((y - 2.95) / 2.10) ** 2)
    return d < 1.0 + .10 * noise.noise(V((x * 2.6, y * 2.6, .37))) + .05 * noise.noise(V((x * 9, y * 9, 1.3)))


def deform(x, y, z):
    """Where a point of the back slope has got to: it sags toward the hole."""
    return V((x, y, z - .13 * smooth(.3, 1.7, x) * smooth(.1, 1.4, y)))


# What slid off the corner lies over the tops of the two walls like the scales of a fish: along this line, hanging inwards.
_A, _C, _B = V((3.13, .98, 0)), V((3.13, 2.63, 0)), V((1.22, 2.63, 0))
_R = .42
_L1, _L2, _LC = 1.65 - _R, 1.91 - _R, _R * pi / 2
DRAPE = _L1 + _LC + _L2


def rim(s):
    """Point on the walls' inner edge at s, the way into the room, the height things lie at there."""
    if s < _L1:
        p, n = _A + V((0, s, 0)), V((-1, 0, 0))
    elif s < _L1 + _LC:
        a = (s - _L1) / _R
        n = V((-cos(a), -sin(a), 0)); p = V((_C.x - _R, _C.y - _R, 0)) - n * _R
    else:
        p, n = V((_C.x - _R - (s - _L1 - _LC), _C.y, 0)), V((0, -1, 0))
    wr, wb = QW.W['Wall_Right']['top'](-min(p.y, 2.65)), QW.W['Wall_Back']['top'](min(p.x, 3.15))
    t = smooth(_L1, _L1 + _LC, s)
    h = wr * (1 - t) + wb * t
    h = min(h, TOPZ - RISE * p.y - .10)
    return p, n, h + .05 + .045 * noise.noise(V((s * 2.1, 4.4, 0)))


def reach(s):
    return .56 + .18 * noise.noise(V((s * 1.7, 9.1, 0))) + .12 * exp(-((s - _L1 - _LC / 2) / .5) ** 2) - .22 * smooth(DRAPE - .55, DRAPE, s) - .20 * (1 - smooth(0, .4, s))


def back(s):
    """How much further the wall's top is from the line in the rounded corner."""
    return .24 * exp(-((s - _L1 - _LC / 2) / .24) ** 2)


def drape(s, t):
    """t: metres along the slope from the wall's inner edge, negative over its thickness."""
    p, n, h = rim(max(0.0, min(DRAPE, s)))
    if s < 0 or s > DRAPE:
        d = (V((0, 1, 0)) if s < 0 else V((-1, 0, 0))) * (s if s < 0 else s - DRAPE)
        p = p + d
    d, z_, n_ = 0.0, h, 12
    for i in range(n_):
        u = t * (i + .5) / n_
        a = .22 + .90 * smooth(-.14, .20, u)
        d += cos(a) * t / n_; z_ -= sin(a) * t / n_
    return V((p.x + n.x * d, p.y + n.y * d, z_))


# ------------------------------------------------------------------ timber
def torn(b, p, ax, up, w, h, seed, ln=(.08, .30), nw=3, nh=2, tv=.55, round_=False):
    """A broken end: the wood has split along the grain into long points."""
    rng = random.Random(seed)
    ax, up = V(ax).normalized(), V(up)
    sd = ax.cross(up).normalized(); up = sd.cross(ax).normalized()
    cells = [(i, j) for i in range(nw) for j in range(nh)]
    for i, j in cells:
        x0, x1, z0, z1 = -w / 2 + w * i / nw, -w / 2 + w * (i + 1) / nw, -h / 2 + h * j / nh, -h / 2 + h * (j + 1) / nh
        if round_ and hypot((x0 + x1) / w, (z0 + z1) / h) > 1.02:
            continue
        g = .985
        L = rng.uniform(*ln) * (1.25 if rng.random() < .25 else 1)
        c0 = V(p) + sd * (x0 + x1) / 2 * g + up * (z0 + z1) / 2 * g
        bend = sd * rng.uniform(-.05, .05) * L * 2 + up * rng.uniform(-.06, .03) * L * 2
        hw, hh = (x1 - x0) / 2 * .98, (z1 - z0) / 2 * .98
        u0 = rng.uniform(0, 3)
        rings = []
        st = rng.uniform(.03, .05 + .55 * min(.30, max(w, h)))
        for t, k in ((-st / L, .97), (.0, 1.01), (.45, rng.uniform(.62, .85)), (.80, rng.uniform(.26, .5)), (1.0, .05)):
            c = c0 + ax * (L * t) + bend * max(0, t) ** 1.7
            tw = .5 * t * rng.uniform(-1, 1)
            rings.append((L * t, [b.vert(c + (sd * cos(tw) + up * sin(tw)) * hw * k * a + (up * cos(tw) - sd * sin(tw)) * hh * k * e, tv + rng.uniform(-.15, .15)) for a, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))]))
        wd = [0, 2 * hw, 2 * hw + 2 * hh, 4 * hw + 2 * hh, 4 * hw + 4 * hh]
        for (l0, r0), (l1, r1) in zip(rings, rings[1:]):
            for m in range(4):
                f = [(u0 + l0, wd[m]), (u0 + l0, wd[m + 1]), (u0 + l1, wd[m + 1]), (u0 + l1, wd[m])]
                b.face((r0[m], r0[(m + 1) % 4], r1[(m + 1) % 4], r1[m]), f, buv=[(x - u0, y) for x, y in f], smooth=False)


def rafter_pts(x, y0, y1, n=5):
    return [deform(x, y0 + (y1 - y0) * i / n, TOPZ - RISE * (y0 + (y1 - y0) * i / n)) for i in range(n + 1)]


def timbers(M):
    out, b = [], K.buf()
    rng = random.Random(3)
    T = lambda n, pts, w, h, s, tv=.5, **k: out.append(K.timber(n, M['wood'], pts, w, h, seed=s, tv=tv, **{**dict(ch=.008, seg=.28, rough=.004, corner=1), **k})) or out[-1]
    R_ = lambda n, pts, r, s, tv=.5, N=14, **k: T(n, pts, 2 * r, 2 * r, s, tv, **{**dict(round_=N, ch=.004, seg=.24, rough=.010), **k})
    tie = R_('Tie', [(-1.05, -2.94, 3.325), (-1.045, -1.0, 3.318), (-1.055, .8, 3.322), (-1.05, 2.94, 3.325)], .122, 5, .45)
    out.append(K.clone(tie, Matrix.Translation(V((1.05, 0, 0))) @ Matrix.Rotation(pi, 4, 'Z') @ Matrix.Translation(V((1.05, 0, 0)))))
    for s, x in enumerate((-1.05, 1.05)):
        R_(f'King{s}', [(x, 0, 3.40), (x + .004, 0, 4.0), (x, 0, 4.66)], .068, 20 + s, .5, 10, up=V((0, 1, 0)))
        for q in (-1, 1):
            R_(f'Queen{s}{q}', [(x, q * YQ, 3.40), (x, q * YQ, 4.06 - .08 * (s == 1 and q == 1))], .060, 24 + 2 * s + q, .55, 10, up=V((0, 1, 0)))
            R_(f'Strut{s}{q}', [(x, q * (YQ - .02), 3.66), (x, q * .08, 4.14)], .043, 30 + 2 * s + q, .4, 8)
    R_('Ridge', [(-3.30, 0, 4.700), (-1.05, 0, 4.694), (1.05, 0, 4.698), (3.30, 0, 4.690)], .095, 11, .5)
    R_('PurlinF', [(-3.30, -YQ, 4.108), (-1.05, -YQ, 4.100), (1.05, -YQ, 4.106), (3.30, -YQ, 4.100)], .086, 12, .55)
    z = lambda x: deform(x, YQ, 4.108).z
    R_('PurlinB', [(-3.30, YQ, 4.108), (-1.05, YQ, 4.104), (.2, YQ, z(.2)), (1.05, YQ, z(1.05) - .005), (1.66, YQ + .02, z(1.66) - .05)], .086, 13, .5, caps=(True, False))
    torn(b, (1.655, YQ + .02, z(1.66) - .05), (1, .05, -.10), (0, 0, 1), .155, .155, 7, (.16, .44), 4, 4, round_=True)
    # the other half of it: one end still on the right wall, the broken one come down along it
    a, e = V((3.27, .98, 4.10)), V((2.74, 2.02, 3.00))
    R_('PurlinBroken', [a, a.lerp(e, .5) + V((0, 0, -.03)), e], .084, 14, .6, caps=(True, False))
    torn(b, e, e - a, (0, 0, 1), .150, .150, 8, (.20, .56), 4, 4, round_=True)
    # the plate on the back wall, broken off where the top has washed out
    R_('PlateB', [(1.05, 2.79, 3.52), (1.50, 2.78, 3.47), (1.84, 2.74, 3.36)], .078, 15, .5, N=12, caps=(False, False))
    torn(b, (1.835, 2.742, 3.362), (.9, -.10, -.30), (0, 0, 1), .138, .138, 9, (.12, .34), 4, 4, round_=True)
    # rafters: eight different ones, lying in turn; those at the hole each have their own fate
    masters = [T(f'Rafter{i}', rafter_pts(-3.325 + PITCH * (i + 1), .03, 3.27, 4), .056 + .004 * (i % 3), .066, 100 + i, (.35, .6, .45, .7, .5, .3, .62, .48)[i], seg=.5) for i in range(8)]
    x0 = [-3.325 + PITCH * (i + 1) for i in range(8)]
    for k in range(9, N_R):
        x = -3.325 + PITCH * k
        if x < .30:
            i = rng.randrange(8)
            out.append(K.clone(masters[i], Matrix.Translation(V((x - x0[i], 0, 0)))))
    for k in range(1, N_R):
        x = -3.325 + PITCH * k
        i = rng.randrange(8)
        out.append(K.clone(masters[i], Matrix.Translation(V((x, 0, 0))) @ Matrix.Rotation(pi, 4, 'Z') @ Matrix.Translation(V((-x0[i], 0, 0)))))
    for k in range(1, N_R):
        x = -3.325 + PITCH * k
        if x < .30:
            continue
        ys = [.03 + 3.24 * i / 160 for i in range(161)]
        y1 = next((y for y in ys if in_hole(x, y)), None)
        wd, tv = .055 + .006 * rng.random(), rng.uniform(.3, .75)
        y1_ = y1 + rng.uniform(-.06, .16) if y1 else 3.27
        pts = rafter_pts(x, .03, y1_, max(2, int(y1_ / .3)))
        T(f'RafterB{k}', pts, wd, .066, 200 + 5 * k, tv, seg=.3, caps=(True, y1 is None))
        if y1:
            torn(b, pts[-1], pts[-1] - pts[-2], (0, 0, 1), wd * .96, .063, 300 + k * 3, (.07, .30), tv=tv)
    # broken pieces that hang by a nail or a splinter from the hole's upper edge
    for i, (x, out_, dr, L) in enumerate(((1.45, .10, (.16, .30, -.80), .62), (1.90, .04, (.10, .42, -.74), .86), (2.15, .0, (-.20, .24, -.82), .50), (2.62, .05, (-.26, .44, -.74), .78), (2.86, .0, (.10, .30, -.86), .56))):
        y = next(y / 100 for y in range(1, 330) if in_hole(x, y / 100)) - .04 + out_
        p = deform(x, y, TOPZ - RISE * y - .066)
        d = V(dr).normalized(); q = p + d * L
        wd, tv = .050 + .008 * rng.random(), rng.uniform(.35, .8)
        T(f'Hanging{i}', [p - d * .14, p.lerp(q, .5) + V((.008, 0, .006)), q], wd, .062, 500 + i, tv, seg=.3, caps=(True, False), up=V((.3, .5, .6)))
        torn(b, q, d, (.3, .5, .6), wd * .96, .060, 520 + i, (.12, .36), tv=tv)
    # rafters that came down with the tiles: they lie under them over the wall, torn ends hanging into the room
    for i in range(11):
        s = .16 + (DRAPE - .34) * i / 10 + rng.uniform(-.06, .06)
        L = reach(s) + rng.uniform(.02, .34)
        a0, a1 = drape(s, -.10 - back(s)), drape(s + rng.uniform(-.10, .10), .46)
        d = (a1 - a0).normalized()
        a0 = a0 - V((0, 0, .060))
        q = a0 + d * (.14 + back(s) + L)
        a0 = a0 - d * .10
        wd, tv = .050 + .008 * rng.random(), rng.uniform(.35, .8)
        T(f'Slid{i}', [a0, a0.lerp(q, .5) + V((0, 0, .012)), q], wd, .060, 540 + i, tv, seg=.3, caps=(True, False))
        torn(b, q, d, (0, 0, 1), wd * .96, .058, 560 + i, (.10, .34), tv=tv)
    out.append(K.P.outward(b.obj('Torn', M['torn'], 30)))
    return out


# ------------------------------------------------------------------ tiles
def tile(b, M, full, seed, tv, moss, cover=False, seg=4, W=.212, sag=.044, t=.012, broken=0.0):
    """One curved tile: x across, y from its head down the slope, z up. Same corners for every one of a kind, so they can share their pictures."""
    rng = random.Random(seed)
    s = -1 if not cover else 1
    w = W * rng.uniform(.97, 1.03)
    L = LT * (1 - broken * rng.uniform(.2, .6))
    skew = broken * rng.uniform(-.5, .5)
    f0 = rng.uniform(0, 9)
    def q(i, j, lay):
        x = (i / seg - .5) * w * (1 - .05 * (1 - j) * (1 if not cover else -1))
        y = L * j * (1 + (skew * (i / seg - .5) * 2 if j else 0)) + (broken * .05 * noise.noise(V((i * 1.9, seed, 1))) if j else 0)
        z = s * sag * (1 - (2 * x / w) ** 2) + .0022 * noise.noise(V((i * .9 + f0, j * 2, seed)))
        return M @ V((x, y, z + (t if lay else 0)))
    a = [[b.vert(q(i, j, 0), tv, moss=moss) for j in (0, 1)] for i in range(seg + 1)]
    h = [(b.vert(q(i, 0, 0), tv, moss=moss), b.vert(q(i, 0, 1), tv, moss=moss)) for i in range(seg + 1)]
    c = w * 1.08 / seg
    for i in range(seg):
        g = [(i * c, 0), ((i + 1) * c, 0), ((i + 1) * c, L), (i * c, L)]
        b.face((a[i][0], a[i][1], a[i + 1][1], a[i + 1][0]), [g[0], g[3], g[2], g[1]], buv=[g[0], g[3], g[2], g[1]])
        g = [(i * c, -t), (i * c, 0), ((i + 1) * c, 0), ((i + 1) * c, -t)]
        b.face((h[i][1], h[i][0], h[i + 1][0], h[i + 1][1]), g, buv=g)
    if full:
        o = [[b.vert(q(i, j, 1), tv, moss=moss) for j in (0, 1)] for i in range(seg + 1)]
        e = [(b.vert(q(i, 1, 0), tv, moss=moss), b.vert(q(i, 1, 1), tv, moss=moss)) for i in range(seg + 1)]
        for i in range(seg):
            g = [(1 + i * c, 0), (1 + (i + 1) * c, 0), (1 + (i + 1) * c, L), (1 + i * c, L)]
            b.face((o[i][0], o[i + 1][0], o[i + 1][1], o[i][1]), g, buv=g)
            g = [(1 + i * c, L), (1 + (i + 1) * c, L), (1 + (i + 1) * c, L + t), (1 + i * c, L + t)]
            b.face((e[i][1], e[i + 1][1], e[i + 1][0], e[i][0]), g, buv=g)
        for i, sg in ((0, 1), (seg, -1)):
            z_ = [b.vert(b.v[k], tv, moss=moss) for k in (a[i][0], o[i][0], o[i][1], a[i][1])]
            g = [(2 + .1 * (i > 0), 0), (2 + .1 * (i > 0) + t, 0), (2 + .1 * (i > 0) + t, L), (2 + .1 * (i > 0), L)]
            b.face(z_ if sg > 0 else z_[::-1], g if sg > 0 else g[::-1], buv=g if sg > 0 else g[::-1], smooth=False)


def frame(x, y, side, dz):
    """Where a tile whose head lies at (x, y) sits: side 1 the back slope, -1 the front."""
    z = lambda yy: TOPZ + .036 - RISE * yy + dz
    f = (lambda xx, yy: deform(xx, yy, z(yy))) if side > 0 else (lambda xx, yy: V((-xx, -yy, z(yy))))
    return seat(f(x, y), f(x + .05, y), f(x, y + .08))


def seat(o, ax, ay):
    X, Y = (ax - o).normalized(), (ay - o).normalized()
    Z = X.cross(Y).normalized(); X = Y.cross(Z).normalized()
    Y = (Y + Z * (.012 / EXPO)).normalized(); Z = X.cross(Y).normalized()                    # its tail lies on the next one's head
    return Matrix((( X.x, Y.x, Z.x, o.x), (X.y, Y.y, Z.y, o.y), (X.z, Y.z, Z.z, o.z), (0, 0, 0, 1)))


def near_hole(x, y):
    return any(in_hole(x + a, y + e) for a, e in ((.42, 0), (.3, .3), (0, .42), (-.1, .42), (.42, -.1)))


def turn(rng, a):
    return Matrix.Translation(V((rng.uniform(-.030, .030) * a, rng.uniform(-.040, .040) * a, rng.uniform(0, .018) * a))) @ Matrix.Rotation(rng.uniform(-.28, .28) * a, 4, 'Z') @ Matrix.Rotation(rng.uniform(-.13, .13) * a, 4, 'X') @ Matrix.Rotation(rng.uniform(-.18, .18) * a, 4, 'Y')


def tiles(M):
    bl, bf = K.buf(), K.buf()
    rng = random.Random(8)
    shade = lambda: max(0.0, min(1.0, rng.gauss(.45, .17)))
    n_l = n_f = 0
    rows = int(3.27 / (EXPO * cos(atan(RISE)))) + 1
    dy = EXPO * cos(atan(RISE))
    for side in (1, -1):
        for c in range(N_R):
            x = -3.325 + PITCH * (c + .5)
            for r in range(rows):
                y = .03 + r * dy
                sd = (c * 97 + r) * 2 + (side > 0)
                moss = .5 * smooth(0, 3.2, y) + .2
                jit = Matrix.Translation(V((rng.uniform(-.006, .006), rng.uniform(-.008, .008), rng.uniform(0, .002)))) @ Matrix.Rotation(rng.uniform(-.035, .035), 4, 'Z')
                if side < 0 or not (in_hole(x, y) or near_hole(x, y)):
                    tile(bl, frame(x, y, side, 0.0) @ jit, False, sd, shade(), moss); n_l += 1
                    continue
                for cover in (False, True):
                    xx = x + (PITCH / 2 if cover else 0)
                    if xx > 3.44 or in_hole(xx, y + LT * .6) or in_hole(xx, y):
                        continue
                    J = turn(rng, .30)
                    tile(bf, frame(xx, y, 1, .050 if cover else 0.0) @ J, True, sd + 7000 * cover, shade(), moss, cover, broken=1.0 if rng.random() < .07 else 0.0); n_f += 1
    # the ones that slid: rows over the wall tops, every tail on the next one's head
    for layer in (0, 1, 2):
        cols = int(DRAPE / .215) + 1
        for c in range(cols + 1):
            s = -.06 + (c + (.5 if layer == 1 else .0 if not layer else rng.uniform(0, 1))) * .215
            t = reach(s) - LT + rng.uniform(-.05, .07)
            r = 0
            while t > -.34 - back(s):
                if rng.random() > (.06, .10, .72)[layer]:
                    o, ax, ay = drape(s, t), drape(s + .05, t), drape(s, t + .08)
                    F = seat(o, ax, ay)
                    F.translation = o + F.to_3x3() @ V((0, 0, .030 + (.0, .046, .085)[layer]))
                    a = (.55, 1.0, 1.9)[layer]
                    tile(bf, F @ turn(rng, a), True, 20000 + 400 * c + 10 * r + layer, shade(), rng.uniform(.3, .95), layer == 1, broken=1.0 if rng.random() < .16 * a else 0.0); n_f += 1
                t -= EXPO * rng.uniform(.95, 1.2); r += 1
    # loose ones on the edge of the hole, tipping in
    for i in range(12):
        x = 1.30 + 1.75 * i / 11 + rng.uniform(-.05, .05)
        y = next((y / 100 for y in range(1, 330) if in_hole(x, y / 100)), None)
        if y is None:
            continue
        p = deform(x, y - .10, TOPZ + .05 - RISE * y)
        M_ = Matrix.Translation(p) @ Matrix.Rotation(rng.uniform(-.6, .6), 4, 'Z') @ Matrix.Rotation(-rng.uniform(.45, .95), 4, 'X')
        tile(bf, M_, True, 9000 + i, shade(), .7, False, broken=1.0 if i % 3 else 0.0); n_f += 1
    light, full = bl.obj('TilesPlain', M['tile'], 50), bf.obj('TilesWhole', M['tile'], 50)
    P.repeat(light, len(light.data.loops) // n_l, 64)
    P.repeat(full, len(full.data.loops) // n_f, 56)
    # the upper layer where only the light must not come through
    out, ms = [], []
    for side in (1, -1):
        for c in range(N_R + 1):
            x = -3.325 + PITCH * c
            y1 = 3.27
            if side > 0:
                y1 = next((y / 50 for y in range(1, 165) if in_hole(x, y / 50) or near_hole(x, y / 50)), 3.27)
            if y1 < .2:
                continue
            f = (lambda y: deform(x, y, TOPZ + .086 - RISE * y)) if side > 0 else (lambda y: V((-x, -y, TOPZ + .086 - RISE * y)))
            b = K.buf()
            n = 4
            K.grid(b, lambda i, j: f(.02 + (y1 - .02) * j / n) + V(((i / 4 - .5) * .19 * side, 0, .044 * (1 - (i / 2 - 1) ** 2))), 4, n, lambda i, j: (i * .055, 3.2 * j / n), lambda i, j: (i * .055, 3.2 * j / n), .45, small=.30, flip=False)
            o = b.obj(f'Upper{side}{c}', M['tile'], 60)
            if len(ms) < 3 and y1 > 3.2:
                ms.append(o)
            elif ms:
                o['uv_master'] = ms[c % len(ms)].name
            out.append(o)
    b = K.buf()
    K.grid(b, lambda i, j: V((-3.33 + 6.66 * j / 8, .13 * cos(pi * i / 5), 4.86 + .085 * sin(pi * i / 5))), 5, 8, lambda i, j: (i * .07, 6.66 * j / 8), lambda i, j: (i * .07, 6.66 * j / 8), .4, small=.3)
    out.append(b.obj('RidgeCap', M['tile'], 60))
    return [light, full] + out


def roof():
    M = dict(wood=MM.wood('RoofWood', base=(.112, .078, .052), foot=None, weather=.35, checks=.9, along=1.0, across=.5, grime=.45, smoke=.30), torn=MM.wood('TornWood', base=(.172, .126, .088), foot=None, weather=.35, checks=.6, along=.5, across=.25),
             tile=MM.rooftile('RoofTile', .8, 1.20))
    tm, tl = timbers(M), tiles(M)
    lo = min(v.co.z for o in tm + tl for v in o.data.vertices)
    for o in tm + tl:
        o.data.transform(Matrix.Translation(V((0, 0, -lo))))
    return dict(name_zh='塌了一角的屋頂（7 × 6 m）', note='兩榀屋架、五根桁、每 24 公分一根椽，瓦一片片仰放在椽子之間；後面右角塌了：桁條折斷、斷口劈成長尖，瓦滑下來疊在兩道牆頭，斷椽垂在洞邊。從洞看得到天。QN06、QN07 共用。',
                origin='房間中心；往上抬 mountOffsetZ 就是房間裡的高度', reference=REF, groups={'Timber': tm, 'Tiles': tl}, atlas={'Timber': 2048, 'Tiles': 2048}, sharpen={'Timber': .5, 'Tiles': .4},
                sharpen_normal={'Timber': .3, 'Tiles': .3}, ao_floor={'Timber': .25, 'Tiles': .22}, hung=True, boxes=None, info=dict(mountOffsetZ=round(lo, 4)),
                close=[((-.6, -1.6, 1.6 - lo), (1.9, 2.0, 3.55 - lo)), ((1.1, .5, 1.6 - lo), (2.3, 2.2, 3.6 - lo)), ((-.8, -.8, 1.6 - lo), (-1.4, 1.9, 3.9 - lo))])


ITEMS = dict(RoofBroken=roof)
