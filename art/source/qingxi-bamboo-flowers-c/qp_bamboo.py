"""Bamboo culms, split laths, hemp lashings and field ropes for the 12/04 bamboo fences (QP04a/b/c) and stakes (QP07).

Geometry rules from the pack (C-150h-bamboo-wood-flowers.md) and the material kit (section 1):
- every culm is its own bent, tapering tube: raised node rings, a thin band of white powder just below each node, fine
  straight fibres, brown spots; new culms green, old ones straw-yellow to brown; split culms have a real groove;
- the top is cut on a slant and hollow (the wall and the inside down to the next node are modelled), or snapped and
  jagged, or (hidden joints) capped;
- joints are wrapped four or five turns of hemp rope in an X and knotted, with two short tails.

Each culm samples ONE culm of a scanned panel (qp_scan.py): ScanUV holds the panel coordinates (a band round the middle
of that culm, mirrored round the girth; the length runs down the panel), so the geometric node rings sit on the scanned
node lines. LocUV holds (girth arc in m, length in m) plus a per-culm offset for the procedural layers.
Point attributes read by the shaders: pw (white powder below a node, 0-1), cut (cut wood, rim and the inside, 0/1),
crk (split groove, 0-1), gz (height above the ground in m), tone (per culm, 0-1), wind (0 for bamboo and rope).
"""
from pathlib import Path
import json
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, noise

import qp_scan as S

HERE = Path(__file__).resolve().parent
_NODES = json.loads((HERE / 'qp_culm_nodes.json').read_text(encoding='utf-8'))['Bamboo001B']
TAU = 2 * math.pi


def culm_nodes(i):
    """Node rows of panel culm i, with a row the finder missed at the tile edge put back (the nodes are about a third
    of a tile apart)."""
    c = _NODES[i % len(_NODES)]
    nv = sorted(c['nodes_v'])
    if len(nv) >= 2:
        gaps = [(b - a) for a, b in zip(nv, nv[1:])] + [nv[0] + 1 - nv[-1]]
        step = min(gaps)
        out = list(nv)
        for k, g in enumerate(gaps):
            if g > 1.6 * step:   # one row missing inside this gap
                a = nv[k]
                out.append((a + g / 2) % 1.0)
        nv = sorted(out)
    return c['u'], c['hw'], nv


# ---------------------------------------------------------------------------------------------- shader node helpers
def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    B = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    return m, nt.nodes, nt.links, B


def attr(N, name):
    a = N.new('ShaderNodeAttribute')
    a.attribute_name = name
    return a.outputs['Fac']


def uvmap(N, name):
    n = N.new('ShaderNodeUVMap')
    n.uv_map = name
    return n.outputs['UV']


def mth(N, L, op, a, b=None, clamp=False):
    n = N.new('ShaderNodeMath')
    n.operation = op
    n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            L.new(v, n.inputs[i])
    return n.outputs[0]


def mix(N, L, fac, a, b, mode='MIX'):
    n = N.new('ShaderNodeMix')
    n.data_type = 'RGBA'
    n.blend_type = mode
    if isinstance(fac, (int, float)):
        n.inputs['Factor'].default_value = fac
    else:
        L.new(fac, n.inputs['Factor'])
    for sock, v in ((n.inputs[6], a), (n.inputs[7], b)):
        if isinstance(v, tuple):
            sock.default_value = (*v, 1.0)
        else:
            L.new(v, sock)
    return n.outputs[2]


def ramp(N, L, fac, stops):
    n = N.new('ShaderNodeValToRGB')
    el = n.color_ramp.elements
    el[0].position, el[0].color = stops[0][0], (*stops[0][1], 1)
    el[1].position, el[1].color = stops[-1][0], (*stops[-1][1], 1)
    for p, c in stops[1:-1]:
        e = el.new(p)
        e.color = (*c, 1)
    L.new(fac, n.inputs['Fac'])
    return n.outputs['Color']


def fac_ramp(N, L, fac, lo, hi):
    """0 below lo, 1 above hi (smooth)."""
    n = N.new('ShaderNodeMapRange')
    n.interpolation_type = 'SMOOTHSTEP'
    n.inputs['From Min'].default_value = lo
    n.inputs['From Max'].default_value = hi
    L.new(fac, n.inputs['Value'])
    return n.outputs['Result']


def vec_scale(N, L, vec, sx, sy, sz=1.0, off=(0.0, 0.0, 0.0)):
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (sx, sy, sz)
    mp.inputs['Location'].default_value = off
    L.new(vec, mp.inputs['Vector'])
    return mp.outputs['Vector']


def nz(N, L, vec, scale, detail=4.0, rough=0.55):
    n = N.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = rough
    L.new(vec, n.inputs['Vector'])
    return n.outputs['Fac']


def bump(N, L, h, strength=0.5, dist=0.001, normal=None):
    b = N.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = strength
    b.inputs['Distance'].default_value = dist
    L.new(h, b.inputs['Height'])
    if normal is not None:
        L.new(normal, b.inputs['Normal'])
    return b.outputs['Normal']


def huesat(N, L, col, hue=0.5, sat=1.0, val=1.0):
    return S.huesat(N, L, col, hue=hue, sat=sat, val=val)


# ---------------------------------------------------------------------------------------------- bamboo material
LOOKS = {
    # asset, hue, sat, val, powder, spots, roughness, inside colour
    # (round 2 of the design comparison: weathered tan-brown like the design views, not fresh yellow)
    'green': ('Bamboo001A', 0.50, 0.82, 0.76, 0.50, 0.40, 0.45, (0.78, 0.74, 0.52)),
    'yellow': ('Bamboo001B', 0.495, 0.90, 0.78, 0.28, 0.55, 0.52, (0.74, 0.62, 0.42)),
    'old': ('Bamboo001C', 0.50, 0.92, 0.86, 0.14, 0.65, 0.62, (0.62, 0.51, 0.36)),
    'grey': ('Bamboo001C', 0.50, 0.48, 0.96, 0.08, 0.60, 0.72, (0.58, 0.52, 0.44)),
}


def bamboo_mat(look, name=None):
    """Scanned culm colour, roughness and height from ScanUV; white powder below the nodes, brown spots, fine fibres,
    split grooves, the cut wood of rims and the inside, and mud splash at the foot from the point attributes."""
    name = name or f'M_QP_Bamboo_{look}'
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    asset, hue, sat, val, powder, spots, rough, inside = LOOKS[look]
    m, N, L, B = new_mat(name)
    suv = uvmap(N, 'ScanUV')
    t = S.pbr(N, L, asset, suv, keys=('Color', 'Roughness', 'Displacement', 'AmbientOcclusion'))
    loc = uvmap(N, 'LocUV')
    tone = attr(N, 'tone')
    c = huesat(N, L, t['Color'], hue=hue, sat=sat, val=val)
    c = mix(N, L, 0.35, c, t['AmbientOcclusion'], 'MULTIPLY')
    # per culm: a little lighter/darker and warmer/cooler
    warm = mix(N, L, tone, (0.90, 0.92, 0.95), (1.10, 1.04, 0.92))
    c = mix(N, L, 1.0, c, warm, 'MULTIPLY')
    # fine straight fibres along the length (girth 1 cm a stripe, length smooth)
    fib = nz(N, L, vec_scale(N, L, loc, 900.0, 4.0), 1.0, detail=3.0, rough=0.5)
    c = mix(N, L, 1.0, c, ramp(N, L, fib, [(0.3, (0.86, 0.85, 0.82)), (0.7, (1.06, 1.05, 1.02))]), 'MULTIPLY')
    # brown spots and streaks, longer than wide
    sp = nz(N, L, vec_scale(N, L, loc, 30.0, 8.0), 1.0, detail=6.0, rough=0.68)
    spm = mth(N, L, 'MULTIPLY', fac_ramp(N, L, sp, 0.47, 0.57), spots)
    c = mix(N, L, spm, c, (0.36, 0.23, 0.11))
    # grey weathered blotches (old culms more)
    gb = nz(N, L, vec_scale(N, L, loc, 14.0, 5.0, off=(3.1, 1.7, 0.0)), 1.0, detail=5.0, rough=0.65)
    c = mix(N, L, mth(N, L, 'MULTIPLY', fac_ramp(N, L, gb, 0.56, 0.66), spots * 0.55), c, (0.56, 0.54, 0.48))
    # small dark specks and long darker streaks down the culm
    sk = nz(N, L, vec_scale(N, L, loc, 160.0, 70.0), 1.0, detail=2.0, rough=0.5)
    c = mix(N, L, mth(N, L, 'MULTIPLY', fac_ramp(N, L, sk, 0.66, 0.70), spots * 0.8), c, (0.22, 0.15, 0.08))
    stk = nz(N, L, vec_scale(N, L, loc, 70.0, 1.6), 1.0, detail=3.0, rough=0.55)
    c = mix(N, L, 1.0, c, ramp(N, L, stk, [(0.33, (0.66, 0.60, 0.52)), (0.52, (1.0, 1.0, 1.0)), (0.75, (1.05, 1.04, 1.0))]), 'MULTIPLY')
    # weathering: the lower part a little darker and duller
    gzw = attr(N, 'gz')
    c = mix(N, L, mth(N, L, 'MULTIPLY', mth(N, L, 'SUBTRACT', 1.0, fac_ramp(N, L, gzw, 0.0, 0.45)), 0.25), c, (0.42, 0.36, 0.28), 'MULTIPLY')
    # sun-faded large patches
    big = nz(N, L, vec_scale(N, L, loc, 3.0, 1.2), 1.0, detail=2.0, rough=0.4)
    c = mix(N, L, mth(N, L, 'MULTIPLY', fac_ramp(N, L, big, 0.55, 0.75), 0.25), c, (0.80, 0.76, 0.66))
    # white powder below the nodes, broken up
    pw = attr(N, 'pw')
    pbr = nz(N, L, vec_scale(N, L, loc, 120.0, 60.0), 1.0, detail=3.0, rough=0.6)
    pmask = mth(N, L, 'MULTIPLY', mth(N, L, 'MULTIPLY', pw, fac_ramp(N, L, pbr, 0.32, 0.58)), powder)
    c = mix(N, L, pmask, c, (0.80, 0.80, 0.74))
    # split groove
    crk = attr(N, 'crk')
    c = mix(N, L, mth(N, L, 'MULTIPLY', crk, 0.9), c, (0.10, 0.075, 0.05))
    # cut wood: rim and inside, end grain dots and a darker weathered rim
    cut = attr(N, 'cut')
    eg = nz(N, L, vec_scale(N, L, loc, 300.0, 300.0), 1.0, detail=2.0, rough=0.5)
    cin = mix(N, L, 1.0, inside, ramp(N, L, eg, [(0.35, (0.78, 0.74, 0.68)), (0.65, (1.05, 1.03, 1.0))]), 'MULTIPLY')
    c = mix(N, L, cut, c, cin)
    # mud splash at the foot
    gz = attr(N, 'gz')
    mud = nz(N, L, vec_scale(N, L, loc, 40.0, 25.0), 1.0, detail=4.0, rough=0.6)
    mm = mth(N, L, 'MULTIPLY', mth(N, L, 'SUBTRACT', 1.0, fac_ramp(N, L, gz, 0.02, 0.16)), fac_ramp(N, L, mud, 0.35, 0.6))
    c = mix(N, L, mth(N, L, 'MULTIPLY', mm, 0.75), c, (0.24, 0.19, 0.14))
    # the node ring itself: a dark brown line on the ridge (round 3 of the design comparison)
    c = mix(N, L, mth(N, L, 'MULTIPLY', attr(N, 'nr'), 0.9), c, (0.17, 0.11, 0.05))
    L.new(c, B.inputs['Base Color'])
    r = mth(N, L, 'ADD', rough - 0.12, mth(N, L, 'MULTIPLY', S.to_fac(N, L, t['Roughness']), 0.25))
    r = mth(N, L, 'ADD', r, mth(N, L, 'MULTIPLY', mth(N, L, 'MAXIMUM', pmask, cut), 0.3), clamp=True)
    r = mth(N, L, 'MAXIMUM', r, mth(N, L, 'MULTIPLY', attr(N, 'nr'), 0.9))   # the dry, dull node ring
    L.new(r, B.inputs['Roughness'])
    h = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', S.to_fac(N, L, t['Displacement']), 0.6),
            mth(N, L, 'MULTIPLY', fib, 0.25))
    h = mth(N, L, 'SUBTRACT', h, mth(N, L, 'MULTIPLY', crk, 0.8))
    L.new(bump(N, L, h, strength=0.45, dist=0.0012), B.inputs['Normal'])
    return m


def rope_mat(name='M_QP_Rope', val=0.78, sat=0.80):
    """Scanned twisted rope (Rope001) along the cord's GrainUV, toned to old dry hemp, dirt in the crossings."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, N, L, B = new_mat(name)
    rp = S.pbr(N, L, 'Rope001', uvmap(N, 'GrainUV'), keys=('Color', 'Roughness', 'Displacement'))
    c = huesat(N, L, rp['Color'], hue=0.49, sat=sat, val=val)
    # the scan has no AO map: darken the grooves between the strands from its height
    c = mix(N, L, 0.55, c, ramp(N, L, S.to_fac(N, L, rp['Displacement']), [(0.15, (0.45, 0.42, 0.38)), (0.6, (1.0, 1.0, 1.0))]), 'MULTIPLY')
    loc = N.new('ShaderNodeTexCoord').outputs['Object']
    n1 = nz(N, L, loc, 25.0, detail=4.0, rough=0.6)
    c = mix(N, L, 0.45, c, ramp(N, L, n1, [(0.3, (0.66, 0.62, 0.56)), (0.7, (1.04, 1.02, 0.98))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    L.new(mth(N, L, 'ADD', 0.72, mth(N, L, 'MULTIPLY', S.to_fac(N, L, rp['Roughness']), 0.22)), B.inputs['Roughness'])
    L.new(bump(N, L, S.to_fac(N, L, rp['Displacement']), strength=0.9, dist=0.0018), B.inputs['Normal'])
    return m


# ---------------------------------------------------------------------------------------------- mesh helpers
class Mesh:
    """bmesh with the layers every QP part carries."""

    def __init__(self):
        self.bm = bmesh.new()
        bm = self.bm
        self.scan = bm.loops.layers.uv.new('ScanUV')
        self.loc = bm.loops.layers.uv.new('LocUV')
        self.grain = bm.loops.layers.uv.new('GrainUV')
        self.lay = {k: bm.verts.layers.float.new(k) for k in ('pw', 'cut', 'crk', 'gz', 'tone', 'wind', 'phase', 'shade', 'yel', 'nr')}

    def vert(self, co, **a):
        v = self.bm.verts.new(co)
        for k, x in a.items():
            v[self.lay[k]] = x
        v[self.lay['gz']] = co[2]
        return v

    def face(self, vs, scan=None, loc=None, grain=None):
        try:
            f = self.bm.faces.new(vs)
        except ValueError:
            return None
        for i, lp in enumerate(f.loops):
            if scan:
                lp[self.scan].uv = scan[i]
            if loc:
                lp[self.loc].uv = loc[i]
            if grain:
                lp[self.grain].uv = grain[i]
        return f

    def obj(self, name, mat, smooth=True):
        me = bpy.data.meshes.new(name)
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts[:], dist=1e-6)
        self.bm.to_mesh(me)
        self.bm.free()
        for p in me.polygons:
            p.use_smooth = smooth
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        return o


def frame(axis):
    a = Vector(axis).normalized()
    ref = Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0))
    n = ref.cross(a).normalized()
    b = a.cross(n).normalized()
    return a, n, b


# ---------------------------------------------------------------------------------------------- the culm
def culm(name, look, base, axis, length, r0, r1=None, cane=0, node_step=0.30, v_off=None, bend=(0.0, 0.0, 0.0),
         sides=12, seg=0.05, top='slant', top_slant=48.0, top_phi=0.0, bottom='cap', bottom_slant=0.0, bottom_phi=0.0,
         wall=0.17, crack=None, seed=0, bulge=0.07, tone=None, jag=0.06, spin=None):
    """One bamboo culm from `base` along `axis` for `length` m, radius r0 at the base and r1 at the top.

    node_step: mean node spacing (m); the panel culm `cane` has three nodes a tile, so a tile is 3 node_steps long.
    top / bottom: 'slant' (hollow, cut on a slant of `*_slant` degrees, lowest on the side `*_phi`), 'flat' (hollow,
    square cut), 'broken' (hollow, jagged, `jag` m deep), 'cap' (closed, hidden joints and the foot in the ground).
    bend: offset of the middle of the culm (m, a vector), sine-shaped so both ends stay put.
    crack: (angle, t0, t1, depth as a fraction of the radius) for a straight split groove.
    Returns the object."""
    rnd = random.Random(seed)
    r1 = r0 * 0.9 if r1 is None else r1
    a, n, b = frame(axis)
    base = Vector(base)
    bend = Vector(bend)
    bend = bend - a * bend.dot(a)
    tile = 3.0 * node_step
    cu, chw, nv = culm_nodes(cane)
    chw *= 1.5   # a bit wider band than the finder's core: fibres and spots read better
    v_off = rnd.random() if v_off is None else v_off
    tone = rnd.random() if tone is None else tone
    spin = rnd.random() * TAU if spin is None else spin
    sd = rnd.random() * 50.0

    # nodes along the culm: the panel culm's node rows mapped through this culm's tile and offset
    nodes = []
    for k in range(-1, int(length / tile) + 3):
        for v in nv:
            tn = (v - v_off + k) * tile
            if 0.035 < tn < length - 0.025:
                nodes.append(tn)
    nodes.sort()

    def centre(t):
        return base + a * t + bend * math.sin(math.pi * min(max(t / length, 0.0), 1.0))

    def tangent(t):
        d = 1e-3
        return (centre(min(t + d, length)) - centre(max(t - d, 0.0))).normalized()

    def radius(t, th):
        r = r0 + (r1 - r0) * min(max(t / length, 0.0), 1.0)
        r *= 1.0 + 0.022 * noise.noise(Vector((math.cos(th) * 1.3, math.sin(th) * 1.3, t * 3.0 + sd)))
        for tn in nodes:
            d = t - tn
            if abs(d) < 0.02:
                r += r * bulge * math.exp(-(d / 0.0035) ** 2)          # the raised ring
                r -= r * 0.025 * math.exp(-((d + 0.007) / 0.004) ** 2)  # a slight waist just below it
        return r

    def powder(t):
        above = [tn - t for tn in nodes if tn - t > 0.003]
        if not above:
            return 0.0
        d = min(above)
        L_ = 0.012 + 0.35 * r0
        return max(0.0, 1.0 - d / L_) ** 0.8

    def node_ring(t):   # 1 on a node ridge (its dark ring), 0 away from it
        return max([math.exp(-((t - tn) / 0.0065) ** 2) for tn in nodes] + [0.0])

    # columns round the girth (extra ones round a crack so the groove is narrow)
    cols = [TAU * j / sides for j in range(sides)]
    cw = max(0.0018 / r0, 0.05)   # groove half-width (rad): faces at least ~1.8 mm wide
    if crack:
        th0 = crack[0] % TAU
        cols = [c for c in cols if abs(math.atan2(math.sin(c - th0), math.cos(c - th0))) > 2.6 * cw * 1.2]
        for dd in (-2.6 * cw, -cw, 0.0, cw, 2.6 * cw):
            cols.append((th0 + dd) % TAU)
    cols = sorted(set(round(c, 5) for c in cols))
    ncol = len(cols)

    # end cut heights per column
    def end_heights(kind, slant, phi, at_top):
        r = r1 if at_top else r0
        if kind == 'slant':
            tn_ = math.tan(math.radians(slant)) * r
            hs = [tn_ * (1 + math.cos(th - phi)) for th in cols]
        elif kind == 'broken':
            hs = []
            pk = [rnd.random() * TAU for _ in range(2)]
            for th in cols:
                h = jag * (0.25 + 0.5 * rnd.random())
                for p in pk:
                    dth = math.atan2(math.sin(th - p), math.cos(th - p))
                    h = max(0.0, h - jag * 0.9 * math.exp(-(dth / 0.35) ** 2))   # two splinters stand up
                hs.append(h)
        else:
            hs = [0.0] * ncol
        return hs   # depth below the end (top) / above the end (bottom), per column

    top_h = end_heights(top, top_slant, top_phi, True)
    bot_h = end_heights(bottom, bottom_slant, bottom_phi, False)
    # body rings run from t_lo to t_hi; end rows run per column beyond them, at least 5 mm (no sliver faces at the
    # lowest point of a slanted cut)
    t_lo = max(bot_h) + (0.005 if max(bot_h) > 1e-4 else 0.0)
    t_hi = length - max(top_h) - (0.005 if max(top_h) > 1e-4 else 0.0)
    stations = [t_lo + (t_hi - t_lo) * i / max(1, int((t_hi - t_lo) / seg)) for i in range(int((t_hi - t_lo) / seg) + 1)]
    for tn in nodes:
        for d in (-0.011, -0.006, -0.0025, 0.0, 0.0025, 0.007):
            if t_lo + 0.003 < tn + d < t_hi - 0.003:
                stations.append(tn + d)
    stations = sorted(stations)
    st2 = [stations[0]]
    for s in stations[1:]:
        if s - st2[-1] > 0.0012:
            st2.append(s)
    stations = st2

    M = Mesh()
    rows = []   # rows of (t, [per-column t])

    def row_ts(t_body):
        return [t_body] * ncol

    # bottom end rows (per column)
    if bottom != 'cap' and max(bot_h) > 1e-4:
        for f in (0.0, 0.5):
            rows.append([bh * (1 - f) + t_lo * f for bh in bot_h])
    for s in stations:
        rows.append(row_ts(s))
    if top != 'cap' and max(top_h) > 1e-4:
        for f in (0.5, 1.0):
            rows.append([t_hi * (1 - f) + (length - th) * f for th in top_h])
    elif rows[-1][0] < length - 1e-4:
        rows.append(row_ts(length))

    def on_surface(t, th, rad):
        c = centre(t)
        tg = tangent(t)
        nn = (n - tg * n.dot(tg)).normalized()
        bb = tg.cross(nn)
        ang = th + spin
        return c + (nn * math.cos(ang) + bb * math.sin(ang)) * rad

    def scan_uv(th, t):
        pp = 1.0 - abs(2.0 * (th / TAU) - 1.0)
        return (cu - chw + 2 * chw * pp, t / tile + v_off)

    def loc_uv(th, t, r):
        return (th * r + sd, t + sd * 0.37)

    def crack_amt(th, t):
        if not crack:
            return 0.0
        th0, c0, c1, dep = crack
        if not c0 < t < c1:
            return 0.0
        dth = abs(math.atan2(math.sin(th - th0), math.cos(th - th0)))
        env = math.sin(math.pi * (t - c0) / (c1 - c0)) ** 0.5
        w = 1.0 if dth < 0.5 * cw else 0.45 if dth < 1.5 * cw else 0.0
        return env * w

    grid = []
    for rts in rows:
        rr = []
        for j, th in enumerate(cols):
            t = rts[j]
            rad = radius(t, th)
            ca = crack_amt(th, t)
            if ca > 0:
                rad *= 1.0 - crack[3] * ca
            rr.append(M.vert(on_surface(t, th, rad), pw=powder(t), cut=0.0, crk=ca, tone=tone, nr=node_ring(t)))
        grid.append((rts, rr))
    rbar = (r0 + r1) / 2
    for k in range(len(grid) - 1):
        (ta, ra), (tb, rb) = grid[k], grid[k + 1]
        for j in range(ncol):
            j2 = (j + 1) % ncol
            th1, th2 = cols[j], (cols[j2] if j2 else TAU)
            M.face([ra[j], ra[j2], rb[j2], rb[j]],
                   scan=[scan_uv(th1, ta[j]), scan_uv(th2, ta[j2]), scan_uv(th2, tb[j2]), scan_uv(th1, tb[j])],
                   loc=[loc_uv(th1, ta[j], rbar), loc_uv(th2, ta[j2], rbar), loc_uv(th2, tb[j2], rbar), loc_uv(th1, tb[j], rbar)])

    def close_cap(ring, ts, at_top):
        t = sum(ts) / len(ts)
        c = M.vert(centre(t), cut=1.0, tone=tone)
        for j in range(ncol):
            j2 = (j + 1) % ncol
            vs = [ring[j], ring[j2], c] if at_top else [ring[j2], ring[j], c]
            M.face(vs, scan=[(cu, 0.5)] * 3, loc=[(cols[j] * 0.02, 0), (cols[j2] * 0.02, 0), (0, 0)])
            for v in vs:
                v[M.lay['cut']] = 1.0

    def hollow_end(ring, ts, at_top):
        """Rim on the cut plane, the inside wall down to the next node, and the diaphragm there."""
        rin = []
        for j, th in enumerate(cols):
            t = ts[j]
            rin.append(M.vert(on_surface(t, th, radius(t, th) * (1 - wall)), cut=1.0, tone=tone))
            ring[j][M.lay['cut']] = 0.0
        for j in range(ncol):
            j2 = (j + 1) % ncol
            vs = [ring[j], ring[j2], rin[j2], rin[j]] if at_top else [ring[j2], ring[j], rin[j], rin[j2]]
            M.face(vs, scan=[(cu, 0.5)] * 4, loc=[(cols[j] * 0.03, 0.0), (cols[j2] * 0.03, 0.0), (cols[j2] * 0.03, 0.01), (cols[j] * 0.03, 0.01)])
        # inside down (top) / up (bottom) to the nearest node beyond the cut, or 0.12 m
        # the inside goes down to the next node, but at most 5 cm (a lashing below must not reach into the hollow)
        if at_top:
            lim = min(ts)
            below = [tn for tn in nodes if tn < lim - 0.01]
            t_d = max(below[-1] if below else 0.0, lim - 0.05, 0.02)
        else:
            lim = max(ts)
            above = [tn for tn in nodes if tn > lim + 0.01]
            t_d = min(above[0] if above else length, lim + 0.05, length - 0.02)
        prev = rin
        prev_t = ts
        for f in (0.5, 1.0):
            cur_t = [tt * (1 - f) + t_d * f for tt in ts]
            cur = [M.vert(on_surface(cur_t[j], th, radius(cur_t[j], th) * (1 - wall)), cut=1.0, tone=tone) for j, th in enumerate(cols)]
            for j in range(ncol):
                j2 = (j + 1) % ncol
                vs = [prev[j], prev[j2], cur[j2], cur[j]] if at_top else [prev[j2], prev[j], cur[j], cur[j2]]
                M.face(vs, scan=[(cu, 0.5)] * 4, loc=[(cols[j2] * 0.03, prev_t[j2]), (cols[j] * 0.03, prev_t[j]), (cols[j] * 0.03, cur_t[j]), (cols[j2] * 0.03, cur_t[j2])])
            prev, prev_t = cur, cur_t
        c = M.vert(centre(t_d), cut=1.0, tone=tone)
        for j in range(ncol):
            j2 = (j + 1) % ncol
            vs = [prev[j], prev[j2], c] if at_top else [prev[j2], prev[j], c]
            M.face(vs, scan=[(cu, 0.5)] * 3, loc=[(cols[j] * 0.03, 0.2), (cols[j2] * 0.03, 0.2), (0.0, 0.2)])

    (tb_, rb_), (tt_, rt_) = grid[0], grid[-1]
    if bottom == 'cap':
        close_cap(rb_, tb_, False)
    else:
        hollow_end(rb_, tb_, False)
    if top == 'cap':
        close_cap(rt_, tt_, True)
    else:
        hollow_end(rt_, tt_, True)
    o = M.obj(name, bamboo_mat(look))
    o['qp_nodes'] = [round(x, 4) for x in nodes]
    o['qp_line'] = [*base, *a, length, *bend]
    return o


def centre_on(o, axis_index, value):
    """The centre of culm `o` where its axis crosses coordinate `value` on world axis 0/1/2 (x/y/z), bend included,
    so a lashing sits on the culm where it really is."""
    v = o['qp_line']
    base, a, length, bend = Vector(v[0:3]), Vector(v[3:6]), v[6], Vector(v[7:10])
    t = (value - base[axis_index]) / a[axis_index]
    return base + a * t + bend * math.sin(math.pi * min(max(t / length, 0.0), 1.0))


# ---------------------------------------------------------------------------------------------- split lath
def lath(name, look, p0, p1, width=0.026, thick=0.007, cane=0, face=(0, -1, 0), seed=0, node_step=0.32):
    """A split bamboo strip from p0 to p1: a shallow curved section (the outside skin of the culm faces `face`), skin
    sampled from the panel like a culm, the split edges and the inner side as cut wood. Ends square."""
    rnd = random.Random(seed)
    p0, p1 = Vector(p0), Vector(p1)
    a = (p1 - p0).normalized()
    length = (p1 - p0).length
    fv = Vector(face)
    fv = (fv - a * fv.dot(a)).normalized()       # skin normal
    w = a.cross(fv).normalized()                 # across the strip
    cu, chw, nv = culm_nodes(cane)
    tile = 3 * node_step
    v_off = rnd.random()
    tone = rnd.random()
    sd = rnd.random() * 50
    nodes = sorted(tn for k in range(-1, int(length / tile) + 3) for v in nv
                   for tn in [(v - v_off + k) * tile] if 0.02 < tn < length - 0.02)
    st = [length * i / max(1, int(length / 0.06)) for i in range(int(length / 0.06) + 1)]
    for tn in nodes:
        st += [tn - 0.004, tn, tn + 0.004]
    st = sorted(set(round(s, 5) for s in st if 0 <= s <= length))
    ac = 5
    M = Mesh()
    sag = 0.0   # straight: a bowed strip leaves the crossing lashings standing off it

    def pt(t, s, side):
        # s in [-1, 1] across; the skin is an arc (radius ~ 3 widths), the back is flat-ish
        x = s * width / 2
        curve = (1 - s * s) * width * 0.09
        bulge_ = 0.0
        for tn in nodes:
            bulge_ += 0.0008 * math.exp(-((t - tn) / 0.003) ** 2)
        y = (thick / 2 + curve + bulge_) if side > 0 else (-thick / 2 + curve * 0.4)
        bow = sag * math.sin(math.pi * t / length)
        return p0 + a * t + w * x + fv * (y + bow)

    top, bot = [], []
    for t in st:
        top.append([M.vert(pt(t, -1 + 2 * i / (ac - 1), 1), tone=tone) for i in range(ac)])
        bot.append([M.vert(pt(t, -1 + 2 * i / (ac - 1), -1), cut=1.0, tone=tone) for i in range(ac)])
    for k in range(len(st) - 1):
        ta, tb = st[k], st[k + 1]
        for i in range(ac - 1):
            s1, s2 = i / (ac - 1), (i + 1) / (ac - 1)
            u1, u2 = cu - chw + 2 * chw * s1, cu - chw + 2 * chw * s2
            M.face([top[k][i], top[k][i + 1], top[k + 1][i + 1], top[k + 1][i]],
                   scan=[(u1, ta / tile + v_off), (u2, ta / tile + v_off), (u2, tb / tile + v_off), (u1, tb / tile + v_off)],
                   loc=[(s1 * width + sd, ta), (s2 * width + sd, ta), (s2 * width + sd, tb), (s1 * width + sd, tb)])
            M.face([bot[k][i + 1], bot[k][i], bot[k + 1][i], bot[k + 1][i + 1]],
                   scan=[(cu, 0.5)] * 4, loc=[(s2 * width, ta), (s1 * width, ta), (s1 * width, tb), (s2 * width, tb)])
        for i, j in ((0, 0), (ac - 1, ac - 1)):   # split edges
            if i == 0:
                vs = [bot[k][0], top[k][0], top[k + 1][0], bot[k + 1][0]]
            else:
                vs = [top[k][-1], bot[k][-1], bot[k + 1][-1], top[k + 1][-1]]
            for v in vs:
                v[M.lay['cut']] = 1.0 if v in bot[k] or v in bot[k + 1] else v[M.lay['cut']]
            M.face(vs, scan=[(cu, 0.5)] * 4, loc=[(0, ta), (0.005, ta), (0.005, tb), (0, tb)])
    for k, rev in ((0, False), (len(st) - 1, True)):   # square ends
        for i in range(ac - 1):
            vs = [top[k][i + 1], top[k][i], bot[k][i], bot[k][i + 1]]
            if rev:
                vs = vs[::-1]
            M.face(vs, scan=[(cu, 0.5)] * 4, loc=[(0, 0), (0.01, 0), (0.01, 0.01), (0, 0.01)])
    # the edge verts of the skin are cut wood on their side faces only; keep the skin itself uncut
    return M.obj(name, bamboo_mat(look))


# ---------------------------------------------------------------------------------------------- rope
def rope_tube(name, pts, radius=0.004, sides=6, closed=False, mat=None, twist_seed=0):
    """A cord along the polyline `pts` (Vectors). GrainUV: u = length / (two girths), v = once round (Rope001 keeps its
    twist). Open ends are capped."""
    mat = mat or rope_mat()
    pts = [Vector(p) for p in pts]
    M = Mesh()
    rings = []
    npt = len(pts)
    prev_n = None
    for k in range(npt):
        if closed:
            t = (pts[(k + 1) % npt] - pts[k - 1]).normalized()
        else:
            t = (pts[min(k + 1, npt - 1)] - pts[max(k - 1, 0)]).normalized()
        if prev_n is None:
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            nn = ref.cross(t).normalized()
        else:
            nn = (prev_n - t * prev_n.dot(t)).normalized()
        prev_n = nn
        bb = t.cross(nn)
        rr = radius * (1.0 + 0.08 * noise.noise(pts[k] * 40.0 + Vector((twist_seed, 0, 0))))
        rings.append([M.vert(pts[k] + (nn * math.cos(TAU * j / sides) + bb * math.sin(TAU * j / sides)) * rr) for j in range(sides)])
    girth = TAU * radius
    acc = [0.0]
    for k in range(1, npt):
        acc.append(acc[-1] + (pts[k] - pts[k - 1]).length)
    if closed:
        acc.append(acc[-1] + (pts[0] - pts[-1]).length)
    segs = npt if closed else npt - 1
    for k in range(segs):
        k2 = (k + 1) % npt
        for j in range(sides):
            j2 = (j + 1) % sides
            M.face([rings[k][j], rings[k][j2], rings[k2][j2], rings[k2][j]],
                   grain=[(acc[k] / (2 * girth), j / sides), (acc[k] / (2 * girth), (j + 1) / sides),
                          (acc[k + 1] / (2 * girth), (j + 1) / sides), (acc[k + 1] / (2 * girth), j / sides)])
    if not closed:
        for k, rev in ((0, True), (npt - 1, False)):
            c = M.vert(pts[k])
            for j in range(sides):
                j2 = (j + 1) % sides
                vs = [rings[k][j], rings[k][j2], c]
                M.face(vs[::-1] if rev else vs, grain=[(0, 0), (0.02, 0), (0.01, 0.01)][::-1] if rev else [(0, 0), (0.02, 0), (0.01, 0.01)])
    return M.obj(name, mat)


def _hull(pts):
    pts = sorted(set((round(p[0], 6), round(p[1], 6)) for p in pts))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def _resample(loop, n):
    per = [0.0]
    for i in range(len(loop)):
        a, b = loop[i], loop[(i + 1) % len(loop)]
        per.append(per[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    tot = per[-1]
    out = []
    j = 0
    for k in range(n):
        s = tot * k / n
        while per[j + 1] < s:
            j += 1
        a, b = loop[j], loop[(j + 1) % len(loop)]
        f = (s - per[j]) / max(per[j + 1] - per[j], 1e-9)
        out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
    return out


def tie(name, post, rail, z, hp, hr, **kw):
    """X lashing of an upright culm `post` and a level culm `rail` near height z, each found where it really is
    (bends, sags and leans included)."""
    ia = max(range(3), key=lambda i: abs(rail['qp_line'][3 + i]))
    ps = centre_on(post, 2, z)
    pr = centre_on(rail, ia, ps[ia])
    ps = centre_on(post, 2, pr.z)
    pr = centre_on(rail, ia, ps[ia])
    pr.z = ps.z
    ea = Vector(post['qp_line'][3:6]).normalized()
    eb = Vector(rail['qp_line'][3:6]).normalized()
    return lashing(name, ps, ea, hp, pr, eb, hr, **kw)


def lashing(name, pa, ea, ha, pb, eb, hb, turns=(3, 2), rope_r=0.0038, seed=0, tails=True, knot=True, mat=None, loop_n=28,
            sides=6, bite=1.1):
    """X-lashing of two crossing members. pa / pb: points on the two axes at the crossing (pb is in front of or behind
    pa, along the common perpendicular); ea / eb: their axis directions; ha / hb: (half-width across, half-depth) of
    each section (a round culm: (r, r)). turns: (turns on one diagonal, turns on the other). Returns the objects."""
    rnd = random.Random(seed)
    pa, pb, ea, eb = Vector(pa), Vector(pb), Vector(ea).normalized(), Vector(eb).normalized()
    dv = pb - pa
    D = dv.length
    dvec = dv.normalized()
    objs = []
    path_all = []
    for side, nturn in ((1, turns[0]), (-1, turns[1])):
        if nturn <= 0:
            continue
        g = (ea + side * eb)
        g = (g - dvec * g.dot(dvec)).normalized()
        nrm = g.cross(dvec).normalized()
        sa = abs(g.cross(ea).length) or 1.0
        sb = abs(g.cross(eb).length) or 1.0
        # the cord lies 1.2 mm off the surface (plus the height of a node ridge): a cord sinking into the member would come
        # out of it at a grazing angle and leave faces within a millimetre of the surface; the second diagonal over the first
        off = rope_r * 1.08 + 0.0016 + 0.07 * min(ha[1], hb[1]) + (0.0 if side > 0 else rope_r * 1.0)
        P = []
        for i in range(48):
            q = TAU * i / 48
            P.append(((ha[0] / sa + off) * math.cos(q), (ha[1] + off) * math.sin(q)))
            P.append(((hb[0] / sb + off) * math.cos(q), D + (hb[1] + off) * math.sin(q)))
        loop = _resample(_hull(P), loop_n)
        pts = []
        for tr in range(nturn):
            for k, (s, w_) in enumerate(loop):
                f = (tr + k / len(loop)) / max(nturn, 1) - 0.5
                o = nrm * (f * nturn * 2.1 * rope_r) + nrm * rnd.uniform(-0.0006, 0.0006)
                pts.append(pa + g * s + dvec * w_ + o)
        pts.append(pts[0] + nrm * (nturn * 2.1 * rope_r * 0.5) + (pts[1] - pts[0]))
        path_all.append(pts)
        objs.append(rope_tube(f'{name}_X{side:+d}', pts, rope_r, mat=mat, twist_seed=seed + side, sides=sides))
    if knot:
        # a knot on the front of the front member and two short tails hanging from it
        kd = rope_r * 4.38 + 0.0016 + 0.07 * min(ha[1], hb[1])   # on the crossing of the two diagonals, sitting into the outer one
        front = pb + dvec * (hb[1] + kd) if dvec.dot(Vector((0, -1, 0))) >= 0 else pa - dvec * (ha[1] + kd)
        kpos = front + ea * rnd.uniform(-0.15, 0.15) * ha[0] + eb * rnd.uniform(-0.15, 0.15) * hb[0]
        kp = []
        for i in range(22):
            q = TAU * 1.6 * i / 22
            kp.append(kpos + Vector((math.cos(q), 0, math.sin(q))) * rope_r * 1.5 + Vector((0, -1, 0)) * rope_r * 0.8 * math.sin(q * 0.5))
        objs.append(rope_tube(f'{name}_Knot', kp, rope_r * 0.95, mat=mat, twist_seed=seed + 7))
        if tails:
            for ti in range(2):
                L_ = rnd.uniform(0.022, 0.05)
                d0 = Vector((rnd.uniform(-0.8, 0.8), -0.6, -0.4)).normalized()
                tp = [kpos + Vector((rope_r * (ti - 0.5) * 2, -rope_r, 0))]
                for i in range(1, 6):   # out of the knot, then hanging down
                    d = d0.lerp(Vector((d0.x * 0.3, -0.15, -1.0)).normalized(), i / 5)
                    tp.append(tp[-1] + d * (L_ / 5))
                objs.append(rope_tube(f'{name}_Tail{ti}', tp, rope_r * 0.85, mat=mat, twist_seed=seed + 11 + ti))
    return objs


def wrap_ring(name, centre_, axis, R, turns=2, rope_r=0.006, seed=0, mat=None, lead=None):
    """`turns` tight turns round a round member of radius R at `centre_` (a helix along `axis`), with an optional lead
    running off towards the point `lead`. Returns the objects."""
    a, n, b = frame(axis)
    c = Vector(centre_)
    pts = []
    steps = 24 * turns
    rr = R + rope_r * 0.8
    for i in range(steps + 1):
        q = TAU * i / 24
        pts.append(c + (n * math.cos(q) + b * math.sin(q)) * rr + a * (i / steps - 0.5) * turns * 2.2 * rope_r)
    objs = [rope_tube(name, pts, rope_r, mat=mat, twist_seed=seed)]
    return objs


def sag_rope(name, p0, p1, sag=0.08, rope_r=0.006, seed=0, n=40, mat=None):
    """A rope hanging between p0 and p1 with `sag` m of droop at the middle (a catenary-like curve) and a slight
    sideways wander."""
    rnd = random.Random(seed)
    p0, p1 = Vector(p0), Vector(p1)
    pts = []
    side = Vector((0, 1, 0)) * rnd.uniform(-0.01, 0.01)
    for i in range(n + 1):
        f = i / n
        p = p0.lerp(p1, f)
        p.z -= sag * 4 * f * (1 - f) * (1 + 0.15 * (f - 0.5))
        p += side * math.sin(math.pi * f) + Vector((0, 0, 0.002 * noise.noise(Vector((f * 6, seed, 0)))))
        pts.append(p)
    o = rope_tube(name, pts, rope_r, mat=mat, twist_seed=seed)
    o['qp_pts'] = [c for q in pts for c in q]
    return o


# ---------------------------------------------------------------------------------------------- cutting at a joint
def clip(objs, co, no):
    """Cut every object by the plane through `co` with normal `no` (world), keep the side the normal points away from
    and close the cut with flat faces (they sit against the neighbouring section's matching half, so the seam is
    hidden)."""
    out = []
    co, no = Vector(co), Vector(no).normalized()
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.transform(o.matrix_world)
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        res = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=co, plane_no=no, clear_outer=True, clear_inner=False)
        if not bm.faces:
            bm.free()
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])   # slivers the cut leaves next to existing edges
        bnd = [e for e in bm.edges if e.is_boundary and all(abs((v.co - co).dot(no)) < 1e-4 for v in e.verts)]
        rope = any(m and m.name.startswith('M_QP_Rope') for m in o.data.materials)
        if bnd and not rope:   # cut rope ends stay open: the two X diagonals cross there and their caps would overlap
            new = bmesh.ops.holes_fill(bm, edges=bnd, sides=0)
            if new['faces']:
                bmesh.ops.triangulate(bm, faces=new['faces'])
        seen = set()
        for v0 in bm.verts:   # loose islands of fewer than 30 vertices are slivers of rope cut off at the plane
            if v0 in seen:
                continue
            isl, stack = [], [v0]
            seen.add(v0)
            while stack:
                v = stack.pop()
                isl.append(v)
                for e in v.link_edges:
                    w = e.other_vert(v)
                    if w not in seen:
                        seen.add(w)
                        stack.append(w)
            if len(isl) < 30:
                bmesh.ops.delete(bm, geom=isl, context='VERTS')
        if not bm.verts:
            bm.free()
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        o.matrix_world = Matrix.Identity(4)
        bm.to_mesh(o.data)
        bm.free()
        out.append(o)
    return out


def move(objs, offset=(0, 0, 0), rot_z=0.0, about=(0, 0, 0)):
    """Rotate about a vertical axis through `about`, then translate; baked into the mesh."""
    R = Matrix.Translation(Vector(about)) @ Matrix.Rotation(rot_z, 4, 'Z') @ Matrix.Translation(-Vector(about))
    T = Matrix.Translation(Vector(offset)) @ R
    for o in objs:
        o.data.transform(T @ o.matrix_world)
        o.matrix_world = Matrix.Identity(4)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        lay = bm.verts.layers.float.get('gz')
        if lay:
            for v in bm.verts:
                v[lay] = v.co.z
        bm.to_mesh(o.data)
        bm.free()
    return objs


def ground(objs):
    """Move everything so the lowest point is exactly z = 0 (a leaning culm's foot dips a millimetre below)."""
    lo = min((o.matrix_world @ v.co).z for o in objs for v in o.data.vertices)
    return move(objs, offset=(0, 0, -lo))
