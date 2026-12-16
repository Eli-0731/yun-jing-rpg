# ST13 神木旁空坑 v001（D2 古林）：神木兩條板根之間被人挖開的坑，坑底留著陣石被撬走的方形空槽，剩一塊半埋的陣石
#   故事（main-story-outline 第二章）：古樹是守脈之樹，有人在挖它的根；ST12 石壩的石頭就是從這裡挖出去的陣石
#   12/12 使用者：人名、記號先不用做 → 石頭不刻字
#   座標：原點＝坑中心、地面高度 0；+Y＝往神木樹幹（後面）；−Y＝玩家走來的一側（正面）
#   blender -b --factory-startup -P st13_pit.py -- [save] [render] [tag=v001] [only=front,top,close]
import bpy, sys, math, random, bmesh
from mathutils import Vector, noise
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
OUT = 'D:/chengtian/4-素材與快取/a1-scene/story/ST13_root_pit/'; AV = sys.argv
TEX = 'D:/chengtian/tooling/textures/'
TAG = next((a[4:] for a in AV if a.startswith('tag=')), 'v001')
ONLY = next((a[5:].split(',') for a in AV if a.startswith('only=')), None)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
R = random.Random(1313); sc = bpy.context.scene
A, B_, D = 1.25, 1.05, .85                               # 坑半寬（x）、半深（y）、深度
SOCK = [(-.42, -.30, .0), (.40, -.32, .06), (-.40, .36, -.05)]   # 空槽中心與轉角
SW, SH, SD = .27, .20, .16                               # 空槽半寬、半高、深
STONE = (.40, .37, .08)                                  # 剩下那塊陣石
HEAP = (2.05, .15)                                       # 土堆中心（坑右邊）

ROOT = bpy.data.objects.new('ST13_RootPit', None); sc.collection.objects.link(ROOT)

def sstep(t): t = min(1, max(0, t)); return t * t * (3 - 2 * t)
def pq(x, y):                                            # 坑的「半徑」（超橢圓，邊不規則）
    return (abs(x / A) ** 4 + abs(y / B_) ** 4) ** .25 + .06 * noise.noise(Vector((x * 1.4, y * 1.4, 2.3))) + .02 * noise.noise(Vector((x * 5, y * 5, 7)))
def sock(x, y):                                          # 1＝在空槽裡
    v = 0.
    for cx, cy, r in SOCK:
        c, s = math.cos(r), math.sin(r); u = (x - cx) * c + (y - cy) * s; w = -(x - cx) * s + (y - cy) * c
        v = max(v, sstep((SW - abs(u)) / .006) * sstep((SH - abs(w)) / .006))
    return v
def fresh_at(x, y):                                     # r2：新翻出來的土（土堆、坑口那圈）＝跟坑裡一樣的橘褐黏土
    hd = math.hypot((x - HEAP[0]) / 1.05, (y - HEAP[1]) / 1.25)
    q = pq(x, y)
    v = max(sstep((1.12 - hd) / .25), sstep((1.22 - q) / .1) * .85)
    return v * (.75 + .25 * noise.noise(Vector((x * 4, y * 4, 9))))
def gz(x, y):
    q = pq(x, y)
    wall = sstep((1.0 - q) / .13)                        # 坑壁陡
    floor = -D + .04 * noise.noise(Vector((x * 2, y * 2, 4))) + .012 * noise.noise(Vector((x * 9, y * 9, 1))) - SD * sock(x, y)
    floor += .10 * sstep((q - .80) / .2)                 # 坑底靠牆的地方崩下來一點土
    out = .03 * noise.noise(Vector((x * .9, y * .9, 8))) + .008 * noise.noise(Vector((x * 6, y * 6, 3)))
    out += .07 * math.exp(-((q - 1.08) / .09) ** 2)      # 坑口一圈翻出來的土
    hd = math.hypot((x - HEAP[0]) / 1.05, (y - HEAP[1]) / 1.25)
    out += .52 * max(0, 1 - hd * hd) ** 1.3 * (1 + .25 * noise.noise(Vector((x * 2.2, y * 2.2, 5)))) + .03 * max(0, 1 - hd) * noise.noise(Vector((x * 8, y * 8, 6)))
    return out * (1 - wall) + floor * wall

# ---------- 材質：土（掃描濕泥 Ground036）＋表層黑腐植土＋坑壁鏟痕 ----------
def soil_mat(name, fresh=1.0):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m)
    tc = N.new('ShaderNodeTexCoord'); tc.object = ROOT; ob = tc.outputs['Object']
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / 1.3,) * 3; L.new(ob, mp.inputs['Vector'])
    def img(suf, cs):
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(TEX + f'Ground036/Ground036_2K-JPG_{suf}.jpg', check_existing=True)
        t.image.colorspace_settings.name = cs; t.projection = 'BOX'; t.projection_blend = .3; L.new(mp.outputs[0], t.inputs['Vector']); return t.outputs['Color']
    col, rgh, nor = img('Color', 'sRGB'), img('Roughness', 'Non-Color'), img('NormalGL', 'Non-Color')
    sx = N.new('ShaderNodeSeparateXYZ'); L.new(ob, sx.inputs[0]); Z = sx.outputs[2]
    zn = K.mth(N, L, 'ADD', Z, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 3, 4, .6, None, ob), .06))
    clay = K.mix(N, L, 1, col, (1.3, .80, .48), 'MULTIPLY')                                        # 坑裡：橘褐黏土
    hum = K.mix(N, L, 1, col, (.38, .30, .24), 'MULTIPLY')                                          # 地表：黑腐植土
    c = K.mix(N, L, K.mask(N, L, zn, -.24, -.12), clay, hum)
    _fr = N.new('ShaderNodeAttribute'); _fr.attribute_name = 'fr'
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', _fr.outputs['Fac'], fresh), c, K.mix(N, L, 1, col, (1.35, .80, .46), 'MULTIPLY'))          # r3：新土要明顯偏橘
    _sv = N.new('ShaderNodeCombineXYZ'); L.new(K.mth(N, L, 'MULTIPLY', sx.outputs[0], 30.0), _sv.inputs[0]); L.new(K.mth(N, L, 'MULTIPLY', sx.outputs[1], 30.0), _sv.inputs[1]); L.new(K.mth(N, L, 'MULTIPLY', Z, 1.5), _sv.inputs[2])
    nz_ = K.normal_z(N, L); wallm = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, nz_, .35, .7))
    scr = K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 1, 3, .5, None, _sv.outputs[0]), .52, .62), wallm)     # 坑壁上一道道往下的鏟痕
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', scr, .35), c, K.mix(N, L, 1, c, (1.25, 1.15, 1.0), 'MULTIPLY'))
    deep = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, Z, -.75, -.45))                                   # 坑底比較濕、暗
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', deep, .45 * fresh), c, K.mix(N, L, 1, c, (.62, .55, .5), 'MULTIPLY'))
    _sk = N.new('ShaderNodeAttribute'); _sk.attribute_name = 'sk'                               # r3：空槽底＝石頭壓了很久的地方，比較濕、暗、平滑
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', _sk.outputs['Fac'], .75), c, K.mix(N, L, 1, c, (.45, .40, .36), 'MULTIPLY'))
    L.new(c, B.inputs['Base Color'])
    L.new(K.mth(N, L, 'SUBTRACT', rgh, K.mth(N, L, 'MULTIPLY', deep, .25)), B.inputs['Roughness'])
    nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.2; L.new(nor, nm.inputs['Color'])
    L.new(K.bump(N, L, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', scr, .6), K.mth(N, L, 'MULTIPLY', K.nz(N, L, 40, 4, .6, None, ob), .3)), .35, .008, nm.outputs['Normal']), B.inputs['Normal'])
    return m
SOIL = soil_mat('ST13_Soil')

# ---------- 地面＋坑（一張 2.5 cm 的細網格，坑是凹下去的，不是貼圖）----------
PS = .025; X0, X1, Y0, Y1 = -3.2, 3.4, -2.8, 2.8
nx, ny = int((X1 - X0) / PS), int((Y1 - Y0) / PS)
bm = bmesh.new(); vs = []; fra = []; ska = []
for j in range(ny + 1):
    for i in range(nx + 1):
        x, y = X0 + i * PS, Y0 + j * PS
        vs.append(bm.verts.new((x, y, gz(x, y)))); fra.append(fresh_at(x, y)); ska.append(sock(x, y))
for j in range(ny):
    for i in range(nx):
        a = j * (nx + 1) + i; bm.faces.new((vs[a], vs[a + 1], vs[a + nx + 2], vs[a + nx + 1]))
gnd = K.mesh_obj(bm, 'ST13_PitGround', SOIL, smooth=True); gnd.parent = ROOT
at = gnd.data.attributes.new('fr', 'FLOAT', 'POINT'); at.data.foreach_set('value', fra)
at = gnd.data.attributes.new('sk', 'FLOAT', 'POINT'); at.data.foreach_set('value', ska)

# ---------- 剩下的那塊陣石（方正、頂面有苔、下半沾土，沒有刻字）----------
def stone_mat(name):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m)
    tc = N.new('ShaderNodeTexCoord'); tc.object = ROOT; ob = tc.outputs['Object']
    c = K.ramp(N, L, K.nz(N, L, 2.5, 8, .62, None, ob), [(.3, (.12, .115, .10)), (.72, (.23, .22, .195))])
    g = K.mth(N, L, 'ADD', 1, K.mth(N, L, 'ADD', K._grains(N, L, ob, 220, -.16, .16), K._grains(N, L, ob, 520, -.12, .12)))
    cb = N.new('ShaderNodeCombineXYZ')
    for q in range(3): L.new(g, cb.inputs[q])
    c = K.mix(N, L, 1, c, cb.outputs[0], 'MULTIPLY')
    pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']
    c = K.mix(N, L, 1, c, K.ramp(N, L, pt, [(.44, (.55, .52, .5)), (.5, (1, 1, 1)), (.57, (1.2, 1.2, 1.15))]), 'MULTIPLY')
    sx = N.new('ShaderNodeSeparateXYZ'); L.new(ob, sx.inputs[0])
    dirt = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', sx.outputs[2], K.mth(N, L, 'MULTIPLY', K.nz(N, L, 6, 4, .6, None, ob), .05)), -D + .10, -D + .2))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', dirt, .85), c, (.21, .12, .06))              # 埋在土裡的下半：橘褐泥
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .88
    L.new(K.bump(N, L, K.nz(N, L, 60, 5, .6, None, ob), .4, .01), B.inputs['Normal'])
    K.mossify(m, .9, .02, .12, ((.03, .042, .011), (.12, .14, .036)))          # r4：苔一塊塊（原本整顆綠得像海綿）
    return m
STM = stone_mat('ST13_FormationStone')
def boxify(o, n=5.0, k=.75):
    me = o.data; hs = [d / 2 for d in o.dimensions]
    for v in me.vertices:
        q = [v.co[i] / max(hs[i], 1e-4) for i in range(3)]
        L_ = max(1e-5, (q[0] ** 2 + q[1] ** 2 + q[2] ** 2) ** .5); d = [c / L_ for c in q]
        r = (abs(d[0]) ** n + abs(d[1]) ** n + abs(d[2]) ** n) ** (-1 / n)
        f = r ** k; v.co = (v.co[0] * f, v.co[1] * f, v.co[2] * f)
    me.update()
st = K.rock('ST13_FormationStone', (SW * 2 - .02, SH * 2 - .02, .26), STM, seed=13, round_=.12, cuts=12, crack=.5, sub=5); boxify(st, 5.0, .8)
st.location = (STONE[0], STONE[1], gz(STONE[0], STONE[1]) + .06); st.rotation_euler = (.04, -.06, STONE[2]); st.parent = ROOT

# ---------- 坑壁垂下來的細根＋被鏟斷的粗根（斷口是新的淺色木頭）----------
RT = bpy.data.materials.new('ST13_Rootlet'); N, L, B = K.nodes(RT)
_rv = N.new('ShaderNodeAttribute'); _rv.attribute_name = 'rv'
L.new(K.ramp(N, L, _rv.outputs['Fac'], [(0, (.035, .022, .013)), (.6, (.09, .055, .03)), (1, (.17, .11, .06))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .8
bm = bmesh.new(); rva = []
def tube(pts, r0, r1, rv, seg=5):
    rings = []
    for k, p in enumerate(pts):
        t = k / (len(pts) - 1); r = r0 + (r1 - r0) * t
        d = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
        a = d.orthogonal().normalized(); b = d.cross(a)
        rings.append([bm.verts.new(p + (a * math.cos(s * 6.283 / seg) + b * math.sin(s * 6.283 / seg)) * r) for s in range(seg)])
        rva.extend([rv] * seg)
    for k in range(len(rings) - 1):
        for s in range(seg):
            bm.faces.new((rings[k][s], rings[k][(s + 1) % seg], rings[k + 1][(s + 1) % seg], rings[k + 1][s]))
def wall_pt(ang, z):                                     # 坑壁上某角度、某高度的點（沿徑向找 q≈1）
    dx, dy = math.cos(ang), math.sin(ang); lo, hi = .3, 2.0
    for _ in range(22):
        m = (lo + hi) / 2
        if gz(dx * m, dy * m) < z: lo = m
        else: hi = m
    return Vector((dx * lo, dy * lo, z)), Vector((-dx, -dy, 0))
nr = 0
def rootlet(p, n, ang, ln, r, rv, depth=0):           # r3：細根彎彎曲曲、會分岔、長短差很多（原本像一排梳子）
    pts = []; out = R.uniform(.02, .07); ph = R.uniform(0, 6.28); sw = R.uniform(-.06, .06); tg = Vector((math.cos(ang + 1.57), math.sin(ang + 1.57), 0))
    for k in range(9):
        t = k / 8
        pts.append(p + n * (out * math.sin(t * 2.6) + .004) + tg * (sw * t + .02 * math.sin(t * 7 + ph)) + Vector((0, 0, -ln * t ** 1.15)))
    tube(pts, r, r * .25, rv, 5)
    if depth < 1:
        for _ in range(R.randint(0, 3)):
            k = R.randint(2, 6); q = pts[k]
            rootlet(q, n, ang + R.uniform(-.6, .6), ln * R.uniform(.25, .5), r * .55, rv, depth + 1)
for _ in range(190):                                     # 細根：從壁上半段長出來，往下垂
    ang = R.uniform(0, 6.283)
    if math.sin(ang) < -.55 and R.random() < .7: continue   # 正面那道壁（玩家那邊）少一點，留看坑的視線
    z0 = -R.uniform(.03, .35) * (1 if R.random() < .8 else 1.8)
    p, n = wall_pt(ang, z0)
    rootlet(p, n, ang, R.uniform(.05, .5) ** 1.2 * 1.3, R.uniform(.0025, .006), .35 + R.random() * .65); nr += 1
CUT = bpy.data.materials.new('ST13_RootCut'); N, L, B = K.nodes(CUT)
L.new(K.ramp(N, L, K.nz(N, L, 30, 4, .6), [(.3, (.42, .30, .17)), (.7, (.58, .44, .27))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .75
stubs = []
for ang, z0, r in ((2.2, -.22, .028), (.6, -.35, .02), (1.2, -.15, .035), (3.6, -.3, .018), (5.1, -.12, .022), (1.75, -.5, .015)):   # 粗根被鏟斷：從壁裡伸出一小截
    p, n = wall_pt(ang, z0); ln = R.uniform(.06, .14)
    tube([p - n * .05, p + n * ln * .5 + Vector((0, 0, -.01)), p + n * ln + Vector((0, 0, -.02))], r, r * .95, .25 + R.random() * .3, 8)
    c_ = bpy.data.meshes.new('cut'); co = bpy.data.objects.new('ST13_RootCut', c_); bb = bmesh.new()
    bmesh.ops.create_circle(bb, cap_ends=True, segments=10, radius=r * .97); bb.to_mesh(c_); co.data.materials.append(CUT)
    co.location = p + n * ln + Vector((0, 0, -.02)); co.rotation_euler = n.to_track_quat('Z', 'Y').to_euler(); co.parent = ROOT; sc.collection.objects.link(co); stubs.append(co)
rto = K.mesh_obj(bm, 'ST13_Rootlets', RT, smooth=True); rto.parent = ROOT
at = rto.data.attributes.new('rv', 'FLOAT', 'POINT'); at.data.foreach_set('value', rva)

# ---------- 土堆上的土塊（新翻出來的，顏色跟坑裡一樣是黏土）----------
CL = soil_mat('ST13_Clod', fresh=0.)

nc = 0
for _ in range(900):
    x, y = HEAP[0] + R.gauss(0, .7), HEAP[1] + R.gauss(0, .8)
    rim = R.random() < .35
    if rim:
        a_ = R.uniform(0, 6.283); p, n = wall_pt(a_, -.01); x, y = p.x - n.x * R.uniform(.05, .35), p.y - n.y * R.uniform(.05, .35)
    if pq(x, y) < 1.04: continue
    s_ = R.uniform(.02, .06) * (1.3 if not rim else 1)
    o = K.rock(f'ST13_Clod{nc}', (s_ * R.uniform(1, 1.7), s_ * R.uniform(.9, 1.4), s_ * R.uniform(.4, .65)), CL, seed=200 + nc, round_=.25, cuts=7, crack=.3, sub=3)
    o.location = (x, y, gz(x, y) + s_ * .12); o.rotation_euler = (R.uniform(-.3, .3), R.uniform(-.3, .3), R.uniform(0, 6.28)); o.parent = ROOT; nc += 1
    if nc >= 160: break

# ---------- 鏟子：木柄斜插在土堆上，鐵鏟頭生鏽 ----------
WD = K.old_wood('ST13_Handle', 'Z', crack=.3)
IR = bpy.data.materials.new('ST13_Iron'); N, L, B = K.nodes(IR)
L.new(K.ramp(N, L, K.nz(N, L, 18, 6, .65), [(.35, (.05, .045, .042)), (.55, (.16, .07, .03)), (.75, (.30, .13, .05))]), B.inputs['Base Color'])
B.inputs['Metallic'].default_value = .4; B.inputs['Roughness'].default_value = .75
L.new(K.bump(N, L, K.nz(N, L, 80, 5, .6), .3, .005), B.inputs['Normal'])
SP = bpy.data.objects.new('ST13_Spade', None); sc.collection.objects.link(SP); SP.parent = ROOT
bb = bmesh.new(); bmesh.ops.create_cone(bb, cap_ends=True, segments=12, radius1=.019, radius2=.017, depth=1.05)
for v in bb.verts: v.co.z += .62; v.co.x += .002 * math.sin(v.co.z * 6)
h = K.mesh_obj(bb, 'ST13_SpadeHandle', WD); h.parent = SP
bb = bmesh.new()
for j in range(9):                                       # 鏟頭：上寬下圓、微凹
    for i in range(7):
        u = i / 6 * 2 - 1; t = j / 8; w = .105 * (1 - .25 * t ** 2.5) * math.sqrt(max(0, 1 - (max(0, t - .75) / .25) ** 2 * u * u))
        bb.verts.new((u * w, .012 * u * u, -t * .27))
bb.verts.ensure_lookup_table()
for j in range(8):
    for i in range(6):
        a = j * 7 + i; bb.faces.new((bb.verts[a], bb.verts[a + 1], bb.verts[a + 8], bb.verts[a + 7]))
bmesh.ops.solidify(bb, geom=bb.faces[:], thickness=.004)
bl = K.mesh_obj(bb, 'ST13_SpadeBlade', IR); bl.parent = SP; bl.location.z = .09
bb = bmesh.new(); bmesh.ops.create_cone(bb, cap_ends=True, segments=12, radius1=.024, radius2=.021, depth=.11)
so = K.mesh_obj(bb, 'ST13_SpadeSocket', IR); so.parent = SP; so.location.z = .14
sx_, sy_ = HEAP[0] - .45, HEAP[1] - .25
SP.location = (sx_, sy_, gz(sx_, sy_) - .17); SP.rotation_euler = (math.radians(-14), math.radians(-24), math.radians(25))

# ---------- 落葉：坑外地面滿滿的，坑裡只有幾片剛掉進去的，土堆上幾乎沒有（新翻的）----------
LF = bpy.data.materials.new('ST13_Leaf'); N, L, B = K.nodes(LF); LF.use_backface_culling = False
_lv = N.new('ShaderNodeAttribute'); _lv.attribute_name = 'lv'
L.new(K.ramp(N, L, _lv.outputs['Fac'], [(0, (.025, .017, .01)), (.4, (.06, .038, .02)), (.75, (.12, .07, .032)), (.92, (.19, .11, .045)), (1, (.10, .09, .045))]), B.inputs['Base Color'])
B.inputs['Roughness'].default_value = .7
bm = bmesh.new(); lva = []
def leaf(x, y, z, ln, yaw, curl, lv, pitch):
    nu, nv = 6, 4; grid = []
    for i in range(nu + 1):
        u = i / nu; row = []; hw = ln * .3 * math.sin(math.pi * min(1, u * 1.02)) ** .6
        for j in range(nv + 1):
            v = j / nv * 2 - 1; lx, ly = (u - .5) * ln, v * hw
            lz = curl * (v * v) * hw + .25 * curl * ln * (u - .5) ** 2 + pitch * (u - .5) * ln
            cx, sy = math.cos(yaw), math.sin(yaw)
            row.append(bm.verts.new((x + lx * cx - ly * sy, y + lx * sy + ly * cx, z + lz))); lva.append(lv)
        grid.append(row)
    for i in range(nu):
        for j in range(nv): bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
cnt = 0
while cnt < 5200:
    x, y = R.uniform(X0 + .05, X1 - .05), R.uniform(Y0 + .05, Y1 - .05); q = pq(x, y)
    hd = math.hypot((x - HEAP[0]) / 1.05, (y - HEAP[1]) / 1.25)
    if q < 1.0 and R.random() > .04: continue                    # 坑裡：很少
    if hd < 1 and R.random() > .12: continue                     # 土堆：很少
    if q < 1.2 and R.random() > .3: continue                     # 坑口翻土那圈：少
    leaf(x, y, gz(x, y) + .008 + R.uniform(0, .006), R.uniform(.04, .09), R.uniform(0, 6.28), R.uniform(.03, .4), R.random() ** .8, R.uniform(-.05, .12)); cnt += 1
lfo = K.mesh_obj(bm, 'ST13_LeafLitter', LF, smooth=True); lfo.parent = ROOT
at = lfo.data.attributes.new('lv', 'FLOAT', 'POINT'); at.data.foreach_set('value', lva)

# Unity 標記：看空槽、看剩下那塊石頭
for nm, loc in (('ST13_Interact_Sockets', (0, -.1, -D + .1)), ('ST13_Interact_Stone', (STONE[0], STONE[1], -D + .25))):
    e = bpy.data.objects.new(nm, None); e.location = loc; e.empty_display_size = .15; sc.collection.objects.link(e); e.parent = ROOT

# ---------- 只給渲染看：兩條板根（D2 裡用神木真的根）----------
if 'render' in AV:
    BK = K.bark_mat('REF_Bark')
    for nm, pts, r0, r1 in (('REF_RootL', [(-1.75, -2.7, -.15), (-1.85, -1.2, .02), (-1.75, .4, .1), (-1.35, 2.0, .3), (-.8, 3.4, .7)], .22, .42),
                            ('REF_RootR', [(1.75, -2.5, -.15), (1.85, -1.0, .02), (1.7, .6, .12), (1.3, 2.1, .35), (.7, 3.4, .75)], .2, .44)):
        o = K.bark_tube(nm, pts, r0, r1, BK, seed=len(nm) * 3.1, amp=.05, moss=1.0)

dg = bpy.context.evaluated_depsgraph_get()
print('ROOTLETS', nr, 'CLODS', nc, 'TRIS', sum(sum(len(f.vertices) - 2 for f in ob.evaluated_get(dg).data.polygons) for ob in bpy.data.objects if ob.type == 'MESH' and ob.name.startswith('ST13')))
if 'save' in AV:
    for o in [o for o in bpy.data.objects if o.name.startswith('REF_')]: bpy.data.objects.remove(o)
    bpy.ops.wm.save_as_mainfile(filepath=OUT + f'ST13_RootPit_{TAG}.blend', compress=True)
if 'render' in AV:
    sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.55, .62, .55, 1); bg.inputs[1].default_value = 1.1
    bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 2.2; s.data.color = (1, .95, .86); s.data.angle = .25; s.rotation_euler = (math.radians(40), 0, math.radians(200))
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 128; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for x in p.devices: x.use = True
    sc.cycles.device = 'GPU'; bpy.ops.object.camera_add(); c = bpy.context.object; sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = 1500, 1000
    for nm, loc, tg, ln in (('front', (.3, -4.6, 2.3), (.1, .2, -.5), 26), ('top', (.1, -1.2, 5.6), (.1, .1, -.6), 24),
                            ('close', (-.3, -2.3, 1.5), (.05, .05, -.9), 30)):
        if ONLY and nm not in ONLY: continue
        c.location = loc; c.data.lens = ln; c.rotation_euler = (Vector(tg) - c.location).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = OUT + f'ST13_{TAG}_{nm}.png'; bpy.ops.render.render(write_still=True)
print('ST13 DONE')
