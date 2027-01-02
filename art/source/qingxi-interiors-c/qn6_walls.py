"""QN06 / QN07: the four walls of the empty house, fifth round. One piece per wall, origin on its centre line at floor level, the room on -Y.
References: art/references/QN06/walls-r5-cand-1.png (elevations) and ruin-r5-cand-2.png (the room).

What is there, from the back: a mud face; field stones at the foot; sun-dried bricks where the plaster has gone; the plaster, 2-3 cm of clay and straw
with a lime coat. The plaster lets go in scales, so its edge runs in lobes with points between them: it is laid as discs round scattered
points, and the discs in the lost places are left out. Its lips stand off the wall. The rain came in at the back right corner.
"""
from math import sin, cos, pi, hypot, atan2, exp, floor, sqrt
import random
import numpy as np
from mathutils import noise, Matrix
from mathutils.geometry import delaunay_2d_cdt
import qn5_kit as K
from qn5_kit import V, P, G
import qn5_mats as MM

ID = 'QN06'
REF = 'art/references/QN06/walls-r5-cand-1.png'
FACE, BACK, MUD, OUT = -.175, -.150, -.126, .175
WIN = lambda c: (c - .45, c + .45, 1.0, 1.9)
DOOR = (-.5, .5, 0.0, 2.1)
EAVE = 3.60
ROOF = lambda d: 4.815 - .4142 * abs(d)                                                       # the underside of the tiles over a point d from the ridge


def blob(u, z, w, h, k=0):
    r = random.Random(int(abs(u * 100) + z * 1000) + k)
    return [(u + w / 2 * x * r.uniform(.75, 1.15), z + h / 2 * y * r.uniform(.75, 1.15)) for x, y in ((-1, -.7), (-.75, .35), (-.1, .9), (.45, .75), (1, .95), (.85, 0), (.3, -.35), (.1, -.95))]


# lost: outlines where the plaster has come off; wet: which end stands under the hole; top: height of the wall at u
W = {
    'Wall_Back': dict(half=3.15, run=.35, seed=11, holes=[WIN(0.0)], wet=1, tone=.5, lost=[
        [(-3.4, .2), (-3.02, 1.25), (-2.72, 2.05), (-2.62, 2.78), (-2.25, 2.86), (-2.22, 2.25), (-1.95, 1.62), (-1.50, 1.22), (-1.22, .70), (-1.1, .2)],
        [(1.05, .3), (1.55, .85), (2.05, 1.12), (2.42, 1.75), (2.70, 2.35), (2.62, 3.7), (3.4, 3.7), (3.4, .3)],
        blob(-.70, 1.62, .42, .40), blob(-.55, .78, .80, .30), blob(-1.35, 2.42, .30, .20), blob(1.12, 2.05, .30, .22), blob(.85, 1.02, .22, .22),
        blob(1.62, 2.50, .26, .20), blob(-3.0, 2.9, .30, .34), blob(.35, 2.62, .22, .14), blob(1.9, 3.15, .22, .18)],
        crack=[(.45, 1.02), (.66, .92), (.86, .84), (1.02, .68), (1.12, .58)],
        top=lambda u: EAVE - .62 * max(0.0, min(1.0, (u - 1.35) / 1.1)) ** 1.3),
    'Wall_Right': dict(half=2.73, run=0.0, seed=23, holes=[], wet=-1, tone=.5, lost=[
        [(-2.9, .2), (-2.9, 4.0), (-2.30, 4.0), (-2.20, 2.55), (-1.95, 1.90), (-1.55, 1.45), (-1.10, 1.02), (-.80, .2)],
        blob(-.15, 1.98, .55, .36), blob(.30, .76, .46, .30), blob(1.48, 1.30, .62, .44), blob(2.25, .78, .80, .52), blob(.95, 2.62, .34, .24), blob(-.9, 2.70, .26, .22),
        blob(1.95, 2.35, .26, .18), blob(-1.38, 2.2, .24, .20), blob(.55, 3.30, .44, .24), blob(1.75, 3.25, .22, .2)],
        crack=[(-.95, 3.3), (-.86, 2.95), (-.98, 2.6), (-.82, 2.25), (-.90, 2.0)],
        top=lambda u: ROOF(u) - .55 * max(0.0, min(1.0, (-u - .95) / 1.1)) ** 1.2),
    'Wall_Left': dict(half=2.73, run=0.0, seed=37, holes=[], wet=0, tone=.46, lost=[
        [(.60, .2), (.92, .82), (1.40, 1.02), (1.72, 1.66), (2.02, 1.98), (2.30, 1.44), (2.9, 1.10), (2.9, .2)],
        [(-2.9, .2), (-2.9, 1.12), (-2.45, 1.30), (-2.10, .92), (-1.66, .80), (-1.50, .2)],
        blob(-1.40, 1.95, .56, .42), blob(-.25, 1.42, .34, .26), blob(.30, 2.42, .28, .20), blob(1.0, 2.95, .40, .26), blob(-2.05, 2.75, .30, .26), blob(-.62, .82, .36, .24),
        blob(-.55, 3.45, .5, .26)], crack=[(.25, 1.0), (.40, 1.35), (.30, 1.75), (.48, 2.15), (.42, 2.6)], top=lambda u: ROOF(u)),
    'Wall_Front': dict(half=3.15, run=.35, seed=53, holes=[DOOR, WIN(-1.5), WIN(1.5)], wet=0, tone=.5, lost=[
        [(2.05, .2), (2.26, 1.10), (2.52, 1.85), (2.82, 2.42), (3.4, 2.55), (3.4, .2)], [(-.95, 2.30), (-.62, 2.78), (-.15, 2.84), (.02, 2.42), (-.45, 2.18)],
        blob(-1.95, .82, .80, .36), blob(.76, 1.15, .28, .80), blob(-2.60, 1.85, .44, .36), blob(-2.45, 2.85, .5, .28), blob(1.0, 3.0, .30, .20), blob(1.45, .84, .42, .22)],
        crack=[(-1.05, 1.9), (-.92, 2.25), (-1.0, 2.6), (-.86, 2.95)], top=lambda u: EAVE),
}


# ------------------------------------------------------------------ noise on whole grids
def perlin(x, y, seed):
    """Gradient noise, -1..1, on arrays."""
    rng = np.random.default_rng(int(seed * 1000) % (2 ** 31))
    pm = rng.permutation(256); pm = np.concatenate([pm, pm])
    an = rng.uniform(0, 2 * pi, 256); gx, gy = np.cos(an), np.sin(an)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - x0, y - y0
    w = lambda t: t * t * t * (t * (t * 6 - 15) + 10)
    def g(i, j):
        h = pm[pm[(x0 + i) & 255] + ((y0 + j) & 255)]
        return gx[h] * (fx - i) + gy[h] * (fy - j)
    a, b = g(0, 0) + w(fx) * (g(1, 0) - g(0, 0)), g(0, 1) + w(fx) * (g(1, 1) - g(0, 1))
    return (a + w(fy) * (b - a)) * 1.5


def fbm(x, y, f, seed, n=3):
    return sum(perlin(x * f * 2 ** k, y * f * 2 ** k, seed + k * 1.7) * .5 ** k for k in range(n))


def poly_sd(U, Z, pts):
    d, ins = np.full(U.shape, 1e9), np.zeros(U.shape, bool)
    for (ax, az), (bx, bz) in zip(pts[-1:] + pts[:-1], pts):
        ex, ez, wx, wz = bx - ax, bz - az, U - ax, Z - az
        t = np.clip((wx * ex + wz * ez) / (ex * ex + ez * ez), 0, 1)
        d = np.minimum(d, (wx - ex * t) ** 2 + (wz - ez * t) ** 2)
        if abs(bz - az) > 1e-9:
            ins ^= ((az > Z) != (bz > Z)) & (U < (bx - ax) * (Z - az) / (bz - az) + ax)
    return np.sqrt(d) * np.where(ins, 1, -1)


class Field:
    """Everything about a wall that is known as a picture: 1 cm to the cell."""
    st = .01

    def __init__(s, c):
        s.c, sd = c, c['seed'] * 1.37
        s.hu, s.z1 = c['half'] + .02, 4.9
        s.u, s.z = np.arange(-s.hu - .02, s.hu + .03, s.st), np.arange(0, s.z1, s.st)
        U, Z = np.meshgrid(s.u, s.z)
        s.foot_u = .50 + .10 * perlin(s.u * .9, s.u * 0 + .5, sd) + .035 * perlin(s.u * 5, s.u * 0 + .5, sd + 1)
        loss = np.full(U.shape, -9.0)
        for k, p in enumerate(c['lost']):
            loss = np.maximum(loss, poly_sd(U, Z, p))
        loss += .10 * fbm(U, Z, 1.6, sd + 2, 3) + .05 * fbm(U, Z, 6.0, sd + 3, 2)
        loss = np.maximum(loss, s.foot_u[None] + .05 - Z + .11 * np.maximum(0, fbm(U, Z * .2, 1.7, sd + 4, 2)))
        loss = np.maximum(loss, (fbm(U, Z, 2.1, sd + 5, 2) + .16 * np.clip(1.6 - Z, 0, 1) - .60) * .3)                      # single scales gone anywhere
        # the plaster that is left: discs round points that have not been lost
        rng = np.random.default_rng(c['seed'])
        step = .088
        F = np.full(U.shape, -1.0)
        r0 = int(.17 / s.st)
        for i in range(int(2 * s.hu / step) + 3):
            for j in range(int(s.z1 / step) + 2):
                pu, pz = -s.hu - step + (i + .5 * (j % 2)) * step + rng.uniform(-.034, .034), (j - .5) * step + rng.uniform(-.034, .034)
                r = rng.uniform(.070, .112)
                a, b = int(round((pz - s.z[0]) / s.st)), int(round((pu - s.u[0]) / s.st))
                if loss[min(max(a, 0), len(s.z) - 1), min(max(b, 0), len(s.u) - 1)] > 0:
                    continue
                ja, jb, ia, ib = max(0, a - r0), min(len(s.z), a + r0), max(0, b - r0), min(len(s.u), b + r0)
                if ja >= jb or ia >= ib:
                    continue
                q = F[ja:jb, ia:ib]
                np.maximum(q, r - np.hypot(U[ja:jb, ia:ib] - pu, Z[ja:jb, ia:ib] - pz), out=q)
        F += .010 * fbm(U, Z, 14, sd + 6, 2) + .005 * perlin(U * 60, Z * 60, sd + 7)
        F = s.reach(F)
        if c.get('least'):
            F = no_pinholes(F, c['least'] / s.st ** 2)
        if c.get('crack'):
            p = c['crack']
            d = np.full(U.shape, 9.0)
            for (ax, az), (bx, bz) in zip(p, p[1:]):
                ex, ez = bx - ax, bz - az
                t = np.clip(((U - ax) * ex + (Z - az) * ez) / (ex * ex + ez * ez), 0, 1)
                d = np.minimum(d, np.hypot(U - ax - ex * t + .020 * perlin(U * 9, Z * 9, sd + 8), Z - az - ez * t + .020 * perlin(U * 9 + 5, Z * 9, sd + 9)))
            F = np.minimum(F, d - .0035 - .004 * np.maximum(0, perlin(U * 6, Z * 6, sd + 10)))
        s.top_u = np.array([c['top'](u) for u in s.u])
        worn = s.top_u < np.array([(EAVE if c['half'] > 3 else ROOF(u)) - .01 for u in s.u])
        worn &= not c.get('flat')
        s.top_u = s.top_u + np.where(worn, .060 * perlin(s.u * 3.1, s.u * 0 + .3, sd + 11) + .035 * perlin(s.u * 11, s.u * 0 + .3, sd + 12), .006 * perlin(s.u * 7, s.u * 0 + .3, sd + 13))
        F = np.minimum(F, (s.top_u - .010)[None] - Z)
        for a, b, lo, hi in c['holes']:                                                      # openings, and the timber over each
            e = .004 * perlin(U * 8, Z * 8, sd + 14)
            inn = np.minimum(np.minimum(U - a, b - U), np.minimum(Z - lo if lo else Z + 9, hi - Z))
            F = np.minimum(F, -inn + e * .6)
            w, t = (.72, .135) if not lo else (.54, .095)
            cu = (a + b) / 2
            F = np.minimum(F, -np.minimum(w - abs(U - cu), np.minimum(Z - hi + .02, hi + t - Z)) + .008 * perlin(U * 14, Z * 14, sd + 15))
        F = np.minimum(F, np.minimum(U + c['half'] + .012, c['half'] + .012 - U))
        s.F = F
        g = 1 - np.abs(s.u - c['wet'] * c['half']) / 1.9 if c['wet'] else s.u * 0
        under = np.clip(g, 0, 1)[None] * np.ones_like(Z)
        s.wet = np.clip(under * (.74 + .7 * fbm(U, Z * .30, 1.5, sd + 16, 3)) + .28 * np.clip(.55 - Z + .25 * fbm(U, Z, 2.0, sd + 17, 2), 0, 1) / .55, 0, 1)
        s.rel = .010 * perlin(U * 1.3, Z * 1.3, sd + 18) + .0045 * perlin(U * 4.1, Z * 4.1, sd + 19)
        s.lip = np.clip(.5 + 1.3 * fbm(U, Z, 2.4, sd + 20, 2), 0, 1)

    def reach(s, F):
        """A true distance again (in cells, a few sweeps) near the edge of the discs."""
        return np.clip(F, -.2, .2)

    def at(s, A, u, z):
        x, y = (u - s.u[0]) / s.st, (z - s.z[0]) / s.st
        x, y = min(max(x, 0), A.shape[1] - 1.001), min(max(y, 0), A.shape[0] - 1.001)
        i, j = int(x), int(y); fx, fy = x - i, y - j
        return float((A[j, i] * (1 - fx) + A[j, i + 1] * fx) * (1 - fy) + (A[j + 1, i] * (1 - fx) + A[j + 1, i + 1] * fx) * fy)


def no_pinholes(F, least):
    """Chips of fewer than `least` cells are closed again: from across the room they are only black dots."""
    left = F <= 0
    for j, i in np.argwhere(left):
        if not left[j, i]:
            continue
        left[j, i] = False; todo, got = [(j, i)], []
        while todo:
            a, b = todo.pop(); got.append((a, b))
            for m, n in ((a - 1, b), (a + 1, b), (a, b - 1), (a, b + 1)):
                if 0 <= m < F.shape[0] and 0 <= n < F.shape[1] and left[m, n]:
                    left[m, n] = False; todo.append((m, n))
        if len(got) < least:
            for q in got:
                F[q] = .014
    return F


def contour(A, lv, u0, z0, st):
    """Polylines along A = lv."""
    B = A - lv
    B[B == 0] = 1e-9
    s = B > 0
    nx, seg = {}, {}
    cells = np.argwhere((s[:-1, :-1] != s[1:, :-1]) | (s[:-1, :-1] != s[:-1, 1:]) | (s[:-1, :-1] != s[1:, 1:]))
    pt = {}
    def cut(j, i, jj, ii):
        k = (j, i, jj, ii)
        if k not in pt:
            a, b = B[j, i], B[jj, ii]; t = a / (a - b)
            pt[k] = (u0 + (i + (ii - i) * t) * st, z0 + (j + (jj - j) * t) * st)
        return k
    adj = {}
    for j, i in cells:
        e = []
        for (a, b) in (((j, i), (j, i + 1)), ((j, i + 1), (j + 1, i + 1)), ((j + 1, i), (j + 1, i + 1)), ((j, i), (j + 1, i))):
            if s[a] != s[b]:
                e.append(cut(*a, *b))
        for p, q in ([(e[0], e[1])] if len(e) == 2 else [(e[0], e[1]), (e[2], e[3])] if s[j, i] != (B[j:j + 2, i:i + 2].mean() > 0) else [(e[0], e[3]), (e[1], e[2])]):
            adj.setdefault(p, []).append(q); adj.setdefault(q, []).append(p)
    out, seen = [], set()
    for st_ in sorted(adj, key=lambda k: len(adj[k])):
        if st_ in seen:
            continue
        line, k = [st_], st_; seen.add(k)
        while True:
            n = [q for q in adj[k] if q not in seen]
            if not n:
                break
            k = n[0]; seen.add(k); line.append(k)
        out.append(([pt[k] for k in line], st_ in adj[line[-1]] and len(line) > 2))
    return out


def thin(line, closed, tol):
    """Douglas-Peucker."""
    p = np.array(line)
    if closed:
        k = int(np.argmax(((p - p[0]) ** 2).sum(1)))
        if k == 0:
            return line[:1]
        return thin(line[:k + 1], False, tol)[:-1] + thin(line[k:] + line[:1], False, tol)[:-1]
    keep, todo = {0, len(p) - 1}, [(0, len(p) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        d = p[b] - p[a]; n = max(1e-9, hypot(*d))
        q = p[a + 1:b] - p[a]
        e = np.abs(q[:, 0] * d[1] - q[:, 1] * d[0]) / n
        k = int(np.argmax(e))
        if e[k] > tol:
            keep.add(a + 1 + k); todo += [(a, a + 1 + k), (a + 1 + k, b)]
    return [tuple(line[i]) for i in sorted(keep)]


def mesh2d(f, lines, pts, test, cuts_u=(), cuts_z=()):
    """Triangles of the region where test(u, z), with the lines and cuts as edges."""
    vs, es = [], []
    for ln, cl in lines:
        a = len(vs); vs += [V(p) for p in ln]
        es += [(a + i, a + i + 1) for i in range(len(ln) - 1)] + ([(a + len(ln) - 1, a)] if cl else [])
    lo, hi = -f.hu, f.hu
    def cut_line(p, q, step=.12):                                                            # in short pieces, or it lies straight across the dents like a ruled line
        a, n = len(vs), max(1, round(hypot(q[0] - p[0], q[1] - p[1]) / step))
        vs.extend(V((p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n)) for k in range(n + 1))
        es.extend((a + k, a + k + 1) for k in range(n))
    for u in cuts_u:
        cut_line((u, -.01), (u, f.z1))
    for z in cuts_z:
        cut_line((lo - .05, z), (hi + .05, z))
    vs += [V(p) for p in pts if min(abs(p[0] - u) for u in cuts_u or (99,)) > .035 and min(abs(p[1] - z) for z in cuts_z or (99,)) > .035]
    v, _, t, *_ = delaunay_2d_cdt(vs, es, [], 0, 1e-5)
    v = [tuple(p) for p in v]
    return v, [q for q in t if test(sum(v[i][0] for i in q) / 3, sum(v[i][1] for i in q) / 3)]


TILE = 1.14                                                                                  # the sheet is cut into squares of this size to fill its atlas


def plaster(f, name, mat, part):
    """part -1, 1: the half left or right of the middle."""
    c = f.c
    cu = f.mid
    A = f.F.copy()
    A[:, 0] = A[:, -1] = -.05; A[-1] = -.05
    lines = [(thin(l, cl, .0028), cl) for l, cl in contour(A.copy(), 0.0, f.u[0], f.z[0], f.st) if len(l) > 7]
    lines = [q for q in lines if len(q[0]) > 2]
    pts = []
    for lv, sp, tol in ((.022, .045, .005), (.060, .09, .010)):
        for l, cl in contour(A.copy(), lv, f.u[0], f.z[0], f.st):
            d = 0
            for p, q in zip(l, l[1:]):
                d += hypot(q[0] - p[0], q[1] - p[1])
                if d > sp:
                    pts.append(q); d = 0
    rng = random.Random(c['seed'])
    for i in range(int(2 * f.hu / .15) + 1):
        for j in range(int(f.z1 / .15) + 1):
            p = (-f.hu + (i + .5 * (j % 2)) * .15 + rng.uniform(-.03, .03), j * .15 + rng.uniform(-.03, .03))
            if f.at(A, *p) > .085:
                pts.append(p)
    cuts_u = [cu] + [cu + TILE * k for k in (-3, -2, -1, 1, 2, 3)]
    cuts_z = [.62 + TILE * k for k in range(4)]
    v, t = mesh2d(f, lines, pts, lambda u, z: f.at(f.F, u, z) > 0 and (u - cu) * part > 0, cuts_u, cuts_z)
    b = K.buf()
    def front(i):
        u, z = v[i]
        d = max(0.0, f.at(f.F, u, z))
        l = f.at(f.lip, u, z)
        return V((u, FACE + f.at(f.rel, u, z) - .014 * l * exp(-d / .030), z)), d
    att = lambda u, z, d: dict(edge=min(1.0, d / .2), cut=min(1.0, max(0.0, f.at(f.top_u[None].repeat(2, 0), u, 0) - z) / 5), moss=f.at(f.wet, u, z))
    ids = {}
    used = sorted({i for q in t for i in q})
    for i in used:
        p, d = front(i); ids[i] = b.vert(p, c['tone'], **att(*v[i], d))
    cell = lambda q: (floor((sum(v[i][0] for i in q) / 3 - cu) / TILE), floor((sum(v[i][1] for i in q) / 3 - .62) / TILE))
    edges = {}
    for q in t:
        a = (v[q[1]][0] - v[q[0]][0]) * (v[q[2]][1] - v[q[0]][1]) - (v[q[2]][0] - v[q[0]][0]) * (v[q[1]][1] - v[q[0]][1])
        q = q if a > -1e-9 else q[::-1]                                                      # seen from -Y: u to the right, z up
        k = cell(q)
        g = [v[i] for i in q]
        if abs(a) > 1e-9:
            b.face([ids[i] for i in q], g, buv=[(u + 20 * k[0], z + 20 * k[1]) for u, z in g])
        for m in range(3):
            edges[q[m], q[(m + 1) % 3]] = k
    deep = lambda u, z: next((h for h in c['holes'] if h[0] - .03 < u < h[1] + .03 and h[2] - .03 < z < h[3] + .012), None)
    rim = {}
    def back(i):
        if i not in rim:
            u, z = v[i]
            p, d = front(i)
            e = .012
            gx, gz = f.at(f.F, u + e, z) - f.at(f.F, u - e, z), f.at(f.F, u, z + e) - f.at(f.F, u, z - e)
            n = max(1e-6, hypot(gx, gz))
            y2 = BACK + .020 if not deep(u, z) else OUT - .004
            s = .004 if not deep(u, z) else 0.0
            a = att(u, z, 0)
            rim[i] = (b.vert(p, c['tone'], **a), b.vert((u - gx / n * s, p.y + .010, z - gz / n * s), c['tone'], 1.0 if not deep(u, z) else 0.0, **a), b.vert((u + gx / n * .010 * (s > 0), y2, z + gz / n * .010 * (s > 0)), c['tone'], 1.0 if not deep(u, z) else 0.0, **a))
        return rim[i]
    run = 0.0
    for (i, j), k in edges.items():
        if (j, i) in edges:
            continue
        u, z = (v[i][0] + v[j][0]) / 2, (v[i][1] + v[j][1]) / 2
        if abs(u - cu) < 1e-4 or abs(u) > c['half'] + .008 or z < .005:
            continue
        A_, B_ = back(i), back(j)
        ln = hypot(v[j][0] - v[i][0], v[j][1] - v[i][1])
        dd = .35 if deep(u, z) else .036
        ou, oz = v[i]
        for (r0, r1, y0, y1) in ((0, 1, 0, .012), (1, 2, .012, dd)):
            g = [(ou, oz + y0), (ou, oz + y1), (ou + ln, oz + y1), (ou + ln, oz + y0)]
            b.face((A_[r0], A_[r1], B_[r1], B_[r0]), g, buv=[(run + (0 if m < 2 else ln), 60 + 2 * (run // 1.2) + y) for m, (x, y) in enumerate(((0, y0), (0, y1), (1, y1), (1, y0)))], smooth=True, small=1.0 if dd < .1 else .8)
        run += ln
    return b.obj(name, mat, 42)


def rounded(b, u0, u1, z0, z1, yf, yb, r, tv, seed, nu, nz, moss, rough=.006, bulge=.006, guv=None, wob=0.0):
    """A brick or a stone in the wall's face: rounded front, sides going back to yb."""
    w, h = u1 - u0, z1 - z0
    cu, cz = (u0 + u1) / 2, (z0 + z1) / 2
    us = [-1, -1 + 2 * r / w] + [(-1 + 2 * r / w) + (2 - 4 * r / w) * k / nu for k in range(1, nu)] + [1 - 2 * r / w, 1]
    zs = [-1, -1 + 2 * r / h] + [(-1 + 2 * r / h) + (2 - 4 * r / h) * k / nz for k in range(1, nz)] + [1 - 2 * r / h, 1]
    N, Mz = len(us) - 1, len(zs) - 1
    def p(i, j):
        x, y = us[i], zs[j]
        cx, cy = max(0.0, abs(x) - (1 - 2 * r / w)) / (2 * r / w), max(0.0, abs(y) - (1 - 2 * r / h)) / (2 * r / h)
        d = hypot(cx, cy)
        k = min(1.0, 1 / d) if d > 1 else 1.0                                                # round the corners off
        X = x if cx == 0 else (x / abs(x)) * (1 - 2 * r / w + 2 * r / w * cx * k)
        Y = y if cy == 0 else (y / abs(y)) * (1 - 2 * r / h + 2 * r / h * cy * k)
        u, z = cu + X * w / 2, cz + Y * h / 2
        n = noise.noise(V((u * 9, z * 9, seed))) * rough + noise.noise(V((u * 26, z * 26, seed + 3))) * rough * .5
        dp = (1 - min(1.0, d) ** 2) ** .5 if d < 1 else 0.0
        y_ = yf + (1 - dp) * r * .9 + n - bulge * (1 - X * X) * (1 - Y * Y)
        if wob:
            u += wob * w * noise.noise(V((X * 1.3, Y * 1.3, seed + 9))); z += wob * h * noise.noise(V((X * 1.3, Y * 1.3, seed + 17)))
        return V((u, y_, z))
    o = (seed * .731) % 7
    ids = [[b.vert(p(i, j), tv, moss=moss(u0, z0)) for j in range(Mz + 1)] for i in range(N + 1)]
    for i in range(N):
        for j in range(Mz):
            q = (ids[i][j], ids[i + 1][j], ids[i + 1][j + 1], ids[i][j + 1])
            g = [(b.v[k][0], b.v[k][2]) for k in q]
            b.face(q, g, buv=[(x - cu, y - cz) for x, y in g])
    ring = [(i, 0) for i in range(N)] + [(N, j) for j in range(Mz)] + [(i, Mz) for i in range(N, 0, -1)] + [(0, j) for j in range(Mz, 0, -1)]
    bk = {}
    l = 0
    for a, c in zip(ring, ring[1:] + ring[:1]):
        for q in (a, c):
            if q not in bk:
                t = V(b.v[ids[q[0]][q[1]]]); bk[q] = b.vert((t.x, yb, t.z), tv, moss=moss(u0, z0))
        A, C = ids[a[0]][a[1]], ids[c[0]][c[1]]
        ln = (V(b.v[A]) - V(b.v[C])).length; dy = yb - b.v[A][1]
        g = [(l, 0), (l, dy), (l + ln, dy), (l + ln, 0)]
        b.face((A, bk[a], bk[c], C), g, buv=[(x + 3 + o, y + 9) for x, y in g], small=.7)
        l += ln


def boulder(b, cu, cz, w, h, dep, tv, seed, moss, tilt=0.0, n=14, rings=4):
    """A river stone in the foot of the wall: no two outlines alike, the face flattened here and there, set a little askew."""
    ct, st, yb, rim = cos(tilt), sin(tilt), -.120, -.158
    nn = lambda x, y, k: noise.noise(V((x, y, seed + k)))
    def p(r, t):
        x, z = cos(t), sin(t)
        k = (abs(x) ** 2.8 + abs(z) ** 2.8) ** (-1 / 2.8) * (1 + .20 * nn(x * .9, z * .9, 1) + .09 * nn(x * 2.6, z * 2.6, 2))
        x, z = r * k * x * w / 2, r * k * z * h / 2
        d = (1 - r ** 2.4) ** .5
        d *= 1 + .34 * nn(x * 6, z * 6, 3) + .16 * nn(x * 17, z * 17, 4)
        return V((cu + x * ct - z * st, rim - dep * d, max(.0, cz + x * st + z * ct)))
    R = [0.0] + [((k + 1) / rings) ** .62 for k in range(rings)]
    ids = [[b.vert(p(0, 0), tv, moss=moss(cu, cz))]] + [[b.vert(p(r, 2 * pi * i / n), tv, moss=moss(cu, cz)) for i in range(n)] for r in R[1:]]
    def put(q, g=None, small=None):
        g = g or [(b.v[k][0], b.v[k][2]) for k in q]
        kw = dict(small=small) if small else dict(buv=[(x - cu, y - cz) for x, y in g])
        b.face(q, g, **kw)
    for i in range(n):
        k = (i + 1) % n
        put((ids[0][0], ids[1][i], ids[1][k]))
        for r in range(1, rings):
            put((ids[r][i], ids[r + 1][i], ids[r + 1][k], ids[r][k]))
    bk = [b.vert((b.v[q][0], yb, b.v[q][2]), tv, moss=moss(cu, cz)) for q in ids[-1]]
    l, o = 0.0, (seed * .731) % 7
    for i in range(n):
        k = (i + 1) % n
        A, C = ids[-1][i], ids[-1][k]
        ln = (V(b.v[A]) - V(b.v[C])).length
        g = [(l, 0), (l, rim - yb), (l + ln, rim - yb), (l + ln, 0)]
        b.face((A, bk[i], bk[k], C), g, buv=[(x + 3 + o, y + 9) for x, y in g], small=.7)
        l += ln


def stones(f, b):
    """The biggest river stones on the ground, smaller ones fitted over their joints, chips wedged into the gaps: sizes as they came from the stream."""
    c, rng = f.c, random.Random(f.c['seed'] * 7)
    gaps = [(h[0] - .02, h[1] + .02) for h in c['holes'] if not h[2]]
    end = c['half'] - .002
    spans = []
    x = -end
    for a, d in gaps:
        spans.append((x, a)); x = d
    spans.append((x, end))
    ms = lambda u, z: min(1.0, .8 * f.at(f.wet, u, z) + .15)
    top = lambda u: f.at(f.foot_u[None].repeat(2, 0), u, 0)
    sd = lambda: rng.randrange(10 ** 6) * .001
    for a, d in spans:
        z = [-.02] * 400
        ix = lambda u: max(0, min(399, int((u + 4) / .02)))
        below = []
        for row, (w0, w1, h0, h1) in enumerate(((.20, .50, .17, .31), (.15, .40, .12, .25), (.11, .28, .08, .16), (.08, .18, .05, .11))):
            u, joints = a, []
            while u < d - .01:
                c_ = [rng.uniform(w0, w1) for _ in range(5)]                          # of five at hand the one whose end covers a joint best
                w = max(c_, key=lambda q: min([abs(u + q - t) for t in below] or [0]) + rng.uniform(0, .05))
                if d - u - w < .14:
                    w = d - u
                w = min(w, .56)
                lo = sum(z[ix(u + w * t)] for t in (.2, .35, .5, .65, .8)) / 5
                h = min(rng.uniform(h0, h1), w * rng.uniform(.78, .98))
                if lo + h * .5 > top(u + w / 2) + (.0 if row < 3 else -.02) or (row == 3 and rng.random() < .20):
                    joints.append(u); u += w; continue
                lean = atan2(z[ix(u + w * .8)] - z[ix(u + w * .2)], w * .6) * .6 + rng.gauss(0, .05) if row else rng.gauss(0, .04)
                lean = max(-.22, min(.22, lean))
                boulder(b, u + w / 2, lo + h / 2 - (.012 if row else 0), w * 1.02, h * 1.05, min(.074, .028 + .25 * min(w, h) * rng.uniform(.7, 1.15)), rng.uniform(.0, 1.0), sd(), ms, lean)
                for k in range(ix(u), ix(u + w) + 1):
                    t = ((k * .02 - 4) + .01 - u - w / 2) / (w / 2)
                    z[k] = max(z[k], lo + h * (.5 + .5 * max(0.0, 1 - abs(t) ** 2.8) ** (1 / 2.8)) - .018)
                joints.append(u); u += w
            for u in joints[1:]:                                                             # the notch where two shoulders meet
                w, h = rng.uniform(.055, .12), rng.uniform(.045, .085)
                zz = z[ix(u)]
                if zz > .05 and rng.random() < .75 and zz + h * .6 < top(u) + .02:
                    boulder(b, u + rng.gauss(0, .008), zz + h * .28, w, h, rng.uniform(.018, .040), rng.uniform(.0, .8), sd(), ms, rng.gauss(0, .3), 9, 2)
                    for k in range(ix(u - w * .4), ix(u + w * .4) + 1):
                        z[k] = max(z[k], zz + h * .62)
            below = joints


def bricks(f, b):
    c, rng = f.c, random.Random(f.c['seed'] * 13)
    ch, j = .118, .008
    ms = lambda u, z: .62 * f.at(f.wet, u, z)
    row, z = 0, .36
    while z < 4.8:
        u = -c['half'] - rng.uniform(0, .28)
        while u < c['half']:
            w = rng.uniform(.265, .325)
            a, d = max(u, -c['half'] + .001), min(u + w - j, c['half'] - .001)
            if d - a > .05:
                m = (a + d) / 2
                tp = f.at(f.top_u[None].repeat(2, 0), m, 0)
                ft = f.at(f.foot_u[None].repeat(2, 0), m, 0)
                smp = [f.at(f.F, a + (d - a) * s, z + ch * t) for s in (.02, .25, .5, .75, .98) for t in (.05, .5, .95)]
                hol = any(h[0] - .035 < d and a < h[1] + .035 and h[2] - .03 < z + ch and z < h[3] + (.13 if not h[2] else .09) for h in c['holes'])
                if min(smp) < .020 and z + ch - j < tp - .01 and z > ft - .22 and not hol:
                    worn = rng.random()
                    y = -.149 + rng.uniform(-.006, .008) + (.014 if worn < .12 else 0)
                    zz = z + .010 * noise.noise(V((m * .9, z * 2, c['seed']))) + rng.uniform(-.002, .002)
                    cut = rng.uniform(.0, .022) if worn < .3 else 0.0
                    rounded(b, a, d, zz, zz + ch - j - cut * .5, y, -.108, rng.uniform(.007, .016) + cut * .5, rng.uniform(.10, .92), rng.randrange(10 ** 6) * .001, 2, 1, ms, rough=.013, bulge=.0, wob=.022)
            u += w
        z += ch; row += 1


def mudface(f, b):
    """The joints: a rough mud face behind bricks and stones, only where it shows."""
    c = f.c
    st = .07
    n, mz = int(2 * c['half'] / st) + 1, int(4.85 / st) + 1
    us = [-c['half'] + 2 * c['half'] * i / n for i in range(n + 1)]
    zs = [k * st for k in range(mz + 1)]
    ids = {}
    def y(u, z):
        k = max(0.0, 1 - max(0.0, z - f.at(f.foot_u[None].repeat(2, 0), u, 0) + .10) / .15) * (z > .02)
        return MUD + .009 * noise.noise(V((u * 8, z * 8, c['seed']))) + .006 * noise.noise(V((u * 21, z * 21, c['seed']))) - .030 * k
    def vid(i, j):
        if (i, j) not in ids:
            u = us[i]; z = min(zs[j], f.at(f.top_u[None].repeat(2, 0), u, 0))
            ids[i, j] = b.vert((u, y(u, z), z), .42, moss=f.at(f.wet, u, z))
        return ids[i, j]
    for i in range(n):
        for j in range(mz):
            u0, u1, z0, z1 = us[i], us[i + 1], zs[j], zs[j + 1]
            t0 = max(f.at(f.top_u[None].repeat(2, 0), q, 0) for q in (u0, u1))
            if z0 > t0 - 1e-4 or any(h[0] - .01 < u1 and u0 < h[1] + .01 and h[2] - .01 < z1 and z0 < h[3] + .01 for h in c['holes']):
                continue
            if min(f.at(f.F, u, z) for u in (u0, (u0 + u1) / 2, u1) for z in (z0, (z0 + z1) / 2, z1)) > .012:
                continue
            q = (vid(i, j), vid(i + 1, j), vid(i + 1, j + 1), vid(i, j + 1))
            g = [(b.v[k][0], b.v[k][2]) for k in q]
            b.face(q, g, buv=[(x + 40, y_ + 40) for x, y_ in g], small=.7)


def crown(f, b):
    """The wall's top, its outside and the cheeks of the openings in the mud: plain, hardly ever seen."""
    c = f.c
    e = c['half'] + c['run']
    n = int(2 * e / .10)
    tp = lambda u: f.at(f.top_u[None].repeat(2, 0), max(-c['half'], min(c['half'], u)), 0)
    prev = None
    for i in range(n + 1):
        u = -e + 2 * e * i / n
        z = tp(u)
        rg = [b.vert((u, y, z + (.022 * noise.noise(V((u * 7, y * 9, c['seed']))) if 0 < k < 4 else 0.0) + (.014 if 0 < k < 4 else 0)), .5, moss=min(1.0, .25 + f.at(f.wet, max(-c['half'], min(c['half'], u)), z)) ) for k, y in enumerate((BACK - .010, -.09, 0.0, .09, OUT))]
        lo = b.vert((u, OUT, 0.0), .5)
        if prev:
            for k in range(4):
                q = (prev[0][k], rg[k], rg[k + 1], prev[0][k + 1])
                g = [(b.v[m][0], b.v[m][1]) for m in q]
                b.face(q, g, buv=[(x + 80, y + 80) for x, y in g], small=.5, smooth=False)
            solid = not any(h[0] - .02 < u and u - 2 * e / n < h[1] + .02 for h in c['holes'])
            if solid:
                q = (rg[4], lo, prev[1], prev[0][4])
                b.face(q, [(b.v[m][0], b.v[m][2]) for m in q], buv=[(b.v[m][0] + 120, b.v[m][2]) for m in q], small=.06, smooth=False)
        prev = (rg, lo)
    for a, d, lo, hi in c['holes']:                                                          # the outside round an opening
        for u0, u1, z0, z1 in ((a - .12, a, 0, 9), (d, d + .12, 0, 9), (a, d, hi, 9), (a, d, 0, lo)):
            if z1 <= z0:
                continue
            q = [b.vert((u, OUT, min(z, tp(u))), .5) for u, z in ((u1, z0), (u0, z0), (u0, z1), (u1, z1))]
            b.face(q[::-1] if False else q, [(b.v[m][0], b.v[m][2]) for m in q], buv=[(b.v[m][0] + 140, b.v[m][2]) for m in q], small=.06, smooth=False)


def wall(item):
    c = W[item]
    f = Field(c)
    f.mid = 0.0 if c['half'] < 3 or item == 'Wall_Back' else 0.0
    s = c['seed']
    M = dict(lime=MM.lime('Lime', s), adobe=MM.adobe('Adobe', s), mud=MM.adobe('MudJoint', s + 3, joint=True), stone=MM.fieldstone('FieldStone', s, moss=.62, val=.72), wood=MM.wood('Lintel', base=(.150, .112, .078), foot=None, weather=.75, checks=.9, along=1.0, across=.5))
    L_, R_ = plaster(f, 'PlasterL', M['lime'], -1), plaster(f, 'PlasterR', M['lime'], 1)
    bs, br, bm = K.buf(), K.buf(), K.buf()
    stones(f, bs); bricks(f, br); mudface(f, bm); crown(f, bm)
    base = [bs.obj('Stones', M['stone'], 60), br.obj('Bricks', M['adobe'], 60), bm.obj('MudFace', M['mud'], 50)]
    for k, (a, d, lo, hi) in enumerate(c['holes']):
        cu = (a + d) / 2
        w, h = (.70, .130) if not lo else (.52, .088)
        base.append(K.timber(f'Lintel{k}', M['wood'], [(cu - w, 0, hi + h / 2 + .001), (cu - w * .3, 0, hi + h / 2 + .003), (cu + w * .4, 0, hi + h / 2 - .002), (cu + w, 0, hi + h / 2 + .001)], .384, h, ch=.010, seg=.10, seed=s + k, tv=.5, rough=.003, corner=2))
    boxes, u, e = [], -c['half'] - c['run'], c['half'] + c['run']
    for a, d, lo, hi in sorted(c['holes']):
        boxes.append(((u, -.20, 0), (a, OUT, EAVE)))
        if lo:
            boxes.append(((a, -.20, 0), (d, OUT, lo)))
        boxes.append(((a, -.20, hi), (d, OUT, EAVE)))
        u = d
    boxes.append(((u, -.20, 0), (e, OUT, EAVE)))
    zh = {'Wall_Back': '後牆', 'Wall_Right': '右牆', 'Wall_Left': '左牆', 'Wall_Front': '前牆'}[item]
    return dict(name_zh=f'空屋{zh}（整面）', note='整面一件，到瓦底為止：灰泥一片片剝落，邊緣成圓瓣、翹離牆面；露出土坯磚和牆腳的卵石；靠塌角的一端最濕，有黑水痕和青苔。門窗洞位置大小同 QN01。QN06、QN07 共用。',
                origin='牆的中線、地面高度；房間在 -Y 側', reference=REF, groups={'PlasterL': [L_], 'PlasterR': [R_], 'Base': base}, atlas={'PlasterL': 2048, 'PlasterR': 2048, 'Base': 2048},
                sharpen={'PlasterL': .5, 'PlasterR': .5, 'Base': .5}, sharpen_normal={'PlasterL': .3, 'PlasterR': .3, 'Base': .3}, ao_floor={'Base': .18}, boxes=boxes, ao_ground=-.02,
                info=dict(wall_top_m=dict(eave=EAVE, ridge=round(ROOF(0), 3))),
                close=[((c['wet'] * .9 - .6, -2.3, 1.55), (c['wet'] * 1.5 - .6, 0, 1.35)), ((-c['half'] * .40, -1.75, .95), (-c['half'] * .56, 0, .42))])


ITEMS = {k: (lambda k=k: wall(k)) for k in W}
