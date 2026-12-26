"""QN01 房間殼套件生成器：建立全 16 件模組源檔（.blend）與全套陳列檢視檔。

包含：
- 牆段 6 款（實牆／窗洞／門洞 × 舊 Old／較新 New），厚 0.35 m、高 3.2 m，平切無縫端面
- 牆角 2 款（舊 Old／較新 New），90° 轉角
- 地面 2 款（舊青石板地、壓實夯土泥地），2.0 × 2.0 × 0.15 m
- 雙扇向內開舊木門 2 款（A 厚拼板鐵箍、B 商鋪框板），1.0 × 2.1 m
- 木格窗 2 款（A 步步錦回字欞、B 直欞方格），0.9 × 0.9 m
- 外露木屋架＋可見小青瓦底面 2 組（8 × 6 m、9 × 6 m，簷到脊升 1.40 m，裝配於 z=3.2 m -> 脊下 4.6 m）

用法：
  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn01.py -- [--only ID ...] [--no-showcase]
"""
import sys
import os
import math
from pathlib import Path
import bpy
import os as _qos, sys as _qsys
_qsys.path.insert(0, _qos.path.dirname(_qos.path.abspath(__file__)))
import qn_gpu   # 12-15：Cycles 用顯示卡
import bmesh
import zlib
import numpy as np
from mathutils import Vector

SRC_DIR = Path(__file__).resolve().parent
ROOT = SRC_DIR.parents[2]
BLEND_DIR = SRC_DIR / 'blend'
PREV_DIR = ROOT / 'art/previews/qingxi-interiors-c/QN01'

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))
import build_qn01_lib as lib
import build_qn01_openings as op   # 12-09: doors, windows and roof frames rewritten to the three-views


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 1.0
    sc.render.engine = 'CYCLES'
    qn_gpu.use_gpu(sc)
    sc.cycles.samples = 24
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'AgX'
    w = bpy.data.worlds.new('QN_World')
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.62, 0.72, 0.84, 1.0)
    bg.inputs[1].default_value = 0.65
    return sc


def apply_all_modifiers_and_transforms(objs):
    """將修改器與變換套用到網格，保證匯出前 scale=(1,1,1) 且幾何定型。"""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if o.type != 'MESH':
            continue
        if o.modifiers:
            ev = o.evaluated_get(dg)
            new_me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
            old_me = o.data
            o.modifiers.clear()
            o.data = new_me
            if old_me.users == 0:
                bpy.data.meshes.remove(old_me)
            bm = bmesh.new(); bm.from_mesh(o.data)   # 12-09: solidified + bevelled plaster sheets came out with mixed winding
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
        # 套用旋轉與縮放至頂點，但保持物件世界位置與原點對齊 (0,0,0)
        mat = o.matrix_world.copy()
        o.data.transform(mat)
        o.matrix_world.identity()


def build_module_to_scene(item_id, col=None):
    """在當前場景建構指定 QN01 單件，回傳 (main_objs, detail_objs, meta_dict)。"""
    main_objs, detail_objs = [], []
    meta = {'id': item_id, 'minTier': 'standard'}

    if item_id == 'QN01_Wall_Solid_Old':
        main_objs = lib.build_wall_segment(item_id, 1.0, 3.20, 0.35, None, 'old', seed=101, col=col)
        meta['desc'] = 'Modular solid wall segment (old wear), 1.0 x 0.35 x 3.2 m, 0.4 m rubble plinth + 2.5 cm peeled plaster'
    elif item_id == 'QN01_Wall_Solid_New':
        main_objs = lib.build_wall_segment(item_id, 1.0, 3.20, 0.35, None, 'new', seed=102, col=col)
        meta['desc'] = 'Modular solid wall segment (newer wear), 1.0 x 0.35 x 3.2 m, 0.4 m rubble plinth + light aged plaster'
    elif item_id in ('QN01_Wall_Half_Old', 'QN01_Wall_Half_New'):   # 12-09: 0.5 m filler, centres a window or door on an even span
        old = item_id.endswith('Old')
        main_objs = lib.build_wall_segment(item_id, 0.5, 3.20, 0.35, None, 'old' if old else 'new', seed=109 if old else 111, col=col)   # 110 left the back plaster sheet clear of the plinth (floating)
        meta['desc'] = f"Modular half solid wall segment ({'old' if old else 'newer'} wear), 0.5 x 0.35 x 3.2 m: the 0.5 m filler that centres a window or door on an even span"
    elif item_id == 'QN01_Wall_Window_Old':
        main_objs = lib.build_wall_segment(item_id, 1.0, 3.20, 0.35, ('window', 0.90, 0.90, 1.00), 'old', seed=103, col=col)
        meta['desc'] = 'Modular window-opening wall segment (old wear), 1.0 x 0.35 x 3.2 m, 0.9x0.9 m opening sill z=1.0 m'
    elif item_id == 'QN01_Wall_Window_New':
        main_objs = lib.build_wall_segment(item_id, 1.0, 3.20, 0.35, ('window', 0.90, 0.90, 1.00), 'new', seed=104, col=col)
        meta['desc'] = 'Modular window-opening wall segment (newer wear), 1.0 x 0.35 x 3.2 m, 0.9x0.9 m opening sill z=1.0 m'
    elif item_id == 'QN01_Wall_Door_Old':
        main_objs = lib.build_wall_segment(item_id, 2.0, 3.20, 0.35, ('door', 1.00, 2.10), 'old', seed=105, col=col)
        meta['desc'] = 'Modular door-opening wall segment (old wear), 2.0 x 0.35 x 3.2 m (2x1 m grid), 1.0x2.1 m clear doorway'
    elif item_id == 'QN01_Wall_Door_New':
        main_objs = lib.build_wall_segment(item_id, 2.0, 3.20, 0.35, ('door', 1.00, 2.10), 'new', seed=106, col=col)
        meta['desc'] = 'Modular door-opening wall segment (newer wear), 2.0 x 0.35 x 3.2 m (2x1 m grid), 1.0x2.1 m clear doorway'
    elif item_id == 'QN01_Wall_Corner_Old':
        main_objs = lib.build_wall_corner(item_id, 1.0, 3.20, 0.35, 'old', seed=107, col=col)
        meta['desc'] = 'Modular 90-degree L-corner wall (old wear), 1.0 x 1.0 x 3.2 m, 0.35 m thick'
    elif item_id in SOOT:   # r5 (12-18): the tea-house walls behind the stove, soot worked out in room coordinates
        kind, plume = SOOT[item_id]
        suite = lib.get_material_suite('new', suffix='_' + item_id[-6:], plume=plume)
        if kind == 'corner':
            main_objs = lib.build_wall_corner(item_id, 1.0, 3.20, 0.35, 'new', seed=108, suite=suite, col=col)
        else:
            main_objs = lib.build_wall_segment(item_id, 1.0, 3.20, 0.35, None, 'new', seed=102, suite=suite, col=col)
        meta['desc'] = {'QN01_Wall_Solid_SootR': 'Solid wall (newer wear) for behind a stove: its centre 0.10 m left of the stove centre (room x 3.0)',
                        'QN01_Wall_Solid_SootL': 'Solid wall (newer wear, turned 180) one bay left of SootR (room x 2.0)',
                        'QN01_Wall_Corner_Soot': 'Corner (newer wear, turned 180) at the stove end (room x 4.0, y 2.5)'}[item_id] + \
            '; soot on the inner face: blackest just above the 0.82 m stove top, a column that widens and pales as it rises, pooled under the roof; the three run on across their seams as laid out in QN03a'
    elif item_id == 'QN01_Wall_Corner_New':
        main_objs = lib.build_wall_corner(item_id, 1.0, 3.20, 0.35, 'new', seed=108, col=col)
        meta['desc'] = 'Modular 90-degree L-corner wall (newer wear), 1.0 x 1.0 x 3.2 m, 0.35 m thick'
    elif item_id == 'QN01_Floor_Flagstone':
        main_objs = lib.build_floor_flagstone(item_id, 2.0, 2.0, 0.15, z_top=0.15, seed=201, col=col)
        meta['desc'] = 'Tileable old blue-grey flagstone floor module, 2.0 x 2.0 x 0.15 m (+0.15 m elevated slab)'
    elif item_id in ('QN01_Floor_Flagstone_Edge', 'QN01_Floor_Flagstone_Corner'):   # r2: dust along the wall side(s)
        corner = item_id.endswith('Corner')
        main_objs = lib.build_floor_flagstone(item_id, 2.0, 2.0, 0.15, z_top=0.15, seed=203 if corner else 204, col=col,
                                              mat_key='flagstone_corner' if corner else 'flagstone_edge')
        meta['desc'] = ('Flagstone floor module for a room corner: dust along the +X and +Y sides' if corner else
                        'Flagstone floor module along a wall: dust along the +Y side') + \
            ' (from 0.35 m in, where the inside face of a 0.35 m wall stands when the slab runs under it), 2.0 x 2.0 x 0.15 m; turn it so that side meets the wall'
    elif item_id == 'QN01_Floor_PackedEarth':
        res = lib.build_floor_packed_earth(item_id, 2.0, 2.0, 0.15, z_top=0.15, seed=202, col=col)
        main_objs = [o for o in res if not o.name.startswith('Detail_')]
        detail_objs = [o for o in res if o.name.startswith('Detail_')]
        meta['desc'] = 'Tileable compacted packed-earth floor module, 2.0 x 2.0 x 0.15 m (+0.15 m elevated slab)'
    elif item_id in ('QN01_Door_A', 'QN01_Door_B'):
        v = item_id[-1]
        main_objs, detail_objs, meta['hinges'] = op.build_door(item_id, v)
        meta['desc'] = ('Double wooden door, plank-and-batten with iron straps' if v == 'A' else
                        'Double wooden door, framed panels with a slatted vent') + ', 1.0 x 2.1 m opening, threshold and pivot stones; leaves swing inward (+Y) on their hinges'
    elif item_id in ('QN01_Window_A', 'QN01_Window_B'):
        v = item_id[-1]
        main_objs, detail_objs = op.build_window(item_id, v)
        meta['desc'] = ('Step-lattice (bubujin) wooden window' if v == 'A' else 'Straight-bar wooden window with two rails') + ', 0.9 x 0.9 m, no glass; mount at sill z = 1.0 m'
        meta['mountOffsetZ'] = 1.0
    elif item_id in ('QN01_Roof_8x6', 'QN01_Roof_9x6'):
        w = 8.0 if '8x6' in item_id else 9.0
        main_objs, detail_objs = op.build_roof(item_id, ext_w=w, ext_d=6.0)
        meta['desc'] = f'Exposed roof frame for a {w:.0f} x 6 m house: log tie beams, king and queen posts, purlins, rafters, tile underside, gable infills; mount on the wall top (z = 3.2 m), ridge underside at 4.6 m'
        meta['mountOffsetZ'] = 3.2
    else:
        raise ValueError(f'Unknown QN01 item: {item_id}')

    apply_all_modifiers_and_transforms(main_objs + detail_objs)
    write_wear_attrs(main_objs + detail_objs, item_id, meta)
    return main_objs, detail_objs, meta


def write_wear_attrs(objs, item_id, meta):
    """r2: point attributes the materials read (build_qn01_lib.wood_mat, plaster): gz = height above the room floor once
    mounted, tv = one shade per piece (kept where a builder already wrote one per stone / slab), wr = worn by hands and
    feet (door pulls, the meeting stiles, the middle of the threshold)."""
    mount = meta.get('mountOffsetZ', 0.0) - (0.15 if 'Floor' in item_id else 0.0)
    door = item_id.startswith('QN01_Door')
    for o in objs:
        if o.type != 'MESH':
            continue
        me = o.data
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3)
        x, z = co[:, 0], co[:, 2]
        for nm, vals in (('gz', z + mount),
                         ('wr', (np.maximum(np.exp(-((np.abs(x) - 0.09) ** 2 / 0.12 ** 2 + (z - 1.13) ** 2 / 0.24 ** 2)) * ('_Leaf' in o.name),
                                            np.exp(-(x / 0.24) ** 2) * (z > 0.07) * ('Threshold' in o.name)) if door else np.zeros(len(z))))):
            if nm in me.attributes:
                me.attributes.remove(me.attributes[nm])
            me.attributes.new(nm, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(vals, np.float32))
        if 'tv' not in me.attributes:
            me.attributes.new('tv', 'FLOAT', 'POINT').data.foreach_set(
                'value', np.full(len(z), (zlib.crc32(o.name.encode()) % 1000) / 999.0, np.float32))


SOOT = {   # (kind, (a, b, cx, d, e, cy)): room_x = a*x + b*y + cx, room_y = d*x + e*y + cy, as placed in QN03a
    'QN01_Wall_Solid_SootR': ('solid', (1.0, 0.0, 3.0, 0.0, 1.0, 2.825)),
    'QN01_Wall_Solid_SootL': ('solid', (-1.0, 0.0, 2.0, 0.0, -1.0, 2.825)),
    'QN01_Wall_Corner_Soot': ('corner', (-1.0, 0.0, 4.0, 0.0, -1.0, 2.5)),
}

ALL_ITEMS = [
    'QN01_Wall_Solid_Old',
    'QN01_Wall_Solid_New',
    'QN01_Wall_Half_Old',
    'QN01_Wall_Half_New',
    'QN01_Wall_Window_Old',
    'QN01_Wall_Window_New',
    'QN01_Wall_Door_Old',
    'QN01_Wall_Door_New',
    'QN01_Wall_Corner_Old',
    'QN01_Wall_Corner_New',
    'QN01_Floor_Flagstone',
    'QN01_Floor_Flagstone_Edge',
    'QN01_Floor_Flagstone_Corner',
    'QN01_Floor_PackedEarth',
    'QN01_Door_A',
    'QN01_Door_B',
    'QN01_Window_A',
    'QN01_Window_B',
    'QN01_Roof_8x6',
    'QN01_Roof_9x6',
    'QN01_Wall_Solid_SootR',
    'QN01_Wall_Solid_SootL',
    'QN01_Wall_Corner_Soot',
]


def build_showcase():
    """把全部 16 件 QN01 模組陳列於單一展示檔，並測試相鄰牆段無縫拼合。"""
    reset_scene()
    placements = [
        # 第一排（y = 0）：6 款牆段中，實牆 Old + 窗洞 Old + 門洞 Old 緊密相接驗證無縫拼合
        ('QN01_Wall_Solid_Old', (-2.50, 0.0, 0.0)),
        ('QN01_Wall_Window_Old', (-1.50, 0.0, 0.0)),
        ('QN01_Wall_Door_Old', (0.00, 0.0, 0.0)),
        ('QN01_Wall_Solid_New', (2.00, 0.0, 0.0)),
        ('QN01_Wall_Window_New', (3.00, 0.0, 0.0)),
        ('QN01_Wall_Door_New', (4.50, 0.0, 0.0)),
        # 第二排（y = -3.2）：兩款牆角、兩款門、兩款窗、兩款地面
        ('QN01_Wall_Corner_Old', (-4.2, -3.2, 0.0)),
        ('QN01_Wall_Corner_New', (-2.6, -3.2, 0.0)),
        ('QN01_Door_A', (-0.8, -3.2, 0.0)),
        ('QN01_Door_B', (0.8, -3.2, 0.0)),
        ('QN01_Window_A', (2.4, -3.2, 0.0)),
        ('QN01_Window_B', (3.8, -3.2, 0.0)),
        ('QN01_Floor_Flagstone', (-1.4, -6.2, 0.0)),
        ('QN01_Floor_PackedEarth', (1.4, -6.2, 0.0)),
        # 後排（y = +5.5）：兩組屋架（8×6 與 9×6）
        ('QN01_Roof_8x6', (-4.8, 5.5, 0.0)),
        ('QN01_Roof_9x6', (5.0, 5.5, 0.0)),
    ]
    for item_id, loc in placements:
        col = lib.ensure_collection(item_id)
        main_objs, det_objs, _ = build_module_to_scene(item_id, col=col)
        off = Vector(loc)
        for o in main_objs + det_objs:
            o.location += off
    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    out_blend = BLEND_DIR / 'QN01_Kit_Showcase.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    print(f'[QN01] Saved showcase: {out_blend}', flush=True)


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    only = []
    no_showcase = '--no-showcase' in args
    if '--only' in args:
        idx = args.index('--only') + 1
        while idx < len(args) and not args[idx].startswith('--'):
            only.append(args[idx])
            idx += 1

    targets = only if only else ALL_ITEMS
    BLEND_DIR.mkdir(parents=True, exist_ok=True)

    for item_id in targets:
        reset_scene()
        main_objs, det_objs, meta = build_module_to_scene(item_id)
        tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in main_objs + det_objs)
        pts = [o.matrix_world @ Vector(c) for o in main_objs + det_objs for c in o.bound_box]
        mn = Vector([min(p[i] for p in pts) for i in range(3)])
        mx = Vector([max(p[i] for p in pts) for i in range(3)])
        out_path = BLEND_DIR / f'{item_id}.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(out_path))
        print(f'[QN01] {item_id}: size={[round(v, 3) for v in (mx - mn)]} minZ={mn.z:.3f} tris={tris}', flush=True)

    if not no_showcase and not only:
        build_showcase()


if __name__ == '__main__':
    main()
