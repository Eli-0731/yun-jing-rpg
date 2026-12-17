"""QN02c 驗收與對照圖產生器：
1. 乾淨場景重新匯入 .glb 與 .fbx，驗證尺寸、原點 z=0、各 LOD 三角面數、材質與貼圖。
2. 同角度渲染：
   - 烘焙後 GLB 特寫（與烘前 v3 特寫並排：QN02c_pre_vs_post_bake.png）
   - 同角度 LOD0（含 Detail_*）vs LOD1（隱藏 Detail_*）並排（QN02c_lod0_vs_lod1.png）
   - 三輪打磨對照圖 v1 -> v2 -> v3 + 參考圖（QN02c_polish_v1_v2_v3.png）

用法：
  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn02c_verify.py
"""
from pathlib import Path
import math
import json
import bpy
import os as _qos, sys as _qsys
_qsys.path.insert(0, _qos.path.dirname(_qos.path.abspath(__file__)))
import qn_gpu   # 12-15：Cycles 用顯示卡
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
EXP_ROOT = ROOT / 'art/exports/qingxi-interiors-c/QN02c'
PREV = ROOT / 'art/previews/qingxi-interiors-c/QN02c'
REF = ROOT / 'art/references/QN02c'


def inspect_import(filepath, fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt == 'glb':
        bpy.ops.import_scene.gltf(filepath=str(filepath))
    else:
        bpy.ops.import_scene.fbx(filepath=str(filepath))
    bpy.context.view_layer.update()
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    lod0 = [o for o in meshes if '_LOD0' in o.name]
    lod1 = [o for o in meshes if '_LOD1' in o.name]
    lod2 = [o for o in meshes if '_LOD2' in o.name]
    cols = [o for o in meshes if 'Collision' in o.name]

    def tris(objs):
        tot = 0
        for o in objs:
            o.data.calc_loop_triangles()
            tot += len(o.data.loop_triangles)
        return tot

    pts = [o.matrix_world @ Vector(c) for o in lod0 for c in o.bound_box]
    bmin = [round(min(p[i] for p in pts), 4) for i in range(3)]
    bmax = [round(max(p[i] for p in pts), 4) for i in range(3)]
    dims = [round(bmax[i] - bmin[i], 4) for i in range(3)]
    mats = sorted({m.name for o in lod0 for m in o.data.materials if m})
    return {
        'file': filepath.name,
        'format': fmt,
        'dims_m': dims,
        'bounds_min_m': bmin,
        'bounds_max_m': bmax,
        'tris_lod0': tris(lod0),
        'tris_lod1': tris(lod1),
        'tris_lod2': tris(lod2),
        'lod1_ratio': round(tris(lod1) / max(1, tris(lod0)), 3),
        'lod2_ratio': round(tris(lod2) / max(1, tris(lod0)), 3),
        'collision_objects': [o.name for o in cols],
        'collision_tris': tris(cols),
        'materials': mats,
        'object_count': len(meshes),
    }


def setup_render_scene(glb_straight, glb_return, show_mode='LOD0_ALL'):
    """建立與 render_item.py 相同日光設定的驗證場景（直段＋轉角段於 (0.90, 0.90, 0) 旋轉 +90° 組裝）。
    show_mode: 'LOD0_ALL' | 'LOD1_NODETAIL'"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=str(glb_straight))
    before = set(sc.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_return))
    ret_objs = [o for o in sc.objects if o not in before]
    for o in ret_objs:
        if o.parent is None:
            o.rotation_mode = 'XYZ'
            o.location = (0.90, 0.90, 0.0)
            o.rotation_euler = (0.0, 0.0, math.pi / 2)
    for o in list(sc.objects):
        if o.type != 'MESH':
            continue
        nm = o.name
        keep = False
        if show_mode == 'LOD0_ALL':
            keep = ('_LOD0' in nm)
        elif show_mode == 'LOD1_NODETAIL':
            keep = ('_LOD1' in nm) and (not nm.startswith('Detail_'))
        if not keep:
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update()

    # 同 render_item.py 光照與地面
    def simple(n, col):
        m = bpy.data.materials.new(n)
        m.use_nodes = True
        b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (*col, 1.0)
        b.inputs['Roughness'].default_value = 0.95
        return m

    bpy.ops.mesh.primitive_plane_add(size=400)
    bpy.context.object.data.materials.append(simple('G', (0.22, 0.19, 0.14)))

    sc.render.engine = 'CYCLES'
    qn_gpu.use_gpu(sc)
    sc.cycles.samples = 64
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'AgX'

    w = bpy.data.worlds.new('W')
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.62, 0.74, 0.9, 1.0)
    bg.inputs[1].default_value = 0.75

    s = bpy.data.lights.new('Sun', 'SUN')
    s.energy = 5.0
    s.angle = 0.02
    s.color = (1.0, 0.95, 0.86)
    so = bpy.data.objects.new('Sun', s)
    so.rotation_euler = (math.radians(48), math.radians(8), math.radians(-38))
    sc.collection.objects.link(so)

    cd = bpy.data.cameras.new('C')
    co = bpy.data.objects.new('C', cd)
    sc.collection.objects.link(co)
    sc.camera = co
    return sc, co, cd


def render_cam(sc, co, cd, center, S, az, el, k, lens, out_path, res=(1536, 1024)):
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    co.location = center + d * S * k
    co.location.z = max(co.location.z, 0.12)
    cd.lens = lens
    cd.clip_start = 0.01
    co.rotation_euler = (center - co.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)


def load_rgb_resized(path, target_w, target_h):
    im = bpy.data.images.load(str(path), check_existing=False)
    im.scale(target_w, target_h)
    arr = np.array(im.pixels[:], dtype=np.float32).reshape(target_h, target_w, 4)
    bpy.data.images.remove(im)
    return arr


def save_grid(panels, cols, cell_w, cell_h, out_path, gap=12):
    rows = (len(panels) + cols - 1) // cols
    W = cols * cell_w + (cols - 1) * gap
    H = rows * cell_h + (rows - 1) * gap
    canvas = np.ones((H, W, 4), dtype=np.float32)
    canvas[:, :, :3] = 0.09
    for idx, p_path in enumerate(panels):
        r = idx // cols
        c = idx % cols
        arr = load_rgb_resized(p_path, cell_w, cell_h)
        # Blender 圖片 y=0 在底部，所以 r=0 放最上方
        y0 = (rows - 1 - r) * (cell_h + gap)
        x0 = c * (cell_w + gap)
        canvas[y0:y0 + cell_h, x0:x0 + cell_w, :] = arr
    out_im = bpy.data.images.new('_grid', width=W, height=H, alpha=False)
    out_im.pixels.foreach_set(canvas.ravel())
    out_im.filepath_raw = str(out_path)
    out_im.file_format = 'PNG'
    out_im.save()
    bpy.data.images.remove(out_im)
    print('SAVED GRID:', out_path, flush=True)


# 1. 乾淨重新匯入檢查（直段 + 轉角段 × .glb + .fbx）
reimport_report = []
for pkg in ('QN02c_Counter_Straight', 'QN02c_Counter_Return'):
    for fmt in ('glb', 'fbx'):
        p = EXP_ROOT / pkg / f'{pkg}.{fmt}'
        rep = inspect_import(p, fmt)
        reimport_report.append(rep)
        print('REIMPORT:', json.dumps(rep, ensure_ascii=False), flush=True)

(PREV / 'reimport_report.json').write_text(json.dumps(reimport_report, ensure_ascii=False, indent=2), encoding='utf-8')

# 2. 渲染烘焙後 GLB 特寫與側視（直段 + 轉角段依 (0.90, 0.90, 0) +90° 實景組裝）
glb_s = EXP_ROOT / 'QN02c_Counter_Straight/QN02c_Counter_Straight.glb'
glb_r = EXP_ROOT / 'QN02c_Counter_Return/QN02c_Counter_Return.glb'
sc, co, cd = setup_render_scene(glb_s, glb_r, show_mode='LOD0_ALL')
P = [o.matrix_world @ Vector(c) for o in sc.objects if o.type == 'MESH' and o.name != 'Plane' for c in o.bound_box]
mn = Vector([min(p[i] for p in P) for i in range(3)])
mx = Vector([max(p[i] for p in P) for i in range(3)])
ctr = (mn + mx) / 2.0
S = max((mx - mn).length, 0.3)

post_dir = PREV / 'post_bake'
post_dir.mkdir(parents=True, exist_ok=True)
render_cam(sc, co, cd, ctr, S, -18, 14, 0.62, 50, post_dir / 'QN02c_postbake_closeup.png', res=(1536, 1024))
# 額外拍一張 L 型轉角接縫特寫（同時檢視 Straight 與 Return 兩段在 y=0.30 接縫處的 2048 木紋清晰度與圓鼻無縫過渡）
render_cam(sc, co, cd, Vector((0.88, 0.30, 0.88)), 1.65, 38, 22, 0.72, 50, post_dir / 'QN02c_ljoin_closeup.png', res=(1280, 854))
render_cam(sc, co, cd, ctr, S, -42, 20, 1.75, 45, post_dir / 'QN02c_lod0_left.png', res=(1280, 854))

# 3. 渲染同角度 LOD1（隱藏所有 Detail_* 子物件）
sc1, co1, cd1 = setup_render_scene(glb_s, glb_r, show_mode='LOD1_NODETAIL')
render_cam(sc1, co1, cd1, ctr, S, -42, 20, 1.75, 45, post_dir / 'QN02c_lod1_nodetail_left.png', res=(1280, 854))

# 4. 拼出 3 張關鍵審查並排對照圖
# (a) 烘前 v3 特寫 vs 烘後 2048/1024 GLB 特寫
save_grid(
    [PREV / 'v3/QN02c_closeup.png', post_dir / 'QN02c_postbake_closeup.png'],
    cols=2, cell_w=960, cell_h=640,
    out_path=PREV / 'QN02c_pre_vs_post_bake.png',
)

# (b) 同角度 LOD0（含 Detail_*）vs LOD1（關閉 Detail_*）
save_grid(
    [post_dir / 'QN02c_lod0_left.png', post_dir / 'QN02c_lod1_nodetail_left.png'],
    cols=2, cell_w=960, cell_h=640,
    out_path=PREV / 'QN02c_lod0_vs_lod1.png',
)

# (c) 三輪打磨進度對照（左上參考圖、右上 v1、左下 v2、右下 v3）
save_grid(
    [REF / 'pharmacy-01.png', PREV / 'v1/QN02c_front.png', PREV / 'v2/QN02c_front.png', PREV / 'v3/QN02c_front.png'],
    cols=2, cell_w=960, cell_h=640,
    out_path=PREV / 'QN02c_polish_v1_v2_v3.png',
)
print('ALL QN02c VERIFY RENDERS & GRIDS DONE!', flush=True)
