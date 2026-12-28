"""GD39 fishing gear by the stream (C, 12/21 A2 pack): a bamboo rod wedged in a cleft of stones, a woven fish creel, a small low stool.

It stands on the big stream rock (place 7 of the plan); the rock is the core team's, only the few loose stones that hold the rod are here.
The water is to the right (+x): rod and line lean out that way. The line is wound up on the rod, nothing hangs into the water, because how
far down the water lies is not known; Socket_LineTip marks the rod's tip for whoever wants to let a line down.
Reference: art/references/GD39 (group 2, creel 1, stool and rod 1). Concept picture W1 shows the bank only.
"""
from math import sin, cos, pi, sqrt, atan2
import random
from mathutils import Vector, Quaternion, noise
import gd_mats as G
import gd_parts as P
import gd23
import gd30 as T

V = Vector
# ------------------------------------------------------------------ measures (metres)
SX = -1.040                                              # the stool's middle
SL, SW, SH, ST = 0.380, 0.212, 0.235, 0.052              # seat length, width, height of its top, thickness
CX, CY = -0.590, 0.010                                   # the creel's middle
CH = 0.330                                               # its height
BUTT, TIP = V((-0.262, 0.010, 0.036)), V((1.232, 0.050, 1.462))
RB, RT = 0.0172, 0.0032                                  # the rod's radius at the butt and at the tip


# ------------------------------------------------------------------ the creel
PROF = [(0.020, 0.0985), (0.030, 0.1040), (0.050, 0.1125), (0.080, 0.1225), (0.115, 0.1300), (0.150, 0.1335), (0.180, 0.1320), (0.205, 0.1255), (0.226, 0.1150),
        (0.245, 0.0980), (0.262, 0.0815), (0.276, 0.0725), (0.290, 0.0705), (0.305, 0.0745), (0.319, 0.0825)]
Z1, Z2 = 0.222, 0.272                                    # the two hoops: on the shoulder, round the neck


def radius(z):
    """Half width at height z (Catmull-Rom through PROF)."""
    z = min(max(z, PROF[0][0]), PROF[-1][0])
    k = next(i for i in range(len(PROF) - 1) if z <= PROF[i + 1][0] + 1e-9)
    p = [PROF[max(0, k - 1)], PROF[k], PROF[k + 1], PROF[min(len(PROF) - 1, k + 2)]]
    t = (z - p[1][0]) / (p[2][0] - p[1][0])
    m1 = (p[2][1] - p[0][1]) / (p[2][0] - p[0][0]) * (p[2][0] - p[1][0])
    m2 = (p[3][1] - p[1][1]) / (p[3][0] - p[1][0]) * (p[2][0] - p[1][0])
    return (2 * t ** 3 - 3 * t * t + 1) * p[1][1] + (t ** 3 - 2 * t * t + t) * m1 + (-2 * t ** 3 + 3 * t * t) * p[2][1] + (t ** 3 - t * t) * m2


def wall(a, z, off=0.0):
    """A point of the creel's wall: square at the bottom, round from the belly up, a little out of true."""
    n = 2.0 + 5.0 * max(0.0, 1 - (z - 0.02) / 0.115) ** 1.6
    c, s = cos(a), sin(a)
    r = radius(z) / (abs(c) ** n + abs(s) ** n) ** (1 / n)
    if n > 2.02:                                          # its corners are bent, not sharp
        r = min(r, radius(z) * (1.0 + 0.27 * min(1.0, (n - 2) / 4)))
    r += 0.0022 * noise.noise(V((c * 1.4 + 3, s * 1.4, z * 7))) + 0.0016 * noise.noise(V((c * 3, s * 3 + 7, z * 14))) + off
    return V((CX + r * c + 0.010 * (z / CH) ** 2, CY + r * s, z))


def wall_n(a, z):
    e = 0.004
    u, w = wall(a + e / 0.1, z) - wall(a - e / 0.1, z), wall(a, z + e) - wall(a, z - e)
    return u.cross(w).normalized()


def shell(name, mat, z0, z1, n, seg, rows, off=0.0, inside=False, tv=0.5):
    """A stretch of the wall. GrainUV in weave cells: n round, and upwards as many as keep the cells square.
    One rectangle of the atlas, so the lower levels can leave out rows and columns (grid_lods)."""
    b = P.Buf()
    w = 2 * pi * max(radius(z0 + (z1 - z0) * i / rows) for i in range(rows + 1)) / seg
    q, s, prev, pz = 0.0, 0.0, None, None
    A0 = pi / 2                                           # the seam is at the back
    for i in range(rows + 1):
        z = z0 + (z1 - z0) * i / rows
        ring = [b.vert(wall(A0 + 2 * pi * k / seg, z, off), tv) for k in range(seg)]
        if prev:
            zm = (z + pz) / 2
            ds = sqrt((z - pz) ** 2 + (radius(z) - radius(pz)) ** 2)
            r = radius(zm) * (1.0 + 0.10 * max(0.0, 1 - (zm - 0.02) / 0.10))
            q1, s1 = q + ds * n / (2 * pi * r), s + ds
            for k in range(seg):
                k2 = (k + 1) % seg
                u0, u1 = n * k / seg, n * (k + 1) / seg
                f, g = (prev[k], prev[k2], ring[k2], ring[k]), [(u0, q), (u1, q), (u1, q1), (u0, q1)]
                m = [((k - seg / 2) * w, s), ((k + 1 - seg / 2) * w, s), ((k + 1 - seg / 2) * w, s1), ((k - seg / 2) * w, s1)]
                b.face(f[::-1] if inside else f, g[::-1] if inside else g, buv=m[::-1] if inside else m, small=0.55 if inside else 1.0)
            q, s = q1, s1
        prev, pz = ring, z
    return b.obj(name, mat, 0)


def weave_z(y, z0=0.020, z1=Z1, n=60, rows=18):
    """The height of row y of the body's weave: what shell() counts upwards, the other way round."""
    q, pz = 0.0, z0
    for i in range(1, rows + 1):
        z = z0 + (z1 - z0) * i / rows
        zm = (z + pz) / 2
        d = sqrt((z - pz) ** 2 + (radius(z) - radius(pz)) ** 2) * n / (2 * pi * radius(zm) * (1.0 + 0.10 * max(0.0, 1 - (zm - 0.02) / 0.10)))
        if q + d >= y:
            return pz + (z - pz) * (y - q) / d
        q, pz = q + d, z
    return z1


def floor(name, mat, z, n, seg, off, up=True):
    """The creel's bottom, seen through the mouth (up) or from below."""
    b = P.Buf()
    c = b.vert(wall(0, z) * 0 + V((CX, CY, z)), 0.5)
    ring = [wall(pi / 2 + 2 * pi * k / seg, max(z, PROF[0][0]), off) for k in range(seg)]
    ids = [b.vert((p.x, p.y, z), 0.5) for p in ring]
    k_ = n / (2 * pi * 0.11)
    g = lambda i: ((b.v[i][0] - CX) * k_, (b.v[i][1] - CY) * k_)
    for k in range(seg):
        f = (c, ids[k], ids[(k + 1) % seg])
        f = f if up else f[::-1]
        b.face(f, [g(i) for i in f], buv=[b.v[i][:2] for i in f], small=0.55)
    return b.obj(name, mat, 0)


def strap(b, pts, out, w, t, tv=0.5, u0=0.0, close=False):
    """A flat split of cane laid along pts: a low ridge 2 half-widths wide, `out` the direction it faces at every point."""
    n = len(pts)
    q_ = w[0] if type(w) is list else w
    u, prev, first = u0, None, None                       # an open one ends in a torn point
    for i in range(n + 1 if close else n):
        p = V(pts[i % n])
        d = (V(pts[(i + 1) % n]) - V(pts[(i - 1) % n])) if close else (V(pts[min(i + 1, n - 1)]) - V(pts[max(i - 1, 0)]))
        o = V(out[i % n]).normalized()
        s = d.normalized().cross(o).normalized() * (w[i] if type(w) is list else w) / 2
        if i:
            u += (p - V(pts[(i - 1) % n])).length
        ring = first if close and i == n else [b.vert(p, tv)] * 3 if not close and i == n - 1 else [b.vert(p - s, tv), b.vert(p + o * t, tv), b.vert(p + s, tv)]
        first = first or ring
        if prev:
            for k in range(3):
                k2 = (k + 1) % 3
                q0, q1 = (k * q_ / 2, (k + 1) * q_ / 2) if k < 2 else (q_, q_ * 1.6)
                g = [(prev[1], q0), (prev[1], q1), (u, q1), (u, q0)]
                b.face((prev[0][k], prev[0][k2], ring[k2], ring[k]), g, buv=[(x - u0, y) for x, y in g], small=1.0 if k < 2 else 0.4)
        prev = (ring, u)
    if not close:
        b.face(first, smooth=False, buv=[(0.0, 0.0), (0.0, q_ / 2), (0.001, q_)])


def split(b, pts, out, rz, ro, tv=0.5, u0=0.0, seed=0.0):
    """A closed hoop of split cane: rz half its height, ro half its thickness, flatter behind, not quite even along its length."""
    n, prev, first, u = len(pts), None, None, u0
    w = pi * (rz + ro) / 7
    for i in range(n + 1):
        p, o = V(pts[i % n]), V(out[i % n]).normalized()
        t = (V(pts[(i + 1) % n]) - V(pts[(i - 1) % n])).normalized()
        s = o.cross(t).normalized()
        if i:
            u += (p - V(pts[(i - 1) % n])).length
        if i == n:
            ring = first
        else:
            k_ = 1 + 0.10 * noise.noise(V((i * 0.55, seed, 0.3)))
            ring = []
            for k in range(7):
                a = 2 * pi * k / 7
                ring.append(b.vert(p + s * rz * k_ * cos(a) + o * ro * k_ * sin(a) * (1.0 if sin(a) > 0 else 0.62), tv))
        first = first or ring
        if prev:
            for k in range(7):
                g = [(prev[1], k * w), (u, k * w), (u, (k + 1) * w), (prev[1], (k + 1) * w)]
                b.face((prev[0][k], ring[k], ring[(k + 1) % 7], prev[0][(k + 1) % 7]), g, buv=[(x - u0, y) for x, y in g])
        prev = (ring, u)


def fray(b, path, r, n, seed, k_=1.0):
    """Straws that have worked loose from a rope: thin spikes, most of them lying nearly along it."""
    rng = random.Random(seed)
    for k in range(n):
        i = rng.randrange(1, len(path) - 1)
        p, t = V(path[i]).lerp(V(path[i + 1]), rng.random()), (V(path[i + 1]) - V(path[i - 1])).normalized() * rng.choice((-1, 1))
        o = t.orthogonal().normalized()
        o.rotate(Quaternion(t, rng.uniform(0, 2 * pi)))
        s, ln = t.cross(o), rng.uniform(0.005, 0.013) * k_
        q = p + o * r * 0.80
        e = q + o * ln * rng.uniform(0.25, 0.65) + t * ln
        w = 0.00045 * k_
        ids = [b.vert(x, 0.5) for x in (q + s * w, q - s * w, q + o * w * 1.4 - t * w, e)]
        for c in ((0, 1, 3), (1, 2, 3), (2, 0, 3)):
            g = [(0.01 * k + (ln if j == 3 else 0.0), 0.0004 * j) for j in c]
            b.face([ids[j] for j in c], g, buv=[(ln if j == 3 else 0.0, 0.0006 * m) for m, j in enumerate(c)])


def creel(M):
    out = []
    out.append(shell('CreelBody', M['weave'], 0.020, Z1, 60, 48, 18))
    out.append(shell('CreelNeck', M['neck'], Z1, 0.319, 48, 48, 12))
    out.append(shell('CreelInside', M['inside'], 0.024, 0.319, 56, 32, 14, -0.0040, True))
    out.append(floor('CreelFloor', M['inside'], 0.026, 56, 32, -0.0040))
    out.append(floor('CreelBase', M['inside'], 0.020, 56, 24, 0.0, False))
    # ---- the lip: a split cane outside, one inside, one lying on top of the ends, all bound together
    b, n = P.Buf(), 40
    zl = 0.3185
    ang = [2 * pi * k / n for k in range(n)]
    rad = [V((cos(a), sin(a), 0)) for a in ang]
    for off, z, rz, ro, tv, u, sg in ((0.0050, zl - 0.0020, 0.0086, 0.0042, 0.60, 0.0, 1), (-0.0080, zl - 0.0015, 0.0080, 0.0040, 0.40, 0.7, -1), (-0.0014, zl + 0.0064, 0.0044, 0.0052, 0.52, 1.3, 1)):
        split(b, [wall(a, 0.319, off + 0.0007 * sin(5 * a + u)) + V((0, 0, z - 0.319 + 0.0008 * sin(3 * a + u))) for a in ang], [q * sg for q in rad], rz, ro, tv, u, u)
    # ---- hoops: a half-round split outside
    for z, rz, ro, tv, u in ((Z1, 0.0066, 0.0040, 0.62, 0.2), (Z2, 0.0058, 0.0036, 0.52, 1.1)):
        split(b, [wall(a, z, 0.0034) for a in ang], rad, rz, ro, tv, u, u + 3)
    # ---- the frame under it: four sticks between the feet
    for k in range(4):
        a0, a1 = pi / 4 + k * pi / 2, pi / 4 + (k + 1) * pi / 2
        p, q = wall(a0, 0.020, -0.012), wall(a1, 0.020, -0.012)
        P.tube(b, [V((x.x, x.y, 0.0165)) for x in (p, p.lerp(q, .33), p.lerp(q, .66), q)], 0.0058, 6, 0.3, 0.4 * k, ref=(0, 0, 1))
    out.append(P.outward(b.obj('CreelCanes', M['cane'], 0)))
    # ---- bindings: every one the same mesh
    s, cnt, rng = P.Buf(), 0, random.Random(5)

    def bind(a, z, held, w, slant=0.0):                  # drawn tight round the canes it holds: (out, up, half height, half thickness)
        nonlocal cnt
        m = 10
        c, e = wall(a, z), V((cos(a), sin(a), 0))
        t = V((-sin(a), cos(a), 0))
        pts, nr = [], []
        for i in range(m):
            f = 2 * pi * i / m
            x, y = cos(f), sin(f)
            q = max(((ox + ro * ro * x / sqrt((ro * x) ** 2 + (rz * y) ** 2), oz + rz * rz * y / sqrt((ro * x) ** 2 + (rz * y) ** 2)) for ox, oz, rz, ro in held), key=lambda q: q[0] * x + q[1] * y)
            pts.append(c + e * (q[0] + 0.0003 * x) + V((0, 0, q[1] + 0.0003 * y)) + t * slant * y)
            nr.append(e * x + V((0, 0, y)))
        strap(s, pts, nr, w, 0.0011, rng.uniform(.35, .75), rng.uniform(0, 2), close=True)
        cnt += 1
    k_ = 11
    for k in range(k_):                                  # the lip: pairs, slanting
        a = 2 * pi * (k + rng.uniform(-.08, .08)) / k_
        for d in (-1, 1):
            bind(a + d * 0.046, 0.319, [(0.0050, zl - 0.3210, 0.0087, 0.0043), (-0.0080, zl - 0.3205, 0.0081, 0.0041), (-0.0014, zl - 0.3126, 0.0045, 0.0053)], 0.0066, 0.0028)
    for z, rz, ro, k_ in ((Z1, 0.0066, 0.0040, 7), (Z2, 0.0058, 0.0036, 6)):
        for k in range(k_):
            a = 2 * pi * (k + 0.3 + rng.uniform(-.06, .06)) / k_
            for d in (-1, 1):
                bind(a + d * 0.0030 / radius(z), z, [(0.0034, 0.0, rz * 1.04, ro * 1.04)], 0.0046)
    o = s.obj('CreelBindings', M['cane'], 60)
    out.append(P.repeat(P.outward(o), len(o.data.loops) // cnt, 14))
    # ---- ends of the broken strips, where the weave says they are: strips 21 and 22 of the one lean, gone round crossing 36 (G.weave's broken)
    w = P.Buf()
    for k, (p, r, sg, ln, lift, curl) in enumerate(((32.6, 21.5, 1, 2.9, 0.0075, 0.16), (39.4, 21.5, -1, 1.6, 0.0050, -0.10), (34.2, 22.5, 1, 1.2, 0.0035, -0.10), (37.8, 22.5, -1, 1.9, 0.0085, 0.22))):
        pts, nr, wd = [], [], []
        for i in range(7):
            t = i / 6
            p_ = p + sg * (-0.5 + (ln + 0.5) * t)
            x, y = (p_ + r + curl * t * t) / 2, (p_ - r - curl * t * t) / 2
            a, z = pi / 2 + 2 * pi * x / 60, weave_z(y)
            pts.append(wall(a, z, 0.0012 + lift * max(0.0, t - 0.15) ** 1.5)); nr.append(wall_n(a, z))
            wd.append(0.0088 * (1.0 if t < 0.70 else 1.0 - 0.45 * (t - 0.70) / 0.30))
        strap(w, pts, nr, wd, 0.0007, 0.40 + 0.08 * k, 0.4 * k)
    out.append(P.outward(w.obj('CreelLoose', M['cane'], 60)))
    # ---- feet
    for k in range(4):
        a = pi / 4 + k * pi / 2
        c = wall(a, 0.022, -0.0130)
        up = V((cos(a), sin(a), 0))
        f = P.Buf()                                       # a stub of thick cane, trodden a little wider at the bottom
        P.tube(f, [(c.x, c.y, 0.0), (c.x, c.y, 0.004), (c.x, c.y, 0.018), (c.x, c.y, 0.034)], lambda t: (0.0122, 0.0128, 0.0118, 0.0114)[round(t * 3)], 9, 0.42 + 0.05 * k, 0.37 * k, caps=True)
        out.append(P.outward(f.obj(f'CreelFoot{k}', M['foot'], 50)))
    # ---- the sling: tied to the neck hoop left and right, fallen down over the front
    r, ro = 0.0052, P.Buf()
    aL, aR = pi * 1.04, pi * 1.93                         # left knot, right knot (front is 1.5 pi)
    N = 34
    path = []
    for i in range(N + 1):
        t = i / N
        a = aL + (aR - aL) * (t + 0.035 * sin(2 * pi * t))
        z = 0.262 - 0.196 * (1 - abs(2 * t - 0.93) ** 2.3 / (0.93 if t < .465 else 1.07) ** 2.3)
        z = min(z, 0.262)
        zz = [z + 0.006 * j for j in range(int((0.262 - z) / 0.006) + 1)] or [z]
        rr = max((wall(a, max(q, 0.02)).to_2d() - V((CX, CY))).length for q in zz)           # it hangs from the belly, it does not follow it in again
        rr += r + 0.0030 + 0.004 * sin(pi * t) ** 2
        path.append(V((CX + rr * cos(a), CY + rr * sin(a), z)))
    for _ in range(3):
        path = [path[0]] + [(p + q * 2 + w) / 4 for p, q, w in zip(path, path[1:], path[2:])] + [path[-1]]
    P.rope(ro, path, r, 7, 0.5, 0.1)
    for k, a in enumerate((aL, aR)):
        c, e = wall(a, Z2), V((cos(a), sin(a), 0))
        T.knot(ro, c + e * 0.0148 - V((0, 0, 0.0022)), e, 31 + k, 0.0121, 0.62)
        T.knot(ro, c + e * 0.0136 - V((0, 0, 0.0145)), e, 35 + k, 0.0094, 1.15)
        T.ends(ro, c + e * 0.0170 - V((0, 0, 0.010)), e, 41 + k, 2, 0.042, 0.0040)
    fray(ro, path, r, 46, 7)
    out.append(P.outward(ro.obj('CreelSling', M['hemp'], 0)))
    return out


def creel_lods(m):
    """The woven faces, canes, bindings and the sling keep their rows and columns, only fewer of them: a decimator smears the weave.
    The inside keeps every row at the neck, or it comes through the waist."""
    ev = lambda n, k: [(i, (i + k) % n) for i in range(0, n, k)]
    three = [(0, 2), (2, 5), (5, 0)]
    ring = [(0, 1), (1, 2), (2, 0)]
    return P.grid_lods(m, {
        (912, 1728): dict(cols=48, rows=(list(range(0, 19, 2)), [0, 3, 6, 10, 14, 18]), pairs=(ev(48, 2), ev(48, 3))),
        (624, 1152): dict(cols=48, rows=(list(range(0, 13, 2)), [0, 3, 6, 9, 12]), pairs=(ev(48, 2), ev(48, 3))),
        (480, 896): dict(cols=32, rows=([0, 2, 4, 6, 8, 9, 10, 11, 12, 13, 14], [0, 4, 8, 9, 10, 11, 12, 13, 14]), pairs=(ev(32, 2), ev(32, 2))),
        (33, 32): dict(cols=32, fan=True, pairs=(ev(32, 2), ev(32, 2))),
        (25, 24): dict(cols=24, fan=True, pairs=(ev(24, 1), ev(24, 2))),
        (280, 560): dict(cols=7, rows=(list(range(0, 40, 2)), [5 * i // 2 for i in range(16)]), pairs=(ev(7, 1), [(0, 2), (2, 4), (4, 6), (6, 0)]), closed=True),   # as many sides as the neck has
        (245, 476): dict(cols=7, rows=(list(range(0, 35, 2)), [0, 3, 6, 9, 12, 15, 17, 19, 22, 25, 28, 31, 34]), pairs=(ev(7, 1), three)),
        (4, 3): dict(drop=(False, True)),                 # loose straws
        (30, 60): dict(cols=3, rows=([0, 2, 4, 5, 7, 9], [0, 2, 4, 6, 8]), pairs=(ring, [(0, 2)]), closed=True),
    }, (0.5, 0.18))


def line_lods(m):
    """Thinner cords, not the ribbon a decimator makes of one."""
    ev = lambda n: [(i, (i + 1) % n) for i in range(n)]
    three = [(0, 2), (2, 3), (3, 0)]
    return P.grid_lods(m, {
        (545, 1080): dict(cols=5, rows=(list(range(0, 109, 2)), list(range(0, 109, 2))), pairs=(ev(5), three)),      # six to a turn: with four it cuts through the rod
        (245, 480): dict(cols=5, rows=(list(range(0, 49, 2)), list(range(0, 49, 3))), pairs=(ev(5), three)),
        (100, 192): dict(cols=4, rows=(list(range(0, 25, 1)), list(range(0, 25, 3))), pairs=([(0, 1), (1, 2), (2, 0)], [(0, 1), (1, 2), (2, 0)])),
        (45, 90): dict(cols=5, rows=([0, 2, 4, 6, 8], [0, 3, 6]), pairs=(ev(5), three), closed=True),
        (4, 3): dict(drop=(True, True)),
        (28, 48): dict(cols=4, rows=([0, 2, 4, 6], [0, 3, 6]), pairs=(ev(4), [(0, 1), (1, 2), (2, 0)])),
    }, None)


# ------------------------------------------------------------------ the rod
def rod_at(t):
    """The rod's line, t 0 at the butt, 1 at the tip: stiff below, bending over its thin end."""
    x = BUTT.x + (TIP.x - BUTT.x) * t
    z = BUTT.z + (TIP.z - BUTT.z) * (1.14 * t + 0.16 * t * t - 0.30 * t ** 3)
    y = BUTT.y + (TIP.y - BUTT.y) * t + 0.010 * sin(7 * t) * t
    return V((x, y, z + 0.0045 * sin(19 * t) * (1 - t)))


def rod_r(t):
    return RT + (RB - RT) * (1 - t) ** 0.92


def pole(b, seed=3, N=9):
    """One culm, its joints close together at the butt. The same node attribute the culm material reads."""
    rng = random.Random(seed)
    cut = [0.0]
    step = 0.019                                          # dug up with its root: the joints crowd together at the butt
    while cut[-1] < 0.965:
        cut.append(cut[-1] + step * rng.uniform(0.90, 1.10))
        step = min(0.082, step * 1.20)
    cut[-1] = 1.0
    ln = (TIP - BUTT).length * 1.03
    first = last = None
    for a, c in zip(cut, cut[1:]):
        tv = 0.10 + 0.46 * min(1.0, a / 0.55) + rng.uniform(-.07, .07)      # the hand and the wet have darkened its lower end
        rings = []
        dl = 0.010 / ln
        if a == 0:
            tv = 0.30
        st = [(a, 1.10 if a == 0 else 1.13, 0.3 if a == 0 else 1.0), (a + dl, 0.96, 0.12)] + [(a + (c - a) * f, 0.945, 0.0) for f in (0.36, 0.68)] + [(c - dl, 1.0, 0.35), (c, 1.13 if c < 1 else 1.0, 1.0 if c < 1 else 0.3)]
        for t, k, nd in st:
            p, d = rod_at(t), (rod_at(min(1, t + .01)) - rod_at(max(0, t - .01))).normalized()
            s = d.cross(V((0, 1, 0))).normalized()
            w = s.cross(d).normalized()
            rings.append((t * ln, [b.vert(p + (w * cos(e) + s * sin(e)) * rod_r(t) * k, tv, cut=nd) for e in (2 * pi * (j + .5) / N for j in range(N))]))
        for (l0, r0), (l1, r1) in zip(rings, rings[1:]):
            for j in range(N):
                j2 = (j + 1) % N
                q0, q1 = (2 * pi * rod_r((a + c) / 2) * x / N for x in (j, j + 1))
                g = [(l0, q0), (l0, q1), (l1, q1), (l1, q0)]
                b.face((r0[j], r0[j2], r1[j2], r1[j]), g, buv=g)
        first = first or rings[0][1]
        last = rings[-1][1]
    for ring, sg in ((first, 1), (last, -1)):
        pts = [V(b.v[i]) for i in ring]
        c = sum(pts, V()) / N
        ids = [b.vert(p, 0.5, cut=0.3) for p in pts]
        m = b.vert(c, 0.4, cut=0.9)
        for j in range(N):
            f = (ids[j], ids[(j + 1) % N], m)
            b.face(f if sg < 0 else f[::-1], smooth=False, buv=[b.v[i][:2] for i in (f if sg < 0 else f[::-1])])


def turns(b, t0, n, r, pitch, tv=0.5, u0=0.0, seed=1):
    """A line wound n times round the rod from t0 upwards. Returns where it leaves."""
    ln = (TIP - BUTT).length * 1.03
    pts = []
    for i in range(int(n * 12) + 1):
        f = i / 12
        t = t0 + (f * pitch + 0.0004 * sin(5 * f + seed)) / ln
        d = (rod_at(t + .01) - rod_at(t - .01)).normalized()
        s = d.cross(V((0, 1, 0))).normalized()
        w = s.cross(d).normalized()
        a = 2 * pi * f - pi / 2
        pts.append(rod_at(t) + (s * cos(a) + w * sin(a)) * (rod_r(t) * 1.02 + r * 0.8))
    P.rope(b, pts, r, 5, tv, u0)
    return pts


def rod(M):
    b = P.Buf()
    pole(b)
    out = [P.outward(b.obj('Rod', M['culm'], 0))]
    # ---- the line: knotted behind the tip, slack under the rod, wound up above the hand
    c = P.Buf()
    ln = (TIP - BUTT).length * 1.03
    tt, tw = 0.984, 0.300
    p = turns(c, tt, 4, 0.00140, 0.0030, 0.6, 0.2)
    q = turns(c, tw, 9, 0.00170, 0.0040, 0.5, 0.9, 4)
    a, z = p[0], q[-1]
    lp = []
    for i in range(25):
        t = i / 24
        m = a.lerp(z, t)
        sag = 0.225 * (1 - (2 * t - 1) ** 2) * (1 + 0.25 * (t - .5))
        lp.append(m + V((0.05 * sin(pi * t), -0.016 * sin(pi * t), -sag)))
    P.rope(c, lp, 0.00125, 4, 0.65, 1.7)
    for k in range(2):                                   # the tip's knot, a stub of line
        o = a + V((-0.0006, -0.0016 - 0.0014 * k, -0.0014 + 0.0022 * k))
        P.tube(c, [o + (V((1, 0.2, 0.5)) if k else V((0.4, 0.5, -1))).normalized() * (0.0023 * cos(2 * pi * i / 9)) + (V((-0.3, -0.8, 0.6)) if k else V((0.9, -0.6, 0.1))).normalized() * (0.0019 * sin(2 * pi * i / 9)) for i in range(9)], 0.00115, 5, 0.6, u0=0.3 + k, close=True)
    # ---- the float: a goose quill on a short end; the hook, stuck under the winding
    k0 = q[0] + V((0.0, -0.002, -0.001))
    e = P.smooth_line([k0, k0 + V((0.001, -0.004, -0.010)), k0 + V((0.000, -0.004, -0.030))], 3)
    P.rope(c, e, 0.0013, 4, 0.6, 2.2)
    fray(c, q, 0.0017, 16, 5, 0.6)
    line = P.outward(c.obj('Line', M['line'], 0))
    f = P.Buf()
    top = e[-1]
    prof = [(0.0, 0.0012), (0.004, 0.0026), (0.018, 0.0052), (0.036, 0.0064), (0.056, 0.0054), (0.074, 0.0030), (0.088, 0.0007)]
    P.tube(f, [top + V((0.004 * (l / 0.088) ** 2, 0, 0.004 - l)) for l, _ in prof], lambda t: prof[min(len(prof) - 1, round(t * (len(prof) - 1)))][1], 7, 0.5, caps=True)
    f.at['wear'] = [min(1.0, max(0.0, (top.z + 0.004 - p[2]) / 0.088)) for p in f.v]
    out.append(P.outward(f.obj('Float', M['quill'], 40)))
    h = P.Buf()
    t = tw + 0.050 / ln
    g = rod_at(t) - V((0.0, rod_r(t) * 0.75, rod_r(t) * 0.9))
    P.tube(h, P.smooth_line([g + V(v) for v in ((-0.012, 0.002, 0.004), (0.0, 0, 0.0), (0.014, -0.002, -0.006), (0.020, -0.002, -0.015), (0.0145, -0.002, -0.0225), (0.006, -0.002, -0.019), (0.0045, -0.002, -0.012))], 3), lambda t: 0.0012 * (1 if t < .8 else 1 - 3.4 * (t - .8)), 6, 0.5, caps=True)
    out.append(P.outward(h.obj('FishHook', M['iron'], 40)))
    return out, line


# ------------------------------------------------------------------ the stool
def on_seat(x, y):
    """Where a point of the stool's own plan ends up in the group."""
    return x * cos(.045) - y * sin(.045) + SX, x * sin(.045) + y * cos(.045)


def stool(M):
    out = []
    top = SH - ST / 2
    n = [(-SL / 2, 0, top), (-SL / 2 + .010, 0, top), (0, 0, top), (SL / 2 - .010, 0, top), (SL / 2, 0, top)]
    seat = P.timber('Seat', M['seat'], n, SW, ST, ch=0.012, seg=0.030, seed=171, tv=0.55, rough=0.0035, corner=3, taper=lambda t: 0.965 if t in (0.0, 1.0) else 1.0)

    def worn(q):                                         # sat hollow along its length, its corners rounded off
        x, y = (q.x) / (SL / 2), q.y / (SW / 2)
        d = 0.0105 * (1 - min(1.0, abs(x)) ** 2.2)
        cr = max(0.0, abs(x) - 0.80) / 0.20
        z = q.z - d * (1.0 if q.z > top else 0.35)
        return V((q.x, q.y * (1 - 0.10 * cr ** 2.4), z))
    P.shift(seat, worn)
    out.append(seat)
    hx, hy, fx, fy = 0.128, 0.060, 0.166, 0.090           # legs: where they enter the seat, where they stand
    for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        a, b = V((sx * hx, sy * hy, SH - ST + 0.008)), V((sx * fx, sy * fy, 0.0))
        leg = P.timber(f'Leg{k}', M['leg'], [b, b.lerp(a, .5), a], 0.047, 0.041, ch=0.009, seg=0.035, seed=180 + k, tv=.42 + .06 * k, up=V((0, 1, 0)), rough=0.0026, corner=2, taper=lambda t: 1.04 - 0.12 * t)
        out.append(P.shift(leg, lambda q: V((q.x, q.y, max(0.0, q.z if q.z > .012 else (q.z - .0) * .4)))))
        # its tenon comes out in the seat, split and wedged
        x = sx * (hx - 0.012)
        y = sy * (hy - 0.008)
        z = SH - 0.0105 * (1 - min(1.0, abs(x / (SL / 2))) ** 2.2)
        out.append(P.timber(f'Tenon{k}', M['tenon'], [(x, y, z - 0.020), (x, y, z + 0.0030)], 0.027, 0.024, ch=0.0026, seg=0.05, seed=190 + k, tv=.35, up=V((0, 1, 0)), rough=0.0006, corner=1))

    def on_leg(sx, sy, z):
        t = z / (SH - ST + 0.004)
        return V((sx * (fx + (hx - fx) * t), sy * (fy + (hy - fy) * t), z))
    for k, (p, q) in enumerate((((-1, -1, .098), (-1, 1, .100)), ((1, -1, .100), (1, 1, .097)), ((-1, -1, .068), (1, -1, .070)), ((1, 1, .069), (-1, 1, .067)))):
        out.append(P.timber(f'Rail{k}', M['leg'], [on_leg(*p), on_leg(*q)], 0.019, 0.027, ch=0.004, seg=0.05, seed=200 + k, tv=.5, rough=0.0016, corner=2))
    for o in out:
        P.shift(o, lambda q: V((q.x * cos(.045) - q.y * sin(.045) + SX, q.x * sin(.045) + q.y * cos(.045), q.z)))
    return out


# ------------------------------------------------------------------ all of it
def build():
    M = dict(weave=G.weave('GD_Weave', 60, 0.0098, broken=((36.0, 21.0, 3.4),)), neck=G.weave('GD_WeaveNeck', 48, 0.0085), inside=G.weave('GD_WeaveIn', 56, 0.0098, inside=True),
             cane=G.split_cane('GD_Cane'), culm=G.culm('GD_RodCulm', base=(0.262, 0.146, 0.052), wet=0.34, blotch=0.75), hemp=G.cord('GD_SlingRope'),
             line=G.cord('GD_LineCord', base=(0.560, 0.430, 0.265), r=0.0015, pitch=0.0095, dirt=0.6, groove=0.50), quill=G.quill('GD_Quill'), iron=G.iron('GD_Iron'),
             seat=G.timber('GD_StoolSeat', base=(0.236, 0.138, 0.069), open_air=True, weather=0.10, checks=0.30, along=0.75, across=0.60, grime=1.0,
                           gash=[(*on_seat(SL / 2 + .002, .016), *on_seat(-.095, .002), 0.0064, SH - ST * 0.75), (*on_seat(-SL / 2 - .002, -.030), *on_seat(-.085, -.036), 0.0036, SH - ST * 0.45)],
                           joints=[(*on_seat(sx * (.128 - .012), sy * (.060 - .008)), .0135, .0120, .045) for sx in (-1, 1) for sy in (-1, 1)]),
             leg=G.timber('GD_StoolLeg', base=(0.205, 0.120, 0.061), foot=0.0, climb=0.125, open_air=True, weather=0.10, along=0.75, across=0.60, grime=0.95),
             tenon=G.timber('GD_StoolTenon', base=(0.150, 0.088, 0.045), open_air=True, weather=0.10, along=0.75, across=0.42, grime=0.6),
             foot=G.split_cane('GD_CreelFoot', base=(0.150, 0.082, 0.034)),
             stone=G.granite('GD_FieldStone', cols=((0.110, 0.088, 0.062), (0.300, 0.240, 0.168)), moss=1.0, foot_moss=0.60, dressed=False))
    rd, line = rod(M)
    main = rd + stool(M)
    st = [(-0.120, -0.082, .045, .215, .158, .205, 10, 911, .55), (-0.144, 0.076, .048, .200, .145, .200, -14, 913, .35), (-0.340, 0.052, .045, .160, .175, .185, 40, 917, .70),
          (-0.286, -0.098, .026, .125, .105, .120, -24, 919, .25), (-0.030, -0.150, .010, .080, .070, .060, 15, 923, .60)]
    main.append(P.field_stones('WedgeStones', M['stone'], st))
    basket = creel(M)
    for o in main + basket:                               # nothing below the rock it stands on
        P.shift(o, lambda q: V((q.x, q.y, max(0.0, q.z))))
    sock = {'Socket_LineTip': tuple(rod_at(1.0))}
    return dict(asset='GD39_FishingGear', name_zh='溪邊釣具', groups={'Creel': basket, 'Main': main}, detail={'Line': [line]}, detail_group={'Line': 'Main'}, lod_make={'Creel': creel_lods}, detail_lod={'Line': line_lods}, sharpen={'Creel': .5, 'Main': .4}, ao_floor={'Creel': .22, 'Main': .28}, ao_distance=0.25,
                sockets=sock, info=dict(sockets={k: [round(c, 4) for c in p] for k, p in sock.items()}),
                boxes=[((SX - .20, -.11, 0), (SX + .20, .11, SH)), ((CX - .135, CY - .135, 0), (CX + .145, CY + .135, CH)), ((-.42, -.16, 0), (-.02, .155, .135))],
                origin='整組左右的正中間，z=0 貼著石面；正面 -Y，釣竿伸向 +X（溪水那邊）', note='大石頭不含在內；釣線收捲在竿上，沒有垂到水裡，要放線時從 Socket_LineTip 接',
                reference='art/references/GD39/fishing-group-three-view-cand-2.png')


def VIEW_GROUND(sc):
    """It is looked at on bare rock, where it will stand (only in the pictures)."""
    import bpy
    m = bpy.data.materials.new('ViewRock')
    N, L, B = G.F._nodes(m)
    r = G.S.pbr(N, L, 'Rock001', G.S.box_vec(N, L, 0.9), box=True, blend=0.3, keys=('Color', 'Displacement'))
    c = G.times(N, L, (0.230, 0.190, 0.140), G.grey(N, L, r['Color'], 'Rock001', 0.4, 1.7, 0.8))
    c = G.F._mix(N, L, 1.0, c, G.F._ramp(N, L, G.F._nz(N, L, 1.7, detail=8, rough=0.65), [(0.32, (0.52, 0.52, 0.50)), (0.66, (1.12, 1.10, 1.06))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = 0.9
    L.new(G.F._bump(N, L, G.S.to_fac(N, L, r['Displacement']), strength=0.6, dist=0.012), B.inputs['Normal'])
    return m


VIEWS = {
    'front': dict(loc=(0, -9.0, .72), look=(0, 0, .72), lens=118, res=(1500, 960)),
    'back': dict(sun=142, loc=(0, 9.0, .72), look=(0, 0, .72), lens=118, res=(1500, 960)),
    'side': dict(sun=20, loc=(-9.0, 0, .72), look=(0, 0, .72), lens=118, res=(900, 960)),
    'plan': dict(loc=(0, -0.01, 9.0), look=(0, 0, 0), lens=118, res=(1500, 500)),
    'eye': dict(loc=(-1.35, -2.35, 1.62), look=(-.18, 0, .50), lens=38, res=(1500, 1100)),
    'creel': dict(loc=(-.86, -.86, .56), look=(-.59, 0, .165), lens=58, res=(1300, 1100)),
    'creelfront': dict(loc=(CX, -3.0, .17), look=(CX, 0, .17), lens=240, res=(1100, 1100)),
    'neck': dict(loc=(-.72, -.62, .52), look=(-.592, 0, .262), lens=78, res=(1300, 1000)),
    'hole': dict(loc=(-.66, -.62, .22), look=(-.590, -.12, .105), lens=88, res=(1300, 1000)),
    'mouth': dict(loc=(-.68, -.42, .72), look=(-.585, 0, .27), lens=58, res=(1200, 1000)),
    'stool': dict(loc=(-1.42, -.86, .62), look=(-1.03, 0, .13), lens=52, res=(1300, 1000)),
    'wedge': dict(loc=(-.12, -.92, .55), look=(-.19, 0, .14), lens=50, res=(1300, 1000)),
    'winding': dict(loc=(.12, -.62, .60), look=(.21, 0, .50), lens=62, res=(1300, 1000)),
    'tip': dict(loc=(1.13, -.30, 1.47), look=(1.195, 0.05, 1.436), lens=80, res=(1300, 1000)),
}
