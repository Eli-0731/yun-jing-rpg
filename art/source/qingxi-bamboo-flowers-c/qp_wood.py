"""Split firewood, bark-on poles and old roof boards for the 12/04 wood batch (QP05 woodshed; QP06 can reuse the poles).

Geometry rules (C-150h-bamboo-wood-flowers.md batch two, material kit section 1):
- a piece of firewood is a slice of a real trunk: a slightly lumpy trunk outline cut by one to four split planes, so it
  knows where its pith is; bark only on the arc that was the outside, fibrous split faces on the cuts, rings and radial
  cracks on both sawn ends, the big cracks cut into the mesh and running a hand's width along the piece;
- the stack is packed, not scattered: pieces are lowered one by one onto the pile where they leave the least empty
  space and rest on both sides of their centre of mass, then every mesh is let down until it touches (settle());
- poles keep their bark, bend, taper and have knots; boards are outlines with real splits, uneven ends, cup and twist.

Everything is built in world space (object matrices stay identity). GrainUV: on sides u = metres along the grain,
v = metres round the girth (plus an offset per piece); on sawn ends it is the position in the TreeEnd002 scan, measured
from the pith, so the scan's rings close round the pith the piece really has. PithUV: on sawn ends the position in
metres from the pith (the material draws the wide growth rings and the radial checks with it), 0 elsewhere.
Point attributes: tone (per piece 0-1), age (per piece, 0 newly split - 1 grey), crk (crack, 0-1), lift (0-1, free edge).
"""
import math
import random

import bpy
import numpy as np
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

import qp_scan as S

TAU = 2 * math.pi
ATTRS = ('tone', 'age', 'crk', 'lift')
PITH = (0.4375, 0.575)   # the clearer of the two piths in TreeEnd002 (u, v), read off the scan


# ------------------------------------------------------------------------------------------------- mesh helper
def mk(name, verts, faces, mats, midx=None, uvs=None, attrs=None, sharp=38.0, puv=None):
    """Object from plain lists; uvs: one tuple list per face; attrs: {name: per-vertex list}."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    for m in mats:
        me.materials.append(m)
    if midx is not None:
        me.polygons.foreach_set('material_index', np.asarray(midx, np.int32))
    uv = me.uv_layers.new(name='GrainUV')
    if uvs is not None:
        uv.data.foreach_set('uv', np.asarray([c for f in uvs for p in f for c in p], np.float32))
    pv = me.uv_layers.new(name='PithUV')
    if puv is not None:
        pv.data.foreach_set('uv', np.asarray([c for f in puv for p in f for c in p], np.float32))
    me.uv_layers.active = me.uv_layers['GrainUV']
    for k in ATTRS:
        a = me.attributes.new(k, 'FLOAT', 'POINT')
        v = (attrs or {}).get(k, 0.0)
        a.data.foreach_set('value', np.full(len(verts), v, np.float32) if np.isscalar(v) else np.asarray(v, np.float32))
    me.polygons.foreach_set('use_smooth', np.ones(len(faces), bool))
    me.update()
    me.set_sharp_from_angle(angle=math.radians(sharp))
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def xform(o, M):
    o.data.transform(M)
    o.data.update()
    return o


def n3(x, y, z):
    return noise.noise(Vector((x, y, z)))


# ------------------------------------------------------------------------------------------------- end scan reach
_REACH = None


def reach():
    """Distance (in texture units) from the pith of TreeEnd002 to the outer edge of its bark, per direction (360 steps)."""
    global _REACH
    if _REACH is None:
        im = S.image('TreeEnd002', 'Opacity')
        w, h = im.size
        p = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(p)
        p = p.reshape(h, w, 4)[:, :, 0] > 0.5
        out = []
        for d in range(360):
            c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
            k = 0.0
            while True:
                x, y = int((PITH[0] + c * k) * w), int((PITH[1] + s * k) * h)
                if not (0 <= x < w and 0 <= y < h) or not p[y, x]:
                    break
                k += 0.002
            out.append(k)
        r = np.array(out)
        r = np.convolve(np.concatenate([r[-6:], r, r[:6]]), np.ones(13) / 13, 'valid')
        _REACH = r * 0.965
    return _REACH


def end_uv(x, z, R, phi, flip):
    """(x, z) relative to the pith of a trunk of radius R -> scan position."""
    a = math.atan2(z, x) * (-1 if flip else 1) + phi
    k = min(math.hypot(x, z) / R, 1.0) * reach()[int(math.degrees(a)) % 360]
    return PITH[0] + math.cos(a) * k, PITH[1] + math.sin(a) * k


# ------------------------------------------------------------------------------------------------- trunk sections
def clip(poly, nx, nz, d):
    """Keep the side nx*x + nz*z <= d of a closed polygon [(x, z, label)]; label = kind of the edge that STARTS there
    (1 bark, 0 split)."""
    out = []
    m = len(poly)
    for i in range(m):
        a, b = poly[i], poly[(i + 1) % m]
        da, db = nx * a[0] + nz * a[1] - d, nx * b[0] + nz * b[1] - d
        if da <= 0:
            out.append(a)
        if (da <= 0) != (db <= 0):
            t = da / (da - db)
            q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            out.append((*q, 0 if da <= 0 else a[2]))
    return out


# twelve ways a trunk gets split: trunk radius, then the split planes as (direction of the removed side in degrees,
# distance from the pith as a fraction of the radius). Every use also jitters the radius, planes and outline.
KINDS = {
    'half':        (0.092, [(90, 0.04)]),
    'half_big':    (0.124, [(90, -0.10)]),
    'quarter':     (0.152, [(90, 0.03), (180, 0.02)]),
    'quarter_fat': (0.118, [(84, 0.10), (186, 0.08)]),
    'wedge':       (0.158, [(118, 0.02), (242, 0.02)]),
    'wedge_thin':  (0.172, [(108, 0.01), (250, 0.03)]),
    'third':       (0.104, [(62, 0.05), (298, 0.03)]),
    'heartless':   (0.160, [(112, 0.03), (246, 0.05), (180, -0.42)]),
    'slab':        (0.132, [(180, -0.40)]),
    'core':        (0.150, [(90, 0.32), (188, 0.24), (270, 0.30), (2, 0.42)]),
    'round':       (0.070, []),
    'stick':       (0.043, []),
}


def section(kind, rnd):
    """One split cross-section: closed polygon [(x, z, label)] about the pith, dense, plus the trunk radius."""
    R0, planes = KINDS[kind]
    R = R0 * rnd.uniform(0.86, 1.14)
    sd = rnd.uniform(0, 99)
    poly = []
    for i in range(140):
        a = TAU * i / 140
        r = R * (1 + 0.055 * n3(math.cos(a) * 1.3 + sd, math.sin(a) * 1.3, 0) + 0.02 * n3(math.cos(a) * 4 + sd, math.sin(a) * 4, 5))
        poly.append((math.cos(a) * r, math.sin(a) * r, 1))
    for ang, d in planes:
        a = math.radians(ang + rnd.uniform(-7, 7))
        poly = clip(poly, math.cos(a), math.sin(a), R * (d + rnd.uniform(-0.04, 0.04)))
    return poly, R


def _runs(poly):
    """Split the outline into runs between corners (label change or a kink above 25 degrees)."""
    m = len(poly)
    cor = []
    for i in range(m):
        p, q, r = poly[i - 1], poly[i], poly[(i + 1) % m]
        a1, a2 = math.atan2(q[1] - p[1], q[0] - p[0]), math.atan2(r[1] - q[1], r[0] - q[0])
        k = abs((a2 - a1 + math.pi) % TAU - math.pi)
        if k > math.radians(25) or p[2] != q[2]:
            cor.append(i)
    if not cor:
        cor = [0]
    runs = []
    for j, c in enumerate(cor):
        e = cor[(j + 1) % len(cor)]
        idx = [c]
        while True:
            idx.append((idx[-1] + 1) % m)
            if idx[-1] == e:
                break
        runs.append(([poly[i][:2] for i in idx], poly[c][2]))
    return runs


def outline(poly, step_bark=0.0125, step_split=0.017):
    """Outline resampled for the mesh: corners kept, [(x, z)], edge labels, arc length at each point, total length."""
    pts, lab = [], []
    for run, l in _runs(poly):
        d = [0.0]
        for a, b in zip(run, run[1:]):
            d.append(d[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        if d[-1] < 0.004:
            continue
        n = max(2 if d[-1] > 0.012 else 1, round(d[-1] / (step_bark if l else step_split)))
        for k in range(n):
            s = d[-1] * k / n
            j = max(0, min(len(d) - 2, np.searchsorted(d, s, 'right') - 1))
            f = (s - d[j]) / max(d[j + 1] - d[j], 1e-9)
            pts.append((run[j][0] + (run[j + 1][0] - run[j][0]) * f, run[j][1] + (run[j + 1][1] - run[j][1]) * f))
            lab.append(l)
    return pts, lab


def _arc(pts):
    s = [0.0]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        s.append(s[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return s


WORN = []   # (log, end, factor) of every end outline that had to be worn less


def log(name, poly, R, L, mats, seed, age=0.4, detail=1.0, crook=0.0, hew=0.0):
    """One piece of firewood along y (centred), its section in the xz plane about the pith. mats: (split, bark, end).
    For pieces that show their length: crook, metres the trunk wanders to the side; hew, how torn the split faces are."""
    rnd = random.Random(seed)
    torn = hew and any(not q[2] for q in poly)                     # a split face seen along its length: finer mesh
    pts, lab = outline(poly, 0.0125 / detail, (0.0085 if torn else 0.017) / detail)
    cx, cz = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    # the fan of each end starts next to the pith if the pith is inside the piece, else at its middle
    odd = False
    for (ax, az), (bx, bz) in zip(pts, pts[1:] + pts[:1]):
        if (az > 0) != (bz > 0) and ax + (bx - ax) * (-az) / (bz - az) > 0:
            odd = not odd
    near = min(math.hypot(p[0], p[1]) for p in pts)
    if odd and near > 0.10 * R:
        hub = (0.0, 0.0)
    elif near < 0.12 * R:   # split through the heart: a little way in from it
        hub = (cx * 0.34, cz * 0.34)
    else:                   # the heart went with another piece
        hub = (cx, cz)
    # drying cracks: radial, 1-3 per piece, a pair of close points either side of the crack point on the outline
    cr = {}
    order = [i for i in range(len(pts)) if lab[i] and lab[i - 1]] or list(range(len(pts)))
    rnd.shuffle(order)
    want = rnd.choice((1, 1, 2, 2, 3)) if R > 0.05 else 1
    pick = []
    for i in order:
        if len(pick) < want and all(min(abs(i - j), len(pts) - abs(i - j)) > 3 for j in pick):
            pick.append(i)
    P, LB, CK = [], [], []
    for i, p in enumerate(pts):
        if i in pick:
            q0, q1 = pts[i - 1], pts[(i + 1) % len(pts)]
            wd = rnd.uniform(0.0022, 0.0042)
            for q, c in ((q0, 0), (None, 1), (q1, 0)):
                if q is None:
                    P.append(p); CK.append(rnd.uniform(0.7, 1.0))
                else:
                    f = wd / max(math.hypot(q[0] - p[0], q[1] - p[1]), 1e-6)
                    P.append((p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f)); CK.append(0.0)
                LB.append(lab[i] if q is not q0 else lab[i - 1])
        else:
            P.append(p); LB.append(lab[i]); CK.append(0.0)
    n = len(P)
    arc = _arc(P)
    # inward direction at every outline point
    inn = []
    for i in range(n):
        a, b = P[i - 1], P[(i + 1) % n]
        dx, dz = b[0] - a[0], b[1] - a[1]
        l = math.hypot(dx, dz) or 1.0
        v = (-dz / l, dx / l)
        if v[0] * (hub[0] - P[i][0]) + v[1] * (hub[1] - P[i][1]) < 0:
            v = (-v[0], -v[1])
        inn.append(v)
    room = {}   # how deep a crack may go before it meets the far side of a thin piece
    for i in range(n):
        if CK[i] or hew:
            (px, pz), (dx, dz) = P[i], inn[i]
            t = [0.05]
            for j in range(n):
                if j in (i, (i - 1) % n):
                    continue
                (ax, az), (bx, bz) = P[j], P[(j + 1) % n]
                den = dx * (bz - az) - dz * (bx - ax)
                if abs(den) > 1e-12:
                    u = ((ax - px) * (bz - az) - (az - pz) * (bx - ax)) / den
                    w = ((ax - px) * dz - (az - pz) * dx) / den
                    if u > 1e-5 and -0.05 <= w <= 1.05:
                        t.append(u)
            room[i] = 0.42 * min(t)
    free = [1.0] * n   # torn faces: nothing comes off right at the edge to the bark
    if hew:
        rim = [arc[i] for i in range(n) if LB[i] or LB[i - 1]]
        free = [min([1.0] + [min(abs(arc[i] - a), arc[n] - abs(arc[i] - a)) / 0.016 for a in rim]) for i in range(n)]
    mid = [0.19 + 0.62 * q / 11 for q in range(12)] if torn else [0.21, 0.32, 0.43, 0.54, 0.65, 0.77] if crook or hew else [0.33, 0.62]
    ys = [0.0, 0.007 / L, 0.075 / L] + mid + [1 - 0.075 / L, 1 - 0.007 / L, 1.0]
    sd = rnd.uniform(0, 200)
    clen = [rnd.uniform(0.5, 1.0), rnd.uniform(0.3, 1.0)]   # how strongly each crack shows at either end
    tilt = [(rnd.uniform(-0.09, 0.09), rnd.uniform(-0.09, 0.09)) for _ in range(2)]
    V, A_crk = [], []

    def edge_y(x, z, e):
        return tilt[e][0] * (x - cx) + tilt[e][1] * (z - cz)
    for k, f in enumerate(ys):
        near = min(f, 1 - f) * L
        e = 0 if f < 0.5 else 1
        for i in range(n):
            y = (f - 0.5) * L + edge_y(P[i][0], P[i][1], e) * (1 - min(near / (0.2 * L), 1.0))
            s = arc[i]
            if LB[i] and LB[i - 1]:   # bark: ridges along the piece
                d = 0.0042 * (0.5 + 0.5 * n3(s * 62 + sd, y * 9, sd)) ** 1.3 + 0.0012 * abs(n3(s * 160, y * 34, sd))
            elif not LB[i] and not LB[i - 1]:   # split face: long fibres and a shallow step now and then
                d = 0.0030 * (0.5 + 0.5 * n3(s * 85 + sd, y * 3.0, 7)) + 0.0022 * max(0.0, n3(s * 21 + sd, y * 5.5, 3))
                if hew:
                    l3 = 3.0 * (0.62 * n3(s * 27 + sd, y * 3.2, 12) + 0.38 * n3(s * 66 + sd, y * 7.0, 15) + 0.45)   # layers that came away, each with a steep edge
                    l3 = max(0.0, math.floor(l3) + max(0.0, (l3 - math.floor(l3) - 0.70) / 0.30))
                    d = min(d + free[i] * hew * (0.0013 * l3 + 0.0022 * max(0.0, n3(s * 90 + sd, y * 12.0, 18))), 0.62 * room[i])
            else:
                d = 0.0010 + (0.0060 * max(0.0, n3(y * 8.0 + sd, i * 3.0, 41) + 0.25) if torn else 0.0)   # the bark breaks off unevenly along the split
            if crook and LB[i]:   # a bough is not turned on a lathe: swellings and hollows, all inwards
                d += min(0.0050, 0.08 * R) * max(0.0, 0.5 + 0.9 * n3(s * 9 + sd, y * 7.0, 21))
            c = 0.0
            if CK[i]:
                c = CK[i] * clen[e] * max(0.0, 1 - near / (0.20 + 0.12 * CK[i])) ** 0.7
                d = min(d + 0.016 * c * min(1.0, R / 0.07), room[i])
            if near < 0.002:
                d += 0.0016 + 0.0016 * abs(n3(s * 90, sd, e * 5.0))   # the saw takes the arris off
            bx_, bz_ = (crook * n3(y * 3.6 + sd, 2.0, 31), crook * n3(y * 3.6 + sd, 5.0, 37)) if crook else (0.0, 0.0)
            V.append((P[i][0] + inn[i][0] * d + bx_, y, P[i][1] + inn[i][1] * d + bz_)); A_crk.append(c)
    F, MI, UV = [], [], []
    ou, ov = rnd.uniform(0, 9), rnd.uniform(0, 9)
    for k in range(len(ys) - 1):
        for i in range(n):
            j = (i + 1) % n
            F.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
            MI.append(1 if LB[i] else 0)
            y0, y1 = ys[k] * L + ou, ys[k + 1] * L + ou
            UV.append([(y0, arc[i] + ov), (y0, arc[i + 1] + ov), (y1, arc[i + 1] + ov), (y1, arc[i] + ov)])
    phi, flip = rnd.uniform(0, TAU), rnd.random() < 0.5
    ar = sum(P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1] for i in range(n))
    for e, k in ((0, 0), (1, len(ys) - 1)):   # sawn ends: rim, two rings towards the hub and the hub, triangulated flat (no folds at the cracks)
        rim = [k * n + i for i in range(n)]
        sgn = 1 if e == 0 else -1   # into the piece
        ey = (ys[k] - 0.5) * L
        ex, ez = (crook * n3(ey * 3.6 + sd, 2.0, 31), crook * n3(ey * 3.6 + sd, 5.0, 37)) if crook else (0.0, 0.0)
        hb = (hub[0] + ex, hub[1] + ez)
        for f in (1.0, 0.6, 0.3, 0.0):   # at a knife-thin corner the worn arris may fold over: wear it less there
            RP = [(P[i][0] + ex + (V[r][0] - P[i][0] - ex) * f, P[i][1] + ez + (V[r][2] - P[i][1] - ez) * f) for i, r in enumerate(rim)]
            got = delaunay_2d_cdt([Vector(q) for q in RP], [], [list(range(n))], 1, 1e-7)
            if len(got[0]) == n and all(len(o_) == 1 for o_ in got[3]):
                break
            WORN.append((name, e, f))
        for r, q in zip(rim, RP):
            V[r] = (q[0], V[r][1], q[1])
        ids, flat, cons = list(rim), list(RP), []

        def clear(x, z, gap):
            odd, near = False, 9.0
            for (ax, az), (bx, bz) in zip(RP, RP[1:] + RP[:1]):
                if (az > z) != (bz > z) and ax + (bx - ax) * (z - az) / (bz - az) > x:
                    odd = not odd
                l2 = (bx - ax) ** 2 + (bz - az) ** 2 or 1e-12
                t = min(1.0, max(0.0, ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / l2))
                near = min(near, math.hypot(x - ax - t * (bx - ax), z - az - t * (bz - az)))
            return odd and near > gap

        def inner(x, z, t, c, gap):
            """Add a point of the end face (t: 1 at the rim, 0 at the hub); its index in `flat`, or None if there is no room."""
            if not clear(x, z, gap) or any(math.hypot(x - q[0], z - q[1]) < gap for q in flat[n:]):
                return None
            t = min(t, 1.0)
            y = ye * t + (1 - t) * ((ys[k] - 0.5) * L + edge_y(hub[0], hub[1], e))
            y += sgn * (0.010 * c + 0.0012 * n3(x * 60 + sd, z * 60, e * 9.0))
            ids.append(len(V)); V.append((x, y, z)); A_crk.append(c); flat.append((x, z))
            return len(flat) - 1
        for i in range(n):   # the cracks first: a dark line from the notch towards the hub between two clean lips
            if not CK[i]:
                continue
            ye = V[rim[i]][1]
            dx, dz = hb[0] - RP[i][0], hb[1] - RP[i][1]
            l = math.hypot(dx, dz) or 1.0
            last, side = i, [None, None]
            for u in (0.02, 0.30, 0.62):
                x, z, wd = RP[i][0] + dx * u, RP[i][1] + dz * u, 0.0021 * (1 - 0.8 * u)
                q = inner(x, z, 1 - u, CK[i] * clen[e] * (1 - 0.55 * u), 0.0006) if u > 0.1 else None
                if q is not None and last is not None:
                    cons.append((last, q))
                if u > 0.1:
                    last = q
                for h, m_ in ((0, 1), (1, -1)):
                    q = inner(x - dz / l * wd * m_, z + dx / l * wd * m_, 1 - u, 0.0, 0.0006)
                    if q is not None and side[h] is not None:
                        cons.append((side[h], q))
                    side[h] = q
        beside = {j % n for i in range(n) if CK[i] for j in (i - 1, i, i + 1)}
        for t in (0.70, 0.36):
            for i in range(n):
                if i not in beside:
                    ye = V[rim[i]][1]
                    inner(hb[0] + (RP[i][0] - hb[0]) * t, hb[1] + (RP[i][1] - hb[1]) * t, t, 0.0, 0.0034)
        ye = 0.0
        inner(hb[0], hb[1], 0.0, 0.10, 0.0022)
        vv, _, tri, ov_, _, _ = delaunay_2d_cdt([Vector(q) for q in flat], cons, [list(range(n))], 1, 1e-7)
        assert len(vv) == len(flat) and all(len(o_) == 1 for o_ in ov_), f'{name}: end outline crosses itself'
        for f in tri:
            for j in range(1, len(f) - 1):
                g = [ov_[f[0]][0], ov_[f[j]][0], ov_[f[j + 1]][0]]
                (ax, az), (bx, bz), (cx_, cz_) = (flat[q] for q in g)
                if ((bx - ax) * (cz_ - az) - (bz - az) * (cx_ - ax)) * ar > 0:
                    g.reverse()
                g = [ids[q] for q in g]
                F.append(tuple(g if e == 0 else g[::-1])); MI.append(2)
        for f in F[len(UV):]:
            UV.append([end_uv(V[v][0], V[v][2], R, phi, flip != (e == 1)) for v in f])
    # the outline runs counter-clockwise in (x, z); seen along +y that winds the sides inwards, so turn every face
    # when the signed area says so
    if ar > 0:
        F = [f[::-1] for f in F]; UV = [u[::-1] for u in UV]
    PU = [[(V[i][0], V[i][2]) if m == 2 else (0.0, 0.0) for i in f] for f, m in zip(F, MI)]
    return mk(name, V, F, mats, MI, UV, {'tone': rnd.random(), 'age': age, 'crk': A_crk}, puv=PU)


# ------------------------------------------------------------------------------------------------- packing
def _profile(poly, th, res):
    """Rotated outline -> (points, x of the first column, lower and upper envelope per column, centre of mass x, area)."""
    c, s = math.cos(th), math.sin(th)
    fine = []   # long straight split edges need a point at least every millimetre, or their columns are missed
    for a, b in zip(poly, poly[1:] + poly[:1]):
        k = max(1, math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.004))
        fine += [(a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k) for j in range(k)]
    q = np.array([(p[0] * c - p[1] * s, p[0] * s + p[1] * c) for p in fine])
    x, z = q[:, 0], q[:, 1]
    x2, z2 = np.roll(x, -1), np.roll(z, -1)
    cr = x * z2 - x2 * z
    A = cr.sum() / 2
    com = ((x + x2) * cr).sum() / (6 * A)
    comz = ((z + z2) * cr).sum() / (6 * A)
    i0, i1 = math.floor(x.min() / res), math.ceil(x.max() / res)
    cols = (np.arange(i0, i1) + 0.5) * res
    lo, hi = np.full(len(cols), 9.0), np.full(len(cols), -9.0)
    t = np.linspace(0, 1, 9)[:, None]
    sx, sz = (x + (x2 - x) * t).ravel(), (z + (z2 - z) * t).ravel()
    k = np.clip(np.floor(sx / res).astype(int) - i0, 0, len(cols) - 1)
    np.minimum.at(lo, k, sz); np.maximum.at(hi, k, sz)
    bad = lo > 8
    if bad.any():
        g = ~bad
        lo[bad], hi[bad] = np.interp(cols[bad], cols[g], lo[g]), np.interp(cols[bad], cols[g], hi[g])
    lo = np.pad(lo, 1, 'edge')
    hi = np.pad(hi, 1, 'edge')   # one free column either side: neighbours keep 2-4 mm of air
    return i0 - 1, lo, hi, com, comz, abs(A)


def _bark(poly, th):
    """How much of the left, right and upper outline of the rotated section is bark (0-1 each)."""
    c, s = math.cos(th), math.sin(th)
    a = np.array([(p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2]) for p in poly])
    b = np.roll(a, -1, 0)
    m, d = (a + b) / 2, b - a
    lab = np.minimum(a[:, 2], b[:, 2])
    out = []
    for w, on in ((abs(d[:, 1]), m[:, 0] < a[:, 0].min() + 0.35 * np.ptp(a[:, 0])), (abs(d[:, 1]), m[:, 0] > a[:, 0].max() - 0.35 * np.ptp(a[:, 0])), (abs(d[:, 0]), m[:, 1] > a[:, 1].mean())):
        out.append(float((w * lab)[on].sum() / max(w[on].sum(), 1e-9)))
    return out


def pack(x0, x1, z0, ztop, pool, seed, place, res=0.002, tries=12, lift=2.2, size=1.1, walls=False, big=None, share=0.0, quota=None, edge=0.0, barkup=0.0):
    """Lower split sections onto the pile one at a time. pool: weighted list of kind names. ztop(x): the height the pile
    may reach. place(i, poly, R, theta, x, z, kind) builds the piece, lets it down and returns how far it sank, so the next
    one is laid on the pile as it really is. big, share: every so often (share) only thick kinds from the list `big` may
    come next, as long as one fits. walls: something to lean on beyond x0 and x1 (one bool, or one per side).
    quota: {kind: share}; the kind that is furthest behind its share is laid next, whatever else would fit better, so the
    mix is the one asked for (the pool only when none of them fits). edge: what a split face costs that looks out at
    either end of the pile; barkup: what it costs when it looks up. Returns the number of pieces."""
    rnd = random.Random(seed)
    W = int(round((x1 - x0) / res))
    H, I = np.full(W, z0), np.arange(W) // 40 - 1000
    lim = np.array([ztop(x0 + (i + 0.5) * res) for i in range(W)])
    n, last, miss = 0, [], 0
    wl, wr = walls if isinstance(walls, tuple) else (walls, walls)
    while miss < 14 and n < 200:
        best, thick = None, bool(big) and rnd.random() < share
        due = []
        if quota:
            tot = sum(quota.values())
            due = sorted(quota, key=lambda k: last.count(k) - quota[k] / tot * (n + 1) + rnd.uniform(-0.6, 0.6))[:5]
        for t_ in range(-6 * len(due), tries * 2 if thick else tries):
            if due and best is not None and (t_ >= 0 or t_ % 6 == 0):
                break
            if thick and t_ >= tries and best is not None:
                break
            kind = due[(t_ + 6 * len(due)) // 6] if t_ < 0 else rnd.choice(big if thick and t_ < tries else pool)
            if t_ >= 0 and last[-2:].count(kind) and not thick:
                continue
            poly, R = section(kind, rnd)
            for th in [rnd.uniform(0, TAU) + TAU * j / 22 for j in range(22)]:
                i0, lo, hi, com, comz, A = _profile(poly, th, res)
                w = len(lo)
                if w >= W:
                    continue
                win = np.lib.stride_tricks.sliding_window_view(H, w)
                z = (win - lo).max(1)
                gap = z[:, None] + lo - win
                touch = gap < 0.0040
                colx = (np.arange(w) + i0 + 0.5) * res - com
                left = (touch & (colx < -0.10 * w * res)).any(1)
                right = (touch & (colx > 0.10 * w * res)).any(1)
                # a piece may also lean on a neighbour that stands higher right beside it
                P = np.pad(H, 3, constant_values=(9.0 if wl else 0.0, 9.0 if wr else 0.0))
                mid = z + comz
                left |= P[2:2 + len(z)] > mid
                right |= P[w + 3:w + 3 + len(z)] > mid
                ok = left & right & touch.any(1) & ((z[:, None] + hi) <= np.lib.stride_tricks.sliding_window_view(lim, w)).all(1)
                if not ok.any():
                    continue
                void = gap.sum(1) * res
                cost = lift * (z + comz) + 5.0 * void / math.sqrt(A) - size * math.sqrt(A)
                if edge or barkup:
                    bl, br, bu = _bark(poly, th)
                    j_ = np.arange(len(cost)) * res
                    cost = cost + barkup * (1 - bu) + edge * ((j_ < 0.016) * (1 - bl) + (j_ > j_[-1] - 0.016) * (1 - br))
                cost = np.where(ok, cost, 9e9)
                if best is not None and cost.min() - 0.03 > best[0]:
                    continue
                side = math.sqrt(A)
                for j in np.argsort(cost)[:40:3]:
                    j = int(j)
                    if cost[j] > 9e8:
                        break
                    q, zm = cost[j], z[j] + comz
                    for step in (-1, 1):   # a slot beside the piece too narrow for another one is wasted: charge for it
                        e = j if step < 0 else j + w - 1
                        g = 0
                        while 0 <= e + step * (g + 1) < W and H[e + step * (g + 1)] < zm and g * res < 0.09:
                            g += 1
                        g *= res
                        if g < 0.075:
                            q += 1.6 * g * min(1.0, g / 0.012)
                    t = np.nonzero(touch[j])[0]
                    a, b = I[j + t[0]], I[j + t[-1]]
                    q += -0.035 if a != b else 0.012   # lying across two pieces binds the pile, standing on one makes a tower
                    if best is None or q < best[0]:
                        best = (q, poly, R, th, j, z[j], i0, w, hi, kind)
        if best is None:
            miss += 1
            continue
        _, poly, R, th, j, z, i0, w, hi, kind = best
        sank = place(n, poly, R, th, x0 + (j - i0) * res, z, kind)
        if sank is None:   # it does not go in there after all (a post, a beam): leave that height free from now on
            lim[j:j + w] = np.minimum(lim[j:j + w], z + hi.max() - 0.004)
            miss += 1
            continue
        miss = 0
        I[j:j + w] = np.where(z - sank + hi >= H[j:j + w], n, I[j:j + w])
        H[j:j + w] = np.maximum(H[j:j + w], z - sank + hi)
        n += 1; last.append(kind)
    return n


# ------------------------------------------------------------------------------------------------- contact
def tree(o):
    me = o.data
    return BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons], epsilon=0.0)


def settle(o, others, direction=(0, 0, -1), reach_m=0.25, floor=True, keep=-0.0003, back_m=0.12):
    """Move o along `direction` until it touches one of the BVH trees (or the floor z = 0), then back by `keep`
    (negative: 0.3 mm into it, so contact is contact).
    Starts clear of everything (backs off first if it does not). Returns the distance moved."""
    d = Vector(direction).normalized()
    co = [v.co.copy() for v in o.data.vertices]
    fc = [tuple(p.vertices) for p in o.data.polygons]

    def hit(t):
        if floor and d.z < 0 and min(c.z for c in co) + d.z * t < 0:
            return True
        b = BVHTree.FromPolygons([c + d * t for c in co], fc, epsilon=0.0)
        return any(b.overlap(x) for x in others)
    a = 0.0
    while hit(a):
        a -= 0.002
        if a < -back_m:
            raise RuntimeError(f'{o.name}: cannot be freed')
    b, st = a, 0.004
    while not hit(b):
        a = b
        b += st
        if b > reach_m:
            raise RuntimeError(f'{o.name}: nothing to rest on within {reach_m} m')
    for _ in range(7):
        m = (a + b) / 2
        if hit(m):
            b = m
        else:
            a = m
    t = a - keep
    xform(o, Matrix.Translation(d * t))
    return t


# ------------------------------------------------------------------------------------------------- kindling in the gaps
def _dist(free, edge=0.0):
    """Chamfer distance (in cells) of every free cell to the nearest blocked one."""
    d = np.where(free, 1e6, 0.0)
    for _ in range(80):
        e = np.pad(d, 1, constant_values=edge)
        n = np.minimum.reduce([d, e[:-2, 1:-1] + 1, e[2:, 1:-1] + 1, e[1:-1, :-2] + 1, e[1:-1, 2:] + 1,
                               e[:-2, :-2] + 1.414, e[2:, 2:] + 1.414, e[:-2, 2:] + 1.414, e[2:, :-2] + 1.414])
        if np.array_equal(n, d):
            break
        d = n
    return d


def gaps(logs, x0, x1, z0, z1, y_mid=0.0, res=0.001, min_r=0.0017, most=420):
    """Convex sections [(x, z)] that fit the gaps one can look through between the logs (which run along y), biggest gap
    first. A gap counts when it is open from front to back; the section only has to fit behind y_mid."""
    vs, fs = [], []
    for o in logs:
        b = len(vs)
        vs += [v.co.copy() for v in o.data.vertices]
        fs += [tuple(b + i for i in p.vertices) for p in o.data.polygons]
    t = BVHTree.FromPolygons(vs, fs, epsilon=0.0)
    nx, nz = int((x1 - x0) / res), int((z1 - z0) / res)
    up = Vector((0, 1, 0))

    def scan(y):
        return np.array([[t.ray_cast(Vector((x0 + (i + .5) * res, y, z0 + (j + .5) * res)), up, 2.0)[0] is None for i in range(nx)] for j in range(nz)])
    thru, back = scan(-1.0), scan(y_mid)
    solid = ~back
    for m, ax in ((solid, 0), (solid.T, 1)):   # the open air above and beside the pile is no gap
        for c in range(m.shape[1]):
            k = np.nonzero(m[:, c])[0]
            lo, hi = (k[0], k[-1]) if len(k) else (m.shape[0], -1)
            w = np.arange(m.shape[0])
            out = (w > hi) | ((w < lo) if ax else False)
            (back if ax == 0 else back.T)[out, c] = False
    thru &= back
    out = []
    zz, xx = np.mgrid[0:nz, 0:nx]
    dist = _dist(back)
    while len(out) < most:
        d = np.where(thru, dist, 0)
        j, i = np.unravel_index(int(d.argmax()), d.shape)
        if d[j, i] * res < min_r:
            break
        # half planes: cut at the nearest blocked cell until none is left inside
        R = 50
        ys, xs = slice(max(0, j - R), j + R + 1), slice(max(0, i - R), i + R + 1)
        px, pz, bl = (xx[ys, xs] - i).astype(float), (zz[ys, xs] - j).astype(float), ~back[ys, xs]
        inside, poly = np.ones(bl.shape, bool), [(-R, -R, 0), (R, -R, 0), (R, R, 0), (-R, R, 0)]
        while (bl & inside).any():
            q = np.where(bl & inside, np.hypot(px, pz), 1e9)
            a = np.unravel_index(int(q.argmin()), q.shape)
            l = q[a]
            ux, uz = px[a] / l, pz[a] / l
            inside &= px * ux + pz * uz < l - 0.75
            poly = clip(poly, ux, uz, l - 0.75)
        back[ys, xs] &= ~inside; thru[ys, xs] &= ~inside
        if len(poly) < 3:
            continue
        # only the surroundings change: distances there again, never larger than they were
        w = (slice(max(0, j - 2 * R), j + 2 * R + 1), slice(max(0, i - 2 * R), i + 2 * R + 1))
        dist[w] = np.minimum(dist[w], _dist(back[w], edge=1e6))
        out.append([(x0 + (i + .5 + p[0]) * res, z0 + (j + .5 + p[1]) * res) for p in poly])
    return out


def kindling(name, poly, y0, y1, mats, seed, age=0.5):
    """A thin split stick with the section `poly` (world x, z), from y0 to y1. mats: (split, bark, end)."""
    rnd = random.Random(seed)
    pts = [p[:2] for p in poly]
    while len(pts) > 3:   # corners closer than 2 mm to their neighbour, or that hardly turn, are not worth their triangles
        m = len(pts)
        q = [min(math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]) / 0.002,
                 abs((pts[i][0] - pts[i - 1][0]) * (pts[(i + 1) % m][1] - pts[i - 1][1]) - (pts[i][1] - pts[i - 1][1]) * (pts[(i + 1) % m][0] - pts[i - 1][0]))
                 / max(math.hypot(pts[(i + 1) % m][0] - pts[i - 1][0], pts[(i + 1) % m][1] - pts[i - 1][1]), 1e-9) / 0.0005) for i in range(m)]
        i = min(range(m), key=q.__getitem__)
        if q[i] >= 1:
            break
        pts.pop(i)
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) < 0:
        pts.reverse()
    n, arc = len(pts), _arc(pts)
    cx, cz = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
    ph = rnd.uniform(0, TAU)
    ox, oz, R = math.cos(ph) * 0.05, math.sin(ph) * 0.05, 0.09   # where the pith of its trunk was
    ys = [y0 + rnd.uniform(-0.004, 0.004), y1 + rnd.uniform(-0.004, 0.004)]
    tl = [rnd.uniform(-0.25, 0.25) for _ in range(2)]
    V = [(p[0], y + tl[0] * (p[0] - cx) + tl[1] * (p[1] - cz), p[1]) for k, y in enumerate(ys) for p in pts]
    F, MI, UV, PU = [], [], [], []
    ou, ov = rnd.uniform(0, 9), rnd.uniform(0, 9)
    for k in range(1):
        for i in range(n):
            j = (i + 1) % n
            F.append((k * n + i, (k + 1) * n + i, (k + 1) * n + j, k * n + j)); MI.append(0)
            UV.append([(ys[k] + ou, arc[i] + ov), (ys[k + 1] + ou, arc[i] + ov), (ys[k + 1] + ou, arc[i + 1] + ov), (ys[k] + ou, arc[i + 1] + ov)])
            PU.append([(0.0, 0.0)] * 4)
    for k, order in ((0, list(range(n))), (1, list(range(n))[::-1])):
        f = [k * n + i for i in order]
        F.append(tuple(f)); MI.append(2)
        UV.append([end_uv(V[v][0] - cx + ox, V[v][2] - cz + oz, R, ph, False) for v in f])
        PU.append([(V[v][0] - cx + ox, V[v][2] - cz + oz) for v in f])
    return mk(name, V, F, mats, MI, UV, {'tone': rnd.random(), 'age': age}, puv=PU)


# ------------------------------------------------------------------------------------------------- poles
def pole(name, axis_pts, r0, r1, mats, seed, sides=18, seg=0.05, amp=0.0035, knots=(), age=0.5, ends=(None, None), calm=()):
    """A bark-on (or peeled) round pole along a smooth curve through axis_pts. mats: (side, end). The bark only goes
    INTO the nominal radius, so what lies on the pole touches its ridges. knots: [(t, angle, height, size)].
    ends: per end a function (x, y, z) -> z giving the shape of the cut (a saddle), or None for a plain sawn end.
    calm: [(t, half width)] stretches where the surface stays true (seats)."""
    rnd = random.Random(seed)
    ap = [Vector(p) for p in axis_pts]
    acc = [0.0]
    for a, b in zip(ap, ap[1:]):
        acc.append(acc[-1] + (b - a).length)
    L = acc[-1]

    def at(t):   # Catmull-Rom through the points
        s = min(max(t, 0), 1) * L
        j = max(0, min(len(ap) - 2, int(np.searchsorted(acc, s, 'right') - 1)))
        f = (s - acc[j]) / max(acc[j + 1] - acc[j], 1e-9)
        p1, p2 = ap[j], ap[j + 1]
        p0 = ap[j - 1] if j else p1 * 2 - p2
        p3 = ap[j + 2] if j + 2 < len(ap) else p2 * 2 - p1
        return 0.5 * ((2 * p1) + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3)
    m = max(4, round(L / seg))
    ts = [0.0, min(0.006 / L, 0.2 / m)] + [k / m for k in range(1, m)] + [1 - min(0.006 / L, 0.2 / m), 1.0]
    sd = rnd.uniform(0, 200)
    lump = rnd.uniform(0, 50)
    V, prev = [], None
    axd = (ap[-1] - ap[0]).normalized()
    for t in ts:
        c = at(t)
        tg = (at(min(t + 0.01, 1)) - at(max(t - 0.01, 0))).normalized()
        if prev is None:
            ref = Vector((0, 0, 1)) if abs(tg.z) < 0.9 else Vector((1, 0, 0))
            nn = ref.cross(tg).normalized()
        else:
            nn = (prev - tg * prev.dot(tg)).normalized()
        prev = nn
        bb = tg.cross(nn)
        r = r0 + (r1 - r0) * t
        q = min([1.0] + [abs(t - ct) / cw for ct, cw in calm])
        for i in range(sides):
            a = TAU * i / sides
            rr = r * (1 + 0.05 * q * n3(math.cos(a) * 0.9 + lump, math.sin(a) * 0.9, t * L * 2.2))
            d = (0.5 + 0.5 * n3(a * r * 60 + sd, t * L * 8, sd)) ** 1.2 * amp * (0.35 + 0.65 * q)
            if t in (0.0, 1.0):
                d += 0.0025 + 0.002 * abs(n3(a * 3, sd, t))
            for kt, ka, kh, ks in knots:
                dl = (t - kt) * L
                da = ((a - ka + math.pi) % TAU - math.pi) * r
                g = math.exp(-(dl * dl * 0.55 + da * da) / (ks * ks))
                rr += kh * g
                d -= 0.3 * d * g
            V.append(c + (nn * math.cos(a) + bb * math.sin(a)) * (rr - d))
    n = sides
    F, MI, UV = [], [], []
    ou, ov = rnd.uniform(0, 9), rnd.uniform(0, 9)
    gir = TAU * (r0 + r1) / 2 / n
    for k in range(len(ts) - 1):
        for i in range(n):
            j = (i + 1) % n
            F.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i)); MI.append(0)
            u0, u1 = ts[k] * L + ou, ts[k + 1] * L + ou
            UV.append([(u0, i * gir + ov), (u0, (i + 1) * gir + ov), (u1, (i + 1) * gir + ov), (u1, i * gir + ov)])
    crk = [0.0] * len(V)
    PU = []
    phi = rnd.uniform(0, TAU)
    for e, k in ((0, 0), (1, len(ts) - 1)):
        rim = [k * n + i for i in range(n)]
        r = (r0, r1)[e]
        c = at(float(e))
        fn = ends[e]
        loops = [rim]
        ci = rnd.randrange(n)
        for t in (() if max(r0, r1) < 0.0095 else (0.74, 0.48, 0.24) if fn else (0.62, 0.28)):   # a twig: no rings, no crack
            ring = []
            for i in range(n):
                p = c + (V[rim[i]] - c) * t
                if i == ci and not fn:
                    p = p + axd * (0.007 * t * (1 if e == 0 else -1)); crk.append(0.9 * t)
                else:
                    crk.append(0.0)
                ring.append(len(V)); V.append(p)
            loops.append(ring)
        h = len(V); V.append(c.copy()); crk.append(0.2)
        if fn:   # shape the cut and let the two rings below the rim follow it
            for lp in loops + [[h]]:
                for v in lp:
                    V[v].z = fn(V[v].x, V[v].y, V[v].z)
            sub = [(k - 1) * n + i for i in range(n)] if e else [n + i for i in range(n)]
            for v, w in zip(sub, rim):
                V[v].z = min(V[v].z, V[w].z - 0.006)
            sub2 = [(k - 2) * n + i for i in range(n)]
            for v, w in zip(sub2, sub):
                V[v].z = min(V[v].z, V[w].z - 0.012)
        start = len(F)
        for A, B in zip(loops, loops[1:]):
            for i in range(n):
                j = (i + 1) % n
                q = (A[i], B[i], B[j], A[j])
                F.append(q if e == 0 else q[::-1]); MI.append(1)
        for i in range(n):
            q = (loops[-1][i], h, loops[-1][(i + 1) % n])
            F.append(q if e == 0 else q[::-1]); MI.append(1)
        # local plane coordinates of the end for the ring scan
        ref = Vector((0, 0, 1)) if abs(axd.z) < 0.9 else Vector((1, 0, 0))
        eu = ref.cross(axd).normalized(); ew = axd.cross(eu)
        PU += [[(0.0, 0.0)] * len(f) for f in F[len(PU):start]]
        for f in F[start:]:
            UV.append([end_uv((V[v] - c).dot(eu), (V[v] - c).dot(ew), r, phi, e == 1) for v in f])
            PU.append([((V[v] - c).dot(eu), (V[v] - c).dot(ew)) for v in f])
    f = F[n * 2]   # outward check on one side face
    a, b, cc = V[f[0]], V[f[1]], V[f[2]]
    mid = at(ts[2])
    if (b - a).cross(cc - b).dot((a + cc) / 2 - mid) < 0:
        F = [g[::-1] for g in F]; UV = [g[::-1] for g in UV]; PU = [g[::-1] for g in PU]
    return mk(name, V, F, mats, MI, UV, {'tone': rnd.random(), 'age': age, 'crk': crk}, puv=PU)


# ------------------------------------------------------------------------------------------------- boards
def uncross(pts):
    """Outline without the small loops where it runs across itself (torn bark: very wavy edges)."""
    def side(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    again = True
    while again:
        again, n = False, len(pts)
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            for j in range(i + 2, n - (i == 0)):
                c, d = pts[j], pts[(j + 1) % n]
                if min(a[0], b[0]) <= max(c[0], d[0]) and min(c[0], d[0]) <= max(a[0], b[0]) and side(a, b, c) * side(a, b, d) <= 0 and side(c, d, a) * side(c, d, b) <= 0:
                    pts = pts[:i + 1] + pts[j + 1:] if j - i < n - (j - i) else pts[i + 1:j + 1]
                    again = True
                    break
            if again:
                break
    return pts


def board(name, w, L, t, mats, seed, cracks=2, cup=0.004, bow=0.003, twist=0.0, bite=None, age=0.8, step=0.045, ragged=1.0, wear=0.0, waney=1.0):
    """A sawn or riven board: length along y, width along x, centred, lying flat. Its outline carries the uneven ends,
    waney edges, `cracks` real splits running in from the ends, and optionally a broken corner bite = (sx, sy, dx, dy).
    wear: weathered board ends, fibres rotted away between harder ones, up to about 20 mm * wear deep (inwards only).
    waney: how far the long edges wander (1: a riven board, 3: torn bark)."""
    rnd = random.Random(seed)
    sd = rnd.uniform(0, 200)
    hw, hl = w / 2, L / 2

    def side_x(s, y):
        return s * (hw * (1 + 0.035 * waney * n3(y * 3 + sd, s * 4, 0)) + 0.0022 * waney * n3(y * 22 + sd, s * 9, 2) + (0.030 * (waney - 1) * hw * n3(y * 9 + sd, s * 6, 3) if waney > 1 else 0.0))

    skew = [rnd.uniform(-0.035, 0.035) * ragged for _ in range(2)]

    def end_y(e, x):
        j = 0.006 * n3(x * 26 + sd, e * 7, 1) + 0.0045 * n3(x * 90 + sd, e * 7, 4)
        y = e * hl + skew[(e + 1) // 2] * x / w * 1.4 + j * ragged
        if wear:
            y -= e * wear * (0.030 * max(0.0, n3(x * 55 + sd, e * 5, 8)) + 0.022 * max(0.0, n3(x * 14 + sd, e * 5, 11)))
        return y
    cks = []
    for k in range(cracks):
        e = rnd.choice((-1, -1, 1)) if k else -1
        for _ in range(20):
            x = rnd.uniform(-0.36, 0.36) * w
            if all(abs(x - c[1]) > 0.035 for c in cks if c[0] == e):
                cks.append((e, x, rnd.uniform(0.05, 0.17) * (L / 0.7), rnd.uniform(0.0025, 0.0055))); break
    out = []
    m = max(6, round(L / 0.055))
    q = max(3, round(w / (0.012 if wear else 0.022)))

    def end_pts(e, xs):
        pts = []
        cc = sorted([c for c in cks if c[0] == e], key=lambda c: c[1], reverse=xs[0] > xs[-1])
        for x in xs:
            while cc and ((x > cc[0][1]) == (xs[-1] > xs[0])) and abs(x - cc[0][1]) > 1e-9:
                _, x0, dp, wd = cc.pop(0)
                sg = 1 if xs[-1] > xs[0] else -1
                pts += [(x0 - sg * wd / 2, end_y(e, x0)), (x0 - sg * wd * 0.32 + 0.0015, end_y(e, x0) - e * dp * 0.5),
                        (x0 + 0.002 * n3(x0 * 50, sd, 0), end_y(e, x0) - e * dp),
                        (x0 + sg * wd * 0.32 + 0.0015, end_y(e, x0) - e * dp * 0.5), (x0 + sg * wd / 2, end_y(e, x0))]
            if all(abs(x - c[1]) > 0.007 for c in cks if c[0] == e):
                pts.append((x, end_y(e, x)))
        return pts
    xs = [-hw + w * i / q for i in range(1, q)]
    out += [(side_x(-1, -hl), end_y(-1, -hw))] + end_pts(-1, xs) + [(side_x(1, -hl), end_y(-1, hw))]
    out += [(side_x(1, y), y) for y in (-hl + L * i / m for i in range(1, m))]
    out += [(side_x(1, hl), end_y(1, hw))] + end_pts(1, xs[::-1]) + [(side_x(-1, hl), end_y(1, -hw))]
    out += [(side_x(-1, y), y) for y in (hl - L * i / m for i in range(1, m))]
    if bite:   # a corner snapped off: the outline points in the corner are pushed onto a torn diagonal
        sx, sy, dx, dy = bite
        nb = []
        for (x, y) in out:
            u, v = (hw - sx * x) / dx, (hl - sy * y) / dy
            if u + v < 1:
                k = (1 - u - v) / 2 + 0.08 * n3(x * 70, y * 70, sd)
                x, y = x - sx * dx * k, y - sy * dy * k
            nb.append((x, y))
        out = nb
    # drop points that fall on top of each other
    pts = []
    for p in out:
        if not pts or math.hypot(p[0] - pts[-1][0], p[1] - pts[-1][1]) > 0.0012:
            pts.append(p)
    if math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 0.0012:
        pts.pop()
    if waney > 1:
        pts = uncross(pts)
    no = len(pts)
    inner = []
    gx, gy = max(3, round(w / 0.036)), max(5, round(L / step))
    for i in range(1, gx):
        for j in range(1, gy):
            p = (-hw + w * i / gx + rnd.uniform(-0.004, 0.004), -hl + L * j / gy + rnd.uniform(-0.008, 0.008))
            if min(math.hypot(p[0] - o_[0], p[1] - o_[1]) for o_ in pts) > 0.012:
                inner.append(p)
    vv, _, ff, ov, _, _ = delaunay_2d_cdt([Vector(p) for p in pts + inner], [], [list(range(no))], 1, 1e-6)
    where = {o_: i for i, lst in enumerate(ov) for o_ in lst}
    ring = [where[i] for i in range(no)]
    ff = [tuple(f) if (vv[f[1]] - vv[f[0]]).cross(vv[f[2]] - vv[f[1]]) > 0 else tuple(f)[::-1] for f in ff]
    used = {i for f in ff for i in f}
    assert all(r in used for r in ring), f'{name}: outline point lost in the triangulation'
    keep = sorted(used)
    re = {v: i for i, v in enumerate(keep)}
    pv = [vv[i] for i in keep]
    ff = [tuple(re[i] for i in f) for f in ff]
    ring = [re[i] for i in ring]
    nv = len(pv)

    def warp(x, y):
        return cup * (x / hw) ** 2 + bow * (y / hl) ** 2 + twist * x * y / (hw * hl) + 0.0016 * n3(x * 9 + sd, y * 5, 6)
    V, crk, lift = [], [], []
    rimset = set(ring)
    for top in (1, 0):
        for i, p in enumerate(pv):
            g = 0.0014 * (0.5 + 0.5 * n3(p.x * 95 + sd, p.y * 4, 8 + top)) + (0.0016 if i in rimset else 0.0)
            c = max([0.0] + [max(0.0, 1 - abs(p.x - x0) / 0.010) * (1.0 if e * p.y > hl - dp - 0.02 else 0.0) for e, x0, dp, wd in cks])
            V.append((p.x, p.y, warp(p.x, p.y) + (t / 2 - g if top else -t / 2 + g)))
            crk.append(0.75 * c); lift.append(max(0.0, 1 - (hl - abs(p.y)) / 0.12))
    F = [f for f in ff] + [tuple(nv + i for i in f)[::-1] for f in ff]
    ou, ov_ = rnd.uniform(0, 9), rnd.uniform(0, 9)
    UV = [[(V[i][1] + ou, V[i][0] + ov_) for i in f] for f in F]
    MI = [0] * len(F)
    s = _arc([(pv[i].x, pv[i].y) for i in ring])
    for k in range(no):
        a, b = ring[k], ring[(k + 1) % no]
        F.append((nv + a, nv + b, b, a))
        endy = abs(pv[a].x - pv[b].x) > abs(pv[a].y - pv[b].y)   # end grain is shorter: compress the scan along it
        if endy:
            UV.append([(ou, s[k] + ov_), (ou, s[k + 1] + ov_), (ou + t * 0.4, s[k + 1] + ov_), (ou + t * 0.4, s[k] + ov_)])
        else:
            UV.append([(V[a][1] + ou, ov_ + 3), (V[b][1] + ou, ov_ + 3), (V[b][1] + ou, ov_ + 3 + t), (V[a][1] + ou, ov_ + 3 + t)])
        MI.append(0)
    return mk(name, V, F, mats, MI, UV, {'tone': rnd.random(), 'age': age, 'crk': crk, 'lift': lift}, sharp=32)
