"""Parts of the three later QP05 sheds (tile roof, lean-to, half empty): small grey tiles, unworked field stones, forked
posts, fir-bark sheets laid by gravity, a bundle of twigs, and the pile of split wood as a reusable function.

Same rules as qp_wood: world space, object matrices stay identity, GrainUV / PithUV and the point attributes tone, age,
crk, lift on every mesh. What is one kind of thing in reality has one size here (roof tiles above all): pieces differ by a
few millimetres of laying and by their shade, not by their size.
"""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import qp_lash as K
import qp_scan as S
import qp_wood as W

TAU = 2 * math.pi


# ------------------------------------------------------------------------------------------------- tiles
def coplanar(objs, eps=0.001, where=False):
    """Pairs of faces that lie over one another within eps and look the same way: they would flicker in an engine. The test of
    the mesh check that is run on the exported files. Returns {(name, name): number of pairs}."""
    P, T, own, nor = [], [], [], []
    for o in objs:
        b, bm = len(P), bmesh.new()
        bm.from_mesh(o.data)
        P += [v.co.copy() for v in bm.verts]
        bmesh.ops.triangulate(bm, faces=bm.faces[:])               # cut the way the mesh check cuts them
        for f in bm.faces:
            T.append(tuple(b + v.index for v in f.verts)); own.append(o.name)
        bm.free()
    for a, b, c in T:
        nor.append((P[b] - P[a]).cross(P[c] - P[a]).normalized())
    tr, got = BVHTree.FromPolygons(P, T, epsilon=0.0), set()
    for i, t in enumerate(T):
        a, b, c = (P[k] for k in t)
        n, m = nor[i], (a + b + c) / 3
        if n.length < 0.5:
            continue
        for p in (m, m.lerp(a, .6), m.lerp(b, .6), m.lerp(c, .6)):
            for _, _, j, _ in tr.find_nearest_range(p, eps):
                if j == i or set(t) & set(T[j]) or n.dot(nor[j]) < 0.999:
                    continue
                u, v, w = (P[k] for k in T[j])
                q = p - nor[j] * nor[j].dot(p - u)
                if all((y - x).cross(q - x).dot(nor[j]) >= -1e-9 for x, y in ((u, v), (v, w), (w, u))):
                    got.add((min(i, j), max(i, j)))
    if where:                                                      # the corners of the later of the two faces, with its direction
        return [([P[k].copy() for k in T[j]], nor[j]) for i, j in got]
    out = {}
    for i, j in got:
        k = tuple(sorted((own[i], own[j])))
        out[k] = out.get(k, 0) + 1
    return out


def shake_apart(objs, seed, move, turn, rounds=40):
    """Until no two faces lie in one plane: nudge the later part of every pair by up to `move` (x, y, z in m) and `turn` (rad)."""
    rnd = random.Random(seed)
    for _ in range(rounds):
        bad = {max(k) for k in coplanar(objs)}
        if not bad:
            return objs
        for o in objs:
            if o.name in bad:
                c = sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
                m = Matrix.Translation(c + Vector([rnd.uniform(-q, q) for q in move]))
                for ax in 'XYZ':
                    m = m @ Matrix.Rotation(rnd.uniform(-turn, turn), 4, ax)
                W.xform(o, m @ Matrix.Translation(-c))
    raise RuntimeError(f'still in one plane: {coplanar(objs)}')



def settle_row(st, seed, ztop, slack=0.0022):
    """Stones on the ground (z = 0), the highest at ztop, no two faces in one plane: whatever still shares a plane is turned
    a little and set back on the ground, or up to `slack` above it."""
    rnd = random.Random(seed)
    for _ in range(60):
        k = ztop / max(v.co.z for o in st for v in o.data.vertices)
        for o in st:
            for v in o.data.vertices:
                v.co.z *= k
        bad = {max(q) for q in coplanar(st)}
        if not bad:
            return st
        for o in st:
            if o.name in bad:
                c = sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
                m = Matrix.Translation(c + Vector((rnd.uniform(-0.0015, 0.0015), rnd.uniform(-0.0015, 0.0015), 0)))
                for ax in 'XYZ':
                    m = m @ Matrix.Rotation(rnd.uniform(-0.012, 0.012), 4, ax)
                W.xform(o, m @ Matrix.Translation(-c))
                low = min(v.co.z for v in o.data.vertices)
                if low < 0.03:                                     # not the upper one of two
                    up = rnd.uniform(0.0, slack) - low
                    for v in o.data.vertices:
                        v.co.z += up
    raise RuntimeError(f'still in one plane: {coplanar(st)}')


def drop_objects(objs):
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)


def laid_out(o, uvs, grp):
    """A second UV layer in metres, already flat (for the atlas): uvs per face corner, grp per face (a sheet of its own each)."""
    o.data.uv_layers.new(name='FlatUV').data.foreach_set('uv', np.asarray([c for f in uvs for p in f for c in p], np.float32))
    o.data.attributes.new('flatgrp', 'INT', 'FACE').data.foreach_set('value', np.asarray(grp, np.int32))
    o.data.uv_layers.active = o.data.uv_layers['GrainUV']
    return o


def tile_roof(name, y0, y1, z0, slope, mat, seed, pans=12, pitch=0.187, expo=0.095, TL=0.174, thick=0.0105, slipped=(), broken=()):
    """Small tiles on a single slope: `pans` columns of trough tiles, pans + 1 columns of cover tiles over their joints.
    (y0, z0): front edge of the plane the troughs lie on; it rises with `slope` to y1. Every tile leans on the one below
    it, so its front edge stands one thickness higher than its back. slipped: {(kind, column, row): (metres, turned by)};
    broken: {(kind, column, row): (side, part)}. One mesh; every tile is a closed body."""
    rnd = random.Random(seed)
    slipped, broken = dict(slipped), dict(broken)
    U, N = Vector((0, math.cos(slope), math.sin(slope))), Vector((0, -math.sin(slope), math.cos(slope)))
    A, P0 = Vector((1, 0, 0)), Vector((0, y0, z0))
    L = (y1 - y0) / math.cos(slope)
    rows = int(math.ceil((L - 0.045) / expo))
    cells = S.brick_cells('Bricks058')
    lift = thick * TL / expo * 1.08          # height of the front edge over the back edge of a tile
    form = {0: (0.0775, 0.030, 6), 1: (0.0665, 0.041, 7)}      # half width, rise, segments: trough, cover
    V, F, UV, tone, wet, free, FL, GR = [], [], [], [], [], [], [], []

    def height(kind, q):
        hw, rise, _ = form[kind]
        return rise * q * q if kind == 0 else rise * (1 - q * q) ** 0.80

    def quad(ids, uv, out, fl, g=0):
        a, b, c = (Vector(V[i]) for i in ids[:3])
        d = Vector(V[ids[3]])
        if (c - a).cross(d - b).dot(out) < 0:
            ids, uv, fl = ids[::-1], uv[::-1], fl[::-1]
        F.append(tuple(ids)); UV.append(uv); FL.append(fl); GR.append(g)

    for kind in (0, 1):
        hw, rise, seg = form[kind]
        for i in range(pans + kind):
            cx = (i - (pans - 1 + kind) / 2) * pitch + rnd.gauss(0, 0.0018)
            for r in range(rows):
                key = (kind, i, r)
                s = r * expo - 0.014 * kind + rnd.gauss(0, 0.0022) - slipped.get(key, (0.0, 0.0))[0]
                ln = min(TL, L - s + 0.012)
                yaw, roll, dh = rnd.gauss(0, 0.012), rnd.gauss(0, 0.012), rnd.uniform(0.0, 0.0022)
                if key in slipped:
                    yaw, dh = slipped[key][1], dh + 0.05 * abs(slipped[key][1])
                base = 0.0105 + 0.0075 if kind else 0.0
                lo, hi = -1.0, 1.0
                if key in broken:
                    sd, part = broken[key]
                    lo, hi = (-1.0, 1.0 - part) if sd > 0 else (-1.0 + part, 1.0)
                tn = min(1.0, max(0.0, rnd.gauss(0.45, 0.22)))
                x_, y_ = cx, y0 + s
                pt = 0.55 * W.n3(x_ * 2.6 + 3, y_ * 2.6, 1.0) + 0.45 * W.n3(x_ * 7, y_ * 7, 4.0)
                wt = min(1.0, max(0.0, (0.66 if kind == 0 else 0.02) + 0.30 * (y_ - y0) / (y1 - y0) + 0.75 * pt))
                cu0, cv0, cu1, cv1 = cells[rnd.randrange(len(cells))]
                du = (cu1 - cu0) * 0.44
                ou = cu0 + rnd.random() * (cu1 - cu0 - du)
                turn = rnd.random() < 0.5

                def uvp(q, l):
                    v = (q + 1) / 2
                    return ou + du * l / TL, cv0 + (cv1 - cv0) * (0.04 + 0.92 * (1 - v if turn else v))

                def pos(q, l, below):
                    w = 1 + (0.10 if kind else -0.10) * (0.5 - l / TL)
                    x, h = q * hw * w, height(kind, q)
                    if below:
                        e = 0.02
                        dx, dz = (min(q + e, 1) - max(q - e, -1)) * hw * w, height(kind, min(q + e, 1)) - height(kind, max(q - e, -1))
                        n = math.hypot(dx, dz)
                        x, h = x + dz / n * thick, h - dx / n * thick
                    x, l2 = x * math.cos(yaw) - l * math.sin(yaw), l * math.cos(yaw) + x * math.sin(yaw)
                    return P0 + A * (cx + x) + U * (s + l2) + N * (h + base + dh + roll * x + lift * (1 - l / TL) + thick)

                def row(l, below=False, sink=0.0):
                    ids = []
                    for k in range(seg + 1):
                        q = lo + (hi - lo) * k / seg
                        rag = 0.0
                        if key in broken and (k == seg if broken[key][0] > 0 else k == 0):
                            rag = 0.09 * W.n3(l * 60, i * 3.0, r * 5.0)
                        V.append(pos(max(-1, min(1, q + rag)), l, below) - N * (sink * (0.0 if k in (0, seg) else 1.0))); ids.append(len(V) - 1)
                        tone.append(tn); wet.append(wt); free.append(max(0.0, 1 - l / 0.03))
                    return ids
                mid = expo * 1.10 if expo * 1.10 < ln - 0.02 else ln * 0.55      # beyond this the next tile covers it
                t0, t1, tm, t2 = row(0.0, sink=0.0028), row(0.0045), row(mid), row(ln)
                b0, b2 = row(0.0, True, sink=-0.0016), row(ln, True)
                Q = [lo + (hi - lo) * k / seg for k in range(seg + 1)]
                w = [0.0]
                for k in range(seg):
                    w.append(w[-1] + (Vector(V[t1[k + 1]]) - Vector(V[t1[k]])).length)
                for k in range(seg):
                    a, b, wa, wb = Q[k], Q[k + 1], w[k], w[k + 1]
                    for ra, rb, la, lb in ((t0, t1, 0.0, 0.0045), (t1, tm, 0.0045, mid), (tm, t2, mid, ln)):
                        quad([ra[k], ra[k + 1], rb[k + 1], rb[k]], [uvp(a, la), uvp(b, la), uvp(b, lb), uvp(a, lb)], N - U if ra is t0 else N, [(la, wa), (la, wb), (lb, wb), (lb, wa)], 2 if rb is t2 else 0)   # 2: under the next tile
                    quad([b0[k], b0[k + 1], b2[k + 1], b2[k]], [uvp(a, 0), uvp(b, 0), uvp(b, ln), uvp(a, ln)], -N, [(0, wa), (0, wb), (ln, wb), (ln, wa)], 1)
                    quad([t0[k], t0[k + 1], b0[k + 1], b0[k]], [uvp(a, 0.012), uvp(b, 0.012), uvp(b, 0), uvp(a, 0)], -U, [(0, wa), (0, wb), (-thick, wb), (-thick, wa)])
                    quad([t2[k], t2[k + 1], b2[k + 1], b2[k]], [uvp(a, ln), uvp(b, ln), uvp(b, ln - 0.012), uvp(a, ln - 0.012)], U, [(ln, wa), (ln, wb), (ln + thick, wb), (ln + thick, wa)], 2)
                for k, q, o in ((0, lo, -A), (seg, hi, A)):
                    e = q * 0.97
                    F_ = [t0[k], t1[k], tm[k], t2[k], b2[k], b0[k]]
                    a, b, c = (Vector(V[j]) for j in (F_[2], F_[3], F_[4]))
                    uv = [uvp(q, 0), uvp(q, 0.0045), uvp(q, mid), uvp(q, ln), uvp(e, ln), uvp(e, 0)]
                    wk, wo = w[k], w[k] + (thick if k else -thick)
                    fl = [(0, wk), (0.0045, wk), (mid, wk), (ln, wk), (ln, wo), (0, wo)]
                    for part in ((0, 1, 2, 5), (2, 3, 4, 5)):
                        if (b - a).cross(c - b).dot(o) < 0:
                            part = part[::-1]
                        F.append(tuple(F_[j] for j in part)); UV.append([uv[j] for j in part]); FL.append([fl[j] for j in part]); GR.append(0)
    return laid_out(W.mk(name, V, F, (mat,), None, UV, {'tone': tone, 'age': wet, 'lift': free}, sharp=34.0), FL, GR), rows


def ridge_row(name, x0, x1, y, slope, mat, seed, on, expo=0.146):
    """The same cover tiles laid end to end along the top edge of the slope, let down onto the tiles below them."""
    o, n = tile_roof(name, 0.0, x1 - x0, 0.0, 0.0, mat, seed, pans=0, expo=expo)
    W.xform(o, Matrix.Translation((x0, y, 3.0)) @ Matrix.Rotation(slope, 4, 'X') @ Matrix.Rotation(-math.pi / 2, 4, 'Z'))
    W.settle(o, on, floor=False, reach_m=2.5)
    return o, n


def bedding(name, x0, x1, y0, y1, tiles, ridge, under, mat, seed, nx=150, ny=6, sink=0.004):
    """The clay the top row is bedded in: it fills what is open between the slope below and the hollow of the ridge tiles.
    tiles, ridge: BVH trees; under(y): height of its underside where there is no tile."""
    rnd = random.Random(seed)
    sd = rnd.uniform(0, 90)
    V, F, UV, FL, GR = [], [], [], [], []
    ring = 2 * (ny + 1)
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        lo, hi = [], []
        f = 0.007 * W.n3(x * 9 + sd, 1.0, 2.0) + 0.004 * W.n3(x * 34 + sd, 1.0, 5.0)
        for j in range(ny + 1):
            y = y0 + (y1 - y0) * j / ny + f * (1 - 2 * j / ny)
            a = tiles.ray_cast(Vector((x, y, 3.0)), Vector((0, 0, -1)), 3.0)[0]
            z = (a.z - sink) if a is not None else under(y)
            b = ridge.ray_cast(Vector((x, y, z - 0.004)), Vector((0, 0, 1)), 0.4)[0]
            t = max(z + 0.0025, (b.z if b is not None else z + 0.02) + 0.003)
            lo.append((x, y, z)); hi.append((x, y, t))
        V += lo + hi[::-1]
    for i in range(nx):
        w = 0.0
        for k in range(ring):
            q = (k + 1) % ring
            a, b, c, d = i * ring + k, i * ring + q, (i + 1) * ring + q, (i + 1) * ring + k
            h = 0.045 if k in (ny, ring - 1) else (y1 - y0) / ny
            F.append((a, b, c, d))
            u0, u1 = (x1 - x0) * i / nx, (x1 - x0) * (i + 1) / nx
            uv = [(u0, w), (u0, w + h), (u1, w + h), (u1, w)]
            UV.append(uv); FL.append(uv); GR.append(0)
            w += h
    for g, i in ((1, 0), (2, nx)):
        ids = [i * ring + k for k in range(ring)]
        F.append(tuple(ids[::-1] if g == 1 else ids))
        uv = [(V[j][1], V[j][2]) for j in F[-1]]
        UV.append(uv); FL.append(uv); GR.append(g)
    return laid_out(W.mk(name, V, F, (mat,), None, UV, {'tone': 0.5, 'age': 0.4}, sharp=40.0), FL, GR)


# ------------------------------------------------------------------------------------------------- stones
def field_block(name, size, mat, seed, wet=0.4, cuts=10, arris=0.007):
    """A stone broken by the hammer: a box whose corners and edges are struck off in flat breaks, the arrises a little worn.
    Closed and nearly convex; centred in x, y, standing on z = 0, its top almost level."""
    rnd = random.Random(seed)
    sd = rnd.uniform(0, 99)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    for i in range(cuts):
        s = [rnd.choice((-1, 1)) for _ in range(3)]
        d = Vector((s[0] * rnd.uniform(0.25, 1.0), s[1] * rnd.uniform(0.25, 1.0), s[2] * rnd.uniform(0.10, 0.9)))
        if i % 3 == 0:                                             # an edge, not a corner
            d[rnd.randrange(2)] *= 0.12
        d.normalize()
        c = (abs(d.x) + abs(d.y) + abs(d.z)) * rnd.uniform(0.76, 0.93)
        g = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=d * c, plane_no=d, clear_outer=True, dist=1e-5)
        rim = [e for e in g['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
        if rim:
            bmesh.ops.contextual_create(bm, geom=rim)
    k = [rnd.uniform(-0.07, 0.07) for _ in range(5)]               # no two sides quite parallel
    for v in bm.verts:
        x, y, z = v.co
        v.co = Vector((x * (1 + k[0] * z + k[1] * y), y * (1 + k[2] * z + k[3] * x), z + 0.06 * k[4] * x))
        v.co = Vector((v.co.x * size[0] / 2, v.co.y * size[1] / 2, v.co.z * size[2] / 2))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.004)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=arris, offset_type='OFFSET', segments=2, profile=0.62, affect='EDGES', clamp_overlap=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0012)
    for _ in range(3):
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        far = [e for e in bm.edges if e.calc_length() > 0.075]
        if far:
            bmesh.ops.subdivide_edges(bm, edges=far, cuts=1)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bmesh.ops.dissolve_degenerate(bm, dist=0.0006, edges=bm.edges[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    V = []
    for v in bm.verts:
        q = v.co * 9.0
        w = 0.0050 * W.n3(q.x + sd, q.y, q.z) + 0.0022 * W.n3(q.x * 3.1 + sd, q.y * 3.1, q.z * 3.1 + 7)
        V.append(v.co + v.normal * w)
    lo = min(v.z for v in V)
    for v in V:
        v.z -= lo
    F = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    UV = [[(V[i].x + V[i].z, V[i].y + V[i].z) for i in f] for f in F]
    return W.mk(name, V, F, (mat,), None, UV, {'tone': rnd.random(), 'age': wet}, sharp=48.0)


def stone_row(name, a, b, depth, h, mat, seed, wide=(0.17, 0.25), gap=0.004, wet=0.4, n=6, stack=()):
    """Stones side by side from a to b (points on the ground, axis of the row), each pushed up to its neighbour. stack: places
    where two flat ones lie on one another."""
    rnd = random.Random(seed)
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    L = (b - a).length
    ws = []
    while sum(ws) < L - 0.08:
        ws.append(rnd.uniform(*wide))
    ws = [w * L / sum(ws) for w in ws]
    out, x = [], 0.0
    for i, w in enumerate(ws):
        hh = h * rnd.uniform(0.92, 1.04)
        c, dp = a + d * (x + w / 2), depth * rnd.uniform(0.92, 1.06)
        parts = [(0.0, hh * 0.54, 1.0, 0), (hh * 0.54 - 0.004, hh * 0.46 + 0.004, 0.93, 1)] if i in stack else [(0.0, hh, 1.0, 0)]
        for z, hz, share, j in parts:
            o = field_block(f'{name}_{i}{"ab"[j]}', ((w - gap + 0.016) * share, dp * share, hz), mat, seed * 31 + i + 400 * j, wet=wet, arris=0.007 if len(parts) == 1 else 0.005)
            W.xform(o, Matrix.Translation((c.x, c.y, z)) @ Matrix.Rotation(math.atan2(d.y, d.x) + rnd.uniform(-0.05, 0.05), 4, 'Z'))
            out.append(o)
        x += w
    return out


# ------------------------------------------------------------------------------------------------- forked post
def graft(a, b, k=0.050, z0=0.0):
    """Two limbs that stand in one another grow together: the corner between their skins is filled k wide (a smooth union).
    The points of both are moved alike where they meet, so the joint stays closed. Nothing moves below z0."""
    trees, out = [W.tree(a), W.tree(b)], []
    for o, t in ((a, trees[1]), (b, trees[0])):
        nn = [v.normal.copy() for v in o.data.vertices]
        for v, n in zip(o.data.vertices, nn):
            hit, m, _, d = t.find_nearest(v.co, k)
            if hit is None or v.co.z < z0:
                continue
            e = v.co - hit
            s = d if e.dot(m) > 0 else -d
            g = (e.normalized() * (1 if s > 0 else -1)) if d > 0.004 else m
            h = 0.5 - 0.5 * s / k                                      # share of the other limb's direction
            u = n * (1 - h) + g * h
            if u.length < 0.25:                                        # deep in the crotch the two skins look at each other
                continue
            out.append((v, u.normalized() * min((k - abs(s)) ** 2 / (4 * k) / u.length, 0.45 * k)))
    for v, d in out:
        v.co += d
    a.data.update(); b.data.update()


def fork(name, x, y, z, r, mats, seed, across=(1, 0, 0), spread=0.105, reach=0.17, low=0.13, lean=(0.0, 0.0), cut=None):
    """A short trunk that divides at the top. z: height of the crotch; the two arms go apart along `across`. The first arm
    is the trunk running on, the second grows out of its side. cut: shape of the two upper ends (a saddle for a beam that lies
    across both arms). Returns the two objects."""
    rnd = random.Random(seed)
    a = Vector(across).normalized()
    c = Vector((x, y, z))
    f = Vector((x + lean[0], y + lean[1], 0.0))
    m1, m2 = f.lerp(c, 0.36) + a * rnd.uniform(-0.012, 0.012), f.lerp(c, 0.72) + a * rnd.uniform(-0.010, 0.010)
    kn = [(rnd.uniform(0.18, 0.34), rnd.uniform(0, TAU), 0.009, 0.020), (rnd.uniform(0.44, 0.56), rnd.uniform(0, TAU), 0.007, 0.016)]
    up = Vector((0, 0, 1))
    o1 = W.pole(f'{name}_Trunk', [f, m1, m2 - a * 0.004, c - up * low * 0.45 - a * spread * 0.12, c + a * -spread * 0.72 + up * reach * 0.35, c - a * spread + up * reach],
                r * 1.06, r * 0.66, mats, seed, sides=22, seg=0.026, amp=0.0048, knots=kn, age=0.7, ends=(None, cut))
    W.xform(o1, Matrix.Translation((0, 0, -min(v.co.z for v in o1.data.vertices))))
    o2 = W.pole(f'{name}_Arm', [c - up * low - a * 0.010, c - up * low * 0.35 + a * spread * 0.30, c + a * spread * 0.80 + up * reach * 0.35, c + a * spread * 1.02 + up * reach * 0.92],
                r * 0.80, r * 0.62, mats, seed + 1, sides=20, seg=0.020, amp=0.0042, age=0.7, ends=(None, cut))
    graft(o1, o2)
    for _ in range(12):                                            # where the arm runs into the trunk it dives under it, it does not lie on it
        near = coplanar([o1, o2], where=True)
        if not near:
            break
        push = {}
        for corners, n in near:
            for c_ in corners:
                push[tuple(round(x, 6) for x in c_)] = n
        for v in o2.data.vertices:
            n = push.get(tuple(round(x, 6) for x in v.co))
            if n is not None:
                v.co -= n * 0.0006
        o2.data.update()
    else:
        raise RuntimeError(f'{name}: faces of the joint share a plane')
    return [o1, o2]


# ------------------------------------------------------------------------------------------------- laying things down
def rest(o, on, tilt=2, steps=(0.012, 0.005, 0.002)):
    """Let a flat piece down so that it lies as low as it can: rolled and pitched a little until it bears at both sides."""
    W.settle(o, on, floor=False, reach_m=0.30)
    co = np.array([v.co for v in o.data.vertices])
    c = Vector(((co[:, 0].min() + co[:, 0].max()) / 2, (co[:, 1].min() + co[:, 1].max()) / 2, co[:, 2].mean()))
    at = [0.0, 0.0]

    def pose(a, b):
        return Matrix.Translation(c + Vector((0, 0, 0.012))) @ Matrix.Rotation(a, 4, 'Y') @ Matrix.Rotation(b, 4, 'X') @ Matrix.Translation(-c)
    for step in steps:
        for ax in (0, 1, 0, 1):
            best = None
            for k in range(-tilt, tilt + 1):
                q = list(at); q[ax] += k * step
                o.data.vertices.foreach_set('co', co.astype(np.float32).ravel())
                W.xform(o, pose(*q))
                try:
                    t = W.settle(o, on, floor=False, reach_m=0.09, back_m=0.04)
                except RuntimeError:
                    continue
                if best is None or t > best[0] + 1e-6:
                    best = (t, q)
            if best:
                at = best[1]
    o.data.vertices.foreach_set('co', co.astype(np.float32).ravel())
    W.xform(o, pose(*at))
    W.settle(o, on, floor=False, reach_m=0.09, back_m=0.04)
    return o


def droop(o, on, n, share=0.92, cell=0.012, reach=0.030, free=0.012, wide=4):
    """Bark is limp: bend a sheet that was laid by rest() down (against n, the roof's normal) onto what is under it. The
    gap below it is measured on a grid, its smallest value within `wide` cells smoothed over the same distance, so the
    sheet never bends into anything. free: how far a part with nothing below may hang."""
    X, U = Vector((1, 0, 0)), Vector(n).cross(Vector((1, 0, 0))).normalized()
    n, me = Vector(n).normalized(), o.data
    P = np.array([(v.co.dot(X), v.co.dot(U), v.co.dot(n)) for v in me.vertices])
    lo, own = P.min(0) - 1e-4, W.tree(o)
    nx, nu = (int(math.ceil((P[:, k].max() + 1e-4 - lo[k]) / cell)) + 1 for k in (0, 1))
    G = np.full((nx, nu), np.inf)
    for i in range(nx):
        for j in range(nu):
            a = X * (lo[0] + i * cell) + U * (lo[1] + j * cell) + n * (lo[2] - 0.02)
            c = own.ray_cast(a, n, 1.0)[0]
            if c is not None:
                d = [q for q in (t.ray_cast(c + n * 0.003, -n, 0.003 + reach)[3] for t in on) if q is not None]
                G[i, j] = max(0.0, min(d) - 0.003) if d else free

    def roll(A, f):
        for ax in (0, 1):
            B = np.pad(A, [(wide, wide) if k == ax else (0, 0) for k in (0, 1)], mode='edge')
            A = f(np.stack([np.take(B, range(k, k + A.shape[ax]), axis=ax) for k in range(2 * wide + 1)]), axis=0)
        return A
    M_ = roll(G, np.min)
    M_[~np.isfinite(M_)] = 0.0
    M_ = roll(M_, np.mean)
    for v, (x, u, _) in zip(me.vertices, P):
        a, b = (x - lo[0]) / cell, (u - lo[1]) / cell
        i, j = min(int(a), nx - 2), min(int(b), nu - 2)
        a, b = a - i, b - j
        v.co -= n * share * float((M_[i, j] * (1 - a) + M_[i + 1, j] * a) * (1 - b) + (M_[i, j + 1] * (1 - a) + M_[i + 1, j + 1] * a) * b)
    me.update()
    return o


def low_line(tops, axis, across, x0, x1, r, knots, z_end=-0.004, clear=0.0012, rounds=80, stiff=None):
    """Heights of a bendy strip or pole of radius r that is pressed down on `tops` (BVH trees): the lowest smooth line
    through `knots` (positions along `axis`, 'x' or 'y'; its ends hang free) that enters nothing. across: the other coordinate."""
    def need(u):
        h = -1.0
        for q in range(-4, 5):
            d = r * q / 4.4
            p = (u, across + d) if axis == 'x' else (across + d, u)
            for t in tops:
                c = t.ray_cast(Vector((*p, 3.0)), Vector((0, 0, -1)), 3.0)[0]
                if c is not None:
                    h = max(h, c.z + math.sqrt(r * r - d * d))
        return h
    g = np.linspace(x0, x1, 161)
    E = np.array([need(u) for u in g])
    ok = E > -0.5
    E = np.interp(g, g[ok], E[ok])
    if stiff:   # a springy stick held down at its ends: it bows over the high spots and sags at most 1 / stiff metres of radius
        q = 0.5 * stiff * (g - g.mean()) ** 2
        w, hull = E - q, []
        for p in zip(g, w):
            while len(hull) > 1 and (hull[-1][0] - hull[-2][0]) * (p[1] - hull[-2][1]) >= (hull[-1][1] - hull[-2][1]) * (p[0] - hull[-2][0]):
                hull.pop()
            hull.append(p)
        z = np.interp(g, *zip(*hull)) + q
        k = max(1, int(0.035 / (g[1] - g[0])))
        e = np.concatenate([2 * z[0] - z[k:0:-1], z, 2 * z[-1] - z[-2:-k - 2:-1]])
        z = np.convolve(e, np.ones(2 * k + 1) / (2 * k + 1), 'valid')
        z += max(0.0, float((E - z).max())) + clear
        kx = np.array(knots, float)
        return kx, np.interp(kx, g, z)
    kx = np.array(knots, float)
    half = np.diff(kx).mean() * 0.55
    kz = np.array([E[abs(g - k) <= max(half, 0.02)].max() if (abs(g - k) <= max(half, 0.02)).any() else E[0] for k in kx])
    for _ in range(rounds):
        kz[0], kz[-1] = min(kz[0], kz[1] + 0.02), min(kz[-1], kz[-2] + 0.02)
        z = np.interp(g, kx, kz)
        c = z - E
        for j in range(len(kx)):
            m = abs(g - kx[j]) < half
            if m.any():
                kz[j] -= 0.5 * (c[m].min() - clear)
    return kx, kz


# ------------------------------------------------------------------------------------------------- twigs
def twig_bundle(name, foot, head, n, mats, seed, rad=0.040, rope=None, solids=(), ties=(0.30, 0.66), r_rope=0.0042):
    """Dry twigs tied into a bundle that leans from foot to head: tight at the ties, loose at both ends, side shoots at
    the top. Returns the objects."""
    rnd = random.Random(seed)
    a, b = Vector(foot), Vector(head)
    ax = (b - a).normalized()
    L = (b - a).length
    u = ax.cross(Vector((0, 1, 0))).normalized()
    v = ax.cross(u)
    out, spots, tight = [], [], []
    for k in range(n):                                             # sunflower packing at the ties: nothing lies in anything
        rr = rad * math.sqrt((k + 0.5) / n)
        spots.append((rr * math.cos(k * 2.39996), rr * math.sin(k * 2.39996)))
    for k, (p, q) in enumerate(spots):
        r0 = rnd.uniform(0.0040, 0.0068)
        l0, l1 = rnd.uniform(-0.03, 0.05), 1.0 + rnd.uniform(-0.16, 0.10)
        ph = rnd.uniform(0, TAU)
        pts = []
        for j in range(8):
            t = l0 + (l1 - l0) * j / 7
            wide = 1 + 1.5 * max(0.0, ties[0] - t) ** 1.2 + 4.2 * max(0.0, t - ties[1]) ** 1.25
            w = 0.010 * min(1.0, abs(t - ties[0]) / 0.2) * min(1.0, abs(t - ties[1]) / 0.2)
            pts.append(a + ax * (L * t) + u * (p * wide + w * math.sin(ph + 5 * t)) + v * (q * wide + w * math.cos(ph * 1.7 + 4 * t)))
        main = W.pole(f'{name}_{k}', pts, r0, r0 * 0.45, mats, seed + 10 * k, sides=5, seg=L / 9, amp=0.0004, age=0.6)
        if k:                                                      # pressed against those laid before it
            t0 = main.data.vertices[0].co.copy()
            try:
                W.settle(main, tight, direction=tuple(-(u * p + v * q)), floor=False, reach_m=0.05, back_m=0.03)
            except RuntimeError:
                pass
            pts = [c_ + (main.data.vertices[0].co - t0) for c_ in pts]
        tight.append(W.tree(main)); out.append(main)
        for h in range(rnd.choice((0, 1, 1, 2))):
            t = rnd.uniform(0.74, 0.95)
            j = min(6, int((t - l0) / (l1 - l0) * 7))
            s = pts[j]
            d = (ax * 0.8 + u * rnd.uniform(-0.8, 0.8) + v * rnd.uniform(-0.8, 0.8)).normalized()
            m = rnd.uniform(0.07, 0.16)
            out.append(W.pole(f'{name}_{k}s{h}', [s, s + d * m * 0.5 + ax * 0.008, s + d * m + ax * 0.026], r0 * 0.55, r0 * 0.25, mats, seed + 10 * k + 1 + h, sides=4, seg=m / 3, amp=0.0002, age=0.6))
    bad = {max(k, key=lambda q: ('s' in q[len(name):], q)) for k in coplanar(out)} | {o.name for o in out if min(p.area for p in o.data.polygons) < 2e-10}
    gone, out = [o for o in out if o.name in bad and 's' in o.name[len(name):]], [o for o in out if not (o.name in bad and 's' in o.name[len(name):])]
    drop_objects(gone)                                             # a side shoot that lies on another one
    low = min(vx.co.z for o in out for vx in o.data.vertices)
    for o in out:
        W.xform(o, Matrix.Translation((0, 0, -low)))
    trees = [W.tree(o) for o in out]
    for j, t in enumerate(ties):
        c = a + ax * (L * t) - Vector((0, 0, low))
        out += K.collar(f'{name}_Tie{j}', c, ax, rad + 0.006, trees + list(solids), turns=2, r=r_rope, seed=seed + 900 + j, mat=rope, knot=-v if v.y > 0 else v).out
    return out


# ------------------------------------------------------------------------------------------------- the pile
class Pile:
    """The packed firewood of a shed: W.pack() finds the places, every piece is then let down until it touches."""

    def __init__(self, name, mats, rnd, support, posts=(), y=0.0, length=(0.545, 0.605), detail=1.0, shift=(-0.022, 0.018), age=(0.42, 0.24), anchor=None, **shape):
        self.shape = shape                                         # crook, hew: for W.log
        self.anchor = anchor                                       # (y of the even ends, +1 or -1: the side they are on)
        self.woods = list(mats) if isinstance(mats[0], tuple) else [mats]   # one set (split, bark, end) or several: several kinds of tree
        mats = self.woods[0]
        self.name, self.mats, self.rnd, self.y, self.length, self.detail, self.shift, self.age = name, mats, rnd, y, length, detail, shift, age
        self.trees = [(-9, 9, t) for t in support]
        self.posts = list(posts)                                   # (x from, x to, tree)
        self.logs, self.kinds, self.fell, self.thinned, self.sticks, self.jams = [], {}, [], [], [], []

    def place(self, i, poly, R, th, x, z, kind):
        rnd = self.rnd
        L = self.length(x, z, rnd) if callable(self.length) else rnd.uniform(*self.length)
        age, y = min(1.0, max(0.0, rnd.gauss(*self.age))), self.y + rnd.uniform(*self.shift)
        if self.anchor:
            y += self.anchor[0] - self.anchor[1] * L / 2 - self.y
        k0 = len(self.logs)
        for k in (1.0, 0.98, 0.96, 0.93, 0.89):
            for again in range(5):                                 # now and then two cracks meet and the end cannot be closed: other cracks
                try:
                    o = W.log(f'{self.name}_{k0:03d}', poly, R, L, self.woods[(k0 * 7 + k0 // 3) % len(self.woods)], 1000 + 5000 * again + k0 + 7 * len(self.name) + sum(map(ord, self.name)), age=age, detail=self.detail, **self.shape)
                    break
                except AssertionError:
                    if again == 4:
                        raise
            W.xform(o, Matrix.Translation((x, y, z + 0.004)) @ Matrix.Rotation(-th, 4, 'Y'))
            xs, zs = [v.co.x for v in o.data.vertices], [v.co.z for v in o.data.vertices]
            if k < 1.0:
                c0 = Vector(((min(xs) + max(xs)) / 2, 0, (min(zs) + max(zs)) / 2))
                W.xform(o, Matrix.Translation(c0) @ Matrix.Diagonal((k, 1, k, 1)) @ Matrix.Translation(-c0))
            lo, hi = min(xs) - 0.004, max(xs) + 0.004
            near = [t for p, q, t in self.trees + self.posts if p < hi and q > lo]
            try:
                sank = W.settle(o, near, reach_m=0.16, keep=0.0004) - 0.004
            except RuntimeError:
                sank = -1.0
            if sank > -0.010:
                break
            self.thinned.append(k0)
            bpy.data.objects.remove(o, do_unlink=True)
            if k == 0.89:
                self.jams.append((kind, round(x, 3), round(z, 3)))
                return None
        self.trees.append((lo, hi, W.tree(o)))
        self.logs.append(o); self.fell.append(sank); self.kinds[kind] = self.kinds.get(kind, 0) + 1
        return sank

    def fill(self, x0, x1, z0, top, pool, seed, big=None, share=0.0, **kw):
        return W.pack(x0, x1, z0, top, pool, seed, self.place, big=big, share=share, **kw)

    def close(self):
        """The pile was laid with 0.4 mm of air: a little growth closes every contact."""
        for o in self.logs:
            nn = [v.normal.copy() for v in o.data.vertices]
            for v, d in zip(o.data.vertices, nn):
                v.co += d * 0.0008
            o.data.update()

    def stop_gaps(self, x0, x1, z0, z1, support=(), y_from=(0.0, 0.09), y_to=(0.225, 0.282), y_mid=0.0, most=420, wide_gap=0.00022):
        """Thin split sticks pushed into the gaps from behind, so one does not look through the pile; one that is wider than
        wide_gap (m2) is filled right to the front."""
        rnd, lt = self.rnd, [W.tree(o) for o in self.logs] + list(support)
        for i, poly in enumerate(W.gaps(self.logs, x0, x1, z0, z1, y_mid=y_mid, most=most)):
            c = [sum(p[k] for p in poly) / len(poly) for k in (0, 1)]
            area = abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1]))) / 2
            ya, yb, ag = rnd.uniform(*y_from), rnd.uniform(*y_to), rnd.uniform(0.3, 0.8)
            if area > wide_gap:
                ya = rnd.uniform(-0.235, -0.150)
            for k in (1.0, 0.92, 0.84, 0.74, 0.62):
                o = W.kindling(f'{self.name}_K{i:03d}', [(c[0] + (p[0] - c[0]) * k, c[1] + (p[1] - c[1]) * k) for p in poly], ya, yb, self.mats, 3000 + i, age=ag)
                try:
                    W.settle(o, lt, reach_m=0.05, back_m=0.003)
                    break
                except RuntimeError:
                    bpy.data.objects.remove(o, do_unlink=True)
            else:
                continue
            lt.append(W.tree(o)); self.sticks.append(o)
        while True:                                                # two sticks side by side in one plane: the later one goes
            bad = {max(k) for k in coplanar(self.logs + self.sticks)}
            if not bad:
                break
            gone, self.sticks = [o for o in self.sticks if o.name in bad], [o for o in self.sticks if o.name not in bad]
            drop_objects(gone)

    def facts(self):
        f = self.fell
        return {'logs': len(self.logs), 'sticks': len(self.sticks), 'kinds': self.kinds, 'thinned': self.thinned,
                'fell_mm': [round(1000 * min(f), 1), round(1000 * sum(f) / len(f), 1), round(1000 * max(f), 1)]}
