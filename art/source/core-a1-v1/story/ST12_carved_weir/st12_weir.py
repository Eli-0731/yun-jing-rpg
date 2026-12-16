# ST12 刻紋石壩 v001（D2 古林）：乾掉的舊溪床上一道老石壩，上游面刻著歷代修壩人的名字，缺口旁一塊石頭刻著缺月
#   故事：青溪的溪停了；水源在古林裡，這道壩是歷代村民修的，修過的人把名字刻在石頭上（終章：刻在石頭上的名字都成了撐天的力量）
#   座標：原點＝壩底中心；壩沿 X（長 6 m）；−Y＝上游（刻字面，正面），+Y＝下游；Z 往上。舊水位 z=.62（白色水垢線）
#   先跑：python st12_carve.py（產生 ST12_carve.png）
#   blender -b --factory-startup -P st12_weir.py -- [save] [render] [tag=v001] [only=front,names]
import bpy, sys, math, random, bmesh
from mathutils import Vector, noise
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
OUT = 'D:/chengtian/4-素材與快取/a1-scene/story/ST12_carved_weir/'; AV = sys.argv
TAG = next((a[4:] for a in AV if a.startswith('tag=')), 'v001')
ONLY = next((a[5:].split(',') for a in AV if a.startswith('only=')), None)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
R = random.Random(1212); sc = bpy.context.scene
DO_CARVE = 'carve' in AV                               # 12/12 使用者：人名、缺月這些先不用做（要刻再加 carve 參數）
WL = .50                                            # 舊水位（r2：參考圖的白線在下層大石約四成高）
LEN, TH, HT = 6.0, 1.0, 1.1                          # 壩長、厚、高（r2：參考圖約 1.1 m）
GAP = (-.42, .35)                                    # 缺口（x 範圍），上下兩層都斷開、塞碎石
LOW = [(-2.35, 1.45), (-1.05, 1.5), (1.0, 1.5), (2.25, 1.4)]                 # 下層四塊刻名大石（跟 st12_carve.py 一樣）

ROOT = bpy.data.objects.new('ST12_CarvedWeir', None); sc.collection.objects.link(ROOT)

# ---------- 溪床高度（不含裂紋）：上游淤高、下游低、中間一道淺河道、兩側岸坡 ----------
def bedz(x, y):
    up = .20 * (1 - min(1, max(0, (y + .2) / 1.4)))                     # 上游淤泥比較高（被壩擋住）
    ch = -.07 * math.exp(-((x + .05 - .25 * math.sin(y * .9)) / 1.1) ** 2)      # 河道
    bank = 1.15 * (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (abs(x) - 3.15) / 1.9)))
    pud = -.07 * math.exp(-((x - .25) ** 2 + (y - 1.7) ** 2) / .35)       # 下游一小灘水的低處
    return .02 + up + ch + bank + pud + .02 * noise.noise(Vector((x * .8, y * .8, 3.1)))

# ---------- 材質：壩石 ----------
CARVE = bpy.data.images.load(OUT + 'ST12_carve.png'); CARVE.colorspace_settings.name = 'Non-Color'
def weir_stone(name, lo, hi):
    """老灰石＋每塊深淺不同＋水位線（白色水垢）以下褐色水漬、以上乾淨長苔＋上游面刻字"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m)
    tc = N.new('ShaderNodeTexCoord'); tc.object = ROOT; ob = tc.outputs['Object']
    sx = N.new('ShaderNodeSeparateXYZ'); L.new(ob, sx.inputs[0]); X, Y, Z = sx.outputs[0], sx.outputs[1], sx.outputs[2]
    rnd = N.new('ShaderNodeObjectInfo').outputs['Random']
    c = K.ramp(N, L, K.mth(N, L, 'ADD', K.nz(N, L, 2.2, 8, .62, None, ob), K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', rnd, .5), .35)), [(.3, lo), (.72, hi)])
    c = K.mix(N, L, 1, c, K.ramp(N, L, K.nz(N, L, 9, 6, .6, None, ob), [(.35, (.86, .86, .87)), (.65, (1.10, 1.09, 1.07))]), 'MULTIPLY')
    g = K.mth(N, L, 'ADD', 1, K.mth(N, L, 'ADD', K._grains(N, L, ob, 220, -.16, .16), K.mth(N, L, 'ADD', K._grains(N, L, ob, 520, -.14, .14), K._grains(N, L, ob, 90, -.07, .07))))
    cb = N.new('ShaderNodeCombineXYZ')
    for q in range(3): L.new(g, cb.inputs[q])
    c = K.mix(N, L, 1, c, cb.outputs[0], 'MULTIPLY')
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 45; L.new(ob, vo.inputs['Vector'])
    pit = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, vo.outputs['Distance'], .04, .12)), K.mask(N, L, K.nz(N, L, 5, 3, .5, None, ob), .45, .6))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', pit, .8), c, (.035, .033, .03))
    pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']
    c = K.mix(N, L, 1, c, K.ramp(N, L, pt, [(.44, (.5, .48, .45)), (.5, (1, 1, 1)), (.57, (1.25, 1.24, 1.2))]), 'MULTIPLY')
    # 水位：線以下泡過水＝褐黃水漬、乾掉的泥膜；正好在線上一道白色水垢
    zl = K.mth(N, L, 'ADD', Z, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', K.nz(N, L, 3, 4, .6, None, ob), .045), K.mth(N, L, 'MULTIPLY', K.nz(N, L, 25, 4, .6, None, ob), .012)))
    below = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, zl, WL - .03, WL + .005))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', below, .45), c, K.mix(N, L, 1, c, K.ramp(N, L, K.nz(N, L, 12, 5, .6, None, ob), [(.35, (.62, .54, .42)), (.7, (.85, .76, .6))]), 'MULTIPLY'))          # r21：水位線以下是暗褐水漬（原本變亮，看起來像一條淺色帶）
    band = K.mth(N, L, 'MULTIPLY', K.mask(N, L, zl, WL - .045, WL - .015), K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, zl, WL - .008, WL + .02)))
    band = K.mth(N, L, 'MULTIPLY', band, K.mask(N, L, K.mth(N, L, 'ADD', K.nz(N, L, 18, 4, .6, None, ob), K.mth(N, L, 'MULTIPLY', K.nz(N, L, 3, 3, .5, None, ob), .5)), .45, .62))
    _bv = N.new('ShaderNodeCombineXYZ'); L.new(K.mth(N, L, 'MULTIPLY', X, 3.0), _bv.inputs[0]); L.new(K.mth(N, L, 'MULTIPLY', Y, 3.0), _bv.inputs[1]); L.new(K.mth(N, L, 'MULTIPLY', Z, 1.0), _bv.inputs[2])
    brk = K.mask(N, L, K.nz(N, L, 2.5, 5, .65, None, _bv.outputs[0]), .36, .64)                 # r23：線斷成一段一段（一半以上斷掉）
    band = K.mth(N, L, 'MULTIPLY', band, brk)
    _dv = N.new('ShaderNodeCombineXYZ'); L.new(K.mth(N, L, 'MULTIPLY', X, 40.0), _dv.inputs[0]); L.new(K.mth(N, L, 'MULTIPLY', Y, 40.0), _dv.inputs[1]); L.new(K.mth(N, L, 'MULTIPLY', Z, 2.0), _dv.inputs[2])
    drip = K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 1, 3, .5, None, _dv.outputs[0]), .6, .7), K.mth(N, L, 'MULTIPLY', K.mask(N, L, zl, WL - .22, WL - .03), K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, zl, WL - .02, WL))))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', drip, brk), .35), c, (.45, .43, .39))          # 白線往下流的淡水痕
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', band, .65), c, (.5, .48, .44))                 # r3：斷斷續續、灰白，不是一條白漆
    for zz, a in ((WL - .17, .28), (WL - .31, .18)):                                     # 水退時留下的兩道舊線（比較淡）
        b2 = K.mth(N, L, 'MULTIPLY', K.mask(N, L, zl, zz - .02, zz - .008), K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, zl, zz - .002, zz + .008)))
        c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', b2, a), c, (.5, .48, .43))
    # 刻字：只在上游面（root 的 y < −.42）；u＝(x+3)/6、v＝z/.8
    u = K.mth(N, L, 'DIVIDE', K.mth(N, L, 'ADD', X, LEN / 2), LEN); v = K.mth(N, L, 'DIVIDE', Z, HT)
    uv = N.new('ShaderNodeCombineXYZ'); L.new(u, uv.inputs[0]); L.new(v, uv.inputs[1])
    ti = N.new('ShaderNodeTexImage'); ti.image = CARVE; ti.extension = 'CLIP'; L.new(uv.outputs[0], ti.inputs['Vector'])
    front = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, Y, -.30, -.20))
    cv = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', ti.outputs['Color'], front), 1.0 if DO_CARVE else 0.0)
    c = K.mix(N, L, K.mth(N, L, 'MINIMUM', K.mth(N, L, 'MULTIPLY', cv, 1.4), 1), c, (.022, .02, .017))           # 刻槽裡積黑（r4 加深）
    L.new(c, B.inputs['Base Color'])
    L.new(K.mth(N, L, 'ADD', .8, K.mth(N, L, 'MULTIPLY', pit, .12)), B.inputs['Roughness'])
    h = K.mth(N, L, 'SUBTRACT', K.mth(N, L, 'ADD', K.mth(N, L, 'SUBTRACT', K.nz(N, L, 30, 8, .7, None, ob), K.mth(N, L, 'MULTIPLY', pit, .6)), K.mth(N, L, 'MULTIPLY', g, .5)), K.mth(N, L, 'MULTIPLY', cv, 4.0))
    L.new(K.bump(N, L, h, .9, .012), B.inputs['Normal'])
    K.mossify(m, 1.6, .06, .12, ((.03, .042, .011), (.12, .14, .036)))     # r11：頂面長滿苔、往側面爬一點（參考圖）       # r8：苔暗一點、一塊一塊（不是一整片亮綠地毯）                                                           # r3：苔長在頂面和朝上的地方；正面（刻字）大多露出石頭
    return m
WS = weir_stone('ST12_WeirStone', (.075, .068, .058), (.21, .195, .17))

def boxify(o, n=5.0, k=.75):
    # r10：把圓石往「方塊」推（超橢球），保留原本的崩角和細紋——參考圖的壩石是方正、頂平、正面直立
    me = o.data; hs = [d / 2 for d in o.dimensions]
    for v in me.vertices:
        q = [v.co[i] / max(hs[i], 1e-4) for i in range(3)]
        L_ = max(1e-5, (q[0] ** 2 + q[1] ** 2 + q[2] ** 2) ** .5); d = [c / L_ for c in q]
        r = (abs(d[0]) ** n + abs(d[1]) ** n + abs(d[2]) ** n) ** (-1 / n)
        f = r ** k
        v.co = (v.co[0] * f, v.co[1] * f, v.co[2] * f)
    me.update()
# ---------- 壩：下層四塊刻名大石＋兩端小石，上層扁石板，中間缺口塞碎石（r2 照參考圖）----------
LH = .74
for i, (cx, w) in enumerate(LOW):
    o = K.rock(f'ST12_LowStone{i}', (w, TH * R.uniform(.95, 1.05), (LH + .12) * R.uniform(.97, 1.05)), WS, seed=i * 7 + 3, round_=.15, cuts=12, crack=.6, sub=5); boxify(o, 5.0, .8)
    o.location = (cx, R.uniform(-.03, .03), LH / 2 - .04); o.rotation_euler.z = R.uniform(-.04, .04); o.parent = ROOT
for i, (cx, w, h) in enumerate(((-3.1, .55, .6), (3.05, .6, .65), (-.42 - .2, .35, .55), (.35 + .2, .3, .5))):
    o = K.rock(f'ST12_EndStone{i}', (w, TH * .9, h), WS, seed=i * 5 + 50, round_=.5, cuts=8, crack=.4, sub=4)
    o.location = (cx, .05, h / 2 - .06); o.parent = ROOT
for i in range(len(LOW) - 1):                                                          # r7：大石之間塞小楔石，牆面連起來
    xa = (LOW[i][0] + LOW[i][1] / 2 + LOW[i + 1][0] - LOW[i + 1][1] / 2) / 2
    if GAP[0] - .2 < xa < GAP[1] + .2: continue
    for zz_, s_ in ((.12, .34), (.42, .28)):
        o = K.rock(f'ST12_Wedge{i}', (s_ * .9, TH * .85, s_), WS, seed=i * 11 + 200 + int(zz_ * 10), round_=.4, cuts=8, crack=.3, sub=4)
        o.location = (xa, -.04, zz_ + s_ * .1); o.parent = ROOT
x = -3.2; k = 0
while x < 3.2:
    w = R.uniform(.75, 1.1)
    cx = x + w / 2
    if GAP[0] - .1 < cx < GAP[1] + .1: x = GAP[1] + .02; continue
    if cx < GAP[0] and x + w > GAP[0]: w = GAP[0] - x; cx = x + w / 2
    h = R.uniform(.20, .27)                                                             # r10：石板薄一點
    o = K.rock(f'ST12_TopSlab{k}', (w + .03, TH * R.uniform(.88, .96), h + .04), WS, seed=k * 3 + 80, round_=.1, cuts=10, crack=.4, sub=5); boxify(o, 4.0, .7)
    o.location = (cx, R.uniform(-.06, .04), LH - .02 + h / 2 - .05); o.rotation_euler = (R.uniform(-.04, .04), R.uniform(-.05, .05), R.uniform(-.06, .06)); o.parent = ROOT
    x += w; k += 1
ri = 0                                                                                 # 缺口：碎石一層一層塞滿（r3：不是一串懸空的球）
zz = 0.0
gc = (GAP[0] + GAP[1]) / 2; gw = (GAP[1] - GAP[0]) / 2
while zz < .82:
    xx = GAP[0] + .02; hrow = 0
    while xx < GAP[1] - .02:
        s_ = R.uniform(.13, .22); hrow = max(hrow, s_ * .75)
        if zz > .55 + .14 * (abs(xx + s_ * .6 - gc) / gw) ** 1.5 or xx + s_ * 1.2 > GAP[1] + .02:       # r25：碎石不跨出缺口、不高過大石                     # r7：V 形缺口——中間低（水從這裡過）、兩邊高
            xx += s_ * 1.05; continue
        for yy in (-.28, 0, .28):
            o = K.rock(f'ST12_Rubble{ri}', (s_ * R.uniform(1.1, 1.6), s_ * 1.1, s_ * R.uniform(.55, .85)), WS, seed=ri + 120, round_=.08, cuts=11, crack=.3, sub=3)          # r18：碎石改成有稜角的塊石（不是一堆馬鈴薯）
            o.location = (xx + s_ * .6, yy + .08 + R.uniform(-.04, .04), zz + s_ * .38); o.rotation_euler = (R.uniform(-.15, .15), R.uniform(-.15, .15), R.uniform(-.4, .4)); o.parent = ROOT; ri += 1
        xx += s_ * 1.05
    zz += hrow * .95

# ---------- 溪床：龜裂翹起的泥皮 ----------
MUD = bpy.data.materials.new('ST12_DryMud'); N, L, B = K.nodes(MUD); ob = N.new('ShaderNodeTexCoord').outputs['Object']
bk = N.new('ShaderNodeAttribute'); bk.attribute_name = 'bk'                          # 1＝岸坡（林地土、苔）
vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 9; vo.inputs['Randomness'].default_value = 1.0
_wn = N.new('ShaderNodeTexNoise'); _wn.inputs['Scale'].default_value = 1.5; L.new(ob, _wn.inputs['Vector']); L.new(K.mix(N, L, .55, ob, _wn.outputs['Color']), vo.inputs['Vector'])        # 裂縫歪歪的
vo2 = N.new('ShaderNodeTexVoronoi'); vo2.feature = 'DISTANCE_TO_EDGE'; vo2.inputs['Scale'].default_value = 9; L.new(K.mix(N, L, .5, ob, _wn.outputs['Color']), vo2.inputs['Vector'])
flat = K.mth(N, L, 'SUBTRACT', 1, bk.outputs['Fac'])
crk = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MAXIMUM', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'SUBTRACT', vo.outputs['Distance'], K.mth(N, L, 'MULTIPLY', K.nz(N, L, 6, 3, .5, None, ob), .035)), -.02, .025)), K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, vo2.outputs['Distance'], .0, .02)), .6)), flat)
curl = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, vo.outputs['Distance'], .02, .16)), flat)         # 泥皮邊緣翹起
c = K.ramp(N, L, K.nz(N, L, 2.5, 6, .6, None, ob), [(.3, (.075, .052, .032)), (.7, (.15, .105, .062))])               # 乾泥：暖褐（r27 再暖一點，跟 D2 泥路接得上）
c = K.mix(N, L, 1, c, K._grains(N, L, ob, 300, .85, 1.1), 'MULTIPLY')
c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', curl, .3), c, (.25, .19, .13))
_lf = K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 14, 3, .5, None, ob), .62, .66), K.mask(N, L, K.nz(N, L, 1.5, 3, .5, None, ob), .4, .6))
c = K.mix(N, L, _lf, c, K.ramp(N, L, K.nz(N, L, 40, 3, .5, None, ob), [(.3, (.10, .05, .02)), (.7, (.25, .13, .05))]))      # 落葉                                           # 翹起的邊曬得比較淺
_ck = N.new('ShaderNodeAttribute'); _ck.attribute_name = 'ck'
c = K.mix(N, L, _ck.outputs['Fac'], c, (.03, .024, .017))
c = K.mix(N, L, bk.outputs['Fac'], c, K.ramp(N, L, K.nz(N, L, 6, 6, .65, None, ob), [(.3, (.035, .03, .018)), (.7, (.10, .085, .05))]))
c = K.mix(N, L, 1, c, (.62, .48, .34), 'MULTIPLY')                                           # r28：放進 D2 後泥皮偏灰白，整體壓暗壓暖，接上 D2 泥路
L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .93
L.new(K.bump(N, L, K.mth(N, L, 'SUBTRACT', K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', K.nz(N, L, 60, 5, .6, None, ob), .3), K.mth(N, L, 'MULTIPLY', curl, .8)), K.mth(N, L, 'MULTIPLY', crk, 0)), .5, .01), B.inputs['Normal'])
K.mossify(MUD, .3, .0, .0)
# r4：溪床本身＝裂縫底下的深色濕土；上面鋪一片片真的泥皮（中間留縫、邊緣翹起）
SOIL = bpy.data.materials.new('ST12_CrackSoil'); N, L, B = K.nodes(SOIL); _o = N.new('ShaderNodeTexCoord').outputs['Object']
bk2 = N.new('ShaderNodeAttribute'); bk2.attribute_name = 'bk'
L.new(K.mix(N, L, bk2.outputs['Fac'], K.ramp(N, L, K.nz(N, L, 8, 5, .6, None, _o), [(.3, (.025, .02, .014)), (.7, (.07, .055, .038))]), K.ramp(N, L, K.nz(N, L, 6, 6, .65, None, _o), [(.3, (.035, .03, .018)), (.7, (.10, .085, .05))])), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .9
K.mossify(SOIL, .25, .0, .0)
X0, X1, Y0, Y1, ST = -5.2, 5.2, -4.2, 4.2, .05
nx, ny = int((X1 - X0) / ST), int((Y1 - Y0) / ST)
bm = bmesh.new(); vv = []; bka = []
for j in range(ny + 1):
    for i in range(nx + 1):
        x, y = X0 + i * ST, Y0 + j * ST
        vv.append(bm.verts.new((x, y, bedz(x, y)))); bka.append(min(1, max(0, (abs(x) - 2.9) / .6)))
for j in range(ny):
    for i in range(nx):
        a = j * (nx + 1) + i
        bm.faces.new((vv[a], vv[a + 1], vv[a + nx + 2], vv[a + nx + 1]))
bed = K.mesh_obj(bm, 'ST12_DryBed', SOIL, smooth=True); bed.parent = ROOT
at = bed.data.attributes.new('bk', 'FLOAT', 'POINT'); at.data.foreach_set('value', bka)
PS_ = .012; PX0, PX1, PY0, PY1 = -3.6, 3.6, -3.9, 3.9                              # r5：細網格直接壓出裂縫（r4 一片片的泥皮邊緣是鋸齒）
pnx, pny = int((PX1 - PX0) / PS_), int((PY1 - PY0) / PS_)
bm = bmesh.new(); pv = []; cka = []; eda = []
for j in range(pny + 1):
    for i in range(pnx + 1):
        x, y = PX0 + i * PS_, PY0 + j * PS_
        w1 = Vector((x * 4.6 + .45 * noise.noise(Vector((x * 1.4, y * 1.4, 7))), y * 4.6 + .45 * noise.noise(Vector((x * 1.4, y * 1.4, 9))), .5))
        d, _ = noise.voronoi(w1); e = (d[1] - d[0]) / 4.6                                     # r17：泥皮小一點（參考圖一片 15–25 cm）
        d2, _ = noise.voronoi(w1 * 2.6); e2 = (d2[1] - d2[0]) / 12.0
        wd = .018 + .008 * noise.noise(Vector((x * 3, y * 3, 2)))                     # r6：縫寬 2–3 cm（太細會出現鋸齒）
        cr = 1 - min(1, max(0, (e - wd * .25) / (wd * 1.5))); cr = cr * cr * (3 - 2 * cr)      # r14：縫壁放緩（跨 3–4 格），鋸齒消失
        cr2 = (1 - min(1, e2 / .009)) * .45
        lift = .013 * max(0, 1 - (e - wd) / .05) ** 2 * (1 - cr)
        _q = max(abs(x) / 2.95, abs(y) / 3.85) + .06 * noise.noise(Vector((x * 1.3, y * 1.3, 5)))
        edge = min(1, max(0, (_q - .86) / .12))                                           # r26：泥皮四邊不規則、往下沉進地裡（放進 D2 地形時不會翹出來）
        z = bedz(x, y) + .02 + (lift - .024 * cr - .005 * cr2) * (1 - edge) - .10 * edge
        pv.append(bm.verts.new((x, y, z))); cka.append(max(cr, cr2 * .6) * (1 - edge)); eda.append(edge)
for j in range(pny):
    for i in range(pnx):
        a_ = j * (pnx + 1) + i
        yy = PY0 + (j + .5) * PS_
        if abs(yy) < TH / 2 - .1: continue
        if min(eda[a_], eda[a_ + 1], eda[a_ + pnx + 1], eda[a_ + pnx + 2]) > .98: continue        # r27：沉到底的外圈不要（放進 D2 會露出一條條）
        bm.faces.new((pv[a_], pv[a_ + 1], pv[a_ + pnx + 2], pv[a_ + pnx + 1]))
plates = K.mesh_obj(bm, 'ST12_MudPlates', MUD, smooth=True); plates.parent = ROOT
at = plates.data.attributes.new('ck', 'FLOAT', 'POINT'); at.data.foreach_set('value', cka)

# ---------- 半露的卵石（泡過水：灰白泥膜） ----------
PB = K.stone('ST12_Pebble', ((.05, .045, .036), (.12, .105, .085), (.21, .185, .15)), .02, .25, .3, 130)          # r20：暖灰褐、少白點
N, L = PB.node_tree.nodes, PB.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
src = B.inputs['Base Color'].links[0].from_socket
L.new(K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 6, 4, .6), .45, .65), .6), src, (.26, .2, .13)), B.inputs['Base Color'])   # 乾掉的泥膜
for i in range(340):
    x, y = R.uniform(-3.1, 3.1), R.uniform(-3.8, 3.8)
    if abs(y) < TH / 2 + .1: continue
    s = R.choice((R.uniform(.04, .1), R.uniform(.05, .12), R.uniform(.08, .18), R.uniform(.12, .26), R.uniform(.2, .34)))
    p = K.rock(f'ST12_Pebble{i}', (s * R.uniform(1.1, 1.5), s, s * R.uniform(.5, .75)), PB, seed=i + 100, round_=.9, cuts=4, crack=.1, sub=3)
    p.location = (x, y, bedz(x, y) + .015 - s * .06);                                      # r20：埋深一點 p.rotation_euler.z = R.uniform(0, 6.28); p.parent = ROOT
# 壩腳下游一排沖下來的大塊
for i, (x, y, s) in enumerate(((-1.6, -1.05, .45), (.9, -1.0, .38), (2.2, -1.15, .5), (-.1, -1.25, .3))):
    p = K.rock(f'ST12_FootStone{i}', (s * 1.3, s, s * .7), WS, seed=i + 60, round_=.6, cuts=7, crack=.5, sub=4)
    p.location = (x, y, bedz(x, y) + s * .15); p.rotation_euler.z = R.uniform(0, 3); p.parent = ROOT

# ---------- 乾死的水草：黏在泥上、石頭腳的扁帶 ----------
WD = bpy.data.materials.new('ST12_DeadWeed'); N, L, B = K.nodes(WD)
L.new(K.ramp(N, L, K.nz(N, L, 20, 4, .6), [(.3, (.09, .075, .045)), (.7, (.22, .19, .12))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .85; WD.use_backface_culling = False
bm = bmesh.new()
for i in range(70):
    x, y = R.uniform(-2.8, 2.8), R.uniform(-3.2, 3.2)
    if abs(y) < TH / 2 + .05: y += math.copysign(.7, y)
    a = R.uniform(0, 6.28); ln = R.uniform(.25, .7); w = R.uniform(.008, .02); n = 8; prev = None
    for k in range(n + 1):
        t = k / n; a += R.uniform(-.25, .25)
        px, py = x + math.cos(a) * ln * t, y + math.sin(a) * ln * t; z = bedz(px, py) + .006
        nx_, ny_ = -math.sin(a) * w * (1 - t * .7), math.cos(a) * w * (1 - t * .7)
        v1 = bm.verts.new((px + nx_, py + ny_, z)); v2 = bm.verts.new((px - nx_, py - ny_, z))
        if prev: bm.faces.new((prev[0], prev[1], v2, v1))
        prev = (v1, v2)
wd = K.mesh_obj(bm, 'ST12_DeadWeed', WD, smooth=False); wd.parent = ROOT

# ---------- r12：乾草叢——牆腳一叢一叢、石板頂垂下來（參考圖最明顯的東西之一）----------
GR = bpy.data.materials.new('ST12_DryGrass'); N, L, B = K.nodes(GR); GR.use_backface_culling = False
_gv = N.new('ShaderNodeAttribute'); _gv.attribute_name = 'gv'
L.new(K.ramp(N, L, _gv.outputs['Fac'], [(0, (.10, .085, .05)), (.45, (.30, .25, .14)), (.8, (.42, .36, .22)), (1, (.16, .17, .07))]), B.inputs['Base Color'])
B.inputs['Roughness'].default_value = .75
try:
    B.inputs['Subsurface Weight'].default_value = .15
except KeyError: pass
bm = bmesh.new(); gva = []
def blade(x0, y0, z0, ln, w, yaw, tilt, droop, gv):
    prev = None; n = 6
    for k in range(n + 1):
        t = k / n
        el = tilt - droop * t * t                                          # 往上長、越尾越垂
        r = ln * t
        px = x0 + math.cos(yaw) * math.sin(el) * r * .0 + math.cos(yaw) * r * math.cos(el) * .9
        py = y0 + math.sin(yaw) * r * math.cos(el) * .9
        pz = z0 + r * math.sin(el)
        ww = w * (1 - t * .85)
        nx_, ny_ = -math.sin(yaw) * ww, math.cos(yaw) * ww
        v1 = bm.verts.new((px + nx_, py + ny_, pz)); v2 = bm.verts.new((px - nx_, py - ny_, pz)); gva.extend((gv, gv))
        if prev: bm.faces.new((prev[0], prev[1], v2, v1))
        prev = (v1, v2)
def tuft(x, y, z, face, nb, ln0, hang=False):
    base_g = R.random()
    for _ in range(nb):
        gv = min(1, max(0, base_g * .5 + R.uniform(0, .6) + (.35 if R.random() < .08 else 0)))
        yaw = face + R.gauss(0, .9)
        if hang:
            blade(x + R.uniform(-.06, .06), y + R.uniform(-.03, .03), z, ln0 * R.uniform(.6, 1.2), R.uniform(.004, .007), yaw, R.uniform(-.15, .2), R.uniform(1.1, 1.7), gv)
        else:
            blade(x + R.uniform(-.07, .07), y + R.uniform(-.05, .05), z, ln0 * R.uniform(.5, 1.15), R.uniform(.004, .008), yaw, R.uniform(1.0, 1.5), R.uniform(.3, 1.3), gv)
for side in (-1, 1):
    x = -3.1
    while x < 3.1:
        x += R.uniform(.12, .45)
        if GAP[0] + .1 < x < GAP[1] - .1 and R.random() < .6: continue
        yy = side * (TH / 2 + R.uniform(-.02, .08))
        tuft(x, yy, bedz(x, yy), -math.pi / 2 if side < 0 else math.pi / 2, R.randint(35, 70), R.uniform(.22, .48))
for _ in range(0):                                                              # r14：垂草拿掉（像水母浮在空中）
    x = R.uniform(-2.9, 2.9)
    if GAP[0] - .05 < x < GAP[1] + .05: continue
    side = R.choice((-1, 1))
    tuft(x, side * (TH / 2 + .0), LH + .19, -math.pi / 2 if side < 0 else math.pi / 2, R.randint(14, 26), R.uniform(.22, .4), hang=True)
gr = K.mesh_obj(bm, 'ST12_DryGrass', GR, smooth=True); gr.parent = ROOT
at = gr.data.attributes.new('gv', 'FLOAT', 'POINT'); at.data.foreach_set('value', gva)

# ---------- r15：落葉——真的葉片（捲邊、半翹），牆腳和岸邊多、河道中間少 ----------
LF = bpy.data.materials.new('ST12_Leaf'); N, L, B = K.nodes(LF); LF.use_backface_culling = False
_lv = N.new('ShaderNodeAttribute'); _lv.attribute_name = 'lv'
_c = K.ramp(N, L, _lv.outputs['Fac'], [(0, (.025, .017, .01)), (.4, (.06, .038, .02)), (.75, (.12, .07, .032)), (.92, (.19, .11, .045)), (1, (.10, .09, .045))])
L.new(K.mix(N, L, K.mask(N, L, K.nz(N, L, 60, 4, .6), .55, .7), _c, (.05, .035, .02)), B.inputs['Base Color'])
B.inputs['Roughness'].default_value = .7
bm = bmesh.new(); lva = []
def leaf(x, y, z, ln, yaw, curl, lv, pitch):
    nu, nv = 6, 4; grid = []
    for i in range(nu + 1):
        u = i / nu; row = []
        hw = ln * .3 * math.sin(math.pi * min(1, u * 1.02)) ** .6
        for j in range(nv + 1):
            v = j / nv * 2 - 1
            lx, ly = (u - .5) * ln, v * hw
            lz = curl * (v * v) * hw + .25 * curl * ln * (u - .5) ** 2 + pitch * (u - .5) * ln
            cx, sy = math.cos(yaw), math.sin(yaw)
            row.append(bm.verts.new((x + lx * cx - ly * sy, y + lx * sy + ly * cx, z + lz))); lva.append(lv)
        grid.append(row)
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
cnt = 0
while cnt < 4200:
    x, y = R.uniform(-3.4, 3.4), R.uniform(-3.8, 3.8)
    if abs(y) < TH / 2 - .02: continue
    near = max(math.exp(-((abs(y) - TH / 2) / .5) ** 2), min(1, max(0, (abs(x) - 2.4) / .8)))
    if R.random() > .18 + .82 * near: continue
    lv = R.random() ** .8
    leaf(x, y, bedz(x, y) + .026 + R.uniform(0, .006), R.uniform(.04, .085), R.uniform(0, 6.28), R.uniform(.03, .45), lv, R.uniform(-.05, .12))
    cnt += 1
lfo = K.mesh_obj(bm, 'ST12_LeafLitter', LF, smooth=True); lfo.parent = ROOT
at = lfo.data.attributes.new('lv', 'FLOAT', 'POINT'); at.data.foreach_set('value', lva)

# Unity 標記：互動點（看刻字、找缺月）、玩家以後刻名字的空白處
for nm, loc in () if not DO_CARVE else (('ST12_Interact_Names', (1.6, -TH / 2 - .3, .5)), ('ST12_Interact_Crescent', (.55, -TH / 2 - .25, .4)), ('ST12_CarveSlot_Player', (-.05, -TH / 2 - .02, .6))):
    e = bpy.data.objects.new(nm, None); e.location = loc; e.empty_display_size = .15; sc.collection.objects.link(e); e.parent = ROOT

# ---------- 只給渲染看：一小灘水 ----------
WA = bpy.data.materials.new('REF_Water'); N, L, B = K.nodes(WA)
B.inputs['Base Color'].default_value = (.35, .38, .3, 1); B.inputs['Roughness'].default_value = .03; B.inputs['Transmission Weight'].default_value = .9; B.inputs['IOR'].default_value = 1.33
bb = bmesh.new(); bmesh.ops.create_circle(bb, cap_ends=True, segments=24, radius=.55); w = K.mesh_obj(bb, 'REF_Puddle', WA); w.location = (.25, 1.7, bedz(.25, 1.7) + .035); w.scale = (1.3, .8, 1)

dg = bpy.context.evaluated_depsgraph_get()
print('TRIS', sum(sum(len(f.vertices) - 2 for f in ob.evaluated_get(dg).data.polygons) for ob in bpy.data.objects if ob.type == 'MESH' and ob.name.startswith('ST12')))
if 'save' in AV: bpy.ops.wm.save_as_mainfile(filepath=OUT + f'ST12_CarvedWeir_{TAG}.blend', compress=True)
if 'render' in AV:
    sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.55, .62, .55, 1); bg.inputs[1].default_value = 1.1
    bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 2.2; s.data.color = (1, .95, .86); s.data.angle = .25; s.rotation_euler = (math.radians(50), 0, math.radians(160))
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 128; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for x in p.devices: x.use = True
    sc.cycles.device = 'GPU'; bpy.ops.object.camera_add(); c = bpy.context.object; sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = 1500, 1000
    for nm, loc, tg, ln in (('front', (-.6, -6.0, 1.7), (0, 0, .5), 30), ('names', (1.1, -2.4, .9), (.9, 0, .5), 34),
                            ('q', (4.6, 4.2, 2.1), (0, 0, .3), 28), ('wide', (-5.5, -7.5, 3.8), (0, .3, .2), 26)):
        if ONLY and nm not in ONLY: continue
        c.location = loc; c.data.lens = ln; c.rotation_euler = (Vector(tg) - c.location).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = OUT + f'ST12_{TAG}_{nm}.png'; bpy.ops.render.render(write_still=True)
print('ST12 DONE')
