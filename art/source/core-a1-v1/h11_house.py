# H11 民居巷 3 號：兩層院子屋（照 view_H3_v001）——長邊朝前、二樓木格窗＋推開的窗板、門上小瓦簷＋兩盞燈籠、石階、玉米掛桿、右山牆柴棚
#   blender -b --factory-startup -P h11_house.py -- [quick] [all] [save]
#   公尺、Z 上、正面朝 -Y，原點在底部中心
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, noise

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
QUICK = 'quick' in argv
VER = 'v001'
OUT = 'D:/chengtian/4-素材與快取/a1-scene/h11/'
os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
R = random.Random(11)
exec(open('D:/chengtian/4-素材與快取/a1-scene/qx_house_lib.py', encoding='utf-8').read())
load_lib(globals(), seed=11)

_gb = next(n for n in M_GLOW.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')   # 白天：窗裡是暗的，只有一點暖光
_gb.inputs['Base Color'].default_value = (.05, .03, .02, 1); _gb.inputs['Emission Strength'].default_value = .35
W, D = 9.6, 6.2
PL = .5
F1 = 3.0                 # 一樓高（樓板）
EAVE, RIDGE = 5.7, 7.5
OVX, OVY = .5, .8
TAN = (RIDGE - EAVE) / (D / 2)
SL_ANG = math.atan(TAN)

# ---- 石基、牆 ----
stone_course(-W / 2 - .05, W / 2 + .05, -D / 2 - .05, D / 2 + .05, 0, PL, 'H11_Plinth')
gab = [(-D / 2, PL), (D / 2, PL), (D / 2, EAVE), (0, RIDGE - .15), (-D / 2, EAVE)]
wall_slab('H11_GableL', gab, -W / 2, 'x')
wall_slab('H11_GableR', gab, W / 2 - .22, 'x')
wall_slab('H11_Front', [(-W / 2, PL), (W / 2, PL), (W / 2, EAVE), (-W / 2, EAVE)], -D / 2, 'y')
wall_slab('H11_Back', [(-W / 2, PL), (W / 2, PL), (W / 2, EAVE), (-W / 2, EAVE)], D / 2 - .22, 'y')
# 樓板線：一條木腰樑
box('H11_FloorBeam', (0, -D / 2 - .06, F1 + .1), (W + .1, .14, .16), M_WD2, bev=.01)

# ---- 屋頂 ----
SLM = math.hypot(D / 2 + OVY, (D / 2 + OVY) * TAN)
for sgn in (-1, 1):
    tile_roof_plane((0, 0, RIDGE + .06), W + 2 * OVX, SLM, (0, sgn, 0), math.degrees(SL_ANG), f'H11_Roof{"F" if sgn < 0 else "B"}', sag=.1)
ridge((-W / 2 - OVX, 0, RIDGE), (W / 2 + OVX, 0, RIDGE), RIDGE, 'H11_Ridge')
for xx in (-W / 2 - OVX + .03, W / 2 + OVX - .03):
    for sgn in (-1, 1):
        barge((xx, 0, RIDGE + .02), (xx, sgn * (D / 2 + OVY), RIDGE - (D / 2 + OVY) * TAN + .02))
# 簷下樑頭（正面一排 9 根）＋斜撐
for k in range(9):
    x = -W / 2 + W * (k + .5) / 9
    box('H11_BeamEnd', (x, -D / 2 - .36, EAVE - .66), (.15, .75, .17), M_WD2, bev=.015)
for x in (-W / 2 + .6, W / 2 - .6):
    a, b = Vector((x, -D / 2 - .02, EAVE - .9)), Vector((x, -D / 2 - .55, EAVE - .25))
    cyl('H11_Brace', a, b, .05, M_WD, 6)
# 煙囪（後左）
box('H11_Chimney', (-W / 2 + 1.3, D / 2 - .9, RIDGE - .6), (.6, .6, 2.2), M_ST, bev=.03); set_attr(ALL[-1], 'tv', lambda co: .45)
box('H11_ChimCap', (-W / 2 + 1.3, D / 2 - .9, RIDGE + .52), (.8, .8, .1), M_ST); set_attr(ALL[-1], 'tv', lambda co: .3)

# ---- 門：雙開木門、門框、門上小瓦簷（兩根斜撐）、兩盞竹燈籠、三級石階 ----
DXC = -2.2
box('H11_DoorL', (DXC - .4, -D / 2 - .03, PL + 1.1), (.78, .08, 2.2), M_WD2, bev=.012)
box('H11_DoorR', (DXC + .4, -D / 2 - .03, PL + 1.1), (.78, .08, 2.2), M_WD2, bev=.012)
for s_ in (-1, 1):
    box('H11_DoorPost', (DXC + s_ * .9, -D / 2 - .07, PL + 1.15), (.16, .14, 2.3), M_WD, bev=.012)
    bpy.ops.mesh.primitive_torus_add(major_radius=.05, minor_radius=.008, major_segments=12, minor_segments=4,
                                     location=(DXC + s_ * .12, -D / 2 - .09, PL + 1.15), rotation=(math.pi / 2, 0, 0)); link(bpy.context.object, M_WD2)
box('H11_DoorHead', (DXC, -D / 2 - .07, PL + 2.33), (2.0, .14, .16), M_WD, bev=.012)
tile_roof_plane((DXC, -D / 2 - .05, PL + 2.95), 3.0, 1.15, (0, -1, 0), 24, 'H11_DoorEave', sag=.03)
for s_ in (-1, 1):
    cyl('H11_DoorBrace', (DXC + s_ * 1.2, -D / 2 - .02, PL + 2.0), (DXC + s_ * 1.2, -D / 2 - .85, PL + 2.6), .045, M_WD, 6)
    # 竹編燈籠
    lathe('H11_Lantern', [(.0, -.36), (.12, -.32), (.17, -.18), (.12, -.02), (.0, 0)], (DXC + s_ * 1.05, -D / 2 - .55, PL + 2.45), M_STRAW, 14)
    cyl('H11_LanternStr', (DXC + s_ * 1.05, -D / 2 - .55, PL + 2.45), (DXC + s_ * 1.05, -D / 2 - .55, PL + 2.62), .006, M_STRAW, 4)
for k in range(3):   # 石階
    box('H11_Step', (DXC, -D / 2 - .35 - (2 - k) * .32, (k + 1) * PL / 3 - .5 * PL / 3), (2.4 - k * .2, .34 + (2 - k) * .0, PL / 3 * (k + 1)), M_ST, bev=.03)
    set_attr(ALL[-1], 'tv', lambda co: .55)

# ---- 窗 ----
lattice_window((-W / 2 + .9, -D / 2 - .02, PL + 1.35), .8, .95, (0, -1, 0), 'H11_WinF1', eave=False)
lattice_window((.9, -D / 2 - .02, PL + 1.3), 1.1, 1.0, (0, -1, 0), 'H11_WinF2', eave=False)
lattice_window((-.9, -D / 2 - .02, F1 + 1.15), .95, .85, (0, -1, 0), 'H11_WinU2', eave=False)
lattice_window((3.0, -D / 2 - .02, F1 + 1.15), .7, .85, (0, -1, 0), 'H11_WinU3', eave=False)
# 二樓左：推開的雙窗板＋窗台盆花
UX = -3.1
box('H11_ShutterHole', (UX, -D / 2 - .015, F1 + 1.15), (.8, .03, .85), mat_simple('H11_Dark', [(.3, (.02, .015, .01)), (.7, (.05, .035, .02))], 3, .9, 0))
for s_ in (-1, 1):
    o = box('H11_Shutter', (UX + s_ * .62, -D / 2 - .18, F1 + 1.15), (.42, .04, .9), M_WD2, (0, 0, s_ * -.9), .01)
    for j in range(5):
        box('H11_ShutterBar', (UX + s_ * .62, -D / 2 - .21, F1 + .78 + j * .19), (.36, .02, .03), M_WD, (0, 0, s_ * -.9))
box('H11_Sill', (UX, -D / 2 - .14, F1 + .68), (1.0, .26, .06), M_WD, bev=.01)
lathe('H11_FlowerPot', [(.08, 0), (.11, .14), (.12, .16)], (UX + .15, -D / 2 - .14, F1 + .71), M_POT, 12)
lattice_window((-W / 2 - .02, .9, F1 + 1.2), .6, .7, (-1, 0, 0), 'H11_WinL', eave=False)
lattice_window((W / 2 + .02, -1.0, F1 + 1.2), .5, .8, (1, 0, 0), 'H11_WinR', eave=False)
lattice_window((W / 2 + .02, 1.2, PL + 1.4), .6, .7, (1, 0, 0), 'H11_WinR1', eave=False)
lattice_window((1.5, D / 2 + .02, F1 + 1.1), .8, .7, (0, 1, 0), 'H11_WinB', eave=False)
box('H11_BackDoor', (-1.5, D / 2 + .02, PL + 1.0), (.95, .08, 2.0), M_WD2, bev=.01)

# ---- 玉米掛桿（兩支木栓撐一根竹桿，掛 7 根玉米）----
CX = 1.0
for s_ in (-1, 1):
    box('H11_Peg', (CX + s_ * .62, -D / 2 - .1, PL + 2.4), (.06, .22, .06), M_WD)
cyl('H11_CornPole', (CX - .9, -D / 2 - .2, PL + 2.42), (CX + .9, -D / 2 - .2, PL + 2.42), .025, M_STRAW, 8)
for k in range(7):
    x = CX - .48 + k * .16
    p0 = Vector((x, -D / 2 - .2, PL + 2.38))
    cyl('H11_Husk', p0, p0 + Vector((0, -.02, -.12)), .014, M_STRAW, 5, .035)
    cyl('H11_Corn', p0 + Vector((0, -.02, -.12)), p0 + Vector((R.uniform(-.02, .02), -.03, -.12 - R.uniform(.34, .42))), .055, M_CORN, 10, .03)

# ---- 右山牆柴棚：斜瓦頂＋四柱＋滿滿的柴 ----
SX0, SX1 = W / 2 + .05, W / 2 + 1.5
SY0, SY1 = -D / 2 + .3, -D / 2 + 2.7
for (x, y) in ((SX1, SY0), (SX1, SY1)):
    cyl('H11_ShedPost', (x, y, 0), (x, y, 2.0), .06, M_WD, 8)
tile_roof_plane((W / 2 + .05, (SY0 + SY1) / 2, 2.55), SY1 - SY0 + .4, 1.75, (1, 0, 0), 20, 'H11_ShedRoof', sag=.02)
for r_ in range(10):
    for c_ in range(14):
        y = SY0 + .1 + c_ * .165 + (.08 if r_ % 2 else 0)
        if y > SY1 - .08:
            continue
        pass
for r_ in range(12):   # 柴的切口朝前（從正面看到一圈圈木頭端面）
    for c_ in range(8):
        x = SX0 + .12 + c_ * .165 + (.08 if r_ % 2 else 0)
        if x > SX1 - .08:
            continue
        cyl('H11_Log', (x, SY0 - .05, .09 + r_ * .15), (x, SY0 + .9, .09 + r_ * .15), .075 + R.uniform(-.012, .012), M_LOG, 8)

# ---- 門口生活物件 ----
lathe('H11_Jar', [(.13, 0), (.26, .12), (.30, .36), (.22, .6), (.15, .66), (.16, .72)], (W / 2 - .35, -D / 2 - .55, 0), M_POT)
lathe('H11_Jar2', [(.08, 0), (.17, .1), (.18, .25), (.11, .38), (.1, .42)], (W / 2 - .95, -D / 2 - .45, 0), M_POT)
lathe('H11_FlowerPot2', [(.12, 0), (.17, .22), (.18, .25)], (DXC + 1.55, -D / 2 - .55, 0), M_POT, 14)
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=.42, depth=.04, location=(W / 2 - .3, -D / 2 - .25, 1.0), rotation=(math.radians(80), 0, 0))
link(bpy.context.object, M_STRAW)
vine((W / 2 - .2, -D / 2 - .02, PL), 3, 1.6, .5, 4)

build_plaster()   # 12/01：灰泥殼（牆身是石頭，外層灰泥）
# ---- 檢查渲染 ----
tri = 0
dg = bpy.context.evaluated_depsgraph_get()
for o in ALL:
    if o.type == 'MESH':
        e = o.evaluated_get(dg); tri += sum(len(p.vertices) - 2 for p in e.data.polygons)
print('H11 TRIS', tri)
bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object
sun.data.energy = 6.5; sun.data.color = (1, .74, .48); sun.data.angle = math.radians(1.5)
sun.rotation_euler = (math.radians(64), 0, math.radians(38))
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.62, .66, .74, 1); bg.inputs['Strength'].default_value = .55
bpy.ops.mesh.primitive_plane_add(size=40); bpy.context.object.data.materials.append(mat_simple('H11_Ground', [(.3, (.25, .22, .17)), (.7, (.36, .31, .23))], 2, .95, .2))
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
    sc.render.filepath = OUT + f'H11_{VER}_{n}.png'
    bpy.ops.render.render(write_still=True)


shot('h3', (-2.5, -15, 2.2), (1.0, 0, 3.3), 30)   # 跟 H3 類似：正面偏左、略低
if 'all' in argv:
    shot('front', (0, -16, 3.0), (0, 0, 3.4), 32)
    shot('right', (15, -3, 3.0), (0, -1, 3.2), 32)
    shot('back', (4, 16, 3.4), (0, 0, 3.4), 32)
    shot('left', (-15, 2, 3.2), (0, 0, 3.4), 32)
if 'save' in argv:
    bpy.ops.wm.save_as_mainfile(filepath=OUT + f'H11_LaneHouse_{VER}.blend')
print('H11 DONE')
