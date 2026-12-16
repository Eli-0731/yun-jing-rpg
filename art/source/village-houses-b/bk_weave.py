"""Woven split bamboo built as geometry (work pack 2026-11-28 B-150h batch C: BK01 baskets, YP08 sieves and hats, ST01 trays).
The work pack asks for the weave in the shape, not painted on: every strip is a flat ribbon of rectangular section that really
goes over and under the strips crossing it. All strips of one surface go into one mesh; each vertex carries its strip's own grain
frame (gA along the strip) and a per-strip random tone (part_rand), so mk_mats.bamboo streaks run along every strip and the
strips differ slightly in colour, as cut bamboo does. ti_core.write_grain_attributes leaves these meshes alone (grain_custom).
"""
import math, random
from mathutils import Vector
from ti_core import mesh


def ribbons(name, paths, w, h, mat, R, closed=(), tone=(0., 1.), **kw):
    """paths: list of (points, normals); a flat strip of width w (in the surface) and thickness h (along the normal) along each.
    closed: indices of paths that loop. Returns the mesh object."""
    V, F, gA, gB, gC, pr = [], [], [], [], [], []
    for k, (pts, nrm) in enumerate(paths):
        n = len(pts); loop = k in closed; base = len(V); t0 = R.uniform(*tone)
        ww = w[k] if isinstance(w, (list, tuple)) else w
        wl = ww if isinstance(ww, (list, tuple)) else None
        for i in range(n):
            if loop: T = pts[(i + 1) % n] - pts[(i - 1) % n]
            else: T = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
            T.normalize(); N = Vector(nrm[i]); B = N.cross(T).normalized(); N = T.cross(B).normalized()
            p = pts[i]
            if wl is not None: ww = wl[i]
            for sb, sn in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
                V.append(tuple(p + B * (sb * ww / 2) + N * (sn * h / 2)))
                gA.append(tuple(T)); gB.append(tuple(B)); gC.append(tuple(N)); pr.append(t0)
        segs = n if loop else n - 1
        for i in range(segs):
            a = base + 4 * i; b = base + 4 * ((i + 1) % n)
            for q in range(4):
                F.append((a + q, a + (q + 1) % 4, b + (q + 1) % 4, b + q))
        if not loop:
            F.append((base + 3, base + 2, base + 1, base)); e = base + 4 * (n - 1); F.append((e, e + 1, e + 2, e + 3))
    o = mesh(name, V, F, mat, smooth=False, **kw)
    me = o.data
    for nm, vec in (('gA', gA), ('gB', gB), ('gC', gC)):
        at = me.attributes.new(nm, 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', [c for v in vec for c in v])
    at = me.attributes.new('part_rand', 'FLOAT', 'POINT'); at.data.foreach_set('value', pr)
    o['grain_custom'] = 1
    return o


def superellipse(t, p=2., ax=1., ay=1.):
    """Unit superellipse point at angle t (p = 2 circle, larger p a rounder square), scaled by ax, ay."""
    c, s = math.cos(t), math.sin(t)
    return Vector((ax * math.copysign(abs(c) ** (2 / p), c), ay * math.copysign(abs(s) ** (2 / p), s), 0.))


class Body:
    """A basket body: horizontal section a superellipse (p, ax, ay) scaled by radius(v), at height z(v), v in 0..1 bottom to rim."""
    def __init__(self, radius, z, p=2., ax=1., ay=1.):
        self.radius, self.z, self.p, self.ax, self.ay = radius, z, p, ax, ay

    def at(self, u, v, off=0.):
        t = u * math.tau
        q = superellipse(t, self.p, self.ax, self.ay)
        e = 1e-3
        dq = superellipse(t + e, self.p, self.ax, self.ay) - superellipse(t - e, self.p, self.ax, self.ay)
        r = self.radius(v); dr = (self.radius(min(1, v + e)) - self.radius(max(0, v - e))) / (min(1, v + e) - max(0, v - e))
        dz = (self.z(min(1, v + e)) - self.z(max(0, v - e))) / (min(1, v + e) - max(0, v - e))
        p = Vector((q.x * r, q.y * r, self.z(v)))
        Tu = Vector((dq.x, dq.y, 0.)).normalized()
        Tv = Vector((q.x * dr, q.y * dr, dz))
        Tv = Tv.normalized() if Tv.length > 1e-9 else Vector((0., 0., 1.))   # a hoop: constant radius and height
        n = Tu.cross(Tv).normalized()
        if n.dot(Vector((q.x, q.y, 0.))) < 0: n = -n
        return p + n * off, n

    def perimeter(self, v, k=64):
        pts = [self.at(i / k, v)[0] for i in range(k)]
        return sum((pts[(i + 1) % k] - pts[i]).length for i in range(k))


def wall(name, body, ns, nr, mat_stake, mat_weave, R, sw=.009, ww=None, h=.0024, amp=None, v0=.0, v1=1., twill=1, stake_mid=False,
         tone=(0., 1.), mid=False, stake_v1=None, **kw):
    """Plain (twill=1) or twill weave on the body between v0 and v1: ns upright stakes, nr horizontal weavers. stake_v1: the stakes run on
    to there (under a hat's crown cap) instead of ending at v1, where their end faces would lie on the last weaver's edge.
    Each weaver passes outside a stake, then inside the next; the stake does the opposite. Returns (stakes, weavers)."""
    amp = amp if amp is not None else h * .55
    jit = .1 if twill == 1 else .04   # in twill two neighbouring rows go over and under together, so they must never overlap (rows .9 wide)
    vs = [v0 + (j + .5 + (R.uniform(-jit, jit) if 0 < j < nr - 1 else 0.)) * (v1 - v0) / nr for j in range(nr)]   # hand-woven: rows not quite even
    us = [(i + R.uniform(-.14, .14)) / ns for i in range(ns)]
    ww = ww if ww is not None else (body.at(0., v1)[0] - body.at(0., v0)[0]).length / nr * .9
    def sgn(i, j): return 1 if ((i // twill) + (j // twill)) % 2 == 0 else -1
    stakes = []
    for i in range(ns):
        u = us[i]; pts, nrm = [], []
        vv = [v0] + vs + [v1 if stake_v1 is None else stake_v1]
        for j, v in enumerate(vv):
            jj = j - 1
            o = 0. if jj < 0 or jj >= nr else sgn(i, jj) * amp
            if twill > 1: o += .0006 if i % 2 else -.0006   # in twill neighbouring stakes go over together; where they crowd together (a hat's
                                                             # crown) they would lie face on face, so every other one sits 1.2 mm deeper
            p, n = body.at(u, v, o); pts.append(p); nrm.append(n)
            if stake_mid and 0 <= jj < nr - 1:
                p, n = body.at(u, (vs[jj] + vs[jj + 1]) / 2, 0.); pts.append(p); nrm.append(n)
        stakes.append((pts, nrm))
    weavers = []
    for j, v in enumerate(vs):
        pts, nrm = [], []
        for i in range(ns):
            for half in ((0, 1) if mid else (0,)):
                u = us[i] if half == 0 else (i + .5) / ns
                o = -sgn(i, j) * amp if half == 0 else 0.
                p, n = body.at(u, v, o); pts.append(p); nrm.append(n)
        weavers.append((pts, nrm))
    s = ribbons(name + '_Stakes', stakes, sw, h, mat_stake, R, tone=tone, **kw)
    wv = ribbons(name + '_Weavers', weavers, ww, h, mat_weave, R, closed=set(range(len(weavers))), tone=tone, **kw)
    return s, wv


def grid(name, R_out, zfun, pitch, mat, R, w=None, h=.0022, amp=None, shape=(2., 1., 1.), twill=1, rot=0., tone=(0., 1.), edge=.0,
         ndir=None, mid=False, **kw):
    """A flat or dished sheet of strips crossing at right angles (a tray floor, a sieve, a basket base), clipped to a superellipse of
    'radius' R_out; zfun(x, y) gives the sheet height. Strips run along x and along y, alternating over and under."""
    p, ax, ay = shape
    amp = amp if amp is not None else h * .55
    w = w if w is not None else pitch * .9
    n = int(R_out * max(ax, ay) / pitch) + 1
    cr, sr = math.cos(rot), math.sin(rot)
    def inside(x, y):
        X, Y = x * cr + y * sr, -x * sr + y * cr
        return (abs(X / (ax * R_out)) ** p + abs(Y / (ay * R_out)) ** p) <= (1 - edge) ** p
    def P(x, y, o):
        e = 1e-3
        z = zfun(x, y); zx = (zfun(x + e, y) - zfun(x - e, y)) / (2 * e); zy = (zfun(x, y + e) - zfun(x, y - e)) / (2 * e)
        nn = Vector((-zx, -zy, 1.)).normalized()
        if ndir is not None: nn = Vector(ndir)
        return Vector((x, y, z)) + nn * o, nn
    def sgn(i, j): return 1 if ((i // twill) + (j // twill)) % 2 == 0 else -1
    paths = []
    for d in (0, 1):
        for i in range(-n, n + 1):
            c = i * pitch; pts, nrm = [], []
            def xy(t):
                lx, ly = (t, c) if d == 0 else (c, t)
                return lx * cr - ly * sr, lx * sr + ly * cr
            ts = [j * pitch for j in range(-n, n + 1) if inside(*xy(j * pitch))]
            if not ts: continue
            def bound(t_in, step):                 # bisect to the boundary, so every strip runs right under the rim hoops
                lo, hi = t_in, t_in + step
                for _ in range(30):
                    m_ = (lo + hi) / 2
                    if inside(*xy(m_)): lo = m_
                    else: hi = m_
                return lo
            t0, t1 = bound(ts[0], -pitch), bound(ts[-1], pitch)
            for t in [t0] + ts + [t1]:
                j = int(round(t / pitch)); on = abs(t / pitch - j) < 1e-6
                x, y = xy(t)
                o = ((sgn(i, j) if d == 0 else -sgn(j, i)) * amp) if on else 0.
                q, nn = P(x, y, o); pts.append(q); nrm.append(nn)
            if len(pts) >= 2: paths.append((pts, nrm))
    return ribbons(name, paths, w, h, mat, R, tone=tone, **kw)


def hoop(name, body_or_pts, v, r, mat, out=0., z=0., k=72, rect=None, R=None, **kw):
    """A rim hoop round the body at height v (a round rod of radius r, or a flat rect=(w, h) strip), pushed out by `out`."""
    from ti_core import mesh as _mesh
    pts = [body_or_pts.at(i / k, v, out)[0] + Vector((0, 0, z)) for i in range(k)] if not isinstance(body_or_pts, list) else body_or_pts
    if rect:
        nrm = [body_or_pts.at(i / k, v)[1] for i in range(k)]
        return ribbons(name, [(pts, nrm)], rect[0], rect[1], mat, R or random.Random(1), closed={0}, **kw)
    m = 8; V, F = [], []
    for i in range(k):
        T = (pts[(i + 1) % k] - pts[(i - 1) % k]).normalized()
        a = Vector((0, 0, 1)); a = (a - T * a.dot(T)).normalized(); b = T.cross(a)
        for j in range(m):
            t = math.tau * j / m; V.append(tuple(pts[i] + (a * math.cos(t) + b * math.sin(t)) * r))
    for i in range(k):
        for j in range(m):
            a0, a1 = i * m + j, i * m + (j + 1) % m; b0, b1 = ((i + 1) % k) * m + j, ((i + 1) % k) * m + (j + 1) % m
            F.append((a0, a1, b1, b0))
    return _mesh(name, V, F, mat, smooth=True, **kw)


def wraps(name, centres, axes, r_in, r_wire, mat, turns=3, gap=None, **kw):
    """Turns of rattan or hemp lashing round a rim: at each centre, `turns` small rings round the axis direction (the rim tangent)."""
    from ti_core import torus
    gap = gap if gap is not None else r_wire * 2.1
    for c, (T, rot_z) in zip(centres, axes):
        for s in range(turns):
            off = (s - (turns - 1) / 2) * gap
            torus(name, tuple(c + T * off), r_in, r_wire, mat, rot=(math.pi / 2, 0, rot_z - math.pi / 2), major=12, minor=4, **kw)
