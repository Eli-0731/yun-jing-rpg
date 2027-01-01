# 開匯出的 .blend（烘好的貼圖），只留 LOD0，拍烘完的特寫和十個方位，確認紋路沒有糊。
#   blender -b <blend> -P shots_baked.py -- out=<資料夾> sid=QY01a_PigPen [views] [close=名:相機xyz:目標xyz:焦距;…]
import bpy, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kit'))
import qy_common as Q
from mathutils import Vector
out = Q.arg('out'); sid = Q.arg('sid'); os.makedirs(out, exist_ok=True)
for o in bpy.data.objects:
    keep = o.name == f'{sid}_' + Q.arg('lod', 'LOD0')
    o.hide_render = not keep; o.hide_viewport = not keep
Q.stage(wall='nowall' not in Q.AV, samples=int(Q.arg('samples', 96)))
lo, hi = Q.bounds([bpy.data.objects[f'{sid}_LOD0']]); tagl = '' if Q.arg('lod', 'LOD0') == 'LOD0' else '_' + Q.arg('lod'); c = (lo + hi) / 2; S = (hi - lo).length
for spec in (Q.arg('close') or '').split(';'):
    if not spec: continue
    nm, a, b, ln = spec.split(':')
    Q.shoot(os.path.join(out, f'{sid}_baked_{nm}{tagl}.png'), tuple(map(float, a.split(','))), tuple(map(float, b.split(','))), float(ln))
if 'views' in Q.AV:                                                       # 十個方位：八個水平方位＋頂視＋高前視
    wl = bpy.data.objects.get('REF_Wall')
    if wl: wl.hide_render = True
    vs = [(f'az{int(az):03d}', az, 18) for az in range(0, 360, 45)] + [('top', 0, 89), ('high_front', 0, 50)]
    for nm, az, el in vs:
        a, e = math.radians(az), math.radians(el)
        d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        Q.shoot(os.path.join(out, f'{sid}_view_{nm}.png'), tuple(c + d * S * 1.45), tuple(c), 40, (1024, 1024))
print('SHOTS DONE')
