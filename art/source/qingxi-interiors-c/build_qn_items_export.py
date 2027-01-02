"""Export items of a batch-two build module (build_qn03b / build_qn03c / build_qn03d / build_qn04b / build_qn04c):
build the item, bake one atlas, LOD1/LOD2, an optional box collision, export.

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn_items_export.py -- <module> <item> [<item> ...]

Per module (MODULES below): the ID prefix, atlas size, whether the piece gets a collision box and the reference.
Each item is its own asset art/exports/qingxi-interiors-c/<prefix>/<prefix>_<item>/. Materials that read a photo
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

from build_qn02d_common import (   # noqa: E402
    TOOLING_ROOT, REPO_ROOT, bake_pbr_atlas, make_baked_pbr_material, make_decimated_lod, render_quick_view,
    stitch_side_by_side, export_asset_bundle,
)

# prefix, atlas px, collision, reference, why the atlas size
MODULES = {
    'build_qn03b': ('QN03b', 2048, True, 'art/references/QN03b/prompt.txt (table-bench-three-view-cand-1.png)'),
    'build_qn03c': ('QN03c', 1024, False, 'art/references/QN03c/prompt.txt (teaset-three-view-cand-3.png)'),
    'build_qn04b': ('QN04b', 2048, True, 'art/references/QN04b/prompt.txt (shelf-three-view-cand-1.png)'),
    'build_qn04c': ('QN04c', 1024, None, 'art/references/QN04c/prompt.txt (pottery-three-view-cand-4.png)'),
    'build_qn03a': ('QN03a', 2048, None, 'art/references/QN03a/prompt.txt (plankbay-three-view-cand-1.png)'),
    'build_qn04a': ('QN04a', 2048, None, 'art/references/QN04a/prompt.txt (stair-three-view-cand-1.png, upperfloor-three-view-cand-3.png)'),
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


def boxes_mesh(name, boxes):
    bm = bmesh.new()
    for lo, hi in boxes:
        r = bmesh.ops.create_cube(bm, size=1.0)
        for v in r['verts']:
            v.co = [(lo[i] + hi[i]) / 2 + v.co[i] * (hi[i] - lo[i]) for i in range(3)]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.display_type = 'WIRE'
    return o


def twin_faces(o):
    """Parts that repeat many times (the pan tiles of a roof) may share the atlas space of a few of them: FACE attributes
    uv_own (this copy's number, 0 = not shared), uv_from (the copy whose UVs it uses) and uv_fi (which face of the copy), and a
    POINT attribute uv_vi (which vertex of the copy). Returns ({face index: key}, {face index: key of its master}, vertex numbers)."""
    A = o.data.attributes
    if 'uv_own' not in A:
        return {}, {}, []
    own, frm, fi = ([int(round(d.value)) for d in A[k].data] for k in ('uv_own', 'uv_from', 'uv_fi'))
    return ({i: (own[i], fi[i]) for i in range(len(own)) if own[i] and own[i] == frm[i]},
            {i: (frm[i], fi[i]) for i in range(len(own)) if own[i] and own[i] != frm[i]}, [int(round(d.value)) for d in A['uv_vi'].data])


def fill_unbaked(tex):
    """The bake leaves black where no island lies. A face whose island is smaller than one texel, or whose texels all belong to
    a neighbour, then shows as a black triangle. Fill those texels with the colours round them (averaged down a pyramid and back)."""
    ims = {}
    for k in ('Albedo', 'Normal', 'ORM', 'MaskURP'):
        im = bpy.data.images.load(str(tex[k]), check_existing=False)
        im.colorspace_settings.name = 'Non-Color'
        im.alpha_mode = 'CHANNEL_PACKED'
        w, h = im.size
        a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
        ims[k] = (im, a.reshape(h, w, 4))
    ok = ims['ORM'][1][:, :, 1] > 0.004                       # nothing baked has a roughness of 0
    for k, (im, a) in ims.items():
        lv = [(a * ok[..., None], ok.astype(np.float32))]
        while lv[-1][1].shape[0] > 1:
            c, w = lv[-1]
            n = c.shape[0] // 2
            c, w = c.reshape(n, 2, n, 2, 4).sum((1, 3)), w.reshape(n, 2, n, 2).sum((1, 3))
            q = np.maximum(w, 1e-9)[..., None]
            lv.append((c / q * (w > 0)[..., None], (w > 0).astype(np.float32)))
        out = lv[-1][0]
        for c, w in lv[-2::-1]:
            up = out.repeat(2, 0).repeat(2, 1)
            out = np.where(w[..., None] > 0, c, up)
        im.pixels.foreach_set(np.clip(out, 0, 1).astype(np.float32).ravel())
        im.filepath_raw = str(tex[k])
        im.file_format = 'PNG'
        im.save()
        bpy.data.images.remove(im)
    print(f'FILLED {100 * (1 - ok.mean()):.1f}% of the atlas was not baked')


def drop_packed_maps():
    """Remove the maps a builder computed and packed (float images, 64 MB each) once no exported mesh uses them;
    the builder makes them again, so they must not travel in the .blend."""
    used = {n.image for o in bpy.data.objects if o.type == 'MESH' for sl in o.material_slots
            if sl.material and sl.material.use_nodes for n in sl.material.node_tree.nodes if n.type == 'TEX_IMAGE'}
    for im in list(bpy.data.images):
        if im.packed_file and im.is_float and im not in used:
            bpy.data.images.remove(im)


def run(mod_name, item):
    mod = importlib.import_module(mod_name)
    # a module may hold items of several IDs (build_qn03e: the r4 tea-house dressing QN03e-QN03n); its ITEM_SPEC gives
    # each item its own (prefix, atlas px, collision, reference)
    prefix, size, want_col, ref = getattr(mod, 'ITEM_SPEC', {}).get(item) or MODULES[mod_name]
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

    prev = REPO_ROOT / f'art/previews/qingxi-interiors-c/{prefix}'
    prev.mkdir(parents=True, exist_ok=True)
    pre = prev / f'{asset}_prebake.png'
    render_quick_view(meshes, pre, az_deg=-32, el_deg=22, dist_mult=1.3, lens=45, res=(1024, 768))

    root = bpy.data.objects.new(asset, None)
    scene.collection.objects.link(root)
    col_obj = None
    if want_col:   # meta['collision_boxes'] = [(lo, hi), ...] where one box round everything would block a doorway or a whole corner
        col_obj = (boxes_mesh(f'{asset}_Collision', meta['collision_boxes']) if meta.get('collision_boxes')
                   else bbox_box(f'{asset}_Collision', main_parts))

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
    # faces tagged 'uv_strip' (the sides of thin swept tubes such as straw stalks) keep their GrainUV as one long strip per
    # tube instead of one sliver island per face, which leaves hundreds of tubes under a texel each after packing
    strip = [o for o in bake_objs if o.data.attributes.get('uv_strip') is not None]
    twins = {o.name: twin_faces(o) for o in bake_objs}
    shared = any(t[1] for t in twins.values())
    if strip or shared:
        for o in bake_objs:
            at = o.data.attributes.get('uv_strip')
            tw = twins[o.name][1]
            flags = [(at.data[i].value < 0.5 if at is not None else True) and i not in tw for i in range(len(o.data.polygons))]
            o.data.polygons.foreach_set('select', flags)
        bpy.ops.object.mode_set(mode='EDIT')
    else:
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60.0), island_margin=0.004, area_weight=0.0, correct_aspect=True,
                             scale_to_bounds=False)
    if strip:
        bpy.ops.object.mode_set(mode='OBJECT')
        ratios = []
        for o in bake_objs:
            at = o.data.attributes.get('uv_strip')
            uv = o.data.uv_layers['BakeUV'].data
            for i, poly in enumerate(o.data.polygons):
                if (at is None or at.data[i].value < 0.5) and poly.area > 1e-8 and i not in twins[o.name][1]:
                    us = [uv[li].uv for li in poly.loop_indices]
                    a2 = sum(abs((us[k].x - us[0].x) * (us[k + 1].y - us[0].y) - (us[k + 1].x - us[0].x) * (us[k].y - us[0].y))
                             for k in range(1, len(us) - 1)) / 2
                    ratios.append(a2 / poly.area)
        ratios.sort()
        k_uv = ratios[len(ratios) // 2] if ratios else 1.0
        sc = math.sqrt(k_uv) * 0.8     # GrainUV is metres / 0.8
        for o in strip:
            at = o.data.attributes['uv_strip']
            g = o.data.uv_layers.get('GrainUV')
            uv = o.data.uv_layers['BakeUV'].data
            for i, poly in enumerate(o.data.polygons):
                if at.data[i].value >= 0.5 and g is not None:
                    for li in poly.loop_indices:
                        uv[li].uv = g.data[li].uv * sc
        bpy.ops.object.mode_set(mode='EDIT')
    # faces tagged with a 'uv_small' factor (a big, repetitive part such as a coir cape's tufts) get that much of their
    # share of the atlas: their islands are shrunk before packing, so the rest of the piece keeps its texel density
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in bake_objs:
        at = o.data.attributes.get('uv_small')
        if at is None or at.domain != 'FACE':
            continue
        uv = o.data.uv_layers['BakeUV'].data
        for poly, val in zip(o.data.polygons, at.data):
            if val.value > 0.0 and val.value != 1.0:
                for li in poly.loop_indices:
                    uv[li].uv = uv[li].uv * val.value
    if shared:
        for o in bake_objs:
            tw = twins[o.name][1]
            o.data.polygons.foreach_set('select', [i not in tw for i in range(len(o.data.polygons))])
    bpy.ops.object.mode_set(mode='EDIT')
    ts = bpy.context.scene.tool_settings
    sync = ts.use_uv_select_sync
    ts.use_uv_select_sync = True   # every face's UVs selected with the mesh, the shrunk ones included: pack them all
    if not shared:
        bpy.ops.mesh.select_all(action='SELECT')
    if meta.get('uv_margin_px'):   # a piece of thousands of small islands: the usual gap would be most of the atlas
        bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, scale=True, margin_method='FRACTION', margin=meta['uv_margin_px'] / size)
    else:
        bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, scale=True, margin_method='SCALED', margin=0.004)
    ts.use_uv_select_sync = sync
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in bake_objs:   # the tag has done its job: keep it out of the exported meshes
        for an in ('uv_small', 'uv_strip', 'uv_own', 'uv_from', 'uv_fi', 'uv_vi'):
            if an in o.data.attributes:
                o.data.attributes.remove(o.data.attributes[an])
    for o in bake_objs:
        uv = o.data.uv_layers['BakeUV'].data
        for i in twins[o.name][1]:   # filled in below
            for li in o.data.polygons[i].loop_indices:
                uv[li].uv = (0.0, 0.0)
        c = np.empty(len(uv) * 2, np.float32); uv.foreach_get('uv', c)
        assert c.min() > -1e-4 and c.max() < 1 + 1e-4, f'{o.name}: BakeUV outside 0-1 ({c.min():.3f}..{c.max():.3f})'
    twin_loops = {}
    for o in bake_objs:   # the copies take their master's UVs, one tile over while baking so that only the masters are baked
        masters, tw, vi = twins[o.name]
        if not tw:
            continue
        uv, me, src = o.data.uv_layers['BakeUV'].data, o.data, {}
        for i, key in masters.items():
            for li in me.polygons[i].loop_indices:
                src[key, vi[me.loops[li].vertex_index]] = uv[li].uv.copy()
        ls = []
        for i, key in tw.items():
            for li in me.polygons[i].loop_indices:
                q = src[key, vi[me.loops[li].vertex_index]]
                uv[li].uv = (q.x + 2.0, q.y)
                ls.append(li)
        twin_loops[o.name] = ls
        print('UV_SHARED', o.name, len(masters), 'faces baked,', len(tw), 'share them')
    tex_dir = TOOLING_ROOT / f'bake-cache/qingxi-interiors-c/{prefix}/{item}'
    tex = bake_pbr_atlas(bake_objs, tex_dir, prefix=asset, size=size, samples=16, ao_samples=32, margin=meta.get('uv_margin_px', 8))
    fill_unbaked(tex)
    for o in bake_objs:
        for li in twin_loops.get(o.name, ()):
            d = o.data.uv_layers['BakeUV'].data[li]
            d.uv = (d.uv.x - 2.0, d.uv.y)
    for o in bake_objs:
        drop_uv_except(o, 'BakeUV')
    mat = make_baked_pbr_material(f'M_{asset}', tex)
    for o in bake_objs:
        o.data.materials.clear()
        o.data.materials.append(mat)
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
        fill_unbaked(gtex)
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

    drop_packed_maps()
    info = export_asset_bundle(
        asset_id=asset, name_zh=meta['name_zh'], root_obj=root,
        lod0_objs=[main] + ([glow] if glow else []), lod1_objs=[l1] + ([g1] if g1 else []),
        lod2_objs=[l2] + ([g2] if g2 else []), detail_objs=det_objs + dl, col_obj=col_obj,
        tex_paths={**tex, **{f'glow_{k}': v for k, v in gtex.items()}}, tex_size=size, min_tier='standard',
        origin_desc=meta.get('origin', 'bottom-center at z=0 (floor or table top), front facing -Y'),
        note=(f"{meta['size']}。" if meta.get('size') else '') + meta['note'],
        reference=ref, export_dir=REPO_ROOT / f'art/exports/qingxi-interiors-c/{prefix}/{asset}')
    p = REPO_ROOT / f'art/exports/qingxi-interiors-c/{prefix}/{asset}/model_info.json'
    mi = json.loads(p.read_text(encoding='utf-8'))
    if not want_col:
        mi['collision'] = False
        mi['collision_note'] = meta.get('collision_note', 'a small piece on a table or shelf, never in the way')
    if meta.get('double_sided'):   # single-sided leaves / blades: the material must render both faces
        mi['double_sided'] = True
        mi['double_sided_note'] = 'single-sided leaf and blade cards: set the material to Render Face Both (URP _Cull = Off)'
    if meta.get('hangs_on'):   # its parts are held by another asset, not by one another (validate_qn skips the floating test for it)
        mi['hangs_on'] = meta['hangs_on']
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
    print('QN_ITEM_EXPORT', asset, json.dumps(info['lod_totals']), info['dimensions_m'])


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:]
    for it in args[1:]:
        run(args[0], it)
