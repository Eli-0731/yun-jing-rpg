# ST10 茶亭茶具 v001（序章：茶亭裡坐著一個老人，替自己倒茶，也替她倒了一碗……只把茶碗往她面前推了推）
#   長凳上：舊木茶盤、紫砂小壺、兩只青灰釉茶碗（一只在盤上、一只被推到盤外、凳子左段客人坐的那邊）、竹茶筒
#   地上：小陶風爐（炭還紅著）＋鐵水壺；ST10_VFX_Steam 給 Unity 放熱氣
#   座標：原點＝凳面上茶盤中心，凳子長邊沿 X，−Y＝亭子內側（客人坐的方向），地面在 z −.49
#   blender -b --factory-startup -P st10_tea.py -- [save] [render] [tag=v001]
import bpy, sys, math, random, bmesh
from mathutils import Vector
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
OUT = 'D:/chengtian/4-素材與快取/a1-scene/story/ST10_tea_set/'; AV = sys.argv
TAG = next((a[4:] for a in AV if a.startswith('tag=')), 'v001')
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
R = random.Random(1010); sc = bpy.context.scene; FL = -.49

def lathe(name, prof, mat, n=40, cap=True):
    """prof: [(r, z)] 由外底往上再回到內底；r=0 的點只放一個"""
    b = bmesh.new(); rings = []
    for r, z in prof:
        if r < 1e-5: rings.append([b.verts.new((0, 0, z))]); continue
        rings.append([b.verts.new((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z)) for k in range(n)])
    for a, c in zip(rings, rings[1:]):
        if len(a) == 1 and len(c) == 1: continue
        for k in range(n):
            if len(a) == 1: b.faces.new((a[0], c[k], c[(k + 1) % n]))
            elif len(c) == 1: b.faces.new((a[k], a[(k + 1) % n], c[0]))
            else: b.faces.new((a[k], a[(k + 1) % n], c[(k + 1) % n], c[k]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    o = K.mesh_obj(b, name, mat)
    for p in o.data.polygons: p.use_smooth = True
    return o

# ---------- 材質 ----------
def clay(name, lo, hi):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    c = K.ramp(N, L, K.nz(N, L, 9, 6, .6, None, ob), [(.3, lo), (.7, hi)])
    c = K.mix(N, L, 1, c, K._grains(N, L, ob, 900, .82, 1.12), 'MULTIPLY')
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, N.new('ShaderNodeNewGeometry').outputs['Pointiness'], .5, .56), .5), c, tuple(v * 1.35 for v in hi))   # 邊緣被手摸亮
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .5
    B.inputs['Coat Weight'].default_value = .15; B.inputs['Coat Roughness'].default_value = .4                     # 養壺養出來的潤
    L.new(K.bump(N, L, K.nz(N, L, 260, 3, .6, None, ob), .15, .0006), B.inputs['Normal'])
    return m
CL = clay('ST10_Zisha', (.10, .042, .024), (.19, .085, .048))
def glaze(name):
    """青灰釉：釉面亮、細開片、碗口薄處偏白、圈足露胎"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    c = K.ramp(N, L, K.nz(N, L, 6, 4, .6, None, ob), [(.3, (.27, .32, .27)), (.7, (.36, .41, .35))])
    vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 140; L.new(ob, vo.inputs['Vector'])
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, vo.outputs['Distance'], .0, .03)), .45), c, (.12, .13, .10))   # 開片
    sz = N.new('ShaderNodeSeparateXYZ'); L.new(ob, sz.inputs[0])
    foot = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, sz.outputs['Z'], .008, .014))
    c = K.mix(N, L, foot, c, (.30, .22, .15))
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .1
    rg = K.mix(N, L, foot, (.1, .1, .1), (.8, .8, .8)); L.new(rg, B.inputs['Roughness'])
    return m
GZ = glaze('ST10_Celadon')
TE = bpy.data.materials.new('ST10_Tea'); N, L, B = K.nodes(TE); B.inputs['Base Color'].default_value = (.10, .045, .012, 1); B.inputs['Roughness'].default_value = .03
TW = K.old_wood('ST10_TrayWood', 'X', ((.018, .011, .006), (.06, .038, .022), (.13, .085, .05)), 1.1)
BB = bpy.data.materials.new('ST10_BambooCaddy'); N, L, B = K.nodes(BB); ob = N.new('ShaderNodeTexCoord').outputs['Object']
L.new(K.ramp(N, L, K.nz(N, L, 1, 5, .6, (40, 40, 1), ob), [(.3, (.16, .10, .04)), (.7, (.30, .20, .09))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .4
IR = bpy.data.materials.new('ST10_Iron'); N, L, B = K.nodes(IR); ob = N.new('ShaderNodeTexCoord').outputs['Object']
L.new(K.ramp(N, L, K.nz(N, L, 14, 6, .65, None, ob), [(.45, (.025, .023, .022)), (.62, (.10, .045, .02))]), B.inputs['Base Color'])
B.inputs['Roughness'].default_value = .65; B.inputs['Metallic'].default_value = .5
L.new(K.bump(N, L, K.nz(N, L, 80, 4, .6, None, ob), .3, .001), B.inputs['Normal'])
ST = clay('ST10_StoveClay', (.17, .11, .07), (.30, .21, .14)); bs = next(n for n in ST.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); bs.inputs['Coat Weight'].default_value = 0; bs.inputs['Roughness'].default_value = .9
def soot_stove(m):
    """風爐燻黑：爐口上緣、火門周圍被煙燻黑；身上幾道乾裂"""
    N = m.node_tree.nodes; L = m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    src = B.inputs['Base Color'].links[0].from_socket; ob = N.new('ShaderNodeTexCoord').outputs['Object']
    sx = N.new('ShaderNodeSeparateXYZ'); L.new(ob, sx.inputs[0])
    top = K.mask(N, L, K.mth(N, L, 'ADD', sx.outputs['Z'], K.mth(N, L, 'MULTIPLY', K.nz(N, L, 18, 4, .6, None, ob), .05)), .15, .21)
    dx = K.mth(N, L, 'ABSOLUTE', sx.outputs['X']); front = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, sx.outputs['Y'], -.09, -.04)),
        K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, dx, .04, .09)), K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', sx.outputs['Z'], K.mth(N, L, 'MULTIPLY', K.nz(N, L, 14, 4, .6, None, ob), .04)), .12, .19))))
    so = K.mth(N, L, 'MAXIMUM', top, front)
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', so, .9), src, (.025, .02, .017))
    vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 9; L.new(ob, vo.inputs['Vector'])
    cr = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, vo.outputs['Distance'], 0, .012)), K.mask(N, L, K.nz(N, L, 4, 3, .5, None, ob), .55, .62))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', cr, .8), c, (.05, .035, .025))
    L.new(c, B.inputs['Base Color'])
    L.new(K.bump(N, L, cr, .5, .002, B.inputs['Normal'].links[0].from_socket), B.inputs['Normal'])
soot_stove(ST)
CH = bpy.data.materials.new('ST10_Ember'); N, L, B = K.nodes(CH); ob = N.new('ShaderNodeTexCoord').outputs['Object']
vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 30; L.new(ob, vo.inputs['Vector'])
crack = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, vo.outputs['Distance'], 0, .06))
B.inputs['Base Color'].default_value = (.02, .018, .016, 1); B.inputs['Roughness'].default_value = .9
L.new(crack, B.inputs['Emission Strength']); B.inputs['Emission Color'].default_value = (1, .22, .03, 1)
em = K.mth(N, L, 'MULTIPLY', crack, 2.5); L.new(em, B.inputs['Emission Strength'])

# ---------- 茶盤 ----------
o = K.hewn_box('ST10_Tray', (0, 0, .011), (.44, .27, .022), TW, (0, 0, .0), .25)
for x in (-.215, .215): K.hewn_box('ST10_TrayRim', (x, 0, .03), (.018, .27, .018), TW, (0, 0, 0), .2)
for y in (-.13, .13): K.hewn_box('ST10_TrayRim', (0, y, .03), (.44, .016, .018), TW, (0, 0, 0), .2)
TZ = .022

# ---------- 紫砂壺 ----------
pot = [(.0, 0), (.032, 0), (.036, .004), (.033, .006), (.040, .012), (.052, .032), (.054, .046), (.050, .060), (.040, .070), (.030, .073), (.030, .078),
       (.027, .078), (.027, .070), (.036, .064), (.046, .046), (.044, .02), (.0, .012)]
P = lathe('ST10_Teapot', pot, CL); P.location = (.09, .045, TZ)
lid = [(.0, .074), (.031, .074), (.031, .077), (.022, .086), (.010, .089), (.009, .093), (.012, .099), (.008, .106), (.0, .107)]
lathe('ST10_TeapotLid', lid, CL).location = P.location
def tube(name, pts, r0, r1, mat, nu=12):
    b = bmesh.new(); rings = []; n = len(pts)
    for i, p in enumerate(pts):
        p = Vector(p); d = (Vector(pts[min(i + 1, n - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
        u = d.orthogonal().normalized(); v = d.cross(u); r = r0 + (r1 - r0) * i / (n - 1)
        rings.append([b.verts.new(p + r * (math.cos(2 * math.pi * k / nu) * u + math.sin(2 * math.pi * k / nu) * v)) for k in range(nu)])
    for a, c in zip(rings, rings[1:]):
        for k in range(nu): b.faces.new((a[k], a[(k + 1) % nu], c[(k + 1) % nu], c[k]))
    o = K.mesh_obj(b, name, mat)
    for pp in o.data.polygons: pp.use_smooth = True
    return o
sp = [(.044 + .0065 * i, 0, .026 + .0035 * i + .0005 * i * i) for i in range(9)]               # 壺嘴：往上彎
o = tube('ST10_Spout', sp, .011, .0055, CL); o.location = P.location
hd = [(-.045 - .028 * math.sin(a), 0, .046 + .024 * math.cos(a)) for a in [math.pi * k / 14 for k in range(15)]]
o = tube('ST10_Handle', hd, .0058, .0058, CL); o.location = P.location

# ---------- 茶碗 ----------
bowl = [(.0, 0), (.022, 0), (.023, .009), (.020, .010), (.030, .016), (.042, .034), (.046, .046), (.044, .047), (.040, .036), (.028, .019), (.0, .014)]
def cup(x, y, rz, fill):
    o = lathe('ST10_Bowl', bowl, GZ); o.location = (x, y, TZ if abs(y) < .13 and abs(x) < .22 else 0); o.rotation_euler.z = rz
    t = bpy.data.meshes.new('t'); bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=40, radius=.019 + .022 * (fill - .019) / .02); bm.to_mesh(t); bm.free()
    to = bpy.data.objects.new('ST10_TeaLiquid', t); sc.collection.objects.link(to); t.materials.append(TE); to.location = (o.location.x, o.location.y, o.location.z + fill)
    return o
cup(-.07, .055, 0, .031)                     # 老人自己那碗（盤上）
cup(-.33, -.035, .4, .034)                   # 推到盤外、往客人那邊（凳子左段）的那碗（滿一點）
# 竹茶筒
o = lathe('ST10_Caddy', [(.0, 0), (.028, 0), (.028, .11), (.0, .11)], BB, 24); o.location = (.17, .085, TZ)
o = lathe('ST10_CaddyLid', [(.0, .108), (.030, .108), (.030, .126), (.0, .126)], BB, 24); o.location = (.17, .085, TZ)

# ---------- 地上：風爐＋鐵壺 ----------
FX, FY = -.35, -.42
stove = [(.0, 0), (.11, 0), (.12, .02), (.115, .20), (.10, .215), (.085, .215), (.095, .20), (.10, .03), (.0, .03)]
o = lathe('ST10_Stove', stove, ST, 32); o.location = (FX, FY, FL)
b = bmesh.new(); bmesh.ops.create_cube(b, size=1); o2 = K.mesh_obj(b, 'ST10_StoveMouthCut', ST); o2.scale = (.07, .1, .06); o2.location = (FX, FY - .1, FL + .07)
mod = o.modifiers.new('m', 'BOOLEAN'); mod.object = o2; mod.operation = 'DIFFERENCE'; o2.hide_render = True; o2.hide_viewport = True
bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='m'); bpy.data.objects.remove(o2)
for k in range(9):
    K.rock(f'ST10_Charcoal{k}', (R.uniform(.03, .05), R.uniform(.025, .04), R.uniform(.02, .03)), CH, k, .4, 2, 0, 1).location = (FX + R.uniform(-.05, .05), FY + R.uniform(-.06, .05), FL + .05 + R.uniform(0, .03))
ket = [(.0, 0), (.04, 0), (.075, .02), (.085, .05), (.08, .085), (.06, .105), (.03, .112), (.03, .118), (.0, .12)]
o = lathe('ST10_Kettle', ket, IR); o.location = (FX, FY, FL + .215)
o = tube('ST10_KettleSpout', [(.072 + .009 * i, 0, .04 + .004 * i + .0006 * i * i) for i in range(8)], .012, .007, IR); o.location = (FX, FY, FL + .215); o.rotation_euler.z = -1.3
o = tube('ST10_KettleBail', [(.06 * math.cos(a), 0, .11 + .07 * math.sin(a)) for a in [math.pi * k / 16 for k in range(17)]], .0035, .0035, IR); o.location = (FX, FY, FL + .215); o.rotation_euler.z = .3
for nm, loc in (('ST10_VFX_Steam', (FX + .09 * math.cos(-1.3) + .03, FY - .09, FL + .38)), ('ST10_Interact_Bowl', (-.33, -.035, .06))):
    e = bpy.data.objects.new(nm, None); sc.collection.objects.link(e); e.location = loc

# ---------- 只給渲染看：長凳＋地面 ----------
SB = K.old_wood('REF_BenchWood', 'X', K.WOOD_DARK, 1.2)
K.hewn_box('REF_Bench', (0, 0, -.035), (1.25, .32, .07), SB, (0, 0, 0), .4)
for x in (-.5, .5): K.hewn_box('REF_BenchLeg', (x, 0, -.27), (.09, .26, .42), SB, (0, 0, 0), .3)
GD = K.stone('REF_FloorStone') if hasattr(K, 'stone') else SB
bb = bmesh.new(); bmesh.ops.create_grid(bb, x_segments=2, y_segments=2, size=2); g = K.mesh_obj(bb, 'REF_Floor', GD); g.location.z = FL

dg = bpy.context.evaluated_depsgraph_get()
print('TRIS', sum(sum(len(f.vertices) - 2 for f in o.evaluated_get(dg).data.polygons) for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('ST10')))
if 'save' in AV: bpy.ops.wm.save_as_mainfile(filepath=OUT + f'ST10_TeaSet_{TAG}.blend', compress=True)
if 'render' in AV:
    sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.62, .7, .85, 1); bg.inputs[1].default_value = .8
    bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 3.0; s.data.color = (1, .88, .74); s.data.angle = .05; s.rotation_euler = (math.radians(55), 0, math.radians(-40))
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 160; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for x in p.devices: x.use = True
    sc.cycles.device = 'GPU'; bpy.ops.object.camera_add(); c = bpy.context.object; sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = 1500, 1000
    for nm, loc, tg, ln in (('wide', (.4, -1.7, .55), (-.08, -.12, -.12), 32), ('close', (.1, -.62, .3), (0, -.03, .04), 45), ('stove', (-.1, -1.1, -.05), (-.35, -.42, -.33), 45)):
        c.location = loc; c.data.lens = ln; c.rotation_euler = (Vector(tg) - c.location).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = OUT + f'ST10_{TAG}_{nm}.png'; bpy.ops.render.render(write_still=True)
print('ST10 DONE')
