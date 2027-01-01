"""Materials of the A2 official-road set (C): old timber, warm granite slabs, small grey roof tiles, bamboo blind, hemp cord, moss.

Photographs give the fine structure (light and dark only, taken round their mean), the colours are ours, and every stain has a place:
rain and moss at the foot of the posts, silver-grey where the weather reaches, soot over the tea stove, moss where the roof stays wet,
paler and smoother where people walk and sit. Scans (ambientCG CC0, 2K, read from workspaces/tooling/textures by qn_scan):
Wood062, TreeEnd002, Granite002B, Rock001, RoofingTiles001, Moss001, Bamboo002C, Rope001, Ground103.

Mesh data the materials read: UV 'GrainUV' (metres, u along the piece), UV 'CapUV' (end grain, -9 elsewhere), POINT attributes
tv (shade of the piece), wear (0-1), edge (metres to the slab's edge), moss (0-1, tiles).
"""
import numpy as np
import bpy
import qn_furn as F
import qn_scan as S
import ct_mats as ct

LUM = (0.2126, 0.7152, 0.0722)
_MEAN = {}


def mean_lum(asset):
    if asset not in _MEAN:
        im = S.image(asset, 'Color')
        a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a)
        a = a.reshape(-1, 4)[::7, :3]
        a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
        _MEAN[asset] = float((a * np.array(LUM)).sum(1).mean())
    return _MEAN[asset]


def grey(N, L, col, asset, lo=0.3, hi=2.0, power=1.0):
    """The photograph's light and dark round 1."""
    bw = N.new('ShaderNodeRGBToBW'); L.new(col, bw.inputs[0])
    r = F._mth(N, L, 'DIVIDE', bw.outputs[0], mean_lum(asset))
    r = F._mth(N, L, 'MINIMUM', F._mth(N, L, 'MAXIMUM', r, lo), hi)
    return F._mth(N, L, 'POWER', r, power) if power != 1.0 else r


def times(N, L, c, f):
    """colour x factor (a number socket)"""
    cb = N.new('ShaderNodeCombineXYZ')
    for q in range(3):
        L.new(f, cb.inputs[q])
    return F._mix(N, L, 1.0, c, cb.outputs[0], 'MULTIPLY')


def attr(N, name):
    a = N.new('ShaderNodeAttribute'); a.attribute_name = name
    return a.outputs['Fac']


def pos(N, L):
    p = N.new('ShaderNodeNewGeometry')
    s = N.new('ShaderNodeSeparateXYZ'); L.new(p.outputs['Position'], s.inputs[0])
    return p.outputs['Position'], s.outputs[0], s.outputs[1], s.outputs[2]


def normal(N, L):
    p = N.new('ShaderNodeNewGeometry')
    s = N.new('ShaderNodeSeparateXYZ'); L.new(p.outputs['Normal'], s.inputs[0])
    return p.outputs['Normal'], s.outputs[0], s.outputs[1], s.outputs[2]


def moss_col(N, L, tile=0.26, lo=(0.030, 0.034, 0.008), hi=(0.150, 0.145, 0.030)):
    """Living moss: the scan's tufts (light and dark), olive to yellow-green. Returns (colour, height)."""
    t = S.pbr(N, L, 'Moss001', S.box_vec(N, L, tile), box=True, blend=0.3, keys=('Color', 'Displacement'))
    g = grey(N, L, t['Color'], 'Moss001', 0.2, 2.2)
    n = F._nz(N, L, 5.0, detail=4)
    f = F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', g, 0.42), F._mth(N, L, 'SUBTRACT', F._mth(N, L, 'MULTIPLY', n, 0.5), 0.17))
    return F._ramp(N, L, f, [(0.12, lo), (0.80, hi)]), S.to_fac(N, L, t['Displacement'])


def timber(name, base=(0.170, 0.108, 0.062), foot=None, smoke=0.0, weather=0.5, checks=0.9, across=0.55, moss=1.0):
    """Old squared timber. foot = height (m) of its lower end: rain splash, rot-dark and moss up to about 0.4 m above it."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    vec = S.uv_vec(N, L, 'GrainUV', scale=(1 / 1.5, 1 / across))
    t = S.pbr(N, L, 'Wood062', vec)
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'GrainUV'
    c = times(N, L, base, grey(N, L, t['Color'], 'Wood062', 0.25, 2.2, 1.25))
    fib = F._nz(N, L, 1.0, detail=5, rough=0.62, stretch=(5.0, 130.0, 1.0), vec=uv.outputs['UV'])     # single fibres
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, fib, [(0.30, (0.66, 0.64, 0.61)), (0.52, (1.0, 1.0, 1.0)), (0.74, (1.34, 1.32, 1.28))]), 'MULTIPLY')
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, F._nz(N, L, 1.0, detail=5, stretch=(1.1, 9.0, 1.0), vec=uv.outputs['UV']),
                                     [(0.30, (0.66, 0.64, 0.62)), (0.55, (1.0, 1.0, 1.0)), (0.75, (1.24, 1.20, 1.14))]), 'MULTIPLY')      # broad bands
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, attr(N, 'tv'), [(0.0, (0.76, 0.75, 0.75)), (0.5, (1, 1, 1)), (1.0, (1.20, 1.16, 1.10))]), 'MULTIPLY')
    P, px, py, pz = pos(N, L)
    _, nx, ny, nz_ = normal(N, L)
    # the weather side: faces that look away from the middle of the shelter, low enough for rain and sun under the eaves
    ln = F._mth(N, L, 'SQRT', F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', px, px), F._mth(N, L, 'MULTIPLY', py, py)))
    out = F._mth(N, L, 'DIVIDE', F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', px, nx), F._mth(N, L, 'MULTIPLY', py, ny)), F._mth(N, L, 'MAXIMUM', ln, 0.2))
    wx = F._mth(N, L, 'MULTIPLY', F._mask(N, L, F._mth(N, L, 'ADD', out, F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', F._nz(N, L, 2.6, detail=5), 0.5), 1.6)), 0.05, 0.75),
                F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, pz, 1.5, 3.0)))
    bw = N.new('ShaderNodeRGBToBW'); L.new(c, bw.inputs[0])
    silver = times(N, L, (1.48, 1.34, 1.16), bw.outputs[0])
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', wx, weather), c, silver)
    wear = attr(N, 'wear')
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', wear, 0.8), c, F._mix(N, L, 1.0, c, (1.75, 1.62, 1.42), 'MULTIPLY'))
    if smoke:   # soot that has settled over the tea stove in the middle
        d = F._mth(N, L, 'ADD', ln, F._mth(N, L, 'MULTIPLY', F._nz(N, L, 1.6, detail=4), 0.9))
        k = F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, d, 0.7, 2.6)), smoke)
        c = F._mix(N, L, k, c, F._mix(N, L, 1.0, c, (0.30, 0.27, 0.25), 'MULTIPLY'))
    chk = F._mask(N, L, F._nz(N, L, 1.0, detail=6, rough=0.60, stretch=(1.7, 34.0, 1.0), vec=uv.outputs['UV']), 0.605, 0.640)                # drying checks
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', chk, checks), c, (0.016, 0.011, 0.008))
    pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, pt, [(0.42, (0.30, 0.27, 0.25)), (0.485, (1, 1, 1)), (0.53, (1, 1, 1)), (0.60, (1.45, 1.38, 1.28))]), 'MULTIPLY')
    # end grain
    cap = N.new('ShaderNodeUVMap'); cap.uv_map = 'CapUV'
    cs = N.new('ShaderNodeSeparateXYZ'); L.new(cap.outputs['UV'], cs.inputs[0])
    is_cap = F._mth(N, L, 'GREATER_THAN', cs.outputs[0], -5.0)
    cu, cv, cr = S.log_end_disk('TreeEnd002')
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (cr * 0.96, cr * 0.96, 1); mp.inputs['Location'].default_value = (cu, cv, 0)
    L.new(cap.outputs['UV'], mp.inputs['Vector'])
    e = S.pbr(N, L, 'TreeEnd002', mp.outputs['Vector'], keys=('Color', 'Displacement'))
    ec = times(N, L, tuple(1.15 * b for b in base), grey(N, L, e['Color'], 'TreeEnd002', 0.15, 2.0, 1.1))
    c = F._mix(N, L, is_cap, c, ec)
    rough = F._mth(N, L, 'SUBTRACT', 0.88, F._mth(N, L, 'MULTIPLY', wear, 0.28))
    h = F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, t['Displacement']), 0.7), F._mth(N, L, 'MULTIPLY', fib, 0.55))
    h = F._mth(N, L, 'SUBTRACT', h, F._mth(N, L, 'MULTIPLY', chk, 1.1))
    nrm = F._bump(N, L, h, strength=0.75, dist=0.0035)
    if foot is not None:
        zz = F._mth(N, L, 'SUBTRACT', pz, foot)
        n1, n2 = F._nz(N, L, 4.5, detail=6, rough=0.66, stretch=(1, 1, 0.45), vec=P), F._nz(N, L, 17.0, detail=5, rough=0.7, vec=P)
        damp = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, F._mth(N, L, 'SUBTRACT', zz, F._mth(N, L, 'MULTIPLY', n1, 0.55)), -0.10, 0.22))
        c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', damp, 0.62), c, F._mix(N, L, 1.0, c, (0.36, 0.36, 0.33), 'MULTIPLY'))
        # moss climbs from the pad in tongues and islands, higher on the faces that look outward and north; the wood shows between
        lvl = F._mth(N, L, 'SUBTRACT', 1.0, F._mth(N, L, 'DIVIDE', zz, 0.50))
        lvl = F._mth(N, L, 'ADD', lvl, F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'ADD', out, F._mth(N, L, 'MULTIPLY', ny, 0.6)), 0.16))
        lvl = F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'MAXIMUM', lvl, -1.0), 0.25)
        spread = F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', n1, 0.55), F._mth(N, L, 'MULTIPLY', n2, 0.55))
        mk = F._mth(N, L, 'MULTIPLY', F._mask(N, L, F._mth(N, L, 'ADD', spread, lvl), 0.715, 0.775), moss)
        mc, mh = moss_col(N, L, 0.22)
        c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', mk, 0.94), c, mc)
        rough = F._mth(N, L, 'ADD', rough, F._mth(N, L, 'MULTIPLY', mk, 0.10))
        nrm = F._bump(N, L, F._mth(N, L, 'MULTIPLY', mk, F._mth(N, L, 'ADD', mh, 0.5)), strength=0.7, dist=0.005, normal=nrm)
    L.new(c, B.inputs['Base Color'])
    L.new(rough, B.inputs['Roughness'])
    L.new(nrm, B.inputs['Normal'])
    return m


def granite(name, cols=((0.082, 0.068, 0.050), (0.232, 0.192, 0.142)), moss=0.8, foot_moss=0.5):
    """Warm grey-brown granite (the QS01 creek stone, drier): hammered faces with visible crystals, dirt and moss from the joints inward,
    paler and smoother where the way in crosses the floor (wear)."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    ob = N.new('ShaderNodeTexCoord').outputs['Object']
    P, px, py, pz = pos(N, L)
    _, nx, ny, nup = normal(N, L)
    c = F._ramp(N, L, F._nz(N, L, 2.1, detail=8, rough=0.62), [(0.30, cols[0]), (0.70, cols[1])])
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, attr(N, 'tv'), [(0.0, (0.74, 0.74, 0.76)), (0.5, (1, 1, 1)), (1.0, (1.24, 1.18, 1.08))]), 'MULTIPLY')      # each stone its own shade
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, F._nz(N, L, 11.0, detail=8, rough=0.72), [(0.32, (0.60, 0.59, 0.57)), (0.50, (1, 1, 1)), (0.70, (1.30, 1.27, 1.21))]), 'MULTIPLY')
    gr = S.pbr(N, L, 'Granite002B', S.box_vec(N, L, 0.42), box=True, blend=0.2, keys=('Color',))
    c = times(N, L, c, grey(N, L, gr['Color'], 'Granite002B', 0.30, 1.5, 1.05))                                                                     # crystals (scan)
    r1 = S.pbr(N, L, 'Rock001', S.box_vec(N, L, 0.8), box=True, blend=0.3, keys=('Color', 'Displacement'))
    c = times(N, L, c, grey(N, L, r1['Color'], 'Rock001', 0.5, 1.6, 0.7))                                                                           # weather skin (scan)
    pit = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, F._nz(N, L, 46.0, detail=6, rough=0.7), 0.35, 0.43))
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', pit, 0.7), c, (0.022, 0.019, 0.015))
    li = F._mask(N, L, F._nz(N, L, 9.0, detail=8, rough=0.72), 0.625, 0.67)
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', li, 0.40), c, (0.30, 0.30, 0.245))                                                                     # pale lichen
    pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, pt, [(0.43, (0.50, 0.47, 0.43)), (0.495, (1, 1, 1)), (0.52, (1, 1, 1)), (0.60, (1.30, 1.26, 1.18))]), 'MULTIPLY')
    wear = attr(N, 'wear')
    w = F._mth(N, L, 'MULTIPLY', wear, F._mask(N, L, F._nz(N, L, 3.0, detail=4), 0.30, 0.60))
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', w, 0.55), c, F._mix(N, L, 1.0, c, (1.42, 1.38, 1.30), 'MULTIPLY'))
    # rain runs down the side faces; the mason's chisel left short upright strokes there
    side = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, F._mth(N, L, 'ABSOLUTE', nup), 0.3, 0.7))
    chisel = F._mth(N, L, 'MULTIPLY', F._nz(N, L, 1.0, detail=3, rough=0.5, stretch=(62, 62, 9.0), vec=P), side)
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', side, 0.8), c, F._mix(N, L, 1.0, c, F._ramp(N, L, chisel, [(0.36, (0.66, 0.64, 0.61)), (0.50, (1, 1, 1)), (0.64, (1.28, 1.25, 1.18))]), 'MULTIPLY'))
    rain = F._mth(N, L, 'MULTIPLY', F._mask(N, L, F._nz(N, L, 1.0, detail=5, stretch=(9, 9, 1.0), vec=P), 0.52, 0.72), side)
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', rain, 0.6), c, F._mix(N, L, 1.0, c, (0.42, 0.40, 0.36), 'MULTIPLY'))
    # dirt and moss come out of the joints
    ed = attr(N, 'edge')
    n1 = F._nz(N, L, 3.2, detail=6, rough=0.66, vec=P)
    dirt = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, F._mth(N, L, 'ADD', ed, F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', n1, 0.5), 0.05)), 0.006, 0.045))
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', dirt, 0.65), c, (0.082, 0.067, 0.046))
    edge_wet = F._mth(N, L, 'MAXIMUM', F._mask(N, L, F._mth(N, L, 'ABSOLUTE', px), 1.9, 3.0), F._mask(N, L, F._mth(N, L, 'ABSOLUTE', py), 1.5, 2.5))    # under the drip line
    amt = F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', edge_wet, 0.022 * moss), F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', n1, 0.53), 0.26 * moss))
    amt = F._mth(N, L, 'SUBTRACT', amt, F._mth(N, L, 'MULTIPLY', wear, 0.05))
    fine = F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', F._nz(N, L, 28.0, detail=5, rough=0.7, vec=P), 0.5), 0.05)
    top_m = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, F._mth(N, L, 'SUBTRACT', ed, F._mth(N, L, 'ADD', amt, fine)), -0.002, 0.007))
    low = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, F._mth(N, L, 'SUBTRACT', pz, F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', n1, 0.42), 0.9 * foot_moss), F._mth(N, L, 'MULTIPLY', fine, 2.2))), -0.03, 0.02))
    mk = F._mth(N, L, 'MAXIMUM', F._mth(N, L, 'MULTIPLY', top_m, F._mth(N, L, 'SUBTRACT', 1.0, F._mth(N, L, 'MULTIPLY', side, 0.55))), F._mth(N, L, 'MULTIPLY', low, side))
    mc, mh = moss_col(N, L, 0.24)
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', mk, 0.92), c, mc)
    L.new(c, B.inputs['Base Color'])
    L.new(F._mth(N, L, 'ADD', F._mth(N, L, 'SUBTRACT', 0.86, F._mth(N, L, 'MULTIPLY', w, 0.22)), F._mth(N, L, 'MULTIPLY', mk, 0.10)), B.inputs['Roughness'])
    h = F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, r1['Displacement']), 0.8), F._mth(N, L, 'MULTIPLY', F._nz(N, L, 38.0, detail=8, rough=0.72), 0.7))
    h = F._mth(N, L, 'SUBTRACT', h, F._mth(N, L, 'MULTIPLY', pit, 0.4))
    h = F._mth(N, L, 'ADD', h, F._mth(N, L, 'MULTIPLY', chisel, 1.1))
    nrm = F._bump(N, L, h, strength=0.7, dist=0.006)
    L.new(F._bump(N, L, F._mth(N, L, 'MULTIPLY', mk, F._mth(N, L, 'ADD', mh, 0.6)), strength=0.8, dist=0.007, normal=nrm), B.inputs['Normal'])
    return m


def joint_earth(name):
    """What fills the joints and the core of the base: dark earth, half of it under moss."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    t = S.pbr(N, L, 'Ground103', S.box_vec(N, L, 0.7), box=True, blend=0.3)
    c = times(N, L, (0.155, 0.126, 0.088), grey(N, L, t['Color'], 'Ground103', 0.4, 1.8))
    P, px, py, pz = pos(N, L)
    mk = F._mask(N, L, F._nz(N, L, 3.2, detail=6, rough=0.66, vec=P), 0.36, 0.48)
    mc, mh = moss_col(N, L, 0.24)
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', mk, 0.95), c, mc)
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.96
    L.new(F._bump(N, L, F._mth(N, L, 'ADD', S.to_fac(N, L, t['Displacement']), F._mth(N, L, 'MULTIPLY', mk, mh)), strength=0.8, dist=0.008), B.inputs['Normal'])
    return m


def tile(name, moss=1.0, val=1.0):
    """Small grey-fired roof tile: slate grey to brown-grey by the piece, soot in the hollows, pale lichen rings; the POINT attribute
    'moss' says how wet that place on the roof is."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    t = S.pbr(N, L, 'RoofingTiles001', S.box_vec(N, L, 1.1), box=True, blend=0.3)
    g = grey(N, L, t['Color'], 'RoofingTiles001', 0.45, 1.45, 0.45)
    c = times(N, L, tuple(v * val for v in (0.066, 0.061, 0.056)), g)
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, attr(N, 'tv'), [(0.0, (0.56, 0.58, 0.62)), (0.45, (0.95, 0.96, 0.97)), (0.80, (1.28, 1.22, 1.14)), (1.0, (1.60, 1.30, 1.04))]), 'MULTIPLY')
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, F._nz(N, L, 13.0, detail=6, rough=0.68), [(0.34, (0.58, 0.57, 0.56)), (0.64, (1.25, 1.23, 1.20))]), 'MULTIPLY')
    P, px, py, pz = pos(N, L)
    n2 = F._nz(N, L, 26.0, detail=5, rough=0.72, vec=P)
    li = F._mask(N, L, n2, 0.615, 0.675)
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', li, 0.42), c, (0.27, 0.265, 0.225))
    speck = F._mth(N, L, 'ADD', 1.0, F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', F._nz(N, L, 240.0, detail=3), 0.5), 0.9))
    c = times(N, L, c, speck)
    pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']
    c = F._mix(N, L, 0.7, c, F._ramp(N, L, pt, [(0.42, (0.45, 0.44, 0.43)), (0.50, (1, 1, 1)), (0.60, (1.45, 1.42, 1.36))]), 'MULTIPLY')
    ms = attr(N, 'moss')
    mn = F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', F._nz(N, L, 13.0, detail=6, rough=0.70, vec=P), 0.65), F._mth(N, L, 'MULTIPLY', F._nz(N, L, 48.0, detail=4, rough=0.65, vec=P), 0.35))
    mk = F._mask(N, L, F._mth(N, L, 'ADD', mn, F._mth(N, L, 'MULTIPLY', ms, 0.20 * moss)), 0.605, 0.665)
    mc, mh = moss_col(N, L, 0.20, lo=(0.036, 0.032, 0.010), hi=(0.215, 0.165, 0.036))
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', mk, 0.93), c, mc)
    L.new(c, B.inputs['Base Color'])
    L.new(F._mth(N, L, 'ADD', 0.82, F._mth(N, L, 'MULTIPLY', mk, 0.12)), B.inputs['Roughness'])
    h = F._mth(N, L, 'ADD', S.to_fac(N, L, t['Displacement']), F._mth(N, L, 'MULTIPLY', F._nz(N, L, 90.0, detail=5), 0.5))
    nrm = F._bump(N, L, h, strength=0.6, dist=0.003)
    L.new(F._bump(N, L, F._mth(N, L, 'MULTIPLY', mk, F._mth(N, L, 'ADD', mh, 0.5)), strength=0.9, dist=0.008, normal=nrm), B.inputs['Normal'])
    return m


def mortar(name):
    """Lime and clay bed under the ridge and hip tiles, rained dark."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    t = S.pbr(N, L, 'Ground103', S.box_vec(N, L, 0.5), box=True, blend=0.3)
    c = times(N, L, (0.105, 0.096, 0.082), grey(N, L, t['Color'], 'Ground103', 0.4, 1.8))
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, F._nz(N, L, 9.0, detail=6), [(0.35, (0.55, 0.54, 0.52)), (0.65, (1.2, 1.18, 1.14))]), 'MULTIPLY')
    mk = F._mask(N, L, F._nz(N, L, 7.0, detail=6, rough=0.7), 0.52, 0.62)
    mc, mh = moss_col(N, L, 0.20, lo=(0.040, 0.040, 0.010), hi=(0.180, 0.155, 0.034))
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', mk, 0.9), c, mc)
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.93
    L.new(F._bump(N, L, F._mth(N, L, 'ADD', S.to_fac(N, L, t['Displacement']), F._mth(N, L, 'MULTIPLY', mk, mh)), strength=0.8, dist=0.006), B.inputs['Normal'])
    return m


def bamboo(name, base=(0.235, 0.165, 0.088)):
    """Split bamboo of an old blind: straw brown gone grey, the culm's own streaks (scan), each slat its shade."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    b = S.pbr(N, L, 'Bamboo002C', S.uv_vec(N, L, 'GrainUV', scale=(0.5, 2.0), swap=True))
    c = times(N, L, base, grey(N, L, b['Color'], 'Bamboo002C', 0.45, 1.7, 1.0))
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'GrainUV'
    fib = F._nz(N, L, 1.0, detail=5, stretch=(7.0, 420.0, 1.0), vec=uv.outputs['UV'])
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, fib, [(0.32, (0.70, 0.67, 0.62)), (0.65, (1.18, 1.16, 1.12))]), 'MULTIPLY')
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, attr(N, 'tv'), [(0.0, (0.58, 0.55, 0.52)), (0.55, (1, 1, 1)), (1.0, (1.28, 1.24, 1.14))]), 'MULTIPLY')
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, F._nz(N, L, 4.0, detail=5), [(0.35, (0.68, 0.67, 0.66)), (0.62, (1.08, 1.06, 1.02))]), 'MULTIPLY')
    pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, pt, [(0.42, (0.35, 0.32, 0.28)), (0.5, (1, 1, 1))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.72
    L.new(F._bump(N, L, fib, strength=0.4, dist=0.0012), B.inputs['Normal'])
    return m


def hemp(name, base=(0.215, 0.155, 0.085)):
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    r = S.pbr(N, L, 'Rope001', S.uv_vec(N, L, 'GrainUV', scale=(9.0, 9.0)))
    c = times(N, L, base, grey(N, L, r['Color'], 'Rope001', 0.2, 1.7, 1.2))
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, F._nz(N, L, 12.0, detail=4), [(0.35, (0.7, 0.68, 0.65)), (0.65, (1.1, 1.08, 1.04))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.92
    L.new(F._bump(N, L, S.to_fac(N, L, r['Displacement']), strength=0.9, dist=0.003), B.inputs['Normal'])
    return m


def blade(name):
    """Grass and small weeds in the joints: dark at the root, yellowing tips; 'wear' runs 0 at the root to 1 at the tip."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    c = F._ramp(N, L, attr(N, 'wear'), [(0.0, (0.050, 0.055, 0.018)), (0.45, (0.125, 0.160, 0.038)), (1.0, (0.270, 0.260, 0.090))])
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, attr(N, 'tv'), [(0.0, (0.70, 0.78, 0.7)), (0.75, (1.05, 1.0, 0.95)), (1.0, (1.9, 1.3, 1.0))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.7
    return m
