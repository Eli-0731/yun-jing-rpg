# 12/16 QR12 水回來以後長出的水草和濕痕（核心組接手）：放在 QS01 大石的水線（z＝0.30）上要剛好
#   a 貼石頭長的嫩綠短水草（一叢，順水倒向下游 +X）
#   b 在水面漂著拖長的水草（帶狀）
#   c 石縫裡冒出的燈心草（直立細桿）
#   d 濕痕：QS01 L1 大石水線上下一圈（貼著石頭的薄殼：水線以下濕黑、水線上一條淺色水垢、下緣一圈青綠藻）
#   blender -b --factory-startup -P zn17_waterweed.py -- <tag> [save] [norender]
import bpy, bmesh, sys, math, random
from mathutils import Vector, Matrix, noise
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
ZD = 'D:/chengtian/4-素材與快取/a1-scene/zones/'
AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TAG = AV[0] if AV else 'v001'
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene; R = random.Random(1612)
WL = .30

# ---------------- QS01 大石（John 的，只拿來對位置和做濕痕殼；存檔時不帶） ----------------
bpy.ops.import_scene.gltf(filepath='D:/chengtian/4-素材與快取/a1-scene/team-assets/QS01/QS01_L1_v002.glb')
rock = max([o for o in bpy.context.selected_objects if o.type == 'MESH'], key=lambda o: len(o.data.vertices))
for o in list(bpy.context.selected_objects):
    if o.type == 'MESH' and o is not rock: bpy.data.objects.remove(o, do_unlink=True)
rock.name = 'PREVIEW_QS01'
bpy.context.view_layer.update()
RM = rock.matrix_world.copy()
from mathutils.bvhtree import BVHTree
dg = bpy.context.evaluated_depsgraph_get(); re = rock.evaluated_get(dg).to_mesh()
RV = [RM @ v.co for v in re.vertices]; RP = [tuple(p.vertices) for p in re.polygons]
BVH = BVHTree.FromPolygons(RV, RP)
print('ROCK', rock.name, len(RV), [round(v, 2) for v in rock.dimensions], flush=True)


def hit_side(ang, z):
    """從外面往石頭中心水平打一條射線，回傳石頭表面點與法線"""
    d = Vector((math.cos(ang), math.sin(ang), 0)); o = Vector((0, 0, z)) + d * 4
    loc, nrm, _, _ = BVH.ray_cast(o, -d)
    return loc, nrm


# ---------------- 材質 ----------------
MW = K.leaf_mat('ZN17_WaterWeed', (.03, .05, .012), (.09, .14, .035), (.13, .17, .05), 0, .35, .65)        # 嫩綠、半透光、水面有光澤
MR = K.leaf_mat('ZN17_Rush', (.04, .07, .02), (.15, .22, .07), (.25, .28, .12), 0, .25, .55)
# 濕痕殼：只畫顏色、靠 alpha 淡出（貼在石頭外 3 mm）
MRG = bpy.data.materials.new('ZN17_WetRing'); N, L, B = K.nodes(MRG)
hz = N.new('ShaderNodeAttribute'); hz.attribute_name = 'hz'                                            # 離水線高度（m）
nzv = K.nz(N, L, 6, 5, .6)
wetk = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', hz.outputs['Fac'], K.mth(N, L, 'MULTIPLY', nzv, .09)), .05, .22))     # 水線以下：濕
hzn = K.mth(N, L, 'ADD', hz.outputs['Fac'], K.mth(N, L, 'MULTIPLY', K.nz(N, L, 3, 4, .6), .05))
scale = K.mth(N, L, 'MULTIPLY', K.mask(N, L, hzn, .2, .215), K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, hzn, .225, .25)))   # 水線上：一條淺色水垢
scale = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', scale, K.mask(N, L, K.nz(N, L, 14, 4, .6), .42, .6)), .25)
alg = K.mth(N, L, 'MULTIPLY', K.mask(N, L, hz.outputs['Fac'], -.09, -.04), K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, hz.outputs['Fac'], -.01, .01)))   # 水線下一圈青綠藻
alg = K.mth(N, L, 'MULTIPLY', alg, K.mask(N, L, K.nz(N, L, 9, 6, .7), .42, .58))
col = K.mix(N, L, alg, (.045, .04, .032), K.ramp(N, L, K.nz(N, L, 40, 4, .6), [(.3, (.03, .07, .015)), (.7, (.09, .16, .03))]))
col = K.mix(N, L, scale, col, (.30, .29, .26))
L.new(col, B.inputs['Base Color'])
L.new(K.mix(N, L, wetk, (.8, .8, .8), (.48, .48, .48)), B.inputs['Roughness'])
alpha = K.mth(N, L, 'MAXIMUM', K.mth(N, L, 'MULTIPLY', wetk, .9), K.mth(N, L, 'MAXIMUM', scale, alg))
alpha = K.mth(N, L, 'MULTIPLY', alpha, K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, hz.outputs['Fac'], -.2, -.28)))      # 再下面泡在水裡，不用畫
alpha = K.mth(N, L, 'MULTIPLY', alpha, K.mask(N, L, hz.outputs['Fac'], -.3, -.22))
L.new(alpha, B.inputs['Alpha'])
try: MRG.surface_render_method = 'DITHERED'
except Exception: pass


def root(name, loc):
    r = bpy.data.objects.new(name, None); sc.collection.objects.link(r); r.location = loc; return r


# ---------------- a 貼石頭的短水草：從石腳水線長出，被水沖得倒向下游 ----------------
def tuft_clump(buf, base, out, n, ln=(.12, .3)):
    flow = Vector((1, 0, 0))
    for _ in range(n):
        p = base + Vector((R.gauss(0, .05), R.gauss(0, .05), R.uniform(.0, .03)))
        d = (out * R.uniform(.3, .7) + flow * R.uniform(.6, 1.2) + Vector((0, 0, R.uniform(.35, .8)))).normalized()
        sd = d.cross(Vector((0, 0, 1))).normalized(); up = sd.cross(d)
        g = R.uniform(.85, 1.2)
        buf.leaf(p, d, sd, up, R.uniform(*ln), R.uniform(.006, .012), K.BLADE, .35, .1, R.uniform(.25, .6), (.7 * g, .8 * g, .6 * g), (1.2 * g, 1.25 * g, .9 * g), 9, 2, R.uniform(-.6, .6))


# 放在石頭下游側（+X）水線上
for nm, ang, n in (('QR12a_WeedTuft', math.radians(-20), 70),):
    loc, nrm = hit_side(ang, WL + .01)
    r = root(nm, loc); b = K.LeafBuf(); tuft_clump(b, Vector((0, 0, 0)), Vector((nrm.x, nrm.y, 0)).normalized(), n)
    o = b.build(nm + '_Blades', MW); o.parent = r

# ---------------- b 漂在水面拖長的水草帶 ----------------
loc, nrm = hit_side(math.radians(15), WL - .03)
r = root('QR12b_WeedStreamer', loc); b = K.LeafBuf()
for k in range(28):
    p = Vector((R.gauss(0, .04), R.gauss(0, .06), R.uniform(-.04, 0)))
    ln = R.uniform(.35, .8); d = Vector((1, R.gauss(0, .12), 0)).normalized()
    sd = Vector((-d.y, d.x, 0)); up = Vector((0, 0, 1))
    g = R.uniform(.85, 1.15)
    b.leaf(p, d, sd, up, ln, R.uniform(.01, .02), lambda u: (1 - u ** 3) * (.6 + .4 * min(1, u * 6)), .05, R.uniform(-.05, .05), .0, (.6 * g, .75 * g, .5 * g), (1.1 * g, 1.2 * g, .8 * g), 14, 2, R.uniform(-.3, .3))
o = b.build('QR12b_WeedStreamer_Blades', MW); o.parent = r

# ---------------- c 石縫裡冒出的燈心草 ----------------
loc, nrm = hit_side(math.radians(-110), WL + .02)
r = root('QR12c_Rush', loc + Vector((nrm.x, nrm.y, 0)) * .05); b = K.LeafBuf()
for k in range(36):
    p = Vector((R.gauss(0, .03), R.gauss(0, .03), 0))
    d = Vector((R.gauss(0, .12), R.gauss(0, .12), 1)).normalized(); sd = d.cross(Vector((1, 0, 0))).normalized(); up = sd.cross(d)
    g = R.uniform(.85, 1.2)
    b.leaf(p, d, sd, up, R.uniform(.35, .7), .0045, lambda u: 1 - u * .85, 0, 0, R.uniform(.02, .12), (.7 * g, .75 * g, .55 * g), (1.25 * g, 1.15 * g, .7 * g), 8, 1, 0)
o = b.build('QR12c_Rush_Stems', MR); o.parent = r

# ---------------- d 濕痕殼：複製 QS01 水線上下 ±0.3 m 的面，往外推 3 mm ----------------
bm = bmesh.new(); bm.from_mesh(re)
bm.transform(RM)
near = [e for e in bm.edges if min(v.co.z for v in e.verts) < WL + .4 and max(v.co.z for v in e.verts) > WL - .5]
bmesh.ops.subdivide_edges(bm, edges=near, cuts=4, use_grid_fill=True)
kill = [f for f in bm.faces if not (WL - .32 < f.calc_center_median().z < WL + .3)]
bmesh.ops.delete(bm, geom=kill, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.normal_update()
cen = sum(RV, Vector()) / len(RV); cen.z = WL
nin = 0
for v in bm.verts:
    out = v.co - cen
    nn = v.normal if v.normal.dot(out) > 0 else -v.normal
    if v.normal.dot(out) <= 0: nin += 1
    v.co += nn * .006
print('SHELL verts', len(bm.verts), 'flipped', nin, flush=True)
for f in bm.faces: f.smooth = True
ring = K.mesh_obj(bm, 'QR12d_WetRing_QS01L1', MRG)
for pg in ring.data.polygons: pg.use_smooth = True
at = ring.data.attributes.new('hz', 'FLOAT', 'POINT'); at.data.foreach_set('value', [v.co.z - WL for v in ring.data.vertices])
rock.evaluated_get(dg).to_mesh_clear()

# ---------------- 預覽 ----------------
sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (.62, .76, .95, 1); bg.inputs[1].default_value = 1.0
sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 4.5; sun.color = (1, .95, .86); sun.angle = .012; so = bpy.data.objects.new('Sun', sun); sc.collection.objects.link(so)
so.rotation_euler = (math.radians(47), 0, math.radians(-34))
def plane(nm, z, mat, s=6):
    me = bpy.data.meshes.new(nm); me.from_pydata([(-s, -s, z), (s, -s, z), (s, s, z), (-s, s, z)], [], [(0, 1, 2, 3)]); me.materials.append(mat)
    o = bpy.data.objects.new(nm, me); sc.collection.objects.link(o); return o
PB = bpy.data.materials.new('PREVIEW_Bed'); N, L, B = K.nodes(PB); B.inputs['Base Color'].default_value = (.09, .08, .06, 1)
PW = bpy.data.materials.new('PREVIEW_Water'); N, L, B = K.nodes(PW); B.inputs['Base Color'].default_value = (.55, .62, .55, 1); B.inputs['Roughness'].default_value = .03
B.inputs['Transmission Weight'].default_value = 1; B.inputs['IOR'].default_value = 1.33
plane('PREVIEW_Bed', -.25, PB); plane('PREVIEW_Water', WL, PW)
try: sc.render.engine = 'CYCLES'
except TypeError: pass
try:
    pf = bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type = 'OPTIX'; pf.get_devices()
    for x_ in pf.devices: x_.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print(e)
sc.cycles.samples = 96; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 1600, 900
sc.view_settings.view_transform = 'AgX'
if 'save' in AV:
    for o in [o for o in bpy.data.objects if o.name.startswith(('PREVIEW_', 'Sun'))]: bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=ZD + f'ZN17_WaterWeed_{TAG}.blend', compress=True)
if 'norender' not in AV:
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    shots = {'A': ((3.2, -2.6, 1.3), (0, 0, .35), 30),         # 下游斜看整顆石頭
             'B': ((1.9, -.9, .62), (.9, -.3, .3), 34),          # 近看下游側水草
             'C': ((-1.2, -2.6, .9), (-.3, -.6, .4), 34)}        # 近看燈心草和濕痕
    for k, (loc, tg, ln) in shots.items():
        cam.location = loc; cam.data.lens = ln; cam.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = ZD + f'zn17_{TAG}_{k}.png'; bpy.ops.render.render(write_still=True); print('SHOT', k, flush=True)
print('ZN17 DONE')
