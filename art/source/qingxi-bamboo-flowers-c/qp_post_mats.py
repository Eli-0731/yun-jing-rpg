"""Materials of the QP06b training posts: old log, laid hemp rope, field stone, trodden earth, grass.

The scans give the fine structure (light and dark, taken round their mean), the colours are ours, and every stain has a place: rain, damp and moss at the
foot, silver grey where the weather reaches, red-brown and smooth where fists and forearms land, pale torn fibres round that. ambientCG CC0, 2K, read
from workspaces/tooling/textures by qn_scan: Wood062, TreeEnd002, Bark012, Rope001, Granite002B, Rock001, Moss001; Poly Haven CC0: BrownMud
(brown_mud_02, the village's own ground).
Point data and UVs: see qp_post.
"""
import numpy as np
import bpy
import qn_furn as F
import qn_scan as S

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


class T:
    """The node shorthand of one material."""

    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.N, self.L, self.B = F._nodes(self.m)
        self._pos = None

    def M(self, op, a, b=None):
        return F._mth(self.N, self.L, op, a, b)

    def mask(self, x, lo, hi):
        return F._mask(self.N, self.L, x, lo, hi)

    def inv(self, x):
        return self.M('SUBTRACT', 1.0, x)

    def nz(self, scale, detail=6, rough=0.6, stretch=None, vec=None):
        return F._nz(self.N, self.L, scale, detail, rough, stretch, vec)

    def ramp(self, x, cols):
        return F._ramp(self.N, self.L, x, cols)

    def mix(self, f, a, b, mode='MIX'):
        return F._mix(self.N, self.L, f, a, b, mode)

    def mul(self, c, k):
        return self.mix(1.0, c, k, 'MULTIPLY')

    def times(self, c, f):
        cb = self.N.new('ShaderNodeCombineXYZ')
        for q in range(3):
            self.L.new(f, cb.inputs[q])
        return self.mul(c, cb.outputs[0])

    def grey(self, col, asset, lo=0.3, hi=2.0, power=1.0):
        bw = self.N.new('ShaderNodeRGBToBW'); self.L.new(col, bw.inputs[0])
        r = self.M('MINIMUM', self.M('MAXIMUM', self.M('DIVIDE', bw.outputs[0], mean_lum(asset)), lo), hi)
        return self.M('POWER', r, power) if power != 1.0 else r

    def attr(self, name):
        a = self.N.new('ShaderNodeAttribute'); a.attribute_name = name
        return a.outputs['Fac']

    def uv(self, name):
        u = self.N.new('ShaderNodeUVMap'); u.uv_map = name
        return u.outputs['UV']

    def xyz(self, vec):
        s = self.N.new('ShaderNodeSeparateXYZ'); self.L.new(vec, s.inputs[0])
        return s.outputs[0], s.outputs[1], s.outputs[2]

    def geo(self, what):
        return self.N.new('ShaderNodeNewGeometry').outputs[what]

    def place(self, vec, sx, sy):
        mp = self.N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (sx, sy, 1)
        self.L.new(vec, mp.inputs['Vector'])
        return mp.outputs['Vector']

    def bump(self, h, strength, dist, normal=None):
        if isinstance(strength, (int, float)):
            return F._bump(self.N, self.L, h, strength, dist, normal)
        o = F._bump(self.N, self.L, h, 1.0, dist, normal)
        self.L.new(strength, o.node.inputs['Strength'])
        return o

    def done(self, col, rough, normal=None):
        for k, x in (('Base Color', col), ('Roughness', rough), ('Normal', normal)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                self.B.inputs[k].default_value = x
            else:
                self.L.new(x, self.B.inputs[k])
        return self.m


def moss_col(t, tile=0.24, lo=(0.030, 0.034, 0.008), hi=(0.150, 0.145, 0.030)):
    """Living moss: the scan's tufts (light and dark), olive to yellow-green. Returns (colour, height)."""
    q = S.pbr(t.N, t.L, 'Moss001', S.box_vec(t.N, t.L, tile), box=True, blend=0.3, keys=('Color', 'Displacement'))
    f = t.M('ADD', t.M('MULTIPLY', t.grey(q['Color'], 'Moss001', 0.2, 2.2), 0.42), t.M('SUBTRACT', t.M('MULTIPLY', t.nz(5.0, 4), 0.5), 0.17))
    return t.ramp(f, [(0.12, lo), (0.80, hi)]), S.to_fac(t.N, t.L, q['Displacement'])


def bend_round_knots(t, uv, knots):
    """The grain parts and closes again round every knot, like water round a stone. knots: (u, v, size) in GrainUV metres.
    Returns (the bent uv, how far out of the nearest knot: 0 middle, 1 its edge, the place inside it as x, y -1..1)"""
    M = t.M
    u, v, _ = t.xyz(uv)
    v2, far, at = v, None, None
    for ku, kv, size in knots:
        r = 0.66 * size                                                                # half as wide again along the grain as across it
        X = M('DIVIDE', M('SUBTRACT', u, ku), r * 1.5)
        Y = M('DIVIDE', M('SUBTRACT', v, kv), r)
        d2 = M('ADD', M('MULTIPLY', X, X), M('MULTIPLY', Y, Y))
        v2 = M('SUBTRACT', v2, M('MULTIPLY', M('DIVIDE', M('MULTIPLY', Y, r), M('MAXIMUM', d2, 1.0)), t.inv(t.mask(d2, 6.0, 16.0))))
        d = M('SQRT', d2)
        far = d if far is None else M('MINIMUM', far, d)
        q = t.N.new('ShaderNodeCombineXYZ'); t.L.new(X, q.inputs[0]); t.L.new(Y, q.inputs[1])
        at = q.outputs[0] if at is None else t.mix(M('LESS_THAN', d, 1.2), at, q.outputs[0])
    if far is None:
        return uv, None, None
    c = t.N.new('ShaderNodeCombineXYZ'); t.L.new(u, c.inputs[0]); t.L.new(v2, c.inputs[1])
    return c.outputs[0], far, at


def log(name, base=(0.182, 0.116, 0.069), silver=0.38, moss=0.8, climb=0.34, polish=(0.158, 0.088, 0.046), raw=(0.345, 0.222, 0.128), fresh=0.0, wet=0.6, top_moss=0.0, knots=(), turn=0.0, patches=(), rings=0.0, stains=0.50, kgrey=0.0, perch=(), flake=0.0, under=(0.335, 0.215, 0.122), fork=False):
    """The skin of an old log. silver: how grey the weather has made it; climb: how high moss gets (m); polish, raw: the beaten wood and the torn
    fibres round it; fresh: 0-1, a post put in lately (pale, few stains); patches: where else moss sits, (x, z, half width, half height);
    rings: how clearly the growth rings show on the sawn top; stains: dark runs down the side; kgrey: how far the knots have gone grey like the wood;
    perch: cushions of moss along the top of a lying pole, (x, half length, how much); flake: how much of the grey outer skin has come off in long
    thin scales, under: the warm wood that shows there; fork: near the joint
    of two limbs the grain follows the joint, the same on both (attributes seam, sv, pit)"""
    t = T(name)
    M = t.M
    uv, kd, kxy = bend_round_knots(t, t.uv('GrainUV'), knots)
    P = t.geo('Position'); px, py, pz = t.xyz(P)
    nx, ny, nup = t.xyz(t.geo('Normal'))
    if fork:
        cm = t.N.new('ShaderNodeCombineXYZ'); t.L.new(M('ADD', pz, 3.7), cm.inputs[0]); t.L.new(M('MULTIPLY', t.attr('sv'), 1.4), cm.inputs[1])
        tg = t.nz(1.0, 4, 0.60, (2.6, 40.0, 1.0), cm.outputs[0])                                       # one grain goes over into the other in long tongues
        uv = t.mix(t.mask(M('ADD', t.attr('seam'), M('MULTIPLY', M('SUBTRACT', tg, 0.5), 1.5)), 0.49, 0.51), uv, cm.outputs[0])
    hol, end, crack, bark, cleft = (t.attr(k) for k in ('hol', 'end', 'crack', 'bark', 'cleft'))
    # --- the wood itself
    q = S.pbr(t.N, t.L, 'Wood062', t.place(uv, 1 / 1.15, 1 / 0.46))
    c = t.times(base, t.grey(q['Color'], 'Wood062', 0.20, 2.4, 1.45))
    fib = t.nz(1.0, 5, 0.62, (4.0, 150.0, 1.0), uv)                                                     # single fibres
    c = t.mul(c, t.ramp(fib, [(0.30, (0.60, 0.58, 0.55)), (0.52, (1, 1, 1)), (0.74, (1.42, 1.38, 1.31))]))
    broad = t.nz(1.0, 5, 0.6, (1.3, 11.0, 1.0), uv)                                                     # staves of lighter and darker wood
    c = t.mul(c, t.ramp(broad, [(0.32, (0.58, 0.55, 0.52)), (0.52, (1, 1, 1)), (0.70, (1.40, 1.32, 1.20))]))
    out = M('ADD', M('ADD', 0.45, M('MULTIPLY', nup, 0.5)), M('MULTIPLY', ny, -0.12))
    wx = t.mask(M('ADD', out, M('MULTIPLY', M('SUBTRACT', t.nz(1.0, 5, 0.6, (1.6, 7.0, 1.0), uv), 0.5), 2.0)), 0.05, 0.85)
    bw = t.N.new('ShaderNodeRGBToBW'); t.L.new(c, bw.inputs[0])
    c = t.mix(M('MULTIPLY', wx, silver), c, t.times((1.50, 1.36, 1.17), bw.outputs[0]))
    # --- fine drying checks between the modelled cracks
    chk = t.mask(t.nz(1.0, 6, 0.60, (1.5, 40.0, 1.0), uv), 0.600, 0.628)
    chk2 = t.mask(t.nz(1.0, 4, 0.55, (0.9, 17.0, 1.0), M_off(t, uv, 3.3)), 0.632, 0.655)
    chk = M('MAXIMUM', chk, chk2)
    c = t.mix(M('MULTIPLY', chk, 0.88 - 0.35 * fresh), c, (0.014, 0.010, 0.007))
    h = M('ADD', M('MULTIPLY', S.to_fac(t.N, t.L, q['Displacement']), 0.9), M('MULTIPLY', fib, 0.65))
    h = M('SUBTRACT', M('ADD', h, M('MULTIPLY', broad, 0.8)), M('MULTIPLY', chk, 1.4))
    if flake:                                                                                          # the weathered skin comes off in scales along the grain; their edges are sharp
        s1 = t.nz(1.0, 6, 0.62, (5.0, 27.0, 1.0), M_off(t, uv, 7.1))
        s2 = t.nz(1.0, 5, 0.60, (11.0, 70.0, 1.0), M_off(t, uv, 1.9))
        more = M('MULTIPLY', M('SUBTRACT', t.nz(3.1, 4, 0.6, vec=P), 0.5), 0.34)                         # here and there, not all over
        e1 = M('ADD', M('ADD', s1, more), 0.085 * (flake - 1.0))
        off_ = M('MAXIMUM', t.mask(e1, 0.548, 0.562), M('MULTIPLY', t.mask(M('ADD', M('ADD', s2, more), 0.085 * (flake - 1.0)), 0.590, 0.606), 0.75))
        off_ = M('MULTIPLY', off_, t.inv(M('MULTIPLY', chk, 0.9)))
        lip = M('MULTIPLY', t.mask(e1, 0.526, 0.548), t.inv(t.mask(e1, 0.548, 0.562)))
        uc = t.times(under, t.grey(q['Color'], 'Wood062', 0.35, 2.0, 1.1))
        uc = t.mul(uc, t.ramp(fib, [(0.30, (0.58, 0.53, 0.48)), (0.52, (1, 1, 1)), (0.74, (1.30, 1.27, 1.20))]))
        uc = t.mix(t.mask(t.nz(1.0, 4, 0.6, (2.5, 20.0, 1.0), uv), 0.40, 0.66), uc, t.mul(uc, (0.58, 0.60, 0.64)))      # the older scars have begun to grey
        c = t.mix(M('MULTIPLY', lip, 0.45), c, t.mul(c, (0.52, 0.47, 0.43)))
        c = t.mix(M('MULTIPLY', off_, 0.86), c, uc)
        h = M('SUBTRACT', h, M('MULTIPLY', off_, 0.75))
    # --- knots: the end of a branch, hard and dark, ringed, loose at its edge; the grain close round it is darker too
    if kd:
        kd = M('ADD', kd, M('MULTIPLY', M('SUBTRACT', t.nz(75.0, 4, 0.6, vec=P), 0.5), 0.42))
        ink = t.inv(t.mask(kd, 0.90, 1.02))
        cu, cv, cr = S.log_end_disk('TreeEnd002')                                                       # a branch has rings and checks like any log: the same scan
        mp = t.N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (cr * 0.80, cr * 0.80, 1); mp.inputs['Location'].default_value = (cu, cv, 0)
        mp.inputs['Rotation'].default_value = (0, 0, 0.8)
        kv = t.N.new('ShaderNodeSeparateColor'); t.L.new(kxy, kv.inputs[0])
        kw = t.N.new('ShaderNodeCombineXYZ'); t.L.new(kv.outputs[0], kw.inputs[0]); t.L.new(kv.outputs[1], kw.inputs[1]); t.L.new(kw.outputs[0], mp.inputs['Vector'])
        e = S.pbr(t.N, t.L, 'TreeEnd002', mp.outputs['Vector'], keys=('Color', 'Displacement'))
        kc = t.times((0.044, 0.027, 0.0165), t.grey(e['Color'], 'TreeEnd002', 0.08, 2.6, 2.6))
        kc = t.mul(kc, t.ramp(t.nz(140.0, 5, 0.7, vec=P), [(0.36, (0.45, 0.42, 0.40)), (0.52, (1, 1, 1)), (0.66, (1.55, 1.50, 1.42))]))
        if kgrey:
            kb = t.N.new('ShaderNodeRGBToBW'); t.L.new(kc, kb.inputs[0])
            kc = t.mix(kgrey, kc, t.times((1.42, 1.24, 1.04), kb.outputs[0]))
        gap = M('MULTIPLY', t.mask(kd, 0.80, 0.92), t.inv(t.mask(kd, 1.00, 1.14)))                      # the dead bark round it
        pith = M('MULTIPLY', t.inv(t.mask(kd, 0.10, 0.34)), 0.75)
        kn = t.N.new('ShaderNodeVectorMath'); kn.operation = 'NORMALIZE'; t.L.new(kw.outputs[0], kn.inputs[0])       # checks running out from its heart
        kr = t.inv(t.mask(M('ABSOLUTE', M('SUBTRACT', t.nz(2.6, 2, 0.5, vec=kn.outputs[0]), 0.5)), 0.006, 0.030))
        kr = M('MULTIPLY', kr, t.inv(t.mask(kd, 0.55, 0.95)))
        dark = M('MAXIMUM', M('MAXIMUM', M('MULTIPLY', gap, 0.80), pith), M('MULTIPLY', kr, 0.85))
        c = t.mix(M('MULTIPLY', t.inv(t.mask(kd, 0.95, 1.9)), 0.50), c, t.mul(c, (0.52, 0.44, 0.37)))
        c = t.mix(M('MULTIPLY', ink, 0.92), c, kc)
        c = t.mix(dark, c, (0.016, 0.010, 0.007))
        h = t.mix(ink, h, M('SUBTRACT', M('ADD', 0.6, M('MULTIPLY', S.to_fac(t.N, t.L, e['Displacement']), 0.7)), M('MULTIPLY', dark, 1.3)))
    rough = t.ramp(fib, [(0.3, (0.92, 0.92, 0.92)), (0.7, (0.80, 0.80, 0.80))])
    # --- a side split away: the clean inside of the log, browner, in long ribs
    rib = t.nz(1.0, 6, 0.66, (2.6, 62.0, 1.0), uv)
    ccol = t.times(tuple(1.10 * b * k for b, k in zip(base, (1.06, 1.0, 0.92))), M('ADD', 0.30, M('MULTIPLY', rib, 1.45)))
    ccol = t.times(ccol, t.grey(q['Color'], 'Wood062', 0.4, 1.8, 0.8))
    cg = t.N.new('ShaderNodeRGBToBW'); t.L.new(ccol, cg.inputs[0])
    ccol = t.mix(M('MULTIPLY', t.mask(broad, 0.36, 0.60), 0.75), ccol, t.times((1.28, 1.18, 1.05), cg.outputs[0]))
    c = t.mix(M('MULTIPLY', cleft, 0.85), c, ccol)
    # --- bark
    bq = S.pbr(t.N, t.L, 'Bark012', S.uv_vec(t.N, t.L, 'GrainUV', scale=(1 / 0.62, 1 / 0.62), swap=True), keys=('Color', 'Displacement'))
    bcol = t.times((0.118, 0.080, 0.052), t.grey(bq['Color'], 'Bark012', 0.25, 2.2, 1.8))
    bcol = t.mul(bcol, t.ramp(t.nz(7.0, 6, 0.66, vec=P), [(0.35, (0.62, 0.62, 0.62)), (0.55, (1, 1, 1)), (0.70, (1.36, 1.40, 1.30))]))
    bk = t.mask(M('ADD', bark, M('MULTIPLY', M('SUBTRACT', t.nz(38.0, 4, vec=P), 0.5), 0.5)), 0.42, 0.58)
    edge = M('MULTIPLY', M('MULTIPLY', bark, t.inv(bark)), 4.0)
    c = t.mix(M('MULTIPLY', t.mask(edge, 0.15, 0.9), 0.55), c, t.mul(c, (0.45, 0.38, 0.32)))
    c = t.mix(bk, c, bcol)
    # --- where it is beaten: torn pale fibres outside, dark red-brown and smooth inside
    tongue = t.nz(1.0, 4, 0.62, (5.0, 95.0, 1.0), uv)                                                   # long upright tongues
    wide_ = t.nz(1.0, 3, 0.55, (3.0, 24.0, 1.0), uv)
    u = M('ADD', hol, M('ADD', M('MULTIPLY', M('SUBTRACT', tongue, 0.5), 0.52), M('MULTIPLY', M('SUBTRACT', wide_, 0.5), 0.40)))
    inn = t.inv(t.mask(u, 0.58, 0.88))
    far = M('ADD', 0.92, M('ADD', M('MULTIPLY', t.mask(end, 0.35, 0.95), 0.12), M('MULTIPLY', M('SUBTRACT', wide_, 0.5), 0.30)))      # wood tears along its fibres: far up and down, hardly sideways
    torn = M('MULTIPLY', t.inv(t.mask(M('SUBTRACT', u, far), 0.0, 0.08)), t.inv(M('MULTIPLY', inn, 0.92)))
    torn = M('MULTIPLY', torn, M('ADD', 0.30, M('MULTIPLY', t.mask(M('ADD', end, M('MULTIPLY', M('SUBTRACT', broad, 0.5), 0.9)), 0.30, 0.85), 0.70)))
    hair = t.nz(1.0, 4, 0.7, (9.0, 300.0, 1.0), uv)
    rc = t.times(raw, M('ADD', 0.10, M('MULTIPLY', hair, 1.75)))
    rc = t.mul(rc, t.ramp(tongue, [(0.34, (0.55, 0.48, 0.42)), (0.50, (0.95, 0.93, 0.90)), (0.68, (1.24, 1.21, 1.15))]))
    rc = t.times(rc, t.grey(q['Color'], 'Wood062', 0.45, 1.6, 0.8))
    rg = t.N.new('ShaderNodeRGBToBW'); t.L.new(rc, rg.inputs[0])
    rc = t.mix(M('MULTIPLY', t.mask(M('ADD', wide_, M('MULTIPLY', M('SUBTRACT', u, 0.95), 0.7)), 0.44, 0.62), 0.58), rc, t.times((0.80, 0.70, 0.58), rg.outputs[0]))   # last year's fibres have gone grey
    c = t.mix(M('MULTIPLY', torn, 0.90), c, rc)
    pc = t.times(polish, t.grey(q['Color'], 'Wood062', 0.35, 1.9, 1.15))                                   # the same wood, its grain runs on, pressed smooth
    pc = t.mul(pc, t.ramp(fib, [(0.30, (0.84, 0.82, 0.80)), (0.52, (1, 1, 1)), (0.74, (1.15, 1.14, 1.11))]))
    pc = t.mul(pc, t.ramp(broad, [(0.32, (0.68, 0.63, 0.58)), (0.52, (1, 1, 1)), (0.70, (1.30, 1.24, 1.16))]))
    mid = t.inv(t.mask(M('ADD', hol, M('MULTIPLY', M('SUBTRACT', t.nz(6.0, 4, vec=P), 0.5), 0.9)), 0.0, 0.70))      # most blows land in the middle: paler, smoothest
    pc = t.mix(M('MULTIPLY', mid, 0.85), pc, t.mul(pc, (1.72, 1.74, 1.74)))
    pc = t.mix(M('MULTIPLY', t.mask(t.nz(13.0, 6, 0.68, vec=P), 0.52, 0.68), 0.50), pc, t.mul(pc, (0.55, 0.49, 0.44)))   # sweat and dirt
    pc = t.mix(M('MULTIPLY', chk, 0.48), pc, (0.020, 0.010, 0.006))
    c = t.mix(M('MULTIPLY', inn, 0.96), c, pc)
    rough = t.mix(torn, rough, (0.94, 0.94, 0.94))
    rough = t.mix(inn, rough, t.ramp(M('ADD', M('MULTIPLY', mid, 0.55), M('MULTIPLY', M('SUBTRACT', t.nz(24.0, 5, vec=P), 0.5), 0.55)), [(0.0, (0.66, 0.66, 0.66)), (0.75, (0.34, 0.34, 0.34))]))
    # --- worn arrises are paler, hollows darker
    c = t.mul(c, t.ramp(t.geo('Pointiness'), [(0.43, (0.34, 0.31, 0.28)), (0.490, (1, 1, 1)), (0.525, (1, 1, 1)), (0.60, (1.42, 1.36, 1.26))]))
    # --- the sawn top
    cap = t.uv('CapUV'); cx, _, _ = t.xyz(cap)
    ln = t.N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; t.L.new(cap, ln.inputs[0])
    worn = t.mask(M('ADD', t.attr('knot'), M('MULTIPLY', M('SUBTRACT', t.nz(55.0, 4, 0.65, vec=P), 0.5), 1.1)), 0.30, 0.85)       # end grain runs out raggedly over the worn edge
    is_cap = M('MULTIPLY', M('GREATER_THAN', cx, -5.0), t.inv(worn))
    cu, cv, cr = S.log_end_disk('TreeEnd002')
    mp = t.N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (cr * 0.96, cr * 0.96, 1); mp.inputs['Location'].default_value = (cu, cv, 0); mp.inputs['Rotation'].default_value = (0, 0, turn)
    t.L.new(cap, mp.inputs['Vector'])
    e = S.pbr(t.N, t.L, 'TreeEnd002', mp.outputs['Vector'], keys=('Color', 'Displacement'))
    g = sum(base) / 3
    ek = tuple((0.95 + 0.10 * fresh) * (0.68 * b + 0.32 * g * w) for b, w in zip(base, (1.15, 1.0, 0.82)))
    ec = t.times(ek, t.grey(e['Color'], 'TreeEnd002', 0.12, 1.6, 2.3))
    ec = t.mul(ec, t.ramp(t.nz(18.0, 6, 0.68, vec=P), [(0.34, (0.42, 0.40, 0.37)), (0.52, (1, 1, 1)), (0.68, (1.35, 1.34, 1.28))]))
    if rings:
        rv = t.N.new('ShaderNodeCombineXYZ'); t.L.new(M('ADD', M('MULTIPLY', ln.outputs['Value'], 15.0), M('MULTIPLY', t.nz(9.0, 3, 0.5, vec=P), 1.6)), rv.inputs[0])
        yr = t.nz(1.0, 2, 0.45, vec=rv.outputs[0])
        ec = t.mix(rings, ec, t.mul(ec, t.ramp(yr, [(0.36, (0.38, 0.33, 0.28)), (0.47, (0.92, 0.90, 0.87)), (0.60, (1.42, 1.38, 1.30))])))
    nm = t.N.new('ShaderNodeVectorMath'); nm.operation = 'NORMALIZE'; t.L.new(cap, nm.inputs[0])                      # hair cracks running out from the heart
    k1 = M('ABSOLUTE', M('SUBTRACT', t.nz(6.0, 3, 0.55, vec=nm.outputs[0]), 0.5))
    k1 = M('MULTIPLY', t.inv(t.mask(k1, 0.004, 0.020)), M('MULTIPLY', t.mask(t.nz(9.0, 2, vec=P), 0.38, 0.55), t.mask(ln.outputs['Value'], 0.08, 0.25)))
    ec = t.mix(M('MULTIPLY', k1, 0.88), ec, (0.012, 0.009, 0.006))
    c = t.mix(is_cap, c, ec)
    h = t.mix(is_cap, h, M('SUBTRACT', M('MULTIPLY', S.to_fac(t.N, t.L, e['Displacement']), 1.1), M('MULTIPLY', k1, 1.5)))
    if fork:                                                                                           # the corner between two limbs: dirt and rot, always damp
        pit = t.mask(M('ADD', t.attr('pit'), M('MULTIPLY', M('SUBTRACT', t.nz(60.0, 5, 0.65, vec=P), 0.5), 0.9)), 0.35, 0.80)
        c = t.mix(M('MULTIPLY', pit, 0.80), c, t.mul(t.ramp(t.nz(160.0, 4, 0.7, vec=P), [(0.35, (0.030, 0.021, 0.014)), (0.65, (0.085, 0.062, 0.042))]), (1, 1, 1)))
    # --- inside the cracks it is dark, and rain has carried dirt out along their lips
    deep = t.mask(crack, 0.02, 0.24)
    c = t.mix(M('MULTIPLY', deep, 0.98), c, (0.011, 0.008, 0.006))
    # --- rain, damp and moss at the foot
    n1, n2 = t.nz(4.5, 6, 0.66, (1, 1, 0.45), P), t.nz(17.0, 5, 0.7, vec=P)
    run = M('MULTIPLY', t.mask(t.nz(1.0, 5, 0.6, (0.7, 15.0, 1.0), uv), 0.54, 0.70), t.inv(M('MAXIMUM', torn, inn)))
    c = t.mix(M('MULTIPLY', run, stains), c, t.mul(c, (0.45, 0.42, 0.39)))
    damp = t.inv(t.mask(M('SUBTRACT', pz, M('MULTIPLY', n1, 0.50)), -0.08, 0.20))
    c = t.mix(M('MULTIPLY', damp, wet), c, t.mul(c, (0.36, 0.35, 0.31)))
    lvl = M('MULTIPLY', M('MAXIMUM', M('ADD', t.inv(M('DIVIDE', pz, climb)), M('MULTIPLY', ny, 0.18)), -1.0), 0.25)
    spread = M('ADD', M('MULTIPLY', n1, 0.55), M('MULTIPLY', n2, 0.55))
    mk = M('MULTIPLY', t.mask(M('ADD', spread, lvl), 0.700, 0.770), moss)
    if top_moss:
        n3 = M('ADD', M('MULTIPLY', t.nz(9.0, 6, 0.68, vec=P), 0.7), M('MULTIPLY', t.nz(40.0, 4, vec=P), 0.3))
        up = M('MAXIMUM', t.mask(nup, 0.35, 0.8), M('MULTIPLY', t.mask(M('ADD', pz, M('MULTIPLY', n1, 0.3)), top_moss - 0.05, top_moss + 0.1), 0.75))
        mk = M('MAXIMUM', mk, M('MULTIPLY', t.mask(n3, 0.53, 0.60), up))
    for x0, z0, rx, rz in patches:
        d = M('SQRT', M('ADD', M('POWER', M('ABSOLUTE', M('DIVIDE', M('SUBTRACT', px, x0), rx)), 2.0), M('POWER', M('ABSOLUTE', M('DIVIDE', M('SUBTRACT', pz, z0), rz)), 2.0)))
        mk = M('MAXIMUM', mk, t.mask(M('SUBTRACT', M('ADD', 0.72, M('MULTIPLY', M('SUBTRACT', M('ADD', M('MULTIPLY', n1, 0.55), M('MULTIPLY', n2, 0.45)), 0.5), 5.2)), d), 0.02, 0.22))
    for x0, hw, k in perch:
        d2 = M('POWER', M('ABSOLUTE', M('DIVIDE', M('SUBTRACT', px, x0), hw)), 2.0)
        e = M('ADD', M('MULTIPLY', nup, 0.42), M('ADD', M('MULTIPLY', M('SUBTRACT', t.nz(26.0, 5, 0.62, vec=P), 0.5), 2.6), M('MULTIPLY', M('SUBTRACT', t.nz(85.0, 4, 0.65, vec=P), 0.5), 1.7)))
        mk = M('MAXIMUM', mk, t.mask(M('SUBTRACT', M('ADD', e, k), M('MULTIPLY', d2, 0.55)), 0.62, 0.86))
    mc, mh = moss_col(t, 0.20)
    c = t.mix(M('MULTIPLY', mk, 0.93), c, mc)
    rough = t.mix(M('MAXIMUM', mk, t.mask(crack, 0.0, 0.3)), rough, (0.95, 0.95, 0.95))
    # --- relief
    lit = t.inv(t.mask(crack, 0.0, 0.10))                                                                # (none inside a crack: its walls are few texels wide)
    smooth_h = M('MULTIPLY', h, t.inv(M('MULTIPLY', inn, 0.72)))
    n = t.bump(smooth_h, M('MULTIPLY', lit, 0.85), 0.0042)
    n = t.bump(M('MULTIPLY', torn, M('ADD', M('MULTIPLY', tongue, 1.0), M('MULTIPLY', hair, 0.9))), M('MULTIPLY', lit, 0.95), 0.0058, n)
    n = t.bump(M('MULTIPLY', bk, S.to_fac(t.N, t.L, bq['Displacement'])), M('MULTIPLY', lit, 0.9), 0.0085, n)
    n = t.bump(M('MULTIPLY', cleft, rib), M('MULTIPLY', lit, 0.95), 0.0095, n)
    n = t.bump(M('MULTIPLY', mk, M('ADD', mh, 0.5)), M('MULTIPLY', lit, 0.7), 0.005, n)
    bwr = t.N.new('ShaderNodeRGBToBW'); t.L.new(rough, bwr.inputs[0])
    return t.done(c, bwr.outputs[0], n)


def M_off(t, uv, k):
    v = t.N.new('ShaderNodeVectorMath'); v.operation = 'ADD'; v.inputs[1].default_value = (k, k * 0.61, 0)
    t.L.new(uv, v.inputs[0])
    return v.outputs[0]


def fray(name, raw=(0.345, 0.222, 0.128)):
    """Slivers of torn wood: pale inside, some grey from last year."""
    t = T(name)
    uv = t.uv('GrainUV')
    f = t.nz(1.0, 4, 0.66, (12.0, 420.0, 1.0), uv)
    c = t.times(raw, t.M('ADD', 0.35, t.M('MULTIPLY', f, 1.35)))
    c = t.mul(c, t.ramp(t.attr('tv'), [(0.0, (0.55, 0.52, 0.50)), (0.30, (0.88, 0.84, 0.80)), (0.7, (1.08, 1.03, 0.97)), (1.0, (1.34, 1.27, 1.13))]))
    c = t.mul(c, t.ramp(t.attr('knot'), [(0.0, (0.46, 0.42, 0.38)), (0.45, (0.92, 0.91, 0.90)), (1.0, (1.12, 1.11, 1.09))]))      # (along the splinter: 0 root, 1 point)
    return t.done(c, 0.93, t.bump(f, 0.6, 0.0008))


def rope(name, base=(0.300, 0.205, 0.110), r=0.0145, dirt=1.0, damp=0.0):
    """Hand-laid hemp of radius r, three strands; the dark lines between them lie on the modelled valleys (qp_post.cord_mesh, same lay)."""
    t = T(name)
    M = t.M
    uv = t.uv('GrainUV')
    qu, qv, _ = t.xyz(uv)
    s = M('MULTIPLY', M('ADD', M('DIVIDE', qv, 2 * 3.14159265 * r), M('DIVIDE', qu, 7.7 * r)), 3.0)
    x = M('SUBTRACT', M('MULTIPLY', M('FLOORED_MODULO', s, 1.0), 2.0), 1.0)
    back = M('SUBTRACT', 1.0, M('MULTIPLY', x, x))                                                        # 1 on a strand's back, 0 where two meet
    # yarns run along the strands: noise in the strands' own direction
    ang = t.N.new('ShaderNodeCombineXYZ'); t.L.new(M('MULTIPLY', s, 1.0), ang.inputs[1]); t.L.new(qu, ang.inputs[0])
    yarn = t.nz(1.0, 3, 0.6, (16.0, 7.0, 1.0), ang.outputs[0])
    fib = t.nz(1.0, 3, 0.62, (34.0, 17.0, 1.0), ang.outputs[0])
    sc = S.pbr(t.N, t.L, 'Rope001', S.uv_vec(t.N, t.L, 'GrainUV', scale=(6.0, 6.0)), keys=('Color',))
    c = t.times(base, t.grey(sc['Color'], 'Rope001', 0.5, 1.5, 0.5))
    c = t.mul(c, t.ramp(fib, [(0.32, (0.48, 0.44, 0.38)), (0.50, (1, 1, 1)), (0.68, (1.52, 1.47, 1.36))]))
    c = t.mul(c, t.ramp(yarn, [(0.34, (0.70, 0.67, 0.62)), (0.55, (1, 1, 1)), (0.70, (1.22, 1.20, 1.14))]))
    P = t.geo('Position'); _, _, pz = t.xyz(P)
    c = t.mul(c, t.ramp(t.nz(21.0, 6, 0.68, vec=P), [(0.36, (1 - 0.55 * dirt, 1 - 0.58 * dirt, 1 - 0.60 * dirt)), (0.58, (1.06, 1.05, 1.03))]))
    bw = t.N.new('ShaderNodeRGBToBW'); t.L.new(c, bw.inputs[0])
    c = t.mix(M('MULTIPLY', t.mask(t.nz(5.0, 5, vec=P), 0.42, 0.66), 0.55 * dirt), c, t.times((1.32, 1.22, 1.06), bw.outputs[0]))        # weathered grey
    c = t.mix(M('MULTIPLY', t.inv(t.mask(back, 0.06, 0.62)), 0.80), c, t.mul(c, (0.22, 0.17, 0.12)))
    if damp:
        c = t.mix(M('MULTIPLY', t.inv(t.mask(M('SUBTRACT', pz, M('MULTIPLY', t.nz(8.0, 5, vec=P), 0.25)), 0.10, damp)), 0.55), c, t.mul(c, (0.42, 0.42, 0.34)))
    k = r / 0.0145
    n = t.bump(M('ADD', M('MULTIPLY', M('POWER', M('MAXIMUM', back, 0.0), 0.6), 0.8), M('ADD', M('MULTIPLY', yarn, 0.25), M('MULTIPLY', fib, 0.24))), 0.95, 0.0034 * k)
    return t.done(c, 0.93, n)


def hemp_fray(name, base=(0.300, 0.205, 0.110)):
    return rope(name, base)


def stone(name, cols=((0.092, 0.071, 0.049), (0.238, 0.186, 0.130)), moss=0.7):
    """Warm grey-brown granite field stones, dirty at the ground, mossed on the shaded side."""
    t = T(name)
    M = t.M
    P = t.geo('Position'); px, py, pz = t.xyz(P); _, ny, nup = t.xyz(t.geo('Normal'))
    c = t.ramp(t.nz(2.6, 8, 0.62), [(0.30, cols[0]), (0.70, cols[1])])
    c = t.mul(c, t.ramp(t.attr('tv'), [(0.0, (0.70, 0.71, 0.73)), (0.5, (1, 1, 1)), (1.0, (1.32, 1.24, 1.12))]))
    c = t.mul(c, t.ramp(t.nz(14.0, 8, 0.72), [(0.32, (0.60, 0.59, 0.57)), (0.50, (1, 1, 1)), (0.70, (1.30, 1.27, 1.21))]))
    gr = S.pbr(t.N, t.L, 'Granite002B', S.box_vec(t.N, t.L, 0.36), box=True, blend=0.2, keys=('Color',))
    c = t.times(c, t.grey(gr['Color'], 'Granite002B', 0.30, 1.5, 1.05))
    r1 = S.pbr(t.N, t.L, 'Rock001', S.box_vec(t.N, t.L, 0.6), box=True, blend=0.3, keys=('Color', 'Displacement'))
    c = t.times(c, t.grey(r1['Color'], 'Rock001', 0.5, 1.6, 0.8))
    li = t.mask(t.nz(11.0, 8, 0.72), 0.60, 0.65)
    c = t.mix(M('MULTIPLY', li, 0.40), c, (0.30, 0.30, 0.245))
    c = t.mul(c, t.ramp(t.geo('Pointiness'), [(0.43, (0.48, 0.45, 0.41)), (0.495, (1, 1, 1)), (0.52, (1, 1, 1)), (0.60, (1.34, 1.30, 1.21))]))
    n1 = t.nz(9.0, 6, 0.66, vec=P)
    low = t.inv(t.mask(M('SUBTRACT', pz, M('MULTIPLY', n1, 0.05)), -0.012, 0.022))
    c = t.mix(M('MULTIPLY', low, 0.75), c, (0.085, 0.062, 0.040))
    mk = M('MULTIPLY', t.mask(M('ADD', n1, M('ADD', M('MULTIPLY', ny, 0.10), M('MULTIPLY', M('SUBTRACT', 0.05, pz), 0.9))), 0.55, 0.61), moss)
    mc, mh = moss_col(t, 0.20)
    c = t.mix(M('MULTIPLY', mk, 0.92), c, mc)
    h = M('ADD', M('MULTIPLY', S.to_fac(t.N, t.L, r1['Displacement']), 0.8), M('MULTIPLY', t.nz(46.0, 8, 0.72), 0.7))
    n = t.bump(h, 0.7, 0.005)
    return t.done(c, 0.88, t.bump(M('MULTIPLY', mk, M('ADD', mh, 0.6)), 0.8, 0.005, n))


def mud(t, base, tile=1.3):
    """The village's own ground: the mud scan its yards and roads are made of (brown_mud_02), in the colour of the road pieces. (colour, height)"""
    M, P = t.M, t.geo('Position')
    q = S.pbr(t.N, t.L, 'BrownMud', S.box_vec(t.N, t.L, tile), box=True, blend=0.2, keys=('Color', 'Displacement'))
    c = t.times(base, t.grey(q['Color'], 'BrownMud', 0.45, 2.0, 0.85))
    c = t.mul(c, t.ramp(t.nz(3.2, 6, 0.65, vec=P), [(0.32, (0.80, 0.77, 0.74)), (0.50, (1, 1, 1)), (0.70, (1.16, 1.14, 1.10))]))
    pb = t.mask(t.nz(105.0, 3, 0.6, vec=P), 0.60, 0.68)                                                    # grit
    c = t.mix(M('MULTIPLY', pb, 0.55), c, (0.330, 0.275, 0.205))
    return c, M('ADD', M('MULTIPLY', S.to_fac(t.N, t.L, q['Displacement']), 1.2), M('ADD', M('MULTIPLY', pb, 0.28), M('MULTIPLY', t.grey(q['Color'], 'BrownMud', 0.4, 1.8), 0.25)))


def ground(name):
    """A plain of that ground to look at the posts on."""
    t = T(name)
    c, h = mud(t, (0.214, 0.143, 0.084), 2.2)
    mp = t.N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, 0.9); mp.inputs['Scale'].default_value = (0.31, 0.31, 0.31)
    t.L.new(t.geo('Position'), mp.inputs['Vector'])                                                         # a second, turned copy hides the repeat
    q = S.pbr(t.N, t.L, 'BrownMud', mp.outputs['Vector'], keys=('Color',))
    c = t.mix(t.mask(t.nz(0.9, 5, vec=t.geo('Position')), 0.40, 0.58), c, t.times((0.214, 0.143, 0.084), t.grey(q['Color'], 'BrownMud', 0.45, 2.0, 0.85)))
    return t.done(c, 0.96, t.bump(h, 0.8, 0.010))


def soil(name, base=(0.206, 0.138, 0.081), moss=0.6):
    """The training ground's beaten earth heaped round the foot; darker and mossed against the wood (hol 0), the ground's own colour where it runs out (1)."""
    t = T(name)
    M = t.M
    P = t.geo('Position')
    c, mh_ = mud(t, base)
    hol = t.attr('hol')
    c = t.mix(M('MULTIPLY', t.inv(t.mask(M('ADD', hol, M('MULTIPLY', M('SUBTRACT', t.nz(9.0, 5, vec=P), 0.5), 0.5)), 0.0, 0.60)), 0.60), c, t.mul(c, (0.50, 0.48, 0.44)))
    mk = M('MULTIPLY', t.mask(M('SUBTRACT', t.nz(7.0, 6, 0.68, vec=P), M('MULTIPLY', hol, 0.17)), 0.44, 0.52), moss)
    mc, mh = moss_col(t, 0.20)
    c = t.mix(M('MULTIPLY', mk, 0.9), c, mc)
    return t.done(c, 0.96, t.bump(M('ADD', mh_, M('MULTIPLY', mk, mh)), 0.85, 0.0075))


def blade(name):
    """Grass: dark at the root, yellowing tips (attribute crack runs 0 at the root to 1 at the tip)."""
    t = T(name)
    c = t.ramp(t.attr('crack'), [(0.0, (0.066, 0.072, 0.022)), (0.36, (0.150, 0.215, 0.044)), (0.80, (0.262, 0.318, 0.076)), (1.0, (0.360, 0.315, 0.115))])
    c = t.mul(c, t.ramp(t.attr('tv'), [(0.0, (0.66, 0.78, 0.7)), (0.78, (1.05, 1.0, 0.95)), (1.0, (1.75, 1.25, 1.0))]))
    return t.done(c, 0.62)
