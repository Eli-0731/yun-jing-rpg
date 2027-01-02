"""QN06: what grows in the ruined house, fifth round: tall grass and nettle-like weeds under the hole, creeping weeds along the walls, ferns, and vines over the
broken edge. References: art/references/QN06/plants-three-view-cand-1.png and ruin-r5-cand-2.png.
Leaves are cut to their outline (toothed, lobed), folded along the midrib and bent by their own weight; one sheet each, so the material draws both sides.
"""
from math import sin, cos, pi, hypot, exp
import random
import bpy
from mathutils import noise, Matrix
import qn5_kit as K
from qn5_kit import V, P, G, F, S
import qn5_mats as MM

ID = 'QN06'
REF = 'art/references/QN06/plants-three-view-cand-1.png'

# half outlines: (x in half widths, y in lengths, where the midrib is joined)
def toothed(n=6, peak=.34, tip=1.0, bite=.13):
    out = [(0, 0, 0)]
    w = lambda t: (sin(pi * min(1, t / (2 * peak))) if t < peak else cos(pi / 2 * ((t - peak) / (1 - peak)) ** 1.25)) ** .8
    for i in range(n):
        t = (i + .55) / (n + .35)
        out += [(w(t) * (1 - bite * .2), t + .035, t - .03), (w(t + .05) * (1 - bite * 1.9), t + .045, t + .05)]
    return out + [(0, tip, 1.0)]


OVATE = toothed()
LOBED = [(0, 0, 0), (.42, -.12, .01), (.86, .02, .05), (.66, .17, .16), (1.0, .46, .34), (.60, .48, .46), (.40, .74, .70), (0, 1.0, 1.0)]
HEART = [(0, 0, 0), (.45, -.14, .01), (.92, .04, .07), (1.0, .30, .25), (.78, .56, .50), (.36, .80, .76), (0, 1.0, 1.0)]
DRY = [(0, 0, 0), (.62, .14, .12), (1.0, .38, .36), (.72, .68, .66), (0, 1.0, 1.0)]
PINNA = [(0, 0, 0), (1.0, .10, .08), (.62, .24, .24), (.82, .34, .33), (.42, .52, .52), (.56, .62, .61), (0, 1.0, 1.0)]


def leaf_mat(name, mid=(.112, .195, .042), old=(.330, .270, .052), dead=(.190, .112, .050), vein=.55, rough=.52, nv=6.5):
    """Veins from the leaf's own coordinates; tv: 0 fresh, from .7 on yellow in patches, at 1 brown along the rim."""
    m, N, L, B, M = MM.start(name)
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'GrainUV'
    sp = N.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs[0], sp.inputs[0])
    fr = N.new('ShaderNodeMath'); fr.operation = 'FLOOR'; L.new(sp.outputs[1], fr.inputs[0])                   # which leaf: whole number, its own place in the noise
    v = M('SUBTRACT', sp.outputs[1], fr.outputs[0]); u = M('ABSOLUTE', sp.outputs[0])
    nz = lambda s, d=5, r=.6, st=None: F._nz(N, L, s, detail=d, rough=r, stretch=st, vec=uv.outputs[0])
    tv, edge = G.attr(N, 'tv'), G.attr(N, 'wear')
    sv = M('FRACT', M('MULTIPLY', M('ADD', M('SUBTRACT', v, M('MULTIPLY', u, .42)), 2.0), nv))
    side = M('SUBTRACT', 1.0, F._mask(N, L, M('ABSOLUTE', M('SUBTRACT', sv, .5)), .03, .11))
    rib = M('SUBTRACT', 1.0, F._mask(N, L, u, .018, .060))
    ve = M('MAXIMUM', rib, M('MULTIPLY', side, .62))
    c = MM.mul(N, L, mid, F._ramp(N, L, nz(3.2, 5), [(.32, (.72, .76, .70)), (.62, (1.25, 1.18, 1.12))]))
    c = MM.mul(N, L, c, F._ramp(N, L, tv, [(0.0, (.70, .80, .78)), (.5, (1.05, 1.05, 1.0)), (.75, (1.35, 1.22, 1.0))]))
    ye = F._mask(N, L, M('ADD', M('MULTIPLY', nz(2.3, 6, .66), .62), M('SUBTRACT', M('MULTIPLY', tv, 1.15), .62)), .46, .62)
    c = F._mix(N, L, ye, c, old)
    br = F._mask(N, L, M('ADD', M('ADD', M('MULTIPLY', nz(5.0, 6, .7), .50), M('MULTIPLY', edge, .20)), M('SUBTRACT', M('MULTIPLY', tv, .80), .55)), .42, .52)
    c = F._mix(N, L, br, c, dead)
    sp_ = F._mask(N, L, nz(17.0, 4, .6), .665, .70)
    c = F._mix(N, L, M('MULTIPLY', sp_, .55), c, dead)
    c = F._mix(N, L, M('MULTIPLY', ve, vein), c, MM.mul(N, L, c, (1.75, 1.55, 1.55)))
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = rough
    h = M('ADD', M('MULTIPLY', ve, -.7), M('MULTIPLY', nz(9.0, 4), .5))
    L.new(F._bump(N, L, h, strength=.55, dist=.0012), B.inputs['Normal'])
    return m


def stem_mat(name, lo=(.150, .102, .052), hi=(.150, .170, .052)):
    m, N, L, B, M = MM.start(name)
    P_ = N.new('ShaderNodeNewGeometry').outputs['Position']
    c = F._mix(N, L, G.attr(N, 'tv'), lo, hi)
    c = MM.mul(N, L, c, F._ramp(N, L, F._nz(N, L, 60., detail=4, vec=P_), [(.3, (.6, .6, .6)), (.65, (1.3, 1.25, 1.2))]))
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .78
    return m


class Leaves:
    """One outline over and over."""
    def __init__(s, shape):
        s.sh, s.b, s.n = shape, K.buf(), 0

    def add(s, p, d, up, ln, w, tv, droop=.5, cup=.25, seed=0, curl=0.0):
        """p base, d the way it grows, up roughly its upper side. droop: radians it bends down by its tip; cup: how far the halves fold up; curl rolls the rim."""
        b, sh = s.b, s.sh
        d, up = V(d).normalized(), V(up)
        sd = d.cross(up)
        if sd.length < 1e-4:
            sd = d.cross(V((.3, .9, .2)))
        sd.normalize()
        key = s.n * 2.0
        n_ = 8
        line = [V(p)]; nr = [sd.cross(d).normalized()]
        for i in range(n_):
            a = droop * ((i + .5) / n_)
            dd = Matrix.Rotation(-a, 3, sd) @ d
            line.append(line[-1] + dd * ln / n_); nr.append(sd.cross(dd).normalized())
        def at(t):
            k = max(0.0, min(n_ - 1e-6, t * n_)); i = int(k); f = k - i
            q = line[i].lerp(line[i + 1], f) if t >= 0 else line[0] + d * t * ln
            return q, nr[i].lerp(nr[i + 1], f).normalized()
        def side(x, y, t0):
            q, n1 = at(y)
            a = cup + curl * abs(x)
            wv = .10 * w * noise.noise(V((x * 1.3, y * 3.1, seed * 1.7 + 5)))
            return q + sd * (x * w * cos(a)) + n1 * (abs(x) * w * sin(a) + wv * abs(x))
        mids, L_, R_ = [], [], []
        for (x, y, ym) in sh:
            mids.append(b.vert(at(ym)[0], tv, 0.0))
            tip = x == 0
            L_.append(mids[-1] if tip else b.vert(side(-x, y, ym), tv, 1.0)); R_.append(mids[-1] if tip else b.vert(side(x, y, ym), tv, 1.0))
        m = len(sh)
        for S_, sg in ((L_, -1), (R_, 1)):
            for i in range(m - 1):
                a, c = sh[i], sh[i + 1]
                ids = [mids[i], S_[i], S_[i + 1], mids[i + 1]]
                g = [(0, a[2]), (sg * a[0], a[1]), (sg * c[0], c[1]), (0, c[2])]
                if a[0] == 0:
                    ids, g = [ids[0], ids[2], ids[3]], [g[0], g[2], g[3]]
                elif c[0] == 0:
                    ids, g = ids[:3], g[:3]
                if sg < 0:
                    ids, g = ids[::-1], g[::-1]
                b.face(ids, [(q[0], min(.985, max(.005, q[1] * .8 + .12)) + key) for q in g], buv=[(q[0] * w, q[1] * ln) for q in g])
        s.n += 1

    def obj(s, name, mat, units=28):
        o = s.b.obj(name, mat, 0)
        P.repeat(o, len(o.data.loops) // s.n, units)
        o['ao_min'] = .62
        return o


class Blades:
    def __init__(s, seg=6):
        s.b, s.n, s.seg = K.buf(), 0, seg

    def add(s, p, a, h, out, w, tv, seed=0, kink=0.0):
        """A grass blade from p: height h, leaning out (metres) the way a, its tip falling over."""
        b, n = s.b, s.seg
        d = V((cos(a), sin(a), 0)); sd = V((-d.y, d.x, 0))
        prev, ln = None, 0
        q = V(p)
        t0 = pi / 2 - .12 - .25 * noise.noise(V((seed * 3.1, 1, 0)))
        fall = out * (1 + .3 * noise.noise(V((seed * 2.3, 7, 0))))
        for i in range(n + 1):
            t = i / n
            an = t0 - fall * t ** 1.5 - (kink if t > .55 else 0)
            if i:
                q = q + (d * cos(an) + V((0, 0, sin(an)))) * (h / n); ln += h / n
            hw = w * (.55 + .9 * t if t < .4 else (1 - ((t - .4) / .6) ** 1.6) * .91) + .0002
            tw = .5 * noise.noise(V((seed * 1.7, t * 1.5, 3)))
            sx = sd * cos(tw) + V((0, 0, 1)) * sin(tw)
            r = (b.vert(q - sx * hw, tv, t), b.vert(q + sx * hw, tv, t))
            if prev:
                b.face((prev[0], prev[1], r[1], r[0]), buv=[(-w, ln - h / n), (w, ln - h / n), (w, ln), (-w, ln)])
            prev = r
        s.n += 1

    def tuft(s, rng, x, y, n, h, spread, lean=(0, 0), dry=.3, w=(.0035, .0060), out=(.5, 1.9), z=-.01):
        for _ in range(n):
            a = rng.uniform(0, 2 * pi); r = spread * rng.random() ** .6
            p = V((x + r * cos(a), y + r * sin(a), z))
            k = rng.random()
            dd = V((cos(a) + lean[0] + rng.gauss(0, .3), sin(a) + lean[1] + rng.gauss(0, .3), 0))
            old = rng.random() < dry
            s.add(p, __import__('math').atan2(dd.y, dd.x), h * (rng.uniform(.40, 1.1) if not old else rng.uniform(.3, .7)), rng.uniform(*out) * (1.25 if old else 1), rng.uniform(*w) * (1 - .3 * old), rng.uniform(.86, 1.0) if old else rng.uniform(0, .72), rng.randrange(10 ** 5) * .01, rng.uniform(.3, .9) if rng.random() < .12 else 0.0)

    def obj(s, name, mat, units=36):
        o = s.b.obj(name, mat, 0)
        P.repeat(o, len(o.data.loops) // s.n, units)
        o['ao_min'] = .55
        return o


def stem(b, pts, r0, r1, tv, sides=5):
    P.tube(b, pts, lambda t: r0 + (r1 - r0) * t, sides, tv)


def upright(rng, b, lv, x, y, h, lean, leaves=7, size=.105, tv=.35, sprigs=True):
    """A nettle-like weed: leaves in crossed pairs, biggest in the middle, the lowest yellowing, small shoots in their corners."""
    pts = P.smooth_line([V((x, y, -.01)), V((x + lean[0] * .25 * h, y + lean[1] * .25 * h, .35 * h)), V((x + lean[0] * .6 * h, y + lean[1] * .6 * h, .72 * h)), V((x + lean[0] * h, y + lean[1] * h, h))], 4)
    stem(b, pts, .0048 * (h / .7) ** .5, .0016, rng.uniform(.3, .8))
    a0 = rng.uniform(0, pi)
    def at(t):
        k = t * (len(pts) - 1); i = min(len(pts) - 2, int(k)); return pts[i].lerp(pts[i + 1], k - i), (pts[i + 1] - pts[i]).normalized()
    for i in range(leaves):
        t = .16 + .80 * (i / (leaves - 1)) ** .92
        p, ax = at(t)
        k = max(.30, sin(pi * min(1, .22 + .74 * t))) ** .7
        for q in (0, pi):
            if t < .3 and rng.random() < .35:
                continue
            a = a0 + i * pi / 2 + q + rng.gauss(0, .22)
            el = .35 + .55 * t + rng.gauss(0, .12)
            d = V((cos(a) * cos(el), sin(a) * cos(el), sin(el)))
            pe = .030 * k * rng.uniform(.8, 1.3)
            e = p + d * pe
            stem(b, [p, p.lerp(e, .5) + V((0, 0, .002)), e], .0015, .0010, .8, 3)
            ln = size * k * rng.uniform(.82, 1.15)
            old = max(0, .95 - t * 2.1) + rng.gauss(0, .10)
            lv.add(e, d, V((0, 0, 1)), ln, ln * .34, max(0, min(1, tv + .55 * old)), rng.uniform(.5, 1.25) + .5 * (t < .35), rng.uniform(.12, .45), rng.random() * 50)
            if sprigs and .2 < t < .8 and rng.random() < .55:
                for _ in range(2):
                    d2 = (d + V((rng.gauss(0, .5), rng.gauss(0, .5), .9))).normalized()
                    l2 = ln * rng.uniform(.28, .45)
                    lv.add(p + d2 * .008, d2, V((0, 0, 1)), l2, l2 * .36, tv * rng.uniform(.3, 1.0), .6, .4, rng.random() * 50)


def weeds_b():
    rng = random.Random(41)
    M = dict(g=G.blade('GrassQ', fresh=True), l=leaf_mat('WeedLeaf'), s=stem_mat('WeedStem'))
    gr, lv, b = Blades(7), Leaves(OVATE), K.buf()
    gr.tuft(rng, -.22, -.06, 150, .98, .075, (0, -.25), .30, (.0042, .0072), (.5, 2.0))
    gr.tuft(rng, .04, -.20, 60, .62, .050, (.1, -.3), .34, (.0036, .0060), (.6, 2.1))
    gr.tuft(rng, -.40, .14, 46, .55, .045, (-.3, 0), .40, (.0034, .0056), (.6, 2.0))
    for x, y, h, n in ((.20, .06, .98, 9), (.36, -.05, .74, 7), (.07, .20, .84, 8), (.43, .15, .60, 6), (-.10, .24, .68, 7), (.26, .26, .88, 8), (.30, -.20, .46, 5), (-.34, .22, .78, 7), (.10, -.04, .56, 6)):
        upright(rng, b, lv, x, y, h, (rng.gauss(0, .10), rng.gauss(-.05, .10)), n, .165 * (h / .8) ** .5, rng.uniform(.15, .5))
    for _ in range(9):
        upright(rng, b, lv, rng.uniform(-.35, .50), rng.uniform(-.28, .26), rng.uniform(.10, .22), (rng.gauss(0, .2), rng.gauss(0, .2)), 3, .078, rng.uniform(.1, .4), False)
    obs = [gr.obj('Grass', M['g']), lv.obj('Leaves', M['l'], 30), b.obj('Stems', M['s'], 0)]
    return finish(obs, '破洞底下的高草和闊葉雜草', '雨和光都進得來的牆角長的：一大叢往下彎的禾草（根部枯黃）、兩叢矮的、七株直立雜草（葉子對生、葉緣有齒、下面的葉先黃），腳邊有小苗。葉子單面，材質要雙面。', 1.2)


def creeping(rng, b, lv, x0, x1, y, n, size, ys=.10, h=.10, tv=.3):
    for _ in range(n):
        x = rng.uniform(x0, x1); a = rng.uniform(0, 2 * pi)
        p = [V((x, y + rng.gauss(0, ys), .004))]
        ln = rng.uniform(.10, .30)
        for i in range(5):
            a += rng.gauss(0, .45)
            p.append(p[-1] + V((cos(a), sin(a) * .6, 0)) * ln / 5)
            p[-1].z = .006 + h * rng.uniform(.1, 1.0) * sin(pi * min(1, (i + 1) / 4.2)) * rng.uniform(.3, 1)
        pts = P.smooth_line(p, 3)
        stem(b, pts, .0019, .0009, rng.uniform(.1, .7), 3)
        for i in range(2, len(pts), 2):
            for q in (1, -1):
                if rng.random() < .25:
                    continue
                t = (pts[min(len(pts) - 1, i + 1)] - pts[i - 1]).normalized()
                sd = t.cross(V((0, 0, 1))).normalized() * q
                d = (sd + t * .4 + V((0, 0, rng.uniform(.5, 1.3)))).normalized()
                e = pts[i] + d * rng.uniform(.012, .035)
                stem(b, [pts[i], e], .0010, .0007, .8, 3)
                l = size * rng.uniform(.55, 1.15)
                lv.add(e, (sd + t * .3 + V((0, 0, rng.uniform(-.1, .5)))).normalized(), V((0, 0, 1)), l, l * .50, min(1, max(0, rng.gauss(tv, .22))), rng.uniform(.2, .8), rng.uniform(.05, .35), rng.random() * 50)


def weeds_a():
    rng = random.Random(7)
    M = dict(g=G.blade('GrassQ', fresh=True), l=leaf_mat('CreepLeaf', mid=(.080, .140, .030)), s=stem_mat('WeedStem'))
    gr, lv, b = Blades(5), Leaves(LOBED), K.buf()
    creeping(rng, b, lv, -.44, .44, .02, 24, .054, .07)
    creeping(rng, b, lv, -.25, .30, .05, 8, .066, .05, .17)
    for x, n, h in ((-.38, 26, .26), (-.06, 18, .20), (.27, 34, .34), (.46, 14, .17)):
        gr.tuft(rng, x, .06, n, h, .030, (0, -.5), .36, (.0022, .0038), (.6, 2.0), -.005)
    return finish([gr.obj('Grass', M['g'], 30), lv.obj('Leaves', M['l'], 30), b.obj('Stems', M['s'], 0)], '牆腳的匍匐雜草', '從牆腳土縫長出來的一片匍匐小草：細藤、裂葉，混四撮矮禾草。葉子單面，材質要雙面。', .7)


def weeds_c():
    """Broad heart-shaped leaves on long stalks, like the ones at the front of the picture."""
    rng = random.Random(19)
    M = dict(l=leaf_mat('BroadLeaf', mid=(.082, .150, .036), nv=5.0), s=stem_mat('WeedStem'), g=G.blade('GrassQ', fresh=True))
    lv, b, gr = Leaves(HEART), K.buf(), Blades(5)
    for i in range(17):
        a = i * 2.4 + rng.gauss(0, .3); t = i / 16
        h = .36 - .22 * t + rng.gauss(0, .02); r = .06 + .24 * t
        p0 = V((.02 * cos(a), .02 * sin(a), -.01)); p1 = V((r * cos(a), r * sin(a), h))
        pts = P.smooth_line([p0, p0.lerp(p1, .5) + V((0, 0, .05)), p1], 4)
        stem(b, pts, .0034, .0018, rng.uniform(.5, 1), 5)
        l = rng.uniform(.13, .19) * (1 - .25 * t)
        lv.add(p1, V((cos(a), sin(a), .10 - .3 * t)), V((0, 0, 1)), l, l * .42, max(0, min(1, .15 + .75 * t ** 2 + rng.gauss(0, .1))), rng.uniform(.5, 1.0), rng.uniform(.10, .30), rng.random() * 50)
    gr.tuft(rng, .06, .03, 20, .22, .05, (0, 0), .4, (.0022, .0036), (.6, 2.0), -.005)
    return finish([lv.obj('Leaves', M['l'], 17), b.obj('Stems', M['s'], 0), gr.obj('Grass', M['g'], 20)], '一叢寬葉草', '牆邊濕地長的寬葉草：心形葉、長葉柄，外圈的葉先黃、貼到地上。葉子單面，材質要雙面。', .5, 1024)


def frond(rng, b, lv, a, ln, el, arch, tv, n=21):
    d = V((cos(a), sin(a), 0)); q = V((.02 * cos(a), .02 * sin(a), .0)); pts = [q]; an = el
    for i in range(14):
        an -= arch / 14 * (.5 + i / 14)
        q = q + (d * cos(an) + V((0, 0, sin(an)))) * ln / 14
        q = q + V((-d.y, d.x, 0)) * .0022 * noise.noise(V((a * 3, i * .4, 2))) * ln * 10
        pts.append(q)
    stem(b, pts, .0026, .0008, .15 + .5 * (tv < .6), 4)
    for i in range(n):
        t = .16 + .83 * i / (n - 1)
        k = t * 14; j = min(13, int(k)); p = pts[j].lerp(pts[j + 1], k - j); ax = (pts[j + 1] - pts[j]).normalized()
        sd = ax.cross(V((0, 0, 1))).normalized(); up = sd.cross(ax).normalized()
        l = ln * .25 * max(.06, sin(pi * (.20 + .79 * t ** .72))) ** .95 * rng.uniform(.9, 1.1) + .003
        for s in (1, -1):
            if tv > .8 and rng.random() < .25:
                continue
            dd = (sd * s + ax * (.30 + .5 * t) + up * .12).normalized()
            lv.add(p, dd, up, l, min(l * .17, ln * .019), max(0, min(1, tv + rng.gauss(0, .08))), rng.uniform(.1, .5) + (.8 if tv > .8 else 0), .10, rng.random() * 50)


def fern():
    rng = random.Random(5)
    M = dict(l=leaf_mat('FernLeaf', mid=(.088, .170, .034), old=(.250, .190, .048), dead=(.150, .080, .038), vein=.35, nv=9.0), s=stem_mat('FernStem', (.100, .060, .034), (.130, .150, .045)))
    lv, b = Leaves(PINNA), K.buf()
    for i in range(13):
        old = i >= 10
        a = i * 2.4 + rng.gauss(0, .2)
        frond(rng, b, lv, a, rng.uniform(.40, .58) if not old else rng.uniform(.28, .40), rng.uniform(.95, 1.35) if not old else rng.uniform(.3, .6), rng.uniform(1.3, 2.1) if not old else 1.2, rng.uniform(.05, .45) if not old else rng.uniform(.9, 1))
    for i in range(3):                                                                       # young ones still rolled up
        a = rng.uniform(0, 6.28); h = rng.uniform(.10, .19)
        pts = [V((.015 * cos(a), .015 * sin(a), z * h)) for z in (0, .3, .6, .85)] + [V((.015 * cos(a) + .016 * (1 - cos(t)) * (1 - t / 9), .015 * sin(a), h * .85 + .016 * sin(t) * (1 - t / 9))) for t in (.8, 1.8, 2.8, 3.8, 4.8, 5.8)]
        stem(b, P.smooth_line(pts, 2), .0034, .0016, .9, 5)
    return finish([lv.obj('Leaves', M['l'], 40), b.obj('Stems', M['s'], 0)], '蕨', '十來片羽狀複葉往外彎，底下幾片已經枯成褐色，中間有還捲著的嫩芽。葉子單面，材質要雙面。', .55, 1024)


def strand(rng, b, lv, top, ln, size, sway=.05, tv=.3, gap=(.045, .080)):
    """One stem hanging down, a leaf at every joint, smaller to the tip."""
    n = max(4, int(ln / .07)); pts = [V(top)]
    a = rng.uniform(0, 6.28); ph = rng.uniform(0, 9)
    for i in range(n):
        pts.append(pts[0] + V((sway * noise.noise(V((i * .35, ph, 0))) * (i / n + .2) * 2, sway * noise.noise(V((i * .35, ph, 7))) * (i / n + .2) * 2, -ln * (i + 1) / n)))
    stem(b, pts, .0028, .0009, rng.uniform(.1, .5), 4)
    z = .03
    while z < ln:
        k = z / ln * n; i = min(n - 1, int(k)); p = pts[i].lerp(pts[i + 1], k - i)
        a += 2.3 + rng.gauss(0, .5)
        o = V((cos(a), sin(a), 0))
        t = z / ln
        l = size * (1.05 - .68 * t ** 1.5) * rng.uniform(.8, 1.15)
        e = p + o * l * .48 + V((0, 0, l * rng.uniform(-.05, .30)))
        stem(b, [p, p.lerp(e, .5) + V((0, 0, .006)), e], .0013, .0008, .8, 3)
        lv.add(e, (o * .50 + V((rng.gauss(0, .2), rng.gauss(0, .2), -.85))).normalized(), o + V((0, 0, .5)), l, l * .50, max(0, min(1, tv + rng.gauss(0, .2) + .35 * (rng.random() < .12))), rng.uniform(.1, .6), rng.uniform(.05, .35), rng.random() * 50)
        if rng.random() < .18:                                                               # a tendril
            q = [p]
            for j in range(7):
                q.append(q[-1] + V((.010 * cos(a + j * 1.1), .010 * sin(a + j * 1.1), -.007)))
            stem(b, q, .0007, .0004, .9, 3)
        z += rng.uniform(*gap) * (1 + .25 * t)


def vine(seed, strands, w, name, note):
    rng = random.Random(seed)
    M = dict(l=leaf_mat('VineLeaf', mid=(.245, .365, .060), old=(.470, .390, .070)), s=stem_mat('VineStem', (.140, .092, .050), (.170, .180, .060)))
    lv, b = Leaves(LOBED), K.buf()
    top = max(s[1] for s in strands)
    pts = P.smooth_line([V((-w, .01, top + .01)), V((-w * .4, -.02, top + .03)), V((w * .3, .02, top + .015)), V((w, -.01, top + .035))], 5)
    stem(b, pts, .0040, .0022, .1, 5)
    for p in pts[::2]:
        for _ in range(2):
            a = rng.uniform(0, 6.28); l = .085 * rng.uniform(.6, 1.1); o = V((cos(a), sin(a), 0))
            e = p + o * .03 + V((0, 0, rng.uniform(.0, .05)))
            stem(b, [p, e], .0013, .0008, .8, 3)
            lv.add(e, (o + V((0, 0, rng.uniform(-.5, .3)))).normalized(), V((0, 0, 1)), l, l * .5, rng.uniform(.05, .5), .5, .2, rng.random() * 50)
    for x, ln, size in strands:
        strand(rng, b, lv, (x, rng.uniform(-.03, .03), top + .012), ln, size)
    return finish([lv.obj('Leaves', M['l'], 28), b.obj('Stems', M['s'], 0)], name, note, None, 1024)


def finish(obs, name, note, span, atlas=1024):
    lo = min(v.co.z for o in obs for v in o.data.vertices)
    if span is not None:                                                                     # roots go a little under the floor: cut level there
        for o in obs:
            for v in o.data.vertices:
                v.co.z = max(0.0, v.co.z)
        lo = 0.0
    xs = [v.co.x for o in obs for v in o.data.vertices]
    cx = (min(xs) + max(xs)) / 2
    for o in obs:
        o.data.transform(Matrix.Translation(V((-cx, 0, -lo))))
    hi = max(v.co.z for o in obs for v in o.data.vertices)
    d = dict(name_zh=name, note=note, origin='貼地的中心' if span is not None else '最低的葉尖；info 的 hang_m 是橫藤的高度', reference=REF, groups={'Plant': obs}, atlas={'Plant': atlas}, sharpen={'Plant': .5}, ao_floor={'Plant': .5}, boxes=None, info=dict(double_sided=True))
    if span is None:
        d['hung'] = True; d['info']['hang_m'] = round(hi, 4)
    return d


ITEMS = dict(Weeds_A=weeds_a, Weeds_B=weeds_b, Weeds_C=weeds_c, Fern=fern,
             Vine=lambda: vine(3, ((-.20, .95, .085), (.02, 1.35, .095), (.17, .62, .075)), .27, '掛下來的藤（三條）', '從破洞邊或牆頭掛下來的藤：一條橫藤上垂下三條，節上一片裂葉，往下越小，有捲鬚。葉子單面，材質要雙面。'),
             Vine_B=lambda: vine(8, ((-.06, 1.95, .100), (.10, .80, .080)), .18, '掛下來的長藤', '最長的一條快兩公尺，貼著牆角往下爬。葉子單面，材質要雙面。'))
