"""Shared helpers for the 12/07 QN batch-two furniture and props (QN03b-d, QN04b-c), lifted from build_qn02e.py:
node helpers, the Wood060-based old wood, ceramic / water / cloth materials, finalize_bmesh (GrainUV + tv / wear point
attributes), hewn_timber and make_lathe_bmesh. Import it after the build script has reset the scene.
"""
from pathlib import Path
from math import cos, sin, tau, pi, radians, sqrt
import math
import random
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler, noise

ROOT = Path(__file__).resolve().parents[3]
WOOD060_DIR = Path(__import__('os').environ.get('YC_PHOTO_TEX') or ROOT.parent / 'tooling' / 'textures') / 'Wood060'   # ambientCG CC0, kept outside the repo


def _nodes(m):
    m.use_nodes = True
    nt = m.node_tree
    B = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    return nt.nodes, nt.links, B


def _ramp(N, L, src, cols):
    r = N.new('ShaderNodeValToRGB')
    e = r.color_ramp.elements
    e[0].position, e[0].color = cols[0][0], (*cols[0][1], 1.0)
    e[1].position, e[1].color = cols[-1][0], (*cols[-1][1], 1.0)
    for p, c in cols[1:-1]:
        x = e.new(p)
        x.color = (*c, 1.0)
    L.new(src, r.inputs[0])
    return r.outputs['Color']


def _mask(N, L, src, lo, hi):
    n = N.new('ShaderNodeMapRange')
    n.interpolation_type = 'SMOOTHSTEP'
    n.inputs['From Min'].default_value = lo
    n.inputs['From Max'].default_value = hi
    L.new(src, n.inputs['Value'])
    return n.outputs['Result']


def _nz(N, L, scale, detail=6, rough=0.6, stretch=None, vec=None):
    if vec is None:
        vec = N.new('ShaderNodeTexCoord').outputs['Object']
    if stretch:
        mp = N.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = stretch
        L.new(vec, mp.inputs['Vector'])
        vec = mp.outputs['Vector']
    t = N.new('ShaderNodeTexNoise')
    t.inputs['Scale'].default_value = scale
    t.inputs['Detail'].default_value = detail
    t.inputs['Roughness'].default_value = rough
    L.new(vec, t.inputs['Vector'])
    return t.outputs['Fac']


def _mth(N, L, op, a, b=None, clamp=False):
    n = N.new('ShaderNodeMath')
    n.operation = op
    n.use_clamp = clamp
    for i, q in enumerate((a, b)):
        if q is None:
            continue
        if isinstance(q, (int, float)):
            n.inputs[i].default_value = q
        else:
            L.new(q, n.inputs[i])
    return n.outputs[0]


def _mix(N, L, fac, a, b, mode='MIX'):
    n = N.new('ShaderNodeMixRGB')
    n.blend_type = mode
    for i, q in enumerate((fac, a, b)):
        if isinstance(q, (int, float)):
            n.inputs[i].default_value = q
        elif isinstance(q, tuple):
            n.inputs[i].default_value = (*q, 1.0)
        else:
            L.new(q, n.inputs[i])
    return n.outputs[0]


def _bump(N, L, h, strength=0.45, dist=0.005, normal=None):
    b = N.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = strength
    b.inputs['Distance'].default_value = dist
    L.new(h, b.inputs['Height'])
    if normal is not None:
        L.new(normal, b.inputs['Normal'])
    return b.outputs['Normal']


def _load_wood060(key):
    path = str(WOOD060_DIR / f'Wood060_2K-JPG_{key}.jpg')
    im = bpy.data.images.load(path, check_existing=True)
    im.colorspace_settings.name = 'sRGB' if key == 'Color' else 'Non-Color'
    return im


def make_sickbed_wood(name, stain=(0.30, 0.21, 0.145), burnished=False):
    """老藥鋪深灰褐實木（呼應 sickbed-3view-01.png 與 QN02b/QN02c，略偏乾舊沉穩灰褐）。"""
    m = bpy.data.materials.new(name)
    N, L, B = _nodes(m)

    uv_node = N.new('ShaderNodeUVMap')
    uv_node.uv_map = 'GrainUV'
    uv_vec = uv_node.outputs['UV']

    t_col = N.new('ShaderNodeTexImage')
    t_col.image = _load_wood060('Color')
    L.new(uv_vec, t_col.inputs['Vector'])

    t_rgh = N.new('ShaderNodeTexImage')
    t_rgh.image = _load_wood060('Roughness')
    L.new(uv_vec, t_rgh.inputs['Vector'])

    t_nrm = N.new('ShaderNodeTexImage')
    t_nrm.image = _load_wood060('NormalGL')
    L.new(uv_vec, t_nrm.inputs['Vector'])

    attr_tv = N.new('ShaderNodeAttribute')
    attr_tv.attribute_name = 'tv'
    tv_tint = _ramp(N, L, attr_tv.outputs['Fac'], [
        (0.0, (0.78, 0.75, 0.71)),
        (0.5, (1.00, 1.00, 1.00)),
        (1.0, (1.18, 1.13, 1.06)),
    ])

    fine_grain = _nz(N, L, 1.0, detail=9, rough=0.68, stretch=(3.0, 44.0, 1.0), vec=uv_vec)
    macro_var = _nz(N, L, 1.4, detail=4, rough=0.58)

    # Wood060 carries the fibre, while the old shop stain sets the colour.
    from qn_oldwood import grey_photo
    worn = 'Top' in name or 'Bench' in name or 'Stair' in name
    tea = 'QN03b' in name
    base = (.046, .020, .0088) if tea else (.039, .023, .012)
    if 'PlankWood' in name: base = (.040, .030, .020)
    grade = (stain[0]/.56)**.72 * (1.14 if worn else .85)
    c = grey_photo(N,L,t_col.outputs['Color'],tuple(v*grade for v in base),contrast=1.23)
    c = _mix(N, L, 1.0, c, tv_tint, 'MULTIPLY')
    c = _mix(N, L, 0.58, c, _ramp(N, L, macro_var, [
        (0.28, (0.80, 0.77, 0.73)), (0.52, (1.0, 1.0, 1.0)), (0.76, (1.16, 1.12, 1.05))
    ]), 'MULTIPLY')
    c = _mix(N, L, 0.52, c, _ramp(N, L, fine_grain, [
        (0.32, (0.42, 0.38, 0.34)), (0.42, (0.88, 0.86, 0.84)), (0.56, (1.0, 1.0, 1.0))
    ]), 'MULTIPLY')

    ao = N.new('ShaderNodeAmbientOcclusion')
    ao.samples = 4
    ao.inputs['Distance'].default_value = 0.10
    c = _mix(N, L, 0.75, c, _ramp(N, L, ao.outputs['AO'], [
        (0.18, (0.46, 0.42, 0.37)), (0.65, (0.90, 0.88, 0.86)), (0.95, (1.0, 1.0, 1.0))
    ]), 'MULTIPLY')

    geo = N.new('ShaderNodeNewGeometry')
    c = _mix(N, L, 0.80, c, _ramp(N, L, geo.outputs['Pointiness'], [
        (0.45, (0.72, 0.68, 0.64)), (0.50, (1.0, 1.0, 1.0)), (0.555, (1.36, 1.28, 1.16))
    ]), 'MULTIPLY')

    # 腳底微灰磨舊（z=0..0.12 m）
    pos_z = N.new('ShaderNodeSeparateXYZ')
    L.new(geo.outputs['Position'], pos_z.inputs['Vector'])
    floor_dust = _mth(N, L, 'SUBTRACT', 1.0, _mask(N, L, pos_z.outputs['Z'], 0.005, 0.13))
    dust_nz = _mth(N, L, 'MULTIPLY', floor_dust, _mask(N, L, macro_var, 0.30, 0.72))
    c = _mix(N, L, _mth(N, L, 'MULTIPLY', dust_nz, 0.54), c, (0.026, 0.016, 0.009))

    # 床緣與矮几面手摸磨亮（wear 屬性）
    attr_wear = N.new('ShaderNodeAttribute')
    attr_wear.attribute_name = 'wear'
    wf = attr_wear.outputs['Fac']
    c = _mix(N, L, _mth(N, L, 'MULTIPLY', wf, 0.73), c, _mix(N, L, 1.0, c, (1.55, 1.46, 1.28), 'MULTIPLY'))

    r_base = N.new('ShaderNodeMapRange')
    r_base.inputs['To Min'].default_value = 0.48 if burnished else 0.60
    r_base.inputs['To Max'].default_value = 0.78 if burnished else 0.88
    L.new(t_rgh.outputs['Color'], r_base.inputs['Value'])
    r_out = _mix(N, L, _mth(N, L, 'MULTIPLY', wf, 0.60), r_base.outputs['Result'], (0.44, 0.44, 0.44))
    r_out = _mix(N, L, _mth(N, L, 'MULTIPLY', dust_nz, 0.45), r_out, (0.92, 0.92, 0.92))

    L.new(c, B.inputs['Base Color'])
    L.new(r_out, B.inputs['Roughness'])
    B.inputs['Specular IOR Level'].default_value = 0.30

    nm = N.new('ShaderNodeNormalMap')
    nm.uv_map = 'GrainUV'
    nm.inputs['Strength'].default_value = 0.50 if burnished else 0.62
    L.new(t_nrm.outputs['Color'], nm.inputs['Color'])
    L.new(_bump(N, L, fine_grain, strength=0.22, dist=0.0025, normal=nm.outputs['Normal']), B.inputs['Normal'])
    return m


def make_straw_mat_material(name='M_QN02e_StrawMat'):
    """編織藺草蓆（乾淨但舊）：真實經緯交錯編織紋、每根草莖細微色差、中央微泛暖金、四邊素布包邊。"""
    m = bpy.data.materials.new(name)
    N, L, B = _nodes(m)

    uv_node = N.new('ShaderNodeUVMap')
    uv_node.uv_map = 'GrainUV'
    uv = uv_node.outputs['UV']
    sep = N.new('ShaderNodeSeparateXYZ')
    L.new(uv, sep.inputs['Vector'])
    u_c, v_c = sep.outputs['X'], sep.outputs['Y']

    # 細密經緯編織波紋（沿床長 U 約 120 條橫草莖、沿床寬 V 約 38 條經線槽，雙經交錯）
    wave_u = _mth(N, L, 'SINE', _mth(N, L, 'MULTIPLY', u_c, 165.0 * tau))
    wave_v = _mth(N, L, 'SINE', _mth(N, L, 'MULTIPLY', v_c, 42.0 * tau))
    # 交錯編織高度：每兩行錯半步（用 cos(u*82.5*tau) 調變 v）
    alt = _mth(N, L, 'SINE', _mth(N, L, 'ADD',
                                  _mth(N, L, 'MULTIPLY', v_c, 42.0 * tau),
                                  _mth(N, L, 'MULTIPLY', wave_u, 1.35)))
    # 主草莖圓弧拱起 + 經線收緊縫
    reed_arch = _mth(N, L, 'ADD',
                     _mth(N, L, 'MULTIPLY', _mth(N, L, 'ADD', _mth(N, L, 'MULTIPLY', wave_u, 0.5), 0.5), 0.58),
                     _mth(N, L, 'MULTIPLY', _mth(N, L, 'ADD', _mth(N, L, 'MULTIPLY', alt, 0.5), 0.5), 0.42))

    # 草莖逐條色差（沿 U 方向高頻、V 方向低頻的拉伸雜訊）+ 中尺度使用包漿
    reed_var = _nz(N, L, 1.0, detail=6, rough=0.65, stretch=(95.0, 3.5, 1.0), vec=uv)
    macro_use = _nz(N, L, 2.8, detail=5, rough=0.58, vec=uv)
    fine_fiber = _nz(N, L, 1.0, detail=8, rough=0.72, stretch=(180.0, 22.0, 1.0), vec=uv)

    # 暖麥稈乾草色（乾淨不髒污，帶長年日曬與擦拭的微溫潤麥金）
    straw_col = _ramp(N, L, reed_var, [
        (0.24, (0.34, 0.255, 0.135)),
        (0.50, (0.50, 0.395, 0.225)),
        (0.76, (0.62, 0.505, 0.305)),
    ])
    # 編織縫隙略深
    weave_shade = _ramp(N, L, reed_arch, [
        (0.15, (0.58, 0.53, 0.46)),
        (0.55, (0.94, 0.92, 0.89)),
        (0.88, (1.08, 1.06, 1.02)),
    ])
    straw_col = _mix(N, L, 0.85, straw_col, weave_shade, 'MULTIPLY')
    # 整體柔和深淺過渡（微舊感）
    straw_col = _mix(N, L, 0.42, straw_col, _ramp(N, L, macro_use, [
        (0.28, (0.84, 0.80, 0.74)), (0.72, (1.10, 1.06, 0.98))
    ]), 'MULTIPLY')

    # 四邊粗麻布包邊（由頂點屬性 wear=1 標記包邊布條！）
    attr_bind = N.new('ShaderNodeAttribute')
    attr_bind.attribute_name = 'wear'
    bind_fac = attr_bind.outputs['Fac']
    bind_nz = _nz(N, L, 120.0, detail=6, rough=0.7, vec=uv)
    bind_col = _ramp(N, L, bind_nz, [
        (0.30, (0.16, 0.135, 0.105)),
        (0.70, (0.25, 0.215, 0.17)),
    ])

    c = _mix(N, L, bind_fac, straw_col, bind_col)

    ao = N.new('ShaderNodeAmbientOcclusion')
    ao.samples = 4
    ao.inputs['Distance'].default_value = 0.06
    c = _mix(N, L, 0.65, c, _ramp(N, L, ao.outputs['AO'], [
        (0.20, (0.55, 0.50, 0.44)), (0.85, (1.0, 1.0, 1.0))
    ]), 'MULTIPLY')

    # 草蓆表面長年擦拭呈微絲光 (0.58..0.76)，布包邊偏啞光 (0.88)
    r_straw = _ramp(N, L, reed_arch, [(0.2, (0.80, 0.80, 0.80)), (0.8, (0.58, 0.58, 0.58))])
    r_out = _mix(N, L, bind_fac, r_straw, (0.89, 0.89, 0.89))

    L.new(c, B.inputs['Base Color'])
    L.new(r_out, B.inputs['Roughness'])
    B.inputs['Specular IOR Level'].default_value = 0.28

    h_straw = _mth(N, L, 'ADD', _mth(N, L, 'MULTIPLY', reed_arch, 0.78), _mth(N, L, 'MULTIPLY', fine_fiber, 0.22))
    h_final = _mix(N, L, bind_fac, h_straw, bind_nz)
    L.new(_bump(N, L, h_final, strength=0.68, dist=0.004), B.inputs['Normal'])
    return m


def make_basin_material(name='M_QN02e_BasinCeramic'):
    """粗陶厚胎老水盆（呼應 sickbed-3view-01.png）：外腹深褐帶木箍/拉坯紋、內壁青灰老釉、圈足露胎。"""
    m = bpy.data.materials.new(name)
    N, L, B = _nodes(m)
    ob = N.new('ShaderNodeTexCoord').outputs['Object']
    sep = N.new('ShaderNodeSeparateXYZ')
    L.new(ob, sep.inputs['Vector'])

    # 拉坯細環紋 + 礦物顆粒斑駁
    throw_ring = _mth(N, L, 'SINE', _mth(N, L, 'MULTIPLY', sep.outputs['Z'], 210.0))
    n_med = _nz(N, L, 18.0, detail=7, rough=0.68)
    n_speck = _nz(N, L, 120.0, detail=6, rough=0.72)

    # 外壁：深褐灰粗陶（近青灰釉口緣過渡）
    ext_col = _ramp(N, L, n_med, [
        (0.28, (0.14, 0.105, 0.075)),
        (0.55, (0.24, 0.185, 0.135)),
        (0.78, (0.31, 0.25, 0.19)),
    ])
    # 內壁與口緣：溫潤青灰老釉（wear=1 標記內壁與口緣）
    int_col = _ramp(N, L, n_med, [
        (0.28, (0.22, 0.255, 0.225)),
        (0.55, (0.31, 0.345, 0.305)),
        (0.78, (0.38, 0.405, 0.355)),
    ])
    attr_w = N.new('ShaderNodeAttribute')
    attr_w.attribute_name = 'wear'
    wf = attr_w.outputs['Fac']
    c = _mix(N, L, wf, ext_col, int_col)
    c = _mix(N, L, 0.32, c, _ramp(N, L, n_speck, [
        (0.32, (0.68, 0.65, 0.60)), (0.68, (1.15, 1.12, 1.08))
    ]), 'MULTIPLY')

    ao = N.new('ShaderNodeAmbientOcclusion')
    ao.samples = 4
    ao.inputs['Distance'].default_value = 0.05
    c = _mix(N, L, 0.70, c, _ramp(N, L, ao.outputs['AO'], [
        (0.20, (0.48, 0.45, 0.40)), (0.80, (1.0, 1.0, 1.0))
    ]), 'MULTIPLY')

    # 外壁半啞粗陶 (0.72..0.85)，內壁青釉帶微水光 (0.26..0.38)
    r_out = _mix(N, L, wf, (0.78, 0.78, 0.78), (0.30, 0.30, 0.30))
    L.new(c, B.inputs['Base Color'])
    L.new(r_out, B.inputs['Roughness'])
    B.inputs['Specular IOR Level'].default_value = 0.42

    h = _mth(N, L, 'ADD', _mth(N, L, 'MULTIPLY', n_speck, 0.55), _mth(N, L, 'MULTIPLY', throw_ring, 0.20))
    L.new(_bump(N, L, h, strength=0.35, dist=0.002), B.inputs['Normal'])
    return m


def make_water_material(name='M_QN02e_CleanHotWater'):
    """清澈溫熱水面（乾淨清爽、低粗糙度微水紋，透過微青透亮底色呈現盆內乾淨熱水）。"""
    m = bpy.data.materials.new(name)
    N, L, B = _nodes(m)
    ob = N.new('ShaderNodeTexCoord').outputs['Object']
    # 柔和同心溫熱微漣漪
    len_xy = N.new('ShaderNodeVectorMath')
    len_xy.operation = 'LENGTH'
    sep = N.new('ShaderNodeSeparateXYZ')
    L.new(ob, sep.inputs['Vector'])
    comb = N.new('ShaderNodeCombineXYZ')
    L.new(sep.outputs['X'], comb.inputs['X'])
    L.new(sep.outputs['Y'], comb.inputs['Y'])
    L.new(comb.outputs['Vector'], len_xy.inputs[0])

    ripple = _mth(N, L, 'SINE', _mth(N, L, 'MULTIPLY', len_xy.outputs['Value'], 95.0))
    soft_nz = _nz(N, L, 22.0, detail=4, rough=0.45)

    # 反映清澈水深＋青灰盆底的清透色調（烘成 PBR 時仍保持清亮水光質感）
    c = _ramp(N, L, len_xy.outputs['Value'], [
        (0.0, (0.19, 0.255, 0.245)),
        (0.11, (0.26, 0.315, 0.295)),
        (0.14, (0.33, 0.365, 0.335)),
    ])
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.07
    B.inputs['Specular IOR Level'].default_value = 0.65
    B.inputs['IOR'].default_value = 1.333
    h = _mth(N, L, 'ADD', _mth(N, L, 'MULTIPLY', ripple, 0.4), _mth(N, L, 'MULTIPLY', soft_nz, 0.6))
    L.new(_bump(N, L, h, strength=0.09, dist=0.001), B.inputs['Normal'])
    return m


def make_cloth_material(name='M_QN02e_Washcloth'):
    """乾淨舊本色粗棉麻巾（暖米白無文字，有細密織布紋）。"""
    m = bpy.data.materials.new(name)
    N, L, B = _nodes(m)
    uv = N.new('ShaderNodeUVMap')
    uv.uv_map = 'GrainUV'
    sep = N.new('ShaderNodeSeparateXYZ')
    L.new(uv.outputs['UV'], sep.inputs['Vector'])

    w1 = _mth(N, L, 'SINE', _mth(N, L, 'MULTIPLY', sep.outputs['X'], 280.0))
    w2 = _mth(N, L, 'SINE', _mth(N, L, 'MULTIPLY', sep.outputs['Y'], 280.0))
    weave = _mth(N, L, 'ADD', _mth(N, L, 'MULTIPLY', w1, 0.5), _mth(N, L, 'MULTIPLY', w2, 0.5))
    macro = _nz(N, L, 12.0, detail=5, rough=0.6)

    c = _ramp(N, L, macro, [
        (0.28, (0.55, 0.50, 0.41)),
        (0.58, (0.67, 0.62, 0.53)),
        (0.82, (0.74, 0.69, 0.60)),
    ])
    ao = N.new('ShaderNodeAmbientOcclusion')
    ao.samples = 4
    ao.inputs['Distance'].default_value = 0.03
    c = _mix(N, L, 0.65, c, _ramp(N, L, ao.outputs['AO'], [
        (0.20, (0.58, 0.54, 0.48)), (0.85, (1.0, 1.0, 1.0))
    ]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.90
    B.inputs['Specular IOR Level'].default_value = 0.16
    L.new(_bump(N, L, weave, strength=0.28, dist=0.0012), B.inputs['Normal'])
    return m




# ============================================================
# 2. 幾何工具（嚴格對齊 z=0、零共面重疊、方向性 GrainUV、WEIGHTED_NORMAL）
# ============================================================
def make_empty(name, parent=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    o.empty_display_size = 0.12
    o.parent = parent
    o.location = loc
    return o


def set_point_attr(me, name, vals):
    a = me.attributes.new(name, 'FLOAT', 'POINT')
    a.data.foreach_set('value', np.array(vals, dtype=np.float32))


def assign_grain_uv(me, grain_axis='X', tile_m=0.80, seed=0):
    uv_l = me.uv_layers.get('GrainUV') or me.uv_layers.new(name='GrainUV')
    rng = random.Random(seed)
    u0, v0 = rng.uniform(0.0, 1.0), rng.uniform(0.0, 1.0)
    g_idx = 'XYZ'.index(grain_axis)
    for poly in me.polygons:
        dom = max(range(3), key=lambda i: abs(poly.normal[i]))
        plane = [i for i in range(3) if i != dom]
        if g_idx in plane:
            along = g_idx
            across = next(i for i in plane if i != g_idx)
        else:
            along, across = plane[0], plane[1]
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv_l.data[li].uv = (u0 + co[along] / tile_m, v0 + co[across] / tile_m)


def finalize_bmesh(bm, name, parent, mat, grain_axis='X', tv_val=0.5, wear_fn=None,
                   smooth=False, weighted_normal=False, seed=0, loc=(0, 0, 0), rot=(0, 0, 0),
                   keep_existing_uv=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    me.materials.append(mat)
    if not keep_existing_uv:
        assign_grain_uv(me, grain_axis=grain_axis, seed=seed)
    nv = len(me.vertices)
    tvs = [float(tv_val)] * nv if isinstance(tv_val, (int, float)) else [float(tv_val(v.co)) for v in me.vertices]
    set_point_attr(me, 'tv', tvs)
    if wear_fn is None:
        ws = [0.0] * nv
    elif isinstance(wear_fn, (int, float)):
        ws = [float(wear_fn)] * nv
    else:
        ws = [float(max(0.0, min(1.0, wear_fn(v.co)))) for v in me.vertices]
    set_point_attr(me, 'wear', ws)

    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    if weighted_normal:
        wn = o.modifiers.new('WN', 'WEIGHTED_NORMAL')
        wn.weight = 100
        wn.keep_sharp = False
    return o


def hewn_timber(parent, name, center, size, mat, grain_axis=None, bevel=0.004,
                wobble=0.0008, seed=1, tv=0.5, wear_fn=None, ground_flat=False):
    sx, sy, sz = size
    if grain_axis is None:
        grain_axis = 'XYZ'[[sx, sy, sz].index(max(sx, sy, sz))]
    g_idx = 'XYZ'.index(grain_axis)

    bm = bmesh.new()
    n_along = max(2, min(12, int(size[g_idx] / 0.14)))
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(size) * 0.28),
                        segments=2, affect='EDGES', clamp_overlap=True)
    long_edges = [e for e in bm.edges
                  if (e.verts[1].co - e.verts[0].co).length > 0.08
                  and abs((e.verts[1].co - e.verts[0].co)[g_idx]) / (e.verts[1].co - e.verts[0].co).length > 0.85]
    if long_edges and n_along > 1:
        bmesh.ops.subdivide_edges(bm, edges=long_edges, cuts=n_along - 1, use_grid_fill=False)

    sd = Vector((seed * 7.13, seed * 3.71, seed * 5.29))
    hx, hy, hz = sx / 2.0, sy / 2.0, sz / 2.0
    for v in bm.verts:
        p = v.co
        near_edge = sum(1 for q, h in enumerate((hx, hy, hz)) if abs(abs(p[q]) - h) < bevel * 1.6)
        amp = wobble * (1.4 if near_edge >= 2 else 0.65)
        nv = noise.noise(p * 6.2 + sd)
        for q, h in enumerate((hx, hy, hz)):
            if q == 2 and ground_flat and p[2] < -hz + 0.003:
                p[2] = -hz
                continue
            if abs(p[q]) > h - bevel * 2.0 and h > 0.008:
                sgn = 1.0 if p[q] >= 0 else -1.0
                p[q] = sgn * max(0.0, abs(p[q]) - abs(nv) * amp)

    return finalize_bmesh(bm, name, parent, mat, grain_axis=grain_axis, tv_val=tv,
                          wear_fn=wear_fn, smooth=True, weighted_normal=True, seed=seed, loc=center)


def make_lathe_bmesh(profile, sides=40, wobble_amp=0.0, wobble_freq=18.0, seed=1):
    bm = bmesh.new()
    sd = Vector((seed * 3.7, seed * 5.9, seed * 2.3))
    rings = []
    for r, z in profile:
        ring = []
        for i in range(sides):
            ang = i * tau / sides
            rr, zz = r, z
            if wobble_amp > 0.0 and r > 0.005:
                pn = Vector((cos(ang) * r, sin(ang) * r, z)) * wobble_freq + sd
                rr += wobble_amp * noise.noise(pn)
                zz += wobble_amp * 0.4 * noise.noise(pn + Vector((5.1, 2.3, 4.7)))
            ring.append(bm.verts.new((rr * cos(ang), rr * sin(ang), zz)))
        rings.append(ring)
    for j in range(len(rings) - 1):
        for i in range(sides):
            i2 = (i + 1) % sides
            bm.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
    if profile[0][0] > 1e-4:
        c0 = bm.verts.new((0.0, 0.0, profile[0][1]))
        for i in range(sides):
            bm.faces.new((rings[0][(i + 1) % sides], rings[0][i], c0))
    if profile[-1][0] > 1e-4:
        c1 = bm.verts.new((0.0, 0.0, profile[-1][1]))
        for i in range(sides):
            bm.faces.new((rings[-1][i], rings[-1][(i + 1) % sides], c1))
    return bm
