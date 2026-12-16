# 12/16 炊煙（核心組）：灶口／屋頂冒出的煙，Blender 預覽用體積；進 Unity 改成粒子（同樣的形狀、顏色、往下風彎）
#   SM01a 細縷（剛生火、一條細煙往上飄再被風吹斜）
#   SM01b 濃一點的煮飯煙（底部白濃、往上散開變淡）
#   本地座標：煙口在原點，往 +Z 升，風往 +X
#   blender -b --factory-startup -P zn18_smoke.py -- <tag> [save] [norender]
import bpy, bmesh, sys, math, random
from mathutils import Vector
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
ZD = 'D:/chengtian/4-素材與快取/a1-scene/zones/'
AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TAG = AV[0] if AV else 'v001'
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene


def plume(name, ox, H, r0, r1, bend, dens, seed):
    """沿一條往下風彎的中心線，套一個管狀網格當體積範圍；材質裡算離中心線的距離決定密度"""
    bm = bmesh.new(); rings = []; NS, NR = 40, 16
    pts = []
    for i in range(NS + 1):
        t = i / NS; z = H * t
        x = bend * H * t ** 1.8                                         # 越高越被風吹斜
        pts.append(Vector((x, 0, z)))
    for i, c in enumerate(pts):
        t = i / NS; r = (r0 + (r1 - r0) * t ** .8) * 1.9                 # 範圍比煙本身寬，邊緣靠材質淡出
        ring = [bm.verts.new(c + Vector((math.cos(a) * r, math.sin(a) * r, 0))) for a in [k / NR * 6.283 for k in range(NR)]]
        rings.append(ring)
    for i in range(NS):
        for k in range(NR):
            bm.faces.new((rings[i][k], rings[i][(k + 1) % NR], rings[i + 1][(k + 1) % NR], rings[i + 1][k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    m = bpy.data.materials.new(name + '_Vol'); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links
    for n in list(N):
        if n.type != 'OUTPUT_MATERIAL': N.remove(n)
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    pv = N.new('ShaderNodeVolumePrincipled'); L.new(pv.outputs[0], out.inputs['Volume'])
    pv.inputs['Color'].default_value = (.93, .94, .97, 1); pv.inputs['Anisotropy'].default_value = .2
    pv.inputs['Absorption Color'].default_value = (.98, .98, 1, 1)
    pos = N.new('ShaderNodeTexCoord').outputs['Object']
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(pos, sep.inputs[0])
    t = K.mth(N, L, 'DIVIDE', sep.outputs['Z'], H)
    tc = K.mth(N, L, 'MINIMUM', K.mth(N, L, 'MAXIMUM', t, 0), 1)
    cx = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'POWER', tc, 1.8), bend * H)           # 中心線 x
    # 用雜訊扭動中心線，煙才會一團團、扭來扭去
    wob = N.new('ShaderNodeTexNoise'); wob.inputs['Scale'].default_value = 1.1; wob.inputs['Detail'].default_value = 2; L.new(pos, wob.inputs['Vector'])
    wsep = N.new('ShaderNodeSeparateColor'); L.new(wob.outputs['Color'], wsep.inputs[0])
    amp = K.mth(N, L, 'MULTIPLY', tc, .9 * r1)
    dx = K.mth(N, L, 'SUBTRACT', sep.outputs['X'], K.mth(N, L, 'ADD', cx, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', wsep.outputs[0], .5), amp)))
    dy = K.mth(N, L, 'SUBTRACT', sep.outputs['Y'], K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', wsep.outputs[1], .5), amp))
    d = K.mth(N, L, 'SQRT', K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', dx, dx), K.mth(N, L, 'MULTIPLY', dy, dy)))
    rr = K.mth(N, L, 'ADD', r0, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'POWER', tc, .8), r1 - r0))
    core = K.mth(N, L, 'SUBTRACT', 1, K.mth(N, L, 'DIVIDE', d, rr), True)            # 中心 1、邊緣 0
    core = K.mth(N, L, 'POWER', core, 1.6)
    puff = N.new('ShaderNodeTexNoise'); puff.inputs['Scale'].default_value = 3.2; puff.inputs['Detail'].default_value = 6; puff.inputs['Roughness'].default_value = .6
    L.new(pos, puff.inputs['Vector'])
    pk = K.mask(N, L, puff.outputs['Fac'], .38, .68)
    fade = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mth(N, L, 'POWER', tc, 1.3), True), K.mask(N, L, t, 0, .04))   # 往上越淡、煙口不要硬邊
    den = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', core, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', pk, .8), .2)), fade)
    L.new(K.mth(N, L, 'MULTIPLY', den, dens), pv.inputs['Density'])
    o = K.mesh_obj(bm, name, m); o.location = (ox, 0, 0)
    print('PLUME', name, flush=True)
    return o


plume('SM01a_SmokeThin', -2.2, 7.0, .07, .9, .55, 9, 1)
plume('SM01b_SmokeCooking', 2.2, 8.0, .2, 1.9, .45, 7, 2)

# ---------------- 預覽：一段屋脊＋煙囪口（灰瓦色方塊），天空 ----------------
sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (.62, .76, .95, 1); bg.inputs[1].default_value = 1.0
sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 4.5; sun.color = (1, .95, .86); sun.angle = .012; so = bpy.data.objects.new('Sun', sun); sc.collection.objects.link(so)
so.rotation_euler = (math.radians(47), 0, math.radians(-34))
PM = bpy.data.materials.new('PREVIEW_Roof'); N, L, B = K.nodes(PM); B.inputs['Base Color'].default_value = (.12, .12, .13, 1)
for x in (-2.2, 2.2):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0, -.25)); c = bpy.context.object; c.scale = (.4, .4, .5); c.name = 'PREVIEW_Chimney'; c.data.materials.append(PM)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -1.2)); c = bpy.context.object; c.scale = (9, 3, 1.4); c.name = 'PREVIEW_Roof'; c.data.materials.append(PM)
try: sc.render.engine = 'CYCLES'
except TypeError: pass
try:
    pf = bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type = 'OPTIX'; pf.get_devices()
    for x_ in pf.devices: x_.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print(e)
sc.cycles.samples = 128; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 1600, 900
sc.cycles.volume_step_rate = 1.0
sc.view_settings.view_transform = 'AgX'
if 'save' in AV:
    for o in [o for o in bpy.data.objects if o.name.startswith(('PREVIEW_', 'Sun'))]: bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=ZD + f'ZN18_Smoke_{TAG}.blend', compress=True)
if 'norender' not in AV:
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    for k, (loc, tg, ln) in {'A': ((1, -15, 3.2), (1.5, 0, 3.6), 32), 'B': ((-8, -11, 6), (1.5, 0, 3.4), 32)}.items():
        cam.location = loc; cam.data.lens = ln; cam.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = ZD + f'zn18_{TAG}_{k}.png'; bpy.ops.render.render(write_still=True); print('SHOT', k, flush=True)
print('ZN18 DONE')
