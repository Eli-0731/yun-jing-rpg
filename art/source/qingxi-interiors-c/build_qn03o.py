"""QN03o: the tea house's round tea table and its round stools (r5, 12-18), after art/references/QN03o/prompt.txt.

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn03o.py -- RoundTable Stool
  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn_items_export.py -- build_qn03o RoundTable

The same old tea-house wood as the square tables (build_qn03b.teahouse_wood). Each top is boards cut to the circle,
1.5 mm apart, their outer edge rounded; every joint sits a few millimetres into the part it meets, so no face lies
on another and nothing floats. Origin: the middle of the floor under the piece, z = 0 on the floor.
"""
from pathlib import Path
import math
import random
import sys
import bpy
import bmesh
from mathutils import Vector

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import qn_furn as F          # noqa: E402
import build_qn03b as qb     # noqa: E402
import build_qn03e as E      # noqa: E402

BLEND_DIR = HERE / 'blend'


def _ref(f):
    return f'art/references/QN03o/prompt.txt ({f})'


ITEM_SPEC = {   # item: (ID prefix, atlas px, collision box, reference)
    'RoundTable': ('QN03o', 2048, True, _ref('roundtable-three-view-cand-2.png')),
    'Stool': ('QN03o', 1024, True, _ref('stool-three-view-cand-1.png')),
}


def round_board(name, parent, mat, R, x0, x1, z0, z1, ch=0.006, step=0.012, ny=14, seed=1, tv=0.5, wear_fn=None):
    """One board of a round top: the strip x0..x1 of a disc of radius R, from z0 to z1, its grain along Y. A real grid
    on top and bottom; the outer (circular) edge rounded by ch, the seam edges straight."""
    nx = max(2, int(round((x1 - x0) / step)))
    def pt(i, j, Rr, z):
        x = x0 + (x1 - x0) * i / nx
        xc = max(-(Rr - 0.003), min(Rr - 0.003, x))
        yx = math.sqrt(max(Rr * Rr - xc * xc, 1e-6))
        return Vector((x, -yx + 2 * yx * j / ny, z))
    bm = bmesh.new()
    top = [[bm.verts.new(pt(i, j, R - ch, z1)) for j in range(ny + 1)] for i in range(nx + 1)]
    bot = [[bm.verts.new(pt(i, j, R, z0)) for j in range(ny + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(ny):
            bm.faces.new((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]))
            bm.faces.new((bot[i][j + 1], bot[i + 1][j + 1], bot[i + 1][j], bot[i][j]))
    loop = [(i, 0) for i in range(nx + 1)] + [(nx, j) for j in range(1, ny + 1)] + \
           [(i, ny) for i in range(nx - 1, -1, -1)] + [(0, j) for j in range(ny - 1, 0, -1)]
    mid = [bm.verts.new(pt(i, j, R, z1 - ch)) for (i, j) in loop]
    for k in range(len(loop)):
        k2 = (k + 1) % len(loop)
        (i, j), (i2, j2) = loop[k], loop[k2]
        bm.faces.new((bot[i][j], bot[i2][j2], mid[k2], mid[k]))
        bm.faces.new((mid[k], mid[k2], top[i2][j2], top[i][j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    return F.finalize_bmesh(bm, name, parent, mat, grain_axis='Y', tv_val=tv, wear_fn=wear_fn, smooth=False, seed=seed)


def round_top(tag, root, mat, R, T, z_top, widths, seed, wear_fn):
    gap = 0.0015
    scale = 2 * R / (sum(widths) + gap * (len(widths) - 1))
    x = -R
    parts = []
    for i, w in enumerate(widths):
        w *= scale
        parts.append(round_board(f'{tag}_{i}', root, mat, R, x, x + w, z_top - T, z_top, seed=seed + i,
                                 tv=0.35 + 0.3 * random.Random(seed + i).random(), wear_fn=wear_fn))
        x += w + gap
    return parts


def build_roundtable():
    """A round tea table 0.9 m across and 0.76 m tall: a top of three boards, two battens under it, a plain square
    apron, four square legs splayed a little, and a ring of stretchers near the floor (front pair a little lower than
    the side pair)."""
    root = F.make_empty('QN03o_RoundTable_Root')
    R, H, T = 0.45, 0.76, 0.045
    zt = H - T
    rings = [(0.13, 0.11, 0.043, 0.0045, 0.85), (-0.17, -0.06, 0.040, 0.004, 0.65), (0.04, -0.23, 0.037, 0.0035, 0.5),
             (-0.06, 0.24, 0.041, 0.004, 0.45)]
    m_top = qb.teahouse_wood('M_QN03o_TableTop', rings=rings)
    m = qb.teahouse_wood('M_QN03o_TableFrame')
    worn = lambda co: 0.85 if co.z > H - 0.004 and math.hypot(co.x, co.y) < 0.30 else (0.7 if co.z > H - 0.012 else 0.15)
    parts = round_top('TopBoard', root, m_top, R, T, H, (0.29, 0.32, 0.29), 11, worn)
    lx, leg, splay = 0.275, 0.060, 0.040
    tops, bots = {}, {}
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        top = Vector((sx * lx, sy * lx, zt - 0.020))          # its 3 cm overrun ends 1 cm inside the top boards
        bot = Vector((sx * (lx + splay), sy * (lx + splay), 0.0))
        tops[(sx, sy)], bots[(sx, sy)] = top, bot
        parts.append(qb.leg_between(f'Leg_{i}', root, m, top, bot, (leg, leg), seed=21 + i, tv=0.4 + 0.08 * i))

    def on_leg(k, z):
        a, b = tops[k], bots[k]
        return b + (a - b) * ((z - b.z) / (a.z - b.z))
    ap_t, ap_h = 0.024, 0.085
    out = lx + leg / 2 - 0.010
    az = zt + 0.004 - ap_h / 2                                # its top 4 mm into the boards
    span = 2 * lx + 0.02
    for i, (cx, cy, ax) in enumerate(((0, -(out - ap_t / 2), 'X'), (0, out - ap_t / 2, 'X'),
                                      (-(out - ap_t / 2), 0, 'Y'), (out - ap_t / 2, 0, 'Y'))):
        size = (span, ap_t, ap_h) if ax == 'X' else (ap_t, span, ap_h - 0.012)
        parts.append(F.hewn_timber(root, f'Apron_{i}', (cx, cy, az if ax == 'X' else az - 0.001), size, m, grain_axis=ax,
                                   bevel=0.003, wobble=0.0008, seed=31 + i))
    inner = out - ap_t - 0.003
    for i, y in enumerate((-0.15, 0.15)):                    # battens across the boards, inside the apron
        parts.append(F.hewn_timber(root, f'Batten_{i}', (0, y, zt + 0.003 - 0.011), (2 * inner, 0.045, 0.022), m,
                                   grain_axis='X', bevel=0.003, wobble=0.0006, seed=37 + i))
    st = (0.034, 0.028)
    k = 0
    for (a, b, z, ax) in (((-1, -1), (1, -1), 0.108, 'X'), ((-1, 1), (1, 1), 0.108, 'X'),
                          ((-1, -1), (-1, 1), 0.134, 'Y'), ((1, -1), (1, 1), 0.134, 'Y')):
        p, q = on_leg(a, z), on_leg(b, z)
        c = (p + q) / 2
        ln = (q - p).length + 0.02
        size = (ln, st[0], st[1]) if ax == 'X' else (st[0], ln, st[1])
        parts.append(F.hewn_timber(root, f'Stretcher_{k}', (c.x, c.y, c.z), size, m, grain_axis=ax, bevel=0.004,
                                   wobble=0.0012, seed=51 + k, tv=0.3, wear_fn=lambda co: 0.6 if co.z > 0 else 0.0))
        k += 1
    meta = {'name_zh': '圓茶桌', 'size': '0.90 x 0.90 x 0.76 m', 'collision': True,
            'note': '茶屋的舊木圓茶桌：三塊寬板拼的圓桌面（板縫 1.5 mm、外緣倒圓），桌面下兩條穿帶和一圈素面牙條，四支方腿略外張，'
                    '近地一圈橫棖（前後比左右低一點）。桌面中間被杯子和手肘磨淡，四圈茶漬；配四張 QN03o_Stool。'}
    return root, parts, [], meta


def build_stool():
    """A round stool 0.38 m across and 0.42 m tall: a thick seat of two boards, four round legs splayed outward, and two
    rings of round stretchers (front and back pairs a little lower than the side pairs, so they pass)."""
    root = F.make_empty('QN03o_Stool_Root')
    R, H, T = 0.19, 0.42, 0.050
    zs = H - T
    m_top = qb.teahouse_wood('M_QN03o_StoolSeat')
    m = qb.teahouse_wood('M_QN03o_StoolFrame')
    worn = lambda co: 0.85 if co.z > H - 0.004 and math.hypot(co.x, co.y) < 0.11 else (0.6 if co.z > H - 0.012 else 0.2)
    parts = round_top('Seat', root, m_top, R, T, H, (0.5, 0.5), 61, worn)
    lx, splay = 0.100, 0.058
    tops, bots = {}, {}
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        top = Vector((sx * lx, sy * lx, zs - 0.025))          # its 3 cm overrun ends 5 mm inside the seat
        bot = Vector((sx * (lx + splay), sy * (lx + splay), 0.0))
        tops[(sx, sy)], bots[(sx, sy)] = top, bot
        parts.append(qb.round_leg_between(f'Leg_{i}', root, m, top, bot, 0.0215, 0.0250, seed=71 + i, tv=0.4 + 0.08 * i))

    def on_leg(k, z):
        a, b = tops[k], bots[k]
        return b + (a - b) * ((z - b.z) / (a.z - b.z))
    k = 0
    for zf, zsd in ((0.115, 0.142), (0.235, 0.262)):
        for (a, b, z) in (((-1, -1), (1, -1), zf), ((-1, 1), (1, 1), zf), ((-1, -1), (-1, 1), zsd), ((1, -1), (1, 1), zsd)):
            p, q = on_leg(a, z), on_leg(b, z)
            d = (q - p).normalized()
            p2, q2 = p + d * 0.022, q - d * 0.022              # the 3 cm overrun stops 8 mm past each leg's axis
            parts.append(qb.round_leg_between(f'Stretcher_{k}', root, m, q2, p2, 0.0130, 0.0130, seed=81 + k, tv=0.3,
                                              cut_z=-1.0, sides=8))
            k += 1
    meta = {'name_zh': '圓凳', 'size': '0.38 x 0.38 x 0.42 m', 'collision': True,
            'note': '配圓茶桌的舊木圓凳：兩塊板拼的厚凳面（外緣倒圓），四支圓腿外張，兩層一圈的圓橫棖（前後比左右低一點，互不相碰）。'
                    '凳面中間磨淡；配 QN03o_RoundTable。'}
    return root, parts, [], meta


ITEMS = {'RoundTable': build_roundtable, 'Stool': build_stool}


def build(item):
    root, parts, det, meta = ITEMS[item]()
    bpy.context.view_layer.update()
    for o in parts + det:
        if o.type == 'MESH':
            E.clean(o)
    return root, parts, det, meta


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(ITEMS)
    BLEND_DIR.mkdir(exist_ok=True)
    for it in args:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        root, parts, det, meta = build(it)
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(c) for o in parts for c in o.bound_box]
        mn = [round(min(p[i] for p in pts), 3) for i in range(3)]
        mx = [round(max(p[i] for p in pts), 3) for i in range(3)]
        print('CHECK', it, 'min', mn, 'max', mx, 'tris', sum(len(o.data.polygons) for o in parts))
        bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / f'{ITEM_SPEC[it][0]}_{it}_preview.blend'))
