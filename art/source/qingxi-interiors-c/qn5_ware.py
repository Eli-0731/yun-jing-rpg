"""QN05e: woven things and brooms. References: art/references/QN05e/baskets-three-view-cand-1.png (back baskets with straps and a slat back, four trays one in
another, three brooms) and the room picture QN05a/shop-inside-r5-cand-2.png (trays on the wall, rolled mats, a tall basket under the trestle)."""
from math import sin, cos, pi, hypot
import random
from mathutils import Matrix, noise
import qn5_kit as K
from qn5_kit import V, P, G
import qn5_mats as MM
import qn5_small as Q
import qn5_basket as BK
import gd30

ID = 'QN05e'
REF = 'art/references/QN05e/baskets-three-view-cand-1.png'
ROOM = 'art/references/QN05a/shop-inside-r5-cand-2.png'


def flat(name, note, objs, atlas=1024, ref=REF, box=None, close=None, origin='底部中心，z=0；正面 -Y', **i):
    lo = min(v.co.z for o in objs for v in o.data.vertices)
    for o in objs:
        o.data.transform(Matrix.Translation(V((0, 0, -lo))))
    pts = [v.co for o in objs for v in o.data.vertices]
    l, hi = [min(p[k] for p in pts) for k in range(3)], [max(p[k] for p in pts) for k in range(3)]
    return dict(name_zh=name, note=note, origin=origin, reference=ref, groups={'Goods': objs}, atlas={'Goods': atlas}, sharpen={'Goods': .5}, sharpen_normal={'Goods': .3}, ao_floor={'Goods': .22}, boxes=box or [(tuple(l), tuple(hi))], close=close, info=i)


def back_basket():
    """Square below, round above; two slats and two bars down its back, straps of twisted cloth."""
    M = dict(weave=MM.twill('PackWeave', strip=.0195, base=(.285, .195, .100), plain=True, dust=.3, floor=.10, depth=.0042), cane=MM.bamboo_split('PackCane', base=(.250, .165, .082)), strap=MM.sackcloth('Strap', base=(.270, .225, .160), dirt=.8, floor=0, yarn=.0018), cord=G.cord('PackCord', base=(.285, .215, .125), r=.0042, pitch=.026))
    b, h, s_, t = K.buf(), K.buf(), K.buf(), K.buf()
    H, r0, r1 = .525, .118, .188
    def w(a, r, z):
        k = max(0, 1 - z / (H * .85)) * .75
        sq = 1 / max(abs(cos(a)), abs(sin(a))); sq = min(sq, 1.27) / 1.10
        q = r * (1 + k * (sq - 1)) * (1 + .018 * cos(2 * a + 1) + .012 * noise.noise(V((1.4 * cos(a), 1.4 * sin(a), z * 6))))
        return q, z + .004 * noise.noise(V((1.1 * cos(a), 1.1 * sin(a), 7)))
    n = 2 * int(pi * r1 / .0195)
    BK.basket(b, h, [(r0, 0), (r0 * 1.10, .05), (r0 * 1.28, .20), (r1 * .96, .42), (r1, H)], n, .0195, 64, 18, 3, t=.006, rim=(.0125, .0060), w=w)
    R = lambda a, z: w(a, K.spline([(r0, 0), (r0 * 1.10, .05), (r0 * 1.28, .20), (r1 * .96, .42), (r1, H)], 40)[0][min(40, int(z / H * 40))][0], z)[0]
    at = lambda a, z, o=.0: V(((R(a, z) + o) * cos(a), (R(a, z) + o) * sin(a), z))
    for a in (pi / 2 - .42, pi / 2 + .42, -pi / 2 - .42, -pi / 2 + .42):                      # strong splits up the wall, over the rim
        zs = [.006 + (H - .004) * i / 14 for i in range(15)]
        K.strap(h, [at(a, z, .0022) for z in zs], [V((cos(a), sin(a), 0))] * 15, .017, .0026, .55, u0=a)
    for z in (.115, .400):                                                                   # two bars across the back
        p, q = at(pi / 2 + .50, z, .012), at(pi / 2 - .50, z, .012); y = max(p.y, q.y, at(pi / 2, z).y + .009)
        K.culm(h, (p.x, y, z), (q.x, y, z + .003), .0085, .0080, int(z * 99), 8, .12, .6)
    for s in (-1, 1):                                                                        # the straps
        a = pi / 2 + s * .36
        top, low = at(a, .455, .010), at(a, .085, .012)
        line = P.smooth_line([top + V((0, -.006, .030)), top + V((0, .012, .012)), top + V((s * .004, .048, -.060)), V((top.x * 1.12 + s * .004, top.y + .070, .27)), V((low.x * 1.2, low.y + .060, .150)), low + V((0, .022, .004)), low + V((0, -.002, .004))], 4)
        ot = []
        for i, p in enumerate(line):
            d = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized(); ot.append(V((0, -d.z, d.y)) * (1 if -d.z > 0 else -1) if abs(d.z) > .2 else V((0, .3, 1)))
        wd = [.0325 - .012 * abs(2 * i / (len(line) - 1) - 1) ** 2 + .003 * noise.noise(V((i * .6, s, 0))) for i in range(len(line))]
        for sg in (1, -1):
            K.strap(s_, [p + o.normalized() * .0012 * sg for p, o in zip(line, ot)], [o * sg for o in ot], wd, .0016, .5, u0=s * .7 + sg * .3)
        for z_, c in ((.470, top), (.088, low)):                                            # tied on with cord
            for k in range(3):
                m = V((c.x, c.y - .004, z_ + .0078 * (k - 1)))
                K.rope(t, [m + V((.020 * cos(2 * pi * i / 12), .016 * sin(2 * pi * i / 12), .001 * sin(i + k))) for i in range(12)], .0040, 5, .5, close=True)
        gd30.knot(t, top + V((0, .016, .014)), V((0, 1, 0)), 3 + s, .0080); gd30.ends(t, top + V((0, .016, .014)), V((0, 1, 0)), 5 + s, 2, .07, .0034)
    return flat('竹背簍', '底方口圓的竹背簍，背面兩根橫竹和直篾，兩條舊布背帶用麻繩綁著。', [b.obj('Weave', M['weave'], 0), h.obj('Cane', M['cane'], 40), P.outward(s_.obj('Straps', M['strap'], 0)), P.outward(t.obj('Cord', M['cord'], 0))], close=[((.45, -.95, .80), (0, 0, .30)), ((-.45, 1.0, .65), (0, .05, .28))])


def sieve(M, r, hh, seed, strip, back=False):
    """A shallow round tray of fine split bamboo with a bent wall."""
    b, h = K.buf(), K.buf()
    w = BK.uneven(seed, .016, .010)
    f = 1 / strip
    q = r - .004
    sag = lambda x: -.006 * (1 - (x / q) ** 2) + .010
    K.disc(b, q, 0, 56, f, warp=lambda a, x, z: (w(a, x, z)[0], w(a, x, z)[1] + .010), rings=6, dz=sag, tv=.5)
    K.disc(b, q, -.0042, 56, f, up=False, warp=lambda a, x, z: (w(a, x, z)[0], w(a, x, z)[1] + .010), rings=6, dz=sag, tv=.35)
    ly = lambda dr, z: (lambda a: (V((w(a, r + dr, z)[0] * cos(a), w(a, r + dr, z)[0] * sin(a), w(a, r + dr, z)[1])), V((cos(a), sin(a), 0))))
    for dr, t_, tv in ((.0015, .0024, .55), (-.0068, .0022, .42)):                            # the wall: two bent splits with the weave between
        for z0, z1 in ((.0035, hh * .5), (hh * .5, hh)):
            K.ring(h, ly(dr, (z0 + z1) / 2), 56, (z1 - z0) / 2 * .98, t_, tv, u0=dr * 90 + z0, seed=seed + int(z0 * 900), sides=6)
    n = int(2 * pi * r / .085)
    for k in range(n):                                                                       # and bound
        a = 2 * pi * (k + .5) / n + .05 * sin(k * 2.3 + seed)
        p, o = ly(-.0026, hh / 2)(a); R = .0092; z_ = V((0, 0, 1))
        pts = [p + o * R - z_ * hh * .44, p + o * R + z_ * hh * .30, p + o * .006 + z_ * (hh * .5 + .0035), p - o * .006 + z_ * (hh * .5 + .0035), p - o * R + z_ * hh * .30, p - o * R - z_ * hh * .30]
        K.strap(h, pts, [o, o, (o + z_ * 2), (-o + z_ * 2), -o, -o], .0072, .0010, .62, u0=k * .1)
    return [b.obj(f'Tray{seed}', M['weave'], 0), h.obj(f'TrayRim{seed}', M['cane'], 50)]


def tray_mats(s=.0135):
    return dict(weave=MM.twill('SieveWeave', strip=s, base=(.290, .195, .102), dust=.3, floor=0, depth=.0024), cane=MM.bamboo_split('SieveCane', base=(.265, .175, .088)), cord=G.cord('SieveCord', base=(.300, .222, .125), r=.0036, pitch=.024))


def tray_stack():
    M, obs, z = tray_mats(), [], 0
    for k, (r, hh) in enumerate(((.315, .058), (.252, .054), (.198, .050), (.146, .046))):
        o = sieve(M, r, hh, 3 + k, .0135)
        for q in o:
            q.data.transform(Matrix.Translation(V(((0, .010, -.006, .008)[k], (0, .012, .004, -.006)[k], z))) @ Matrix.Rotation(.9 * k, 4, 'Z') @ Matrix.Rotation((0, .010, -.016, .02)[k], 4, 'X'))
        obs += o; z += .0135 + .001 * k
    return flat('一疊篩子', '大小四個竹篩子一個套一個，細篾編底、兩圈篾片夾邊。', obs, close=[((.35, -.75, .55), (0, 0, .04))])


def wall_trays():
    """Hung flat against the wall on pegs: the wall is y = 0, the room -Y."""
    M, obs, t = tray_mats(.0155), [], K.buf()
    M['peg'] = MM.wood('Peg', base=(.150, .105, .066), foot=None, along=.4, across=.2)
    for k, (x, z, r, hh, lean) in enumerate(((-.16, .52, .385, .062, .050), (.335, .255, .250, .052, .085))):
        o = sieve(M, r, hh, 13 + k, .0155)
        y = -.012 - (.050 if k else 0)
        T = Matrix.Translation(V((x, y, z))) @ Matrix.Rotation(-lean, 4, 'X') @ Matrix.Rotation(pi / 2, 4, 'X') @ Matrix.Rotation(.5 + k, 4, 'Z')
        for q in o:
            q.data.transform(T)
        obs += o
        px, pz = x + .01, z + r + .052
        K.rope(t, P.smooth_line([V((px - .035, y - .020, z + r - .004)), V((px - .012, -.030, pz - .010)), V((px, -.032, pz + .004)), V((px + .012, -.030, pz - .010)), V((px + .035, y - .020, z + r - .004))], 4), .0032, 5, .5, k)
        obs.append(K.timber(f'Peg{k}', M['peg'], [(px, .010, pz - .016), (px, -.055, pz - .004)], .017, .017, round_=8, ch=.003, seg=.03, seed=k + 3, tv=.5, rough=.001))
    d = flat('牆上的大篩子', '一大一小兩個竹篩子用繩子掛在木釘上，貼著牆、微微外傾。', obs + [P.outward(t.obj('Cord', M['cord'], 0))], close=[((.40, -1.25, .85), (0, 0, .45))], origin='牆面 y=0、最低點 z=0；房間在 -Y 側', ref=ROOM)
    d['hung'] = True
    return d


def brooms():
    """Three brooms of sorghum stalks leaning together against the wall behind them."""
    M = dict(bam=G.culm('BroomPole', base=(.285, .205, .108), blotch=.35), tw=MM.skin('BroomStalk', (.370, .255, .132), (.215, .138, .068), .45, 40., .6, .82, .0006, .25), rope=G.cord('BroomCord', base=(.290, .215, .125), r=.0042, pitch=.026))
    obs, rng = [], random.Random(6)
    def one(k):
        b, t, r = K.buf(), K.buf(), K.buf()
        HZ, L = .44, (1.42, 1.30, 1.36)[k]
        K.culm(b, (0, 0, .30), (.004, 0, L), .0155, .0125, 5 + k, 9, .17, (.5, .75, .35)[k], bow=.007)
        for i in range(300):
            sx = 2 * (i + rng.random()) / 300 - 1; sy = max(-1, min(1, rng.gauss(0, .45)))
            x0, y0 = sx * .030, sy * .022
            e = .002 + .030 * abs(sx) ** 1.5 + .05 * rng.random() ** 3
            x1, y1 = sx * (.150 + .018 * rng.random()), sy * .060 + rng.gauss(0, .004)
            z0 = HZ + .030 + .020 * rng.random()
            p = P.smooth_line([V((x0, y0, z0)), V((x0 * 1.1, y0 * 1.1, HZ - .035)), V((x0 + (x1 - x0) * .48 + rng.gauss(0, .003), y0 + (y1 - y0) * .5, HZ * .48)), V((x1, y1, e))], 2)
            rr, tv = rng.uniform(.0017, .0026), rng.random()
            K.reed(t, p, lambda q: rr * (1 - .55 * q), tv, roll=rng.uniform(0, 2.1))
            if i % 3 == 0:
                q = rng.randrange(3, len(p) - 1); d = (p[q + 1] - p[q]).normalized()
                g = p[q] + (d + V((rng.gauss(0, .22), rng.gauss(0, .15), 0))).normalized() * rng.uniform(.04, .09); g.z = max(.003, g.z)
                K.reed(t, [p[q], p[q].lerp(g, .5), g], lambda w: rr * .6 * (1 - .5 * w), tv, roll=rng.uniform(0, 2.1))
        for z, hw, hd, n_ in ((HZ + .010, .0345, .0265, 5), (HZ - .060, .043, .030, 3)):
            for q in range(n_):
                K.rope(r, [V((hw * cos(2 * pi * i / 24), hd * sin(2 * pi * i / 24), z - .0078 * q + .002 * sin(4 * pi * i / 24 + q))) for i in range(24)], .0040, 5, .5, close=True)
        return [b.obj(f'Pole{k}', M['bam'], 40), t.obj(f'Stalks{k}', M['tw'], 0), P.outward(r.obj(f'Cord{k}', M['rope'], 0))]
    for k, (x, y, a, lx, ly) in enumerate(((-.145, -.135, .25, .055, .165), (.150, -.150, -.35, -.060, .175), (.010, -.215, .05, .004, .225))):
        o = one(k)
        T = Matrix.Translation(V((x, y, 0))) @ Matrix.Rotation(-ly, 4, 'X') @ Matrix.Rotation(lx, 4, 'Y') @ Matrix.Rotation(a, 4, 'Z')
        lo = min((T @ v.co).z for q in o for v in q.data.vertices)
        for q in o:
            q.data.transform(Matrix.Translation(V((0, 0, -lo))) @ T)
        obs += o
    yb = max(v.co.y for o in obs for v in o.data.vertices)
    for o in obs:
        o.data.transform(Matrix.Translation(V((0, -yb, 0))))
    return flat('三把掃帚', '高粱稈紮的掃帚三把靠在一起，竹柄，麻繩捆頭。柄靠著 y=0 的牆。', obs, 2048, close=[((.5, -1.35, .95), (0, -.15, .55))], origin='牆面 y=0、地面 z=0；房間在 -Y 側')


def mat_rolls():
    """Straw and bamboo mats rolled up, standing in a corner with a few poles."""
    M = dict(a=MM.twill('MatA', strip=.0125, base=(.345, .248, .130), dust=.3, floor=.14, depth=.0028), b=MM.twill('MatB', strip=.0165, base=(.270, .180, .092), dust=.3, floor=.14, depth=.0030, plain=True), pole=G.culm('SpareBamboo', base=(.270, .195, .105), blotch=.45), cord=G.cord('MatCord', base=(.300, .222, .125), r=.0046, pitch=.030))
    bs, t, p_ = dict(a=K.buf(), b=K.buf()), K.buf(), K.buf()
    obs = []
    def roll(k, kind, x, y, r, H, turns, lx, ly):
        b, tt = K.buf(), K.buf(); s = dict(a=.0125, b=.0165)[kind]; th = r * .62 / turns
        w = lambda a, q, z: (q * (1 + .030 * cos(2 * a + k) + .012 * sin(3 * a + 2 * k + z * 4)), z)
        wall = lambda i, j, n=44, m=6: (lambda a, z: V((w(a, r, z)[0] * cos(a), w(a, r, z)[0] * sin(a), z + .004 * sin(a + k) * (j == m))))(2 * pi * i / n, H * j / m)
        K.grid(b, wall, 44, 6, lambda i, j: (2 * pi * r * i / 44 / s, H * j / 6 / s), lambda i, j: (2 * pi * r * i / 44, H * j / 6), .5, close=True)
        N = int(turns * 20)                                                                  # the spiral seen from above, going down a hand's breadth
        def sp(i, off):
            a = 2 * pi * i / 20; q = r - .0005 - th * i / 20 - off
            return w(a, q, H)[0] * cos(a), w(a, q, H)[0] * sin(a)
        l = lambda i: 2 * pi * r * i / 20 * (1 - .3 * i / N)
        dz = lambda i: .010 * noise.noise(V((i * .35, k, 0))) - .0002 * i
        for off, fl in ((.0040, False), (0.0, True)):
            if off == 0.0:
                f = lambda i, j: V((*sp(i + 20, 0), H + dz(i + 20) - .11 * j))
                K.grid(b, f, N - 20, 1, lambda i, j: (l(i) / s, .11 * j / s), lambda i, j: (l(i), 1.6 + .11 * j), .45, flip=False, small=.5)
            else:
                f = lambda i, j: V((*sp(i, off), H + dz(i) - .11 * j))
                K.grid(b, f, N, 1, lambda i, j: (l(i) / s, .11 * j / s), lambda i, j: (l(i), 1.9 + .11 * j), .40, flip=True, small=.5)
        K.grid(b, lambda i, j: V((*sp(i, .0040 * j), H + dz(i))), N, 1, lambda i, j: (l(i) / s, j * .3), lambda i, j: (l(i), 1.5 + .006 * j), .75, flip=True)
        for z in (H * .24, H * .76):
            for q in range(2):
                K.rope(tt, [V(((w(2 * pi * i / 32, r, z)[0] + .0045) * cos(2 * pi * i / 32), (w(2 * pi * i / 32, r, z)[0] + .0045) * sin(2 * pi * i / 32), z + .0092 * q + .003 * sin(2 * pi * i / 32 * 2 + q))) for i in range(32)], .0046, 5, .5, close=True)
            a = -pi / 2 + .4 * k; gd30.knot(tt, V(((r + .012) * cos(a), (r + .012) * sin(a), z + .004)), V((cos(a), sin(a), 0)), k, .0090); gd30.ends(tt, V(((r + .012) * cos(a), (r + .012) * sin(a), z + .004)), V((cos(a), sin(a), 0)), k, 2, .07, .0038)
        o = [b.obj(f'Mat{k}', M[kind], 40), P.outward(tt.obj(f'MatCord{k}', M['cord'], 0))]
        T = Matrix.Translation(V((x, y, 0))) @ Matrix.Rotation(-ly, 4, 'X') @ Matrix.Rotation(lx, 4, 'Y') @ Matrix.Rotation(k * 1.3, 4, 'Z')
        lo = min((T @ v.co).z for q in o for v in q.data.vertices)
        for q in o:
            q.data.transform(Matrix.Translation(V((0, 0, -lo))) @ T)
        return o
    obs += roll(0, 'a', -.155, -.170, .118, 1.06, 5, -.01, .030) + roll(1, 'b', .120, -.150, .092, 1.28, 5, .025, .045) + roll(2, 'a', .020, -.335, .080, .92, 4, .02, .120)
    for k, (x, y, lx, ly, L, r) in enumerate(((.262, -.110, .02, .045, 1.78, .021), (.305, -.155, -.01, .070, 1.62, .018), (.255, -.190, .035, .090, 1.70, .0195), (.330, -.085, .015, .030, 1.52, .020))):
        d = V((lx, ly, 1)).normalized()
        K.culm(p_, V((x, y, 0)), V((x, y, 0)) + d * L, r, r * .86, 20 + k, 11, .26, (.4, .7, .3, .55)[k], bow=.006)
    obs += [P.outward(p_.obj('Poles', M['pole'], 40))]
    yb = max(v.co.y for o in obs for v in o.data.vertices); xs = [v.co.x for o in obs for v in o.data.vertices]
    for o in obs:
        o.data.transform(Matrix.Translation(V((-(min(xs) + max(xs)) / 2, -yb, 0))))
    return flat('捲起的蓆子和竹竿', '三捲草蓆竹蓆直立靠牆、上端看得到一圈圈的捲層，旁邊幾根備用的竹竿。', obs, 2048, close=[((.55, -1.35, 1.75), (0, -.15, .85))], origin='牆面 y=0、地面 z=0；房間在 -Y 側', ref=ROOM)


def tall_basket():
    M = dict(weave=MM.stakes('CreelWeave', base=(.262, .176, .092), strand=.0085, dust=.3, floor=.12, depth=.0046), cane=MM.bamboo_split('CreelCane', base=(.240, .156, .080)))
    b, h = K.buf(), K.buf()
    H = .40
    w = BK.basket(b, h, [(.128, 0), (.140, .03), (.160, .16), (.170, .30), (.166, H)], 2 * int(pi * .17 / .021), .0085, 48, 16, 5, t=.006, rim=(.0105, .0080), oval=.03, amp=.03)
    for a in (0.2, pi + .2):                                                                 # two ears
        c = V(((w(a, .166, H)[0] + .004) * cos(a), (w(a, .166, H)[0] + .004) * sin(a), H))
        s = V((-sin(a), cos(a), 0)); o = V((cos(a), sin(a), 0))
        for k in range(2):
            K.rope(h, P.smooth_line([c + s * .048 - V((0, 0, .035)), c + s * .046 + o * .006 + V((0, 0, .008)), c + s * .022 + o * .014 + V((0, 0, .040 + .006 * k)), c - s * .022 + o * .014 + V((0, 0, .040 - .004 * k)), c - s * .046 + o * .006 + V((0, 0, .008)), c - s * .048 - V((0, 0, .035))], 3), .0052, 5, .5 + .2 * k, k)
    return flat('竹籮', '深的圓竹籮，兩邊各一個篾擰的提耳。', [b.obj('Weave', M['weave'], 0), h.obj('Cane', M['cane'], 50)], ref=ROOM, close=[((.35, -.85, .75), (0, 0, .25))])


ITEMS = dict(BackBasket=back_basket, TrayStack=tray_stack, WallTrays=wall_trays, Brooms=brooms, MatRolls=mat_rolls, TallBasket=tall_basket)
