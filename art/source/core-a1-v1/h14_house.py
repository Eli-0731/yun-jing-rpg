# H14 村口左 菜園戶（照 view_E2_v001 左半）：山牆朝路的主屋＋右側門廊（小瓦頂、雙木門）＋開放瓜菜棚（瓦頂、布篷、南瓜）＋前面竹籬菜園
#   blender -b --factory-startup -P h14_house.py -- [quick] [all] [save]
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, noise

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
QUICK = 'quick' in argv
VER = 'v001'
OUT = 'D:/chengtian/4-素材與快取/a1-scene/h14/'
os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
R = random.Random(14)
exec(open('D:/chengtian/4-素材與快取/a1-scene/qx_house_lib.py', encoding='utf-8').read())
load_lib(globals(), seed=14)
_gb = next(n for n in M_GLOW.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
_gb.inputs['Base Color'].default_value = (.05, .03, .02, 1); _gb.inputs['Emission Strength'].default_value = .35

# 主屋：山牆朝前（-Y），x 寬 5.6、y 深 7
W, D = 5.6, 7.0
PL = .5
EAVE, RIDGE = 3.0, 4.9
TAN = (RIDGE - EAVE) / (W / 2)
SL_ANG = math.atan(TAN)
OVX, OVY = .5, .55
stone_course(-W / 2 - .05, W / 2 + .05, -D / 2 - .05, D / 2 + .05, 0, PL, 'H14_Plinth')
gable = [(-W / 2, PL), (W / 2, PL), (W / 2, EAVE), (0, RIDGE - .15), (-W / 2, EAVE)]
wall_slab('H14_Front', gable, -D / 2, 'y')
wall_slab('H14_Back', gable, D / 2 - .22, 'y')
wall_slab('H14_L', [(-D / 2, PL), (D / 2, PL), (D / 2, EAVE), (-D / 2, EAVE)], -W / 2, 'x')
wall_slab('H14_R', [(-D / 2, PL), (D / 2, PL), (D / 2, EAVE), (-D / 2, EAVE)], W / 2 - .22, 'x')
SLM = math.hypot(W / 2 + OVX, (W / 2 + OVX) * TAN)
for sgn in (-1, 1):
    tile_roof_plane((0, 0, RIDGE + .06), D + 2 * OVY, SLM, (sgn, 0, 0), math.degrees(SL_ANG), f'H14_Roof{"L" if sgn < 0 else "R"}', sag=.07)
ridge((0, -D / 2 - OVY, RIDGE), (0, D / 2 + OVY, RIDGE), RIDGE, 'H14_Ridge')
for yy in (-D / 2 - OVY + .03, D / 2 + OVY - .03):
    for sgn in (-1, 1):
        barge((0, yy, RIDGE + .02), (sgn * (W / 2 + OVX), yy, RIDGE - (W / 2 + OVX) * TAN + .02))
for k in range(4):   # 山牆下樑頭
    x = -W / 2 + W * (k + .5) / 4
    zz = EAVE + (RIDGE - EAVE) * (1 - abs(x) / (W / 2)) - .3
    cyl('H14_Purlin', (x, -D / 2 + .1, zz), (x, -D / 2 - .35, zz), .08, M_WD, 8)
lattice_window((-.4, -D / 2 - .02, 1.85), 1.0, 1.0, (0, -1, 0), 'H14_WinF', eave=False)
lattice_window((-W / 2 - .02, 1.0, 1.9), .6, .55, (-1, 0, 0), 'H14_WinL', eave=False)
box('H14_BackDoor', (.6, D / 2 + .02, PL + 1.0), (.9, .08, 2.0), M_WD2, bev=.01)
# 牆上掛：竹篩＋竹籃（掛在木釘上）
bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=.3, depth=.035, location=(1.35, -D / 2 - .06, 1.95), rotation=(math.pi / 2, 0, 0)); link(bpy.context.object, M_STRAW)
bpy.ops.mesh.primitive_torus_add(major_radius=.3, minor_radius=.018, major_segments=24, minor_segments=4, location=(1.35, -D / 2 - .07, 1.95), rotation=(math.pi / 2, 0, 0)); link(bpy.context.object, M_WD)
lathe('H14_HangBasket', [(.0, 0), (.14, .03), (.18, .2), (.19, .26)], (1.85, -D / 2 - .2, 1.3), M_STRAW, 16)
for (x, z0, z1) in ((1.35, 2.25, 2.6), (1.85, 1.56, 2.6)):
    cyl('H14_HangStr', (x, -D / 2 - .1 if x < 1.5 else -D / 2 - .2, z0), (x, -D / 2 - .05, z1), .005, M_STRAW, 4)

# 右側門廊：x 從主屋右牆到 +1.9 m，往後 2.8 m，前面比主屋退 0.4 m；小人字瓦頂（屋脊沿 y），雙木門＋石門框
GX0, GX1 = W / 2, W / 2 + 1.9
GY0, GY1 = -D / 2 + .4, -D / 2 + 3.2
GE, GR = 2.75, 3.6
stone_course(GX0, GX1, GY0 - .05, GY1, 0, PL, 'H14_GatePlinth')
wall_slab('H14_GateFront', [(GX0, PL), (GX1, PL), (GX1, GE), ((GX0 + GX1) / 2, GR - .12), (GX0, GE)], GY0, 'y')
wall_slab('H14_GateSide', [(GY0, PL), (GY1, PL), (GY1, GE), (GY0, GE)], GX1 - .22, 'x')
_gt = (GR - GE) / ((GX1 - GX0) / 2)
for sgn in (-1, 1):
    tile_roof_plane(((GX0 + GX1) / 2, (GY0 + GY1) / 2 - .2, GR + .06), GY1 - GY0 + .9, math.hypot((GX1 - GX0) / 2 + .35, ((GX1 - GX0) / 2 + .35) * _gt), (sgn, 0, 0), math.degrees(math.atan(_gt)), f'H14_GateRoof{sgn}', sag=.03)
ridge(((GX0 + GX1) / 2, GY0 - .65, GR), ((GX0 + GX1) / 2, GY1 + .25, GR), GR, 'H14_GRidge')
for sgn in (-1, 1):
    barge(((GX0 + GX1) / 2, GY0 - .62, GR + .02), ((GX0 + GX1) / 2 + sgn * ((GX1 - GX0) / 2 + .35), GY0 - .62, GR - ((GX1 - GX0) / 2 + .35) * _gt + .02))
DXC = (GX0 + GX1) / 2
for s_ in (-1, 1):
    box('H14_DoorLeaf', (DXC + s_ * .36, GY0 - .03, PL + 1.0), (.7, .08, 2.0), M_WD2, bev=.012)
    box('H14_DoorJamb', (DXC + s_ * .82, GY0 - .08, PL + 1.05), (.22, .18, 2.1), M_ST, bev=.03)
    set_attr(ALL[-1], 'tv', lambda co: .55)
    bpy.ops.mesh.primitive_torus_add(major_radius=.045, minor_radius=.008, major_segments=12, minor_segments=4, location=(DXC + s_ * .1, GY0 - .09, PL + 1.1), rotation=(math.pi / 2, 0, 0)); link(bpy.context.object, M_WD2)
box('H14_DoorLintel', (DXC, GY0 - .08, PL + 2.15), (1.9, .2, .22), M_WD, bev=.02)
box('H14_DoorStep', (DXC, GY0 - .35, PL / 2), (1.5, .45, PL), M_ST, bev=.03); set_attr(ALL[-1], 'tv', lambda co: .5)

# 開放瓜菜棚：門廊右邊，四根木柱、單坡瓦頂、前緣一片布篷、木台上擺南瓜和青菜、竹簍
SX0, SX1 = GX1 + .05, GX1 + 3.8
SY0, SY1 = -D / 2 + .6, -D / 2 + 3.0
for (x, y, h) in ((SX0 + .1, SY0, 2.35), (SX1, SY0, 2.35), (SX1, SY1, 2.75), (SX0 + .1, SY1, 2.75)):
    cyl('H14_ShedPost', (x, y, 0), (x + R.uniform(-.02, .02), y, h), .07, M_WD, 8)
cyl('H14_ShedBeamF', (SX0, SY0, 2.35), (SX1 + .1, SY0, 2.35), .07, M_WD, 8)
cyl('H14_ShedBeamB', (SX0, SY1, 2.75), (SX1 + .1, SY1, 2.75), .07, M_WD, 8)
tile_roof_plane(((SX0 + SX1) / 2, SY1 + .2, 2.92), SX1 - SX0 + .5, SY1 - SY0 + .85, (0, -1, 0), 17, 'H14_ShedRoof', sag=.04)
# 布篷：從前樑往外斜垂
bmc = bmesh.new(); gg = []
for j in range(9):
    row = []
    for i in range(21):
        u = i / 20; v = j / 8
        x = SX0 + .1 + (SX1 - SX0) * u
        y = SY0 - .05 - .75 * v
        z = 2.3 - .35 * v - .08 * math.sin(math.pi * u) * math.sin(math.pi * v * .9) - .03 * math.sin(u * 19)
        row.append(bmc.verts.new((x, y, z)))
    gg.append(row)
for j in range(8):
    for i in range(20):
        bmc.faces.new((gg[j][i], gg[j][i + 1], gg[j + 1][i + 1], gg[j + 1][i]))
_cl = mat_simple('H14_Awning', [(.3, (.55, .46, .32)), (.7, (.68, .58, .42))], 4, .95, .1)
obj_ = from_bm(bmc, 'H14_Awning', _cl)
obj_.modifiers.new('t', 'SOLIDIFY').thickness = .006
for s_ in (SX0 + .15, SX1 - .05):
    cyl('H14_AwnPole', (s_, SY0 - .8, 0), (s_, SY0 - .8, 1.95), .025, M_STRAW, 6)
# 木台＋南瓜＋青菜
TX0, TX1 = SX0 + .4, SX1 - .4
box('H14_Table', ((TX0 + TX1) / 2, SY0 + .55, .72), (TX1 - TX0, .8, .06), M_WD, bev=.01)
for x in (TX0 + .1, TX1 - .1):
    for y in (SY0 + .2, SY0 + .9):
        box('H14_TLeg', (x, y, .35), (.06, .06, .7), M_WD)
M_PUMP = mat_simple('H14_Pumpkin', [(.3, (.55, .22, .03)), (.7, (.75, .38, .06))], 10, .5, .3)
M_CAB = mat_simple('H14_Cabbage', [(.3, (.25, .40, .12)), (.7, (.45, .58, .25))], 8, .6, .3)
for k in range(9):
    x = TX0 + .25 + (k % 5) * (TX1 - TX0 - .5) / 4 + R.uniform(-.05, .05); y = SY0 + .35 + (k // 5) * .4
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=.16, location=(x, y, .9)); o = bpy.context.object
    o.scale = (1, 1, .72)
    for v in o.data.vertices:   # 南瓜的瓣
        a = math.atan2(v.co.y, v.co.x); v.co.x *= 1 - .07 * abs(math.cos(a * 4)); v.co.y *= 1 - .07 * abs(math.cos(a * 4))
    link(o, M_PUMP); [p.__setattr__('use_smooth', True) for p in o.data.polygons]
    cyl('H14_Stem', (x, y, 1.0), (x + .02, y, 1.06), .015, M_WD, 5)
for k in range(5):
    x = TX1 - .3 - k * .25; y = SY0 + .75
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=.15, location=(x, y, .9)); link(bpy.context.object, M_CAB)
lathe('H14_Basket1', [(.18, 0), (.24, .05), (.28, .38), (.3, .42)], (SX0 + .3, SY0 - .3, 0), M_STRAW, 18)
lathe('H14_Basket2', [(.15, 0), (.2, .04), (.24, .3), (.25, .33)], (SX1 - .4, SY0 - .2, 0), M_STRAW, 18)
lathe('H14_Basket3', [(.2, 0), (.26, .04), (.3, .26), (.31, .28)], (GX1 - .2, GY0 - .6, 0), M_STRAW, 18)
# 棚後竹籬
for k in range(int((SX1 - SX0) / .12)):
    x = SX0 + .06 + k * .12
    cyl('H14_ShedFence', (x, SY1 + .05, 0), (x, SY1 + .05, 1.5 + R.uniform(-.06, .06)), .025, M_STRAW, 6)
for z in (.4, 1.1):
    cyl('H14_ShedFenceRail', (SX0, SY1 + .02, z), (SX1, SY1 + .02, z), .02, M_STRAW, 6)

# 前面菜園：竹籬圍一塊（前、左、右三邊），裡面三排高麗菜、豆架（A 字竹架＋爬藤）
FX0, FX1, FY0, FY1 = -W / 2 - .4, W / 2 + .1, -D / 2 - 3.2, -D / 2 - .4


def fence(a, b):
    a, b = Vector(a), Vector(b); n = int((b - a).length / .9)
    for k in range(n + 1):
        p = a + (b - a) * k / n
        cyl('H14_FencePost', (p.x, p.y, 0), (p.x, p.y, 1.05 + R.uniform(-.05, .05)), .035, M_STRAW, 6)
    for z in (.35, .75):
        cyl('H14_FenceRail', (a.x, a.y, z), (b.x, b.y, z + R.uniform(-.03, .03)), .02, M_STRAW, 6)
    for k in range(int((b - a).length / .2)):   # 細竹條交叉
        p = a + (b - a) * (k + .5) / int((b - a).length / .2)
        cyl('H14_FenceSlat', (p.x, p.y, .1), (p.x, p.y, .85), .012, M_STRAW, 4)


fence((FX0, FY0, 0), (FX1, FY0, 0)); fence((FX0, FY0, 0), (FX0, FY1, 0)); fence((FX1, FY0, 0), (FX1, FY0 + 1.2, 0))
box('H14_Soil', ((FX0 + FX1) / 2, (FY0 + FY1) / 2, -.05), (FX1 - FX0 - .2, FY1 - FY0 - .2, .12), mat_simple('H14_Soil', [(.3, (.12, .08, .05)), (.7, (.2, .14, .09))], 6, .95, .4))
M_CABL = mat_simple('H14_CabLeaf', [(.3, (.20, .33, .10)), (.7, (.40, .52, .22))], 6, .55, .25)
for r_ in range(3):
    for c_ in range(7):
        x = FX0 + .55 + c_ * (FX1 - FX0 - 1.1) / 6 + R.uniform(-.06, .06); y = FY0 + .55 + r_ * .75
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=.16, location=(x, y, .12)); link(bpy.context.object, M_CABL)
        for q in range(6):   # 外葉
            a = q * 1.05 + R.uniform(-.2, .2)
            bmq = bmesh.new()
            c0 = Vector((x, y, .06)); dvec = Vector((math.cos(a), math.sin(a), .35)).normalized()
            side = Vector((-math.sin(a), math.cos(a), 0)) * .14
            vs = [bmq.verts.new(c0), bmq.verts.new(c0 + dvec * .2 + side), bmq.verts.new(c0 + dvec * .34 + Vector((0, 0, -.05))), bmq.verts.new(c0 + dvec * .2 - side)]
            bmq.faces.new(vs); from_bm(bmq, 'H14_CabOuter', M_CABL)
for k in range(3):   # 豆架
    x = FX0 + .4 + k * .5; y0_, y1_ = FY0 + 2.3, FY0 + .3
    for s_ in (-1, 1):
        cyl('H14_BeanPole', (x + s_ * .25, y0_, 0), (x, y0_ - .05, 1.8), .015, M_STRAW, 5)
        cyl('H14_BeanPole', (x + s_ * .25, y1_ + 1.2, 0), (x, y1_ + 1.15, 1.8), .015, M_STRAW, 5)
    cyl('H14_BeanTop', (x, y0_, 1.75), (x, y1_ + 1.1, 1.75), .015, M_STRAW, 5)
vine((FX0 + .4, FY0 + 2.3, 0), 3, 1.7, .4, 21)
vine((FX0 + .9, FY0 + 2.3, 0), 3, 1.6, .4, 22)

# 門口石路
for k in range(5):
    box('H14_PathStone', (DXC + R.uniform(-.2, .2), GY0 - .9 - k * .55, .02), (R.uniform(.5, .7), R.uniform(.35, .45), .06), M_ST, bev=.02)
    set_attr(ALL[-1], 'tv', lambda co: .5)

build_plaster()   # 12/01：灰泥殼（牆身是石頭，外層灰泥）
# ---- 檢查渲染 ----
tri = 0
dg = bpy.context.evaluated_depsgraph_get()
for o in ALL:
    if o.type == 'MESH':
        e = o.evaluated_get(dg); tri += sum(len(p.vertices) - 2 for p in e.data.polygons)
print('H14 TRIS', tri)
bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object
sun.data.energy = 6.5; sun.data.color = (1, .74, .48); sun.data.angle = math.radians(1.5)
sun.rotation_euler = (math.radians(64), 0, math.radians(30))
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.62, .66, .74, 1); bg.inputs['Strength'].default_value = .55
bpy.ops.mesh.primitive_plane_add(size=40); bpy.context.object.data.materials.append(mat_simple('H14_Ground', [(.3, (.25, .22, .17)), (.7, (.36, .31, .23))], 2, .95, .2))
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
    sc.render.filepath = OUT + f'H14_{VER}_{n}.png'
    bpy.ops.render.render(write_still=True)


shot('e2', (6.5, -15, 2.0), (1.6, -2, 2.0), 28)   # 跟 E2 類似：右前方看過去
if 'all' in argv:
    shot('front', (2.5, -17, 3.0), (2.5, 0, 2.4), 30)
    shot('right', (16, -2, 3.0), (2, -1, 2.0), 30)
    shot('back', (2, 16, 3.4), (2, 0, 2.4), 30)
    shot('left', (-15, -2, 3.2), (1, -1, 2.4), 30)
if 'save' in argv:
    bpy.ops.wm.save_as_mainfile(filepath=OUT + f'H14_GardenHouse_{VER}.blend')
print('H14 DONE')
