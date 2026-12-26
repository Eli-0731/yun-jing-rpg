"""QN03b tables and benches: build (build_qn03b.py), bake one 2048 atlas (1024 blurred the grain, the tea rings and the knife cuts at table distance), LOD1/LOD2, a box collision, export.

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn03b_export.py -- Table_A [Bench_A ...]

Each variant is its own asset art/exports/qingxi-interiors-c/QN03b/QN03b_<variant>/. The wood reads the Wood060 photo
through the 'GrainUV' layer by name, so the atlas is unwrapped into a separate 'BakeUV' layer and GrainUV is dropped
after the bake. Bake intermediates go to workspaces/tooling/bake-cache, outside the repo.
"""
from pathlib import Path
import json
import math
import sys
import bpy
import bmesh
import numpy as np

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import build_qn03b as qb   # noqa: E402
from build_qn02d_common import (   # noqa: E402
    TOOLING_ROOT, REPO_ROOT, bake_pbr_atlas, make_baked_pbr_material, make_decimated_lod, render_quick_view,
    stitch_side_by_side, export_asset_bundle,
)

TEX_ROOT = TOOLING_ROOT / 'bake-cache/qingxi-interiors-c/QN03b'
PREV = REPO_ROOT / 'art/previews/qingxi-interiors-c/QN03b'
EXP_ROOT = REPO_ROOT / 'art/exports/qingxi-interiors-c/QN03b'
PREV.mkdir(parents=True, exist_ok=True)


def bbox_box(name, objs):
    pts = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = [(lo[i] + hi[i]) / 2 + v.co[i] * (hi[i] - lo[i]) for i in range(3)]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.display_type = 'WIRE'
    return o


def run(variant):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    asset = f'QN03b_{variant}'
    root0, parts, dets, meta = qb.build(variant)
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    meshes = [o for o in scene.objects if o.type == 'MESH']
    for o in meshes:   # apply modifiers and bake every transform into the mesh, keep world placement
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        mw = o.matrix_world.copy()
        o.modifiers.clear()
        o.parent = None
        o.data = me
        o.data.transform(mw)
        o.matrix_world.identity()
    for o in [o for o in scene.objects if o.type == 'EMPTY']:
        bpy.data.objects.remove(o, do_unlink=True)
    det_objs = [o for o in meshes if o.name.startswith('Detail_')]
    main_parts = [o for o in meshes if o not in det_objs]

    pre = PREV / f'{asset}_prebake.png'
    render_quick_view(meshes, pre, az_deg=-32, el_deg=22, dist_mult=1.3, lens=45, res=(1024, 768))

    root = bpy.data.objects.new(asset, None)
    scene.collection.objects.link(root)
    col_obj = bbox_box(f'{asset}_Collision', main_parts)

    bpy.ops.object.select_all(action='DESELECT')
    for o in main_parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = main_parts[0]
    bpy.ops.object.join()
    main = bpy.context.view_layer.objects.active
    main.name = main.data.name = f'{asset}_LOD0'
    for d in det_objs:
        d.name = d.data.name = f'{asset}_{d.name}_LOD0'
    bake_objs = [main] + det_objs

    for o in bake_objs:
        if 'BakeUV' not in o.data.uv_layers:
            o.data.uv_layers.new(name='BakeUV')
        o.data.uv_layers.active = o.data.uv_layers['BakeUV']
    bpy.ops.object.select_all(action='DESELECT')
    for o in bake_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = main
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60.0), island_margin=0.004, area_weight=0.0, correct_aspect=True,
                             scale_to_bounds=False)
    bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, scale=True, margin_method='SCALED', margin=0.004)
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in bake_objs:
        uv = o.data.uv_layers['BakeUV'].data
        c = np.empty(len(uv) * 2, np.float32); uv.foreach_get('uv', c)
        assert c.min() > -1e-4 and c.max() < 1 + 1e-4, f'{o.name}: BakeUV outside 0-1 ({c.min():.3f}..{c.max():.3f})'
    tex = bake_pbr_atlas(bake_objs, TEX_ROOT / variant, prefix=asset, size=2048, samples=16, ao_samples=32, margin=8)
    for o in bake_objs:
        for l in [l for l in o.data.uv_layers if l.name != 'BakeUV']:
            o.data.uv_layers.remove(l)
    mat = make_baked_pbr_material(f'M_{asset}', tex)
    for o in bake_objs:
        o.data.materials.clear()
        o.data.materials.append(mat)

    post = PREV / f'{asset}_postbake.png'
    render_quick_view(bake_objs, post, az_deg=-32, el_deg=22, dist_mult=1.3, lens=45, res=(1024, 768))
    stitch_side_by_side([pre, post], PREV / f'{asset}_pre_vs_post_bake.png', target_h=768)
    pre.unlink()

    for o in bake_objs + [col_obj]:
        o.parent = root
    l1 = make_decimated_lod(main, f'{asset}_LOD1', 0.50, parent=root)
    l2 = make_decimated_lod(main, f'{asset}_LOD2', 0.15, parent=root)
    dl = []
    for d in det_objs:
        dl += [make_decimated_lod(d, d.name.replace('_LOD0', '_LOD1'), 0.50, parent=root),
               make_decimated_lod(d, d.name.replace('_LOD0', '_LOD2'), 0.15, parent=root)]

    a, b = PREV / f'{asset}_lod0.png', PREV / f'{asset}_lod1.png'
    render_quick_view([main], a, az_deg=-32, el_deg=22, dist_mult=1.3, lens=45, res=(960, 720))
    render_quick_view([l1], b, az_deg=-32, el_deg=22, dist_mult=1.3, lens=45, res=(960, 720))
    stitch_side_by_side([a, b], PREV / f'{asset}_LOD0_vs_LOD1.png', target_h=720)
    for p in (a, b):
        p.unlink()

    info = export_asset_bundle(
        asset_id=asset, name_zh=meta['name_zh'], root_obj=root,
        lod0_objs=[main], lod1_objs=[l1], lod2_objs=[l2], detail_objs=det_objs + dl, col_obj=col_obj,
        tex_paths=tex, tex_size=2048, min_tier='standard',
        origin_desc='bottom-center at z=0 (floor), front facing -Y',
        note=f"{meta['size']}。{meta['note']}",
        reference='art/references/QN03b/prompt.txt (table-bench-three-view-cand-1.png)', export_dir=EXP_ROOT / asset)
    print('QN03B_EXPORT', asset, json.dumps(info['lod_totals']), info['dimensions_m'])


if __name__ == '__main__':
    for v in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(qb.VARIANTS)):
        run(v)
