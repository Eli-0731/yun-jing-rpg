# 12/16 QR01 乾掉的溪床地塊（核心組接手）：每塊 4 × 4 m，邊緣不規則、往下沉進地裡，可以互相接
#   五塊：a 純龜裂、b 卵石多（白色水垢線）、c 乾死水草黏成一片、d 低處一灘淺水、e 混合
#   泥皮做法沿用 ST12（細網格直接壓出裂縫、泥皮邊緣翹起），顏色改成村子白天的暖灰褐
#   blender -b --factory-startup -P zn15_drybed.py -- <tag> [save] [norender]
import bpy, bmesh, sys, math, random
from mathutils import Vector, noise
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
ZD = 'D:/chengtian/4-素材與快取/a1-scene/zones/'
AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TAG = AV[0] if AV else 'v001'
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
HALF, PS = 2.0, .01                     # 半邊長、網格

# ---------------- 材質 ----------------
MUD = bpy.data.materials.new('ZN15_DryMud'); N, L, B = K.nodes(MUD); ob = N.new('ShaderNodeTexCoord').outputs['Object']
ck = N.new('ShaderNodeAttribute'); ck.attribute_name = 'ck'          # 裂縫
wt = N.new('ShaderNodeAttribute'); wt.attribute_name = 'wet'         # 水窪邊的濕泥
cu = N.new('ShaderNodeAttribute'); cu.attribute_name = 'curl'        # 翹起的泥皮邊
c = K.ramp(N, L, K.nz(N, L, 2.5, 6, .6, None, ob), [(.25, (.10, .075, .05)), (.5, (.15, .115, .075)), (.75, (.21, .165, .11))])      # 乾泥：暖灰褐
c = K.mix(N, L, 1, c, K._grains(N, L, ob, 300, .8, 1.12), 'MULTIPLY')
c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', cu.outputs['Fac'], .35), c, (.27, .22, .155))                    # 翹起的邊曬得比較淺
crust = K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 3.5, 5, .6, None, ob), .58, .66), .55)
c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', crust, .6), c, (.33, .31, .27))                                                             # 一塊塊灰白的水垢殼
c = K.mix(N, L, ck.outputs['Fac'], c, (.018, .014, .01))                                             # 裂縫底下深色
c = K.mix(N, L, wt.outputs['Fac'], c, (.075, .06, .042))                                              # 濕泥
c = K.mix(N, L, 1, c, (.7, .66, .6), 'MULTIPLY')
L.new(c, B.inputs['Base Color'])
L.new(K.mix(N, L, wt.outputs['Fac'], (.93, .93, .93), (.35, .35, .35)), B.inputs['Roughness'])
L.new(K.bump(N, L, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', K.nz(N, L, 60, 5, .6, None, ob), .3), K.mth(N, L, 'MULTIPLY', cu.outputs['Fac'], .0)), .35, .01), B.inputs['Normal'])

PB = K.stone('ZN15_Pebble', ((.05, .045, .038), (.10, .09, .075), (.16, .145, .12)), .02, .15, .2, 130)
N, L = PB.node_tree.nodes, PB.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
_gp = 'D:/chengtian/tooling/textures/Granite002B/Granite002B_2K-JPG_'          # 掃描花崗岩（村裡石頭同一套），溪石偏暖灰
_ob = N.new('ShaderNodeTexCoord').outputs['Object']; _mp = N.new('ShaderNodeMapping'); _mp.inputs['Scale'].default_value = (2.2, 2.2, 2.2); L.new(_ob, _mp.inputs['Vector'])
def _gi(f, cs):
    t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(_gp + f, check_existing=True); t.image.colorspace_settings.name = cs
    t.projection = 'BOX'; t.projection_blend = .35; L.new(_mp.outputs['Vector'], t.inputs['Vector']); return t
_gc = _gi('Color.jpg', 'sRGB'); _gn = _gi('NormalGL.jpg', 'Non-Color')
src = K.mix(N, L, 1, _gc.outputs['Color'], (.36, .31, .26), 'MULTIPLY')
src = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.normal_z(N, L), .55, .95), .45), src, (.24, .2, .15))      # 朝上的面落一層乾泥灰
_nm = N.new('ShaderNodeNormalMap'); _nm.inputs['Strength'].default_value = .8; L.new(_gn.outputs['Color'], _nm.inputs['Color']); L.new(_nm.outputs['Normal'], B.inputs['Normal'])
hz = N.new('ShaderNodeAttribute'); hz.attribute_name = 'hz'           # 離泥面的高度（m）
line = K.mth(N, L, 'MULTIPLY', K.mask(N, L, hz.outputs['Fac'], .002, .006), K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, hz.outputs['Fac'], .011, .016)))
line = K.mth(N, L, 'MULTIPLY', line, K.mask(N, L, K.nz(N, L, 9, 4, .6), .3, .45))
film = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, hz.outputs['Fac'], .0, .006))                        # 泥面附近一層乾泥膜
cc = K.mix(N, L, K.mth(N, L, 'MULTIPLY', film, .7), src, (.24, .19, .13))
cc = K.mix(N, L, K.mth(N, L, 'MULTIPLY', line, .75), cc, (.48, .46, .41))                              # 白色水垢線
L.new(cc, B.inputs['Base Color'])

WD = bpy.data.materials.new('ZN15_DeadWeed'); N, L, B = K.nodes(WD); WD.use_backface_culling = False
L.new(K.ramp(N, L, K.nz(N, L, 20, 4, .6), [(.3, (.06, .05, .035)), (.7, (.15, .125, .085))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .85

WT = bpy.data.materials.new('ZN15_Puddle'); N, L, B = K.nodes(WT)
B.inputs['Base Color'].default_value = (.5, .48, .4, 1); B.inputs['Roughness'].default_value = .02
B.inputs['Transmission Weight'].default_value = 1.0; B.inputs['IOR'].default_value = 1.33
L.new(K.bump(N, L, K.nz(N, L, 6, 3, .5), .06, .01), B.inputs['Normal'])


# ---------------- 掃描龜裂泥（Poly Haven mud_cracked_dry_03，1.5 m 見方，CC0）：高度圖直接壓出裂縫，顏色、法線、粗糙度用同一張 ----------------
import numpy as np
PH = 'D:/chengtian/4-素材與快取/polyhaven-ground/mud_cracked_dry_03_'; TS = 1.5
_di = bpy.data.images.load(PH + 'disp_2k.jpg', check_existing=True); _di.colorspace_settings.name = 'Non-Color'
DW, DH = _di.size; DISP = np.array(_di.pixels[:], dtype=np.float32).reshape(DH, DW, 4)[:, :, 0]
for _ in range(2):                                     # 稍微模糊（1 cm 網格取樣不會鋸齒）
    DISP = (DISP + np.roll(DISP, 3, 0) + np.roll(DISP, -3, 0) + np.roll(DISP, 3, 1) + np.roll(DISP, -3, 1)) / 5
DLO, DHI = float(np.percentile(DISP, 2)), float(np.percentile(DISP, 98))
def disp(u, v):
    fx = (u % 1) * DW; fy = (v % 1) * DH; x0 = int(fx) % DW; y0 = int(fy) % DH; x1 = (x0 + 1) % DW; y1 = (y0 + 1) % DH; tx = fx - int(fx); ty = fy - int(fy)
    d = (DISP[y0, x0] * (1 - tx) + DISP[y0, x1] * tx) * (1 - ty) + (DISP[y1, x0] * (1 - tx) + DISP[y1, x1] * tx) * ty
    return min(1, max(0, (d - DLO) / (DHI - DLO)))
MUD = bpy.data.materials.new('ZN15_ScanMud'); N, L, B = K.nodes(MUD)
uv = N.new('ShaderNodeUVMap').outputs['UV']
def _img(f, cs):
    t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(PH + f, check_existing=True); t.image.colorspace_settings.name = cs; L.new(uv, t.inputs['Vector']); return t
_c = _img('diff_2k.jpg', 'sRGB'); _n = _img('nor_gl_2k.jpg', 'Non-Color'); _r = _img('rough_2k.jpg', 'Non-Color')
wt = N.new('ShaderNodeAttribute'); wt.attribute_name = 'wet'
hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .85; hs.inputs['Value'].default_value = .42; L.new(_c.outputs['Color'], hs.inputs['Color'])   # 掃描偏橘偏亮，壓成村子的暖灰褐
c = K.mix(N, L, 1, hs.outputs['Color'], K.ramp(N, L, K.nz(N, L, .9, 4, .5), [(.3, (.72, .66, .58)), (.7, (.95, .88, .78))]), 'MULTIPLY')    # 大塊深淺
c = K.mix(N, L, wt.outputs['Fac'], c, (.075, .06, .042))
L.new(c, B.inputs['Base Color'])
L.new(K.mix(N, L, wt.outputs['Fac'], _r.outputs['Color'], (.35, .35, .35)), B.inputs['Roughness'])
nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.0; L.new(_n.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], B.inputs['Normal'])


# ---------------- 一塊地 ----------------
def tile(name, ox, seed, kind):
    R = random.Random(seed); sd = Vector((seed * 3.7, seed * 1.3, 0))
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root); root.location = (ox, 0, 0)
    PX, PY = (R.uniform(-.8, .8), R.uniform(-.8, .8))
    pud = kind in ('pud', 'mix'); prad = 1.0 if kind == 'pud' else .55; pdep = .07 if kind == 'pud' else .045
    def h(x, y):
        z = .035 * noise.noise(Vector((x * .7, y * .7, 0)) + sd) + .012 * noise.noise(Vector((x * 2.3, y * 2.3, 1)) + sd)
        if kind == 'mix': z -= .04 * math.exp(-((x * .3 + y - .2 * math.sin(x * 1.3)) / .7) ** 2)        # 一道淺淺的舊水路
        if pud:
            d2 = ((x - PX) ** 2 + (y - PY) ** 2 * 1.6) / prad ** 2 + .25 * noise.noise(Vector((x * 1.8, y * 1.8, 4)) + sd)
            z -= pdep * math.exp(-d2 * 1.6)
        return z
    WL = (h(PX, PY) + pdep * .45) if pud else -9                     # 水窪水面
    ou, ov, rot = R.random(), R.random(), R.choice((0, 1, 2, 3)); ca, sa = [(1, 0), (0, 1), (-1, 0), (0, -1)][rot]
    def tuv(x, y): return ((ca * x - sa * y) / TS + ou, (sa * x + ca * y) / TS + ov)
    n = int(2 * HALF / PS); bm = bmesh.new(); vv = []; A = {'wet': []}; ed = []; UVS = []
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = -HALF + i * PS, -HALF + j * PS
            u, v = tuv(x, y); dd = disp(u, v)
            z0 = h(x, y); wet = 0.0
            if pud: wet = max(0, min(1, (WL + .025 - z0) / .03))       # 水窪附近：泥還濕，裂縫被泥糊平
            q = max(abs(x), abs(y)) / HALF + .07 * noise.noise(Vector((x * 1.3, y * 1.3, 5)) + sd) + .03 * noise.noise(Vector((x * 4, y * 4, 6)) + sd)
            edge = min(1, max(0, (q - .84) / .14))                     # 四邊不規則、往下沉進地裡
            z = z0 + .02 + ((dd - .65) * .055 * (1 - wet * .85)) * (1 - edge) - .10 * edge
            vv.append(bm.verts.new((x, y, z))); ed.append(edge); A['wet'].append(wet); UVS.append((u, v))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            if min(ed[a], ed[a + 1], ed[a + n + 1], ed[a + n + 2]) > .98: continue
            bm.faces.new((vv[a], vv[a + 1], vv[a + n + 2], vv[a + n + 1]))
    bm.verts.index_update()
    used = [v for v in bm.verts if v.link_faces]; idx = {v.index: k for k, v in enumerate(used)}
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    o = K.mesh_obj(bm, name + '_Mud', MUD); o.parent = root
    for k_, vals in A.items():
        at = o.data.attributes.new(k_, 'FLOAT', 'POINT'); at.data.foreach_set('value', [vals[i] for i in sorted(idx, key=idx.get)])
    order = sorted(idx, key=idx.get); ul = o.data.uv_layers.new(name='UVMap')
    for lp in o.data.loops: ul.data[lp.index].uv = UVS[order[lp.vertex_index]]
    if pud:                                                            # 一灘淺水
        bmw = bmesh.new(); m_ = 40; wv = {}
        for j in range(m_ + 1):
            for i in range(m_ + 1):
                x, y = PX - prad * 1.3 + i * prad * 2.6 / m_, PY - prad * 1.3 + j * prad * 2.6 / m_
                if h(x, y) + .02 < WL + .004: wv[i, j] = bmw.verts.new((x, y, WL))
        for (i, j), v in list(wv.items()):
            if (i + 1, j) in wv and (i + 1, j + 1) in wv and (i, j + 1) in wv: bmw.faces.new((v, wv[i + 1, j], wv[i + 1, j + 1], wv[i, j + 1]))
        bmesh.ops.delete(bmw, geom=[v for v in bmw.verts if not v.link_faces], context='VERTS')
        w = K.mesh_obj(bmw, name + '_Puddle', WT); w.parent = root
    # 卵石：露出一半，水垢線剛好在泥面上
    npb = {'plain': 10, 'pebble': 75, 'weed': 22, 'pud': 30, 'mix': 45}[kind]; peb = []
    for i in range(npb):
        x, y = R.uniform(-HALF * .8, HALF * .8), R.uniform(-HALF * .8, HALF * .8)
        s = R.choice((R.uniform(.04, .09), R.uniform(.06, .13), R.uniform(.09, .18), R.uniform(.14, .26)))
        sz = s * R.uniform(.5, .72)
        p = K.rock(f'{name}_Pebble{i}', (s * R.uniform(1.1, 1.5), s, sz), PB, seed=seed * 100 + i, round_=.9, cuts=4, crack=.1, sub=3)
        gz = h(x, y) + .02; bury = R.uniform(.05, .3) * sz
        p.location = (x, y, gz + sz / 2 - bury - sz / 2 * .0); p.rotation_euler = (R.uniform(-.15, .15), R.uniform(-.15, .15), R.uniform(0, 6.28))
        lz = gz - p.location.z                                         # 泥面在石頭的本地高度（忽略小傾斜）
        at = p.data.attributes.new('hz', 'FLOAT', 'POINT'); at.data.foreach_set('value', [v.co.z - lz for v in p.data.vertices])
        p.parent = root; peb.append((x, y, s))
    # 乾死的水草：扁帶黏在泥上、一片一片；c 塊整片蓋住，其他塊只在石頭腳
    nwd = {'plain': 4, 'pebble': 16, 'weed': 40, 'pud': 10, 'mix': 20}[kind]
    if nwd:
        bm = bmesh.new()
        for g in range(nwd):
            if kind == 'weed' and g < 22: cx, cy, spread = R.uniform(-1.4, 1.4), R.uniform(-1.4, 1.4), .45
            else: cx, cy, _s = R.choice(peb) if peb else (0, 0, .1); spread = .2
            a0 = R.uniform(0, 6.28)
            for k in range(R.randint(10, 22)):
                x, y = cx + R.gauss(0, spread * .5), cy + R.gauss(0, spread * .5)
                a = a0 + R.gauss(0, .35); ln = R.uniform(.2, .6); w = R.uniform(.007, .017); m = 8; prev = None
                for t_ in range(m + 1):
                    t = t_ / m; a += R.uniform(-.2, .2)
                    px, py = x + math.cos(a) * ln * t, y + math.sin(a) * ln * t
                    if max(abs(px), abs(py)) > HALF * .86: break
                    z = h(px, py) + .022 + .004 * k / 22
                    for (qx, qy, qs) in peb:                           # 碰到石頭就搭在石頭上
                        dd = math.hypot(px - qx, py - qy)
                        if dd < qs * .55: z = max(z, h(qx, qy) + .02 + qs * .25 * (1 - (dd / (qs * .55)) ** 2))
                    nx_, ny_ = -math.sin(a) * w * (1 - t * .7), math.cos(a) * w * (1 - t * .7)
                    v1 = bm.verts.new((px + nx_, py + ny_, z)); v2 = bm.verts.new((px - nx_, py - ny_, z))
                    if prev: bm.faces.new((prev[0], prev[1], v2, v1))
                    prev = (v1, v2)
        wo = K.mesh_obj(bm, name + '_DeadWeed', WD, smooth=False); wo.parent = root
    print('TILE', name, kind, npb, nwd, flush=True)
    return root


KINDS = [('a', 'plain'), ('b', 'pebble'), ('c', 'weed'), ('d', 'pud'), ('e', 'mix')]
for k, (lt, kd) in enumerate(KINDS):
    tile(f'QR01{lt}_DryBed_{kd.capitalize()}', (k - 2) * 4.6, 1601 + k * 13, kd)

# ---------------- 預覽 ----------------
sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (.62, .76, .95, 1); bg.inputs[1].default_value = 1.0
sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 4.5; sun.color = (1, .95, .86); sun.angle = .012; so = bpy.data.objects.new('Sun', sun); sc.collection.objects.link(so)
so.rotation_euler = (math.radians(47), 0, math.radians(-34))
MG = bpy.data.materials.new('PREVIEW_Ground'); N, L, B = K.nodes(MG); B.inputs['Base Color'].default_value = (.12, .1, .07, 1); B.inputs['Roughness'].default_value = .95
me = bpy.data.meshes.new('PREVIEW_Ground'); me.from_pydata([(-14, -5, -.02), (14, -5, -.02), (14, 5, -.02), (-14, 5, -.02)], [], [(0, 1, 2, 3)]); me.materials.append(MG)
sc.collection.objects.link(bpy.data.objects.new('PREVIEW_Ground', me))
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
    bpy.ops.wm.save_as_mainfile(filepath=ZD + f'ZN15_DryBed_{TAG}.blend', compress=True)
if 'norender' not in AV:
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    shots = {'A': ((0, -11.5, 6.5), (0, 0, -.3), 30),               # 五塊並排
             'B': ((-3.2, -2.6, 1.1), (-4.6, .3, 0), 30),            # 近看 b 卵石
             'C': ((5.6, -2.4, 1.2), (4.6, .2, 0), 30),              # 近看 d 水窪
             'D': ((-8.4, -2.3, 1.0), (-9.2, .4, 0), 32)}            # 近看 a 龜裂
    for k, (loc, tg, ln) in shots.items():
        cam.location = loc; cam.data.lens = ln; cam.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = ZD + f'zn15_{TAG}_{k}.png'; bpy.ops.render.render(write_still=True); print('SHOT', k, flush=True)
print('ZN15 DONE')
