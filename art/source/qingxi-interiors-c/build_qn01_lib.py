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
SHARED_TEX_DIR = Path(os.environ.get('YC_PHOTO_TEX') or ROOT.parent / 'tooling/textures')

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


# ------------------------------------------------------------------------------
# 12-13 r2（#166 審查）：照片掃描只取明暗（除以平均值），疊在依位置決定的程序底色上
# 掃描：ambientCG CC0 2K（Wood062 舊木、Plaster007 灰泥、Ground103 泥漿、Rock001 石板），放 workspaces/tooling/textures，不進 repo
# 位置屬性（build_qn01.write_wear_attrs 寫）：gz＝裝好後離室內地面的高度、tv＝每塊料自己的深淺、wr＝手摸／腳踩磨亮
# ------------------------------------------------------------------------------
_IMG_MEAN = {}


def scan_img(asset, key):
    p = SHARED_TEX_DIR / asset / f'{asset}_2K-JPG_{key}.jpg'
    im = bpy.data.images.load(str(p), check_existing=True)
    im.colorspace_settings.name = 'sRGB' if key == 'Color' else 'Non-Color'
    return im


def _img_mean_lum(im):
    """照片的平均亮度（線性），用來把照片換成「只有明暗、平均 1」的係數"""
    if im.name not in _IMG_MEAN:
        px = np.empty(len(im.pixels), np.float32)
        im.pixels.foreach_get(px)
        px = px.reshape(-1, 4)[::5, :3]
        lin = np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4)
        _IMG_MEAN[im.name] = float((lin @ np.array([0.2126, 0.7152, 0.0722], np.float32)).mean())
    return _IMG_MEAN[im.name]


def _img_node(N, L, asset, key, vec, box=False):
    t = N.new('ShaderNodeTexImage')
    t.image = scan_img(asset, key)
    if box:
        t.projection = 'BOX'
        t.projection_blend = 0.25
    L.new(vec, t.inputs['Vector'])
    return t


def photo_lum(N, L, asset, vec, amount=1.0, box=False, lo=0.3, hi=2.4):
    """掃描照片的明暗係數（平均 1）：amount=0 全 1、=1 照片原本的明暗"""
    t = _img_node(N, L, asset, 'Color', vec, box)
    bw = N.new('ShaderNodeRGBToBW')
    L.new(t.outputs['Color'], bw.inputs[0])
    r = ct.mth(N, L, 'DIVIDE', bw.outputs[0], _img_mean_lum(t.image))
    r = ct.mth(N, L, 'MINIMUM', ct.mth(N, L, 'MAXIMUM', r, lo), hi)
    r = ct.mth(N, L, 'ADD', 1.0 - amount, ct.mth(N, L, 'MULTIPLY', r, amount))
    cb = N.new('ShaderNodeCombineXYZ')
    for q in range(3):
        L.new(r, cb.inputs[q])
    return cb.outputs[0]


def photo_map(N, L, asset, key, vec, box=False):
    return _img_node(N, L, asset, key, vec, box).outputs['Color']


def box_vec(N, L, tile_m):
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.0 / tile_m,) * 3
    L.new(N.new('ShaderNodeTexCoord').outputs['Object'], mp.inputs['Vector'])
    return mp.outputs[0]


def grain_vec(N, L, axis, along_m=1.7, across_m=0.42):
    """木紋順長邊：照片的橫向（u）放在木料長邊，另外兩軸相加當 v（每個側面都有紋）"""
    sp = N.new('ShaderNodeSeparateXYZ')
    L.new(N.new('ShaderNodeTexCoord').outputs['Object'], sp.inputs[0])
    i = 'XYZ'.index(axis)
    o1, o2 = [sp.outputs[j] for j in range(3) if j != i]
    cb = N.new('ShaderNodeCombineXYZ')
    L.new(ct.mth(N, L, 'DIVIDE', sp.outputs[i], along_m), cb.inputs[0])
    L.new(ct.mth(N, L, 'DIVIDE', ct.mth(N, L, 'ADD', o1, o2), across_m), cb.inputs[1])
    return cb.outputs[0]


def attr(N, name):
    a = N.new('ShaderNodeAttribute')
    a.attribute_name = name
    return a.outputs['Fac']


# 室內老木（#166 意見）：灰褐不是紅褐。最亮那格降飽和；樑柱最深，門窗、接頭稍淺
WOOD_BEAM_R2 = ((0.011, 0.009, 0.007), (0.048, 0.039, 0.030), (0.135, 0.108, 0.080))
WOOD_JOIN_R2 = ((0.015, 0.012, 0.009), (0.060, 0.049, 0.037), (0.155, 0.125, 0.093))
WOOD_WORN_R2 = ((0.028, 0.022, 0.017), (0.080, 0.062, 0.046), (0.150, 0.118, 0.086))   # = core-examples SILL_COLS
WOOD_DOOR_R2 = ((0.018, 0.015, 0.012), (0.066, 0.054, 0.041), (0.165, 0.138, 0.104))   # 門扇朝街、曬得較灰


def wood_mat(name, axis, cols, crack=1.35, rough=0.80):
    """舊木 r2：ct.old_wood（三層木紋＋裂縫＋稜角）× Wood062 照片明暗（順長邊）× 每塊 tv 深淺；
    髒有原因：離地 30 cm 內發黑（拖地水、灰）、高處朝上的面積灰變淺灰、wr（手摸、腳踩）處磨亮偏暖"""
    m = ct.old_wood(name, axis=axis, cols=cols, crack=crack)
    N, L, B = ct.nodes(m)
    c = B.inputs['Base Color'].links[0].from_socket
    nrm = B.inputs['Normal'].links[0].from_socket
    gv = grain_vec(N, L, axis)
    c = ct.mix(N, L, 0.9, c, photo_lum(N, L, 'Wood062', gv, 1.0), 'MULTIPLY')
    c = ct.mix(N, L, 1.0, c, ct.ramp(N, L, attr(N, 'tv'), [(0.0, (0.78, 0.80, 0.84)), (0.5, (1.0, 1.0, 1.0)), (1.0, (1.22, 1.12, 1.0))]), 'MULTIPLY')
    gz = attr(N, 'gz')
    pos = N.new('ShaderNodeNewGeometry').outputs['Position']
    low = ct.mth(N, L, 'SUBTRACT', 1.0, ct.mask(N, L, ct.mth(N, L, 'ADD', gz, ct.mth(N, L, 'MULTIPLY', ct.nz(N, L, 3.0, 4, 0.6, None, pos), 0.14)), 0.12, 0.38))
    c = ct.mix(N, L, ct.mth(N, L, 'MULTIPLY', low, 0.72), c, (0.010, 0.008, 0.006))
    up = ct.mth(N, L, 'MULTIPLY', ct.mask(N, L, ct.normal_z(N, L), 0.55, 0.85), ct.mask(N, L, gz, 1.7, 2.3))
    up = ct.mth(N, L, 'MULTIPLY', up, ct.mask(N, L, ct.nz(N, L, 7.0, 5, 0.6, None, pos), 0.36, 0.62))
    c = ct.mix(N, L, ct.mth(N, L, 'MULTIPLY', up, 0.6), c, (0.15, 0.142, 0.125))
    wr = attr(N, 'wr')
    c = ct.mix(N, L, ct.mth(N, L, 'MULTIPLY', wr, 0.75), c, ct.mix(N, L, 1.0, c, (1.9, 1.62, 1.30), 'MULTIPLY'))
    L.new(c, B.inputs['Base Color'])
    rn = ct.mth(N, L, 'ADD', rough - 0.08, ct.mth(N, L, 'MULTIPLY', photo_map(N, L, 'Wood062', 'Roughness', gv), 0.16))
    rn = ct.mth(N, L, 'SUBTRACT', rn, ct.mth(N, L, 'MULTIPLY', wr, 0.34))
    rn = ct.mth(N, L, 'ADD', rn, ct.mth(N, L, 'MULTIPLY', up, 0.12), clamp=True)
    L.new(rn, B.inputs['Roughness'])
    B.inputs['Specular IOR Level'].default_value = 0.3
    L.new(ct.bump(N, L, photo_map(N, L, 'Wood062', 'Displacement', gv), 0.55, 0.004, nrm), B.inputs['Normal'])
    return m


def flagstone_mat(name, dust_sides=()):
    """舊青石板 r6（#166 意見：太乾淨、太均勻）：顏色加深、每塊深淺差大、Rock001 照片明暗、三層細顆粒、
    Voronoi 小坑、Pointiness 凹處積髒×0.5／稜線×1.25、走過的地方磨亮。
    dust_sides＝靠牆那幾邊（模組座標 '+X'、'+Y'）：牆面往內 0.35–0.75 m 積一層灰（牆厚 0.35，地塊延伸到牆外緣）"""
    m = bpy.data.materials.new(name)
    N, L, B = ct.nodes(m)
    ob = N.new('ShaderNodeTexCoord').outputs['Object']
    # r3：底色往暖灰移（r2 偏藍，在藥鋪照片裡像現代石板）
    c = ct.ramp(N, L, ct.nz(N, L, 1.6, 7, 0.62, None, ob), [(0.30, (0.027, 0.027, 0.026)), (0.55, (0.046, 0.045, 0.042)), (0.78, (0.072, 0.069, 0.063))])
    c = ct.mix(N, L, 1.0, c, ct.ramp(N, L, attr(N, 'tv'), [(0.0, (0.52, 0.54, 0.57)), (0.5, (1.0, 1.0, 1.0)), (1.0, (1.48, 1.40, 1.28))]), 'MULTIPLY')
    c = ct.mix(N, L, 1.0, c, photo_lum(N, L, 'Rock001', box_vec(N, L, 0.9), 0.55, box=True, lo=0.55, hi=1.5), 'MULTIPLY')
    c = ct.mix(N, L, 1.0, c, ct.ramp(N, L, ct.nz(N, L, 8.5, 6, 0.65, None, ob), [(0.34, (0.80, 0.80, 0.80)), (0.66, (1.12, 1.11, 1.08))]), 'MULTIPLY')
    g = ct.mth(N, L, 'ADD', 1.0, ct.mth(N, L, 'ADD', ct._grains(N, L, ob, 90, -0.12, 0.12),
                                       ct.mth(N, L, 'ADD', ct._grains(N, L, ob, 210, -0.14, 0.14), ct._grains(N, L, ob, 430, -0.09, 0.09))))
    cb = N.new('ShaderNodeCombineXYZ')
    for q in range(3):
        L.new(g, cb.inputs[q])
    c = ct.mix(N, L, 1.0, c, cb.outputs[0], 'MULTIPLY')
    vo = N.new('ShaderNodeTexVoronoi')
    vo.voronoi_dimensions = '2D'  # 3D 切面只偶爾切中坑心，改用石板平面的距離
    vo.inputs['Scale'].default_value = 38.0
    L.new(ob, vo.inputs['Vector'])
    pit = ct.mth(N, L, 'MULTIPLY', ct.mth(N, L, 'SUBTRACT', 1.0, ct.mask(N, L, vo.outputs['Distance'], 0.048, 0.14)),
                 ct.mask(N, L, ct.nz(N, L, 5.0, 3, 0.5, None, ob), 0.32, 0.62))
    c = ct.mix(N, L, ct.mth(N, L, 'MULTIPLY', pit, 0.85), c, (0.008, 0.006, 0.004))
    pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']
    c = ct.mix(N, L, 1.0, c, ct.ramp(N, L, pt, [(0.44, (0.50, 0.50, 0.50)), (0.50, (1.0, 1.0, 1.0)), (0.57, (1.25, 1.24, 1.20))]), 'MULTIPLY')
    # r3：從門口帶進來的土，薄薄一層土黃，一大片一大片（不是整面）
    soil = ct.mth(N, L, 'MULTIPLY', ct.mask(N, L, ct.nz(N, L, 0.8, 4, 0.55, None, ob), 0.46, 0.66), ct.mask(N, L, ct.nz(N, L, 6.0, 6, 0.65, None, ob), 0.35, 0.62))
    c = ct.mix(N, L, ct.mth(N, L, 'MULTIPLY', soil, 0.40), c, ct.mix(N, L, 1.0, c, (1.22, 1.06, 0.84), 'MULTIPLY'))
    # r3：深色舊漬（藥汁、水、油燈的油），少少幾塊、邊緣比中間深（乾掉的水漬那樣）
    st = ct.nz(N, L, 2.4, 5, 0.6, None, ob)
    stain = ct.mth(N, L, 'MULTIPLY', ct.mask(N, L, st, 0.64, 0.66), 0.55)
    stain_rim = ct.mth(N, L, 'MULTIPLY', ct.mask(N, L, st, 0.640, 0.648), ct.mth(N, L, 'SUBTRACT', 1.0, ct.mask(N, L, st, 0.652, 0.66)))
    c = ct.mix(N, L, stain, c, ct.mix(N, L, 1.0, c, (0.62, 0.56, 0.48), 'MULTIPLY'))
    c = ct.mix(N, L, ct.mth(N, L, 'MULTIPLY', stain_rim, 0.5), c, ct.mix(N, L, 1.0, c, (0.55, 0.50, 0.44), 'MULTIPLY'))
    # r3：幾塊石板有細裂紋（Voronoi 邊，只在很少的區域）
    cr = N.new('ShaderNodeTexVoronoi')
    cr.feature = 'DISTANCE_TO_EDGE'
    cr.inputs['Scale'].default_value = 2.6
    crd = N.new('ShaderNodeVectorMath')
    crd.operation = 'MULTIPLY_ADD'
    crn = N.new('ShaderNodeTexNoise')
    crn.inputs['Scale'].default_value = 7.0
    L.new(ob, crn.inputs['Vector'])
    L.new(crn.outputs['Color'], crd.inputs[0])
    crd.inputs[1].default_value = (0.06, 0.06, 0.06)
    L.new(ob, crd.inputs[2])
    L.new(crd.outputs[0], cr.inputs['Vector'])
    crack = ct.mth(N, L, 'MULTIPLY', ct.mth(N, L, 'SUBTRACT', 1.0, ct.mask(N, L, cr.outputs['Distance'], 0.002, 0.007)),
                   ct.mask(N, L, ct.nz(N, L, 1.1, 3, 0.5, None, ob), 0.60, 0.64))
    c = ct.mix(N, L, ct.mth(N, L, 'MULTIPLY', crack, 0.85), c, (0.012, 0.011, 0.010))
    # 靠牆積灰
    sp = N.new('ShaderNodeSeparateXYZ')
    L.new(ob, sp.inputs[0])
    dust = None
    for s in dust_sides:
        coord = sp.outputs['X' if 'X' in s else 'Y']
        d = ct.mth(N, L, 'SUBTRACT', 1.0, coord) if s.startswith('+') else ct.mth(N, L, 'ADD', 1.0, coord)   # 離那一邊多遠
        d = ct.mth(N, L, 'ADD', d, ct.mth(N, L, 'MULTIPLY', ct.nz(N, L, 2.2, 5, 0.6, None, ob), 0.22))
        k = ct.mth(N, L, 'SUBTRACT', 1.0, ct.mask(N, L, d, 0.52, 0.98))
        dust = k if dust is None else ct.mth(N, L, 'MAXIMUM', dust, k)
    edge_noise = ct.nz(N, L, 16.0, 5, 0.6, None, ob)
    if dust is not None:
        # 保留石紋，牆腳沉積物吃掉反光，兩面牆交會處再壓暗。
        dust = ct.mth(N,L,'MULTIPLY',dust,ct.mask(N,L,edge_noise,0.12,0.52))
        c = ct.mix(N,L,dust,c,ct.mix(N,L,1.0,c,(0.47,0.39,0.30),'MULTIPLY'))
        if len(dust_sides) == 2:
            corner = ct.mask(N,L,ct.mth(N,L,'MINIMUM',sp.outputs['X'],sp.outputs['Y']),0.10,0.62)
            c = ct.mix(N,L,corner,c,ct.mix(N,L,1.0,c,(0.68,0.63,0.55),'MULTIPLY'))
        walk = 0.0
    else:
        # 走道左右各用一塊，兩塊的 +X 邊在正門中線相接。
        lane = ct.mask(N,L,sp.outputs['X'],0.16,0.75)
        patch = ct.mask(N,L,ct.nz(N,L,2.0,4,0.55,None,ob),0.25,0.69)
        walk = ct.mth(N,L,'MULTIPLY',lane,ct.mth(N,L,'ADD',0.56,ct.mth(N,L,'MULTIPLY',patch,0.44)))
        walk = ct.mth(N,L,'MULTIPLY',walk,ct.mth(N,L,'SUBTRACT',1.0,pit))
        walk = ct.mth(N,L,'MULTIPLY',walk,ct.mask(N,L,pt,0.46,0.50))
        c = ct.mix(N,L,walk,c,ct.mix(N,L,1.0,c,(1.20,1.17,1.13),'MULTIPLY'))
    L.new(c, B.inputs['Base Color'])
    r = ct.mth(N, L, 'ADD', 0.84, ct.mth(N, L, 'MULTIPLY', pit, 0.16))
    r = ct.mth(N, L, 'SUBTRACT', r, ct.mth(N, L, 'MULTIPLY', walk, 0.32))   # r3：磨亮收一點（r2 太亮，反天光像現代地磚）
    r = ct.mth(N, L, 'ADD', r, ct.mth(N, L, 'MULTIPLY', soil, 0.08))
    if dust is not None:
        r = ct.mth(N, L, 'ADD', r, ct.mth(N, L, 'MULTIPLY', dust, 0.12))
    L.new(ct.mth(N, L, 'MINIMUM', r, 0.97), B.inputs['Roughness'])
    B.inputs['Specular IOR Level'].default_value = 0.36
    h = ct.mth(N, L, 'ADD', ct.mth(N, L, 'SUBTRACT', photo_map(N, L, 'Rock001', 'Displacement', box_vec(N, L, 0.9), box=True), ct.mth(N, L, 'MULTIPLY', pit, 0.5)),
               ct.mth(N, L, 'MULTIPLY', g, 0.35))
    h = ct.mth(N, L, 'SUBTRACT', h, ct.mth(N, L, 'MULTIPLY', crack, 0.7))
    L.new(ct.bump(N, L, h, 0.7, 0.008), B.inputs['Normal'])
    return m


STOVE_X, STOVE_TOP, FACE_Y, INNER_X = 3.10, 0.82, 2.65, 4.15   # the tea house (QN03a): the stove under the back wall, right


def _stove_soot(N, L, pos, c, plume):
    """Soot from a stove standing against the wall, on the plaster's inner face (r5, 12-18, the tea house).
    plume = (a, b, cx, d, e, cy): this piece's place in the room, room_x = a*x + b*y + cx, room_y = d*x + e*y + cy, so the
    stain runs on across the seams between pieces (it is worked out in room coordinates, noise included).
    Where it comes from decides its shape: blackest just above the stove top (nearest the fire), a column that widens
    and pales as it rises, ragged tongues where the smoke licked up, and a second band where it pooled under the roof;
    only on faces inside the room."""
    a, b, cx, d, e, cy = plume
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(pos, sep.inputs[0])
    x, y, z = sep.outputs[0], sep.outputs[1], sep.outputs[2]
    wx = ct.mth(N, L, 'ADD', ct.mth(N, L, 'ADD', ct.mth(N, L, 'MULTIPLY', x, a), ct.mth(N, L, 'MULTIPLY', y, b)), cx)
    wy = ct.mth(N, L, 'ADD', ct.mth(N, L, 'ADD', ct.mth(N, L, 'MULTIPLY', x, d), ct.mth(N, L, 'MULTIPLY', y, e)), cy)
    wp = N.new('ShaderNodeCombineXYZ'); L.new(wx, wp.inputs[0]); L.new(wy, wp.inputs[1]); L.new(z, wp.inputs[2])
    h = ct.mth(N, L, 'MULTIPLY', ct.mth(N, L, 'SUBTRACT', z, STOVE_TOP), 1.0 / (3.2 - STOVE_TOP), clamp=True)
    w = ct.mth(N, L, 'ADD', 1.00, ct.mth(N, L, 'MULTIPLY', h, 0.60))                       # half width 1.0 -> 1.6 m
    # distance from the stove's column along the wall; round the corner onto the side wall it counts the run away from
    # the back wall too, so the stain is gone before that wall's next (ordinary) piece
    off = ct.mth(N, L, 'MULTIPLY', ct.mth(N, L, 'MAXIMUM', ct.mth(N, L, 'SUBTRACT', FACE_Y, wy), 0.0), 1.6)
    dx = ct.mth(N, L, 'ADD', ct.mth(N, L, 'ABSOLUTE', ct.mth(N, L, 'SUBTRACT', wx, STOVE_X)), off)
    tongue = ct.nz(N, L, 2.2, 5, 0.6, (3.0, 3.0, 0.45), wp.outputs[0])                       # licks stretched upward
    dxj = ct.mth(N, L, 'SUBTRACT', dx, ct.mth(N, L, 'MULTIPLY', ct.mth(N, L, 'SUBTRACT', tongue, 0.5), 0.75))
    lat = ct.mth(N, L, 'SUBTRACT', 1.0, ct.mask(N, L, ct.mth(N, L, 'DIVIDE', dxj, w), -0.15, 1.05))   # fades from the middle out, no flat top
    rise = ct.mask(N, L, z, STOVE_TOP - 0.02, STOVE_TOP + 0.16)
    near = ct.mth(N, L, 'SUBTRACT', 1.0, ct.mth(N, L, 'MULTIPLY', h, 0.35))                   # paler as it rises
    lat = ct.mth(N, L, 'MULTIPLY', lat, ct.mth(N, L, 'SUBTRACT', 1.0, ct.mask(N, L, dx, 1.30, 1.56)))   # gone by the next piece's seam
    col = ct.mth(N, L, 'MULTIPLY', ct.mth(N, L, 'MULTIPLY', lat, rise), near)
    pool = ct.mth(N, L, 'MULTIPLY', ct.mask(N, L, z, 2.45, 3.12),
                  ct.mth(N, L, 'SUBTRACT', 1.0, ct.mask(N, L, ct.mth(N, L, 'ADD', dx, ct.mth(N, L, 'MULTIPLY', tongue, 0.15)), 1.05, 1.50)))
    tot = ct.mth(N, L, 'MAXIMUM', col, ct.mth(N, L, 'MULTIPLY', pool, 0.62))
    inside = ct.mth(N, L, 'MULTIPLY', ct.mth(N, L, 'SUBTRACT', 1.0, ct.mask(N, L, wy, FACE_Y + 0.03, FACE_Y + 0.05)),
                    ct.mth(N, L, 'SUBTRACT', 1.0, ct.mask(N, L, wx, INNER_X + 0.01, INNER_X + 0.03)))
    grain = ct.nz(N, L, 14.0, 4, 0.6, None, wp.outputs[0])                                    # soot sits unevenly on lime
    tot = ct.mth(N, L, 'MULTIPLY', ct.mth(N, L, 'MULTIPLY', tot, inside), ct.mth(N, L, 'ADD', 0.62, ct.mth(N, L, 'MULTIPLY', grain, 0.55)))
    tot = ct.mth(N, L, 'MULTIPLY', tot, 1.20, clamp=True)
    return ct.mix(N, L, tot, c, ct.mix(N, L, 1.0, c, (0.10, 0.085, 0.07), 'MULTIPLY'))


def get_material_suite(wear='old', suffix='', plume=None):
    """建立並快取一套完整材質（白灰泥、亂石牆腳、內砌石心、舊木 XYZ、青石板、夯土、瓦底、熟鐵、花崗石礎）。"""
    tag = f'{wear}{suffix}'
    suite = {}

    # 2.1 白灰泥牆 r3（#166，改到 90 分）：Plaster007 照片明暗＋刷過幾次石灰水的大片深淺（比 r2 柔，不像迷彩）；
    # 上半段：面層石灰水一片片起皮露出底下偏黃的舊層、幾塊後來補的灰（較白較平、邊有一圈抹刀痕）、成片的細龜裂、
    # 屋頂下 2.1 m 以上被煙燻得灰褐；下半段：牆腳往上的濕氣（gz 0.7–1.4 m）；屋簷下往下的水痕
    m_plaster = bpy.data.materials.get(f'QN_Plaster_{tag}')
    if m_plaster is None:
        old = wear == 'old'
        k = 1.0 if old else 0.45                                   # 新牆的舊痕少一半
        m_plaster = bpy.data.materials.new(f'QN_Plaster_{tag}')
        N, L, B = ct.nodes(m_plaster)
        pos = N.new('ShaderNodeNewGeometry').outputs['Position']
        bv = box_vec(N, L, 1.7)
        gz = attr(N, 'gz')
        tint = (0.80, 0.74, 0.62) if old else (0.84, 0.79, 0.68)   # 米白偏暖，不是冷灰
        clean = ct.mix(N, L, 1.0, tint, photo_lum(N, L, 'Plaster007', bv, 0.75, box=True), 'MULTIPLY')
        c = ct.mix(N, L, k, clean, ct.ramp(N, L, ct.nz(N, L, 0.9, 5, 0.55, None, pos),
                                            [(0.36, (0.80, 0.77, 0.71)), (0.56, (0.95, 0.94, 0.91)), (0.74, (1.04, 1.03, 1.0))]), 'MULTIPLY')
        c = ct.mix(N, L, 0.55 * k, c, ct.ramp(N, L, ct.nz(N, L, 9.0, 5, 0.65, None, pos),
                                               [(0.54, (1.0, 1.0, 1.0)), (0.68, (0.70, 0.65, 0.57))]), 'MULTIPLY')
        c = ct.mix(N, L, 1.0, c, ct.ramp(N, L, ct.nz(N, L, 26.0, 5, 0.7, None, pos), [(0.3, (0.92, 0.92, 0.91)), (0.7, (1.05, 1.05, 1.04))]), 'MULTIPLY')
        # 面層起皮：一片片、邊很利（石灰水乾了翹起來掉），露出底下偏黃偏暗的舊層，邊上一圈細黑線；離地 0.9 m 以上才有
        fl_n = ct.nz(N, L, 3.4, 8, 0.72, None, pos)
        fl_zone = ct.mth(N, L, 'MULTIPLY', ct.mask(N, L, ct.nz(N, L, 0.7, 3, 0.5, None, pos), 0.47, 0.60), ct.mask(N, L, gz, 0.9, 1.4))
        fl_t = ct.mth(N, L, 'ADD', fl_n, ct.mth(N, L, 'MULTIPLY', fl_zone, 0.065 * k))   # 區域內門檻降低 → 起皮成片
        flake = ct.mask(N, L, fl_t, 0.600, 0.606)
        rim = ct.mth(N, L, 'MULTIPLY', ct.mask(N, L, fl_t, 0.592, 0.600), ct.mth(N, L, 'SUBTRACT', 1.0, flake))
        c = ct.mix(N, L, flake, c, ct.mix(N, L, 1.0, c, (0.80, 0.75, 0.66), 'MULTIPLY'))
        c = ct.mix(N, L, ct.mth(N, L, 'MULTIPLY', rim, 0.65), c, ct.mix(N, L, 1.0, c, (0.58, 0.55, 0.50), 'MULTIPLY'))
        # 後來補的灰：Voronoi 格子挑一成、邊用雜訊扭；補的地方較白較乾淨、邊上一圈抹刀推起的小稜
        dist = N.new('ShaderNodeVectorMath')
        dist.operation = 'MULTIPLY_ADD'
        nzc = N.new('ShaderNodeTexNoise')
        nzc.inputs['Scale'].default_value = 2.2
        nzc.inputs['Detail'].default_value = 4
        L.new(pos, nzc.inputs['Vector'])
        L.new(nzc.outputs['Color'], dist.inputs[0])
        dist.inputs[1].default_value = (0.22, 0.22, 0.22)
        L.new(pos, dist.inputs[2])
        vor = N.new('ShaderNodeTexVoronoi')
        vor.inputs['Scale'].default_value = 1.5
        L.new(dist.outputs[0], vor.inputs['Vector'])
        sep = N.new('ShaderNodeSeparateColor')
        L.new(vor.outputs['Color'], sep.inputs[0])
        patch = ct.mth(N, L, 'MULTIPLY', ct.mask(N, L, sep.outputs[0], 0.885, 0.89), ct.mask(N, L, gz, 0.55, 0.75))
        patch = ct.mth(N, L, 'MULTIPLY', patch, 0.85 * k)
        c = ct.mix(N, L, patch, c, ct.mix(N, L, 1.0, clean, (1.05, 1.05, 1.04), 'MULTIPLY'))
        vor_e = N.new('ShaderNodeTexVoronoi')
        vor_e.feature = 'DISTANCE_TO_EDGE'
        vor_e.inputs['Scale'].default_value = 1.5
        L.new(dist.outputs[0], vor_e.inputs['Vector'])
        lip = ct.mth(N, L, 'MULTIPLY', ct.mth(N, L, 'SUBTRACT', 1.0, ct.mask(N, L, vor_e.outputs['Distance'], 0.0, 0.035)),
                     ct.mth(N, L, 'MULTIPLY', ct.mask(N, L, sep.outputs[0], 0.80, 0.89), ct.mask(N, L, gz, 0.55, 0.75)))
        lip = ct.mth(N, L, 'MULTIPLY', lip, k)
        c = ct.mix(N, L, ct.mth(N, L, 'MULTIPLY', lip, 0.35), c, ct.mix(N, L, 1.0, c, (0.80, 0.77, 0.72), 'MULTIPLY'))
        # 細龜裂：Voronoi 邊（被雜訊扭過），只在幾片區域裡；越往下越多（濕氣）
        dist2 = N.new('ShaderNodeVectorMath')
        dist2.operation = 'MULTIPLY_ADD'
        nzc2 = N.new('ShaderNodeTexNoise')
        nzc2.inputs['Scale'].default_value = 9.0
        nzc2.inputs['Detail'].default_value = 3
        L.new(pos, nzc2.inputs['Vector'])
        L.new(nzc2.outputs['Color'], dist2.inputs[0])
        dist2.inputs[1].default_value = (0.05, 0.05, 0.05)
        L.new(pos, dist2.inputs[2])
        cr = N.new('ShaderNodeTexVoronoi')
        cr.feature = 'DISTANCE_TO_EDGE'
        cr.inputs['Scale'].default_value = 6.5
        L.new(dist2.outputs[0], cr.inputs['Vector'])
        crack = ct.mth(N, L, 'SUBTRACT', 1.0, ct.mask(N, L, cr.outputs['Distance'], 0.002, 0.009))
        cr_zone = ct.mask(N, L, ct.mth(N, L, 'ADD', ct.nz(N, L, 1.2, 4, 0.55, None, pos), ct.mth(N, L, 'MULTIPLY', ct.mask(N, L, gz, 2.4, 0.9), 0.05)), 0.60, 0.66)
        crack = ct.mth(N, L, 'MULTIPLY', ct.mth(N, L, 'MULTIPLY', crack, cr_zone), 0.55 * k)
        c = ct.mix(N, L, crack, c, ct.mix(N, L, 1.0, c, (0.42, 0.39, 0.35), 'MULTIPLY'))
        # 煙燻：屋頂下 2.1 m 以上越高越灰褐（煎藥的爐、油燈），一團一團不均勻
        soot = ct.mth(N, L, 'MULTIPLY', ct.mask(N, L, gz, 2.1, 3.15), ct.mth(N, L, 'ADD', 0.45, ct.mth(N, L, 'MULTIPLY', ct.nz(N, L, 1.6, 4, 0.55, (1.0, 1.0, 0.4), pos), 0.8)))
        c = ct.mix(N, L, ct.mth(N, L, 'MULTIPLY', soot, 0.50 * k, clamp=True), c, ct.mix(N, L, 1.0, c, (0.56, 0.52, 0.47), 'MULTIPLY'))
        damp = ct.mth(N, L, 'SUBTRACT', 1.0, ct.mask(N, L, ct.mth(N, L, 'ADD', gz, ct.mth(N, L, 'MULTIPLY', ct.nz(N, L, 2.5, 5, 0.6, None, pos), 0.5)), 0.7, 1.4))
        c = ct.mix(N, L, ct.mth(N, L, 'MULTIPLY', damp, 0.72 if old else 0.32), c, (0.24, 0.225, 0.19))
        rain = ct.mth(N, L, 'MULTIPLY', ct.mask(N, L, ct.nz(N, L, 1.0, 5, 0.6, (9.0, 9.0, 0.5), pos), 0.56, 0.74), ct.mask(N, L, gz, 1.9, 3.1))
        c = ct.mix(N, L, ct.mth(N, L, 'MULTIPLY', rain, 0.6 if old else 0.25), c, (0.30, 0.28, 0.24))
        if plume is not None:
            c = _stove_soot(N, L, pos, c, plume)
        pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']
        c = ct.mix(N, L, 0.8, c, ct.ramp(N, L, pt, [(0.45, (0.62, 0.58, 0.52)), (0.50, (1, 1, 1)), (0.57, (1.12, 1.10, 1.06))]), 'MULTIPLY')
        L.new(c, B.inputs['Base Color'])
        r_map = N.new('ShaderNodeMapRange')
        r_map.inputs['To Min'].default_value = 0.80
        r_map.inputs['To Max'].default_value = 0.96
        L.new(photo_map(N, L, 'Plaster007', 'Roughness', bv, box=True), r_map.inputs['Value'])
        L.new(r_map.outputs[0], B.inputs['Roughness'])
        h = ct.mth(N, L, 'ADD', photo_map(N, L, 'Plaster007', 'Displacement', bv, box=True), ct.mth(N, L, 'MULTIPLY', ct.nz(N, L, 36.0, 6, 0.65, None, pos), 0.3))
        h = ct.mth(N, L, 'SUBTRACT', h, ct.mth(N, L, 'MULTIPLY', flake, 0.8))      # 起皮的地方低一層
        h = ct.mth(N, L, 'ADD', h, ct.mth(N, L, 'MULTIPLY', lip, 0.45))             # 補灰的邊推起一圈
        h = ct.mth(N, L, 'SUBTRACT', h, ct.mth(N, L, 'MULTIPLY', crack, 0.6))       # 裂紋凹下去
        L.new(ct.bump(N, L, h, 0.45, 0.006), B.inputs['Normal'])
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

    # 2.3 灰泥掉了露出的底層 r2：深色泥漿（Ground103 照片明暗、偏暗的土褐），石頭是另外的亂石（rubble）
    m_core = bpy.data.materials.get(f'QN_MasonryCore_{tag}')
    if m_core is None:
        m_core = bpy.data.materials.new(f'QN_MasonryCore_{tag}')
        N, L, B = ct.nodes(m_core)
        pos = N.new('ShaderNodeNewGeometry').outputs['Position']
        bv = box_vec(N, L, 1.2)
        c = ct.ramp(N, L, ct.nz(N, L, 3.0, 6, 0.65, None, pos), [(0.3, (0.066, 0.055, 0.041)), (0.7, (0.135, 0.113, 0.084))])
        c = ct.mix(N, L, 1.0, c, photo_lum(N, L, 'Ground103', bv, 0.85, box=True), 'MULTIPLY')
        g = ct.mth(N, L, 'ADD', 1.0, ct.mth(N, L, 'ADD', ct._grains(N, L, pos, 140.0, -0.16, 0.16), ct._grains(N, L, pos, 60.0, -0.10, 0.10)))
        cb = N.new('ShaderNodeCombineXYZ')
        for q in range(3):
            L.new(g, cb.inputs[q])
        c = ct.mix(N, L, 1.0, c, cb.outputs[0], 'MULTIPLY')
        L.new(c, B.inputs['Base Color'])
        B.inputs['Roughness'].default_value = 0.95
        L.new(ct.bump(N, L, ct.mth(N, L, 'ADD', photo_map(N, L, 'Ground103', 'Displacement', bv, box=True), ct.mth(N, L, 'MULTIPLY', g, 0.4)), 0.8, 0.010), B.inputs['Normal'])
    suite['core'] = m_core

    # 2.4 舊木 r2（#166）：灰褐、每根深淺不同（tv）、Wood062 照片順長邊、離地發黑、高處積灰、手摸處磨亮；裂紋 1.35
    for role, cols, rough_base in (
        ('beam', WOOD_BEAM_R2, 0.84),
        ('join', WOOD_JOIN_R2, 0.78),
        ('worn', WOOD_WORN_R2, 0.70),
    ):
        for ax in ('X', 'Y', 'Z'):
            mname = f'QN_Wood_{role}_{ax}_{tag}'
            m = bpy.data.materials.get(mname)
            if m is None:
                m = wood_mat(mname, ax, cols, crack=1.35 if wear == 'old' else 1.0, rough=rough_base)
            suite[f'wood_{role}_{ax}'] = m

    # 2.5 舊青石板 r2（#166）：見 flagstone_mat；三款地塊只差靠牆那幾邊積灰
    for key, sides in (('flagstone', ()), ('flagstone_edge', ('+Y',)), ('flagstone_corner', ('+X', '+Y'))):
        m = bpy.data.materials.get(f'QN_{key}_{tag}')
        suite[key] = m or flagstone_mat(f'QN_{key}_{tag}', sides)

    # 2.6 石板縫裡的泥和灰 r2：土褐泥（Ground103 照片明暗），不是黑縫
    m_mortar = bpy.data.materials.get(f'QN_FloorMortar_{tag}')
    if m_mortar is None:
        m_mortar = bpy.data.materials.new(f'QN_FloorMortar_{tag}')
        N, L, B = ct.nodes(m_mortar)
        pos = N.new('ShaderNodeNewGeometry').outputs['Position']
        bv = box_vec(N, L, 1.0)
        c = ct.ramp(N, L, ct.nz(N, L, 12.0, 8, 0.75, None, pos), [(0.30, (0.010, 0.0065, 0.0035)), (0.70, (0.030, 0.020, 0.011))])
        c = ct.mix(N, L, 1.0, c, photo_lum(N, L, 'Ground103', bv, 0.8, box=True), 'MULTIPLY')
        L.new(c, B.inputs['Base Color'])
        B.inputs['Roughness'].default_value = 0.96
        L.new(ct.bump(N, L, photo_map(N, L, 'Ground103', 'Displacement', bv, box=True), 0.7, 0.006), B.inputs['Normal'])
    suite['mortar'] = m_mortar

    # 2.7 壓實夯土泥地（QN01 第二種地面）
    m_earth = bpy.data.materials.get(f'QN_PackedEarth_{tag}')
    if m_earth is None:
        m_earth = bpy.data.materials.new(f'QN_PackedEarth_{tag}')
        N, L, B = ct.nodes(m_earth)
        pos = N.new('ShaderNodeNewGeometry').outputs['Position']
        # Ground103 stays continuous at the 2 m module boundary. Fade only
        # non-periodic marks into the scan, never the underlying earth colour.
        axes = N.new('ShaderNodeSeparateXYZ')
        L.new(pos, axes.inputs[0])
        reach = ct.mth(N, L, 'MAXIMUM', *[ct.mth(N,L,'ABSOLUTE',axes.outputs[k]) for k in ('X','Y')])
        inner = ct.mth(N,L,'SUBTRACT',1.,ct.mask(N,L,reach,.80,.998))
        uv = box_vec(N,L,2.)
        photo = photo_lum(N,L,'Ground103',uv,.57,lo=.49,hi=1.55)
        grain = photo_map(N,L,'Ground103','Displacement',uv)
        c = ct.mix(N,L,1.,(.095,.063,.039),photo,'MULTIPLY')
        pressed = ct.nz(N,L,1.65,5,.58,None,pos)
        fine = ct.nz(N,L,12.,6,.64,None,pos)
        var = ct.ramp(N,L,pressed,[(.29,(.66,.601,.55)),(.52,(1.,1.,1.)),(.73,(1.25,1.18,1.13))])
        c = ct.mix(N,L,inner,c,var,'MULTIPLY')
        c = ct.mix(N,L,inner,c,ct.ramp(N,L,fine,[(.30,(.71,.63,.53)),(.68,(1.24,1.21,1.18))]),'MULTIPLY')
        sand = ct._grains(N,L,pos,160.,-.135,.135)
        c = ct.mix(N,L,inner,c,ct.mth(N,L,'ADD',sand,1.),'MULTIPLY')
        L.new(c,B.inputs['Base Color'])
        polished = ct.mth(N,L,'MULTIPLY',inner,ct.mask(N,L,pressed,.53,.69))
        L.new(ct.mth(N,L,'SUBTRACT',.89,ct.mth(N,L,'MULTIPLY',polished,.20)),B.inputs['Roughness'])
        h = ct.mth(N,L,'ADD',grain,ct.mth(N,L,'MULTIPLY',inner,ct.mth(N,L,'ADD',fine,sand)))
        L.new(ct.bump(N,L,h,.53,.004),B.inputs['Normal'])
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
def _add_rubble_courses(bm, tv_list, x0, x1, z0, z1, y_face, sign_y, protrude, seed, holes=(), need=None):
    """在 [x0, x1] × [z0, z1] 面上砌築一塊塊實體亂石（sign_y=-1 朝 -Y，+1 朝 +Y）。
    所有石塊嚴格裁切於 [x0+0.002, x1-0.002] 與洞口外，確保模組拼接零重疊。
    need(a, b, c, d)：r2 起，灰泥沒掉的地方不放石頭（看不到，省面數）；None＝全放"""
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
            if need is not None and not need(a, b, z, z + rh):
                rr.random(); rr.uniform(0.84, 1.12)   # keep the stream the same either way
                continue
            res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
            sd = Vector((rr.uniform(0, 99), rr.uniform(0, 99), rr.uniform(0, 99)))
            dx = (b - a) - 0.008
            dz = rh - 0.008
            depth_y = protrude * rr.uniform(0.84, 1.12)
            # 石塊深嵌入牆心 0.045 m 確保接觸無浮空，外凸 depth_y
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
                vx = max(x0 + 0.001, min(x1 - 0.001, vx))
                vz = max(0.0, min(z1 + 0.01, vz))
                v.co = Vector((vx, vy, vz))
                tv_list.append(k)
        z += rh


def _plaster_loss(u, z, seed, x0, x1, zb, zt, wear, corner_x=None, holes=(), keep_ends=True):
    """r2（#166，照 #167 qb01_mill.py 的 _loss）：灰泥掉在哪裡。
    - 牆腳上方一條參差的帶子：上緣像海岸線，沿牆長方向用低頻雜訊決定高低（有的段落高、有的幾乎沒有）
    - 牆角（corner_x）和門窗邊一條
    - 牆頂（屋簷下）一點點
    - 牆中間只有手掌大的小崩點，越往上越少
    模組兩端（不是牆角的那端）帶子收到很低、上面保留灰泥，相鄰兩段接得上"""
    def n(a, b, f, o=0.0):
        return noise.noise(Vector((a * f + seed * 13.1 + o, seed * 7.7, b * f + seed * 3.3)))
    old = wear == 'old'
    zr = z - zb
    amp = max(0.0, (0.55 + 1.9 * n(u, 0.0, 0.8) + 0.45 * n(u, 0.0, 2.3)) if old else (0.02 + 0.9 * n(u, 0.0, 0.8) + 0.25 * n(u, 0.0, 2.3)))
    seam = [e for e in (x0, x1) if corner_x is None or abs(e - corner_x) > 0.08] if keep_ends else []
    de_mod = min([abs(u - e) for e in seam], default=9.0)   # 離模組接縫（不是牆角的那端）多遠
    # r3：接縫處帶子固定在 H_SEAM 高，兩邊的模組在同一個高度接上，模組中間才照雜訊高高低低
    # （r2 在接縫把帶子壓到 0，每公尺一座小山，一眼看出是重複的模組）
    H_SEAM = 0.20 if old else 0.06
    ws = min(1.0, max(0.0, (de_mod - 0.08) / 0.16))     # 接縫兩邊各 8 cm 完全一樣高，再 16 cm 就回到自己的高度
    ws = ws * ws * (3.0 - 2.0 * ws)
    # r3：帶子高低用一公尺裡好幾個起伏的雜訊（2.7、6/m），大起伏收小：接縫固定高度不會變成每公尺一座山
    wave = (0.30 * n(u, 0.0, 2.7) + 0.16 * n(u, 0.0, 6.0) + 0.22 * n(u, 0.0, 0.9)) * (1.0 if old else 0.4)
    top = H_SEAM + (wave + 0.12 * (amp - 0.5)) * ws + 0.10 * n(u, z, 4.5) + 0.06 * n(u, z, 11.0) + 0.03 * n(u, z, 27.0)
    if zr < top:
        return True
    if de_mod < 0.06:
        return False                                     # 模組接縫：帶子以上保留灰泥
    if corner_x is not None:
        de = abs(u - corner_x)
        w = (0.03 + 0.15 * max(0.0, n(0.0, z, 1.7) + 0.2)) if old else (0.01 + 0.06 * max(0.0, n(0.0, z, 1.7) - 0.1))
        if de < w + 0.04 * n(u, z, 9.0) + 0.02 * n(u, z, 25.0):
            return True
    for ha, hb, hc, hd in holes:
        dxh = max(ha - u, u - hb, 0.0)
        dzh = max(hc - z, z - hd, 0.0)
        d = math.hypot(dxh, dzh)
        w = (0.02 + 0.14 * max(0.0, n(u, z, 2.1) + 0.15)) if old else (0.005 + 0.05 * max(0.0, n(u, z, 2.1)))
        if d < w + 0.02 * n(u, z, 14.0):
            return True
    # r3：屋簷下只掉一條很細的（r2 那條在每個接縫收窄，屋頂下面一排黑色短線）；煙燻和水痕交給材質
    if zt - z < 0.012 + 0.012 * max(0.0, n(u, z, 6.0)):
        return True
    sp = n(u, z, 8.0) + 0.45 * n(u, z, 19.0) + 0.2 * n(u, z, 41.0)   # 手掌大的小崩點，越往上越少
    return sp > (0.47 if old else 0.62) + 0.30 * min(1.0, zr / 2.0)


def _build_plaster_face_obj(name, x0, x1, z_bot, z_top, y_inner, sign_y, thick, mat, seed,
                            wear='old', holes=(), keep_ends=True, cell=0.04, col=None, corner_x=None, zb_peel=0.42):
    """單面真厚度 2.5 cm 灰泥殼（y_inner 距牆心留 4 mm，外表面在 y_inner + sign_y*thick）。
    r2：剝落位置照 _plaster_loss；格子 4 cm；清掉孤立碎片和針孔，只留最大一塊（不會有懸空的灰泥）。
    回傳 (物件, missing(a, b, c, d))：那個方框裡有沒有灰泥掉了（後面才放石頭）"""
    w = x1 - x0
    h = z_top - z_bot
    nx = max(4, round(w / cell))
    nz = max(4, round(h / cell))
    dx = w / nx
    dz = h / nz

    def cpos(i, k):
        return x0 + (i + 0.5) * dx, z_bot + (k + 0.5) * dz

    def region(i, k):
        u, z = cpos(i, k)
        return 0 <= i < nx and 0 <= k < nz and z >= 0.39 and not any(ha < u < hb and hc < z < hd for ha, hb, hc, hd in holes)

    kept = set()
    for i in range(nx):
        for k in range(nz):
            if not region(i, k):
                continue
            u, z = cpos(i, k)
            if not _plaster_loss(u, z, seed, x0, x1, zb_peel, z_top, wear, corner_x, holes, keep_ends):
                kept.add((i, k))

    def n4(i, k):
        return sum(q in kept for q in ((i - 1, k), (i + 1, k), (i, k - 1), (i, k + 1)))
    for _ in range(3):                                   # 沒有單獨的碎片、沒有針孔
        drop = {c for c in kept if n4(*c) <= 1}
        add = {(i, k) for i in range(nx) for k in range(nz) if (i, k) not in kept and region(i, k) and n4(i, k) >= 3}
        kept = (kept - drop) | add
    # 12-09: two kept cells touching only at a corner make a bow-tie vertex; fill one of the two open cells beside each such pair
    for _ in range(4):
        add = set()
        for (i, k) in kept:
            for di in (-1, 1):
                if (i + di, k + 1) in kept and (i + di, k) not in kept and (i, k + 1) not in kept:
                    add.add((i + di, k) if region(i + di, k) else (i, k + 1))
        if not add:
            break
        kept |= add
    # 只留最大一塊（4 連通）：灰泥殼離牆心 4 mm，分開的小島會懸空
    left, comps = set(kept), []
    while left:
        seed_c = left.pop()
        comp, stack = {seed_c}, [seed_c]
        while stack:
            i, k = stack.pop()
            for q in ((i - 1, k), (i + 1, k), (i, k - 1), (i, k + 1)):
                if q in left:
                    left.discard(q)
                    comp.add(q)
                    stack.append(q)
        comps.append(comp)
    kept = max(comps, key=len) if comps else set()
    missing_cells = {(i, k) for i in range(nx) for k in range(nz) if region(i, k) and (i, k) not in kept}

    def missing(a, b, c, d):
        i0, i1 = max(0, int((a - x0) / dx)), min(nx - 1, int((b - x0) / dx))
        k0, k1 = max(0, int((c - z_bot) / dz)), min(nz - 1, int((d - z_bot) / dz))
        cells = [(i, k) for i in range(i0, i1 + 1) for k in range(k0, k1 + 1)]
        return sum(q in missing_cells for q in cells) >= 0.35 * len(cells)   # 小崩點只露泥漿，大片掉的地方才看到石頭

    bm = bmesh.new()
    vm = {}

    def V(i, k):
        if (i, k) not in vm:
            vm[(i, k)] = bm.verts.new((x0 + i * dx, y_inner, z_bot + k * dz))
        return vm[(i, k)]
    for (i, k) in sorted(kept):
        if sign_y < 0:
            bm.faces.new((V(i, k), V(i + 1, k), V(i + 1, k + 1), V(i, k + 1)))
        else:
            bm.faces.new((V(i, k), V(i, k + 1), V(i + 1, k + 1), V(i + 1, k)))

    # 缺口邊緣：沿著邊磨順一次，再加一點碎（不是畫出來的圓弧）；外框、洞口邊不動
    def fixed(v):
        on_outer = (abs(v.co.x - x0) < 1e-4 or abs(v.co.x - x1) < 1e-4 or abs(v.co.z - z_top) < 1e-4 or abs(v.co.z - z_bot) < 1e-4)
        on_hole = any(
            (abs(v.co.x - ha) < dx * 0.6 or abs(v.co.x - hb) < dx * 0.6) and hc - dz < v.co.z < hd + dz
            or (abs(v.co.z - hc) < dz * 0.6 or abs(v.co.z - hd) < dz * 0.6) and ha - dx < v.co.x < hb + dx
            for ha, hb, hc, hd in holes)
        return on_outer or on_hole
    free = [v for v in bm.verts if v.is_boundary and not fixed(v) and len([e for e in v.link_edges if e.is_boundary]) == 2]
    for _ in range(2):
        new_pos = {}
        for v in free:
            nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
            new_pos[v] = (v.co * 2.0 + nb[0].co + nb[1].co) * 0.25
        for v, p in new_pos.items():
            v.co = p
    for v in free:
        x, z = v.co.x, v.co.z
        v.co.x += min(dx * 0.4, max(-dx * 0.4, 0.018 * noise.noise(Vector((x * 14, seed, z * 14))) + 0.009 * noise.noise(Vector((x * 40, seed, z * 40)))))
        v.co.z += min(dz * 0.4, max(-dz * 0.4, 0.018 * noise.noise(Vector((z * 14, seed + 3, x * 14))) + 0.009 * noise.noise(Vector((z * 40, seed + 3, x * 40)))))

    # 表面自然抹灰起伏（端面保持平坦以確保拼接無縫）
    sd = Vector((seed * 13.7, seed * 7.3, seed * 3.1))
    for v in bm.verts:
        end_w = min(1.0, min(abs(v.co.x - x0), abs(x1 - v.co.x)) / 0.08) if keep_ends else 1.0
        undul = (0.0055 * ct.fb(v.co + sd, 1.4, 3) + 0.0018 * noise.noise(v.co * 14.0)) * end_w
        v.co.y = y_inner + sign_y * (0.001 + max(undul, -0.0008))   # 12-09: never dips back toward the core

    o = make_mesh_obj(bm, name, mat, smooth=True, col=col)
    sol = o.modifiers.new('PlasterThick', 'SOLIDIFY')
    sol.thickness = thick
    sol.offset = 1.0 if sign_y < 0 else -1.0
    sol.use_even_offset = True
    bpy.context.view_layer.update()
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    ys = [v.co.y for v in ev.data.vertices]
    if ys and sign_y * (sum(ys) / len(ys) - y_inner) < thick * 0.25:   # 12-09: judge by the mean
        sol.offset = -sol.offset
    # r3：厚度在這裡就套上，倒角只做剝落邊和外框；模組接縫那兩條邊保持方的、法線分開
    # （r2 用倒角修改器整圈倒 4 mm，兩塊牆拼起來每公尺就有一條小溝，看起來像一片片貼上去的板）
    dg = bpy.context.evaluated_depsgraph_get()
    me_new = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    me_old = o.data
    o.data = me_new
    bpy.data.meshes.remove(me_old)
    seam_x = [e for e in (x0, x1) if keep_ends and (corner_x is None or abs(e - corner_x) > 0.08)]

    def on_seam(v):
        return any(abs(v.co.x - e) < 1e-3 for e in seam_x)
    bm2 = bmesh.new()
    bm2.from_mesh(me_new)
    edges = [e for e in bm2.edges if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(40)
             and not (on_seam(e.verts[0]) and on_seam(e.verts[1]))]
    bmesh.ops.bevel(bm2, geom=edges, offset=0.004, segments=1, affect='EDGES', clamp_overlap=True)
    for e in bm2.edges:
        if on_seam(e.verts[0]) and on_seam(e.verts[1]):
            e.smooth = False
    for f in bm2.faces:
        if all(on_seam(v) for v in f.verts):
            f.smooth = False
    bm2.to_mesh(me_new)
    bm2.free()
    return o, missing


def build_wall_segment(prefix, width=1.0, height=3.20, thick=0.35, opening=None, wear='old',
                       seed=1, suite=None, col=None, both_sides=True, keep_ends=True, corner_x=None):
    """建立一段模組化牆體（寬 width × 高 height × 厚 0.35 m），原點位於底部中心 (0,0,0)。
    opening: None | ('door', 1.0, 2.1) | ('window', 0.9, 0.9, 1.0)
    corner_x: {-1: x, +1: x} 這一面的牆角在哪（牆角模組用），灰泥沿牆角掉一條
    回傳物件列表（核心牆身、亂石（牆腳＋灰泥掉了露出來的）、雙面灰泥殼、門窗過樑／窗台）。"""
    suite = suite or get_material_suite(wear)
    objs = []
    x0, x1 = -width * 0.5, width * 0.5
    core_t = thick - 0.054  # 0.296 m 核心牆身，留每側 4 mm 隙 + 2.5 cm 灰泥殼 => 總厚 0.350 m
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
        hdr_h = height - (dh + 0.08)   # 12-09: header starts inside the lintel
        _box_mesh(bm_core, 0.0, 0.0, dh + 0.08 + hdr_h * 0.5, dw, core_t, hdr_h)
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
        _box_mesh(bm_core, 0.0, 0.0, sz * 0.5, ww, core_t, sz)
        top_h = height - (sz + wh + 0.06)   # 12-09: starts inside the lintel
        _box_mesh(bm_core, 0.0, 0.0, sz + wh + 0.06 + top_h * 0.5, ww, core_t, top_h)
        objs.append(hewn_timber_obj(
            f'{prefix}_WinLintel', (0.0, 0.0, sz + wh + 0.045), (min(width - 0.02, ww + 0.08), thick - 0.01, 0.09),
            suite['wood_beam_X'], wob=0.25, seed=seed + 60, col=col,
        ))
        bm_rev = bmesh.new()
        _box_mesh(bm_rev, 0.0, 0.0, sz - 0.008, ww + 0.02, thick - 0.004, 0.024)
        _box_mesh(bm_rev, -ww * 0.5 - 0.002, 0.0, sz + wh * 0.5, 0.020, thick - 0.004, wh + 0.02)
        _box_mesh(bm_rev, +ww * 0.5 + 0.002, 0.0, sz + wh * 0.5, 0.020, thick - 0.004, wh + 0.02)
        objs.append(make_mesh_obj(bm_rev, f'{prefix}_WinReveal', suite['plaster'], smooth=False, col=col))

    objs.append(make_mesh_obj(bm_core, f'{prefix}_Core', suite['core'], smooth=False, col=col))

    sides = (-1, 1) if both_sides else (-1,)
    # 上面的石砌不碰過樑：洞口連同過樑一起避開（12-13：門洞牆的一塊石頭和過樑側面共面）
    keep_clear = []
    if opening is not None and opening[0] == 'door':
        keep_clear.append((-(min(width - 0.04, opening[1] + 0.36)) / 2 - 0.02, (min(width - 0.04, opening[1] + 0.36)) / 2 + 0.02, 0.0, opening[2] + 0.16))
    elif opening is not None and opening[0] == 'window':
        _, ww, wh, sz = opening
        keep_clear.append((-(min(width - 0.02, ww + 0.08)) / 2 - 0.02, (min(width - 0.02, ww + 0.08)) / 2 + 0.02, sz - 0.04, sz + wh + 0.11))
    # 雙面 2.5 cm 真厚度灰泥殼（先做：決定哪裡掉了，後面才放石頭）
    miss = {}
    for idx_s, sgn in enumerate(sides):
        tag_s = 'Front' if sgn < 0 else 'Back'
        pl, miss[sgn] = _build_plaster_face_obj(
            f'{prefix}_Plaster_{tag_s}', x0, x1, 0.36, height, sgn * (hy + 0.004), sgn,
            0.025, suite['plaster'], seed=seed * 7 + idx_s * 13, wear=wear,
            holes=holes, keep_ends=keep_ends, cell=0.04, col=col,
            corner_x=(corner_x or {}).get(sgn),
        )
        objs.append(pl)

    # 亂石：牆腳 0.42 m 凸出 6.8 cm；上面灰泥掉了的地方後面是只凸出牆心 1.8 cm 的石砌（灰泥面以內）
    bm_rub = bmesh.new()
    tv_rub = []
    for idx_s, sgn in enumerate(sides):
        _add_rubble_courses(bm_rub, tv_rub, x0, x1, 0.0, 0.42, sgn * hy, sgn, 0.068, seed * 17 + idx_s * 31, holes)
        _add_rubble_courses(bm_rub, tv_rub, x0 + 0.01, x1 - 0.01, 0.42, height - 0.02, sgn * hy, sgn, 0.018,
                            seed * 29 + idx_s * 43, keep_clear, need=miss[sgn])
    if len(bm_rub.verts) > 0:
        objs.append(make_mesh_obj(bm_rub, f'{prefix}_RubblePlinth', suite['rubble'], smooth=True, col=col, tv_vals=tv_rub))
    else:
        bm_rub.free()
    return objs


def build_wall_corner(prefix, arm_len=1.0, height=3.20, thick=0.35, wear='old', seed=11, suite=None, col=None):
    """90° 牆角模組（12-09 改寫）：用兩段一般牆段拼成 L 形。原點在 L 外包框的底部中心；
    X 臂沿 -Y 外側（y 從 -0.5 到 -0.15），Y 臂沿 -X 外側並從 X 臂牆芯內 8 mm 開始，室內角在 (+X, +Y) 方向。
    r2：灰泥沿外角、內角各掉一條（corner_x）"""
    suite = suite or get_material_suite(wear)
    half = arm_len * 0.5
    cy = -half + thick * 0.5
    # r3：只有外角（凸角，常被碰）掉一條；室內的凹角灰泥不掉（r2 掉一條，看起來像一道黑裂縫）
    x_arm = build_wall_segment(f'{prefix}_XArm', arm_len, height, thick, None, wear, seed=seed, suite=suite, col=col,
                               corner_x={-1: -half})
    for o in x_arm:
        o.location.y += cy
    y0 = cy + (thick - 0.054) * 0.5 - 0.008   # starts 8 mm inside the X arm's core, clear of its plaster sheet
    y_len = half - y0
    yc = y0 + y_len * 0.5
    # 這段先沿 X 做，再轉 -90°：局部 x → 世界 y = yc - x。外角在局部 x1，內角在世界 y = cy + thick/2
    y_arm = build_wall_segment(f'{prefix}_YArm', y_len, height - 0.008, thick, None, wear, seed=seed + 5, suite=suite, col=col,
                               corner_x={-1: y_len * 0.5})
    for o in y_arm:
        o.rotation_euler = Euler((0.0, 0.0, -math.pi * 0.5), 'XYZ')
        o.location = Vector((cy, yc, 0.0))
    return x_arm + y_arm


# ==============================================================================
# 4. 地面生成器：舊青石板地 + 壓實夯土泥地（含 +0.15 m 抬高厚板）
# ==============================================================================
def build_floor_flagstone(prefix, width=2.0, depth=2.0, slab_h=0.15, z_top=0.15,
                          seed=21, suite=None, col=None, mat_key='flagstone'):
    """舊青石板地（厚 slab_h=0.15 m，表面位於 z_top，底部 z_top - slab_h）。
    採大小錯縫矩形青石板、不規則微崩角、高低 ±2.5 mm、深灰縫隙砂漿。"""
    suite = suite or get_material_suite('old')
    rr = random.Random(seed)
    objs = []

    # 1. 底部砂漿與厚石座（z_top - slab_h 到 z_top - 0.008 m，留 8 mm 露出石板縫）
    bm_base = bmesh.new()
    base_h = slab_h - 0.0065   # r2: mud fills the joints to 6.5 mm under the slab tops (was a dark 8 mm slot)
    _box_mesh(bm_base, 0.0, 0.0, z_top - 0.0065 - base_h * 0.5, width, depth, base_h)
    objs.append(make_mesh_obj(bm_base, f'{prefix}_MortarBase', suite['mortar'], smooth=False, col=col))

    # 2. 逐塊青石板（錯縫排列，長寬約 0.42–0.74 m × 0.34–0.52 m）
    bm_slabs = bmesh.new()
    tv_slabs = []
    y0 = -depth * 0.5
    row_idx = 0
    while y0 < depth * 0.5 - 0.02:
        row_d = rr.uniform(0.30, 0.56)   # r3：大小差多一點
        if depth * 0.5 - (y0 + row_d) < 0.22:
            row_d = depth * 0.5 - y0
        x0 = -width * 0.5 - (rr.uniform(0.10, 0.32) if row_idx % 2 == 1 else 0.0)
        while x0 < width * 0.5 - 0.02:
            col_w = rr.uniform(0.34, 0.86)
            a = max(-width * 0.5, x0)
            b = min(width * 0.5, x0 + col_w)
            x0 += col_w
            if b - a < 0.14:
                continue
            gap = 0.012   # r2: a joint you can see, filled with mud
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
            # r3：每塊轉一點點（±0.6°），石縫就不是一樣寬的直線
            ang = math.radians(rr.uniform(-0.6, 0.6))
            mg = abs(math.sin(ang)) * max(sx, sy) * 0.5 + 0.0005
            verts = _box_mesh(bm_slabs, cx, cy, zc, sx - 2 * mg, sy - 2 * mg, slab_th, bevel=0.0055)
            ca, sa = math.cos(ang), math.sin(ang)
            for v in verts:
                px, py = v.co.x - cx, v.co.y - cy
                v.co.x, v.co.y = cx + px * ca - py * sa, cy + px * sa + py * ca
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

    objs.append(make_mesh_obj(bm_slabs, f'{prefix}_Flagstones', suite[mat_key], smooth=False, col=col, tv_vals=tv_slabs))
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
            z = z_top + edge_fade**2 * (0.0055 * ct.fb(Vector((x, y, 0.0)) + sd, 1.8, 3)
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

    # Smooth the tread only. Averaging side normals into it lights every seam.
    for polygon in o_earth.data.polygons:
        polygon.use_smooth = polygon.normal.z > .95

    # 嵌入泥地的細小碎石顆粒（Detail_Pebbles，半埋入土不浮空）
    bm_peb = bmesh.new()
    tv_peb = []
    # r3 (12-16, QN03/QN04 review): 28 same-size pebbles spread evenly read as sprinkled sesame. The module only
    # keeps one or two small mixed clusters and a lone stone; the grit that collects at wall feet, inside the
    # door and round table legs is laid per room by qn_grit.py, where the room's walls and furniture are known.
    picks = []
    for _c in range(rr.choice((1, 2))):
        cx, cy = rr.uniform(-width * 0.38, width * 0.38), rr.uniform(-depth * 0.38, depth * 0.38)
        for _k in range(rr.randint(4, 8)):
            a, d = rr.uniform(0, math.tau), abs(rr.gauss(0, 0.06))
            picks.append((cx + d * math.cos(a), cy + d * math.sin(a), rr.choice((0.003, 0.004, 0.005, 0.007, 0.010))))
    picks.append((rr.uniform(-width * 0.4, width * 0.4), rr.uniform(-depth * 0.4, depth * 0.4), rr.uniform(0.016, 0.026)))
    def surf_z(x, y):   # the same relief as the tread above, so a 3 mm grain neither floats nor vanishes
        edge_fade = min(1.0, min(abs(x + width * 0.5), abs(width * 0.5 - x), abs(y + depth * 0.5), abs(depth * 0.5 - y)) / 0.25)
        return z_top + edge_fade**2 * (0.0055 * ct.fb(Vector((x, y, 0.0)) + sd, 1.8, 3) + 0.0020 * noise.noise(Vector((x * 9.0, y * 9.0, seed))))
    for px, py, r0 in picks:
        rx = r0 * rr.uniform(0.9, 1.25)
        ry = r0 * rr.uniform(0.75, 1.0)
        rz = r0 * rr.uniform(0.5, 0.7)
        res = bmesh.ops.create_icosphere(bm_peb, subdivisions=1, radius=1.0)
        k = rr.random()
        ang = rr.uniform(0, math.tau)
        ca, sa = math.cos(ang), math.sin(ang)
        zs = surf_z(px, py)
        for v in res['verts']:
            lx, ly, lz = v.co.x * rx, v.co.y * ry, v.co.z * rz
            v.co = Vector((px + lx * ca - ly * sa, py + lx * sa + ly * ca, zs - rz * 0.25 + lz))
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
