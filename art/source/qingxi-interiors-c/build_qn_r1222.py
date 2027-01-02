"""12-22 redo of the weakest pieces of the tea house and the pottery, each after its own three-view: StrawBundle, ShardPile,
Jar_Cloth, Stove, Counter. Same names, footprints and origins as before, so the rooms still fit.

  blender -b --factory-startup -P build_qn_r1222.py -- <item>              preview .blend in blend/
  blender -b --factory-startup -P build_qn_items_export.py -- build_qn_r1222 <item>
"""
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import qn_furn as F          # noqa: E402
import qn_scan as S          # noqa: E402
import build_qn03b as qb     # noqa: E402
import build_qn03c as qc     # noqa: E402
import build_qn03d as qd     # noqa: E402
import build_qn03e as E      # noqa: E402
import build_qn04c as q4     # noqa: E402
import build_qn04d as D4     # noqa: E402
from qn_tidy import tidy     # noqa: E402

BLEND_DIR = HERE / 'blend'
TAU = math.tau


def _ref(pid, f):
    return f'art/references/{pid}/prompt.txt ({f})'


ITEM_SPEC = {   # item: (ID prefix, atlas px, collision box, reference)
    'StrawBundle': ('QN04g', 1024, False, _ref('QN04g', 'straw-three-view-cand-1.png')),
    'ShardPile': ('QN04h', 1024, False, _ref('QN04h', 'broken-three-view-cand-1.png')),
    'Jar_Cloth': ('QN03f', 1024, False, _ref('QN03f', 'canisters-three-view-cand-1.png')),
    'Stove': ('QN03d', 2048, True, _ref('QN03d', 'stove-three-view-cand-2.png')),
    'Counter': ('QN03l', 2048, True, _ref('QN03l', 'counter-three-view-cand-2.png')),
}


# ------------------------------------------------------------------ geometry helpers
class Strands:
    """Many thin tubes (sticks, bristles, stalks) in one mesh. Tubes of one kind have the same topology, so all of them
    read the atlas space of a few masters (see twin_faces in the exporter): each keeps enough pixels to be crisp."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uvl = self.bm.loops.layers.uv.new('GrainUV')
        self.tv, self.vi, self.kind, self.fi = [], [], [], []
        self.n = 0

    def add(self, pts, radii, sides=3, tv=0.5, flat=1.0, roll=None, up=None, kind='a'):
        bm, pts = self.bm, [Vector(p) for p in pts]
        if not isinstance(radii, (list, tuple)):
            radii = [radii] * len(pts)
        rng = random.Random(self.n * 7 + 1)
        roll = rng.uniform(0, TAU) if roll is None else roll
        t0 = (pts[1] - pts[0]).normalized()
        u = (Vector(up) - t0 * Vector(up).dot(t0)).normalized() if up is not None else t0.orthogonal().normalized()
        u = Matrix.Rotation(roll, 3, t0) @ u
        rings, acc = [], [0.0]
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            u = (u - t * u.dot(t)).normalized()
            v = t.cross(u)
            rings.append([bm.verts.new(p + (u * math.cos(TAU * j / sides) + v * flat * math.sin(TAU * j / sides)) * radii[i])
                          for j in range(sides)])
            if i:
                acc.append(acc[-1] + (p - pts[i - 1]).length)
        ends = [bm.verts.new(pts[0]), bm.verts.new(pts[-1])]
        nv = sides * len(pts) + 2
        self.tv += [tv] * nv
        self.vi += list(range(nv))
        key = (kind, sides, len(pts))
        u0, v0 = rng.random(), rng.random()
        girth = TAU * max(radii) * (1 + flat) / 2
        k = 0

        def face(vs, uvs, strip):
            nonlocal k
            f = bm.faces.new(vs)
            for lp, q in zip(f.loops, uvs):
                lp[self.uvl].uv = q
            self.kind.append((key, self.n, strip))
            self.fi.append(k)
            k += 1

        def uv(i, j):
            return u0 + acc[i] / 0.8, v0 + girth * j / sides / 0.8
        for i in range(len(pts) - 1):
            for j in range(sides):
                j2 = (j + 1) % sides
                a, b, c, d = rings[i][j], rings[i][j2], rings[i + 1][j2], rings[i + 1][j]
                face((a, b, c), (uv(i, j), uv(i, j + 1), uv(i + 1, j + 1)), True)
                face((a, c, d), (uv(i, j), uv(i + 1, j + 1), uv(i + 1, j)), True)
        for ring, e, rev in ((rings[0], ends[0], True), (rings[-1], ends[1], False)):
            for j in range(sides):
                j2 = (j + 1) % sides
                face((e, ring[j2], ring[j]) if rev else (e, ring[j], ring[j2]), ((0, 0), (0.002, 0), (0, 0.002)), False)
        self.n += 1

    def done(self, name, root, mat, masters=24, small=1.0, seed=1):
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        me.materials.append(mat)
        for p in me.polygons:
            p.use_smooth = True
        rng = random.Random(seed)
        groups = {}
        for key, n, _ in self.kind:
            groups.setdefault(key, []).append(n)
        use = {}
        for key, ns in groups.items():
            ns = list(dict.fromkeys(ns))
            ms = rng.sample(ns, min(masters, len(ns)))
            for n in ns:
                use[n] = n if n in ms else rng.choice(ms)
        A = me.attributes
        for nm, vals in (('uv_own', [n + 1 for _, n, _ in self.kind]), ('uv_from', [use[n] + 1 for _, n, _ in self.kind]), ('uv_fi', self.fi),
                         ('uv_strip', [1.0 if s else 0.0 for _, _, s in self.kind]), ('uv_small', [small] * len(self.kind))):
            A.new(nm, 'FLOAT', 'FACE').data.foreach_set('value', [float(v) for v in vals])
        F.set_point_attr(me, 'uv_vi', [float(v) for v in self.vi])
        F.set_point_attr(me, 'tv', self.tv)
        F.set_point_attr(me, 'wear', [0.0] * len(self.tv))
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        o.parent = root
        return o


def small_uv(o, f):
    """This part's share of the atlas: a factor, or a function of the face."""
    vals = [f(p) for p in o.data.polygons] if callable(f) else [f] * len(o.data.polygons)
    o.data.attributes.new('uv_small', 'FLOAT', 'FACE').data.foreach_set('value', vals)
    return o


def hull_loop(circles, off, n=48):
    """The tight loop a cord makes round upright poles [(x, y, r)]: the convex hull of the circles grown by off."""
    P = sorted({(round(x + (r + off) * math.cos(TAU * k / 40), 6), round(y + (r + off) * math.sin(TAU * k / 40), 6))
                for x, y, r in circles for k in range(40)})

    def half(ps):
        h = []
        for p in ps:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        return h[:-1]
    H = half(P) + half(P[::-1])
    seg = [math.dist(H[i], H[(i + 1) % len(H)]) for i in range(len(H))]
    tot, out, i, s0 = sum(seg), [], 0, 0.0
    for k in range(n):
        s = tot * k / n
        while s0 + seg[i] < s:
            s0 += seg[i]
            i += 1
        t = (s - s0) / seg[i]
        a, b = H[i], H[(i + 1) % len(H)]
        out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def wrap(name, root, mat, circles, z, r, turns=2, n=48, seed=0, sides=7, facing=-math.pi / 2):
    """A cord wound `turns` times round the poles at height z, each turn lying on the last, its two ends tucked in at the
    side that faces `facing`. Returns the cord and the point where a knot belongs."""
    L = hull_loop(circles, r * 0.86, n)
    cx, cy = sum(p[0] for p in L) / n, sum(p[1] for p in L) / n
    k0 = min(range(n), key=lambda k: abs(math.atan2(math.sin(math.atan2(L[k][1] - cy, L[k][0] - cx) - facing), math.cos(math.atan2(L[k][1] - cy, L[k][0] - cx) - facing))))
    pts = []
    for i in range(turns * n + 1):
        x, y = L[(i + k0) % n]
        pts.append(Vector((x, y, z + (i / n - turns / 2) * r * 2.12 + 0.12 * r * noise.noise(Vector((i * 0.35, seed, 0.0))))))
    for at_start in (True, False):
        q = pts[0] if at_start else pts[-1]
        d = (Vector((cx, cy, q.z)) - q).normalized()
        pts.insert(0 if at_start else len(pts), q + d * r * 2.2)
    return E.rope_tube(name, pts, r, mat, root, sides=sides), Vector((*L[k0], z)), Vector((L[k0][0] - cx, L[k0][1] - cy, 0)).normalized()


def bow(name, root, mat, p, out, r, loop=0.022, tail=0.035, seed=0):
    """A bow (two loops, two hanging tails) and its knot at p, on a surface whose outward direction is `out`."""
    out = Vector(out).normalized()
    up = Vector((0, 0, 1))
    side = up.cross(out).normalized()
    rng = random.Random(seed)
    parts = [D4._knot(name + '_Knot', p + out * r * 0.8, r * 1.7, mat, root, seed + 3)]
    q = p + out * r * 1.3
    for s in (-1, 1):
        l = loop * rng.uniform(0.85, 1.15)
        parts.append(E.rope_tube(f'{name}_Loop{s}', qc.bezier(q, q + side * s * l * 1.6 + up * l * 0.9 + out * l * 0.25,
                                                             q + side * s * l * 1.7 - up * l * 0.7 + out * l * 0.35, q + out * r * 0.6, n=12), r * 0.9, mat, root, sides=6))
        t = tail * rng.uniform(0.8, 1.2)
        parts.append(E.rope_tube(f'{name}_Tail{s}', qc.bezier(q - up * r * 0.5, q + side * s * t * 0.30 + out * r, q + side * s * t * 0.42 - up * t * 0.5 + out * r * 1.5,
                                                             q + side * s * t * rng.uniform(0.3, 0.6) - up * t, n=8), r * 0.85, mat, root, sides=6))
    return parts


# ------------------------------------------------------------------ materials
def _dirt(N, L, c, up_dust=0.35, floor_h=0.25, floor_col=(0.30, 0.25, 0.19)):
    """Where dirt sits: dust on faces that look up, grime rising from the floor (zw: height above the piece's floor)."""
    geo = N.new('ShaderNodeNewGeometry')
    nz = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], nz.inputs[0])
    up = F._mask(N, L, nz.outputs[2], 0.55, 0.92)
    dn = F._nz(N, L, 18.0, detail=4, rough=0.6)
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'MULTIPLY', up, F._mask(N, L, dn, 0.35, 0.75)), up_dust), c, (0.42, 0.39, 0.34))
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'zw'
    low = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, at.outputs['Fac'], 0.0, floor_h))
    return F._mix(N, L, F._mth(N, L, 'MULTIPLY', low, 0.55), c, F._mix(N, L, 1.0, c, floor_col, 'MULTIPLY'))


def _retint(m, mul, dirt=True, patina_k=0.35, **kw):
    """Multiply a finished material's base colour (old smoke, age), then lay the dirt on by position."""
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    lk = next(l for l in L if l.to_socket == B.inputs['Base Color'])
    c = lk.from_socket
    L.remove(lk)
    c = F._mix(N, L, 1.0, c, mul, 'MULTIPLY')
    patina = F._nz(N, L, 4.0, detail=5, rough=0.6)
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', F._mask(N, L, patina, 0.45, 0.80), patina_k), c, (0.36, 0.35, 0.33))   # grey weathered patches
    if dirt:
        c = _dirt(N, L, c, **kw)
    L.new(c, B.inputs['Base Color'])
    return m


class _Swap:
    """A module with a few of its functions replaced: hands build_qn03d the darker wood."""
    def __init__(self, mod, **over):
        self._mod, self._over = mod, over

    def __getattr__(self, k):
        return self._over[k] if k in self._over else getattr(self._mod, k)


def _sharpen(o, deg=40):
    bm = bmesh.new(); bm.from_mesh(o.data)
    for e in bm.edges:
        e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(deg))
    bm.to_mesh(o.data); bm.free()


def fibre_mat(name, dark, light, rough=0.8, scan='ThatchedRoof001A', tile=0.10, dust=0.15, gap=(0.20, 0.18, 0.16)):
    """Sticks, bristles and stalks: each its own tone (tv) between dark and light, streaked by a scan's light and dark;
    gap: how dark it gets down between them."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    tv = N.new('ShaderNodeAttribute'); tv.attribute_name = 'tv'
    c = F._ramp(N, L, tv.outputs['Fac'], [(0.0, dark), (1.0, light)])
    t = S.pbr(N, L, scan, S.box_vec(N, L, tile), box=True, keys=('Color',))
    bw = N.new('ShaderNodeRGBToBW'); L.new(t['Color'], bw.inputs[0])
    c = F._mix(N, L, 0.8, c, F._ramp(N, L, bw.outputs[0], [(0.12, (0.55, 0.53, 0.50)), (0.45, (1.12, 1.10, 1.05))]), 'MULTIPLY')
    c = F._mix(N, L, 0.6, c, F._ramp(N, L, F._nz(N, L, 38.0, detail=3), [(0.3, (0.72, 0.70, 0.68)), (0.7, (1.12, 1.10, 1.06))]), 'MULTIPLY')
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.012
    c = F._mix(N, L, 0.85, c, F._ramp(N, L, ao.outputs['AO'], [(0.15, gap), (0.85, (1, 1, 1))]), 'MULTIPLY')
    L.new(_dirt(N, L, c, up_dust=dust, floor_h=0.04), B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = rough
    return m


def _desat(m, sat, val=1.0, hue=0.5):
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    lk = next(l for l in L if l.to_socket == B.inputs['Base Color'])
    c = lk.from_socket
    L.remove(lk)
    L.new(S.huesat(N, L, c, hue=hue, sat=sat, val=val), B.inputs['Base Color'])
    return m


def twine(name):
    """Hemp string, dry straw-brown."""
    return _retint(_desat(qb.rope_mat(name), 1.15, 1.35, 0.485), (1.0, 0.88, 0.66), patina_k=0.10, up_dust=0.1)


def wear_low(m, z_hi, clay=(0.27, 0.170, 0.102), seed=0.0, chips=0.735):
    """Glaze worn off a pot's foot in a ragged edge that climbs higher here and there, and knocked off in small chips."""
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (seed, seed * 0.7, seed * 1.3)
    L.new(tc.outputs['Object'], mp.inputs[0])
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
    n1 = F._mask(N, L, F._nz(N, L, 11.0, detail=9, rough=0.70, vec=mp.outputs[0]), 0.30, 0.70)
    k = F._mask(N, L, F._mth(N, L, 'SUBTRACT', n1, F._mth(N, L, 'MULTIPLY', sep.outputs['Z'], 0.62 / z_hi)), 0.16, 0.22)
    n2 = F._nz(N, L, 26.0, detail=6, rough=0.65, vec=mp.outputs[0])
    k = F._mth(N, L, 'MAXIMUM', k, F._mask(N, L, n2, chips, chips + 0.015))
    g = S.pbr(N, L, 'Ground103', S.box_vec(N, L, 0.25), box=True, keys=('Color', 'Displacement'))
    bw = N.new('ShaderNodeRGBToBW'); L.new(g['Color'], bw.inputs[0])
    body = F._mix(N, L, 1.0, F._ramp(N, L, bw.outputs[0], [(0.05, (0.62, 0.58, 0.54)), (0.30, (1.12, 1.08, 1.02))]), clay, 'MULTIPLY')
    lk = next(l for l in L if l.to_socket == B.inputs['Base Color'])
    old = lk.from_socket
    L.remove(lk)
    L.new(F._mix(N, L, k, old, body), B.inputs['Base Color'])
    lk = next((l for l in L if l.to_socket == B.inputs['Roughness']), None)
    old = lk.from_socket if lk else B.inputs['Roughness'].default_value
    if lk:
        L.remove(lk)
    L.new(F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', 1.0, k), old), F._mth(N, L, 'MULTIPLY', k, 0.92)), B.inputs['Roughness'])
    lk = next(l for l in L if l.to_socket == B.inputs['Normal'])
    h = F._mth(N, L, 'SUBTRACT', F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, g['Displacement']), F._mth(N, L, 'MULTIPLY', k, 0.5)), k)
    L.new(F._bump(N, L, h, strength=0.7, dist=0.0012, normal=lk.from_socket), B.inputs['Normal'])
    return m


# ------------------------------------------------------------------ QN04g straw bundle
def build_strawbundle():
    """After the three-view: a sheaf of rice straw on end, every stalk on the outside a real one, dry grey-tan leaves and a
    few golden ears among them, drawn in by two turns of twisted straw rope at a quarter and at seven tenths of its height."""
    root = F.make_empty('QN04g_StrawBundle_Root')
    rng = random.Random(2267)
    m_core = D4.straw_bulk_mat('M_QN04g_BundleCore', col=(0.62, 0.45, 0.20), streak=True)
    m_st = fibre_mat('M_QN04g_Stalk', (0.36, 0.225, 0.075), (0.80, 0.555, 0.205), dust=0.1, gap=(0.42, 0.36, 0.28))
    m_lf = fibre_mat('M_QN04g_Leaf', (0.31, 0.245, 0.145), (0.58, 0.475, 0.295), dust=0.1, gap=(0.42, 0.37, 0.30))
    m_r = _retint(_desat(qb.rope_mat('M_QN04g_SheafRope'), 1.25, 1.55, 0.49), (1.0, 0.86, 0.56), patina_k=0.1, up_dust=0.1)
    R, H, bands = 0.094, 0.93, (0.26, 0.68)

    def rad(z):
        pinch = sum(0.020 * math.exp(-((z - zb) / 0.065) ** 2) for zb in bands)
        return R - pinch + 0.016 * max(0.0, 1 - z / 0.12) ** 2 + 0.020 * max(0.0, (z - (H - 0.16)) / 0.16) ** 2

    def on(a, z, lift=0.0):
        q = rad(z) + lift
        return Vector((q * math.cos(a), q * math.sin(a), z))
    nz, ns = 20, 36
    prof = [(rad(H * 0.96 * i / nz) - 0.0045, 0.006 + (H * 0.96 - 0.03) * i / nz) for i in range(nz + 1)]
    bm = F.make_lathe_bmesh(prof, sides=ns, wobble_amp=0.003, wobble_freq=26, seed=4)
    parts = [small_uv(F.finalize_bmesh(bm, 'Core', root, m_core, grain_axis='Z', smooth=True, seed=5), lambda p: 0.5)]
    st, lf = Strands(), Strands()
    n = 124
    for k in range(n):   # full-length stalks side by side all round, each wandering a little
        a = TAU * (k + rng.uniform(-0.3, 0.3)) / n
        tw, w1, w2 = rng.uniform(-0.10, 0.10), rng.uniform(0, TAU), rng.uniform(0, TAU)
        z0, z1 = rng.uniform(0.0, 0.016), H + rng.uniform(-0.035, 0.03)
        lay = rng.choice((0.0, 0.0, 0.0022, 0.0040))
        pts = []
        for i in range(9):
            t = i / 8
            z = z0 + (z1 - z0) * t
            pin = min(1.0, min(abs(z - b) for b in bands) / 0.05)
            pts.append(on(a + tw * t + 0.030 * pin * math.sin(5 * t + w1), z, lay * (0.4 + 0.6 * pin) + 0.0030 * pin * max(0.0, math.sin(7 * t + w2))))
        st.add(pts, [0.0025, 0.0025, 0.0024, 0.0024, 0.0023, 0.0022, 0.0021, 0.0019, 0.0016], tv=rng.random(), kind='s')
    for k in range(120):   # shorter ones worked loose, crossing the rest
        a, z0, ln = rng.uniform(0, TAU), rng.uniform(0.0, H - 0.25), rng.uniform(0.16, 0.42)
        z1, tw = min(H + 0.02, z0 + ln), rng.uniform(-0.30, 0.30)
        up_ = rng.uniform(0.002, 0.012)
        pts = [on(a + tw * t, z0 + (z1 - z0) * t, 0.0040 + min(1.0, min(abs(z0 + (z1 - z0) * t - b) for b in bands) / 0.06) * (0.002 + up_ * math.sin(math.pi * min(1.0, t * 1.15)))) for t in (0, .25, .5, .75, 1.0)]
        pts[-1] += Vector((math.cos(a + tw), math.sin(a + tw), 0)) * rng.uniform(0.0, 0.010)
        st.add(pts, [0.0021, 0.0021, 0.0020, 0.0018, 0.0014], tv=rng.random(), kind='l')
    for k in range(84):   # dry leaves: flat blades lying along the stalks, their tips lifting
        a, z0, ln = rng.uniform(0, TAU), rng.uniform(0.02, H - 0.22), rng.uniform(0.20, 0.50)
        z1, tw = min(H + 0.045, z0 + ln), rng.uniform(-0.22, 0.22)
        w = rng.uniform(0.0046, 0.0080)
        pts = []
        for i in range(7):
            t = i / 6
            z = z0 + (z1 - z0) * t
            pin = min(1.0, min(abs(z - b) for b in bands) / 0.06)
            pts.append(on(a + tw * t + 0.03 * math.sin(4 * t + k), z, 0.0055 + pin * (0.0025 + 0.012 * t ** 3) + 0.0015 * math.sin(9 * t + k)))
        lf.add(pts, [w * q for q in (0.55, 0.9, 1.0, 1.0, 0.85, 0.55, 0.12)], sides=4, flat=0.13, up=Vector((-math.sin(a), math.cos(a), 0)), roll=rng.uniform(-0.5, 0.5), tv=rng.random(), kind='f')
    for k in range(150):   # the cut ends: a rough brush at the top, stubble at the foot
        top = k < 108
        a, q = k * 2.39996, math.sqrt(((k if top else k - 108) + 0.5) / (108 if top else 42)) * (R * 0.98)
        p = Vector((q * math.cos(a), q * math.sin(a), H * 0.96 - 0.055 if top else 0.045))
        out = Vector((math.cos(a), math.sin(a), 0)) * (q / R) * rng.uniform(0.02, 0.36) + Vector((rng.uniform(-.08, .08), rng.uniform(-.08, .08), 0))
        d = (out + Vector((0, 0, 1 if top else -1))).normalized()
        ln = rng.uniform(0.055, 0.105) if top else (p.z - rng.uniform(0.0, 0.006)) / abs(d.z)
        st.add([p, p + d * ln * 0.5, p + d * ln], [0.0023, 0.0023, 0.0020], tv=rng.random() * 0.85, kind='e')
    for k in range(17):   # ears still on the straw: a thin stem with husks set along it
        a, z0 = rng.uniform(0, TAU), rng.choice((rng.uniform(0.36, 0.52), rng.uniform(0.74, 0.86)))
        tw = rng.uniform(-0.35, 0.35)
        ln = rng.uniform(0.10, 0.15)
        P = [on(a + tw * t, z0 + ln * t, 0.0075 + 0.010 * t * t) for t in (0, .25, .5, .75, 1.0)]
        st.add(P, 0.0008, tv=0.7, kind='l')
        for j in range(16):
            t = 0.15 + 0.85 * j / 15
            c = P[0].lerp(P[2], t * 2) if t < 0.5 else P[2].lerp(P[4], t * 2 - 1)
            side = Vector((-math.sin(a), math.cos(a), 0)) * (1 if j % 2 else -1)
            nrm = Vector((math.cos(a), math.sin(a), 0))
            d = (Vector((0, 0, 1)) + side * rng.uniform(0.35, 0.6) + nrm * rng.uniform(0.0, 0.35)).normalized()
            b = c + side * 0.0010 + nrm * 0.0006
            st.add([b, b + d * 0.0035, b + d * 0.0078], [0.0006, 0.0018, 0.0003], sides=4, tv=0.75 + rng.random() * 0.25, kind='h')
    parts.append(st.done('Stalks', root, m_st, masters=44, seed=7))
    parts.append(lf.done('Leaves', root, m_lf, masters=30, seed=8))
    for k, zb in enumerate(bands):
        rope, p0, out = wrap(f'Band_{k}', root, m_r, [(0, 0, rad(zb) + 0.0048)], zb, 0.0066, turns=2, n=40, seed=k, facing=-1.0 - 0.25 * k)
        parts.append(rope)
        parts.append(D4._knot(f'BandKnot_{k}', p0 + out * 0.005, 0.0120, m_r, root, 30 + k))
        side = Vector((-out.y, out.x, 0))
        for j, sg in enumerate((-1, 1)):   # the twisted ends, coming apart
            q0 = p0 + out * 0.006
            q1 = q0 + side * sg * 0.022 + out * 0.010 - Vector((0, 0, 0.012 + 0.008 * j))
            parts.append(E.rope_tube(f'BandEnd_{k}{j}', [q0, q0.lerp(q1, 0.5) + out * 0.004, q1], 0.0052, m_r, root, sides=6))
            fr = Strands()
            for i in range(7):
                d = (q1 - q0).normalized() + Vector((rng.uniform(-.5, .5), rng.uniform(-.5, .5), rng.uniform(-.7, .2)))
                fr.add([q1 - (q1 - q0).normalized() * 0.004, q1 + d.normalized() * rng.uniform(0.012, 0.024)], [0.0013, 0.0008], tv=rng.random(), kind='x')
            parts.append(fr.done(f'BandFray_{k}{j}', root, m_st, masters=7))
    return root, parts, [], {'name_zh': '一捆稻草', 'size': '0.25 x 0.25 x 0.98 m', 'collision': False,
                             'origin_axis': 'origin on the bundle axis; loose stalks lean out unevenly, so x is not quite the bounds centre',
                             'note': '93 公分長的稻草捆直立：外圈一根根都是真的稻稈，夾著灰黃乾葉和十幾串稻穗，兩道搓的草繩各繞兩圈勒出腰，上下切口散開參差。'}


# ------------------------------------------------------------------ QN04h broken pottery
def clay_break_mat(name, col=(0.315, 0.150, 0.090)):
    """The raw break of a fired pot: red clay, gritty (Ground103's lumps), a little dust in the pits."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    g = S.pbr(N, L, 'Ground103', S.box_vec(N, L, 0.10), box=True, keys=('Color', 'Displacement'))
    bw = N.new('ShaderNodeRGBToBW'); L.new(g['Color'], bw.inputs[0])
    c = F._mix(N, L, 1.0, F._ramp(N, L, bw.outputs[0], [(0.05, (0.60, 0.55, 0.52)), (0.30, (1.18, 1.12, 1.08))]), col, 'MULTIPLY')
    tv = N.new('ShaderNodeAttribute'); tv.attribute_name = 'tv'
    c = F._mix(N, L, 0.8, c, F._ramp(N, L, tv.outputs['Fac'], [(0.0, (0.58, 0.55, 0.55)), (1.0, (1.20, 1.12, 1.05))]), 'MULTIPLY')
    c = F._mix(N, L, 0.7, c, F._ramp(N, L, F._nz(N, L, 17.0, detail=7, rough=0.68), [(0.32, (0.52, 0.50, 0.50)), (0.62, (1.10, 1.08, 1.05))]), 'MULTIPLY')
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.02
    c = F._mix(N, L, 0.7, c, F._ramp(N, L, ao.outputs['AO'], [(0.2, (0.35, 0.32, 0.30)), (0.85, (1, 1, 1))]), 'MULTIPLY')
    L.new(_dirt(N, L, c, up_dust=0.10, floor_h=0.02), B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.94
    L.new(F._bump(N, L, S.to_fac(N, L, g['Displacement']), strength=0.7, dist=0.0016), B.inputs['Normal'])
    return m


def _jag(rng, n, amp):
    """A broken line: n + 1 points from 0 to 0, straight between them (pottery breaks in facets, not in curves)."""
    p = [0.0] + [rng.uniform(-amp, amp) for _ in range(n - 1)] + [0.0]

    def f(t):
        x = min(max(t, 0.0), 1.0) * n
        i = min(int(x), n - 1)
        return p[i] + (p[i + 1] - p[i]) * (x - i)
    return f


def pot_shard(name, root, mats, prof, a0, a1, t0, t1, th, rng, lip=False, closed=False, jag=0.095):
    """A piece broken out of a thrown pot: the part of the wall `prof` [(r, z)] between two angles and two heights, with
    broken edges on every side but an intact lip. Glaze outside, wash inside, raw clay on the breaks; its middle at the origin."""
    def P(t):
        x = min(max(t, 0.0), 1.0) * (len(prof) - 1)
        i = min(int(x), len(prof) - 2)
        f = x - i
        return prof[i][0] + (prof[i + 1][0] - prof[i][0]) * f, prof[i][1] + (prof[i + 1][1] - prof[i][1]) * f
    rm = max(P(t0 + (t1 - t0) * k / 6)[0] for k in range(7))
    ln = sum(math.dist(P(t0 + (t1 - t0) * k / 8), P(t0 + (t1 - t0) * (k + 1) / 8)) for k in range(8))
    nu = max(4, min(36, int(rm * (a1 - a0) / 0.012)))
    nv = max(3, min(14, int(ln / 0.013)))
    da, dt = a1 - a0, t1 - t0
    k = lambda L_: max(3, int(L_ / 0.024))
    eL, eR = _jag(rng, k(ln), da * jag), _jag(rng, k(ln), da * jag)
    eB, eT = _jag(rng, k(rm * da), dt * jag * 1.3), _jag(rng, k(rm * da), dt * jag * (2.4 if closed else 1.3))
    if closed:
        eL = eR = lambda t: 0.0
    bm = bmesh.new()
    out, inn = [], []
    cols = nu if closed else nu + 1
    for i in range(cols):
        u = i / nu
        ro, ri = [], []
        for j in range(nv + 1):
            v = j / nv
            a = a0 + (a1 - a0) * u + eL(v) * (1 - u) + eR(v) * u
            t = t0 + dt * v + (0.0 if closed else eB(u) * (1 - v)) + (0.0 if lip else eT(u) * v)
            (r_, z), (r1, z1), (r2, z2) = P(t), P(t - 0.02), P(t + 0.02)
            d = math.hypot(r2 - r1, z2 - z1) or 1e-6
            nr, nz = (z2 - z1) / d, -(r2 - r1) / d
            fat = th * (1.0 + (0.9 if lip and v > 0.86 else 0.0)) * (1 + 0.10 * math.sin(7 * a + 11 * t))
            ro.append(bm.verts.new((r_ * math.cos(a), r_ * math.sin(a), z)))
            q = max(0.0008, r_ - nr * fat)
            ri.append(bm.verts.new((q * math.cos(a), q * math.sin(a), z - nz * fat)))
        out.append(ro)
        inn.append(ri)

    def quad(vs, mi):
        if len(set(vs)) == 4:
            bm.faces.new(vs).material_index = mi
    for i in range(nu):
        i2 = (i + 1) % cols
        for j in range(nv):
            quad((out[i][j], out[i2][j], out[i2][j + 1], out[i][j + 1]), 0)
            quad((inn[i][j + 1], inn[i2][j + 1], inn[i2][j], inn[i][j]), 1)
        quad((inn[i][0], inn[i2][0], out[i2][0], out[i][0]), 2)
        quad((out[i][nv], out[i2][nv], inn[i2][nv], inn[i][nv]), 0 if lip else 2)
    if not closed:
        for j in range(nv):
            quad((out[0][j], out[0][j + 1], inn[0][j + 1], inn[0][j]), 2)
            quad((inn[nu][j], inn[nu][j + 1], out[nu][j + 1], out[nu][j]), 2)
    c = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    for v in bm.verts:
        v.co -= c
    o = F.finalize_bmesh(bm, name, root, mats[0], grain_axis='X', smooth=True, tv_val=rng.random(), seed=int(rng.random() * 999))
    o.data.materials.append(mats[1])
    o.data.materials.append(mats[2])
    _sharpen(o, 38)
    for nm in ('glaze_chip', 'unglazed'):
        F.set_point_attr(o.data, nm, [0.0] * len(o.data.vertices))
    return o


def settle(objs, passive, floor, frames, shape='MESH', mass=1.0):
    """Let shards fall onto what lies there already: small ones as their hull, the large hollow ones with their true shape."""
    sc, vl = bpy.context.scene, bpy.context.view_layer
    bpy.ops.rigidbody.world_add()
    rw = sc.rigidbody_world
    rw.substeps_per_frame, rw.solver_iterations = 40, 40
    rw.point_cache.frame_start, rw.point_cache.frame_end = 1, frames
    sc.frame_start, sc.frame_end = 1, frames
    for o in [floor] + passive + objs:
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        vl.objects.active = o
        bpy.ops.rigidbody.object_add(type='ACTIVE' if o in objs else 'PASSIVE')
        b = o.rigid_body
        b.collision_shape = 'BOX' if o is floor else shape if o in objs else 'MESH'
        b.friction, b.restitution, b.use_margin, b.collision_margin = 0.85, 0.0, True, 0.0006
        if o in objs:
            b.mass, b.linear_damping, b.angular_damping = mass, 0.40, 0.65
    for f in range(1, frames + 1):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    mw = {o: o.evaluated_get(dg).matrix_world.copy() for o in objs}
    bpy.ops.rigidbody.world_remove()
    sc.frame_set(1)
    for o in objs:
        o.animation_data_clear()
        o.matrix_world = mw[o]
    vl.update()


def build_shardpile():
    root = F.make_empty('QN04h_ShardPile_Root')
    rng = random.Random(2281)

    def gl(name, key, seed, mul):
        return _retint(qc.glaze(name, key, seed), mul, patina_k=0.04, up_dust=0.09, floor_h=0.03)
    brown, green = gl('M_QN04h_ShardBrown', 'soy', 251.1, (1.05, 0.90, 0.78)), gl('M_QN04h_ShardGreen', 'green', 252.3, (0.62, 0.62, 0.36))
    cream = gl('M_QN04h_ShardCream', 'cream', 254.9, (0.80, 0.70, 0.56))
    wash = clay_break_mat('M_QN04h_ShardInside', (0.235, 0.140, 0.092))
    clay = clay_break_mat('M_QN04h_ShardBreak')
    B_, G_, C_, W_ = (brown, wash, clay), (green, wash, clay), (cream, cream, clay), (clay_break_mat('M_QN04h_ShardBody', (0.215, 0.118, 0.078)), wash, clay)   # W_: unglazed body
    jar = [(r * 0.001, z * 0.001) for r, z in q4.smooth([(105, 0), (135, 40), (185, 140), (203, 240), (190, 330), (150, 395), (112, 425)])]
    neck = [(r * 0.001, z * 0.001) for r, z in q4.smooth([(150, -40), (112, 0), (84, 26), (80, 50), (84, 72), (96, 86)])]
    bowl = [(0.0012, 0.0), (0.026, 0.0004), (0.030, 0.004), (0.050, 0.018), (0.066, 0.036), (0.074, 0.056)]
    face_up = -math.pi / 2      # a wall piece's outside faces +X as cut; this turns it up

    def lay(o, x, y, z, rx, ry, rz):
        o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(rx, 4, 'X') @ Matrix.Rotation(ry, 4, 'Y')
        return o
    fl = bmesh.new()
    bmesh.ops.create_cube(fl, size=1.0, matrix=Matrix.Diagonal((3, 3, 0.5, 1)))
    me = bpy.data.meshes.new('Floor')
    fl.to_mesh(me)
    fl.free()
    floor = bpy.data.objects.new('Floor', me)
    floor.location.z = -0.25   # a box collider is centred on its object
    bpy.context.scene.collection.objects.link(floor)
    bpy.context.view_layer.update()
    small, mid = [], []
    for k in range(34):   # finger-sized ones, most of them round the edge
        mats = (B_, B_, G_, W_, C_, B_)[k % 6]
        w, t = rng.uniform(0.14, 0.26), rng.uniform(0.2, 0.75)
        o = pot_shard(f'Bit_{k}', root, mats, jar, -w / 2, w / 2, t, t + rng.uniform(0.055, 0.115), rng.uniform(0.0060, 0.0085), rng, jag=0.13)
        a, q = k * 2.4 + 0.7, 0.255 * math.sqrt(rng.uniform(0.25, 1.0))
        small.append(lay(o, q * math.cos(a), q * math.sin(a) * 0.88, 0.03 + 0.03 * (k % 4), rng.uniform(-0.3, 0.3), face_up + rng.uniform(-0.4, 0.4) + (math.pi if k % 3 == 0 else 0), rng.uniform(0, TAU)))
    settle(small, [], floor, 80, 'CONVEX_HULL')
    for k in range(18):   # hand-sized shards over them
        mats = (B_, G_, B_, W_, B_, G_, B_, W_, B_)[k % 9]
        w, h_, t = rng.uniform(0.32, 0.56), rng.uniform(0.15, 0.26), rng.uniform(0.15, 0.62)
        o = pot_shard(f'Shard_{k}', root, mats, jar, -w / 2, w / 2, t, t + h_, rng.uniform(0.0075, 0.0100), rng)
        l_, j = divmod(k, 6)
        a, q = TAU * (j + 0.5 * l_) / 6, (0.185, 0.150, 0.110)[l_]
        mid.append(lay(o, q * math.cos(a), q * math.sin(a) * 0.88, 0.09 + 0.09 * l_, rng.uniform(-0.4, 0.4), face_up + rng.uniform(-0.5, 0.5) + (math.pi if rng.random() < 0.3 else 0), rng.uniform(0, TAU)))
    settle(mid, small, floor, 140, 'CONVEX_HULL')
    rib = [(0.112, 0.0), (0.118, 0.006), (0.113, 0.012), (0.118, 0.018), (0.113, 0.024), (0.120, 0.032), (0.126, 0.044), (0.124, 0.052)]
    big = [lay(pot_shard('Big_Brown', root, B_, jar, -0.62, 0.62, 0.36, 0.90, 0.0100, rng, jag=0.09), -0.105, 0.045, 0.24, 0.10, face_up + 0.20, 2.7),
           lay(pot_shard('Neck_Green', root, G_, neck, -0.95, 0.95, 0.10, 1.0, 0.0080, rng, lip=True, jag=0.10), 0.085, 0.075, 0.20, 0.10, face_up + 0.35, -1.9),
           lay(pot_shard('Bowl', root, C_, bowl, 0.0, TAU, 0.0, 0.84, 0.0052, rng, closed=True, jag=0.10), 0.035, -0.105, 0.18, 0.35, 0.10, 0.4),
           lay(pot_shard('Lip_Brown', root, B_, rib, -0.52, 0.52, 0.0, 1.0, 0.0085, rng, lip=True, jag=0.12), 0.205, -0.075, 0.16, 0.10, face_up + 0.35, -0.6)]
    for o in big:
        settle([o], small + mid + big[:big.index(o)], floor, 110, 'MESH', 2.0)
    bpy.data.objects.remove(floor, do_unlink=True)
    parts = small + mid + big
    far = [o.name for o in parts if o.matrix_world.translation.xy.length > 0.30 or o.matrix_world.translation.z < 0]
    print('SHARDS far out:', far)
    for o in [o for o in parts if o.name in far]:   # one that rolled away is not part of the pile
        parts.remove(o)
        bpy.data.objects.remove(o, do_unlink=True)
    for o in parts:
        o.data.transform(o.matrix_world)
        o.matrix_world = Matrix.Identity(4)
    bm, sd = bmesh.new(), Vector((4.1, 9.2, 0.0))   # the broken clay trodden to earth under the pile, thin and ragged at its edge
    rows = [[bm.verts.new((0, 0, 0.013))]]
    for i in range(1, 13):
        row = []
        for k in range(56):
            a = TAU * k / 56
            u = Vector((math.cos(a), math.sin(a), 0))
            q = 0.235 * (1 + 0.16 * noise.noise(u * 1.7 + sd) + 0.07 * noise.noise(u * 6 + sd) + 0.05 * noise.noise(u * 17 + sd)) * i / 12
            c = Vector((u.x * q, u.y * q * 0.88, 0))
            t = i / 12
            c.z = 0.0 if i == 12 else 0.0125 * (1 - t) ** 0.8 + 0.0045 * (1 - t) ** 0.5 * noise.noise(c * 38 + sd) + 0.0010 * noise.noise(c * 130 + sd) + 0.0014
            row.append(bm.verts.new(c))
        rows.append(row)
    for k in range(56):
        bm.faces.new((rows[0][0], rows[1][k], rows[1][(k + 1) % 56]))
        for a_, b_ in zip(rows[1:], rows[2:]):
            bm.faces.new((a_[k], b_[k], b_[(k + 1) % 56], a_[(k + 1) % 56]))
    bm.faces.new([v for v in rows[-1]][::-1])
    parts.append(F.finalize_bmesh(bm, 'Earth', root, clay_break_mat('M_QN04h_Earth', (0.225, 0.120, 0.075)), grain_axis='X', smooth=True, seed=19))
    bm, tv = bmesh.new(), []
    for k in range(190):   # clay crumbs and chips
        a, q = rng.uniform(0, TAU), 0.285 * math.sqrt(rng.uniform(0.45, 1.0))
        s = rng.uniform(0.0022, 0.0075) * (1.25 - 0.5 * q / 0.27)
        g = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=s)['verts'] if s > 0.0055 else bmesh.ops.create_cube(bm, size=s * 1.5)['verts']
        M = Matrix.Translation((q * math.cos(a), q * math.sin(a) * 0.88, s * 0.42)) @ Matrix.Rotation(rng.uniform(0, TAU), 4, 'Z') @ Matrix.Rotation(rng.uniform(-0.5, 0.5), 4, 'X') @ Matrix.Diagonal((1.3, 1.0, 0.65, 1))
        for v in g:
            v.co = M @ (v.co * rng.uniform(0.75, 1.2))
        tv += [rng.random()] * len(g)
    o = F.finalize_bmesh(bm, 'Crumbs', root, clay_break_mat('M_QN04h_Crumbs', (0.34, 0.165, 0.098)), grain_axis='X', smooth=False, seed=9)
    F.set_point_attr(o.data, 'tv', tv)
    parts.append(o)
    return root, parts, [], {'name_zh': '一堆碎陶片', 'size': 'about 0.56 x 0.50 m, 0.16 m high', 'collision': False,
                             'origin_axis': "origin under the pile's middle; its edge is uneven, so x is not the bounds centre",
                             'note': '破缸和破碗的碎片堆：每片都是從拉坯罐壁上切下來的弧片，外面有釉、裡面是素胎、斷口是紅陶土；一大片褐釉罐肩、一截帶口沿的綠釉罐頸、半只米白碗、一段有稜的褐釉缸口，'
                                     '下面和旁邊是十幾片手掌大的和三十多片小的，用真實掉落疊成，底下一層踩碎的紅土、外圈散著碎屑。'}


# ------------------------------------------------------------------ QN03f cloth-covered jar
def build_jar_cloth():
    root = F.make_empty('QN03f_Jar_Cloth_Root')
    mat = _retint(_desat(qc.glaze('M_QN03f_Jar_Cloth_Glaze', 'celadon', 17.9), 0.42, 1.0), (0.86, 0.84, 0.74), patina_k=0.25, up_dust=0.15, floor_h=0.04)
    wear_low(mat, 0.050, clay=(0.30, 0.21, 0.14), seed=8.3, chips=0.76)
    wall = [(64, 6), (76, 14), (103, 52), (116, 96), (112, 134), (93, 161), (72, 174), (64, 179), (62, 187)]
    dens = E.C.densify_profile(wall, max_step_mm=6.0)
    foot = dens[0][0]
    out = [(0, 3), (foot - 6, 3), (foot - 5, 0), (foot - 1, 0), (foot + 1, 2), *dens[1:]]
    rim = [(65, 191), (68, 196), (66, 201), (61, 202), (56, 198), (54, 188), (57, 178)]
    inner = [(r_ - 5, z) for r_, z in reversed(dens) if 12 < z < 172]
    parts = [E.C.revolve('Jar_Cloth_Body', E.C.densify_profile(out + rim + inner + [(foot - 7, 10), (0, 10)], max_step_mm=6.0), root, mat,
                         phase=0.9, handthrown=True, mouth_z=202, foot_cutoff_mm=6.0, rib_amp_mm=0.5)]
    skin = sorted([(z, r_) for r_, z in dens[1:] + rim[:3]])

    def jr(z):   # the jar's outside radius (m) at a height (m)
        z *= 1000
        for (z0, r0), (z1, r1) in zip(skin, skin[1:]):
            if z <= z1:
                return (r0 + (r1 - r0) * max(0.0, (z - z0) / max(z1 - z0, 1e-6))) * 0.001
        return skin[-1][1] * 0.001
    # the cloth: a square of coarse linen over the mouth, drawn in under the lip by string; its skirt stands out in folds
    NA, zt, rt, T = 88, 0.1855, 0.0662, 0.0016
    cap = [(0.0, 0.2058), (0.018, 0.2056), (0.040, 0.2060), (0.056, 0.2066), (0.0660, 0.2054), (0.0708, 0.2016), (0.0712, 0.1975), (0.0688, 0.1935), (rt, zt)]
    sd = Vector((3.3, 1.7, 8.1))

    def pleat(a):
        q = noise.noise(Vector((math.cos(a) * 1.6, math.sin(a) * 1.6, 0.0)) + sd)
        p_ = 0.5 + 0.5 * math.sin(13 * a + 4.0 * q)
        return p_ ** 1.4 * (0.60 + 0.40 * math.sin(4 * a + 6 * q + 1.0) ** 2)

    def hem(a):   # the four corners of the square hang lowest, the edge is torn
        corner = max(0.0, math.cos(2 * (a - 0.5))) ** 3
        return 0.0330 + 0.021 * corner + 0.0040 * noise.noise(Vector((math.cos(a) * 9, math.sin(a) * 9, 2.0)) + sd) + 0.0030 * noise.noise(Vector((math.cos(a) * 31, math.sin(a) * 31, 5.0)) + sd)
    NS, zs = 8, zt - 0.0074
    rs = max(rt, jr(zs) + 0.0016)
    bm, lay = bmesh.new(), []
    for side in (0, 1):
        c0 = bm.verts.new((0, 0, cap[0][1] - side * T))
        rows = []
        for r_, z in cap[1:]:
            row = []
            for i in range(NA):
                a = TAU * i / NA
                e = min(1.0, r_ / 0.07)
                tie = math.exp(-((z - zt) / 0.006) ** 2)
                w = 0.0009 * e * math.sin(23 * a + 5 * noise.noise(Vector((a, 0, 0)))) * (0.35 + 0.35 * tie) + 0.0030 * e ** 4 * (pleat(a) - 0.25) * (1 if z < 0.206 else 0.5) * (1 - tie)
                zz = z + (0.0012 * noise.noise(Vector((r_ * math.cos(a) * 45, r_ * math.sin(a) * 45, 0)) + sd) if z > 0.2 else 0.0) - 0.0018 * (1 - e) ** 2
                q = max(0.002, r_ + max(w, -0.0004) - side * T)
                row.append(bm.verts.new((q * math.cos(a), q * math.sin(a), zz - (side * T if r_ < 0.066 else 0.0))))
            rows.append(row)
        for k in range(0, NS + 1):
            row = []
            for i in range(NA):
                a = TAU * i / NA
                t = k / NS
                z = zs - hem(a) * t
                f = pleat(a)
                stand = rs + hem(a) * t * (0.32 + 1.15 * f) * min(1.0, 0.25 + 2.2 * t) + 0.022 * f * t
                q = max(stand, jr(z) + (0.0016 + 0.0016 * min(1.0, t * 3)) + 0.007 * f * t) - side * T
                row.append(bm.verts.new((q * math.cos(a), q * math.sin(a), z + 0.0075 * t * f)))
            rows.append(row)
        for i in range(NA):
            i2 = (i + 1) % NA
            tri = (c0, rows[0][i], rows[0][i2])
            bm.faces.new(tri if side == 0 else tri[::-1])
            for a_, b_ in zip(rows, rows[1:]):
                f_ = (a_[i], b_[i], b_[i2], a_[i2])
                bm.faces.new(f_ if side == 0 else f_[::-1])
        lay.append(rows[-1])
    for i in range(NA):
        i2 = (i + 1) % NA
        bm.faces.new((lay[0][i], lay[1][i], lay[1][i2], lay[0][i2]))
    ends = [v.co.copy() for v in lay[0]]
    from mathutils.bvhtree import BVHTree
    body = parts[0].data
    tree = BVHTree.FromPolygons([v.co for v in body.vertices], [p.vertices[:] for p in body.polygons])
    bm.verts.index_update()
    half, neck = len(bm.verts) // 2, rt
    for v in bm.verts:
        need = 0.0014 + (T if v.index < half else 0.0)
        hit, nrm, _, _ = tree.find_nearest(v.co)
        gap = (v.co - hit).dot(nrm)
        if v.co.z < 0.2 and gap < need:
            v.co += nrm * (need - gap)
        if v.index < half and abs(v.co.z - zt) < 0.0042:
            neck = max(neck, v.co.xy.length)
    m_c = E.cloth_mat('M_QN03f_Jar_Cloth_Cloth', col=(0.46, 0.365, 0.25))
    for nd in m_c.node_tree.nodes:   # a finer linen than the hessian of the shop's sacks
        if nd.type == 'MAPPING':
            nd.inputs['Scale'].default_value = [q * 1.9 for q in nd.inputs['Scale'].default_value]
    cloth = F.finalize_bmesh(bm, 'Cloth', root, m_c, grain_axis='Z', smooth=True, seed=72)
    parts.append(small_uv(cloth, lambda p: 1.0))
    rng, st = random.Random(17), Strands()
    for k in range(70):   # threads pulled out of the torn edge
        i = rng.randrange(NA)
        p = ends[i].lerp(ends[(i + 1) % NA], rng.random())
        o_ = Vector((p.x, p.y, 0)).normalized()
        s_ = Vector((-o_.y, o_.x, 0))
        d = (o_ * rng.uniform(0.1, 0.7) + s_ * rng.uniform(-0.6, 0.6) - Vector((0, 0, 1))).normalized()
        l = rng.uniform(0.004, 0.011)
        b = p - o_ * 0.0008 + Vector((0, 0, 0.0025))
        st.add([b, b + d * (l * 0.5 + 0.0025), b + d * (l + 0.0025) + s_ * rng.uniform(-0.002, 0.002)], [0.0006, 0.0005, 0.0004], tv=rng.random(), kind='t')
    parts.append(st.done('Threads', root, fibre_mat('M_QN03f_Threads', (0.34, 0.27, 0.18), (0.52, 0.42, 0.29), dust=0.0), masters=20))
    m_r = twine('M_QN03f_Jar_Cloth_String')
    rope, p0, o_ = wrap('String', root, m_r, [(0, 0, neck + 0.0019)], zt, 0.0025, turns=2, n=48, seed=3, facing=-1.35)
    parts.append(rope)
    parts += bow('Bow', root, m_r, p0, o_, 0.0025, loop=0.022, tail=0.046, seed=5)
    return root, parts, [], {'name_zh': '青釉矮罐（布蒙口、麻線綁）', 'size': '0.24 x 0.24 x 0.21 m', 'collision': False,
                             'note': '矮胖灰青釉罐，腳邊釉磨掉露胎；口上蒙一塊粗麻布，麻線在口沿下繞兩圈打蝴蝶結，布邊往外撐開一褶一褶、四角垂得長，邊緣撕得不齊、有散線。'}


# ------------------------------------------------------------------ brickwork: QN03d stove, QN03l counter
HEAD, SET = 0.115, 0.0044       # a brick's width (its end, seen at every other course of a corner); mortar 4 mm behind the brick faces


def brick(bm, tvs, rng, o, ua, uo, x0, x1, cz, bh, depth=HEAD - 0.004):
    """One whole brick let into the wall: its face proud of the wall line, arrises worn uneven, corners knocked off."""
    n = max(1, round((x1 - x0) / 0.08))
    out, tilt, up = qd.PROUD + rng.uniform(-0.0014, 0.0010), rng.uniform(-0.008, 0.008), Vector((0, 0, 1))
    cz += rng.uniform(-0.0010, 0.0010)
    z0, z1, xm = -bh / 2, bh / 2, (x0 + x1) / 2
    ring = [(x0 + (x1 - x0) * i / n, z0) for i in range(n + 1)] + [(x1 - (x1 - x0) * i / n, z1) for i in range(n + 1)]

    def P(x, z, h):
        return o + ua * x + up * (cz + z + (x - xm) * tilt) + uo * h
    vb = len(bm.verts)
    A, B_, C_ = [], [], []
    for i, (x, z) in enumerate(ring):
        corner = i in (0, n, n + 1, 2 * n + 1)
        w = rng.uniform(0.0022, 0.0045) + (rng.uniform(0.0, 0.007) if corner and rng.random() < 0.45 else 0.0)
        sx, sz = (1 if x < xm else -1), (1 if z < 0 else -1)
        kx = 1.0 if corner else 0.0
        A.append(bm.verts.new(P(x + sx * w * kx, z + sz * w, out)))
        B_.append(bm.verts.new(P(x + sx * 0.35 * (w - 0.002) * kx, z + sz * 0.3 * (w - 0.002), out - w * 0.9)))
        C_.append(bm.verts.new(P(x, z, out - depth)))
    m = len(ring)
    bm.faces.new(A)
    bm.faces.new(C_[::-1])
    for i in range(m):
        j = (i + 1) % m
        bm.faces.new((A[j], A[i], B_[i], B_[j]))
        bm.faces.new((B_[j], B_[i], C_[i], C_[j]))
    tvs += [min(1.0, max(0.0, rng.gauss(0.5, 0.24)))] * (len(bm.verts) - vb)


def course(s0, s1, from_end=False):
    """One course of bricks from s0 to s1, laid from the corner; the last ones cut so that no sliver is left."""
    bl, J = qd.BRICK[0], qd.JOINT
    a, out = 0.0, []
    L_ = s1 - s0
    while L_ - a > 0.02:
        b = min(a + bl, L_)
        if 0 < L_ - b - J < 0.07:          # what is left would be a sliver: share it with this one
            b = a + (L_ - a - J) / 2
        out.append((a, b))
        a = b + J
    return [(s1 - b, s1 - a) for a, b in out] if from_end else [(s0 + a, s0 + b) for a, b in out]


def brick_mesh(root, mat, bm, tvs, field, visible):
    """The bricks as one object: a brick of the scan on each, `lime` (the wash left where the coat fell), little atlas for
    what is buried in the wall."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('Bricks')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    qd.scan_uv_per_brick(me)
    F.set_point_attr(me, 'tv', tvs)
    F.set_point_attr(me, 'lime', [min(1.0, max(0.0, 1 + field(v.co) / 0.16)) for v in me.vertices])
    o = bpy.data.objects.new('Bricks', me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = root
    return small_uv(o, lambda p: 1.0 if visible(p) else 0.10)


def lime_coat(name, root, mat, faces, field, top=0.0055, sink=0.004, s=0.009, seed=3):
    """The lime coat where it has held (field > 0): the torn edge is the field's own contour (marching squares), the skin
    is dense near it and coarse inside, 5 mm thick and thinning to the break. faces = (origin, along, out, length, height)."""
    from mathutils.geometry import delaunay_2d_cdt
    bm, up, sd, eps = bmesh.new(), Vector((0, 0, 1)), Vector((seed * 1.7, seed * 2.9, seed * 0.6)), 2e-4
    for (o, ua, uo, length, height) in faces:
        o, ua, uo = Vector(o), Vector(ua), Vector(uo)
        nu, nv = int(length / s), int(height / s)
        us = [-eps] + [length * i / nu for i in range(nu + 1)] + [length + eps]
        vs = [-eps] + [height * j / nv for j in range(nv + 1)] + [height + eps]
        fv = [[-1.0 if i in (0, nu + 2) or j in (0, nv + 2) else field(o + ua * us[i] + up * vs[j]) for j in range(nv + 3)] for i in range(nu + 3)]
        pts, nxt = {}, {}

        def cut(i, j, i2, j2):
            key = (min((i, j), (i2, j2)), max((i, j), (i2, j2)))
            if key not in pts:
                a, b = fv[i][j], fv[i2][j2]
                t = min(0.97, max(0.03, a / (a - b)))
                pts[key] = (us[i] + (us[i2] - us[i]) * t, vs[j] + (vs[j2] - vs[j]) * t)
            return key
        for i in range(nu + 2):
            for j in range(nv + 2):
                c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                pos = [fv[a][b] > 0 for a, b in c]
                if all(pos) or not any(pos):
                    continue
                ent = [k for k in range(4) if not pos[k] and pos[(k + 1) % 4]]      # walk with the coat on the left
                ext = [k for k in range(4) if pos[k] and not pos[(k + 1) % 4]]
                for e in ent:
                    x = next(q for q in ((e + 1) % 4, (e + 2) % 4, (e + 3) % 4) if q in ext)
                    nxt[cut(*c[x], *c[(x + 1) % 4])] = cut(*c[e], *c[(e + 1) % 4])
        loops, left = [], dict(nxt)
        while left:
            k0, k = next(iter(left)), None
            lp, k = [k0], left.pop(k0)
            while k != k0 and k in left:
                lp.append(k)
                k = left.pop(k)
            if len(lp) >= 16:
                P = [Vector(pts[q]) for q in lp]
                P = [P[q] * 0.5 + (P[q - 1] + P[(q + 1) % len(P)]) * 0.25 for q in range(len(P))]
                Q_ = [P[0]]
                for q in P[1:]:                      # points closer than 4 mm say nothing
                    if (q - Q_[-1]).length > 0.004:
                        Q_.append(q)
                if len(Q_) > 8:
                    loops.append(Q_)
        if not loops:
            continue
        co, ed = [], []
        for P in loops:
            b0 = len(co)
            co += P
            ed += [(b0 + q, b0 + (q + 1) % len(P)) for q in range(len(P))]
        nb = len(co)
        for i in range(1, nu + 2):
            for j in range(1, nv + 2):
                if fv[i][j] <= 0:
                    continue
                near = [min(fv[min(max(i + a, 0), nu + 2)][min(max(j + b, 0), nv + 2)] for a in (-r_, 0, r_) for b in (-r_, 0, r_)) > 0 for r_ in (1, 2)]
                if near[0] and ((not near[1] and (i + j) % 2 == 0) or (i % 6 == 0 and j % 6 == 0)):
                    co.append(Vector((us[i], vs[j])))
        V, _, T, orig, _, _ = delaunay_2d_cdt(co, ed, [], 0, 1e-6)

        def inside(x, y):
            c = False
            for P in loops:
                for q in range(len(P)):
                    a, b = P[q - 1], P[q]
                    if (a.y > y) != (b.y > y) and x < a.x + (y - a.y) * (b.x - a.x) / (b.y - a.y):
                        c = not c
            return c
        T = [t for t in T if inside(sum(V[q].x for q in t) / 3, sum(V[q].y for q in t) / 3)]
        rim = {q for q in range(len(V)) if any(w < nb for w in orig[q])}
        fr, bk, inn = {}, {}, {}
        for t in T:
            c = sum((V[q] for q in t), Vector((0, 0))) / 3
            for q in t:
                inn[q] = inn.get(q, Vector((0, 0))) + (c - V[q])
        for q in {q for t in T for q in t}:
            p = o + ua * V[q].x + up * V[q].y
            lump = 0.0016 * noise.noise(p * 11.0 + sd) + 0.0009 * noise.noise(p * 45.0 + sd)
            h = top * (0.42 + 0.25 * noise.noise(p * 60 + sd)) if q in rim else top + lump
            fr[q] = bm.verts.new(p + uo * (qd.PROUD + h))
            u_ = inn[q].normalized() * 0.0017 if q in rim and inn[q].length > 1e-9 else Vector((0, 0))
            bk[q] = bm.verts.new(p + ua * u_.x + up * u_.y + uo * (qd.PROUD - sink))
        cnt = {}
        for t in T:
            a, b, c = t
            if (V[b] - V[a]).cross(V[c] - V[a]) * (1 if ua.cross(up).dot(uo) > 0 else -1) < 0:
                a, b, c = a, c, b
            bm.faces.new((fr[a], fr[b], fr[c]))
            bm.faces.new((bk[c], bk[b], bk[a]))
            for e in ((a, b), (b, c), (c, a)):
                cnt[e] = 1
        for a, b in cnt:
            if (b, a) not in cnt:
                bm.faces.new((fr[b], fr[a], bk[a], bk[b]))
    ob = F.finalize_bmesh(bm, name, root, mat, grain_axis='X', tv_val=0.5, smooth=True, seed=seed)
    _sharpen(ob, 45)
    outs = [Vector(f[2]) for f in faces]
    return small_uv(ob, lambda p: 0.10 if min(p.normal.dot(u) for u in outs) < -0.9 and all(p.normal.dot(u) < 0.9 for u in outs) else 1.0)


def soot(N, L, sep, c):
    """Smoke marks up the stove's front: blackest right over each stoke hole, spreading and thinning upward, their edges
    broken by noise; a brown haze under the top."""
    x, y, z = sep.outputs['X'], sep.outputs['Y'], sep.outputs['Z']
    M_ = lambda op, a, b: F._mth(N, L, op, a, b)
    n = M_('SUBTRACT', F._nz(N, L, 6.0, detail=8, rough=0.68), 0.5)
    front = M_('SUBTRACT', 1.0, F._mask(N, L, y, -qd.D_ / 2 + 0.02, -qd.D_ / 2 + 0.10))
    tot = None
    for (xc, w, zs, sill) in qd.HOLES:
        rise = M_('MAXIMUM', M_('SUBTRACT', z, zs + w * 0.50), 0.0)
        half = M_('ADD', w * 0.72, M_('MULTIPLY', rise, 0.34))
        d = M_('ADD', M_('DIVIDE', M_('ABSOLUTE', M_('SUBTRACT', x, xc), 0.0), half), M_('MULTIPLY', n, 1.1))
        k = M_('SUBTRACT', 1.0, F._mask(N, L, d, 0.50, 1.50))
        k = M_('MULTIPLY', k, M_('SUBTRACT', 1.0, M_('MULTIPLY', rise, 0.22)))
        k = M_('MULTIPLY', k, F._mask(N, L, z, sill + w * 0.4, zs + w * 0.5))
        tot = k if tot is None else M_('MAXIMUM', tot, k)
    haze = M_('MULTIPLY', F._mask(N, L, M_('ADD', z, M_('MULTIPLY', n, 0.25)), qd.BODY_H - 0.42, qd.BODY_H + 0.0), 0.88)
    c = F._mix(N, L, M_('MULTIPLY', haze, front), c, (0.30, 0.24, 0.18), 'MULTIPLY')
    return F._mix(N, L, M_('MULTIPLY', M_('MULTIPLY', tot, front), 0.985), c, (0.0065, 0.0055, 0.0050))


def _wall_common(N, L, c, tc, sep, n1, smoke, moss):
    """What brick, mortar and lime share: damp and moss at the foot, soot over the stoke holes, shadow in the joints."""
    foot = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, F._mth(N, L, 'ADD', sep.outputs['Z'], F._mth(N, L, 'MULTIPLY', n1, 0.20)), 0.10, 0.24))
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', foot, 0.60), c, (0.40, 0.38, 0.33), 'MULTIPLY')
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'MULTIPLY', foot, F._mask(N, L, F._nz(N, L, 30.0, detail=6, rough=0.7), 0.44, 0.60)), moss), c, (0.060, 0.072, 0.026))
    if smoke:
        c = soot(N, L, sep, c)
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.012
    return F._mix(N, L, 0.75, c, F._ramp(N, L, ao.outputs['AO'], [(0.15, (0.34, 0.32, 0.30)), (0.85, (1, 1, 1))]), 'MULTIPLY')


def wall_brick_mat(name, smoke=False, moss=0.6, tint=(1.0, 1.0, 1.0)):
    """Old blue-grey brick: one brick of the Bricks058 scan on each, no two the same shade, a whitish wash of lime where the
    coat has come off beside it."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    tc = N.new('ShaderNodeTexCoord').outputs['Object']
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc, sep.inputs[0])
    tv = N.new('ShaderNodeAttribute'); tv.attribute_name = 'tv'
    li = N.new('ShaderNodeAttribute'); li.attribute_name = 'lime'
    n1 = F._nz(N, L, 14.0, detail=8, rough=0.65)
    bk = S.pbr(N, L, 'Bricks058', S.uv_vec(N, L, 'ScanUV'))
    c = S.huesat(N, L, bk['Color'], hue=0.54, sat=1.15, val=2.9)
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, tv.outputs['Fac'], [(0.0, (0.52, 0.55, 0.60)), (0.35, (0.82, 0.88, 0.98)), (0.7, (1.02, 1.03, 1.05)), (1.0, (1.22, 1.14, 1.02))]), 'MULTIPLY')
    c = F._mix(N, L, 1.0, c, tint, 'MULTIPLY')
    c = F._mix(N, L, 0.5, c, F._ramp(N, L, F._nz(N, L, 5.0, detail=6, rough=0.62), [(0.3, (0.62, 0.60, 0.58)), (0.7, (1.10, 1.08, 1.04))]), 'MULTIPLY')
    wash = F._mth(N, L, 'MULTIPLY', li.outputs['Fac'], F._mask(N, L, F._nz(N, L, 38.0, detail=7, rough=0.7), 0.42, 0.66))
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', wash, 0.62), c, (0.44, 0.41, 0.35))
    L.new(_wall_common(N, L, c, tc, sep, n1, smoke, moss), B.inputs['Base Color'])
    L.new(F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, bk['Roughness']), 0.25), 0.72), B.inputs['Roughness'])
    L.new(F._bump(N, L, S.to_fac(N, L, bk['Displacement']), strength=0.8, dist=0.003), B.inputs['Normal'])
    return m


def wall_mortar_mat(name, stove=False, moss=0.6):
    """Lime mortar in the joints, pale grey and sandy; on the stove black inside the fireboxes and pot holes."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    tc = N.new('ShaderNodeTexCoord').outputs['Object']
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc, sep.inputs[0])
    n1 = F._nz(N, L, 14.0, detail=8, rough=0.65)
    g = S.pbr(N, L, 'Ground103', S.box_vec(N, L, 0.30), box=True, keys=('Color', 'Displacement'))
    bw = N.new('ShaderNodeRGBToBW'); L.new(g['Color'], bw.inputs[0])
    c = F._mix(N, L, 1.0, F._ramp(N, L, bw.outputs[0], [(0.05, (0.62, 0.60, 0.57)), (0.30, (1.12, 1.10, 1.06))]),
               F._ramp(N, L, F._nz(N, L, 6.0, detail=6), [(0.3, (0.215, 0.190, 0.155)), (0.7, (0.36, 0.33, 0.28))]), 'MULTIPLY')
    c = _wall_common(N, L, c, tc, sep, n1, stove, moss)
    if stove:
        x, y, z = sep.outputs['X'], sep.outputs['Y'], sep.outputs['Z']
        ins = F._mask(N, L, F._mth(N, L, 'MAXIMUM', F._mth(N, L, 'ABSOLUTE', x), F._mth(N, L, 'ADD', F._mth(N, L, 'ABSOLUTE', y), (qd.L_ - qd.D_) / 2)), qd.L_ / 2 - 0.030, qd.L_ / 2 - 0.004)
        burnt = F._mth(N, L, 'SUBTRACT', 1.0, ins)
        c = F._mix(N, L, burnt, c, F._ramp(N, L, n1, [(0.3, (0.010, 0.009, 0.008)), (0.7, (0.030, 0.024, 0.020))]))
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.95
    L.new(F._bump(N, L, S.to_fac(N, L, g['Displacement']), strength=0.6, dist=0.0014), B.inputs['Normal'])
    return m


def lime_mat(name, smoke=False, moss=0.4):
    """Old lime coat: grey-cream, water-stained, hair cracks, its broken edge paler and gritty (Plaster007 scan)."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    tc = N.new('ShaderNodeTexCoord').outputs['Object']
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc, sep.inputs[0])
    n1 = F._nz(N, L, 14.0, detail=8, rough=0.65)
    pl = S.pbr(N, L, 'Plaster007', S.box_vec(N, L, 0.6, (0.3, 0.1, 0.0)), box=True)
    c = F._mix(N, L, 1.0, S.huesat(N, L, pl['Color'], sat=0.55, val=0.95), (0.80, 0.755, 0.665), 'MULTIPLY')
    c = F._mix(N, L, 0.85, c, F._ramp(N, L, F._nz(N, L, 3.6, detail=8, rough=0.68), [(0.30, (0.50, 0.46, 0.39)), (0.50, (0.86, 0.83, 0.77)), (0.70, (1.06, 1.04, 1.00))]), 'MULTIPLY')
    c = F._mix(N, L, 0.6, c, F._ramp(N, L, F._nz(N, L, 19.0, detail=8, rough=0.7, stretch=(1, 1, 0.28)), [(0.30, (0.60, 0.55, 0.47)), (0.52, (1, 1, 1))]), 'MULTIPLY')   # runs of dirty water
    vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 9.0
    wn = N.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 16.0; wn.inputs['Detail'].default_value = 5.0; L.new(tc, wn.inputs['Vector'])
    ad = N.new('ShaderNodeVectorMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = (0.10, 0.10, 0.10)
    L.new(wn.outputs['Color'], ad.inputs[0]); L.new(tc, ad.inputs[2]); L.new(ad.outputs[0], vo.inputs['Vector'])
    cr = F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, vo.outputs['Distance'], 0.006, 0.022)), F._mask(N, L, F._nz(N, L, 4.4, detail=3), 0.50, 0.62))
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', cr, 0.75), c, (0.30, 0.27, 0.22), 'MULTIPLY')
    L.new(_wall_common(N, L, c, tc, sep, n1, smoke, moss), B.inputs['Base Color'])
    L.new(F._mth(N, L, 'ADD', 0.80, F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, pl['Roughness']), 0.15)), B.inputs['Roughness'])
    L.new(F._bump(N, L, F._mth(N, L, 'SUBTRACT', S.to_fac(N, L, pl['Displacement']), cr), strength=0.8, dist=0.002), B.inputs['Normal'])
    return m


def _nz3(p, f, s):
    return noise.noise(p * f + Vector((s, s * 1.7, s * 0.6)))


def _torn(p, s):
    """Ragged-edge noise shared by the two coats, three sizes of tear."""
    return 0.12 * _nz3(p, 8.0, s) + 0.055 * _nz3(p, 21.0, s + 3) + 0.026 * _nz3(p, 58.0, s + 7)


def stove_bricks(root, mat):
    """The stove's four walls: whole bricks in running bond, stretcher and header by turns at the corners, cut round the two
    stoke holes; wedge bricks on edge over each arch, bricks on end down the jambs."""
    rng, bm, tvs, J = random.Random(7), bmesh.new(), [], qd.JOINT
    L_, D_, H = qd.L_, qd.D_, qd.BODY_H
    n_c = int(H / qd.COURSE)
    ch = H / n_c
    bh = ch - J
    X, Y = Vector((1, 0, 0)), Vector((0, 1, 0))
    ring_h = 0.104

    def clip(x0, x1, z0, z1):
        out = [(x0, x1)]
        for (xc, w, zs, sill) in qd.HOLES:
            r_ = w / 2 - 0.004 + ring_h + J
            ivs = [(xc - r_, xc + r_)] if z0 < zs and z1 > sill - 0.004 else []
            if z1 > zs and z0 < zs + r_:
                hw = math.sqrt(max(r_ ** 2 - (max(z0, zs) - zs) ** 2, 0.0))
                ivs.append((xc - hw, xc + hw))
            for a, b in ivs:
                out = [q for p0, p1 in out for q in (((p0, p1),) if b <= p0 or a >= p1 else ((p0, a), (b, p1)))]
        return [(a, b) for a, b in out if b - a > 0.022]
    for k in range(n_c):
        cz = ch * k + J / 2 + bh / 2
        for o, ua, uo, ln, par in ((Vector((-L_ / 2, -D_ / 2, 0)), X, -Y, L_, 0), (Vector((L_ / 2, D_ / 2, 0)), -X, Y, L_, 0),
                                   (Vector((L_ / 2, -D_ / 2, 0)), Y, X, D_, 1), (Vector((-L_ / 2, D_ / 2, 0)), -Y, -X, D_, 1)):
            thro = k % 2 == par
            s0, s1 = (-qd.PROUD, ln + qd.PROUD) if thro else (HEAD - qd.PROUD + J, ln - HEAD + qd.PROUD - J)
            for a, b in course(s0, s1):
                for p0, p1 in (clip(a - L_ / 2, b - L_ / 2, cz - bh / 2, cz + bh / 2) if uo.y < 0 else [(a - L_ / 2, b - L_ / 2)]):
                    brick(bm, tvs, rng, o, ua, uo, p0 + L_ / 2, p1 + L_ / 2, cz, bh)
    y0 = -(D_ / 2 + qd.PROUD)
    for (xc, w, zs, sill) in qd.HOLES:
        r_in, r_out, n = w / 2 - 0.004, w / 2 - 0.004 + ring_h, 11 if w > 0.25 else 9
        for i in range(n):
            a0, a1 = math.pi * i / n + 0.004 / r_in, math.pi * (i + 1) / n - 0.004 / r_in
            vb, dy = len(bm.verts), rng.uniform(-0.0012, 0.0014)
            dr = rng.uniform(-0.004, 0.003)
            c = [(r_in, a0), (r_out + dr, a0 - 0.0 * i), (r_out + dr, a1), (r_in, a1)]
            f = [bm.verts.new((xc + (q + (0.0035 if q == r_in else -0.0035)) * math.cos(a + (0.0028 / q if a == a0 else -0.0028 / q)), y0 + dy,
                               zs + (q + (0.0035 if q == r_in else -0.0035)) * math.sin(a + (0.0028 / q if a == a0 else -0.0028 / q)))) for q, a in c]
            g = [bm.verts.new((xc + q * math.cos(a), y0 + dy + 0.0032, zs + q * math.sin(a))) for q, a in c]
            b = [bm.verts.new((xc + q * math.cos(a), y0 + 0.075, zs + q * math.sin(a))) for q, a in c]
            bm.faces.new(f)
            bm.faces.new(b[::-1])
            for u, v in ((f, g), (g, b)):
                for j in range(4):
                    bm.faces.new((u[(j + 1) % 4], u[j], v[j], v[(j + 1) % 4]))
            tvs += [min(1.0, max(0.0, rng.gauss(0.45, 0.24)))] * (len(bm.verts) - vb)
        for sx in (-1, 1):
            nj = max(1, round((zs - sill) / 0.066))
            for i in range(nj):
                hz = (zs - 0.004 - sill) / nj
                xa = sorted((xc + sx * r_in, xc + sx * r_out))
                brick(bm, tvs, rng, Vector((0, -D_ / 2, 0)), X, -Y, xa[0], xa[1], sill + hz * (i + 0.5), hz - J, depth=0.080)
    return bm, tvs


def stove_field(p):
    side = min(1.0, max(0.0, (abs(p.x) - 0.40) / 0.24))
    f = -0.215 + 0.27 * side + 0.42 * (p.z - 0.42) + 0.42 * _nz3(p, 3.1, 21.0) + _torn(p, 5.0)
    if p.y < -0.3:
        f -= 0.55 * math.exp(-(min(abs(p.x - h[0]) for h in qd.HOLES) / 0.20) ** 2)
    return f


def build_stove():
    keep = qd.brick_mat, qd.core_mat, qd.build_bricks, qd.qb
    hx, hy = qd.L_ / 2, qd.D_ / 2
    try:
        qd.brick_mat = lambda: wall_brick_mat('M_QN03d_Brick', smoke=True, moss=0.75)
        qd.core_mat = lambda: wall_mortar_mat('M_QN03d_Mortar', stove=True, moss=0.75)
        qd.build_bricks = lambda root, mat: brick_mesh(root, mat, *stove_bricks(root, mat), stove_field,
                                                       lambda p: abs(p.center.x) > hx - 0.002 or abs(p.center.y) > hy - 0.002)
        stain = {'M_QN03d_TopWood': (0.40, 0.30, 0.215)}
        qd.qb = _Swap(qb, teahouse_wood=lambda n, **k: qb.teahouse_wood(n, **{**k, 'stain': stain.get(n, k.get('stain'))}))
        root, parts, det, meta = qd.build_stove()
    finally:
        qd.brick_mat, qd.core_mat, qd.build_bricks, qd.qb = keep
    core = next(o for o in parts if o.name.startswith('Core'))
    for v in core.data.vertices:   # the mortar comes forward to 4 mm behind the brick faces (it stood 14 mm back: black slots)
        for i, h in ((0, hx), (1, hy)):
            if abs(abs(v.co[i]) - (h - (qd.SKIN - qd.PROUD) + 0.004)) < 2e-4:
                v.co[i] = math.copysign(h + qd.PROUD - SET, v.co[i])
    small_uv(core, 0.40)
    for o in parts:
        if o.name.startswith('TopBoard'):
            small_uv(o, lambda p: 0.12 if p.normal.z < -0.7 else 1.0)
    rng, bm = random.Random(31), bmesh.new()   # black and ash-grey charcoal filling the bed between the glowing lumps
    lit = []
    for o in parts:
        if o.name.startswith('Glow_'):
            b2 = bmesh.new(); b2.from_mesh(o.data)
            left = set(b2.verts)
            while left:
                st_, isl = [left.pop()], []
                while st_:
                    v = st_.pop(); isl.append(v.co.copy())
                    for e_ in v.link_edges:
                        w = e_.other_vert(v)
                        if w in left:
                            left.remove(w); st_.append(w)
                c = sum(isl, Vector()) / len(isl)
                lit.append((c, max((q - c).xy.length for q in isl)))
            b2.free()
    tone = []
    for (xc, w, zs, sill) in qd.HOLES:
        for i in range(500):
            q = rng.uniform(0.008, 0.021)
            c = Vector((xc + rng.uniform(-w / 2 + 0.022, w / 2 - 0.022), -hy + rng.uniform(0.045, 0.34), sill + q * 0.50))
            if any((c - p).xy.length < (q + p_r) * 1.03 for p, p_r in lit):
                continue
            lit.append((c, q))
            g = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=q)['verts']
            for v in g:
                v.co = c + Vector((v.co.x * rng.uniform(0.75, 1.0), v.co.y * rng.uniform(0.75, 1.0), v.co.z * rng.uniform(0.6, 0.9)))
            tone += [rng.random() ** 2] * len(g)
    o = F.finalize_bmesh(bm, 'Coals', root, bean_mat('M_QN03d_Coal', (0.012, 0.011, 0.010), (0.16, 0.15, 0.14), 0.92), grain_axis='X', smooth=False, seed=9)
    F.set_point_attr(o.data, 'tv', tone)
    parts.append(small_uv(o, 0.7))
    X, Y = (1, 0, 0), (0, 1, 0)
    e, t, H = qd.PROUD + 0.0055, qd.PROUD - 0.004, qd.BODY_H - 0.002
    H, z0 = H - 0.0016, 0.0016
    faces = [((-hx - e, -hy, z0), X, (0, -1, 0), 2 * (hx + e), H), ((hx + e, hy, z0), (-1, 0, 0), Y, 2 * (hx + e), H),
             ((hx, -hy - t + 0.0006, z0), Y, X, 2 * (hy + t) - 0.0012, H), ((-hx, hy + t - 0.0006, z0), (0, -1, 0), (-1, 0, 0), 2 * (hy + t) - 0.0012, H)]
    parts.append(lime_coat('Lime', root, lime_mat('M_QN03d_Lime', smoke=True), faces, stove_field, seed=6))
    meta['note'] = ('青灰磚整塊砌（順砌、轉角一皮順一皮丁互咬），磚縫填滿灰白石灰漿；灶面三塊厚木板、一大一小兩個灶口有鐵口圈，小灶口加三根承壺鐵條；'
                    '正面兩個拱形添柴口，拱圈是楔形立磚，灶膛裡灰燼和炭火；四角還留著一塊塊真的有厚度的老灰泥、邊緣撕得不齊，添柴口上方燻黑，牆腳潮黑長青苔。'
                    '炭火是獨立的發光材質（Embers）。左邊一捆劈柴，草繩綁兩道。')
    return root, parts, det, meta


def counter_field(p):
    return 0.95 * (p.z - 0.545) + 0.36 * _nz3(p, 2.3, 41.0) + 0.04 + _torn(p, 9.0)


def build_counter():
    hx, hy, H = E.CL / 2, E.CD / 2, E.C_BODY
    X, Y, J = Vector((1, 0, 0)), Vector((0, 1, 0)), qd.JOINT
    rng, bm, tvs = random.Random(23), bmesh.new(), []
    n_c = round(H / qd.COURSE)
    ch = H / n_c
    yb = 2 * hy - 0.006                                      # the end walls' free ends, toward the server
    for k in range(n_c):
        cz, bh = ch * k + ch / 2, ch - J
        fr = (-qd.PROUD, 2 * hx + qd.PROUD) if k % 2 == 0 else (HEAD - qd.PROUD + J, 2 * hx - HEAD + qd.PROUD - J)
        s0 = HEAD - qd.PROUD + J if k % 2 == 0 else -qd.PROUD
        for a, b in course(*fr):
            brick(bm, tvs, rng, Vector((-hx, -hy, 0)), X, -Y, a, b, cz, bh)
        for a, b in course(s0, yb):
            brick(bm, tvs, rng, Vector((hx, -hy, 0)), Y, X, a, b, cz, bh)
        for a, b in course(2 * hy - yb, 2 * hy - s0, from_end=True):
            brick(bm, tvs, rng, Vector((-hx, hy, 0)), -Y, -X, a, b, cz, bh)
    e, t = qd.PROUD + 0.0055, qd.PROUD - 0.004
    faces = [((-hx - e, -hy, 0), X, -Y, 2 * (hx + e), H - 0.002), ((-hx, hy - 0.0075, 0), -Y, -X, 2 * hy + t - 0.0081, H - 0.002),
             ((hx, -hy - t + 0.0006, 0), Y, X, 2 * hy + t - 0.0081, H - 0.002)]
    keep = E.brick_skin, E.plaster_coat, E.counter_brick_mat, E.plaster_mat, qd.core_mat
    try:
        E.brick_skin = lambda *a: None
        E.plaster_coat = lambda name, root, mat, fs, seed=1: lime_coat(name, root, mat, faces, counter_field, seed=4)
        E.counter_brick_mat = lambda n: wall_brick_mat(n, tint=(0.92, 0.90, 0.88))
        E.plaster_mat, qd.core_mat = lime_mat, wall_mortar_mat
        root, parts, det, meta = E.build_counter()
    finally:
        E.brick_skin, E.plaster_coat, E.counter_brick_mat, E.plaster_mat, qd.core_mat = keep
    old = next(o for o in parts if o.name.startswith('Bricks'))
    mat = old.data.materials[0]
    parts.remove(old)
    bpy.data.objects.remove(old, do_unlink=True)
    parts.append(brick_mesh(root, mat, bm, tvs, counter_field, lambda p: abs(p.center.x) > hx - 0.002 or p.center.y < -hy + 0.002 or p.center.y > hy - 0.0075))
    bpy.context.view_layer.update()
    g = qd.PROUD - SET
    box = {'Core_Front': ((-hx - g, hx + g), (-hy - g, None)), 'Core_L': ((-hx - g, None), (-hy + 0.1155, hy - 0.0095)), 'Core_R': ((None, hx + g), (-hy + 0.1155, hy - 0.0095))}
    for o in parts:
        nm = o.name.split('.')[0]
        if nm in box:                                        # the mortar out to 4 mm behind the brick faces, never past the lining
            W = [o.matrix_world @ v.co for v in o.data.vertices]
            for i, (lo, hi) in enumerate(box[nm]):
                mid = sum(p[i] for p in W) / len(W)
                for p in W:
                    q = lo if p[i] < mid else hi
                    p[i] = p[i] if q is None else q
            Mi = o.matrix_world.inverted()
            for v, p in zip(o.data.vertices, W):
                v.co = Mi @ p
            small_uv(o, 0.40)
        elif nm == 'Drawer_Knob':
            b2 = bmesh.new()
            b2.from_mesh(o.data)
            bmesh.ops.remove_doubles(b2, verts=b2.verts, dist=1e-5)
            b2.to_mesh(o.data)
            b2.free()
        elif nm.startswith('Lining'):
            small_uv(o, lambda p: 0.8 if p.normal.y > 0.5 else 0.08)
        elif nm.startswith('Top_'):
            small_uv(o, lambda p: 0.10 if p.normal.z < -0.7 else 1.0)
        elif nm in ('Floor', 'Shelf_Mid', 'Shelf_Top', 'DrawerDivider') or nm.startswith(('Drawer_Side', 'BackPost')):
            small_uv(o, 0.6)
    meta['note'] = ('正面和兩端用整塊青磚砌（轉角一皮順一皮丁互咬、磚縫填滿灰白石灰漿），外面抹過灰泥：上半段還在、有厚度、邊緣撕得不齊、有水漬和細裂，下半段剝落露磚、磚上留著灰白的石灰痕，腳邊潮黑；'
                    '三塊厚木板檯面，前緣被手磨亮、有幾圈茶漬；站人那一側（+Y）是木板襯裡、一層隔板和右上一個抽屜。')
    return root, parts, det, meta


def bean_mat(name, dark, light, rough=0.45):
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    tv = N.new('ShaderNodeAttribute'); tv.attribute_name = 'tv'
    c = F._ramp(N, L, tv.outputs['Fac'], [(0.0, dark), (1.0, light)])
    c = F._mix(N, L, 0.5, c, F._ramp(N, L, F._nz(N, L, 260.0, detail=3), [(0.3, (0.78, 0.76, 0.74)), (0.7, (1.10, 1.08, 1.05))]), 'MULTIPLY')
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.008
    c = F._mix(N, L, 0.9, c, F._ramp(N, L, ao.outputs['AO'], [(0.15, (0.22, 0.20, 0.18)), (0.9, (1, 1, 1))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = rough
    return m


ITEMS = {'StrawBundle': build_strawbundle, 'ShardPile': build_shardpile, 'Jar_Cloth': build_jar_cloth, 'Stove': build_stove, 'Counter': build_counter}
TIDY = {'StrawBundle': ('Core',), 'ShardPile': (), 'Jar_Cloth': ('Jar_Cloth', 'Cloth', 'String', 'Bow')}   # parts the last pass must not move


def build(item):
    root, parts, det, meta = ITEMS[item]()
    if not ITEM_SPEC[item][2]:
        meta.setdefault('collision', False)
        meta.setdefault('collision_note', 'small goods on a shelf or the floor: no collider of their own')
    bpy.context.view_layer.update()
    objs = [o for o in parts + det if o.type == 'MESH']
    if item in TIDY:
        print('TIDY', item, tidy(objs, fixed=TIDY[item]))
    bpy.context.view_layer.update()
    lo = min((o.matrix_world @ v.co).z for o in objs for v in o.data.vertices)
    xs = [(o.matrix_world @ v.co).x for o in objs for v in o.data.vertices]
    xc = 0.0 if meta.get('origin_axis') else (min(xs) + max(xs)) / 2
    for o in objs:
        o.location.z -= lo
        o.location.x -= xc
    bpy.context.view_layer.update()
    for o in objs:
        F.set_point_attr(o.data, 'zw', [(o.matrix_world @ v.co).z for v in o.data.vertices])
    return root, parts, det, meta


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(ITEMS)
    BLEND_DIR.mkdir(exist_ok=True)
    for it in args:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        root, parts, det, meta = build(it)
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(c) for o in parts + det for c in o.bound_box]
        mn = [round(min(p[i] for p in pts), 3) for i in range(3)]
        mx = [round(max(p[i] for p in pts), 3) for i in range(3)]
        print('CHECK', it, 'min', mn, 'max', mx, 'tris', sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts + det))
        bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / f'{ITEM_SPEC[it][0]}_{it}_preview.blend'))
