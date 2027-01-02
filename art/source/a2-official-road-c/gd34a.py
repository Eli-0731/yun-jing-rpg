"""GD34a roadside lamp post, straight (C, 12/21 A2 pack): a squared post, a squared arm through it, one curved brace, a forged hook.

The lantern is not part of it: LF02a (red paper lantern, 0.32 across, 0.51 long, origin at its loop) hangs at Socket_Lantern.
Reference: art/references/GD34 (lamp-a three-view 3) and concept picture S1.
"""
from math import sin, cos, pi, exp
import random
from mathutils import Vector, noise
import gd_mats as G
import gd_parts as P

V = Vector
H, PW = 3.0, 0.138
ZA = 2.735                                      # middle of the arm
XH = -0.470                                     # where the hook hangs


def mats():
    return dict(post=G.timber('GD_LampPost', base=(0.235, 0.155, 0.092), foot=0.0, open_air=True, weather=0.36, top_moss=0.75, old=1.0, climb=0.80),
                arm=G.timber('GD_LampArm', base=(0.255, 0.170, 0.102), open_air=True, weather=0.34, top_moss=0.7, old=0.6), iron=G.iron('GD_Iron'), hemp=G.hemp('GD_Hemp', base=(0.330, 0.250, 0.150)),
                stone=G.granite('GD_FieldStone', cols=((0.098, 0.078, 0.054), (0.270, 0.215, 0.150)), moss=0.9, foot_moss=0.75, dressed=False), earth=G.joint_earth('GD_Trodden'), blade=G.blade('GD_Blade'))


def tufts(rng, rx, ry, n, h=(0.05, 0.12)):
    out = []
    for _ in range(n):
        a, r = rng.uniform(0, 2 * pi), rng.uniform(0.80, 1.05)
        out.append((rx * r * cos(a), ry * r * sin(a), 0.004, rng.randint(5, 9), rng.uniform(*h), 0.012, (0.5 * cos(a), 0.5 * sin(a))))
    return out


def build():
    M = mats()
    out = []
    line = [(0.0, 0.0, 0.0), (0.004, 0.003, 0.8), (-0.003, 0.0, 1.7), (0.0, 0.0, 2.5), (0.0, 0.0, H - 0.055), (0.0, 0.0, H - 0.040), (0.0, 0.0, H - 0.012), (0.0, 0.0, H)]
    post = P.timber('Post', M['post'], line, PW, PW, ch=0.016, seg=0.10, seed=131, tv=0.5, up=V((0, 1, 0)), rough=0.0085, corner=3,
                    taper=lambda t: (1.10 - 0.12 * min(1.0, t / 0.8)) * (0.985 if t > 0.985 else 1.0) * (0.86 if t > 0.994 else 1.0) * (0.85 if t > 0.999 else 1.0) + 0.018 * noise.noise(V((t * 9.0, 5.2, 0.4))))
    P.shift(post, lambda q: V((q.x, q.y, max(0.0, q.z + (0.006 * noise.noise(V((q.x * 30, q.y * 30, 1))) if q.z > H - 0.03 else 0)))))
    out.append(P.split_uv(post, (0.78, 1.55, 2.30)))
    # the arm goes right through the post, a peg from front to back holds it
    arm = P.timber('Arm', M['arm'], [(-0.605, 0.0, ZA + 0.004), (-0.30, 0.0, ZA - 0.002), (0.0, 0.0, ZA), (0.165, 0.0, ZA + 0.001)], 0.064, 0.072, ch=0.009, seg=0.07, seed=132, tv=0.62, rough=0.0055, corner=2)
    out.append(arm)
    out.append(P.timber('ArmPeg', M['arm'], [(0.004, -PW / 2 - 0.016, ZA + 0.004), (0.004, 0.0, ZA + 0.004), (0.004, PW / 2 + 0.014, ZA + 0.004)], 0.030, 0.030, ch=0.015, round_=10, seg=0.08, seed=133, tv=0.3, rough=0.002))
    # the brace: grown crooked, let into the post and the arm's underside
    curve = P.smooth_line([(-0.052, 0, 2.385), (-0.090, 0, 2.490), (-0.160, 0, 2.600), (-0.262, 0, 2.678), (-0.345, 0, 2.712)], 4)
    out.append(P.timber('Brace', M['arm'], curve, 0.040, 0.046, ch=0.010, seg=0.05, seed=134, tv=0.42, up=V((0, 1, 0)), rough=0.005, corner=2))
    # iron: a staple through the arm, a ring, the hook
    b = P.Buf()
    zu = ZA - 0.036
    P.tube(b, P.smooth_line([(XH - 0.011, 0, zu + 0.006), (XH - 0.0115, 0, zu - 0.010), (XH - 0.006, 0, zu - 0.021), (XH + 0.006, 0, zu - 0.021), (XH + 0.0115, 0, zu - 0.010), (XH + 0.011, 0, zu + 0.006)], 3), 0.0036, 8, 0.5)
    P.ring_eye(b, (XH, 0, zu - 0.031), 0.0155, 0.0032, 'x')
    lamp = P.hook(b, (XH, 0, zu - 0.0466 - 0.0032), h=0.098, r=0.0046, seed=4)
    P.nail(b, (XH - 0.010, 0.0, ZA + 0.0375), (0, 0, 1), 0.007, 0.003, 7)
    P.nail(b, (XH + 0.012, 0.002, ZA + 0.0375), (0, 0, 1), 0.007, 0.003, 8)
    out.append(P.outward(b.obj('Hook', M['iron'], 45)))
    rng = random.Random(21)
    ring = [(-0.118, -0.070, .135, .105, .130, 55), (0.020, -0.130, .150, .100, .115, -5), (0.128, -0.040, .110, .130, .135, 12), (0.070, 0.122, .150, .095, .125, -18), (-0.095, 0.105, .120, .100, .105, 30), (-0.178, 0.026, .075, .070, .060, 0)]
    out.append(P.field_stones('FootStones', M['stone'], [(x, y, h * 0.24, a, c, h, deg, 700 + 11 * i, rng.uniform(.15, .85)) for i, (x, y, a, c, h, deg) in enumerate(ring)]))
    out.append(P.mound('FootEarth', M['earth'], 0.0, 0.0, 0.180, 0.036, 5, ry=0.165))
    g = P.grass('Grass', M['blade'], tufts(rng, 0.185, 0.170, 20))
    return dict(asset='GD34a_LampPost_Straight', name_zh='路燈柱（直）', groups={'Main': out}, detail={'Grass': [g]}, detail_group={'Grass': 'Main'}, blades=('Grass',),
                sharpen={'Main': 0.5}, ao_floor={'Main': 0.30}, ao_distance=0.35, sockets={'Socket_Lantern': tuple(lamp)}, info=dict(sockets={'Socket_Lantern': [round(c, 4) for c in lamp]}),
                boxes=[((-0.085, -0.085, 0), (0.085, 0.085, H)), ((-0.17, -0.16, 0), (0.17, 0.16, 0.08))],
                origin='柱腳中心，z=0 貼地；正面 -Y，橫木伸向 -X', note='燈籠不含在內：把 LF02a 紅紙燈籠的原點放在 Socket_Lantern',
                reference='art/references/GD34/lamp-a-three-view-cand-3.png; docs/execution/2026-12-21 S1')


STANDIN = ('LF02a_Lantern_Red_v003.glb', (XH, 0.0, 2.555))
VIEWS = {
    'front': dict(loc=(0, -8.0, 1.5), look=(-0.1, 0, 1.5), lens=80, res=(1000, 1200)),
    'side': dict(sun=52, loc=(8.0, 0, 1.5), look=(0, 0, 1.5), lens=80, res=(1000, 1200)),
    'back': dict(sun=142, loc=(0, 8.0, 1.5), look=(-0.1, 0, 1.5), lens=80, res=(1000, 1200)),
    'road': dict(loc=(-2.0, -3.7, 1.62), look=(-0.15, 0, 1.55), lens=35, res=(1000, 1200)),
    'arm': dict(loc=(-0.95, -1.55, 2.15), look=(-0.20, 0, 2.66), lens=45, res=(1500, 1000)),
    'hook': dict(loc=(-0.72, -0.62, 2.42), look=(XH, 0, 2.63), lens=60, res=(1500, 1000)),
    'foot': dict(loc=(-0.75, -1.05, 0.85), look=(0, 0, 0.13), lens=45, res=(1500, 1000)),
    'S1': dict(warm=True, loc=(0.6, -8.0, 1.6), look=(-0.15, 0, 1.6), lens=70, res=(1200, 1200)),
}
