"""Last pass over a piece made of many small loose parts (leaves, twigs, torn fibres, shards): two parts whose faces lie
in one plane flicker in the engine, and a part that touches nothing hangs in the air. tidy() nudges the smaller part of
each such pair 1.6 mm apart and moves a loose one onto its nearest neighbour, until both lists are empty.
"""
import random
import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import intersect_point_tri


def _read(objs):
    V, T, I, own = [], [], [], []   # world verts, tris, island of each tri, (object, vert index) of each vert
    isl_verts, isl_obj = [], []
    for o in objs:
        me, mw, b = o.data, o.matrix_world, len(V)
        me.calc_loop_triangles()
        par = list(range(len(me.vertices)))

        def find(a):
            while par[a] != a:
                par[a] = par[par[a]]
                a = par[a]
            return a
        for e in me.edges:
            x, y = find(e.vertices[0]), find(e.vertices[1])
            if x != y:
                par[x] = y
        ids = {}
        for v in me.vertices:
            V.append(mw @ v.co); own.append((o, v.index))
            r = find(v.index)
            if r not in ids:
                ids[r] = len(isl_verts); isl_verts.append([]); isl_obj.append(o)
            isl_verts[ids[r]].append(b + v.index)
        for t in me.loop_triangles:
            T.append(tuple(b + i for i in t.vertices)); I.append(ids[find(t.vertices[0])])
    return V, T, I, own, isl_verts, isl_obj


def tidy(objs, eps=0.001, step=0.0021, reach=0.05, rounds=22, max_verts=900, fix_floating=True, fixed=()):
    """Only parts of at most max_verts vertices are ever moved, never those of objects whose name holds one of `fixed`. Returns (pairs left, loose parts left)."""
    objs = [o for o in objs if o.type == 'MESH' and len(o.data.polygons)]
    for o in objs:   # fixed triangles first, so what is checked here is what gets exported; slivers out
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bmesh.ops.dissolve_degenerate(bm, dist=2e-5, edges=bm.edges[:])
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        bm.to_mesh(o.data); bm.free()
    rng = random.Random(5)
    left = (0, 0)
    for rd in range(rounds + 1):
        bpy.context.view_layer.update()
        V, T, I, own, iv, io = _read(objs)
        bvh = BVHTree.FromPolygons(V, T, epsilon=0.0)
        N = []
        for a, b, c in T:
            n = (V[b] - V[a]).cross(V[c] - V[a])
            N.append(n.normalized() if n.length > 1e-12 else None)
        if rd == 0:
            floor = min(p.z for p in V)
        push, bent, pairs = {}, set(), 0
        for ti, t in enumerate(T):
            n = N[ti]
            if n is None:
                continue
            a, b, c = (V[i] for i in t)
            m = (a + b + c) / 3
            for p in (m, m.lerp(a, 0.6), m.lerp(b, 0.6), m.lerp(c, 0.6)):
                for _co, _n, tj, _d in bvh.find_nearest_range(p, eps * 1.6):
                    if tj is None or tj == ti or N[tj] is None or abs(n.dot(N[tj])) < 0.9984 or set(t) & set(T[tj]):
                        continue
                    q = p - N[tj] * N[tj].dot(p - V[T[tj][0]])
                    A, B_, C = (V[i] for i in T[tj])
                    g = (A + B_ + C) / 3
                    if intersect_point_tri(q, *(g + (v - g) * 1.02 for v in (A, B_, C))) is None:
                        continue
                    if n.dot(N[tj]) > 0:
                        pairs += 1
                        if I[tj] == I[ti]:   # one part folded onto itself: bend that face out of the other's plane
                            bent.add(ti)
                            continue
                        free = [q for q in (ti, tj) if len(iv[I[q]]) <= max_verts and not any(f in io[I[q]].name for f in fixed)]
                        if free:
                            k = min(free, key=lambda q: len(iv[I[q]]))
                            push.setdefault(I[k], N[k] * rng.choice((-1, 1)))
        loose = {}
        if fix_floating and len(iv) > 1:
            for k, vs in enumerate(iv):
                if len(vs) > max_verts or any(f in io[k].name for f in fixed):
                    continue
                best = None
                sample = vs if len(vs) <= 40 else rng.sample(vs, 40)
                for i in sample:
                    for co, _n, tj, d in bvh.find_nearest_range(V[i], reach):
                        if I[tj] != k and (best is None or d < best[0]):
                            best = (d, co - V[i])
                            if d < 0.0008:
                                break
                    if best and best[0] < 0.0008:
                        break
                if best and best[0] > 0.0017 and not _inside(bvh, V, I, k, vs):
                    loose[k] = best[1]
        left = (pairs, len(loose))
        if rd == rounds or not (push or loose or bent):
            break
        for k in set(push) | set(loose):
            d = loose[k] * (1.0 + 0.0008 / max(loose[k].length, 1e-6)) if k in loose else push[k] * step * rng.uniform(1.0, 1.5) * (1.0 + 0.15 * rd)
            if min(V[i].z for i in iv[k]) + d.z < floor:   # never under the piece's own foot
                d.z = abs(d.z)
            for i in iv[k]:
                o, vi = own[i]
                o.data.vertices[vi].co = o.matrix_world.inverted() @ (V[i] + d)
        for ti in bent:
            for i in T[ti]:
                if I[ti] not in push and I[ti] not in loose:
                    o, vi = own[i]
                    o.data.vertices[vi].co += Vector([rng.uniform(-1, 1) for _ in range(3)]).normalized() * 0.0013
        for o in objs:
            o.data.update()
    return left


def _inside(bvh, V, I, k, vs):
    """Is this part buried in another one? An odd number of walls three ways out; one way alone is fooled by a single-sided leaf overhead."""
    p = sum((V[i] for i in vs), Vector()) / len(vs)
    for d in (Vector((0.013, 0.021, 1.0)), Vector((1.0, 0.017, 0.031)), Vector((-0.6, -0.8, 0.05)).normalized()):
        hits, o = 0, p.copy()
        for _ in range(24):
            co, _n, tj, _d = bvh.ray_cast(o, d)
            if co is None:
                break
            hits += I[tj] != k
            o = co + d * 1e-4
        if hits % 2 == 0:
            return False
    return True
