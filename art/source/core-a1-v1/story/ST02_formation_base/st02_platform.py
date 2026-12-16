# ST02 陣基石台 v001（故事：半埋在溪床裡的圓石台，刻著一圈一圈像字又像花的紋，從中間裂開一道縫，縫裡塞滿泥）
#   照 three-view.png：直徑 3.2 m、露出約 0.55 m；外圈 8 塊弧形石拼成，台面同心紋帶＋凸起的中心圓盤；一道裂縫從中心裂到邊、再順側面往下
#   刻紋先用 PIL 畫成高度圖，真的刻進幾何（不是只有貼圖）
#   blender -b --factory-startup -P st02_platform.py -- [save] [render]
import bpy, sys, math, random, bmesh
import numpy as np
from mathutils import Vector, Matrix, noise
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
OUT = 'D:/chengtian/4-素材與快取/a1-scene/story/ST02_formation_base/'; AV = sys.argv
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
R = random.Random(902); sc = bpy.context.scene
RAD, HT, BUR = 1.6, .55, .25          # 半徑、露出高度、埋進土裡
NB = 8                                # 外圈幾塊石
JA = [R.uniform(-.08, .08) + k * 2 * math.pi / NB for k in range(NB)]     # 石縫方位角

# ---- 1. 刻紋高度圖：先跑 python st02_carve.py 產生 ST02_carve_height.png ----
S = 4096; PX = S / (2 * RAD); C = S / 2
_im = bpy.data.images.load(OUT + 'ST02_carve_height.png'); _px = np.empty(S * S * 4, np.float32); _im.pixels.foreach_get(_px)
HM = _px.reshape(S, S, 4)[::-1, :, 0].copy()


def hm(x, y):
    i = min(S - 1, max(0, int(C + x * PX))); j = min(S - 1, max(0, int(C + y * PX))); return HM[j, i]


# ---- 2. 裂縫：從中心往 −Y（正面）偏一點，鋸齒 ----
CA = -math.pi / 2 + .35
CP = []
for i in range(40):
    t = i / 39; r = .30 + t * (RAD + .02 - .30); a = CA + .10 * K.fb((t * 3, 1, 2), 1, 3) + .03 * math.sin(t * 40)
    CP.append(Vector((math.cos(a) * r, math.sin(a) * r)))


def crack_d(x, y):
    p = Vector((x, y)); best = 9
    for a, b in zip(CP, CP[1:]):
        ab = b - a; t = max(0, min(1, (p - a).dot(ab) / ab.length_squared)); best = min(best, (p - (a + ab * t)).length)
    return best


# ---- 3. 石台本體：極座標網格（台面 → 圓角 → 側面 → 埋進土）----
NA = 900; prof = []
NRt = 300
for i in range(NRt + 1): prof.append(('top', RAD - .07, i / NRt))
for i in range(1, 9): prof.append(('edge', None, i / 8))
for i in range(1, 41): prof.append(('side', None, i / 40))
bm = bmesh.new(); grid = []
jn = lambda a: min(abs((a - j + math.pi) % (2 * math.pi) - math.pi) for j in JA)
for (kind, rr, t) in prof:
    row = []
    for k in range(NA):
        a = 2 * math.pi * k / NA
        if kind == 'top':
            r = (RAD - .07) * t; z = HT
        elif kind == 'edge':
            g = t * math.pi / 2; r = RAD - .07 + .07 * math.sin(g); z = HT - .07 + .07 * math.cos(g)
        else:
            r = RAD + .01 * t; z = HT - .07 - (HT - .07 + BUR) * t
        x, y = math.cos(a) * r, math.sin(a) * r
        h = 0
        if kind == 'top':
            h = (hm(x, y) - .63) * .03 + (.028 if r < .34 else .028 * max(0, 1 - (r - .34) / .015))      # 刻紋＋凸起的中心圓盤
            h += .006 * K.fb((x, y, 0), 1.2, 3) - .004 * abs(K.fb((x, y, 5), 6, 2))                        # 水磨過的起伏
        if r > RAD - .14 and jn(a) * r < .008: h -= .016                                                    # 外圈石縫
        cd = crack_d(x, y) if (kind == 'top' and r > .25) else 9
        if kind != 'top':                                                                                    # 側面的裂縫順著往下
            aa = abs((a - (CA + .06) + .05 * K.fb((z, 2, 2), 2, 2) + math.pi) % (2 * math.pi) - math.pi) * RAD; cd = aa
        if cd < .045:
            w = (1 - cd / .045) ** .6; h -= .07 * w * (.7 + .3 * K.fb((x * 9, y * 9, z * 9), 1, 2))
        n = Vector((x, y, 0)).normalized() if kind != 'top' else Vector((0, 0, 1))
        p = Vector((x, y, z)) + n * (h if kind == 'top' else 0) + (Vector((0, 0, h)) if kind == 'top' else n * (h + .012 * K.fb((x, y, z * 2), 2.5, 3)))
        if kind == 'top': p = Vector((x, y, z + h))
        row.append(bm.verts.new(p))
    grid.append(row)
for a_, b_ in zip(grid, grid[1:]):
    for k in range(NA): bm.faces.new((a_[k], a_[(k + 1) % NA], b_[(k + 1) % NA], b_[k]))
bm.faces.new(grid[-1][::-1])
ST = K.stone('ST2_Stone', ((.13, .10, .072), (.36, .29, .21)), .08, .5, .9, 90)
N, L = ST.node_tree.nodes, ST.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
src = B.inputs['Base Color'].links[0].from_socket
zz = K.obj_z(N, L)
wet = K.mask(N, L, K.mth(N, L, 'ADD', zz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 3, 4, .6), .12)), .14, .02)           # 靠近底部：濕、黑、長青苔
c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', wet, .85), src, K.ramp(N, L, K.nz(N, L, 40, 5, .6), [(.3, (.025, .035, .012)), (.7, (.09, .11, .03))]))
c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, zz, .32, .26), .35), c, (.055, .05, .04))                          # 水位線：一圈深色
strk = K.mask(N, L, K.nz(N, L, 3, 4, .55, stretch=(9, 9, .35)), .5, .62)                                              # 側面垂直水痕
side = K.mask(N, L, zz, .50, .46)                                                                                    # 只在側面（台面以下）
c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', strk, side), .75), c, (.045, .038, .03))
mb = K.mask(N, L, K.mth(N, L, 'ADD', zz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 5, 5, .65), .14)), .2, .1)                 # 底部青苔帶
c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', mb, .9), c, K.ramp(N, L, K.nz(N, L, 50, 5, .6), [(.3, (.03, .045, .012)), (.7, (.10, .13, .035))]))
L.new(c, B.inputs['Base Color'])
tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / (2 * RAD), 1 / (2 * RAD), 1); mp.inputs['Location'].default_value = (.5, .5, 0)
L.new(tc.outputs['Object'], mp.inputs['Vector']); it = N.new('ShaderNodeTexImage'); it.image = _im; it.image.colorspace_settings.name = 'Non-Color'; it.extension = 'CLIP'; L.new(mp.outputs['Vector'], it.inputs['Vector'])
bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .9; bp.inputs['Distance'].default_value = .012; L.new(it.outputs['Color'], bp.inputs['Height'])
if B.inputs['Normal'].links: L.new(B.inputs['Normal'].links[0].from_socket, bp.inputs['Normal'])
L.new(bp.outputs['Normal'], B.inputs['Normal'])
cav = K.mth(N, L, 'SUBTRACT', 1, it.outputs['Color']); c2 = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, cav, .45, .6), .55), c, (.05, .04, .03)); L.new(c2, B.inputs['Base Color'])
o = K.mesh_obj(bm, 'ST02_Platform', ST)

# ---- 4. 裂縫裡的泥 ----
MUD = bpy.data.materials.new('ST2_Mud'); N, L, B = K.nodes(MUD)
L.new(K.ramp(N, L, K.nz(N, L, 30, 6, .65), [(.3, (.035, .028, .02)), (.7, (.09, .072, .05))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .55
L.new(K.bump(N, L, K.nz(N, L, 60, 6, .6), .6, .006), B.inputs['Normal'])
b = bmesh.new(); vs = []
for i, p in enumerate(CP):
    a = CP[min(i + 1, len(CP) - 1)] - CP[max(i - 1, 0)]; sd = Vector((-a.y, a.x)).normalized(); w = .024 * (.7 + .3 * K.fb((i, 0, 1), .3, 2))
    zt = HT + (.028 if p.length < .34 else 0) - .045 + .006 * K.fb((p.x, p.y, 3), 8, 2)
    vs.append((b.verts.new((p.x - sd.x * w, p.y - sd.y * w, zt)), b.verts.new((p.x + sd.x * w, p.y + sd.y * w, zt))))
for (a1, a2), (b1, b2) in zip(vs, vs[1:]): b.faces.new((a1, a2, b2, b1))
K.mesh_obj(b, 'ST02_CrackMud', MUD)
b = bmesh.new(); vs = []                    # 側面那一段
for i in range(30):
    t = i / 29; z = HT - .04 - (HT + BUR - .04) * t; a = CA + .06 - .05 * K.fb((z, 2, 2), 2, 2) / RAD * RAD
    a = CA + .06 - .05 * K.fb((z, 2, 2), 2, 2); r = RAD - .028; w = .032 / RAD
    vs.append((b.verts.new((math.cos(a - w) * r, math.sin(a - w) * r, z)), b.verts.new((math.cos(a + w) * r, math.sin(a + w) * r, z))))
for (a1, a2), (b1, b2) in zip(vs, vs[1:]): b.faces.new((a1, a2, b2, b1))
K.mesh_obj(b, 'ST02_CrackMudSide', MUD)

# ---- 5. 底下的溪床：泥地＋一圈卵石 ----
GR = bpy.data.materials.new('ST2_Bed'); N, L, B = K.nodes(GR)
L.new(K.ramp(N, L, K.nz(N, L, 6, 6, .65), [(.3, (.05, .042, .032)), (.7, (.13, .11, .08))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .85
L.new(K.bump(N, L, K.nz(N, L, 25, 6, .6), .5, .01), B.inputs['Normal'])
b = bmesh.new(); bmesh.ops.create_grid(b, x_segments=120, y_segments=120, size=4.2)
for v in b.verts:
    rr = v.co.xy.length; v.co.z = -.02 + .05 * max(0, 1 - abs(rr - RAD - .25) / .5) + .03 * K.fb((v.co.x, v.co.y, 0), .8, 3)
K.mesh_obj(b, 'ST02_Bed', GR)
PB = K.stone('ST2_Pebble', ((.08, .075, .065), (.26, .24, .21)), .06, .2, .1, 80)
for i in range(260):
    a = R.uniform(0, 6.283); r = RAD + abs(R.gauss(.12, .35)); s = R.uniform(.03, .13) * (1.2 if r > RAD + .4 else 1)
    o = K.rock('ST02_Pebble', (s, s * R.uniform(.7, .95), s * R.uniform(.45, .7)), PB, i + 3, .9, 5, .1, 2); o.location = (math.cos(a) * r, math.sin(a) * r, .0 + s * .18); o.rotation_euler = (R.uniform(-.2, .2), R.uniform(-.2, .2), R.uniform(0, 6.28))

# ---- 6. 旁邊一叢水蓮：葉子捲起來，邊緣焦黃枯褐 ----
LM = bpy.data.materials.new('ST2_Lotus'); N, L, B = K.nodes(LM)
at = N.new('ShaderNodeAttribute'); at.attribute_name = 'rad'; burn = N.new('ShaderNodeAttribute'); burn.attribute_name = 'burn'
edge = K.mth(N, L, 'ADD', at.outputs['Fac'], K.mth(N, L, 'MULTIPLY', K.nz(N, L, 18, 4, .6), .35))
edge = K.mth(N, L, 'ADD', edge, K.mth(N, L, 'MULTIPLY', burn.outputs['Fac'], .25))
col = K.ramp(N, L, edge, [(.55, (.07, .15, .03)), (.80, (.16, .20, .04)), (.92, (.34, .25, .07)), (1.02, (.12, .07, .03))])
L.new(col, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .5
va = N.new('ShaderNodeAttribute'); va.attribute_name = 'ang'
L.new(K.bump(N, L, K.mth(N, L, 'ADD', K.mth(N, L, 'ABSOLUTE', K.mth(N, L, 'SINE', K.mth(N, L, 'MULTIPLY', va.outputs['Fac'], 26))), K.nz(N, L, 40, 4, .6)), .25, .002), B.inputs['Normal'])
try: B.inputs['Subsurface Weight'].default_value = .1
except KeyError: pass
LM.use_backface_culling = False
STM = bpy.data.materials.new('ST2_LotusStem'); N, L, B = K.nodes(STM); B.inputs['Base Color'].default_value = (.12, .13, .04, 1); B.inputs['Roughness'].default_value = .5
LX, LY = -2.35, .55                                       # 水蓮叢：石台左邊（上游那側）
for i in range(15):
    a = R.uniform(0, 6.283); d0 = abs(R.gauss(0, .35)); cx, cy = LX + math.cos(a) * d0, LY + math.sin(a) * d0
    up = R.random() < .45; rr_ = R.uniform(.2, .36); burn = R.uniform(0, 1) ** 1.3
    zc = R.uniform(.35, .85) if up else .03 + R.uniform(0, .04)
    b = bmesh.new(); NR, NT = 10, 40; rows = []; notch = R.uniform(0, 6.283); curl = R.uniform(.05, .3) * (1 + burn)
    tilt = Matrix.Rotation(R.uniform(.15, .5) if up else R.uniform(0, .15), 4, Vector((math.cos(a + 1.5), math.sin(a + 1.5), 0)))
    rad_l = b.verts.layers.float.new('rad'); ang_l = b.verts.layers.float.new('ang'); bl = b.verts.layers.float.new('burn')
    for ir in range(NR + 1):
        t = ir / NR; row = []
        for it in range(NT + 1):
            th = notch + .12 + (2 * math.pi - .24) * it / NT
            wob = 1 + .06 * math.sin(th * 5 + i) + (-.25 * burn * max(0, K.fb((math.cos(th) * 2, math.sin(th) * 2, i), 1, 2)) if t > .7 else 0)
            r = rr_ * t * wob
            z = .5 * curl * rr_ * t ** 2.2 + (.02 * math.sin(th * 7) * t ** 3) - (.08 * rr_ * (1 - t) if up else 0)
            z += burn * .12 * rr_ * t ** 5 * (1 + .5 * math.sin(th * 3 + i))          # 焦了的邊往上捲
            r *= 1 - burn * .08 * t ** 3
            p = tilt @ Vector((math.cos(th) * r, math.sin(th) * r, z)) + Vector((cx, cy, zc))
            v = b.verts.new(p); v[rad_l] = t; v[ang_l] = th; v[bl] = burn; row.append(v)
        rows.append(row)
    for r0, r1 in zip(rows, rows[1:]):
        for k in range(NT): b.faces.new((r0[k], r0[k + 1], r1[k + 1], r1[k]))
    bmesh.ops.remove_doubles(b, verts=rows[0], dist=1e-5)
    lo = K.mesh_obj(b, 'ST02_LotusLeaf', LM)
    m = lo.modifiers.new('s', 'SOLIDIFY'); m.thickness = .003
    if up or R.random() < .3:
        b = bmesh.new(); top = Vector((cx, cy, zc)); bot = Vector((cx + R.uniform(-.1, .1), cy + R.uniform(-.1, .1), -.05))
        bmesh.ops.create_cone(b, cap_ends=False, segments=6, radius1=.009, radius2=.006, depth=(top - bot).length)
        so = K.mesh_obj(b, 'ST02_LotusStem', STM); so.location = (top + bot) / 2; so.rotation_euler = (top - bot).to_track_quat('Z', 'Y').to_euler()
for i in range(3):                                         # 枯掉垂下來的蓮蓬
    b = bmesh.new(); bmesh.ops.create_cone(b, cap_ends=True, segments=12, radius1=.03, radius2=.045, depth=.05)
    po = K.mesh_obj(b, 'ST02_LotusPod', bpy.data.materials.get('ST2_Mud')); po.location = (LX + R.uniform(-.3, .3), LY + R.uniform(-.3, .3), R.uniform(.5, .8)); po.rotation_euler = (R.uniform(1.8, 2.6), 0, R.uniform(0, 6.3))

# ---- 7. 上游積水：被石台擋住，在前面繞著打轉 ----
WM = bpy.data.materials.new('ST2_Water'); N, L, B = K.nodes(WM)
B.inputs['Base Color'].default_value = (.55, .62, .50, 1); B.inputs['Roughness'].default_value = .02; B.inputs['IOR'].default_value = 1.33
B.inputs['Transmission Weight'].default_value = 1.0
B.inputs['Coat Weight'].default_value = 0
tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sep.inputs[0])
ang = K.mth(N, L, 'ARCTAN2', sep.outputs['Y'], sep.outputs['X']); rad = K.mth(N, L, 'SQRT', K.mth(N, L, 'ADD', K.mth(N, L, 'POWER', sep.outputs['X'], 2), K.mth(N, L, 'POWER', sep.outputs['Y'], 2)))
sw = K.mth(N, L, 'SINE', K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', rad, 38), K.mth(N, L, 'MULTIPLY', ang, 3)))          # 繞著石台的一圈圈漩紋
sw = K.mth(N, L, 'MULTIPLY', sw, K.mask(N, L, rad, 3.0, RAD))
h = K.mth(N, L, 'ADD', sw, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 9, 4, .55), 1.5))
L.new(K.bump(N, L, h, 1.0, .02), B.inputs['Normal'])
b = bmesh.new(); bmesh.ops.create_grid(b, x_segments=500, y_segments=500, size=4.2)
kill = []
for v in b.verts:
    x, y = v.co.x, v.co.y; v.co.z = .10
    edge = -.2 + .5 * K.fb((x * .6, y * .6, 9), 1, 2) - .25 * (y / 4.2)
    if x > edge or (x * x + y * y) < (RAD + .01) ** 2: kill.append(v)
bmesh.ops.delete(b, geom=kill, context='VERTS')
K.mesh_obj(b, 'ST02_Water', WM)
BW = bpy.data.materials.new('ST2_BedWet'); N, L, B = K.nodes(BW)
L.new(K.ramp(N, L, K.nz(N, L, 5, 6, .65), [(.3, (.035, .035, .02)), (.7, (.08, .075, .045))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .6
bed = bpy.data.objects['ST02_Bed']
for v in bed.data.vertices:
    x, y = v.co.x, v.co.y
    if x < -.2 + .5 * K.fb((x * .6, y * .6, 9), 1, 2) - .25 * (y / 4.2) - .1: v.co.z -= .12       # 水底比較低
bed.data.materials.append(BW)
for p in bed.data.polygons:
    cx = sum(bed.data.vertices[i].co.x for i in p.vertices) / len(p.vertices); cy = sum(bed.data.vertices[i].co.y for i in p.vertices) / len(p.vertices)
    if cx < -.2 + .5 * K.fb((cx * .6, cy * .6, 9), 1, 2) - .25 * (cy / 4.2): p.material_index = 1

dg = bpy.context.evaluated_depsgraph_get(); print('TRIS', sum(sum(len(f.vertices) - 2 for f in o.evaluated_get(dg).data.polygons) for o in bpy.data.objects if o.type == 'MESH'))
if 'save' in AV: bpy.ops.wm.save_as_mainfile(filepath=OUT + 'ST02_FormationBase_v007.blend', compress=True)
if 'render' in AV:
    bpy.ops.mesh.primitive_cylinder_add(radius=.18, depth=1.75, location=(2.4, .9, .875)); bpy.context.object.data.materials.append(bpy.data.materials.new('p'))
    sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.62, .76, .95, 1); bg.inputs[1].default_value = 1.0
    bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 4.5; s.data.color = (1, .95, .86); s.data.angle = .012; s.rotation_euler = (math.radians(55), 0, math.radians(-40))
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 96; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for x in p.devices: x.use = True
    sc.cycles.device = 'GPU'; bpy.ops.object.camera_add(); c = bpy.context.object; sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = 1400, 1000
    for nm, loc, tg, ln in (('top', (0, -.01, 9.5), (0, 0, 0), 30), ('front', (0, -7.5, .7), (0, 0, .25), 40), ('q', (3.6, -4.6, 2.6), (0, 0, .2), 35), ('close', (.5, -2.3, 1.5), (.25, -.8, .5), 40), ('lotus', (-1.2, -1.6, 1.3), (-2.35, .5, .35), 35)):
        c.location = loc; c.data.lens = ln; c.rotation_euler = (Vector(tg) - c.location).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = OUT + f'ST02_v007_{nm}.png'; bpy.ops.render.render(write_still=True)
print('ST02 DONE')
