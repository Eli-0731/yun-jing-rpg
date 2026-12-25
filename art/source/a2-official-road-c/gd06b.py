"""GD06b old road paving, only a few slabs left, 2 x 3 m (C, 12/21 A2 pack). Outlines traced off slabs-b-cand-1, laid a little wider apart; see gd06.py."""
import random
from math import cos, sin, radians
import gd06 as R

S = 330.0
OX, OY = 268.0, 505.0
K, DX, DY = 0.940, -0.020, 0.026                 # the lot drawn in to fit 2 x 3 m
fit = lambda q: [(x * K + DX, y * K + DY) for x, y in q]


def put(poly, dx, dy, deg=0.0, k=1.0):
    """One traced slab, moved, turned and scaled about its own middle."""
    q = R.from_picture(poly, OX, OY, S)
    cx, cy = sum(p[0] for p in q) / len(q), sum(p[1] for p in q) / len(q)
    c, s = cos(radians(deg)), sin(radians(deg))
    return fit([(cx + dx + k * ((x - cx) * c - (y - cy) * s), cy + dy + k * ((x - cx) * s + (y - cy) * c)) for x, y in q])


TOP = put([(163, 172), (178, 92), (236, 40), (300, 22), (391, 35), (414, 66), (398, 150), (300, 166), (186, 183)], 0.24, -0.02)
SPLIT = put([(124, 311), (130, 250), (200, 188), (262, 185), (345, 222), (391, 266), (393, 322), (368, 368), (262, 356), (180, 340)], 0.06, 0.01, 4)
LEAN = put([(266, 521), (281, 474), (400, 397), (452, 405), (471, 460), (456, 491), (345, 591), (310, 582)], 0.28, 0.02)
WIDE = put([(61, 741), (76, 640), (96, 617), (290, 612), (321, 641), (331, 711), (300, 751), (110, 803), (70, 781)], -0.22, 0.00)
SUNK = put([(299, 771), (320, 740), (380, 714), (431, 717), (481, 750), (491, 781), (440, 816), (330, 806)], 0.20, -0.02, 0, 1.08)
FOOT = put([(97, 921), (110, 850), (180, 799), (250, 794), (391, 835), (419, 871), (406, 961), (370, 986), (130, 971), (100, 946)], -0.04, -0.03)
STRAY = fit([(-0.70, 0.36), (-0.52, 0.42), (-0.42, 0.34), (-0.46, 0.18), (-0.62, 0.14), (-0.74, 0.22)])


def slabs():
    r = R.round_off
    L = [R.Slab(r(TOP), 201, z=0.038, tilt=(-.02, .03), moss=.60),
         R.Slab(r(LEAN), 203, z=0.028, tilt=(.055, .03), moss=.45),
         R.Slab(r(WIDE), 204, z=0.040, tilt=(.0, -.02), moss=.55),
         R.Slab(r(SUNK), 205, z=0.009, tilt=(-.03, .150), moss=.60),
         R.Slab(r(FOOT), 206, z=0.043, tilt=(.012, .0), moss=.50),
         R.Slab(r(R.ccw(STRAY), 0.03), 207, z=0.013, tilt=(.05, .02), moss=.70)]
    cx = sum(p[0] for p in SPLIT) / len(SPLIT); cy = sum(p[1] for p in SPLIT) / len(SPLIT)
    return L + R.cracked(SPLIT, 21, [(cx + 0.05, cy, 68)], gap=0.015, z=0.034, sink=0.012, tip=0.055, moss=.50)


def build():
    M = R.mats()
    L = slabs()
    wash = lambda x, y: 0.036 * max(0.0, 1 - ((x - 0.56) ** 2 + ((y + 0.91) * 1.6) ** 2) ** 0.5 / 0.49) + 0.012 * max(0.0, 1 - ((x + 0.61) ** 2 + (y - 0.27) ** 2) ** 0.5 / 0.20) + 0.008 * max(0.0, R.nz(x, y, 1.9, 44.0))
    soil = R.Soil(L, seed=8, fringe=(0.080, 0.070), lift=wash)
    stone = R.lay(L, 'Slabs', M['stone'])
    earth = R.settle(soil.mesh('Soil', M['soil']), [stone])
    rng = random.Random(31)
    grow = lambda x, y: 0.12 + 2.2 * max(0.0, R.nz(x, y, 2.1, 27.0))
    peb = R.pebbles('Pebbles', M['stone'], soil.spots(110, rng, 0.008, 0.026, R.swept), 14)
    at = soil.spots(52, rng, 0.010, 0.042, grow)
    g = R.grown(lambda s: R.tufts('Grass', M['blade'], at, s, (0.065, 0.115), (13, 20)), 18, [stone, peb, earth])
    wt = soil.spots(40, rng, 0.012, 0.046, grow)
    w = R.grown(lambda s: R.weeds('Weeds', M['leaf'], wt, s), 19, [stone, peb, earth], [g])
    return dict(asset='GD06b_Paving_Remains', name_zh='舊石板路面（只剩幾塊）', groups={'Stone': [stone], 'Soil': [earth, peb]}, detail={'Grass': [g, w]}, detail_group={'Grass': 'Soil'}, blades=('Grass',),
                sharpen={'Stone': 0.8, 'Soil': 0.6}, sharpen_normal={'Stone': 0.35, 'Soil': 0.10}, ao_floor={'Stone': 0.35, 'Soil': 0.40}, ao_distance=0.10, ao_ground=-0.05, info=R.pack_info(L, 0.15),
                boxes=[((s.A[:, 0].min() + .05, s.A[:, 1].min() + .05, R.DEEP), (s.A[:, 0].max() - .05, s.A[:, 1].max() - .05, max(0.008, s.z - 0.006))) for s in L],
                origin='拼塊中心，z=0 是路面；石板往下埋 0.10 m', note='縫裡的土和草另成一個材質（Soil），土色要和路面一致時換這一個；沒有土的地方直接露出路面',
                reference='art/references/GD06/slabs-b-cand-1.png; docs/execution/2026-12-21 S1, S2, V2')


VIEWS = dict(R.ROAD_VIEWS, joint=dict(loc=(0.32, -1.62, 0.62), look=(0.30, -0.88, 0.01), lens=42, res=(1500, 1000)), edge=dict(loc=(1.05, 0.10, 0.50), look=(0.10, 0.66, 0.0), lens=42, res=(1500, 1000)))
VIEW_GROUND = R.view_ground
