"""Materials of the A2 official-road set (C): old timber, warm granite slabs, small grey roof tiles, bamboo blind, hemp cord, moss.

Photographs give the fine structure (light and dark only, taken round their mean), the colours are ours, and every stain has a place:
rain and moss at the foot of the posts, silver-grey where the weather reaches, soot over the tea stove, moss where the roof stays wet,
paler and smoother where people walk and sit. Scans (ambientCG CC0, 2K, read from workspaces/tooling/textures by qn_scan):
Wood062, TreeEnd002, Granite002B, Rock001, RoofingTiles001, Moss001, Bamboo002C, Rope001, Ground103, Paper001, Metal052C, Plaster007;
Poly Haven CC0, 2K: ClayPlaster (clay_plaster), ThatchAngled (thatch_roof_angled), RoughLinen (rough_linen),
WornRock (worn_rock_natural_01), BrownMud (brown_mud_02).

Mesh data the materials read: UV 'GrainUV' (metres, u along the piece), UV 'CapUV' (end grain, -9 elsewhere), POINT attributes
tv (shade of the piece), wear (0-1), edge (metres to the slab's edge), moss (0-1, tiles).
"""
from math import cos, sin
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


def age_marks(N, L, uv, k, few=0.52):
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
    on = m('GREATER_THAN', rgb.outputs[1], few)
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


def timber(name, base=(0.170, 0.108, 0.062), foot=None, smoke=0.0, weather=0.5, checks=0.9, across=0.55, moss=1.0, open_air=False, top_moss=0.0, carved=False, old=0.0, climb=0.50, ends=1.15, few=0.52, bowls=0.0, rings=0.0, along=1.5, gash=(), joints=(), grime=0.0):
    """Old squared timber. foot = height (m) of its lower end: rain splash, rot-dark and moss up to about 0.4 m above it.
    open_air: it stands in the open (a signpost, not a shelter's post): every side weathers, the top and the sunny front most; top_moss: 0-1,
    moss in the grain of faces that look up; old: 0-1, long drying cracks and knots the grain runs round; climb: how high (m) moss gets;
    few: 0-1, the share of places without a knot; bowls: 0-1, rings and spills that tea bowls left on faces that look up;
    rings: 0-1, how plainly growth rings and drying cracks show on the sawn ends; along: metres of wood in one length of the scan;
    gash: (x0, y0, x1, y1, width, z) cracks seen from above, open at the first point and closed at the second, down the end face to z;
    joints: (x, y, half width, half depth, turn) of tenons that come out on top: a dark line round each; grime: 0-1, dirt worked into it."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'GrainUV'
    uvo = uv.outputs['UV']
    if old:
        uvo, knot, rim, split = age_marks(N, L, uvo, old, few)
        mp0 = N.new('ShaderNodeMapping'); mp0.inputs['Scale'].default_value = (1 / along, 1 / across, 1)
        L.new(uvo, mp0.inputs['Vector']); vec = mp0.outputs['Vector']
    else:
        vec = S.uv_vec(N, L, 'GrainUV', scale=(1 / along, 1 / across))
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
    if bowls:
        cq = N.new('ShaderNodeCombineXYZ'); L.new(px, cq.inputs[0]); L.new(py, cq.inputs[1])
        r_ = 0.0
        for k_, (sc, off) in enumerate(((4.6, 0.0), (3.7, 5.3))):
            mv = N.new('ShaderNodeVectorMath'); mv.operation = 'ADD'; L.new(cq.outputs[0], mv.inputs[0]); mv.inputs[1].default_value = (off, off * .7, 0)
            vo = N.new('ShaderNodeTexVoronoi'); vo.voronoi_dimensions = '2D'; vo.inputs['Scale'].default_value = sc; L.new(mv.outputs[0], vo.inputs['Vector'])
            cc = N.new('ShaderNodeSeparateColor'); L.new(vo.outputs['Color'], cc.inputs[0])
            dd = F._mth(N, L, 'DIVIDE', vo.outputs['Distance'], sc)
            dd = F._mth(N, L, 'SUBTRACT', dd, F._mth(N, L, 'ADD', 0.027, F._mth(N, L, 'MULTIPLY', cc.outputs[1], 0.012)))
            rg = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, F._mth(N, L, 'ABSOLUTE', dd), 0.0006, 0.0026))
            ins = F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, dd, -0.004, 0.001)), 0.28)
            rg = F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'MAXIMUM', rg, ins), F._mth(N, L, 'GREATER_THAN', cc.outputs[0], 0.52))
            r_ = F._mth(N, L, 'MAXIMUM', rg, r_)
        r_ = F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'MULTIPLY', r_, F._mask(N, L, F._nz(N, L, 21.0, detail=4, vec=P), 0.36, 0.58)), F._mask(N, L, nz_, 0.7, 0.95))
        spill = F._mth(N, L, 'MULTIPLY', F._mask(N, L, F._nz(N, L, 3.3, detail=5, vec=P), 0.56, 0.64), F._mask(N, L, nz_, 0.7, 0.95))
        c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', spill, 0.34 * bowls), c, F._mix(N, L, 1.0, c, (0.52, 0.45, 0.38), 'MULTIPLY'))
        c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', r_, 0.62 * bowls), c, F._mix(N, L, 1.0, c, (0.40, 0.31, 0.23), 'MULTIPLY'))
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
    ec = times(N, L, ek, grey(N, L, e['Color'], 'TreeEnd002', 0.15 - 0.03 * rings, 2.0 - 0.75 * rings, (1.5 if open_air else 1.1) + 1.7 * rings))
    if open_air:
        ec = F._mix(N, L, 1.0, ec, F._ramp(N, L, F._nz(N, L, 22.0, detail=5, vec=P), [(0.35, (0.55, 0.53, 0.50)), (0.62, (1.12, 1.12, 1.12))]), 'MULTIPLY')
    if rings:
        ec = F._mix(N, L, rings, ec, F._mix(N, L, 1.0, ec, (0.86, 0.72, 0.56), 'MULTIPLY'))
        # cracks run out from the heart, some open, some not
        nm = N.new('ShaderNodeVectorMath'); nm.operation = 'NORMALIZE'; L.new(cap.outputs['UV'], nm.inputs[0])
        ln_ = N.new('ShaderNodeVectorMath'); ln_.operation = 'LENGTH'; L.new(cap.outputs['UV'], ln_.inputs[0])
        k1 = F._mth(N, L, 'ABSOLUTE', F._mth(N, L, 'SUBTRACT', F._nz(N, L, 5.0, detail=3, rough=0.55, vec=nm.outputs[0]), 0.5))
        gate = F._mask(N, L, F._nz(N, L, 9.0, detail=2, vec=P), 0.40, 0.58)
        k1 = F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, k1, 0.004, 0.018)), F._mth(N, L, 'MULTIPLY', gate, F._mask(N, L, ln_.outputs['Value'], 0.06, 0.22)))
        ec = F._mix(N, L, F._mth(N, L, 'MULTIPLY', k1, 0.80 * rings), ec, F._mix(N, L, 1.0, ec, (0.22, 0.19, 0.16), 'MULTIPLY'))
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
    if grime:
        g_ = F._ramp(N, L, F._nz(N, L, 15.0, detail=7, rough=0.70, vec=P), [(0.36, (1 - 0.62 * grime, 1 - 0.64 * grime, 1 - 0.66 * grime)), (0.52, (1, 1, 1)), (0.68, (1 + 0.34 * grime, 1 + 0.26 * grime, 1 + 0.12 * grime))])
        c = F._mix(N, L, 1.0, c, g_, 'MULTIPLY')
    mm = lambda op, *a: F._mth(N, L, op, *a)
    dent = None
    for x0, y0, x1, y1, w_, z_ in gash:
        ln_g = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
        ux, uy = (x1 - x0) / ln_g, (y1 - y0) / ln_g
        dx, dy = mm('SUBTRACT', px, x0), mm('SUBTRACT', py, y0)
        t_ = mm('DIVIDE', mm('ADD', mm('MULTIPLY', dx, ux), mm('MULTIPLY', dy, uy)), ln_g)
        cx = N.new('ShaderNodeCombineXYZ'); L.new(t_, cx.inputs[0]); cx.inputs[1].default_value = 3.7
        way = mm('ADD', mm('MULTIPLY', mm('SUBTRACT', F._nz(N, L, 3.0, detail=2, vec=cx.outputs[0]), 0.5), 0.022), mm('MULTIPLY', mm('SUBTRACT', F._nz(N, L, 26.0, detail=3, rough=0.6, vec=cx.outputs[0]), 0.5), 0.0034))
        off = mm('ABSOLUTE', mm('SUBTRACT', mm('SUBTRACT', mm('MULTIPLY', dy, ux), mm('MULTIPLY', dx, uy)), way))
        half = mm('MULTIPLY', mm('POWER', mm('MAXIMUM', mm('SUBTRACT', 1.0, mm('MAXIMUM', t_, 0.0)), 0.0), 0.75), w_ / 2)
        half = mm('MULTIPLY', half, F._mask(N, L, pz, z_, z_ + 0.012))
        k_ = N.new('ShaderNodeClamp'); L.new(mm('DIVIDE', mm('SUBTRACT', half, off), 0.0006), k_.inputs[0])
        lip = mm('MULTIPLY', mm('SUBTRACT', 1.0, F._mask(N, L, mm('SUBTRACT', off, half), 0.0004, 0.0042)), F._mask(N, L, half, 0.0, w_ * 0.2))
        c = F._mix(N, L, mm('MULTIPLY', lip, 0.55), c, F._mix(N, L, 1.0, c, (0.45, 0.40, 0.36), 'MULTIPLY'))
        c = F._mix(N, L, k_.outputs[0], c, (0.007, 0.005, 0.004))
        dent = k_.outputs[0] if dent is None else mm('MAXIMUM', dent, k_.outputs[0])
    for x0, y0, a_, b_, tw in joints:
        ca, sa = cos(tw), sin(tw)
        dx, dy = mm('SUBTRACT', px, x0), mm('SUBTRACT', py, y0)
        ex = mm('SUBTRACT', mm('ABSOLUTE', mm('ADD', mm('MULTIPLY', dx, ca), mm('MULTIPLY', dy, sa))), a_)
        ey = mm('SUBTRACT', mm('ABSOLUTE', mm('SUBTRACT', mm('MULTIPLY', dy, ca), mm('MULTIPLY', dx, sa))), b_)
        o_ = mm('MULTIPLY', mm('SUBTRACT', 1.0, F._mask(N, L, mm('MAXIMUM', ex, ey), 0.0010, 0.0028)), F._mask(N, L, nz_, 0.5, 0.8))
        c = F._mix(N, L, mm('MULTIPLY', o_, 0.92), c, (0.012, 0.008, 0.006))
        dent = o_ if dent is None else mm('MAXIMUM', dent, o_)
    if dent is not None:
        nrm = F._bump(N, L, mm('MULTIPLY', dent, -1.0), strength=1.0, dist=0.006, normal=nrm)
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


def worn_slab(name, cols=((0.172, 0.128, 0.084), (0.388, 0.293, 0.193))):
    """An old road slab: the weathered face of the scan (WornRock) with granite crystals, bleached and smoothed where people tread (wear),
    dark at the rim, soil washed on from the joints, moss on the rim, a few rosettes of lichen; in a wheel groove (cut) rubbed smooth and muddy.
    GrainUV is each slab's own turn and offset on the scans."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    P, px, py, pz = pos(N, L)
    mth = lambda op, a, b=None: F._mth(N, L, op, a, b)
    mul = lambda c, f: F._mix(N, L, 1.0, c, f, 'MULTIPLY')
    c = F._ramp(N, L, F._nz(N, L, 2.3, detail=7, rough=0.62), [(0.30, cols[0]), (0.70, cols[1])])
    c = mul(c, F._ramp(N, L, attr(N, 'tv'), [(0.0, (0.80, 0.82, 0.86)), (0.5, (1, 1, 1)), (1.0, (1.20, 1.12, 1.00))]))                   # each stone its own shade
    w = S.pbr(N, L, 'WornRock', S.uv_vec(N, L, scale=(0.95, 0.95)))
    c = times(N, L, c, grey(N, L, w['Color'], 'WornRock', 0.45, 1.7, 1.35))                                                             # weathered face (scan, light and dark)
    warm = F._mask(N, L, F._nz(N, L, 5.0, detail=7, rough=0.74), 0.50, 0.66)
    c = F._mix(N, L, mth('MULTIPLY', warm, 0.65), c, mul(c, (1.48, 1.14, 0.64)))                                                         # rusty patches
    g = S.pbr(N, L, 'Granite002B', S.uv_vec(N, L, scale=(2.6, 2.6)), keys=('Color',))
    c = times(N, L, c, grey(N, L, g['Color'], 'Granite002B', 0.45, 1.4, 0.55))                                                          # crystals (scan)
    c = mul(c, F._ramp(N, L, F._nz(N, L, 21.0, detail=7, rough=0.72), [(0.33, (0.86, 0.85, 0.83)), (0.50, (1, 1, 1)), (0.68, (1.10, 1.09, 1.06))]))
    # grains 3-6 mm across with clean edges, dark mica and pale quartz: fine enough to look like stone, big enough to survive the atlas
    gr = F._nz(N, L, 115.0, detail=1.5, rough=0.5)
    c = F._mix(N, L, mth('MULTIPLY', mth('SUBTRACT', 1.0, F._mask(N, L, gr, 0.335, 0.365)), 0.62), c, mul(c, (0.48, 0.46, 0.44)))
    c = F._mix(N, L, mth('MULTIPLY', F._mask(N, L, gr, 0.640, 0.670), 0.60), c, mul(c, (1.42, 1.38, 1.30)))
    wear, ed, cut = attr(N, 'wear'), attr(N, 'edge'), attr(N, 'cut')
    tread = mth('MULTIPLY', wear, F._mask(N, L, F._nz(N, L, 3.4, detail=5), 0.28, 0.62))
    c = F._mix(N, L, mth('MULTIPLY', tread, 0.75), c, mul(c, (1.50, 1.37, 1.18)))
    n1 = F._nz(N, L, 6.0, detail=7, rough=0.68)
    n2 = F._nz(N, L, 24.0, detail=5, rough=0.7)
    shade = mth('SUBTRACT', 1.0, F._mask(N, L, mth('ADD', ed, mth('MULTIPLY', mth('SUBTRACT', n1, 0.5), 0.09)), 0.0, 0.085))
    c = F._mix(N, L, mth('MULTIPLY', shade, 0.72), c, mul(c, (0.56, 0.54, 0.51)))                                                       # the rim never dries, nobody steps on it
    pit = mth('SUBTRACT', 1.0, F._mask(N, L, F._nz(N, L, 44.0, detail=3, rough=0.6), 0.315, 0.350))
    c = F._mix(N, L, mth('MULTIPLY', pit, 0.72), c, (0.050, 0.041, 0.030))
    # flakes have come off the face in thin layers: ledges a millimetre high, dirt under each
    ly = F._nz(N, L, 5.0, detail=3.2, rough=0.55)
    steps = [F._mask(N, L, ly, a, a + 0.007) for a in (0.40, 0.505, 0.60)]
    layer = mth('ADD', mth('ADD', steps[0], steps[1]), steps[2])
    under = mth('MAXIMUM', mth('MAXIMUM', *[mth('SUBTRACT', F._mask(N, L, ly, a - 0.012, a), s) for a, s in zip((0.40, 0.505), steps)]), mth('SUBTRACT', F._mask(N, L, ly, 0.588, 0.60), steps[2]))
    under = mth('MULTIPLY', under, F._mask(N, L, F._nz(N, L, 3.1, detail=4), 0.42, 0.56))                                               # worn away again in places
    c = F._mix(N, L, mth('MULTIPLY', under, 0.66), c, mul(c, (0.42, 0.39, 0.35)))
    # and a few hairline cracks run across it
    wob = N.new('ShaderNodeVectorMath'); wob.operation = 'ADD'
    wn = N.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 7.0; wn.inputs['Detail'].default_value = 5
    sc = N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs['Scale'].default_value = 0.16
    gv = S.uv_vec(N, L)
    L.new(gv, wn.inputs['Vector']); L.new(wn.outputs['Color'], sc.inputs[0]); L.new(gv, wob.inputs[0]); L.new(sc.outputs[0], wob.inputs[1])
    cv = N.new('ShaderNodeTexVoronoi'); cv.feature = 'DISTANCE_TO_EDGE'; cv.inputs['Scale'].default_value = 0.95
    L.new(wob.outputs[0], cv.inputs['Vector'])
    hair = mth('MULTIPLY', mth('SUBTRACT', 1.0, F._mask(N, L, cv.outputs['Distance'], 0.0008, 0.0026)), F._mask(N, L, F._nz(N, L, 1.6, detail=2), 0.52, 0.58))
    c = F._mix(N, L, mth('MULTIPLY', hair, 0.85), c, (0.040, 0.032, 0.023))
    dirt = mth('SUBTRACT', 1.0, F._mask(N, L, mth('ADD', ed, mth('MULTIPLY', mth('SUBTRACT', n1, 0.46), 0.085)), 0.000, 0.018))
    dirt = mth('MAXIMUM', dirt, mth('MULTIPLY', cut, F._mask(N, L, n1, 0.44, 0.62)))
    c = F._mix(N, L, mth('MULTIPLY', dirt, 0.70), c, times(N, L, (0.150, 0.105, 0.066), mth('ADD', 0.55, mth('MULTIPLY', n2, 0.9))))     # soil washed on
    # lichen: round rosettes, pale grey-green, on few slabs
    v = N.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 10.5; v.inputs['Randomness'].default_value = 1.0
    L.new(N.new('ShaderNodeTexCoord').outputs['Object'], v.inputs['Vector'])
    rnd = N.new('ShaderNodeSeparateColor'); L.new(v.outputs['Color'], rnd.inputs['Color'])
    rad = mth('SUBTRACT', mth('MULTIPLY', rnd.outputs[1], 0.30), mth('MULTIPLY', mth('SUBTRACT', n2, 0.35), 0.30))
    inr = mth('SUBTRACT', rad, v.outputs['Distance'])
    li = mth('MULTIPLY', F._mask(N, L, inr, 0.0, 0.02), F._mask(N, L, rnd.outputs[0], 0.66, 0.68))
    li = mth('MULTIPLY', li, F._mask(N, L, F._nz(N, L, 1.5, detail=3), 0.36, 0.44))                                                    # they keep together: some stones have several, most none
    li = mth('MULTIPLY', li, mth('MAXIMUM', F._mask(N, L, F._nz(N, L, 85.0, detail=3, rough=0.6), 0.44, 0.52), mth('SUBTRACT', 1.0, F._mask(N, L, inr, 0.02, 0.05))))
    li = mth('MULTIPLY', li, mth('SUBTRACT', 1.0, F._mask(N, L, wear, 0.60, 0.95)))
    c = F._mix(N, L, mth('MULTIPLY', li, 0.72), c, F._mix(N, L, F._mask(N, L, inr, 0.0, 0.07), (0.540, 0.490, 0.345), (0.400, 0.366, 0.250)))
    # moss creeps in from the joints
    reach = mth('ADD', mth('MULTIPLY', mth('SUBTRACT', F._nz(N, L, 2.6, detail=5, rough=0.62), 0.50), 0.26), mth('MULTIPLY', mth('SUBTRACT', attr(N, 'moss'), 0.44), 0.055))
    reach = mth('ADD', reach, mth('MULTIPLY', mth('SUBTRACT', n2, 0.5), 0.045))
    mk = mth('MULTIPLY', mth('SUBTRACT', 1.0, F._mask(N, L, mth('SUBTRACT', ed, reach), -0.004, 0.008)), mth('SUBTRACT', 1.0, F._mask(N, L, mth('MAXIMUM', wear, cut), 0.30, 0.60)))
    mc, mh = moss_col(N, L, 0.22, (0.026, 0.029, 0.008), (0.108, 0.106, 0.026))
    mk = mth('MULTIPLY', mk, F._mask(N, L, F._nz(N, L, 13.0, detail=6, rough=0.7), 0.36, 0.56))                                            # thin, broken by bare stone
    c = F._mix(N, L, mth('MULTIPLY', mk, 0.92), c, mc)
    L.new(c, B.inputs['Base Color'])
    r = mth('ADD', mth('SUBTRACT', 0.88, mth('MULTIPLY', mth('MAXIMUM', tread, mth('MULTIPLY', cut, 0.9)), 0.24)), mth('MULTIPLY', mth('MAXIMUM', mk, dirt), 0.10))
    L.new(F._mth(N, L, 'MINIMUM', r, 0.97), B.inputs['Roughness'])
    h = mth('ADD', mth('MULTIPLY', S.to_fac(N, L, w['Displacement']), 2.2), mth('MULTIPLY', grey(N, L, w['Color'], 'WornRock', 0.4, 1.7), 0.42))
    h = mth('ADD', h, mth('MULTIPLY', F._nz(N, L, 38.0, detail=2.5, rough=0.55), 0.80))                                                 # nothing finer than the atlas can hold
    h = mth('ADD', h, mth('MULTIPLY', layer, 0.24))
    rough_rim = mth('SUBTRACT', 1.0, F._mask(N, L, mth('ADD', ed, mth('MULTIPLY', mth('SUBTRACT', n1, 0.5), 0.05)), 0.008, 0.030))      # broken, not rubbed
    h = mth('ADD', h, mth('MULTIPLY', rough_rim, mth('MULTIPLY', F._nz(N, L, 19.0, detail=4, rough=0.6), 1.6)))
    h = mth('SUBTRACT', h, mth('ADD', mth('MULTIPLY', pit, 0.35), mth('MULTIPLY', hair, 0.60)))
    nrm = F._bump(N, L, mth('MULTIPLY', h, mth('SUBTRACT', 1.0, mth('MULTIPLY', mth('MAXIMUM', tread, cut), 0.35))), strength=0.90, dist=0.0065)
    L.new(F._bump(N, L, mth('MULTIPLY', mk, mth('ADD', mh, 0.6)), strength=0.8, dist=0.006, normal=nrm), B.inputs['Normal'])
    return m


def road_soil(name, base=(0.214, 0.143, 0.084), open_road=False):
    """The road's own soil, trodden into the joints: the mud scan the scene's roads are made of (brown_mud_02), damp and darker close to the
    stones, thin moss where nobody treads, pressed smooth and damp in a wheel track (wear)."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    mth = lambda op, a, b=None: F._mth(N, L, op, a, b)
    mul = lambda c, f: F._mix(N, L, 1.0, c, f, 'MULTIPLY')
    t = S.pbr(N, L, 'BrownMud', S.box_vec(N, L, 1.3), box=True, blend=0.2)
    if open_road:                                                 # a whole plain of it: a second, turned copy hides the repeat
        mp = N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, 0.9); mp.inputs['Scale'].default_value = (0.61, 0.61, 0.61)
        L.new(N.new('ShaderNodeTexCoord').outputs['Object'], mp.inputs['Vector'])
        t2, k2 = S.pbr(N, L, 'BrownMud', mp.outputs['Vector']), F._mask(N, L, F._nz(N, L, 1.1, detail=5), 0.42, 0.56)
        t = {k: F._mix(N, L, k2, t[k], t2[k]) for k in t}
    c = times(N, L, base, grey(N, L, t['Color'], 'BrownMud', 0.45, 2.0, 0.85))
    c = mul(c, F._ramp(N, L, F._nz(N, L, 3.2, detail=6, rough=0.65), [(0.32, (0.80, 0.77, 0.74)), (0.50, (1, 1, 1)), (0.70, (1.16, 1.14, 1.10))]))
    grit = F._mask(N, L, F._nz(N, L, 105.0, detail=3, rough=0.6), 0.60, 0.68)
    c = F._mix(N, L, mth('MULTIPLY', grit, 0.55), c, (0.330, 0.275, 0.205))
    h = mth('ADD', mth('MULTIPLY', S.to_fac(N, L, t['Displacement']), 1.2), mth('ADD', mth('MULTIPLY', grit, 0.28), mth('MULTIPLY', grey(N, L, t['Color'], 'BrownMud', 0.4, 1.8), 0.25)))
    if not open_road:
        n1 = F._nz(N, L, 9.0, detail=6, rough=0.66)
        damp = mth('SUBTRACT', 1.0, F._mask(N, L, mth('ADD', attr(N, 'edge'), mth('MULTIPLY', mth('SUBTRACT', n1, 0.5), 0.05)), 0.004, 0.034))
        c = F._mix(N, L, mth('MULTIPLY', damp, 0.75), c, mul(c, (0.56, 0.54, 0.52)))
        c = F._mix(N, L, mth('MULTIPLY', attr(N, 'wear'), 0.85), c, mul(c, (0.66, 0.63, 0.60)))
        mk = F._mask(N, L, mth('ADD', mth('SUBTRACT', attr(N, 'moss'), 0.62), mth('MULTIPLY', mth('SUBTRACT', n1, 0.5), 0.9)), 0.0, 0.10)
        mk = mth('MULTIPLY', mk, mth('SUBTRACT', 1.0, attr(N, 'wear')))
        mc, mh = moss_col(N, L, 0.22, (0.026, 0.029, 0.008), (0.108, 0.106, 0.026))
        c = F._mix(N, L, mth('MULTIPLY', mk, 0.80), c, mc)
        h = mth('ADD', h, mth('MULTIPLY', mk, mh))
        # gravel swept into the joints, 5-15 mm: thick close to the stones, thinning out to nothing where the soil runs into the road
        close = mth('SUBTRACT', 1.0, F._mask(N, L, mth('ADD', attr(N, 'edge'), mth('MULTIPLY', mth('SUBTRACT', n1, 0.5), 0.06)), 0.035, 0.115))
        for size, many in ((62.0, 0.40), (120.0, 0.46)):
            v = N.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = size
            v.distance = 'MINKOWSKI'; v.inputs['Exponent'].default_value = 1.35                                                       # squarish, not round
            L.new(N.new('ShaderNodeTexCoord').outputs['Object'], v.inputs['Vector'])
            rnd = N.new('ShaderNodeSeparateColor'); L.new(v.outputs['Color'], rnd.inputs['Color'])
            dome = mth('SUBTRACT', mth('ADD', 0.34, mth('MULTIPLY', rnd.outputs[1], 0.22)), v.outputs['Distance'])
            on = mth('MULTIPLY', F._mask(N, L, dome, 0.0, 0.05), F._mask(N, L, mth('SUBTRACT', mth('MULTIPLY', close, many), rnd.outputs[0]), 0.0, 0.02))
            foot = mth('MULTIPLY', mth('SUBTRACT', F._mask(N, L, dome, -0.10, 0.0), F._mask(N, L, dome, 0.0, 0.05)), F._mask(N, L, mth('SUBTRACT', mth('MULTIPLY', close, many), rnd.outputs[0]), 0.0, 0.02))
            c = F._mix(N, L, mth('MULTIPLY', foot, 0.55), c, mul(c, (0.45, 0.42, 0.40)))
            c = F._mix(N, L, mth('MULTIPLY', on, 0.88), c, F._ramp(N, L, rnd.outputs[2], [(0.0, (0.112, 0.082, 0.052)), (0.55, (0.225, 0.165, 0.103)), (1.0, (0.350, 0.272, 0.180))]))
            h = mth('ADD', h, mth('MULTIPLY', on, mth('ADD', 0.45, mth('MULTIPLY', F._mask(N, L, dome, 0.0, 0.25), 0.50))))
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.95
    if not open_road:
        h = mth('MULTIPLY', h, mth('SUBTRACT', 1.0, mth('MULTIPLY', attr(N, 'wear'), 0.45)))
    L.new(F._bump(N, L, h, strength=0.85, dist=0.008), B.inputs['Normal'])
    return m


def weed_leaf(name):
    """Round leaves of small roadside weeds: fresher than the grass, paler at the rim, a few turning yellow (tv). wear: 0 root, 1 rim."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    c = F._ramp(N, L, attr(N, 'wear'), [(0.0, (0.085, 0.090, 0.030)), (0.60, (0.066, 0.118, 0.026)), (1.0, (0.128, 0.190, 0.050))])
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, attr(N, 'tv'), [(0.0, (0.72, 0.80, 0.76)), (0.6, (1.05, 1.0, 0.95)), (1.0, (1.8, 1.25, 0.9))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.62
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


def blade(name, fresh=False):
    """Grass and small weeds in the joints: dark at the root, yellowing tips; 'wear' runs 0 at the root to 1 at the tip."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    c = F._ramp(N, L, attr(N, 'wear'), [(0.0, (0.050, 0.055, 0.018)), (0.45, (0.125, 0.160, 0.038)), (1.0, (0.270, 0.260, 0.090))] if not fresh else [(0.0, (0.090, 0.098, 0.030)), (0.45, (0.150, 0.205, 0.050)), (1.0, (0.300, 0.320, 0.105))])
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


def culm(name, base=(0.300, 0.222, 0.118), wet=0.0, blotch=0.0):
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
    if blotch:   # old brown stains drawn out along the culm
        bl = F._mask(N, L, F._nz(N, L, 1.0, detail=6, rough=0.68, stretch=(13.0, 60.0, 1.0), vec=uvo), 0.50, 0.68)
        c = F._mix(N, L, M('MULTIPLY', bl, blotch), c, F._mix(N, L, 1.0, c, (0.36, 0.28, 0.22), 'MULTIPLY'))
    if wet:      # dark from the wet up to about this height
        wz = N.new('ShaderNodeSeparateXYZ'); L.new(N.new('ShaderNodeNewGeometry').outputs['Position'], wz.inputs[0])
        k = M('SUBTRACT', 1.0, F._mask(N, L, M('ADD', wz.outputs[2], M('MULTIPLY', M('SUBTRACT', F._nz(N, L, 14.0, detail=5), 0.5), wet)), wet * 0.25, wet * 1.1))
        c = F._mix(N, L, M('MULTIPLY', k, 0.72), c, F._mix(N, L, 1.0, c, (0.34, 0.29, 0.25), 'MULTIPLY'))
    mould = F._mask(N, L, F._nz(N, L, 38.0, detail=5, rough=0.7), 0.60, 0.70)
    c = F._mix(N, L, M('MULTIPLY', mould, 0.45), c, (0.060, 0.050, 0.038))
    h = fib
    if blotch:   # the skin has cracked along the fibres and is flecked black
        ck = F._mask(N, L, F._nz(N, L, 1.0, detail=3, rough=0.6, stretch=(6.0, 210.0, 1.0), vec=uvo), 0.590, 0.625)
        c = F._mix(N, L, M('MULTIPLY', ck, 0.85), c, (0.030, 0.018, 0.010))
        fl = F._mask(N, L, F._nz(N, L, 1.0, detail=4, rough=0.7, stretch=(90.0, 260.0, 1.0), vec=uvo), 0.625, 0.670)
        c = F._mix(N, L, M('MULTIPLY', fl, 0.70), c, (0.045, 0.028, 0.016))
        h = M('SUBTRACT', fib, M('MULTIPLY', ck, 1.6))
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.62
    L.new(F._bump(N, L, h, strength=0.60 if blotch else 0.35, dist=0.0012), B.inputs['Normal'])
    return m


# ------------------------------------------------------------------ the tea stall (GD30): dyed coarse cloth
def flag_sewing(w, h, foot, seam, band, tabs, name='FlagSewing', res=2000, seed=5):
    """Where the banner's other cloth and its stitches are: red = the border, the sleeve and the tabs, green = stitches, blue = the shadow along
    an edge. u across, v down in metres: the lower hem at foot, tabs = [(u from, u to)] below it, seam = v of the sleeve's seam at u = 0 and w."""
    nx, ny = round(w * res), round(h * res)
    u, v = np.meshgrid((np.arange(nx) + .5) / res, h - (np.arange(ny) + .5) / res)
    px, rng = 1 / res, np.random.default_rng(seed)
    wob = lambda t, k: 0.0009 * np.sin(t * 31 + k) + 0.0006 * np.sin(t * 77 + 2.3 * k)               # cut and sewn by hand
    vs = lambda u: seam[0] + (seam[1] - seam[0]) * u / w
    inn = np.minimum.reduce([u - band + wob(v, 1), w - band - u + wob(v, 4), foot - band - v + wob(u, 2), v - vs(u) - 0.004 + wob(u, 6)])      # metres into the pale field
    red = np.clip(.5 - inn / px, 0, 1)
    line = lambda d, r: np.clip(1 - np.abs(d) / r, 0, 1)
    dark = np.maximum(line(inn - .0012, .0035), .55 * line(v - (foot - band) + wob(u, 2), .0022))     # the lower strip is sewn on over the two at the sides
    dark = np.maximum(dark, .8 * line(v - vs(u) - .001, .0030)) * (v < foot)
    st = np.zeros_like(u)

    def stitches(p, q, ln=0.0135, gap=0.0095, r=0.00115):
        p, q = np.array(p, float), np.array(q, float)
        L = np.hypot(*(q - p)); d = (q - p) / L; n = np.array((-d[1], d[0]))
        a = rng.uniform(0, gap)
        while a + ln * .6 < L:
            e = min(L, a + ln * rng.uniform(.75, 1.2))
            f, g = p + d * a + n * rng.normal(0, .0007), p + d * e + n * rng.normal(0, .0007)
            i0, i1 = sorted((int(f[0] * res), int(g[0] * res))); j0, j1 = sorted((int((h - f[1]) * res), int((h - g[1]) * res)))
            w_ = np.s_[max(0, j0 - 6):j1 + 7, max(0, i0 - 6):i1 + 7]
            t = np.clip(((u[w_] - f[0]) * (g - f)[0] + (v[w_] - f[1]) * (g - f)[1]) / ((g - f) @ (g - f)), 0, 1)
            o = np.hypot(u[w_] - f[0] - (g - f)[0] * t, v[w_] - f[1] - (g - f)[1] * t)
            st[w_] = np.maximum(st[w_], np.clip((r * (1 - .35 * (2 * t - 1) ** 4) - o) / px + .5, 0, 1))
            a = e + gap * rng.uniform(.7, 1.35)
    b = band - 0.0065
    for x in (b, w - b):
        stitches((x, vs(x) + .008), (x, foot - band - .003))
    for x in (.0075, w - .0075):
        stitches((x, vs(x) + .008), (x, foot - .010))
    stitches((.010, foot - b), (w - .010, foot - b))
    stitches((.012, foot - .0075), (w - .012, foot - .0075))
    stitches((.006, vs(.006) - .0045), (w - .006, vs(w - .006) - .0045))
    for a, c in tabs:
        for x in (a + .0060, c - .0060):
            stitches((x, foot + .006), (x, h - .012), ln=.0115, gap=.0100)
    im = bpy.data.images.new(name, nx, ny, alpha=False, float_buffer=False, is_data=True)
    a = np.ones((ny, nx, 4), np.float32)
    a[..., 0], a[..., 1], a[..., 2] = red, st, dark
    im.pixels.foreach_set(a.ravel())
    im.update()
    im.pack()
    return im


def sprig_mask(name='SprigMask', w=0.42, h=0.75, res=2000, k=1.0, at=(0.0, 0.0)):
    """The tea sprig painted on the banner, two leaves and one bud: red = paint, green = the lines left open in it (veins). No writing.
    k: its size (1 = 0.41 m high), at: metres from the middle of the cloth, right and up."""
    nx, ny = round(w * res), round(h * res)
    x, y = np.meshgrid((np.arange(nx) + .5) / res - w / 2, (np.arange(ny) + .5) / res - h / 2)
    x, y = (x - at[0]) / k, (y - at[1]) / k
    px = 1 / res / k
    paint, vein = np.zeros_like(x), np.zeros_like(x)

    def leaf(p, q, half, bend, side=True, fat=0.42):
        """from p to its tip q; half = half its greatest width; bend: how far its middle line bows out"""
        nonlocal paint, vein
        d = np.array(q) - np.array(p)
        ln = np.hypot(*d); d = d / ln
        a = ((x - p[0]) * d[0] + (y - p[1]) * d[1]) / ln
        u = np.clip(a, 0, 1)
        c = -(x - p[0]) * d[1] + (y - p[1]) * d[0] - bend * 4 * u * (1 - u)
        r = half * np.where(u < fat, np.sin(np.pi / 2 * u / fat) ** 0.85, np.cos(np.pi / 2 * (u - fat) / (1 - fat)) ** 1.25)
        r *= 1 + 0.05 * np.sin(u * 23 + p[0] * 90)
        m = np.clip((r - np.abs(c)) / px * .5 + .5, 0, 1) * ((a > 0) & (a < 1))
        paint = np.maximum(paint, m)
        k = np.clip((0.0014 * (1.15 - u) - np.abs(c)) / px + .5, 0, 1) * (a > .04) * (a < .93)
        if side:
            t = (a * ln - np.abs(c) * 1.35) / 0.0225 + np.where(c > 0, .5, 0)
            k = np.maximum(k, 0.6 * np.clip((0.045 - np.abs(t - np.round(t))) * 22, 0, 1) * (np.abs(c) < r * .84) * (a > .12) * (a < .90))
        vein = np.maximum(vein, k * m)

    def stem(pts, r0, r1):
        nonlocal paint
        for i in range(len(pts) - 1):
            p, q = np.array(pts[i]), np.array(pts[i + 1])
            d = q - p
            t = np.clip(((x - p[0]) * d[0] + (y - p[1]) * d[1]) / d.dot(d), 0, 1)
            e = np.hypot(x - p[0] - d[0] * t, y - p[1] - d[1] * t)
            f = (i + t) / (len(pts) - 1)
            paint = np.maximum(paint, np.clip((r0 + (r1 - r0) * f - e) / px * .5 + .5, 0, 1))
    stem([(-0.010 + 0.011 * t - 0.003 * np.sin(3 * t), -0.205 + 0.150 * t) for t in np.linspace(0, 1, 9)], 0.0060, 0.0046)
    stem([(0.001, -0.060), (0.002, 0.000), (0.005, 0.066)], 0.0040, 0.0022)
    stem([(0.000, -0.060), (-0.013, -0.036)], 0.0040, 0.0034)
    stem([(0.001, -0.056), (0.014, -0.030)], 0.0040, 0.0034)
    leaf((-0.010, -0.041), (-0.142, 0.104), 0.0345, -0.012)
    leaf((0.011, -0.035), (0.143, 0.112), 0.0355, 0.013)
    leaf((0.004, 0.054), (0.017, 0.205), 0.0180, 0.003, side=False, fat=0.40)
    im = bpy.data.images.new(name, nx, ny, alpha=False, float_buffer=False, is_data=True)
    a = np.ones((ny, nx, 4), np.float32)
    a[..., 0], a[..., 1], a[..., 2] = paint, vein, 0
    im.pixels.foreach_set(a.ravel())
    im.update()
    im.pack()
    return im


def cloth(name, base=(0.325, 0.078, 0.057), faded=(0.690, 0.232, 0.122), size=(2.26, 1.94), seams=0.452, fade=1.0, patch=None, motif=None, front_t=None, through=(1.0, 1.0, 1.0),
          ink=(0.640, 0.500, 0.290), thread=(0.420, 0.235, 0.140), sewn=None, trim=None, crest=None):
    """Old coarse cloth, dyed red long ago. GrainUV = metres in the flat cloth: u across, v down from its upper hem; 'edge' = metres to the
    hem, 'cut' = metres along it, 'moss' = 1 on its back. The dye went where the sun lies on it, rain ran down and left rims, dust and mould keep to the lower hem.
    seams: the width of one loom length, sewn side by side; patch = (u, v, half w, half h, turn); motif: painted picture over the whole cloth;
    front_t: v where the cloth lies over the front pole; through: the colour of the light that comes
    through, painted on its back (gd_drape.lit_through does the rest); ink, thread: the colours of the picture and of the stitches;
    sewn: flag_sewing's picture, whose red part is cloth of another dye, trim = (base, faded);
    crest = (v at u = 0, its rise per metre): the line along the top of the sleeve; what lies above it, the top and the back, is bleached most."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    M = lambda op, *a: F._mth(N, L, op, *a)
    mask = lambda x, lo, hi: F._mask(N, L, x, lo, hi)
    mul = lambda c, k: F._mix(N, L, 1.0, c, k, 'MULTIPLY')
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'GrainUV'; uvo = uv.outputs['UV']
    sp = N.new('ShaderNodeSeparateXYZ'); L.new(uvo, sp.inputs[0])
    u, v = sp.outputs[0], sp.outputs[1]
    back, edge = attr(N, 'moss'), attr(N, 'edge')
    _, nx, ny, nu = normal(N, L)
    w = S.pbr(N, L, 'RoughLinen', S.uv_vec(N, L, 'GrainUV', scale=(1 / 1.50, 1 / 1.50)))           # threads of 3 to 4 mm: finer ones are smaller than the atlas' pixels and leave a moire
    weave = grey(N, L, w['Color'], 'RoughLinen', 0.55, 1.5, 1.7)
    # ---- the dye: deep where it is covered, pale and dusty where sun and rain get at it
    n0 = F._nz(N, L, 1.7, detail=6, rough=0.62, vec=uvo)
    n1 = F._nz(N, L, 6.5, detail=6, rough=0.66, vec=uvo)
    n2 = F._nz(N, L, 1.0, detail=6, rough=0.62, stretch=(11.0, 1.3, 1.0), vec=uvo)              # streaks down the cloth
    sun = M('ADD', M('MULTIPLY', nu, 0.75), M('MULTIPLY', M('SUBTRACT', M('ADD', M('MULTIPLY', n0, 0.5), M('MULTIPLY', n1, 0.5)), 0.5), 2.4))
    sun = mask(sun, 0.10, 1.05)
    sun = M('MULTIPLY', M('MULTIPLY', sun, M('SUBTRACT', 1.0, M('MULTIPLY', back, 0.80))), fade)
    c = F._mix(N, L, sun, base, faded)
    if sewn:
        im = N.new('ShaderNodeTexImage'); im.image = sewn; im.extension = 'EXTEND'
        L.new(S.uv_vec(N, L, 'GrainUV', scale=(1 / size[0], -1 / size[1]), offset=(0.0, 1.0)), im.inputs['Vector'])
        sw = N.new('ShaderNodeSeparateColor'); L.new(im.outputs['Color'], sw.inputs[0])
        rub = F._nz(N, L, 24.0, detail=6, rough=0.70, vec=uvo)                                     # the border is rubbed pale in small patches, and darker where it stayed damp
        tr = F._mix(N, L, M('MULTIPLY', M('MULTIPLY', mask(rub, 0.50, 0.66), mask(n1, 0.36, 0.58)), 0.60), F._mix(N, L, sun, *trim), tuple(q * 1.32 + .030 for q in trim[1]))
        tr = F._mix(N, L, M('MULTIPLY', M('SUBTRACT', 1.0, mask(rub, 0.32, 0.46)), 0.55), tr, mul(tr, (0.62, 0.56, 0.54)))
        c = F._mix(N, L, sw.outputs[0], c, tr)
        above = M('SUBTRACT', 1.0, mask(M('SUBTRACT', v, M('ADD', crest[0], M('MULTIPLY', u, crest[1]))), -0.012, 0.012))
        c = F._mix(N, L, above, c, mul(c, (1.70, 1.85, 1.80)))
        run = F._nz(N, L, 1.0, detail=5, rough=0.60, stretch=(30.0, 1.7, 1.0), vec=uvo)            # rain ran down it and left rust-brown lines
        spot = F._nz(N, L, 4.2, detail=5, rough=0.60, vec=uvo)
        c = F._mix(N, L, M('MULTIPLY', M('MULTIPLY', mask(run, 0.50, 0.66), mask(spot, 0.40, 0.62)), 0.75), c, mul(c, (0.66, 0.50, 0.33)))
        c = F._mix(N, L, M('MULTIPLY', mask(spot, 0.56, 0.72), 0.45), c, mul(c, (0.76, 0.66, 0.53)))
    if seams:                                                                                     # every loom length took the dye its own way
        pu = M('DIVIDE', M('ADD', u, 0.07), seams)
        wn = N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '1D'; L.new(M('FLOOR', pu), wn.inputs['W'])
        c = mul(c, F._ramp(N, L, wn.outputs['Value'], [(0.0, (0.84, 0.80, 0.78)), (0.5, (1, 1, 1)), (1.0, (1.13, 1.12, 1.12))]))
    c = times(N, L, c, weave)
    slub = F._nz(N, L, 1.0, detail=1, rough=0.5, stretch=(7.0, 210.0, 1.0), vec=uvo)               # thick and thin threads
    slub2 = F._nz(N, L, 1.0, detail=1, rough=0.5, stretch=(210.0, 7.0, 1.0), vec=uvo)
    thr = M('MULTIPLY', M('ADD', slub, slub2), 0.5)
    c = mul(c, F._ramp(N, L, thr, [(0.38, (0.80, 0.78, 0.76)), (0.50, (1, 1, 1)), (0.62, (1.17, 1.17, 1.16))]))
    c = mul(c, F._ramp(N, L, n2, [(0.30, (0.76, 0.72, 0.70)), (0.52, (1, 1, 1)), (0.74, (1.12, 1.13, 1.13))]))
    c = mul(c, F._ramp(N, L, n1, [(0.32, (0.82, 0.79, 0.77)), (0.55, (1.0, 1.0, 1.0)), (0.75, (1.08, 1.09, 1.09))]))
    # ---- water that stood in the sag dried from the rim inwards
    tide = F._nz(N, L, 1.55, detail=5, rough=0.52, vec=uvo)
    band = M('SUBTRACT', 1.0, mask(M('ABSOLUTE', M('SUBTRACT', tide, 0.555)), 0.0015, 0.0100))
    lying = M('MULTIPLY', mask(nu, 0.45, 0.85), 1.0)
    c = F._mix(N, L, M('MULTIPLY', M('MULTIPLY', band, lying), 0.42), c, mul(c, (0.62, 0.52, 0.45)))
    c = F._mix(N, L, M('MULTIPLY', M('MULTIPLY', mask(tide, 0.553, 0.575), lying), 0.30), c, mul(c, (0.74, 0.66, 0.60)))
    # ---- dust and mould gather towards the lower hem and the ropes, hems are handled and dark
    if front_t:
        low = M('ADD', mask(v, front_t - 0.30, front_t), M('MULTIPLY', M('SUBTRACT', n1, 0.5), 1.4))
        c = F._mix(N, L, M('MULTIPLY', mask(low, 0.55, 1.35), 0.55), c, mul(c, (0.62, 0.55, 0.50)))
    dirt = M('SUBTRACT', 1.0, mask(M('ADD', M('SUBTRACT', size[1], v), M('MULTIPLY', M('SUBTRACT', n1, 0.5), 0.30)), 0.0, 0.17))
    c = F._mix(N, L, M('MULTIPLY', dirt, 0.62), c, mul(c, (0.50, 0.43, 0.38)))
    mould = M('MULTIPLY', mask(F._nz(N, L, 85.0, detail=4, rough=0.6, vec=uvo), 0.635, 0.69), mask(M('ADD', M('MULTIPLY', dirt, 0.45), F._nz(N, L, 3.1, detail=5, vec=uvo)), 0.56, 0.72))
    c = F._mix(N, L, M('MULTIPLY', mould, 0.62), c, (0.040, 0.026, 0.020))
    pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']                                      # creases: rubbed pale on top, dirt in the bottom
    c = mul(c, F._ramp(N, L, pt, [(0.44, (0.66, 0.62, 0.60)), (0.495, (1, 1, 1)), (0.505, (1, 1, 1)), (0.56, (1.22, 1.23, 1.22))]))
    h = M('ADD', M('MULTIPLY', S.to_fac(N, L, w['Displacement']), 0.55), M('MULTIPLY', thr, 0.9))
    # ---- sewing: the seams, the turned hem with its two rows of stitches
    hemz = M('MULTIPLY', M('SUBTRACT', 1.0, mask(edge, 0.020, 0.024)), 0.0 if sewn else 1.0)
    c = F._mix(N, L, M('MULTIPLY', hemz, 0.40), c, mul(c, (0.62, 0.57, 0.54)))
    sew = lambda along, off, at, half, step, share: M('MULTIPLY', M('SUBTRACT', 1.0, mask(M('ABSOLUTE', M('SUBTRACT', off, at)), half * 0.55, half * 1.25)),
                                                      M('LESS_THAN', M('FRACT', M('DIVIDE', along, step)), share))
    run_ = attr(N, 'cut')                                                                         # metres along the hem
    st = M('MAXIMUM', sew(run_, edge, 0.0175, 0.0013, 0.0150, 0.58), M('MULTIPLY', sew(M('ADD', run_, 0.006), edge, 0.0060, 0.0011, 0.0170, 0.50), 0.55))
    relief = M('MULTIPLY', hemz, 0.9)
    if sewn:                                                                                      # all its sewing is in the picture
        st, relief = sw.outputs[1], M('MULTIPLY', sw.outputs[0], 0.9)
        c = F._mix(N, L, M('MULTIPLY', sw.outputs[2], 0.62), c, mul(c, (0.42, 0.35, 0.31)))
    if seams:
        off = M('MULTIPLY', M('SUBTRACT', M('FRACT', pu), 0.5), seams)                             # 0 in the middle of a width
        gap = M('SUBTRACT', seams / 2, M('ABSOLUTE', off))                                         # metres to the seam
        fell = M('SUBTRACT', 1.0, mask(gap, 0.0085, 0.0105))
        c = F._mix(N, L, M('MULTIPLY', fell, 0.42), c, mul(c, (0.70, 0.64, 0.61)))
        c = F._mix(N, L, M('MULTIPLY', M('SUBTRACT', 1.0, mask(gap, 0.0008, 0.0026)), 0.85), c, mul(c, (0.30, 0.25, 0.23)))
        st = M('MAXIMUM', st, M('MULTIPLY', sew(v, gap, 0.0065, 0.0010, 0.0160, 0.55), 0.55))
        relief = M('MAXIMUM', relief, M('MULTIPLY', fell, 0.8))
        c = F._mix(N, L, M('MULTIPLY', M('MAXIMUM', fell, hemz), M('MULTIPLY', back, 0.55)), c, mul(c, (0.55, 0.48, 0.45)))
    if patch:
        pu0, pv0, hw, hh, turn = patch
        ca, sa = float(np.cos(turn)), float(np.sin(turn))
        du, dv = M('SUBTRACT', u, pu0), M('SUBTRACT', v, pv0)
        wob = M('MULTIPLY', M('SUBTRACT', F._nz(N, L, 14.0, detail=4, vec=uvo), 0.5), 0.016)
        a_, b_ = M('ADD', M('MULTIPLY', du, ca), M('MULTIPLY', dv, sa)), M('SUBTRACT', M('MULTIPLY', dv, ca), M('MULTIPLY', du, sa))
        ea, eb = M('SUBTRACT', hw, M('ABSOLUTE', a_)), M('SUBTRACT', hh, M('ABSOLUTE', b_))
        inn = M('ADD', M('MINIMUM', ea, eb), wob)                                                 # metres in from the patch's own edge
        on = mask(inn, -0.0006, 0.0008)
        w2 = S.pbr(N, L, 'RoughLinen', S.uv_vec(N, L, 'GrainUV', scale=(1 / 0.30, 1 / 0.30), offset=(0.3, 0.1), swap=True), keys=('Color',))
        pc = times(N, L, (0.330, 0.190, 0.100), grey(N, L, w2['Color'], 'RoughLinen', 0.5, 1.6, 2.6))
        pc = mul(pc, F._ramp(N, L, n1, [(0.32, (0.66, 0.62, 0.58)), (0.55, (1, 1, 1)), (0.75, (1.15, 1.15, 1.14))]))
        pc = F._mix(N, L, M('MULTIPLY', M('SUBTRACT', 1.0, mask(inn, 0.002, 0.016)), 0.55), pc, mul(pc, (0.55, 0.48, 0.42)))
        front = M('SUBTRACT', 1.0, back)
        c = F._mix(N, L, M('MULTIPLY', M('SUBTRACT', 1.0, mask(M('ABSOLUTE', inn), 0.0, 0.005)), 0.45), c, mul(c, (0.40, 0.34, 0.30)))
        c = F._mix(N, L, M('MULTIPLY', on, front), c, pc)
        c = F._mix(N, L, M('MULTIPLY', on, back), c, mul(c, (0.50, 0.47, 0.40)))                  # two layers: less light comes through
        along = M('ADD', M('MULTIPLY', M('LESS_THAN', ea, eb), b_), M('MULTIPLY', M('SUBTRACT', 1.0, M('LESS_THAN', ea, eb)), a_))
        big = M('MULTIPLY', M('SUBTRACT', 1.0, mask(M('ABSOLUTE', inn), 0.0075, 0.0095)),
                M('SUBTRACT', 1.0, mask(M('ABSOLUTE', M('SUBTRACT', M('FRACT', M('DIVIDE', along, 0.0235)), 0.5)), 0.045, 0.085)))      # big stitches across its edge
        st = M('MAXIMUM', st, big)
        relief = M('MAXIMUM', relief, M('MULTIPLY', on, front))
    if motif:
        im = N.new('ShaderNodeTexImage'); im.image = motif; im.extension = 'CLIP'
        L.new(S.uv_vec(N, L, 'GrainUV', scale=(1 / size[0], -1 / size[1]), offset=(0.0, 1.0)), im.inputs['Vector'])
        s2 = N.new('ShaderNodeSeparateColor'); L.new(im.outputs['Color'], s2.inputs[0])
        brush = F._nz(N, L, 1.0, detail=5, rough=0.62, stretch=(60.0, 22.0, 1.0), vec=uvo)
        cov = M('MULTIPLY', M('MULTIPLY', s2.outputs[0], M('SUBTRACT', 1.0, M('MULTIPLY', s2.outputs[1], 0.80))), mask(M('ADD', M('MULTIPLY', brush, 0.6), M('MULTIPLY', n1, 0.4)), 0.34, 0.50))
        cov = M('MULTIPLY', cov, M('SUBTRACT', 1.0, M('MULTIPLY', back, 0.72)))                   # some of it went through
        ink = times(N, L, times(N, L, ink, weave), F._mth(N, L, 'ADD', 0.62, M('MULTIPLY', brush, 0.72)))
        c = F._mix(N, L, M('MULTIPLY', cov, 0.92), c, ink)
    worn = mask(F._nz(N, L, 9.0, detail=4, vec=uvo), 0.36, 0.52)                                   # here and there the thread is gone
    st = M('MULTIPLY', st, M('ADD', 0.25, M('MULTIPLY', worn, 0.75)))
    c = F._mix(N, L, M('MULTIPLY', st, M('SUBTRACT', 0.85, M('MULTIPLY', back, 0.35))), c, times(N, L, thread, weave))
    c = F._mix(N, L, back, c, times(N, L, mul(c, through), M('ADD', 0.45, M('MULTIPLY', weave, 0.55))))       # the light that comes through, most of it between the threads
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.93
    crs = F._nz(N, L, 1.0, detail=2, rough=0.45, stretch=(4.2, 2.1, 1.0), vec=uvo)                 # small creases, too fine for the mesh
    crs = M('ABSOLUTE', M('SUBTRACT', crs, 0.5))
    nrm = F._bump(N, L, mask(crs, 0.0, 0.11), strength=0.45, dist=0.0080)
    nrm = F._bump(N, L, M('ADD', relief, M('MULTIPLY', st, 0.55)), strength=0.8, dist=0.0020, normal=nrm)
    L.new(F._bump(N, L, h, strength=0.55, dist=0.0014, normal=nrm), B.inputs['Normal'])
    return m


# ------------------------------------------------------------------ the fish creel (GD39): split bamboo, woven over two under two on the slant
def weave(name, n, strip=0.0095, base=(0.300, 0.178, 0.074), inside=False, broken=()):
    """Twill of split bamboo strips running at 45 degrees. GrainUV counts cells: x goes round (0 to n), y goes up in the same unit, so a strip keeps its
    width-to-length whatever the girth. strip: its width in metres where the scan is laid on. broken: (i, j, reach) of strips j and j + 1 of the one lean, gone
    for `reach` cells either way of the crossing with strip i: the strips of the other lean still run across."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    M = lambda op, *a: F._mth(N, L, op, *a)
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'GrainUV'
    sp = N.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs['UV'], sp.inputs[0])
    a, q = sp.outputs[0], sp.outputs[1]
    p, r = M('ADD', a, q), M('SUBTRACT', a, q)
    i, j = M('FLOOR', p), M('FLOOR', r)
    fp, fr = M('SUBTRACT', p, i), M('SUBTRACT', r, j)
    k = M('FLOORED_MODULO', M('SUBTRACT', i, j), 4.0)
    over = M('LESS_THAN', k, 1.5)                                 # 1: the strips leaning one way are on top here
    pick = lambda x, y: M('ADD', M('MULTIPLY', over, x), M('MULTIPLY', M('SUBTRACT', 1.0, over), y))
    across = pick(fp, fr)
    along = pick(M('MULTIPLY', M('ADD', M('SUBTRACT', 1.0, k), fr), 0.5), M('MULTIPLY', M('ADD', M('SUBTRACT', k, 2.0), fp), 0.5))
    run = pick(r, p)
    sid = pick(M('FLOORED_MODULO', i, float(n)), M('ADD', M('FLOORED_MODULO', j, float(n)), 200.0))
    w1 = N.new('ShaderNodeTexWhiteNoise'); w1.noise_dimensions = '1D'; L.new(sid, w1.inputs['W'])
    rs = N.new('ShaderNodeSeparateColor'); L.new(w1.outputs['Color'], rs.inputs[0])
    fl = M('ADD', M('MULTIPLY', sid, 7.31), M('FLOOR', M('MULTIPLY', pick(M('ADD', j, k), M('ADD', i, M('SUBTRACT', 4.0, k))), 0.5)))   # one number per float
    w2 = N.new('ShaderNodeTexWhiteNoise'); w2.noise_dimensions = '1D'; L.new(fl, w2.inputs['W'])
    # the culm's own streaks run down every strip (scan), each strip cut from another place
    v = N.new('ShaderNodeCombineXYZ')
    L.new(M('ADD', M('MULTIPLY', across, strip * 2.0), M('MULTIPLY', rs.outputs[0], 3.0)), v.inputs[0])
    L.new(M('ADD', M('MULTIPLY', run, strip * 0.9), M('MULTIPLY', rs.outputs[1], 5.0)), v.inputs[1])
    sc = S.pbr(N, L, 'Bamboo002C', v.outputs[0], keys=('Color',))
    c = times(N, L, base, grey(N, L, sc['Color'], 'Bamboo002C', 0.45, 1.6, 0.9))
    v2 = N.new('ShaderNodeCombineXYZ')
    L.new(M('ADD', M('MULTIPLY', run, 0.55), M('MULTIPLY', rs.outputs[2], 40.0)), v2.inputs[0]); L.new(M('ADD', M('MULTIPLY', across, 5.5), M('MULTIPLY', sid, 9.0)), v2.inputs[1])
    fib = F._nz(N, L, 1.0, detail=4, vec=v2.outputs[0])
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, fib, [(0.30, (0.62, 0.59, 0.55)), (0.52, (1, 1, 1)), (0.72, (1.28, 1.25, 1.18))]), 'MULTIPLY')
    v3 = N.new('ShaderNodeCombineXYZ')
    L.new(M('ADD', M('MULTIPLY', run, 0.22), M('MULTIPLY', rs.outputs[1], 60.0)), v3.inputs[0]); L.new(M('ADD', M('MULTIPLY', across, 8.0), M('MULTIPLY', sid, 13.0)), v3.inputs[1])
    ck = F._mask(N, L, F._nz(N, L, 1.0, detail=3, rough=0.6, vec=v3.outputs[0]), 0.575, 0.635)                                                             # fibres that have opened along the strip
    c = F._mix(N, L, M('MULTIPLY', ck, 0.72), c, F._mix(N, L, 1.0, c, (0.26, 0.20, 0.15), 'MULTIPLY'))
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, rs.outputs[0], [(0.0, (0.50, 0.45, 0.40)), (0.35, (0.88, 0.86, 0.84)), (0.80, (1.12, 1.10, 1.05)), (1.0, (1.42, 1.38, 1.25))]), 'MULTIPLY')
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, w2.outputs['Value'], [(0.0, (0.84, 0.82, 0.80)), (1.0, (1.14, 1.13, 1.10))]), 'MULTIPLY')
    P, px, py, pz = pos(N, L)
    stain = F._mask(N, L, M('ADD', F._nz(N, L, 9.0, detail=6, rough=0.66, vec=P), M('MULTIPLY', M('SUBTRACT', 0.16, pz), 0.55)), 0.50, 0.66)
    c = F._mix(N, L, M('MULTIPLY', stain, 0.55), c, F._mix(N, L, 1.0, c, (0.44, 0.38, 0.33), 'MULTIPLY'))                                                  # water and fish have stained it
    # handled where it bulges, grey and dull in patches
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, F._nz(N, L, 13.0, detail=6, rough=0.65, vec=P), [(0.34, (0.66, 0.64, 0.62)), (0.60, (1.08, 1.06, 1.03))]), 'MULTIPLY')
    # where it goes under its neighbour: in shade, and dirt has stayed there
    e = M('ABSOLUTE', M('SUBTRACT', M('MULTIPLY', along, 2.0), 1.0))
    s = M('ADD', M('ABSOLUTE', M('SUBTRACT', M('MULTIPLY', across, 2.0), 1.0)), M('MULTIPLY', M('SUBTRACT', fib, 0.5), 0.16))      # split by hand: the edges are not ruled
    under, gap = F._mask(N, L, e, 0.80, 1.0), F._mask(N, L, s, 0.89, 0.97)
    c = F._mix(N, L, M('MULTIPLY', under, 0.62), c, F._mix(N, L, 1.0, c, (0.30, 0.25, 0.20), 'MULTIPLY'))
    c = F._mix(N, L, M('MULTIPLY', gap, 0.86), c, (0.020, 0.013, 0.007))
    h = M('SUBTRACT', M('ADD', M('MULTIPLY', M('SUBTRACT', 1.0, M('MULTIPLY', e, e)), 0.55), M('MULTIPLY', M('SUBTRACT', 1.0, M('POWER', s, 6.0)), 0.45)), M('ADD', M('MULTIPLY', M('SUBTRACT', 0.5, fib), 0.10), M('MULTIPLY', ck, 0.22)))
    gone = None
    for x, y, reach in broken:
        d = M('ABSOLUTE', M('SUBTRACT', M('ADD', p, M('MULTIPLY', M('SUBTRACT', fib, 0.5), 2.2)), x))
        g = M('MULTIPLY', M('LESS_THAN', M('ADD', d, M('MULTIPLY', M('SUBTRACT', j, y), 1.6)), reach), M('MULTIPLY', M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', j, y + 0.5)), 0.6), M('SUBTRACT', 1.0, over)))
        gone = g if gone is None else M('MAXIMUM', gone, g)
    if gone is not None:
        c = F._mix(N, L, M('MULTIPLY', gone, 0.93), c, (0.010, 0.007, 0.004))
        h = M('MULTIPLY', h, M('SUBTRACT', 1.0, gone))
    # it stands on wet stone: black and a little green at the bottom
    n1 = F._nz(N, L, 24.0, detail=6, rough=0.68, vec=P)
    wet = M('SUBTRACT', 1.0, F._mask(N, L, M('SUBTRACT', pz, M('MULTIPLY', n1, 0.17)), -0.050, 0.045))
    c = F._mix(N, L, M('MULTIPLY', wet, 0.86), c, F._mix(N, L, 1.0, c, (0.24, 0.22, 0.19), 'MULTIPLY'))
    mk = M('MULTIPLY', F._mask(N, L, M('ADD', n1, M('MULTIPLY', M('SUBTRACT', 0.075, pz), 2.6)), 0.63, 0.74), 0.0 if inside else 0.55)
    mc, mh = moss_col(N, L, 0.20, hi=(0.105, 0.098, 0.026))
    c = F._mix(N, L, mk, c, mc)
    if inside:
        c = F._mix(N, L, 1.0, c, (0.62, 0.58, 0.54), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.74
    nrm = F._bump(N, L, h, strength=1.0, dist=0.0020)
    L.new(F._bump(N, L, M('MULTIPLY', mk, M('ADD', mh, 0.5)), strength=0.6, dist=0.003, normal=nrm), B.inputs['Normal'])
    return m


def split_cane(name, base=(0.262, 0.142, 0.050), cracks=0.9):
    """Split bamboo bent round something for years (hoops, a bound lip, their bindings): brown, fibres and drying cracks along it, black specks.
    GrainUV in metres, u along."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    M = lambda op, *a: F._mth(N, L, op, *a)
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'GrainUV'; uvo = uv.outputs['UV']
    b = S.pbr(N, L, 'Bamboo002C', S.uv_vec(N, L, 'GrainUV', scale=(0.8, 9.0), swap=True), keys=('Color',))
    c = times(N, L, base, grey(N, L, b['Color'], 'Bamboo002C', 0.55, 1.5, 0.8))
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, attr(N, 'tv'), [(0.0, (0.60, 0.56, 0.52)), (0.5, (1, 1, 1)), (1.0, (1.34, 1.28, 1.14))]), 'MULTIPLY')
    P, px, py, pz = pos(N, L)
    fib = F._nz(N, L, 1.0, detail=4, rough=0.6, stretch=(9.0, 1100.0, 1.0), vec=uvo)
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, fib, [(0.32, (0.54, 0.50, 0.45)), (0.50, (1, 1, 1)), (0.70, (1.42, 1.38, 1.28))]), 'MULTIPLY')
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, F._nz(N, L, 26.0, detail=5, rough=0.66, vec=P), [(0.36, (0.56, 0.52, 0.48)), (0.58, (1.06, 1.04, 1.02))]), 'MULTIPLY')      # hands, water
    ck = F._mask(N, L, F._nz(N, L, 1.0, detail=3, rough=0.55, stretch=(7.0, 330.0, 1.0), vec=uvo), 0.565, 0.605)
    c = F._mix(N, L, M('MULTIPLY', ck, cracks), c, (0.022, 0.013, 0.007))
    sp = F._mask(N, L, F._nz(N, L, 260.0, detail=4, rough=0.7, vec=P), 0.62, 0.68)
    c = F._mix(N, L, M('MULTIPLY', sp, 0.70), c, (0.030, 0.021, 0.014))
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.70
    L.new(F._bump(N, L, M('SUBTRACT', M('MULTIPLY', fib, 0.45), ck), strength=0.9, dist=0.0014), B.inputs['Normal'])
    return m


def cord(name, base=(0.250, 0.165, 0.080), r=0.0052, pitch=0.030, strands=3, dirt=1.0, groove=0.80):
    """Hand-laid straw or hemp rope of radius r: strands wound round each other (one goes round once in `pitch` metres), dark between them, single
    fibres along it, dirty in patches. GrainUV in metres, u along, v round."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    M = lambda op, *a: F._mth(N, L, op, *a)
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'GrainUV'; uvo = uv.outputs['UV']
    q = N.new('ShaderNodeSeparateXYZ'); L.new(uvo, q.inputs[0])
    s = M('MULTIPLY', M('ADD', M('DIVIDE', q.outputs[1], 2 * 3.14159265 * r), M('DIVIDE', q.outputs[0], pitch)), float(strands))
    t = M('SUBTRACT', M('MULTIPLY', M('FLOORED_MODULO', s, 1.0), 2.0), 1.0)
    round_ = M('SUBTRACT', 1.0, M('MULTIPLY', t, t))                                          # 1 on a strand's back, 0 where two meet
    k = 0.0052 / r
    fib = F._nz(N, L, 1.0, detail=4, rough=0.65, stretch=(70.0 * k, 1000.0 * k, 1.0), vec=uvo)
    sc = S.pbr(N, L, 'Rope001', S.uv_vec(N, L, 'GrainUV', scale=(9.0, 9.0)), keys=('Color',))
    c = times(N, L, base, grey(N, L, sc['Color'], 'Rope001', 0.5, 1.5, 0.6))
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, fib, [(0.32, (0.50, 0.46, 0.40)), (0.50, (1, 1, 1)), (0.68, (1.55, 1.50, 1.38))]), 'MULTIPLY')
    P, px, py, pz = pos(N, L)
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, F._nz(N, L, 34.0, detail=5, rough=0.66, vec=P), [(0.36, (1 - 0.50 * dirt, 1 - 0.53 * dirt, 1 - 0.56 * dirt)), (0.60, (1.08, 1.06, 1.03))]), 'MULTIPLY')
    c = F._mix(N, L, M('MULTIPLY', M('SUBTRACT', 1.0, F._mask(N, L, round_, 0.10, 0.62)), groove), c, F._mix(N, L, 1.0, c, (0.22, 0.17, 0.12), 'MULTIPLY'))
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.92
    L.new(F._bump(N, L, M('ADD', M('POWER', round_, 0.6), M('MULTIPLY', fib, 0.30)), strength=1.0, dist=0.0024 * r / 0.0052), B.inputs['Normal'])
    return m


def quill(name):
    """A goose quill used as a float: ivory gone yellow and fly-specked, a burnt band round it, horn-brown below ('wear' 0 at the top, 1 at the point)."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    c = F._ramp(N, L, attr(N, 'wear'), [(0.0, (0.250, 0.180, 0.095)), (0.10, (0.500, 0.420, 0.290)), (0.55, (0.460, 0.370, 0.235)), (0.590, (0.060, 0.036, 0.022)), (0.665, (0.066, 0.040, 0.024)), (0.700, (0.330, 0.195, 0.090)), (0.88, (0.215, 0.115, 0.050)), (0.95, (0.050, 0.030, 0.018))])
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, F._nz(N, L, 1.0, detail=4, stretch=(700, 700, 40)), [(0.34, (0.62, 0.59, 0.54)), (0.62, (1.10, 1.08, 1.05))]), 'MULTIPLY')
    sp = F._mask(N, L, F._nz(N, L, 330.0, detail=4, rough=0.7), 0.60, 0.66)
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', sp, 0.65), c, (0.110, 0.065, 0.032))
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.55
    return m
