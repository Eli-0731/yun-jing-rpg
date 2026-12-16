# H08 民居巷 1 號（照 view_H1_v001 左邊那棟）：長條兩層屋、二樓木構架露明＋木格窗、一樓整片灰泥牆掛長串辣椒玉米、右端窄門＋小瓦簷斜撐、石砌菜槽、前左蓋瓦柴堆
#   blender -b --factory-startup -P h08_house.py -- [quick] [all] [save]
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, noise

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
QUICK = 'quick' in argv
VER = 'v001'
OUT = 'D:/chengtian/4-素材與快取/a1-scene/h08/'
os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
R = random.Random(8)
exec(open('D:/chengtian/4-素材與快取/a1-scene/qx_house_lib.py', encoding='utf-8').read())
load_lib(globals(), seed=8)
_gb = next(n for n in M_GLOW.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
_gb.inputs['Base Color'].default_value = (.05, .03, .02, 1); _gb.inputs['Emission Strength'].default_value = .35

W, D = 11.0, 5.6
PL = .55
F1 = 3.2
EAVE, RIDGE = 5.6, 7.1
OVX, OVY = .45, .85
TAN = (RIDGE - EAVE) / (D / 2)
SL_ANG = math.atan(TAN)

stone_course(-W / 2 - .05, W / 2 + .05, -D / 2 - .05, D / 2 + .05, 0, PL, 'H08_Plinth')
gab = [(-D / 2, PL), (D / 2, PL), (D / 2, EAVE), (0, RIDGE - .15), (-D / 2, EAVE)]
wall_slab('H08_GableL', gab, -W / 2, 'x')
wall_slab('H08_GableR', gab, W / 2 - .22, 'x')
wall_slab('H08_Front', [(-W / 2, PL), (W / 2, PL), (W / 2, EAVE), (-W / 2, EAVE)], -D / 2, 'y')
wall_slab('H08_Back', [(-W / 2, PL), (W / 2, PL), (W / 2, EAVE), (-W / 2, EAVE)], D / 2 - .22, 'y')

# 二樓木構架露明：樓板樑、簷下樑、每 1.25 m 一根立柱，柱間灰泥
for z, h in ((F1, .2), (EAVE - .12, .18)):
    box('H08_FrameBeam', (0, -D / 2 - .05, z), (W + .05, .12, h), M_WD2, bev=.012)
nP = int(W / 1.25)
for k in range(nP + 1):
    x = -W / 2 + .06 + k * (W - .12) / nP
    box('H08_FramePost', (x, -D / 2 - .05, (F1 + EAVE) / 2), (.13, .1, EAVE - F1), M_WD2, bev=.012)
# 木格窗：二樓三扇（左兩扇並排、右一扇）
for (x, w) in ((-1.6, .7), (-.75, .7), (3.15, .95)):
    lattice_window((x, -D / 2 - .03, F1 + 1.2), w, 1.0, (0, -1, 0), 'H08_WinU', eave=False)
lattice_window((-W / 2 - .02, 1.0, F1 + 1.2), .6, .7, (-1, 0, 0), 'H08_WinL', eave=False)
lattice_window((W / 2 + .02, -.6, F1 + 1.2), .6, .7, (1, 0, 0), 'H08_WinR', eave=False)
lattice_window((0, D / 2 + .02, PL + 1.4), .9, .8, (0, 1, 0), 'H08_WinB', eave=False)

# 屋頂
SLM = math.hypot(D / 2 + OVY, (D / 2 + OVY) * TAN)
for sgn in (-1, 1):
    tile_roof_plane((0, 0, RIDGE + .06), W + 2 * OVX, SLM, (0, sgn, 0), math.degrees(SL_ANG), f'H08_Roof{"F" if sgn < 0 else "B"}', sag=.12)
ridge((-W / 2 - OVX, 0, RIDGE), (W / 2 + OVX, 0, RIDGE), RIDGE, 'H08_Ridge')
for xx in (-W / 2 - OVX + .03, W / 2 + OVX - .03):
    for sgn in (-1, 1):
        barge((xx, 0, RIDGE + .02), (xx, sgn * (D / 2 + OVY), RIDGE - (D / 2 + OVY) * TAN + .02))
for k in range(11):   # 簷下樑頭
    x = -W / 2 + W * (k + .5) / 11
    box('H08_BeamEnd', (x, -D / 2 - .36, EAVE - .62), (.13, .75, .15), M_WD2, bev=.012)
box('H08_Chimney', (W / 2 - 1.6, D / 2 - 1.0, RIDGE - .7), (.6, .6, 2.2), M_ST, bev=.03); set_attr(ALL[-1], 'tv', lambda co: .45)
box('H08_ChimCap', (W / 2 - 1.6, D / 2 - 1.0, RIDGE + .42), (.8, .8, .1), M_ST); set_attr(ALL[-1], 'tv', lambda co: .3)

# 右端窄門＋門上小瓦簷（兩根斜撐）＋兩級石階
DX = W / 2 - 1.2
box('H08_Door', (DX, -D / 2 - .03, PL + 1.05), (.85, .08, 2.1), M_WD2, bev=.012)
for s_ in (-1, 1):
    box('H08_DoorJamb', (DX + s_ * .52, -D / 2 - .07, PL + 1.1), (.16, .14, 2.25), M_ST, bev=.025); set_attr(ALL[-1], 'tv', lambda co: .5)
    cyl('H08_DoorBrace', (DX + s_ * .75, -D / 2 - .02, PL + 2.05), (DX + s_ * .75, -D / 2 - .7, PL + 2.6), .045, M_WD2, 6)
box('H08_DoorHead', (DX, -D / 2 - .07, PL + 2.25), (1.25, .16, .18), M_WD2, bev=.012)
tile_roof_plane((DX, -D / 2 - .03, PL + 2.92), 2.1, .95, (0, -1, 0), 22, 'H08_DoorEave', sag=.02)
bpy.ops.mesh.primitive_torus_add(major_radius=.05, minor_radius=.008, major_segments=12, minor_segments=4, location=(DX + .25, -D / 2 - .09, PL + 1.1), rotation=(math.pi / 2, 0, 0)); link(bpy.context.object, M_WD2)
for k in range(2):
    box('H08_Step', (DX, -D / 2 - .3 - (1 - k) * .32, (k + 1) * PL / 2 - PL / 4), (1.3 - k * .15, .34, PL / 2 * (k + 1)), M_ST, bev=.03); set_attr(ALL[-1], 'tv', lambda co: .55)

# 一樓牆上：長竹桿（兩支木栓）掛兩長串辣椒＋一排玉米
PX0, PX1, PZ = -3.9, -.2, PL + 2.0
for x in (PX0 + .25, PX1 - .25):
    box('H08_Peg', (x, -D / 2 - .1, PZ - .03), (.06, .22, .06), M_WD)
cyl('H08_Pole', (PX0, -D / 2 - .2, PZ), (PX1, -D / 2 - .2, PZ), .03, M_STRAW, 8)
for cx in (PX0 + .45, PX0 + 1.05):   # 辣椒長串：一根繩、很多根辣椒交錯朝外
    top = Vector((cx, -D / 2 - .2, PZ - .04))
    cyl('H08_ChiliStr', top, top + Vector((0, 0, -1.25)), .006, M_STRAW, 4)
    for q in range(46):
        a = q * 2.39; z = -.08 - q * .025
        p = top + Vector((0, 0, z))
        d = Vector((math.cos(a), math.sin(a) * .7, -.9)).normalized()
        cyl('H08_Chili', p, p + d * .15, .026, M_CHILI, 6, .005)
for k in range(8):   # 玉米
    x = PX0 + 1.65 + k * .24
    p0 = Vector((x, -D / 2 - .2, PZ - .03))
    cyl('H08_Husk', p0, p0 + Vector((0, -.02, -.13)), .016, M_STRAW, 5, .04)
    L_ = R.uniform(.36, .46)
    cyl('H08_Corn', p0 + Vector((0, -.02, -.13)), p0 + Vector((R.uniform(-.02, .02), -.03, -.13 - L_)), .058, M_CORN, 10, .03)

# 石砌菜槽（門左邊，貼牆）
BX0, BX1 = -.2, DX - .75
stone_course(BX0, BX1, -D / 2 - .95, -D / 2 - .1, 0, .55, 'H08_Planter')
box('H08_PlanterSoil', ((BX0 + BX1) / 2, -D / 2 - .52, .5), (BX1 - BX0 - .3, .6, .1), mat_simple('H08_Soil', [(.3, (.12, .08, .05)), (.7, (.2, .14, .09))], 6, .95, .4))
M_GRN = mat_simple('H08_Greens', [(.3, (.14, .26, .07)), (.7, (.30, .45, .16))], 6, .55, .25)
for k in range(9):   # 大葉青菜
    x = BX0 + .35 + k * (BX1 - BX0 - .7) / 8; y = -D / 2 - .52
    for q in range(7):
        a = q * .9 + R.uniform(-.2, .2)
        bmq = bmesh.new(); c0 = Vector((x, y, .56)); dv = Vector((math.cos(a), math.sin(a), .9 + R.uniform(0, .4))).normalized()
        side = Vector((-math.sin(a), math.cos(a), 0)) * .09
        vs = [bmq.verts.new(c0), bmq.verts.new(c0 + dv * .25 + side * 2), bmq.verts.new(c0 + dv * .55), bmq.verts.new(c0 + dv * .25 - side * 2)]
        bmq.faces.new(vs); o = from_bm(bmq, 'H08_Leaf', M_GRN); o.modifiers.new('s', 'SOLIDIFY').thickness = .004

# 前左柴堆＋小瓦頂（兩柱）
FX0, FX1 = -W / 2 + .2, -W / 2 + 2.0
FY = -D / 2 - 1.1
for x in (FX0, FX1):
    cyl('H08_WoodPost', (x, FY - .45, 0), (x, FY - .45, 1.55), .055, M_WD, 8)
tile_roof_plane(((FX0 + FX1) / 2, FY + .6, 1.75), FX1 - FX0 + .4, 1.35, (0, -1, 0), 18, 'H08_WoodRoof', sag=.02)
for r_ in range(9):
    for c_ in range(11):
        x = FX0 + .12 + c_ * .155 + (.075 if r_ % 2 else 0)
        if x > FX1 - .05:
            continue
        cyl('H08_Log', (x, FY - .4, .08 + r_ * .145), (x, FY + .5, .08 + r_ * .145), .072 + R.uniform(-.012, .012), M_LOG, 8)
lathe('H08_Basket', [(.16, 0), (.22, .05), (.26, .36), (.27, .4)], (FX1 + .45, FY - .4, 0), M_STRAW, 18)
vine((-W / 2 + .3, -D / 2 - .02, PL), 6, 3.6, .55, 81)

build_plaster()   # 12/01：灰泥殼（牆身是石頭，外層灰泥）
# ---- 檢查渲染 ----
tri = 0
dg = bpy.context.evaluated_depsgraph_get()
for o in ALL:
    if o.type == 'MESH':
        e = o.evaluated_get(dg); tri += sum(len(p.vertices) - 2 for p in e.data.polygons)
print('H08 TRIS', tri)
bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object
sun.data.energy = 6.5; sun.data.color = (1, .74, .48); sun.data.angle = math.radians(1.5)
sun.rotation_euler = (math.radians(64), 0, math.radians(-35))
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.62, .66, .74, 1); bg.inputs['Strength'].default_value = .55
bpy.ops.mesh.primitive_plane_add(size=40); bpy.context.object.data.materials.append(mat_simple('H08_Ground', [(.3, (.25, .22, .17)), (.7, (.36, .31, .23))], 2, .95, .2))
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
    sc.render.filepath = OUT + f'H08_{VER}_{n}.png'
    bpy.ops.render.render(write_still=True)


shot('h1', (-7.5, -13, 1.8), (1.5, -1, 3.2), 26)   # 跟 H1 類似：左前方低角度、沿牆面看過去
if 'all' in argv:
    shot('front', (0, -18, 3.2), (0, 0, 3.4), 30)
    shot('right', (16, -4, 3.2), (0, -1, 3.2), 30)
    shot('back', (4, 17, 3.6), (0, 0, 3.4), 30)
    shot('left', (-16, 0, 3.4), (0, 0, 3.4), 30)
if 'save' in argv:
    bpy.ops.wm.save_as_mainfile(filepath=OUT + f'H08_LaneHouse_{VER}.blend')
print('H08 DONE')
