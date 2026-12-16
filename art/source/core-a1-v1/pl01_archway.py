# PL01 村口木牌樓（12/17 核心組）：兩柱一間一樓；石夾柱＋前後戧柱、上下額枋夾花板、無字舊匾、五組斗栱、小瓦頂
#   blender -b --factory-startup -P pl01_archway.py -- [tag=v001] [quick] [save]      X＝跨路方向、−Y＝村外（正面）
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, noise
A1 = 'D:/chengtian/4-素材與快取/a1-scene/'; OUT = A1 + 'pl01/'
AV = sys.argv; TAG = next((a[4:] for a in AV if a.startswith('tag=')), 'v001'); QUICK = 'quick' in AV
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sys.path.insert(0, A1); sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
import house_roof as HR
R = random.Random(17); sc = bpy.context.scene; P = 'PL01_'
WARM = ((.028, .020, .014), (.094, .066, .044), (.185, .140, .100))       # 比門窗淺一點：露天風吹日曬的舊杉木
WX, WY, WZ = (K.old_wood('PL_Wood' + a, a, WARM) for a in 'XYZ')
BOARD = K.old_wood('PL_Board', 'X', K.WOOD_GREY); PLQ = K.old_wood('PL_Plaque', 'X', ((.030, .024, .018), (.085, .066, .047), (.17, .14, .105)))
ST = K.stone('PL_Stone', moss=.6)
def weather(m):      # 風化：大片深淺（朝天處曬灰）、離地 1.6 m 內受潮變深、柱腳泛青
    N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); src = B.inputs['Base Color'].links[0].from_socket
    P_ = N.new('ShaderNodeNewGeometry').outputs['Position']; sz = N.new('ShaderNodeSeparateXYZ'); L.new(P_, sz.inputs[0])
    src = K.mix(N, L, 1, src, K.ramp(N, L, K.nz(N, L, 1.3, 6, .65, None, P_), [(.34, (.68, .67, .66)), (.66, (1.30, 1.28, 1.25))]), 'MULTIPLY')
    h = K.mth(N, L, 'ADD', sz.outputs[2], K.mth(N, L, 'MULTIPLY', K.nz(N, L, 5, 5, .6, None, P_), .9)); src = K.mix(N, L, 1, src, K.ramp(N, L, K.mth(N, L, 'DIVIDE', h, 3.), [(.28, (.42, .43, .38)), (.72, (1, 1, 1))]), 'MULTIPLY')
    up = K.mask(N, L, K.normal_z(N, L), .35, .85); src = K.mix(N, L, K.mth(N, L, 'MULTIPLY', up, .45), src, (.20, .185, .16)); L.new(src, B.inputs['Base Color'])
for m in (WX, WY, WZ, BOARD, PLQ): weather(m); K.mossify(m, .35, .0, 0)
IRON = bpy.data.materials.new('PL_Iron'); N, L, B = K.nodes(IRON); L.new(K.ramp(N, L, K.nz(N, L, 22, 8, .7), [(.35, (.030, .024, .020)), (.6, (.075, .045, .028)), (.75, (.16, .075, .034))]), B.inputs['Base Color']); B.inputs['Metallic'].default_value = .55; B.inputs['Roughness'].default_value = .72
HW = 2.25                                     # 柱中心到路中心；淨寬約 4.1 m，車馬能過


def log(name, p0, p1, r0, r1, mat=WZ, seg=20, wob=1.0, caps=True):
    """圓木：local Z＝長邊（木紋跟著轉），斷面略不圓、沿長度微彎、有剝皮留下的長溝"""
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; Ln = d.length; n = max(5, int(Ln / .08)); sd = Vector((p0.x * 3.3, p0.y * 2.1 + 5, p0.z)); bm = bmesh.new(); rg = []
    for q in range(n + 1):
        t = q / n; r = r0 + (r1 - r0) * t; b = Vector((noise.noise(sd + Vector((t * 1.6, 0, 0))), noise.noise(sd + Vector((0, t * 1.6, 7))), 0)) * .022 * Ln * .4 * math.sin(math.pi * t) * wob; ring = []
        for i in range(seg):
            a = i / seg * 2 * math.pi; c, s = math.cos(a), math.sin(a)
            rr = r * (1 + wob * (.05 * noise.noise(sd + Vector((c * 1.3, s * 1.3, t * Ln * .7))) + .03 * noise.noise(sd + Vector((c * 5, s * 5, t * Ln * .5)))))
            ring.append(bm.verts.new((c * rr + b.x, s * rr + b.y, Ln * t)))
        rg.append(ring)
    for q in range(n):
        for i in range(seg): bm.faces.new((rg[q][i], rg[q][(i + 1) % seg], rg[q + 1][(i + 1) % seg], rg[q + 1][i]))
    if caps: bm.faces.new(rg[0][::-1]); bm.faces.new(rg[-1])
    o = K.mesh_obj(bm, P + name, mat); o.data.set_sharp_from_angle(angle=math.radians(45)); o.location = p0; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); return o


def extr(name, prof, th, mat, loc, rz=0., flip=1):
    """側面輪廓擠出厚度（雀替、栱、搏風、懸魚）：prof 在 XZ 平面"""
    bm = bmesh.new(); a = [bm.verts.new((x * flip, -th / 2, z)) for x, z in prof]; b = [bm.verts.new((x * flip, th / 2, z)) for x, z in prof]; n = len(prof)
    bm.faces.new(a); bm.faces.new(b[::-1])
    for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    o = K.mesh_obj(bm, P + name, mat, False); o.location = loc; o.rotation_euler.z = rz
    bv = o.modifiers.new('bv', 'BEVEL'); bv.width = .009; bv.segments = 2; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(40); return o


def hb(name, c, s, mat, rot=(0, 0, 0), wob=1.0): return K.hewn_box(P + name, c, s, mat, rot, wob)


# ---------------- 石座、夾柱石、柱、戧柱 ----------------
for sx in (-1, 1):
    x = sx * HW
    o = K.cut_stone(P + 'Slab', (1.12, 1.30, .30), ST, seed=3 + sx); o.location = (x, 0, .06)
    for sy in (-1, 1):      # 夾柱石：前後兩片把柱子夾住，頂端抹圓
        o = K.cut_stone(P + 'Clamp', (.60, .25, 1.16), ST, seed=10 + sx * 2 + sy); o.location = (x, sy * .292, .74)
        for v in o.data.vertices:
            e = max(0, v.co.z - .33) / .25; v.co.x *= 1 - .42 * min(1, e) ** 2.2; v.co.y -= sy * .05 * min(1, e) ** 2 if v.co.y * sy > 0 else 0
    for z in (.62, 1.06):      # 鐵箍
        for sy in (-1, 1): o = hb('Hoop', (x, sy * .435, z), (.66, .016, .060), IRON, wob=.2)
        for s2 in (-1, 1): o = hb('HoopS', (x + s2 * .325, 0, z), (.016, .88, .060), IRON, wob=.2)
        for s2 in (-1, 1):
            for sy in (-1, 1): log('Bolt', (x + s2 * .2, sy * .43, z), (x + s2 * .2, sy * .475, z), .021, .017, IRON, 8, 0)
    log('Post', (x, 0, .1), (x, 0, 4.52), .185, .160, WZ, 36)
    for sy in (-1, 1):      # 戧柱：腳踩在石墩上，頂端抵在柱身
        o = K.cut_stone(P + 'Foot', (.40, .44, .34), ST, seed=30 + sx * 2 + sy); o.location = (x, sy * 1.62, .10)
        log('Brace', (x, sy * 1.60, .20), (x, sy * .10, 2.86), .085, .070, WZ, 18)
        log('BracePeg', (x - .17, sy * .22, 2.66), (x + .17, sy * .22, 2.66), .018, .016, WZ, 8, 0)
        hb('BraceTie', (x, sy * .72, 1.52), (.07, .95, .10), WY)

# ---------------- 額枋（榫頭穿出柱外、木楔卡住）、花板、匾 ----------------
hb('BeamLow', (0, 0, 3.20), (5.36, .155, .26), WX); hb('BeamUp', (0, 0, 4.36), (5.56, .185, .32), WX)
for sx in (-1, 1):
    for z in (3.20, 4.36): hb('Wedge', (sx * (HW + .255), 0, z), (.045, .07, .44), WZ, (0, sx * .05, 0))
ZB, ZT = 3.335, 4.195; ZM = (ZB + ZT) / 2; H = ZT - ZB
for x in (-2.02, -1.0, 1.0, 2.02): hb('Stile', (x, 0, ZM), (.075, .09, H), WZ, wob=.5)
for a, b in ((-2.02, -1.0), (1.0, 2.02)):      # 兩側：方格套井字，舊了掉一兩根
    c = (a + b) / 2; w = b - a - .07
    for z in (ZB + .035, ZT - .035): hb('RailP', (c, 0, z), (w, .07, .055), WX, wob=.5)
    for k in range(1, 7):
        if a > 0 and k == 5: continue
        hb('LatV', (a + (b - a) * k / 7, .008, ZM), (.024, .034, H - .08), WZ, wob=.4)
    for k in range(1, 6): hb('LatH', (c, -.010, ZB + H * k / 6), (w, .032, .024), WX, wob=.4)
for k in range(6): hb('BackBoard', (0, .02, ZB + H * (k + .5) / 6), (1.94, .026, H / 6 - .006), BOARD, wob=.5)
# 無字匾：往前傾，厚框、灰白舊板，上面兩個鐵鉤
TL = math.radians(-13); MQ = Matrix.Translation((0, -.225, 3.80)) @ Matrix.Rotation(TL, 4, 'X')
for nm, c, s, m in [('PlqBoard%d' % k, (0, 0, -.21 + .14 * k), (1.72, .034, .137), PLQ) for k in range(4)] + [('PlqT', (0, -.012, .315), (1.96, .075, .09), WX), ('PlqB', (0, -.012, -.315), (1.96, .075, .09), WX)]:
    q = MQ @ Vector(c); hb(nm, q, s, m, (TL, 0, 0), .5)
for sx in (-1, 1):
    q = MQ @ Vector((sx * .905, -.012, 0)); hb('PlqS', q, (.09, .072, .56), K.bpy.data.materials['PL_WoodZ'], (TL, 0, 0), .5)
    log('Hook', (sx * .7, -.30, 4.15), (sx * .7, -.09, 4.27), .011, .011, IRON, 8, 0)

# ---------------- 雀替：額枋下、柱內側，雲頭曲線 ----------------
prof = [(0, 0), (.80, 0), (.80, -.055), (.72, -.075), (.66, -.12), (.575, -.125), (.52, -.10), (.47, -.15), (.43, -.215), (.345, -.225), (.29, -.195), (.245, -.255), (.215, -.335), (.13, -.36), (.08, -.43), (0, -.45)]
for sx in (-1, 1): extr('QueTi', prof, .075, WX, (sx * (HW - .155), 0, 3.075), 0, -sx)

# ---------------- 平板枋、五組斗栱 ----------------
hb('PlateB', (0, 0, 4.575), (5.36, .34, .105), WX)


def dou(x, y, z, w, h):      # 斗：上半方、下半往裡收
    bm = bmesh.new(); rs = []
    for k, (zz, q) in enumerate(((0, .70), (h * .30, .80), (h * .46, 1), (h, 1))): rs.append([bm.verts.new((a * w / 2 * q, b * w / 2 * q, zz)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for k in range(3):
        for i in range(4): bm.faces.new((rs[k][i], rs[k][(i + 1) % 4], rs[k + 1][(i + 1) % 4], rs[k + 1][i]))
    bm.faces.new(rs[0][::-1]); bm.faces.new(rs[-1]); o = K.mesh_obj(bm, P + 'Dou', WX, False); o.location = (x, y, z); o.rotation_euler.z = R.gauss(0, .02); bv = o.modifiers.new('bv', 'BEVEL'); bv.width = .008; bv.segments = 2


def gong(x, y, z, Ln, rz, mat):      # 栱：兩端下緣砍成圓弧
    h = .115; a = Ln / 2; pr = [(-a, h), (-a, h * .52), (-a + .035, h * .24), (-a + .085, h * .06), (-a + .14, 0), (a - .14, 0), (a - .085, h * .06), (a - .035, h * .24), (a, h * .52), (a, h)]
    extr('Gong', pr, .085, mat, (x, y, z), rz)


Z0 = 4.628
for x in (-HW, -HW / 2, 0, HW / 2, HW):
    dou(x, 0, Z0, .27, .17)
    gong(x, 0, Z0 + .10, .62, 0, WX); gong(x, 0, Z0 + .105, .78, math.pi / 2, WX)
    for dx, dy in ((-.25, 0), (.25, 0), (0, -.33), (0, .33), (0, 0)): dou(x + dx, dy, Z0 + .212, .135, .095)
    gong(x, 0, Z0 + .285, .84, 0, WX); gong(x, 0, Z0 + .290, 1.36, math.pi / 2, WX)
    for dx, dy in ((0, -.60), (0, .60)): dou(x + dx, dy, Z0 + .395, .135, .09)
    log('KingPost', (x, 0, Z0 + .39), (x, 0, 5.56), .075, .068, WZ, 14)
HX = 3.02
for y in (-.60, .60): log('Purlin', (-HX, y, 5.165), (HX, y, 5.165), .062, .058, WZ, 14, .5)
log('RidgePurlin', (-HX, 0, 5.60), (HX, 0, 5.60), .072, .068, WZ, 16, .5); hb('TieX', (0, 0, 5.02), (5.1, .075, .12), WX)

# ---------------- 屋頂：椽、望板、舊陶瓦（跟村裡房子同一套）、疊瓦脊、搏風、懸魚 ----------------
RZ, EZ, EY = 5.725, 5.045, 1.12            # 屋脊、簷口高、簷口出挑


def surf(x, t):      # t 0＝屋脊 1＝簷口；屋面微凹、兩端翹起
    up = .20 * max(0, abs(x) / HX) ** 4; return Vector((x, EY * t, RZ + (EZ - RZ) * t - .055 * math.sin(math.pi * min(1, t)) + up - .015 * noise.noise(Vector((x * .9, t, 3)))))


for s in (-1, 1):
    n = 26
    for k in range(n):
        x = -HX + .06 + (2 * HX - .12) * k / (n - 1); a, b = surf(x, .02), surf(x, 1.03); a.y *= s; b.y *= s; a.z -= .06; b.z -= .06; log('Rafter', a, b, .030, .028, WZ, 10, .6)
    for j in range(8):      # 望板：一條條橫釘
        t0, t1 = j / 8 * 1.0, (j + .93) / 8 * 1.0; bm = bmesh.new(); nx = 24; rows = []
        for t in (t0, t1):
            for dz in (-.022, 0):
                rows.append([bm.verts.new((lambda q: (q.x, q.y * s, q.z + dz))(surf(-HX + 2 * HX * i / nx, t))) for i in range(nx + 1)])
        a0, a1, b0, b1 = rows
        for i in range(nx):
            for u, v in ((a1, b1), (b0, a0), (a0, a1), (b1, b0)): bm.faces.new((u[i], u[i + 1], v[i + 1], v[i]))
        for i in (0, nx): bm.faces.new((a0[i], a1[i], b1[i], b0[i]))
        K.mesh_obj(bm, P + 'Deck', BOARD, False)
    hb('Fascia', (0, s * (EY + .015), EZ - .035), (2 * HX * .80, .028, .085), WX, wob=.4)
TT = math.hypot(EY, RZ - EZ); I = []; sc_ = .82; pt = .30 * sc_; nc = round(2 * HX / pt); pt = 2 * HX / nc; ex = HR.EXPO * sc_
for s in (-1, 1):
    nr = int((TT + .05) / ex) + 1
    for r in range(nr + 1):
        d = TT + .075 - r * ex
        if d < 0: break
        for c in range(nc + 1):
            for tub in (False, True):
                if not tub and c == nc: continue
                if r > 1 and tub and R.random() < .006: continue
                x = -HX + (c + (0 if tub else .5)) * pt + R.gauss(0, .005); t = (d + R.gauss(0, .007)) / TT
                f = lambda x_, t_: (lambda q: Vector((q.x, q.y * s, q.z)))(surf(x_, t_))
                p0, pu, px = f(x, t), f(x, t - .12), f(x + .15, t); Y = (pu - p0).normalized(); X = px - p0; X = (X - Y * X.dot(Y)).normalized(); Z = X.cross(Y)
                if Z.z < 0: X = -X; Z = -Z
                M3 = Matrix((X, Y, Z)).transposed() @ Matrix.Rotation(-.075 + R.gauss(0, .012), 3, 'X') @ Matrix.Rotation(R.gauss(0, .028), 3, 'Z') @ Matrix.Rotation(R.gauss(0, .03), 3, 'Y')
                pid = (R.randrange(12, 15) if tub else R.randrange(15, 17)) if r == 0 else (R.randrange(8) if tub else R.randrange(8, 12)); I.append((p0 + Z * (.075 if tub else .020), M3, sc_ * R.uniform(.97, 1.04), pid))
for sd, h, q_, tilt, ln in [(-.10, .03, .95, -.55, 1.), (.10, .03, .95, .55, 1.), (0, .10, .95, 0, 1.0), (0, .175, .85, 0, .985)]:
    st = .205 * q_; n = int(2 * HX * ln / st)
    for k in range(n + 1):
        a = -HX * ln + (k + .5) * 2 * HX * ln / (n + 1); sg = 1 if a < 0 else -1
        f = lambda a_: surf(a_, 0) + Vector((0, sd, .06 + h + .15 * max(0, (abs(a_) - HX * .78) / (HX * .22)) ** 2))
        p0, p1 = f(a), f(a + sg * .15); Y = (p1 - p0).normalized(); X = Y.cross(Vector((0, 0, 1))).normalized(); Z = X.cross(Y)
        M3 = Matrix((X, Y, Z)).transposed() @ Matrix.Rotation(tilt * (1 if X.y > 0 else -1) + R.gauss(0, .03), 3, 'Y') @ Matrix.Rotation(-.06 + R.gauss(0, .015), 3, 'X'); I.append((p0 - Y * .12, M3, q_, R.randrange(8)))
HR._inst(P + 'Tiles', I, HR._protos(), Matrix.Identity(4))
for sx in (-1, 1):      # 搏風板＋懸魚
    for s in (-1, 1):
        bm = bmesh.new(); up_, dn_ = [], []
        for j in range(9):
            q = surf(HX, j / 8 * 1.04); w = .20 - .05 * j / 8
            up_.append([bm.verts.new((sx * (HX + d), s * q.y, q.z + .005)) for d in (.0, .034)]); dn_.append([bm.verts.new((sx * (HX + d), s * q.y, q.z - w)) for d in (.0, .034)])
        for j in range(8):
            for k in (0, 1): bm.faces.new((up_[j][k], up_[j + 1][k], dn_[j + 1][k], dn_[j][k]))
            bm.faces.new((up_[j][0], up_[j + 1][0], up_[j + 1][1], up_[j][1])); bm.faces.new((dn_[j][0], dn_[j + 1][0], dn_[j + 1][1], dn_[j][1]))
        for j in (0, 8): bm.faces.new((up_[j][0], up_[j][1], dn_[j][1], dn_[j][0]))
        K.mesh_obj(bm, P + 'Barge', WY, False)
    fish = [(-.05, 0), (.05, 0), (.06, -.09), (.12, -.15), (.115, -.23), (.05, -.27), (.075, -.33), (.03, -.40), (0, -.44), (-.03, -.40), (-.075, -.33), (-.05, -.27), (-.115, -.23), (-.12, -.15), (-.06, -.09)]
    extr('Fish', fish, .032, WZ, (sx * (HX + .052), 0, surf(HX, 0).z - .12), math.pi / 2)

# ---------------- 預覽（村子白天光） ----------------
dg = bpy.context.evaluated_depsgraph_get(); tri = 0
for i in dg.object_instances:
    o = i.object
    if o.type == 'MESH': tri += sum(len(p.vertices) - 2 for p in o.data.polygons)
print('PL01 TRIS', tri, 'OBJ', len([o for o in sc.objects if o.name.startswith(P)]), flush=True)
if 'save' in AV: bpy.ops.wm.save_as_mainfile(filepath=OUT + f'PL01_Archway_{TAG}.blend', compress=True)
bpy.ops.mesh.primitive_plane_add(size=80); g = bpy.context.object; gm = bpy.data.materials.new('G'); N, L, B = K.nodes(gm); L.new(K.ramp(N, L, K.nz(N, L, 3, 10, .65), [(.35, (.13, .105, .07)), (.65, (.25, .205, .14))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95; g.data.materials.append(gm)
bpy.ops.mesh.primitive_cylinder_add(radius=.22, depth=1.75, location=(1.2, -1.0, .875)); hm = bpy.data.materials.new('H'); N, L, B = K.nodes(hm); B.inputs['Base Color'].default_value = (.7, .68, .62, 1); bpy.context.object.data.materials.append(hm)
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.46, .62, .86, 1); bg.inputs[1].default_value = 1.0
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(46), 0, math.radians(-32))); bpy.context.object.data.energy = 4.6; bpy.context.object.data.angle = math.radians(1.5)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 32 if QUICK else 96; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
for d in pr.devices: d.use = True
sc.cycles.device = 'GPU'
for n, loc, tgt, ln in (('front', (0, -11.5, 1.7), (0, 0, 2.9), 34), ('three', (-7.0, -8.2, 2.2), (0, 0, 2.9), 34), ('top', (-1.6, -4.6, 3.1), (-.9, 0, 4.35), 34), ('foot', (-4.3, -3.0, 1.5), (-2.25, 0, .9), 36)):
    bpy.ops.object.camera_add(location=loc); c = bpy.context.object; c.data.lens = ln; c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = 1200, 900; sc.render.filepath = OUT + f'PL01_{TAG}_{n}.png'; bpy.ops.render.render(write_still=True)
print('PL01 DONE')
