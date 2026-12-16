# 12/15 Z3 石堰＋木水閘（QS03a/QS03b，核心組接手）：照 refs/QS03（K4、K5）
#   blender -b --factory-startup -P zn03_weir.py -- <tag> [save] [norender] [gate=half]
#   → zones/ZN03_Weir_<tag>.blend（save）＋ zones/zn03_<tag>_A/B.png
#   本地座標：x 沿堰（西 −、東 +），+y 上游，z ＝村子的世界高度（上游水面 −0.85、下游 −1.35）
#   村子裡放在 (−37.5, −62, 0)，轉 −20°（跟原本的 V_Weir 一樣）
import bpy, bmesh, math, random, sys
from mathutils import Vector, Matrix, noise
TX = 'D:/chengtian/tooling/textures/'; ZD = 'D:/chengtian/4-素材與快取/a1-scene/zones/'
AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TAG = AV[0] if AV else 'v001'
HALF = 'gate=half' in AV
BROKEN = 'broken' in AV          # QR04 崩掉的版本：中間缺口、西端塌，石頭滾到下游，崩口新斷面較淺
GAP0, GAP1 = -3.5, -1.6          # 中間缺口
WEND = -6.9                       # 西端從這裡往岸邊塌
R = random.Random(1215 if not BROKEN else 1304)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
WU, WD = -.85, -1.35            # 上游、下游水面
CREST = -.90                    # 堰頂（水漫過 5 cm）
X0, X1 = -7.9, 4.0              # 堰身西端、東端（東端接石墩）
SP0, SP1 = -6.2, 1.8            # 水漫過的中段


def link(o):
    sc.collection.objects.link(o); return o


def nodes(m):
    m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); return nt, b


def img(nt, path, cs, vec):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True); t.image.colorspace_settings.name = cs
    t.projection = 'BOX'; t.projection_blend = .3; nt.links.new(vec, t.inputs['Vector']); return t


def mixc(nt, a, b_, mode='MULTIPLY', fac=1.0):
    m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = mode
    if isinstance(fac, float): m.inputs['Factor'].default_value = fac
    else: nt.links.new(fac, m.inputs['Factor'])
    ci = [i for i in m.inputs if i.type == 'RGBA']
    for k, v in enumerate((a, b_)):
        if isinstance(v, tuple): ci[k].default_value = (*v, 1)
        else: nt.links.new(v, ci[k])
    return next(o for o in m.outputs if o.type == 'RGBA')


def zband(nt, zv, z0, z1, a=1.0, b_=0.0):
    r = nt.nodes.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = z0; r.inputs['From Max'].default_value = z1
    r.inputs['To Min'].default_value = a; r.inputs['To Max'].default_value = b_; r.clamp = True; nt.links.new(zv, r.inputs['Value']); return r.outputs['Result']


# ---------------- 材質 ----------------
def mat_stone():
    """堰石：Granite002B 掃描花崗岩（跟 QS01、曬穀場邊石同一套）；水線以下濕黑，水線一圈青苔，頂面被水磨得較平滑"""
    m = bpy.data.materials.new('ZN03_WeirStone'); nt, b = nodes(m)
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / 1.1,) * 3
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); v = mp.outputs['Vector']; P = TX + 'Granite002B/Granite002B_2K-JPG_'
    c = img(nt, P + 'Color.jpg', 'sRGB', v); nm_ = img(nt, P + 'NormalGL.jpg', 'Non-Color', v)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs['Vector']); Z = sep.outputs['Z']
    # 苔：水線附近（−1.4 到 −0.7）長，用雜訊切成一塊塊；朝上的面多一點
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.2; nz.inputs['Detail'].default_value = 6; nz.inputs['Roughness'].default_value = .65
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    nzr = nt.nodes.new('ShaderNodeMapRange'); nzr.inputs['From Min'].default_value = .52; nzr.inputs['From Max'].default_value = .64; nt.links.new(nz.outputs['Fac'], nzr.inputs['Value'])
    band = nt.nodes.new('ShaderNodeMath'); band.operation = 'MINIMUM'
    nt.links.new(zband(nt, Z, -1.5, -1.25, 0, 1), band.inputs[0]); nt.links.new(zband(nt, Z, -.75, -.45, 1, 0), band.inputs[1])
    mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.use_clamp = True; nt.links.new(band.outputs[0], mm.inputs[0]); nt.links.new(nzr.outputs['Result'], mm.inputs[1])
    wet = zband(nt, Z, -1.0, -.82, 1, 0)       # 水線以下濕
    col = mixc(nt, c.outputs['Color'], (.40, .37, .32))
    col = mixc(nt, col, (.42, .40, .36), 'MULTIPLY', wet)                    # 濕了變暗
    mc = nt.nodes.new('ShaderNodeValToRGB'); mc.color_ramp.elements[0].color = (.05, .075, .02, 1); mc.color_ramp.elements[1].color = (.16, .2, .05, 1)
    nt.links.new(nz.outputs['Fac'], mc.inputs['Fac'])
    col = mixc(nt, col, mc.outputs['Color'], 'MIX', mm.outputs[0])
    fa = nt.nodes.new('ShaderNodeAttribute'); fa.attribute_name = 'fresh'          # 崩口新斷面：沒長苔、沒水垢，顏色淺
    fn = nt.nodes.new('ShaderNodeTexNoise'); fn.inputs['Scale'].default_value = 2.4; fn.inputs['Detail'].default_value = 4
    nt.links.new(tc.outputs['Object'], fn.inputs['Vector'])
    fr = nt.nodes.new('ShaderNodeMapRange'); fr.inputs['From Min'].default_value = .45; fr.inputs['From Max'].default_value = .58; nt.links.new(fn.outputs['Fac'], fr.inputs['Value'])
    fm = nt.nodes.new('ShaderNodeMath'); fm.operation = 'MULTIPLY'; fm.use_clamp = True; nt.links.new(fa.outputs['Fac'], fm.inputs[0]); nt.links.new(fr.outputs['Result'], fm.inputs[1])
    light = mixc(nt, c.outputs['Color'], (1.22, 1.17, 1.08))
    col = mixc(nt, col, light, 'MIX', fm.outputs[0])
    nt.links.new(col, b.inputs['Base Color'])
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = .85; rr.inputs['To Max'].default_value = .55; nt.links.new(wet, rr.inputs['Value'])
    nt.links.new(rr.outputs['Result'], b.inputs['Roughness'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.1
    nt.links.new(nm_.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


def mat_wood():
    """閘木：舊杉木，上半乾的灰褐，下半泡水發黑；木紋用拉長的雜訊"""
    m = bpy.data.materials.new('ZN03_GateWood'); nt, b = nodes(m)
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2.5, 2.5, 40)
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3; nz.inputs['Detail'].default_value = 8; nz.inputs['Distortion'].default_value = .4
    nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (.06, .045, .03, 1); cr.color_ramp.elements[1].color = (.2, .15, .095, 1)
    nt.links.new(nz.outputs['Fac'], cr.inputs['Fac'])
    ob = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(ob.outputs['Object'], sp.inputs[0])
    # 物件座標 z 不是世界高度：用 Attribute 'wz'（建模時寫入的世界高度）
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'wz'
    wet = zband(nt, at.outputs['Fac'], -1.0, -.7, 1, 0)
    col = mixc(nt, cr.outputs['Color'], (.35, .33, .28), 'MULTIPLY', wet)
    nt.links.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .78
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def mat_water():
    m = bpy.data.materials.new('ZN03_Spill'); nt, b = nodes(m)
    b.inputs['Base Color'].default_value = (.75, .85, .82, 1); b.inputs['Roughness'].default_value = .04; b.inputs['IOR'].default_value = 1.33
    b.inputs['Transmission Weight'].default_value = 1.0
    # 白沫條紋：沿水流方向拉長的雜訊
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (9, 1.2, 1.2)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 4; nz.inputs['Detail'].default_value = 5; nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'foam'
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .3; mr.inputs['From Max'].default_value = .5; nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.use_clamp = True; nt.links.new(mr.outputs['Result'], mul.inputs[0]); nt.links.new(at.outputs['Fac'], mul.inputs[1])
    fo = nt.nodes.new('ShaderNodeBsdfPrincipled'); fo.inputs['Base Color'].default_value = (.85, .88, .86, 1); fo.inputs['Roughness'].default_value = .5
    mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(mul.outputs[0], mx.inputs[0]); nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(fo.outputs[0], mx.inputs[2])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .4; nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    return m


M_ST = mat_stone(); M_WD = mat_wood(); M_WT = mat_water()


# ---------------- 石塊：細分方塊＋雜訊（邊角崩缺、面微凸），頂面磨平 ----------------
bmS = bmesh.new()


def block(c, size, rz=0.0, tilt=(0, 0), worn=.6, seed=0):
    """c：底面中心以外的「中心」；size：長寬高"""
    M = Matrix.Translation(c) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(tilt[0], 4, 'X') @ Matrix.Rotation(tilt[1], 4, 'Y')
    sx, sy, sz = size; nx, ny, nz_ = max(3, int(sx / .12)), max(3, int(sy / .12)), max(3, int(sz / .12))
    ret = bmesh.ops.create_cube(bmS, size=1); vv = ret['verts']
    bmesh.ops.subdivide_edges(bmS, edges=[e for e in bmS.edges if e.verts[0] in vv and e.verts[1] in vv], cuts=4, use_grid_fill=True)
    vv = [v for v in bmS.verts if v.tag is False and v.index == -1 or True][-0:]   # 全部（下面用 seen 過濾）
    return M, size, seed


STONES = []
FRESH = []
def add_block(c, size, rz=0.0, tilt=(0, 0), seed=0, top_flat=.7, rnd=.22, fresh=0.0):
    c = Vector(c)
    if BROKEN and fresh == 0.0:                                   # 壞掉版：缺口和西端的石頭拿走、旁邊的歪掉
        if GAP0 < c.x < GAP1 and c.y > -1.4: TUMBLE.append((c, size, seed)); return
        if c.x < WEND and c.y > -1.4 and c.z > -1.9: TUMBLE.append((c, size, seed)); return
        dg = min(abs(c.x - GAP0), abs(c.x - GAP1), abs(c.x - WEND))
        if dg < 1.3 and c.y > -1.4:
            k = 1 - dg / 1.3; side = 1 if (c.x > GAP1 or (c.x > GAP0 and c.x > WEND)) else -1
            c = c + Vector((0, -.12 * k, -.16 * k)); tilt = (tilt[0] - .18 * k, tilt[1] + side * .22 * k); rz += R.uniform(-.12, .12) * k; fresh = .7 * k
    STONES.append((c, size, rz, tilt, seed, top_flat, rnd)); FRESH.append(fresh)
TUMBLE = []


def build_stones():
    for (c, size, rz, tilt, seed, top_flat, rnd) in STONES:
        M = Matrix.Translation(c) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(tilt[0], 4, 'X') @ Matrix.Rotation(tilt[1], 4, 'Y')
        tmp = bmesh.new(); bmesh.ops.create_cube(tmp, size=1)
        bmesh.ops.subdivide_edges(tmp, edges=tmp.edges[:], cuts=5, use_grid_fill=True)
        sx, sy, sz = size; o = Vector((seed * 3.1, seed * 1.7, seed * .9))
        for v in tmp.verts:
            p = v.co.copy()                               # −.5..+.5
            # 圓角：越靠角越往內收
            q = Vector((abs(p.x) * 2, abs(p.y) * 2, abs(p.z) * 2))
            corner = max(0, q.x - .7) * max(0, q.y - .7) + max(0, q.x - .7) * max(0, q.z - .7) + max(0, q.y - .7) * max(0, q.z - .7)
            p = Vector((p.x * sx, p.y * sy, p.z * sz))
            n_ = noise.noise(p * 2.2 + o) * .035 + noise.noise(p * 7 + o) * .014
            if v.co.z > .45: n_ *= (1 - top_flat)        # 頂面被水磨平
            d = v.co.normalized() if v.co.length > 0 else Vector((0, 0, 1))
            p += d * (n_ * .7 - corner * rnd * min(sx, sy, sz))
            v.co = M @ p
        tmp2 = tmp; me = bpy.data.meshes.new('t'); tmp2.to_mesh(me); tmp2.free()
        bmS.from_mesh(me); bpy.data.meshes.remove(me)


# 第一層：堰頂大石（長 0.7–1.25、厚 0.85），頂面＝CREST，中間略低
x = X0
while x < X1 - .2:
    ln = min(R.uniform(.7, 1.25), X1 - x); cx = x + ln / 2
    lowk = max(0, min(1, (cx - (SP0 - .6)) / .6, ((SP1 + .6) - cx) / .6))
    top = -.76 + R.uniform(-.025, .025) - (.76 + CREST) * lowk
    h = top - (-2.1)
    add_block((cx, .02 + R.uniform(-.04, .04), top - h / 2), (ln - .03, .88 + R.uniform(-.05, .05), h), R.uniform(-.03, .03), (R.uniform(-.02, .02), R.uniform(-.02, .02)), R.randint(0, 999), .75)
    x += ln
# 第二層：下游一階，石頭一塊塊凸出（前後錯開），頂面 −1.15
x = X0 + R.uniform(0, .3)
while x < X1 - .3:
    ln = R.uniform(.55, 1.0); cx = x + ln / 2; top = -1.15 + R.uniform(-.05, .04)
    dy = R.uniform(-.12, .12); h = top + 2.0
    add_block((cx, -.88 + dy, top - h / 2), (ln - .05, .78 + R.uniform(-.06, .1), h), R.uniform(-.08, .08), (R.uniform(-.04, .04), R.uniform(-.05, .05)), R.randint(0, 999), .5)
    x += ln + R.uniform(.0, .06)
# 第三層：護坦的圓石，半泡在下游水裡
for _ in range(34):
    cx = R.uniform(X0 + .2, X1 - .2); s = R.uniform(.35, .7)
    add_block((cx, R.uniform(-1.55, -2.3), WD - s * R.uniform(.2, .45)), (s * R.uniform(1, 1.4), s, s * .7), R.uniform(0, 3.14), (R.uniform(-.2, .2), R.uniform(-.2, .2)), R.randint(0, 999), .2, .8)
# 西端：接岸，石頭往岸上疊高一層
for k, (xx, yy, top, ln) in enumerate(((-8.6, .1, -.55, 1.0), (-9.4, .25, -.25, .9), (-8.5, -.75, -.85, .8), (-9.5, -.6, -.45, .9), (-10.2, .0, -.05, .9))):
    h = top + 2.0; add_block((xx, yy, top - h / 2), (ln, .9, h), R.uniform(-.1, .1), (0, 0), 100 + k, .5)
# 東端：石墩 P1（4.0–4.95）＋閘口（4.95–6.15）＋石墩 P2（6.15–7.1，接岸）；石墩是三層方石疊的
GATE0, GATE1 = 4.95, 6.15
for k, (x0_, x1_) in enumerate(((X1, GATE0), (GATE1, 7.1))):
    z = -2.1
    for lay, hh in enumerate((.85, .55, .5, .45)):
        ztop = z + hh + (.0 if lay < 3 else R.uniform(-.03, .03))
        if lay < 2:
            add_block(((x0_ + x1_) / 2, 0, z + hh / 2), (x1_ - x0_, 1.25, hh), R.uniform(-.02, .02), (0, 0), 200 + k * 10 + lay, .4)
        else:      # 上層兩塊並排
            for yy in (-.32, .32):
                add_block(((x0_ + x1_) / 2 + R.uniform(-.03, .03), yy, z + hh / 2), (x1_ - x0_ - .02, .6, hh), R.uniform(-.04, .04), (0, 0), 200 + k * 10 + lay + int(yy * 10), .4)
        z = ztop
# 閘口底檻
add_block(((GATE0 + GATE1) / 2, 0, -1.2 - .45), (GATE1 - GATE0 + .1, 1.2, .9), 0, (0, 0), 300, .8)
if BROKEN:     # 拿走的石頭滾到下游散一地：越大越近、小的被沖得遠；翻轉、半埋在下游水裡
    RT = random.Random(77)
    for (c, size, seed) in list(TUMBLE):
        if c.z < -1.9: continue
        sx, sy, sz = size; sz = min(sz, R.uniform(.55, .8)); sx = min(sx, 1.0)
        far = RT.uniform(1.2, 4.2) * (1.2 - min(sx, 1) * .5)
        x = c.x + RT.uniform(-.8, .8) + (.4 if c.x < WEND else 0); y = -1.4 - far
        add_block((x, y, WD - sz * RT.uniform(.05, .35)), (sx, sy * RT.uniform(.7, .9), sz), RT.uniform(0, 3.14), (RT.uniform(-.6, .6), RT.uniform(-.7, .7)), seed + 500, .3, .3, fresh=.55)
    for _ in range(14):                                       # 缺口底：剩下的碎石
        x = RT.uniform(GAP0 + .1, GAP1 - .1); s_ = RT.uniform(.25, .45)
        add_block((x, RT.uniform(-.6, .4), -1.55 + s_ * .2), (s_ * 1.3, s_, s_ * .7), RT.uniform(0, 3.14), (RT.uniform(-.4, .4), RT.uniform(-.4, .4)), RT.randint(0, 999), .2, .7, fresh=.6)
build_stones()
me = bpy.data.meshes.new('ZN03_WeirStones'); bmS.to_mesh(me); bmS.free(); me.materials.append(M_ST)
nv_ = len(me.vertices) // max(1, len(STONES)); fa_ = me.attributes.new('fresh', 'FLOAT', 'POINT')
for i in range(len(me.vertices)): fa_.data[i].value = FRESH[min(i // nv_, len(FRESH) - 1)]
for p in me.polygons: p.use_smooth = True
link(bpy.data.objects.new('ZN03_WeirStones', me)); print('STONES', len(STONES), len(me.polygons), flush=True)


# ---------------- 木水閘：兩根柱卡在石墩的槽裡、頂上一根橫樑；閘板 4 塊（分開的物件，可以上下移動） ----------------
def wbox(name, c, size, rz=0.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(c) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Diagonal((*size, 1)))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.012, segments=2, affect='EDGES')
    for v in bm.verts: v.co += Vector((noise.noise(v.co * 5) * .006, noise.noise(v.co * 5 + Vector((3, 0, 0))) * .006, 0))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(M_WD)
    at = me.attributes.new('wz', 'FLOAT', 'POINT')
    for i, v in enumerate(me.vertices): at.data[i].value = v.co.z
    for p in me.polygons: p.use_smooth = False
    return link(bpy.data.objects.new(name, me))


PT = .5                     # 柱頂高
for k, xx in enumerate((GATE0 + .1, GATE1 - .1)):
    wbox(f'ZN03_GatePost_{k}', (xx, .05, (-1.2 + PT + .35) / 2), (.18, .2, PT + .35 + 1.2))
wbox('ZN03_GateBeam', ((GATE0 + GATE1) / 2, .05, PT + .3), (GATE1 - GATE0 + .7, .2, .16))
wbox('ZN03_GateBeam2', ((GATE0 + GATE1) / 2, .05, PT - .25), (GATE1 - GATE0 + .25, .12, .1))
lift = .55 if HALF else 0.0
for k in range(4):
    if BROKEN and k >= 2:
        if k == 3:                                                # 一塊閘板被沖掉，斜躺在下游石頭上；另一塊不見了
            pl = wbox('ZN03_GatePlank_Loose', ((GATE0 + GATE1) / 2 - .6, -1.9, WD + .12), (GATE1 - GATE0 - .2, .07, .2), .35)
            pl.rotation_euler = (math.radians(70), math.radians(8), 0); pl.location = (GATE0 - .3, -2.1, WD + .05)
        continue
    zc = -1.2 + .11 + k * .21 + lift
    wbox(f'ZN03_GatePlank_{k}', ((GATE0 + GATE1) / 2, .12, zc), (GATE1 - GATE0 - .2, .07, .2))
    wbox(f'ZN03_GatePlankHandle_{k}', ((GATE0 + GATE1) / 2, .17, zc), (.12, .05, .06)) if k == 3 and not BROKEN else None
# 定位點：上游、下游水面高（給 Unity 接水）
for nm, z in (('Socket_WaterUp', WU), ('Socket_WaterDown', WD)):
    e = link(bpy.data.objects.new(nm, None)); e.location = (0, 0, z)


# ---------------- 過堰的水：一片薄水從堰頂往下翻兩階；落點一條白沫 ----------------
def ribbon(name, xs, prof, foam_fn):
    """prof：沿 y 的剖面點 [(y, z)]；xs：沿堰的點"""
    vs = []; fs = []; fo = []
    for i, x in enumerate(xs):
        for j, (y, z) in enumerate(prof):
            w = noise.noise(Vector((x * 1.7, y * 3, 0))) * .015
            vs.append((x, y, z + w)); fo.append(foam_fn(j / (len(prof) - 1), x))
    m = len(prof)
    for i in range(len(xs) - 1):
        for j in range(m - 1):
            a = i * m + j; fs.append((a, a + m, a + m + 1, a + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update(); me.materials.append(M_WT)
    at = me.attributes.new('foam', 'FLOAT', 'POINT')
    for i, f in enumerate(fo): at.data[i].value = f
    for p in me.polygons: p.use_smooth = True
    return link(bpy.data.objects.new(name, me))


if BROKEN:
    WU = -1.25                                                    # 堰崩了，上游水位掉到堰頂以下，只從缺口和閘口流
    SP0, SP1 = GAP0 + .05, GAP1 - .05
xs = [SP0 - .3 + i * .1 for i in range(int((SP1 - SP0 + .6) / .1))]
prof = []
for t in range(10): prof.append((.6 - t * .1, WU + .0 - t * .002))                                  # 上游水面接過來
if BROKEN:      # 從缺口衝出去：水面往下斜、中間鼓起
    for t in range(1, 27): a = t / 26; prof.append((.4 - 1.8 * a, WU - .02 - (WU - WD + .0) * a ** 1.4 - .0))
else:
    for t in range(1, 13): a = t / 12; prof.append((-.42 - .2 * a, CREST + .04 - .29 * a ** 1.6))             # 翻過堰頂往下
    for t in range(1, 6): prof.append((-.62 - t * .1, -1.12 + .0 * t))                                   # 第二階上面
    for t in range(1, 10): a = t / 9; prof.append((-1.12 - .22 * a, -1.12 - .22 * a ** 1.7))              # 第二階往下
prof.append((-1.5, WD + .01)); prof.append((-1.9, WD + .005))
def foam(a, x):
    j = a * (len(prof) - 1)
    if BROKEN: return max(0.0, min(1, (j - 14) / 10)) * .8
    return max(0.0, 1 - abs(j - 21) / 2.5) * .5 + max(0.0, 1 - abs(j - 35) / 3) * .6
ribbon('ZN03_Spill', xs, prof, foam)
# 白沫：落點一團團扁的泡沫（雜訊透明），不是一整片
MF = bpy.data.materials.new('ZN03_Foam'); nt, b = nodes(MF); b.inputs['Base Color'].default_value = (.9, .92, .9, 1); b.inputs['Roughness'].default_value = .45
tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9; nz.inputs['Detail'].default_value = 6; nz.inputs['Roughness'].default_value = .6
nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .48; cr.color_ramp.elements[1].position = .62
nt.links.new(nz.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Alpha'])
bmF = bmesh.new()
for yy, zz, n in (((-.66, -1.115, 110), (-1.42, WD + .015, 160)) if not BROKEN else ((-1.5, WD + .015, 90),)):
    for _ in range(n):
        x = R.uniform(SP0, SP1) if not BROKEN else R.uniform(SP0 - .5, SP1 + .5); y = yy + R.uniform(-.12, .35) * (1 if yy < -1 else .5) * (-1 if yy < -1 else 1)
        r = R.uniform(.12, .3)
        bmesh.ops.create_circle(bmF, cap_ends=True, segments=10, radius=r, matrix=Matrix.Translation((x, y, zz + R.uniform(0, .01))) @ Matrix.Diagonal((1.7, 1.0, 1, 1)))      # 平的一片（不會一層疊一層變黑）
me = bpy.data.meshes.new('ZN03_Foam'); bmF.to_mesh(me); bmF.free(); me.materials.append(MF)
for p_ in me.polygons: p_.use_smooth = True
link(bpy.data.objects.new('ZN03_Foam', me))
# 閘口：從板子上翻過去的水（關著時只有薄薄一層；提起一半時從底下衝出）
gx = [GATE0 + .2 + i * .08 for i in range(int((GATE1 - GATE0 - .4) / .08) + 1)]
if HALF: gp = [(.6, WU), (.1, WU - .05), (-.2, -1.0), (-.6, -1.25), (-1.2, WD + .02), (-2.0, WD + .01)]
else: gp = [(.6, WU), (.16, WU + .0), (.08, -1.2 + .84 + .02), (-.05, -1.0), (-.25, -1.22), (-.6, WD + .02), (-1.5, WD + .01)]
if not BROKEN: ribbon('ZN03_GateSpill', gx, gp, lambda a, x: min(1, a * 1.6))          # 崩掉版：上游水位比閘板低，閘口沒水

# ---------------- 預覽：上下游水面、溪底、兩岸 ----------------
if 'nopreview' not in AV:
    def plane(name, x0, x1, y0, y1, z, mat):
        me = bpy.data.meshes.new(name); me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)]); me.materials.append(mat)
        return link(bpy.data.objects.new(name, me))
    MW = bpy.data.materials.new('PREVIEW_Water'); nt, b = nodes(MW); b.inputs['Base Color'].default_value = (.3, .45, .42, 1)
    b.inputs['Roughness'].default_value = .03; b.inputs['Transmission Weight'].default_value = 1; b.inputs['IOR'].default_value = 1.33
    MB = bpy.data.materials.new('PREVIEW_Bed'); nt, b = nodes(MB); b.inputs['Base Color'].default_value = (.16, .14, .1, 1)
    MG = bpy.data.materials.new('PREVIEW_Bank'); nt, b = nodes(MG); b.inputs['Base Color'].default_value = (.12, .18, .06, 1)
    plane('PREVIEW_WaterUp', -9.5, 6.5, .2, 10, WU - .01, MW); plane('PREVIEW_WaterDown', -9.5, 6.5, -10, -1.5, WD - .005, MW)
    plane('PREVIEW_Bed', -12, 9, -12, 12, -2.0, MB)
    plane('PREVIEW_BankW', -16, -9.0, -12, 12, -.1, MG); plane('PREVIEW_BankE', 6.8, 14, -12, 12, -.1, MG)
sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (.62, .76, .95, 1); bg.inputs[1].default_value = 1.0
sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 4.5; sun.color = (1, .95, .86); sun.angle = .012; so = link(bpy.data.objects.new('Sun', sun))
so.rotation_euler = (math.radians(47), 0, math.radians(-34))
try: sc.render.engine = 'CYCLES'
except TypeError: pass
try:
    pf = bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type = 'OPTIX'; pf.get_devices()
    for x_ in pf.devices: x_.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print(e)
sc.cycles.samples = 96; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 1600, 900
sc.view_settings.view_transform = 'AgX'
if 'save' in AV:
    for o in [o for o in bpy.data.objects if o.name.startswith(('PREVIEW_', 'Sun'))]: bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=ZD + f'ZN03_Weir_{TAG}.blend', compress=True)
if 'norender' not in AV:
    cam = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); sc.camera = cam
    shots = {'A': ((-1.5, -7.5, -.3), (-1.0, 0, -1.0), 28),          # 下游往上看
             'B': ((8.5, -5.5, 1.6), (2.5, -.3, -.8), 28)}             # 東南：石墩＋水閘
    for k, (loc, tg, ln) in shots.items():
        cam.location = loc; cam.data.lens = ln; cam.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = ZD + f'zn03_{TAG}_{k}.png'; bpy.ops.render.render(write_still=True); print('SHOT', k, flush=True)
print('ZN03 DONE')
