# BR01 青溪石拱橋（照 view_K1 / view_K3）：單孔半圓石拱（拱石一圈）、拱上石砌橋身、兩側踏步上下橋、木欄杆（方柱＋兩道扶手）、四角石墩、一頭木柱吊燈籠
#   跨度 6 m、拱高 2.4 m、橋面寬 2.4 m，橋沿 x 方向（兩端 x=±7.5 是岸），原點在橋中心、溪面高度 z=0
#   blender -b --factory-startup -P br01_bridge.py -- [quick] [all] [save]
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, noise

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
QUICK = 'quick' in argv
VER = 'v001'
OUT = 'D:/chengtian/4-素材與快取/a1-scene/br01/'
os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
R = random.Random(71)
exec(open('D:/chengtian/4-素材與快取/a1-scene/qx_house_lib.py', encoding='utf-8').read())
load_lib(globals(), seed=71)

SPAN, RISE, BW = 6.0, 2.4, 2.4      # 跨度、拱高、橋寬
RA = SPAN / 2                        # 半圓拱半徑（拱頂 = RA，比 RISE 高一點，下緣在水下）
ZB = RISE - RA                       # 拱圓心高度（負值：拱腳在水下）
DECK_TOP = RISE + .65                # 橋頂面
BANK = 7.6                           # 兩岸端點 x
BANK_Z = 1.0                         # 岸高（相對水面）


def stone_block(bm, center, size, rotm, tvs, tv):
    m = Matrix.Translation(center) @ rotm.to_4x4() @ Matrix.Diagonal((*size, 1))
    r = bmesh.ops.create_cube(bm, size=1, matrix=m)
    for v in r['verts']:
        v.co += Vector((R.uniform(-.015, .015), R.uniform(-.015, .015), R.uniform(-.015, .015)))
    tvs.extend([tv] * 8)


def finish(bm, name, tvs, bev=.035):
    o = from_bm(bm, name, M_ST)
    b = o.modifiers.new('bv', 'BEVEL'); b.width = bev; b.segments = 2; b.limit_method = 'NONE'
    at = o.data.attributes.new('tv', 'FLOAT', 'POINT')
    for i in range(len(o.data.vertices)):
        at.data[i].value = tvs[i]
    return o


# ---- 拱石（兩側面一圈，每塊楔形方向朝圓心）----
bm = bmesh.new(); tvs = []
NV = 21
for side in (-1, 1):
    for k in range(NV):
        a0 = math.pi * k / NV; a1 = math.pi * (k + 1) / NV; am = (a0 + a1) / 2
        r_mid = RA + .3
        c = Vector((-math.cos(am) * r_mid, side * (BW / 2 - .2), ZB + math.sin(am) * r_mid))
        if c.z < -.6:
            continue
        rot = Matrix.Rotation(am - math.pi / 2, 3, 'Y')
        stone_block(bm, c, (RA * math.pi / NV - .03, .42, .58), rot, tvs, R.random())
finish(bm, 'BR01_Voussoir', tvs)
# 拱腹（拱下面的弧形石面）
bm = bmesh.new()
for k in range(24):
    a0 = math.pi * k / 24; a1 = math.pi * (k + 1) / 24
    for j in range(4):
        y0, y1 = -BW / 2 + .3 + j * (BW - .6) / 4, -BW / 2 + .3 + (j + 1) * (BW - .6) / 4
        vs = [bm.verts.new((-math.cos(a) * RA, y, ZB + math.sin(a) * RA)) for a, y in ((a0, y0), (a1, y0), (a1, y1), (a0, y1))]
        bm.faces.new(vs)
o = from_bm(bm, 'BR01_Soffit', M_ST); set_attr(o, 'tv', lambda co: .3)

# ---- 拱上兩側石砌牆（spandrel）：一層層不規則石塊，從拱外緣砌到橋面下 ----
bm = bmesh.new(); tvs = []


def deck_z(x):   # 橋面高度：中間平、兩端往岸邊下降成踏步
    ax = abs(x)
    if ax < 1.6:
        return DECK_TOP
    t = min(1, (ax - 1.6) / (BANK - 1.6))
    return DECK_TOP + (BANK_Z - DECK_TOP) * t


for side in (-1, 1):
    z = -.4
    while z < DECK_TOP - .15:
        h = R.uniform(.22, .34)
        x = -BANK
        while x < BANK:
            ln = R.uniform(.35, .7)
            xc = x + ln / 2
            top = deck_z(xc) - .12
            r_out = RA + .62
            inside_arch = abs(xc) < r_out and (z + h / 2 - ZB) ** 2 + xc ** 2 < r_out ** 2
            if z + h / 2 < top and not inside_arch:
                stone_block(bm, Vector((xc, side * (BW / 2 - .2), z + h / 2)), (ln - .03, .4, h - .025), Matrix.Identity(3), tvs, R.random())
            x += ln
        z += h
# 橋墩基座（岸邊大石）
for sx in (-1, 1):
    for k in range(6):
        stone_block(bm, Vector((sx * (RA + .9 + R.uniform(0, 1.6)), R.uniform(-BW / 2, BW / 2), -.55 + R.uniform(0, .3))), (R.uniform(.6, 1.0), R.uniform(.5, .8), R.uniform(.5, .7)), Matrix.Rotation(R.uniform(-.3, .3), 3, 'Z'), tvs, R.random())
finish(bm, 'BR01_Spandrel', tvs, .04)
# 內部填實（看不到，擋住縫）
bm = bmesh.new()
prof = [(x, deck_z(x) - .1) for x in [-BANK + i * (2 * BANK) / 40 for i in range(41)]]
for side in (-1, 1):
    pass
fill = []
for x, zt in prof:
    zb = ZB + math.sqrt(max(0, (RA + .55) ** 2 - x * x)) if abs(x) < RA + .55 else -.4
    fill.append((x, zb, zt))
rows = []
for x, zb, zt in fill:
    rows.append([bm.verts.new((x, y, z)) for y, z in ((-BW / 2 + .3, zb), (BW / 2 - .3, zb), (BW / 2 - .3, zt), (-BW / 2 + .3, zt))])
for i in range(len(rows) - 1):
    for q in range(4):
        bm.faces.new((rows[i][q], rows[i][(q + 1) % 4], rows[i + 1][(q + 1) % 4], rows[i + 1][q]))
o = from_bm(bm, 'BR01_Fill', M_ST); set_attr(o, 'tv', lambda co: .25)

# ---- 橋面：中段平石板、兩端踏步（每級 0.15 m 高）----
bm = bmesh.new(); tvs = []
for sx in (-1, 1):
    n = int((DECK_TOP - BANK_Z) / .16)
    run = (BANK - 1.6) / n
    for k in range(n):
        x0 = 1.6 + k * run
        zt = DECK_TOP - k * .16 - (DECK_TOP - BANK_Z - n * .16) * 0
        for j in range(3):   # 每級三塊石條
            w = (BW - .5) / 3
            stone_block(bm, Vector((sx * (x0 + run / 2), -BW / 2 + .25 + w * (j + .5), zt - .1)), (run + .04, w - .03, .2), Matrix.Rotation(R.uniform(-.02, .02), 3, 'Z'), tvs, R.random())
for k in range(int(3.2 / .55)):   # 中段石板
    for j in range(3):
        w = (BW - .5) / 3
        stone_block(bm, Vector((-1.6 + .275 + k * .55, -BW / 2 + .25 + w * (j + .5), DECK_TOP - .08)), (.53, w - .03, .16), Matrix.Identity(3), tvs, R.random())
finish(bm, 'BR01_Deck', tvs, .03)

# ---- 木欄杆：方柱（每 1.1 m）、上下兩道扶手順著橋面起伏；四角石墩 ----
for side in (-1, 1):
    y = side * (BW / 2 - .12)
    xs = [-BANK + .5 + i * 1.1 for i in range(int((2 * BANK - 1) / 1.1) + 1)]
    for x in xs:
        z0 = deck_z(x)
        box('BR01_Post', (x, y, z0 + .5), (.13, .13, 1.0), M_WD, bev=.015)
        box('BR01_PostCap', (x, y, z0 + 1.03), (.16, .16, .06), M_WD2, bev=.01)
    for zz in (.42, .88):
        for i in range(len(xs) - 1):
            a = Vector((xs[i], y, deck_z(xs[i]) + zz)); b = Vector((xs[i + 1], y, deck_z(xs[i + 1]) + zz))
            cyl('BR01_Rail', a, b, .04, M_WD, 6)
    for sx in (-1, 1):   # 橋頭石墩
        box('BR01_Newel', (sx * (BANK + .1), y, BANK_Z + .45), (.4, .4, .9), M_ST, bev=.04); set_attr(ALL[-1], 'tv', lambda co: .5)
        box('BR01_NewelCap', (sx * (BANK + .1), y, BANK_Z + .95), (.5, .5, .1), M_ST, bev=.03); set_attr(ALL[-1], 'tv', lambda co: .35)

# ---- 橋頭木柱吊燈籠（一頭）----
LX, LY = -BANK - .9, BW / 2 + .5
cyl('BR01_LampPost', (LX, LY, BANK_Z), (LX, LY, BANK_Z + 3.4), .07, M_WD, 8)
box('BR01_LampArm', (LX + .35, LY, BANK_Z + 3.25), (.8, .08, .08), M_WD, bev=.01)
cyl('BR01_LampBrace', (LX, LY, BANK_Z + 2.85), (LX + .45, LY, BANK_Z + 3.22), .03, M_WD, 6)
cyl('BR01_LampStr', (LX + .65, LY, BANK_Z + 3.2), (LX + .65, LY, BANK_Z + 2.95), .006, M_STRAW, 4)
box('BR01_LampBody', (LX + .65, LY, BANK_Z + 2.75), (.26, .26, .34), M_GLOW, bev=.01)
for dx in (-.13, .13):
    for dy in (-.13, .13):
        box('BR01_LampFrame', (LX + .65 + dx, LY + dy, BANK_Z + 2.75), (.025, .025, .36), M_WD2)
box('BR01_LampTop', (LX + .65, LY, BANK_Z + 2.95), (.34, .34, .05), M_WD2, bev=.01)

# ---- 預覽用：溪水、兩岸 ----
M_WATER = bpy.data.materials.new('BR01_Water'); _n, _l, _b = nodes(M_WATER)
_b.inputs['Base Color'].default_value = (.08, .18, .17, 1); _b.inputs['Roughness'].default_value = .05; _b.inputs['Transmission Weight'].default_value = .3
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, -.05)); wo = bpy.context.object; wo.scale = (2 * RA + 1.5, 30, 1); wo.data.materials.append(M_WATER)
M_BANK = mat_simple('BR01_Bank', [(.3, (.20, .20, .12)), (.7, (.30, .28, .18))], 3, .95, .3)
for sx in (-1, 1):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(sx * (RA + .75 + 6), 0, BANK_Z / 2 - .3)); bo = bpy.context.object; bo.scale = (12, 30, BANK_Z + .6); bo.data.materials.append(M_BANK)

tri = 0
dg = bpy.context.evaluated_depsgraph_get()
for o in ALL:
    if o.type == 'MESH':
        e = o.evaluated_get(dg); tri += sum(len(p.vertices) - 2 for p in e.data.polygons)
print('BR01 TRIS', tri)
bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object
sun.data.energy = 6.0; sun.data.color = (1, .74, .48); sun.data.angle = math.radians(1.5)
sun.rotation_euler = (math.radians(66), 0, math.radians(-40))
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.62, .66, .74, 1); bg.inputs['Strength'].default_value = .55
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
    bpy.ops.object.camera_add(location=loc); c = bpy.context.object; c.data.lens = lens; c.data.clip_end = 500
    c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = OUT + f'BR01_{VER}_{n}.png'
    bpy.ops.render.render(write_still=True)


shot('k1', (-3, -16, 1.6), (0, 0, 1.8), 28)            # 側面（溪中下游看拱）
shot('k3', (12.5, 0, 2.8), (0, 0, 2.6), 28)            # 從一頭走上橋
if 'all' in argv:
    shot('top', (6, -10, 9), (0, 0, 1.5), 28)
if 'save' in argv:
    bpy.ops.wm.save_as_mainfile(filepath=OUT + f'BR01_StoneArchBridge_{VER}.blend')
print('BR01 DONE')
