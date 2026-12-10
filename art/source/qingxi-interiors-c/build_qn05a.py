"""QN05a 雜貨鋪殼的新構件：臨街的正面（Frontage，取代 4 公尺的牆）：左半是可拆的板門，右半是櫃檯窗口。殼的其他部分
用 QN01 套件拼（build_qn05a_layout.py）。對照 art/references/QN05a/frontage-three-view-cand-3.png 與 prompt.txt。

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn05a.py      (存 blend/QN05a_Frontage.blend)
  build('Frontage') 在目前場景建好，回傳 (root, main_objs, detail_objs, meta)。

原點在 4 m 開間的底部中心、牆中線上（跟 QN01 牆段一樣），-Y 是街、+Y 是室內。三支方柱（兩端和中間）、門楣、
門楣以上的木板壁和頂梁到 3.2 m（同 QN03a 的板門）。
  左半（板門）：帶槽門檻（中段踩凹）和帶槽門楣，左端三塊插板還在槽裡，三塊拆下的斜靠在它們的室內側。
  右半（櫃檯窗口）：1.0 m 高的厚檯板（深 0.48、前後都出頭、面磨亮），下面一排直立木板壁，上面一塊上緣掛在門楣外側的
  木板窗，用一根木棍從檯板外緣撐開約 65 度。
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
import build_qn03a as qa  # noqa: E402

BLEND_DIR = HERE / 'blend'
W, H = 4.0, 3.2
POST = qa.POST            # (0.18, 0.30)
SILL_H, LIP_H, GROOVE, HEAD_Z, BOARD = qa.SILL_H, qa.LIP_H, qa.GROOVE, qa.HEAD_Z, qa.BOARD
COUNTER_Z, COUNTER_T, COUNTER_D = 1.00, 0.060, 0.48


def build_frontage():
    root = F.make_empty('QN05a_Frontage_Root')
    m = qb.teahouse_wood('M_QN05a_FrontWood', stain=(0.42, 0.42, 0.43),
                         cuts=[(-1.7, -0.02, -0.4, -0.02, 0.0016)])
    m_top = qb.teahouse_wood('M_QN05a_CounterTop', stain=(0.50, 0.40, 0.30), burnished=True)   # polished by hands and goods
    parts = []
    px = W / 2 - POST[0] / 2
    for i, x in enumerate((-px, 0.0, px)):   # the middle post stops 1 cm into the wall plate (not up through it)
        hp = H if i != 1 else H - 0.15 + 0.01
        parts.append(F.hewn_timber(root, f'Post_{i}', (x, 0, hp / 2), (POST[0], POST[1], hp), m, grain_axis='Z', bevel=0.008,
                                   wobble=0.0018, seed=1500 + i, ground_flat=True))
    half = (W - 3 * POST[0]) / 2 + 0.04       # each bay between posts, 2 cm into each post
    xl, xr = -W / 4 + POST[0] / 4, W / 4 - POST[0] / 4   # bay centres
    # header right across, with its lips over the door half; the wall plate and transom boards above (as QN03a)
    head_h, plate_h = 0.16, 0.15
    span = W - 2 * POST[0] + 0.04
    parts.append(F.hewn_timber(root, 'Header', (0, 0, HEAD_Z + LIP_H + head_h / 2), (span, POST[1] - 0.034, head_h), m,
                               grain_axis='X', bevel=0.006, wobble=0.0015, seed=1510))
    for k, sy in enumerate((-1, 1)):
        parts.append(F.hewn_timber(root, f'HeadLip_{k}', (xl, sy * (GROOVE / 2 + 0.05), HEAD_Z + LIP_H / 2 + 0.004),
                                   (half - 0.022, 0.10, LIP_H + 0.008), m, grain_axis='X', bevel=0.004, wobble=0.001, seed=1512 + k))
    top0 = HEAD_Z + LIP_H + head_h
    parts.append(F.hewn_timber(root, 'WallPlate', (0, 0, H - plate_h / 2), (span, POST[1] - 0.034, plate_h), m, grain_axis='X',
                               bevel=0.006, wobble=0.0015, seed=1520))
    span_t = W - 2 * POST[0] - 0.004   # the transom boards stop 2 mm short of the end posts
    n = int(span_t / 0.24)
    pw = span_t / n
    for i in range(n):
        x = -span_t / 2 + pw * (i + 0.5)
        if abs(x) < POST[0] / 2 + pw / 2:   # the middle post runs up through here
            continue
        hh = (H - plate_h) - top0 + 0.035
        parts.append(F.hewn_timber(root, f'Transom_{i}', (x, -0.03 + 0.002 * (i % 2), top0 - 0.015 + hh / 2), (pw - 0.006, 0.03, hh),
                                   m, grain_axis='Z', bevel=0.003, wobble=0.0012, seed=1530 + i))
    # ---- left half: the plank door
    parts.append(qb.slab('Sill', root, m, (half, POST[1] - 0.034, SILL_H - 0.004), (xl, 0, SILL_H / 2 + 0.002), grain='X', round_r=0.012,
                         step=0.04, seed=1540, dip=0.010))
    for k, sy in enumerate((-1, 1)):
        parts.append(qb.slab(f'SillLip_{k}', root, m, (half - 0.012, 0.10, LIP_H), (xl, sy * (GROOVE / 2 + 0.05), SILL_H + LIP_H / 2 - 0.006),
                             grain='X', round_r=0.010, step=0.05, seed=1542 + k, dip=0.006))
    blen = HEAD_Z + 0.03 - (SILL_H - 0.02)
    x0 = xl - half / 2 + 0.02
    for i in range(3):
        b = qa.board(f'Board_{i}', root, m, blen, seed=1550 + i, tv=0.4 + 0.1 * i)
        b.location = (x0 + BOARD[0] * (i + 0.5) + 0.004 * i, 0.0, SILL_H - 0.02 + blen / 2)
        parts.append(b)
    for k in range(3):   # three taken out for the day, leaning on the inside of the three still in
        lean = math.radians(8.0 + 1.8 * k)
        L_ = blen - 0.012 * k
        b = qa.board(f'Loose_{k}', root, m, L_, seed=1560 + k, tv=0.3 + 0.15 * k)
        b.data.transform(Matrix.Rotation(-lean, 4, 'X'))
        foot_y = 0.02 + BOARD[1] / 2 + math.sin(lean) * L_ + (BOARD[1] / math.cos(lean) + 0.0005) * k
        bpy.context.view_layer.update()
        P = [v.co for v in b.data.vertices]
        b.location = (x0 + 0.30 + 0.08 * k, foot_y - max(p.y for p in P) + 0.01, -min(p.z for p in P))
        parts.append(b)
    # ---- right half: the counter window
    parts.append(qb.slab('LowSill', root, m, (half, POST[1] - 0.04, 0.12), (xr, 0, 0.062), grain='X', round_r=0.010, step=0.05, seed=1570))
    nb = int(half / 0.20)
    bw = half / nb
    for i in range(nb):   # vertical boards under the counter, on the wall line, a hair apart
        x = xr - half / 2 + bw * (i + 0.5)
        parts.append(F.hewn_timber(root, f'Under_{i}', (x, 0.0, 0.12 + (COUNTER_Z - COUNTER_T - 0.12) / 2 + 0.002),
                                   (bw - 0.005, 0.035, COUNTER_Z - COUNTER_T - 0.12), m, grain_axis='Z', bevel=0.003, wobble=0.0012,
                                   seed=1580 + i))
    for k, sy in enumerate((-1, 1)):   # two rails the boards are nailed to
        parts.append(F.hewn_timber(root, f'UnderRail_{k}', (xr, sy * 0.032, 0.42 + 0.28 * k), (half - 0.02, 0.028, 0.06), m,
                                   grain_axis='X', bevel=0.003, wobble=0.0010, seed=1590 + k))
    top = qb.slab('CounterTop', root, m_top, (half + 0.10, COUNTER_D, COUNTER_T), (xr, 0.02, COUNTER_Z - COUNTER_T / 2), grain='X',
                  round_r=0.018, step=0.03, seed=1600, dip=0.004, wear_fn=lambda co: 0.9 if co.z > 0 else 0.0,
                  cuts=[((-0.5, 0.05), (-0.2, 0.09), 0.0012), ((0.3, -0.12), (0.52, -0.10), 0.001)])
    parts.append(top)
    for k, sx in enumerate((-1, 1)):   # brackets under the street-side overhang
        bm = bmesh.new()
        pts = [(0, 0), (-0.17, 0), (0, -0.17)]
        vs = [[bm.verts.new((xr + sx * (half / 2 - 0.10) + dx, y, COUNTER_Z - COUNTER_T + z)) for y, z in pts] for dx in (-0.025, 0.025)]
        bm.faces.new(vs[0]); bm.faces.new(vs[1][::-1])
        for i in range(3):
            bm.faces.new((vs[0][i], vs[0][(i + 1) % 3], vs[1][(i + 1) % 3], vs[1][i]))
        for v in bm.verts:
            v.co.y -= POST[1] / 2 - 0.04
        parts.append(F.finalize_bmesh(bm, f'Bracket_{k}', root, m, grain_axis='Y', smooth=False, seed=1610 + k))
    # the shutter: hinged on the header's street face, swung out and up, held by a stick from the counter's front edge
    sh_w, sh_h, sh_t = half - 0.06, HEAD_Z - COUNTER_Z - 0.02, 0.032
    hinge = Vector((xr, -(POST[1] / 2) - 0.012, HEAD_Z + 0.02))
    open_a = math.radians(65.0)
    sh = root
    boards = []
    nsb = int(sh_w / 0.22)
    sbw = sh_w / nsb
    for i in range(nsb):
        x = -sh_w / 2 + sbw * (i + 0.5)
        o = F.hewn_timber(root, f'Shutter_{i}', (0, 0, 0), (sbw - 0.004, sh_t, sh_h), m, grain_axis='Z', bevel=0.003, wobble=0.0012,
                          seed=1620 + i)
        boards.append((o, Vector((x, 0, -sh_h / 2))))
    for k, zf in enumerate((0.18, 0.82)):   # two battens on the inside face
        o = F.hewn_timber(root, f'ShutterBatten_{k}', (0, 0, 0), (sh_w - 0.06, 0.028, 0.08), m, grain_axis='X', bevel=0.003,
                          wobble=0.001, seed=1640 + k)
        boards.append((o, Vector((0, sh_t / 2 + 0.012, -sh_h * zf))))   # 2 mm into the boards: nailed on, touching every one
    Rh = Matrix.Rotation(-open_a, 4, 'X')   # a negative turn about X lifts the hanging leaf outward (-Y) and up
    for o, off in boards:
        o.data.transform(Matrix.Translation(hinge) @ Rh @ Matrix.Translation(off))
        o.location = (0, 0, 0)
        parts.append(o)
    low_edge = hinge + Rh.to_3x3() @ Vector((0, sh_t / 2 + 0.03, -sh_h + 0.05))
    foot = Vector((xr + 0.35, -COUNTER_D / 2 + 0.03, COUNTER_Z))
    a = low_edge + Vector((0.35, 0, 0))
    d = (a - foot)
    stick = F.hewn_timber(root, 'PropStick', (0, 0, 0), (0.028, 0.028, d.length), m, grain_axis='Z', bevel=0.004, wobble=0.001, seed=1650)
    stick.data.transform(Matrix.Translation((foot + a) / 2) @ Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4())
    parts.append(stick)
    meta = {'name_zh': '雜貨鋪臨街的正面（4 m：板門＋櫃檯窗口）', 'size': '4.00 m bay, 3.20 m to the wall top', 'atlas': 2048,
            'note': '取代正面 4 公尺牆：三支方柱、門楣、門楣上木板壁和頂梁。左半是板門（帶槽門檻中段踩凹、帶槽門楣，三塊插板在槽裡、'
                    '三塊拆下的斜靠在室內側）；右半是櫃檯窗口：1.0 m 高、0.48 m 深的厚檯板（面磨亮、兩道舊刀痕，街側下面兩個三角托），'
                    '下面一排直立木板壁，上面一塊上緣掛在門楣外側的木板窗，用一根木棍從檯板撐開約 65 度。',
            'origin': 'bottom centre of the 4 m bay on the wall centre line (like a QN01 wall segment); -Y the street, +Y the room',
            'collision': True}
    return root, parts, [], meta


ITEMS = {'Frontage': build_frontage}


def build(item):
    return ITEMS[item]()


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    root, parts, det, meta = build_frontage()
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in parts for c in o.bound_box]
    print('CHECK Frontage min', [round(min(p[i] for p in pts), 3) for i in range(3)], 'max',
          [round(max(p[i] for p in pts), 3) for i in range(3)], 'tris', sum(len(o.data.polygons) for o in parts))
    BLEND_DIR.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / 'QN05a_Frontage.blend'))
