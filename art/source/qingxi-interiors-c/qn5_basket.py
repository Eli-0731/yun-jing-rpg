"""Woven things: baskets with a handle (used by the strings of QN05b and on the floor, QN05e)."""
from math import sin, cos, pi, hypot
import random
from mathutils import noise, Matrix
import qn5_kit as K
from qn5_kit import V, P, G
import qn5_mats as MM


def uneven(seed, oval=.04, amp=.02):
    def w(a, r, z):
        return r * (1 + oval * cos(2 * a + seed) + amp * noise.noise(V((1.4 * cos(a), 1.4 * sin(a), z * 6 + seed)))), z + amp * .35 * r * noise.noise(V((1.1 * cos(a), 1.1 * sin(a), seed + 7)))
    return w


def basket(b, hoops, prof, stakes, strand, seg, rows, seed, t=.005, rim=(.0075, .0065), bottom=True, wrap=True, oval=.04, amp=.02, at=(0, 0), w=None):
    """b: buffer for the weave (GrainUV: stakes round, strands up), hoops: buffer for split cane. prof [(r, z)] from the floor to the lip."""
    w = w or uneven(seed, oval, amp)
    pts, ln = K.spline(prof, rows)
    cell = (stakes, ln / strand)
    K.turned(b, prof, seg, rows, cell, w, center=at, tv=.5)
    K.turned(b, prof, seg, max(2, rows // 2), cell, w, inside=True, off=-t, small=.6, center=at, tv=.38)
    r0, z0 = pts[0]
    f = stakes / (2 * pi * r0) * .8
    K.disc(b, r0, z0 + .001, seg, f, up=False, center=at, warp=w, small=.4)
    K.disc(b, r0 - .001, z0 + t, seg, f, up=True, center=at, warp=w, small=.6, tv=.38)
    r1, z1 = pts[-1]
    def lip(dr, dz):
        def fn(a):
            r, z = w(a, r1 + dr, z1 + dz)
            return V((at[0] + r * cos(a), at[1] + r * sin(a), z)), V((cos(a), sin(a), 0))
        return fn
    K.ring(hoops, lip(rim[1] * .55, 0), seg, rim[0], rim[1], .55, seed=seed)
    K.ring(hoops, lip(-rim[1] * .55 - t, 0), seg, rim[0] * .95, rim[1] * .9, .45, u0=1.0, seed=seed + 1)
    if wrap:                                                                                  # the lip is bound
        n = int(2 * pi * r1 / .042)
        for k in range(n):
            a = 2 * pi * (k + .5) / n + .05 * sin(k * 2.3 + seed)
            fn = lip(-t / 2, 0)
            p, o = fn(a)
            R = rim[1] * 1.55 + t * .5 + .0012
            z_ = V((0, 0, 1))
            tn = V((-sin(a), cos(a), 0))
            q = [p + o * R * cos(x) + z_ * (rim[0] + .0015) * sin(x) * 1.05 + tn * .006 * (x / pi - .5) for x in (-.6, 0, .55, pi / 2, pi - .55, pi, pi + .6)]
            K.strap(hoops, q, [(o * cos(x) + z_ * sin(x)) for x in (-.6, 0, .55, pi / 2, pi - .55, pi, pi + .6)], .0062, .0010, .62, u0=k * .1)
    return w


def handle(hoops, w, r1, z1, h, seed, ang=0.0, r=.0055, at=(0, 0), down=.05, tie=True):
    """Two canes twisted over the mouth, stuck down inside the wall."""
    d = V((cos(ang), sin(ang), 0))
    ra, _ = w(ang, r1, z1); rb, _ = w(ang + pi, r1, z1)
    c = V((at[0], at[1], z1))
    line = [c + d * (ra - .004) - V((0, 0, down)), c + d * (ra - .002) + V((0, 0, .01))] + [c + d * ((ra if x > 0 else rb) * x) + V((0, 0, h * (1 - abs(x) ** 2.6))) for x in (.93, .78, .52, .2, -.2, -.52, -.78, -.93)] + [c - d * (rb - .002) + V((0, 0, .01)), c - d * (rb - .004) - V((0, 0, down))]
    pts = P.smooth_line([V(p) for p in line], 3)
    n = V((-sin(ang), cos(ang), 0))
    ln = len(pts) - 1
    for k in (0, 1):
        q = []
        for i, p in enumerate(pts):
            tn = (pts[min(i + 1, ln)] - pts[max(i - 1, 0)]).normalized()
            s = tn.cross(n).normalized()
            f = 2 * pi * (i / ln * 7) + pi * k
            q.append(p + (n * cos(f) + s * sin(f)) * r * .82)
        P.tube(hoops, q, r, 5, .45 + .2 * k, u0=seed * .2 + k * 1.3, caps=True)
    return c + V((0, 0, h + r * 1.9))
