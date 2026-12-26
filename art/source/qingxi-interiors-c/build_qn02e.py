"""QN02e 藥鋪病床角（木床 1.9×0.9 m、編織草蓆、矮木几、一盆清澈熱水＋素布巾）。
Blender 4.5 LTS 正式生產腳本：對齊 art/references/QN02e/sickbed-three-view-cand-3.png 與 prompt.txt（12-09：矮几移到床頭側邊），
原點於整組底部中心 z=0、正面朝 -Y。

用法：
  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn02e.py -- --round v1
"""
from pathlib import Path
from math import cos, sin, tau, pi, radians, sqrt
import math
import sys
import json
import random
import bpy
import os as _qos, sys as _qsys
_qsys.path.insert(0, _qos.path.dirname(_qos.path.abspath(__file__)))
import qn_gpu   # 12-15：Cycles 用顯示卡
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler, noise
sys.path.insert(0, str(Path(__file__).resolve().parent))
import qn_oldwood   # r3：家具舊木灰褐底色

ROOT = Path(__file__).resolve().parents[3]
SOURCE = Path(__file__).resolve().parent
BLEND_DIR = SOURCE / 'blend'
WOOD060_DIR = ROOT / 'art/textures/qingxi-interiors-c/Wood060'
if not WOOD060_DIR.exists():
    WOOD060_DIR = ROOT.parent / 'tooling/textures/Wood060'
BLEND_DIR.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'


# ============================================================
# 1. 材質系統（舊深褐實木 Wood060、編織草蓆＋布包邊、粗陶水盆、清澈水面、素麻巾）
# ============================================================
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

    c = qn_oldwood.grey_photo(N, L, t_col.outputs['Color'], stain)   # r3：照片只取明暗 × 灰褐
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
    c = _mix(N, L, _mth(N, L, 'MULTIPLY', dust_nz, 0.38), c, (0.26, 0.22, 0.175))

    # 床緣與矮几面手摸磨亮（wear 屬性）
    attr_wear = N.new('ShaderNodeAttribute')
    attr_wear.attribute_name = 'wear'
    wf = attr_wear.outputs['Fac']
    c = _mix(N, L, _mth(N, L, 'MULTIPLY', wf, 0.40), c, _mix(N, L, 1.0, c, (1.22, 1.14, 1.04), 'MULTIPLY'))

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


mat_bed_frame = make_sickbed_wood('M_QN02e_BedWood', stain=qn_oldwood.BED_FRAME, burnished=False)
mat_bed_panel = make_sickbed_wood('M_QN02e_BedPanel', stain=qn_oldwood.BED_PANEL, burnished=False)
mat_table_top = make_sickbed_wood('M_QN02e_TableTop', stain=qn_oldwood.BED_TABLE, burnished=True)
mat_straw = make_straw_mat_material('M_QN02e_StrawMat')
mat_basin = make_basin_material('M_QN02e_BasinCeramic')
mat_water = make_water_material('M_QN02e_CleanHotWater')
mat_cloth = make_cloth_material('M_QN02e_Washcloth')


# ============================================================
# 2. 幾何工具（嚴格對齊 z=0、零共面重疊、方向性 GrainUV、WEIGHTED_NORMAL）
# ============================================================
def make_empty(name, parent=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    scene.collection.objects.link(o)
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
    scene.collection.objects.link(o)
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


# ============================================================
# 3. 四件主體建構（全組底部中心對齊 (0, 0, 0)，正面朝 -Y）
# ============================================================
# 整體配置（全組背線切齊 Y = +0.45，方便貼齊藥鋪後牆或側牆角！）：
#   - 木床 1.90 × 0.90 m：中心 (-0.27, 0.0, 0.0) -> X ∈ [-1.22, +0.68], Y ∈ [-0.45, +0.45]
#     床頭板位於 +X 端 (+0.68)，床尾位於 -X 端 (-1.22) 平直無高擋板（對齊 prompt.txt & #25）
#   - 編織草蓆 1.76 × 0.80 m：平貼床板面 z=0.440，自然柔和微垂與布包邊
#   - 矮木几 0.46 × 0.44 × 0.45 m：緊靠床頭旁 X ∈ [+0.76, +1.22], Y ∈ [+0.01, +0.45]（中心 (+0.99, +0.23, 0.0)）
#   - 熱水粗陶盆 + 素麻布巾：置於矮木几上 z=0.450（Detail_* 子物件）
# 總外框：X ∈ [-1.22, +1.22]（對稱寬 2.44 m），Y ∈ [-0.45, +0.45]（對稱深 0.90 m），Z ∈ [0.0, 0.88 m]！

BED_CX = 0.0   # 12-09: bed centred; the side table stands beside the head on the open (-Y) side, as in sickbed-three-view-cand-3
BED_L = 1.90
BED_W = 0.90
BED_DECK_Z = 0.440
BED_HEAD_H = 0.880
LEG_W = 0.068

root_bed = make_empty('QN02e_Bed', loc=(BED_CX, 0.0, 0.0))
root_mat = make_empty('QN02e_StrawMat', loc=(BED_CX, 0.0, 0.0))
root_table = make_empty('QN02e_SideTable', loc=(0.70, -0.72, 0.0))
root_detail = make_empty('QN02e_Details', loc=(0.70, -0.72, 0.450))


def build_wooden_bed(parent):
    """1.90 × 0.90 m 老中式實木單人病床：四支粗方腿、僅床頭(+X)有兩格鑲板床頭板、床尾(-X)平直開放、貫穿榫卯端頭與實木床板。"""
    hl, hw = BED_L / 2.0, BED_W / 2.0  # 0.95, 0.45
    lx_head = hl - LEG_W / 2.0   # +0.916
    lx_foot = -hl + LEG_W / 2.0  # -0.916
    ly_pos = hw - LEG_W / 2.0    # ±0.416

    # 1. 四支粗實木床腿（床頭兩支高 0.88 m，床尾兩支高 0.444 m 與床緣齊平無高欄！）
    for sy_idx, sy in enumerate((-1, 1)):
        # 床頭柱 (+X)
        hewn_timber(parent, f'床頭立柱_{sy_idx + 1}', (lx_head, sy * ly_pos, BED_HEAD_H / 2.0),
                    (LEG_W, LEG_W, BED_HEAD_H), mat_bed_frame, grain_axis='Z',
                    bevel=0.005, wobble=0.0009, seed=10 + sy_idx, tv=0.40 + 0.06 * sy, ground_flat=True)
        # 床尾腿 (-X，平直收口無高擋板)
        hewn_timber(parent, f'床尾立腿_{sy_idx + 1}', (lx_foot, sy * ly_pos, 0.222),
                    (LEG_W, LEG_W, 0.444), mat_bed_frame, grain_axis='Z',
                    bevel=0.005, wobble=0.0009, seed=14 + sy_idx, tv=0.44 + 0.05 * sy, ground_flat=True)

    # 2. 四週主床框橫枋（內縮於柱外緣 8 mm 呈現清晰榫接層次並杜絕共面重疊）
    #    前後長側枋（X 紋，上緣略磨亮供病人坐起倚靠）
    rail_len_x = BED_L - 2 * LEG_W + 0.016
    for sy_idx, sy in enumerate((-1, 1)):
        hewn_timber(parent, f'床側主枋_{sy_idx + 1}', (0.0, sy * (hw - 0.036), 0.376),
                    (rail_len_x, 0.044, 0.118), mat_bed_frame, grain_axis='X',
                    bevel=0.005, wobble=0.0008, seed=20 + sy_idx, tv=0.48 + 0.04 * sy,
                    wear_fn=lambda co: 0.65 if co.z > 0.03 else 0.1)
        # 側下補強棖條（離地 16 cm 增加古樸穩定感，且內退於主枋）
        hewn_timber(parent, f'床側下棖_{sy_idx + 1}', (0.0, sy * (hw - 0.036), 0.165),
                    (rail_len_x, 0.032, 0.040), mat_bed_frame, grain_axis='X',
                    bevel=0.0035, wobble=0.0007, seed=24 + sy_idx, tv=0.42)

    # 床頭端(+X)與床尾端(-X)主橫枋（Y 紋）
    rail_len_y = BED_W - 2 * LEG_W + 0.016
    hewn_timber(parent, '床尾端枋', (lx_foot, 0.0, 0.376), (0.044, rail_len_y, 0.118),
                mat_bed_frame, grain_axis='Y', bevel=0.005, wobble=0.0008, seed=28, tv=0.46,
                wear_fn=lambda co: 0.55 if co.z > 0.03 else 0.1)
    hewn_timber(parent, '床頭下端枋', (lx_head, 0.0, 0.376), (0.044, rail_len_y, 0.118),
                mat_bed_frame, grain_axis='Y', bevel=0.005, wobble=0.0008, seed=29, tv=0.45)

    # 床尾與床頭下橫棖
    hewn_timber(parent, '床尾下棖', (lx_foot, 0.0, 0.165), (0.032, rail_len_y, 0.040),
                mat_bed_frame, grain_axis='Y', bevel=0.0035, wobble=0.0007, seed=30, tv=0.41)
    hewn_timber(parent, '床頭下棖', (lx_head, 0.0, 0.165), (0.032, rail_len_y, 0.040),
                mat_bed_frame, grain_axis='Y', bevel=0.0035, wobble=0.0007, seed=31, tv=0.41)

    # 3. 兩格鑲板床頭板（僅在 +X 床頭端，z=0.44..0.855，對齊 sickbed-3view-01.png！）
    #    床頭上大枋（Y 紋）
    hewn_timber(parent, '床頭上橫枋', (lx_head, 0.0, 0.822), (0.048, rail_len_y, 0.068),
                mat_bed_frame, grain_axis='Y', bevel=0.005, wobble=0.0008, seed=34, tv=0.50,
                wear_fn=lambda co: 0.55 if co.z > 0.015 else 0.1)
    #    床頭中隔直檔（Z 紋，把床頭分成對稱兩格鑲板）
    hewn_timber(parent, '床頭中直檔', (lx_head, 0.0, 0.614), (0.042, 0.056, 0.360),
                mat_bed_frame, grain_axis='Z', bevel=0.0035, wobble=0.0006, seed=35, tv=0.44)
    #    左右兩片 recessed 鑲板（橫紋 Y，帶細微橫向兩拼板縫呼應 sickbed-3view-01.png 背面圖）
    inner_pw = (rail_len_y - 0.056) / 2.0 + 0.008
    for sy_idx, sy in enumerate((-1, 1)):
        py = sy * (0.028 + (rail_len_y - 0.056) / 4.0)
        # 上下各一片微退縮鑲板（錯開高度形成自然雙板鑲嵌線）
        hewn_timber(parent, f'床頭鑲板_{sy_idx + 1}_下', (lx_head, py, 0.534),   # 12-09: bottom 8 mm above the mullion's end (was within 1 mm)
                    (0.022, inner_pw, 0.178), mat_bed_panel, grain_axis='Y',
                    bevel=0.0022, wobble=0.0005, seed=38 + sy_idx, tv=0.38 + 0.12 * sy_idx)
        hewn_timber(parent, f'床頭鑲板_{sy_idx + 1}_上', (lx_head, py, 0.706),
                    (0.022, inner_pw, 0.178), mat_bed_panel, grain_axis='Y',
                    bevel=0.0022, wobble=0.0005, seed=42 + sy_idx, tv=0.58 - 0.10 * sy_idx)

    # 貫穿榫卯木頭端頭細節（露出床頭與床尾外柱側 3.5 mm，對齊 sickbed-3view-01.png！）
    for px_end, sgn_x in ((lx_head + LEG_W / 2.0, 1), (lx_foot - LEG_W / 2.0, -1)):
        for sy in (-1, 1):
            for pz in (0.376, 0.165):
                hewn_timber(parent, f'貫穿榫頭_{sgn_x}_{sy}_{int(pz * 100)}',
                            (px_end + sgn_x * 0.001, sy * ly_pos, pz),
                            (0.010, 0.018, 0.032), mat_bed_frame, grain_axis='X',
                            bevel=0.0018, wobble=0.0002, seed=50 + sy, tv=0.25)

    # 4. 承重底托橫梁（3 根藏於床板下方，承托實木床板）
    for k, bx in enumerate((-0.46, 0.0, 0.46)):
        hewn_timber(parent, f'床底橫撐_{k + 1}', (bx, 0.0, 0.398),
                    (0.048, BED_W - 0.115, 0.042), mat_bed_frame, grain_axis='Y',
                    bevel=0.003, wobble=0.0005, seed=60 + k, tv=0.38)

    # 5. 實木縱向拼板床面（7 條實木床板沿 X 鋪滿，z=0.419..0.440，板間留 4 mm 自然透氣縫）
    deck_w = BED_W - 0.116  # 0.784 m（收在前後主側枋內側，與主側枋頂面齊平於 0.440）
    deck_l = BED_L - 0.116  # 1.784 m
    n_slats = 7
    gap_y = 0.0045
    slat_w = (deck_w - (n_slats - 1) * gap_y) / n_slats
    rng = random.Random(77)
    for k in range(n_slats):
        sy_pos = -deck_w / 2.0 + k * (slat_w + gap_y) + slat_w / 2.0
        hewn_timber(parent, f'床面木板_{k + 1}', (0.0, sy_pos, 0.4295),
                    (deck_l, slat_w, 0.021), mat_bed_panel, grain_axis='X',
                    bevel=0.0024, wobble=0.0004, seed=70 + k, tv=rng.uniform(0.32, 0.72))


def build_woven_straw_mat(parent):
    """自然貼合床面的編織草蓆（1.74 × 0.78 m，厚 7 mm）：
    修正參考圖誇張船形翹角，改為自然微凹貼合床板＋四邊素布包邊（edge binding）＋極輕微手工邊緣起伏。
    底面坐於 z=0.440（略嵌入 0.5 mm 於局部接觸點確保 0 mm 接觸且無平面共面 Z-fighting）。"""
    ml, mw = 1.74, 0.78
    nx, ny = 44, 22
    thick = 0.0075
    z_base = BED_DECK_Z + 0.0008  # 避免整面與床板 z=0.440 大面積共面重疊，同時中央垂觸 z=0.4395 確保 0 mm 接觸

    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new('GrainUV')
    top_g = [[None] * (ny + 1) for _ in range(nx + 1)]
    bot_g = [[None] * (ny + 1) for _ in range(nx + 1)]
    v_bind = {}

    for i in range(nx + 1):
        u = i / nx        # 0..1 along X
        su = u * 2.0 - 1.0  # -1..+1
        lx = su * (ml / 2.0)
        for j in range(ny + 1):
            v = j / ny    # 0..1 along Y
            sv = v * 2.0 - 1.0
            ly = sv * (mw / 2.0)

            # 1. 自然平緩中央睡臥微凹（深約 2.5 mm，貼合床板 z=0.4395）
            center_sag = -0.0018 * math.exp(-((su * 1.45) ** 2 + (sv * 1.55) ** 2))
            # 2. 邊緣與四角極輕微自然柔順微翹（僅 3..6 mm，完全不誇張！）
            edge_u = max(0.0, abs(su) - 0.80) / 0.20
            edge_v = max(0.0, abs(sv) - 0.80) / 0.20
            soft_lift = 0.0042 * (edge_u ** 2.0) + 0.0028 * (edge_v ** 2.0) + 0.0025 * (edge_u * edge_v)
            # 3. 細微手工草蓆波浪起伏（讓光影呈現柔軟編織質感而非硬板）
            ripple = 0.0011 * sin(su * 7.5 + 0.4) * cos(sv * 5.2 - 0.3) + 0.0006 * noise.noise(Vector((lx * 3.5, ly * 3.5, 1.7)))

            # 布包邊區（外緣 3.2 cm 略厚 1.4 mm）
            dx_edge = (ml / 2.0) - abs(lx)
            dy_edge = (mw / 2.0) - abs(ly)
            is_bind = 1.0 if (dx_edge < 0.030 or dy_edge < 0.030) else 0.0
            b_thick = thick + (0.0016 if is_bind > 0.5 else 0.0)

            zb = z_base + center_sag + soft_lift + ripple
            zt = zb + b_thick
            vt = bm.verts.new((lx, ly, zt))
            vb = bm.verts.new((lx, ly, zb))
            top_g[i][j] = vt
            bot_g[i][j] = vb
            v_bind[vt] = is_bind
            v_bind[vb] = is_bind

    # 頂面、底面與四側封邊（寫入精確規則 0..1 GrainUV 讓編織紋路嚴格對齊席面！）
    def add_quad(v0, v1, v2, v3, uv0, uv1, uv2, uv3):
        f = bm.faces.new((v0, v1, v2, v3))
        for lp, uv in zip(f.loops, (uv0, uv1, uv2, uv3)):
            lp[uv_l].uv = uv

    for i in range(nx):
        u0, u1 = i / nx, (i + 1) / nx
        for j in range(ny):
            v0, v1 = j / ny, (j + 1) / ny
            add_quad(top_g[i][j], top_g[i + 1][j], top_g[i + 1][j + 1], top_g[i][j + 1],
                     (u0, v0), (u1, v0), (u1, v1), (u0, v1))
            add_quad(bot_g[i][j], bot_g[i][j + 1], bot_g[i + 1][j + 1], bot_g[i + 1][j],
                     (u0, v0), (u0, v1), (u1, v1), (u1, v0))
    for i in range(nx):
        u0, u1 = i / nx, (i + 1) / nx
        add_quad(bot_g[i][0], bot_g[i + 1][0], top_g[i + 1][0], top_g[i][0], (u0, 0), (u1, 0), (u1, 0.02), (u0, 0.02))
        add_quad(bot_g[i + 1][ny], bot_g[i][ny], top_g[i][ny], top_g[i + 1][ny], (u1, 1), (u0, 1), (u0, 0.98), (u1, 0.98))
    for j in range(ny):
        v0, v1 = j / ny, (j + 1) / ny
        add_quad(bot_g[0][j + 1], bot_g[0][j], top_g[0][j], top_g[0][j + 1], (0, v1), (0, v0), (0.02, v0), (0.02, v1))
        add_quad(bot_g[nx][j], bot_g[nx][j + 1], top_g[nx][j + 1], top_g[nx][j], (1, v0), (1, v1), (0.98, v1), (0.98, v0))

    bm.verts.ensure_lookup_table()
    bind_vals = [v_bind[v] for v in bm.verts]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('QN02e_StrawMat_Mesh')
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat_straw)
    set_point_attr(me, 'tv', [0.5] * len(me.vertices))
    set_point_attr(me, 'wear', bind_vals)

    o = bpy.data.objects.new('草蓆', me)
    scene.collection.objects.link(o)
    o.parent = parent
    return o


def build_low_side_table(parent):
    """老舊實木矮几（0.46 × 0.44 × 0.45 m，對齊 sickbed-3view-01.png）：
    兩塊厚實拼板桌面（帶磨圓邊與置盆微磨痕）、四支略內收方腿、上圍板＋雙層四面腳棖。"""
    tw, td, th = 0.46, 0.44, 0.450
    top_t = 0.030
    leg_w = 0.042
    # 1. 兩拼實木桌面（z=0.420..0.450，中間留 1.6 mm 自然微縫，微凸出於腿外 2.2 cm）
    pw = (td - 0.002) / 2.0
    for k, sy in enumerate((-1, 1)):
        hewn_timber(parent, f'矮几桌面_{k + 1}', (0.0, sy * (pw / 2.0 + 0.001), th - top_t / 2.0),
                    (tw, pw, top_t), mat_table_top, grain_axis='X',
                    bevel=0.005, wobble=0.0006, seed=110 + k, tv=0.44 + 0.14 * k,
                    wear_fn=lambda co: 0.72 if co.z > 0.005 else 0.12)

    # 2. 四支方腿（z=0.000..0.424，頂端嵌入桌面底 4 mm，底平齊 z=0.000）
    lx = tw / 2.0 - 0.044
    ly = td / 2.0 - 0.044
    leg_h = th - top_t + 0.004
    for idx, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        hewn_timber(parent, f'矮几腿_{idx + 1}', (sx * lx, sy * ly, leg_h / 2.0),
                    (leg_w, leg_w, leg_h), mat_bed_frame, grain_axis='Z',
                    bevel=0.0035, wobble=0.0006, seed=120 + idx, tv=0.40 + 0.04 * idx, ground_flat=True)

    # 3. 上圍裙枋＋中下兩層四面腳棖（對齊 sickbed-3view-01.png；深度略小於腿寬確保絕不共面重疊）
    span_x = 2 * lx - leg_w + 0.012
    span_y = 2 * ly - leg_w + 0.012
    for z_tier, h_tier, d_tier, label in (
        (0.392, 0.048, 0.026, '上圍枋'),
        (0.250, 0.026, 0.022, '中棖'),
        (0.118, 0.026, 0.022, '下棖'),
    ):
        for sy_i, sy in enumerate((-1, 1)):
            hewn_timber(parent, f'矮几{label}_X{sy_i + 1}', (0.0, sy * ly, z_tier),
                        (span_x, d_tier, h_tier), mat_bed_frame, grain_axis='X',
                        bevel=0.0025, wobble=0.0004, seed=130 + sy_i + int(z_tier * 100), tv=0.45)
        for sx_i, sx in enumerate((-1, 1)):
            hewn_timber(parent, f'矮几{label}_Y{sx_i + 1}', (sx * lx, 0.0, z_tier - 0.004),
                        (d_tier, span_y, h_tier), mat_bed_frame, grain_axis='Y',
                        bevel=0.0025, wobble=0.0004, seed=140 + sx_i + int(z_tier * 100), tv=0.43)


def build_detail_water_basin_and_cloth(parent):
    """粗陶厚胎熱水盆（含清澈平靜溫熱水面）＋素色摺疊舊麻巾（Detail_* 子物件，坐於矮几 z=0.450）。"""
    # 1. 粗陶老水盆（Ø 30 cm，高 10.6 cm，底做 2 mm 圈足凹底杜絕與桌面共面重疊）
    bx, by = -0.025, 0.015
    basin_prof = [
        (0.088, 0.0025),  # 凹底中心略抬 2.5 mm
        (0.102, 0.0020),
        (0.108, 0.0000),  # 圈足著地緣
        (0.118, 0.0000),
        (0.126, 0.012),
        (0.136, 0.044),
        (0.142, 0.048),   # 腹中一道古樸凸箍線（呼應 sickbed-3view-01.png）
        (0.142, 0.056),
        (0.139, 0.060),
        (0.148, 0.092),
        (0.151, 0.101),   # 厚重微外翻口緣
        (0.144, 0.106),
        (0.134, 0.104),
        (0.129, 0.095),   # 溫潤青灰釉內壁
        (0.116, 0.052),
        (0.094, 0.022),
        (0.055, 0.014),
        (0.002, 0.013),
    ]
    bm_b = make_lathe_bmesh(basin_prof, sides=48, wobble_amp=0.0009, wobble_freq=18.0, seed=161)
    for v in bm_b.verts:
        r = sqrt(v.co.x ** 2 + v.co.y ** 2)
        if v.co.z < 0.0018 and 0.104 <= r <= 0.122:
            v.co.z = 0.0

    def basin_wear(co):
        r = sqrt(co.x ** 2 + co.y ** 2)
        # 內壁與口緣上青灰釉 (1.0)，外壁粗陶深褐 (0.0)
        if co.z > 0.098:
            return 0.85
        if co.z > 0.012 and r < (0.092 + (co.z / 0.105) * 0.040):
            return 1.0
        return 0.0

    finalize_bmesh(bm_b, 'Detail_WaterBasin', parent, mat_basin, grain_axis='Z',
                   tv_val=0.5, wear_fn=basin_wear, smooth=True, seed=161, loc=(bx, by, 0.0))

    # 2. 盆內清澈溫熱水面（圓盤略微細分，位於 z=0.078 m，半徑 0.126 m 緊密嵌合盆內壁絕不浮空）
    bm_w = bmesh.new()
    n_rad, n_ang = 8, 40
    r_max = 0.126
    z_w = 0.078
    c_top = bm_w.verts.new((0.0, 0.0, z_w))
    c_bot = bm_w.verts.new((0.0, 0.0, z_w - 0.004))
    rings_t, rings_b = [], []
    for k in range(1, n_rad + 1):
        rk = r_max * (k / n_rad)
        rt, rb = [], []
        for i in range(n_ang):
            a = i * tau / n_ang
            dz_rip = 0.0004 * sin(rk * 85.0) * cos(a * 2.0)
            rt.append(bm_w.verts.new((rk * cos(a), rk * sin(a), z_w + dz_rip)))
            rb.append(bm_w.verts.new((rk * cos(a), rk * sin(a), z_w - 0.004)))
        rings_t.append(rt)
        rings_b.append(rb)
    for i in range(n_ang):
        i2 = (i + 1) % n_ang
        bm_w.faces.new((c_top, rings_t[0][i], rings_t[0][i2]))
        bm_w.faces.new((c_bot, rings_b[0][i2], rings_b[0][i]))
    for k in range(n_rad - 1):
        for i in range(n_ang):
            i2 = (i + 1) % n_ang
            bm_w.faces.new((rings_t[k][i], rings_t[k + 1][i], rings_t[k + 1][i2], rings_t[k][i2]))
            bm_w.faces.new((rings_b[k][i2], rings_b[k + 1][i2], rings_b[k + 1][i], rings_b[k][i]))
    for i in range(n_ang):
        i2 = (i + 1) % n_ang
        bm_w.faces.new((rings_t[-1][i], rings_b[-1][i], rings_b[-1][i2], rings_t[-1][i2]))

    finalize_bmesh(bm_w, 'Detail_WaterSurface', parent, mat_water, grain_axis='X',
                   tv_val=0.5, wear_fn=0.0, smooth=True, seed=165, loc=(bx, by, 0.0))

    # 3. 摺疊整齊的素色舊棉麻布巾（置於矮几前角，微拱底面坐於 z=0.000 零共面重疊）
    cw, cd, ch = 0.155, 0.105, 0.018
    bm_c = bmesh.new()
    nx_c, ny_c = 12, 8
    tg = [[None] * (ny_c + 1) for _ in range(nx_c + 1)]
    bg = [[None] * (ny_c + 1) for _ in range(nx_c + 1)]
    for i in range(nx_c + 1):
        u = i / nx_c - 0.5
        for j in range(ny_c + 1):
            v = j / ny_c - 0.5
            # 摺布微圓枕形隆起＋布摺細微起伏；底心略凹 1.5 mm 防共面重疊，外緣穩貼 z=0.000
            edge_k = max(0.0, 1.0 - (u * u * 3.4 + v * v * 3.4))
            zb = 0.0016 * edge_k
            zt = ch * (0.55 + 0.45 * math.sqrt(max(0.0, 1.0 - min(0.95, u * u * 2.8 + v * v * 2.8))))
            zt += 0.0012 * sin(u * 9.0 + v * 4.0)
            tg[i][j] = bm_c.verts.new((u * cw, v * cd, zt))
            bg[i][j] = bm_c.verts.new((u * cw, v * cd, zb))
    for i in range(nx_c):
        for j in range(ny_c):
            bm_c.faces.new((tg[i][j], tg[i + 1][j], tg[i + 1][j + 1], tg[i][j + 1]))
            bm_c.faces.new((bg[i][j], bg[i][j + 1], bg[i + 1][j + 1], bg[i + 1][j]))
    for i in range(nx_c):
        bm_c.faces.new((bg[i][0], bg[i + 1][0], tg[i + 1][0], tg[i][0]))
        bm_c.faces.new((bg[i + 1][ny_c], bg[i][ny_c], tg[i][ny_c], tg[i + 1][ny_c]))
    for j in range(ny_c):
        bm_c.faces.new((bg[0][j + 1], bg[0][j], tg[0][j], tg[0][j + 1]))
        bm_c.faces.new((bg[nx_c][j], bg[nx_c][j + 1], tg[nx_c][j + 1], tg[nx_c][j]))

    finalize_bmesh(bm_c, 'Detail_Washcloth', parent, mat_cloth, grain_axis='X',
                   tv_val=0.5, wear_fn=0.0, smooth=True, seed=171,
                   loc=(0.115, -0.145, 0.0), rot=(0.0, 0.0, 0.24))


# 組裝 QN02e
build_wooden_bed(root_bed)
build_woven_straw_mat(root_mat)
build_low_side_table(root_table)
build_detail_water_basin_and_cloth(root_detail)

bpy.context.view_layer.update()
all_meshes = [o for o in scene.objects if o.type == 'MESH']
pts = [o.matrix_world @ Vector(c) for o in all_meshes for c in o.bound_box]
bmin = [round(min(p[i] for p in pts), 4) for i in range(3)]
bmax = [round(max(p[i] for p in pts), 4) for i in range(3)]
dims = [round(bmax[i] - bmin[i], 4) for i in range(3)]

bed_pts = [o.matrix_world @ Vector(c) for o in root_bed.children if o.type == 'MESH' for c in o.bound_box]
bed_dims = [round(max(p[i] for p in bed_pts) - min(p[i] for p in bed_pts), 4) for i in range(3)]
print('CHECK QN02e:', json.dumps(dict(total_dims=dims, min=bmin, max=bmax, bed_dims=bed_dims), ensure_ascii=False))

scene.render.engine = 'CYCLES'
qn_gpu.use_gpu(scene)
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / 'QN02e_Sickbed.blend'))
print('SAVED SOURCE BLEND:', BLEND_DIR / 'QN02e_Sickbed.blend')
