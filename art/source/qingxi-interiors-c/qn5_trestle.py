"""QN05h: the low display table in the middle of the grocery. Reference: art/references/QN05h/trestle-r5-cand-2.png (four planks, one of them a later and
paler one; rails and battens crossing over splayed legs; stretchers through the legs; one leg lashed with hemp)."""
from math import sin, cos, pi
import random
from mathutils import Matrix
import qn5_kit as K
from qn5_kit import V, P, G
import qn5_mats as MM
import gd30

ID = 'QN05h'
REF = 'art/references/QN05h/trestle-r5-cand-2.png'
H, TOP = .62, .056                                       # the top's height and the planks' thickness
GASH = ((.786, -.272, .600, -.263, .0065, .560), (-.786, -.300, -.655, -.306, .0050, .560), (.786, .262, .640, .274, .0075, .560), (-.786, .246, -.560, .240, .0060, .560), (-.786, -.090, -.690, -.096, .0045, .560), (.786, -.070, .700, -.078, .0045, .560))   # the plank ends have split


def trestle():
    M = dict(old=MM.wet(MM.wood('TableWood', base=(.128, .083, .054), foot=0.0, weather=.48, checks=1.15, along=.9, across=.40, grime=.55, old=.55, few=.5, ends=.50, rings=.9, gash=GASH), h=.11, k=.75),
             new=MM.wood('TablePatch', base=(.205, .150, .098), foot=None, weather=.40, checks=.8, along=.8, across=.40, grime=.45, old=.5, few=.3, ends=.55, rings=.9), rope=G.cord('TableCord', base=(.205, .150, .088)))
    rng = random.Random(12)
    obs = []
    T = lambda n, pts, w, h, s, tv=.5, mat='old', **k: obs.append(K.timber(n, M[mat], pts, w, h, seed=s, tv=tv, **{**dict(ch=.006, seg=.09, rough=.0030, corner=2), **k}))
    # the top: uneven planks with open joints
    ws, gaps = (.180, .174, .164, .178), (.009, .012, .007)
    y = -(sum(ws) + sum(gaps)) / 2
    for i, w in enumerate(ws):
        c = y + w / 2
        l, r = -.775 + rng.uniform(-.006, .010), .775 + rng.uniform(-.010, .006)
        e = lambda a: rng.uniform(-a, a)
        z = H - TOP / 2 - .0016 * (i % 2)
        T(f'Plank{i}', [(l, c + e(.001), z + e(.001)), (-.38, c + e(.0012), z - .0022), (0, c + e(.0012), z - .0034), (.38, c + e(.0012), z - .0020), (r, c + e(.001), z + e(.001))], w, TOP - (0, .002, .004, .001)[i], 3 + i, (.62, .38, .5, .44)[i],
          'new' if i == 2 else 'old', ch=.015, rough=.0068, corner=2, seg=.055)
        y += w + (gaps[i] if i < 3 else 0)
    # two rails along, two battens across, halved over each other above the legs
    zb = H - TOP - .0045
    for k, s in enumerate((-1, 1)):
        T(f'Rail{k}', [(-.690, s * .228, zb - .027), (0, s * .2285, zb - .0285), (.690, s * .228, zb - .027)], .050, .052, 20 + k, (.42, .55)[k], seg=.13)
        T(f'Batten{k}', [(s * .560, -.325, zb - .0310), (s * .561, 0, zb - .0315), (s * .560, .325, zb - .0310)], .062, .060, 24 + k, (.5, .36)[k], seg=.11)
    # the legs lean out both ways and stand flat on the floor
    foot = {}
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        t_, f_ = V((sx * .568, sy * .232, zb - .004)), V((sx * .668, sy * .306, -.012))
        foot[i] = (t_, f_)
        T(f'Leg{i}', [t_, t_.lerp(f_, .5) + V((sx * .003, 0, 0)), f_], .092, .080, 30 + i, (.48, .60, .40, .52)[i], up=V((0, 1, 0)), ch=.011, rough=.0052, seg=.065)
    at = lambda i, z: foot[i][0].lerp(foot[i][1], (foot[i][0].z - z) / (foot[i][0].z - foot[i][1].z))
    # stretchers, and their tenons showing on the outside
    def tenon(n, p, d, s, tv):
        d = V(d)
        T(n, [p + d * .010, p + d * .056], .024, .046, s, tv, ch=.003, seg=.03, rough=.001, corner=1)
    for i, j, z in ((0, 3, .232), (1, 2, .226)):
        T(f'Side{i}', [at(i, z), (at(i, z) + at(j, z)) / 2 + V((0, 0, -.002)), at(j, z)], .038, .050, 40 + i, .46 + .1 * i, seg=.13)
        for q, sy in ((i, -1), (j, 1)):
            if q:
                tenon(f'TenonS{q}', at(q, z), (0, sy, 0), 50 + q, .7)
    for i, j, z in ((0, 1, .262), (3, 2, .268)):
        T(f'Long{i}', [at(i, z), (at(i, z) + at(j, z)) / 2 + V((0, 0, -.004)), at(j, z)], .040, .052, 44 + i, .56 - .05 * i, seg=.15)
        for q, sx in ((i, -1), (j, 1)):
            if q:
                tenon(f'TenonL{q}', at(q, z) + V((0, 0, .004)), (sx, 0, 0), 60 + q, .66)
    # the front left leg split once: nine turns of hemp
    b = K.buf()
    d = (foot[0][1] - foot[0][0]).normalized()
    ex = (V((1, 0, 0)) - d * d.x).normalized(); ey = d.cross(ex)
    def round_(a, r):                                                                        # a turn that lies flat on the leg and bends at its arrises
        hx, hy, q = .046 + r, .040 + r, .014
        c_, s_ = cos(a), sin(a)
        n = 9
        k = (abs(c_ / hx) ** n + abs(s_ / hy) ** n) ** (-1 / n)
        return ex * c_ * k + ey * s_ * k
    for z0, turns, ph in ((.300, 5, .3), (.212, 4, 2.0)):
        m = 22 * turns
        pts = []
        for i in range(m + 1):
            a = ph + 2 * pi * i / 22
            pts.append(at(0, z0) + d * (.0092 * i / 22 + .0016 * sin(i * .7 + z0 * 40)) + round_(a, .0032))
        K.rope(b, pts, .0044, 6, .5, z0)
    face = at(0, .245) + V((.012, -.0455, 0))
    gd30.knot(b, face + V((0, -.004, .004)), (0, -1, .1), 5, r=.0115)
    gd30.ends(b, face + V((0, -.004, -.002)), (0, -1, 0), 9, n=3, ln=.095, r=.0042)
    obs.append(P.outward(b.obj('Cord', M['rope'], 0)))
    for o in obs:                                                                            # the feet are cut level
        for v in o.data.vertices:
            v.co.z = max(0.0, v.co.z)
    leg = lambda i: (V((min(foot[i][0].x, foot[i][1].x) - .05, min(foot[i][0].y, foot[i][1].y) - .045, 0)), V((max(foot[i][0].x, foot[i][1].x) + .05, max(foot[i][0].y, foot[i][1].y) + .045, .50)))
    boxes = [((-.78, -.36, .50), (.78, .36, H))] + [tuple(tuple(p) for p in leg(i)) for i in range(4)]
    return dict(name_zh='矮長檯', note='雜貨鋪中間擺乾貨的矮檯：四片厚薄不一的舊板，第三片是後來補的、顏色淺；外撇的四腳，橫檔穿過腳露出榫頭；左前腳裂過，用麻繩紮了兩道。',
                origin='底部中心，z=0；正面 -Y', reference=REF, groups={'Table': obs}, atlas={'Table': 2048}, sharpen={'Table': .5}, sharpen_normal={'Table': .3}, ao_floor={'Table': .24}, boxes=boxes, info={},
                close=[((-.95, -1.05, .95), (-.42, -.1, .42)), ((-1.0, -.95, .42), (-.62, -.25, .26))])


ITEMS = dict(Trestle=trestle)
