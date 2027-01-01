import re, sys
# 12/18 A1 青溪村 → Unity（改自 core-d2-v1/d2_unity_export.py）。village_zones.py 的 uexp 旗標在 SHOTS 定義好之後 exec。
#   不存檔；只把模型、貼圖、A1_layout.json 寫到 exp_out（預設 a1-scene/unity_a1）。
#   原型：同一個網格被 3 個以上物件用到（草、花、石頭、竹…）→ 匯出一次＋三級 LOD，位置寫進 JSON。
#   其他物件每 50 m 一格合併，分兩組：
#     密的（葉子、草、花，平均三角形小）→ 顏色烘進頂點色
#     疏的（牆、屋瓦、地面、石板，平均三角形大）→ 新 UV＋烘一張底色貼圖（頂點色會糊掉貼圖細節）
#   每格也做 LOD1、LOD2。烘焙用「選取到作用中」：從原物件（原本的 UV、材質）投到合併後的新網格。
#   旗標：exp_only=<格子 x_y,...> 或原型名片段；exp_out=<資料夾>；noproto；nocell
import collections, os, time, json, math, random
import numpy as np
from mathutils import Matrix, Vector, Euler

OUT = next((a[8:] for a in AV if a.startswith('exp_out=')), 'D:/chengtian/4-素材與快取/a1-scene/unity_a1')
ONLY_ = next((a[9:].split(',') for a in AV if a.startswith('exp_only=')), None)
os.makedirs(OUT, exist_ok=True)
CELL = 50.0
WIDE = 'wide' in AV        # 12/22 黑點：碎片間隔、烘焙留邊加大到 16 px（業界標準）
PROCX = 'procx' in AV      # 12/22 牆（H*_Plaster）、屋瓦（QX_OldTile）改由 Unity 即時算 → 不烘
CAP_UNIQUE = 250000        # 單一獨立物件最多面數
CAP_PROTO = 60000          # 原型 LOD0 最多面數
CAP_CELL = {'d': 1500000, 's': 1000000}   # 每格合併後最多面數（Decimate 依誤差減，平的地方先減）
CAP_SPECIAL = {'CrownLeaves': 1500000, 'CrownWood': 600000}   # 大樟樹（玩家最常看的主角）
SPARSE = .004              # 平均每個三角形面積 > 這個（m²）→ 用貼圖
SKIP = ('zone_cam',)
t0 = time.time()
sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'GPU'
try:
    pf = bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type = 'OPTIX'; pf.get_devices()
    for x in pf.devices: x.use = x.type == 'OPTIX'
except Exception as e: print('DEV', e)
sc.render.bake.use_selected_to_active = False; sc.render.bake.cage_extrusion = .03; sc.render.bake.max_ray_distance = .12; sc.render.bake.margin = 4

C = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # Blender (x,y,z) → Unity (x,z,y)，跟 D2 一樣（bakeAxisConversion=true）
Ci = C.inverted()
# 12/23 布棚：共用模型、各自換材質（物件層級）→ 每個攤子獨立一份，材質寫回模型，不然會烘到原本的顏色
for o_ in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('MARKET_') and 'Canopy' in o.name]:
    ms_ = [s.material for s in o_.material_slots]; o_.data = o_.data.copy()
    for k_, s in enumerate(o_.material_slots): s.link = 'DATA'; o_.data.materials[k_] = ms_[k_]
    print('UX canopy', o_.name, [m.name for m in o_.data.materials])


def to_unity(mw):
    loc, rot, scl = (C @ mw @ Ci).decompose()
    return [round(loc.x, 4), round(loc.y, 4), round(loc.z, 4)], [round(rot.x, 6), round(rot.y, 6), round(rot.z, 6), round(rot.w, 6)], [round(scl.x, 4), round(scl.y, 4), round(scl.z, 4)]


# 烘焙前把 AirFog（距離霧）拆掉：它看的是鏡頭距離，烘出來顏色會變淡；遊戲裡由 Unity 的霧負責
nf = 0
for m in bpy.data.materials:
    if not m.node_tree: continue
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type == 'GROUP' and n.node_tree and n.node_tree.name.startswith('AirFog'):
            src = next((l.from_socket for i in n.inputs if i.type == 'SHADER' for l in i.links), None)
            outs = [l.to_socket for o_ in n.outputs for l in o_.links]
            if src:
                for t in outs: nt.links.new(src, t)
                nt.nodes.remove(n); nf += 1
print('UX airfog removed', nf, flush=True)

_SHOWN = set()
def show(objs):
    """只讓這些物件留在場景裡（其他全部關掉）：烘焙和修改器計算才不會載入整座村子（會吃到 60 GB 以上）。"""
    global dg
    want_ = {o.name for o in objs}
    for n in list(_SHOWN - want_):
        o = bpy.data.objects.get(n)
        if o: o.hide_viewport = True; o.hide_render = True
    for o in objs: o.hide_viewport = False; o.hide_render = False
    _SHOWN.clear(); _SHOWN.update(want_)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()


def ntri(me): return sum(len(p.vertices) - 2 for p in me.polygons)


GN_T = {}
def area_tri(o):
    if o.name in GN_T: return GN_T[o.name]
    me = o.data; t = ntri(me)
    if not t: return 0, 0
    s = o.matrix_world.to_scale(); k = abs(s.x * s.y + s.y * s.z + s.x * s.z) / 3
    return sum(p.area for p in me.polygons) * k, t


def is_volume(o):
    ms = [s.material for s in o.material_slots if s.material]
    return bool(ms) and all(m.node_tree and any(n.type == 'OUTPUT_MATERIAL' and n.inputs['Volume'].links and not n.inputs['Surface'].links for n in m.node_tree.nodes) for m in ms)


def realize_join(objs, name):
    """12/19：物件上千個時，bmesh 一直往裡加會當機（廣場格）→ 每個先變成獨立網格，再用 Blender 的合併。"""
    show(objs); parts = []; rc_name = None
    for o in objs:
        ev = o.evaluated_get(dg)
        try: m = ev.to_mesh()
        except Exception: continue
        if not m or not m.polygons: ev.to_mesh_clear(); continue
        if rc_name is None and m.color_attributes and m.color_attributes.render_color_index >= 0:
            rc_name = m.color_attributes[m.color_attributes.render_color_index].name
        me = m.copy(); ev.to_mesh_clear()
        ra = next((u for u in me.uv_layers if u.active_render), None)
        for u in list(me.uv_layers):
            if u != ra: me.uv_layers.remove(u)
        if ra: ra.name = 'UVMap'
        else: me.uv_layers.new(name='UVMap')
        if not len(me.materials): 
            for s_ in o.material_slots: me.materials.append(s_.material)
        else:
            for i_ in range(len(me.materials)):
                if me.materials[i_] is not None and me.materials[i_].original: me.materials[i_] = me.materials[i_].original
        mw = o.matrix_world.copy(); me.transform(mw)
        if mw.determinant() < 0: me.flip_normals()
        t = bpy.data.objects.new('_j', me); sc.collection.objects.link(t); parts.append(t)
    show([])
    if not parts:
        me = bpy.data.meshes.new(name); ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); return ob
    base = parts[0]
    with bpy.context.temp_override(active_object=base, selected_editable_objects=parts, object=base):
        bpy.ops.object.join()
    ob = base; ob.name = name; ob.data.name = name
    for u in list(ob.data.uv_layers):
        if u.name != 'UVMap': ob.data.uv_layers.remove(u)
    if rc_name and ob.data.color_attributes.get(rc_name):
        ca = ob.data.color_attributes; ix = list(ca).index(ca[rc_name]); ca.active_color_index = ix; ca.render_color_index = ix
    ob.hide_render = False; ob.hide_viewport = False
    print('UX joined', name, len(parts), len(ob.data.polygons), flush=True)
    return ob


def realize(objs, name, base_inv=None):
    """合併成一個網格（含修改器）；base_inv=None 用世界座標。"""
    if len(objs) > 400 and base_inv is None: return realize_join(objs, name)
    show(objs); bm_all = bmesh.new(); mats = []; rc_name = None
    for o in objs:
        ev = o.evaluated_get(dg)
        try: m = ev.to_mesh()
        except Exception: continue
        if not m or not m.polygons: ev.to_mesh_clear(); continue
        mw = o.matrix_world if base_inv is None else base_inv @ o.matrix_world
        if rc_name is None and m.color_attributes and m.color_attributes.render_color_index >= 0:
            rc_name = m.color_attributes[m.color_attributes.render_color_index].name
        ra = next((u for u in m.uv_layers if u.active_render), None)
        for u in list(m.uv_layers):
            if u != ra: m.uv_layers.remove(u)
        if ra: ra.name = 'UVMap'
        else: m.uv_layers.new(name='UVMap')
        open(os.path.join(OUT, '_last_obj.txt'), 'w', encoding='utf-8').write(o.name)   # 當機時知道是哪個物件
        if 'dbgobj' in AV: print('UXO', o.name, len(m.vertices), len(m.polygons), len(m.loops), len(m.uv_layers), [a_.name for a_ in m.color_attributes], flush=True)
        tb = bmesh.new(); tb.from_mesh(m); tb.transform(mw)
        if mw.determinant() < 0: bmesh.ops.reverse_faces(tb, faces=tb.faces)
        ml = [x.original if x else None for x in m.materials] if len(m.materials) else [s.material for s in o.material_slots]   # 12/19：幾何節點瓦片的材質只在算出來的網格上
        off = len(mats); mats += ml or [None]
        for f in tb.faces: f.material_index = min(f.material_index, max(len(ml) - 1, 0)) + off
        tmp = bpy.data.meshes.new('tmp'); tb.to_mesh(tmp); tb.free(); ev.to_mesh_clear()
        bm_all.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    me = bpy.data.meshes.new(name); bm_all.to_mesh(me); bm_all.free()
    for u in list(me.uv_layers):
        if u.name != 'UVMap': me.uv_layers.remove(u)
    for m_ in mats: me.materials.append(m_)      # 原本的頂點顏色留著（樹葉等材質會用到）
    if rc_name and me.color_attributes.get(rc_name):
        ca = me.color_attributes; ix = list(ca).index(ca[rc_name]); ca.active_color_index = ix; ca.render_color_index = ix
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    show([])      # 來源關掉，烘焙時場景裡只有合併後的這一個
    return ob


def reduce_to(ob, target):
    tri = ntri(ob.data)
    if tri <= target: return
    dm = ob.modifiers.new('dec', 'DECIMATE'); dm.ratio = max(target / tri, .004)
    with bpy.context.temp_override(object=ob, active_object=ob): bpy.ops.object.modifier_apply(modifier='dec')
    tri = ntri(ob.data)
    if tri <= target * 1.3: return
    # 很多分開的小葉片減不下去 → 隨機拿掉一部分小島，大的（樹幹、粗枝）留著
    bm_ = bmesh.new(); bm_.from_mesh(ob.data); bm_.faces.ensure_lookup_table()
    seen_, isl_ = set(), []
    for f0 in bm_.faces:
        if f0.index in seen_: continue
        st_, cur_ = [f0], []
        while st_:
            f = st_.pop()
            if f.index in seen_: continue
            seen_.add(f.index); cur_.append(f)
            for e in f.edges: st_ += [g for g in e.link_faces if g.index not in seen_]
        isl_.append(cur_)
    isl_.sort(key=lambda fs: -sum(f.calc_area() for f in fs))
    rr = random.Random(5); big_n = max(1, len(isl_) // 50)
    rest = sum(sum(len(f.verts) - 2 for f in fs) for fs in isl_[big_n:]); keep_p = max(0., min(1., (target - (tri - rest)) / max(rest, 1)))
    kill = [f for i, fs in enumerate(isl_) if i >= big_n and rr.random() > keep_p for f in fs]
    bmesh.ops.delete(bm_, geom=kill, context='FACES'); bm_.to_mesh(ob.data); bm_.free()


def select_only(objs, active):
    for x in bpy.context.selected_objects: x.select_set(False)
    for x in objs: x.hide_set(False); x.hide_viewport = False; x.select_set(True)
    active.select_set(True); bpy.context.view_layer.objects.active = active


def bake_vcol(target, sources=None):
    me = target.data
    a = me.color_attributes.new('UXBake', 'BYTE_COLOR', 'CORNER'); me.color_attributes.active_color = a   # 烘到這組；算圖用的還是原本那組
    select_only([], target)
    try: bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, target='VERTEX_COLORS', use_selected_to_active=False)
    except Exception as e: print('UX bake vcol fail', target.name, e, flush=True)
    for c_ in list(me.color_attributes):
        if c_.name != 'UXBake': me.color_attributes.remove(c_)
    me.color_attributes.active_color = me.color_attributes['UXBake']
    try: me.color_attributes.render_color_index = me.color_attributes.active_color_index
    except Exception: pass
    if me.uv_layers.get('UVMap'): me.uv_layers.remove(me.uv_layers['UVMap'])


def save_img(img, path, q=92):
    if path.lower().endswith('.jpg'):
        img.file_format = 'JPEG'
        try: img.save(filepath=path, quality=q); return
        except TypeError: pass
    img.filepath_raw = path; img.save()


def bake_tex(target, sources, size, path, npath=None, keep_uv=False):
    """新 UV（Bake）攤平 → 原本的材質照舊用 UVMap 取色 → 烘到一張貼圖；最後只留 Bake 那組 UV。"""
    me = target.data
    if not me.uv_layers.get('UVMap'): me.uv_layers.new(name='UVMap')
    me.uv_layers['UVMap'].active_render = True
    select_only([], target)
    if not keep_uv:
      uv = me.uv_layers.new(name='Bake'); me.uv_layers.active = uv
      with bpy.context.temp_override(object=target, active_object=target, selected_objects=[target], selected_editable_objects=[target]):
          bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
          bpy.ops.uv.smart_project(angle_limit=math.radians(66 if WIDE else 60), island_margin=.006 if WIDE else .003, area_weight=0.0, scale_to_bounds=False)
          try: bpy.ops.uv.pack_islands(rotate=True, margin=.006 if WIDE else .002)
          except Exception as e: print('UX pack fail', target.name, e, flush=True)
          bpy.ops.object.mode_set(mode='OBJECT')
    me.uv_layers.active = me.uv_layers['Bake']; me.uv_layers['UVMap'].active_render = True
    img = bpy.data.images.new(os.path.basename(path)[:-4], size, size, alpha=False)
    added = []
    for m in {m for m in me.materials if m}:
        if not m.use_nodes: m.use_nodes = True
        nt = m.node_tree; tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img
        un = nt.nodes.new('ShaderNodeUVMap'); un.uv_map = 'Bake'; nt.links.new(un.outputs[0], tn.inputs[0])
        nt.nodes.active = tn; added.append((m, tn, un))
    if None in list(me.materials) or not me.materials:
        dm = bpy.data.materials.new('UX_default'); dm.use_nodes = True; tn = dm.node_tree.nodes.new('ShaderNodeTexImage'); tn.image = img; dm.node_tree.nodes.active = tn
        for k, m in enumerate(me.materials):
            if m is None: me.materials[k] = dm
        if not me.materials: me.materials.append(dm)
    try: bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, target='IMAGE_TEXTURES', use_selected_to_active=False, margin=16 if (WIDE or keep_uv) else 4)
    except Exception as e: print('UX bake tex fail', target.name, e, flush=True)
    if path.lower().endswith('.png'): img.file_format = 'PNG'
    save_img(img, path)
    if npath:   # 12/19 tex2：材質裡的凹凸（石縫、灰泥起伏）烘成切線空間法線圖，Unity 才不會平平的
        img2 = bpy.data.images.new(os.path.basename(npath)[:-4], size, size, alpha=False); img2.colorspace_settings.name = 'Non-Color'
        for m in {m for m in me.materials if m}:
            nd = m.node_tree.nodes.active
            if nd and nd.type == 'TEX_IMAGE': nd.image = img2
        try: bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', target='IMAGE_TEXTURES', use_selected_to_active=False, margin=16 if (WIDE or keep_uv) else 4)
        except Exception as e: print('UX bake nrm fail', target.name, e, flush=True)
        save_img(img2, npath, 95); bpy.data.images.remove(img2)
    for m, tn, un in added: m.node_tree.nodes.remove(tn); m.node_tree.nodes.remove(un)
    bpy.data.images.remove(img)
    me.uv_layers.remove(me.uv_layers['UVMap'])
    for c_ in list(me.color_attributes): me.color_attributes.remove(c_)


def leafy(m):
    """帶透明的葉片貼圖材質（樹葉、草葉、綠籬片…）：回傳 alpha 的來源 (kind, socket/值)；不是就 None。"""
    if not m or not m.node_tree or not any(n.type == 'TEX_IMAGE' and n.image for n in m.node_tree.nodes): return None
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED' and (n.inputs['Alpha'].links or n.inputs['Alpha'].default_value < .999): return 'P'
        if n.type == 'BSDF_TRANSPARENT' and any(l for o in n.outputs for l in o.links): return 'T'
    return None


def alpha_socket(nt):
    """在材質裡接出「透明度」：回傳一個輸出 socket（或常數）。"""
    for n in nt.nodes:
        if n.type == 'BSDF_PRINCIPLED' and (n.inputs['Alpha'].links or n.inputs['Alpha'].default_value < .999):
            return n.inputs['Alpha'].links[0].from_socket if n.inputs['Alpha'].links else n.inputs['Alpha'].default_value
    for n in nt.nodes:
        if n.type == 'MIX_SHADER':
            a_, b_ = n.inputs[1], n.inputs[2]
            ta = a_.links and a_.links[0].from_node.type == 'BSDF_TRANSPARENT'; tb = b_.links and b_.links[0].from_node.type == 'BSDF_TRANSPARENT'
            if ta or tb:
                f = n.inputs[0]
                src = f.links[0].from_socket if f.links else None
                if src is None: return f.default_value if ta else 1 - f.default_value
                if tb:
                    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; nt.links.new(src, inv.inputs[1]); _tmp_nodes.append((nt, inv)); return inv.outputs[0]
                return src
    return 1.0


_tmp_nodes = []
def bake_leaf(target, size, path):
    """葉片：用原本的 UV（葉片卡都疊在同一張葉子貼圖上）烘底色，再烘透明度，合成一張 RGBA。"""
    real = target
    # 幾十萬片葉子都疊在同一塊 UV 上，全部畫一遍很慢 → 隨機留 400 片當樣本來烘（結果一樣）
    pm = target.data.copy(); bm_ = bmesh.new(); bm_.from_mesh(pm); bm_.faces.ensure_lookup_table()
    if len(bm_.faces) > 400:
        keep = set(random.Random(3).sample(range(len(bm_.faces)), 400))
        bmesh.ops.delete(bm_, geom=[f for f in bm_.faces if f.index not in keep], context='FACES')
    bm_.to_mesh(pm); bm_.free()
    target = bpy.data.objects.new(real.name + '_bk', pm); sc.collection.objects.link(target)
    me = target.data
    if not me.uv_layers.get('UVMap'): me.uv_layers.new(name='UVMap')
    me.uv_layers.active = me.uv_layers['UVMap']; me.uv_layers['UVMap'].active_render = True
    select_only([], target)
    imgs = []
    for kind in ('col', 'alpha'):
        img = bpy.data.images.new(os.path.basename(path)[:-4] + kind, size, size, alpha=False, float_buffer=False)
        if kind == 'alpha': img.colorspace_settings.name = 'Non-Color'
        added = []; rel = []
        for m in {m for m in me.materials if m}:
            nt = m.node_tree; tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; nt.nodes.active = tn; added.append((nt, tn))
            if kind == 'alpha':
                out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None) or next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
                old = out.inputs['Surface'].links[0].from_socket if out.inputs['Surface'].links else None
                em = nt.nodes.new('ShaderNodeEmission'); added.append((nt, em)); a_ = alpha_socket(nt)
                if isinstance(a_, float): em.inputs['Color'].default_value = (a_, a_, a_, 1)
                else: nt.links.new(a_, em.inputs['Color'])
                nt.links.new(em.outputs[0], out.inputs['Surface']); rel.append((nt, out, old))
        try:
            if kind == 'col': bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, target='IMAGE_TEXTURES', use_selected_to_active=False, margin=2)
            else: bpy.ops.object.bake(type='EMIT', target='IMAGE_TEXTURES', use_selected_to_active=False, margin=2)
        except Exception as e: print('UX bake leaf fail', target.name, kind, e, flush=True)
        for nt, out, old in rel:
            if old: nt.links.new(old, out.inputs['Surface'])
        for nt, n in added + _tmp_nodes: nt.nodes.remove(n)
        _tmp_nodes.clear(); imgs.append(img)
    import numpy as np
    c = np.empty(size * size * 4, np.float32); imgs[0].pixels.foreach_get(c)
    a = np.empty(size * size * 4, np.float32); imgs[1].pixels.foreach_get(a)
    c = c.reshape(-1, 4); c[:, 3] = a.reshape(-1, 4)[:, 0]
    out = bpy.data.images.new(os.path.basename(path)[:-4], size, size, alpha=True); out.alpha_mode = 'STRAIGHT'
    out.pixels.foreach_set(c.ravel()); out.filepath_raw = path; out.file_format = 'PNG'; out.save()
    for im in imgs + [out]: bpy.data.images.remove(im)
    drop(target); me = real.data
    for u in list(me.uv_layers):
        if u.name != 'UVMap': me.uv_layers.remove(u)
    for c_ in list(me.color_attributes): me.color_attributes.remove(c_)


def keep_rc(src, dst):
    """bmesh 寫進新網格後「預設顏色組」會掉 → 材質裡沒指定名字的顏色節點讀到 0（綠籬葉子整片透明）。"""
    ca = src.color_attributes
    if not ca or ca.render_color_index < 0: return
    n = ca[ca.render_color_index].name; d = dst.color_attributes
    if d.get(n): ix = list(d).index(d[n]); d.active_color_index = ix; d.render_color_index = ix


def split_by_material(ob):
    """合併後的網格依材質拆開（每個葉片材質要自己一張貼圖）。回傳 [(物件, 材質)]。"""
    me = ob.data; out = []
    for k, m in enumerate(me.materials):
        bm_ = bmesh.new(); bm_.from_mesh(me)
        bmesh.ops.delete(bm_, geom=[f for f in bm_.faces if f.material_index != k], context='FACES')
        if not bm_.faces: bm_.free(); continue
        for f in bm_.faces: f.material_index = 0
        nm_ = bpy.data.meshes.new(f'{ob.name}_{k}'); bm_.to_mesh(nm_); bm_.free(); keep_rc(me, nm_)
        while len(nm_.materials): nm_.materials.pop()
        nm_.materials.append(m)
        o2 = bpy.data.objects.new(f'{ob.name}_{k}', nm_); sc.collection.objects.link(o2); out.append((o2, m))
    drop(ob); return out


def is_leafy_obj(o): return any(leafy(s.material) for s in o.material_slots)


def is_water_obj(o):
    for s_ in o.material_slots:
        m = s_.material
        if not m: continue
        if m.name in ('Water', 'ZN13_Water') or m.name.startswith('Water.'): return True
        b = m.node_tree and next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if b and b.inputs['Transmission Weight'].default_value > .5 and not b.inputs['Transmission Weight'].links: return True
    return False


def export_leafy(objs, base, ratios, base_inv=None):
    """有葉片材質的一組物件：依材質拆開；葉片 → 原 UV＋RGBA 貼圖，其他 → 頂點色。回傳 [rec]（每片一個）。"""
    ob = realize(objs, base, base_inv=base_inv); recs = []
    for k, (o2, m) in enumerate(split_by_material(ob)):
        nm = f'{base}_m{k}'; rec = {'tris': ntri(o2.data)}
        if leafy(m):
            print('UX  leafy part', nm, ntri(o2.data), f'{time.time() - t0:.0f}s', flush=True); 0 if 'fullleaf' in AV else reduce_to(o2, CAP_PROTO * 4);   # 12/21 fullleaf：近處版葉片不簡化（Decimate 會把方形葉片壓成歪三角，樹冠變稀）
            print('UX  reduced', ntri(o2.data), f'{time.time() - t0:.0f}s', flush=True); fn = nm + '_Albedo.png'; bake_leaf(o2, 1024 if base_inv is not None and ntri(o2.data) < 4000 else 2048, os.path.join(OUT, fn)); rec['albedo'] = fn; rec['cut'] = 1
        else:
            reduce_to(o2, CAP_PROTO * 4); bake_vcol(o2)
        rec['lods'] = lods_of(o2, nm, ratios); rec['fbx'] = rec['lods'][0]; rec['tris'] = ntri(o2.data); drop(o2); recs.append(rec)
    return recs


def drop_loose(me):
    """減面、刪小島後留下的散點（12/19：一格 128 萬面卻有 990 萬個點，檔案大 8 倍）。"""
    b_ = bmesh.new(); b_.from_mesh(me); lv = [v for v in b_.verts if not v.link_faces]
    if lv: bmesh.ops.delete(b_, geom=lv, context='VERTS'); b_.to_mesh(me)
    b_.free()


def export_fbx(ob, path):
    drop_loose(ob.data)
    select_only([], ob)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', use_mesh_modifiers=False,
                             add_leaf_bones=False, bake_anim=False, path_mode='STRIP', colors_type='SRGB', apply_scale_options='FBX_SCALE_ALL')


def lods_of(ob, base, ratios, minimum=200):
    """LOD0 = ob；之後每級複製一份減面（頂點色／UV 會跟著保留）。回傳檔名清單。"""
    files = [base + '.fbx']; export_fbx(ob, os.path.join(OUT, files[0])); t = ntri(ob.data)
    for li, r in enumerate(ratios, 1):
        if t * r < minimum: break
        lo = ob.copy(); lo.data = ob.data.copy(); sc.collection.objects.link(lo)
        reduce_to(lo, int(t * r)); fn = f'{base}_LOD{li}.fbx'; export_fbx(lo, os.path.join(OUT, fn)); files.append(fn)
        me_ = lo.data; bpy.data.objects.remove(lo); bpy.data.meshes.remove(me_)
    return files


def drop(ob):
    me_ = ob.data; bpy.data.objects.remove(ob); bpy.data.meshes.remove(me_)


def safe(s): return ''.join(ch if ch.isalnum() or ch in '_-' else '_' for ch in s)


VEG = re.compile(r'leaf|leaves|grass|fern|flower|weed|moss|petal|rice|crop|vine|ivy|shrub|bush|hedge|clover|herb|reed|plant|sprout|seedling|cabbage|vegetable|lotus|algae|clump|tuft', re.I)
def is_veg(o): return bool(VEG.search(o.name) or any(s_.material and VEG.search(s_.material.name) for s_ in o.material_slots))
TEX2 = 'oldtex' not in AV
def dens_of(key):
    r = math.hypot((key[0] + .5) * CELL, (key[1] + .5) * CELL + 40)
    return 96 if r < 120 else 40 if r < 260 else 16     # 每公尺幾個像素（近村 96：5 m 寬的牆 480 px；128 時一格 35 張 4096 太重）


MAXPIECES = 24


def tex2_export(ob, nm, dens, ck, nobj, from_t):
    """12/19 tex2：已合併減面的 ob 依面積切成好幾塊（每塊一張 ≤4096 的貼圖，維持每公尺 dens 像素），
    每塊烘底色＋法線、三級 LOD。原本整格擠一張貼圖（每公尺只剩幾個像素）或頂點色 → 牆面糊成一塊一塊。"""
    maxtri = 450000
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.faces.ensure_lookup_table()
    n = len(bm.faces)
    cen = np.array([tuple(f.calc_center_median()) for f in bm.faces]) if n else np.zeros((0, 3))
    ar = np.array([f.calc_area() for f in bm.faces]); tr = np.array([len(f.verts) - 2 for f in bm.faces])
    tot = float(ar.sum()) if n else 0.
    if tot * dens * dens / (.5 * 4096 * 4096) > MAXPIECES:      # 12/20：遠山一整片 96 px/m 切了 800 塊、烘 6 小時 → 塊數封頂，密度跟著降
        dens = max(4., math.sqrt(MAXPIECES * .5 * 4096 * 4096 / tot)); print('UX tex2 dens capped', nm, round(dens, 1), round(tot), 'm2', flush=True)
    budget = .5 * 4096 * 4096 / (dens * dens)
    leaves = []
    def rec(idx):
        if (ar[idx].sum() <= budget and tr[idx].sum() <= maxtri) or len(idx) < 64: leaves.append(idx); return
        c = cen[idx]; span = c.max(0) - c.min(0); ax = int(np.argmax(span))
        med = np.median(c[:, ax]); a = idx[c[:, ax] <= med]; b = idx[c[:, ax] > med]
        if not len(a) or not len(b): m_ = len(idx) // 2; a, b = idx[:m_], idx[m_:]
        rec(a); rec(b)
    if n: rec(np.arange(n))
    recs = []
    for k, idx in enumerate(leaves):
        keep = set(idx.tolist()); b2 = bm.copy(); b2.faces.ensure_lookup_table()
        bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.index not in keep], context='FACES')
        me2 = bpy.data.meshes.new(f'{nm}_{k}'); b2.to_mesh(me2); b2.free()
        for m_ in ob.data.materials: me2.materials.append(m_)
        p = bpy.data.objects.new(f'{nm}_{k}', me2); sc.collection.objects.link(p)
        a_ = float(ar[idx].sum()); px = math.sqrt(a_ / .5) * dens
        size = max(256, min(4096, 1 << max(8, math.ceil(math.log2(max(px, 1))))))
        pn = f'{nm}_{k}'; fa, fn_ = pn + '_Albedo.jpg', pn + '_Normal.jpg'
        if dens < 24: fn_ = None      # 遠處看不出凹凸，省掉法線
        bake_tex(p, [], size, os.path.join(OUT, fa), os.path.join(OUT, fn_) if fn_ else None)
        r_ = {'fbx': pn + '.fbx', 'albedo': fa, 'normal': fn_, 'objects': nobj, 'tris': ntri(me2), 'from': from_t, 'cell': ck, 'tex': size}
        r_['lods'] = lods_of(p, pn, (.25, .06)); drop(p); recs.append(r_)
    bm.free()
    print('UX tex2', nm, len(leaves), 'pieces', [r_['tex'] for r_ in recs], f'{time.time() - t0:.0f}s', flush=True)
    return recs



# ---------------------------------------------------------------- 12/22 perobj：每樣東西自己的貼圖（取代整格擠一張的 tex2）
#   有自己貼圖的物件（籃子、布、木紋照片…）→ 直接用原圖＋原本的 UV，不烘
#   很密的物件（玉米、稻草束：面多又小）→ 頂點色（每個面只要一個顏色，自動 UV 會塞不下）
#   其他 → 每個物件各自攤 UV、各自佔貼圖上一塊方格（之間留 16 px），整頁一次烘
PEROBJ = 'perobj' in AV
import shutil
def img_direct_mat(m):
    """材質底色直接接一張圖片（中間沒有程式紋理）→ 回傳 (底色圖, 法線圖或 None)，否則 None。"""
    if not m or not m.use_nodes or not m.node_tree: return None
    nt = m.node_tree
    if any(n.type in ('TEX_NOISE', 'TEX_VORONOI', 'TEX_MUSGRAVE', 'TEX_WAVE', 'TEX_MAGIC', 'TEX_GRADIENT', 'TEX_BRICK', 'TEX_CHECKER') for n in nt.nodes): return None
    p = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not p or not p.inputs['Base Color'].is_linked: return None
    tn = p.inputs['Base Color'].links[0].from_node
    if tn.type != 'TEX_IMAGE' or not tn.image: return None
    v = tn.inputs['Vector']
    if v.is_linked and not (v.links[0].from_node.type == 'UVMAP' or (v.links[0].from_node.type == 'TEX_COORD' and v.links[0].from_socket.name == 'UV')): return None
    if tn.image.source != 'FILE' or not os.path.exists(bpy.path.abspath(tn.image.filepath)): return None
    if os.path.splitext(tn.image.filepath)[1].lower() not in ('.jpg', '.jpeg', '.png', '.tga'): return None
    nimg = None
    ni = p.inputs['Normal']
    if ni.is_linked and ni.links[0].from_node.type == 'NORMAL_MAP':
        nn = ni.links[0].from_node.inputs['Color']
        if nn.is_linked and nn.links[0].from_node.type == 'TEX_IMAGE' and nn.links[0].from_node.image:
            im2 = nn.links[0].from_node.image
            if im2.source == 'FILE' and os.path.exists(bpy.path.abspath(im2.filepath)): nimg = im2
    return tn.image, nimg

def img_direct_obj(o):
    ms = [s_.material for s_ in o.material_slots]
    if not ms or any(m is None for m in ms): return False
    return all(img_direct_mat(m) for m in ms)

def copy_img(img, nrm=False):
    src = bpy.path.abspath(img.filepath); fn = 'T_' + safe(os.path.splitext(os.path.basename(src))[0]) + ('_Normal' if nrm else '') + os.path.splitext(src)[1].lower()
    dst = os.path.join(OUT, fn)
    if not os.path.exists(dst): shutil.copyfile(src, dst)
    return fn

def imgdirect_export(objs, nm, ck):
    """同一張圖的面合在一起，一張圖一塊，用原本的 UV。"""
    groups = collections.defaultdict(list)
    for o in objs:
        ob = realize([o], '_i')
        for o2, m in split_by_material(ob):
            groups[img_direct_mat(m)[0].name].append((o2, m))
    recs = []
    for k, (iname, lst) in enumerate(sorted(groups.items())):
        img, nimg = img_direct_mat(lst[0][1])
        pn = f'{nm}{k}'
        parts = [o2 for o2, _ in lst]
        with bpy.context.temp_override(active_object=parts[0], selected_editable_objects=parts, object=parts[0]):
            bpy.ops.object.join()
        p = parts[0]; p.name = pn; p.data.name = pn
        for u in list(p.data.uv_layers)[1:]: p.data.uv_layers.remove(u)
        for c_ in list(p.data.color_attributes): p.data.color_attributes.remove(c_)
        r_ = {'fbx': pn + '.fbx', 'albedo': copy_img(img), 'normal': copy_img(nimg, True) if nimg else None, 'objects': len(lst), 'tris': ntri(p.data), 'cell': ck, 'direct': 1}
        r_['lods'] = lods_of(p, pn, (.25, .06)); drop(p); recs.append(r_)
    print('UX imgdirect', nm, len(objs), 'objs', len(recs), 'images', f'{time.time() - t0:.0f}s', flush=True)
    return recs

def tiles_export(objs, nm, dens, ck, page=4096, pad=16):
    """每個物件自己攤 UV、自己一塊方格；排滿一頁 4096 就烘一次。攤不好的物件改頂點色（另一塊 _v）。"""
    tiles = []; fallback = []
    for o in objs:
        p = realize([o], '_t')
        if not p.data.polygons: drop(p); continue
        me = p.data
        if not me.uv_layers.get('UVMap'): me.uv_layers.new(name='UVMap')
        uv = me.uv_layers.new(name='Bake'); me.uv_layers.active = uv
        select_only([], p)
        with bpy.context.temp_override(object=p, active_object=p, selected_objects=[p], selected_editable_objects=[p]):
            bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.02, area_weight=0.0, scale_to_bounds=False)
            try: bpy.ops.uv.pack_islands(rotate=True, margin=.01)
            except Exception as e: print('UX pack fail', o.name, e, flush=True)
            bpy.ops.object.mode_set(mode='OBJECT')
        a = sum(f.area for f in me.polygons)
        me.calc_loop_triangles(); lt = np.zeros(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('loops', lt)
        u_ = np.zeros(len(me.uv_layers['Bake'].data) * 2); me.uv_layers['Bake'].data.foreach_get('uv', u_); u_ = u_.reshape(-1, 2)[lt].reshape(-1, 3, 2)
        cov = float(np.abs(np.cross(u_[:, 1] - u_[:, 0], u_[:, 2] - u_[:, 0])).sum() / 2)
        if cov < .12 and len(me.polygons) > 3000:      # 長條木料（簷板、欄杆）本來就排不滿方格，不算；12/22 碎片太多（碎石、石塊堆）→ 攤完 UV 每片不到 1 像素，烘出來全是黑白點 → 改頂點色
            print('UX tile fallback vcol', o.name, len(me.polygons), round(cov, 4), flush=True); drop(p); fallback.append(o); continue
        side = int(min(2048, max(32, math.sqrt(a / .55) * dens)))
        side = 1 << max(5, round(math.log2(side)))
        tiles.append([p, side, o.name])
    tiles.sort(key=lambda t: -t[1])
    pages = []; cur = []; x = y = rowh = 0
    for t in tiles:
        s_ = t[1]      # 留邊算在方格裡面（內縮 pad/2），2 的次方方格剛好排滿一頁
        if x + s_ > page: x = 0; y += rowh; rowh = 0
        if y + s_ > page: pages.append(cur); cur = []; x = y = rowh = 0
        t.append((x, y)); cur.append(t); x += s_; rowh = max(rowh, s_)
    if cur: pages.append(cur)
    recs = []
    for k, pg in enumerate(pages):
        used = max(max(t[3][0] + t[1], t[3][1] + t[1]) for t in pg)
        S = max(256, 1 << math.ceil(math.log2(used)))
        for p, side, _, (ox, oy) in pg:
            ul = p.data.uv_layers['Bake']; a_ = np.zeros(len(ul.data) * 2); ul.data.foreach_get('uv', a_); a_ = a_.reshape(-1, 2)
            a_ = np.clip(a_, 0, 1) * (side - pad) + pad / 2; a_[:, 0] += ox; a_[:, 1] += oy; ul.data.foreach_set('uv', (a_ / S).ravel())
        parts = [t[0] for t in pg]
        with bpy.context.temp_override(active_object=parts[0], selected_editable_objects=parts, object=parts[0]):
            bpy.ops.object.join()
        p = parts[0]; pn = f'{nm}{k}'; p.name = pn; p.data.name = pn
        t_ = ntri(p.data); reduce_to(p, 600000)
        fa, fn_ = pn + '_Albedo.jpg', (pn + '_Normal.jpg' if dens >= 24 else None)
        bake_tex(p, [], S, os.path.join(OUT, fa), os.path.join(OUT, fn_) if fn_ else None, keep_uv=True)
        r_ = {'fbx': pn + '.fbx', 'albedo': fa, 'normal': fn_, 'objects': len(pg), 'tris': ntri(p.data), 'from': t_, 'cell': ck, 'tex': S}
        r_['lods'] = lods_of(p, pn, (.25, .06)); drop(p); recs.append(r_)
    if fallback:
        vn = nm + 'v'; ob = realize(fallback, vn); t_ = ntri(ob.data); reduce_to(ob, CAP_CELL['d']); bake_vcol(ob, fallback)
        r_ = {'fbx': vn + '.fbx', 'objects': len(fallback), 'tris': ntri(ob.data), 'from': t_, 'cell': ck}
        r_['lods'] = lods_of(ob, vn, (.25, .06)); drop(ob); recs.append(r_)
    print('UX tiles', nm, len(tiles), 'objs', len(pages), 'pages', len(fallback), 'vcol', [r_.get('tex') for r_ in recs], f'{time.time() - t0:.0f}s', flush=True)
    return recs

def tex_size(area, near):
    px = math.sqrt(max(area, 1)) * (90 if near else 45)      # 約每公尺 90 像素（近村）／45（外圍）
    return 4096 if px > 3000 else 2048 if px > 1400 else 1024 if px > 700 else 512


vis = [o for o in sc.objects if not o.hide_render and o.type in ('MESH', 'CURVE') and not o.name.startswith(SKIP)]
vis = [o for o in vis if not is_volume(o) and not o.name.startswith(('ZONE_W2_Foam',)) and not any(s_.material and s_.material.name.startswith(('V_Foam', 'ZN03_Foam')) for s_ in o.material_slots)]
def _is_proc(o):
    ms = [s_.material for s_ in o.material_slots if s_.material]
    if not ms: return False
    m = ms[0]
    if m.node_tree and (m.name.endswith('_Plaster') or '_Plaster.' in m.name) and len(m.node_tree.nodes) == 33: return True
    return m.name.startswith('QX_OldTile')
if PROCX:
    _dg0 = bpy.context.evaluated_depsgraph_get(); _gnq = set()
    for ins in _dg0.object_instances:
        if ins.is_instance and ins.parent and ins.object.type == 'MESH' and ins.object.data.materials and ins.object.data.materials[0] and ins.object.data.materials[0].name.startswith('QX_OldTile'):
            _gnq.add(ins.parent.original.name)
    _n0 = len(vis); vis = [o for o in vis if not (_is_proc(o) or o.name in _gnq)]
    print('UX procx removed', _n0 - len(vis), 'gn roofs', len(_gnq), flush=True)
if 'fammat' in AV:   # 12/23 石頭、木頭、木板、牆頂瓦、茅草改由 Unity 即時算（pave-trial/m_export.py）→ 這裡把那些面拿掉
    sys.path.insert(0, 'D:/chengtian/4-素材與快取/a1-scene/pave-trial')
    from matfamlib import fam as _fam
    import bmesh as _bm
    _dg1 = bpy.context.evaluated_depsgraph_get(); _gi = collections.defaultdict(list)
    for ins in _dg1.object_instances:
        if ins.is_instance and ins.parent and ins.object.type == 'MESH': _gi[ins.parent.original.name].append(all(_fam(m) for m in ins.object.data.materials) and len(ins.object.data.materials) > 0)
    _keep = []; _mix = []; _drop = 0
    for o in vis:
        if o.type != 'MESH': _keep.append(o); continue
        ms = [s_.material for s_ in o.material_slots]; fl = [bool(_fam(m)) for m in ms]
        if not any(fl) and not (_gi.get(o.name) and all(_gi[o.name])): _keep.append(o); continue
        if o.name in _gi:
            if all(_gi[o.name]) and (all(fl) or not len(o.data.polygons)): _drop += 1
            else: _keep.append(o); print('UX fammat gn kept', o.name, flush=True)
            continue
        if all(fl): _drop += 1; continue
        _mix.append((o, fl))
    _new = [(o, fl, bpy.data.meshes.new_from_object(o.evaluated_get(_dg1), preserve_all_data_layers=True, depsgraph=_dg1)) for o, fl in _mix]
    for o, fl, me_ in _new:
        b_ = _bm.new(); b_.from_mesh(me_); _bm.ops.delete(b_, geom=[f for f in b_.faces if fl[min(f.material_index, len(fl) - 1)]], context='FACES'); n_ = len(b_.faces); b_.to_mesh(me_); b_.free()
        if n_ == 0: _drop += 1; continue
        o.modifiers.clear(); o.data = me_; _keep.append(o)
    print('UX fammat dropped', _drop, 'mixed', len(_mix), 'vis', len(vis), '->', len(_keep), flush=True); vis = _keep
print('UX visible', len(vis), flush=True)
for o in sc.objects:
    if o.type not in ('LIGHT', 'CAMERA'): o.hide_viewport = True; o.hide_render = True
bpy.context.view_layer.update(); print('UX hidden all', f'{time.time() - t0:.0f}s', flush=True)
layout = {'prototypes': [], 'instances': [], 'cells': [], 'cameras': [], 'notes': []}

# ---------------------------------------------------------------- 1) 原型
users = collections.defaultdict(list)
for o in vis:
    if o.type == 'MESH' and not any(md.type in ('NODES',) for md in o.modifiers): users[o.data.name].append(o)
protos = {k: v for k, v in users.items() if len(v) >= 3}
proto_objs = {o.name for v in protos.values() for o in v}

# 12/19 瓦片屋頂：瓦片是幾何節點 instance（每頂約 3000 片 × 384 面），整個實體化會吃到 80 GB。
# 改成每種瓦片先減到約 36 面，再照 instance 的位置一片片排回去 → 每頂約 10 萬面。
GN_SET = set(); _TILE = {}
for o in vis:
    if o.type == 'MESH' and o.name not in proto_objs and any(md.type == 'NODES' for md in o.modifiers) and ('Roof' in o.name or o.name.endswith(('_Tiles', '_Cap'))):
        show([o]); n_ = 0; t_ = 0
        for ins in dg.object_instances:
            if ins.is_instance and ins.parent and ins.parent.original == o:
                n_ += 1; t_ += ntri(ins.object.data)
        if n_: GN_SET.add(o.name); GN_T[o.name] = (1.0, max(t_ // 10, CAP_UNIQUE + 1))   # 一律走 big
show([])
print('UX gn tile roofs', len(GN_SET), sorted(GN_SET), flush=True)

def tile_bm(me, key, tgt=36):
    """同一種瓦片減面後的 bmesh（快取）。"""
    if key in _TILE: return _TILE[key]
    tmp = bpy.data.objects.new('UXtile', me); sc.collection.objects.link(tmp)
    d_ = tmp.modifiers.new('d', 'DECIMATE'); d_.ratio = min(1, tgt / max(1, ntri(me)))
    bpy.context.view_layer.update(); ev = tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()); m2 = ev.to_mesh()
    bm_ = bmesh.new(); bm_.from_mesh(m2); ev.to_mesh_clear()
    mats_ = list(me.materials)
    bpy.data.objects.remove(tmp)
    _TILE[key] = (bm_, mats_); return _TILE[key]

def roof_mesh(o, name):
    show([o]); bm_all = bmesh.new(); mats = []; mix = {}
    rows = []; _cp = {}   # instance 的網格是暫時的，迴圈外不能再用 → 迴圈裡先複製一份
    for ins in dg.object_instances:
        if ins.is_instance and ins.parent and ins.parent.original == o:
            k = ins.object.data.name
            rows.append((k, ins.matrix_world.copy()))
    # 迴圈結束後才動資料（迴圈中新增網格會讓之後的更新當機）；用原始網格
    for k in {r[0] for r in rows}:
        if k not in _TILE and bpy.data.meshes.get(k):
            m_ = bpy.data.meshes[k].copy(); tile_bm(m_, k); bpy.data.meshes.remove(m_)
    ev = o.evaluated_get(dg); base = ev.to_mesh()
    if base and base.polygons:
        tb = bmesh.new(); tb.from_mesh(base); tb.transform(o.matrix_world)
        for m_ in base.materials:
            m_ = m_.original if m_ else None   # 算出來的網格上是暫時的材質複本 → 換回原始材質
            if (m_.name if m_ else '') not in mix: mix[m_.name if m_ else ''] = len(mats); mats.append(m_)
        tmp = bpy.data.meshes.new('t'); tb.to_mesh(tmp); tb.free(); bm_all.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    ev.to_mesh_clear()
    for k, mw in rows:
        if k not in _TILE: continue
        bm_, ml = _TILE[k]
        idx = []
        for m_ in (ml or [None]):
            k = m_.name if m_ else ''
            if k not in mix: mix[k] = len(mats); mats.append(m_)
            idx.append(mix[k])
        tb = bm_.copy(); tb.transform(mw)
        if mw.determinant() < 0: bmesh.ops.reverse_faces(tb, faces=tb.faces)
        for f in tb.faces: f.material_index = idx[min(f.material_index, len(idx) - 1)]
        tmp = bpy.data.meshes.new('t'); tb.to_mesh(tmp); tb.free(); bm_all.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    me = bpy.data.meshes.new(name); bm_all.to_mesh(me); bm_all.free()
    for u in list(me.uv_layers)[1:]: me.uv_layers.remove(u)
    if not me.uv_layers: me.uv_layers.new(name='UVMap')
    me.uv_layers[0].name = 'UVMap'
    for m_ in mats: me.materials.append(m_)
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); show([])
    print('UX roof', o.name, len(rows), ntri(me), flush=True)
    return ob
if 'noproto' not in AV:
    for pi, (mname, us) in enumerate(sorted(protos.items(), key=lambda kv: -len(kv[1]))):
        nm = 'A1P_' + safe(mname)
        if ONLY_ and not any(k in nm for k in ONLY_): continue
        if (os.path.exists(os.path.join(OUT, nm + '.fbx')) or os.path.exists(os.path.join(OUT, nm + '_m0.fbx'))) and 'redo' not in AV:   # 中斷後接著做
            layout['prototypes'].append({'name': nm, 'skip': 1}); continue
        src = us[0]; inv = src.matrix_world.inverted()
        if is_leafy_obj(src):
            for k, rec in enumerate(export_leafy([src], nm, (.15, .04), base_inv=inv)):
                rec.update({'name': f'{nm}_m{k}', 'count': len(us)}); layout['prototypes'].append(rec)
                for u in us:
                    p, r, s_ = to_unity(u.matrix_world); layout['instances'].append({'proto': rec['name'], 'pos': p, 'rot': r, 'scl': s_})
            print('UX proto leafy', pi, nm, len(us), f'{time.time() - t0:.0f}s', flush=True); continue
        ob = realize([src], nm, base_inv=inv)
        reduce_to(ob, CAP_PROTO)
        ar, t = area_tri(src); sparse = t and ar / t > SPARSE
        rec = {'name': nm, 'count': len(us), 'tris': ntri(ob.data)}
        if sparse:
            fn = nm + '_Albedo.png'; bake_tex(ob, [src], tex_size(ar, True) // 2, os.path.join(OUT, fn)); rec['albedo'] = fn
        else: bake_vcol(ob, [src])
        rec['lods'] = lods_of(ob, nm, (.15, .04)); rec['fbx'] = rec['lods'][0]
        drop(ob); layout['prototypes'].append(rec)
        for u in us:
            p, r, s_ = to_unity(u.matrix_world); layout['instances'].append({'proto': nm, 'pos': p, 'rot': r, 'scl': s_})
        print('UX proto', pi, nm, len(us), rec['tris'], 'tex' if sparse else 'vcol', f'{time.time() - t0:.0f}s', flush=True)

# ---------------------------------------------------------------- 2) 每 50 m 一格
def split_huge(o):
    """跨好幾格的大片地面（整片地、路面、廣場石板）按 50 m 切開，各自放進自己那格：
    原本整片地擠在一格的貼圖裡，只用到很小一塊，地面很糊。回傳切好的新物件（先藏起來）。"""
    show([o]); ev = o.evaluated_get(dg)
    try: m = ev.to_mesh()
    except Exception: return [o]
    if not m or not m.polygons: ev.to_mesh_clear(); return [o]
    ra = next((u for u in m.uv_layers if u.active_render), None)
    for u in list(m.uv_layers):
        if u != ra: m.uv_layers.remove(u)
    if ra: ra.name = 'UVMap'
    rc = m.color_attributes[m.color_attributes.render_color_index].name if m.color_attributes and m.color_attributes.render_color_index >= 0 else None
    bm0 = bmesh.new(); bm0.from_mesh(m); ev.to_mesh_clear(); bm0.transform(o.matrix_world)
    if o.matrix_world.determinant() < 0: bmesh.ops.reverse_faces(bm0, faces=bm0.faces)
    keys = {}
    for f in bm0.faces:
        c = f.calc_center_median(); keys.setdefault((math.floor(c.x / CELL), math.floor(c.y / CELL)), []).append(f.index)
    out = []
    for k, idx in keys.items():
        bm_ = bm0.copy(); bm_.faces.ensure_lookup_table(); keep = set(idx)
        bmesh.ops.delete(bm_, geom=[f for f in bm_.faces if f.index not in keep], context='FACES')
        me_ = bpy.data.meshes.new(f'{o.name}_{k[0]}_{k[1]}'); bm_.to_mesh(me_); bm_.free()
        for s_ in o.material_slots: me_.materials.append(s_.material)
        if rc and me_.color_attributes.get(rc):
            d = me_.color_attributes; ix = list(d).index(d[rc]); d.active_color_index = ix; d.render_color_index = ix
        p_ = bpy.data.objects.new(me_.name, me_); sc.collection.objects.link(p_); p_.hide_viewport = True; p_.hide_render = True; out.append(p_)
    bm0.free(); show([]); print('UX split', o.name, len(out), flush=True)
    return out


def huge(o):
    if o.type != 'MESH' or is_water_obj(o) or is_leafy_obj(o): return False
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    d = max(max(v.x for v in bb) - min(v.x for v in bb), max(v.y for v in bb) - min(v.y for v in bb))
    return CELL * 1.2 < d < 600


# 12/19 地上撒的東西（草、落葉、路面碎石、溪石、岸石、稻子）：幾何節點 instance，原本整個漏掉。
#   每種先減到幾十面，依 50 m 一格合併，顏色烘進頂點色。旗標 scatter（搭配 nocell noproto）。
if 'scatter' in AV:
    def _tgt(k):
        if k.startswith('V_Rice'): return 60
        h = k[:1]; return {'r': 12, 'c': 12, 'b': 80, 'p': 60, 'l': 60}.get(h, 60)
    SC_OBJ = [o for o in vis if o.type == 'MESH' and o.name not in proto_objs and o.name not in GN_SET and o.name != 'V_Hills' and any(md.type == 'NODES' for md in o.modifiers)]
    buck = collections.defaultdict(list); nrow = 0
    for o in SC_OBJ:
        show([o]); rows = []
        for ins in dg.object_instances:
            if ins.is_instance and ins.parent and ins.parent.original == o: rows.append((ins.object.data.name, ins.matrix_world.copy()))
        show([])
        for k in {r[0] for r in rows}:
            if k not in _TILE and bpy.data.meshes.get(k):
                m_ = bpy.data.meshes[k].copy(); tile_bm(m_, k, _tgt(k)); bpy.data.meshes.remove(m_)
        for k, mw in rows:
            t_ = mw.translation; buck[(math.floor(t_.x / CELL), math.floor(t_.y / CELL))].append((k, mw))
        nrow += len(rows); print('UX scatter src', o.name, len(rows), flush=True)
    print('UX scatter cells', len(buck), nrow, flush=True)
    import numpy as np
    KD = {}   # 每種減面後的網格 → numpy 陣列（一次算整格，bmesh 一個個加會越來越慢）
    for k, (bm_, ml) in _TILE.items():
        m2 = bpy.data.meshes.new('kd'); bm_.to_mesh(m2)
        nv = len(m2.vertices); nl = len(m2.loops); nf = len(m2.polygons)
        V = np.empty(nv * 3, np.float32); m2.vertices.foreach_get('co', V)
        LV = np.empty(nl, np.int32); m2.loops.foreach_get('vertex_index', LV)
        LS = np.empty(nf, np.int32); m2.polygons.foreach_get('loop_start', LS)
        MI = np.empty(nf, np.int32); m2.polygons.foreach_get('material_index', MI)
        UV = np.zeros(nl * 2, np.float32)
        if m2.uv_layers: m2.uv_layers[0].data.foreach_get('uv', UV)
        AT = {}   # 材質會讀的屬性（草的 Tint、石頭的 tv）也要帶過去，不然烘出來是黑的
        for at in m2.attributes:
            if at.name.startswith('.') or at.name in ('position', 'sharp_face', 'material_index', 'UVMap') or at.domain not in ('POINT', 'CORNER', 'FACE'): continue
            fld = {'FLOAT': 'value', 'INT': 'value', 'FLOAT_COLOR': 'color', 'BYTE_COLOR': 'color', 'FLOAT_VECTOR': 'vector', 'FLOAT2': 'vector'}.get(at.data_type)
            if not fld: continue
            w = {'value': 1, 'color': 4, 'vector': 3 if at.data_type == 'FLOAT_VECTOR' else 2}[fld]
            a_ = np.empty(len(at.data) * w, np.int32 if at.data_type == 'INT' else np.float32); at.data.foreach_get(fld, a_)
            AT[at.name] = (at.domain, at.data_type, fld, a_.reshape(len(at.data), w))
        KD[k] = (V.reshape(-1, 3), LV, LS, MI, UV.reshape(-1, 2), ml, AT); bpy.data.meshes.remove(m2)
    for key, rows in sorted(buck.items()):
        ck = f'{key[0]}_{key[1]}'; nm = f'A1S_{ck}'
        if ONLY_ and ck not in ONLY_: continue
        mats = []; mix = {}; byk = collections.defaultdict(list)
        for k, mw in rows:
            if k in KD: byk[k].append(mw)
        Vs = []; LVs = []; LSs = []; MIs = []; UVs = []; ATs = collections.defaultdict(list); vo = 0; lo = 0
        for k, mws in byk.items():
            V, LV, LS, MI, UV, ml, AT = KD[k]; idx = []
            for m_ in (ml or [None]):
                kk = m_.name if m_ else ''
                if kk not in mix: mix[kk] = len(mats); mats.append(m_)
                idx.append(mix[kk])
            idx = np.array(idx, np.int32); M = np.array([np.array(m) for m in mws], np.float32)   # (n,4,4)
            n = len(mws); nv = len(V); nl = len(LV)
            W = np.einsum('kij,vj->kvi', M[:, :3, :3], V) + M[:, None, :3, 3]
            Vs.append(W.reshape(-1, 3))
            LVs.append((LV[None, :] + (vo + np.arange(n) * nv)[:, None]).reshape(-1))
            LSs.append((LS[None, :] + (lo + np.arange(n) * nl)[:, None]).reshape(-1))
            MIs.append(np.tile(idx[np.minimum(MI, len(idx) - 1)], n)); UVs.append(np.tile(UV, (n, 1)))
            for an, (dom, dt, fld, arr) in AT.items(): ATs[(an, dom, dt, fld)].append((vo, lo, sum(len(x) for x in MIs) - n * len(MI), np.tile(arr, (n, 1))))
            vo += n * nv; lo += n * nl
        if not Vs: continue
        V = np.concatenate(Vs); LV = np.concatenate(LVs); LS = np.concatenate(LSs); MI = np.concatenate(MIs); UV = np.concatenate(UVs)
        me = bpy.data.meshes.new(nm)
        me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel())
        me.loops.add(len(LV)); me.loops.foreach_set('vertex_index', LV)
        me.polygons.add(len(LS)); me.polygons.foreach_set('loop_start', LS)
        me.update(calc_edges=True)
        me.polygons.foreach_set('material_index', MI)
        uvl = me.uv_layers.new(name='UVMap'); uvl.data.foreach_set('uv', UV.ravel())
        for m_ in mats: me.materials.append(m_)
        for (an, dom, dt, fld), parts in ATs.items():
            tot = {'POINT': len(V), 'CORNER': len(LV), 'FACE': len(LS)}[dom]
            full = np.zeros((tot, parts[0][3].shape[1]), parts[0][3].dtype)
            if fld == 'color': full[:] = 1
            for vo_, lo_, fo_, arr in parts:
                st = {'POINT': vo_, 'CORNER': lo_, 'FACE': fo_}[dom]; full[st:st + len(arr)] = arr
            na = me.attributes.new(an, dt, dom); na.data.foreach_set(fld, full.ravel())
        me.validate(); me.update()
        ob = bpy.data.objects.new(nm, me); sc.collection.objects.link(ob)
        t_ = ntri(me); reduce_to(ob, CAP_CELL['d']); bake_vcol(ob, [ob])
        rec = {'fbx': nm + '.fbx', 'objects': len(rows), 'tris': ntri(ob.data), 'from': t_, 'cell': ck}
        rec['lods'] = lods_of(ob, nm, (.25, .06)); drop(ob); layout['cells'].append(rec)
        print('UX scatter cell', nm, len(rows), rec['tris'], f'{time.time() - t0:.0f}s', flush=True)

if 'nocell' not in AV:
    cells = collections.defaultdict(lambda: {'d': [], 's': [], 't': [], 'a': [], 'big': [], 'w': [], 'i': []})
    vis2 = []
    for o in vis:
        if o.name not in proto_objs and huge(o): vis2 += split_huge(o)
        else: vis2.append(o)
    for o in vis2:
        if o.name in proto_objs: continue
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; c = sum(bb, Vector()) / 8
        key = (math.floor(c.x / CELL), math.floor(c.y / CELL))
        ar, t = area_tri(o) if o.type == 'MESH' else (0, 1000)
        lim = next((v for k, v in CAP_SPECIAL.items() if o.name.startswith(k)), CAP_UNIQUE)
        if o.type == 'MESH' and is_water_obj(o): cells[key]['w'].append(o)
        elif o.type == 'MESH' and is_leafy_obj(o): cells[key]['a'].append(o)
        elif t > lim: cells[key]['big'].append((o, lim))
        elif PEROBJ and o.type == 'MESH' and img_direct_obj(o): cells[key]['i'].append(o)
        elif PEROBJ: cells[key]['d' if (is_veg(o) or not (t and ar / t > SPARSE)) else 't'].append(o)
        elif TEX2: cells[key]['d' if is_veg(o) else 't'].append(o)
        else: cells[key]['s' if t and ar / t > SPARSE else 'd'].append(o)
    print('UX cells', len(cells), f'{time.time() - t0:.0f}s', flush=True)
    for key, g in sorted(cells.items()):
        ck = f'{key[0]}_{key[1]}'
        if ONLY_ and ck not in ONLY_: continue
        near = math.hypot((key[0] + .5) * CELL, (key[1] + .5) * CELL + 40) < 120
        if 'gnonly' in AV:
            if not any(o.name in GN_SET for o in g['d'] + g['s'] + [x for x, _ in g['big']]): continue
            g = {'d': g['d'], 's': g['s'], 't': g['t'], 'a': [], 'w': [], 'big': [(x, l_) for x, l_ in g['big'] if x.name in GN_SET]}
        for kind in ('d', 's'):
            objs = g[kind]
            if not objs: continue
            nm = f'A1C_{ck}_{kind}'
            if os.path.exists(os.path.join(OUT, nm + '.fbx')) and 'redo' not in AV: layout['cells'].append({'fbx': nm + '.fbx', 'skip': 1, 'cell': ck}); continue
            ob = realize(objs, nm); t_ = ntri(ob.data); reduce_to(ob, CAP_CELL[kind]); rec = {'fbx': nm + '.fbx', 'objects': len(objs), 'tris': ntri(ob.data), 'from': t_, 'cell': ck}
            if kind == 's':
                ar = sum(area_tri(o)[0] for o in objs); fn = nm + '_Albedo.png'; rec['albedo'] = fn
                bake_tex(ob, objs, tex_size(ar, near), os.path.join(OUT, fn))
            else: bake_vcol(ob, objs)
            rec['lods'] = lods_of(ob, nm, (.25, .06)); drop(ob); layout['cells'].append(rec)
            print('UX cell', nm, len(objs), rec['tris'], f'{time.time() - t0:.0f}s', flush=True)
        if PEROBJ and g['i']:
            for r_ in imgdirect_export(g['i'], f'A1C_{ck}_i', ck): layout['cells'].append(r_)
        if PEROBJ and g['t']:
            for r_ in tiles_export(g['t'], f'A1C_{ck}_p', dens_of(key), ck): layout['cells'].append(r_)
            g['t'] = []
        if g['t']:
            nm = f'A1C_{ck}_t'
            if os.path.exists(os.path.join(OUT, nm + '_0.fbx')) and 'redo' not in AV: layout['cells'].append({'fbx': nm + '_0.fbx', 'skip': 1, 'cell': ck})
            else:
                ob = realize(g['t'], nm); t_ = ntri(ob.data); reduce_to(ob, 2500000 if dens_of(key) >= 96 else 1000000)
                for r_ in tex2_export(ob, nm, dens_of(key), ck, len(g['t']), t_): layout['cells'].append(r_)
                drop(ob)
        if g['w']:
            nm = f'A1C_{ck}_w'
            if not (os.path.exists(os.path.join(OUT, nm + '.fbx')) and 'redo' not in AV):
                ob = realize(g['w'], nm)
                for c_ in list(ob.data.color_attributes): ob.data.color_attributes.remove(c_)
                export_fbx(ob, os.path.join(OUT, nm + '.fbx')); layout['cells'].append({'fbx': nm + '.fbx', 'lods': [nm + '.fbx'], 'water': 1, 'tris': ntri(ob.data), 'objects': len(g['w']), 'cell': ck}); drop(ob)
                print('UX cell water', nm, [o.name for o in g['w']], f'{time.time() - t0:.0f}s', flush=True)
            else: layout['cells'].append({'fbx': nm + '.fbx', 'skip': 1})
        if g['a']:
            nm = f'A1C_{ck}_a'
            if not (os.path.exists(os.path.join(OUT, nm + '_m0.fbx')) and 'redo' not in AV):
                for rec in export_leafy(g['a'], nm, (.25, .06)): rec['cell'] = ck; layout['cells'].append(rec)
                print('UX cell leafy', nm, len(g['a']), f'{time.time() - t0:.0f}s', flush=True)
        for o, lim in g['big']:
            nm = 'A1B_' + safe(o.name)
            if os.path.exists(os.path.join(OUT, nm + '.fbx')) and 'redo' not in AV: layout['cells'].append({'fbx': nm + '.fbx', 'skip': 1, 'cell': ck}); continue
            if 'skiphuge' in AV and o.dimensions.length > 300: print('UX skip huge', o.name, flush=True); continue   # 12/20 他說後面的山不用管：大地形留 Unity 舊版
            if PEROBJ and o.type == 'MESH' and img_direct_obj(o):
                for r_ in imgdirect_export([o], nm + '_i', ck): layout['cells'].append(r_)
                continue
            _ar, _t = area_tri(o); _dense = not (_t and _ar / _t > SPARSE) and _ar < 60   # 12/22：大片石板路雖然面多，但面積大 → 還是烘貼圖
            if TEX2 and o.name not in GN_SET and not is_veg(o) and not o.name.startswith('CrownLeaves') and not (PEROBJ and _dense):
                if os.path.exists(os.path.join(OUT, nm + '_0.fbx')) and 'redo' not in AV: layout['cells'].append({'fbx': nm + '_0.fbx', 'skip': 1, 'cell': ck}); continue
                ob = realize([o], nm); t_ = ntri(ob.data); reduce_to(ob, max(lim, 400000))
                dg_ = o.dimensions.length; d_ = dens_of(key) if dg_ < 120 else min(dens_of(key), 40 if dg_ < 300 else 16)   # 12/20：大物件（山、整片地）用它自己的大小決定密度
                for r_ in tex2_export(ob, nm, d_, ck, 1, t_): layout['cells'].append(r_)
                drop(ob); continue
            ob = roof_mesh(o, nm) if o.name in GN_SET else realize([o], nm); t_ = ntri(ob.data); reduce_to(ob, lim)
            ar, t = area_tri(o); rec = {'fbx': nm + '.fbx', 'objects': 1, 'tris': ntri(ob.data), 'decimatedFrom': t_, 'cell': ck}
            if t and ar / t > SPARSE and not o.name.startswith('CrownLeaves'):
                fn = nm + '_Albedo.png'; bake_tex(ob, [o], tex_size(ar, near), os.path.join(OUT, fn)); rec['albedo'] = fn
            else: bake_vcol(ob, [ob] if o.name in GN_SET else [o])
            rec['lods'] = lods_of(ob, nm, (.2, .05)); drop(ob); layout['cells'].append(rec)
            print('UX big', nm, t_, '->', rec['tris'], f'{time.time() - t0:.0f}s', flush=True)

# ---------------------------------------------------------------- 3) 鏡頭、太陽、天空
for k, (loc, tg, lens) in SHOTS.items():
    if not k.startswith('D_'): continue
    ul = C @ Vector(loc).to_4d(); ut = C @ Vector(tg).to_4d()
    vfov = 2 * math.degrees(math.atan((36 * 900 / 1600) / 2 / lens))
    layout['cameras'].append({'name': k[2:], 'pos': [ul.x, ul.y, ul.z], 'target': [ut.x, ut.y, ut.z], 'vfov': vfov})
sun = next((o for o in sc.objects if o.type == 'LIGHT' and o.data.type == 'SUN' and not o.hide_render), None)
if sun:
    d = sun.matrix_world.to_3x3() @ Vector((0, 0, -1)); layout['sunDir'] = [d.x, d.z, d.y]
    layout['sunColour'] = list(sun.data.color); layout['sunEnergy'] = sun.data.energy
    print('UX sun', sun.name, [round(v, 3) for v in d], sun.data.energy, flush=True)
layout['fogColour'] = [.70, .78, .86]; layout['skyColour'] = [.52, .68, .88]
layout['notes'].append('A1 v1: vertex colour for dense meshes, baked albedo atlas for sparse ones; AirFog removed before bake; volumes (smoke, fog) not exported')
def rec_from_files(fbx, ck):
    """12/19：中斷後重跑，已經做好的檔案在舊清單裡沒有紀錄 → 從檔案重建。"""
    ex = lambda f: os.path.exists(os.path.join(OUT, f))
    bases = [fbx[:-4]]
    if fbx.endswith('_0.fbx'):
        b0 = fbx[:-6]; bases = []; k = 0
        while ex(f'{b0}_{k}.fbx'): bases.append(f'{b0}_{k}'); k += 1
    out = []
    for b_ in bases:
        r = {'fbx': b_ + '.fbx', 'cell': ck, 'lods': [b_ + '.fbx'] + [f'{b_}_LOD{i}.fbx' for i in (1, 2) if ex(f'{b_}_LOD{i}.fbx')]}
        for ext in ('jpg', 'png'):
            if ex(f'{b_}_Albedo.{ext}'): r['albedo'] = f'{b_}_Albedo.{ext}'; break
        if ex(b_ + '_Normal.jpg'): r['normal'] = b_ + '_Normal.jpg'
        out.append(r)
    return out


old = os.path.join(OUT, 'A1_layout.json')
layout_skips = [r for r in layout['cells'] if r.get('skip')]
if os.path.exists(old) and 'fresh' not in AV:   # 分段跑、中斷後接著做：合併進舊的
    prev = json.load(open(old, encoding='utf-8'))
    for k in ('prototypes', 'cells'):
        mine = {r.get('name', r.get('fbx')) for r in layout[k] if not r.get('skip')}
        layout[k] = [r for r in prev.get(k, []) if r.get('name', r.get('fbx')) not in mine] + [r for r in layout[k] if not r.get('skip')]
    have = {r.get('fbx') for r in layout['cells']}; nre = 0
    for r in [r for r in layout_skips if r.get('fbx') not in have]:
        for r2 in rec_from_files(r['fbx'], r.get('cell')):
            if r2['fbx'] not in have: layout['cells'].append(r2); have.add(r2['fbx']); nre += 1
    print('UX rebuilt', nre, 'records from files', flush=True)
    mine = {r['name'] for r in layout['prototypes']}
    newp = {i['proto'] for i in layout['instances']}
    layout['instances'] = [i for i in prev.get('instances', []) if i['proto'] not in newp] + layout['instances']
else:
    for k in ('prototypes', 'cells'): layout[k] = [r for r in layout[k] if not r.get('skip')]
json.dump(layout, open(old, 'w', encoding='utf-8'))
print('UX DONE', len(layout['prototypes']), 'protos', len(layout['instances']), 'inst', len(layout['cells']), 'cells', f'{time.time() - t0:.0f}s', flush=True)
