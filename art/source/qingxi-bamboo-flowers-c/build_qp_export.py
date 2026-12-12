"""Export items of a 12/04 bamboo build module (build_qp04a / build_qp04b / build_qp04c / build_qp07): build the item,
bake one atlas, LOD1/LOD2, a box collision where it blocks the way, export.

  blender -b --factory-startup -P art/source/qingxi-bamboo-flowers-c/build_qp_export.py -- <module> <item> [<item> ...]

Per module (MODULES below): the ID prefix, atlas size, whether the piece gets a collision box and the reference.
Each item is its own asset art/exports/qingxi-bamboo-flowers-c/<prefix>/<prefix>_<item>/. Materials that read a photo
through the 'GrainUV' layer by name keep working because the atlas is unwrapped into a separate 'BakeUV' layer, and
the other UV layers are dropped after the bake. Bake intermediates go to workspaces/tooling/bake-cache, outside the repo.
"""
from pathlib import Path
import importlib
import json
import math
import sys
import bpy
import bmesh
import numpy as np

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from qp_common import (   # noqa: E402
    TOOLING_ROOT, REPO_ROOT, bake_pbr_atlas, make_baked_pbr_material, make_decimated_lod, render_quick_view,
    stitch_side_by_side, export_asset_bundle,
)

# prefix, atlas px, collision, reference, why the atlas size
MODULES = {
    'build_qp04a': ('QP04a', 2048, None, 'art/references/QP04a/prompt.txt (lowfence-three-view-cand-1.png); docs/execution/2026-12-04/refs/QP04 (E2, H2)'),
    'build_qp04b': ('QP04b', 2048, None, 'art/references/QP04b/prompt.txt (crossfence-three-view-cand-3.png); docs/execution/2026-12-04/refs/QP04 (H3, E1)'),
    'build_qp04c': ('QP04c', 2048, None, 'art/references/QP04c/prompt.txt (densefence-three-view-cand-3.png); docs/execution/2026-12-04/refs/QP04 (P3, N1)'),
    'build_qp07': ('QP07', 1024, None, 'art/references/QP07/prompt.txt (stakes-three-view-cand-3.png); docs/execution/2026-12-04/refs/QP07 (A1, A2)'),
}


def drop_uv_except(o, keep):
    """Remove every UV layer but `keep`, one at a time by name: holding references to several layers and removing them
    in a row deletes the wrong ones once the first removal shifts the others (that lost the stove its bake UVs)."""
    while True:
        other = next((l.name for l in o.data.uv_layers if l.name != keep), None)
        if other is None:
            break
        o.data.uv_layers.remove(o.data.uv_layers[other])
    assert [l.name for l in o.data.uv_layers] == [keep], f'{o.name}: UV layers {[l.name for l in o.data.uv_layers]}'


ATTRS = ('pw', 'cut', 'crk', 'gz', 'tone', 'wind', 'phase', 'shade', 'yel', 'nr')


def finish_attrs(o, wind):
    """After the bake: for plants, the wind data the way undergrowth-c ships it (COLOR_0 'Col': RGB grey shade, A 1;
    UV2 'Wind': u = wind weight, 0 on the bamboo and rope, up to 1 at the leaf tips; v = phase), then drop the build
    attributes so they are not exported."""
    me = o.data
    if wind:
        n = len(me.loops)
        vi = np.empty(n, np.int64); me.loops.foreach_get('vertex_index', vi)

        def pt(name, default):
            a = me.attributes.get(name)
            if a is None:
                return np.full(len(me.vertices), default, np.float32)
            v = np.empty(len(me.vertices), np.float32); a.data.foreach_get('value', v)
            return v
        w, ph, sh = pt('wind', 0.0)[vi], pt('phase', 0.0)[vi], pt('shade', 1.0)[vi]
        sh = np.where(sh <= 0.0, 1.0, sh)   # bamboo and rope carry no shade: full white, so glTF's COLOR_0 multiply leaves them alone
        uv = me.uv_layers.new(name='Wind')
        uv.data.foreach_set('uv', np.dstack([w, ph]).astype(np.float32).ravel())
        rgba = np.stack([sh, sh, sh, np.ones_like(sh)], axis=1)
        ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
        ca.data.foreach_set('color', np.clip(rgba, 0, 1).astype(np.float32).ravel())
        me.color_attributes.active_color = ca
        me.color_attributes.render_color_index = 0
    for name in ATTRS:
        a = me.attributes.get(name)
        if a is not None:
            me.attributes.remove(a)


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


def run(mod_name, item):
    prefix, size, want_col, ref = MODULES[mod_name]
    mod = importlib.import_module(mod_name)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    asset = f'{prefix}_{item}'
    root0, parts, dets, meta = mod.build(item)
    size = meta.get('atlas', size)   # batch three: a big piece (a roof, a whole floor of litter) asks for 2048 in its meta
    if want_col is None:   # per item: anything standing on the floor taller than 0.3 m gets a box
        want_col = meta.get('collision', False)
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    meshes = [o for o in scene.objects if o.type == 'MESH']
    for o in meshes:   # apply modifiers, bake every transform into the mesh, keep world placement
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
    glow_objs = [o for o in meshes if o.name.startswith('Glow_')]   # own small atlas + emissive material, never in the main bake
    det_objs = [o for o in meshes if o.name.startswith('Detail_')]
    main_parts = [o for o in meshes if o not in det_objs and o not in glow_objs]

    prev = REPO_ROOT / f'art/previews/qingxi-bamboo-flowers-c/{prefix}'
    prev.mkdir(parents=True, exist_ok=True)
    pre = prev / f'{asset}_prebake.png'
    render_quick_view(meshes, pre, az_deg=-32, el_deg=22, dist_mult=1.3, lens=45, res=(1024, 768))

    root = bpy.data.objects.new(asset, None)
    scene.collection.objects.link(root)
    col_obj = bbox_box(f'{asset}_Collision', main_parts) if want_col else None

    bpy.ops.object.select_all(action='DESELECT')
    for o in main_parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = main_parts[0]
    bpy.ops.object.join()
    main = bpy.context.view_layer.objects.active
    main.name = main.data.name = f'{asset}_LOD0'
    if det_objs:   # all Detail_* parts join into one detail object
        bpy.ops.object.select_all(action='DESELECT')
        for o in det_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = det_objs[0]
        bpy.ops.object.join()
        d = bpy.context.view_layer.objects.active
        tag = meta.get('detail_tag', 'Parts')
        d.name = d.data.name = f'{asset}_Detail_{tag}_LOD0'
        det_objs = [d]
    bake_objs = [main] + det_objs
    glow, gtag = None, meta.get('glow_tag', 'Embers')
    if glow_objs:
        bpy.ops.object.select_all(action='DESELECT')
        for o in glow_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = glow_objs[0]
        bpy.ops.object.join()
        glow = bpy.context.view_layer.objects.active
        glow.name = glow.data.name = f'{asset}_{gtag}_LOD0'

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
    tex_dir = TOOLING_ROOT / f'bake-cache/qingxi-bamboo-flowers-c/{prefix}/{item}'
    tex = bake_pbr_atlas(bake_objs, tex_dir, prefix=asset, size=size, samples=16, ao_samples=32, margin=8)
    for o in bake_objs:
        drop_uv_except(o, 'BakeUV')
    mat = make_baked_pbr_material(f'M_{asset}', tex, double_sided=bool(meta.get('double_sided')))
    for o in bake_objs:
        o.data.materials.clear()
        o.data.materials.append(mat)
        finish_attrs(o, meta.get('wind', False))
    gtex = {}
    if glow is not None:   # the glowing part: its own 512 atlas, the albedo doubles as the emission map
        if 'BakeUV' not in glow.data.uv_layers:
            glow.data.uv_layers.new(name='BakeUV')
        glow.data.uv_layers.active = glow.data.uv_layers['BakeUV']
        bpy.ops.object.select_all(action='DESELECT'); glow.select_set(True); bpy.context.view_layer.objects.active = glow
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(60.0), island_margin=0.01, correct_aspect=True, scale_to_bounds=False)
        bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, scale=True, margin_method='SCALED', margin=0.01)
        bpy.ops.object.mode_set(mode='OBJECT')
        gtex = bake_pbr_atlas([glow], tex_dir / 'glow', prefix=f'{asset}_{gtag}', size=512, samples=16, ao_samples=16, margin=8)
        drop_uv_except(glow, 'BakeUV')
        gmat = make_baked_pbr_material(f'M_{asset}_{gtag}', gtex)
        bs = next(n for n in gmat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        alb = next(n for n in gmat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and '_Albedo' in n.image.name)
        gmat.node_tree.links.new(alb.outputs['Color'], bs.inputs['Emission Color'])
        bs.inputs['Emission Strength'].default_value = meta.get('glow_strength', 4.0)
        glow.data.materials.clear(); glow.data.materials.append(gmat)

    post = prev / f'{asset}_postbake.png'
    render_quick_view(bake_objs, post, az_deg=-32, el_deg=22, dist_mult=1.3, lens=45, res=(1024, 768))
    stitch_side_by_side([pre, post], prev / f'{asset}_pre_vs_post_bake.png', target_h=768)
    pre.unlink()

    for o in bake_objs + ([col_obj] if col_obj else []) + ([glow] if glow else []):
        o.parent = root
    l1 = make_decimated_lod(main, f'{asset}_LOD1', 0.50, parent=root)
    l2 = make_decimated_lod(main, f'{asset}_LOD2', 0.15, parent=root)
    g1 = g2 = None
    if glow is not None:   # the glow is not a Detail_: it stays on every tier, its LODs follow the main ones
        g1 = make_decimated_lod(glow, f'{asset}_{gtag}_LOD1', 0.50, parent=root)
        g2 = make_decimated_lod(glow, f'{asset}_{gtag}_LOD2', 0.15, parent=root)
    dl = []
    for d in det_objs:
        dl += [make_decimated_lod(d, d.name.replace('_LOD0', '_LOD1'), 0.50, parent=root),
               make_decimated_lod(d, d.name.replace('_LOD0', '_LOD2'), 0.15, parent=root)]

    a, b = prev / f'{asset}_lod0.png', prev / f'{asset}_lod1.png'
    render_quick_view([main], a, az_deg=-32, el_deg=22, dist_mult=1.3, lens=45, res=(960, 720))
    render_quick_view([l1], b, az_deg=-32, el_deg=22, dist_mult=1.3, lens=45, res=(960, 720))
    stitch_side_by_side([a, b], prev / f'{asset}_LOD0_vs_LOD1.png', target_h=720)
    for p in (a, b):
        p.unlink()

    info = export_asset_bundle(
        asset_id=asset, name_zh=meta['name_zh'], root_obj=root,
        lod0_objs=[main] + ([glow] if glow else []), lod1_objs=[l1] + ([g1] if g1 else []),
        lod2_objs=[l2] + ([g2] if g2 else []), detail_objs=det_objs + dl, col_obj=col_obj,
        tex_paths={**tex, **{f'glow_{k}': v for k, v in gtex.items()}}, tex_size=size, min_tier='standard',
        origin_desc=meta.get('origin', 'bottom-center at z=0 (ground), front facing -Y'),
        note=(f"{meta['size']}。" if meta.get('size') else '') + meta['note'],
        reference=ref, export_dir=REPO_ROOT / f'art/exports/qingxi-bamboo-flowers-c/{prefix}/{asset}')
    p = REPO_ROOT / f'art/exports/qingxi-bamboo-flowers-c/{prefix}/{asset}/model_info.json'
    mi = json.loads(p.read_text(encoding='utf-8'))
    if not want_col:
        mi['collision'] = False
        mi['collision_note'] = meta.get('collision_note', 'a small piece on a table or shelf, never in the way')
    if meta.get('double_sided'):   # single-sided leaves / blades: the material must render both faces
        mi['double_sided'] = True
        mi['double_sided_note'] = 'single-sided leaf and blade cards: set the material to Render Face Both (URP _Cull = Off)'
    if meta.get('wind'):
        mi['wind'] = True
        mi['wind_note'] = 'vertex colour COLOR_0 (RGB grey shade 0.78-1, A 1; white on the bamboo and rope) and UV2 Wind (u: wind weight, 0 on the bamboo, rope and stem foot, up to 1 at the leaf tips; v: phase) on every LOD, as undergrowth-c'
    if 'mountOffsetZ' in meta:
        mi['mountOffsetZ'] = meta['mountOffsetZ']
    if meta.get('origin_axis'):   # a spout or handle on one side: the origin stays on the body axis, model_info says where the box centre is
        mi['origin_x_centre_m'] = round((mi['bounds_min_m'][0] + mi['bounds_max_m'][0]) / 2, 4)
        mi['origin_note'] = meta['origin_axis']
    if glow is not None:
        for f in gtex.values():
            mi['texture_resolution_px'][Path(f).name] = [512, 512]
        mi['emissive'] = {'objects': f'{asset}_{gtag}_LOD0/1/2', 'material': f'M_{asset}_{gtag}',
                          'note': 'separate material, its own 512 atlas; the albedo is also the emission map (URP: _EmissionMap = '
                                  f"Albedo, emission colour white x {meta.get('glow_strength', 4.0)}); swap the material to put the fire out"}
    p.write_text(json.dumps(mi, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('QP_ITEM_EXPORT', asset, json.dumps(info['lod_totals']), info['dimensions_m'])


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    for it in args[1:]:
        run(args[0], it)
