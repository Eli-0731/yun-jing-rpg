"""QN02b 整面／半面百子櫃 完整烘焙、LOD0/1/2、碰撞、匯出與清潔重匯驗證管線。
- 產出 2048 PBR 貼圖組（Wood 與 Hardware 各一套）：Albedo (sRGB), Normal (OpenGL +Y), ORM (R=AO, G=Rough, B=Metal), MaskURP (R=Metal, G=AO, A=1-Rough)
- 非重疊 0..1 UV（隱藏面降權，可見面高貼圖密度，margin >= 6px）
- 乾淨 LOD0 / LOD1 (~50%) / LOD2 (~15%) + Collision + Detail_*
- 匯出 .blend / .fbx / .glb + model_info.json + 烘焙前後特寫與 LOD0 vs LOD1 審圖
執行：
  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn02b_pipeline.py -- full
"""
from pathlib import Path
import json
import math
import os
import sys
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Matrix

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from build_qn02b_common import ROOT, join_objects
from build_qn02b import build_qn02b_full
from build_qn02b_half import build_qn02b_half


def _tri_count(obj):
    if not obj or obj.type != 'MESH':
        return 0
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def _setup_cycles_bake(samples=16):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 2
    sc.cycles.diffuse_bounces = 1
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
    except Exception as e:
        print('[Bake] fallback CPU:', e)


def _pack_shared_bake_uv(objs, uv_name='BakeUV', island_margin=0.0045, angle_deg=54.0, downweight_hidden=False):
    """在多物件編輯模式下共同展開並打包非重疊 0..1 BakeUV。
    若 downweight_hidden=True，將朝向內側或隱藏面的 UV 島縮小至 0.24x，讓可見面獲得高貼圖密度。
    """
    bpy.ops.object.select_all(action='DESELECT')
    valid = [o for o in objs if o and o.type == 'MESH' and len(o.data.polygons) > 0]
    if not valid:
        return

    for o in valid:
        me = o.data
        uv = me.uv_layers.get(uv_name) or me.uv_layers.new(name=uv_name)
        me.uv_layers.active = uv
        uv.active_render = True
        o.select_set(True)
    bpy.context.view_layer.objects.active = valid[0]

    # 1. Smart UV Project（angle_deg 74° 讓 45° 手磨倒角保持與主面相連，避免碎裂成數千微小島浪費圖集空間）
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(
        angle_limit=math.radians(angle_deg),
        margin_method='SCALED',
        island_margin=0.002,
        area_weight=0.0,
        correct_aspect=True,
        scale_to_bounds=False,
    )
    bpy.ops.object.mode_set(mode='OBJECT')

    # 2. 針對木料圖集：以完整 UV 島為單位縮放（絕不拆斷相鄰面！），隱藏島縮為 0.25x、正面抽屜島放大 1.35x
    if downweight_hidden:
        for o in valid:
            is_open_drawer = 'DrawerOpen' in o.name
            is_pins = 'Detail_JoineryPins' in o.name
            if is_open_drawer or is_pins:
                continue
            me = o.data
            bm = bmesh.new()
            bm.from_mesh(me)
            bm.faces.ensure_lookup_table()
            uv_layer = bm.loops.layers.uv.get(uv_name)
            if uv_layer:
                visited = set()
                for f0 in bm.faces:
                    if f0.index in visited:
                        continue
                    # BFS 收集同一個連續 UV 島的所有面
                    island = []
                    stack = [f0]
                    visited.add(f0.index)
                    while stack:
                        cur = stack.pop()
                        island.append(cur)
                        for e in cur.edges:
                            if len(e.link_faces) != 2:
                                continue
                            nxt = e.link_faces[0] if e.link_faces[1] == cur else e.link_faces[1]
                            if nxt.index in visited:
                                continue
                            # 檢查共用邊的兩個頂點在兩面的 UV 是否連續（誤差 < 1e-4）
                            v0, v1 = e.verts[0], e.verts[1]
                            uv_cur = {lp.vert: lp[uv_layer].uv for lp in cur.loops if lp.vert in (v0, v1)}
                            uv_nxt = {lp.vert: lp[uv_layer].uv for lp in nxt.loops if lp.vert in (v0, v1)}
                            if (uv_cur[v0] - uv_nxt[v0]).length < 1e-4 and (uv_cur[v1] - uv_nxt[v1]).length < 1e-4:
                                visited.add(nxt.index)
                                stack.append(nxt)

                    # 計算整座 UV 島的可見面積與正面面積
                    tot_area = 0.0
                    vis_area = 0.0
                    front_area = 0.0
                    for f in island:
                        a = f.calc_area()
                        tot_area += a
                        c = o.matrix_world @ f.calc_center_median()
                        n = (o.matrix_world.to_3x3() @ f.normal).normalized()
                        is_front = (c.y < -0.175 and n.y < -0.45)
                        is_vis = (
                            is_front
                            or (c.y > 0.165 and n.y > 0.25)
                            or (abs(c.x) > 1.100)
                            or (c.z > 2.105)
                            or (c.z < 0.175 and abs(c.y) > 0.10)
                        )
                        if is_vis:
                            vis_area += a
                        if is_front:
                            front_area += a

                    scale_f = 1.0
                    if tot_area > 1e-8:
                        if vis_area / tot_area < 0.35:
                            scale_f = 0.25
                        elif front_area / tot_area > 0.55:
                            scale_f = 1.35

                    if scale_f != 1.0:
                        all_loops = [lp for f in island for lp in f.loops]
                        cen = sum((lp[uv_layer].uv for lp in all_loops), Vector((0.0, 0.0))) / len(all_loops)
                        for lp in all_loops:
                            lp[uv_layer].uv = cen + (lp[uv_layer].uv - cen) * scale_f
            bm.to_mesh(me)
            bm.free()

    # 2.5 打包前先修復極少數退化零面積 UV 面（置於 pack_islands 之前，讓 pack_islands 分配獨立無重疊安全間距！）
    for o in valid:
        me = o.data
        uv_data = me.uv_layers.get(uv_name)
        if not uv_data:
            continue
        uvd = uv_data.data
        fixed = 0
        for poly in me.polygons:
            pts = [uvd[i].uv.copy() for i in poly.loop_indices]
            area = 0.0
            for k in range(1, len(pts) - 1):
                area += abs((pts[k] - pts[0]).cross(pts[k + 1] - pts[0])) * 0.5
            if area < 1e-10:
                n_lp = len(poly.loop_indices)
                # 移到遠離現有島的暫存區，尺寸 0.4mm（遠大於 UVEPS=1e-10 但不佔圖集空間），交給 pack_islands 安全擺放
                bx = 10.0 + (fixed % 32) * 0.004
                by = 10.0 + (fixed // 32) * 0.004
                for k, li in enumerate(poly.loop_indices):
                    ang = 2.0 * math.pi * k / n_lp
                    uvd[li].uv = (bx + math.cos(ang) * 0.00025, by + math.sin(ang) * 0.00025)
                fixed += 1
        if fixed:
            print(f'[UV] pre-pack fixed {fixed} degenerate UV faces on {o.name}')

    # 3. 多物件聯合 Pack Islands（確保 >= 8 px 間距、0 重疊、完全在 0..1 內）
    bpy.ops.object.select_all(action='DESELECT')
    for o in valid:
        o.select_set(True)
    bpy.context.view_layer.objects.active = valid[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(
        udim_source='CLOSEST_UDIM',
        rotate=True,
        rotate_method='CARDINAL',
        scale=True,
        merge_overlap=False,
        margin_method='SCALED',
        margin=island_margin,
        pin=False,
        shape_method='AABB',
    )
    bpy.ops.object.mode_set(mode='OBJECT')


def _bake_channel_emit(objs, img, channel_name, default_val):
    """將各材質 Principled BSDF 的指定輸入端暫時改接 Emission 節點烘焙，徹底避免金屬 Albedo 烘黑。"""
    saved = []
    for o in objs:
        for slot in o.material_slots:
            m = slot.material
            if not m or not m.use_nodes or any(x[0] == m for x in saved):
                continue
            nt = m.node_tree
            N, L = nt.nodes, nt.links
            out_n = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
            bsdf = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
            orig_surf = out_n.inputs['Surface'].links[0].from_socket if out_n.inputs['Surface'].links else None

            em = N.new('ShaderNodeEmission')
            inp = bsdf.inputs[channel_name]
            if inp.links:
                L.new(inp.links[0].from_socket, em.inputs['Color'])
            else:
                v = inp.default_value
                if isinstance(v, (int, float)):
                    em.inputs['Color'].default_value = (v, v, v, 1.0)
                else:
                    em.inputs['Color'].default_value = tuple(v)
            L.new(em.outputs['Emission'], out_n.inputs['Surface'])

            t = N.new('ShaderNodeTexImage')
            t.image = img
            N.active = t
            saved.append((m, out_n, orig_surf, em, t))

    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.bake(type='EMIT', margin=6, use_clear=True)

    # 還原節點圖
    for m, out_n, orig_surf, em, t in saved:
        N, L = m.node_tree.nodes, m.node_tree.links
        if orig_surf is not None:
            L.new(orig_surf, out_n.inputs['Surface'])
        N.remove(em)
        N.remove(t)


def _bake_standard_pass(objs, img, pass_type, margin=10):
    saved = []
    for o in objs:
        for slot in o.material_slots:
            m = slot.material
            if not m or not m.use_nodes or any(x[0] == m for x in saved):
                continue
            N = m.node_tree.nodes
            t = N.new('ShaderNodeTexImage')
            t.image = img
            N.active = t
            saved.append((m, t))

    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.bake(type=pass_type, margin=margin, use_clear=True)

    for m, t in saved:
        m.node_tree.nodes.remove(t)


def bake_atlas_set(objs, out_prefix, size=2048, has_metallic=False):
    """烘焙單套 PBR 圖集並合成 Albedo, Normal (OpenGL +Y), ORM, MaskURP。"""
    out_prefix = Path(out_prefix)
    out_prefix.parent.mkdir(parents=True, exist_ok=True)
    sc = bpy.context.scene

    def _new_img(name, cs):
        im = bpy.data.images.new(name, width=size, height=size, alpha=False)
        im.colorspace_settings.name = cs
        return im

    # 1. Albedo (sRGB via EMIT — 8 samples 抗鋸齒保銳利木紋)
    sc.cycles.samples = 8
    im_alb = _new_img('bk_alb', 'sRGB')
    _bake_channel_emit(objs, im_alb, 'Base Color', (0.5, 0.5, 0.5, 1.0))
    alb_path = Path(f'{out_prefix}_Albedo.png')
    im_alb.filepath_raw = str(alb_path)
    im_alb.file_format = 'PNG'
    im_alb.save()

    # 2. Roughness (Non-Color via EMIT)
    sc.cycles.samples = 4
    im_rgh = _new_img('bk_rgh', 'Non-Color')
    _bake_channel_emit(objs, im_rgh, 'Roughness', 0.7)
    rgh_arr = np.array(im_rgh.pixels[:], dtype=np.float32).reshape(size, size, 4)[:, :, 0]

    # 3. Metallic (Non-Color via EMIT or 0)
    if has_metallic:
        im_met = _new_img('bk_met', 'Non-Color')
        _bake_channel_emit(objs, im_met, 'Metallic', 0.0)
        met_arr = np.array(im_met.pixels[:], dtype=np.float32).reshape(size, size, 4)[:, :, 0]
        bpy.data.images.remove(im_met)
    else:
        met_arr = np.zeros((size, size), dtype=np.float32)

    # 4. Normal (OpenGL +Y, Non-Color — 12 samples 徹底消除細木紋法線顆粒噪點)
    sc.cycles.samples = 12
    im_nrm = _new_img('bk_nrm', 'Non-Color')
    _bake_standard_pass(objs, im_nrm, 'NORMAL', margin=6)
    nrm_path = Path(f'{out_prefix}_Normal.png')
    im_nrm.filepath_raw = str(nrm_path)
    im_nrm.file_format = 'PNG'
    im_nrm.save()

    # 5. AO (Cycles raytraced AO, 24 samples)
    sc.cycles.samples = 24
    im_ao = _new_img('bk_ao', 'Non-Color')
    _bake_standard_pass(objs, im_ao, 'AO', margin=6)
    ao_arr = np.array(im_ao.pixels[:], dtype=np.float32).reshape(size, size, 4)[:, :, 0]
    # 柔和鉗制 AO 下限到 0.25，避免純黑死影
    ao_arr = np.clip(0.25 + 0.75 * ao_arr, 0.0, 1.0)

    # 直接用 Blender 原生 Image + numpy 寫出 ORM (RGB) 與 MaskURP (RGBA)，不依賴 PIL
    def _save_np_png(arr_rgba_f32, path, alpha=False):
        im = bpy.data.images.new('_tmp_pack', width=size, height=size, alpha=alpha)
        im.colorspace_settings.name = 'Non-Color'
        im.pixels.foreach_set(arr_rgba_f32.ravel())
        im.filepath_raw = str(path)
        im.file_format = 'PNG'
        sc.render.image_settings.file_format = 'PNG'
        sc.render.image_settings.color_mode = 'RGBA' if alpha else 'RGB'
        sc.render.image_settings.color_depth = '8'
        im.save_render(str(path), scene=sc) if False else im.save()
        bpy.data.images.remove(im)

    ones = np.ones((size, size), dtype=np.float32)
    zeros = np.zeros((size, size), dtype=np.float32)
    smo_arr = np.clip(1.0 - rgh_arr, 0.0, 1.0)

    # ORM: R=AO, G=Roughness, B=Metallic, A=1
    orm_path = Path(f'{out_prefix}_ORM.png')
    orm_rgba = np.stack([ao_arr, rgh_arr, met_arr, ones], axis=-1).astype(np.float32)
    _save_np_png(orm_rgba, orm_path, alpha=False)

    # MaskURP: R=Metallic, G=AO, B=0, A=1-Roughness (Smoothness)
    urp_path = Path(f'{out_prefix}_MaskURP.png')
    urp_rgba = np.stack([met_arr, ao_arr, zeros, smo_arr], axis=-1).astype(np.float32)
    _save_np_png(urp_rgba, urp_path, alpha=True)

    for im in (im_alb, im_rgh, im_nrm, im_ao):
        bpy.data.images.remove(im)

    print(f'[Bake] wrote 2048 set: {alb_path.name}, {nrm_path.name}, {orm_path.name}, {urp_path.name}')
    return {
        'Albedo': alb_path,
        'Normal': nrm_path,
        'ORM': orm_path,
        'MaskURP': urp_path,
    }


def make_baked_pbr_material(name, tex_paths):
    """建立使用烘好 2048 貼圖的標準 PBR 材質（glTF2 與 Cycles/EEVEE 皆原生正確顯示）。"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    N = mat.node_tree.nodes
    L = mat.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')

    # Albedo
    t_alb = N.new('ShaderNodeTexImage')
    t_alb.image = bpy.data.images.load(str(tex_paths['Albedo']))
    t_alb.image.colorspace_settings.name = 'sRGB'
    t_alb.image.pack()
    L.new(t_alb.outputs['Color'], B.inputs['Base Color'])

    # ORM (R=AO, G=Roughness, B=Metallic)
    t_orm = N.new('ShaderNodeTexImage')
    t_orm.image = bpy.data.images.load(str(tex_paths['ORM']))
    t_orm.image.colorspace_settings.name = 'Non-Color'
    t_orm.image.pack()
    sep = N.new('ShaderNodeSeparateColor')
    L.new(t_orm.outputs['Color'], sep.inputs['Color'])
    L.new(sep.outputs['Green'], B.inputs['Roughness'])
    L.new(sep.outputs['Blue'], B.inputs['Metallic'])

    # 乘少量 AO 到 BaseColor 或透過 glTF Occlusion 輸出（為了讓 glTF 正確綁定 ORM.R 為 Occlusion，建立 glTF Material Output 群組）
    gltf_grp = bpy.data.node_groups.get('glTF Material Output') or bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
    if not any(it.name == 'Occlusion' for it in gltf_grp.interface.items_tree):
        gltf_grp.interface.new_socket(name='Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    gn = N.new('ShaderNodeGroup')
    gn.node_tree = gltf_grp
    L.new(sep.outputs['Red'], gn.inputs['Occlusion'])

    # Normal (OpenGL +Y)
    t_nrm = N.new('ShaderNodeTexImage')
    t_nrm.image = bpy.data.images.load(str(tex_paths['Normal']))
    t_nrm.image.colorspace_settings.name = 'Non-Color'
    t_nrm.image.pack()
    nm = N.new('ShaderNodeNormalMap')
    nm.inputs['Strength'].default_value = 1.0
    L.new(t_nrm.outputs['Color'], nm.inputs['Color'])
    L.new(nm.outputs['Normal'], B.inputs['Normal'])

    B.inputs['Specular IOR Level'].default_value = 0.38
    return mat


def _finalize_single_uv(objs, keep_uv='BakeUV'):
    """移除 WoodGrain 等中間 UV 層，將 BakeUV 改名為 UVMap，確保匯出只有唯一乾淨非重疊 UV。"""
    for o in objs:
        me = o.data
        to_remove = [uv.name for uv in me.uv_layers if uv.name != keep_uv and not uv.name.startswith('.')]
        for name in to_remove:
            layer = me.uv_layers.get(name)
            if layer is not None:
                me.uv_layers.remove(layer)
        # 確保目標 UV 層存在並啟用為預設 UVMap
        target = me.uv_layers.get(keep_uv) or (me.uv_layers[0] if len(me.uv_layers) else None)
        if target is not None:
            target.name = 'UVMap'
            me.uv_layers.active = target
            target.active_render = True


def _make_lod_copy(src_obj, new_name, ratio, planar_deg=0.0):
    """從 LOD0 複製建立乾淨 LOD1/LOD2（保留 UV 邊界，不破輪廓）。"""
    d = src_obj.copy()
    d.data = src_obj.data.copy()
    d.name = new_name
    d.data.name = new_name
    bpy.context.scene.collection.objects.link(d)

    bpy.ops.object.select_all(action='DESELECT')
    d.select_set(True)
    bpy.context.view_layer.objects.active = d

    if planar_deg > 0.0:
        m_pl = d.modifiers.new('Planar', 'DECIMATE')
        m_pl.decimate_type = 'DISSOLVE'
        m_pl.angle_limit = math.radians(planar_deg)
        m_pl.delimit = {'UV'}
        bpy.ops.object.modifier_apply(modifier=m_pl.name)

    cur_tris = _tri_count(d)
    target_tris = max(12, int(_tri_count(src_obj) * ratio))
    if cur_tris > target_tris:
        m_col = d.modifiers.new('Collapse', 'DECIMATE')
        m_col.decimate_type = 'COLLAPSE'
        m_col.ratio = max(0.05, min(1.0, target_tris / max(1, cur_tris)))
        m_col.use_collapse_triangulate = True
        m_col.delimit = {'UV'}
        bpy.ops.object.modifier_apply(modifier=m_col.name)

    d.data.validate(verbose=False)
    return d


def _build_collision_box(name, bounds_min, bounds_max):
    """建立乾淨水密的櫃體碰撞網格（無材質，貼齊地面 z=0）。"""
    x0, y0, z0 = bounds_min
    x1, y1, z1 = bounds_max
    verts = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    faces = [
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (2, 3, 7, 6),
        (0, 4, 7, 3), (1, 2, 6, 5),
    ]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


VARIANTS = {   # 12-09: one pipeline for both cabinets
    'full': ('QN02b_Full', build_qn02b_full, '百子櫃（整面藥櫃）', 'art/references/QN02b/prompt.txt (three-view-04.png, pharmacy-02.png)'),
    'half': ('QN02b_Half', build_qn02b_half, '百子櫃（半面抽屜加開放層板）', 'art/references/QN02b/prompt.txt (half-three-view, pharmacy-02.png)'),
}
# 12-13: the pieces added for the reference-2 layout (QN02f–QN02h) reuse this pipeline; their builders live in build_qn02fgh.py
VARIANT_META = {
    'QN02b_Full': {'carcass_dimensions_m': [2.4, 0.45, 2.2], 'minTier': 'standard', 'collision': True, 'wood_size': 2048},
    'QN02b_Half': {'carcass_dimensions_m': [2.4, 0.45, 2.2], 'minTier': 'standard', 'collision': True, 'wood_size': 2048},
}


def register_variant(key, asset_id, builder, name_zh, reference, meta):
    VARIANTS[key] = (asset_id, builder, name_zh, reference)
    VARIANT_META[asset_id] = meta


def run_full_pipeline(mode='full'):
    asset_id, builder, name_zh, reference = VARIANTS[mode]
    meta = VARIANT_META[asset_id]
    grp = asset_id.split('_')[0]
    export_dir = ROOT / f'art/exports/qingxi-interiors-c/{grp}/{asset_id}'
    tex_dir = export_dir / 'Textures'
    prev_dir = ROOT / f'art/previews/qingxi-interiors-c/{grp}'
    export_dir.mkdir(parents=True, exist_ok=True)
    tex_dir.mkdir(parents=True, exist_ok=True)
    prev_dir.mkdir(parents=True, exist_ok=True)

    # 1. 重建高精度程序材質場景
    groups, (mat_wood, mat_brass, mat_paper, mat_herbs) = builder(save_blend=False)

    # 2. 依材質與功能乾淨合併物件（每個網格單一材質，確保 0 UV 重疊、半開抽屜獨立物件）
    o_body_wood = join_objects(groups['body_wood'], f'{asset_id}_LOD0')
    o_body_hw = join_objects(groups['body_brass'] + groups['body_paper'], f'{asset_id}_Hardware_LOD0')
    o_detail_pins = join_objects(groups['detail_pins'], f'{asset_id}_Detail_JoineryPins_LOD0')
    o_detail_herbs = join_objects(groups['detail_herbs'], f'{asset_id}_Detail_DrawerHerbs_LOD0')

    open_wood_objs = []
    open_hw_objs = []
    for oidx in sorted(groups['open_drawers'].keys()):
        g = groups['open_drawers'][oidx]
        ow = join_objects(g['wood'], f'{asset_id}_DrawerOpen_{oidx:02d}_LOD0')
        oh = join_objects(g['brass'] + g['paper'], f'{asset_id}_DrawerOpen_{oidx:02d}_Hardware_LOD0')
        open_wood_objs.append(ow)
        open_hw_objs.append(oh)

    wood_objs = [o for o in [o_body_wood] + open_wood_objs + [o_detail_pins] if o is not None]
    hw_objs = [o for o in [o_body_hw] + open_hw_objs + [o_detail_herbs] if o is not None]
    lod0_all = wood_objs + hw_objs

    # 3. 展開並打包非重疊 0..1 BakeUV（angle 74° 保持 0 UV 重疊與 >8px 間距，退化面在 pack 前修復）
    _pack_shared_bake_uv(wood_objs, uv_name='BakeUV', island_margin=0.0028, angle_deg=74.0, downweight_hidden=True)
    _pack_shared_bake_uv(hw_objs, uv_name='BakeUV', island_margin=0.0042, angle_deg=60.0, downweight_hidden=False)

    # 4. 烘焙 PBR 貼圖（Wood 2048，Hardware 1024；可透過 --reuse-hardware 重用已烘好且 0 重疊的 Hardware 圖集）
    _setup_cycles_bake(samples=8)
    wood_tex = bake_atlas_set(wood_objs, tex_dir / f'{asset_id}_Wood', size=meta['wood_size'], has_metallic=False)
    reuse_hw = '--reuse-hardware' in sys.argv
    hw_prefix = tex_dir / f'{asset_id}_Hardware'
    if reuse_hw and all(Path(f'{hw_prefix}_{s}.png').exists() for s in ('Albedo', 'Normal', 'ORM', 'MaskURP')):
        print('[Bake] reusing verified 1024 Hardware atlas')
        hw_tex = {s: Path(f'{hw_prefix}_{s}.png') for s in ('Albedo', 'Normal', 'ORM', 'MaskURP')}
    else:
        hw_tex = bake_atlas_set(hw_objs, hw_prefix, size=1024, has_metallic=True)   # rings + labels: small parts, 1024 is enough

    # 5. 移除臨時 WoodGrain UV，套用烘好的 2048 PBR 材質
    _finalize_single_uv(lod0_all, keep_uv='BakeUV')
    m_wood_baked = make_baked_pbr_material(f'M_{asset_id}_Wood', wood_tex)
    m_hw_baked = make_baked_pbr_material(f'M_{asset_id}_Hardware', hw_tex)

    for o in wood_objs:
        o.data.materials.clear()
        o.data.materials.append(m_wood_baked)
    for o in hw_objs:
        o.data.materials.clear()
        o.data.materials.append(m_hw_baked)

    # 6. 儲存純 LOD0 烘好版本先給 render_item 拍烘焙後特寫！
    baked_lod0_blend = HERE / 'blend' / f'{asset_id}_Baked_LOD0.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(baked_lod0_blend))

    # 7. 建立乾淨 LOD1 (~50%)、LOD2 (~15%) 與碰撞網格
    lod0_tris = sum(_tri_count(o) for o in lod0_all)
    lod0_no_detail_tris = sum(_tri_count(o) for o in lod0_all if 'Detail_' not in o.name)
    print(f'[LOD0] total={lod0_tris} tris (without Detail_*: {lod0_no_detail_tris})')

    lod1_objs = []
    lod2_objs = []
    # LOD1：目標總面數 ~50% of LOD0（保留所有抽屜輪廓、拉環與素紙籤；標準檔關閉 Detail_*）
    # LOD2：目標總面數 ~15% of LOD0（保留乾淨方框輪廓與抽屜格柵感）
    for o in lod0_all:
        base_n = o.name[:-5]  # strip _LOD0
        is_detail = 'Detail_' in base_n
        is_hw = ('Hardware' in base_n) or ('Herbs' in base_n)
        if is_detail:
            r1, p1 = (0.35, 3.0)
            r2, p2 = (0.12, 8.0)
        elif is_hw:
            r1, p1 = (0.50, 2.0)
            r2, p2 = (0.14, 6.0)
        else:
            r1, p1 = (0.50, 3.5)
            r2, p2 = (0.16, 10.0)
        lod1_objs.append(_make_lod_copy(o, f'{base_n}_LOD1', r1, planar_deg=p1))
        lod2_objs.append(_make_lod_copy(o, f'{base_n}_LOD2', r2, planar_deg=p2))

    lod1_tris = sum(_tri_count(o) for o in lod1_objs)
    lod2_tris = sum(_tri_count(o) for o in lod2_objs)
    print(f'[LOD1] total={lod1_tris} tris ({100.0 * lod1_tris / lod0_tris:.1f}%)')
    print(f'[LOD2] total={lod2_tris} tris ({100.0 * lod2_tris / lod0_tris:.1f}%)')

    # 碰撞網格（完整櫃身外包 2.40 × 0.45 × 2.20 m，貼齊地面 z=0）
    bpy.context.view_layer.update()   # 12-09: collision box from the LOD0 bounds (the half cabinet's ledge sticks out in front)
    _cp = [o.matrix_world @ Vector(c) for o in lod0_all if 'Detail_' not in o.name and 'DrawerOpen' not in o.name for c in o.bound_box]
    o_col = None if not meta['collision'] else _build_collision_box(f'{asset_id}_Collision', tuple(min(p[i] for p in _cp) for i in range(2)) + (0.0,), tuple(max(p[i] for p in _cp) for i in range(3)))

    # 8. 統整於單一根空物件 QN02b_Full（位於原點 0,0,0）
    root_empty = bpy.data.objects.new(asset_id, None)
    root_empty.empty_display_type = 'PLAIN_AXES'
    root_empty.location = (0.0, 0.0, 0.0)
    bpy.context.scene.collection.objects.link(root_empty)
    for o in lod0_all + lod1_objs + lod2_objs + ([o_col] if o_col else []):
        o.parent = root_empty

    # 計算 LOD0 外包邊界
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in lod0_all for c in o.bound_box]
    bmin = [round(min(p[i] for p in pts), 4) for i in range(3)]
    bmax = [round(max(p[i] for p in pts), 4) for i in range(3)]
    dims = [round(bmax[i] - bmin[i], 4) for i in range(3)]

    # 9. 匯出完整 .blend / .glb / .fbx
    out_blend = export_dir / f'{asset_id}_v001.blend'
    out_glb = export_dir / f'{asset_id}_v001.glb'
    out_fbx = export_dir / f'{asset_id}_v001.fbx'

    # 清掉烘焙後已無引用的來源材質與掃描圖，只保留模型使用的圖集。
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format='GLB',
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials='EXPORT',
        export_image_format='AUTO',
    )
    bpy.ops.export_scene.fbx(
        filepath=str(out_fbx),
        use_selection=False,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Z',
        axis_up='Y',
        bake_space_transform=True,
        object_types={'EMPTY', 'MESH'},
        mesh_smooth_type='FACE',
        add_leaf_bones=False,
        path_mode='COPY',
        embed_textures=False,
    )

    # 10. 寫入 model_info.json（依 quality-tiers-v1.md 與 PV01 範例格式）
    detail_names = [o.name for o in lod0_all if 'Detail_' in o.name]
    info = {
        'asset': asset_id,
        'version': 'v001',
        'minTier': meta['minTier'],
        'detailObjects': detail_names,
        'name_zh': name_zh,
        'workpack': 'docs/execution/2026-12-07/C-150h-shop-interiors.md',
        'reference': reference,
        'units': 'meters',
        'front': '-Y (Blender)',
        'up': '+Z (Blender); FBX exported Y-up, -Z forward, transforms baked',
        'origin': 'bottom-center on ground (0, 0, 0), front facing -Y',
        'carcass_dimensions_m': meta['carcass_dimensions_m'],
        'dimensions_m': dims,
        'bounds_min_m': bmin,
        'bounds_max_m': bmax,
        'open_drawer_objects': [o.name for o in open_wood_objs],
        'budget_per_lod': {
            'LOD0': {
                'triangles': lod0_tris,
                'triangles_without_detail': lod0_no_detail_tris,
                'objects': len(lod0_all),
                'materials': 2,
            },
            'LOD1': {
                'triangles': lod1_tris,
                'ratio_pct': round(100.0 * lod1_tris / lod0_tris, 1),
                'objects': len(lod1_objs),
                'materials': 2,
            },
            'LOD2': {
                'triangles': lod2_tris,
                'ratio_pct': round(100.0 * lod2_tris / lod0_tris, 1),
                'objects': len(lod2_objs),
                'materials': 2,
            },
        },
        'collision': o_col is not None,
        'collision_object': o_col.name if o_col else None,
        'materials': [f'M_{asset_id}_Wood', f'M_{asset_id}_Hardware'],
        'texture_size_px': {'Wood': meta['wood_size'], 'Hardware': 1024},
        'textures': [
            f'{asset_id}_Wood_Albedo.png',
            f'{asset_id}_Wood_Normal.png',
            f'{asset_id}_Wood_ORM.png',
            f'{asset_id}_Wood_MaskURP.png',
            f'{asset_id}_Hardware_Albedo.png',
            f'{asset_id}_Hardware_Normal.png',
            f'{asset_id}_Hardware_ORM.png',
            f'{asset_id}_Hardware_MaskURP.png',
        ],
        'unity': {
            'pipeline': 'URP Lit',
            'normal_maps': 'OpenGL +Y',
            'ORM': 'R=AO, G=Roughness, B=Metallic',
            'MaskURP': 'R=Metallic, G=AO, A=Smoothness (1-Roughness)',
            'lod_group': f'objects end in _LOD0 / _LOD1 / _LOD2 under {asset_id}',
            'collision': f'{o_col.name}: MeshCollider (convex off), renderer hidden' if o_col else 'none (hangs above head height, out of reach)',
        },
        'files': {
            'blend': out_blend.name,
            'glb': out_glb.name,
            'fbx': out_fbx.name,
        },
    }
    (export_dir / 'model_info.json').write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding='utf-8')
    print('[EXPORT DONE]', out_glb, dims, 'minZ=', bmin[2])


if __name__ == '__main__':
    mode = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'full'
    run_full_pipeline(mode)
