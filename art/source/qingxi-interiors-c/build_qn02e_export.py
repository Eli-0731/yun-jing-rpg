"""QN02e sickbed corner: build (build_qn02e.py), bake one 2048 atlas, LOD1/LOD2, collision, export.

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn02e_export.py

The bed, straw mat, side table and the basin of hot water are the asset (QN02e_Sickbed_LOD0); the folded cloth is the
only Detail_* part. Collision is two boxes-ish hulls (bed, table) in one QN02e_Sickbed_Collision object.
Bake intermediates go to workspaces/tooling/bake-cache, outside the repo.
"""
from pathlib import Path
import json
import math
import sys
import bpy
import bmesh

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

exec(compile((HERE / 'build_qn02e.py').read_text(encoding='utf-8'), str(HERE / 'build_qn02e.py'), 'exec'),
     {'__file__': str(HERE / 'build_qn02e.py'), '__name__': 'qn02e_build'})

from build_qn02d_common import (   # noqa: E402  (imported after the build script reset the scene)
    TOOLING_ROOT, REPO_ROOT, ensure_uv_non_overlapping, bake_pbr_atlas, make_baked_pbr_material,
    make_decimated_lod, render_quick_view, stitch_side_by_side, export_asset_bundle,
)

ASSET = 'QN02e_Sickbed'
TEX_DIR = TOOLING_ROOT / 'bake-cache/qingxi-interiors-c/QN02e'
PREV = REPO_ROOT / 'art/previews/qingxi-interiors-c/QN02e'
EXP = REPO_ROOT / 'art/exports/qingxi-interiors-c/QN02e' / ASSET
PREV.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene

meshes = [o for o in scene.objects if o.type == 'MESH']
for o in meshes:   # bake every transform into the mesh, keep world placement
    mw = o.matrix_world.copy()
    o.parent = None
    o.data = o.data.copy()
    o.data.transform(mw)
    o.matrix_world.identity()
for o in [o for o in scene.objects if o.type == 'EMPTY']:
    bpy.data.objects.remove(o, do_unlink=True)

table_names = [o.name for o in meshes if o.name.startswith('矮几')]
cloth = [o for o in meshes if o.name == 'Detail_Washcloth']
main_parts = [o for o in meshes if o not in cloth]


def hull(objs):
    bm = bmesh.new()
    for o in objs:
        for v in o.data.vertices:
            bm.verts.new(o.matrix_world @ v.co)
    bmesh.ops.convex_hull(bm, input=bm.verts[:])
    return bm


def bbox_box(objs):   # axis-aligned box: the bed and table are rectilinear, a box is the cleanest blocker
    xs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    lo = [min(p[i] for p in xs) for i in range(3)]; hi = [max(p[i] for p in xs) for i in range(3)]
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = [(lo[i] + hi[i]) / 2 + v.co[i] * (hi[i] - lo[i]) for i in range(3)]
    return bm


pre = PREV / 'QN02e_prebake.png'
render_quick_view(meshes, pre, az_deg=-32, el_deg=22, dist_mult=1.25, lens=45, res=(1024, 768))

root = bpy.data.objects.new(ASSET, None)
scene.collection.objects.link(root)

# collision before joining: bed (incl. mat) box + table (incl. basin) box, one object
bed_objs = [o for o in main_parts if o.name not in table_names and not o.name.startswith('Detail_')]
tab_objs = [o for o in main_parts if o.name in table_names or o.name.startswith('Detail_Water')]
bm = bbox_box(bed_objs)
bm2 = bbox_box(tab_objs)
me = bpy.data.meshes.new(f'{ASSET}_Collision')
bm.to_mesh(me); bm.free()
me2 = bpy.data.meshes.new('tmp'); bm2.to_mesh(me2); bm2.free()
col_obj = bpy.data.objects.new(f'{ASSET}_Collision', me)
tmp = bpy.data.objects.new('tmp', me2)
for o in (col_obj, tmp):
    scene.collection.objects.link(o)
bpy.ops.object.select_all(action='DESELECT')
col_obj.select_set(True); tmp.select_set(True)
bpy.context.view_layer.objects.active = col_obj
bpy.ops.object.join()
col_obj.display_type = 'WIRE'

# join
bpy.ops.object.select_all(action='DESELECT')
for o in main_parts:
    o.select_set(True)
bpy.context.view_layer.objects.active = main_parts[0]
bpy.ops.object.join()
main = bpy.context.view_layer.objects.active
main.name = main.data.name = f'{ASSET}_LOD0'
det = cloth[0]
det.name = det.data.name = f'{ASSET}_Detail_Washcloth_LOD0'

# the wood, mat and cloth materials read their photo textures through the 'GrainUV' layer by name: unwrap the atlas
# into a separate 'BakeUV' layer (ensure_uv_non_overlapping would overwrite layer 0 = GrainUV), bake, then drop GrainUV
for o in (main, det):
    if 'BakeUV' not in o.data.uv_layers:
        o.data.uv_layers.new(name='BakeUV')
    o.data.uv_layers.active = o.data.uv_layers['BakeUV']
bpy.ops.object.select_all(action='DESELECT')
for o in (main, det):
    o.select_set(True)
bpy.context.view_layer.objects.active = main
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(60.0), island_margin=0.004, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, scale=True, margin_method='SCALED', margin=0.004)
bpy.ops.object.mode_set(mode='OBJECT')
for o in (main, det):
    import numpy as np
    uv = o.data.uv_layers['BakeUV'].data
    c = np.empty(len(uv) * 2, np.float32); uv.foreach_get('uv', c)
    assert c.min() > -1e-4 and c.max() < 1 + 1e-4, f'{o.name}: BakeUV outside 0-1 ({c.min():.3f}..{c.max():.3f})'
tex = bake_pbr_atlas([main, det], TEX_DIR, prefix=ASSET, size=2048, samples=16, ao_samples=32, margin=6)
for o in (main, det):
    for l in [l for l in o.data.uv_layers if l.name != 'BakeUV']:
        o.data.uv_layers.remove(l)
mat = make_baked_pbr_material(f'M_{ASSET}', tex)
for o in (main, det):
    o.data.materials.clear()
    o.data.materials.append(mat)

post = PREV / 'QN02e_postbake.png'
render_quick_view([main, det], post, az_deg=-32, el_deg=22, dist_mult=1.25, lens=45, res=(1024, 768))
stitch_side_by_side([pre, post], PREV / 'QN02e_pre_vs_post_bake.png', target_h=768)

for o in (main, det, col_obj):
    o.parent = root
l1 = make_decimated_lod(main, f'{ASSET}_LOD1', 0.50, parent=root)
l2 = make_decimated_lod(main, f'{ASSET}_LOD2', 0.15, parent=root)
d1 = make_decimated_lod(det, f'{ASSET}_Detail_Washcloth_LOD1', 0.50, parent=root)
d2 = make_decimated_lod(det, f'{ASSET}_Detail_Washcloth_LOD2', 0.15, parent=root)

a, b = PREV / 'QN02e_lod0.png', PREV / 'QN02e_lod1.png'
render_quick_view([main], a, az_deg=-32, el_deg=22, dist_mult=1.25, lens=45, res=(960, 720))
render_quick_view([l1], b, az_deg=-32, el_deg=22, dist_mult=1.25, lens=45, res=(960, 720))
stitch_side_by_side([a, b], PREV / 'QN02e_LOD0_vs_LOD1.png', target_h=720)
for p in (a, b):
    p.unlink()

info = export_asset_bundle(
    asset_id=ASSET, name_zh='藥鋪病床角（木床、草蓆、矮几、一盆熱水）', root_obj=root,
    lod0_objs=[main], lod1_objs=[l1], lod2_objs=[l2], detail_objs=[det, d1, d2], col_obj=col_obj,
    tex_paths=tex, tex_size=2048, min_tier='standard',
    origin_desc='bottom-center of the set at z=0, front facing -Y; bed runs along X with the headboard at +X',
    note='單人木床 1.9 × 0.9 m（只有床頭板，床尾開放）、平鋪草蓆、床頭旁矮几上一盆半滿清水；素布巾為 Detail_Washcloth。乾淨但舊，是新人醒來的重生點。',
    reference='art/references/QN02e/prompt.txt', export_dir=EXP)
print('QN02E_EXPORT', json.dumps(info['lod_totals']), info['dimensions_m'])
