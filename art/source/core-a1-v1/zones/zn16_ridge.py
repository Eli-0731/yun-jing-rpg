# 12/16 QR11 田埂缺口和補好的田埂（核心組接手）：每段 2 m，接村子的田埂（高 0.3 m、頂寬 0.35 m、底寬約 0.8 m）
#   a 被水沖開：缺口兩邊土塌成斜坡、底下沖出一道小溝、塌下來的土塊散在下游（+Y）
#   b 用草皮補好：中間一段是一塊塊草皮疊上去的，顏色比較深、接縫看得到
#   本地座標：田埂沿 X（−1..1），Y 橫過田埂，田面 z＝0
#   blender -b --factory-startup -P zn16_ridge.py -- <tag> [save] [norender]
import bpy, bmesh, sys, math, random
from mathutils import Vector, noise
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
ZD = 'D:/chengtian/4-素材與快取/a1-scene/zones/'
AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TAG = AV[0] if AV else 'v001'
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
H, TW, BW = .30, .35, .80


def ss(a, b, x):
    t = max(0., min(1., (x - a) / (b - a))); return t * t * (3 - 2 * t)


# ---------------- 材質：掃描泥（brown_mud_02），濕的地方深、補的草皮土更深更黑 ----------------
M = bpy.data.materials.new('ZN16_RidgeMud'); N, L, B = K.nodes(M)
tc = N.new('ShaderNodeTexCoord').outputs['Object']; mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / 1.4,) * 3; L.new(tc, mp.inputs['Vector'])
P = 'D:/chengtian/4-素材與快取/polyhaven-ground/brown_mud_02_'
def tex(f, cs):
    t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(P + f, check_existing=True); t.image.colorspace_settings.name = cs
    t.projection = 'BOX'; t.projection_blend = .3; L.new(mp.outputs['Vector'], t.inputs['Vector']); return t
c_ = tex('diff_2k.png', 'sRGB'); r_ = tex('rough_2k.png', 'Non-Color'); n_ = tex('nor_gl_2k.png', 'Non-Color')
wet = N.new('ShaderNodeAttribute'); wet.attribute_name = 'wet'; fix = N.new('ShaderNodeAttribute'); fix.attribute_name = 'fix'
c = K.mix(N, L, 1, c_.outputs['Color'], (.62, .52, .38), 'MULTIPLY')
c = K.mix(N, L, wet.outputs['Fac'], c, K.mix(N, L, 1, c, (.45, .4, .34), 'MULTIPLY'))                   # 沖過水的濕泥
c = K.mix(N, L, fix.outputs['Fac'], c, K.mix(N, L, 1, c, (.36, .3, .23), 'MULTIPLY'))                   # 補上的新土、草皮底下的黑土
L.new(c, B.inputs['Base Color'])
L.new(K.mth(N, L, 'SUBTRACT', r_.outputs['Color'], K.mth(N, L, 'MULTIPLY', wet.outputs['Fac'], .18), True), B.inputs['Roughness'])
nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = .9; L.new(n_.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], B.inputs['Normal'])
MG = K.leaf_mat('ZN16_RidgeGrass', (.03, .055, .012), (.10, .15, .04), (.14, .19, .06), 0, .3, .6)
MS = K.leaf_mat('ZN16_SodGrass', (.05, .09, .02), (.16, .25, .06), (.2, .3, .08), 0, .3, .6)        # 草皮上的草：短、密一點、顏色深一點


def ridge(name, ox, kind, seed):
    R = random.Random(seed); sd = Vector((seed * 1.7, seed * .9, 0))
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root); root.location = (ox, 0, 0)
    def base(x, y):
        hb = H * ss(BW / 2, TW / 2 + .03, abs(y + .015 * noise.noise(Vector((x * 3, 0, 1)) + sd)))
        return hb + .012 * noise.noise(Vector((x * 4, y * 4, 0)) + sd) + .006 * noise.noise(Vector((x * 14, y * 14, 2)) + sd)
    def z_of(x, y):
        z = base(x, y); w = 0.; f = 0.
        if kind == 'breach':
            gx = x + .05 * noise.noise(Vector((y * 3, 0, 4)) + sd)
            open_ = ss(.62, .18, abs(gx) * (1 + .25 * max(0, y)))              # 缺口：越往下游（+Y）越寬
            z = z * (1 - open_)
            ch = .09 * math.exp(-(gx / (.22 + .12 * max(0, y))) ** 2) * ss(-1.0, -.4, y) * ss(1.25, .5, y)   # 沖出的小溝，往下游展開變淺
            z -= ch
            if y > .3: z += .035 * math.exp(-((abs(gx) - .45) / .18) ** 2) * ss(1.1, .4, y)               # 下游兩側沖出來的淤泥扇
            w = min(1, open_ * 1.3 + ch / .06)
        if kind == 'sod':
            k = ss(.6, .42, abs(x))
            z = base(x, y) * (1 - k) + (base(x, y) * 1.06 + .02) * k
            if k > .02 and z > .04:                                                # 草皮塊：30 × 25 cm，一塊塊接縫往下凹
                bu = (x + .6) / .3 + (.5 if int(y / .25 + 10) % 2 else 0); bv = y / .25
                e = min(abs(bu - round(bu)), abs(bv - round(bv)))
                bi = (round(bu), round(bv)); off = .018 * noise.noise(Vector((bi[0] * 1.37, bi[1] * 2.11, 7)))
                z += off * k - .05 * ss(.14, .0, e) * k                  # 每塊高低不一、接縫凹下去
            f = k
        return z, w, f
    X0, X1, Y0, Y1, S = -1.0, 1.0, -.95, .95, .01
    nx, ny = int((X1 - X0) / S), int((Y1 - Y0) / S)
    bm = bmesh.new(); vs = []; WA = []; FA = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = X0 + i * S, Y0 + j * S; z, w, f = z_of(x, y)
            edge = ss(.72, .95, abs(y)); z = z * (1 - edge) - .01 * edge                  # 兩側邊緣貼回田面（放進村子時藏在田泥底下）
            vs.append(bm.verts.new((x, y, z))); WA.append(w); FA.append(f)
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i; bm.faces.new((vs[a], vs[a + 1], vs[a + nx + 2], vs[a + nx + 1]))
    o = K.mesh_obj(bm, name + '_Mud', M); o.parent = root
    for nm_, vals in (('wet', WA), ('fix', FA)):
        at = o.data.attributes.new(nm_, 'FLOAT', 'POINT'); at.data.foreach_set('value', vals)
    # 草：田埂頂和兩坡長草；缺口裡沒有；補的那段是短草一塊塊
    gb = K.LeafBuf(); sb = K.LeafBuf()
    for _ in range(520):
        x, y = R.uniform(-.98, .98), R.gauss(0, .16)
        if abs(y) > .38: continue
        z, w, f = z_of(x, y)
        if kind == 'breach' and w > .15: continue
        if kind == 'sod' and f > .5: continue
        K.grass(gb, (x, y, z - .01), R, h=R.uniform(.06, .19), n=R.randint(6, 12), spread=.04, dry=.22, w=.004)
    if kind == 'sod':
        for _ in range(520):
            x, y = R.uniform(-.42, .42), R.uniform(-.3, .3); z, w, f = z_of(x, y)
            if f < .5 or z < .05: continue
            bu = (x + .6) / .3 + (.5 if int(y / .25 + 10) % 2 else 0); bv = y / .25
            if min(abs(bu - round(bu)), abs(bv - round(bv))) < .16: continue          # 接縫上不長草
            K.grass(sb, (x, y, z - .005), R, h=R.uniform(.035, .075), n=R.randint(8, 14), spread=.035, dry=.05, w=.0035)
        so = sb.build(name + '_SodGrass', MS); so.parent = root
    go = gb.build(name + '_Grass', MG); go.parent = root
    # 缺口塌下來的土塊（散在溝裡和下游）
    if kind == 'breach':
        for i in range(16):
            x = R.gauss(0, .3); y = R.uniform(-.2, .9); s = R.uniform(.05, .14)
            z, w, f = z_of(x, y)
            cl = K.rock(f'{name}_Clod{i}', (s * 1.3, s, s * .65), M, seed=seed + i, round_=.7, cuts=5, crack=.2, sub=3)
            at = cl.data.attributes.new('wet', 'FLOAT', 'POINT'); at.data.foreach_set('value', [.7] * len(cl.data.vertices))
            cl.location = (x, y, z + s * .15); cl.rotation_euler = (R.uniform(-.4, .4), R.uniform(-.4, .4), R.uniform(0, 6.28)); cl.parent = root
    print('RIDGE', name, flush=True)
    return root


ridge('QR11a_RidgeBreach', -1.3, 'breach', 1611)
ridge('QR11b_RidgeSodRepair', 1.3, 'sod', 1622)

# ---------------- 預覽：兩邊田的泥面和淺水 ----------------
sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (.62, .76, .95, 1); bg.inputs[1].default_value = 1.0
sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 4.5; sun.color = (1, .95, .86); sun.angle = .012; so = bpy.data.objects.new('Sun', sun); sc.collection.objects.link(so)
so.rotation_euler = (math.radians(47), 0, math.radians(-34))
def plane(nm, z, mat, x0=-4, x1=4, y0=-3, y1=3):
    me = bpy.data.meshes.new(nm); me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)]); me.materials.append(mat)
    o = bpy.data.objects.new(nm, me); sc.collection.objects.link(o); return o
PM = bpy.data.materials.new('PREVIEW_Paddy'); N, L, B = K.nodes(PM); B.inputs['Base Color'].default_value = (.06, .05, .035, 1); B.inputs['Roughness'].default_value = .8
PW = bpy.data.materials.new('PREVIEW_Water'); N, L, B = K.nodes(PW); B.inputs['Base Color'].default_value = (.5, .55, .45, 1); B.inputs['Roughness'].default_value = .03
B.inputs['Transmission Weight'].default_value = 1; B.inputs['IOR'].default_value = 1.33
for (a0, a1, b0, b1) in ((-4, 4, -3, -.95), (-4, 4, .95, 3), (-4, -2.3, -.95, .95), (2.3, 4, -.95, .95), (-.3, .3, -.95, .95)):
    plane('PREVIEW_Paddy', -.008, PM, a0, a1, b0, b1)                      # 田埂網格底下不放平面（缺口的溝才看得到）
plane('PREVIEW_WaterUp', .045, PW, y0=-3, y1=-.6)      # 上游那塊田還有水；下游（缺口流出去那邊）乾了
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
    bpy.ops.wm.save_as_mainfile(filepath=ZD + f'ZN16_Ridge_{TAG}.blend', compress=True)
if 'norender' not in AV:
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    shots = {'A': ((0, 3.6, 1.6), (0, 0, .1), 32),            # 下游往上看兩段
             'B': ((-1.0, 1.6, .7), (-1.3, 0, .05), 34),        # 近看缺口
             'C': ((1.9, -1.4, .75), (1.3, 0, .2), 34)}         # 近看草皮補的
    for k, (loc, tg, ln) in shots.items():
        cam.location = loc; cam.data.lens = ln; cam.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = ZD + f'zn16_{TAG}_{k}.png'; bpy.ops.render.render(write_still=True); print('SHOT', k, flush=True)
print('ZN16 DONE')
