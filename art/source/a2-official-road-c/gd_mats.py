"""Materials of the A2 official-road set (C): old timber, warm granite slabs, small grey roof tiles, bamboo blind, hemp cord, moss.

Photographs give the fine structure (light and dark only, taken round their mean), the colours are ours, and every stain has a place:
rain and moss at the foot of the posts, silver-grey where the weather reaches, soot over the tea stove, moss where the roof stays wet,
paler and smoother where people walk and sit. Scans (ambientCG CC0, 2K, read from workspaces/tooling/textures by qn_scan):
Wood062, TreeEnd002, Granite002B, Rock001, RoofingTiles001, Moss001, Bamboo002C, Rope001, Ground103, Paper001, Metal052C, Plaster007;
Poly Haven CC0, 2K: ClayPlaster (clay_plaster), ThatchAngled (thatch_roof_angled).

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


def age_marks(N, L, uv, k):
    """What years outdoors do to a timber, in its own metres (u along, v round it): knots, and drying cracks a metre long that open and
    close. Returns the UV bent so the grain runs round the knots, and three masks: knot, its dark rim, crack."""
    m = lambda op, *a: F._mth(N, L, op, *a)
    q = N.new('ShaderNodeSeparateXYZ'); L.new(uv, q.inputs[0])
    u, v = q.outputs[0], q.outputs[1]
    su, sv = 1.45, 3.1                                              # one knot, or none, in each 0.7 x 0.32 m
    co = N.new('ShaderNodeCombineXYZ'); L.new(m('MULTIPLY', u, su), co.inputs[0]); L.new(m('MULTIPLY', v, sv), co.inputs[1])
    vo = N.new('ShaderNodeTexVoronoi'); vo.voronoi_dimensions = '2D'; vo.inputs['Scale'].default_value = 1.0
    L.new(co.outputs[0], vo.inputs['Vector'])
    ps = N.new('ShaderNodeSeparateXYZ'); L.new(vo.outputs['Position'], ps.inputs[0])
    rgb = N.new('ShaderNodeSeparateColor'); L.new(vo.outputs['Color'], rgb.inputs[0])
    dv = m('SUBTRACT', v, m('DIVIDE', ps.outputs[1], sv))
    du = m('SUBTRACT', u, m('DIVIDE', ps.outputs[0], su))
    wob = m('MULTIPLY', m('SUBTRACT', F._nz(N, L, 45.0, detail=3, vec=uv), 0.5), 0.008)
    rr = m('ADD', m('SQRT', m('ADD', m('POWER', m('MULTIPLY', du, 0.62), 2.0), m('POWER', dv, 2.0))), wob)
    on = m('GREATER_THAN', rgb.outputs[1], 0.52)
    size = m('MULTIPLY', m('ADD', 0.009, m('MULTIPLY', rgb.outputs[0], 0.011)), on)
    inn = m('SUBTRACT', 1.0, F._mask(N, L, m('SUBTRACT', rr, size), -0.0015, 0.0015))
    inn = m('MULTIPLY', inn, on)
    rim = m('MULTIPLY', m('SUBTRACT', 1.0, F._mask(N, L, m('ABSOLUTE', m('SUBTRACT', rr, size)), 0.0006, 0.0032)), on)
    ring = m('MULTIPLY', m('SUBTRACT', 1.0, F._mask(N, L, m('ABSOLUTE', m('SUBTRACT', rr, m('MULTIPLY', size, 0.52))), 0.0003, 0.0022)), m('MULTIPLY', on, 0.55))
    rim = m('MAXIMUM', rim, ring)
    # the grain flows round: lines near a knot are pushed out sideways
    g = m('MULTIPLY', m('EXPONENT', m('MULTIPLY', m('POWER', m('DIVIDE', rr, m('MAXIMUM', m('MULTIPLY', size, 2.6), 0.001)), 2.0), -1.0)), on)
    v2 = m('SUBTRACT', v, m('MULTIPLY', m('MULTIPLY', dv, g), 0.85))
    cb = N.new('ShaderNodeCombineXYZ'); L.new(u, cb.inputs[0]); L.new(v2, cb.inputs[1])
    bent = cb.outputs[0]
    # cracks: one line in every 0.145 m round the timber, wandering, open here and shut there
    pitch = 0.145
    w1 = m('MULTIPLY', m('SUBTRACT', F._nz(N, L, 1.0, detail=2, stretch=(1.3, 0.4, 1.0), vec=bent), 0.5), 0.105)
    w2 = m('MULTIPLY', m('SUBTRACT', F._nz(N, L, 1.0, detail=4, rough=0.6, stretch=(16.0, 3.0, 1.0), vec=bent), 0.5), 0.011)
    f = m('DIVIDE', m('ADD', v2, m('ADD', w1, w2)), pitch)
    cell = m('FLOOR', f)
    d = m('MULTIPLY', m('ABSOLUTE', m('SUBTRACT', m('SUBTRACT', f, cell), 0.5)), pitch)
    cc = N.new('ShaderNodeCombineXYZ'); L.new(m('MULTIPLY', u, 1.15), cc.inputs[0]); L.new(m('MULTIPLY', cell, 7.31), cc.inputs[1])
    open_ = F._mask(N, L, F._nz(N, L, 1.0, detail=2, vec=cc.outputs[0]), 0.555 - 0.10 * k, 0.70 - 0.08 * k)
    split = N.new('ShaderNodeClamp')
    L.new(m('DIVIDE', m('SUBTRACT', m('MULTIPLY', open_, 0.0036), d), 0.0011), split.inputs[0])
    return bent, inn, rim, split.outputs[0]


def timber(name, base=(0.170, 0.108, 0.062), foot=None, smoke=0.0, weather=0.5, checks=0.9, across=0.55, moss=1.0, open_air=False, top_moss=0.0, carved=False, old=0.0, climb=0.50, ends=1.15):
    """Old squared timber. foot = height (m) of its lower end: rain splash, rot-dark and moss up to about 0.4 m above it.
    open_air: it stands in the open (a signpost, not a shelter's post): every side weathers, the top and the sunny front most; top_moss: 0-1,
    moss in the grain of faces that look up; old: 0-1, long drying cracks and knots the grain runs round; climb: how high (m) moss gets."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'GrainUV'
    uvo = uv.outputs['UV']
    if old:
        uvo, knot, rim, split = age_marks(N, L, uvo, old)
        mp0 = N.new('ShaderNodeMapping'); mp0.inputs['Scale'].default_value = (1 / 1.5, 1 / across, 1)
        L.new(uvo, mp0.inputs['Vector']); vec = mp0.outputs['Vector']
    else:
        vec = S.uv_vec(N, L, 'GrainUV', scale=(1 / 1.5, 1 / across))
    t = S.pbr(N, L, 'Wood062', vec)
    c = times(N, L, base, grey(N, L, t['Color'], 'Wood062', 0.25, 2.2, 1.25))
    fib = F._nz(N, L, 1.0, detail=5, rough=0.62, stretch=(5.0, 130.0, 1.0), vec=uvo)     # single fibres
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, fib, [(0.30, (0.66, 0.64, 0.61)), (0.52, (1.0, 1.0, 1.0)), (0.74, (1.34, 1.32, 1.28))]), 'MULTIPLY')
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, F._nz(N, L, 1.0, detail=5, stretch=(1.1, 9.0, 1.0), vec=uvo),
                                     [(0.30, (0.66, 0.64, 0.62)), (0.55, (1.0, 1.0, 1.0)), (0.75, (1.24, 1.20, 1.14))]), 'MULTIPLY')      # broad bands
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, attr(N, 'tv'), [(0.0, (0.76, 0.75, 0.75)), (0.5, (1, 1, 1)), (1.0, (1.20, 1.16, 1.10))]), 'MULTIPLY')
    P, px, py, pz = pos(N, L)
    _, nx, ny, nz_ = normal(N, L)
    # the weather side: faces that look away from the middle of the shelter, low enough for rain and sun under the eaves
    ln = F._mth(N, L, 'SQRT', F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', px, px), F._mth(N, L, 'MULTIPLY', py, py)))
    out = F._mth(N, L, 'DIVIDE', F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', px, nx), F._mth(N, L, 'MULTIPLY', py, ny)), F._mth(N, L, 'MAXIMUM', ln, 0.2))
    if open_air:
        out = F._mth(N, L, 'ADD', F._mth(N, L, 'ADD', 0.42, F._mth(N, L, 'MULTIPLY', nz_, 0.45)), F._mth(N, L, 'MULTIPLY', ny, -0.18))
    wx = F._mask(N, L, F._mth(N, L, 'ADD', out, F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', F._nz(N, L, 2.6, detail=5), 0.5), 1.6)), 0.05, 0.75)
    if not open_air:
        wx = F._mth(N, L, 'MULTIPLY', wx, F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, pz, 1.5, 3.0)))
    bw = N.new('ShaderNodeRGBToBW'); L.new(c, bw.inputs[0])
    silver = times(N, L, (1.48, 1.34, 1.16), bw.outputs[0])
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', wx, weather), c, silver)
    wear = attr(N, 'wear')
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', wear, 0.8), c, F._mix(N, L, 1.0, c, (1.75, 1.62, 1.42), 'MULTIPLY'))
    if smoke:   # soot that has settled over the tea stove in the middle
        d = F._mth(N, L, 'ADD', ln, F._mth(N, L, 'MULTIPLY', F._nz(N, L, 1.6, detail=4), 0.9))
        k = F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, d, 0.7, 2.6)), smoke)
        c = F._mix(N, L, k, c, F._mix(N, L, 1.0, c, (0.30, 0.27, 0.25), 'MULTIPLY'))
    chk = F._mask(N, L, F._nz(N, L, 1.0, detail=6, rough=0.60, stretch=(1.7, 34.0, 1.0), vec=uvo), 0.605, 0.640)                # drying checks
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', chk, checks), c, (0.016, 0.011, 0.008))
    pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, pt, [(0.42, (0.30, 0.27, 0.25)), (0.485, (1, 1, 1)), (0.53, (1, 1, 1)), (0.60, (1.45, 1.38, 1.28))]), 'MULTIPLY')
    if old:
        c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', knot, 0.80), c, F._mix(N, L, 1.0, c, (0.52, 0.42, 0.34), 'MULTIPLY'))
        c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', rim, 0.85), c, (0.030, 0.020, 0.014))
        c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', split, 0.96), c, (0.010, 0.007, 0.005))
    # end grain
    cap = N.new('ShaderNodeUVMap'); cap.uv_map = 'CapUV'
    cs = N.new('ShaderNodeSeparateXYZ'); L.new(cap.outputs['UV'], cs.inputs[0])
    is_cap = F._mth(N, L, 'GREATER_THAN', cs.outputs[0], -5.0)
    cu, cv, cr = S.log_end_disk('TreeEnd002')
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (cr * 0.96, cr * 0.96, 1); mp.inputs['Location'].default_value = (cu, cv, 0)
    L.new(cap.outputs['UV'], mp.inputs['Vector'])
    e = S.pbr(N, L, 'TreeEnd002', mp.outputs['Vector'], keys=('Color', 'Displacement'))
    ek = tuple(ends * b for b in base)
    if open_air:   # an old cut in the weather: grey and dirty, not fresh wood
        g = sum(base) / 3
        ek = tuple(0.66 * (0.45 * b + 0.55 * g * w) for b, w in zip(base, (1.12, 1.0, 0.86)))
    ec = times(N, L, ek, grey(N, L, e['Color'], 'TreeEnd002', 0.15, 2.0, 1.5 if open_air else 1.1))
    if open_air:
        ec = F._mix(N, L, 1.0, ec, F._ramp(N, L, F._nz(N, L, 22.0, detail=5, vec=P), [(0.35, (0.55, 0.53, 0.50)), (0.62, (1.12, 1.12, 1.12))]), 'MULTIPLY')
    c = F._mix(N, L, is_cap, c, ec)
    rough = F._mth(N, L, 'SUBTRACT', 0.88, F._mth(N, L, 'MULTIPLY', wear, 0.28))
    h = F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, t['Displacement']), 0.7), F._mth(N, L, 'MULTIPLY', fib, 0.55))
    h = F._mth(N, L, 'SUBTRACT', h, F._mth(N, L, 'MULTIPLY', chk, 1.1))
    nrm = F._bump(N, L, h, strength=0.75, dist=0.0035)
    if old:
        nrm = F._bump(N, L, F._mth(N, L, 'SUBTRACT', F._mth(N, L, 'MULTIPLY', knot, 0.25), F._mth(N, L, 'ADD', split, F._mth(N, L, 'MULTIPLY', rim, 0.5))), strength=0.9, dist=0.007, normal=nrm)
    if foot is not None:
        zz = F._mth(N, L, 'SUBTRACT', pz, foot)
        n1, n2 = F._nz(N, L, 4.5, detail=6, rough=0.66, stretch=(1, 1, 0.45), vec=P), F._nz(N, L, 17.0, detail=5, rough=0.7, vec=P)
        damp = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, F._mth(N, L, 'SUBTRACT', zz, F._mth(N, L, 'MULTIPLY', n1, 0.55)), -0.10, 0.22))
        c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', damp, 0.62), c, F._mix(N, L, 1.0, c, (0.36, 0.36, 0.33), 'MULTIPLY'))
        # moss climbs from the pad in tongues and islands, higher on the faces that look outward and north; the wood shows between
        lvl = F._mth(N, L, 'SUBTRACT', 1.0, F._mth(N, L, 'DIVIDE', zz, climb))
        lvl = F._mth(N, L, 'ADD', lvl, F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'ADD', out, F._mth(N, L, 'MULTIPLY', ny, 0.6)), 0.16))
        lvl = F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'MAXIMUM', lvl, -1.0), 0.25)
        spread = F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', n1, 0.55), F._mth(N, L, 'MULTIPLY', n2, 0.55))
        mk = F._mth(N, L, 'MULTIPLY', F._mask(N, L, F._mth(N, L, 'ADD', spread, lvl), 0.715, 0.775), moss)
        mc, mh = moss_col(N, L, 0.22)
        c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', mk, 0.94), c, mc)
        rough = F._mth(N, L, 'ADD', rough, F._mth(N, L, 'MULTIPLY', mk, 0.10))
        nrm = F._bump(N, L, F._mth(N, L, 'MULTIPLY', mk, F._mth(N, L, 'ADD', mh, 0.5)), strength=0.7, dist=0.005, normal=nrm)
    if top_moss:
        n3 = F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', F._nz(N, L, 9.0, detail=6, rough=0.68, vec=P), 0.7), F._mth(N, L, 'MULTIPLY', F._nz(N, L, 40.0, detail=4, vec=P), 0.3))
        tk = F._mth(N, L, 'MULTIPLY', F._mask(N, L, n3, 0.60 - 0.12 * top_moss, 0.66 - 0.12 * top_moss), F._mask(N, L, nz_, 0.35, 0.8))
        tc, th = moss_col(N, L, 0.20)
        c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', tk, 0.9), c, tc)
        nrm = F._bump(N, L, F._mth(N, L, 'MULTIPLY', tk, F._mth(N, L, 'ADD', th, 0.5)), strength=0.7, dist=0.004, normal=nrm)
    if carved:   # attribute 'cut' 0-1: dirt and shade in the bottom of the carving, a paler bruise along its rims
        cut = attr(N, 'cut')
        c = F._mix(N, L, F._mask(N, L, cut, 0.10, 0.75), c, F._mix(N, L, 1.0, c, (0.30, 0.26, 0.22), 'MULTIPLY'))
    L.new(c, B.inputs['Base Color'])
    L.new(rough, B.inputs['Roughness'])
    L.new(nrm, B.inputs['Normal'])
    return m


def granite(name, cols=((0.082, 0.068, 0.050), (0.232, 0.192, 0.142)), moss=0.8, foot_moss=0.5, dressed=True):
    """Warm grey-brown granite (the QS01 creek stone, drier): hammered faces with visible crystals, dirt and moss from the joints inward,
    paler and smoother where the way in crosses the floor (wear). dressed=False: a field stone, no chisel strokes."""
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
    chisel = F._mth(N, L, 'MULTIPLY', F._nz(N, L, 1.0, detail=3, rough=0.5, stretch=(62, 62, 9.0) if dressed else (30, 30, 30), vec=P), side)
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', side, 0.8 if dressed else 0.3), c, F._mix(N, L, 1.0, c, F._ramp(N, L, chisel, [(0.36, (0.66, 0.64, 0.61)), (0.50, (1, 1, 1)), (0.64, (1.28, 1.25, 1.18))]), 'MULTIPLY'))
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
    h = F._mth(N, L, 'ADD', h, F._mth(N, L, 'MULTIPLY', chisel, 1.1 if dressed else 0.4))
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


def paper(name, base=(0.560, 0.445, 0.270)):
    """Old blank handmade paper out in the weather: yellowed, brown along the edges (attribute 'edge', metres to the sheet's own edge), foxed,
    with the tide lines of rain that ran down it. 'tv' = how old the sheet is."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'GrainUV'
    t = S.pbr(N, L, 'Paper001', S.uv_vec(N, L, 'GrainUV', scale=(4.0, 4.0)))
    c = times(N, L, base, grey(N, L, t['Color'], 'Paper001', 0.6, 1.3, 2.0))
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, attr(N, 'tv'), [(0.0, (0.66, 0.60, 0.52)), (0.5, (1, 1, 1)), (1.0, (1.24, 1.27, 1.34))]), 'MULTIPLY')
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, F._nz(N, L, 5.0, detail=6, rough=0.62, vec=uv.outputs['UV']), [(0.32, (0.72, 0.66, 0.57)), (0.55, (1, 1, 1)), (0.75, (1.10, 1.10, 1.09))]), 'MULTIPLY')
    fib = F._nz(N, L, 1.0, detail=4, rough=0.6, stretch=(60.0, 260.0, 1.0), vec=uv.outputs['UV'])      # long fibres of mulberry or bamboo pulp
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, fib, [(0.32, (0.86, 0.83, 0.78)), (0.55, (1, 1, 1)), (0.72, (1.07, 1.06, 1.05))]), 'MULTIPLY')
    run = F._nz(N, L, 1.0, detail=5, rough=0.6, stretch=(14.0, 1.6, 1.0), vec=uv.outputs['UV'])          # rain ran down
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', F._mask(N, L, run, 0.55, 0.66), 0.55), c, F._mix(N, L, 1.0, c, (0.66, 0.55, 0.42), 'MULTIPLY'))
    tide = F._nz(N, L, 3.4, detail=5, rough=0.55, vec=uv.outputs['UV'])                                  # the brown rim a wet patch leaves
    band = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, F._mth(N, L, 'ABSOLUTE', F._mth(N, L, 'SUBTRACT', tide, 0.55)), 0.002, 0.012))
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', band, 0.42), c, F._mix(N, L, 1.0, c, (0.52, 0.40, 0.27), 'MULTIPLY'))
    wet = F._mth(N, L, 'MULTIPLY', F._mask(N, L, tide, 0.548, 0.562), F._mth(N, L, 'ADD', 0.25, F._mth(N, L, 'MULTIPLY', attr(N, 'tv'), 0.45)))      # what was soaked stays darker
    c = F._mix(N, L, wet, c, F._mix(N, L, 1.0, c, (0.66, 0.53, 0.37), 'MULTIPLY'))
    fox = F._mask(N, L, F._nz(N, L, 62.0, detail=3, rough=0.5, vec=uv.outputs['UV']), 0.67, 0.73)
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', fox, 0.5), c, F._mix(N, L, 1.0, c, (0.58, 0.42, 0.28), 'MULTIPLY'))
    e = F._mth(N, L, 'ADD', attr(N, 'edge'), F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', F._nz(N, L, 26.0, detail=5, vec=uv.outputs['UV']), 0.5), 0.030))
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, e, 0.0, 0.032)), 0.62), c, F._mix(N, L, 1.0, c, (0.50, 0.38, 0.26), 'MULTIPLY'))
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.90
    wr = F._nz(N, L, 24.0, detail=5, rough=0.6, vec=uv.outputs['UV'])
    L.new(F._bump(N, L, F._mth(N, L, 'ADD', wr, F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, t['Displacement']), 0.3)), strength=0.45, dist=0.0025), B.inputs['Normal'])
    return m


def iron(name, base=(0.050, 0.045, 0.041)):
    """Hand-forged iron left outside: black scale, hammer marks, rust in the hollows and where water hangs."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    t = S.pbr(N, L, 'Metal052C', S.box_vec(N, L, 0.30), box=True, blend=0.3, keys=('Color', 'Displacement'))
    c = times(N, L, base, grey(N, L, t['Color'], 'Metal052C', 0.3, 1.6, 1.5))
    n = F._nz(N, L, 55.0, detail=6, rough=0.68)
    r = F._mask(N, L, n, 0.47, 0.62)
    rust = F._ramp(N, L, F._nz(N, L, 170.0, detail=4), [(0.30, (0.050, 0.022, 0.010)), (0.72, (0.170, 0.074, 0.030))])
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', r, 0.85), c, rust)
    L.new(c, B.inputs['Base Color'])
    L.new(F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', 1.0, r), 0.75), B.inputs['Metallic'])
    L.new(F._mth(N, L, 'ADD', 0.55, F._mth(N, L, 'MULTIPLY', r, 0.35)), B.inputs['Roughness'])
    L.new(F._bump(N, L, F._mth(N, L, 'ADD', F._nz(N, L, 90.0, detail=3), F._mth(N, L, 'MULTIPLY', r, 0.4)), strength=0.6, dist=0.0015), B.inputs['Normal'])
    return m


# ------------------------------------------------------------------ the terrace farmhouse (GD23): rammed earth, straw, whole bamboo
LIFT_H, BLOCK = 0.37, 1.55                                            # one tamping (m high) and one length of the formwork


def rammed_earth(name, base=(0.440, 0.312, 0.184), lime=(0.760, 0.645, 0.475), footing=0.34, holes=1.74):
    """Tamped earth. GrainUV = metres (along the wall, up). POINT attributes: edge = height counted in tampings (whole numbers are the joints),
    cut = metres sideways from the crack, tv = how much of the old lime wash is left here (0-1), wear = shelter (1 under the porch), moss = damp."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    M = lambda op, *a: F._mth(N, L, op, *a)
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'GrainUV'; uvo = uv.outputs['UV']
    q = N.new('ShaderNodeSeparateXYZ'); L.new(uvo, q.inputs[0]); u, z = q.outputs[0], q.outputs[1]
    P, px, py, pz = pos(N, L)
    nz = lambda s, d=5, r=0.6, st=None, v=None: F._nz(N, L, s, detail=d, rough=r, stretch=st, vec=v or P)
    lz = M('ADD', attr(N, 'edge'), M('ADD', M('MULTIPLY', M('SUBTRACT', nz(11.0, 4), 0.5), 0.13), M('MULTIPLY', M('SUBTRACT', nz(45.0, 3), 0.5), 0.06)))       # no joint is a straight line
    fl = M('FLOOR', lz); fr = M('SUBTRACT', lz, fl)
    bu = M('ADD', M('DIVIDE', u, BLOCK), M('MULTIPLY', fl, 0.381))
    bf = M('FLOOR', bu); bfr = M('SUBTRACT', bu, bf)
    cb = N.new('ShaderNodeCombineXYZ'); L.new(fl, cb.inputs[0]); L.new(bf, cb.inputs[1])
    wn = N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '2D'; L.new(cb.outputs[0], wn.inputs['Vector'])
    t = S.pbr(N, L, 'ClayPlaster', S.box_vec(N, L, 1.3), box=True, blend=0.3, keys=('Color', 'Displacement'))
    g = S.pbr(N, L, 'Ground103', S.box_vec(N, L, 0.95), box=True, blend=0.3, keys=('Color', 'Displacement'))
    td = S.to_fac(N, L, t['Displacement'])
    c = times(N, L, base, grey(N, L, t['Color'], 'ClayPlaster', 0.5, 1.6, 1.6))
    c = times(N, L, c, grey(N, L, g['Color'], 'Ground103', 0.30, 2.0, 1.15))
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, td, [(0.22, (0.64, 0.61, 0.57)), (0.44, (0.97, 0.96, 0.95)), (0.60, (1.06, 1.05, 1.03)), (0.82, (1.26, 1.22, 1.15))]), 'MULTIPLY')      # hollows and ridges the ramming left
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, wn.outputs['Value'], [(0.0, (0.80, 0.78, 0.76)), (0.5, (1, 1, 1)), (1.0, (1.17, 1.13, 1.04))]), 'MULTIPLY')      # each tamping its own soil
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, nz(1.4, 6), [(0.30, (0.74, 0.73, 0.72)), (0.52, (1, 1, 1)), (0.72, (1.20, 1.17, 1.10))]), 'MULTIPLY')
    lam = nz(1.0, 5, 0.62, (1.6, 34.0, 1.0), uvo)                                                                   # thin layers inside a tamping
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, lam, [(0.32, (0.84, 0.83, 0.81)), (0.52, (1, 1, 1)), (0.70, (1.10, 1.09, 1.06))]), 'MULTIPLY')
    fine = nz(60.0, 5, 0.7)
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, fine, [(0.32, (0.84, 0.83, 0.81)), (0.52, (1, 1, 1)), (0.70, (1.12, 1.10, 1.07))]), 'MULTIPLY')
    c = F._mix(N, L, attr(N, 'wear'), c, F._mix(N, L, 1.0, c, (1.30, 1.24, 1.13), 'MULTIPLY'))                         # where no rain gets the earth stays dry and pale
    # gravel in the soil, most of it low in each tamping
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 15.0; L.new(P, vo.inputs['Vector'])
    vc = N.new('ShaderNodeSeparateColor'); L.new(vo.outputs['Color'], vc.inputs[0])
    size = M('MULTIPLY', M('GREATER_THAN', M('SUBTRACT', vc.outputs[0], M('MULTIPLY', fr, 0.22)), 0.60), M('ADD', 0.10, M('MULTIPLY', M('MULTIPLY', vc.outputs[1], vc.outputs[1]), 0.34)))
    pd = M('SUBTRACT', M('ADD', vo.outputs['Distance'], M('ADD', M('MULTIPLY', M('SUBTRACT', nz(38.0, 3), 0.5), 0.30), M('MULTIPLY', M('SUBTRACT', nz(13.0, 2), 0.5), 0.45))), size)
    peb = M('MULTIPLY', M('SUBTRACT', 1.0, F._mask(N, L, pd, -0.05, 0.015)), M('GREATER_THAN', size, 0.05))
    seat = M('MULTIPLY', M('SUBTRACT', 1.0, F._mask(N, L, pd, 0.0, 0.10)), M('GREATER_THAN', size, 0.05))
    c = F._mix(N, L, M('MULTIPLY', seat, 0.55), c, F._mix(N, L, 1.0, c, (0.40, 0.36, 0.31), 'MULTIPLY'))                # the shade each one sits in
    c = F._mix(N, L, M('MULTIPLY', peb, 0.85), c, times(N, L, F._ramp(N, L, vc.outputs[2], [(0.0, (0.150, 0.115, 0.078)), (0.5, (0.290, 0.228, 0.155)), (1.0, (0.440, 0.350, 0.235))]), grey(N, L, g['Color'], 'Ground103', 0.5, 1.6)))
    # chopped straw
    st = None
    for ang, off in ((0.35, 0.0), (-0.6, 3.0), (1.2, 7.0)):
        mp = N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, ang); mp.inputs['Location'].default_value = (off, off, 0); L.new(uvo, mp.inputs['Vector'])
        k = F._mask(N, L, F._nz(N, L, 1.0, detail=2, rough=0.4, stretch=(16.0, 190.0, 1.0), vec=mp.outputs[0]), 0.735, 0.775)
        st = M('MAXIMUM', st, k) if st else k
    c = F._mix(N, L, M('MULTIPLY', st, 0.65), c, (0.480, 0.375, 0.215))
    # joints: the edge between two tampings, open here and pressed shut there, and the upright ends of the formwork
    wob = M('MULTIPLY', M('SUBTRACT', nz(14.0, 5), 0.5), 0.030)
    up = M('ADD', M('MULTIPLY', fr, LIFT_H), wob)                                                                   # above a joint the earth has crumbled back, here a hand high, there hardly
    wd = M('MULTIPLY', M('MAXIMUM', M('SUBTRACT', M('ADD', M('MULTIPLY', nz(1.7, 4), 0.65), M('MULTIPLY', nz(9.0, 4), 0.45)), 0.42), 0.0), 0.26)
    jl = M('MULTIPLY', M('SUBTRACT', 1.0, F._mask(N, L, M('SUBTRACT', up, wd), -0.010, 0.012)), F._mask(N, L, wd, 0.002, 0.014))
    lip = M('SUBTRACT', 1.0, F._mask(N, L, M('SUBTRACT', M('MULTIPLY', M('SUBTRACT', 1.0, fr), LIFT_H), wob), 0.004, 0.024))
    c = F._mix(N, L, M('MULTIPLY', lip, 0.55), c, F._mix(N, L, 1.0, c, (1.42, 1.38, 1.28), 'MULTIPLY'))             # and dust lies on the edge below
    dv = M('ADD', M('MULTIPLY', M('MINIMUM', bfr, M('SUBTRACT', 1.0, bfr)), BLOCK), wob)
    jv = M('MULTIPLY', M('SUBTRACT', 1.0, F._mask(N, L, dv, 0.0, 0.010)), F._mask(N, L, nz(3.1, 4), 0.46, 0.60))
    jt = M('MAXIMUM', jl, M('MULTIPLY', jv, 0.75))
    c = F._mix(N, L, M('MULTIPLY', jt, 0.70), c, F._mix(N, L, 1.0, c, (0.42, 0.37, 0.31), 'MULTIPLY'))
    hol = F._mask(N, L, nz(7.0, 6, 0.68), 0.62, 0.70)                                                               # crumbled spots
    c = F._mix(N, L, M('MULTIPLY', hol, 0.45), c, F._mix(N, L, 1.0, c, (0.62, 0.58, 0.53), 'MULTIPLY'))
    # what is left of an old lime wash
    lw = attr(N, 'tv')
    ln = M('ADD', M('ADD', M('MULTIPLY', F._nz(N, L, 1.0, detail=7, rough=0.66, stretch=(2.9, 1.7, 1.0), vec=uvo), 0.75), M('MULTIPLY', nz(16.0, 5, 0.7), 0.25)), M('MULTIPLY', lw, 0.47))
    lm = F._mask(N, L, ln, 0.735, 0.747)
    pl = S.pbr(N, L, 'Plaster007', S.box_vec(N, L, 0.9), box=True, blend=0.3, keys=('Color', 'Displacement'))
    lc = times(N, L, lime, grey(N, L, pl['Color'], 'Plaster007', 0.55, 1.25, 1.3))
    lc = F._mix(N, L, 1.0, lc, F._ramp(N, L, nz(5.0, 6), [(0.34, (0.72, 0.68, 0.60)), (0.60, (1.04, 1.03, 1.00))]), 'MULTIPLY')
    c = F._mix(N, L, M('MULTIPLY', M('SUBTRACT', F._mask(N, L, ln, 0.712, 0.735), lm), 0.5), c, F._mix(N, L, 1.0, c, (0.50, 0.46, 0.41), 'MULTIPLY'))      # shade under its broken edge
    c = F._mix(N, L, M('MULTIPLY', lm, 0.93), c, lc)
    # rain: streaks where no porch keeps it off, splash and damp from the footing up
    open_ = M('SUBTRACT', 1.0, attr(N, 'wear'))
    run = M('MULTIPLY', F._mask(N, L, nz(1.0, 5, 0.6, (10, 10, 0.75)), 0.50, 0.68), open_)
    c = F._mix(N, L, M('MULTIPLY', run, 0.50), c, F._mix(N, L, 1.0, c, (0.52, 0.49, 0.44), 'MULTIPLY'))
    hh = M('SUBTRACT', pz, footing)
    damp = M('SUBTRACT', 1.0, F._mask(N, L, M('SUBTRACT', hh, M('MULTIPLY', M('SUBTRACT', nz(2.6, 6, 0.64), 0.28), M('ADD', 0.95, M('MULTIPLY', open_, 0.60)))), 0.0, 0.24))
    c = F._mix(N, L, M('MULTIPLY', damp, 0.80), c, F._mix(N, L, 1.0, c, (0.40, 0.375, 0.32), 'MULTIPLY'))
    mk = M('ADD', M('MULTIPLY', nz(5.5, 6, 0.68), 0.7), M('MULTIPLY', nz(24.0, 4, 0.7), 0.3))
    mk = F._mask(N, L, M('SUBTRACT', M('ADD', mk, M('MULTIPLY', open_, 0.06)), M('MULTIPLY', M('MAXIMUM', hh, 0.0), 0.36)), 0.455, 0.535)
    mc, mh = moss_col(N, L, 0.22)
    c = F._mix(N, L, M('MULTIPLY', mk, 0.80), c, mc)
    # the crack from the window's corner
    cr = M('ABSOLUTE', M('ADD', attr(N, 'cut'), M('ADD', M('MULTIPLY', M('SUBTRACT', nz(24.0, 5, 0.7), 0.5), 0.045), M('MULTIPLY', M('SUBTRACT', nz(5.0, 3), 0.5), 0.16))))
    ck = M('SUBTRACT', 1.0, F._mask(N, L, M('SUBTRACT', cr, M('MULTIPLY', M('MAXIMUM', M('SUBTRACT', nz(4.0, 4), 0.34), 0.0), 0.017)), -0.0008, 0.0016))
    c = F._mix(N, L, M('MULTIPLY', ck, 0.95), c, (0.020, 0.014, 0.009))
    # holes the scaffold poles left, one row right round
    sp = 1.21
    hu = M('MULTIPLY', M('SUBTRACT', M('FRACT', M('ADD', M('DIVIDE', u, sp), 0.41)), 0.5), sp)
    hv = M('SUBTRACT', z, holes)
    hr = M('ADD', M('SQRT', M('ADD', M('MULTIPLY', hu, hu), M('MULTIPLY', hv, hv))), M('MULTIPLY', M('SUBTRACT', nz(22.0, 4), 0.5), 0.026))
    hk = M('SUBTRACT', 1.0, F._mask(N, L, hr, 0.027, 0.034))
    rim = M('MULTIPLY', M('SUBTRACT', 1.0, F._mask(N, L, M('SUBTRACT', hr, M('MULTIPLY', M('SUBTRACT', nz(9.0, 4), 0.35), 0.075)), 0.030, 0.042)), M('SUBTRACT', 1.0, hk))      # the edge has crumbled
    c = F._mix(N, L, M('MULTIPLY', rim, 0.65), c, F._mix(N, L, 1.0, c, (0.52, 0.47, 0.41), 'MULTIPLY'))
    deep = F._mask(N, L, M('ADD', hv, M('MULTIPLY', M('SUBTRACT', nz(30.0, 3), 0.5), 0.02)), -0.004, 0.026)                                                     # its roof still catches a little light
    c = F._mix(N, L, hk, c, F._mix(N, L, deep, (0.010, 0.007, 0.005), F._mix(N, L, 1.0, c, (0.26, 0.21, 0.16), 'MULTIPLY')))
    pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, pt, [(0.42, (0.50, 0.47, 0.43)), (0.490, (1, 1, 1)), (0.52, (1, 1, 1)), (0.58, (1.24, 1.20, 1.13))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    L.new(M('SUBTRACT', 0.95, M('MULTIPLY', lm, 0.06)), B.inputs['Roughness'])
    h = M('ADD', M('MULTIPLY', td, 1.5), M('MULTIPLY', S.to_fac(N, L, g['Displacement']), 1.3))
    h = M('ADD', h, M('ADD', M('MULTIPLY', lam, 0.6), M('MULTIPLY', fine, 0.25)))
    h = M('ADD', h, M('SUBTRACT', M('ADD', M('MULTIPLY', peb, 0.65), M('MULTIPLY', lip, 0.4)), M('ADD', M('MULTIPLY', jt, 1.6), M('MULTIPLY', hol, 1.0))))
    h = F._mix(N, L, lm, h, M('ADD', 2.1, M('MULTIPLY', S.to_fac(N, L, pl['Displacement']), 0.35)))
    nrm = F._bump(N, L, h, strength=1.0, dist=0.011)
    nrm = F._bump(N, L, M('SUBTRACT', M('MULTIPLY', mk, mh), M('ADD', ck, M('ADD', M('MULTIPLY', hk, 2.0), M('MULTIPLY', rim, 0.8)))), strength=0.9, dist=0.008, normal=nrm)
    L.new(nrm, B.inputs['Normal'])
    return m


def beaten_earth(name, base=(0.185, 0.132, 0.080)):
    """The porch floor: trodden hard and paler where people walk (wear), dark and mossy at its rim (edge, metres)."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    M = lambda op, *a: F._mth(N, L, op, *a)
    t = S.pbr(N, L, 'Ground103', S.box_vec(N, L, 0.8), box=True, blend=0.3, keys=('Color', 'Displacement'))
    c = times(N, L, base, grey(N, L, t['Color'], 'Ground103', 0.4, 1.8))
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, F._nz(N, L, 2.2, detail=6), [(0.32, (0.68, 0.67, 0.66)), (0.66, (1.20, 1.18, 1.14))]), 'MULTIPLY')
    c = F._mix(N, L, M('MULTIPLY', attr(N, 'wear'), 0.7), c, F._mix(N, L, 1.0, c, (1.45, 1.40, 1.32), 'MULTIPLY'))
    mk = F._mask(N, L, M('SUBTRACT', F._nz(N, L, 6.0, detail=6, rough=0.68), M('MULTIPLY', attr(N, 'edge'), 0.95)), 0.33, 0.42)
    mc, mh = moss_col(N, L, 0.22)
    c = F._mix(N, L, M('MULTIPLY', mk, 0.85), c, mc)
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.95
    L.new(F._bump(N, L, M('ADD', S.to_fac(N, L, t['Displacement']), M('MULTIPLY', mk, mh)), strength=0.7, dist=0.007), B.inputs['Normal'])
    return m


def thatch(name, moss=1.0, val=1.0):
    """Rice straw on a roof, from the scan of a real one (single straws, light and dark), in our colours. GrainUV = metres (along the straw,
    across). POINT attributes: tv 0 old and grey .. 1 new and golden, wear = 0 where the bundle lies under others .. 1 at its cut end,
    edge = metres to the bundle's side, moss 0-1."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    M = lambda op, *a: F._mth(N, L, op, *a)
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'GrainUV'; uvo = uv.outputs['UV']
    t = S.pbr(N, L, 'ThatchAngled', S.uv_vec(N, L, 'GrainUV', scale=(1 / 0.54, 1 / 0.54), swap=True), keys=('Color', 'Displacement'))
    c = F._ramp(N, L, attr(N, 'tv'), [(0.0, tuple(val * v for v in (0.195, 0.157, 0.112))), (0.40, tuple(val * v for v in (0.325, 0.261, 0.182))), (0.72, tuple(val * v for v in (0.390, 0.296, 0.172))), (1.0, tuple(val * v for v in (0.520, 0.365, 0.165)))])
    c = times(N, L, c, grey(N, L, t['Color'], 'ThatchAngled', 0.14, 2.3, 1.15))
    one = F._nz(N, L, 1.0, detail=4, rough=0.55, stretch=(2.4, 230.0, 1.0), vec=uvo)                                 # straw by straw
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, one, [(0.30, (0.80, 0.79, 0.77)), (0.50, (1, 1, 1)), (0.68, (1.18, 1.15, 1.09))]), 'MULTIPLY')
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, S.to_fac(N, L, t['Displacement']), [(0.40, (0.16, 0.14, 0.12)), (0.54, (0.62, 0.60, 0.57)), (0.64, (1.0, 1.0, 1.0)), (0.80, (1.30, 1.27, 1.20))]), 'MULTIPLY')
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, F._nz(N, L, 1.0, detail=5, stretch=(3.0, 26.0, 1.0), vec=uvo), [(0.32, (0.68, 0.67, 0.66)), (0.62, (1.16, 1.14, 1.10))]), 'MULTIPLY')
    w = attr(N, 'wear')
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, w, [(0.0, (0.30, 0.27, 0.24)), (0.48, (0.46, 0.43, 0.40)), (0.72, (0.92, 0.91, 0.90)), (0.90, (1.10, 1.09, 1.07)), (1.0, (1.28, 1.22, 1.12))]), 'MULTIPLY')
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, M('MULTIPLY', attr(N, 'edge'), 50.0), [(0.0, (0.60, 0.58, 0.56)), (0.7, (1, 1, 1))]), 'MULTIPLY')
    mk = M('ADD', M('MULTIPLY', F._nz(N, L, 20.0, detail=5, rough=0.7), 0.6), M('MULTIPLY', S.to_fac(N, L, t['Displacement']), 0.25))
    mk = F._mask(N, L, M('ADD', mk, M('MULTIPLY', attr(N, 'moss'), 0.26 * moss)), 0.605, 0.70)
    mc, mh = moss_col(N, L, 0.18, lo=(0.036, 0.038, 0.010), hi=(0.170, 0.165, 0.036))
    c = F._mix(N, L, M('MULTIPLY', mk, 0.88), c, mc)
    L.new(c, B.inputs['Base Color'])
    L.new(M('ADD', 0.80, M('MULTIPLY', mk, 0.15)), B.inputs['Roughness'])
    h = M('ADD', S.to_fac(N, L, t['Displacement']), M('MULTIPLY', one, 0.45))
    nrm = F._bump(N, L, h, strength=1.0, dist=0.012)
    L.new(F._bump(N, L, M('MULTIPLY', mk, M('ADD', mh, 0.4)), strength=0.7, dist=0.005, normal=nrm), B.inputs['Normal'])
    return m


def culm(name, base=(0.300, 0.222, 0.118)):
    """Whole bamboo poles, dry for years: tan gone grey on top, fine streaks along, a dark line and a pale bloom at every node ('cut' 0-1)."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    M = lambda op, *a: F._mth(N, L, op, *a)
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'GrainUV'; uvo = uv.outputs['UV']
    b = S.pbr(N, L, 'Bamboo002C', S.uv_vec(N, L, 'GrainUV', scale=(0.35, 5.0), swap=True), keys=('Color',))
    c = times(N, L, base, grey(N, L, b['Color'], 'Bamboo002C', 0.6, 1.4, 0.7))
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, attr(N, 'tv'), [(0.0, (0.60, 0.58, 0.56)), (0.5, (1, 1, 1)), (1.0, (1.30, 1.24, 1.10))]), 'MULTIPLY')
    fib = F._nz(N, L, 1.0, detail=5, stretch=(2.5, 300.0, 1.0), vec=uvo)
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, fib, [(0.32, (0.74, 0.71, 0.66)), (0.52, (1, 1, 1)), (0.70, (1.18, 1.16, 1.11))]), 'MULTIPLY')
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, F._nz(N, L, 9.0, detail=6, rough=0.66), [(0.34, (0.62, 0.60, 0.57)), (0.58, (1.04, 1.03, 1.01))]), 'MULTIPLY')
    _, nx, ny, nu = normal(N, L)
    bw = N.new('ShaderNodeRGBToBW'); L.new(c, bw.inputs[0])
    up = M('MULTIPLY', F._mask(N, L, M('ADD', nu, M('MULTIPLY', M('SUBTRACT', F._nz(N, L, 6.0, detail=5), 0.5), 1.2)), 0.1, 0.9), 0.60)
    c = F._mix(N, L, up, c, times(N, L, (1.22, 1.12, 0.98), bw.outputs[0]))
    nd = attr(N, 'cut')
    c = F._mix(N, L, M('MULTIPLY', F._mask(N, L, nd, 0.02, 0.45), 0.35), c, F._mix(N, L, 1.0, c, (1.45, 1.42, 1.32), 'MULTIPLY'))
    c = F._mix(N, L, M('MULTIPLY', F._mask(N, L, nd, 0.72, 0.95), 0.80), c, F._mix(N, L, 1.0, c, (0.24, 0.19, 0.14), 'MULTIPLY'))
    mould = F._mask(N, L, F._nz(N, L, 38.0, detail=5, rough=0.7), 0.60, 0.70)
    c = F._mix(N, L, M('MULTIPLY', mould, 0.45), c, (0.060, 0.050, 0.038))
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.62
    L.new(F._bump(N, L, fib, strength=0.35, dist=0.0012), B.inputs['Normal'])
    return m
