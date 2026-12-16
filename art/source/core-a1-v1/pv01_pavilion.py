# PV01 六角茶亭（照 view_X3_v001）：石台基＋三級石階、六根粗木柱（石柱礎）、柱頂一圈額枋、柱間木長凳、六角攢尖瓦頂（六條戧脊、角端起翹、寶頂）
#   blender -b --factory-startup -P pv01_pavilion.py -- [quick] [all] [save]
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, noise

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
QUICK = 'quick' in argv
VER = 'v001'
OUT = 'D:/chengtian/4-素材與快取/a1-scene/pv01/'
os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
R = random.Random(61)
exec(open('D:/chengtian/4-素材與快取/a1-scene/qx_house_lib.py', encoding='utf-8').read())
load_lib(globals(), seed=61)

RP = 2.1            # 柱圈半徑（到柱中心）
PH = .45            # 台基高
CH = 2.75           # 柱高（台面以上）
RE = 3.05           # 簷口半徑（角）
EZ = PH + CH + .15  # 簷口高
AZ = EZ + 1.75      # 攢尖頂高
UP = .32            # 角端起翹
ANG = [math.pi / 6 + k * math.pi / 3 for k in range(6)]


def hexpt(r, a, z=0):
    return Vector((r * math.cos(a), r * math.sin(a), z))


# ---- 台基：六角石台（外圈石條＋頂面石板）、前方三級石階 ----
bm = bmesh.new(); tvs = []
RB = RP + .75
for k in range(6):
    a0, a1 = ANG[k], ANG[(k + 1) % 6]
    p0, p1 = hexpt(RB, a0), hexpt(RB, a1)
    n = 4
    for i in range(n):
        q0 = p0.lerp(p1, i / n); q1 = p0.lerp(p1, (i + 1) / n)
        c = (q0 + q1) / 2; d = q1 - q0
        m = Matrix.Translation((c.x, c.y, PH / 2)) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, 'Z') @ Matrix.Diagonal((d.length - .03, .3, PH, 1))
        bmesh.ops.create_cube(bm, size=1, matrix=m); tvs.extend([R.random()] * 8)
o = from_bm(bm, 'PV01_BaseRim', M_ST)
bv = o.modifiers.new('bv', 'BEVEL'); bv.width = .03; bv.segments = 2; bv.limit_method = 'NONE'
at = o.data.attributes.new('tv', 'FLOAT', 'POINT')
for i in range(len(o.data.vertices)):
    at.data[i].value = tvs[i]
bm = bmesh.new()
cen = bm.verts.new((0, 0, PH)); ring = [bm.verts.new(hexpt(RB - .15, a, PH)) for a in ANG]
for k in range(6):
    bm.faces.new((cen, ring[k], ring[(k + 1) % 6]))
o = from_bm(bm, 'PV01_BaseTop', M_ST); set_attr(o, 'tv', lambda co: .45 + .3 * noise.noise(co * 2))
o.modifiers.new('s', 'SOLIDIFY').thickness = .1
amid = (ANG[4] + ANG[5]) / 2   # 前方（-Y）那一邊
fwd = Vector((math.cos(amid), math.sin(amid), 0))
for k in range(3):
    c = fwd * (RB * math.cos(math.pi / 6) + .2 + (2 - k) * .3)
    box('PV01_Step', (c.x, c.y, (k + 1) * PH / 3 - PH / 6), (1.6 - k * .1, .32, PH / 3 * (k + 1)), M_ST, (0, 0, amid + math.pi / 2), .03)
    set_attr(ALL[-1], 'tv', lambda co: .5)

# ---- 柱、柱礎、額枋、雀替（斜撐）----
for k, a in enumerate(ANG):
    p = hexpt(RP, a)
    box('PV01_Plinth', (p.x, p.y, PH + .14), (.42, .42, .28), M_ST, bev=.03); set_attr(ALL[-1], 'tv', lambda co: .55)
    cyl('PV01_Post', (p.x, p.y, PH + .28), (p.x, p.y, PH + CH), .13, M_WD, 12)
for k in range(6):
    a0, a1 = ANG[k], ANG[(k + 1) % 6]
    p0, p1 = hexpt(RP, a0, PH + CH - .1), hexpt(RP, a1, PH + CH - .1)
    d = p1 - p0
    box('PV01_Beam', ((p0 + p1) / 2), (d.length + .3, .16, .24), M_WD2, (0, 0, math.atan2(d.y, d.x)), .015)
    box('PV01_Beam2', ((p0 + p1) / 2) - Vector((0, 0, .38)), (d.length - .2, .1, .1), M_WD, (0, 0, math.atan2(d.y, d.x)), .01)
    for t, s_ in ((.12, 1), (.88, -1)):   # 雀替
        q = p0.lerp(p1, t)
        cyl('PV01_Brace', q - Vector((0, 0, .5)), q + d.normalized() * (.35 * s_) - Vector((0, 0, .12)), .035, M_WD, 6)
    # 長凳（前方那邊留空當入口）
    if abs(((a0 + a1) / 2) - amid) > .1:
        q0, q1 = hexpt(RP - .05, a0, 0).lerp(hexpt(RP - .05, a1, 0), .2), hexpt(RP - .05, a0, 0).lerp(hexpt(RP - .05, a1, 0), .8)
        c = (q0 + q1) / 2; dd = q1 - q0
        box('PV01_Bench', (c.x, c.y, PH + .45), (dd.length, .32, .06), M_WD, (0, 0, math.atan2(dd.y, dd.x)), .01)
        for t in (.1, .9):
            q = q0.lerp(q1, t)
            box('PV01_BenchLeg', (q.x, q.y, PH + .22), (.06, .26, .44), M_WD, (0, 0, math.atan2(dd.y, dd.x)))

# ---- 屋頂：六片三角坡，每片有板瓦底＋一壟壟筒瓦（筒瓦長度被兩條戧脊夾住），簷角起翹 ----
APEX = Vector((0, 0, AZ))


def corner(a):
    return hexpt(RE, a, EZ + UP)


def eave_pt(a0, a1, t):
    # 簷口線：兩角起翹、中間低
    p = hexpt(RE, a0).lerp(hexpt(RE, a1), t)
    p.z = EZ + UP * (abs(2 * t - 1) ** 2.2)
    return p


for k in range(6):
    a0, a1 = ANG[k], ANG[(k + 1) % 6]
    # 板瓦底面：三角片，細分
    bmp = bmesh.new(); NU, NV = 18, 10
    G = []
    for j in range(NV + 1):
        v = j / NV; row = []
        for i in range(NU + 1):
            t = i / NU
            e = eave_pt(a0, a1, t)
            p = APEX.lerp(e, v)
            p.z -= .18 * math.sin(math.pi * v) * (1 - abs(2 * t - 1) * .5)   # 凹曲面
            row.append(bmp.verts.new(p))
        G.append(row)
    for j in range(NV):
        for i in range(NU):
            bmp.faces.new((G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]))
    op = from_bm(bmp, f'PV01_RoofPan{k}', M_TL); op.modifiers.new('s', 'SOLIDIFY').thickness = .04
    set_attr(op, 'tv', lambda co: .35); set_attr(op, 'moss', lambda co: 0)
    # 筒瓦：沿簷口每 0.26 m 一壟，往頂點方向，到戧脊就停
    bmt = bmesh.new(); tv_, ms_ = [], []
    n = int(hexpt(RE, a0).to_2d().length * 2 * math.sin(math.pi / 6) / .26)
    for i in range(1, n):
        t = i / n
        e = eave_pt(a0, a1, t)
        vmax = 1 - abs(2 * t - 1) * .985   # 越靠角越短（被戧脊夾住）
        seg = 12; rg = 5; rows = []
        tk = R.random(); mk = 1.0 if R.random() < .1 else 0.0
        for j in range(seg + 1):
            v = 1 - vmax * j / seg   # 從簷口往上
            p = APEX.lerp(e, v); p.z -= .18 * math.sin(math.pi * v) * (1 - abs(2 * t - 1) * .5)
            dside = (hexpt(1, a1) - hexpt(1, a0)).normalized()
            rr = .055 * (1 + .25 * max(0, math.cos(2 * math.pi * j / 3)) ** 8)
            rows.append([bmt.verts.new(p + dside * rr * math.cos(math.pi * q / (rg - 1)) + Vector((0, 0, rr * math.sin(math.pi * q / (rg - 1)) * .9 + .01))) for q in range(rg)])
            tv_.extend([tk] * rg); ms_.extend([mk if j > 3 else 0] * rg)
        for j in range(seg):
            for q in range(rg - 1):
                bmt.faces.new((rows[j][q], rows[j][q + 1], rows[j + 1][q + 1], rows[j + 1][q]))
        bmt.faces.new(rows[0])
    ot = from_bm(bmt, f'PV01_RoofTube{k}', M_TL)
    a1_ = ot.data.attributes.new('tv', 'FLOAT', 'POINT'); a2_ = ot.data.attributes.new('moss', 'FLOAT', 'POINT')
    for i in range(len(ot.data.vertices)):
        a1_.data[i].value = tv_[i]; a2_.data[i].value = ms_[i]
    for pgn in ot.data.polygons:
        pgn.use_smooth = True
    # 簷口封檐板
    for i in range(10):
        p0, p1 = eave_pt(a0, a1, i / 10), eave_pt(a0, a1, (i + 1) / 10)
        cyl('PV01_Fascia', p0 - Vector((0, 0, .08)), p1 - Vector((0, 0, .08)), .06, M_WD2, 6)
# 戧脊：從頂點到每個角，疊瓦＋角端翹起的鳥頭
for k, a in enumerate(ANG):
    c = corner(a)
    pts = [APEX.lerp(c, t) for t in [i / 14 for i in range(15)]]
    for i in range(14):
        p0, p1 = pts[i].copy(), pts[i + 1].copy()
        sag = .18 * math.sin(math.pi * (i + .5) / 14) * .6
        p0.z -= .18 * math.sin(math.pi * i / 14) * .6; p1.z -= .18 * math.sin(math.pi * (i + 1) / 14) * .6
        cyl('PV01_Hip', p0 + Vector((0, 0, .12)), p1 + Vector((0, 0, .12)), .11, M_TL, 8)
    out = hexpt(1, a)
    cyl('PV01_HipEnd', c + Vector((0, 0, .1)), c + out * .45 + Vector((0, 0, .42)), .09, M_TL, 8, .05)
    cyl('PV01_HipEnd2', c + out * .42 + Vector((0, 0, .4)), c + out * .5 + Vector((0, 0, .58)), .05, M_TL, 8, .02)
for o in ALL[-50:]:
    if o.name.startswith('PV01_Hip') and o.data.attributes.get('tv') is None:
        set_attr(o, 'tv', lambda co: .25); set_attr(o, 'moss', lambda co: 0)
# 寶頂
lathe('PV01_Finial', [(.0, 0), (.28, .0), (.3, .12), (.18, .2), (.22, .32), (.16, .5), (.08, .62), (.0, .7)], (0, 0, AZ - .05), M_TL, 16)
set_attr(ALL[-1], 'tv', lambda co: .3); set_attr(ALL[-1], 'moss', lambda co: 0)
for o in ALL:
    if o.type == 'MESH' and o.data.materials and o.data.materials[0] == M_TL:
        if o.data.attributes.get('tv') is None:
            set_attr(o, 'tv', lambda co: .3)
        if o.data.attributes.get('moss') is None:
            set_attr(o, 'moss', lambda co: 0)

# ---- 預覽 ----
tri = 0
dg = bpy.context.evaluated_depsgraph_get()
for o in ALL:
    if o.type == 'MESH':
        e = o.evaluated_get(dg); tri += sum(len(p.vertices) - 2 for p in e.data.polygons)
print('PV01 TRIS', tri)
bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object
sun.data.energy = 6.0; sun.data.color = (1, .74, .48); sun.data.angle = math.radians(1.5)
sun.rotation_euler = (math.radians(64), 0, math.radians(-35))
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.62, .66, .74, 1); bg.inputs['Strength'].default_value = .55
bpy.ops.mesh.primitive_plane_add(size=40); bpy.context.object.data.materials.append(mat_simple('PV01_Ground', [(.3, (.25, .22, .17)), (.7, (.36, .31, .23))], 2, .95, .2))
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
    sc.render.filepath = OUT + f'PV01_{VER}_{n}.png'
    bpy.ops.render.render(write_still=True)


shot('x3', (2.5, -12.5, 1.7), (0, 0, 2.3), 30)
if 'all' in argv:
    shot('high', (8, -8, 7), (0, 0, 2.5), 30)
if 'save' in argv:
    bpy.ops.wm.save_as_mainfile(filepath=OUT + f'PV01_HexPavilion_{VER}.blend')
print('PV01 DONE')
