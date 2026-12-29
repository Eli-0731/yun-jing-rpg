"""QP06b training posts (C, 12/04 pack): the shapes. Five posts out of one set of tools, every one with its own spec (qp06b.py).

trunk()     one log as a grid of rows and columns. Each drying crack owns three columns (lip, bottom, lip) that follow it up the log and in over the
            sawn top, so a crack is a real wedge with sharp lips. Beaten hollows, knots, bark, a side split away: all in the same skin.
splinters() fibres torn up round a hollow, slivers fixed at one end
band()      a rope of three laid strands wound tight round the log (it bridges cracks and hollows), with its loose ends and stray hairs
stones(), earth(), grass()   what holds the foot

Metres; front is -Y, angle 0 = front, + towards +X; z = 0 is the ground and nothing goes below it. Points carry what the materials (qp_post_mats) read:
tv shade of the piece, crack 0-1, hol (0 in the middle of a hollow, 1 at its rim, 3 far away), end (1 above and below a hollow, 0 beside it), bark 0-1, cleft 0-1, knot 0-1, and gid/row/col, from
which qp_post_export builds the lower levels of detail.
"""
from math import sin, cos, pi, sqrt, atan2, hypot, floor
import random
import bmesh
import bpy
import numpy as np
from mathutils import geometry, Vector, noise
from mathutils.bvhtree import BVHTree

V = Vector
ATTR = ('tv', 'crack', 'hol', 'end', 'bark', 'cleft', 'knot', 'gid', 'row', 'col')


def smooth(x, a=0.0, b=1.0):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def wrap(a):
    return (a + pi) % (2 * pi) - pi


def nz(x, y, z=0.0):
    return noise.noise(V((x, y, z)))


class Buf:
    """Points, faces, corner UVs (GrainUV: metres, u along the piece; CapUV: end grain, -9 elsewhere; BakeUV: metres, to be packed), point data."""
    grids = {}
    count = 0

    def __init__(self):
        self.v, self.f, self.g, self.c, self.b = [], [], [], [], []
        self.at = {k: [] for k in ATTR}

    @classmethod
    def new_grid(cls, **spec):
        cls.count += 1
        cls.grids[cls.count] = spec
        return cls.count

    def vert(self, p, **k):
        self.v.append(tuple(p))
        for n in ATTR:
            self.at[n].append(float(k.get(n, {'tv': 0.5, 'hol': 3.0}.get(n, 0.0))))
        return len(self.v) - 1

    def face(self, idx, g=None, c=None, b=None):
        self.f.append(tuple(idx))
        self.g.append(g or [(self.v[i][0], self.v[i][1]) for i in idx])
        self.c.append(c or [(-9.0, -9.0)] * len(idx))
        self.b.append(b or [(self.v[i][0], self.v[i][1]) for i in idx])

    def obj(self, name, mat, sharp=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for n, src in (('GrainUV', self.g), ('CapUV', self.c), ('BakeUV', self.b)):
            me.uv_layers.new(name=n).data.foreach_set('uv', np.array([x for f in src for uv in f for x in uv], np.float32))
        for k, x in self.at.items():
            me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.array(x, np.float32))
        me.polygons.foreach_set('use_smooth', [True] * len(self.f))
        me.materials.append(mat)
        me.update()
        if sharp:
            me.set_sharp_from_angle(angle=np.radians(sharp))
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        return o


# ------------------------------------------------------------------ the log
class Log:
    """The bare shape of a post: where its skin is at (angle, height), without the cracks."""

    def __init__(self, s):
        self.s, self.H, self.R = s, s['H'], s['R']
        self.sd = s['seed'] * 7.31

    def axis(self, z):
        lx, ly = self.s.get('lean', (0, 0))
        bx, by = self.s.get('bend', (0, 0))
        k = z / self.H
        w = sin(pi * k)
        return lx * z + bx * w, ly * z + by * w

    def hollow(self, a, z):
        """(how deep, u, end): u is 0 in the middle of the nearest beaten hollow and 1 at its rim; end is 1 above and below it, 0 beside it."""
        dep, best, end = 0.0, 3.0, 0.0
        for h in self.s.get('hollows', ()):
            u = hypot(wrap(a - h['a']) / h['ha'], (z - h['z']) / h['hz'])
            e = abs(z - h['z']) / h['hz'] / max(u, 1e-6)
            u *= 1 + 0.17 * nz(a * 1.7, z * 4.2, self.sd + h['z'])
            if u < best:
                best, end = u, e
            if u < 1:
                dep = max(dep, h['d'] * (1 - u ** 2.2) ** 1.35)
        return dep, best, end

    def bark(self, a, z):
        b = 0.0
        for q in self.s.get('bark', ()):
            u = hypot(wrap(a - q['a']) / q['ha'], (z - q['z']) / q['hz'])
            u += 0.34 * nz(a * 2.6, z * 3.4, self.sd + 5) + 0.16 * nz(a * 9, z * 8, self.sd + 9)
            b = max(b, 1 - smooth(u, 0.86, 0.95))
        return b

    def skin(self, a, z):
        """(radius, extras)"""
        s, k, sd = self.s, z / self.H, self.sd
        r = self.R * (1 + s.get('taper', 0.05) * (0.5 - k))
        r *= 1 + 0.10 * max(0.0, 1 - z / 0.34) ** 2 * (1 + 0.8 * nz(cos(a) * 1.4, sin(a) * 1.4, sd))             # the butt swells a little
        r *= 1 + s.get('oval', 0.03) * cos(2 * (a - s.get('oval_a', 0.6)) + 0.5 * z)
        r += 0.0095 * nz(cos(a) * 1.5 + z * 0.35, sin(a) * 1.5, z * 1.5 + sd) + 0.0042 * nz(cos(a) * 2.6, sin(a) * 2.6, z * 5.5 + sd)
        tw = a - s.get('twist', 0.0) * z
        r += s.get('flutes', 0.0050) * nz(cos(tw) * 5.0, sin(tw) * 5.0, z * 0.7 + sd) + 0.0026 * nz(cos(tw) * 14, sin(tw) * 14, z * 1.8 + sd)
        kn = 0.0
        for ka, kz, size, up in s.get('knots', ()):
            d = hypot(wrap(a - ka) * self.R, (z - kz) * 0.72) / size
            r += up * (np.exp(-(d / 0.95) ** 2) - 0.55 * np.exp(-(d / 0.36) ** 2))
            kn = max(kn, 1 - min(1.0, d / 1.25))
        bk = self.bark(a, z)
        r += s.get('bark_t', 0.008) * bk * (1 + 0.35 * nz(cos(a) * 11, sin(a) * 11, z * 4 + sd))
        dep, u, end = self.hollow(a, z)
        r -= dep
        if 0.72 < u < 1.25:                                                    # ragged where the fibres have gone
            r += 0.0048 * smooth(u, 0.72, 0.92) * (1 - smooth(u, 1.08, 1.25)) * nz(cos(tw) * 16, sin(tw) * 16, z * 7 + sd) * min(1.0, dep / 0.004 + 0.35)
        cl = 0.0
        for q in s.get('clefts', ()):                                          # a side split away: a plane along the grain that runs out lower down
            w = cos(wrap(a - q['a']))
            if w > 0.15:
                p = q['p'] + q['k'] * (self.H - z) + 0.0110 * smooth(nz(tw * 6.0, z * 0.9, sd), -0.10, 0.10) + 0.0060 * nz(tw * 16, z * 1.6, sd) + 0.0034 * nz(tw * 46, z * 4, sd)
                zb = q['z'] + 0.075 * nz(tw * 5, 1.7, sd) + 0.050 * nz(tw * 19, 4.1, sd)       # it broke off across the fibres in a ragged step
                on = smooth(z, zb - 0.008, zb + 0.014)
                if on and p / w < r:
                    cl = max(cl, on * smooth(r - p / w, 0.0, 0.004))
                    r = lerp(r, p / w, on)
        return r, dict(hol=u, end=end, bark=bk, cleft=cl, knot=kn)

    def top(self, x, y):
        s = self.s
        tx, ty = s.get('sawn', (0, 0))
        return self.H + tx * x + ty * y + 0.0024 * nz(x * 26, y * 26, self.sd) - s.get('dome', 0.004) * (hypot(x, y) / self.R) ** 2.5

    def dir(self, a):
        return sin(a), -cos(a)

    def at(self, a, z, up=0.0):
        r = self.skin(a, z)[0] + up
        x, y = self.axis(z)
        d = self.dir(a)
        return V((x + r * d[0], y + r * d[1], z))


def trunk(name, mat, s, base=64):
    L = Log(s)
    H, R, sd = L.H, L.R, L.sd
    tw = s.get('twist', 0.0)
    cr = sorted((dict(c) for c in s['cracks']), key=lambda c: wrap(c['a']))
    back = max(range(len(cr)), key=lambda i: abs(wrap(cr[i]['a'])))             # the seam of the skin lies in the crack nearest the back
    cr = [cr[(back + i) % len(cr)] for i in range(len(cr))]
    a0 = cr[0]['a']
    for c in cr:
        c['a'] = a0 + (c['a'] - a0) % (2 * pi)
    gaps = [(cr[i + 1]['a'] if i + 1 < len(cr) else a0 + 2 * pi) - c['a'] for i, c in enumerate(cr)]
    fill = [max(2, round(base * g / (2 * pi)) - 1) for g in gaps]
    cols = [('c', i, 0) for i in range(0)]
    cols = []
    for i in range(len(cr)):
        cols += [(i, 'v', 0)] + [(i, 'r', 0)] + [(i, 'f', k) for k in range(fill[i])] + [((i + 1) % len(cr), 'l', 0)]
    n = len(cols)
    nat = 0.0050 / R

    def env(c, z):
        e = smooth(z, c['z0'], c['z0'] + c.get('fade', 0.22))
        if c.get('z1') is not None:
            e *= 1 - smooth(z, c['z1'] - c.get('fade', 0.22), c['z1'])
        return e * (0.82 + 0.55 * nz(c['a'] * 5, z * 3.1, sd) + 0.45 * nz(c['a'] * 7, z * 11, sd))

    def centre(c, z):
        return c['a'] + tw * z + 0.050 * nz(c['a'] * 3, z * 2.2, sd) + 0.026 * nz(c['a'] * 9, z * 8, sd) + 0.012 * nz(c['a'] * 9, z * 23, sd)

    def angles(half, z):
        """The angle of every column, from the half widths of the cracks at this height."""
        ce = [centre(c, z) for c in cr] + [centre(cr[0], z) + 2 * pi]
        ha = half + half[:1]
        out = []
        for i in range(len(cr)):
            a, b = ce[i] + ha[i], ce[i + 1] - ha[i + 1]
            out += [ce[i], a] + [lerp(a, b, (k + 1) / (fill[i] + 1)) for k in range(fill[i])] + [b]
        return out
    # rows up the side: closer where the skin does more
    zs, z = [0.0], 0.0
    edges = [(h['z'] + q * h['hz'], 0.10) for h in s.get('hollows', ()) for q in (-1, 1)] + [(H, 0.14)] + [(q['z'], 0.12) for q in s.get('clefts', ())] + [(k[1], 0.05) for k in s.get('knots', ())]
    while z < H - 0.030:
        st = 0.024 - 0.0125 * max([0.0] + [1 - min(1.0, abs(z - q) / w) for q, w in edges])
        z = min(z + st, H - 0.013)
        zs.append(z)
    wide = lambda c, z: c['w'] * (1 + 0.9 * (z / H) ** 5 * (c.get('z1') is None))
    b = Buf()
    rows, kind = [], []
    dzr = [min(0.085, c['d'] * 1.5) for c in cr]

    def ring_side(z, inset, drop, tt):
        half, dep = [], []
        for c in cr:
            e = max(0.0, env(c, z))
            hw = wide(c, z) * e
            half.append(lerp(nat, hw / R, smooth(e, 0.02, 0.35)))
            dep.append(c['d'] * e)
        an = angles(half, min(z, H))
        ids = []
        for (i, k, _), a in zip(cols, an):
            aa = wrap(a)
            r, x = L.skin(aa, z)
            ax = L.axis(z)
            d = L.dir(aa)
            if k == 'v':
                c = cr[i]
                dd = min(dep[i] * (1 - 0.60 * (1 - smooth(x['hol'], 0.55, 1.05))), 0.74 * r)
                zz = z
                if c.get('z1') is None:
                    zz = z - dzr[i] * smooth(z, H - 0.24, H - 0.013) + dzr[i] * tt * 0.10
                    if tt:
                        dd = c['d'] * max(0.0, env(c, H)) * (1 + 0.04 * tt)
                    zz = min(zz, H - 0.006)
                r2 = r - dd
                if not (c.get('z1') is None):
                    r2 -= inset; zz += drop + (L.top(r * d[0], r * d[1]) - H) * smooth(z, H - 0.30, H - 0.012)
                p = (ax[0] + r2 * d[0], ax[1] + r2 * d[1], max(0.0, zz))
                x = dict(x, crack=min(1.0, dd / 0.010))
            else:
                r2 = r - inset * (1 + 0.6 * nz(aa * 6, 3.1, sd)) + (0.0009 if k in 'lr' and dep[i if k == 'r' else i] > 0.006 else 0)
                x0, y0 = r * d[0], r * d[1]
                lift = (L.top(x0, y0) - H) * smooth(z, H - 0.30, H - 0.012)
                p = (ax[0] + r2 * d[0], ax[1] + r2 * d[1], z + lift + drop)
            ids.append(b.vert(p, tv=0.5, row=len(rows), col=len(ids), gid=gid, **x))
        rows.append((ids, an, z)); kind.append('side')

    rng = random.Random(s['seed'])
    gid = Buf.new_grid(kind='trunk')
    for z in zs:
        ring_side(z, 0.0, 0.0, 0.0)
    ring_side(H - 0.0125, 0.0030, 0.0065, 1.0)
    ring_side(H - 0.0125, 0.0085, 0.0105, 2.0)
    # in over the sawn top
    ax = L.axis(H)
    n_side = len(rows)
    rim = [hypot(b.v[i][0] - ax[0], b.v[i][1] - ax[1]) for i in rows[n_side - 3][0]]
    for f in (0.90, 0.72, 0.52, 0.34, 0.17):
        half, e_ = [], []
        for c in cr:
            inn = c.get('inn', 0.5) if c.get('z1') is None else 2.0
            e = max(0.0, (f - inn) / (1 - inn)) if inn < 1 else 0.0
            e_.append(e)
            half.append(lerp(nat * (0.6 + 0.4 * f), wide(c, H) * e / (f * R), smooth(e, 0.0, 0.25)))
        an = angles(half, H)
        ids = []
        for j, ((i, k, _), a) in enumerate(zip(cols, an)):
            aa = wrap(a)
            d = L.dir(aa)
            r0, x = L.skin(aa, H - 0.004)
            r0 -= 0.0085
            rr = f * r0
            zt = L.top(rr * d[0], rr * d[1])
            ck = 0.0
            if k == 'v' and e_[i] > 0:
                c = cr[i]
                inn = c.get('inn', 0.5) * r0
                t = (r0 - rr) / (r0 - inn)
                r1 = L.skin(aa, H - 0.004)[0] - c['d'] * max(0.0, env(c, H)) * 1.08
                r1 = max(r1, inn + 0.004)
                rr, zt, ck = lerp(r1, inn, t), lerp(H - dzr[i] * 0.80 - 0.0125, zt - 0.002, t), 1 - 0.7 * t
            ids.append(b.vert((ax[0] + rr * d[0], ax[1] + rr * d[1], zt), row=len(rows), col=len(ids), gid=gid, crack=ck, cleft=0.0))
        rows.append((ids, an, H)); kind.append('cap')
    for i, r in enumerate(range(n_side - 3, len(rows))):                          # over the worn edge: 1 where the side ends, 0 on the top (attribute knot)
        for j in rows[r][0]:
            b.at['knot'][j] = (1.0, 0.45, 0.0)[min(i, 2)]
    # faces
    big = max(rim)
    capuv = lambda i: ((b.v[i][0] - ax[0]) / big, (b.v[i][1] - ax[1]) / big)
    capb = lambda i: (b.v[i][0] - ax[0] + 9, b.v[i][1] - ax[1])
    an0 = rows[0][1][0]
    room = [0.0]                                                                 # atlas: a crack's walls stand steep, give each half a centimetre
    for k in range(n):
        room.append(room[-1] + 0.005 * ('v' in (cols[k][1], cols[(k + 1) % n][1])))
    for r in range(len(rows) - 1):
        (A, aa, za), (B, ab, zb) = rows[r], rows[r + 1]
        cap = kind[r + 1] == 'cap'
        for k in range(n):
            k2 = (k + 1) % n
            idx = (A[k], A[k2], B[k2], B[k])
            wa = (aa[k], aa[k2] + (2 * pi if k2 == 0 else 0)); wb = (ab[k], ab[k2] + (2 * pi if k2 == 0 else 0))
            hz = lambda i: b.v[i][2] if r < n_side - 3 else b.v[i][2] + 0.6 * (r - n_side + 3) * 0.004
            g = [((za if q < 2 else zb) + s['seed'] * 0.37, (w - tw * (za if q < 2 else zb)) * R) for q, w in enumerate((wa[0], wa[1], wb[1], wb[0]))]
            if 'v' in (cols[k][1], cols[k2][1]):                                   # a crack's walls: the grain runs up them, their depth is its width
                pr = [((0, 3), (1, 2)), ((1, 2), (0, 3))][cols[k2][1] == 'v']       # (corners at the bottom, corners at the lip)
                for v_, l_ in zip(*pr):
                    dd = (V(b.v[idx[v_]]) - V(b.v[idx[l_]])).length
                    g[v_] = (g[v_][0], g[l_][1] + (dd if cols[k2][1] == 'v' else -dd))
            if cap:
                b.face(idx, g, [capuv(i) for i in idx], [capb(i) for i in idx])
            else:
                zr = lambda q: (za, za, zb, zb)[q] + 0.006 * max(0, (r if q < 2 else r + 1) - (n_side - 3))
                b.face(idx, g, [capuv(i) for i in idx] if r >= n_side - 3 else None, [((w - an0) * R + room[k + (q in (1, 2))], zr(q)) for q, w in enumerate((wa[0], wa[1], wb[1], wb[0]))])
    x0, y0 = 0.0, 0.0
    m = b.vert((ax[0], ax[1], L.top(0, 0)), row=len(rows), col=-1, gid=gid)
    B = rows[-1][0]
    for k in range(n):
        idx = (B[k], B[(k + 1) % n], m)
        b.face(idx, [(0, 0)] * 3, [capuv(i) for i in idx], [capb(i) for i in idx])
    # what the lower levels keep
    size = [c['d'] * c['w'] * ((c.get('z1') or H + 0.3) - c['z0']) for c in cr]
    order = sorted(range(len(cr)), key=lambda i: -size[i])

    def keep(big_n, step):
        ks = {0}
        on = set(order[:big_n])
        for j, (i, k, q) in enumerate(cols):
            if k in 'vlr' and i in on:
                ks.add(j)
            elif k == 'f' and q % step == step // 2:
                ks.add(j)
        return sorted(ks)
    nr = len(rows)
    r1 = sorted({0, *[i for i in range(n_side) if i % 3 != 1 or i >= n_side - 3], *range(n_side, nr)})
    r2 = sorted({0, *[i for i in range(0, n_side - 4, 3)], n_side - 3, n_side - 1, n_side, nr - 3})
    Buf.grids[gid].update(cols=n, total=nr, apex=True, rows=(r1, r2), keep=(keep(max(4, len(cr) * 2 // 3), 1), keep(3, 2)))
    o = b.obj(name, mat, 46)
    print(f'{name}: {nr} rows x {n} columns, {len(cr)} cracks, {2 * nr * n} tris')
    return o, L


# ------------------------------------------------------------------ torn fibres
def sliver(b, pts, nrm, w, t, gid, tv, u0, tip=0.12, pw=1.7, **at):
    """A thin splinter along pts, three-sided, running out to a point."""
    m = len(pts)
    rows = []
    for i, p in enumerate(pts):
        d = (pts[min(m - 1, i + 1)] - pts[max(0, i - 1)]).normalized()
        sd = d.cross(nrm[i]).normalized()
        q = i / (m - 1)
        k = max(tip, (1 - q ** pw)) * (0.72 + 0.28 * min(1, q * 4))
        x = dict(tv=tv, row=i, gid=gid, knot=q, **at)
        rows.append([b.vert(p + sd * w / 2 * k, col=0, **x), b.vert(p + nrm[i] * t * k, col=1, **x), b.vert(p - sd * w / 2 * k, col=2, **x)])
    ln = [0.0]
    for p, q in zip(pts, pts[1:]):
        ln.append(ln[-1] + (q - p).length)
    v0 = u0 * 0.37
    for i in range(m - 1):
        for k in range(3):
            k2 = (k + 1) % 3
            idx = (rows[i][k], rows[i][k2], rows[i + 1][k2], rows[i + 1][k])
            g = [(u0 + ln[i + (q > 1)], v0 + w * 0.6 * (k + (q in (1, 2)))) for q in range(4)]
            b.face(idx[::-1], g[::-1], None, [(x[1] - v0, x[0] - u0) for x in g[::-1]])


def splinters(name, mat, L, s):
    """What the blows have torn up round every hollow. The wood splits along its fibres, so it comes up in tufts: a few flat splinters side by side, fixed
    at the rim, their points lifted and turned away from the blows. Most tufts stand along the lower and upper rim."""
    rng = random.Random(s['seed'] * 13 + 1)
    b = Buf()
    done = 0
    for h in s.get('hollows', ()):
        cnt = 0
        for _ in range(3000):
            if cnt >= h.get('fray', 60):
                break
            ph = rng.uniform(0, 2 * pi)
            if rng.random() > 0.10 + 0.90 * abs(cos(ph)) ** 1.3:
                continue
            q = rng.gauss(0.93, 0.09)
            a0, z0 = h['a'] + sin(ph) * h['ha'] * q, h['z'] + cos(ph) * h['hz'] * q
            if not 0.74 < L.hollow(a0, z0)[1] < 1.08:
                continue
            up = 1 if cos(ph) > (0.25 if rng.random() < 0.8 else -2) else -1
            big = rng.uniform(0.55, 1.0) * (0.55 + 0.45 * abs(cos(ph)))                # this tuft
            turn, rise = rng.gauss(0, 0.13) + 0.14 * sin(ph), rng.uniform(0.10, 0.30)
            for _ in range(rng.randint(3, 8)):
                a, z = a0 + rng.gauss(0, 0.011) / L.R * (0.5 + big), z0 + rng.gauss(0, 0.011)
                if not 0.70 < L.hollow(a, z)[1] < 1.12:
                    continue
                ln = 0.085 * big * rng.uniform(0.35, 1.0)
                w = rng.uniform(0.0020, 0.0085) * (0.4 + 0.6 * big)
                t = rng.uniform(0.0008, 0.0016) * (0.6 + 40 * w)
                lift, bow = ln * rise * rng.uniform(0.6, 1.5), rng.uniform(1.4, 2.3)
                drift = (turn + rng.gauss(0, 0.07)) * ln / L.R
                m = 5 if ln > 0.034 else 4
                pts, nr = [], []
                for i in range(m):
                    k = i / (m - 1)
                    aa, zz = a + drift * k ** 1.3, z + up * ln * k
                    p = L.at(aa, zz, -0.0022 + 0.0022 * min(1, 3 * k) + lift * k ** bow)
                    d = L.dir(aa)
                    pts.append(p); nr.append(V((d[0], d[1], 0)))
                gid = Buf.new_grid(kind='sliver', cols=3, total=m, rows=((0, 2, m - 1), None), keep=((0, 1, 2), None), drop=(rng.random() < 0.45, True))
                sliver(b, pts, nr, w, t, gid, rng.random(), rng.uniform(0, 1.3), tip=0.06, pw=rng.uniform(1.1, 2.0), hol=1.0)
                cnt += 1
        done += cnt
    if not done:
        return None
    print(f'{name}: {done}')
    return b.obj(name, mat, 24)


def shards(name, mat, L, s):
    """Where a piece broke off the top, flat splits of wood still stand on the ledge, close to the fresh face."""
    rng = random.Random(s['seed'] * 17 + 5)
    b = Buf()
    done = 0
    for c in s.get('clefts', ()):
        for _ in range(c.get('shards', 0)):
            a = c['a'] + rng.uniform(-1.0, 1.0)
            z = next((z / 500 for z in range(int(c['z'] * 500) - 60, int(c['z'] * 500) + 60) if L.skin(a, z / 500)[1]['cleft'] > 0.35), None)
            if z is None or L.skin(a, z + 0.03)[1]['cleft'] < 0.9:
                continue
            ln, w = rng.uniform(0.010, 0.042) * rng.uniform(0.6, 1), rng.uniform(0.007, 0.020)
            if z + ln > L.H - 0.03:
                continue
            r0, r1 = L.skin(a, z - 0.016)[0], L.skin(a, z + 0.03)[0]
            r_, d = r0 - 0.0045 - rng.uniform(0.0, 0.62) * (r0 - r1), L.dir(a)
            pts = []
            for i in range(3):
                zz = z - 0.036 + (ln + 0.036) * i / 2
                x, y = L.axis(zz)
                pts.append(V((x + r_ * d[0], y + r_ * d[1], zz)))
            gid = Buf.new_grid(kind='sliver', cols=3, total=3, rows=((0, 2), None), keep=((0, 1, 2), None), drop=(rng.random() < 0.2, True))
            sliver(b, pts, [V((d[0], d[1], 0))] * 3, w, rng.uniform(0.002, 0.0045), gid, 0.5, rng.uniform(0, 1.6), tip=0.25, hol=3.0)
            done += 1
    return b.obj(name, mat, 40) if done else None


def weed(objs):
    """Take out splinters and hairs that lie flat on something (faces less than 1.8 mm apart flicker in an engine) or hang in the air."""
    vs, fs, own = [], [], []
    for o in objs:
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='SHORT_EDGE')          # as the exporter will
        bm.to_mesh(o.data); bm.free()
        me, k = o.data, len(vs)
        gid = [int(round(x.value)) for x in me.attributes['gid'].data]
        vs += [v.co.copy() for v in me.vertices]
        for p in me.polygons:
            q = list(p.vertices)
            for i in range(1, len(q) - 1):
                fs.append((q[0] + k, q[i] + k, q[i + 1] + k)); own.append((o.name, gid[q[0]]))
    loose = lambda w: w[1] and Buf.grids[w[1]]['kind'] == 'sliver'
    tree = BVHTree.FromPolygons(vs, fs, epsilon=0.0)
    nr = [(vs[b] - vs[a]).cross(vs[c] - vs[a]).normalized() for a, b, c in fs]
    out = set()
    for i, (a, b, c) in enumerate(fs):
        A, B, C = vs[a], vs[b], vs[c]
        m = (A + B + C) / 3
        for p in (m, m.lerp(A, .6), m.lerp(B, .6), m.lerp(C, .6)):
            for _, _, j, _ in tree.find_nearest_range(p, 0.0018):
                if j is None or j == i or own[i] in out or own[j] in out or not (loose(own[i]) or loose(own[j])) or nr[i].dot(nr[j]) < 0.995 or {a, b, c} & set(fs[j]):
                    continue
                q = p - nr[j] * nr[j].dot(p - vs[fs[j][0]])
                if geometry.intersect_point_tri(q, *(vs[x] for x in fs[j])):
                    out.add(max((w for w in (own[i], own[j]) if loose(w)), key=lambda w: w[1]))
    solid = [k for k, w in enumerate(own) if not loose(w)]
    base = BVHTree.FromPolygons(vs, [fs[k] for k in solid], epsilon=0.0)
    parts = {}
    for f, w in zip(fs, own):
        if loose(w):
            parts.setdefault(w, []).append(f)
    for w, q in parts.items():
        if w not in out and not BVHTree.FromPolygons(vs, q, epsilon=0.0).overlap(base) and min(base.find_nearest(vs[k])[3] for f in q for k in f) > 0.0012:
            out.add(w)
    for o in objs:
        bad = {g for n, g in out if n == o.name}
        if bad:
            bm = bmesh.new(); bm.from_mesh(o.data)
            lay = bm.verts.layers.float['gid']
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if int(round(v[lay])) in bad], context='VERTS')
            bm.to_mesh(o.data); bm.free()
    print(f'weeded {len(out)} of {len(parts)} splinters and hairs')


# ------------------------------------------------------------------ rope
class Wrap:
    """How far from the log's middle a tight cord lies: the convex outline of the skin over the cord's width."""

    def __init__(self, L, z0, z1, r, n=90):
        self.L, self.z0, self.st = L, z0, 0.008
        self.tab = []
        an = [2 * pi * k / n for k in range(n)]
        self.n = n
        for i in range(int((z1 - z0) / self.st) + 2):
            z = z0 + i * self.st
            rr = [max(L.skin(wrap(a), min(L.H - 0.02, max(0.0, z + d)))[0] for d in (-0.6 * r, 0, 0.6 * r)) for a in an]
            P = np.array([(q * cos(a), q * sin(a)) for q, a in zip(rr, an)])
            order = sorted(map(tuple, P))
            hull = []
            for seq in (order, order[::-1]):
                part = []
                for p in seq:
                    while len(part) > 1 and (part[-1][0] - part[-2][0]) * (p[1] - part[-2][1]) - (part[-1][1] - part[-2][1]) * (p[0] - part[-2][0]) <= 0:
                        part.pop()
                    part.append(p)
                hull += part[:-1]
            h = np.array(hull)
            e = np.roll(h, -1, 0) - h
            nn = np.stack([e[:, 1], -e[:, 0]], 1); nn /= np.linalg.norm(nn, axis=1)[:, None]
            off = (nn * h).sum(1)
            D = np.array([(cos(a), sin(a)) for a in an])
            q = D @ nn.T
            self.tab.append(np.where(q > 1e-6, off[None] / np.maximum(q, 1e-6), 9).min(1))
        self.tab = np.array(self.tab)

    def __call__(self, a, z):
        i = min(max((z - self.z0) / self.st, 0), len(self.tab) - 1.001)
        k = (a % (2 * pi)) / (2 * pi) * self.n
        i0, k0 = int(i), int(k) % self.n
        fi, fk = i - i0, k - int(k)
        t = self.tab
        return lerp(lerp(t[i0, k0], t[i0, (k0 + 1) % self.n], fk), lerp(t[i0 + 1, k0], t[i0 + 1, (k0 + 1) % self.n], fk), fi)


def cord_mesh(b, pts, out, r, tv, seed, pitch=None, u0=0.0):
    """Three laid strands. Nine sides; the rows are a ninth of the lay apart, so the valleys between the strands run exactly along edges."""
    pitch = pitch or 7.7 * r
    st = pitch / 9
    P = [V(p) for p in pts]
    ln = [0.0]
    for p, q in zip(P, P[1:]):
        ln.append(ln[-1] + (q - p).length)
    m = max(3, int(ln[-1] / st))
    X = np.array([p[:] for p in P]); O = np.array([o[:] for o in out])
    at = np.linspace(0, ln[-1], m + 1)
    X = np.stack([np.interp(at, ln, X[:, i]) for i in range(3)], 1)
    O = np.stack([np.interp(at, ln, O[:, i]) for i in range(3)], 1)
    T = np.gradient(X, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    O -= T * (O * T).sum(1)[:, None]; O /= np.linalg.norm(O, axis=1)[:, None]
    S = np.cross(T, O)
    n = 9
    tot = m + 1
    cut = max(1, round(1.05 / st))                                               # the strip in the atlas is cut every metre or so
    gid = Buf.new_grid(kind='cord', cols=n, total=tot, round_=r * 0.93)
    rows = []
    for i in range(tot):
        rr = r * (1 + 0.035 * nz(at[i] * 21, seed, 1.0)) * (0.14 + 0.86 * min(1.0, min(i, m - i) / 2.0) ** 0.45)            # drawn in where it is cut
        ids = []
        for k in range(n):
            a = 2 * pi * k / n + pi                                              # (the seam lies against the log)
            t = ((k + i) % 3) / 3 * 2 - 1                                        # -1 in the valley, +-1/3 on a strand's back
            q = rr * (1.03 - 0.23 * (t * t - 1 / 9) / (8 / 9))
            p = X[i] + (O[i] * cos(a) + S[i] * sin(a)) * q
            ids.append(b.vert(p, tv=tv, row=i, col=k, gid=gid))
        rows.append(ids)
    circ = 2 * pi * r
    for i in range(m):
        c = i // cut
        for k in range(n):
            k2 = (k + 1) % n
            uv = lambda ii, kk: (u0 + at[ii], kk / n * circ)
            bu = lambda ii, kk: (kk / n * circ + 0.2 * c, at[ii] - at[c * cut])
            for idx, ij in (((rows[i][k], rows[i][k2], rows[i + 1][k]), ((i, k), (i, k + 1), (i + 1, k))), ((rows[i][k2], rows[i + 1][k2], rows[i + 1][k]), ((i, k + 1), (i + 1, k + 1), (i + 1, k)))):
                b.face(idx, [uv(*x) for x in ij], None, [bu(*x) for x in ij])
    keep = sorted({0, m, *range(0, m, cut)})
    Buf.grids[gid].update(rows=(sorted({*range(0, m + 1, 2), *keep}), sorted({*range(0, m + 1, 5), *keep})), keep=((0, 2, 3, 4, 5, 6, 7),) * 2)                # (the two sides left out lie against the log)
    return X, O, T, at


def frayed(b, p, d, o, r, rng, n=16, ln=0.034):
    """The cut end of a rope, come apart into fibres."""
    s = d.cross(o).normalized()
    for i in range(n):
        a, q = rng.uniform(0, 2 * pi), sqrt(rng.random()) * r * 0.42
        side = (o * cos(a) + s * sin(a))
        L_ = ln * rng.uniform(0.6, 1.3)
        spread = rng.uniform(0.15, 0.75) * L_
        pts = [p - d * 0.009 + side * q + d * L_ * k + side * spread * k ** 1.8 + V((0, 0, -0.25 * L_ * k * k)) for k in (0, .4, .75, 1)]
        gid = Buf.new_grid(kind='sliver', cols=3, total=4, rows=((0, 3), None), keep=((0, 1, 2), None), drop=(rng.random() < 0.6, True))
        nn = side if abs(side.dot(d)) < 0.9 else o
        sliver(b, pts, [nn] * 4, rng.uniform(0.0016, 0.0036), 0.0012, gid, rng.random(), rng.uniform(0, 1), tip=0.2)


def rest_on(arr, r, R, laid):
    """How far off the skin (in r) the rope lies once its turns are laid: on the skin, or on whatever turn already lies there, bending no sharper than
    a rope does. arr: rows of (angle, height, least)"""
    a, z, k = arr[:, 0], arr[:, 1], arr[:, 2].copy()
    ln = np.concatenate([[0], np.cumsum(np.hypot(np.diff(a) * R, np.diff(z)))])
    da = (a[:, None] - a[None] + pi) % (2 * pi) - pi
    d = np.hypot(da * R, z[:, None] - z[None]) / r
    bite = 1.52                                                                    # pulled tight, one rope beds into the other (2 = just touching)
    under = (ln[:, None] - ln[None] > 6 * r) & (d < bite)
    under[:laid] = False
    up = np.sqrt(np.maximum(0, bite ** 2 - d ** 2))
    least = k.copy()
    for _ in range(5):
        need = np.maximum(least, np.where(under, k[None] + up, 0).max(1))
        k = need.copy()
        for _ in range(9):
            s = k.copy(); s[1:-1] = 0.25 * k[:-2] + 0.5 * k[1:-1] + 0.25 * k[2:]
            s = np.maximum(need, s); s[:laid] = arr[:laid, 2]
            k = s
    return k


def band(name, mat, L, q, seed):
    """One rope: q = dict(z height of the lowest turn, turns, r, a where the ends are, cross: runs back over its own turns in front as an X,
    slack: the lowest turn has slipped (metres), ends: length of the two loose ends)."""
    rng = random.Random(seed)
    r, n, z0 = q['r'], q['turns'], q['z']
    pit = 2 * r * 0.965
    low = z0 - q.get('slack', 0.0) - 0.20
    W = Wrap(L, low, z0 + pit * n + 0.12, r)
    a0 = q.get('a', 2.4)
    ends = q.get('ends', (0.055, 0.085))
    key = []                                                                       # (angle, height, how far off the skin in r)
    st = 0.045
    # the first end comes up out of the lowest turn
    m = 10
    for i in range(m):
        t = i / m
        key.append((a0 - 0.42 * (1 - t) ** 1.0, z0 - ends[0] * (1 - t) ** 1.6, 0.90 + 0.25 * (1 - t) ** 3))
    jit = [rng.uniform(-0.0022, 0.0022) for _ in range(n + 3)]
    for i in range(int(n * 2 * pi / st)):
        ph = i * st
        k = ph / (2 * pi)
        j = int(k)
        z = z0 + pit * k + lerp(jit[j], jit[j + 1], smooth(k - j)) * (1 if n > 1 else 0)
        off = 0.90
        if q.get('slack') and k < 1:                                               # the slipped turn sags in front
            z -= q['slack'] * (0.5 - 0.5 * cos(2 * pi * k)) * (0.75 + 0.25 * sin(3 * ph + 1))
            off += 0.5 * (0.5 - 0.5 * cos(2 * pi * k))
        key.append((a0 + ph, z, off))
    aN, zN, laid = key[-1][0], z0 + pit * n, len(key)
    if q.get('cross'):                                                             # down across the front, round behind below the turns, up across the front
        zb = z0 - 1.15 * r
        F = (-aN) % (2 * pi)                                                       # how far on the front is
        F += 2 * pi * (F < 1.4)
        G, mid = F + 2 * pi, (zN + zb) / 2                                         # it stands off the skin only where it runs over other rope
        path = [(0.0, zN, 0.9), (F - 1.02, zN + 0.5 * r, 0.9), (F - 0.74, zN + 0.2 * r, 0.9), (F, mid, 0.9), (F + 0.70, zb - 0.3 * r, 0.9), (F + 0.98, zb - 0.95 * r, 0.9),
                (G - 1.02, zb - 1.1 * r, 0.9), (G - 0.70, zb - 0.3 * r, 0.9), (G, mid, 0.9), (G + 0.70, zN + 1.2 * r, 0.9), (G + 0.98, zN + 2.0 * r, 0.9), (G + 1.5, zN + 2.1 * r, 0.9)]
        x = np.array([p[0] for p in path])
        for ph in np.arange(st, x[-1], st):
            i = int(np.searchsorted(x, ph)) - 1
            t = smooth((ph - x[i]) / (x[i + 1] - x[i])) if path[i][2] != path[i + 1][2] or path[i][1] != path[i + 1][1] else 0
            tl = (ph - x[i]) / (x[i + 1] - x[i])
            key.append((aN + ph, lerp(path[i][1], path[i + 1][1], 0.5 * t + 0.5 * tl), lerp(path[i][2], path[i + 1][2], t)))
        aN, zN = key[-1][0], key[-1][1]
        fall = [(0.10, 0.0, 0.9), (0.32, -0.35 * r, 0.9), (0.55, -0.5 * (zN - z0), 0.9), (0.70, z0 - zN - 1.8 * r, 0.9), (0.77, z0 - zN - 4.3 * r, 0.9), (0.80, z0 - zN - 4.3 * r - ends[1], 1.05)]
    else:                                                                          # the last end falls over the turns and hangs below them
        fall = [(0.10, 0.0, 0.9), (0.32, -0.35 * r, 0.9), (0.62, -0.5 * (zN - z0), 0.9), (0.80, z0 - zN - 0.4 * r, 0.9), (0.86, z0 - zN - 2.2 * r, 0.9), (0.90, z0 - zN - 2.2 * r - ends[1], 1.05)]
    pr = (0.0, 0.0, key[-1][2])
    for f in fall:
        k_n = max(3, int(hypot((f[0] - pr[0]) * L.R, f[1] - pr[1]) / 0.012))
        for i in range(1, k_n + 1):
            t = i / k_n
            key.append((aN + lerp(pr[0], f[0], t), zN + lerp(pr[1], f[1], t), lerp(pr[2], f[2], smooth(t))))
        pr = f
    arr = np.array(key)
    for _ in range(2):                                                             # take the corners out
        arr[1:-1] = 0.25 * arr[:-2] + 0.5 * arr[1:-1] + 0.25 * arr[2:]
    arr[:, 2] = rest_on(arr, r, L.R, laid)
    for _ in range(1):
        arr[1:-1] = 0.25 * arr[:-2] + 0.5 * arr[1:-1] + 0.25 * arr[2:]
    pts, out = [], []
    for a, z, k in arr:
        rr = W(a, z) + k * r
        x, y = L.axis(z)
        d = L.dir(a)
        pts.append(V((x + rr * d[0], y + rr * d[1], z))); out.append(V((d[0], d[1], 0)))
    b = Buf()
    X, O, T, at = cord_mesh(b, pts, out, r, q.get('tv', 0.5), seed)
    frayed(b, V(X[0]), -V(T[0]), V(O[0]), r, rng, 14, 0.026)
    frayed(b, V(X[-1]), V(T[-1]), V(O[-1]), r, rng, 18, 0.036)
    for _ in range(q.get('hairs', 46)):                                            # stray hairs
        i = rng.randrange(2, len(X) - 2)
        a = rng.uniform(-1.25, 1.25)
        o, s_, t = V(O[i]), V(np.cross(T[i], O[i])), V(T[i])
        nn = (o * cos(a) + s_ * sin(a)).normalized()
        ln = rng.uniform(0.010, 0.026)
        way = t * rng.choice((-1, 1)) * rng.uniform(0.3, 1) + nn * rng.uniform(0.35, 0.9) + s_ * rng.uniform(-.4, .4)
        p0 = V(X[i]) + nn * r * 0.86
        pts2 = [p0 + way.normalized() * ln * k + V((0, 0, -0.2 * ln * k * k)) for k in (0, 0.5, 1)]
        gid = Buf.new_grid(kind='sliver', cols=3, total=3, rows=((0, 2), None), keep=((0, 1, 2), None), drop=(rng.random() < 0.7, True))
        sliver(b, pts2, [nn] * 3, rng.uniform(0.0007, 0.0013), 0.0006, gid, rng.random(), rng.uniform(0, 1), tip=0.35)
    print(f'{name}: {at[-1]:.2f} m of rope, {len(b.f)} faces')
    return b.obj(name, mat, 80)


# ------------------------------------------------------------------ the foot
def stones(name, mat, specs, n=6):
    """Field stones half sunk in the ground: a rounded block with a few broad breaks. (angle, distance from the post's middle, length, width, height, turn, seed, shade)"""
    b = Buf()
    for (a, dist, sx, sy, sz, deg, seed, tv) in specs:
        x, y, z = sin(a) * dist, -cos(a) * dist, sz * 0.16
        rnd = random.Random(seed)
        sd = V((seed * 1.37, seed * 2.11, seed * 0.73))
        cuts = [(V((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 0.9))).normalized(), rnd.uniform(0.78, 0.97)) for _ in range(9)]
        t = np.radians(deg)
        ca, sa = cos(t), sin(t)
        idx, ids = {}, {}

        def vert(p):
            k = tuple(round(c * n) for c in p)
            if k not in idx:
                q = V(p)
                q /= (abs(q.x) ** 5 + abs(q.y) ** 5 + abs(q.z) ** 5) ** 0.2
                for d, c in cuts:
                    e = q.dot(d) - c
                    if e > 0:
                        q -= d * e * 0.88
                q *= 1 + 0.10 * noise.noise(q * 1.1 + sd) + 0.045 * noise.noise(q * 3.1 + sd) + 0.016 * noise.noise(q * 8.0 + sd)
                px, py, pz = q.x * sx / 2, q.y * sy / 2, q.z * sz / 2
                idx[k] = (x + px * ca - py * sa, y + px * sa + py * ca, z + pz)
            return idx[k]
        off = 3.0 + len(b.v) * 0.01
        for ax in range(3):
            for sg in (-1, 1):
                for i in range(n):
                    for j in range(n):
                        c = []
                        for da, db in ((0, 0), (1, 0), (1, 1), (0, 1)):
                            p = [0, 0, 0]
                            p[ax] = sg
                            p[(ax + 1) % 3], p[(ax + 2) % 3] = -1 + 2 * (i + da) / n, -1 + 2 * (j + db) / n
                            c.append(tuple(p))
                        c = c if sg > 0 else c[::-1]
                        q = [vert(p) for p in c]
                        if max(w[2] for w in q) <= 0.002:
                            continue
                        f = []
                        for p, w in zip(c, q):
                            k = tuple(round(e * n) for e in p)
                            if k not in ids:
                                ids[k] = b.vert((w[0], w[1], max(0.0, w[2])), tv=tv)
                            f.append(ids[k])
                        b.face(f)
    o = b.obj(name, mat, 48)
    o['unwrap'] = 1                                                               # the exporter unwraps them itself
    return o


def heap(L, e, a, q):
    """The trodden earth at angle a, q from the post (0) to where it has run out (1): (x, y, z)."""
    r0 = L.skin(wrap(a), 0.02)[0] - 0.014
    c, s_, sd = cos(a), sin(a), L.sd
    r1 = e['r'] * (1 + 0.42 * nz(c * 1.6, s_ * 1.6, sd) + 0.24 * nz(c * 4, s_ * 4, sd) + 0.17 * nz(c * 9, s_ * 9, sd) + 0.12 * nz(c * 19, s_ * 19, sd))
    r = lerp(r0, r1, q)
    x, y = s_ * r, -c * r
    k = max(0.0, 1 - q)
    return x, y, max(0.0, e['h'] * k ** 1.5 * (1 + 0.55 * nz(x * 8, y * 8, sd)) + 0.0045 * min(1.0, 3 * k) * nz(x * 38, y * 38, 1)) if q < 1 else 0.0


HEAP_Q, HEAP_N = (0.0, 0.18, 0.38, 0.60, 0.82, 1.0), 84


def on_heap(L, e, a, q):
    """The same, on the heap's flat faces."""
    k = (a % (2 * pi)) / (2 * pi) * HEAP_N
    i = min(len(HEAP_Q) - 2, sum(q >= w for w in HEAP_Q) - 1)
    t = min(1.0, (q - HEAP_Q[i]) / (HEAP_Q[i + 1] - HEAP_Q[i]))
    c = [V(heap(L, e, 2 * pi * (int(k) + dk) / HEAP_N, HEAP_Q[i + di])) for di in (0, 1) for dk in (0, 1)]
    return c[0].lerp(c[1], k % 1).lerp(c[2].lerp(c[3], k % 1), t)


def clods(name, mat, L, s):
    """Crumbs of the same earth, most of them where the heap runs out, so that it has no outline: five-sided lumps, a third of them already sunk in."""
    rng = random.Random(s['seed'] * 19 + 3)
    b = Buf()
    e = s['earth']
    n, laid = 5, []
    for _ in range(round(230 * e['r'])):
        a, q = rng.uniform(0, 2 * pi), max(0.45, rng.gauss(1.0, 0.13))
        r = rng.uniform(0.0035, 0.0085) * (1.55 if rng.random() < 0.16 else 1)
        q = min(q, 1 - 0.1 * r / e['r'])                                              # the outermost still lean on the heap
        x, y, z = on_heap(L, e, a, q)
        if any(hypot(x - sin(w[0]) * w[1], y + cos(w[0]) * w[1]) < 0.42 * w[2] for w in s['stones']) or any(hypot(x - u, y - v) < 1.05 * (r + w) for u, v, w in laid):
            continue
        laid.append((x, y, r))
        h, t, sq = r * rng.uniform(0.45, 0.95), rng.uniform(0, 2 * pi), rng.uniform(0.62, 1.0)
        tv = rng.random()
        z = max(0.0, z - 0.0035)
        gid = Buf.new_grid(kind='clod', cols=n, total=2, apex=True, rows=((0, 1), None), keep=((0, 1, 2, 3, 4), None), drop=(rng.random() < 0.55, True))
        rows = []
        for i, (k, u) in enumerate(((1.0, 0.0), (0.70, 0.72))):
            ring = []
            for j in range(n):
                w = 2 * pi * (j + rng.uniform(-0.25, 0.25)) / n
                p, o = cos(w) * r * k * rng.uniform(0.8, 1.15), sin(w) * r * k * sq * rng.uniform(0.8, 1.15)
                ring.append(b.vert((x + p * cos(t) - o * sin(t), y + p * sin(t) + o * cos(t), z + h * u * rng.uniform(0.8, 1.1) + 0.0035 * (z > 0) * i), tv=tv, hol=q, gid=gid, row=i, col=j))
            rows.append(ring)
        m = b.vert((x, y, z + h + 0.0035 * (z > 0)), tv=tv, hol=q, gid=gid, row=2, col=-1)
        pl = lambda f: [(b.v[i][0] + 12, b.v[i][1]) for i in f]
        for j in range(n):
            f = (rows[0][j], rows[0][(j + 1) % n], rows[1][(j + 1) % n], rows[1][j])
            b.face(f, None, None, pl(f))
            f = (rows[1][j], rows[1][(j + 1) % n], m)
            b.face(f, None, None, pl(f))
    return b.obj(name, mat, 40)


def earth(name, mat, L, s):
    """The earth trodden in round the post: a low uneven heap that runs out to the ground."""
    b = Buf()
    e = s['earth']
    seg = HEAP_N
    prev = None
    for q in HEAP_Q:
        ring = []
        for k in range(seg):
            ring.append(b.vert(heap(L, e, 2 * pi * k / seg, q), hol=q))
        if prev:
            for k in range(seg):
                k2 = (k + 1) % seg
                f = (prev[k], ring[k], ring[k2], prev[k2])
                b.face(f, None, None, [(b.v[i][0] + 6, b.v[i][1]) for i in f])
        prev = ring
    return b.obj(name, mat)


def grass(name, mat, L, tufts, seed):
    """tufts: (angle, distance, blades, height, spread). Each blade: two sides, narrow at the root, bent over at the tip."""
    rng = random.Random(seed)
    b = Buf()
    for a0, dist, cnt, h, spread in tufts:
        cx, cy = sin(a0) * dist, -cos(a0) * dist
        for i in range(cnt):
            a = rng.uniform(0, 2 * pi)
            hh = h * rng.uniform(0.42, 1.12)
            w = rng.uniform(0.0027, 0.0055) * min(1.0, 0.55 + hh * 2.6)
            x, y = cx + rng.gauss(0, spread), cy + rng.gauss(0, spread)
            rr = hypot(x, y)
            if rr < L.R * 1.10:                                                    # not inside the post
                x, y = x / rr * L.R * 1.10, y / rr * L.R * 1.10
            c = V((x, y, 0.0))
            d = V((cos(a) + 1.0 * sin(a0), sin(a) - 1.0 * cos(a0), 0))
            lie = min(1.0, d.length / 2 * rng.uniform(0.35, 1.15))                  # how far it leans out: the tips of the lowest hang
            d.normalize()
            sd = V((-d.y, d.x, 0)) * w
            fold = d * w * 0.35
            tv = rng.random()
            gid = Buf.new_grid(kind='blade', rank=rng.random())
            st, q, u = [(0.0, 0.0, 0.62)], 0.0, 0.0
            t0, t1 = 0.04 + 0.30 * lie, 0.35 + 1.75 * lie
            for j, (l_, r_) in enumerate(((0.27, 1.0), (0.24, 1.0), (0.21, 0.82), (0.17, 0.52), (0.15, 0.0))):
                t = lerp(t0, t1, ((j + 0.5) / 5) ** 1.25)
                q, u = q + 1.12 * l_ * sin(t), u + 1.12 * l_ * cos(t)
                st.append((q, u, r_))
            for flip in (1, -1):
                off = V((0, 0, 0)) if flip > 0 else -d * 0.0003
                rows = [[b.vert(c + d * hh * q + V((0, 0, hh * u)) + sd * k * r_ + off - fold * abs(k) * r_, tv=tv, crack=j / 5, gid=gid, row=j, col=k) for k in ((-1, 1) if r_ else (0,))] for j, (q, u, r_) in enumerate(st)]
                for j in range(5):
                    f = (rows[j][0], rows[j][1], rows[j + 1][1], rows[j + 1][0]) if j < 4 else (rows[j][0], rows[j][1], rows[j + 1][0])
                    ww = [q[2] * 0.005 for q in st]
                    lv = [0, .30, .57, .81, 1.0, 1.17]
                    uv = [(-ww[j], lv[j] * hh), (ww[j], lv[j] * hh), (ww[j + 1], lv[j + 1] * hh), (-ww[j + 1], lv[j + 1] * hh)]
                    uv = uv if j < 4 else [uv[0], uv[1], (0.0, lv[5] * hh)]
                    b.face(f if flip > 0 else f[::-1], None, None, uv if flip > 0 else uv[::-1])
    return b.obj(name, mat)
