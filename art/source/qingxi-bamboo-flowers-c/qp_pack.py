"""UV packer for atlases with a few big strips and thousands of crumbs. Blender's own packer left 60 % of such a sheet empty.

Every island is drawn as a mask of texels and dropped into the first free place from the bottom, largest first, turned by
0 or 90 degrees (never at a slant: strips stay square on the texel grid). Rows of the sheet are Python integers of `size`
bits, so one row is tested for all x at once. The common scale is the largest one at which everything fits.
"""
import math

import numpy as np


def _mask(tris, gap):
    """tris: (n, 3, 2) in texels from the island's corner. Rows of (first, length) runs, covering every touched texel and a
    rim that keeps `gap` texels between neighbours (half of it on either side)."""
    pad = gap / 2 + 0.5
    w, h = (np.ceil(tris.reshape(-1, 2).max(0) + 2 * pad)).astype(int)
    w, h = max(w, 1), max(h, 1)
    m = np.zeros((h, w), bool)
    T = tris + pad
    for t in T:
        a, b, c = t
        x0, y0 = np.maximum(np.floor(t.min(0) - pad), 0).astype(int)
        x1, y1 = np.minimum(np.ceil(t.max(0) + pad), (w, h)).astype(int)
        if x1 <= x0 or y1 <= y0:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        s = 1.0 if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) >= 0 else -1.0
        ok = np.ones(X.shape, bool)
        for p, q in ((a, b), (b, c), (c, a)):
            d = q - p
            l = math.hypot(*d)
            if l > 1e-9:
                ok &= s * (d[0] * (Y - p[1]) - d[1] * (X - p[0])) >= -pad * l
        m[y0:y1, x0:x1] |= ok
    return m


def _runs(m):
    out = []
    for row in m:
        d = np.flatnonzero(np.diff(np.concatenate([[0], row.astype(np.int8), [0]])))
        out.append([(int(a), int(b - a)) for a, b in zip(d[::2], d[1::2])])
    return out


def _smear(o, n):
    """OR of o >> 0 ... o >> (n - 1)."""
    k = 1
    while 2 * k <= n:
        o |= o >> k
        k *= 2
    return o | (o >> (n - k)) if n > k else o


def _find(occ, runs, w, size, y0, step):
    h = len(runs)
    room = (1 << (size - w + 1)) - 1
    order = sorted(range(h), key=lambda r: -sum(l for _, l in runs[r]))   # widest rows rule a place out soonest
    lead = order[:1] + [0, h - 1, h // 2]
    order = lead + [r for r in range(0, h, 7)] + list(range(h))
    seen, q = set(), []
    for r in order:
        if r not in seen:
            seen.add(r); q.append(r)
    for y in range(y0, size - h + 1, step):
        free = room
        for r in q:
            o = occ[y + r]
            if o:
                for a, l in runs[r]:
                    free &= ~(_smear(o, l) >> a)
                if not free:
                    break
        if free:
            return y, (free & -free).bit_length() - 1
    return None


def _try(shapes, scale, size, gap):
    occ = [0] * size
    items = []
    for i, tris in enumerate(shapes):
        m = _mask(tris * scale, gap)
        if max(m.shape) > size:
            return None
        items.append((i, m))
    items.sort(key=lambda t: (-max(t[1].shape) if t[1].sum() > 2500 else 0, -t[1].sum()))
    place, floor = {}, {}
    used = 0
    for i, m in items:
        best = None
        for rot in ((0, 1) if m.shape[0] != m.shape[1] else (0,)):
            mm = m if not rot else m.T[:, ::-1]   # (x, y) -> (h - y, x)
            h, w = mm.shape
            key = (h, w)
            y0 = max([v for (a, b), v in floor.items() if a <= h and b <= w], default=0) if m.sum() < 400 else 0
            ru = _runs(mm)
            p = _find(occ, ru, w, size, y0, 1 if h < 200 else 3)
            if p and (best is None or (p[0] + h, p[1]) < best[0]):
                best = ((p[0] + h, p[1]), rot, p, ru, key)
        if best is None:
            return None
        _, rot, (y, x), ru, key = best
        if m.sum() < 400 and all(l == [(0, key[1])] for l in ru):   # nothing as large as this full rectangle fits lower down
            floor[key] = max(floor.get(key, 0), y)
        for r, row in enumerate(ru):
            for a, l in row:
                occ[y + r] |= ((1 << l) - 1) << (a + x)
        place[i] = (rot, x, y, m.shape[0])
        used += int(m.sum())
    return place


def pack(shapes, size=2048, gap=2.0, best=0.92, steps=7):
    """shapes: per island an (n, 3, 2) array of triangles in any common unit. Returns scale and per island (rot, x, y, h);
    use put() to move points."""
    shapes = [s - s.reshape(-1, 2).min(0) for s in shapes]
    area = sum(float(np.abs((s[:, 1, 0] - s[:, 0, 0]) * (s[:, 2, 1] - s[:, 0, 1]) - (s[:, 1, 1] - s[:, 0, 1]) * (s[:, 2, 0] - s[:, 0, 0])).sum()) / 2 for s in shapes)
    hi = size * math.sqrt(best / area)
    long = max(float(s.reshape(-1, 2).max()) for s in shapes)
    hi = min(hi, (size - gap - 2) / long)
    lo, got = None, None
    k = hi
    for n in range(steps + 12):
        p = _try(shapes, k, size, gap)
        print(f'QP_PACK scale {k:.1f} fill {area * k * k / size / size:.3f} {"fits" if p else "too big"}', flush=True)
        if p:
            lo, got = k, p
            if k == hi or n >= steps:
                break
        else:
            hi = k
        k = (lo + hi) / 2 if lo else k * 0.93
        if lo and hi / lo < 1.008:
            break
    assert got, 'islands do not fit'
    return lo, got


def put(uv, corner, scale, place, size, gap=2.0):
    """uv: points of one island in the units given to pack(), corner: their minimum. Result in 0-1."""
    rot, x, y, h = place
    p = (uv - corner) * scale + gap / 2 + 0.5
    if rot:
        p = np.stack([h - p[:, 1], p[:, 0]], 1)
    return (p + (x, y)) / size
