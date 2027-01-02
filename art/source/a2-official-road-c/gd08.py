"""GD08 roadside notice board (C, 12/21 A2 pack, item ①).

Two old squared posts, two rails tenoned through them, five planks between; a small roof of grey tiles on cross arms. Old blank sheets of
paper are nailed to it: yellowed, stained, torn, curled. No writing. No concept picture shows this piece, so it follows the pack's text, the
three-view (art/references/GD08, no. 3) and the tea pavilion's timber and tiles (GD22).
"""
from math import sin, cos, pi, sqrt, radians
import random
import bpy
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree
import gd22
import gd_mats as G
import gd_parts as P

V = Vector
XP, PW = 0.720, 0.130                          # posts
Z1, Z0 = 1.822, 0.930                          # rails
ZR, TAN, YE = 2.232, 0.72, 0.284               # roof plane: its peak, its slope, where it ends
K = sqrt(1 + TAN * TAN)
FACE = -0.020                                  # the planks' front
HL = 0.955                                     # half length of the roof's timber


def under(y, d):
    """Height of a surface d below the roof plane (measured square to it) at distance y from the middle."""
    return ZR - TAN * abs(y) - d * K


def sheet_place(cx, cz, deg):
    c, s = cos(radians(deg)), sin(radians(deg))
    return lambda x, h, z: V((cx + x * c - z * s, FACE - h, cz + x * s + z * c))


def papers(M):
    out, heads = [], P.Buf()
    q = lambda *p: [V(a) for a in p]
    # A: tall, lower edge rotten, a corner rolled over
    a = q((-.135, -.190)) + P.torn((-.135, -.200), (.135, -.206), 3, 0.022) + q((.137, .213), (-.128, .215))
    # B: wide, its upper right corner rolled down
    b_ = q((-.168, -.135), (.165, -.139), (.170, .138), (-.166, .142))
    # C: hangs crooked from one nail, its lower left corner torn off
    c = P.torn((-.137, -.085), (-.040, -.205), 11, 0.016) + q((-.040, -.205), (.134, -.202), (.138, .208), (-.133, .205))
    # D: half gone
    d = P.torn((-.132, -.070), (.030, -.155), 21, 0.024) + P.torn((.030, -.155), (.134, -.105), 27, 0.022) + q((.134, -.105), (.131, .150), (-.135, .147))
    # E: what is left of one
    e = P.torn((-.070, -.050), (.064, -.066), 31, 0.014) + q((.064, -.066)) + P.torn((.064, -.066), (.058, .055), 37, 0.010) + q((.058, .055), (-.068, .062))
    S = [('A', a, -0.455, 1.530, 1.5, 0.45, [(-.088, .186), (.114, .190)], [(-.128, .215, .034, .012)], 41, .010),
         ('B', b_, -0.040, 1.590, -1.0, 0.20, [(-.144, .118), (.040, .121), (-.142, -.112)], [(.170, .138, .060, .016)], 42, .012),
         ('C', c, 0.405, 1.415, -8.5, 0.68, [(-.010, .185)], [(.134, -.202, .062, .024), (.138, .208, .030, .020)], 43, .016),
         ('D', d, -0.235, 1.165, 2.0, 0.88, [(-.112, .125), (.108, .127)], [(-.135, .147, .022, .014)], 44, .009),
         ('E', e, 0.165, 1.135, -4.0, 0.95, [(-.006, .038)], [], 45, .006)]
    for name, ol, cx, cz, deg, tv, nails, curls, seed, puff in S:
        pl = sheet_place(cx, cz, deg)
        out.append(P.paper('Paper' + name, M['paper'], ol, pl, seed, tv, nails, curls, puff=puff))
        for i, (x, z) in enumerate(nails):
            P.nail(heads, pl(x, 0.0088, z), (0.05 * (i % 2), -1, 0.10), 0.0062, 0.0045, seed + i)
    out.append(P.outward(heads.obj('Nails', M['iron'], 30)))
    return out


def build():
    timber = P.timber
    M = dict(post=G.timber('GD_BoardPost', base=(0.225, 0.150, 0.090), foot=0.0, open_air=True, weather=0.36, top_moss=0.5, old=1.0, climb=0.70),
             plank=[G.timber(f'GD_Plank{i}', base=b, open_air=True, weather=w, old=0.7) for i, (b, w) in enumerate((((0.200, 0.128, 0.076), 0.22), ((0.270, 0.186, 0.116), 0.55), ((0.232, 0.150, 0.088), 0.30)))],
             rail=G.timber('GD_Rail', base=(0.215, 0.143, 0.087), open_air=True, weather=0.34, top_moss=0.4, old=0.4),
             raf=G.timber('GD_SmallRafter', base=(0.250, 0.166, 0.100), across=0.4), lath=G.timber('GD_Lath', base=(0.270, 0.182, 0.112)),
             tile=G.tile('GD_Tile'), cap=G.tile('GD_Cap', val=0.9), mortar=G.mortar('GD_Mortar'), paper=G.paper('GD_Paper'), iron=G.iron('GD_Iron'),
             stone=G.granite('GD_FieldStone', cols=((0.098, 0.078, 0.054), (0.270, 0.215, 0.150)), moss=0.9, foot_moss=0.75, dressed=False), earth=G.joint_earth('GD_Trodden'), blade=G.blade('GD_Blade'))
    frame, board = [], []
    fw = V((0, 1, 0))
    # ---------------------------------------------------------------- posts, rails, planks
    for k, sx in enumerate((-1, 1)):
        x = sx * XP
        top = under(0.045, 0.054)
        o = timber(f'Post{k}', M['post'], [(x + 0.004 * sx, 0.003, 0), (x - 0.003, 0, 0.7), (x + 0.002, 0, 1.5), (x, 0, top)], PW, PW, ch=0.015, seg=0.095, seed=311 + k, tv=0.45 + 0.15 * k, up=fw, rough=0.0085, corner=3,
                   taper=lambda t: 1.09 - 0.09 * min(1.0, t / 0.6))
        P.shift(o, lambda q: V((q.x, q.y, max(0.003, q.z))))       # clear of the stones' undersides
        frame.append(P.split_uv(o, (0.72, 1.44)))
    for k, z in enumerate((Z1, Z0)):             # the rails' tenons come out of the posts
        o = timber(f'Rail{k}', M['rail'], [(-XP - 0.112, 0, z), (0.0, 0.001, z - 0.004), (XP + 0.110, 0, z + 0.001)], 0.054, 0.072, ch=0.008, seg=0.09, seed=321 + k, tv=0.55 - 0.2 * k, rough=0.005)
        board.append(P.split_uv(o, (0.0,), 0))
        for j, sx in enumerate((-1, 1)):         # pegs from front to back
            p = (sx * XP + 0.006 * sx, 0, z + 0.004)
            frame.append(timber(f'Peg{k}{j}', M['rail'], [(p[0], -PW / 2 - 0.017, p[2]), (p[0], 0, p[2]), (p[0], PW / 2 + 0.015, p[2] - 0.002)], 0.031, 0.031, ch=0.004, round_=10, seg=0.07, seed=330 + 2 * k + j, tv=0.35 + 0.1 * j, rough=0.002))
    hs = (0.179, 0.138, 0.168, 0.147, 0.159)
    z = Z1 - 0.034
    gap = (Z1 - Z0 - 0.068 - sum(hs)) / 6
    rng = random.Random(8)
    xe = XP - PW / 2 + 0.010
    for i, h in enumerate(hs):
        z -= gap + h / 2
        c0, c1 = rng.uniform(-.2, .2) * h, rng.uniform(-.25, .25) * h

        def ends(side, c, ln, w):                # a drying crack runs in from the end
            return [(side * xe, c + w / 2), (side * (xe - ln * .5), c + w * .3 + 0.002), (side * (xe - ln), c + 0.003), (side * (xe - ln * .5), c - w * .2), (side * xe, c - w / 2)]
        h2 = h / 2
        ol = [(-xe, -h2), (xe, -h2 + 0.001)] + ends(1, c1, (0.10, 0.02, 0.15, 0.03, 0.08)[i], 0.004)[::-1] + [(xe, h2), (-xe, h2 - 0.001)] + ends(-1, c0, (0.03, 0.12, 0.02, 0.17, 0.05)[i], 0.004)
        d0 = (0.001, 0.005, 0.0, 0.007, 0.002)[i]
        o = P.plank(f'Plank{i}', M['plank'][(0, 1, 2, 1, 0)[i]], ol, 0.026, lambda x, d, zz, z=z, d0=d0: V((x, FACE + d0 + d, z + zz)), seed=340 + i, tv=(0.30, 0.55, 0.60, 0.85, 0.40)[i], warp=0.003, cup=0.0025, grid=0.060)
        board.append(P.split_uv(o, (0.0,), 0))
        z -= h / 2
    for k, x in enumerate((-0.385, 0.400)):      # battens on the back
        o = timber(f'Batten{k}', M['rail'], [(x, 0.0235, Z0 - 0.010), (x + 0.004, 0.0235, 1.35), (x, 0.0235, Z1 + 0.012)], 0.062, 0.026, ch=0.005, seg=0.12, seed=350 + k, tv=0.6, up=fw, rough=0.003)
        P.shift(o, lambda q: V((q.x, q.y + 0.013, q.z)))
        board.append(P.split_uv(o, (1.35,)))
    board += papers(M)
    wood = [o for o in board if o.name.startswith('Plank')]
    front = [BVHTree.FromPolygons([v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons]) for o in wood]
    b = P.Buf()                                  # the battens' nails show on the front of the planks
    for x in (-0.385, 0.400):
        z = Z1 - 0.034
        for i, h in enumerate(hs):
            z -= gap + h / 2
            q = front[i].ray_cast(V((x + 0.012 * sin(i * 2.1), -0.2, z + 0.2 * h * cos(i * 1.7))), V((0, 1, 0)))[0]
            P.nail(b, q + V((0, 0.0012, 0)), (0, -1, 0.04), 0.0055, 0.0044, 60 + i)
            z -= h / 2
    board.append(P.outward(b.obj('PlankNails', M['iron'], 30)))
    # ---------------------------------------------------------------- roof timber
    rr, yp = 0.034, 0.214                        # eave poles
    zp = under(yp, 0.050) - rr * K
    za = zp - rr - 0.031 + 0.030                 # cross arms, the poles lie half sunk in their notched ends
    for k, sx in enumerate((-1, 1)):
        frame.append(timber(f'Arm{k}', M['rail'], [(sx * XP, -0.262, za), (sx * XP, 0, za), (sx * XP, 0.262, za)], 0.056, 0.062, ch=0.008, seg=0.08, seed=360 + k, tv=0.5, rough=0.004))
        frame.append(timber(f'EavePole{k}', M['rail'], [(-HL + 0.012, sx * yp, zp), (0, sx * yp, zp - 0.005), (HL - 0.008, sx * yp, zp)], 2 * rr, 2 * rr, ch=0.004, round_=12, seg=0.12, seed=364 + k, tv=0.45 + 0.2 * k, rough=0.005))
        P.split_uv(frame[-1], (-0.32, 0.32), 0)
    zt = under(0.0, 0.050) - 0.030 * K
    frame.append(P.split_uv(timber('RidgePole', M['rail'], [(-HL + 0.02, 0, zt), (0, 0, zt - 0.003), (HL - 0.02, 0, zt)], 0.060, 0.060, ch=0.003, round_=10, seg=0.14, seed=368, tv=0.5, rough=0.004), (-0.32, 0.32), 0))
    n, raf = 9, []
    for i in range(n):
        x = -HL + 0.030 + (2 * HL - 0.060) * i / (n - 1)
        for k, s in enumerate((-1, 1)):
            y0, y1 = 0.004 * s, (YE - 0.004) * s
            raf.append(timber(f'Rafter{i}{k}', M['raf'], [(x, y0, under(y0, 0.032)), (x, y1, under(y1, 0.032))], 0.046, 0.036, ch=0.005, seg=0.09, seed=370 + 2 * i + k, tv=rng.random(), rough=0.0028))
    keep = (0, 17, 6, 11, 5, 14)                 # both end pairs are seen most, the others take one of these six
    frame += [P.copy_of(o, raf[j if j in keep else keep[2 + j % 4]]) for j, o in enumerate(raf)]
    L = YE * K
    nb, laths = 3, []
    for k, s in enumerate((-1, 1)):              # boards on the rafters
        for i in range(nb):
            a0, a1 = L * i / nb + 0.0015, L * (i + 1) / nb - 0.0015
            y = (a0 + a1) / 2 / K * s
            hl = HL - 0.003 * k
            o = timber(f'Lath{k}{i}', M['lath'], [(-hl, y, under(y, 0.0068)), (0, y, under(y, 0.0068)), (hl, y, under(y, 0.0068))], a1 - a0, 0.0125, ch=0.003, seg=0.22, seed=390 + 3 * k + i, tv=rng.random(), up=V((0, s * TAN, 1)).normalized(), rough=0.0015)
            P.unseen(P.split_uv(o, (-0.32, 0.32), 0), lambda p: p.normal.z > 0.3)
            laths.append(o)
            frame.append(P.copy_of(o, laths[i]))
    tiles = P.tile_roof('Tiles', M['tile'], 0.92, YE + 0.008, ZR, TAN, seed=23, wet=0.36, units=16, pitch=0.1815)
    frame += tiles
    frame += P.ridge(M, 0.945, ZR + 0.043)
    # ---------------------------------------------------------------- feet
    sp, grass = [], []
    rng = random.Random(17)
    FEET = (((-0.105, -0.075, .150, .110, .150, 50), (0.030, -0.125, .165, .105, .130, -4), (0.122, 0.000, .115, .150, .150, 8), (0.040, 0.122, .160, .100, .125, -12), (-0.105, 0.080, .125, .105, .120, 38)),
            ((-0.118, 0.010, .110, .155, .145, -6), (-0.035, -0.122, .150, .100, .120, 8), (0.095, -0.090, .140, .110, .150, -42), (0.110, 0.070, .125, .105, .115, 55), (-0.020, 0.125, .170, .105, .140, 5), (0.175, -0.150, .075, .065, .055, 10)))
    for k, sx in enumerate((-1, 1)):
        x0 = sx * XP
        sp += [(x0 + x, y, h * 0.24, a, c, h, deg, 1100 + 100 * k + 9 * i, rng.uniform(.15, .85)) for i, (x, y, a, c, h, deg) in enumerate(FEET[k])]
        frame.append(P.mound(f'FootEarth{k}', M['earth'], x0, 0.0, 0.195, 0.038, 11 + k, ry=0.175))
        for _ in range(15):
            a, r = rng.uniform(0, 2 * pi), rng.uniform(0.85, 1.08)
            grass.append((x0 + 0.20 * r * cos(a), 0.18 * r * sin(a), 0.004, rng.randint(5, 9), rng.uniform(0.05, 0.13), 0.012, (0.5 * cos(a), 0.5 * sin(a))))
    frame.append(P.field_stones('FootStones', M['stone'], sp))
    g = P.grass('Grass', M['blade'], grass)
    px = PW / 2 + 0.010
    return dict(asset='GD08_NoticeBoard', name_zh='路邊告示板', groups={'Board': board, 'Frame': frame}, detail={'Grass': [g]}, detail_group={'Grass': 'Frame'}, blades=('Grass',),
                lod_ratio={'Frame': (0.5, 0.185)}, sharpen={'Board': 0.5, 'Frame': 0.5}, ao_floor={'Board': 0.30, 'Frame': 0.25}, ao_distance=0.35,
                boxes=[((-XP - px, -px, 0), (-XP + px, px, 1.95)), ((XP - px, -px, 0), (XP + px, px, 1.95)), ((-XP + px, -0.05, Z0 - 0.04), (XP - px, 0.05, Z1 + 0.04)), ((-1.0, -0.30, 1.93), (1.0, 0.30, 2.40))],
                origin='兩柱中間，z=0 貼地；正面 -Y（貼紙的那面）', note='五張舊紙都是空白的，沒有文字；設計圖沒有畫到告示板，外形照工作包文字和三視圖',
                reference='art/references/GD08/board-three-view-cand-3.png')


VIEWS = {
    'front': dict(loc=(0, -7.0, 1.25), look=(0, 0, 1.2), lens=75, res=(1200, 1200)),
    'side': dict(sun=52, loc=(7.0, 0, 1.25), look=(0, 0, 1.2), lens=75, res=(1000, 1200)),
    'back': dict(sun=142, loc=(0, 7.0, 1.25), look=(0, 0, 1.2), lens=75, res=(1200, 1200)),
    'road': dict(loc=(-1.7, -2.9, 1.62), look=(0.02, 0, 1.30), lens=32, res=(1500, 1200)),
    'papers': dict(loc=(-0.35, -1.55, 1.62), look=(-0.03, 0, 1.40), lens=38, res=(1500, 1000)),
    'close': dict(loc=(0.05, -0.75, 1.62), look=(0.22, 0, 1.48), lens=40, res=(1500, 1000)),
    'roof': dict(loc=(-1.75, -1.70, 2.75), look=(-0.45, 0, 2.20), lens=45, res=(1500, 1000)),
    'eave': dict(exposure=0.6, loc=(-1.35, -1.05, 1.62), look=(-0.62, 0, 2.03), lens=42, res=(1500, 1000)),
    'foot': dict(loc=(-1.45, -1.05, 0.80), look=(-0.72, 0, 0.12), lens=42, res=(1500, 1000)),
}
