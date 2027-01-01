"""GD06 old road paving, three patches (C, 12/21 A2 pack): what the pieces GD06a / GD06b / GD06c share.

z = 0 is the road. A slab goes 0.10 down into it and stands 0.02-0.05 proud, its top hollowed and its rim rounded by feet; soil fills the
joints and runs out raggedly a hand's breadth round the outermost slabs, dipping under the road (no slab of ground comes with the piece).
Slabs are cut from outlines traced off the three-view (art/references/GD06), bent by one continuous field of noise, so that the two
sides of a crack, or two slabs that share a joint, still fit each other.
Real roads looked at first: Yunnanyi on the tea-horse road, Baimaguan near Luojiang (wheel grooves worn into the slabs).
"""
from math import sin, cos, pi, hypot, radians
import random
import bpy
import numpy as np
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
import gd_mats as G
import gd_parts as P

V = Vector
DEEP = -0.10
TRACK, TRACK_W = 0.445, 0.055        # the wheels of the handcart VG05 run 0.89 m apart, 6 cm wide; a groove is about 11 cm across


def nz(x, y, f, s=0.0):
    return noise.noise(V((x * f, y * f, s)))


def bend(x, y, k=1.0):
    """The field that makes hand-split edges out of straight ones."""
    dx = 0.022 * nz(x, y, 4.3, 3.1) + 0.0125 * nz(x, y, 12.0, 8.4) + 0.0065 * nz(x, y, 29.0, 1.9)
    dy = 0.022 * nz(x, y, 4.3, 53.7) + 0.0125 * nz(x, y, 12.0, 71.2) + 0.0065 * nz(x, y, 29.0, 90.3)
    return x + dx * k, y + dy * k


def round_off(loop, r=0.034, n=2):
    """Corners cut to arcs that start r from the corner (less on short sides)."""
    out = []
    m = len(loop)
    for i in range(m):
        a, p, c = V(loop[i - 1]), V(loop[i]), V(loop[(i + 1) % m])
        ra, rc = min(r, 0.42 * (a - p).length), min(r, 0.42 * (c - p).length)
        s, e = p + (a - p).normalized() * ra, p + (c - p).normalized() * rc
        for k in range(n + 1):
            t = k / n
            out.append(tuple((1 - t) ** 2 * s + 2 * t * (1 - t) * p + t * t * e))
    return out


def ccw(loop):
    a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(loop, loop[1:] + loop[:1]))
    return loop if a > 0 else loop[::-1]


def clip(loop, tags, n, c):
    """Keep the side p.n <= c of a loop whose edge i -> i+1 carries tags[i] (1 old edge, 0 crack)."""
    out, ot = [], []
    m = len(loop)
    d = [p[0] * n[0] + p[1] * n[1] - c for p in loop]
    for i in range(m):
        j = (i + 1) % m
        if d[i] <= 0:
            out.append(loop[i]); ot.append(tags[i])
        if (d[i] <= 0) != (d[j] <= 0):
            t = d[i] / (d[i] - d[j])
            out.append((loop[i][0] + t * (loop[j][0] - loop[i][0]), loop[i][1] + t * (loop[j][1] - loop[i][1])))
            ot.append(0 if d[i] <= 0 else tags[i])
    return out, ot


def dense(loop, tags, step):
    P_, T = [], []
    m = len(loop)
    for i in range(m):
        a, b = loop[i], loop[(i + 1) % m]
        n = max(1, round(hypot(b[0] - a[0], b[1] - a[1]) / step))
        for k in range(n):
            P_.append((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)); T.append(tags[i])
    return P_, T


def thin_out(loop, tags, step):
    """Drop points that come closer than step / 2 to the one before."""
    P_, T = [loop[0]], [tags[0]]
    for p, t in zip(loop[1:], tags[1:]):
        if hypot(p[0] - P_[-1][0], p[1] - P_[-1][1]) > step * 0.5:
            P_.append(p); T.append(t)
    if hypot(P_[0][0] - P_[-1][0], P_[0][1] - P_[-1][1]) < step * 0.5:
        P_.pop(); T.pop()
    return P_, T


def seg_dist(pts, A, B):
    """Distance of every point to the nearest of the segments A[i]-B[i]."""
    if len(A) == 0:
        return np.full(len(pts), 9.0)
    out = np.empty(len(pts))
    D = B - A
    L = np.maximum((D * D).sum(1), 1e-12)
    for i in range(0, len(pts), 1500):
        q = pts[i:i + 1500, None, :]
        t = np.clip(((q - A) * D).sum(2) / L, 0, 1)[..., None]
        out[i:i + 1500] = np.sqrt((((q - A) - t * D) ** 2).sum(2)).min(1)
    return out


def inside(pts, loop):
    x, y = pts[:, 0], pts[:, 1]
    r = np.zeros(len(pts), bool)
    X = np.array(loop)
    for (x0, y0), (x1, y1) in zip(X, np.roll(X, -1, 0)):
        c = (y0 > y) != (y1 > y)
        if y0 != y1:
            r ^= c & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return r


def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def groove(x, y):
    """How far into the wheel track a point lies, 0-1 (both tracks, each wandering a little)."""
    out = 0.0
    for s in (-1, 1):
        c = s * TRACK + 0.014 * nz(0.0, y, 1.3, 5.0 + s) + 0.004 * nz(0.0, y, 5.0, 9.0 + s)
        d = abs(x - c) / TRACK_W
        out = max(out, 1.0 if d < 0.45 else 0.0 if d > 1.55 else (lambda t: t * t * (3 - 2 * t))((1.55 - d) / 1.10))
    return out


class Slab:
    """One stone, or one piece of a broken one. loop: outline in metres before bending; z: height of its top; tilt: rise per metre."""

    def __init__(self, loop, seed, z=0.034, tilt=(0.0, 0.0), tags=None, bent=1.0, step=0.028, tv=None, moss=0.5, rut=0.0, about=None, old=(0.021, 0.011), g=0.062):
        self.rng = random.Random(seed)
        self.seed, self.z, self.tilt, self.moss, self.rut, self.old = seed, z, tilt, moss, rut, old
        self.tv = self.rng.random() if tv is None else tv
        self.g = g
        tags = tags or [1] * len(loop)
        q, t = dense(loop, tags, step)
        q = [bend(*p, bent) for p in q]
        self.loop, self.tags = thin_out(q, t, step)
        A = np.array(self.loop); B = np.roll(A, -1, 0); T = np.array(self.tags)
        self.A, self.B = A, B
        self.Ao, self.Bo, self.Ac, self.Bc = A[T > 0], B[T > 0], A[T == 0], B[T == 0]
        self.c = A.mean(0) if about is None else np.array(about)

    def top(self, pts, inner=None):
        """Height of the worn surface at points inside (or on) the outline."""
        pts = np.asarray(pts, float)
        do, dc = seg_dist(pts, self.Ao, self.Bo), seg_dist(pts, self.Ac, self.Bc)
        z = np.empty(len(pts)); s = self.seed * 1.37
        for i, (x, y) in enumerate(pts):
            Rh = self.old[0] * (1 + 0.45 * nz(x, y, 6.0, s)); Rv = self.old[1] * (1 + 0.40 * nz(x, y, 5.0, s + 4))
            e = min(1.0, max(0.0, do[i] / Rh))
            drop = Rv * (1 - (1 - (1 - e) ** 2) ** 0.5)
            e = min(1.0, dc[i] / (0.007 * (1 + 0.8 * nz(x, y, 11.0, s + 14))))                       # a crack's edge is still sharp, only its arris is gone
            drop = max(drop, 0.0055 * (1 - e) + max(0.0, nz(x, y, 15.0, s + 15) - 0.16) * 0.045 * max(0.0, 1 - dc[i] / 0.030))
            r = 0.100 * max(0.0, nz(x, y, 6.5, s + 9) - 0.05)                                       # flakes knocked off the rim, up to 4 cm in, with a step
            chip = (0.0065 + 0.10 * r) * ease((r - do[i]) / 0.009) + max(0.0, nz(x, y, 17.0, s + 12) - 0.10) * 0.022 * max(0.0, 1 - do[i] / 0.022)
            dome = 0.0045 * ease(do[i] / 0.13)                                                         # nearly flat, a little lower where it nears the joint
            h = 0.0060 * nz(x, y, 3.2, s + 2) + 0.0042 * nz(x, y, 9.5, s + 6) + 0.0016 * nz(x, y, 24.0, s + 7)
            z[i] = self.z + (x - self.c[0]) * self.tilt[0] + (y - self.c[1]) * self.tilt[1] + dome + h - drop - chip
            if self.rut:
                z[i] -= self.rut * groove(x, y)
        return z

    def mesh(self, b, uvo):
        """uvo: where the slab lies on the packer's table (metres)."""
        rng = self.rng
        n = len(self.loop)
        A = np.array(self.loop)
        tang = np.roll(A, -2, 0) + np.roll(A, -1, 0) - np.roll(A, 1, 0) - np.roll(A, 2, 0)
        tang /= np.linalg.norm(tang, axis=1)[:, None]
        inn = np.stack([-tang[:, 1], tang[:, 0]], 1)
        cand = []
        for d, every in ((0.006, 1), (0.020, 1), (0.046, 2)):
            for i in range(0, n, every):
                if self.tags[i] == 0 and d > 0.03:
                    continue
                cand.append((*(A[i] + inn[i] * d), d))
        g = self.g
        lo, hi = A.min(0), A.max(0)
        for j in range(int((hi[1] - lo[1]) / (g * 0.866)) + 1):
            for i in range(int((hi[0] - lo[0]) / g) + 2):
                cand.append((lo[0] + (i + 0.5 * (j % 2)) * g + rng.uniform(-.010, .010), lo[1] + j * g * 0.866 + rng.uniform(-.010, .010), 0.070))
        if self.rut:                                                  # the groove needs rows of its own
            for s in (-1, 1):
                for off in (-0.082, -0.054, -0.027, 0.0, 0.027, 0.054, 0.082):
                    y = lo[1]
                    while y < hi[1]:
                        cand.append((s * TRACK + 0.014 * nz(0.0, y, 1.3, 5.0 + s) + off, y, 0.0301)); y += 0.045
        C_ = np.array(cand)
        ok = inside(C_[:, :2], self.loop)
        C_ = C_[ok]
        dist = seg_dist(C_[:, :2], self.A, self.B)
        C_ = C_[dist >= C_[:, 2] * np.where(C_[:, 2] > 0.06, 1.0, 0.82)]
        if self.rut:                                                  # rows first, the loose points give way
            C_ = C_[np.argsort(C_[:, 2] > 0.06, kind='stable')]
        keep, cell = [], {}
        for x, y, d in C_:
            r = max(0.0045, min(0.5 * d, 0.030) if d < 0.06 else 0.034)
            k = (int(x / 0.04), int(y / 0.04))
            if any((x - u) ** 2 + (y - w) ** 2 < r * r for a in (-1, 0, 1) for c in (-1, 0, 1) for u, w in cell.get((k[0] + a, k[1] + c), ())):
                continue
            keep.append((x, y)); cell.setdefault(k, []).append((x, y))
        pts = [V(p) for p in self.loop] + [V(p) for p in keep]
        vs, _, fs, *_ = delaunay_2d_cdt(pts, [(i, (i + 1) % n) for i in range(n)], [], 1, 1e-6)
        assert len(vs) == len(pts), (self.seed, len(vs), len(pts))
        Q = np.array([tuple(v) for v in vs])
        z = self.top(Q)
        do, da = seg_dist(Q, self.Ao, self.Bo), seg_dist(Q, self.A, self.B)
        a0 = rng.uniform(0, 2 * pi); ca, sa = cos(a0), sin(a0); ox, oy = rng.uniform(0, 9), rng.uniform(0, 9)
        guv, uv = {}, {}
        ids = []
        for i, (x, y) in enumerate(Q):
            tread = max(0.0, 1 - (x / 0.85) ** 2) * min(1.0, max(0.0, (do[i] - 0.03) / 0.14)) * (0.75 + 0.6 * nz(x, y, 2.4, 31.0))
            k = groove(x, y) if self.rut else 0.0
            ids.append(b.vert((x, y, z[i]), self.tv, max(0.0, min(1.0, max(tread, 0.9 * k))), do[i], cut=k, moss=self.moss))
        # over the rim a texel follows the stone down: every point moves out by what the surface there is longer than its plan
        T = np.array([0.0, 0.003, 0.006, 0.011, 0.018, 0.028, 0.042, 0.060])
        Z = np.stack([self.top(A + inn * t) for t in T], 1)
        E = np.hypot(np.diff(Z, axis=1), np.diff(T)) - np.diff(T)
        E = np.c_[np.cumsum(E[:, ::-1], 1)[:, ::-1], np.zeros(n)]
        E = np.minimum((E + np.roll(E, 1, 0) + np.roll(E, -1, 0)) / 3, 0.030)
        nearest = np.concatenate([((Q[k:k + 1500, None] - A) ** 2).sum(2).argmin(1) for k in range(0, len(Q), 1500)])
        for i, k in enumerate(ids):
            j = nearest[i]
            out = inn[j] * np.interp(0.0 if i < n else da[i], T, E[j])
            x, y = Q[i] - out
            uv[k] = (x + uvo[0], y + uvo[1])
            guv[k] = (x * ca - y * sa + ox, x * sa + y * ca + oy)
        for f in fs:
            f = [ids[i] for i in f]
            p, q, r = (b.v[i] for i in f)
            if (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]) < 0:
                f = f[::-1]
            b.face(f, guv=[guv[i] for i in f], buv=[uv[i] for i in f])
        # the side: a hand's breadth down into the road; only its top edge ever shows
        prev = ids[:n]
        rim = z[:n]
        for dn, out, ou in ((0.012, 0.003, 0.012), (0.030, 0.002, 0.029), (None, 0.0, 0.031)):
            cur = []
            for i in range(n):
                x, y = A[i] - inn[i] * out
                j = b.vert((x, y, rim[i] - dn if dn else min(DEEP, rim[i] - 0.02)), self.tv, 0.0, 0.0, moss=self.moss)
                u = A[i] - inn[i] * ((dn or rim[i] - DEEP) + E[i, 0])                    # true length for the scans; on the atlas what is buried gets little room
                guv[j] = (u[0] * ca - u[1] * sa + ox, u[0] * sa + u[1] * ca + oy)
                u = A[i] - inn[i] * (ou + E[i, 0])
                uv[j] = (u[0] + uvo[0], u[1] + uvo[1])
                cur.append(j)
            for i in range(n):
                q = (prev[(i + 1) % n], prev[i], cur[i], cur[(i + 1) % n])
                b.face(q, guv=[guv[k] for k in q], buv=[uv[k] for k in q])
            prev = cur


def cracked(loop, seed, cuts, gap=0.009, z=0.030, sink=0.012, tip=0.10, tilt=(0, 0), toward=None, **kw):
    """A slab broken by cuts (x, y, degrees), one after the other: each splits only the piece its point lies in, so later cracks end at earlier
    ones, as in real stone. The pieces sink and tip a little, more so near x = toward (the wheel)."""
    rng = random.Random(seed)
    loop = ccw(round_off(loop, 0.045))
    c0 = np.mean(loop, 0)
    parts = [(loop, [1] * len(loop))]
    for x, y, a in cuts:
        k = next(i for i, (q, _) in enumerate(parts) if inside(np.array([(x, y)]), q)[0])
        q, t = parts.pop(k)
        n = (-sin(radians(a)), cos(radians(a))); c = x * n[0] + y * n[1]; g = gap * rng.uniform(0.6, 1.3) / 2
        parts += [clip(q, t, n, c - g), clip(q, t, (-n[0], -n[1]), -c - g)]
    tv = kw.pop('tv', rng.random())
    out = []
    for i, (q, t) in enumerate(parts):
        c = np.mean(q, 0)
        near = 1.0 if toward is None else max(0.0, 1 - abs(c[0] - toward) / 0.30)
        side = 0.0 if toward is None else (1 if c[0] > toward else -1) * min(1.0, abs(c[0] - toward) / 0.06)
        out.append(Slab(q, seed * 10 + i, z=z - sink * near * rng.uniform(0.35, 1.0) + (c[0] - c0[0]) * tilt[0] + (c[1] - c0[1]) * tilt[1],
                        tilt=(tilt[0] + tip * near * (0.6 * side + rng.uniform(-.35, .35)), tilt[1] + tip * near * rng.uniform(-.7, .7)),
                        tags=t, tv=min(1, max(0, tv + rng.uniform(-.05, .05))), **kw))
    return out


def shatter(loop, seed, seeds, gap=0.010, z=0.030, sink=0.012, tip=0.10, tilt=(0, 0), toward=None, **kw):
    """A slab cracked into one piece per seed point (metres), the pieces sunk and tipped a little, more so toward x = toward."""
    rng = random.Random(seed)
    loop = ccw(round_off(loop, 0.05))
    out = []
    tv = kw.pop('tv', rng.random())
    c0 = np.mean(loop, 0)
    for i, s in enumerate(seeds):
        q, t = loop, [1] * len(loop)
        for j, o in enumerate(seeds):
            if j != i and q:
                n = V((o[0] - s[0], o[1] - s[1])); ln = n.length; n /= ln
                m = ((s[0] + o[0]) / 2, (s[1] + o[1]) / 2)
                q, t = clip(q, t, n, m[0] * n[0] + m[1] * n[1] - gap / 2)
        if len(q) < 3:
            continue
        a = abs(sum(p[0] * r[1] - r[0] * p[1] for p, r in zip(q, q[1:] + q[:1]))) / 2
        if a < 0.0025:
            continue
        c = np.mean(q, 0)
        near = 1.0 if toward is None else max(0.0, 1 - abs(c[0] - toward) / 0.30)
        dz = -sink * near * rng.uniform(0.35, 1.0)
        tl = (tilt[0] + tip * near * rng.uniform(-.5, .5) + (0.0 if toward is None else tip * near * (0.6 if c[0] > toward else -0.6)), tilt[1] + tip * near * rng.uniform(-.7, .7))
        out.append(Slab(q, seed * 10 + i, z=z + dz + (c[0] - c0[0]) * tilt[0] + (c[1] - c0[1]) * tilt[1], tilt=tl, tags=t, step=0.026, tv=min(1, max(0, tv + rng.uniform(-.06, .06))), **kw))
    return out


def enclosed(slabs, reach=0.34, lo=0.60, hi=0.85, rays=16):
    """bed for Soil: 1 where slabs lie within reach on nearly every side, 0 where the open road begins."""
    P = np.concatenate([s.A for s in slabs])
    Q = np.concatenate([s.B for s in slabs]) - P
    dirs = [(cos(a), sin(a)) for a in (2 * pi * k / rays for k in range(rays))]

    def f(pts):
        pts = np.asarray(pts, float).reshape(-1, 2)
        out = np.zeros(len(pts))
        for i in range(0, len(pts), 1500):
            w = P[None] - pts[i:i + 1500, None]
            for dx, dy in dirs:
                det = dy * Q[:, 0] - dx * Q[:, 1]
                det = np.where(np.abs(det) < 1e-9, 1e-9, det)
                t = (w[..., 1] * Q[:, 0] - w[..., 0] * Q[:, 1]) / det      # along the ray
                u = (dx * w[..., 1] - dy * w[..., 0]) / det                # along the slab's side
                out[i:i + 1500] += ((t > 0) & (t < reach) & (u >= 0) & (u <= 1)).any(1)
        v = np.clip((out / rays - lo) / (hi - lo), 0, 1)
        return v * v * (3 - 2 * v)
    return f


class Soil:
    """What lies between the slabs and a little way round them. lift(x, y): extra height, e.g. where it has been washed over a slab's edge.
    bed(pts) -> 0-1: where the soil stays above the road although no two slabs are near."""

    def __init__(self, slabs, seed=3, fringe=(0.075, 0.055), level=-0.009, g=0.033, lift=None, rut=0.0, bed=None):
        self.s, self.seed, self.fr, self.level, self.g, self.lift, self.rut, self.bed = slabs, seed, fringe, level, g, lift, rut, bed
        self.rims = []
        for s in slabs:
            self.rims.append(np.c_[s.A, s.top(s.A)])
        self.rim = np.concatenate(self.rims)
        self.A = np.concatenate([s.A for s in slabs]); self.B = np.concatenate([s.B for s in slabs])
        self.Ac = np.concatenate([s.Ac for s in slabs]); self.Bc = np.concatenate([s.Bc for s in slabs])

    def eval(self, pts):
        """height, distance to the nearest slab (0 inside), index of the slab a point lies in (-1: none), that slab's top there"""
        pts = np.asarray(pts, float)
        near = np.sort(np.stack([seg_dist(pts, s.A, s.B) for s in self.s]), 0)
        d = near[0]
        joint = np.clip((0.150 - d - near[1]) / 0.050, 0, 1)          # 1 between two slabs, 0 out on the open road
        if self.bed:
            joint = np.maximum(joint, self.bed(pts))
        who = np.full(len(pts), -1)
        zt = np.full(len(pts), -9.0)
        for i, s in enumerate(self.s):
            m = (np.abs(pts - (s.A.min(0) + s.A.max(0)) / 2) <= (s.A.max(0) - s.A.min(0)) / 2).all(1)
            m[m] = inside(pts[m], s.loop)
            if m.any():
                who[m] = i; zt[m] = s.top(pts[m])
        z = np.empty(len(pts)); lim = np.empty(len(pts))
        for i in range(0, len(pts), 1500):
            q = pts[i:i + 1500]
            w = 1 / (((q[:, None] - self.rim[None, :, :2]) ** 2).sum(2) + 0.0004) ** 1.5
            z[i:i + 1500] = (w * np.clip(self.rim[:, 2], 0.004, 0.024)).sum(1) / w.sum(1)
        for i, (x, y) in enumerate(pts):
            h = 0.0048 * nz(x, y, 5.5, self.seed) + 0.0034 * nz(x, y, 17.0, self.seed + 7) + 0.0014 * nz(x, y, 44.0, self.seed + 9)
            lim[i] = self.fr[0] + self.fr[1] * (1.15 * nz(x, y, 5.0, self.seed + 3) + 0.35 * nz(x, y, 11.0, self.seed + 5))
            out = 0.0 if who[i] >= 0 else min(1.0, d[i] / max(0.03, lim[i]))
            z[i] = max(z[i] + self.level + h, 0.0055 + 0.35 * h)       # a joint is filled to above the road: only the outer rim dives under it
            k = out * out * (3 - 2 * out) * (1 - joint[i])
            z[i] = z[i] * (1 - k) + (-0.016) * k + (self.lift(x, y) if self.lift else 0.0) * (1 - k)
            if self.rut:                                              # the floor of the track: pressed soil, a skin of it over the worn stone
                g = groove(x, y)
                floor = max(0.003, self.rut + 0.0085 * nz(x, y, 3.6, 61.0) + 0.0025 * nz(x, y, 13.0, 62.0) + 0.3 * h)
                z[i] = z[i] * (1 - g) + (floor * (1 - k) - 0.016 * k) * g
        return z, d, who, zt, lim

    def mesh(self, name, mat, uvo=(0, 0)):
        g, rng = self.g, random.Random(self.seed)
        lo, hi = self.A.min(0) - 0.20, self.A.max(0) + 0.20
        nx, ny = int((hi[0] - lo[0]) / g) + 2, int((hi[1] - lo[1]) / (g * 0.866)) + 2
        pts = np.array([(lo[0] + (i + 0.5 * (j % 2)) * g + rng.uniform(-.2, .2) * g, lo[1] + j * g * 0.866 + rng.uniform(-.2, .2) * g) for j in range(ny) for i in range(nx)])
        z, d, who, zt, lim = self.eval(pts)
        # out on the road the soil ends where it dives under z = 0: points close to that line are moved onto it, so that it runs smoothly
        k = np.nonzero((who < 0) & (np.abs(z) < 0.014) & (d > 0.03))[0]
        for _ in range(2):
            e = 0.004
            gx = (self.eval(pts[k] + (e, 0))[0] - self.eval(pts[k] - (e, 0))[0]) / (2 * e)
            gy = (self.eval(pts[k] + (0, e))[0] - self.eval(pts[k] - (0, e))[0]) / (2 * e)
            s2 = np.maximum(gx * gx + gy * gy, 1e-6)
            mv = -(z[k] / s2)[:, None] * np.stack([gx, gy], 1)
            ln = np.linalg.norm(mv, axis=1)
            ok = (ln < 0.42 * g) & (s2 > 0.0009)
            pts[k[ok]] += mv[ok]
            k = k[ok]
            z[k], d[k], who[k], zt[k], lim[k] = self.eval(pts[k])
        near = (who >= 0) & (np.abs(z - zt) < 0.007)                  # never skin to skin with the stone: a little over it or a little under
        z = np.where(near, zt + np.where(z >= zt, 0.007, -0.007), z)
        want = np.where(who >= 0, (z - zt > -0.010) | (d < g * 0.9), z > -0.010)
        d = np.where(who >= 0, 0.0, d)
        crack = seg_dist(pts, self.Ac, self.Bc)                       # fresh breaks hold bare soil, the old joints moss
        b = P.Buf()
        ids = {}

        def vert(k):
            if k not in ids:
                x, y = pts[k]
                damp = max(0.0, min(1.0, 1 - d[k] / 0.05)) * min(1.0, max(0.0, crack[k] - 0.012) / 0.04)
                over = who[k] >= 0 and z[k] > zt[k]                    # washed over a slab: fresh, no moss, not damp
                damp = 0.0 if over else damp
                ids[k] = b.vert((x, y, z[k]), 0.5, groove(x, y) if self.rut else 0.0, 0.03 if over else d[k], cut=0.0, moss=damp * (0.5 + 0.9 * nz(x, y, 2.6, 17.0)))
            return ids[k]
        for j in range(ny - 1):
            for i in range(nx - 1):
                a, c, e, f = j * nx + i, j * nx + i + 1, (j + 1) * nx + i, (j + 1) * nx + i + 1
                for t in (((a, c, e), (c, f, e)) if j % 2 == 0 else ((a, c, f), (a, f, e))):
                    if want[list(t)].any():
                        q = [vert(k) for k in t]
                        cx, cy = np.floor(pts[list(t)].mean(0) / 0.50) * 0.60          # on the atlas it is cut into half-metre squares: they pack far closer than one big net
                        b.face(q, buv=[(b.v[v][0] + uvo[0] + cx, b.v[v][1] + uvo[1] + cy) for v in q])
        self.pts, self.z, self.d, self.who, self.lim = pts, z, d, who, lim
        return b.obj(name, mat, 0)

    def spots(self, n, rng, room=0.010, apart=0.06, weight=None):
        """n places on open soil between the slabs, at least `room` from a slab."""
        ok = np.nonzero((self.who < 0) & (self.d > room) & (self.z > 0.001))[0]
        out = []
        for _ in range(n * 60):
            if len(out) == n:
                break
            k = int(rng.choice(ok)); x, y = self.pts[k]
            if weight and rng.random() > weight(x, y):
                continue
            if all((x - u) ** 2 + (y - w) ** 2 > apart ** 2 for u, w, _ in out):
                out.append((x, y, self.z[k]))
        return out


def swept(x, y):
    """Gravel gathers in drifts, not in a string of beads round the edge."""
    return 0.10 + 2.6 * max(0.0, nz(x, y, 4.2, 88.0))


def tree(stones):
    V_, F_ = [], []
    for o in stones:
        n = len(V_)
        V_ += [v.co.copy() for v in o.data.vertices]
        o.data.calc_loop_triangles()
        F_ += [tuple(n + i for i in p.vertices) for p in o.data.loop_triangles]
    return BVHTree.FromPolygons(V_, F_)


def touching(o, T, near=0.0013, own=False):
    """Faces of o that lie flat against something in T (own: T is o itself, neighbours do not count). Among leaves (small near)
    only faces that look the same way count: a leaf's two sides are always close."""
    me, out = o.data, []
    me.calc_loop_triangles()                                     # by triangles: a leaf's four-sided faces are not flat
    for p in me.loop_triangles:
        q = [me.vertices[i].co for i in p.vertices]
        m = sum(q, V()) / len(q)
        nf = (q[1] - q[0]).cross(q[2] - q[0]).normalized()
        if any((nf.dot(n) if near < 0.001 else abs(nf.dot(n))) > 0.998 for s in (m, *(m.lerp(a, .6) for a in q), *(m.lerp(a, .9) for a in q)) for _, n, i, _ in T.find_nearest_range(s, near)
               if i is not None and not (own and set(p.vertices) & set(me.loop_triangles[i].vertices))):
            out.append(p)
    return out


def grown(make, seed, stones, plants=()):
    """make(seed) -> plants; another way of growing is tried until no leaf lies flat on a stone or on another leaf."""
    T, G = tree(stones), tree(plants) if plants else None
    for k in range(40):
        o = make(seed + 100 * k)
        own = tree([o])
        if not (touching(o, T) or touching(o, own, 0.00035, True) or (G and touching(o, G, 0.00035))
                or any(touching(s, own) for s in stones if len(s.data.polygons) < 4000)):     # small stones can lie on a blade between its own test points
            return o
        bpy.data.objects.remove(o)
    raise RuntimeError('a leaf always touches something')


def settle(soil, stones):
    """Where a face of the soil still lies skin to skin with a stone, press it down 4 mm (it would flicker otherwise)."""
    T = tree(stones)
    me = soil.data
    for turn in range(8):
        low = {i for p in touching(soil, T) for i in p.vertices}
        if not low:
            break
        for i in low:
            me.vertices[i].co.z -= 0.004
    else:
        raise RuntimeError(f'{soil.name}: {len(low)} soil points still touch a stone')
    me.update()
    return soil


def pebbles(name, mat, places, seed=1, r=(0.006, 0.017), angular=False):
    """Road gravel pressed into the soil: flattish broken stones, a flat top and a sloping side; many small ones, few big."""
    b, rng = P.Buf(), random.Random(seed)
    for x, y, z in places:
        R = r[0] + (r[1] - r[0]) * rng.random() ** 1.7
        h = R * rng.uniform(0.40, 0.75); a0 = rng.uniform(0, 6.28)
        m = 5 if angular or R < 0.009 else 6
        sx, sy = rng.uniform(0.95, 1.35), rng.uniform(0.70, 1.0)
        ca, sa = cos(a0), sin(a0)
        tx, ty = rng.uniform(-.35, .35), rng.uniform(-.35, .35)
        tv = rng.random()
        k1 = rng.uniform(0.52, 0.72)
        ang = [2 * pi * (k + rng.uniform(-.28, .28)) / m for k in range(m)]
        el = [rng.uniform(0.82, 1.15) for _ in range(m)]
        ox, oy = rng.uniform(0, 9), rng.uniform(0, 9)
        rows, at = [], []
        for q, u, w in ((k1, 1.0, k1), (1.0, 0.22, 1.20), (0.96, -0.75, 1.55)):
            row, pu = [], []
            for a, e in zip(ang, el):
                px, py = R * q * e * sx * cos(a), R * q * e * sy * sin(a)
                zz = z + h * u + ((tx * px + ty * py) if u > 0.9 else 0.0)
                row.append(b.vert((x + px * ca - py * sa, y + px * sa + py * ca, zz), tv, 0.35, 0.2))
                pu.append((R * w * e * sx * cos(a), R * w * e * sy * sin(a)))
            rows.append(row); at.append(pu)
        uv = lambda p: (x + p[0], y + p[1])
        guv = lambda p: (ox + p[0], oy + p[1])
        for k in range(1, m - 1):
            q = (0, k, k + 1)
            b.face([rows[0][i] for i in q], guv=[guv(at[0][i]) for i in q], buv=[uv(at[0][i]) for i in q])
        for i in range(2):
            for k in range(m):
                j = (k + 1) % m
                q = (at[i][k], at[i + 1][k], at[i + 1][j], at[i][j])
                b.face((rows[i][k], rows[i + 1][k], rows[i + 1][j], rows[i][j]), guv=[guv(p) for p in q], buv=[uv(p) for p in q])
    return b.obj(name, mat, 24)


ARC = (2.20, 1.25, 0.42, -0.42, -1.25, -2.20)          # the points round a leaf's rim


def weeds(name, mat, places, seed=5, leaf=(0.0095, 0.0130), units=20):
    """Small round-leaved weeds: four to six leaves on short stalks, each leaf a shallow cup, both faces."""
    b, rng = P.Buf(), random.Random(seed)
    for x, y, z in places:
        a0 = rng.uniform(0, 6.28)
        n = rng.randint(4, 6)
        for k in range(n):
            a = a0 + 2 * pi * k / n + rng.uniform(-.25, .25)
            ln, hh = rng.uniform(0.012, 0.024), rng.uniform(0.010, 0.022)
            r = rng.uniform(*leaf); tv = rng.uniform(0.15, 0.75)
            o = V((x, y, z)); d = V((cos(a), sin(a), 0)); s = V((-d.y, d.x, 0))
            c = o + d * ln + V((0, 0, hh)); up = rng.uniform(-0.15, 0.35)
            for flip in (1, -1):
                off = V((0, 0, 0.0003 * flip))
                root = [b.vert(o + s * (0.0011 * q) + off, tv, 0.15) for q in (-1, 1)]
                neck = [b.vert(c - d * r + s * (0.0009 * q) + off, tv, 0.45) for q in (-1, 1)]
                mid = b.vert(c + V((0, 0, -0.10 * r)) + off, tv, 0.62)
                ring = [neck[0], neck[1]] + [b.vert(c + d * (r * cos(t)) * 1.06 + s * (r * sin(t)) + V((0, 0, up * r * (1 + cos(t)) / 2 + 0.12 * r)) + off, tv, 0.95) for t in ARC]
                b.face((root[0], root[1], neck[1], neck[0])[::flip], buv=[(-.0011, 0), (.0011, 0), (.0009, ln), (-.0009, ln)][::flip])
                uv = [(-.0009, ln), (.0009, ln)] + [(r * sin(t), ln + r + r * cos(t)) for t in ARC]
                for i in range(len(ring)):
                    j = (i + 1) % len(ring)
                    b.face((mid, ring[j], ring[i])[::-flip], buv=[(0.0, ln + r), uv[j], uv[i]][::-flip])
    o = P.repeat(b.obj(name, mat, 0), (4 + 3 * (2 + len(ARC))) * 2, units)
    o['ao_min'] = 0.80
    return o


def tufts(name, mat, places, seed, h=(0.055, 0.100), blades=(11, 17)):
    rng = random.Random(seed)
    return P.grass(name, mat, [(x, y, z - 0.002, rng.randint(*blades), rng.uniform(*h), 0.0085, (0.0, 0.0)) for x, y, z in places], seed=seed, width=0.0019, splay=(0.50, 1.25))


def mats():
    return dict(stone=G.worn_slab('GD_WornSlab'), soil=G.road_soil('GD_RoadSoil'), blade=G.blade('GD_RoadBlade', fresh=True), leaf=G.weed_leaf('GD_WeedLeaf'))


def lay(slabs, name, mat):
    """All slabs as one mesh; on the packer's table they lie apart, two metres from each other."""
    b = P.Buf()
    for i, s in enumerate(slabs):
        s.mesh(b, (3.0 * (i % 6), 4.0 * (i // 6)))
    return b.obj(name, mat, 50)


def from_picture(poly, ox, oy, k):
    """Pixels of the three-view's plan (y down) to metres (y up)."""
    return ccw([((x - ox) / k, (oy - y) / k) for x, y in poly])


def pack_info(slabs, z):
    return dict(category='structure: a stretch of paving (10-29 grounding rules)', design_bury_m=0.10,
                floor_dressing=dict(z_min_m=-0.20, z_max_m=z, note='z = 0 is the road surface; the slabs go 0.10 m into it'))


ROAD_VIEWS = {
    'plan': dict(loc=(0, 0, 7.0), look=(0, 0.0001, 0), lens=60, res=(900, 1240)),
    'walk': dict(loc=(0.0, -3.15, 1.60), look=(0, -0.10, 0), lens=35, res=(1500, 1000)),
    'S1': dict(warm=True, loc=(0.25, -3.6, 1.60), look=(-0.05, 0.3, 0.0), lens=32, res=(1500, 1000)),
    'low': dict(loc=(2.35, -1.75, 0.42), look=(0, 0, 0.0), lens=40, res=(1500, 800)),
    'joint': dict(loc=(0.42, -0.95, 0.52), look=(0.10, -0.42, 0.01), lens=45, res=(1500, 1000)),
    'edge': dict(loc=(1.55, 0.05, 0.45), look=(0.75, 0.55, 0.0), lens=45, res=(1500, 1000)),
}


def view_ground(sc):
    """The dirt road it lies in, only for looking."""
    return G.road_soil('ViewRoad', open_road=True)
