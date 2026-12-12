"""Climbing bean vine on a bamboo fence (QP04b Vine_A / Vine_B): twining stems, trifoliate leaves cut to the leaflet outline
(each leaflet is a bent grid folded along its midrib, its UVs laid over the scanned leaf of Leaf001, so the veins of the
scan follow the leaflet), small white-lilac pea flowers and hanging green pods.

Point attributes for the export (see build_qp_export.finish_attrs): wind (0 at the stem foot, up to 1 at the leaf tips),
phase (per leaf / cluster), shade (grey 0.78 low and inside ... 1.0 high and outside), tone (per leaf colour), yel (a
few yellowing leaves). No alpha cards: every leaf is real geometry.
"""
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, noise

import qp_scan as S
import qp_bamboo as Q

TAU = 2 * math.pi
# the left leaf of Leaf001 (Opacity bounds, 2K): u 0.048-0.460, v 0.137 (stalk end) - 0.896 (tip)
LEAF_U, LEAF_HW = 0.254, 0.198
LEAF_V0, LEAF_V1 = 0.150, 0.885


def leaf_mat(name='M_QP_BeanLeaf'):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, N, L, B = Q.new_mat(name)
    t = S.pbr(N, L, 'Leaf001', Q.uvmap(N, 'ScanUV'), keys=('Color', 'Roughness', 'Displacement'))
    tone = Q.attr(N, 'tone')
    yel = Q.attr(N, 'yel')
    c = Q.huesat(N, L, t['Color'], hue=0.50, sat=1.05, val=0.78)
    # older leaves (tone low) darker and bluer, young ones (tone high) lighter and yellower
    c = Q.mix(N, L, 1.0, c, Q.mix(N, L, tone, (0.72, 0.80, 0.78), (1.15, 1.12, 0.92)), 'MULTIPLY')
    c = Q.mix(N, L, Q.mth(N, L, 'MULTIPLY', yel, 0.85), c, (0.70, 0.58, 0.22))
    loc = N.new('ShaderNodeTexCoord').outputs['Object']
    blot = Q.nz(N, L, loc, 60.0, detail=4.0, rough=0.6)
    c = Q.mix(N, L, Q.mth(N, L, 'MULTIPLY', Q.fac_ramp(N, L, blot, 0.62, 0.72), 0.5), c, (0.42, 0.36, 0.18))
    L.new(c, B.inputs['Base Color'])
    L.new(Q.mth(N, L, 'ADD', 0.45, Q.mth(N, L, 'MULTIPLY', S.to_fac(N, L, t['Roughness']), 0.2)), B.inputs['Roughness'])
    L.new(Q.bump(N, L, S.to_fac(N, L, t['Displacement']), strength=0.35, dist=0.0006), B.inputs['Normal'])
    m.use_backface_culling = False
    return m


def stem_mat(name='M_QP_BeanStem'):
    """Green to brown twining stem, fine hairs as a light speckle."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, N, L, B = Q.new_mat(name)
    loc = Q.uvmap(N, 'LocUV')
    gz = Q.attr(N, 'gz')
    n1 = Q.nz(N, L, Q.vec_scale(N, L, loc, 200.0, 30.0), 1.0, detail=4.0, rough=0.6)
    c = Q.ramp(N, L, n1, [(0.3, (0.27, 0.36, 0.12)), (0.7, (0.38, 0.48, 0.17))])
    c = Q.mix(N, L, Q.mth(N, L, 'SUBTRACT', 1.0, Q.fac_ramp(N, L, gz, 0.05, 0.5)), c, (0.30, 0.24, 0.13))
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.6
    L.new(Q.bump(N, L, n1, strength=0.3, dist=0.0005), B.inputs['Normal'])
    return m


def pod_mat(name='M_QP_BeanPod'):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, N, L, B = Q.new_mat(name)
    loc = Q.uvmap(N, 'LocUV')
    tone = Q.attr(N, 'tone')
    n1 = Q.nz(N, L, Q.vec_scale(N, L, loc, 300.0, 300.0), 1.0, detail=3.0, rough=0.6)
    c = Q.ramp(N, L, n1, [(0.35, (0.24, 0.36, 0.10)), (0.65, (0.32, 0.46, 0.14))])
    c = Q.mix(N, L, Q.mth(N, L, 'MULTIPLY', tone, 0.6), c, (0.46, 0.48, 0.20))
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.5
    L.new(Q.bump(N, L, n1, strength=0.2, dist=0.0004), B.inputs['Normal'])
    return m


def flower_mat(name='M_QP_BeanFlower'):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, N, L, B = Q.new_mat(name)
    tone = Q.attr(N, 'tone')
    loc = Q.uvmap(N, 'LocUV')
    v = Q.nz(N, L, Q.vec_scale(N, L, loc, 80.0, 80.0), 1.0, detail=2.0)
    c = Q.mix(N, L, tone, (0.86, 0.84, 0.90), (0.66, 0.52, 0.78))
    c = Q.mix(N, L, 1.0, c, Q.ramp(N, L, v, [(0.3, (0.9, 0.9, 0.9)), (0.7, (1.0, 1.0, 1.0))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.55
    m.use_backface_culling = False
    return m


def _set(M, v, **kw):
    for k, x in kw.items():
        if k not in M.lay:
            M.lay[k] = M.bm.verts.layers.float.new(k)
        v[M.lay[k]] = x


def tube_path(M, pts, r0, r1, sides=6, wind0=0.1, wind1=0.4, phase=0.0, shade=0.9):
    """A tapering tube along pts into the Mesh M (stems, petioles, pods)."""
    n = len(pts)
    rings = []
    prev = None
    acc = 0.0
    for k in range(n):
        t = (pts[min(k + 1, n - 1)] - pts[max(k - 1, 0)]).normalized()
        if prev is None:
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            nn = ref.cross(t).normalized()
        else:
            nn = (prev - t * prev.dot(t)).normalized()
        prev = nn
        bb = t.cross(nn)
        f = k / max(n - 1, 1)
        r = r0 + (r1 - r0) * f
        if k:
            acc += (pts[k] - pts[k - 1]).length
        ring = []
        for j in range(sides):
            v = M.vert(pts[k] + (nn * math.cos(TAU * j / sides) + bb * math.sin(TAU * j / sides)) * r)
            _set(M, v, wind=wind0 + (wind1 - wind0) * f, phase=phase, shade=shade, tone=0.5)
            ring.append((v, acc))
        rings.append(ring)
    for k in range(n - 1):
        for j in range(sides):
            j2 = (j + 1) % sides
            a, b_, c, d = rings[k][j], rings[k][j2], rings[k + 1][j2], rings[k + 1][j]
            M.face([a[0], b_[0], c[0], d[0]], loc=[(j * 0.004, a[1]), ((j + 1) * 0.004, b_[1]), ((j + 1) * 0.004, c[1]), (j * 0.004, d[1])],
                   scan=[(0.5, 0.5)] * 4)
    for k, rev in ((0, True), (n - 1, False)):   # closed ends
        c = M.vert(pts[k])
        _set(M, c, wind=wind0 if k == 0 else wind1, phase=phase, shade=shade, tone=0.5)
        for j in range(sides):
            vs = [rings[k][j][0], rings[k][(j + 1) % sides][0], c]
            M.face(vs[::-1] if rev else vs, loc=[(0, 0)] * 3, scan=[(0.5, 0.5)] * 3)


def leaflet(M, base, d_len, d_side, up, length, width, fold=0.25, droop=0.25, twist=0.0, tone=0.5, yel=0.0, phase=0.0,
            shade=1.0, wind=0.9, hole=None, nl=7, nw=5):
    """One leaflet: an ovate, pointed grid from `base` along d_len, its face normal ~`up`, folded along the midrib,
    the tip drooping. UVs onto the left leaf of Leaf001 (stalk end at the base)."""
    d_len, d_side, up = d_len.normalized(), d_side.normalized(), up.normalized()
    rows = []
    for i in range(nl + 1):
        t = i / nl
        hw = width / 2 * (math.sin(math.pi * min(t * 1.08, 1.0) ** 0.75) * (1 - 0.15 * t))   # ovate, pointed tip
        hw = max(hw, 0.0006)
        row = []
        for j in range(nw):
            s = -1 + 2 * j / (nw - 1)
            p = base + d_len * (t * length) + d_side * (s * hw)
            p += up * (abs(s) * hw * fold)                       # folded up along the midrib
            p -= up * (droop * length * t * t)                   # tip droops
            p += up * (twist * s * hw * t)
            v = M.vert(p)
            _set(M, v, wind=wind * (0.55 + 0.45 * t), phase=phase, shade=shade, tone=tone, yel=yel)
            tex_hw = LEAF_HW * (math.sin(math.pi * min(t * 1.02, 1.0) ** 0.75) * (1 - 0.12 * t)) * 0.9
            row.append((v, (LEAF_U + s * tex_hw, LEAF_V0 + (LEAF_V1 - LEAF_V0) * t)))
        rows.append(row)
    for i in (0, nl):   # the stalk end and the tip are single points, not rows of coincident vertices
        mid = rows[i][nw // 2]
        rows[i] = [mid] * nw
    for i in range(nl):
        for j in range(nw - 1):
            if hole and hole[0] == i and hole[1] == j:
                continue    # an insect hole
            q = [rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]]
            lc = [(j * 0.01, i * 0.01), ((j + 1) * 0.01, i * 0.01), ((j + 1) * 0.01, (i + 1) * 0.01), (j * 0.01, (i + 1) * 0.01)]
            keep = [k for k in range(4) if all(q[k][0] is not q[m][0] for m in range(k))]
            if len(keep) < 3:
                continue
            M.face([q[k][0] for k in keep], scan=[q[k][1] for k in keep], loc=[lc[k] for k in keep])


def leaf_up(rnd):
    up = Vector((0, 0, 1)).lerp(-Vector((0, 1, 0)), 0.55).normalized()   # facing up and out to the front
    return (up + Vector((rnd.uniform(-0.3, 0.3), 0, rnd.uniform(-0.15, 0.15)))).normalized()


def trifoliate(M, at, out, rnd, size=1.0, tone=0.5, yel=0.0, shade=1.0, phase=0.0, up=None):
    """A bean leaf: a petiole from the stem point `at` towards `out`, then three leaflets."""
    out = out.normalized()
    pl = rnd.uniform(0.05, 0.08) * size
    mid = at + out * pl * 0.5 + Vector((0, 0, pl * 0.15))
    tip = at + out * pl + Vector((0, 0, pl * 0.05))
    tube_path(M, [at, mid, tip], 0.0018, 0.0012, sides=4, wind0=0.5, wind1=0.75, phase=phase, shade=shade)
    if up is None:
        up = leaf_up(rnd)
    side = out.cross(up).normalized()
    L = rnd.uniform(0.065, 0.09) * size
    hole = (rnd.randrange(2, 5), rnd.randrange(1, 3)) if rnd.random() < 0.15 else None
    base = tip + out * 0.0015   # just off the stalk's end, so the stalk's faces never lie on the leaf
    leaflet(M, base, out, side, up, L, L * 0.62, droop=rnd.uniform(0.15, 0.35), twist=rnd.uniform(-0.2, 0.2), tone=tone,
            yel=yel, phase=phase, shade=shade, hole=hole)
    for sgn in (-1, 1):   # the side leaflets tilt away from the terminal one's plane, so they never lie flat on it
        d = (out * 0.35 + side * sgn).normalized()
        up2 = (Matrix.Rotation(math.radians(sgn * rnd.uniform(18, 30)), 3, d) @ up).normalized()
        leaflet(M, base + up * (0.0012 * sgn), d, out * -sgn, up2, L * 0.82, L * 0.5, droop=rnd.uniform(0.15, 0.3),
                twist=rnd.uniform(-0.3, 0.3), tone=tone, yel=yel, phase=phase + 0.05 * sgn, shade=shade)


def pod(M, at, rnd, tone=0.3, phase=0.0, shade=0.9):
    """A hanging green bean pod, 10-15 cm, slightly curved, flattened, with seed bumps."""
    L = rnd.uniform(0.10, 0.15)
    d = Vector((rnd.uniform(-0.25, 0.25), rnd.uniform(-0.3, -0.05), -1)).normalized()
    side = d.cross(Vector((0, 0, 1))).normalized() if abs(d.z) < 0.99 else Vector((1, 0, 0))
    pts = [at + d * (L * i / 10) + side * (0.02 * L * 10 * (i / 10) ** 2 * rnd.uniform(0.5, 1.0)) for i in range(11)]
    n = len(pts)
    rings = []
    for k in range(n):
        f = k / (n - 1)
        t = (pts[min(k + 1, n - 1)] - pts[max(k - 1, 0)]).normalized()
        nn = side - t * side.dot(t)
        nn.normalize()
        bb = t.cross(nn)
        w = 0.0082 * math.sin(math.pi * min(max(f, 0.06), 0.97)) ** 0.5 * (1 + 0.15 * math.sin(f * 7 * math.pi))
        ring = []
        for j in range(8):
            q = TAU * j / 8
            v = M.vert(pts[k] + nn * math.cos(q) * w + bb * math.sin(q) * w * 0.62)
            _set(M, v, wind=0.6 + 0.2 * f, phase=phase, shade=shade, tone=tone)
            ring.append(v)
        rings.append(ring)
    for k in range(n - 1):
        for j in range(8):
            j2 = (j + 1) % 8
            M.face([rings[k][j], rings[k][j2], rings[k + 1][j2], rings[k + 1][j]],
                   loc=[(j * 0.003, k * 0.012), ((j + 1) * 0.003, k * 0.012), ((j + 1) * 0.003, (k + 1) * 0.012), (j * 0.003, (k + 1) * 0.012)],
                   scan=[(0.5, 0.5)] * 4)
    for k, rev in ((0, True), (n - 1, False)):
        c = M.vert(pts[k] + (pts[k] - pts[max(k - 1, 0) if k else 1]).normalized() * 0.004 * (1 if k else -1))
        _set(M, c, wind=0.8, phase=phase, shade=shade, tone=tone)
        for j in range(8):
            vs = [rings[k][j], rings[k][(j + 1) % 8], c]
            M.face(vs[::-1] if rev else vs, loc=[(0, 0)] * 3, scan=[(0.5, 0.5)] * 3)


def flower(M, at, rnd, phase=0.0, shade=1.0):
    """A small pea flower (about 1.5 cm): an upright rounded standard and two wings, white to pale lilac."""
    tone = rnd.random()
    face = Vector((rnd.uniform(-0.4, 0.4), -1, rnd.uniform(-0.2, 0.3))).normalized()
    up = Vector((0, 0, 1))
    side = face.cross(up).normalized()
    up = side.cross(face).normalized()

    def petal(c, d_up, d_side, nrm, h, w, cup):
        rows = []
        for i in range(4):
            t = i / 3
            hw = w / 2 * math.sin(math.pi * (0.15 + 0.85 * t)) ** 0.6
            row = []
            for j in range(4):
                s = -1 + 2 * j / 3
                p = c + d_up * (t * h) + d_side * (s * hw) + nrm * (cup * (s * s) * hw + 0.002 * t)
                v = M.vert(p)
                _set(M, v, wind=0.9, phase=phase, shade=shade, tone=tone)
                row.append(v)
            rows.append(row)
        for i in range(3):
            for j in range(3):
                M.face([rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]],
                       loc=[(j * 0.01, i * 0.01), ((j + 1) * 0.01, i * 0.01), ((j + 1) * 0.01, (i + 1) * 0.01), (j * 0.01, (i + 1) * 0.01)],
                       scan=[(0.5, 0.5)] * 4)
    petal(at, up, side, face, 0.014, 0.015, 0.5)                       # standard
    for sgn in (-1, 1):
        petal(at + face * 0.0012, (face * 0.8 + side * sgn * 0.3 - up * 0.2).normalized(), up, side * sgn, 0.010, 0.007, 0.4)


def helix_up(c, axis_r, z0, z1, turns, phase0=0.0, wob=0.004, rnd=None):
    """Points of a stem twining up round a vertical member centred at c (x, y) of radius axis_r."""
    pts = []
    n = max(8, int(turns * 16))
    for i in range(n + 1):
        f = i / n
        q = phase0 + TAU * turns * f
        rr = axis_r + 0.003 + (rnd.uniform(0, wob) if rnd else 0)
        pts.append(Vector((c[0] + rr * math.cos(q), c[1] + rr * math.sin(q), z0 + (z1 - z0) * f)))
    return pts


def wander(p0, p1, n, amp, rnd, lift=0.0):
    """A stem from p0 to p1 that wanders a little (and arches up by `lift` in the middle)."""
    pts = []
    for i in range(n + 1):
        f = i / n
        p = p0.lerp(p1, f)
        p += Vector((noise.noise(Vector((f * 3, 1.3, rnd.random()))) * amp, -abs(noise.noise(Vector((f * 3, 7.1, 0.0)))) * amp * 0.5,
                     noise.noise(Vector((f * 3, 4.2, 0.0))) * amp + lift * math.sin(math.pi * f)))
        pts.append(p)
    return pts


def vine(tag, stems, rnd, leaf_every=0.11, pods=6, flowers=7, yellow=2, leaf_size=1.0):
    """Build the vine from a list of stem polylines (each: list of Vectors from the foot upwards). Leaves at nodes along
    every stem, pods and flowers at some nodes. Returns the objects (stems+pods / leaves / flowers, three materials)."""
    Ms = Q.Mesh()
    Ml = Q.Mesh()
    Mf = Q.Mesh()
    nodes = []
    ztop = max(p.z for s in stems for p in s)
    def chaikin(pts, it=2):   # round the corners where a stem changes lattice line (a sharp fold makes the tube cross itself)
        for _ in range(it):
            q = [pts[0]]
            for a_, b_ in zip(pts, pts[1:]):
                q += [a_.lerp(b_, 0.25), a_.lerp(b_, 0.75)]
            q.append(pts[-1])
            pts = q
        return pts
    stems = [chaikin(st) for st in stems]
    for si, pts in enumerate(stems):
        acc = [0.0]
        for k in range(1, len(pts)):
            acc.append(acc[-1] + (pts[k] - pts[k - 1]).length)
        tot = acc[-1]
        r0 = 0.0042 if si == 0 else 0.0032
        tube_path(Ms, pts, r0, 0.0014, sides=6, wind0=0.05 if si == 0 else 0.25, wind1=0.7,
                  phase=rnd.random(), shade=0.85)
        s = rnd.uniform(0.05, 0.1)
        while s < tot - 0.03:
            k = next(i for i in range(1, len(acc)) if acc[i] >= s)
            f = (s - acc[k - 1]) / max(acc[k] - acc[k - 1], 1e-9)
            p = pts[k - 1].lerp(pts[k], f)
            nodes.append((p, (pts[k] - pts[k - 1]).normalized(), s / tot, si))
            s += leaf_every * rnd.uniform(0.75, 1.25)
    rnd.shuffle(nodes)
    ylw = set(range(yellow))
    # pods first (hanging from a short stalk below a node), then the leaves keep clear of stems and pods
    avoid = [q for st in stems for q in st[::3]]
    k = 0
    for (p, t, f, si) in nodes[yellow:]:
        if k < pods and 0.2 < p.z < ztop - 0.08:
            stalk = [p, p + Vector((0, -0.004, -0.008)), p + Vector((0, -0.006, -0.016))]
            tube_path(Ms, stalk, 0.0014, 0.0012, sides=4, wind0=0.5, wind1=0.6, phase=0.0, shade=0.85)
            pod(Ms, stalk[-1], rnd, tone=rnd.random(), phase=rnd.random(), shade=0.8 + 0.2 * p.z / ztop)
            avoid += [stalk[-1] + Vector((0, -0.01, -0.025 * j)) for j in range(7)]
            k += 1
    placed = []   # (leaf centre, leaf normal): a new leaf that would lie flat on another one, a stem or a pod is turned away
    for i, (p, t, f, si) in enumerate(nodes):
        hz = p.z / ztop
        shade = 0.78 + 0.22 * hz
        size = leaf_size * rnd.uniform(0.85, 1.15) * (0.8 + 0.3 * (1 - hz))
        for _ in range(16):
            out = Vector((rnd.uniform(-1, 1), -rnd.uniform(0.6, 1.4), rnd.uniform(-0.1, 0.5)))
            up = leaf_up(rnd)
            c = p + out.normalized() * 0.12 * size
            if all((c - q).length > 0.06 * size or abs(up.dot(n)) < 0.94 for q, n in placed) and \
                    all((c - q).length > 0.04 for q in avoid):
                break
        placed.append((c, up))
        trifoliate(Ml, p, out, rnd, size=size, tone=min(1.0, 0.15 + hz * 0.7 + rnd.uniform(-0.1, 0.1)),
                   yel=1.0 if i in ylw and hz < 0.5 else 0.0, shade=shade, phase=rnd.random(), up=up)
    k = 0
    for (p, t, f, si) in nodes[::-1]:
        if k < flowers and p.z > 0.35:
            for j in range(rnd.randint(1, 3)):   # each flower on its own short stalk from the node
                fa = p + Vector((rnd.uniform(-0.01, 0.01), -0.02 - 0.012 * j, 0.012 * j))
                tube_path(Ms, [p, p.lerp(fa, 0.5) + Vector((0, 0, 0.004)), fa], 0.0011, 0.0009, sides=4, wind0=0.6, wind1=0.8,
                          phase=0.0, shade=0.9)
                flower(Mf, fa, rnd, phase=rnd.random())
            k += 1
    prune_leaflets(Ml, [Ms.bm, Mf.bm])
    return [Ms.obj(f'{tag}_VineStems', stem_mat()), Ml.obj(f'{tag}_VineLeaves', leaf_mat()),
            Mf.obj(f'{tag}_VineFlowers', flower_mat())]


def prune_leaflets(Ml, others, eps=0.0013):
    """Remove every leaflet that lies flat on a stem, pod, flower or another leaflet within `eps` (a whole leaflet, so no
    loose scraps are left): such faces would flicker in the engine."""
    from mathutils.bvhtree import BVHTree
    bm = Ml.bm
    bm.faces.ensure_lookup_table()
    bm.normal_update()
    for o in others:
        o.normal_update()
    trees = [BVHTree.FromBMesh(o) for o in others]
    selft = BVHTree.FromBMesh(bm)
    # leaflet islands
    island = {}
    for f0 in bm.faces:
        if f0 in island:
            continue
        stack, gid = [f0], f0.index
        island[f0] = gid
        while stack:
            f = stack.pop()
            for e in f.edges:
                for g in e.link_faces:
                    if g not in island:
                        island[g] = gid
                        stack.append(g)
    kill = set()
    for f in bm.faces:
        n = f.normal
        if n.length < 0.5 or island[f] in kill:
            continue
        c = f.calc_center_median()
        for pt in [c] + [c.lerp(v.co, 0.6) for v in f.verts]:
            hit = any(abs(n.dot(nn)) > 0.997 for t in trees for (_, nn, _, _) in t.find_nearest_range(pt, eps) if nn is not None)
            if not hit:
                for (_, nn, idx, _) in selft.find_nearest_range(pt, eps):
                    g = bm.faces[idx]
                    if island[g] != island[f] and abs(n.dot(g.normal)) > 0.997 and island[g] not in kill:
                        hit = True
                        break
            if hit:
                kill.add(island[f])
                break
    for o in others:   # and from the other side: a small stem face lying on a big leaflet
        for g in o.faces:
            n = g.normal
            if n.length < 0.5:
                continue
            c = g.calc_center_median()
            for pt in [c] + [c.lerp(v.co, 0.6) for v in g.verts]:
                for (_, nn, idx, _) in selft.find_nearest_range(pt, eps):
                    if nn is not None and abs(n.dot(nn)) > 0.997:
                        kill.add(island[bm.faces[idx]])
    if kill:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if island[f] in kill], context='FACES')
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context='VERTS')
    print('QP_PRUNE leaflets removed', len(kill))
