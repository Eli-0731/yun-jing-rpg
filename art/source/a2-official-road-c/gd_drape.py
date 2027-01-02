"""How a cloth hangs (C, 12/21 A2 pack): position based dynamics on a grid, numpy only, no files, the same result on every run.

settle() gets the cloth's own flat shape (metres), where it starts and which points are held; it returns the points at rest. mesh() makes the
two-sided sheet out of them (its hems a little thicker), with the attributes the cloth material reads.
"""
import hashlib
import inspect
import os
import time
from pathlib import Path
import numpy as np

CACHE = Path(__file__).resolve().parents[4] / 'tooling' / 'bake-cache' / 'a2-official-road-c'     # outside the repo; only saves the wait


def _colours(nx, ny):
    """Pairs of grid points that are tied together, in sets where no point occurs twice: (slice a, slice b, kind)."""
    s, out = slice, []
    al = s(None)
    for p in (0, 1):
        out.append(((s(p, nx - 1, 2), al), (s(p + 1, nx, 2), al), 'thread'))
        out.append(((al, s(p, ny - 1, 2)), (al, s(p + 1, ny, 2)), 'thread'))
    for p in (0, 1):
        out.append(((s(p, nx - 1, 2), s(0, ny - 1)), (s(p + 1, nx, 2), s(1, ny)), 'shear'))
        out.append(((s(p, nx - 1, 2), s(1, ny)), (s(p + 1, nx, 2), s(0, ny - 1)), 'shear'))
    for p in range(4):
        out.append(((s(p, nx - 2, 4), al), (s(p + 2, nx, 4), al), 'bend'))
        out.append(((al, s(p, ny - 2, 4)), (al, s(p + 2, ny, 4)), 'bend'))
    return out


def settle(X, rest, held, steps=420, iters=22, dt=1 / 60, damp=0.97, wind=None, shear=0.35, bend=0.06, rods=(), load=((0, .30), (.45, .04))):
    """X (nx, ny, 3) start, rest (nx, ny, 2) the flat cloth, held (nx, ny) bool. rods: (y, z, radius) round poles along x it may not enter.
    load: (share of the run, weight): the cloth's shape at rest does not depend on its weight, but a light one is not drawn out by the solver."""
    t_0 = time.time()
    key = hashlib.sha256(b''.join(np.ascontiguousarray(q).tobytes() for q in (X, rest, held, wind(X.astype(np.float64), 0) if wind else np.zeros(1), np.array([steps, iters, dt, damp, shear, bend, *np.ravel(rods), *np.ravel(load)])))
                         + inspect.getsource(settle).encode() + inspect.getsource(_colours).encode()).hexdigest()[:20]
    f = CACHE / f'drape-{key}.npy'
    if f.exists() and not os.environ.get('GD_NO_CACHE'):
        print('DRAPE from cache', f.name)
        return np.load(f)
    X = X.astype(np.float64).copy()
    nx, ny = X.shape[:2]
    w = np.where(held, 0.0, 1.0)[..., None]
    k = dict(thread=1.0, shear=shear, bend=bend)
    C = []
    for a, b, kind in _colours(nx, ny):
        L0 = np.linalg.norm(rest[b] - rest[a], axis=-1, keepdims=True)
        C.append((X[a], X[b], w[a], w[b], L0, k[kind] / np.maximum(w[a] + w[b], 1e-9)))          # views: moved in place
    P = X.copy()
    g = np.array([0, 0, -9.81]) * dt * dt
    for n in range(steps):
        q = next(v for s, v in reversed(load) if n >= s * steps)
        v = (X - P) * damp
        P[...] = X
        X += w * (v + g * q)
        if wind is not None:
            X += w * wind(X, n) * dt * dt * q
        for _ in range(iters):
            for A, B, wa, wb, L0, kk in C:
                d = B - A
                ln = np.sqrt((d * d).sum(-1, keepdims=True))
                d *= kk * (ln - L0) / np.maximum(ln, 1e-9)
                A += wa * d
                B -= wb * d
            for ry, rz, r in rods:
                dy, dz = X[..., 1] - ry, X[..., 2] - rz
                h = np.sqrt(dy * dy + dz * dz)
                k_ = np.where((h < r) & (w[..., 0] > 0), r / np.maximum(h, 1e-6), 1.0)
                X[..., 1], X[..., 2] = ry + dy * k_, rz + dz * k_
    st = np.linalg.norm(np.diff(X, axis=1), axis=-1).sum(1) / np.linalg.norm(np.diff(rest, axis=1), axis=-1).sum(1)
    sw = np.linalg.norm(np.diff(X, axis=0), axis=-1).sum(0) / np.linalg.norm(np.diff(rest, axis=0), axis=-1).sum(0)
    print(f'DRAPE {nx}x{ny}: length {st.min():.3f}-{st.max():.3f}, width {sw.min():.3f}-{sw.max():.3f} of the flat cloth, last step {np.abs(X - P).max() * 1000:.2f} mm, {time.time() - t_0:.0f} s')
    CACHE.mkdir(parents=True, exist_ok=True)
    np.save(f, X)
    return X


def _hermite(x, y, q):
    """Smooth curve through y (n, ..., 3) at the rising places x (n,), read at q (m,); beyond its ends it goes on straight."""
    g = np.gradient(y, x, axis=0)
    i = np.clip(np.searchsorted(x, q, side='right') - 1, 0, len(x) - 2)
    w = x[i + 1] - x[i]
    t = (q - x[i]) / w
    sh = (-1,) + (1,) * (y.ndim - 1)
    c = np.clip(t, 0, 1).reshape(sh)
    o = ((t - np.clip(t, 0, 1)) * w).reshape(sh)
    w = w.reshape(sh)
    return ((1 + 2 * c) * (1 - c) ** 2 * y[i] + c * (1 - c) ** 2 * w * g[i] + c * c * (3 - 2 * c) * y[i + 1] + c * c * (c - 1) * w * g[i + 1]
            + np.where(o < 0, g[i], g[i + 1]) * o)


def resample(X, rest, s, t):
    """The same hanging cloth on another grid: s (n,) places across the flat cloth, t (n, m) down it. Returns (points, flat cloth)."""
    s0 = rest[:, 0, 0]
    out = np.zeros(t.shape + (3,))
    for a in range(len(s)):
        i = int(np.clip(np.searchsorted(s0, s[a], side='right') - 1, 0, len(s0) - 2))
        k = np.arange(max(0, i - 1), min(len(s0), i + 3))                                         # the columns that shape it there
        out[a] = _hermite(s0[k], np.stack([_hermite(rest[c, :, 1], X[c], t[a]) for c in k]), s[a:a + 1])[0]
    return out, np.stack([np.repeat(s[:, None], t.shape[1], 1), t], -1)


def normals(X):
    n = np.cross(np.gradient(X, axis=1), np.gradient(X, axis=0))
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)


def border_dist(rest, open_last=False):
    """Metres from every point of the flat cloth to its nearest hem, and how far along the hem that is. open_last: the lower border is frayed,
    not hemmed."""
    q = np.concatenate([rest[:, 0], rest[-1, 1:], rest[-2::-1, -1], rest[0, -2:0:-1]])
    a, b = q, np.roll(q, -1, 0)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(b - a, axis=1))[:-1]])
    if open_last:
        nx, ny = rest.shape[:2]
        k = np.r_[0:nx + ny - 2, 2 * nx + ny - 3:len(q)]               # all but the lower border
        a, b, run = a[k], b[k], run[k]
    d = b - a
    p = rest.reshape(-1, 1, 2)
    t = np.clip(((p - a) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-12), 0, 1)
    e = np.sqrt((((p - a) - d * t[..., None]) ** 2).sum(-1))
    k = (np.arange(len(e)), e.argmin(1))
    return e[k].reshape(rest.shape[:2]), (run[k[1]] + t[k] * np.linalg.norm(d, axis=1)[k[1]]).reshape(rest.shape[:2])


def _part(i, j, split, mid):
    """Which island of its side a face lies on, from its highest column and row: 0 the slope, 1 and 2 the halves of what hangs below row split."""
    return 0 if j <= split else 1 if i <= mid else 2


def mesh(b, X, rest, tv=0.5, thick=0.0024, hem=0.0022, hem_w=0.022, at=(0.0, 0.0), dens=((1.0, 0.6), (1.0, 0.6)), split=None, mid=None, skip_last=False):
    """The cloth into buffer b (gd_parts.Buf): front (normals() side) and back, joined round the hem. GrainUV = metres in the flat cloth,
    'edge' = metres to the hem, 'cut' = metres along it, 'moss' = 1 on the back. at: where its islands lie among those of the other cloths;
    split, mid: the row and column where they are cut; dens: the share of the atlas' sharpness of (slope front, back), (what hangs, its back).
    skip_last: the lower hem stays open (something frayed goes there). Returns the ids of the front's and the back's points."""
    nx, ny = X.shape[:2]
    N = normals(X)
    e, run = border_dist(rest, skip_last)
    split, mid = ny if split is None else split, nx if mid is None else mid
    h = thick / 2 + hem / 2 * np.clip((hem_w - e) / 0.006, 0, 1)
    F = [[b.vert(X[i, j] + N[i, j] * h[i, j], tv, 0.0, float(e[i, j]), cut=float(run[i, j]), moss=0.0) for j in range(ny)] for i in range(nx)]
    K = [[b.vert(X[i, j] - N[i, j] * h[i, j], tv, 0.0, float(e[i, j]), cut=float(run[i, j]), moss=1.0) for j in range(ny)] for i in range(nx)]
    g = lambda i, j: (float(rest[i, j, 0]), float(rest[i, j, 1]))
    ax, ay = at
    for i in range(nx - 1):
        for j in range(ny - 1):
            c = ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))
            if np.linalg.norm(X[c[0]] - X[c[2]]) > np.linalg.norm(X[c[1]] - X[c[3]]):
                c = c[1:] + c[:1]
            r = _part(i + 1, j + 1, split, mid)
            sf, sb = dens[min(r, 1)]
            ox = ax + 20 * r
            for t in ((c[0], c[1], c[2]), (c[0], c[2], c[3])):                                    # both sides split along the same diagonal, or in a fold the back comes through the front
                b.face([F[p][q] for p, q in t], [g(*q) for q in t], buv=[(ox + g(*q)[0], ay - g(*q)[1]) for q in t], small=sf)
                t = t[::-1]
                b.face([K[p][q] for p, q in t], [g(*q) for q in t], buv=[(ox + 5 - g(*q)[0], ay - g(*q)[1]) for q in t], small=sb)
    rim = [(i, 0) for i in range(nx)] + [(nx - 1, j) for j in range(1, ny)]
    low = [(i, ny - 1) for i in range(nx - 2, -1, -1)]
    left = [(0, j) for j in range(ny - 2, -1, -1)]
    runs = [rim, [(nx - 1, ny - 1)] + low, [(0, ny - 1)] + left] if not skip_last else [rim, [(0, ny - 1)] + left]
    for n, run in enumerate(runs):
        s = 0.0
        for p, q in zip(run, run[1:]):
            ln = float(np.linalg.norm(rest[q] - rest[p]))
            u, y0 = s % 0.8, ay + 1.0 + 0.1 * (int(s / 0.8) + 6 * n)
            b.face((F[p[0]][p[1]], F[q[0]][q[1]], K[q[0]][q[1]], K[p[0]][p[1]]), [g(*p), g(*q), g(*q), g(*p)],
                   buv=[(ax + u, y0), (ax + u + ln, y0), (ax + u + ln, y0 + .005), (ax + u, y0 + .005)])
            s += ln
    return F, K


def lit_through(o, back):
    """Thin cloth lets the sun through: its back (back: one bool per face) is lit from the front, like the underside of a leaf, so the shadows
    that fall on it show there too. Custom normals, for the engine; Cycles paints such faces black."""
    me = o.data
    n = np.empty(len(me.loops) * 3, np.float32)
    me.corner_normals.foreach_get('vector', n)
    on = np.repeat(np.asarray(back, bool), [p.loop_total for p in me.polygons])
    me.normals_split_custom_set((-n.reshape(-1, 3) * on[:, None]).tolist())                       # (0, 0, 0): as it was


def coarser(m, name, cloths):
    """A lower level of detail of the finished, baked object m, which starts with sheets made by mesh(): fewer points of the same grid, both
    sides alike, so one cannot come through the other as it does when a decimator thins them apart. cloths: one dict per joined object, in
    their order: nx, ny, cols, rows (the ones kept), open_last (mesh's skip_last), split, mid, n (all its points: those after the sheet stay as they are), fray (how many
    of those are strips of 5 front points and 5 back ones). Lit through its back, as m is after it (lit_through)."""
    import bpy
    me = m.data
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    layer = me.uv_layers.active
    uv = np.empty(len(me.loops) * 2); layer.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    polys = [(tuple(p.vertices), p.loop_start) for p in me.polygons]
    V, F, T, B, at = [], [], [], [], 0
    lit = np.zeros(len(polys), bool)
    def put(p):
        V.append(p); return len(V) - 1
    for c in cloths:
        nx, ny = c['nx'], c['ny']
        part = lambda i, j: _part(i, j, c.get('split', ny), c.get('mid', nx))
        X = [co[at + k * nx * ny:at + (k + 1) * nx * ny].reshape(nx, ny, 3) for k in (0, 1)]
        assert np.linalg.norm(X[0] - X[1], axis=-1).max() < 0.02, 'these points are not a cloth'
        t = np.full((2, 3, nx * ny, 2), np.nan)
        for f, (vs, ls) in enumerate(polys):
            k = {(v - at) // (nx * ny) for v in vs}
            if k == {0} or k == {1}:                             # a face of the front or of the back
                lit[f] = k == {1}
                q = [(v - at) % (nx * ny) for v in vs]
                t[min(k), part(max(p // ny for p in q), max(p % ny for p in q)), q] = uv[ls:ls + len(vs)]
            elif min(vs) >= at + 2 * nx * ny and max(vs) < at + c['n']:
                v = min(vs) - at - 2 * nx * ny
                lit[f] = v < c.get('fray', 0) and v // 5 % 2 == 1
                F.append(tuple(put(co[v]) for v in vs)); T += [uv[ls + i] for i in range(len(vs))]; B.append(lit[f])
        t = t.reshape(2, 3, nx, ny, 2)
        cs, rs = c['cols'], c['rows']
        ids = [{(i, j): put(X[k][i, j]) for i in cs for j in rs} for k in (0, 1)]
        mid = (X[0] + X[1]) / 2
        for i, i2 in zip(cs, cs[1:]):
            for j, j2 in zip(rs, rs[1:]):
                q, r = ((i, j), (i, j2), (i2, j2), (i2, j)), part(i2, j2)
                assert part(i + 1, j + 1) == r, 'the islands are cut at a row and a column that every level keeps'
                if np.linalg.norm(mid[q[0]] - mid[q[2]]) > np.linalg.norm(mid[q[1]] - mid[q[3]]):
                    q = q[1:] + q[:1]
                for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                    for k in (0, 1):
                        w = tri[::-1] if k else tri
                        F.append(tuple(ids[k][p] for p in w)); T += [t[k, r][p] for p in w]; B.append(k == 1)
        runs = [[(i, 0) for i in cs] + [(nx - 1, j) for j in rs[1:]], [(0, j) for j in rs[::-1]]] + ([] if c['open_last'] else [[(i, ny - 1) for i in cs[::-1]]])
        for run in runs:                                         # the hem's own points, so it does not bend the light on the cloth
            a = [(put(X[0][p]), put(X[1][p])) for p in run]
            for (f0, k0), (f1, k1), p, q in zip(a, a[1:], run, run[1:]):
                o = t[0, part(max(p[0], q[0]), max(p[1], q[1]))]
                inw = lambda p: o[p] * .6 + o[min(max(p[0], 1), nx - 2), min(max(p[1], 1), ny - 2)] * .4
                F.append((f0, f1, k1, k0)); T += [o[p], o[q], inw(q), inw(p)]; B.append(False)
        at += c['n']
    assert at == len(co), (at, len(co))
    assert not np.isnan(np.array(T)).any()
    x = bpy.data.meshes.new(name)
    x.from_pydata([tuple(p) for p in V], [], F)
    x.uv_layers.new(name=layer.name).data.foreach_set('uv', np.array(T, np.float32).ravel())
    x.polygons.foreach_set('use_smooth', [True] * len(F))
    for q in me.materials:
        x.materials.append(q)
    x.update()
    o = bpy.data.objects.new(name, x)
    bpy.context.scene.collection.objects.link(o)
    lit_through(o, B)
    return o, lit
