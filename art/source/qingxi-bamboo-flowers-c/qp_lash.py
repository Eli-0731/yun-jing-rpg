"""Tight rope work for round timber: QP05 woodshed, and meant for the QP06a fence and the QP06b training post as well.

A turn of rope is laid out roughly round the members and then pulled tight against the REAL meshes (tighten()): every
point moves towards the middle of its neighbours and is pushed out of the wood and out of the turns already there, so the
cord follows bark, bends and knots, lies side by side with the last turn and only leaves the wood where a taut cord would.

  square(...)   two crossing members (post and rail): each turn runs behind the post above the rail, down across the
                rail, behind the post below it and up across the rail again; two frapping turns between the members
                draw everything tight
  over_peg(...) a beam lying on a post: over the beam beside the post, slanting down both faces of the post and under a
                peg on its other side
  cinch(...)    two parallel members with something between them (a pole pressed on a roof and the beam below): turns
                round both, drawn together in the middle by turns round the turns
  collar(...)   plain turns side by side round one member
  knot(...)     a small overhand knot with two short tails lying on the wood

All return lists of objects; `solids` are the meshes the cord must stay out of. Coordinates are world space.
"""
import math
import random

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import qp_bamboo as Q

TAU = 2 * math.pi
SINK = 0.80   # the cord's axis stays this many radii off the wood: it bites in by a fifth, so no light shows under it


def tree(o):
    me = o.data
    return BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons], epsilon=0.0)


def cord(name, pts, r, **kw):
    """A three-strand laid rope. The scan has seven thin strands side by side, whose grooves are finer than a baked texel on
    a 9 mm rope; three of them go round here, with a lay of about three and a half diameters."""
    o = Q.rope_tube(name, pts, r, **kw)
    d = o.data.uv_layers['GrainUV'].data
    uv = np.empty(len(d) * 2, np.float32); d.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2) * ((3 / 7) * 1.6, 3 / 7)
    d.foreach_set('uv', uv.astype(np.float32).ravel())
    return o


def resample(P, n, closed=True):
    P = np.asarray(P, float)
    if closed:
        P = np.vstack([P, P[:1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    t = np.linspace(0, s[-1], n + 1)[:-1] if closed else np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, P[:, k]) for k in range(3)], 1)


def push_out(P, solids, r, free=None):
    """Move every point that is nearer than r to a solid (or inside it) out along the surface normal."""
    for i in range(len(P)):
        if free is not None and not free[i]:
            continue
        for t in solids:
            p = Vector(P[i])
            co, no, _, d = t.find_nearest(p, 0.06)
            if co is None:
                continue
            v = p - co
            if v.dot(no) < 0:      # inside
                P[i] = co + no * r
            elif d < r:
                P[i] = co + (v / d if d > 1e-6 else no) * r
    return P


def tighten(P, wood, cords, r, n=72, rounds=260, pins=(), closed=True):
    """Pull the closed line P taut. wood, cords: BVH trees of the timber and of the turns already laid; r: cord radius.
    pins: indices (of the resampled line) that stay where they are."""
    P = push_out(resample(P, n, closed), list(wood) + list(cords), r)
    move = np.ones(n, bool)
    move[list(pins)] = False
    if not closed:
        move[[0, -1]] = False
    for k in range(rounds):
        M = (np.roll(P, 1, 0) + np.roll(P, -1, 0)) / 2
        P = np.where(move[:, None], P + (0.85 if k < rounds - 12 else 0.4) * (M - P), P)
        push_out(P, wood, r * SINK, move)
        if cords:
            push_out(P, cords, r * 1.90, move)   # r of this cord + nearly r of the other's: they touch
    return P


def thin(P, tol=0.0007, closed=True):
    """Leave out points on (nearly) straight stretches: most triangles of a taut cord are needed in its bends only."""
    P = [Vector(p) for p in P]
    keep, i, n = [0], 0, len(P)
    while i < n - 1:
        j = i + 1
        while j + 1 <= n - 1 and j + 1 - i <= 9:
            a, b = P[i], P[j + 1]
            d = (b - a).normalized()
            if max(((P[m] - a) - d * (P[m] - a).dot(d)).length for m in range(i + 1, j + 1)) > tol:
                break
            j += 1
        keep.append(j)
        i = j
    if closed and len(keep) > 8 and keep[-1] == n - 1 and (P[-1] - P[0]).length < 0.004:
        keep.pop()
    return [P[k] for k in keep]


class Lash:
    """Collects the turns of one joint: every turn becomes an obstacle for the next one."""

    def __init__(self, name, solids, r=0.005, seed=0, mat=None, cords=()):
        self.name, self.wood, self.r, self.seed, self.mat = name, list(solids), r, seed, mat
        self.cords, self.out, self.k = list(cords), [], 0

    def turn(self, P, n=72, rounds=260, pins=(), tag='T'):
        P = tighten(P, self.wood, self.cords, self.r, n, rounds, pins)
        o = cord(f'{self.name}_{tag}{self.k}', thin(P), self.r, sides=6, closed=True, mat=self.mat, twist_seed=self.seed + self.k)
        self.k += 1
        self.out.append(o); self.cords.append(tree(o))
        return P

    def knot(self, at, out, down=(0, 0, -1), tail=(0.022, 0.036)):
        """An overhand knot at `at` on the cords; `out`: direction away from the wood. Its two tails drop onto the wood."""
        rnd = random.Random(self.seed + 77)
        r, at, out, down = self.r, Vector(at), Vector(out).normalized(), Vector(down).normalized()
        side = out.cross(down).normalized()
        K = []
        for i in range(27):   # a trefoil squeezed flat: what an overhand knot looks like from outside
            q = TAU * i / 27
            a, b = math.sin(q) + 2 * math.sin(2 * q), math.cos(q) - 2 * math.cos(2 * q)
            K.append(at + (side * a * 0.72 + down * b * 0.62) * r * 0.95 + out * r * (0.55 + 0.75 * -math.sin(3 * q)))
        self.out.append(cord(f'{self.name}_Knot', K, r * 0.92, sides=6, closed=True, mat=self.mat, twist_seed=self.seed + 5))
        kt = [tree(self.out[-1])]
        for s in (-1, 1):
            L, m = rnd.uniform(*tail), 8
            p = at + side * s * r * 1.2 + down * r * 1.1 + out * r * 0.5
            d, T = (side * s * rnd.uniform(0.5, 0.9) + down * 0.7 + out * 0.25).normalized(), [p]
            for i in range(1, m):
                d = (d * 0.72 + (down + side * s * 0.12 - out * 0.10) * 0.28).normalized()
                T.append(T[-1] + d * L / (m - 1))
            T = np.array([tuple(v) for v in T])
            push_out(T[2:], self.wood, r * 0.95)
            push_out(T[2:], self.cords, r * 1.6)
            T[1:-1] = (T[:-2] + 2 * T[1:-1] + T[2:]) / 4
            self.out.append(cord(f'{self.name}_Tail{"ab"[s > 0]}', [Vector(p) for p in T], r * 0.88, sides=6, mat=self.mat, twist_seed=self.seed + 9 + s))
        return self.out


def _arc(c, u, v, r, a0, a1, m=9):
    c, u, v = Vector(c), Vector(u), Vector(v)
    return [tuple(c + (u * math.cos(a) + v * math.sin(a)) * r) for a in (math.radians(a0 + (a1 - a0) * i / (m - 1)) for i in range(m))]


def square(name, post_at, post_ax, post_r, rail_at, rail_ax, rail_r, solids, turns=3, wraps=2, r=0.005, seed=0, mat=None, cords=(), knot=True):
    """Square lashing of two crossing round members that touch. post_at, rail_at: points on the axes at the crossing.
    wraps: frapping turns between the two members; they draw the turns into the corner between post and rail, so these
    hug both timbers instead of bridging the corner."""
    A, B = Vector(post_at), Vector(rail_at)
    ea, eb = Vector(post_ax).normalized(), Vector(rail_ax).normalized()
    d = (B - A); d = (d - ea * d.dot(ea) - eb * d.dot(eb)).normalized()
    L = Lash(name, solids, r, seed, mat, cords)
    m = A + d * (post_r + ((B - A).dot(d) - post_r - rail_r) / 2)   # where they touch
    a0, b0 = math.sqrt(2 * rail_r * r + r * r) * 1.04, math.sqrt(2 * post_r * r + r * r) * 1.04
    n = 88
    for k in range(turns):
        c = r * (1.05 + 2.0 * k)
        h, s = rail_r * 0.80 + c, post_r * 0.80 + c
        g = 1.55 * r * k
        pin = [m + ea * (sa * (a0 + g)) + eb * (sb * (b0 + g)) for sa, sb in ((1, -1), (-1, -1), (-1, 1), (1, 1))]
        P = (_arc(A + ea * h, eb, -d, post_r + r * 1.3, 0, 180) + [tuple(pin[0])] + _arc(B - eb * s, ea, d, rail_r + r * 1.3, 0, 180) + [tuple(pin[1])]
             + _arc(A - ea * h, -eb, -d, post_r + r * 1.3, 0, 180) + [tuple(pin[2])] + _arc(B + eb * s, -ea, d, rail_r + r * 1.3, 0, 180) + [tuple(pin[3])])
        R = resample(P, n)
        at = [int(np.argmin(np.linalg.norm(R - np.array(tuple(q)), axis=1))) for q in pin] if wraps else ()
        T = L.turn(P, n=n, rounds=150, pins=at)
        rel = [(Vector(p) - B) for p in T]
        for sg in (-1, 1):
            assert any(v.dot(d) > rail_r * 0.8 and v.dot(eb) * sg > 0 for v in rel), f'{name}: turn {k} slipped off the rail'
    g = 1.55 * r * (turns - 1)
    for k in range(wraps):
        o = d * ((k - (wraps - 1) / 2) * 2.0 * r)
        x, y = a0 + g + 2.6 * r, b0 + g + 2.6 * r
        P = [tuple(m + o + ea * x * math.copysign(abs(math.cos(q)) ** 0.6, math.cos(q)) + eb * y * math.copysign(abs(math.sin(q)) ** 0.6, math.sin(q))) for q in [TAU * i / 40 for i in range(40)]]
        L.turn(P, n=60, rounds=60, tag='W')
    if knot:
        s = post_r * 0.80 + r * (1.05 + 2.0 * (turns - 1) / 2)
        L.knot(B + d * (rail_r + r * 1.9) + eb * s * (1 if seed % 2 else -1), d)
    return L


def over_peg(name, beam_at, beam_ax, beam_r, post_r, peg_at, peg_r, up, side, solids, turns=2, r=0.005, seed=0, mat=None, cords=(), knot=True):
    """Turns over a beam on one side of the post and under a peg on the other. beam_at: on the beam's axis where the
    first turn crosses it; peg_at: on the peg's axis where the first turn passes under it; beam_ax points away from
    the post at beam_at; side: horizontal direction of the face of the post that gets the knot."""
    ax, up, side = Vector(beam_ax).normalized(), Vector(up).normalized(), Vector(side).normalized()
    L = Lash(name, solids, r, seed, mat, cords)
    for k in range(turns):
        o = ax * (2.05 * r * k)
        a, b = Vector(beam_at) + o, Vector(peg_at) - o
        m = (a + b) / 2
        w = max(post_r, beam_r) + r * 3.4
        P = (_arc(a, side, up, beam_r + r * 1.4, 0, 180) + [tuple(m - side * w)] + _arc(b, -side, -up, peg_r + r * 1.3, 0, 180)
             + [tuple(m + side * w)])
        L.turn(P, n=84, rounds=300)
    if knot:
        m = (Vector(beam_at) + Vector(peg_at)) / 2
        t = L.cords[-1].find_nearest(m + side * (post_r + 0.03))
        L.knot(t[0] + side * r * 0.5, side)
    return L


def cinch(name, a, ra, b, rb, ax, solids, turns=3, wraps=2, r=0.005, seed=0, mat=None, cords=(), knot=True, beside=()):
    """Turns round two parallel members (axis points a above and b below, direction ax), pinched together half way.
    beside: solids next to the joint that only the pinching turns could touch (the turns themselves clear them)."""
    a, b, ax = Vector(a), Vector(b), Vector(ax).normalized()
    up = (a - b).normalized()
    s = ax.cross(up).normalized()
    m = b + up * ((rb + ((a - b).length - ra)) / 2)
    L = Lash(name, solids, r, seed, mat, cords)
    n = 72
    for k in range(turns):
        o = ax * ((k - (turns - 1) / 2) * 2.05 * r)
        P = [tuple(m + s * r * 1.06 + o)] + _arc(a + o, s, up, ra + r * 1.3, -20, 200, 15) + [tuple(m - s * r * 1.06 + o)] + _arc(b + o, -s, -up, rb + r * 1.3, -20, 200, 15)
        R = resample(P, n)
        i = int(np.argmin(np.linalg.norm(R - np.array(tuple(m - s * r * 1.06 + o)), axis=1)))
        L.turn(P, n=n, rounds=200, pins=(0, i))
    hx, hs = turns * 1.03 * r + r, 2.06 * r + r
    L.wood += list(beside)
    for k in range(wraps):
        o = up * ((k - (wraps - 1) / 2) * 2.0 * r)
        P = [tuple(m + o + ax * hx * math.copysign(abs(math.cos(q)) ** 0.7, math.cos(q)) + s * hs * math.copysign(abs(math.sin(q)) ** 0.7, math.sin(q))) for q in [TAU * i / 32 for i in range(32)]]
        L.turn(P, n=40, rounds=25, tag='W')
    if knot:
        f = s if s.y < 0 or (abs(s.y) < 0.1 and s.x < 0) else -s
        f = f if seed % 3 else -f
        L.knot(m + f * (hs + r * 0.9), f)
    return L


def collar(name, at, ax, rad, solids, turns=3, r=0.005, seed=0, mat=None, cords=(), knot=None):
    """Turns side by side round one member; knot: direction of the side that carries the knot, or None."""
    at, ax = Vector(at), Vector(ax).normalized()
    ref = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
    u = ref.cross(ax).normalized(); v = ax.cross(u)
    L = Lash(name, solids, r, seed, mat, cords)
    for k in range(turns):
        o = ax * ((k - (turns - 1) / 2) * 2.05 * r)
        L.turn(_arc(at + o, u, v, rad + r * 1.3, 0, 345, 24), n=48, rounds=40)
    if knot:
        k = Vector(knot).normalized()
        L.knot(at + k * (rad + 1.9 * r), k)
    return L
