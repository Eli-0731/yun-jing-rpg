"""QN05b 雜貨鋪的貨 12 件。對照 art/references/QN05b/shelves-vats-three-view-cand-1.png、hanging-three-view-cand-1.png、
smallgoods-three-view-cand-3.png 與 prompt.txt。

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn05b.py -- <件> ...   (存 blend/QN05b_<件>.blend)
  build(<件>) 在目前場景建好那一件（原點底部中心 z = 0、正面 -Y），回傳 (root, main_objs, detail_objs, meta)。

  Shelf_A    高竹貨架（寬 1.6、高 2.0、深 0.45 m）：竹竿框、麻繩綁紮、四層剖竹條層板，背面交叉斜撐
  Shelf_B    矮寬竹貨架（寬 1.8、高 1.2、深 0.5 m）：三層，兩側往外張，整架往右歪一點，中層斷一根竹條
  RiceVat_A  大木桶米缸（徑 0.6、高 0.7 m）：桶板、兩道竹箍，圓木蓋推開一半，蓋上一支木米升，桶裡白米
  RiceVat_B  小木桶米缸（徑 0.45、高 0.5 m）：三道竹箍、竹編圓蓋
  HangPole   掛貨竹竿（2.3 m）：兩條麻繩吊在相鄰兩榀屋架的大樑底下，五支木鉤
  Rope       麻繩三捆（粗、中、細）一起掛在一支鉤上
  Sandals    一串五雙草鞋
  Hats       四頂竹葉斗笠疊著吊
  Incense    一束立著的香（紅紙箍、香腳染紅）和兩捆躺著的
  Candles    一捆六支紅蠟燭（麻繩綁）和兩支散的
  SaltJar    矮胖褐釉鹽罐：木蓋、口沿鹽霜、靠著一支小木勺
  OilPot     高窄口黑褐釉油壺：竹勺橫擱在壺口，一邊流下一道油漬
沒有字。掛的貨原點在最低點、頂上是掛環（HOOK_TOP 寫在 meta 裡），layout 掛到竹竿的鉤上。
"""
from pathlib import Path
import math
import random
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, noise

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import qn_furn as F           # noqa: E402
import qn_ruin as Q           # noqa: E402
import qn_ceramic as C        # noqa: E402
import build_qn03b as qb      # noqa: E402
import build_qn03c as qc      # noqa: E402
import build_qn04c as q4      # noqa: E402
import qn_scan as S           # noqa: E402

BLEND_DIR = HERE / 'blend'
MM = 0.001
# the hanging pole: hooks along it (local x) and the height (local z, above the pole's lowest point) a hung thing's loop sits at
POLE_LEN, ROPE_SPAN, ROPE_LEN = 2.30, 2.075, 0.85
HOOK_X = (-0.80, -0.40, 0.0, 0.40, 0.80)
HOOK_SEAT = 0.018


def _mats():
    return {'b': qc.bamboo_mat('M_QN05b_Bamboo'), 'bd': qc.bamboo_mat('M_QN05b_BambooDark', dark=True),
            'rope': qb.rope_mat('M_QN05b_HempRope')}


# ------------------------------------------------------------------ bamboo pieces
def culm(name, p0, p1, r, mat, root, node=0.30, seed=0, sides=8):
    """A bamboo pole from p0 to p1: a little thicker at each node, slightly tapered."""
    p0, p1 = Vector(p0), Vector(p1)
    L_ = (p1 - p0).length
    n = max(4, int(L_ / 0.05))
    rng = random.Random(seed)
    off = rng.uniform(0, node)
    pts, rad = [], []
    for i in range(n + 1):
        s = L_ * i / n
        k = ((s + off) % node) / node
        bump = 0.10 * math.exp(-((min(k, 1 - k)) / 0.08) ** 2)
        pts.append(p0.lerp(p1, i / n))
        rad.append(r * (1.0 - 0.06 * i / n) * (1.0 + bump))
    return qc.tube(name, pts, rad, mat, root, sides=sides)


def lash(name, root, mat, c, ax, r, turns=2, seed=0):
    """A cord bound round a pole at c (pole axis ax), a couple of turns, tight."""
    ax = Vector(ax).normalized()
    u = ax.orthogonal().normalized()
    v = ax.cross(u)
    pts = []
    n = 8 * turns
    for i in range(n + 1):
        a = math.tau * i / 8
        pts.append(Vector(c) + (u * math.cos(a) + v * math.sin(a)) * (r + 0.0035) + ax * (0.008 * i / 8 - 0.008 * turns / 2))
    bm = bmesh.new()
    Q.thread(bm, pts, r=0.0042, sides=4)   # thick enough to read as the cross-bound lashings of the three-view
    return Q.mesh_from(bm, name, root, mat, seed=seed)


def slat(name, root, mat, x0, x1, y, z, w=0.034, t=0.0045, sag=0.004, broken=None, seed=0):
    """A split-bamboo slat along X, the round (outer skin) up: a shallow arc section with its inside face."""
    bm = bmesh.new()
    k = 3
    arc = 1.0
    R = w / (2 * math.sin(arc / 2))
    sec = [(R * math.sin(-arc / 2 + arc * j / k), R * math.cos(-arc / 2 + arc * j / k) - R * math.cos(arc / 2)) for j in range(k + 1)]
    sec += [((R - t) * math.sin(arc / 2 - arc * j / k), (R - t) * math.cos(arc / 2 - arc * j / k) - R * math.cos(arc / 2)) for j in range(k + 1)]
    nu = 10
    rings = []
    rng = random.Random(seed)
    tw = rng.uniform(-0.15, 0.15)
    for i in range(nu + 1):
        s = i / nu
        x = x0 + (x1 - x0) * s
        dz = -sag * math.sin(math.pi * s)
        a = tw * (s - 0.5)
        rings.append([bm.verts.new((x, y + yy * math.cos(a) - zz * math.sin(a), z + dz + yy * math.sin(a) + zz * math.cos(a)))
                      for yy, zz in sec])
    m = len(sec)
    for i in range(nu):
        for j in range(m):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % m], rings[i + 1][(j + 1) % m], rings[i + 1][j]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    return F.finalize_bmesh(bm, name, root, mat, grain_axis='X', smooth=True, seed=seed)


def bamboo_shelf(tag, W, H, D, tiers, lean=0.0, splay=0.0, broken=None, seed=0, brace=True):
    root = F.make_empty(f'QN05b_{tag}_Root')
    M = _mats()
    parts = []
    rp, rr, rc = 0.022, 0.015, 0.014
    hx = W / 2 - rp
    post_xy = {}

    def post_at(sx, sy, z):
        """Where post (sx, sy) is at height z: splayed out at the foot (y), leaning in x with height."""
        y = sy * (D / 2 - rp + splay * (1 - z / H))
        return Vector((sx * hx + lean * z / H, y, z))
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(culm(f'Post_{sx}{sy}', post_at(sx, sy, 0.0), post_at(sx, sy, H), rp, M['b'], root, seed=seed + 3 * sx + sy))
    levels = list(tiers) + [H - 0.03]
    for t_i, z in enumerate(levels):
        top = t_i == len(levels) - 1
        for sy in (-1, 1):   # front and back rails along X, through the posts
            a, b = post_at(-1, sy, z + 0.022), post_at(1, sy, z + 0.022)
            a.x -= 0.03; b.x += 0.03
            parts.append(culm(f'Rail_{t_i}{sy}', a, b, rr, M['b'], root, seed=seed + 20 + t_i * 2 + sy))
            for sx, p in ((-1, a), (1, b)):
                parts.append(lash(f'Lash_{t_i}{sx}{sy}', root, M['rope'], post_at(sx, sy, z + 0.022), post_at(sx, sy, 1.0) - post_at(sx, sy, 0.0),
                                  rp, seed=seed + 40 + t_i * 4 + sx + sy))
        if top:
            continue
        xs_c = (-1.0, 0.0, 1.0)
        for c_i, f in enumerate(xs_c):   # cross rails along Y under the slats: at both ends and the middle
            x = f * (hx - 0.035) + lean * z / H
            ya, yb = post_at(-1, -1, z).y, post_at(-1, 1, z).y
            parts.append(culm(f'Cross_{t_i}{c_i}', (x, ya + 0.01, z - 0.004), (x, yb - 0.01, z - 0.004), rc, M['b'], root, seed=seed + 60 + t_i * 3 + c_i))
        ya, yb = post_at(-1, -1, z).y + 0.035, post_at(-1, 1, z).y - 0.035
        n = int((yb - ya) / 0.036)
        for k in range(n + 1):
            y = ya + (yb - ya) * k / n
            x0, x1 = -hx - 0.01 + lean * z / H, hx + 0.01 + lean * z / H
            zz = z + rc - 0.004 + 0.0005 * (k % 2)
            if broken and broken == (t_i, k):   # one slat snapped in the middle: two pieces, the inner ends dropped
                parts.append(slat(f'Slat_{t_i}_{k}a', root, M['b'], x0, -0.06, y, zz, sag=0.0, seed=seed + 100 + k))
                parts[-1].data.transform(Matrix.Translation((x0, y, zz)) @ Matrix.Rotation(-0.035, 4, 'Y') @ Matrix.Translation((-x0, -y, -zz)))
                parts.append(slat(f'Slat_{t_i}_{k}b', root, M['b'], 0.03, x1, y, zz, sag=0.0, seed=seed + 101 + k))
                parts[-1].data.transform(Matrix.Translation((x1, y, zz)) @ Matrix.Rotation(-0.05, 4, 'Y') @ Matrix.Translation((-x1, -y, -zz)))
                continue
            parts.append(slat(f'Slat_{t_i}_{k}', root, M['b'], x0, x1, y, zz, sag=0.006, seed=seed + 100 + t_i * 40 + k))
    if brace:   # crossed diagonals on the back
        yb = post_at(-1, 1, H * 0.5).y + 0.026   # against the back posts (post 22 mm + brace 11 mm)
        z0, z1 = levels[0] + 0.06, levels[-2] - 0.06
        for k, (xa, xb) in enumerate(((-hx + 0.012, hx - 0.012), (hx - 0.012, -hx + 0.012))):
            parts.append(culm(f'Brace_{k}', (xa + lean * z0 / H, yb + 0.004 * k, z0), (xb + lean * z1 / H, yb + 0.004 * k, z1), 0.011, M['b'],
                              root, seed=seed + 90 + k))
    _ground(parts)
    return root, parts


def build_shelf_a():
    root, parts = bamboo_shelf('Shelf_A', 1.6, 2.0, 0.45, (0.16, 0.72, 1.30, 1.90), seed=500)   # the top board just under the top rails
    return root, parts, [], {'name_zh': '高竹貨架', 'size': '1.60 x 0.45 m, 2.00 m high', 'collision': True, 'atlas': 2048,
                             'note': '四支竹竿柱、每層前後兩根橫竿和三根托竿（兩端、中間）都用麻繩綁兩圈；四層剖竹條層板（最上一層在頂框下，竹皮朝上，'
                                     '中段微垂），背面交叉兩根斜撐，頂上一圈橫竿。'}


def build_shelf_b():
    root, parts = bamboo_shelf('Shelf_B', 1.8, 1.2, 0.5, (0.12, 0.55, 0.96), lean=0.035, splay=0.045, broken=(1, 6), seed=600, brace=False)
    return root, parts, [], {'name_zh': '矮寬竹貨架', 'size': '1.80 x 0.50 m, 1.20 m high', 'collision': True, 'atlas': 2048,
                             'note': '三層、兩側的竹柱往下外張（像梯子），整架往右歪 3.5 公分；中層中間一根竹條斷成兩截、斷頭往下掉。'}


# ------------------------------------------------------------------ rice barrels
def rice_mat(name='M_QN05b_Rice'):
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    g = F._nz(N, L, 420.0, detail=2, rough=0.5)
    c = F._ramp(N, L, g, [(0.35, (0.62, 0.60, 0.53)), (0.6, (0.80, 0.78, 0.71)), (0.8, (0.88, 0.86, 0.80))])
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.62
    L.new(F._bump(N, L, g, strength=0.7, dist=0.0015), B.inputs['Normal'])
    return m


def staves(root, mat, R0, Hh, n, bulge=0.05, t=0.018, seed=0, floor_z=0.05):
    """A barrel of n staves (each its own closed piece, a hairline apart), bulging a little, and its floor boards."""
    parts = []
    rng = random.Random(seed)
    gap = 0.0025

    def rad(z):
        return R0 * (1 + bulge * math.sin(math.pi * z / Hh))
    for k in range(n):
        a0 = math.tau * k / n + gap / R0
        a1 = math.tau * (k + 1) / n - gap / R0
        hh = Hh - rng.uniform(0.0, 0.004)
        bm = bmesh.new()
        nz, na = 8, 3
        rings = []
        for i in range(nz + 1):
            z = hh * i / nz
            ring = []
            for side, dr in ((0, 0.0), (1, -t)):
                for j in range(na + 1):
                    a = a0 + (a1 - a0) * (j / na if side == 0 else 1 - j / na)
                    rr = rad(z) + dr
                    ring.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
            rings.append(ring)
        m = len(rings[0])
        for i in range(nz):
            for j in range(m):
                bm.faces.new((rings[i][j], rings[i][(j + 1) % m], rings[i + 1][(j + 1) % m], rings[i + 1][j]))
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
        parts.append(F.finalize_bmesh(bm, f'Stave_{k}', root, mat, grain_axis='Z', smooth=True, seed=seed + k, tv_val=rng.random()))
    fl = F.make_lathe_bmesh([(rad(floor_z) - t + 0.0012, floor_z - 0.022), (rad(floor_z) - t + 0.0012, floor_z)], sides=48)   # let into the staves
    parts.append(F.finalize_bmesh(fl, 'Floor', root, mat, grain_axis='X', smooth=False, seed=seed + 50))
    return parts, rad


def hoop(name, root, mat, rad, z, w=0.016, seed=0):
    """A flat split-bamboo hoop round the barrel at z."""
    r = rad(z) + 0.004
    pts = [Vector((r * math.cos(math.tau * i / 48), r * math.sin(math.tau * i / 48), z)) for i in range(49)]
    o = qc.tube(name, pts, [0.0055] * 49, mat, root, sides=8, cap=False)
    o.data.transform(Matrix.Translation((0, 0, z)) @ Matrix.Diagonal((1, 1, w / 0.011, 1)) @ Matrix.Translation((0, 0, -z)))
    return o


def build_rice_vat_a():
    root = F.make_empty('QN05b_RiceVat_A_Root')
    M = _mats()
    m = qb.teahouse_wood('M_QN05b_VatWood', stain=(0.55, 0.43, 0.32))
    R0, Hh = 0.28, 0.70
    parts, rad = staves(root, m, R0, Hh, 20, seed=700)
    for k, z in enumerate((0.14, 0.56)):
        parts.append(hoop(f'Hoop_{k}', root, M['b'], rad, z, seed=710 + k))
    rr = rad(0.62) - 0.0165
    rice = F.make_lathe_bmesh([(rr, 0.57), (rr, 0.615), (rr * 0.6, 0.632), (0.03, 0.638)], sides=48, wobble_amp=0.003, wobble_freq=9)
    parts.append(F.finalize_bmesh(rice, 'Rice', root, rice_mat(), smooth=True, seed=720))
    # the lid: two planks and two battens, pushed half off toward +X, resting on the rim
    lid_r = rad(Hh) + 0.012
    lid = F.make_lathe_bmesh([(lid_r, 0.0), (lid_r, 0.026), (lid_r - 0.004, 0.030)], sides=56, wobble_amp=0.0015)
    lz = Hh - 0.0045   # resting on the tallest staves
    lo = F.finalize_bmesh(lid, 'Lid', root, m, grain_axis='X', smooth=True, seed=730, loc=(0.23, 0.04, lz))
    parts.append(lo)
    for k, y in enumerate((-0.11, 0.11)):
        parts.append(F.hewn_timber(root, f'LidBatten_{k}', (0.23, 0.04 + y, lz + 0.030 + 0.011), (lid_r * 1.5, 0.04, 0.024), m,
                                   grain_axis='X', bevel=0.003, wobble=0.001, seed=740 + k))
    # a wooden rice measure (a small square box with a handle) on the lid, between the battens
    sc_ = Vector((0.30, 0.04, lz + 0.0295))
    for k, (c, s) in enumerate((((0, 0, 0.004), (0.108, 0.106, 0.008)), ((0, -0.056, 0.037), (0.12, 0.008, 0.062)),
                                 ((0, 0.056, 0.037), (0.12, 0.008, 0.062)), ((-0.053, 0, 0.0355), (0.008, 0.100, 0.061)),
                                 ((0.053, 0, 0.0355), (0.008, 0.100, 0.061)), ((0.115, 0, 0.049), (0.12, 0.020, 0.014)))):
        parts.append(F.hewn_timber(root, f'Measure_{k}', tuple(sc_ + Vector(c)), s, m, bevel=0.002, wobble=0.0006, seed=750 + k))
    return root, parts, [], {'name_zh': '大木桶米缸', 'size': '0.60 m across, 0.70 m high (lid 0.76)', 'collision': True,
                             'origin_axis': 'origin at the barrel axis (the lid is pushed off toward +X)',
                             'note': '二十塊桶板（腰鼓微凸、塊塊色差）、兩道剖竹箍；裡面白米八分滿；圓木蓋（兩根壓條）往右推開一半擱在桶口，'
                                     '蓋上一只木米升。'}


def build_rice_vat_b():
    root = F.make_empty('QN05b_RiceVat_B_Root')
    M = _mats()
    m = qb.teahouse_wood('M_QN05b_VatWoodB', stain=(0.50, 0.40, 0.31))
    R0, Hh = 0.21, 0.50
    parts, rad = staves(root, m, R0, Hh, 16, bulge=0.06, seed=800)
    for k, z in enumerate((0.09, 0.25, 0.42)):
        parts.append(hoop(f'Hoop_{k}', root, M['b'], rad, z, seed=810 + k))
    # woven bamboo cover: a low dome, the weave in the straw-mat material laid out polar (u round, v out)
    cr = rad(Hh) + 0.015
    z0 = Hh + 0.003
    prof = [(cr * (1 - i / 8) + 0.004 * (i == 8), z0 + 0.07 * (1 - (1 - i / 8) ** 2)) for i in range(9)]
    bm = F.make_lathe_bmesh(prof, sides=48)
    uvl = bm.loops.layers.uv.new('GrainUV')
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uvl].uv = ((math.atan2(co.y, co.x) / math.tau) * 3 + 0.5, math.hypot(co.x, co.y) / cr)
    cover = F.finalize_bmesh(bm, 'Cover', root, Q.wicker_mat('M_QN05b_WovenCover', 'Wicker013', scale=(1.0, 2.0), hue=0.52, sat=0.95, val=0.8),
                             keep_existing_uv=True, smooth=True, seed=820)
    parts.append(cover)
    rim = [Vector((cr * math.cos(math.tau * i / 48), cr * math.sin(math.tau * i / 48), Hh + 0.006)) for i in range(49)]
    parts.append(qc.tube('CoverRim', rim, [0.008] * 49, M['bd'], root, sides=8, cap=False))
    return root, parts, [], {'name_zh': '小木桶米缸（竹編蓋）', 'size': '0.45 m across, 0.50 m high (cover 0.58)', 'collision': True,
                             'note': '十六塊桶板、三道剖竹箍，竹編圓蓋（低拱、一圈深色竹邊）蓋著。'}


# ------------------------------------------------------------------ hanging things
def build_hang_pole():
    root = F.make_empty('QN05b_HangPole_Root')
    M = _mats()
    m = qb.teahouse_wood('M_QN05b_HookWood', stain=(0.45, 0.36, 0.28))
    parts = []
    zp = 0.14   # pole centre above the hooks' lowest point
    parts.append(culm('Pole', (-POLE_LEN / 2, 0, zp), (POLE_LEN / 2, 0, zp), 0.022, M['b'], root, seed=900))
    for k, sx in enumerate((-1, 1)):   # the two hanging cords, a turn round the pole, straight up to the beam
        x = sx * ROPE_SPAN / 2
        parts.append(lash(f'PoleTie_{k}', root, M['rope'], (x, 0, zp), (1, 0, 0), 0.022, turns=3, seed=910 + k))
        bm = bmesh.new()
        Q.thread(bm, [Vector((x + 0.004 * sx, 0.0, zp + 0.026)), Vector((x + 0.004 * sx, 0.0, zp + ROPE_LEN))], r=0.0055, sides=6)
        parts.append(Q.mesh_from(bm, f'Hanger_{k}', root, M['rope'], seed=915 + k))
    for k, x in enumerate(HOOK_X):   # wooden hooks: a fork cut from a branch, hung over the pole by a cord loop
        pts = [Vector((x, 0.0, zp - 0.02)), Vector((x, 0.0, 0.05)), Vector((x + 0.004, 0.0, 0.012)), Vector((x + 0.025, 0.0, 0.0)),
               Vector((x + 0.045, 0.0, 0.020)), Vector((x + 0.050, 0.0, 0.045))]
        o = qc.tube(f'Hook_{k}', pts, [0.008, 0.008, 0.0075, 0.007, 0.0065, 0.006], m, root, sides=8)
        parts.append(o)
        parts.append(lash(f'HookTie_{k}', root, M['rope'], (x, 0, zp), (1, 0, 0), 0.022, turns=1, seed=930 + k))
    _ground(parts)
    return root, parts, [], {'name_zh': '掛貨竹竿', 'size': f'{POLE_LEN} m pole, {ROPE_LEN} m cords, 1.0 m tall', 'collision': False,
                             'collision_note': 'hangs above head height', 'hook_x': list(HOOK_X), 'hook_seat_z': HOOK_SEAT,
                             'note': f'一根 {POLE_LEN} 公尺竹竿，兩頭各用麻繩繞三圈、往上 {ROPE_LEN} 公尺綁在相鄰兩榀屋架的大樑底下'
                                     f'（間距 {ROPE_SPAN} m）；五支樹杈削的木鉤用繩套掛在竿上，鉤彎在原點上方 {HOOK_SEAT} m。'}


def _ground(parts):
    bpy.context.view_layer.update()
    lo = min((o.matrix_world @ v.co).z for o in parts for v in o.data.vertices)
    for o in parts:
        o.data.transform(Matrix.Translation((0, 0, -lo)))


def _hung_meta(top_note):
    return {'collision': False, 'collision_note': 'hung from the pole, above head height', 'origin_axis': top_note}


def coil(bm, c, w, h, turns, r, rng):
    """A hanging coil of rope: loops of an upright ellipse, each a little different, through the top point c."""
    for t in range(turns):
        ww, hh = w * rng.uniform(0.92, 1.06), h * rng.uniform(0.94, 1.04)
        dy = (t - (turns - 1) / 2) * r * 2.6   # turns side by side, a hair apart (bound by the wrap at the top)
        pts = []
        for i in range(25):
            a = math.tau * i / 24
            pts.append(c + Vector((ww / 2 * math.sin(a) + rng.uniform(-1, 1) * r * 0.1, dy, -hh / 2 * (1 - math.cos(a)) + rng.uniform(-1, 1) * r * 0.1)))
        Q.thread(bm, pts, r=r, sides=5)


def build_rope():
    root = F.make_empty('QN05b_Rope_Root')
    M = _mats()
    rng = random.Random(1000)
    parts = []
    for k, (r, w, h, turns, dx) in enumerate(((0.0085, 0.17, 0.34, 7, -0.05), (0.0060, 0.15, 0.30, 8, 0.0), (0.0040, 0.12, 0.24, 9, 0.05))):
        bm = bmesh.new()
        top = Vector((dx, 0.03 * (k - 1), 0.0))
        coil(bm, top, w, h, turns, r, rng)
        half = (turns - 1) / 2 * r * 2.6 + r * 1.9
        wrap = [top + Vector((0.0, half * math.cos(math.tau * i / 16), -r * 0.2 + r * 1.9 * math.sin(math.tau * i / 16))) for i in range(17)]
        Q.thread(bm, wrap, r=r * 0.85, sides=5)   # bound round all the turns at the top
        for sx in (-1, 1):   # two legs up from the wrap into one knot on the hook (all three coils share it)
            Q.thread(bm, [top + Vector((sx * 0.012, 0.0, r * 2.2)), Vector((sx * 0.0035, 0.0, 0.05))], r=0.0035, sides=5)
        if k == 1:
            g = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.008)
            bmesh.ops.transform(bm, matrix=Matrix.Translation((0.0, 0.0, 0.052)), verts=g['verts'])
        parts.append(Q.mesh_from(bm, f'Coil_{k}', root, M['rope'], seed=1010 + k))
    _ground(parts)
    meta = _hung_meta('origin at the lowest point; the tie at the top hooks on (top = dimensions z)')
    meta.update({'name_zh': '麻繩三捆', 'size': 'about 0.27 x 0.15 m, 0.40 m tall',
                 'note': '粗（17 mm）、中（12 mm）、細（8 mm）三捆麻繩，各繞七到九圈、頂上一道繩結，前後錯開一起掛在一支鉤上。'})
    return root, parts, [], meta


def sandal(bm, uvl, c, R, L_=0.24, W=0.090, T=0.012):
    """A woven straw sandal sole (rounded outline, thick) in the frame R at c; the weave UV across it."""
    outline = []
    for i in range(24):
        a = math.tau * i / 24
        x = L_ / 2 * math.cos(a)
        y = W / 2 * math.sin(a) * (1.0 - 0.18 * max(0.0, -math.cos(a)))   # narrower at the heel
        outline.append((x, y))
    top = [bm.verts.new(c + R @ Vector((x, y, T / 2))) for x, y in outline]
    bot = [bm.verts.new(c + R @ Vector((x, y, -T / 2))) for x, y in outline]
    ct, cb = bm.verts.new(c + R @ Vector((0, 0, T / 2 + 0.002))), bm.verts.new(c + R @ Vector((0, 0, -T / 2)))
    uv = lambda x, y: (x / L_ * 0.5 + 0.5, y / W * 0.25 + 0.5)
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        for f_verts, pts in (((ct, top[i], top[j]), ((0, 0), outline[i], outline[j])), ((cb, bot[j], bot[i]), ((0, 0), outline[j], outline[i]))):
            f = bm.faces.new(f_verts)
            for lp, p in zip(f.loops, pts):
                lp[uvl].uv = uv(*p)
        f = bm.faces.new((top[i], bot[i], bot[j], top[j]))
        for lp, p in zip(f.loops, (outline[i], outline[i], outline[j], outline[j])):
            lp[uvl].uv = uv(*p)


def build_sandals():
    root = F.make_empty('QN05b_Sandals_Root')
    M = _mats()
    straw = Q.wicker_mat('M_QN05b_StrawSandal', 'Wicker005', scale=(3.0, 3.0), hue=0.53, sat=0.95, val=1.1)
    rng = random.Random(1100)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('GrainUV')
    cords = bmesh.new()
    for k in range(5):   # five pairs, each pair sole to sole, hung toe down on a cord through the heels
        z = -0.04 - 0.13 * k
        turn = Matrix.Rotation((k % 2 - 0.5) * 0.5 + rng.uniform(-0.06, 0.06), 3, 'Z')   # every other pair turned: no two soles share a plane
        for s in (-1, 1):
            Rf = turn @ Matrix(((0, 1, 0), (0, 0, 1), (-1, 0, 0))) @ Matrix.Rotation(rng.uniform(-0.05, 0.05), 3, 'Z')   # length down (heel up), width X, thickness Y
            c = turn @ Vector((rng.uniform(-0.006, 0.006), s * 0.0085, 0.0)) + Vector((0, 0, z - 0.12))
            sandal(bm, uvl, c, Rf)
            # the toe strap and side cords, standing off the outer face
            fy = s * 0.0085 + s * 0.0095
            for (za, zb, bulge, rr) in ((z - 0.17, z - 0.19, 0.012, 0.003), (z - 0.07, z - 0.10, 0.010, 0.0028)):
                Q.thread(cords, [turn @ Vector((-0.035, fy, 0)) + Vector((0, 0, za)), turn @ Vector((0.0, fy + s * bulge, 0)) + Vector((0, 0, zb)),
                                 turn @ Vector((0.035, fy, 0)) + Vector((0, 0, za))], r=rr, sides=5)
    Q.thread(cords, [Vector((0.002, 0.0, 0.02))] + [Vector((0.002 * (k % 2), 0.0, -0.04 - 0.13 * k)) for k in range(5)], r=0.0035, sides=5)
    Q.thread(cords, [Vector((-0.02, 0.0, 0.0)), Vector((0.0, 0.0, 0.035)), Vector((0.02, 0.0, 0.0))], r=0.0035, sides=5)
    parts = [F.finalize_bmesh(bm, 'Soles', root, straw, keep_existing_uv=True, smooth=True, seed=1110),
             Q.mesh_from(cords, 'Cords', root, M['rope'], seed=1111)]
    _ground(parts)
    meta = _hung_meta('origin at the lowest point; the loop at the top hooks on (top = dimensions z)')
    meta.update({'name_zh': '一串草鞋（五雙）', 'size': 'about 0.12 x 0.06 m, 0.80 m long',
                 'note': '五雙草鞋（每雙鞋底對鞋底），用一條麻繩從腳跟穿起來往下一雙接一雙，鞋面有前帶和兩側的繩耳；頂上一個繩套。'})
    return root, parts, [], meta


def build_hats():
    root = F.make_empty('QN05b_Hats_Root')
    M = _mats()
    straw = Q.wicker_mat('M_QN05b_HatWeave', 'Wicker013', scale=(0.5, 1.0), hue=0.52, sat=0.95, val=0.95)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('GrainUV')
    R_, Hc, T = 0.24, 0.175, 0.007
    na, nr = 40, 6
    for k in range(4):   # four hats nested, each 3 cm lower than the one inside it
        z0 = -0.058 * k
        rot = 0.3 * k
        rings = []
        for layer, dz in ((0, 0.0), (1, -T)):
            rows = []
            for i in range(nr + 1):
                s = i / nr
                r = R_ * s
                z = z0 + Hc * (1 - s) + dz - (0.012 * max(0, s - 0.85) / 0.15 if s > 0.85 else 0.0)
                rows.append([bm.verts.new((r * math.cos(math.tau * j / na + rot), r * math.sin(math.tau * j / na + rot), z)) for j in range(na)])
            rings.append(rows)
        for layer in (0, 1):
            rows = rings[layer]
            for i in range(nr):
                for j in range(na):
                    j2 = (j + 1) % na
                    vs = (rows[i][j], rows[i + 1][j], rows[i + 1][j2], rows[i][j2])
                    f = bm.faces.new(vs if layer == 0 else vs[::-1])
                    uvs = ((j / na * 6, i / nr), (j / na * 6, (i + 1) / nr), ((j + 1) / na * 6, (i + 1) / nr), ((j + 1) / na * 6, i / nr))
                    for lp, uv in zip(f.loops, uvs if layer == 0 else uvs[::-1]):
                        lp[uvl].uv = uv
        for j in range(na):   # the rim edge
            j2 = (j + 1) % na
            f = bm.faces.new((rings[0][nr][j], rings[1][nr][j], rings[1][nr][j2], rings[0][nr][j2]))
            for lp in f.loops:
                lp[uvl].uv = (j / na * 6, 1.0)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)   # each shell's apex ring collapses to one point: a closed fan
    bmesh.ops.dissolve_degenerate(bm, dist=1e-7, edges=bm.edges[:])
    hats = F.finalize_bmesh(bm, 'Hats', root, straw, keep_existing_uv=True, smooth=True, seed=1210)
    cords = bmesh.new()
    Q.thread(cords, [Vector((0.0, 0.0, Hc - 0.058 * 3 - 0.02)), Vector((0.0, 0.0, Hc + 0.10))], r=0.004, sides=5)   # through every apex
    Q.thread(cords, [Vector((-0.002, 0.0, Hc + 0.085)), Vector((-0.02, 0.0, Hc + 0.10)), Vector((0.0, 0.0, Hc + 0.125)),
                     Vector((0.02, 0.0, Hc + 0.10)), Vector((0.002, 0.0, Hc + 0.085))], r=0.0035, sides=5)
    rims = [Vector(((R_ + 0.002) * math.cos(math.tau * i / 40), (R_ + 0.002) * math.sin(math.tau * i / 40), -0.012 - 0.0035)) for i in range(41)]
    parts = [hats, Q.mesh_from(cords, 'Cord', root, M['rope'], seed=1211), qc.tube('RimBinding', rims, [0.0045] * 41, M['bd'], root, sides=6, cap=False)]
    _ground(parts)
    meta = _hung_meta('origin at the lowest point; the cord loop at the apex hooks on (top = dimensions z)')
    meta.update({'name_zh': '一疊斗笠（四頂）', 'size': '0.48 m across, about 0.36 m tall with the cord',
                 'note': '四頂竹葉斗笠（徑 0.48、高 0.175 m，殼厚 7 mm）一頂比一頂低 5.8 公分疊在一起，最外一頂有深色竹條包邊；頂尖一條繩往上打一個掛環。'})
    return root, parts, [], meta


# ------------------------------------------------------------------ small goods
def incense_mat(name='M_QN05b_JossStick'):
    """Brown joss-powder sticks with red-dyed feet; the red reads from the 'tv' attribute (0 at the foot, 1 at the tip)."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'
    n = F._nz(N, L, 80.0, detail=3)
    brown = F._ramp(N, L, n, [(0.3, (0.22, 0.13, 0.065)), (0.7, (0.32, 0.20, 0.10))])
    red = F._ramp(N, L, n, [(0.3, (0.42, 0.04, 0.03)), (0.7, (0.58, 0.07, 0.05))])
    c = F._mix(N, L, F._mask(N, L, at.outputs['Fac'], 0.20, 0.22), red, brown)
    paper = F._mask(N, L, at.outputs['Fac'], 1.5, 1.6)   # tv 2 = the paper band: Paper001 dyed red
    pp = S.pbr(N, L, 'Paper001', S.box_vec(N, L, 0.25), box=True, keys=('Color',))
    c = F._mix(N, L, paper, c, F._mix(N, L, 1.0, pp['Color'], (0.62, 0.07, 0.05), 'MULTIPLY'))
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.85
    return m


def stick_bundle(bm, tvs, c, ax, n, Ls, r_b, rng, r_s=0.0014, band=(0.45, 0.06)):
    """A tied bundle of incense along ax from c (the foot): a fluted core that reads as packed sticks, n loose sticks
    rooted in it fanning out a little at the top, a paper band round the middle. tv = position along a stick (0 foot,
    1 tip), 2 on the band."""
    ax = Vector(ax).normalized()
    u = ax.orthogonal().normalized(); v = ax.cross(u)
    Rm = Matrix((u, v, ax)).transposed().to_4x4()

    def add(bm2, tv_fn):
        before = len(bm.verts)
        me = bpy.data.meshes.new('tmp'); bm2.to_mesh(me); bm2.free()
        bm.from_mesh(me); bpy.data.meshes.remove(me)
        bm.verts.ensure_lookup_table()
        for vi in range(before, len(bm.verts)):
            tvs.append(tv_fn(bm.verts[vi].co))
    along = lambda co: max(0.0, min(1.0, (Vector(co) - c).dot(ax) / Ls))
    core = F.make_lathe_bmesh([(r_b, 0.0), (r_b, Ls * 0.96), (r_b * 0.8, Ls * 0.975)], sides=48)
    for vert in core.verts:   # flutes: one ridge per stick on the outside
        a = math.atan2(vert.co.y, vert.co.x)
        k = 1.0 + 0.07 * math.cos(a * 24) if math.hypot(vert.co.x, vert.co.y) > 1e-5 else 1.0
        vert.co.x *= k; vert.co.y *= k
    bmesh.ops.transform(core, matrix=Matrix.Translation(c) @ Rm, verts=core.verts)
    add(core, along)
    for k in range(n):   # loose sticks: rooted inside the core, their tips spreading
        a = math.tau * k / n + rng.uniform(-0.04, 0.04)
        d0 = u * math.cos(a) + v * math.sin(a)
        p0 = c + ax * (Ls * rng.uniform(0.80, 0.88)) + d0 * r_b * 0.72   # inside the core, out through its top end (not its side)
        p1 = c + ax * (Ls * rng.uniform(0.99, 1.03)) + d0 * (r_b * 0.72 + rng.uniform(0.0, 0.0015))
        tb = bmesh.new()
        Q.thread(tb, [p0, p1], r=r_s, sides=3)
        add(tb, along)
    ring = F.make_lathe_bmesh([(r_b * 1.08 + 0.0006, 0.0), (r_b * 1.08 + 0.0006, band[1] * Ls)], sides=32)
    bmesh.ops.transform(ring, matrix=Matrix.Translation(c + ax * (band[0] * Ls)) @ Rm, verts=ring.verts)
    add(ring, lambda co: 2.0)


def build_incense():
    root = F.make_empty('QN05b_Incense_Root')
    rng = random.Random(1300)
    bm = bmesh.new()
    tvs = []
    stick_bundle(bm, tvs, Vector((-0.06, 0.0, 0.0)), (0, 0, 1), 20, 0.35, 0.016, rng)   # standing
    for k, (x, y, a) in enumerate(((-0.046, -0.008, 0.18), (-0.040, 0.012, -0.55))):   # two lying, feet against the standing one, the second across the first
        ax = Vector((math.cos(a), math.sin(a), 0))
        stick_bundle(bm, tvs, Vector((x, y, 0.0128 + 0.0225 * k)), ax, 18, 0.33, 0.012, rng)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('Sticks'); bm.to_mesh(me); bm.free()
    me.materials.append(incense_mat())
    F.assign_grain_uv(me, 'Z', seed=1301)
    F.set_point_attr(me, 'tv', tvs[:len(me.vertices)] + [1.0] * max(0, len(me.vertices) - len(tvs)))
    o = bpy.data.objects.new('Sticks', me); bpy.context.scene.collection.objects.link(o); o.parent = root
    parts = [o]
    _ground(parts)
    _center_x(parts)
    return root, parts, [], {'name_zh': '一束香和兩捆', 'size': 'about 0.40 x 0.10 m, 0.35 m tall', 'collision': False,
                             'note': '一束細香立著（長 0.35 m，外圈一根根的香紋、頂上散開二十幾根，香腳一段染紅，中間一道紅紙箍、不寫字），'
                                     '旁邊兩捆躺著、一捆壓在另一捆上。'}


def _center_x(parts):
    bpy.context.view_layer.update()
    xs = [(o.matrix_world @ v.co).x for o in parts for v in o.data.vertices]
    ys = [(o.matrix_world @ v.co).y for o in parts for v in o.data.vertices]
    for o in parts:
        o.data.transform(Matrix.Translation((-(min(xs) + max(xs)) / 2, -(min(ys) + max(ys)) / 2, 0)))


def wax_mat(name='M_QN05b_Wax'):
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    n = F._nz(N, L, 30.0, detail=4)
    L.new(F._ramp(N, L, n, [(0.3, (0.45, 0.05, 0.035)), (0.7, (0.60, 0.09, 0.06))]), B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.45
    B.inputs['Subsurface Weight'].default_value = 0.15
    L.new(F._bump(N, L, n, strength=0.25, dist=0.002), B.inputs['Normal'])
    return m


def candle(name, root, mat, wick_mat, c, ax=(0, 0, 1), h=0.16, r=0.012, seed=0):
    rng = random.Random(seed)
    ax = Vector(ax).normalized()
    prof = [(r * 0.98, 0.0), (r, 0.004)]
    for i in range(1, 9):   # wax runs: the radius swells here and there near the top
        z = h * (0.4 + 0.6 * i / 8)
        prof.append((r * (1.0 + 0.10 * max(0, rng.uniform(-1, 1))), z - 0.004))
    prof += [(r * 0.92, h), (r * 0.55, h + 0.002)]
    bm = F.make_lathe_bmesh(prof, sides=16, wobble_amp=0.0006, wobble_freq=40, seed=seed)
    R = Vector((0, 0, 1)).rotation_difference(ax).to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(c) @ R, verts=bm.verts)
    o = F.finalize_bmesh(bm, name, root, mat, grain_axis='Z', smooth=True, seed=seed)
    wk = [c + ax * (h - 0.004), c + ax * (h + 0.012) + ax.orthogonal().normalized() * 0.002]
    w = qc.tube(name + '_Wick', wk, [0.0011, 0.0009], wick_mat, root, sides=6)
    return [o, w]


def build_candles():
    root = F.make_empty('QN05b_Candles_Root')
    M = _mats()
    wm = wax_mat()
    wick = C.make_hemp_cord_material('M_QN05b_Wick')
    parts = []
    for k in range(6):   # six standing in a bundle, tied twice
        a = math.tau * k / 6 + 0.2
        parts += candle(f'Candle_{k}', root, wm, wick, Vector((0.013 * 2 * math.cos(a) - 0.05, 0.013 * 2 * math.sin(a), 0.0)), seed=1400 + k)
    for k, z in enumerate((0.05, 0.11)):
        ring = [Vector((-0.05 + 0.0405 * math.cos(math.tau * i / 30), 0.0405 * math.sin(math.tau * i / 30), z)) for i in range(31)]
        bm = bmesh.new(); Q.thread(bm, ring, r=0.0022, sides=5)
        parts.append(Q.mesh_from(bm, f'Tie_{k}', root, M['rope'], seed=1420 + k))
    ax0 = Vector((math.cos(0.12), math.sin(0.12), 0.0))   # one lying with its foot against the bundle, one across it
    parts += candle('Loose_0', root, wm, wick, Vector((-0.0115, 0.0, 0.0122)), ax=ax0, seed=1430)
    mid = Vector((-0.0115, 0.0, 0.0122)) + ax0 * 0.08
    ax1 = Vector((math.cos(-1.0), math.sin(-1.0), 0.0))
    parts += candle('Loose_1', root, wm, wick, mid + Vector((0, 0, 0.0238)) - ax1 * 0.08, ax=ax1, seed=1431)
    _ground(parts)
    _center_x(parts)
    return root, parts, [], {'name_zh': '一捆紅蠟燭和兩支散的', 'size': 'about 0.26 x 0.12 m, 0.18 m tall', 'collision': False,
                             'note': '六支紅蠟燭（高 0.16、徑 2.4 公分，頂上有蠟淚、一截燈芯）用麻繩綁兩道立著，兩支散的躺在旁邊。'}


def salt_mat(name='M_QN05b_Salt'):
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    n = F._nz(N, L, 260.0, detail=2)
    L.new(F._ramp(N, L, n, [(0.3, (0.70, 0.69, 0.65)), (0.7, (0.86, 0.86, 0.83))]), B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.75
    L.new(F._bump(N, L, n, strength=0.8, dist=0.001), B.inputs['Normal'])
    return m


def spoon(name, root, mat, c, ax, L_=0.20, bowl_r=0.022, seed=0):
    ax = Vector(ax).normalized()
    side = ax.cross(Vector((0, 0, 1))).normalized() if abs(ax.z) < 0.95 else Vector((1, 0, 0))
    up = side.cross(ax).normalized()
    parts = []
    hpts = [c + ax * (L_ * t) + up * (0.004 * math.sin(math.pi * t)) for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
    parts.append(qc.tube(name + '_Handle', hpts, [0.006, 0.0055, 0.005, 0.0045, 0.0042], mat, root, sides=8))
    bm = F.make_lathe_bmesh([(0.003, -0.010), (bowl_r * 0.7, -0.008), (bowl_r, 0.0), (bowl_r - 0.003, 0.002), (bowl_r * 0.6, -0.004), (0.004, -0.0055)],
                            sides=20, seed=seed)
    bmesh.ops.scale(bm, vec=(1.0, 0.75, 1.0), verts=bm.verts)
    R = Matrix((side, -ax, up)).transposed().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(c - ax * bowl_r * 0.8) @ R, verts=bm.verts)
    parts.append(F.finalize_bmesh(bm, name + '_Bowl', root, mat, grain_axis='Y', smooth=True, seed=seed))
    return parts


def scan_glaze(mat, sat=1.0, val=1.0, amount=0.7):
    """Lay the GlazedTerracotta001 scan (glossy brown glaze, its pooling and pinholes) over a thrown-pot glaze, not on
    the bare clay where the 'unglazed' attribute says the foot is raw."""
    N, L = mat.node_tree.nodes, mat.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    lk = next(l for l in L if l.to_socket == B.inputs['Base Color'])
    old = lk.from_socket
    t = S.pbr(N, L, 'GlazedTerracotta001', S.box_vec(N, L, 0.35), box=True, keys=('Color', 'Displacement'))
    sc = S.huesat(N, L, t['Color'], hue=0.5, sat=sat, val=val)
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'unglazed'
    fac = F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', 1.0, at.outputs['Fac'], clamp=True), amount)
    L.remove(lk)
    L.new(F._mix(N, L, fac, old, sc), B.inputs['Base Color'])
    return mat


def build_salt_jar():
    root = F.make_empty('QN05b_SaltJar_Root')
    gl = scan_glaze(qc.glaze('M_QN05b_SaltJarGlaze', 'brown', 81.3), sat=0.95, val=0.80)
    wood = qb.teahouse_wood('M_QN05b_SaltLid', stain=(0.48, 0.38, 0.29))
    body, top = q4.open_vessel('SaltJar', root, gl, [(78, 0), (98, 30), (122, 95), (118, 165), (92, 210), (80, 226)], 7, 5.0, 83.1,
                               foot_cut=24.0, rib=0.45)
    parts = [body]
    zt = top * MM
    lid = F.make_lathe_bmesh([(0.096, 0.0), (0.098, 0.016), (0.094, 0.020)], sides=40, wobble_amp=0.001)
    parts.append(F.finalize_bmesh(lid, 'Lid', root, wood, grain_axis='X', smooth=True, seed=1510, loc=(0.0, 0.0, zt)))
    parts.append(F.hewn_timber(root, 'LidKnob', (0.0, 0.0, zt + 0.020 + 0.016), (0.07, 0.024, 0.032), wood, bevel=0.004, wobble=0.0008, seed=1511))
    rng = random.Random(1520)
    bm = bmesh.new()
    for k in range(26):   # salt crust crept out under the lid round the rim
        a = rng.uniform(0, math.tau)
        rr = 0.083 + rng.uniform(-0.002, 0.004)
        s = rng.uniform(0.004, 0.009)
        g = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=s)
        bmesh.ops.transform(bm, matrix=Matrix.Translation((rr * math.cos(a), rr * math.sin(a), zt - 0.003 + rng.uniform(-0.004, 0.003)))
                            @ Matrix.Rotation(rng.uniform(0, math.tau), 4, 'Z') @ Matrix.Rotation(rng.uniform(0, math.tau), 4, 'X')
                            @ Matrix.Diagonal((1.3, 1.0, 0.6, 1.0)), verts=g['verts'])
    parts.append(Q.mesh_from(bm, 'SaltCrust', root, salt_mat(), seed=1530))
    parts += spoon('Spoon', root, wood, Vector((0.152, -0.03, 0.012)), Vector((-0.26, 0.0, 0.966)), L_=0.19, seed=1540)   # leaning on the jar's shoulder
    _ground(parts)
    return root, parts, [], {'name_zh': '褐釉鹽罐', 'size': '0.25 m across, 0.27 m tall with the lid', 'collision': False,
                             'origin_axis': 'origin at the jar axis (the spoon leans on its right side)',
                             'note': '矮胖拉坯罐（徑 0.24、高 0.23 m），褐釉往下流、底足露胎；圓木蓋加一根提鈕，蓋縫下一圈白鹽霜；一支小木勺靠在罐身右邊。'}


def build_oil_pot():
    root = F.make_empty('QN05b_OilPot_Root')
    gl = scan_glaze(qc.glaze('M_QN05b_OilPotGlaze', 'soy', 85.7, flow=((0.010, 0.008, 0.005), 0.36, 0.06, 0.39)), sat=0.8, val=0.30)
    M = _mats()
    body, top = q4.open_vessel('OilPot', root, gl, [(62, 0), (80, 30), (104, 140), (98, 250), (66, 335), (36, 372), (33, 392)], 6, 4.5, 86.3,
                               foot_cut=26.0, rib=0.45)
    parts = [body]
    zt = top * MM
    # the bamboo ladle laid across the mouth: a long handle and a short culm cup hanging off the far side
    h0, h1 = Vector((-0.14, 0.0, zt + 0.008)), Vector((0.10, 0.0, zt + 0.010))
    parts.append(culm('LadleHandle', h0, h1, 0.0075, M['b'], root, node=0.12, seed=1610, sides=8))
    cup_c = Vector((0.115, 0.0, zt - 0.05))
    cup = F.make_lathe_bmesh([(0.024, 0.0), (0.026, 0.004), (0.026, 0.075), (0.022, 0.075), (0.022, 0.006)], sides=16)
    bmesh.ops.transform(cup, matrix=Matrix.Translation(cup_c), verts=cup.verts)
    uvl = cup.loops.layers.uv.new('GrainUV')
    for f in cup.faces:
        for lp in f.loops:
            lp[uvl].uv = (lp.vert.co.z / 0.8, math.atan2(lp.vert.co.y, lp.vert.co.x - cup_c.x) * 0.026 / 0.8)
    parts.append(F.finalize_bmesh(cup, 'LadleCup', root, M['b'], keep_existing_uv=True, smooth=True, seed=1620))
    parts.append(culm('LadleStem', Vector((0.10, 0.0, zt + 0.010)), cup_c + Vector((0.0, 0.0, 0.07)), 0.006, M['b'], root, node=0.2, seed=1621, sides=8))
    _ground(parts)
    return root, parts, [], {'name_zh': '黑褐釉油壺', 'size': '0.21 m across, 0.40 m tall', 'collision': False,
                             'origin_axis': 'origin at the pot axis (the ladle hangs off toward +X)',
                             'note': '高窄口拉坯壺（徑 0.21、高 0.39 m），醬黑釉，壺口一圈往下流的深色油漬（亮、比釉更黑）；'
                                     '一支竹勺長柄橫擱在壺口，竹筒勺頭掛在右邊。'}


ITEMS = {'Shelf_A': build_shelf_a, 'Shelf_B': build_shelf_b, 'RiceVat_A': build_rice_vat_a, 'RiceVat_B': build_rice_vat_b,
         'HangPole': build_hang_pole, 'Rope': build_rope, 'Sandals': build_sandals, 'Hats': build_hats,
         'Incense': build_incense, 'Candles': build_candles, 'SaltJar': build_salt_jar, 'OilPot': build_oil_pot}


def build(item):
    return ITEMS[item]()


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(ITEMS)
    for v in args:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        root, parts, det, meta = build(v)
        bpy.context.view_layer.update()
        objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
        pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
        mn = [round(min(p[i] for p in pts), 4) for i in range(3)]
        mx = [round(max(p[i] for p in pts), 4) for i in range(3)]
        print('CHECK', v, 'min', mn, 'max', mx, 'tris', sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs))
        BLEND_DIR.mkdir(exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / f'QN05b_{v}.blend'))
