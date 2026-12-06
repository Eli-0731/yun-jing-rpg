"""QX rubble base (A1 16 houses): irregular field stones fitted into each other, from the ground up the foot of a wall.

A panel is a rectangle of a wall's face (local x, z). Its stones lie in wavy, uneven courses (wide rather than tall, as in the concept's
dry-laid base), joints tilted, drawn in for the joint, corners rounded, then bulged into a boulder face, with one or two shallow knapped facets and crisp ridges (chip=False: the v1 smooth dome). The face leans back: `out0` proud of the wall at the ground, `out1` at the top.
The caller wraps it in xf(wall frame): face at y = 0, out is -y.
"""
import math
import bmesh
from ti_core import mesh


def _clip(poly, nx, nz, d):
    """Keep the part of poly with nx*x + nz*z <= d."""
    out = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        fa, fb = nx * a[0] + nz * a[1] - d, nx * b[0] + nz * b[1] - d
        if fa <= 0: out.append(a)
        if (fa < 0 < fb) or (fb < 0 < fa):
            t = fa / (fa - fb); out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def cells(R, x0, x1, z0, z1, size=(.42, .185)):
    """[(polygon, site)] filling the rectangle: wavy, uneven courses of field stones with tilted joints, now and then two thin stones
    in a course's height or one stone reaching into the course above."""
    n = max(1, round((z1 - z0) / size[1])); hs = [R.uniform(.72, 1.3) for _ in range(n)]; k = (z1 - z0) / sum(hs)
    zs = [z0]
    for h in hs: zs.append(zs[-1] + h * k)
    ph = [(R.uniform(0, 6.28), R.uniform(0, 6.28)) for _ in zs]
    def line(i, x):
        if i in (0, n): return zs[i]
        return zs[i] + .022 * math.sin(x * 2.1 + ph[i][0]) + .014 * math.sin(x * 5.7 + ph[i][1])
    out = []
    for i in range(n):
        x = x0; cut = [(x0, 0.)]
        first = R.uniform(.45, 1.1)
        while True:
            w = size[0] * (first if len(cut) == 1 else R.choice((.45, .6, .8, 1., 1.25, 1.5))) * R.uniform(.9, 1.1)
            x += w
            if x > x1 - size[0] * .35: break
            cut.append((x, R.uniform(-.035, .035)))
        cut.append((x1, 0.))
        for (xa, ta), (xb, tb) in zip(cut, cut[1:]):
            xm = (xa + xb) / 2
            bl, br = (xa - ta, line(i, xa - ta)), (xb - tb, line(i, xb - tb))
            tl, tr = (xa + ta, line(i + 1, xa + ta)), (xb + tb, line(i + 1, xb + tb))
            bm_, tm = (xm, line(i, xm)), (xm, line(i + 1, xm))
            if xb - xa > size[0] * .75 and tm[1] - bm_[1] > size[1] * .95 and R.random() < .16:       # two thin stones
                f, g = R.uniform(.4, .6), R.uniform(.4, .6)
                ml = (bl[0] * (1 - f) + tl[0] * f, bl[1] * (1 - f) + tl[1] * f); mr = (br[0] * (1 - g) + tr[0] * g, br[1] * (1 - g) + tr[1] * g)
                out.append(([bl, bm_, br, mr, ml], (xm, bm_[1] * .75 + tm[1] * .25)))
                out.append(([ml, mr, tr, tm, tl], (xm, bm_[1] * .25 + tm[1] * .75)))
            else:
                out.append(([bl, bm_, br, tr, tm, tl], (xm, (bm_[1] + tm[1]) / 2)))
    return out


def sharpen(o, deg):
    """Mark edges between faces meeting at more than deg degrees sharp (smooth faces, crisp chipped ridges)."""
    bm = bmesh.new(); bm.from_mesh(o.data); lim = math.radians(deg)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.) > lim: e.smooth = False
    bm.to_mesh(o.data); bm.free()


def panel(name, R, x0, x1, z0, z1, mats, proud, keep=lambda x, z: True, size=(.42, .185), joint=.011, bulge=(.03, .06), back=.06, chip=True):
    """proud(z): how far the bed stands out of the wall face at height z. keep(x, z): drop a stone by its site (ragged tops)."""
    n = 0
    for P, (sx, sz) in cells(R, x0, x1, z0, z1, size):
        if not keep(sx, sz): continue
        cx = sum(p[0] for p in P) / len(P); cz = sum(p[1] for p in P) / len(P)
        r = min(max(p[0] for p in P) - min(p[0] for p in P), max(p[1] for p in P) - min(p[1] for p in P)) / 2
        if r < .035: continue
        s = 1. - joint / 2 / r * R.uniform(.7, 1.1); s = max(.6, s)
        P = [(cx + (x - cx) * s, cz + (z - cz) * s) for x, z in P]
        # long edges get a knocked midpoint, then one corner cut round: no straight sawn edges
        Q = []
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]; L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < .025: continue
            Q.append(a)
            if L > .13:
                w = R.uniform(-.008, .004); mx, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; d = math.hypot(mx - cx, mz - cz) or 1.
                Q.append((mx + (mx - cx) / d * w, mz + (mz - cz) / d * w))
        if len(Q) < 3: continue
        # corners cut by a length, not a share: a round river-stone shoulder that keeps the course flat
        C = []
        for i in range(len(Q)):
            a, b = Q[i], Q[(i + 1) % len(Q)]; L = math.hypot(b[0] - a[0], b[1] - a[1]); f = min(.34, R.uniform(.04, .065) / L)
            C += [(a[0] * (1 - f) + b[0] * f, a[1] * (1 - f) + b[1] * f), (a[0] * f + b[0] * (1 - f), a[1] * f + b[1] * (1 - f))]
        K = []                                        # points nearly in line carry no shape
        for i in range(len(C)):
            a, b, c = C[i - 1], C[i], C[(i + 1) % len(C)]
            if abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) > 2e-4: K.append(b)
        C = K
        m = len(C); B = min(R.uniform(*bulge), r * .75); tilt = R.uniform(-.1, .1); tz = R.uniform(-.12, .06)
        V, F = [], []
        ph = R.uniform(0, 6.28)
        if not chip:                                  # v1 (to 2026-12-04): a smooth four-ring dome
            rings = ((1., -back), (1., B * .18), (.935, B * .7), (.72, B * .98))
        else:                                         # chipped (2026-12-05: the dome read as plastic): six rings, jittered, cut by flat facets
            rings = ((1., -back), (1., B * .16), (.955, B * .52), (.86, B * .8), (.66, B * .96), (.36, B * 1.02))
            cuts = [(R.uniform(0, 6.28), R.uniform(.93, 1.) * B, R.uniform(.1, .28) * B / max(r, .05)) for _ in range(R.choice((0, 0, 1, 1, 2)))]
        for k, (sc, dep) in enumerate(rings):
            for q, (x, z) in enumerate(C):
                xx, zz = cx + (x - cx) * sc, cz + (z - cz) * sc
                lump = 0. if sc == 1. else B * .16 * math.sin(q * 6.28 / m * 2 + ph)
                if chip and k >= 2:
                    lump += B * R.uniform(-.07, .07)
                    for a, d0, sl in cuts:            # a knapped facet: a plane leaning off the stone's crown
                        dep = min(dep, d0 + sl * ((xx - cx) * math.cos(a) + (zz - cz) * math.sin(a)))
                    dep = max(dep, B * .5)
                y = -(proud(zz) + dep + lump + (0. if dep < 0 else (xx - cx) * tilt + (zz - cz) * tz))
                V.append((xx, y, zz))
        top = B * 1.04
        if chip:
            for a, d0, sl in cuts: top = min(top, d0)
            top = max(top, B * .5)
        V.append((cx, -(proud(cz) + top), cz))
        nr = len(rings)
        for a in range(nr - 1):
            for q in range(m):
                q2 = (q + 1) % m
                F.append((a * m + q, a * m + q2, (a + 1) * m + q2, (a + 1) * m + q))
        for q in range(m): F.append(((nr - 1) * m + q, (nr - 1) * m + (q + 1) % m, nr * m))
        o = mesh(name, V, F, R.choice(mats), smooth=True, grain='x', group='Stone')
        if chip: sharpen(o, 38.)
        n += 1
    return n


def bed(name, x0, x1, z0, z1, mat, proud, depth=.03):
    """The mortar the stones are set in: a slab following proud(z), a little behind the stones' arrises."""
    V = [(x, y, z) for x in (x0, x1) for z in (z0, z1) for y in (-proud(z) + .004, depth)]
    F = [(0, 4, 6, 2), (1, 3, 7, 5), (2, 6, 7, 3), (0, 1, 5, 4), (0, 2, 3, 1), (4, 5, 7, 6)]
    o = mesh(name, V, F, mat, grain='x', group='Stone', uvw=.35)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    return o
