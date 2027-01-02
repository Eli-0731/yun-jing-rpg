# 青溪村院子包（B，joshsu54）共用：材質（照 docs/standards/material-kit 的 ct_mats 做法）、小幾何、看圖、烘貼圖、LOD、碰撞、匯出。
#   Blender 5.2。不要用 --factory-startup，也不要呼叫 read_factory_settings（這台機器的擴充套件會被關掉）。
import bpy, bmesh, os, sys, math, json, random
import numpy as np
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def arg(k, d=None):
    return next((a.split('=', 1)[1] for a in AV if a.startswith(k + '=')), d)


KIT = arg('kit', os.path.join(REPO, 'docs', 'standards', 'material-kit'))
sys.path.insert(0, KIT)
import ct_mats as K                                                            # noqa: E402


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.cameras, bpy.data.lights, bpy.data.worlds):
        for x in list(coll):
            if x.users == 0:
                coll.remove(x)


# ============ 材質 ============
WARM_GRANITE = ((.062, .054, .042), (.20, .176, .14))         # QS01 那套暖灰褐花崗岩（乾的）


def _bc_src(m):
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    return N, L, B, B.inputs['Base Color'].links[0].from_socket


def world_z(N, L):
    return K._sep_z(N, L, N.new('ShaderNodeNewGeometry').outputs['Position'])


WOOD_OLD = ((.03, .021, .014), (.07, .052, .035), (.125, .095, .066))      # 院子裡曬了多年的柱、門板：灰中帶褐（AgX 下 .1 左右才是灰褐，不是灰白）
WOOD_WET = ((.018, .013, .009), (.045, .034, .024), (.085, .066, .047))      # 常泡水、沾髒的桶、槽


def granite(name, cols=WARM_GRANITE, moss=.8, reach=.12, lichen=.35, splash=.32, speck=.11, grain=100, streak=.4, pale=1.0, cavity=0., mcol=None):
    """院牆、石槽用的花崗岩：K.stone＋每塊石頭的深淺（tv）＋牆腳濺泥（世界高度）＋苔。
    pale＝K.stone 裡灰白地衣大斑的強度（1 照原樣；院牆用 .15，不然白斑太大像迷彩）。"""
    m = K.stone(name, cols, speck=speck, moss=0, streak=streak, grain=grain)
    N, L, B, c = _bc_src(m)
    for n in N:                                                                  # 找到 K.stone 的灰白地衣塊 (.30,.30,.25)，把它的強度乘上 pale
        if n.bl_idname == 'ShaderNodeMixRGB' and not n.inputs[2].is_linked and tuple(round(x, 2) for x in n.inputs[2].default_value[:3]) == (.30, .30, .25):
            f = n.inputs[0].links[0].from_node
            if f.bl_idname == 'ShaderNodeMath': f.inputs[1].default_value *= pale
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'
    c = K.mix(N, L, 1, c, K.ramp(N, L, at.outputs['Fac'], [(0, (.68, .64, .60)), (.5, (.95, .93, .9)), (1, (1.22, 1.16, 1.06))]), 'MULTIPLY')
    gm = K.mask(N, L, K.nz(N, L, 2.6, 6, .65), .45, .72)
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', gm, .45), c, K.ramp(N, L, K.nz(N, L, 11, 5, .6), [(.3, (.07, .06, .045)), (.7, (.12, .10, .075))]))   # 灰褐污垢大片
    if splash:
        wz = world_z(N, L)
        edge = K.mth(N, L, 'ADD', wz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 7, 5, .6), .09))
        sp = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, edge, splash * .45, splash)), .82)
        c = K.mix(N, L, sp, c, K.ramp(N, L, K.nz(N, L, 30, 4, .6), [(.3, (.055, .040, .026)), (.7, (.12, .09, .06))]))
    if cavity:                                                                   # 石頭和石頭貼在一起的縫、凹窩：積灰土、長年不見光（烘得進 Albedo）
        ao = N.new('ShaderNodeAmbientOcclusion'); ao.only_local = True; ao.samples = 16; ao.inputs['Distance'].default_value = .07
        dirt = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, ao.outputs['AO'], .35, .9))
        dirt = K.mth(N, L, 'MULTIPLY', dirt, K.mth(N, L, 'ADD', .55, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 14, 5, .6), .6)))
        c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', dirt, cavity, True), c, (.028, .022, .015))
        pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']                  # 稜角被磕過：一小段一小段露出新鮮、較白的石面
        chip = K.mth(N, L, 'MULTIPLY', K.mask(N, L, pt, .52, .58), K.mask(N, L, K.nz(N, L, 26, 4, .6), .5, .62))
        c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', chip, .45 * cavity), c, (.34, .31, .26))
    L.new(c, B.inputs['Base Color'])
    if moss:
        K.mossify(m, moss, reach=reach, lichen=lichen, **({'col': mcol} if mcol else {}))
    return m


def mortar(name='QY_Mortar'):
    """石縫裡的泥灰：黃褐泥，摻碎草，凹處更深。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    c = K.ramp(N, L, K.nz(N, L, 6, 6, .65, None, ob), [(.3, (.045, .036, .025)), (.7, (.10, .08, .056))])
    c = K.mix(N, L, 1, c, K._grains(N, L, ob, 300, .7, 1.25), 'MULTIPLY')
    peb = K.mask(N, L, K.nz(N, L, 55, 3, .5, None, ob), .66, .69)                 # 泥裡的碎石子（不要長條纖維：長條會看成木紋）
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', peb, .6), c, (.17, .15, .12))
    fib = K.mask(N, L, K.nz(N, L, 1, 3, .5, (140, 25, 140), ob), .7, .72)
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', fib, .25), c, (.20, .16, .09))
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95
    L.new(K.bump(N, L, K.mth(N, L, 'ADD', K.nz(N, L, 40, 5, .6, None, ob), K.mth(N, L, 'MULTIPLY', K.nz(N, L, 9, 4, .6, None, ob), 1.5)), .8, .012), B.inputs['Normal'])
    K.mossify(m, .85, reach=.1)                                                  # 石縫裡積濕：苔最多的地方
    return m


def thatch(name, age=1.0, axis='Y', under_amt=.8):
    """茅草：草莖沿 axis（屋面往下流的方向）的細紋；age 越大越灰黑、苔越多。照 st11_alchemy.py 的 ST11_Thatch。
    一層一層：一把一把草束（幾公分寬，深淺交錯）→ 草莖（毫米級，莖和莖之間的黑縫）→ 零星幾根還沒曬灰的淺色新草。
    under_amt＝朝下的面壓暗多少（散出來的細草莖用 0：它們是三角柱，側面朝下，不能整根變黑）。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    st_ = {'X': (2.5, 60, 60), 'Y': (60, 2.5, 60), 'Z': (60, 60, 2.5)}[axis]
    st = K.nz(N, L, 1, 6, .7, st_, ob)
    fine = K.nz(N, L, 1, 4, .6, tuple(v * 3 for v in st_), ob)
    bund = K.nz(N, L, 1, 3, .5, tuple(v * .28 for v in st_), ob)                # 草束：約 5–8 公分寬一束
    hair = K.nz(N, L, 1, 2, .5, tuple(v * 7 for v in st_), ob)                  # 單根草莖
    a = age
    t = min(1, a / 1.5)                                                          # 新草金黃 → 老草灰褐（不是黃綠）
    lerp = lambda p, q: tuple(x + (y - x) * t for x, y in zip(p, q))
    lo, mid, hi = lerp((.07, .052, .03), (.035, .031, .025)), lerp((.25, .19, .10), (.115, .10, .078)), lerp((.46, .37, .21), (.25, .225, .18))
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'
    s = K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', st, .7), K.mth(N, L, 'MULTIPLY', fine, .3))
    s = K.mth(N, L, 'ADD', s, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', at.outputs['Fac'], .5), .25))
    s = K.mth(N, L, 'ADD', s, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', bund, .5), .45))
    c = K.ramp(N, L, s, [(.30, lo), (.5, mid), (.70, hi)])
    gapm = K.mask(N, L, hair, .30, .42)                                          # 莖和莖之間的黑縫
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, gapm), .55), c, K.mix(N, L, 1, c, (.35, .33, .3), 'MULTIPLY'))
    fresh = K.mth(N, L, 'MULTIPLY', K.mask(N, L, hair, .74, .8), K.mask(N, L, K.nz(N, L, 1, 2, .5, tuple(v * .9 for v in st_), ob), .6, .7))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', fresh, .55), c, lerp((.5, .41, .24), (.30, .27, .21)))   # 零星幾根較淺的草
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 1.6, 5, .6, None, ob), .45, .7), .55 + .25 * a), c, (.085, .08, .068))   # 雨淋灰黑大片
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 4.5, 5, .6, None, ob), .6, .74), .35 + .35 * a), c, (.045, .062, .022))  # 青苔斑
    gn = N.new('ShaderNodeNewGeometry'); sx = N.new('ShaderNodeSeparateXYZ'); L.new(gn.outputs['Normal'], sx.inputs[0])
    under = K.mask(N, L, K.mth(N, L, 'MULTIPLY', sx.outputs['Z'], -1), -.1, .35)  # 草片底面、側面朝下的一半：陰、髒、被煙燻
    if under_amt:
        c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', under, under_amt), c, (.05, .043, .033))
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .92
    hb = K.mth(N, L, 'ADD', K.mth(N, L, 'ADD', st, K.mth(N, L, 'MULTIPLY', fine, .5)), K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', bund, .8), K.mth(N, L, 'MULTIPLY', gapm, .5)))
    L.new(K.bump(N, L, hb, .9, .014), B.inputs['Normal'])
    m.use_backface_culling = False
    return m


def straw_mat(name='QY_Straw', wet=.0):
    """鋪地、散落的稻草：每根深淺（tv），乾的偏灰金，被泥浸到的下半部變褐黑（世界高度）。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'
    c = K.ramp(N, L, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', at.outputs['Fac'], .7), K.mth(N, L, 'MULTIPLY', K.nz(N, L, 20, 4, .6, None, ob), .3)),
               [(.15, (.08, .06, .03)), (.45, (.21, .165, .085)), (.8, (.34, .28, .15)), (1, (.42, .36, .22))])
    wz = world_z(N, L)
    dirt = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', wz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 9, 4, .6), .03)), .0, .05 + wet))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', dirt, .85), c, (.05, .036, .022))
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .85
    m.use_backface_culling = False
    return m


def mud_floor(name='QY_Mud'):
    """被踩爛的泥地：三層尺度；低窪處（頂點屬性 wet）積水發亮變深，高處乾、淺、龜裂一點。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    c = K.ramp(N, L, K.nz(N, L, 3, 6, .65, None, ob), [(.3, (.05, .036, .022)), (.7, (.125, .092, .058))])                     # 褐泥（不是黑泥）
    c = K.mix(N, L, 1, c, K.ramp(N, L, K.nz(N, L, 18, 8, .7, None, ob), [(.3, (.7, .68, .66)), (.7, (1.25, 1.2, 1.14))]), 'MULTIPLY')
    c = K.mix(N, L, 1, c, K._grains(N, L, ob, 380, .8, 1.15), 'MULTIPLY')
    wt = N.new('ShaderNodeAttribute'); wt.attribute_name = 'wet'
    w = K.mask(N, L, K.mth(N, L, 'ADD', wt.outputs['Fac'], K.mth(N, L, 'MULTIPLY', K.nz(N, L, 12, 4, .6, None, ob), .25)), .32, .6)
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', w, .8), c, K.ramp(N, L, K.nz(N, L, 6, 4, .6, None, ob), [(.3, (.022, .017, .011)), (.7, (.045, .036, .022))]))
    dry = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, wt.outputs['Fac'], .05, .25))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', dry, .3), c, (.12, .098, .07))
    L.new(c, B.inputs['Base Color'])
    L.new(K.mth(N, L, 'SUBTRACT', .93, K.mth(N, L, 'MULTIPLY', w, .78)), B.inputs['Roughness'])
    vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 14; L.new(ob, vo.inputs['Vector'])
    cr = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, vo.outputs['Distance'], 0, .02)), dry)
    h = K.mth(N, L, 'ADD', K.nz(N, L, 26, 6, .65, None, ob), K.mth(N, L, 'MULTIPLY', cr, -.6))
    L.new(K.bump(N, L, h, .55, .006), B.inputs['Normal'])
    return m


def swill(name='QY_Swill'):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    c = K.ramp(N, L, K.nz(N, L, 9, 5, .6, None, ob), [(.3, (.032, .028, .012)), (.6, (.07, .062, .03)), (.8, (.13, .11, .06))])
    sc_ = K.mask(N, L, K.nz(N, L, 22, 4, .6, None, ob), .62, .7)
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', sc_, .8), c, (.16, .14, .09))          # 浮著的糠皮
    L.new(c, B.inputs['Base Color'])
    L.new(K.mix(N, L, sc_, (.12, .12, .12), (.7, .7, .7)), B.inputs['Roughness'])
    L.new(K.bump(N, L, K.nz(N, L, 14, 4, .6, None, ob), .2, .003), B.inputs['Normal'])
    return m


def rust_iron(name='QY_Iron'):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    r = K.mask(N, L, K.nz(N, L, 14, 6, .7, None, ob), .4, .6)
    c = K.mix(N, L, r, (.030, .028, .026), K.ramp(N, L, K.nz(N, L, 40, 4, .6, None, ob), [(.3, (.06, .032, .015)), (.7, (.13, .065, .03))]))
    L.new(c, B.inputs['Base Color']); L.new(K.mix(N, L, r, (.55, .55, .55), (.9, .9, .9)), B.inputs['Roughness'])
    L.new(K.mix(N, L, r, (.6, .6, .6), (.0, .0, .0)), B.inputs['Metallic'])
    L.new(K.bump(N, L, K.nz(N, L, 60, 4, .6, None, ob), .4, .002), B.inputs['Normal'])
    return m


def rope_mat(name='QY_Rope'):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    L.new(K.ramp(N, L, K.nz(N, L, 150, 4, .6, None, ob), [(.3, (.10, .08, .05)), (.7, (.24, .19, .12))]), B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .95
    return m


def _vm(N, L, op, a, b=None):
    n = N.new('ShaderNodeVectorMath'); n.operation = op
    for i, q in enumerate((a, b)):
        if q is None: continue
        if isinstance(q, tuple): n.inputs[i].default_value = q
        else: L.new(q, n.inputs[i])
    return n.outputs['Value'] if op in ('LENGTH', 'DOT_PRODUCT', 'DISTANCE') else n.outputs['Vector']


def grain_wood(name, axis='Z', cols=None, crack=1.2, ring=.013, knots=.5, pith=.3):
    """看得到的木紋（照鋸開的舊杉木）：
    - 年輪：離髓心（偏在木料外 pith 公尺）的距離每 ring 公尺一圈，晚材是一條深色細線，邊界一邊漸一邊銳；
      板面上是順著木料、帶弧度的平行線，端面是同心弧。年輪被兩層雜訊推歪，不會是規則的條紋。
    - 纖維：沿木料拉長 80 倍的細雜訊。乾裂：順紋的細黑線，只在一段長度內出現，往裡凹。木節：零星的深色橢圓。
    - 舊化：早材被風化吃掉、晚材凸出（凹凸）；朝上的面曬灰；端面吸髒發黑；凹處積髒、稜角磨淺。
    - 每個物件用 Object Info 的亂數＋頂點屬性 tv 錯開紋路和深淺，同一批板子不會長得一樣。"""
    cols = cols or WOOD_OLD
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m)
    tc = N.new('ShaderNodeTexCoord'); oi = N.new('ShaderNodeObjectInfo')
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'
    seed = K.mth(N, L, 'ADD', oi.outputs['Random'], K.mth(N, L, 'MULTIPLY', at.outputs['Fac'], .37))
    off = N.new('ShaderNodeCombineXYZ')
    for k_, f in enumerate((13.1, 7.3, 5.7)): L.new(K.mth(N, L, 'MULTIPLY', seed, f), off.inputs[k_])
    p = _vm(N, L, 'ADD', tc.outputs['Object'], off.outputs[0])
    sp = N.new('ShaderNodeSeparateXYZ'); L.new(p, sp.inputs[0])
    i = 'XYZ'.index(axis); j, k = [q for q in range(3) if q != i]
    def st(al, ac):
        v = [ac] * 3; v[i] = al; return tuple(v)
    pr = K.mth(N, L, 'ADD', .04, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'FRACT', K.mth(N, L, 'MULTIPLY', seed, 3.7)), pith))   # 每塊板離髓心不一樣遠：近的出拱形紋、遠的是平行紋
    a1 = K.mth(N, L, 'ADD', sp.outputs[j], pr); a2 = K.mth(N, L, 'ADD', sp.outputs[k], K.mth(N, L, 'MULTIPLY', pr, .5))
    r = K.mth(N, L, 'SQRT', K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', a1, a1), K.mth(N, L, 'MULTIPLY', a2, a2)))
    d1 = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', K.nz(N, L, 1, 3, .5, st(.5, 2.2), p), .5), .03)
    d2 = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', K.nz(N, L, 1, 3, .5, st(4, 14), p), .5), .003)
    ringv = K.mth(N, L, 'MULTIPLY', ring, K.mth(N, L, 'ADD', .6, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 1, 2, .5, st(.8, 3), p), .9)))   # 年輪寬窄不一
    rr = K.mth(N, L, 'DIVIDE', K.mth(N, L, 'ADD', r, K.mth(N, L, 'ADD', d1, d2)), ringv)
    fr = K.mth(N, L, 'FRACT', rr)
    late = K.mth(N, L, 'MULTIPLY', K.mask(N, L, fr, .68, .9), K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, fr, .965, .995)))   # 晚材細線
    fib = K.nz(N, L, 1, 7, .72, st(2.5, 110), p)                                    # 纖維
    t0 = K.nz(N, L, 2.2, 4, .6, None, p)                                         # 整塊深淺
    ck = K.nz(N, L, 1, 2, .5, st(3.5, 55), p)                                    # 乾裂：細線＋長度限制
    line = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ABSOLUTE', K.mth(N, L, 'SUBTRACT', ck, .5)), .0, .014))
    lim = K.mask(N, L, K.nz(N, L, 1, 3, .5, st(1.6, 5), p), .56, .64)
    checks = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', line, lim), min(1., crack * .75), clamp=True)
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = st(2.4, 9); L.new(p, mp.inputs['Vector'])
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1.0; L.new(mp.outputs[0], vo.inputs['Vector'])
    wn = N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'; L.new(vo.outputs['Position'], wn.inputs['Vector'])
    knot = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, vo.outputs['Distance'], .045, .1)),
                 K.mask(N, L, wn.outputs['Value'], 1 - .22 * knots, 1 - .22 * knots + .01))
    s_ = K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', t0, .4), K.mth(N, L, 'MULTIPLY', fib, .42))
    s_ = K.mth(N, L, 'ADD', s_, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', at.outputs['Fac'], .5), .22))
    s_ = K.mth(N, L, 'ADD', s_, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', oi.outputs['Random'], .5), .18))
    c = K.ramp(N, L, s_, [(.22, cols[0]), (.42, cols[1]), (.62, cols[2])])
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', late, .32), c, tuple(v * .85 for v in cols[0]))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', fr, .18), c, cols[0])                                          # 一圈裡早材到晚材慢慢變深                 # 晚材深
    gn = N.new('ShaderNodeNewGeometry')
    gz = N.new('ShaderNodeSeparateXYZ'); L.new(gn.outputs['Normal'], gz.inputs[0])
    up = K.mask(N, L, gz.outputs['Z'], .35, .9)
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', up, .32), c, (.105, .1, .09))                                    # 朝上的面曬灰
    on = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Normal'], on.inputs[0])
    endf = K.mask(N, L, K.mth(N, L, 'ABSOLUTE', on.outputs[i]), .6, .85)
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', endf, .55), c, (.03, .022, .015))                                # 端面吸髒
    c = K.mix(N, L, knot, c, (.032, .02, .011))
    c = K.mix(N, L, checks, c, (.01, .008, .006))
    c = K.mix(N, L, 1, c, K.ramp(N, L, gn.outputs['Pointiness'], [(.46, (.62, .6, .58)), (.5, (1, 1, 1)), (.56, (1.3, 1.26, 1.2))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    h = K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', late, .55), K.mth(N, L, 'MULTIPLY', fib, .5))
    h = K.mth(N, L, 'SUBTRACT', h, K.mth(N, L, 'MULTIPLY', checks, 2.6))
    h = K.mth(N, L, 'ADD', h, K.mth(N, L, 'MULTIPLY', knot, .4))
    L.new(K.bump(N, L, h, .45, .0022), B.inputs['Normal'])
    L.new(K.mth(N, L, 'ADD', .8, K.mth(N, L, 'SUBTRACT', K.mth(N, L, 'MULTIPLY', checks, .12), K.mth(N, L, 'MULTIPLY', late, .08))), B.inputs['Roughness'])
    return m


def nail_stains(m, pts, rust=(.10, .045, .018)):
    """釘頭周圍的鏽暈＋往下流的一道鏽痕（世界座標，釘子位置 pts）。"""
    N, L, B, c = _bc_src(m)
    pos = N.new('ShaderNodeNewGeometry').outputs['Position']
    acc = None
    for pt in pts:
        q = _vm(N, L, 'SUBTRACT', pos, tuple(pt))
        dl = _vm(N, L, 'LENGTH', _vm(N, L, 'MULTIPLY', _vm(N, L, 'ADD', q, (0, 0, .028)), (1, 1, .36)))
        st = K.mth(N, L, 'MAXIMUM', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, dl, .003, .015)),
                   K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, _vm(N, L, 'LENGTH', q), .007, .02)))
        acc = st if acc is None else K.mth(N, L, 'MAXIMUM', acc, st)
    brk = K.mth(N, L, 'ADD', .45, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 60, 3, .6, None, pos), .35, .65), .55))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', acc, brk), .9), c, rust)
    L.new(c, B.inputs['Base Color'])


def bucket_marks(m, centre, hoops, water_z):
    """木桶：桶裡水面以下濕黑、水面一圈乾掉的垢線；桶外每道鐵箍下面往下流的鏽痕。"""
    N, L, B, c = _bc_src(m)
    gn = N.new('ShaderNodeNewGeometry'); pos = gn.outputs['Position']
    q = _vm(N, L, 'MULTIPLY', _vm(N, L, 'SUBTRACT', pos, (centre[0], centre[1], 0)), (1, 1, 0))
    inside = K.mask(N, L, K.mth(N, L, 'MULTIPLY', _vm(N, L, 'DOT_PRODUCT', gn.outputs['Normal'], _vm(N, L, 'NORMALIZE', q)), -1), .15, .5)
    wz = world_z(N, L)
    wet = K.mth(N, L, 'MULTIPLY', inside, K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, wz, water_z - .006, water_z + .004)))
    crust = K.mth(N, L, 'MULTIPLY', inside, K.mth(N, L, 'MULTIPLY', K.mask(N, L, wz, water_z - .004, water_z + .004),
                                                   K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, wz, water_z + .006, water_z + .014))))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', wet, .85), c, (.012, .011, .007))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', crust, .7), c, (.05, .052, .036))
    outside = K.mth(N, L, 'SUBTRACT', 1, inside)
    vert = K.mask(N, L, K.nz(N, L, 1, 4, .6, (45, 45, 1.6), pos), .55, .7)
    for hz in hoops:
        below = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, wz, hz - .02, hz - .014))
        fade = K.mask(N, L, K.mth(N, L, 'ADD', wz, K.mth(N, L, 'MULTIPLY', vert, .05)), hz - .15, hz - .02)
        rs = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', below, fade), K.mth(N, L, 'MULTIPLY', vert, outside))
        c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', rs, .8), c, (.12, .052, .02))
    L.new(c, B.inputs['Base Color'])
    rgh = B.inputs['Roughness']
    base_r = rgh.links[0].from_socket if rgh.links else rgh.default_value
    L.new(K.mth(N, L, 'SUBTRACT', base_r, K.mth(N, L, 'MULTIPLY', wet, .45)), rgh)


def stave_weather(m, centre, foot=.13, rim=(.33, .4)):
    """舊木桶的桶板（接在 grain_wood 後面、bucket_marks 前面）：
    - 纖維起毛：沿木紋拉很長的細溝，早材被水泡爛凹下去、晚材凸起（法線疊在原本的木紋凹凸上）；溝裡卡黑垢，凸起的纖維被摸得較淺。
    - 整片不均勻：往下流的水漬、手常抓的桶口一圈較淺、桶腳濺泥；稜邊靠幾何倒角受光。不用曲率（Pointiness）做磨白或積黑：桶板面數少，曲率在平面上亂跳，會變成一塊塊斑。
    - 粗糙度拉高且跟著纖維變（沒上漆的舊木頭不反光），高光才不會像塑膠。"""
    N, L, B, c = _bc_src(m)
    gn = N.new('ShaderNodeNewGeometry'); pos = gn.outputs['Position']
    tc = N.new('ShaderNodeTexCoord').outputs['Object']
    q = _vm(N, L, 'MULTIPLY', _vm(N, L, 'SUBTRACT', pos, (centre[0], centre[1], 0)), (1, 1, 0))
    outside = K.mask(N, L, _vm(N, L, 'DOT_PRODUCT', gn.outputs['Normal'], _vm(N, L, 'NORMALIZE', q)), .1, .5)
    wz = world_z(N, L)
    fib = K.nz(N, L, 1, 2, .5, (260, 260, 14), tc)                                # 細纖維溝（沿 Z；細節層只留兩層，多了低頻會疊成一塊塊深淺）
    grv = K.mask(N, L, K.nz(N, L, 1, 4, .6, (90, 90, 2.2), tc), .52, .62)          # 幾條比較深的被泡爛的溝
    c = K.mix(N, L, 1, c, K.ramp(N, L, fib, [(.3, (.55, .53, .5)), (.5, (.95, .95, .95)), (.72, (1.22, 1.18, 1.12))]), 'MULTIPLY')
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', grv, .7), c, (.02, .016, .011))
    blot = K.mask(N, L, K.nz(N, L, 1, 5, .65, (9, 9, 2.2), pos), .48, .72)         # 水漬：順著桶板往下流的長條，不是一塊塊斑
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', blot, .3), c, (.03, .024, .016))
    rim = K.mth(N, L, 'MULTIPLY', K.mask(N, L, wz, *rim), K.mask(N, L, K.nz(N, L, 18, 4, .6, None, pos), .35, .6))   # 桶口一圈被手摸淺
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', rim, .35), c, (.15, .13, .105))
    edge = K.mth(N, L, 'ADD', wz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 9, 4, .6, None, pos), .05))
    mud = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, edge, foot * .5, foot)), outside)
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', mud, .8), c, K.ramp(N, L, K.nz(N, L, 40, 3, .6, None, pos), [(.35, (.035, .027, .018)), (.65, (.075, .06, .042))]))
    L.new(c, B.inputs['Base Color'])
    nl = B.inputs['Normal'].links[0].from_socket if B.inputs['Normal'].links else None
    h = K.mth(N, L, 'SUBTRACT', K.mth(N, L, 'MULTIPLY', fib, .8), K.mth(N, L, 'MULTIPLY', grv, 1.2))
    L.new(K.bump(N, L, h, .8, .003, nl), B.inputs['Normal'])
    L.new(K.mth(N, L, 'ADD', .86, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', fib, .1), K.mth(N, L, 'MULTIPLY', grv, .06))), B.inputs['Roughness'])
    if 'Specular IOR Level' in B.inputs: B.inputs['Specular IOR Level'].default_value = .3


def board_weather(m, axis='Z', grey=.55, crack=1., warm=False, stain=0.):
    """露天多年的木柵板、橫桿（接在 grain_wood 後面）：照鄉下舊木柵——
    - 曬成銀灰：一片板上灰褐和原本的暖褐交雜，沿木紋一條條褪（不是整片均勻變灰）；被橫桿、板縫遮住的地方保留褐色。
    - 順紋起毛：早材被雨蝕凹下、晚材凸起，凹溝裡是黑的、凸起的纖維是淺灰（顏色跟著凹凸走，近看才有木頭的手感）。
    - 幾條長的乾裂深縫，端頭附近較多。
    - 雨水從上往下流的深色長條（世界座標），霧面粗糙度、幾乎不反光。"""
    N, L, B, c = _bc_src(m)
    tc = N.new('ShaderNodeTexCoord').outputs['Object']
    pos = N.new('ShaderNodeNewGeometry').outputs['Position']
    oi = N.new('ShaderNodeObjectInfo').outputs['Random']
    off = N.new('ShaderNodeCombineXYZ')
    for k_, f in zip('XYZ', (7.1, 3.3, 11.9)): L.new(K.mth(N, L, 'MULTIPLY', oi, f), off.inputs[k_])
    p = _vm(N, L, 'ADD', tc, off.outputs[0])
    i = 'XYZ'.index(axis)
    def st(al, ac):
        v = [ac] * 3; v[i] = al; return tuple(v)
    fib = K.nz(N, L, 1, 3, .55, st(8, 150), p)                                    # 起毛的纖維
    rib = K.nz(N, L, 1, 2, .5, st(5, 75), p)                                      # 粗一點的雨蝕溝
    ridge = K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', fib, .55), K.mth(N, L, 'MULTIPLY', rib, .45))
    sil = K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 1, 4, .6, st(1.1, 9), p), .3, .62), grey)    # 褪灰的範圍：沿木紋一條條
    gcol = K.ramp(N, L, ridge, [(.32, (.05, .036, .022)), (.5, (.15, .12, .085)), (.68, (.26, .225, .17))]) if warm else \
        K.ramp(N, L, ridge, [(.32, (.028, .025, .021)), (.5, (.075, .07, .062)), (.68, (.135, .128, .114))])
    c = K.mix(N, L, sil, c, gcol)
    c = K.mix(N, L, 1, c, K.ramp(N, L, ridge, [(.3, (.62, .6, .58)), (.5, (1, 1, 1)), (.7, (1.18, 1.15, 1.1))]), 'MULTIPLY')   # 沒褪灰的地方也跟著纖維深淺
    ck = K.nz(N, L, 1, 2, .5, st(1.8, 48), p)
    line = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ABSOLUTE', K.mth(N, L, 'SUBTRACT', ck, .5)), .0, .018))
    crk = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', line, K.mask(N, L, K.nz(N, L, 1, 3, .5, st(1.2, 4), p), .5, .6)), crack, clamp=True)
    c = K.mix(N, L, crk, c, (.008, .006, .005))
    rain = K.mask(N, L, K.nz(N, L, 1, 4, .6, (34, 34, 1.6), pos), .55, .72)        # 往下流的雨痕
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', rain, .45), c, (.03, .027, .022))
    if stain:                                                                    # 大片黑褐水漬：板子中下段一塊塊、邊緣不齊（雨水和豬拱的泥）
        wz_ = world_z(N, L)
        low = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', wz_, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 3, 4, .6, None, pos), .35)), .55, .85))
        blot = K.mask(N, L, K.nz(N, L, 1, 5, .62, (7, 7, 2.5), pos), .44, .56)
        sm = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', blot, low), stain, clamp=True)
        c = K.mix(N, L, sm, c, K.ramp(N, L, K.nz(N, L, 30, 3, .6, None, pos), [(.35, (.018, .012, .007)), (.65, (.045, .03, .016))]))
    c = K.mix(N, L, 1, c, K.ramp(N, L, K.nz(N, L, 60, 2, .5, None, p), [(.3, (.93, .93, .93)), (.7, (1.06, 1.06, 1.05))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    nl = B.inputs['Normal'].links[0].from_socket if B.inputs['Normal'].links else None
    h = K.mth(N, L, 'SUBTRACT', K.mth(N, L, 'MULTIPLY', ridge, 1.1), K.mth(N, L, 'MULTIPLY', crk, 1.6))
    L.new(K.bump(N, L, h, .9, .004, nl), B.inputs['Normal'])
    L.new(K.mth(N, L, 'ADD', .84, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', sil, .08), K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, ridge), .08))), B.inputs['Roughness'])
    if 'Specular IOR Level' in B.inputs: B.inputs['Specular IOR Level'].default_value = .28


def K_noise_col(N, L, v, sc):
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = 3; L.new(v, n.inputs['Vector']); return n.outputs['Color']


def bark_sheet(name, across='X', age=1., moss=.5):
    """杉樹皮屋面（一片片剝下來壓平的樹皮）：
    - 外皮：沿樹幹方向（垂直於 across 的兩軸都拉長，斜屋面上才不會出現等高線一樣的圈）一條條長纖維板，板與板之間是深的縱裂溝；裂溝裡黑，凸起的纖維板被曬成灰褐、稜上最淺。
    - 每片皮深淺不同（頂點屬性 tv），有幾片剛換上去的偏紅褐；age 越大越灰。
    - 內皮（朝下的面）：比較平滑的淺橘褐，有細纖維。
    - 下緣和裂溝裡積黑、少量青苔；霧面。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m)
    tc = N.new('ShaderNodeTexCoord').outputs['Object']
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'
    off = N.new('ShaderNodeCombineXYZ')
    for k_, f in zip('XYZ', (17.3, 9.1, 4.7)): L.new(K.mth(N, L, 'MULTIPLY', at.outputs['Fac'], f), off.inputs[k_])
    p = _vm(N, L, 'ADD', tc, off.outputs[0])
    i = 'XYZ'.index(across)
    def st(al, ac):
        v = [al] * 3; v[i] = ac; return tuple(v)
    fib = K.nz(N, L, 1, 3, .6, st(5, 170), p)                                     # 細纖維（低對比，只在近看時出現）
    wq0 = _vm(N, L, 'ADD', p, _vm(N, L, 'MULTIPLY', _vm(N, L, 'SUBTRACT', K_noise_col(N, L, p, 7), (.5, .5, .5)), (.05, .05, .05)))   # 裂紋走向歪一點
    def cells(al, ac, feat):
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = st(al, ac); L.new(wq0, mp.inputs['Vector'])
        v = N.new('ShaderNodeTexVoronoi'); v.feature = feat; v.inputs['Scale'].default_value = 1.; L.new(mp.outputs[0], v.inputs['Vector']); return v
    ed = cells(4.5, 58, 'DISTANCE_TO_EDGE').outputs['Distance']                    # 長鱗片狀的皮塊：約 20 cm 長、2 cm 寬
    cid = K._sep_z(N, L, cells(4.5, 58, 'F1').outputs['Color'])                    # 每塊自己的深淺
    brk = K.nz(N, L, 1, 3, .6, None, _vm(N, L, 'MULTIPLY', p, (13, 13, 13)))
    fis = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, ed, .01, .055)), K.mask(N, L, brk, .44, .62))   # 裂溝斷斷續續，不是一條條平行線
    plate = K.mask(N, L, ed, .02, .28)
    flk = K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 1, 4, .6, st(4, 13), p), .6, .64), K.mask(N, L, cid, .35, .45))   # 外皮剝掉一塊、露出內層紅褐
    tone = K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', at.outputs['Fac'], .6), K.mth(N, L, 'MULTIPLY', cid, .4))
    t = min(1., age / 1.5)
    fresh_c = K.ramp(N, L, fib, [(.25, (.085, .05, .031)), (.75, (.145, .088, .055))])        # 新皮：紅褐
    old_c = K.ramp(N, L, fib, [(.25, (.098, .076, .058)), (.75, (.165, .135, .106))])         # 曬過：灰褐
    gw = K.mth(N, L, 'ADD', t * .6, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', tone, .5), 1.1))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', gw, 1., True), fresh_c, old_c)
    c = K.mix(N, L, 1, c, K.ramp(N, L, tone, [(.2, (.72, .7, .68)), (.5, (1, 1, 1)), (.85, (1.28, 1.26, 1.22))]), 'MULTIPLY')
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', flk, .75), c, K.ramp(N, L, fib, [(.3, (.12, .056, .03)), (.7, (.18, .092, .052))]))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', fis, .62), c, (.034, .025, .018))                 # 裂溝深褐
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 9, 5, .65, None, p), .52, .72), .4), c, (.2, .18, .152))   # 日曬發白的片
    gn = N.new('ShaderNodeNewGeometry'); sz = N.new('ShaderNodeSeparateXYZ'); L.new(gn.outputs['Normal'], sz.inputs[0])
    dn = K.mask(N, L, K.mth(N, L, 'MULTIPLY', sz.outputs['Z'], -1), .1, .5)               # 朝下的內皮
    inner = K.ramp(N, L, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', fib, .7), K.mth(N, L, 'MULTIPLY', tone, .3)), [(.3, (.10, .055, .028)), (.7, (.21, .12, .062))])
    c = K.mix(N, L, dn, c, inner)
    sp = K.mask(N, L, K.nz(N, L, 5, 4, .6, None, tc), .62, .74)                             # 雨淋發黑的大片
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', sp, .45), c, (.03, .027, .022))
    mo = K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 7, 5, .6, None, tc), .64, .74), K.mth(N, L, 'SUBTRACT', 1, dn))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', mo, moss, True), c, K.ramp(N, L, K.nz(N, L, 60, 3, .6, None, tc), [(.3, (.02, .03, .008)), (.7, (.06, .075, .02))]))
    c = K.mix(N, L, 1, c, K.ramp(N, L, K.nz(N, L, 70, 2, .5, None, p), [(.3, (.92, .92, .92)), (.7, (1.07, 1.06, 1.05))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    h = K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', plate, 1.), K.mth(N, L, 'MULTIPLY', fib, .35))
    h = K.mth(N, L, 'SUBTRACT', h, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', fis, 1.4), K.mth(N, L, 'MULTIPLY', flk, .5)))
    L.new(K.bump(N, L, h, .9, .006), B.inputs['Normal'])
    L.new(K.mth(N, L, 'ADD', .86, K.mth(N, L, 'MULTIPLY', fis, .1)), B.inputs['Roughness'])
    if 'Specular IOR Level' in B.inputs: B.inputs['Specular IOR Level'].default_value = .25
    m.use_backface_culling = False
    return m


def droppings(m, centre, reach, amt=1.):
    """雞屎和羽毛的髒（畫在貼圖）：圍著 centre（世界 xy）reach 公尺內，朝上的面上一點點白灰帶綠褐的小斑；接在原本材質後面。"""
    N, L, B, c = _bc_src(m)
    gn = N.new('ShaderNodeNewGeometry'); pos = gn.outputs['Position']
    sz = N.new('ShaderNodeSeparateXYZ'); L.new(gn.outputs['Normal'], sz.inputs[0])
    up = K.mask(N, L, sz.outputs['Z'], .4, .8)
    d = _vm(N, L, 'LENGTH', _vm(N, L, 'MULTIPLY', _vm(N, L, 'SUBTRACT', pos, (centre[0], centre[1], 0)), (1, 1, 0)))
    near = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', d, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 4, 3, .6, None, pos), .25)), reach * .5, reach))
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 17
    L.new(_vm(N, L, 'ADD', pos, _vm(N, L, 'MULTIPLY', _vm(N, L, 'SUBTRACT', K_noise_col(N, L, pos, 55), (.5, .5, .5)), (.045, .045, 0))), vo.inputs['Vector'])   # 濺開的不規則邊
    siz = K.mth(N, L, 'MULTIPLY', K._sep_z(N, L, vo.outputs['Color']), .2)       # 每坨大小不同
    spot = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'SUBTRACT', vo.outputs['Distance'], siz), .06, .13))
    keep = K.mask(N, L, K.nz(N, L, 16, 2, .5, None, pos), .54, .6)
    s = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', spot, keep), K.mth(N, L, 'MULTIPLY', near, up))
    dk = K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 70, 3, .6, None, pos), .52, .62), s)
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', s, .85 * amt, True), c, (.40, .385, .33))              # 乾掉的白灰
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', dk, .6 * amt, True), c, (.05, .045, .022))            # 中間深綠褐
    smear = K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 9, 4, .6, None, pos), .55, .7), near)
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', smear, .35 * amt, True), c, (.12, .115, .095))       # 一片片抹開的灰
    L.new(c, B.inputs['Base Color'])


TILE_TONES = ((.06, .064, .068), (.077, .081, .085), (.095, .098, .101), (.125, .126, .126))   # 素燒青瓦的中灰（參考使用者給的板瓦照片）   # 小青瓦：還原燒的冷灰黑，每片差一點
TILE_BLEACH = (.2, .198, .19)          # 雨淋日曬、表皮褪掉的淺灰
TILE_BODY = (.23, .215, .19)             # 表皮剝落、缺角露出來的胎土（偏暖淺灰）
TILE_DUST = (.085, .07, .05)              # 溝裡積的泥灰
TILE_LICHEN = ((.17, .168, .15), (.23, .225, .2))
TILE_OCHRE = (.30, .21, .07)              # 黃色殼狀地衣，少
TILE_MOSS = ((.016, .022, .007), (.04, .05, .013), (.08, .085, .024))


def clay_tile(name, moss=1., lichen=1.):
    """小青瓦（舊）：頂點屬性 tv＝每片深淺、tr＝每片的雜訊錯位、tl＝沿瓦長 0 下端→1 上端、tu＝離瓦中線 0→1 瓦邊、ch＝低處（板瓦溝心）。
    - 冷灰黑底色，一片瓦裡有燒窯雲紋；露在外面的下半段被雨淋淺、被壓住的上半段深；
    - 下緣一圈水線和幾道往下流的雨痕；
    - 表皮剝落成一塊塊（露出暖淺灰胎土、邊緣有台階）、下緣和側邊缺角；
    - 筒瓦背上灰白殼狀地衣圓斑、少數黃斑；板瓦溝裡積泥灰、長苔；
    尺度都在 1 cm 以上（2048 烘下來約 300 px/m，更細的看不到）。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m)
    def A(n):
        a = N.new('ShaderNodeAttribute'); a.attribute_name = n; return a.outputs['Fac']
    tv, tr, tl, tu, ch = A('tv'), A('tr'), A('tl'), A('tu'), A('ch')
    pos = N.new('ShaderNodeNewGeometry').outputs['Position']
    off = N.new('ShaderNodeCombineXYZ')
    for k_, f_ in zip('XYZ', (13.7, 5.3, 9.1)): L.new(K.mth(N, L, 'MULTIPLY', tr, f_), off.inputs[k_])
    va = N.new('ShaderNodeVectorMath'); va.operation = 'ADD'; L.new(pos, va.inputs[0]); L.new(off.outputs[0], va.inputs[1])
    P = va.outputs[0]                                                            # 每片瓦自己的雜訊
    exp = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, tl, .42, .62))                  # 露在外面的下半段＝1
    T = TILE_TONES
    s_ = K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', tv, .8), K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', K.nz(N, L, 4, 3, .5, None, P), .5), .3))
    c = K.ramp(N, L, s_, [(.0, T[0]), (.33, T[1]), (.66, T[2]), (1., T[3])])
    c = K.mix(N, L, 1, c, K.ramp(N, L, K.nz(N, L, 11, 4, .6, None, P), [(.35, (.95, .95, .96)), (.65, (1.05, 1.04, 1.03))]), 'MULTIPLY')   # 燒窯雲紋
    c = K.mix(N, L, 1, c, K.ramp(N, L, exp, [(0, (.78, .78, .78)), (1, (1, 1, 1))]), 'MULTIPLY')                  # 壓住的上段潮、深
    bl = K.mth(N, L, 'MULTIPLY', exp, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 6, 4, .6, None, P), .38, .7), .55))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', bl, K.mth(N, L, 'SUBTRACT', 1.15, ch), True), c, TILE_BLEACH)         # 雨淋褪色，筒瓦背最多
    lip = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, tl, .0, .07))
    streak = K.mask(N, L, K.nz(N, L, 1, 3, .5, (36, 3, 3), P), .6, .72)                                            # 沿坡往下的雨痕（橫向細、沿坡長）
    dk = K.mth(N, L, 'MAXIMUM', K.mth(N, L, 'MULTIPLY', lip, .55), K.mth(N, L, 'MULTIPLY', streak, K.mth(N, L, 'MULTIPLY', exp, .5)))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', dk, .7), c, (.04, .041, .043))
    edge = K.mth(N, L, 'MAXIMUM', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, tl, .0, .05)), K.mask(N, L, tu, .9, 1.))
    chip = K.mth(N, L, 'MULTIPLY', edge, K.mask(N, L, K.nz(N, L, 18, 3, .5, None, P), .7, .73))          # 零星幾個缺口，不是一整圈
    sp = K.mth(N, L, 'MULTIPLY', exp, K.mask(N, L, K.nz(N, L, 9, 5, .62, None, P), .695, .71))                     # 表皮一塊塊剝落
    body = K.mth(N, L, 'MAXIMUM', chip, sp)
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', body, .9), c, K.mix(N, L, K.mask(N, L, K.nz(N, L, 40, 2, .5, None, P), .4, .6), TILE_BODY, (.12, .11, .095)))
    c = K.mix(N, L, 1, c, K.ramp(N, L, K.nz(N, L, 24, 3, .6, None, P), [(.3, (.96, .96, .96)), (.7, (1.04, 1.04, 1.03))]), 'MULTIPLY')    # 手工壓坯的斑駁
    c = K.mix(N, L, 1, c, K.ramp(N, L, K.nz(N, L, 85, 2, .5, None, P), [(.3, (.92, .92, .92)), (.7, (1.08, 1.08, 1.06))]), 'MULTIPLY')  # 砂粒：亮暗顆粒，打掉塑膠的平滑感
    pore = K.mask(N, L, K.nz(N, L, 55, 2, .5, None, P), .66, .7)
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', pore, .0), c, (.045, .046, .048))   # 照片上沒有深色小點：關掉
    bump_l = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, ch), exp)
    colony = K.mask(N, L, K.nz(N, L, 3, 3, .5, None, pos), .55, .7)                   # 地衣成片長在幾處，不是滿屋頂撒點
    lc = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', bump_l, colony), K.mask(N, L, K.nz(N, L, 22, 3, .55, None, P), .62, .68))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', lc, .7 * lichen, True), c, K.ramp(N, L, K.nz(N, L, 90, 2, .5, None, P), [(.35, TILE_LICHEN[0]), (.65, TILE_LICHEN[1])]))
    oc = K.mth(N, L, 'MULTIPLY', bump_l, K.mask(N, L, K.nz(N, L, 20, 2, .45, None, pos), .78, .8))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', oc, .8 * lichen, True), c, TILE_OCHRE)
    du = K.mask(N, L, ch, .3, .8)
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', du, K.mask(N, L, K.nz(N, L, 15, 3, .6, None, pos), .35, .6)), c, TILE_DUST)   # 溝裡泥灰
    fall = K.nz(N, L, 1, 4, .6, (14, 3, 14), pos)
    mm = K.mth(N, L, 'MULTIPLY', K.mask(N, L, ch, .35, .85), K.mask(N, L, K.mth(N, L, 'ADD', fall, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 45, 3, .6, None, pos), .25)), .55, .7))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', mm, moss, True), c, K.ramp(N, L, K.nz(N, L, 25, 4, .6, None, pos), [(.25, TILE_MOSS[0]), (.55, TILE_MOSS[1]), (.85, TILE_MOSS[2])]))
    L.new(c, B.inputs['Base Color'])
    r_ = K.mth(N, L, 'ADD', .9, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'ADD', body, K.mth(N, L, 'ADD', mm, lc)), .14))
    L.new(K.mth(N, L, 'ADD', r_, K.mth(N, L, 'MULTIPLY', bl, .06)), B.inputs['Roughness'])
    h = K.mth(N, L, 'ADD', K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', K.nz(N, L, 7, 3, .6, None, P), .9), K.mth(N, L, 'MULTIPLY', K.nz(N, L, 90, 2, .6, None, P), .45)),
              K.mth(N, L, 'MULTIPLY', body, -1.))   # 手壓的起伏＋砂粒；剝落、缺角凹一階
    h = K.mth(N, L, 'ADD', h, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', lc, .35), K.mth(N, L, 'MULTIPLY', mm, .6)))
    h = K.mth(N, L, 'ADD', h, K.mth(N, L, 'MULTIPLY', pore, -.1))
    L.new(K.bump(N, L, h, .8, .003), B.inputs['Normal'])
    if 'Specular IOR Level' in B.inputs: B.inputs['Specular IOR Level'].default_value = .2    # 素燒陶，幾乎沒有高光
    return m


WOOD_TAN = ((.075, .045, .02), (.2, .132, .068), (.33, .23, .125))           # 鋸開曬過幾年的杉木板：暖黃褐、偏亮（QY01b 照 scene-2／tv-2）
WOOD_MID = ((.038, .022, .012), (.095, .06, .033), (.16, .108, .066))      # 用了幾年、還沒曬灰的暖褐木（QY01b 木柵比 QY01a 新）


def wood(name, axis, cols=K.WOOD_GREY, crack=1.2, damp=.0, moss=.0, **gw):
    """grain_wood（看得到的年輪、纖維、乾裂、木節）＋下段潮濕發黑（世界高度 damp 公尺以下）＋苔。"""
    m = grain_wood(name, axis, cols, crack, **gw)
    if damp:
        N, L, B, c = _bc_src(m)
        edge = K.mth(N, L, 'ADD', world_z(N, L), K.mth(N, L, 'MULTIPLY', K.nz(N, L, 6, 4, .6), .08))
        d = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, edge, damp * .3, damp))
        c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', d, .75), c, (.035, .026, .016))
        L.new(c, B.inputs['Base Color'])
    if moss:
        K.mossify(m, moss, reach=.08)
    return m


# ============ 小幾何 ============
def set_attr(o, name, vals):
    a = o.data.attributes.get(name) or o.data.attributes.new(name, 'FLOAT', 'POINT')
    a.data.foreach_set('value', np.array(vals, np.float32))


def stone_block(bm, c, s, seed, rot=0., ex=4.5, sub=2, lump=.05, cuts=5, chop=(1.05, 1.45), face=.55):
    """一塊砌牆用的毛石：方一點的超橢圓體，用幾個大平面把角削掉（像打過的石頭，不是枕頭），面上小起伏；
    face＝朝牆外那兩面（局部 ±y）壓平的程度，牆面才會大致平整。回傳新頂點數。"""
    rr = random.Random(seed)
    tb = bmesh.new()
    bmesh.ops.create_cube(tb, size=2)
    bmesh.ops.subdivide_edges(tb, edges=list(tb.edges), cuts=sub + 1, use_grid_fill=True)
    vs = list(tb.verts)
    sd = Vector((seed * 3.7, seed * 1.3, seed * 5.9))
    ca, sa = math.cos(rot), math.sin(rot)
    pl = []
    for _ in range(cuts):
        if rr.random() < .7:                                                     # 牆面上看到的輪廓：斜切成多邊形（法線幾乎在 x–z 平面）
            a = rr.uniform(0, math.tau); n = Vector((math.cos(a), rr.uniform(-.25, .25), math.sin(a))).normalized()
            pl.append((n, rr.uniform(.6, .88) * (abs(n.x) + abs(n.z))))
        else:                                                                    # 削掉一個角
            n = Vector((rr.choice((-1, 1)) * rr.uniform(.3, 1), rr.choice((-1, 1)) * rr.uniform(.3, 1), rr.choice((-1, 1)) * rr.uniform(.3, 1))).normalized()
            pl.append((n, rr.uniform(*chop) * (abs(n.x) + abs(n.y) + abs(n.z)) * .62))
    tap, shx, tw = rr.uniform(-.18, .12), rr.uniform(-.16, .16), rr.uniform(-.12, .12)   # 上窄下寬、斜一邊、在牆面上轉一點
    e2 = ex * 2.2                                                                # 稜角只圓一點點
    for v in vs:
        p = v.co
        v.co = p / (abs(p.x) ** e2 + abs(p.y) ** e2 + abs(p.z) ** e2) ** (1 / e2)
    for n, d in pl:                                                              # 真的切掉：每一刀留下一個平的斷面、一條利的稜（敲開的花崗岩），不是把頂點推擠成皺褶
        g = list(tb.verts) + list(tb.edges) + list(tb.faces)
        bmesh.ops.bisect_plane(tb, geom=g, plane_co=n * d, plane_no=n, clear_outer=True, dist=1e-4)
        be = [e for e in tb.edges if e.is_boundary]
        if be:
            nf = bmesh.ops.holes_fill(tb, edges=be, sides=0)['faces']
            if nf: bmesh.ops.poke(tb, faces=nf)                                    # 斷面中間加一點，之後才有一點點貝殼狀起伏
    vs = list(tb.verts)
    for v in vs:
        p = v.co.copy()
        p.x = p.x * (1 + tap * p.z) + shx * p.z
        p.x, p.z = p.x * math.cos(tw) - p.z * math.sin(tw) * s[2] / s[0], p.z * math.cos(tw) + p.x * math.sin(tw) * s[0] / s[2] * .3
        p.y *= 1 + lump * K.fb(p + sd, 1.3, 3)                                    # 只往牆外鼓一點，不整顆膨脹
        p += p.normalized() * (.016 * K.fb(p + sd, 4.5, 2) - .014 * abs(K.fb(p + sd, 9, 2)))     # 鑿痕小面（斷面本身已經夠碎，起伏收小一點才看得出是平的）
        if abs(p.y) > 1 - face * .4: p.y = math.copysign((1 - face * .4) + (abs(p.y) - (1 - face * .4)) * (1 - face), p.y)
        x, y, z = p.x * s[0] / 2, p.y * s[1] / 2, p.z * s[2] / 2
        v.co = Vector((c[0] + x * ca - y * sa, c[1] + x * sa + y * ca, c[2] + z))
    mp = {v: bm.verts.new(v.co) for v in vs}
    for f in tb.faces:
        bm.faces.new([mp[v] for v in f.verts])
    tb.free()
    return len(vs)


def prism_strand(bm, p0, p1, r0, r1=None):
    """一根草莖：三角柱（6 面）。"""
    r1 = r0 * .6 if r1 is None else r1
    d = (p1 - p0).normalized(); u = d.orthogonal().normalized(); v = d.cross(u)
    A = [bm.verts.new(p0 + r0 * (math.cos(t) * u + math.sin(t) * v)) for t in (0, 2.094, 4.189)]
    Bv = [bm.verts.new(p1 + r1 * (math.cos(t) * u + math.sin(t) * v)) for t in (0, 2.094, 4.189)]
    for k in range(3):
        bm.faces.new((A[k], A[(k + 1) % 3], Bv[(k + 1) % 3], Bv[k]))
    return 6


def ribbon_strand(bm, p0, p1, r0, r1=None):
    """一根草莖：一條扁草片（4 個頂點、2 個三角形），寬面朝上、朝外。
    三角柱的側面一半朝下，在遊戲裡整根會比屋面黑；扁片和屋面受光一樣，看起來才是同一把草散出來的。"""
    r1 = r0 * .45 if r1 is None else r1
    d = (p1 - p0).normalized()
    w = d.cross(Vector((0, 0, 1)))
    if w.length < .2: w = d.cross(Vector((0, -1, 0)))
    w.normalize(); w *= .85
    for q in (p0 - w * r0, p0 + w * r0, p1 + w * r1, p1 - w * r1): bm.verts.new(q)
    bm.verts.ensure_lookup_table(); v = bm.verts[-4:]
    bm.faces.new(v)
    return 4


def tube(name, pts, r, mat, nu=8, cap=True):
    b = bmesh.new(); rings = []; pts = [Vector(p) for p in pts]; n = len(pts)
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized(); u = d.orthogonal().normalized(); v = d.cross(u)
        rr = r[i] if isinstance(r, (list, tuple)) else r
        rings.append([b.verts.new(p + rr * (math.cos(2 * math.pi * k / nu) * u + math.sin(2 * math.pi * k / nu) * v)) for k in range(nu)])
    for a, c in zip(rings, rings[1:]):
        for k in range(nu):
            b.faces.new((a[k], a[(k + 1) % nu], c[(k + 1) % nu], c[k]))
    if cap:
        b.faces.new(rings[0][::-1]); b.faces.new(rings[-1])
    return K.mesh_obj(b, name, mat)


def lathe(name, prof, mat, n=36):
    b = bmesh.new(); rings = []
    for r, z in prof:
        rings.append([b.verts.new((0, 0, z))] if r < 1e-5 else [b.verts.new((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z)) for k in range(n)])
    for a, c in zip(rings, rings[1:]):
        if len(a) == 1 and len(c) == 1: continue
        for k in range(n):
            if len(a) == 1: b.faces.new((a[0], c[k], c[(k + 1) % n]))
            elif len(c) == 1: b.faces.new((a[k], a[(k + 1) % n], c[0]))
            else: b.faces.new((a[k], a[(k + 1) % n], c[(k + 1) % n], c[k]))
    return K.mesh_obj(b, name, mat)


def rope_wrap(name, c, axis_dir, r, turns, pitch, mat, rr=.006):
    """綁在柱子上的繩：螺旋幾圈。"""
    d = Vector(axis_dir).normalized(); u = d.orthogonal().normalized(); v = d.cross(u)
    pts = [Vector(c) + r * (math.cos(a) * u + math.sin(a) * v) + d * (pitch * a / (2 * math.pi)) for a in [k * .4 for k in range(int(turns * 2 * math.pi / .4) + 1)]]
    return tube(name, pts, rr, mat, 6, False)


# ============ 看圖（程序材質，不烘） ============
def gpu():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    try:
        p = bpy.context.preferences.addons['cycles'].preferences
        for t in ('OPTIX', 'CUDA'):
            try:
                p.compute_device_type = t; break
            except TypeError:
                pass
        p.get_devices()
        for x in p.devices: x.use = True
        sc.cycles.device = 'GPU'
    except Exception as e:
        print('CPU', e)


def ground_mat():
    m = bpy.data.materials.new('REF_Ground'); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    c = K.ramp(N, L, K.nz(N, L, 1.2, 6, .65, None, ob), [(.3, (.09, .072, .05)), (.7, (.19, .155, .11))])
    c = K.mix(N, L, 1, c, K._grains(N, L, ob, 160, .75, 1.2), 'MULTIPLY')
    g = K.mask(N, L, K.nz(N, L, .5, 4, .6, None, ob), .55, .7)
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', g, .6), c, K.ramp(N, L, K.nz(N, L, 30, 4, .6, None, ob), [(.3, (.04, .06, .015)), (.7, (.10, .13, .04))]))
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95
    L.new(K.bump(N, L, K.nz(N, L, 20, 6, .6, None, ob), .5, .01), B.inputs['Normal'])
    return m


def stage(wall=True, samples=96, sun=(48, 8, -38)):
    """白天驗收光（跟工作包 render_item.py 同一盞太陽、天空），地面、背後一面白灰牆（只是看圖用，不是物件的一部分）。"""
    sc = bpy.context.scene
    gpu(); sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.62, .74, .9, 1); bg.inputs[1].default_value = .75
    s = bpy.data.lights.new('Sun', 'SUN'); s.energy = 5; s.angle = .02; s.color = (1, .95, .86)
    so = bpy.data.objects.new('REF_Sun', s); so.rotation_euler = tuple(math.radians(a) for a in sun); sc.collection.objects.link(so)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=4, y_segments=4, size=12)
    K.mesh_obj(bm, 'REF_Ground', ground_mat()).location.z = -.004
    if wall:
        pm = K.plaster_mat('REF_Plaster')
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(9, .4, 3.2), verts=bm.verts)
        o = K.mesh_obj(bm, 'REF_Wall', pm, False); o.location = (0, 3.0, 1.6)


def shoot(path, loc, target, lens=35, res=(1536, 1024)):
    sc = bpy.context.scene
    cd = bpy.data.cameras.new('C'); c = bpy.data.objects.new('REF_Cam', cd); sc.collection.objects.link(c); sc.camera = c
    cd.lens = lens; cd.sensor_width = 36
    c.location = loc; c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = path; bpy.ops.render.render(write_still=True); print('RENDERED', path, flush=True)
    bpy.data.objects.remove(c)


def clay():
    """灰模：全部換成一個灰材質。"""
    m = bpy.data.materials.new('CLAY'); N, L, B = K.nodes(m); B.inputs['Base Color'].default_value = (.5, .5, .5, 1); B.inputs['Roughness'].default_value = .8
    for o in bpy.context.scene.objects:
        if o.type == 'MESH' and not o.name.startswith('REF_'):
            o.data.materials.clear(); o.data.materials.append(m)


# ============ 烘貼圖、LOD、碰撞、匯出 ============
def sel(objs, act=None):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = act or objs[0]


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def apply_mods(objs):
    for o in objs:
        sel([o])
        for md in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=md.name)


def _own_box(N, L):
    """照片底圖的三向投影（BOX）看的是合併後整個物件的方向，轉過角度的零件（側牆、斜屋面的瓦、繩子）會貼到側面去、拉成條紋。
    改成三張平貼，照每個零件自己的法線（lno 屬性）混合。"""
    bx = [t for t in N if t.type == 'TEX_IMAGE' and t.projection == 'BOX' and t.inputs['Vector'].links]
    if not bx: return
    M = lambda op, a, b=None: K.mth(N, L, op, a, b) if b is not None else K.mth(N, L, op, a, 0.)
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'lno'; sp = N.new('ShaderNodeSeparateXYZ'); L.new(at.outputs['Vector'], sp.inputs[0]); w = [M('POWER', M('ABSOLUTE', sp.outputs[i]), 5.) for i in range(3)]
    fy = M('DIVIDE', w[1], M('ADD', M('ADD', w[0], w[1]), 1e-6)); fz = M('DIVIDE', w[2], M('ADD', M('ADD', M('ADD', w[0], w[1]), w[2]), 1e-6))
    for t in bx:
        src = t.inputs['Vector'].links[0].from_socket; q = N.new('ShaderNodeSeparateXYZ'); L.new(src, q.inputs[0]); c = []
        for a, b in ((1, 2), (0, 2), (0, 1)):
            v = N.new('ShaderNodeCombineXYZ'); L.new(q.outputs[a], v.inputs[0]); L.new(q.outputs[b], v.inputs[1]); u = N.new('ShaderNodeTexImage'); u.image = t.image; u.extension = t.extension; u.interpolation = t.interpolation; L.new(v.outputs[0], u.inputs['Vector']); c.append(u.outputs['Color'])
        r = K.mix(N, L, fz, K.mix(N, L, fy, c[0], c[1]), c[2])
        for l in list(t.outputs['Color'].links): L.new(r, l.to_socket)
        N.remove(t)
def flatten(objs, name):
    """幾十個小零件合成一個網格再烘（每個物件各烘一次要同步整個場景，很慢）。
    合併前把每個零件自己的座標、法線、亂數存成屬性，材質裡的 TexCoord.Object／Normal、ObjectInfo.Random 改讀屬性，木紋方向和每件的差異都保留。"""
    apply_mods(objs); rr = random.Random(11)
    for o in objs:
        me = o.data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); own = 'lco' in me.attributes      # 彎的木板自己帶攤平的座標（木紋順著彎），不要蓋掉
        if not own: a = me.attributes.new('lco', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', co)
        if not own: a = me.attributes.new('lno', 'FLOAT_VECTOR', 'CORNER'); nn = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', nn); a.data.foreach_set('vector', nn)
        a = me.attributes.new('orand', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.full(n, rr.random(), np.float32))
        for nm in ('tv', 'wet'):
            if nm not in me.attributes: a = me.attributes.new(nm, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.zeros(n, np.float32))
    for m in {s.material for o in objs for s in o.material_slots if s.material}:
        N, L = m.node_tree.nodes, m.node_tree.links
        _own_box(N, L)
        for nd in list(N):
            if nd.type == 'TEX_COORD': mp = {'Object': ('lco', 'Vector'), 'Normal': ('lno', 'Vector')}
            elif nd.type == 'OBJECT_INFO': mp = {'Random': ('orand', 'Fac')}
            else: continue
            for sk, (an, out) in mp.items():
                ls = list(nd.outputs[sk].links)
                if not ls: continue
                at = N.new('ShaderNodeAttribute'); at.attribute_name = an
                for l in ls: L.new(at.outputs[out], l.to_socket)
    return join(objs, name)


def face_up(o, up=None, dirf=None):
    """單層薄片（土、草、羽毛）法線統一朝 up（預設朝上；dirf(面中心) 可逐面給方向）。Unity 的 URP Lit 就算開雙面也不翻背面法線，朝下的片在遊戲裡是黑的。"""
    up = up or Vector((0, 0, 1)); bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
    fl = [f for f in bm.faces if f.normal.dot(dirf(f.calc_center_median()) if dirf else up) < 0]; n = len(bm.faces)
    bmesh.ops.reverse_faces(bm, faces=fl); bm.to_mesh(o.data); bm.free(); o.data.update(); print('FACE_UP', o.name, len(fl), '/', n, flush=True)


AO_DIST, AO_MIN = .30, .22        # 遮蔽烘焙：最遠算 0.3 m，最暗留 0.22（URP 的環境光會再乘上它）


def _scale_islands(me):
    """照頂點屬性 uvk 縮小 UV 島。一整座島用同一個倍率（取島裡最大的，看得到的優先），不能逐點縮，跨兩種倍率的面會被拉長到整張圖。"""
    k = np.empty(len(me.vertices), np.float32); me.attributes['uvk'].data.foreach_get('value', k); k[k <= 0] = 1
    nl = len(me.loops); vi = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', vi); uv = np.empty(nl * 2, np.float32); ul = me.uv_layers.active.data
    ul.foreach_get('uv', uv); uv = uv.reshape(-1, 2); par = list(range(len(me.polygons)))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    seen = {}; q = np.round(uv * 1e5).astype(np.int64)
    for p in me.polygons:
        for li in p.loop_indices:
            j = seen.setdefault((vi[li], q[li, 0], q[li, 1]), p.index)
            if j != p.index: par[find(p.index)] = find(j)
    ks = {}; root = [find(i) for i in range(len(par))]
    for p in me.polygons: ks[root[p.index]] = max(ks.get(root[p.index], 0), float(min(k[v] for v in p.vertices)))
    for p in me.polygons: uv[p.loop_start:p.loop_start + p.loop_total] *= ks[root[p.index]]
    ul.foreach_set('uv', uv.ravel())


def tri_ngons(objs):
    """超過四邊的面先切成三角形、退化的面清掉。Unity 匯入時會把「自相交的多邊形」整片丟掉（木板端面缺一塊），Blender 裡看不出來。"""
    n = 0
    for o in objs:
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges); fl = [f for f in bm.faces if len(f.verts) > 4]; n += len(fl)
        bmesh.ops.triangulate(bm, faces=fl, quad_method='BEAUTY', ngon_method='EAR_CLIP'); bm.to_mesh(o.data); bm.free(); o.data.update()
    print('TRI_NGONS', n, flush=True)


def uv_from_attr(o, fn=None):
    """UV 直接讀頂點屬性 uu、vv（公尺）；fn(點) 給的話改用它算。"""
    me = o.data; me.uv_layers or me.uv_layers.new(name='UVMap'); ul = me.uv_layers.active.data; n = len(me.vertices)
    if fn: P_ = np.array([fn(v.co) for v in me.vertices], np.float32)
    else: P_ = np.zeros((n, 2), np.float32); [me.attributes[q].data.foreach_get('value', b := np.empty(n, np.float32)) or P_.__setitem__((slice(None), i), b) for i, q in enumerate(('uu', 'vv'))]
    vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi); ul.foreach_set('uv', P_[vi].ravel()); o['uv_done'] = 1


def uv_each(objs, down=.4, dark='_Inside'):
    """每個零件自己展 UV（全部一起展時，斜的料會把正面的板搶成一條條），再把每座島縮放到同一個實際尺寸；朝下、平常看不到的島縮成 down 倍，把貼圖讓給看得到的面。"""
    for o in objs:
        me = o.data
        if not me.polygons or o.get('uv_done'): continue                           # 整個被遮住、面都刪光的零件；uv_done＝腳本自己排好 UV 的（瓦、牆石：一塊一座島，1 單位＝1 公尺）
        if not me.uv_layers: me.uv_layers.new(name='UVMap')
        sel([o]); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.001, area_weight=.6, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
        me = o.data; ul = me.uv_layers.active.data; nl = len(me.loops); uv = np.empty(nl * 2, np.float32); ul.foreach_get('uv', uv); uv = uv.reshape(-1, 2); vi = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', vi)
        q = np.round(uv * 1e5).astype(np.int64); par = list(range(len(me.polygons))); seen = {}; R3 = o.matrix_world.to_3x3()
        def find(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        for p in me.polygons:
            for li in p.loop_indices:
                j = seen.setdefault((vi[li], q[li, 0], q[li, 1]), p.index)
                if j != p.index: par[find(p.index)] = find(j)
        A = {}
        for p in me.polygons:
            t = uv[p.loop_start:p.loop_start + p.loop_total]; x, y = t[:, 0], t[:, 1]; a = A.setdefault(find(p.index), [0., 0., 0.]); a[0] += p.area; a[1] += abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2; a[2] += p.area * (R3 @ p.normal).normalized().z
        for p in me.polygons: a = A[find(p.index)]; uv[p.loop_start:p.loop_start + p.loop_total] *= math.sqrt(a[0] / max(a[1], 1e-12)) * (down if a[2] / max(a[0], 1e-12) < -.6 else 1.) * o.get('uv_k', 1.)      # uv_k：幾乎被蓋住的零件（石縫的灰漿）縮小，貼圖讓給石頭
        dk = {i for i, m in enumerate(me.materials) if m and dark in m.name}      # 洞裡全黑的面：另外放一小點，不跟正面的板連成同一座島（會疊在一起，洞口上方多一塊黑影）
        for p in me.polygons:
            if p.material_index in dk: uv[p.loop_start:p.loop_start + p.loop_total] = [(9 + i * .0004 + p.index * .002, 9 + (j % 2) * .0008) for j, i in enumerate(range(p.loop_total))]
        ul.foreach_set('uv', uv.ravel())


def _big_island(me, ul, ps):
    """一群面裡貼圖座標連在一起、面積最大的那一塊。"""
    par = list(range(len(ps))); seen = {}
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for i, p in enumerate(ps):
        for li in p.loop_indices: u = ul[li].uv; j = seen.setdefault((me.loops[li].vertex_index, round(u.x, 5), round(u.y, 5)), i); par[find(i)] = find(j)
    G = {}
    for i, p in enumerate(ps): G.setdefault(find(i), []).append(p)
    return max(G.values(), key=lambda g: sum(p.area for p in g))


def class_lod(o, k, boxes, shell=True, best=False):
    """遠景 LOD 照零件分類減（頂點屬性 lk）：1 木板＝換成一個方盒；2 小零件＝整個拿掉；3 薄殼（瓦、樹皮）＝拿掉朝下的內面，剩一層再減。沒分類的照一般塌陷。
    boxes＝{板號 bid: (世界矩陣, 局部最小點, 局部最大點)}。方盒每一面的 UV 從原本那一面的貼圖座標推算（平面展開是線性的，用最小平方法求），貼圖不用重烘。"""
    if k < 2: return
    me = o.data; n = len(me.vertices); at = lambda q: (lambda a: (me.attributes[q].data.foreach_get('value', a), np.rint(a).astype(int))[1])(np.empty(n, np.float32)); bid, lk = at('bid'), at('lk')
    ul = me.uv_layers.active.data; F = {}
    for p in me.polygons:
        i = max(bid[v] for v in p.vertices)
        if lk[p.vertices[0]] == 1 and i: F.setdefault(i, []).append(p)
    new = []
    for i, ps in F.items():
        M, lo, hi = boxes[i]; Mi = M.inverted(); R = Mi.to_3x3(); E = (lo, hi); W = [me.vertices[j].co for j in {v for p in ps for v in p.vertices}]
        for ax in range(3):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            for sd in (0, 1):
                sel_ = [p for p in ps if (R @ p.normal).normalized()[ax] * (1 if sd else -1) > .85]
                if sum(p.area for p in sel_) < .25 * (hi[u] - lo[u]) * (hi[v] - lo[v]): continue                      # 這一面本來就被遮住刪掉了
                if best: sel_ = _big_island(me, ul, sel_)                     # best＝只照最大的那塊貼圖島推算
                X, Y = [], []
                for p in sel_:
                    for li in p.loop_indices: q = Mi @ me.vertices[me.loops[li].vertex_index].co; X.append((q[u], q[v], 1.)); Y.append(tuple(ul[li].uv))
                X, Y = np.array(X), np.array(Y); w = np.ones(len(X), bool)
                for _ in range(4): A = np.linalg.lstsq(X[w], Y[w], rcond=None)[0]; e = np.abs(X @ A - Y).max(1); w = e <= max(np.percentile(e, 60), .002)      # 同一面分成兩座島時只跟大的那座
                x0, x1, y0, y1 = X[w, 0].min(), X[w, 0].max(), X[w, 1].min(), X[w, 1].max(); C = [(0, 0), (1, 0), (1, 1), (0, 1)]; C = C if sd else C[::-1]; P_, U = [], []
                for c in C: q = [0, 0, 0]; q[ax] = E[sd][ax]; q[u] = E[c[0]][u]; q[v] = E[c[1]][v]; g = M @ Vector(q); t = min(W, key=lambda a: (a - g).length_squared); g = t if (t - g).length > .012 else g; z = Mi @ g; P_.append(g); U.append(tuple(np.array([min(max(z[u], x0), x1), min(max(z[v], y0), y1), 1.]) @ A))      # 斜切的板（蓋子下面）角落跟著原本的形狀，不會戳出去
                new.append((P_, U, sel_[0].material_index))
    bm = bmesh.new(); bm.from_mesh(me); L = bm.verts.layers.float['lk']; uvl = bm.loops.layers.uv.active; bm.normal_update(); C = lambda f: round(f.verts[0][L])
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if C(f) in (1, 2) or (shell and C(f) == 3 and f.normal.z < -.15)], context='FACES'); cache = {}
    for P_, U, mi in new:
        vs = []
        for p in P_:
            key = tuple(round(c, 5) for c in p)
            if key not in cache: cache[key] = bm.verts.new(p); cache[key][L] = 1.
            vs.append(cache[key])
        try: f = bm.faces.new(vs)
        except ValueError: continue
        f.material_index = mi; f.smooth = False
        for l, q in zip(f.loops, U): l[uvl].uv = q
    bm.to_mesh(me); bm.free(); me.update(); print('CLASS LOD', k, 'boards', len(F), 'faces', len(new), 'total', tris(o), flush=True)


def bake_atlas(objs, base, size, samples=16, margin=4, keep_uv=False, metal=False):
    """多個物件一起展成一張不重疊的 UV，再把它們的程序材質烘到同一套貼圖（每個物件自己的座標、Pointiness 都保留，木紋方向不會亂）。
    寫出 <base>_Albedo / _Normal / _ORM / _MaskURP.png，回傳烘好的材質。烘完物件換成這個材質。"""
    gpu(); sc = bpy.context.scene
    apply_mods(objs)
    for o in objs:
        if not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')
    sel(objs)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    if not keep_uv: bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.001, area_weight=.6, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in objs:                                                               # 頂點屬性 uvk（可省）：看不到的面貼圖縮小，省下來給看得到的（0＝沒設＝1 倍）
        if 'uvk' in o.data.attributes: _scale_islands(o.data)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    try:                                                                         # 島照實際形狀排（不是外框），留白約 3 px
        bpy.ops.uv.pack_islands(shape_method='CONCAVE', rotate=True, rotate_method='ANY', margin_method='FRACTION', margin=.0015)
    except TypeError:
        bpy.ops.uv.pack_islands(margin=.0015, rotate=True)
    bpy.ops.object.mode_set(mode='OBJECT')
    sc.render.bake.margin = margin
    mats = {s.material for o in objs for s in o.material_slots if s.material}
    out = {}; MET = []
    for m in (mats if metal else ()):                                            # 金屬度另外烘：漫反射顏色會被乘上（1−金屬度），亮鐵會烘成黑的，所以先關掉再烘顏色
        B = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); i = B.inputs['Metallic']; src = i.links[0].from_socket if i.links else None; MET.append((m, B, src, float(i.default_value)))
        if src: m.node_tree.links.remove(i.links[0])
        i.default_value = 0.
    wl = sc.world or bpy.data.worlds.new('bake'); sc.world = wl; d0 = wl.light_settings.distance; wl.light_settings.distance = AO_DIST      # 遮蔽只算近處：預設 10 m 會把整個陰影側壓黑
    for suf, typ, cs in (('Albedo', 'DIFFUSE', 'sRGB'), ('Normal', 'NORMAL', 'Non-Color'), ('Roughness', 'ROUGHNESS', 'Non-Color'), ('AO', 'AO', 'Non-Color')) + ((('Metal', 'ROUGHNESS', 'Non-Color'),) if metal else ()):
        if suf == 'Metal':                                                       # 把金屬度接到粗糙度那一格，借粗糙度烘出來
            for m, B, src, v in MET:
                i = B.inputs['Roughness']
                for l in list(i.links): m.node_tree.links.remove(l)
                i.default_value = v
                if src: m.node_tree.links.new(src, i)
        sc.cycles.samples = 64 if typ == 'AO' else samples
        im = bpy.data.images.new('bk_' + suf, size, size); im.colorspace_settings.name = cs
        tmp = []
        for m in mats:
            t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; m.node_tree.nodes.active = t; tmp.append((m, t))
        sel(objs)
        if typ == 'DIFFUSE': bpy.ops.object.bake(type=typ, pass_filter={'COLOR'})
        else: bpy.ops.object.bake(type=typ)
        im.filepath_raw = f'{base}_{suf}.png'; im.file_format = 'PNG'; im.save(); out[suf] = im.filepath_raw
        for m, t in tmp: m.node_tree.nodes.remove(t)
        bpy.data.images.remove(im)
    wl.light_settings.distance = d0
    ao, rg = AO_MIN + (1 - AO_MIN) * _px(base + '_AO.png'), _px(base + '_Roughness.png'); z0 = np.zeros_like(ao); one = np.ones_like(ao)
    mt = _px(base + '_Metal.png') if metal else z0
    if metal: os.remove(base + '_Metal.png')
    _save(base + '_ORM.png', (ao, rg, mt, one), size)
    _save(base + '_MaskURP.png', (mt, ao, z0, 1 - rg), size)
    os.remove(base + '_AO.png'); os.remove(base + '_Roughness.png')
    bm_ = baked_mat(os.path.basename(base) + '_Mat', base, metal=metal)
    for o in objs:
        o.data.materials.clear(); o.data.materials.append(bm_)
        for p in o.data.polygons: p.material_index = 0
    return bm_


def _px(path):
    im = bpy.data.images.load(path); im.colorspace_settings.name = 'Non-Color'
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
    return a.reshape(-1, 4)[:, 0]


def _save(path, chans, size):
    im = bpy.data.images.new('pk', size, size, alpha=True); im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(np.stack(chans, 1).astype(np.float32).ravel()); im.filepath_raw = path; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)


def baked_mat(name, base, alpha=False, metal=False):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m)
    for suf, cs in (('Albedo', 'sRGB'), ('Normal', 'Non-Color'), ('ORM', 'Non-Color')):
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{base}_{suf}.png', check_existing=True); t.image.colorspace_settings.name = cs
        if suf == 'Normal':
            nm = N.new('ShaderNodeNormalMap'); L.new(t.outputs[0], nm.inputs['Color']); L.new(nm.outputs[0], B.inputs['Normal'])
        elif suf == 'ORM':
            sp = N.new('ShaderNodeSeparateColor'); L.new(t.outputs[0], sp.inputs[0]); L.new(sp.outputs[1], B.inputs['Roughness']); metal and L.new(sp.outputs[2], B.inputs['Metallic'])
        else:
            L.new(t.outputs[0], B.inputs['Base Color'])
    m.use_backface_culling = False
    return m


def join(objs, name):
    sel(objs); bpy.ops.object.join(); o = bpy.context.object; o.name = name; o.data.name = name
    return o


def decimate(o, ratio):
    if ratio >= 1: return
    md = o.modifiers.new('dec', 'DECIMATE'); md.ratio = ratio; md.use_collapse_triangulate = True
    sel([o]); bpy.ops.object.modifier_apply(modifier='dec')


def _lod_mesh(c, r, small=12, seed=7, seams=None, tri0=None):
    """一級 LOD：
    1. 草莖、釘子這類小零件（面數 ≤ small 的連通塊）整根拿掉一部分，留下的比例跟著 r 走（不去壓它，壓了會變碎片）；
    2. 大零件的開口邊（背面剔掉後留下的邊）不准塌陷，牆石才不會被吃成一片片三角形；
    3. 剩下的面數預算平均分給大零件。"""
    import random
    rnd = random.Random(seed)
    tri0 = tri0 or sum(len(p.vertices) - 2 for p in c.data.polygons)
    bm = bmesh.new(); bm.from_mesh(c.data); bm.faces.ensure_lookup_table()
    seen = set(); comps = []
    for f in bm.faces:
        if f.index in seen: continue
        st, comp = [f], []
        seen.add(f.index)
        while st:
            g = st.pop(); comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); st.append(h)
        comps.append(comp)
    keep = max(.04, r * .9)
    solid = {i for i, m in enumerate(c.data.materials) if m and any(k in m.name for k in ('_Wall_', '_Ground_', '_Wood_', '_Weave_', '_Cane_', '_Shed_', '_Kit_'))}   # 圓木、木柴的端面是獨立的一小片，也不能當碎屑拿掉；石片、木片少了會變成透光的洞：只拿草莖、釘子
    big = lambda comp: sum(f.calc_area() for f in comp) > .01                  # 面少但面積大的（桶裡的水面、槽裡的餿水）也不拿，拿了桶就變空的
    lkL = bm.verts.layers.float.get('lk'); done = lambda comp: lkL and r < .4 and round(comp[0].verts[0][lkL]) == 1      # 已經照結構重建好的（遠景的瓦、滴水）不當碎屑拿掉
    kill = [f for comp in comps if len(comp) <= small and not done(comp) and comp[0].material_index not in solid and not big(comp) and rnd.random() > keep for f in comp]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(c.data); bm.free(); c.data.update()
    tri1 = sum(len(p.vertices) - 2 for p in c.data.polygons)
    vg = c.vertex_groups.new(name='lod_free')
    bm = bmesh.new(); bm.from_mesh(c.data); bm.verts.ensure_lookup_table()
    bnd = {v.index for v in bm.verts if any(e.is_boundary for e in v.link_edges)}
    bm.free()
    me = c.data                                                                  # UV 接縫上的點也不准塌：跨接縫塌掉的三角形會取到貼圖別處的顏色（石面上冒出淺色碎片）
    if me.uv_layers and (r >= .4 if seams is None else seams):         # 只鎖 LOD1：LOD2 鎖了接縫面數降不下來（實測 0.43），LOD2 在遠處用，碎片只剩一兩個像素
        uvd = me.uv_layers.active.data; seen_uv = {}
        skip = {i for i, m in enumerate(me.materials) if m and any(k in m.name for k in ('_Tiles_', '_Roof_', '_Bamboo_', '_Cover_', '_Rice_', '_Cane_'))}   # 瓦：每片自己一塊，接縫都在瓦邊上；全鎖會降不下來（實測 0.67）
        for poly in me.polygons:
            if poly.material_index in skip: continue
            for li in poly.loop_indices:
                lp = me.loops[li]; u = uvd[li].uv; k = (round(u.x, 4), round(u.y, 4))
                s = seen_uv.setdefault(lp.vertex_index, k)
                if s != k: bnd.add(lp.vertex_index)
    if r < .4 and 'lk' in me.attributes: bnd |= {i for i, a in enumerate(me.attributes['lk'].data) if round(a.value) in (1, 4)}      # class_lod 已經減好的木板不再塌
    if 'lk' in me.attributes: bnd |= {i for i, a in enumerate(me.attributes['lk'].data) if round(a.value) == 5}      # 5＝任何一級都不減（竹蓆的底片，減了會凸到篾片外面）
    vg.add([i for i in range(len(c.data.vertices)) if i not in bnd], 1., 'REPLACE')
    ratio = max(.05, min(1., (r * tri0) / max(1, tri1)))
    md = c.modifiers.new('dec', 'DECIMATE'); md.ratio = ratio; md.use_collapse_triangulate = True
    md.vertex_group = 'lod_free'; md.vertex_group_factor = 1.
    sel([c]); bpy.ops.object.modifier_apply(modifier='dec')
    c.vertex_groups.remove(c.vertex_groups['lod_free'])


def lods(o, sid, ratios=((1, .5), (2, .15)), pre=None):
    """pre(物件, 級數)：減面前先做的事（例如竹編照編法拿掉看不到的帶子），面數目標仍以 LOD0 為準。"""
    out = {'LOD0': o}; o.name = f'{sid}_LOD0'
    for k, r in ratios:
        c = o.copy(); c.data = o.data.copy(); c.name = f'{sid}_LOD{k}'; bpy.context.scene.collection.objects.link(c); pre and pre(c, k); _lod_mesh(c, r, tri0=tris(o)); out[f'LOD{k}'] = c
        print('LOD', k, 'target', r, 'got', round(sum(len(p.vertices) - 2 for p in c.data.polygons) / sum(len(p.vertices) - 2 for p in o.data.polygons), 3))
    return out


def box_collider(name, lo, hi):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector(((lo[0] + hi[0]) / 2 + v.co.x * (hi[0] - lo[0]), (lo[1] + hi[1]) / 2 + v.co.y * (hi[1] - lo[1]), (lo[2] + hi[2]) / 2 + v.co.z * (hi[2] - lo[2])))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


def socket(name, loc):
    e = bpy.data.objects.new(name, None); e.location = loc; e.empty_display_size = .2; bpy.context.scene.collection.objects.link(e); return e


def bounds(objs):
    P = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])


def export(d, sid, ver, info, lod_objs, cols, sockets=(), blend_path=None):
    os.makedirs(d, exist_ok=True)
    allo = list(lod_objs.values()) + list(cols) + list(sockets)
    sel(allo)
    fbx = os.path.join(d, f'{sid}_{ver}.fbx'); glb = os.path.join(d, f'{sid}_{ver}.glb')
    bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y',
                             path_mode='RELATIVE', mesh_smooth_type='FACE', add_leaf_bones=False, colors_type='LINEAR')
    sel(list(lod_objs.values())[:1])
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_apply=True)
    lo, hi = bounds([lod_objs['LOD0']])
    info.update(asset=sid, version=ver, author='joshsu54', unit='1 Blender unit = 1 m',
                origin='bottom centre, z = 0 on the ground; front faces -Y (Blender) / -Z (FBX)',
                bounds_m={'min': [round(v, 3) for v in lo], 'max': [round(v, 3) for v in hi], 'size': [round(v, 3) for v in hi - lo]},
                budget_per_lod={k: {'triangles': tris(v), 'materials': len(v.data.materials), 'objects': 1} for k, v in lod_objs.items()},
                collision={'objects': [c.name for c in cols], 'type': 'box colliders (Unity BoxCollider / MeshCollider convex)', 'triangles': sum(tris(c) for c in cols)},
                sockets=[s.name for s in sockets],
                files={'fbx': os.path.basename(fbx), 'glb': os.path.basename(glb), 'blend': os.path.basename(blend_path) if blend_path else None})
    json.dump(info, open(os.path.join(d, 'model_info.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    if blend_path:
        os.makedirs(os.path.dirname(blend_path), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=blend_path, compress=True)
    print('BUILT', sid, info['budget_per_lod'], flush=True)


def sharp_by_angle(o, deg=40):
    """稜角分光：面和面夾角大於 deg 的邊設成銳邊（石頭的削面才看得出稜線，不會像枕頭）。"""
    bm = bmesh.new(); bm.from_mesh(o.data); lim = math.radians(deg)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > lim: e.smooth = False
    bm.to_mesh(o.data); bm.free()


# ============ 整件建置：烘貼圖 → 合併 → LOD → 碰撞 → 匯出 → FBX 回匯檢查 ============
KITDIR = 'a2-road-b'


def uv_from_nearest(strand, target, rr, jitter=.03, per=6, remap=None):
    """細草莖不自己烘：每根草（6 個頂點一組）的 UV 全部指到它根部最近那塊（已烘好的）茅草面上，再沿面隨機偏一點 → 顏色跟著屋面走、根根略有不同。"""
    from mathutils.bvhtree import BVHTree
    from mathutils.geometry import barycentric_transform
    tm = target.data; tm.calc_loop_triangles(); uvl = tm.uv_layers.active.data
    V = [target.matrix_world @ v.co for v in tm.vertices]
    R3 = target.matrix_world.to_3x3()
    tris_ = [t for t in tm.loop_triangles if (R3 @ t.normal).z > .3]          # 只找朝上的屋面：簷口草莖貼著草片底面，找到底面會整根變黑
    bvh = BVHTree.FromPolygons(V, [t.vertices for t in tris_])
    me = strand.data
    if not me.uv_layers: me.uv_layers.new(name='UVMap')
    su = me.uv_layers.active.data
    vl = {}
    for poly in me.polygons:
        for li in poly.loop_indices: vl.setdefault(me.loops[li].vertex_index, []).append(li)
    nv = len(me.vertices)
    for g in range(0, nv, per):
        root = strand.matrix_world @ me.vertices[g].co
        if remap: root = remap(root)                                             # 地上的散草：改指到乾草堆，不然會取到泥巴的顏色
        root = root + Vector((rr.uniform(-jitter, jitter), rr.uniform(-jitter, jitter), 0))
        loc, nrm, idx, dist = bvh.find_nearest(root)
        if idx is None: continue
        t = tris_[idx]
        a, b, c = (V[i] for i in t.vertices)
        ua, ub, uc = (Vector((*uvl[li].uv, 0)) for li in t.loops)
        uv = barycentric_transform(loc, a, b, c, ua, ub, uc)
        for vi in range(g, min(g + per, nv)):
            for li in vl.get(vi, ()): su[li].uv = (uv.x, uv.y)


def run_build(sid, ver, groups, size, info, colliders=(), sockets=(), ratios=((1, .5), (2, .15)), strands=(), lod_pre=None, each_uv=False, post=None, metal=()):
    """groups = [(名字, [物件…]), …]：每組烘成一套 size×size 貼圖（Albedo/Normal/ORM/MaskURP）。
    之後全部合成一個 LOD0（每組一個材質），再做 LOD1/LOD2、碰撞盒、socket，匯出 FBX/GLB/.blend 和 model_info.json。"""
    d = os.path.join(REPO, 'art', 'exports', KITDIR, sid); td = os.path.join(d, 'Textures'); os.makedirs(td, exist_ok=True)
    tex = {}
    merged = []
    gobj = {}
    for g_ in groups:                                                            # 第三項（可省）＝這組自己的貼圖尺寸
        gname, objs = g_[:2]; gs = g_[2] if len(g_) > 2 else size
        base = os.path.join(td, f'{sid}_{gname}')
        part = os.path.join(REPO, 'work', 'parts', f'{sid}_{gname}.blend')         # 分組並行：only=組名 只烘這一組、存成 part；parts 讀回全部 part 再合併（work/ 不進版本庫）
        if arg('only') and arg('only') != gname: continue
        if 'parts' in AV:
            for o in list(objs): bpy.data.objects.remove(o, do_unlink=True)
            with bpy.data.libraries.load(part, link=False) as (_a, b_): b_.objects = [f'{sid}_{gname}']
            gobj[gname] = b_.objects[0]; bpy.context.scene.collection.objects.link(gobj[gname]); bpy.context.view_layer.update()
        else:
            apply_mods(objs); tri_ngons(objs); each_uv and uv_each(objs, .4 if each_uv is True else each_uv); objs = [flatten(objs, f'{sid}_{gname}_src')]; bake_atlas(objs, base, gs, keep_uv=each_uv, metal=gname in metal)      # metal＝有亮鐵的組
            gobj[gname] = join(objs, f'{sid}_{gname}')
        if arg('only'):
            os.makedirs(os.path.dirname(part), exist_ok=True)
            bpy.data.libraries.write(part, {gobj[gname]}, path_remap='ABSOLUTE', fake_user=True)
            print('PART DONE', gname, flush=True); sys.stdout.flush(); os._exit(0)
        merged.append(gobj[gname])
        for suf in ('Albedo', 'Normal', 'ORM', 'MaskURP'):
            tex[f'{sid}_{gname}_{suf}.png'] = [gs, gs]
    rr = random.Random(7)
    for st_ in strands:                                                          # 草莖：取根部茅草的貼圖，併進那一組（第三項＝每根幾個頂點）
        so, gname = st_[:2]
        if len(st_) > 2 and callable(st_[2]): st_[2](so, gobj[gname])                # 自己排貼圖座標的（共用一段樣本的繩子）
        else: apply_mods([so]); uv_from_nearest(so, gobj[gname], rr, per=st_[2] if len(st_) > 2 else 6, remap=st_[3] if len(st_) > 3 else None)
        so.data.materials.clear(); so.data.materials.append(gobj[gname].data.materials[0])
        k = merged.index(gobj[gname]); gobj[gname] = join([gobj[gname], so], f'{sid}_{gname}'); merged[k] = gobj[gname]
    if post: post(gobj)                                                          # 烘好之後、合併之前：例如同一把稻束複製到其他位置，共用同一份貼圖
    lod0 = join(merged, sid) if len(merged) > 1 else merged[0]
    sel([lod0]); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    L = lods(lod0, sid, ratios, lod_pre)
    cols = [box_collider(f'UCX_{sid}_{i:02d}', lo, hi) for i, (lo, hi) in enumerate(colliders)]
    socks = [socket(n, p) for n, p in sockets]
    info.setdefault('textures', {})
    info['textures'].update(files=tex, channels='Albedo sRGB；Normal OpenGL（Unity 選 Normal map）；ORM = R AO、G 粗糙度、B 金屬；MaskURP = R 金屬、G AO、A 光滑度（URP Lit 的 Metallic/Smoothness 用）',
                            folder='Textures/（FBX 用相對路徑）')
    info['objects_and_materials'] = {'objects_per_lod': 1, 'materials_per_lod': len(groups), 'material_names': [m.name for m in lod0.data.materials]}
    blend = os.path.join(REPO, 'art', 'source', KITDIR, 'blend', f'{sid}_{ver}.blend')
    export(d, sid, ver, info, L, cols, socks, blend)
    return d, L, cols


def validate(d, sid, ver, expect, extra=None):
    """FBX 回匯檢查（清空場景後重新匯入）：尺寸、原點、LOD 面數、材質、貼圖檔、相對路徑。結果寫 validation.json。"""
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    fbx = os.path.join(d, f'{sid}_{ver}.fbx')
    bpy.ops.import_scene.fbx(filepath=fbx)
    objs = {o.name: o for o in bpy.context.scene.objects}
    res = {}
    def chk(k, ok, v=None):
        res[k] = {'pass': bool(ok), 'value': v}; print('CHECK', k, 'PASS' if ok else 'FAIL', v, flush=True)
    l0 = objs.get(f'{sid}_LOD0')
    chk('lod0_present', l0 is not None, sorted(objs)[:12])
    if l0:
        lo, hi = bounds([l0]); size = hi - lo
        chk('size_m', all(abs(size[i] - expect['size'][i]) <= expect.get('tol', .12) for i in range(3)), [round(v, 3) for v in size])
        chk('origin_bottom_centre', abs(lo.z) < .05 and abs((lo.x + hi.x) / 2) < expect.get('ctol', .25) and abs((lo.y + hi.y) / 2) < expect.get('ctol', .25),
            {'min_z': round(lo.z, 3), 'centre_xy': [round((lo.x + hi.x) / 2, 3), round((lo.y + hi.y) / 2, 3)]})
        tri = {k: tris(objs[f'{sid}_{k}']) for k in ('LOD0', 'LOD1', 'LOD2') if f'{sid}_{k}' in objs}
        chk('lod_chain', len(tri) == 3 and tri['LOD1'] < tri['LOD0'] * .62 and tri['LOD2'] < tri['LOD0'] * .25, tri)
        mats = [m.name for m in l0.data.materials]
        chk('materials', len(mats) == expect['materials'], mats)
        imgs = sorted({n.image.filepath for m in l0.data.materials if m and m.node_tree for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image})
        chk('textures_found', imgs and all(os.path.exists(bpy.path.abspath(p)) for p in imgs), [os.path.basename(p) for p in imgs])
    raw = open(fbx, 'rb').read()
    import re
    rel = [x.decode('latin1') for x in re.findall(rb'RelativeFilenameS.{4}([^\x00]{1,120}?\.png)', raw)]
    chk('fbx_relative_texture_paths', rel and all(x.startswith('Textures') for x in rel), sorted(set(rel)))
    chk('collision_present', any(n.startswith('UCX_') for n in objs), [n for n in objs if n.startswith('UCX_')])
    if extra: res.update(extra)
    json.dump({'asset': sid, 'version': ver, 'fbx_reimport': res, 'all_pass': all(v['pass'] for v in res.values() if isinstance(v, dict) and 'pass' in v)},
              open(os.path.join(d, 'validation.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    return res


def cull_inside(o, dist_fn, depth=.07, down=False):
    """刪掉藏在牆芯裡的面：dist_fn(中心點) 回傳到最近一個看得到的外表面（牆面、牆頂、門洞）的距離；比 depth 深的面刪掉。
    看不到的面不佔貼圖，看得到的石面解析度才夠。回傳刪掉幾個面。"""
    bm = bmesh.new(); bm.from_mesh(o.data)
    dead = [f for f in bm.faces if dist_fn(o.matrix_world @ f.calc_center_median()) > depth
            or (down and (o.matrix_world.to_3x3() @ f.normal).z < -.45)]   # 朝下的石頭底面：壓在下一層上，看不到
    bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY')
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(o.data); bm.free()
    return len(dead)
