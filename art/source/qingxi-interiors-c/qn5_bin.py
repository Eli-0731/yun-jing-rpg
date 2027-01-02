"""QN05f: the sloping grain bin. Reference: art/references/QN05f/grainbin-r5-cand-2.png (upright front boards, one of them newer and pale, a round rail
polished by sleeves, tenons through the posts, five kinds of grain, a scoop in the red beans)."""
from math import sin, cos, pi, hypot
import random
from mathutils import noise, Matrix
import qn5_kit as K
from qn5_kit import V, P, G
import qn5_mats as MM
import qn5_sack as SK

ID = 'QN05f'
REF = 'art/references/QN05f/grainbin-r5-cand-2.png'
W, D, HF, HB, HS = 1.74, .78, .50, .935, .745                       # outside width and depth, front rail, back posts, the sides at the back
PW = .070                                                           # posts
KINDS = ('rice', 'soy', 'red', 'mung', 'millet')


def board(name, mat, outline, t, place, seed, tv, **k):
    return P.plank(name, mat, [V(p) for p in outline], t, place, seed=seed, tv=tv, grid=k.pop('grid', .11), **{**dict(warp=.003, cup=.002, arris=.004), **k})


def row(widths, total, x0):
    k, x, out = total / sum(widths), x0, []
    for w in widths:
        out.append((x, x + w * k)); x += w * k
    return out


def bin_():
    M = dict(wood=MM.wood('BinWood', base=(.190, .128, .080), old=.9, few=.44, grime=.65, weather=.18, checks=1.0, along=1.1, across=.52),
             pale=MM.wood('BinPale', base=(.330, .250, .165), old=.9, few=.40, grime=.5, weather=.12, along=1.0, across=.5),
             rail=MM.wood('BinRail', base=(.215, .130, .070), old=.8, few=.50, grime=.45, weather=0.0, checks=.5, along=1.2, across=.5),
             box=MM.wood('Scoop', base=(.230, .155, .095), foot=None, grime=.5, weather=.05, along=.7, across=.4, checks=.3))
    o, rng = [], random.Random(8)
    yf, yb = -D / 2 + PW / 2, D / 2 - PW / 2
    for sx in (-1, 1):                                                                       # posts
        x = sx * (W / 2 - PW / 2)
        o.append(K.timber('PostF', M['wood'], [(x, yf, 0), (x + sx * .003, yf, HF * .5), (x, yf, HF + .030)], PW, PW, ch=.007, seg=.11, seed=20 + sx, tv=.5 + .1 * sx, up=(0, 1, 0), rough=.0022, corner=2, wear=lambda p: .5 if p.z > HF - .05 else .15))
        o.append(K.timber('PostB', M['wood'], [(x, yb, 0), (x - sx * .004, yb, HB * .5), (x, yb + .003, HB + .030 * (sx > 0))], PW, PW * .9, ch=.007, seg=.13, seed=30 + sx, tv=.45 - .1 * sx, up=(0, 1, 0), rough=.0022, corner=2, wear=lambda p: .3))
        for z in (.13, .38):                                                                 # tenons of the front rails seen from outside and in front
            o.append(K.timber('Tenon', M['wood'], [(x + sx * (PW / 2 - .01), yf + .004, z), (x + sx * (PW / 2 + .0045), yf + .004, z)], .024, .050, ch=.0015, seg=.05, seed=int(40 + z * 100 + sx), tv=.15, rough=.0006, corner=1))
        for z in (.14, .36, .58):
            o.append(K.timber('TenonB', M['wood'], [(x + sx * (PW / 2 - .01), yb, z), (x + sx * (PW / 2 + .008), yb, z)], .028, .036, ch=.003, seg=.05, seed=int(60 + z * 100 + sx), tv=.72, rough=.0008, corner=1))
    # front boards, upright
    x0, x1 = -W / 2 + PW, W / 2 - PW
    for k, (a, c) in enumerate(row([1.25, 1.05, 1.0, .82, 1.0, .88, .72, .85], x1 - x0, x0)):
        g = rng.uniform(.0008, .0030)
        top, bot = HF - .035, .105
        ol = [(bot, a + g), (top, a + g), (top, c - g), (bot, c - g)]
        o.append(board(f'Front{k}', M['pale' if k == 5 else 'wood'], [(x, y) for x, y in ol], .020, lambda x, d, z, k=k: V((z, yf - .010 + d + .0015 * (k % 2), x)), 70 + k, [.30, .62, .45, .22, .70, .5, .36, .58][k]))
    o.append(K.timber('FrontFoot', M['wood'], [(x0 - .01, yf - .002, .088), (0, yf - .002, .090), (x1 + .01, yf - .002, .088)], .034, .062, ch=.005, seg=.14, seed=81, tv=.40, rough=.0026, corner=2, caps=(False, False)))
    o.append(K.timber('FrontRail', M['rail'], [(x0 - .01, yf - .010, HF - .018), (-.3, yf - .010, HF - .021), (.35, yf - .010, HF - .017), (x1 + .01, yf - .010, HF - .018)], .066, .060, ch=.020, seg=.10, seed=82, tv=.62, rough=.0026, corner=3, caps=(False, False), wear=lambda p: 1.0 if p.z > HF - .02 else .4))
    # back: boards upright behind, and the plank the partitions stand against
    for k, (a, c) in enumerate(row([1.1, .95, .55, .95, .62, .95, .55, .5], x1 - x0, x0)):
        g = rng.uniform(.0008, .0026)
        t0, t1 = HB - .045 + rng.uniform(-.010, .010), HB - .045 + rng.uniform(-.010, .010)
        o.append(board(f'Back{k}', M['wood'], [(.10, a + g), (t0, a + g), (t1, c - g), (.10, c - g)], .018, lambda x, d, z: V((z, yb - .004 + d, x)), 90 + k, [.5, .34, .66, .42, .26, .55, .74, .4][k]))
    o.append(board('BackPlank', M['wood'], [(x0 + .002, .44), (x1 - .002, .44), (x1 - .002, HS - .012), (.2, HS - .006), (x0 + .002, HS - .016)], .018, lambda x, d, z: V((x, yb - .030 + d, z)), 101, .56, grid=.16))
    o.append(K.timber('BackFoot', M['wood'], [(x0 - .01, yb - .012, .120), (x1 + .01, yb - .012, .120)], .030, .060, ch=.004, seg=.3, seed=102, tv=.4, rough=.002, corner=1, caps=(False, False)))
    # sides, three boards each, the top one cut to the slope; partitions
    ya, yc = yf + PW / 2 - .004, yb - PW / 2 + .004
    zt = lambda y: HF - .012 + (HS - HF + .012) * (y - ya) / (yc - ya)
    for sx in (-1, 1):
        x = sx * (W / 2 - PW / 2 + .006)
        zs = [(.085, .085), (.235, .262), (.395, .470), None]
        for k in range(3):
            lo, hi = zs[k], zs[k + 1]
            a0, c0 = lo[0] + .0015, lo[1] + .0015
            a1, c1 = (hi[0] - .0015, hi[1] - .0015) if hi else (zt(ya), zt(yc))
            m = (ya + yc) / 2
            ol = [(ya, a0), (m, (a0 + c0) / 2 + .002), (yc, c0), (yc, c1), (m, (a1 + c1) / 2 + .002 * (hi is not None)), (ya, a1)]
            o.append(board(f'Side{k}', M['wood'], ol, .022, (lambda y, d, z, x=x: V((x + .011 - d, y, z))) if sx > 0 else (lambda y, d, z, x=x: V((x - .011 + d, y, z))), 110 + k + 5 * sx, [.34, .6, .46][k]))
    xs = [x0 + (x1 - x0) * k / 5 for k in range(6)]
    for k in range(1, 5):
        x = xs[k]
        h = lambda y: zt(y) - .004 + .004 * sin(k * 3 + y * 7)
        ol = [(ya - .002, .30), (yb - .034, .36), (yb - .034, h(yb - .034)), (.10, h(.10)), (-.12, h(-.12)), (ya - .002, HF - .034)]
        o.append(board(f'Part{k}', M['wood'], ol, .019, lambda y, d, z, x=x, k=k: V((x - .0095 + d, y + .006 * sin(k) * 0, z)), 130 + k, .40 + .12 * (k % 3), grid=.09))
    o.append(K.timber('Floor', M['wood'], [(x0, 0, .30), (x1, 0, .30)], D - .12, .012, ch=.001, seg=.9, seed=140, tv=.1, rough=.0005, corner=1, caps=(False, False)))
    y0h, y1h = yf + .006, yb - .030

    def hf(i):
        xa, xb = xs[i] + (.009 if i else -.0335), xs[i + 1] - (.009 if i < 4 else -.0335)
        pk = [(.10, .04), (-.05, .02), (.02, .05), (.06, -.02), (-.03, .03)][i]
        def f(x, y):
            u, v = (x - (xa + xb) / 2) / ((xb - xa) / 2), (y - y0h) / (y1h - y0h)
            z = HF - .058 + (HS - .085 - HF + .058) * v
            dome = max(0.0, 1 - u * u * .92) * (1 - (2 * v - .92) ** 2 * .55)
            z += (.066 + .012 * sin(i * 2.3)) * dome + .007 * noise.noise(V((x * 9, y * 9, i))) + .003 * noise.noise(V((x * 30, y * 30, i)))
            if i == 2:
                z += .010 * max(0, 1 - hypot(x - sc.x, y - sc.y) / .09)
            return z
        return [(xa, y0h), (xb, y0h), (xb, y1h), (xa, y1h)], f
    sc = V((.055, -.075, 0))
    z = hf(2)[1](sc.x, sc.y)
    sb = SK.scoop(M, (sc.x + .055, sc.y + .03, z + .034), .5, -.10, L=.155, W=.105, seed=9)
    places = []
    for i, kd in enumerate(KINDS):
        ol, f = hf(i)
        r = []
        for _ in range({'rice': 60, 'soy': 50, 'red': 55, 'mung': 60, 'millet': 0}[kd]):
            x, y = rng.uniform(ol[0][0] + .02, ol[1][0] - .02), rng.uniform(y0h + .03, y1h - .03)
            r.append((x, y, f(x, y) + K.SIZE[kd][2] * .28))
        places.append(r)
    spill = [(rng.uniform(-.28, .05), yf - .012 + rng.uniform(-.010, .010), HF + .0125 + .0022) for _ in range(5)]

    def level(k):
        out = []
        for i, kd in enumerate(KINDS):
            ol, f = hf(i)
            out.append(K.heap(f'{kd}{k}', kd, i, 5, ol, f, (4, 2, 1)[k] if kd != 'soy' else (6, 3, 2)[k], px=2048, shift=(ol[0][0], ol[0][1])))
            if k < 2 and places[i]:
                out.append(K.loose(f'{kd}L{k}', kd, i, places[i][::(1, 2)[k]], px=2048, seed=i + 3, rows=(2, 1)[k], seg=(6, 5)[k]))
        return out
    return dict(name_zh='斜口穀物櫃', note='五格：白米、黃豆、紅豆、綠豆、小米，裝得尖尖的。正面直板裡有一片後來換的淺色板，前緣橫木被袖子磨亮；立柱看得到榫頭。豆子自己排的，同一格大小一致。',
                origin='底部中心，z=0 在地面；正面 -Y', reference=REF, groups={'Wood': o + sb}, atlas={'Wood': 2048}, tiled={'Grain': dict(level=level, px=2048, slots=list(KINDS))}, sharpen={'Wood': .5}, sharpen_normal={'Wood': .3}, ao_floor={'Wood': .22},
                boxes=[((-W / 2, -D / 2, 0), (W / 2, D / 2, HF + .05)), ((-W / 2, D / 2 - .1, 0), (W / 2, D / 2, HB))], close=[((.10, -1.15, 1.25), (.02, -.05, .55)), ((-.95, -1.10, .75), (-.55, -.32, .36)), ((.35, -.72, .85), (.12, -.20, .55))])


ITEMS = {'GrainBin': bin_}
