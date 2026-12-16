# LT01 村口石燈籠（12/01，照設計圖 E1、E2、X1）
#   乾砌石塊兩層座 → 往上收窄的石柱（灰泥剝落）→ 石托板 → 木格燈箱（裡面暖光）→ 四坡小瓦頂（四角翹起）＋寶頂
#   blender -b --factory-startup -P lt01_lantern.py -- [render] [save]
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix, noise

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = 'D:/chengtian/4-素材與快取/a1-scene/lt01/'
os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
R = random.Random(71)
exec(open('D:/chengtian/4-素材與快取/a1-scene/qx_house_lib.py', encoding='utf-8').read())
load_lib(globals(), seed=71)
TILE_PITCH, TILE_R = .15, .04
P = 'LT01_'

# ---- 座：兩層乾砌石 ----
stone_course(-.55, .55, -.55, .55, 0, .55, P + 'Base1')
box(P + 'BaseFill', (0, 0, .27), (.9, .9, .54), M_ST); set_attr(ALL[-1], 'tv', lambda co: .4)
stone_course(-.42, .42, -.42, .42, .55, .9, P + 'Base2')
box(P + 'BaseFill2', (0, 0, .72), (.66, .66, .34), M_ST); set_attr(ALL[-1], 'tv', lambda co: .5)
box(P + 'BaseCap', (0, 0, .93), (.74, .74, .07), M_ST, bev=.02); set_attr(ALL[-1], 'tv', lambda co: .3)

# ---- 石柱：方形往上收、四角磨圓、表面起伏；灰泥剝落用掃描灰泥材質 ----
bm = bmesh.new()
rings = []
NZ = 12
for k in range(NZ + 1):
    t = k / NZ; z = .96 + t * 1.1; hw = .3 - .08 * t
    ring = []
    for i in range(24):
        a = i / 24 * 2 * math.pi
        # 圓角方形
        cx, cy = math.cos(a), math.sin(a)
        m = max(abs(cx), abs(cy)); px, py = cx / m * hw, cy / m * hw
        px *= .94 + .06 * abs(cx); py *= .94 + .06 * abs(cy)
        d = .015 * noise.noise(Vector((px * 6, py * 6, z * 5)))
        ring.append(bm.verts.new((px + px * d * 3, py + py * d * 3, z)))
    rings.append(ring)
for k in range(NZ):
    for i in range(24):
        bm.faces.new((rings[k][i], rings[k][(i + 1) % 24], rings[k + 1][(i + 1) % 24], rings[k + 1][i]))
bm.faces.new(rings[-1][::-1])
sh = from_bm(bm, P + 'Shaft', M_PL)
for pl in sh.data.polygons:
    pl.use_smooth = True
# ---- 石托板 ----
box(P + 'Shelf', (0, 0, 2.11), (.66, .66, .09), M_ST, bev=.025); set_attr(ALL[-1], 'tv', lambda co: .35)

# ---- 燈箱：四根角柱、四面木格窗、裡面發光 ----
Z0, Z1 = 2.16, 2.62; HW = .25
box(P + 'Glow', (0, 0, (Z0 + Z1) / 2), (HW * 2 - .06, HW * 2 - .06, Z1 - Z0 - .04), M_GLOW)
for sx in (-1, 1):
    for sy in (-1, 1):
        box(P + 'Post', (sx * HW, sy * HW, (Z0 + Z1) / 2), (.06, .06, Z1 - Z0), M_WD2)
for z in (Z0 + .02, Z1 - .02):
    for ax in ('x', 'y'):
        for s in (-1, 1):
            c = (0, s * HW, z) if ax == 'x' else (s * HW, 0, z)
            box(P + 'Rail', c, (HW * 2 + .06, .05, .045) if ax == 'x' else (.05, HW * 2 + .06, .045), M_WD2)
for s in (-1, 1):
    for ax in ('x', 'y'):
        for k in range(1, 4):
            u = -HW + k * HW * 2 / 4
            c = (u, s * (HW + .005), (Z0 + Z1) / 2) if ax == 'x' else (s * (HW + .005), u, (Z0 + Z1) / 2)
            box(P + 'LatV', c, (.018, .02, Z1 - Z0 - .06) if ax == 'x' else (.02, .018, Z1 - Z0 - .06), M_WD2)
        for k in range(1, 4):
            z = Z0 + k * (Z1 - Z0) / 4
            c = (0, s * (HW + .005), z) if ax == 'x' else (s * (HW + .005), 0, z)
            box(P + 'LatH', c, (HW * 2, .02, .018) if ax == 'x' else (.02, HW * 2, .018), M_WD2)
bpy.ops.object.light_add(type='POINT', location=(0, 0, (Z0 + Z1) / 2)); _l = bpy.context.object; _l.name = P + 'Light'; _l.data.energy = 25; _l.data.color = (1, .6, .28); _l.data.shadow_soft_size = .1

# ---- 四坡瓦頂 ----
RZ = Z1 + .04; RH = .38; RR = .62
# 四坡錐頂：底板＋每一坡一排排筒瓦（從簷口往上，碰到斜脊就截）＋簷口瓦當
bm = bmesh.new()
apex = bm.verts.new((0, 0, RZ + RH))
cs = [bm.verts.new((sx * RR, sy * RR, RZ)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
for i in range(4):
    bm.faces.new((cs[i], cs[(i + 1) % 4], apex))
rb = from_bm(bm, P + 'RoofBase', M_TL); set_attr(rb, 'tv', lambda co: .35)
for k in range(4):
    a = k * math.pi / 2 - math.pi / 2          # 這一坡朝外方向
    out = Vector((math.cos(a), math.sin(a), 0)); ax = Vector((-out.y, out.x, 0))
    n = 9
    for i in range(n):
        u = -RR + (i + .5) * 2 * RR / n         # 沿簷口位置
        e = out * RR + ax * u + Vector((0, 0, RZ))      # 簷口點
        tlen = (RR - abs(u)) / RR                 # 往上爬到斜脊的比例
        top = e.lerp(Vector((0, 0, RZ + RH)) + ax * u * (1 - tlen) * 0, tlen)
        top = Vector((out.x * abs(u) + ax.x * u, out.y * abs(u) + ax.y * u, RZ + RH * (1 - abs(u) / RR)))
        cyl(P + 'Cover', e + out * .03 + Vector((0, 0, .03)), top + Vector((0, 0, .03)), .032, M_TL, 8)
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=.04, depth=.02, location=e + out * .045 + Vector((0, 0, .03)), rotation=(math.pi / 2, 0, a + math.pi / 2)); link(bpy.context.object, M_TL)
box(P + 'RoofBoard', (0, 0, RZ - .02), (RR * 2 - .05, RR * 2 - .05, .05), M_WD2)
for sx in (-1, 1):
    for sy in (-1, 1):
        c = Vector((sx * RR, sy * RR, RZ))
        cyl(P + 'Hip', (0, 0, RZ + RH + .02), (c.x * .98, c.y * .98, c.z + .05), .045, M_TL, 8)
        # 翹角
        d = Vector((sx, sy, 0)).normalized()
        cyl(P + 'Horn', c + Vector((0, 0, .05)), c + d * .14 + Vector((0, 0, .17)), .045, M_TL, 8, .025)
lathe(P + 'Finial', [(.0, 0), (.08, .02), (.09, .08), (.05, .14), (.06, .2), (.02, .3), (0, .32)], (0, 0, RZ + RH - .02), M_TL, 14)

for m in bpy.data.materials:
    if m.name.startswith('QX_PlasterScan') and m.use_nodes:
        for nd in m.node_tree.nodes:
            if nd.type == 'MIX_RGB' and nd.blend_type == 'MIX' and all(abs(x - y) < 1e-3 for x, y in zip(tuple(nd.inputs[2].default_value)[:3], (.80, .70, .54))):
                nd.inputs[2].default_value = (.82, .80, .74, 1)
            if nd.type == 'HUE_SAT' and abs(nd.inputs['Value'].default_value - 1.05) < 1e-3:
                nd.inputs['Saturation'].default_value = .35; nd.inputs['Value'].default_value = 1.1
_gb = next(n for n in M_GLOW.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
_gb.inputs['Base Color'].default_value = (.5, .22, .06, 1); _gb.inputs['Emission Color'].default_value = (1, .55, .2, 1); _gb.inputs['Emission Strength'].default_value = 3.0
tri = sum(len(p.vertices) - 2 for o in ALL if o.type == 'MESH' for p in o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons)
print('LT01 TRIS', tri)
if 'render' in argv:
    bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 4; s.data.color = (1, .8, .6); s.rotation_euler = (math.radians(58), 0, math.radians(-35))
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.6, .66, .75, 1); bg.inputs['Strength'].default_value = .7
    bpy.ops.mesh.primitive_plane_add(size=20)
    sc.render.engine = 'CYCLES'
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
        for d in pr.devices:
            d.use = True
        sc.cycles.device = 'GPU'
    except Exception:
        pass
    sc.cycles.samples = 64; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
    sc.render.resolution_x, sc.render.resolution_y = 700, 1000
    for code, loc in (('a', (-2.2, -3.6, 1.7)), ('b', (2.6, -2.4, 2.6))):
        bpy.ops.object.camera_add(location=loc); c = bpy.context.object; c.data.lens = 40
        c.rotation_euler = (Vector((0, 0, 1.6)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c
        sc.render.filepath = OUT + f'LT01_{code}.png'; bpy.ops.render.render(write_still=True)
if 'save' in argv:
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA',) or (o.type == 'LIGHT' and not o.name.startswith(P)) or o.name.startswith('Plane'):
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT + 'LT01_StoneLantern_v001.blend')
print('LT01 DONE')
