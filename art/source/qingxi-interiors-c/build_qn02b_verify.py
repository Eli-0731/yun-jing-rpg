"""QN02b 匯出檔清潔重匯驗證（GLB + FBX）與 LOD0 vs LOD1（關 Detail_*）審圖渲染腳本。
執行：
  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn02b_verify.py -- <glb_path> <fbx_path> <out_dir> <ID>
"""
from pathlib import Path
import json
import math
import sys
import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
glb_path, fbx_path, out_dir, asset_id = args[:4]
out_dir = Path(out_dir)
out_dir.mkdir(parents=True, exist_ok=True)


def _tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def inspect_scene(label):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    groups = {'LOD0': [], 'LOD1': [], 'LOD2': [], 'Collision': [], 'Other': []}
    for o in meshes:
        n = o.name.lower()
        if 'collision' in n or 'collider' in n or 'ucx_' in n:
            groups['Collision'].append(o)
        elif '_lod2' in n:
            groups['LOD2'].append(o)
        elif '_lod1' in n:
            groups['LOD1'].append(o)
        elif '_lod0' in n:
            groups['LOD0'].append(o)
        else:
            groups['Other'].append(o)

    lod0 = groups['LOD0'] or groups['Other']
    pts = [o.matrix_world @ Vector(c) for o in lod0 for c in o.evaluated_get(dg).bound_box]
    mn = Vector([min(p[i] for p in pts) for i in range(3)])
    mx = Vector([max(p[i] for p in pts) for i in range(3)])
    mats = sorted({m.name for o in lod0 for m in o.data.materials if m})
    detail = sorted([o.name for o in lod0 if 'detail_' in o.name.lower()])
    t0 = sum(_tris(o) for o in lod0)
    t1 = sum(_tris(o) for o in groups['LOD1'])
    t2 = sum(_tris(o) for o in groups['LOD2'])
    res = {
        'label': label,
        'dims_m': [round(v, 4) for v in (mx - mn)],
        'min_m': [round(v, 4) for v in mn],
        'max_m': [round(v, 4) for v in mx],
        'tris': {'LOD0': t0, 'LOD1': t1, 'LOD2': t2,
                 'LOD1_pct': round(100.0 * t1 / max(1, t0), 1),
                 'LOD2_pct': round(100.0 * t2 / max(1, t0), 1)},
        'counts': {k: len(v) for k, v in groups.items()},
        'materials': mats,
        'detail_objects': detail,
        'unapplied_scales': [o.name for o in meshes if any(abs(s - 1.0) > 1e-3 for s in o.scale)],
    }
    print(f'@@REIMPORT_{label}@@', json.dumps(res, ensure_ascii=False))
    return res, groups, mn, mx


def render_lod_compare(glb_file):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb_file))
    res_glb, groups, mn, mx = inspect_scene('GLB')

    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 64
    sc.cycles.use_denoising = True
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences
        for t in ('OPTIX', 'CUDA', 'HIP', 'METAL'):
            try:
                pr.compute_device_type = t
                break
            except TypeError:
                pass
        pr.get_devices()
        for d in pr.devices:
            d.use = True
        sc.cycles.device = 'GPU'
    except Exception:
        pass
    sc.view_settings.view_transform = 'AgX'

    # 白天統一光線（同 render_item.py）
    w = bpy.data.worlds.new('W')
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.62, 0.74, 0.90, 1.0)
    bg.inputs[1].default_value = 0.75

    s = bpy.data.lights.new('Sun', 'SUN')
    s.energy = 5.0
    s.angle = 0.02
    s.color = (1.0, 0.95, 0.86)
    so = bpy.data.objects.new('Sun', s)
    so.rotation_euler = (math.radians(48), math.radians(8), math.radians(-38))
    sc.collection.objects.link(so)

    bpy.ops.mesh.primitive_plane_add(size=400)
    gmat = bpy.data.materials.new('G')
    gmat.use_nodes = True
    next(n for n in gmat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (0.22, 0.19, 0.14, 1.0)
    bpy.context.object.data.materials.append(gmat)

    c = (mn + mx) * 0.5
    S = max((mx - mn).length, 0.3)
    cd = bpy.data.cameras.new('Cam')
    co = bpy.data.objects.new('Cam', cd)
    sc.collection.objects.link(co)
    sc.camera = co
    sc.render.resolution_x, sc.render.resolution_y = 1280, 960

    a, e = math.radians(-30), math.radians(16)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    co.location = c + d * S * 1.55
    cd.lens = 45
    co.rotation_euler = (c - co.location).to_track_quat('-Z', 'Y').to_euler()

    # 隱藏 Collision 與所有 Detail_*（依 quality-tiers-v1.md：LOD0 vs LOD1 並排須關掉 Detail_*）
    all_asset = groups['LOD0'] + groups['LOD1'] + groups['LOD2'] + groups['Collision'] + groups['Other']
    for tag, active_list in (('lod0_nodetail', groups['LOD0']), ('lod1_nodetail', groups['LOD1'])):
        for o in all_asset:
            show = (o in active_list) and ('detail_' not in o.name.lower())
            o.hide_render = not show
            o.hide_viewport = not show
        sc.render.filepath = str(out_dir / f'{asset_id}_{tag}.png')
        bpy.ops.render.render(write_still=True)

    return res_glb


def verify_fbx(fbx_file):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(fbx_file))
    res_fbx, _, _, _ = inspect_scene('FBX')
    return res_fbx


res_glb = render_lod_compare(glb_path)
res_fbx = verify_fbx(fbx_path)
(out_dir / f'{asset_id}_reimport_report.json').write_text(
    json.dumps({'GLB': res_glb, 'FBX': res_fbx}, ensure_ascii=False, indent=2),
    encoding='utf-8',
)
print('VERIFY DONE')
