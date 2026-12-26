"""QN02c 藥鋪櫃檯：每件一張 PBR 圖集（直段 2048、轉角段 1024）烘焙、LOD0/1/2、碰撞體、model_info.json 與 .blend/.fbx/.glb 匯出。

用法（須先由 build_qn02c.py 產生 blend/QN02c_Counter.blend）：
  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn02c_export.py
"""
from pathlib import Path
import math
import json
import shutil
import bpy
import os as _qos, sys as _qsys
_qsys.path.insert(0, _qos.path.dirname(_qos.path.abspath(__file__)))
import qn_gpu   # 12-15：Cycles 用顯示卡
import bmesh
import numpy as np
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[3]
SOURCE = Path(__file__).resolve().parent
BLEND_SRC = SOURCE / 'blend/QN02c_Counter.blend'
TEX_OUT = ROOT.parent / 'tooling/bake-cache/qingxi-interiors-c/QN02c'   # bake intermediates, outside the repo
EXP_ROOT = ROOT / 'art/exports/qingxi-interiors-c/QN02c'
PREV_OUT = ROOT / 'art/previews/qingxi-interiors-c/QN02c'

TEX_OUT.mkdir(parents=True, exist_ok=True)
EXP_ROOT.mkdir(parents=True, exist_ok=True)
PREV_OUT.mkdir(parents=True, exist_ok=True)


def set_cpu_cycles(samples=16):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    qn_gpu.use_gpu(sc)
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.view_settings.view_transform = 'AgX'


def eval_join_children(root_name, new_name, keep_local=False, name_filter=None):
    """將指定 Empty 父物件下所有（或符合 name_filter 的）子網格（含套用 modifier）合併為單一乾淨網格。
    keep_local=True 時，保持在父物件自身座標系（用於轉角段獨立置中匯出）。"""
    root = bpy.data.objects[root_name]
    inv_root = root.matrix_world.inverted() if keep_local else Matrix.Identity(4)
    dg = bpy.context.evaluated_depsgraph_get()

    meshes_to_join = []
    for child in list(root.children):
        if child.type != 'MESH':
            continue
        if name_filter is not None and not name_filter(child.name):
            continue
        ev = child.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
        xform = inv_root @ child.matrix_world
        me.transform(xform)
        o_tmp = bpy.data.objects.new(f'_tmp_{child.name}', me)
        bpy.context.scene.collection.objects.link(o_tmp)
        meshes_to_join.append(o_tmp)

    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes_to_join:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes_to_join[0]
    if len(meshes_to_join) > 1:
        bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = new_name
    joined.data.name = new_name
    # 確保 scale = (1, 1, 1)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return joined


def eval_single_group(root_name, name_prefixes, new_name):
    """將指定前綴的子物件群組（例如秤座+秤銅件、研缽+研杵）合併為單一 Detail_* 物件。"""
    root = bpy.data.objects[root_name]
    dg = bpy.context.evaluated_depsgraph_get()
    objs = []
    for child in list(root.children):
        if child.type != 'MESH':
            continue
        if any(child.name.startswith(p) for p in name_prefixes):
            ev = child.evaluated_get(dg)
            me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
            me.transform(child.matrix_world)
            o_tmp = bpy.data.objects.new(f'_tmp_{child.name}', me)
            bpy.context.scene.collection.objects.link(o_tmp)
            objs.append(o_tmp)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = new_name
    joined.data.name = new_name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return joined


def box_project_uv_by_components(objs, margin=0.004):
    """按連通木件 × 六向主法線（±X/±Y/±Z）做無拉伸正交投影，所有物件的島一起打包進同一張 0..1 圖集。
    圓鼻檯面頂面與滾邊整合為單一大島，其餘每塊木料最多 6 個規整矩形島嶼；島之間留 margin（圖集邊長的比例）。
    12-08：打包改用下面的 _shelf_pack（Python 直接排），不再呼叫 bpy.ops.uv.pack_islands——
    那個運算子在 -b 背景模式沒有生效，UV 停在 0..64 公尺，烘出來大半是黑的。"""
    islands = []      # (bm, uv_layer, faces, ua, va, u_min, v_min, u_span, v_span)
    bms = []
    for o in objs:
        me = o.data
        if 'GrainUV' not in me.uv_layers and me.uv_layers:
            me.uv_layers[0].name = 'GrainUV'
        if 'BakeUV' not in me.uv_layers:
            me.uv_layers.new(name='BakeUV')
        me.uv_layers.active = me.uv_layers['BakeUV']
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        uv_layer = bm.loops.layers.uv['BakeUV']
        bms.append((o, bm))
        is_top = ('Top' in o.name)
        visited = set(); buckets = {}; comp_id = 0
        for f0 in bm.faces:
            if f0 in visited:
                continue
            stack = [f0]; visited.add(f0); comp_faces = []
            while stack:
                f = stack.pop(); comp_faces.append(f)
                for e in f.edges:
                    for nf in e.link_faces:
                        if nf not in visited:
                            visited.add(nf); stack.append(nf)
            for f in comp_faces:
                n = f.normal
                if is_top and n.z > 0.22:
                    bk = '+Z'
                elif is_top and n.z < -0.50:
                    bk = '-Z'
                else:
                    ax = max(range(3), key=lambda k: abs(n[k]))
                    bk = f"{'+' if n[ax] >= 0 else '-'}{'XYZ'[ax]}"
                buckets.setdefault((comp_id, bk), []).append(f)
            comp_id += 1
        for (_, bk), flist in buckets.items():
            ua, va = {'Z': (0, 1), 'Y': (0, 2), 'X': (1, 2)}[bk[1]]
            fset = set(flist); sub_vis = set()
            for f0 in flist:
                if f0 in sub_vis:
                    continue
                sub = []; st = [f0]; sub_vis.add(f0)
                while st:
                    f = st.pop(); sub.append(f)
                    for e in f.edges:
                        for nf in e.link_faces:
                            if nf in fset and nf not in sub_vis:
                                sub_vis.add(nf); st.append(nf)
                us = [v.co[ua] for f in sub for v in f.verts]; vs = [v.co[va] for f in sub for v in f.verts]
                islands.append((bm, uv_layer, sub, ua, va, min(us), min(vs), max(us) - min(us), max(vs) - min(vs)))
    _shelf_pack(islands, margin)
    for o, bm in bms:
        bm.to_mesh(o.data); bm.free()
        o.data.uv_layers.active = o.data.uv_layers['BakeUV']


def _shelf_pack(islands, margin):
    """把島（公尺單位的矩形）排成一層層的架子、等比縮進 0..1；所有島同一個縮放，貼圖密度一致。
    直立的長條島轉 90° 橫放（烘焙貼圖與木紋方向無關），再依高度由高到低排；島之間與四邊留 margin。"""
    rects = []
    for i, isl in enumerate(islands):
        w, h = max(isl[7], 1e-5), max(isl[8], 1e-5)
        rot = h > w
        rects.append((i, h if rot else w, w if rot else h, rot))
    total = sum(r[1] * r[2] for r in rects)
    widest = max(r[1] for r in rects)
    side = max(math.sqrt(total) * 1.02, widest * 1.02)
    for _ in range(80):                      # 找最小的正方形邊長，讓架子排得下
        pad = margin * side
        x = y = row_h = 0.0; place = {}
        for r in sorted(rects, key=lambda r: (-r[2], -r[1])):
            w, h = r[1] + pad, r[2] + pad
            if x + w + pad > side and x > 0:
                y += row_h; x = 0.0; row_h = 0.0
            place[r[0]] = (x + pad, y + pad); x += w; row_h = max(row_h, h)
        if y + row_h + pad <= side:
            break
        side *= 1.02
    scale = 1.0 / side
    rot_of = {r[0]: r[3] for r in rects}
    for i, isl in enumerate(islands):
        bm, uv_layer, sub, ua, va, u0, v0, _, h0 = isl
        px, py = place[i]
        for f in sub:
            for lp in f.loops:
                co = lp.vert.co
                u, v = co[ua] - u0, co[va] - v0
                if rot_of[i]:
                    u, v = v, u
                lp[uv_layer].uv = ((px + u) * scale, (py + v) * scale)
    print(f'[UV] packed {len(islands)} islands, fill {total / (side * side):.0%}', flush=True)


def create_bake_uv(objs, margin=0.0055, angle_deg=66):
    """對曲面小物（銅秤/石研缽/草紙）使用 smart_project + pack_islands 展開非重疊 0..1 BakeUV。"""
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        if 'GrainUV' not in o.data.uv_layers and o.data.uv_layers:
            o.data.uv_layers[0].name = 'GrainUV'
        if 'BakeUV' not in o.data.uv_layers:
            o.data.uv_layers.new(name='BakeUV')
        o.data.uv_layers.active = o.data.uv_layers['BakeUV']
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(
        angle_limit=math.radians(angle_deg),
        island_margin=margin,
        area_weight=0.0,
        correct_aspect=True,
        scale_to_bounds=False,
    )
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=margin)
    bpy.ops.object.mode_set(mode='OBJECT')


def _bake_channel_image(objs, img_name, size, cs, bake_type, samples=16, margin=12, emit_source=None, groups=None):
    """通用烘焙通道；若指定 groups=[group_a, group_b]，各組依序烘焙到同一張圖並互不遮擋（避免 Detail_* 陰影烘死在櫃檯檯面上）。"""
    sc = bpy.context.scene
    sc.cycles.samples = samples
    sc.render.bake.margin = min(margin, 4)   # 12-08: islands sit 5 px apart, a wider bleed would run into the next island
    sc.render.bake.margin_type = 'EXTEND'

    im = bpy.data.images.new(img_name, width=size, height=size, alpha=False, float_buffer=False)
    im.colorspace_settings.name = cs

    # 收集所有不重複材質
    mats = []
    for o in objs:
        for slot in o.material_slots:
            if slot.material and slot.material not in mats:
                mats.append(slot.material)

    saved_state = []
    tex_nodes = []
    for m in mats:
        N = m.node_tree.nodes
        L = m.node_tree.links
        out_node = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
        bsdf = next(n for n in N if n.type == 'BSDF_PRINCIPLED')

        t = N.new('ShaderNodeTexImage')
        t.image = im
        N.active = t
        tex_nodes.append((m, t))

        if emit_source is not None:
            orig_surf = out_node.inputs['Surface'].links[0].from_socket if out_node.inputs['Surface'].links else None
            em = N.new('ShaderNodeEmission')
            inp = bsdf.inputs[emit_source]
            if inp.links:
                L.new(inp.links[0].from_socket, em.inputs['Color'])
            else:
                val = inp.default_value
                if isinstance(val, (int, float)):
                    em.inputs['Color'].default_value = (val, val, val, 1.0)
                else:
                    em.inputs['Color'].default_value = tuple(val)
            L.new(em.outputs['Emission'], out_node.inputs['Surface'])
            saved_state.append((m, out_node, orig_surf, em))

    bake_groups = groups if groups is not None else [objs]
    for g_idx, g_objs in enumerate(bake_groups):
        sc.render.bake.use_clear = (g_idx == 0)
        bpy.ops.object.select_all(action='DESELECT')
        for o in g_objs:
            o.data.uv_layers.active = o.data.uv_layers['BakeUV']
            o.select_set(True)
        bpy.context.view_layer.objects.active = g_objs[0]

        hidden = []
        g_set = set(g_objs)
        for o in bpy.context.scene.objects:
            if o.type == 'MESH' and o not in g_set and not o.hide_render:
                o.hide_render = True
                hidden.append(o)

        bpy.ops.object.bake(type=bake_type)

        for o in hidden:
            o.hide_render = False

    for m, out_node, orig_surf, em in saved_state:
        N, L = m.node_tree.nodes, m.node_tree.links
        if orig_surf is not None:
            L.new(orig_surf, out_node.inputs['Surface'])
        N.remove(em)
    for m, t in tex_nodes:
        m.node_tree.nodes.remove(t)
    return im


def save_image(im, path):
    im.filepath_raw = str(path)
    im.file_format = 'PNG'
    im.save()


def pack_orm_and_maskurp(ao_im, rgh_im, met_im, size, orm_path, urp_path):
    """合成 ORM (R=AO, G=Roughness, B=Metallic) 與 MaskURP (R=Metallic, G=AO, B=0, A=1-Roughness)。"""
    n = size * size
    ao = np.array(ao_im.pixels[:], dtype=np.float32).reshape(n, 4)[:, 0]
    rgh = np.array(rgh_im.pixels[:], dtype=np.float32).reshape(n, 4)[:, 0]
    met = np.array(met_im.pixels[:], dtype=np.float32).reshape(n, 4)[:, 0]

    orm = np.ones((n, 4), dtype=np.float32)
    orm[:, 0] = np.clip(ao, 0.0, 1.0)
    orm[:, 1] = np.clip(rgh, 0.0, 1.0)
    orm[:, 2] = np.clip(met, 0.0, 1.0)
    im_orm = bpy.data.images.new('_tmp_ORM', width=size, height=size, alpha=False)
    im_orm.colorspace_settings.name = 'Non-Color'
    im_orm.pixels.foreach_set(orm.ravel())
    save_image(im_orm, orm_path)
    bpy.data.images.remove(im_orm)

    urp = np.zeros((n, 4), dtype=np.float32)
    urp[:, 0] = np.clip(met, 0.0, 1.0)
    urp[:, 1] = np.clip(ao, 0.0, 1.0)
    urp[:, 2] = 0.0
    urp[:, 3] = np.clip(1.0 - rgh, 0.0, 1.0)
    im_urp = bpy.data.images.new('_tmp_URP', width=size, height=size, alpha=True)
    im_urp.colorspace_settings.name = 'Non-Color'
    im_urp.pixels.foreach_set(urp.ravel())
    save_image(im_urp, urp_path)
    bpy.data.images.remove(im_urp)


def bake_pbr_atlas(objs, prefix, size, groups=None):
    """烘焙整套 PBR 貼圖（Albedo, Normal, ORM, MaskURP）至 TEX_OUT。"""
    print(f'=== BAKING {prefix} ({size}x{size}) ===', flush=True)
    im_alb = _bake_channel_image(objs, f'{prefix}_Alb', size, 'sRGB', 'EMIT', samples=8, margin=6, emit_source='Base Color', groups=groups)
    save_image(im_alb, TEX_OUT / f'{prefix}_Albedo.png')

    im_nrm = _bake_channel_image(objs, f'{prefix}_Nrm', size, 'Non-Color', 'NORMAL', samples=8, margin=6, groups=groups)
    save_image(im_nrm, TEX_OUT / f'{prefix}_Normal.png')

    im_rgh = _bake_channel_image(objs, f'{prefix}_Rgh', size, 'Non-Color', 'ROUGHNESS', samples=8, margin=6, groups=groups)
    im_met = _bake_channel_image(objs, f'{prefix}_Met', size, 'Non-Color', 'EMIT', samples=4, margin=6, emit_source='Metallic', groups=groups)
    im_ao = _bake_channel_image(objs, f'{prefix}_AO', size, 'Non-Color', 'AO', samples=32, margin=6, groups=groups)

    pack_orm_and_maskurp(im_ao, im_rgh, im_met, size,
                         TEX_OUT / f'{prefix}_ORM.png',
                         TEX_OUT / f'{prefix}_MaskURP.png')

    for im in (im_alb, im_nrm, im_rgh, im_met, im_ao):
        bpy.data.images.remove(im)
    print(f'=== BAKED {prefix} OK ===', flush=True)


def make_baked_pbr_material(mat_name, tex_dir, prefix):
    """建立使用烘焙貼圖的標準 PBR / glTF / Unity URP 相容材質。"""
    m = bpy.data.materials.new(mat_name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')

    t_alb = N.new('ShaderNodeTexImage')
    t_alb.image = bpy.data.images.load(str(tex_dir / f'{prefix}_Albedo.png'), check_existing=True)
    t_alb.image.colorspace_settings.name = 'sRGB'
    L.new(t_alb.outputs['Color'], B.inputs['Base Color'])

    t_orm = N.new('ShaderNodeTexImage')
    t_orm.image = bpy.data.images.load(str(tex_dir / f'{prefix}_ORM.png'), check_existing=True)
    t_orm.image.colorspace_settings.name = 'Non-Color'
    sep = N.new('ShaderNodeSeparateColor')
    L.new(t_orm.outputs['Color'], sep.inputs['Color'])
    L.new(sep.outputs['Green'], B.inputs['Roughness'])
    L.new(sep.outputs['Blue'], B.inputs['Metallic'])

    # glTF Material Output 群組掛上 R 通道 AO（glTF 2.0 ORM 標準打包）
    grp_name = 'glTF Material Output'
    if grp_name not in bpy.data.node_groups:
        ng = bpy.data.node_groups.new(grp_name, 'ShaderNodeTree')
        ng.interface.new_socket(name='Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    gnode = N.new('ShaderNodeGroup')
    gnode.node_tree = bpy.data.node_groups[grp_name]
    L.new(sep.outputs['Red'], gnode.inputs['Occlusion'])

    t_nrm = N.new('ShaderNodeTexImage')
    t_nrm.image = bpy.data.images.load(str(tex_dir / f'{prefix}_Normal.png'), check_existing=True)
    t_nrm.image.colorspace_settings.name = 'Non-Color'
    nm = N.new('ShaderNodeNormalMap')
    L.new(t_nrm.outputs['Color'], nm.inputs['Color'])
    L.new(nm.outputs['Normal'], B.inputs['Normal'])
    return m


def finalize_baked_uv_and_mat(obj, mat):
    """刪除 GrainUV、將 BakeUV 改名為 UVMap 並指定烘焙材質。"""
    uvs = obj.data.uv_layers
    for u in list(uvs):
        if u.name != 'BakeUV':
            uvs.remove(u)
    uvs[0].name = 'UVMap'
    uvs.active = uvs[0]
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def tri_count(o):
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)


def make_lod_copy(src_obj, new_name, ratio):
    """建立 LOD 副本（使用 Collapse 減面並套用，保持乾淨輪廓與 UV）。"""
    o = src_obj.copy()
    o.data = src_obj.data.copy()
    o.name = new_name
    o.data.name = new_name
    bpy.context.scene.collection.objects.link(o)
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    dec = o.modifiers.new('Decimate', 'DECIMATE')
    dec.decimate_type = 'COLLAPSE'
    dec.ratio = ratio
    dec.use_collapse_triangulate = False
    bpy.ops.object.modifier_apply(modifier='Decimate')
    o.data.validate(clean_customdata=False)
    return o


def make_box_collider(name, boxes):
    """建立由一個或多個精確長方體組成的低面數碰撞體。boxes = [(center, size), ...]"""
    bm = bmesh.new()
    for c, s in boxes:
        ret = bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=s, verts=ret['verts'])
        bmesh.ops.translate(bm, vec=c, verts=ret['verts'])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def copy_textures(prefixes, dst_tex_dir):
    dst_tex_dir.mkdir(parents=True, exist_ok=True)
    files = []
    for p in prefixes:
        for suf in ('Albedo', 'Normal', 'ORM', 'MaskURP'):
            src = TEX_OUT / f'{p}_{suf}.png'
            dst = dst_tex_dir / src.name
            shutil.copy2(src, dst)
            files.append(src.name)
    return files


def export_package(pkg_name, lod_groups, collider_boxes, tex_prefixes, tex_sizes, detail_names, note_zh):
    """建立獨立乾淨的匯出場景，輸出 .blend / .fbx / .glb / Textures / model_info.json。
    lod_groups = [(lod0_mesh_copy_obj, base_name, is_detail), ...]"""
    pkg_dir = EXP_ROOT / pkg_name
    tex_dir = pkg_dir / 'Textures'
    pkg_dir.mkdir(parents=True, exist_ok=True)
    tex_files = copy_textures(tex_prefixes, tex_dir)

    # 先將所有 LOD0 網格暫存至獨立 blend 再載入乾淨場景，或直接操作當前物件集合
    # 我們在外部呼叫前已把所有對象放入當前乾淨場景
    sc = bpy.context.scene
    bpy.ops.object.select_all(action='DESELECT')

    # 建立 LOD1 / LOD2 與碰撞體
    lod_stats = {'LOD0': 0, 'LOD1': 0, 'LOD2': 0}
    per_part_lods = {}
    all_export_objs = []

    for o0, base_name in lod_groups:
        t0 = tri_count(o0)
        o1 = make_lod_copy(o0, f'{base_name}_LOD1', 0.50)
        o2 = make_lod_copy(o0, f'{base_name}_LOD2', 0.15)
        t1, t2 = tri_count(o1), tri_count(o2)
        lod_stats['LOD0'] += t0
        lod_stats['LOD1'] += t1
        lod_stats['LOD2'] += t2
        per_part_lods[base_name] = {'LOD0': t0, 'LOD1': t1, 'LOD2': t2}
        all_export_objs.extend([o0, o1, o2])

    col_obj = make_box_collider(f'{pkg_name}_Collision', collider_boxes)
    all_export_objs.append(col_obj)

    # 計算精確包絡（只看 LOD0）
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o, _ in lod_groups for c in o.bound_box]
    bmin = [round(min(p[i] for p in pts), 4) for i in range(3)]
    bmax = [round(max(p[i] for p in pts), 4) for i in range(3)]
    dims = [round(bmax[i] - bmin[i], 4) for i in range(3)]

    # 貼圖路徑指向套件本地 Textures/（確保相對於 .blend 與 .fbx/.glb 獨立自包含）
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image:
                local_img = tex_dir / Path(n.image.filepath_raw or n.image.name).name
                if local_img.exists():
                    n.image.filepath = str(local_img)
                    n.image.reload()

    # 1. 儲存 .blend
    blend_path = pkg_dir / f'{pkg_name}.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    # 2. 匯出 .glb（含內嵌烘焙貼圖）
    glb_path = pkg_dir / f'{pkg_name}.glb'
    bpy.ops.object.select_all(action='DESELECT')
    for o in all_export_objs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format='GLB',
        use_selection=True,
        export_apply=True,
        export_normals=True,
        export_tangents=False,
        export_materials='EXPORT',
        export_image_format='AUTO',
    )

    # 3. 匯出 .fbx（Unity Y-up, -Z forward, bake space transform）
    fbx_path = pkg_dir / f'{pkg_name}.fbx'
    bpy.ops.export_scene.fbx(
        filepath=str(fbx_path),
        use_selection=True,
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Z',
        axis_up='Y',
        bake_space_transform=True,
        mesh_smooth_type='FACE',
        path_mode='RELATIVE',
        embed_textures=False,
    )

    # 4. 寫出 model_info.json（對齊 quality-tiers-v1.md 與 labeling-v1.md；含 Textures/ 相對路徑）
    mats_used = sorted({m.name for o, _ in lod_groups for m in o.data.materials if m})
    tex_rel = sorted(f'Textures/{f}' for f in tex_files)
    info = {
        'asset': pkg_name,
        'version': 'v001',
        'minTier': 'standard',
        'detailObjects': detail_names,
        'name_zh': note_zh,
        'units': 'meters',
        'front': '-Y (Blender)',
        'up': '+Z (Blender); FBX exported Y-up, -Z forward, transforms baked',
        'origin': 'bottom-center z=0 facing -Y',
        'dimensions_m': dims,
        'bounds_min_m': bmin,
        'bounds_max_m': bmax,
        'budget_per_lod': {
            'LOD0': {'triangles': lod_stats['LOD0'], 'objects': len(lod_groups), 'materials': len(mats_used)},
            'LOD1': {'triangles': lod_stats['LOD1'], 'objects': len(lod_groups), 'materials': len(mats_used)},
            'LOD2': {'triangles': lod_stats['LOD2'], 'objects': len(lod_groups), 'materials': len(mats_used)},
        },
        'lods': per_part_lods,
        'lod_totals': lod_stats,
        'materials': mats_used,
        'textures': tex_rel,
        'texture_resolution_px': {
            f'Textures/{p}_{suf}.png': [tex_sizes[p], tex_sizes[p]]
            for p in tex_prefixes for suf in ('Albedo', 'Normal', 'ORM', 'MaskURP')
        },
        'collision': True,
        'collision_object': f'{pkg_name}_Collision',
        'files': {
            'blend': f'{pkg_name}.blend',
            'fbx': f'{pkg_name}.fbx',
            'glb': f'{pkg_name}.glb',
        },
        'reference': 'art/references/QN02c/prompt.txt (three-view-04.png, pharmacy-01.png)',
        'textures_note': 'Baked PBR: Albedo (sRGB), Normal (OpenGL +Y), ORM (R=AO, G=Roughness, B=Metallic), MaskURP (R=Metallic, G=AO, A=1-Roughness)',
    }
    (pkg_dir / 'model_info.json').write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'EXPORTED {pkg_name}: dims={dims}, LODs={lod_stats}', flush=True)
    return info


# ============================================================
# 主流程：載入源檔 -> 合併 -> 展開 BakeUV -> 烘焙 -> 匯出 3 套件
# ============================================================
bpy.ops.wm.open_mainfile(filepath=str(BLEND_SRC))
set_cpu_cycles(samples=16)

# 1. 合併 LOD0 主體：直段拆為「圓鼻檯面」「客側主框板」「內側層板背架」三個物件（共用一張 2048 圖集）
#    確保特寫木紋、木孔與細裂紋在烘後與烘前同樣銳利！
def _is_top_part(nm):
    return nm.startswith('圓鼻檯面')


def _is_interior_part(nm):
    return any(nm.startswith(p) for p in ('內側層板', '層板托條', '內部分格', '後上橫枋', '後中立柱'))


o_straight_top = eval_join_children('QN02c_Straight', 'QN02c_Counter_Straight_Top_LOD0',
                                    keep_local=False, name_filter=_is_top_part)
o_straight_front = eval_join_children('QN02c_Straight', 'QN02c_Counter_Straight_Front_LOD0',
                                      keep_local=False, name_filter=lambda n: (not _is_top_part(n)) and (not _is_interior_part(n)))
o_straight_int = eval_join_children('QN02c_Straight', 'QN02c_Counter_Straight_Interior_LOD0',
                                    keep_local=False, name_filter=_is_interior_part)
o_return_local = eval_join_children('QN02c_Return', 'QN02c_Counter_Return_LOD0', keep_local=True)
o_scale = eval_single_group('QN02c_Worktop_Props', ('Detail_Scale_',), 'Detail_BrassScale_LOD0')
o_mortar = eval_single_group('QN02c_Worktop_Props', ('Detail_Mortar', 'Detail_Pestle'), 'Detail_MortarPestle_LOD0')
o_paper = eval_single_group('QN02c_Worktop_Props', ('Detail_WrappingPaper',), 'Detail_WrappingPaper_LOD0')

# 清除原本未合併的源零件（只保留 7 個合併好的 LOD0 物件進行烘焙）
keep_objs = {o_straight_top, o_straight_front, o_straight_int, o_return_local, o_scale, o_mortar, o_paper}
for o in list(bpy.context.scene.objects):
    if o not in keep_objs:
        bpy.data.objects.remove(o, do_unlink=True)

# 2. 展開 BakeUV（六向板件投影，不切碎倒角）並打包：每件一張圖集（12/04 共同標準：比人大的 2048、比人小的 1024）。
#    直段 2.4 m：檯面、客側框板、內格、檯面小物共用一張 2048；轉角段 1.2 m：一張 1024。
#    檯面小物與櫃體分組烘焙（groups），小物的影子不會烘進檯面。
STRAIGHT_BODY = [o_straight_top, o_straight_front, o_straight_int]
STRAIGHT_PROPS = [o_scale, o_mortar, o_paper]
STRAIGHT = STRAIGHT_BODY + STRAIGHT_PROPS
box_project_uv_by_components(STRAIGHT, margin=0.0025)   # 5 px at 2048
box_project_uv_by_components([o_return_local], margin=0.005)   # 5 px at 1024

# 3. 烘焙 2 套 PBR 貼圖
bake_pbr_atlas(STRAIGHT, 'QN02c_Straight', 2048, groups=[STRAIGHT_BODY, STRAIGHT_PROPS])
bake_pbr_atlas([o_return_local], 'QN02c_Return', 1024)

# 4. 切換至烘焙材質並移除 GrainUV，儲存乾淨的烘焙中繼 .blend
mat_b_straight = make_baked_pbr_material('M_QN02c_Straight', TEX_OUT, 'QN02c_Straight')
mat_b_return = make_baked_pbr_material('M_QN02c_Return', TEX_OUT, 'QN02c_Return')
for o in STRAIGHT:
    finalize_baked_uv_and_mat(o, mat_b_straight)
finalize_baked_uv_and_mat(o_return_local, mat_b_return)

BAKED_MASTER = SOURCE / 'blend/QN02c_Counter_BakedMaster.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(BAKED_MASTER))
print('SAVED BAKED MASTER:', BAKED_MASTER, flush=True)


def load_clean_objects(names_and_xforms):
    """從 BAKED_MASTER 載入指定物件至全新空白場景。"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    loaded = []
    with bpy.data.libraries.load(str(BAKED_MASTER)) as (df, dt):
        dt.objects = [n for n, _, _ in names_and_xforms]
    for o in dt.objects:
        bpy.context.scene.collection.objects.link(o)
    for orig_name, base_name, xform in names_and_xforms:
        o = bpy.data.objects[orig_name]
        if xform is not None:
            o.data.transform(xform)
            o.data.update()
        o.location = (0, 0, 0)
        o.rotation_euler = (0, 0, 0)
        o.scale = (1, 1, 1)
        o.name = f'{base_name}_LOD0'
        o.data.name = f'{base_name}_LOD0'
        loaded.append((o, base_name))
    return loaded


tex_sizes = {'QN02c_Straight': 2048, 'QN02c_Return': 1024}

# 套件 A：QN02c_Counter_Straight（2.4×0.6×1.0 m 直段＋檯面小物 Detail_*）
grps_a = load_clean_objects([
    ('QN02c_Counter_Straight_Top_LOD0', 'QN02c_Counter_Straight_Top', None),
    ('QN02c_Counter_Straight_Front_LOD0', 'QN02c_Counter_Straight_Front', None),
    ('QN02c_Counter_Straight_Interior_LOD0', 'QN02c_Counter_Straight_Interior', None),
    ('Detail_BrassScale_LOD0', 'Detail_BrassScale', None),
    ('Detail_MortarPestle_LOD0', 'Detail_MortarPestle', None),
    ('Detail_WrappingPaper_LOD0', 'Detail_WrappingPaper', None),
])
export_package(
    'QN02c_Counter_Straight',
    grps_a,
    collider_boxes=[((0.0, 0.0, 0.50), (2.40, 0.60, 1.00))],
    tex_prefixes=['QN02c_Straight'],
    tex_sizes=tex_sizes,
    detail_names=['Detail_BrassScale', 'Detail_MortarPestle', 'Detail_WrappingPaper'],
    note_zh='藥鋪櫃檯直段（2.4×0.6×1.0 m）含檯面小物（銅秤、石研缽與杵、包藥紙疊）',
)

# 套件 B：QN02c_Counter_Return（1.2×0.6×1.0 m 獨立轉角回折段，底部中心原點 z=0 朝 -Y）
grps_b = load_clean_objects([
    ('QN02c_Counter_Return_LOD0', 'QN02c_Counter_Return', None),
])
export_package(
    'QN02c_Counter_Return',
    grps_b,
    collider_boxes=[((0.0, 0.0, 0.50), (1.20, 0.60, 1.00))],
    tex_prefixes=['QN02c_Return'],
    tex_sizes=tex_sizes,
    detail_names=[],
    note_zh='藥鋪櫃檯轉角回折段（1.2×0.6×1.0 m），-X 端與直段背面零縫拼接',
)

# L 型組合不另外匯出：場景裡把轉角段轉 90° 放在 (0.90, 0.90, 0) 就和直段背面接上（見 README）。
print('ALL QN02c EXPORTS COMPLETED!', flush=True)
