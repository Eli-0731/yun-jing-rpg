"""GD23 terrace farmhouse (C, 12/21 A2 pack): rammed-earth walls on a field-stone foot, a hipped roof of rice straw, one door, one barred
window, a porch under the front eave with a row of three bamboo drying racks, and a flat stone at the right front corner for the water vat
(the vat itself is one of the QN jars, hung on Socket_WaterVat).

Reference: art/references/GD23 (three-view 3, details 2); outline, window, door and racks after F1 of docs/execution/2026-12-21, the
materials after the pack's text (rammed earth + thatch; F1 paints tiles).

Everything on the roof hangs on one surface, under(x, y): the four slopes blended softly at the hips, so rows of straw run round the
corners. The straw is ~2500 separate bundles that share 36 baked ones, chosen by where they lie (sun-bleached, newer, mossy, wet eave).
"""
from math import sin, cos, pi, sqrt, exp
import os
import random
import bpy
import bmesh
import numpy as np
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree
import gd_mats as G
import gd_parts as P
from gd22 import timber, tube

V = Vector
# ------------------------------------------------------------------ measures (metres; front is -Y)
WX, WY0, WY1 = 3.30, -1.00, 2.20                       # outer faces of the walls
FOOT = 0.34                                            # top of the stone foot, bottom of the earth
EX, EY = 3.78, 2.27                                    # eave line (the straw hangs over it a little)
YR, HR = 0.15, 1.40                                    # ridge: where, half its length
Z0, RISE, TH = 2.25, 1.76, 0.20                        # underside of the straw at the eave, rise to the ridge, thickness of the straw
KH = 0.22                                              # softness of the hips
DOOR = (0.90, 1.90, 0.20, 2.10)                        # x0, x1, z0, z1 of the hole in the wall
WIN = (-1.66, -0.98, 1.16, 1.84)
PY, PXS = -2.12, (-3.20, 0.10, 3.20)                   # porch posts
VAT = (3.57, -1.60)
RACKS = ((-2.60, 0.012), (-1.47, -0.018), (-0.34, 0.010))   # middle, turn


def smin(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k / 4


def sval(x, y):
    """0 at the eave .. 1 at the ridge"""
    a = smin((y + EY) / (YR + EY), (EY - y) / (EY - YR), 0.10)
    return smin(a, smin((EX - x) / (EX - HR), (EX + x) / (EX - HR), 0.05), KH)


def prof(s):
    return 0.93 * s + 0.07 * s * s if s > 0 else 0.93 * s


def under(x, y):
    return Z0 + RISE * prof(sval(x, y)) + 0.012 * noise.noise(V((x * 0.7, y * 0.7, 3.1)))


def top(x, y):
    """Upper side of the straw: settled unevenly, thinner near the eave."""
    s = sval(x, y)
    return under(x, y) + TH * (0.86 + 0.14 * min(1, max(0, s * 4))) + 0.034 * noise.noise(V((x * 0.75, y * 0.75, 8.3))) + 0.018 * noise.noise(V((x * 2.3, y * 2.3, 1.7)))


def grad(f, x, y, e=0.02):
    return V(((f(x + e, y) - f(x - e, y)) / (2 * e), (f(x, y + e) - f(x, y - e)) / (2 * e)))


def contour(s, step=None, n=None, start=0.0):
    """Points along the roof's level line s, counter-clockwise seen from above, `step` apart or n of them: (x, y)."""
    hx, y0, y1 = EX - s * (EX - HR), -EY + s * (YR + EY), EY - s * (EY - YR)
    c = [V((-hx, y0)), V((hx, y0)), V((hx, y1)), V((-hx, y1))]
    L = [(c[(i + 1) % 4] - c[i]).length for i in range(4)]
    n = n or max(4, round(sum(L) / step))
    out = []
    for k in range(n):
        d = ((k + start) / n * sum(L)) % sum(L)
        i = 0
        while d > L[i]:
            d -= L[i]; i += 1
        p = c[i].lerp(c[(i + 1) % 4], d / max(L[i], 1e-6))
        for _ in range(5):
            g = grad(sval, *p)
            if g.length < 0.02:
                break
            p = p + g * (s - sval(*p)) / g.length_squared
        out.append(p)
    return out


def face_line(f, s, step=0.35, over=0.0, up=0.0, fn=top):
    """A straight pole's line on roof face f (0 front, 1 right, 2 back, 3 left) at height s, running `over` past both hips."""
    if f % 2 == 0:
        y = -EY + s * (YR + EY) if f == 0 else EY - s * (EY - YR)
        a0, a1 = -(EX - s * (EX - HR)) - over, EX - s * (EX - HR) + over
        at = lambda a: (a, y)
    else:
        x = (EX - s * (EX - HR)) * (1 if f == 1 else -1)
        a0, a1 = -EY + s * (YR + EY) - over, EY - s * (EY - YR) + over
        at = lambda a: (x, a)
    n = max(2, round((a1 - a0) / step))
    mid = fn(*at((a0 + a1) / 2))
    out = []
    for k in range(n + 1):
        a = a0 + (a1 - a0) * k / n
        q = min(max(a, a0 + max(over, 0) + 0.30), a1 - max(over, 0) - 0.30)            # past the hips it goes straight on
        out.append(V((*at(a), 0.45 * mid + 0.55 * fn(*at(q)) + up)))
    return out


# ------------------------------------------------------------------ rammed earth
R = 0.09                                                # rounding of the corners
_seg = [(V((-WX + R, WY0)), V((1, 0)), 2 * WX - 2 * R), (V((WX, WY0 + R)), V((0, 1)), WY1 - WY0 - 2 * R),
        (V((WX - R, WY1)), V((-1, 0)), 2 * WX - 2 * R), (V((-WX, WY1 - R)), V((0, -1)), WY1 - WY0 - 2 * R)]
ARC = pi / 2 * R
PER = sum(s[2] for s in _seg) + 4 * ARC


def plan(u):
    """Point and outward normal at u metres round the walls (0 = the front's left end, just after its corner)."""
    u %= PER
    for p, d, L in _seg:
        n = V((d.y, -d.x))
        if u <= L:
            return p + d * u, n
        u -= L
        if u <= ARC:
            a = u / R
            w = n * cos(a) + d * sin(a)
            return p + d * L - n * R + w * R, w
        u -= ARC
    return _seg[0][0].copy(), V((0, -1))


def ux(x):
    return x + WX - R


def joint_z(u, k):
    a = u * 2 * pi / PER
    return FOOT + G.LIFT_H * k + (0.022 * noise.noise(V((cos(a) * 3.0, sin(a) * 3.0, k * 3.17))) if k > 0 else 0)


def crack_x(z):
    return -2.33 + 0.10 * sin(z * 2.6) + 0.05 * noise.noise(V((z * 3, 1, 1)))


# tongues of old lime wash hanging from the eave where no porch keeps the rain off: middle along the wall, half width, how far down, how whole
TONGUES = dict(back=((2.35, 0.75, 0.80, 0.66), (0.95, 0.45, 0.52, 0.60), (-0.45, 0.95, 1.00, 0.68), (-2.45, 0.60, 0.66, 0.62)),
               right=((-0.25, 0.60, 0.78, 0.66), (1.15, 0.60, 1.08, 0.67)), left=((0.25, 0.75, 0.98, 0.67), (1.60, 0.45, 0.62, 0.60)))


def lime(x, y, z, u):
    """How much of the old wash is left: under the porch roof, a tongue right of the door, some tongues below the other eaves."""
    if y < WY0 + 0.15:
        k = 0.60 * min(1, max(0, (z - 1.90) / 0.40))
        for cx, cz, r, a in ((2.45, 1.75, 0.80, 0.68), (2.75, 1.10, 0.55, 0.50), (-2.1, 2.05, 0.70, 0.60), (0.35, 1.95, 0.75, 0.60), (-3.0, 1.55, 0.55, 0.52), (-0.60, 1.25, 0.50, 0.45)):
            k = max(k, a * max(0.0, 1 - (sqrt(((x - cx) / 0.8) ** 2 + (z - cz) ** 2) / r) ** 2) ** 0.5)
        return k
    d = under(x, y) - z
    k = 0.66 * min(1, max(0, 1 - d / 0.62))
    side, q = ('back', x) if y > WY1 - 0.15 else ('right' if x > 0 else 'left', y)
    for c, w, deep, a in TONGUES[side]:
        k = max(k, a * max(0.0, 1 - ((q - c) / w) ** 2 - (max(0.0, d) / deep) ** 2) ** 0.5)
    return k + 0.10 * noise.noise(V((u * 1.1, z * 0.6, 2)))


def wall_part(name, mat, u0, u1, step, holes=(), pieces=1, dark=2.36, arc=3):
    """The outer skin of the earth walls from u0 to u1 (metres round the house)."""
    marks = [u0, u1]
    d = 0.0
    for _, _, L in _seg + _seg[:1]:
        marks += [d, d + L] + [d + L + ARC * k / arc for k in range(1, arc)]
        d += L + ARC
    marks += [-ARC * k / arc for k in range(1, arc + 1)] + [ux(q) for h in holes for q in h[:2]]
    marks = sorted({round(m, 5) for m in marks if u0 <= m <= u1})
    us = []
    for a, c in zip(marks, marks[1:]):
        n = max(1, round((c - a) / step))
        us += [a + (c - a) * k / n for k in range(n)]
    us.append(u1)
    fr = (0.0, 0.045, 0.16, 0.36, 0.58, 0.79, 0.955)
    nl = 9
    zf = [(-1, 0.86)] + [(k, f) for k in range(nl) for f in fr]
    b = P.Buf()
    grid = []
    for u in us:
        p, n = plan(u)
        zt = under(*p) + 0.03
        col = []
        zs = [joint_z(u, k) + f * (joint_z(u, k + 1) - joint_z(u, k)) for k, f in zf]
        for h in holes:                                     # the rows next to a hole's sill and lintel run along them
            if ux(h[0]) - 0.02 <= u <= ux(h[1]) + 0.02:
                for zz in h[2:]:
                    if zz > FOOT:
                        i = min(range(len(zs)), key=lambda i: abs(zs[i] - zz))
                        zs[i] = zz
        side = min([min(abs(u - ux(h[0])), abs(u - ux(h[1]))) for h in holes] or [9])
        an = u * 2 * pi / PER
        nx, ny = cos(an) * PER / (2 * pi), sin(an) * PER / (2 * pi)
        corner = min(abs(n.x), abs(n.y)) > 0.05
        front = p.y < WY0 + 0.15
        for z in zs:
            z = min(z, zt)
            k = max(0, min(nl - 1, int((z - FOOT) / G.LIFT_H + 1e-6)))
            while k > 0 and z < joint_z(u, k) - 1e-6:
                k -= 1
            while k < nl - 1 and z >= joint_z(u, k + 1) - 1e-6:
                k += 1
            f = (z - joint_z(u, k)) / (joint_z(u, k + 1) - joint_z(u, k))
            blk = int((u % PER / G.BLOCK + k * 0.381) // 1)
            out = 0.011 * noise.noise(V((blk * 7.7, k * 5.3, 1.1)))                       # every tamping sits a little in or out
            out += 0.007 * min(1, f / 0.8) - 0.010 * exp(-f / 0.07) * (0.6 + noise.noise(V((nx * 1.1, ny * 1.1, k * 2.3))))    # and has crumbled back over the joint below
            out += 0.016 * noise.noise(V((nx * 1.3, ny * 1.3, z * 1.5))) + 0.008 * noise.noise(V((nx * 5, ny * 5, z * 6))) + 0.004 * noise.noise(V((nx * 13, ny * 13, z * 15)))
            out -= 0.026 * max(0.0, 1 - max(0.0, z - FOOT) / 0.30) ** 1.5 * (0.6 + noise.noise(V((nx * 2.0, ny * 2.0, 5))))   # washed out over the stones
            out -= 0.022 * max(0.0, z - FOOT) / 2.5                                        # batter
            if corner:                                                                      # knocked corners
                out -= 0.014 * (0.7 + noise.noise(V((u % PER * 0.2, z * 4.5, 9))) + 0.6 * noise.noise(V((u % PER * 3, z * 11, 4))))
            if side < 0.14:
                out *= 0.35 + 0.65 * side / 0.14
            q = V((p.x, p.y, z)) + V((n.x, n.y, 0)) * out
            shel = 1.0 if front else 0.65 * min(1, max(0, 1 - (zt - z) / 0.9))
            dx = p.x - crack_x(z)
            cut = dx + (0.30 if dx > 0 else -0.30) * max(0, (0.78 - z) * 2, (z - 2.25) * 2) if front else 9.0
            col.append(b.vert(q, lime(q.x, q.y, z, u), shel, k + f, cut=cut))
        grid.append(col)
    for i in range(len(us) - 1):
        um = (us[i] + us[i + 1]) / 2
        for j in range(len(zf) - 1):
            ids = (grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])
            z = [b.v[k][2] for k in ids]
            if any(ux(h[0]) < um < ux(h[1]) and h[2] - 0.011 < sum(z) / 4 < h[3] for h in holes) or max(z) - min(z) < 1e-4:
                continue
            uu = (us[i], us[i + 1], us[i + 1], us[i])
            pc = min(pieces - 1, int((um - u0) / (u1 - u0) * pieces))
            hi = sum(z) / 4 > dark
            b.face(ids, [(q + (PER if um < 0 else 0), w) for q, w in zip(uu, z)], buv=[(q + 4 * pc, w + (6 if hi else 0)) for q, w in zip(uu, z)], small=0.45 if hi else 1.0)
    zz_at = lambda x, z: min(grid[min(range(len(us)), key=lambda i: abs(us[i] - ux(x)))], key=lambda v: abs(b.v[v][2] - z))
    for h in holes:                                         # the sides of the holes
        for s, x in ((1, h[0]), (-1, h[1])):
            zb = max(h[2], 0.30)
            zz = [zb + (h[3] - zb) * k / 9 for k in range(10)]
            y0 = [b.v[zz_at(x, z)][1] for z in zz]
            r = [[b.vert((x, y, z), 0.2, 1.0, (z - FOOT) / G.LIFT_H, cut=9.0) for y in (y0[k], WY0 + 0.16)] for k, z in enumerate(zz)]
            for k in range(9):
                f = (r[k][0], r[k][1], r[k + 1][1], r[k + 1][0])
                g = [(ux(x) + dy, z) for dy, z in ((0, zz[k]), (.16, zz[k]), (.16, zz[k + 1]), (0, zz[k + 1]))]
                w = [(q + 60 * (s + 2), z) for q, z in g]
                b.face(f if s > 0 else f[::-1], g if s > 0 else g[::-1], buv=w if s > 0 else w[::-1])
        for s, z in ((1, h[2]), (-1, h[3])):
            if z < FOOT:
                continue
            n = 6
            r = [[b.vert((h[0] + (h[1] - h[0]) * k / n, y, z), 0.1, 1.0, (z - FOOT) / G.LIFT_H, cut=9.0) for y in (WY0 - 0.003, WY0 + 0.16)] for k in range(n + 1)]
            for k in range(n):
                f = (r[k][0], r[k + 1][0], r[k + 1][1], r[k][1])
                a, c = (h[1] - h[0]) * k / n, (h[1] - h[0]) * (k + 1) / n
                g = [(ux(h[0]) + a, z), (ux(h[0]) + c, z), (ux(h[0]) + c, z + .16), (ux(h[0]) + a, z + .16)]
                w = [(q + 300 * (s + 2), v) for q, v in g]
                b.face(f if s > 0 else f[::-1], g if s > 0 else g[::-1], buv=w if s > 0 else w[::-1])
    return b.obj(name, mat, 50)


def build_walls(M):
    e = R + 0.16                                             # the seams between the sheets lie on the flat of the side walls
    a = -ARC - e
    c = _seg[0][2] + ARC + e
    d = _seg[0][2] + ARC + _seg[1][2] - e
    f = d + e + ARC + _seg[2][2] + ARC + e
    part = lambda n, u0, u1, k: wall_part(n, M['wall'], u0, u1, 0.115, (), pieces=k, dark=9)
    return wall_part('WallFront', M['wall'], a, c, 0.085, (DOOR, WIN), pieces=3), [part('WallRight', c, d, 3), part('WallLeft', f, PER + a, 3)], [part('WallBack', d, f, 4)]


# ------------------------------------------------------------------ stones and ground
def disc_stone(b, x, y, r, h, seed, seg=26):
    prev = None
    for q, dz in ((0.0, 0.0), (0.45, 0.002), (0.80, -0.002), (0.93, -0.008), (0.985, -0.022), (1.0, -0.05), (0.995, -h)):
        ring = []
        for k in range(seg if q else 1):
            a = 2 * pi * k / seg
            e = r * (1 + 0.045 * noise.noise(V((cos(a) * 1.5, sin(a) * 1.5, seed))) + 0.018 * noise.noise(V((cos(a) * 5, sin(a) * 5, seed))))
            p = (x + q * e * cos(a), y + q * e * sin(a))
            z = h + dz + (0.010 * noise.noise(V((p[0] * 5, p[1] * 5, seed))) + 0.004 * noise.noise(V((p[0] * 15, p[1] * 15, seed))) if dz > -h else 0)
            ring.append(b.vert((*p, max(0.0, z)), 0.55, 0.0))
        if prev:
            for k in range(seg):
                k2 = (k + 1) % seg
                b.face((prev[0], ring[k], ring[k2]) if len(prev) == 1 else (prev[k], ring[k], ring[k2], prev[k2]))
        prev = ring


def build_stones(M):
    rng = random.Random(231)
    sp = []
    sides = [(V((-WX, WY0)), V((1, 0)), 2 * WX), (V((WX, WY0)), V((0, 1)), WY1 - WY0), (V((WX, WY1)), V((-1, 0)), 2 * WX), (V((-WX, WY1)), V((0, -1)), WY1 - WY0)]
    k = 0
    for i, (p, d, L) in enumerate(sides):
        n = V((d.y, -d.x))
        deg = np.degrees(np.arctan2(d.y, d.x))
        for row, (zc, hh, w0, w1) in enumerate(((0.085, 0.235, 0.24, 0.44), (0.262, 0.185, 0.17, 0.36))):
            a = -0.03 + 0.06 * row
            while a < L - 0.05:
                w = min(rng.uniform(w0, w1), L + 0.03 - a)
                if L - (a + w) < 0.12:
                    w = L + 0.03 - a
                c = p + d * (a + w / 2) - n * rng.uniform(0.045, 0.070)
                a += w * 0.965
                k += 1
                if i == 0 and DOOR[0] - 0.02 < c.x < DOOR[1] + 0.02 and row == 1:
                    continue
                h = hh * rng.uniform(0.88, 1.10)
                sp.append((c.x, c.y, zc + rng.uniform(-.010, .012), w * 1.03, rng.uniform(0.22, 0.26), h, deg + rng.uniform(-5, 5), 2300 + k, rng.uniform(.15, .85)))
    foot = P.field_stones('FootStones', M['stone'], sp, n=4)
    bm = bmesh.new(); bm.from_mesh(foot.data)                  # what nobody can see: the back of every stone, in the wall
    hid = lambda c: abs(c.x) < WX - 0.055 and WY0 + 0.055 < c.y < WY1 - 0.055
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if hid(f.calc_center_median())], context='FACES')
    bm.to_mesh(foot.data); bm.free()
    b = P.Buf()                                                # the earth between them
    for p, d, L in sides:
        n = V((d.y, -d.x))
        m = round(L / 0.3)
        r = [[b.vert((*(p + d * L * j / m - n * (0.0 if z < 0.2 else 0.012)), z)) for z in (0.0, 0.19, 0.345)] for j in range(m + 1)]
        for j in range(m):
            for q in range(2):
                b.face((r[j][q], r[j + 1][q], r[j + 1][q + 1], r[j][q + 1]))
    core = b.obj('FootEarth', M['earth'], 0)
    sp = [(x, PY + 0.01 * i, 0.0, 0.40, 0.37 + 0.02 * i, 0.27, 4 - 5 * i, 2500 + i, 0.4 + 0.2 * i) for i, x in enumerate(PXS)]
    pads = P.field_stones('Pads', M['pad'], sp + [(1.40, -1.29, 0.0, 0.92, 0.42, 0.37, 1.5, 2510, 0.62)], n=8)
    b = P.Buf()
    disc_stone(b, *VAT, 0.385, 0.13, 7)
    vat = b.obj('VatStone', M['pad'], 40)
    b = P.Buf()                                                # the trodden floor of the porch
    nx, ny = 44, 12
    r = []
    for i in range(nx + 1):
        row = []
        for j in range(ny + 1):
            x, y = -3.62 + 7.24 * i / nx, WY0 + 0.05 - 1.50 * j / ny
            x += 0.05 * noise.noise(V((y * 3, i > nx / 2, 2))) * (abs(i / nx - .5) * 2) ** 6
            x *= 1 - 0.05 * (j / ny) ** 5
            y -= (0.09 * noise.noise(V((x * 1.3, 4, 1))) + 0.05 * noise.noise(V((x * 4.1, 7, 1)))) * (j / ny) ** 3
            e = max(0.0, min(3.62 - abs(x), y + 2.47))
            z = 0.052 * min(1, e / 0.20) ** 0.7 + 0.010 * noise.noise(V((x * 2, y * 2, 1))) * min(1, e / 0.2)
            wr = exp(-((x - 1.4) / 0.55) ** 2) * 0.9 + 0.4 * exp(-((y + 1.95) / 0.3) ** 2)
            row.append(b.vert((x, y, max(0.0, z) if 0 < i < nx and j < ny else 0.0), 0.5, min(1, wr), e))
        r.append(row)
    for i in range(nx):
        for j in range(ny):
            f = (r[i][j], r[i][j + 1], r[i + 1][j + 1], r[i + 1][j])
            b.face(f, buv=[(b.v[q][0] - 3.7 * (i // 15), b.v[q][1] + 3 * (i // 15)) for q in f], small=0.7)
    floor = b.obj('Floor', M['floor'], 0)
    return [foot, core, pads, vat, floor]


# ------------------------------------------------------------------ timber
RR, BR = 0.043, 0.0165                                 # rafters, bamboo laths


def raf_z(x, y):
    g = grad(under, x, y)
    return under(x, y) - (2 * BR + RR) * sqrt(1 + g.length_squared) - 0.004


def log(name, mat, pts, d, seed, sides=12, seg=0.30, **k):
    return timber(name, mat, pts, d, d, ch=0.004, round_=sides, seg=seg, seed=seed, rough=k.pop('rough', 0.007), **k)


def build_timber(M):
    out = []
    for i, x in enumerate(PXS):
        lean = 0.012 * (i - 1)
        out.append(log(f'Post{i}', M['post'], [(x + lean, PY, 0.105), (x + 0.010, PY + 0.008, 1.1), (x, PY, 2.17)], 0.152, 600 + i, 14, 0.18, up=V((0, -1, 0)), tv=(0.45, 0.6, 0.35)[i], taper=lambda t: 1.05 - 0.10 * t, rough=0.010))
        P.split_uv(out[-1], (1.12,))
    bz = raf_z(0, PY) - RR - 0.080 + 0.012
    o = log('EaveBeam', M['beam'], [(-3.60, PY, bz + 0.012), (-1.6, PY + 0.012, bz), (0.1, PY, bz - 0.010), (1.8, PY - 0.010, bz), (3.60, PY, bz + 0.010)], 0.162, 610, 14, 0.24, tv=0.5, rough=0.010)
    out.append(P.split_uv(o, (-1.8, 0.0, 1.8), 0))
    for i, x in enumerate(PXS):
        out.append(log(f'Tie{i}', M['beam'], [(x, PY - 0.17, bz + 0.004), (x + 0.004, -1.6, bz + 0.01), (x, WY0 + 0.10, bz + 0.012)], 0.128, 620 + i, 12, 0.22, tv=0.6, rough=0.008))
    raf = []
    for i in range(10):
        x = -3.05 + 6.10 * i / 9
        pts = [(x + 0.012 * sin(i * 2.7 + y), y, raf_z(x, y)) for y in (-2.25, -2.12, -1.8, -1.4, WY0 + 0.06)]
        raf.append(log(f'Rafter{i}', M['raf'], pts, 2 * RR, 640 + i, 9, 0.5, tv=(0.4, 0.7, 0.25, 0.55, 0.8)[i % 5], taper=lambda t: 0.94 + 0.10 * t, rough=0.005))
        P.copy_of(raf[-1], raf[i % 5])
    for i, s in enumerate((-1, 1)):                              # the hips
        pts = [(s * (3.20 + 0.50 * t), WY0 + 0.05 - 1.25 * t, raf_z(s * (3.20 + 0.50 * t), WY0 + 0.05 - 1.25 * t) - 0.006) for t in (0, .3, .6, .85, 1)]
        raf.append(log(f'Hip{i}', M['raf'], pts, 2 * RR + 0.012, 660 + i, 9, 0.5, tv=0.5, rough=0.005))
    short = []
    for f, vals in ((1, (-0.55, 0.05, 0.65, 1.25, 1.85)), (3, (-0.55, 0.05, 0.65, 1.25, 1.85)), (2, tuple(-2.9 + 5.8 * k / 8 for k in range(9)))):
        for a in vals:
            if f == 2:
                pts = [(a, y, raf_z(a, y)) for y in (WY1 - 0.06, WY1 + 0.03, 2.25)]
            else:
                s = 1 if f == 1 else -1
                pts = [(s * x, a, raf_z(s * x, a)) for x in (WX - 0.06, WX + 0.18, 3.74)]
            i = len(short)
            short.append(log(f'Short{i}', M['raf'], pts, 2 * RR, 670 + i, 9, 0.5, tv=(0.35, 0.65, 0.5)[i % 3], caps=(False, True), rough=0.005))
            P.copy_of(short[-1], next(o for o in short if len(o.data.loops) == len(short[-1].data.loops)))
    return out + raf + short


def build_door(M):
    x0, x1, z0, z1 = DOOR
    xm = (x0 + x1) / 2
    m, out = M['door'], []
    y = WY0 + 0.035                                             # front of the frame
    fw = V((0, -1, 0))

    def box(n, a, c, w, h, seed, tv, **k):
        return timber(n, m, [a, c], w, h, ch=k.pop('ch', 0.007), seg=k.pop('seg', 0.22), seed=seed, tv=tv, rough=k.pop('rough', 0.004), **k)
    out.append(box('Sill', (x0 - 0.02, y + 0.045, z0 + 0.045), (x1 + 0.02, y + 0.045, z0 + 0.045), 0.17, 0.10, 700, 0.6, wear=lambda q: max(0, 1 - abs(q.x - xm) / 0.42) * (q.z > z0 + 0.06)))
    out.append(P.split_uv(box('Lintel', (x0 - 0.17, WY0 + 0.052, z1 - 0.005), (x1 + 0.17, WY0 + 0.052, z1 + 0.004), 0.17, 0.135, 701, 0.45, rough=0.007, ch=0.012), (xm,), 0))
    for i, x in enumerate((x0 + 0.045, x1 - 0.045)):
        out.append(P.split_uv(box(f'Jamb{i}', (x, y + 0.05, z0 + 0.08), (x, y + 0.05, z1 - 0.05), 0.092, 0.11, 702 + i, 0.5, up=fw), (1.1,)))
    a, c = x0 + 0.093, x1 - 0.093
    zb, zt = z0 + 0.105, z1 - 0.078
    n = 6
    w = (c - a) / n
    for i in range(n):                                          # two leaves of three boards each
        xl, xr = a + w * i + (0.0037 if i == 3 else 0.0012), a + w * (i + 1) - (0.0037 if i == 2 else 0.0012)
        dy = (0.000, 0.004, 0.001, 0.005, 0.000, 0.003)[i] + (0.006 if i > 2 else 0)
        low = (0.004, 0.012, 0.0, 0.006, 0.016, 0.002)[i]
        o = box(f'Board{i}', ((xl + xr) / 2, y + 0.075 + dy, zb + low), ((xl + xr) / 2, y + 0.075 + dy, zt), xr - xl, 0.026, 710 + i, (0.35, 0.6, 0.5, 0.7, 0.4, 0.55)[i], up=fw, ch=0.0035, rough=0.0025,
                wear=lambda q: 0.55 * exp(-((q.z - 1.18) / 0.22) ** 2) * exp(-((q.x - xm) / 0.13) ** 2))
        out.append(P.unseen(P.split_uv(o, (1.1,)), lambda p: p.normal.y > 0.5))
    yy = y + 0.075 - 0.013
    out.append(box('Bolt', (xm - 0.155, yy - 0.024, 1.20), (xm + 0.150, yy - 0.024, 1.203), 0.026, 0.034, 730, 0.75, seg=0.08, ch=0.005, wear=lambda q: 0.7))
    for i, x in enumerate((xm - 0.085, xm + 0.085)):
        out.append(box(f'Staple{i}', (x, yy - 0.022, 1.155), (x, yy - 0.022, 1.248), 0.030, 0.048, 731 + i, 0.55, seg=0.05, ch=0.005, up=fw))
    # window
    x0, x1, z0, z1 = WIN
    out.append(box('WLintel', (x0 - 0.13, WY0 + 0.045, z1 + 0.002), (x1 + 0.13, WY0 + 0.045, z1 - 0.004), 0.15, 0.092, 740, 0.45, rough=0.006, ch=0.010))
    out.append(box('WSill', (x0 - 0.05, WY0 + 0.030, z0 + 0.018), (x1 + 0.05, WY0 + 0.030, z0 + 0.020), 0.16, 0.072, 741, 0.6, rough=0.005, ch=0.010))
    for i, x in enumerate((x0 + 0.032, x1 - 0.032)):
        out.append(box(f'WJamb{i}', (x, y + 0.042, z0 + 0.045), (x, y + 0.042, z1 - 0.040), 0.066, 0.085, 742 + i, 0.5, up=fw))
    for i in range(5):
        x = x0 + 0.066 + (x1 - x0 - 0.132) * (i + 1) / 6
        out.append(box(f'WBar{i}', (x, y + 0.034, z0 + 0.045), (x + 0.002 * sin(i * 3), y + 0.034, z1 - 0.040), 0.030, 0.030, 750 + i, (0.4, 0.7, 0.5, 0.35, 0.6)[i], up=fw, ch=0.005, rough=0.003))
    for i in range(2):                                          # the shutter, closed behind the bars
        w = (x1 - x0 - 0.13) / 2
        x = x0 + 0.065 + w * (i + .5)
        o = timber(f'Shutter{i}', M['shut'], [(x, y + 0.105, z0 + 0.05), (x, y + 0.105, z1 - 0.04)], w - 0.004, 0.022, ch=0.003, seg=0.3, seed=760 + i, tv=0.4, up=fw, rough=0.002)
        out.append(P.unseen(o, lambda p: p.normal.y > 0.5))
    b = P.Buf()                                                 # there is no room inside: dark boards close the chinks of door and shutter
    for (x0, x1, z0, z1), yb in ((DOOR, y + 0.100), (WIN, y + 0.110)):
        q = [(x0 - .03, z0 - .01), (x1 + .03, z0 - .01), (x1 + .03, z1 + .03), (x0 - .03, z1 + .03)]
        b.face([b.vert((x, yb, z), 0.2) for x, z in q], [(z, x) for x, z in q], buv=q, small=0.12)
    return out + [b.obj('Backing', M['shut'], 0)]


# ------------------------------------------------------------------ bamboo and rope: units that repeat
def share(o, loops, units, per, seed):
    """The object is one unit (`loops` face corners) over and over. Of every kind of unit only a few are baked, picked from all over the
    house; the others use one of the same kind."""
    rng = random.Random(seed)
    tot = len(o.data.loops) // loops
    assert tot * loops == len(o.data.loops), (o.name, len(o.data.loops), loops)
    pick, mast = [0] * tot, set()
    for k, ids in units.items():
        m = rng.sample(ids, min(per[k], len(ids)))
        mast |= set(m)
        for i in ids:
            pick[i] = i if i in m else rng.choice(m)
    o['uv_unit'], o['uv_pick'] = loops, pick
    ls = np.array([p.loop_start for p in o.data.polygons]) // loops
    o.data.attributes.new('master', 'FLOAT', 'FACE').data.foreach_set('value', np.isin(ls, list(mast)).astype(np.float32))
    return o


class Bamboo:
    """All whole poles of the house in one mesh. One unit = one internode with the node at its far end (N sides x 3 rings)."""
    N = 7

    def __init__(self):
        self.b, self.kind, self.caps = P.Buf(), [], P.Buf()

    def pole(self, pts, r, seed, kind, tv=0.5, node=0.30, ends=True, up=V((0, 0, 1)), taper=0.12):
        rng = random.Random(seed)
        pts = [V(p) for p in pts]
        L = [0.0]
        for p, q in zip(pts, pts[1:]):
            L.append(L[-1] + (q - p).length)
        N = self.N

        def at(l):
            i = next((k for k in range(1, len(L)) if L[k] >= l), len(L) - 1)
            return pts[i - 1].lerp(pts[i], (l - L[i - 1]) / max(1e-6, L[i] - L[i - 1]))
        n = max(1, round(L[-1] / node))
        cut = [0.0] + [L[-1] * (k + rng.uniform(-.14, .14)) / n for k in range(1, n)] + [L[-1]]
        u0, v0 = rng.uniform(0, 3), rng.uniform(0, 1)
        first = last = None
        for a, c in zip(cut, cut[1:]):
            rings = []
            tvu = min(1, max(0, tv + rng.uniform(-.13, .13)))
            for l, k, nd in ((a, 1.075 if a > 0 else 1.0, 1.0 if a > 0 else 0.3), (a + 0.018, 0.965, 0.10), (c - 0.016, 0.985, 0.35), (c, 1.075 if c < L[-1] else 1.0, 1.0 if c < L[-1] else 0.3)):
                p, t = at(l), (at(min(L[-1], l + 0.03)) - at(max(0, l - 0.03))).normalized()
                s = t.cross(up)
                s = s.normalized() if s.length > 1e-3 else V((1, 0, 0))
                w = s.cross(t).normalized()
                rr = r * k * (1 + taper * (0.5 - l / L[-1]))
                rings.append((l, [self.b.vert(p + (w * cos(e) + s * sin(e)) * rr, tvu, cut=nd) for e in (2 * pi * (j + 0.5) / N for j in range(N))]))
            for (l0, r0), (l1, r1) in zip(rings, rings[1:]):
                for j in range(N):
                    j2 = (j + 1) % N
                    v, v1 = j / N * 2 * pi * r, (j + 1) / N * 2 * pi * r
                    self.b.face((r0[j], r0[j2], r1[j2], r1[j]), [(u0 + l0, v0 + v), (u0 + l0, v0 + v1), (u0 + l1, v0 + v1), (u0 + l1, v0 + v)],
                                buv=[(l0 - a, v), (l0 - a, v1), (l1 - a, v1), (l1 - a, v)])
            self.kind.append(kind)
            first = first or rings[0][1]
            last = rings[-1][1]
        if ends:
            uv = [(cos(2 * pi * j / N), sin(2 * pi * j / N)) for j in range(N)]
            for ring, sg in ((first, 1), (last, -1)):           # cut ends: a rim and the dark hollow
                P0 = [V(self.b.v[i]) for i in ring]
                c = sum(P0, V()) / N
                t = (at(0.05) - at(0)).normalized() if sg > 0 else (at(L[-1] - 0.05) - at(L[-1])).normalized()
                A = [self.caps.vert(p, tv, cut=0.0) for p in P0]
                B_ = [self.caps.vert(c + (p - c) * 0.66, tv, cut=0.6) for p in P0]
                C_ = self.caps.vert(c + t * 0.012, tv, cut=1.0)
                for j in range(N):
                    j2 = (j + 1) % N
                    g = [V(uv[j]) * r, V(uv[j2]) * r, V(uv[j2]) * r * .66, V(uv[j]) * r * .66]
                    for f, q in (((A[j], A[j2], B_[j2], B_[j]), g), ((B_[j], B_[j2], C_), [g[3], g[2], V((0, 0))])):
                        f, q = (f[::-1], q[::-1]) if sg > 0 else (f, q)
                        self.caps.face(f, None, buv=[tuple(x) for x in q], smooth=False)
        return at, L[-1]

    def objs(self, mat, per=dict(sun=22, porch=10, rack=10)):
        o = self.b.obj('Culms', mat, 0)
        units = {}
        for i, k in enumerate(self.kind):
            units.setdefault(k, []).append(i)
        share(o, 3 * self.N * 4, units, per, 5)
        c = self.caps.obj('CulmEnds', mat, 30)
        share(c, self.N * 7, {'a': list(range(len(c.data.loops) // (self.N * 7)))}, dict(a=6), 6)
        return [o, c]


LASH = 6 * 8 * 4 + 2 * 3 * 3 * 4                      # face corners of one lashing


def lashing(b, c, axis, r, seed, tail=(0, 0, -1), wraps=3, w=0.0085):
    """Straw rope wound round a pole at c, its two ends hanging."""
    rng = random.Random(seed)
    c, t = V(c), V(axis).normalized()
    a = t.orthogonal().normalized()
    e = t.cross(a)
    pr = [(-wraps / 2 * w, 0.0)] + [q for k in range(wraps) for q in (((k - wraps / 2 + 0.5) * w, 0.0072), ((k - wraps / 2 + 1) * w, 0.0022 if k < wraps - 1 else 0.0))]
    N, prev, v = 8, None, 0.0
    tilt = rng.uniform(-.25, .25)
    for l, h in pr:
        ring = [b.vert(c + t * (l * 1.1 + tilt * r * cos(2 * pi * k / N)) + (a * cos(2 * pi * k / N) + e * sin(2 * pi * k / N)) * (r + h - 0.001), 0.5) for k in range(N)]
        if prev:
            for k in range(N):
                k2 = (k + 1) % N
                q, q2 = 2 * pi * r * k / N, 2 * pi * r * (k + 1) / N
                uv = [(q, v), (q2, v), (q2, v + 0.009), (q, v + 0.009)]
                b.face((prev[k], prev[k2], ring[k2], ring[k]), uv, buv=uv)
            v += 0.009
        prev = ring
    tail = V(tail).normalized()
    out = (tail - t * tail.dot(t)).normalized()                # they come out from under the turns
    for s in (-1, 1):
        side = (t * s * 0.5 + V((rng.uniform(-.5, .5), rng.uniform(-.5, .5), rng.uniform(-.2, .2)))).normalized()
        p0 = c + out * (r + 0.003) + t * s * 0.006
        ln = 0.075 * rng.uniform(0.8, 1.2)
        tube(b, [p0, p0 + side * ln * 0.35 + tail * ln * 0.25, p0 + side * ln * 0.55 + tail * ln * 0.65, p0 + side * ln * 0.75 + tail * ln * 1.0], lambda q: 0.0044 * (1 - 0.45 * q), 3, 0.5)


# ------------------------------------------------------------------ the straw
WID, HL_, LMIN = 0.19, 0.60, -0.06                     # one atlas cell: metres across, along; the lowest straw ends 6 cm below the bundle's foot
CW, CH = 1 / 12, 1 / 4
CELLS = [(c * CW, r * CH) for r in range(4) for c in range(6)] + [(0.5 + c * CW, 0.5 + r * CH) for r in range(2) for c in range(6)]
KINDS = dict(old=range(0, 12), mid=range(12, 20), new=range(20, 25), moss=range(25, 30), wet=range(30, 36))
GOLD = ((-2.35, -1.62, 0.62), (2.05, -0.95, 0.50), (-3.05, 0.85, 0.42), (1.6, 1.55, 0.55), (3.2, 1.1, 0.35))
MOSSY = ((0.5, 1.55, 1.15), (-1.6, 1.2, 0.7), (3.0, 1.75, 0.6), (-3.3, -0.4, 0.55), (0.9, -1.9, 0.35))


ROLL, R0, TIES = HR + 0.13, 0.120, [-1.32 + 2.64 * k / 7 for k in range(8)]          # the roll of straw on the ridge: half length, radius, its ropes


def roll_z(x):
    return top(max(-HR + .1, min(HR - .1, x)), YR) + 0.055 + 0.030 * (abs(x) / ROLL) ** 3


def roll_r(x, a):
    pinch = 0.014 * sum(exp(-((x - t) / 0.035) ** 2) for t in TIES)
    return R0 * (0.90 + 0.10 * min(1, max(0, ROLL - abs(x)) / 0.10)) - pinch + 0.010 * noise.noise(V((x * 2.2, cos(a) * 1.4, sin(a) * 1.4))) + 0.004 * noise.noise(V((x * 9, cos(a) * 4, sin(a) * 4)))


def bundles():
    """Where every bundle of straw lies: foot point, direction up the slope, kind, layer (0 on the roof; 1-3 the thick edge of the eave)."""
    rng = random.Random(2323)
    out = []

    def kind(x, y, layer):
        f = lambda B: max(1 - sqrt(((x - a) / 1.25) ** 2 + (y - c) ** 2) / r for a, c, r in B) + rng.uniform(-.22, .22) + 0.35 * noise.noise(V((x * 2, y * 2, 7)))
        if layer in (1, 2):
            return 'wet' if rng.random() < 0.7 else 'mid'
        if f(GOLD) > 0.22:
            return 'new'
        if f(MOSSY) > 0.25:
            return 'moss'
        return 'mid' if noise.noise(V((x * 1.1, y * 1.1, 4))) * 1.3 + rng.uniform(-.55, .55) > 0.16 else 'old'
    rows = [(-0.016, 1), (-0.028, 2), (-0.040, 3)]
    s = 0.034
    while s < 0.93:
        rows.append((s, 0)); s += 0.0545
    for i, (s, layer) in enumerate(rows):
        s0 = max(s, 0.0)
        pts = contour(s0, 0.128 if layer == 0 else 0.118, start=0.5 * (i % 2) + rng.uniform(-.1, .1))
        if layer or s < 0.1:
            fan = lambda p: abs(p.x) > EX - 0.42 and abs(p.y) > EY - 0.42
            pts += [(a + c) / 2 for a, c in zip(pts, pts[1:] + pts[:1]) if fan(a) and fan(c)]
        for p in pts:
            g = grad(sval, *p)
            if g.length < 0.05:
                continue
            d = g.normalized()
            sd = V((-d.y, d.x))
            q = p + sd * rng.uniform(-.022, .022) + d * (s - s0 + rng.gauss(0, 0.011 if layer == 0 else 0.008)) / g.length
            yaw = rng.gauss(0, 0.085)
            d = (d * cos(yaw) + sd * sin(yaw)).normalized()
            slope = sqrt(1 + grad(under, *p).length_squared)
            ln = rng.uniform(0.47, 0.56)
            if layer == 0:
                ln = min(ln, max(0.17, (1.02 - s) / g.length * slope + 0.03))
            out.append(dict(p=q, d=d, s=s, layer=layer, L=ln, k=slope, w=rng.uniform(0.92, 1.12), dh=rng.uniform(-.006, .012), kind=kind(q.x, q.y, layer), row=i, seed=rng.randrange(1 << 30)))
    for dr in (-1, 1):                                         # and those of the roll, their feet to both ends
        for j, x in enumerate((0.36, 0.62, 0.88, 1.13, 1.38, 1.60)):
            for k in range(7):
                a = pi * (-0.18 + 1.36 * (k + 0.5 * (j % 2)) / 6.5) + rng.uniform(-.06, .06)
                out.append(dict(p=V((dr * x, YR)), d=V((-dr, 0)), s=1.0, layer=4, L=rng.uniform(.46, .54), k=1.0, w=rng.uniform(.86, 1.0), dh=rng.uniform(-.004, .008), kind=rng.choice(('old', 'mid', 'mid')), row=100 + j,
                                roll=(dr * (x + rng.uniform(-.03, .03)), dr, a), seed=rng.randrange(1 << 30)))
    return out


def settle(mat, bs, still=(), **kw):
    """Bundles that happen to lie exactly in one plane would flicker: one of each such pair is moved a few millimetres, the last few
    are left out, until there is none (within 1 mm and 2.5 degrees, the limits of the mesh check). still: the other parts on the roof."""
    rng = random.Random(77)
    sv, st, skip = [], [], set()
    for o in still:
        for q in o.data.polygons:                              # a quad may later be folded either way: both are kept clear
            q = [len(sv) + i for i in q.vertices]
            st += [((q[0], q[i], q[i + 1]), -1) for i in range(1, len(q) - 1)] + ([((q[0], q[1], q[3]), -1), ((q[1], q[2], q[3]), -1)] if len(q) == 4 else [])
        sv += [v.co.copy() for v in o.data.vertices]
    for turn in range(30):
        own = []
        o = straw_mesh('Try', mat, bs, own=own, skip=skip, **kw)
        me = o.data
        me.calc_loop_triangles()
        co = sv + [v.co.copy() for v in me.vertices]
        tris = st + [(tuple(len(sv) + i for i in t.vertices), own[t.polygon_index]) for t in me.loop_triangles]
        nrm = [(co[b] - co[a]).cross(co[c] - co[a]).normalized() for (a, b, c), _ in tris]
        bvh = BVHTree.FromPolygons(co, [t for t, _ in tris])
        bad, n = set(), 0
        for i, (t, w) in enumerate(tris):
            a, b, c = (co[k] for k in t)
            m = (a + b + c) / 3
            for p in (m, m.lerp(a, .6), m.lerp(b, .6), m.lerp(c, .6)):
                for _, _, j, _ in bvh.find_nearest_range(p, 0.0012):
                    if tris[j][1] == w or nrm[i].dot(nrm[j]) < 0.9988:
                        continue
                    two = sorted((w, tris[j][1]))              # -1: the other parts, they stay; below that: loose straws, left out
                    bad.add(two[0] if two[0] < -1 else two[1] if two[0] < 0 or (two[0] + two[1] + turn) % 2 else two[0])
                    n += 1
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(me)
        print('SETTLE', turn, n, 'contacts,', len(bad), 'bundles moved')
        if not bad:
            break
        skip |= {k for k in bad if k < 0}
        if turn > 20:                                          # the last few of ~2900, each under four others: left out
            bs = [t for k, t in enumerate(bs) if k not in bad]
            continue
        for k in (k for k in sorted(bad) if k >= 0):
            amp = .004 + .0004 * turn                          # the stubborn ones further
            bs[k]['dh'] += rng.choice((-1, 1)) * rng.uniform(.6, 1.3) * amp - 0.25 * (bs[k]['dh'] - .003)
            bs[k]['tilt'] = rng.uniform(-1.5, 1.5) * amp
            bs[k]['d'] = (bs[k]['d'] + V((-bs[k]['d'].y, bs[k]['d'].x)) * rng.gauss(0, .03)).normalized()
    return bs, skip


def straw_mesh(name, mat, bs, strips, lifts, stray=0, step=1, strands=2, own=None, skip=()):
    """The bundles as one mesh on their atlas cells. strips: how many strands each is split into at its foot, strands: 1 every
    strand ends in a point, 2 cut a little narrower; step 2: every other bundle, twice as wide; lifts: rows up the bundle,
    from its upper end (1) down, in metres."""
    b = P.Buf()
    master, who = [], []
    used = [random.Random(t['seed']).choice(KINDS[t['kind']]) for t in bs]
    base = {}                                                  # the baked ones: whole bundles from the middle of the crowd of each kind
    for k, cells in KINDS.items():
        ids = [i for i, t in enumerate(bs) if t['kind'] == k and t['L'] > 0.45 and t['layer'] == (1 if k == 'wet' else 0)] or [i for i, t in enumerate(bs) if t['kind'] == k]
        random.Random(len(ids)).shuffle(ids)
        base.update({i: c for c, i in zip(cells, ids)})
    px = 1 / 2048
    n0 = strips
    for i, t in enumerate(bs):
        lay, strips = t['layer'], n0
        if step > 1 and (i % 2 or lay == 2):
            continue
        rng = random.Random(t['seed'] + 1)
        cu, cv = CELLS[base.get(i, used[i])]
        m = i in base
        lo, hi = dict(old=(.04, .40), mid=(.38, .62), new=(.78, 1.0), moss=(.05, .35), wet=(.10, .45))[t['kind']]
        tv = rng.uniform(lo, hi)
        ms = rng.uniform(.55, 1.0) if t['kind'] == 'moss' else rng.uniform(0, .22) if t['kind'] in ('old', 'wet') else 0.0
        p, d, L = t['p'], t['d'], t['L']
        sd = V((-d.y, d.x))
        hw = WID / 2 * 0.90 * t['w'] * (2.05 if step > 1 else 1)
        u0, v0 = rng.uniform(0, 6), rng.uniform(0, 6)
        bh = {0: -0.006, 1: -TH * 0.86 + 0.012, 2: -TH * 0.86 + 0.085, 3: -0.014, 4: 0.0}[lay]
        jit = [rng.uniform(-.005, .005) for _ in range(strips + 1)]

        def pt(q, l, dn):
            """q -1..1 across, l metres up the bundle"""
            if lay == 4:
                x0, dr, a = t['roll']
                x = x0 - dr * l
                rr = roll_r(x, a) + 0.006 + 0.016 * (1 - l / 0.40) + 0.008 * (1 - q * q) + jit[min(strips, int(round((q + 1) / 2 * strips)))] + t['dh'] * 0.5 + t.get('tilt', 0) * q - dn
                a += dr * q * hw * 0.92 / R0
                return V((x, YR + rr * cos(a), roll_z(x) + rr * 0.94 * sin(a) - 1.2 * max(0, abs(x) - ROLL) ** 2))
            hl = l / t['k']
            nar = hw * (1 - 0.22 * max(0, l) / 0.55)
            x, y = p.x + d.x * hl + sd.x * q * nar, p.y + d.y * hl + sd.y * q * nar
            z = top(x, y) + bh + 0.030 * (1 - l / 0.36) + 0.017 * (1 - q * q) + jit[min(strips, int(round((q + 1) / 2 * strips)))] + t['dh'] + t.get('tilt', 0) * q - dn
            s = sval(x, y)
            if s < 0.02:                                       # over the edge it hangs
                z -= 22.0 * (0.02 - s) ** 2 + 0.25 * (0.02 - s)
            return V((x, y, z))

        def uv(q, l):
            return (cu + 4 * px + (q + 1) / 2 * (CW - 8 * px), cv + 4 * px + (min(max(l, LMIN), HL_ + LMIN) - LMIN) / HL_ * (CH - 8 * px))

        def vtx(q, l, dn):
            return b.vert(pt(q, l, dn), tv, 1 - max(0.0, min(1.0, l / 0.54)), (1 - abs(q)) * WID / 2, moss=ms)

        ls = [L * lifts[0]] + ([0.22] if lay else []) + [x * L / 0.54 for x in lifts[1:]]
        qs = [-1 + 2 * j / strips for j in range(strips + 1)]
        ends = [rng.uniform(LMIN + .004, 0.030) if rng.random() < 0.75 else rng.uniform(.03, .070) for _ in range(strips)]
        for back in ((0, 1) if lay == 1 else (0,)):
            dn = 0.020 * back
            if back:
                strips = max(1, strips // 2)
                qs = [-1 + 2 * j / strips for j in range(strips + 1)]
                jit = [0.0] * (strips + 1)
            rows = [[vtx(q, l, dn) for q in qs] for l in ls]
            for j in range(strips):
                q0, q1 = qs[j], qs[j + 1]
                m0, m1 = q0 + (q1 - q0) * rng.uniform(.12, .38), q1 - (q1 - q0) * rng.uniform(.12, .38)
                e0, e1 = ends[j] + rng.uniform(-.008, .008), ends[j] + rng.uniform(-.008, .008)
                if strands == 1:
                    m0 = m1 = (q0 + q1) / 2 + rng.uniform(-.8, .8) * (q1 - q0)
                    e1 = e0
                    tip = (vtx(m0, e0, dn - rng.uniform(-.010, .014)),)
                else:
                    tip = (vtx(m0, e0, dn - rng.uniform(-.004, .008)), vtx(m1, e1, dn - rng.uniform(-.004, .008)))
                for k in range(len(ls)):
                    lo_ = k == len(ls) - 1
                    f = (rows[k][j], rows[k][j + 1], *(tip[::-1] if lo_ else (rows[k + 1][j + 1], rows[k + 1][j])))
                    c = ((q0, ls[k]), (q1, ls[k]), *(((m1, e1), (m0, e0))[:len(tip)] if lo_ else ((q1, ls[k + 1]), (q0, ls[k + 1]))))
                    g, w = [(u0 + l, v0 + q * WID / 2) for q, l in c], [uv(*q) for q in c]
                    if back:                                    # as listed, the faces look up
                        f, g, w = f[::-1], g[::-1], w[::-1]
                    nb = len(b.f)
                    b.face(f, g, buv=w)
                    master += [1.0 if m and not back else 0.0] * (len(b.f) - nb)
                    who += [i] * (len(b.f) - nb)
    rng = random.Random(99)
    for n_ in range(stray):                                    # single straws that came loose
        t = bs[rng.randrange(len(bs))]
        if t['layer'] in (2, 4) or t['s'] > 0.88:
            continue
        c = CELLS[rng.choice(KINDS[t['kind'] if t['kind'] != 'moss' else 'mid'])]
        d, a = t['d'], rng.gauss(0, 0.45)
        sd = V((-d.y, d.x))
        d2 = d * cos(a) + sd * sin(a)
        sd2 = V((-d2.y, d2.x))
        o = t['p'] + sd * rng.uniform(-.08, .08) + d * rng.uniform(-.02, .12) * (t['layer'] == 0)
        ln, w, q, rise = rng.uniform(.12, .30), rng.uniform(.0022, .0034), rng.uniform(-.7, .7), rng.uniform(.012, .042)
        rows = []
        for l, h in ((ln, -.004), (ln * .45, .016 + rise * .4), (0, .018 + rise)):
            x, y = o.x + d2.x * l * .8, o.y + d2.y * l * .8
            z = top(x, y) + h + (-.05 if t['layer'] == 1 else 0)
            rows.append([(V((x + sd2.x * w * e, y + sd2.y * w * e, z)), q + e * w / (WID / 2), l) for e in (-1, 1)])
        tv, u0, v0 = rng.uniform(.4, .95), rng.uniform(0, 6), rng.uniform(0, 6)
        if -2 - n_ in skip:
            continue
        for r0, r1 in zip(rows, rows[1:]):
            pts = (r1[1], r1[0], r0[0], r0[1])
            b.face([b.vert(x[0], tv, .9, .05) for x in pts][::-1], [(u0 + x[2], v0 + x[1] * WID / 2) for x in pts][::-1],
                   buv=[(c[0] + (x[1] + 1) / 2 * CW, c[1] + (x[2] * .4 + .10) / HL_ * CH) for x in pts][::-1])
            master.append(0.0)
            who.append(-2 - n_)
    o = b.obj(name, mat, 0)
    o.data.attributes.new('master', 'FLOAT', 'FACE').data.foreach_set('value', np.array(master, np.float32))
    o.data.attributes.new('who', 'INT', 'FACE').data.foreach_set('value', np.array(who, np.int32))
    bm = bmesh.new()                                           # the strips are twisted: fix here which way each is folded
    bm.from_mesh(o.data)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='FIXED')
    bm.to_mesh(o.data)
    bm.free()
    if own is not None:
        own += [a.value for a in o.data.attributes['who'].data]
    o.data.attributes.remove(o.data.attributes['who'])
    down = sum(1 for p in o.data.polygons if p.normal.z < 0)
    print('STRAW', name, len(bs), 'bundles', sum(len(p.vertices) - 2 for p in o.data.polygons), 'tris;', down, 'faces look down', {k: sum(t['kind'] == k for t in bs) for k in KINDS})
    return o


def build_shell(M):
    """What the bundles lie on: seen from below under the porch and the eaves, and dark between the bundles from above."""
    n = 60
    b = P.Buf()
    levels = (-0.010, 0.075, 0.16, 0.25, 0.345, 0.44, 0.535, 0.63)
    rng = random.Random(8)
    R_ = [contour(max(0.0, s), n=n) for s in levels]
    keep = []
    patch = [(0, 0), (0.42, 0), (0.42, 0.28), (0, 0.28)]
    for i in range(len(levels) - 1):
        for j in range(n):
            j2 = (j + 1) % n
            q = [R_[i][j], R_[i][j2], R_[i + 1][j2], R_[i + 1][j]]
            c = sum(q, V((0, 0))) / 4
            if abs(c.x) < WX - 0.30 and WY0 + 0.30 < c.y < WY1 - 0.30:
                continue
            u0, v0, tv = rng.uniform(0, 5), rng.uniform(0, 5), rng.uniform(.30, .60)
            f = [b.vert((x.x, x.y, under(x.x, x.y)), tv, 0.76, 0.05) for x in q]
            w, h = ((q[1] - q[0]).length + (q[2] - q[3]).length) / 2, (q[3] - q[0]).length * 1.2
            g = [(u0, v0), (u0, v0 + w), (u0 + h, v0 + w), (u0 + h, v0)]
            b.face(f[::-1], g[::-1], buv=patch[::-1])
            keep.append('near' if c.y < WY0 else 'far')
    under_ = b.obj('Underside', M['straw'], 0)
    share(under_, 4, {k: [i for i, q in enumerate(keep) if q == k] for k in set(keep)}, dict(near=12, far=4), 3)
    b = P.Buf()                                                # the upper side, sunk below the bundles; every face shows the same dark patch
    R_ = [contour(max(0.0, s), n=n) for s in (0, 0.12, 0.27, 0.42, 0.57, 0.72, 0.85)]
    z = lambda p, i: top(p.x, p.y) - (0.062 if i else 0.080)
    rid = lambda p: V((max(-HR, min(HR, p.x)), YR))
    for i in range(len(R_)):
        for j in range(n):
            j2 = (j + 1) % n
            a, c = R_[i][j], R_[i][j2]
            q = [a, c, R_[i + 1][j2], R_[i + 1][j]] if i < len(R_) - 1 else [a, c, rid(c), rid(a)]
            if (q[2] - q[3]).length < 0.02:                     # round the ridge's ends the last ring closes to a point
                q[3] = q[3] + (a - q[3]) * 0.03
                q[2] = q[2] + (c - q[2]) * 0.03
            f = [b.vert((x.x, x.y, z(x, i or k > 1)), 0.2, 0.30, 0.05) for k, x in enumerate(q)]
            b.face(f, [(0, 0), (0, .4), (.4, .4), (.4, 0)], buv=patch, small=.35)
            if i == 0:                                          # the edge between the two
                f = [b.vert((x.x, x.y, h(x)), .2, .5, .05) for x, h in ((a, lambda p: under(*p)), (c, lambda p: under(*p)), (c, lambda p: z(p, 0)), (a, lambda p: z(p, 0)))]
                b.face(f, [(0, 0), (0, .4), (.1, .4), (.1, 0)], buv=patch, small=.35)
    bed = b.obj('Bed', M['straw'], 0)
    share(bed, 4, {'a': list(range(len(bed.data.polygons)))}, dict(a=2), 3)
    return [under_, bed]


def build_ridge(M, bam, lash):
    """A roll of straw along the ridge, wound with rope and held between two bamboos."""
    b = P.Buf()
    n, m, r0, hl, zc, tie_x = 14, 20, R0 + 0.022, ROLL, roll_z, TIES
    rows = []
    for i in range(m + 1):
        x = -hl + 2 * hl * i / m
        ring = []
        for k in range(n):
            a = 2 * pi * k / n
            r = roll_r(x, a)
            ring.append(b.vert((x, YR + r * cos(a), zc(x) + r * 0.94 * sin(a)), 0.42 + 0.25 * noise.noise(V((x * 1.4, cos(a), 3))), 0.86, 0.05, moss=0.35 * max(0, noise.noise(V((x * 1.5, cos(a), 5))))))
        rows.append((x, ring))
    for (x0, a), (x1, c) in zip(rows, rows[1:]):
        pc = min(3, int((x0 + hl) / (2 * hl) * 4))
        for k in range(n):
            k2 = (k + 1) % n
            uv = [(x0, k * .05), (x1, k * .05), (x1, (k + 1) * .05), (x0, (k + 1) * .05)]
            b.face((a[k], c[k], c[k2], a[k2]), uv, buv=[(u, v + pc) for u, v in uv], small=0.45)
    for (x, ring), s in ((rows[0], -1), (rows[-1], 1)):        # the cut ends of the straw
        c = V((x, YR, zc(x)))
        prev = [b.vert(b.v[i], 0.45, 0.9, 0.05) for i in ring]
        rings = [[b.vert(c + (V(b.v[i]) - c) * q + V((s * dx, 0, 0)), 0.45, wr, 0.05) for i in ring] for q, dx, wr in ((0.72, 0.012, 1.0), (0.30, 0.020, 0.95))]
        for j, cur in enumerate(rings):
            for k in range(n):
                k2 = (k + 1) % n
                f = (prev[k], prev[k2], cur[k2], cur[k])
                g = [(9 + 0.03 * (j + e), 0.05 * q) for e, q in ((0, k), (0, k + 1), (1, k + 1), (1, k))]
                w = [(b.v[i][1] + 8 + s, b.v[i][2]) for i in f]
                b.face(f if s > 0 else f[::-1], g if s > 0 else g[::-1], buv=w if s > 0 else w[::-1])
            prev = cur
        cc = b.vert(c + V((s * 0.022, 0, 0)), 0.4, 0.9, 0.05)
        for k in range(n):
            q = (prev[k], prev[(k + 1) % n], cc) if s > 0 else (prev[(k + 1) % n], prev[k], cc)
            b.face(q, buv=[(b.v[i][1] + 8 + s, b.v[i][2]) for i in q])
    roll = b.obj('Roll', M['straw'], 0)
    ropes = P.Buf()
    for s in (-1, 1):
        y = YR + s * 0.205
        bam.pole([V((x, y, top(x, y) + 0.040)) for x in (-1.50, -1.0, -.5, 0, .5, 1.0, 1.50)], 0.022, 30 + s, 'sun', 0.5, 0.31)
    for i, x in enumerate(tie_x):
        pts = [V((x + 0.010 * sin(i * 2 + a), YR + (r0 + 0.009) * cos(a), zc(x) + (r0 + 0.002) * 0.94 * sin(a))) for a in [pi * (-0.10 + 1.20 * k / 14) for k in range(15)]]
        tube(ropes, [V((x, YR + 0.212, top(x, YR + 0.2) + 0.030))] + pts + [V((x, YR - 0.212, top(x, YR - 0.2) + 0.030))], 0.0185, 7, 0.5)
        lash += [(V((x, YR + s * 0.205, top(x, YR + s * 0.205) + 0.040)), V((1, 0, 0)), 0.022, V((0, s, -0.4))) for s in (-1, 1)]
    o = ropes.obj('RidgeRope', M['hemp'], 0)
    share(o, 16 * 7 * 4, {'a': list(range(8))}, dict(a=3), 4)
    return [roll], [o]


def build_bamboo(M, bam, lash):
    """Laths under the straw, hold-down poles on it."""
    k = 0
    for s, fs in ((0.022, (0, 1, 2, 3)), (0.135, (0, 1, 2, 3)), (0.25, (0, 1, 3)), (0.365, (0,)), (0.475, (0,))):
        for f in fs:
            line = face_line(f, s, 0.45, -0.20 if s < 0.1 else -0.06, -BR, fn=under)
            if f in (1, 3) and s > 0.2:                          # only the porch end of it can be seen
                line = [p for p in line if p.y < WY0 + 0.45]
            if len(line) < 2:
                continue
            bam.pole(line, BR, 100 + k, 'porch', 0.5 + 0.3 * sin(k * 2.3), 0.36, ends=False, taper=0.05)
            k += 1
    for j, s in enumerate((0.235, 0.475, 0.715)):
        for f in range(4):
            line = face_line(f, s + (0.010 if f % 2 else 0), 0.33, 0.05, 0.036 + (0.032 if f % 2 else 0.0))
            at, L = bam.pole(line, 0.0225, 200 + 4 * j + f, 'sun', 0.45 + 0.15 * sin(f + 2 * j), 0.31, taper=0.18)
            n = max(2, round(L / 0.92))
            if f % 2 == 0:
                lash += [(at(l) + V((0, 0, .016)), V((1, 0, 0)), 0.036, V((0, -1 if f == 0 else 1, -.5))) for l in (.06, L - .06)]
            for i in range(n):
                l = L * (i + 0.5) / n + 0.05 * sin(i * 5 + f)
                p = at(l)
                g = grad(sval, p.x, p.y)
                lash.append((p, at(min(L, l + .05)) - at(max(0, l - .05)), 0.0225, V((-g.x, -g.y, -0.5 * g.length))))


# ------------------------------------------------------------------ drying racks
def build_racks(M, bam, lash):
    b, cords = P.Buf(), P.Buf()
    slats = 0
    r, w, dep = 0.0195, 0.50, 0.335
    for i, (xc, yaw) in enumerate(RACKS):
        rng = random.Random(400 + i)
        c = V((xc, -1.56, 0))
        X, Y = V((cos(yaw), sin(yaw), 0)), V((-sin(yaw), cos(yaw), 0))
        zf, zb = 0.47 + 0.01 * i, 0.83 - 0.012 * i
        at = lambda x, y, z: c + X * x + Y * y + V((0, 0, z))
        zz = lambda y: zf + (zb - zf) * (y + dep) / (2 * dep)
        for j, (y, z) in enumerate(((-dep, zf), (dep, zb))):       # long poles front and back
            bam.pole([at(-w - 0.055, y, z + .002), at(0, y, z - 0.004), at(w + 0.055, y, z)], r, 410 + 10 * i + j, 'rack', 0.55 + 0.2 * j, 0.27)
        for j, x in enumerate((-w + 0.02, w - 0.02)):                # side poles lie on them
            bam.pole([at(x, -dep - 0.06, zz(-dep - 0.06) + 2 * r - .003), at(x, dep + 0.06, zz(dep + 0.06) + 2 * r - .003)], r, 414 + 10 * i + j, 'rack', 0.6, 0.27)
            lash += [(at(x, y, z + r), X, r * 1.55, -Y if y < 0 else Y) for y, z in ((-dep, zf), (dep, zb))]
        for j, x in enumerate((-w + 0.065, w - 0.065)):              # legs, splayed, with a stretcher between front and back
            s = -1 if j == 0 else 1
            fr = [at(x + s * .055, -dep - 0.050, 0.050), at(x, -dep + 0.028, zf + 0.045)]
            bk = [at(x + s * .055, dep + 0.045, 0.050), at(x, dep - 0.030, zb + 0.045)]
            bam.pole(fr, r * 1.05, 420 + 10 * i + j, 'rack', 0.4, 0.24, up=V((0, -1, 0)))
            bam.pole(bk, r * 1.05, 422 + 10 * i + j, 'rack', 0.45, 0.27, up=V((0, -1, 0)))
            p, q = fr[0].lerp(fr[1], .32), bk[0].lerp(bk[1], .17)
            bam.pole([p + X * s * -.03 - Y * .05, q + X * s * -.03 + Y * .05], r * 0.85, 424 + 10 * i + j, 'rack', 0.5, 0.3)
            lash += [(fr[0].lerp(fr[1], .91), fr[1] - fr[0], r * 1.25, V((s * .5, -1, 0))), (bk[0].lerp(bk[1], .95), bk[1] - bk[0], r * 1.25, V((s * .5, 1, 0)))]
        bam.pole([at(-w, 0, zz(0) - r * .2), at(w, 0, zz(0) - r * .2)], r * 0.8, 428 + 10 * i, 'rack', 0.5, 0.3)
        n = 46                                                       # the mat of split bamboo
        nrm = (V((0, 0, 1)) * (2 * dep) - Y * (zb - zf)).normalized()
        lift = lambda y: 2 * r * 0.55 - 0.010 * sin(pi * min(1, max(0, (y + .36) / .72)))
        for k in range(n):
            x = -w + 0.052 + (2 * w - 0.104) * (k + .5) / n
            hw = (2 * w - 0.104) / n / 2 * rng.uniform(.80, .95)
            y0, y1 = -dep - 0.030 + rng.uniform(-.012, .012), dep + 0.028 + rng.uniform(-.012, .012)
            tv, u0, v0, sk = min(1, max(0, rng.gauss(.55, .22))), rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(-.003, .003)
            st = []
            for t in (0, .33, .67, 1):
                y = y0 + (y1 - y0) * t
                q = at(x + sk * (t - .5), y, zz(y)) + nrm * (lift(y) + 0.0012 * (k % 2))
                st.append((t * (y1 - y0), [b.vert(e, tv) for e in (q - X * hw, q - X * hw * .5 + nrm * .0028, q + X * hw * .5 + nrm * .0028, q + X * hw, q - nrm * .002)]))
            yy = (0, .005, .012, .017, .026, .035)
            for (l0, a), (l1, d) in zip(st, st[1:]):
                for j in range(5):
                    j2 = (j + 1) % 5
                    uv = [(l0, yy[j]), (l0, yy[j + 1]), (l1, yy[j + 1]), (l1, yy[j])]
                    b.face((a[j], a[j2], d[j2], d[j]), [(u0 + q, v0 + e) for q, e in uv], buv=uv)
            slats += 1
        for y in (-.225, 0.0, .225):                                  # three cords bind it
            q = at(0, y, zz(y)) + nrm * (lift(y) + .0045)
            tube(cords, [q + X * (-.448 + .896 * k / 23) + Y * .0022 * (-1) ** k + nrm * .0012 * (-1) ** k for k in range(24)], 0.0035, 5, 0.6)
    o = b.obj('Slats', M['slat'], 30)
    share(o, 15 * 4, {'a': list(range(slats))}, dict(a=44), 9)
    cd = cords.obj('MatCords', M['hemp'], 0)
    share(cd, 23 * 5 * 4, {'a': list(range(9))}, dict(a=3), 4)
    return [o, cd]


def build_grass(M):
    rng = random.Random(12)
    pl = []
    for _ in range(115):
        f = rng.random()
        if f < .36:
            x, y, o = rng.uniform(-WX, WX), WY1 + rng.uniform(.03, .11), (0, .1)
        elif f < .52:
            x, y, o = WX + rng.uniform(.04, .16), rng.uniform(-.9, WY1), (.5, 0)
        elif f < .68:
            x, y, o = -WX - rng.uniform(.04, .16), rng.uniform(-.9, WY1), (-.5, 0)
        elif f < .90:
            x, y, o = rng.uniform(-3.5, 3.4), -2.39 + rng.uniform(-.02, .05), (0, 0)
            if .7 < x < 2.1 and rng.random() < .8:
                continue
        else:
            a = rng.uniform(0, 2 * pi)
            x, y, o = VAT[0] + .40 * cos(a), VAT[1] + .40 * sin(a), (.2 * cos(a), .4 * sin(a))
        if abs(x) > 3.88 or noise.noise(V((x * .8, y * .8, 3))) < -.18:
            continue
        pl.append((x, y, 0.002, rng.randint(6, 12), rng.uniform(.07, .19), .022, o))
    for x in PXS:
        for _ in range(4):
            a = rng.uniform(pi, 2 * pi)
            pl.append((x + .21 * cos(a), PY + .20 * sin(a), .01, 5, .07, .012, (.3 * cos(a), .3 * sin(a))))
    return P.grass('Grass', M['blade'], pl)


# ------------------------------------------------------------------
def build():
    M = dict(wall=G.rammed_earth('GD_Rammed'), stone=G.granite('GD_FieldStone', cols=((0.060, 0.050, 0.037), (0.196, 0.162, 0.117)), moss=1.45, foot_moss=0.9, dressed=False),
             pad=G.granite('GD_PadStone', cols=((0.070, 0.059, 0.044), (0.222, 0.187, 0.138)), moss=0.75, foot_moss=0.8, dressed=False), earth=G.joint_earth('GD_Joint'), floor=G.beaten_earth('GD_Beaten'),
             post=G.timber('GD_Post', base=(0.235, 0.168, 0.110), foot=0.12, weather=0.70, checks=0.8), beam=G.timber('GD_Beam', base=(0.225, 0.155, 0.098), weather=0.5, checks=0.8, ends=0.62),
             raf=G.timber('GD_Rafter', base=(0.245, 0.165, 0.100), weather=0.3, across=0.35, checks=0.8, ends=0.62), door=G.timber('GD_Door', base=(0.190, 0.130, 0.084), weather=0.6, checks=0.8),
             shut=G.timber('GD_Shutter', base=(0.090, 0.062, 0.042), weather=0.2), culm=G.culm('GD_Culm'), slat=G.bamboo('GD_Slat', base=(0.500, 0.370, 0.190)), hemp=G.hemp('GD_StrawRope', base=(0.330, 0.245, 0.140)),
             straw=G.thatch('GD_Straw'), blade=G.blade('GD_Blade'))
    front, sides, back = build_walls(M)
    stones = build_stones(M)
    wood = build_timber(M) + build_door(M)
    bam, lash = Bamboo(), []
    roll, rope = build_ridge(M, bam, lash)
    build_bamboo(M, bam, lash)
    racks = build_racks(M, bam, lash)
    b = P.Buf()
    for i, (c, ax, r, tail) in enumerate(lash):
        lashing(b, c, ax, r, i, tail)
    ties = share(b.obj('Lashings', M['hemp'], 0), LASH, {'a': list(range(len(lash)))}, dict(a=10), 2)
    shell = build_shell(M)
    look = dict(strips=8, lifts=(1.0, 0.085), stray=1800, strands=1)
    culms = bam.objs(M['culm'])
    if os.environ.get('GD_DRAFT'):                           # a quick look at something else: the straw is not moved apart
        bs, skip = bundles(), ()
    else:
        bs, skip = settle(M['straw'], bundles(), still=shell + [culms[0], ties] + roll + rope, **look)
    t0 = straw_mesh('Straw', M['straw'], bs, skip=skip, **look)
    t1 = straw_mesh('Straw_L1', M['straw'], bs, 4, (1.0, 0.10), strands=1)
    t2 = straw_mesh('Straw_L2', M['straw'], bs, 4, (1.0, 0.12), step=2, strands=1)
    for o in (t1, t2):
        o.hide_render = True
    grass = build_grass(M)
    boxes = [((-WX, WY0, 0), (WX, WY1, 2.5)), ((-3.3, -0.6, 2.5), (3.3, 1.9, 3.1)), ((-EX, -EY, 2.30), (EX, EY, 2.62)), ((-2.6, -1.1, 3.1), (2.6, 1.3, 3.55)), ((-1.7, -0.35, 3.55), (1.7, 0.65, 4.2)),
             ((0.95, -1.50, 0), (1.85, WY0, 0.14)), ((VAT[0] - .36, VAT[1] - .36, 0), (VAT[0] + .36, VAT[1] + .36, .13))]
    boxes += [((x - .08, PY - .08, 0), (x + .08, PY + .08, 2.16)) for x in PXS]
    boxes += [((x - .55, -1.94, 0), (x + .55, -1.18, 0.66)) for x, _ in RACKS]
    return dict(asset='GD23_TerraceFarmhouse', name_zh='梯田農舍',
                groups={'WallFront': [front], 'WallSides': sides, 'WallBack': back, 'Stone': stones, 'Timber': wood, 'Bamboo': culms + racks + rope + [ties], 'Thatch': shell + roll},
                explicit={'Thatch': t0}, explicit_lod={'Thatch': (t1, t2)}, region={'Thatch': (0.5, 0.0, 0.5)}, detail={'Grass': [grass]}, detail_group={'Grass': 'Stone'}, blades=('Grass',),
                sharpen={'WallFront': 0.5, 'WallSides': 0.5, 'WallBack': 0.5, 'Stone': 0.6, 'Thatch': 0.4, 'Timber': 0.4}, lod_sharp={'Stone': 25}, lod_ratio={'Bamboo': (0.75, 0.15), 'Thatch': (0.6, 0.5)}, ao_floor={'Timber': 0.30, 'Bamboo': 0.30}, ao_lift={'Thatch': 0.5, 'Stone': 0.3, 'WallFront': 0.35}, ao_distance=0.6,
                sockets={'Socket_WaterVat': (VAT[0], VAT[1], 0.13)}, info=dict(sockets={'Socket_WaterVat': [VAT[0], VAT[1], 0.13]}), boxes=boxes, origin='屋頂投影中心，z=0 貼地；正面 -Y（門、窗和竹曬架那面）',
                note='夯土牆、稻草四坡頂、一門一窗，都關著，沒有室內；前簷下三個竹曬架；右前屋角的圓石墊放水缸（缸沿用 QN 的，掛在 Socket_WaterVat）',
                reference='art/references/GD23/farmhouse-three-view-cand-3.png, farmhouse-details-cand-2.png; docs/execution/2026-12-21 F1, OV2')


STANDIN = ('QN04c_Vat_A.glb', (VAT[0], VAT[1], 0.13))     # looked at with the QN water vat it will carry
VIEWS = {
    'F1': dict(warm=True, sun=20, loc=(7.2, -11.8, 1.9), look=(0.2, 0, 1.95), lens=45, res=(1500, 950)),
    'three': dict(loc=(-6.6, -10.2, 1.9), look=(0, 0, 1.95), lens=42, res=(1500, 950)),
    'front': dict(sun=-25, loc=(0, -26, 2.0), look=(0, 0, 2.1), lens=105, res=(1500, 950)),
    'side': dict(sun=52, loc=(26, 0, 2.0), look=(0, 0, 2.1), lens=105, res=(1200, 950)),
    'back': dict(sun=150, loc=(3.5, 12, 1.9), look=(0, 0, 2.0), lens=42, res=(1500, 950)),
    'far': dict(loc=(-7.5, -13.5, 1.6), look=(0, 0, 1.9), lens=50, res=(1500, 950)),
    'roof': dict(loc=(-5.6, -5.8, 5.6), look=(-1.2, -0.6, 3.0), lens=42, res=(1500, 950)),
    'ridge': dict(loc=(-3.0, -2.6, 5.3), look=(-0.9, 0.1, 4.1), lens=42, res=(1500, 950)),
    'eave': dict(loc=(-5.0, -4.0, 1.65), look=(-3.2, -2.0, 2.45), lens=42, res=(1500, 950)),
    'porch': dict(exposure=0.5, loc=(2.6, -3.9, 1.60), look=(-0.2, -1.2, 1.35), lens=26, res=(1500, 950)),
    'under': dict(exposure=1.0, loc=(-0.6, -2.0, 1.45), look=(1.1, -1.45, 2.65), lens=22, res=(1500, 950)),
    'wall': dict(exposure=0.4, loc=(-1.6, -2.9, 1.55), look=(-1.9, -1.0, 1.35), lens=32, res=(1500, 950)),
    'door': dict(exposure=0.4, loc=(1.9, -3.6, 1.55), look=(1.6, -1.0, 1.15), lens=32, res=(1500, 950)),
    'rack': dict(loc=(-0.9, -3.5, 1.45), look=(-1.45, -1.55, 0.55), lens=34, res=(1500, 950)),
    'corner': dict(sun=30, loc=(5.4, -3.6, 1.6), look=(3.4, -1.2, 0.75), lens=34, res=(1500, 950)),
    'sidewall': dict(sun=52, loc=(6.4, 0.6, 1.6), look=(3.3, 0.6, 1.35), lens=32, res=(1500, 950)),
}
