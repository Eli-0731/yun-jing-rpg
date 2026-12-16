# v002 look for the John 12/12 package (QS/QR/QW), from the QW01 direction sample the user approved on 2026-12-13.
#   Stone = Poly Haven mossy_rock scan (CC0) desaturated to Qingxi grey-brown granite, lichen kept from the scan on
#   up-facing dry faces, rising damp + joint moss + wet band placed by height; mud/soil = brown_mud_02 scan; bark = bark_brown_02.
#   Scans are read from $YJ_POLYHAVEN (default D:/yj-assets/polyhaven; outside the repo, only the baked textures are committed).
#   Bake note: Q.bake shifts object x/y by `off` (z stays), so everything height-based here survives the bake; the scan
#   just lands on a different patch, which is fine.
import bpy, math, bmesh, os
from mathutils import Vector
import ct_mats as K

PH = os.environ.get('YJ_POLYHAVEN', 'D:/yj-assets/polyhaven/').rstrip('/') + '/'   # flat folder: <scan>_{diff,nor_gl,rough}_2k.png from polyhaven.com (CC0)
GRANITE_BASE = (.17, .155, .13)          # the approved QW01 r8 stone base
_REF_HI = .15                            # brightness of qs_common.STONE_COLS[1] -> GRANITE_BASE


def img(N, name, vec, cs='sRGB', blend=.35):
    t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(PH + name, check_existing=True); t.image.colorspace_settings.name = cs
    t.projection = 'BOX'; t.projection_blend = blend; N.id_data.links.new(vec, t.inputs['Vector']); return t


def scan_vec(N, L, scale, tv=True):
    tc = N.new('ShaderNodeTexCoord')
    sc = N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs['Scale'].default_value = 1 / scale; L.new(tc.outputs['Object'], sc.inputs[0])
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'
    if not tv: return sc.outputs[0], at.outputs['Fac']
    sh = N.new('ShaderNodeVectorMath'); sh.operation = 'MULTIPLY'; sh.inputs[1].default_value = (3.7, 5.3, 2.9); L.new(at.outputs['Fac'], sh.inputs[0])
    ad = N.new('ShaderNodeVectorMath'); ad.operation = 'ADD'; L.new(sc.outputs[0], ad.inputs[0]); L.new(sh.outputs[0], ad.inputs[1])
    return ad.outputs[0], at.outputs['Fac']


def _base_from(cols):
    """keep the relative brightness/hue of the old palette (dark creek stone stays dark, fresh stone stays pale)"""
    if cols is None: return GRANITE_BASE
    hi = cols[1]; k = (sum(hi) / 3) / (_REF_HI * .92)
    tint = [h / max(sum(hi) / 3, 1e-4) for h in hi]
    return tuple(max(.01, min(.8, GRANITE_BASE[i] * k * (.6 + .4 * tint[i]))) for i in range(3))


def stone(name, cols=None, moss=.5, reach=.15, wl=None, lichen=.85, tv=True, scale=2.0, damp=.6, joint=.9, chisel=None,
          sat=.12, val=.78, flat=.55, nstr=1.2, fresh=False, grain=0, speck=.11):
    """wl: water level (object z) -> wet band, algae and rising damp under it; None = dry piece (no damp/wet).
    chisel: (z0, z1) object-z range where slanted chisel grooves show on near-vertical faces (dressed slabs/blocks).
    grain: >0 adds fine granite mineral grains (three sizes, kit _grains; 140 ~ 7 mm) over the scan; 0 = off (default)."""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m)
    vec, tvf = scan_vec(N, L, scale, tv)
    td = img(N, 'mossy_rock_diff_2k.png', vec); tn = img(N, 'mossy_rock_nor_gl_2k.png', vec, 'Non-Color'); trg = img(N, 'mossy_rock_rough_2k.png', vec, 'Non-Color')
    hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = sat * (.5 if fresh else 1); hs.inputs['Value'].default_value = val
    L.new(td.outputs['Color'], hs.inputs['Color'])
    base = _base_from(cols)
    if fresh: base = tuple(min(b, .2) for b in base); hs.inputs['Value'].default_value = val * .72   # fresh-cut but not chalk white
    c = K.mix(N, L, flat + (.15 if fresh else 0), hs.outputs['Color'], base)
    c = K.mix(N, L, 1, c, (1.0, .94, .84), 'MULTIPLY')
    tvv = K.mth(N, L, 'ADD', .86, K.mth(N, L, 'MULTIPLY', tvf, .26))
    cmb = N.new('ShaderNodeCombineXYZ')
    for k in 'XYZ': L.new(tvv, cmb.inputs[k])
    c = K.mix(N, L, 1, c, cmb.outputs[0], 'MULTIPLY')
    g = None
    if grain:
        ob = N.new('ShaderNodeTexCoord').outputs['Object']; k = speck * 10
        g = K.mth(N, L, 'ADD', K._grains(N, L, ob, grain * .55, -.22 * k, .22 * k),
                  K.mth(N, L, 'ADD', K._grains(N, L, ob, grain * 1.2, -.36 * k, .36 * k), K._grains(N, L, ob, grain * 3, -.28 * k, .28 * k)))
        gc = N.new('ShaderNodeCombineXYZ'); g1 = K.mth(N, L, 'ADD', g, 1)
        for q in 'XYZ': L.new(g1, gc.inputs[q])
        c = K.mix(N, L, 1, c, gc.outputs[0], 'MULTIPLY')
    gm =N.new('ShaderNodeNewGeometry'); sz = N.new('ShaderNodeSeparateXYZ'); L.new(gm.outputs['Normal'], sz.inputs[0])
    oz = K.obj_z(N, L)
    up = K.mask(N, L, sz.outputs['Z'], -.35, .6)
    wz = wl + .12 if wl is not None else -99
    dry = K.mask(N, L, oz, wz + .05, wz + .35) if wl is not None else None
    if lichen and not fresh:
        lm = K.mth(N, L, 'MULTIPLY', up, K.mask(N, L, K.nz(N, L, 1.4, 4, .6), .35, .6))
        if dry: lm = K.mth(N, L, 'MULTIPLY', lm, dry)
        lm = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', lm, lichen), K.mask(N, L, K.nz(N, L, 2.2, 5, .65), .42, .58))
        c = K.mix(N, L, lm, c, K.mix(N, L, 1, td.outputs['Color'], (.62, .66, .42), 'MULTIPLY'))
    if wl is not None:
        dmp = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', oz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 2.5, 4, .6), .15)), wz, wz + .4))
        c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', dmp, damp), c, (.075, .085, .05))
    if joint and not fresh:
        cav = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, gm.outputs['Pointiness'], .44, .5))
        jm = K.mth(N, L, 'MULTIPLY', cav, K.mask(N, L, K.nz(N, L, 6, 4, .6), .35, .55))
        if wl is not None: jm = K.mth(N, L, 'MULTIPLY', jm, K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, oz, wz + .25, wz + .55)))
        else: jm = K.mth(N, L, 'MULTIPLY', jm, .45)
        c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', jm, joint), c, K.ramp(N, L, K.nz(N, L, 40, 4, .6), [(.3, (.025, .04, .01)), (.7, (.08, .1, .03))]))
    wet = None
    if wl is not None:
        wet = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', oz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 3, 4, .6), .08)), wz - .02, wz + .1))
        c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', wet, .8), c, (.045, .05, .035))
    c = K.mix(N, L, 1, c, K.ramp(N, L, gm.outputs['Pointiness'], [(.44, (.62, .6, .58)), (.5, (1, 1, 1)), (.57, (1.18, 1.16, 1.12))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    r = trg.outputs['Color']
    if wet: r = K.mth(N, L, 'SUBTRACT', r, K.mth(N, L, 'MULTIPLY', wet, .45))
    L.new(r, B.inputs['Roughness'])
    nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nstr; L.new(tn.outputs['Color'], nm.inputs['Color'])
    h = K.mth(N, L, 'ADD', K.nz(N, L, 60, 5, .6), K.nz(N, L, 9, 4, .6))
    if g is not None: h = K.mth(N, L, 'ADD', h, K.mth(N, L, 'MULTIPLY', g, .15))
    if chisel:
        mp = N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, math.radians(35), 0); L.new(N.new('ShaderNodeTexCoord').outputs['Object'], mp.inputs['Vector'])
        wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'; wv.wave_profile = 'SAW'
        wv.inputs['Scale'].default_value = 9; wv.inputs['Distortion'].default_value = 2.5; wv.inputs['Detail'].default_value = 1.5; L.new(mp.outputs['Vector'], wv.inputs['Vector'])
        brk = K.mask(N, L, K.nz(N, L, 14, 3, .5, (1, 1, .25)), .4, .55)
        side = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ABSOLUTE', sz.outputs['Z'], 0), .35, .6))
        ch = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', wv.outputs['Fac'], brk), K.mth(N, L, 'MULTIPLY', side, K.mask(N, L, oz, chisel[0], chisel[1])))
        h = K.mth(N, L, 'ADD', h, K.mth(N, L, 'MULTIPLY', ch, 4.0))
    L.new(K.bump(N, L, h, .45, .008, nm.outputs['Normal']), B.inputs['Normal'])
    if moss and not fresh: K.mossify(m, amount=moss, reach=reach, lichen=0)
    return m


def mud(name, wet=.5, scale=1.6, tint=(1, 1, 1)):
    """brown_mud_02 scan; wet = how much of it is glossy/dark"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m)
    vec, _ = scan_vec(N, L, scale, False)
    td = img(N, 'brown_mud_02_diff_2k.png', vec); tn = img(N, 'brown_mud_02_nor_gl_2k.png', vec, 'Non-Color'); tr = img(N, 'brown_mud_02_rough_2k.png', vec, 'Non-Color')
    c = K.mix(N, L, 1, td.outputs['Color'], tint, 'MULTIPLY')
    wm = K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 1.2, 4, .55), .45, .6), wet)
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', wm, .55), c, (.03, .022, .014))
    L.new(c, B.inputs['Base Color']); L.new(K.mth(N, L, 'SUBTRACT', tr.outputs['Color'], K.mth(N, L, 'MULTIPLY', wm, .5)), B.inputs['Roughness'])
    nm = N.new('ShaderNodeNormalMap'); L.new(tn.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], B.inputs['Normal'])
    return m


def bark_over(m, mask, scale=.6, which='bark_brown_02', dark=1.0):
    """put scanned bark where `mask` (a 0-1 socket in m's tree) is 1: colour, roughness and normal"""
    N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    vec, _ = scan_vec(N, L, scale, False)
    td = img(N, f'{which}_diff_2k.png', vec); tn = img(N, f'{which}_nor_gl_2k.png', vec, 'Non-Color')
    src = B.inputs['Base Color'].links[0].from_socket if B.inputs['Base Color'].links else tuple(B.inputs['Base Color'].default_value)[:3]
    bc = K.mix(N, L, 1, td.outputs['Color'], (dark, dark, dark), 'MULTIPLY')
    L.new(K.mix(N, L, mask, src, bc), B.inputs['Base Color'])
    nm = N.new('ShaderNodeNormalMap'); L.new(tn.outputs['Color'], nm.inputs['Color'])
    old = B.inputs['Normal'].links[0].from_socket if B.inputs['Normal'].links else None
    if old is not None:
        mx = N.new('ShaderNodeMix'); mx.data_type = 'VECTOR'; L.new(mask, mx.inputs[0]); L.new(old, mx.inputs[4]); L.new(nm.outputs['Normal'], mx.inputs[5])
        L.new(mx.outputs[1], B.inputs['Normal'])
    return m


# ---------------- ferns (Detail meshes, vertex value 'tv' drives colour) ----------------
FERN_RAMP = [(.0, (.02, .05, .008)), (.55, (.05, .11, .018)), (1, (.11, .17, .035))]


def fern_ramp_png(path, w=64):
    """tiny colour strip (u = per-frond value) so the fern colour survives FBX/GLB export and works in Unity"""
    if os.path.exists(path): return path
    im = bpy.data.images.new('fern_ramp', w, 4, alpha=False); px = []
    for j in range(4):
        for i in range(w):
            t = i / (w - 1); a, b = next((FERN_RAMP[k], FERN_RAMP[k + 1]) for k in range(len(FERN_RAMP) - 1) if t <= FERN_RAMP[k + 1][0])
            f = (t - a[0]) / max(b[0] - a[0], 1e-4); px += [(a[1][c] + (b[1][c] - a[1][c]) * f) ** (1 / 2.2) for c in range(3)] + [1]   # linear -> sRGB bytes
    im.pixels = px; im.filepath_raw = path; im.file_format = 'PNG'; im.save(); return path


def fern_mat(name='QW_Fern', ramp=None):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); m.use_backface_culling = False
    if ramp:
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(ramp, check_existing=True); t.interpolation = 'Linear'
        L.new(t.outputs['Color'], B.inputs['Base Color'])
    else:
        at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'
        L.new(K.ramp(N, L, at.outputs['Fac'], FERN_RAMP), B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .55
    return m


def fern_bm(bm, tvs, c, rr, size=1.0, fronds=None, n=20):
    nf = fronds or rr.randint(12, 18)
    for f in range(nf):
        a = f / nf * 6.283 + rr.uniform(-.25, .25); ln = size * rr.uniform(.45, .75); el = rr.uniform(.9, 1.4); val = rr.random()
        d = Vector((math.cos(a), math.sin(a), 0)); side = Vector((-d.y, d.x, 0)); pts = []
        for i in range(n + 1):
            t = i / n; pts.append(c + d * ln * t * .95 + Vector((0, 0, ln * (el * t - (el + .35) * t * t * .9))))
        for i in range(1, n):
            t = i / n; p = pts[i]; tng = (pts[i + 1] - pts[i - 1]).normalized()
            ll = ln * .17 * math.sin(math.pi * min(1, t * 1.1)) * (1 - .3 * t) + .008
            for s in (-1, 1):
                sd = (side * s + tng * .35 + Vector((0, 0, -.12))).normalized(); w = ll * .34
                q0 = p - tng * w * .5; q1 = p + tng * w * .5; tip = p + sd * ll; mid = p + sd * ll * .5
                vs = [bm.verts.new(q0), bm.verts.new(mid - tng * w * .55 + Vector((0, 0, .004))), bm.verts.new(tip), bm.verts.new(mid + tng * w * .7 + Vector((0, 0, .004))), bm.verts.new(q1)]
                bm.faces.new(vs); tvs += [val] * 5
        for i in range(n):
            p0, p1 = pts[i], pts[i + 1]; o = side * .004
            bm.faces.new([bm.verts.new(p0 - o), bm.verts.new(p0 + o), bm.verts.new(p1 + o), bm.verts.new(p1 - o)]); tvs += [val * .5] * 4


def ferns(name, spots, rr, mat=None, tex_dir=None):
    """spots: [(centre, size)] -> one mesh of fern clumps. tex_dir: write <name>_Ramp.png there and map UV u = frond value
    (exportable); without it the colour comes from the 'tv' attribute (Blender preview only)"""
    bm = bmesh.new(); tvs = []
    for c, s in spots: fern_bm(bm, tvs, Vector(c), rr, size=s)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    K.set_tv(o, tvs)
    if tex_dir:
        os.makedirs(tex_dir, exist_ok=True); ramp = fern_ramp_png(os.path.join(tex_dir, 'QW_FernRamp.png'))
        uv = me.uv_layers.new(name='UVMap')
        for poly in me.polygons:
            for li in poly.loop_indices: uv.data[li].uv = (.02 + .96 * tvs[me.loops[li].vertex_index], .5)
        o.data.materials.append(mat or fern_mat(name + '_Mat', ramp))
    else: o.data.materials.append(mat or fern_mat(name + '_Mat'))
    return o
