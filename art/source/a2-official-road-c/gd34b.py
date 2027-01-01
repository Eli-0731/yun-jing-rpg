"""GD34b roadside lamp post, the leaning one (C, 12/21 A2 pack): a peeled, crooked trunk held by a heap of field stones, a thin round pole
lashed across it with hemp rope, a forked branch as a prop, a rope loop with a forged hook.

The lantern (LF02a) is not part of it, see gd34a. Reference: art/references/GD34 (lamp-b three-view 3) and concept picture V2.
"""
from math import sin, cos, pi, atan2, sqrt
import random
import numpy as np
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree
import gd_parts as P
from gd34a import mats, tufts

V = Vector
H = 3.0
AXIS = P.smooth_line([(-0.075, 0.010, 0.0), (-0.052, 0.004, 0.55), (0.004, -0.006, 1.20), (0.032, 0.0, 1.85), (0.046, 0.004, 2.45), (0.058, 0.004, H - 0.005)], 8)
R0, R1 = 0.087, 0.067                           # trunk radius at the foot and at the top
ZP, RP = 2.690, 0.0285                          # where the pole crosses, its radius
XH = -0.485


def axis(z):
    for p, q in zip(AXIS, AXIS[1:]):
        if q.z >= z:
            return p.lerp(q, (z - p.z) / (q.z - p.z))
    return AXIS[-1].copy()


def radius(z):
    t = z / H
    return (R0 + (R1 - R0) * min(1.0, t * 1.15)) * (1 + 0.10 * max(0.0, 0.10 - t) / 0.10)


YP = axis(ZP).y - radius(ZP) - RP + 0.014       # the pole lies in a shallow notch in the trunk's front


def pole_pt(x):
    """The pole's axis: thin, a little bent, rising toward the lantern."""
    return V((x, YP + 0.006 * sin(x * 5.0), ZP - 0.150 * (x - 0.05) - 0.075 * (x - 0.05) ** 2 + 0.004 * sin(x * 9.0)))


def skin(o):
    """How far the trunk's surface really is from its axis, in a direction, at a height."""
    t = BVHTree.FromPolygons([v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons])

    def f(a, z):
        c, d = axis(z), V((cos(a), sin(a), 0))
        hit = t.ray_cast(V((c.x, c.y, z)) + d * 0.25, -d)[0]
        return (hit - V((c.x, c.y, z))).length if hit else radius(z)
    return f


def lashing(b, rr, turns, crosses, tv, surf):
    """Rope that goes round the trunk above and below the pole and crosses over it in front."""
    c = axis(ZP)
    R = radius(ZP) + rr * 0.9
    pf = YP - RP - rr * 0.8                      # in front of the pole
    pts = []
    d = 2.05 * rr

    def back(z0, z1, s):                         # half a turn behind the trunk, from side s to the other side
        return [V((c.x + 0.0 + s * R * cos(a), c.y + R * sin(a), z0 + (z1 - z0) * a / pi)) for a in np.linspace(0.12, pi - 0.12, 7)]

    def front(z0, z1, s):                        # half a turn in front of the trunk clear of the pole
        return [V((c.x - s * R * cos(a), c.y - R * sin(a), z0 + (z1 - z0) * a / pi)) for a in np.linspace(0.12, pi - 0.12, 7)]
    zu, zl = ZP + RP + 0.017, ZP - RP - 0.006
    s = 1
    for k in range(turns):                       # above the pole
        pts += back(zu + d * (turns - 1 - k), zu + d * (turns - 1.5 - k), s) + front(zu + d * (turns - 1.5 - k), zu + d * max(0, turns - 2 - k), s)
    for k in range(crosses):                     # over the pole, alternately down to the right and down to the left
        for up in (0, 1):
            z0, z1 = (zu - 0.002, zl - d * k * 0.9) if not up else (zl - d * k * 0.9, zu - 0.002)
            pts += back(z0, z0, s)
            o = (k - (crosses - 1) / 2) * d * 1.05
            lay = 0.8 * rr * (up + 0.4 * k)
            pts += [V((c.x - s * (R * 0.96), c.y - R * 0.35, z0)), V((c.x - s * 0.036 + o, pf + 0.004 - lay * 0.5, ZP + (0.021 if not up else -0.021))), V((c.x + o, pf - lay, ZP)), V((c.x + s * 0.036 + o, pf + 0.004 - lay * 0.5, ZP - (0.021 if not up else -0.021))), V((c.x + s * R * 0.96, c.y - R * 0.35, z1))]
    for k in range(turns):                       # below it
        z = zl - d * (crosses * 0.9 + k) - 0.002
        pts += back(z, z - d * 0.5, s) + front(z - d * 0.5, z - d, s)
    line = P.smooth_line(pts, 2)
    for q in line:                               # the rope lies on the trunk wherever the pole does not hold it off
        cz = axis(q.z)
        a = V((q.x - cz.x, q.y - cz.y))
        k = 1.0 if abs(q.z - ZP) > RP + 0.004 and a.length < R * 1.12 else max(0.0, min(1.0, (a.y / R + 0.95) / 0.35))
        a = a.lerp(a.normalized() * (surf(atan2(a.y, a.x), q.z) + rr * 0.80), k)
        q.x, q.y = cz.x + a.x, cz.y + a.y
    P.rope(b, line, rr, 6, tv)


def ring_rope(b, c, r, rr, n, tv, tilt=0.0, axis_x=False, sx=1.0):
    """n turns of rope round a vertical (or, axis_x, a horizontal) piece at c."""
    pts = []
    c = V(c)
    for i in range(n * 14 + 1):
        a = 2 * pi * i / 14
        u = (i / 14 - n / 2) * rr * 2.05
        pts.append(c + (V((u, r * cos(a), r * sin(a))) if axis_x else V((r * cos(a) * sx, r * sin(a), u + tilt * r * cos(a)))))
    P.rope(b, pts, rr, 6, tv)


def build():
    M = mats()
    out = []
    # trunk: peeled, crooked, a few stubs of branches
    post = P.timber('Trunk', M['post'], AXIS, 2 * R0, 2 * R0, ch=0.007, round_=18, seg=0.09, seed=231, tv=0.5, up=V((0, 1, 0)), rough=0.021,
                    taper=lambda t: radius(t * H) / R0 * (1 + 0.055 * noise.noise(V((t * 11, 1.7, 3))) + 0.035 * noise.noise(V((t * 27, 4.7, 3)))) * (0.94 if t > 0.994 else 1.0))
    stubs = [(0.86, 2.85, .021), (1.52, 0.35, .018), (1.98, 4.4, .015)]

    def knobs(q):
        q = q.copy()
        for z, a, r in stubs:                    # the trunk swells where a branch stood
            c = axis(z)
            w = q - V((c.x + radius(z) * cos(a), c.y + radius(z) * sin(a), z))
            k = np.exp(-(w.length / 0.050) ** 2)
            q += V((cos(a), sin(a), 0)) * 0.013 * k
        if q.z > H - 0.06:                       # sawn off a little out of square
            q.z += (0.30 * (q.x - AXIS[-1].x) - 0.12 * q.y - 0.012) * (q.z - H + 0.06) / 0.06
        q.z = max(0.0, q.z)
        return q
    P.shift(post, knobs)
    out.append(P.split_uv(post, (0.78, 1.55, 2.30)))
    for i, (z, a, r) in enumerate(stubs):
        c = axis(z) + V((cos(a), sin(a), 0)) * radius(z) * 0.8
        d = V((cos(a), sin(a), 0.55)).normalized()
        ln = (0.075, 0.060, 0.050)[i]
        out.append(P.timber(f'Stub{i}', M['post'], [c, c + d * ln * 0.6, c + d * ln], 2 * r, 2 * r, ch=0.003, round_=10, seg=0.03, seed=240 + i, tv=0.6, rough=0.004, taper=lambda t: 1.25 - 0.35 * t, caps=(False, True)))
    pole = P.timber('Pole', M['arm'], [pole_pt(x) for x in np.linspace(-0.600, 0.205, 12)], 2 * RP, 2 * RP, ch=0.004, round_=12, seg=0.06, seed=232, tv=0.70, rough=0.005, taper=lambda t: 0.90 + 0.18 * t + 0.03 * sin(t * 17))
    out.append(pole)
    # the prop: a forked branch, its foot tied to the trunk, the pole lying on its fork
    zf = 2.330
    c = axis(zf)
    foot = V((c.x - radius(zf) - 0.012, c.y - 0.012, zf))
    top = pole_pt(-0.265) - V((0, 0, RP + 0.004))
    k = foot.lerp(top, 0.58) + V((0.020, -0.006, -0.012))
    out.append(P.timber('Prop', M['arm'], P.smooth_line([foot + V((0.003, 0, -0.055)), foot + V((0, 0, 0.03)), foot.lerp(k, 0.55) + V((0.012, 0, -0.004)), k, top + V((0.012, 0.010, 0.0)), top + V((-0.022, 0.016, 0.022))], 4), 0.031, 0.031, ch=0.003, round_=9, seg=0.04, seed=233, tv=0.45, up=V((0, 1, 0)), rough=0.004, taper=lambda t: 1.08 - 0.42 * t))
    e = pole_pt(-0.175) - V((0, 0, RP + 0.003))
    out.append(P.timber('PropFork', M['arm'], P.smooth_line([k + V((0.010, 0.0, -0.016)), k + V((0.007, -0.002, 0.024)), k.lerp(e, 0.6) + V((0.006, -0.004, 0)), e + V((0.0, -0.012, 0.012))], 4), 0.021, 0.021, ch=0.002, round_=8, caps=(False, True), seg=0.04, seed=234, tv=0.5, up=V((0, 1, 0)), rough=0.003, taper=lambda t: 1.0 - 0.35 * t))
    # rope
    b = P.Buf()
    rr = 0.0058
    surf = skin(post)
    lashing(b, rr, 3, 2, 0.55, surf)
    zc = 2.350
    c = axis(zc)
    rt = radius(zc)
    for i in range(4):                            # the prop's foot: turns that take in both
        z = zc - 0.020 + i * 2.05 * rr
        loop = []
        for a in np.linspace(0, 2 * pi, 22, endpoint=False):
            rs = surf(a, z) + rr * 0.80
            q = V((axis(z).x + rs * cos(a), axis(z).y + rs * sin(a), z + 0.003 * sin(a + i)))
            if q.x < c.x - rt * 0.72:            # bulge over the branch
                w = 1 - abs(q.y - (c.y - 0.012)) / 0.055
                q.x -= max(0.0, w) ** 0.7 * 0.030
            loop.append(q)
        P.rope(b, P.smooth_line(loop + [loop[0]], 2), rr, 6, 0.45 + 0.1 * i)
    p = pole_pt(XH)
    rl = 0.0050
    for dx in (-0.0062, 0.0062):                  # the loop: two strands over the pole, meeting under it
        zz = p.z - 0.150
        P.rope(b, P.smooth_line([(XH + 0.002, p.y, zz - 0.004), (XH + 0.4 * dx, p.y - 0.010, zz + 0.030), (XH + dx, p.y - RP - rl, p.z - 0.020), (XH + dx, p.y - RP * 0.72 - rl * 0.7, p.z + RP * 0.72 + rl * 0.7), (XH + dx, p.y, p.z + RP + rl),
                                    (XH + dx, p.y + RP * 0.72 + rl * 0.7, p.z + RP * 0.72 + rl * 0.7), (XH + dx, p.y + RP + rl, p.z - 0.020), (XH + 0.4 * dx, p.y + 0.010, zz + 0.030), (XH + 0.001, p.y, zz - 0.0035)], 5), rl, 6, 0.6)
    ring_rope(b, (XH, p.y, p.z - 0.088), 0.0135, rl * 0.9, 4, 0.45)             # whipped together
    P.rope(b, P.smooth_line([(XH + 0.012, p.y - 0.006, p.z - 0.100), (XH + 0.024, p.y - 0.010, p.z - 0.118), (XH + 0.026, p.y - 0.006, p.z - 0.150), (XH + 0.023, p.y - 0.004, p.z - 0.178)], 4), rl * 0.9, 6, 0.6, caps=True)
    out.append(P.outward(b.obj('Ropes', M['hemp'], 60)))
    b = P.Buf()
    zi = p.z - 0.150 - 0.004
    P.ring_eye(b, (XH, p.y, zi - 0.0035), 0.0150, 0.0032, 'x')
    lamp = P.hook(b, (XH, p.y, zi - 0.0035 - 0.0150 - 0.0032), h=0.090, r=0.0046, seed=9, face=-1)
    out.append(P.outward(b.obj('Hook', M['iron'], 45)))
    # the heap of stones: two layers
    rng = random.Random(33)
    x0 = -0.070
    low = [(-0.175, -0.060, .190, .150, .150, 62), (-0.055, -0.170, .200, .130, .165, -6), (0.090, -0.125, .150, .130, .130, 35), (0.170, 0.000, .140, .165, .150, 5), (0.095, 0.140, .175, .120, .140, -30), (-0.060, 0.175, .165, .115, .125, 8), (-0.185, 0.095, .140, .125, .140, 48)]
    top_ = [(-0.115, -0.090, .125, .095, .100, 40), (0.055, -0.085, .115, .090, .095, -25), (0.075, 0.070, .120, .100, .090, 60), (-0.105, 0.085, .105, .090, .085, 10)]
    sp = [(x + x0, y, h * 0.27, a, c_, h, deg, 900 + 13 * i, rng.uniform(.1, .9)) for i, (x, y, a, c_, h, deg) in enumerate(low)]
    sp += [(x + x0, y, 0.115, a, c_, h, deg, 990 + 13 * i, rng.uniform(.2, .9)) for i, (x, y, a, c_, h, deg) in enumerate(top_)]
    out.append(P.field_stones('FootStones', M['stone'], sp))
    out.append(P.mound('FootEarth', M['earth'], x0, 0.0, 0.215, 0.115, 8, ry=0.200))
    pl = [(x + x0, y, z, n, h, s, l) for x, y, z, n, h, s, l in tufts(rng, 0.265, 0.235, 24, (0.05, 0.14))]
    pl += [(x0 + 0.13 * cos(a), 0.12 * sin(a), 0.085, 6, 0.09, 0.010, (0.4 * cos(a), 0.4 * sin(a))) for a in (0.5, 2.6, 4.3, 5.4)]
    g = P.grass('Grass', M['blade'], pl)
    return dict(asset='GD34b_LampPost_Leaning', name_zh='路燈柱（歪）', groups={'Main': out}, detail={'Grass': [g]}, detail_group={'Grass': 'Main'}, blades=('Grass',),
                sharpen={'Main': 0.5}, ao_floor={'Main': 0.30}, ao_distance=0.35, sockets={'Socket_Lantern': tuple(lamp)}, info=dict(sockets={'Socket_Lantern': [round(c, 4) for c in lamp]}),
                boxes=[((-0.175, -0.100, 0), (0.040, 0.100, 1.0)), ((-0.080, -0.095, 1.0), (0.120, 0.095, 2.0)), ((-0.035, -0.085, 2.0), (0.130, 0.085, H)), ((x0 - 0.24, -0.21, 0), (x0 + 0.23, 0.21, 0.13))],
                origin='柱腳附近、整件左右的中間，z=0 貼地；正面 -Y，橫木伸向 -X', note='燈籠不含在內：把 LF02a 紅紙燈籠的原點放在 Socket_Lantern',
                reference='art/references/GD34/lamp-b-three-view-cand-3.png; docs/execution/2026-12-21 V2')


STANDIN = ('LF02a_Lantern_Red_v003.glb', (XH, YP, pole_pt(XH).z - 0.150 - 0.004 - 0.0035 - 0.0182 - 0.090 - 0.004))
VIEWS = {
    'front': dict(loc=(-0.1, -8.0, 1.5), look=(-0.1, 0, 1.5), lens=80, res=(1000, 1200)),
    'side': dict(sun=52, loc=(8.0, 0, 1.5), look=(0, 0, 1.5), lens=80, res=(1000, 1200)),
    'back': dict(sun=142, loc=(-0.1, 8.0, 1.5), look=(-0.1, 0, 1.5), lens=80, res=(1000, 1200)),
    'road': dict(loc=(-2.0, -3.7, 1.62), look=(-0.15, 0, 1.55), lens=35, res=(1000, 1200)),
    'arm': dict(loc=(-0.95, -1.55, 2.15), look=(-0.18, 0, 2.62), lens=45, res=(1500, 1000)),
    'lash': dict(loc=(-0.20, -0.85, 2.55), look=(0.03, 0, 2.66), lens=60, res=(1500, 1000)),
    'hook': dict(loc=(-0.78, -0.75, 2.42), look=(XH, YP, 2.66), lens=60, res=(1500, 1000)),
    'foot': dict(loc=(-0.85, -1.15, 0.95), look=(-0.07, 0, 0.16), lens=45, res=(1500, 1000)),
    'V2': dict(warm=True, loc=(-1.5, -7.0, 1.6), look=(-0.15, 0, 1.6), lens=70, res=(1200, 1200)),
}
