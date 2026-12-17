"""陶器店第四輪補的擺設（QN04d–QN04i），照 art/references/QN04d … QN04i 的三視圖與 prompt.txt。

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn04d.py -- <item> [<item> ...]   (each saved to blend/<ID>_<item>_preview.blend)
  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn_items_export.py -- build_qn04d <item> ...

  QN04d Counter                                   掌櫃木櫃檯（正面直板、背面開放一層板一個抽屜）
  QN04e Abacus Ledger CashBox Steelyard           櫃檯上的算盤、帳本筆硯、錢箱、桿秤（茶屋櫃檯也用算盤、帳本）
  QN04f StrawJar_A StrawJar_B BowlBundle          草繩網兜的甕、兩只綁在一起的小罐、草繩十字捆的一疊碗
  QN04g StrawPile StrawBundle                     墊貨的稻草堆、一捆稻草
  QN04h BrokenJar ShardPile                       破甕（肩上缺一大塊、側躺）、碎片堆
  QN04i PoleBaskets                               扁擔和兩只淺竹筐（筐裡碗墊稻草）

原點在底部中心 z = 0、正面 -Y（櫃檯的客人那面）。材質都是 CC0 掃描（qn_scan）：木頭 Wood060/062、繩 Rope001、
稻草 ThatchedRoof001A、竹編 Wicker005；陶器沿用 QN04c 的拉坯和釉。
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
import qn_furn as F          # noqa: E402
import qn_ceramic as C       # noqa: E402
import build_qn03b as qb     # noqa: E402
import build_qn03c as qc     # noqa: E402
import build_qn03e as E      # noqa: E402
import build_qn04c as P      # noqa: E402
import qn_scan as S          # noqa: E402

BLEND_DIR = HERE / 'blend'
MM = 0.001


def _ref(pid, f):
    return f'art/references/{pid}/prompt.txt ({f})'


ITEM_SPEC = {   # item: (ID prefix, atlas px, collision box, reference)
    'Counter': ('QN04d', 2048, True, _ref('QN04d', 'counter-three-view-cand-1.png')),
    'StrawJar_A': ('QN04f', 1024, True, _ref('QN04f', 'strawjars-three-view-cand-1.png')),
    'StrawJar_B': ('QN04f', 1024, False, _ref('QN04f', 'strawjars-three-view-cand-1.png')),
    'BowlBundle': ('QN04f', 1024, False, _ref('QN04f', 'strawjars-three-view-cand-1.png')),
    'Abacus': ('QN04e', 1024, False, _ref('QN04e', 'counterthings-three-view-cand-1.png')),
    'Ledger': ('QN04e', 1024, False, _ref('QN04e', 'counterthings-three-view-cand-1.png')),
    'CashBox': ('QN04e', 1024, False, _ref('QN04e', 'counterthings-three-view-cand-1.png')),
    'Steelyard': ('QN04e', 1024, False, _ref('QN04e', 'counterthings-three-view-cand-1.png')),
    'StrawPile': ('QN04g', 1024, False, _ref('QN04g', 'straw-three-view-cand-1.png')),
    'StrawBundle': ('QN04g', 1024, False, _ref('QN04g', 'straw-three-view-cand-1.png')),
    'BrokenJar': ('QN04h', 1024, True, _ref('QN04h', 'broken-three-view-cand-1.png')),
    'ShardPile': ('QN04h', 1024, False, _ref('QN04h', 'broken-three-view-cand-1.png')),
    'PoleBaskets': ('QN04i', 1024, False, _ref('QN04i', 'polebaskets-three-view-cand-1.png')),
}


def straw_mat(name, col=(0.78, 0.64, 0.38)):
    """Dry rice straw: the thatch scan's fibres along GrainUV, toned to a pale grey-gold (for sheets and bodies with a
    proper GrainUV)."""
    return E.fibre_mat(name, col=col)


def stalk_mat(name, col=(0.58, 0.42, 0.17)):
    """Single straw stalks (thin tubes): the thatch scan box-projected at its own size for the light and dark, toned to
    pale gold; each stalk's own shade from object-space noise. Thin tubes have no usable GrainUV."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    th = S.pbr(N, L, 'ThatchedRoof001A', S.box_vec(N, L, 0.5), box=True, blend=0.3)
    lum = N.new('ShaderNodeRGBToBW'); L.new(th['Color'], lum.inputs[0])
    c = F._mix(N, L, 1.0, F._ramp(N, L, lum.outputs[0], [(0.28, (0.55, 0.53, 0.50)), (0.50, (1.0, 0.97, 0.92))]), col, 'MULTIPLY')
    n1 = F._nz(N, L, 40.0, detail=2, rough=0.5)
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', F._mask(N, L, n1, 0.45, 0.70), 0.35), c, (0.40, 0.33, 0.20))
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.68
    return m


def straw_rope_mat(name):
    """Twisted rice-straw rope: the rope scan, a little paler and more golden than hemp."""
    m = qb.rope_mat(name)
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    lk = next(l for l in L if l.to_socket == B.inputs['Base Color'])
    c = F._mix(N, L, 1.0, lk.from_socket, (1.10, 1.00, 0.72), 'MULTIPLY')
    L.remove(lk); L.new(c, B.inputs['Base Color'])
    return m


def dust_low(m, h=0.10, col=(0.36, 0.30, 0.23), strength=0.45):
    """Dry clay dust kicked up onto the bottom of a piece standing on a pottery shop's floor: below h (the piece's own
    height above the floor, from the point attribute 'zw' that build() writes, so it holds for every part and after the
    parts are joined), ragged by noise."""
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    lk = next(l for l in L if l.to_socket == B.inputs['Base Color'])
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'zw'
    blot = F._nz(N, L, 14.0, detail=6, rough=0.66)
    z = F._mth(N, L, 'ADD', at.outputs['Fac'], F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', blot, 0.5), 0.07))
    k = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, z, h - 0.07, h))
    out = F._mix(N, L, F._mth(N, L, 'MULTIPLY', k, strength), lk.from_socket, col)
    L.remove(lk); L.new(out, B.inputs['Base Color'])
    return m


# ---------------------------------------------------------------- QN04d counter
def build_counter():
    """The shop counter, after the three-view (cand-1): 1.8 x 0.6 x 0.95 m. A two-plank top overhanging 3 cm, four square
    posts, the front and the two ends closed with vertical boards between a top rail and a kick rail, the back (the
    shopkeeper's side, +Y) open with a bottom board, one shelf halfway and a drawer under the top at its right end
    (seen from the back). The top's front edge worn pale by hands, water rings on it, clay dust on the kick rail."""
    root = F.make_empty('QN04d_Counter_Root')
    W, D, H = 1.80, 0.60, 0.95
    rng = random.Random(41)
    m = qb.teahouse_wood('M_QN04d_Wood', stain=(0.60, 0.45, 0.31))
    m_top = qb.teahouse_wood('M_QN04d_Top', stain=(0.60, 0.46, 0.32), burnished=True,
                             rings=[(-0.48, -0.06, 0.042, 0.005, 0.8), (0.22, 0.08, 0.036, 0.004, 0.6), (0.55, -0.12, 0.040, 0.004, 0.5)])
    m_b = qb.teahouse_wood('M_QN04d_Board', stain=(0.57, 0.43, 0.30))
    for mm in (m, m_b):
        dust_low(mm)
    parts = []
    post, top_t = 0.065, 0.045
    hx, hy = W / 2 - 0.03 - post / 2, D / 2 - 0.03 - post / 2       # posts 3 cm in under the overhang
    zt = H - top_t                                                    # underside of the top
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        parts.append(F.hewn_timber(root, f'Post_{i}', (sx * hx, sy * hy, zt / 2), (post, post, zt), m, grain_axis='Z',
                                   bevel=0.006, wobble=0.0015, seed=10 + i, ground_flat=True))
    # the top: two planks along X with a 3 mm joint, the front one's front edge worn
    for k, (y0, y1) in enumerate(((-D / 2, -0.0015), (0.0015, D / 2))):
        parts.append(qb.slab(f'Top_{k}', root, m_top, (W, y1 - y0, top_t), (0.0, (y0 + y1) / 2, H - top_t / 2), grain='X',
                             round_r=0.008, step=0.04, seed=20 + k,
                             wear_fn=(lambda co: 0.85 if co.y < -0.10 else 0.25) if k == 0 else (lambda co: 0.3)))
    # rails: front and ends, top (under the top) and kick (near the floor); the back gets a top rail only
    rail = (0.032, 0.060)
    yf = -hy - post / 2 + rail[0] / 2 + 0.004            # the front rails' faces 4 mm proud of the boards behind them
    for nm, z in (('Top', zt - rail[1] / 2), ('Kick', 0.075)):
        parts.append(F.hewn_timber(root, f'Rail{nm}_F', (0, yf - 0.004, z), (2 * hx - post + 0.002, rail[0], rail[1]), m,
                                   grain_axis='X', bevel=0.004, wobble=0.001, seed=30 + (nm == 'Kick')))
        for sx in (-1, 1):
            parts.append(F.hewn_timber(root, f'Rail{nm}_{sx}', (sx * (hx + 0.004), 0, z), (rail[0], 2 * hy - post + 0.002, rail[1]), m,
                                       grain_axis='Y', bevel=0.004, wobble=0.001, seed=32 + (sx > 0) + 2 * (nm == 'Kick')))
    dw, dh = 0.34, 0.085
    dx = -hx + post / 2 + 0.03 + dw / 2
    xr0 = dx + dw / 2 + 0.004                      # the back top rail stops short of the drawer's opening
    parts.append(F.hewn_timber(root, 'RailTop_B', ((xr0 + hx - post / 2 + 0.002) / 2, hy, zt - rail[1] / 2),
                               (hx - post / 2 + 0.002 - xr0, rail[0], rail[1]), m, grain_axis='X', bevel=0.004, wobble=0.001, seed=36))
    # vertical boards: the front between the posts, set 6 mm behind the rails' faces; the ends likewise
    bt = 0.018
    z0, z1 = 0.052, zt - 0.004   # the boards' feet inside the kick rails, clear of the rails' undersides (0.045)

    def boards(tag, span, along, at, n, axis_y):
        xs = [-span / 2]
        for k in range(n - 1):
            xs.append(-span / 2 + span * (k + 1) / n + rng.uniform(-0.012, 0.012))
        xs.append(span / 2)
        for k in range(n):
            a, b = xs[k] + 0.0003, xs[k + 1] - 0.0003
            c = (a + b) / 2
            loc = (at, c, (z0 + z1) / 2) if axis_y else (c, at, (z0 + z1) / 2)
            size = (bt, b - a, z1 - z0) if axis_y else (b - a, bt, z1 - z0)
            parts.append(F.hewn_timber(root, f'Board_{tag}{k}', loc, size, m_b, grain_axis='Z', bevel=0.003, wobble=0.0012,
                                       seed=40 + k + 17 * len(tag), tv=rng.uniform(0.3, 0.7)))   # off the floor: no flattening
    # the boards stop 2 mm short of the posts (their faces never near a post's) and run 3 mm into the rails' backs,
    # so every board meets the frame
    boards('F', 2 * hx - post - 0.004, 'X', yf + rail[0] / 2 + bt / 2 - 0.003, 13, False)
    for sx in (-1, 1):
        boards('E' if sx < 0 else 'EE', 2 * hy - post - 0.004, 'Y', sx * (hx + 0.004 - rail[0] / 2 - bt / 2 + 0.003), 4, True)
    # the back: a bottom board and a shelf halfway, both between the end boards
    # the bottom board and the shelf reach 3 mm into the end boards, the front boards and the back posts
    inner_x = hx - 0.018 - bt / 2 + 0.003
    by0 = yf + rail[0] / 2 - 0.003 + bt - 0.003
    for nm, z, th in (('Bottom', 0.062, 0.020), ('Shelf', 0.45, 0.022)):
        parts.append(qb.slab(f'{nm}', root, m_b, (2 * inner_x, hy - by0, th), (0, (by0 + hy) / 2, z),
                             grain='X', round_r=0.004, step=0.05, seed=60 + (nm == 'Shelf'), sag=0.004 if nm == 'Shelf' else 0.0,
                             wear_fn=lambda co: 0.4))
    # the drawer under the top at the back's right end as seen from the back (local -X): a box hung from the top's
    # underside (0.5 mm into it), from the front boards to the back face, a knob on its face
    dz = zt + 0.0005 - dh / 2
    parts.append(F.hewn_timber(root, 'Drawer', (dx, (by0 - 0.003 + hy + 0.001) / 2, dz), (dw, hy + 0.001 - by0 + 0.003, dh), m_b,
                               grain_axis='X', bevel=0.003, wobble=0.0008, seed=70))
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.014)
    for v in bm.verts:
        v.co.y *= 0.75
    parts.append(F.finalize_bmesh(bm, 'Knob', root, m_top, grain_axis='Y', smooth=True, seed=71, loc=(dx, hy + 0.011, dz)))
    meta = {'name_zh': '掌櫃木櫃檯', 'size': '1.80 x 0.60 x 0.95 m', 'collision': True,
            'note': '兩塊厚板檯面、四根方柱，正面和兩端是直板，上下橫檔；背面（掌櫃那側）開放，一層底板、一層中板，右上一個抽屜。'
                    '檯面前緣被手磨亮、有茶碗水漬，踢腳檔沾黏土灰。正面 -Y 朝客人。'}
    return root, parts, [], meta


# ---------------------------------------------------------------- QN04f straw-tied goods
def _surface(prof, z):
    """Outer radius (m) of a revolve profile [(r_mm, z_mm), ...] (ascending z) at height z (m)."""
    zz = z / MM
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        if z0 <= zz <= z1:
            t = (zz - z0) / max(z1 - z0, 1e-6)
            return (r0 + (r1 - r0) * t) * MM
    return prof[-1][0] * MM if zz > prof[-1][1] else prof[0][0] * MM


class _Skin:
    """The real outside of a thrown body (wobble, ribs and all), measured by rays from outside toward an axis, so ropes
    can sit a set gap off it."""
    def __init__(self, objs, centre=(0.0, 0.0)):
        from mathutils.bvhtree import BVHTree
        bpy.context.view_layer.update()
        verts, tris = [], []
        for o in objs:
            off = len(verts)
            verts += [o.matrix_world @ v.co for v in o.data.vertices]
            tris += [[off + i for i in p.vertices] for p in o.data.polygons]
        self.bvh = BVHTree.FromPolygons(verts, tris)
        self.c = Vector((centre[0], centre[1], 0.0))

    def r(self, a, z, fallback=0.1):
        d = Vector((math.cos(a), math.sin(a), 0.0))
        org = self.c + d * 1.0 + Vector((0, 0, z))
        loc, _, _, _ = self.bvh.ray_cast(org, -d)
        return (loc - self.c - Vector((0, 0, z))).length if loc is not None else fallback

    def p(self, a, z, off):
        """The point off metres out from the skin along its own normal, above the skin point at angle a, height z."""
        d = Vector((math.cos(a), math.sin(a), 0.0))
        org = self.c + d * 1.0 + Vector((0, 0, z))
        loc, nrm, _, _ = self.bvh.ray_cast(org, -d)
        if loc is None:
            return self.c + d * 0.1 + Vector((0, 0, z))
        if nrm.dot(d) < 0:
            nrm = -nrm
        return loc + nrm * off


def _knot(name, c, r, mat, root, seed):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
    rr = random.Random(seed)
    for v in bm.verts:
        v.co *= 1.0 + rr.uniform(-0.18, 0.18)
    return F.finalize_bmesh(bm, name, root, mat, grain_axis='Z', smooth=True, seed=seed, loc=c)


def net_over(tag, root, skin, z_lo, z_hi, n, levels, rope_r, m_r, seed, centre=(0.0, 0.0)):
    """A diamond net of straw rope over a jar: knots on `levels` rings between z_lo and z_hi, n round each ring, every
    other ring turned half a mesh, each knot tied to the two nearest on the ring below. The rope rides on the jar's
    surface (rope centre one rope radius out), so it touches it everywhere and lies flat on nothing."""
    parts = []
    cx, cy = centre
    zs = [z_lo + (z_hi - z_lo) * i / (levels - 1) for i in range(levels)]

    def on(a, z):   # 1.3 rope radii out along the real glaze's normal: touching it, no facet lying on it
        return skin.p(a, z, rope_r * 1.3)
    knots = [[(2 * math.pi * (k + 0.5 * (i % 2)) / n, zs[i]) for k in range(n)] for i in range(levels)]
    for i in range(levels - 1):
        for k in range(n):
            a0, z0 = knots[i][k]
            for dk in (0, -1 if i % 2 == 0 else 1):
                a1, z1 = knots[i + 1][(k + dk) % n]
                if abs(a1 - a0) > math.pi:
                    a1 += 2 * math.pi if a1 < a0 else -2 * math.pi
                pts = [on(a0 + (a1 - a0) * t / 6, z0 + (z1 - z0) * t / 6) for t in range(7)]
                # each strand starts and ends 1.2 rope radii from its knots' centres: the knots cover the joints and
                # two strands leaving one knot never run inside each other
                d0 = (pts[1] - pts[0]).normalized(); d1 = (pts[-2] - pts[-1]).normalized()
                pts[0] = pts[0] + d0 * rope_r * 1.2
                pts[-1] = pts[-1] + d1 * rope_r * 1.2
                parts.append(E.rope_tube(f'{tag}_Net_{i}_{k}_{dk}', pts, rope_r, m_r, root, sides=6))
    for i in range(levels):
        for k in range(n):
            a, z = knots[i][k]
            parts.append(_knot(f'{tag}_Knot_{i}_{k}', on(a, z), rope_r * 1.7, m_r, root, seed + 7 * i + k))
    return parts, zs


def build_strawjar_a():
    """A brown jar (45 cm) in a straw-rope net, a rope ring round its neck and a carrying loop over the mouth, a little
    loose straw stuffed under the net on the shoulder."""
    root = F.make_empty('QN04f_StrawJar_A_Root')
    mat = qc.glaze('M_QN04f_StrawJar_A_Glaze', 'soy', 211.3, flow=((0.11, 0.06, 0.028), 0.40, 0.22, 0.30))
    wall = [(105, 6), (125, 22), (170, 120), (185, 230), (165, 330), (120, 400), (85, 425), (72, 440)]
    body, lid = qc.thrown_pot('SJA', root, mat, [wall[0]] + P.smooth(wall[1:]), 70, 448,
                              [(1.10, 4), (1.04, 8), (0.60, 12), (0.34, 15), (0.28, 22), (0.34, 26), (0.26, 30), (0, 30)],
                              phase=211.3, foot_cutoff=16.0, rib=0.5)
    bpy.data.objects.remove(lid, do_unlink=True)   # open mouthed, as in the three-view
    parts = [body]
    m_r = straw_rope_mat('M_QN04f_StrawRope')
    m_s = stalk_mat('M_QN04f_Straw')
    sw = [wall[0]] + P.smooth(wall[1:])
    skin = _Skin([body])
    net, zs = net_over('SJA', root, skin, 0.07, 0.40, 8, 5, 0.0055, m_r, 5)
    parts += net
    # the neck ring (round the real neck, 1.8 mm off it) and the carrying loop over the mouth
    zr = 0.415
    ring = [skin.p(2 * math.pi * i / 28, zr, 0.006 * 1.3) for i in range(29)]
    parts.append(E.rope_tube('SJA_NeckRing', ring, 0.006, m_r, root, sides=7))
    rn = Vector((ring[0].x, ring[0].y, 0)).length
    loop = [Vector((rn * math.cos(a), 0.0, zr + 0.17 * math.sin(a))) for a in (math.pi * t / 16 for t in range(17))]
    parts.append(E.rope_tube('SJA_Loop', loop, 0.007, m_r, root, sides=7))
    # loose straw under the net on the shoulder: short stalks rooted at the glaze, their ends standing out
    rng = random.Random(9)
    det = []
    for k in range(22):   # in tufts of a few stalks, the ends standing out from the net
        a = 2 * math.pi * (k // 3) / 7 + rng.uniform(-0.12, 0.12)
        z = rng.uniform(0.33, 0.39)
        pts = []
        for t in range(6):
            zz = z - 0.014 * t + rng.uniform(-0.002, 0.002)
            aa = a + 0.04 * t * rng.choice((-1, 1))
            r = skin.r(aa, zz) + 0.0045 * t + 0.0008 * t * t   # rooted in the glaze, standing out from it
            pts.append(Vector((r * math.cos(aa), r * math.sin(aa), zz)))
        det.append(qc.tube(f'SJA_Straw_{k}', pts, [0.0022] * 6, m_s, root, sides=4))
    meta = {'name_zh': '草繩網兜的褐釉甕', 'size': '0.38 x 0.38 x 0.62 m', 'collision': True,
            'note': '褐釉甕外面套一張草繩菱形網（五圈結、每圈八個），頸上一圈繩、口上一道提繩，網下塞幾根稻草；準備讓人挑走。'}
    return root, parts, det, meta


def build_strawjar_b():
    """Two small jars (25 cm) tied together side by side: a straw rope round both at the belly and one at the shoulder,
    a wad of rice straw stuffed upright between them, the ropes knotted over the wad."""
    root = F.make_empty('QN04f_StrawJar_B_Root')
    m_r = straw_rope_mat('M_QN04f_StrawRopeB')
    m_s = stalk_mat('M_QN04f_StrawB')
    wall = [(62, 4), (75, 15), (100, 70), (108, 125), (95, 185), (68, 222), (52, 234), (46, 246)]
    sw = [wall[0]] + P.smooth(wall[1:])
    parts = []
    gap = 0.030
    R = 0.108
    for k, sx in enumerate((-1, 1)):
        mat = qc.glaze(f'M_QN04f_StrawJar_B{k}_Glaze', 'soy' if k == 0 else 'brown', 221.7 + 13 * k,
                       flow=((0.11, 0.06, 0.028), 0.21, 0.12, 0.30))
        sub = F.make_empty(f'SJB_{k}_Root', parent=root, loc=(sx * (R + gap / 2), 0, 0))
        body, lid = qc.thrown_pot(f'SJB{k}', sub, mat, sw, 44, 250,
                                  [(1.10, 3), (1.04, 6), (0.62, 9), (0.36, 11), (0.30, 16), (0.36, 19), (0.26, 22), (0, 22)],
                                  phase=221.7 + 13 * k, foot_cutoff=12.0, rib=0.4)
        body.rotation_euler.z = 0.7 * k
        bpy.data.objects.remove(lid, do_unlink=True)   # open mouthed, as in the three-view
        parts.append(body)
    # the straw wad between them: a solid upright bundle (straw-skinned) touching both bellies, and loose stalks
    # rising from inside its top and fanning out
    rng = random.Random(17)
    bm = F.make_lathe_bmesh([(0.0, 0.03), (1.0, 0.03), (1.0, 0.255), (0.0, 0.255)], sides=16, wobble_amp=0.0, seed=18)
    for v in bm.verts:
        v.co.x *= 0.0135
        v.co.y *= 0.040
    parts.append(F.finalize_bmesh(bm, 'SJB_Wad', root, m_s, grain_axis='Z', smooth=True, seed=19))
    det = []
    for k in range(18):
        x, y = rng.uniform(-0.007, 0.007), rng.uniform(-0.028, 0.028)
        a = rng.uniform(0, 2 * math.pi)
        lean = Vector((math.cos(a) * rng.uniform(0.008, 0.02), math.sin(a) * rng.uniform(0.01, 0.03), 0))
        h1 = rng.uniform(0.29, 0.34)
        pts = [Vector((x, y, 0.235)) + lean * (t / 4) ** 1.3 + Vector((0, 0, (h1 - 0.235) * t / 4)) for t in range(5)]
        det.append(qc.tube(f'SJB_Stalk_{k}', pts, [0.0013] * 5, m_s, root, sides=4))
    # two ropes round both jars (belly and shoulder): a stadium-shaped loop hugging each jar's far side and crossing the
    # wad between them, knotted at the front over the wad
    cxs = R + gap / 2
    bodies = [o for o in parts if o.name.startswith('SJB') and o.name.endswith('_Body')]
    skins = {1: _Skin([o for o in bodies if o.name.startswith('SJB1')], (cxs, 0.0)),
             -1: _Skin([o for o in bodies if o.name.startswith('SJB0')], (-cxs, 0.0))}
    for nm, z in (('Belly', 0.115), ('Shoulder', 0.19)):
        pts = []
        for side, a0 in ((1, -math.pi / 2), (-1, math.pi / 2)):   # each jar's far half, 1.8 mm off its real skin
            for t in range(25):
                a = a0 + math.pi * t / 24
                rr = skins[side].r(a, z) + 0.006 * 1.3
                pts.append(Vector((side * cxs + rr * math.cos(a), rr * math.sin(a), z)))
        pts.append(pts[0])
        r = max(skins[1].r(-math.pi / 2, z), skins[-1].r(math.pi / 2, z)) + 0.006 * 1.3
        parts.append(E.rope_tube(f'SJB_Rope{nm}', pts, 0.006, m_r, root, sides=7))
        parts.append(_knot(f'SJB_Knot{nm}', Vector((0.0, -r + 0.002, z)), 0.013, m_r, root, 31 + (nm == 'Belly')))
    meta = {'name_zh': '兩只綁在一起的小罐', 'size': '0.46 x 0.24 x 0.29 m', 'collision': False,
            'note': '兩只 25 cm 小罐並排，腹和肩各繞一道草繩把兩只綁在一起，中間塞一把直立的稻草當墊，繩在正面打結。'}
    return root, parts, det, meta


def build_bowlbundle():
    """Eight pale rice bowls nested and tied crosswise with straw rope (two loops under the foot and over the top bowl at
    right angles, knotted on top), straw tucked between the rims."""
    root, parts = P.stack('BowlBundle', 'A', 'cream', 231.9, 8, 150, 62, 62, 4.0, False)
    root.name = 'QN04f_BowlBundle_Root'
    rr = 0.0045
    for o in parts:   # the stack stands on the two ropes crossing under its foot
        o.location.z += 2 * rr
    bpy.context.view_layer.update()
    zs = [(o.matrix_world @ Vector(c)).z for o in parts for c in o.bound_box]
    top = max(zs)
    m_r = straw_rope_mat('M_QN04f_StrawRopeC')
    m_s = stalk_mat('M_QN04f_StrawC')
    R_rim, R_foot = 0.075, 0.031
    for k, ang in enumerate((0.0, math.pi / 2)):
        ca, sa = math.cos(ang), math.sin(ang)
        pts = []
        # up the outside of the stack from under the foot, over the top bowl's rim, across the top, down the other side
        prof = [(-R_foot * 0.7, rr * (1 + 0.9 * k)), (-R_foot - 0.004, 2 * rr + 0.004), (-R_rim - rr, 0.05), (-R_rim - rr, top - 0.004),
                (-R_rim + 0.01, top + rr), (0.0, top + rr * 0.6 + 0.002 * k), (R_rim - 0.01, top + rr), (R_rim + rr, top - 0.004),
                (R_rim + rr, 0.05), (R_foot + 0.004, 2 * rr + 0.004), (R_foot * 0.7, rr * (1 + 0.9 * k))]
        for s, z in prof:
            pts.append(Vector((s * ca, s * sa, z + rr * 0.0)))
        parts.append(E.rope_tube(f'BB_Rope_{k}', pts, rr, m_r, root, sides=7))
    parts.append(_knot('BB_Knot', Vector((0, 0, top + rr * 2.2)), 0.011, m_r, root, 41))
    # straw tucked between the rims: each tuft starts inside a bowl's rim (between it and the bowl nested in it) and
    # hangs out over the rim
    rng = random.Random(23)
    rims = sorted(max((o.matrix_world @ v.co).z for v in o.data.vertices) for o in parts if o.type == 'MESH' and 'BowlBundle_' in o.name)
    det = []
    for k in range(16):
        zr = rims[rng.randrange(0, len(rims) - 1)]
        a = rng.uniform(0, 2 * math.pi)
        pts = []
        for t in range(5):
            rr = R_rim - 0.005 + 0.0045 * t
            pts.append(Vector((rr * math.cos(a + 0.05 * t), rr * math.sin(a + 0.05 * t), zr - 0.002 + 0.002 * t - 0.0025 * t * t)))
        det.append(qc.tube(f'BB_Straw_{k}', pts, [0.0013] * 5, m_s, root, sides=4))
    meta = {'name_zh': '草繩十字捆的一疊碗', 'size': '0.16 x 0.16 x 0.16 m', 'collision': False,
            'note': '八只米白釉飯碗疊在一起，兩道草繩十字從碗底繞上來在頂上打結，碗沿之間塞稻草；整捆賣。'}
    return root, parts, det, meta


# ---------------------------------------------------------------- QN04e counter things


def book_paper_mat(name, col=(0.56, 0.46, 0.33), soil=0.35):
    """Old book paper (the Paper001 scan): pale tan, darker and greyer where hands hold it (the right edge, attribute-free:
    object-space noise and the X position)."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    pp = S.pbr(N, L, 'Paper001', S.box_vec(N, L, 0.30), box=True, blend=0.3)
    lum = N.new('ShaderNodeRGBToBW'); L.new(pp['Color'], lum.inputs[0])
    c = F._mix(N, L, 1.0, F._ramp(N, L, lum.outputs[0], [(0.2, (0.70, 0.68, 0.66)), (0.9, (1.06, 1.04, 1.0))]), col, 'MULTIPLY')
    n1 = F._nz(N, L, 9.0, detail=6, rough=0.65)
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', F._mask(N, L, n1, 0.5, 0.78), soil), c, (0.30, 0.24, 0.17))
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.85
    L.new(F._bump(N, L, S.to_fac(N, L, pp['Displacement']), strength=0.4, dist=0.0008), B.inputs['Normal'])
    return m


def ink_stone_mat(name):
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    st = S.pbr(N, L, 'Rock020', S.box_vec(N, L, 0.25), box=True, blend=0.3)
    c = S.huesat(N, L, st['Color'], sat=0.20, val=0.17)
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.01
    c = F._mix(N, L, 0.7, c, F._ramp(N, L, ao.outputs['AO'], [(0.2, (0.15, 0.15, 0.15)), (0.9, (1, 1, 1))]), 'MULTIPLY')   # dried ink in the well
    L.new(c, B.inputs['Base Color'])
    L.new(F._mth(N, L, 'ADD', 0.35, F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, st['Roughness']), 0.4)), B.inputs['Roughness'])
    L.new(F._bump(N, L, S.to_fac(N, L, st['Displacement']), strength=0.3, dist=0.001), B.inputs['Normal'])
    return m


def _lathe_obj(name, prof, root, mat, loc, axis='Z', sides=16, seed=1, grain='Z'):
    bm = F.make_lathe_bmesh(prof, sides=sides, wobble_amp=0.0, seed=seed)
    if axis == 'Y':
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(-math.pi / 2, 3, 'X'))
    elif axis == 'X':
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'Y'))
    return F.finalize_bmesh(bm, name, root, mat, grain_axis=grain, smooth=True, seed=seed, loc=loc)


def build_abacus():
    """A 13-rod abacus lying flat (32 x 17 cm, 2.4 cm high): a dark frame, a beam a third of the way across, two beads
    above it and five below on each rod, some counted beads pushed to the beam."""
    root = F.make_empty('QN04e_Abacus_Root')
    rng = random.Random(51)
    m = qb.teahouse_wood('M_QN04e_AbacusFrame', stain=(0.34, 0.24, 0.17), burnished=True)
    m_bd = bpy.data.materials.new('M_QN04e_AbacusBead')   # small turned beads: smooth, oiled by fingers, the scan's grain faint
    N, L, Bs = F._nodes(m_bd)
    wd = S.pbr(N, L, 'Wood060', S.box_vec(N, L, 0.25), box=True, blend=0.3)
    L.new(F._mix(N, L, 1.0, S.huesat(N, L, wd['Color'], sat=0.8, val=0.55), (0.55, 0.42, 0.34), 'MULTIPLY'), Bs.inputs['Base Color'])
    Bs.inputs['Roughness'].default_value = 0.38
    L.new(F._bump(N, L, S.to_fac(N, L, wd['Displacement']), strength=0.08, dist=0.0005), Bs.inputs['Normal'])
    parts = []
    W, Dp, bar, hb = 0.32, 0.17, 0.016, 0.024
    for nm, c, sz, g in (('F', (0, -Dp / 2 + bar / 2, hb / 2), (W, bar, hb), 'X'), ('B', (0, Dp / 2 - bar / 2, hb / 2), (W, bar, hb), 'X'),
                         ('L', (-W / 2 + bar / 2, 0, hb / 2), (bar, Dp - 2 * bar - 0.002, hb), 'Y'),
                         ('R', (W / 2 - bar / 2, 0, hb / 2), (bar, Dp - 2 * bar - 0.002, hb), 'Y')):
        parts.append(F.hewn_timber(root, f'Frame_{nm}', c, sz, m, grain_axis=g, bevel=0.002, wobble=0.0004, seed=52 + len(parts),
                                   ground_flat=True))
    yb = Dp / 2 - bar - 0.040                      # the beam: upper deck (2 beads) toward +Y
    parts.append(F.hewn_timber(root, 'Beam', (0, yb, hb / 2 + 0.001), (W - 2 * bar - 0.002, 0.008, hb - 0.006), m, grain_axis='X',
                               bevel=0.0015, wobble=0.0003, seed=57))
    xs = [-(W / 2 - bar - 0.0125) + (W - 2 * bar - 0.025) * i / 12 for i in range(13)]
    zr = hb / 2 + 0.001
    m_rod = qb.teahouse_wood('M_QN04e_AbacusRod', stain=(0.55, 0.45, 0.32))
    y_in0, y_in1 = -Dp / 2 + bar, Dp / 2 - bar
    bead = [(0.0, -0.0065), (0.0025, -0.0065), (0.0098, -0.0012), (0.0098, 0.0012), (0.0025, 0.0065), (0.0, 0.0065)]
    bh = 0.0130
    for i, x in enumerate(xs):
        parts.append(qc.tube(f'Rod_{i}', [Vector((x, y_in0 - 0.004, zr)), Vector((x, y_in1 + 0.004, zr))], [0.0016, 0.0016], m_rod, root, sides=6))
        # lower deck: 5 beads from the front bar up to the beam; k counted beads pushed against the beam
        k = rng.choice((0, 0, 0, 1, 2, 3, 4))
        lo0, lo1 = y_in0 + bh / 2 + 0.0004, yb - 0.004 - bh / 2 - 0.0004
        ys = [lo0 + bh * j for j in range(5 - k)] + [lo1 - bh * j for j in range(k)]
        up = rng.choice((0, 0, 1))
        hi0, hi1 = yb + 0.004 + bh / 2 + 0.0004, y_in1 - bh / 2 - 0.0004
        ys += [hi1 - bh * j for j in range(2 - up)] + [hi0 + bh * j for j in range(up)]
        for j, y in enumerate(ys):
            parts.append(_lathe_obj(f'Bead_{i}_{j}', bead, root, m_bd, (x, y, zr), axis='Y', sides=10, seed=60 + 13 * i + j, grain='Y'))
    meta = {'name_zh': '算盤', 'size': '0.32 x 0.17 x 0.024 m', 'collision': False,
            'note': '十三檔木算盤平放：深色框、上二下五珠，幾檔撥了珠。茶屋和陶器店櫃檯都用。'}
    return root, parts, [], meta


def build_ledger():
    """A thread-bound account book lying closed (18 x 25 cm), a corner of its cover dog-eared, a bamboo brush resting on a
    small dark ink stone beside it."""
    root = F.make_empty('QN04e_Ledger_Root')
    parts = []
    m_pg = book_paper_mat('M_QN04e_Pages', col=(0.68, 0.62, 0.50), soil=0.2)
    m_cv = book_paper_mat('M_QN04e_Cover', col=(0.50, 0.40, 0.27), soil=0.45)
    m_th = qb.rope_mat('M_QN04e_Thread')
    bw, bl, bt = 0.18, 0.25, 0.016
    parts.append(qb.slab('Pages', root, m_pg, (bl - 0.006, bw - 0.006, bt - 0.004), (0.0, 0.0, 0.0022 + (bt - 0.004) / 2), grain='Y',
                         round_r=0.002, step=0.02, seed=81))
    for nm, z in (('Back', 0.0), ('Front', bt - 0.0012)):
        # a 1.2 mm card: a subdivided box (6 x 8 across its face) so the front's corner can curl
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * bw, v.co.y * bl, (v.co.z + 0.5) * 0.0012 + z))
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs((e.verts[0].co - e.verts[1].co).z) < 1e-6], cuts=7,
                                  use_grid_fill=True)
        if nm == 'Front':   # the dog-eared corner (front right) curls up
            for v in bm.verts:
                d = -(v.co.x - bw / 2) + (v.co.y + bl / 2)
                if d < 0.06:
                    v.co.z += 0.010 * (1 - d / 0.06) ** 2
        parts.append(F.finalize_bmesh(bm, f'Cover_{nm}', root, m_cv, grain_axis='Y', smooth=False, seed=82 + (nm == 'Front')))
    for k in range(4):   # the binding: four stitches over the left edge
        y = -bl / 2 + bl * (k + 0.5) / 4
        x0 = -bw / 2 + 0.012
        pts = [Vector((x0, y, 0.0012)), Vector((-bw / 2 - 0.0012, y, 0.0025)), Vector((-bw / 2 - 0.0012, y, bt - 0.002)),
               Vector((x0, y, bt + 0.0008))]
        parts.append(qc.tube(f'Stitch_{k}', pts, [0.0011] * 4, m_th, root, sides=6))
    # the ink stone and the brush on it
    m_st = ink_stone_mat('M_QN04e_InkStone')
    sx, sy = bw / 2 + 0.065, -0.02
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * 0.075, v.co.y * 0.115, (v.co.z + 0.5) * 0.018))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.003, segments=2, affect='EDGES')
    top = max(v.co.z for v in bm.verts)
    for v in bm.verts:   # the grinding well: the top's middle sunk 3 mm
        if v.co.z > top - 1e-5 and abs(v.co.x) < 0.028 and abs(v.co.y) < 0.045:
            v.co.z -= 0.003
    parts.append(F.finalize_bmesh(bm, 'InkStone', root, m_st, grain_axis='Y', smooth=False, seed=83, loc=(sx, sy, 0.0)))
    m_bb = qc.bamboo_mat('M_QN04e_BrushShaft')
    m_hr = E.fibre_mat('M_QN04e_BrushHair', col=(0.06, 0.05, 0.045))
    a = math.radians(70)
    d = Vector((math.cos(a), math.sin(a), 0))
    p0 = Vector((sx, sy, 0.018 + 0.0040)) - d * 0.06   # resting on the stone's rim, 0.5 mm into it
    shaft = [p0 + d * (0.21 * t / 4) for t in range(5)]
    parts.append(qc.tube('BrushShaft', shaft, [0.0045] * 5, m_bb, root, sides=10))
    tip = [p0 - d * (0.035 * t / 3) + Vector((0, 0, -0.0012 * t)) for t in range(4)]
    parts.append(qc.tube('BrushHair', tip, [0.0048, 0.0042, 0.0028, 0.0008], m_hr, root, sides=10))
    meta = {'name_zh': '帳本、毛筆、硯台', 'size': '0.33 x 0.26 x 0.03 m', 'collision': False,
            'origin_axis': 'origin under the book\'s centre; the ink stone and brush lie beside it at +X',
            'note': '線裝帳本合著平放，封面一角翹起，左邊四道縫線；旁邊一塊黑硯、一支竹桿毛筆擱在硯上。'}
    return root, parts, [], meta


def build_cashbox():
    """A small wooden cash box (30 x 20 x 14 cm): board sides, a lid on two iron strap hinges with a coin slot, an iron
    hasp at the front; corners worn."""
    root = F.make_empty('QN04e_CashBox_Root')
    parts = []
    m = qb.teahouse_wood('M_QN04e_Box', stain=(0.40, 0.28, 0.19), burnished=True)
    m_dk = qb.teahouse_wood('M_QN04e_BoxIn', stain=(0.16, 0.11, 0.08))
    m_fe = E.cast_iron_mat('M_QN04e_BoxIron')
    W, Dp, H, t = 0.30, 0.20, 0.115, 0.012
    parts.append(qb.slab('Bottom', root, m, (W, Dp, t), (0, 0, t / 2), grain='X', round_r=0.002, step=0.03, seed=91))
    for nm, c, sz, g in (('F', (0, -Dp / 2 + t / 2, t + (H - t) / 2), (W, t, H - t), 'X'), ('B', (0, Dp / 2 - t / 2, t + (H - t) / 2), (W, t, H - t), 'X'),
                         ('L', (-W / 2 + t / 2, 0, t + (H - t) / 2), (t, Dp - 2 * t - 0.001, H - t), 'Y'),
                         ('R', (W / 2 - t / 2, 0, t + (H - t) / 2), (t, Dp - 2 * t - 0.001, H - t), 'Y')):
        parts.append(F.hewn_timber(root, f'Side_{nm}', c, sz, m, grain_axis=g, bevel=0.002, wobble=0.0005, seed=92 + len(parts)))
    # the lid: a frame of four boards round a 7 mm coin slot, the box's dark inside showing through it
    zl = H + 0.0015
    lt = 0.016
    sw, sl = 0.007, 0.070
    for nm, c, sz in (('LidF', (0, -(Dp / 2 + sw / 2) / 2 - sw / 4, zl + lt / 2), (W + 0.006, Dp / 2 - sw / 2 + 0.003, lt)),
                      ('LidB', (0, (Dp / 2 + sw / 2) / 2 + sw / 4, zl + lt / 2), (W + 0.006, Dp / 2 - sw / 2 + 0.003, lt)),
                      ('LidL', (-(W / 2 + sl / 2) / 2 - 0.0015, 0, zl + lt / 2), (W / 2 - sl / 2 + 0.003, sw - 0.0004, lt)),
                      ('LidR', ((W / 2 + sl / 2) / 2 + 0.0015, 0, zl + lt / 2), (W / 2 - sl / 2 + 0.003, sw - 0.0004, lt))):
        parts.append(F.hewn_timber(root, nm, c, sz, m, grain_axis='X', bevel=0.0018, wobble=0.0004, seed=97 + len(parts)))
    parts.append(qb.slab('Inside', root, m_dk, (W - 2 * t - 0.004, Dp - 2 * t - 0.004, 0.004), (0, 0, t + 0.003), grain='X', round_r=0.001,
                         step=0.03, seed=99))
    # iron: two strap hinges over the back edge, the hasp down the front with its staple
    for sx in (-1, 1):
        x = sx * 0.085
        pts = [Vector((x, 0.025, zl + lt + 0.0012)), Vector((x, Dp / 2 + 0.003, zl + lt + 0.0012)), Vector((x, Dp / 2 + 0.0035, zl + 0.002)),
               Vector((x, Dp / 2 + 0.0035, H - 0.035))]
        parts.append(qc.tube(f'Hinge_{sx}', pts, [0.0016] * 4, m_fe, root, sides=6))
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * 0.026, v.co.y * 0.004, v.co.z * 0.055))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0012, segments=1, affect='EDGES')
    parts.append(F.finalize_bmesh(bm, 'Hasp', root, m_fe, grain_axis='Z', smooth=False, seed=101, loc=(0, -Dp / 2 - 0.0045, H - 0.012)))
    parts.append(E.ring_tube('Staple', (0, -Dp / 2 - 0.0095, H - 0.032), 0.006, 0.0014, m_fe, root, axis='Y', n=12, sides=6))
    meta = {'name_zh': '錢箱', 'size': '0.31 x 0.21 x 0.13 m', 'collision': False,
            'note': '小木錢箱：板拼箱身，蓋子中間一道投錢縫（看得到裡面暗），後面兩條鐵鉸鏈、前面鐵扣搭。'}
    return root, parts, [], meta


def build_steelyard():
    """A hand steelyard hung from an iron hook on the wall (wall plane y = +0.13, clear of the 21 cm pan): a 60 cm tapered wooden beam with iron
    end caps, a lifting cord near one end, an iron hook below it carrying a shallow woven bamboo pan on three cords, and
    an iron weight on a cord loop along the beam. Origin under the pan's bottom (its lowest point, z = 0)."""
    root = F.make_empty('QN04e_Steelyard_Root')
    parts = []
    m_w = qb.teahouse_wood('M_QN04e_Beam', stain=(0.55, 0.40, 0.26), burnished=True)
    m_fe = E.cast_iron_mat('M_QN04e_ScaleIron')
    m_c = qb.rope_mat('M_QN04e_ScaleCord')
    m_pan = E.wicker_mat('M_QN04e_Pan', 'Wicker013', tile=0.12, tint=(1.0, 0.90, 0.70), val=1.45)
    zb = 0.34                                       # the beam's axis
    xh = -0.20                                      # the hook (load) point; the lifting cord 5 cm toward the long arm
    beam = [(-0.0, 0.0), (0.0078, 0.0), (0.0074, 0.15), (0.0066, 0.40), (0.0058, 0.60), (0.0, 0.60)]
    o = _lathe_obj('Beam', [(r, z) for r, z in beam], root, m_w, (-0.25, 0.0, zb), axis='X', sides=12, seed=111, grain='X')
    parts.append(o)
    for nm, x in (('CapL', -0.25), ('CapR', 0.35)):
        parts.append(_lathe_obj(nm, [(0.0, -0.006), (0.0108, -0.006), (0.0108, 0.006), (0.0, 0.006)], root, m_fe, (x, 0.0, zb), axis='X',
                                sides=12, seed=112 + (nm == 'CapR'), grain='X'))
    # lifting cord from the beam up to the wall hook
    xl = xh + 0.05
    top = Vector((xl, 0.010, zb + 0.10))
    parts.append(E.rope_tube('LiftCord', [Vector((xl - 0.008, 0, zb + 0.006)), Vector((xl - 0.004, 0.01, zb + 0.06)), top,
                                          Vector((xl + 0.004, 0.01, zb + 0.06)), Vector((xl + 0.008, 0, zb + 0.006))], 0.0022, m_c, root, sides=6))
    parts.append(qc.tube('WallHook', [top + Vector((0, -0.004, -0.004)), top + Vector((0, 0.0, 0.008)), top + Vector((0, 0.06, 0.010)),
                                      Vector((xl, 0.13 + 0.02, zb + 0.112))], [0.0026] * 4, m_fe, root, sides=6))
    # the load hook below the beam and the pan's three cords
    hk = [Vector((xh, 0, zb - 0.006)), Vector((xh, 0, zb - 0.045)), Vector((xh + 0.012, 0, zb - 0.060)), Vector((xh + 0.020, 0, zb - 0.048))]
    parts.append(qc.tube('LoadHook', hk, [0.0026, 0.0026, 0.0024, 0.0022], m_fe, root, sides=6))
    R = 0.105
    pan = [(0.0, 0.0), (0.07, 0.0), (0.095, 0.014), (R, 0.032), (R + 0.004, 0.036), (R - 0.004, 0.036), (R - 0.008, 0.030),
           (0.091, 0.017), (0.068, 0.005), (0.0, 0.005)]
    parts.append(_lathe_obj('Pan', pan, root, m_pan, (xh + 0.012, 0.0, 0.0), axis='Z', sides=28, seed=115))
    pc = Vector((xh + 0.012, 0.0, 0.0))
    knot = Vector((xh + 0.012, 0.0, zb - 0.064))
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        rim = pc + Vector((R * math.cos(a), R * math.sin(a), 0.036))
        parts.append(qc.tube(f'PanCord_{k}', [rim, rim.lerp(knot, 0.5), knot], [0.0012] * 3, m_c, root, sides=5))
    # the weight on its loop at the long arm
    xw = 0.17
    parts.append(E.ring_tube('WeightLoop', (xw, 0.0, zb - 0.016), 0.019, 0.0016, m_c, root, axis='Y', n=14, sides=5))
    wt = [(0.0, 0.0), (0.016, 0.0), (0.018, 0.006), (0.015, 0.026), (0.008, 0.036), (0.004, 0.040), (0.0, 0.041)]
    parts.append(_lathe_obj('Weight', wt, root, m_fe, (xw, 0.0, zb - 0.035 - 0.041 - 0.004), axis='Z', sides=14, seed=117))
    parts.append(qc.tube('WeightCord', [Vector((xw, 0, zb - 0.035)), Vector((xw, 0, zb - 0.042))], [0.0016] * 2, m_c, root, sides=5))
    meta = {'name_zh': '桿秤（掛在牆上）', 'size': '0.61 x 0.23 x 0.47 m', 'collision': False,
            'origin_axis': 'origin under the pan, which hangs off-centre (the hook end of the beam): x is not the bounds centre',
            'note': '60 cm 木秤桿、兩端鐵帽；提繩掛在牆上的鐵鉤，鉤下鐵掛鉤吊一只淺竹編秤盤（三條繩），秤砣用繩圈掛在長臂上。'}
    return root, parts, [], meta


# ---------------------------------------------------------------- QN04g straw
def _straw_strand(name, a, b, lift, r, m, root, segs=5, n=Vector((0, 0, 1))):
    """A straw stalk from a to b (both set into what it lies on), arched lift away along n: it touches its support at
    its ends and crosses its surface at an angle there, never lying along it."""
    pts = [a.lerp(b, t / segs) + n * (lift * math.sin(math.pi * t / segs)) for t in range(segs + 1)]
    return qc.tube(name, pts, [r] * (segs + 1), m, root, sides=3)


def _seg_dist(a0, a1, b0, b1):
    """Shortest distance between segments a0-a1 and b0-b1 (sampled, good enough at straw scale)."""
    best = 9.0
    for i in range(9):
        p = a0.lerp(a1, i / 8)
        d = b1 - b0
        t = max(0.0, min(1.0, (p - b0).dot(d) / max(d.length_squared, 1e-12)))
        best = min(best, (p - (b0 + d * t)).length)
    return best


def _clear_of(new, kept, min_angle=5.0, min_gap=0.006, min_any=0.0):
    """A straight stalk new = (p0, p1) may go in when no kept stalk runs within min_angle degrees of parallel to it and
    within min_gap of it: two thin tubes lying along each other read as one and their faces would coincide."""
    d = (new[1] - new[0]).normalized()
    for q0, q1 in kept:
        if min_any > 0.0 and _seg_dist(new[0], new[1], q0, q1) < min_any:
            return False
        e = (q1 - q0).normalized()
        if abs(d.dot(e)) > math.cos(math.radians(min_angle)) and _seg_dist(new[0], new[1], q0, q1) < min_gap:
            return False
    return True


def straw_bulk_mat(name, col=(0.60, 0.46, 0.24), streak=False):
    """Packed straw (a bundle's skin, a heap's body): the thatch scan box-projected so its stalks run along world Z on
    the sides, with the dark gaps between stalks kept dark and the scan's height as relief."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    th = S.pbr(N, L, 'ThatchedRoof001A', S.box_vec(N, L, 0.35), box=True, blend=0.15)
    lum = N.new('ShaderNodeRGBToBW'); L.new(th['Color'], lum.inputs[0])
    c = F._mix(N, L, 1.0, F._ramp(N, L, lum.outputs[0], [(0.26, (0.18, 0.15, 0.12)), (0.40, (0.70, 0.66, 0.60)), (0.52, (1.08, 1.02, 0.94))]),
               col, 'MULTIPLY')
    n1 = F._nz(N, L, 6.0, detail=4, rough=0.6)
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', F._mask(N, L, n1, 0.45, 0.75), 0.35), c, (0.30, 0.22, 0.12))   # older, greyer patches
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.03
    c = F._mix(N, L, 0.7, c, F._ramp(N, L, ao.outputs['AO'], [(0.2, (0.35, 0.32, 0.28)), (0.9, (1, 1, 1))]), 'MULTIPLY')
    h = F._mask(N, L, S.to_fac(N, L, th['Displacement']), 0.35, 0.74)
    if streak:   # a bundle's skin: stalks side by side along its length, 3-5 mm wide, dark between them, each its own tone
        tc = N.new('ShaderNodeTexCoord')
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (150.0, 150.0, 1.6)
        L.new(tc.outputs['Object'], mp.inputs['Vector'])
        st = N.new('ShaderNodeTexNoise'); st.inputs['Scale'].default_value = 1.0; st.inputs['Detail'].default_value = 2.0
        L.new(mp.outputs['Vector'], st.inputs['Vector'])
        gaps = F._mask(N, L, st.outputs['Fac'], 0.33, 0.42)             # 0 in the dark seams between stalks
        c = F._mix(N, L, F._mth(N, L, 'SUBTRACT', 1.0, gaps), c, (0.26, 0.19, 0.09))
        mp2 = N.new('ShaderNodeMapping'); mp2.inputs['Scale'].default_value = (110.0, 110.0, 0.8)
        L.new(tc.outputs['Object'], mp2.inputs['Vector'])
        st2 = N.new('ShaderNodeTexNoise'); st2.inputs['Scale'].default_value = 1.0; st2.inputs['Detail'].default_value = 1.0
        L.new(mp2.outputs['Vector'], st2.inputs['Vector'])
        c = F._mix(N, L, 1.0, c, F._ramp(N, L, st2.outputs['Fac'], [(0.36, (0.92, 0.92, 0.88)), (0.50, (1.10, 1.0, 0.82)),
                                                                    (0.64, (1.22, 1.06, 0.74))]), 'MULTIPLY')   # grey and gold stalks
        h = F._mth(N, L, 'MULTIPLY', h, gaps)
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.88
    L.new(F._bump(N, L, h, strength=1.0, dist=0.003), B.inputs['Normal'])
    return m


def uv_strip(o):
    """Tag the side faces (quads) of a swept tube: the export keeps their GrainUV as one strip (see build_qn_items_export.py)."""
    at = o.data.attributes.new('uv_strip', 'FLOAT', 'FACE')
    at.data.foreach_set('value', [1.0 if len(p_.vertices) == 4 else 0.0 for p_ in o.data.polygons])
    return o


def cut_ends_mat(name):
    """The sawn end of a bundle of straw: packed hollow stalk ends, 3-5 mm across, each a gold ring round a dark hole,
    the gaps between them dark."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    tc = N.new('ShaderNodeTexCoord')
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 260.0; vo.inputs['Randomness'].default_value = 0.9
    L.new(tc.outputs['Object'], vo.inputs['Vector'])
    vo2 = N.new('ShaderNodeTexVoronoi'); vo2.feature = 'DISTANCE_TO_EDGE'; vo2.inputs['Scale'].default_value = 260.0
    vo2.inputs['Randomness'].default_value = 0.9
    L.new(tc.outputs['Object'], vo2.inputs['Vector'])
    ring = F._ramp(N, L, vo.outputs['Distance'], [(0.10, (0.10, 0.07, 0.04)), (0.18, (0.62, 0.47, 0.22)), (0.40, (0.55, 0.42, 0.20))])
    c = F._mix(N, L, F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, vo2.outputs['Distance'], 0.02, 0.07)), ring, (0.12, 0.09, 0.05))
    n1 = F._nz(N, L, 30.0, detail=3, rough=0.6)
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, n1, [(0.35, (0.82, 0.82, 0.8)), (0.65, (1.12, 1.05, 0.9))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.9
    L.new(F._bump(N, L, vo.outputs['Distance'], strength=0.6, dist=0.002), B.inputs['Normal'])
    return m


def crumb_bed_mat(name):
    """Clay crumbs and pottery dust swept into a heap: red-brown fired-clay grit (2-6 mm lumps, a few pale chips of glaze),
    dust-grey where it is fine, close to the earth floor it lies on."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    tc = N.new('ShaderNodeTexCoord')
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 220.0
    L.new(tc.outputs['Object'], vo.inputs['Vector'])
    vo2 = N.new('ShaderNodeTexVoronoi'); vo2.inputs['Scale'].default_value = 520.0
    L.new(tc.outputs['Object'], vo2.inputs['Vector'])
    n1 = F._nz(N, L, 9.0, detail=4, rough=0.6)
    base = F._ramp(N, L, n1, [(0.35, (0.20, 0.15, 0.11)), (0.55, (0.30, 0.22, 0.155)), (0.75, (0.37, 0.31, 0.26))])
    lumps = F._ramp(N, L, vo.outputs['Color'], [(0.0, (0.80, 0.72, 0.66)), (0.5, (1.05, 0.95, 0.88)), (0.85, (1.25, 1.05, 0.90)),
                                                (0.97, (1.9, 1.8, 1.6))])
    c = F._mix(N, L, 1.0, base, lumps, 'MULTIPLY')
    grit = F._mask(N, L, vo2.outputs['Distance'], 0.05, 0.30)
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', 1.0, grit), 0.6), c, (0.12, 0.09, 0.07))
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.95
    h = F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', vo.outputs['Distance'], -1.0), F._mth(N, L, 'MULTIPLY', grit, 0.4))
    L.new(F._bump(N, L, h, strength=0.9, dist=0.003), B.inputs['Normal'])
    return m


def _hull_up(xs, zs):
    """Upper convex hull of the profile (xs ascending): a stiff stalk rests on the highest points under it and spans
    straight between them."""
    pts = list(zip(xs, zs))
    hull = []
    for p_ in pts:
        while len(hull) >= 2 and (hull[-1][0] - hull[-2][0]) * (p_[1] - hull[-2][1]) - (hull[-1][1] - hull[-2][1]) * (p_[0] - hull[-2][0]) >= 0:
            hull.pop()
        hull.append(p_)
    out = []
    j = 0
    for x in xs:
        while j < len(hull) - 2 and hull[j + 1][0] < x:
            j += 1
        (x0, z0), (x1, z1) = hull[j], hull[min(j + 1, len(hull) - 1)]
        out.append(z0 if x1 == x0 else z0 + (z1 - z0) * (x - x0) / (x1 - x0))
    return out


def _drape(rng, n, centre_fn, len_rng, r_rng, ground, gap=0.0011, cell=0.01):
    """Drop n straight stalks from above, one after another: each lies on the ground surface (1.1 mm clear of it, so no
    facet lies on it) or on the stalks already down (0.6 mm clear: round on round), stiff, spanning straight between the
    highest points under it. The stalks already down are kept as segments, and every new stalk is sampled every 3 mm, so
    no crossing slips between samples. Returns [(points, radius)]. Stalks never pass through each other."""
    grid = {}
    out = []
    def seg_d(x, y, a_, b_):
        dx, dy = b_[0] - a_[0], b_[1] - a_[1]
        L2 = dx * dx + dy * dy
        t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((x - a_[0]) * dx + (y - a_[1]) * dy) / L2))
        qx, qy = a_[0] + dx * t, a_[1] + dy * t
        return math.hypot(x - qx, y - qy), a_[2] + (b_[2] - a_[2]) * t
    for _ in range(n):
        cx, cy = centre_fn()
        if ground(cx, cy) <= 0.004:
            continue
        ang = rng.uniform(0, math.pi)
        ln = rng.uniform(*len_rng)
        r = rng.uniform(*r_rng)
        ns = max(8, int(ln / 0.003))
        dx, dy = math.cos(ang), math.sin(ang)
        ss = [-ln / 2 + ln * i / (ns - 1) for i in range(ns)]
        raw = []
        for s_ in ss:
            x, y = cx + dx * s_, cy + dy * s_
            g = ground(x, y)
            z = (g + r + gap) if g > 0.0 else r + 0.0002
            seen = set()
            for (sa, sb, pr, sid) in grid.get((int(math.floor(x / cell)), int(math.floor(y / cell))), ()):
                if sid in seen:
                    continue
                seen.add(sid)
                reach = r + pr + 0.0006
                d, pz = seg_d(x, y, sa, sb)
                if d < reach:
                    z = max(z, pz + math.sqrt(reach * reach - d * d))
            raw.append(z)
        zs = _hull_up(ss, raw)
        pts = [Vector((cx + dx * s_, cy + dy * s_, z)) for s_, z in zip(ss, zs)]
        keep = pts[::4] + ([pts[-1]] if (len(pts) - 1) % 4 else [])
        out.append((keep, r))
        reachmax = r + 0.0019 + 0.0006
        for i in range(len(pts) - 1):
            sa, sb = tuple(pts[i]), tuple(pts[i + 1])
            sid = (len(out), i)
            for ix in range(int(math.floor((min(sa[0], sb[0]) - reachmax) / cell)), int(math.floor((max(sa[0], sb[0]) + reachmax) / cell)) + 1):
                for iy in range(int(math.floor((min(sa[1], sb[1]) - reachmax) / cell)), int(math.floor((max(sa[1], sb[1]) + reachmax) / cell)) + 1):
                    grid.setdefault((ix, iy), []).append((sa, sb, r, sid))
    return out


def build_strawpile():
    """A loose heap of dry rice straw on the floor (about 75 cm across, 20 cm high): an uneven, round-edged mound of
    packed straw, and four hundred stalks dropped over it one after another - each lies stiff on the mound or on the
    stalks already there, so they cross and pile but never pass through each other or lie flat on the mound."""
    root = F.make_empty('QN04g_StrawPile_Root')
    rng = random.Random(61)
    m_bulk = straw_bulk_mat('M_QN04g_StrawHeap')
    m = stalk_mat('M_QN04g_Straw')
    from mathutils import noise as mnoise
    R, H = 0.33, 0.17
    def rim(th):
        return R * (1 + 0.13 * math.sin(3 * th + 1.0) + 0.07 * math.sin(5 * th + 2.3) + 0.04 * math.sin(9 * th + 0.4))
    def hgt(x, y):
        th = math.atan2(y, x)
        rho = math.hypot(x, y) / rim(th)
        if rho >= 1.0:
            return 0.0
        lump = 1 + 0.22 * mnoise.noise(Vector((x * 9, y * 9, 1.7)))
        return H * (1 - rho * rho) ** 0.75 * lump
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('GrainUV')
    NR, NA = 12, 48
    rings = []
    for k in range(NR + 1):
        ring = []
        for j in range(NA):
            th = 2 * math.pi * j / NA
            rr = rim(th) * (k / NR) ** 0.85
            x, y = rr * math.cos(th), rr * math.sin(th)
            ring.append(bm.verts.new((x, y, hgt(x, y) * (1 if k < NR else 0) + (0.0015 if k < NR else 0.0))))
        rings.append(ring)
    top = bm.verts.new((0, 0, hgt(0, 0) + 0.0015))
    for j in range(NA):
        bm.faces.new((top, rings[1][j], rings[1][(j + 1) % NA]))
    for k in range(1, NR):
        for j in range(NA):
            j2 = (j + 1) % NA
            bm.faces.new((rings[k][j], rings[k + 1][j], rings[k + 1][j2], rings[k][j2]))
    for f in bm.faces:
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
        for lp in f.loops:
            lp[uvl].uv = (lp.vert.co.x / 0.6 + 0.5, lp.vert.co.y / 0.6 + 0.5)
    mound = qc.link('Mound', bm, m_bulk, root, recalc=False)
    parts, det = [mound], []
    ground = lambda x, y: hgt(x, y) + 0.0015 if hgt(x, y) > 0.0 else 0.0
    def centre():   # anywhere over the mound, a little thicker towards the middle, out to its edge
        th = rng.uniform(0, 2 * math.pi)
        rho = 0.96 * rng.random() ** 0.62
        return rim(th) * rho * math.cos(th), rim(th) * rho * math.sin(th)
    stalks = _drape(rng, 600, centre, (0.10, 0.26), (0.0014, 0.0020), ground)
    for k, (pts, r) in enumerate(stalks):
        det.append(uv_strip(qc.tube(f'Stalk_{k}', pts, [r] * len(pts), m, root, sides=3)))
    meta = {'name_zh': '墊貨的稻草堆', 'size': '0.75 x 0.65 x 0.21 m', 'collision': False,
            'origin_axis': "origin under the mound's middle; its edge is uneven, so x is not the bounds centre",
            'note': '地上一堆乾稻草：底下一個邊緣不規則的稻草矮丘，上面四百多根稻稈一根根落下來亂搭，'
                    '每根硬硬地架在草堆或先落下的稈上，互相交疊、不穿過。包陶器用。'}
    return root, parts, det, meta


def build_strawbundle():
    """A bundle of rice straw 90 cm long and 20 cm thick standing on end, bound twice with straw rope and pinched in at
    the bands. Its skin is ridged with the stalks lying side by side (each ridge a stalk), the top a ragged spray of cut
    ends, the foot splayed a little; loose stalks arch over the skin."""
    root = F.make_empty('QN04g_StrawBundle_Root')
    rng = random.Random(67)
    m_bulk = straw_bulk_mat('M_QN04g_BundleSkin', col=(0.70, 0.53, 0.24), streak=True)
    m_end = cut_ends_mat('M_QN04g_BundleEnds')
    m = stalk_mat('M_QN04g_StrawB')
    m_r = straw_rope_mat('M_QN04g_StrawRope')
    from mathutils import noise as mnoise
    parts, det = [], []
    R, H = 0.095, 0.90
    bands = (0.25, 0.68)
    pinch = lambda z: sum(0.016 * math.exp(-((z - zb) / 0.05) ** 2) for zb in bands)
    splay = lambda z: 0.012 * max(0.0, 1 - z / 0.08) ** 2 + 0.008 * max(0.0, (z - (H - 0.10)) / 0.10) ** 2
    NS, NZ = 96, 40
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('GrainUV')
    ridge_phase = [rng.uniform(0, 2 * math.pi) for _ in range(NS)]
    rows = []
    for i in range(NZ + 1):
        z = H * i / NZ
        row = []
        for j in range(NS):
            a = 2 * math.pi * j / NS
            ridge = 0.0022 * (0.5 + 0.5 * math.cos(a * NS / 2))          # every other column a stalk's crown
            rr = R - pinch(z) + splay(z) + ridge + 0.0015 * mnoise.noise(Vector((math.cos(a) * 3, math.sin(a) * 3, z * 8)))
            row.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
        rows.append(row)
    for i in range(NZ):
        for j in range(NS):
            j2 = (j + 1) % NS
            bm.faces.new((rows[i][j], rows[i][j2], rows[i + 1][j2], rows[i + 1][j]))
    # the cut ends: a ragged top (rings stepping in, each vertex its own height) and a flat-ish foot
    prev = rows[-1]
    for k, f_ in enumerate((0.82, 0.60, 0.36)):
        ring = []
        for j in range(NS):
            a = 2 * math.pi * j / NS
            rr = (R + 0.006) * f_
            ring.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), H + 0.004 * (k + 1) + rng.uniform(-0.006, 0.012))))
        for j in range(NS):
            j2 = (j + 1) % NS
            bm.faces.new((prev[j], prev[j2], ring[j2], ring[j]))
        prev = ring
    ctop = bm.verts.new((0, 0, H + 0.012))
    for j in range(NS):
        bm.faces.new((prev[j], prev[(j + 1) % NS], ctop))
    cbot = bm.verts.new((0, 0, 0.0))
    for j in range(NS):
        bm.faces.new((rows[0][(j + 1) % NS], rows[0][j], cbot))
    for f in bm.faces:
        f.normal_update()
        c_ = f.calc_center_median()
        out_ = Vector((c_.x, c_.y, 0.0)) if c_.z > 0.001 and c_.z < H - 0.001 else Vector((0, 0, 1 if c_.z > H / 2 else -1))
        if f.normal.dot(out_) < 0:
            f.normal_flip()
        cap = abs(f.normal.z) > 0.5
        for lp in f.loops:
            co = lp.vert.co
            lp[uvl].uv = (co.x / 0.8, co.y / 0.8) if cap else (co.z / 0.8, math.atan2(co.y, co.x) * R / 0.8)
    core = qc.link('Core', bm, m_bulk, root, recalc=False)
    core.data.materials.append(m_end)
    for poly in core.data.polygons:   # the flat cut top and the foot show the stalks' hollow ends
        if abs(poly.normal.z) > 0.6:
            poly.material_index = 1
    parts.append(core)
    for zb in bands:
        rb = R - pinch(zb) + 0.0022 + 0.0065 * 1.3
        parts.append(E.ring_tube(f'Band_{zb}', (0, 0, zb), rb, 0.0065, m_r, root, axis='Z', n=32, sides=7))
        parts.append(_knot(f'BandKnot_{zb}', Vector((0, -rb, zb)), 0.012, m_r, root, int(zb * 100)))
    kept = []
    k = 0
    tries = 0
    while k < 36 and tries < 2000:   # stalks arched over the skin
        tries += 1
        a = rng.uniform(0, 2 * math.pi)
        z0 = rng.uniform(0.04, H - 0.30)
        z1 = z0 + rng.uniform(0.16, 0.30)
        a1 = a + rng.uniform(-0.25, 0.25)
        def on(aa, z):
            r = R - pinch(z) + splay(z) - 0.001
            return Vector((r * math.cos(aa), r * math.sin(aa), z))
        p0, p1 = on(a, z0), on(a1, z1)
        nrm = Vector((math.cos((a + a1) / 2), math.sin((a + a1) / 2), 0))
        lift = rng.uniform(0.009, 0.016)
        mid = (p0 + p1) / 2 + nrm * lift
        if not (_clear_of((p0, mid), kept, 8.0, 0.008, 0.0045) and _clear_of((mid, p1), kept, 8.0, 0.008, 0.0045)):
            continue
        kept += [(p0, mid), (mid, p1)]
        det.append(_straw_strand(f'Stalk_{k}', p0, p1, lift, 0.0016, m, root, segs=6, n=nrm))
        k += 1
    k = 0
    tries = 0
    while k < 24 and tries < 3000:   # a few longer stalks standing out of the cut top, splayed outward
        tries += 1
        a = rng.uniform(0, 2 * math.pi)
        r0 = rng.uniform(0.0, R - 0.01)
        p0 = Vector((r0 * math.cos(a), r0 * math.sin(a), H - 0.015))
        lean = rng.uniform(0.2, 0.7) * (r0 / R + 0.25)
        p1 = p0 + Vector((math.cos(a) * lean * 0.10, math.sin(a) * lean * 0.10, rng.uniform(0.04, 0.10)))
        if not _clear_of((p0, p1), kept, 8.0, 0.006, 0.0035):
            continue
        kept.append((p0, p1))
        det.append(uv_strip(qc.tube(f'Top_{k}', [p0, p0.lerp(p1, 0.5), p1], [0.0015] * 3, m, root, sides=3)))
        k += 1
    meta = {'name_zh': '一捆稻草', 'size': '0.23 x 0.23 x 1.0 m', 'collision': False,
            'origin_axis': 'origin on the bundle axis; the spray of cut ends leans one way, so x is not the bounds centre',
            'note': '90 cm 長的稻草捆直立：表面一條條稻稈的稜、兩道草繩勒出腰，腳微微散開，頂上一叢參差的切口往外散，外面還有幾十根散稈。'}
    return root, parts, det, meta


# ---------------------------------------------------------------- QN04h broken pottery
def _hole(o, centre_a, z0, z1, half, seed, raw=1.0):
    """Knock a jagged hole through a thrown body (both walls) round angle centre_a between heights z0..z1 (m), bridge the
    outside and inside edges of the break into a raw-clay break face, and mark the break raw (glaze_chip)."""
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    rng = random.Random(seed)
    jag = [rng.uniform(-0.25, 0.25) for _ in range(9)]
    def inside(co):
        a = math.atan2(co.y, co.x)
        da = math.atan2(math.sin(a - centre_a), math.cos(a - centre_a))
        u = (da / half + 1) / 2                        # 0..1 across
        if not 0.0 <= u <= 1.0:
            return False
        j = jag[min(8, int(u * 8))] * (z1 - z0)
        zz0 = z0 + (z1 - z0) * 0.15 * abs(math.sin(u * 7.0)) + j * 0.3
        zz1 = z1 - (z1 - z0) * 0.25 * (abs(2 * u - 1) ** 1.5) + j * 0.4
        return zz0 < co.z < zz1
    kill = [f for f in bm.faces if inside(f.calc_center_median())]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    edges = [e for e in bm.edges if e.is_boundary]
    if edges:
        try:
            bmesh.ops.bridge_loops(bm, edges=edges)
        except Exception as ex:   # keep the hole open rather than fail
            print('bridge failed', ex)
    bm.to_mesh(me); bm.free()
    me.update()
    gc = me.attributes['glaze_chip'].data if 'glaze_chip' in me.attributes else None
    if gc is not None:
        for v in me.vertices:
            a = math.atan2(v.co.y, v.co.x)
            da = abs(math.atan2(math.sin(a - centre_a), math.cos(a - centre_a)))
            if da < half * 1.15 and z0 - 0.02 < v.co.z < z1 + 0.02:
                near = any(inside(v.co + Vector((dx, dy, dz))) for dx, dy, dz in ((0.01, 0, 0), (-0.01, 0, 0), (0, 0.01, 0), (0, -0.01, 0),
                                                                                (0, 0, 0.01), (0, 0, -0.01)))
                if near:
                    gc[v.index].value = raw
    return o


def build_brokenjar():
    """A big brown jar (55 cm) lying on its side, a chunk broken out of its shoulder so the dark inside shows, the break's
    edges raw reddish clay, a crack running down from the hole."""
    root = F.make_empty('QN04h_BrokenJar_Root')
    mat = qc.glaze('M_QN04h_BrokenJar_Glaze', 'soy', 241.3, flow=((0.11, 0.06, 0.028), 0.48, 0.25, 0.30))
    wall = [(125, 0), (150, 25), (205, 140), (222, 270), (205, 390), (150, 480), (110, 515), (98, 530)]
    sub = F.make_empty('BJ_Sub', parent=root)
    o, top = P.open_vessel('BrokenJar', sub, mat, wall, 11.0, 7.0, 241.3, foot_cut=16.0)
    _hole(o, 0.3, 0.33, 0.47, 0.55, 243)
    # lie it down: its axis along X, the hole up and toward the shop (-Y), resting on its belly
    sub.rotation_euler = (0.0, math.pi / 2, 0.0)
    # roll it on its own axis so the hole (at 0.3 rad) faces up and toward the shop: local (cos a, sin a, 0) lands on
    # world (0, sin a, -cos a), wanted (0, -0.5, 0.85), a = -2.6
    o.rotation_euler = (0.0, 0.0, -2.6 - 0.3)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    zmin = min(p.z for p in pts)
    cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2
    cy = (min(p.y for p in pts) + max(p.y for p in pts)) / 2
    sub.location = (-cx, -cy, -zmin)
    meta = {'name_zh': '破甕（側躺）', 'size': '0.55 x 0.45 x 0.45 m', 'collision': True,
            'note': '55 cm 褐釉甕側躺，肩上破一個大洞看得到裡面，破口是沒上釉的紅褐陶胎；口朝一邊。'}
    return root, [o], [], meta


def _shard(name, root, mat, rng, size, curve, t=0.0055):
    """A curved shard: a random star outline bent onto a cylinder of radius 1/curve, t thick, edges raw (glaze_chip)."""
    bm = bmesh.new()
    n = 7
    pts = []
    for j in range(n):
        a = 2 * math.pi * j / n + rng.uniform(-0.25, 0.25)
        r = size * rng.uniform(0.55, 1.0)
        pts.append((r * math.cos(a), r * math.sin(a) * rng.uniform(0.6, 1.0)))
    def bend(x, y, z):
        return Vector((x, y, z + curve * x * x / 2))
    top = [bm.verts.new(bend(x, y, t)) for x, y in pts]
    bot = [bm.verts.new(bend(x, y, 0.0)) for x, y in pts]
    ct, cb = bm.verts.new(bend(0, 0, t)), bm.verts.new(bend(0, 0, 0.0))
    for j in range(n):
        j2 = (j + 1) % n
        bm.faces.new((ct, top[j], top[j2]))
        bm.faces.new((cb, bot[j2], bot[j]))
        bm.faces.new((bot[j], bot[j2], top[j2], top[j]))
    return qc.link(name, bm, mat, root, attrs={'glaze_chip': lambda co: 0.85 if abs(co.z - t / 2) < t * 0.45 and (co.x ** 2 + co.y ** 2) > (size * 0.4) ** 2 else 0.15},
                   recalc=False)


def _settle(o, supports, bite=0.0012):
    """Drop o straight down until it rests: on the floor (its lowest point at z = 0) or on the first of `supports` under
    it, sunk `bite` into it so the two touch."""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    vs = [o.matrix_world @ v.co for v in o.data.vertices]
    drop = min(v.z for v in vs)
    if supports:
        verts, tris = [], []
        for s_ in supports:
            off = len(verts)
            verts += [s_.matrix_world @ v.co for v in s_.data.vertices]
            tris += [[off + i for i in p.vertices] for p in s_.data.polygons]
        bvh = BVHTree.FromPolygons(verts, tris)
        for v in vs[::max(1, len(vs) // 60)]:
            loc, _, _, d = bvh.ray_cast(v, Vector((0, 0, -1)))
            if loc is not None:
                drop = min(drop, d + bite)
    o.location.z -= drop
    bpy.context.view_layer.update()


def build_shardpile():
    """A low pile of broken pottery (55 cm across): curved shards of brown, green and black jars, each tilted its own way
    and dropped until it rests on the floor or on the shards already there; a broken bowl on top. The pile stays a low
    mound (a shard that would stand above it goes elsewhere)."""
    root = F.make_empty('QN04h_ShardPile_Root')
    rng = random.Random(251)
    mats = [qc.glaze('M_QN04h_Shard_Brown', 'soy', 251.1), qc.glaze('M_QN04h_Shard_Green', 'green', 252.3),
            qc.glaze('M_QN04h_Shard_Black', 'black', 253.7)]
    parts = []
    # the bed: crumbs and clay dust in a low mound with a ragged edge under everything (what every shard rests on)
    from mathutils import noise as mnoise
    def brim(th):
        return 0.25 * (1 + 0.12 * math.sin(3 * th + 0.7) + 0.07 * math.sin(7 * th + 2.0) + 0.05 * math.sin(13 * th))
    def bed_h(x, y):
        th = math.atan2(y, x)
        rho = math.hypot(x, y) / brim(th)
        if rho >= 1.0:
            return 0.0
        return 0.013 * (1 - rho * rho) ** 0.8 * (1 + 0.35 * mnoise.noise(Vector((x * 30, y * 30, 3.1))))
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('GrainUV')
    NR, NA = 8, 40
    rings = []
    for k in range(NR + 1):
        ring = []
        for j in range(NA):
            th = 2 * math.pi * j / NA
            rr = brim(th) * (k / NR) ** 0.85
            x, y = rr * math.cos(th), rr * math.sin(th) * 0.88
            ring.append(bm.verts.new((x, y, bed_h(x, y / 0.88) + (0.0008 if k < NR else 0.0))))
        rings.append(ring)
    ctr = bm.verts.new((0, 0, bed_h(0, 0) + 0.0008))
    for j in range(NA):
        bm.faces.new((ctr, rings[1][j], rings[1][(j + 1) % NA]))
    for k in range(1, NR):
        for j in range(NA):
            j2 = (j + 1) % NA
            bm.faces.new((rings[k][j], rings[k + 1][j], rings[k + 1][j2], rings[k][j2]))
    for f in bm.faces:
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
        for lp in f.loops:
            lp[uvl].uv = (lp.vert.co.x / 0.6 + 0.5, lp.vert.co.y / 0.6 + 0.5)
    bed = qc.link('Bed', bm, crumb_bed_mat('M_QN04h_ClayBed'), root, recalc=False)
    parts.append(bed)
    mound = lambda x, y: 0.012 + 0.06 * max(0.0, 1 - (x * x + y * y) / 0.05)
    for k in range(40):
        size = rng.uniform(0.03, 0.075)
        sh = _shard(f'Shard_{k}', root, mats[k % 3 if rng.random() < 0.7 else 0], rng, size, rng.uniform(4.0, 11.0))
        sh.rotation_euler = (rng.uniform(0.06, 0.32) * rng.choice((-1, 1)), rng.uniform(0.05, 0.30) * rng.choice((-1, 1)),
                             rng.uniform(0, 6.28))
        for _try in range(14):
            a = rng.uniform(0, 2 * math.pi)
            r = min(brim(a) * 0.80, abs(rng.gauss(0, 0.11)))   # on the bed, never past its ragged edge
            x, y = r * math.cos(a), r * math.sin(a) * 0.85
            sh.location = (x, y, 0.6)
            _settle(sh, parts)
            top = max((sh.matrix_world @ v.co).z for v in sh.data.vertices)
            if top <= mound(x, y):
                break
        parts.append(sh)
    for k in range(16):   # chips that skittered out to the thin edge of the crumbs
        sh = _shard(f'Chip_{k}', root, mats[k % 3], rng, rng.uniform(0.012, 0.022), rng.uniform(4.0, 9.0))
        sh.rotation_euler = (rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), rng.uniform(0, 6.28))
        for _try in range(12):   # it has to come to rest in the crumbs themselves, not perched on a shard's edge
            a = rng.uniform(0, 2 * math.pi)
            r = brim(a) * rng.uniform(0.80, 0.93)
            x, y = r * math.cos(a), r * math.sin(a) * 0.88
            sh.location = (x, y, 0.6)
            _settle(sh, parts)
            bpy.context.view_layer.update()
            low = min((sh.matrix_world @ v.co).z for v in sh.data.vertices)
            if low <= bed_h(x, y / 0.88) + 0.0016:
                break
        parts.append(sh)
    m_b = qc.glaze('M_QN04h_HalfBowl', 'cream', 255.1)
    bk, _ = P.open_vessel('HalfBowl', root, m_b, [(31, 0), (60, 25), (72, 55), (75, 60)], 4.0, 1.5, 255.1, foot_cut=5.0, rib=0.15)
    _hole(bk, 0.0, 0.012, 0.075, 1.35, 257)
    bk.rotation_euler = (0.30, -0.15, 2.2)
    bk.location = (0.04, -0.03, 0.6)
    _settle(bk, parts)
    parts.append(bk)
    meta = {'name_zh': '碎陶片堆', 'size': '0.75 x 0.65 x 0.09 m', 'collision': False,
            'origin_axis': 'origin under the pile\'s middle; the shards fall where they fall, so x is not the bounds centre',
            'note': '一堆破陶：底下一層紅褐陶土碎屑的低矮土堆，邊緣參差；褐、青、黑三種釉的弧形碎片四十片各自斜躺在上面或下面的碎片上，土堆邊上還散著十幾片濺出來的小碎片，最上面一只缺了大半邊的碗；破口露紅褐胎。'}
    return root, parts, [], meta


# ---------------------------------------------------------------- QN04i carrying pole and baskets
def _basket(tag, root, loc, m_w, m_rim, m_r, m_s, mat_bowl, rng):
    parts = []
    R, H = 0.25, 0.19
    prof = [(0.0, 0.006), (0.17, 0.006), (0.20, 0.0), (0.205, 0.004), (0.235, 0.08), (R, 0.16), (R + 0.002, H),
            (R - 0.010, H), (R - 0.012, 0.16), (0.225, 0.08), (0.196, 0.016), (0.0, 0.016)]
    bm = F.make_lathe_bmesh(prof, sides=36, wobble_amp=0.0025, seed=rng.randint(1, 99))
    parts.append(F.finalize_bmesh(bm, f'{tag}_Body', root, m_w, grain_axis='Z', smooth=True, seed=rng.randint(1, 99), loc=loc))
    c = Vector(loc)
    parts.append(E.ring_tube(f'{tag}_Rim', c + Vector((0, 0, H + 0.006)), R - 0.004, 0.009, m_rim, root, axis='Z', n=36, sides=8))
    # straw bedding inside, the bowls nested in it
    bm = F.make_lathe_bmesh([(0.0, 0.10), (0.12, 0.095), (0.20, 0.11), (0.226, 0.135), (0.0, 0.135)][::-1] + [(0.0, 0.10)],
                            sides=24, wobble_amp=0.006, seed=rng.randint(1, 99))
    bed = F.finalize_bmesh(bm, f'{tag}_Straw', root, m_s, grain_axis='X', smooth=True, seed=rng.randint(1, 99), loc=c + Vector((0, 0, -0.07)))
    parts.append(bed)
    sroot, bowls = P.stack(f'{tag}_Bowls', 'A', 'cream', 261.0 + rng.random(), 3, 150, 62, 62, 4.0, False)
    sroot.parent = root
    sroot.location = c + Vector((0.01, -0.01, 0.065))
    parts += bowls
    for k in range(12):   # stalks sticking up round the bowls
        a = rng.uniform(0, 2 * math.pi)
        r0 = rng.uniform(0.09, 0.20)
        p0 = c + Vector((r0 * math.cos(a), r0 * math.sin(a), 0.06))
        p1 = p0 + Vector((0.04 * math.cos(a + 0.4), 0.04 * math.sin(a + 0.4), rng.uniform(0.05, 0.10)))
        parts.append(_straw_strand(f'{tag}_Stalk_{k}', p0, p1, 0.006, 0.0018, m_s, root, segs=4))
    # the three ropes up from the rim, gathered in a loop that has fallen over the bowls
    g = c + Vector((rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), 0.30))
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.3
        rim = c + Vector(((R - 0.004) * math.cos(a), (R - 0.004) * math.sin(a), H + 0.012))
        mid = rim.lerp(g, 0.5) + Vector((0, 0, 0.03))
        parts.append(E.rope_tube(f'{tag}_Rope_{k}', [rim, mid, g], 0.0045, m_r, root, sides=6))
    loop = [g + Vector((0.06 * math.sin(math.pi * t / 10), 0.0, -0.09 * (1 - math.cos(math.pi * t / 10)) / 2)) for t in range(11)]
    parts.append(E.rope_tube(f'{tag}_Loop', loop, 0.0045, m_r, root, sides=6))
    parts.append(_knot(f'{tag}_Knot', g, 0.011, m_r, root, rng.randint(1, 99)))
    return parts


def build_polebaskets():
    """Two shallow bamboo baskets set down on the floor, each with bowls in straw and its three ropes gathered in a loop,
    and the bamboo carrying pole leaning on the wall (y = 0) between them."""
    root = F.make_empty('QN04i_PoleBaskets_Root')
    rng = random.Random(271)
    m_w = E.wicker_mat('M_QN04i_Basket', 'Wicker005', tile=0.18, tint=(1.0, 0.90, 0.70), val=1.45)
    m_rim = qc.bamboo_mat('M_QN04i_Rim')
    m_r = straw_rope_mat('M_QN04i_Rope')
    m_s = stalk_mat('M_QN04i_Straw')
    m_p = qc.bamboo_mat('M_QN04i_Pole')
    mat_bowl = None
    parts = []
    for k, x in enumerate((-0.36, 0.36)):
        parts += _basket(f'B{k}', root, (x, -0.30, 0.0), m_w, m_rim, m_r, m_s, mat_bowl, rng)
    # the pole: 1.6 m bamboo, its foot on the floor between the baskets, its top on the wall
    rp = 0.022
    foot = Vector((0.66, -0.12, 0.0))                 # outside the right basket, clear of a window above the baskets
    top = Vector((0.72, -rp - 0.001, 1.52))
    d = (top - foot).normalized()
    pts = [foot + d * (1.6 * t / 8) for t in range(9)]
    pts[0].z = 0.0
    o = qc.tube('Pole', pts, [rp, rp * 1.02, rp, rp * 1.03, rp, rp * 1.02, rp, rp * 0.98, rp * 0.96], m_p, root, sides=12)
    bpy.context.view_layer.update()
    zmin = min((o.matrix_world @ v.co).z for v in o.data.vertices)
    o.location.z -= zmin
    parts.append(o)
    meta = {'name_zh': '扁擔和兩只竹筐', 'size': '1.22 x 0.52 x 1.55 m', 'collision': False,
            'origin_axis': 'origin on the floor between the baskets; the pole leans on the wall behind (y = 0)',
            'note': '兩只淺竹筐放在地上，筐裡墊稻草、放三只碗，三條繩收成一個結倒在碗上；竹扁擔靠在後面牆上。'}
    return root, parts, [], meta


ITEMS = {'Counter': build_counter, 'StrawJar_A': build_strawjar_a, 'StrawJar_B': build_strawjar_b, 'BowlBundle': build_bowlbundle,
         'Abacus': build_abacus, 'Ledger': build_ledger, 'CashBox': build_cashbox, 'Steelyard': build_steelyard,
         'StrawPile': build_strawpile, 'StrawBundle': build_strawbundle, 'BrokenJar': build_brokenjar, 'ShardPile': build_shardpile,
         'PoleBaskets': build_polebaskets}


def build(item):
    root, parts, det, meta = ITEMS[item]()
    bpy.context.view_layer.update()
    for o in det:   # the export keeps parts named Detail_* apart (judged at 0.2 mm among themselves: straw stalks)
        if not o.name.startswith('Detail_'):
            o.name = 'Detail_' + o.name
    for o in parts + det:
        if o.type == 'MESH':
            E.clean(o)
            zs = [(o.matrix_world @ v.co).z - root.matrix_world.translation.z for v in o.data.vertices]
            F.set_point_attr(o.data, 'zw', zs)   # height above the piece's floor, for dust_low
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
