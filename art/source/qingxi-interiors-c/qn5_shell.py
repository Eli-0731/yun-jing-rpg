"""QN05a: the grocery's own shell, fifth round: five pieces of old lime wall, the roof, the flagstone floor and the wooden shop front.
References: art/references/QN05a/shop-inside-r5-cand-2.png and shop-front-r5-cand-1.png (the room), frontage-three-view-cand-3.png (the front),
art/references/QN06/walls-r5-cand-1.png (how the plaster lets go). Same outside size as before: 9 x 6 m, 8.3 x 5.3 m inside, eaves 3.2 m.

The walls are made the way the empty house's are (qn6_walls), but somebody lives here: only a few places have lost their plaster, none of it is wet.
"""
from math import sin, cos, pi, hypot, exp, atan, sqrt, radians
import random
from mathutils import noise, Matrix
import qn5_kit as K
from qn5_kit import V, P, G, F, S
import qn5_mats as MM
import qn6_walls as QW
import qn6_roof as RF

ID = 'QN05a'
ROOM = 'art/references/QN05a/shop-inside-r5-cand-2.png'
FRONT = 'art/references/QN05a/frontage-three-view-cand-3.png'
blob, WIN, ROOF, EAVE = QW.blob, QW.WIN, QW.ROOF, QW.EAVE

W = {
    'Wall_Back': dict(half=4.15, run=.35, seed=71, holes=[WIN(0.0)], wet=0, tone=.46, corner=0, lost=[blob(3.05, 3.02, 1.30, .50), blob(-3.55, 2.95, .75, .34), blob(-2.15, .76, .95, .26), blob(1.15, .78, .7, .24)],
        crack=[(-.45, 1.9), (-.70, 2.2), (-.62, 2.55), (-.85, 2.95)], top=lambda u: EAVE),
    'Wall_Right': dict(half=2.73, run=0.0, seed=83, holes=[], wet=0, tone=.5, corner=0, lost=[[(-2.9, 2.75), (-2.9, 3.35), (-2.1, 3.25), (-1.55, 2.95), (-1.75, 2.65), (-2.3, 2.60)], blob(1.25, 3.25, .9, .40), blob(1.9, .80, .9, .28)],
        crack=[(.6, 1.1), (.72, 1.6), (.58, 2.0), (.70, 2.5)], top=lambda u: ROOF(u)),
    'Wall_Left': dict(half=2.73, run=0.0, seed=97, holes=[], wet=0, tone=.44, corner=0, lost=[blob(-1.95, .82, 1.0, .36), blob(.9, 3.25, .9, .36)], crack=[(-1.2, 1.3), (-1.05, 1.8), (-1.2, 2.25)], top=lambda u: ROOF(u)),
    'Wall_FrontL': dict(half=1.075, run=0.0, seed=103, holes=[WIN(-.075)], wet=0, flat=True, tone=.48, corner=1, lost=[blob(.75, .80, .5, .34), blob(-.62, 2.75, .5, .3)], top=lambda u: EAVE),
    'Wall_FrontR': dict(half=1.075, run=0.0, seed=109, holes=[WIN(.075)], wet=0, flat=True, tone=.46, corner=-1, lost=[blob(-.72, .84, .5, .4), blob(.3, 2.95, .6, .26)], top=lambda u: EAVE),
}


def wall(item):
    c = {**W[item], 'least': .006}                                                          # no chips smaller than 8 cm across in a shop that is looked after
    f = QW.Field(c); f.mid = 0.0
    s = c['seed']
    M = dict(lime=MM.lime('Lime', s, base=(.610, .520, .400), rain=.15), adobe=MM.adobe('Adobe', s), mud=MM.adobe('MudJoint', s + 3, joint=True), stone=MM.fieldstone('FieldStone', s, moss=.0), wood=MM.wood('Lintel', base=(.150, .112, .078), foot=None, weather=.6, checks=.9, along=1.0, across=.5))
    pl = {k: [QW.plaster(f, f'Plaster{k}', M['lime'], p)] for k, p in (('L', -1), ('R', 1))}
    bs, br, bm = K.buf(), K.buf(), K.buf()
    QW.stones(f, bs); QW.bricks(f, br); QW.mudface(f, bm); QW.crown(f, bm)
    h = c['half']
    if c['corner']:                                                                          # the outer corner of the house: outside, end and top
        a, e = c['corner'] * h, c['corner'] * (h + .35)
        for q in (((a, .175, 0), (e, .175, 0), (e, .175, EAVE), (a, .175, EAVE)), ((e, .175, 0), (e, -.175, 0), (e, -.175, EAVE), (e, .175, EAVE)), ((a, .175, EAVE), (e, .175, EAVE), (e, -.175, EAVE), (a, -.175, EAVE))):
            q = q if c['corner'] < 0 else q[::-1]
            g = [(x + y, z + (y if z == EAVE and q[0][2] == EAVE else 0)) for x, y, z in q]
            bm.face([bm.vert(p, .5) for p in q], g, buv=[(x + 160, y + 20 * (q[1][0] == e)) for x, y in g], small=.06, smooth=False)
    base = [bs.obj('Stones', M['stone'], 60), br.obj('Bricks', M['adobe'], 60), bm.obj('MudFace', M['mud'], 50)]
    for k, (a, d, lo, hi) in enumerate(c['holes']):
        cu = (a + d) / 2
        base.append(K.timber(f'Lintel{k}', M['wood'], [(cu - .70, 0, hi + .066), (cu - .2, 0, hi + .068), (cu + .3, 0, hi + .063), (cu + .70, 0, hi + .066)], .384, .130, ch=.010, seg=.10, seed=s + k, tv=.5, rough=.003, corner=2))
    boxes, u, e = [], -h - c['run'] - .35 * (c['corner'] < 0), h + c['run'] + .35 * (c['corner'] > 0)
    for a, d, lo, hi in sorted(c['holes']):
        boxes += [((u, -.20, 0), (a, .175, EAVE)), ((a, -.20, 0), (d, .175, lo)), ((a, -.20, hi), (d, .175, EAVE))]
        u = d
    boxes.append(((u, -.20, 0), (e, .175, EAVE)))
    zh = dict(Wall_Back='後牆', Wall_Right='右牆', Wall_Left='左牆', Wall_FrontL='前牆左段（帶窗）', Wall_FrontR='前牆右段（帶窗）')[item]
    big = h > 2
    gs = {'PlasterL': pl['L'], 'PlasterR': pl['R'], 'Base': base} if big else {'Plaster': pl['L'] + pl['R'], 'Base': base}
    return dict(name_zh=f'雜貨鋪{zh}', note='雜貨鋪專用的舊白灰牆，整面一件、沒有接縫：灰皮發黃、有水漬和裂縫，幾處整片剝落露出土坯磚，牆腳卵石。窗洞位置大小同 QN01。',
                origin='牆的中線、地面高度；房間在 -Y 側', reference=ROOM, groups=gs, atlas={k: 2048 for k in gs}, sharpen={k: .5 for k in gs}, sharpen_normal={k: .3 for k in gs}, ao_floor={'Base': .18}, boxes=boxes, ao_ground=-.02,
                info=dict(wall_top_m=dict(eave=EAVE, ridge=round(ROOF(0), 3))), close=[((.3, -2.3, 1.55), (.5 * h, 0, 1.6)), ((-h * .40, -1.75, .95), (-h * .56, 0, .42))])


# ------------------------------------------------------------------ the roof
HX, N_R, YQ, TOPZ, RISE = 4.325, 36, RF.YQ, RF.TOPZ, RF.RISE
PITCH = 2 * HX / N_R
TIES = (-2.075, 0.0, 2.075)


def roof():
    M = dict(wood=MM.wood('RoofWood', base=(.112, .078, .052), foot=None, weather=.25, checks=.9, along=1.0, across=.5, grime=.45, smoke=.35), tile=MM.rooftile('RoofTile', .15, 1.15))
    rng = random.Random(5)
    out = []
    T = lambda n, pts, w, h, s, tv=.5, **k: out.append(K.timber(n, M['wood'], pts, w, h, seed=s, tv=tv, **{**dict(ch=.008, seg=.28, rough=.004, corner=1), **k})) or out[-1]
    R_ = lambda n, pts, r, s, tv=.5, N=14, **k: T(n, pts, 2 * r, 2 * r, s, tv, **{**dict(round_=N, ch=.004, seg=.24, rough=.010), **k})
    for s, x in enumerate(TIES):
        w = (-1, 1, -1)[s]
        R_(f'Tie{s}', [(x, -2.94 * w, 3.325), (x + .012, -1.0 * w, 3.318), (x - .010, .8 * w, 3.322), (x, 2.94 * w, 3.325)], (.122, .128, .118)[s], 5 + s, (.45, .55, .4)[s])
        R_(f'King{s}', [(x, 0, 3.40), (x + .004, 0, 4.0), (x, 0, 4.66)], .068, 20 + s, .5, 10, up=V((0, 1, 0)))
        for q in (-1, 1):
            R_(f'Queen{s}{q}', [(x, q * YQ, 3.40), (x, q * YQ, 4.06)], .060, 30 + 2 * s + q, .55, 10, up=V((0, 1, 0)))
            R_(f'Strut{s}{q}', [(x, q * (YQ - .02), 3.66), (x, q * .08, 4.14)], .043, 40 + 2 * s + q, .4, 8)
    for n, y, z, r in (('Ridge', 0, 4.698, .095), ('PurlinF', -YQ, 4.104, .086), ('PurlinB', YQ, 4.104, .086)):
        R_(n, [(-4.30, y, z + .004), (-2.075, y, z), (-1.0, y + .01, z - .010), (0, y, z), (1.1, y - .008, z - .008), (2.075, y, z), (4.30, y, z + .003)], r, 60 + int(r * 1000) + int(y * 3), .5)
    pts = lambda x, n=4: [V((x, .03 + 3.24 * i / n, TOPZ - RISE * (.03 + 3.24 * i / n))) for i in range(n + 1)]
    x0 = [-HX + PITCH * (i + 1) for i in range(8)]
    ms = [T(f'Rafter{i}', pts(x0[i]), .056 + .004 * (i % 3), .066, 100 + i, (.35, .6, .45, .7, .5, .3, .62, .48)[i], seg=.5) for i in range(8)]
    for side in (1, -1):
        for k in range(1, N_R):
            if side > 0 and k <= 8:
                continue
            i, x = rng.randrange(8), -HX + PITCH * k
            out.append(K.clone(ms[i], Matrix.Translation(V((x, 0, 0))) @ (Matrix.Rotation(pi, 4, 'Z') if side < 0 else Matrix()) @ Matrix.Translation(V((-x0[i], 0, 0)))))
    b, n = K.buf(), 0
    dy = RF.EXPO * cos(atan(RISE))
    for side in (1, -1):
        for c in range(N_R):
            x = -HX + PITCH * (c + .5)
            for r in range(int(3.27 / dy) + 1):
                y = .03 + r * dy
                z = lambda yy: TOPZ + .036 - RISE * yy
                f = lambda xx, yy: V((xx, yy, z(yy))) if side > 0 else V((-xx, -yy, z(yy)))
                J = Matrix.Translation(V((rng.uniform(-.006, .006), rng.uniform(-.008, .008), rng.uniform(0, .002)))) @ Matrix.Rotation(rng.uniform(-.035, .035), 4, 'Z')
                RF.tile(b, RF.seat(f(x, y), f(x + .05, y), f(x, y + .08)) @ J, False, (c * 97 + r) * 2 + (side > 0), max(0, min(1, rng.gauss(.45, .17))), .1); n += 1
    tl = [b.obj('TilesPlain', M['tile'], 50)]
    P.repeat(tl[0], len(tl[0].data.loops) // n, 96)
    ms = []
    for side in (1, -1):
        for c in range(N_R + 1):
            x = -HX + PITCH * c
            f = lambda y: V((side * x, side * y, TOPZ + .086 - RISE * y))
            b = K.buf()
            K.grid(b, lambda i, j: f(.02 + 3.25 * j / 4) + V(((i / 4 - .5) * .19 * side, 0, .044 * (1 - (i / 2 - 1) ** 2))), 4, 4, lambda i, j: (i * .055, 3.2 * j / 4), lambda i, j: (i * .055, 3.2 * j / 4), .45, small=.30)
            o = b.obj(f'Upper{side}{c}', M['tile'], 60)
            if len(ms) < 3:
                ms.append(o)
            else:
                o['uv_master'] = ms[c % 3].name
            tl.append(o)
    b = K.buf()
    K.grid(b, lambda i, j: V((-4.33 + 8.66 * j / 8, .13 * cos(pi * i / 5), 4.86 + .085 * sin(pi * i / 5))), 5, 8, lambda i, j: (i * .07, 8.66 * j / 8), lambda i, j: (i * .07, 8.66 * j / 8), .4, small=.3)
    tl.append(b.obj('RidgeCap', M['tile'], 60))
    lo = min(v.co.z for o in out + tl for v in o.data.vertices)
    for o in out + tl:
        o.data.transform(Matrix.Translation(V((0, 0, -lo))))
    return dict(name_zh='雜貨鋪屋頂（9 × 6 m）', note='三榀屋架（x = ±2.075、0，貨桿吊在上面）、三根桁、每 24 公分一根椽，瓦一片片仰放在椽子之間；木頭被煙燻黑。', origin='房間中心；往上抬 mountOffsetZ 就是房間裡的高度', reference=ROOM,
                groups={'Timber': out, 'Tiles': tl}, atlas={'Timber': 2048, 'Tiles': 2048}, sharpen={'Timber': .5, 'Tiles': .4}, sharpen_normal={'Timber': .3, 'Tiles': .3}, ao_floor={'Timber': .25, 'Tiles': .22}, hung=True, boxes=None,
                info=dict(mountOffsetZ=round(lo, 4)), close=[((-.6, -1.6, 1.6 - lo), (1.9, 2.0, 3.75 - lo))])


# ------------------------------------------------------------------ the floor
def flag(b, x0, x1, y0, y1, seed, z, tilt, tv, tread):
    """One flagstone: trodden hollow, its arrises gone, no side quite straight."""
    rng = random.Random(seed)
    w, d = x1 - x0, y1 - y0
    cut = lambda l: [0, .007, .024] + [.024 + (l - .048) * k / max(2, round(l / .13)) for k in range(1, max(2, round(l / .13)))] + [l - .024, l - .007, l]
    xs, ys = cut(w), cut(d)
    n, m = len(xs) - 1, len(ys) - 1
    wav = lambda a, k: .0060 * noise.noise(V((a * 2.3, k * 3.1, seed * .37))) + .0035 * noise.noise(V((a * 9, k * 3.1, seed * .37)))
    a0, ox, oy = rng.uniform(0, 2 * pi), rng.uniform(0, 9), rng.uniform(0, 9)
    corner = rng.randrange(4) if rng.random() < .30 else -1                                    # a corner gone
    cs = rng.uniform(.03, .08)
    def q(i, j):
        x, y = xs[i], ys[j]
        e = min(x, w - x, y, d - y)
        X = x0 + x + (wav(y, 0) * (1 - x / w) + wav(y, 1) * x / w)
        Y = y0 + y + (wav(x, 2) * (1 - y / d) + wav(x, 3) * y / d)
        r = max(0.0, 1 - e / .024)
        h = z + (x - w / 2) * tilt[0] + (y - d / 2) * tilt[1] - .0085 * r * r + .0035 * noise.noise(V((X * 3.1, Y * 3.1, seed))) + .0015 * noise.noise(V((X * 11, Y * 11, seed))) - .006 * tread(X, Y) * min(1, e / .15)
        if corner >= 0:
            cx, cy = (0, w)[corner % 2], (0, d)[corner // 2]
            k = max(0.0, 1 - (abs(x - cx) + abs(y - cy)) / cs)
            h -= .022 * min(1, k * 3)
        return V((X, Y, h)), e
    ids = []
    for i in range(n + 1):
        ids.append([])
        for j in range(m + 1):
            p, e = q(i, j)
            ids[-1].append(b.vert(p, tv, min(1, tread(p.x, p.y) * min(1, e / .10)), e, moss=0.0))
    gu = lambda k: (b.v[k][0] * cos(a0) - b.v[k][1] * sin(a0) + ox, b.v[k][0] * sin(a0) + b.v[k][1] * cos(a0) + oy)
    off = ((seed % 12) * 1.6, (seed // 12) * 1.1)
    bu = lambda i, j: (off[0] + xs[i], off[1] + ys[j])
    for i in range(n):
        for j in range(m):
            f = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            k = [ids[a][c] for a, c in f]
            b.face(k, [gu(x) for x in k], buv=[bu(*x) for x in f])
    ring = [(i, 0) for i in range(n)] + [(n, j) for j in range(m)] + [(i, m) for i in range(n, 0, -1)] + [(0, j) for j in range(m, 0, -1)]
    for a, c in zip(ring, ring[1:] + ring[:1]):
        A, C = ids[a[0]][a[1]], ids[c[0]][c[1]]
        p, r = V(b.v[A]), V(b.v[C])
        lo = [b.vert((v.x, v.y, v.z - .030), tv, 0, 0, moss=0.0) for v in (p, r)]
        o = lambda t: (off[0] + xs[t[0]] + (-.03 if t[0] == 0 else .03 if t[0] == n else 0), off[1] + ys[t[1]] + (-.03 if t[1] == 0 else .03 if t[1] == m else 0))
        b.face((C, A, lo[0], lo[1]), [gu(C), gu(A), gu(lo[0]), gu(lo[1])], buv=[bu(*c), bu(*a), o(a), o(c)])


def floor():
    import qn6_debris as D
    rng = random.Random(21)
    tread = lambda x, y: max(0.0, min(1.0, max(1.15 * exp(-((x + .9) / .8) ** 2) * (y < .6), 1.1 * exp(-((y + 1.75) / .55) ** 2), .8 * exp(-((y - .95) / .45) ** 2)) * (.75 + .9 * noise.noise(V((x * 1.1, y * 1.1, 3))))))
    b = [K.buf(), K.buf()]                                                                   # the stones left and right of the middle, a sheet of 2048 px for each half
    rows, y = [], -2.83
    while y < 2.83:
        d = rng.choice((.40, .46, .52, .58, .64)); d = d if 2.83 - y - d > .30 else 2.83 - y
        rows.append((y, d, -4.33, 4.33)); y += d
    rows.append((-3.13, .30, -2.0, 2.0))                                                       # under the shop front
    k = 0
    for y, d, xa, xb in rows:
        x = xa - (rng.uniform(0, .4) if xa < -3 else 0)
        while x < xb - .02:
            w = rng.uniform(.52, 1.12)
            w = w if xb - x - w > .32 else xb - x
            j = lambda: rng.uniform(.004, .009)
            x0, x1 = max(x, xa) + j(), x + w - j()
            if x1 - x0 > .1:
                if w > .62 and rng.random() < .12:                                             # two small ones in a large one's place
                    h = d * rng.uniform(.4, .6)
                    sp = ((y, h), (y + h, d - h))
                else:
                    sp = ((y, d),)
                for yy, dd in sp:
                    flag(b[x0 + x1 > 0], x0, x1, yy + j(), yy + dd - j(), 300 + k, rng.uniform(-.0035, .0035) + .004, (rng.gauss(0, .003), rng.gauss(0, .003)), max(0, min(1, rng.gauss(.5, .27))), tread); k += 1
            x += w
    m = G.worn_slab('ShopFlags', cols=((.094, .088, .081), (.228, .211, .190)))
    N, L = m.node_tree.nodes, m.node_tree.links                                              # no lichen indoors
    v = next(n for n in N if n.type == 'TEX_VORONOI' and abs(n.inputs['Scale'].default_value - 10.5) < .01)
    for l in list(v.outputs['Color'].links):
        q = l.to_socket; L.remove(l); q.default_value = (0, 0, 0, 1)
    rust = [q for n in N for q in n.inputs if q.type == 'RGBA' and not q.is_linked and abs(q.default_value[0] - 1.48) < .001 and abs(q.default_value[2] - .64) < .001]
    assert len(rust) == 1                                                                    # the yellow stains belong to a road in the rain
    rust[0].default_value = (1.16, 1.06, .88, 1)
    st = [q.obj(f'Flags{"LR"[k]}', m, 40) for k, q in enumerate(b)]
    e = K.buf()
    nx, ny = 76, 50
    K.grid(e, lambda i, j: V((-4.33 + 8.66 * i / nx, -2.83 + 5.66 * j / ny, -.0108 + .003 * noise.noise(V((i * .9, j * .9, 2))) - .0062 * tread(-4.33 + 8.66 * i / nx, -2.83 + 5.66 * j / ny))), nx, ny, lambda i, j: (i * .11, j * .107), lambda i, j: (i * .11, j * .107), .4, small=.30)
    K.grid(e, lambda i, j: V((-2.0 + 4.0 * i / 12, -3.13 + .30 * j / 2, -.0108)), 12, 2, lambda i, j: (i * .33, 9 + j * .19), lambda i, j: (i * .33, 9 + j * .19), .4, small=.30)
    so = e.obj('Joints', D.ground_mat('JointEarth', base=(.098, .080, .060)), 0)
    lo = min(v.co.z for o in st + [so] for v in o.data.vertices)
    for o in st + [so]:
        o.data.transform(Matrix.Translation(V((0, 0, -lo))))
    return dict(name_zh='雜貨鋪石板地', note='一百多塊大小不一的石板，走道踩得發亮凹下去，缺角、翹起幾公釐，縫裡是土。整片一件，左右兩張貼圖。', origin='房間中心；往下放 mountOffsetZ 就是地面高度', reference=ROOM, groups={'FloorL': [st[0], so], 'FloorR': [st[1]]}, atlas={'FloorL': 2048, 'FloorR': 2048}, sharpen={'FloorL': .6, 'FloorR': .6}, sharpen_normal={'FloorL': .3, 'FloorR': .3}, ao_floor={'FloorL': .30, 'FloorR': .30},
                ao_ground=-.002, boxes=[((-4.33, -2.83, -.05 - lo), (4.33, 2.83, -lo))], info=dict(mountOffsetZ=round(lo, 4)), close=[((-.5, -2.3, 1.6), (.6, .6, 0)), ((.3, -.9, .7), (.3, 0, 0))])


# ------------------------------------------------------------------ the front
def frontage():
    """4 m bay: a plank door on the left, a counter under a propped-up shutter on the right. -Y the street."""
    rng = random.Random(44)
    M = dict(frame=MM.wood('FrontFrame', base=(.135, .096, .064), foot=0.0, weather=.45, checks=1.0, along=1.0, across=.45, grime=.5), board=MM.wood('FrontBoards', base=(.150, .108, .073), foot=0.0, weather=.55, checks=1.0, along=1.0, across=.40, grime=.55),
             top=MM.wood('CounterTop', base=(.205, .142, .090), foot=None, weather=.10, checks=.8, along=1.0, across=.45, grime=.35), stone=MM.fieldstone('Plinth', 5, moss=.3), rope=G.hemp('FrontRope'))
    fr, bo, rp = [], [], K.buf()
    T = lambda L, n, mat, pts, w, h, s, tv=.5, **k: L.append(K.timber(n, M[mat], pts, w, h, seed=s, tv=tv, **{**dict(ch=.007, seg=.16, rough=.0035, corner=1), **k}))
    up = V((0, 1, 0))
    wob = lambda: rng.uniform(-.004, .004)
    for i, x in enumerate((-1.91, 0.0, 1.91)):
        T(fr, f'Plinth{i}', 'stone', [(x - .15, 0, .035), (x, 0, .037), (x + .15, 0, .035)], .32, .070, 3 + i, .4, ch=.018, rough=.006, corner=2)
        T(fr, f'Post{i}', 'frame', [(x, 0, .068), (x + wob(), wob(), 1.2), (x + wob(), 0, 2.4), (x, 0, 3.44)], .180, .200, 10 + i, (.45, .6, .4)[i], up=up, ch=.014)
    for s in (-1, 1):                                                                        # battens over the joint between the corner posts and the walls
        for y in (-.088, .088):
            T(fr, f'Cover{s}{y}', 'frame', [(s * 2.006, y, .074), (s * 2.006 + wob(), y, 1.7), (s * 2.006, y, 3.44)], .060, .046, 300 + int(s * 3 + y * 20), .5, up=up, ch=.005)
    for s in (-1, 1):                                                                        # threshold and the rail over the door: two beams with the groove between
        T(fr, f'Sill{s}', 'frame', [(-1.818, s * .052, .050), (-1.3, s * .052, .046), (-.55, s * .052, .034), (-.092, s * .052, .048)], .066, .096, 20 + s, .65, rough=.004)
        T(fr, f'Rail{s}', 'frame', [(-1.818, s * .052, 2.262), (-.95, s * .052, 2.258), (-.092, s * .052, 2.262)], .066, .110, 24 + s, .5)
    T(fr, 'Lintel', 'frame', [(-1.818, 0, 2.420), (-.9, 0, 2.416), (-.092, 0, 2.420)], .190, .200, 30, .5, ch=.012)
    T(fr, 'LintelR', 'frame', [(.092, 0, 2.420), (.9, 0, 2.414), (1.818, 0, 2.420)], .190, .200, 31, .45, ch=.012)
    T(fr, 'Plate', 'frame', [(-1.998, 0, 3.515), (-.7, 0, 3.511), (.8, 0, 3.513), (1.998, 0, 3.515)], .210, .150, 32, .4, ch=.012)
    for x0, x1 in ((-1.818, -.092), (.092, 1.818)):                                           # boards over the lintel
        x, k = x0, 0
        while x < x1 - .01:
            w = rng.uniform(.19, .29); w = w if x1 - x - w > .12 else x1 - x
            q = .014 + .012 * (k % 2); T(bo, f'Over{x0}{k}', 'board', [(x + w / 2, q, 2.515), (x + w / 2, q + wob() * .5, 2.98), (x + w / 2, q, 3.445)], w + .012 * (k % 2) - .002, .026, 40 + k + int(x0 * 7), rng.uniform(.2, .8), up=up, ch=.003, seg=.25, rough=.002); x += w; k += 1
        T(bo, f'OverRail{x0}', 'board', [(x0, -.018, 2.98), (x1, -.018, 2.98)], .045, .070, 60, .5)
    x = -1.812                                                                               # three planks of the door stand in the groove
    for k, w in enumerate((.285, .262, .290)):
        T(bo, f'Door{k}', 'board', [(x + w / 2, wob() * .5, .030), (x + w / 2 + wob(), wob(), 1.1), (x + w / 2, wob() * .5, 2.215)], w - .005, .034, 70 + k, (.62, .40, .55)[k], up=up, ch=.005, seg=.14, rough=.0035, corner=2); x += w
    for k, (x, lean, w, a, tv) in enumerate(((-1.72, .46, .270, .05, .7), (-1.50, .53, .285, -.03, .35), (-1.17, .47, .262, -.06, .55))):  # the others lean behind them
        T(bo, f'Off{k}', 'board', [(x, lean, .0), (x + a * .5, (lean + .085 + .042 * k) / 2 + .01, 1.08), (x + a, .085 + .042 * k, 2.12)], w, .034, 80 + k, tv, up=up, ch=.005, seg=.14, rough=.0035, corner=2, caps=(True, True))
    # the counter
    T(fr, 'CSill', 'frame', [(.092, 0, .057), (.95, 0, .054), (1.818, 0, .057)], .150, .096, 90, .5)
    x, k = .092, 0
    while x < 1.818 - .01:
        w = rng.uniform(.17, .27); w = w if 1.818 - x - w > .12 else 1.818 - x
        q = .006 + .012 * (k % 2); T(bo, f'Front{k}', 'board', [(x + w / 2, q, .096), (x + w / 2, q, .936)], w + .012 * (k % 2) - .002, .026, 100 + k, rng.uniform(.2, .85), up=up, ch=.004, seg=.14, rough=.003); x += w; k += 1
    for y, n in ((.045, 'In'), (-.022, 'Out')):
        T(fr, f'CRail{n}', 'frame', [(.092, y, .880), (1.818, y, .880)], .040, .090, 110 + int(y * 99), .5)
        T(fr, f'CMid{n}', 'frame', [(.092, y, .47), (1.818, y, .47)], .034, .070, 114 + int(y * 99), .6)
    for k, (y, w) in enumerate(((-.330, .225), (-.096, .238), (.128, .205))):
        x0, x1 = (.062, 1.848) if k != 1 else (.092, 1.818)
        T(fr, f'Top{k}', 'top', [(x0, y, .968), (.6, y, .967 - .003 * (k == 0)), (1.3, y, .966), (x1, y, .968)], w - .004, .060, 120 + k, (.55, .4, .6)[k], ch=.010, seg=.10, rough=.0035, corner=2)
    for k, x in enumerate((.46, 1.46)):                                                      # brackets on the street side
        T(fr, f'Arm{k}', 'frame', [(x, -.015, .905), (x, -.42, .908)], .060, .064, 130 + k, .5)
        T(fr, f'Brace{k}', 'frame', [(x, -.030, .56), (x, -.34, .885)], .052, .056, 134 + k, .5)
        T(fr, f'Foot{k}', 'frame', [(x, -.052, .48), (x, -.052, .72)], .064, .040, 137 + k, .5, up=up)
    # the shutter: boards on battens, hanging from the lintel by ropes, held up by a stick
    a = radians(63); h = V((0, -.135, 2.335)); d = V((0, -sin(a), -cos(a))); nrm = V((0, -cos(a), sin(a)))
    l, k = .03, 0
    for w in (.235, .262, .225, .255):
        c = h + d * (l + w / 2)
        T(bo, f'Shut{k}', 'board', [c + V((.105 + rng.uniform(0, .02), 0, 0)), c + V((.95, 0, 0)) + nrm * wob(), c + V((1.800 - rng.uniform(0, .02), 0, 0))], w - .006, .024, 150 + k, rng.uniform(.3, .85), up=nrm, ch=.004, seg=.14, rough=.003); l += w; k += 1
    for k, x in enumerate((.30, .95, 1.60)):
        c = lambda t: h + d * t + V((x, 0, 0)) - nrm * .029
        T(bo, f'Batten{k}', 'board', [c(.01), c(.5), c(l + .01)], .062, .032, 160 + k, .5, up=nrm, ch=.005)
    for x in (.36, 1.54):                                                                    # rope hinges round a batten's head and a peg in the lintel
        T(fr, f'Peg{x}', 'frame', [(x, -.085, 2.400), (x, -.190, 2.412)], .030, .030, 170, .5, round_=8, seg=.05)
        c = V((x, -.150, 2.368)); n = 14
        for t in range(3):
            K.rope(rp, [c + V((.011 * (t - 1) + .002 * sin(i), .030 * cos(2 * pi * i / n), .062 * sin(2 * pi * i / n))) for i in range(n)], .0052, 6, .5, close=True)
    q = h + d * (l - .14) + V((1.60, 0, 0)) - nrm * .046
    T(fr, 'Prop', 'frame', [(1.52, -.395, .998), (V((1.52, -.395, .998)) + q) / 2 + V((.006, 0, 0)), q], .036, .036, 175, .7, round_=9, ch=.003, rough=.005, seg=.12)
    fr.append(P.outward(rp.obj('Rope', M['rope'], 0)))
    bx = [((x - .10, -.11, 0), (x + .10, .11, 3.6)) for x in (-1.91, 0, 1.91)] + [((-1.82, -.03, 0), (-.97, .03, 2.25)), ((-1.87, .05, 0), (-1.02, .55, 2.0)), ((.06, -.44, 0), (1.85, .23, 1.0)), ((-1.91, -.10, 2.2), (1.91, .10, 3.6)), ((.10, -1.10, 1.85), (1.81, -.13, 2.34))]
    gs = {'Frame': fr, 'Boards': bo}
    return dict(name_zh='雜貨鋪店面（4 公尺）', note='左半是一塊塊插在槽裡的門板，三塊還在、三塊拆下來斜靠在屋裡；右半是櫃檯窗口，檯面摸得發亮，外面有托架，上面的木板窗用麻繩掛著、一根木棍撐開。-Y 是街、+Y 是店裡。', origin='4 公尺開間的中心、牆的中線、地面高度', reference=FRONT,
                groups=gs, atlas={k: 2048 for k in gs}, sharpen={k: .5 for k in gs}, sharpen_normal={k: .3 for k in gs}, ao_floor={k: .18 for k in gs}, boxes=bx, info={}, close=[((-.6, 3.2, 1.6), (.1, 0, 1.4)), ((1.5, -2.4, 1.7), (1.0, 0, 1.2)), ((.9, 1.3, 1.5), (.9, 0, .95))])


ITEMS = {**{k: (lambda k=k: wall(k)) for k in W}, 'Roof': roof, 'Floor': floor, 'Frontage': frontage}
