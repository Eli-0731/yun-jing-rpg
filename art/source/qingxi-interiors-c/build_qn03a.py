"""QN03a 茶屋殼的新構件：正面可拆的板門（PlankBay，取代 3 公尺的牆）。殼的其他部分用 QN01 套件拼（build_qn03a_layout.py）。
對照 art/references/QN03a/plankbay-three-view-cand-1.png 與 prompt.txt。

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn03a.py      (存 blend/QN03a_PlankBay.blend)
  build('PlankBay') 在目前場景建好，回傳 (root, main_objs, detail_objs, meta)。

原點在 3 m 開間的底部中心、牆中線上（跟 QN01 牆段一樣），-Y 是街、+Y 是室內。地上一根帶槽門檻（兩道唇，中間 5 cm 槽），
上面一根帶槽門楣，兩支方柱；左端三塊插板還在槽裡；五塊拆下來的板斜靠在那三塊的室內側；門楣以上一段木板壁和頂梁到 3.2 m。
"""
from pathlib import Path
import math
import random
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import qn_furn as F       # noqa: E402
import build_qn03b as qb  # noqa: E402

BLEND_DIR = HERE / 'blend'
W, H = 3.0, 3.2
POST = (0.18, 0.30)          # post width (x), depth (y)
SILL_H, LIP_H, GROOVE = 0.10, 0.045, 0.050
HEAD_Z = 2.40                # underside of the header lips
BOARD = (0.28, 0.040)


def board(name, root, m, length, seed, tv=0.5):
    """A loose door board standing on end (along Z), its face toward -Y; worn notch marks near the top."""
    o = qb.slab(name, root, m, (length, BOARD[0], BOARD[1]), (0, 0, 0), grain='X', round_r=0.006, step=0.05, seed=seed,
                tv=tv)
    o.data.transform(Matrix.Rotation(math.pi / 2, 4, 'Y') @ Matrix.Rotation(math.pi / 2, 4, 'X'))   # X -> -Z (up), width X, thick Y
    return o


def build_plank_bay():
    root = F.make_empty('QN03a_PlankBay_Root')
    m = qb.teahouse_wood('M_QN03a_PlankWood', stain=(0.40, 0.43, 0.46),   # weathered grey (the shared grade adds warmth back)
                         cuts=[(-0.9, -0.02, -0.4, -0.02, 0.0016)])   # sill worn hollow line
    parts = []
    px = W / 2 - POST[0] / 2
    for i, sx in enumerate((-1, 1)):
        parts.append(F.hewn_timber(root, f'Post_{i}', (sx * px, 0, H / 2), (POST[0], POST[1], H), m, grain_axis='Z', bevel=0.008,
                                   wobble=0.0018, seed=900 + i, ground_flat=True))
    span = W - 2 * POST[0] + 0.04                                    # 2 cm into each post
    # sill: a low base beam and two lips with the groove between them; the middle is trodden hollow
    parts.append(qb.slab('Sill', root, m, (span, POST[1] - 0.02, SILL_H - 0.004), (0, 0, SILL_H / 2 + 0.002), grain='X', round_r=0.012, step=0.04,   # 4 mm off the floor line: not the posts' foot plane
                         seed=910, dip=0.010))
    for k, sy in enumerate((-1, 1)):
        ly = sy * (GROOVE / 2 + 0.05)
        parts.append(qb.slab(f'SillLip_{k}', root, m, (span - 0.002, 0.10, LIP_H), (0, ly, SILL_H + LIP_H / 2 - 0.006), grain='X',
                             round_r=0.010, step=0.05, seed=912 + k, dip=0.006))
    # header with its two lips hanging down, then a board panel and a wall plate up to the wall top
    head_h = 0.16
    parts.append(F.hewn_timber(root, 'Header', (0, 0, HEAD_Z + LIP_H + head_h / 2), (span, POST[1] - 0.02, head_h), m,
                               grain_axis='X', bevel=0.006, wobble=0.0015, seed=920))
    for k, sy in enumerate((-1, 1)):
        parts.append(F.hewn_timber(root, f'HeadLip_{k}', (0, sy * (GROOVE / 2 + 0.05), HEAD_Z + LIP_H / 2 + 0.004),
                                   (span - 0.03, 0.10, LIP_H + 0.008), m, grain_axis='X', bevel=0.004, wobble=0.001, seed=922 + k))
    top0 = HEAD_Z + LIP_H + head_h
    plate_h = 0.15
    parts.append(F.hewn_timber(root, 'WallPlate', (0, 0, H - plate_h / 2), (span, POST[1] - 0.02, plate_h), m, grain_axis='X',
                               bevel=0.006, wobble=0.0015, seed=930))
    n = int(span / 0.24)
    pw = span / n
    for i in range(n):   # transom boards between header and wall plate, flush-ish on the street side
        x = -span / 2 + pw * (i + 0.5)
        hh = (H - plate_h) - top0 + 0.02
        parts.append(F.hewn_timber(root, f'Transom_{i}', (x, -0.03 + 0.002 * (i % 2), top0 - 0.01 + hh / 2), (pw - 0.004, 0.03, hh),
                                   m, grain_axis='Z', bevel=0.003, wobble=0.0012, seed=940 + i))
    # three boards still standing in the groove at the left end
    blen = HEAD_Z + 0.03 - (SILL_H - 0.02)
    x0 = -span / 2 + 0.02
    for i in range(3):
        b = board(f'Board_{i}', root, m, blen, seed=950 + i, tv=0.4 + 0.1 * i)
        b.location = (x0 + BOARD[0] * (i + 0.5) + 0.004 * i, 0.0, SILL_H - 0.02 + blen / 2)
        parts.append(b)
    # five boards taken out for the day, leaning on the inside of the three
    for k in range(5):
        lean = math.radians(8.0 + 1.6 * k)            # each board leans a little more than the one behind it
        L_ = blen - 0.01 * k
        b = board(f'Loose_{k}', root, m, L_, seed=960 + k, tv=0.3 + 0.12 * k)
        b.data.transform(Matrix.Rotation(-lean, 4, 'X'))   # foot toward +Y (into the room), top back against the boards
        foot_y = 0.02 + BOARD[1] / 2 + math.sin(lean) * L_ + (BOARD[1] / math.cos(lean) + 0.0005) * k
        bpy.context.view_layer.update()
        P = [v.co for v in b.data.vertices]
        zmin = min(p.z for p in P)
        ymax = max(p.y for p in P)
        b.location = (x0 + 0.30 + 0.075 * k - 0.03 * (k % 2), foot_y - ymax + 0.01, -zmin)   # fanned out so each reads
        parts.append(b)
    meta = {'name_zh': '茶屋正面可拆板門（3 m 開間）', 'size': '3.00 m bay, 3.20 m to the wall top',
            'note': '取代正面 3 公尺牆：兩支方柱、帶槽門檻（中段踩凹）、帶槽門楣、門楣上木板壁和頂梁；左端三塊插板在槽裡，五塊拆下的板斜靠在它們的室內側。',
            'origin': 'bottom centre of the 3 m bay on the wall centre line (like a QN01 wall segment); -Y the street, +Y the room',
            'collision': True}
    return root, parts, [], meta


ITEMS = {'PlankBay': build_plank_bay}


def build(item):
    return ITEMS[item]()


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    root, parts, det, meta = build_plank_bay()
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in parts for c in o.bound_box]
    print('CHECK PlankBay min', [round(min(p[i] for p in pts), 3) for i in range(3)], 'max',
          [round(max(p[i] for p in pts), 3) for i in range(3)], 'tris', sum(len(o.data.polygons) for o in parts))
    BLEND_DIR.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / 'QN03a_PlankBay.blend'))
