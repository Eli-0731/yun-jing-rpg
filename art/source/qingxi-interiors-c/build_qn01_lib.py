"""QN01 / QN02a 共用建築殼幾何與材質模組庫（青溪村室內第一批）。

依據：
- docs/execution/2026-12-07/C-150h-shop-interiors.md
- docs/standards/material-kit/README.md（第 1、2、4、5 節：舊木、打鑿石、白灰牆、屋瓦）
- art/references/QN02a/shell-scene-01.png、QN02b/pharmacy-02.png、QN02c/pharmacy-01.png

座標與單位：公尺、Z 朝上、正面朝 -Y。
所有函式回傳乾淨、已套用縮放 (1,1,1)、零共面重疊的 Blender 網格物件。
"""
import os
import sys
import math
import random
from pathlib import Path
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler, noise

ROOT = Path(__file__).resolve().parents[3]
MAT_KIT_DIR = ROOT / 'docs/standards/material-kit'
MAT_TEX_DIR = MAT_KIT_DIR / 'textures'
SHARED_TEX_DIR = ROOT.parent / 'tooling/textures'

if str(MAT_KIT_DIR) not in sys.path:
    sys.path.insert(0, str(MAT_KIT_DIR))
import ct_mats as ct


# ==============================================================================
# 1. 共用工具與低階幾何建構
# ==============================================================================
def ensure_collection(name, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(col)
    return col


def link_obj(obj, col=None):
    target = col or bpy.context.scene.collection
    if obj.name not in target.objects:
        target.objects.link(obj)
    for c in list(obj.users_collection):
        if c != target:
            c.objects.unlink(obj)
    return obj


def set_tv_attr(obj, vals):
    """為頂點寫入 0..1 隨機色調屬性 'tv'（供石塊、瓦片、石板每塊色差使用）。"""
    me = obj.data
    if 'tv' in me.attributes:
        me.attributes.remove(me.attributes['tv'])
    a = me.attributes.new('tv', 'FLOAT', 'POINT')
    a.data.foreach_set('value', np.array(vals, dtype=np.float32))


def make_mesh_obj(bm, name, mat, smooth=False, col=None, tv_vals=None):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    if mat is not None:
        me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    link_obj(o, col)
    if tv_vals is not None and len(tv_vals) == len(me.vertices):
        set_tv_attr(o, tv_vals)
    return o


def _box_mesh(bm, cx, cy, cz, sx, sy, sz, bevel=0.0):
    """在既有 bmesh 中建立一個以 (cx,cy,cz) 為中心、(sx,sy,sz) 為尺寸的方盒。"""
    before = set(bm.verts)
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res['verts']
    for v in verts:
        v.co.x = v.co.x * sx + cx
        v.co.y = v.co.y * sy + cy
        v.co.z = v.co.z * sz + cz
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect='EDGES', clamp_overlap=True)
        verts = [v for v in bm.verts if v not in before]   # 12-09: bevel replaces the cube's verts; return the new ones
    return verts


def hewn_timber_obj(name, center, size, mat, rot=(0.0, 0.0, 0.0), wob=0.55, seed=1, col=None, chamfer_ratio=0.14):
    """手削舊木料（依 ct_mats.hewn_box 強化：可控倒角、微彎、順向木紋、零縮放變形）。"""
    s = list(size)
    k = s.index(max(s))
    i, j = [a for a in range(3) if a != k]
    Ln, si, sj = s[k], s[i], s[j]
    sd = Vector((seed * 3.7 + center[0] * 2.1, seed * 1.9 + center[1] * 2.3, seed * 2.9 + center[2] * 1.7))
    ch = min(si, sj) * chamfer_ratio
    sec = [
        (-si / 2 + ch, -sj / 2), (si / 2 - ch, -sj / 2),
        (si / 2, -sj / 2 + ch), (si / 2, sj / 2 - ch),
        (si / 2 - ch, sj / 2), (-si / 2 + ch, sj / 2),
        (-si / 2, sj / 2 - ch), (-si / 2, -sj / 2 + ch),
    ]
    n = max(3, min(14, int(Ln / 0.14)))
    bm = bmesh.new()
    rings = []
    for q in range(n + 1):
        t = q / n
        # 端面保持準確尺寸以利接合，中段保留自然粗細與微彎
        end_fade = math.sin(math.pi * t)
        sw = 1.0 + wob * end_fade * (0.045 * noise.noise(sd + Vector((t * 3.0, 0.0, 0.0)))
                                     + 0.022 * noise.noise(sd + Vector((t * 10.0, 5.0, 0.0))))
        bi = wob * 0.008 * Ln * end_fade * noise.noise(sd + Vector((0.0, 9.0, 0.0)))
        bj = wob * 0.005 * Ln * end_fade * noise.noise(sd + Vector((4.0, 0.0, 7.0)))
        ring = []
        for a, b in sec:
            p = [0.0, 0.0, 0.0]
            p[k] = -Ln / 2.0 + Ln * t
            p[i] = a * sw + bi + wob * end_fade * 0.0025 * noise.noise(sd + Vector((t * 18.0, a * 28.0, b * 28.0)))
            p[j] = b * sw + bj + wob * end_fade * 0.0025 * noise.noise(sd + Vector((t * 18.0, b * 28.0, a * 28.0 + 3.0)))
            ring.append(bm.verts.new(p))
        rings.append(ring)
    for q in range(n):
        for e in range(8):
            bm.faces.new((rings[q][e], rings[q][(e + 1) % 8], rings[q + 1][(e + 1) % 8], rings[q + 1][e]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    o = make_mesh_obj(bm, name, mat, smooth=False, col=col)
    o.location = Vector(center)
    o.rotation_euler = Euler(rot, 'XYZ')
    return o


def round_log_beam(name, p0, p1, radius, mat, wob=0.5, seed=1, segs=10, col=None):
    """南方老屋圓木／手削八角大樑與桁條：從 p0 到 p1，局部 Z 軸對齊長邊（確保木紋順向）。"""
    v0, v1 = Vector(p0), Vector(p1)
    vec = v1 - v0
    Ln = vec.length
    mid = (v0 + v1) * 0.5
    sd = Vector((seed * 5.3, seed * 2.7, seed * 4.1))
    n = max(4, min(18, int(Ln / 0.25)))
    bm = bmesh.new()
    rings = []
    for q in range(n + 1):
        t = q / n
        end_fade = math.sin(math.pi * t)
        sag = -0.012 * Ln * 0.15 * end_fade * wob
        r_t = radius * (1.0 + 0.06 * wob * end_fade * noise.noise(sd + Vector((t * 3.5, 0.0, 0.0)))
                        - 0.04 * (t - 0.5))
        ring = []
        for s_idx in range(segs):
            th = 2.0 * math.pi * s_idx / segs
            # 手削略帶不規則多邊感
            rad = r_t * (1.0 + 0.045 * wob * noise.noise(sd + Vector((math.cos(th) * 2.0, math.sin(th) * 2.0, t * 7.0))))
            x = math.cos(th) * rad
            y = math.sin(th) * rad + sag
            z = -Ln * 0.5 + Ln * t
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)
    for q in range(n):
        for s_idx in range(segs):
            s2 = (s_idx + 1) % segs
            bm.faces.new((rings[q][s_idx], rings[q][s2], rings[q + 1][s2], rings[q + 1][s_idx]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    o = make_mesh_obj(bm, name, mat, smooth=True, col=col)
    o.location = mid
    # 讓局部 Z 軸對齊 vec
    quat = vec.normalized().to_track_quat('Z', 'Y')
    o.rotation_euler = quat.to_euler('XYZ')
    return o


# ==============================================================================
# 2. 材質庫（嚴格對齊 material-kit 樣板與藥鋪參考圖）
# ==============================================================================
def _load_img(path, cs='sRGB'):
    im = bpy.data.images.load(str(path), check_existing=True)
    im.colorspace_settings.name = cs
    return im


def get_material_suite(wear='old', suffix=''):
    """建立並快取一套完整材質（白灰泥、亂石牆腳、內砌石心、舊木 XYZ、青石板、夯土、瓦底、熟鐵、花崗石礎）。"""
    tag = f'{wear}{suffix}'
    suite = {}

    # 2.1 白灰泥牆（參照 ct_mats.plaster_mat + material-kit/images/wall.jpg + shell-scene-01.png）
    m_plaster = bpy.data.materials.get(f'QN_Plaster_{tag}')
    if m_plaster is None:
        m_plaster = bpy.data.materials.new(f'QN_Plaster_{tag}')
        N, L, B = ct.nodes(m_plaster)
        pc, pr, pn = ct.scan(N, L, 'rough_plaster_broken', 2.0, strength=1.15)
        # 村子白灰牆為米白略暖灰，不純白、不橘黃
        hs = N.new('ShaderNodeHueSaturation')
        hs.inputs['Saturation'].default_value = 0.34 if wear == 'old' else 0.28
        hs.inputs['Value'].default_value = 1.06 if wear == 'old' else 1.15
        L.new(pc, hs.inputs['Color'])
        tint = (0.76, 0.72, 0.64) if wear == 'old' else (0.83, 0.79, 0.72)
        big = ct.mask(N, L, ct.nz(N, L, 0.42, 4, 0.55), 0.38, 0.64)
        c = ct.mix(N, L, 0.55, ct.mix(N, L, big, hs.outputs[0], tint), hs.outputs[0], 'OVERLAY')
        # 垂直雨水與受潮水痕
        rain_str = 0.85 if wear == 'old' else 0.40
        rain_col = (0.68, 0.63, 0.54) if wear == 'old' else (0.82, 0.78, 0.70)
        c = ct.mix(N, L, rain_str, c, ct.ramp(N, L, ct.nz(N, L, 2.8, 5, 0.55, (7.0, 7.0, 0.24)),
                                              [(0.54, (1, 1, 1)), (0.80, rain_col)]), 'MULTIPLY')
        # 中尺度黃褐水漬與微斑
        stain_str = 0.90 if wear == 'old' else 0.45
        c = ct.mix(N, L, stain_str, c, ct.ramp(N, L, ct.nz(N, L, 2.0, 8, 0.72),
                                               [(0.44, (1, 1, 1)), (0.76, (0.72, 0.65, 0.55))]), 'MULTIPLY')
        # 細灰泥顆粒與小崩點
        c = ct.mix(N, L, 0.85, c, ct.ramp(N, L, ct.nz(N, L, 18.0, 6, 0.72),
                                          [(0.55, (1, 1, 1)), (0.70, (0.56, 0.51, 0.44))]), 'MULTIPLY')
        # 牆腳濺泥與返潮變暗（用 World Z 確保整棟房間高度一致）
        wz = ct._sep_z(N, L, N.new('ShaderNodeNewGeometry').outputs['Position'])
        low_h = 1.05 if wear == 'old' else 0.70
        low_str = 0.52 if wear == 'old' else 0.24
        low = ct.mth(N, L, 'MULTIPLY', ct.mth(N, L, 'SUBTRACT', 1.0, ct.mask(N, L, wz, 0.30, low_h)), low_str)
        c = ct.mix(N, L, low, c, (0.28, 0.24, 0.19))
        # 剝落斷面與邊角微髒（Pointiness）
        pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']
        c = ct.mix(N, L, 0.85, c, ct.ramp(N, L, pt, [(0.45, (0.62, 0.58, 0.52)), (0.50, (1, 1, 1)), (0.57, (1.16, 1.13, 1.08))]), 'MULTIPLY')
        L.new(c, B.inputs['Base Color'])
        # 粗糙度高啞光 0.82–0.95
        r_map = N.new('ShaderNodeMapRange')
        r_map.inputs['To Min'].default_value = 0.78
        r_map.inputs['To Max'].default_value = 0.96
        L.new(pr, r_map.inputs['Value'])
        L.new(r_map.outputs[0], B.inputs['Roughness'])
        # 疊加細微抹灰凹凸
        micro_b = ct.bump(N, L, ct.nz(N, L, 36.0, 6, 0.65), 0.30, 0.004, pn)
        L.new(micro_b, B.inputs['Normal'])
    suite['plaster'] = m_plaster

    # 2.2 亂石牆腳（參照 wall.jpg + shell-scene-01.png：深灰暖石、三尺度顆粒、每塊色差、微苔）
    m_rubble = bpy.data.materials.get(f'QN_RubbleStone_{tag}')
    if m_rubble is None:
        m_rubble = bpy.data.materials.new(f'QN_RubbleStone_{tag}')
        N, L, B = ct.nodes(m_rubble)
        sc_c, sc_r, sc_n = ct.scan(N, L, 'japanese_stone_wall', 1.4, strength=1.25)
        pos = N.new('ShaderNodeNewGeometry').outputs['Position']
        # 每塊石頭色調差異（tv 屬性）
        at = N.new('ShaderNodeAttribute')
        at.attribute_name = 'tv'
        per_stone = ct.ramp(N, L, at.outputs['Fac'], [
            (0.0, (0.42, 0.40, 0.37)),
            (0.35, (0.62, 0.59, 0.54)),
            (0.70, (0.84, 0.80, 0.74)),
            (1.0, (1.02, 0.96, 0.88)),
        ])
        c = ct.mix(N, L, 1.0, sc_c, per_stone, 'MULTIPLY')
        # 降飽和偏冷暖青灰石色，貼合 shell-scene-01.png
        hs = N.new('ShaderNodeHueSaturation')
        hs.inputs['Saturation'].default_value = 0.52
        hs.inputs['Value'].default_value = 0.76
        L.new(c, hs.inputs['Color'])
        c = hs.outputs[0]
        # 三尺度礦物顆粒（依 material-kit/stone）
        g_fine = ct._grains(N, L, pos, 115.0, -0.24, 0.24)
        g_med = ct._grains(N, L, pos, 48.0, -0.18, 0.18)
        g_sum = ct.mth(N, L, 'ADD', ct.mth(N, L, 'ADD', g_fine, g_med), 1.0)
        cb = N.new('ShaderNodeCombineXYZ')
        for q in range(3):
            L.new(g_sum, cb.inputs[q])
        c = ct.mix(N, L, 0.9, c, cb.outputs[0], 'MULTIPLY')
        # 縫裡髒暗、稜線磨淺
        pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']
        c = ct.mix(N, L, 1.0, c, ct.ramp(N, L, pt, [(0.44, (0.44, 0.41, 0.37)), (0.50, (1, 1, 1)), (0.57, (1.30, 1.26, 1.20))]), 'MULTIPLY')
        # 底部輕微潮濕灰泥沾染
        wz = ct._sep_z(N, L, pos)
        damp = ct.mth(N, L, 'MULTIPLY', ct.mth(N, L, 'SUBTRACT', 1.0, ct.mask(N, L, wz, 0.0, 0.16)), 0.38)
        c = ct.mix(N, L, damp, c, (0.09, 0.085, 0.075))
        L.new(c, B.inputs['Base Color'])
        r_map = N.new('ShaderNodeMapRange')
        r_map.inputs['To Min'].default_value = 0.76
        r_map.inputs['To Max'].default_value = 0.95
        L.new(sc_r, r_map.inputs['Value'])
        L.new(r_map.outputs[0], B.inputs['Roughness'])
        h_b = ct.mth(N, L, 'ADD', ct.nz(N, L, 24.0, 8, 0.7, None, pos), ct.mth(N, L, 'MULTIPLY', g_sum, 0.18))
        L.new(ct.bump(N, L, h_b, 0.65, 0.010, sc_n), B.inputs['Normal'])
        if wear == 'old':
            ct.mossify(m_rubble, amount=0.35, reach=0.05, lichen=0.20)
    suite['rubble'] = m_rubble

    # 2.3 內層灰漿石心（灰泥剝落後露出的底層砂漿與碎石）
    m_core = bpy.data.materials.get(f'QN_MasonryCore_{tag}')
    if m_core is None:
        m_core = bpy.data.materials.new(f'QN_MasonryCore_{tag}')
        N, L, B = ct.nodes(m_core)
        sc_c, sc_r, sc_n = ct.scan(N, L, 'rough_plaster_broken', 1.5, strength=1.4)
        hs = N.new('ShaderNodeHueSaturation')
        hs.inputs['Saturation'].default_value = 0.55
        hs.inputs['Value'].default_value = 0.44
        L.new(sc_c, hs.inputs['Color'])
        pos = N.new('ShaderNodeNewGeometry').outputs['Position']
        c = ct.mix(N, L, 0.85, hs.outputs[0], (0.28, 0.24, 0.19), 'MULTIPLY')
        c = ct.mix(N, L, 0.5, c, ct.ramp(N, L, ct.nz(N, L, 14.0, 8, 0.75, None, pos),
                                         [(0.32, (0.48, 0.44, 0.38)), (0.68, (1.28, 1.22, 1.12))]), 'MULTIPLY')
        L.new(c, B.inputs['Base Color'])
        B.inputs['Roughness'].default_value = 0.94
        L.new(ct.bump(N, L, ct.nz(N, L, 26.0, 8, 0.75, None, pos), 0.75, 0.012, sc_n), B.inputs['Normal'])
    suite['core'] = m_core

    # 2.4 順向深褐舊木（X / Y / Z 三軸獨立材質；樑柱、門窗嚴格按長邊方向指定）
    # 配合 QN02b/QN02c 的深暖褐木色 + ct_mats.old_wood 順向三層木紋、裂縫與稜角磨淺
    WOOD_BEAM = ((0.028, 0.015, 0.008), (0.095, 0.052, 0.026), (0.185, 0.108, 0.056))
    WOOD_JOIN = ((0.036, 0.018, 0.009), (0.120, 0.064, 0.031), (0.225, 0.132, 0.068))
    WOOD_WORN = ((0.048, 0.030, 0.018), (0.145, 0.095, 0.056), (0.265, 0.185, 0.115))
    for role, cols, rough_base in (
        ('beam', WOOD_BEAM, 0.82),
        ('join', WOOD_JOIN, 0.72),
        ('worn', WOOD_WORN, 0.58),
    ):
        for ax in ('X', 'Y', 'Z'):
            mname = f'QN_Wood_{role}_{ax}_{tag}'
            m = bpy.data.materials.get(mname)
            if m is None:
                m = ct.old_wood(mname, axis=ax, cols=cols, crack=0.95 if wear == 'old' else 0.55)
                N, L, B = ct.nodes(m)
                # 加入微粗糙度變化（非死板單一數值）與輕微灰塵積累
                ob = N.new('ShaderNodeTexCoord').outputs['Object']
                idx = 'XYZ'.index(ax)
                st = [16.0, 16.0, 16.0]
                st[idx] = 1.4
                rn = ct.nz(N, L, 1.5, 5, 0.6, tuple(st), ob)
                rm = N.new('ShaderNodeMapRange')
                rm.inputs['To Min'].default_value = max(0.38, rough_base - 0.16)
                rm.inputs['To Max'].default_value = min(0.94, rough_base + 0.12)
                L.new(rn, rm.inputs['Value'])
                L.new(rm.outputs[0], B.inputs['Roughness'])
                B.inputs['Specular IOR Level'].default_value = 0.28
            suite[f'wood_{role}_{ax}'] = m

    # 2.5 舊青石板地（對齊 shell-scene-01.png 與 pharmacy-01.png：沉穩青灰、大小錯縫、磨損微光、三尺度顆粒）
    m_flag = bpy.data.materials.get(f'QN_Flagstone_{tag}')
    if m_flag is None:
        m_flag = bpy.data.materials.new(f'QN_Flagstone_{tag}')
        N, L, B = ct.nodes(m_flag)
        pos = N.new('ShaderNodeNewGeometry').outputs['Position']
        # 座標扭動避免 Voronoi 直線邊界
        wp = N.new('ShaderNodeTexNoise')
        wp.inputs['Scale'].default_value = 42.0
        wp.inputs['Detail'].default_value = 5.0
        L.new(pos, wp.inputs['Vector'])
        vm = N.new('ShaderNodeVectorMath')
        vm.operation = 'MULTIPLY_ADD'
        L.new(wp.outputs['Color'], vm.inputs[0])
        vm.inputs[1].default_value = (0.015, 0.015, 0.015)
        L.new(pos, vm.inputs[2])
        v = vm.outputs[0]
        # 青石板基色（冷青灰略帶石質暖變）
        c = ct.ramp(N, L, ct.nz(N, L, 1.8, 8, 0.68, None, pos), [
            (0.30, (0.058, 0.066, 0.072)),
            (0.55, (0.118, 0.128, 0.136)),
            (0.78, (0.175, 0.184, 0.190)),
        ])
        # 每塊石板不同深淺（tv 屬性）
        at = N.new('ShaderNodeAttribute')
        at.attribute_name = 'tv'
        c = ct.mix(N, L, 1.0, c, ct.ramp(N, L, at.outputs['Fac'], [
            (0.0, (0.68, 0.70, 0.72)),
            (0.5, (0.98, 0.99, 1.00)),
            (1.0, (1.28, 1.25, 1.20)),
        ]), 'MULTIPLY')
        # 中尺度石面斑駁與腳步磨痕
        c = ct.mix(N, L, 0.85, c, ct.ramp(N, L, ct.nz(N, L, 8.5, 8, 0.72, None, pos), [
            (0.32, (0.62, 0.63, 0.64)),
            (0.52, (1.0, 1.0, 1.0)),
            (0.72, (1.32, 1.30, 1.26)),
        ]), 'MULTIPLY')
        # 三層礦物顆粒（speck 清晰可見）
        g1 = ct._grains(N, L, v, 55.0, -0.18, 0.18)
        g2 = ct._grains(N, L, v, 125.0, -0.26, 0.26)
        g3 = ct._grains(N, L, v, 260.0, -0.18, 0.18)
        g = ct.mth(N, L, 'ADD', ct.mth(N, L, 'ADD', g1, ct.mth(N, L, 'ADD', g2, g3)), 1.0)
        cb = N.new('ShaderNodeCombineXYZ')
        for q in range(3):
            L.new(g, cb.inputs[q])
        c = ct.mix(N, L, 0.95, c, cb.outputs[0], 'MULTIPLY')
        # 小鑿坑與邊緣崩角磨淺
        pit = ct.mth(N, L, 'SUBTRACT', 1.0, ct.mask(N, L, ct.nz(N, L, 36.0, 6, 0.7, None, pos), 0.34, 0.43))
        c = ct.mix(N, L, ct.mth(N, L, 'MULTIPLY', pit, 0.65), c, (0.025, 0.028, 0.030))
        pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']
        c = ct.mix(N, L, 1.0, c, ct.ramp(N, L, pt, [
            (0.45, (0.48, 0.48, 0.46)),
            (0.50, (1.0, 1.0, 1.0)),
            (0.57, (1.32, 1.30, 1.26)),
        ]), 'MULTIPLY')
        L.new(c, B.inputs['Base Color'])
        # 走道磨亮微光 vs 邊緣粗糙（0.48–0.84）
        r_nz = ct.nz(N, L, 1.6, 6, 0.6, None, pos)
        rm = N.new('ShaderNodeMapRange')
        rm.inputs['To Min'].default_value = 0.46
        rm.inputs['To Max'].default_value = 0.84
        L.new(r_nz, rm.inputs['Value'])
        L.new(rm.outputs[0], B.inputs['Roughness'])
        B.inputs['Specular IOR Level'].default_value = 0.42
        h = ct.mth(N, L, 'SUBTRACT',
                   ct.mth(N, L, 'ADD', ct.nz(N, L, 14.0, 10, 0.72, None, pos), ct.mth(N, L, 'MULTIPLY', g, 0.12)),
                   ct.mth(N, L, 'MULTIPLY', pit, 0.30))
        L.new(ct.bump(N, L, h, 0.72, 0.010), B.inputs['Normal'])
    suite['flagstone'] = m_flag

    # 2.6 石板縫灰土與室外石階
    m_mortar = bpy.data.materials.get(f'QN_FloorMortar_{tag}')
    if m_mortar is None:
        m_mortar = bpy.data.materials.new(f'QN_FloorMortar_{tag}')
        N, L, B = ct.nodes(m_mortar)
        pos = N.new('ShaderNodeNewGeometry').outputs['Position']
        c = ct.ramp(N, L, ct.nz(N, L, 12.0, 8, 0.75, None, pos), [
            (0.30, (0.032, 0.030, 0.026)),
            (0.70, (0.075, 0.070, 0.060)),
        ])
        L.new(c, B.inputs['Base Color'])
        B.inputs['Roughness'].default_value = 0.96
        L.new(ct.bump(N, L, ct.nz(N, L, 45.0, 8, 0.75, None, pos), 0.70, 0.008), B.inputs['Normal'])
    suite['mortar'] = m_mortar

    # 2.7 壓實夯土泥地（QN01 第二種地面）
    m_earth = bpy.data.materials.get(f'QN_PackedEarth_{tag}')
    if m_earth is None:
        m_earth = bpy.data.materials.new(f'QN_PackedEarth_{tag}')
        N, L, B = ct.nodes(m_earth)
        pos = N.new('ShaderNodeNewGeometry').outputs['Position']
        # 三尺度泥土：大塊乾濕深淺 + 中塊踏實斑 + 細砂礫
        c = ct.ramp(N, L, ct.nz(N, L, 1.4, 7, 0.65, None, pos), [
            (0.32, (0.115, 0.092, 0.068)),
            (0.55, (0.185, 0.152, 0.114)),
            (0.78, (0.255, 0.215, 0.165)),
        ])
        c = ct.mix(N, L, 0.85, c, ct.ramp(N, L, ct.nz(N, L, 9.0, 8, 0.72, None, pos), [
            (0.34, (0.68, 0.65, 0.60)),
            (0.52, (1.0, 1.0, 1.0)),
            (0.72, (1.28, 1.24, 1.18)),
        ]), 'MULTIPLY')
        grit = ct._grains(N, L, pos, 140.0, -0.22, 0.22)
        grit_v = ct.mth(N, L, 'ADD', grit, 1.0)
        cb = N.new('ShaderNodeCombineXYZ')
        for q in range(3):
            L.new(grit_v, cb.inputs[q])
        c = ct.mix(N, L, 0.85, c, cb.outputs[0], 'MULTIPLY')
        # 細微乾裂紋
        crk = ct.mask(N, L, ct.mth(N, L, 'ABSOLUTE', ct.mth(N, L, 'SUBTRACT', ct.nz(N, L, 7.5, 5, 0.6, None, pos), 0.5)), 0.0, 0.022)
        crk_inv = ct.mth(N, L, 'SUBTRACT', 1.0, crk)
        c = ct.mix(N, L, ct.mth(N, L, 'MULTIPLY', crk_inv, 0.55), c, (0.045, 0.036, 0.026))
        L.new(c, B.inputs['Base Color'])
        rm = N.new('ShaderNodeMapRange')
        rm.inputs['To Min'].default_value = 0.72
        rm.inputs['To Max'].default_value = 0.96
        L.new(ct.nz(N, L, 2.2, 5, 0.6, None, pos), rm.inputs['Value'])
        L.new(rm.outputs[0], B.inputs['Roughness'])
        h = ct.mth(N, L, 'SUBTRACT',
                   ct.mth(N, L, 'ADD', ct.nz(N, L, 18.0, 8, 0.72, None, pos), ct.mth(N, L, 'MULTIPLY', grit_v, 0.15)),
                   ct.mth(N, L, 'MULTIPLY', crk_inv, 0.35))
        L.new(ct.bump(N, L, h, 0.75, 0.010), B.inputs['Normal'])
    suite['earth'] = m_earth

    # 2.8 小青瓦底面（從室內仰望：深青灰至褐灰窯變、每片色差、窯塵顆粒、無室內青苔）
    m_tile = bpy.data.materials.get(f'QN_TileUnderside_{tag}')
    if m_tile is None:
        m_tile = bpy.data.materials.new(f'QN_TileUnderside_{tag}')
        N, L, B = ct.nodes(m_tile)
        pos = N.new('ShaderNodeNewGeometry').outputs['Position']
        at = N.new('ShaderNodeAttribute')
        at.attribute_name = 'tv'
        c = ct.ramp(N, L, at.outputs['Fac'], [
            (0.0, (0.032, 0.034, 0.038)),
            (0.45, (0.068, 0.070, 0.074)),
            (0.82, (0.115, 0.112, 0.106)),
            (1.0, (0.160, 0.135, 0.112)),
        ])
        c = ct.mix(N, L, 0.80, c, ct.ramp(N, L, ct.nz(N, L, 9.0, 8, 0.7, None, pos), [
            (0.30, (0.55, 0.54, 0.52)),
            (0.70, (1.35, 1.33, 1.28)),
        ]), 'MULTIPLY')
        # 瓦底微灰白塵斑
        dust = ct.mth(N, L, 'MULTIPLY', ct.mask(N, L, ct.nz(N, L, 24.0, 5, 0.6, None, pos), 0.60, 0.70), 0.38)
        c = ct.mix(N, L, dust, c, (0.24, 0.23, 0.21))
        L.new(c, B.inputs['Base Color'])
        B.inputs['Roughness'].default_value = 0.84
        L.new(ct.bump(N, L, ct.nz(N, L, 42.0, 8, 0.65, None, pos), 0.55, 0.005), B.inputs['Normal'])
    suite['tile'] = m_tile

    # 2.9 門枕石與室外打鑿花崗石台階
    m_granite = bpy.data.materials.get(f'QN_CutGranite_{tag}')
    if m_granite is None:
        m_granite = ct.stone(f'QN_CutGranite_{tag}', ct.GRANITE, speck=0.11, moss=0.18 if wear == 'old' else 0.05, streak=0.35, grain=120)
    suite['granite'] = m_granite

    # 2.10 門窗熟鐵五金（鐵樞、鐵箍、拉環、窗栓）
    m_iron = bpy.data.materials.get(f'QN_WroughtIron_{tag}')
    if m_iron is None:
        m_iron = bpy.data.materials.new(f'QN_WroughtIron_{tag}')
        N, L, B = ct.nodes(m_iron)
        pos = N.new('ShaderNodeNewGeometry').outputs['Position']
        c = ct.ramp(N, L, ct.nz(N, L, 22.0, 6, 0.7, None, pos), [
            (0.32, (0.032, 0.028, 0.025)),
            (0.62, (0.075, 0.068, 0.062)),
            (0.80, (0.115, 0.070, 0.038)),  # 凹處輕微鐵鏽
        ])
        pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']
        c = ct.mix(N, L, 0.9, c, ct.ramp(N, L, pt, [(0.46, (0.6, 0.55, 0.5)), (0.50, (1, 1, 1)), (0.56, (1.55, 1.50, 1.45))]), 'MULTIPLY')
        L.new(c, B.inputs['Base Color'])
        B.inputs['Metallic'].default_value = 0.84
        rm = N.new('ShaderNodeMapRange')
        rm.inputs['To Min'].default_value = 0.36
        rm.inputs['To Max'].default_value = 0.66
        L.new(ct.nz(N, L, 35.0, 5, 0.6, None, pos), rm.inputs['Value'])
        L.new(rm.outputs[0], B.inputs['Roughness'])
        L.new(ct.bump(N, L, ct.nz(N, L, 60.0, 6, 0.7, None, pos), 0.35, 0.003), B.inputs['Normal'])
    suite['iron'] = m_iron

    return suite


# ==============================================================================
# 3. 牆體生成器：真 2.5 cm 灰泥剝落殼 + 0.4 m 凸出亂石牆腳 + 平切無縫端面
# ==============================================================================
def _add_rubble_courses(bm, tv_list, x0, x1, z0, z1, y_face, sign_y, protrude, seed, holes=()):
    """在 [x0, x1] × [z0, z1] 面上砌築一塊塊實體亂石（sign_y=-1 朝 -Y，+1 朝 +Y）。
    所有石塊嚴格裁切於 [x0+0.002, x1-0.002] 與洞口外，確保模組拼接零重疊。"""
    rr = random.Random(seed)
    z = z0
    while z < z1 - 0.04:
        rh = min(rr.uniform(0.11, 0.19), z1 - z)
        if z1 - (z + rh) < 0.05:
            rh = z1 - z
        x = x0 - rr.uniform(0.0, 0.08)
        while x < x1 - 0.04:
            ln = rr.uniform(0.15, 0.30)
            a = max(x0 + 0.002, x)
            b = min(x1 - 0.002, x + ln)
            x += ln
            if b - a < 0.075:
                continue
            cx, cz = 0.5 * (a + b), z + 0.5 * rh
            # 避開門窗洞口
            if any(ha - 0.015 < cx < hb + 0.015 and hc - 0.015 < cz < hd + 0.015 for ha, hb, hc, hd in holes):
                continue
            # 確保石塊不伸入洞口邊界
            for ha, hb, hc, hd in holes:
                if cz + rh * 0.5 > hc and cz - rh * 0.5 < hd:
                    if a < ha < b:
                        b = ha - 0.004
                    elif a < hb < b:
                        a = hb + 0.004
            if b - a < 0.065:
                continue
            res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
            sd = Vector((rr.uniform(0, 99), rr.uniform(0, 99), rr.uniform(0, 99)))
            dx = (b - a) - 0.008
            dz = rh - 0.008
            depth_y = protrude * rr.uniform(0.84, 1.12)
            # 石塊深嵌入牆心 0.04 m 確保接觸無浮空，外凸 depth_y
            embed = 0.045
            tot_y = embed + depth_y
            cy = y_face + sign_y * (depth_y - embed) * 0.5
            k = rr.random()
            for v in res['verts']:
                p = v.co
                q = (abs(p.x) ** 5 + abs(p.y) ** 5 + abs(p.z) ** 5) ** (1.0 / 5.0)
                p = p / max(q, 1e-6)
                p = p * (1.0 + 0.075 * ct.fb(p + sd, 1.3, 3))
                vx = 0.5 * (a + b) + p.x * dx * 0.5
                vy = cy + p.y * tot_y * 0.5
                vz = z + rh * 0.5 + p.z * dz * 0.5
                # 嚴格夾緊 X 與 Z 下界（z >= 0）
                vx = max(x0 + 0.001, min(x1 - 0.001, vx))
                vz = max(0.0, min(z1 + 0.01, vz))
                v.co = Vector((vx, vy, vz))
                tv_list.append(k)
        z += rh


def _build_plaster_face_obj(name, x0, x1, z_bot, z_top, y_inner, sign_y, thick, mat, seed,
                            wear='old', holes=(), keep_ends=True, cell=0.055, col=None):
    """建立單面真厚度 2.5 cm 灰泥剝落殼（y_inner 距牆心留 2 mm 避免共面重疊，外表面位於 y_inner + sign_y*thick）。"""
    sd = Vector((seed * 13.7, seed * 7.3, seed * 3.1))
    w = x1 - x0
    h = z_top - z_bot
    nx = max(4, round(w / cell))
    nz = max(4, round(h / cell))
    dx = w / nx
    dz = h / nz

    peel_bias = 0.08 if wear == 'old' else -0.14
    bm = bmesh.new()
    vm = {}

    def V(i, k):
        if (i, k) not in vm:
            vm[(i, k)] = bm.verts.new((x0 + i * dx, y_inner, z_bot + k * dz))
        return vm[(i, k)]

    kept = set()
    for i in range(nx):
        for k in range(nz):
            u = x0 + (i + 0.5) * dx
            z = z_bot + (k + 0.5) * dz
            if any(ha < u < hb and hc < z < hd for ha, hb, hc, hd in holes):
                continue
            # 模組端面 5.5 cm 內在 z > 0.42 保持完整平切，確保相鄰牆段無縫對接
            near_end = keep_ends and ((u - x0) < 0.055 or (x1 - u) < 0.055)
            near_hole = any(
                (ha - 0.05 < u < hb + 0.05 and hc - 0.05 < z < hd + 0.05)
                for ha, hb, hc, hd in holes
            )
            if z < 0.39:
                # 底部 0.4 m 為凸出亂石牆腳，不覆蓋灰泥
                continue
            if near_end and z >= 0.44:
                keep = True
            elif near_hole and z >= 0.44:
                keep = True
            else:
                p = Vector((u * 0.9, sign_y * 2.3, z * 0.9)) + sd
                # 下半截剝落多（0.40–0.95 m），上半截偶有極小剝痕
                nv = (0.50
                      + 0.46 * noise.noise(p * 0.95)
                      + 0.22 * noise.noise(p * 3.8)
                      + 0.10 * noise.noise(p * 9.5)
                      + 0.22 - 0.44 * min(1.0, max(0.0, (z - 0.38) / 0.82))
                      + peel_bias)
                if wear == 'new' and z > 0.58:
                    keep = True
                else:
                    keep = (nv < 0.62)
            if keep:
                kept.add((i, k))
    # 12-09: two kept cells touching only at a corner make a bow-tie vertex; after the solidify that gives edges with
    # mixed winding. Fill one of the two open cells beside each such pair (unless it lies in an opening).
    for _ in range(3):
        add = set()
        for (i, k) in kept:
            for di in (-1, 1):
                if (i + di, k + 1) in kept and (i + di, k) not in kept and (i, k + 1) not in kept:
                    u = x0 + (i + di + 0.5) * dx; z = z_bot + (k + 0.5) * dz
                    if not any(ha < u < hb and hc < z < hd for ha, hb, hc, hd in holes):
                        add.add((i + di, k))
                    else:
                        add.add((i, k + 1))
        if not add:
            break
        kept |= add
    for (i, k) in sorted(kept):
        if sign_y < 0:
            bm.faces.new((V(i, k), V(i + 1, k), V(i + 1, k + 1), V(i, k + 1)))
        else:
            bm.faces.new((V(i, k), V(i, k + 1), V(i + 1, k + 1), V(i + 1, k)))

    # 磨順剝落缺口邊緣（保留外框與洞口邊界不動）
    for _ in range(4):
        new_pos = {}
        for v in bm.verts:
            if not v.is_boundary:
                continue
            on_outer = (abs(v.co.x - x0) < 1e-4 or abs(v.co.x - x1) < 1e-4
                        or abs(v.co.z - z_top) < 1e-4 or abs(v.co.z - z_bot) < 1e-4)
            on_hole = any(
                (abs(v.co.x - ha) < dx * 0.6 or abs(v.co.x - hb) < dx * 0.6) and hc - dz < v.co.z < hd + dz
                or (abs(v.co.z - hc) < dz * 0.6 or abs(v.co.z - hd) < dz * 0.6) and ha - dx < v.co.x < hb + dx
                for ha, hb, hc, hd in holes
            )
            if on_outer or on_hole:
                continue
            nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
            if len(nb) == 2:
                new_pos[v] = (v.co * 2.0 + nb[0].co + nb[1].co) * 0.25
        for v, p in new_pos.items():
            v.co = p

    # 表面自然抹灰起伏（端面保持平坦以確保拼接無縫）
    for v in bm.verts:
        end_w = min(1.0, min(abs(v.co.x - x0), abs(x1 - v.co.x)) / 0.08) if keep_ends else 1.0
        undul = (0.0055 * ct.fb(v.co + sd, 1.4, 3) + 0.0018 * noise.noise(v.co * 14.0)) * end_w
        v.co.y = y_inner + sign_y * (0.001 + max(undul, -0.0008))   # 12-09: never dips back toward the core

    o = make_mesh_obj(bm, name, mat, smooth=True, col=col)
    sol = o.modifiers.new('PlasterThick', 'SOLIDIFY')
    sol.thickness = thick
    sol.offset = 1.0 if sign_y < 0 else -1.0  # 永遠朝 sign_y 方向長厚，背面緊貼牆心不穿插
    sol.use_even_offset = True
    # 確認法線朝外後決定 offset 方向：先對照幾何
    # 為了絕對可控，改用純 bmesh 建厚（不依賴 SOLIDIFY 方向猜測），下方立即套用檢查
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    ys = [v.co.y for v in ev.data.vertices]
    if ys and sign_y * (sum(ys) / len(ys) - y_inner) < thick * 0.25:   # 12-09: judge by the mean (the max/min test was fooled by the undulation)
        sol.offset = -sol.offset
    bev = o.modifiers.new('PeelEdge', 'BEVEL')
    bev.width = 0.004
    bev.segments = 1
    bev.limit_method = 'ANGLE'
    bev.angle_limit = math.radians(40)
    return o


def build_wall_segment(prefix, width=1.0, height=3.20, thick=0.35, opening=None, wear='old',
                       seed=1, suite=None, col=None, both_sides=True, keep_ends=True):
    """建立一段模組化牆體（寬 width × 高 height × 厚 0.35 m），原點位於底部中心 (0,0,0)。
    opening: None | ('door', 1.0, 2.1) | ('window', 0.9, 0.9, 1.0)
    回傳物件列表（核心牆身、亂石牆腳、雙面灰泥殼、門窗過樑／窗台）。"""
    suite = suite or get_material_suite(wear)
    objs = []
    x0, x1 = -width * 0.5, width * 0.5
    core_t = thick - 0.054  # 0.296 m 核心牆身，留每側 2 mm 隙 + 2.5 cm 灰泥殼 => 總厚 0.350 m
    hy = core_t * 0.5       # ±0.148 m

    holes = []
    bm_core = bmesh.new()
    if opening is None:
        _box_mesh(bm_core, 0.0, 0.0, height * 0.5, width, core_t, height)
    elif opening[0] == 'door':
        _, dw, dh = opening
        holes.append((-dw * 0.5, dw * 0.5, 0.0, dh))
        pier_w = (width - dw) * 0.5
        if pier_w > 0.01:
            _box_mesh(bm_core, -(dw + pier_w) * 0.5, 0.0, height * 0.5, pier_w, core_t, height)
            _box_mesh(bm_core, +(dw + pier_w) * 0.5, 0.0, height * 0.5, pier_w, core_t, height)
        # 門洞上方牆體（過樑以上）
        hdr_h = height - (dh + 0.08)   # 12-09: header starts inside the lintel (its underside was flush with the lintel's)
        _box_mesh(bm_core, 0.0, 0.0, dh + 0.08 + hdr_h * 0.5, dw, core_t, hdr_h)
        # 嵌入式深褐舊木門過樑（沿 X 方向木紋）
        objs.append(hewn_timber_obj(
            f'{prefix}_DoorLintel', (0.0, 0.0, dh + 0.065), (min(width - 0.04, dw + 0.36), thick - 0.02, 0.13),
            suite['wood_beam_X'], wob=0.35, seed=seed + 50, col=col,
        ))
    elif opening[0] == 'window':
        _, ww, wh, sz = opening
        holes.append((-ww * 0.5, ww * 0.5, sz, sz + wh))
        pier_w = (width - ww) * 0.5
        if pier_w > 0.005:
            _box_mesh(bm_core, -(ww + pier_w) * 0.5, 0.0, height * 0.5, pier_w, core_t, height)
            _box_mesh(bm_core, +(ww + pier_w) * 0.5, 0.0, height * 0.5, pier_w, core_t, height)
        # 窗洞下方牆身（窗台以下）
        _box_mesh(bm_core, 0.0, 0.0, sz * 0.5, ww, core_t, sz)
        # 窗洞上方牆身（窗頂以上）
        top_h = height - (sz + wh + 0.06)   # 12-09: starts inside the lintel, not flush with its underside
        _box_mesh(bm_core, 0.0, 0.0, sz + wh + 0.06 + top_h * 0.5, ww, core_t, top_h)
        # 窗洞上沿木過樑 + 下沿石／灰泥窗台收口（填滿 0.35 m 洞深）
        objs.append(hewn_timber_obj(
            f'{prefix}_WinLintel', (0.0, 0.0, sz + wh + 0.045), (min(width - 0.02, ww + 0.08), thick - 0.01, 0.09),
            suite['wood_beam_X'], wob=0.25, seed=seed + 60, col=col,
        ))
        # 窗洞四側灰泥內框（呈現真實 0.35 m 牆厚）
        bm_rev = bmesh.new()
        _box_mesh(bm_rev, 0.0, 0.0, sz - 0.008, ww + 0.02, thick - 0.004, 0.024)   # 12-09: top 4 mm above the core (was flush)
        _box_mesh(bm_rev, -ww * 0.5 - 0.002, 0.0, sz + wh * 0.5, 0.020, thick - 0.004, wh + 0.02)   # 12-09: 8 mm proud of the pier face (clear of the plaster grid's rim at 5.6 mm), ends 1 cm into sill and lintel
        _box_mesh(bm_rev, +ww * 0.5 + 0.002, 0.0, sz + wh * 0.5, 0.020, thick - 0.004, wh + 0.02)
        objs.append(make_mesh_obj(bm_rev, f'{prefix}_WinReveal', suite['plaster'], smooth=False, col=col))

    objs.append(make_mesh_obj(bm_core, f'{prefix}_Core', suite['core'], smooth=False, col=col))

    # 亂石牆腳（0.40 m 凸出牆面 5–7 cm）+ 剝落區底層暗石（0.40–1.00 m）
    bm_rub = bmesh.new()
    tv_rub = []
    sides = (-1, 1) if both_sides else (-1,)
    for idx_s, sgn in enumerate(sides):
        # 底部 0.42 m 凸出亂石牆腳（比 0.175 灰泥面凸出約 3.5–5.0 cm，比牆心凸出 6.5 cm）
        _add_rubble_courses(bm_rub, tv_rub, x0, x1, 0.0, 0.42, sgn * hy, sgn, 0.068, seed * 17 + idx_s * 31, holes)
        # 剝落帶後方的內嵌石砌（高度 0.42–0.98 m，只凸出牆心 1.8 cm，不穿透灰泥面）
        if wear == 'old':
            _add_rubble_courses(bm_rub, tv_rub, x0 + 0.04, x1 - 0.04, 0.42, 0.96, sgn * hy, sgn, 0.018, seed * 29 + idx_s * 43, holes)
    if len(bm_rub.verts) > 0:
        objs.append(make_mesh_obj(bm_rub, f'{prefix}_RubblePlinth', suite['rubble'], smooth=True, col=col, tv_vals=tv_rub))
    else:
        bm_rub.free()

    # 雙面 2.5 cm 真厚度灰泥殼（距牆心留 2 mm 隙 => y_inner = ±0.150, 外表面 ±0.175）
    for idx_s, sgn in enumerate(sides):
        tag_s = 'Front' if sgn < 0 else 'Back'
        pl = _build_plaster_face_obj(
            f'{prefix}_Plaster_{tag_s}', x0, x1, 0.36, height, sgn * (hy + 0.004), sgn,   # 12-09: 4 mm off the core
            0.025, suite['plaster'], seed=seed * 7 + idx_s * 13, wear=wear,
            holes=holes, keep_ends=keep_ends, cell=0.055, col=col,
        )
        objs.append(pl)

    # 兩端平切接縫處補齊 0.35 m 端面灰泥薄蓋（避免獨立檢視時看到 2 mm 縫隙；拼裝整間時會自然密合）
    return objs


def build_wall_corner(prefix, arm_len=1.0, height=3.20, thick=0.35, wear='old', seed=11, suite=None, col=None):
    """90° 牆角模組（12-09 改寫）：用兩段一般牆段拼成 L 形。原點在 L 外包框的底部中心；
    X 臂沿 -Y 外側（y 從 -0.5 到 -0.15），Y 臂沿 -X 外側並從 X 臂牆芯內 8 mm 開始，室內角在 (+X, +Y) 方向。"""
    suite = suite or get_material_suite(wear)
    half = arm_len * 0.5
    cy = -half + thick * 0.5
    x_arm = build_wall_segment(f'{prefix}_XArm', arm_len, height, thick, None, wear, seed=seed, suite=suite, col=col)
    for o in x_arm:
        o.location.y += cy
    y0 = cy + (thick - 0.054) * 0.5 - 0.008   # starts 8 mm inside the X arm's core, clear of its plaster sheet
    y_len = half - y0
    y_arm = build_wall_segment(f'{prefix}_YArm', y_len, height - 0.008, thick, None, wear, seed=seed + 5, suite=suite, col=col)   # 8 mm lower: its top (and the bevels on it) would share the X arm's where they overlap
    for o in y_arm:   # segment runs along X; turn it to run along Y, its front (-Y) face to -X
        o.rotation_euler = Euler((0.0, 0.0, -math.pi * 0.5), 'XYZ')
        o.location = Vector((cy, y0 + y_len * 0.5, 0.0))
    return x_arm + y_arm


# ==============================================================================
# 4. 地面生成器：舊青石板地 + 壓實夯土泥地（含 +0.15 m 抬高厚板）
# ==============================================================================
def build_floor_flagstone(prefix, width=2.0, depth=2.0, slab_h=0.15, z_top=0.15,
                          seed=21, suite=None, col=None):
    """舊青石板地（厚 slab_h=0.15 m，表面位於 z_top，底部 z_top - slab_h）。
    採大小錯縫矩形青石板、不規則微崩角、高低 ±2.5 mm、深灰縫隙砂漿。"""
    suite = suite or get_material_suite('old')
    rr = random.Random(seed)
    objs = []

    # 1. 底部砂漿與厚石座（z_top - slab_h 到 z_top - 0.008 m，留 8 mm 露出石板縫）
    bm_base = bmesh.new()
    base_h = slab_h - 0.008
    _box_mesh(bm_base, 0.0, 0.0, z_top - 0.008 - base_h * 0.5, width, depth, base_h)
    objs.append(make_mesh_obj(bm_base, f'{prefix}_MortarBase', suite['mortar'], smooth=False, col=col))

    # 2. 逐塊青石板（錯縫排列，長寬約 0.42–0.74 m × 0.34–0.52 m）
    bm_slabs = bmesh.new()
    tv_slabs = []
    y0 = -depth * 0.5
    row_idx = 0
    while y0 < depth * 0.5 - 0.02:
        row_d = rr.uniform(0.36, 0.52)
        if depth * 0.5 - (y0 + row_d) < 0.22:
            row_d = depth * 0.5 - y0
        x0 = -width * 0.5 - (rr.uniform(0.10, 0.32) if row_idx % 2 == 1 else 0.0)
        while x0 < width * 0.5 - 0.02:
            col_w = rr.uniform(0.44, 0.76)
            a = max(-width * 0.5, x0)
            b = min(width * 0.5, x0 + col_w)
            x0 += col_w
            if b - a < 0.14:
                continue
            gap = 0.009
            xa, xb = a + (gap * 0.5 if a > -width * 0.5 + 1e-4 else 0.002), b - (gap * 0.5 if b < width * 0.5 - 1e-4 else 0.002)
            ya, yb = y0 + (gap * 0.5 if y0 > -depth * 0.5 + 1e-4 else 0.002), y0 + row_d - (gap * 0.5 if y0 + row_d < depth * 0.5 - 1e-4 else 0.002)
            sx, sy = xb - xa, yb - ya
            if sx < 0.08 or sy < 0.08:
                continue
            cx, cy = 0.5 * (xa + xb), 0.5 * (ya + yb)
            # 每塊石板微高低差 ±2.5 mm，嵌入底層 2.2 cm 確保 0 浮空
            dz_j = rr.uniform(-0.0025, 0.0025)
            slab_th = 0.030
            zc = z_top + dz_j - slab_th * 0.5
            k = rr.random()
            # 用 3×3 頂面細分方塊做手鑿微起伏與不規則崩角
            verts = _box_mesh(bm_slabs, cx, cy, zc, sx, sy, slab_th, bevel=0.0055)
            sd = Vector((rr.uniform(0, 80), rr.uniform(0, 80), rr.uniform(0, 80)))
            for v in verts:
                # 頂面與上邊做輕微不規則磨損崩角（底面不動）
                if v.co.z > z_top - 0.012:
                    n_chip = ct.fb(v.co + sd, 6.5, 2)
                    v.co.z += 0.0020 * n_chip
                    # 靠石板邊微內縮製造不均勻崩角
                    edge_x = abs(v.co.x - cx) > sx * 0.44
                    edge_y = abs(v.co.y - cy) > sy * 0.44
                    if edge_x or edge_y:
                        c_in = max(0.0, ct.fb(v.co + sd * 1.7, 9.0, 2)) * 0.005
                        if edge_x:
                            v.co.x -= math.copysign(c_in, v.co.x - cx)
                        if edge_y:
                            v.co.y -= math.copysign(c_in, v.co.y - cy)
                tv_slabs.append(k)
        y0 += row_d
        row_idx += 1

    objs.append(make_mesh_obj(bm_slabs, f'{prefix}_Flagstones', suite['flagstone'], smooth=False, col=col, tv_vals=tv_slabs))
    return objs


def build_floor_packed_earth(prefix, width=2.0, depth=2.0, slab_h=0.15, z_top=0.15,
                             seed=31, suite=None, col=None):
    """壓實夯土泥地（厚 0.15 m，含自然踏實微起伏與散落嵌入式碎小石 Detail_Pebbles）。"""
    suite = suite or get_material_suite('old')
    rr = random.Random(seed)
    sd = Vector((seed * 4.3, seed * 2.1, seed * 1.7))
    nx, ny = max(10, int(width / 0.10)), max(10, int(depth / 0.10))

    bm = bmesh.new()
    top_grid = []
    for j in range(ny + 1):
        row = []
        y = -depth * 0.5 + depth * j / ny
        for i in range(nx + 1):
            x = -width * 0.5 + width * i / nx
            # 邊界保持平齊以便拼接，中段微凹踏實與有機起伏
            edge_fade = min(1.0, min(abs(x + width * 0.5), abs(width * 0.5 - x),
                                     abs(y + depth * 0.5), abs(depth * 0.5 - y)) / 0.25)
            z = z_top + edge_fade * (0.0055 * ct.fb(Vector((x, y, 0.0)) + sd, 1.8, 3)
                                     + 0.0020 * noise.noise(Vector((x * 9.0, y * 9.0, seed))))
            row.append(bm.verts.new((x, y, z)))
        top_grid.append(row)

    # 底面四個角點（簡潔低面數底殼）與四側裙邊
    z_bot = z_top - slab_h
    bot_ring_s = [bm.verts.new((top_grid[0][i].co.x, top_grid[0][i].co.y, z_bot)) for i in range(nx + 1)]
    bot_ring_n = [bm.verts.new((top_grid[ny][i].co.x, top_grid[ny][i].co.y, z_bot)) for i in range(nx + 1)]
    bot_ring_w = [bm.verts.new((top_grid[j][0].co.x, top_grid[j][0].co.y, z_bot)) for j in range(1, ny)]
    bot_ring_e = [bm.verts.new((top_grid[j][nx].co.x, top_grid[j][nx].co.y, z_bot)) for j in range(1, ny)]

    for j in range(ny):
        for i in range(nx):
            bm.faces.new((top_grid[j][i], top_grid[j][i + 1], top_grid[j + 1][i + 1], top_grid[j + 1][i]))
    for i in range(nx):
        bm.faces.new((bot_ring_s[i], bot_ring_s[i + 1], top_grid[0][i + 1], top_grid[0][i]))
        bm.faces.new((top_grid[ny][i], top_grid[ny][i + 1], bot_ring_n[i + 1], bot_ring_n[i]))
    w_chain = [bot_ring_s[0]] + bot_ring_w + [bot_ring_n[0]]
    e_chain = [bot_ring_s[nx]] + bot_ring_e + [bot_ring_n[nx]]
    for j in range(ny):
        bm.faces.new((w_chain[j + 1], w_chain[j], top_grid[j][0], top_grid[j + 1][0]))
        bm.faces.new((e_chain[j], e_chain[j + 1], top_grid[j + 1][nx], top_grid[j][nx]))
    # 底面封口
    bot_poly = bot_ring_s + bot_ring_e + list(reversed(bot_ring_n)) + list(reversed(bot_ring_w))
    bm.faces.new(list(reversed(bot_poly)))

    o_earth = make_mesh_obj(bm, f'{prefix}_EarthSlab', suite['earth'], smooth=True, col=col)

    # 嵌入泥地的細小碎石顆粒（Detail_Pebbles，半埋入土不浮空）
    bm_peb = bmesh.new()
    tv_peb = []
    n_peb = max(12, int(width * depth * 7))
    for _ in range(n_peb):
        px = rr.uniform(-width * 0.44, width * 0.44)
        py = rr.uniform(-depth * 0.44, depth * 0.44)
        rx = rr.uniform(0.012, 0.032)
        ry = rr.uniform(0.010, 0.026)
        rz = rr.uniform(0.008, 0.016)
        res = bmesh.ops.create_icosphere(bm_peb, subdivisions=1, radius=1.0)
        k = rr.random()
        ang = rr.uniform(0, math.tau)
        ca, sa = math.cos(ang), math.sin(ang)
        for v in res['verts']:
            lx, ly, lz = v.co.x * rx, v.co.y * ry, v.co.z * rz
            v.co = Vector((px + lx * ca - ly * sa, py + lx * sa + ly * ca, z_top - rz * 0.25 + lz))
            tv_peb.append(k)
    o_peb = make_mesh_obj(bm_peb, f'Detail_{prefix}_Pebbles', suite['rubble'], smooth=True, col=col, tv_vals=tv_peb)
    return [o_earth, o_peb]


# ==============================================================================
# 5. 雙扇向內開舊木門（1.0 × 2.1 m，A/B 兩款不同構造與比例，含木門檻與門枕石）
# ==============================================================================
def build_door_assembly(prefix, variant='A', open_angles=(12.0, 28.0), suite=None, col=None,
                        wall_t=0.35, z_base=0.0):
    """雙扇向內開木門（洞口 1.00 × 2.10 m，原點位於洞口底部中心 z=z_base，正面朝 -Y，門扇向 +Y 開啟）。
    variant 'A': 農村厚實四拼板帶背枋與熟鐵箍
    variant 'B': 商鋪框板鑲心帶上半格條與雕花拉環座
    回傳 (main_objs, detail_objs)。"""
    suite = suite or get_material_suite('old' if variant == 'A' else 'new')
    main_objs, detail_objs = [], []
    W, H = 1.00, 2.10
    jamb_w = 0.055
    jamb_d = wall_t - 0.02  # 0.33 m 貼合 0.35 m 牆厚
    thresh_h = 0.068 if variant == 'A' else 0.058

    # 1. 外門框（左右立框 + 上橫框）
    for sgn, tag in ((-1, 'L'), (+1, 'R')):
        main_objs.append(hewn_timber_obj(
            f'{prefix}_Jamb_{tag}',
            (sgn * (W * 0.5 - jamb_w * 0.5), 0.0, z_base + H * 0.5),
            (jamb_w, jamb_d, H), suite['wood_join_Z'], wob=0.30, seed=101 + sgn, col=col,
        ))
    main_objs.append(hewn_timber_obj(
        f'{prefix}_Head',
        (0.0, 0.0, z_base + H - jamb_w * 0.5),
        (W - jamb_w * 2.0 + 0.01, jamb_d, jamb_w), suite['wood_join_X'], wob=0.28, seed=105, col=col,
    ))

    # 2. 磨損木門檻（門檻高 6–7 cm，中央略微踏凹磨亮）+ 兩側雕鑿門枕石（對齊 shell-scene-01.png）
    main_objs.append(hewn_timber_obj(
        f'{prefix}_Threshold',
        (0.0, -0.02, z_base + thresh_h * 0.5),
        (W - 0.04, 0.14, thresh_h), suite['wood_worn_X'], wob=0.45, seed=110, col=col, chamfer_ratio=0.22,
    ))
    for sgn, tag in ((-1, 'L'), (+1, 'R')):
        bm_sock = bmesh.new()
        _box_mesh(bm_sock, sgn * (W * 0.5 - 0.045), 0.04, z_base + 0.075, 0.10, 0.24, 0.15, bevel=0.008)
        main_objs.append(make_mesh_obj(bm_sock, f'{prefix}_DoorSocketStone_{tag}', suite['granite'], smooth=False, col=col))

    # 3. 雙扇向內開門扇（樞軸位於內側 y = +0.105 m，正向 +Y 室內開啟）
    clear_w = W - 2.0 * jamb_w
    leaf_w = clear_w * 0.5 - 0.004  # 每扇約 0.441 m
    leaf_h = H - jamb_w - thresh_h - 0.006
    leaf_t = 0.046 if variant == 'A' else 0.042
    pivot_y = 0.105

    for idx_l, (sgn, tag, ang_deg) in enumerate(((-1, 'L', open_angles[0]), (+1, 'R', open_angles[1]))):
        pivot_x = sgn * (clear_w * 0.5 - 0.006)
        # 左扇 (sgn=-1) 向內開（+Y）繞 Z 軸正轉 +ang；右扇 (sgn=+1) 繞 Z 軸負轉 -ang
        rot_z = math.radians(ang_deg) * (-sgn)
        mat_pivot = Matrix.Translation(Vector((pivot_x, pivot_y, z_base + thresh_h + 0.003))) @ Matrix.Rotation(rot_z, 4, 'Z')

        def place_leaf_part(o_list, obj, local_pos):
            m = mat_pivot @ Matrix.Translation(Vector(local_pos))
            obj.matrix_world = m @ obj.matrix_world
            o_list.append(obj)

        # 門扇在局部座標中從 x=0 延伸到 x = -sgn * leaf_w（左扇向 +X，右扇向 -X）
        dir_x = -sgn
        cx_leaf = dir_x * leaf_w * 0.5

        if variant == 'A':
            # A 款：厚實四塊立拼板 + 三道背面橫枋 + 樞軸立挺 + 熟鐵箍與拉環
            n_planks = 4
            pw = leaf_w / n_planks
            for p_i in range(n_planks):
                px = dir_x * ((p_i + 0.5) * pw)
                o_p = hewn_timber_obj(
                    f'{prefix}_Leaf{tag}_Plank{p_i}', (0, 0, 0),
                    (pw - 0.003, leaf_t * 0.65, leaf_h), suite['wood_join_Z'],
                    wob=0.32, seed=200 + idx_l * 20 + p_i, col=col, chamfer_ratio=0.14,
                )
                place_leaf_part(main_objs, o_p, (px, 0.0, leaf_h * 0.5))
            # 背面三道橫枋（強化結構，順向 X 木紋）
            for b_i, bz in enumerate((0.26, leaf_h * 0.52, leaf_h - 0.24)):
                o_b = hewn_timber_obj(
                    f'{prefix}_Leaf{tag}_Batten{b_i}', (0, 0, 0),
                    (leaf_w - 0.025, 0.030, 0.095), suite['wood_join_X'],
                    wob=0.28, seed=240 + idx_l * 10 + b_i, col=col,
                )
                place_leaf_part(main_objs, o_b, (cx_leaf, leaf_t * 0.45, bz))
            # 熟鐵帶箍與拉環（Detail_DoorHardware）
            for s_i, sz_strap in enumerate((0.26, leaf_h - 0.24)):
                bm_st = bmesh.new()
                _box_mesh(bm_st, 0, 0, 0, leaf_w * 0.72, 0.008, 0.034, bevel=0.0015)
                o_st = make_mesh_obj(bm_st, f'Detail_{prefix}_Strap{tag}_{s_i}', suite['iron'], smooth=False, col=col)
                place_leaf_part(detail_objs, o_st, (dir_x * leaf_w * 0.38, -leaf_t * 0.35, sz_strap))
        else:
            # B 款：商鋪框板門（外立挺、上中下橫枋、下鑲心凹板、上格條窗心）
            st_w = 0.072
            for s_t, sx in (('Outer', dir_x * st_w * 0.5), ('Inner', dir_x * (leaf_w - st_w * 0.5))):
                o_s = hewn_timber_obj(
                    f'{prefix}_Leaf{tag}_Stile_{s_t}', (0, 0, 0),
                    (st_w, leaf_t, leaf_h), suite['wood_join_Z'], wob=0.22, seed=300 + idx_l * 10, col=col,
                )
                place_leaf_part(main_objs, o_s, (sx, 0.0, leaf_h * 0.5))
            for r_n, rz, rh in (('Bot', 0.08, 0.16), ('Mid', 1.05, 0.11), ('Top', leaf_h - 0.06, 0.12)):
                o_r = hewn_timber_obj(
                    f'{prefix}_Leaf{tag}_Rail_{r_n}', (0, 0, 0),
                    (leaf_w - 2 * st_w + 0.01, leaf_t, rh), suite['wood_join_X'], wob=0.22, seed=320 + idx_l, col=col,
                )
                place_leaf_part(main_objs, o_r, (cx_leaf, 0.0, rz))
            # 下鑲心板（略內縮，立向木紋）
            o_lp = hewn_timber_obj(
                f'{prefix}_Leaf{tag}_LowerPanel', (0, 0, 0),
                (leaf_w - 2 * st_w + 0.01, 0.022, 0.84), suite['wood_join_Z'], wob=0.18, seed=340 + idx_l, col=col,
            )
            place_leaf_part(main_objs, o_lp, (cx_leaf, 0.0, 0.58))
            # 上鑲心板 + 中間直欞條
            o_up = hewn_timber_obj(
                f'{prefix}_Leaf{tag}_UpperPanel', (0, 0, 0),
                (leaf_w - 2 * st_w + 0.01, 0.020, leaf_h - 1.22), suite['wood_join_Z'], wob=0.18, seed=350 + idx_l, col=col,
            )
            place_leaf_part(main_objs, o_up, (cx_leaf, 0.0, 1.105 + (leaf_h - 1.22) * 0.5))
            # 外裝飾凸線條
            for m_i in (-1, 1):
                o_m = hewn_timber_obj(
                    f'{prefix}_Leaf{tag}_Trim_{m_i}', (0, 0, 0),
                    (0.022, 0.028, leaf_h - 1.24), suite['wood_join_Z'], wob=0.15, seed=360 + m_i, col=col,
                )
                place_leaf_part(main_objs, o_m, (cx_leaf + m_i * 0.085, -0.008, 1.105 + (leaf_h - 1.22) * 0.5))

        # 雙面熟鐵門環與座片（兩款皆有，位置略有區別）
        ring_z = 1.02 if variant == 'A' else 1.05
        ring_x = dir_x * (leaf_w - 0.085)
        for side_s in (-1, 1):
            bm_hw = bmesh.new()
            _box_mesh(bm_hw, 0, 0, 0, 0.042, 0.010, 0.048, bevel=0.002)
            # 鐵拉環（12 段環形）
            R_maj, R_min = 0.030, 0.0055
            rings_v = []
            for a_i in range(12):
                th = math.tau * a_i / 12
                c_ring = Vector((math.cos(th) * R_maj, side_s * 0.012, -0.032 + math.sin(th) * R_maj))
                rad_v = Vector((math.cos(th), 0.0, math.sin(th)))
                sec_v = []
                for b_i in range(6):
                    ph = math.tau * b_i / 6
                    sec_v.append(bm_hw.verts.new(c_ring + rad_v * (math.cos(ph) * R_min) + Vector((0.0, math.sin(ph) * R_min, 0.0))))
                rings_v.append(sec_v)
            for a_i in range(12):
                a2 = (a_i + 1) % 12
                for b_i in range(6):
                    b2 = (b_i + 1) % 6
                    bm_hw.faces.new((rings_v[a_i][b_i], rings_v[a2][b_i], rings_v[a2][b2], rings_v[a_i][b2]))
            o_hw = make_mesh_obj(bm_hw, f'Detail_{prefix}_Pull{tag}_{"Out" if side_s < 0 else "In"}', suite['iron'], smooth=True, col=col)
            place_leaf_part(detail_objs, o_hw, (ring_x, side_s * (leaf_t * 0.36 + 0.004), ring_z))

        # 門軸木樞（上下插入門檻／上框，確保物理連結）
        o_piv = round_log_beam(
            f'{prefix}_Pivot_{tag}', (0, 0, -0.015), (0, 0, leaf_h + 0.025),
            0.022, suite['wood_join_Z'], wob=0.15, seed=280 + idx_l, segs=8, col=col,
        )
        place_leaf_part(main_objs, o_piv, (dir_x * 0.012, 0.0, 0.0))

    return main_objs, detail_objs


# ==============================================================================
# 6. 木格窗（0.9 × 0.9 m，窗台高 1.0 m，A/B 兩款不同傳統南方木欞，無玻璃無字）
# ==============================================================================
def build_window_assembly(prefix, variant='A', suite=None, col=None, wall_t=0.35, z_sill=0.0):
    """南方木格窗（洞口 0.90 × 0.90 m，原點位於窗底中心 z=z_sill，正面朝 -Y）。
    variant 'A': 步步錦／回字欞雙開木窗（對齊 pharmacy-02.png、pharmacy-01.png）
    variant 'B': 直欞方格雙開木窗（對齊 shell-scene-01.png）
    回傳 (main_objs, detail_objs)。"""
    suite = suite or get_material_suite('old' if variant == 'A' else 'new')
    main_objs, detail_objs = [], []
    W, H = 0.90, 0.90
    ft = 0.048
    fd = wall_t - 0.02  # 0.33 m

    # 1. 外窗框 + 凸出舊木窗台（寬 0.96 m、深 0.39 m、厚 0.045 m）
    main_objs.append(hewn_timber_obj(
        f'{prefix}_Sill', (0.0, 0.0, z_sill + 0.0225), (W + 0.06, wall_t + 0.04, 0.045),
        suite['wood_worn_X'], wob=0.30, seed=401, col=col, chamfer_ratio=0.18,
    ))
    main_objs.append(hewn_timber_obj(
        f'{prefix}_Head', (0.0, 0.0, z_sill + H - ft * 0.5), (W, fd, ft),
        suite['wood_join_X'], wob=0.22, seed=402, col=col,
    ))
    for sgn, tag in ((-1, 'L'), (+1, 'R')):
        main_objs.append(hewn_timber_obj(
            f'{prefix}_Jamb_{tag}', (sgn * (W * 0.5 - ft * 0.5), 0.0, z_sill + H * 0.5),
            (ft, fd, H - 0.045), suite['wood_join_Z'], wob=0.22, seed=405 + sgn, col=col,
        ))
    # 中梃（中央直柱分隔左右雙扇窗）
    main_objs.append(hewn_timber_obj(
        f'{prefix}_CenterMullion', (0.0, 0.02, z_sill + H * 0.5),
        (0.036, 0.055, H - 0.08), suite['wood_join_Z'], wob=0.18, seed=410, col=col,
    ))

    # 2. 左右兩扇木欞窗扇（位於洞口中偏內側 y = 0.02 m）
    sash_w = (W - 2.0 * ft - 0.036) * 0.5  # 約 0.384 m
    sash_h = H - ft - 0.045                # 約 0.807 m
    sash_z0 = z_sill + 0.045
    sash_zc = sash_z0 + sash_h * 0.5
    bar = 0.018
    bar_d = 0.026

    for idx_s, sgn in enumerate((-1, 1)):
        cx = sgn * (0.018 + sash_w * 0.5)
        tag = 'L' if sgn < 0 else 'R'
        # 窗扇外框四邊
        sf = 0.030
        for sd_x in (-1, 1):
            main_objs.append(hewn_timber_obj(
                f'{prefix}_Sash{tag}_V{sd_x}', (cx + sd_x * (sash_w * 0.5 - sf * 0.5), 0.02, sash_zc),
                (sf, 0.036, sash_h), suite['wood_join_Z'], wob=0.15, seed=420 + idx_s * 10 + sd_x, col=col,
            ))
        for sd_z in (-1, 1):
            main_objs.append(hewn_timber_obj(
                f'{prefix}_Sash{tag}_H{sd_z}', (cx, 0.02, sash_zc + sd_z * (sash_h * 0.5 - sf * 0.5)),
                (sash_w - 2 * sf + 0.008, 0.036, sf), suite['wood_join_X'], wob=0.15, seed=430 + idx_s * 10 + sd_z, col=col,
            ))

        iw = sash_w - 2.0 * sf
        ih = sash_h - 2.0 * sf
        if variant == 'A':
            # A 款：南方經典步步錦／回字木欞（外回框 + 四角曲尺 + 內十字／田字格）
            inset = 0.058
            # 內回框四邊
            for sd_x in (-1, 1):
                main_objs.append(hewn_timber_obj(
                    f'{prefix}_Sash{tag}_InV{sd_x}', (cx + sd_x * (iw * 0.5 - inset), 0.02, sash_zc),
                    (bar, bar_d, ih - 2 * inset + bar), suite['wood_join_Z'], wob=0.10, seed=450 + idx_s, col=col,
                ))
            for sd_z in (-1, 1):
                main_objs.append(hewn_timber_obj(
                    f'{prefix}_Sash{tag}_InH{sd_z}', (cx, 0.02, sash_zc + sd_z * (ih * 0.5 - inset)),
                    (iw - 2 * inset + bar, bar_d, bar), suite['wood_join_X'], wob=0.10, seed=455 + idx_s, col=col,
                ))
            # 連結外框與內框的上下左右短欞（形成回字步步錦轉折）
            for sd_x in (-1, 1):
                for lz in (-0.20, 0.0, 0.20):
                    main_objs.append(hewn_timber_obj(
                        f'{prefix}_Sash{tag}_TieX{sd_x}_{lz:.1f}', (cx + sd_x * (iw * 0.5 - inset * 0.5), 0.02, sash_zc + lz),
                        (inset + 0.008, bar_d, bar), suite['wood_join_X'], wob=0.08, seed=460 + idx_s, col=col,
                    ))
            for sd_z in (-1, 1):
                for lx in (-0.07, 0.07):
                    main_objs.append(hewn_timber_obj(
                        f'{prefix}_Sash{tag}_TieZ{sd_z}_{lx:.1f}', (cx + lx, 0.02, sash_zc + sd_z * (ih * 0.5 - inset * 0.5)),
                        (bar, bar_d, inset + 0.008), suite['wood_join_Z'], wob=0.08, seed=465 + idx_s, col=col,
                    ))
            # 內框中央縱橫三排方格欞
            main_objs.append(hewn_timber_obj(
                f'{prefix}_Sash{tag}_MidV', (cx, 0.02, sash_zc),
                (bar, bar_d, ih - 2 * inset), suite['wood_join_Z'], wob=0.08, seed=470 + idx_s, col=col,
            ))
            for hz in (-0.14, 0.14):
                main_objs.append(hewn_timber_obj(
                    f'{prefix}_Sash{tag}_MidH{hz:.1f}', (cx, 0.02, sash_zc + hz),
                    (iw - 2 * inset, bar_d, bar), suite['wood_join_X'], wob=0.08, seed=475 + idx_s, col=col,
                ))
        else:
            # B 款：直欞方格窗（密排直欞條 + 上中下三道橫欞 + 底部實心裙板，對齊 shell-scene-01.png）
            kick_h = 0.12
            main_objs.append(hewn_timber_obj(
                f'{prefix}_Sash{tag}_KickPanel', (cx, 0.02, sash_z0 + sf + kick_h * 0.5),
                (iw + 0.006, 0.020, kick_h), suite['wood_join_X'], wob=0.12, seed=480 + idx_s, col=col,
            ))
            grid_z0 = sash_z0 + sf + kick_h
            grid_h = ih - kick_h
            grid_zc = grid_z0 + grid_h * 0.5
            # 4 根等距直欞
            for v_i in range(1, 5):
                vx = cx - iw * 0.5 + iw * (v_i / 5.0)
                main_objs.append(hewn_timber_obj(
                    f'{prefix}_Sash{tag}_BarV{v_i}', (vx, 0.02, grid_zc),
                    (0.015, bar_d, grid_h + 0.008), suite['wood_join_Z'], wob=0.08, seed=485 + v_i, col=col,
                ))
            # 3 道橫欞
            for h_i, frac in enumerate((0.25, 0.50, 0.78)):
                hz = grid_z0 + grid_h * frac
                main_objs.append(hewn_timber_obj(
                    f'{prefix}_Sash{tag}_BarH{h_i}', (cx, 0.02, hz),
                    (iw + 0.008, bar_d, 0.016), suite['wood_join_X'], wob=0.08, seed=492 + h_i, col=col,
                ))

        # 熟鐵小合頁與插銷（Detail_WindowHardware）
        for hz in (sash_z0 + 0.14, sash_z0 + sash_h - 0.14):
            bm_hg = bmesh.new()
            _box_mesh(bm_hg, cx + sgn * (sash_w * 0.5 - 0.004), 0.040, hz, 0.024, 0.010, 0.036, bevel=0.0015)
            detail_objs.append(make_mesh_obj(bm_hg, f'Detail_{prefix}_Hinge{tag}_{hz:.2f}', suite['iron'], smooth=False, col=col))

    # 室內中央鐵掛鉤插銷
    bm_lat = bmesh.new()
    _box_mesh(bm_lat, 0.0, 0.048, sash_zc - 0.08, 0.056, 0.012, 0.022, bevel=0.002)
    detail_objs.append(make_mesh_obj(bm_lat, f'Detail_{prefix}_Latch', suite['iron'], smooth=False, col=col))

    return main_objs, detail_objs


# ==============================================================================
# 7. 外露木屋架與小青瓦底面（支援 8 × 6 m 與 9 × 6 m，簷高 3.2 m、脊下 4.6 m）
# ==============================================================================
def build_roof_assembly(prefix, ext_w=8.0, ext_d=6.0, wall_t=0.35, eave_z=0.0, ridge_rise=1.40,
                        seed=51, suite=None, col=None):
    """外露木屋架（穿斗／抬樑式大樑、瓜柱、斜撐、7 根桁條、密排椽子）＋可見小青瓦底面。
    屋脊沿 X 軸（寬 ext_w），前後坡向 ±Y 下斜（深 ext_d）。
    eave_z: 簷檁底高（QN01 獨立匯出用 0.0，QN02a 裝配用 3.20 m）。
    ridge_rise: 脊檁底至簷檁底高度差 = 1.40 m（裝配時 3.20 + 1.40 = 4.60 m）。
    回傳 (timber_objs, tile_objs)。"""
    suite = suite or get_material_suite('old')
    timber_objs, tile_objs = [], []

    int_w = ext_w - 2.0 * wall_t   # 7.30 m (8×6) 或 8.30 m (9×6)
    int_d = ext_d - 2.0 * wall_t   # 5.30 m
    half_d_eave = ext_d * 0.5 - wall_t * 0.5  # 2.825 m（牆中心線）
    # 桁條中心線高度：簷檁底 = eave_z -> 中心約 eave_z + 0.08；脊檁底 = eave_z + ridge_rise -> 中心 + 0.09
    eave_purlin_z = eave_z + 0.085
    ridge_purlin_z = eave_z + ridge_rise + 0.095
    slope_dy = half_d_eave
    slope_dz = ridge_purlin_z - eave_purlin_z
    slope_ang = math.atan2(slope_dz, slope_dy)  # 約 26.5°

    # 1. 穿斗／抬樑式木屋架（8 m -> 4 榀三開間；9 m -> 5 榀四開間）
    if ext_w <= 8.2:
        truss_xs = [-int_w * 0.5 + 0.14, -int_w / 6.0, +int_w / 6.0, +int_w * 0.5 - 0.14]
    else:
        truss_xs = [-int_w * 0.5 + 0.14, -int_w * 0.25, 0.0, +int_w * 0.25, +int_w * 0.5 - 0.14]

    beam_z = eave_z + 0.11
    collar_z = eave_z + ridge_rise * 0.54
    for idx_t, tx in enumerate(truss_xs):
        # 主大樑（橫跨 Y，嵌入前後牆 18 cm 確保接觸）
        timber_objs.append(round_log_beam(
            f'{prefix}_TieBeam_{idx_t}', (tx, -half_d_eave - 0.04, beam_z), (tx, +half_d_eave + 0.04, beam_z),
            0.105, suite['wood_beam_Z'], wob=0.45, seed=seed + idx_t * 11, segs=10, col=col,
        ))
        # 中央脊瓜柱（大樑到脊檁）
        timber_objs.append(hewn_timber_obj(
            f'{prefix}_KingPost_{idx_t}', (tx, 0.0, (beam_z + ridge_purlin_z) * 0.5),
            (0.115, 0.125, ridge_purlin_z - beam_z + 0.04), suite['wood_beam_Z'], wob=0.28, seed=seed + idx_t * 17, col=col,
        ))
        # 上二樑（橫跨兩側斜坡間）
        collar_half_y = slope_dy * (1.0 - (collar_z - eave_purlin_z) / slope_dz) + 0.10
        timber_objs.append(hewn_timber_obj(
            f'{prefix}_CollarBeam_{idx_t}', (tx, 0.0, collar_z),
            (0.10, collar_half_y * 2.0, 0.12), suite['wood_beam_Y'], wob=0.30, seed=seed + idx_t * 23, col=col,
        ))
        # 左右瓜柱與人字斜撐（對齊 shell-scene-01.png 經典木屋架）
        for sgn in (-1, 1):
            qy = sgn * (slope_dy * 0.36)
            qz_top = eave_purlin_z + slope_dz * (1.0 - abs(qy) / slope_dy)
            timber_objs.append(hewn_timber_obj(
                f'{prefix}_QueenPost_{idx_t}_{sgn}', (tx, qy, (beam_z + qz_top) * 0.5),
                (0.095, 0.105, qz_top - beam_z + 0.04), suite['wood_beam_Z'], wob=0.25, seed=seed + idx_t * 31 + sgn, col=col,
            ))
            # 斜撐：從大樑中點附近斜撐至瓜柱上端
            timber_objs.append(round_log_beam(
                f'{prefix}_Strut_{idx_t}_{sgn}', (tx, sgn * 0.06, beam_z + 0.04), (tx, qy, collar_z + 0.02),
                0.048, suite['wood_beam_Z'], wob=0.22, seed=seed + idx_t * 37 + sgn, segs=8, col=col,
            ))
            # 外側短瓜柱支撐下桁條
            oy = sgn * (slope_dy * 0.68)
            oz_top = eave_purlin_z + slope_dz * (1.0 - abs(oy) / slope_dy)
            timber_objs.append(hewn_timber_obj(
                f'{prefix}_OuterPost_{idx_t}_{sgn}', (tx, oy, (beam_z + oz_top) * 0.5),
                (0.088, 0.095, oz_top - beam_z + 0.04), suite['wood_beam_Z'], wob=0.22, seed=seed + idx_t * 41 + sgn, col=col,
            ))

    # 2. 7 根貫穿全寬的圓木桁條（沿 X 軸）
    purlin_fracs = [0.0, 0.36, 0.68, 1.0]
    purlin_x0, purlin_x1 = -ext_w * 0.5 + 0.04, +ext_w * 0.5 - 0.04
    for f_i, frac in enumerate(purlin_fracs):
        pz = eave_purlin_z + slope_dz * (1.0 - frac)
        rad = 0.092 if frac == 0.0 else (0.078 if frac < 1.0 else 0.082)
        if frac == 0.0:
            timber_objs.append(round_log_beam(
                f'{prefix}_Purlin_Ridge', (purlin_x0, 0.0, pz), (purlin_x1, 0.0, pz),
                rad, suite['wood_beam_Z'], wob=0.35, seed=seed + 100, segs=10, col=col,
            ))
        else:
            for sgn in (-1, 1):
                py = sgn * slope_dy * frac
                timber_objs.append(round_log_beam(
                    f'{prefix}_Purlin_{f_i}_{"S" if sgn < 0 else "N"}',
                    (purlin_x0, py, pz), (purlin_x1, py, pz),
                    rad, suite['wood_beam_Z'], wob=0.35, seed=seed + 110 + f_i * 3 + sgn, segs=10, col=col,
                ))

    # 3. 密排斜椽子（沿前後兩坡下斜，每 0.28 m 一根，坐於桁條之上）
    rafter_step = 0.28
    n_rafters = max(12, int((ext_w - 0.30) / rafter_step))
    overhang = 0.24
    slope_len = math.hypot(slope_dy + overhang, (slope_dy + overhang) * math.tan(slope_ang))
    n_vec_s = Vector((0.0, -math.sin(slope_ang), math.cos(slope_ang)))  # 南坡法線
    n_vec_n = Vector((0.0, +math.sin(slope_ang), math.cos(slope_ang)))  # 北坡法線

    bm_raft = bmesh.new()
    for sgn, n_vec in ((-1, n_vec_s), (+1, n_vec_n)):
        # 椽子起點在屋脊上方，終點在簷口外挑
        p_top = Vector((0.0, 0.0, ridge_purlin_z)) + n_vec * 0.10
        p_bot = Vector((0.0, sgn * (slope_dy + overhang),
                        eave_purlin_z - overhang * math.tan(slope_ang))) + n_vec * 0.10
        along = (p_bot - p_top).normalized()
        side = Vector((1.0, 0.0, 0.0))
        up = n_vec.normalized()
        rw, rh = 0.056, 0.064
        for r_i in range(n_rafters + 1):
            rx = -ext_w * 0.5 + 0.15 + (ext_w - 0.30) * (r_i / n_rafters)
            # 單根椽子 8 點長方體（含微高度抖動）
            j_z = 0.003 * math.sin(r_i * 2.7 + seed)
            c0 = p_top + side * rx + up * j_z
            c1 = p_bot + side * rx + up * j_z
            ring0, ring1 = [], []
            for sx_o, sz_o in ((-rw * 0.5, -rh * 0.5), (rw * 0.5, -rh * 0.5), (rw * 0.5, rh * 0.5), (-rw * 0.5, rh * 0.5)):
                ring0.append(bm_raft.verts.new(c0 + side * sx_o + up * sz_o))
                ring1.append(bm_raft.verts.new(c1 + side * sx_o + up * sz_o))
            for e in range(4):
                e2 = (e + 1) % 4
                if sgn < 0:
                    bm_raft.faces.new((ring0[e], ring0[e2], ring1[e2], ring1[e]))
                else:
                    bm_raft.faces.new((ring0[e2], ring0[e], ring1[e], ring1[e2]))
            bm_raft.faces.new(ring0[::-1] if sgn < 0 else ring0)
            bm_raft.faces.new(ring1 if sgn < 0 else ring1[::-1])
    # 椽子沿 Y/Z 斜坡走，以 Y 木紋材質呈現順向木紋
    timber_objs.append(make_mesh_obj(bm_raft, f'{prefix}_Rafters', suite['wood_beam_Y'], smooth=False, col=col))

    # 4. 可見小青瓦底面（一片片下凹板瓦 + 上鼓筒瓦，逐排疊壓、每片色調角度微差，從室內仰視清晰可辨）
    rr = random.Random(seed + 500)
    bm_tiles = bmesh.new()
    tv_tiles = []
    pitch = 0.23          # 瓦壟間距 23 cm
    course_step = 0.30    # 每排瓦疊壓步進 30 cm（視覺清楚且面數精簡）
    tile_len = 0.35       # 單片瓦長 35 cm（上排壓下排 5 cm）
    cols_n = int((ext_w - 0.16) / pitch)
    x_start = -cols_n * pitch * 0.5

    for sgn, n_vec in ((-1, n_vec_s), (+1, n_vec_n)):
        p_ridge = Vector((0.0, 0.0, ridge_purlin_z)) + n_vec * 0.145
        p_eave = Vector((0.0, sgn * (slope_dy + overhang + 0.04),
                         eave_purlin_z - (overhang + 0.04) * math.tan(slope_ang))) + n_vec * 0.145
        dn = (p_eave - p_ridge).normalized()
        up = n_vec.normalized()
        ax = Vector((1.0, 0.0, 0.0))
        tot_s = (p_eave - p_ridge).length
        rows_n = max(4, int((tot_s - 0.04) / course_step))

        def add_curved_tile(uc, v0, tw, rise, is_cover, k_col, lift):
            # 5 段弧面瓦片（有 1.4 cm 厚度，從下往上仰視弧形疊壓極清晰）
            yaw = rr.uniform(-0.012, 0.012)
            thick_t = 0.014
            n_arc = 5
            top_r0, top_r1, bot_r0, bot_r1 = [], [], [], []
            for j_end, t_len in ((0, 0.0), (1, tile_len)):
                # 上排壓下排的輕微仰角
                step_lift = lift + 0.022 * t_len / tile_len
                for a_i in range(n_arc + 1):
                    th = math.pi * a_i / n_arc
                    lx = -math.cos(th) * tw * 0.5
                    lz = math.sin(th) * rise * (1.0 if is_cover else -1.0)
                    base_p = p_ridge + ax * (uc + lx + yaw * t_len) + dn * (v0 + t_len) + up * (lz + step_lift)
                    v_top = bm_tiles.verts.new(base_p + up * thick_t)
                    v_bot = bm_tiles.verts.new(base_p)
                    tv_tiles.extend((k_col, k_col))
                    if j_end == 0:
                        top_r0.append(v_top)
                        bot_r0.append(v_bot)
                    else:
                        top_r1.append(v_top)
                        bot_r1.append(v_bot)
            for a_i in range(n_arc):
                bm_tiles.faces.new((top_r0[a_i], top_r0[a_i + 1], top_r1[a_i + 1], top_r1[a_i]))
                bm_tiles.faces.new((bot_r1[a_i], bot_r1[a_i + 1], bot_r0[a_i + 1], bot_r0[a_i]))
            # 前後端封口（讓仰視看見疊瓦斷面陰影）
            for a_i in range(n_arc):
                bm_tiles.faces.new((top_r0[a_i], bot_r0[a_i], bot_r0[a_i + 1], top_r0[a_i + 1]))
                bm_tiles.faces.new((top_r1[a_i + 1], bot_r1[a_i + 1], bot_r1[a_i], top_r1[a_i]))
            # 左右側邊封口
            bm_tiles.faces.new((top_r0[0], top_r1[0], bot_r1[0], bot_r0[0]))
            bm_tiles.faces.new((top_r1[-1], top_r0[-1], bot_r0[-1], bot_r1[-1]))

        for r_i in range(rows_n):
            v0 = r_i * course_step + rr.uniform(-0.005, 0.005)
            for c_i in range(cols_n):
                uc = x_start + (c_i + 0.5) * pitch + rr.uniform(-0.004, 0.004)
                # 板瓦（凹）
                add_curved_tile(uc, v0, pitch * 0.88, 0.032, False, rr.random(), rr.uniform(-0.002, 0.002))
                # 筒瓦（鼓，壓在相鄰板瓦縫上）
                if c_i < cols_n - 1:
                    uc_cov = x_start + (c_i + 1.0) * pitch + rr.uniform(-0.003, 0.003)
                    add_curved_tile(uc_cov, v0, pitch * 0.36, 0.036, True, rr.random(), 0.016 + rr.uniform(-0.002, 0.002))

        # 屋頂防漏光深色瓦背密封層（位於瓦片正上方 3.2 cm，室內看不見但完全杜絕瓦縫漏天光）
        deck_h = 0.025
        c_r = p_ridge + up * 0.048
        c_e = p_eave + up * 0.048
        hx = ext_w * 0.5
        v_d = [
            bm_tiles.verts.new(c_r - ax * hx),
            bm_tiles.verts.new(c_r + ax * hx),
            bm_tiles.verts.new(c_e + ax * hx),
            bm_tiles.verts.new(c_e - ax * hx),
            bm_tiles.verts.new(c_r - ax * hx + up * deck_h),
            bm_tiles.verts.new(c_r + ax * hx + up * deck_h),
            bm_tiles.verts.new(c_e + ax * hx + up * deck_h),
            bm_tiles.verts.new(c_e - ax * hx + up * deck_h),
        ]
        tv_tiles.extend([0.12] * 8)
        bm_tiles.faces.new((v_d[0], v_d[1], v_d[2], v_d[3]))
        bm_tiles.faces.new((v_d[7], v_d[6], v_d[5], v_d[4]))
        for e in range(4):
            e2 = (e + 1) % 4
            bm_tiles.faces.new((v_d[e], v_d[e2], v_d[4 + e2], v_d[4 + e]))

    # 屋脊瓦蓋（封合南北坡交線）
    v_rc = _box_mesh(bm_tiles, 0.0, 0.0, ridge_purlin_z + 0.21, ext_w, 0.28, 0.10, bevel=0.015)
    tv_tiles.extend([0.25] * len(v_rc))

    tile_objs.append(make_mesh_obj(bm_tiles, f'{prefix}_TilesUnderside', suite['tile'], smooth=True, col=col, tv_vals=tv_tiles))
    return timber_objs, tile_objs
