"""QN02b 百子櫃共用幾何與材質標準（木料、舊銅拉環、素紙籤、乾藥草）。
整面百子櫃（Full）與半面加開放層板（Half）共用此檔，鎖定同一套材質與榫卯風格。
Blender 4.5.3 LTS 相容。單位：公尺，+Z 朝上，正面朝 -Y。
"""
from pathlib import Path
from random import Random
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler, noise
import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parent))
import qn_oldwood   # r3：家具舊木灰褐底色

ROOT = Path(__file__).resolve().parents[3]
WOOD060_DIR = Path(__import__('os').environ.get('YC_PHOTO_TEX') or ROOT.parent / 'tooling' / 'textures') / 'Wood060'   # ambientCG CC0, kept outside the repo


# =============================================================================
# 1. 材質系統（多尺度木紋 + 磨邊 + 縫隙積灰 + 舊銅包漿 + 纖維素紙）
# =============================================================================

def _mix_rgb(nodes, links, fac, a, b, mode='MIX', clamp=True):
    n = nodes.new('ShaderNodeMixRGB')
    n.blend_type = mode
    n.use_clamp = clamp
    for i, val in enumerate((fac, a, b)):
        if isinstance(val, (int, float)):
            n.inputs[i].default_value = val
        elif isinstance(val, tuple):
            n.inputs[i].default_value = (*val, 1.0)
        else:
            links.new(val, n.inputs[i])
    return n.outputs['Color']


def _math(nodes, links, op, a, b=None, clamp=False):
    n = nodes.new('ShaderNodeMath')
    n.operation = op
    n.use_clamp = clamp
    for i, val in enumerate((a, b)):
        if val is None:
            continue
        if isinstance(val, (int, float)):
            n.inputs[i].default_value = val
        else:
            links.new(val, n.inputs[i])
    return n.outputs[0]


def _ramp(nodes, links, src, stops):
    r = nodes.new('ShaderNodeValToRGB')
    el = r.color_ramp.elements
    el[0].position, el[0].color = stops[0][0], (*stops[0][1], 1.0)
    el[1].position, el[1].color = stops[-1][0], (*stops[-1][1], 1.0)
    for pos, col in stops[1:-1]:
        e = el.new(pos)
        e.color = (*col, 1.0)
    links.new(src, r.inputs['Fac'])
    return r.outputs['Color']


def _map_range(nodes, links, src, fmin, fmax, tmin, tmax, smooth=True):
    n = nodes.new('ShaderNodeMapRange')
    n.interpolation_type = 'SMOOTHSTEP' if smooth else 'LINEAR'
    n.clamp = True
    n.inputs['From Min'].default_value = fmin
    n.inputs['From Max'].default_value = fmax
    n.inputs['To Min'].default_value = tmin
    n.inputs['To Max'].default_value = tmax
    links.new(src, n.inputs['Value'])
    return n.outputs['Result']


def _noise(nodes, links, vec, scale, detail=6.0, rough=0.6, stretch=None):
    v = vec
    if stretch is not None:
        mp = nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = stretch
        links.new(v, mp.inputs['Vector'])
        v = mp.outputs['Vector']
    t = nodes.new('ShaderNodeTexNoise')
    t.inputs['Scale'].default_value = scale
    t.inputs['Detail'].default_value = detail
    t.inputs['Roughness'].default_value = rough
    links.new(v, t.inputs['Vector'])
    return t.outputs['Fac']


def create_cabinet_wood_material(name='M_QN02b_Wood_Proc'):
    """QN02b 標準深暖褐老木材質：
    - 基底：ambientCG Wood060 2K 掃描（順向 UV，每塊板隨機偏移）
    - 大尺度：每塊板/抽屜的 tv 屬性深淺微調 + 空間斑駁
    - 中尺度：磨邊/手摸處（wear 屬性 + Pointiness）偏暖淺磨亮；凹處/門縫/近地腳（grime + AO）積灰變暗
    - 小尺度：細木紋裂縫加深 + 粗糙度磨亮對比（手摸處較滑 0.34，積灰處偏澀 0.84）
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    N = mat.node_tree.nodes
    L = mat.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')

    uv_wood = N.new('ShaderNodeUVMap')
    uv_wood.uv_map = 'WoodGrain'
    geom = N.new('ShaderNodeNewGeometry')
    obj_pos = geom.outputs['Position']

    # 讀取 Wood060 2K 掃描貼圖
    imgs = {}
    for key, cs in (('Color', 'sRGB'), ('Roughness', 'Non-Color'), ('NormalGL', 'Non-Color')):
        tex = N.new('ShaderNodeTexImage')
        img = bpy.data.images.load(str(WOOD060_DIR / f'Wood060_2K-JPG_{key}.jpg'), check_existing=True)
        img.colorspace_settings.name = cs
        try:
            img.pack()
        except Exception:
            pass
        tex.image = img
        L.new(uv_wood.outputs['UV'], tex.inputs['Vector'])
        imgs[key] = tex.outputs['Color']

    # 每塊木料個別色階 (tv)
    att_tv = N.new('ShaderNodeAttribute')
    att_tv.attribute_name = 'tv'
    att_wear = N.new('ShaderNodeAttribute')
    att_wear.attribute_name = 'wear'
    att_grime = N.new('ShaderNodeAttribute')
    att_grime.attribute_name = 'grime'

    # 1. 基色：深灰褐老藥櫃擦色（r4c：適度對比凸顯木紋纖維，去橘紅保留沉穩老木感）
    col = qn_oldwood.grey_photo(N, L, imgs['Color'], qn_oldwood.CABINET, contrast=1.25)

    # 2. 大中尺度木料自然斑駁 + 細裂紋（沿 WoodGrain UV 方向拉長，呼應 wood.jpg 的深淺條紋與節理）
    macro_streak = _noise(N, L, uv_wood.outputs['UV'], scale=2.2, detail=5.0, rough=0.60, stretch=(0.8, 7.5, 1.0))
    macro_mottle = _noise(N, L, obj_pos, scale=2.8, detail=5.0, rough=0.64)
    mottle_mix = _math(N, L, 'ADD', _math(N, L, 'MULTIPLY', macro_streak, 0.55), _math(N, L, 'MULTIPLY', macro_mottle, 0.45))
    mottle_tint = _ramp(N, L, mottle_mix, [
        (0.28, (0.60, 0.54, 0.48)),
        (0.50, (1.0, 1.0, 1.0)),
        (0.74, (1.30, 1.22, 1.10)),
    ])
    col = _mix_rgb(N, L, 0.82, col, mottle_tint, mode='MULTIPLY')

    # 細裂紋（順木紋 UV 的 U 軸拉長）
    crack_n = _noise(N, L, uv_wood.outputs['UV'], scale=6.0, detail=8.0, rough=0.70, stretch=(0.9, 32.0, 1.0))
    crack_mask = _ramp(N, L, crack_n, [
        (0.26, (0.26, 0.22, 0.19)),
        (0.37, (1.0, 1.0, 1.0)),
    ])
    col = _mix_rgb(N, L, 0.88, col, crack_mask, mode='MULTIPLY')

    # 3. 磨損與邊角露淺木（wear 屬性 × 低頻斑駁雜訊 + Pointiness 微邊緣；降頻避免軟木板碎點）
    wear_n = _noise(N, L, obj_pos, scale=4.2, detail=4.0, rough=0.55)
    wear_patch = _map_range(N, L, wear_n, 0.24, 0.70, 0.28, 1.0)
    # r3c：wear 是頂點屬性，抽屜面只有四角幾個頂點，角上的 0.45–1.0 會內插成整面都磨亮，蓋掉底色。
    # 只取 0.55 以上的部分（稜邊、拉環周圍才剩下來），中間的大面回到深色底
    wear_hi = _map_range(N, L, att_wear.outputs['Fac'], 0.55, 1.0, 0.0, 1.0)
    wear_comb = _math(N, L, 'MULTIPLY', wear_hi, wear_patch, clamp=True)
    pt_edge = _map_range(N, L, geom.outputs['Pointiness'], 0.504, 0.555, 0.0, 0.55)
    wear_total = _math(N, L, 'MAXIMUM', wear_comb, pt_edge, clamp=True)

    # 磨亮後的裸露灰褐舊木（適度保留底木紋與抽屜邊緣手磨溫潤感）
    worn_wood = qn_oldwood.grey_photo(N, L, imgs['Color'], qn_oldwood.CABINET_WORN, contrast=1.15)
    col = _mix_rgb(N, L, _math(N, L, 'MULTIPLY', wear_total, 0.55, clamp=True), col, worn_wood, mode='MIX')

    # 每塊抽屜/木板各自深淺與冷暖偏移（放在磨損混合後，避免 56 格抽屜差異被磨亮色蓋平）
    tv_tint = _ramp(N, L, att_tv.outputs['Fac'], [
        (0.0, (0.76, 0.78, 0.82)),
        (0.5, (1.00, 1.00, 1.00)),
        (1.0, (1.24, 1.14, 1.02)),
    ])
    col = _mix_rgb(N, L, 0.85, col, tv_tint, mode='MULTIPLY')

    # 4. 凹處與隙縫積灰變暗（Pointiness 凹角 + 幾何 grime 屬性）
    pt_cav = _map_range(N, L, geom.outputs['Pointiness'], 0.44, 0.50, 0.38, 1.0)
    cav_col = _ramp(N, L, pt_cav, [
        (0.0, (0.30, 0.26, 0.22)),
        (1.0, (1.0, 1.0, 1.0)),
    ])
    col = _mix_rgb(N, L, 0.80, col, cav_col, mode='MULTIPLY')

    # 底部近地腳、深槽與拉環座背微積灰/油垢
    grime_n = _noise(N, L, obj_pos, scale=9.5, detail=6.0, rough=0.65)
    grime_amt = _math(N, L, 'MULTIPLY', att_grime.outputs['Fac'], _map_range(N, L, grime_n, 0.22, 0.78, 0.52, 1.0), clamp=True)
    # r3c：積灰色原本寫死 (0.032, 0.024, 0.017)，底色調深後反而比木頭亮，積灰處變成淺斑；改成底色的 0.45 倍
    grime_col = tuple(c * 0.45 for c in qn_oldwood.CABINET)
    col = _mix_rgb(N, L, _math(N, L, 'MULTIPLY', grime_amt, 0.72, clamp=True), col, grime_col, mode='MIX')

    # 世界座標 0–30 cm 拖地水痕與踢腳發黑
    sep_z = N.new('ShaderNodeSeparateXYZ')
    L.new(geom.outputs['Position'], sep_z.inputs['Vector'])
    z_band = _map_range(N, L, sep_z.outputs['Z'], 0.06, 0.32, 1.0, 0.0)
    z_nz = _map_range(N, L, _noise(N, L, obj_pos, scale=3.5, detail=4.0, rough=0.55), 0.25, 0.75, 0.55, 1.0)
    z_grime = _math(N, L, 'MULTIPLY', z_band, z_nz, clamp=True)
    col = _mix_rgb(N, L, _math(N, L, 'MULTIPLY', z_grime, 0.72, clamp=True), col, (0.005, 0.004, 0.003), mode='MIX')

    L.new(col, B.inputs['Base Color'])

    # 5. 粗糙度：掃描基礎 + 手磨處變滑（~0.30）+ 積灰與近地水痕處變澀（<=0.95）
    r_scan = _map_range(N, L, imgs['Roughness'], 0.0, 1.0, 0.40, 0.78)
    r_worn = _math(N, L, 'SUBTRACT', r_scan, _math(N, L, 'MULTIPLY', wear_total, 0.24))
    r_final = _math(N, L, 'ADD', r_worn, _math(N, L, 'MULTIPLY', grime_amt, 0.18), clamp=True)
    r_clamped = _map_range(N, L, r_final, 0.0, 1.0, 0.28, 0.88)
    r_with_z = _math(N, L, 'MINIMUM', _math(N, L, 'ADD', r_clamped, _math(N, L, 'MULTIPLY', z_grime, 0.12), clamp=True), 0.95, clamp=True)
    L.new(r_with_z, B.inputs['Roughness'])
    B.inputs['Specular IOR Level'].default_value = 0.38

    # 6. 法線：Wood060 OpenGL 法線 + 柔和順紋裂縫凹凸（降法線強度去除高頻碎點）
    nm = N.new('ShaderNodeNormalMap')
    nm.uv_map = 'WoodGrain'
    nm.inputs['Strength'].default_value = 0.34
    L.new(imgs['NormalGL'], nm.inputs['Color'])

    bmp = N.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.16
    bmp.inputs['Distance'].default_value = 0.0020
    L.new(crack_n, bmp.inputs['Height'])
    L.new(nm.outputs['Normal'], bmp.inputs['Normal'])
    L.new(bmp.outputs['Normal'], B.inputs['Normal'])

    return mat


def create_aged_brass_material(name='M_QN02b_Brass_Proc'):
    """QN02b 標準舊銅拉環材質：
    - 磨亮稜邊與拉環手捏處：暖金黃銅亮面（Metallic ~0.92, Roughness ~0.24-0.34）
    - 凹槽、底座轉折與包漿斑：深褐氧化古銅（Metallic ~0.58, Roughness ~0.68-0.78）
    - 細微翻砂/鍛打顆粒凹凸
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    N = mat.node_tree.nodes
    L = mat.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')

    geom = N.new('ShaderNodeNewGeometry')
    pos = geom.outputs['Position']
    att_tv = N.new('ShaderNodeAttribute')
    att_tv.attribute_name = 'tv'
    att_wear = N.new('ShaderNodeAttribute')
    att_wear.attribute_name = 'wear'

    n_patina = _noise(N, L, pos, scale=42.0, detail=8.0, rough=0.68)
    n_micro = _noise(N, L, pos, scale=180.0, detail=6.0, rough=0.72)

    # 磨亮因子：wear 屬性（環底手抓處與凸稜高，凹溝低）+ Pointiness
    pt_hi = _map_range(N, L, geom.outputs['Pointiness'], 0.51, 0.58, 0.0, 0.65)
    pt_cav = _map_range(N, L, geom.outputs['Pointiness'], 0.43, 0.50, 0.15, 1.0)
    burnish = _math(N, L, 'MULTIPLY',
                    _math(N, L, 'MAXIMUM', att_wear.outputs['Fac'], pt_hi, clamp=True),
                    pt_cav, clamp=True)
    burnish = _math(N, L, 'MULTIPLY', burnish, _map_range(N, L, n_patina, 0.25, 0.78, 0.52, 1.0), clamp=True)

    # 古銅氧化深褐 -> 溫潤暗紅銅 -> 磨亮暖赤金銅（對照 three-view-04.png & pharmacy-02.png，去青灰偏綠感）
    col_dark = (0.055, 0.028, 0.010)
    col_mid = (0.24, 0.115, 0.036)
    col_bright = (0.72, 0.39, 0.125)
    base_mid = _mix_rgb(N, L, _map_range(N, L, n_patina, 0.28, 0.74, 0.0, 1.0), col_dark, col_mid)
    # 凹溝深氧化包漿（暗黑古銅，對比清晰）
    recess_mask = _math(N, L, 'SUBTRACT', 1.0, att_wear.outputs['Fac'], clamp=True)
    patina_mask = _math(N, L, 'MULTIPLY', recess_mask, _map_range(N, L, n_patina, 0.45, 0.75, 0.35, 0.85), clamp=True)
    base_mid = _mix_rgb(N, L, patina_mask, base_mid, (0.042, 0.025, 0.011))
    col = _mix_rgb(N, L, burnish, base_mid, col_bright)
    # 每格微調銅色深淺
    tv_mul = _ramp(N, L, att_tv.outputs['Fac'], [(0.0, (0.82, 0.78, 0.74)), (1.0, (1.16, 1.10, 1.02))])
    col = _mix_rgb(N, L, 0.70, col, tv_mul, mode='MULTIPLY')
    L.new(col, B.inputs['Base Color'])

    # 金屬度與粗糙度對比（凹處偏暗啞氧化，磨亮邊緣高反光）
    met = _map_range(N, L, burnish, 0.0, 1.0, 0.55, 0.95)
    L.new(met, B.inputs['Metallic'])

    r_base = _map_range(N, L, burnish, 0.0, 1.0, 0.74, 0.22)
    r_jit = _map_range(N, L, n_micro, 0.0, 1.0, -0.05, 0.06)
    r_out = _math(N, L, 'ADD', r_base, r_jit, clamp=True)
    L.new(r_out, B.inputs['Roughness'])

    bmp = N.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.22
    bmp.inputs['Distance'].default_value = 0.0008
    L.new(n_micro, bmp.inputs['Height'])
    L.new(bmp.outputs['Normal'], B.inputs['Normal'])

    return mat


def create_aged_paper_material(name='M_QN02b_Paper_Proc'):
    """QN02b 標準無字素紙籤材質（STRICTLY NO TEXT）：
    - 暖米黃陳年桑皮/麻紙底色，每格深淺微差（tv 屬性）
    - 纖維紋路（細長交錯雜訊）+ 柔和陳年水漬/泛黃斑
    - 紙張四周邊緣微暗泛黃（wear 屬性標記邊緣）
    - 高粗糙度霧面紙感（0.86–0.96）
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    N = mat.node_tree.nodes
    L = mat.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')

    geom = N.new('ShaderNodeNewGeometry')
    pos = geom.outputs['Position']
    att_tv = N.new('ShaderNodeAttribute')
    att_tv.attribute_name = 'tv'
    att_edge = N.new('ShaderNodeAttribute')
    att_edge.attribute_name = 'wear'  # 在紙籤上用來標記四周邊緣泛黃/髒邊

    # 纖維兩向交錯 + 泛黃陳年斑 + 紙漿微粒（無任何文字筆畫）
    fib_x = _noise(N, L, pos, scale=180.0, detail=9.0, rough=0.76, stretch=(0.30, 1.0, 3.2))
    fib_z = _noise(N, L, pos, scale=195.0, detail=8.0, rough=0.74, stretch=(3.0, 1.0, 0.35))
    fib = _math(N, L, 'ADD', _math(N, L, 'MULTIPLY', fib_x, 0.55), _math(N, L, 'MULTIPLY', fib_z, 0.45))

    stain = _noise(N, L, pos, scale=28.0, detail=6.0, rough=0.66)
    foxing = _noise(N, L, pos, scale=85.0, detail=6.0, rough=0.74)

    # 底色：暖淡米黃宣/麻紙（去冷綠灰調，對照 three-view-04.png & pharmacy-02.png 泛黃舊紙色）
    p_light = (0.64, 0.48, 0.26)
    p_mid = (0.50, 0.35, 0.175)
    p_stain = (0.32, 0.20, 0.088)

    col = _mix_rgb(N, L, _map_range(N, L, fib, 0.26, 0.74, 0.0, 1.0), p_mid, p_light)
    # 局部柔和泛黃水漬
    col = _mix_rgb(N, L, _map_range(N, L, stain, 0.48, 0.76, 0.0, 0.62), col, p_stain)
    # 微細陳年黃點（foxing）
    col = _mix_rgb(N, L, _map_range(N, L, foxing, 0.64, 0.77, 0.0, 0.40), col, (0.24, 0.14, 0.06))
    # 四周邊緣漿糊氧化與手指蹭髒（平滑過渡，不靠假法線陰影）
    edge_n = _math(N, L, 'MULTIPLY', att_edge.outputs['Fac'], _map_range(N, L, stain, 0.2, 0.8, 0.55, 1.0), clamp=True)
    col = _mix_rgb(N, L, _math(N, L, 'MULTIPLY', edge_n, 0.52, clamp=True), col, (0.26, 0.165, 0.075))
    # 每格獨立新舊色差（有些較新偏米白，有些陳年偏暗黃）
    tv_tint = _ramp(N, L, att_tv.outputs['Fac'], [
        (0.0, (0.72, 0.65, 0.56)),
        (0.45, (0.96, 0.93, 0.88)),
        (1.0, (1.18, 1.12, 1.02)),
    ])
    col = _mix_rgb(N, L, 0.90, col, tv_tint, mode='MULTIPLY')
    L.new(col, B.inputs['Base Color'])

    # 霧面粗糙度 + 明顯桑皮紙纖維微凹凸
    r = _map_range(N, L, fib, 0.2, 0.8, 0.88, 0.97)
    L.new(r, B.inputs['Roughness'])
    B.inputs['Specular IOR Level'].default_value = 0.14

    bmp = N.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.38
    bmp.inputs['Distance'].default_value = 0.0008
    L.new(fib, bmp.inputs['Height'])
    L.new(bmp.outputs['Normal'], B.inputs['Normal'])

    return mat


def create_dried_herbs_material(name='M_QN02b_Herbs_Proc'):
    """半開抽屜內乾藥材（切片根莖、紅棗乾、乾葉梗）共用材質，靠頂點屬性 tv 切換三種藥材色系。"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    N = mat.node_tree.nodes
    L = mat.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')

    pos = N.new('ShaderNodeNewGeometry').outputs['Position']
    att_tv = N.new('ShaderNodeAttribute')
    att_tv.attribute_name = 'tv'

    n1 = _noise(N, L, pos, scale=65.0, detail=7.0, rough=0.72)
    n2 = _noise(N, L, pos, scale=180.0, detail=5.0, rough=0.65)

    # tv 0.0~0.33 = 淡米黃黃耆/甘草切片；0.33~0.66 = 深紅棗乾；0.66~1.0 = 枯橄欖乾草葉
    base = _ramp(N, L, att_tv.outputs['Fac'], [
        (0.05, (0.62, 0.47, 0.25)),
        (0.28, (0.46, 0.32, 0.15)),
        (0.42, (0.34, 0.075, 0.040)),
        (0.60, (0.19, 0.038, 0.020)),
        (0.72, (0.21, 0.23, 0.11)),
        (0.95, (0.30, 0.26, 0.13)),
    ])
    mottle = _ramp(N, L, n1, [(0.3, (0.68, 0.65, 0.60)), (0.7, (1.28, 1.24, 1.16))])
    col = _mix_rgb(N, L, 0.85, base, mottle, mode='MULTIPLY')
    L.new(col, B.inputs['Base Color'])

    r = _map_range(N, L, n1, 0.2, 0.8, 0.72, 0.94)
    L.new(r, B.inputs['Roughness'])
    bmp = N.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.45
    bmp.inputs['Distance'].default_value = 0.0015
    L.new(n2, bmp.inputs['Height'])
    L.new(bmp.outputs['Normal'], B.inputs['Normal'])
    return mat


# =============================================================================
# 2. 手作木料、舊銅拉環、素紙籤、乾藥草幾何建構函式
# =============================================================================

def _set_point_attr(mesh, name, values):
    attr = mesh.attributes.get(name) or mesh.attributes.new(name, 'FLOAT', 'POINT')
    attr.data.foreach_set('value', values)


def _apply_wood_grain_uv(mesh, size, grain_axis, seed_key, tile_m=0.82):
    """將 WoodGrain UV 嚴格順著木料長邊 grain_axis (0=X, 1=Y, 2=Z) 鋪排，並加隨機偏移防重複。"""
    layer = mesh.uv_layers.get('WoodGrain') or mesh.uv_layers.new(name='WoodGrain')
    rng = Random(seed_key)
    u0, v0 = rng.uniform(0.0, 4.0), rng.uniform(0.0, 4.0)
    flip_u = rng.choice((-1.0, 1.0))
    flip_v = rng.choice((-1.0, 1.0))
    for face in mesh.polygons:
        nx, ny, nz = abs(face.normal.x), abs(face.normal.y), abs(face.normal.z)
        axis = 0 if (nx >= ny and nx >= nz) else (1 if ny >= nz else 2)
        plane = [i for i in range(3) if i != axis]
        along = grain_axis if grain_axis in plane else max(plane, key=lambda i: size[i])
        across = next(i for i in plane if i != along)
        for idx in face.loop_indices:
            co = mesh.vertices[mesh.loops[idx].vertex_index].co
            layer.data[idx].uv = (
                u0 + flip_u * co[along] / tile_m,
                v0 + flip_v * co[across] / tile_m,
            )


def hewn_plank(
    name,
    center,
    size,
    mat,
    grain_axis=None,
    chamfer=0.0028,
    wear_amp=1.0,
    plane_wobble=0.0005,
    subdiv_len=0.14,
    tv=None,
    seed=1,
    grime_floor=True,
    wear_front_only=False,
    pull_wear_center=None,
    parent=None,
):
    """手作舊木料（非均勻 CG 倒角）：
    - 在幾何上做出帶微幅不規則手刨磨邊（chamfer 隨 3D 雜訊忽大忽小）與輕微刨面起伏
    - 產生 WoodGrain 順紋 UV，並寫入頂點屬性 tv、wear、grime
    - 嚴守外包尺寸不膨脹超標（磨邊往內收，中心不偏）
    """
    sx, sy, sz = size
    if grain_axis is None:
        grain_axis = max(range(3), key=lambda i: size[i])
    rng = Random(seed)
    tv_val = rng.random() if tv is None else tv
    sd = Vector((seed * 3.17, seed * 1.93, seed * 5.11))

    # 每個方向至少 2 段（邊緣+中段），在邊角兩端插入緊貼倒角線（距離邊界 ch）
    def _coords(length, segs, ch):
        half = length * 0.5
        c = min(ch, length * 0.22)
        if length <= c * 4.5:
            return [-half, -half + c, half - c, half]
        if segs <= 1:
            return [-half, -half + c, half - c, half]
        inner = [-half + c + (length - 2 * c) * i / segs for i in range(1, segs)]
        return [-half, -half + c] + inner + [half - c, half]

    # 精簡但保真分段，讓 LOD0 三角面落在 45k~55k 遊戲就緒範圍，同時維持非均勻手磨邊
    nx = max(1, min(10, int(round(sx / subdiv_len))))
    ny = max(1, min(4, int(round(sy / subdiv_len))))
    nz = max(1, min(10, int(round(sz / subdiv_len))))

    ch = max(0.0008, chamfer)
    xs = _coords(sx, nx, ch)
    ys = _coords(sy, ny, ch)
    zs = _coords(sz, nz, ch)
    ix_max, iy_max, iz_max = len(xs) - 1, len(ys) - 1, len(zs) - 1

    bm = bmesh.new()
    vmap = {}

    def V(i, j, k):
        key = (i, j, k)
        if key not in vmap:
            vmap[key] = bm.verts.new((xs[i], ys[j], zs[k]))
        return vmap[key]

    # 只建外殼 6 面
    for j in (0, iy_max):
        for i in range(ix_max):
            for k in range(iz_max):
                if j == 0:
                    bm.faces.new((V(i, j, k), V(i + 1, j, k), V(i + 1, j, k + 1), V(i, j, k + 1)))
                else:
                    bm.faces.new((V(i + 1, j, k), V(i, j, k), V(i, j, k + 1), V(i + 1, j, k + 1)))
    for i in (0, ix_max):
        for j in range(iy_max):
            for k in range(iz_max):
                if i == 0:
                    bm.faces.new((V(i, j + 1, k), V(i, j, k), V(i, j, k + 1), V(i, j + 1, k + 1)))
                else:
                    bm.faces.new((V(i, j, k), V(i, j + 1, k), V(i, j + 1, k + 1), V(i, j, k + 1)))
    for k in (0, iz_max):
        for i in range(ix_max):
            for j in range(iy_max):
                if k == 0:
                    bm.faces.new((V(i + 1, j, k), V(i, j, k), V(i, j + 1, k), V(i + 1, j + 1, k)))
                else:
                    bm.faces.new((V(i, j, k), V(i + 1, j, k), V(i + 1, j + 1, k), V(i, j + 1, k)))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table()

    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    cx, cy, cz = center
    tv_arr, wear_arr, grime_arr = [], [], []

    for v in bm.verts:
        p = v.co.copy()
        dx = hx - abs(p.x)
        dy = hy - abs(p.y)
        dz = hz - abs(p.z)
        on_x = dx < 1e-5
        on_y = dy < 1e-5
        on_z = dz < 1e-5
        edge_count = int(on_x) + int(on_y) + int(on_z)

        wp = Vector((cx + p.x, cy + p.y, cz + p.z))
        # 非均勻手作磨邊：只有外角/外稜依雜訊往內磨收，避免機械等寬倒角
        n_edge = 0.5 + 0.5 * noise.noise(wp * 5.2 + sd)
        n_fine = noise.noise(wp * 18.0 + sd * 1.7)

        w_val = 0.0
        if edge_count >= 2:
            # 依雜訊讓磨損忽大忽小（0.35x ~ 1.35x）
            local_ch = ch * (0.42 + 0.92 * n_edge) * (1.15 if edge_count == 3 else 1.0)
            inward = Vector((
                -math.copysign(1.0, p.x) if on_x else 0.0,
                -math.copysign(1.0, p.y) if on_y else 0.0,
                -math.copysign(1.0, p.z) if on_z else 0.0,
            ))
            # 底部接地 z=0 不往上收，確保嚴格貼地
            if cz + p.z < 0.004 and inward.z > 0:
                inward.z = 0.0
            if inward.length > 1e-6:
                p += inward.normalized() * (local_ch * 0.62)
            # 磨亮權重（前稜與常碰邊更亮）
            front_boost = 1.0 if (not wear_front_only or p.y < 0.0) else 0.28
            w_val = max(w_val, (0.45 + 0.55 * n_edge) * wear_amp * front_boost)
        else:
            # 平面上的極細微手刨起伏（保持在 ±plane_wobble 內，絕不破壞接縫）
            if plane_wobble > 0:
                out = Vector((
                    math.copysign(1.0, p.x) if on_x else 0.0,
                    math.copysign(1.0, p.y) if on_y else 0.0,
                    math.copysign(1.0, p.z) if on_z else 0.0,
                ))
                if cz + p.z < 0.004 and out.z < 0:
                    out.z = 0.0
                p += out * (plane_wobble * n_fine)

        # 距邊界 22mm 內的次表層輕微露淺（讓磨邊在正面特寫與遠景都看得見，呼應 pharmacy-02.png）
        min_edge_d = min(dx, dz) if on_y else min(dx, dy, dz)
        if edge_count == 1 and min_edge_d < 0.022 and (not wear_front_only or p.y < 0.0):
            rim_t = (1.0 - min_edge_d / 0.022) ** 1.4
            w_val = max(w_val, rim_t * (0.28 + 0.52 * n_edge) * wear_amp)

        # 拉環周圍手摸磨亮區 + 環底敲擊木面的淺色磨斑 + 銅座正背油垢暗環
        g_val = 0.0
        if pull_wear_center is not None and p.y < 0.0:
            dist = (Vector((p.x, p.z)) - Vector(pull_wear_center)).length
            # 環底常敲擊處（拉環下方 ~22mm）額外磨亮
            knock_dist = (Vector((p.x, p.z)) - Vector((pull_wear_center[0], pull_wear_center[1] - 0.022))).length
            if dist < 0.098:
                finger = max(0.0, 1.0 - dist / 0.098) ** 1.3
                w_val = max(w_val, finger * 0.96 * wear_amp)
            if knock_dist < 0.042:
                w_val = max(w_val, (1.0 - knock_dist / 0.042) * 1.0 * wear_amp)
            if dist < 0.026:
                g_val = max(g_val, (1.0 - dist / 0.026) * 0.65)

        # 底部近地腳積灰/暗漬
        wz = cz + p.z
        if grime_floor and wz < 0.28:
            g_val = max(g_val, (1.0 - wz / 0.28) ** 1.5 * 0.82)
        # 抽屜四周極靠邊隙縫微暗
        if wear_front_only and p.y > 0.0:
            g_val = max(g_val, 0.50)

        v.co = p
        tv_arr.append(tv_val)
        wear_arr.append(min(1.0, w_val))
        grime_arr.append(min(1.0, g_val))

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    # 寬大平面保持俐落平直光影，倒角折線過渡自然（避免整塊木板產生柔球漸層假影）
    for poly in mesh.polygons:
        poly.use_smooth = False

    mesh.materials.append(mat)
    tile_m = 0.64 if max(sx, sz) < 0.40 else 0.84
    _apply_wood_grain_uv(mesh, size, grain_axis, seed, tile_m=tile_m)
    _set_point_attr(mesh, 'tv', tv_arr)
    _set_point_attr(mesh, 'wear', wear_arr)
    _set_point_attr(mesh, 'grime', grime_arr)

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = center
    if parent is not None:
        obj.parent = parent
    return obj


def build_brass_pull_assembly(name, loc, mat_brass, seed=1, parent=None, lod_detail=True):
    """正統中式藥櫃舊銅拉環組件（圓形菊花銅泡墊片 + U形銅鼻扣環 + 垂掛圓拉環）。
    全部合併成單一低中面乾淨網格，彼此互穿 1mm 確保 0 懸空、0 重疊共面。
    - loc: 抽屜正面上銅座安裝點（世界或父物件本地座標，朝向 -Y）
    """
    rng = Random(seed)
    tv_val = rng.random()
    bm = bmesh.new()
    wear_v = []

    # --- A. 圓形微鼓銅泡墊片（直徑 28 mm，邊緣 12 瓣微起花，深入木面 3mm 防懸空） ---
    n_seg = 16 if lod_detail else 10
    # 輪廓截面 (半徑 r, y 偏移，-Y 為朝外)
    profile = [
        (0.0142, +0.0030, 0.12),   # 深入木板內 3mm
        (0.0145, -0.0014, 0.30),   # 底座外沿
        (0.0132, -0.0029, 0.88),   # 磨亮凸緣
        (0.0106, -0.0020, 0.06),   # 內收深凹溝（暗古銅包漿）
        (0.0084, -0.0046, 0.82),   # 中央微鼓泡頂
        (0.0040, -0.0054, 0.94),   # 中心高點
    ]
    rings = []
    for r, yoff, w_base in profile:
        ring = []
        for i in range(n_seg):
            th = 2.0 * math.pi * i / n_seg
            scallop = 1.0 + (0.045 * math.cos(8.0 * th) if r > 0.012 else 0.0)
            rr = r * scallop * (1.0 + 0.015 * math.sin(th * 5.0 + seed))
            v = bm.verts.new((math.cos(th) * rr, yoff, math.sin(th) * rr))
            ring.append(v)
            wear_v.append(w_base)
        rings.append(ring)
    for k in range(len(rings) - 1):
        for i in range(n_seg):
            i2 = (i + 1) % n_seg
            bm.faces.new((rings[k][i], rings[k][i2], rings[k + 1][i2], rings[k + 1][i]))
    c_top = bm.verts.new((0.0, -0.0056, 0.0))
    wear_v.append(0.94)
    c_bot = bm.verts.new((0.0, +0.0030, 0.0))
    wear_v.append(0.1)
    for i in range(n_seg):
        i2 = (i + 1) % n_seg
        bm.faces.new((rings[-1][i], rings[-1][i2], c_top))
        bm.faces.new((rings[0][i2], rings[0][i], c_bot))

    # --- B. 中央 U 形銅鼻扣環（從銅泡伸出 10 mm，讓拉環真實穿過） ---
    u_steps = 7 if lod_detail else 5
    u_sides = 6 if lod_detail else 5
    u_r_tube = 0.0021
    u_rings = []
    for s in range(u_steps + 1):
        t = s / u_steps
        ang = math.pi * t
        cy = -0.0025 - math.sin(ang) * 0.0098
        cz = math.cos(ang) * 0.0056
        ty = -math.cos(ang) * 0.0098
        tz = -math.sin(ang) * 0.0056
        tang = Vector((0.0, ty, tz)).normalized()
        n1 = Vector((1.0, 0.0, 0.0))
        n2 = tang.cross(n1).normalized()
        ring = []
        for j in range(u_sides):
            ph = 2.0 * math.pi * j / u_sides
            p = Vector((0.0, cy, cz)) + (n1 * math.cos(ph) + n2 * math.sin(ph)) * u_r_tube
            ring.append(bm.verts.new(p))
            wear_v.append(0.78 if cy < -0.007 else 0.14)
        u_rings.append(ring)
    for s in range(u_steps):
        for j in range(u_sides):
            j2 = (j + 1) % u_sides
            bm.faces.new((u_rings[s][j], u_rings[s][j2], u_rings[s + 1][j2], u_rings[s + 1][j]))
    bm.faces.new(u_rings[0][::-1])
    bm.faces.new(u_rings[-1])

    # --- C. 垂掛舊銅拉環（鍛打略扁圓環，掛在銅鼻內側，每格微自然垂角變化） ---
    R_maj = 0.0205
    r_min_x = 0.0033
    r_min_y = 0.0037
    r_maj_seg = 16 if lod_detail else 10
    r_min_seg = 8 if lod_detail else 6

    # 環頂端穿過銅鼻 (y = -0.0095, z = 0.0)，環中心在下方 z = -R_maj + 0.0025
    tilt_x = math.radians(rng.uniform(7.5, 13.5))   # 微向前垂貼木面
    twist_z = math.radians(rng.uniform(-4.5, 4.5))  # 細微左右偏擺
    pivot = Vector((0.0, -0.0096, 0.0005))
    rot_m = Euler((tilt_x, 0.0, twist_z), 'XYZ').to_matrix()

    t_rings = []
    for i in range(r_maj_seg):
        th = 2.0 * math.pi * i / r_maj_seg  # 0=頂端, pi=底端（最常被手指抓捏！）
        # 環在本地 XZ 平面，頂點在 (0, 0, 0)，中心在 (0, 0, -R_maj)
        cx_l = math.sin(th) * R_maj
        cz_l = (math.cos(th) - 1.0) * R_maj
        rad_dir = Vector((math.sin(th), 0.0, math.cos(th)))
        y_dir = Vector((0.0, 1.0, 0.0))
        # 底端手捏處磨得最亮（th 接近 pi -> wear 0.95）
        grip_wear = 0.35 + 0.65 * (0.5 - 0.5 * math.cos(th))
        ring = []
        for j in range(r_min_seg):
            ph = 2.0 * math.pi * j / r_min_seg
            off_l = rad_dir * (math.cos(ph) * r_min_x) + y_dir * (math.sin(ph) * r_min_y)
            p_l = Vector((cx_l, 0.0, cz_l)) + off_l
            p_w = pivot + rot_m @ p_l
            ring.append(bm.verts.new(p_w))
            # 朝前 (-Y) 與外緣最亮
            face_wear = grip_wear * (0.72 + 0.28 * max(0.0, -math.sin(ph)))
            wear_v.append(min(1.0, face_wear))
        t_rings.append(ring)
    for i in range(r_maj_seg):
        i2 = (i + 1) % r_maj_seg
        for j in range(r_min_seg):
            j2 = (j + 1) % r_min_seg
            bm.faces.new((t_rings[i][j], t_rings[i2][j], t_rings[i2][j2], t_rings[i][j2]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    for poly in mesh.polygons:
        poly.use_smooth = True

    mesh.materials.append(mat_brass)
    _set_point_attr(mesh, 'tv', [tv_val] * len(mesh.vertices))
    _set_point_attr(mesh, 'wear', wear_v)
    _set_point_attr(mesh, 'grime', [0.0] * len(mesh.vertices))

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    if parent is not None:
        obj.parent = parent
    return obj


def build_paper_label(name, loc, mat_paper, width=0.106, height=0.037, seed=1, parent=None):
    """手作舊素紙籤（無字！）：
    - 背面深入木板 1.2mm（0 懸空），正面突出 2.4mm（大於 --loose 共面檢查 2.0mm 門檻 -> 0 共面重疊！）
    - 微不規則手裁毛邊 + 輕微捲角/波浪 + 每格微傾斜與獨立色差 (tv)
    - 四周頂點寫入 wear=1.0 作為陳年泛黃髒邊遮罩
    """
    rng = Random(seed)
    tv_val = rng.random()
    nx, nz = 4, 2
    hw, hh = width * 0.5, height * 0.5
    sd = Vector((seed * 2.13, seed * 4.71, seed * 1.37))

    bm = bmesh.new()
    front = [[None] * (nz + 1) for _ in range(nx + 1)]
    back = [[None] * (nz + 1) for _ in range(nx + 1)]
    wear_v = []

    y_front_base = -0.0023  # 突出木板 2.3 mm (> 2.0mm loose coplanar threshold)
    y_back = +0.0014        # 深入木板 1.4 mm (0mm 接觸縫)

    for i in range(nx + 1):
        u = i / nx
        for k in range(nz + 1):
            v = k / nz
            x = (u - 0.5) * width
            z = (v - 0.5) * height
            on_edge = (i == 0 or i == nx or k == 0 or k == nz)
            if on_edge:
                x += rng.uniform(-0.0008, 0.0008)
                z += rng.uniform(-0.0005, 0.0005)
            edge_dist = min(u, 1.0 - u, v, 1.0 - v) * 2.0
            curl = (1.0 - edge_dist) ** 2 * 0.00035 * noise.noise(Vector((u * 3.0, v * 3.0, 0.0)) + sd)
            yf = y_front_base - abs(curl)
            front[i][k] = bm.verts.new((x, yf, z))
            wear_v.append(max(0.0, 1.0 - edge_dist * 1.5))
            back[i][k] = bm.verts.new((x * 0.996, y_back, z * 0.996))
            wear_v.append(0.85)

    for i in range(nx):
        for k in range(nz):
            bm.faces.new((front[i][k], front[i + 1][k], front[i + 1][k + 1], front[i][k + 1]))
            bm.faces.new((back[i + 1][k], back[i][k], back[i][k + 1], back[i + 1][k + 1]))
    for i in range(nx):
        bm.faces.new((front[i][0], back[i][0], back[i + 1][0], front[i + 1][0]))
        bm.faces.new((front[i + 1][nz], back[i + 1][nz], back[i][nz], front[i][nz]))
    for k in range(nz):
        bm.faces.new((front[0][k + 1], back[0][k + 1], back[0][k], front[0][k]))
        bm.faces.new((front[nx][k], back[nx][k], back[nx][k + 1], front[nx][k + 1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    # 紙面必須平直俐落（use_smooth = False），徹底消除 Round 1 的「鼓枕假影」
    for poly in mesh.polygons:
        poly.use_smooth = False

    mesh.materials.append(mat_paper)
    _set_point_attr(mesh, 'tv', [tv_val] * len(mesh.vertices))
    _set_point_attr(mesh, 'wear', wear_v)
    _set_point_attr(mesh, 'grime', [0.0] * len(mesh.vertices))

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    # 每張紙貼上手工微偏（±1.2mm, ±0.65°）
    obj.location = (
        loc[0] + rng.uniform(-0.0012, 0.0012),
        loc[1],
        loc[2] + rng.uniform(-0.0010, 0.0010),
    )
    obj.rotation_euler = (0.0, rng.uniform(-0.011, 0.011), 0.0)
    if parent is not None:
        obj.parent = parent
    return obj


def build_drawer_herb_contents(name, drawer_inner_center, inner_w, inner_d, bottom_z, herb_kind, mat_herbs, seed=1, parent=None):
    """半開抽屜內的乾藥材（Detail_* 高畫質細節，標準檔可關）：
    - 'slices': 黃耆/甘草切片（薄微彎圓橢片層疊於起伏藥床）
    - 'berries': 紅棗乾果（微皺橢圓果實堆疊）
    - 'leaves': 乾藥草葉與細梗（真實彎折立體葉片，絕非平板卡）
    """
    rng = Random(seed)
    bm = bmesh.new()
    tv_v = []

    cx, cy, _ = drawer_inner_center
    hw = inner_w * 0.44
    hd = inner_d * 0.43

    # 1. 底部起伏藥料床（堆至距抽屜側緣約 2cm 處，從正面人眼與 3/4 視角都清楚可見滿匣藥材，呼應 pharmacy-02.png）
    bed_h = 0.184
    gx, gy = 6, 6
    top_g = [[None] * (gy + 1) for _ in range(gx + 1)]
    bot_g = [[None] * (gy + 1) for _ in range(gx + 1)]
    tv_base = 0.16 if herb_kind == 'slices' else (0.50 if herb_kind == 'berries' else 0.82)
    for i in range(gx + 1):
        u = i / gx
        for j in range(gy + 1):
            v = j / gy
            x = cx + (u - 0.5) * inner_w * 0.96
            y = cy + (v - 0.5) * inner_d * 0.94
            dome = math.sin(math.pi * u) ** 0.5 * math.sin(math.pi * v) ** 0.5
            mound = bed_h * (0.55 + 0.45 * dome) + rng.uniform(-0.004, 0.005)
            top_g[i][j] = bm.verts.new((x, y, bottom_z + mound))
            tv_v.append(tv_base + rng.uniform(-0.06, 0.06))
            bot_g[i][j] = bm.verts.new((x, y, bottom_z - 0.002))
            tv_v.append(tv_base)
    for i in range(gx):
        for j in range(gy):
            bm.faces.new((top_g[i][j], top_g[i + 1][j], top_g[i + 1][j + 1], top_g[i][j + 1]))
            bm.faces.new((bot_g[i + 1][j], bot_g[i][j], bot_g[i][j + 1], bot_g[i + 1][j + 1]))
    for i in range(gx):
        bm.faces.new((top_g[i][0], bot_g[i][0], bot_g[i + 1][0], top_g[i + 1][0]))
        bm.faces.new((top_g[i + 1][gy], bot_g[i + 1][gy], bot_g[i][gy], top_g[i][gy]))
    for j in range(gy):
        bm.faces.new((top_g[0][j + 1], bot_g[0][j + 1], bot_g[0][j], top_g[0][j]))
        bm.faces.new((top_g[gx][j], bot_g[gx][j], bot_g[gx][j + 1], top_g[gx][j + 1]))

    # 2. 表面散鋪立體藥材（每顆皆微微嵌入藥床 2mm 確保 0 懸空）
    if herb_kind == 'slices':
        for _ in range(42):
            px = cx + rng.uniform(-hw, hw)
            py = cy + rng.uniform(-hd, hd)
            u = (px - (cx - hw)) / (2 * hw)
            v = (py - (cy - hd)) / (2 * hd)
            dome = math.sin(math.pi * max(0.05, min(0.95, u))) ** 0.5 * math.sin(math.pi * max(0.05, min(0.95, v))) ** 0.5
            pz = bottom_z + bed_h * (0.52 + 0.45 * dome) + rng.uniform(-0.002, 0.003)
            rx = rng.uniform(0.011, 0.019)
            ry = rng.uniform(0.007, 0.013)
            thk = rng.uniform(0.0026, 0.0038)
            rot = Euler((rng.uniform(-0.42, 0.42), rng.uniform(-0.42, 0.42), rng.uniform(0, 6.28)), 'XYZ').to_matrix()
            tv_p = rng.uniform(0.04, 0.28)
            top_ring, bot_ring = [], []
            for k in range(8):
                a = 2.0 * math.pi * k / 8
                lx, ly = math.cos(a) * rx, math.sin(a) * ry
                cup = 0.0018 * (lx * lx / (rx * rx))
                top_ring.append(bm.verts.new(Vector((px, py, pz)) + rot @ Vector((lx, ly, thk * 0.5 + cup))))
                bot_ring.append(bm.verts.new(Vector((px, py, pz)) + rot @ Vector((lx, ly, -thk * 0.5 + cup))))
                tv_v.extend((tv_p, tv_p))
            bm.faces.new(top_ring)
            bm.faces.new(bot_ring[::-1])
            for k in range(8):
                k2 = (k + 1) % 8
                bm.faces.new((top_ring[k], bot_ring[k], bot_ring[k2], top_ring[k2]))

    elif herb_kind == 'berries':
        for _ in range(44):
            px = cx + rng.uniform(-hw, hw)
            py = cy + rng.uniform(-hd, hd)
            u = (px - (cx - hw)) / (2 * hw)
            v = (py - (cy - hd)) / (2 * hd)
            dome = math.sin(math.pi * max(0.05, min(0.95, u))) ** 0.5 * math.sin(math.pi * max(0.05, min(0.95, v))) ** 0.5
            pz = bottom_z + bed_h * (0.50 + 0.44 * dome) + rng.uniform(-0.002, 0.004)
            rot = Euler((rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), rng.uniform(0, 6.28)), 'XYZ').to_matrix()
            sx, sy, sz = rng.uniform(0.011, 0.016), rng.uniform(0.0075, 0.010), rng.uniform(0.007, 0.0095)
            tv_p = rng.uniform(0.42, 0.62)
            res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
            for vtx in res['verts']:
                q = vtx.co
                wr = 1.0 + 0.12 * math.sin(q.x * 7.0 + q.y * 5.0)
                vtx.co = Vector((px, py, pz)) + rot @ Vector((q.x * sx * wr, q.y * sy * wr, q.z * sz * wr))
                tv_v.append(tv_p)

    else:  # 'leaves': 立體彎折乾藥草葉與細梗
        for _ in range(52):
            px = cx + rng.uniform(-hw, hw)
            py = cy + rng.uniform(-hd, hd)
            u = (px - (cx - hw)) / (2 * hw)
            v = (py - (cy - hd)) / (2 * hd)
            dome = math.sin(math.pi * max(0.05, min(0.95, u))) ** 0.5 * math.sin(math.pi * max(0.05, min(0.95, v))) ** 0.5
            pz = bottom_z + bed_h * (0.48 + 0.45 * dome) + rng.uniform(-0.002, 0.003)
            ln = rng.uniform(0.022, 0.040)
            wd = rng.uniform(0.005, 0.010)
            rot = Euler((rng.uniform(-0.45, 0.45), rng.uniform(-0.45, 0.45), rng.uniform(0, 6.28)), 'XYZ').to_matrix()
            tv_p = rng.uniform(0.72, 0.96)
            # 3段彎曲有厚度的折葉（立體、非單面平板）
            pts = []
            for s in range(4):
                t = s / 3.0
                bw = wd * math.sin(math.pi * (0.12 + 0.78 * t))
                curl_z = 0.004 * math.sin(math.pi * t) - 0.003 * (t ** 2)
                row = []
                for q in (-1.0, 0.0, 1.0):
                    fold = abs(q) * bw * 0.42
                    p_l = Vector(((t - 0.5) * ln, q * bw, curl_z + fold))
                    row.append(bm.verts.new(Vector((px, py, pz)) + rot @ p_l))
                    tv_v.append(tv_p)
                pts.append(row)
            for s in range(3):
                for q in range(2):
                    bm.faces.new((pts[s][q], pts[s + 1][q], pts[s + 1][q + 1], pts[s][q + 1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True
    mesh.materials.append(mat_herbs)
    _set_point_attr(mesh, 'tv', tv_v)
    _set_point_attr(mesh, 'wear', [0.0] * len(mesh.vertices))
    _set_point_attr(mesh, 'grime', [0.0] * len(mesh.vertices))

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


# =============================================================================
# 3. 烘焙與貼圖合成工具（2048 Albedo / Normal / ORM / MaskURP）
# =============================================================================

def join_objects(objs, new_name, keep_origin=(0.0, 0.0, 0.0)):
    """將一組物件套用變換後合併成單一物件，原點對齊 keep_origin，scale=(1,1,1)。"""
    bpy.ops.object.select_all(action='DESELECT')
    valid = [o for o in objs if o and o.name in bpy.data.objects]
    if not valid:
        return None
    for o in valid:
        # 解除父子關聯但保留世界變換
        if o.parent is not None:
            mw = o.matrix_world.copy()
            o.parent = None
            o.matrix_world = mw
        o.select_set(True)
    bpy.context.view_layer.objects.active = valid[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if len(valid) > 1:
        bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = new_name
    joined.data.name = new_name
    # 把原點移到 keep_origin
    ox, oy, oz = keep_origin
    mw = joined.matrix_world.copy()
    offset = Vector((ox, oy, oz))
    me = joined.data
    for v in me.vertices:
        v.co = (mw @ v.co) - offset
    joined.matrix_world = Matrix.Translation(offset)
    me.update()
    return joined
