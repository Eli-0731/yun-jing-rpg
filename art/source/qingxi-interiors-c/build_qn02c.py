"""QN02c 藥鋪櫃檯（直段 2.4×0.6×1.0 m + 轉角段 1.2×0.6×1.0 m + 檯面小物）。
Blender 4.5 LTS 正式生產腳本：支援程序材質預覽、UV 展開、2048/1024 PBR 烘焙、
LOD0/1/2、碰撞體與 .blend/.fbx/.glb 匯出。

用法：
  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn02c.py -- [--bake] [--export] [--round v1]
"""
from pathlib import Path
from math import cos, sin, tau, pi, radians, sqrt, exp
import math
import sys
import os
import json
import random
import shutil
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
PREVIEW_DIR = ROOT / 'art/previews/qingxi-interiors-c/QN02c'
TEX_DIR = ROOT.parent / 'tooling/bake-cache/qingxi-interiors-c/QN02c'   # bake intermediates, outside the repo
WOOD060_DIR = Path(__import__('os').environ.get('YC_PHOTO_TEX') or ROOT.parent / 'tooling' / 'textures') / 'Wood060'   # ambientCG CC0, kept outside the repo
EXPORT_DIR = ROOT / 'art/exports/qingxi-interiors-c/QN02c'

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
DO_BAKE = '--bake' in ARGS
DO_EXPORT = '--export' in ARGS
ROUND_TAG = 'v1'
if '--round' in ARGS:
    idx = ARGS.index('--round')
    if idx + 1 < len(ARGS):
        ROUND_TAG = ARGS[idx + 1]

BLEND_DIR.mkdir(parents=True, exist_ok=True)
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
TEX_DIR.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'


# ============================================================
# 1. 通用節點與材質工具（對齊 material-kit/ct_mats.py + Wood060）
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


def _bump(N, L, h, strength=0.45, dist=0.006, normal=None):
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


def make_wood_material(name, is_countertop=False, stain=qn_oldwood.COUNTER_FRAME):
    """Wood060 掃描順向木紋 + 三尺度老化 + 稜角磨淺 + 檯面溫潤包漿/底部積塵。
    使用物件上的 'GrainUV' UV 層驅動方向性木紋，烘焙時自動輸出到 'BakeUV'。"""
    m = bpy.data.materials.new(name)
    N, L, B = _nodes(m)

    # GrainUV 座標（每塊板材已按長邊方向展開並隨機位移）
    uv_node = N.new('ShaderNodeUVMap')
    uv_node.uv_map = 'GrainUV'
    uv_vec = uv_node.outputs['UV']

    # Wood060 三張掃描貼圖
    t_col = N.new('ShaderNodeTexImage')
    t_col.image = _load_wood060('Color')
    L.new(uv_vec, t_col.inputs['Vector'])

    t_rgh = N.new('ShaderNodeTexImage')
    t_rgh.image = _load_wood060('Roughness')
    L.new(uv_vec, t_rgh.inputs['Vector'])

    t_nrm = N.new('ShaderNodeTexImage')
    t_nrm.image = _load_wood060('NormalGL')
    L.new(uv_vec, t_nrm.inputs['Vector'])

    # 每塊木板個體深淺 (tv 頂點屬性: 0..1)
    attr_tv = N.new('ShaderNodeAttribute')
    attr_tv.attribute_name = 'tv'
    tv_tint = _ramp(N, L, attr_tv.outputs['Fac'], [
        (0.0, (0.78, 0.80, 0.84)),
        (0.5, (1.00, 1.00, 1.00)),
        (1.0, (1.22, 1.12, 1.00)),
    ])

    # 順向程序細木紋 + 細裂紋（沿 GrainUV.U 方向拉長，補強近距離顆粒與纖維層次）
    fine_grain = _nz(N, L, 1.0, detail=9, rough=0.66, stretch=(2.0, 52.0, 1.0), vec=uv_vec)
    med_mottle = _nz(N, L, 2.2, detail=6, rough=0.60, stretch=(1.2, 4.8, 1.0), vec=uv_vec)
    macro_var = _nz(N, L, 1.35, detail=4, rough=0.55)

    # 基底染色：暖灰褐老藥鋪木（去橘紅，保留溫潤木質層次）
    # r3（#166 審查第 1 點）：照片只取明暗 × 灰褐（stain 現在是線性底色，不再乘橘紅照片）
    c = qn_oldwood.grey_photo(N, L, t_col.outputs['Color'], stain, contrast=1.30 if is_countertop else 1.15)
    c = _mix(N, L, 1.0, c, tv_tint, 'MULTIPLY')

    # 大/中尺度色彩深淺變化（避免遠看變成一片均勻色塊）
    macro_col = _ramp(N, L, macro_var, [
        (0.28, (0.82, 0.78, 0.73)),
        (0.52, (1.00, 1.00, 1.00)),
        (0.76, (1.18, 1.12, 1.04)),
    ])
    c = _mix(N, L, 0.62, c, macro_col, 'MULTIPLY')

    # 細木裂紋與深纖維溝（拉近看也有清晰順向木絲）
    crack_mask = _ramp(N, L, fine_grain, [
        (0.32, (0.32, 0.28, 0.24)),
        (0.41, (0.88, 0.86, 0.83)),
        (0.52, (1.00, 1.00, 1.00)),
        (0.70, (1.10, 1.06, 1.00)),
    ])
    c = _mix(N, L, 0.58, c, crack_mask, 'MULTIPLY')

    # 幾何稜角磨損與縫隙積灰（AO + Pointiness；samples=4 兼顧細節與速度）
    ao = N.new('ShaderNodeAmbientOcclusion')
    ao.samples = 4
    ao.inputs['Distance'].default_value = 0.12
    ao_col = _ramp(N, L, ao.outputs['AO'], [
        (0.15, (0.48, 0.43, 0.37)),
        (0.60, (0.89, 0.87, 0.85)),
        (0.92, (1.00, 1.00, 1.00)),
    ])
    c = _mix(N, L, 0.78, c, ao_col, 'MULTIPLY')

    geo = N.new('ShaderNodeNewGeometry')
    pt = geo.outputs['Pointiness']
    edge_wear = _ramp(N, L, pt, [
        (0.45, (0.72, 0.68, 0.63)),
        (0.50, (1.00, 1.00, 1.00)),
        (0.555, (1.38, 1.28, 1.14)),
    ])
    c = _mix(N, L, 0.80, c, edge_wear, 'MULTIPLY')

    # 頂點磨損屬性 wear（0=一般, 1=高度磨亮/手摸區）
    attr_wear = N.new('ShaderNodeAttribute')
    attr_wear.attribute_name = 'wear'
    wear_fac = attr_wear.outputs['Fac']

    if is_countertop:
        # 檯面中央與圓鼻前緣：手油溫潤包漿、邊緣磨出暖灰褐淺木
        c = _mix(N, L, _mth(N, L, 'MULTIPLY', wear_fac, 0.52), c,
                 _mix(N, L, 1.0, c, (1.16, 1.10, 1.02), 'MULTIPLY'))
        # 檯面局部深色草藥/茶水老漬斑
        stain_patch = _mask(N, L, med_mottle, 0.58, 0.76)
        c = _mix(N, L, _mth(N, L, 'MULTIPLY', stain_patch, 0.30), c, (0.010, 0.0075, 0.0055))
        # r3（審查：檯面要磨亮的中間、變暗的邊）：外包框四邊 8 cm 內積髒變暗，中間一大片磨亮
        edge_d = qn_oldwood.top_edge_mask(N, L, 0.10)
        c = _mix(N, L, _mth(N, L, 'MULTIPLY', edge_d, 0.65), c, _mix(N, L, 1.0, c, (0.55, 0.52, 0.48), 'MULTIPLY'))
        mid = _mth(N, L, 'SUBTRACT', 1.0, qn_oldwood.top_edge_mask(N, L, 0.32))
        c = _mix(N, L, _mth(N, L, 'MULTIPLY', mid, 0.55), c, _mix(N, L, 1.0, c, (1.18, 1.12, 1.04), 'MULTIPLY'))

        # 粗糙度：細砂手磨包漿 (0.40..0.56)，保留溫潤手油微光同時避免背光掠射反白
        r_base = N.new('ShaderNodeMapRange')
        r_base.inputs['To Min'].default_value = 0.56
        r_base.inputs['To Max'].default_value = 0.78
        L.new(t_rgh.outputs['Color'], r_base.inputs['Value'])

        r_burnish = N.new('ShaderNodeMapRange')
        r_burnish.inputs['To Min'].default_value = 0.40
        r_burnish.inputs['To Max'].default_value = 0.56
        L.new(t_rgh.outputs['Color'], r_burnish.inputs['Value'])

        r_out = _mix(N, L, wear_fac, r_base.outputs['Result'], r_burnish.outputs['Result'])
        r_out = _mix(N, L, _mth(N, L, 'SUBTRACT', 1.0, ao.outputs['AO']), r_out, (0.86, 0.86, 0.86))
        r_out = _mix(N, L, _mth(N, L, 'MULTIPLY', mid, 0.6), r_out, (0.50, 0.50, 0.50))   # r3b：0.38 反天光，整片發灰
        r_out = _mix(N, L, _mth(N, L, 'MULTIPLY', edge_d, 0.6), r_out, (0.84, 0.84, 0.84))
        B.inputs['Specular IOR Level'].default_value = 0.18   # r3c：0.30 掠射角反白牆，檯面整片發灰像石頭
    else:
        # 櫃身：靠近地面 z=0..0.34 m 拖地水痕與腳踢發黑（r4b：修掉原本亮灰錯位色塊）
        pos_z = N.new('ShaderNodeSeparateXYZ')
        L.new(geo.outputs['Position'], pos_z.inputs['Vector'])
        floor_dust = _mth(N, L, 'SUBTRACT', 1.0, _mask(N, L, pos_z.outputs['Z'], 0.08, 0.34))
        dust_nz = _mth(N, L, 'MULTIPLY', floor_dust, _mask(N, L, macro_var, 0.30, 0.72))
        c = _mix(N, L, _mth(N, L, 'MULTIPLY', dust_nz, 0.72), c, (0.005, 0.004, 0.003))

        # 層板前緣/手碰處微磨光
        c = _mix(N, L, _mth(N, L, 'MULTIPLY', wear_fac, 0.35), c,
                 _mix(N, L, 1.0, c, (1.20, 1.12, 1.02), 'MULTIPLY'))

        r_base = N.new('ShaderNodeMapRange')
        r_base.inputs['To Min'].default_value = 0.58
        r_base.inputs['To Max'].default_value = 0.85
        L.new(t_rgh.outputs['Color'], r_base.inputs['Value'])
        r_out = _mix(N, L, _mth(N, L, 'MULTIPLY', wear_fac, 0.55), r_base.outputs['Result'], (0.46, 0.46, 0.46))
        r_out = _mix(N, L, _mth(N, L, 'MULTIPLY', dust_nz, 0.45), r_out, (0.90, 0.90, 0.90))
        B.inputs['Specular IOR Level'].default_value = 0.28

    L.new(c, B.inputs['Base Color'])
    L.new(r_out, B.inputs['Roughness'])

    # 疊合 Wood060 掃描法線與順向細纖維凹凸（檯面打磨較平滑、櫃身木紋深邃清晰）
    nm = N.new('ShaderNodeNormalMap')
    nm.uv_map = 'GrainUV'
    nm.inputs['Strength'].default_value = 0.32 if is_countertop else 0.54
    L.new(t_nrm.outputs['Color'], nm.inputs['Color'])
    n_final = _bump(N, L, fine_grain, strength=0.12 if is_countertop else 0.26, dist=0.0025, normal=nm.outputs['Normal'])
    L.new(n_final, B.inputs['Normal'])
    return m


def make_brass_material(name='QN02c_OldBrass'):
    """老藥鋪舊銅：凹處深氧化銅褐、磨光稜線與秤盤呈暖金銅包漿。"""
    m = bpy.data.materials.new(name)
    N, L, B = _nodes(m)
    geo = N.new('ShaderNodeNewGeometry')
    ao = N.new('ShaderNodeAmbientOcclusion')
    ao.samples = 4
    ao.inputs['Distance'].default_value = 0.045

    n1 = _nz(N, L, 28.0, detail=8, rough=0.65)
    n2 = _nz(N, L, 110.0, detail=6, rough=0.7)
    patina_mask = _mask(N, L, _mth(N, L, 'ADD', _mth(N, L, 'MULTIPLY', ao.outputs['AO'], 0.62),
                                   _mth(N, L, 'MULTIPLY', n1, 0.38)), 0.46, 0.74)

    # 氧化深古銅 vs 磨亮暖金銅（加大凹處氧化對比與金屬度變化）
    dark_bronze = (0.068, 0.038, 0.015)
    bright_brass = (0.58, 0.39, 0.135)
    c = _mix(N, L, patina_mask, dark_bronze, bright_brass)
    pt_boost = _ramp(N, L, geo.outputs['Pointiness'], [
        (0.46, (0.48, 0.42, 0.36)),
        (0.50, (1.00, 1.00, 1.00)),
        (0.545, (1.38, 1.26, 1.08)),
    ])
    c = _mix(N, L, 0.85, c, pt_boost, 'MULTIPLY')

    # 微磨砂高光與局部氧化粗糙
    rgh = _mix(N, L, patina_mask, (0.64, 0.64, 0.64), (0.24, 0.24, 0.24))
    rgh = _mix(N, L, 0.25, rgh, _ramp(N, L, n2, [(0.3, (0.20, 0.20, 0.20)), (0.7, (0.48, 0.48, 0.48))]))
    met = _mix(N, L, patina_mask, (0.72, 0.72, 0.72), (0.92, 0.92, 0.92))

    L.new(c, B.inputs['Base Color'])
    L.new(met, B.inputs['Metallic'])
    L.new(rgh, B.inputs['Roughness'])
    L.new(_bump(N, L, n2, strength=0.18, dist=0.0015), B.inputs['Normal'])
    return m


def _grains(N, L, vec, scale, lo, hi):
    vo = N.new('ShaderNodeTexVoronoi')
    vo.inputs['Scale'].default_value = scale
    L.new(vec, vo.inputs['Vector'])
    wn = N.new('ShaderNodeTexWhiteNoise')
    wn.noise_dimensions = '3D'
    L.new(vo.outputs['Position'], wn.inputs['Vector'])
    mr = N.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value = lo
    mr.inputs['To Max'].default_value = hi
    L.new(wn.outputs['Value'], mr.inputs['Value'])
    return mr.outputs['Result']


def make_stone_material(name='QN02c_MortarStone'):
    """對齊 material-kit/stone.jpg 的手鑿花崗石研缽：三尺度扭曲礦物顆粒、鑿痕、內壁淺藥粉包漿。"""
    m = bpy.data.materials.new(name)
    N, L, B = _nodes(m)
    ob = N.new('ShaderNodeTexCoord').outputs['Object']

    wp = N.new('ShaderNodeTexNoise')
    wp.inputs['Scale'].default_value = 75.0
    wp.inputs['Detail'].default_value = 5.0
    L.new(ob, wp.inputs['Vector'])
    vm = N.new('ShaderNodeVectorMath')
    vm.operation = 'MULTIPLY_ADD'
    L.new(wp.outputs['Color'], vm.inputs[0])
    vm.inputs[1].default_value = (0.010, 0.010, 0.010)
    L.new(ob, vm.inputs[2])
    v = vm.outputs['Vector']

    c = _ramp(N, L, _nz(N, L, 12.0, 10, 0.72), [(0.30, (0.095, 0.082, 0.064)), (0.70, (0.23, 0.20, 0.155))])
    c = _mix(N, L, 0.85, c, _ramp(N, L, _nz(N, L, 34.0, 8, 0.72), [
        (0.32, (0.55, 0.52, 0.47)), (0.50, (1.0, 1.0, 1.0)), (0.68, (1.36, 1.31, 1.22))
    ]), 'MULTIPLY')

    # 三層礦物顆粒（小物件用高密度 grain=170）
    g = _mth(N, L, 'ADD',
             _grains(N, L, v, 95.0, -0.22, 0.22),
             _mth(N, L, 'ADD', _grains(N, L, v, 210.0, -0.34, 0.34), _grains(N, L, v, 480.0, -0.24, 0.24)))
    g = _mth(N, L, 'ADD', g, 1.0)
    cb = N.new('ShaderNodeCombineXYZ')
    for q in range(3):
        L.new(g, cb.inputs[q])
    c = _mix(N, L, 1.0, c, cb.outputs['Vector'], 'MULTIPLY')

    # 小坑洞
    pit = _mth(N, L, 'SUBTRACT', 1.0, _mask(N, L, _nz(N, L, 85.0, 6, 0.72), 0.34, 0.43))
    c = _mix(N, L, _mth(N, L, 'MULTIPLY', pit, 0.65), c, (0.035, 0.032, 0.026))

    # 內壁研磨區：wear 頂點屬性控制淺灰黃研磨粉與較光滑粗糙度
    attr_wear = N.new('ShaderNodeAttribute')
    attr_wear.attribute_name = 'wear'
    wf = attr_wear.outputs['Fac']
    c = _mix(N, L, _mth(N, L, 'MULTIPLY', wf, 0.45), c, (0.44, 0.40, 0.33))

    geo = N.new('ShaderNodeNewGeometry')
    c = _mix(N, L, 0.75, c, _ramp(N, L, geo.outputs['Pointiness'], [
        (0.45, (0.60, 0.58, 0.54)), (0.50, (1.0, 1.0, 1.0)), (0.56, (1.28, 1.25, 1.20))
    ]), 'MULTIPLY')

    L.new(c, B.inputs['Base Color'])
    rgh = _mix(N, L, wf, (0.88, 0.88, 0.88), (0.64, 0.64, 0.64))
    L.new(rgh, B.inputs['Roughness'])

    h = _mth(N, L, 'SUBTRACT',
             _mth(N, L, 'ADD', _nz(N, L, 36.0, 10, 0.75), _mth(N, L, 'MULTIPLY', g, 0.15)),
             _mth(N, L, 'MULTIPLY', pit, 0.38))
    L.new(_bump(N, L, h, strength=0.72, dist=0.006), B.inputs['Normal'])
    return m


def make_paper_material(name='QN02c_WrapPaper'):
    """粗手工包藥草紙：暖米黃帶植物纖維點與邊緣泛黃，完全無文字。"""
    m = bpy.data.materials.new(name)
    N, L, B = _nodes(m)
    ao = N.new('ShaderNodeAmbientOcclusion')
    ao.samples = 4
    ao.inputs['Distance'].default_value = 0.025

    n_macro = _nz(N, L, 16.0, detail=5, rough=0.6)
    n_fiber = _nz(N, L, 160.0, detail=8, rough=0.75, stretch=(1.0, 3.8, 1.0))
    n_speck = _nz(N, L, 240.0, detail=4, rough=0.6)

    c = _ramp(N, L, n_macro, [
        (0.28, (0.46, 0.35, 0.21)),
        (0.55, (0.59, 0.47, 0.29)),
        (0.78, (0.67, 0.55, 0.36)),
    ])
    # 細纖維斑與深草渣小點
    c = _mix(N, L, _mask(N, L, n_speck, 0.67, 0.74), c, (0.24, 0.16, 0.09))
    # 層疊側面與紙縫陰影（按 wear 屬性標記紙疊側邊與折角）
    attr_wear = N.new('ShaderNodeAttribute')
    attr_wear.attribute_name = 'wear'
    side_dark = _mix(N, L, _mth(N, L, 'MULTIPLY', attr_wear.outputs['Fac'], 0.42), c, (0.28, 0.20, 0.11))
    c = _mix(N, L, 0.85, side_dark, _ramp(N, L, ao.outputs['AO'], [
        (0.20, (0.42, 0.36, 0.28)), (0.75, (1.0, 1.0, 1.0))
    ]), 'MULTIPLY')

    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.91
    B.inputs['Specular IOR Level'].default_value = 0.18
    L.new(_bump(N, L, n_fiber, strength=0.22, dist=0.0012), B.inputs['Normal'])
    return m


# 建立材質庫（暖栗褐老藥鋪實木，對齊 pharmacy-01.png & three-view-04.png）
mat_top = make_wood_material('M_QN02c_CounterTop', is_countertop=True, stain=qn_oldwood.COUNTER_TOP)
mat_wood_frame = make_wood_material('M_QN02c_WoodFrame', is_countertop=False, stain=qn_oldwood.COUNTER_FRAME)
mat_wood_panel = make_wood_material('M_QN02c_WoodPanel', is_countertop=False, stain=qn_oldwood.COUNTER_PANEL)
mat_brass = make_brass_material('M_QN02c_OldBrass')
mat_stone = make_stone_material('M_QN02c_MortarStone')
mat_paper = make_paper_material('M_QN02c_WrapPaper')


# ============================================================
# 2. 幾何輔助工具（含方向性 GrainUV、tv/wear 屬性、手削非均勻微變）
# ============================================================
def make_empty(name, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    scene.collection.objects.link(o)
    o.empty_display_size = 0.12
    o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    return o


def set_point_attr(mesh, attr_name, values):
    a = mesh.attributes.new(attr_name, 'FLOAT', 'POINT')
    a.data.foreach_set('value', np.array(values, dtype=np.float32))


def assign_grain_uv(mesh, grain_axis='X', tile_m=0.82, seed=0):
    """將 GrainUV 嚴格沿指定木紋軸展開，每塊板材具獨立隨機位移避免貼圖重複。"""
    uv_layer = mesh.uv_layers.get('GrainUV') or mesh.uv_layers.new(name='GrainUV')
    rng = random.Random(seed)
    u0, v0 = rng.uniform(0.0, 1.0), rng.uniform(0.0, 1.0)
    g_idx = 'XYZ'.index(grain_axis)
    for poly in mesh.polygons:
        n = poly.normal
        dom = max(range(3), key=lambda i: abs(n[i]))
        plane = [i for i in range(3) if i != dom]
        if g_idx in plane:
            along = g_idx
            across = next(i for i in plane if i != g_idx)
        else:
            along, across = plane[0], plane[1]
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            uv_layer.data[li].uv = (u0 + co[along] / tile_m, v0 + co[across] / tile_m)


def finalize_bmesh(bm, name, parent, mat, grain_axis='X', tv_val=0.5, wear_fn=None,
                   smooth=False, weighted_normal=False, seed=0, loc=(0, 0, 0), rot=(0, 0, 0)):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    me.materials.append(mat)
    assign_grain_uv(me, grain_axis=grain_axis, seed=seed)
    n_verts = len(me.vertices)
    if isinstance(tv_val, (int, float)):
        tvs = [float(tv_val)] * n_verts
    else:
        tvs = [float(tv_val(v.co)) for v in me.vertices]
    set_point_attr(me, 'tv', tvs)
    if wear_fn is None:
        wears = [0.0] * n_verts
    elif isinstance(wear_fn, (int, float)):
        wears = [float(wear_fn)] * n_verts
    else:
        wears = [float(max(0.0, min(1.0, wear_fn(v.co)))) for v in me.vertices]
    set_point_attr(me, 'wear', wears)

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
                wobble=0.0009, segs=6, seed=1, tv=0.5, wear_fn=None, clamp_bounds=None):
    """建立手削感實木方料：帶細分、非均勻手磨微倒角與極細微手刨起伏，避免塑膠均勻 CG 倒角。"""
    sx, sy, sz = size
    if grain_axis is None:
        grain_axis = 'XYZ'[[sx, sy, sz].index(max(sx, sy, sz))]
    g_idx = 'XYZ'.index(grain_axis)

    bm = bmesh.new()
    # 沿長邊分段，短邊做微導角
    n_along = max(2, min(14, int(size[g_idx] / 0.14)))
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)

    # 先倒角（2 段，後續再對頂點加非均勻手磨微調）
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(size) * 0.28),
                        segments=2, affect='EDGES', clamp_overlap=True)

    # 沿長邊加切割使手刨起伏自然
    long_edges = []
    for e in bm.edges:
        d = e.verts[1].co - e.verts[0].co
        if d.length > 0.08 and abs(d[g_idx]) / d.length > 0.85:
            long_edges.append(e)
    if long_edges and n_along > 1:
        bmesh.ops.subdivide_edges(bm, edges=long_edges, cuts=n_along - 1, use_grid_fill=False)

    sd = Vector((seed * 7.13, seed * 3.71, seed * 5.29))
    hx, hy, hz = sx / 2.0, sy / 2.0, sz / 2.0
    for v in bm.verts:
        p = v.co
        # 越靠近稜線手磨起伏略明顯，但嚴格不超出原外框包絡（保留精確對齊）
        near_edge = sum(1 for q, h in enumerate((hx, hy, hz)) if abs(abs(p[q]) - h) < bevel * 1.6)
        amp = wobble * (1.45 if near_edge >= 2 else 0.65)
        nval = noise.noise(p * 6.5 + sd)
        # 往內輕微削磨，確保絕不撐大整體邊界；底面貼地腳（z 接近 0）保持平齊 z=0
        for q, h in enumerate((hx, hy, hz)):
            if q == 2 and center[2] - hz <= 0.002 and p[2] < -hz + 0.003:
                p[2] = -hz
                continue
            if abs(p[q]) > h - bevel * 2.0 and h > 0.008:
                sign = 1.0 if p[q] >= 0 else -1.0
                delta = -abs(nval) * amp
                p[q] = sign * max(0.0, abs(p[q]) + delta)
        if clamp_bounds is not None:
            for q in range(3):
                if clamp_bounds[q] is None:
                    continue
                lo, hi = clamp_bounds[q]
                if lo is not None:
                    p[q] = max(p[q], lo - center[q])
                if hi is not None:
                    p[q] = min(p[q], hi - center[q])

    return finalize_bmesh(bm, name, parent, mat, grain_axis=grain_axis, tv_val=tv,
                          wear_fn=wear_fn, smooth=True, weighted_normal=True, seed=seed, loc=center)


# ============================================================
# 3. 藥鋪櫃檯主體建構（直段 + 轉角段）
# ============================================================
def build_bullnose_countertop(parent, name, length, is_return=False, seed=10):
    """三面圓鼻（直段：前/-X/+X；轉角段：前/+X端，-X為平直拼接端）+ 三條實木拼板縫。
    精確包絡：
      直段：X ∈ [-length/2, +length/2], Y ∈ [-0.30, +0.30], Z ∈ [0.936, 1.000]
      轉角段（旋轉前局部）：X ∈ [-length/2, +length/2], Y ∈ [-0.30, +0.30], Z ∈ [0.936, 1.000]
      (轉角段旋轉 +90° 後局部 -X 落在 Y=0.30，與直段 Y=0.30 零間隙齊平且無共面 Z-fighting)
    """
    half_l = length / 2.0
    z_top = 1.000
    z_bot = 0.936
    thickness = z_top - z_bot  # 0.064 m
    bull_r = 0.022  # 圓鼻半徑 2.2 cm

    # 在 XY 平面建立高密度均勻規則網格，透過平滑圓鼻包絡產生無縫轉角圓鼻
    # 注意：拼接面（直段 Y=+0.30，轉角段局部 X=-half_l）保持垂直平直，
    # 並在內縮區加 0.8 mm 暗槽避免與相鄰段產生共面重疊，同時上緣邊界精確落在 0.30000。
    nx = max(24, int(length / 0.04))
    ny = 16

    # 非均勻取樣：在圓鼻區加密，中央區適中
    def sample_axis(lo, hi, bull_lo, bull_hi, n_mid):
        pts = []
        if bull_lo:
            pts += [lo, lo + 0.004, lo + 0.011, lo + 0.022, lo + 0.036]
            mid_lo = lo + 0.055
        else:
            pts += [lo, lo + 0.004]
            mid_lo = lo + 0.020
        if bull_hi:
            mid_hi = hi - 0.055
            hi_pts = [hi - 0.036, hi - 0.022, hi - 0.011, hi - 0.004, hi]
        else:
            mid_hi = hi - 0.020
            hi_pts = [hi - 0.004, hi]
        for k in range(n_mid + 1):
            pts.append(mid_lo + (mid_hi - mid_lo) * (k / n_mid))
        pts += hi_pts
        # 去重並排序
        out = []
        for v in sorted(pts):
            if not out or v - out[-1] > 1e-5:
                out.append(v)
        return out

    # 直段：-X 圓鼻, +X 圓鼻（與轉角段外緣圓鼻完美對齊！）, -Y 圓鼻, +Y 平直
    # 轉角段（局部）：-X 平直拼接面（旋後 Y=+0.30）, +X 圓鼻外端（旋後 Y=+1.50）, -Y 圓鼻外側（旋後 X=+1.20）, +Y 平直內側（旋後 X=+0.60）
    bull_x_lo = not is_return
    bull_x_hi = True
    bull_y_lo = True
    bull_y_hi = False

    xs = sample_axis(-half_l, half_l, bull_x_lo, bull_x_hi, nx)
    ys = sample_axis(-0.30, 0.30, bull_y_lo, bull_y_hi, ny)

    # 圓鼻高度曲線：輸入距圓鼻外緣距離 d >= 0，回傳 (dz_top_drop, dz_bot_lift)
    def bullnose_profile(d):
        if d >= bull_r:
            return 0.0, 0.0
        # 頂面 1/4 圓滾邊 (R = 0.022 m)，底面柔和斜收口 (0.012 m)
        t = max(0.0, min(1.0, (bull_r - d) / bull_r))
        # 上圓弧：d=0 時落到 z_top - 0.024，d=bull_r 時為 0
        top_drop = 0.024 * (1.0 - sqrt(max(0.0, 1.0 - t * t)))
        # 下倒角收口：d=0 時上提 0.014，d=bull_r 時為 0
        bot_lift = 0.014 * (t ** 1.45)
        return top_drop, bot_lift

    sd = Vector((seed * 4.3, seed * 2.1, 0.7))

    def eval_top_bot(x, y):
        # 計算至各圓鼻外緣的圓角平滑距離
        dx_lo = (x - (-half_l)) if bull_x_lo else 1.0
        dx_hi = (half_l - x) if bull_x_hi else 1.0
        dy_lo = (y - (-0.30)) if bull_y_lo else 1.0
        dy_hi = (0.30 - y) if bull_y_hi else 1.0

        # 雙圓鼻交角用圓角距離（避免直角硬折）
        px = max(0.0, bull_r - min(dx_lo, dx_hi))
        py = max(0.0, bull_r - min(dy_lo, dy_hi))
        if px > 0.0 and py > 0.0:
            d_eff = max(0.0, bull_r - sqrt(px * px + py * py))
        else:
            d_eff = min(dx_lo, dx_hi, dy_lo, dy_hi)

        td, bl = bullnose_profile(d_eff)

        # 三塊寬實木拼板細 V 縫（沿長邊方向：Y = -0.10 與 Y = +0.10）
        plank_seam = 0.0
        for sy_seam in (-0.095, 0.105):
            ds = abs(y - sy_seam)
            if ds < 0.0045 and d_eff > 0.008:
                plank_seam = max(plank_seam, 0.0012 * (1.0 - ds / 0.0045))

        # 手刨微起伏（嚴格限制只在圓鼻前緣與非置物區，置物區保持 z=1.000 確保小物貼合 0 mm）
        wob = 0.0
        if y < -0.20 or abs(x) > half_l - 0.08:
            wob = 0.0007 * abs(noise.noise(Vector((x * 4.2, y * 4.2, 0.0)) + sd))

        zt = z_top - td - plank_seam - wob
        zb = z_bot + bl
        return zt, zb

    bm = bmesh.new()
    nx_n, ny_n = len(xs), len(ys)

    # 建立上下兩張網格 + 外圈側壁（中腰環讓圓鼻外側面飽滿圓潤）
    top_grid = [[None] * ny_n for _ in range(nx_n)]
    bot_grid = [[None] * ny_n for _ in range(nx_n)]
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            zt, zb = eval_top_bot(x, y)
            top_grid[i][j] = bm.verts.new((x, y, zt))
            bot_grid[i][j] = bm.verts.new((x, y, zb))

    # 頂面與底面
    for i in range(nx_n - 1):
        for j in range(ny_n - 1):
            bm.faces.new((top_grid[i][j], top_grid[i + 1][j], top_grid[i + 1][j + 1], top_grid[i][j + 1]))
            bm.faces.new((bot_grid[i][j], bot_grid[i][j + 1], bot_grid[i + 1][j + 1], bot_grid[i + 1][j]))

    # 建立外圈路徑（逆時針）並在外側圓鼻面插一層外鼓中環
    perimeter = []
    for i in range(nx_n):
        perimeter.append((i, 0))           # -Y 邊（圓鼻）
    for j in range(1, ny_n):
        perimeter.append((nx_n - 1, j))    # +X 邊（圓鼻）
    for i in range(nx_n - 2, -1, -1):
        perimeter.append((i, ny_n - 1))    # +Y 邊（平直）
    for j in range(ny_n - 2, 0, -1):
        perimeter.append((0, j))           # -X 邊（直段圓鼻 / 轉角段平直拼接）

    mid_ring = []
    for i, j in perimeter:
        vt = top_grid[i][j].co
        vb = bot_grid[i][j].co
        x, y = vt.x, vt.y
        # 轉角段平直拼接端 (x == -half_l) 中腰內縮 2.2 mm 形成暗槽，
        # 既保持上緣精確落在 -half_l（join_gap_m == 0），又徹底杜絕與直段背面的共面 Z-fighting！
        if is_return and i == 0 and 0 < j < ny_n - 1:
            xm = x + 0.0022
            ym = y
            zm = 0.5 * (vt.z + vb.z)
        else:
            xm, ym = x, y
            zm = vb.z + 0.55 * (vt.z - vb.z)
        mid_ring.append(bm.verts.new((xm, ym, zm)))

    n_per = len(perimeter)
    for k in range(n_per):
        k2 = (k + 1) % n_per
        i1, j1 = perimeter[k]
        i2, j2 = perimeter[k2]
        vt1, vt2 = top_grid[i1][j1], top_grid[i2][j2]
        vb1, vb2 = bot_grid[i1][j1], bot_grid[i2][j2]
        vm1, vm2 = mid_ring[k], mid_ring[k2]
        bm.faces.new((vt1, vm1, vm2, vt2))
        bm.faces.new((vm1, vb1, vb2, vm2))

    # 拼板色差 tv（依 Y 區分 3 塊寬板）
    def plank_tv(co):
        if co.y < -0.095:
            return 0.34 if not is_return else 0.42
        elif co.y < 0.105:
            return 0.62 if not is_return else 0.56
        else:
            return 0.45 if not is_return else 0.38

    # 手油包漿磨亮權重 wear：前緣圓鼻與工作檯面中央最亮，角落與下緣較乾
    def top_wear(co):
        if co.z < 0.945:
            return 0.08
        # 圓鼻前緣磨得最亮
        front_polish = max(0.0, min(1.0, (-co.y - 0.12) / 0.18))
        # 中央作業面手油磨亮
        x_norm = abs(co.x) / max(half_l, 0.1)
        center_polish = max(0.0, 1.0 - (x_norm ** 2.2) * 0.65) * max(0.0, 1.0 - abs(co.y + 0.02) / 0.36)
        return max(front_polish * 0.95, center_polish * 0.85)

    return finalize_bmesh(bm, name, parent, mat_top, grain_axis='X',
                          tv_val=plank_tv, wear_fn=top_wear, smooth=True, seed=seed)


def build_framed_plank_panel(parent, prefix, center_x, y_front, z_lo, z_hi, width,
                             n_planks=5, axis='X', seed=100, recess_dir=1.0,
                             mat_frame=mat_wood_frame, mat_p=mat_wood_panel):
    """建立一體 45° 斜接內線腳框 + 一體企口 V 縫豎向拼板（零共面重疊、零漏光、更俐落精緻）。
    axis='X' 表示嵌板平行 XZ 平面（客側正面）；axis='Y' 表示平行 YZ 平面（端面）。"""
    objs = []
    h = z_hi - z_lo
    zc = 0.5 * (z_lo + z_hi)
    rng = random.Random(seed)

    # 1. 一體 45° 斜接階梯內線腳框（單一閉合流形框，轉角 45° 榫接，零共面重疊）
    m_w = 0.020   # 線腳正面寬 2.0 cm
    m_d = 0.020   # 線腳前後厚 2.0 cm
    hw = width / 2.0
    hh = h / 2.0
    iw = hw - m_w
    ih = hh - m_w
    # 內斜角收邊（正面朝外內傾 4 mm 形成經典線腳陰影線）
    bm_m = bmesh.new()
    # 4 個外角與 4 個內角（局部：u 沿寬, v 沿深 recess_dir, w 沿高）
    d0 = 0.002                  # 外正面（退於主框架正面 2 mm 以上，絕不共面）
    d1 = 0.006                  # 內斜角面
    d2 = m_d                    # 背面嵌入拼板處
    outer_f = [bm_m.verts.new((u, d0, w)) for u, w in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]
    inner_f = [bm_m.verts.new((u, d1, w)) for u, w in ((-iw, -ih), (iw, -ih), (iw, ih), (-iw, ih))]
    inner_b = [bm_m.verts.new((u, d2, w)) for u, w in ((-iw, -ih), (iw, -ih), (iw, ih), (-iw, ih))]
    outer_b = [bm_m.verts.new((u, d2, w)) for u, w in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]
    for i in range(4):
        i2 = (i + 1) % 4
        bm_m.faces.new((outer_f[i], outer_f[i2], inner_f[i2], inner_f[i]))  # 正面斜線腳
        bm_m.faces.new((inner_f[i], inner_f[i2], inner_b[i2], inner_b[i]))  # 內側切邊
        bm_m.faces.new((inner_b[i], inner_b[i2], outer_b[i2], outer_b[i]))  # 背面
        bm_m.faces.new((outer_b[i], outer_b[i2], outer_f[i2], outer_f[i]))  # 外周
    # 轉到世界對應方向
    if axis == 'X':
        mat_xform = Matrix.Translation((center_x, y_front, zc)) @ Matrix.Diagonal((1.0, recess_dir, 1.0, 1.0))
        bmesh.ops.transform(bm_m, matrix=mat_xform, verts=bm_m.verts)
        g_m = 'X'
    else:
        # 端面：局部 u -> Y, 局部 v -> X * recess_dir, 局部 w -> Z
        for v in bm_m.verts:
            u, d_loc, w_loc = v.co.x, v.co.y, v.co.z
            v.co = Vector((center_x + recess_dir * d_loc, y_front + u, zc + w_loc))
        g_m = 'Y'
    objs.append(finalize_bmesh(bm_m, f'{prefix}_斜接線腳', parent, mat_frame, grain_axis=g_m,
                               tv_val=0.45, smooth=False, seed=seed + 11))

    # 2. 一體企口 V 縫豎向拼板（單一閉合流形面板，正面刻真實 V 槽、背面平板無縫，每塊獨立 tv 色差與 UV 位移！）
    inner_w = width - 2 * m_w + 0.024
    inner_h = h - 2 * m_w + 0.024
    p_thick = 0.020
    pw = inner_w / n_planks
    v_depth = 0.0024   # V 槽深 2.4 mm
    v_half = 0.0022    # V 槽半寬 2.2 mm

    # 沿寬度 u 建立剖面節點序列（含每條板間 V 縫與微起伏，每塊板有獨立 tv）
    u_prof = []  # [(u, d_front, tv_val, plank_idx)]
    plank_tvs = [rng.uniform(0.30, 0.74) for _ in range(n_planks)]
    plank_jit = [rng.uniform(-0.0004, 0.0004) for _ in range(n_planks)]
    for k in range(n_planks):
        u0 = -inner_w / 2 + k * pw
        u1 = u0 + pw
        tvk = plank_tvs[k]
        jk = plank_jit[k]
        if k == 0:
            u_prof.append((u0, jk, tvk, k))
        else:
            u_prof.append((u0 + v_half, jk, tvk, k))
        # 板中取一點方便細微手刨變化
        u_prof.append((0.5 * (u0 + u1), jk - 0.0002, tvk, k))
        if k < n_planks - 1:
            u_prof.append((u1 - v_half, jk, tvk, k))
            u_prof.append((u1, v_depth, 0.22, k))  # V 槽底略深色
        else:
            u_prof.append((u1, jk, tvk, k))

    bm_p = bmesh.new()
    nu = len(u_prof)
    nz_p = 4
    f_grid = [[None] * (nz_p + 1) for _ in range(nu)]
    b_grid = [[None] * (nz_p + 1) for _ in range(nu)]
    d_base = 0.018  # 面板正面距基準面退入 1.8 cm（坐於線腳槽內）
    v_tv_map = {}
    for i, (u, df, tvk, pk) in enumerate(u_prof):
        for j in range(nz_p + 1):
            w_loc = -inner_h / 2 + inner_h * (j / nz_p)
            vf = bm_p.verts.new((u, d_base + df, w_loc))
            vb = bm_p.verts.new((u, d_base + p_thick, w_loc))
            f_grid[i][j] = vf
            b_grid[i][j] = vb
            v_tv_map[vf] = tvk
            v_tv_map[vb] = tvk
    for i in range(nu - 1):
        for j in range(nz_p):
            bm_p.faces.new((f_grid[i][j], f_grid[i + 1][j], f_grid[i + 1][j + 1], f_grid[i][j + 1]))
            bm_p.faces.new((b_grid[i][j], b_grid[i][j + 1], b_grid[i + 1][j + 1], b_grid[i + 1][j]))
    # 上下左右封邊
    for i in range(nu - 1):
        bm_p.faces.new((b_grid[i][0], b_grid[i + 1][0], f_grid[i + 1][0], f_grid[i][0]))
        bm_p.faces.new((f_grid[i][nz_p], f_grid[i + 1][nz_p], b_grid[i + 1][nz_p], b_grid[i][nz_p]))
    for j in range(nz_p):
        bm_p.faces.new((b_grid[0][j], f_grid[0][j], f_grid[0][j + 1], b_grid[0][j + 1]))
        bm_p.faces.new((f_grid[nu - 1][j], b_grid[nu - 1][j], b_grid[nu - 1][j + 1], f_grid[nu - 1][j + 1]))

    # 記錄每頂點 tv 並轉換至目標方位
    bm_p.verts.ensure_lookup_table()
    tv_list = [v_tv_map[v] for v in bm_p.verts]
    if axis == 'X':
        for v in bm_p.verts:
            u, d_loc, w_loc = v.co.x, v.co.y, v.co.z
            v.co = Vector((center_x + u, y_front + recess_dir * d_loc, zc + w_loc))
    else:
        for v in bm_p.verts:
            u, d_loc, w_loc = v.co.x, v.co.y, v.co.z
            v.co = Vector((center_x + recess_dir * d_loc, y_front + u, zc + w_loc))

    bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)
    me_p = bpy.data.meshes.new(f'{prefix}_企口豎板')
    bm_p.to_mesh(me_p)
    bm_p.free()
    for poly in me_p.polygons:
        poly.use_smooth = False
    me_p.materials.append(mat_p)
    # 嚴格豎向木紋 Z，並依各塊板區段加隨機 UV 位移讓每塊豎板木紋獨一無二！
    uv_l = me_p.uv_layers.new(name='GrainUV')
    plank_uv_off = [(rng.uniform(0.0, 1.0), rng.uniform(0.0, 1.0)) for _ in range(n_planks)]
    for poly in me_p.polygons:
        c_poly = poly.center
        u_rel = (c_poly.x - center_x) if axis == 'X' else (c_poly.y - y_front)
        pk = max(0, min(n_planks - 1, int((u_rel + inner_w / 2) / pw)))
        u0, v0 = plank_uv_off[pk]
        dom = max(range(3), key=lambda q: abs(poly.normal[q]))
        across = 0 if (axis == 'X' and dom != 0) else (1 if dom != 1 else 0)
        for li in poly.loop_indices:
            co = me_p.vertices[me_p.loops[li].vertex_index].co
            uv_l.data[li].uv = (u0 + co.z / 0.82, v0 + co[across] / 0.82)
    set_point_attr(me_p, 'tv', tv_list)
    set_point_attr(me_p, 'wear', [0.0] * len(me_p.vertices))
    o_p = bpy.data.objects.new(f'{prefix}_企口豎板', me_p)
    scene.collection.objects.link(o_p)
    o_p.parent = parent
    objs.append(o_p)
    return objs


def build_counter_segment(parent, length, bays, is_return=False, seed_base=100):
    """建構單一段藥鋪櫃檯（直段 2.4 m / 3 格，或轉角段 1.2 m / 2 格）。
    嚴格遵守：
      - 整體 X ∈ [-length/2, +length/2], Y ∈ [-0.30, +0.30], Z ∈ [0.0, 1.00]
      - 檯面命名 '圓鼻檯面'（供 check_qn02c.py 驗證）
      - 底部四隻角柱與中間直檔短腳皆切齊 z = 0.000
    """
    half_l = length / 2.0
    # 1. 圓鼻實木檯面（精確對齊 z=0.936..1.000）
    build_bullnose_countertop(parent, '圓鼻檯面', length, is_return=is_return, seed=seed_base)

    # 2. 四支粗角柱（直紋 Z，底切齊 z=0.000，頂埋入檯面底 4 mm 至 z=0.940）
    #    直段背右角柱（+X, +Y）與轉角段拼接端角柱（局部 -X）靠攏接縫面，消除 L 角垂直漏縫
    post_w = 0.078
    for sx in (-1, 1):
        # 轉角段拼接端（local -X）緊靠 -half_l + 0.002，其餘外端內縮在圓鼻出簷下 2.1 cm
        if is_return and sx == -1:
            px = -half_l + post_w / 2 + 0.002
        else:
            px = sx * (half_l - 0.060)

        for sy in (-1, 1):
            # 直段後右側柱略向 +Y 靠攏至 y=+0.298 配合轉角段收口，其餘在 ±0.241
            if (not is_return) and sx == 1 and sy == 1:
                py = 0.300 - post_w / 2 - 0.002
            else:
                py = sy * 0.241

            p_name = f'角柱_{"右" if sx > 0 else "左"}{"後" if sy > 0 else "前"}'
            hewn_timber(parent, p_name, (px, py, 0.470), (post_w, post_w, 0.940),
                        mat_wood_frame, grain_axis='Z', bevel=0.0055, wobble=0.0008,
                        seed=seed_base + 10 + sx * 3 + sy, tv=0.42 + 0.06 * sx,
                        clamp_bounds=((-half_l + 0.001, half_l - 0.001), (-0.298, 0.299), (0.0, 0.942)))

    # 端面橫枋與豎向拼板嵌板（兩端）
    for sx in (-1, 1):
        if is_return and sx == -1:
            # 轉角段拼接端緊鄰直段，僅做結構橫撐（不與直段外端共面）
            ex = -half_l + 0.042
            for z_r, h_r in ((0.108, 0.088), (0.880, 0.088)):
                hewn_timber(parent, '接端橫枋', (ex, 0.0, z_r), (0.042, 0.43, h_r),
                            mat_wood_frame, grain_axis='Y', bevel=0.003, wobble=0.0005,
                            seed=seed_base + 28, tv=0.40)
            continue

        ex = sx * (half_l - 0.060)
        # 上下端面橫枋（橫紋 Y）
        hewn_timber(parent, f'端上橫枋_{sx}', (ex, 0.0, 0.882), (0.054, 0.436, 0.088),   # 12-08: 0.066 sat in the post's side faces (z-fighting)
                    mat_wood_frame, grain_axis='Y', bevel=0.004, wobble=0.0006,
                    seed=seed_base + 30 + sx, tv=0.48)
        hewn_timber(parent, f'端下橫枋_{sx}', (ex, 0.0, 0.108), (0.054, 0.436, 0.092),
                    mat_wood_frame, grain_axis='Y', bevel=0.004, wobble=0.0006,
                    seed=seed_base + 32 + sx, tv=0.45)
        # 端面線腳與豎板嵌板（與客側線腳退縮深度一致，且背面留足空間不讓層板穿出）
        build_framed_plank_panel(parent, f'端嵌板_{sx}', ex + sx * 0.024, 0.0, 0.152, 0.840,
                                 0.418, n_planks=4, axis='Y', seed=seed_base + 40 + sx * 7,
                                 recess_dir=-sx)

    # 3. 客側（-Y）上下大橫枋（橫紋 X）+ 榫卯木栓細節
    x_left_in = (-half_l + post_w + 0.002) if is_return else (-half_l + 0.060 + post_w / 2 - 0.004)
    x_right_in = half_l - 0.060 - post_w / 2 + 0.004
    span_w = x_right_in - x_left_in
    span_cx = 0.5 * (x_left_in + x_right_in)

    # 上橫枋（檯面下方）與下橫枋（離地 6.0 cm 露出四腳與中間短腳）；正面較角柱/直檔內退 8.5 mm，呈現真實榫接層次並杜絕倒角共面
    hewn_timber(parent, '前上橫枋', (span_cx, -0.2395, 0.882), (span_w + 0.012, 0.048, 0.092),   # 12-08: 0.064 met the post faces
                mat_wood_frame, grain_axis='X', bevel=0.0045, wobble=0.0007,
                seed=seed_base + 50, tv=0.50,
                wear_fn=lambda co: 0.45 if co.y < -0.02 else 0.1)
    hewn_timber(parent, '前下橫枋', (span_cx, -0.2395, 0.106), (span_w + 0.012, 0.048, 0.092),
                mat_wood_frame, grain_axis='X', bevel=0.0045, wobble=0.0007,
                seed=seed_base + 51, tv=0.44)

    # 店員側上緣背橫枋（強化結構，與後中立柱正面錯開 6 mm 杜絕共面）
    hewn_timber(parent, '後上橫枋', (span_cx, 0.252, 0.896), (span_w + 0.010, 0.034, 0.056),   # 12-08: was y 0.251, 0.050 x 0.068: faces flush with the posts; back face was flush with the back posts
                mat_wood_frame, grain_axis='X', bevel=0.0035, wobble=0.0006,
                seed=seed_base + 52, tv=0.46)

    # 4. 客側分格直檔（含著地短腳！對齊 pharmacy-01.png & three-view-04.png）、豎向拼板嵌板、內部分格板
    #    精確平分「左右角柱內緣之間的淨寬」，各嵌板左右各嵌入立柱/直檔 6 mm，徹底杜絕任何角縫漏光！
    stile_w = 0.058
    clear_bay_w = (span_w - (bays - 1) * stile_w) / bays
    for i in range(bays):
        bx0 = x_left_in + i * (clear_bay_w + stile_w)
        bx = bx0 + 0.5 * clear_bay_w
        # 每格 5 塊豎向實木拼板 + 階梯線腳（寬度 +12 mm 嵌入左右柱槽）
        build_framed_plank_panel(parent, f'客嵌板_{i + 1}', bx, -0.270, 0.150, 0.838,
                                 clear_bay_w + 0.012, n_planks=5 if not is_return else 4,
                                 axis='X', seed=seed_base + 100 + i * 19, recess_dir=1.0)
        if i > 0:
            sx_pos = bx0 - 0.5 * stile_w
            # 客側直檔（直紋 Z，正面與角柱齊平 -0.280，較橫枋凸出 4 mm 零共面重疊，一路貫穿到底 z=0.000！）
            hewn_timber(parent, f'面框直檔_{i}', (sx_pos, -0.245, 0.468), (stile_w, 0.070, 0.936),
                        mat_wood_frame, grain_axis='Z', bevel=0.0042, wobble=0.0006,
                        seed=seed_base + 60 + i, tv=0.47,
                        clamp_bounds=(None, (-0.281, None), (0.0, 0.938)))
            # 店員側對應承重後中柱短腳（對齊 three-view-04.png 背面圖底部兩支中腳！）
            hewn_timber(parent, f'後中立柱_{i}', (sx_pos, 0.244, 0.436), (0.050, 0.056, 0.872),   # 12-08: stops under the back rail (was up to 0.936, its faces ran through the rail's)
                        mat_wood_frame, grain_axis='Z', bevel=0.0038, wobble=0.0006,
                        seed=seed_base + 70 + i, tv=0.45,
                        clamp_bounds=(None, (None, 0.285), (0.0, 0.938)))
            # 內部隔板（直紋 Z，前後嵌入直檔與後中柱內 4 mm 無縫接）
            hewn_timber(parent, f'內部分格_{i}', (sx_pos, 0.002, 0.514), (0.028, 0.452, 0.777),   # 12-08: bottom was flush with the shelf bottom
                        mat_wood_panel, grain_axis='Z', bevel=0.0025, wobble=0.0005,
                        seed=seed_base + 80 + i, tv=0.52)

    # 5. 店員側開放層板（底層 z=0.132, 中層 z=0.502，橫紋 X，嚴格收在端嵌板內側不穿幫！）
    shelf_x_lo = (-half_l + 0.068) if is_return else (-half_l + 0.090)   # 12-08: ends were flush with the end rails (was 0.056 / 0.078)
    shelf_x_hi = half_l - 0.090
    shelf_len = shelf_x_hi - shelf_x_lo
    shelf_cx = 0.5 * (shelf_x_lo + shelf_x_hi)
    for idx_s, z_s in enumerate((0.132, 0.502)):
        hewn_timber(parent, f'內側層板_{idx_s + 1}', (shelf_cx, 0.018, z_s), (shelf_len, 0.442, 0.026),   # 12-08: 0.030 top was flush with the front rail top; front at -0.203 clears 前下橫枋 back (-0.2155)
                    mat_wood_frame, grain_axis='X', bevel=0.0035, wobble=0.0005,
                    seed=seed_base + 90 + idx_s, tv=0.54 - idx_s * 0.05,
                    wear_fn=lambda co: 0.55 if (co.y > 0.14 and co.z > 0.0) else 0.15)
        # 層板下方托條（front at -0.205 clears 前下橫枋 back -0.2155 & 內側層板 front -0.203）
        hewn_timber(parent, f'層板托條_{idx_s + 1}', (shelf_cx, -0.194, z_s - 0.022), (shelf_len - 0.04, 0.022, 0.022),   # 12-08: ends were flush with the rail ends
                    mat_wood_frame, grain_axis='X', bevel=0.002, wobble=0.0004,
                    seed=seed_base + 95 + idx_s, tv=0.38)

    # 6. 榫卯木栓細節（客側角柱與橫枋交界處各 2 顆微凸圓角木釘）
    peg_xs = [x_left_in - 0.036, x_right_in + 0.036]
    for pi_idx, px in enumerate(peg_xs):
        for pz in (0.088, 0.124, 0.864, 0.900):
            bm_p = bmesh.new()
            bmesh.ops.create_cone(bm_p, cap_ends=True, cap_tris=False, segments=8,
                                  radius1=0.0045, radius2=0.0042, depth=0.006)
            bmesh.ops.rotate(bm_p, cent=(0, 0, 0), matrix=Matrix.Rotation(pi / 2, 3, 'X'), verts=bm_p.verts)
            finalize_bmesh(bm_p, f'木榫栓_{pi_idx}_{int(pz * 100)}', parent, mat_wood_frame,
                           grain_axis='Y', tv_val=0.22, smooth=True, seed=seed_base + 180 + pi_idx,
                           loc=(px, -0.278, pz))


# ============================================================
# 4. 檯面小物（Detail_* 子物件，全部貼合 z = 1.000 且無共面重疊）
# ============================================================
def make_lathe_bmesh(profile, sides=40, wobble_amp=0.0, wobble_freq=18.0, seed=1):
    """繞 Z 軸車削網格；支援手鑿石器微起伏。profile = [(r, z), ...]"""
    bm = bmesh.new()
    sd = Vector((seed * 3.7, seed * 5.9, seed * 2.3))
    rings = []
    for r, z in profile:
        ring = []
        for i in range(sides):
            ang = i * tau / sides
            rr = r
            zz = z
            if wobble_amp > 0.0 and r > 0.005:
                p_n = Vector((cos(ang) * r, sin(ang) * r, z)) * wobble_freq + sd
                rr += wobble_amp * noise.noise(p_n)
                zz += wobble_amp * 0.45 * noise.noise(p_n + Vector((7.1, 3.3, 1.9)))
            ring.append(bm.verts.new((rr * cos(ang), rr * sin(ang), zz)))
        rings.append(ring)

    for j in range(len(rings) - 1):
        for i in range(sides):
            i2 = (i + 1) % sides
            bm.faces.new((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))

    # 封口（避免退化零面積面）
    if profile[0][0] > 1e-4:
        c0 = bm.verts.new((0.0, 0.0, profile[0][1]))
        for i in range(sides):
            bm.faces.new((rings[0][(i + 1) % sides], rings[0][i], c0))
    if profile[-1][0] > 1e-4:
        c1 = bm.verts.new((0.0, 0.0, profile[-1][1]))
        for i in range(sides):
            bm.faces.new((rings[-1][i], rings[-1][(i + 1) % sides], c1))
    return bm


def add_cylinder_to_bm(bm, a, b, r1, r2=None, segs=16):
    if r2 is None:
        r2 = r1
    va, vb = Vector(a), Vector(b)
    vec = vb - va
    ln = vec.length
    if ln < 1e-6:
        return
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                                radius1=r1, radius2=r2, depth=ln)
    rot_m = vec.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    trans_m = Matrix.Translation((va + vb) * 0.5)
    bmesh.ops.transform(bm, matrix=trans_m @ rot_m, verts=ret['verts'])


def build_detail_mortar_pestle(parent, pos=(0.18, -0.02, 0.0)):
    """手鑿花崗石研缽與研杵（Detail_MortarPestle）。
    底部做 2 mm 凹底圈足：外圈精確坐於 z=0.000（世界 z=1.000），無共面重疊。"""
    # 1. 石研缽（外徑 ~18.4 cm，高 11.4 cm，壁厚實、口緣手磨圓潤）
    mortar_prof = [
        (0.044, 0.0025),  # 凹底中心略抬高 2.5 mm，杜絕與檯面共面重疊
        (0.056, 0.0020),
        (0.062, 0.0000),  # 圈足著地緣
        (0.068, 0.0000),
        (0.075, 0.012),
        (0.086, 0.048),
        (0.092, 0.086),
        (0.092, 0.104),
        (0.088, 0.112),   # 厚重圓口緣
        (0.081, 0.114),
        (0.074, 0.110),
        (0.067, 0.096),   # 深弧研磨內壁
        (0.054, 0.062),
        (0.036, 0.036),
        (0.016, 0.028),
        (0.002, 0.026),
    ]
    bm_m = make_lathe_bmesh(mortar_prof, sides=44, wobble_amp=0.0014, wobble_freq=22.0, seed=31)
    # 圈足底部強制壓平至 z=0.000，確保穩穩著地
    for v in bm_m.verts:
        r = sqrt(v.co.x ** 2 + v.co.y ** 2)
        if v.co.z < 0.0018 and 0.058 <= r <= 0.072:
            v.co.z = 0.0

    def mortar_wear(co):
        r = sqrt(co.x ** 2 + co.y ** 2)
        # 內凹碗壁與口緣磨得淺白微光滑
        if co.z > 0.022 and r < 0.076:
            return 0.85
        if co.z > 0.105:
            return 0.55
        return 0.08

    mortar = finalize_bmesh(bm_m, 'Detail_Mortar', parent, mat_stone, grain_axis='Z',
                            tv_val=0.5, wear_fn=mortar_wear, smooth=True, seed=31, loc=pos)

    # 2. 石研杵（長 17.5 cm，圓頭緊貼缽底、杵柄斜倚內口緣）
    pestle_prof = [
        (0.002, 0.000),
        (0.016, 0.004),
        (0.024, 0.014),   # 圓鼓研磨頭
        (0.025, 0.028),
        (0.020, 0.052),
        (0.015, 0.095),
        (0.014, 0.132),   # 握柄腰身
        (0.018, 0.158),   # 杵頂端膨起
        (0.016, 0.171),
        (0.008, 0.176),
        (0.002, 0.177),
    ]
    bm_p = make_lathe_bmesh(pestle_prof, sides=28, wobble_amp=0.0007, wobble_freq=26.0, seed=37)
    # 傾斜放置，研磨頭落入缽底接觸（無浮空）
    rot_m = Euler((0.08, 0.44, -0.35), 'XYZ').to_matrix().to_4x4()
    bmesh.ops.transform(bm_p, matrix=rot_m, verts=bm_p.verts)
    pestle = finalize_bmesh(bm_p, 'Detail_Pestle', parent, mat_stone, grain_axis='Z',
                            tv_val=0.55,
                            wear_fn=lambda co: 0.90 if co.z < 0.04 else (0.55 if co.z > 0.11 else 0.25),
                            smooth=True, seed=37, loc=(pos[0] + 0.006, pos[1] - 0.004, pos[2] + 0.025))
    return mortar, pestle


def build_detail_brass_scale(parent, pos=(-0.63, 0.01, 0.0)):
    """台式老銅秤（對齊 three-view-04.png 與 pharmacy-01.png）：
    深褐老木底座 + 車製銅法蘭立柱 + 叉形支點頂環 + 帶刻痕銅木秤桿 + 三繩懸掛銅盤 + 圓柱銅砣。"""
    ox, oy, oz = pos

    # 1. 深褐老木長方底座（16.5 × 10.5 × 2.5 cm，底微凹 2 mm 防共面重疊）
    bm_base = bmesh.new()
    bmesh.ops.create_cube(bm_base, size=1.0)
    bmesh.ops.scale(bm_base, vec=(0.165, 0.105, 0.025), verts=bm_base.verts)
    bmesh.ops.bevel(bm_base, geom=list(bm_base.edges), offset=0.0035, segments=2,
                    affect='EDGES', clamp_overlap=True)
    # 底面中心微微抬起形成週邊著地框
    bmesh.ops.translate(bm_base, vec=(0.0, 0.0, 0.0125), verts=bm_base.verts)
    # 底座下緣輕微內切確保底面不與檯面大面積共面
    bot_faces = [f for f in bm_base.faces if f.normal.z < -0.9]
    if bot_faces:
        res = bmesh.ops.inset_individual(bm_base, faces=bot_faces, thickness=0.008, depth=-0.002)
    base_obj = finalize_bmesh(bm_base, 'Detail_Scale_Base', parent, mat_wood_frame,
                              grain_axis='X', tv_val=0.32, wear_fn=0.35, smooth=True, seed=51,
                              loc=(ox, oy, oz))

    # 2. 銅製結構（法蘭盤、車製立柱、頂叉支點環、秤桿、刻度環、三根細鏈繩、圓銅盤、圓柱銅砣）
    bm_b = bmesh.new()

    # 車製法蘭盤與立柱（中心在 (0, 0, 0.023..0.315)，底部嵌入木座 2 mm）
    pillar_prof = [
        (0.026, 0.023),
        (0.026, 0.028),
        (0.020, 0.033),
        (0.013, 0.038),
        (0.0085, 0.048),
        (0.0075, 0.160),
        (0.0105, 0.168),  # 中段裝飾銅環
        (0.0105, 0.175),
        (0.0070, 0.182),
        (0.0062, 0.278),
        (0.0100, 0.285),  # 上領環
        (0.0075, 0.292),
        (0.0065, 0.305),
    ]
    bm_pil = make_lathe_bmesh(pillar_prof, sides=24)
    # 合併進 bm_b
    me_tmp = bpy.data.meshes.new('_tmp_pil')
    bm_pil.to_mesh(me_tmp)
    bm_pil.free()
    bm_b.from_mesh(me_tmp)
    bpy.data.meshes.remove(me_tmp)

    # 頂端叉形支點架 + 頂部小圓環（對齊 three-view-04.png）
    # 叉架雙臂包住秤桿支點 z=0.302
    add_cylinder_to_bm(bm_b, (0.0, -0.007, 0.292), (0.0, -0.007, 0.316), 0.0028, 0.0026, 10)
    add_cylinder_to_bm(bm_b, (0.0, 0.007, 0.292), (0.0, 0.007, 0.316), 0.0028, 0.0026, 10)
    add_cylinder_to_bm(bm_b, (0.0, -0.009, 0.302), (0.0, 0.009, 0.302), 0.0024, 0.0024, 10)  # 橫樞軸銷
    add_cylinder_to_bm(bm_b, (0.0, -0.007, 0.316), (0.0, 0.007, 0.316), 0.0030, 0.0030, 10)  # 叉架頂橋
    # 頂部圓環
    ring_segs = 18
    for i in range(ring_segs):
        a1 = i * tau / ring_segs
        a2 = (i + 1) * tau / ring_segs
        r_ring = 0.0075
        p1 = (0.0, r_ring * cos(a1), 0.324 + r_ring * sin(a1))
        p2 = (0.0, r_ring * cos(a2), 0.324 + r_ring * sin(a2))
        add_cylinder_to_bm(bm_b, p1, p2, 0.0018, 0.0018, 8)

    # 水平秤桿（左臂短 -0.145 m 掛盤，右臂長 +0.215 m 掛砣；兩段於支點內互嵌 4 mm 杜絕端蓋共面）
    beam_z = 0.302
    left_tip = Vector((-0.145, 0.0, beam_z - 0.002))
    right_tip = Vector((0.215, 0.0, beam_z + 0.003))
    mid_pt = Vector((0.0, 0.0, beam_z))
    add_cylinder_to_bm(bm_b, left_tip, mid_pt + Vector((0.004, 0.0, 0.0)), 0.0042, 0.0056, 14)
    add_cylinder_to_bm(bm_b, mid_pt - Vector((0.004, 0.0, 0.0)), right_tip, 0.0048, 0.0032, 14)   # 12-08: 0.0054 sat 0.2 mm inside the left arm's surface (z-fighting)

    # 秤桿右臂刻度銅環（純幾何刻度，嚴格無任何文字！）
    for k in range(1, 9):
        t = k / 9.5
        kp = mid_pt.lerp(right_tip, t)
        add_cylinder_to_bm(bm_b, kp - Vector((0.0012, 0, 0)), kp + Vector((0.0012, 0, 0)), 0.0056 - 0.0018 * t, 0.0056 - 0.0018 * t, 12)

    # 左端掛鉤環 + 三根細吊繩 + 淺圓弧銅秤盤
    pan_x = -0.140
    pan_z = 0.072
    hook_pt = Vector((pan_x, 0.0, beam_z - 0.002))
    add_cylinder_to_bm(bm_b, hook_pt + Vector((0, 0, 0.003)), hook_pt - Vector((0, 0, 0.012)), 0.0024, 0.0020, 10)
    apex_pt = hook_pt - Vector((0, 0, 0.011))

    # 淺圓銅秤盤（Ø 14.4 cm，捲口邊緣）
    pan_prof = [
        (0.002, 0.000),
        (0.032, 0.002),
        (0.056, 0.010),
        (0.071, 0.022),
        (0.073, 0.026),   # 捲邊外緣
        (0.069, 0.027),
        (0.064, 0.022),   # 內碗面
        (0.048, 0.011),
        (0.024, 0.005),
        (0.002, 0.004),
    ]
    bm_pan = make_lathe_bmesh(pan_prof, sides=36)
    bmesh.ops.translate(bm_pan, vec=(pan_x, 0.0, pan_z), verts=bm_pan.verts)
    me_tmp = bpy.data.meshes.new('_tmp_pan')
    bm_pan.to_mesh(me_tmp)
    bm_pan.free()
    bm_b.from_mesh(me_tmp)
    bpy.data.meshes.remove(me_tmp)

    # 三根懸掛細鏈繩（由秤盤 3 個耳點連到左端掛環，確保實接無縫）
    for i in range(3):
        a = i * tau / 3 + pi / 6
        rim_pt = Vector((pan_x + 0.069 * cos(a), 0.069 * sin(a), pan_z + 0.024))
        add_cylinder_to_bm(bm_b, rim_pt, apex_pt, 0.0013, 0.0013, 8)
        # 盤緣小銅耳扣
        add_cylinder_to_bm(bm_b, rim_pt - Vector((0, 0, 0.003)), rim_pt + Vector((0, 0, 0.004)), 0.0026, 0.0024, 8)

    # 右臂秤砣（懸在 x = +0.138，距離底座與檯面有充裕空間）
    wt_x = 0.138
    wt_top_z = beam_z + 0.0018
    wt_hang_z = 0.215
    add_cylinder_to_bm(bm_b, (wt_x, 0.0, wt_top_z + 0.004), (wt_x, 0.0, wt_hang_z + 0.036), 0.0016, 0.0016, 8)
    wt_prof = [
        (0.002, 0.000),
        (0.016, 0.000),
        (0.018, 0.004),
        (0.018, 0.030),
        (0.015, 0.035),
        (0.007, 0.038),
        (0.005, 0.044),
        (0.002, 0.045),
    ]
    bm_wt = make_lathe_bmesh(wt_prof, sides=24)
    bmesh.ops.translate(bm_wt, vec=(wt_x, 0.0, wt_hang_z - 0.004), verts=bm_wt.verts)
    me_tmp = bpy.data.meshes.new('_tmp_wt')
    bm_wt.to_mesh(me_tmp)
    bm_wt.free()
    bm_b.from_mesh(me_tmp)
    bpy.data.meshes.remove(me_tmp)

    scale_brass = finalize_bmesh(bm_b, 'Detail_Scale_Brass', parent, mat_brass,
                                 grain_axis='Z', tv_val=0.5, wear_fn=0.5, smooth=True, seed=52,
                                 loc=(ox, oy, oz))
    return base_obj, scale_brass


def build_detail_wrapping_paper(parent, pos=(0.62, -0.03, 0.0)):
    """包藥草紙一疊（Detail_WrappingPaper，無文字）：
    下層為一體成形的 20 層波浪毛邊紙疊（杜絕多片方塊共面 Z-fighting），
    上方疊 3 張微偏斜、邊角自然微翹的散紙，真實呈現「有人天天拿取」的生活感。"""
    ox, oy, oz = pos
    w, d, h = 0.244, 0.184, 0.026
    bm = bmesh.new()

    # 1. 主紙疊本體（側面沿 Z 做 22 層鋸齒微錯位層紋，頂底細分，底心微凹 2 mm 防共面重疊）
    nx, ny, nz = 12, 10, 22
    hx, hy = w / 2.0, d / 2.0
    rng = random.Random(73)
    layer_off = [(rng.uniform(-0.0018, 0.0018), rng.uniform(-0.0016, 0.0016)) for _ in range(nz + 1)]
    layer_off[0] = (0.0, 0.0)

    # 側面層環
    ring_pts = []
    for i in range(nx):
        ring_pts.append((-hx + w * i / nx, -hy))
    for j in range(ny):
        ring_pts.append((hx, -hy + d * j / ny))
    for i in range(nx):
        ring_pts.append((hx - w * i / nx, hy))
    for j in range(ny):
        ring_pts.append((-hx, hy - d * j / ny))

    n_per = len(ring_pts)
    rings = []
    for k in range(nz + 1):
        z = h * k / nz
        ox_k, oy_k = layer_off[k]
        # 偶奇層微伸縮製造手工毛紙頁側層次
        in_out = 0.0011 if (k % 2 == 0) else -0.0007
        ring = []
        for idx, (rx, ry) in enumerate(ring_pts):
            # 角落略微起伏
            corner = max(0.0, (abs(rx) / hx + abs(ry) / hy - 1.35) / 0.65)
            dz_c = 0.0014 * corner * (k / nz) * sin(idx * 0.7 + k * 0.9)
            sx = 1.0 + in_out / hx
            sy = 1.0 + in_out / hy
            ring.append(bm.verts.new((rx * sx + ox_k, ry * sy + oy_k, max(0.0, z + dz_c))))
        rings.append(ring)

    for k in range(nz):
        for i in range(n_per):
            i2 = (i + 1) % n_per
            bm.faces.new((rings[k][i], rings[k][i2], rings[k + 1][i2], rings[k + 1][i]))

    # 頂面（微微自然波浪與角部輕翹，單一流形零共面重疊）與微凹底面
    # 以 7×5 細分頂面取代單純平板，將最上層紙張的自然皺褶與一角微捲直接雕進一體流形，徹底杜絕多片平行紙張共面重疊！
    snx, sny = nx, ny
    top_inner = {}
    for i in range(1, snx):
        u = i / snx - 0.5
        for j in range(1, sny):
            v = j / sny - 0.5
            lx, ly = u * w, v * d
            # 柔和手工草紙頂面起伏 + 右前角微翹
            wave = 0.0014 * sin(u * 5.2 + 0.5) * cos(v * 4.4)
            curl_c = 0.0045 * max(0.0, (u + 0.5) * (0.5 - v) - 0.35) ** 1.4
            top_inner[(i, j)] = bm.verts.new((lx, ly, h + 0.0008 + wave + curl_c))

    # 建立頂面網格（外圈沿用 rings[-1]）
    def top_v(i, j):
        if j == 0:
            return rings[-1][i]
        if i == snx:
            return rings[-1][snx + j]
        if j == sny:
            return rings[-1][snx + sny + (snx - i)]
        if i == 0:
            return rings[-1][2 * snx + sny + (sny - j)]
        return top_inner[(i, j)]

    for i in range(snx):
        for j in range(sny):
            bm.faces.new((top_v(i, j), top_v(i + 1, j), top_v(i + 1, j + 1), top_v(i, j + 1)))

    # 微凹底面（扇形連中心 2.2 mm 內凹，外圈坐於 z=0.000 零間隙且不與檯面共面）
    bot_c = bm.verts.new((0.0, 0.0, 0.0022))
    for i in range(n_per):
        i2 = (i + 1) % n_per
        bm.faces.new((rings[0][i2], rings[0][i], bot_c))

    def paper_wear(co):
        # 側邊與四角略暗微泛黃
        ex = abs(co.x) / hx
        ey = abs(co.y) / hy
        return min(1.0, max(0.0, (max(ex, ey) - 0.85) / 0.15))

    return finalize_bmesh(bm, 'Detail_WrappingPaper', parent, mat_paper, grain_axis='X',
                          tv_val=0.5, wear_fn=paper_wear, smooth=False, seed=73, loc=(ox, oy, oz))


# ============================================================
# 5. 組裝完整 QN02c（直段 + 轉角段 + 檯面小物）
# ============================================================
straight = make_empty('QN02c_Straight')
corner = make_empty('QN02c_Return', loc=(0.90, 0.90, 0.0), rot=(0.0, 0.0, pi / 2))
props = make_empty('QN02c_Worktop_Props', loc=(0.0, 0.0, 1.0))

build_counter_segment(straight, 2.4, 3, is_return=False, seed_base=100)
build_counter_segment(corner, 1.2, 2, is_return=True, seed_base=300)

build_detail_brass_scale(props, pos=(-0.63, 0.01, 0.0))
build_detail_mortar_pestle(props, pos=(0.18, -0.02, 0.0))
build_detail_wrapping_paper(props, pos=(0.62, -0.03, 0.0))

# 確認套用與包絡檢查（與 check_qn02c.py 一致）
bpy.context.view_layer.update()


def _bounds(pts):
    return [[round(fn(p[i] for p in pts), 5) for i in range(3)] for fn in (min, max)]


def _child_pts(root, prefix=None):
    pts = []
    for o in root.children:
        if o.type != 'MESH':
            continue
        if prefix and not o.name.startswith(prefix):
            continue
        pts.extend(o.matrix_world @ Vector(c) for c in o.bound_box)
    return pts


sb = _bounds(_child_pts(straight))
rb = _bounds(_child_pts(corner))
st = _bounds(_child_pts(straight, '圓鼻檯面'))
rt = _bounds(_child_pts(corner, '圓鼻檯面'))
gap = round(rt[0][1] - st[1][1], 5)
print('CHECK QN02c:', json.dumps(dict(straight=sb, corner=rb, join_gap_m=gap, top_level_m=rt[1][2],
                                      props=len(props.children)), ensure_ascii=False))
assert sb == [[-1.2, -0.3, 0.0], [1.2, 0.3, 1.0]], f'Straight bounds mismatch: {sb}'
assert rb == [[0.6, 0.3, 0.0], [1.2, 1.5, 1.0]], f'Return bounds mismatch: {rb}'
assert gap == 0.0 and rt[1][2] == st[1][2] == 1.0, f'Join mismatch: gap={gap}, top={st[1][2]}/{rt[1][2]}'

# 保存生產源檔（不含燈光相機，方便 render_item.py 直接讀取）
scene.render.engine = 'CYCLES'
qn_gpu.use_gpu(scene)
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / 'QN02c_Counter.blend'))
print('SAVED SOURCE BLEND:', BLEND_DIR / 'QN02c_Counter.blend')
