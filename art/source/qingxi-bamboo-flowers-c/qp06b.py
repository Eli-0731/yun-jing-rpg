"""QP06b training posts (C, 12/04 pack, second batch): the five posts of the training ground and the cameras that look at them.

A  the post of the three-view drawing: straight, beaten in at chest height, rope above and below
B  tall and slim, leaning a little, silver grey; beaten at chest height and again lower down where the kicks land
C  short and thick, the oldest: one side of its top has split away, moss, the lowest turn of rope has slipped
D  knotty and twisted, worn by left and right fists; the upper rope is crossed over in front
E  put in lately: pale wood with bark still on it, hardly dented, clean rope, fresh earth
"""
from math import pi
import qp_post as K
import qp_post_mats as MT

R_ = 0.0145


def crack(a, z0, z1=None, w=0.0040, d=0.030, inn=0.45, fade=0.22):
    return dict(a=a, z0=z0, z1=z1, w=w, d=d, inn=inn, fade=fade)


SPECS = {
    'A': dict(
        name='QP06b_Post_A', zh='練功木樁（直樁）', seed=3, H=1.90, R=0.150, taper=0.05, oval=0.020, lean=(0.004, 0.0), bend=(0.004, 0.003), sawn=(0.03, -0.04), dome=0.010,
        hollows=[dict(a=0.02, z=1.06, ha=1.22, hz=0.385, d=0.048, fray=190)],
        knots=[(1.75, 0.80, 0.030, 0.010), (-2.62, 1.30, 0.026, 0.009), (2.75, 0.93, 0.032, 0.011)],
        cracks=[crack(pi - 0.12, 0.05, None, 0.0052, 0.062, 0.16), crack(-0.16, 1.47, None, 0.0036, 0.036, 0.52), crack(0.34, 1.40, None, 0.0042, 0.044, 0.30), crack(-0.75, 0.16, 0.86, 0.0024, 0.018),
                crack(1.38, 0.30, None, 0.0040, 0.040, 0.42), crack(0.52, 0.0, 0.74, 0.0030, 0.024), crack(-1.42, 0.34, None, 0.0034, 0.034, 0.55), crack(2.18, 0.62, 1.52, 0.0026, 0.020), crack(-2.10, 0.0, 1.12, 0.0034, 0.026),
                crack(-2.62, 0.95, None, 0.0030, 0.026, 0.62), crack(0.92, 0.95, 1.74, 0.0022, 0.016)],
        bands=[dict(z=1.555, turns=5, r=R_, a=2.35), dict(z=0.385, turns=6, r=R_, a=-2.2)],
        earth=dict(r=0.285, h=0.042),
        stones=[(-0.72, 0.265, 0.150, 0.105, 0.125, 20, 4, 0.55), (-1.42, 0.315, 0.170, 0.120, 0.130, 75, 9, 0.35), (0.62, 0.285, 0.170, 0.110, 0.110, -25, 12, 0.60), (1.22, 0.330, 0.175, 0.125, 0.140, 60, 17, 0.45), (-0.12, 0.235, 0.075, 0.060, 0.055, 10, 23, 0.7), (2.55, 0.29, 0.140, 0.100, 0.100, 140, 31, 0.4), (-2.45, 0.27, 0.095, 0.075, 0.070, 200, 37, 0.65)],
        tufts=[(-1.05, 0.215, 26, 0.24, 0.031), (1.10, 0.215, 26, 0.29, 0.034), (1.75, 0.225, 16, 0.20, 0.031), (-2.0, 0.22, 16, 0.22, 0.034), (0.20, 0.215, 8, 0.10, 0.034), (2.9, 0.22, 14, 0.18, 0.043), (1.45, 0.42, 9, 0.11, 0.034)],
        wood=dict(), rope={}, soil={}, stone={}),
    'B': dict(
        name='QP06b_Post_B', zh='練功木樁（高細微斜）', seed=11, H=2.20, R=0.117, taper=0.12, oval=0.035, oval_a=1.1, lean=(0.026, 0.006), bend=(-0.016, 0.010), sawn=(0.16, -0.05), dome=0.004,
        hollows=[dict(a=0.10, z=1.36, ha=1.12, hz=0.235, d=0.027, fray=80), dict(a=-0.22, z=0.74, ha=1.00, hz=0.215, d=0.021, fray=62)],
        knots=[(0.62, 1.86, 0.022, 0.008), (-1.35, 1.05, 0.026, 0.010), (2.4, 0.60, 0.024, 0.008)],
        cracks=[crack(-2.85, 0.45, None, 0.0044, 0.046, 0.20), crack(0.42, 1.55, None, 0.0040, 0.040, 0.12), crack(-0.52, 0.86, 1.38, 0.0022, 0.014), crack(-1.10, 0.0, None, 0.0036, 0.034, 0.48), crack(1.30, 0.10, 1.60, 0.0034, 0.026),
                crack(2.05, 1.05, None, 0.0032, 0.030, 0.50), crack(-1.95, 0.30, 1.70, 0.0026, 0.018), crack(0.75, 0.0, 0.66, 0.0026, 0.018)],
        bands=[dict(z=1.800, turns=3, r=0.0135, a=0.95, ends=(0.045, 0.10)), dict(z=0.235, turns=4, r=0.0135, a=-1.1, ends=(0.05, 0.07))],
        earth=dict(r=0.225, h=0.034),
        stones=[(0.35, 0.215, 0.130, 0.090, 0.095, 12, 41, 0.5), (1.05, 0.255, 0.105, 0.085, 0.080, 80, 43, 0.7), (-0.55, 0.230, 0.165, 0.105, 0.115, -20, 47, 0.35), (-2.3, 0.240, 0.135, 0.10, 0.09, 40, 53, 0.55)],
        tufts=[(-1.15, 0.175, 22, 0.20, 0.031), (0.85, 0.175, 16, 0.17, 0.031), (2.0, 0.18, 20, 0.24, 0.034), (-2.75, 0.18, 14, 0.16, 0.037)],
        wood=dict(base=(0.152, 0.110, 0.076), silver=0.85, climb=0.22, moss=0.6, polish=(0.150, 0.092, 0.053), raw=(0.285, 0.198, 0.125)), rope=dict(base=(0.262, 0.196, 0.122), dirt=1.15), soil={}, stone={}),
    'C': dict(
        name='QP06b_Post_C', zh='練功木樁（粗矮、頂裂掉一塊）', seed=23, H=1.52, R=0.172, taper=0.03, oval=0.030, oval_a=2.0, lean=(-0.010, 0.0), bend=(0.0, 0.004), sawn=(-0.05, 0.03), dome=0.014,
        hollows=[dict(a=-0.12, z=0.745, ha=1.20, hz=0.300, d=0.050, fray=160)],
        knots=[(1.95, 0.64, 0.036, 0.013), (-1.65, 1.02, 0.030, 0.010)],
        clefts=[dict(a=0.66, p=0.072, k=0.10, z=1.315, shards=46), dict(a=-2.35, p=0.128, k=0.16, z=1.42)],
        cracks=[crack(2.95, 0.05, None, 0.0065, 0.074, 0.10), crack(-0.30, 1.02, None, 0.0058, 0.060, 0.18), crack(-0.92, 0.0, None, 0.0046, 0.046, 0.40), crack(0.22, 0.0, 0.52, 0.0036, 0.028), crack(0.85, 0.05, 1.08, 0.0038, 0.032),
                crack(1.55, 0.20, None, 0.0052, 0.052, 0.30), crack(2.25, 0.0, 0.95, 0.0036, 0.028), crack(-1.60, 0.30, 1.22, 0.0034, 0.026), crack(-2.10, 0.0, None, 0.0044, 0.040, 0.45)],
        bands=[dict(z=1.120, turns=3, r=0.0150, a=1.25, ends=(0.05, 0.11), slack=0.045), dict(z=0.235, turns=4, r=0.0150, a=-0.95, ends=(0.05, 0.06))],
        earth=dict(r=0.330, h=0.050),
        stones=[(-0.50, 0.300, 0.190, 0.130, 0.130, 5, 61, 0.45), (0.10, 0.275, 0.110, 0.085, 0.075, 30, 67, 0.7), (0.72, 0.320, 0.210, 0.140, 0.150, -30, 71, 0.35), (1.55, 0.335, 0.150, 0.115, 0.110, 85, 73, 0.6), (-1.35, 0.330, 0.165, 0.120, 0.120, 70, 79, 0.5), (2.6, 0.32, 0.17, 0.12, 0.11, 150, 83, 0.4), (-2.3, 0.33, 0.125, 0.10, 0.085, 20, 89, 0.6), (-0.92, 0.41, 0.075, 0.06, 0.05, 20, 97, 0.7)],
        tufts=[(-0.05, 0.225, 16, 0.13, 0.051), (1.12, 0.235, 30, 0.27, 0.041), (-1.0, 0.235, 24, 0.22, 0.037), (-1.8, 0.24, 22, 0.25, 0.037), (2.1, 0.24, 24, 0.24, 0.041), (3.0, 0.24, 18, 0.17, 0.051), (0.42, 0.42, 12, 0.13, 0.037)],
        wood=dict(base=(0.128, 0.086, 0.056), silver=0.62, climb=0.52, moss=0.95, wet=0.68, top_moss=1.40, polish=(0.135, 0.076, 0.041), raw=(0.330, 0.208, 0.112)), rope=dict(base=(0.225, 0.165, 0.100), dirt=1.3, damp=0.45), soil=dict(moss=0.85), stone=dict(moss=0.9)),
    'D': dict(
        name='QP06b_Post_D', zh='練功木樁（多節、交叉綁繩）', seed=37, H=1.75, R=0.138, taper=0.07, oval=0.045, oval_a=0.2, twist=0.30, lean=(0.010, -0.004), bend=(0.014, 0.0), sawn=(-0.02, -0.07), dome=0.020, flutes=0.0042,
        hollows=[dict(a=-0.52, z=1.125, ha=0.78, hz=0.225, d=0.030, fray=80), dict(a=0.60, z=0.905, ha=0.80, hz=0.240, d=0.033, fray=84)],
        knots=[(-1.55, 0.70, 0.040, 0.020), (1.55, 1.28, 0.042, 0.022), (0.05, 0.50, 0.030, 0.013), (2.7, 1.02, 0.038, 0.018), (-2.5, 0.42, 0.030, 0.012)],
        cracks=[crack(2.90, 0.10, None, 0.0048, 0.052, 0.18), crack(0.12, 1.18, None, 0.0044, 0.044, 0.35), crack(-0.95, 0.0, 0.92, 0.0034, 0.024), crack(-1.30, 0.92, None, 0.0038, 0.036, 0.42), crack(0.95, 0.0, 0.70, 0.0030, 0.022),
                crack(1.62, 0.45, None, 0.0036, 0.032, 0.50), crack(2.25, 0.0, 1.00, 0.0032, 0.024), crack(-2.0, 0.25, None, 0.0036, 0.034, 0.44), crack(-0.35, 0.0, 0.66, 0.0026, 0.018)],
        bands=[dict(z=1.405, turns=4, r=0.0140, a=2.05, cross=True, ends=(0.0, 0.07)), dict(z=0.200, turns=5, r=0.0140, a=0.8, ends=(0.04, 0.05))],
        earth=dict(r=0.255, h=0.038),
        stones=[(0.02, 0.255, 0.185, 0.115, 0.110, 0, 101, 0.4), (0.85, 0.270, 0.120, 0.095, 0.085, 50, 103, 0.65), (-0.85, 0.285, 0.145, 0.105, 0.120, -45, 107, 0.5), (-1.62, 0.280, 0.100, 0.080, 0.070, 90, 109, 0.7), (2.05, 0.285, 0.155, 0.115, 0.105, 120, 113, 0.45)],
        tufts=[(-0.48, 0.195, 18, 0.17, 0.034), (1.35, 0.20, 24, 0.25, 0.037), (-1.25, 0.20, 18, 0.20, 0.034), (2.65, 0.20, 22, 0.21, 0.037), (-2.4, 0.20, 16, 0.18, 0.037)],
        wood=dict(base=(0.165, 0.104, 0.060), silver=0.42, climb=0.30, moss=0.75, polish=(0.165, 0.086, 0.040)), rope=dict(base=(0.318, 0.212, 0.108)), soil={}, stone={}),
    'E': dict(
        name='QP06b_Post_E', zh='練功木樁（新換、留樹皮）', seed=53, H=2.05, R=0.158, taper=0.08, oval=0.025, oval_a=0.9, lean=(0.0, 0.004), bend=(-0.006, 0.0), sawn=(0.02, 0.02), dome=0.002, bark_t=0.009,
        hollows=[dict(a=0.0, z=1.20, ha=0.92, hz=0.270, d=0.013, fray=80)],
        knots=[(-1.05, 1.52, 0.030, 0.009), (2.15, 1.35, 0.032, 0.010), (1.05, 0.76, 0.028, 0.009)],
        bark=[dict(a=pi, z=0.95, ha=1.75, hz=0.88), dict(a=-0.9, z=0.32, ha=1.5, hz=0.36), dict(a=1.0, z=0.24, ha=1.4, hz=0.34), dict(a=1.75, z=1.72, ha=0.8, hz=0.20), dict(a=-1.6, z=1.05, ha=0.55, hz=0.35)],
        cracks=[crack(-2.95, 0.80, None, 0.0032, 0.034, 0.35), crack(0.30, 1.52, None, 0.0030, 0.030, 0.25), crack(-0.62, 1.30, None, 0.0022, 0.020, 0.55), crack(1.15, 0.85, None, 0.0026, 0.024, 0.45), crack(1.95, 1.60, None, 0.0024, 0.022, 0.50),
                crack(-1.45, 0.55, 1.45, 0.0022, 0.016), crack(-2.2, 1.45, None, 0.0026, 0.024, 0.40), crack(0.0, 0.62, 1.02, 0.0020, 0.012)],
        bands=[dict(z=1.640, turns=6, r=0.0150, a=-0.80, ends=(0.05, 0.12), hairs=70), dict(z=0.520, turns=3, r=0.0150, a=1.30, ends=(0.05, 0.07))],
        earth=dict(r=0.360, h=0.072),
        stones=[(-0.35, 0.330, 0.155, 0.110, 0.115, 15, 127, 0.55), (0.58, 0.345, 0.125, 0.095, 0.080, -40, 131, 0.7), (1.70, 0.350, 0.180, 0.130, 0.130, 95, 137, 0.4), (-1.75, 0.345, 0.130, 0.10, 0.10, 60, 139, 0.6)],
        tufts=[(-1.1, 0.40, 10, 0.12, 0.034), (2.4, 0.36, 12, 0.15, 0.051), (0.95, 0.46, 8, 0.10, 0.034)],
        wood=dict(base=(0.262, 0.182, 0.108), silver=0.22, climb=0.16, moss=0.30, wet=0.45, polish=(0.225, 0.142, 0.078), raw=(0.500, 0.340, 0.190), fresh=1.0), rope=dict(base=(0.400, 0.290, 0.158), dirt=0.55), soil=dict(base=(0.200, 0.130, 0.074), moss=0.15), stone=dict(moss=0.35)),
}


def build(which):
    s = SPECS[which]
    K.Buf.grids, K.Buf.count = {}, 0
    n = s['name']
    a0 = max((c['a'] for c in s['cracks']), key=lambda a: abs(K.wrap(a)))           # where the skin's seam lies (K.trunk)
    tw, R = s.get('twist', 0.0), s['R']
    kn = [(z + s['seed'] * 0.37, (a0 + (a - a0) % (2 * pi) - tw * z) * R, size) for a, z, size, _ in s.get('knots', ())]
    wood, L = K.trunk('Trunk', MT.log(f'{n}_log', knots=kn, turn=s['seed'] * 1.9, **s['wood']), s)
    raw = s['wood'].get('raw', (0.345, 0.222, 0.128))
    objs = [wood, K.splinters('Fray', MT.fray(f'{n}_fray', raw), L, s)]
    objs.append(K.shards('Shards', wood.data.materials[0], L, s))
    for i, q in enumerate(s['bands']):
        objs.append(K.band(f'Rope{i}', MT.rope(f'{n}_rope{i}', r=q['r'], **s['rope']), L, q, s['seed'] * 3 + i))
    objs = [o for o in objs if o]
    K.weed(objs)
    objs.append(K.stones('Stones', MT.stone(f'{n}_stone', **s['stone']), s['stones']))
    soil = MT.soil(f'{n}_soil', **s['soil'])
    objs += [K.earth('Earth', soil, L, s), K.clods('Clods', soil, L, s)]
    blades = K.grass('Blades', MT.blade(f'{n}_blade'), L, s['tufts'], s['seed'] + 5)
    return dict(asset=n, zh=s['zh'], spec=s, log=L, main=objs, grass=[blades], grids=dict(K.Buf.grids))
