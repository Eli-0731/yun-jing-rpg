"""QN05g: what stands on the shelves and the counter. Reference: art/references/QN05g/goods-three-view-cand-2.png (parcels with a red slip, jugs under
cloth, a bamboo jar of sticks, slab sugar, tied paper, whisks and ladles, dried mushrooms); boxes, folded cloth, garlic, dates, peanuts and chillies
from the room picture QN05a/shop-inside-r5-cand-2.png."""
from math import sin, cos, pi, hypot
import random
from mathutils import Matrix, noise
import qn5_kit as K
from qn5_kit import V, P, G, F, S
import qn5_mats as MM
import qn5_small as Q
import qn5_basket as BK
import gd30

ID = 'QN05g'
REF = 'art/references/QN05g/goods-three-view-cand-2.png'
ROOM = 'art/references/QN05a/shop-inside-r5-cand-2.png'
T_ = lambda x, y, z, a=0.0: Matrix.Translation(V((x, y, z))) @ Matrix.Rotation(a, 4, 'Z')
cord = lambda r=.0022, n='GoodsCord', base=(.255, .182, .100): G.cord(n, base=base, r=r, pitch=r * 7)


def flat(name, note, objs, atlas=1024, ref=REF, box=None, close=None, **k):
    lo = min(v.co.z for o in objs for v in o.data.vertices)
    pts = [v.co for o in objs for v in o.data.vertices]
    x = (min(p.x for p in pts) + max(p.x for p in pts)) / 2
    for o in objs:
        o.data.transform(Matrix.Translation(V((-x, 0, -lo))))
    hi = [max(p[i] for p in pts) for i in range(3)]; l = [min(p[i] for p in pts) for i in range(3)]
    return dict(name_zh=name, note=note, origin='底部中心，z=0；正面 -Y', reference=ref, groups={'Goods': objs}, atlas={'Goods': atlas}, sharpen={'Goods': .5}, sharpen_normal={'Goods': .3}, ao_floor={'Goods': .22}, boxes=box or [((l[0] - x, l[1], 0), (hi[0] - x, hi[1], hi[2] - lo))], close=close, info={}, **k)


# ------------------------------------------------------------------ parcels
def kraft(name, base=(.345, .222, .122)):
    """Thick brown wrapping paper, handled and folded before: soft creases every way, rubbed pale on their ridges, greasy spots."""
    m, N, L, B, M = MM.start(name)
    uvo, u, v = MM.uvs(N, L)
    P_, px, py, pz = MM.pos(N, L)
    t = S.pbr(N, L, 'Paper001', S.uv_vec(N, L, 'GrainUV', scale=(3.0, 3.0)))
    c = MM.times(N, L, base, MM.grey(N, L, t['Color'], 'Paper001', .6, 1.4, 1.6))
    nz = lambda sc, d=5, r=.6: F._nz(N, L, sc, detail=d, rough=r, vec=P_)
    c = MM.mul(N, L, c, F._ramp(N, L, nz(13, 6, .66), [(.32, (.70, .66, .60)), (.54, (1, 1, 1)), (.74, (1.14, 1.13, 1.10))]))
    cr = None
    for sc, w, sd in ((22.0, .05, 0), (51.0, .06, 3)):                                       # creases: the edges of a crumple pattern
        q = N.new('ShaderNodeVectorMath'); q.operation = 'ADD'; L.new(P_, q.inputs[0])
        z = N.new('ShaderNodeVectorMath'); z.operation = 'SCALE'; z.inputs['Scale'].default_value = .030
        n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 16.0; L.new(P_, n2.inputs['Vector']); L.new(n2.outputs['Color'], z.inputs[0]); L.new(z.outputs[0], q.inputs[1])
        ve = N.new('ShaderNodeTexVoronoi'); ve.feature = 'DISTANCE_TO_EDGE'; ve.inputs['Scale'].default_value = sc; L.new(q.outputs[0], ve.inputs['Vector'])
        k = M('MULTIPLY', M('SUBTRACT', 1.0, F._mask(N, L, ve.outputs['Distance'], .0, w)), F._mask(N, L, nz(9 + sd, 3), .42, .62))
        cr = M('MAXIMUM', cr, k) if cr else k
    c = F._mix(N, L, M('MULTIPLY', cr, .24), c, MM.mul(N, L, c, (1.35, 1.33, 1.28)))
    c = F._mix(N, L, M('MULTIPLY', F._mask(N, L, nz(21, 4, .5), .63, .68), .40), c, MM.mul(N, L, c, (.60, .52, .42)))
    c = F._mix(N, L, M('MULTIPLY', M('SUBTRACT', 1.0, F._mask(N, L, MM.attr(N, 'edge'), 0, .012)), .30), c, MM.mul(N, L, c, (.62, .54, .44)))
    c = MM.mul(N, L, c, F._ramp(N, L, MM.attr(N, 'tv'), [(0.0, (.80, .77, .72)), (.5, (1, 1, 1)), (1.0, (1.18, 1.16, 1.12))]))
    L.new(MM.settle(N, L, c, .30, 0), B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .88
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 24.0; L.new(P_, vo.inputs['Vector'])
    h = M('ADD', M('MULTIPLY', vo.outputs['Distance'], .5), M('ADD', M('MULTIPLY', cr, .16), M('MULTIPLY', nz(40, 5), .5)))
    L.new(F._bump(N, L, h, strength=.9, dist=.0030), B.inputs['Normal'])
    return m


def parcel(b, r_, half, M, seed, tv, slip=True):
    """Paper folded round a block: the long seam in front, both ends tucked in like an envelope, a red slip pasted over it."""
    h = V(half)
    Q.soft(b, half, M, seed, (5, 4, 3), .0075, .0024, 11., tv, edge=.05)
    def face(fn, nu, nv, out, flip, gu, sm=1.0, t=.0013):
        n = (M.to_3x3() @ V(out))
        A = K.grid(b, lambda i, j: M @ (fn(i / nu, j / nv) + V(out) * (t + .0006 * noise.noise(V((i * 1.3, j * 1.1, seed))))), nu, nv, lambda i, j: gu(i / nu, j / nv), lambda i, j: gu(i / nu, j / nv), min(1, tv + .12), flip=flip, small=sm,
                   at=lambda i, j: dict(edge=min(j / nv, 1 - j / nv, i / nu, 1 - i / nu) * .05))
    o = seed * .9
    face(lambda u, v: V((-h.x * .97 + 2 * h.x * .97 * u, -h.y, h.z * (.97 - 1.25 * v))), 6, 3, (0, -1, 0), True, lambda u, v: (o + 2 * h.x * u + 1, v * h.z * 1.3))                              # the seam
    for s in (-1, 1):
        for k, z0 in enumerate((1, -1)):
            face(lambda u, v, s=s, z0=z0: V((s * h.x, (-h.y * .95 + 2 * h.y * .95 * u) * (1 - v * .96) * 1.0, z0 * h.z * (.96 - (1.50 if k == 0 else 1.05) * v))), 5, 4, (s, 0, 0), (s > 0) ^ (z0 > 0), lambda u, v, s=s, k=k: (o + 2 + s * .3 + k * .8 + 2 * h.y * u * (1 - v), v * h.z * 1.5), t=.0016 - .0006 * k)
    if slip:
        w = h.x * .27
        pts = [V((0, h.y * .25, h.z)), V((0, -h.y * .3, h.z)), V((0, -h.y + .008, h.z)), V((0, -h.y + .002, h.z - .002)), V((0, -h.y, h.z - .009)), V((0, -h.y, 0)), V((0, -h.y, -h.z + .012))]
        ot = [V((0, 0, 1)), V((0, 0, 1)), V((0, -.3, 1)), V((0, -1, 1)), V((0, -1, .2)), V((0, -1, 0)), V((0, -1, 0))]
        l = [0.0]
        for a, c in zip(pts, pts[1:]):
            l.append(l[-1] + (c - a).length)
        K.grid(r_, lambda i, j: M @ (pts[j] + ot[j].normalized() * (.0030 + .0006 * noise.noise(V((i, j * 1.7, seed)))) + V((-w + 2 * w * i / 2 + .0015 * noise.noise(V((i * 9, j * .7, seed))), 0, 0))), 2, 6, lambda i, j: (o + w * i, l[j]), lambda i, j: (w * i, l[j]), tv)


def parcels():
    M = dict(paper=kraft('ParcelPaper'), red=Q.red_paper('RedSlip'), cord=cord())
    b, r_, t = K.buf(), K.buf(), K.buf()
    h, z = (.105, .078, .0345), 0
    for k, (x, y, a) in enumerate(((0, 0, .01), (.002, -.003, -.02), (-.003, .002, .015), (.001, 0, -.01))):
        parcel(b, r_, h, T_(x, y, z + h[2], a), 3 + k, (.35, .6, .45, .7)[k]); z += 2 * h[2] + .0004
    Q.tie_up(t, (.1085, .0815, z / 2), T_(0, 0, z / 2), 4, .0021)
    return flat('紙包（四包一疊）', '牛皮色舊紙包的貨，兩頭折成信封角，貼一條紅紙，麻繩十字捆四包。', [b.obj('Paper', M['paper'], 40), r_.obj('Slip', M['red'], 0), P.outward(t.obj('Cord', M['cord'], 0))], close=[((.30, -.52, .40), (0, 0, .15))])


def parcels_b():
    M = dict(paper=kraft('ParcelPaperB', (.395, .268, .155)), red=Q.red_paper('RedSlipB'), cord=cord())
    b, r_, t = K.buf(), K.buf(), K.buf()
    for s, (x, n, h, sl) in enumerate(((-.125, 3, (.072, .070, .029), False), (.055, 2, (.088, .074, .040), False), (.225, 1, (.066, .066, .062), True))):
        z = 0
        for k in range(n):
            parcel(b, r_, h, T_(x + .002 * (-1) ** k, .003 * (k % 2) + .01 * s, z + h[2], .04 * (s - 1) + .02 * (-1) ** k), 11 + 5 * s + k, (.55, .35, .75, .5)[(s + k) % 4], sl); z += 2 * h[2] + .0004
        Q.tie_up(t, (h[0] + .003, h[1] + .004, z / 2), T_(x, .01 * s, z / 2, .04 * (s - 1)), 7 + s, .0019, s != 1)
    return flat('紙包（大小三捆）', '三捆大小不同的舊紙包並排，麻繩十字捆。', [b.obj('Paper', M['paper'], 40), r_.obj('Slip', M['red'], 0), P.outward(t.obj('Cord', M['cord'], 0))], ref=ROOM, close=[((.25, -.55, .36), (.02, 0, .08))])


# ------------------------------------------------------------------ jugs
def jug(seed, s=1.0, cl=(.250, .195, .105), gl={}, shape=0):
    M = dict(pot=Q.glaze(f'JugGlaze{seed}', **{**dict(foot=.030, H=.25 * s, runs=.8, mottle=.5), **gl}), cloth=MM.sackcloth(f'JugCloth{seed}', base=cl, dirt=.7, floor=0, yarn=.0013), cord=cord(.0019))
    b, t = K.buf(), K.buf()
    pr = [(.050, 0), (.055, .005), (.064, .040), (.077, .095), (.083, .140), (.077, .180), (.056, .212), (.043, .224), (.0405, .235), (.046, .245), (.0455, .252), (.037, .252)] if shape == 0 else [(.060, 0), (.066, .005), (.082, .040), (.093, .085), (.088, .125), (.064, .156), (.050, .166), (.048, .176), (.054, .186), (.0535, .193), (.044, .193)]
    pr = [(r * s, z * s) for r, z in pr]
    Q.jar(b, pr, 44, 34, seed)
    zt, r0 = pr[-2][1] + .0015, pr[-2][0] + .0012
    c = Q.cap(f'Cap{seed}', M['cloth'], r0, zt, r0 - .0040, zt - .0155 * s, r0 + .050 * s, seed, 9, .78, dome=.0035, body=pr)
    Q.neck_cord(t, r0 - .0035, zt - .0155 * s, seed, .0019, 2, ln=.036)
    return [b.obj(f'Jug{seed}', M['pot'], 0), c, P.outward(t.obj(f'JugCord{seed}', M['cord'], 0))]


def place(obs, x, y, a=0.0):
    for o in obs:
        o.data.transform(T_(x, y, 0, a))
    return obs


def jug_a():
    return flat('醬釉小罈', '口上蒙舊布、用細麻繩紮住的醬釉小罈，底下露胎。', jug(3, gl=dict(base=(.030, .014, .009), amber=(.118, .050, .019))), close=[((.16, -.48, .36), (0, 0, .17))])


def jug_b():
    return flat('醬釉小罈（褪色）', '釉燒得比較薄、斑斑駁駁的小罈，矮一點胖一點。', jug(8, 1.05, (.205, .135, .118), dict(mottle=.95, runs=.5, base=(.050, .028, .017), amber=(.250, .150, .070), rough=.34), 1), close=[((.16, -.48, .34), (0, 0, .13))])


def jug_c():
    M = dict(pot=Q.glaze('GreenGlaze', base=(.098, .106, .078), amber=(.215, .200, .145), clay=(.235, .160, .100), foot=.026, H=.20, runs=.55, mottle=.35, rough=.28), tv=0)
    b = K.buf()
    Q.jar(b, [(.052, 0), (.056, .004), (.066, .030), (.072, .080), (.071, .125), (.060, .150), (.051, .157), (.050, .166), (.054, .172), (.052, .176), (.044, .175), (.042, .16)], 40, 30, 5, rim=.165)
    K.turned(b, [(.030, .1755), (.053, .1765), (.0575, .180), (.056, .1845), (.040, .192), (.018, .197), (.0105, .2005), (.0100, .206), (.0140, .2125), (.0110, .2185), (.0008, .2205)], 36, 22, None, lambda a, r, z: (r, z), tv=.55, wear=lambda r, z: 0, center=(0, 0))
    o = [b.obj('Pot', M['pot'], 0)]
    return flat('青釉小罐', '灰青色的舊釉小罐，帶鈕的蓋子。', o, 1024, ROOM, close=[((.14, -.42, .32), (0, 0, .12))])


# ------------------------------------------------------------------ odds and ends
def chop_tube():
    M = dict(bam=G.culm('TubeBamboo', base=(.275, .180, .088), blotch=.35), stick=G.culm('Sticks', base=(.330, .230, .125)))
    b, s = K.buf(), K.buf()
    K.turned(b, [(.045, 0), (.0475, .002), (.0470, .030), (.0462, .060), (.0468, .066), (.0492, .070), (.0468, .074), (.0455, .100), (.0450, .160), (.0440, .165), (.0400, .1655), (.0385, .150), (.0385, .07)], 32, 30, raw=True)
    b.g = [[(y, x) for x, y in g] for g in b.g]
    K.disc(b, .045, 0, 32, 1.0, up=False, small=.3); K.disc(b, .0385, .07, 32, 1.0, small=.3)
    rng = random.Random(4)
    for k in range(19):
        a = k * 2.399; r = .0335 * ((k + .5) / 19) ** .5
        p = V((r * cos(a), r * sin(a), .071)); d = V((cos(a) * r * .32 + rng.gauss(0, .004), sin(a) * r * .32 + rng.gauss(0, .004), 0))
        L = .215 + rng.uniform(-.018, .018)
        rr = rng.uniform(.0038, .0046)
        K.culm(s, p, p + d + V((0, 0, L)), rr, rr * .9, 10 + k, 7, .5, rng.uniform(.2, .9))
    return flat('一筒竹筷', '竹節鋸成的筒子，插滿竹筷。', [b.obj('Tube', M['bam'], 40), P.outward(s.obj('Sticks', M['stick'], 40))], close=[((.10, -.40, .42), (0, 0, .18))])


def sugar():
    M = dict(sugar=MM.skin('SlabSugar', (.092, .034, .015), (.040, .014, .008), 1.0, 75., 0, .50, .0042, .10, blot=.7), paper=kraft('SugarPaper', (.420, .290, .165)))
    b, p = K.buf(), K.buf()
    def sheet(i, j, off=0.0):
        x, y = -.135 + .27 * i / 10, -.100 + .20 * j / 8
        q = max(abs(x) / .135, abs(y) / .100)
        return V((x * (1 + .02 * noise.noise(V((y * 20, 1, 1)))), y * (1 + .02 * noise.noise(V((x * 20, 2, 1)))), .0005 + off + max(0, q - .74) ** 1.6 * .085 * (1 + .9 * noise.noise(V((x * 11, y * 11, 3))))))
    for fl, off in ((False, .0008), (True, 0.0)):
        K.grid(p, lambda i, j: sheet(i, j, off), 10, 8, lambda i, j: (i * .027, j * .025), lambda i, j: (i * .027 + .35 * fl, j * .025), .5, flip=fl, small=1 if not fl else .4, at=lambda i, j: dict(edge=min(i, 10 - i, j, 8 - j) * .02))
    z = .0016
    for k, (x, y, a) in enumerate(((0, 0, .02), (.004, .003, -.05), (-.005, -.002, .06), (.003, .004, -.02), (-.002, -.004, .09), (.006, .001, -.06))):
        hz = .0088 + .0012 * (k % 3 - 1)
        Q.soft(b, (.082 - .002 * (k % 3), .058 + .002 * (k % 2), hz), T_(x, y, z + hz, a), 20 + k, (14, 10, 1), .0026, .0024, 75., (.4, .6, .3, .7, .5, .55)[k]); z += 2 * hz - .0004
    return flat('紅糖片', '六片深褐色的片糖疊在舊紙上，邊角敲碎過。', [b.obj('Sugar', M['sugar'], 40), p.obj('Wrap', M['paper'], 0)], close=[((.18, -.34, .24), (0, 0, .045))])


def paper():
    M = dict(paper=Q.edged(G.paper('OldPaper', (.560, .440, .265))), cord=cord(.0023))
    b, t = K.buf(), K.buf()
    rng = random.Random(8); z = 0
    hx, hy = .175, .125
    for k in range(13):
        th = rng.uniform(.0045, .0075)
        x, y, a = rng.gauss(0, .0022), rng.gauss(0, .0022), rng.gauss(0, .012)
        R = T_(x, y, 0, a)
        nx, ny = 16, 12
        ring = [(i, 0) for i in range(nx)] + [(nx, j) for j in range(ny)] + [(i, ny) for i in range(nx, 0, -1)] + [(0, j) for j in range(ny, 0, -1)]
        def at(i, j, zz, k=k):
            u, v = -hx + 2 * hx * i / nx, -hy + 2 * hy * j / ny
            e = .0042 * noise.noise(V((u * 23, v * 23, k * 3.3 + zz * 300))) + .0030 * noise.noise(V((u * 70, v * 70, k * 5.1 + zz * 300)))
            u += e * (i in (0, nx)) * (1 if i else -1) + 0; v += e * (j in (0, ny)) * (1 if j else -1)
            q = max(0, max(abs(u) / hx, abs(v) / hy) - .80)
            return R @ V((u, v, z + zz + (q * .05 * (k / 13) * max(0, .35 + noise.noise(V((u * 6, v * 6, k))))) + .0012 * noise.noise(V((u * 9, v * 9, k * .2)))))
        off = k * .09
        rows = [[b.vert(at(i, j, zz), .25 + .5 * rng.random() * 0 + .5 * ((k * 7) % 13) / 13, 0, .02, cut=1.0) for i, j in ring] for zz in (0, th * .5, th)]
        L = [0.0]
        for a_, c_ in zip(ring, ring[1:] + ring[:1]):
            L.append(L[-1] + (2 * hx / nx if a_[1] == c_[1] else 2 * hy / ny))
        for r in range(2):
            for i in range(len(ring)):
                i2 = (i + 1) % len(ring)
                g = [(L[i], .5 + off + r * .003), (L[i + 1], .5 + off + r * .003), (L[i + 1], .5 + off + r * .003 + .003), (L[i], .5 + off + r * .003 + .003)]
                b.face((rows[r][i], rows[r][i2], rows[r + 1][i2], rows[r + 1][i]), g, buv=[(x_, .4 + k * .011 + (y_ - .5 - off)) for x_, y_ in g])
        top = k == 12
        K.grid(b, lambda i, j: at(i * (nx // 8) if not top else i, j * (ny // 6) if not top else j, th), nx if top else 8, ny if top else 6, lambda i, j: (i / (nx if top else 8) * 2 * hx + k, j / (ny if top else 6) * 2 * hy), lambda i, j: (i / (nx if top else 8) * 2 * hx + (0 if top else .4), j / (ny if top else 6) * 2 * hy + (0 if top else .03 * k)), .6, small=1 if top else .12,
               at=lambda i, j: dict(edge=min(i, (nx if top else 8) - i, j, (ny if top else 6) - j) * .018 + .002))
        z += th
    Q.tie_up(t, (hx + .004, hy + .004, z / 2 + .0015), T_(0, 0, z / 2), 5, .0023)
    return flat('一疊手抄紙', '發黃的手抄紙，毛邊參差、翹角，麻繩十字捆著打活結。', [b.obj('Paper', M['paper'], 30), P.outward(t.obj('Cord', M['cord'], 0))], close=[((.26, -.50, .30), (0, 0, .05))])


def brushes():
    M = dict(bam=G.culm('WhiskHandle', base=(.290, .195, .098), blotch=.3), bri=MM.skin('Bristle', (.330, .220, .108), (.190, .118, .056), .4, 50., .5, .80, .0005, .2), wood=MM.wood('LadleWood', base=(.205, .125, .068), foot=None, weather=.05, grime=.45, along=.5, across=.25), cord=cord(.0028))
    h, br, t = K.buf(), K.buf(), K.buf()
    rng = random.Random(3)
    obs = []
    for k, (x, y, lx, ly, L) in enumerate(((-.054, -.014, -.12, -.03, .215), (-.016, -.022, -.02, -.10, .225), (-.034, .020, -.08, .08, .235))):
        ax = V((lx, ly, 1)).normalized(); s = ax.cross(V((0, 1, 0))).normalized(); u = s.cross(ax)
        p0 = V((x, y, 0)); top = p0 + ax * L * .60
        K.culm(h, p0, top, .0165, .0185, 3 + k, 10, .09, (.4, .6, .5)[k])
        for i in range(170):
            a = i * 2.399; q = ((i + .5) / 170) ** .5
            r0, r1 = .0165 * q, (.034 + .006 * rng.random()) * q
            d = s * cos(a) + u * sin(a)
            A = top + d * r0 - ax * .012; C = top + d * (r0 + r1) * .55 + ax * L * .22 + V((rng.gauss(0, .002), rng.gauss(0, .002), 0)); E = top + d * r1 + ax * (L * .40 - .018 * q * q + rng.uniform(-.014, .010)) + V((rng.gauss(0, .003), rng.gauss(0, .003), 0))
            K.reed(br, [A, C, E], lambda w: .0013 * (1 - .45 * w), rng.random(), roll=rng.uniform(0, 2.1))
        for dz in (.0, .006):
            n = 16
            K.rope(t, [top + ax * (.006 + dz) + (s * cos(2 * pi * i / n) + u * sin(2 * pi * i / n)) * .0205 for i in range(n)], .0024, 5, .5, close=True)
    for k, (x, y, lx, ly, L, R, tw) in enumerate(((.011, .010, .03, .05, .355, .046, .2), (.017, -.008, .20, -.04, .300, .038, -.5))):
        o = Q.ladle(M['wood'], f'Ladle{k}', L, R, R * .62, 5 + k)
        ax = V((lx, ly, 1)).normalized()
        F_ = Matrix.Translation(V((x, y, 0))) @ V((0, 0, 1)).rotation_difference(ax).to_matrix().to_4x4() @ Matrix.Rotation(tw, 4, 'Z') @ Matrix.Translation(V((0, 0, L))) @ Matrix.Rotation(pi, 4, 'Y')
        for q in o:
            q.data.transform(F_)
        obs += o
    # one cord round the lot
    def ring(z):
        pts = [V((x + lx * z, y + ly * z, 0)) for x, y, lx, ly, *_ in ((-.054, -.014, -.12, -.03), (-.016, -.022, -.02, -.10), (-.034, .020, -.08, .08), (.011, .010, .03, .05), (.017, -.008, .20, -.04))]
        rr = (.018, .018, .018, .009, .009); out = []
        for i in range(40):
            d = V((cos(2 * pi * i / 40), sin(2 * pi * i / 40), 0))
            sup = max(p.dot(d) + r for p, r in zip(pts, rr))
            out.append((d, sup))
        o = []
        for i, (d, s_) in enumerate(out):                                                    # the hull, from its support function
            e = V((-d.y, d.x, 0)); ds = (out[(i + 1) % 40][1] - out[i - 1][1]) / (4 * pi / 40)
            o.append(d * (s_ + .0026) + e * ds + V((0, 0, z)))
        return o
    for k in range(3):
        K.rope(t, [p + V((0, 0, .0030 * sin(i * .31 + k))) for i, p in enumerate(ring(.082 + .0056 * k))], .0028, 5, .5, close=True)
    gd30.knot(t, V((-.018, -.053, .086)), V((0, -1, 0)), 3, .0058); gd30.ends(t, V((-.018, -.053, .086)), V((0, -1, 0)), 4, 2, .05, .0023)
    return flat('鍋刷和木勺', '三把竹刷、兩支木勺用麻繩捆在一起立著。', obs + [P.outward(h.obj('Handles', M['bam'], 40)), br.obj('Bristles', M['bri'], 0), P.outward(t.obj('Cord', M['cord'], 0))], close=[((.14, -.55, .42), (-.01, 0, .20))])


def boxes():
    M = dict(wall=MM.bamboo_split('BoxBent', base=(.300, .200, .108)), top=MM.twill('BoxLid', strip=.0062, base=(.330, .230, .128), plain=True, dust=.45, floor=0, depth=.0014), cane=MM.bamboo_split('BoxCane', base=(.235, .150, .078)))
    b, t, c = K.buf(), K.buf(), K.buf()
    for s, (x, y, r, tiers) in enumerate(((-.115, 0, .112, (.066, .064, .040)), (.118, .012, .088, (.072, .038)))):
        z = 0
        for k, h in enumerate(tiers):
            last = k == len(tiers) - 1
            rr = r + (.0045 if last else 0)
            w = lambda a, q, zz, k=k, s=s: (q * (1 + .006 * cos(2 * a + k * 2 + s)), zz + .0008 * sin(3 * a + k))
            K.turned(b, [(rr - .003, z + .0006), (rr, z + .003), (rr + .0004, z + h * .5), (rr, z + h - .003), (rr - .003, z + h - .0006)], 44, 5, None, w, raw=True, center=(x, y), tv=.3 + .17 * k + .1 * s)
            K.ring(c, lambda a, zz=z + .008, q=rr + .0022: (V((x + q * cos(a), y + q * sin(a), zz)), V((cos(a), sin(a), 0))), 44, .0058, .0024, .5, seed=k + s)
            if not last:
                K.ring(c, lambda a, zz=z + h - .008, q=rr + .0022: (V((x + q * cos(a), y + q * sin(a), zz)), V((cos(a), sin(a), 0))), 44, .0058, .0024, .55, seed=k + s + 5)
            for q in range(3):                                                               # where the bent wall overlaps it is sewn with cane
                a = -pi / 2 + .25 + k * .5 + q * .055
                K.strap(c, [V((x + (rr + .0008) * cos(a), y + (rr + .0008) * sin(a), zz)) for zz in (z + .016, z + h / 2, z + h - .016)], [V((cos(a), sin(a), 0))] * 3, .0040, .0010, .7)
            z += h + .0004
        K.disc(t, r + .0016, z - .0035, 44, 1 / .0062, center=(x, y), rings=2, dz=lambda q, r=r: .0035 * (1 - (q / r) ** 2))
        K.ring(c, lambda a, zz=z - .002, q=r + .0035: (V((x + q * cos(a), y + q * sin(a), zz)), V((cos(a), sin(a), 0))), 44, .0040, .0032, .6, seed=9 + s)
    return flat('竹圓盒', '薄竹片圈成的圓盒，兩疊，蓋子是細篾編的。', [b.obj('Walls', M['wall'], 30), t.obj('Lids', M['top'], 0), c.obj('Cane', M['cane'], 50)], ref=ROOM, close=[((.20, -.50, .36), (0, 0, .09))])


def cloth():
    cs = (('ClothGrey', (.255, .205, .150)), ('ClothBlue', (.050, .062, .085)), ('ClothTan', (.335, .262, .170)))
    M = [MM.sackcloth(n, base=c, dirt=.45, floor=0, yarn=.0011) for n, c in cs]
    bs = [K.buf() for _ in cs]
    z, rng = 0, random.Random(6)
    for k, (c, n, hx, hy) in enumerate(((1, 4, .165, .118), (1, 3, .160, .112), (0, 4, .168, .116), (2, 3, .158, .114), (0, 3, .163, .110))):
        a, x, y = rng.gauss(0, .025), rng.gauss(0, .004), rng.gauss(0, .003)
        for i in range(n):
            hz = .0046 + .0006 * rng.random()
            dy = (.0035 if i % 2 else -.001) + rng.gauss(0, .001)
            Q.soft(bs[c], (hx - .002 * rng.random(), hy - .002 * (i % 2), hz), T_(x + rng.gauss(0, .0015), y + dy, z + hz, a + rng.gauss(0, .004)), 31 + k * 7 + i, (6, 5, 1), .0044, .0016, 9., .35 + .3 * rng.random(), sag=.0016, small=1.0 if i == n - 1 else .5, wear=.25)
            z += 2 * hz - .0011
    return flat('一疊布料', '五塊摺好的粗布：灰褐、靛藍、土黃，一層層壓得不太齊。', [b.obj(f'Cloth{i}', m, 0) for i, (b, m) in enumerate(zip(bs, M))], ref=ROOM, close=[((.26, -.48, .30), (0, 0, .06))])


# ------------------------------------------------------------------ trays of dried goods
def tray(kind):
    sd = dict(Mushrooms=1, Peanuts=2, Dates=3, Garlic=4, Chillies=5)[kind]
    R = dict(Mushrooms=.185, Peanuts=.175, Dates=.165, Garlic=.170, Chillies=.170)[kind]
    M = dict(weave=MM.stakes(f'TrayWeave{sd}', base=(.275, .190, .102), strand=.0056, dust=.25, floor=0, depth=.0030), cane=MM.bamboo_split(f'TrayCane{sd}', base=(.245, .160, .082)))
    b, h = K.buf(), K.buf()
    H = .058
    w = BK.basket(b, h, [(R * .70, 0), (R * .84, .009), (R * .95, H * .55), (R, H)], 2 * int(pi * R / .013), .0056, 44, 7, sd * 3, t=.004, rim=(.0068, .0056), oval=.02, amp=.02)
    base = [b.obj('Weave', M['weave'], 0), h.obj('Cane', M['cane'], 50)]
    d_ = K.buf(); K.disc(d_, R * .86, .006, 28, 1.0, rings=6, dz=lambda q: .026 * max(0, 1 - (q / (R * .86)) ** 2) - .004)      # only for the fall: it heaps them up
    dome = d_.obj('Dome', M['cane'], 0); still = [base[0], dome]
    sh = []
    if kind == 'Mushrooms':
        M['it'] = Q.shroom()
        for k in range(6):
            r = (.0265, .0285, .0245, .030, .026, .0235)[k]
            b = K.buf()
            pr = [(.0008, .0100), (r * .35, .0092), (r * .70, .0062), (r * .95, .0005), (r, -.0045), (r * .955, -.0085), (r * .88, -.0070), (r * .55, -.0015), (.0070, .0005), (.0052, -.0060), (.0048, -.0135), (.0006, -.0145)]
            Q.spindle(b, pr, 16, 15, k + 1, .20, (1, .93), wear=lambda q: 1.0 if q > .50 else 0)
            sh.append(b.obj(f'Shroom{k}', M['it'], 0))
        it = Q.fill('tray_mushrooms', sh, 74, still, R * .80, .075, .060, 5, 1.1, keep=R * .99)
    elif kind == 'Peanuts':
        M['it'] = Q.husk()
        for k in range(6):
            b, l = K.buf(), (.034, .037, .031, .036, .040, .024)[k]
            pr = [(.0004, l / 2), (.0052, l * .44), (.0079, l * .28), (.0076, l * .12), (.0060, 0), (.0078, -l * .14), (.0083, -l * .28), (.0055, -l * .44), (.0004, -l / 2)] if k < 5 else [(.0004, l / 2), (.0054, l * .4), (.0082, l * .12), (.0082, -l * .12), (.0056, -l * .4), (.0004, -l / 2)]
            Q.spindle(b, pr, 9, 9, k + 9, .16, (1, .95), .0035 if k % 2 else 0)
            sh.append(b.obj(f'Nut{k}', M['it'], 0))
        it = Q.fill('tray_peanuts', sh, 230, still, R * .82, .070, .032, 6, 1.5, keep=R * .99)
    elif kind == 'Dates':
        M['it'] = MM.skin('Date', (.140, .021, .014), (.048, .010, .008), .5, 62., 0, .48, .0052, .15, blot=.3)
        for k in range(6):
            b, l = K.buf(), (.027, .029, .026, .030, .028, .025)[k]
            r = l * .36
            Q.spindle(b, [(.0006, l / 2 - .0008), (r * .45, l * .485), (r * .86, l * .34), (r, l * .06), (r * .95, -l * .18), (r * .62, -l * .42), (.0006, -l / 2)], 10, 9, k + 20, .22, (1, .93), ribs=.035)
            sh.append(b.obj(f'Date{k}', M['it'], 0))
        it = Q.fill('tray_dates', sh, 230, still, R * .82, .070, .029, 7, 1.5, keep=R * .99)
    elif kind == 'Garlic':
        M['it'] = MM.skin('GarlicHead', (.470, .385, .285), (.345, .225, .195), .25, 34., .7, .52, .0012, .12, tip=((.255, .185, .105), 'wear'))
        for k in range(5):
            b, s = K.buf(), (1.0, .9, 1.08, .95, .86)[k]
            pr = [(.0016, .052), (.0032, .046), (.0036, .032), (.0055, .022), (.0125, .011), (.0225, .000), (.0258, -.011), (.0228, -.022), (.0110, -.0280), (.0006, -.0275)]
            Q.spindle(b, [(r * s, z * s) for r, z in pr], 20, 16, k + 30, .07, wear=lambda q: max(0, 1 - q * 4.2) if q < .9 else .7, ribs=.075)
            sh.append(b.obj(f'Head{k}', M['it'], 0))
        it = Q.fill('tray_garlic', sh, 42, still, R * .76, .078, .056, 8, .6, keep=R * .99)
    else:
        M['it'] = MM.skin('DryChilli', (.190, .018, .012), (.080, .009, .007), .6, 60, .85, .38, .0022, .08, tip=((.160, .112, .050), 'wear'))
        rng = random.Random(40)
        for k in range(6):
            b, L, bow = K.buf(), rng.uniform(.070, .092), rng.uniform(.006, .016)
            sp = [(0.0, .0015, 1), (.012, .0015, 1), (.0155, .0038, 1), (.018, .0050, 0), (.028, .0074, 0), (.28 * L + .018, .0070, 0), (.62 * L + .018, .0046, 0), (.86 * L + .018, .0024, 0), (L + .018, .0004, 0)]
            prev = None
            for z, r, we in sp:
                q = z / (L + .018)
                c = V((bow * sin(pi * q), .4 * bow * sin(3 * q * pi), (q - .5) * (L + .018)))
                rg = [b.vert(c + V((cos(2 * pi * i / 6), sin(2 * pi * i / 6) * .72, 0)) * r * (1 + .6 * noise.noise(V((i * 1.7, z * 70, k * 7))) * (1 - we)), .5, we) for i in range(6)]
                if prev:
                    for i in range(6):
                        g = [(i * .007, prev[1]), (i * .007 + .007, prev[1]), (i * .007 + .007, z), (i * .007, z)]
                        b.face((prev[0][i], prev[0][(i + 1) % 6], rg[(i + 1) % 6], rg[i]), g, buv=g)
                prev = (rg, z)
            sh.append(b.obj(f'Chilli{k}', M['it'], 0))
        it = Q.fill('tray_chillies', sh, 150, still, R * .74, .070, .045, 9, 1.5, keep=R * .96)
    import bpy
    bpy.data.objects.remove(dome, do_unlink=True)
    zh = dict(Mushrooms='乾香菇', Peanuts='帶殼花生', Dates='紅棗', Garlic='蒜頭', Chillies='乾辣椒')[kind]
    return flat(f'一籃{zh}', f'淺竹籃裝滿{zh}，一顆顆自己落下去堆成的，同一種大小差不多。', base + it, 1024, REF if sd == 1 else ROOM, [((-R, -R, 0), (R, R, .09))], close=[((.18, -.46, .36), (0, 0, .05))])


def rope_coil():
    """Two hanks of hemp rope lying coiled, bound twice with their own end."""
    M = dict(rope=G.cord('CoilRope', base=(.330, .248, .142), r=.0062, pitch=.036), thin=G.cord('CoilThin', base=(.285, .205, .115), r=.0040, pitch=.024))
    b, t = K.buf(), K.buf()
    rng = random.Random(4)
    for bb, cx, cy, R, r, rows, lay in ((b, -.055, .0, .078, .0062, 6, 3), (t, .098, .012, .050, .0040, 7, 3)):
        pts, n = [], 30
        for z in range(rows):
            for q in range(lay):
                k = q if z % 2 == 0 else lay - 1 - q
                rr = R - k * r * 1.9 + rng.gauss(0, r * .22); e, f = rng.uniform(.0, .05), rng.uniform(0, 6)
                for i in range(n):
                    a = 2 * pi * i / n; u = i / n
                    w = rr * (1 + e * cos(2 * a + f)) + (r * 1.9 * (-1 if z % 2 == 0 else 1) * max(0, (u - .8) / .2) if q < lay - 1 else 0)
                    zz = r + z * r * 1.78 + (r * 1.78 * max(0, (u - .8) / .2) if q == lay - 1 else 0) + .0012 * sin(3 * a + f)
                    pts.append(V((cx + w * cos(a), cy + w * sin(a), zz)))
        K.rope(bb, pts, r, 6, .5, .2, caps=True)
        H = r * 2 + (rows - 1) * r * 1.78
        for a in (-1.2, 1.7):                                                                # bound across
            c = V((cx + (R - (lay - 1) * r * .95) * cos(a), cy + (R - (lay - 1) * r * .95) * sin(a), H / 2)); o = V((cos(a), sin(a), 0)); s_ = V((-sin(a), cos(a), 0)); hw = (lay - 1) * r * .95 + r * 2.0; hh = H / 2 + r * .9
            for q in (-.5, .5):
                K.rope(bb, [c + s_ * (q * r * 2.1) + o * hw * (abs(cos(2 * pi * i / 16)) ** .6) * (1 if cos(2 * pi * i / 16) > 0 else -1) + V((0, 0, hh * (abs(sin(2 * pi * i / 16)) ** .6) * (1 if sin(2 * pi * i / 16) > 0 else -1))) for i in range(16)], r, 6, .6, close=True)
    return flat('兩捲麻繩', '粗細兩捲麻繩平放，用繩頭紮了兩道。', [P.outward(b.obj('Rope', M['rope'], 0)), P.outward(t.obj('Thin', M['thin'], 0))], ref=ROOM, close=[((.16, -.34, .26), (0, 0, .03))])


ITEMS = dict(RopeCoil=rope_coil, Parcels=parcels, Parcels_B=parcels_b, Jug_A=jug_a, Jug_B=jug_b, Jug_C=jug_c, ChopTube=chop_tube, Sugar=sugar, Paper=paper, Brushes=brushes, Boxes=boxes, Cloth=cloth,
             **{f'Tray_{k}': (lambda k=k: tray(k)) for k in ('Mushrooms', 'Peanuts', 'Dates', 'Garlic', 'Chillies')})
