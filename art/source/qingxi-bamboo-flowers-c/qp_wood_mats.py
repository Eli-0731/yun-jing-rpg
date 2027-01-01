"""Materials for the 12/04 wood batch: sawn ends, split faces, bark, old boards, peeled poles.

Scans (ambientCG CC0, qp_scan.py): TreeEnd002 (sawn end), Wood059 (split wood), Wood062 (old grey boards), Bark012 (bark),
Rope001 (hemp, by qp_bamboo.rope_mat). A scan gives the small and middle scale; its brightness is put through a ramp of
old, daylight wood colours so nothing comes out orange. On top, by position: grey where rain and sun reach, dark damp at
the ground, dirt in cracks, moss on the low wet parts.
"""
import math

import bpy
from qp_bamboo import new_mat, attr, uvmap, mth, mix, ramp, fac_ramp, vec_scale, nz, bump, huesat
import qp_scan as S
from qp_wood import PITH


def lum(N, L, col):
    n = N.new('ShaderNodeRGBToBW'); L.new(col, n.inputs['Color'])
    return n.outputs['Val']


def sep(N, L, vec):
    n = N.new('ShaderNodeSeparateXYZ'); L.new(vec, n.inputs['Vector'])
    return n.outputs


def comb(N, L, x, y, z=0.0):
    n = N.new('ShaderNodeCombineXYZ')
    for s, v in zip(n.inputs, (x, y, z)):
        if isinstance(v, (int, float)):
            s.default_value = v
        else:
            L.new(v, s)
    return n.outputs['Vector']


def obj(N):
    return N.new('ShaderNodeTexCoord').outputs['Object']


def up(N, L):
    return sep(N, L, N.new('ShaderNodeNewGeometry').outputs['Normal'])['Z']


def grade(N, L, c, lo, hi):
    """Multiply by a tint running lo -> hi with the piece's own tone (every piece its own depth and warmth)."""
    return mix(N, L, 1.0, c, ramp(N, L, attr(N, 'tone'), [(0.0, lo), (0.5, tuple((a + b) / 2 * k for a, b, k in zip(lo, hi, (1.03, 1.0, 0.96)))), (1.0, hi)]), 'MULTIPLY')


def species(N, L, c):
    """Firewood is cut from whatever stood there: red-brown, honey, pale and dark grey-brown pieces lie side by side.
    One tint per piece, the same on its ends and its split faces."""
    k = mth(N, L, 'FRACT', mth(N, L, 'MULTIPLY', attr(N, 'tone'), 13.7))
    return mix(N, L, 1.0, c, ramp(N, L, k, [(0.00, (0.60, 0.50, 0.41)), (0.18, (0.92, 0.79, 0.66)), (0.38, (1.12, 1.00, 0.83)), (0.58, (1.22, 1.17, 1.05)),
                                         (0.78, (0.92, 0.80, 0.66)), (1.00, (0.56, 0.52, 0.47))]), 'MULTIPLY')


def ground_damp(N, L, c, rough, reach_m=0.16, dark=(0.34, 0.31, 0.27), moss=0.0):
    """Splash and damp near the ground: darkest at z = 0, a ragged upper edge; a little moss inside it. reach_m 0: dry."""
    if not reach_m:
        return c, rough
    o = obj(N)
    z = sep(N, L, o)['Z']
    e = mth(N, L, 'ADD', z, mth(N, L, 'MULTIPLY', mth(N, L, 'SUBTRACT', nz(N, L, o, 9.0, 4.0), 0.5), 0.22))
    f = mth(N, L, 'SUBTRACT', 1.0, fac_ramp(N, L, e, 0.0, reach_m))
    c = mix(N, L, mth(N, L, 'MULTIPLY', f, 0.85), c, mix(N, L, 1.0, c, dark, 'MULTIPLY'))
    if moss:
        m = mth(N, L, 'MULTIPLY', f, fac_ramp(N, L, nz(N, L, o, 26.0, 6.0, 0.65), 0.50, 0.62))
        c = mix(N, L, mth(N, L, 'MULTIPLY', m, moss), c, (0.055, 0.066, 0.022))
    rough = mth(N, L, 'SUBTRACT', rough, mth(N, L, 'MULTIPLY', f, 0.10))
    return c, rough


def finish(L, B, c, rough, normal):
    L.new(c, B.inputs['Base Color'])
    if isinstance(rough, (int, float)):
        B.inputs['Roughness'].default_value = rough
    else:
        L.new(rough, B.inputs['Roughness'])
    L.new(normal, B.inputs['Normal'])


def end_mat(name='M_QP_WoodEnd', damp=0.20):
    """Sawn end: the scan's rings and saw marks, wider growth rings that survive a 2048 atlas, radial checks, grey bloom.
    damp (here and below): how high the damp of the ground reaches; small for what fell down only lately."""
    m, N, L, B = new_mat(name)
    tone, age, crk = attr(N, 'tone'), attr(N, 'age'), attr(N, 'crk')
    sc = S.pbr(N, L, 'TreeEnd002', uvmap(N, 'GrainUV'))
    y = lum(N, L, sc['Color'])
    base = ramp(N, L, y, [(0.05, (0.050, 0.036, 0.024)), (0.20, (0.150, 0.107, 0.069)), (0.32, (0.262, 0.194, 0.128)), (0.52, (0.385, 0.300, 0.208))])
    c = mix(N, L, 0.22, base, huesat(N, L, sc['Color'], sat=0.7, val=0.8))
    p = sep(N, L, uvmap(N, 'PithUV'))
    o = obj(N)
    rad = mth(N, L, 'SQRT', mth(N, L, 'ADD', mth(N, L, 'POWER', p['X'], 2.0), mth(N, L, 'POWER', p['Y'], 2.0)))
    wob = mth(N, L, 'MULTIPLY', mth(N, L, 'SUBTRACT', nz(N, L, o, 11.0, 3.0), 0.5), 0.030)
    rw = mth(N, L, 'ADD', rad, wob)
    # growth rings: 5-8 mm apart, unevenly spaced (noise along the radius), dark latewood line with a soft inner side
    var = mth(N, L, 'MULTIPLY', nz(N, L, comb(N, L, mth(N, L, 'MULTIPLY', rw, 38.0), mth(N, L, 'MULTIPLY', tone, 40.0)), 1.0, 2.0), 2.2)
    ph = mth(N, L, 'FRACT', mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', rw, 150.0), var))
    late = mth(N, L, 'MULTIPLY', fac_ramp(N, L, ph, 0.35, 0.86), mth(N, L, 'SUBTRACT', 1.0, fac_ramp(N, L, ph, 0.90, 1.0)))
    c = mix(N, L, mth(N, L, 'MULTIPLY', late, 0.62), c, mix(N, L, 1.0, c, (0.42, 0.35, 0.28), 'MULTIPLY'))
    # radial checks: thin dark lines, noise in the angle, almost constant along the radius
    ang = mth(N, L, 'ARCTAN2', p['Y'], p['X'])
    v = comb(N, L, mth(N, L, 'MULTIPLY', ang, 5.5), mth(N, L, 'MULTIPLY', rad, 7.0), mth(N, L, 'MULTIPLY', tone, 77.0))
    k = mth(N, L, 'ABSOLUTE', mth(N, L, 'SUBTRACT', nz(N, L, v, 1.6, 2.0, 0.5), 0.5))
    chk = mth(N, L, 'MULTIPLY', mth(N, L, 'SUBTRACT', 1.0, fac_ramp(N, L, k, 0.004, 0.020)), fac_ramp(N, L, rad, 0.012, 0.045))
    c = mix(N, L, mth(N, L, 'MULTIPLY', chk, 0.75), c, (0.045, 0.033, 0.024))
    # weather: grey bloom in blotches, more on old pieces; brown stain running in from the rim
    bl = mth(N, L, 'MULTIPLY', fac_ramp(N, L, nz(N, L, o, 15.0, 5.0, 0.6), 0.36, 0.66), mth(N, L, 'ADD', 0.15, mth(N, L, 'MULTIPLY', age, 0.75)))
    g = ramp(N, L, y, [(0.05, (0.060, 0.053, 0.045)), (0.52, (0.300, 0.272, 0.236))])
    c = mix(N, L, bl, c, g)
    c = mix(N, L, mth(N, L, 'MULTIPLY', fac_ramp(N, L, nz(N, L, o, 5.0, 3.0), 0.48, 0.70), 0.45), c, mix(N, L, 1.0, c, (0.52, 0.45, 0.38), 'MULTIPLY'))
    # darker heartwood in the middle, its edge follows the rings; how wide and how dark differs from trunk to trunk
    k2 = mth(N, L, 'FRACT', mth(N, L, 'MULTIPLY', tone, 5.3))
    hr = mth(N, L, 'ADD', 0.022, mth(N, L, 'MULTIPLY', k2, 0.055))
    heart = mth(N, L, 'SUBTRACT', 1.0, fac_ramp(N, L, mth(N, L, 'SUBTRACT', rw, hr), -0.003, 0.004))
    c = mix(N, L, mth(N, L, 'MULTIPLY', heart, mth(N, L, 'ADD', 0.25, mth(N, L, 'MULTIPLY', mth(N, L, 'FRACT', mth(N, L, 'MULTIPLY', tone, 29.0)), 0.55))), c, mix(N, L, 1.0, c, (0.64, 0.52, 0.42), 'MULTIPLY'))
    c = species(N, L, grade(N, L, c, (0.74, 0.72, 0.70), (1.14, 1.10, 1.02)))
    c = mix(N, L, fac_ramp(N, L, crk, 0.14, 0.50), c, (0.020, 0.015, 0.011))
    rough = mth(N, L, 'ADD', 0.80, mth(N, L, 'MULTIPLY', bl, 0.12))
    c, rough = ground_damp(N, L, c, rough, damp)
    saw = nz(N, L, vec_scale(N, L, o, 34.0, 34.0, 260.0), 1.0, 2.0)
    h = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', S.to_fac(N, L, sc['Displacement']), 0.8), mth(N, L, 'MULTIPLY', saw, 0.35))
    h = mth(N, L, 'SUBTRACT', h, mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', chk, 0.9), mth(N, L, 'MULTIPLY', late, 0.30)))
    finish(L, B, c, rough, bump(N, L, h, 0.75, 0.0022))
    return m


def split_mat(name='M_QP_WoodSplit', torn=0.0, damp=0.20):
    """Split face: long torn fibres, paler where newly split, grey on the pieces that have lain longest. torn: for faces seen
    at at their full length, the wood has come away in long flakes: each layer has its own shade, a dark lip and a pale broken edge."""
    m, N, L, B = new_mat(name)
    uv = uvmap(N, 'GrainUV')
    sc = S.pbr(N, L, 'Wood059', vec_scale(N, L, uv, 1.6, 2.6))
    age, crk, o = attr(N, 'age'), attr(N, 'crk'), obj(N)
    fib = nz(N, L, vec_scale(N, L, uv, 7.0, 260.0), 1.0, 4.0, 0.6)
    mid = nz(N, L, vec_scale(N, L, uv, 2.2, 46.0), 1.0, 4.0, 0.6)
    t = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', lum(N, L, sc['Color']), 1.35), mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', mth(N, L, 'SUBTRACT', fib, 0.5), 0.55), mth(N, L, 'MULTIPLY', mth(N, L, 'SUBTRACT', mid, 0.5), 0.45)))
    warm = ramp(N, L, t, [(0.06, (0.070, 0.048, 0.031)), (0.26, (0.205, 0.146, 0.094)), (0.42, (0.322, 0.243, 0.163)), (0.66, (0.440, 0.350, 0.250))])
    grey = ramp(N, L, t, [(0.06, (0.052, 0.045, 0.038)), (0.30, (0.158, 0.138, 0.116)), (0.66, (0.310, 0.284, 0.250))])
    b = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', age, 0.9), mth(N, L, 'MULTIPLY', mth(N, L, 'SUBTRACT', nz(N, L, o, 7.0, 4.0), 0.5), 0.9), clamp=True)
    c = species(N, L, grade(N, L, mix(N, L, b, warm, grey), (0.74, 0.72, 0.70), (1.12, 1.07, 1.00)))
    if torn:
        ly = mth(N, L, 'MULTIPLY', mth(N, L, 'ADD', nz(N, L, vec_scale(N, L, uv, 1.25, 19.0), 1.0, 5.0, 0.56), mth(N, L, 'MULTIPLY', fib, 0.045)), 12.0)
        st, fr = mth(N, L, 'FLOOR', ly), mth(N, L, 'FRACT', ly)
        shade = mth(N, L, 'FRACT', mth(N, L, 'MULTIPLY', mth(N, L, 'SINE', mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', st, 12.9), mth(N, L, 'MULTIPLY', attr(N, 'tone'), 40.0))), 43.7))
        c = mix(N, L, 1.0, c, ramp(N, L, shade, [(0.0, (0.82, 0.77, 0.70)), (0.5, (1.18, 1.13, 1.05)), (1.0, (1.46, 1.41, 1.30))]), 'MULTIPLY')
        lip = mth(N, L, 'MULTIPLY', fac_ramp(N, L, fr, 0.62, 0.95), mth(N, L, 'LESS_THAN', fr, 0.992))
        c = mix(N, L, mth(N, L, 'MULTIPLY', lip, 0.70 * torn), c, (0.040, 0.027, 0.018))
        c = mix(N, L, mth(N, L, 'MULTIPLY', mth(N, L, 'SUBTRACT', 1.0, fac_ramp(N, L, fr, 0.02, 0.16)), 0.45 * torn), c, mix(N, L, 1.0, c, (1.42, 1.38, 1.30), 'MULTIPLY'))
    c = mix(N, L, fac_ramp(N, L, crk, 0.2, 0.8), c, (0.020, 0.015, 0.011))
    c, rough = ground_damp(N, L, c, mth(N, L, 'ADD', 0.78, mth(N, L, 'MULTIPLY', fib, 0.14)), damp)
    h = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', S.to_fac(N, L, sc['Displacement']), 0.6), mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', fib, 0.7), mth(N, L, 'MULTIPLY', mid, 0.6)))
    nn = bump(N, L, h, 0.8, 0.0028)
    if torn:
        nn = bump(N, L, mth(N, L, 'ADD', mth(N, L, 'DIVIDE', st, 12.0), mth(N, L, 'MULTIPLY', lip, -0.05)), 0.9 * torn, 0.044, nn)
    finish(L, B, c, rough, nn)
    return m


def bark_mat(name='M_QP_Bark', tile=0.62, moss=0.25, light=1.0, damp=0.22):
    """Bark along the grain: scanned plates and furrows, grey-brown, pale lichen on the ridges, brown in the furrows."""
    m, N, L, B = new_mat(name)
    uv = uvmap(N, 'GrainUV')
    sp = sep(N, L, uv)
    v = comb(N, L, mth(N, L, 'DIVIDE', sp['Y'], tile), mth(N, L, 'DIVIDE', sp['X'], tile * 1.25))   # the trunk runs up the scan
    sc = S.pbr(N, L, 'Bark012', v)
    o, d = obj(N), S.to_fac(N, L, sc['Displacement'])
    furrow = nz(N, L, vec_scale(N, L, uv, 13.0, 105.0), 1.0, 4.0, 0.6)
    t = mth(N, L, 'ADD', lum(N, L, sc['Color']), mth(N, L, 'MULTIPLY', mth(N, L, 'SUBTRACT', furrow, 0.5), 0.34))
    c = ramp(N, L, t, [(0.05, (0.020, 0.015, 0.011)), (0.16, (0.066, 0.049, 0.036)), (0.25, (0.120, 0.094, 0.072)), (0.44, (0.215, 0.183, 0.150))])
    red = fac_ramp(N, L, nz(N, L, o, 12.0, 4.0), 0.52, 0.70)   # inner bark where the outer plates flaked off
    c = mix(N, L, mth(N, L, 'MULTIPLY', red, 0.55), c, mix(N, L, 1.0, c, (1.35, 0.98, 0.72), 'MULTIPLY'))
    lic = mth(N, L, 'MULTIPLY', fac_ramp(N, L, nz(N, L, o, 24.0, 6.0, 0.65), 0.54, 0.66), fac_ramp(N, L, d, 0.42, 0.62))
    c = mix(N, L, mth(N, L, 'MULTIPLY', lic, 0.50), c, (0.235, 0.232, 0.195))
    c = grade(N, L, c, tuple(x * light for x in (0.66, 0.64, 0.62)), tuple(x * light for x in (1.22, 1.16, 1.08)))
    c = mix(N, L, fac_ramp(N, L, attr(N, 'crk'), 0.3, 0.9), c, (0.018, 0.013, 0.010))
    c, rough = ground_damp(N, L, c, 0.90, damp, moss=moss)
    h = mth(N, L, 'ADD', d, mth(N, L, 'MULTIPLY', furrow, 0.7))
    finish(L, B, c, rough, bump(N, L, h, 0.9, 0.0045))
    return m


def board_mat(name='M_QP_Board', moss=0.85):
    """Roof boards: years of rain and sun. Silver-grey ridges, dark soft grain, rain runs down the slope, black ends."""
    m, N, L, B = new_mat(name)
    uv, o = uvmap(N, 'GrainUV'), obj(N)
    sc = S.pbr(N, L, 'Wood062', vec_scale(N, L, uv, 1.5, 2.2))
    fib = nz(N, L, vec_scale(N, L, uv, 5.0, 230.0), 1.0, 4.0, 0.6)
    mid = nz(N, L, vec_scale(N, L, uv, 1.6, 42.0), 1.0, 5.0, 0.62)
    t = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', lum(N, L, sc['Color']), 1.9), mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', mth(N, L, 'SUBTRACT', fib, 0.5), 0.36), mth(N, L, 'MULTIPLY', mth(N, L, 'SUBTRACT', mid, 0.5), 0.55)))
    c = ramp(N, L, t, [(0.02, (0.022, 0.018, 0.014)), (0.13, (0.078, 0.064, 0.050)), (0.24, (0.150, 0.129, 0.106)), (0.45, (0.262, 0.238, 0.206))])
    w = fac_ramp(N, L, nz(N, L, o, 3.2, 4.0), 0.42, 0.66)   # sheltered browner patches
    c = mix(N, L, mth(N, L, 'MULTIPLY', w, 0.55), c, mix(N, L, 1.0, c, (1.10, 0.86, 0.66), 'MULTIPLY'))
    run = fac_ramp(N, L, nz(N, L, vec_scale(N, L, o, 30.0, 1.4, 1.0), 1.0, 3.0), 0.52, 0.68)
    c = mix(N, L, mth(N, L, 'MULTIPLY', run, 0.50), c, mix(N, L, 1.0, c, (0.45, 0.42, 0.38), 'MULTIPLY'))
    c = grade(N, L, c, (0.38, 0.36, 0.34), (0.98, 0.94, 0.88))
    c = mix(N, L, mth(N, L, 'MULTIPLY', fac_ramp(N, L, attr(N, 'lift'), 0.25, 1.0), 0.45), c, mix(N, L, 1.0, c, (0.42, 0.39, 0.36), 'MULTIPLY'))
    under = fac_ramp(N, L, mth(N, L, 'MULTIPLY', up(N, L), -1.0), 0.2, 0.7)
    c = mix(N, L, mth(N, L, 'MULTIPLY', under, 0.6), c, mix(N, L, 1.0, c, (0.78, 0.62, 0.48), 'MULTIPLY'))
    if moss:   # on the upper faces, in patches, thicker towards the wall (+y) where the roof stays wet
        y = sep(N, L, o)['Y']
        a = mth(N, L, 'ADD', nz(N, L, o, 6.5, 6.0, 0.62), mth(N, L, 'MULTIPLY', y, 0.16))
        mm = mth(N, L, 'MULTIPLY', fac_ramp(N, L, a, 0.50, 0.62), fac_ramp(N, L, up(N, L), 0.55, 0.85))
        mm = mth(N, L, 'MULTIPLY', mm, fac_ramp(N, L, nz(N, L, o, 95.0, 4.0, 0.7), 0.36, 0.56))
        c = mix(N, L, mth(N, L, 'MULTIPLY', mm, moss), c, ramp(N, L, nz(N, L, o, 60.0, 3.0), [(0.3, (0.030, 0.036, 0.012)), (0.7, (0.112, 0.122, 0.042))]))
    c = mix(N, L, fac_ramp(N, L, attr(N, 'crk'), 0.25, 0.75), c, (0.016, 0.012, 0.009))
    h = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', S.to_fac(N, L, sc['Displacement']), 0.7), mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', fib, 0.6), mth(N, L, 'MULTIPLY', mid, 0.9)))
    finish(L, B, c, mth(N, L, 'ADD', 0.82, mth(N, L, 'MULTIPLY', fib, 0.12)), bump(N, L, h, 0.85, 0.0030))
    return m


def peeled_mat(name='M_QP_Peeled'):
    """Peeled poles (pressing pole, ties, pegs): grey, with straight drying checks."""
    m, N, L, B = new_mat(name)
    uv, o = uvmap(N, 'GrainUV'), obj(N)
    sc = S.pbr(N, L, 'Wood059', vec_scale(N, L, uv, 1.5, 3.0))
    fib = nz(N, L, vec_scale(N, L, uv, 4.0, 190.0), 1.0, 4.0, 0.6)
    chk = mth(N, L, 'SUBTRACT', 1.0, fac_ramp(N, L, mth(N, L, 'ABSOLUTE', mth(N, L, 'SUBTRACT', nz(N, L, vec_scale(N, L, uv, 1.8, 38.0), 1.0, 2.0), 0.5)), 0.004, 0.022))
    t = mth(N, L, 'ADD', lum(N, L, sc['Color']), mth(N, L, 'MULTIPLY', mth(N, L, 'SUBTRACT', fib, 0.5), 0.35))
    c = ramp(N, L, t, [(0.05, (0.034, 0.027, 0.021)), (0.20, (0.122, 0.101, 0.080)), (0.46, (0.270, 0.236, 0.196))])
    c = mix(N, L, mth(N, L, 'MULTIPLY', fac_ramp(N, L, nz(N, L, o, 8.0, 4.0), 0.48, 0.68), 0.5), c, mix(N, L, 1.0, c, (0.55, 0.46, 0.38), 'MULTIPLY'))
    c = grade(N, L, c, (0.70, 0.68, 0.66), (1.15, 1.10, 1.02))
    c = mix(N, L, mth(N, L, 'MULTIPLY', chk, 0.8), c, (0.022, 0.017, 0.012))
    c, rough = ground_damp(N, L, c, 0.80, 0.20)
    h = mth(N, L, 'SUBTRACT', mth(N, L, 'ADD', S.to_fac(N, L, sc['Displacement']), mth(N, L, 'MULTIPLY', fib, 0.5)), chk)
    finish(L, B, c, rough, bump(N, L, h, 0.7, 0.0022))
    return m


def grey_all():
    """Blockout: every material of the file becomes one plain grey."""
    for m in bpy.data.materials:
        if m.use_nodes:
            nt = m.node_tree
            B = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if B:
                for k in ('Base Color', 'Roughness', 'Normal'):
                    for l in list(B.inputs[k].links):
                        nt.links.remove(l)
                B.inputs['Base Color'].default_value = (0.32, 0.32, 0.32, 1); B.inputs['Roughness'].default_value = 0.9
