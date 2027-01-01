"""GD22 four-post tea pavilion (C, 12/21 A2 pack, item 1 = the sample).

A 6 x 5 m base of warm granite, four squared posts on stone pads, a low hipped roof of small grey tiles on a full frame of round
rafters, rolled bamboo blinds and a fixed long bench on the two short sides, the middle left empty (table and stove are John's).
Reference: art/references/GD22 (three-view 3, details 2) and the concept pictures T1/T2 of docs/execution/2026-12-21.

build() returns the dict gd_export.run() expects. Everything on the roof except the tiles is built for the front and the right side
and copied turned 180 degrees, sharing the atlas ('uv_master'); posts, stones and benches are all their own.
"""
from math import sin, cos, pi, sqrt, exp
import random
import bpy
import numpy as np
from mathutils import Vector, Matrix, noise
import gd_mats as G

V = Vector
# ------------------------------------------------------------------ measures (metres; front is -Y)
HX, HY, HZ = 3.0, 2.5, 0.25                 # base
PX, PY, PW = 2.50, 2.00, 0.245              # posts
PAD_W, PAD_H = 0.375, 0.175
EX, EY, RX = 3.45, 2.85, 0.92               # eaves (tile edge) and half the ridge
A0, RISE, LIFT = 2.98, 1.19, 0.06           # rafter axis at the eave, up to the ridge, lift of the corners
RAF = 0.0375                                # rafter radius
B_BOT = 0.0405                              # boards' underside above the rafter axis (measured upright)
BED = 0.085                                 # where the tiles start above the rafter axis


def prof(s):
    return 0.86 * s + 0.14 * s * s


def sval(x, y):
    return min((EY - abs(y)) / EY, (EX - abs(x)) / (EX - RX))


def axis_z(x, y):
    """Height of the rafters' axis (the whole roof hangs on this surface)."""
    s = sval(x, y)
    if (EY - abs(y)) / EY <= (EX - abs(x)) / (EX - RX):
        u = abs(x) / max(EX - s * (EX - RX), 0.1)
    else:
        u = abs(y) / max(EY * (1 - s), 0.1)
    return A0 + RISE * prof(s) + LIFT * min(u, 1.05) ** 4 * (1 - s) ** 2


def face_xy(f, a, s):
    """Roof face f (0 front, 1 right, 2 back, 3 left): a along the eave (to the right seen from outside), s from eave 0 to ridge 1."""
    if f % 2 == 0:
        x, y = a, -EY * (1 - s)
    else:
        x, y = EX - s * (EX - RX), a
    return (x, y) if f < 2 else (-x, -y)


def face_z(f, a, s):
    """axis_z of the face's own plane, also a little past its hips."""
    hw = half_w(f, s)
    u = min(abs(a) / max(hw, 0.1), 1.05)
    return A0 + RISE * prof(s) + LIFT * u ** 4 * (1 - s) ** 2


def half_w(f, s):
    return EX - s * (EX - RX) if f % 2 == 0 else EY * (1 - s)


def slope_len(f):
    return sqrt((EY if f % 2 == 0 else EX - RX) ** 2 + RISE ** 2)


def fpt(f, a, s, up=0.0):
    x, y = face_xy(f, a, s)
    return V((x, y, face_z(f, a, s) + up))


# ------------------------------------------------------------------ mesh helper
class Buf:
    """Collects verts, faces, per-loop GrainUV / CapUV and point attributes, then makes one object."""

    def __init__(self):
        self.v, self.f, self.g, self.c, self.sm, self.b, self.sml = [], [], [], [], [], [], []
        self.at = {'tv': [], 'wear': [], 'edge': []}

    def vert(self, p, tv=0.5, wear=0.0, edge=1.0):
        self.v.append(tuple(p))
        for k, x in (('tv', tv), ('wear', wear), ('edge', edge)):
            self.at[k].append(x)
        return len(self.v) - 1

    def face(self, idx, guv=None, cuv=None, smooth=True, buv=None, small=1.0):
        n = len(idx)                                             # corners that fall together (a board cut to a point) are dropped
        keep = [i for i in range(n) if (V(self.v[idx[i]]) - V(self.v[idx[i - 1]])).length > 1e-5]
        if len(keep) < 3:
            return
        if len(keep) < n:
            idx, guv, cuv, buv = [idx[i] for i in keep], *([q[i] for i in keep] if q else q for q in (guv, cuv, buv))
        self.f.append(tuple(idx))
        self.g.append(guv or [(self.v[i][0], self.v[i][1]) for i in idx])
        self.c.append(cuv or [(-9.0, -9.0)] * len(idx))
        self.sm.append(smooth)
        self.b.append(buv)
        self.sml.append(small)

    def obj(self, name, mat, sharp=35.0):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for n, src in (('GrainUV', self.g), ('CapUV', self.c)):
            l = me.uv_layers.new(name=n)
            l.data.foreach_set('uv', np.array([c for f in src for uv in f for c in uv], np.float32))
        for k, x in self.at.items():
            me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.array(x, np.float32))
        if all(q is not None for q in self.b):                  # laid out in metres here, only to be packed
            l = me.uv_layers.new(name='BakeUV')
            l.data.foreach_set('uv', np.array([c for f in self.b for uv in f for c in uv], np.float32))
        if min(self.sml) < 1:
            me.attributes.new('uv_small', 'FLOAT', 'FACE').data.foreach_set('value', np.array(self.sml, np.float32))
        me.polygons.foreach_set('use_smooth', self.sm)
        me.materials.append(mat)
        me.update()
        if len({i for f in self.f for i in f}) < len(self.v):    # points of faces that were left out
            import bmesh
            bm = bmesh.new(); bm.from_mesh(me)
            bmesh.ops.delete(bm, geom=[x for x in bm.verts if not x.link_faces], context='VERTS')
            bm.to_mesh(me); bm.free()
        if sharp:
            me.set_sharp_from_angle(angle=np.radians(sharp))
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        o['uv_ready'] = int(all(q is not None for q in self.b))
        return o


def repeat(o, loops, n):
    """The object is one unit (a cap tile, a blade) over and over, `loops` face corners each: only the first n are baked, the rest share them."""
    rng = random.Random(len(o.data.loops))
    tot = len(o.data.loops) // loops
    assert tot * loops == len(o.data.loops), (o.name, len(o.data.loops), loops)
    n = min(n, tot)
    o['uv_unit'] = loops
    o['uv_pick'] = [i if i < n else rng.randrange(n) for i in range(tot)]
    ls = np.array([p.loop_start for p in o.data.polygons]) // loops
    o.data.attributes.new('master', 'FLOAT', 'FACE').data.foreach_set('value', (ls < n).astype(np.float32))
    return o


def half_turn(o, name=None):
    """The same part on the opposite side of the roof (turned 180 degrees about the middle), sharing its atlas space."""
    d = bpy.data.objects.new(name or o.name + '_t', o.data.copy())
    d.data.transform(Matrix.Rotation(pi, 4, 'Z'))
    bpy.context.scene.collection.objects.link(d)
    d['uv_master'] = o.name
    return d


# ------------------------------------------------------------------ timber
def section(w, h, ch, n=2):
    """Rounded rectangle, corner by corner: (y, z, corner weight). ch = arris radius."""
    out = []
    for cx, cz, a0 in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)):
        for k in range(n + 1):
            a = (a0 + k / n) * pi / 2
            out.append((cx * (w / 2 - ch) + ch * cos(a), cz * (h / 2 - ch) + ch * sin(a), cx, cz))
    return out


def circle(d, n):
    return [(d / 2 * cos(2 * pi * (k + .5) / n - pi / 2), d / 2 * sin(2 * pi * (k + .5) / n - pi / 2), cos(2 * pi * (k + .5) / n - pi / 2), sin(2 * pi * (k + .5) / n - pi / 2)) for k in range(n)]


def timber(name, mat, pts, w, h, ch=0.012, seg=0.35, seed=1, tv=0.5, wear=None, up=V((0, 0, 1)), rough=0.004, corner=2, caps=(True, True), taper=None, belly=0.0, round_=0, no_top=False):
    """Squared (or, with ch = w/2, round) timber along the polyline pts, its arrises worn unevenly. wear: f(point) -> 0..1."""
    b = Buf()
    rng = random.Random(seed)
    # resample the line
    P = [V(pts[0])]
    for p, q in zip(pts, pts[1:]):
        p, q = V(p), V(q)
        n = max(1, round((q - p).length / seg))
        P += [p.lerp(q, (i + 1) / n) for i in range(n)]
    L = [0.0]
    for p, q in zip(P, P[1:]):
        L.append(L[-1] + (q - p).length)
    sd = V((seed * 3.7, seed * 1.3, seed * 7.1))
    sec = circle(w, round_) if round_ else section(w, h, ch, corner)
    per = [0.0]
    for p, q in zip(sec, sec[1:] + sec[:1]):
        per.append(per[-1] + sqrt((q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2))
    u0, v0 = rng.uniform(0, 1.5), rng.uniform(0, 0.55)
    rings = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        side = t.cross(up).normalized()
        upv = side.cross(t).normalized()
        k = taper(L[i] / L[-1]) if taper else 1.0
        k *= 1 + belly * sin(pi * L[i] / L[-1])
        ring = []
        for (sy, sz, cx, cz) in sec:
            q = p + side * sy * k + upv * sz * k
            nn = noise.noise(q * 2.3 + sd) * 1.0 + noise.noise(q * 7.0 + sd) * 0.6
            arris = noise.noise(V((L[i] * 3.1, cx * 5.0, cz * 5.0)) + sd)            # how far this arris is worn here
            inward = (side * -cx + upv * -cz).normalized()
            q = q + inward * (max(0.0, arris) * ch * 0.7 + abs(nn) * rough * 0.5) + (side * (sy / w) + upv * (sz / h)) * nn * rough
            ring.append(b.vert(q, tv, wear(q) if wear else 0.0))
        rings.append(ring)
    n = len(sec)
    for i in range(len(rings) - 1):
        for j in range(n):
            j2 = (j + 1) % n
            if no_top and (sec[j][1] + sec[j2][1]) / h > 0.80:
                continue
            q0, q1 = (per[j], per[j + 1])
            b.face((rings[i][j], rings[i + 1][j], rings[i + 1][j2], rings[i][j2]),
                   [(u0 + L[i], v0 + q0), (u0 + L[i + 1], v0 + q0), (u0 + L[i + 1], v0 + q1), (u0 + L[i], v0 + q1)], buv=[(L[i], q0), (L[i + 1], q0), (L[i + 1], q1), (L[i], q1)])
    r = max(w, h) / 2 * 1.10
    for end, on in ((0, caps[0]), (len(P) - 1, caps[1])):
        if not on:
            continue
        rim = [b.vert(b.v[i], tv, 0.0) for i in rings[end]]                          # own verts: the saw cut is a sharp edge
        c = b.vert(sum((V(b.v[i]) for i in rim), V()) / n, tv, 0.0)
        cu = [(sy / r, sz / r) for sy, sz, _, _ in sec]
        for j in range(n):
            j2 = (j + 1) % n
            tri = (rim[j], rim[j2], c) if end == 0 else (rim[j2], rim[j], c)
            uv = [cu[j], cu[j2], (0, 0)] if end == 0 else [cu[j2], cu[j], (0, 0)]
            b.face(tri, None, uv, smooth=False, buv=[(x * r - 1.0, y * r) for x, y in uv])
    o = b.obj(name, mat, sharp=50)
    # orientation: make sure the sides look outward
    p0 = o.data.polygons[0]
    ctr = (P[0] + P[1]) / 2
    if (p0.center - ctr).dot(p0.normal) < 0:
        o.data.flip_normals()
    return o


# ------------------------------------------------------------------ stone
def ticks(a, b, rim, step):
    """Grid lines from a to b: close to both ends for the worn rim, then about step apart."""
    n = max(1, round((b - a - 2 * rim[-1]) / step))
    inner = [a + rim[-1] + (b - a - 2 * rim[-1]) * i / n for i in range(n + 1)]
    return [a + r for r in rim[:-1]] + inner + [b - r for r in reversed(rim[:-1])]


def stone(b, x0, x1, y0, y1, z0, z1, seed, tv, wear=None, step=0.20, arris=0.012, rough=0.0035, side_rows=1, sides='nsew', tilt=(0, 0), chip=0.5, open_='', hid=0.35, flat=False):
    """One dressed stone: flat hammered top, rounded worn arris, side faces down to z0. Sides not in `sides` are dropped short (hidden).
    flat: a floor slab's offset (x, y) on the floor's atlas plan, where its hidden sides are only a narrow border."""
    fl = {}
    fu = lambda *q: [fl[i] for i in q] if flat else None
    rim = (0.0, arris, arris * 3.6)
    xs, ys = ticks(x0, x1, rim, step), ticks(y0, y1, rim, step)
    sd = V((seed * 5.3, seed * 2.9, seed * 1.7))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    nx, ny = len(xs), len(ys)

    def top(i, j):
        x, y = xs[i], ys[j]
        ex, ey = min(x - x0, x1 - x), min(y - y0, y1 - y)
        e = min(ex, ey)
        jt = min([9.0] + [q for k_, q in (('w', x - x0), ('e', x1 - x), ('s', y - y0), ('n', y1 - y)) if k_ not in open_])
        n = noise.noise(V((x * 2.6, y * 2.6, 0)) + sd) * rough * 1.6 + noise.noise(V((x * 9.0, y * 9.0, 3)) + sd) * rough
        z = z1 + n + (x - cx) * tilt[0] + (y - cy) * tilt[1]
        if e < arris * 0.5:
            c = max(0.0, noise.noise(V((x * 4.2, y * 4.2, 9)) + sd)) * chip                                # chips on the arris
            z -= arris * (0.75 + 2.2 * c)
        jx = jy = 0.0
        if ex < arris * 0.5:
            jx = (0.0015 + 0.004 * abs(noise.noise(V((y * 3.3, 1, 5)) + sd))) * (1 if x < cx else -1)
        if ey < arris * 0.5:
            jy = (0.0015 + 0.004 * abs(noise.noise(V((x * 3.3, 2, 5)) + sd))) * (1 if y < cy else -1)
        if ex < arris * 0.5 and ey < arris * 0.5:                                                         # corners rounder
            jx = jx * 1.6 + (0.003 if x < cx else -0.003); jy = jy * 1.6 + (0.003 if y < cy else -0.003)
        i_ = b.vert((x + jx, y + jy, z), tv, wear(x, y) if wear else 0.0, jt)
        fl[i_] = (x + jx + flat[0], y + jy + flat[1]) if flat else None
        return i_
    T = [[top(i, j) for j in range(ny)] for i in range(nx)]
    for i in range(nx - 1):
        for j in range(ny - 1):
            q_ = (T[i][j], T[i + 1][j], T[i + 1][j + 1], T[i][j + 1])
            b.face(q_, buv=fu(*q_))
    loop = [(T[i][0], 's') for i in range(nx)] + [(T[nx - 1][j], 'e') for j in range(1, ny)] + \
           [(T[i][ny - 1], 'n') for i in range(nx - 2, -1, -1)] + [(T[0][j], 'w') for j in range(ny - 2, 0, -1)]
    m = len(loop)
    cn = (0, nx - 1, nx + ny - 2, 2 * nx + ny - 3)              # the four corners in the loop
    prev = [k for k, _ in loop]
    lens = [0.0]
    for i in range(m):
        lens.append(lens[-1] + (V(b.v[loop[(i + 1) % m][0]]) - V(b.v[loop[i][0]])).length)
    for r in range(1, side_rows + 1):
        cur = []
        for i, (k, sd_) in enumerate(loop):
            p = V(b.v[k])
            z = p.z + (z0 - p.z) * r / side_rows
            out = V(((-1 if p.x < cx else 1) if sd_ in 'ew' else 0, (-1 if p.y < cy else 1) if sd_ in 'ns' else 0, 0))
            d = 0.0 if r == side_rows and z0 <= 0 else noise.noise(V((p.x * 4, p.y * 4, z * 7)) + sd) * rough * 2.4
            grow = 0.004
            e = min(abs(p.x - x0), abs(p.x - x1)) if sd_ in 'ns' else min(abs(p.y - y0), abs(p.y - y1))
            if sd_ not in open_:
                e = 0.003
            if len(open_) == 4:
                e = z - HZ
            cur.append(b.vert((p.x + out.x * (d + grow), p.y + out.y * (d + grow), z), tv, 0.0, max(0.0, min(e, 0.5))))
            if flat:
                o2 = (1 if p.x > cx else -1, 1 if p.y > cy else -1) if i in cn else out
                fl[cur[-1]] = (p.x + 0.012 * o2[0] + flat[0], p.y + 0.012 * o2[1] + flat[1])
        for i in range(m):
            i2 = (i + 1) % m
            s_ = loop[i2][1] if loop[i][1] != loop[i2][1] and i2 else loop[i][1]
            if s_ in sides or r == 1:
                q_ = (prev[i2], prev[i], cur[i], cur[i2])
                b.face(q_, small=1.0 if s_ in open_ or flat else hid, buv=fu(*q_))
        prev = cur


def path_wear(x, y):
    """Where people walk: in at the front, out at the back, round the table, along the benches."""
    n = 0.35 * noise.noise(V((x * 1.4, y * 1.4, 2.0)))
    way = exp(-(x / 0.85) ** 2) * (1.0 if y < 0.3 else 0.75)
    ring = 0.7 * exp(-((sqrt((x / 1.35) ** 2 + (y / 1.1) ** 2) - 1.0) / 0.32) ** 2)
    return max(0.0, min(1.0, max(way, ring) + n))


PLAN = 5.40                                   # the floor's atlas is this many metres wide


def joint(b, p0, p1, hw=0.016, upright=False):
    """Earth and moss pressed into one joint: a low ridge from p0 to p1, its borders under the worn arrises of the two stones.
    upright: the joint between two kerb stones on their outer face (p0 at the foot, p1 at the top, facing away from the middle)."""
    p0, p1 = V(p0), V(p1)
    d = p1 - p0
    ln = d.length
    d /= ln
    if upright:
        out = V((0, -1 if p0.y < 0 else 1, 0)) if abs(abs(p0.y) - HY) < 0.05 else V((-1 if p0.x < 0 else 1, 0, 0))
    else:
        out = V((0, 0, 1))
    a = d.cross(out)
    n = max(2, round(ln / 0.10))
    pen = []                                                   # its place on the floor's atlas plan: pieces of 1.2 m in rows above the slabs
    for i in range(0, n, 12):
        lb = ln * (min(i + 12, n) - i) / n
        if b.pen[0] + lb > PLAN - 0.01:
            b.pen = [0.01, b.pen[1] + 0.044]
        pen.append((b.pen[0] - ln * i / n, b.pen[1]))
        b.pen[0] += lb + 0.014
    rows = []
    for i in range(n + 1):
        p = p0 + d * (ln * i / n)
        q = 0.0035 * noise.noise(p * 7.0) + 0.0025 * noise.noise(p * 23.0)
        rows.append([b.vert(p + a * (k * hw) + out * (h + q * m), 0.5) for k, h, m in ((-1, -0.0055, 0.4), (0, 0.0, 1.0), (1, -0.0055, 0.4))])
    for i in range(n):
        for k in range(2):
            u, w = ln * i / n, ln * (i + 1) / n
            f = (rows[i][k], rows[i][k + 1], rows[i + 1][k + 1], rows[i + 1][k])
            px, py = pen[i // 12]
            uv = [(px + u, py + k * hw), (px + u, py + (k + 1) * hw), (px + w, py + (k + 1) * hw), (px + w, py + k * hw)]
            nn = (V(b.v[f[1]]) - V(b.v[f[0]])).cross(V(b.v[f[3]]) - V(b.v[f[0]]))
            if nn.dot(out) < 0:
                f, uv = f[::-1], uv[::-1]
            b.face(f, buv=uv)


def build_base(M):
    rng = random.Random(22)
    out = []
    jb = Buf()                                # what fills the joints
    jb.pen = [0.01, 4.415]
    jz = HZ - 0.0020
    b = Buf()
    W = 0.44                                  # width of the kerb stones
    gap = 0.0025
    k = 0

    def cuts(a, c, n, jit=0.16):
        e = [a + (c - a) * i / n for i in range(n + 1)]
        return [e[0]] + [x + rng.uniform(-jit, jit) for x in e[1:-1]] + [e[-1]]
    for sy in (-1, 1):                         # front and back kerb, full length
        xs = cuts(-HX, HX, 5)
        joint(jb, (-HX + 0.012, sy * (HY - W), jz), (HX - 0.012, sy * (HY - W), jz))
        for x in xs[1:-1]:
            joint(jb, (x, sy * (HY - W + 0.014), jz), (x, sy * (HY - 0.004), jz))
            joint(jb, (x, sy * (HY - 0.002), 0.0), (x, sy * (HY - 0.002), HZ - 0.005), 0.014, upright=True)
        for q, (x0, x1) in enumerate(zip(xs, xs[1:])):
            y0, y1 = sorted((sy * HY, sy * (HY - W)))
            k += 1
            stone(b, x0 + (gap if q else 0), x1 - (gap if q < 4 else 0), y0 + (0 if sy < 0 else gap), y1 - (gap if sy < 0 else 0), 0.0, HZ + rng.uniform(-.003, .003), k, rng.uniform(.25, .8),
                  path_wear, step=0.24, arris=0.016, side_rows=3, tilt=(rng.uniform(-.002, .002), rng.uniform(-.004, .004)), open_=('s' if sy < 0 else 'n') + ('w' if q == 0 else 'e' if q == 4 else ''), sides='sew' if sy < 0 else 'new')
    for sx in (-1, 1):
        ys = cuts(-HY + W, HY - W, 3)
        joint(jb, (sx * (HX - W), -HY + W + 0.014, jz), (sx * (HX - W), HY - W - 0.014, jz))
        for y in ys[1:-1]:
            joint(jb, (sx * (HX - W + 0.014), y, jz), (sx * (HX - 0.004), y, jz))
        for y in ys:
            joint(jb, (sx * (HX - 0.002), y, 0.0), (sx * (HX - 0.002), y, HZ - 0.005), 0.014, upright=True)
        for y0, y1 in zip(ys, ys[1:]):
            x0, x1 = sorted((sx * HX, sx * (HX - W)))
            k += 1
            stone(b, x0 + (0 if sx < 0 else gap), x1 - (gap if sx < 0 else 0), y0 + gap, y1 - gap, 0.0, HZ + rng.uniform(-.003, .003), k, rng.uniform(.25, .8),
                  path_wear, step=0.24, arris=0.016, side_rows=3, tilt=(rng.uniform(-.004, .004), rng.uniform(-.002, .002)), open_='w' if sx < 0 else 'e', sides='wns' if sx < 0 else 'ens')
    kerb = b.obj('Base_Kerb', M['stone'], 40)
    b = Buf()
    # floor slabs in courses running across, joints broken from course to course
    x0, x1, y0, y1 = -HX + W, HX - W, -HY + W, HY - W
    hs = [0.56, 0.50, 0.60, 0.48, 0.58, 0.52, 0.55]
    f = (y1 - y0) / sum(hs)
    y = y0
    for r, h in enumerate(hs):
        h *= f
        n = 6 if r % 2 else 7
        xs = cuts(x0, x1, n, 0.11)
        if r:
            joint(jb, (x0 + 0.014, y, jz), (x1 - 0.014, y, jz))
        for x in xs[1:-1]:
            joint(jb, (x, y + 0.009, jz), (x, y + h - 0.009, jz))
        for q, (a, c) in enumerate(zip(xs, xs[1:])):
            k += 1
            stone(b, a + gap, c - gap, y + gap, y + h - gap, HZ - 0.05, HZ - 0.002 + rng.uniform(-.002, .003), k, rng.uniform(.15, .9),
                  path_wear, step=0.22, arris=0.007, sides='', flat=(-x0 + 0.016 + 0.036 * q, -y0 + 0.016 + 0.036 * r), tilt=(rng.uniform(-.003, .003), rng.uniform(-.003, .003)), chip=0.8)
        y += h
    out.append(b.obj('Base_Slabs', M['stone'], 40))
    o = jb.obj('Base_Joints', M['earth'], 0)
    o['ao_min'] = 0.7                                          # the joints lie in the stones' shadow already
    out.append(o)
    # the bed the slabs lie in: closes the last slits under the joints
    b = Buf()
    z = HZ - 0.022
    nx, ny = 24, 20
    ids = [[b.vert(((-HX + .05) + (2 * HX - .1) * i / nx, (-HY + .05) + (2 * HY - .1) * j / ny, z + .002 * noise.noise(V((i * .7, j * .7, 0)))), .5) for j in range(ny + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(ny):
            b.face((ids[i][j], ids[i + 1][j], ids[i + 1][j + 1], ids[i][j + 1]), buv=[(0.02 + 0.012 * p, PLAN - 0.25 + 0.012 * q) for p, q in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))])
    assert jb.pen[1] < PLAN - 0.28, jb.pen
    o = b.obj('Base_Bed', M['earth'], 0)
    o['ao_min'] = 0.55
    out.append(o)
    # the step in front: one worn slab sunk in the grass, a little askew
    b = Buf()
    stone(b, -0.86, 0.80, -HY - 0.37, -HY - 0.012, 0.0, 0.125, 77, 0.62, lambda x, y: exp(-(x / 0.55) ** 2), step=0.18, arris=0.018, side_rows=2, rough=0.005, tilt=(0.006, 0.012), open_='sew')
    stones = [kerb, b.obj('Base_Step', M['stone'], 40)]
    # post pads
    b = Buf()
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        w = PAD_W / 2
        stone(b, sx * PX - w, sx * PX + w, sy * PY - w, sy * PY + w, HZ - 0.02, HZ + PAD_H, 90 + i, (0.55, 0.8, 0.4, 0.65)[i], None, step=0.13, arris=0.022, rough=0.004, side_rows=2, chip=0.7, open_='nsew')
    stones.append(b.obj('Base_Pads', M['stone'], 45))
    return out, stones


# ------------------------------------------------------------------ frame
def build_frame(M):
    out = []
    T, B_ = M['post'], M['beam']
    foot = HZ + PAD_H
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        lean = V((0.004 * (-1) ** i, 0.005 * (-1) ** (i // 2), 0))
        out.append(timber(f'Post{i}', T, [(sx * PX, sy * PY, foot - 0.012), (V((sx * PX, sy * PY, 3.17)) + lean)], PW, PW, ch=0.024, seg=0.22, seed=11 + i, tv=(0.45, 0.62, 0.35, 0.55)[i],
                          up=V((0, 1, 0)), rough=0.004, corner=3, taper=lambda t: 1.03 - 0.07 * t,
                          wear=lambda q: 0.55 * exp(-((q.z - 1.35) / 0.45) ** 2)))
    # tie beams: front/back 2.88-3.10, sides one step higher; their ends run through the posts and stand out
    lo, hi = 2.99, 3.07
    b0 = timber('TieFront', B_, [(-PX - 0.30, -PY, lo), (PX + 0.30, -PY, lo)], 0.15, 0.22, ch=0.016, seg=0.4, seed=21, tv=0.5)
    b1 = timber('TieRight', B_, [(PX, -PY - 0.30, hi), (PX, PY + 0.30, hi)], 0.15, 0.22, ch=0.016, seg=0.4, seed=22, tv=0.4)
    # eave purlins, round
    z0 = axis_z(0, PY) - RAF * 1.08 - 0.078
    z1 = axis_z(PX, 0) - RAF * 1.08 - 0.078
    p0 = timber('PurlinFront', B_, [(-PX - 0.17, -PY, z0), (PX + 0.17, -PY, z0)], 0.16, 0.16, ch=0.08, round_=12, seg=0.6, seed=23, tv=0.6, corner=3)
    p1 = timber('PurlinRight', B_, [(PX, -PY - 0.17, z1), (PX, PY + 0.17, z1)], 0.16, 0.16, ch=0.08, round_=12, seg=0.6, seed=24, tv=0.45, corner=3)
    # two cross beams with their short posts, the ridge purlin and the ring of mid purlins
    bx = 0.80
    c = timber('CrossBeam', B_, [(bx, -PY - 0.20, 3.115), (bx, PY + 0.20, 3.115)], 0.17, 0.21, ch=0.022, seg=0.45, seed=25, tv=0.35)
    ym = 1.0
    sm = (EY - ym) / EY
    xm = EX - sm * (EX - RX)
    zm = A0 + RISE * prof(sm) - RAF * 1.08 - 0.062
    zr = A0 + RISE - RAF * 1.15 - 0.072
    m0 = timber('MidPurlinFront', B_, [(-xm - 0.12, -ym, zm), (xm + 0.12, -ym, zm)], 0.13, 0.13, ch=0.065, round_=10, seg=0.7, seed=26, tv=0.5, corner=2)
    m1 = timber('MidPurlinRight', B_, [(xm, -ym - 0.12, zm + 0.004), (xm, ym + 0.12, zm + 0.004)], 0.13, 0.13, ch=0.065, round_=10, seg=0.7, seed=27, tv=0.6, corner=2)
    tie = timber('MidTie', B_, [(bx, -ym - 0.10, zm - 0.13), (bx, ym + 0.10, zm - 0.13)], 0.10, 0.13, ch=0.012, seg=0.6, seed=28, tv=0.45)
    s0 = timber('ShortPostA', B_, [(bx, -ym, 3.19), (bx, -ym, zm)], 0.14, 0.14, ch=0.02, seg=0.3, seed=29, tv=0.6, up=V((0, 1, 0)))
    s1 = timber('ShortPostB', B_, [(bx, ym, 3.19), (bx, ym, zm)], 0.14, 0.14, ch=0.02, seg=0.3, seed=30, tv=0.5, up=V((0, 1, 0)))
    kp = timber('KingPost', B_, [(bx, 0, 3.19), (bx, 0, zr)], 0.14, 0.14, ch=0.02, seg=0.3, seed=31, tv=0.55, up=V((0, 1, 0)))
    half = timber('HalfBeam', B_, [(bx - 0.02, 0, 3.10), (PX + 0.20, 0, 3.185)], 0.14, 0.17, ch=0.018, seg=0.5, seed=32, tv=0.5)
    s2 = timber('ShortPostC', B_, [(xm, 0, 3.16), (xm, 0, zm)], 0.13, 0.13, ch=0.018, seg=0.3, seed=33, tv=0.4, up=V((0, 1, 0)))
    masters = [b0, b1, p0, p1, c, m0, m1, tie, s0, s1, kp, half, s2]
    out += masters + [half_turn(o) for o in masters]
    out.append(timber('RidgePurlin', B_, [(-RX - 0.06, 0, zr), (RX + 0.06, 0, zr)], 0.15, 0.15, ch=0.075, round_=12, seg=0.6, seed=34, tv=0.5, corner=3))
    # pegs where the tie beams pass the posts
    pegs = []
    for i, (p, d) in enumerate((((-PX + 0.22, -PY, lo + 0.02), (0, 1, 0)), ((PX - 0.22, -PY, lo + 0.02), (0, 1, 0)),
                                ((PX, -PY + 0.22, hi + 0.02), (1, 0, 0)), ((PX, PY - 0.22, hi + 0.02), (1, 0, 0)))):
        p, d = V(p), V(d)
        pegs.append(timber(f'Peg{i}', B_, [p - d * 0.105, p + d * 0.105], 0.036, 0.036, ch=0.008, seg=0.3, seed=40 + i, tv=0.75, corner=1, rough=0.002))
    out += pegs + [half_turn(o) for o in pegs]
    return out


def build_rafters(M):
    masters = []
    R = M['rafter']
    rng = random.Random(5)
    for f in (0, 1):
        n = 22 if f == 0 else 18
        e = half_w(f, 0) - 0.20
        for i in range(n + 1):
            a = -e + 2 * e * i / n
            s0 = 0.085 / (EY if f == 0 else EX - RX)
            # up to the ridge, or to the hip rafter
            s1 = 0.995
            if half_w(f, s1) < abs(a) + 0.03:
                s1 = (half_w(f, 0) - abs(a) - 0.03) / (half_w(f, 0) - half_w(f, 1.0))
            if s1 - s0 < 0.03:
                continue
            k = max(2, int((s1 - s0) * 5))
            dz = rng.uniform(-0.003, 0.0015)
            pts = [fpt(f, a, s0 + (s1 - s0) * j / k, dz) for j in range(k + 1)]
            d = 2 * RAF * rng.uniform(0.93, 1.03)
            masters.append(timber(f'Rafter{f}_{i}', R, pts, d, d, ch=d / 2, round_=8, no_top=True, seg=9, seed=100 + 40 * f + i, tv=rng.uniform(0.15, 0.95), rough=0.004, caps=(True, False)))
    # hip rafters: squared, their heads stand out under the corner
    for k, sy in enumerate((-1, 1)):
        pts = []
        for j in range(7):
            s = 0.045 + (1.0 - 0.045) * j / 6
            x, y = EX - s * (EX - RX), sy * EY * (1 - s)
            pts.append((x, y, axis_z(x, y) + B_BOT - 0.082))
        masters.append(timber(f'Hip{k}', R, pts, 0.115, 0.155, ch=0.014, seg=9, seed=200 + k, tv=0.55 - 0.2 * k, corner=2, rough=0.004))
    # eave battens the last tiles rest on
    for f in (0, 1):
        s = 0.040 / (EY if f == 0 else EX - RX)
        w = half_w(f, s)
        cuts = [-w, -w * 0.36, w * 0.31, w] if f == 0 else [-w, 0.12, w]
        for j, (a, c) in enumerate(zip(cuts, cuts[1:])):
            pts = [fpt(f, a + (c - a) * q / 5, s, B_BOT + 0.016) for q in range(6)]
            masters.append(timber(f'Batten{f}_{j}', R, pts, 0.034, 0.062, ch=0.006, seg=9, seed=220 + 5 * f + j, tv=0.35 + 0.15 * j, corner=1, rough=0.003))
    # lapped boards over the rafters, seen from below: only their undersides and lower edges are modelled
    for f in (0, 1):
        rows = 15 if f == 0 else 14
        for r in range(rows):
            s0, s1 = 0.022 + 0.978 * r / rows, 0.022 + 0.978 * (r + 1) / rows
            lap = 0.010
            w0 = half_w(f, s0)
            joints = [-w0] + sorted(rng.uniform(-w0 * 0.8, w0 * 0.8) for _ in range(1 if w0 < 1.8 else 2)) + [w0]
            if len(joints) == 4 and joints[2] - joints[1] < 0.5:
                joints.pop(1)
            for j, (a, c) in enumerate(zip(joints, joints[1:])):
                b = Buf()
                tv = rng.uniform(0.05, 0.95)
                n = max(1, round((c - a) / 0.65))
                u0, v0 = rng.uniform(0, 1.5), rng.uniform(0, 0.55)
                dz = (j % 2) * 0.004
                lo_, mi, up_ = [], [], []
                for q in range(n + 1):
                    aa = a - (0.012 if j else 0) + (c - a + (0.012 if j else 0)) * q / n
                    w1 = half_w(f, min(s1 + lap, 1.0))
                    a1 = max(-w1, min(w1, aa))
                    # each board's upper edge slips under the next one's lower edge
                    sj = s0 + (j % 2) * 0.003 / slope_len(f)
                    pe = fpt(f, aa, sj, B_BOT + 0.020 + dz)
                    pl = fpt(f, aa, sj + 0.022 / slope_len(f), B_BOT + 0.003 + dz)
                    pu = fpt(f, a1, min(s1 + lap, 1.0), B_BOT + 0.012 + dz)
                    lo_.append((b.vert(pl, tv), u0 + aa)); mi.append((lo_[-1][0], b.vert(pe, tv))); up_.append((b.vert(pu, tv), u0 + a1))
                wid = (s1 - s0) * slope_len(f)
                for q in range(n):
                    b.face((lo_[q][0], up_[q][0], up_[q + 1][0], lo_[q + 1][0]), [(lo_[q][1], v0), (up_[q][1], v0 + wid), (up_[q + 1][1], v0 + wid), (lo_[q + 1][1], v0)],
                           buv=[(lo_[q][1], 0), (up_[q][1], wid), (up_[q + 1][1], wid), (lo_[q + 1][1], 0)])
                    b.face((mi[q][0], mi[q + 1][0], mi[q + 1][1], mi[q][1]), [(lo_[q][1], v0), (lo_[q + 1][1], v0), (lo_[q + 1][1], v0 - .028), (lo_[q][1], v0 - .028)],
                           buv=[(lo_[q][1], 0), (lo_[q + 1][1], 0), (lo_[q + 1][1], -.028), (lo_[q][1], -.028)])
                o = b.obj(f'Board{f}_{r}_{j}', M['board'], 40)
                if o.data.polygons[0].normal.z > 0:
                    o.data.flip_normals()
                masters.append(o)
    return masters + [half_turn(o) for o in masters]


# ------------------------------------------------------------------ tiles
PITCH, EXPO, TLEN, THICK = 0.200, 0.105, 0.140, 0.012
CELLS = []                                                     # atlas cells for the baked master tiles (all but the lower right quarter)
CW, CH = 1 / 16, 1 / 20
for _r in range(20):
    for _c in range(16):
        if not (_c >= 8 and _r < 10):
            CELLS.append((_c * CW, _r * CH))


def roof_moss(x, y, s):
    """0..1: patches on the wet lower half, most on the back and left slopes, little near the ridge."""
    n = 0.62 * noise.noise(V((x * 0.75 + 3.1, y * 0.75 - 1.7, 4.0))) + 0.75 * noise.noise(V((x * 2.3, y * 2.3, 8.0))) + 0.45 * noise.noise(V((x * 6.0, y * 6.0, 5.0)))
    side = 0.10 * (y / EY) - 0.10 * (x / EX)
    return max(0.0, min(1.0, 0.24 + 0.24 * (0.55 - s) + side + 0.80 * n))


def tile_specs():
    rng = random.Random(222)
    sp = []
    for f in range(4):
        L = slope_len(f)
        rows = int((L - 0.05) / EXPO) + 1
        ncol = int(half_w(f, 0) / PITCH) + 1
        for kind in (0, 1):                                    # 0 pan (hollow up), 1 cover (hollow down)
            for i in range(-ncol, ncol + 1):
                a = (i + (0.5 if kind == 0 else 0.0)) * PITCH
                col_a = rng.gauss(0, 0.004)                    # a whole column wanders a little
                for r in range(rows):
                    s = r * EXPO / L
                    if abs(a) - 0.055 > half_w(f, s + 0.03):
                        continue
                    x, y = face_xy(f, a, s)
                    slip = 0.030 * rng.random() if rng.random() < 0.02 and r > 0 else 0.0
                    slip -= 0.018 * kind                       # covers start a little behind the pans: their front edges never share a plane
                    m = roof_moss(x, y, s)
                    sp.append(dict(f=f, kind=kind, a=a + col_a + rng.gauss(0, 0.0022), row=r, s=s - slip / L + rng.gauss(0, 0.0035) / L, yaw=rng.gauss(0, 0.022), dh=rng.uniform(-0.002, 0.006),
                                   cls=0 if m < 0.30 else 1 if m < 0.50 else 2 if m < 0.72 else 3, top=r == rows - 1, L=L,
                                   edge=half_w(f, s) - abs(a), tilt=rng.gauss(0, 0.030), chip=rng.choice((-1, 1)) * rng.uniform(0.35, 0.8) if rng.random() < 0.07 else 0.0))
    # masters: whole tiles away from hips and eaves, spread over the roof
    groups = {}
    for k, t in enumerate(sp):
        t['master'] = 0
        groups.setdefault((t['kind'], t['cls']), []).append(k)
    share = {0: 38, 1: 32, 2: 28, 3: 22}
    cells = iter(CELLS)
    for (kind, cls), ids in sorted(groups.items()):
        good = [k for k in ids if sp[k]['edge'] > 0.30 and sp[k]['row'] > 1 and not sp[k]['top'] and not sp[k]['chip']]
        pick = rng.sample(good, min(share[cls], len(good)))
        own = []
        for k in pick:
            c = next(cells)
            sp[k]['cell'] = c; sp[k]['master'] = 1; sp[k]['tv'] = min(1.0, max(0.0, rng.gauss(0.45, 0.24)))
            own.append(c)
        for k in ids:
            if 'cell' not in sp[k]:
                sp[k]['cell'] = rng.choice(own); sp[k]['tv'] = 0.5
    return sp


def tile_mesh(name, sp, mat, nseg, lip, under, step=1):
    """All tiles as one mesh. nseg: (pan, cover) segments across; lip: the thickness of the front edge (0 off, else its segments)."""
    v, fc, uvs, ms, tvs, moss, who = [], [], [], [], [], [], []
    px = 1 / 2048
    for it, t in enumerate(sp):
        f, L, kind = t['f'], t['L'], t['kind']
        if t['row'] % step:
            continue
        n = nseg[kind]
        hwid = 0.088 if kind == 0 else 0.079
        cu, cv = t['cell']
        p0 = fpt(f, t['a'], t['s'], BED)
        e = 0.02
        U = (fpt(f, t['a'], t['s'] + e, BED) - fpt(f, t['a'], t['s'] - e, BED)).normalized()
        A = (fpt(f, t['a'] + e, t['s'], BED) - fpt(f, t['a'] - e, t['s'], BED)).normalized()
        N = A.cross(U).normalized()
        if N.z < 0:
            N = -N
        U2, A2 = (U * cos(t['yaw']) + A * sin(t['yaw'])), (A * cos(t['yaw']) - U * sin(t['yaw']))
        ln = (0.10 if t['top'] else TLEN) if step == 1 else min(TLEN + (step - 1) * EXPO, L * (1 - t['s']) + 0.02)
        TL = TLEN + (step - 1) * EXPO

        def prf(q):
            return (0.004 + 0.030 * q * q) if kind == 0 else (0.004 + 0.056 * (1 - q * q))

        def lim(l):
            """t range left of the tile at distance l up from its front edge, cut along the hips"""
            hw = max(0.0, half_w(f, min(1.0, t['s'] + l / L)))
            return max(-1.0, min(1.0, (-hw - t['a']) / hwid)), max(-1.0, min(1.0, (hw - t['a']) / hwid))

        def P(q, l, dn=0.0):
            h = prf(q) + t['dh'] + t['tilt'] * q * hwid + 0.015 * (1 - l / TL)
            tp = 1 + (0.13 if kind else -0.13) * (0.5 - l / TL)   # tapered like real ones: a cover grips the one below, a pan lies inside it
            return p0 + A2 * q * hwid * tp + U2 * l + N * (h - dn)
        (l0, h0), (l1, h1) = lim(0.0), lim(ln)
        if t['chip'] > 0:
            h0 = min(h0, 1 - t['chip'])
        elif t['chip'] < 0:
            l0 = max(l0, -1 - t['chip'])
        if h0 - l0 < 0.25 and h1 - l1 < 0.25:
            continue

        def cell(q, w):                                         # q -1..1 across, w 0..1 up the tile; the lip strip lies below
            return cu + 4 * px + (q + 1) / 2 * (CW - 8 * px), cv + 18 * px + w * (CH - 22 * px)
        fl = f >= 0 and (A.cross(U)).z < 0

        def quad(ids, uv, m):
            pts = [V(v[i]) for i in ids]
            keep = [0] + [k for k in range(1, 4) if (pts[k] - pts[k - 1]).length > 1e-4]
            if len(keep) > 2 and (pts[keep[-1]] - pts[keep[0]]).length < 1e-4:
                keep.pop()
            if len(keep) < 3:
                return
            q = [pts[k] for k in keep]
            ar = sum(((q[k] - q[0]).cross(q[k + 1] - q[0]) for k in range(1, len(q) - 1)), V()).length
            if ar < 4e-8:
                return
            ids, uv = [ids[k] for k in keep], [uv[k] for k in keep]
            if fl:
                ids, uv = ids[::-1], uv[::-1]
            fc.append(ids); uvs.extend(uv); ms.append(m); who.append(it)

        def row(l, a, b_, dn=0.0):
            out = []
            for k in range(n + 1):
                q = max(a, min(b_, -1 + 2 * k / n))
                out.append((len(v), q)); v.append(P(q, l, dn)); tvs.append(t['tv']); moss.append((0.0, 0.34, 0.66, 1.0)[t['cls']])
            return out
        r0, r1 = row(0.0, l0, h0), row(ln, l1, h1)
        for k in range(n):
            quad((r0[k][0], r0[k + 1][0], r1[k + 1][0], r1[k][0]), [cell(r0[k][1], 0), cell(r0[k + 1][1], 0), cell(r1[k + 1][1], min(1, ln / TL)), cell(r1[k][1], min(1, ln / TL))], t['master'])
        if lip:
            a0, a1 = row(0.0, l0, h0), row(0.0, l0, h0, THICK)
            lo_v, hi_v = cv + 4 * px, cv + 13 * px
            for k in range(n):
                ua, ub = cell(a0[k][1], 0)[0], cell(a0[k + 1][1], 0)[0]
                quad((a1[k][0], a1[k + 1][0], a0[k + 1][0], a0[k][0]), [(ua, lo_v), (ub, lo_v), (ub, hi_v), (ua, hi_v)], t['master'])
            if under and t['row'] == 0:
                c0, c1 = row(0.0, l0, h0, THICK), row(ln, l1, h1, THICK)
                for k in range(n):
                    quad((c1[k][0], c1[k + 1][0], c0[k + 1][0], c0[k][0]), [cell(c1[k][1], 1), cell(c1[k + 1][1], 1), cell(c0[k + 1][1], 0), cell(c0[k][1], 0)], 0)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in v], [], fc)
    l = me.uv_layers.new(name='BakeUV')
    l.data.foreach_set('uv', np.array(uvs, np.float32).ravel())
    me.attributes.new('master', 'FLOAT', 'FACE').data.foreach_set('value', np.array(ms, np.float32))
    me.attributes.new('tile', 'INT', 'FACE').data.foreach_set('value', np.array(who, np.int32))
    me.attributes.new('tv', 'FLOAT', 'POINT').data.foreach_set('value', np.array(tvs, np.float32))
    me.attributes.new('moss', 'FLOAT', 'POINT').data.foreach_set('value', np.array(moss, np.float32))
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.materials.append(mat)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[x for x in bm.verts if not x.link_faces], context='VERTS')
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def settle(sp, mat, eps=0.0013):
    """Tiles are laid with a little chance; where two of them end up with a face in the same plane (it would flicker) one is pushed a few mm."""
    from mathutils.bvhtree import BVHTree
    from mathutils.geometry import intersect_point_tri
    import bmesh
    rng = random.Random(17)
    for turn in range(30):
        o = tile_mesh('settle', sp, mat, (5, 6), True, True)
        me = o.data
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        ly = bm.faces.layers.int['tile']
        co = [x.co.copy() for x in bm.verts]
        tri = [tuple(x.index for x in f.verts) for f in bm.faces]
        nor = [f.normal.copy() for f in bm.faces]
        own = [f[ly] for f in bm.faces]
        bm.free()
        tree = BVHTree.FromPolygons(co, tri, epsilon=0.0)
        hit = set()
        for i, (a, b, c) in enumerate(tri):
            a, b, c = co[a], co[b], co[c]
            m = (a + b + c) / 3
            for p in (m, m.lerp(a, .6), m.lerp(b, .6), m.lerp(c, .6), m.lerp(a, .3), m.lerp(b, .3), m.lerp(c, .3), m.lerp(a + b - c, .3), m.lerp(b + c - a, .3), m.lerp(c + a - b, .3)):
                for _, _, j, _ in tree.find_nearest_range(p, eps):
                    if own[j] != own[i] and nor[i].dot(nor[j]) > 0.9985 and intersect_point_tri(p, *(co[k] for k in tri[j])):
                        hit.add(tuple(sorted((own[i], own[j]))))
        bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
        print(f'settle {turn}: {len(hit)} pairs')
        if not hit:
            return
        for k in sorted({rng.choice(q) for q in sorted(hit)}):
            sp[k]['a'] += rng.choice((-1, 1)) * rng.uniform(0.001, 0.003)
            sp[k]['s'] += rng.choice((-1, 1)) * rng.uniform(0.003, 0.006) / sp[k]['L']
            sp[k]['dh'] = min(0.010, max(-0.002, sp[k]['dh'] + rng.choice((-1, 1)) * rng.uniform(0.0015, 0.003)))
            sp[k]['yaw'] *= 0.5


def hip_line(k, n):
    """Points up hip k (right side: 0 front, 1 back), from past the eave corner to the ridge: (point on the tile bed, normal)."""
    sy = -1 if k == 0 else 1
    out = []
    for j in range(n + 1):
        s = -0.012 + 1.0 * j / n
        x, y = EX - s * (EX - RX), sy * EY * (1 - s)
        out.append(V((x, y, face_z(0, half_w(0, s), s) + BED)))
    return out


def cap_tile(b, p, U, N, length, halfw, rise, tv, moss, seg=8, thick=0.014, lift=0.018, plug=None):
    """A hollow-down ridge tile: its lower end stands on the one before. plug: Buf for the mortar that closes its front."""
    A = U.cross(N).normalized()
    if plug is not None:
        q = p + U * 0.010
        arc = [plug.vert(q + A * ((1.05 * halfw - 0.006) * sin(-pi / 2 + pi * k / seg)) + N * ((rise - 0.006) * cos(-pi / 2 + pi * k / seg) + lift), 0.5) for k in range(seg + 1)]
        c0 = plug.vert(q + N * (lift - 0.012), 0.5)
        flip = (V(plug.v[arc[1]]) - V(plug.v[c0])).cross(V(plug.v[arc[0]]) - V(plug.v[c0])).dot(U) > 0
        for k in range(seg):
            plug.face((c0, arc[k], arc[k + 1]) if flip else (c0, arc[k + 1], arc[k]), smooth=False)
    g0 = len(b.v)
    rows = []
    for l, up, wd in ((0.0, lift, 1.05), (length * 0.5, lift * 0.5, 1.0), (length, 0.0, 0.95)):    # tapered: each grips the one below
        rows.append([b.vert(p + U * l + A * (wd * halfw * sin(-pi / 2 + pi * k / seg)) + N * (rise * cos(-pi / 2 + pi * k / seg) + up), tv, 0, 1) for k in range(seg + 1)])
    ar = pi * (halfw + rise) / 2
    for i in range(2):
        for k in range(seg):
            b.face((rows[i][k], rows[i][k + 1], rows[i + 1][k + 1], rows[i + 1][k]), [(i * length / 2, ar * k / seg), (i * length / 2, ar * (k + 1) / seg), ((i + 1) * length / 2, ar * (k + 1) / seg), ((i + 1) * length / 2, ar * k / seg)])
    a = [b.vert(b.v[i], tv, 0, 1) for i in rows[0]]
    c = [b.vert(p + A * ((1.05 * halfw - thick) * sin(-pi / 2 + pi * k / seg)) + N * ((rise - thick) * cos(-pi / 2 + pi * k / seg) + lift), tv, 0, 1) for k in range(seg + 1)]
    for k in range(seg):
        b.face((c[k], c[k + 1], a[k + 1], a[k]))
    return g0


def fix_normals(o, up=None):
    """Open shells: turn the whole thing so that its area faces up (tiles) or outward."""
    s = sum(p.normal.z * p.area for p in o.data.polygons)
    if s < 0:
        o.data.flip_normals()


def build_caps(M):
    rng = random.Random(9)
    masters = []
    for k in (0, 1):
        n = 24
        line = hip_line(k, n)
        cum = [0.0]
        for p, q in zip(line, line[1:]):
            cum.append(cum[-1] + (q - p).length)

        def at(d):
            d = max(0.0, min(cum[-1], d))
            j = next((i for i in range(n) if cum[i + 1] >= d - 1e-9), n - 1)
            t = (d - cum[j]) / (cum[j + 1] - cum[j])
            U = (line[min(j + 2, n)] - line[max(j - 1, 0)]).normalized()
            A = U.cross(V((0, 0, 1))).normalized()
            return line[j].lerp(line[j + 1], t), U, A.cross(U).normalized()
        # mortar bed
        b = Buf()
        sec = ((-0.125, -0.030), (-0.100, 0.036), (-0.052, 0.084), (0.052, 0.084), (0.100, 0.036), (0.125, -0.030))
        prev = None
        m = 16
        for i in range(m + 1):
            p, U, N = at(0.03 + (cum[-1] - 0.03) * i / m)
            A = U.cross(N)
            ring = [b.vert(p + A * (a + 0.008 * noise.noise(V((i * .9, j, k)))) + N * (h + 0.006 * noise.noise(V((i * .8, j, k + 5)))), 0.5) for j, (a, h) in enumerate(sec)]
            if prev:
                for j in range(len(sec) - 1):
                    b.face((prev[j], prev[j + 1], ring[j + 1], ring[j]))
            else:
                b.face(ring[::-1], smooth=False)               # the plug at the corner
            prev = ring
        o = b.obj(f'HipBed{k}', M['mortar'], 50)
        nz = sum(q.normal.z * q.area for q in o.data.polygons)
        if nz < 0:
            o.data.flip_normals()
        masters.append(o)
        cnt = int((cum[-1] - 0.10) / 0.205)
        b, pl = Buf(), Buf()
        for i in range(cnt + 1):
            p, U, N = at(0.0 + i * 0.205)
            tv = min(1, max(0, rng.gauss(0.45, 0.22)))
            yaw = rng.gauss(0, 0.02)
            U = (U + U.cross(N) * yaw).normalized()
            cap_tile(b, p + N * (0.034 + rng.uniform(-.002, .003)), U, N, 0.235, 0.098, 0.060, tv, 0.4, plug=pl)
        o = repeat(b.obj(f'HipCaps{k}', M['cap'], 40), 96, 12)
        fix_normals(o)
        if k:
            o['uv_master'] = 'HipCaps0'
        masters.append(o)
        o = repeat(pl.obj(f'HipPlugs{k}', M['mortar'], 30), 24, 8)
        if k:
            o['uv_master'] = 'HipPlugs0'
        masters.append(o)
    out = masters + [half_turn(o) for o in masters]
    # the ridge: bed, two courses of thin tiles laid flat, caps
    zt = A0 + RISE + BED
    b = Buf()
    x1 = RX + 0.10
    sec = ((-0.135, -0.075), (-0.100, 0.022), (0.100, 0.022), (0.135, -0.075))
    prev = None
    for i in range(9):
        x = -x1 + 2 * x1 * i / 8
        ring = [b.vert((x, a + 0.006 * noise.noise(V((i, j, 1))), zt + h), 0.5) for j, (a, h) in enumerate(sec)]
        if prev:
            for j in range(3):
                b.face((prev[j], prev[j + 1], ring[j + 1], ring[j]))
        if i in (0, 8):
            b.face(ring[::-1] if i == 0 else ring, smooth=False)
        prev = ring
    o = b.obj('RidgeBed', M['mortar'], 50); fix_normals(o); out.append(o)
    b = Buf()
    for c, (w, h0) in enumerate(((0.112, 0.018), (0.100, 0.036))):
        x = -x1 - 0.02 + (0.09 if c else 0)
        if c:
            slab(b, -x1 - 0.01, x - 0.003, w, zt + h0, 0.016, 0.4)
        while x < x1 + 0.01:
            e = min(x + 0.20, x1 + 0.02 - c * 0.01)
            if e - x > 0.03:
                slab(b, x, e - 0.003, w + rng.uniform(-.005, .005), zt + h0 + rng.uniform(-.0015, .0015), 0.016, min(1, max(0, rng.gauss(0.45, 0.22))))
            x += 0.20
    out.append(repeat(b.obj('RidgeCourses', M['cap'], 30), 20, 8))
    b, pl = Buf(), Buf()
    n = 11
    for i in range(n):
        x = -x1 - 0.03 + i * (2 * x1 + 0.06 - 0.215) / (n - 1)
        cap_tile(b, V((x, rng.uniform(-.003, .003), zt + 0.044)), V((1, 0, 0)), V((0, 0, 1)), 0.225, 0.092, 0.066, min(1, max(0, rng.gauss(0.45, 0.22))), 0.2, lift=0.012, plug=pl)
    # the last one is turned round so both ends of the ridge show a tile's front edge
    cap_tile(b, V((x1 + 0.035, 0, zt + 0.054)), V((-1, 0, 0)), V((0, 0, 1)), 0.225, 0.098, 0.070, 0.55, 0.2, lift=0.012)
    o = repeat(b.obj('RidgeCaps', M['cap'], 40), 96, 6); fix_normals(o); out.append(o)
    out.append(repeat(pl.obj('RidgePlugs', M['mortar'], 30), 24, 8))
    # what closes the two ends under the last caps, and the hollows under the cover tiles along the eaves
    b = Buf()
    for sx in (-1, 1):
        c = b.vert((sx * (x1 + 0.012), 0, zt + 0.046), 0.5)
        arc = [b.vert((sx * (x1 + 0.012), 0.082 * sin(-pi / 2 + pi * k / 8), zt + 0.046 + 0.062 * cos(-pi / 2 + pi * k / 8)), 0.5) for k in range(9)]
        for k in range(8):
            b.face((c, arc[k + 1], arc[k]) if sx < 0 else (c, arc[k], arc[k + 1]), smooth=False)
    out.append(b.obj('RidgeEnds', M['mortar'], 30))
    b = Buf()
    for f in range(4):
        grid = [[b.vert(fpt(f, half_w(f, s) * u, s, BED - 0.006), 0.5) for u in (-1, -.75, -.4, 0, .4, .75, 1)] for s in (0.012, 0.2, 0.4, 0.6, 0.8, 1.0)]
        for i in range(5):
            for j in range(6):
                q = (grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j])
                n_ = (V(b.v[q[1]]) - V(b.v[q[0]])).cross(V(b.v[q[3]]) - V(b.v[q[0]]))
                b.face(q if n_.z > 0 else q[::-1])
    o = b.obj('RoofBed', M['mortar'], 0)
    o.data.attributes.new('uv_small', 'FLOAT', 'FACE').data.foreach_set('value', np.full(len(o.data.polygons), 0.15, np.float32))
    out.append(o)
    b.v = [(x, y, z - 0.012) for x, y, z in b.v]                 # and its underside: no daylight between the boards
    b.f = [q[::-1] for q in b.f]
    o = b.obj('RoofUnder', M['mortar'], 0)
    o.data.attributes.new('uv_small', 'FLOAT', 'FACE').data.foreach_set('value', np.full(len(o.data.polygons), 0.08, np.float32))
    out.append(o)
    b = Buf()
    for f in range(4):
        ncol = int(half_w(f, 0) / PITCH) + 1
        for i in range(-ncol, ncol + 1):
            a = i * PITCH
            if abs(a) > half_w(f, 0) - 0.06:
                continue
            s = 0.042 / slope_len(f)
            U = (fpt(f, a, .04, BED) - fpt(f, a, 0, BED)).normalized()
            A = (fpt(f, a + .02, s, BED) - fpt(f, a - .02, s, BED)).normalized()
            N = A.cross(U); N = N if N.z > 0 else -N
            p = fpt(f, a, s, BED)
            low = b.vert(p + N * -0.020, 0.5)
            arc = [b.vert(p + A * (0.080 * q) + N * (0.010 + 0.052 * (1 - q * q) + 0.012 * 0), 0.5) for q in (-1, -.6, -.2, .2, .6, 1)]
            for k in range(5):
                b.face((low, arc[k], arc[k + 1]), smooth=False)
            nrm = (V(b.v[arc[0]]) - V(b.v[low])).cross(V(b.v[arc[1]]) - V(b.v[low]))
            if nrm.dot(U) > 0:
                for q in range(1, 6):
                    b.f[-q] = b.f[-q][::-1]
    out.append(repeat(b.obj('EavePlugs', M['mortar'], 30), 15, 10))
    return out


def slab(b, x0, x1, w, z, t, tv):
    """A thin tile laid flat in the ridge."""
    c = [b.vert((x, y, zz), tv, 0, 1) for zz in (z, z + t) for x, y in ((x0, -w), (x1, -w), (x1, w), (x0, w))]
    for q in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)):
        b.face(tuple(c[i] for i in q), smooth=False)


# ------------------------------------------------------------------ blinds
def tube(b, pts, r, sides=6, tv=0.5, u0=0.0, close=False, caps=False, ref=(0.31, 0.22, 0.93)):
    n = len(pts)
    pts = [V(p) for p in pts]
    prev = None
    ref = V(ref).normalized()                                   # one of its edges starts on this side
    u = u0
    first = None
    rad = r if callable(r) else (lambda t: r)
    m = n + 1 if close else n
    for i in range(m):
        p = pts[i % n]
        t = (pts[(i + 1) % n] - pts[(i - 1) % n]) if close else (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
        t.normalize()
        a = ref - t * ref.dot(t)
        if a.length < 0.15:
            a = V((1, 0, 0)) - t * t.x
        a.normalize(); ref = a
        c = t.cross(a)
        if i:
            u += (p - pts[(i - 1) % n]).length
        if close and i == n:
            ring = first
        else:
            ring = [b.vert(p + (a * cos(2 * pi * k / sides) + c * sin(2 * pi * k / sides)) * rad(i / max(1, n - 1)), tv) for k in range(sides)]
        first = first or ring
        if prev:
            for k in range(sides):
                k2 = (k + 1) % sides
                w = 2 * pi * rad(0.5) / sides
                b.face((prev[0][k], ring[k], ring[k2], prev[0][k2]), [(prev[1], k * w), (u, k * w), (u, (k + 1) * w), (prev[1], (k + 1) * w)], buv=[(prev[1], k * w), (u, k * w), (u, (k + 1) * w), (prev[1], (k + 1) * w)])
        elif caps:
            b.face(ring[::-1], smooth=False, buv=[b.v[i][:2] for i in ring[::-1]])
        prev = (ring, u)
    if caps and not close:
        b.face(prev[0], smooth=False, buv=[b.v[i][:2] for i in prev[0]])
    return u


def build_blind(M):
    """The rolled blind of the right side: split-bamboo slats wound in a spiral, tied up with three double cords."""
    rng = random.Random(77)
    x, z, R0, hl = PX, 2.715, 0.100, 1.70
    b = Buf()
    sw, st = 0.0125, 0.0055                                     # slat width and thickness
    slats = []                                                  # wound outside in: (angle, step, radius, ends, shade, grain offset)
    r, th = R0, 0.35
    while r > 0.026:
        da = (sw + 0.0012) / r
        slats.append((th, da, r, -hl + rng.uniform(-.006, .006), hl + rng.uniform(-.006, .006), min(1.0, max(0.0, rng.gauss(0.55, 0.2))), rng.uniform(0, 2), rng.uniform(0, 1)))
        th += da
        r -= 0.0068 * da / (2 * pi)
    nout = sum(1 for q in slats if q[2] > R0 - 0.0090)

    def sheet(first, last, ya, yb, n, ends):
        """slats first..last as one strip; ya, yb: their two ends; ends: which of them show"""
        rows, vs, vv = [], [], 0.0
        for k in range(first, last):
            th, da, r, e0, e1, tv, u0, v0 = slats[k]
            y0, y1 = ya(e0, e1), yb(e0, e1)
            prof_ = [(-0.5, r - st), (-0.45, r - st * 0.25), (-0.22, r), (0.22, r), (0.45, r - st * 0.25)] + ([(0.5, r - st)] if k == last - 1 else [])
            for i, (aa, rr) in enumerate(prof_):
                an = th + aa * da
                line = []
                for j in range(n + 1):
                    y = y0 + (y1 - y0) * j / n
                    sag = -0.012 * (1 - (y / hl) ** 2) + 0.0025 * noise.noise(V((y * 3, k * .2, 1)))
                    line.append((b.vert((x + rr * cos(an), y, z + rr * sin(an) + sag), tv), y))
                rows.append((line, vv, u0, v0 + i * 0.004))
                vv += (0.0045, 0.0034, 0.0055, 0.0034, 0.0045)[i] if i < 5 else 0
        for q, w_ in zip(rows, rows[1:]):
            g = q[3]
            for j in range(n):
                (i0, a0), (i1, a1), (i2, a2), (i3, a3) = q[0][j], q[0][j + 1], w_[0][j + 1], w_[0][j]
                b.face((i0, i1, i2, i3), [(q[2] + a0, g), (q[2] + a1, g), (q[2] + a2, g + .004), (q[2] + a3, g + .004)], buv=[(a0, q[1]), (a1, q[1]), (a2, w_[1]), (a3, w_[1])])
        for k in range(last - first):                            # the slats' cut ends
            p = rows[k * 5:k * 5 + 6]
            for end in ends:
                ids = [w_[0][end][0] for w_ in p]
                yy = p[2][0][end][1]
                d_ = -0.0055 if end == 0 else 0.0055
                uv = [(yy + d_, p[1][1])] + [(w_[0][end][1], w_[1]) for w_ in p[1:5]] + [(yy + d_, p[4][1])]
                b.face(ids[::-1] if end else ids, smooth=False, buv=uv[::-1] if end else uv)
    sheet(0, nout, lambda a, c: a, lambda a, c: c, 6, (0, 6))
    sheet(nout, len(slats), lambda a, c: a, lambda a, c: a + 0.07, 1, (0,))
    sheet(nout, len(slats), lambda a, c: c - 0.07, lambda a, c: c, 1, (1,))
    for sy in (-1, 1):                                          # a plug a little way in: no daylight through the winding
        y = sy * (hl - 0.008)
        rim = [(0.965 * R0 * cos(2 * pi * k / 18), 0.965 * R0 * sin(2 * pi * k / 18)) for k in range(18)]
        c0 = b.vert((x, y, z - 0.002), 0.05)
        ids = [b.vert((x + p, y, z + q - 0.002), 0.05) for p, q in rim]
        for k in range(18):
            k2 = (k + 1) % 18
            f_, u_ = (c0, ids[k], ids[k2]), [(0, 0), rim[k], rim[k2]]
            nn = (V(b.v[ids[k]]) - V(b.v[c0])).cross(V(b.v[ids[k2]]) - V(b.v[c0]))
            b.face(f_ if nn.y * sy > 0 else f_[::-1], [(p + 1, q) for p, q in (u_ if nn.y * sy > 0 else u_[::-1])], smooth=False, buv=u_ if nn.y * sy > 0 else u_[::-1])
    roll = b.obj('BlindRoll', M['bamboo'], 40)
    roll['ao_min'] = 0.62
    # the slats' faces: outward from the roll
    p0 = roll.data.polygons[2 * 6 + 1]
    if p0.normal.dot(V((p0.center.x - x, 0, p0.center.z - z))) < 0:
        assert False, 'slats wound inside out'
    b = Buf()
    beam_lo, beam_hi, bw = 2.955, 3.185, 0.084
    for i, y in enumerate((-1.18, 0.05, 1.24)):
        for d in (-0.008, 0.008):
            yy = y + d
            ring = [(x + (R0 + 0.0065) * cos(a), yy + 0.004 * sin(3 * a + i), z - 0.006 + (R0 + 0.0065) * sin(a)) for a in np.linspace(0, 2 * pi, 16, endpoint=False)]
            tube(b, ring, 0.0058, 5, 0.5 + 0.2 * rng.random(), close=True)
            w = bw + 0.007
            up = [(x - 0.012, yy, z + R0), (x - 0.035, yy, z + R0 + 0.035), (x - w + 0.012, yy, beam_lo - 0.008), (x - w, yy, beam_lo + 0.012), (x - w, yy + 0.004, beam_hi - 0.012), (x - w + 0.012, yy + 0.004, beam_hi + 0.002),
                  (x, yy + 0.004, beam_hi + 0.004), (x + w - 0.012, yy, beam_hi + 0.002), (x + w, yy, beam_hi - 0.012), (x + w, yy - 0.003, beam_lo + 0.012), (x + w - 0.012, yy, beam_lo - 0.008), (x + 0.035, yy, z + R0 + 0.035), (x + 0.012, yy, z + R0)]
            tube(b, up, 0.0058, 5, 0.5 + 0.2 * rng.random())
        # the knot on the inside and its two hanging ends with tassels
        kx, kz = x - R0 - 0.012, z + 0.045
        for q in range(3):
            an = q * 1.05
            tube(b, [(kx + 0.012 * cos(a) * cos(an), y + 0.017 * sin(a), kz + 0.013 * cos(a) * sin(an) + 0.004 * sin(2 * a)) for a in np.linspace(0, 2 * pi, 9, endpoint=False)], 0.0062, 5, 0.6, close=True)
        for d, ln in ((-0.012, 0.25), (0.014, 0.30)):
            hang = [(kx, y + d * 0.4, kz), (kx - 0.008, y + d, kz - 0.03), (kx - 0.006, y + d * 1.4, kz - ln * 0.5), (kx - 0.004, y + d * 1.5, kz - ln)]
            tube(b, hang, 0.0052, 5, 0.55)
            e = V(hang[-1])
            tube(b, [e + V((0, 0, 0.012)), e, e - V((0, 0, 0.012))], lambda t: 0.0085, 6, 0.4, caps=True)
            tube(b, [e - V((0, 0, 0.008)), e - V((0, 0, 0.03)), e - V((0.001, 0, 0.058))], lambda t: 0.006 + 0.007 * t, 7, 0.75, caps=True)
    cords = b.obj('BlindCords', M['hemp'], 50)
    for o in (cords,):                                           # tubes: outward by construction or all inward
        me = o.data
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    ms = [roll, cords]
    return ms + [half_turn(o) for o in ms]


# ------------------------------------------------------------------ benches
def build_benches(M):
    out = []
    mat = M['bench']
    for i, sx in enumerate((-1, 1)):
        x, zt, hl = sx * 2.24, HZ + 0.455, 1.36
        sit = lambda q, zt=zt: (0.9 if q.z > zt - 0.02 else 0.25) * (0.55 + 0.45 * noise.noise(V((q.y * 1.6, sx, 2)))) if q.z > zt - 0.05 else 0.0
        out.append(timber(f'Bench{i}_Seat', mat, [(x, -hl, zt - 0.034), (x, hl, zt - 0.034)], 0.36, 0.068, ch=0.016, seg=0.16, seed=300 + i, tv=0.55 + 0.1 * i, wear=sit, rough=0.006, corner=3))
        for k, sy in enumerate((-1, 1)):
            y = sy * 1.02
            for j, sd in enumerate((-1, 1)):
                top, foot = V((x + sd * 0.105, y, zt - 0.045)), V((x + sd * 0.165, y + sy * 0.075, HZ - 0.008))
                out.append(timber(f'Bench{i}_Leg{k}{j}', mat, [foot, top], 0.062, 0.075, ch=0.009, seg=0.12, seed=310 + 10 * i + 2 * k + j, tv=0.45, up=V((0, 1, 0)), rough=0.003))
            q = 0.62
            out.append(timber(f'Bench{i}_Rung{k}', mat, [(x - 0.200, y + sy * 0.045, HZ + 0.155), (x + 0.200, y + sy * 0.045, HZ + 0.155)], 0.030, 0.052, ch=0.005, seg=0.2, seed=330 + 10 * i + k, tv=0.6, rough=0.002, corner=1))
            out.append(timber(f'Bench{i}_Cleat{k}', mat, [(x - 0.165, y, zt - 0.082), (x + 0.165, y, zt - 0.082)], 0.070, 0.045, ch=0.006, seg=0.2, seed=340 + 10 * i + k, tv=0.4, rough=0.002, corner=1))
        out.append(timber(f'Bench{i}_Stretcher', mat, [(x, -1.105, HZ + 0.178), (x, 1.105, HZ + 0.178)], 0.034, 0.055, ch=0.006, seg=0.4, seed=350 + i, tv=0.5, rough=0.003, corner=1))
    return out


# ------------------------------------------------------------------ grass
def build_grass(M):
    rng = random.Random(3)
    b = Buf()

    def tuft(x, y, z, n, h, spread, out=(0, 0)):
        for _ in range(n):
            a = rng.uniform(0, 2 * pi)
            hh = h * rng.uniform(0.45, 1.15)
            w = 0.0024 * rng.uniform(0.8, 1.6)
            c = V((x + rng.gauss(0, spread), y + rng.gauss(0, spread), z))
            d = V((cos(a) + out[0], sin(a) + out[1], 0)) * hh * rng.uniform(0.25, 0.75)
            sd = V((-d.y, d.x, 0)).normalized() * w
            tv = rng.random()
            nb = d.normalized() * 0.0003                        # a hair between the blade's two faces
            st = [(0.0, 0.0, 1.0), (0.18, 0.45, 0.95), (0.52, 0.80, 0.65), (1.0, 0.86 + 0.1 * rng.random(), 0.0)]
            for flip in (1, -1):
                rows = [[b.vert(c + d * q + V((0, 0, hh * u)) + sd * k * r_ + nb * flip, tv, (0, .4, .75, 1)[i]) for k in ((-1, 1) if r_ else (0,))] for i, (q, u, r_) in enumerate(st)]
                for i in range(3):
                    f_ = (rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]) if i < 2 else (rows[i][0], rows[i][1], rows[i + 1][0])
                    q_ = [(0.0, 0.006), (0.4, 0.006), (0.75, 0.004), (1.0, 0.0)]
                    uv_ = [(-q_[i][1], q_[i][0] * hh), (q_[i][1], q_[i][0] * hh), (q_[i + 1][1], q_[i + 1][0] * hh), (-q_[i + 1][1], q_[i + 1][0] * hh)]
                    uv_ = uv_ if i < 2 else [uv_[0], uv_[1], (0.0, hh)]
                    b.face(f_ if flip > 0 else f_[::-1], buv=uv_ if flip > 0 else uv_[::-1])
    per = []
    for _ in range(170):
        side = rng.choice('ffbblr')
        if side in 'fb':
            x, y, o = rng.uniform(-HX, HX), (-HY - 0.012 if side == 'f' else HY + 0.012), (0, -.6 if side == 'f' else .6)
            if side == 'f' and -0.9 < x < 0.85:
                y = -HY - 0.385
        else:
            x, y, o = (-HX - 0.012 if side == 'l' else HX + 0.012), rng.uniform(-HY, HY), (-.6 if side == 'l' else .6, 0)
        if noise.noise(V((x * 0.9, y * 0.9, 6))) < -0.12:
            continue
        per.append((x, y, o))
    for x, y, o in per:
        tuft(x, y, 0.0, rng.randint(7, 13), rng.uniform(0.06, 0.16), 0.022, o)
    for sx in (-1, 1):                                          # against the pads
        for sy in (-1, 1):
            for _ in range(3):
                e = rng.uniform(-.2, .2)
                q = rng.choice(((sx * PX + e, sy * (PY + PAD_W / 2 + 0.012)), (sx * (PX + PAD_W / 2 + 0.012), sy * PY + e)))
                tuft(*q, HZ - 0.012, 5, 0.045, 0.012)
    o = repeat(b.obj('Grass', M['blade'], 0), 11, 24)
    o['ao_min'] = 0.85                                         # a blade is two faces back to back: its own AO would be black
    return o


# ------------------------------------------------------------------
def build(only=None):
    M = dict(stone=G.granite('GD_Granite', moss=1.25, foot_moss=0.85), earth=G.joint_earth('GD_Joint'),
             post=G.timber('GD_Post', base=(0.200, 0.128, 0.074), foot=HZ + PAD_H, weather=0.38), beam=G.timber('GD_Beam', base=(0.290, 0.192, 0.115), smoke=0.18),
             rafter=G.timber('GD_Rafter', base=(0.320, 0.212, 0.126), smoke=0.18, across=0.35),
             board=G.timber('GD_Board', base=(0.290, 0.200, 0.124), smoke=0.18), bench=G.timber('GD_Bench', base=(0.195, 0.125, 0.072), foot=HZ, moss=0.0, weather=0.25),
             tile=G.tile('GD_Tile'), cap=G.tile('GD_Cap', val=0.9), mortar=G.mortar('GD_Mortar'), bamboo=G.bamboo('GD_Bamboo', base=(0.520, 0.395, 0.215)), hemp=G.hemp('GD_Hemp', base=(0.300, 0.225, 0.130)), blade=G.blade('GD_Blade'))
    floor, base = build_base(M)
    frame = build_frame(M)
    raf = build_rafters(M)
    caps = build_caps(M)
    blind = build_blind(M)
    bench = build_benches(M)
    grass = build_grass(M)
    sp = tile_specs()
    settle(sp, M['tile'])
    t0 = tile_mesh('Tiles', sp, M['tile'], (5, 6), True, True)
    t1 = tile_mesh('Tiles_L1', sp, M['tile'], (2, 4), True, False)
    t2 = tile_mesh('Tiles_L2', sp, M['tile'], (1, 2), True, False, step=2)
    for o in (t1, t2):
        o.hide_render = True
    boxes = [((-HX, -HY, 0), (HX, HY, HZ)), ((-0.86, -HY - 0.37, 0), (0.80, -HY, 0.125))]
    for sx in (-1, 1):
        for sy in (-1, 1):
            boxes.append(((sx * PX - PAD_W / 2, sy * PY - PAD_W / 2, HZ), (sx * PX + PAD_W / 2, sy * PY + PAD_W / 2, HZ + PAD_H)))
            boxes.append(((sx * PX - PW / 2, sy * PY - PW / 2, HZ + PAD_H), (sx * PX + PW / 2, sy * PY + PW / 2, 3.17)))
        boxes.append(((sx * 2.24 - 0.18, -1.36, HZ), (sx * 2.24 + 0.18, 1.36, HZ + 0.455)))
    boxes.append(((-EX, -EY, 3.05), (EX, EY, 3.55)))            # the roof, so nothing drops through it
    boxes.append(((-1.9, -1.2, 3.55), (1.9, 1.2, 4.35)))
    return dict(asset='GD22_TeaPavilion', name_zh='四柱茶亭', groups={'Floor': floor, 'Stone': base, 'Timber': frame + bench, 'Rafter': raf + blind, 'Roof': caps},
                explicit={'Roof': t0}, explicit_lod={'Roof': (t1, t2)}, region={'Roof': (0.5, 0.0, 0.5)}, detail={'Grass': [grass]}, detail_group={'Grass': 'Stone'}, blades=('Grass',), lod_ratio={'Roof': (0.5, 0.4)}, uv_plan={'Floor': PLAN}, sharpen={'Floor': 0.7, 'Stone': 0.7}, lod_sharp={'Stone': 15, 'Floor': 15}, ao_floor={'Rafter': 0.42, 'Timber': 0.32},
                boxes=boxes, origin='台基底面中心，z=0 貼地；正面 -Y', ao_distance=0.7,
                note='台基 6 x 5 m；屋簷各出台基約 0.35-0.45 m；中間留空給茶桌和茶爐；左右短邊掛捲起的竹簾並固定長凳',
                reference='art/references/GD22/pavilion-three-view-cand-3.png, pavilion-details-cand-2.png; docs/execution/2026-12-21 T1, T2')


# the cameras of the checks; T1 is the concept picture's own camera (solved from 14 corner points, 4 px rms) and its crop
_T1 = (490 / 1536, 1060 / 1536, 1 - 640 / 1024, 1 - 310 / 1024)
VIEWS = {
    'T1': dict(loc=(-13.517, -18.406, 1.308), yaw_pitch=(0.626, 0.006), lens=29.79, res=(1536, 1024), pct=300, border=_T1),
    'T1warm': dict(warm=True, loc=(-13.517, -18.406, 1.308), yaw_pitch=(0.626, 0.006), lens=29.79, res=(1536, 1024), pct=300, border=_T1),
    'inside': dict(warm=True, exposure=0.5, loc=(1.15, -2.15, 1.62), look=(-0.55, 2.0, 1.45), lens=24, res=(1500, 1000)),
    'far': dict(loc=(-9.5, -12.0, 1.6), look=(0, 0, 2.0), lens=50, res=(1500, 1000)),
    'front': dict(loc=(0, -11.5, 1.7), look=(0, 0, 2.1), lens=42, res=(1500, 1000)),
    'side': dict(loc=(11.5, 0, 1.7), look=(0, 0, 2.1), lens=42, res=(1500, 1000)),
    'corner': dict(exposure=0.6, loc=(-4.9, -5.0, 2.2), look=(-2.7, -2.1, 3.15), lens=40, res=(1500, 1000)),
    'under': dict(exposure=1.6, loc=(0.6, -1.7, 1.65), look=(-0.5, 0.9, 3.7), lens=20, res=(1500, 1000)),
    'foot': dict(loc=(-3.6, -3.7, 1.35), look=(-2.45, -1.9, 0.40), lens=42, res=(1500, 1000)),
    'blind': dict(exposure=1.5, loc=(0.75, -1.1, 1.75), look=(2.5, 0.25, 2.65), lens=32, res=(1500, 1000)),
    'bench': dict(loc=(0.4, -2.0, 1.45), look=(2.25, -0.55, 0.50), lens=36, res=(1500, 1000)),
    'floor': dict(loc=(0.0, -4.6, 1.65), look=(0.1, 0.0, 0.30), lens=28, res=(1500, 1000)),
    'roof': dict(loc=(-6.2, -7.2, 6.4), look=(-0.4, -0.6, 3.6), lens=42, res=(1500, 1000)),
}
