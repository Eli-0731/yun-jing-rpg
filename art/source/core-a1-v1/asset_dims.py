import bpy, glob, os
from mathutils import Vector
T = 'D:/chengtian/4-素材與快取/a1-scene/team-assets/'
for f in sorted(glob.glob(T + '**/*.glb', recursive=True) + glob.glob(T + '**/*.fbx', recursive=True)):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    try:
        (bpy.ops.import_scene.gltf if f.endswith('.glb') else bpy.ops.import_scene.fbx)(filepath=f)
    except Exception as e:
        print('FAIL', f, e); continue
    ms = [o for o in bpy.data.objects if o.type == 'MESH']
    keep = [o for o in ms if not any(k in o.name for k in ('LOD1', 'LOD2', 'UCX', 'Collision', 'COL'))]
    pts = [o.matrix_world @ Vector(c) for o in keep for c in o.bound_box]
    if not pts: print('EMPTY', f); continue
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    tex = sum(1 for i in bpy.data.images if i.has_data or (i.filepath and os.path.exists(bpy.path.abspath(i.filepath))))
    print('DIM', os.path.basename(f), [round(v, 2) for v in (mx - mn)], 'zmin', round(mn.z, 2), 'objs', len(keep), [o.name for o in keep][:4], 'tex', tex)
