"""QN02b 整面百子櫃（Full Cabinet, 2.40 × 2.20 × 0.45 m）。
對照參考：art/references/QN02b/three-view-04.png（外露榫卯結構、纖薄側板、直拼背板、立柱落地）
         art/references/QN02b/pharmacy-02.png（深暖褐磨邊老木、舊銅拉環、泛黃素紙籤、半開抽屜乾藥材）
執行：blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn02b.py
"""
from pathlib import Path
from random import Random
import math
import sys
import bpy
import os as _qos, sys as _qsys
_qsys.path.insert(0, _qos.path.dirname(_qos.path.abspath(__file__)))
import qn_gpu   # 12-15：Cycles 用顯示卡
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


def build_qn02b_full(save_blend=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'

    mat_wood = create_cabinet_wood_material('M_QN02b_Wood_Proc')
    mat_brass = create_aged_brass_material('M_QN02b_Brass_Proc')
    mat_paper = create_aged_paper_material('M_QN02b_Paper_Proc')
    mat_herbs = create_dried_herbs_material('M_QN02b_Herbs_Proc')

    # 分組追蹤：供後續烘焙 / LOD / 匯出腳本清楚分離本體、半開抽屜與 Detail_*
    groups = {
        'body_wood': [],
        'body_brass': [],
        'body_paper': [],
        'open_drawers': {},     # idx (1..3) -> {'wood': [], 'brass': [], 'paper': []}
        'detail_herbs': [],
        'detail_pins': [],
    }

    seed_counter = [100]

    def next_seed():
        seed_counter[0] += 1
        return seed_counter[0]

    # =========================================================================
    # 1. 主體框架：四根落地立柱 + 頂底橫枋/側枋 + 外露穿榫（精準 2.40 × 0.45 × 2.20 m）
    # =========================================================================
    # 四根立柱：0.076 × 0.076 × 2.200 m，外緣 x = ±1.174, y = ±0.210，z ∈ [0.000, 2.200]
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
                wear_amp=1.05,
                plane_wobble=0.0006,
                subdiv_len=0.16,
                seed=next_seed(),
                grime_floor=True,
            )
            groups['body_wood'].append(p)

    # 頂枋與底枋（前、後、左、右），含外露穿榫（X 端達 ±1.200 -> 寬 2.400 m；Y 端達 ±0.225 -> 深 0.450 m）
    rail_h = 0.082
    rail_t = 0.056  # 比立柱內縮 10mm，無共面重疊且有立體榫卯層次
    rail_zs = [('Bot', 0.136), ('Top', 2.119)]
    for rtag, rz in rail_zs:
        # 前後主橫枋
        for sy in (-1, 1):
            ftag = 'F' if sy < 0 else 'B'
            r = hewn_plank(
                f'Rail_{rtag}_{ftag}',
                (0.0, sy * post_y, rz),
                (2.224, rail_t, rail_h),  # 深入兩側立柱 14mm
                mat_wood,
                grain_axis=0,
                chamfer=0.0036,
                wear_amp=0.95 if sy < 0 else 0.55,
                plane_wobble=0.0005,
                subdiv_len=0.18,
                seed=next_seed(),
                grime_floor=(rtag == 'Bot'),
            )
            groups['body_wood'].append(r)
            # 左右外露穿榫（出頭榫，x 外端 = ±1.200）
            for sx in (-1, 1):
                tenon_len = 0.044  # 從立柱內側伸出至 ±1.200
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

        # 左右側橫枋（連前後立柱；高度比前後主橫枋內縮 5mm，避免在柱內與主橫枋上下共面）
        for sx in (-1, 1):
            stag = 'L' if sx < 0 else 'R'
            sr = hewn_plank(
                f'SideRail_{rtag}_{stag}',
                (sx * post_x, 0.0, rz),
                (rail_t, 0.296, rail_h - 0.005),  # 深入前後立柱 14mm，上下各退 2.5mm 零共面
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
            # 前後外露穿榫（y 外端 = ±0.225 -> 櫃深精準 0.450 m）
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

    # 頂板（兩塊密接拼板，留 2mm V縫、平貼頂枋上沿，完全封死頂角絕不露黑縫）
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

    # 底板（支撐底排抽屜與防塵）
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
    # 2. 纖薄內凹側板（左右各兩塊直拼木板）與 10 塊直拼背板（對照 three-view-04.png）
    # =========================================================================
    for sx in (-1, 1):
        stag = 'L' if sx < 0 else 'R'
        for idx, (yc, yd) in enumerate(((-0.072, 0.142), (+0.072, 0.142))):
            sp = hewn_plank(
                f'SidePanel_{stag}_{idx + 1}',
                (sx * 1.138, yc, 1.127),
                (0.024, yd, 1.920),  # 上下深入頂底側枋 9mm
                mat_wood,
                grain_axis=2,
                chamfer=0.0024,
                wear_amp=0.55,
                plane_wobble=0.0005,
                subdiv_len=0.22,
                seed=next_seed(),
                grime_floor=True,
            )
            groups['body_wood'].append(sp)

    # 背面 10 塊寬度微差的直拼木板（總寬 2.212 m，內凹於後立柱 y=+0.210）
    rng_back = Random(2026)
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
            (pw - 0.0018, 0.024, 1.922),  # 1.8mm 拼縫溝槽，上下深入頂底枋
            mat_wood,
            grain_axis=2,
            chamfer=0.0028,
            wear_amp=0.78,
            plane_wobble=0.0006,
            subdiv_len=0.24,
            tv=rng_back.uniform(0.05, 0.98),
            seed=next_seed(),
            grime_floor=True,
        )
        groups['body_wood'].append(bk)

    # 內背防漏光細襯條（藏於背板中線 y=+0.174，厚 4mm，與背板內外面及層板均距 >= 8mm，零共面重疊）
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
    # 3. 八欄七排抽屜格架（層板 + 隔檔）
    # =========================================================================
    bay_x0, bay_x1 = -1.098, 1.098
    bay_z0, bay_z1 = 0.177, 2.078
    n_cols, n_rows = 8, 7
    col_w = (bay_x1 - bay_x0) / n_cols   # 0.2745 m
    row_h = (bay_z1 - bay_z0) / n_rows   # 0.27157 m

    # 8 層橫層板（含底沿與頂沿，前緣止於 y=-0.189，後緣深入背板襯條）
    shelf_y_front = -0.189
    shelf_y_back = 0.158   # 12-08: 0.163 was flush with the liner's back face, 0.160 with the dividers' (z-fighting)
    shelf_d = shelf_y_back - shelf_y_front
    shelf_cy = (shelf_y_front + shelf_y_back) * 0.5
    for r in range(n_rows + 1):
        sz = bay_z0 + r * row_h
        if r == 0:
            sz += 0.006
        elif r == n_rows:
            sz -= 0.006
        sh = hewn_plank(
            f'Shelf_{r:02d}',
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

    # 7 片中隔檔 + 左右兩側貼壁襯檔（前緣比層板略縮 3mm -> 避免共面重疊並增加格柵深淺層次）
    div_y_front = -0.185
    div_y_back = 0.160
    div_d = div_y_back - div_y_front
    div_cy = (div_y_front + div_y_back) * 0.5
    for c in range(1, n_cols):
        dx = bay_x0 + c * col_w
        dv = hewn_plank(
            f'Divider_{c:02d}',
            (dx, div_cy, (bay_z0 + bay_z1) * 0.5),
            (0.014, div_d, 1.914),
            mat_wood,
            grain_axis=2,
            chamfer=0.0020,
            wear_amp=0.80,
            plane_wobble=0.0003,
            subdiv_len=0.24,
            seed=next_seed(),
            grime_floor=True,
            wear_front_only=True,
        )
        groups['body_wood'].append(dv)

    # =========================================================================
    # 4. 56 格抽屜（53 格關閉 + 3 格拉出一半為獨立物件，附銅拉環、無字素紙籤、乾藥材）
    # =========================================================================
    # 三格半開抽屜（斜角節奏呼應 three-view-04.png 與 pharmacy-02.png）
    open_spec = {
        (5, 1): (1, 0.155, 'slices'),   # 左上第二排第二欄：黃耆/甘草切片
        (4, 5): (2, 0.172, 'berries'),  # 中右第三排第六欄：紅棗乾果
        (1, 2): (3, 0.148, 'leaves'),   # 左下第六排第三欄：乾藥草葉梗
    }

    rng_dr = Random(902)
    face_w = col_w - 0.019    # 0.2555 m
    face_h = row_h - 0.020    # 0.2516 m
    face_t = 0.024            # 面板厚 24 mm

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
                # 半開抽屜面板中心
                front_cy = -0.186 - pull_dist
                front_y = front_cy - face_t * 0.5

                # 抽屜面板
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

                # 完整抽屜木盒（左右屜側、屜背、屜底、中央藥格隔板）
                box_d = 0.340
                box_w = face_w - 0.018
                side_h = face_h - 0.026   # 屜側接近面板上沿，呼應 three-view-04.png 與 pharmacy-02.png 比例
                bot_z = shelf_top_z + 0.004  # 屜底貼合下層層板（微穿 1.5mm 確保 0 接觸縫）
                side_cz = bot_z + side_h * 0.5
                side_cy = front_cy + face_t * 0.5 + box_d * 0.5 - 0.006  # 嵌入面板內 6mm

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

                # 屜背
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

                # 屜底（前後皆距面板背面與屜背外面 >= 4mm 零共面，底面微貼層板確保 0mm 接觸縫）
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

                # 屜內中隔板（傳統百子櫃一屜分前後兩格）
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

                # 銅拉環組件 + 素紙籤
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

                # Detail_DrawerHerbs：裝在前半格可見區域的乾藥材
                front_bay_cy = front_cy + 0.078
                front_bay_d = 0.122
                herb = build_drawer_herb_contents(
                    f'Detail_Herbs_{oidx:02d}_{herb_kind}',
                    (cx, front_bay_cy, bot_z),
                    box_w - 0.028,
                    front_bay_d,
                    bot_z + 0.006,
                    herb_kind,
                    mat_herbs,
                    seed=next_seed(),
                )
                groups['detail_herbs'].append(herb)

            else:
                # 關閉抽屜：微幅手作推入深淺與貼合誤差（±1.6mm Y, ±0.6mm XZ），避免機械整齊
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

                # 隱藏托木（把面板內側與下層層板實接，確保 0 懸空、0mm 接觸縫，外觀完全不可見）
                runner = hewn_plank(
                    f'DrawerSlide_{row + 1:02d}_{col + 1:02d}',
                    (cx + jx, front_cy + 0.028, shelf_top_z + 0.007),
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

                # 銅拉環組件 + 無字素紙籤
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
    # 5. Detail_JoineryPins：四角榫卯木銷釘（高畫質細節，標準檔可關）
    # =========================================================================
    for rtag, rz in rail_zs:
        for sx in (-1, 1):
            for sy in (-1, 1):
                for dz in (-0.016, +0.016):
                    # 貫穿立柱前/後面的方形榫銷，微凸 3.5mm
                    pin_cy = sy * (post_y + post_w * 0.5 - 0.004)
                    pin = hewn_plank(
                        f'Detail_Pin_{rtag}_{"L" if sx < 0 else "R"}_{"F" if sy < 0 else "B"}_{"U" if dz > 0 else "D"}',
                        (sx * (post_x - 0.009), pin_cy, rz + dz),   # 12-08: -0.012 put a side flush with the tenon's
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

    # =========================================================================
    # 6. 儲存高精度程序材質母檔 QN02b_Full.blend
    # =========================================================================
    if save_blend:
        scene.render.engine = 'CYCLES'
        qn_gpu.use_gpu(scene)
        scene.cycles.samples = 64
        scene.cycles.use_denoising = True
        scene.view_settings.view_transform = 'AgX'
        blend_dir = HERE / 'blend'
        blend_dir.mkdir(exist_ok=True)
        out_blend = blend_dir / 'QN02b_Full.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
        print(f'[QN02b_Full] saved source blend: {out_blend}')

    return groups, (mat_wood, mat_brass, mat_paper, mat_herbs)


if __name__ == '__main__':
    build_qn02b_full(save_blend=True)
