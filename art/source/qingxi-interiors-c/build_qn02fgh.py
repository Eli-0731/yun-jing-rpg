"""QN02f 多寶格、QN02g 匾額、QN02h 藥籤吊桿（2026-12-13，照使用者給的舊藥鋪參考圖二補做）。
參考圖選稿見 art/references/QN02f|QN02g|QN02h/prompt.txt。
三件都走百子櫃同一條烘焙／LOD／匯出管線（build_qn02b_pipeline.py），木料沿用百子櫃的栗褐舊木。
掃描照片（ambientCG CC0，放 repo 外 tooling/textures）：Wood060（木）、Paper001（紙）、Rope001（麻繩）、Metal047B（舊鐵）。
執行：
  blender -b --factory-startup -P build_qn02fgh.py -- shelf|plaque|tagrod
單位公尺，+Z 朝上，正面朝 -Y，原點在底部中心、z = 0 在最低點。
"""
from pathlib import Path
from random import Random
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, noise

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import qn_oldwood
from build_qn02b_common import (
    ROOT, create_cabinet_wood_material, create_aged_brass_material,
    hewn_plank, build_brass_pull_assembly,
    _mix_rgb, _math, _ramp, _map_range, _noise, _set_point_attr,
)
import build_qn02b_pipeline as pipe

TEX = Path(os.environ.get('YC_PHOTO_TEX') or ROOT.parent / 'tooling' / 'textures')


# =============================================================================
# 共用小工具
# =============================================================================
def _img(N, L, path, vec, cs='sRGB', proj='FLAT'):
    t = N.new('ShaderNodeTexImage')
    im = bpy.data.images.load(str(path), check_existing=True)
    im.colorspace_settings.name = cs
    t.image = im
    t.projection = proj
    if proj == 'BOX':
        t.projection_blend = 0.25
    L.new(vec, t.inputs['Vector'])
    return t.outputs['Color']


def _photo_lum(N, L, col_out, lo=0.35, hi=2.2, mean=0.5):
    """掃描照片只取明暗：灰階 ÷ 平均值，夾在 lo–hi（和 qn_oldwood.grey_photo 同做法）。"""
    bw = N.new('ShaderNodeRGBToBW')
    L.new(col_out, bw.inputs['Color'])
    d = _math(N, L, 'DIVIDE', bw.outputs['Val'], mean)
    return _map_range(N, L, d, lo, hi, lo, hi, smooth=False)


def _tint(N, L, lum, rgb):
    c = N.new('ShaderNodeCombineColor')
    for i in range(3):
        c.inputs[i].default_value = rgb[i]
    return _mix_rgb(N, L, 1.0, c.outputs['Color'], lum, mode='MULTIPLY')


def _mesh_obj(name, bm, mat, attrs=None, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    me.materials.append(mat)
    for k, v in (attrs or {}).items():
        vals = v if isinstance(v, list) else [v] * len(me.vertices)
        _set_point_attr(me, k, vals)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def tube(name, pts, radius, mat, segs=8, uv_name='RopeUV', uv_period=0.06, attrs=None, taper=None, cap=True, closed=False):
    """沿折線做圓管（繩、桿）。UV：u 繞圈、v 沿長度（每 uv_period 公尺一圈貼圖）。"""
    pts = [Vector(p) for p in pts]
    bm = bmesh.new()
    rings = []
    acc = [0.0]
    for i in range(1, len(pts)):
        acc.append(acc[-1] + (pts[i] - pts[i - 1]).length)
    prev_side = None
    for i, p in enumerate(pts):
        if closed:
            t = (pts[(i + 1) % len(pts)] - pts[i - 1]).normalized()
        elif i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = ((pts[i + 1] - pts[i]).normalized() + (pts[i] - pts[i - 1]).normalized()).normalized()
        ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        side = t.cross(ref).normalized() if prev_side is None else (prev_side - t * prev_side.dot(t)).normalized()
        prev_side = side
        up = t.cross(side).normalized()
        r = radius * (taper(i / max(1, len(pts) - 1)) if taper else 1.0)
        ring = []
        for j in range(segs):
            a = math.tau * j / segs
            ring.append(bm.verts.new(p + (side * math.cos(a) + up * math.sin(a)) * r))
        rings.append(ring)
    uvl = bm.loops.layers.uv.new(uv_name)
    n_r = len(rings)
    if closed:
        acc.append(acc[-1] + (pts[0] - pts[-1]).length)
    for i in range(n_r if closed else n_r - 1):
        i2 = (i + 1) % n_r
        for j in range(segs):
            j2 = (j + 1) % segs
            f = bm.faces.new((rings[i][j], rings[i][j2], rings[i2][j2], rings[i2][j]))
            for lp, (uu, vv) in zip(f.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))):
                lp[uvl].uv = (uu / segs, acc[vv] / uv_period)
    if cap and not closed:
        for ring in (rings[0], rings[-1]):
            bm.faces.new(ring)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _mesh_obj(name, bm, mat, attrs, smooth=True)


def torus(name, center, axis_u, axis_v, R, r, mat, seg_u=16, seg_v=6, attrs=None):
    c = Vector(center)
    u, v = Vector(axis_u).normalized(), Vector(axis_v).normalized()
    n = u.cross(v).normalized()
    pts = []
    for i in range(seg_u):
        a = math.tau * i / seg_u
        pts.append(c + (u * math.cos(a) + v * math.sin(a)) * R)
    o = tube(name, pts, r, mat, segs=seg_v, uv_name='RopeUV', uv_period=0.05, attrs=attrs, cap=False, closed=True)
    return o


def lathe(name, profile, mat, segs=16, attrs=None, center=(0, 0, 0)):
    """profile: [(r, z), ...] 由下往上；r=0 的端點收成一點。"""
    bm = bmesh.new()
    c = Vector(center)
    rings = []
    for r, z in profile:
        if r < 1e-5:
            rings.append([bm.verts.new(c + Vector((0, 0, z)))])
        else:
            rings.append([bm.verts.new(c + Vector((r * math.cos(math.tau * j / segs), r * math.sin(math.tau * j / segs), z))) for j in range(segs)])
    for a, b in zip(rings[:-1], rings[1:]):
        if len(a) == 1:
            for j in range(segs):
                bm.faces.new((a[0], b[j], b[(j + 1) % segs]))
        elif len(b) == 1:
            for j in range(segs):
                bm.faces.new((a[j], b[0], a[(j + 1) % segs]))
        else:
            for j in range(segs):
                j2 = (j + 1) % segs
                bm.faces.new((a[j], a[j2], b[j2], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _mesh_obj(name, bm, mat, attrs, smooth=True)


def _shift_all_to_floor(objs):
    """把一組物件整體平移，讓最低點 z = 0（吊掛件用）。"""
    bpy.context.view_layer.update()
    mz = min((o.matrix_world @ Vector(c)).z for o in objs for c in o.bound_box)
    for o in objs:
        o.location.z -= mz
    return -mz


# =============================================================================
# 材質
# =============================================================================
def create_plaque_wood_material(name='M_QN02g_Wood_Proc'):
    """舊匾：黑褐漆面（Wood060 明暗 × 近黑褐），稜邊與手摸處漆磨掉露出栗褐木；
    大：整片漆面日曬褪成灰黑、上半較褪（光從門口來）；中：順紋起皮斑；小：細裂和積灰。"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    N, L = mat.node_tree.nodes, mat.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'WoodGrain'
    geom = N.new('ShaderNodeNewGeometry')
    pos = geom.outputs['Position']
    wc = _img(N, L, TEX / 'Wood060/Wood060_2K-JPG_Color.jpg', uv.outputs['UV'])
    wr = _img(N, L, TEX / 'Wood060/Wood060_2K-JPG_Roughness.jpg', uv.outputs['UV'], 'Non-Color')
    wn = _img(N, L, TEX / 'Wood060/Wood060_2K-JPG_NormalGL.jpg', uv.outputs['UV'], 'Non-Color')
    lum = _photo_lum(N, L, wc)
    att = {k: N.new('ShaderNodeAttribute') for k in ('tv', 'wear', 'grime')}
    for k, a in att.items():
        a.attribute_name = k

    lacquer = _tint(N, L, lum, (0.016, 0.012, 0.0095))
    faded = _tint(N, L, lum, (0.050, 0.040, 0.031))       # 日曬褪成灰黑褐
    bare = qn_oldwood.grey_photo(N, L, wc, qn_oldwood.CABINET_WORN)
    # 大尺度：上半部褪得多（z 越高越褪）＋大斑
    big = _noise(N, L, pos, scale=1.6, detail=4.0, rough=0.55)
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(pos, sep.inputs[0])
    zfade = _map_range(N, L, sep.outputs['Z'], 0.0, 0.42, 0.15, 0.55)
    fade_amt = _math(N, L, 'ADD', zfade, _map_range(N, L, big, 0.35, 0.70, -0.15, 0.30), clamp=True)
    col = _mix_rgb(N, L, fade_amt, lacquer, faded)
    # 中尺度：順紋起皮，漆皮掉了露木（順 WoodGrain 拉長）
    flake = _noise(N, L, uv.outputs['UV'], scale=5.0, detail=6.0, rough=0.62, stretch=(0.8, 2.4, 1.0))
    flake2 = _noise(N, L, pos, scale=3.0, detail=5.0, rough=0.6)
    flake_m = _math(N, L, 'MAXIMUM', _map_range(N, L, flake, 0.56, 0.70, 0.0, 0.75), _map_range(N, L, flake2, 0.55, 0.75, 0.0, 0.55), clamp=True)
    wear_hi = _map_range(N, L, att['wear'].outputs['Fac'], 0.20, 0.80, 0.0, 1.0)
    edge_n = _noise(N, L, pos, scale=14.0, detail=6.0, rough=0.7)
    wear_m = _math(N, L, 'MULTIPLY', wear_hi, _map_range(N, L, edge_n, 0.3, 0.7, 0.35, 1.0), clamp=True)
    bare_m = _math(N, L, 'MAXIMUM', flake_m, wear_m, clamp=True)
    # Thin lacquer rubbed away by handling, first on the frame and near the ends.
    xabs = _math(N,L,'ABSOLUTE',sep.outputs['X'])
    zabs = _math(N,L,'ABSOLUTE',_math(N,L,'SUBTRACT',sep.outputs['Z'],.21))
    dist = _math(N,L,'MINIMUM',_math(N,L,'SUBTRACT',.65,xabs),_math(N,L,'SUBTRACT',.21,zabs))
    edge = _map_range(N,L,dist,0.012,.113,1.,0.)
    streak = _noise(N,L,pos,scale=11.,detail=5.,rough=.68,stretch=(1.,2.,14.))
    upright = _math(N,L,'MULTIPLY',_map_range(N,L,xabs,.597,.615,0.,1.),_map_range(N,L,zabs,.165,.18,1.,0.))
    vertical = _noise(N,L,pos,scale=11.,detail=5.,rough=.68,stretch=(14.,2.,1.))
    streak = _math(N,L,'ADD',streak,_math(N,L,'MULTIPLY',upright,_math(N,L,'SUBTRACT',vertical,streak)))
    rub = _math(N,L,'ADD',streak,_math(N,L,'MULTIPLY',edge,.139))
    scrape = _map_range(N,L,rub,.612,.70,0.,1.)
    col = _mix_rgb(N,L,.64,col,_ramp(N,L,att['tv'].outputs['Fac'],[(0.,(.64,.62,.59)),(1.,(1.15,1.12,1.08))]),mode='MULTIPLY')
    col = _mix_rgb(N,L,bare_m,col,bare)
    exposed = qn_oldwood.grey_photo(N,L,wc,(.094,.050,.026),contrast=1.28)
    col = _mix_rgb(N,L,scrape,col,exposed)
    # Oxide trails directly below the iron fasteners.
    rust_x = _math(N,L,'ABSOLUTE',_math(N,L,'SUBTRACT',xabs,.632))
    rust = _math(N,L,'MULTIPLY',_map_range(N,L,rust_x,.002,.016,1.,0.),_map_range(N,L,sep.outputs['Z'],.317,.4,0.,1.))
    col = _mix_rgb(N,L,rust,col,(.038,.013,.005))
    # 小尺度：順紋細裂（深）＋細晶粒
    crack = _noise(N, L, uv.outputs['UV'], scale=9.0, detail=8.0, rough=0.72, stretch=(1.0, 30.0, 1.0))
    col = _mix_rgb(N, L, 0.85, col, _ramp(N, L, crack, [(0.26, (0.35, 0.32, 0.30)), (0.34, (1, 1, 1))]), mode='MULTIPLY')
    grain = _noise(N, L, pos, scale=420.0, detail=2.0, rough=0.5)
    col = _mix_rgb(N, L, 0.5, col, _ramp(N, L, grain, [(0.3, (0.86, 0.86, 0.86)), (0.7, (1.1, 1.1, 1.1))]), mode='MULTIPLY')
    # 上緣與框內角積灰（朝上的面＋凹角）：灰塵是淺灰
    nz = N.new('ShaderNodeSeparateXYZ'); L.new(geom.outputs['Normal'], nz.inputs[0])
    up = _map_range(N, L, nz.outputs['Z'], 0.6, 0.95, 0.0, 0.65)
    cav = _map_range(N, L, geom.outputs['Pointiness'], 0.47, 0.50, 0.45, 0.0)
    dust = _math(N, L, 'MAXIMUM', up, cav, clamp=True)
    col = _mix_rgb(N, L, dust, col, (0.11, 0.10, 0.088))
    L.new(col, B.inputs['Base Color'])
    rough = _map_range(N, L, wr, 0, 1, 0.50, 0.80)
    rough = _math(N, L, 'ADD', rough, _math(N, L, 'MULTIPLY', dust, 0.2), clamp=True)
    L.new(rough, B.inputs['Roughness'])
    B.inputs['Specular IOR Level'].default_value = 0.30
    nm = N.new('ShaderNodeNormalMap'); nm.uv_map = 'WoodGrain'; nm.inputs['Strength'].default_value = 0.5
    L.new(wn, nm.inputs['Color'])
    bmp = N.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.25; bmp.inputs['Distance'].default_value = 0.002
    L.new(_math(N, L, 'ADD', crack, _math(N, L, 'MULTIPLY', bare_m, -0.3)), bmp.inputs['Height'])
    L.new(nm.outputs['Normal'], bmp.inputs['Normal'])
    L.new(bmp.outputs['Normal'], B.inputs['Normal'])
    return mat


def create_old_iron_material(name='M_QN02g_Iron_Proc'):
    """舊鐵環和釘：Metal047B 掃描明暗 × 黑鐵，凹處紅褐鏽、凸處手摸變亮黑。"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    N, L = mat.node_tree.nodes, mat.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (6.0, 6.0, 6.0)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    mc = _img(N, L, TEX / 'Metal047B/Metal047B_2K-JPG_Color.jpg', mp.outputs['Vector'], proj='BOX')
    geom = N.new('ShaderNodeNewGeometry')
    lum = _photo_lum(N, L, mc, mean=0.32)
    iron = _tint(N, L, lum, (0.030, 0.027, 0.024))
    rust = _tint(N, L, lum, (0.105, 0.045, 0.020))
    rn = _noise(N, L, geom.outputs['Position'], scale=60.0, detail=6.0, rough=0.7)
    cav = _map_range(N, L, geom.outputs['Pointiness'], 0.46, 0.52, 1.0, 0.0)
    rust_m = _math(N, L, 'MULTIPLY', _map_range(N, L, rn, 0.35, 0.7, 0.2, 1.0), _math(N, L, 'ADD', cav, 0.25), clamp=True)
    col = _mix_rgb(N, L, rust_m, iron, rust)
    L.new(col, B.inputs['Base Color'])
    B.inputs['Metallic'].default_value = 0.55
    L.new(_map_range(N, L, rust_m, 0, 1, 0.55, 0.92), B.inputs['Roughness'])
    bmp = N.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.35; bmp.inputs['Distance'].default_value = 0.0006
    L.new(rn, bmp.inputs['Height'])
    L.new(bmp.outputs['Normal'], B.inputs['Normal'])
    return mat


def create_red_paper_material(name='M_QN02h_RedPaper_Proc'):
    """褪色紅紙籤：Paper001 掃描明暗 × 紅；tv 決定每張新舊（粉紅、正紅、褐紅）；
    大：下半曬得較褪（紙捲起來的那端朝光）；中：水漬、手捏髒；小：紙纖維＋細晶粒；邊緣（wear）發黃變暗。"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    N, L = mat.node_tree.nodes, mat.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'TagUV'
    geom = N.new('ShaderNodeNewGeometry'); pos = geom.outputs['Position']
    pc = _img(N, L, TEX / 'Paper001/Paper001_2K-JPG_Color.jpg', uv.outputs['UV'])
    pn = _img(N, L, TEX / 'Paper001/Paper001_2K-JPG_NormalGL.jpg', uv.outputs['UV'], 'Non-Color')
    lum = _photo_lum(N, L, pc, lo=0.6, hi=1.4, mean=0.92)
    att = {k: N.new('ShaderNodeAttribute') for k in ('tv', 'wear', 'fade')}
    for k, a in att.items():
        a.attribute_name = k
    base = _ramp(N, L, att['tv'].outputs['Fac'], [
        (0.0, (0.065, 0.004, 0.002)),   # 還算紅
        (0.45, (0.24, 0.038, 0.014)),  # 褪成淡紅（r3d：房間裡看太粉，整體壓深）
        (0.75, (0.055, 0.005, 0.002)),  # 褐紅
        (1.0, (0.31, 0.082, 0.038)),     # 曬得最淡的一張
    ])
    col = _mix_rgb(N, L, 1.0, base, lum, mode='MULTIPLY')
    # 大尺度：fade 屬性（籤下半、朝外那面）往淡粉灰褪
    fade_col = (0.19, 0.059, 0.024)
    fn = _noise(N, L, pos, scale=8.0, detail=4.0, rough=0.6)
    fade_m = _math(N, L, 'MULTIPLY', att['fade'].outputs['Fac'], _map_range(N, L, fn, 0.3, 0.7, 0.25, 0.6), clamp=True)
    col = _mix_rgb(N, L, fade_m, col, fade_col)
    # 中尺度：水漬圈＋手捏髒
    st = _noise(N, L, pos, scale=22.0, detail=6.0, rough=0.62)
    col = _mix_rgb(N, L, _map_range(N, L, st, 0.60, 0.72, 0.0, 0.5), col, (0.20, 0.075, 0.05))
    # 邊緣發黃變暗
    col = _mix_rgb(N, L, _math(N, L, 'MULTIPLY', att['wear'].outputs['Fac'], 0.6, clamp=True), col, (0.09, 0.024, 0.009))
    # 不同批的朱砂紙褪色程度不同。
    col = _mix_rgb(N,L,1.0,col,_ramp(N,L,att['tv'].outputs['Fac'],[(0.10,(0.26,0.17,0.16)),(0.88,(1.1,0.96,0.83))]),mode='MULTIPLY')
    # 捏折處與繩套下方留深色，向下的紙面才有日曬褪色。
    crease = N.new('ShaderNodeAttribute')
    crease.attribute_name = 'crease'
    col = _mix_rgb(N, L, crease.outputs['Fac'], col, (0.025, 0.006, 0.003))
    col = _mix_rgb(N, L, 0.7, col, _ramp(N, L, st, [(0.34,(0.44,)*3),(0.67,(1.3,)*3)]), mode='MULTIPLY')
    # 小尺度：纖維＋晶粒
    fib = _noise(N, L, pos, scale=260.0, detail=6.0, rough=0.7, stretch=(1.0, 1.0, 4.0))
    col = _mix_rgb(N, L, 0.6, col, _ramp(N, L, fib, [(0.3, (0.88, 0.88, 0.88)), (0.7, (1.08, 1.08, 1.08))]), mode='MULTIPLY')
    L.new(col, B.inputs['Base Color'])
    L.new(_map_range(N, L, fib, 0, 1, 0.82, 0.95), B.inputs['Roughness'])
    B.inputs['Specular IOR Level'].default_value = 0.18
    nm = N.new('ShaderNodeNormalMap'); nm.uv_map = 'TagUV'; nm.inputs['Strength'].default_value = 0.6
    L.new(pn, nm.inputs['Color'])
    L.new(nm.outputs['Normal'], B.inputs['Normal'])
    return mat


def create_kraft_material(name='M_QN02h_Kraft_Proc'):
    """牛皮紙藥包：Paper001 明暗 × 黃褐，摺角和下緣手摸髒。"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    N, L = mat.node_tree.nodes, mat.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (5.0, 5.0, 5.0)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    pc = _img(N, L, TEX / 'Paper001/Paper001_2K-JPG_Color.jpg', mp.outputs['Vector'], proj='BOX')
    geom = N.new('ShaderNodeNewGeometry')
    lum = _photo_lum(N, L, pc, lo=0.6, hi=1.4, mean=0.92)
    att = N.new('ShaderNodeAttribute'); att.attribute_name = 'tv'
    base = _ramp(N, L, att.outputs['Fac'], [(0.0, (0.080, 0.032, 0.009)), (1.0, (0.15, 0.075, 0.024))])
    col = _mix_rgb(N, L, 1.0, base, lum, mode='MULTIPLY')
    st = _noise(N, L, geom.outputs['Position'], scale=30.0, detail=6.0, rough=0.65)
    col = _mix_rgb(N, L, _map_range(N, L, st, 0.55, 0.75, 0.0, 0.55), col, (0.15, 0.09, 0.045))
    fold = N.new('ShaderNodeAttribute')
    fold.attribute_name = 'flap'
    col = _mix_rgb(N,L,fold.outputs['Fac'],col,(0.025,0.009,0.002))
    cav = _map_range(N, L, geom.outputs['Pointiness'], 0.47, 0.51, 0.5, 0.0)
    col = _mix_rgb(N, L, cav, col, (0.10, 0.06, 0.03))
    L.new(col, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.9
    B.inputs['Specular IOR Level'].default_value = 0.2
    bmp = N.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.3
    L.new(st, bmp.inputs['Height']); L.new(bmp.outputs['Normal'], B.inputs['Normal'])
    return mat


def create_rope_material(name='M_QN02h_Rope_Proc'):
    """麻繩：Rope001 掃描明暗 × 灰黃麻色，沿繩長貼；越靠桿越髒。"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    N, L = mat.node_tree.nodes, mat.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'RopeUV'
    rc = _img(N, L, TEX / 'Rope001/Rope001_2K-JPG_Color.jpg', uv.outputs['UV'])
    rn = _img(N, L, TEX / 'Rope001/Rope001_2K-JPG_NormalGL.jpg', uv.outputs['UV'], 'Non-Color')
    lum = _photo_lum(N, L, rc, mean=0.42)
    att = N.new('ShaderNodeAttribute'); att.attribute_name = 'tv'
    base = _ramp(N, L, att.outputs['Fac'], [(0.0, (0.16, 0.12, 0.075)), (1.0, (0.27, 0.21, 0.13))])
    col = _mix_rgb(N, L, 1.0, base, lum, mode='MULTIPLY')
    g = N.new('ShaderNodeAttribute'); g.attribute_name = 'grime'
    col = _mix_rgb(N, L, _math(N, L, 'MULTIPLY', g.outputs['Fac'], 0.6, clamp=True), col, (0.06, 0.045, 0.03))
    L.new(col, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.92
    B.inputs['Specular IOR Level'].default_value = 0.15
    nm = N.new('ShaderNodeNormalMap'); nm.uv_map = 'RopeUV'; nm.inputs['Strength'].default_value = 0.8
    L.new(rn, nm.inputs['Color']); L.new(nm.outputs['Normal'], B.inputs['Normal'])
    return mat


def create_gourd_material(name='M_QN02h_Gourd_Proc'):
    """乾葫蘆：黃褐表皮，腰身和底部摸得較深，細斑點。"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    N, L = mat.node_tree.nodes, mat.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    geom = N.new('ShaderNodeNewGeometry'); pos = geom.outputs['Position']
    big = _noise(N, L, pos, scale=12.0, detail=4.0, rough=0.55)
    col = _ramp(N, L, big, [(0.3, (0.065, 0.022, 0.004)), (0.7, (0.23, 0.095, 0.019))])
    sp = _noise(N, L, pos, scale=180.0, detail=3.0, rough=0.5)
    col = _mix_rgb(N, L, _map_range(N, L, sp, 0.62, 0.70, 0.0, 0.6), col, (0.12, 0.06, 0.025))
    att = N.new('ShaderNodeAttribute'); att.attribute_name = 'grime'
    col = _mix_rgb(N, L, att.outputs['Fac'], col, (0.10, 0.055, 0.025))
    L.new(col, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.55
    bmp = N.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.15
    L.new(sp, bmp.inputs['Height']); L.new(bmp.outputs['Normal'], B.inputs['Normal'])
    return mat


def _empty_groups():
    return {'body_wood': [], 'body_brass': [], 'body_paper': [], 'open_drawers': {}, 'detail_herbs': [], 'detail_pins': []}


def _save_source(name):
    d = HERE / 'blend'
    d.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(d / f'{name}.blend'))


# =============================================================================
# QN02f 多寶格（1.22 × 0.36 × 2.10 m）— shelf-three-view-cand-1.png
# =============================================================================
def build_qn02f_shelf(save_blend=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    mw = create_cabinet_wood_material('M_QN02f_Wood_Proc')
    mb = create_aged_brass_material('M_QN02f_Brass_Proc')
    g = _empty_groups()
    seed = [3300]

    def P(name, c, s, axis, **kw):
        seed[0] += 1
        kw.setdefault('chamfer', 0.0034)
        kw.setdefault('subdiv_len', 0.16)
        kw.setdefault('plane_wobble', 0.0005)
        o = hewn_plank(name, c, s, mw, grain_axis=axis, seed=seed[0], **kw)
        g['body_wood'].append(o)
        return o

    PX, PY, PW = 0.5575, 0.145, 0.055          # 角柱中心、寬
    IX = PX - PW / 2                            # 內緣 0.53
    TOP_RAIL_Z0, TOP_RAIL_Z1 = 2.015, 2.068
    LEDGE_Z0, LEDGE_Z1 = 0.800, 0.842
    BOT_Z0, BOT_Z1 = 0.096, 0.139
    BACK_Y = 0.158                              # 背板中心 y（厚 0.016）
    rng = Random(77)

    # 1. 角柱、頂冠、上中下橫枋
    for sx in (-1, 1):
        for sy in (-1, 1):
            P(f'Post_{"L" if sx < 0 else "R"}{"F" if sy < 0 else "B"}', (sx * PX, sy * PY, 2.073 / 2), (PW, PW, 2.073), 2,
              wear_amp=1.15 if sy < 0 else 0.6, grime_floor=True, subdiv_len=0.18)
    P('Cornice', (0.0, -0.002, 2.085), (1.22, 0.356, 0.030), 0, wear_amp=1.0, grime_floor=False, chamfer=0.0045)
    for tag, z0, z1, floor in (('Top', TOP_RAIL_Z0, TOP_RAIL_Z1, False), ('Bot', BOT_Z0, BOT_Z1, True)):
        for sy, ft in ((-1, 'F'), (1, 'B')):
            P(f'Rail_{tag}_{ft}', (0.0, sy * PY - (0.002 if sy > 0 else 0.0), (z0 + z1) / 2), (2 * IX + 0.004, 0.040 if sy < 0 else 0.034, z1 - z0), 0,
              wear_amp=0.9 if sy < 0 else 0.5, grime_floor=floor)
        for sx in (-1, 1):
            P(f'SideRail_{tag}_{"L" if sx < 0 else "R"}', (sx * PX, 0.0, (z0 + z1) / 2), (0.040, 2 * PY - PW + 0.004, z1 - z0 - 0.004), 1,
              wear_amp=0.6, grime_floor=floor)
    # 中腰：前橫枋＋檯板（上櫃底），背和側也有一道中腰枋（背面圖中段那條）
    P('Rail_Mid_F', (0.0, -PY, 0.786), (2 * IX + 0.004, 0.036, 0.030), 0, wear_amp=0.9, grime_floor=False)
    P('Ledge', (0.0, -0.004, (LEDGE_Z0 + LEDGE_Z1) / 2), (2 * IX + 0.010, 0.318, LEDGE_Z1 - LEDGE_Z0), 0,
      wear_amp=1.25, grime_floor=False, chamfer=0.004)
    P('Rail_Mid_B', (0.0, PY, 0.80), (2 * IX + 0.004, 0.036, 0.075), 0, wear_amp=0.4, grime_floor=False)
    for sx in (-1, 1):
        P(f'SideRail_Mid_{"L" if sx < 0 else "R"}', (sx * PX, 0.0, 0.80), (0.038, 2 * PY - PW + 0.004, 0.070), 1, wear_amp=0.5, grime_floor=False)

    # 穿榫頭（立柱外側露出的方榫，三視圖每道橫枋兩端都有）
    for z in ((TOP_RAIL_Z0 + TOP_RAIL_Z1) / 2, 0.80, (BOT_Z0 + BOT_Z1) / 2):
        for sx in (-1, 1):
            for sy in (-1, 1):
                seed[0] += 1
                o = hewn_plank(f'Detail_Tenon_{len(g["detail_pins"]):02d}', (sx * (PX + PW / 2 + 0.003), sy * PY, z), (0.010, 0.020, 0.024), mw,
                               grain_axis=0, chamfer=0.0016, wear_amp=1.2, plane_wobble=0.0002, subdiv_len=0.05, tv=0.8, seed=seed[0], grime_floor=(z < 0.3))
                g['detail_pins'].append(o)

    # 2. 背板直拼（上下兩段，中腰枋分開）、側板直拼
    def plank_row(prefix, x0, x1, z0, z1, y, n, axis_thick='y'):
        w = (x1 - x0) / n
        for i in range(n):
            # 搭接：每片比格寬 6 mm、前後交錯 3 mm（像企口板），縫看得到但不透光
            cx = x0 + w * (i + 0.5)
            ww = w + 0.006
            cx += (-0.003 if i == 0 else 0.003 if i == n - 1 else 0.0)   # 兩端那片伸進角柱 6 mm
            off = 0.003 if i % 2 else 0.0
            zz0, zz1 = (z0 + 0.004, z1 - 0.004) if i % 2 else (z0, z1)
            tv = rng.uniform(0.15, 0.95)
            if axis_thick == 'y':
                P(f'{prefix}_{i:02d}', (cx, y + off, (zz0 + zz1) / 2), (ww, 0.016, zz1 - zz0), 2, tv=tv, wear_amp=0.35, grime_floor=(z0 < 0.3), subdiv_len=0.22)
            else:
                sgn = 1 if y > 0 else -1
                P(f'{prefix}_{i:02d}', (y + sgn * off, cx, (zz0 + zz1) / 2), (0.016, ww, zz1 - zz0), 2, tv=tv, wear_amp=0.35, grime_floor=(z0 < 0.3), subdiv_len=0.22)
    plank_row('BackUpper', -IX, IX, LEDGE_Z1 - 0.004, TOP_RAIL_Z0 + 0.009, BACK_Y, 8)
    plank_row('BackLower', -IX, IX, BOT_Z0 + 0.010, 0.771, BACK_Y, 8)
    for sx in (-1, 1):
        s = 'L' if sx < 0 else 'R'
        plank_row(f'Side{s}Upper', -PY + PW / 2, PY - PW / 2, LEDGE_Z1 - 0.004, TOP_RAIL_Z0 + 0.009, sx * PX, 3, axis_thick='x')
        plank_row(f'Side{s}Lower', -PY + PW / 2, PY - PW / 2, BOT_Z1 - 0.010, 0.771, sx * PX, 3, axis_thick='x')
    P('CupboardFloor', (0.0, 0.0, BOT_Z1 + 0.008), (2 * IX + 0.004, 2 * PY - 0.030, 0.020), 0, wear_amp=0.2, grime_floor=True)

    # 3. 錯落格：層板（z 為頂面）與豎隔板 — 照 cand-1 量出來的位置
    SH_T, SH_Y0, SH_Y1 = 0.022, -0.158, BACK_Y - 0.006
    shelves = [  # (x0, x1, z_top)
        (-IX, 0.043, 1.745),
        (0.224, IX, 1.700),
        (-0.308, 0.350, 1.535),
        (-IX, 0.070, 1.343),
        (-0.034, IX, 1.207),
        (-IX, -0.056, 1.087),
    ]
    for i, (x0, x1, zt) in enumerate(shelves):
        x0, x1 = x0 - 0.002, x1 + 0.002
        P(f'Shelf_{i + 1}', ((x0 + x1) / 2, (SH_Y0 + SH_Y1) / 2, zt - SH_T / 2), (x1 - x0, SH_Y1 - SH_Y0, SH_T), 0,
          wear_amp=1.3, grime_floor=False, chamfer=0.0038, tv=rng.uniform(0.3, 0.9))
    dividers = [  # (x 中心, z0, z1)
        (0.0555, 1.535, TOP_RAIL_Z0),
        (0.2120, 1.700, TOP_RAIL_Z0),
        (-0.3200, 1.343, 1.745 - SH_T),
        (0.3375, 1.207, 1.535 - SH_T),
        (-0.0450, LEDGE_Z1, 1.343 - SH_T),
    ]
    for i, (dx, z0, z1) in enumerate(dividers):
        z0, z1 = z0 - 0.002, z1 + 0.002
        P(f'Divider_{i + 1}', (dx, (SH_Y0 + 0.003 + SH_Y1) / 2, (z0 + z1) / 2), (0.022, SH_Y1 - SH_Y0 - 0.003, z1 - z0), 2,
          wear_amp=1.1, grime_floor=False, tv=rng.uniform(0.3, 0.9))

    # 4. 下櫃兩扇框板門（門梃＋冒頭＋直拼心板），門面退 1 cm
    DZ0, DZ1 = BOT_Z1 + 0.004, 0.768
    DY = -0.152            # 門中心 y
    for side, x0, x1 in (('L', -IX + 0.003, -0.003), ('R', 0.003, IX - 0.003)):
        w, h = x1 - x0, DZ1 - DZ0
        cx = (x0 + x1) / 2
        inner = x1 if side == 'L' else x0          # 靠中縫那根梃有拉環，磨得最多
        pull_c = (inner - (0.040 if side == 'L' else -0.040), 0.520)
        for nm_, c, s, ax in (
            ('StileOut', (x0 + 0.026 if side == 'L' else x1 - 0.026, DY, (DZ0 + DZ1) / 2), (0.052, 0.022, h), 2),
            ('StileIn', (x1 - 0.026 if side == 'L' else x0 + 0.026, DY, (DZ0 + DZ1) / 2), (0.052, 0.022, h), 2),
            ('RailTop', (cx, DY, DZ1 - 0.025), (w - 0.104 + 0.004, 0.020, 0.050), 0),
            ('RailBot', (cx, DY, DZ0 + 0.030), (w - 0.104 + 0.004, 0.020, 0.060), 0),
        ):
            seed[0] += 1
            o = hewn_plank(f'Door{side}_{nm_}', c, s, mw, grain_axis=ax, chamfer=0.003, wear_amp=1.15, plane_wobble=0.0004,
                           subdiv_len=0.14, seed=seed[0], grime_floor=True, wear_front_only=True,
                           pull_wear_center=(pull_c[0] - c[0], pull_c[1] - c[2]))
            g['body_wood'].append(o)
        # 心板：三條直拼，退後 6 mm
        pw = (w - 0.104) / 3
        for k in range(3):
            seed[0] += 1
            o = hewn_plank(f'Door{side}_Panel_{k}', (x0 + 0.052 + pw * (k + 0.5), DY + 0.006, (DZ0 + 0.060 + DZ1 - 0.050) / 2),
                           (pw - 0.002, 0.012, h - 0.110 + 0.004), mw, grain_axis=2, chamfer=0.0018, wear_amp=0.5,
                           plane_wobble=0.0006, subdiv_len=0.16, tv=rng.uniform(0.2, 0.9), seed=seed[0], grime_floor=True)
            g['body_wood'].append(o)
        g['body_brass'].append(build_brass_pull_assembly(f'Pull_{side}', (pull_c[0], DY - 0.011, pull_c[1]), mb, seed=seed[0]))

    if save_blend:
        _save_source('QN02f_Shelf')
    return g, (mw, mb, None, None)


# =============================================================================
# QN02g 匾額（1.30 × 0.42 × 約 0.05 m，上緣兩個鐵環）— plaque-three-view-cand-2.png
# =============================================================================
def build_qn02g_plaque(save_blend=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    mw = create_plaque_wood_material()
    mi = create_old_iron_material()
    g = _empty_groups()
    seed = [4400]
    W, H, T = 1.30, 0.42, 0.030

    def P(name, c, s, axis, **kw):
        seed[0] += 1
        kw.setdefault('chamfer', 0.0035)
        kw.setdefault('subdiv_len', 0.12)
        kw.setdefault('plane_wobble', 0.0007)
        kw.setdefault('grime_floor', False)
        o = hewn_plank(name, c, s, mw, grain_axis=axis, seed=seed[0], **kw)
        g['body_wood'].append(o)
        return o

    # 三片橫拼板（背面看得到縫），中間那片稍厚 1 mm、略翹
    hs = [0.145, 0.132, 0.143]
    z = 0.0
    for i, h in enumerate(hs):
        P(f'Board_{i}', (0.0, 0.0 + (0.0006 if i == 1 else 0.0), z + h / 2), (W, T + (0.001 if i == 1 else 0.0), h + (0.001 if i == 1 else 0.0)), 0,
          wear_amp=0.8, tv=0.3 + 0.25 * i)
        z += h
    # 起線邊框（正面凸 12 mm）
    FW, FT = 0.036, 0.012
    FY = -T / 2 - FT / 2 + 0.001
    P('Frame_Top', (0.0, FY, H - FW / 2), (W, FT, FW), 0, wear_amp=1.3, chamfer=0.004)
    P('Frame_Bot', (0.0, FY, FW / 2), (W, FT, FW), 0, wear_amp=1.4, chamfer=0.004)
    for sx in (-1, 1):
        P(f'Frame_{"L" if sx < 0 else "R"}', (sx * (W / 2 - FW / 2), FY, H / 2), (FW, FT, H - 2 * FW + 0.002), 2, wear_amp=1.3, chamfer=0.004)
    # Narrow raised inner bead casts a shadow along the inset boards.
    for side in (-1,1):
        P(f'Bead_H{side}',(0.,FY+.002,H/2+side*.169),(W-.072,.009,.010),0,
          chamfer=.0024,wear_amp=1.55,plane_wobble=.00015,tv=.76)
        P(f'Bead_V{side}',(side*.609,FY+.002,H/2),(.010,.009,.328),2,
          chamfer=.0024,wear_amp=1.4,plane_wobble=.00015,tv=.68)
    # 背撐兩條
    for sx in (-1, 1):
        P(f'Batten_{"L" if sx < 0 else "R"}', (sx * 0.43, T / 2 + 0.009, H / 2), (0.070, 0.018, H - 0.010), 2, wear_amp=0.5, tv=0.15)

    # 鐵件：框四角＋背撐各兩枚釘（圓頭），上緣兩個帶墊片的環
    rng = Random(9)
    nails = []
    for sx in (-1, 1):
        for zz in (FW / 2, H - FW / 2):
            nails.append(((sx * (W / 2 - FW / 2), FY - FT / 2, zz), (0, -1, 0)))
        for zz in (0.06, H - 0.06):
            nails.append(((sx * 0.43, T / 2 + 0.018, zz), (0, 1, 0)))
    for i, (p, d) in enumerate(nails):
        prof = [(0.0075, -0.003), (0.0080, 0.0), (0.0068, 0.0026), (0.0038, 0.0044), (0.0, 0.0049)]
        o = lathe(f'Nail_{i}', prof, mi, segs=10, attrs={'tv': rng.random(), 'wear': 0.3, 'grime': 0.4})
        o.location = p
        o.rotation_euler = (math.radians(90) * (-d[1]), 0, 0)
        o.scale = (1.4, 1.4, 1.15)
        g['body_brass'].append(o)
    for sx in (-1, 1):
        x = sx * 0.43
        # 墊片（壓在上緣、往背面折下）
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * 0.032, v.co.y * 0.030, v.co.z * 0.004))
        o = _mesh_obj(f'RingPlate_{sx}', bm, mi, {'tv': 0.5, 'wear': 0.2, 'grime': 0.3})
        o.location = (x, 0.0, H + 0.0015)
        g['body_brass'].append(o)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * 0.022, v.co.y * 0.010, v.co.z * 0.020))
        o = _mesh_obj(f'RingEye_{sx}', bm, mi, {'tv': 0.5, 'wear': 0.3, 'grime': 0.3})
        o.location = (x, 0.004, H + 0.008)
        g['body_brass'].append(o)
        g['body_brass'].append(torus(f'Ring_{sx}', (x, 0.004, H + 0.040), (1, 0, 0), (0, 0, 1), 0.024, 0.0045, mi, seg_u=20, seg_v=8,
                                     attrs={'tv': 0.4, 'wear': 0.5, 'grime': 0.2}))
    if save_blend:
        _save_source('QN02g_Plaque')
    return g, (mw, mi, None, None)


# =============================================================================
# QN02h 藥籤吊桿（桿長 2.5 m，吊繩上端間距 2.433 m 對上藥鋪兩根樑）— tagrod-three-view-cand-2.png
# =============================================================================
def _tag(name, x, top_z, w, h, mat, rng, tilt):
    """一張紅紙籤：細分 4×14 的薄片，下半往前捲、上端打孔處有摺痕，下緣撕口。"""
    bm = bmesh.new()
    nu, nv = 6, 16
    crease = {}
    # 摺過的舊籤有一道斜摺，較新的只留上緣捏痕。
    idx = int(name.split('_')[-1])
    folded = idx in (0, 4, 7, 10, 15)
    crop = (0.08, 0.60, 0.21, 0.37)[idx % 4]
    lean = (.013,-.012,.004,-.006,.009,-.009,.005)[idx%7]
    folded_corner = idx in (0,4,7,11,14)
    tear_i = 1 if idx%2 else nu-1
    th = 0.0012
    uvl = bm.loops.layers.uv.new('TagUV')
    curl = rng.uniform(0.006, 0.028) * rng.choice((1, 1, -1))
    twist = rng.uniform(-0.25, 0.25)
    torn = rng.random() < 0.45
    tear_side = rng.choice((-1, 1))
    fade_dir = rng.uniform(0.5, 1.0)
    verts = {}
    attrs_w, attrs_f = {}, {}
    for side in (0, 1):
        for j in range(nv + 1):
            t = j / nv                        # 0 上 1 下
            for i in range(nu + 1):
                s = i / nu - 0.5
                zz = -t * h
                # 下緣撕口：最下一排隨機往上縮；缺角
                if j == nv:
                    zz += rng.uniform(0.0, 0.010) if side == 0 else 0.0
                    if idx in (3,6,10,15) and i==tear_i:
                        zz += .015
                    if torn and s * tear_side > 0.1:
                        zz += 0.025 * (s * tear_side)
                corner = max(0, (abs(s) - 0.29) / 0.21)
                dogear = max(0, (s * tear_side - 0.19) / 0.31) * max(0, 1 - (1-t)*9)
                zz -= 0.021 * crop * corner * max(0, 1-t*12)
                # A diagonal fold near one corner raises the tip, but leaves the opposite edge taut.
                dogear = max(0., (t-.82) / .18 - (0.5-s*tear_side)*2.2)
                zz += (.052 if folded_corner else .007)*dogear**2
                zz += .014*s*math.sin(idx*2.2)*t
                xx = s * w * (1 - 0.28 * crop * max(0, 1-t*12) - 0.18 * dogear) + lean*t + .008*math.sin(t*3.14)*twist
                yy = curl * (t ** 2) + 0.004 * math.sin(t * 9.0 + s * 3.0) * t + twist * s * w * t
                pinch = max(0,1-abs(s)*4) * max(0,1-t*5)
                fold = max(0, 1 - abs(t - (0.22 + 0.52*(fade_dir-0.5)*2 + s*twist*0.97))*15)
                yy += 0.001*pinch - 0.005*fold*folded - (.038 if folded_corner else .008)*dogear - (.012+.014*math.cos(idx))*t**8 + .006*math.sin(8*s+idx)*t**2
                crease[side,i,j] = min(1, pinch + fold*0.47*folded + .68*folded_corner*max(0.,1.-abs(dogear-.34)*3.1))
                yy += (side - 0.5) * th
                verts[(side, i, j)] = bm.verts.new((xx, yy, top_z + zz))
                attrs_w[(side, i, j)] = max(0.0, 1.0 - min(i, nu - i, j, nv - j) * 1.4) if True else 0
                attrs_f[(side, i, j)] = min(1.0, max(0.0, (t - 0.3) * 1.4)) * fade_dir
    if True:
        bm.verts.index_update()
    # 下緣撕口那一排，兩面要一致
    for i in range(nu + 1):
        a, b = verts[(0, i, nv)], verts[(1, i, nv)]
        b.co.z = a.co.z
    for side in (0, 1):
        for j in range(nv):
            for i in range(nu):
                q = [verts[(side, i, j)], verts[(side, i + 1, j)], verts[(side, i + 1, j + 1)], verts[(side, i, j + 1)]]
                if side == 1:
                    q = q[::-1]
                f = bm.faces.new(q)
                for lp in f.loops:
                    co = lp.vert.co
                    lp[uvl].uv = (co.x / 0.5 + x, (co.z - top_z) / 0.5)
    # 側邊封口
    for j in range(nv):
        for i in (0, nu):
            q = [verts[(0, i, j)], verts[(0, i, j + 1)], verts[(1, i, j + 1)], verts[(1, i, j)]]
            bm.faces.new(q if i == nu else q[::-1])
    for i in range(nu):
        for j in (0, nv):
            q = [verts[(0, i, j)], verts[(1, i, j)], verts[(1, i + 1, j)], verts[(0, i + 1, j)]]
            bm.faces.new(q if j == 0 else q[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table()
    order = sorted(verts.items(), key=lambda kv: kv[1].index)
    wear = [attrs_w[k] for k, _ in order]
    fade = [attrs_f[k] for k, _ in order]
    o = _mesh_obj(name, bm, mat, {'tv': rng.random(), 'wear': wear, 'fade': fade, 'crease': [crease[k] for k,_ in order]})
    for face in o.data.polygons:
        face.use_smooth = face.index < 2*nu*nv
    o.location = (x, 0.0, 0.0)
    o.rotation_euler = (0, 0, tilt)
    return o


def _parcel(name, x, top_z, mat_k, mat_r, rng, g):
    """小牛皮紙藥包：鼓起的方包＋十字綁繩。"""
    w, d, h = rng.uniform(0.115, 0.135), rng.uniform(0.075, 0.090), rng.uniform(0.13, 0.15)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=5, use_grid_fill=True)
    for v in bm.verts:
        p = v.co.copy()
        bulge = 1.0 + 0.28 * (1 - (2 * p.x) ** 2) * (1 - (2 * p.z) ** 2)
        bulge -= 0.13 * (max(0,1-6*abs(p.x)) + max(0,1-6*abs(p.z)))
        v.co = Vector((p.x * w, p.y * d * bulge, p.z * h)) + Vector((x, 0, top_z - h / 2))
        v.co += Vector((noise.noise(v.co * 60) * 0.0015, noise.noise(v.co * 61) * 0.0015, 0))
    # 紙包兩側回折，上下三角紙瓣被綁繩壓在包身上。
    bm.verts.index_update()
    flap = []
    for v in sorted(bm.verts,key=lambda v:v.index):
        u = abs((v.co.x-x)/w)
        t = abs((v.co.z-top_z+h/2)/h)
        line = max(0,1-abs(t-u)*7) if abs(v.co.y)>d*0.35 else 0
        flap.append(0.71*line)
        v.co.y *= 1-0.065*line
    o = _mesh_obj(name, bm, mat_k, {'tv': rng.random(),'flap':flap}, smooth=True)
    g.append(o)
    # 十字繩
    zc = top_z - h / 2
    # 繩子沿方包四邊繞過，在正面交叉打結。
    for axis in 'HV':
        pts = []
        for k in range(24):
            a = math.tau*k/24
            u,v = math.cos(a),math.sin(a)
            m = max(abs(u),abs(v))
            u,v = u/m,v/m
            y = (0.5*d*(0.87 + 0.28*(1-u*u) - 0.13*max(0,1-3*abs(u))) + 0.002)*v
            pts.append((x+(w/2+0.001)*u,y,zc) if axis=='H' else (x,y,zc+(h/2+0.001)*u))
        g.append(tube(f'{name}_Tie{axis}',pts,0.0034,mat_r,segs=6,closed=True,cap=False,attrs={'tv':0.12,'grime':0.75}))
    for side in (-1,1):
        pts=[(x,-d*0.52,zc),(x+side*0.012,-d*0.60,zc+0.013),(x+side*0.024,-d*0.62,zc+0.007),
             (x+side*0.015,-d*0.63,zc-0.002),(x,-d*0.57,zc),(x+side*0.016,-d*0.61,zc-0.025)]
        g.append(tube(f'{name}_Knot{side}',pts,0.003,mat_r,segs=6,attrs={'tv':0.1,'grime':0.8}))
    return h


def build_qn02h_tagrod(save_blend=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    mw = create_cabinet_wood_material('M_QN02h_Wood_Proc')
    mp = create_red_paper_material()
    mk = create_kraft_material()
    mr = create_rope_material()
    mg = create_gourd_material()
    g = _empty_groups()
    hw = g['body_paper']
    rng = Random(2025)
    ROD_R, ROD_L = 0.0175, 2.50
    BEAM_HALF = 7.3 / 6          # 兩根樑在 x = ±1.2167
    CORD_H = 0.65

    # 1. 木桿（微彎、兩端略細），WoodGrain UV 沿長度
    pts = [(-ROD_L / 2 + ROD_L * k / 24, 0.0, -0.006 * math.sin(math.pi * k / 24)) for k in range(25)]
    rod = tube('Rod', pts, ROD_R, mw, segs=12, uv_name='WoodGrain', uv_period=0.84,
               attrs=None, taper=lambda t: 0.92 + 0.08 * math.sin(math.pi * t))
    me = rod.data
    n = len(me.vertices)
    wear = []
    grime = []
    for v in me.vertices:
        # 繩子綁的地方和中段手摸處磨亮；上面朝天的一側積灰
        near_cord = min(abs(v.co.x - BEAM_HALF), abs(v.co.x + BEAM_HALF))
        wear.append(max(0.0, 1.0 - near_cord / 0.06) * 0.9 + (0.25 if v.co.z < -0.010 else 0.0))
        grime.append(0.55 if v.co.z > ROD_R * 0.6 else 0.1)
    _set_point_attr(me, 'tv', [0.22] * n)
    _set_point_attr(me, 'wear', [min(1.0, w) for w in wear])
    _set_point_attr(me, 'grime', grime)
    g['body_wood'].append(rod)

    # 2. 吊繩：兩端纏 5 圈，往上 0.65 m，頂端一個繩圈
    for sx in (-1, 1):
        x0 = sx * BEAM_HALF
        wrap = []
        for k in range(5 * 10 + 1):
            a = math.tau * k / 10
            wrap.append((x0 - sx * 0.012 + sx * 0.0055 * k / 10, (ROD_R + 0.0055) * math.cos(a), (ROD_R + 0.0055) * math.sin(a)))
        hw.append(tube(f'CordWrap_{sx}', wrap, 0.0055, mr, segs=6, attrs={'tv': 0.4, 'grime': 0.5}))
        up = [(x0 + sx * 0.010, 0.0, ROD_R + 0.004)]
        for k in range(1, 9):
            t = k / 8
            up.append((x0 + sx * 0.010 * (1 - t) + 0.003 * math.sin(t * 7), 0.002 * math.sin(t * 5), ROD_R + 0.004 + t * (CORD_H - 0.05)))
        hw.append(tube(f'Cord_{sx}', up, 0.0055, mr, segs=7, attrs={'tv': 0.55, 'grime': 0.15}))
        loop_c = (x0, 0.0, ROD_R + CORD_H - 0.02)
        hw.append(torus(f'CordLoop_{sx}', loop_c, (1, 0, 0), (0, 0, 1), 0.028, 0.0042, mr, seg_u=14, seg_v=6, attrs={'tv': 0.5, 'grime': 0.1}))
        # 繩結（鼓起一團）
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.010)
        for v in bm.verts:
            v.co = Vector((v.co.x * 0.9, v.co.y, v.co.z * 1.3)) + Vector((x0, 0, ROD_R + CORD_H - 0.055))
        hw.append(_mesh_obj(f'CordKnot_{sx}', bm, mr, {'tv': 0.45, 'grime': 0.2}, smooth=True))

    # 3. 籤與紙包、葫蘆（cand-2 由左到右的排列）
    seq = 'TTPTTGTTPTTTPTTT'
    xs_ = [-1.12 + 2.24 * i / (len(seq) - 1) for i in range(len(seq))]
    for i, (kind, x) in enumerate(zip(seq, xs_)):
        x += rng.uniform(-0.018, 0.018)
        drop = rng.uniform(0.040, 0.098)
        top = -ROD_R - drop
        # 短繩套：兩股從桿下繞上來到籤頂
        c = ROD_R + 0.0045
        loop = [(x - 0.008, 0.0, top + 0.003), (x - 0.007, -0.006, -ROD_R * 0.6), (x - 0.003, -c * 0.92, -c * 0.38), (x, -c, 0.0),
                (x + 0.001, -c * 0.7, c * 0.7), (x + 0.003, 0.0, c), (x + 0.005, c * 0.7, c * 0.7), (x + 0.006, c, 0.0),
                (x + 0.007, c * 0.92, -c * 0.38), (x + 0.0075, 0.006, -ROD_R * 0.6), (x + 0.008, 0.0, top + 0.003)]
        hw.append(tube(f'Hang_{i:02d}', loop, 0.0032, mr, segs=5, attrs={'tv': rng.random(), 'grime': 0.25}, uv_period=0.04))
        # 繩頭壓在紙張上緣，兩圈橫纏收束。
        for j in range(2):
            hw.append(torus(f'Binding_{i}_{j}', (x,0,top+0.009+j*0.005), (1,0,0),(0,1,0),0.009,0.003,mr,
                            seg_u=10,seg_v=5,attrs={'tv':0.2,'grime':0.8}))
        if kind == 'T':
            # Twine is doubled through the paper and tied off on the face.
            end = -1 if i%2 else 1
            tie = [(x,0.,top+.012),(x-.006,-.005,top+.003),(x,-.008,top-.013),
                   (x+.007,-.005,top-.004),(x+.004,.002,top+.009),
                   (x+.001,-.009,top+.004),(x+.011*end,-.012,top-.014),(x+.016*end,-.010,top-.021-.004*(i%4))]
            hw.append(tube(f'TagTie_{i}',tie,.0022,mr,segs=5,attrs={'tv':.18,'grime':.55}))
            w = rng.uniform(0.096, 0.126)
            h = rng.uniform(0.31, 0.45)
            hw.append(_tag(f'Tag_{i:02d}', x, top + 0.004, w, h, mp, rng, tilt=rng.uniform(-0.36, 0.36)))
        elif kind == 'P':
            _parcel(f'Parcel_{i:02d}', x, top + 0.004, mk, mr, rng, hw)
        else:
            prof = [(0.0, 0.0), (0.020, 0.004), (0.033, 0.022), (0.036, 0.045), (0.030, 0.066), (0.016, 0.080),
                    (0.013, 0.086), (0.020, 0.100), (0.022, 0.114), (0.017, 0.126), (0.008, 0.134), (0.0072, 0.150), (0.0072, 0.158), (0.0, 0.160)]
            prof = [(r * 1.4, zz * 1.4) for r, zz in prof]
            o = lathe(f'Gourd_{i:02d}', prof, mg, segs=14, attrs={'grime': 0.15})
            me = o.data
            _set_point_attr(me, 'grime', [0.5 if v.co.z < 0.028 or 0.105 < v.co.z < 0.129 else 0.08 for v in me.vertices])
            o.location = (x, 0.0, top + 0.004 - 0.152 * 1.4)
            o.rotation_euler = (rng.uniform(-0.06, 0.06), rng.uniform(-0.08, 0.08), 0)
            hw.append(o)
            for j in range(3):
                neck = o.location + o.rotation_euler.to_matrix() @ Vector((0,0,0.20+j*0.005))
                hw.append(torus(f'Neck_{j}',neck,(1,0,0),(0,1,0),0.011,0.003,mr,attrs={'tv':0.1,'grime':0.7}))

    _shift_all_to_floor(g['body_wood'] + hw)
    if save_blend:
        _save_source('QN02h_TagRod')
    return g, (mw, mp, None, None)


pipe.register_variant('shelf', 'QN02f_Shelf', build_qn02f_shelf, '多寶格（藥罐架）', 'art/references/QN02f/prompt.txt (shelf-three-view-cand-1.png)',
                      {'carcass_dimensions_m': [1.22, 0.36, 2.10], 'minTier': 'standard', 'collision': True, 'wood_size': 2048})
pipe.register_variant('plaque', 'QN02g_Plaque', build_qn02g_plaque, '匾額（舊木招牌，無字）', 'art/references/QN02g/prompt.txt (plaque-three-view-cand-2.png)',
                      {'carcass_dimensions_m': [1.30, 0.05, 0.42], 'minTier': 'standard', 'collision': False, 'wood_size': 1024})
pipe.register_variant('tagrod', 'QN02h_TagRod', build_qn02h_tagrod, '藥籤吊桿（褪色紅紙籤）', 'art/references/QN02h/prompt.txt (tagrod-three-view-cand-2.png)',
                      {'carcass_dimensions_m': [2.5, 0.04, 0.0], 'minTier': 'standard', 'collision': False, 'wood_size': 1024})

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['shelf']
    mode = argv[0]
    if '--preview' in argv:
        {'shelf': build_qn02f_shelf, 'plaque': build_qn02g_plaque, 'tagrod': build_qn02h_tagrod}[mode](save_blend=True)
    else:
        pipe.run_full_pipeline(mode)
