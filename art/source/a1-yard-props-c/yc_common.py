"""Shared bits for C's 11/28 A1 batch C (yard props) on Josh's village-houses-b kit.

Acc gathers many small surfaces (leaves, stalks, vines, grain) into one mesh, so a row of crops is a handful of objects instead of
hundreds. Every vertex gets a 'cuv' attribute (u across, v along the part), which the leaf / stalk shaders below read.
"""
import math, random
from mathutils import Vector, noise
from ti_core import mesh
from cr_parts import set_attr_list
import ti_mats as tm


def smooth(a, b, x):
    t = min(1., max(0., (x - a) / (b - a))) if b != a else float(x >= b)
    return t * t * (3 - 2 * t)


class Acc:
    def __init__(self):
        self.V, self.F, self.C = [], [], []

    def grid(self, fn, nu, nv, closed_u=False, flip=False):
        """fn(u, v) -> xyz over u, v in [0, 1]."""
        cu = nu if closed_u else nu + 1; b = len(self.V)
        for j in range(nv + 1):
            for i in range(cu):
                self.V.append(tuple(fn(i / nu, j / nv))); self.C.append((i / nu, j / nv, 0.))
        for j in range(nv):
            for i in range(nu):
                a = b + j * cu + i; c = b + j * cu + (i + 1) % cu
                self.F.append((a + cu, c + cu, c, a) if flip else (a, c, c + cu, a + cu))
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
        b = len(self.V)
        for i, (p, (a, c), r) in enumerate(zip(pts, frames, radii)):
            for k in range(sides):
                t = math.tau * k / sides
                self.V.append(tuple(p + (a * math.cos(t) + c * math.sin(t)) * max(r, .0004)))
                self.C.append((k / sides, v0 + (v1 - v0) * i / (n - 1), 0.))
        for i in range(n - 1):
            for k in range(sides):
                j = (k + 1) % sides
                self.F.append((b + i * sides + k, b + i * sides + j, b + (i + 1) * sides + j, b + (i + 1) * sides + k))
        if cap:
            self.F.append(tuple(b + k for k in range(sides - 1, -1, -1)))
            self.F.append(tuple(b + (n - 1) * sides + k for k in range(sides)))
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

    def build(self, name, mat, solid=None, recalc=False, **kw):
        if not self.F: return None
        o = mesh(name, self.V, self.F, mat, smooth=True, solid=solid, **kw)
        if recalc:                       # closed solids: let bmesh point every face outward
            import bmesh
            bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
        set_attr_list(o, 'cuv', self.C)
        return o


def nz(x, y, z=0., s=1.):
    return noise.noise(Vector((x * s, y * s, z * s)))


# ------------------------------------------------------------------ materials (on the kit's node helper, read 'cuv')
def veg_leaf(name, base, mid, tip, rib=None, rib_w=.07, rim=None, crinkle=.6, spots=0., slot='Main', rough=.55):
    """Leaf on 'cuv': base -> mid -> tip along v, a pale midrib (u = 0.5) that fades toward the tip, rims tinted, crinkle bump."""
    m, g = tm._new(name, slot)
    P = g.geo('Position')
    C = g.attr('cuv'); cs = g.node('ShaderNodeSeparateXYZ'); g.link(C, cs.inputs[0])
    u, v = cs.outputs['X'], cs.outputs['Y']
    au = g.math('ABSOLUTE', g.math('SUBTRACT', u, .5))
    n = g.noise(P, 55.0, 3, .55)
    col = g.ramp(g.math('ADD', v, g.math('MULTIPLY', g.math('SUBTRACT', n, .5), .18)), [(.0, base), (.45, mid), (.92, tip)])
    if rib:
        rb = g.math('MULTIPLY', g.maprange(au, rib_w, rib_w * .35), g.maprange(v, .95, .35))
        col = g.mix(rb, col, rib)
        veins = g.math('MULTIPLY', g.maprange(g.math('ABSOLUTE', g.math('SINE', g.math('MULTIPLY', g.math('SUBTRACT', v, g.math('MULTIPLY', au, .6)), 40.0))), .14, .0),
                       g.maprange(au, rib_w, rib_w * 2.5))
        col = g.mix(g.math('MULTIPLY', veins, .35), col, rib)
    if rim:
        col = g.mix(g.math('MULTIPLY', g.maprange(au, .38, .5), .5), col, rim)
    if spots:
        sp = g.maprange(g.noise(P, 140.0, 2, .5), .66, .72)
        col = g.mix(g.math('MULTIPLY', sp, spots), col, (.09, .07, .03))
    ao = g.ao(.025)
    col = g.mul(1.0, col, g.ramp(ao, [(0, (.42, .44, .38)), (1, (1, 1, 1))]))
    cr = g.noise(P, 90.0, 3, .6)
    tm._finish(g, col, rough, 0.0, g.bump(cr, crinkle, .0015), spec=.35)
    return m


def stalk(name, base, mid, tip, slot='Main', rough=.5, ribs=.3):
    """Stalk / scallion / vine on 'cuv' (v along): base -> tip ramp, fine lengthwise ribs."""
    m, g = tm._new(name, slot)
    P = g.geo('Position')
    C = g.attr('cuv'); cs = g.node('ShaderNodeSeparateXYZ'); g.link(C, cs.inputs[0])
    u, v = cs.outputs['X'], cs.outputs['Y']
    n = g.noise(P, 40.0, 3, .5)
    col = g.ramp(g.math('ADD', v, g.math('MULTIPLY', g.math('SUBTRACT', n, .5), .12)), [(.0, base), (.3, mid), (1., tip)])
    rb = g.maprange(g.math('ABSOLUTE', g.math('SINE', g.math('MULTIPLY', u, 31.4))), .2, 1.)
    col = g.mix(g.math('MULTIPLY', rb, ribs * .3), col, tuple(c * .78 for c in mid))
    ao = g.ao(.02)
    col = g.mul(1.0, col, g.ramp(ao, [(0, (.45, .45, .42)), (1, (1, 1, 1))]))
    tm._finish(g, col, rough, 0.0, g.bump(rb, .15, .0004), spec=.4)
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


def tub(name, c, R0, Hh, mat, hoop, staves=18, flare=.1, base=.022, seed=0, hoops=(.22, .74), group='Main', detail=0, n=None):
    """A staved wooden tub (washing basin): staves with seams and a little hand-made unevenness, two split-bamboo hoops."""
    from ti_core import torus
    R = random.Random(seed); off = [R.uniform(-.0012, .0012) for _ in range(staves)]; top = [R.uniform(-.003, .002) for _ in range(staves)]
    prof = tub_profile(R0, Hh, flare, base)
    c = Vector(c)
    def rfn(r, z, a, v):
        k = (a / math.tau * staves) % staves; i = int(k); fr = k - i
        seam = math.exp(-(min(fr, 1 - fr) / .035) ** 2)
        if r > .02 and z > .004: r += off[i] - .0022 * seam
        return r
    acc = Acc()
    def fn_wrap(u, v):
        return None
    revolve(acc, c, prof, n or staves * 4, rfn)
    # uneven stave tops: lift the rim rows by each stave's own amount
    for j, (r, z) in enumerate(prof):
        if abs(z - Hh) < .0065:
            for k in range(n or staves * 4):
                idx = j * (n or staves * 4) + k
                a = k / (n or staves * 4) * staves
                x, y, zz = acc.V[idx]; acc.V[idx] = (x, y, zz + top[int(a) % staves])
    o = acc.build(name, mat, recalc=True, group=group, grain='z', detail=detail)
    Rb = R0 * (1 - flare)
    for h in hoops:
        z = Hh * h; rr = Rb + (R0 - Rb) * z / Hh + .004
        torus(name + '_Hoop', (c.x, c.y, c.z + z), rr, .0055, hoop, major=max(32, staves * 3), minor=5, group=group, detail=max(detail, 1), grain='z')
    return dict(R0=R0, Hh=Hh, Rb=Rb, base=base, inner=lambda z: Rb - .018 + (R0 - Rb) * z / Hh)


def disc(acc, c, r, z, bump=0., seed=0., n=28, rings=4, dome=0.):
    c = Vector(c)
    return acc.grid(lambda u, v: (c.x + math.cos(u * math.tau) * r * v, c.y + math.sin(u * math.tau) * r * v,
                                  c.z + z + dome * (1 - v * v) + bump * nz(math.cos(u * math.tau) * v * 4 + seed, math.sin(u * math.tau) * v * 4, seed)),
                    n, rings, closed_u=True)


def gourd_dipper(name, c, mat, yaw=0., s=1., tilt=0., group='Main', detail=0):
    """Half a dried bottle gourd: a round shell bowl (open on top) and its neck curving out and up as the handle, a little hook at the tip."""
    from mathutils import Matrix
    M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(tilt, 4, 'X') @ Matrix.Diagonal((s, s, s, 1.))
    acc = Acc(); Rb = .085
    prof = [(.004, .0), (.045, .004), (.075, .02), (.088, .045), (.086, .068), (.081, .075), (.077, .07), (.078, .048), (.066, .022), (.04, .01), (.004, .008)]
    revolve(acc, (0, 0, 0), prof, 28)
    pts = [Vector((Rb * .78, 0, .055)), Vector((.13, 0, .07)), Vector((.18, 0, .1)), Vector((.21, 0, .14)), Vector((.215, 0, .17)), Vector((.2, 0, .185)), Vector((.188, 0, .175))]
    acc.tube(pts, [.032, .022, .016, .013, .011, .009, .007], sides=8)
    acc.V = [tuple(M @ Vector(v)) for v in acc.V]
    return acc.build(name, mat, group=group, detail=detail, grain='z', recalc=False)


def bamboo_ladle(name, c, cup_mat, handle_mat, yaw=0., s=1., group='Main', detail=0):
    """A wooden dipper (cand-2 of YP17): a small staved cup with a bamboo handle pushed through its wall near the rim."""
    from mathutils import Matrix
    from cr_parts import pole
    M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Diagonal((s, s, s, 1.))
    acc = Acc(); revolve(acc, (0, 0, 0), tub_profile(.05, .085, .04, .012, .009), 24)
    acc.V = [tuple(M @ Vector(v)) for v in acc.V]
    o = acc.build(name + '_Cup', cup_mat, recalc=True, group=group, detail=detail, grain='z')
    a = M @ Vector((.02, 0, .062)); b = M @ Vector((.4, 0, .13))
    pole(name + '_Handle', tuple(a), tuple(b), .011 * s, .01 * s, handle_mat, node_gap=.16, seed=3, seg=8, group=group, detail=detail)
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
