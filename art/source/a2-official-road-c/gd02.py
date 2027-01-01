"""GD02 signpost at the fork (C, 12/21 A2 pack, item ①).

One old squared post, two arrow boards let into its front: the upper one, carved with flowing water, points right, the lower one, carved
with three peaks, points left. No writing. Field stones wedge the foot. Reference: art/references/GD02 (three-view 2) and concept picture S1.
"""
from math import sin, cos, pi, exp
import random
from mathutils import Vector, noise
import gd_mats as G
import gd_parts as P

V = Vector
PW, PD, H = 0.152, 0.138, 2.60
FACE = -PD / 2                                 # the post's front
LET, TH = 0.013, 0.034                         # how deep the boards sit in the post, their thickness


def arrow(x0, x1, h, tip, crack, flip):
    """Board outline, counter-clockwise, grain along x: sawn end at x0, point at x1; cracks run in from the sawn end [(z, length, width)]."""
    z = h / 2
    pts = [(x0 + 0.004, -z), (x1 - tip, -z + 0.002), (x1, 0.004), (x1 - tip + 0.006, z), (x0, z - 0.003)]
    for cz, ln, w in sorted(crack, reverse=True):
        pts += [(x0 + 0.001, cz + w / 2), (x0 + ln * 0.55, cz + w * 0.32 + 0.003), (x0 + ln, cz + 0.004), (x0 + ln * 0.5, cz - w * 0.22 + 0.002), (x0 + 0.002, cz - w / 2)]
    if flip:
        pts = [(-x, y) for x, y in pts][::-1]
    return [V(p) for p in pts]


def border(x0, x1, h, tip, d, flip):
    """The carved line that follows the board's edge."""
    z = h / 2 - d
    pts = [(x0, -z), (x1 - tip - d * 0.35, -z), (x1 - d * 1.35, 0.004), (x1 - tip - d * 0.35, z), (x0, z)]
    return [(-x, y) for x, y in pts][::-1] if flip else pts


def waves():
    """Three lines of water, the middle one longest."""
    out = []
    for k, (a, c, z) in enumerate(((0.190, 0.450, 0.040), (0.160, 0.485, 0.002), (0.190, 0.450, -0.036))):
        out.append(dict(line=[(x, z + 0.0145 * sin((x - 0.16) * 2 * pi / 0.165 + 0.2 * k)) for x in [a + (c - a) * i / 26 for i in range(27)]], w=0.0115))
    return out


def peaks():
    """Three peaks: the middle one in front, the outer two run out behind it, a short fold on each."""
    big = [(-0.402, -0.046), (-0.372, -0.012), (-0.352, 0.012), (-0.325, 0.045), (-0.300, 0.016), (-0.282, -0.004), (-0.250, -0.046)]
    left = [(-0.472, -0.046), (-0.440, -0.008), (-0.418, 0.013), (-0.398, -0.006), (-0.389, -0.018)]
    right = [(-0.268, -0.006), (-0.244, 0.018), (-0.222, -0.006), (-0.190, -0.046)]
    k = lambda q: [(-0.322 + (x + 0.331) * 1.16, z * 1.22 + 0.001) for x, z in q]
    big, left, right = k(big), k(left), k(right)
    return [dict(line=big, w=0.0115), dict(line=left, w=0.0105), dict(line=right, w=0.0105),
            dict(line=k([(-0.325, 0.022), (-0.333, 0.004), (-0.322, -0.016)]), w=0.0075), dict(line=k([(-0.418, -0.006), (-0.425, -0.026)]), w=0.0065), dict(line=k([(-0.243, -0.002), (-0.250, -0.024)]), w=0.0065)]


def build():
    M = dict(post=G.timber('GD_PostOpen', base=(0.235, 0.155, 0.092), foot=0.0, open_air=True, weather=0.36, top_moss=0.75, old=1.0, climb=0.80),
             board=G.timber('GD_BoardOpen', base=(0.285, 0.192, 0.116), open_air=True, weather=0.34, top_moss=0.8, carved=True, checks=0.7, old=0.35),
             peg=G.timber('GD_PegOpen', base=(0.175, 0.118, 0.074), open_air=True, weather=0.4),
             stone=G.granite('GD_FieldStone', cols=((0.098, 0.078, 0.054), (0.270, 0.215, 0.150)), moss=0.9, foot_moss=0.75, dressed=False), earth=G.joint_earth('GD_Trodden'), blade=G.blade('GD_Blade'))
    out = []
    # the post: hewn, a little twisted and bent; its head cut to a slope that sheds rain
    line = [(0.010, 0.0, 0.0), (0.002, 0.004, 0.45), (-0.009, 0.002, 0.95), (-0.006, -0.002, 1.45), (0.0, 0.0, 1.90), (0.0, 0.0, H - 0.05)]
    post = P.timber('Post', M['post'], line, PW, PD, ch=0.017, seg=0.085, seed=61, tv=0.5, up=V((0, 1, 0)), rough=0.011, corner=3, taper=lambda t: 1.12 - 0.12 * min(1.0, t / 0.6) + 0.030 * noise.noise(V((t * 9.0, 2.2, 0.4))))

    def bent(q):
        a = 0.075 * (1 - q.z / 1.7) if q.z < 1.7 else 0.0                       # grown with a twist, true where the boards sit
        q = V((q.x * cos(a) - q.y * sin(a), q.x * sin(a) + q.y * cos(a), q.z))
        if q.z > H - 0.12:
            q.z += (q.x * 0.36 + q.y * 0.10) * (q.z - (H - 0.12)) / 0.07
        q.z = max(0.0, q.z)
        return q
    P.shift(post, bent)
    out.append(P.split_uv(post, (0.70, 1.40, 2.05)))
    # the two boards
    for k, (zc, x0, x1, h, tilt, flip, crack, tv) in enumerate(((2.265, -0.098, 0.600, 0.198, -0.016, False, [(0.038, 0.075, 0.007)], 0.62), (1.985, -0.104, 0.600, 0.194, 0.020, True, [(0.022, 0.110, 0.008), (-0.052, 0.055, 0.006)], 0.42))):
        def place(x, d, z, zc=zc, tilt=tilt, k=k):
            y = FACE + LET - TH + d
            return V((x * cos(tilt) - z * sin(tilt), y + (0.010 * (abs(x) - 0.1) if k else -0.006 * (abs(x) - 0.1)), zc + x * sin(tilt) + z * cos(tilt)))
        st = [dict(line=border(0.128, x1, h, 0.105, 0.020, flip), w=0.0075, closed=True)] + (peaks() if flip else waves())
        out.append(P.plank(f'Board{k}', M['board'], arrow(x0, x1, h, 0.105, crack, flip), TH, place, seed=71 + k, tv=tv, strokes=st, depth=0.0055,
                           end_grain=lambda p, n, flip=flip: (p.x > 0.06 if flip else p.x < -0.06) and abs(n.x) > 0.6))
        for j, (px, pz) in enumerate(((-0.030, 0.055), (0.026, -0.050)) if not k else ((0.034, 0.052), (-0.022, -0.054))):   # pegs through board and post
            p = place(px, 0, pz)
            out.append(P.timber(f'Peg{k}{j}', M['peg'], [(p.x, p.y - 0.011, p.z), (p.x, p.y + 0.02, p.z), (p.x, PD / 2 + 0.013, p.z)], 0.024, 0.024, ch=0.012, round_=10, seg=0.07, seed=80 + 2 * k + j, tv=0.35 + 0.3 * j, rough=0.0015))
    # the foot: stones wedged round it, earth between them
    rng = random.Random(12)
    sp = []
    ring = [(-0.128, -0.098, .150, .115, .150, 40), (0.012, -0.142, .165, .105, .135, 4), (0.140, -0.082, .135, .110, .165, -50), (0.158, 0.052, .125, .105, .120, 70),
            (0.050, 0.140, .160, .100, .150, -8), (-0.092, 0.128, .130, .105, .125, 25), (-0.168, 0.022, .140, .110, .130, 82), (0.215, -0.012, .080, .070, .070, 15), (-0.082, -0.178, .075, .065, .060, 30)]
    for i, (x, y, a, c, h, deg) in enumerate(ring):
        sp.append((x, y, h * 0.26, a, c, h, deg, 500 + i * 7, rng.uniform(.15, .85)))
    out.append(P.field_stones('FootStones', M['stone'], sp))
    out.append(P.mound('FootEarth', M['earth'], 0.0, 0.0, 0.205, 0.040, 3, ry=0.180))
    pl = []
    for i in range(26):
        a = rng.uniform(0, 2 * pi)
        r = rng.uniform(0.78, 1.05)
        pl.append((0.235 * r * cos(a), 0.200 * r * sin(a), 0.004, rng.randint(5, 9), rng.uniform(0.05, 0.13), 0.012, (0.5 * cos(a), 0.5 * sin(a))))
    g = P.grass('Grass', M['blade'], pl)
    return dict(asset='GD02_ForkSignpost', name_zh='岔路路牌', groups={'Main': out}, detail={'Grass': [g]}, detail_group={'Grass': 'Main'}, blades=('Grass',),
                sharpen={'Main': 0.5}, ao_floor={'Main': 0.30}, ao_distance=0.35,
                boxes=[((-0.085, -0.085, 0), (0.085, 0.085, H)), ((-0.21, -0.18, 0), (0.21, 0.18, 0.10))],
                origin='柱腳中心，z=0 貼地；正面 -Y', note='上牌刻水波、指右（+X），下牌刻山形、指左（-X）；沒有文字',
                reference='art/references/GD02/sign-three-view-cand-2.png; docs/execution/2026-12-21 S1')


VIEWS = {
    'front': dict(loc=(0, -7.0, 1.3), look=(0, 0, 1.3), lens=80, res=(1000, 1200)),
    'side': dict(sun=52, loc=(7.0, 0, 1.3), look=(0, 0, 1.3), lens=80, res=(1000, 1200)),
    'back': dict(sun=142, loc=(0, 7.0, 1.3), look=(0, 0, 1.3), lens=80, res=(1000, 1200)),
    'road': dict(loc=(-1.9, -3.4, 1.62), look=(0.02, 0, 1.35), lens=38, res=(1000, 1200)),
    'boards': dict(loc=(-0.55, -1.75, 1.72), look=(0.0, 0, 2.12), lens=48, res=(1500, 1000)),
    'carving': dict(loc=(0.55, -0.95, 1.95), look=(0.28, -0.08, 2.20), lens=55, res=(1500, 1000)),
    'foot': dict(loc=(-0.75, -1.05, 0.85), look=(0, 0, 0.13), lens=45, res=(1500, 1000)),
    'S1': dict(warm=True, loc=(-1.0, -9.0, 1.6), look=(0.0, 0, 1.35), lens=70, res=(1200, 1000)),
}
