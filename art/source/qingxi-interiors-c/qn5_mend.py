"""Last touch on a finished LOD0 before its LODs are made: faces that lie in one another within a millimetre (they would flicker) are moved apart, parts
that touch nothing are set down on what is next to them, faces wound the wrong way are turned. Everything moves by millimetres; the UVs stay."""
from collections import Counter, defaultdict
import random
import bpy
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

EPS, TOL = .001, .002


def winding(o):
    """Turn single faces that run against their neighbours; what three faces share is cut loose."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    def bad():
        c = defaultdict(list)
        for f in bm.faces:
            for l in f.loops:
                c[(l.vert.index, l.link_loop_next.vert.index)].append(f)
        return {k: v for k, v in c.items() if len(v) > 1}
    n0 = 0
    for it in range(8):
        bm.verts.index_update(); bm.faces.index_update()
        b = bad()
        n0 = n0 or len(b)
        if not b:
            break
        cnt = Counter(f for v in b.values() for f in v)
        done, cut = set(), []
        for f, c in cnt.most_common():
            if f.index in done or any(e for e in f.edges for g in e.link_faces if g is not f and g.index in done):
                continue
            ok = sum(1 for l in f.loops if len(b.get((l.vert.index, l.link_loop_next.vert.index), ())) < 2 and len(l.edge.link_faces) > 1)
            done.add(f.index)
            if c > ok and it < 4:
                f.normal_flip()
            else:
                cut.append(f)
        if cut:
            for f in cut:
                bmesh.ops.split(bm, geom=[f])
    bm.to_mesh(o.data); bm.free()
    return n0


def open_uv(o):
    """A face squeezed to a line in the atlas gets a hair of width."""
    uv, n = o.data.uv_layers['BakeUV'].data, 0
    for p in o.data.polygons:
        q = [uv[i].uv.copy() for i in p.loop_indices]
        if abs(sum(a.x * b.y - b.x * a.y for a, b in zip(q, q[1:] + q[:1]))) / 2 < 2e-10:
            for k, i in enumerate(p.loop_indices):
                uv[i].uv = q[k] + Vector(((.00006, 0), (0, .00006), (-.00006, 0), (0, -.00006))[k % 4])
            n += 1
    return n


def inside_tri(p, a, b, c, n):
    return all((v - u).cross(p - u).dot(n) >= -1e-9 for u, v in ((a, b), (b, c), (c, a)))


def mend(objs, rounds=40, floor=False, name=''):
    nw = sum(winding(o) for o in objs); nu = sum(open_uv(o) for o in objs if 'BakeUV' in o.data.uv_layers)
    Vs, T, own, E = [], [], [], []
    for o in objs:
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.verts.index_update()
        k = len(Vs)
        Vs += [v.co.copy() for v in bm.verts]; own.append((o, k, len(bm.verts)))
        T += [tuple(k + v.index for v in f.verts) for f in bm.faces]; E += [(k + e.verts[0].index, k + e.verts[1].index) for e in bm.edges]
        bm.free()
    if floor:                                                                                # the lowest 3 cm pressed together so that it stands on z = 0
        lo = min(v.z for v in Vs)
        if -.03 < lo < -.0002:
            for v in Vs:
                if v.z < .03:
                    v.z = (v.z - lo) * .03 / (.03 - lo)
    par = list(range(len(Vs)))
    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i
    for a, b in E:
        a, b = find(a), find(b)
        if a != b:
            par[a] = b
    isl = defaultdict(list)
    for i in range(len(Vs)):
        isl[find(i)].append(i)
    gt = defaultdict(list)
    for ti, t in enumerate(T):
        gt[find(t[0])].append(ti)
    G = [find(t[0]) for t in T]
    size = {}
    for g, q in isl.items():
        lo = [min(Vs[i][k] for i in q) for k in range(3)]; hi = [max(Vs[i][k] for i in q) for k in range(3)]
        size[g] = (Vector(hi) - Vector(lo)).length
    big = max(size, key=size.get)
    moved = defaultdict(float); rng = random.Random(3)
    sets = [set(t) for t in T]
    nrm = lambda t: (Vs[t[1]] - Vs[t[0]]).cross(Vs[t[2]] - Vs[t[0]]).normalized()

    def fights(which, bvh, N):
        out = []
        for ti in which:
            t, n = T[ti], N[ti]
            if n.length < .5:
                continue
            a, b, c = (Vs[i] for i in t); cen = (a + b + c) / 3
            for p in (cen, cen.lerp(a, .6), cen.lerp(b, .6), cen.lerp(c, .6)):
                for _, _, tj, _ in bvh.find_nearest_range(p, EPS * 1.04):
                    if tj is None or tj == ti or sets[ti] & sets[tj]:
                        continue
                    m = N[tj]
                    if n.dot(m) < .9985:
                        continue
                    a2, b2, c2 = (Vs[i] for i in T[tj]); s = m.dot(p - a2)
                    if inside_tri(p - m * s, a2, b2, c2, m):
                        out.append((ti, tj, m, s))
        return out

    n_zf = n_fl = 0; todo = None; left = 0
    for it in range(rounds):
        N = [nrm(t) for t in T]
        bvh = BVHTree.FromPolygons(Vs, T, epsilon=0.0)
        full = todo is None
        fs = fights(range(len(T)) if full else [ti for g in todo for ti in gt[g]], bvh, N)
        if it == 0:
            n_zf = len(fs)
        touched = set()
        for ti, tj, m, s in fs:
            g, h = G[ti], G[tj]
            sg = (1 if s > 0 else -1) if abs(s) > 1e-6 else (1 if ti < tj else -1)
            d = m * sg * (EPS * 1.25 - abs(s))
            if g == h:                                                                       # within one part: the one face gives way
                if ('t', tj) not in touched:
                    touched.add(('t', tj)); touched.add(g)
                    for i in T[tj]:
                        Vs[i] -= d * .6
                continue
            if size[g] > size[h] or g == big:
                g, h, d = h, g, -d
            if g in touched:
                continue
            touched.add(g)
            if it > 5 and size[g] < .16 or it > 18 and size[g] < .3:                          # crowded in: turn it a little instead
                c = sum((Vs[i] for i in isl[g]), Vector()) / len(isl[g])
                ax = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
                R = Matrix.Rotation(rng.choice((-1, 1)) * min(.10, .055 + .004 * it), 3, ax)
                for i in isl[g]:
                    Vs[i] = c + R @ (Vs[i] - c)
            else:
                if it > 14:                                                                  # held between two others: slip out sideways, a little further each time
                    d = d + Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))) * .0006 * (it - 12) ** .5
                for i in isl[g]:
                    Vs[i] += d
            moved[g] += d.length
        touched = {g for g in touched if not isinstance(g, tuple)}
        if not fs or it % 4 == 3:                                                            # does everything touch something?
            bvh = BVHTree.FromPolygons(Vs, T, epsilon=0.0)
            for g in (isl if full or it % 4 == 3 else todo):
                if g == big or not gt[g]:
                    continue
                q = isl[g][::max(1, len(isl[g]) // 400)]
                best = None
                for r in (.002, .006, .02, .06, .15, .30):
                    for i in q:
                        for loc, _, tj, dist in bvh.find_nearest_range(Vs[i], r):
                            if tj is not None and G[tj] != g and (best is None or dist < best[0]):
                                best = (dist, loc - Vs[i])
                                if dist < TOL * .95:
                                    break
                        if best and best[0] < TOL * .95:
                            break
                    if best:
                        break
                if best and best[0] < TOL * .95:
                    continue
                sub = BVHTree.FromPolygons(Vs, [T[t] for t in gt[g]], epsilon=0.0)
                if any(G[j] != g for _, j in sub.overlap(bvh)):
                    continue
                if not best:
                    left += it == 0; continue
                d = best[1] * (1 - .0014 / best[0]); n_fl += 1
                for i in isl[g]:
                    Vs[i] += d
                moved[g] += d.length; touched.add(g)
        if not touched:
            if full:
                break
            todo = None
        else:
            todo = touched
    lo = min(v.z for v in Vs)
    if abs(lo) < .03:                                                                        # what moved below the floor is pressed up again, the rest stays as mended
        for v in Vs:
            if not floor:
                v.z -= lo
            elif v.z < -.0006:
                v.z = -.0006
    for o, k, n in own:
        o.data.vertices.foreach_set('co', [c for v in Vs[k:k + n] for c in v]); o.data.update()
    print('MEND', name, 'winding', nw, 'uv', nu, 'overlaps', n_zf, 'set down', n_fl, 'rounds', it + 1, 'furthest %.1f mm' % (1000 * max(moved.values(), default=0)), 'alone', left, 'left', len(fs))
    for ti, tj, m, s in fs[:6]:
        print('  STUCK', [round(c, 3) for c in sum((Vs[i] for i in T[ti]), Vector()) / 3], 'size %.3f' % size[G[ti]], '/ %.3f' % size[G[tj]], 'n', [round(c, 2) for c in m], '%.2f mm' % (s * 1000))
