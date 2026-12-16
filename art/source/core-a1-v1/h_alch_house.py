# 煉丹房（照 view_A1_v001 左邊小屋）：一層長屋、屋脊沿 x、大石砌煙囪、敞開的門裡有爐火、門左木格窗、牆上掛草藥束、左邊斜靠的竹匾架（四層曬藥）、右邊陶罐架、石臼、陶甕
#   blender -b --factory-startup -P h_alch_house.py -- [quick] [all] [save]
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, noise

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
QUICK = 'quick' in argv
VER = 'v001'
OUT = 'D:/chengtian/4-素材與快取/a1-scene/h_alch/'
os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
R = random.Random(31)
exec(open('D:/chengtian/4-素材與快取/a1-scene/qx_house_lib.py', encoding='utf-8').read())
load_lib(globals(), seed=31)

TILE_PITCH, TILE_R = .24, .06   # 小屋用小瓦
W, D = 8.0, 5.2
PL = .45
EAVE, RIDGE = 2.85, 4.45
OVX, OVY = .55, .75
TAN = (RIDGE - EAVE) / (D / 2)
SL_ANG = math.atan(TAN)

stone_course(-W / 2 - .05, W / 2 + .05, -D / 2 - .05, D / 2 + .05, 0, PL, 'HA_Plinth')
gab = [(-D / 2, PL), (D / 2, PL), (D / 2, EAVE), (0, RIDGE - .15), (-D / 2, EAVE)]
wall_slab('HA_GableL', gab, -W / 2, 'x')
wall_slab('HA_GableR', gab, W / 2 - .22, 'x')
DX, DWID = 1.3, 1.3
wall_slab('HA_FrontL', [(-W / 2, PL), (DX - DWID / 2, PL), (DX - DWID / 2, EAVE), (-W / 2, EAVE)], -D / 2, 'y')
wall_slab('HA_FrontR', [(DX + DWID / 2, PL), (W / 2, PL), (W / 2, EAVE), (DX + DWID / 2, EAVE)], -D / 2, 'y')
wall_slab('HA_FrontTop', [(DX - DWID / 2, PL + 2.1), (DX + DWID / 2, PL + 2.1), (DX + DWID / 2, EAVE), (DX - DWID / 2, EAVE)], -D / 2, 'y')
wall_slab('HA_Back', [(-W / 2, PL), (W / 2, PL), (W / 2, EAVE), (-W / 2, EAVE)], D / 2 - .22, 'y')
# 室內：暗地板、爐灶（石台＋爐口火光）、後牆層架上的罐子
box('HA_Floor', (0, 0, PL - .02), (W - .4, D - .4, .04), mat_simple('HA_FloorM', [(.3, (.08, .06, .04)), (.7, (.14, .1, .07))], 5, .95, .2))
box('HA_Stove', (DX, -.2, PL + .4), (1.0, .8, .8), M_ST, bev=.04); set_attr(ALL[-1], 'tv', lambda co: .35)
M_FIRE = bpy.data.materials.new('HA_Fire'); _n, _l, _b = nodes(M_FIRE)
_b.inputs['Base Color'].default_value = (1, .45, .1, 1); _b.inputs['Emission Color'].default_value = (1, .42, .08, 1); _b.inputs['Emission Strength'].default_value = 25
box('HA_FireMouth', (DX, -.61, PL + .32), (.42, .02, .28), M_FIRE)
lathe('HA_Cauldron', [(.0, 0), (.25, .05), (.32, .25), (.28, .38), (.3, .42)], (DX, -.2, PL + .8), mat_simple('HA_Iron', [(.3, (.04, .04, .04)), (.7, (.1, .09, .08))], 10, .5, .3), 20)
bpy.ops.object.light_add(type='POINT', location=(DX, -.9, PL + .5)); _pl = bpy.context.object; _pl.data.energy = 60; _pl.data.color = (1, .5, .2); _pl.data.shadow_soft_size = .3
for k in range(3):
    box('HA_InShelf', (DX, D / 2 - .45, PL + .9 + k * .45), (2.0, .3, .04), M_WD)
    for q in range(6):
        lathe('HA_InJar', [(.05, 0), (.08, .06), (.08, .16), (.05, .2)], (DX - .85 + q * .34, D / 2 - .45, PL + .92 + k * .45), M_POT, 10)
# 門框（舊木）＋門檻
for s_ in (-1, 1):
    box('HA_DoorPost', (DX + s_ * (DWID / 2 + .06), -D / 2 - .05, PL + 1.1), (.14, .16, 2.25), M_WD2, bev=.012)
box('HA_DoorLintel', (DX, -D / 2 - .05, PL + 2.2), (DWID + .45, .18, .16), M_WD2, bev=.012)
box('HA_Sill', (DX, -D / 2 - .05, PL + .04), (DWID + .2, .2, .08), M_WD2, bev=.01)

# 屋頂（厚苔）
SLM = math.hypot(D / 2 + OVY, (D / 2 + OVY) * TAN)
for sgn in (-1, 1):
    pan, tube = tile_roof_plane((0, 0, RIDGE + .06), W + 2 * OVX, SLM, (0, sgn, 0), math.degrees(SL_ANG), f'HA_Roof{sgn}', sag=.12)
    set_attr(tube, 'moss', lambda co: 1.0 if noise.noise(co * 3.5) + .5 * noise.noise(co * 9) > .3 else 0.0)   # 老屋：苔多
ridge((-W / 2 - OVX, 0, RIDGE), (W / 2 + OVX, 0, RIDGE), RIDGE, 'HA_Ridge')
for xx in (-W / 2 - OVX + .03, W / 2 + OVX - .03):
    for sgn in (-1, 1):
        barge((xx, 0, RIDGE + .02), (xx, sgn * (D / 2 + OVY), RIDGE - (D / 2 + OVY) * TAN + .02))
for k in range(8):
    x = -W / 2 + W * (k + .5) / 8
    box('HA_BeamEnd', (x, -D / 2 - .34, EAVE - .55), (.12, .7, .14), M_WD2, bev=.01)
# 左山牆：木構露明（山花內木架）
for k in range(3):
    zz = EAVE + .25 + k * .4
    hw = (D / 2) * (1 - (zz - EAVE) / (RIDGE - EAVE)) - .1
    box('HA_GableBeam', (-W / 2 - .05, 0, zz), (.1, 2 * hw, .12), M_WD2, bev=.01)
# 大石砌煙囪（屋頂中間偏左、灰泥剝落）
CX, CY = -.6, -.2
box('HA_Chimney', (CX, CY, RIDGE - .3), (.95, .95, 2.4), M_PL, bev=.05)
box('HA_ChimCap', (CX, CY, RIDGE + .95), (1.15, 1.15, .14), M_ST, bev=.03); set_attr(ALL[-1], 'tv', lambda co: .35)

# 窗（門左）
lattice_window((-1.1, -D / 2 - .02, PL + 1.35), .9, .75, (0, -1, 0), 'HA_Win', eave=False)
_gb = next(n for n in M_GLOW.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
_gb.inputs['Emission Strength'].default_value = 1.2; _gb.inputs['Base Color'].default_value = (.08, .04, .02, 1)   # 屋裡有爐火，窗透一點暖光

# 牆上掛草藥束：兩根橫桿（門左、門右）
M_HERB_G = mat_simple('HA_HerbG', [(.3, (.10, .18, .05)), (.7, (.22, .32, .10))], 8, .7, .3)
M_HERB_P = mat_simple('HA_HerbP', [(.3, (.20, .10, .22)), (.7, (.36, .22, .38))], 8, .7, .3)
M_HERB_Y = mat_simple('HA_HerbY', [(.3, (.40, .32, .08)), (.7, (.58, .48, .16))], 8, .7, .3)
for (x0, x1, n) in ((-.6, .55, 3), (2.25, 3.6, 4)):
    cyl('HA_HerbPole', (x0, -D / 2 - .14, PL + 2.05), (x1, -D / 2 - .14, PL + 2.05), .022, M_STRAW, 8)
    for k in range(n):
        x = x0 + .2 + k * (x1 - x0 - .4) / max(1, n - 1)
        m = [M_HERB_G, M_HERB_P, M_HERB_Y][(k + int(x0)) % 3]
        top = Vector((x, -D / 2 - .14, PL + 2.0))
        cyl('HA_HerbTie', top, top + Vector((0, 0, -.12)), .02, M_STRAW, 6)
        for q in range(14):   # 一束倒掛的枝葉：往下張開
            a = q * 2.4; rr = .03 + .07 * (q % 4) / 3
            p1 = top + Vector((0, 0, -.12))
            p2 = p1 + Vector((math.cos(a) * rr * 1.6, math.sin(a) * rr, -R.uniform(.55, .75)))
            cyl('HA_HerbStem', p1, p2, .016, m, 4, .045)

# 左邊斜靠牆的竹匾架：兩根竹柱＋四層橫桿，每層一個竹匾（裝不同顏色的藥材）
RX0, RX1 = -3.4, -2.0
for x in (RX0, RX1):
    cyl('HA_RackPole', (x, -D / 2 - .85, 0), (x, -D / 2 - .15, 1.95), .03, M_STRAW, 6)
M_DRY = [mat_simple(f'HA_Dry{i}', [(.3, c0), (.7, c1)], 40, .85, .6) for i, (c0, c1) in enumerate((((.12, .22, .06), (.22, .32, .1)), ((.42, .32, .12), (.55, .44, .2)), ((.22, .1, .2), (.34, .18, .3)), ((.45, .38, .22), (.6, .52, .34))))]
for k in range(4):
    t = (k + .5) / 4.4
    y = -D / 2 - .85 + .7 * t; z = .1 + 1.85 * t
    cyl('HA_RackBar', (RX0 - .05, y, z), (RX1 + .05, y, z), .018, M_STRAW, 6)
    lathe('HA_Tray', [(.0, 0), (.4, .01), (.48, .06), (.5, .08)], ((RX0 + RX1) / 2, y - .05, z + .02), M_STRAW, 24)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=.43, depth=.04, location=((RX0 + RX1) / 2, y - .05, z + .05)); link(bpy.context.object, M_DRY[k])
# 右邊陶罐架（三層）
SX = 3.0
for x in (SX - .5, SX + .5):
    for y in (-D / 2 - .15, -D / 2 - .55):
        box('HA_ShelfLeg', (x, y, .65), (.05, .05, 1.3), M_WD)
for k in range(3):
    box('HA_ShelfBoard', (SX, -D / 2 - .35, .3 + k * .45), (1.1, .5, .04), M_WD, bev=.005)
    for q in range(4):
        lathe('HA_Jar', [(.05, 0), (.1, .06), (.11, .18), (.07, .25), (.06, .28)], (SX - .38 + q * .25, -D / 2 - .35, .32 + k * .45), M_POT, 12)
# 石臼、陶甕、竹簍
lathe('HA_Mortar', [(.0, .1), (.2, .1), (.26, .25), (.3, .45), (.24, .5), (.15, .3), (.0, .28)], (2.1, -D / 2 - .75, 0), M_ST, 20)
set_attr(ALL[-1], 'tv', lambda co: .6)
cyl('HA_Pestle', (2.05, -D / 2 - .75, .35), (2.25, -D / 2 - .7, .85), .035, M_ST, 8, .045)
lathe('HA_BigJar', [(.15, 0), (.3, .15), (.34, .4), (.26, .62), (.16, .68), (.18, .74)], (-.55, -D / 2 - .45, 0), M_POT)
lathe('HA_BigJar2', [(.1, 0), (.22, .12), (.25, .32), (.17, .48), (.12, .52)], (-.05, -D / 2 - .4, 0), M_POT)
lathe('HA_Basket', [(.18, 0), (.24, .04), (.28, .26), (.29, .28)], (3.9, -D / 2 - .7, 0), M_STRAW, 18)
for k in range(2):   # 門前石階
    box('HA_Step', (DX, -D / 2 - .25 - (1 - k) * .3, (k + 1) * PL / 2 - PL / 4), (1.8 - k * .2, .32, PL / 2 * (k + 1)), M_ST, bev=.03); set_attr(ALL[-1], 'tv', lambda co: .5)

build_plaster()   # 12/01：灰泥殼（牆身是石頭，外層灰泥）
# ---- 檢查渲染 ----
tri = 0
dg = bpy.context.evaluated_depsgraph_get()
for o in ALL:
    if o.type == 'MESH':
        e = o.evaluated_get(dg); tri += sum(len(p.vertices) - 2 for p in e.data.polygons)
print('HA TRIS', tri)
bpy.ops.object.light_add(type='SUN'); sun = bpy.context.object
sun.data.energy = 6.0; sun.data.color = (1, .74, .48); sun.data.angle = math.radians(1.5)
sun.rotation_euler = (math.radians(66), 0, math.radians(-30))
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.62, .66, .74, 1); bg.inputs['Strength'].default_value = .55
bpy.ops.mesh.primitive_plane_add(size=40); bpy.context.object.data.materials.append(mat_simple('HA_Ground', [(.3, (.25, .22, .17)), (.7, (.36, .31, .23))], 2, .95, .2))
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
    sc.render.filepath = OUT + f'HA_{VER}_{n}.png'
    bpy.ops.render.render(write_still=True)


shot('a1', (-2.5, -13.5, 2.0), (.3, 0, 2.0), 30)
if 'all' in argv:
    shot('front', (0, -15, 2.6), (0, 0, 2.2), 30)
    shot('right', (14, -3, 2.6), (0, -1, 2.0), 30)
    shot('back', (3, 14, 3.0), (0, 0, 2.2), 30)
    shot('left', (-14, -1, 2.8), (0, 0, 2.2), 30)
if 'save' in argv:
    bpy.ops.wm.save_as_mainfile(filepath=OUT + f'HA_AlchemyHut_{VER}.blend')
print('HA DONE')
