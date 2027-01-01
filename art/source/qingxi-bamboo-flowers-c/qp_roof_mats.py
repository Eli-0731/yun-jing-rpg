"""Materials the three later QP05 sheds need on top of qp_wood_mats: grey-fired roof tile, field stone, fir-bark roof sheets,
warm peeled poles, dry twigs, split bamboo.

Scans (CC0, qp_scan.py), ambientCG: Bricks058 (grey-fired clay: every tile samples the inside of one brick), Rock020 (lichen and
dirt on the stones), Moss001 (moss on tiles, stone and bark), Bark012 (twigs), Wood059 (fibres), Bamboo001C by qp_bamboo. Poly
Haven: pine_bark (PineBark: pine logs and roof sheets), chinese_cedar_bark (CedarBark: fir-bark roofing), worn_rock_natural_01
(WornRock: field stone), clay_plaster (ClayPlaster: bedding).
As in qp_wood_mats a scan gives the light and dark, the colours are ours, and every stain has a place: moss in the troughs
and towards the wall, damp at the ground, pale weathering where rain and sun reach.
Point attributes: tone (per piece 0-1), age (how wet or how old the place is, 0-1), crk (crack), lift (free edge).
"""
from qp_bamboo import new_mat, attr, uvmap, mth, mix, ramp, fac_ramp, vec_scale, nz, bump, huesat
from qp_wood_mats import lum, sep, comb, obj, up, grade, ground_damp, finish
import qp_scan as S


def moss(N, L, tile=0.24, lo=(0.024, 0.027, 0.009), hi=(0.118, 0.114, 0.038)):
    """Living moss from the scan's tufts: (colour, height)."""
    t = S.pbr(N, L, 'Moss001', S.box_vec(N, L, tile), box=True, blend=0.3, keys=('Color', 'Displacement'))
    f = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', lum(N, L, t['Color']), 1.6), mth(N, L, 'MULTIPLY', mth(N, L, 'SUBTRACT', nz(N, L, obj(N), 7.0, 4.0), 0.5), 0.6))
    return ramp(N, L, f, [(0.10, lo), (0.90, hi)]), S.to_fac(N, L, t['Displacement'])


def clay_mat(name='M_QP_Clay', wet=1.0):
    """Small grey tile: slate to brown-grey by the piece, pores and scuffs of the scan, soot-dark troughs, lichen, moss."""
    m, N, L, B = new_mat(name)
    uv, o = uvmap(N, 'GrainUV'), obj(N)
    sc = S.pbr(N, L, 'Bricks058', uv)
    y = lum(N, L, sc['Color'])
    c = ramp(N, L, y, [(0.030, (0.026, 0.026, 0.027)), (0.058, (0.062, 0.061, 0.060)), (0.095, (0.105, 0.102, 0.097)), (0.260, (0.210, 0.203, 0.190))])
    c = mix(N, L, 1.0, c, ramp(N, L, attr(N, 'tone'), [(0.0, (0.66, 0.67, 0.69)), (0.40, (0.98, 0.97, 0.96)), (0.75, (1.25, 1.19, 1.10)), (1.0, (1.62, 1.34, 1.08))]), 'MULTIPLY')
    c = mix(N, L, 1.0, c, ramp(N, L, nz(N, L, o, 14.0, 6.0, 0.66), [(0.34, (0.62, 0.61, 0.59)), (0.64, (1.22, 1.20, 1.16))]), 'MULTIPLY')
    li = mth(N, L, 'MULTIPLY', fac_ramp(N, L, nz(N, L, o, 30.0, 6.0, 0.70), 0.60, 0.67), 0.45)
    c = mix(N, L, li, c, (0.255, 0.250, 0.205))
    w = attr(N, 'age')
    g = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', nz(N, L, o, 15.0, 6.0, 0.70), 0.65), mth(N, L, 'MULTIPLY', nz(N, L, o, 52.0, 4.0, 0.65), 0.35))
    k = fac_ramp(N, L, mth(N, L, 'ADD', g, mth(N, L, 'MULTIPLY', w, 0.17 * wet)), 0.625, 0.690)
    k = mth(N, L, 'MULTIPLY', k, fac_ramp(N, L, up(N, L), 0.15, 0.55))
    mc, mh = moss(N, L, 0.20)
    c = mix(N, L, mth(N, L, 'MULTIPLY', w, 0.35), c, mix(N, L, 1.0, c, (0.52, 0.50, 0.46), 'MULTIPLY'))
    c = mix(N, L, mth(N, L, 'MULTIPLY', k, 0.92), c, mc)
    c = mix(N, L, fac_ramp(N, L, mth(N, L, 'MULTIPLY', up(N, L), -1.0), 0.0, 0.5), c, mix(N, L, 1.0, c, (0.72, 0.68, 0.62), 'MULTIPLY'))
    h = mth(N, L, 'ADD', S.to_fac(N, L, sc['Displacement']), mth(N, L, 'MULTIPLY', nz(N, L, o, 110.0, 5.0), 0.4))
    n = bump(N, L, h, 0.65, 0.0020)
    finish(L, B, c, mth(N, L, 'ADD', 0.80, mth(N, L, 'MULTIPLY', k, 0.14)), bump(N, L, mth(N, L, 'MULTIPLY', k, mth(N, L, 'ADD', mh, 0.5)), 0.8, 0.0050, n))
    return m


def stone_mat(name='M_QP_Stone'):
    """Unworked field stone, grey-brown, each its shade; dark damp below, moss in patches on what faces up and in the joints."""
    m, N, L, B = new_mat(name)
    o = obj(N)
    r = S.pbr(N, L, 'WornRock', S.box_vec(N, L, 0.80), box=True, blend=0.25)
    old = S.pbr(N, L, 'Rock020', S.box_vec(N, L, 0.95), box=True, blend=0.25, keys=('Color', 'Displacement'))
    y, d = lum(N, L, r['Color']), S.to_fac(N, L, r['Displacement'])
    c = ramp(N, L, y, [(0.17, (0.034, 0.030, 0.025)), (0.25, (0.082, 0.075, 0.063)), (0.31, (0.130, 0.120, 0.102)), (0.40, (0.190, 0.178, 0.154))])
    c = mix(N, L, 1.0, c, ramp(N, L, attr(N, 'tone'), [(0.0, (0.66, 0.67, 0.69)), (0.5, (0.98, 0.96, 0.91)), (1.0, (1.26, 1.15, 1.00))]), 'MULTIPLY')
    c = mix(N, L, 1.0, c, ramp(N, L, lum(N, L, old['Color']), [(0.025, (0.62, 0.61, 0.59)), (0.075, (0.95, 0.94, 0.92)), (0.170, (1.16, 1.15, 1.11))]), 'MULTIPLY')
    c, rough = ground_damp(N, L, c, 0.88, 0.07)
    g = mth(N, L, 'ADD', nz(N, L, o, 9.0, 6.0, 0.68), mth(N, L, 'MULTIPLY', up(N, L), 0.07))
    k = fac_ramp(N, L, mth(N, L, 'ADD', g, mth(N, L, 'MULTIPLY', attr(N, 'age'), 0.12)), 0.640, 0.700)
    mc, mh = moss(N, L, 0.22)
    c = mix(N, L, mth(N, L, 'MULTIPLY', k, 0.90), c, mc)
    n = bump(N, L, mth(N, L, 'ADD', d, mth(N, L, 'MULTIPLY', S.to_fac(N, L, old['Displacement']), 0.5)), 0.9, 0.0090)
    finish(L, B, c, rough, bump(N, L, mth(N, L, 'MULTIPLY', k, mth(N, L, 'ADD', mh, 0.5)), 0.8, 0.0035, n))
    return m


def mortar_mat(name='M_QP_Bedding'):
    """Clay with chopped straw, washed out and grey: what the row of tiles along the top edge is bedded in."""
    m, N, L, B = new_mat(name)
    o = obj(N)
    r = S.pbr(N, L, 'ClayPlaster', S.box_vec(N, L, 0.60), box=True, blend=0.3)
    y = lum(N, L, r['Color'])
    c = ramp(N, L, y, [(0.10, (0.060, 0.051, 0.041)), (0.22, (0.150, 0.130, 0.105)), (0.36, (0.245, 0.218, 0.180)), (0.55, (0.330, 0.300, 0.255))])
    c = mix(N, L, 1.0, c, ramp(N, L, nz(N, L, o, 8.0, 7.0, 0.62), [(0.34, (0.55, 0.54, 0.52)), (0.62, (1.10, 1.08, 1.05))]), 'MULTIPLY')
    h = mth(N, L, 'ADD', S.to_fac(N, L, r['Displacement']), mth(N, L, 'MULTIPLY', nz(N, L, o, 60.0, 6.0, 0.7), 0.7))
    finish(L, B, c, 0.93, bump(N, L, h, 0.9, 0.0060))
    return m


def pine(N, L, uv, across, along):
    """The scan of a pine's bark along the grain: (colour with less of its orange, height, 0-1 how far a plate stands up)."""
    sp = sep(N, L, uv)
    sc = S.pbr(N, L, 'PineBark', comb(N, L, mth(N, L, 'DIVIDE', sp['Y'], across), mth(N, L, 'DIVIDE', sp['X'], along)))
    d = S.to_fac(N, L, sc['Displacement'])
    c = huesat(N, L, sc['Color'], hue=0.512, sat=0.80, val=0.86)
    c = mix(N, L, 1.0, c, ramp(N, L, lum(N, L, sc['Color']), [(0.050, (0.46, 0.44, 0.42)), (0.095, (0.90, 0.90, 0.90)), (0.150, (1.16, 1.12, 1.06))]), 'MULTIPLY')
    c = mix(N, L, fac_ramp(N, L, d, 0.655, 0.500), c, mix(N, L, 1.0, c, (0.27, 0.25, 0.23), 'MULTIPLY'))
    return c, d, fac_ramp(N, L, d, 0.63, 0.72)


def pine_mat(name='M_QP_BarkPine', moss=0.15, damp=0.16):
    """Pine logs with their bark on: thick grey-brown plates, rust-brown where one has come off, dark furrows."""
    m, N, L, B = new_mat(name)
    uv, o = uvmap(N, 'GrainUV'), obj(N)
    c, d, top = pine(N, L, uv, 0.44, 0.60)
    g = mth(N, L, 'MULTIPLY', mth(N, L, 'MULTIPLY', fac_ramp(N, L, nz(N, L, o, 13.0, 6.0, 0.62), 0.44, 0.62), top), 0.58)
    c = mix(N, L, g, c, (0.150, 0.136, 0.118))                      # weathered plates
    c = grade(N, L, c, (0.78, 0.74, 0.71), (1.46, 1.36, 1.24))
    c = mix(N, L, fac_ramp(N, L, attr(N, 'crk'), 0.3, 0.9), c, (0.018, 0.013, 0.010))
    c, rough = ground_damp(N, L, c, 0.90, damp, moss=moss)
    fine = nz(N, L, vec_scale(N, L, uv, 40.0, 130.0), 1.0, 4.0, 0.6)
    finish(L, B, c, rough, bump(N, L, mth(N, L, 'ADD', d, mth(N, L, 'MULTIPLY', fine, 0.04)), 0.9, 0.022))
    return m


def sheet_mat(name='M_QP_BarkSheet', kind='fir', wet=0.5):
    """Bark laid as roofing. fir: long torn fibres (scan CedarBark); pine: plates that flake (scan PineBark). Silver-grey where
    the rain has washed it, brown in the furrows, smooth brown inner bark below, moss towards the wall."""
    m, N, L, B = new_mat(name)
    uv, o = uvmap(N, 'GrainUV'), obj(N)
    inn_f = nz(N, L, vec_scale(N, L, uv, 5.0, 150.0), 1.0, 5.0, 0.62)
    if kind == 'pine':
        c, d, top = pine(N, L, uv, 0.56, 1.05)
        g = mth(N, L, 'MULTIPLY', mth(N, L, 'MULTIPLY', fac_ramp(N, L, nz(N, L, o, 8.0, 6.0, 0.62), 0.40, 0.62), mth(N, L, 'ADD', 0.35, mth(N, L, 'MULTIPLY', top, 0.65))), 0.62)
        c = mix(N, L, g, c, mix(N, L, 1.0, ramp(N, L, d, [(0.50, (0.040, 0.035, 0.030)), (0.66, (0.132, 0.120, 0.105)), (0.78, (0.205, 0.190, 0.168))]), (1.0, 1.0, 1.0), 'MULTIPLY'))
        h, far = mth(N, L, 'ADD', d, mth(N, L, 'MULTIPLY', nz(N, L, vec_scale(N, L, uv, 40.0, 130.0), 1.0, 4.0, 0.6), 0.03)), 0.030
    else:
        sp = sep(N, L, uv)
        sc = S.pbr(N, L, 'CedarBark', comb(N, L, mth(N, L, 'DIVIDE', sp['Y'], 1.00), mth(N, L, 'DIVIDE', sp['X'], 1.30)))
        d = S.to_fac(N, L, sc['Displacement'])
        t = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', lum(N, L, sc['Color']), 2.5), mth(N, L, 'MULTIPLY', mth(N, L, 'SUBTRACT', inn_f, 0.5), 0.16))
        c = ramp(N, L, t, [(0.05, (0.024, 0.017, 0.012)), (0.12, (0.088, 0.063, 0.046)), (0.19, (0.168, 0.133, 0.104)), (0.30, (0.290, 0.255, 0.215))])
        c = mix(N, L, 0.35, c, huesat(N, L, sc['Color'], sat=0.80, val=1.7))
        g = mth(N, L, 'MULTIPLY', fac_ramp(N, L, nz(N, L, vec_scale(N, L, o, 9.0, 3.5, 3.5), 1.0, 5.0, 0.62), 0.42, 0.64), 0.60)
        c = mix(N, L, g, c, ramp(N, L, t, [(0.05, (0.030, 0.026, 0.022)), (0.14, (0.125, 0.112, 0.097)), (0.28, (0.295, 0.275, 0.245))]))
        h, far = mth(N, L, 'ADD', d, mth(N, L, 'MULTIPLY', inn_f, 0.030)), 0.075
    c = grade(N, L, c, *(((0.84, 0.81, 0.78), (1.70, 1.56, 1.42)) if kind == 'pine' else ((0.88, 0.85, 0.81), (1.34, 1.25, 1.13))))
    c = mix(N, L, mth(N, L, 'MULTIPLY', attr(N, 'lift'), 0.40), c, mix(N, L, 1.0, c, (0.52, 0.48, 0.43), 'MULTIPLY'))
    a = mth(N, L, 'ADD', nz(N, L, o, 8.0, 6.0, 0.64), mth(N, L, 'MULTIPLY', sep(N, L, o)['Y'], 0.14))
    k = mth(N, L, 'MULTIPLY', fac_ramp(N, L, a, 0.55, 0.64), fac_ramp(N, L, up(N, L), 0.45, 0.80))
    k = mth(N, L, 'MULTIPLY', mth(N, L, 'MULTIPLY', k, fac_ramp(N, L, nz(N, L, o, 80.0, 4.0, 0.7), 0.36, 0.56)), wet)
    mc, mh = moss(N, L, 0.22)
    c = mix(N, L, mth(N, L, 'MULTIPLY', k, 0.90), c, mc)
    inn = ramp(N, L, inn_f, [(0.25, (0.045, 0.027, 0.017)), (0.50, (0.112, 0.068, 0.042)), (0.75, (0.190, 0.124, 0.080))])
    below = fac_ramp(N, L, mth(N, L, 'MULTIPLY', up(N, L), -1.0), -0.10, 0.35)
    c = mix(N, L, below, c, inn)
    c = mix(N, L, fac_ramp(N, L, attr(N, 'crk'), 0.25, 0.75), c, (0.014, 0.010, 0.008))
    n1 = bump(N, L, h, 0.9, far)
    finish(L, B, c, mth(N, L, 'ADD', 0.86, mth(N, L, 'MULTIPLY', inn_f, 0.08)), n1)
    return m


def pole_mat(name='M_QP_PoleWarm', cols=((0.060, 0.042, 0.028), (0.215, 0.158, 0.103), (0.400, 0.315, 0.222)), grey=0.30, moss_foot=0.35):
    """Peeled poles that stand under a roof: brown and smooth, straight drying checks, greyer in blotches, damp foot."""
    m, N, L, B = new_mat(name)
    uv, o = uvmap(N, 'GrainUV'), obj(N)
    sc = S.pbr(N, L, 'Wood059', vec_scale(N, L, uv, 1.5, 3.0))
    fib = nz(N, L, vec_scale(N, L, uv, 4.0, 190.0), 1.0, 4.0, 0.6)
    mid = nz(N, L, vec_scale(N, L, uv, 1.4, 26.0), 1.0, 4.0, 0.6)
    chk = mth(N, L, 'SUBTRACT', 1.0, fac_ramp(N, L, mth(N, L, 'ABSOLUTE', mth(N, L, 'SUBTRACT', nz(N, L, vec_scale(N, L, uv, 1.5, 34.0), 1.0, 2.0), 0.5)), 0.004, 0.022))
    t = mth(N, L, 'ADD', lum(N, L, sc['Color']), mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', mth(N, L, 'SUBTRACT', fib, 0.5), 0.30), mth(N, L, 'MULTIPLY', mth(N, L, 'SUBTRACT', mid, 0.5), 0.30)))
    c = ramp(N, L, t, [(0.05, cols[0]), (0.21, cols[1]), (0.46, cols[2])])
    g = ramp(N, L, t, [(0.05, (0.040, 0.034, 0.028)), (0.21, (0.140, 0.122, 0.102)), (0.46, (0.285, 0.258, 0.222))])
    c = mix(N, L, mth(N, L, 'MULTIPLY', fac_ramp(N, L, nz(N, L, o, 6.0, 5.0, 0.6), 0.40, 0.66), grey * 2), c, g)
    c = mix(N, L, mth(N, L, 'MULTIPLY', fac_ramp(N, L, nz(N, L, o, 11.0, 4.0), 0.52, 0.70), 0.5), c, mix(N, L, 1.0, c, (0.52, 0.43, 0.35), 'MULTIPLY'))
    c = grade(N, L, c, (0.72, 0.70, 0.68), (1.16, 1.10, 1.02))
    c = mix(N, L, mth(N, L, 'MULTIPLY', chk, 0.8), c, (0.022, 0.016, 0.011))
    c = mix(N, L, fac_ramp(N, L, attr(N, 'crk'), 0.3, 0.9), c, (0.018, 0.013, 0.010))
    c, rough = ground_damp(N, L, c, 0.76, 0.24, moss=moss_foot)
    h = mth(N, L, 'SUBTRACT', mth(N, L, 'ADD', S.to_fac(N, L, sc['Displacement']), mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', fib, 0.5), mth(N, L, 'MULTIPLY', mid, 0.5))), chk)
    finish(L, B, c, rough, bump(N, L, h, 0.7, 0.0024))
    return m


def twig_mat(name='M_QP_Twig'):
    """Thin dead twigs: grey-brown bark, each its shade."""
    m, N, L, B = new_mat(name)
    uv, o = uvmap(N, 'GrainUV'), obj(N)
    sp = sep(N, L, uv)
    sc = S.pbr(N, L, 'Bark012', comb(N, L, mth(N, L, 'DIVIDE', sp['Y'], 0.12), mth(N, L, 'DIVIDE', sp['X'], 0.20)))
    c = ramp(N, L, lum(N, L, sc['Color']), [(0.06, (0.040, 0.028, 0.019)), (0.20, (0.135, 0.099, 0.068)), (0.34, (0.255, 0.205, 0.150))])
    c = mix(N, L, 1.0, c, ramp(N, L, nz(N, L, o, 22.0, 4.0), [(0.34, (0.68, 0.66, 0.63)), (0.64, (1.16, 1.13, 1.08))]), 'MULTIPLY')
    c = grade(N, L, c, (0.58, 0.56, 0.55), (1.34, 1.22, 1.06))
    finish(L, B, c, 0.88, bump(N, L, S.to_fac(N, L, sc['Displacement']), 0.7, 0.0010))
    return m
