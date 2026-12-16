# 列出 gen/*.blend、h_alch 裡的窗、門物件（名字、範圍）→ windows/win_scan.json
import bpy, json, glob, re, os
from mathutils import Vector
A1 = 'D:/chengtian/4-素材與快取/a1-scene/'
res = {}
for f in sorted(glob.glob(A1 + 'gen/H*.blend')):
    bpy.ops.wm.open_mainfile(filepath=f)
    k = os.path.basename(f)[:-6]
    d = []
    for o in bpy.data.objects:
        if o.type == 'MESH' and re.search(r'win|door|glow|lattice|窗|門|shutter', o.name, re.I):
            bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
            mn = [round(min(p[i] for p in bb), 2) for i in range(3)]
            mx = [round(max(p[i] for p in bb), 2) for i in range(3)]
            d.append((o.name, mn, mx, len(o.data.polygons), [m.name for m in o.data.materials if m]))
    res[k] = d
    print('SCAN', k, len(d), len(bpy.data.objects), flush=True)
json.dump(res, open(A1 + 'windows/win_scan.json', 'w'), indent=0)
print('SCAN DONE')
