"""What the grocery's jars, parcels, baskets and trays have in common: brown glaze, soft paper boxes, a cloth tied over a mouth, round lids, and
heaps of things that were really dropped into their basket (rigid bodies, kept in qn5_heaps.json)."""
from math import sin, cos, pi, hypot, exp
from pathlib import Path
import json
import random
import bpy
from mathutils import Matrix, noise
import qn5_kit as K
from qn5_kit import V, P, G, F, S
import qn5_mats as MM
import gd30

STORE = Path(__file__).with_name('qn5_heaps.json')


# ------------------------------------------------------------------ materials
def glaze(name, base=(.046, .019, .010), amber=(.205, .092, .030), clay=(.225, .140, .083), foot=.05, H=.30, runs=.75, mottle=.4, rough=.20, oil=None, dust=.45):
    """Brown iron glaze that ran in the kiln: amber streaks, thin and pale at the lip ('wear'), bare clay at the foot where it was held for dipping.
    oil = (x, half width, top, bottom): what was spilled down the front."""
    m, N, L, B, M = MM.start(name)
    P_, px, py, pz = MM.pos(N, L)
    t = S.pbr(N, L, 'GlazedTerracotta001', S.box_vec(N, L, .30), box=True, blend=.3, keys=('Color', 'Displacement'))
    nz = lambda sc, d=5, r=.62, st=None: F._nz(N, L, sc, detail=d, rough=r, stretch=st, vec=P_) if st else F._nz(N, L, sc, detail=d, rough=r, vec=P_)
    k = 1 / (H * 3.4)                                                                          # streaks as wide for a small jug as they look on a big one
    c = F._mix(N, L, F._mask(N, L, nz(10 * k + 4), .36, .66), base, MM.mul(N, L, base, (2.1, 1.9, 1.7)))
    r1 = nz(1.0, 4, .55, (24 * k + 8, 24 * k + 8, 1.5 * k + .5)); r2 = nz(1.0, 4, .6, (60 * k + 14, 60 * k + 14, 3.0 * k + 1))
    fall = F._mask(N, L, M('ADD', M('SUBTRACT', H * .86, pz), M('MULTIPLY', nz(7, 3), H * .2)), H * .05, H * .22)
    run = M('MULTIPLY', M('MAXIMUM', F._mask(N, L, r1, .56, .66), M('MULTIPLY', F._mask(N, L, r2, .60, .68), .7)), fall)
    c = F._mix(N, L, M('MULTIPLY', run, runs), c, amber)
    c = F._mix(N, L, M('MULTIPLY', F._mask(N, L, nz(22 * k + 6, 7, .72), .54, .64), mottle), c, MM.mul(N, L, amber, (.62, .60, .58)))
    c = F._mix(N, L, M('MULTIPLY', F._mask(N, L, nz(210, 2, .5), .66, .72), .55), c, MM.mul(N, L, amber, (1.1, .95, .8)))      # iron spots
    c = F._mix(N, L, M('MULTIPLY', MM.attr(N, 'wear'), .75), c, MM.mul(N, L, amber, (1.25, 1.1, 1.0)))
    line = M('MULTIPLY', M('ADD', .45, M('MULTIPLY', nz(1.0, 3, .5, (17 * k + 6, 17 * k + 6, .4)), 1.15)), foot)
    d = M('SUBTRACT', pz, line)
    on = F._mask(N, L, d, -.0008, .0012)
    thick = M('MULTIPLY', on, M('SUBTRACT', 1.0, F._mask(N, L, d, .0, foot * .30)))
    c = F._mix(N, L, M('MULTIPLY', thick, .65), c, MM.mul(N, L, base, (.75, .75, .8)))
    cl = MM.times(N, L, clay, MM.grey(N, L, t['Color'], 'GlazedTerracotta001', .5, 1.6, .9))
    cl = MM.mul(N, L, cl, F._ramp(N, L, nz(26, 6, .68), [(.32, (.60, .54, .48)), (.55, (1, 1, 1)), (.72, (1.18, 1.15, 1.10))]))
    cl = F._mix(N, L, M('MULTIPLY', M('SUBTRACT', 1.0, F._mask(N, L, M('SUBTRACT', pz, M('MULTIPLY', nz(20), foot * .5)), 0, foot * .30)), .6), cl, MM.mul(N, L, cl, (.45, .40, .36)))
    c = F._mix(N, L, on, cl, c)
    ro = M('ADD', rough, M('MULTIPLY', F._mask(N, L, nz(13, 6, .68), .42, .70), .30))
    if oil:
        x0, hw, z1, z0 = oil
        w = M('ADD', M('ABSOLUTE', M('SUBTRACT', px, M('ADD', x0, M('MULTIPLY', M('SUBTRACT', nz(1.0, 3, .5, (.1, .1, 9)), .5), .05)))), M('MULTIPLY', nz(1.0, 3, .5, (55, 55, 2)), hw * .8))
        o = M('MULTIPLY', M('SUBTRACT', 1.0, F._mask(N, L, w, hw * .95, hw * 1.15)), M('LESS_THAN', py, 0.0))
        o = M('MULTIPLY', o, M('MULTIPLY', F._mask(N, L, M('SUBTRACT', pz, M('MULTIPLY', nz(1.0, 3, .6, (70, 70, .1)), (z1 - z0) * .9)), z0 * .55, z0 * .55 + .012), M('LESS_THAN', pz, z1)))
        c = F._mix(N, L, M('MULTIPLY', o, .80), c, (.012, .007, .004)); ro = M('ADD', M('MULTIPLY', ro, M('SUBTRACT', 1.0, o)), M('MULTIPLY', o, .08))
    c = MM.settle(N, L, c, dust, 0)
    L.new(c, B.inputs['Base Color'])
    L.new(M('ADD', M('MULTIPLY', ro, on), M('MULTIPLY', M('SUBTRACT', 1.0, on), .88)), B.inputs['Roughness'])
    h = M('ADD', M('MULTIPLY', nz(1.0, 2, .5, (.02, .02, 46 * k + 50)), .8), M('ADD', M('MULTIPLY', run, .45), M('MULTIPLY', on, .8)))
    h = M('ADD', h, M('MULTIPLY', S.to_fac(N, L, t['Displacement']), .5))
    L.new(F._bump(N, L, h, strength=.9, dist=.0010), B.inputs['Normal'])
    return m


def edged(m, k=620.0, lo=(.46, .38, .30), hi=(1.12, 1.10, 1.08)):
    """Paper in a pile: on the sides ('cut' = 1) the edges of the single sheets."""
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    c = B.inputs['Base Color'].links[0].from_socket
    P_, px, py, pz = MM.pos(N, L)
    n = F._nz(N, L, 1.0, detail=3, rough=.6, stretch=(7, 7, k), vec=P_)
    q = F._mix(N, L, MM.attr(N, 'cut'), (1, 1, 1), F._ramp(N, L, n, [(.36, lo), (.52, (1, 1, 1)), (.68, hi)]))
    c = F._mix(N, L, 1.0, c, q, 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    return m


def red_paper(name):
    return MM.skin(name, (.330, .050, .038), (.215, .034, .026), .35, 30., 0, .86, .0006, .2, blot=.35)


def shroom(name='Mushroom'):
    """Dried black mushrooms: brown-black caps cracked into pale stars; 'wear' = the gills and the stalk."""
    m, N, L, B, M = MM.start(name)
    uvo, u, v = MM.uvs(N, L)
    P_, px, py, pz = MM.pos(N, L)
    n1 = F._nz(N, L, 46.0, detail=6, rough=.66, vec=P_)
    c = F._mix(N, L, F._mask(N, L, n1, .38, .64), (.040, .023, .015), (.098, .056, .033))
    w = N.new('ShaderNodeTexVoronoi'); w.feature = 'DISTANCE_TO_EDGE'; w.inputs['Scale'].default_value = 62.0
    q = N.new('ShaderNodeVectorMath'); q.operation = 'ADD'; L.new(P_, q.inputs[0])
    z = N.new('ShaderNodeVectorMath'); z.operation = 'SCALE'; z.inputs['Scale'].default_value = .012
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 70.0; L.new(P_, n2.inputs['Vector']); L.new(n2.outputs['Color'], z.inputs[0]); L.new(z.outputs[0], q.inputs[1])
    L.new(q.outputs[0], w.inputs['Vector'])
    cr = M('MULTIPLY', M('SUBTRACT', 1.0, F._mask(N, L, w.outputs['Distance'], .025, .085)), F._mask(N, L, F._nz(N, L, 24.0, detail=3, vec=P_), .40, .52))
    c = F._mix(N, L, M('MULTIPLY', cr, .85), c, (.330, .225, .135))
    g = F._nz(N, L, 1.0, detail=3, rough=.5, vec=MM.vec(N, L, M('MULTIPLY', u, 560.0), M('MULTIPLY', v, 8.0)))
    gl = F._ramp(N, L, g, [(.36, (.135, .078, .040)), (.56, (.360, .240, .130)), (.72, (.460, .330, .195))])
    c = F._mix(N, L, MM.attr(N, 'wear'), c, gl)
    c = MM.mul(N, L, c, F._ramp(N, L, MM.attr(N, 'tv'), [(0.0, (.72, .70, .68)), (1.0, (1.3, 1.28, 1.22))]))
    L.new(MM.settle(N, L, c, .15, 0), B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .78
    h = M('ADD', M('MULTIPLY', n1, .6), M('ADD', M('MULTIPLY', cr, -.7), M('MULTIPLY', M('MULTIPLY', g, MM.attr(N, 'wear')), 1.2)))
    L.new(F._bump(N, L, h, strength=1.0, dist=.0022), B.inputs['Normal'])
    return m


def husk(name='Peanut'):
    """Peanut shells: straw brown, ribs along, little hollows between them. GrainUV: u round, v along, in metres."""
    m, N, L, B, M = MM.start(name)
    uvo, u, v = MM.uvs(N, L)
    P_, px, py, pz = MM.pos(N, L)
    a, b = M('SINE', M('MULTIPLY', u, 2 * pi / .0044)), M('SINE', M('ADD', M('MULTIPLY', v, 2 * pi / .0052), M('MULTIPLY', M('FLOOR', M('DIVIDE', u, .0022)), pi)))
    net = M('MAXIMUM', F._mask(N, L, a, .0, .9), M('MULTIPLY', F._mask(N, L, b, .35, .95), .8))
    n1 = F._nz(N, L, 60.0, detail=5, rough=.65, vec=P_)
    c = F._mix(N, L, F._mask(N, L, n1, .36, .66), (.400, .268, .136), (.265, .160, .076))
    c = F._mix(N, L, M('MULTIPLY', M('SUBTRACT', 1.0, net), .62), c, MM.mul(N, L, c, (.50, .42, .34)))
    c = MM.mul(N, L, c, F._ramp(N, L, MM.attr(N, 'tv'), [(0.0, (.72, .68, .62)), (1.0, (1.28, 1.25, 1.18))]))
    L.new(MM.settle(N, L, c, .1, 0), B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .80
    L.new(F._bump(N, L, M('ADD', net, M('MULTIPLY', n1, .4)), strength=1.0, dist=.0014), B.inputs['Normal'])
    return m


# ------------------------------------------------------------------ shapes
def jar(b, prof, seg, rows, seed, rim=None, oval=.006, tv=.5, at=(0, 0), small_in=.35):
    """prof [(r, z)]: up the outside, over the lip and down inside as far as one sees. rim: height above which the glaze is thin."""
    w = lambda a, r, z: (r * (1 + oval * cos(2 * a + seed) + .004 * noise.noise(V((cos(a), sin(a), z * 9 + seed)))), z)
    K.turned(b, prof, seg, rows, None, w, tv=tv, center=at, wear=(lambda r, z: max(0.0, min(1.0, (z - rim) / .006))) if rim else None)
    K.disc(b, prof[0][0], prof[0][1], seg, 1.0, up=False, center=at, warp=w, small=.3)


def soft(b, half, M, seed, st=(3, 3, 2), rr=.006, amp=.0022, freq=9.0, tv=.5, edge=None, small=1.0, sag=0.0, side=0.0, hide=(), wear=0.0, fold=None):
    """A box with soft, a little crumpled corners (a parcel, a folded cloth): its corners are shared, every side has its own place in the atlas.
    half: half its size, M: where it goes, st: cells between the roundings, side: 'cut' on the upright sides."""
    hx = V(half); rr = min(rr, *(.999 * q for q in half))
    axis = []
    for k in range(3):
        h, n = hx[k], st[k]
        i = h - rr
        axis.append([-h, -h + rr * .32, -i] + [-i + 2 * i * q / n for q in range(1, n)] + [i, h - rr * .32, h])
    idx = {}
    def at(key):
        if key not in idx:
            p = V([axis[k][key[k]] for k in range(3)])
            c = V([max(-(hx[k] - rr), min(hx[k] - rr, p[k])) for k in range(3)])
            d = p - c
            if fold:                                                                          # some sides stay square (cut edges), others are folds
                d = V([d[k] for k in range(3)])
            n = d.normalized() if d.length else V((0, 0, 1))
            p = c + n * rr if d.length > 1e-9 else p
            q = p * freq + V((seed * 3.1, seed * 1.7, 0))
            p = p + n * (amp * noise.noise(q) * 1.6 + amp * .5 * noise.noise(q * 3.1))
            p.z -= sag * max(0.0, (p.x / hx.x) ** 2)
            p.x += amp * 1.2 * noise.noise(q * .5 + V((9, 0, 0))); p.y += amp * 1.2 * noise.noise(q * .5 + V((0, 9, 0)))
            idx[key] = b.vert(M @ p, tv, wear * (len([1 for k in range(3) if key[k] in (1, 2, len(axis[k]) - 2, len(axis[k]) - 3)]) > 1), edge if edge is not None else 1.0, cut=side if abs(n.z) < .7 else 0.0)
        return idx[key]
    N_ = [len(a) - 1 for a in axis]
    off = {(2, 1): (0, 0), (2, 0): (2.2 * hx.x + .02, 0), (1, 0): (0, -(hx.y + hx.z) - .02), (1, 1): (2.2 * hx.x + .02, -(hx.y + hx.z) - .02), (0, 0): (4.5 * hx.x + .05, 0), (0, 1): (4.5 * hx.x + 2.3 * hx.z + .07, 0)}
    for ax in range(3):
        u, v = [(1, 2), (0, 2), (0, 1)][ax]
        for s in (0, 1):
            if (ax, s) in hide:
                continue
            ou, ov = off[(ax, s)]
            for i in range(N_[u]):
                for j in range(N_[v]):
                    q = []
                    for a, c in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        key = [0, 0, 0]; key[ax] = N_[ax] * s; key[u] = a; key[v] = c
                        q.append(tuple(key))
                    g = [(axis[u][k[u]], axis[v][k[v]]) for k in q]
                    bu = [(x + ou, y + ov) if ax else (y + ou, x + ov) for x, y in g]
                    gu = [(x + ou + seed * .37, y + ov + seed * .21) for x, y in g]
                    f = [at(k) for k in q]
                    flip = (ax == 1) ^ (s == 0)
                    b.face(f[::-1] if flip else f, gu[::-1] if flip else gu, buv=bu[::-1] if flip else bu, small=small)


def round_rect(hx, hz, r, n=3):
    """The way a cord takes round a parcel, as (x, z), starting under the middle."""
    out = []
    for cx, cz, a0 in ((hx - r, -hz + r, -pi / 2), (hx - r, hz - r, 0), (-hx + r, hz - r, pi / 2), (-hx + r, -hz + r, pi)):
        out += [(cx + r * cos(a0 + pi / 2 * k / n), cz + r * sin(a0 + pi / 2 * k / n)) for k in range(n + 1)]
    return out


def tie_up(t, half, M, seed, r=.0022, bow=True):
    """Cord crosswise round a parcel, knotted on top."""
    h = V(half)
    for ax, e in ((0, .0), (1, .0)):
        pl = round_rect(h[ax] + r * .8, h.z + r * (.8 + .9 * ax), .006)
        pts = []
        for (x0, z0), (x1, z1) in zip(pl, pl[1:] + pl[:1]):
            n = 1 if hypot(x1 - x0, z1 - z0) < .02 else 4
            pts += [(x0 + (x1 - x0) * k / n, z0 + (z1 - z0) * k / n) for k in range(n)]
        w = .003 * sin(seed + ax * 2)
        q = [V((x, w + .0014 * sin(k + seed), z)) if ax == 0 else V((-w + .0014 * sin(k * 1.3 + seed), x, z)) for k, (x, z) in enumerate(pts)]
        K.rope(t, [M @ p for p in q], r, 5, .5, close=True)
    c = V((0, 0, h.z + r * 2.4))
    R = M.to_3x3()
    gd30.knot(t, M @ c, R @ V((0, -1, .2)), seed, r * 1.9)
    rng = random.Random(seed)
    for s in (-1, 1):
        if bow:
            a = [V((0, 0, 0)), V((s * .012, -.006, .006)), V((s * .030, -.012, .004)), V((s * .034, -.002, .002)), V((s * .020, .004, .003)), V((0, 0, .001))]
            K.rope(t, [M @ (c + p) for p in P.smooth_line(a, 3)], r * .9, 5, .55)
        e = [V((0, 0, 0)), V((s * .012, .008, .003)), V((s * (.030 + .012 * rng.random()), .018, -.001 - r)), V((s * (.046 + .016 * rng.random()), .022 + .01 * rng.random(), -r * 1.3))]
        K.rope(t, [M @ (c + p) for p in P.smooth_line(e, 3)], lambda q: r * .85 * (1 - .3 * q), 5, .5, caps=True)


def cap(name, mat, r0, zt, rn, zn, half, seed, pleats=9, flare=.60, at=(0, 0), dome=.004, thick=.0012, body=None):
    """A square cloth over a mouth (radius r0, height zt), drawn in round the neck (rn at zn); what hangs below the tie stands out in folds.
    body: the jar's profile [(r, z)] upward, which the cloth lies on."""
    def skin_(z):
        q = [x for x in body if x[1] <= zn + .02]
        for a, c in zip(q, q[1:]):
            if a[1] <= z <= c[1]:
                return a[0] + (c[0] - a[0]) * (z - a[1]) / max(1e-6, c[1] - a[1])
        return q[0][0] if z < q[0][1] else q[-1][0]
    b, seg = K.buf(), 80
    top = [.18, .40, .62, .82, .95]
    l0 = r0; l1 = l0 + .006; l2 = l1 + hypot(r0 + .004 - rn, zt - .006 - zn)
    ph = random.Random(seed).uniform(0, 6)
    def lim(a):
        q = a + ph
        return min(half / max(abs(cos(q)), abs(sin(q))), half * 1.34)
    rows = [('t', q) for q in top] + [('e', 0), ('e', 1)] + [('n', .5), ('n', 1)] + [('s', q) for q in (.12, .28, .48, .70, .88, 1.0)]
    nm = lambda a, f, s=0: noise.noise(V((cos(a) * f, sin(a) * f, seed * 1.7 + s)))
    def p(a, kind, q, inn=0.0):
        pl = cos(pleats * a + 1.6 * nm(a, 1.5) * 2)
        if kind == 't':
            r, z, l = r0 * q, zt + dome * (1 - q * q) + .0016 * nm(a, 1.5 * q, 3), r0 * q
        elif kind == 'e':
            r, z, l = (r0, zt - .0005, l0) if q == 0 else (r0 + .0035, zt - .006, l1)
        elif kind == 'n':
            r, z, l = r0 + .0035 + (rn - r0 - .0035) * q + .0022 * pl * q, zt - .006 + (zn - zt + .006) * q, l1 + (l2 - l1) * q
        else:
            s = (lim(a) - l2) * q
            sl = flare * (1 + .45 * nm(a, 1.2, 8)) + .25 * (1 - q)
            r, z, l = rn + .002 + s * sin(sl) * 1.05 + (.0022 + .0105 * q * min(1, s / .03)) * pl, zn - s * cos(sl) + .006 * q * sin(pleats * a + 1) * .6, l2 + s
            z += .004 * nm(a, 4, 5) * q
            if body:
                r = max(r, skin_(z) + .0055 + .003 * q)
        r -= inn
        return V((at[0] + r * cos(a), at[1] + r * sin(a), z)), l
    A = lambda i: 2 * pi * i / seg
    def lay(rs, inn, flip, sm, tv):
        fl = lambda i, j: (lambda l: (l * cos(A(i)), l * sin(A(i))))(p(A(i), *rs[j])[1])
        return K.grid(b, lambda i, j: p(A(i), *rs[j], inn)[0], seg, len(rs) - 1, lambda i, j: (fl(i, j)[0] + seed, fl(i, j)[1]), lambda i, j: (fl(i, j)[0] + (half * 3 if sm < 1 else 0), fl(i, j)[1]), tv, flip=flip, close=True, small=sm,
                      wear=lambda i, j: .8 if rs[j][0] == 'e' else (.35 if rs[j][0] == 's' and rs[j][1] == 1.0 else 0))
    ids = lay(rows, 0, True, 1.0, .5)
    c = b.vert((at[0], at[1], zt + dome), .5)
    for i in range(seg):
        f = (c, ids[i][0], ids[(i + 1) % seg][0])
        q = top[0] * r0
        g = [(seed, 0), (seed + q * cos(A(i)), q * sin(A(i))), (seed + q * cos(A(i + 1)), q * sin(A(i + 1)))]
        b.face(f, g, buv=[(x - seed, y) for x, y in g])
    lay(rows[8:], thick, False, .55, .4)
    o = b.obj(name, mat, 0)
    return o


def neck_cord(t, rn, zn, seed, r=.0024, turns=2, at=(0, 0), ln=.045):
    for k in range(turns):
        n = 30
        K.rope(t, [V((at[0] + (rn + .0045 + r * .5) * cos(2 * pi * i / n), at[1] + (rn + .0045 + r * .5) * sin(2 * pi * i / n), zn + (k - (turns - 1) / 2) * r * 2.0 + .0012 * sin(4 * pi * i / n + k))) for i in range(n)], r, 5, .5, close=True)
    a = -pi / 2 + .5 * sin(seed)
    d = V((cos(a), sin(a), 0))
    p = V((at[0], at[1], zn)) + d * (rn + .0045 + r * 2)
    gd30.knot(t, p, d, seed, r * 2.0)
    gd30.ends(t, p, d, seed, 2, ln, r * .8)


def roundlid(mat, r, z, t, widths, seed, turn=0.0, tilt=None, tv=None):
    """A round lid sawn from boards; tilt: (axis angle, angle)."""
    sm, y, out = sum(widths), -r, []
    R = Matrix.Translation(V((0, 0, z))) @ (Matrix.Rotation(tilt[1], 4, V((cos(tilt[0]), sin(tilt[0]), 0))) if tilt else Matrix()) @ Matrix.Rotation(turn, 4, 'Z')
    for i, w in enumerate(widths):
        y0, y1 = y + .0007, y + 2 * r * w / sm - .0007
        y += 2 * r * w / sm
        up = [(max(.010, (max(0, r * r - yy * yy)) ** .5), yy) for yy in [y0 + (y1 - y0) * j / 6 for j in range(7)]]
        loop = [V(p) for p in up] + [V((-x, yy)) for x, yy in up[::-1]]
        o = P.plank(f'Lid{seed}_{i}', mat, loop, t, lambda x, d, zz: V((x, zz, -d)), seed=seed * 3 + i, tv=(tv or (.35, .6, .45, .7))[i % 4], arris=.0030, grid=.04, warp=.0010, cup=.0008)
        o.data.transform(R)
        out.append(o)
    return out, R


def ladle(mat, name, L, R, deep, seed, thick=.0035):
    """A wooden ladle: bowl at the foot of the z axis, open to -y, the handle going up."""
    b = K.buf()
    seg, rows = 20, 6
    def q(i, j, off):
        a, t = 2 * pi * i / seg, .04 + .96 * j / rows
        rr = (R - off) * sin(t * pi / 2)
        return V((rr * cos(a), (deep - off) * cos(t * pi / 2), rr * 1.12 * sin(a)))
    guv = lambda o: (lambda i, j: (q(i, j, 0).z + o, q(i, j, 0).x + o))
    lp = lambda o: (lambda i, j: ((.04 + .96 * j / rows) * R * 1.45 * cos(2 * pi * i / seg) + o, (.04 + .96 * j / rows) * R * 1.45 * sin(2 * pi * i / seg)))
    wr = lambda i, j: .8 if j == rows else .25
    A = K.grid(b, lambda i, j: q(i, j, 0), seg, rows, guv(0), lp(0), .5, close=True, wear=wr)
    C = K.grid(b, lambda i, j: q(i, j, thick), seg, rows, guv(.3), lp(R * 3.2), .45, flip=True, close=True, wear=wr)
    for i in range(seg):
        i2 = (i + 1) % seg
        b.face((A[i][rows], A[i2][rows], C[i2][rows], C[i][rows]), [(i * .01, 0), (i * .01 + .01, 0), (i * .01 + .01, .004), (i * .01, .004)], buv=[(i * .01, R * 1.7), (i * .01 + .01, R * 1.7), (i * .01 + .01, R * 1.7 + .004), (i * .01, R * 1.7 + .004)])
    for g, f in ((A, False), (C, True)):
        r = [g[i][0] for i in range(seg)]
        r = r if f else r[::-1]
        b.face(r, [(b.v[i][2], b.v[i][0]) for i in r], buv=[(b.v[i][0] + (R * 3.2 if f else 0), b.v[i][2]) for i in r])
    o = P.outward(b.obj(name, mat, 50))
    h = K.timber(name + 'H', mat, [tuple(p) for p in P.smooth_line([V((0, thick * .4, R * 1.05)), V((.001, .002, R * 1.9)), V((.002, .008 * deep / .03, L * .6)), V((0, .004, L))], 3)], .0135, .0105, up=V((0, 1, 0)), ch=.004, seg=.06, seed=seed, tv=.5, rough=.0008, corner=2, wear=lambda p: .6)
    return [o, h]


def spindle(b, prof, seg, rows, seed, am=.10, f=(1.0, 1.0), bow=0.0, wear=None, tv=.5, ribs=0.0):
    """A closed turned thing lying ready round the origin: prof [(r, z)] from above down."""
    pts, ln = K.spline(prof, rows)
    zc = (pts[0][1] + pts[-1][1]) / 2
    rm = max(r for r, _ in pts)
    def fn(i, j):
        a = 2 * pi * i / seg
        r, z = pts[j]
        r *= 1 + am * noise.noise(V((cos(a) * 1.6, sin(a) * 1.6, z / rm * 1.3 + seed * 5))) + ribs * cos(5 * a + seed + z / rm)
        return V((r * cos(a) * f[0] + bow * ((z - zc) / (pts[0][1] - zc)) ** 2, r * sin(a) * f[1], z - zc + am * .25 * r * noise.noise(V((cos(a) * 1.3, sin(a) * 1.3, seed + 3)))))
    K.grid(b, fn, seg, rows, lambda i, j: (2 * pi * rm * i / seg, ln * j / rows), lambda i, j: (2 * pi * rm * i / seg, ln * j / rows), tv, flip=True, close=True, wear=(lambda i, j: wear(j / rows)) if wear else None)


# ------------------------------------------------------------------ heaps
def pile(key, shapes, which, starts, still, frames=150, k=10.0):
    """Drop shapes[which[i]] from starts[i] onto the meshes `still`; returns where each came to rest. Worked out ten times as large (small bodies jitter)."""
    store = json.loads(STORE.read_text(encoding='utf-8')) if STORE.exists() else {}
    if key in store and len(store[key]) == len(which):
        return [Matrix([r[i:i + 4] for i in (0, 4, 8)] + [(0, 0, 0, 1)]) for r in store[key]]
    sc = bpy.context.scene
    Z = Matrix.Scale(k, 4)
    act, pas = [], []
    def dup(o):
        me = o.data.copy(); me.transform(Z); q = bpy.data.objects.new('sim', me); sc.collection.objects.link(q); return q
    for i, M in zip(which, starts):
        o = dup(shapes[i]); T = M.copy(); T.translation = M.translation * k; o.matrix_world = T; act.append(o)
    pas = [dup(o) for o in still]
    bpy.ops.rigidbody.world_add()
    w = sc.rigidbody_world; w.substeps_per_frame = 10; w.solver_iterations = 14; w.point_cache.frame_end = frames; w.time_scale = 1.6
    for grp, kind in ((act, 'ACTIVE'), (pas, 'PASSIVE')):
        for o in sc.objects:
            o.select_set(o in grp)
        bpy.context.view_layer.objects.active = grp[0]
        bpy.ops.rigidbody.objects_add(type=kind)
        for o in grp:
            r = o.rigid_body
            r.collision_shape = 'MESH' if kind == 'PASSIVE' else 'CONVEX_HULL'
            r.friction, r.restitution, r.use_margin, r.collision_margin = .85, 0.0, True, .006
            if kind == 'ACTIVE':
                r.mass, r.linear_damping, r.angular_damping = .4, .15, .50
    for f in range(1, frames + 1):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    res = []
    for o in act:
        M = o.evaluated_get(dg).matrix_world.copy(); M.translation = M.translation / k; res.append(M)
    sc.frame_set(1); bpy.ops.rigidbody.world_remove()
    for o in act + pas:
        bpy.data.objects.remove(o, do_unlink=True)
    store = json.loads(STORE.read_text(encoding='utf-8')) if STORE.exists() else {}
    store[key] = [[round(M[i][j], 5) for i in range(3) for j in range(4)] for M in res]
    STORE.write_text('{\n' + ',\n'.join(f' "{q}": [\n  ' + ',\n  '.join(json.dumps(r) for r in v) + '\n ]' for q, v in store.items()) + '\n}\n', encoding='utf-8')
    return res


def fill(key, shapes, n, still, r_in, z0, gap, seed, tilt=1.0, frames=150, keep=None):
    """n pieces dropped layer by layer inside a circle r_in from z0 up, those that fell out left out; the shapes themselves go where one sees them best."""
    rng = random.Random(seed)
    which, starts, z, i = [], [], z0, 0
    while i < n:
        pts = []
        rr = r_in * max(.45, 1 - .11 * len(set(round(m.translation.z, 4) for m in starts)))
        for _ in range(400):
            a, q = rng.uniform(0, 2 * pi), rr * rng.random() ** .5
            p = (q * cos(a), q * sin(a))
            if all(hypot(p[0] - u[0], p[1] - u[1]) > gap for u in pts):
                pts.append(p)
        for p in pts:
            if i >= n:
                break
            R = Matrix.Rotation(rng.uniform(0, 2 * pi), 4, 'Z') @ Matrix.Rotation(rng.gauss(0, tilt), 4, 'X') @ Matrix.Rotation(rng.gauss(0, tilt), 4, 'Y')
            which.append(i % len(shapes)); starts.append(Matrix.Translation(V((*p, z))) @ R); i += 1
        z += gap * .9
    res = pile(key, shapes, which, starts, still, frames)
    lim = keep or r_in * 1.15
    ok = [(w, M) for w, M in zip(which, res) if hypot(M.translation.x, M.translation.y) < lim and M.translation.z > -.02]
    out, home = [], {}
    for s in range(len(shapes)):                                                              # the original: the topmost one
        best = max((q for q in ok if q[0] == s), key=lambda q: q[1].translation.z)
        home[s] = best[1]
    for w, M in ok:
        if M is home[w]:
            continue
        o = K.clone(shapes[w], M); o['copy'] = 1; out.append(o)
    for s, o in enumerate(shapes):
        o.data.transform(home[s]); out.append(o)
    print('PILE', key, len(ok), 'of', n)
    return out
