# ST01 土地祠 v001（故事地點：坡頂上只比人高一點的小祠，供一顆磨圓的石頭，祠前插滿新舊香，石頭底下塞著被雨泡糊的祈願條）
#   照 three-view.png：方整花崗石砌的祠身、正面一個龕、紅布垂在龕楣、龕前石供桌兩個石托、香爐＋兩個陶杯、黑瓦四坡頂＋角翹＋寶珠
#   blender -b --factory-startup -P st01_shrine.py -- [save] [render]
import bpy, sys, math, random, bmesh
from mathutils import Vector, Matrix, noise
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
OUT = 'D:/chengtian/4-素材與快取/a1-scene/story/ST01_earth_shrine/'; AV = sys.argv
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
R = random.Random(801); sc = bpy.context.scene


def tintm(m, col):
    N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); f = B.inputs['Base Color'].links[0].from_socket; L.new(K.mix(N, L, 1, f, col, 'MULTIPLY'), B.inputs['Base Color'])


ST = K.stone('ST_Stone', ((.10, .088, .070), (.30, .265, .21)), .10, .7, .55, 90)
ST2 = K.stone('ST_StoneDark', ((.075, .068, .056), (.24, .215, .175)), .08, .85, .6, 90)
NI = K.stone('ST_Niche', ((.035, .031, .026), (.10, .09, .075)), .06, .15, .2, 90)      # 龕裡：被香燻黑
for m_ in (ST, ST2): tintm(m_, (1.16, 1.0, .80))
TL = K.tile_mat('ST_Tile', .5)
DS = bpy.data.materials.new('ST_DeityStone'); N, L, B = K.nodes(DS)      # r6b：深橄欖褐、摸得光滑（花崗石材質一定帶白地衣斑，不能用）
c = K.ramp(N, L, K.nz(N, L, 3, 8, .65), [(.3, (.028, .026, .016)), (.7, (.075, .068, .042))]); c = K.mix(N, L, .6, c, K.ramp(N, L, K.nz(N, L, 25, 6, .6), [(.35, (.75, .75, .75)), (.65, (1.2, 1.18, 1.1))]), 'MULTIPLY')
L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .38; L.new(K.bump(N, L, K.nz(N, L, 18, 8, .6), .25, .004), B.inputs['Normal'])


def flat(name, col, rough=.8, nzc=None, sc_=30):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); B.inputs['Roughness'].default_value = rough
    if nzc: L.new(K.ramp(N, L, K.nz(N, L, sc_, 6, .65), [(.35, col), (.7, nzc)]), B.inputs['Base Color'])
    else: B.inputs['Base Color'].default_value = (*col, 1)
    return m


W, D = 1.0, .82;   # r7：瘦高一點（參考圖祠身寬:高 ≈ 0.7；r6 1.25 太矮胖）
YF = -D / 2
CHIP = .12     # r2：大塊平整方石、接縫密（r1 崩角 1.3 像一堆碎磚）      # 祠身寬、深；正面在 −Y


def blk(name, x0, x1, z0, z1, y0, y1, mat, seed):
    o = K.cut_stone(name, (x1 - x0 - .004, y1 - y0, z1 - z0 - .004), mat, seed, CHIP, .022); o.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2); o.rotation_euler.z = R.uniform(-.006, .006)
    K.set_tv(o, [R.random()] * len(o.data.vertices)); return o


# ---- 1. 台基：兩塊大石板 ----
for i, (x0, x1) in enumerate(((-.62, .06), (.06, .62))):
    blk('ST01_Base', x0, x1, -.04, .22, -.55, .53, ST2, 10 + i)

# ---- 2. 祠身：一層層方整石，錯縫；正面留龕 ----
COURSES = [(.22, .52), (.52, .88), (.88, 1.14), (1.14, 1.40), (1.40, 1.62)]
NX0, NX1, NZ0, NZ1 = -.25, .25, .88, 1.40      # 龕口
T = .22
seed = 100
for c, (z0, z1) in enumerate(COURSES):
    for face in range(4):
        long_ = (face % 2 == 0) == (c % 2 == 0)       # 這層前後面的石頭蓋過轉角，下一層換側面
        if face in (0, 2):
            a0, a1 = (-W / 2, W / 2) if long_ else (-W / 2 + T, W / 2 - T)
        else:
            a0, a1 = (-D / 2, D / 2) if long_ else (-D / 2 + T, D / 2 - T)   # r3：單數層轉角原本兩面都沒蓋到
        cuts = [a0]; p = a0
        while a1 - p > 1.0:
            p += R.uniform(.50, .85); cuts.append(p)
        cuts.append(a1)
        if face == 0 and z0 >= NZ0 - 1e-3 and z1 <= NZ1 + 1e-3:          # 龕口兩側切開
            cuts = [q for q in cuts if not (NX0 - .12 < q < NX1 + .12)] + [NX0, NX1]; cuts.sort()
        for a, b in zip(cuts, cuts[1:]):
            seed += 1
            if face == 0 and z0 >= NZ0 - 1e-3 and z1 <= NZ1 + 1e-3 and a >= NX0 - 1e-3 and b <= NX1 + 1e-3: continue
            m_ = ST if R.random() < .55 else ST2
            if face == 0: blk('ST01_Wall', a, b, z0, z1, YF, YF + T, m_, seed)
            elif face == 2: blk('ST01_Wall', a, b, z0, z1, D / 2 - T, D / 2, m_, seed)
            elif face == 1: blk('ST01_Wall', W / 2 - T, W / 2, z0, z1, a, b, m_, seed)
            else: blk('ST01_Wall', -W / 2, -W / 2 + T, z0, z1, a, b, m_, seed)
# r3：石縫後面一層灰漿（石縫是淺灰縫，不是露出黑洞）
MO = flat('ST_Mortar', (.20, .18, .15), .95, (.32, .29, .24), 40)
def mortar(x0, x1, z0, z1, y, face):
    b = bmesh.new(); q = [b.verts.new(v) for v in ((x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1))]; b.faces.new(q); o = K.mesh_obj(b, 'ST01_Mortar', MO)
    o.matrix_world = Matrix.Rotation(face * math.pi / 2, 4, 'Z') @ Matrix.Translation((0, y, 0)); return o
for f_ in range(4):
    hw = (W if f_ % 2 == 0 else D) / 2; dep = (D if f_ % 2 == 0 else W) / 2
    if f_ == 0:
        mortar(-hw, hw, .22, NZ0 - .06, -dep + .04, 0); mortar(-hw, hw, NZ1, 1.62, -dep + .04, 0)
        for s_ in (-1, 1): mortar(min(s_ * NX1, s_ * hw), max(s_ * NX1, s_ * hw), NZ0 - .06, NZ1, -dep + .04, 0)
    else: mortar(-hw, hw, .22, 1.62, -dep + .04, f_)
# 裡面填實（看不到）；龕的位置挖空
blk('ST01_Core', -W / 2 + T, W / 2 - T, .22, NZ0, YF + T, D / 2 - T, ST2, 300)
blk('ST01_Core', -W / 2 + T, W / 2 - T, NZ0, 1.62, YF + .52, D / 2 - T, ST2, 301)
for s in (-1, 1): blk('ST01_Core', min(s * (NX1 + .07), s * (W / 2 - T)), max(s * (NX1 + .07), s * (W / 2 - T)), NZ0, 1.62, YF + T, YF + .52, ST2, 302 + s)
# 龕：燻黑的內襯、石檻
blk('ST01_NicheBack', NX0, NX1, NZ0, NZ1, YF + .47, YF + .52, NI, 310)
for s in (-1, 1): blk('ST01_NicheSide', min(s * NX1, s * (NX1 + .07)), max(s * NX1, s * (NX1 + .07)), NZ0, NZ1, YF, YF + .52, NI, 311 + s)
blk('ST01_NicheTop', NX0, NX1, NZ1 - .05, NZ1 + .02, YF + .02, YF + .52, NI, 314)
blk('ST01_Sill', NX0 - .08, NX1 + .08, NZ0 - .06, NZ0 + .015, YF - .05, YF + .50, ST, 315)

# ---- 3. 供桌：石板＋兩個石托 ----
blk('ST01_Altar', -.48, .48, .74, .83, YF - .36, YF + .04, ST, 320)
for s in (-1, 1):
    o = blk('ST01_Corbel', s * .31 - .07, s * .31 + .07, .40, .74, YF - .30, YF + .01, ST2, 321 + s)
    for v in o.data.vertices:            # 托子：上寬下窄，前面削成弧
        t = min(1, max(0, (v.co.z + .17) / .34)); v.co.y += (1 - t) ** 1.6 * .16 * (v.co.y + .155) / .31 * -1 + (1 - t) ** 1.6 * .02
    o.data.update()

# ---- 4. 壓頂石 ----
blk('ST01_Cornice', -.60, .60, 1.62, 1.73, -.52, .52, ST2, 330)

# ---- 5. 黑瓦四坡頂：上陡下緩、四角翹 ----
ZR, HR = 1.74, .50     # r4：屋頂陡一點、出簷短一點
X0, X1, Y0, Y1 = .12, .64, .04, .56       # 頂、簷的半寬（左右／前後）


def rs(k, x, t):          # 第 k 面（0 正面）上的點：x 沿簷、t 0 頂 1 簷
    a0, a1, b0, b1 = (X0, X1, Y0, Y1) if k % 2 == 0 else (Y0, Y1, X0, X1)
    hw = a0 + (a1 - a0) * t; hd = b0 + (b1 - b0) * t; s = max(-1, min(1, x / hw))
    return Vector((x, -hd, ZR + HR * max(0, 1 - t) ** 1.7 + .09 * abs(s) ** 4 * t ** 2.2))


def tube(pts, r, name, mat, NU=12, half=True):
    b = bmesh.new(); rings = []
    for i, (p, u, q) in enumerate(pts):
        a = (pts[min(i + 1, len(pts) - 1)][0] - pts[max(i - 1, 0)][0]).normalized(); s = a.cross(u).normalized(); u2 = s.cross(a); ring = []
        for j in range(NU):
            g = 2 * math.pi * j / NU; d = s * math.cos(g) + u2 * math.sin(g) * (1 if math.sin(g) > 0 or not half else .4); ring.append(b.verts.new(p + d * r * q * (1 + .06 * K.fb(p + d * .05, 14, 3))))
        rings.append(ring)
    for a, c in zip(rings, rings[1:]):
        for j in range(NU): b.faces.new((a[j], a[(j + 1) % NU], c[(j + 1) % NU], c[j]))
    b.faces.new(rings[0]); b.faces.new(rings[-1][::-1])
    return K.mesh_obj(b, name, mat)


def pans(k, M, x, a0, a1):          # 板瓦：凹的瓦片，一片壓一片，下緣一道一道看得到
    t0 = max(0, (abs(x) + .05 - a0) / (a1 - a0)); ln = 1.02 - t0
    if ln < .08: return
    ns = max(1, round(ln * 11))
    for q in range(ns):
        a, c = t0 + ln * q / ns - (.025 if q else 0), t0 + ln * (q + 1) / ns
        b = bmesh.new(); g = []; NU, NV = 6, 5
        for j in range(NV + 1):
            for i in range(NU + 1):
                u = i / NU * 2 - 1; t = min(1.02, a + (c - a) * j / NV); p = rs(k, x + u * .05, t); p.z += .004 - .012 * (1 - u * u) + .006 * j / NV + R.uniform(-.001, .001); g.append(b.verts.new(p))
        for j in range(NV):
            for i in range(NU): b.faces.new((g[j * (NU + 1) + i], g[j * (NU + 1) + i + 1], g[(j + 1) * (NU + 1) + i + 1], g[(j + 1) * (NU + 1) + i]))
        o = K.mesh_obj(b, 'ST01_TilePan', TL); o.matrix_world = M; m_ = o.modifiers.new('s', 'SOLIDIFY'); m_.thickness = .009; m_.offset = -1
        K.set_tv(o, [1.0 if R.random() < .04 else R.random() * .8] * len(o.data.vertices))


for k in range(4):
    M = Matrix.Rotation(k * math.pi / 2, 4, 'Z'); a0, a1 = (X0, X1) if k % 2 == 0 else (Y0, Y1)
    b = bmesh.new(); top, bot = [], []; NXX, NT = 56, 18
    for t in range(NT + 1):
        for i in range(NXX + 1):
            hw = a0 + (a1 - a0) * t / NT; x = -hw + 2 * hw * i / NXX; p = rs(k, x, t / NT); p.z += .006 * K.fb(p, 9, 3); top.append(b.verts.new(p)); bot.append(b.verts.new(p - Vector((0, 0, .07))))
    WW = NXX + 1
    for t in range(NT):
        for i in range(NXX): b.faces.new((top[t * WW + i], top[t * WW + i + 1], top[(t + 1) * WW + i + 1], top[(t + 1) * WW + i])); b.faces.new((bot[t * WW + i], bot[(t + 1) * WW + i], bot[(t + 1) * WW + i + 1], bot[t * WW + i + 1]))
    for i in range(NXX): b.faces.new((top[NT * WW + i], top[NT * WW + i + 1], bot[NT * WW + i + 1], bot[NT * WW + i]))
    o = K.mesh_obj(b, 'ST01_RoofBoard', TL); o.matrix_world = M; K.set_tv(o, [.25] * len(o.data.vertices))
    SP = .105; n_ = int(2 * a1 / SP); xs = [-a1 + SP / 2 + (2 * a1 - SP) * i / (n_ - 1) for i in range(n_)]   # r4：瓦小而密（r3 .15 間距、半徑 .048 太粗太稀）
    for xa, xb in zip(xs, xs[1:]): pans(k, M, (xa + xb) / 2, a0, a1)
    for x in xs:                       # 筒瓦一節壓一節；有幾片破掉、偏褐
        t0 = max(0, (abs(x) + .06 - a0) / (a1 - a0)); ln = 1.02 - t0
        if ln < .08: continue
        ns = max(1, round(ln * 9))
        for q in range(ns):
            if R.random() < .04: continue
            a, c = t0 + ln * q / ns - (.02 if q else 0), t0 + ln * (q + 1) / ns; jx = R.uniform(-.006, .006); kk = R.uniform(.92, 1.08)
            P = [(rs(k, x + jx, min(1.02, a + (c - a) * i / 5)) + Vector((0, 0, .006 + .010 * i / 5)), Vector((0, -.3, 1)), kk * (.92 + .12 * i / 5)) for i in range(6)]
            o = tube(P, .034, 'ST01_TileRoll', TL); o.matrix_world = M; v_ = R.random(); K.set_tv(o, [1.0 if R.random() < .05 else v_ * .85] * len(o.data.vertices))
    P = []                              # 角脊：尾端捲起
    for i in range(17):
        t = i / 16 * 1.05; hw = a0 + (a1 - a0) * min(t, 1.0) + (a1 - a0) * max(0, t - 1); hd = (Y0 + (Y1 - Y0) * min(t, 1) if k % 2 == 0 else X0 + (X1 - X0) * min(t, 1)) + max(0, t - 1) * .6
        p = rs(k, hw, min(t, 1)); p.y = -hd; p.x = hw; p.z += .03 + (.07 * ((t - .82) / .23) ** 1.7 if t > .82 else 0); P.append((p, Vector((0, 0, 1)), (1 - .1 * t) * (1 if t < .95 else .8 if i < 15 else .5 if i < 16 else .25)))
    o = tube(P, .058, 'ST01_Hip', TL, 14, False); o.matrix_world = M; K.set_tv(o, [.4] * len(o.data.vertices))
# 正脊
P = [(Vector((x, 0, ZR + HR + .03)), Vector((0, 0, 1)), 1) for x in (-X0 - .03, -X0 / 2, 0, X0 / 2, X0 + .03)]
o = tube(P, .07, 'ST01_Ridge', TL, 14, False); K.set_tv(o, [.4] * len(o.data.vertices))


def lathe(name, prof, mat, NU=48, rough=.010):
    b = bmesh.new(); rings = []
    for r, zz in prof: rings.append([b.verts.new((math.cos(6.28318 * j / NU) * r, math.sin(6.28318 * j / NU) * r, zz)) for j in range(NU)])
    for a, c in zip(rings, rings[1:]):
        for j in range(NU): b.faces.new((a[j], a[(j + 1) % NU], c[(j + 1) % NU], c[j]))
    b.faces.new(rings[-1]); b.faces.new(rings[0][::-1])
    for v in b.verts:
        d = Vector((v.co.x, v.co.y, 0)); v.co += (d.normalized() if d.length > 1e-4 else Vector((0, 0, 1))) * rough * K.fb(v.co, 8, 3)
    return K.mesh_obj(b, name, mat)


# 寶珠
z2 = ZR + HR + .06
pf = [(.13, z2), (.15, z2 + .03), (.12, z2 + .07), (.09, z2 + .08)] + [(.12 * max(.05, math.sin(math.pi * (.2 + .8 * i / 16))) ** .6, z2 + .08 + .2 * i / 16) for i in range(1, 17)]
lathe('ST01_Finial', pf, ST2, 48, .008)

# ---- 6. 龕裡的神石、祈願條 ----
o = K.rock('ST01_DeityStone', (.34, .25, .24), DS, 7, .95, 6, .2, 5); o.location = (-.02, YF + .27, NZ0 + .015 + .11); o.rotation_euler.z = .25
PA = flat('ST_Paper', (.62, .58, .48), .9, (.40, .33, .22), 18)
b = bmesh.new(); q = [b.verts.new(v) for v in ((-.055, -.035, 0), (.055, -.035, 0), (.055, .035, 0), (-.055, .035, 0))]; b.faces.new(q)
o = K.mesh_obj(b, 'ST01_WishSlip', PA); o.location = (.12, YF + .20, NZ0 + .018); o.rotation_euler = (.0, -.08, -.5)

# ---- 7. 紅布：搭在龕楣，中間兜下、兩邊垂、下緣破 ----
CL = bpy.data.materials.new('ST_RedCloth'); N, L, B = K.nodes(CL)      # r5：深紅舊布、兩端釘住、中間兜下、兩邊垂尾（r4 是一片平板＋規則尖齒）
c = K.ramp(N, L, K.nz(N, L, 9, 6, .7), [(.3, (.055, .006, .005)), (.7, (.15, .016, .012))]); c = K.mix(N, L, K.mask(N, L, K.nz(N, L, 2.5, 4, .6), .6, .8), c, (.16, .07, .055))
c = K.mix(N, L, .8, c, K.ramp(N, L, K.nz(N, L, 60, 4, .6), [(.3, (.8, .8, .8)), (.7, (1.1, 1.1, 1.1))]), 'MULTIPLY')
L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95
b = bmesh.new(); NU_, NV_ = 56, 22; vs = []; HW_ = .33
def sst(a, b_, x): t = min(1, max(0, (x - a) / (b_ - a))); return t * t * (3 - 2 * t)
for j in range(NV_ + 1):
    for i in range(NU_ + 1):
        x = -HW_ + 2 * HW_ * i / NU_; ax = abs(x) / HW_; v = j / NV_
        top = NZ1 + .045 - .035 * (1 - ax * ax)
        ln = .085 + .015 * (1 - ax) + .27 * sst(.74, .98, ax) + .02 * K.fb((x * 4, 0, 3), 3, 2) * v
        ln += .018 * K.fb((x * 22, 0, 7), 1, 2)          # 破邊：不規則
        z = top - ln * v
        y = YF - .015 - .045 * (1 - ax * ax) * v * (1 - sst(.74, .9, ax)) - .008 * math.sin(x * 31 + 2) * v - .012 * sst(.8, 1, ax) * math.sin(v * 5)
        vs.append(b.verts.new((x, y, z)))
for j in range(NV_):
    for i in range(NU_): b.faces.new((vs[j * (NU_ + 1) + i], vs[j * (NU_ + 1) + i + 1], vs[(j + 1) * (NU_ + 1) + i + 1], vs[(j + 1) * (NU_ + 1) + i]))
o = K.mesh_obj(b, 'ST01_Cloth', CL); m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = .003

# ---- 8. 香爐、香、灰、陶杯 ----
ZA = .83; YA = YF - .19
lathe('ST01_Censer', [(.075, ZA), (.10, ZA + .01), (.118, ZA + .05), (.12, ZA + .09), (.112, ZA + .12), (.125, ZA + .135), (.118, ZA + .145), (.10, ZA + .14)], ST, 48, .004).location = (0, YA, 0)
ASH = flat('ST_Ash', (.13, .125, .115), .95, (.24, .23, .21), 60)
lathe('ST01_Ash', [(.001, ZA + .128), (.10, ZA + .128), (.10, ZA + .132), (.001, ZA + .136)], ASH, 32, .002).location = (0, YA, 0)
INR = flat('ST_IncenseNew', (.42, .04, .03), .7); INO = flat('ST_IncenseOld', (.16, .05, .03), .8, (.07, .05, .04), 40); EMB = flat('ST_Burnt', (.05, .045, .04), .9)


def stick(x, y, z, h, mat, tilt):
    o = lathe('ST01_Incense', [(.0028, 0), (.0028, h)], mat, 6, 0); o.location = (x, y, z); o.rotation_euler = tilt; return o


for i in range(7):        # 新香：紅色、長，頂端燒黑
    a = R.uniform(0, 6.28); r = R.uniform(0, .05); tl = (R.uniform(-.12, .12), R.uniform(-.12, .12), 0); h = R.uniform(.20, .30)
    o = stick(r * math.cos(a), YA + r * math.sin(a), ZA + .10, h, INR, tl); t_ = stick(0, 0, 0, .014, EMB, (0, 0, 0)); t_.parent = o; t_.location = (0, 0, h - .004); t_.scale = (1.15, 1.15, 1)   # r6：只有頂端燒黑
for i in range(34):       # 舊香頭：短、褐
    a = R.uniform(0, 6.28); r = R.uniform(0, .09); stick(r * math.cos(a), YA + r * math.sin(a), ZA + .11, R.uniform(.03, .09), INO, (R.uniform(-.25, .25), R.uniform(-.25, .25), 0))
for i in range(9):        # 灑在供桌上的灰
    o = lathe('ST01_AshSpill', [(.001, 0), (R.uniform(.008, .022), 0), (.001, .002)], ASH, 16, .004); o.location = (R.uniform(-.3, .3), YA + R.uniform(-.12, .1), ZA + .001)
CLAY = flat('ST_Clay', (.30, .12, .05), .6, (.42, .20, .09), 25)
for s in (-1, 1):
    o = lathe('ST01_Cup', [(.026, 0), (.032, .006), (.044, .040), (.046, .046), (.040, .046), (.035, .012), (.001, .010)], CLAY, 32, .0015); o.location = (s * .23, YA + .03, ZA)

dg = bpy.context.evaluated_depsgraph_get(); TRIS = sum(sum(len(f.vertices) - 2 for f in o.evaluated_get(dg).data.polygons) for o in bpy.data.objects if o.type == 'MESH')
print('TRIS', TRIS, 'TOP', round(z2 + .28, 2))
if 'save' in AV: bpy.ops.wm.save_as_mainfile(filepath=OUT + 'ST01_EarthShrine_v001.blend', compress=True)
if 'render' in AV:
    bpy.ops.mesh.primitive_plane_add(size=60); g = bpy.data.materials.new('g'); g.use_nodes = True; next(n for n in g.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.17, .145, .10, 1); bpy.context.object.data.materials.append(g)
    bpy.ops.mesh.primitive_cylinder_add(radius=.18, depth=1.75, location=(1.35, .2, .875)); pm = bpy.data.materials.new('p'); bpy.context.object.data.materials.append(pm)
    sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.62, .76, .95, 1); bg.inputs[1].default_value = 1.0
    bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 4.5; s.data.color = (1, .95, .86); s.data.angle = .012; s.rotation_euler = (math.radians(50), 0, math.radians(-30))
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 96; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for x in p.devices: x.use = True
    sc.cycles.device = 'GPU'; bpy.ops.object.camera_add(); c = bpy.context.object; sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = 1000, 1300
    for nm, loc, tg, ln in (('front', (0, -6.2, 1.3), (0, 0, 1.22), 40), ('side', (5.6, -2.6, 1.5), (0, 0, 1.22), 40), ('back', (-1.5, 6.0, 1.4), (0, 0, 1.22), 40), ('close', (-.35, -2.2, 1.2), (0, YF, 1.0), 38)):
        c.location = loc; c.data.lens = ln; c.rotation_euler = (Vector(tg) - c.location).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = OUT + f'ST01_r7_{nm}.png'; bpy.ops.render.render(write_still=True)
print('ST01 DONE')
