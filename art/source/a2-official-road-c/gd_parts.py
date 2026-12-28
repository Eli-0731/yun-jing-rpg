"""Parts shared by the small A2 roadside pieces (C, 12/21 pack): GD02 signpost, GD08 notice board, GD34 lamp posts.

Built on gd22's Buf / timber / tube, so every part carries the same GrainUV, CapUV and point attributes the gd_mats materials read, plus
'cut' (carving, 0-1) and 'moss' (tiles). Metres, front is -Y, z = 0 is the ground; nothing goes below it.
"""
from math import sin, cos, pi, sqrt, atan2, hypot
import json
import random
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, noise
from mathutils.geometry import delaunay_2d_cdt
import gd22

V = Vector
timber, tube, repeat = gd22.timber, gd22.tube, gd22.repeat


class Buf(gd22.Buf):
    """gd22's buffer with two more point attributes."""

    def __init__(self):
        super().__init__()
        self.at.update(cut=[], moss=[])

    def vert(self, p, tv=0.5, wear=0.0, edge=1.0, cut=0.0, moss=0.0):
        i = super().vert(p, tv, wear, edge)
        self.at['cut'].append(cut); self.at['moss'].append(moss)
        return i


def outward(o):
    """Closed parts: all faces look out."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(o.data); bm.free()
    return o


def grid_lods(m, spec, share):
    """LOD1 and LOD2 of the finished, baked object m. Parts laid out as a grid of rows and columns (woven walls, tubes, bands) keep only some of
    them, with the atlas corners those points had, so a pattern stays where it was; everything else goes to the decimator, which gets what is
    left of share (LOD1, LOD2) of m's triangles. spec {(points, triangles) of a part: dict(cols: points in a row, rows: (kept in LOD1, in LOD2),
    pairs: the same for the columns, as (from, to); closed: the last row joins the first; fan: one middle point and a ring), or dict(drop: (left out of LOD1, of LOD2))}. share None: spec
    covers every part."""
    import build_qn02d_common as C
    me = m.data
    layer = me.uv_layers.active
    up = list(range(len(me.vertices)))

    def find(i):
        while up[i] != i:
            up[i] = up[up[i]]; i = up[i]
        return i
    for p in me.polygons:
        a = find(p.vertices[0])
        for v in p.vertices[1:]:
            up[find(v)] = a
    parts, size, low = {}, {}, {}
    for p in me.polygons:
        parts.setdefault(find(p.vertices[0]), []).append(p.index)
    for i in range(len(up)):
        r = find(i); size[r] = size.get(r, 0) + 1; low.setdefault(r, i)
    tri = lambda fs: sum(len(me.polygons[f].vertices) - 2 for f in fs)
    grids = [(low[r], spec[size[r], tri(fs)], fs) for r, fs in parts.items() if (size[r], tri(fs)) in spec]
    met = {(size[r], tri(fs)) for r, fs in parts.items()}
    assert not set(spec) - met, ('no such part', set(spec) - met)
    out = []
    for lv in (0, 1):
        gone = {f for _, s, fs in grids for f in fs if s.get('drop', (True, True))[lv]}
        VS, FS, TS = [], [], []
        for at, s, fs in grids:
            if 'drop' in s:
                continue
            n, ids, uv, sense = s['cols'], {}, {}, 0.0
            if s.get('fan'):
                for f in fs:
                    p = me.polygons[f]
                    q = [v - at - 1 for v in p.vertices]             # -1: the middle
                    k = min(x for x in q if x >= 0) if {0, n - 1} - set(q) else n - 1
                    for x, li in zip(q, p.loop_indices):
                        uv[k, -1 if x < 0 else (x - k) % n] = tuple(layer.data[li].uv)
                    i = q.index(-1)
                    sense += 1 if q[(i + 1) % 3] == k else -1
                for a, b in s['pairs'][lv]:
                    cell = [(-1, uv[a, -1]), (a, uv[a, 0]), (b, uv[(b - 1) % n, 1])]
                    for x, _ in cell:
                        if x not in ids:
                            ids[x] = len(VS); VS.append(tuple(me.vertices[at + 1 + x].co))
                    cell = cell if sense > 0 else cell[::-1]
                    FS.append(tuple(ids[x] for x, _ in cell)); TS += [t for _, t in cell]
                continue
            total = 1 + max((v - at) // n for f in fs for v in me.polygons[f].vertices)
            for f in fs:
                p = me.polygons[f]
                q = [divmod(v - at, n) for v in p.vertices]
                R, K = {r for r, _ in q}, {k for _, k in q}
                r0 = total - 1 if s.get('closed') and R == {0, total - 1} else min(R)
                k0 = n - 1 if K == {0, n - 1} else min(K)
                c = [((r - r0) % total, (k - k0) % n) for r, k in q]
                assert max(x for t in c for x in t) == 1, ('not a grid', at, q)
                for t, li in zip(c, p.loop_indices):
                    uv[r0, k0, t] = tuple(layer.data[li].uv)
                sense += sum(a[1] * b[0] - b[1] * a[0] for a, b in zip(c, c[1:] + c[:1]))
            cut = [r for r in range(1, total - 1) if (V(uv[r - 1, 0, (1, 0)]) - V(uv[r, 0, (0, 0)])).length > 1e-4]   # a long cord's strip is cut there
            rows = sorted({*s['rows'][lv], *cut})
            steps = list(zip(rows, rows[1:])) + ([(rows[-1], rows[0])] if s.get('closed') else [])
            for r, r2 in steps:
                for k, k2 in s['pairs'][lv]:
                    rb, kb = (r2 - 1) % total, (k2 - 1) % n
                    cell = [((r, k), uv[r, k, (0, 0)]), ((r, k2), uv[r, kb, (0, 1)]), ((r2, k2), uv[rb, kb, (1, 1)]), ((r2, k), uv[rb, k, (1, 0)])]
                    for x, _ in cell:
                        if x not in ids:
                            ids[x] = len(VS); VS.append(tuple(me.vertices[at + x[0] * n + x[1]].co))
                    cell = cell if sense > 0 else cell[::-1]
                    if (V(VS[ids[cell[0][0]]]) - V(VS[ids[cell[2][0]]])).length > (V(VS[ids[cell[1][0]]]) - V(VS[ids[cell[3][0]]])).length:
                        cell = cell[1:] + cell[:1]
                    for w in ((0, 1, 2), (0, 2, 3)):
                        FS.append(tuple(ids[cell[i][0]] for i in w)); TS += [cell[i][1] for i in w]
        x = bpy.data.meshes.new(f'{m.name}_G{lv + 1}')
        x.from_pydata(VS, [], FS)
        x.uv_layers.new(name=layer.name).data.foreach_set('uv', np.array(TS, np.float32).ravel())
        x.polygons.foreach_set('use_smooth', [True] * len(FS))
        for q in me.materials:
            x.materials.append(q)
        x.update()
        g = bpy.data.objects.new(x.name, x)
        bpy.context.scene.collection.objects.link(g)
        out.append(g)
        if share is None:
            assert len(gone) == len(me.polygons), 'some part is not in spec'
            continue
        rest = m.copy(); rest.data = me.copy()
        bpy.context.scene.collection.objects.link(rest)
        bm = bmesh.new(); bm.from_mesh(rest.data); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in gone], context='FACES')
        bm.to_mesh(rest.data); bm.free()
        k = (share[lv] * tri(range(len(me.polygons))) - len(FS)) / sum(len(p.vertices) - 2 for p in rest.data.polygons)
        print(f'{m.name} LOD{lv + 1}: grids {len(FS)} tris, the rest at {k:.3f}')
        assert k > 0.05, 'the grids alone are over their share'
        l = C.make_decimated_lod(rest, f'{m.name}_L{lv + 1}', min(1.0, k))
        bpy.data.objects.remove(rest, do_unlink=True)
        bpy.ops.object.select_all(action='DESELECT')
        g.select_set(True); l.select_set(True); bpy.context.view_layer.objects.active = l
        bpy.ops.object.join()
        out[-1] = l
    return tuple(out)


def split_uv(o, at, axis=2):
    """Cut a long timber's atlas strip at the given heights, so the longest piece does not set the scale of the whole atlas."""
    if 'BakeUV' not in o.data.uv_layers:
        return o
    uv = o.data.uv_layers['BakeUV'].data
    for p in o.data.polygons:
        k = sum(p.center[axis] > a for a in at)
        for li in p.loop_indices:
            uv[li].uv = (uv[li].uv[0], uv[li].uv[1] + 3.0 * k)
    return o


def unseen(o, test, k=0.3):
    """Faces nobody sees (test(polygon) true) get only k of their share of the atlas."""
    at = o.data.attributes.get('uv_small') or o.data.attributes.new('uv_small', 'FLOAT', 'FACE')
    at.data.foreach_set('value', [k if test(p) else 1.0 for p in o.data.polygons])
    return o


def copy_of(o, master):
    """o shares the atlas patch of master, a part made by the same call."""
    if o is not master:
        o['uv_master'] = master.name
    return o


def shift(o, fn):
    """Move the finished part's points: fn(Vector) -> Vector."""
    for v in o.data.vertices:
        v.co = fn(v.co.copy())
    o.data.update()
    return o


# ------------------------------------------------------------------ ground: stones, earth, grass
def field_stones(name, mat, specs, n=7):
    """Unworked stones half sunk in the ground. specs: (x, y, z of the middle, length, width, height, turn in degrees, seed, shade).
    A rounded block with a few broad breaks; what is below the ground is left out."""
    b = Buf()
    for (x, y, z, sx, sy, sz, deg, seed, tv) in specs:
        rnd = random.Random(seed)
        sd = V((seed * 1.37, seed * 2.11, seed * 0.73))
        cuts = [(V((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 0.9))).normalized(), rnd.uniform(0.80, 0.98)) for _ in range(8)]
        ca, sa = cos(np.radians(deg)), sin(np.radians(deg))
        idx = {}

        def vert(p):
            k = tuple(round(c * n) for c in p)
            if k not in idx:
                q = V(p)
                q /= (abs(q.x) ** 5 + abs(q.y) ** 5 + abs(q.z) ** 5) ** 0.2
                for d, c in cuts:
                    e = q.dot(d) - c
                    if e > 0:
                        q -= d * e * 0.88
                w = 0.10 * noise.noise(q * 1.1 + sd) + 0.045 * noise.noise(q * 3.1 + sd) + 0.016 * noise.noise(q * 8.0 + sd)
                q *= 1 + w
                px, py, pz = q.x * sx / 2, q.y * sy / 2, q.z * sz / 2
                idx[k] = (x + px * ca - py * sa, y + px * sa + py * ca, z + pz)
            return idx[k]
        ids = {}
        for ax in range(3):
            for sg in (-1, 1):
                for i in range(n):
                    for j in range(n):
                        c = []
                        for da, db in ((0, 0), (1, 0), (1, 1), (0, 1)):
                            p = [0, 0, 0]
                            p[ax] = sg
                            p[(ax + 1) % 3], p[(ax + 2) % 3] = -1 + 2 * (i + da) / n, -1 + 2 * (j + db) / n
                            c.append(tuple(p))
                        c = c if sg > 0 else c[::-1]
                        q = [vert(p) for p in c]
                        if max(w[2] for w in q) <= 0.002:
                            continue
                        f = []
                        for p, w in zip(c, q):
                            k = tuple(round(e * n) for e in p)
                            if k not in ids:
                                ids[k] = b.vert((w[0], w[1], max(0.0, w[2])), tv)
                            f.append(ids[k])
                        b.face(f)
    return b.obj(name, mat, 48)


def mound(name, mat, x, y, r, h, seed, ry=None, hole=None):
    """The earth trodden in round a foot: a flat heap that runs out to the ground. hole: half width of the post standing in it."""
    b = Buf()
    ry = ry or r
    rings, seg = (0.0, 0.25, 0.45, 0.62, 0.78, 0.90, 1.0), 30
    prev = None
    for q in rings:
        ring = []
        for k in range(seg if q else 1):
            a = 2 * pi * k / seg
            e = 1 + 0.16 * noise.noise(V((cos(a) * 1.3, sin(a) * 1.3, seed)))
            p = V((x + r * q * e * cos(a), y + ry * q * e * sin(a), 0))
            z = h * (1 - q * q) ** 0.8 * (1 + 0.5 * noise.noise(V((p.x * 9, p.y * 9, seed)))) if q < 1 else 0.0
            ring.append(b.vert((p.x, p.y, max(0.0, z)), 0.5))
        if prev:
            for k in range(seg):
                k2 = (k + 1) % seg
                f = (prev[0], ring[k], ring[k2]) if len(prev) == 1 else (prev[k], ring[k], ring[k2], prev[k2])
                b.face(f, buv=[b.v[i][:2] for i in f])
        prev = ring
    return b.obj(name, mat, 0)


def grass(name, mat, places, seed=3, units=24, width=0.0024, splay=(0.25, 0.75)):
    """places: (x, y, z, blades, height, spread, (lean x, lean y)). Same blades as the tea pavilion's joints."""
    rng = random.Random(seed)
    b = Buf()
    for x, y, z, n, h, spread, out in places:
        for _ in range(n):
            a = rng.uniform(0, 2 * pi)
            hh = h * rng.uniform(0.45, 1.15)
            w = width * rng.uniform(0.8, 1.6)
            c = V((x + rng.gauss(0, spread), y + rng.gauss(0, spread), z))
            d = V((cos(a) + out[0], sin(a) + out[1], 0)) * hh * rng.uniform(*splay)
            sd = V((-d.y, d.x, 0)).normalized() * w
            tv = rng.random()
            nb = d.normalized() * 0.0003
            st = [(0.0, 0.0, 1.0), (0.18, 0.45, 0.95), (0.52, 0.80, 0.65), (1.0, 0.86 + 0.1 * rng.random(), 0.0)]
            for flip in (1, -1):
                rows = [[b.vert(c + d * q + V((0, 0, hh * u)) + sd * k * r_ + nb * flip, tv, (0, .4, .75, 1)[i]) for k in ((-1, 1) if r_ else (0,))] for i, (q, u, r_) in enumerate(st)]
                for i in range(3):
                    f = (rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]) if i < 2 else (rows[i][0], rows[i][1], rows[i + 1][0])
                    q = [(0.0, 0.006), (0.4, 0.006), (0.75, 0.004), (1.0, 0.0)]
                    uv = [(-q[i][1], q[i][0] * hh), (q[i][1], q[i][0] * hh), (q[i + 1][1], q[i + 1][0] * hh), (-q[i + 1][1], q[i + 1][0] * hh)]
                    uv = uv if i < 2 else [uv[0], uv[1], (0.0, hh)]
                    b.face(f if flip > 0 else f[::-1], buv=uv if flip > 0 else uv[::-1])
    o = repeat(b.obj(name, mat, 0), 11, units)
    o['ao_min'] = 0.85
    return o


# ------------------------------------------------------------------ flat things cut to an outline: carved boards, paper
def resample(loop, step):
    out = []
    for p, q in zip(loop, loop[1:] + loop[:1]):
        p, q = V(p), V(q)
        n = max(1, round((q - p).length / step))
        out += [p.lerp(q, k / n) for k in range(n)]
    return out


def inset(loop, d):
    """The closed loop moved inward by d (counter-clockwise loops), mitres kept short."""
    out = []
    n = len(loop)
    for i in range(n):
        a, p, c = loop[i - 1], loop[i], loop[(i + 1) % n]
        e0, e1 = (p - a).normalized(), (c - p).normalized()
        n0, n1 = V((-e0.y, e0.x)), V((-e1.y, e1.x))
        m = n0 + n1
        if m.length < 1e-6:
            m = n0.copy()
        m.normalize()
        out.append(p + m * d / max(0.45, m.dot(n0)))
    return out


def groove(line, w, closed=False, step=0.012):
    """A carved stroke along a polyline: (left, middle, right, how deep 0-1), running out to nothing at both ends unless closed."""
    P = [V(p) for p in line]
    Q = []
    for p, q in zip(P, P[1:] + (P[:1] if closed else [])):
        n = max(1, round((q - p).length / step))
        Q += [p.lerp(q, k / n) for k in range(n)]
    if not closed:
        Q.append(P[-1])
    n = len(Q)
    L = [0.0]
    for p, q in zip(Q, Q[1:]):
        L.append(L[-1] + (q - p).length)
    left, mid, right, dep = [], [], [], []
    for i, p in enumerate(Q):
        a = Q[i - 1] if closed or i else p
        c = Q[(i + 1) % n] if closed or i < n - 1 else p
        e0, e1 = (p - a), (c - p)
        e0 = e0.normalized() if e0.length > 1e-9 else e1.normalized()
        e1 = e1.normalized() if e1.length > 1e-9 else e0
        m = V((-e0.y - e1.y, e0.x + e1.x)).normalized()
        k = 1 / max(0.6, m.dot(V((-e0.y, e0.x))))
        s = 1.0 if closed else min(1.0, 0.22 + min(L[i], L[-1] - L[i]) / (1.7 * w))
        s *= 1 + 0.16 * noise.noise(V((p.x * 40, p.y * 40, 3.0)))
        left.append(p + m * w / 2 * s * k); mid.append(p); right.append(p - m * w / 2 * s * k); dep.append(0.0 if not closed and i in (0, n - 1) else s)
    return left, mid, right, dep, closed


def sheet(loop, strokes, grid, keep=0.006):
    """Triangulate the area inside the loop with the strokes in it. Returns points [(x, y, depth 0-1)], triangles, the loop's indices."""
    pts, dep, ed = [], [], []

    def add(ps, ds, closed):
        i0 = len(pts)
        pts.extend(V((p.x, p.y)) for p in ps); dep.extend(ds)
        n = len(ps)
        ed.extend((i0 + k, i0 + (k + 1) % n) for k in range(n if closed else n - 1))
        return list(range(i0, i0 + n))
    rim = add(loop, [0.0] * len(loop), True)
    for l, m, r, d, closed in strokes:
        if closed:
            add(l, [0.0] * len(l), True); add(m, d, True); add(r, [0.0] * len(r), True)
        else:
            a = add(l, [0.0] * len(l), False); c = add(m, d, False); e = add(r, [0.0] * len(r), False)
            ed.extend(((a[0], c[0]), (c[0], e[0]), (a[-1], c[-1]), (c[-1], e[-1])))
    fixed = np.array([p[:] for p in pts])
    lo, hi = fixed.min(0), fixed.max(0)
    rng = random.Random(len(pts))
    for i in range(int((hi[0] - lo[0]) / grid) + 1):
        for j in range(int((hi[1] - lo[1]) / grid) + 1):
            p = V((lo[0] + (i + 0.5 + rng.uniform(-.25, .25)) * grid, lo[1] + (j + 0.5 + rng.uniform(-.25, .25)) * grid))
            if np.hypot(fixed[:, 0] - p.x, fixed[:, 1] - p.y).min() > max(keep, grid * 0.35) and inside(p, loop):
                pts.append(p); dep.append(0.0)
    v, _, f, ov, _, _ = delaunay_2d_cdt(pts, ed, [rim], 1, 1e-6)
    P = [(p.x, p.y, max([dep[i] for i in o] or [0.0])) for p, o in zip(v, ov)]
    where = {i: k for k, o in enumerate(ov) for i in o}
    tri = [t if (V(P[t[1]][:2]) - V(P[t[0]][:2])).cross(V(P[t[2]][:2]) - V(P[t[0]][:2])) > 0 else tuple(reversed(t)) for t in f]
    return P, tri, [where[i] for i in rim]


def inside(p, loop):
    c = False
    for a, b in zip(loop, loop[1:] + loop[:1]):
        if (a.y > p.y) != (b.y > p.y) and p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x:
            c = not c
    return c


def plank(name, mat, outline, thick, place, seed=1, tv=0.5, strokes=(), depth=0.0045, arris=0.005, grid=0.045, warp=0.004, cup=0.003, end_grain=lambda p, n: abs(n.x) > 0.6):
    """A thick board cut to an outline (counter-clockwise, x along the grain, z up), carved on its front.
    place(x, depth into the board, z) -> world. Its surface is a little uneven and cupped, its front and back edges worn."""
    b = Buf()
    sd = V((seed * 3.1, seed * 1.7, seed * 5.3))
    rng = random.Random(seed)
    out = [p + V((noise.noise(V((p.x * 14, p.y * 14, 1)) + sd), noise.noise(V((p.x * 14, p.y * 14, 7)) + sd))) * 0.0022 for p in resample(outline, 0.03)]
    ys = [p.y for p in out]
    ym, hh = (min(ys) + max(ys)) / 2, (max(ys) - min(ys)) / 2
    u0, v0 = rng.uniform(0, 1.5), rng.uniform(0, 0.5)

    def bend(x, z):
        return warp * noise.noise(V((x * 2.2, z * 2.0, 4)) + sd) * 1.6 + 0.0011 * noise.noise(V((x * 16, z * 40, 2)) + sd) + cup * ((z - ym) / hh) ** 2

    def P(x, d, z, **k):
        return b.vert(place(x, d + bend(x, z), z), tv, **k)

    def cap(x, d, z):
        return ((z - ym) / 0.16 + 0.1, (d + 0.05) / 0.16)
    inn = inset(out, arris)
    pf, tf, rf = sheet(inn, [groove(*s) if isinstance(s, tuple) else groove(**s) for s in strokes], grid)
    fi = [P(x, c * depth, z, cut=c) for x, z, c in pf]
    for t in tf:
        q = t
        b.face([fi[i] for i in q], [(u0 + pf[i][0], v0 + pf[i][1]) for i in q], buv=[(pf[i][0], pf[i][1]) for i in q])
    pb, tb, rb = sheet(inn, [], grid * 1.8)
    bi = [P(x, thick, z) for x, z, _ in pb]
    for t in tb:
        q = t[::-1]
        b.face([bi[i] for i in q], [(u0 + 0.7 + pb[i][0], v0 + 0.3 + pb[i][1]) for i in q], buv=[(pb[i][0] + 4, pb[i][1]) for i in q])
    n = len(out)
    e0 = [P(p.x, arris * 0.8, p.y, wear=0.5) for p in out]
    e1 = [P(p.x, thick - arris * 0.8, p.y, wear=0.3) for p in out]
    s = 0.0
    for i in range(n):
        j = (i + 1) % n
        ln = (out[j] - out[i]).length
        t = (out[j] - out[i]).normalized()
        nn = V((t.y, 0, -t.x))
        eg = end_grain(out[i], nn)
        k = int(s / 0.8)                                       # the edge strip in pieces of 0.8 m
        d2, w2 = thick - arris * 0.8, 0.007 + thick - arris * 1.6
        for a0, a1, c0, c1, d0, d1, w0, w1 in ((fi[rf[i]], fi[rf[j]], e0[i], e0[j], 0.0, arris * 0.8, 0.0, 0.007), (e0[i], e0[j], e1[i], e1[j], arris * 0.8, d2, 0.007, w2),
                                               (e1[i], e1[j], bi[rb[i]], bi[rb[j]], d2, thick, w2, w2 + 0.007)):
            f = (a0, c0, c1, a1)
            g = [(u0 + s, v0 + 0.31 + w0), (u0 + s, v0 + 0.31 + w1), (u0 + s + ln, v0 + 0.31 + w1), (u0 + s + ln, v0 + 0.31 + w0)]     # along the edge
            c = [cap(out[i].x, d0, out[i].y), cap(out[i].x, d1, out[i].y), cap(out[j].x, d1, out[j].y), cap(out[j].x, d0, out[j].y)] if eg else None
            b.face(f, g, c, buv=[(s - 0.8 * k + 8 + 2 * k, w0), (s - 0.8 * k + 8 + 2 * k, w1), (s + ln - 0.8 * k + 8 + 2 * k, w1), (s + ln - 0.8 * k + 8 + 2 * k, w0)])
        s += ln
    o = b.obj(name, mat, 38)
    if o.data.polygons[0].normal.dot(V(place(0, -1, 0)) - V(place(0, 0, 0))) < 0:
        o.data.flip_normals()
    return o


def torn(a, c, seed, amp=0.012, step=0.007):
    """The ragged line where paper tore, from a to c."""
    a, c = V(a), V(c)
    n = max(2, round((c - a).length / step))
    t = (c - a).normalized()
    m = V((-t.y, t.x))
    return [a.lerp(c, k / n) + m * amp * sin(pi * k / n) ** 0.3 * (noise.noise(V((k * 0.21, seed, 0))) + 0.6 * noise.noise(V((k * 0.63, seed, 5))) + 0.3 * noise.noise(V((k * 1.9, seed, 9)))) for k in range(n)]


def paper(name, mat, outline, place, seed, tv, nails, curls=(), grid=0.014, off=0.0070, puff=0.010, thick=0.0013, hem=0.02):
    """A sheet of old paper on a board. outline: counter-clockwise (x, z) about the sheet's own middle; nails: (x, z) where it is held flat;
    curls: (corner x, z, length of the bend, radius) corners that rolled up; place(x, stand-off, z) -> world."""
    b = Buf()
    loop = resample(outline, grid * 0.9)                         # fine enough to roll up
    P, tri, rim = sheet(loop, [], grid, keep=0.004)
    sd = V((seed * 2.7, seed * 1.1, seed * 4.3))
    seg = [(a, c) for a, c in zip(loop, loop[1:] + loop[:1])]

    def edge(p):
        e = 9.0
        for a, c in seg:
            d = c - a
            t = max(0.0, min(1.0, (p - a).dot(d) / max(1e-12, d.length_squared)))
            e = min(e, (p - a - d * t).length)
        return e
    pos, ed = [], []
    for x, z, _ in P:
        p = V((x, z))
        near = min([(p - V(q)).length for q in nails])
        free = min(1.0, near / 0.10) ** 1.3
        h = off + puff * free * (0.55 + 0.9 * noise.noise(V((x * 7, z * 5, 1)) + sd)) + 0.0016 * noise.noise(V((x * 45, z * 38, 3)) + sd) + 0.0010 * abs(noise.noise(V((x * 24, z * 95, 6)) + sd))
        h = max(off * 0.6, h)
        q = V((x, z))
        for cx, cz, ln, r in curls:
            d = V((1 if cx > 0 else -1, 0.85 if cz > 0 else -0.85)).normalized()       # across the corner
            s = q.dot(d) - (V((cx, cz)).dot(d) - ln)
            if s > 0:
                a = s / r
                q = q - d * (s - r * sin(a)); h += r * (1 - cos(a))
        pos.append((q.x, h, q.y)); ed.append(edge(p))
    nrm = [V((0, 0, 0)) for _ in P]
    for t in tri:
        a, c, e = (V(pos[i]) for i in t)
        nn = (c - a).cross(e - a)
        for i in t:
            nrm[i] += nn
    nrm = [(q.normalized() if q.length else V((0, 1, 0))) for q in nrm]
    if sum(q.y for q in nrm) < 0:
        nrm = [-q for q in nrm]
    fr = [b.vert(place(*p), tv, edge=e) for p, e in zip(pos, ed)]
    bk = [b.vert(place(*(V(p) - n_ * thick)), tv, edge=e) for p, n_, e in zip(pos, nrm, ed)]
    g = lambda t: [(P[i][0] + seed * 0.37, P[i][1] + seed * 0.21) for i in t]
    for t in tri:
        b.face([fr[i] for i in t], g(t), buv=[(P[i][0], P[i][1]) for i in t])
        r = t[::-1]
        b.face([bk[i] for i in r], g(r), buv=[(P[i][0] + 2, P[i][1]) for i in r], small=0.55)
    n = len(rim)
    s = 0.0
    for k in range(n):
        i, j = rim[k], rim[(k + 1) % n]
        ln = (V(P[i][:2]) - V(P[j][:2])).length
        b.face((fr[i], bk[i], bk[j], fr[j]), [(P[i][0], P[i][1])] * 2 + [(P[j][0], P[j][1])] * 2, buv=[(s % 0.6 + 4 + s // 0.6, 0), (s % 0.6 + 4 + s // 0.6, .002), (s % 0.6 + ln + 4 + s // 0.6, .002), (s % 0.6 + ln + 4 + s // 0.6, 0)])
        s += ln
    return outward(b.obj(name, mat, 0))


def nail(b, p, d, r=0.0045, up=0.0035, seed=1):
    """The square head of a forged nail at p, looking along d."""
    d = V(d).normalized()
    a = d.cross(V((0.13, 0.2, 0.97))).normalized()
    c = d.cross(a)
    rng = random.Random(seed)
    t = rng.uniform(0, pi / 2)
    a, c = a * cos(t) + c * sin(t), c * cos(t) - a * sin(t)
    p = V(p)
    low = [b.vert(p + a * (r * x) + c * (r * y) - d * 0.001) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    mid = [b.vert(p + a * (r * x) + c * (r * y) + d * up * 0.45) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    top = [b.vert(p + a * (r * .45 * x) + c * (r * .45 * y) + d * up) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for l0, l1 in ((low, mid), (mid, top)):
        for i in range(4):
            j = (i + 1) % 4
            b.face((l0[i], l0[j], l1[j], l1[i]), smooth=False)
    b.face(top, smooth=False)


# ------------------------------------------------------------------ roof of small grey tiles on two slopes
PITCH, EXPO, TLEN, THICK = 0.187, 0.105, 0.140, 0.011          # the tea pavilion's tiles


def tile_roof(name, mat, half_len, y_eave, z_ridge, tan, seed=5, wet=0.45, units=20, pitch=PITCH):
    """Two slopes with their ridge along x at (y 0, z_ridge), running down to |y| = y_eave. Pans (hollow up) and covers (hollow down), all one
    size, each a closed shell; the ridge itself is made by ridge(). Returns two objects: pans, covers."""
    rng = random.Random(seed)
    k = sqrt(1 + tan * tan)
    L = y_eave * k
    ncol = int(half_len * 2 / pitch)
    rows = int((L - 0.030) / EXPO) + 1
    out = []
    for kind in (0, 1):
        hw = 0.088 if kind == 0 else 0.079
        prf = (lambda q: 0.030 * q * q) if kind == 0 else (lambda q: 0.056 * (1 - q * q) ** 0.85)
        seg = 6
        tiles = []
        for side in (-1, 1):
            U, N = V((0, -side / k, tan / k)), V((0, side * tan / k, 1 / k))
            A = U.cross(N)
            for i in range(ncol + kind):
                cx = (i - (ncol - 1 + kind) / 2) * pitch + rng.gauss(0, 0.0025)
                for r in range(rows):
                    s = r * EXPO - 0.012 * kind + rng.gauss(0, 0.0028)
                    ln = min(TLEN, L - s - 0.004)
                    if ln < 0.05:
                        continue
                    m = wet + 0.55 * noise.noise(V((cx * 2.2, side * 3 + s * 4, seed))) + 0.35 * noise.noise(V((cx * 6, s * 9 + side, seed + 4)))
                    tiles.append((V((0, side * y_eave, z_ridge - tan * y_eave)), U, N, A, cx, s, ln, rng.gauss(0, 0.020), rng.gauss(0, 0.022), rng.uniform(0, 0.005), min(1.0, max(0.0, rng.gauss(0.45, 0.22))), min(1.0, max(0.0, m)), r))
        rng.shuffle(tiles)
        b = Buf()
        for (o0, U, N, A, cx, s, ln, yaw, roll, dh, tv, ms, r) in tiles:
            base = o0 + V((cx, 0, 0)) + U * s + N * (0.004 + (0.0125 if kind else 0.0) + dh)
            sg = 1 if A.x > 0 else -1
            U2, A2 = U * cos(yaw) + V((1, 0, 0)) * sin(yaw), V((1, 0, 0)) * cos(yaw) - U * sin(yaw)

            def P(q, l, dn=0.0):
                tp = 1 + (0.12 if kind else -0.12) * (0.5 - l / TLEN)
                h, e = prf(q), 0.03
                slope = (prf(min(1, q + e)) - prf(max(-1, q - e))) / ((min(1, q + e) - max(-1, q - e)) * hw * tp)
                nn = (N - A2 * slope).normalized()
                return base + A2 * (q * hw * tp) + U2 * l + N * (h + roll * q * hw + 0.017 * (1 - l / TLEN)) - nn * dn
            Q = [-1 + 2 * j / seg for j in range(seg + 1)]
            arc = [0.0]
            for q0, q1 in zip(Q, Q[1:]):
                arc.append(arc[-1] + hypot((q1 - q0) * hw, prf(q1) - prf(q0)))
            row = lambda l, dn: [b.vert(P(q, l, dn), tv, moss=ms) for q in Q]
            t0, t1 = row(0, 0), row(ln, 0)
            f0, f1 = row(0, 0), row(0, THICK)
            b0, b1 = row(0, THICK), row(ln, THICK)

            def quad(ids, uv, small=1.0):
                if sg < 0:
                    ids, uv = ids[::-1], uv[::-1]
                b.face(ids, smooth=True, buv=uv, small=small)
            for j in range(seg):
                a0, a1 = arc[j], arc[j + 1]
                quad((t0[j], t0[j + 1], t1[j + 1], t1[j]), [(a0, 0), (a1, 0), (a1, ln), (a0, ln)])
                quad((f1[j], f1[j + 1], f0[j + 1], f0[j]), [(a0 + 1, 0), (a1 + 1, 0), (a1 + 1, THICK), (a0 + 1, THICK)])
                quad((b1[j], b1[j + 1], b0[j + 1], b0[j]), [(a0 + 2, ln), (a1 + 2, ln), (a1 + 2, 0), (a0 + 2, 0)], 0.5)
            for j, flip in ((0, False), (seg, True)):
                c = [b.vert(P(Q[j], l, dn), tv, moss=ms) for l, dn in ((0, 0), (ln, 0), (ln, THICK), (0, THICK))]
                uv = [(3 + j, 0), (3 + j + ln, 0), (3 + j + ln, THICK), (3 + j, THICK)]
                quad(c[::-1] if flip else c, uv[::-1] if flip else uv, 0.7)
        o = b.obj(f'{name}_{"Covers" if kind else "Pans"}', mat, 38)
        out.append(repeat(o, (3 * seg + 2) * 4, units))
        o['lod2'] = json.dumps(dict(faces=3 * seg + 2, merge=[[3 * j, 3 * j + 3] for j in (0, 2, 4)], lip=[[3 * j + 1, 3 * j + 4] for j in (0, 2, 4)]))
        if o.data.polygons[0].normal.z < 0:
            o.data.flip_normals()
    return out


def ridge(M, half_len, z, seed=9):
    """The ridge: a bed of lime and clay, two courses of tiles laid flat, hollow-down caps. z = the peak of the tile bed."""
    rng = random.Random(seed)
    out = []
    b = Buf()
    sec = ((-0.118, -0.129), (-0.105, -0.042), (-0.074, 0.030), (0.074, 0.030), (0.105, -0.042), (0.118, -0.129))   # reaches down between the tiles to the boards
    prev = None
    n = 9
    for i in range(n):
        x = -half_len + 2 * half_len * i / (n - 1)
        ring = [b.vert((x, a + 0.005 * noise.noise(V((i, j, seed))), z + h + 0.003 * noise.noise(V((i * 1.3, j, seed + 3)))), 0.5) for j, (a, h) in enumerate(sec)]
        if prev:
            for j in range(len(sec) - 1):
                b.face((prev[j], prev[j + 1], ring[j + 1], ring[j]))
        if i in (0, n - 1):
            b.face([b.vert(b.v[q], 0.5) for q in (ring[::-1] if i == 0 else ring)], smooth=False)
        prev = ring
    o = b.obj('RidgeBed', M['mortar'], 50); gd22.fix_normals(o); out.append(o)
    b = Buf()
    x1 = half_len + 0.012
    for c, (w, h0) in enumerate(((0.088, 0.028), (0.078, 0.045))):
        x = -x1 + (-0.09 if c else 0)
        while x < x1 - 0.02:
            a, e = max(x, -x1 + 0.006 * c), min(x + 0.19, x1 - 0.006 * c)
            if e - a > 0.03:
                slab(b, a, e - 0.003, w + rng.uniform(-.004, .004), z + h0 + rng.uniform(-.0012, .0012), 0.0145, min(1, max(0, rng.gauss(0.45, 0.22))), rng.uniform(.1, .5))
            x += 0.19
    out.append(repeat(b.obj('RidgeCourses', M['cap'], 30), 24, 8))
    out[-1]['lod2'] = json.dumps(dict(faces=6, merge=[], lip=[], flat=[0, 1, 2, 3, 4]))
    b, pl = Buf(), Buf()

    def cap(p, U, hw, rise, tv, length=0.205, lift=0.011, thick=0.012, seg=8):
        gd22.cap_tile(b, p, U, V((0, 0, 1)), length, hw, rise, tv, 0.3, lift=lift, thick=thick, plug=pl)
        A = U.cross(V((0, 0, 1)))                                # and its hollow side, seen from below at the lifted front edge
        r = [[b.vert(p + U * l + A * ((wd * hw - thick) * sin(-pi / 2 + pi * k / seg)) + V((0, 0, (rise - thick) * cos(-pi / 2 + pi * k / seg) + up)), tv) for k in range(seg + 1)] for l, up, wd in ((0, lift, 1.05), (length, 0, 0.95))]
        for k in range(seg):
            b.face((r[1][k], r[1][k + 1], r[0][k + 1], r[0][k]))
        ar, f0 = pi * (hw + rise) / 2 / seg, len(b.f) - 4 * seg       # laid out here: back, front edge, hollow side
        for i in range(4 * seg):
            k, j = i % seg, i // seg
            x, y, h = (0, j * length / 2, length / 2) if j < 2 else (1, 0, thick) if j == 2 else (2, 0, length)
            b.b[f0 + i] = [(x + k * ar, y), (x + (k + 1) * ar, y), (x + (k + 1) * ar, y + h), (x + k * ar, y + h)]
            b.sml[f0 + i] = 0.5 if j == 3 else 1.0
    n = max(2, round((2 * x1 - 0.2) / 0.185) + 1)
    for i in range(n - 1):
        x = -x1 - 0.004 + i * (2 * x1 - 0.21) / (n - 2)
        cap(V((x, rng.uniform(-.003, .003), z + 0.055)), V((1, 0, 0)), 0.070, 0.048, min(1, max(0, rng.gauss(0.45, 0.22))))
    # the last one turned round, so both ends show a tile's front edge
    cap(V((x1 + 0.006, 0, z + 0.063)), V((-1, 0, 0)), 0.075, 0.051, 0.55)
    o = repeat(b.obj('RidgeCaps', M['cap'], 40), 128, 7); out.append(o)
    o['lod2'] = json.dumps(dict(faces=32, merge=[[k, k + 1, k + 8, k + 9] for k in (0, 2, 4, 6)], lip=[[k, k + 1] for k in (16, 18, 20, 22)]))
    # lime mortar the caps sit in: without it one looks through under them at the sky
    b, prev, n = Buf(), None, 26
    for i in range(n):
        x = (-x1 + 0.013) + (2 * x1 - 0.026) * i / (n - 1)
        ring = []
        for j in range(9):
            a = -pi / 2 + pi * j / 8
            q = 1 - 0.05 * max(0, noise.noise(V((i * 0.9, j * 0.8, seed + 6)))) - (0.03 if 2 < j < 6 else 0)
            ring.append(b.vert((x, 0.0525 * q * sin(a), z + 0.054 + 0.033 * q * cos(a)), 0.5))
        if prev:
            for j in range(8):
                b.face((prev[j], prev[j + 1], ring[j + 1], ring[j]))
        if i in (0, n - 1):
            b.face([b.vert(b.v[q], 0.5) for q in (ring[::-1] if i == 0 else ring)], smooth=False)
        prev = ring
    o = b.obj('RidgeMortar', M['mortar'], 50); gd22.fix_normals(o); out.append(o)
    out.append(repeat(pl.obj('RidgePlugs', M['mortar'], 30), 24, 7))
    return out


def slab(b, x0, x1, w, z, t, tv, moss=0.2):
    c = [b.vert((x, y, zz), tv, 0, 1, moss=moss) for zz in (z, z + t) for x, y in ((x0, -w), (x1, -w), (x1, w), (x0, w))]
    for q in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)):
        b.face(tuple(c[i] for i in q), smooth=False)


# ------------------------------------------------------------------ rope and iron
def smooth_line(P, n=6, closed=False):
    """Catmull-Rom through the points."""
    P = [V(p) for p in P]
    m = len(P)
    out = []
    for i in range(m if closed else m - 1):
        p0 = P[i - 1] if closed or i else P[0] * 2 - P[1]
        p1, p2 = P[i], P[(i + 1) % m]
        p3 = P[(i + 2) % m] if closed or i + 2 < m else P[-1] * 2 - P[-2]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    if not closed:
        out.append(P[-1])
    return out


def rope(b, pts, r=0.0052, sides=6, tv=0.5, u0=0.0, caps=False):
    """A cord along pts. Its atlas strip is cut every 0.9 m."""
    k0 = len(b.b)
    u = tube(b, pts, r, sides, tv, u0, caps=caps)
    for f in range(k0, len(b.b)):
        if len(b.b[f]) == 4:
            k = int((min(q[0] for q in b.b[f]) - u0) / 0.9)
            b.b[f] = [(q[0] - 0.9 * k, q[1] + 1.0 * k) for q in b.b[f]]
    return u


def hook(b, top, h=0.105, r=0.0045, gap=0.032, seed=1, face=1):
    """A forged S-shaped hook hanging from `top` (the inside of the eye it hangs in); the lantern hangs in its lower bow.
    Returns the point the lantern's loop rests on."""
    top = V(top)
    e, w = 0.014, gap / 2
    P = [(0.010, -0.020), (0.0135, -0.006), (0.0085, 0.0045), (0.0, 0.0065), (-0.0095, 0.003), (-0.0125, -0.010), (-0.006, -0.026), (0.001, -0.040),
         (0.002, -h + w * 1.55), (0.010, -h + w * 1.15), (w, -h + w * 0.55), (w * 0.86, -h - 0.001), (w * 0.35, -h - w * 0.42), (-w * 0.25, -h - w * 0.45), (-w * 0.80, -h - 0.002), (-w * 1.02, -h + w * 0.62), (-w * 1.22, -h + w * 1.02)]
    P = [(face * x, 0.0012 * sin(i * 1.7 + seed), z) for i, (x, z) in enumerate(P)]
    pts = smooth_line([top + V(p) for p in P], 4)
    m = len(pts) - 1
    tube(b, pts, lambda t: r * (0.62 + 0.38 * min(1.0, t / 0.10)) * (1.0 if t < 0.86 else 1.0 - 0.60 * (t - 0.86) / 0.14), 8, 0.5, caps=True)
    return top + V((0, 0, -h - w * 0.42 + r))


def ring_eye(b, c, r_ring, r, axis='y', sides=8, n=18):
    c = V(c)
    P = []
    for k in range(n):
        a = 2 * pi * k / n
        P.append(c + (V((r_ring * cos(a), 0, r_ring * sin(a))) if axis == 'y' else V((0, r_ring * cos(a), r_ring * sin(a)))))
    tube(b, P, r, sides, 0.5, close=True)


# ------------------------------------------------------------------ what gd_export.run() and gd_view need
def tris(d):
    return {g: sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons) for g, objs in list(d['groups'].items()) + [('Detail_' + k, v) for k, v in d.get('detail', {}).items()]}
