"""Shared by the rooms QN05 (grocery), QN06 and QN07 (empty house), fifth round (2027-01): parts, materials and the exporter.

  blender -b --factory-startup -P art/source/qingxi-interiors-c/qn5_kit.py -- export <module> <item> [item ...]
  blender -b --factory-startup -P art/source/qingxi-interiors-c/qn5_kit.py -- view <module> <item> <out dir> [clay|mat|file] [LOD0|LOD1|LOD2]

Built on the parts and materials of the official-road set (art/source/a2-official-road-c: gd_parts, gd_mats, gd30, gd_export), which carry the same
mesh data everywhere: UV GrainUV (metres, u along the piece), UV CapUV (end grain), UV BakeUV (the atlas), POINT attributes tv (shade of the
piece), wear, edge, cut (a culm's nodes), moss.

A module's ITEMS = {item: build function}; the function returns a dict:
  name_zh, note, origin, reference
  groups     {group: [objects]}       one material M_<asset>_<group> and one baked atlas each;  atlas {group: px}, 2048 unless given
  tiled      {group: dict(level=f(k) -> [objects of LODk], px=..., slots=[grain kinds])}   heaps of grain: their atlas is put together from
             qn5_grain's squares, every cell of the heap's grid takes the square's cell it stands on, so nothing repeats outside 0-1
  lod_make, lod_ratio, sharpen, sharpen_normal, ao_floor, ao_lift, ao_distance, copies as in gd_export
  boxes      [(lo, hi)] collision, or None: it blocks nobody's way
  hung       True: nothing stands under it (its AO is baked without a floor)
"""
from math import sin, cos, pi, sqrt, atan2, hypot, radians
from pathlib import Path
import importlib
import json
import os
import random
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Quaternion, noise

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / 'docs/standards/material-kit', HERE.parent / 'a2-official-road-c', HERE):
    if str(p) in sys.path:
        sys.path.remove(str(p))
    sys.path.insert(0, str(p))
import qn_furn as F                  # noqa: E402
import qn_scan as S                  # noqa: E402
import qn_gpu                        # noqa: E402
import build_qn02d_common as C       # noqa: E402
import gd_mats as G                  # noqa: E402
import gd_parts as P                 # noqa: E402
import gd30 as T                     # noqa: E402
import gd_export as X                # noqa: E402
import qn5_mend                      # noqa: E402

V = Vector
SET = 'qingxi-interiors-c'
CACHE = ROOT.parent / 'tooling' / 'bake-cache' / 'qn5'
GRAIN = CACHE / 'grain'


# ------------------------------------------------------------------ parts
def rot(o, ang=0.0, at=(0, 0, 0), axis='Z', pivot=(0, 0, 0)):
    """Turn a finished part about the pivot, then move it."""
    o.data.transform(Matrix.Translation(V(at)) @ Matrix.Translation(V(pivot)) @ Matrix.Rotation(ang, 4, axis) @ Matrix.Translation(-V(pivot)))
    return o


def clone(o, m, name=None, share=True):
    """The same part somewhere else (m: Matrix), sharing its atlas space."""
    d = bpy.data.objects.new(name or o.name + '_c', o.data.copy())
    d.data.transform(m)
    bpy.context.scene.collection.objects.link(d)
    for k in o.keys():
        d[k] = o[k]
    if share:
        d['uv_master'] = o.get('uv_master') or o.name
    return d


def culm(b, p0, p1, r0, r1=None, seed=1, N=10, gap=0.24, tv=0.5, bow=0.0, caps=(True, True), bury=(0.0, 0.0), ref=(0, 1, 0.01), sag=(0, 0, 0)):
    """A bamboo pole from p0 to p1 with its nodes; bow: how far its middle bends out (m). Each internode is its own strip of the atlas."""
    p0, p1, r1 = V(p0), V(p1), r0 if r1 is None else r1
    rng = random.Random(seed)
    ax = (p1 - p0).normalized()
    s = ax.cross(V(ref)).normalized()
    w = s.cross(ax).normalized()
    a_ = rng.uniform(0, 2 * pi)
    ln = (p1 - p0).length
    sag = V(sag)
    at = lambda t: p0.lerp(p1, t) + sag * (4 * t * (1 - t)) + (s * cos(a_) + w * sin(a_)) * (bow * 4 * t * (1 - t) + 0.0012 * sin(9 * t + seed))
    rr = lambda t: r0 + (r1 - r0) * t
    cut, t = [0.0], rng.uniform(.25, .9) * gap / ln
    while t < 1 - .12 * gap / ln:
        cut.append(t); t += gap / ln * rng.uniform(.86, 1.14)
    cut.append(1.0)
    first = last = None
    u = rng.uniform(0, 3)
    dl = min(0.011, r0 * .42) / ln
    for k, (a, c) in enumerate(zip(cut, cut[1:])):
        sh = tv + rng.uniform(-.10, .10)
        hi = lambda e, end: (1.0, .25) if end else (1.085, 1.0)
        (ka, na), (kc, nc) = hi(a, k == 0), hi(c, k == len(cut) - 2)
        mid = [(a + (c - a) * f, .985, 0.0) for f in ((.34, .68) if (c - a) * ln > .09 else (.5,))]
        st = [(a, ka, na), (min(a + dl, (a + c) / 2 - 1e-4), .982, .10)] + mid + [(max(c - dl, (a + c) / 2 + 1e-4), 1.0, .30), (c, kc, nc)]
        rings = []
        for t, kr, nd in st:
            c_, r = at(t), rr(t) * kr
            rings.append((t * ln, [b.vert(c_ + (w * cos(e) + s * sin(e)) * r, sh, cut=nd) for e in (2 * pi * (j + .5) / N for j in range(N))]))
        for (l0, q0), (l1, q1) in zip(rings, rings[1:]):
            for j in range(N):
                j2 = (j + 1) % N
                y0, y1 = (2 * pi * rr((a + c) / 2) * x / N for x in (j, j + 1))
                g = [(u + l0, y0), (u + l0, y1), (u + l1, y1), (u + l1, y0)]
                b.face((q0[j], q0[j2], q1[j2], q1[j]), g, buv=[(x - u - a * ln, y + 3.0 * k) for x, y in g])
        first = first or rings[0][1]
        last = rings[-1][1]
    for ring, sg, on in ((first, 1, caps[0]), (last, -1, caps[1])):
        if not on:
            continue
        pts = [V(b.v[i]) for i in ring]
        c = sum(pts, V()) / N
        ids = [b.vert(p, tv, cut=.3) for p in pts]
        r = (pts[0] - c).length
        inn = [b.vert(c + (p - c) * .74 + ax * sg * r * .05, tv * .8, cut=.5) for p in pts]
        m = b.vert(c + ax * sg * r * .5, .2, cut=.95)                                       # the hollow
        for j in range(N):
            j2 = (j + 1) % N
            for f in ((ids[j], ids[j2], inn[j2], inn[j]), (inn[j], inn[j2], m)):
                f = f if sg < 0 else f[::-1]
                h = [(V(b.v[i]) - c) for i in f]
                b.face(f, smooth=False, buv=[(q.dot(s) + 20 * (sg + 1), q.dot(w)) for q in h], small=.7)
    return at


def slat(b, p0, p1, up, w, t, seed=1, tv=0.5, sag=0.0, n=6, twist=0.0, ends=True):
    """A split-bamboo slat from p0 to p1: low round back towards `up`, flat below, a little crooked."""
    p0, p1, up = V(p0), V(p1), V(up).normalized()
    ax = (p1 - p0).normalized()
    sd = ax.cross(up).normalized()
    rng = random.Random(seed)
    ln, u0, v0 = (p1 - p0).length, rng.uniform(0, 3), rng.uniform(0, 1)
    f0 = rng.uniform(0, 6)
    prof = [(-.5, 0.0), (-.43, .62), (0.0, 1.0), (.43, .62), (.5, 0.0)]
    rings = []
    for i in range(n + 1):
        k = i / n
        c = p0.lerp(p1, k) - up * sag * 4 * k * (1 - k) + sd * .0016 * sin(f0 + 5 * k) + up * .0007 * sin(f0 * 2 + 7 * k)
        tw = twist * sin(f0 + 3 * k)
        wk = w * (1 + .035 * sin(f0 + 11 * k))
        rings.append([b.vert(c + (sd * cos(tw) + up * sin(tw)) * x * wk + up * y * t, tv, cut=0.0) for x, y in prof])
    wd = [0, t * .7, t * .7 + w * .44, t * .7 + w * .88, t * 1.4 + w * .88]
    for i in range(n):
        g0, g1 = ln * i / n, ln * (i + 1) / n
        for j in range(4):
            g = [(u0 + g0, v0 + wd[j]), (u0 + g1, v0 + wd[j]), (u0 + g1, v0 + wd[j + 1]), (u0 + g0, v0 + wd[j + 1])]
            b.face((rings[i][j], rings[i + 1][j], rings[i + 1][j + 1], rings[i][j + 1]), g, buv=[(x - u0, y - v0) for x, y in g])
        g = [(u0 + g0, v0 + .4), (u0 + g0, v0 + .4 + w), (u0 + g1, v0 + .4 + w), (u0 + g1, v0 + .4)]
        b.face((rings[i][0], rings[i][4], rings[i + 1][4], rings[i + 1][0]), g, buv=[(x - u0, y - v0) for x, y in g], small=.5)
    if ends:
        for r, sg in ((rings[0], 1), (rings[-1], -1)):
            ids = [b.vert(b.v[i], tv * .8, cut=.3) for i in r]
            f = ids if sg > 0 else ids[::-1]
            b.face(f, smooth=False, buv=[((V(b.v[i]) - p0).dot(sd) + 30, (V(b.v[i]) - p0).dot(up) % 1.0) for i in f])


def grid(b, fn, nu, nv, guv, buv, tv=0.5, flip=False, close=False, small=1.0, wear=None, at=None):
    """A sheet of nu x nv quads: fn(i, j) -> point; guv(i, j), buv(i, j) -> uv of that corner. close: column nu is column 0 again."""
    ids = [[b.vert(fn(i, j), tv, wear(i, j) if wear else 0.0, **(at(i, j) if at else {})) for j in range(nv + 1)] for i in range(nu if close else nu + 1)]
    for i in range(nu):
        for j in range(nv):
            q = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            f = [ids[p % nu if close else p][r] for p, r in q]
            g, h = [guv(*c) for c in q], [buv(*c) for c in q]
            b.face(f[::-1] if flip else f, g[::-1] if flip else g, buv=h[::-1] if flip else h, small=small)
    return ids


def spline(prof, n):
    """n + 1 points evenly along a Catmull-Rom curve through (r, z)."""
    p = P.smooth_line([V((r, z, 0)) for r, z in prof], 8)
    l = [0.0]
    for a, c in zip(p, p[1:]):
        l.append(l[-1] + (c - a).length)
    out = []
    for k in range(n + 1):
        d, i = l[-1] * k / n, 0
        while i < len(l) - 2 and l[i + 1] < d:
            i += 1
        q = p[i].lerp(p[i + 1], (d - l[i]) / max(1e-9, l[i + 1] - l[i]))
        out.append((q.x, q.y))
    return out, l[-1]


def turned(b, prof, seg, rows, cell=None, warp=None, inside=False, tv=0.5, small=1.0, off=0.0, seam=pi / 2, center=(0, 0), raw=False, wear=None):
    """A wall turned round the vertical through center. prof [(r, z)] from below up. GrainUV: metres, u round at the widest place and v up; or, with
    cell = (cells round, cells up), counted in weave cells. warp(angle, r, z) -> (r, z) makes it uneven."""
    pts, ln = (prof, sum(hypot(c[0] - a[0], c[1] - a[1]) for a, c in zip(prof, prof[1:]))) if raw else spline(prof, rows)
    rows = len(pts) - 1
    rm = max(r for r, _ in pts)
    l = [0.0]
    for a, c in zip(pts, pts[1:]):
        l.append(l[-1] + hypot(c[0] - a[0], c[1] - a[1]))

    def fn(i, j):
        a = seam + 2 * pi * i / seg
        r, z = pts[j]
        if off:
            d = V((pts[min(j + 1, rows)][0] - pts[max(j - 1, 0)][0], pts[min(j + 1, rows)][1] - pts[max(j - 1, 0)][1])).normalized()
            r, z = r + d.y * off, z - d.x * off
        if warp:
            r, z = warp(a, r, z)
        return V((center[0] + r * cos(a), center[1] + r * sin(a), z))
    gu = (lambda i, j: (cell[0] * i / seg, cell[1] * l[j] / l[-1])) if cell else (lambda i, j: (2 * pi * rm * i / seg, l[j]))
    return grid(b, fn, seg, rows, gu, lambda i, j: (2 * pi * rm * (i - seg / 2) / seg * .96, l[j]), tv, flip=inside, close=True, small=small, wear=(lambda i, j: wear(*pts[j])) if wear else None)


def disc(b, r, z, seg, cells, up=True, center=(0, 0), warp=None, tv=0.5, small=1.0, rings=1, seam=pi / 2, dz=None):
    """A round floor. cells: weave cells (or metres) per metre."""
    def q(k, i):
        a, rr = seam + 2 * pi * i / seg, r * k / rings
        rr, zz = warp(a, rr, z) if warp and k == rings else (rr, z + (dz(rr) if dz else 0.0))
        return V((center[0] + rr * cos(a), center[1] + rr * sin(a), zz))
    c = b.vert((*center, z + (dz(0) if dz else 0.0)), tv)
    ids = [[b.vert(q(k, i), tv) for i in range(seg)] for k in range(1, rings + 1)]
    g = lambda i: ((b.v[i][0] - center[0]) * cells, (b.v[i][1] - center[1]) * cells)
    m = lambda i: (b.v[i][0] - center[0], b.v[i][1] - center[1])
    for i in range(seg):
        i2 = (i + 1) % seg
        for f in [(c, ids[0][i], ids[0][i2])] + [(ids[k][i], ids[k + 1][i], ids[k + 1][i2], ids[k][i2]) for k in range(rings - 1)]:
            f = f if up else f[::-1]
            b.face(f, [g(j) for j in f], buv=[m(j) for j in f], small=small)
    return ids


def ring(b, fn, n, rz, ro, tv=0.5, u0=0.0, seed=1, sides=7):
    """A hoop: fn(angle) -> (point, outward). rz half its height, ro half its thickness."""
    pts = [fn(2 * pi * k / n) for k in range(n)]
    w = pi * (rz + ro) / sides
    prev = first = None
    u = u0
    for i in range(n + 1):
        p, o = V(pts[i % n][0]), V(pts[i % n][1]).normalized()
        t = (V(pts[(i + 1) % n][0]) - V(pts[i - 1][0] if i < n else pts[n - 1][0])).normalized()
        s = o.cross(t).normalized()
        if i:
            u += (p - V(pts[i - 1][0])).length
        k_ = 1 + .10 * noise.noise(V((i * .55, seed, .3)))
        rg = first if i == n else [b.vert(p + s * rz * k_ * cos(2 * pi * k / sides) + o * ro * k_ * sin(2 * pi * k / sides) * (1.0 if sin(2 * pi * k / sides) > 0 else .6), tv) for k in range(sides)]
        first = first or rg
        if prev:
            for k in range(sides):
                g = [(prev[1], k * w), (u, k * w), (u, (k + 1) * w), (prev[1], (k + 1) * w)]
                kk = int((prev[1] - u0) / .8)
                b.face((prev[0][k], rg[k], rg[(k + 1) % sides], prev[0][(k + 1) % sides]), g, buv=[(x - u0 - .8 * kk, y + 1.0 * kk) for x, y in g])
        prev = (rg, u)


def strap(b, pts, out, w, t, tv=0.5, u0=0.0, close=False):
    """A flat strip of cane, leather or straw laid along pts; out: the way it faces at every point. Its back is open: it lies on something."""
    n = len(pts)
    u, prev, first = u0, None, None
    W = w if isinstance(w, (list, tuple)) else [w] * n
    for i in range(n + 1 if close else n):
        p = V(pts[i % n])
        d = (V(pts[(i + 1) % n]) - V(pts[(i - 1) % n])) if close else (V(pts[min(i + 1, n - 1)]) - V(pts[max(i - 1, 0)]))
        o = V(out[i % n]).normalized()
        s = d.normalized().cross(o).normalized() * W[i % n] / 2
        if i:
            u += (p - V(pts[(i - 1) % n])).length
        rg = first if close and i == n else [b.vert(p - s, tv), b.vert(p - s * .6 + o * t, tv), b.vert(p + s * .6 + o * t, tv), b.vert(p + s, tv)]
        first = first or rg
        if prev:
            for k in range(3):
                q0, q1 = ((0, .22, .78, 1)[k] * W[i % n], (0, .22, .78, 1)[k + 1] * W[i % n])
                g = [(prev[1], q0), (prev[1], q1), (u, q1), (u, q0)]
                b.face((prev[0][k], prev[0][k + 1], rg[k + 1], rg[k]), g, buv=[(x - u0, y) for x, y in g])
        prev = (rg, u)


def rope(b, pts, r=.005, sides=6, tv=0.5, u0=0.0, caps=False, close=False):
    return P.tube(b, pts, r, sides, tv, u0, close=True) if close else P.rope(b, pts, r, sides, tv, u0, caps)


def reed(b, pts, r, tv=.5, sides=3, roll=0.0, u0=0.0):
    """A bristle or twig: pts, r(0..1); roll keeps neighbours in a bundle from lying face in face."""
    n, prev, L = len(pts), None, 0.0
    for i, p in enumerate(pts):
        d = (V(pts[min(i + 1, n - 1)]) - V(pts[max(i - 1, 0)])).normalized()
        s = d.cross(V((0, 0, 1)) if abs(d.z) < .9 else V((1, 0, 0))).normalized(); u = d.cross(s)
        L += (V(p) - V(pts[i - 1])).length if i else 0
        q = r(i / (n - 1))
        rg = [b.vert(V(p) + (s * cos(roll + 2 * pi * k / sides) + u * sin(roll + 2 * pi * k / sides)) * q, tv) for k in range(sides)]
        if prev:
            for k in range(sides):
                w = .0022
                g = [(k * w + u0, prev[1]), (k * w + w + u0, prev[1]), (k * w + w + u0, L), (k * w + u0, L)]
                b.face((prev[0][k], prev[0][(k + 1) % sides], rg[(k + 1) % sides], rg[k]), g, buv=[(x - u0, y) for x, y in g])
        prev = (rg, L)


def cross(b, c, a, e, n, ra, post, dn, seed, turns=2, r=.0048, tails=True):
    """gd30.cross_lash with fewer faces: a (radius ra) in front (+n) of the post along e, dn behind, tied with an X."""
    a, e, n = V(a).normalized(), V(e).normalized(), V(n).normalized()
    for k, sg in enumerate((1, -1)):
        u = (a + e * sg).normalized()
        da, de = (sqrt(max(0.0, 1 - u.dot(q) ** 2)) for q in (a, e))
        pts = T.section('rod', ra, da) + T.section('rod', post, de, -dn)
        for t in range(turns):
            T.loop(b, c, u, n, pts, r, (t - (turns - 1) / 2) * r * 2.04, k * r * 1.7, seed + 7 * k + t, step=.021)
    if tails:
        f = V(c) + n * (ra + r * 3.2) - V((0, 0, .010))
        T.knot(b, f, n, seed)
        T.ends(b, f, n, seed)


def timber(*a, **k):
    return P.timber(*a, **k)


def done(b, name, mat, sharp=35):
    return P.outward(b.obj(name, mat, sharp))


def buf():
    return P.Buf()


# ------------------------------------------------------------------ heaps of grain
SLOT, PAD = 640, 20                                      # px of one square in the atlas, and how far it runs on round its edge
TILE = {'rice': .100, 'soy': .222, 'red': .184, 'mung': .152,        # a little larger than life, or nobody sees at a counter's distance what they are
         'millet': .120, 'salt': .100}


def sheet_px(px):
    return px if px & (px - 1) == 0 else 1 << px.bit_length() - 1


def grain_atlas(kinds, px, out, prefix):
    """Albedo / Normal / ORM / MaskURP of the squares, side by side."""
    n = px // SLOT
    assert len(kinds) <= n * n, (kinds, px)
    im = {k: np.zeros((px, px, 3), np.float32) + v for k, v in (('Albedo', .4), ('Normal', (.5, .5, 1.0)), ('ORM', (1, .6, 0)))}
    for i, kd in enumerate(kinds):
        for k in im:
            a = np.load(GRAIN / f'{kd}_{k}.npy').astype(np.float32) / 255
            assert a.shape[0] == SLOT - 2 * PAD, a.shape
            a = np.pad(a, ((PAD, PAD), (PAD, PAD), (0, 0)), 'wrap')
            x, y = (i % n) * SLOT, (i // n) * SLOT
            im[k][y:y + SLOT, x:x + SLOT] = a
    o = im['ORM']
    im['MaskURP'] = np.stack([o[..., 2], o[..., 0], np.zeros_like(o[..., 0]), 1 - o[..., 1]], -1)
    out.mkdir(parents=True, exist_ok=True)
    tex = {}
    for k, a in im.items():
        a = a[::-1]                                                                          # Blender counts rows from below
        if a.shape[2] == 3:
            a = np.concatenate([a, np.ones_like(a[..., :1])], -1)
        i = bpy.data.images.new(f'{prefix}_{k}', px, px, alpha=True)
        i.colorspace_settings.name = 'Non-Color'; i.alpha_mode = 'CHANNEL_PACKED'
        i.pixels.foreach_set(np.clip(a, 0, 1).astype(np.float32).ravel())
        if sheet_px(px) != px:                                                               # two squares side by side make 1280 px: saved as 1024, engines want a power of two
            i.scale(sheet_px(px), sheet_px(px))
        tex[k] = out / f'{prefix}_{k}.png'
        i.filepath_raw = str(tex[k]); i.file_format = 'PNG'; i.save()
        bpy.data.images.remove(i)
    return tex


def clip_poly(poly, a, c):
    """The part of poly left of the line a -> c."""
    out = []
    s = lambda p: (c[0] - a[0]) * (p[1] - a[1]) - (c[1] - a[1]) * (p[0] - a[0])
    for p, q in zip(poly, poly[1:] + poly[:1]):
        sp, sq = s(p), s(q)
        if sp >= 0:
            out.append(p)
        if (sp > 0) != (sq > 0) and abs(sp - sq) > 1e-12:
            t = sp / (sp - sq)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def heap(name, kind, slot, n_slots, outline, height, cells=8, px=2048, shift=(0.0, 0.0)):
    """Grain lying inside a convex outline [(x, y)] counter-clockwise, height(x, y) -> z. slot: which square of the atlas."""
    n, T_ = px // SLOT, TILE[kind]
    st = T_ / cells
    k_ = (SLOT - 2 * PAD) / px
    ox, oy = (slot % n) * SLOT / px + PAD / px, 1 - (slot // n + 1) * SLOT / px + PAD / px
    xs, ys = [p[0] for p in outline], [p[1] for p in outline]
    vs, fs, us, ids = [], [], [], {}
    i0, i1 = int(np.floor((min(xs) - shift[0]) / st)), int(np.ceil((max(xs) - shift[0]) / st))
    j0, j1 = int(np.floor((min(ys) - shift[1]) / st)), int(np.ceil((max(ys) - shift[1]) / st))
    ed = list(zip(outline, outline[1:] + outline[:1]))
    for i in range(i0, i1):
        for j in range(j0, j1):
            x, y = shift[0] + i * st, shift[1] + j * st
            q = [(x, y), (x + st, y), (x + st, y + st), (x, y + st)]
            for a, c in ed:
                q = clip_poly(q, a, c)
                if len(q) < 3:
                    break
            if len(q) < 3:
                continue
            f, t = [], []
            tx, ty = shift[0] + (i // cells) * T_, shift[1] + (j // cells) * T_
            for p in q:
                c = (round(p[0], 5), round(p[1], 5))
                if c not in ids:
                    ids[c] = len(vs); vs.append((p[0], p[1], height(p[0], p[1])))
                if f and ids[c] == f[-1]:
                    continue
                f.append(ids[c]); t.append((ox + (p[0] - tx) / T_ * k_, oy + (p[1] - ty) / T_ * k_))
            if len(f) > 1 and f[0] == f[-1]:
                f.pop(); t.pop()
            if len(f) < 3 or abs(sum(vs[a][0] * vs[c][1] - vs[c][0] * vs[a][1] for a, c in zip(f, f[1:] + f[:1]))) < 2e-7:
                continue
            fs.append(f); us += t
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    me.uv_layers.new(name='BakeUV').data.foreach_set('uv', np.array(us, np.float32).ravel())
    me.polygons.foreach_set('use_smooth', [True] * len(fs))
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


MADE = {'rice': .100, 'soy': .190, 'red': .150, 'mung': .130, 'millet': .120, 'salt': .100}        # the side of the square qn5_grain lays (m)
SIZE = {'rice': (.0062, .0023, .0020), 'soy': (.0098, .0086, .0082), 'red': (.0093, .0067, .0066), 'mung': (.0063, .0049, .0048), 'millet': (.0023, .0021, .0021), 'salt': (.0042, .0036, .0034)}


def loose(name, kind, slot, places, px=2048, seed=1, rows=3, seg=6, k=1.0):
    """Single grains lying on top or spilled: places [(x, y, z)], all the same size. Each wears the picture of one that lies free in the square."""
    n, T_ = px // SLOT, TILE[kind]
    k_ = (SLOT - 2 * PAD) / px
    ox, oy = (slot % n) * SLOT / px + PAD / px, 1 - (slot // n + 1) * SLOT / px + PAD / px
    gk = T_ / MADE[kind]
    free = [(x * gk, y * gk, t) for x, y, t in json.loads((GRAIN / 'free.json').read_text())[kind]]
    rng = random.Random(seed)
    a, w, h = (q / 2 * k for q in SIZE[kind])
    vs, fs, us = [], [], []
    for x, y, z in places:
        t, m = rng.uniform(0, 2 * pi), rng.choice(free)
        R = Matrix.Rotation(t, 3, 'Z') @ Matrix.Rotation(rng.uniform(-.25, .25), 3, 'X') @ Matrix.Rotation(rng.uniform(-.2, .2), 3, 'Y')
        base = len(vs)
        pts = [(0, 0, 1.0)] + [(sin(pi * r / (rows + 1)) * cos(2 * pi * (s + .5 * (r % 2)) / seg), sin(pi * r / (rows + 1)) * sin(2 * pi * (s + .5 * (r % 2)) / seg), cos(pi * r / (rows + 1))) for r in range(1, rows + 1) for s in range(seg)] + [(0, 0, -1.0)]
        loc = [(p[0] * a, p[1] * w, p[2] * h) for p in pts]
        vs += [tuple(V((x, y, z)) + R @ V(p)) for p in loc]
        ca, sa = cos(m[2]), sin(m[2])
        uv = []
        for p in pts:
            r_ = hypot(p[0], p[1])
            f = .74 if p[2] >= -.01 else .74 - .5 * -p[2]
            q = (p[0] * a / k * f, p[1] * w / k * f)
            uv.append((ox + (m[0] + q[0] * ca - q[1] * sa) / T_ * k_, oy + (m[1] + q[0] * sa + q[1] * ca) / T_ * k_))
        I = lambda r, s: base + 1 + (r - 1) * seg + s % seg
        for s in range(seg):
            fs.append((base, I(1, s), I(1, s + 1)))
            fs.append((base + len(pts) - 1, I(rows, s + 1), I(rows, s)))
            for r in range(1, rows):
                if r % 2:
                    fs += [(I(r, s), I(r + 1, s), I(r, s + 1)), (I(r + 1, s), I(r + 1, s + 1), I(r, s + 1))]
                else:
                    fs += [(I(r, s), I(r + 1, s), I(r + 1, s + 1)), (I(r, s), I(r + 1, s + 1), I(r, s + 1))]
        for f in fs[len(us) // 3:]:
            us += [uv[i - base] for i in f]
    me = bpy.data.meshes.new(name)
    me.from_pydata(vs, [], fs)
    me.uv_layers.new(name='BakeUV').data.foreach_set('uv', np.array(us, np.float32).ravel())
    me.polygons.foreach_set('use_smooth', [True] * len(fs))
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return P.outward(o)


# ------------------------------------------------------------------ exporter
def _tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def lod(m, name, r):
    """Collapse to r of the triangles; where threads and twigs cannot be collapsed any further, leave some of them out."""
    o = C.make_decimated_lod(m, name, r)
    want, n = r * 1.05 * _tris(m), _tris(o)
    if n <= want * 1.08:
        return o
    bm = bmesh.new(); bm.from_mesh(o.data)
    seen, parts = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        seen.add(f.index); todo, part = [f], []
        while todo:
            q = todo.pop(); part.append(q)
            for e in q.edges:
                for g in e.link_faces:
                    if g.index not in seen:
                        seen.add(g.index); todo.append(g)
        parts.append((sum(q.calc_area() for q in part), part))
    mid = sorted(a for a, _ in parts)[len(parts) // 2]
    thin = [p for a, p in parts if a < (3 if r > .3 else 30) * mid]
    random.Random(5).shuffle(thin)
    gone = []
    for p in thin:
        if n <= want:
            break
        gone += p; n -= sum(len(q.verts) - 2 for q in p)
    bmesh.ops.delete(bm, geom=gone, context='FACES'); bm.to_mesh(o.data); bm.free()
    return o


def face_out(o):
    """Every closed part of o faces outwards (before it is unwrapped and baked)."""
    bm = bmesh.new(); bm.from_mesh(o.data); seen, n = set(), 0
    for f0 in bm.faces:
        if f0 in seen:
            continue
        part, st = [f0], [f0]; seen.add(f0)
        while st:
            for e in st.pop().edges:
                for g in e.link_faces:
                    if g not in seen:
                        seen.add(g); part.append(g); st.append(g)
        if all(len(e.link_faces) == 2 for f in part for e in f.edges) and sum(f.calc_center_median().dot(f.normal) * f.calc_area() for f in part) < 0:
            bmesh.ops.reverse_faces(bm, faces=part); n += 1
    if n:
        bm.to_mesh(o.data)
    bm.free()
    return n


REUSE = bool(os.environ.get('QN5_REUSE'))                    # only after a change that leaves geometry, unwrapping and materials alone


def loops(o):
    a = np.empty(len(o.data.loops) * 2, np.float32); o.data.uv_layers['BakeUV'].data.foreach_get('uv', a); return a


def same_uv(o, f):
    b = np.load(f); a = loops(o)
    assert a.shape == b.shape and float(np.abs(a - b).max()) < 1e-4, f'{o.name}: the unwrapping changed, bake it again'


def export(pid, item, d):
    asset, sc = f'{pid}_{item}', bpy.context.scene
    groups, tiled = dict(d.get('groups', {})), d.get('tiled', {})
    heaps = {g: [t['level'](k) for k in range(3)] for g, t in tiled.items()}
    flat = [o for v in groups.values() for o in v] + [o for h in heaps.values() for l in h for o in l]
    X.flatten(flat)
    print('FACE_OUT', asset, sum(face_out(o) for o in flat))
    for o in [o for o in sc.objects if o.type == 'EMPTY' or (o.type == 'MESH' and o not in flat)]:
        bpy.data.objects.remove(o, do_unlink=True)
    for h in heaps.values():
        for l in h[1:]:
            for o in l:
                o.hide_render = True
    out = ROOT / 'art/exports' / SET / pid / asset
    out.mkdir(parents=True, exist_ok=True)
    ground = None if d.get('hung') else X.ao_ground(d.get('ao_ground', -.002))
    sc.world = sc.world or bpy.data.worlds.new('W')
    sc.world.light_settings.distance = d.get('ao_distance', .5)
    texs, res, baked = {}, {}, {}
    for g, objs in list(groups.items()):
        px = d.get('atlas', {}).get(g, 2048)
        for m in (px, px * .8, px * .6):                                                     # the packer may overshoot the edge by a hair: again with a wider gap
            try:
                X.unwrap(objs, (0.0, 0.0, 1.0), m)
                break
            except AssertionError as e:
                assert 'outside 0-1' in str(e) and m > px * .7, e
        boxes = X.ao_boxes(objs)
        copies = [o for o in objs if o.get('copy')]
        first = [o for o in objs if not o.get('copy')]
        if any(o.data.attributes.get('master') for o in first):
            for o in first:
                if not o.data.attributes.get('master'):
                    o.data.attributes.new('master', 'FLOAT', 'FACE').data.foreach_set('value', np.ones(len(o.data.polygons), np.float32))
        objs = [X.join(first, f'{g}_masters')]
        objs[0]['copy'] = 0
        if copies:
            objs.append(X.join(copies, f'{g}_copies')); objs[1]['copy'] = 1
        groups[g] = objs
        X.shift_copies(objs, 2.0)
        for o in objs:
            o.data.uv_layers.active = o.data.uv_layers['BakeUV']
        if REUSE:                                                                            # the same unwrapping as last time (checked below): keep the bake
            X.shift_copies(objs, -2.0)
            baked[g] = {k: Path(p) for k, p in json.loads((CACHE / asset / g / 'tex.json').read_text()).items()}
            continue
        tex = C.bake_pbr_atlas([o for o in objs if not o.get('copy')], CACHE / asset / g, prefix=f'{asset}_{g}', size=px, samples=16, ao_samples=48, margin=6)
        X.fill_unbaked(tex)
        if g in d.get('sharpen', {}):
            X.sharpen(tex['Albedo'], d['sharpen'][g])
        if g in d.get('sharpen_normal', {}):
            X.sharpen_normal(tex['Normal'], d['sharpen_normal'][g])
        X.shift_copies(objs, -2.0)
        boxes += [(0, 0, 1, 1, d['ao_floor'][g])] if g in d.get('ao_floor', {}) else []
        if boxes:
            X.open_ao(tex, boxes)
        if g in d.get('ao_lift', {}):
            X.open_ao(tex, [(0, 0, 1, 1, d['ao_lift'][g])], lift=True)
        baked[g] = tex
        (CACHE / asset / g / 'tex.json').write_text(json.dumps({k: str(p) for k, p in tex.items()}))
    for g, t in tiled.items():
        baked[g] = grain_atlas(t['slots'], t.get('px', 2048), CACHE / asset / g, f'{asset}_{g}')
    if ground:
        bpy.data.objects.remove(ground, do_unlink=True)
    root = bpy.data.objects.new(asset, None)
    sc.collection.objects.link(root)
    mats = {}
    for g, tex in baked.items():
        px = sheet_px(tiled[g].get('px', 2048)) if g in tiled else d.get('atlas', {}).get(g, 2048)
        for k, p in tex.items():
            texs[f'{g}_{k}'] = p
            res[Path(p).name] = px
        mats[g] = C.make_baked_pbr_material(f'M_{asset}_{g}', tex, double_sided=bool(d.get('info', {}).get('double_sided')))
    t, whole = {0: [], 1: [], 2: []}, {}
    for g, objs in groups.items():
        for o in objs:
            X.drop_attrs(o)
            o.data.materials.clear(); o.data.materials.append(mats[g])
        whole[g] = X.join(objs, f'{asset}_{g}_LOD0')
        if REUSE:
            same_uv(whole[g], CACHE / asset / g / 'uv.npy')
        np.save(CACHE / asset / g / 'uv.npy', loops(whole[g]))
    qn5_mend.mend(list(whole.values()) + [o for h in heaps.values() for o in h[0]], floor=not d.get('hung') and not d.get('info', {}).get('mountOffsetZ'), name=asset)
    for g, m in whole.items():
        r1, r2 = d.get('lod_ratio', {}).get(g, (.5, .15))
        l1, l2 = d['lod_make'][g](m) if g in d.get('lod_make', {}) else (lod(m, f'{g}_L1', r1), lod(m, f'{g}_L2', r2))
        t[0].append(m); t[1].append(l1); t[2].append(l2)
    for g, h in heaps.items():
        for k in range(3):
            for o in h[k]:
                o.hide_render = False
                X.drop_attrs(o)
                o.data.materials.clear(); o.data.materials.append(mats[g])
                t[k].append(o)
    lods = [X.join(t[k], f'{asset}_LOD{k}') for k in range(3)]
    n = [_tris(o) for o in lods]
    print('LODS', asset, n, f'{n[1] / n[0]:.2f} {n[2] / n[0]:.2f}')
    col = X.boxes_mesh(f'{asset}_Collision', d['boxes']) if d.get('boxes') else None
    for o in lods + ([col] if col else []):
        o.parent = root
    for im in list(bpy.data.images):
        if im.users == 0 or (im.packed_file and im.is_float):
            bpy.data.images.remove(im)
    for m in list(bpy.data.materials):
        if m.name not in {x.name for x in mats.values()}:
            bpy.data.materials.remove(m)
    for coll in (bpy.data.images, bpy.data.meshes):
        for x in list(coll):
            if x.users == 0:
                coll.remove(x)
    for f in out.glob(f'{asset}*.png'):
        f.unlink()
    info = C.export_asset_bundle(
        asset_id=asset, name_zh=d['name_zh'], root_obj=root, lod0_objs=[lods[0]], lod1_objs=[lods[1]], lod2_objs=[lods[2]],
        detail_objs=[], col_obj=col, tex_paths=texs, tex_size=2048, min_tier='standard', origin_desc=d['origin'], note=d['note'],
        reference=d['reference'], export_dir=out)
    p = out / 'model_info.json'
    mi = json.loads(p.read_text(encoding='utf-8'))
    mi['version'] = 'v005'
    mi['texture_resolution_px'] = {k: [v, v] for k, v in sorted(res.items())}
    mi['texture_size_px'] = {g: res[Path(t_['Albedo']).name] for g, t_ in baked.items()}
    xc = (mi['bounds_min_m'][0] + mi['bounds_max_m'][0]) / 2
    if abs(xc) > .015:
        mi['origin_x_centre_m'] = round(xc, 4)
    mi.update(d.get('info', {}))
    p.write_text(json.dumps(mi, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('QN5_EXPORT', asset, json.dumps(info['lod_totals']), info['dimensions_m'])


# ------------------------------------------------------------------ looking at a piece
def grain_mats(d):
    for g, t in d.get('tiled', {}).items():
        tex = grain_atlas(t['slots'], t.get('px', 2048), CACHE / 'view' / f'{random.getrandbits(40):x}', g)
        m = C.make_baked_pbr_material(f'V_{g}', tex)
        for o in t['level'](0):
            o.data.materials.clear(); o.data.materials.append(m)


def view(pid, item, d, out, mode='mat', lod='LOD0', only=None):
    """One sheet: front, from above right, the back from the left and a close-up, in the light of a shop's open front."""
    sc = bpy.context.scene
    if mode == 'file':
        asset = f'{pid}_{item}'
        bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'art/exports' / SET / pid / asset / f'{asset}.blend'))
        sc = bpy.context.scene
        for o in sc.objects:
            if o.type == 'MESH' and not o.name.endswith('_' + lod):
                o.hide_render = True
    else:
        grain_mats(d)
        if mode == 'clay':
            c = bpy.data.materials.new('Clay'); c.use_nodes = True
            next(n for n in c.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.42, .40, .37, 1)
            for o in sc.objects:
                if o.type == 'MESH':
                    o.data.materials.clear(); o.data.materials.append(c)
    bpy.context.view_layer.update()
    ms = [o for o in sc.objects if o.type == 'MESH' and not o.hide_render]
    pts = [o.matrix_world @ V(c) for o in ms for c in o.bound_box]
    lo, hi = V([min(p[i] for p in pts) for i in range(3)]), V([max(p[i] for p in pts) for i in range(3)])
    print('VIEW', pid, item, 'tris', sum(_tris(o) for o in ms), 'size', [round(q, 3) for q in hi - lo], 'low', round(lo.z, 4))
    c, R = (lo + hi) / 2, (hi - lo).length / 2
    qn_gpu.use_gpu(sc, verbose=False)
    sc.cycles.use_denoising = True; sc.cycles.samples = 40
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('View'); w.use_nodes = True; sc.world = w
    next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value = (.60, .64, .70, 1)
    next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND').inputs[1].default_value = .85
    for loc, e, size, col in (((-1.6, -2.2, 1.9), 46, 1.1, (1, .93, .82)), ((2.4, -.6, 1.2), 9, 1.6, (.80, .88, 1))):
        l = bpy.data.lights.new('L', 'AREA'); l.energy, l.size, l.color = e * R * R * 5.0, size * R, col
        q = bpy.data.objects.new('L', l); q.location = c + V(loc) * R * 1.5
        q.rotation_euler = (c - q.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(q)
    me = bpy.data.meshes.new('G'); z = lo.z - (.25 if d and d.get('hung') else .0005)
    me.from_pydata([(-30, -30, z), (30, -30, z), (30, 30, z), (-30, 30, z)], [], [(0, 1, 2, 3)])
    g = bpy.data.objects.new('G', me); sc.collection.objects.link(g)
    m = bpy.data.materials.new('G'); m.use_nodes = True
    next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.23, .22, .20, 1); me.materials.append(m)
    V_ = {'front': ((0.0, -1, .18), 1.0, c), 'over': ((.62, -.80, .78), 1.0, c), 'back': ((-.75, .66, .42), 1.0, c)}
    near = d.get('close') if d else None
    Path(out).mkdir(parents=True, exist_ok=True)
    fs = []
    for k, (dr, f, look) in V_.items():
        if only and k not in only:
            continue
        fs.append(_shoot(sc, f'{item}_{k}', look + V(dr).normalized() * R * 3.15 * f, look, 50, (700, 700), out))
    for i, (loc, look) in enumerate(near or [(c + V((.30, -.9, .55)).normalized() * R * 1.55, c + V((0, -.2 * (hi - lo).y, .15 * (hi - lo).z)))]):
        if not only or 'close' in only:
            fs.append(_shoot(sc, f'{item}_close{i}', V(loc), V(look), 50, (700, 700), out))
    print('SHEET', item, *[Path(f).name for f in fs])


def _shoot(sc, name, loc, look, lens, res, out):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_start = .005
    co = bpy.data.objects.new(name, cd); sc.collection.objects.link(co); sc.camera = co
    co.location = loc; co.rotation_euler = (V(look) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = str(Path(out) / f'{name}.png')
    bpy.ops.render.render(write_still=True)
    return sc.render.filepath


if __name__ == '__main__':
    import time
    sys.modules['qn5_kit'] = sys.modules['__main__']                                       # the item modules import this file by its name
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] == 'export':
        for it in a[2:]:
            t0 = time.time()
            bpy.ops.wm.read_factory_settings(use_empty=True)
            m = importlib.import_module(a[1])
            G._MEAN.clear()
            export(m.ID[it] if isinstance(m.ID, dict) else m.ID, it, m.ITEMS[it]())
            print(f'TIME {it} {time.time() - t0:.0f} s')
    else:
        mode, lod = a[4] if len(a) > 4 else 'mat', a[5] if len(a) > 5 else 'LOD0'
        for it in a[2].split(','):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            m = importlib.import_module(a[1])
            d = None if mode == 'file' else m.ITEMS[it]()
            view(m.ID[it] if isinstance(m.ID, dict) else m.ID, it, d, a[3], mode, lod)
