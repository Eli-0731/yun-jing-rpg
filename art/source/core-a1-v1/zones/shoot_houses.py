import bpy, sys, math
from mathutils import Vector
AV = sys.argv[sys.argv.index('--') + 1:]
src = open('D:/chengtian/4-素材與快取/bark-sample/a1_plan.py', encoding='utf-8').read()
hs = src[src.index('HOUSES = ['):]; hs = hs[:hs.index('\n]') + 2]; ns = {}; exec(hs, ns); HOUSES = ns['HOUSES']
sc = bpy.context.scene
cam = bpy.data.objects.new('hc', bpy.data.cameras.new('hc')); sc.collection.objects.link(cam); sc.camera = cam
sc.cycles.samples = 32; sc.render.resolution_x, sc.render.resolution_y = 960, 540
try:
    pf = bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type = 'OPTIX'; pf.get_devices()
    for x in pf.devices: x.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print(e)
tag = AV[0]
for hid in AV[1].split(','):
    i = int(hid) - 1; x, y, w, d, fl, face, nm = HOUSES[i]; c = Vector((x, y, 0)); f = (Vector((face[0], face[1], 0)) - c).normalized(); p = Vector((-f.y, f.x, 0))
    for k, dv in (('F', f), ('S', p), ('B', -f), ('T', -p)):
        loc = c + dv * 15 + f * 3 * (k in 'ST') + Vector((0, 0, 4.5)); tg = c + Vector((0, 0, 3.0))
        cam.location = loc; cam.data.lens = 28; cam.rotation_euler = (tg - loc).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f'D:/chengtian/4-素材與快取/a1-scene/zones/hs_{tag}_H{int(hid):02d}_{k}.png'; bpy.ops.render.render(write_still=True); print('SHOT', hid, k, flush=True)
