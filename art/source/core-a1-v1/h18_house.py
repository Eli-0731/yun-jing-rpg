# H18 橋東洗衣戶（青溪村 18 號房）——照 view_K1_v001 右側那棟：山牆朝前、側邊披簷廊、掛玉米辣椒、爬藤、煙囪
#   blender -b --factory-startup -P h18_house.py -- [quick] [v001]
#   公尺、Z 上、正面（山牆）朝 -Y，原點在底部中心
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, noise

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
QUICK = 'quick' in argv
VER = next((a for a in argv if a.startswith('v0')), 'v001')
OUT = 'D:/chengtian/4-素材與快取/a1-scene/h18/'
os.makedirs(OUT, exist_ok=True)
R = random.Random(18)
noise.seed_set(18)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene

W, D = 9.4, 5.8          # 11/30 v001d：長邊朝前（照設計圖 K1）——面寬（x）、進深（y）
PL = .55                 # 石基高
TILE_PITCH, TILE_R = .36, .09   # 瓦壟距、筒瓦半徑（小屋可改小）
EAVE, RIDGE = 3.1, 4.6   # 簷口、屋脊高（12/01：坡度改緩，約 27°，照設計圖 K1）
OVX, OVY = .6, .9        # 屋簷挑出：山牆兩端、前後（加深）
TAN = (RIDGE - EAVE) / (D / 2)
SL_ANG = math.atan(TAN)
X0, X1 = -W / 2, -W / 2 + 3.8   # 左邊朝前的山牆翼
XW = (X0 + X1) / 2
WF = 1.4                        # 山牆翼往前突出
YF = -D / 2 - WF                # 山牆翼正面 y
WR = EAVE + (X1 - X0) / 2 * TAN # 山牆翼屋脊高
YP = -D / 2 + 1.3               # 廊內凹的牆 y


# ---------------- 材質 ----------------
def nodes(m):
    m.use_nodes = True
    return m.node_tree.nodes, m.node_tree.links, next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


def ramp(N, cols):
    r = N.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = cols[0][0], (*cols[0][1], 1)
    r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = cols[-1][0], (*cols[-1][1], 1)
    for p, c in cols[1:-1]:
        e = r.color_ramp.elements.new(p); e.color = (*c, 1)
    return r


def noise_tex(N, scale, detail=6, rough=.6, vec=None, L=None):
    t = N.new('ShaderNodeTexNoise')
    t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = detail; t.inputs['Roughness'].default_value = rough
    if vec is not None:
        L.new(vec, t.inputs['Vector'])
    return t


def mat_plaster():
    # 白灰泥：大片剝落露出石塊／土磚，牆腳髒、雨水痕從上往下
    m = bpy.data.materials.new('H18_Plaster'); N, L, B = nodes(m)
    tc = N.new('ShaderNodeTexCoord'); ob = tc.outputs['Object']
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(ob, sep.inputs[0])
    pn = noise_tex(N, 1.3, 10, .7, ob, L)          # 剝落區
    pr = ramp(N, [(.57, (0, 0, 0)), (.585, (1, 1, 1))])
    L.new(pn.outputs['Fac'], pr.inputs[0])
    hm = N.new('ShaderNodeMapRange'); hm.inputs['From Min'].default_value, hm.inputs['From Max'].default_value = .4, 2.2
    hm.inputs['To Min'].default_value, hm.inputs['To Max'].default_value = .2, -.05
    L.new(sep.outputs['Z'], hm.inputs['Value'])
    pk = N.new('ShaderNodeMath'); pk.operation = 'ADD'; L.new(pn.outputs['Fac'], pk.inputs[0]); L.new(hm.outputs[0], pk.inputs[1])
    L.new(pk.outputs[0], pr.inputs[0])          # 下半部剝得多
    # 底下露出的石塊（Voronoi）
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 4.0; vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Randomness'].default_value = 1.0
    vo2 = N.new('ShaderNodeTexVoronoi'); vo2.inputs['Scale'].default_value = 4.0; vo2.inputs['Randomness'].default_value = 1.0; L.new(ob, vo2.inputs['Vector'])
    L.new(ob, vo.inputs['Vector'])
    vr0 = ramp(N, [(.0, (.30, .25, .19)), (.5, (.44, .38, .29)), (1, (.55, .48, .37))]); L.new(vo2.outputs['Color'], vr0.inputs[0])
    vr = ramp(N, [(.0, (.25, .22, .18)), (.03, (1, 1, 1)), (1, (1, 1, 1))])
    L.new(vo.outputs['Distance'], vr.inputs[0])
    # 灰泥本色＋髒污
    dn = noise_tex(N, 2.2, 10, .68, ob, L)
    dr = ramp(N, [(.2, (.90, .84, .70)), (.42, (.80, .72, .57)), (.6, (.66, .58, .44)), (.8, (.50, .43, .32))])
    L.new(dn.outputs['Fac'], dr.inputs[0])
    # 雨水痕：x 方向細條紋 × z 往下淡
    st = N.new('ShaderNodeMapping'); st.inputs['Scale'].default_value = (9, 9, .25); L.new(ob, st.inputs['Vector'])
    sn = noise_tex(N, 3.0, 4, .5, st.outputs[0], L)
    sr = ramp(N, [(.6, (1, 1, 1)), (.85, (.74, .70, .62))])
    L.new(sn.outputs['Fac'], sr.inputs[0])
    mul = N.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1
    L.new(dr.outputs['Color'], mul.inputs[1]); L.new(sr.outputs['Color'], mul.inputs[2])
    # 牆腳髒
    gz = N.new('ShaderNodeMapRange'); gz.inputs['From Min'].default_value, gz.inputs['From Max'].default_value = .5, 1.4
    gz.inputs['To Min'].default_value, gz.inputs['To Max'].default_value = 1, 0
    L.new(sep.outputs['Z'], gz.inputs['Value'])
    dirt = N.new('ShaderNodeMixRGB'); L.new(gz.outputs[0], dirt.inputs[0]); L.new(mul.outputs[0], dirt.inputs[1]); dirt.inputs[2].default_value = (.36, .31, .24, 1)
    stn = N.new('ShaderNodeMixRGB'); stn.blend_type = 'MULTIPLY'; stn.inputs[0].default_value = 1; L.new(vr0.outputs['Color'], stn.inputs[1]); L.new(vr.outputs['Color'], stn.inputs[2])
    fin = N.new('ShaderNodeMixRGB'); L.new(pr.outputs['Color'], fin.inputs[0]); L.new(dirt.outputs[0], fin.inputs[1]); L.new(stn.outputs[0], fin.inputs[2])
    L.new(fin.outputs[0], B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .93
    # 凹凸：剝落邊緣是一個台階
    bh = N.new('ShaderNodeMath'); bh.operation = 'MULTIPLY_ADD'
    L.new(pr.outputs['Color'], bh.inputs[0]); bh.inputs[1].default_value = -1; bh.inputs[2].default_value = 1
    fn = noise_tex(N, 30, 10, .6, ob, L)
    tw_ = noise_tex(N, 6, 6, .55, ob, L)   # 抹灰不平
    ad0 = N.new('ShaderNodeMath'); ad0.operation = 'MULTIPLY_ADD'; L.new(tw_.outputs['Fac'], ad0.inputs[0]); ad0.inputs[1].default_value = .5; L.new(bh.outputs[0], ad0.inputs[2])
    ad = N.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; L.new(fn.outputs['Fac'], ad.inputs[0]); ad.inputs[1].default_value = .25; L.new(ad0.outputs[0], ad.inputs[2])
    bm_ = N.new('ShaderNodeBump'); bm_.inputs['Strength'].default_value = .5; bm_.inputs['Distance'].default_value = .02
    L.new(ad.outputs[0], bm_.inputs['Height']); L.new(bm_.outputs['Normal'], B.inputs['Normal'])
    return m


def mat_simple(name, cols, scale=6, rough=.88, bump=.3, obj=True):
    m = bpy.data.materials.new(name); N, L, B = nodes(m)
    tc = N.new('ShaderNodeTexCoord')
    n = noise_tex(N, scale, 8, .6, tc.outputs['Object' if obj else 'Generated'], L)
    r = ramp(N, cols); L.new(n.outputs['Fac'], r.inputs[0]); L.new(r.outputs['Color'], B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = rough
    if bump:
        n2 = noise_tex(N, scale * 6, 10, .6, tc.outputs['Object'], L)
        b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump
        L.new(n2.outputs['Fac'], b.inputs['Height']); L.new(b.outputs['Normal'], B.inputs['Normal'])
    return m


def mat_wood(name='H18_Wood', base=(.27, .20, .14)):
    # 舊木：沿長軸的木紋（拉長的雜訊）＋灰化
    m = bpy.data.materials.new(name); N, L, B = nodes(m)
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 14); L.new(tc.outputs['Object'], mp.inputs['Vector'])
    wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'; wv.inputs['Scale'].default_value = 2.5
    wv.inputs['Distortion'].default_value = 6; wv.inputs['Detail'].default_value = 4
    L.new(tc.outputs['Object'], wv.inputs['Vector'])
    r = ramp(N, [(.0, tuple(c * .8 for c in base)), (.5, base), (1, tuple(min(1, c * 1.15) for c in base))])
    L.new(wv.outputs['Fac'], r.inputs[0])
    gn = noise_tex(N, 3, 6, .6, tc.outputs['Object'], L)
    gk = N.new('ShaderNodeMath'); gk.operation = 'MULTIPLY'; gk.inputs[1].default_value = .3; L.new(gn.outputs['Fac'], gk.inputs[0])
    gr = N.new('ShaderNodeMixRGB'); L.new(gk.outputs[0], gr.inputs[0]); L.new(r.outputs['Color'], gr.inputs[1]); gr.inputs[2].default_value = (.36, .33, .29, 1)
    L.new(gr.outputs[0], B.inputs['Base Color']); B.inputs['Roughness'].default_value = .82
    b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .35; L.new(wv.outputs['Fac'], b.inputs['Height']); L.new(b.outputs['Normal'], B.inputs['Normal'])
    return m


def mat_tile():
    # 黑灰瓦：每片深淺不同（用物件屬性 'rand'）＋苔斑＋邊緣亮
    m = bpy.data.materials.new('H18_Tile'); N, L, B = nodes(m)
    tc = N.new('ShaderNodeTexCoord')
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'
    tr = ramp(N, [(.0, (.025, .025, .028)), (.6, (.05, .05, .052)), (1, (.10, .095, .09))])
    L.new(at.outputs['Fac'], tr.inputs[0])
    mn = noise_tex(N, 4.5, 10, .7, tc.outputs['Object'], L)
    mr = ramp(N, [(.66, (0, 0, 0)), (.70, (1, 1, 1))])
    L.new(mn.outputs['Fac'], mr.inputs[0])
    am = N.new('ShaderNodeAttribute'); am.attribute_name = 'moss'
    mm = N.new('ShaderNodeMath'); mm.operation = 'MAXIMUM'; L.new(mr.outputs['Color'], mm.inputs[0]); L.new(am.outputs['Fac'], mm.inputs[1])
    mc = N.new('ShaderNodeMixRGB'); L.new(mm.outputs[0], mc.inputs[0]); L.new(tr.outputs['Color'], mc.inputs[1]); mc.inputs[2].default_value = (.09, .11, .035, 1)
    L.new(mc.outputs[0], B.inputs['Base Color']); B.inputs['Roughness'].default_value = .7
    bn = noise_tex(N, 40, 8, .6, tc.outputs['Object'], L)
    b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .25; L.new(bn.outputs['Fac'], b.inputs['Height']); L.new(b.outputs['Normal'], B.inputs['Normal'])
    return m


def mat_stone():
    m = bpy.data.materials.new('H18_Stone'); N, L, B = nodes(m)
    tc = N.new('ShaderNodeTexCoord')
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'
    r0 = ramp(N, [(0, (.10, .095, .085)), (.5, (.18, .165, .145)), (1, (.27, .25, .21))]); L.new(at.outputs['Fac'], r0.inputs[0])
    n = noise_tex(N, 5, 8, .6, tc.outputs['Object'], L)
    mm = N.new('ShaderNodeMixRGB'); mm.blend_type = 'OVERLAY'; mm.inputs[0].default_value = .3; L.new(r0.outputs['Color'], mm.inputs[1]); L.new(n.outputs['Color'], mm.inputs[2])
    mo = noise_tex(N, 1.8, 6, .6, tc.outputs['Object'], L)
    mr = ramp(N, [(.6, (0, 0, 0)), (.68, (1, 1, 1))]); L.new(mo.outputs['Fac'], mr.inputs[0])
    mc = N.new('ShaderNodeMixRGB'); L.new(mr.outputs['Color'], mc.inputs[0]); L.new(mm.outputs[0], mc.inputs[1]); mc.inputs[2].default_value = (.18, .22, .07, 1)
    L.new(mc.outputs[0], B.inputs['Base Color']); B.inputs['Roughness'].default_value = .9
    bn = noise_tex(N, 14, 10, .6, tc.outputs['Object'], L)
    b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .6; L.new(bn.outputs['Fac'], b.inputs['Height']); L.new(b.outputs['Normal'], B.inputs['Normal'])
    return m


M_PL, M_WD, M_TL, M_ST = mat_plaster(), mat_wood(), mat_tile(), mat_stone()
M_WD2 = mat_wood('H18_WoodDark', (.12, .08, .05))
M_GLOW = bpy.data.materials.new('H18_WindowGlow'); _n, _l, _b = nodes(M_GLOW)
_b.inputs['Base Color'].default_value = (1, .6, .25, 1); _b.inputs['Emission Color'].default_value = (1, .55, .2, 1); _b.inputs['Emission Strength'].default_value = 6.0
M_CORN = mat_simple('H18_Corn', [(.3, (.62, .40, .05)), (.7, (.85, .62, .12))], 60, .6, .8)
M_CHILI = mat_simple('H18_Chili', [(.3, (.32, .03, .02)), (.7, (.55, .06, .03))], 20, .45, .2)
M_STRAW = mat_simple('H18_Straw', [(.3, (.42, .32, .17)), (.7, (.62, .50, .30))], 40, .9, .6)
M_POT = mat_simple('H18_Pot', [(.3, (.10, .05, .025)), (.7, (.20, .10, .05))], 8, .3, .15)
M_LEAF = mat_simple('H18_Leaf', [(.3, (.06, .13, .03)), (.7, (.16, .27, .05))], 3, .6, 0)
M_LEAF.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = .0


def mat_corn():
    # 玉米：一粒粒（Voronoi 凸起）、顆粒深淺不同
    m = bpy.data.materials.new('QX_Corn'); N, L, B = nodes(m)
    tc = N.new('ShaderNodeTexCoord')
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 55; L.new(tc.outputs['Object'], vo.inputs['Vector'])
    vo2 = N.new('ShaderNodeTexVoronoi'); vo2.feature = 'DISTANCE_TO_EDGE'; vo2.inputs['Scale'].default_value = 55; L.new(tc.outputs['Object'], vo2.inputs['Vector'])
    cr = ramp(N, [(0, (.62, .36, .04)), (.5, (.82, .55, .09)), (1, (.92, .70, .2))]); L.new(vo.outputs['Color'], cr.inputs[0])
    gap = ramp(N, [(0, (.25, .14, .03)), (.08, (1, 1, 1))]); L.new(vo2.outputs['Distance'], gap.inputs[0])
    mm = N.new('ShaderNodeMixRGB'); mm.blend_type = 'MULTIPLY'; mm.inputs[0].default_value = 1; L.new(cr.outputs['Color'], mm.inputs[1]); L.new(gap.outputs['Color'], mm.inputs[2])
    L.new(mm.outputs[0], B.inputs['Base Color']); B.inputs['Roughness'].default_value = .45
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .8; L.new(vo2.outputs['Distance'], bp.inputs['Height']); L.new(bp.outputs['Normal'], B.inputs['Normal'])
    return m


def mat_leaf():
    # 葉：每片顏色不同（物件座標大尺度雜訊）、背光透一點、邊緣偏黃
    m = bpy.data.materials.new('QX_Leaf'); N, L, B = nodes(m)
    tc = N.new('ShaderNodeTexCoord')
    n1 = noise_tex(N, 7, 3, .5, tc.outputs['Object'], L)
    cr = ramp(N, [(.3, (.035, .075, .015)), (.5, (.08, .15, .03)), (.7, (.16, .22, .05)), (.85, (.28, .30, .08))]); L.new(n1.outputs['Fac'], cr.inputs[0])
    L.new(cr.outputs['Color'], B.inputs['Base Color']); B.inputs['Roughness'].default_value = .5
    B.inputs['Transmission Weight'].default_value = .15
    nb = noise_tex(N, 60, 6, .6, tc.outputs['Object'], L)
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .25; L.new(nb.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], B.inputs['Normal'])
    return m


def mat_pot():
    # 陶罐：深褐釉、上半亮下半霧、流釉條紋、口沿和底部露胎
    m = bpy.data.materials.new('QX_Pot'); N, L, B = nodes(m)
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (14, 14, 1.2); L.new(tc.outputs['Object'], mp.inputs['Vector'])
    dr = noise_tex(N, 2.5, 5, .55, mp.outputs[0], L)
    gl = ramp(N, [(.3, (.06, .03, .015)), (.55, (.14, .07, .03)), (.75, (.24, .12, .05))]); L.new(dr.outputs['Fac'], gl.inputs[0])
    bisque = ramp(N, [(.08, (1, 1, 1)), (.12, (0, 0, 0)), (.92, (0, 0, 0)), (.96, (1, 1, 1))]); L.new(sep.outputs['Z'], bisque.inputs[0])
    mc = N.new('ShaderNodeMixRGB'); L.new(bisque.outputs['Color'], mc.inputs[0]); L.new(gl.outputs['Color'], mc.inputs[1]); mc.inputs[2].default_value = (.42, .28, .18, 1)
    L.new(mc.outputs[0], B.inputs['Base Color'])
    rr = ramp(N, [(.3, (.12, .12, .12)), (.7, (.5, .5, .5))]); L.new(sep.outputs['Z'], rr.inputs[0])
    inv = N.new('ShaderNodeInvert'); L.new(rr.outputs['Color'], inv.inputs['Color'])
    L.new(inv.outputs['Color'], B.inputs['Roughness'])
    return m


def mat_straw():
    # 竹編：細條紋交錯（兩個方向的 wave 相乘）＋深淺
    m = bpy.data.materials.new('QX_Straw'); N, L, B = nodes(m)
    tc = N.new('ShaderNodeTexCoord')
    w1 = N.new('ShaderNodeTexWave'); w1.wave_type = 'BANDS'; w1.bands_direction = 'X'; w1.inputs['Scale'].default_value = 40; L.new(tc.outputs['Object'], w1.inputs['Vector'])
    w2 = N.new('ShaderNodeTexWave'); w2.wave_type = 'BANDS'; w2.bands_direction = 'Z'; w2.inputs['Scale'].default_value = 40; L.new(tc.outputs['Object'], w2.inputs['Vector'])
    mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L.new(w1.outputs['Fac'], mx.inputs[0]); L.new(w2.outputs['Fac'], mx.inputs[1])
    n1 = noise_tex(N, 5, 4, .5, tc.outputs['Object'], L)
    cr = ramp(N, [(.3, (.30, .22, .11)), (.6, (.48, .37, .20)), (.85, (.62, .50, .30))]); L.new(n1.outputs['Fac'], cr.inputs[0])
    sh = ramp(N, [(.2, (.55, .55, .55)), (.8, (1, 1, 1))]); L.new(mx.outputs[0], sh.inputs[0])
    mm = N.new('ShaderNodeMixRGB'); mm.blend_type = 'MULTIPLY'; mm.inputs[0].default_value = 1; L.new(cr.outputs['Color'], mm.inputs[1]); L.new(sh.outputs['Color'], mm.inputs[2])
    L.new(mm.outputs[0], B.inputs['Base Color']); B.inputs['Roughness'].default_value = .85
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; L.new(mx.outputs[0], bp.inputs['Height']); L.new(bp.outputs['Normal'], B.inputs['Normal'])
    return m


M_CORN, M_LEAF, M_POT, M_STRAW = mat_corn(), mat_leaf(), mat_pot(), mat_straw()

def mat_log():
    # 柴：側面樹皮深褐、端面淺色年輪（物件座標：圓柱軸是本地 z）
    m = bpy.data.materials.new('QX_Log'); N, L, B = nodes(m)
    tc = N.new('ShaderNodeTexCoord')
    wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.rings_direction = 'Z'; wv.inputs['Scale'].default_value = 9; wv.inputs['Distortion'].default_value = 3
    L.new(tc.outputs['Object'], wv.inputs['Vector'])
    endc = ramp(N, [(.2, (.42, .30, .17)), (.6, (.62, .47, .29)), (.9, (.70, .55, .35))]); L.new(wv.outputs['Fac'], endc.inputs[0])
    nz = noise_tex(N, 8, 8, .6, tc.outputs['Object'], L)
    bark = ramp(N, [(.3, (.08, .055, .035)), (.6, (.16, .11, .07)), (.8, (.24, .18, .12))]); L.new(nz.outputs['Fac'], bark.inputs[0])
    sz = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Normal'], sz.inputs[0])
    ab = N.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L.new(sz.outputs['Z'], ab.inputs[0])
    em = ramp(N, [(.6, (0, 0, 0)), (.75, (1, 1, 1))]); L.new(ab.outputs[0], em.inputs[0])
    mx = N.new('ShaderNodeMixRGB'); L.new(em.outputs['Color'], mx.inputs[0]); L.new(bark.outputs['Color'], mx.inputs[1]); L.new(endc.outputs['Color'], mx.inputs[2])
    L.new(mx.outputs[0], B.inputs['Base Color']); B.inputs['Roughness'].default_value = .9
    nb = noise_tex(N, 40, 10, .7, tc.outputs['Object'], L)
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .6; L.new(nb.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs['Normal'], B.inputs['Normal'])
    return m


M_LOG = mat_log()



_gb0 = next(n for n in M_GLOW.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')   # 白天窗內暗、只透一點暖光
_gb0.inputs['Base Color'].default_value = (.05, .03, .02, 1); _gb0.inputs['Emission Strength'].default_value = .5
M_CLOTH = mat_simple('H18_Cloth', [(.3, (.55, .50, .42)), (.7, (.70, .66, .57))], 5, .95, .1)

# ---------------- 12/01 z1nnz「材質都不夠精緻」：改用 Poly Haven 掃描貼圖（盒狀投影，物件座標）----------------
import os as _os2
TEXD = 'D:/chengtian/4-素材與快取/polyhaven-village/'


def _img(N, path, cs='sRGB'):
    t = N.new('ShaderNodeTexImage')
    im = bpy.data.images.get(_os2.path.basename(path)) or bpy.data.images.load(path)
    im.colorspace_settings.name = cs
    t.image = im; t.projection = 'BOX'; t.projection_blend = .25
    return t


def scan_set(N, L, name, size, vec=None):
    """回傳 (顏色節點, 粗糙度節點, 法線節點)；size＝貼圖一張蓋幾公尺"""
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / size,) * 3
    L.new(vec if vec is not None else tc.outputs['Object'], mp.inputs['Vector'])
    out = []
    for suf, cs in (('diff', 'sRGB'), ('rough', 'Non-Color'), ('nor_gl', 'Non-Color')):
        t = _img(N, TEXD + f'{name}_{suf}_2k.png', cs); L.new(mp.outputs[0], t.inputs['Vector']); out.append(t)
    nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.0
    L.new(out[2].outputs['Color'], nm.inputs['Color'])
    return out[0], out[1], nm


def scan_ok(*names):
    return all(_os2.path.exists(TEXD + f'{n}_diff_2k.png') for n in names)


def mat_plaster_scan():
    # 牆：破損粗灰泥（調亮成暖米白）；牆腳和雜訊區塊剝落露出日式乾砌石；整面雨水痕
    m = bpy.data.materials.new('QX_PlasterScan'); N, L, B = nodes(m)
    tc = N.new('ShaderNodeTexCoord'); ob = tc.outputs['Object']
    pc, pr_, pn = scan_set(N, L, 'rough_plaster_broken', 2.2)
    sc_, sr_, sn_ = scan_set(N, L, 'japanese_stone_wall', 2.6)
    # 灰泥調色：亮一點、偏米白
    hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 1.0; hs.inputs['Value'].default_value = 1.05
    L.new(pc.outputs['Color'], hs.inputs['Color'])
    # 剝落遮罩：高度漸層（下多上少）＋雜訊
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(ob, sep.inputs[0])
    hm = N.new('ShaderNodeMapRange'); hm.inputs['From Min'].default_value, hm.inputs['From Max'].default_value = .5, 2.0
    hm.inputs['To Min'].default_value, hm.inputs['To Max'].default_value = .16, -.1
    L.new(sep.outputs['Z'], hm.inputs['Value'])
    pnz = noise_tex(N, 1.1, 10, .7, ob, L)
    ad = N.new('ShaderNodeMath'); ad.operation = 'ADD'; L.new(pnz.outputs['Fac'], ad.inputs[0]); L.new(hm.outputs[0], ad.inputs[1])
    mk = ramp(N, [(.6, (0, 0, 0)), (.62, (1, 1, 1))]); L.new(ad.outputs[0], mk.inputs[0])
    # 石頭暗一點、偏暖
    sh = N.new('ShaderNodeHueSaturation'); sh.inputs['Value'].default_value = .75; sh.inputs['Saturation'].default_value = .7
    L.new(sc_.outputs['Color'], sh.inputs['Color'])
    # 打散貼圖重複：大尺度雜訊把一半區域換成比較乾淨的米白灰泥（保留掃描的凹凸）
    bn_ = noise_tex(N, .35, 4, .5, ob, L)
    bk = ramp(N, [(.42, (0, 0, 0)), (.6, (1, 1, 1))]); L.new(bn_.outputs['Fac'], bk.inputs[0])
    clean = N.new('ShaderNodeMixRGB'); clean.blend_type = 'MIX'; L.new(bk.outputs['Color'], clean.inputs[0]); L.new(hs.outputs['Color'], clean.inputs[1]); clean.inputs[2].default_value = (.80, .70, .54, 1)
    cl2 = N.new('ShaderNodeMixRGB'); cl2.blend_type = 'OVERLAY'; cl2.inputs[0].default_value = .5; L.new(clean.outputs[0], cl2.inputs[1]); L.new(hs.outputs['Color'], cl2.inputs[2])
    mixc = N.new('ShaderNodeMixRGB'); L.new(mk.outputs['Color'], mixc.inputs[0]); L.new(cl2.outputs[0], mixc.inputs[1]); L.new(sh.outputs['Color'], mixc.inputs[2])
    # 雨水痕＋牆腳髒
    st = N.new('ShaderNodeMapping'); st.inputs['Scale'].default_value = (7, 7, .22); L.new(ob, st.inputs['Vector'])
    sn = noise_tex(N, 3.0, 4, .5, st.outputs[0], L)
    sr = ramp(N, [(.58, (1, 1, 1)), (.8, (.72, .66, .56))]); L.new(sn.outputs['Fac'], sr.inputs[0])
    mul = N.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1
    L.new(mixc.outputs[0], mul.inputs[1]); L.new(sr.outputs['Color'], mul.inputs[2])
    sp_ = noise_tex(N, 14, 6, .7, ob, L)   # 小崩點、斑點
    spr = ramp(N, [(.56, (1, 1, 1)), (.66, (.5, .42, .32))]); L.new(sp_.outputs['Fac'], spr.inputs[0])
    st2 = noise_tex(N, 2.2, 8, .7, ob, L)   # 大片黃褐水漬
    st2r = ramp(N, [(.4, (1, 1, 1)), (.7, (.7, .57, .4))]); L.new(st2.outputs['Fac'], st2r.inputs[0])
    mul2 = N.new('ShaderNodeMixRGB'); mul2.blend_type = 'MULTIPLY'; mul2.inputs[0].default_value = 1; L.new(spr.outputs['Color'], mul2.inputs[1]); L.new(st2r.outputs['Color'], mul2.inputs[2])
    mul3 = N.new('ShaderNodeMixRGB'); mul3.blend_type = 'MULTIPLY'; mul3.inputs[0].default_value = 1; L.new(mul.outputs[0], mul3.inputs[1]); L.new(mul2.outputs[0], mul3.inputs[2])
    mul = mul3
    gz = N.new('ShaderNodeMapRange'); gz.inputs['From Min'].default_value, gz.inputs['From Max'].default_value = .4, 1.2
    gz.inputs['To Min'].default_value, gz.inputs['To Max'].default_value = .55, 0
    L.new(sep.outputs['Z'], gz.inputs['Value'])
    dirt = N.new('ShaderNodeMixRGB'); L.new(gz.outputs[0], dirt.inputs[0]); L.new(mul.outputs[0], dirt.inputs[1]); dirt.inputs[2].default_value = (.30, .25, .18, 1)
    L.new(dirt.outputs[0], B.inputs['Base Color'])
    rmix = N.new('ShaderNodeMixRGB'); L.new(mk.outputs['Color'], rmix.inputs[0]); L.new(pr_.outputs['Color'], rmix.inputs[1]); L.new(sr_.outputs['Color'], rmix.inputs[2])
    L.new(rmix.outputs[0], B.inputs['Roughness'])
    nmix = N.new('ShaderNodeMixRGB'); L.new(mk.outputs['Color'], nmix.inputs[0]); L.new(pn.outputs['Normal'], nmix.inputs[1]); L.new(sn_.outputs['Normal'], nmix.inputs[2])
    # 剝落邊緣台階
    bh = N.new('ShaderNodeBump'); bh.inputs['Strength'].default_value = .6; bh.inputs['Distance'].default_value = .02
    inv = N.new('ShaderNodeInvert'); L.new(mk.outputs['Color'], inv.inputs['Color'])
    L.new(inv.outputs['Color'], bh.inputs['Height']); L.new(nmix.outputs[0], bh.inputs['Normal'])
    L.new(bh.outputs['Normal'], B.inputs['Normal'])
    return m


def mat_stone_scan():
    m = bpy.data.materials.new('QX_StoneScan'); N, L, B = nodes(m)
    c, r, n = scan_set(N, L, 'japanese_stone_wall', 1.6)
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'
    tint = ramp(N, [(0, (.62, .58, .52)), (.5, (.82, .78, .70)), (1, (1.0, .96, .88))]); L.new(at.outputs['Fac'], tint.inputs[0])
    mm = N.new('ShaderNodeMixRGB'); mm.blend_type = 'MULTIPLY'; mm.inputs[0].default_value = 1
    L.new(c.outputs['Color'], mm.inputs[1]); L.new(tint.outputs['Color'], mm.inputs[2])
    # 苔：朝上的面＋雜訊
    tc = N.new('ShaderNodeTexCoord'); geo = N.new('ShaderNodeNewGeometry')
    sz = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], sz.inputs[0])
    mo = noise_tex(N, 2.0, 8, .65, tc.outputs['Object'], L)
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L.new(mo.outputs['Fac'], mul.inputs[0]); L.new(sz.outputs['Z'], mul.inputs[1])
    mr = ramp(N, [(.42, (0, 0, 0)), (.5, (1, 1, 1))]); L.new(mul.outputs[0], mr.inputs[0])
    mc = N.new('ShaderNodeMixRGB'); L.new(mr.outputs['Color'], mc.inputs[0]); L.new(mm.outputs[0], mc.inputs[1]); mc.inputs[2].default_value = (.12, .15, .05, 1)
    L.new(mc.outputs[0], B.inputs['Base Color']); L.new(r.outputs['Color'], B.inputs['Roughness']); L.new(n.outputs['Normal'], B.inputs['Normal'])
    return m


def mat_wood_scan(name='QX_WoodScan', base=(.27, .20, .14)):
    m = bpy.data.materials.new(name); N, L, B = nodes(m)
    c, r, n = scan_set(N, L, 'old_planks_02', 1.4)
    mm = N.new('ShaderNodeMixRGB'); mm.blend_type = 'MULTIPLY'; mm.inputs[0].default_value = 1
    k = 1 / .32   # 貼圖本身平均亮度約 .32，乘上 base 的相對色
    mm.inputs[2].default_value = (min(1, base[0] * k), min(1, base[1] * k), min(1, base[2] * k), 1)
    L.new(c.outputs['Color'], mm.inputs[1])
    L.new(mm.outputs[0], B.inputs['Base Color']); L.new(r.outputs['Color'], B.inputs['Roughness']); L.new(n.outputs['Normal'], B.inputs['Normal'])
    return m


def mat_tile_scan():
    # 屋瓦：陶瓦掃描轉成黑灰（保留每片深淺和表面細節），綠色苔區保留成暗橄欖苔
    m = bpy.data.materials.new('QX_TileScan'); N, L, B = nodes(m)
    c, r, n = scan_set(N, L, 'ceramic_roof_01', 1.2)
    bw = N.new('ShaderNodeRGBToBW'); L.new(c.outputs['Color'], bw.inputs['Color'])
    tr = ramp(N, [(.15, (.018, .018, .02)), (.45, (.06, .06, .062)), (.8, (.14, .135, .13))]); L.new(bw.outputs['Val'], tr.inputs[0])
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'
    tt = ramp(N, [(0, (.75, .75, .75)), (1, (1.25, 1.22, 1.18))]); L.new(at.outputs['Fac'], tt.inputs[0])
    mm = N.new('ShaderNodeMixRGB'); mm.blend_type = 'MULTIPLY'; mm.inputs[0].default_value = 1; L.new(tr.outputs['Color'], mm.inputs[1]); L.new(tt.outputs['Color'], mm.inputs[2])
    sp = N.new('ShaderNodeSeparateColor'); L.new(c.outputs['Color'], sp.inputs['Color'])
    gr = N.new('ShaderNodeMath'); gr.operation = 'SUBTRACT'; L.new(sp.outputs['Green'], gr.inputs[0]); L.new(sp.outputs['Red'], gr.inputs[1])
    gm = ramp(N, [(-.05, (0, 0, 0)), (.02, (1, 1, 1))]); L.new(gr.outputs[0], gm.inputs[0])
    am = N.new('ShaderNodeAttribute'); am.attribute_name = 'moss'
    mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L.new(gm.outputs['Color'], mx.inputs[0]); L.new(am.outputs['Fac'], mx.inputs[1])
    mc = N.new('ShaderNodeMixRGB'); L.new(mx.outputs[0], mc.inputs[0]); L.new(mm.outputs[0], mc.inputs[1]); mc.inputs[2].default_value = (.08, .10, .035, 1)
    L.new(mc.outputs[0], B.inputs['Base Color']); L.new(r.outputs['Color'], B.inputs['Roughness']); L.new(n.outputs['Normal'], B.inputs['Normal'])
    return m


if scan_ok('rough_plaster_broken', 'japanese_stone_wall', 'old_planks_02', 'ceramic_roof_01'):
    M_PL, M_TL, M_ST = mat_plaster_scan(), mat_tile_scan(), mat_stone_scan()
    M_WD = mat_wood_scan()
    M_WD2 = mat_wood_scan('QX_WoodDarkScan', (.085, .055, .035))
    print('SCAN MATERIALS ON')

ALL = []


def link(o, m=None, col=None):
    if m is not None:
        o.data.materials.append(m)
    ALL.append(o)
    return o


def from_bm(bm, name, m):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    return link(o, m)


def box(name, c, s, m, rot=(0, 0, 0), bev=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = s
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bev:
        b = o.modifiers.new('bv', 'BEVEL'); b.width = bev; b.segments = 2
    return link(o, m)


def cyl(name, a, b, r, m, v=8, r2=None):
    a, b = Vector(a), Vector(b)
    d = b - a
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d.length, location=(a + b) / 2)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, radius2=r2, depth=d.length, location=(a + b) / 2)
    o = bpy.context.object; o.name = name
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    return link(o, m)


def set_attr(o, name, vals_fn):
    me = o.data
    at = me.attributes.get(name) or me.attributes.new(name, 'FLOAT', 'POINT')
    for i, v in enumerate(me.vertices):
        at.data[i].value = vals_fn(v.co)


# ---------------- 石基＋牆 ----------------
def stone_course(x0, x1, y0, y1, z0, z1, name):
    # 一排排不規則石塊，沿四邊
    bm = bmesh.new(); tv = []
    for side in range(4):
        if side in (0, 2):
            L_ = x1 - x0; ox = x0; oy = y0 if side == 0 else y1; dirv = Vector((1, 0)); nrm = Vector((0, -1 if side == 0 else 1))
        else:
            L_ = y1 - y0; ox = x1 if side == 1 else x0; oy = y0; dirv = Vector((0, 1)); nrm = Vector((1 if side == 1 else -1, 0))
        rows = 3
        for r in range(rows):
            za, zb = z0 + (z1 - z0) * r / rows + (R.uniform(-.03, .03) if r else 0), z0 + (z1 - z0) * (r + 1) / rows + R.uniform(-.03, .03)
            t = R.uniform(0, .3) if r else 0
            while t < L_ - .05:
                ln = min(R.uniform(.25, .75), L_ - t)
                c = Vector((ox, oy)) + dirv * (t + ln / 2) + nrm * R.uniform(-.02, .03)
                v = []
                for k, z in enumerate((za, zb - .015)):
                    for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                        p = c + dirv * (ln / 2 - .015) * i * R.uniform(.9, 1) + nrm * .13 * j
                        v.append(bm.verts.new((p.x, p.y, z + (R.uniform(-.03, .02) if k else 0))))
                for q in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
                    bm.faces.new([v[i] for i in q])
                tv.append(R.random())
                t += ln
    o = from_bm(bm, name, M_ST)
    b = o.modifiers.new('bv', 'BEVEL'); b.width = .05; b.segments = 2; b.limit_method = 'NONE'
    # 每塊石頭一個色值
    at = o.data.attributes.new('tv', 'FLOAT', 'POINT')
    for i in range(len(o.data.vertices)):
        at.data[i].value = tv[i // 8]
    return o


stone_course(-W / 2 - .05, W / 2 + .05, -D / 2 - .05, D / 2 + .05, 0, PL, 'H18_Plinth')


def wall_slab(name, verts2d, y_or_x, axis, thick=.22):
    # 有厚度的牆片：verts2d 是牆面上的多邊形（u, z），axis='x' 表示牆面法線朝 ±y
    bm = bmesh.new()
    pts = []
    for u, z in verts2d:
        pts.append((u, y_or_x, z) if axis == 'y' else (y_or_x, u, z))
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    nrm = Vector((0, 1, 0)) if axis == 'y' else Vector((1, 0, 0))
    ex = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in ex['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co += nrm * thick
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = from_bm(bm, name, M_PL)
    # 細分＋雜訊位移：牆不平
    sd = o.modifiers.new('sub', 'SUBSURF'); sd.levels = 0 if QUICK else 2; sd.render_levels = 3; sd.subdivision_type = 'SIMPLE'
    tx = bpy.data.textures.new(name + '_n', 'CLOUDS'); tx.noise_scale = .6
    dp = o.modifiers.new('disp', 'DISPLACE'); dp.texture = tx; dp.strength = .035; dp.texture_coords = 'GLOBAL'
    return o




# ---------------- 12/01：灰泥有厚度——牆身是石頭／土磚，外面一層 2.5 cm 灰泥殼，剝落處真的缺一塊（邊緣看得到灰泥厚度）----------------
PLASTER3D = True
WALLS = []
_wall_slab_old = wall_slab


def wall_slab(name, verts2d, y_or_x, axis, thick=.22, outer=None):
    if not PLASTER3D:
        return _wall_slab_old(name, verts2d, y_or_x, axis, thick)
    o = _wall_slab_old(name, verts2d, y_or_x, axis, thick)
    o.data.materials[0] = M_ST          # 牆身＝石頭（灰泥剝掉的地方露出來）
    if outer is None:
        outer = 1 if (y_or_x + thick / 2) > 0 else -1
    WALLS.append((name, verts2d, y_or_x, axis, thick, outer))
    return o


def _pip(u, z, poly):
    ins = False
    j = len(poly) - 1
    for i in range(len(poly)):
        ui, zi = poly[i]; uj, zj = poly[j]
        if (zi > z) != (zj > z) and u < (uj - ui) * (z - zi) / (zj - zi + 1e-12) + ui:
            ins = not ins
        j = i
    return ins


_CUT_KEYS = ('Win', 'Door', 'Jamb', 'Post', 'Frame', 'Lintel', 'Beam', 'Purlin', 'Peg', 'Brace', 'Sill', 'Shutter', 'Hole', 'Chimney')


def build_plaster(cell=.045, thick=.025, seed=3, peel_lo=.14, peel_hi=-.16, thr=.62):
    # 在所有 wall_slab 外面長一層灰泥殼；遇到門窗等貼牆物件就挖空
    shell_m = bpy.data.materials.get('QX_PlasterShell')
    if shell_m is None:
        shell_m = mat_plaster_scan()
        shell_m.name = 'QX_PlasterShell'
        mk = next(n for n in shell_m.node_tree.nodes if n.type == 'VALTORGB' and abs(n.color_ramp.elements[0].position - .6) < .01)
        mk.color_ramp.elements[1].color = (0, 0, 0, 1)     # 殼本身不再用材質假剝落
    cutters = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and any(k in o.name for k in _CUT_KEYS) and not o.name.startswith(tuple(w[0] for w in WALLS)) and not any(x in o.name for x in ('Wing', 'Roof', 'deck', '_pan', '_tube', 'Ridge', 'eave', 'Eave', 'Porch')):
            bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
            mn = Vector((min(p.x for p in bb), min(p.y for p in bb), min(p.z for p in bb))) - Vector((.03, .03, .03))
            mx = Vector((max(p.x for p in bb), max(p.y for p in bb), max(p.z for p in bb))) + Vector((.03, .03, .03))
            cutters.append((mn, mx))
    nseed = Vector((seed * 13.1, seed * 7.7, seed * 3.3))
    for (name, poly, plane, axis, wthick, outer) in WALLS:
        face = plane + (wthick if outer > 0 else 0)
        nrm = (Vector((0, outer, 0)) if axis == 'y' else Vector((outer, 0, 0)))
        us = [p[0] for p in poly]; zs = [p[1] for p in poly]
        nu, nz = int((max(us) - min(us)) / cell) + 1, int((max(zs) - min(zs)) / cell) + 1
        bm = bmesh.new(); vmap = {}

        def V(i, k):
            key = (i, k)
            if key not in vmap:
                u = min(us) + i * cell; z = min(zs) + k * cell
                p = Vector((u, face, z)) if axis == 'y' else Vector((face, u, z))
                vmap[key] = bm.verts.new(p + nrm * .002)
            return vmap[key]

        for i in range(nu):
            for k in range(nz):
                u = min(us) + (i + .5) * cell; z = min(zs) + (k + .5) * cell
                if not _pip(u, z, poly):
                    continue
                w = Vector((u, face, z)) if axis == 'y' else Vector((face, u, z))
                if any(mn.x <= w.x <= mx.x and mn.y <= w.y <= mx.y and mn.z <= w.z <= mx.z for mn, mx in cutters):
                    continue
                # 剝落：下半多、上半少；兩個尺度的雜訊
                hz = peel_lo + (peel_hi - peel_lo) * min(1, max(0, (z - .5) / 1.5))
                nv = .5 + .5 * noise.noise((w + nseed) * .8) + .22 * noise.noise((w + nseed) * 4.5) + .06 * max(0, noise.noise((w + nseed) * 9)) + hz
                if nv > thr:
                    continue
                bm.faces.new((V(i, k), V(i + 1, k), V(i + 1, k + 1), V(i, k + 1)))
        if not bm.faces:
            bm.free(); continue
        # 邊界磨圓：缺口邊的鋸齒沿邊界平滑幾次
        for _ in range(4):
            bnd = [v for v in bm.verts if v.is_boundary]
            newp = {}
            for v in bnd:
                nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
                if len(nb) == 2:
                    newp[v] = (v.co * 2 + nb[0].co + nb[1].co) / 4
            for v, p in newp.items():
                v.co = p
        # 邊緣隨機往外翹一點、整面微起伏
        for v in bm.verts:
            v.co += nrm * (.006 * noise.noise(v.co * 3) + (.004 if v.is_boundary else 0))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        o = from_bm(bm, name + '_Plaster', shell_m)
        so = o.modifiers.new('sol', 'SOLIDIFY'); so.thickness = thick; so.offset = 1.0 if True else -1.0; so.use_rim = True
        if o.data.polygons and (o.data.polygons[0].normal.dot(nrm) < 0):
            so.offset = -1.0
        for p in o.data.polygons:
            p.use_smooth = False
    print('PLASTER3D', len(WALLS))




# ---------------- 12/01：手工舊木料——長的木件不再是筆直方塊／圓管：倒角、粗細沿長度變化、微彎、表面坑窪 ----------------
HEWN = True
_box_plain, _cyl_plain = box, cyl
from mathutils import Euler as _Eu


def hewn_box(name, c, s, m, rot=(0, 0, 0)):
    s = list(s); k = s.index(max(s)); i, j = [a for a in range(3) if a != k]
    L, si, sj = s[k], s[i], s[j]
    seed = Vector((c[0] * 3.1 + L, c[1] * 2.3, c[2] * 1.7))
    ch = min(si, sj) * .16
    sec = [(-si / 2 + ch, -sj / 2), (si / 2 - ch, -sj / 2), (si / 2, -sj / 2 + ch), (si / 2, sj / 2 - ch),
           (si / 2 - ch, sj / 2), (-si / 2 + ch, sj / 2), (-si / 2, sj / 2 - ch), (-si / 2, -sj / 2 + ch)]
    n = max(3, int(L / .14))
    bm = bmesh.new(); rings = []
    for q in range(n + 1):
        t = q / n
        x = -L / 2 + L * t
        sw = 1 + .07 * noise.noise(seed + Vector((t * 3, 0, 0))) + .03 * noise.noise(seed + Vector((t * 11, 5, 0)))
        bow_i = .012 * L * math.sin(math.pi * t) * noise.noise(seed + Vector((0, 9, 0)))
        bow_j = .008 * L * math.sin(math.pi * t)
        ring = []
        for a_, b_ in sec:
            p = [0, 0, 0]
            p[k] = x
            p[i] = a_ * sw + bow_i + .004 * noise.noise(seed + Vector((t * 20, a_ * 30, b_ * 30)))
            p[j] = b_ * sw + bow_j + .004 * noise.noise(seed + Vector((t * 20, b_ * 30, a_ * 30 + 3)))
            ring.append(bm.verts.new(p))
        rings.append(ring)
    for q in range(n):
        for e in range(8):
            bm.faces.new((rings[q][e], rings[q][(e + 1) % 8], rings[q + 1][(e + 1) % 8], rings[q + 1][e]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    M = Matrix.Translation(Vector(c)) @ _Eu(rot).to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    o = from_bm(bm, name, m)
    return o


def hewn_cyl(name, a, b, r, m, v=10):
    a, b = Vector(a), Vector(b); d = b - a; L = d.length
    z = d.normalized(); x = z.cross(Vector((0, 0, 1)) if abs(z.z) < .9 else Vector((1, 0, 0))).normalized(); y = z.cross(x)
    seed = a * 2.7 + Vector((L, 0, 0))
    n = max(3, int(L / .16)); seg = max(v, 10)
    bm = bmesh.new(); rings = []
    for q in range(n + 1):
        t = q / n
        rr = r * (1 + .08 * noise.noise(seed + Vector((t * 2.5, 0, 0))) + .04 * noise.noise(seed + Vector((t * 9, 3, 0)))) * (1 + .05 * (1 - t))
        bend = x * (.01 * L * math.sin(math.pi * t) * noise.noise(seed + Vector((0, 7, 0)))) + y * (.008 * L * math.sin(math.pi * t))
        c = a + d * t + bend
        ring = []
        for e in range(seg):
            th = 2 * math.pi * e / seg
            fl = 1 + .05 * noise.noise(seed + Vector((t * 6, math.cos(th) * 2, math.sin(th) * 2)))   # 表面坑窪、刀削面
            ring.append(bm.verts.new(c + (x * math.cos(th) + y * math.sin(th)) * rr * fl))
        rings.append(ring)
    for q in range(n):
        for e in range(seg):
            bm.faces.new((rings[q][e], rings[q][(e + 1) % seg], rings[q + 1][(e + 1) % seg], rings[q + 1][e]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = from_bm(bm, name, m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def box(name, c, s, m, rot=(0, 0, 0), bev=0.0):
    if HEWN and m in (M_WD, M_WD2) and max(s) > .45 and sorted(s)[1] > .055:
        return hewn_box(name, c, s, m, rot)
    return _box_plain(name, c, s, m, rot, bev)


def cyl(name, a, b, r, m, v=8, r2=None):
    if HEWN and m in (M_WD, M_WD2) and r2 is None and r >= .04 and (Vector(b) - Vector(a)).length > .45 and v != 4:
        return hewn_cyl(name, a, b, r, m, v)
    return _cyl_plain(name, a, b, r, m, v, r2)


# 牆：兩端山牆、後牆、左翼（正面山牆＋兩側）、廊內凹牆
gab = [(-D / 2, PL), (D / 2, PL), (D / 2, EAVE), (0, RIDGE - .15), (-D / 2, EAVE)]
wall_slab('H18_WallGableL', gab, X0, 'x')
wall_slab('H18_WallGableR', gab, W / 2 - .22, 'x')
wall_slab('H18_WallBack', [(-W / 2, PL), (W / 2, PL), (W / 2, EAVE), (-W / 2, EAVE)], D / 2 - .22, 'y')
wall_slab('H18_WingFront', [(X0, PL), (X1, PL), (X1, EAVE), (XW, WR - .15), (X0, EAVE)], YF, 'y')
wall_slab('H18_WingSideL', [(YF, PL), (-D / 2, PL), (-D / 2, EAVE), (YF, EAVE)], X0, 'x')
wall_slab('H18_WingSideR', [(YF, PL), (YP, PL), (YP, EAVE), (YF, EAVE)], X1 - .22, 'x', outer=1)
wall_slab('H18_PorchWall', [(X1, PL), (W / 2, PL), (W / 2, EAVE), (X1, EAVE)], YP, 'y')
stone_course(X0 - .05, X1 + .05, YF - .05, -D / 2, 0, PL, 'H18_PlinthWing')


# ---------------- 窗、門 ----------------
def lattice_window(c, w, h, axis_n, name, eave=True):
    # c 牆面中心點；axis_n 牆面外法線
    n = Vector(axis_n); t = Vector((-n.y, n.x, 0))
    c = Vector(c)
    rot = (0, 0, math.atan2(t.y, t.x))
    box(name + '_glow', c + n * .02, (w, .02, h), M_GLOW, rot)
    fr = .09
    for s in (-1, 1):
        box(name + '_jamb', c + t * s * (w / 2 + fr / 2) + n * .06, (fr, .16, h + 2 * fr), M_WD2, rot, .01)
    box(name + '_sill', c - Vector((0, 0, h / 2 + fr / 2)) + n * .08, (w + 2 * fr + .12, .2, fr), M_WD2, rot, .01)
    box(name + '_head', c + Vector((0, 0, h / 2 + fr / 2)) + n * .06, (w + 2 * fr, .16, fr), M_WD2, rot, .01)
    # 窗格：直條 5、橫條 6
    for i in range(1, 6):
        box(name + '_v', c + t * (-w / 2 + w * i / 6) + n * .05, (.028, .04, h), M_WD2, rot)
    for j in range(1, 7):
        box(name + '_h', c + Vector((0, 0, -h / 2 + h * j / 7)) + n * .05, (w, .04, .028), M_WD2, rot)
    box(name + '_mull', c + n * .055, (.06, .05, h), M_WD2, rot)
    if eave:   # 窗上小瓦簷
        tile_roof_plane(c + Vector((0, 0, h / 2 + .32)) + n * .02, w + .7, .55, n, 25, name + '_eave')


# ---------------- 瓦屋頂（筒瓦＋板瓦） ----------------
def tile_roof_plane(top_mid, length, slope_len, out_dir, ang_deg, name, sag=.05):
    """一面瓦坡：top_mid 是坡頂中點，length 沿屋脊方向長，slope_len 往下的斜長，out_dir 往下坡的水平方向"""
    out = Vector(out_dir).normalized(); ax = Vector((-out.y, out.x, 0))
    a = math.radians(ang_deg)
    down = out * math.cos(a) - Vector((0, 0, math.sin(a)))
    up = Vector((0, 0, 1)) * math.cos(a) + out * math.sin(a)
    top_mid = Vector(top_mid)
    # 板瓦底面：波浪
    bm = bmesh.new()
    nu, nv = max(4, int(length / .06)), max(3, int(slope_len / .6))
    pitch = TILE_PITCH
    grid = []
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            u = -length / 2 + length * i / nu
            v = slope_len * j / nv
            sg = -sag * math.sin(math.pi * (u / length + .5)) * (v / slope_len) * .6
            wave = -.05 * (.5 + .5 * math.cos(2 * math.pi * u / pitch))
            p = top_mid + ax * u + down * v + up * (wave + sg)
            row.append(bm.verts.new(p))
        grid.append(row)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    o = from_bm(bm, name + '_pan', M_TL)
    sol = o.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = .03
    set_attr(o, 'tv', lambda co: .5 + .5 * noise.noise(co * 1.7))
    set_attr(o, 'moss', lambda co: 0)
    # 筒瓦：每壟一根半圓管，沿坡有一節一節的鼓起
    bm = bmesh.new()
    tvs, moss = [], []
    nr = int(length / pitch)
    for k in range(nr + 1):
        u = -length / 2 + pitch * (k + .5) - (length - nr * pitch) / 2 + pitch / 2 - pitch / 2
        if abs(u) > length / 2 - .03 or R.random() < .015:   # 偶爾缺一壟
            continue
        seg = max(4, int(slope_len / (TILE_PITCH * 1.05 / 4))); ring = 5
        tvk = R.random(); mk = 0.0
        verts = []
        uj = u + R.uniform(-.01, .01)
        for j in range(seg + 1):
            v = slope_len * j / seg
            sg = -sag * math.sin(math.pi * (uj / length + .5)) * (v / slope_len) * .6
            bump = 1 + .32 * max(0, math.cos(2 * math.pi * v / (TILE_PITCH * 1.05))) ** 8   # 每片接縫鼓一圈（11/30 加強：看得出一片片）
            rr = TILE_R * bump
            wob = .012 * noise.noise(Vector((uj * 3, v * 2.5, 0)))
            ringv = []
            for q in range(ring):
                th = math.pi * q / (ring - 1)
                p = top_mid + ax * (uj + wob + rr * math.cos(th)) + down * v + up * (sg + rr * math.sin(th) * .9 - .005 + wob * .6)
                ringv.append(bm.verts.new(p)); tvs.append(min(1, max(0, tvk * .6 + .4 * (.5 + .5 * noise.noise(Vector((uj * 4, v * 3, 7))))))); moss.append(mk if j > seg * .4 else 0)
            verts.append(ringv)
        for j in range(seg):
            for q in range(ring - 1):
                bm.faces.new((verts[j][q], verts[j][q + 1], verts[j + 1][q + 1], verts[j + 1][q]))
        # 下端瓦當（封口的圓片）
        bm.faces.new(list(reversed(verts[seg])))
    o2 = from_bm(bm, name + '_tube', M_TL)
    a1 = o2.data.attributes.new('tv', 'FLOAT', 'POINT'); a2 = o2.data.attributes.new('moss', 'FLOAT', 'POINT')
    for i in range(len(o2.data.vertices)):
        a1.data[i].value = tvs[i]; a2.data[i].value = moss[i]
    for p in o2.data.polygons:
        p.use_smooth = True
    return o, o2


# ---------------- 12/01 z1nnz「不夠精緻」：屋瓦改成一片一片（板瓦＋筒瓦互相疊壓、每片歪一點、簷口瓦當＋滴水）----------------
TILE_PIECES = True


def tile_roof_pieces(top_mid, length, slope_len, out_dir, ang_deg, name, sag=.05, seed=0):
    rr_ = random.Random(seed or int(abs(top_mid[0] * 100 + top_mid[1] * 37 + ang_deg)))
    out = Vector(out_dir).normalized(); ax = Vector((-out.y, out.x, 0))
    a = math.radians(ang_deg)
    down = out * math.cos(a) - Vector((0, 0, math.sin(a)))
    up = Vector((0, 0, 1)) * math.cos(a) + out * math.sin(a)
    top_mid = Vector(top_mid)
    pitch = TILE_PITCH
    TL = .27                    # 一片瓦長
    EXP = .105                  # 每排露出長度（其餘被上一排蓋住）
    PW, PR = pitch * .78, pitch * .55     # 板瓦寬、弧半徑
    CR = TILE_R * .78                     # 筒瓦半徑
    ncol = int(length / pitch)
    nrow = int((slope_len - TL) / EXP) + 1
    u0 = -ncol * pitch / 2
    bm_p, bm_c = bmesh.new(), bmesh.new()
    tvp, tvc, msp, msc = [], [], [], []

    def sagf(u, v):
        return -sag * math.sin(math.pi * (u / length + .5)) * (v / slope_len) * .6

    def put(bmx, tvl, msl, pts, tv, ms):
        vs = [bmx.verts.new(p) for p in pts]
        tvl.extend([tv] * len(vs)); msl.extend([ms] * len(vs))
        return vs

    def shell(bmx, tvl, msl, uc, v_top, width, rad, convex, tv, ms, lift, tilt, nseg=6, nl=3, taper=.12, cap=False):
        # 一片瓦：沿 u 方向的圓弧（convex=筒瓦往上鼓；否則板瓦往下凹），沿 v 方向長 TL，下端略寬
        rows = []
        for j in range(nl + 1):
            t = j / nl
            v = v_top + TL * t
            w_ = width * (1 + taper * (t - .5))
            ring = []
            for i in range(nseg + 1):
                s = -1 + 2 * i / nseg
                if convex:
                    th = math.pi * (1 - i / nseg)
                    du, dw = math.cos(th) * w_ / 2, math.sin(th) * rad * .95
                else:
                    du = s * w_ / 2
                    dw = (rad - math.sqrt(max(0, rad * rad - du * du)))
                dw += lift + tilt * (1 - t) + sagf(uc + du, v)
                ring.append(top_mid + ax * (uc + du) + down * v + up * dw)
            rows.append(put(bmx, tvl, msl, ring, tv, ms))
        th_ = .016
        # 厚度：再做一層往內縮的面＋邊
        inner = []
        for j in range(nl + 1):
            inner.append(put(bmx, tvl, msl, [r.co - up * th_ for r in rows[j]], tv, ms))
        for j in range(nl):
            for i in range(nseg):
                bmx.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
                bmx.faces.new((inner[j + 1][i], inner[j + 1][i + 1], inner[j][i + 1], inner[j][i]))
        for j in range(nl):   # 兩側邊
            bmx.faces.new((rows[j][0], rows[j + 1][0], inner[j + 1][0], inner[j][0]))
            bmx.faces.new((rows[j + 1][-1], rows[j][-1], inner[j][-1], inner[j + 1][-1]))
        for i in range(nseg):   # 上下端
            bmx.faces.new((rows[0][i + 1], rows[0][i], inner[0][i], inner[0][i + 1]))
            bmx.faces.new((rows[-1][i], rows[-1][i + 1], inner[-1][i + 1], inner[-1][i]))
        if cap and convex:     # 瓦當：筒瓦下端一片圓盤
            c0 = top_mid + ax * uc + down * (v_top + TL) + up * (lift + sagf(uc, v_top + TL))
            nrm = (down - up * .15).normalized()
            side = ax; upv = nrm.cross(side).normalized()
            disc = put(bmx, tvl, msl, [c0 + side * math.cos(2 * math.pi * k / 12) * rad * 1.15 + upv * (math.sin(2 * math.pi * k / 12) * rad * 1.15 + rad * .4) for k in range(12)], tv, ms)
            bmx.faces.new(disc)

    for r in range(nrow - 1, -1, -1):   # 從上往下排（下排蓋在… 實際是上排壓在下排上：用 lift 表現）
        v_top = r * EXP
        eave = r == nrow - 1
        for c in range(ncol):
            uc = u0 + pitch * (c + .5) + rr_.uniform(-.008, .008)
            if rr_.random() < .006:
                continue   # 偶爾缺一片
            tv = rr_.random()
            moss = 0.0   # 苔交給掃描貼圖裡的綠斑（一片片標記會變成亮色條紋）
            # 板瓦（在兩壟筒瓦之間，往下凹）
            shell(bm_p, tvp, msp, uc, v_top + rr_.uniform(-.006, .006), PW, PR, False, tv, moss,
                  lift=-.02 + (nrow - r) * .0 + rr_.uniform(0, .004), tilt=.028, nseg=6, nl=2)
            # 筒瓦（在格線上，往上鼓）
            ucc = u0 + pitch * c + rr_.uniform(-.006, .006)
            if c > 0:
                shell(bm_c, tvc, msc, ucc, v_top + rr_.uniform(-.006, .006), CR * 2, CR, True, rr_.random(), moss,
                      lift=.0 + rr_.uniform(0, .005), tilt=.026, nseg=6, nl=3, cap=eave)
            if eave:   # 滴水：板瓦下端往下垂的三角片
                p = top_mid + ax * uc + down * (v_top + TL) + up * (-.02 + sagf(uc, v_top + TL))
                tri = put(bm_p, tvp, msp, [p - ax * PW * .5, p + ax * PW * .5, p + down * .02 - up * .1], tv, 0)
                bm_p.faces.new(tri)
    op = from_bm(bm_p, name + '_pan', M_TL); oc = from_bm(bm_c, name + '_tube', M_TL)
    for o_, tvl, msl in ((op, tvp, msp), (oc, tvc, msc)):
        a1 = o_.data.attributes.new('tv', 'FLOAT', 'POINT'); a2 = o_.data.attributes.new('moss', 'FLOAT', 'POINT')
        for i in range(len(o_.data.vertices)):
            a1.data[i].value = tvl[i]; a2.data[i].value = msl[i]
        for pg in o_.data.polygons:
            pg.use_smooth = True
    # 瓦下的屋面板（擋住縫）
    bmb = bmesh.new()
    cs = [top_mid + ax * (-length / 2) - up * .05, top_mid + ax * (length / 2) - up * .05,
          top_mid + ax * (length / 2) + down * slope_len - up * .05, top_mid + ax * (-length / 2) + down * slope_len - up * .05]
    bmb.faces.new([bmb.verts.new(p) for p in cs])
    ob_ = from_bm(bmb, name + '_deck', M_WD2)
    # 簷下露明的椽子（每 0.32 m 一根，從牆頂伸到簷口）＋封簷板
    if slope_len > 1.2 and length > 2.5:
        yaw = math.atan2(down.y, down.x); pit = -math.asin(max(-1, min(1, down.z)))
        nr_ = int((length - .3) / .32)
        for q in range(nr_ + 1):
            uq = -length / 2 + .15 + q * (length - .3) / nr_
            v0, v1 = slope_len * .55, slope_len - .03
            c_ = top_mid + ax * uq + down * ((v0 + v1) / 2) - up * .1
            hewn_box(name + '_Rafter', c_, (v1 - v0, .07, .09), M_WD2, (0, pit, yaw))
        e0 = top_mid + down * (slope_len - .01) - up * .12
        hewn_box(name + '_Fascia', e0, (length, .05, .16), M_WD2, (0, 0, math.atan2(ax.y, ax.x)))
    return op, oc


_tile_roof_plane_old = tile_roof_plane


def tile_roof_plane(top_mid, length, slope_len, out_dir, ang_deg, name, sag=.05):
    if TILE_PIECES and length * slope_len > 1.0:
        return tile_roof_pieces(top_mid, length, slope_len, out_dir, ang_deg, name, sag)
    return _tile_roof_plane_old(top_mid, length, slope_len, out_dir, ang_deg, name, sag)


def barge(a, b, name='H18_Barge'):
    a, b = Vector(a), Vector(b); d = b - a; L = d.length
    yaw = math.atan2(d.y, d.x); pit = -math.asin(max(-1, min(1, d.z / L)))
    return hewn_box(name, (a + b) / 2 - Vector((0, 0, .08)), (L + .1, .075, .26), M_WD2, (0, pit, yaw))


def ridge(p0, p1, z, name):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; n = int(d.length / .075)
    ax = d.normalized(); rb = bmesh.new()
    rotz = math.atan2(ax.y, ax.x)
    for k in range(n):
        c = p0 + ax * (.04 + k * .075); c.z = z + .2
        m = Matrix.Translation(c) @ Matrix.Rotation(rotz, 4, 'Z') @ Matrix.Rotation(.35, 4, 'Y') @ Matrix.Diagonal((.04, .3, .19, 1))
        bmesh.ops.create_cube(rb, size=1, matrix=m)
    o = from_bm(rb, name + 'Tiles', M_TL); set_attr(o, 'tv', lambda co: .3); set_attr(o, 'moss', lambda co: 0)
    mid = (p0 + p1) / 2
    box(name + 'Base', (mid.x, mid.y, z + .1), (d.length if abs(ax.x) > .5 else .34, d.length if abs(ax.y) > .5 else .34, .14), M_TL)
    for e, sgn in ((p0, -1), (p1, 1)):   # 翹角
        b0 = Vector((e.x, e.y, z))
        pts = [b0 - ax * sgn * .1 + Vector((0, 0, .18)), b0 + ax * sgn * .05 + Vector((0, 0, .32)), b0 + ax * sgn * .18 + Vector((0, 0, .55))]
        for k in range(2):
            cyl(name + 'Horn', pts[k], pts[k + 1], .09 - k * .025, M_TL, 8, .07 - k * .02)


# 主屋頂：前後兩坡，屋脊沿 x
SLM = math.hypot(D / 2 + OVY, (D / 2 + OVY) * TAN)
for sgn in (-1, 1):
    tile_roof_plane((0, 0, RIDGE + .06), W + 2 * OVX, SLM, (0, sgn, 0), math.degrees(SL_ANG), f'H18_Roof{"F" if sgn < 0 else "B"}', sag=.08)
ridge((-W / 2 - OVX, 0, RIDGE), (W / 2 + OVX, 0, RIDGE), RIDGE, 'H18_Ridge')
for xx in (-W / 2 - OVX + .03, W / 2 + OVX - .03):   # 兩端山牆博風板
    for sgn in (-1, 1):
        barge((xx, 0, RIDGE + .02), (xx, sgn * (D / 2 + OVY), RIDGE - (D / 2 + OVY) * TAN + .02))
# 左翼屋頂：左右兩坡，屋脊沿 y，從翼正面挑出到插進主屋頂
YW0, YW1 = YF - .55, -(RIDGE - WR) / TAN
SLW = math.hypot((X1 - X0) / 2 + .45, ((X1 - X0) / 2 + .45) * TAN)
for sgn in (-1, 1):
    tile_roof_plane((XW, (YW0 + YW1) / 2, WR + .06), YW1 - YW0, SLW, (sgn, 0, 0), math.degrees(SL_ANG), f'H18_Wing{"L" if sgn < 0 else "R"}', sag=.05)
ridge((XW, YW0, WR), (XW, YW1, WR), WR, 'H18_WRidge')
for sgn in (-1, 1):
    barge((XW, YW0 + .03, WR + .02), (XW + sgn * ((X1 - X0) / 2 + .45), YW0 + .03, WR - ((X1 - X0) / 2 + .45) * TAN + .02))
# 翼正面山牆下的樑頭
for k in range(4):
    x = X0 + (X1 - X0) * (k + .5) / 4
    zz = EAVE + (WR - EAVE) * (1 - abs(x - XW) / ((X1 - X0) / 2)) - .3
    cyl('H18_Purlin', (x, YF + .1, zz), (x, YF - .3, zz), .08, M_WD, 8)
# 煙囪（後右）
box('H18_Chimney', (W / 2 - 1.4, D / 2 - .9, RIDGE - .5), (.65, .65, 2.2), M_ST, bev=.03)
set_attr(ALL[-1], 'tv', lambda co: .45)
box('H18_ChimCap', (W / 2 - 1.4, D / 2 - .9, RIDGE + .6), (.85, .85, .1), M_ST)
set_attr(ALL[-1], 'tv', lambda co: .3)

# 窗：翼正面大木格窗＋小瓦簷；山牆小窗；後牆窗、後門
lattice_window((XW, YF - .02, 1.8), 1.2, 1.05, (0, -1, 0), 'H18_WinF')
lattice_window((X0 - .02, .6, 1.9), .7, .55, (-1, 0, 0), 'H18_WinL', eave=False)
lattice_window((W / 2 + .02, .4, 1.9), .7, .55, (1, 0, 0), 'H18_WinR', eave=False)
lattice_window((-1.5, D / 2 + .02, 1.9), .8, .6, (0, 1, 0), 'H18_WinB', eave=False)
box('H18_BackDoor', (1.8, D / 2 + .02, PL + 1.0), (.95, .08, 2.0), M_WD2, bev=.01)

# ---------------- 右邊內凹的廊 ----------------
stone_course(X1, W / 2, -D / 2 - .35, YP, 0, PL - .08, 'H18_PorchBase')
_fb = bmesh.new(); _ftv = []
_y = -D / 2 - .35
while _y < YP - .05:
    _dy = min(R.uniform(.45, .7), YP - _y); _x = X1 + R.uniform(0, .2) * 0
    while _x < W / 2 - .05:
        _dx = min(R.uniform(.5, .9), W / 2 - _x)
        _m = Matrix.Translation(((_x + _dx / 2), (_y + _dy / 2), PL - .04 + R.uniform(-.01, .01))) @ Matrix.Rotation(R.uniform(-.03, .03), 4, 'Z') @ Matrix.Diagonal((_dx - .03, _dy - .03, .08, 1))
        bmesh.ops.create_cube(_fb, size=1, matrix=_m); _ftv.append(R.random()); _x += _dx
    _y += _dy
_fo = from_bm(_fb, 'H18_PorchFlags', M_ST)
_bv = _fo.modifiers.new('bv', 'BEVEL'); _bv.width = .02; _bv.segments = 2; _bv.limit_method = 'NONE'
_at = _fo.data.attributes.new('tv', 'FLOAT', 'POINT')
for _i in range(len(_fo.data.vertices)):
    _at.data[_i].value = _ftv[_i // 8]
PY = -D / 2 - .15
for xx in (X1 + .15, (X1 + W / 2) / 2 + .3, W / 2 - .15):
    cyl('H18_PorchPost', (xx, PY, PL), (xx + R.uniform(-.02, .02), PY, EAVE - .42), .09, M_WD, 10)
cyl('H18_PorchBeam', (X1, PY, EAVE - .42), (W / 2 + .2, PY, EAVE - .42), .1, M_WD, 10)
DX = (X1 + W / 2) / 2 - .3
box('H18_Door', (DX, YP - .02, PL + 1.0), (1.1, .08, 2.0), M_WD2, bev=.01)
for sgn in (-1, 1):
    box('H18_DoorFrame', (DX + sgn * .62, YP - .05, PL + 1.07), (.12, .1, 2.15), M_WD, bev=.01)
box('H18_DoorLintel', (DX, YP - .05, PL + 2.17), (1.4, .12, .12), M_WD, bev=.01)
# 廊樑下：掛玉米、辣椒（7 串，玉米大束）
for k in range(7):
    xx = X1 + .55 + k * .58
    top = Vector((xx, PY, EAVE - .5))
    if k in (4, 5):
        for q in range(20):
            a = q * 2.4
            p = top - Vector((0, 0, .08 + q * .045)) + Vector((math.cos(a) * .05, math.sin(a) * .05, 0))
            cyl('H18_Chili', p, p + Vector((0, 0, -.12)) + Vector((math.cos(a) * .05, math.sin(a) * .05, 0)), .022, M_CHILI, 6, .004)
    else:
        for q in range(R.choice((8, 9, 10))):
            a = q * .9 + R.uniform(-.2, .2); rr = .05 + .03 * (q % 2)
            p0 = top - Vector((0, 0, .06 + .08 * (q % 3))) + Vector((math.cos(a) * .03, math.sin(a) * .03, 0))
            p1 = p0 + Vector((math.cos(a) * rr, math.sin(a) * rr, -.22))
            p2 = p1 + Vector((math.cos(a) * .015, math.sin(a) * .015, -.24))
            cyl('H18_Corn', p1, p1 + (p2 - p1) * 1.4, .06, M_CORN, 10, .032)
            cyl('H18_Husk', p0, p1, .014, M_STRAW, 5, .035)
    cyl('H18_String', top, top + Vector((0, 0, .1)), .006, M_STRAW, 4)
TX = W / 2 - .7
box('H18_Table', (TX, YP - .55, PL + .72), (1.1, .55, .06), M_WD, bev=.01)
for dx in (-.48, .48):
    for dy in (-.22, .22):
        box('H18_TLeg', (TX + dx, YP - .55 + dy, PL + .36), (.05, .05, .72), M_WD)
for k in range(32):
    r_ = k // 8; c_ = k % 8
    x = TX - .6 + c_ * .16 + (.08 if r_ % 2 else 0)
    cyl('H18_Log', (x, YP - .95, PL + .09 + r_ * .15), (x, YP - .25, PL + .09 + r_ * .15), .075, M_LOG, 8)
SX = X1 + .7
box('H18_ChairSeat', (SX, YP - .5, PL + .45), (.45, .45, .05), M_STRAW, bev=.01)
box('H18_ChairBack', (SX, YP - .3, PL + .85), (.45, .05, .8), M_STRAW, bev=.01)
for dx in (-.19, .19):
    for dy in (-.19, .19):
        box('H18_ChLeg', (SX + dx, YP - .5 + dy, PL + .22), (.04, .04, .45), M_STRAW)


# ---------------- 前面生活物件 ----------------
def lathe(name, prof, c, m, seg=20):
    bm = bmesh.new(); rings = []
    for r, z in prof:
        rings.append([bm.verts.new((c[0] + r * math.cos(2 * math.pi * k / seg), c[1] + r * math.sin(2 * math.pi * k / seg), c[2] + z)) for k in range(seg)])
    for i in range(len(rings) - 1):
        for k in range(seg):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % seg], rings[i + 1][(k + 1) % seg], rings[i + 1][k]))
    o = from_bm(bm, name, m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


lathe('H18_Jar', [(.12, 0), (.24, .1), (.28, .32), (.22, .55), (.14, .62), (.15, .68)], (X0 + .45, YF - .45, 0), M_POT)
lathe('H18_Jar2', [(.08, 0), (.16, .08), (.18, .22), (.12, .36), (.1, .4)], (X0 + .95, YF - .4, 0), M_POT)
lathe('H18_Basket', [(.18, 0), (.24, .05), (.28, .22), (.29, .24)], (X1 + .9, -D / 2 - .6, 0), M_STRAW)
# 竹編鳥籠／雞籠（直條＋上下圈）
cx, cy = XW + .9, YF - .5
for k in range(16):
    a = 2 * math.pi * k / 16
    cyl('H18_CageBar', (cx + .24 * math.cos(a), cy + .24 * math.sin(a), 0), (cx + .2 * math.cos(a), cy + .2 * math.sin(a), .62), .008, M_STRAW, 4)
for z, r in ((.02, .25), (.3, .23), (.6, .2)):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=.012, major_segments=24, minor_segments=4, location=(cx, cy, z)); link(bpy.context.object, M_STRAW)
lathe('H18_CageTop', [(.2, .6), (.12, .7), (.0, .74)], (cx, cy, 0), M_STRAW)
# 靠牆的大竹篩（斜立）
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=.45, depth=.04, location=(X1 - .4, YF - .3, .47), rotation=(math.radians(78), 0, 0))
link(bpy.context.object, M_STRAW)
bpy.ops.mesh.primitive_torus_add(major_radius=.45, minor_radius=.025, location=(X1 - .4, YF - .3, .47), rotation=(math.radians(78), 0, 0)); link(bpy.context.object, M_WD)
# 小長凳
box('H18_Bench', (X1 + 1.6, -D / 2 - .75, .32), (.9, .28, .05), M_WD, bev=.01)
for dx in (-.35, .35):
    box('H18_BLeg', (X1 + 1.6 + dx, -D / 2 - .75, .15), (.05, .24, .3), M_WD)


# ---------------- 爬藤（從前牆右下往上、往窗上散） ----------------
def vine(start, n_branch, height, spread, seed):
    rv = random.Random(seed)
    bm = bmesh.new(); lbm = bmesh.new()
    for b in range(n_branch):
        p = Vector(start) + Vector((rv.uniform(-.1, .1), 0, 0))
        d = Vector((rv.uniform(-spread, spread), 0, 1)).normalized()
        steps = rv.randint(14, 24)
        prev = None
        for k in range(steps):
            d = (d + Vector((rv.uniform(-.35, .35), 0, rv.uniform(-.05, .25)))).normalized()
            q = p + d * height / 18
            q.y = start[1] - .03
            r = .025 * (1 - k / steps) + .006
            m = Matrix.Translation((p + q) / 2) @ (q - p).to_track_quat('Z', 'Y').to_matrix().to_4x4()
            bmesh.ops.create_cone(bm, cap_ends=False, segments=5, radius1=r, radius2=r * .9, depth=(q - p).length, matrix=m)
            # 葉：每節 2–3 片，心形近似成菱形片
            for _ in range(rv.randint(5, 8)):
                c = q + Vector((rv.uniform(-.12, .12), -rv.uniform(.02, .08), rv.uniform(-.08, .08)))
                s = rv.uniform(.04, .085)
                ang = rv.uniform(0, 6.28)
                tl = Vector((math.cos(ang), 0, math.sin(ang))) * s
                tw = Vector((-math.sin(ang), -.35, math.cos(ang))) * s * .6
                vs = [lbm.verts.new(c), lbm.verts.new(c + tl * .25 + tw * .9), lbm.verts.new(c + tl * .7 + tw * .8), lbm.verts.new(c + tl * 1.15), lbm.verts.new(c + tl * .7 - tw * .8), lbm.verts.new(c + tl * .25 - tw * .9)]
                lbm.faces.new(vs)
            p = q
    from_bm(bm, 'H18_VineStem', M_WD2)
    lo = from_bm(lbm, 'H18_VineLeaf', M_LEAF)
    lo.modifiers.new('sol', 'SOLIDIFY').thickness = .004


vine((X1 - .5, YF - .02, PL), 8, 2.9, .6, 1)
vine((X0 + .4, YF - .02, PL), 5, 2.3, .5, 2)


# ---------------- 12/01：牆腳植物（草叢、大葉野菜、小白花）＋門廊布遮陽篷 ----------------
M_GRASS = bpy.data.materials.new('H18_Grass'); _gn, _gl, _gbb = nodes(M_GRASS)
_gtc = _gn.new('ShaderNodeTexCoord'); _gnz = noise_tex(_gn, 3, 3, .5, _gtc.outputs['Object'], _gl)
_gr = ramp(_gn, [(.3, (.05, .10, .02)), (.55, (.12, .20, .04)), (.8, (.26, .30, .08))]); _gl.new(_gnz.outputs['Fac'], _gr.inputs[0])
_gl.new(_gr.outputs['Color'], _gbb.inputs['Base Color']); _gbb.inputs['Roughness'].default_value = .6; _gbb.inputs['Transmission Weight'].default_value = .1
M_FLW = mat_simple('H18_Flower', [(.3, (.85, .82, .72)), (.7, (.95, .92, .85))], 5, .6, 0)
RG = random.Random(181)


def tuft(bm, x, y, n, h):
    for _ in range(n):
        a = RG.uniform(0, 6.28); lean = RG.uniform(.1, .45); hh = h * RG.uniform(.6, 1.1); w = RG.uniform(.012, .022)
        d = Vector((math.cos(a) * lean, math.sin(a) * lean, 1)).normalized()
        side = Vector((-math.sin(a), math.cos(a), 0)) * w
        b0 = Vector((x + RG.uniform(-.06, .06), y + RG.uniform(-.06, .06), 0))
        mid = b0 + d * hh * .55 + Vector((math.cos(a), math.sin(a), 0)) * hh * .1
        tip = b0 + d * hh + Vector((math.cos(a), math.sin(a), -.2)) * hh * .3
        vs = [bm.verts.new(b0 - side), bm.verts.new(b0 + side), bm.verts.new(mid + side * .7), bm.verts.new(mid - side * .7)]
        bm.faces.new(vs); t = bm.verts.new(tip); bm.faces.new((vs[3], vs[2], t))


def broadleaf(bm, x, y, n, s):
    for q in range(n):
        a = q * 2.4 + RG.uniform(-.3, .3); ls = s * RG.uniform(.7, 1.1)
        c0 = Vector((x, y, .02)); dv = Vector((math.cos(a), math.sin(a), RG.uniform(.5, 1.1))).normalized()
        side = Vector((-math.sin(a), math.cos(a), 0)) * ls * .45
        p1 = c0 + dv * ls * .45; p2 = c0 + dv * ls + Vector((0, 0, -ls * .25))
        vs = [bm.verts.new(c0), bm.verts.new(p1 + side), bm.verts.new(p2), bm.verts.new(p1 - side)]
        bm.faces.new(vs)


bmg, bml, bmf = bmesh.new(), bmesh.new(), bmesh.new()
edge_pts = []
for t in [i / 60 for i in range(61)]:   # 繞屋子一圈的牆腳點
    edge_pts.append((X0 - .25, YF + (D / 2 - YF) * t)); edge_pts.append((-W / 2 + (W) * t, D / 2 + .25))
    edge_pts.append((W / 2 + .25, -D / 2 + D * t)); edge_pts.append((X0 + (X1 - X0) * t, YF - .25))
for (x, y) in edge_pts:
    if RG.random() < .9:
        tuft(bmg, x + RG.uniform(-.15, .15), y + RG.uniform(-.15, .15), RG.randint(8, 16), RG.uniform(.22, .5))
    if RG.random() < .25:
        broadleaf(bml, x + RG.uniform(-.2, .2), y + RG.uniform(-.2, .2), RG.randint(5, 8), RG.uniform(.22, .38))
    if RG.random() < .08:
        for _ in range(RG.randint(3, 6)):
            fx, fy = x + RG.uniform(-.2, .2), y + RG.uniform(-.2, .2); fz = RG.uniform(.15, .35)
            r = bmesh.ops.create_icosphere(bmf, subdivisions=1, radius=.02, matrix=Matrix.Translation((fx, fy, fz)))
for o_, m_ in ((from_bm(bmg, 'H18_Grass', M_GRASS), None), (from_bm(bml, 'H18_BroadLeaf', M_LEAF), None), (from_bm(bmf, 'H18_Flowers', M_FLW), None)):
    pass

# 門廊布遮陽篷：從簷口往前斜拉、中間下垂、下襬不齊、褪色有補丁
_aw = mat_simple('H18_Awning', [(.3, (.36, .29, .19)), (.6, (.46, .38, .26)), (.85, (.54, .46, .33))], 3, .95, .1)
bma = bmesh.new(); G_ = []
AX0, AX1 = X1 + .2, W / 2 + .3
for j in range(9):
    row = []
    for i in range(25):
        u, v = i / 24, j / 8
        x = AX0 + (AX1 - AX0) * u
        y = -D / 2 - .9 - .55 * v
        z = EAVE - .32 - .3 * v - .12 * math.sin(math.pi * u) * math.sin(math.pi * v) - .025 * math.sin(u * 23 + v * 3)
        if j == 8:
            z -= .05 * abs(math.sin(u * 17)) + .03 * RG.random()
        row.append(bma.verts.new((x, y, z)))
    G_.append(row)
for j in range(8):
    for i in range(24):
        bma.faces.new((G_[j][i], G_[j][i + 1], G_[j + 1][i + 1], G_[j + 1][i]))
_ao = from_bm(bma, 'H18_Awning', _aw); _ao.modifiers.new('t', 'SOLIDIFY').thickness = .006
for p in _ao.data.polygons:
    p.use_smooth = True
for xx in (AX0 + .05, AX1 - .05):   # 兩根竹竿撐住前緣
    cyl('H18_AwnPole', (xx, -D / 2 - 1.45, 0), (xx, -D / 2 - 1.45, EAVE - .6), .025, M_STRAW, 6)

_gb0.inputs['Base Color'].default_value = (1, .62, .28, 1); _gb0.inputs['Emission Color'].default_value = (1, .55, .2, 1); _gb0.inputs['Emission Strength'].default_value = .55; _gb0.inputs['Base Color'].default_value = (.6, .25, .05, 1); _gb0.inputs['Emission Color'].default_value = (1, .42, .1, 1)
build_plaster()
# ---------------- 匯出／檢查渲染 ----------------
bpy.ops.object.select_all(action='DESELECT')
tri = 0
dg = bpy.context.evaluated_depsgraph_get()
for o in ALL:
    if o.type == 'MESH':
        e = o.evaluated_get(dg); tri += sum(len(p.vertices) - 2 for p in e.data.polygons)
print('H18 TRIS', tri)

bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object
sun.data.energy = 6.5; sun.data.color = (1, .74, .48); sun.data.angle = math.radians(1.5)
sun.rotation_euler = (math.radians(64), 0, math.radians(-38))
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.62, .66, .74, 1); bg.inputs['Strength'].default_value = .55
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0)); g = bpy.context.object
g.data.materials.append(mat_simple('H18_Ground', [(.3, (.25, .22, .17)), (.7, (.36, .31, .23))], 2, .95, .2))
sc.render.engine = 'CYCLES'
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
    for d in pr.devices:
        d.use = True
    sc.cycles.device = 'GPU'
except Exception as e:
    print('GPU?', e)
sc.cycles.samples = 24 if QUICK else 64
sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'


def shot(n, loc, tgt, lens, res=(1400, 1000)):
    bpy.ops.object.camera_add(location=loc); c = bpy.context.object; c.data.lens = lens
    c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = OUT + f'H18_{VER}_{n}.png'
    bpy.ops.render.render(write_still=True)


shot('k1', (-3.4, -11.8, 1.5), (.9, 0, 2.5), 28)   # 12/01：降到眼睛高度（設計圖 K1 是低機位，看得到簷下）
if 'wingtop' in argv:
    shot('wingtop', (-9, -12, 7.5), (-2.5, -2, 3), 30)
if 'roofzoom' in argv:
    shot('roofzoom', (2.5, -6.5, 3.4), (2.5, -2.0, 4.0), 35)          # 跟 K1 類似：左前方、看山牆和右側廊
if 'all' in argv:
    shot('front', (0, -14, 2.0), (0, 0, 2.4), 32)
    shot('right', (14, -3, 2.0), (0, -1, 2.2), 32)
    shot('back', (4, 14, 2.4), (0, 0, 2.4), 32)
    shot('left', (-14, 2, 2.2), (0, 0, 2.4), 32)
if 'save' in argv:
    bpy.ops.wm.save_as_mainfile(filepath=OUT + f'H18_CreekHouse_{VER}.blend')
print('H18 DONE')
