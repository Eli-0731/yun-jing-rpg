"""QN02b 第二款：半面加開放層板百子櫃（Half Cabinet + Open Shelves, 2.40 × 2.20 × 0.45 m）。
共用 build_qn02b_common.py 鎖定之 QN02b 深暖褐舊木、舊銅拉環、無字素紙籤與乾藥材標準。
參考依據見 art/references/QN02b/prompt.txt（three-view-04.png + pharmacy-02.png + QN02c/pharmacy-01.png）。
執行：blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn02b_half.py
"""
from pathlib import Path
from random import Random
import math
import sys
import bpy
import os as _qos, sys as _qsys
_qsys.path.insert(0, _qos.path.dirname(_qos.path.abspath(__file__)))
import qn_gpu   # 12-15：Cycles 用顯示卡
import bmesh
from mathutils import Vector

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from build_qn02b_common import (
    ROOT,
    create_cabinet_wood_material,
    create_aged_brass_material,
    create_aged_paper_material,
    create_dried_herbs_material,
    hewn_plank,
    build_brass_pull_assembly,
    build_paper_label,
    build_drawer_herb_contents,
)


def _add_sag(obj, sag_m=0.0028, span_x=2.20):
    """替開放層板加入極細微受重中垂（2–3mm），避免完全筆直的 CG 平板感。"""
    me = obj.data
    half = span_x * 0.5
    for v in me.vertices:
        # 端點固定在立柱內（sag=0），跨距中段柔和下垂
        t = max(-1.0, min(1.0, v.co.x / half))
        # 三跨式微彎（左跨、中跨、右跨皆略下垂）
        sag = sag_m * (1.0 - t * t) * (0.65 + 0.35 * abs(math.sin(t * math.pi * 1.5)))
        v.co.z -= sag
    me.update()


def _build_spandrel_bracket(name, loc, mat, flip_x=1, seed=1):
    """傳統中式藥架角牙托木（倒角弧收角撐），置於開放層板頂橫枋轉角處。"""
    w, t, h = 0.088, 0.022, 0.082
    bm = bmesh.new()
    # L 形斜收角牙輪廓（原點在右上貼角處，往 -X*flip_x 與 -Z 伸出）
    pts_2d = [
        (0.0, 0.0),
        (-w, 0.0),
        (-w, -0.022),
        (-0.048, -0.028),
        (-0.026, -0.048),
        (-0.020, -h),
        (0.0, -h),
    ]
    if flip_x < 0:
        pts_2d = [(-x, z) for (x, z) in pts_2d][::-1]
    vf = [bm.verts.new((x, -t * 0.5, z)) for (x, z) in pts_2d]
    vb = [bm.verts.new((x, +t * 0.5, z)) for (x, z) in pts_2d]
    bm.faces.new(vf)
    bm.faces.new(vb[::-1])
    n = len(pts_2d)
    for i in range(n):
        i2 = (i + 1) % n
        bm.faces.new((vf[i], vb[i], vb[i2], vf[i2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    me.materials.append(mat)

    # WoodGrain UV 順 Z/X 方向
    rng = Random(seed)
    u0, v0 = rng.uniform(0.0, 3.0), rng.uniform(0.0, 3.0)
    uvl = me.uv_layers.new(name='WoodGrain')
    for f in me.polygons:
        for li in f.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uvl.data[li].uv = (u0 + co.x / 0.65, v0 + co.z / 0.65)

    n_v = len(me.vertices)
    for attr_n, val in (('tv', rng.uniform(0.2, 0.85)), ('wear', 0.65), ('grime', 0.15)):
        a = me.attributes.new(attr_n, 'FLOAT', 'POINT')
        a.data.foreach_set('value', [val] * n_v)

    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    return o


def build_qn02b_half(save_blend=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'

    mat_wood = create_cabinet_wood_material('M_QN02b_Wood_Proc')
    mat_brass = create_aged_brass_material('M_QN02b_Brass_Proc')
    mat_paper = create_aged_paper_material('M_QN02b_Paper_Proc')
    mat_herbs = create_dried_herbs_material('M_QN02b_Herbs_Proc')

    groups = {
        'body_wood': [],
        'body_brass': [],
        'body_paper': [],
        'open_drawers': {},
        'detail_herbs': [],
        'detail_pins': [],
    }

    seed_counter = [2100]

    def next_seed():
        seed_counter[0] += 1
        return seed_counter[0]

    # =========================================================================
    # 1. 主體外框（與 QN02b_Full 同家族榫卯與精準外包 2.40 × 0.45 × 2.20 m）
    # =========================================================================
    post_w = 0.076
    post_x = 1.136
    post_y = 0.172
    post_h = 2.200
    for sx in (-1, 1):
        for sy in (-1, 1):
            tag = ('L' if sx < 0 else 'R') + ('F' if sy < 0 else 'B')
            p = hewn_plank(
                f'Post_{tag}',
                (sx * post_x, sy * post_y, post_h * 0.5),
                (post_w, post_w, post_h),
                mat_wood,
                grain_axis=2,
                chamfer=0.0042,
                wear_amp=1.08,
                plane_wobble=0.0006,
                subdiv_len=0.16,
                seed=next_seed(),
                grime_floor=True,
            )
            groups['body_wood'].append(p)

    rail_h = 0.082
    rail_t = 0.056
    rail_zs = [('Bot', 0.136), ('Top', 2.119)]
    for rtag, rz in rail_zs:
        for sy in (-1, 1):
            ftag = 'F' if sy < 0 else 'B'
            r = hewn_plank(
                f'Rail_{rtag}_{ftag}',
                (0.0, sy * post_y, rz),
                (2.224, rail_t, rail_h),
                mat_wood,
                grain_axis=0,
                chamfer=0.0036,
                wear_amp=0.95 if sy < 0 else 0.60,
                plane_wobble=0.0005,
                subdiv_len=0.18,
                seed=next_seed(),
                grime_floor=(rtag == 'Bot'),
            )
            groups['body_wood'].append(r)
            for sx in (-1, 1):
                tenon_len = 0.044
                tenon_cx = sx * (1.200 - tenon_len * 0.5)
                tn = hewn_plank(
                    f'TenonX_{rtag}_{ftag}_{"L" if sx < 0 else "R"}',
                    (tenon_cx, sy * post_y, rz),
                    (tenon_len, 0.036, 0.038),
                    mat_wood,
                    grain_axis=0,
                    chamfer=0.0028,
                    wear_amp=1.15,
                    plane_wobble=0.0003,
                    subdiv_len=0.04,
                    seed=next_seed(),
                    grime_floor=(rtag == 'Bot'),
                )
                groups['body_wood'].append(tn)

        for sx in (-1, 1):
            stag = 'L' if sx < 0 else 'R'
            sr = hewn_plank(
                f'SideRail_{rtag}_{stag}',
                (sx * post_x, 0.0, rz),
                (rail_t, 0.296, rail_h - 0.005),  # 上下各退 2.5mm 零共面
                mat_wood,
                grain_axis=1,
                chamfer=0.0034,
                wear_amp=0.80,
                plane_wobble=0.0004,
                subdiv_len=0.12,
                seed=next_seed(),
                grime_floor=(rtag == 'Bot'),
            )
            groups['body_wood'].append(sr)
            for sy in (-1, 1):
                tenon_len = 0.032
                tenon_cy = sy * (0.225 - tenon_len * 0.5)
                tn = hewn_plank(
                    f'TenonY_{rtag}_{stag}_{"F" if sy < 0 else "B"}',
                    (sx * post_x, tenon_cy, rz),
                    (0.036, tenon_len, 0.038),
                    mat_wood,
                    grain_axis=1,
                    chamfer=0.0026,
                    wear_amp=1.10,
                    plane_wobble=0.0003,
                    subdiv_len=0.04,
                    seed=next_seed(),
                    grime_floor=(rtag == 'Bot'),
                )
                groups['body_wood'].append(tn)

    # 頂板（兩塊密接拼板）與底板
    for idx, (yc, yd) in enumerate(((-0.085, 0.168), (+0.085, 0.168))):
        tp = hewn_plank(
            f'TopDeck_{idx + 1}',
            (0.0, yc, 2.142),
            (2.220, yd, 0.028),
            mat_wood,
            grain_axis=0,
            chamfer=0.0022,
            wear_amp=0.72,
            plane_wobble=0.0005,
            subdiv_len=0.22,
            seed=next_seed(),
            grime_floor=False,
        )
        groups['body_wood'].append(tp)

    bp = hewn_plank(
        'BottomDeck',
        (0.0, -0.005, 0.158),
        (2.220, 0.340, 0.026),
        mat_wood,
        grain_axis=0,
        chamfer=0.0022,
        wear_amp=0.35,
        plane_wobble=0.0004,
        subdiv_len=0.24,
        seed=next_seed(),
        grime_floor=True,
    )
    groups['body_wood'].append(bp)

    # =========================================================================
    # 2. 纖薄內凹側板 + 10 塊寬度微差直拼背板（上半開放層板直接露出背板拼縫）
    # =========================================================================
    for sx in (-1, 1):
        stag = 'L' if sx < 0 else 'R'
        for idx, (yc, yd) in enumerate(((-0.072, 0.142), (+0.072, 0.142))):
            sp = hewn_plank(
                f'SidePanel_{stag}_{idx + 1}',
                (sx * 1.138, yc, 1.127),
                (0.024, yd, 1.920),
                mat_wood,
                grain_axis=2,
                chamfer=0.0024,
                wear_amp=0.62,
                plane_wobble=0.0005,
                subdiv_len=0.22,
                seed=next_seed(),
                grime_floor=True,
            )
            groups['body_wood'].append(sp)

    rng_back = Random(3028)
    raw_ws = [rng_back.uniform(0.195, 0.245) for _ in range(10)]
    scale_w = 2.212 / sum(raw_ws)
    plank_ws = [w * scale_w for w in raw_ws]
    cur_x = -1.106
    for i, pw in enumerate(plank_ws):
        cx = cur_x + pw * 0.5
        cur_x += pw
        y_jit = rng_back.uniform(-0.0012, 0.0012)
        bk = hewn_plank(
            f'BackPlank_{i + 1:02d}',
            (cx, 0.174 + y_jit, 1.127),
            (pw - 0.0018, 0.024, 1.922),
            mat_wood,
            grain_axis=2,
            chamfer=0.0028,
            wear_amp=0.75,
            plane_wobble=0.0006,
            subdiv_len=0.22,
            tv=rng_back.uniform(0.06, 0.98),
            seed=next_seed(),
            grime_floor=True,
        )
        groups['body_wood'].append(bk)

    # 藏於背板中線的防漏光襯條（零共面）
    inner_back = hewn_plank(
        'BackSeamLiner',
        (0.0, 0.174, 1.127),
        (2.192, 0.004, 1.904),
        mat_wood,
        grain_axis=0,
        chamfer=0.0008,
        wear_amp=0.1,
        plane_wobble=0.0,
        subdiv_len=0.55,
        tv=0.12,
        seed=next_seed(),
        grime_floor=True,
    )
    groups['body_wood'].append(inner_back)

    # =========================================================================
    # 3. 下半部：八欄三排小抽屜（24 格，與 Full 同抽屜高寬，2 格拉出一半）
    # =========================================================================
    bay_x0, bay_x1 = -1.098, 1.098
    bay_z0 = 0.177
    n_cols, n_rows = 8, 3
    col_w = (bay_x1 - bay_x0) / n_cols    # 0.2745 m
    row_h = 0.27157                       # 與 QN02b_Full 一致，並排擺放高度齊平
    waist_z_bot = bay_z0 + n_rows * row_h  # 0.9917 m

    shelf_y_front = -0.189
    shelf_y_back = 0.158
    shelf_d = shelf_y_back - shelf_y_front
    shelf_cy = (shelf_y_front + shelf_y_back) * 0.5

    # 下部抽屜格層板（底沿 + 兩層中層板；頂面由中腰檯面直接覆蓋）
    for r in range(n_rows):
        sz = bay_z0 + r * row_h + (0.006 if r == 0 else 0.0)
        sh = hewn_plank(
            f'DrawerShelf_{r:02d}',
            (0.0, shelf_cy, sz),
            (2.216, shelf_d, 0.015),
            mat_wood,
            grain_axis=0,
            chamfer=0.0022,
            wear_amp=0.85,
            plane_wobble=0.0003,
            subdiv_len=0.22,
            seed=next_seed(),
            grime_floor=(r == 0),
            wear_front_only=True,
        )
        groups['body_wood'].append(sh)

    # 下部 7 片中隔檔（前後皆與層板錯開 3–4mm -> 零共面）
    div_y_front = -0.185
    div_y_back = 0.154
    div_d = div_y_back - div_y_front
    div_cy = (div_y_front + div_y_back) * 0.5
    lower_h = waist_z_bot - bay_z0 + 0.016
    for c in range(1, n_cols):
        dx = bay_x0 + c * col_w
        dv = hewn_plank(
            f'DrawerDivider_{c:02d}',
            (dx, div_cy, (bay_z0 + waist_z_bot) * 0.5),
            (0.014, div_d, lower_h),
            mat_wood,
            grain_axis=2,
            chamfer=0.0020,
            wear_amp=0.80,
            plane_wobble=0.0003,
            subdiv_len=0.20,
            seed=next_seed(),
            grime_floor=True,
            wear_front_only=True,
        )
        groups['body_wood'].append(dv)

    # 兩格半開抽屜（上排左、下排右，節奏自然）
    open_spec = {
        (2, 1): (1, 0.152, 'slices'),
        (0, 5): (2, 0.138, 'leaves'),
    }

    rng_dr = Random(4412)
    face_w = col_w - 0.019
    face_h = row_h - 0.020
    face_t = 0.024

    for row in range(n_rows):
        for col in range(n_cols):
            cx = bay_x0 + (col + 0.5) * col_w
            cz = bay_z0 + (row + 0.5) * row_h
            shelf_top_z = (bay_z0 + row * row_h) + (0.0135 if row == 0 else 0.0075)
            is_open = (row, col) in open_spec
            d_seed = next_seed()
            tv_drawer = rng_dr.uniform(0.06, 0.96)

            if is_open:
                oidx, pull_dist, herb_kind = open_spec[(row, col)]
                groups['open_drawers'][oidx] = {'wood': [], 'brass': [], 'paper': []}
                front_cy = -0.186 - pull_dist
                front_y = front_cy - face_t * 0.5

                df = hewn_plank(
                    f'OpenDrawer_{oidx:02d}_Front',
                    (cx, front_cy, cz),
                    (face_w, face_t, face_h),
                    mat_wood,
                    grain_axis=0,
                    chamfer=0.0034,
                    wear_amp=1.15,
                    plane_wobble=0.0004,
                    subdiv_len=0.09,
                    tv=tv_drawer,
                    seed=d_seed,
                    grime_floor=(row == 0),
                    wear_front_only=True,
                    pull_wear_center=(0.0, -0.026),
                )
                groups['open_drawers'][oidx]['wood'].append(df)

                box_d = 0.340
                box_w = face_w - 0.018
                side_h = face_h - 0.026
                bot_z = shelf_top_z + 0.004
                side_cz = bot_z + side_h * 0.5
                side_cy = front_cy + face_t * 0.5 + box_d * 0.5 - 0.006

                for sx in (-1, 1):
                    sw = hewn_plank(
                        f'OpenDrawer_{oidx:02d}_Side_{"L" if sx < 0 else "R"}',
                        (cx + sx * (box_w * 0.5 - 0.006), side_cy, side_cz),
                        (0.012, box_d, side_h),
                        mat_wood,
                        grain_axis=1,
                        chamfer=0.0018,
                        wear_amp=0.85,
                        plane_wobble=0.0003,
                        subdiv_len=0.12,
                        tv=min(1.0, tv_drawer + 0.08),
                        seed=next_seed(),
                        grime_floor=False,
                    )
                    groups['open_drawers'][oidx]['wood'].append(sw)

                bw = hewn_plank(
                    f'OpenDrawer_{oidx:02d}_Back',
                    (cx, side_cy + box_d * 0.5 - 0.008, side_cz),
                    (box_w - 0.016, 0.012, side_h - 0.004),
                    mat_wood,
                    grain_axis=0,
                    chamfer=0.0015,
                    wear_amp=0.45,
                    plane_wobble=0.0002,
                    subdiv_len=0.12,
                    tv=tv_drawer,
                    seed=next_seed(),
                    grime_floor=False,
                )
                groups['open_drawers'][oidx]['wood'].append(bw)

                db = hewn_plank(
                    f'OpenDrawer_{oidx:02d}_Bottom',
                    (cx, side_cy + 0.001, bot_z),
                    (box_w - 0.010, box_d - 0.018, 0.012),
                    mat_wood,
                    grain_axis=1,
                    chamfer=0.0012,
                    wear_amp=0.25,
                    plane_wobble=0.0002,
                    subdiv_len=0.14,
                    tv=max(0.0, tv_drawer - 0.10),
                    seed=next_seed(),
                    grime_floor=False,
                )
                groups['open_drawers'][oidx]['wood'].append(db)

                mid_div = hewn_plank(
                    f'OpenDrawer_{oidx:02d}_MidDiv',
                    (cx, front_cy + 0.148, side_cz - 0.006),
                    (box_w - 0.016, 0.010, side_h - 0.018),
                    mat_wood,
                    grain_axis=0,
                    chamfer=0.0015,
                    wear_amp=0.55,
                    plane_wobble=0.0002,
                    subdiv_len=0.12,
                    tv=min(1.0, tv_drawer + 0.05),
                    seed=next_seed(),
                    grime_floor=False,
                )
                groups['open_drawers'][oidx]['wood'].append(mid_div)

                pull = build_brass_pull_assembly(
                    f'OpenDrawer_{oidx:02d}_BrassPull',
                    (cx, front_y, cz - 0.024),
                    mat_brass,
                    seed=next_seed(),
                )
                groups['open_drawers'][oidx]['brass'].append(pull)

                paper = build_paper_label(
                    f'OpenDrawer_{oidx:02d}_PaperLabel',
                    (cx, front_y, cz + 0.068),
                    mat_paper,
                    seed=next_seed(),
                )
                groups['open_drawers'][oidx]['paper'].append(paper)

                herb = build_drawer_herb_contents(
                    f'Detail_Herbs_{oidx:02d}_{herb_kind}',
                    (cx, front_cy + 0.078, bot_z),
                    box_w - 0.028,
                    0.122,
                    bot_z + 0.006,
                    herb_kind,
                    mat_herbs,
                    seed=next_seed(),
                )
                groups['detail_herbs'].append(herb)

            else:
                jx = rng_dr.uniform(-0.0006, 0.0006)
                jy = rng_dr.uniform(-0.0018, 0.0016)
                jz = rng_dr.uniform(-0.0006, 0.0006)
                front_cy = -0.186 + jy
                front_y = front_cy - face_t * 0.5

                df = hewn_plank(
                    f'Drawer_{row + 1:02d}_{col + 1:02d}',
                    (cx + jx, front_cy, cz + jz),
                    (face_w, face_t, face_h),
                    mat_wood,
                    grain_axis=0,
                    chamfer=0.0033,
                    wear_amp=1.12,
                    plane_wobble=0.0004,
                    subdiv_len=0.14,
                    tv=tv_drawer,
                    seed=d_seed,
                    grime_floor=(row == 0),
                    wear_front_only=True,
                    pull_wear_center=(0.0, -0.026),
                )
                groups['body_wood'].append(df)

                runner = hewn_plank(
                    f'DrawerSlide_{row + 1:02d}_{col + 1:02d}',
                    (cx + jx, front_cy + 0.028, shelf_top_z + 0.009),   # 12-09: runner reaches 2 mm into the drawer, not flush with its bottom
                    (0.085, 0.048, 0.018),
                    mat_wood,
                    grain_axis=1,
                    chamfer=0.001,
                    wear_amp=0.0,
                    plane_wobble=0.0,
                    subdiv_len=0.20,
                    tv=0.1,
                    seed=next_seed(),
                    grime_floor=False,
                )
                groups['body_wood'].append(runner)

                pull = build_brass_pull_assembly(
                    f'BrassPull_{row + 1:02d}_{col + 1:02d}',
                    (cx + jx, front_y, cz + jz - 0.024),
                    mat_brass,
                    seed=next_seed(),
                )
                groups['body_brass'].append(pull)

                paper = build_paper_label(
                    f'PaperLabel_{row + 1:02d}_{col + 1:02d}',
                    (cx + jx, front_y, cz + jz + 0.068),
                    mat_paper,
                    seed=next_seed(),
                )
                groups['body_paper'].append(paper)

    # =========================================================================
    # 4. 中腰磨亮檯面（厚 4.4cm、微凸 1.8cm 供取放陶罐）+ 上半部三層開放層板
    # =========================================================================
    waist_t = 0.044
    waist_cz = waist_z_bot + waist_t * 0.5   # ~1.0137 m, 檯面頂 z = 1.0357 m
    waist_top_z = waist_z_bot + waist_t
    # 檯面橫向深入左右立柱，前緣伸至 y=-0.218（比抽屜面微凸 18mm、仍縮在穿榫 -0.225 內）
    waist = hewn_plank(
        'WaistCounterLedge',
        (0.0, -0.028, waist_cz),
        (2.226, 0.380, waist_t),
        mat_wood,
        grain_axis=0,
        chamfer=0.0058,
        wear_amp=1.35,
        plane_wobble=0.0006,
        subdiv_len=0.12,
        tv=0.64,
        seed=next_seed(),
        grime_floor=False,
    )
    # 檯面頂面加上長年拖放陶藥罐留下的局部磨亮斑（左、中、右三區不均勻手磨）與靠背牆角積灰
    _w_attr = waist.data.attributes.get('wear')
    _g_attr = waist.data.attributes.get('grime')
    if _w_attr and _g_attr:
        wvals = [0.0] * len(waist.data.vertices)
        gvals = [0.0] * len(waist.data.vertices)
        _w_attr.data.foreach_get('value', wvals)
        _g_attr.data.foreach_get('value', gvals)
        jar_spots = [(-0.76, -0.06, 0.16), (-0.48, -0.04, 0.13), (0.04, -0.07, 0.17), (0.68, -0.05, 0.16), (0.92, -0.04, 0.12)]
        for vi, v in enumerate(waist.data.vertices):
            if v.co.z > 0.015:
                for sx0, sy0, sr0 in jar_spots:
                    d = math.hypot(v.co.x - sx0, v.co.y - sy0)
                    if d < sr0:
                        wvals[vi] = max(wvals[vi], (1.0 - d / sr0) ** 1.3 * 0.92)
                if v.co.y > 0.08:
                    gvals[vi] = max(gvals[vi], ((v.co.y - 0.08) / 0.11) * 0.62)
        _w_attr.data.foreach_set('value', wvals)
        _g_attr.data.foreach_set('value', gvals)
    groups['body_wood'].append(waist)

    # 兩道中腰外露側邊穿榫（強化半面櫃中段結構視覺辨識，仍在 ±1.196 內不超 2.40m）
    for sx in (-1, 1):
        wtn = hewn_plank(
            f'WaistTenon_{"L" if sx < 0 else "R"}',
            (sx * 1.182, -0.172, waist_cz),
            (0.028, 0.032, 0.026),
            mat_wood,
            grain_axis=0,
            chamfer=0.0022,
            wear_amp=1.05,
            plane_wobble=0.0002,
            subdiv_len=0.04,
            tv=0.68,
            seed=next_seed(),
            grime_floor=False,
        )
        groups['body_wood'].append(wtn)

    # 上半部兩層開放橫層板（z = 1.406 與 1.750 -> 下格高 35.4cm 放高陶藥罐、中格 31.2cm、上格 30.0cm）
    open_shelf_zs = [(1, 1.406), (2, 1.750)]
    for sidx, sz in open_shelf_zs:
        osh = hewn_plank(
            f'OpenShelf_{sidx:02d}',
            (0.0, -0.016, sz),
            (2.220, 0.344, 0.032),  # y ∈ [-0.188, +0.156]，深入左右立柱，後緣距背板 6mm 零共面
            mat_wood,
            grain_axis=0,
            chamfer=0.0042,
            wear_amp=1.22,
            plane_wobble=0.0007,
            subdiv_len=0.12,
            tv=0.42 + 0.22 * sidx,
            seed=next_seed(),
            grime_floor=False,
        )
        _add_sag(osh, sag_m=0.0042 if sidx == 1 else 0.0034, span_x=2.20)
        # 層板頂面加入取放藥罐磨痕與靠後側積灰
        _wa = osh.data.attributes.get('wear')
        _ga = osh.data.attributes.get('grime')
        if _wa and _ga:
            wv = [0.0] * len(osh.data.vertices)
            gv = [0.0] * len(osh.data.vertices)
            _wa.data.foreach_get('value', wv)
            _ga.data.foreach_get('value', gv)
            spots = [(-0.72, -0.04, 0.15), (-0.04, -0.05, 0.16), (0.70, -0.04, 0.15)] if sidx == 1 else [(-0.82, -0.05, 0.14), (0.06, -0.04, 0.15), (0.62, -0.05, 0.15)]
            for vi, v in enumerate(osh.data.vertices):
                if v.co.z > 0.010:
                    for sx0, sy0, sr0 in spots:
                        d = math.hypot(v.co.x - sx0, v.co.y - sy0)
                        if d < sr0:
                            wv[vi] = max(wv[vi], (1.0 - d / sr0) ** 1.35 * 0.85)
                    if v.co.y > 0.07:
                        gv[vi] = max(gv[vi], ((v.co.y - 0.07) / 0.10) * 0.58)
            _wa.data.foreach_set('value', wv)
            _ga.data.foreach_set('value', gv)
        groups['body_wood'].append(osh)

    # 最高層開放層板前緣傳統低木護欄（橫護條 + 小立柱支撐，防高處藥罐滑落且豐富輪廓）
    lip = hewn_plank(
        'OpenShelf_TopGuardRail',
        (0.0, -0.172, 1.792),
        (2.192, 0.014, 0.015),
        mat_wood,
        grain_axis=0,
        chamfer=0.0022,
        wear_amp=1.18,
        plane_wobble=0.0003,
        subdiv_len=0.22,
        tv=0.72,
        seed=next_seed(),
        grime_floor=False,
    )
    _add_sag(lip, sag_m=0.0030, span_x=2.20)
    groups['body_wood'].append(lip)
    for pidx, px in enumerate((-0.71, 0.0, +0.71)):
        gp = hewn_plank(
            f'OpenShelf_GuardPost_{pidx + 1:02d}',
            (px, -0.172, 1.774),
            (0.014, 0.011, 0.036),   # 12-09: thinner than the rail so their front and back faces are not flush
            mat_wood,
            grain_axis=2,
            chamfer=0.0018,
            wear_amp=1.05,
            plane_wobble=0.0002,
            subdiv_len=0.04,
            tv=0.65,
            seed=next_seed(),
            grime_floor=False,
        )
        groups['body_wood'].append(gp)

    # 上半部兩道非均分豎隔板（x = ±0.320 -> 左 0.78m、中 0.64m、右 0.78m 三大開放格）
    upper_z0 = waist_top_z - 0.008
    upper_z1 = 2.086
    upper_h = upper_z1 - upper_z0
    upper_cz = (upper_z0 + upper_z1) * 0.5
    div_xs = (-0.320, +0.320)
    for idx, dx in enumerate(div_xs):
        udiv = hewn_plank(
            f'OpenBayDivider_{idx + 1:02d}',
            (dx, -0.014, upper_cz),
            (0.026, 0.332, upper_h),  # y ∈ [-0.180, +0.152]，比橫層板前後各縮 >= 4mm 零共面
            mat_wood,
            grain_axis=2,
            chamfer=0.0032,
            wear_amp=1.00,
            plane_wobble=0.0005,
            subdiv_len=0.16,
            tv=0.35 + 0.30 * idx,
            seed=next_seed(),
            grime_floor=False,
        )
        groups['body_wood'].append(udiv)

    # 上沿傳統中式角牙托木（6 枚，分別撐於左右立柱內側與兩道豎隔板兩側頂枋下，微退入 y=-0.164）
    bracket_specs = [
        (-1.094, 2.082, -1),
        (-0.330, 2.082, +1),
        (-0.310, 2.082, -1),
        (+0.310, 2.082, +1),
        (+0.330, 2.082, -1),
        (+1.094, 2.082, +1),
    ]
    for idx, (bx, bz, fl) in enumerate(bracket_specs):
        br = _build_spandrel_bracket(
            f'UpperSpandrel_{idx + 1:02d}',
            (bx, -0.164, bz),
            mat_wood,
            flip_x=fl,
            seed=next_seed(),
        )
        groups['body_wood'].append(br)

    # =========================================================================
    # 5. Detail_JoineryPins：四角榫卯與中腰木銷釘（高畫質細節，標準檔可關）
    # =========================================================================
    for rtag, rz in rail_zs:
        for sx in (-1, 1):
            for sy in (-1, 1):
                for dz in (-0.016, +0.016):
                    pin_cy = sy * (post_y + post_w * 0.5 - 0.004)
                    pin = hewn_plank(
                        f'Detail_Pin_{rtag}_{"L" if sx < 0 else "R"}_{"F" if sy < 0 else "B"}_{"U" if dz > 0 else "D"}',
                        (sx * (post_x - 0.009), pin_cy, rz + dz),   # 12-09: as the full cabinet (12-08), off the tenon's face
                        (0.010, 0.016, 0.010),
                        mat_wood,
                        grain_axis=1,
                        chamfer=0.0014,
                        wear_amp=1.1,
                        plane_wobble=0.0002,
                        subdiv_len=0.04,
                        tv=0.78,
                        seed=next_seed(),
                        grime_floor=(rtag == 'Bot'),
                    )
                    groups['detail_pins'].append(pin)
    # 中腰立柱前側兩枚銷釘
    for sx in (-1, 1):
        pin = hewn_plank(
            f'Detail_Pin_Waist_{"L" if sx < 0 else "R"}',
            (sx * (post_x - 0.010), -(post_y + post_w * 0.5 - 0.004), waist_cz),
            (0.010, 0.016, 0.010),
            mat_wood,
            grain_axis=1,
            chamfer=0.0014,
            wear_amp=1.15,
            plane_wobble=0.0002,
            subdiv_len=0.04,
            tv=0.82,
            seed=next_seed(),
            grime_floor=False,
        )
        groups['detail_pins'].append(pin)

    # =========================================================================
    # 6. 儲存高精度程序母檔 QN02b_Half.blend
    # =========================================================================
    if save_blend:
        scene.render.engine = 'CYCLES'
        qn_gpu.use_gpu(scene)
        scene.cycles.samples = 64
        scene.cycles.use_denoising = True
        scene.view_settings.view_transform = 'AgX'
        blend_dir = HERE / 'blend'
        blend_dir.mkdir(exist_ok=True)
        out_blend = blend_dir / 'QN02b_Half.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
        print(f'[QN02b_Half] saved source blend: {out_blend}')

    return groups, (mat_wood, mat_brass, mat_paper, mat_herbs)


if __name__ == '__main__':
    build_qn02b_half(save_blend=True)
