"""QN07: the same empty house after somebody cleaned it, fifth round: the swept floor, the tiles in a corner pile, the broom, the straw mat over the hole, the stool.
References: art/references/QN07/clean-props-three-view-cand-1.png, swept-floor-views-cand-3.png, cleaned-scene-cand-1.png, art/references/QN06/props-three-view-cand-1.png.
"""
from math import sin, cos, pi, hypot, exp, sqrt, atan2
import random
import numpy as np
import bpy
from mathutils import noise, Matrix, Euler
import qn5_kit as K
from qn5_kit import V, P, G, F, S
import qn5_mats as MM
import qn6_roof as RF
import qn6_plants as PL
import qn6_debris as D
import gd30

ID = 'QN07'
PROPS = 'art/references/QN07/clean-props-three-view-cand-1.png'


# ------------------------------------------------------------------ the swept floor
def strokes(seed=3, res=.0019, X0=3.25, Y0=2.75):
    """What a stiff broom leaves: one arc after another, the sweeper walking backwards from the far corner to the pile; a later stroke wipes the one
    under it. Returns (line, loose): the scratches 0-1 round .5, and the little banks of dust where a stroke ended."""
    rng = random.Random(seed)
    nr = np.random.default_rng(seed)
    W, H = int(2 * X0 / res), int(2 * Y0 / res)
    line, loose = np.full((H, W), .5, np.float32), np.zeros((H, W), np.float32)
    pile = np.array((-2.75, 2.25))
    todo = []
    for gx in np.arange(-3.3, 3.5, .46):
        for gy in np.arange(-2.9, 2.9, .38):
            c = np.array((gx + rng.gauss(0, .10), gy + rng.gauss(0, .09)))
            todo.append((-np.hypot(*(c - pile)) + rng.gauss(0, .22), c))
    todo.sort(key=lambda t: t[0])                                                            # farthest from the pile first
    for _, c in todo:
        d = pile - c
        a = atan2(d[1], d[0]) * .55 + (pi * .5) * .45 + rng.gauss(0, .16)                    # he faces the corner, more or less
        R, w, span = rng.uniform(.90, 1.35), rng.uniform(.36, .54), rng.uniform(1.0, 1.5)
        o = c - np.array((cos(a), sin(a))) * R                                               # where he stands
        x0, x1 = (int((v + X0) / res) for v in (c[0] - 1.25, c[0] + 1.25)); y0, y1 = (int((v + Y0) / res) for v in (c[1] - 1.25, c[1] + 1.25))
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        if x1 <= x0 or y1 <= y0:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1) * res - X0 - o[0], np.arange(y0, y1) * res - Y0 - o[1])
        r, t = np.hypot(X, Y), np.arctan2(Y, X) - a
        t = (t + pi) % (2 * pi) - pi
        side = 1 if rng.random() < .8 else -1
        t = t * side
        r = r + .020 * np.sin(t * rng.uniform(2, 4) + rng.uniform(0, 6)) + .05 * t * t       # his arm is no compass
        u = (r - R) / (w / 2)
        prof = nr.normal(0, 1, 260); k = np.ones(3) / 3
        fine = np.convolve(prof, k, 'same'); broad = np.convolve(nr.normal(0, 1, 260), np.ones(13) / 13, 'same') * 1.6
        q = np.clip((u + 1.3) / 2.6 * 250, 0, 258); i = q.astype(int); f = q - i
        ridge = (fine[i] * (1 - f) + fine[i + 1] * f) * .30 + (broad[i] * (1 - f) + broad[i + 1] * f) * .22
        lift = .55 + .45 * np.cos(np.clip(t / span, -1, 1) * 2.2 + .5)                        # pressed hardest in the middle of the stroke
        m = np.clip((1 - np.abs(u)) / .28, 0, 1) * np.clip((span / 2 - t) / .05, 0, 1) * np.clip((t + span / 2) / .25, 0, 1)
        bite = np.clip(fine[i] * .5 + .75, 0, 1)
        m = m * np.clip(bite + .35, 0, 1)
        s_ = np.s_[y0:y1, x0:x1]
        line[s_] = line[s_] * (1 - m) + (.5 + ridge * lift) * m
        bank = np.exp(-((t - span / 2) / .035) ** 2) * np.clip((1 - np.abs(u)) / .3, 0, 1) * (.4 + .6 * np.clip(broad[i] + .5, 0, 1))
        loose[s_] = np.maximum(loose[s_] * (1 - m), bank * rng.uniform(.3, 1.0))
    return np.clip(line, 0, 1), np.clip(loose, 0, 1)


def swept_image():
    a, b = strokes()
    im = bpy.data.images.new('Swept', a.shape[1], a.shape[0], alpha=False, float_buffer=True)
    im.colorspace_settings.name = 'Non-Color'
    px = np.ones((*a.shape, 4), np.float32); px[..., 0], px[..., 1], px[..., 2] = a, b, 0
    im.pixels.foreach_set(px.ravel()); im.pack()
    return im


def floor_swept():
    rng = random.Random(4)
    M = D.mats()
    gs = D.skin(D.ground_mat('SweptFloor', swept=swept_image()), 5, .006)
    up = D.over(gs)
    bufs = dict(tile=K.buf(), lime=K.buf(), mud=K.buf())
    flatm = lambda x, y, z=.002: Matrix.Translation(up(x, y)[0] + V((0, 0, z))) @ Euler((rng.gauss(0, .1), rng.gauss(0, .1), rng.uniform(0, 6.28))).to_matrix().to_4x4()
    for i in range(80):                                                                      # crumbs the broom missed: along the walls and by the pile
        w = rng.randrange(5); t = rng.uniform(-1, 1); o = abs(rng.gauss(0, .05)) + .10
        x, y = ((t * 2.9, 2.64 - o), (t * 2.9, -2.64 + o), (3.14 - o, t * 2.4), (-3.14 + o, t * 2.4), (-2.72 + abs(rng.gauss(0, .5)) + .1, 2.2 - abs(rng.gauss(0, .5))))[w]
        if w == 1 and abs(x) < .7:
            continue
        s = rng.uniform(.006, .020)
        if i % 4 == 0:
            D.piece(bufs, dict(k='shard', seed=i, size=s * 2.2, tv=rng.random(), moss=.1), flatm(x, y))
        elif i % 4 == 1:
            D.piece(bufs, dict(k='flake', seed=i, size=s * 2.0, tv=rng.random(), moss=.1), flatm(x, y))
        else:
            D.piece(bufs, dict(k='mud', seed=i, size=(s * 1.3, s, s * .7), tv=rng.random(), moss=0), flatm(x, y, s * .3))
    lit = [b.obj(n, M[n], 35) for n, b in bufs.items() if b.f]
    for o in gs + lit:
        for v in o.data.vertices:
            v.co.z = max(0, v.co.z)
    return D.flat(gs + lit, name_zh='掃過的泥地', note='整片地面左右兩張：竹掃帚一帚一帚掃出來的弧線，從門口往左後角的瓦堆掃，後一帚蓋掉前一帚，收帚的地方留一小道土；牆腳還有沒掃到的碎屑。', info={}, boxes=None, atlas={'GroundL': 2048, 'GroundR': 2048, 'Crumbs': 512}, groups={'GroundL': gs[:1], 'GroundR': gs[1:], 'Crumbs': lit},
                  origin='房間中心，貼地', reference='art/references/QN07/swept-floor-views-cand-3.png', close=[((.9, -2.2, 1.6), (-.9, .6, 0)), ((.2, -.9, .9), (-.5, .2, 0))])


# ------------------------------------------------------------------ the pile
def tile_pile():
    rng = random.Random(9)
    M = D.mats()
    g = lambda x, y: D.mound(x, y, .62, .58, .10, 8.0)
    pcs, st, z = [], [], .22
    for n, r0 in [(9, .30)] * 3 + [(8, .26)] * 4 + [(6, .20)] * 4 + [(4, .13)] * 4 + [(3, .08)] * 3:
        got = []
        for _ in range(900):
            if len(got) == n:
                break
            a, r = rng.uniform(0, 2 * pi), r0 * 1.35 * sqrt(rng.random())
            x, y = -.02 + r * cos(a), .02 + r * sin(a) * .95
            if all(hypot(x - q[0], y - q[1]) > .165 for q in got):
                got.append((x, y))
        for x, y in got:
            u, sd = rng.random(), len(pcs) + 900
            if u < .48:
                p = dict(k='tile', seed=sd, tv=max(0, min(1, rng.gauss(.45, .2))), moss=rng.uniform(.0, .4), broken=1.0 if rng.random() < .45 else 0.0)
            elif u < .92:
                p = dict(k='shard', seed=sd, size=rng.uniform(.08, .17), tv=max(0, min(1, rng.gauss(.45, .2))), moss=rng.uniform(.0, .4))
            else:
                p = dict(k='mud', seed=sd, size=(rng.uniform(.04, .075), rng.uniform(.035, .055), rng.uniform(.03, .045)), tv=rng.uniform(.2, .8), moss=0, boxy=.28)
            pcs.append(p); st.append(Matrix.Translation(V((x, y, z + rng.uniform(-.02, .02)))) @ Euler((rng.gauss(0, .4) + pi * (rng.random() < .15), rng.gauss(0, .4), rng.uniform(0, 6.28))).to_matrix().to_4x4())
        z += .13
    at = D.settle('TilePile', pcs, st, g, [((-.40, -3), (-.40, .40)), ((-.40, .40), (3, .40))], 200)
    bufs = dict(tile=K.buf(), lime=K.buf(), mud=K.buf())
    for p, m in zip(pcs, at):
        if m.translation.z > -.2 and hypot(*m.translation.xy) < .95:
            D.piece(bufs, p, m)
    b, n = K.buf(), 30
    def e(i, j):
        x, y = -.44 + 1.15 * i / n, -.70 + 1.14 * j / n
        r = hypot(x / .66, y / .62)
        return V((x, y, g(x, y) + .010 - .032 * max(0, min(1, (r - .70) / .30)) ** 2 + .006 * noise.noise(V((x * 14, y * 14, 2)))))
    K.grid(b, e, n, n, lambda i, j: (i * .038, j * .038), lambda i, j: (i * .038, j * .038), .5)
    obs = [b.obj('Dust', M['earth'], 0)] + [x.obj(q, M[q], 35) for q, x in bufs.items() if x.f]
    up = D.over(obs)
    lv, tw = (PL.Leaves(PL.DRY), PL.Leaves(D.BROAD)), K.buf()
    for _ in range(42):                                                                      # the leaves went on the same pile
        a, r = rng.uniform(-pi * .75, pi * .25), rng.uniform(.25, .62)
        h, q = up(r * cos(a), r * sin(a))
        if h:
            D.fall(lv, rng, h, q, .085)
    for _ in range(12):
        x, y = rng.gauss(0, .22), rng.gauss(0, .22); h, q = up(x, y)
        if h:
            D.twig(tw, rng, h, rng.uniform(.10, .26), .0026)
    obs += [l.obj(f'Leaves{i}', M['leaf'], 20) for i, l in enumerate(lv)] + [tw.obj('Twigs', M['twig'], 0)]
    return D.flat(obs, name_zh='掃成一堆的碎瓦', note='掃到左後角的碎瓦，靠著兩道牆堆成尖堆；一百多片瓦、碎片和土塊用物理模擬落定，堆腳是掃過來的土和枯葉。原點在堆的正下方，兩道牆在 −X 和 +Y 方向 0.4 公尺。', info=dict(double_sided=True), sink=True, boxes=[(-.38, -.38, 0, .38, .38, .32)], reference=PROPS, close=[((.9, -1.3, .9), (0, 0, .14))])


# ------------------------------------------------------------------ the broom
def broom():
    rng = random.Random(6)
    M = dict(bam=G.bamboo('BroomPole', base=(.235, .170, .092)), tw=MM.skin('BroomTwig', (.215, .155, .090), (.105, .070, .042), .5, 40., .6, .8, .0006, .35, None), rope=G.hemp('BroomRope'))
    b, t, r = K.buf(), K.buf(), K.buf()
    HZ = .60                                                                                 # where the twigs are tied in
    K.culm(b, (0, 0, .36), (.006, 0, 1.52), .0165, .0140, seed=2, N=9, gap=.155, tv=.5, bow=.008)
    for i in range(250):
        f = (i + .5) / 250
        sx = 2 * rng.random() - 1; sy = rng.gauss(0, .42)
        x0, y0 = sx * .034, max(-1, min(1, sy)) * .026
        x1, y1 = sx * (.255 + .03 * rng.random()) * (1 if rng.random() > .1 else 1.15), sy * .075 + rng.gauss(0, .008)
        z1 = .012 + .05 * abs(sx) ** 2 + rng.random() ** 2 * .10
        z0 = HZ + rng.uniform(.0, .055)
        mid = V((x0 + (x1 - x0) * .42, y0 + (y1 - y0) * .5, z0 + (z1 - z0) * .45)) + V((rng.gauss(0, .006), rng.gauss(0, .005), 0))
        p = P.smooth_line([V((x0, y0, z0)), V((x0 * 1.2, y0 * 1.15, HZ - .07)), mid, V((x1, y1, z1))], 2)
        rr = rng.uniform(.0016, .0027); tv = rng.random()
        K.reed(t, p, lambda q: rr * (1 - .62 * q), tv, roll=rng.uniform(0, 2.1))
        for _ in range(rng.choice((0, 1, 1, 2))):                                            # side twigs toward the ends
            k = rng.randrange(3, len(p) - 1); d = (p[k + 1] - p[k]).normalized()
            e = p[k] + (d + V((rng.gauss(0, .35), rng.gauss(0, .25), 0))).normalized() * rng.uniform(.05, .13)
            e.z = max(.006, e.z)
            K.reed(t, [p[k], p[k].lerp(e, .5) + V((0, 0, .004)), e], lambda q: rr * .55 * (1 - .5 * q), tv, roll=rng.uniform(0, 2.1))
    for z, hw, hd, turns in ((HZ + .012, .040, .030, 4), (HZ - .075, .058, .034, 3), (HZ - .175, .102, .040, 3)):
        for k in range(turns):
            n = 30
            K.rope(r, [V((hw * 1.04 * cos(2 * pi * i / n), hd * 1.12 * sin(2 * pi * i / n), z - .0085 * k + .003 * sin(4 * pi * i / n + k))) for i in range(n)], .0044, 6, .5, close=True)
        gd30.knot(r, V((hw * .3, -hd * 1.15, z - .008)), V((0, -1, 0)), 5 + turns, r=.0085)
    gd30.ends(r, V((.014, -.036, HZ - .01)), V((0, -1, 0)), 3, 2, .07, .0040)
    obs = [b.obj('Pole', M['bam'], 40), t.obj('Twigs', M['tw'], 0), P.outward(r.obj('Rope', M['rope'], 0))]
    T = Matrix.Rotation(-.215, 4, 'X')                                                       # it leans back against the wall behind it
    for o in obs:
        o.data.transform(T)
    lo = min(v.co.z for o in obs for v in o.data.vertices)
    for o in obs:
        o.data.transform(Matrix.Translation(V((0, 0, -lo))))
    return D.flat(obs, name_zh='竹掃帚', note='竹竿柄、一把帶小枝的竹枝散成扇形，麻繩綁三道；往後斜靠，柄頂在原點後面（+Y）約 0.33 公尺，靠牆放。', info={}, boxes=[(-.25, -.10, 0, .25, .12, .55)], reference=PROPS, close=[((.35, -1.0, .75), (0, 0, .36))], atlas=1024)


# ------------------------------------------------------------------ the mat over the hole
PX, PY = 2.10, 1.75


def mat_cover():
    """Laid over the broken roof from outside: poles across the hole, the mat on them, tied down; two props from the floor inside. Everything is measured off
    the real roof, so the mat rests on the tiles that are still there."""
    rng = random.Random(15)
    tmp = dict(wood=bpy.data.materials.new('x'), torn=bpy.data.materials.new('x'), tile=bpy.data.materials.new('x'))
    roof = RF.timbers(tmp) + RF.tiles(tmp)
    top = D.over(roof)
    for o in roof:
        bpy.data.objects.remove(o, do_unlink=True)
    zt = lambda x, y: (lambda h: h.z if h else 0.0)(top(x, y)[0])
    M = dict(mat=MM.twill('StrawMat', strip=.015, base=(.345, .250, .140), dust=.15, floor=0.0, depth=.0040), edge=MM.skin('MatStraw', (.400, .290, .150), (.240, .160, .080), .4, 40., .5, .85, .0004, .2, None),
             bam=G.bamboo('PropBamboo', base=(.240, .180, .098)), rope=G.hemp('MatRope'))
    X = (.96, 3.36)
    ys = (.62, 1.22, 1.84, 2.44, 3.02)
    ends = []
    for y in ys:                                                                             # every pole lies on what is under its two ends
        l = max(zt(X[0] + d, y + e) for d in (-.05, .05, .15) for e in (-.03, .03)); r_ = max(zt(X[1] + d, y + e) for d in (-.18, -.08, .02) for e in (-.05, .05))
        r_ = r_ if r_ > 1 else 2.9
        for _ in range(60):                                                                  # lift it clear of anything between
            bad = max(zt(X[0] + (X[1] - X[0]) * i / 24, y) + .020 - (l + (r_ - l) * i / 24) for i in range(2, 23))
            if bad <= .024:
                break
            l += .004; r_ += .012
        ends.append((l + .024, r_ + .024))
    b, m, e_, rp = K.buf(), K.buf(), K.buf(), K.buf()
    poles = []
    for k, (y, (l, r_)) in enumerate(zip(ys, ends)):
        p0, p1 = V((X[0] - rng.uniform(.10, .22), y, l)), V((X[1] + rng.uniform(.05, .16), y + rng.uniform(-.03, .03), r_))
        K.culm(b, p0, p1, .021 + .002 * rng.random(), .016, seed=20 + k, N=8, gap=.27, tv=rng.uniform(.3, .7), sag=(0, 0, -.03))
        poles.append((p0, p1))
    line = lambda k, x: (lambda p0, p1: p0.lerp(p1, (x - p0.x) / (p1.x - p0.x)) + V((0, 0, -.12 * ((x - p0.x) / (p1.x - p0.x)) * (1 - (x - p0.x) / (p1.x - p0.x)))))(*poles[k])
    nx, ny = 38, 40
    def at(i, j):
        u, w = i / nx, j / ny
        x = X[0] - .05 + (X[1] - X[0] + .12) * u + (.05 * noise.noise(V((w * 5, 3.3, 0))) + .02 * noise.noise(V((w * 17, 1.3, 0)))) * (1 if u > .5 else -1) * abs(2 * u - 1) ** 6
        y = ys[0] - .16 + (ys[-1] - ys[0] + .30) * w + (.05 * noise.noise(V((u * 5, 7.3, 0))) + .02 * noise.noise(V((u * 17, 4.3, 0)))) * (1 if w > .5 else -1) * abs(2 * w - 1) ** 6
        k = max(0, min(len(ys) - 2, next((q for q in range(len(ys) - 1) if y < ys[q + 1]), len(ys) - 2)))
        f = (y - ys[k]) / (ys[k + 1] - ys[k])
        z = line(k, x).z * (1 - f) + line(k + 1, x).z * f + .024
        if 0 <= f <= 1:
            z -= .050 * sin(pi * f) * (.7 + .6 * noise.noise(V((x * 1.6, k * 3.1, 2))))
        z += .010 * noise.noise(V((x * 4, y * 4, 6)))
        return V((x, y, max(z, zt(x, y) + .012)))
    class Grid(dict):
        def __missing__(s, k):
            s[k] = at(*k); return s[k]
    Z = Grid()
    sx, sy = 2.52 / nx, 2.70 / ny
    for lay in (0, 1):
        K.grid(m, lambda i, j: Z[i, j] + V((0, 0, .007 * lay)), nx, ny, lambda i, j: (i * sx / .015, j * sy / .015), lambda i, j: (i * sx + 3 * lay, j * sy), .5, flip=not lay, small=1.0 if not lay else .45)
    for side in range(4):                                                                    # frayed rim
        n = (ny, ny, nx, nx)[side]
        for q in range(n * 5):
            f = q / 5; i = int(f); fr = f - i
            a, c = ((Z[0, i], Z[0, min(ny, i + 1)]), (Z[nx, i], Z[nx, min(ny, i + 1)]), (Z[i, 0], Z[min(nx, i + 1), 0]), (Z[i, ny], Z[min(nx, i + 1), ny]))[side]
            p = a.lerp(c, fr) + V((0, 0, .0035)); d = V(((-1, 0, 0), (1, 0, 0), (0, -1, 0), (0, 1, 0))[side]) + V((rng.gauss(0, .3), rng.gauss(0, .3), rng.uniform(-.7, .1)))
            d.normalize(); ln = rng.uniform(.03, .12)
            s_ = d.cross(V((0, 0, 1))).normalized() * rng.uniform(.0018, .0034)
            e = p + d * ln + V((0, 0, -ln * rng.uniform(.1, .5)))
            tv = rng.random(); mid = p.lerp(e, .5) + V((0, 0, ln * .08))
            r0, r1, r2 = [(e_.vert(c_ - s_ * k_, tv), e_.vert(c_ + s_ * k_, tv)) for c_, k_ in ((p - d * .02, 1), (mid, .9), (e, .4))]
            for u0, (x_, y_) in enumerate(((r0, r1), (r1, r2))):
                e_.face((x_[0], x_[1], y_[1], y_[0]), buv=[(-.003, u0 * ln / 2), (.003, u0 * ln / 2), (.003, (u0 + 1) * ln / 2), (-.003, (u0 + 1) * ln / 2)])
    # the props: from the floor to the second and third pole
    for k, (fx, fy, hx, seed) in ((1, (1.62, 1.02, 1.74, 51)), (2, (2.62, 2.02, 2.46, 52))):
        h = line(k, hx); foot = V((fx, fy, .0)); head = h + V((0, -.046, .06)); ax = (head - foot).normalized()
        K.culm(b, foot, head, .029, .023, seed=seed, N=9, gap=.33, tv=.5, bow=.018)
        K.cross(rp, h + V((0, -.022, 0)), V((1, 0, 0)), ax, V((0, 1, 0)), .020, .024, .046, seed, turns=3, r=.0046)
    for k in range(len(ys)):                                                                 # the mat tied to the poles
        for x in (1.15, 1.95, 2.75, 3.20):
            c = line(k, x + rng.uniform(-.1, .1)); n = 12
            K.rope(rp, [c + V((.002 * i / n, .030 * cos(2 * pi * i / n), .034 * sin(2 * pi * i / n) + .006)) for i in range(n)], .0032, 5, .5, close=True)
    obs = [m.obj('Mat', M['mat'], 0), e_.obj('Fray', M['edge'], 0), b.obj('Poles', M['bam'], 40), P.outward(rp.obj('Rope', M['rope'], 0))]
    for o in obs:
        o.data.transform(Matrix.Translation(V((-PX, -PY, 0))))
    return D.flat(obs, name_zh='蓋住破洞的草蓆', note='從屋頂外面蓋上去：五根竹竿橫過破洞、草蓆鋪在上面用麻繩綁住，屋裡兩根竹竿從地上撐著。位置是照實際的破屋頂量出來的，草蓆擱在還在的瓦上；邊緣毛鬆，會漏一點光。', info=dict(double_sided=True), boxes=[(fx - PX - .05, fy - PY - .05, 0, fx - PX + .05, fy - PY + .05, 2.2) for fx, fy in ((1.62, 1.02), (2.62, 2.02))],
                  origin='破洞正下方的地面；跟 QN06_RoofBroken 對好，不能單獨移動', reference='art/references/QN06/props-three-view-cand-1.png', close=[((-1.2, -1.9, 1.5), (.2, .2, 3.5)), ((-.4, -.9, 2.3), (.4, .3, 3.4))], atlas={'Main': 2048})


ITEMS = dict(FloorSwept=floor_swept, TilePile=tile_pile, Broom=broom, MatCover=mat_cover, Stool=lambda: D.stool(False))
