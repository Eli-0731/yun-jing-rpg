"""Shared bits for C's 11/28 A1 batch C (yard props) on Josh's village-houses-b kit.

Acc gathers many small surfaces (leaves, stalks, vines, grain) into one mesh, so a row of crops is a handful of objects instead of
hundreds. Every vertex gets a 'cuv' attribute (u across, v along the part), which the leaf / stalk shaders below read.
"""
import math, random
from mathutils import Vector, noise
from ti_core import mesh
from cr_parts import set_attr_list
import ti_mats as tm
import ti_core


def _grain_attrs_with_staves():
    """ti_core.write_grain_attributes gives every part one random tone (part_rand); a staved tub is one mesh, so afterwards each stave
    gets its own value from the list the tub stored on the object (o['stave_rand']), and the staves read as separate boards."""
    _grain_attrs_with_staves.orig()
    for o in ti_core.S['parts']:
        sr = o.get('stave_rand') if o.type == 'MESH' else None
        if sr is not None and len(sr) == len(o.data.vertices):
            o.data.attributes['part_rand'].data.foreach_set('value', list(sr))


if not getattr(ti_core.write_grain_attributes, 'staves', False):
    _grain_attrs_with_staves.orig = ti_core.write_grain_attributes; _grain_attrs_with_staves.staves = True
    ti_core.write_grain_attributes = _grain_attrs_with_staves
    import ti_pipeline; ti_pipeline.write_grain_attributes = _grain_attrs_with_staves


ROW_GRID, ROW_TUBE, ROW_STICK = 1, 2, 3        # 'rowuv' per face (Acc.build rows=True); 0 = the kit's unwrap


def rows_uv():
    """Right after the kit's smart_project (edit mode, every LOD0 object), for the plant parts built with Acc.build(rows=True):
    instead of a scatter of one-face chips (each grown to 3 texels and padded 2.5 - on YP01_04 the chips and their gaps took most of
    the atlas, only 26 % of it held texels), every piece becomes one whole island laid out along its own 'cuv' (u across / around,
    v along), row by row:
    - ROW_GRID (a leaf, a petal, either side): y is the distance along the centre line, x the distance across that row on the
      surface, so the midrib runs straight down the island (a 2-texel rib stays sharp; a freely turned unwrap blurred it) and a
      narrow stalk and a broad blade get the same texel density;
    - ROW_TUBE (a stem, a vine, a scallion blade): opened along u = 0 into one strip, x round the ring, y along it;
    - ROW_STICK (a leaf's thin rim, a thin stem's end cap, the fans closing a scallion blade): no room of its own, its corners take
      the UVs of the island beside it (a rim the side with less weight); spread_zero_uv opens the sliver afterwards.
    Everything after it - average_islands_scale, the 'uvw' weights, packing - runs as before."""
    import bmesh
    import numpy as np
    for o in S['lod0'].values():
        if o.mode != 'EDIT' or 'rowuv' not in o.data.attributes: continue
        bm = bmesh.from_edit_mesh(o.data); lay = bm.faces.layers.float.get('rowuv'); cl = bm.verts.layers.float_vector.get('cuv')
        wl = bm.faces.layers.float.get('uvw'); uvl = bm.loops.layers.uv.active
        if lay is None or cl is None: continue
        kind = {f.index: int(round(f[lay])) for f in bm.faces}
        mark = [f for f in bm.faces if kind[f.index] in (ROW_GRID, ROW_TUBE)]
        par = {}
        def find(i):
            while par[i] != i:
                par[i] = par[par[i]]; i = par[i]
            return i
        for f in mark:
            vs = [v.index for v in f.verts]
            for v in vs: par.setdefault(v, v)
            r0 = find(vs[0])
            for v in vs[1:]:
                rv = find(v)
                if rv != r0: par[rv] = r0
        comps = {}
        for f in mark: comps.setdefault(find(f.verts[0].index), []).append(f)
        U = {}                                   # vertex -> (uv, component) of the island it was laid out in
        cw = {}                                  # component -> its weight, for the rims
        done = skipped = 0
        for k, (ck, faces) in enumerate(comps.items()):
            tube = any(kind[f.index] == ROW_TUBE for f in faces)
            verts = {v.index: v for f in faces for v in f.verts}
            rows = {}
            for v in verts.values(): rows.setdefault(round(v[cl][1], 4), []).append(v)
            if any(len({round(v[cl][0], 4) for v in r}) < len(r) for r in rows.values()):
                skipped += 1; continue           # two pieces welded together: keep the kit's unwrap for them
            X, cen, circ = {}, [], {}
            for key in sorted(rows):
                row = sorted(rows[key], key=lambda v: v[cl][0])
                us = np.array([v[cl][0] for v in row]); P = [v.co.copy() for v in row]
                s = np.concatenate([[0.], np.cumsum([(P[i + 1] - P[i]).length for i in range(len(P) - 1)])])
                if tube:
                    sc = 0.; c = sum(P, Vector()) / len(P); circ[key] = float(s[-1]) + (P[0] - P[-1]).length
                elif len(row) > 1 and us[-1] > us[0]:
                    sc = float(np.interp(.5, us, s)); i = int(np.clip(np.searchsorted(us, .5), 1, len(us) - 1))
                    t = (.5 - us[i - 1]) / max(us[i] - us[i - 1], 1e-9); c = P[i - 1].lerp(P[i], min(max(t, 0.), 1.))
                else:
                    sc = 0.; c = P[0]
                for v, si in zip(row, s): X[v.index] = si - sc
                cen.append((key, c))
            Y, acc = {}, 0.
            for n, (key, c) in enumerate(cen):
                if n: acc += (c - cen[n - 1][1]).length
                Y[key] = acc
            ox = (k % 64) * 2.; oy = (k // 64) * 2.
            for f in faces:
                wrap = tube and any(l.vert[cl][0] > .5 for l in f.loops)
                for l in f.loops:
                    v = l.vert; key = round(v[cl][1], 4); x = X[v.index]
                    if wrap and v[cl][0] < 1e-6: x = circ[key]          # the ring's closing face: the strip's far edge
                    l[uvl].uv = (ox + x, oy + Y[key])
            for v in verts.values(): U[v.index] = ((ox + X[v.index], oy + Y[round(v[cl][1], 4)]), ck)
            cw[ck] = min(f[wl] for f in faces) if wl is not None else 1.
            done += 1
        stuck = 0
        for f in bm.faces:
            if kind[f.index] != ROW_STICK: continue
            ls = list(f.loops); have = [U.get(l.vert.index) for l in ls]
            cs = {h[1] for h in have if h}
            if not cs: continue
            pick = min(cs, key=lambda c: cw.get(c, 1.))
            first = next(h[0] for h in have if h and h[1] == pick)
            for i, l in enumerate(ls):
                h = have[i]
                if h and h[1] == pick: l[uvl].uv = h[0]; continue
                nb = [have[(i - 1) % len(ls)], have[(i + 1) % len(ls)]]
                nb = [q[0] for q in nb if q and q[1] == pick]
                l[uvl].uv = nb[0] if nb else first
            stuck += 1
        bmesh.update_edit_mesh(o.data)
        print('ROW_UV', o.name, done, 'pieces', skipped, 'skipped', stuck, 'stuck on', flush=True)


class _UVOps:
    def __getattr__(self, k):
        import bpy
        f = getattr(bpy.ops.uv, k)
        if k != 'smart_project': return f
        def wrapped(*a, **kw):
            r = f(*a, **kw); rows_uv(); return r
        return wrapped


class _Ops:
    uv = _UVOps()
    def __getattr__(self, k):
        import bpy
        return getattr(bpy.ops, k)


class _Bpy:
    """ti_pipeline's own 'bpy', with bpy.ops.uv.smart_project followed by rows_uv; everything else is the real bpy."""
    ops = _Ops()
    def __getattr__(self, k):
        import bpy
        return getattr(bpy, k)


import ti_pipeline as _tp
if not isinstance(_tp.bpy, _Bpy): _tp.bpy = _Bpy()
from ti_core import S


def smooth(a, b, x):
    t = min(1., max(0., (x - a) / (b - a))) if b != a else float(x >= b)
    return t * t * (3 - 2 * t)


class Acc:
    def __init__(self):
        self.V, self.F, self.C = [], [], []
        self.K = []                      # per face: ROW_GRID / ROW_TUBE / ROW_STICK / 0, for build(rows=True)
        self.hints = []                  # (first vertex, plant centre): where each plant's leaves start, for build(back_w=...)

    def tag(self, kind, since):
        """Faces since index `since` are of this kind (see rows_uv); faces added without a tag stay 0."""
        self.K.extend([0] * (since - len(self.K))); self.K.extend([kind] * (len(self.F) - since))

    def at(self, c):
        """The leaves added from here on belong to the plant standing at c (tells build which leaf side faces out)."""
        self.hints.append((len(self.V), Vector(c)))

    def grid(self, fn, nu, nv, closed_u=False, flip=False):
        """fn(u, v) -> xyz over u, v in [0, 1]."""
        cu = nu if closed_u else nu + 1; b = len(self.V); f0 = len(self.F)
        for j in range(nv + 1):
            for i in range(cu):
                self.V.append(tuple(fn(i / nu, j / nv))); self.C.append((i / nu, j / nv, 0.))
        for j in range(nv):
            for i in range(nu):
                a = b + j * cu + i; c = b + j * cu + (i + 1) % cu
                self.F.append((a + cu, c + cu, c, a) if flip else (a, c, c + cu, a + cu))
        self.tag(ROW_TUBE if closed_u else ROW_GRID, f0)
        return b

    def tube(self, pts, radii, sides=5, cap=True, v0=0., v1=1.):
        """Closed tube through pts (parallel-transport frames), radius per point; a cone tip when the last radius is ~0."""
        pts = [Vector(p) for p in pts]; n = len(pts)
        tans = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
        up = Vector((0, 0, 1)) if abs(tans[0].z) < .9 else Vector((1, 0, 0))
        u = tans[0].cross(up).normalized(); frames = []
        for i in range(n):
            if i:
                u = (u - tans[i] * u.dot(tans[i])).normalized()
            frames.append((u, tans[i].cross(u).normalized()))
        b = len(self.V); f0 = len(self.F)
        for i, (p, (a, c), r) in enumerate(zip(pts, frames, radii)):
            for k in range(sides):
                t = math.tau * k / sides
                self.V.append(tuple(p + (a * math.cos(t) + c * math.sin(t)) * max(r, .0004)))
                self.C.append((k / sides, v0 + (v1 - v0) * i / (n - 1), 0.))
        for i in range(n - 1):
            for k in range(sides):
                j = (k + 1) % sides
                self.F.append((b + i * sides + k, b + i * sides + j, b + (i + 1) * sides + j, b + (i + 1) * sides + k))
        self.tag(ROW_TUBE, f0)
        if cap:
            f1 = len(self.F)
            self.F.append(tuple(b + k for k in range(sides - 1, -1, -1)))
            self.F.append(tuple(b + (n - 1) * sides + k for k in range(sides)))
            if max(radii[0], radii[-1]) < .012: self.tag(ROW_STICK, f1)       # a thin stem's ends: no room of their own
        return b

    def leaf(self, spine, side, width, nu=4, nv=6, cup=0., ruffle=0., seed=0.):
        """A blade along spine(v) (v 0 at the stalk, 1 at the tip), half-width width(v) along the side vector (a Vector or a function
        of v); cup lifts the rims along the blade normal, ruffle waves the rims."""
        def side_at(v): return (side(v) if callable(side) else side).normalized()
        def fn(u, v):
            p = spine(v); s = side_at(v)
            t = (spine(min(v + .02, 1.)) - spine(max(v - .02, 0.))).normalized()
            nrm = s.cross(t).normalized(); x = 2 * u - 1
            w = max(width(v), .0012)
            q = p + s * (x * w) + nrm * (cup * w * x * x + ruffle * x * x * math.sin(v * 23. + seed + x * 3.))
            return q
        return self.grid(fn, nu, nv)

    def build(self, name, mat, solid=None, recalc=False, back_w=None, rim_w=.12, back_mat=None, rows=False, seen_w=1., **kw):
        """back_w (with solid): apply the thickness here and weight the atlas per face ('uvw'): of each leaf face and its copy on the
        other side, the one facing up / out from its plant (see at) keeps full texel density, the other gets back_w, the thin rims
        rim_w. A leaf's hidden side then stops taking half the atlas, and its seen side gets the texels for ribs and veins.
        back_mat (with solid): the copy on the other side gets this material (perilla's burgundy underside).
        rows: lay every leaf / petal / stem out as one whole island along its cuv (see rows_uv); the leaf grids' seen side then
        weighs seen_w in the atlas (a pot's leaves need the texels more than the pot), the rims stick onto the other side."""
        if not self.F: return None
        o = mesh(name, self.V, self.F, mat, smooth=True, solid=solid, **kw)
        if solid and back_mat is not None:
            o.data.materials.append(back_mat); o.modifiers['Thickness'].material_offset = 1
        if recalc:                       # closed solids: let bmesh point every face outward
            import bmesh
            bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
        set_attr_list(o, 'cuv', self.part_ids())
        if solid and (back_w is not None or rows):
            self._weight_sides(o, back_w, rim_w, rows, seen_w)
        elif rows:
            K = self.kinds(); me = o.data
            me.attributes.new('rowuv', 'FLOAT', 'FACE').data.foreach_set('value', [float(k) for k in K])
            me.attributes.new('uvw', 'FLOAT', 'FACE').data.foreach_set('value', [seen_w if k == ROW_GRID else 1. for k in K])
        return o

    def kinds(self):
        return self.K + [0] * (len(self.F) - len(self.K))

    def _weight_sides(self, o, back_w, rim_w, rows=False, seen_w=1.):
        import bpy, bisect
        n = len(self.F)
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        o.modifiers.clear(); o.data = me                    # solidify order: the n original faces, their n copies, then the rims
        P = me.polygons
        if len(P) < 2 * n: return
        starts = [h[0] for h in self.hints]
        M = o.matrix_world
        W = [rim_w] * len(P)
        # one side per whole leaf (a cupped leaf would otherwise flip from face to face): sum each face's vote, area-weighted
        par = list(range(len(self.V)))
        def find(i):
            while par[i] != i:
                par[i] = par[par[i]]; i = par[i]
            return i
        for f in self.F:
            r0 = find(f[0])
            for q in f[1:]:
                rq = find(q)
                if rq != r0: par[rq] = r0
        vote = {}
        for i in range(n):
            a, b = P[i], P[i + n]
            k = bisect.bisect_right(starts, self.F[i][0]) - 1
            d = Vector((0, 0, .7))
            if k >= 0:
                r = M @ a.center - self.hints[k][1]; r.z = 0.
                if r.length > 1e-6: d += r.normalized()
            na, nb = (M.to_3x3() @ a.normal), (M.to_3x3() @ b.normal)
            c = find(self.F[i][0]); vote[c] = vote.get(c, 0.) + (na.dot(d) - nb.dot(d)) * a.area
        other = seen_w if back_w is None else back_w
        seen = [False] * len(P)
        for i in range(n):
            front = back_w is None or vote[find(self.F[i][0])] >= 0
            W[i], W[i + n] = (seen_w, other) if front else (other, seen_w)
            seen[i if front else i + n] = True
        if rows: W[2 * n:] = [other] * (len(P) - 2 * n)            # the rims stick onto the other side's island
        at = me.attributes.new('uvw', 'FLOAT', 'FACE'); at.data.foreach_set('value', W)
        lu = me.attributes.new('leafuv', 'FLOAT', 'FACE'); lu.data.foreach_set('value', [float(x) for x in seen])
        if rows:
            K = self.kinds()
            me.attributes.new('rowuv', 'FLOAT', 'FACE').data.foreach_set('value', [float(k) for k in K] * 2 + [float(ROW_STICK)] * (len(P) - 2 * n))

    def part_ids(self):
        """cuv with z = one random value per connected piece (a leaf, a blade, a petal), so the leaf / stalk shaders can give every
        piece its own tone and age; nothing else reads cuv.z."""
        par = list(range(len(self.V)))
        def find(i):
            while par[i] != i:
                par[i] = par[par[i]]; i = par[i]
            return i
        for f in self.F:
            r0 = find(f[0])
            for k in f[1:]:
                rk = find(k)
                if rk != r0: par[rk] = r0
        ids = {}
        out = []
        for i, (u, v, _) in enumerate(self.C):
            r = find(i)
            if r not in ids: ids[r] = random.Random(r * 7919 + len(self.V)).random()
            out.append((u, v, ids[r]))
        return out


def nz(x, y, z=0., s=1.):
    return noise.noise(Vector((x * s, y * s, z * s)))


# ------------------------------------------------------------------ materials (on the kit's node helper, read 'cuv')
def _piece_tone(g, col, lid, var, warm=.22):
    """Every leaf / blade its own shade: a little lighter or darker, a little warmer or cooler (lid = the piece's cuv.z)."""
    l2 = g.math('FRACT', g.math('MULTIPLY', lid, 37.17)); l3 = g.math('FRACT', g.math('MULTIPLY', lid, 91.3))
    col = g.vmath('MULTIPLY', col, g.maprange(l3, 0., 1., 1. - var, 1. + var * .75))
    col = g.mix(g.maprange(l2, .55, 1., 0., warm), col, g.vmath('MULTIPLY', col, (1.14, 1.05, .7)))
    col = g.mix(g.maprange(l2, .45, 0., 0., warm * .8), col, g.vmath('MULTIPLY', col, (.88, 1., 1.12)))
    return col, l2


def _bloom(g, P, col, bloom):
    """Waxy blue-grey bloom (cabbage, scallion), patchy, also a touch rougher."""
    bn = g.maprange(g.noise(P, 16.0, 3, .6), .3, .72, .45, 1.)
    bf = g.math('MULTIPLY', bn, bloom)
    blue = g.vmath('ADD', g.vmath('MULTIPLY', col, (.78, .95, 1.45)), (.035, .045, .055))
    return g.mix(bf, col, blue), bf


def veg_leaf(name, base, mid, tip, rib=None, rib_w=.07, rim=None, crinkle=.6, spots=0., slot='Main', rough=.45,
             var=.28, age=.16, young=.14, net=1., bloom=0., veins=.35, rib_taper=0., vein_freq=40., vein_slope=.6, branch=0.,
             pucker=0., cells=1., vein_w=.14):
    """Leaf on 'cuv': base -> mid -> tip along v, a pale midrib (u = 0.5) that fades toward the tip, rims tinted, crinkle bump.
    cuv.z (one value per leaf) gives each leaf its own shade; the oldest `age` share yellow from the tip and rim and the very
    oldest brown at the tip; the youngest `young` share are paler and fresher; a fine vein net with puffed lamina between; bloom
    is a waxy blue-grey film; roughness varies over the leaf."""
    m, g = tm._new(name, slot)
    P = g.geo('Position')
    C = g.attr('cuv'); cs = g.node('ShaderNodeSeparateXYZ'); g.link(C, cs.inputs[0])
    u, v, lid = cs.outputs['X'], cs.outputs['Y'], cs.outputs['Z']
    au = g.math('ABSOLUTE', g.math('SUBTRACT', u, .5))
    n = g.noise(P, 55.0, 3, .55)
    col = g.ramp(g.math('ADD', v, g.math('MULTIPLY', g.math('SUBTRACT', n, .5), .18)), [(.0, base), (.45, mid), (.92, tip)])
    rb = None
    if rib:
        # rib_taper widens the midrib toward the base (napa cabbage: a broad white stalk tapering up the leaf)
        aur = au if not rib_taper else g.math('DIVIDE', au, g.math('ADD', 1., g.math('MULTIPLY', g.math('POWER', g.math('SUBTRACT', 1., v), 2.), rib_taper)))
        rb = g.math('MULTIPLY', g.maprange(aur, rib_w, rib_w * .35), g.maprange(v, .95, .35))
        col = g.mix(rb, col, rib)
        # side veins run out and up from the midrib, thinning toward the rim; branch adds a second, finer set past the middle
        sv = g.math('ABSOLUTE', g.math('SINE', g.math('MULTIPLY', g.math('SUBTRACT', v, g.math('MULTIPLY', au, vein_slope)), vein_freq)))
        vn = g.math('MULTIPLY', g.maprange(g.math('MULTIPLY', sv, g.math('ADD', 1., g.math('MULTIPLY', au, 4.))), vein_w, .0),
                    g.maprange(aur, rib_w, rib_w * 2.5))
        if branch:
            sv2 = g.math('ABSOLUTE', g.math('SINE', g.math('MULTIPLY', g.math('SUBTRACT', g.math('ADD', v, .07), g.math('MULTIPLY', au, vein_slope * 1.7)), vein_freq * 2.)))
            vn2 = g.math('MULTIPLY', g.maprange(g.math('MULTIPLY', sv2, g.math('ADD', 1., g.math('MULTIPLY', au, 5.))), vein_w * .75, .0), g.maprange(au, .1, .26, 0., branch))
            vn = g.math('MAXIMUM', vn, vn2)
        vn = g.math('MULTIPLY', vn, g.maprange(v, 1., .82))
        col = g.mix(g.math('MULTIPLY', vn, veins), col, rib)
    # fine vein net: small islands of lamina between thin, slightly paler veinlets
    lc = g.node('ShaderNodeCombineXYZ')
    g.link(g.math('MULTIPLY', u, 7. * cells), lc.inputs[0])
    g.link(g.math('ADD', g.math('MULTIPLY', v, 11. * cells), g.math('MULTIPLY', lid, 13.)), lc.inputs[1])
    g.link(g.math('MULTIPLY', lid, 41.), lc.inputs[2])
    netm = g.math('MULTIPLY', g.maprange(g.voronoi(lc.outputs[0], 1.), .07, .0), g.maprange(v, .97, .78))
    if net:
        col = g.mix(g.math('MULTIPLY', netm, .2 * net), col, g.vmath('MULTIPLY', col, (1.5, 1.45, 1.25)))
    pk = None
    if pucker:
        # savoyed lamina: each little cell between the veinlets bulges, lit on top and shadowed in its hollow rim
        f1 = g.voronoi(lc.outputs[0], 1., 'F1')
        pk = g.maprange(f1, .05, .6)
        if rb is not None: pk = g.math('MULTIPLY', pk, g.math('SUBTRACT', 1., g.math('MAXIMUM', rb, vn)))
        col = g.vmath('MULTIPLY', col, g.maprange(pk, 0., 1., 1. + .1 * pucker, 1. - .2 * pucker))
    mot = g.noise(P, 320.0, 2, .5)
    col = g.vmath('MULTIPLY', col, g.maprange(mot, 0., 1., .91, 1.08))
    if rim:
        col = g.mix(g.math('MULTIPLY', g.maprange(au, .38, .5), .5), col, rim)
    if spots:
        sp = g.maprange(g.noise(P, 140.0, 2, .5), .66, .72)
        col = g.mix(g.math('MULTIPLY', sp, spots), col, (.09, .07, .03))
    col, l2 = _piece_tone(g, col, lid, var)
    bf = None
    if bloom:
        col, bf = _bloom(g, P, col, bloom)
    if young:
        yng = g.maprange(lid, young, 0., 0., .55)
        col = g.mix(yng, col, g.vmath('ADD', g.vmath('MULTIPLY', col, (1.3, 1.3, .95)), (.02, .03, .0)))
    agef = None
    if age:
        old = g.maprange(lid, 1. - age, 1. - age + .06)
        spread = g.maprange(g.math('ADD', g.math('ADD', v, g.math('MULTIPLY', au, 1.2)), g.math('MULTIPLY', g.math('SUBTRACT', n, .5), .3)), .5, 1.25, .25, 1.)
        agef = g.math('MULTIPLY', old, spread)
        yel = tuple(min(1., c) for c in (tip[0] * 1.9 + .06, tip[1] * 1.22 + .035, tip[2] * .55))
        col = g.mix(g.math('MULTIPLY', agef, .72), col, yel)
        oldest = g.maprange(lid, 1. - age * .45, 1. - age * .45 + .04)
        burn = g.math('MULTIPLY', oldest, g.maprange(g.math('ADD', g.math('ADD', v, g.math('MULTIPLY', au, .9)), g.math('MULTIPLY', g.math('SUBTRACT', n, .5), .3)), 1.06, 1.18))
        col = g.mix(burn, col, (.15, .1, .035))
        agef = g.math('MAXIMUM', agef, burn)
    ao = g.ao(.025)
    col = g.mul(1.0, col, g.ramp(ao, [(0, (.42, .44, .38)), (1, (1, 1, 1))]))
    rs = g.math('ADD', rough, g.math('MULTIPLY', g.math('SUBTRACT', g.noise(P, 30.0, 3, .5), .5), .2))
    if agef is not None: rs = g.math('ADD', rs, g.math('MULTIPLY', agef, .16))
    if bf is not None: rs = g.math('ADD', rs, g.math('MULTIPLY', bf, .14))
    if rb is not None: rs = g.math('SUBTRACT', rs, g.math('MULTIPLY', rb, .1))
    cr = g.noise(P, 90.0, 3, .6)
    nrm = g.bump(cr, crinkle, .0015)
    nrm = g.bump(g.math('SUBTRACT', 1., netm), .3 * net, .0005, nrm)        # veinlets sit in shallow grooves, the lamina puffs
    if pk is not None:
        nrm = g.bump(g.math('SUBTRACT', 1., pk), .55 * pucker, .0012, nrm)
    if rb is not None:
        nrm = g.bump(g.math('ADD', rb, g.math('MULTIPLY', vn, .6)), .3, .0008, nrm)   # midrib and side veins stand proud
    tm._finish(g, col, rs, 0.0, nrm, spec=.38)
    return m


def stalk(name, base, mid, tip, slot='Main', rough=.5, ribs=.3, var=.12, dry=0., dry_col=(.4, .32, .14), bloom=0.):
    """Stalk / scallion / vine / petal on 'cuv' (v along): base -> tip ramp, fine lengthwise ribs. Each piece (cuv.z) its own
    shade; the `dry` share of blades wither from the tip (straw, with a yellowing band before it); bloom = waxy blue-grey film."""
    m, g = tm._new(name, slot)
    P = g.geo('Position')
    C = g.attr('cuv'); cs = g.node('ShaderNodeSeparateXYZ'); g.link(C, cs.inputs[0])
    u, v, lid = cs.outputs['X'], cs.outputs['Y'], cs.outputs['Z']
    n = g.noise(P, 40.0, 3, .5)
    col = g.ramp(g.math('ADD', v, g.math('MULTIPLY', g.math('SUBTRACT', n, .5), .12)), [(.0, base), (.3, mid), (1., tip)])
    rb = g.maprange(g.math('ABSOLUTE', g.math('SINE', g.math('MULTIPLY', u, 31.4))), .2, 1.)
    col = g.mix(g.math('MULTIPLY', rb, ribs * .3), col, tuple(c * .78 for c in mid))
    col = g.vmath('MULTIPLY', col, g.maprange(g.noise(P, 260.0, 2, .5), 0., 1., .93, 1.06))
    col, l2 = _piece_tone(g, col, lid, var)
    bf = None
    if bloom:
        col, bf = _bloom(g, P, col, bloom)
    df = None
    if dry:
        old = g.maprange(lid, 1. - dry, 1. - dry + .05)
        x = g.math('SUBTRACT', g.math('ADD', v, g.math('MULTIPLY', g.math('SUBTRACT', n, .5), .06)), g.math('SUBTRACT', .88, g.math('MULTIPLY', l2, .1)))
        col = g.mix(g.math('MULTIPLY', old, g.maprange(x, -.07, 0., 0., .6)), col, tuple(min(1., c) for c in (mid[0] * 2.4 + .1, mid[1] * 1.3 + .05, mid[2] * .7)))
        df = g.math('MULTIPLY', old, g.maprange(x, 0., .025))
        col = g.mix(df, col, dry_col)
    ao = g.ao(.02)
    col = g.mul(1.0, col, g.ramp(ao, [(0, (.45, .45, .42)), (1, (1, 1, 1))]))
    rs = g.math('ADD', rough, g.math('MULTIPLY', g.math('SUBTRACT', g.noise(P, 25.0, 3, .5), .5), .14))
    if bf is not None: rs = g.math('ADD', rs, g.math('MULTIPLY', bf, .14))
    if df is not None: rs = g.math('ADD', rs, g.math('MULTIPLY', df, .25))
    tm._finish(g, col, rs, 0.0, g.bump(rb, .15, .0004), spec=.4)
    return m


# ------------------------------------------------------------------ turned / staved things
def revolve(acc, c, prof, n=32, rfn=None):
    """Closed surface of revolution round the vertical through c; prof is a list of (r, z) (first and last on the axis, r ~ 0.004).
    rfn(r, z, a, i) may return a new radius (stave seams, lumps)."""
    c = Vector(c); m = len(prof) - 1
    def fn(u, v):
        f = v * m; i = min(int(f), m - 1); t = f - i
        r = prof[i][0] + (prof[i + 1][0] - prof[i][0]) * t; z = prof[i][1] + (prof[i + 1][1] - prof[i][1]) * t
        a = u * math.tau
        if rfn: r = rfn(r, z, a, v)
        return (c.x + math.cos(a) * r, c.y + math.sin(a) * r, c.z + z)
    return acc.grid(fn, n, m, closed_u=True)


def tub_profile(R0, Hh, flare=.1, base=.022, wall=.018):
    """Staved tub: outer wall from the foot up to the rim, the rim, the inner wall down to the raised floor (r, z) list."""
    Rb = R0 * (1 - flare); Ri0 = R0 - wall; Rib = Rb - wall
    return [(.004, base - .012), (Rb - .03, base - .012), (Rb - .012, .0), (Rb, .0), (Rb + (R0 - Rb) * .02, .006),
            (Rb + (R0 - Rb) * .5, Hh * .5), (R0, Hh - .004), (R0 - .003, Hh), (Ri0 + .003, Hh), (Ri0, Hh - .006),
            (Rib + (Ri0 - Rib) * .5, (Hh + base) * .5), (Rib, base + .004), (Rib - .006, base), (.004, base)]


def tub(name, c, R0, Hh, mat, hoop, staves=18, flare=.1, base=.022, seed=0, hoops=(.22, .74), group='Main', detail=0, n=None, band=.018, seam_d=.007,
        overlap=-math.pi / 2 + .45, xtie=False):
    """A staved wooden tub (washing basin): staves with deep seams, uneven tops and a little hand-made unevenness, held by two flat
    split-bamboo bands (band = the band's height, about 5 mm proud of the staves) whose overlapping ends show at angle `overlap`."""
    from cr_parts import rbox
    R = random.Random(seed); off = [R.uniform(-.0015, .0015) for _ in range(staves)]; top = [R.uniform(-.007, .003) for _ in range(staves)]
    prof = tub_profile(R0, Hh, flare, base)
    c = Vector(c)
    def rfn(r, z, a, v):
        k = (a / math.tau * staves) % staves; i = int(k); fr = k - i
        seam = math.exp(-(min(fr, 1 - fr) / .055) ** 2)
        if r > .02 and z > .004: r += off[i] - seam_d * seam
        return r
    acc = Acc()
    n = n or staves * 8                           # eight columns a stave, so the V seam between staves is really cut
    revolve(acc, c, prof, n, rfn)
    # uneven stave tops: lift the rim rows by each stave's own amount
    for j, (r, z) in enumerate(prof):
        if abs(z - Hh) < .0065:
            for k in range(n or staves * 4):
                idx = j * (n or staves * 4) + k
                a = k / (n or staves * 4) * staves
                x, y, zz = acc.V[idx]; acc.V[idx] = (x, y, zz + top[int(a) % staves])
    o = acc.build(name, mat, recalc=True, group=group, grain='z', detail=detail)
    tone = [R.random() for _ in range(staves)]
    if len(o.data.vertices) == len(acc.V):
        o['stave_rand'] = [tone[int(((math.atan2(y - c.y, x - c.x) / math.tau) % 1.) * staves) % staves] for x, y, z in acc.V]
    Rb = R0 * (1 - flare)
    for h in hoops:
        z = Hh * h; rr = Rb + (R0 - Rb) * z / Hh; bh = band
        hb = Acc()
        rnd = [(rr - .002 + bh * .42 * math.cos(t), bh / 2 * math.sin(t)) for t in [math.pi * (i / 8 - .5) for i in range(9)]]   # a round split culm
        revolve(hb, (c.x, c.y, c.z + z), rnd + [rnd[0]], max(48, staves * 3))
        hb.build(name + '_Hoop', hoop, recalc=True, group=group, detail=max(detail, 1), grain='z')
        ao = overlap + (.35 if h > .5 and not xtie else 0.)   # the band's two ends lap over each other here (tied laps line up on the front)
        rbox(name + '_Hoop_Lap', (c.x + math.cos(ao) * (rr + .0065), c.y + math.sin(ao) * (rr + .0065), c.z + z), (.05, .004, bh * .86), hoop, r=.0015,
             rot=(0, 0, ao + math.pi / 2), group=group, detail=max(detail, 1))
        if xtie:                                     # a cane X-tie over the lap, as on the WT01 three-view
            for sg in (-1, 1):
                rbox(name + '_Hoop_Tie', (c.x + math.cos(ao) * (rr + .008), c.y + math.sin(ao) * (rr + .008), c.z + z), (.05, .004, .006), hoop, r=.0018,
                     rot=(0, sg * .62, ao + math.pi / 2), group=group, detail=max(detail, 1))
        for k in range(1, 4):                        # cane lashings binding the band at a few points round it: three or four thin turns each
            al = ao + k * math.tau / 4 + .2 * (h > .5)
            for j in range(3 + (k == 2)):
                aj = al + (j - 1.5) * .0075 / rr
                rbox(name + '_Hoop_Lash', (c.x + math.cos(aj) * (rr + .0062), c.y + math.sin(aj) * (rr + .0062), c.z + z), (.0045, .004, bh * 1.3), hoop, r=.0016,
                     rot=(0, 0, aj + math.pi / 2), group=group, detail=max(detail, 1))
    return dict(R0=R0, Hh=Hh, Rb=Rb, base=base, inner=lambda z: Rb - .018 + (R0 - Rb) * z / Hh)


def disc(acc, c, r, z, bump=0., seed=0., n=28, rings=4, dome=0.):
    c = Vector(c)
    return acc.grid(lambda u, v: (c.x + math.cos(u * math.tau) * r * v, c.y + math.sin(u * math.tau) * r * v,
                                  c.z + z + dome * (1 - v * v) + bump * nz(math.cos(u * math.tau) * v * 4 + seed, math.sin(u * math.tau) * v * 4, seed)),
                    n, rings, closed_u=True)


def gourd_mat(name, slot='Main'):
    """A dried bottle gourd cut open as a dipper: smooth satin golden-yellow skin with faint mottling outside, pale cream fibrous flesh
    inside with yellower patches, a cream band on the cut edge. Inside / outside / edge come from the face normal against the gourd's
    own axis (the per-vertex attribute 'gax' holds the nearest point on that axis)."""
    m, g = tm._new(name, slot)
    P = g.geo('Position'); N = g.geo('Normal')
    radial = g.vmath('NORMALIZE', g.vmath('SUBTRACT', P, g.attr('gax')))
    d = g.vmath('DOT_PRODUCT', N, radial)
    inner = g.maprange(d, -.05, -.35)
    edge = g.math('SUBTRACT', 1., g.maprange(g.math('ABSOLUTE', d), .12, .38))
    mott = g.noise(P, 9., 3, .5); fine = g.noise(P, 90., 2, .5)
    skin = g.ramp(g.math('ADD', g.math('MULTIPLY', mott, .75), g.math('MULTIPLY', fine, .25)),
                  [(.3, (.5, .26, .04)), (.52, (.64, .38, .07)), (.75, (.74, .48, .11))])
    fib = g.noise(g.vmath('MULTIPLY', P, (40., 40., 160.)), 1., 3, .6)
    patch = g.maprange(g.noise(P, 16., 2, .5), .5, .64)
    flesh = g.ramp(fib, [(.35, (.58, .48, .28)), (.6, (.74, .65, .44)), (.8, (.8, .73, .54))])
    flesh = g.mix(g.math('MULTIPLY', patch, .7), flesh, (.62, .45, .14))
    col = g.mix(inner, skin, flesh)
    col = g.mix(edge, col, (.8, .74, .54))
    rough = g.math('ADD', .34, g.math('MULTIPLY', inner, .5))
    tm._finish(g, col, rough, 0.0, g.bump(g.math('ADD', g.math('MULTIPLY', fib, inner), g.math('MULTIPLY', fine, .2)), .25, .001), spec=.45)
    return m


def gourd_dipper(name, c, mat, yaw=0., s=1., tilt=0., pitch=math.radians(12), group='Main', detail=0):
    """A whole dried bottle gourd made into a dipper: the big round bulb is cut open by a plane through its top (tipped a little toward
    the bulb's far end), the waist, the small bulb and the tapering neck make the handle, which ends in a short dry stem. pitch tips the
    handle down so a dipper left on the ground rests on its bulb and handle; c is where its lowest point sits."""
    from mathutils import Matrix
    R = .075
    prof = [(-1., .005), (-.95, .31), (-.8, .6), (-.5, .87), (-.2, .98), (.1, .99), (.4, .9), (.65, .72), (.85, .52), (1., .38),
            (1.1, .3), (1.2, .32), (1.35, .41), (1.53, .44), (1.72, .4), (1.92, .3), (2.15, .22), (2.45, .17), (2.8, .14), (3.05, .125),
            (3.15, .1), (3.2, .065), (3.23, .055), (3.38, .05), (3.42, .03), (3.435, .005)]
    prof = [(x * R, r * R) for x, r in prof]
    def rad(x):                                       # Catmull-Rom through the profile: a smooth skin, no flat steps
        for i in range(len(prof) - 1):
            if x <= prof[i + 1][0]: break
        p0, p1, p2, p3 = (prof[max(0, i - 1)], prof[i], prof[i + 1], prof[min(len(prof) - 1, i + 2)])
        t = (x - p1[0]) / (p2[0] - p1[0])
        r = .5 * (2 * p1[1] + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t * t + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t ** 3)
        return max(.0005, r)
    h = lambda x: .28 * R + .3 * x                     # the cut plane z = h(x): high on the handle side, lower toward the far end
    def phi(x):
        r = rad(x); return math.acos(max(-1., min(1., h(x) / r))) if r > h(x) and x < R * 1.1 else 0.
    x0, x1 = prof[0][0], prof[-1][0]
    xs = [x0 + (x1 - x0) * k / 2000 for k in range(2001)]
    ends = [xs[k] for k in range(1, 2001) if (phi(xs[k]) > 0) != (phi(xs[k - 1]) > 0)]
    dens = lambda x: 1. + sum(9. * math.exp(-((x - e) / (.06 * R)) ** 2) for e in ends)
    cum = [0.]
    for k in range(1, 2001): cum.append(cum[-1] + dens(xs[k]))
    NV = 96
    def x_of(v):                                      # rows packed tight where the rim closes, so its ends stay round
        t = v * cum[-1]; k = min(2000, max(1, next((i for i in range(1, 2001) if cum[i] >= t), 2000)))
        f = (t - cum[k - 1]) / max(1e-9, cum[k] - cum[k - 1]); return xs[k - 1] + (xs[k] - xs[k - 1]) * f
    XS = [x_of(j / NV) for j in range(NV + 1)]
    acc = Acc()
    def fn(u, v):
        x = XS[round(v * NV)]; r = rad(x); ph = phi(x)
        a = ph + u * (math.tau - 2 * ph)                  # angle from the top (+z); the opening is the sector |a| < phi
        return Vector((x, r * math.sin(a), r * math.cos(a)))
    acc.grid(fn, 32, NV)
    key, idx, V, C = {}, [], [], []                    # weld the seam of the uncut rings, so the skin shades as one surface
    for v, cc in zip(acc.V, acc.C):
        k = tuple(round(q, 7) for q in v)
        if k not in key: key[k] = len(V); V.append(v); C.append(cc)
        idx.append(key[k])
    F = []
    for f in acc.F:
        g = [idx[i] for i in f]; g = [q for n, q in enumerate(g) if q not in g[:n]]
        if len(g) >= 3: F.append(tuple(g))
    acc.V, acc.C, acc.F = V, C, F
    M = Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(tilt, 4, 'X') @ Matrix.Rotation(pitch, 4, 'Y') @ Matrix.Diagonal((s, s, s, 1.))
    acc.V = [tuple(M @ Vector(v)) for v in acc.V]
    off = Vector(c) - Vector((0., 0., min(v[2] for v in acc.V) - .002 * s))
    acc.V = [tuple(Vector(v) + off) for v in acc.V]
    o = acc.build(name, mat, solid=.004 * s, group=group, detail=detail, grain='x')
    p0 = M @ Vector((0., 0., 0.)) + off; d = (M.to_3x3() @ Vector((1., 0., 0.))).normalized()
    # the nearest axis point, but the bulb's own centre over its far half, so the round far end still reads as skin
    set_attr_list(o, 'gax', [tuple(p0 + d * max(0., d.dot(Vector(v.co) - p0))) for v in o.data.vertices])
    return o


def bamboo_ladle(name, c, cup_mat, handle_mat, yaw=0., s=1., group='Main', detail=0, lift=0.):
    """A wooden dipper (cand-2 of YP17): a small staved cup with a bamboo handle pushed through its wall near the rim."""
    from mathutils import Matrix
    from cr_parts import pole
    M = Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(-lift, 4, 'Y') @ Matrix.Diagonal((s, s, s, 1.))   # lift: handle raised, leaning on something
    acc = Acc(); revolve(acc, (0, 0, 0), tub_profile(.05, .085, .04, .012, .009), 24)
    acc.V = [tuple(M @ Vector(v)) for v in acc.V]
    dz = -min(v[2] for v in acc.V)                  # the tipped cup still stands on the ground
    M = Matrix.Translation(Vector(c) + Vector((0, 0, dz))) @ M
    acc.V = [(x + c[0], y + c[1], z + c[2] + dz) for x, y, z in acc.V]
    o = acc.build(name + '_Cup', cup_mat, recalc=True, group=group, detail=detail, grain='z')
    a = M @ Vector((.02, 0, .062)); b = M @ Vector((.4, 0, .13))
    pole(name + '_Handle', tuple(a), tuple(b), .011 * s, .01 * s, handle_mat, node_gap=.16, seed=3, seg=8, group=group, detail=detail)
    return o


def round_dipper(name, rest, cup_mat, handle_mat, yaw=0., lean=math.radians(62), L=.52, Rc=.078, roll=None, group='Main', detail=0):
    """The dipper of the YP17 three-view (cand-1): a round turned wooden bowl with a bamboo handle socketed into its rim, stood on the
    bowl's edge and leaning back so the handle rests on a rim at `rest` (x, y, z); the bowl's mouth faces the viewer.
    yaw: the direction the handle leans toward; lean: the handle's angle above the ground."""
    from mathutils import Matrix
    from cr_parts import pole, lash
    D = Rc * .62                                     # bowl depth
    prof = [(.004, 0.), (Rc * .45, .004), (Rc * .78, D * .3), (Rc * .97, D * .72), (Rc, D), (Rc - .007, D + .001), (Rc - .009, D * .75),
            (Rc * .74, D * .38), (Rc * .4, D * .2), (.004, D * .17)]
    acc = Acc(); revolve(acc, (0, 0, 0), prof, 28)
    # bowl axis local z -> -y (mouth toward the viewer), then the whole dipper tipped back so the handle (local +z after that) leans to yaw
    roll = -yaw if roll is None else roll          # turned about its handle so the mouth still faces the viewer (-Y)
    M = Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(math.pi / 2 - lean, 4, 'Y') @ Matrix.Rotation(roll, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X')
    acc.V = [tuple(M @ Vector(v)) for v in acc.V]
    a0 = M @ Vector((0., Rc - .004, D * .55)); a1 = a0 + (M.to_3x3() @ Vector((0., 1., 0.))) * L
    dz = -min(v[2] for v in acc.V)
    t = (rest[2] - .012 - (a0.z + dz)) / max(1e-6, (a1.z - a0.z))           # where the handle's underside meets the rim it leans on
    q = a0 + (a1 - a0) * t
    off = Vector((rest[0] - q.x, rest[1] - q.y, dz))
    acc.V = [(x + off.x, y + off.y, z + off.z) for x, y, z in acc.V]
    o = acc.build(name + '_Bowl', cup_mat, recalc=True, group=group, detail=detail, grain='z')
    a0 += off; a1 += off
    pole(name + '_Handle', tuple(a0 + (a1 - a0).normalized() * .004), tuple(a1), .012, .011, handle_mat, node_gap=.17, seed=3, seg=8, group=group, detail=detail)
    lash(name + '_Binding', tuple(a0 + (a1 - a0).normalized() * .03), tuple((a1 - a0).normalized()), .014, .03, .0025, handle_mat, turns=5, seg=4, step=.02)
    return o


def cloth_heap(name, c, r, h, mat, seed=0., folds=5, group='Main', detail=0):
    """A heap of wet cloth: a dome with twisted folds (ridges spiralling round it)."""
    c = Vector(c)
    acc = Acc()
    def fn(u, v):
        a = u * math.tau; rr = r * v
        fold = .35 * math.sin(a * folds + v * 6 + seed) * math.sin(math.pi * v)
        zz = h * (1 - v ** 2.2) * (1 + .25 * fold) + h * .1 * nz(math.cos(a) * 2 + seed, math.sin(a) * 2, v * 3)
        return (c.x + math.cos(a) * rr * (1 + .06 * fold), c.y + math.sin(a) * rr * (1 + .06 * fold), c.z + zz)
    acc.grid(fn, 32, 8, closed_u=True)
    return acc.build(name, mat, solid=.004, group=group, detail=detail)
