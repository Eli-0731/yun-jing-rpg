"""QN05b: the two rice tubs. Reference: art/references/QN05b/ricetubs-r5-cand-2.png (staves of uneven width, hoops twisted from split bamboo,
the rim worn round and pale, black from the wet floor, a square measure stuck in the rice; a lid half drawn aside on the small one)."""
from math import sin, cos, pi, hypot
import random
from mathutils import noise
import qn5_kit as K
from qn5_kit import V, P, G
import qn5_mats as MM

ID = 'QN05b'
REF = 'art/references/QN05b/ricetubs-r5-cand-2.png'


def rad(z, H, rb, rt):
    t = z / H
    return rb + (rt - rb) * t - .010 * sin(pi * t)


def staves(M, n, H, rb, rt, th, seed, inner=.20):
    rng = random.Random(seed)
    w = [rng.uniform(.62, 1.4) for _ in range(n)]
    a, out = 0.0, []
    zs = [0.0, .010, H * .14, H * .30, H * .46, H * .62, H * .78, H - .075, H - .020, H - .006, H]
    lvl = [0, 0, 0, 0, 0, 0, 0, 0, .0, .004, .012]                                                   # the rim is worn round
    sm = sum(w)
    b = K.buf()
    for k in range(n):
        a0, a1 = a, a + 2 * pi * w[k] / sm
        a = a1
        tv, dr, dz = rng.uniform(.18, .92), rng.uniform(-.0022, .0022), rng.uniform(-.005, .003)
        gap = rng.choice((.0006, .0008, .0010, .0026))
        u0, v0 = rng.uniform(0, 3), rng.uniform(0, 2)
        rows = []
        sec = [(0, -.0075), (.0045, -.0012), (.32, .0006), (.68, .0006), (-.0045, -.0012), (1, -.0075)]   # across: a fraction, or metres from an edge
        for z, l in zip(zs, lvl):
            zz = z if z < H - .03 else z + dz
            r = rad(z, H, rb, rt) + dr + .0016 * noise.noise(V((k * 3.3, z * 7, seed)))
            row = []
            for f, d in sec:
                span = (a1 - a0) * r
                x = gap + f if 0 < f < .01 else span - gap + f if -.01 < f < 0 else gap if f == 0 else span - gap if f == 1 else span * f
                an = a0 + x / r
                rr = r + d - l
                row.append((b.vert((rr * cos(an), rr * sin(an), zz), tv, wear=max(0.0, min(1.0, (z - H + .05) / .05)) * .9), x))
            ri = r - th + l * .8
            row.append((b.vert(((ri) * cos(a1 - gap / r), ri * sin(a1 - gap / r), zz), tv, wear=.4 if z > H - .02 else 0), (a1 - a0) * r + th))
            row.append((b.vert(((ri) * cos(a0 + gap / r), ri * sin(a0 + gap / r), zz), tv, wear=.4 if z > H - .02 else 0), 2 * (a1 - a0) * r + th))
            rows.append(row)
        m = len(rows[0])
        for i in range(len(zs) - 1):
            for j in range(m):
                j2 = (j + 1) % m
                if (j >= 5) and zs[i + 1] < H - inner:                                               # under the rice nobody sees them
                    continue
                if j in (5, 7) and zs[i + 1] < H - .03:
                    continue
                y0 = rows[i][j][1]
                y1 = rows[i][j2][1] if j2 else y0 + th
                g = [(u0 + zs[i], v0 + y0), (u0 + zs[i], v0 + y1), (u0 + zs[i + 1], v0 + y1), (u0 + zs[i + 1], v0 + y0)]
                b.face((rows[i][j][0], rows[i][j2][0], rows[i + 1][j2][0], rows[i + 1][j][0]), g, buv=[(y - v0 + (1.0 if j > 4 else 0), x - u0) for x, y in g], small=.8 if j == 6 else 1.0)
        top = [b.vert(b.v[q[0]], tv, .55) for q in rows[-1]]
        c = [((V(b.v[i]).xy.length - rt + th / 2) / .05, (x - .05) / .05 * .5) for i, (_, x) in zip(top, rows[-1])]
        c = [((V(b.v[i]).xy.length - rt + th / 2) / .06, ((a0 + a1) / 2 * rt - (x if j < 6 else (rows[-1][5][1] if j == 6 else 0)) - a0 * rt) / .06) for j, (i, (_, x)) in enumerate(zip(top, rows[-1]))]
        b.face(top, None, c, smooth=False, buv=[(q[1] * .06, q[0] * .06 + 2.0) for q in c])
    out.append(K.P.outward(b.obj('Staves', M['wood'], 40)))
    l = K.buf()                                                                                      # what one sees through the gaps
    K.turned(l, [(rad(z, H, rb, rt) - .0105, z) for z in (0.002, H * .5, H - .04)], 48, 2, raw=True, tv=.05, small=.25)
    out.append(l.obj('Lining', M['dark'], 0))
    return out


def hoop(b, z, r, rh, turns, seed, tv=.5):
    """Three splits twisted round each other, tied off where they meet."""
    n = turns * 7
    for k in range(3):
        pts = []
        for i in range(n):
            a = 2 * pi * i / n
            f = turns * a + 2 * pi * k / 3 + .25 * sin(5 * a + seed)
            rr = r(a) + rh * .95 + rh * .62 * cos(f)
            zz = z + .0035 * sin(a * 2 + seed) + rh * .98 * sin(f)
            pts.append((rr * cos(a), rr * sin(a), zz))
        K.ring(b, lambda q, pts=pts: (V(pts[round(q / (2 * pi) * n) % n]), V((cos(q), sin(q), 0))), n, rh * .78, rh * .50, tv + .12 * (k - 1), seed=seed + k, sides=5)


def measure(M, at, ang, tilt, s=.135, h=.088, seed=3):
    """The square wooden measure with its handle, half sunk."""
    out, t = [], .012
    for k, (x0, y0, x1, y1) in enumerate(((-s / 2, -s / 2 + t / 2, s / 2, -s / 2 + t / 2), (-s / 2, s / 2 - t / 2, s / 2, s / 2 - t / 2), (-s / 2 + t / 2, -s / 2 + t, -s / 2 + t / 2, s / 2 - t), (s / 2 - t / 2, -s / 2 + t, s / 2 - t / 2, s / 2 - t))):
        out.append(K.timber(f'Box{k}', M['box'], [(x0, y0, h / 2), (x1, y1, h / 2)], t, h, ch=.0026, seg=.04, seed=seed + k, tv=.5 + .1 * (k % 3 - 1), rough=.0012, corner=1, wear=lambda q: .5 if q.z > h * .8 else .1))
    out.append(K.timber('BoxFloor', M['box'], [(-s / 2 + t, 0, .008), (s / 2 - t, 0, .008)], s - 2 * t, .010, ch=.001, seg=.1, seed=seed + 8, tv=.3, rough=.0004, corner=1))
    out.append(K.timber('Handle', M['box'], [(-s / 2 - .165, 0, h * .78 + .026), (-s / 2 - .08, 0, h * .76 + .012), (-s / 2 + .002, 0, h * .74)], .030, .021, ch=.006, seg=.04, seed=seed + 9, tv=.62, rough=.0012, corner=2, wear=lambda q: .6))
    from mathutils import Matrix
    R = Matrix.Translation(V(at)) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Rotation(tilt, 4, 'Y')
    for o in out:
        o.data.transform(R)
    return out


def mats(seed=0):
    return dict(wood=MM.wet(MM.wood('Tub', base=(.098, .060, .034), foot=None, grime=.85, weather=.10, checks=.9, along=.9, across=.5), .13), dark=G.timber('TubDark', base=(.018, .013, .009)),
                cane=MM.bamboo_split('TubCane', base=(.212, .138, .066)), box=MM.wood('Measure', base=(.128, .086, .053), foot=None, grime=.6, weather=.1, along=.8, across=.4), lid=MM.wood('Lid', base=(.158, .108, .068), foot=None, grime=.9, weather=.35, along=.9, across=.5))


def circ(r, n=44, c=(0, 0)):
    return [(c[0] + r * cos(2 * pi * k / n), c[1] + r * sin(2 * pi * k / n)) for k in range(n)]


def tub(seed, H, rb, rt, th, n, hoops, level, top, peak, boxed, lidded):
    M = mats()
    rng = random.Random(seed)
    main = staves(M, n, H, rb, rt, th, seed)
    b = K.buf()
    for k, z in enumerate(hoops):
        hoop(b, z, lambda a, z=z: rad(z, H, rb, rt) + .0005, .0092, 22 if rt > .3 else 17, seed + 9 * k)
    main.append(K.done(b, 'Hoops', M['cane'], 0))
    ri = rad(level, H, rb, rt) - th + .004
    px, py = peak
    box = None

    def height(x, y):
        d = hypot(x - px, y - py) / ri
        e = max(0.0, 1 - hypot(x, y) / ri)
        z = level + top * (1 - min(1.0, d) ** 1.35) * min(1.0, e * 5 + .25) + .0055 * noise.noise(V((x * 11, y * 11, seed))) + .0022 * noise.noise(V((x * 37, y * 37, seed)))
        if box:
            q = hypot(x - box[0], y - box[1])
            z += .016 * max(0.0, 1 - abs(q - .095) / .05)                                            # pushed up round the measure
        return z
    places = []
    if boxed:
        box = (boxed[0], boxed[1])
        z = height(*box) - .030
        main += measure(M, (box[0], box[1], z), boxed[2], boxed[3])
    if lidded:
        main += lid(M, H, rt, seed)
    for k in range(150):                                                                             # some on the slope, not pressed in
        a, r = rng.uniform(0, 2 * pi), ri * rng.uniform(.0, .96) ** .6
        x, y = r * cos(a), r * sin(a)
        if box and hypot(x - box[0], y - box[1]) < .10:
            continue
        places.append((x, y, height(x, y) + .0007))
    for k in range(46 if boxed else 14):                                                             # spilled on the rim
        a = (-1.1 if boxed else .2) + rng.gauss(0, .30)
        r = rt - th * rng.uniform(.30, .78)
        places.append((r * cos(a), r * sin(a), H + .0012 - .0008))
    inner = []
    if box:                                                                                          # the measure is full
        from mathutils import Matrix
        R = Matrix.Rotation(boxed[2], 4, 'Z') @ Matrix.Rotation(boxed[3], 4, 'Y')
        c = V((box[0], box[1], height(*box) - .030)) + R @ V((0, 0, .066))
        q = [(c + R @ V((x, y, 0))) for x, y in ((-.056, -.056), (.056, -.056), (.056, .056), (-.056, .056))]
        nn = (R @ V((0, 0, 1)))
        inner = [[(p.x, p.y) for p in q], lambda x, y: c.z - (nn.x * (x - c.x) + nn.y * (y - c.y)) / nn.z + .014 * max(0.0, 1 - hypot(x - c.x, y - c.y) / .06) + .002 * noise.noise(V((x * 50, y * 50, 3)))]

    def level_(k):
        cells = (5, 3, 2)[k]
        o = [K.heap(f'Rice{k}', 'rice', 0, 1, circ(ri, (44, 30, 18)[k]), height, cells, px=1280)]
        if inner:
            o.append(K.heap(f'RiceIn{k}', 'rice', 0, 1, inner[0], inner[1], (5, 3, 1)[k], px=1280, shift=(.013, .027)))
        if k < 2:
            o.append(K.loose(f'Loose{k}', 'rice', 0, places[::(1, 3)[k]], px=1280, seed=seed, rows=(2, 1)[k], seg=(5, 4)[k]))
        return o
    return main, level_


def lid(M, H, rt, seed):
    """Boards on two battens (one seen on top), drawn aside and resting on the rim."""
    from mathutils import Matrix
    R_, t, out = rt + .012, .019, []
    w = [0.118, .112, .124, .105, .095]
    k_ = 2 * R_ / sum(w)
    y = -R_
    for i, q in enumerate(w):
        y0, y1 = y + .0009, y + q * k_ - .0009
        y += q * k_
        up = [(x_, yy) for yy in [y0 + (y1 - y0) * j / 6 for j in range(7)] for x_ in (max(.012, (max(0, R_ ** 2 - yy ** 2)) ** .5),)]
        loop = [V(p) for p in up] + [V((-x_, yy)) for x_, yy in up[::-1]]
        out.append(P.plank(f'LidBoard{i}', M['lid'], loop, t, lambda x, d, z: V((x, z, -d)), seed=seed * 3 + i, tv=.3 + .13 * ((i * 2) % 5), arris=.0035, grid=.05, warp=.0016, cup=.0012))
    out.append(K.timber('LidBar', M['lid'], [(0, -R_ * .80, .0125), (0, R_ * .80, .0125)], .050, .026, ch=.007, seg=.06, seed=seed + 40, tv=.66, rough=.002, corner=2, wear=lambda q: .5))
    # it lies on the rim on one side and on its own weight on the other: nearly flat, one edge a little up
    a = 2.45
    off = V((cos(a), sin(a), 0)) * rt * .52
    T_ = Matrix.Translation(V((off.x, off.y, H + t + .0035))) @ Matrix.Rotation(-.020, 4, V((-sin(a), cos(a), 0))) @ Matrix.Rotation(a + .9, 4, 'Z')
    for o in out:
        o.data.transform(T_)
    return out


def vat_a():
    H, rb, rt = .700, .305, .368
    main, lv = tub(21, H, rb, rt, .032, 25, (.135, .340, .548), H - .055, .135, (.035, .045), (-.135, -.045, 2.75 + pi, .10), False)
    return dict(name_zh='大米桶', note='二十五片寬窄不一的桶板，三道竹篾扭成的箍；口沿被量米的手磨圓磨淡，桶腳吸了地上的濕氣發黑。米是自己排出來的，每粒同樣大小。',
                origin='底部中心，z=0 在地面；正面 -Y', reference=REF, groups={'Wood': main}, atlas={'Wood': 2048}, tiled={'Grain': dict(level=lv, px=1280, slots=['rice'])}, sharpen={'Wood': .5}, sharpen_normal={'Wood': .3},
                ao_floor={'Wood': .22}, boxes=[((-rt, -rt, 0), (rt, rt, H))], close=[((.18, -.92, 1.22), (-.02, -.08, .74)), ((.35, -1.0, .50), (.05, -.30, .30))])


def vat_b():
    H, rb, rt = .600, .218, .268
    main, lv = tub(33, H, rb, rt, .027, 19, (.120, .450), H - .060, .050, (.03, .0), None, True)
    return dict(name_zh='小米桶（有蓋）', note='十九片桶板、兩道竹篾箍；五片板拼的圓蓋拉開一半，看得到裡面的米。',
                origin='底部中心，z=0 在地面；正面 -Y', reference=REF, groups={'Wood': main}, atlas={'Wood': 2048}, tiled={'Grain': dict(level=lv, px=1280, slots=['rice'])}, sharpen={'Wood': .5}, sharpen_normal={'Wood': .3},
                ao_floor={'Wood': .22}, boxes=[((-rt - .12, -rt, 0), (rt, rt + .1, H + .05))], close=[((.45, -.75, 1.12), (.02, -.02, .60)), ((.3, -.9, .45), (.02, -.2, .25))])


ITEMS = {'RiceVat_A': vat_a, 'RiceVat_B': vat_b}
