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


def plume(name, ox, H, r0, r1, bend, dens, seed, n=11):
    """12/17 v004：一團一團往上冒。每團是一顆被雜訊撕碎的球：越高越大、越散、越淡，最後消失；團和團之間留空隙"""
    rr = random.Random(seed); C = []
    for i in range(n):
        t = ((i + .35 + rr.uniform(-.16, .16)) / n) ** 1.12; sw = .55 * t * H * .18
        C.append((bend * H * t ** 1.7 + rr.uniform(-1, 1) * sw, rr.uniform(-1, 1) * sw, H * t, (r0 + (r1 - r0) * t ** .85) * rr.uniform(.82, 1.18) * min(1, .62 + t * 3), max(0, 1 - t ** 1.25) ** 1.5 * rr.uniform(.75, 1.1)))
    bm = bmesh.new(); x0 = min(c[0] - c[3] * 1.9 for c in C); x1 = max(c[0] + c[3] * 1.9 for c in C); yy = max(abs(c[1]) + c[3] * 1.9 for c in C)
    NS, NR = 24, 16; rings = []
    for i in range(NS + 1):      # 貼著煙的管狀範圍（比整個方盒省算力）
        t = i / NS; z = -.02 + (H * 1.12) * t; cx = bend * H * t ** 1.7; r = r0 * 2 + (r1 * 2.2 + H * .10) * t ** .8
        rings.append([bm.verts.new((cx + math.cos(k / NR * 6.2832) * r, math.sin(k / NR * 6.2832) * r, z)) for k in range(NR)])
    for i in range(NS):
        for k in range(NR): bm.faces.new((rings[i][k], rings[i][(k + 1) % NR], rings[i + 1][(k + 1) % NR], rings[i + 1][k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    m = bpy.data.materials.new(name + '_Vol'); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links
    for q in list(N):
        if q.type != 'OUTPUT_MATERIAL': N.remove(q)
    out = next(q for q in N if q.type == 'OUTPUT_MATERIAL'); pv = N.new('ShaderNodeVolumePrincipled'); L.new(pv.outputs[0], out.inputs['Volume'])
    pv.inputs['Color'].default_value = (.90, .92, .95, 1); pv.inputs['Anisotropy'].default_value = .25; pv.inputs['Absorption Color'].default_value = (.9, .93, 1, 1)
    pos = N.new('ShaderNodeTexCoord').outputs['Object']; z = N.new('ShaderNodeSeparateXYZ'); L.new(pos, z.inputs[0]); tc = K.mth(N, L, 'MINIMUM', K.mth(N, L, 'MAXIMUM', K.mth(N, L, 'DIVIDE', z.outputs['Z'], H), 0), 1)
    def vm(op, a, b_=None, sc_=None):
        q = N.new('ShaderNodeVectorMath'); q.operation = op
        for k, v in ((0, a), (1, b_)):
            if v is None: continue
            if hasattr(v, 'links'): L.new(v, q.inputs[k])
            else: q.inputs[k].default_value = v
        if sc_ is not None: L.new(sc_, q.inputs['Scale'])
        return q
    def wob(scale, det, amt):      # 位移雜訊：位移量隨高度變大
        w = N.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value = scale; w.inputs['Detail'].default_value = det; w.inputs['Roughness'].default_value = .62; L.new(vm('ADD', pos, (seed * 3.7, 1.3, 0)).outputs[0], w.inputs['Vector'])
        return vm('SCALE', vm('SUBTRACT', w.outputs['Color'], (.5, .5, .5)).outputs[0], None, K.mth(N, L, 'ADD', amt * .25, K.mth(N, L, 'MULTIPLY', tc, amt))).outputs[0]
    P = vm('ADD', vm('ADD', pos, wob(1.5, 3, 1.5 * r1)).outputs[0], wob(5.5, 5, .55 * r1)).outputs[0]; den = None
    for cx, cy, cz, r, a in C:
        d = vm('DISTANCE', P, (cx, cy, cz)).outputs['Value']; v = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'POWER', K.mth(N, L, 'SUBTRACT', 1, K.mth(N, L, 'DIVIDE', d, r), True), .9), a)
        den = v if den is None else K.mth(N, L, 'MAXIMUM', den, v)
    neck = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mth(N, L, 'DIVIDE', vm('DISTANCE', P, (0, 0, .05)).outputs['Value'], r0 * 1.3), True), .8); den = K.mth(N, L, 'MAXIMUM', den, neck)
    f = N.new('ShaderNodeTexNoise'); f.inputs['Scale'].default_value = 4.5; f.inputs['Detail'].default_value = 7; f.inputs['Roughness'].default_value = .65; L.new(P, f.inputs['Vector'])
    tear = K.mask(N, L, K.mth(N, L, 'SUBTRACT', f.outputs['Fac'], K.mth(N, L, 'MULTIPLY', tc, .10)), .30, .55); L.new(K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', den, tear), dens), pv.inputs['Density'])
    o = K.mesh_obj(bm, name, m); o.location = (ox, 0, 0); print('PLUME', name, flush=True); return o


plume('SM01a_SmokeThin', -2.2, 5.5, .17, .62, .26, 15, 4, 11)
plume('SM01b_SmokeCooking', 2.2, 7.5, .28, 1.10, .24, 11, 9, 12)

# ---------------- 預覽：一段屋脊＋煙囪口（灰瓦色方塊），天空 ----------------
sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (.10, .15, .13, 1); bg.inputs[1].default_value = 1.0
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
if 'norender' not in AV:
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    for k, (loc, tg, ln) in {'A': ((1, -15, 3.2), (1.5, 0, 3.6), 32), 'B': ((-8, -11, 6), (1.5, 0, 3.4), 32)}.items():
        cam.location = loc; cam.data.lens = ln; cam.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = ZD + f'zn18_{TAG}_{k}.png'; bpy.ops.render.render(write_still=True); print('SHOT', k, flush=True)
if 'save' in AV:
    for o in [o for o in bpy.data.objects if o.name.startswith(('PREVIEW_', 'Sun'))]: bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=ZD + f'ZN18_Smoke_{TAG}.blend', compress=True)
print('ZN18 DONE')
