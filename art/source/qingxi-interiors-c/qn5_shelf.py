"""QN05b: the two bamboo shelves. Reference: art/references/QN05b/shelves-r5-cand-2.png (thick posts, rails tied on with rope crosses, split slats across,
a woven back that has broken through; the lower one with a slanting brace behind and a post mended with splints). The rails sag under the goods."""
from math import sin, cos, pi
import random
from mathutils import noise
import qn5_kit as K
from qn5_kit import V, P, G
import qn5_mats as MM

ID = 'QN05b'
REF = 'art/references/QN05b/shelves-r5-cand-2.png'


def mats():
    return dict(pole=MM.wet(G.culm('ShelfCulm', base=(.272, .178, .088), blotch=.50), .12), slat=MM.bamboo_split('ShelfSlat', base=(.226, .148, .074)), rope=G.cord('ShelfRope', base=(.250, .182, .108), r=.0048, pitch=.028),
                weave=MM.twill('ShelfBack', strip=.042, base=(.190, .122, .062), dust=.30, floor=.15, depth=.0034))


def frame(M, W, D, H, levels, top, seed, rp=.033, rr=.0165, back=True, brace=False, splint=None, sag=.012):
    """levels: heights of the shelves; top: height of the uppermost rails."""
    rng = random.Random(seed)
    poles, ropes, slats = K.buf(), K.buf(), K.buf()
    X, Y = W / 2 - rp, D / 2 - rp
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        K.culm(poles, (sx * X, sy * Y, 0), (sx * X + rng.uniform(-.008, .008), sy * Y + rng.uniform(-.006, .006), H + rng.uniform(-.02, .02)), rp * rng.uniform(.96, 1.06), rp * rng.uniform(.86, .94), seed * 10 + i, 10, .225, .5 + rng.uniform(-.14, .12), bow=.004)
    lv = [(z, True) for z in levels] + [(top, False)]
    for k, (z, board) in enumerate(lv):
        sg = sag * (1.0 if board else .5) * rng.uniform(.75, 1.2)
        for sy in (-1, 1):
            y = sy * (Y - rp - rr * .92)
            K.culm(poles, (-X - .045 + rng.uniform(-.01, .01), y, z), (X + .045 + rng.uniform(-.01, .01), y, z + rng.uniform(-.006, .006)), rr, rr * .92, seed * 100 + k * 2 + (sy > 0), 8, .26, .52 + rng.uniform(-.12, .14), sag=(0, 0, -sg), ref=(0, 0, 1))
            for sx in (-1, 1):
                K.cross(ropes, (sx * X, y, z), (1, 0, 0), (0, 0, 1), (0, -sy, 0), rr, rp * .97, rp + rr * .92, seed * 1000 + k * 10 + sy + 2 * sx, turns=2, tails=rng.random() < .3)
        zr = z - rr - .0125
        for sx in (-1, 1):                                                                   # short rungs at the sides, under the rails
            x = sx * (X - rp - .0125)
            K.culm(poles, (x, -Y - .034, zr), (x, Y + .034, zr), .0128, .0120, seed * 200 + k * 2 + (sx > 0), 7, .2, .46, ref=(0, 0, 1))
        if not board:
            continue
        y0 = Y - rp + .004
        n = int((2 * X - 2 * rp + .02) / .0405)
        x = -X + rp - .002
        for i in range(n):
            w = rng.uniform(.030, .042)
            f = (x + w / 2) / W + .5
            zz = z + rr * .95 - sg * 4 * f * (1 - f)
            sk = rng.uniform(-.004, .004)
            if rng.random() > .025:
                K.slat(slats, (x + w / 2 + sk, -y0 - rng.uniform(.002, .012), zz + rng.uniform(0, .0012)), (x + w / 2 - sk, y0 + rng.uniform(.002, .012), zz + rng.uniform(0, .0012)), (0, 0, 1), w, .0062, seed * 300 + k * 60 + i, rng.uniform(.15, .9), sag=.0015, n=2)
            x += w + rng.choice((.0015, .002, .003, .006))
            if x > X - rp - .016:
                break
    out = []
    if brace:
        a, c = V((-X + .05, Y + rp + .016, top - .02)), V((X - .04, Y + rp + .016, .14))
        K.culm(poles, a + (a - c).normalized() * .05, c + (c - a).normalized() * .05, .0155, .0145, seed * 77, 8, .27, .6, ref=(0, 0, 1))
        for q, s_ in ((a, 1), (c, 2)):
            K.cross(ropes, (q.x, q.y, q.z), (c - a).normalized(), (0, 0, 1), (0, 1, 0), .0155, rp * .95, rp + .016, seed + s_, turns=2, tails=s_ == 1)
    if splint:
        sx, z0, z1 = splint
        for i in range(5):
            a = -pi / 2 + (i - 2) * .52
            c, o = V((sx * X, -Y, 0)), V((cos(a), sin(a), 0))
            p = c + o * (rp * .97 + .0015)
            K.slat(slats, p + V((0, 0, z0 + rng.uniform(-.02, .02))), p + V((0, 0, z1 + rng.uniform(-.03, .03))), o, .0195, .0070, seed * 900 + i, .95, n=3)
        for z in (z0 + .05, (z0 + z1) / 2, z1 - .05):
            for t in range(3):
                zz = z + (t - 1) * .0088
                K.ring(ropes, lambda a, zz=zz: (V((sx * X + (rp + .0125) * cos(a), -Y + (rp + .0125) * sin(a), zz + .002 * sin(a + t))), V((cos(a), sin(a), 0))), 18, .0043, .0040, .5, seed=t, sides=5)
    out += [K.P.outward(poles.obj('Poles', M['pole'], 32)), K.P.outward(ropes.obj('Ropes', M['rope'], 0)), slats.obj('Slats', M['slat'], 40)]
    if back:
        out += woven(M, W, H, Y + rp * .55 - .004, X - rp * .6, levels[0] - .05, top + .01, seed, slats=None)
    return out


def woven(M, W, H, y, x1, z0, z1, seed, strip=.042, slats=None):
    """The woven back, seen from both sides, broken through in two places; ends of strips stick out round the holes."""
    nx, nz = int(round(2 * x1 / strip)), int(round((z1 - z0) / strip))
    sx, sz = 2 * x1 / nx, (z1 - z0) / nz
    hole = {(int(nx * .80) + i, int(nz * .62) + j) for i, j in ((0, 0), (0, 1), (1, 1), (0, 2), (1, 2), (1, 0), (0, 3))} | {(int(nx * .22) + i, int(nz * .28) + j) for i, j in ((0, 0), (1, 0), (2, 0), (0, 1))}
    rng = random.Random(seed)
    edge = {(i, 0) for i in range(nx) if rng.random() < .22} | {(i, nz - 1) for i in range(nx) if rng.random() < .15}
    hole |= edge
    b = K.buf()
    wob = lambda x, z: y + .010 * noise.noise(V((x * 2.1, z * 2.1, seed))) + .004 * noise.noise(V((x * 7, z * 7, seed)))
    for side in (1, -1):
        ids = {}
        def q(i, j):
            if (i, j) not in ids:
                x, z = -x1 + i * sx, z0 + j * sz
                ids[i, j] = b.vert((x, wob(x, z) + side * .0016, z), .5)
            return ids[i, j]
        for i in range(nx):
            for j in range(nz):
                if (i, j) in hole:
                    continue
                f = [q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)]
                g = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                g = [(u + .0 if side < 0 else u, v) for u, v in g]
                f, g = (f, g) if side < 0 else (f[::-1], g[::-1])
                b.face(f, g, buv=[(u * sx + (0 if side < 0 else 2.0), v * sz) for u, v in g], small=1.0 if side < 0 else .8)
    o = [b.obj('Woven', M['weave'], 0)]
    s = K.buf()
    def tail(x, z, dx, dz, k):
        p0, p1 = V((x, wob(x, z) - .001, z)), V((x + dx, wob(x, z) - .004 - .018 * rng.random(), z + dz))
        K.slat(s, p0, p1, (0, -1, 0), strip * .86, .0022, seed * 50 + k, rng.uniform(.2, .7), n=3, twist=.12)
    for k, (i, j, dx, dz) in enumerate(((int(nx * .80) + .5, int(nz * .62) + 4.1, .012, -.10), (int(nx * .80) + 1.5, int(nz * .62) + 3.1, -.010, -.055), (int(nx * .80) - .1, int(nz * .62) + 1.5, .05, -.012), (int(nx * .80) + 2.1, int(nz * .62) + .5, -.045, .01), (int(nx * .22) + .5, int(nz * .28) + 2.1, .006, -.05), (int(nx * .22) + 3.1, int(nz * .28) + .5, -.07, -.008))):
        tail(-x1 + i * sx, z0 + j * sz, dx, dz, k)
    o.append(s.obj('Tails', M['slat'], 40))
    return o


def shelf_a():
    M = mats()
    W, D, H = 1.34, .40, 1.78
    o = frame(M, W, D, H, (.14, .475, .80, 1.12, 1.435), 1.70, 3)
    return dict(name_zh='竹貨架（篾背板）', note='四根粗竹當柱，橫竹用麻繩交叉綁；五層劈竹片，被貨壓得微彎；背後的竹篾編板破了兩處。', origin='底部中心，z=0 在地面；正面 -Y', reference=REF, groups={'Bamboo': o}, atlas={'Bamboo': 2048},
                sharpen={'Bamboo': .5}, sharpen_normal={'Bamboo': .3}, ao_floor={'Bamboo': .2}, boxes=[((-W / 2, -D / 2, 0), (W / 2, D / 2, H))], close=[((-.95, -1.0, 1.25), (-.45, -.05, 1.05)), ((.30, -.95, 1.35), (.35, .1, 1.1))],
                info=dict(shelves_m=[.16, .495, .82, 1.14, 1.455]))


def shelf_b():
    M = mats()
    W, D, H = 1.16, .36, 1.34
    o = frame(M, W, D, H, (.30, .625, .945), 1.27, 7, back=False, brace=True, splint=(1, .38, .86))
    return dict(name_zh='竹貨架（斜撐）', note='矮一點、沒有背板的貨架，背後一根斜竹撐著；右前柱裂了，用竹片夾住綁緊。', origin='底部中心，z=0 在地面；正面 -Y', reference=REF, groups={'Bamboo': o}, atlas={'Bamboo': 2048},
                sharpen={'Bamboo': .5}, sharpen_normal={'Bamboo': .3}, ao_floor={'Bamboo': .2}, boxes=[((-W / 2, -D / 2, 0), (W / 2, D / 2, H))], close=[((.90, -.95, .95), (.45, -.1, .66))], info=dict(shelves_m=[.32, .645, .965]))


ITEMS = {'Shelf_A': shelf_a, 'Shelf_B': shelf_b}
