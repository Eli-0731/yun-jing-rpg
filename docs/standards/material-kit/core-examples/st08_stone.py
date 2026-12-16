# ST08 溪邊溫熱大白石 v001（故事第一章：她伸手摸了摸溪邊一塊大白石。石頭是溫的，比她的手還溫，像底下有什麼東西在慢慢地呼吸）
#   位置：村西、ST02 陣基石台旁的溪岸，下面三分之一泡在水裡。旁邊的石頭都又黑又濕長滿苔，只有這塊頂面乾、乾淨、沒有苔（因為是溫的）
#   座標：石頭底面中心＝原點，長邊沿 X，+Y＝溪心那側，Z 往上；水面約 z=.24。REF_ 開頭的（水、溪床）只給渲染看
#   blender -b --factory-startup -P st08_stone.py -- [save] [render] [tag=v001]
import bpy, sys, math, random, bmesh
from mathutils import Vector, noise
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
OUT = 'D:/chengtian/4-素材與快取/a1-scene/story/ST08_warm_white_stone/'; AV = sys.argv
TAG = next((a[4:] for a in AV if a.startswith('tag=')), 'v001')
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
R = random.Random(1208); sc = bpy.context.scene
WL = .24                                             # 水面高

# ---------- 材質：乳白石英岩（不是花崗石）----------
def white_stone(name):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m)
    ob = N.new('ShaderNodeTexCoord').outputs['Object']; oz = K.obj_z(N, L)
    c = K.ramp(N, L, K.nz(N, L, 1.6, 6, .6, None, ob), [(.3, (.36, .32, .25)), (.55, (.50, .46, .38)), (.75, (.58, .54, .46))])   # 象牙白，大塊深淺
    c = K.mix(N, L, 1, c, K.ramp(N, L, K.nz(N, L, 7, 6, .62, None, ob), [(.35, (.9, .88, .84)), (.65, (1.06, 1.05, 1.03))]), 'MULTIPLY')
    # 細脈：雜訊的等高線（取 |n-.5| 很小的地方）→ 淡褐色細線
    vn = N.new('ShaderNodeTexNoise'); vn.inputs['Scale'].default_value = 1.3; vn.inputs['Detail'].default_value = 3; vn.inputs['Roughness'].default_value = .55; L.new(ob, vn.inputs['Vector'])
    vein = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ABSOLUTE', K.mth(N, L, 'SUBTRACT', vn.outputs['Fac'], .5)), 0., .014))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', vein, .7), c, (.34, .25, .14))
    vn2 = N.new('ShaderNodeTexNoise'); vn2.inputs['Scale'].default_value = 3.1; vn2.inputs['Detail'].default_value = 2; L.new(ob, vn2.inputs['Vector'])
    qv = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ABSOLUTE', K.mth(N, L, 'SUBTRACT', vn2.outputs['Fac'], .5)), 0., .0035))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', qv, .22), c, (.74, .72, .67))                                     # 白色石英細脈
    c = K.mix(N, L, 1, c, K.ramp(N, L, K.nz(N, L, 2.5, 6, .65, (1, 1, 2.5), ob), [(.45, (1, 1, 1)), (.7, (.74, .60, .42))]), 'MULTIPLY')   # 黃褐鐵鏽水漬（參考圖那種米黃斑）
    # 小坑：Voronoi 的點，深色
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 22; L.new(ob, vo.inputs['Vector'])
    pit = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, vo.outputs['Distance'], .04, .10)), K.mask(N, L, K.mth(N, L, 'ADD', K.nz(N, L, 3, 3, .5, None, ob), K.mth(N, L, 'MULTIPLY', K.nz(N, L, 14, 2, .5, None, ob), .5)), .62, .78))
    c = K.mix(N, L, pit, c, (.12, .10, .08))
    # 下三分之一：泡水的褐色水痕帶，最底下綠藻；上緣不規則
    edge = K.mth(N, L, 'ADD', oz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 4, 5, .6, None, ob), .12))
    wet = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, edge, WL + .08, WL + .32))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', wet, .85), c, K.ramp(N, L, K.nz(N, L, 14, 6, .65, None, ob), [(.35, (.10, .07, .035)), (.7, (.24, .17, .09))]))
    alg = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', oz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 9, 5, .6, None, ob), .1)), WL - .06, WL + .04))
    c = K.mix(N, L, alg, c, K.ramp(N, L, K.nz(N, L, 40, 5, .6, None, ob), [(.3, (.025, .035, .010)), (.7, (.07, .09, .025))]))
    g = K.mth(N, L, 'ADD', 1, K.mth(N, L, 'ADD', K._grains(N, L, ob, 300, -.10, .10), K._grains(N, L, ob, 120, -.08, .08)))   # 石英的細晶粒
    cb = N.new('ShaderNodeCombineXYZ')
    for q in range(3): L.new(g, cb.inputs[q])
    c = K.mix(N, L, 1, c, cb.outputs[0], 'MULTIPLY')
    pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']
    c = K.mix(N, L, 1, c, K.ramp(N, L, pt, [(.45, (.7, .68, .64)), (.5, (1, 1, 1)), (.55, (1.08, 1.08, 1.06))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    L.new(K.mth(N, L, 'ADD', K.mth(N, L, 'SUBTRACT', .30, K.mth(N, L, 'MULTIPLY', wet, .15)), K.mth(N, L, 'MULTIPLY', K.nz(N, L, 6, 4, .6, None, ob), .2)), B.inputs['Roughness'])           # 乾的頂面微微有光（石英），濕的地方更亮
    B.inputs['Subsurface Weight'].default_value = .12; B.inputs['Subsurface Radius'].default_value = (.02, .015, .01); B.inputs['Subsurface Scale'].default_value = .05   # 乳白石一點點透光
    h = K.mth(N, L, 'SUBTRACT', K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', K.nz(N, L, 25, 8, .65, None, ob), .6), K.mth(N, L, 'MULTIPLY', vein, -.3)), K.mth(N, L, 'MULTIPLY', pit, .9))
    L.new(K.bump(N, L, h, .45, .004), B.inputs['Normal'])
    return m
WM = white_stone('ST8_WhiteStone')

# ---------- 大白石：扁圓、被水磨順，頂面寬緩（手放得上去），底下一道彎彎的細裂縫 ----------
LX, LY, LZ = 1.7, 1.2, 1.0
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=6, radius=1)
sd = Vector((3.1, 7.7, 1.9))
def crack_d(p):                                   # 到裂縫曲線（前側、離底 .28 m 左右、彎彎的）的距離
    if p.y < 0: return 9
    z0 = .30 + .07 * math.sin(p.x * 2.6 + .7) + .03 * math.sin(p.x * 7.1)
    return abs(p.z - z0) if abs(p.x) < .62 else 9
for v in bm.verts:
    d = v.co.copy()
    q = (abs(d.x) ** 3.2 + abs(d.y) ** 3.2 + abs(d.z) ** 3.2) ** (1 / 3.2); d /= q          # 有點方的圓：河石
    r = 1 + .07 * K.fb(d + sd, 1.1, 3) + .018 * K.fb(d + sd, 3.5, 3) + .007 * K.fb(d + sd, 9, 2)
    p = Vector((d.x * LX / 2 * r, d.y * LY / 2 * r, d.z * r))
    p.x += .08 * d.z; p.y -= .06 * max(0, d.z)                                               # 頂面往後歪一點，前面（溪那側）比較陡
    if p.z > 0: p.z *= .70 * (1 - .22 * (d.x ** 2 + d.y ** 2))                    # 頂面寬緩
    else: p.z *= .35                                                                         # 底下埋進溪床
    v.co = p
bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, .35 * 1.0))
for v in bm.verts:
    cd = crack_d(v.co)
    if cd < .012: v.co -= Vector((0, .010 * (1 - cd / .012), 0))                             # 細裂縫（凹進去 1 cm）
o = K.mesh_obj(bm, 'ST08_WhiteStone', WM)
bpy.context.view_layer.update(); zmax = max((o.matrix_world @ Vector(c)).z for c in o.bound_box); print('STONE TOP', round(zmax, 3))

# ---------- 旁邊幾塊黑、濕、長苔的小河石（對比：只有白石頂面是乾淨的）----------
DS = K.stone('ST8_DarkCobble', ((.035, .035, .03), (.11, .105, .09)), .08, .9, .4, 90); K.mossify(DS, 1.2, .25, .3)
for i, (x, y, s) in enumerate(((-1.05, .35, .34), (1.1, .2, .42), (.75, .85, .22), (-.55, .95, .18), (1.35, -.45, .5), (-1.3, -.5, .38))):
    c = K.rock(f'ST08_Cobble{i}', (s * 1.3, s, s * .7), DS, seed=i + 3, round_=.8, cuts=5, crack=.2, sub=4)
    c.location = (x, y, s * .12); c.rotation_euler.z = R.uniform(0, 3.14)

# Unity 用的標記：溫氣（極淡的白煙）從這裡往上冒，互動點（摸石頭）
for nm, loc in (('ST08_VFX_WarmVapour', (.1, -.05, zmax + .02)), ('ST08_Interact_Touch', (.0, .25, zmax - .05))):
    e = bpy.data.objects.new(nm, None); e.location = loc; e.empty_display_size = .15; sc.collection.objects.link(e)

# ---------- 只給渲染看：水、溪床白石子、岸 ----------
BED = bpy.data.materials.new('REF_Bed'); N, L, B = K.nodes(BED)
L.new(K.ramp(N, L, K.nz(N, L, 40, 4, .7), [(.3, (.10, .09, .07)), (.55, (.30, .28, .24)), (.75, (.5, .47, .41))]), B.inputs['Base Color'])
L.new(K.bump(N, L, K.nz(N, L, 40, 4, .7), .8, .01), B.inputs['Normal'])
bb = bmesh.new(); bmesh.ops.create_grid(bb, x_segments=2, y_segments=2, size=5); g = K.mesh_obj(bb, 'REF_Bed', BED); g.location = (0, 0, .02)
WA = bpy.data.materials.new('REF_Water'); N, L, B = K.nodes(WA)
B.inputs['Base Color'].default_value = (.55, .62, .6, 1); B.inputs['Roughness'].default_value = .02; B.inputs['Transmission Weight'].default_value = 1; B.inputs['IOR'].default_value = 1.33
L.new(K.bump(N, L, K.nz(N, L, 3, 4, .5), .15, .01), B.inputs['Normal'])
bb = bmesh.new(); bmesh.ops.create_grid(bb, x_segments=2, y_segments=2, size=5); w = K.mesh_obj(bb, 'REF_Water', WA); w.location = (0, 0, WL)
BK = bpy.data.materials.new('REF_Bank'); N, L, B = K.nodes(BK); L.new(K.ramp(N, L, K.nz(N, L, 3, 6, .65), [(.3, (.04, .045, .02)), (.7, (.12, .11, .06))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95
bb = bmesh.new(); bmesh.ops.create_cube(bb, size=1); bmesh.ops.scale(bb, vec=(8, 3, .8), verts=bb.verts); k = K.mesh_obj(bb, 'REF_Bank', BK); k.location = (0, -2.3, .2); k.rotation_euler.x = .12

dg = bpy.context.evaluated_depsgraph_get()
print('TRIS', sum(sum(len(f.vertices) - 2 for f in ob.evaluated_get(dg).data.polygons) for ob in bpy.data.objects if ob.type == 'MESH' and ob.name.startswith('ST08')))
if 'save' in AV: bpy.ops.wm.save_as_mainfile(filepath=OUT + f'ST08_WarmWhiteStone_{TAG}.blend', compress=True)
if 'render' in AV:
    sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.62, .7, .8, 1); bg.inputs[1].default_value = 1.0
    bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 2.5; s.data.color = (1, .93, .85); s.data.angle = .08; s.rotation_euler = (math.radians(55), 0, math.radians(200))
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 128; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for x in p.devices: x.use = True
    sc.cycles.device = 'GPU'; bpy.ops.object.camera_add(); c = bpy.context.object; sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = 1500, 1000
    for nm, loc, tg, ln in (('front', (0, 4.2, .9), (0, 0, .5), 40), ('q', (2.6, 2.6, 1.6), (0, 0, .55), 35), ('top', (.5, 1.1, 2.0), (0, .05, 1.1), 40), ('low', (-2.2, 2.6, .45), (.1, 0, .55), 30)):
        c.location = loc; c.data.lens = ln; c.rotation_euler = (Vector(tg) - c.location).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = OUT + f'ST08_{TAG}_{nm}.png'; bpy.ops.render.render(write_still=True)
print('ST08 DONE')
