"""Materials of QN05-QN07, fifth round: woven bamboo (twill, round stakes, open hexagons over leaves), sackcloth, glazes, paper, straw, wax and
what hangs on strings. Light and dark come from CC0 photographs (workspaces/tooling/textures, read by qn_scan), the colours are ours, dirt goes
where a shop has it: grime near the floor, dust on what looks up, polish where hands reach.
GrainUV: metres, u along the piece; for the woven ones it counts weave cells (see each).
"""
import bpy
import qn_furn as F
import qn_scan as S
import gd_mats as G
from gd_mats import times, grey, attr, pos, normal


def start(name):
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    return m, N, L, B, (lambda op, *a: F._mth(N, L, op, *a))


def uvs(N, L):
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'GrainUV'
    s = N.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs['UV'], s.inputs[0])
    return uv.outputs['UV'], s.outputs[0], s.outputs[1]


def vec(N, L, x, y):
    c = N.new('ShaderNodeCombineXYZ')
    for i, q in enumerate((x, y)):
        if isinstance(q, (int, float)):
            c.inputs[i].default_value = q
        else:
            L.new(q, c.inputs[i])
    return c.outputs[0]


def white(N, L, w):
    n = N.new('ShaderNodeTexWhiteNoise'); n.noise_dimensions = '1D'; L.new(w, n.inputs['W'])
    s = N.new('ShaderNodeSeparateColor'); L.new(n.outputs['Color'], s.inputs[0])
    return s.outputs


def settle(N, L, c, dust=0.35, floor=0.25, grime=0.6, tint=(0.30, 0.26, 0.21)):
    """Dust on faces that look up, grime that has climbed from the floor."""
    P, px, py, pz = pos(N, L)
    _, nx, ny, nz = normal(N, L)
    M = lambda op, *a: F._mth(N, L, op, *a)
    n1 = F._nz(N, L, 11.0, detail=6, rough=.66, vec=P)
    if dust:
        k = M('MULTIPLY', M('MULTIPLY', F._mask(N, L, nz, .45, .95), F._mask(N, L, n1, .34, .68)), dust)
        c = F._mix(N, L, k, c, (.270, .232, .180))
    if floor:
        low = M('SUBTRACT', 1.0, F._mask(N, L, M('SUBTRACT', pz, M('MULTIPLY', n1, floor * .9)), -floor * .35, floor * .55))
        c = F._mix(N, L, M('MULTIPLY', low, grime), c, F._mix(N, L, 1.0, c, tint, 'MULTIPLY'))
    return c


def mul(N, L, c, k, f=1.0):
    return F._mix(N, L, f, c, k, 'MULTIPLY')


def fibre_col(N, L, base, run, across, sid, strip, lo=(.62, .59, .55), hi=(1.30, 1.26, 1.18)):
    """Colour of a split-bamboo strip: run = along it, across = 0-1 over its width (both in strip widths), sid = its number."""
    M = lambda op, *a: F._mth(N, L, op, *a)
    rs = white(N, L, sid)
    sc = S.pbr(N, L, 'Bamboo002C', vec(N, L, M('ADD', M('MULTIPLY', across, strip * 2.0), M('MULTIPLY', rs[0], 3.0)), M('ADD', M('MULTIPLY', run, strip * .9), M('MULTIPLY', rs[1], 5.0))), keys=('Color',))
    c = times(N, L, base, grey(N, L, sc['Color'], 'Bamboo002C', .45, 1.6, .9))
    fib = F._nz(N, L, 1.0, detail=4, vec=vec(N, L, M('ADD', M('MULTIPLY', run, .5), M('MULTIPLY', rs[2], 40.0)), M('ADD', M('MULTIPLY', across, 5.5), M('MULTIPLY', sid, 9.0))))
    c = mul(N, L, c, F._ramp(N, L, fib, [(.30, lo), (.52, (1, 1, 1)), (.72, hi)]))
    c = mul(N, L, c, F._ramp(N, L, rs[0], [(0.0, (.58, .54, .50)), (.35, (.90, .88, .86)), (.80, (1.10, 1.08, 1.04)), (1.0, (1.34, 1.30, 1.20))]))
    return c, fib, rs


def twill(name, strip=0.0095, base=(0.250, 0.165, 0.085), n=None, plain=False, dust=.35, floor=.2, dark=1.0, depth=.0020):
    """Strips crossing, two over two under. GrainUV counts strips: u the ones that run up, v the ones that run across (turn the UVs for a slanting
    weave). n: how many go round before the seam. plain: one over one under."""
    m, N, L, B, M = start(name)
    _, a, q = uvs(N, L)
    i, j = M('FLOOR', a), M('FLOOR', q)
    fa, fq = M('SUBTRACT', a, i), M('SUBTRACT', q, j)
    per = 2.0 if plain else 4.0
    k = M('FLOORED_MODULO', M('SUBTRACT', i, j), per)
    half = per / 2
    over = M('LESS_THAN', k, half - .5)                                                       # 1: the upright strip lies on top here
    pick = lambda x, y: M('ADD', M('MULTIPLY', over, x), M('MULTIPLY', M('SUBTRACT', 1.0, over), y))
    across = pick(fa, fq)
    along = pick(M('DIVIDE', M('ADD', M('SUBTRACT', half - 1, k), fq), half), M('DIVIDE', M('ADD', M('SUBTRACT', k, half), fa), half))
    run = pick(q, a)
    sid = pick(M('FLOORED_MODULO', i, float(n)) if n else M('ADD', i, 500.0), M('ADD', j, 2000.0))
    c, fib, rs = fibre_col(N, L, base, run, across, sid, strip)
    fl = white(N, L, M('ADD', M('MULTIPLY', sid, 7.31), M('FLOOR', M('DIVIDE', run, half))))
    c = mul(N, L, c, F._ramp(N, L, fl[0], [(0.0, (.84, .82, .80)), (1.0, (1.14, 1.13, 1.10))]))
    P, px, py, pz = pos(N, L)
    c = mul(N, L, c, F._ramp(N, L, F._nz(N, L, 9.0, detail=6, rough=.65, vec=P), [(.34, (.62, .60, .58)), (.60, (1.08, 1.06, 1.03))]))
    e = M('ABSOLUTE', M('SUBTRACT', M('MULTIPLY', along, 2.0), 1.0))
    s = M('ADD', M('ABSOLUTE', M('SUBTRACT', M('MULTIPLY', across, 2.0), 1.0)), M('MULTIPLY', M('SUBTRACT', fib, .5), .16))
    under, gap = F._mask(N, L, e, .78, 1.0), F._mask(N, L, s, .88, .97)
    c = F._mix(N, L, M('MULTIPLY', under, .62), c, mul(N, L, c, (.30, .25, .20)))
    c = F._mix(N, L, M('MULTIPLY', gap, .86), c, (.016, .011, .007))
    h = M('ADD', M('MULTIPLY', M('SUBTRACT', 1.0, M('MULTIPLY', e, e)), .55), M('MULTIPLY', M('SUBTRACT', 1.0, M('POWER', s, 6.0)), .45))
    h = M('ADD', h, M('MULTIPLY', M('SUBTRACT', .5, fib), .10))
    c = settle(N, L, c, dust, floor)
    if dark != 1.0:
        c = mul(N, L, c, (dark, dark * .97, dark * .94))
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .72
    L.new(F._bump(N, L, h, strength=1.0, dist=depth), B.inputs['Normal'])
    return m


def stakes(name, base=(0.262, 0.172, 0.088), strand=.0075, n=None, dust=.35, floor=.22, dark=1.0, depth=.0042):
    """Basket wall: thin splits woven round upright stakes, in front of one and behind the next. GrainUV: u counts stakes, v counts strands."""
    m, N, L, B, M = start(name)
    _, a, q = uvs(N, L)
    j = M('FLOOR', q)
    fq = M('SUBTRACT', q, j)
    ph = M('MULTIPLY', M('ADD', a, M('FLOORED_MODULO', j, 2.0)), 3.14159265)
    wv = M('SINE', ph)                                                                         # 1: the strand bulges out, -1: it is behind a stake
    au = M('FLOORED_MODULO', a, float(n)) if n else a
    sid = M('ADD', j, 300.0)
    # every strand runs out and another takes over: new number now and then
    sid2 = M('ADD', M('MULTIPLY', sid, 3.17), M('FLOOR', M('ADD', M('MULTIPLY', au, .09), M('MULTIPLY', white(N, L, sid)[1], 9.0))))
    c, fib, rs = fibre_col(N, L, base, M('MULTIPLY', a, 3.5), fq, sid2, strand)
    y = M('ABSOLUTE', M('SUBTRACT', M('MULTIPLY', fq, 2.0), 1.0))
    gap = F._mask(N, L, M('ADD', y, M('MULTIPLY', M('SUBTRACT', fib, .5), .2)), .80, .98)
    fs = M('ABSOLUTE', M('SUBTRACT', M('MULTIPLY', M('FRACT', M('ADD', a, .5)), 2.0), 1.0))     # 0 on a stake's middle
    stk = M('SUBTRACT', 1.0, F._mask(N, L, fs, .26, .36))
    cs, fib2, _ = fibre_col(N, L, tuple(.86 * x for x in base), M('MULTIPLY', q, .6), M('MULTIPLY', fs, .5), M('ADD', M('FLOOR', M('ADD', a, .5)), 900.0), .012)
    hid = F._mask(N, L, wv, -.35, .25)                                                         # where the strand is in front
    col = F._mix(N, L, M('MULTIPLY', M('SUBTRACT', 1.0, hid), stk), c, cs)
    col = F._mix(N, L, M('MULTIPLY', M('SUBTRACT', 1.0, hid), M('SUBTRACT', 1.0, stk)), col, mul(N, L, col, (.34, .28, .23)))
    col = F._mix(N, L, M('MULTIPLY', gap, .84), col, (.018, .012, .007))
    col = mul(N, L, col, F._ramp(N, L, wv, [(0.0, (.60, .55, .50)), (1.0, (1.10, 1.09, 1.06))]))
    P, px, py, pz = pos(N, L)
    col = mul(N, L, col, F._ramp(N, L, F._nz(N, L, 9.0, detail=6, rough=.65, vec=P), [(.34, (.60, .57, .54)), (.60, (1.08, 1.06, 1.03))]))
    col = settle(N, L, col, dust, floor)
    if dark != 1.0:
        col = mul(N, L, col, (dark, dark * .97, dark * .94))
    L.new(col, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .74
    h = M('ADD', M('MULTIPLY', M('ADD', wv, 1.0), .36), M('MULTIPLY', M('SUBTRACT', 1.0, M('POWER', y, 3.0)), .34))
    h = M('ADD', h, M('MULTIPLY', M('MULTIPLY', M('SUBTRACT', 1.0, hid), stk), .25))
    L.new(F._bump(N, L, M('ADD', h, M('MULTIPLY', fib, .06)), strength=1.0, dist=depth), B.inputs['Normal'])
    return m


def hexweave(name, cell=.0285, strip=.0072, base=(0.330, 0.232, 0.122), leaf=True, dust=.3):
    """Farm hat: open hexagons of split bamboo, three ways over one another, over a layer of dry bamboo leaves. GrainUV in metres in the flat cone."""
    m, N, L, B, M = start(name)
    uvo, u, v = uvs(N, L)
    fams = []
    import math
    for k in range(3):
        a = math.radians(60 * k + 30)
        d = M('DIVIDE', M('ADD', M('MULTIPLY', u, -math.sin(a)), M('MULTIPLY', v, math.cos(a))), cell)
        r = M('DIVIDE', M('ADD', M('MULTIPLY', u, math.cos(a)), M('MULTIPLY', v, math.sin(a))), cell)
        d = M('ADD', d, .08 * k * (2 - k))                                                    # no three cross in one point: open hexagons
        i = M('FLOOR', d)
        f = M('ABSOLUTE', M('SUBTRACT', M('MULTIPLY', M('SUBTRACT', d, i), 2.0), 1.0))
        fams.append((i, f, r))
    hw = strip / cell
    # leaves: big dull scales lying on one another
    vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'F1'; vo.inputs['Scale'].default_value = 17.0; L.new(uvo, vo.inputs['Vector'])
    vs = N.new('ShaderNodeSeparateColor'); L.new(vo.outputs['Color'], vs.inputs[0])
    lf = F._ramp(N, L, vs.outputs[0], [(0.0, (.034, .029, .023)), (.5, (.058, .048, .036)), (1.0, (.092, .072, .050))])
    vein = F._nz(N, L, 1.0, detail=4, stretch=(40, 260, 1), vec=uvo)
    lf = mul(N, L, lf, F._ramp(N, L, vein, [(.3, (.70, .68, .66)), (.7, (1.25, 1.22, 1.16))]))
    lf = mul(N, L, lf, F._ramp(N, L, vo.outputs['Distance'], [(.0, (1.1, 1.1, 1.1)), (.9, (.55, .52, .50))]))
    c, h = lf, M('MULTIPLY', vein, .10)
    for k, (i, f, r) in enumerate(fams):
        sc, fib, rs = fibre_col(N, L, base, M('MULTIPLY', r, cell / strip), f, M('ADD', i, 100.0 * (k + 1)), strip)
        on = M('SUBTRACT', 1.0, F._mask(N, L, M('ADD', f, M('MULTIPLY', M('SUBTRACT', fib, .5), .05)), hw * .92, hw * 1.04))
        edge = M('MULTIPLY', M('SUBTRACT', 1.0, F._mask(N, L, f, hw * 1.0, hw * 1.8)), .6)        # its shade on what lies under it
        c = F._mix(N, L, edge, c, mul(N, L, c, (.34, .30, .27)))
        rnd = M('SUBTRACT', 1.0, M('POWER', M('DIVIDE', M('MINIMUM', f, hw), hw), 3.0))
        c = F._mix(N, L, on, c, mul(N, L, sc, F._ramp(N, L, rnd, [(0.0, (.50, .46, .42)), (.5, (1, 1, 1))])))
        up = M('ADD', .35 + .22 * k, M('MULTIPLY', M('SINE', M('MULTIPLY', r, 3.14159)), .10))
        h = M('ADD', M('MULTIPLY', h, M('SUBTRACT', 1.0, on)), M('MULTIPLY', on, M('ADD', up, M('MULTIPLY', rnd, .25))))
    P, px, py, pz = pos(N, L)
    c = mul(N, L, c, F._ramp(N, L, F._nz(N, L, 8.0, detail=6, rough=.65, vec=P), [(.34, (.66, .63, .60)), (.60, (1.06, 1.05, 1.03))]))
    c = settle(N, L, c, dust, 0)
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .76
    L.new(F._bump(N, L, h, strength=1.0, dist=.0024), B.inputs['Normal'])
    return m


def wood(name, base=(0.150, 0.106, 0.070), foot=0.0, moss=0.0, weather=.28, checks=.7, along=1.1, across=.55, grime=.55, smoke=0.0, **k):
    """The shop's old timber: gd_mats.timber without the weather it has outdoors."""
    return G.timber(name, base=base, foot=foot, moss=moss, weather=weather, checks=checks, along=along, across=across, grime=grime, smoke=smoke, **k)


def wet(m, h=.14, k=.85, tint=(.34, .30, .27), only=None):
    """Black from a damp floor up to about h metres, in tongues; also old runs further up."""
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    c = B.inputs['Base Color'].links[0].from_socket
    M = lambda op, *a: F._mth(N, L, op, *a)
    P, px, py, pz = pos(N, L)
    n1 = F._nz(N, L, 1.0, detail=6, rough=.68, stretch=(16, 16, 3.2), vec=P)
    low = M('SUBTRACT', 1.0, F._mask(N, L, M('SUBTRACT', pz, M('MULTIPLY', M('SUBTRACT', n1, .40), h * 3.2)), h * .30, h * .95))
    c = F._mix(N, L, M('MULTIPLY', low, k), c, F._mix(N, L, 1.0, c, tint, 'MULTIPLY'))
    for q in list(B.inputs['Base Color'].links):
        L.remove(q)
    L.new(c, B.inputs['Base Color'])
    return m


def bamboo_split(name, base=(0.215, 0.148, 0.078), **k):
    return G.split_cane(name, base=base, **k)


def sackcloth(name, base=(0.292, 0.208, 0.126), dirt=.9, patch=(.150, .112, .080), floor=.20, dark=1.0, yarn=.0034):
    """Jute sacking: uneven yarns with holes between, dusty, black where it stands on the floor, rubbed pale on folds. GrainUV: metres in the flat
    cloth; 'edge' 0 = a sewn-on patch of another cloth, 'wear' = folds that rub, 'moss' = the inside."""
    m, N, L, B, M = start(name)
    uvo, u, v = uvs(N, L)
    w = S.pbr(N, L, 'RoughLinen', S.uv_vec(N, L, 'GrainUV', scale=(1 / 1.30, 1 / 1.30)), keys=('Color', 'Displacement'))
    c = F._mix(N, L, attr(N, 'edge'), patch, base)
    c = times(N, L, c, grey(N, L, w['Color'], 'RoughLinen', .55, 1.5, 1.6))
    wob = F._nz(N, L, 26.0, detail=3, vec=uvo)
    a = M('ADD', M('DIVIDE', u, yarn), M('MULTIPLY', wob, 1.6))
    q = M('ADD', M('DIVIDE', v, yarn), M('MULTIPLY', wob, 1.6))
    def yarns(x, along, k):
        i = M('FLOOR', x)
        r = white(N, L, M('ADD', i, 700.0 * k))
        t = M('ABSOLUTE', M('SUBTRACT', M('MULTIPLY', M('SUBTRACT', x, i), 2.0), 1.0))
        sl = F._nz(N, L, 1.0, detail=2, vec=vec(N, L, M('MULTIPLY', along, .10), M('MULTIPLY', i, 7.7)))        # thick and thin along the yarn
        return t, M('ADD', M('MULTIPLY', r[0], .5), M('MULTIPLY', sl, .5)), i
    ta, ra, ia = yarns(a, q, 1)
    tq, rq, iq = yarns(q, a, 2)
    chk = M('FLOORED_MODULO', M('ADD', ia, iq), 2.0)
    t = M('ADD', M('MULTIPLY', chk, ta), M('MULTIPLY', M('SUBTRACT', 1.0, chk), tq))
    r = M('ADD', M('MULTIPLY', chk, ra), M('MULTIPLY', M('SUBTRACT', 1.0, chk), rq))
    c = mul(N, L, c, F._ramp(N, L, r, [(.25, (.60, .56, .52)), (.50, (1, 1, 1)), (.75, (1.42, 1.38, 1.28))]))
    hole = M('MULTIPLY', F._mask(N, L, ta, .66, .96), F._mask(N, L, tq, .66, .96))
    c = F._mix(N, L, M('MULTIPLY', F._mask(N, L, t, .55, 1.0), .42), c, mul(N, L, c, (.42, .36, .30)))
    c = F._mix(N, L, M('MULTIPLY', hole, .80), c, (.022, .015, .009))
    P, px, py, pz = pos(N, L)
    n1 = F._nz(N, L, 7.0, detail=6, rough=.66, vec=P)
    c = mul(N, L, c, F._ramp(N, L, n1, [(.32, (.66, .61, .56)), (.54, (1, 1, 1)), (.74, (1.14, 1.12, 1.08))]))
    c = F._mix(N, L, M('MULTIPLY', attr(N, 'wear'), .5), c, mul(N, L, c, (1.34, 1.32, 1.27)))
    st = F._nz(N, L, 3.1, detail=6, rough=.6, vec=P)
    c = F._mix(N, L, M('MULTIPLY', F._mask(N, L, st, .56, .70), .55 * dirt), c, mul(N, L, c, (.56, .48, .40)))
    c = settle(N, L, c, .30, floor, .85 * dirt, (.34, .28, .22))
    c = F._mix(N, L, M('MULTIPLY', attr(N, 'moss'), .40), c, mul(N, L, c, (.52, .47, .42)))
    if dark != 1.0:
        c = mul(N, L, c, (dark, dark * .97, dark * .94))
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .93
    h = M('ADD', M('MULTIPLY', M('SUBTRACT', 1.0, M('POWER', t, 2.0)), .6), M('MULTIPLY', r, .5))
    L.new(F._bump(N, L, h, strength=1.0, dist=.0016), B.inputs['Normal'])
    return m


def skin(name, base, dark, spots=.5, scale=30.0, streak=0.0, rough=.42, bump=.0008, dust=.25, tip=None, blot=0.0, runs=0.0):
    """Fruit, wax and other smooth things: base going to dark in patches, spots, streaks along GrainUV's v; tip = (colour, attribute) laid over."""
    m, N, L, B, M = start(name)
    uvo, u, v = uvs(N, L)
    P, px, py, pz = pos(N, L)
    n1 = F._nz(N, L, scale * .35, detail=6, rough=.65, vec=P)
    c = F._mix(N, L, F._mask(N, L, n1, .36, .66), base, dark)
    c = mul(N, L, c, F._ramp(N, L, attr(N, 'tv'), [(0.0, (.66, .62, .58)), (.5, (1, 1, 1)), (1.0, (1.28, 1.25, 1.18))]))
    n2 = F._nz(N, L, scale * 4, detail=3, rough=.6, vec=P)
    c = F._mix(N, L, M('MULTIPLY', F._mask(N, L, n2, .62, .70), spots), c, mul(N, L, c, (.40, .33, .28)))
    h = n1
    if blot:                                                                                  # old stains with a rim, scuffs
        n3 = F._nz(N, L, scale * .8, detail=7, rough=.72, vec=P)
        c = F._mix(N, L, M('MULTIPLY', F._mask(N, L, n3, .53, .60), blot), c, mul(N, L, c, (.52, .44, .38)))
        rim = M('SUBTRACT', 1.0, F._mask(N, L, M('ABSOLUTE', M('SUBTRACT', n3, .535)), .002, .010))
        c = F._mix(N, L, M('MULTIPLY', rim, blot * .7), c, mul(N, L, c, (.50, .42, .36)))
        sc = F._nz(N, L, 1.0, detail=5, rough=.7, stretch=(90, 90, 14), vec=P)
        c = F._mix(N, L, M('MULTIPLY', F._mask(N, L, sc, .58, .68), blot * .6), c, mul(N, L, c, (1.5, 1.45, 1.35)))
        h = M('ADD', h, M('MULTIPLY', n3, .8))
    if runs:                                                                                  # wax that ran down and set
        r1 = F._nz(N, L, 1.0, detail=3, rough=.55, stretch=(95, 95, 11), vec=P)
        k1 = F._mask(N, L, r1, .50, .60)
        c = F._mix(N, L, M('MULTIPLY', k1, runs), c, mul(N, L, c, (1.28, 1.24, 1.18)))
        c = F._mix(N, L, M('MULTIPLY', M('SUBTRACT', 1.0, F._mask(N, L, r1, .30, .42)), runs), c, mul(N, L, c, (.74, .68, .64)))
        h = M('ADD', M('MULTIPLY', h, .15), M('MULTIPLY', k1, .9))
    if streak:
        s = F._nz(N, L, 1.0, detail=4, rough=.6, vec=vec(N, L, M('MULTIPLY', u, 420.0), M('MULTIPLY', v, 16.0)))
        c = F._mix(N, L, streak, c, mul(N, L, c, F._ramp(N, L, s, [(.34, (.48, .42, .40)), (.52, (1, 1, 1)), (.70, (1.35, 1.30, 1.25))])))
        h = M('ADD', h, M('MULTIPLY', s, 1.2))
    if tip:
        c = F._mix(N, L, attr(N, tip[1]), c, tip[0])
    c = settle(N, L, c, dust, 0)
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = rough
    L.new(F._bump(N, L, h, strength=1.0, dist=bump), B.inputs['Normal'])
    return m


# ------------------------------------------------------------------ the empty house (QN06, QN07)
def lift(N, L, seed):
    """Object position moved by the seed, so that no two walls share a stain."""
    P, px, py, pz = pos(N, L)
    v = N.new('ShaderNodeVectorMath'); v.operation = 'ADD'; v.inputs[1].default_value = (seed * 7.31, seed * 3.17, seed * 5.77); L.new(P, v.inputs[0])
    return v.outputs[0], px, py, pz


def straws(N, L, vec3, k=1.0, lo=.735):
    """Chopped straw in clay: short pale flecks lying every way."""
    M = lambda op, *a: F._mth(N, L, op, *a)
    st = None
    for ang, off in ((.35, 0.0), (-.6, 3.0), (1.2, 7.0), (2.0, 11.0)):
        mp = N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, ang, 0); mp.inputs['Location'].default_value = (off, off, off); L.new(vec3, mp.inputs['Vector'])
        q = F._mask(N, L, F._nz(N, L, 1.0, detail=2, rough=.4, stretch=(18.0 * k, 40.0, 210.0 * k), vec=mp.outputs[0]), lo, lo + .04)
        st = M('MAXIMUM', st, q) if st else q
    return st


def damp_green(N, L, c, h, P, k, px, py, pz, strength=.9):
    """Moss and green slime where k (0-1) says it stays wet: thin slime first, cushions where it is wettest. Returns colour, height."""
    M = lambda op, *a: F._mth(N, L, op, *a)
    n = M('ADD', M('MULTIPLY', F._nz(N, L, 4.2, detail=7, rough=.70, vec=P), .62), M('MULTIPLY', F._nz(N, L, 21.0, detail=5, rough=.70, vec=P), .38))
    v = M('ADD', n, M('MULTIPLY', k, .41))
    slime = F._mask(N, L, v, .54, .78)
    c = F._mix(N, L, M('MULTIPLY', slime, .80), c, mul(N, L, c, (.27, .30, .15)))
    mc, mh = G.moss_col(N, L, .24, lo=(.022, .026, .008), hi=(.112, .122, .034))
    mk = F._mask(N, L, v, .815, .875)
    c = F._mix(N, L, M('MULTIPLY', mk, strength), c, mc)
    return c, M('ADD', h, M('MULTIPLY', mk, M('ADD', M('MULTIPLY', mh, 1.6), .7))), mk


def lime(name, seed=1, base=(.600, .520, .400), mud=(.400, .290, .170), rain=1.0):
    """Old lime wash over clay and straw plaster, rained on and flaking. Attributes: edge = metres to the broken edge / .2, cut = metres below the wall's top / 5,
    moss = how wet it stays, wear = 1 on the broken side of the sheet. rain: how much came in over the top (1: a ruin)."""
    m, N, L, B, M = start(name)
    P, px, py, pz = lift(N, L, seed)
    nz = lambda s, d=5, r=.6, st=None: F._nz(N, L, s, detail=d, rough=r, stretch=st, vec=P)
    wet, ed, top = attr(N, 'moss'), M('MULTIPLY', attr(N, 'edge'), .2), M('MULTIPLY', attr(N, 'cut'), 5.0)
    bv = lambda sz: S.box_vec(N, L, sz, offset=(seed * .37, seed * .61, seed * .83))
    a = S.pbr(N, L, 'Plaster007', bv(1.15), box=True, blend=.3, keys=('Color', 'Displacement'))
    b = S.pbr(N, L, 'MossyPlaster', bv(2.7), box=True, blend=.3, keys=('Color', 'Displacement'))
    t = S.pbr(N, L, 'ClayPlaster', bv(1.3), box=True, blend=.3, keys=('Color', 'Displacement'))
    lc = times(N, L, base, grey(N, L, a['Color'], 'Plaster007', .55, 1.25, 1.5))
    lc = F._mix(N, L, .62, lc, times(N, L, lc, grey(N, L, b['Color'], 'MossyPlaster', .35, 1.5, 1.25)))
    lc = mul(N, L, lc, F._ramp(N, L, nz(1.3, 6), [(.32, (.74, .67, .56)), (.50, (.96, .94, .90)), (.70, (1.10, 1.09, 1.06))]))
    lc = mul(N, L, lc, F._ramp(N, L, nz(9.0, 6, .7), [(.34, (.80, .76, .69)), (.55, (1, 1, 1)), (.72, (1.07, 1.06, 1.04))]))
    fine = nz(70.0, 5, .7)
    lc = mul(N, L, lc, F._ramp(N, L, fine, [(.32, (.86, .84, .80)), (.52, (1, 1, 1)), (.72, (1.08, 1.07, 1.05))]))
    if rain < 1:                                                                              # a house that is lived in: whitewashed over now and then, smoke-yellow
        lc = F._mix(N, L, .42 * (1 - rain), lc, F._ramp(N, L, nz(1.3, 5, .62), [(.34, tuple(.66 * q for q in base)), (.52, tuple(.92 * q for q in base)), (.70, tuple(1.02 * q for q in base))]))
    # the lime coat itself has flaked off the clay here and there, in scales
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 13.0; L.new(P, vo.inputs['Vector'])
    vc = N.new('ShaderNodeSeparateColor'); L.new(vo.outputs['Color'], vc.inputs[0])
    fl = M('ADD', M('MULTIPLY', nz(1.7, 5, .62), .80), M('ADD', M('MULTIPLY', vc.outputs[0], .10), M('MULTIPLY', nz(30.0, 4, .7), .14)))
    fl = M('SUBTRACT', fl, M('MULTIPLY', F._mask(N, L, ed, .0, .16), .050))
    bare = F._mask(N, L, fl, .595 + .035 * (1 - rain), .607 + .035 * (1 - rain))
    lip = M('MULTIPLY', F._mask(N, L, fl, .572 + .035 * (1 - rain), .596 + .035 * (1 - rain)), M('SUBTRACT', 1.0, bare))
    mc = times(N, L, mud, grey(N, L, t['Color'], 'ClayPlaster', .5, 1.6, 1.5))
    mc = mul(N, L, mc, F._ramp(N, L, nz(6.0, 6, .66), [(.32, (.74, .71, .67)), (.55, (1, 1, 1)), (.72, (1.16, 1.14, 1.10))]))
    st = straws(N, L, P)
    mc = F._mix(N, L, M('MULTIPLY', st, .60), mc, (.520, .410, .240))
    br = attr(N, 'wear')
    on = M('MAXIMUM', bare, br)
    c = F._mix(N, L, M('MULTIPLY', lip, .25), lc, mul(N, L, lc, (1.22, 1.20, 1.16)))
    c = F._mix(N, L, on, c, mc)
    sh = M('MULTIPLY', F._mask(N, L, fl, .600, .612), M('SUBTRACT', 1.0, F._mask(N, L, fl, .612, .640)))
    c = F._mix(N, L, M('MULTIPLY', sh, .45), c, mul(N, L, c, (.55, .50, .44)))
    # hair cracks in patches
    wp = N.new('ShaderNodeVectorMath'); wp.operation = 'ADD'; L.new(P, wp.inputs[0])
    wn = N.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 5.0; wn.inputs['Detail'].default_value = 4; L.new(P, wn.inputs['Vector'])
    wm = N.new('ShaderNodeVectorMath'); wm.operation = 'SCALE'; wm.inputs['Scale'].default_value = .22; L.new(wn.outputs['Color'], wm.inputs[0]); L.new(wm.outputs[0], wp.inputs[1])
    cr = None
    for sc, w, lo, hi, sd in ((1.9, .0042, .44, .58, 2.3), (6.5, .0085, .52, .62, 3.1)):
        ve = N.new('ShaderNodeTexVoronoi'); ve.feature = 'DISTANCE_TO_EDGE'; ve.inputs['Scale'].default_value = sc; L.new(wp.outputs[0], ve.inputs['Vector'])
        k = M('MULTIPLY', M('SUBTRACT', 1.0, F._mask(N, L, ve.outputs['Distance'], w * .35, w)), F._mask(N, L, nz(sd, 4), lo, hi))
        cr = M('MAXIMUM', cr, k) if cr else k
    cr = M('MULTIPLY', cr, M('SUBTRACT', 1.0, br))
    c = F._mix(N, L, M('MULTIPLY', cr, .78), c, (.060, .045, .032))
    # rain that came in over the wall's top ran down black, in tongues, longest where it is wettest
    run = nz(1.0, 6, .62, (6.5, 6.5, .42)); run2 = nz(1.0, 5, .62, (26, 26, 1.1))
    reach = M('ADD', M('MULTIPLY', M('SUBTRACT', run, .33), 5.2 * (.45 + .55 * rain)), M('MULTIPLY', wet, 1.1))
    tong = M('SUBTRACT', 1.0, F._mask(N, L, M('SUBTRACT', top, reach), -.70, .25))
    dk = M('MULTIPLY', tong, M('ADD', .42, M('MULTIPLY', F._mask(N, L, run2, .36, .58), .58)))
    c = F._mix(N, L, M('MULTIPLY', dk, .78 * (.35 + .65 * rain)), c, mul(N, L, c, (.33, .325, .250)))
    c = F._mix(N, L, M('MULTIPLY', F._mask(N, L, run2, .60, .68), M('MULTIPLY', tong, .35)), c, mul(N, L, c, (1.5, 1.48, 1.4)))
    # damp and splash at the foot
    ft = M('SUBTRACT', 1.0, F._mask(N, L, M('SUBTRACT', pz, M('MULTIPLY', nz(1.9, 6, .66), 1.15)), -.05, .55))
    c = F._mix(N, L, M('MULTIPLY', ft, .62), c, mul(N, L, c, (.52, .46, .36)))
    # dirt caught at the broken edge
    c = F._mix(N, L, M('MULTIPLY', M('SUBTRACT', 1.0, F._mask(N, L, M('ADD', ed, M('MULTIPLY', M('SUBTRACT', nz(24.0, 4), .5), .03)), .002, .020)), .55), c, mul(N, L, c, (.58, .50, .40)))
    h = M('ADD', M('MULTIPLY', S.to_fac(N, L, t['Displacement']), .9), M('MULTIPLY', fine, .22))
    h = M('ADD', h, M('MULTIPLY', M('SUBTRACT', 1.0, on), .75))
    h = M('ADD', h, M('MULTIPLY', nz(3.4, 4), 1.6))
    h = M('SUBTRACT', h, M('MULTIPLY', cr, .9))
    k = M('MAXIMUM', wet, M('MULTIPLY', ft, .50))
    k = M('MAXIMUM', k, M('MULTIPLY', M('SUBTRACT', 1.0, F._mask(N, L, top, .0, .55)), .42))
    if rain < 1:
        k = M('MULTIPLY', k, rain)
    c, h, mk = damp_green(N, L, c, h, P, k, px, py, pz)
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .93
    L.new(F._bump(N, L, h, strength=1.0, dist=.0042), B.inputs['Normal'])
    return m


def adobe(name, seed=1, base=(.375, .262, .158), joint=False):
    """Sun-dried brick: clay with chopped straw and small stones, corners crumbled. tv = the shade of each brick, moss = how wet."""
    m, N, L, B, M = start(name)
    P, px, py, pz = lift(N, L, seed)
    nz = lambda s, d=5, r=.6, st=None: F._nz(N, L, s, detail=d, rough=r, stretch=st, vec=P)
    t = S.pbr(N, L, 'ClayPlaster', S.box_vec(N, L, .85), box=True, blend=.3, keys=('Color', 'Displacement'))
    g = S.pbr(N, L, 'Ground103', S.box_vec(N, L, .60), box=True, blend=.3, keys=('Color', 'Displacement'))
    c = times(N, L, base, grey(N, L, t['Color'], 'ClayPlaster', .5, 1.6, 1.5))
    c = times(N, L, c, grey(N, L, g['Color'], 'Ground103', .40, 1.7, .9))
    c = mul(N, L, c, F._ramp(N, L, attr(N, 'tv'), [(0.0, (.58, .55, .52)), (.5, (1, 1, 1)), (1.0, (1.34, 1.30, 1.22))]))
    c = mul(N, L, c, F._ramp(N, L, nz(5.0, 6, .66), [(.32, (.72, .69, .65)), (.55, (1, 1, 1)), (.72, (1.18, 1.15, 1.10))]))
    c = F._mix(N, L, M('MULTIPLY', straws(N, L, P, 1.2, .715), .62), c, (.560, .440, .255))
    pit = F._mask(N, L, nz(48.0, 4, .66), .62, .70)
    c = F._mix(N, L, M('MULTIPLY', pit, .6), c, mul(N, L, c, (.40, .36, .32)))
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 34.0; L.new(P, vo.inputs['Vector'])
    vc = N.new('ShaderNodeSeparateColor'); L.new(vo.outputs['Color'], vc.inputs[0])
    peb = M('MULTIPLY', M('SUBTRACT', 1.0, F._mask(N, L, vo.outputs['Distance'], .16, .24)), M('GREATER_THAN', vc.outputs[0], .93))
    c = F._mix(N, L, M('MULTIPLY', peb, .6), c, F._ramp(N, L, vc.outputs[1], [(0.0, (.17, .135, .10)), (1.0, (.42, .33, .23))]))
    ve = N.new('ShaderNodeTexVoronoi'); ve.feature = 'DISTANCE_TO_EDGE'; ve.inputs['Scale'].default_value = 9.0
    wv = N.new('ShaderNodeVectorMath'); wv.operation = 'ADD'; L.new(P, wv.inputs[0])
    wn = N.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 14.0; L.new(P, wn.inputs['Vector'])
    wm = N.new('ShaderNodeVectorMath'); wm.operation = 'SCALE'; wm.inputs['Scale'].default_value = .07; L.new(wn.outputs['Color'], wm.inputs[0]); L.new(wm.outputs[0], wv.inputs[1]); L.new(wv.outputs[0], ve.inputs['Vector'])
    dry = M('MULTIPLY', M('SUBTRACT', 1.0, F._mask(N, L, ve.outputs['Distance'], .006, .020)), F._mask(N, L, nz(3.3, 4), .46, .58))      # it cracked as it dried
    c = F._mix(N, L, M('MULTIPLY', dry, .70), c, mul(N, L, c, (.34, .30, .25)))
    ft = M('SUBTRACT', 1.0, F._mask(N, L, M('SUBTRACT', pz, M('MULTIPLY', nz(1.9, 6, .66), 1.15)), -.05, .60))
    c = F._mix(N, L, M('MULTIPLY', ft, .62), c, mul(N, L, c, (.46, .42, .36)))
    dust = F._mask(N, L, normal(N, L)[3], .35, .85)
    c = F._mix(N, L, M('MULTIPLY', dust, .45), c, (.460, .350, .225))
    if joint:
        c = mul(N, L, c, (.62, .57, .51))
    h = M('ADD', M('MULTIPLY', S.to_fac(N, L, t['Displacement']), 1.1), M('ADD', M('MULTIPLY', S.to_fac(N, L, g['Displacement']), .7), M('MULTIPLY', peb, .5)))
    h = M('SUBTRACT', h, M('MULTIPLY', M('MAXIMUM', pit, dry), .8))
    c, h, mk = damp_green(N, L, c, h, P, M('MAXIMUM', attr(N, 'moss'), M('MULTIPLY', ft, .42)), px, py, pz)
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .95
    L.new(F._bump(N, L, h, strength=1.0, dist=.0050), B.inputs['Normal'])
    return m


def fieldstone(name, seed=1, moss=.35, val=1.0):
    """Rounded river stones in the foot of a wall: weathered, lichen on them, moss on what looks up."""
    m, N, L, B, M = start(name)
    P, px, py, pz = lift(N, L, seed)
    nz = lambda s, d=5, r=.6, st=None: F._nz(N, L, s, detail=d, rough=r, stretch=st, vec=P)
    t = S.pbr(N, L, 'WornRock', S.box_vec(N, L, 1.1), box=True, blend=.3, keys=('Color', 'Displacement'))
    g = S.pbr(N, L, 'Rock020', S.box_vec(N, L, .8), box=True, blend=.3, keys=('Color', 'Displacement'))
    base = F._ramp(N, L, attr(N, 'tv'), [(0.0, (.135, .124, .105)), (.35, (.215, .198, .166)), (.65, (.290, .255, .200)), (1.0, (.385, .340, .268))])
    c = times(N, L, base, grey(N, L, t['Color'], 'WornRock', .4, 1.9, 1.3))
    c = times(N, L, c, grey(N, L, g['Color'], 'Rock020', .5, 1.6, .8))
    c = mul(N, L, c, F._ramp(N, L, nz(7.0, 6, .68), [(.34, (.62, .60, .57)), (.60, (1.16, 1.14, 1.10))]))
    c = mul(N, L, c, (val, val, val * .97))
    li = F._mask(N, L, nz(19.0, 6, .72), .60, .66)
    c = F._mix(N, L, M('MULTIPLY', li, .48), c, (.340, .335, .275))
    nzv = normal(N, L)[3]
    low = M('SUBTRACT', 1.0, F._mask(N, L, M('ADD', pz, M('MULTIPLY', M('SUBTRACT', nz(6.0, 5), .5), .18)), .0, .22))
    c = F._mix(N, L, M('MULTIPLY', low, .55), c, mul(N, L, c, (.46, .42, .36)))
    h = M('ADD', M('MULTIPLY', S.to_fac(N, L, t['Displacement']), 1.3), M('MULTIPLY', S.to_fac(N, L, g['Displacement']), .7))
    k = M('ADD', M('MULTIPLY', attr(N, 'moss'), .75), M('MULTIPLY', F._mask(N, L, nzv, -.05, .75), moss))
    c, h, mk = damp_green(N, L, c, h, P, k, px, py, pz)
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .90
    L.new(F._bump(N, L, h, strength=1.0, dist=.0060), B.inputs['Normal'])
    return m


def rooftile(name, moss=.5, val=1.2):
    """gd's old roof tile, its moss greener and darker: these lie in the shade of a ruin."""
    old = G.moss_col
    G.moss_col = lambda N, L, tile=.26, lo=None, hi=None: old(N, L, tile, lo=(.024, .030, .009), hi=(.118, .128, .036))
    try:
        return G.tile(name, moss=moss, val=val)
    finally:
        G.moss_col = old
