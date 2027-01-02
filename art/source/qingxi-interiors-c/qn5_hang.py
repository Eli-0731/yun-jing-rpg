"""QN05b: what hangs from the grocery's beam. References: art/references/QN05b/hanging-rope-sandals-hats-r5-cand-1.png and
hanging-incense-candles-r5-cand-1.png. Every piece has its lowest point at z = 0; 'hang_m' in model_info is the height of the loop or string it hangs by.
Repeated small parts (sandals, chillies, bulbs) are the same size, two or three shapes turned and bent differently."""
from math import sin, cos, pi, hypot, sqrt, atan2
import random
from mathutils import noise, Matrix
import qn5_kit as K
from qn5_kit import V, P, G
import qn5_mats as MM
import qn5_basket as BK
import gd30

ID = 'QN05b'
R1 = 'art/references/QN05b/hanging-rope-sandals-hats-r5-cand-1.png'
R2 = 'art/references/QN05b/hanging-incense-candles-r5-cand-1.png'


def pack(name, note, ref, objs, atlas=1024, close=None, **k):
    """Set it on z = 0 and centre it in x; the loop's height goes into the info."""
    pts = [v.co for o in objs for v in o.data.vertices]
    lo = min(p.z for p in pts)
    x = (min(p.x for p in pts) + max(p.x for p in pts)) / 2
    y = (min(p.y for p in pts) + max(p.y for p in pts)) / 2
    M = Matrix.Translation(V((-x, -y, -lo)))
    for o in objs:
        o.data.transform(M)
    d = dict(name_zh=name, note=note, origin='最低點 z=0，左右置中；往上掛', reference=ref, groups={'Goods': objs}, atlas={'Goods': atlas}, sharpen={'Goods': .5}, sharpen_normal={'Goods': .3}, ao_floor={'Goods': .25}, hung=True,
             info=dict(hang_m=round(-lo, 4)), boxes=None, close=close, **k)
    return d


def cordmat(r=.0030, base=(.300, .222, .125), name='HangCord', **k):
    return G.cord(name, base=base, r=r, pitch=r * 6, **k)


def loop_up(b, top, r=.0042, h=.085, w=.016, tails=True, seed=1):
    """The cord it hangs by: up from a knot, over (at z = 0), down again."""
    top = V(top)
    n = V((0, 0, 0))
    L = -top.z
    pts = P.smooth_line([top + V((-w * .5, 0, 0)), top + V((-w, 0, L * .35)), top + V((-w * .75, 0, L * .8)), top + V((0, 0, L - r)), top + V((w * .75, 0, L * .8)), top + V((w, 0, L * .35)), top + V((w * .5, 0, 0))], 4)
    K.rope(b, pts, r, 6, .6, seed * .3)


def wrap(b, c, axis, r, n, rc, seed=1, tv=.6, ell=1.0, side=(0, 1, 0)):
    """n turns of cord round something of radius r at c."""
    a = V(axis).normalized()
    s = a.cross(V(side)).normalized(); w = s.cross(a)
    m = int(14 * n)
    K.rope(b, [V(c) + a * rc * 2.0 * (k / 14 - n / 2) + (s * cos(2 * pi * k / 14) * ell + w * sin(2 * pi * k / 14)) * (r + rc * .8) for k in range(m + 1)], rc, 5, tv, seed * .37)


# ------------------------------------------------------------------ rope
def coil(b, top, a, h, n, r, seed, pk=None, yw=.045, segs=34, tv=.5, pinch=0.0):
    """n loops of one rope through the tie at top: a = half width, h = drop."""
    rng = random.Random(seed)
    for k in range(n):
        f = k * 2.39996
        q = (pk or r * 1.05 * sqrt(n)) * sqrt((k + .5) / n)
        o = V((0, q * cos(f), q * sin(f)))
        ak, hk = a * rng.uniform(.62, 1.06), h * (1 - .30 * rng.random() ** 1.6)
        y1 = yw * rng.uniform(-1, 1)
        sk, lean = rng.uniform(-.2, .2), rng.uniform(-.018, .018)
        pts = []
        for i in range(segs):
            t = 2 * pi * i / segs
            d = (1 - cos(t)) / 2
            x = ak * sin(t) * (1 - .18 * d) * (1 + .10 * sin(2 * t + sk * 9))
            if pinch:                                                                        # drawn together by a cord a little below the top
                x *= min(1.0, .36 + (hk * d / pinch) ** 1.6 * .64)
            pts.append(V(top) + o * (1 - d * .55) + V((x + lean * d, y1 * d + .007 * sin(3 * t + f), -hk * d ** .92 + .010 * sin(2 * t + f) * d)))
        K.rope(b, pts, r, 6, tv + rng.uniform(-.25, .25), rng.uniform(0, 2), close=True)


def rope_big():
    M = dict(rope=G.cord('BigRope', base=(.262, .200, .130), r=.0088, pitch=.058, dirt=.9), tie=cordmat(.0040, (.345, .255, .140)))
    b, t = K.buf(), K.buf()
    top = V((0, 0, -.150))
    coil(b, top, .150, .470, 15, .0088, 4, pk=.034, yw=.060)
    for sx in (-1, 1):
        c = top + V((sx * .024, 0, -.005))
        for k in range(3):
            K.ring(t, lambda a, k=k: (c + V((sx * (k - 1) * .0082, .0475 * cos(a), .0475 * sin(a))), V((0, cos(a), sin(a)))), 16, .0042, .0042, .6, seed=k, sides=5)
    loop_up(t, top + V((0, 0, .046)), .0052, w=.024)
    return pack('掛著的粗麻繩', '一條粗繩繞十五圈，兩處紮緊後吊起來；每圈鬆緊不同，下面自然散開。', R1, [b.obj('Rope', M['rope'], 0), K.P.outward(t.obj('Tie', M['tie'], 0))], close=[((.25, -.75, .45), (0, 0, .33))])


def rope_trio():
    M = dict(rope=G.cord('ThinRope', base=(.275, .205, .125), r=.0056, pitch=.036, dirt=.9), tie=cordmat(.0032, (.345, .255, .140)))
    b, t = K.buf(), K.buf()
    for k, (x, z, a, h, n) in enumerate(((-.115, -.235, .038, .400, 12), (.010, -.275, .034, .290, 11), (.125, -.205, .030, .190, 10))):
        top = V((x, .012 * (k - 1), z))
        coil(b, top, a, h, n, .0056, 20 + k, yw=.030, segs=30, pinch=.085)
        wrap(t, top + V((0, 0, -.034)), (0, 0, 1), .0225, 4, .0032, k, side=(0, 1, 0))
        K.rope(t, P.smooth_line([top + V((0, 0, .002)), top * .6 + V((0, 0, 0)), V((0, 0, -.020))], 3), .0032, 5, .6, k * .4)
    gd30.knot(t, (0, 0, -.022), (0, -1, 0), 3, .009)
    loop_up(t, (0, 0, -.026), .0034, w=.007)
    return pack('三綑細麻繩', '長短不同的三綑細繩，吊在同一個結上。', R1, [b.obj('Rope', M['rope'], 0), K.P.outward(t.obj('Tie', M['tie'], 0))])


# ------------------------------------------------------------------ straw sandals
def sandal(M, seed):
    """Heel at the origin, toe down -z, the side with the straps towards -y. One shape of outline; each is bent a little differently."""
    rng = random.Random(seed)
    L, N, m = .262, 15, 6
    half = lambda s: (.036 + .0125 * s) * (1 - max(0, (.10 - s) / .10) ** 2.4 * .62) * (1 - max(0, (s - .78) / .22) ** 2.3 * .70)
    bend, tw = rng.uniform(-.016, .016), rng.uniform(-.22, .22)
    def p(s, q, d):
        w = half(s)
        x = w * q
        y = -.0125 * abs(q) ** 2.6 + .020 * (2 * s - 1) ** 2 * -1 + bend * sin(pi * s) + d + .0018 * noise.noise(V((s * 9, q * 2, seed)))
        a = tw * (s - .5)
        return V((x * cos(a) - y * sin(a) + .004 * sin(4 * s + seed), x * sin(a) + y * cos(a), -L * s))
    b, c = K.buf(), K.buf()
    for side in (-1, 1):
        d = side * .0078
        K.grid(b, lambda i, j: p(i / N, 2 * j / m - 1, d), N, m, lambda i, j: (j / m * 6 + .5, i / N * 44), lambda i, j: (j / m * .1 + (.13 if side > 0 else 0), i / N * L), .5 + .1 * side, flip=side < 0)
    edge = [(s / 12, -1) for s in range(13)] + [(1, q / 2 - .5) for q in (0, 1, 2)][1:2] + [(1 - s / 12, 1) for s in range(13)]
    pts = [p(s, q * 1.02, 0) for s, q in edge]
    K.rope(c, pts, .0094, 6, .5, seed * .2, close=True)
    top = lambda s, q, h: p(s, q, -.006 - h)
    for x in (-1, 1):                                                                         # loops at the sides, the cords that cross over the foot
        K.rope(c, P.smooth_line([top(.90, .12 * x, .004), top(.72, .30 * x, .020), top(.50, -.25 * x, .026), top(.34, -.92 * x, .014), top(.30, -1.06 * x, .0)], 3), .0036, 5, .62, .3 * x + seed)
        K.rope(c, P.smooth_line([top(.36, 1.0 * x, .0), top(.40, .96 * x, .018), top(.47, .98 * x, .0)], 3), .0036, 5, .5, .9 * x + seed)
    K.rope(c, P.smooth_line([top(.20, -1.0, .0), top(.07, -.80, .020), top(.02, 0, .030), top(.07, .80, .020), top(.20, 1.0, .0)], 4), .0036, 5, .5, seed + 2)
    K.rope(c, P.smooth_line([top(.62, -1.0, .0), top(.60, -.4, .020), top(.60, .4, .020), top(.62, 1.0, .0)], 3), .0034, 5, .45, seed + 3)
    return [b.obj(f'Sole{seed}', M['straw'], 50), K.P.outward(c.obj(f'Cords{seed}', M['plait'], 0))]


def sandals():
    M = dict(straw=MM.stakes('Straw', base=(.365, .272, .152), strand=.0060, dust=.25, floor=0, depth=.0060), plait=G.cord('StrawPlait', base=(.350, .258, .140), r=.0058, pitch=.026, dirt=.8), tie=cordmat(.0034, (.360, .268, .145)))
    shapes = [sandal(M, s) for s in (1, 2, 3)]
    t, objs, n = K.buf(), [], 0
    top = V((0, 0, -.115))
    rng = random.Random(5)
    for z, r, k, a0, tilt in ((-.180, .058, 4, -pi / 2 + .25, .26), (-.245, .056, 4, -pi / 2 - .55, .20), (-.325, .044, 3, -pi / 2 + .1, .13)):
        for i in range(k):
            a = a0 + 2 * pi * i / k + rng.uniform(-.14, .14)
            R = Matrix.Translation(V((r * cos(a), r * sin(a), z + rng.uniform(-.014, .014)))) @ Matrix.Rotation(a + pi / 2, 4, 'Z') @ Matrix.Rotation(-tilt + rng.uniform(-.05, .05), 4, 'X') @ Matrix.Rotation(rng.uniform(-.22, .22), 4, 'Y')
            for o in shapes[n % 3]:
                objs.append(K.clone(o, R))
            p = R @ V((0, -.014, -.004))
            K.rope(t, P.smooth_line([p + V((0, 0, -.006)), p * .55 + top * .45 + V((0, 0, .012)), top + V((.006 * cos(a), .006 * sin(a), 0))], 3), .0030, 5, .6, n * .3)
            n += 1
    import bpy
    first = set()
    for o in objs:                                                                            # the first of every shape is baked, the others wear its picture
        m = o['uv_master']
        if m in first:
            o['copy'] = 1
        else:
            first.add(m); o.name = m + '_0'
    names = {m: m + '_0' for m in first}
    for o in objs:
        if o.get('copy'):
            o['uv_master'] = names[o['uv_master']]
        else:
            del o['uv_master']
    for s in shapes:
        for o in s:
            bpy.data.objects.remove(o, do_unlink=True)
    wrap(t, top + V((0, 0, .004)), (0, 0, 1), .0095, 4, .0036, 2)
    loop_up(t, top + V((0, 0, .010)), .0040, w=.010)
    return pack('一串草鞋', '十一隻草鞋掛成一串：橫編的稻草底、草辮滾邊、腳背交叉的繩。大小一樣，彎的角度不同。', R1, objs + [K.P.outward(t.obj('Tie', M['tie'], 0))], atlas=1024, close=[((.22, -.62, .36), (0, -.05, .26))])


# ------------------------------------------------------------------ bamboo hats
def hat(b, h, seed, R=.232, H=.138, r0=0.0, inner=False, seg=40):
    """A cone a little hollow, its brim bound between two split canes. b: weave, h: cane."""
    prof = lambda t: (R * t, H * (1 - t) ** 1.12)
    sl = hypot(R, H)
    k_ = R / sl
    w = lambda a, t: 1 + .018 * cos(2 * a + seed) + .012 * noise.noise(V((cos(a) * 2, sin(a) * 2, seed)))
    rows = 7 if r0 == 0 else 3
    def fn(off):
        def f(i, j):
            a, t = pi / 2 + 2 * pi * i / seg, max(.02, r0 + (1 - r0) * j / rows)
            r, z = prof(t)
            return V((r * w(a, t) * cos(a), r * w(a, t) * sin(a), z + off + .004 * t * sin(3 * a + seed)))
        return f
    def uv(i, j):
        a, t = (2 * pi * i / seg - pi) * k_, max(.02, r0 + (1 - r0) * j / rows)
        return (t * sl * sin(a) + seed * .7, -t * sl * cos(a))
    K.grid(b, fn(0), seg, rows, uv, lambda i, j: uv(i, j), .5, flip=True, close=True)
    if inner:
        K.grid(b, fn(-.0045), seg, 4 if r0 == 0 else 2, uv, lambda i, j: (uv(i, j)[0] + 1.0, uv(i, j)[1]), .4, close=True, small=.5) if False else K.grid(b, lambda i, j: fn(-.0045)(i, j * rows / 3), seg, 3, lambda i, j: uv(i, j * rows / 3), lambda i, j: (uv(i, j * rows / 3)[0] + 1.0, uv(i, j * rows / 3)[1]), .35, close=True, small=.6)
    rim = lambda dr, dz: (lambda a: (V(((R + dr) * w(a, 1) * cos(a), (R + dr) * w(a, 1) * sin(a), dz + .004 * sin(3 * a + seed))), V((cos(a), sin(a), 0))))
    K.ring(h, rim(.002, .0015), seg, .0062, .0046, .6, seed=seed)
    K.ring(h, rim(-.0045, -.0045), seg, .0056, .0042, .5, u0=.9, seed=seed + 1)
    for k in range(20):
        a = 2 * pi * (k + .3) / 20 + .04 * sin(seed + k)
        p, o = rim(-.001, -.001)(a)
        q = [(-.9, -.3), (1.0, -.25), (1.05, .45), (.1, 1.15), (-1.05, .7)]
        K.strap(h, [p + o * x * .0068 + V((0, 0, y * .0078)) for x, y in q], [o * x + V((0, 0, y + .01)) for x, y in q], .0058, .0009, .7, u0=k * .05)


def crown(h, t, z, seed):
    """Its top, bound with a turned cord."""
    for k, (r, dz) in enumerate(((.0205, -.0105), (.0150, -.0060), (.0100, -.0010), (.0055, .0035))):
        K.ring(t, lambda a, r=r, dz=dz: (V((r * cos(a), r * sin(a), z + dz)), V((cos(a), sin(a), .6))), 14, .0036, .0036, .55, u0=k * .2, seed=seed, sides=5)


def hat_mats():
    return dict(hex=MM.hexweave('HatWeave', base=(.300, .216, .122)), cane=MM.bamboo_split('HatCane', base=(.262, .188, .106)), tie=cordmat(.0036, (.330, .245, .135)))


def hats():
    M = hat_mats()
    obs, t = [], K.buf()
    rng = random.Random(2)
    for k in range(5):
        b, h = K.buf(), K.buf()
        hat(b, h, 3 + k, R=.232 + .002 * (k % 2), r0=0 if k == 0 else .52, inner=k == 4)
        tilt = .035 + .045 * k
        R = Matrix.Translation(V((-.007 * k + rng.uniform(-.004, .004), .004 * k, -.100 - .138 - .0375 * k))) @ Matrix.Rotation(-.9, 4, 'Z') @ Matrix.Rotation(tilt, 4, 'X') @ Matrix.Rotation(.9 + k * 1.3, 4, 'Z')
        for o in (b.obj(f'Hat{k}', M['hex'], 0), h.obj(f'HatRim{k}', M['cane'], 50)):
            o.data.transform(R); obs.append(o)
    crown(None, t, -.100 + .004, 1)
    loop_up(t, (0, 0, -.096), .0046, w=.012)
    return pack('一疊斗笠', '五頂竹斗笠套在一起掛著：六角孔的竹篾壓著乾竹葉，緣口用兩圈篾夾住綁緊，越下面歪得越多。', R1, obs + [K.P.outward(t.obj('Tie', M['tie'], 0))], atlas=1024, close=[((.28, -.62, .50), (0, -.05, .22))])


def hat_one():
    M = hat_mats()
    b, h, t = K.buf(), K.buf(), K.buf()
    hat(b, h, 11, inner=True)
    s = K.buf()
    for k in range(9):                                                                        # the ribs inside
        a = 2 * pi * k / 9 + .2
        d = V((cos(a), sin(a), 0))
        K.slat(s, d * .018 + V((0, 0, .121)), d * .222 + V((0, 0, .0005)), V((0, 0, -1)), .0078, .0035, k, .6, n=3, sag=-.0035)
    for x in (-1, 1):
        K.rope(t, P.smooth_line([V((x * .196, 0, .008)), V((x * .165, .006, -.075)), V((x * .085, -.004, -.185)), V((x * .006, 0, -.262))], 4), .0036, 5, .6, x + 2)
    gd30.knot(t, (0, 0, -.264), (0, -1, 0), 5, .0085)
    for k in range(3):
        K.rope(t, [V((0, 0, -.266)), V((.005 * (k - 1), .002, -.290)), V((.012 * (k - 1), 0, -.318))], .0026, 5, .5, k)
    obs = [b.obj('Hat', M['hex'], 0), h.obj('HatRim', M['cane'], 50), s.obj('Ribs', M['cane'], 40)]
    for o in obs:
        o.data.transform(Matrix.Translation(V((0, 0, -.238))) @ Matrix.Rotation(-.16, 4, 'X'))
    tt = K.P.outward(t.obj('Strap', M['tie'], 0)); tt.data.transform(Matrix.Translation(V((0, 0, -.238))) @ Matrix.Rotation(-.06, 4, 'X'))
    u = K.buf(); crown(None, u, -.100 + .002, 2); loop_up(u, (0, 0, -.098), .0042, w=.011)
    return pack('單頂斗笠', '看得到裡面的竹骨和竹葉襯，下面垂著繫帶。', R1, obs + [tt, K.P.outward(u.obj('Tie', M['tie'], 0))], atlas=1024, close=[((.30, -.70, .16), (0, 0, .36))])


# ------------------------------------------------------------------ strings of small goods
def sagline(b, w, drop, r=.0032, seed=1, n=18, up=.050):
    """A cord between two points at z = 0, w apart; returns height at x."""
    f = lambda x: -drop * (1 - (2 * x / w) ** 2)
    pts = [V((w * (k / n - .5), .002 * sin(k * 1.9), f(w * (k / n - .5)))) for k in range(n + 1)]
    K.rope(b, pts, r, 5, .6, 0)
    return f


def tuft(b, p, d, seed, r=.0028, ln=.03, n=3):
    rng = random.Random(seed)
    for k in range(n):
        e = V(p) + V(d).normalized() * ln * rng.uniform(.7, 1.1) + V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-.4, 1))) * ln * .4
        K.rope(b, [V(p), (V(p) + e) / 2 + V((0, 0, .003)), e], lambda t: r * .7 * (1 - .5 * t), 4, .6, k * .2)


def incense():
    M = dict(stick=MM.skin('IncenseStick', (.205, .118, .068), (.150, .084, .050), .4, 60, .5, .85, .0005, .15, tip=((.118, .012, .020), 'wear')), paper=G.paper('IncenseBand', base=(.520, .400, .225)), tie=cordmat())
    t, obs = K.buf(), []
    f = sagline(t, .66, .030)
    LN, r = .335, .0030
    for k in range(5):
        x = -.248 + .124 * k + (.006, -.004, .003, -.005, .004)[k]
        rng = random.Random(k)
        if k < 2:
            b = K.buf()
            row = 4                                                                          # packed six round one
            for q in range(-row, row + 1):
                for s in range(-row, row + 1):
                    if abs(q + s) > row:
                        continue
                    c = V(((q + s / 2) * r * 2.0, s * r * 1.732, 0)) + V((rng.uniform(-.0005, .0005), rng.uniform(-.0005, .0005), 0))
                    out = max(abs(q), abs(s), abs(q + s))
                    if out < row - 1:
                        pass
                    dz = rng.uniform(-.0035, .0035)
                    tv = rng.uniform(.2, .8)
                    zz = [(0 + dz, 0.0), (-LN * .76 + dz * .3, 0.0), (-LN * .765 + dz * .3, 1.0), (-LN + dz, 1.0)]
                    sg = 5 if out >= row - 1 else 4
                    a0 = atan2(c.y, c.x)
                    rg = [[b.vert(c + V((r * .97 * cos(a0 + 2 * pi * i / sg), r * .97 * sin(a0 + 2 * pi * i / sg), z)), tv, we) for i in range(sg)] for z, we in zz]
                    u0 = rng.uniform(0, 3)
                    if out >= row - 1:
                        for i0, i1 in ((0, 1), (1, 2), (2, 3)):
                            for i in range(sg):
                                g = [(u0 + i * .0037, zz[i0][0]), (u0 + (i + 1) * .0037, zz[i0][0]), (u0 + (i + 1) * .0037, zz[i1][0]), (u0 + i * .0037, zz[i1][0])]
                                b.face((rg[i0][i], rg[i0][(i + 1) % sg], rg[i1][(i + 1) % sg], rg[i1][i])[::-1], g[::-1], buv=[(p_ - u0 + 3.0, z_) for p_, z_ in g[::-1]], small=1.0 if i in (0, sg - 1) else .5)
                    b.face(rg[0], [(u0, .01 * i) for i in range(sg)], buv=[(c.x + r * cos(6.28 * i / sg), c.y + r * sin(6.28 * i / sg) + 2) for i in range(sg)], smooth=False)
                    b.face(rg[3][::-1], [(u0, .01 * i) for i in range(sg)], buv=[(c.x + r * cos(6.28 * i / sg) + .2, c.y + r * sin(6.28 * i / sg) + 2) for i in range(sg)], smooth=False)
            pb = K.buf()
            R_ = lambda a: .0270 * (1 - .050 * (1 - abs(cos(3 * a + .0)))) + .0012
            K.grid(pb, lambda i, j: V((R_(2 * pi * i / 24) * cos(2 * pi * i / 24) * (1 + .010 * sin(j * 2 + i)), R_(2 * pi * i / 24) * sin(2 * pi * i / 24), -LN * (.36 + .22 * j / 4) + .0022 * sin(i * 1.3 + k) * (j in (0, 4)))), 24, 4, lambda i, j: (i * .0072 + k, j * .018), lambda i, j: (i * .0072, -j * .018), .45, close=True, at=lambda i, j: dict(edge=.018 * min(j, 4 - j)), flip=True)
            tb = K.buf()
            wrap(tb, (0, 0, -LN * .47), (0, 0, 1), .0290, 2, .0024, k)
            K.rope(tb, P.smooth_line([V((-.014, 0, -.006)), V((-.011, .0, .012)), V((-.002, 0, .048)), V((.002, .002, .056)), V((.002, 0, .048)), V((.011, 0, .012)), V((.014, 0, -.006))], 3), .0028, 5, .6)
            wrap(tb, (0, 0, .014), (0, 0, 1), .010, 1.5, .0026, k)
            ms = [b.obj(f'Sticks{k}', M['stick'], 0), pb.obj(f'Band{k}', M['paper'], 0), K.P.outward(tb.obj(f'BandCord{k}', M['tie'], 0))]
            base = ms if k == 0 else base
            two = (base, ms)
            src = ms
        else:
            src = two[k % 2]
        zz = f(x) - .050
        R = Matrix.Translation(V((x, 0, zz))) @ Matrix.Rotation((.02, -.03, .015, .03, -.02)[k], 4, 'Y') @ Matrix.Rotation(k * 1.05, 4, 'Z')
        for o in src:
            if k < 2:
                o['keep'] = 1
                obs.append((o, R, False))
            else:
                obs.append((o, R, True))
    import bpy
    out = []
    for o, R, cp in obs:
        if cp:
            c = K.clone(o, R); c['copy'] = 1; out.append(c)
    for o, R, cp in obs:
        if not cp:
            o.data.transform(R); out.append(o)
    for s in (-1, 1):
        gd30.knot(t, (s * .33, 0, -.003), (0, -1, 0), 3, .0065)
        tuft(t, (s * .33, 0, 0), (s, 0, .6), 4 + s)
    return pack('五束線香', '每束六十一支，腳染紅，中間包一圈舊紙再綁線。', R2, out + [K.P.outward(t.obj('Tie', M['tie'], 0))], atlas=1024, close=[((.12, -.62, .28), (-.10, 0, .20))])


def lathe(b, prof, seg, rows, warp, c, uv=1.0, tv=.5, wear=None, buv=(0, 0)):
    """Closed at both ends: prof [(r, z)] from above down."""
    pts, ln = K.spline(prof, rows)
    rm = max(r for r, _ in pts)
    def fn(i, j):
        a = pi / 2 + 2 * pi * i / seg
        r, z = pts[j]
        r, z = warp(a, r, z) if warp else (r, z)
        return V(c) + V((r * cos(a), r * sin(a), z))
    return K.grid(b, fn, seg, rows, lambda i, j: (2 * pi * rm * i / seg * uv, ln * j / rows * uv), lambda i, j: (buv[0] + 2 * pi * rm * i / seg, buv[1] + ln * j / rows), tv, flip=True, close=True, wear=(lambda i, j: wear(j / rows)) if wear else None)


def candles():
    wax = lambda n, a, d: MM.skin(n, a, d, .30, 26, 0, .46, .0016, .40, tip=((.030, .022, .016), 'wear'), runs=.55)
    M = dict(red=wax('WaxRed', (.128, .010, .009), (.078, .008, .008)), ivory=wax('WaxIvory', (.395, .285, .140), (.270, .185, .085)), stick=MM.wood('CandleStick', base=(.150, .112, .078), foot=None, weather=.5, along=.6, across=.3), tie=cordmat(.0024, (.420, .335, .215)))
    t, obs = K.buf(), []
    z0 = -.075
    obs.append(K.timber('Stick', M['stick'], [(-.190, 0, z0), (-.05, .002, z0 + .003), (.08, -.002, z0 - .002), (.190, 0, z0 + .002)], .0165, .0160, ch=.0052, seg=.03, seed=4, tv=.5, rough=.0012, corner=2))
    rng = random.Random(6)
    for k in range(8):
        b = K.buf()
        g, s = k // 2, k % 2
        L = .215
        sd = k * 3.1
        prof = [(.0010, 0), (.0062, -.0012), (.0086, -.010), (.0100, -.05), (.0112, -L * .5), (.0120, -L * .85), (.0118, -L * .975), (.0070, -L), (.0008, -L - .0006)]
        def warp(a, r, z, sd=sd):
            d = max(0, noise.noise(V((1.3 * cos(a) * 1.4, 1.3 * sin(a) * 1.4, sd + z * 9)))) * .0026 + max(0, noise.noise(V((cos(a) * 3, sin(a) * 3, sd + z * 30))) - .08) * .0052
            return r + d * min(1, r / .008), z
        x = -.130 + .087 * g + (s - .5) * .0262
        top = z0 - .066 - .006 * (g % 2)
        lathe(b, prof, 11, 22, warp, (0, 0, 0), tv=.45 + .1 * s)
        o = b.obj(f'Candle{k}', M['red' if g < 2 else 'ivory'], 0)
        o.data.transform(Matrix.Translation(V((x, .002 * s, top))) @ Matrix.Rotation(rng.uniform(-.03, .03), 4, 'Y'))
        obs.append(o)
        sx = -1 if s == 0 else 1
        if s == 0:
            xm = x + .0131
            K.rope(t, P.smooth_line([V((xm - .0131, 0, top - .002)), V((xm - .0120, -.003, top + .022)), V((xm - .004, -.0105, z0 - .004)), V((xm - .001, -.0030, z0 + .0112)), V((xm + .001, .0105, z0)), V((xm + .004, .002, z0 - .0140)), V((xm + .0120, -.002, top + .022)), V((xm + .0131, .002, top - .002))], 3), .0024, 5, .6, k)
            wrap(t, (xm, -.002, z0 - .0155), (0, 0, 1), .0042, 2, .0020, k)
    for s in (-1, 1):
        wrap(t, (s * .165, 0, z0 + .001), (1, 0, 0), .0092, 3, .0026, 3 + s, side=(0, 1, 0))
        K.rope(t, P.smooth_line([V((s * .165, 0, z0 + .010)), V((s * .172, .001, z0 + .045)), V((s * .186, 0, -.003))], 3), .0030, 5, .6, s)
        tuft(t, (s * .186, 0, -.004), (s * .4, 0, 1), 9 + s)
    return pack('成對的蠟燭', '紅的兩對、舊蠟黃的兩對，蠟油垂下來凝在身上；燭芯連在一起掛在木棍上。', R2, obs + [K.P.outward(t.obj('Tie', M['tie'], 0))], atlas=1024, close=[((.10, -.55, .24), (-.05, 0, .14))])


def gourds():
    M = dict(gourd=MM.skin('Gourd', (.300, .178, .080), (.165, .086, .037), .8, 16, 0, .58, .0012, .50, blot=.75), stem=MM.wood('GourdStem', base=(.150, .105, .062), foot=None, along=.3, across=.2), tie=cordmat(.0034))
    t, obs, s_ = K.buf(), [], K.buf()
    f = sagline(t, .74, .115, .0036)
    P0 = [(.0035, 0), (.009, -.008), (.030, -.050), (.040, -.095), (.034, -.130), (.028, -.152), (.040, -.182), (.068, -.225), (.075, -.268), (.062, -.315), (.030, -.338), (.0008, -.342)]
    for k, (x, s, dr) in enumerate(((-.285, 1.0, .030), (-.115, .80, .038), (.035, .74, .042), (.168, .56, .058), (.282, .44, .046))):
        b = K.buf()
        g = 1 + .05 * sin(k * 2)
        pr = [(r * s * (g if z < -.15 else 1), z * s) for r, z in P0]
        def warp(a, r, z, k=k, s=s):
            return r * (1 + .05 * noise.noise(V((cos(a) * 1.3, sin(a) * 1.3, z * 9 + k * 5)))), z
        lathe(b, pr, 20 if s > .7 else 16, 20 if s > .7 else 15, warp, (0, 0, 0), tv=(.45, .55, .40, .62, .5)[k])
        o = b.obj(f'Gourd{k}', M['gourd'], 0)
        top = V((x, 0, f(x) - dr))
        R = Matrix.Translation(top) @ Matrix.Rotation((.06, -.05, .04, -.07, .05)[k], 4, 'Y') @ Matrix.Rotation(k * 1.9, 4, 'Z')
        o.data.transform(R); obs.append(o)
        K.rope(s_, P.smooth_line([top + V((0, 0, -.006 * s)), top + V((.002, 0, .010 * s)), top + V((.008 * s * (-1) ** k, .002, .024 * s))], 3), lambda q, s=s: .0052 * s * (1 - .25 * q) + .0008, 6, .5, k, caps=True)
        K.rope(t, P.smooth_line([top + V((.002, 0, .010 * s)), (top + V((x, 0, f(x)))) / 2 + V((.003, .003, 0)), V((x, 0, f(x)))], 3), .0028, 5, .6, k)
        wrap(t, top + V((.002, 0, .008 * s)), (0, 0, 1), .0055 * s + .0012, 2, .0022, k)
        gd30.knot(t, (x, -.002, f(x)), (0, -1, 0), k, .0060)
        if k == 0:
            wrap(t, top + R.to_3x3() @ V((0, 0, -.150 * s)), R.to_3x3() @ V((0, 0, 1)), .0295, 2, .0030, 7)
    for s in (-1, 1):
        tuft(t, (s * .37, 0, 0), (s, 0, .8), 5 + s)
    return pack('一串葫蘆', '大小五個老葫蘆，皮色深淺不一、有斑點。', R2, obs + [K.P.outward(s_.obj('Stems', M['stem'], 0)), K.P.outward(t.obj('Tie', M['tie'], 0))], atlas=1024, close=[((-.05, -.72, .42), (-.14, 0, .18))])


def chillies():
    M = dict(skin=MM.skin('Chilli', (.172, .015, .011), (.070, .008, .007), .6, 60, .85, .40, .0022, .08, tip=((.160, .112, .050), 'wear')), tie=cordmat(.0030))
    t, obs = K.buf(), []
    f = sagline(t, .70, .085, .0036)
    def chilli(k):
        b = K.buf()
        rng = random.Random(40 + k)
        L, bow, N = .100, rng.uniform(.008, .022), 6
        st = [(0.0, .0017, 1), (.016, .0017, 1), (.020, .0042, 1), (.0225, .0052, 0), (.032, .0078, 0), (.050, .0073, 0), (.068, .0054, 0), (.084, .0030, 0), (L + .012, .0005, 0)]
        prev = None
        for z, r, we in st:
            q = max(0, (z - .02) / L)
            c = V((bow * sin(2.2 * q), .35 * bow * sin(4 * q + k), -z))
            rg = [b.vert(c + V((cos(2 * pi * i / N), sin(2 * pi * i / N), 0)) * r * (1 + .75 * noise.noise(V((i * 1.7, z * 70, k * 7))) * (1 - we)), .5, we) for i in range(N)]
            if prev:
                for i in range(N):
                    g = [(i * .007, prev[1]), ((i + 1) * .007, prev[1]), ((i + 1) * .007, z), (i * .007, z)]
                    b.face((prev[0][i], prev[0][(i + 1) % N], rg[(i + 1) % N], rg[i])[::-1], g[::-1], buv=g[::-1])
            prev = (rg, z)
        return b.obj(f'Chilli{k}', M['skin'], 0)
    shapes = [chilli(k) for k in range(4)]
    rng = random.Random(12)
    n = 0
    for x0 in [-.325 + .650 * i / 26 for i in range(27)]:                                      # tied on by the half dozen
        m = 6
        zz = f(x0)
        for j in range(m):
            a = 2 * pi * j / m + rng.uniform(-.5, .5)
            dz = (-.002, -.014, -.030, -.050, -.072, -.098)[j] * (1 - .62 * abs(x0) / .32) * rng.uniform(.8, 1.15)
            p = V((x0 + rng.uniform(-.012, .012), .0125 * sin(a) * (1 + .12 * j), zz - .002 + dz))
            R = Matrix.Translation(p) @ Matrix.Rotation(-.11 * sin(a) * 2.0, 4, 'X') @ Matrix.Rotation(rng.uniform(-.30, .30), 4, 'Y') @ Matrix.Rotation(rng.uniform(0, 6.28), 4, 'Z')
            s = shapes[n % 4]
            o = K.clone(s, R)
            o['copy'] = 1
            obs.append(o)
            n += 1
        K.rope(t, [V((x0, -.003, zz + .003)), V((x0 + .002, .003, zz - .030)), V((x0 - .002, -.002, zz - .075 * (1 - .5 * abs(x0) / .32)))], .0021, 4, .5, x0)
    for k, s in enumerate(shapes):
        s.data.transform(Matrix.Translation(V((-.05 + .03 * k, -.012, f(0) - .02)))); obs.append(s)
    for s in (-1, 1):
        tuft(t, (s * .35, 0, 0), (s, 0, .7), 2 + s)
    return pack('一串乾辣椒', '一百六十多條曬皺的紅辣椒綁在繩上，蒂頭乾黃。', R2, obs + [K.P.outward(t.obj('Tie', M['tie'], 0))], atlas=1024, close=[((.10, -.48, .20), (0, 0, .13))])


def garlic():
    M = dict(skin=MM.skin('GarlicSkin', (.470, .380, .275), (.360, .235, .200), .25, 30, .75, .55, .0010, .12, tip=((.255, .185, .105), 'wear')), straw=G.cord('GarlicStem', base=(.330, .250, .140), r=.0066, pitch=.05, strands=4, dirt=.7), tie=cordmat(.0030))
    t, obs, w = K.buf(), [], K.buf()
    def bulb(k):
        b = K.buf()
        pr = [(.0026, .034), (.0042, .022), (.0095, .012), (.0205, .000), (.0250, -.012), (.0218, -.025), (.0105, -.0325), (.0006, -.0335)]
        lathe(b, pr, 18, 11, lambda a, r, z: (r * (1 + .085 * abs(sin(4.5 * a + k)) ** .7 * min(1, max(0, (.016 - z) / .02)) - .045), z), (0, 0, 0), tv=.45 + .1 * k, wear=lambda q: max(0, 1 - q * 9))
        rng = random.Random(k)
        for i in range(7):
            a = 2 * pi * i / 7
            K.rope(b, [V((.004 * cos(a), .004 * sin(a), -.031)), V((.008 * cos(a), .008 * sin(a), -.039)), V((.011 * cos(a + .5), .011 * sin(a + .5), -.045 - .004 * rng.random()))], .0009, 3, .4, i * .1)
            for v in range(len(b.at['wear']) - 9, len(b.at['wear'])):
                b.at['wear'][v] = 1.0
        return b.obj(f'Bulb{k}', M['skin'], 0)
    sh = [bulb(0), bulb(1), bulb(2)]
    rng = random.Random(3)
    L = .46
    for s in range(3):                                                                        # the plait
        K.rope(w, [V((.0105 * sin(2 * pi * (q * 5.5 + s / 3)), .0070 * sin(4 * pi * (q * 5.5 + s / 3)), -.075 - L * q)) for q in (i / 44 for i in range(45))], lambda q: .0074 * (1 - .35 * q), 6, .4 + .15 * s, s * .5)
    for i in range(24):
        z = -.120 - .405 * (i / 23)
        a = i * 2.399 + rng.uniform(-.2, .2)
        R = Matrix.Translation(V((.0355 * cos(a), .0290 * sin(a), z))) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(.75 + rng.uniform(-.18, .18) + pi * 0, 4, 'Y') @ Matrix.Rotation(rng.uniform(0, 6.28), 4, 'Z')
        R = Matrix.Translation(V((.0355 * cos(a), .0290 * sin(a), z))) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(-(.85 + rng.uniform(-.2, .2)), 4, 'Y') @ Matrix.Rotation(rng.uniform(0, 6.28), 4, 'Z')
        if i < 3:
            sh[i].data.transform(R); obs.append(sh[i])
            sh[i]['R'] = [q for r in R for q in r]
        else:
            s = sh[i % 3]
            R0 = Matrix([s['R'][j * 4:j * 4 + 4] for j in range(4)])
            o = K.clone(s, R @ R0.inverted()); o['copy'] = 1; obs.append(o)
    for i in range(9):                                                                        # loose straw at both ends
        a = i * .7
        K.rope(w, [V((.005 * cos(a), .004 * sin(a), -.085)), V((.008 * cos(a), .006 * sin(a), -.050)), V((.017 * cos(a), .012 * sin(a), -.006 - .012 * rng.random()))], lambda q: .0032 * (1 - .5 * q), 4, .5, i * .1)
        if i % 2:
            K.rope(w, [V((.004 * cos(a), .003 * sin(a), -.070 - L)), V((.011 * cos(a), .008 * sin(a), -.095 - L)), V((.022 * cos(a), .015 * sin(a), -.118 - L - .012 * rng.random()))], lambda q: .0026 * (1 - .6 * q), 4, .5, i * .1)
    wrap(t, (0, 0, -.072), (0, 0, 1), .0125, 4, .0030, 3)
    return pack('一辮蒜頭', '二十四顆蒜編成一辮，皮帶紫紋，根鬚還在。', R2, obs + [K.P.outward(w.obj('Plait', M['straw'], 0)), K.P.outward(t.obj('Tie', M['tie'], 0))], atlas=1024, close=[((.14, -.42, .36), (0, 0, .30))])


def hang_baskets():
    M = dict(weave=MM.stakes('SmallBasket', base=(.270, .196, .112), strand=.0052, dust=.30, floor=0, depth=.0030), cane=MM.bamboo_split('SmallBasketCane', base=(.240, .172, .098)), tie=cordmat(.0036))
    b, h, t = K.buf(), K.buf(), K.buf()
    obs = []
    x0 = V((0, 0, -.03))
    zs = ((-.335, .010, .010, .092), (-.505, -.085, -.030, .084), (-.580, .092, .010, .070), (-.760, -.030, .020, .082), (-.900, .070, -.010, .060))
    for k, (z, x, y, r) in enumerate(zs):                                                     # z: the floor of each
        bb, hh = K.buf(), K.buf()
        H = r * .92
        pr = [(r * .68, 0), (r * .84, H * .18), (r * .97, H * .5), (r, H * .82), (r * .97, H)]
        n = 2 * int(pi * r / .0125)
        w = BK.basket(bb, hh, pr, n, .0054, 24, 6, 7 * k + 1, t=.0035, rim=(.0052, .0042), oval=.05, amp=.05)
        an = .25 + k * .9
        top = BK.handle(hh, w, r * .97, H, r * 1.02, k, an, .0036, down=.03)
        for o in (bb.obj(f'Basket{k}', M['weave'], 0), hh.obj(f'BasketCane{k}', M['cane'], 50)):
            o.data.transform(Matrix.Translation(V((x, y, z))) @ Matrix.Rotation(.05 * (-1) ** k, 4, 'X'))
            obs.append(o)
        p = V((x, y, z)) + top
        K.rope(t, P.smooth_line([p - V((0, 0, .012)), p * .7 + V((0, 0, .3 * (p.z + .09))), V((.004 * (k - 2), 0, -.075))] if k else [p - V((0, 0, .012)), V((0, 0, -.12)), V((0, 0, -.075))], 4), .0034, 5, .6, k * .3)
        wrap(t, p - V((0, 0, .007)), V((cos(an), sin(an), 0)), .0070, 2.5, .0030, k, side=(0, 0, 1))
    gd30.knot(t, (0, 0, -.078), (0, -1, 0), 3, .0095)
    loop_up(t, (0, 0, -.080), .0036, w=.008)
    return pack('一串小竹籃', '五個小提籃吊在一條繩上，粗篾圍著直篾一上一下編。', R2, obs + [K.P.outward(t.obj('Tie', M['tie'], 0))], atlas=1024, close=[((.20, -.66, .75), (0, 0, .58))])


def pole():
    M = dict(pole=G.culm('HangPole', base=(.280, .190, .096), blotch=.45), tie=G.cord('PoleRope', base=(.275, .200, .118), r=.0062, pitch=.036))
    b, t = K.buf(), K.buf()
    W, up = 2.55, .62
    K.culm(b, (-W / 2, 0, 0), (W / 2, 0, .006), .0215, .0190, 3, 10, .29, .5, sag=(0, 0, -.018), ref=(0, 0, 1))
    for s in (-1, 1):
        x = s * .98
        for q in (-.5, .5, 1.5):
            K.ring(t, lambda a, q=q: (V((x + q * .0125, .0265 * cos(a), .0265 * sin(a) - .004)), V((0, cos(a), sin(a)))), 16, .0060, .0060, .5, seed=int(q * 2), sides=6)
        K.rope(t, P.smooth_line([V((x, -.006, .020)), V((x + .002, -.003, .15)), V((x - .002, .002, up * .7)), V((x, 0, up))], 5), .0062, 6, .5, s + 1)
        gd30.knot(t, (x, -.030, .004), (0, -1, 0), 4 + s, .0115)
        gd30.ends(t, (x, -.030, .0), (0, -1, 0), 5 + s, 2, .11, .0050)
    obs = [K.P.outward(b.obj('Pole', M['pole'], 32)), K.P.outward(t.obj('Ropes', M['tie'], 0))]
    d = pack('掛貨的竹竿', '一根長竹竿，兩頭用粗麻繩吊在樑下，被貨壓得微彎。', 'art/references/QN05a/shop-inside-r5-cand-2.png', obs, atlas=1024)
    return d


ITEMS = dict(HangPole=pole, Rope=rope_big, RopeTrio=rope_trio, Sandals=sandals, Hats=hats, HatOne=hat_one, Incense=incense, Candles=candles, Gourds=gourds, Chillies=chillies, Garlic=garlic, HangBaskets=hang_baskets)
