"""QN03b 茶屋的方桌和長凳（桌 3、凳 4）。對照 art/references/QN03b/table-bench-three-view-cand-1.png 與 prompt.txt。

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn03b.py -- Table_A [Bench_A ...]

每一款是一個獨立資產 QN03b_<款>，原點在底部中心 z = 0，正面朝 -Y。build(variant) 在目前場景建好那一款，回傳
(main_objs, detail_objs, meta)；匯出（烘圖集、LOD、碰撞）在 build_qn03b_export.py。
  Table_A  牙板＋角牙、低橫棖（三視圖這款，樣品）
  Bench_A  八字腳、長橫棖＋端橫棖，右前腳短一截、腳下墊一片碎瓦（樣品）
桌面茶漬做在材質裡（烘進 Albedo），刀痕是桌面板上真的 V 形淺溝。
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
import qn_furn as F   # noqa: E402
import qn_scan as S   # noqa: E402

BLEND_DIR = HERE / 'blend'


# ---------------------------------------------------------------- materials
def teahouse_wood(name, stain=(0.62, 0.48, 0.34), rings=(), cuts=(), burnished=False, fresh=0.0):
    """Weathered mid grey-brown tea-house wood (lighter and greyer than the pharmacy); rings = tea stains on up faces,
    each (x, y, radius, width, strength) in world metres (the asset is built and baked at the origin)."""
    m = F.make_sickbed_wood(name, stain=stain, burnished=burnished)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    base_link = next(l for l in L if l.to_socket == B.inputs['Base Color'])
    col = base_link.from_socket
    # round 2: the photo wood reads orange; pull it to a dry grey-brown, grey it more on the big patches (sun, wiping)
    # and push the grain pores and seams darker (grime), as on the three-view
    hs = N.new('ShaderNodeHueSaturation')
    hs.inputs['Saturation'].default_value = 0.74
    hs.inputs['Value'].default_value = 1.30
    L.new(col, hs.inputs['Color'])
    col = F._mix(N, L, 1.0, hs.outputs['Color'], (1.10, 0.98, 0.80), 'MULTIPLY')   # round 4: warmer, ochre not mauve
    big = F._nz(N, L, 2.2, detail=5, rough=0.62)
    col = F._mix(N, L, F._mth(N, L, 'MULTIPLY', F._mask(N, L, big, 0.55, 0.80), 0.18), col, (0.50, 0.42, 0.33))
    pores = F._nz(N, L, 1.0, detail=10, rough=0.75, stretch=(4.0, 60.0, 1.0),
                  vec=next(n for n in N if n.type == 'UVMAP').outputs['UV'])
    col = F._mix(N, L, F._mth(N, L, 'MULTIPLY', F._mask(N, L, pores, 0.60, 0.72), 0.32), col, (0.13, 0.10, 0.08))
    if fresh:   # a replaced part in new, unweathered wood: pale yellow, little grime
        # (colour sockets clamp at 1, so brighten with ADD and a mix toward pale new wood, not a >1 multiply)
        col = F._mix(N, L, fresh, col, (0.20, 0.15, 0.07), 'ADD')
        col = F._mix(N, L, fresh * 0.45, col, (0.66, 0.52, 0.34))
    L.remove(base_link)
    if not rings and not cuts:
        L.new(col, B.inputs['Base Color'])
        return m
    geo = N.new('ShaderNodeNewGeometry')
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sep.inputs['Vector'])
    nrm = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'], nrm.inputs['Vector'])
    up = F._mask(N, L, nrm.outputs['Z'], 0.80, 0.95)
    brk = F._nz(N, L, 38.0, detail=4, rough=0.7)          # breaks the ring line up like a real dried stain
    total = None
    for (cx, cy, r, w, s) in rings or [(9.0, 9.0, 0.01, 0.001, 0.0)]:
        dx = F._mth(N, L, 'SUBTRACT', sep.outputs['X'], cx)
        dy = F._mth(N, L, 'SUBTRACT', sep.outputs['Y'], cy)
        d = F._mth(N, L, 'SQRT', F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', dx, dx), F._mth(N, L, 'MULTIPLY', dy, dy)))
        edge = F._mth(N, L, 'ABSOLUTE', F._mth(N, L, 'SUBTRACT', d, r))
        ring = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, edge, w * 0.25, w))      # sharp dried edge
        fill = F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, d, r * 0.85, r)), 0.30)
        one = F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'MAXIMUM', ring, fill), s)
        total = one if total is None else F._mth(N, L, 'MAXIMUM', total, one)
    total = F._mth(N, L, 'MULTIPLY', total, F._mask(N, L, brk, 0.25, 0.55))
    total = F._mth(N, L, 'MULTIPLY', total, up)
    stained = F._mix(N, L, 1.0, col, (0.30, 0.20, 0.12), 'MULTIPLY')
    out = F._mix(N, L, total, col, stained)
    # knife cuts: thin dark lines with a bump dip, segments (x0, y0, x1, y1, width) in world metres on up faces
    if cuts:
        cut = None
        for (x0, y0, x1, y1, w) in cuts:
            dx, dy = x1 - x0, y1 - y0
            ln = math.hypot(dx, dy)
            ux, uy = dx / ln, dy / ln
            px = F._mth(N, L, 'SUBTRACT', sep.outputs['X'], x0)
            py = F._mth(N, L, 'SUBTRACT', sep.outputs['Y'], y0)
            t = F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', px, ux), F._mth(N, L, 'MULTIPLY', py, uy))
            tc = F._mth(N, L, 'MINIMUM', F._mth(N, L, 'MAXIMUM', t, 0.0), ln)
            ex = F._mth(N, L, 'SUBTRACT', px, F._mth(N, L, 'MULTIPLY', tc, ux))
            ey = F._mth(N, L, 'SUBTRACT', py, F._mth(N, L, 'MULTIPLY', tc, uy))
            dd = F._mth(N, L, 'SQRT', F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', ex, ex), F._mth(N, L, 'MULTIPLY', ey, ey)))
            # thinner toward both ends of the stroke
            taper = F._mth(N, L, 'POWER', F._mth(N, L, 'SINE', F._mth(N, L, 'MULTIPLY', tc, math.pi / ln)), 0.5)
            one = F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, dd, w * 0.2, w)), taper)
            cut = one if cut is None else F._mth(N, L, 'MAXIMUM', cut, one)
        cut = F._mth(N, L, 'MULTIPLY', cut, up)
        out = F._mix(N, L, F._mth(N, L, 'MULTIPLY', cut, 0.85), out, (0.10, 0.075, 0.055))
        nrm_link = next(l for l in L if l.to_socket == B.inputs['Normal'])
        bump = N.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 0.9
        bump.inputs['Distance'].default_value = 0.002
        bump.invert = True
        L.new(cut, bump.inputs['Height'])
        L.new(nrm_link.from_socket, bump.inputs['Normal'])
        L.remove(nrm_link)
        L.new(bump.outputs['Normal'], B.inputs['Normal'])
    L.new(out, B.inputs['Base Color'])
    return m


def tile_shard_mat(name='M_QN03b_TileShard'):
    """Grey-blue fired roof tile (the village's black tiles), a broken edge showing paler body."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    n1 = F._nz(N, L, 22.0, detail=8, rough=0.65)
    n2 = F._nz(N, L, 140.0, detail=3, rough=0.5)
    c = F._ramp(N, L, n1, [(0.3, (0.075, 0.078, 0.082)), (0.55, (0.12, 0.12, 0.118)), (0.8, (0.17, 0.165, 0.155))])
    c = F._mix(N, L, 0.35, c, F._ramp(N, L, n2, [(0.35, (0.6, 0.6, 0.6)), (0.65, (1.1, 1.08, 1.05))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.86
    L.new(F._bump(N, L, n2, strength=0.35, dist=0.002), B.inputs['Normal'])
    return m


# ---------------------------------------------------------------- geometry helpers
def slab(name, parent, mat, size, center, grain='X', round_r=0.006, step=0.02, wobble=0.0012, seed=1,
         cuts=(), tv=0.5, wear_fn=None, sag=0.0, dip=0.0):
    """A plank with rounded long edges and a real grid on its faces (so knife cuts and sag have vertices to move).
    size = (length along grain, width, thickness); grain 'X' or 'Y'. cuts = [((u0, v0), (u1, v1), depth)] in the
    plank's own (along, across) metres from its centre, on the top face."""
    Lg, W, T = size
    r = min(round_r, T * 0.45, W * 0.3)
    prof = []   # (across, up) around the section, counter-clockwise seen from +along
    nf = max(2, int(W / step))
    # bottom flat (left->right), right edge, top flat (right->left), left edge, with rounded corners
    def arc(cx, cz, a0, a1, n=3):
        return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cz + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
    hw, ht = W / 2, T / 2
    prof += [(-hw + r + (W - 2 * r) * i / nf, -ht) for i in range(nf)]
    prof += arc(hw - r, -ht + r, -math.pi / 2, 0)[:-1]
    prof += arc(hw - r, ht - r, 0, math.pi / 2)[:-1]
    prof += [(hw - r - (W - 2 * r) * i / nf, ht) for i in range(nf)]
    prof += arc(-hw + r, ht - r, math.pi / 2, math.pi)[:-1]
    prof += arc(-hw + r, -ht + r, math.pi, 1.5 * math.pi)[:-1]
    na = max(2, int(Lg / step))
    sd = Vector((seed * 3.1, seed * 1.7, seed * 2.3))
    bm = bmesh.new()
    rings = []
    for i in range(na + 1):
        u = -Lg / 2 + Lg * i / na
        ring = []
        for (a, z) in prof:
            p = Vector((u, a, z))
            wob = wobble * noise.noise(p * 9.0 + sd)
            # thickness and width drift a little along the plank (hand-sawn), top surface undulates
            a2 = a * (1.0 + 0.02 * noise.noise(Vector((u * 2.1, 0, 0)) + sd))
            z2 = z + (wob if z > 0 else wob * 0.5) - sag * (1 - (2 * u / Lg) ** 2)   # the whole plank bows
            if dip and z > 0:   # a seat worn hollow in the middle, top face only
                z2 -= dip * max(0.0, 1 - (2 * u / (Lg * 0.8)) ** 2) ** 2 * max(0.0, 1 - (2 * a / W) ** 2)
            ring.append(bm.verts.new((u, a2, z2)))
        rings.append(ring)
    n = len(prof)
    for i in range(na):
        for j in range(n):
            j2 = (j + 1) % n
            bm.faces.new((rings[i][j], rings[i][j2], rings[i + 1][j2], rings[i + 1][j]))
    for end, ring in ((0, rings[0]), (1, rings[-1])):   # end grain: fan to a centre vertex (no n-gons)
        c = bm.verts.new((ring[0].co.x, 0.0, 0.0))
        for j in range(n):
            j2 = (j + 1) % n
            bm.faces.new((c, ring[j2], ring[j]) if end == 0 else (c, ring[j], ring[j2]))
    # knife cuts: three bisects (centre and +-w) through the top faces, then push the centre line down
    for (p0, p1, depth) in cuts:
        p0, p1 = Vector((p0[0], p0[1], 0)), Vector((p1[0], p1[1], 0))
        d = (p1 - p0).normalized()
        nn = Vector((-d.y, d.x, 0))
        w = 0.0014
        for off in (-w, 0.0, w):
            top = [f for f in bm.faces if f.normal.z > 0.7 and f.calc_center_median().z > ht * 0.5]
            geom = top + list({e for f in top for e in f.edges}) + list({v for f in top for v in f.verts})
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=p0 + nn * off, plane_no=nn)
        L_ = (p1 - p0).length
        for v in bm.verts:
            if v.co.z < ht * 0.5:
                continue
            q = Vector((v.co.x, v.co.y, 0)) - p0
            t = q.dot(d)
            if abs(q.dot(nn)) < 2e-4 and 0.0 < t < L_:
                v.co.z -= depth * math.sin(math.pi * t / L_) ** 0.5
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    if grain == 'Y':
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'Z'))
    o = F.finalize_bmesh(bm, name, parent, mat, grain_axis=grain, tv_val=tv, wear_fn=wear_fn, smooth=True,
                         weighted_normal=True, seed=seed, loc=center)
    return o


def cusp_spandrel(name, parent, mat, w, h, t, seed=1):
    """角牙: a flat corner bracket in the XZ plane, the inner corner at (0, 0) going +X and -Z, with a cusped curve."""
    pts = [(0.0, 0.0), (w, 0.0)]
    n = 14
    for i in range(1, n):   # concave curve from (w, 0) down to (0, -h) with a small cusp near the middle
        s = i / n
        x = w * (1 - s) ** 1.35
        z = -h * s ** 1.1
        cusp = 0.10 * h * math.exp(-((s - 0.45) / 0.07) ** 2)
        pts.append((x + cusp * 0.4, z + cusp))
    pts.append((0.0, -h))
    bm = bmesh.new()
    front = [bm.verts.new((x, -t / 2, z)) for x, z in pts]
    back = [bm.verts.new((x, t / 2, z)) for x, z in pts]
    m = len(pts)
    for i in range(m):
        i2 = (i + 1) % m
        bm.faces.new((front[i], front[i2], back[i2], back[i]))
    for ring, rev in ((front, False), (back, True)):
        edges = [bm.edges.get((ring[i], ring[(i + 1) % m])) for i in range(m)]
        res = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return F.finalize_bmesh(bm, name, parent, mat, grain_axis='X', tv_val=0.5, smooth=False, seed=seed)


def leg_between(name, parent, mat, top, bottom, sec, seed=1, tv=0.5, cut_z=0.0):
    """A square leg from `top` to `bottom` (world points), cut flat at z = cut_z (its foot) and with its section
    sec = (sx, sy). Splayed legs come out of a vertical hewn timber turned onto the axis."""
    top, bottom = Vector(top), Vector(bottom)
    axis = top - bottom
    Lg = axis.length + 0.06
    o = F.hewn_timber(parent, name, (0, 0, 0), (sec[0], sec[1], Lg), mat, grain_axis='Z', bevel=0.005,
                      wobble=0.0010, seed=seed, tv=tv)
    rot = Vector((0, 0, 1)).rotation_difference(axis.normalized()).to_matrix().to_4x4()
    mid = (top + bottom) / 2 + axis.normalized() * 0.0   # centre of the leg, the extra length split both ends
    o.data.transform(Matrix.Translation(mid) @ rot)
    o.location = (0, 0, 0)
    bm = bmesh.new(); bm.from_mesh(o.data)
    res = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, cut_z),
                                 plane_no=(0, 0, 1), clear_inner=True)
    cut_edges = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
    bmesh.ops.holes_fill(bm, edges=cut_edges, sides=0)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free()
    return o


# ---------------------------------------------------------------- the variants
def build_table_a():
    root = F.make_empty('QN03b_Table_A_Root')
    H, T, S = 0.78, 0.056, 0.90
    zt = H - T
    rings = [(-0.22, 0.14, 0.042, 0.005, 1.0), (-0.30, -0.05, 0.036, 0.0045, 0.8), (0.12, 0.20, 0.034, 0.004, 0.9),
             (0.20, 0.215, 0.040, 0.0045, 0.65), (-0.05, -0.20, 0.038, 0.0045, 0.7)]
    knife = [(0.20, -0.03, 0.13, -0.085, 0.0016), (0.215, -0.05, 0.15, -0.10, 0.0013), (-0.16, 0.05, -0.05, 0.03, 0.0011)]
    m_top = teahouse_wood('M_QN03b_TableA_Top', rings=rings, cuts=knife)
    m = teahouse_wood('M_QN03b_TableA_Frame')
    widths = [0.205, 0.245, 0.235, 0.215]   # four boards running front to back, 1.5 mm seams
    gap = 0.0015
    x = -S / 2
    # knife cuts in table (world) X, Y; a board running along Y has local along = Y, across = -(X - board centre)
    cuts_world = [((0.20, -0.03), (0.13, -0.085), 0.0016), ((0.215, -0.05), (0.15, -0.10), 0.0012),
                  ((-0.16, 0.05), (-0.05, 0.03), 0.0010)]
    scale = S / (sum(widths) + gap * 3)
    parts = []
    for i, w in enumerate(widths):
        w *= scale
        cx = x + w / 2
        cuts = [((a[1], -(a[0] - cx)), (b[1], -(b[0] - cx)), dpt) for a, b, dpt in cuts_world
                if abs((a[0] + b[0]) / 2 - cx) < w / 2 - 0.01]
        o = slab(f'TopBoard_{i}', root, m_top, (S, w, T), (cx, 0.0, zt + T / 2), grain='Y', seed=11 + i, cuts=(), round_r=0.013,
                 tv=0.35 + 0.3 * random.Random(i).random(),
                 wear_fn=lambda co: 0.9 if co.z > 0 and (abs(co.y) > S / 2 - 0.05) else 0.15)
        parts.append(o)
        x += w + gap
    leg, inset = 0.064, 0.040
    lx = S / 2 - inset - leg / 2
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        # legs run 12 mm up into the top boards (tenons), clear of the aprons' bevel rows
        parts.append(F.hewn_timber(root, f'Leg_{i}', (sx * lx, sy * lx, (zt + 0.012) / 2), (leg, leg, zt + 0.012), m, grain_axis='Z',
                                   bevel=0.005, wobble=0.0012, seed=21 + i, tv=0.4 + 0.08 * i, ground_flat=True))
    ap_h, ap_t = 0.070, 0.022
    out = S / 2 - inset - 0.012          # apron outer face, 12 mm behind the leg face
    az = zt + 0.004 - ap_h / 2          # front/back aprons run 4 mm up into the top boards
    span = 2 * lx + 0.02                 # ends run 1 cm into the legs
    for i, (cx, cy, ax) in enumerate(((0, -(out - ap_t / 2), 'X'), (0, out - ap_t / 2, 'X'),
                                      (-(out - ap_t / 2), 0, 'Y'), (out - ap_t / 2, 0, 'Y'))):
        # the side aprons are 8 mm lower at the top and 6 mm higher at the bottom: the two pairs cross inside the legs
        # and their bevel rows must not share a plane either
        size = (span, ap_t, ap_h) if ax == 'X' else (ap_t, span, ap_h - 0.014)
        parts.append(F.hewn_timber(root, f'Apron_{i}', (cx, cy, az if ax == 'X' else az - 0.001), size, m, grain_axis=ax, bevel=0.003,
                                   wobble=0.0008, seed=31 + i))
    # spandrels under the apron at each leg, in the apron plane, 2 mm behind its face
    sp_w, sp_h, sp_t = 0.115, 0.078, 0.018
    zb = az - ap_h / 2
    k = 0
    for face, (fy, rot) in {'F': (-(out - ap_t / 2 - 0.006), 0), 'B': (out - ap_t / 2 - 0.006, math.pi)}.items():
        for side in (-1, 1):
            o = cusp_spandrel(f'Spandrel_{face}{side}', root, m, sp_w, sp_h, sp_t, seed=41 + k)
            mx = Matrix.Scale(-1, 4, (1, 0, 0)) if side > 0 else Matrix.Identity(4)
            o.data.transform(mx)
            if side > 0:
                o.data.flip_normals()
            o.data.transform(Matrix.Rotation(rot, 4, 'Z'))
            ex = side * (lx - leg / 2 + 0.004) * (1 if rot == 0 else -1)
            o.data.transform(Matrix.Translation((ex, fy, zb + 0.004)))
            parts.append(o); k += 1
    for face, (fx, rot) in {'L': (-(out - ap_t / 2 - 0.006), math.pi / 2), 'R': (out - ap_t / 2 - 0.006, -math.pi / 2)}.items():
        for side in (-1, 1):
            o = cusp_spandrel(f'Spandrel_{face}{side}', root, m, sp_w, sp_h, sp_t, seed=41 + k)
            if side > 0:
                o.data.transform(Matrix.Scale(-1, 4, (1, 0, 0))); o.data.flip_normals()
            o.data.transform(Matrix.Rotation(rot, 4, 'Z'))
            o.data.transform(Matrix.Translation((fx, side * (lx - leg / 2 + 0.004) * (1 if rot > 0 else -1), zb + 0.010)))   # side aprons end 6 mm higher
            parts.append(o); k += 1
    # low stretchers, front/back and the two sides at two heights (staggered mortises)
    st = (0.036, 0.030)
    for i, (cx, cy, z, ax) in enumerate(((0, -lx, 0.105, 'X'), (0, lx, 0.105, 'X'), (-lx, 0, 0.128, 'Y'), (lx, 0, 0.128, 'Y'))):
        size = (2 * lx + 0.02, st[0], st[1]) if ax == 'X' else (st[0], 2 * lx + 0.02, st[1])
        parts.append(F.hewn_timber(root, f'Stretcher_{i}', (cx, cy, z), size, m, grain_axis=ax, bevel=0.004,
                                   wobble=0.0012, seed=51 + i, tv=0.3, wear_fn=lambda co: 0.6 if co.z > 0 else 0.0))
    meta = {'name_zh': '茶屋方桌 A（牙板角牙、低橫棖）', 'size': 'top 0.90 x 0.90 m, 0.78 m high',
            'note': '四塊沿前後方向的桌面板（1.5 mm 縫），桌面茶漬五圈（烘進 Albedo）和三道刀痕（桌面板上的 V 形淺溝）；牙板下四角各兩片角牙；腳間低橫棖前後 0.105 m、左右 0.128 m 錯開。'}
    return root, parts, [], meta


def tile_shard(name, parent, mat, center, crest_z, seed=5):
    """A broken piece of curved roof tile lying convex side up; its crest sits at crest_z."""
    rng = random.Random(seed)
    hx, hy, t = 0.045, 0.032, 0.0085
    sag = crest_z - t                      # bottom surface crest height (edges along x = +-hx touch the floor)
    out = []
    nr, na = 4, 22
    for i in range(na):
        a = 2 * math.pi * i / na
        rr = 1.0 + 0.18 * (rng.random() - 0.5) - (0.22 if 0.6 < a < 1.3 else 0.0)   # jagged break, one bite out
        out.append((hx * rr * math.cos(a), hy * rr * math.sin(a)))
    bm = bmesh.new()
    def zb(x):
        return max(0.0, sag * (1 - (x / hx) ** 2))
    top_rings, bot_rings = [], []
    for k in range(1, nr + 1):
        s = k / nr
        top_rings.append([bm.verts.new((x * s, y * s, zb(x * s) + t)) for x, y in out])
        bot_rings.append([bm.verts.new((x * s, y * s, zb(x * s))) for x, y in out])
    ct = bm.verts.new((0, 0, zb(0) + t)); cb = bm.verts.new((0, 0, zb(0)))
    for i in range(na):
        i2 = (i + 1) % na
        bm.faces.new((ct, top_rings[0][i], top_rings[0][i2]))
        bm.faces.new((cb, bot_rings[0][i2], bot_rings[0][i]))
        for k in range(nr - 1):
            bm.faces.new((top_rings[k][i], top_rings[k + 1][i], top_rings[k + 1][i2], top_rings[k][i2]))
            bm.faces.new((bot_rings[k][i2], bot_rings[k + 1][i2], bot_rings[k + 1][i], bot_rings[k][i]))
        bm.faces.new((top_rings[-1][i], bot_rings[-1][i], bot_rings[-1][i2], top_rings[-1][i2]))
    return F.finalize_bmesh(bm, name, parent, mat, grain_axis='X', tv_val=0.5, smooth=True, seed=seed, loc=center)


def build_bench_a():
    root = F.make_empty('QN03b_Bench_A_Root')
    Ls, Ws, Ts, H = 1.20, 0.25, 0.072, 0.45
    m = teahouse_wood('M_QN03b_BenchA_Wood', stain=(0.58, 0.45, 0.32), cuts=[(0.25, 0.04, 0.33, 0.06, 0.0013)])
    parts = []
    seat = slab('Seat', root, m, (Ls, Ws, Ts), (0, 0, H - Ts / 2), grain='X', round_r=0.016, seed=61, sag=0.003,
                wear_fn=lambda co: 0.85 if co.z > 0 else 0.0)
    parts.append(seat)
    zu = H - Ts
    sec = (0.060, 0.050)
    tops, bots = {}, {}
    short = (1, -1)                       # the right front leg is 12 mm short, a tile shard under it
    shard_t = 0.0125
    for sx in (-1, 1):
        for sy in (-1, 1):
            top = Vector((sx * 0.43, sy * 0.068, zu + 0.03))
            bot = Vector((sx * 0.49, sy * 0.112, 0.0))
            tops[(sx, sy)], bots[(sx, sy)] = top, bot
            cz = shard_t if (sx, sy) == short else 0.0
            parts.append(leg_between(f'Leg_{sx}{sy}', root, m, top, bot, sec, seed=70 + sx * 3 + sy, cut_z=cz,
                                     tv=0.35 + 0.1 * (sx + 1)))

    def on_leg(k, z):
        a, b = tops[k], bots[k]
        s = (z - b.z) / (a.z - b.z)
        return b + (a - b) * s
    for sy in (-1, 1):   # long stretchers front and back
        p, q = on_leg((-1, sy), 0.205), on_leg((1, sy), 0.205)
        c = (p + q) / 2
        parts.append(F.hewn_timber(root, f'LongRail_{sy}', (c.x, c.y, c.z), ((q - p).length + 0.03, 0.026, 0.030), m,
                                   grain_axis='X', bevel=0.004, wobble=0.0012, seed=80 + sy))
    for sx in (-1, 1):   # end rails
        p, q = on_leg((sx, -1), 0.150), on_leg((sx, 1), 0.150)
        c = (p + q) / 2
        parts.append(F.hewn_timber(root, f'EndRail_{sx}', (c.x, c.y, c.z), (0.026, (q - p).length + 0.03, 0.028), m,
                                   grain_axis='Y', bevel=0.004, wobble=0.0012, seed=85 + sx))
    b = bots[short]
    parts.append(tile_shard('TileShard', root, tile_shard_mat(), (b.x + 0.004, b.y - 0.003, 0.0), shard_t - 0.0004))
    meta = {'name_zh': '茶屋長凳 A（八字腳，短腳墊瓦片）', 'size': '1.20 x 0.25 m seat, 0.45 m high',
            'note': '一塊厚座板（中段被坐得微凹 3 mm，一道淺刀痕），兩端八字腳（X、Y 都外張），前後長橫棖 0.205 m、端橫棖 0.15 m；右前腳短 12 mm，腳下墊一片碎青瓦。'}
    return root, parts, [], meta


def round_leg_between(name, parent, mat, top, bottom, r_top, r_bot, seed=1, tv=0.5, cut_z=0.0, sides=10):
    """A shaved round leg (ten facets, slightly irregular) from `top` to `bottom`, foot cut flat at z = cut_z."""
    top, bottom = Vector(top), Vector(bottom)
    axis = top - bottom
    Lg = axis.length + 0.06
    n = 8
    prof = [(r_bot + (r_top - r_bot) * i / n, -Lg / 2 + Lg * i / n) for i in range(n + 1)]
    bm = F.make_lathe_bmesh(prof, sides=sides, wobble_amp=0.0012, wobble_freq=14.0, seed=seed)
    rot = Vector((0, 0, 1)).rotation_difference(axis.normalized()).to_matrix()
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=rot)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(top + bottom) / 2)
    res = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, cut_z),
                                 plane_no=(0, 0, 1), clear_inner=True)
    bmesh.ops.holes_fill(bm, edges=[e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)], sides=0)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return F.finalize_bmesh(bm, name, parent, mat, grain_axis='Z', tv_val=tv, smooth=True, seed=seed)


def iron_mat(name='M_QN03b_Iron'):
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    n1 = F._nz(N, L, 60.0, detail=6, rough=0.7)
    c = F._ramp(N, L, n1, [(0.35, (0.05, 0.045, 0.04)), (0.6, (0.13, 0.085, 0.055)), (0.8, (0.22, 0.12, 0.06))])
    L.new(c, B.inputs['Base Color'])
    B.inputs['Metallic'].default_value = 0.65
    B.inputs['Roughness'].default_value = 0.72
    L.new(F._bump(N, L, n1, strength=0.3, dist=0.001), B.inputs['Normal'])
    return m


def rope_mat(name='M_QN03b_Rope'):
    """Scanned twisted rope (Rope001) along the cord's GrainUV (loop_around), toned to old dry hemp/straw."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    rp = S.pbr(N, L, 'Rope001', S.uv_vec(N, L, 'GrainUV'))
    n1 = F._nz(N, L, 30.0, detail=5, rough=0.6)
    c = S.huesat(N, L, rp['Color'], sat=0.85, val=0.72)
    c = F._mix(N, L, 0.35, c, F._ramp(N, L, n1, [(0.3, (0.70, 0.68, 0.64)), (0.7, (1.0, 1.0, 1.0))]), 'MULTIPLY')
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.01
    c = F._mix(N, L, 0.5, c, F._ramp(N, L, ao.outputs['AO'], [(0.3, (0.45, 0.42, 0.38)), (0.9, (1, 1, 1))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    L.new(F._mth(N, L, 'ADD', 0.70, F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, rp['Roughness']), 0.25)), B.inputs['Roughness'])
    L.new(F._bump(N, L, S.to_fac(N, L, rp['Displacement']), strength=0.8, dist=0.0015), B.inputs['Normal'])
    return m


def loop_around(name, parent, mat, half_w, half_h, center, axis='X', tube=0.0035, turns=1, pitch=0.0, seed=1, round_r=0.006):
    """A cord/band wrapped round a rectangular section (half_w across, half_h up), centre on `center`, wrapping about
    `axis` ('X' or 'Y'); turns > 1 makes a helix advancing `pitch` per turn."""
    path = []
    hw, hh, r = half_w + tube, half_h + tube, round_r + tube
    corners = [(hw - r, hh - r, 0.0), (-(hw - r), hh - r, math.pi / 2), (-(hw - r), -(hh - r), math.pi), (hw - r, -(hh - r), 1.5 * math.pi)]
    per = []
    for cx, cz, a0 in corners:
        for i in range(5):
            a = a0 + (math.pi / 2) * i / 4
            per.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    n = len(per)
    seg = 6
    bm = bmesh.new()
    rings = []
    total = n * turns
    closed = pitch == 0.0 and turns == 1
    for k in range(total if closed else total + 1):
        a_, z_ = per[k % n]
        along = pitch * k / n
        p = Vector((along, a_, z_)) if axis == 'X' else Vector((a_, along, z_))
        a2, z2 = per[(k + 1) % n]
        nxt = Vector((pitch * (k + 1) / n, a2, z2)) if axis == 'X' else Vector((a2, pitch * (k + 1) / n, z2))
        t = (nxt - p).normalized()
        u = Vector((1, 0, 0)) if axis == 'X' else Vector((0, 1, 0))
        v = t.cross(u).normalized()
        u = v.cross(t).normalized()
        ring = [bm.verts.new(p + (u * math.cos(2 * math.pi * j / seg) + v * math.sin(2 * math.pi * j / seg)) * tube) for j in range(seg)]
        rings.append(ring)
    # GrainUV runs along the cord: u = length / (two girths), v = once round (the 2:1 Rope001 scan keeps its twist)
    uvl = bm.loops.layers.uv.new('GrainUV')
    girth = 2 * math.pi * tube
    acc = [0.0]
    for k in range(total):
        acc.append(acc[-1] + (rings[(k + 1) % len(rings)][0].co - rings[k][0].co).length)
    for k in range(total):
        nxt = rings[(k + 1) % len(rings)] if closed else rings[k + 1]
        for j in range(seg):
            j2 = (j + 1) % seg
            f = bm.faces.new((rings[k][j], rings[k][j2], nxt[j2], nxt[j]))
            for lp, (kk, jj) in zip(f.loops, ((k, j), (k, j + 1), (k + 1, j + 1), (k + 1, j))):
                lp[uvl].uv = (acc[kk] / (2 * girth), jj / seg)
    for ring, rev, kk in (() if closed else ((rings[0], True, 0), (rings[-1], False, total))):
        c = bm.verts.new(sum((v.co for v in ring), Vector()) / seg)
        for j in range(seg):
            j2 = (j + 1) % seg
            f = bm.faces.new((c, ring[j2], ring[j]) if rev else (c, ring[j], ring[j2]))
            for lp in f.loops:
                lp[uvl].uv = (acc[kk] / (2 * girth), 0.5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return F.finalize_bmesh(bm, name, parent, mat, grain_axis='X', tv_val=0.5, smooth=True, seed=seed, loc=center,
                            keep_existing_uv=True)


def nail_head(name, parent, mat, center, normal, r=0.0055, h=0.003, seed=1):
    bm = F.make_lathe_bmesh([(r * 0.95, 0.0), (r, h * 0.4), (r * 0.7, h), (r * 0.25, h * 1.1)], sides=10, wobble_amp=0.0004, seed=seed)
    bm.verts.ensure_lookup_table()
    rot = Vector((0, 0, 1)).rotation_difference(Vector(normal).normalized()).to_matrix()
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=rot)
    bmesh.ops.translate(bm, verts=bm.verts, vec=Vector(normal).normalized() * -0.0015)   # head seated 1.5 mm into the wood
    return F.finalize_bmesh(bm, name, parent, mat, grain_axis='X', tv_val=0.5, smooth=True, seed=seed, loc=center)


def bowtie_key(name, parent, mat, center, length=0.075, waist=0.018, end=0.034, proud=0.0015, depth=0.012, rot=0.0, seed=1):
    """蝴蝶榫: a bow-tie key let into the top across a crack, standing 1.5 mm proud of the worn top."""
    hl = length / 2
    pts = [(-hl, -end / 2), (0, -waist / 2), (hl, -end / 2), (hl, end / 2), (0, waist / 2), (-hl, end / 2)]
    bm = bmesh.new()
    top = [bm.verts.new((x, y, proud)) for x, y in pts]
    bot = [bm.verts.new((x, y, -depth)) for x, y in pts]
    n = len(pts)
    for i in range(n):
        i2 = (i + 1) % n
        bm.faces.new((bot[i], bot[i2], top[i2], top[i]))
    bm.faces.new(top); bm.faces.new(list(reversed(bot)))
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if all(v.co.z > 0 for v in e.verts)], offset=0.0012, segments=1, affect='EDGES')
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(rot, 3, 'Z'))
    return F.finalize_bmesh(bm, name, parent, mat, grain_axis='X', tv_val=0.3, smooth=False, seed=seed, loc=center)


def square_table(tag, S=0.90, H=0.78, T=0.056, widths=(0.205, 0.245, 0.235, 0.215), rings=(), knife=(), leg=0.064,
                 inset=0.040, splay=0.0, apron=True, ap_h=0.070, spandrels=True, stretch_z=((0.105, 0.128),),
                 round_r=0.013, stain=(0.62, 0.48, 0.34), seed=0, new_rail=None, crack=None):
    """The shared square-table frame. stretch_z: tuples of (front/back z, side z) for each stretcher ring."""
    root = F.make_empty(f'QN03b_{tag}_Root')
    zt = H - T
    cuts = list(knife)
    if crack:
        cuts.append(crack[0])
    m_top = teahouse_wood(f'M_QN03b_{tag}_Top', stain=stain, rings=rings, cuts=cuts)
    m = teahouse_wood(f'M_QN03b_{tag}_Frame', stain=stain)
    gap = 0.0015
    scale = S / (sum(widths) + gap * (len(widths) - 1))
    parts = []
    x = -S / 2
    for i, w in enumerate(widths):
        w *= scale
        cx = x + w / 2
        parts.append(slab(f'TopBoard_{i}', root, m_top, (S, w, T), (cx, 0.0, zt + T / 2), grain='Y', seed=seed + 11 + i,
                          round_r=round_r, tv=0.35 + 0.3 * random.Random(seed + i).random(),
                          wear_fn=lambda co: 0.9 if co.z > 0 and (abs(co.y) > S / 2 - 0.05) else 0.15))
        x += w + gap
    if crack:
        for k, (kx, ky, kr) in enumerate(crack[1]):
            parts.append(bowtie_key(f'Key_{k}', root, m, (kx, ky, H), rot=kr, seed=seed + 90 + k))
    lx = S / 2 - inset - leg / 2
    tops, bots = {}, {}
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        top = Vector((sx * lx, sy * lx, zt + 0.012))
        bot = Vector((sx * (lx + splay), sy * (lx + splay), 0.0))
        tops[(sx, sy)], bots[(sx, sy)] = top, bot
        if splay:
            parts.append(leg_between(f'Leg_{i}', root, m, top, bot, (leg, leg), seed=seed + 21 + i, tv=0.4 + 0.08 * i))
        else:
            parts.append(F.hewn_timber(root, f'Leg_{i}', (sx * lx, sy * lx, (zt + 0.012) / 2), (leg, leg, zt + 0.012), m,
                                       grain_axis='Z', bevel=0.005, wobble=0.0012, seed=seed + 21 + i, tv=0.4 + 0.08 * i,
                                       ground_flat=True))

    def on_leg(k, z):
        a, b = tops[k], bots[k]
        return b + (a - b) * ((z - b.z) / (a.z - b.z))
    ap_t = 0.022
    out = S / 2 - inset - 0.012
    az = zt + 0.004 - ap_h / 2
    if apron:
        span = 2 * lx + 0.02
        for i, (cx, cy, ax) in enumerate(((0, -(out - ap_t / 2), 'X'), (0, out - ap_t / 2, 'X'),
                                          (-(out - ap_t / 2), 0, 'Y'), (out - ap_t / 2, 0, 'Y'))):
            size = (span, ap_t, ap_h) if ax == 'X' else (ap_t, span, ap_h - 0.014)
            parts.append(F.hewn_timber(root, f'Apron_{i}', (cx, cy, az if ax == 'X' else az - 0.001), size, m, grain_axis=ax,
                                       bevel=0.003, wobble=0.0008, seed=seed + 31 + i))
    if apron and spandrels:
        sp_w, sp_h, sp_t = 0.115, 0.078, 0.018
        zb = az - ap_h / 2
        k = 0
        for fy, rot in ((-(out - ap_t / 2 - 0.006), 0), (out - ap_t / 2 - 0.006, math.pi)):
            for side in (-1, 1):
                o = cusp_spandrel(f'Spandrel_{k}', root, m, sp_w, sp_h, sp_t, seed=seed + 41 + k)
                if side > 0:
                    o.data.transform(Matrix.Scale(-1, 4, (1, 0, 0))); o.data.flip_normals()
                o.data.transform(Matrix.Rotation(rot, 4, 'Z'))
                ex = side * (lx - leg / 2 + 0.004) * (1 if rot == 0 else -1)
                o.data.transform(Matrix.Translation((ex, fy, zb + 0.004)))
                parts.append(o); k += 1
        for fx, rot in ((-(out - ap_t / 2 - 0.006), math.pi / 2), (out - ap_t / 2 - 0.006, -math.pi / 2)):
            for side in (-1, 1):
                o = cusp_spandrel(f'Spandrel_{k}', root, m, sp_w, sp_h, sp_t, seed=seed + 41 + k)
                if side > 0:
                    o.data.transform(Matrix.Scale(-1, 4, (1, 0, 0))); o.data.flip_normals()
                o.data.transform(Matrix.Rotation(rot, 4, 'Z'))
                o.data.transform(Matrix.Translation((fx, side * (lx - leg / 2 + 0.004) * (1 if rot > 0 else -1), zb + 0.010)))
                parts.append(o); k += 1
    st = (0.036, 0.030)
    m_new = teahouse_wood(f'M_QN03b_{tag}_NewWood', stain=(0.62, 0.48, 0.34), fresh=0.6) if new_rail is not None else None
    k = 0
    for zf, zs in stretch_z:
        for (a, b, z, ax) in (((-1, -1), (1, -1), zf, 'X'), ((-1, 1), (1, 1), zf, 'X'), ((-1, -1), (-1, 1), zs, 'Y'), ((1, -1), (1, 1), zs, 'Y')):
            p, q = on_leg(a, z), on_leg(b, z)
            c = (p + q) / 2
            ln = (q - p).length + 0.02
            size = (ln, st[0], st[1]) if ax == 'X' else (st[0], ln, st[1])
            mm = m_new if new_rail == k else m
            parts.append(F.hewn_timber(root, f'Stretcher_{k}', (c.x, c.y, c.z), size, mm, grain_axis=ax, bevel=0.004,
                                       wobble=0.0012 if mm is m else 0.0005, seed=seed + 51 + k, tv=0.3,
                                       wear_fn=lambda co: 0.6 if co.z > 0 else 0.0))
            k += 1
    return root, parts


def build_table_b():
    rings = [(0.18, -0.10, 0.040, 0.0045, 0.9), (-0.25, 0.20, 0.036, 0.004, 0.7), (-0.05, 0.05, 0.045, 0.005, 0.55),
             (0.28, 0.24, 0.034, 0.004, 0.8)]
    knife = [(-0.30, -0.22, -0.20, -0.25, 0.0015)]
    root, parts = square_table('Table_B', T=0.068, widths=(0.31, 0.29, 0.30), rings=rings, knife=knife, leg=0.068,
                               inset=0.050, splay=0.022, ap_h=0.055, spandrels=False, stretch_z=((0.30, 0.36),),
                               round_r=0.022, stain=(0.56, 0.44, 0.32), seed=100)
    meta = {'name_zh': '茶屋方桌 B（厚桌面、腿微外八、中段橫棖）', 'size': 'top 0.90 x 0.90 m, 0.78 m high',
            'note': '三塊寬桌面板、厚 6.8 公分、四邊磨得很圓；四腿各往外張 2.2 公分；素面窄牙板、沒有角牙；橫棖在腿中段，前後 0.30 m、左右 0.36 m 錯開。四圈茶漬、一道刀痕。'}
    return root, parts, [], meta


def build_table_c():
    rings = [(-0.12, -0.18, 0.040, 0.0045, 0.75), (0.22, 0.05, 0.038, 0.004, 0.6)]
    crack = ((0.02, -0.40, 0.035, 0.18, 0.0024), [(0.024, -0.26, 0.03), (0.032, 0.05, -0.06)])
    root, parts = square_table('Table_C', T=0.052, widths=(0.17, 0.19, 0.18, 0.18, 0.18), rings=rings, crack=crack,
                               leg=0.060, inset=0.035, ap_h=0.080, spandrels=True, stretch_z=((0.115, 0.115 + 0.032),),
                               round_r=0.010, stain=(0.50, 0.40, 0.30), seed=200, new_rail=2)
    meta = {'name_zh': '茶屋方桌 C（桌面裂縫上兩個蝴蝶榫、換過一根橫棖）', 'size': 'top 0.90 x 0.90 m, 0.78 m high',
            'note': '五塊窄桌面板，中間一塊裂了一道（材質裡的深縫），兩個蝴蝶榫跨縫拉住、比桌面高 1.5 mm；左邊低橫棖是後來換的淺色新木；寬牙板加角牙，顏色最深最舊。'}
    return root, parts, [], meta


def bench(tag, Ls=1.20, Ws=0.25, Ts=0.072, H=0.45, leg_in=0.43, splay=(0.06, 0.044), sec=(0.060, 0.050),
          rails=((0.205, 0.150),), round_r=0.016, stain=(0.58, 0.45, 0.32), seed=0, dip=0.0, knife=(), short=None,
          leg_bevel=0.005, new_leg=None, end_rails=True):
    root = F.make_empty(f'QN03b_{tag}_Root')
    m = teahouse_wood(f'M_QN03b_{tag}_Wood', stain=stain, cuts=list(knife))
    parts = [slab('Seat', root, m, (Ls, Ws, Ts), (0, 0, H - Ts / 2), grain='X', round_r=round_r, seed=seed + 61, sag=0.003,
                  dip=dip, wear_fn=lambda co: 0.85 if co.z > 0 else 0.0)]
    zu = H - Ts
    m_new = teahouse_wood(f'M_QN03b_{tag}_NewWood', stain=(0.62, 0.48, 0.34), fresh=0.6) if new_leg else None
    tops, bots = {}, {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            top = Vector((sx * leg_in, sy * (Ws / 2 - 0.057), zu + 0.03))
            bot = Vector((sx * (leg_in + splay[0]), sy * (Ws / 2 - 0.057 + splay[1]), 0.0))
            tops[(sx, sy)], bots[(sx, sy)] = top, bot
            cz = 0.0125 if (sx, sy) == short else 0.0
            mm = m_new if (sx, sy) == new_leg else m
            if leg_bevel > 0.005:   # shaved round legs
                o = round_leg_between(f'Leg_{sx}{sy}', root, mm, top, bot, sec[0] / 2, sec[0] / 2 * 0.86,
                                      seed=seed + 70 + sx * 3 + sy, cut_z=cz, tv=0.35 + 0.1 * (sx + 1))
            else:
                o = leg_between(f'Leg_{sx}{sy}', root, mm, top, bot, sec, seed=seed + 70 + sx * 3 + sy, cut_z=cz,
                                tv=0.35 + 0.1 * (sx + 1))
            parts.append(o)

    def on_leg(k, z):
        a, b = tops[k], bots[k]
        return b + (a - b) * ((z - b.z) / (a.z - b.z))
    for r_i, (zl, ze) in enumerate(rails):
        for sy in (-1, 1):
            p, q = on_leg((-1, sy), zl), on_leg((1, sy), zl)
            c = (p + q) / 2
            parts.append(F.hewn_timber(root, f'LongRail_{r_i}{sy}', (c.x, c.y, c.z), ((q - p).length + 0.03, 0.026, 0.030), m,
                                       grain_axis='X', bevel=0.004, wobble=0.0012, seed=seed + 80 + sy + 5 * r_i))
        if end_rails:
            for sx in (-1, 1):
                p, q = on_leg((sx, -1), ze), on_leg((sx, 1), ze)
                c = (p + q) / 2
                parts.append(F.hewn_timber(root, f'EndRail_{r_i}{sx}', (c.x, c.y, c.z), (0.026, (q - p).length + 0.03, 0.028), m,
                                           grain_axis='Y', bevel=0.004, wobble=0.0012, seed=seed + 85 + sx + 5 * r_i))
    return root, parts, m, tops, bots


def build_bench_b():
    root, parts, m, tops, bots = bench('Bench_B', Ws=0.21, Ts=0.085, leg_in=0.47, splay=(0.0, 0.0), sec=(0.058, 0.050),
                                       rails=((0.12, 0.138), (0.27, 0.288)), round_r=0.012, stain=(0.52, 0.41, 0.30), seed=300,
                                       knife=[(-0.35, -0.03, -0.28, 0.01, 0.0012)])
    meta = {'name_zh': '茶屋長凳 B（直腳、上下兩層橫棖）', 'size': '1.20 x 0.21 m seat, 0.45 m high',
            'note': '窄而厚的座板（8.5 公分），四支直腳不外張，前後和兩端各有上下兩層橫棖（0.12、0.27 m）；一道淺刀痕。'}
    return root, parts, [], meta


def build_bench_c():
    root, parts, m, tops, bots = bench('Bench_C', Ls=1.22, Ws=0.24, Ts=0.068, leg_in=0.36, splay=(0.045, 0.035),
                                       sec=(0.052, 0.052), rails=((0.17, 0.13),), round_r=0.020, stain=(0.60, 0.46, 0.33),
                                       seed=400, dip=0.012, leg_bevel=0.016, end_rails=True)
    meta = {'name_zh': '茶屋長凳 C（座面坐凹、兩端出頭長、圓腳）', 'size': '1.22 x 0.24 m seat, 0.45 m high',
            'note': '座板中段被坐得凹下 12 mm、邊角磨得最圓，腳從兩端往內縮（出頭 0.25 m），腳削圓（八角再磨圓），一道長橫棖和兩根端橫棖。'}
    return root, parts, [], meta


def build_bench_d():
    root, parts, m, tops, bots = bench('Bench_D', stain=(0.55, 0.43, 0.31), seed=500, new_leg=(-1, -1))
    mi, mr = iron_mat(), rope_mat()
    # an iron band round the new leg just under the seat, two nail heads on its face
    t, b = tops[(-1, -1)], bots[(-1, -1)]
    z = 0.33
    c = b + (t - b) * ((z - b.z) / (t.z - b.z))
    band = loop_around('IronBand', root, mi, 0.025, 0.030, (0, 0, 0), axis='X', tube=0.0018, round_r=0.004)   # Y half 0.025, Z half 0.030 -> leg X after the turn
    # loop_around wraps about X; turn it to wrap the (near vertical) leg: X -> leg axis
    ax = (t - b).normalized()
    R = Vector((1, 0, 0)).rotation_difference(ax).to_matrix().to_4x4()
    band.data.transform(R)
    band.location = c
    parts.append(band)
    for k, dz in enumerate((-0.026, 0.024)):   # nails above and below the band, on the leg's front face
        p = c + ax * dz + Vector((0, -0.025, 0))
        parts.append(nail_head(f'Nail_{k}', root, mi, p, (0, -1, 0), seed=520 + k))
    # hemp cord lashed three turns round the seat near the +X end (a split mended)
    parts.append(loop_around('Rope', root, mr, 0.125, 0.036, (0.50, 0.0, 0.45 - 0.036), axis='X', tube=0.0055, turns=3,
                             pitch=0.0135, round_r=0.014, seed=530))
    meta = {'name_zh': '茶屋長凳 D（修過的：換新腳、鐵箍和釘、麻繩綁座板）', 'size': '1.20 x 0.25 m seat, 0.45 m high',
            'note': '同 A 的八字腳長凳，左前腳換成淺色新木，靠上用一道鐵箍和兩根釘補牢；座板右端裂了，用麻繩綁三圈。'}
    return root, parts, [], meta


VARIANTS = {'Table_A': build_table_a, 'Table_B': build_table_b, 'Table_C': build_table_c,
            'Bench_A': build_bench_a, 'Bench_B': build_bench_b, 'Bench_C': build_bench_c, 'Bench_D': build_bench_d}


def build(variant):
    return VARIANTS[variant]()


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(VARIANTS)
    for v in args:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        root, parts, det, meta = build(v)
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(c) for o in parts + det for c in o.bound_box]
        mn = [round(min(p[i] for p in pts), 4) for i in range(3)]
        mx = [round(max(p[i] for p in pts), 4) for i in range(3)]
        print('CHECK', v, 'min', mn, 'max', mx, 'tris', sum(len(o.data.polygons) for o in parts + det))
        BLEND_DIR.mkdir(exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / f'QN03b_{v}.blend'))
