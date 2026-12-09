"""QN04b 陶器店靠牆的高木層架（寬 2.0、高 2.0 m）3 款。對照 art/references/QN04b/shelf-three-view-cand-1.png 與 prompt.txt。

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn04b.py -- Shelf_A [Shelf_B Shelf_C]
  build(<款>) 在目前場景建好，回傳 (root, main_objs, detail_objs, meta)；原點底部中心 z = 0，正面 -Y，背面貼牆（+Y）。

四支方立柱，每一層兩根側檔（前後柱之間，出頭榫凸出柱外 2 公分），層板擱在側檔上、中段被壓得下彎；層距一高一低。
  Shelf_A 五層、背面交叉斜撐（三視圖這款）
  Shelf_B 四層、較深、最底層離地 0.25 m、背面一根長斜撐
  Shelf_C 六層較密、右前柱下墊一塊磚、頂層一塊是換過的淺色新板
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


def brace(name, root, mat, p0, p1, y, sec=(0.075, 0.020), seed=1):
    """A flat diagonal board on the back, from p0 to p1 (x, z), its face in the XZ plane at depth y."""
    p0, p1 = Vector((p0[0], y, p0[1])), Vector((p1[0], y, p1[1]))
    ax = p1 - p0
    o = F.hewn_timber(root, name, (0, 0, 0), (ax.length, sec[1], sec[0]), mat, grain_axis='X', bevel=0.004,
                      wobble=0.0012, seed=seed)
    ang = math.atan2(ax.z, ax.x)
    o.data.transform(Matrix.Translation((p0 + p1) / 2) @ Matrix.Rotation(-ang, 4, 'Y'))
    return o


def shelf(tag, W=2.0, H=2.0, D=0.45, levels=(0.10, 0.48, 0.80, 1.36, 1.93), post=0.082, plank_t=0.048,
          sags=None, back='X', brick_under=None, new_board=None, stain=(0.66, 0.52, 0.38), seed=0):
    root = F.make_empty(f'QN04b_{tag}_Root')
    m = qb.teahouse_wood(f'M_QN04b_{tag}_Wood', stain=stain)
    m_new = qb.teahouse_wood(f'M_QN04b_{tag}_NewWood', fresh=0.6) if new_board is not None else None
    rng = random.Random(seed)
    parts = []
    px, py = W / 2 - post / 2, D / 2 - post / 2
    lift = {}
    if brick_under is not None:   # one post stands on a brick (the floor sloped)
        bx, by = brick_under[0] * px, brick_under[1] * py
        brick_h = 0.053
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * 0.12, v.co.y * 0.115, (v.co.z + 0.5) * brick_h))
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.004, segments=1, affect='EDGES')
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        parts.append(F.finalize_bmesh(bm, 'Brick', root, qb.tile_shard_mat(f'M_QN04b_{tag}_Brick'), grain_axis='X', tv_val=0.5,
                                      smooth=False, seed=seed + 3, loc=(bx, by, 0.0)))
        lift[brick_under] = brick_h
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        z0 = lift.get((sx, sy), 0.0)
        hh = H - z0 + 0.0                       # a post on a brick is that much shorter; the tops stay level
        parts.append(F.hewn_timber(root, f'Post_{i}', (sx * px, sy * py, z0 + hh / 2), (post, post, hh), m, grain_axis='Z',
                                   bevel=0.006, wobble=0.0016, seed=seed + 10 + i, tv=0.35 + 0.1 * i, ground_flat=True))
    rail = (0.040, 0.056)
    for k, z in enumerate(levels):
        zr = z - plank_t / 2 - rail[1] / 2              # side rails just under the plank
        if k == len(levels) - 1:
            zr = min(zr, H - rail[1] / 2 - 0.012)
        for sx in (-1, 1):   # side rails run front-to-back through both posts; tenons stand 2 cm out front and back
            # tenons stand 2 cm out at the front only; at the back the rail stops inside the post, clear of the braces
            parts.append(F.hewn_timber(root, f'Rail_{k}{sx}', (sx * px, -0.0125, zr), (rail[0], D + 0.015, rail[1]), m, grain_axis='Y',
                                       bevel=0.004, wobble=0.0012, seed=seed + 30 + 2 * k + (sx > 0)))
        sag = (sags[k] if sags else 0.010) * (1.2 + 0.5 * rng.random())   # round 2: the sag reads from across the room
        mm = m_new if new_board == k else m
        zp = zr + rail[1] / 2 + plank_t / 2
        # the plank's long edges end inside the posts (half a post in from their faces), never on a post face
        parts.append(qb.slab(f'Shelf_{k}', root, mm, (W - 2 * post + 0.05, D - post, plank_t), (0, -0.004, zp), grain='X',
                             round_r=0.006, step=0.04, seed=seed + 50 + k, sag=sag,
                             wear_fn=lambda co: 0.6 if co.z > 0 and co.y < -0.15 else 0.1))
    yb = D / 2 + 0.010 + 0.0005
    lo, hi = levels[0] - 0.05, levels[-1] - 0.06
    if back == 'X':
        parts.append(brace('Brace_0', root, m, (-px, lo), (px, hi), yb, seed=seed + 70))
        parts.append(brace('Brace_1', root, m, (px, lo), (-px, hi), yb + 0.0205, seed=seed + 71))
    else:
        parts.append(brace('Brace_0', root, m, (-px, lo), (px, hi), yb, seed=seed + 70))
    return root, parts


def build_shelf_a():
    root, parts = shelf('Shelf_A', seed=0, sags=(0.004, 0.014, 0.010, 0.016, 0.008))
    return root, parts, [], {'name_zh': '陶器層架 A（五層、背面交叉撐）', 'size': '2.00 x 0.45 x 2.00 m',
                             'note': '四支方立柱，五層厚層板高低不一（0.10／0.48／0.80／1.36／1.93 m），層板擱在出頭的側檔上、中段被壓得下彎 4–16 mm；背面兩根交叉斜撐。'}


def build_shelf_b():
    root, parts = shelf('Shelf_B', D=0.52, levels=(0.25, 0.70, 1.22, 1.93), post=0.090, plank_t=0.052, back='/',
                        sags=(0.018, 0.012, 0.020, 0.006), stain=(0.60, 0.47, 0.35), seed=100)
    return root, parts, [], {'name_zh': '陶器層架 B（四層、較深、底層離地高）', 'size': '2.00 x 0.52 x 2.00 m',
                             'note': '較粗的立柱、較深的厚板，四層（0.25／0.70／1.22／1.93 m），最底下留空放大缸；背面一根長斜撐。'}


def build_shelf_c():
    root, parts = shelf('Shelf_C', levels=(0.14, 0.42, 0.70, 1.02, 1.32, 1.93), post=0.074, plank_t=0.042,
                        sags=(0.004, 0.012, 0.008, 0.015, 0.010, 0.004), brick_under=(1, -1), new_board=5,
                        stain=(0.70, 0.55, 0.40), seed=200)
    return root, parts, [], {'name_zh': '陶器層架 C（六層較密、一腳墊磚、換過頂板）', 'size': '2.00 x 0.45 x 2.00 m',
                             'note': '細一點的立柱、六層較密（0.14–1.93 m）；右前柱下墊一塊磚，頂層層板是換過的淺色新板；背面交叉斜撐。'}


ITEMS = {'Shelf_A': build_shelf_a, 'Shelf_B': build_shelf_b, 'Shelf_C': build_shelf_c}


def build(item):
    return ITEMS[item]()


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(ITEMS)
    for v in args:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        root, parts, det, meta = build(v)
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(c) for o in parts for c in o.bound_box]
        print('CHECK', v, 'min', [round(min(p[i] for p in pts), 3) for i in range(3)], 'max',
              [round(max(p[i] for p in pts), 3) for i in range(3)], 'tris', sum(len(o.data.polygons) for o in parts))
        BLEND_DIR.mkdir(exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / f'QN04b_{v}.blend'))
