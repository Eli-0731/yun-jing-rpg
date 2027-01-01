"""Shared QN02d baking, ORM/MaskURP packing, LOD, collision, export, and comparison-sheet utilities (Blender 4.5.3)."""
from pathlib import Path
import json
import math
import os
import bpy
import os as _qos, sys as _qsys
_qsys.path.insert(0, _qos.path.dirname(_qos.path.abspath(__file__)))
import qn_gpu   # 12-15：Cycles 用顯示卡
import bmesh
import numpy as np
from mathutils import Vector

SOURCE_DIR = Path(__file__).resolve().parent
REPO_ROOT = SOURCE_DIR.parents[2]
TOOLING_ROOT = REPO_ROOT.parent / 'tooling'
PREVIEW_ROOT = REPO_ROOT / 'art/previews/qingxi-interiors-c/QN02d'
TEXTURE_ROOT = TOOLING_ROOT / 'bake-cache/qingxi-interiors-c/QN02d'   # bake intermediates, outside the repo
EXPORT_ROOT = REPO_ROOT / 'art/exports/qingxi-interiors-c/QN02d'
REF_ROOT = REPO_ROOT / 'art/references/QN02d'
BLEND_DIR = SOURCE_DIR / 'blend'

for _d in (PREVIEW_ROOT, TEXTURE_ROOT, EXPORT_ROOT, BLEND_DIR):
    _d.mkdir(parents=True, exist_ok=True)


def enable_cycles_gpu(scene, samples=64):
    """Cycles 烘焙／渲染：12-15 起用顯示卡（qn_gpu），找不到才用 CPU。"""
    scene.render.engine = 'CYCLES'
    qn_gpu.use_gpu(scene)
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    return scene.cycles.device


def ensure_uv_non_overlapping(objs, angle_deg=58.0, island_margin=0.018):
    """Unwrap all provided mesh objects together into a single clean [0, 1] UV atlas with generous margin."""
    bpy.ops.object.select_all(action='DESELECT')
    mesh_objs = [o for o in objs if o.type == 'MESH']
    if not mesh_objs:
        return
    for o in mesh_objs:
        if not o.data.uv_layers:
            o.data.uv_layers.new(name='UVMap')
        o.data.uv_layers.active_index = 0
        o.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objs[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(
        angle_limit=math.radians(angle_deg),
        island_margin=island_margin,
        area_weight=0.0,
        correct_aspect=True,
        scale_to_bounds=False,
    )
    try:
        bpy.ops.uv.pack_islands(
            udim_source='CLOSEST_UDIM',
            rotate=True,
            scale=True,
            margin_method='SCALED',
            margin=island_margin,
        )
    except Exception:
        pass
    bpy.ops.object.mode_set(mode='OBJECT')

    # Clamp UVs strictly inside [0.002, 0.998] to avoid any boundary bleed or OOB QA findings
    for o in mesh_objs:
        uv_layer = o.data.uv_layers.active.data
        n = len(uv_layer)
        coords = np.empty(n * 2, dtype=np.float32)
        uv_layer.foreach_get('uv', coords)
        coords = coords.reshape(-1, 2)
        mn = coords.min(axis=0)
        mx = coords.max(axis=0)
        span = np.maximum(mx - mn, 1e-6)
        if mn[0] < 0.004 or mn[1] < 0.004 or mx[0] > 0.996 or mx[1] > 0.996:
            scale = min(0.988 / span[0], 0.988 / span[1], 1.0)
            coords = (coords - mn) * scale + 0.006
            uv_layer.foreach_set('uv', coords.ravel())


MARGIN_TYPE = 'EXTEND'   # 'ADJACENT_FACES': an exporter whose islands are cut across the grain sets this, so that the cut does not show (never used for normals: islands may be turned)


def _bake_pass(objs, img, bake_type, pass_filter=None, margin=12, samples=24):
    scene = bpy.context.scene
    scene.cycles.samples = samples
    scene.render.bake.margin = margin
    scene.render.bake.margin_type = 'EXTEND' if bake_type == 'NORMAL' else MARGIN_TYPE
    scene.render.bake.use_clear = True
    scene.render.bake.use_selected_to_active = False

    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]

    temp_nodes = []
    seen_mats = set()
    for o in objs:
        for slot in o.material_slots:
            mat = slot.material
            if not mat or mat in seen_mats:
                continue
            seen_mats.add(mat)
            mat.use_nodes = True
            nt = mat.node_tree
            tex = nt.nodes.new('ShaderNodeTexImage')
            tex.image = img
            nt.nodes.active = tex
            temp_nodes.append((nt, tex))

    if pass_filter:
        bpy.ops.object.bake(type=bake_type, pass_filter=pass_filter)
    else:
        bpy.ops.object.bake(type=bake_type)

    for nt, tex in temp_nodes:
        nt.nodes.remove(tex)


def _bake_scalar_socket_via_emit(objs, img, input_name, default_val=0.0, margin=12, samples=16):
    """Temporarily route a Principled BSDF input (e.g. Metallic or Base Color) into an Emission shader and bake EMIT."""
    saved = []
    seen_mats = set()
    for o in objs:
        for slot in o.material_slots:
            mat = slot.material
            if not mat or mat in seen_mats:
                continue
            seen_mats.add(mat)
            nt = mat.node_tree
            out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
            bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if not out or not bsdf:
                continue
            orig_links = [(l.from_socket, l.to_socket) for l in out.inputs['Surface'].links]
            emit = nt.nodes.new('ShaderNodeEmission')
            inp = bsdf.inputs[input_name]
            if inp.is_linked:
                src_sock = inp.links[0].from_socket
                nt.links.new(src_sock, emit.inputs['Color'])
            else:
                val = inp.default_value
                if isinstance(val, (int, float)):
                    emit.inputs['Color'].default_value = (val, val, val, 1.0)
                else:
                    emit.inputs['Color'].default_value = tuple(val)
            nt.links.new(emit.outputs['Emission'], out.inputs['Surface'])
            saved.append((nt, out, emit, orig_links))

    try:
        _bake_pass(objs, img, 'EMIT', margin=margin, samples=samples)
    finally:
        for nt, out, emit, orig_links in saved:
            for l in list(out.inputs['Surface'].links):
                nt.links.remove(l)
            for src, dst in orig_links:
                nt.links.new(src, dst)
            nt.nodes.remove(emit)


def _img_to_np(img):
    w, h = img.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    return arr.reshape((h, w, 4))


def _save_np_png(arr, path, colorspace='Non-Color'):
    h, w = arr.shape[:2]
    im = bpy.data.images.new(Path(path).stem, width=w, height=h, alpha=True, float_buffer=False)
    im.colorspace_settings.name = colorspace
    im.pixels.foreach_set(np.clip(arr, 0.0, 1.0).astype(np.float32).ravel())
    im.filepath_raw = str(path)
    im.file_format = 'PNG'
    im.save()
    bpy.data.images.remove(im)


def bake_pbr_atlas(objs, out_dir: Path, prefix: str, size=1024, samples=24, ao_samples=64, margin=12):
    """Bake Albedo (sRGB), Normal (OpenGL +Y), Roughness, Metallic, AO, and pack ORM & MaskURP."""
    out_dir.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    enable_cycles_gpu(scene, samples=samples)

    # IMPORTANT: metallic surfaces return black under Cycles DIFFUSE COLOR bake!
    # Baking Base Color via Emission preserves true metallic albedo accurately!
    alb_img = bpy.data.images.new(f'{prefix}_Albedo', size, size, alpha=False)
    alb_img.colorspace_settings.name = 'sRGB'
    _bake_scalar_socket_via_emit(objs, alb_img, 'Base Color', margin=margin, samples=samples)
    alb_path = out_dir / f'{prefix}_Albedo.png'
    alb_img.filepath_raw = str(alb_path)
    alb_img.file_format = 'PNG'
    alb_img.save()

    nrm_img = bpy.data.images.new(f'{prefix}_Normal', size, size, alpha=False)
    nrm_img.colorspace_settings.name = 'Non-Color'
    _bake_pass(objs, nrm_img, 'NORMAL', margin=margin, samples=samples)
    nrm_path = out_dir / f'{prefix}_Normal.png'
    nrm_img.filepath_raw = str(nrm_path)
    nrm_img.file_format = 'PNG'
    nrm_img.save()

    rgh_img = bpy.data.images.new(f'{prefix}_Roughness', size, size, alpha=False)
    rgh_img.colorspace_settings.name = 'Non-Color'
    _bake_pass(objs, rgh_img, 'ROUGHNESS', margin=margin, samples=samples)

    met_img = bpy.data.images.new(f'{prefix}_Metallic', size, size, alpha=False)
    met_img.colorspace_settings.name = 'Non-Color'
    _bake_scalar_socket_via_emit(objs, met_img, 'Metallic', default_val=0.0, margin=margin, samples=samples)

    ao_img = bpy.data.images.new(f'{prefix}_AO', size, size, alpha=False)
    ao_img.colorspace_settings.name = 'Non-Color'
    _bake_pass(objs, ao_img, 'AO', margin=margin, samples=ao_samples)

    ao_np = _img_to_np(ao_img)[:, :, 0]
    rgh_np = _img_to_np(rgh_img)[:, :, 0]
    met_np = _img_to_np(met_img)[:, :, 0]

    # ORM: R=AO, G=Roughness, B=Metallic, A=1
    orm = np.ones((size, size, 4), dtype=np.float32)
    orm[:, :, 0] = ao_np
    orm[:, :, 1] = rgh_np
    orm[:, :, 2] = met_np
    orm_path = out_dir / f'{prefix}_ORM.png'
    _save_np_png(orm, orm_path, 'Non-Color')

    # MaskURP: R=Metallic, G=AO, B=0, A=1-Roughness (Smoothness)
    mask_urp = np.zeros((size, size, 4), dtype=np.float32)
    mask_urp[:, :, 0] = met_np
    mask_urp[:, :, 1] = ao_np
    mask_urp[:, :, 2] = 0.0
    mask_urp[:, :, 3] = 1.0 - rgh_np
    mask_path = out_dir / f'{prefix}_MaskURP.png'
    _save_np_png(mask_urp, mask_path, 'Non-Color')

    for im in (alb_img, nrm_img, rgh_img, met_img, ao_img):
        bpy.data.images.remove(im)

    return {
        'Albedo': alb_path,
        'Normal': nrm_path,
        'ORM': orm_path,
        'MaskURP': mask_path,
    }


def make_baked_pbr_material(name: str, tex_paths: dict, double_sided=False):
    """Create a clean URP/glTF-ready Principled BSDF material driven strictly by Albedo, Normal, ORM."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')

    t_alb = nodes.new('ShaderNodeTexImage')
    t_alb.location = (-620, 300)
    t_alb.image = bpy.data.images.load(str(tex_paths['Albedo']), check_existing=True)
    t_alb.image.colorspace_settings.name = 'sRGB'
    links.new(t_alb.outputs['Color'], bsdf.inputs['Base Color'])

    t_orm = nodes.new('ShaderNodeTexImage')
    t_orm.location = (-620, 0)
    t_orm.image = bpy.data.images.load(str(tex_paths['ORM']), check_existing=True)
    t_orm.image.colorspace_settings.name = 'Non-Color'
    sep = nodes.new('ShaderNodeSeparateColor')
    sep.location = (-320, 0)
    links.new(t_orm.outputs['Color'], sep.inputs['Color'])
    links.new(sep.outputs['Green'], bsdf.inputs['Roughness'])
    links.new(sep.outputs['Blue'], bsdf.inputs['Metallic'])

    # Hook up glTF Material Output Occlusion so GLB exports occlusion cleanly
    ng_name = 'glTF Material Output'
    if ng_name not in bpy.data.node_groups:
        ng = bpy.data.node_groups.new(ng_name, 'ShaderNodeTree')
        ng.interface.new_socket(name='Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    else:
        ng = bpy.data.node_groups[ng_name]
    gltf_out = nodes.new('ShaderNodeGroup')
    gltf_out.node_tree = ng
    gltf_out.location = (0, -240)
    links.new(sep.outputs['Red'], gltf_out.inputs['Occlusion'])

    t_nrm = nodes.new('ShaderNodeTexImage')
    t_nrm.location = (-620, -320)
    t_nrm.image = bpy.data.images.load(str(tex_paths['Normal']), check_existing=True)
    t_nrm.image.colorspace_settings.name = 'Non-Color'
    nrm = nodes.new('ShaderNodeNormalMap')
    nrm.location = (-320, -320)
    nrm.inputs['Strength'].default_value = 1.0
    links.new(t_nrm.outputs['Color'], nrm.inputs['Color'])
    links.new(nrm.outputs['Normal'], bsdf.inputs['Normal'])

    return mat


def tri_count(obj):
    if obj.type != 'MESH':
        return 0
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def make_decimated_lod(src_obj, new_name, target_ratio, parent=None):
    dup = src_obj.copy()
    dup.data = src_obj.data.copy()
    dup.name = new_name
    dup.data.name = new_name
    bpy.context.scene.collection.objects.link(dup)
    dup.parent = parent
    dup.matrix_parent_inverse = src_obj.matrix_parent_inverse.copy()

    mod = dup.modifiers.new('Decimate', 'DECIMATE')
    mod.decimate_type = 'COLLAPSE'
    mod.ratio = target_ratio
    mod.use_collapse_triangulate = False

    bpy.ops.object.select_all(action='DESELECT')
    dup.select_set(True)
    bpy.context.view_layer.objects.active = dup
    bpy.ops.object.modifier_apply(modifier=mod.name)
    tri = dup.modifiers.new('Tri', 'TRIANGULATE')   # 12-09: the collapse leaves n-gons that Unity split differently; ship triangles
    tri.quad_method = 'BEAUTY'
    tri.ngon_method = 'BEAUTY'
    bpy.ops.object.modifier_apply(modifier=tri.name)
    bm = bmesh.new(); bm.from_mesh(dup.data)   # the collapse also leaves zero-area triangles the FBX exporter drops: remove them here
    bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges[:])
    bad = [f for f in bm.faces if f.calc_area() < 1e-12]
    if bad:
        bmesh.ops.delete(bm, geom=bad, context='FACES')
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    seen, dupes = set(), []   # and triangles repeated on the same three vertices (the FBX export validates them away)
    for f in bm.faces:
        k = tuple(sorted(v.index for v in f.verts))
        (dupes if k in seen else seen.add(k) or []).append(f) if k in seen else seen.add(k)
    if dupes:
        bmesh.ops.delete(bm, geom=dupes, context='FACES')
    bm.to_mesh(dup.data); bm.free()
    dup.data.validate(clean_customdata=False)
    return dup


def make_convex_collision(src_objs, name, parent=None, target_faces=48):
    """Build a clean convex hull collision mesh around src_objs."""
    bm = bmesh.new()
    for o in src_objs:
        if o.type != 'MESH':
            continue
        tmp = bmesh.new()
        tmp.from_mesh(o.data)
        tmp.transform(o.matrix_world)
        for v in tmp.verts:
            bm.verts.new(v.co)
        tmp.free()
    bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    col_obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(col_obj)
    col_obj.parent = parent
    if len(me.polygons) > target_faces:
        mod = col_obj.modifiers.new('Dec', 'DECIMATE')
        mod.ratio = max(0.08, target_faces / max(1, len(me.polygons)))
        bpy.ops.object.select_all(action='DESELECT')
        col_obj.select_set(True)
        bpy.context.view_layer.objects.active = col_obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    col_obj.display_type = 'WIRE'
    return col_obj


def stitch_side_by_side(img_paths, out_path: Path, target_h=768, pad=12):
    """Load 2+ PNG/JPG files via Blender and stitch them horizontally into out_path."""
    loaded = []
    for p in img_paths:
        im = bpy.data.images.load(str(p), check_existing=False)
        w, h = im.size
        arr = _img_to_np(im)
        bpy.data.images.remove(im)
        # Resize vertically to target_h using simple bilinear/nearest via numpy
        new_w = max(1, int(round(w * (target_h / h))))
        ys = np.linspace(0, h - 1, target_h)
        xs = np.linspace(0, w - 1, new_w)
        y0 = np.floor(ys).astype(int)
        x0 = np.floor(xs).astype(int)
        y1 = np.minimum(y0 + 1, h - 1)
        x1 = np.minimum(x0 + 1, w - 1)
        fy = (ys - y0)[:, None, None]
        fx = (xs - x0)[None, :, None]
        top = arr[y0][:, x0] * (1 - fx) + arr[y0][:, x1] * fx
        bot = arr[y1][:, x0] * (1 - fx) + arr[y1][:, x1] * fx
        res = top * (1 - fy) + bot * fy
        loaded.append(res)

    tot_w = sum(a.shape[1] for a in loaded) + pad * (len(loaded) - 1)
    canvas = np.ones((target_h, tot_w, 4), dtype=np.float32)
    canvas[:, :, :3] = 0.08  # dark neutral divider
    x = 0
    for a in loaded:
        w = a.shape[1]
        canvas[:, x:x + w, :] = a
        x += w + pad

    out_path.parent.mkdir(parents=True, exist_ok=True)
    im_out = bpy.data.images.new(out_path.stem, width=tot_w, height=target_h, alpha=False)
    im_out.colorspace_settings.name = 'sRGB'
    im_out.pixels.foreach_set(np.clip(canvas, 0.0, 1.0).astype(np.float32).ravel())
    im_out.filepath_raw = str(out_path)
    im_out.file_format = 'PNG'
    im_out.save()
    bpy.data.images.remove(im_out)


def render_quick_view(objs, out_path: Path, az_deg=-26, el_deg=18, dist_mult=1.55, lens=50, res=(1024, 768)):
    """Render a consistent daylight studio/Cycles view of specific objects (used for pre/post bake & LOD comparisons)."""
    scene = bpy.context.scene
    enable_cycles_gpu(scene, samples=64)
    scene.view_settings.view_transform = 'AgX'

    # Hide all other meshes temporarily
    prev_hide = {}
    target_set = set(objs)
    for o in scene.objects:
        if o.type == 'MESH':
            prev_hide[o] = (o.hide_render, o.hide_viewport)
            show = o in target_set
            o.hide_render = not show
            o.hide_viewport = not show

    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in target_set if o.type == 'MESH' for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    center = (mn + mx) * 0.5
    diag = max((mx - mn).length, 0.15)

    # Temp ground, sun, world, camera
    old_world = scene.world
    w = bpy.data.worlds.new('_TmpWorld')
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.62, 0.74, 0.90, 1.0)
    bg.inputs[1].default_value = 0.75
    scene.world = w

    sun_d = bpy.data.lights.new('_TmpSun', 'SUN')
    sun_d.energy = 5.0
    sun_d.angle = 0.02
    sun_d.color = (1.0, 0.95, 0.86)
    sun_o = bpy.data.objects.new('_TmpSun', sun_d)
    sun_o.rotation_euler = (math.radians(48), math.radians(8), math.radians(-38))
    scene.collection.objects.link(sun_o)

    bpy.ops.mesh.primitive_plane_add(size=100, location=(0, 0, min(mn.z, 0.0) - 0.0004))
    gnd = bpy.context.object
    gm = bpy.data.materials.new('_TmpGnd')
    gm.use_nodes = True
    gb = next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    gb.inputs['Base Color'].default_value = (0.22, 0.19, 0.14, 1.0)
    gb.inputs['Roughness'].default_value = 0.95
    gnd.data.materials.append(gm)

    cam_d = bpy.data.cameras.new('_TmpCam')
    cam_d.lens = lens
    cam_d.clip_start = 0.005
    cam_o = bpy.data.objects.new('_TmpCam', cam_d)
    scene.collection.objects.link(cam_o)
    old_cam = scene.camera
    scene.camera = cam_o

    a, e = math.radians(az_deg), math.radians(el_deg)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam_o.location = center + d * diag * dist_mult
    cam_o.location.z = max(cam_o.location.z, mn.z + 0.04)
    cam_o.rotation_euler = (center - cam_o.location).to_track_quat('-Z', 'Y').to_euler()

    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)

    # Restore
    scene.camera = old_cam
    scene.world = old_world
    bpy.data.objects.remove(cam_o, do_unlink=True)
    bpy.data.objects.remove(sun_o, do_unlink=True)
    bpy.data.objects.remove(gnd, do_unlink=True)
    bpy.data.worlds.remove(w)
    bpy.data.materials.remove(gm)
    for o, (hr, hv) in prev_hide.items():
        o.hide_render = hr
        o.hide_viewport = hv


def export_asset_bundle(
    asset_id: str,
    name_zh: str,
    root_obj,
    lod0_objs,
    lod1_objs,
    lod2_objs,
    detail_objs,
    col_obj,
    tex_paths: dict,
    tex_size: int,
    min_tier: str,
    origin_desc: str,
    note: str,
    reference: str,
    export_dir: Path,
    tex_dir: Path = None,
):
    """Export .blend, .fbx, .glb, textures, and model_info.json into export_dir. tex_dir: a folder beside it for maps that several pieces share."""
    export_dir.mkdir(parents=True, exist_ok=True)

    # Copy/ensure textures exist in export_dir too (so FBX/Unity find them side-by-side)
    import shutil
    exported_tex_names = []
    tex_res = {}
    tex_dir = Path(tex_dir or export_dir)
    tex_dir.mkdir(parents=True, exist_ok=True)
    for k, src_p in tex_paths.items():
        dst_p = tex_dir / src_p.name
        if src_p.resolve() != dst_p.resolve():
            shutil.copy2(src_p, dst_p)
        exported_tex_names.append(dst_p.name)
        tex_res[dst_p.name] = [tex_size, tex_size]

    # Point material images to export_dir copies and pack for .blend portability
    for img in bpy.data.images:
        if img.filepath:
            p = Path(bpy.path.abspath(img.filepath))
            cand = tex_dir / p.name
            if cand.exists():
                img.filepath = str(cand)

    # Compute bounds from LOD0 (+ detail LOD0)
    bpy.context.view_layer.update()
    all_lod0 = list(lod0_objs) + [o for o in detail_objs if '_LOD0' in o.name or ('_LOD1' not in o.name and '_LOD2' not in o.name)]
    pts = [o.matrix_world @ v.co for o in all_lod0 if o.type == 'MESH' for v in o.data.vertices]      # (a turned part's bound_box would reach too far)
    mn = [round(min(p[i] for p in pts), 4) for i in range(3)]
    mx = [round(max(p[i] for p in pts), 4) for i in range(3)]
    dims = [round(mx[i] - mn[i], 4) for i in range(3)]

    all_export_objs = [root_obj] + list(lod0_objs) + list(lod1_objs) + list(lod2_objs) + list(detail_objs)
    if col_obj is not None:
        all_export_objs.append(col_obj)

    # Ensure everything is visible for export and transforms are clean
    bpy.ops.object.select_all(action='DESELECT')
    for o in all_export_objs:
        o.hide_viewport = False
        o.hide_render = False
        o.select_set(True)
    bpy.context.view_layer.objects.active = root_obj

    blend_path = export_dir / f'{asset_id}.blend'
    fbx_path = export_dir / f'{asset_id}.fbx'
    glb_path = export_dir / f'{asset_id}.glb'

    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    if tex_dir != export_dir:                                                    # the shared maps by their relative path
        bpy.ops.file.make_paths_relative()
        bpy.ops.wm.save_mainfile()

    bpy.ops.export_scene.fbx(
        filepath=str(fbx_path),
        use_selection=True,
        axis_forward='-Z',
        axis_up='Y',
        apply_scale_options='FBX_SCALE_ALL',
        bake_space_transform=True,
        object_types={'EMPTY', 'MESH'},
        mesh_smooth_type='FACE',
        path_mode='COPY' if tex_dir == export_dir else 'RELATIVE',
        embed_textures=False,
    )

    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format='GLB',
        use_selection=True,
        export_apply=True,
        export_materials='EXPORT',
        export_yup=True,
        **({} if tex_dir == export_dir else dict(export_image_format='JPEG', export_image_quality=92)),      # shared maps: every .glb carries its own copy, so a small one
    )

    t0 = sum(tri_count(o) for o in lod0_objs) + sum(tri_count(o) for o in detail_objs if '_LOD0' in o.name or ('_LOD1' not in o.name and '_LOD2' not in o.name))
    t1 = sum(tri_count(o) for o in lod1_objs) + sum(tri_count(o) for o in detail_objs if '_LOD1' in o.name)
    t2 = sum(tri_count(o) for o in lod2_objs) + sum(tri_count(o) for o in detail_objs if '_LOD2' in o.name)
    detail_lod0_names = [o.name for o in detail_objs if '_LOD0' in o.name or ('_LOD1' not in o.name and '_LOD2' not in o.name)]

    mats = sorted({s.material.name for o in lod0_objs + detail_objs if o.type == 'MESH' for s in o.material_slots if s.material})

    info = {
        'asset': asset_id,
        'version': 'v001',
        'minTier': min_tier,
        'detailObjects': detail_lod0_names,
        'name_zh': name_zh,
        'note': note,
        'units': 'meters',
        'front': '-Y (Blender)',
        'up': '+Z (Blender); FBX exported Y-up, -Z forward, transforms baked',
        'origin': origin_desc,
        'dimensions_m': dims,
        'bounds_min_m': mn,
        'bounds_max_m': mx,
        'budget_per_lod': {
            'LOD0': {'triangles': t0, 'objects': len(lod0_objs) + len(detail_lod0_names), 'objects_without_detail': len(lod0_objs), 'materials': len(mats)},
            'LOD1': {'triangles': t1, 'objects': len(lod1_objs) + sum(1 for o in detail_objs if '_LOD1' in o.name), 'objects_without_detail': len(lod1_objs), 'materials': len(mats)},
            'LOD2': {'triangles': t2, 'objects': len(lod2_objs) + sum(1 for o in detail_objs if '_LOD2' in o.name), 'objects_without_detail': len(lod2_objs), 'materials': len(mats)},
        },
        'lod_totals': {'LOD0': t0, 'LOD1': t1, 'LOD2': t2},
        'lod_rule': 'LOD1 ~50%, LOD2 ~15% of LOD0',
        'materials': mats,
        'textures': sorted(exported_tex_names),
        **({} if tex_dir == export_dir else {'texture_folder': '../' + tex_dir.name}),
        'texture_size_px': tex_size,
        'texture_resolution_px': tex_res,
        'collision': col_obj is not None,
        'collision_object': col_obj.name if col_obj is not None else None,
        'unity': {
            'pipeline': 'URP Lit',
            'normal_maps': 'OpenGL +Y',
            'MetallicSmoothness': 'R metallic, G AO, A smoothness (1 - roughness)',
            'ORM': 'R AO, G roughness, B metallic',
            'lod_group': 'objects end in _LOD0/_LOD1/_LOD2 under one root',
        },
        'glb': glb_path.name,
        'fbx': fbx_path.name,
        'blend': blend_path.name,
        'reference': reference,
    }
    info_path = export_dir / 'model_info.json'
    info_path.write_text(json.dumps(info, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return info
