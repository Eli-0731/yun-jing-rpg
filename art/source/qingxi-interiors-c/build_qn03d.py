"""QN03d 茶屋燒水的磚灶（1.4 × 0.7 × 0.8 m，灶面一大一小兩個灶口，正面兩個拱形添柴口，旁邊一捆柴）。
對照 art/references/QN03d/stove-three-view-cand-2.png 與 prompt.txt。

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn03d.py      (存 blend/QN03d_Stove.blend)
  build('Stove') 在目前場景建好，回傳 (root, main_objs, detail_objs, meta)。

磚是一塊塊真的磚（凸出灰縫 6 mm 的磚皮，順砌、隔皮錯半磚），貼在灰縫色的灶心外；添柴口和灶口用布林挖穿灶心，
拱圈是一圈楔形立磚。灰泥補塊、灶面和添柴口上方的煙燻、灶膛裡的黑都做在材質裡。炭火是 Glow_ 物件：
匯出時另烘一張 512 圖集、做成獨立的發光材質（Albedo 兼 Emission），不烘進磚的貼圖。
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
import qn_furn as F     # noqa: E402
import qn_scan as S     # noqa: E402
import build_qn03b as qb  # noqa: E402
from build_qn03c import tube  # noqa: E402

BLEND_DIR = HERE / 'blend'
L_, D_, H_ = 1.40, 0.70, 0.80
TOP_T = 0.062                     # wooden top boards
BODY_H = H_ - TOP_T               # brick body height 0.738
SKIN = 0.018                      # brick tile depth; the bricks stand 6 mm proud of the body line
PROUD = 0.006
BRICK = (0.240, 0.053)            # length, height (Chinese blue brick, laid on bed)
JOINT = 0.0085
COURSE = BRICK[1] + JOINT
# stoke holes on the front (x centre, clear width, springing height, sill height)
HOLES = [(-0.33, 0.27, 0.215, 0.085), (0.19, 0.21, 0.180, 0.085)]
# pot holes on the top (x, y, radius)
POTS = [(-0.33, 0.0, 0.150), (0.25, 0.02, 0.110)]


# ---------------------------------------------------------------- materials (linear colour values)
def brick_mat(name='M_QN03d_Brick'):
    """Scanned blue-grey brick (Bricks058: each brick samples one brick of the scan through ScanUV, see build_bricks)
    with scanned lime plaster (Plaster007) left in patches, damp at the foot and soot above the stoke holes."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    tc = N.new('ShaderNodeTexCoord').outputs['Object']
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc, sep.inputs['Vector'])
    tv = N.new('ShaderNodeAttribute'); tv.attribute_name = 'tv'
    n1 = F._nz(N, L, 14.0, detail=8, rough=0.65)
    bk = S.pbr(N, L, 'Bricks058', S.uv_vec(N, L, 'ScanUV'))
    # the scan is a dark charcoal brick; lift it to the three-view's weathered blue-grey and vary it brick by brick
    c = S.huesat(N, L, bk['Color'], hue=0.54, sat=1.25, val=2.3)
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, tv.outputs['Fac'], [(0.0, (0.72, 0.74, 0.78)), (0.5, (0.92, 0.94, 0.97)), (1.0, (1.0, 0.98, 0.94))]), 'MULTIPLY')
    c = F._mix(N, L, 0.25, c, F._ramp(N, L, n1, [(0.3, (0.80, 0.80, 0.82)), (0.7, (1.0, 1.0, 1.0))]), 'MULTIPLY')
    # lime plaster patches left on the face (big soft-edged islands, as on the three-view)
    pat = F._nz(N, L, 3.2, detail=6, rough=0.62)
    plaster = F._mask(N, L, pat, 0.585, 0.61)
    pl = S.pbr(N, L, 'Plaster007', S.box_vec(N, L, 0.9), box=True)
    pc = F._mix(N, L, 1.0, S.huesat(N, L, pl['Color'], sat=0.9, val=0.92), (0.96, 0.88, 0.72), 'MULTIPLY')
    c = F._mix(N, L, plaster, c, pc)
    # damp and moss at the foot
    foot = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, F._mth(N, L, 'ADD', sep.outputs['Z'], F._mth(N, L, 'MULTIPLY', n1, 0.06)), 0.04, 0.12))
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', foot, 0.55), c, (0.045, 0.055, 0.030))
    c = soot_layers(N, L, sep, n1, c)
    L.new(c, B.inputs['Base Color'])
    rough = F._mix(N, L, plaster, bk['Roughness'], pl['Roughness'])
    L.new(F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, rough), 0.25), 0.72), B.inputs['Roughness'])
    # height: the brick scan, the plaster a skin standing above it (scalar maths, so nothing clamps at 1)
    hb = S.to_fac(N, L, bk['Displacement'])
    hp = F._mth(N, L, 'ADD', 0.75, F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, pl['Displacement']), 0.5))
    hgt = F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', hb, F._mth(N, L, 'SUBTRACT', 1.0, plaster)), F._mth(N, L, 'MULTIPLY', hp, plaster))
    L.new(F._bump(N, L, hgt, strength=0.6, dist=0.003), B.inputs['Normal'])
    return m


def soot_layers(N, L, sep, n1, c):
    """Soot plumes up the front above each stoke hole, a soot band round the top front edge."""
    x, y, z = sep.outputs['X'], sep.outputs['Y'], sep.outputs['Z']
    front = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, y, -D_ / 2 + 0.04, -D_ / 2 + 0.10))
    total = None
    for (xc, w, zs, sill) in HOLES:
        dx = F._mth(N, L, 'ABSOLUTE', F._mth(N, L, 'SUBTRACT', x, xc))
        spread = F._mth(N, L, 'ADD', w * 0.45, F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'MAXIMUM', F._mth(N, L, 'SUBTRACT', z, zs), 0.0), 0.55))
        plume = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, F._mth(N, L, 'SUBTRACT', dx, spread), -0.04, 0.06))
        plume = F._mth(N, L, 'MULTIPLY', plume, F._mask(N, L, z, sill + 0.05, zs + 0.02))
        total = plume if total is None else F._mth(N, L, 'MAXIMUM', total, plume)
    top = F._mask(N, L, z, BODY_H - 0.16, BODY_H - 0.01)
    total = F._mth(N, L, 'MAXIMUM', total, F._mth(N, L, 'MULTIPLY', top, 0.7))
    total = F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'MULTIPLY', total, front), F._mask(N, L, n1, 0.15, 0.45))
    return F._mix(N, L, F._mth(N, L, 'MULTIPLY', total, 0.97), c, (0.012, 0.011, 0.010))


def core_mat(name='M_QN03d_Mortar'):
    """Lime mortar for the joints; inside the fireboxes and the pot holes it is burnt black."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    tc = N.new('ShaderNodeTexCoord').outputs['Object']
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc, sep.inputs['Vector'])
    n1 = F._nz(N, L, 40.0, detail=6, rough=0.65)
    c = F._ramp(N, L, n1, [(0.3, (0.24, 0.20, 0.135)), (0.7, (0.34, 0.29, 0.20))])   # warm sandy lime mortar
    x, y, z = sep.outputs['X'], sep.outputs['Y'], sep.outputs['Z']
    inside = None
    for (xc, w, zs, sill) in HOLES:
        a = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, F._mth(N, L, 'ABSOLUTE', F._mth(N, L, 'SUBTRACT', x, xc)), w / 2 - 0.005, w / 2 + 0.012))
        b = F._mask(N, L, y, -D_ / 2 + SKIN - PROUD - 0.002, -D_ / 2 + SKIN + 0.01)
        k = F._mth(N, L, 'MULTIPLY', a, b)
        inside = k if inside is None else F._mth(N, L, 'MAXIMUM', inside, k)
    for (px, py, r) in POTS:
        d = F._mth(N, L, 'SQRT', F._mth(N, L, 'ADD', F._mth(N, L, 'POWER', F._mth(N, L, 'SUBTRACT', x, px), 2.0),
                                         F._mth(N, L, 'POWER', F._mth(N, L, 'SUBTRACT', y, py), 2.0)))
        k = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, d, r - 0.004, r + 0.02))
        inside = F._mth(N, L, 'MAXIMUM', inside, k)
    c = soot_layers(N, L, sep, n1, c)
    c = F._mix(N, L, inside, c, F._ramp(N, L, n1, [(0.3, (0.010, 0.009, 0.008)), (0.7, (0.030, 0.024, 0.020))]))
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.95
    L.new(F._bump(N, L, n1, strength=0.3, dist=0.002), B.inputs['Normal'])
    return m


def bark_mat(name='M_QN03d_Bark'):
    """Scanned bark (Bark012) along GrainUV, furrows running down the billet; the olive scan pulled to dry grey-brown."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    bk = S.pbr(N, L, 'Bark012', S.uv_vec(N, L, 'GrainUV', scale=(2.3, 2.3), swap=True))
    n1 = F._nz(N, L, 18.0, detail=5, rough=0.6)
    c = S.huesat(N, L, bk['Color'], hue=0.47, sat=0.75, val=0.55)
    c = F._mix(N, L, 1.0, c, (0.88, 0.70, 0.52), 'MULTIPLY')
    c = F._mix(N, L, 0.30, c, F._ramp(N, L, n1, [(0.3, (0.70, 0.70, 0.70)), (0.7, (1.0, 1.0, 1.0))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    L.new(F._mth(N, L, 'ADD', 0.70, F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, bk['Roughness']), 0.28)), B.inputs['Roughness'])
    L.new(F._bump(N, L, S.to_fac(N, L, bk['Displacement']), strength=0.9, dist=0.004), B.inputs['Normal'])
    return m


def log_end_mat(name='M_QN03d_LogEnd'):
    """Scanned sawn log end (TreeEnd002) mapped per cap through GrainUV (see build_firewood), a little greyed with age."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    te = S.pbr(N, L, 'TreeEnd002', S.uv_vec(N, L, 'GrainUV'))
    c = S.huesat(N, L, te['Color'], sat=0.78, val=0.48)
    c = F._mix(N, L, 1.0, c, (0.92, 0.88, 0.82), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    L.new(F._mth(N, L, 'ADD', 0.62, F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, te['Roughness']), 0.3)), B.inputs['Roughness'])
    L.new(F._bump(N, L, S.to_fac(N, L, te['Displacement']), strength=0.5, dist=0.0015), B.inputs['Normal'])
    return m


def ember_mat(name='M_QN03d_EmberProc'):
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    n1 = F._nz(N, L, 60.0, detail=6, rough=0.65)
    vor = N.new('ShaderNodeTexVoronoi'); vor.feature = 'DISTANCE_TO_EDGE'; vor.inputs['Scale'].default_value = 140.0
    L.new(N.new('ShaderNodeTexCoord').outputs['Object'], vor.inputs['Vector'])
    crack = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, vor.outputs['Distance'], 0.006, 0.035))   # glowing seams between coal plates
    heat = F._mth(N, L, 'MAXIMUM', F._mth(N, L, 'MULTIPLY', crack, 0.85), F._mth(N, L, 'MULTIPLY', F._mask(N, L, n1, 0.66, 0.82), 0.45))
    c = F._ramp(N, L, heat, [(0.0, (0.010, 0.009, 0.008)), (0.30, (0.040, 0.010, 0.003)), (0.65, (0.60, 0.09, 0.006)), (1.0, (0.95, 0.30, 0.03))])
    L.new(c, B.inputs['Base Color'])
    L.new(c, B.inputs['Emission Color'])
    B.inputs['Emission Strength'].default_value = 2.5
    B.inputs['Roughness'].default_value = 0.9
    return m


# ---------------------------------------------------------------- geometry
def build_bricks(root, mat):
    """Brick skin on all four faces, running bond, skipping the stoke holes and their arch rings."""
    rng = random.Random(7)
    bm = bmesh.new()
    tvs = []
    n_c = int(BODY_H / COURSE)
    ch = BODY_H / n_c                                 # stretch the courses to land exactly on the body height
    bh = ch - JOINT

    def excluded(z0, z1):
        """x intervals on the front a course must leave open: the jambs and opening below the springing, the arch ring
        (a circle of radius r_out) above it. Bricks are cut to these, as a bricklayer would, not dropped."""
        out = []
        for (xc, w, zs, sill) in HOLES:
            r_out = w / 2 + 0.11 + JOINT
            if z0 < zs and z1 > sill - 0.004:
                out.append((xc - r_out, xc + r_out))
            if z1 > zs and z0 < zs + r_out:
                zz = max(z0, zs)
                hw = math.sqrt(max(r_out ** 2 - (zz - zs) ** 2, 0.0))
                if hw > 0:
                    out.append((xc - hw, xc + hw))
        return out

    def clip(x0, x1, ex):
        pieces = [(x0, x1)]
        for a, b in ex:
            nxt = []
            for p0, p1 in pieces:
                if b <= p0 or a >= p1:
                    nxt.append((p0, p1)); continue
                if a > p0:
                    nxt.append((p0, a - JOINT / 2))
                if b < p1:
                    nxt.append((b + JOINT / 2, p1))
            pieces = nxt
        return [(p0, p1) for p0, p1 in pieces if p1 - p0 > 0.03]

    def add(cx, cy, cz, lx, axis, k):
        verts_before = len(bm.verts)
        r = bmesh.ops.create_cube(bm, size=1.0)
        vs = r['verts']
        sx, sy = (lx, SKIN) if axis == 'Y' else (SKIN, lx)
        jx, jz = rng.uniform(-0.0012, 0.0012), rng.uniform(-0.0012, 0.0012)
        out = rng.uniform(-0.0015, 0.0015)
        tilt = rng.uniform(-0.01, 0.01)
        for v in vs:
            p = Vector((v.co.x * sx, v.co.y * sy, v.co.z * bh))
            p = Matrix.Rotation(tilt, 3, 'Y' if axis == 'Y' else 'X') @ p
            v.co = p + Vector((cx + jx + (out if axis == 'X' else 0), cy + (out if axis == 'Y' else 0), cz + jz))
        bmesh.ops.bevel(bm, geom=list({e for v in vs for e in v.link_edges}), offset=0.0035, segments=1, affect='EDGES',
                        clamp_overlap=True)
        tone = min(1.0, max(0.0, rng.gauss(0.5, 0.2)))
        tvs.extend([tone] * (len(bm.verts) - verts_before))

    for k in range(n_c):
        cz = ch * k + JOINT / 2 + bh / 2
        z0, z1 = cz - bh / 2, cz + bh / 2
        off = 0.0 if k % 2 == 0 else (BRICK[0] + JOINT) / 2
        for side in (-1, 1):   # long faces (front -Y, back +Y)
            cy = side * (D_ / 2 + PROUD - SKIN / 2)
            x = -L_ / 2 - off
            while x < L_ / 2:
                x0, x1 = max(x, -L_ / 2), min(x + BRICK[0], L_ / 2)
                for p0, p1 in clip(x0, x1, excluded(z0, z1) if side < 0 else []):
                    add((p0 + p1) / 2, cy, cz, p1 - p0, 'Y', k)
                x += BRICK[0] + JOINT
        for side in (-1, 1):   # ends, between the long-face skins
            cx = side * (L_ / 2 + PROUD - SKIN / 2)
            ylim = D_ / 2 + PROUD - SKIN - 0.002
            y = -ylim - (0.0 if k % 2 == 1 else (BRICK[0] + JOINT) / 2)
            while y < ylim:
                y0, y1 = max(y, -ylim), min(y + BRICK[0], ylim)
                if y1 - y0 > 0.03:
                    add(cx, (y0 + y1) / 2, cz, y1 - y0, 'X', k)
                y += BRICK[0] + JOINT
    # voussoirs: a ring of wedge bricks standing on edge round each arch
    for (xc, w, zs, sill) in HOLES:
        r_in, r_out = w / 2 + 0.006, w / 2 + 0.11
        n = 9 if w > 0.25 else 7
        cy = -(D_ / 2 + PROUD - SKIN / 2)
        for i in range(n):
            a0 = math.pi * i / n + 0.012
            a1 = math.pi * (i + 1) / n - 0.012
            ring = []
            vb = len(bm.verts)
            for (r_, a_) in ((r_in, a0), (r_out, a0), (r_out, a1), (r_in, a1)):
                for yy in (cy - SKIN / 2, cy + SKIN / 2):
                    ring.append(bm.verts.new((xc + r_ * math.cos(a_), yy, zs + r_ * math.sin(a_))))
            f, b = ring[0::2], ring[1::2]
            bm.faces.new(f); bm.faces.new(list(reversed(b)))
            for j in range(4):
                j2 = (j + 1) % 4
                bm.faces.new((f[j2], f[j], b[j], b[j2]))
            tvs.extend([min(1.0, max(0.0, rng.gauss(0.45, 0.2)))] * (len(bm.verts) - vb))
        for sx in (-1, 1):   # jamb bricks down each side of the opening, on end
            x = xc + sx * (w / 2 + 0.006 + 0.055)
            z = sill
            while z < zs - 0.01:
                z1 = min(z + 0.115, zs - 0.004)
                vb = len(bm.verts)
                r = bmesh.ops.create_cube(bm, size=1.0)
                for v in r['verts']:
                    v.co = Vector((x + v.co.x * 0.104, cy + v.co.y * SKIN, (z + z1) / 2 + v.co.z * (z1 - z - JOINT)))
                tvs.extend([min(1.0, max(0.0, rng.gauss(0.5, 0.2)))] * (len(bm.verts) - vb))
                z = z1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('Bricks')
    bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    scan_uv_per_brick(me)
    F.set_point_attr(me, 'tv', tvs[:len(me.vertices)] + [0.5] * max(0, len(me.vertices) - len(tvs)))
    o = bpy.data.objects.new('Bricks', me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = root
    return o


def scan_uv_per_brick(me, brick_len=BRICK[0], seed=11):
    """ScanUV: every brick (a loose part of the mesh) gets one brick of the Bricks058 scan, chosen at random, so the
    scan's mortar never shows on a modelled brick. On each face the longer of the brick's two in-plane extents runs along
    the scan brick; a cut brick takes its share of the scan brick's length from a random start."""
    cells = S.brick_cells('Bricks058')
    rng = random.Random(seed)
    nv = len(me.vertices)
    parent = list(range(nv))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for e in me.edges:
        a, b = find(e.vertices[0]), find(e.vertices[1])
        if a != b:
            parent[a] = b
    comp = [find(i) for i in range(nv)]
    co = [v.co.copy() for v in me.vertices]
    box = {}
    for i, r in enumerate(comp):
        lo, hi = box.get(r, (Vector(co[i]), Vector(co[i])))
        box[r] = (Vector((min(lo[k], co[i][k]) for k in range(3))), Vector((max(hi[k], co[i][k]) for k in range(3))))
    pick = {}
    for r, (lo, hi) in box.items():
        ext = hi - lo
        length = max(ext.x, ext.y, ext.z)
        u0, v0, u1, v1 = rng.choice(cells)
        f = min(1.0, length / brick_len)
        cw = (u1 - u0) * f
        start = u0 + rng.uniform(0.0, (u1 - u0) - cw)
        flip = rng.random() < 0.5
        pick[r] = (start, cw, v0, v1 - v0, flip)
    uv = me.uv_layers.new(name='ScanUV')
    for poly in me.polygons:
        r = comp[poly.vertices[0]]
        lo, hi = box[r]
        ext = hi - lo
        dom = max(range(3), key=lambda k: abs(poly.normal[k]))
        a, b = [k for k in range(3) if k != dom]
        s_ax, t_ax = (a, b) if ext[a] >= ext[b] else (b, a)
        start, cw, v0, ch, flip = pick[r]
        for li in poly.loop_indices:
            p = co[me.loops[li].vertex_index]
            sn = (p[s_ax] - lo[s_ax]) / max(ext[s_ax], 1e-6)
            tn = (p[t_ax] - lo[t_ax]) / max(ext[t_ax], 1e-6)
            if flip:
                sn = 1.0 - sn
            uv.data[li].uv = (start + sn * cw, v0 + tn * ch)


def boolean_cut(obj, cutters):
    for c in cutters:
        md = obj.modifiers.new('cut', 'BOOLEAN')
        md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = c
    bpy.context.view_layer.objects.active = obj
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), depsgraph=dg)
    obj.modifiers.clear()
    old = obj.data
    obj.data = me
    bpy.data.meshes.remove(old)
    for c in cutters:
        bpy.data.objects.remove(c, do_unlink=True)


def arch_cutter(xc, w, zs, sill, depth):
    """An arch-topped prism (the stoke hole) running from the front into the body."""
    bm = bmesh.new()
    prof = [(xc - w / 2, sill), (xc + w / 2, sill)]   # sill, then the arch from the right springing over to the left
    prof += [(xc + w / 2 * math.cos(math.pi * i / 16), zs + w / 2 * math.sin(math.pi * i / 16)) for i in range(17)]
    y0, y1 = -D_ / 2 - 0.05, -D_ / 2 + depth
    f = [bm.verts.new((x, y0, z)) for x, z in prof]
    b = [bm.verts.new((x, y1, z)) for x, z in prof]
    bm.faces.new(f); bm.faces.new(list(reversed(b)))
    n = len(prof)
    for j in range(n):
        j2 = (j + 1) % n
        bm.faces.new((f[j], f[j2], b[j2], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('cutter'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('cutter', me); bpy.context.scene.collection.objects.link(o)
    return o


def cyl_cutter(x, y, r, z0, z1):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r, depth=z1 - z0, location=(x, y, (z0 + z1) / 2))
    return bpy.context.active_object


def build_firewood(root, m_split, m_bark, m_rope, base=(-0.88, -0.10)):
    """A bundle of split firewood lying along Y, three-three-two, tied with two straw-rope loops."""
    rng = random.Random(31)
    m_end = log_end_mat()
    END = S.log_end_disk('TreeEnd002')
    parts = []
    Lg = 0.44
    slots = [(-0.11, 0.06), (0.0, 0.06), (0.11, 0.06), (-0.055, 0.155), (0.063, 0.158), (0.172, 0.152), (0.0, 0.25), (0.11, 0.25)]
    for k, (sx, sz) in enumerate(slots):
        r = rng.uniform(0.050, 0.060)
        if rng.random() < 0.4:    # a whole round billet, bark all round
            prof = [(r * math.cos(2 * math.pi * i / 12), r * math.sin(2 * math.pi * i / 12)) for i in range(12)]
            whole = True
        else:                     # a half round, split face up or to the side
            a0 = rng.uniform(0, 2 * math.pi)
            prof = [(0.0, 0.0)] + [(r * math.cos(a0 + math.pi * i / 8), r * math.sin(a0 + math.pi * i / 8)) for i in range(9)]
            whole = False
        bm = bmesh.new()
        ns = 6
        rings = []
        for s in range(ns + 1):
            yy = -Lg / 2 + Lg * s / ns
            bend = 0.006 * math.sin(math.pi * s / ns + k)
            ring = [bm.verts.new((sx + px * (1 + 0.05 * noise.noise(Vector((px * 30, yy * 9, k))))+ bend, yy, sz + py)) for px, py in prof]
            rings.append(ring)
        n = len(prof)
        for a, b in zip(rings, rings[1:]):
            for j in range(n):
                j2 = (j + 1) % n
                f = bm.faces.new((a[j], a[j2], b[j2], b[j]))
                f.material_index = 1 if (whole or 1 <= j < n - 1) else 0   # the curved arc is bark, the split faces are wood
        for ring, rev in ((rings[0], True), (rings[-1], False)):
            c = bm.verts.new(sum((v.co for v in ring), Vector()) / n)
            for j in range(n):
                j2 = (j + 1) % n
                f = bm.faces.new((c, ring[j2], ring[j]) if rev else (c, ring[j], ring[j2]))
                f.material_index = 2
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        o = F.finalize_bmesh(bm, f'Log_{k}', root, m_split, grain_axis='Y', tv_val=0.6, smooth=False, seed=40 + k,
                             loc=(base[0], base[1], 0.0))
        o.data.materials.append(m_bark)
        o.data.materials.append(m_end)
        # the two sawn ends sample the log-end scan: the profile origin (pith) on the scan's centre, the bark on its rim
        uv = o.data.uv_layers['GrainUV']
        rr = random.Random(500 + k)   # its own generator: the bundle's geometry draws from rng and must not change
        rot, flip = rr.uniform(0, 2 * math.pi), rr.choice((-1, 1))
        for poly in o.data.polygons:
            if poly.material_index != 2:
                continue
            for li in poly.loop_indices:
                p = o.data.vertices[o.data.loops[li].vertex_index].co
                bend = 0.006 * math.sin(k + (0.0 if p.y < 0 else math.pi))
                dx, dz = (p.x - sx - bend) / r, (p.z - sz) / r
                ca, sa = math.cos(rot), math.sin(rot)
                uv.data[li].uv = (END[0] + flip * (dx * ca - dz * sa) * END[2] * 0.97, END[1] + (dx * sa + dz * ca) * END[2] * 0.97)
        parts.append(o)
    # the logs rest on the floor and on each other; drop each to touch what is under it
    bpy.context.view_layer.update()
    placed = []   # (x0, x1, top z) of logs already settled
    for o in parts:   # bottom row onto the floor, each upper log down onto the logs under it (8 mm into them)
        P = [o.matrix_world @ v.co for v in o.data.vertices]
        x0, x1, zmin = min(p.x for p in P), max(p.x for p in P), min(p.z for p in P)
        under = [t for (a, b, t) in placed if a < x1 - 0.01 and b > x0 + 0.01 and t < zmin + 0.06]
        target = max(under) - 0.008 if under else 0.0
        o.location.z += target - zmin
        placed.append((x0, x1, max(p.z for p in P) + target - zmin))
    bpy.context.view_layer.update()
    P = [o.matrix_world @ v.co for o in parts for v in o.data.vertices]
    x0, x1, z1 = min(p.x for p in P), max(p.x for p in P), max(p.z for p in P)
    # Pull the two hemp ties over the actual outline of the split logs.
    from mathutils.geometry import convex_hull_2d
    tb = .0045
    for yy in (-.13,.13):
        cross = [Vector((p.x,p.z)) for p in P if abs(p.y-base[1]-yy)<.048]
        hull = [cross[i] for i in convex_hull_2d(cross)]
        profile = []
        for i,corner in enumerate(hull):
            # Ease each turn and keep the loop clear of the ground plane.
            for pt in (corner.lerp(hull[i-1],.14),corner.lerp(hull[(i+1)%len(hull)],.14)):
                if not profile or math.hypot(pt.x-profile[-1][0],pt.y-profile[-1][1])>.005:
                    profile.append((pt.x,max(tb+.0004,pt.y)))
        parts.append(qb.loop_around(f'Tie_{yy:+.2f}',root,m_rope,0,0,(0,base[1]+yy,0),
                                    axis='Y',tube=tb,turns=2,pitch=.011,profile=profile))
    return parts


def build_stove():
    root = F.make_empty('QN03d_Stove_Root')
    m_brick, m_core = brick_mat(), core_mat()
    m_top = qb.teahouse_wood('M_QN03d_TopWood', stain=(0.28, 0.21, 0.16),   # smoked dark
                             rings=[(px, py, r + 0.035, 0.05, 1.0) for px, py, r in POTS])
    parts = []
    # mortar core
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    cw, cd = L_ - 2 * (SKIN - PROUD) + 0.008, D_ - 2 * (SKIN - PROUD) + 0.008   # 4 mm into the back of every brick: the skin is bonded, not floating
    for v in bm.verts:
        v.co = Vector((v.co.x * cw, v.co.y * cd, (v.co.z + 0.5) * (BODY_H + 0.004)))
    me = bpy.data.meshes.new('Core'); bm.to_mesh(me); bm.free()
    core = bpy.data.objects.new('Core', me); bpy.context.scene.collection.objects.link(core)
    core.data.materials.append(m_core)
    cutters = [arch_cutter(xc, w, zs, sill, 0.42) for (xc, w, zs, sill) in HOLES]
    cutters += [cyl_cutter(px, py, r - 0.012, BODY_H - 0.26, BODY_H + 0.1) for (px, py, r) in POTS]
    boolean_cut(core, cutters)
    core.parent = root
    parts.append(core)
    parts.append(build_bricks(root, m_brick))
    # wooden top: three boards running X, 2 cm overhang, pot holes cut through
    widths = (0.245, 0.250, 0.245)
    y = -(D_ + 0.04) / 2
    for i, w in enumerate(widths):
        w = w * (D_ + 0.04 - 0.003) / sum(widths)
        o = qb.slab(f'TopBoard_{i}', root, m_top, (L_ + 0.04, w, TOP_T), (0, y + w / 2, BODY_H + TOP_T / 2), grain='X',
                    round_r=0.008, step=0.025, seed=700 + i)
        boolean_cut(o, [cyl_cutter(px, py, r, BODY_H - 0.05, H_ + 0.05) for (px, py, r) in POTS])
        parts.append(o)
        y += w + 0.0015
    # cast-iron rims round the pot holes
    m_iron = qb.iron_mat('M_QN03d_Iron')
    for k, (px, py, r) in enumerate(POTS):
        ring = [Vector((px + (r + 0.004) * math.cos(a), py + (r + 0.004) * math.sin(a), H_ + 0.003)) for a in
                (2 * math.pi * i / 64 for i in range(65))]
        parts.append(tube(f'Rim_{k}', ring, [0.0085] * 65, m_iron, root, sides=10))
    # Three iron bars on the smaller opening support the 20 cm kettle.
    px,py,r = POTS[1]
    for k,off in enumerate((-.056,0.,.056)):
        span = math.sqrt((r+.010)**2-off**2)
        parts.append(tube(f'PotRest_{k}',[(px-span,py+off,H_+.015),(px+span,py+off,H_+.015)],
                          [.006,.006],m_iron,root,sides=10))
    # embers and ash in each firebox (Glow_ = the separate emissive material)
    m_ember = ember_mat()
    rng = random.Random(5)
    for k, (xc, w, zs, sill) in enumerate(HOLES):
        bm = bmesh.new()
        placed = []
        for i in range(60):
            if len(placed) >= (24 if w > 0.25 else 16):
                break
            r = rng.uniform(0.012, 0.024)
            c = Vector((xc + rng.uniform(-w / 2 + 0.03, w / 2 - 0.03), -D_ / 2 + rng.uniform(0.05, 0.30), sill + r * 0.45))
            if any((c - q).xy.length < (r + rq) * 1.45 for q, rq in placed):   # lumps lie side by side, never through each other
                continue
            placed.append((c, r))
            res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
            for v in res['verts']:
                # squashed lumps sunk a little into the ash floor (their bottoms sit 0.2 r below the sill)
                v.co = c + Vector((v.co.x * rng.uniform(0.9, 1.4), v.co.y * rng.uniform(0.9, 1.3), v.co.z * 0.65))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(f'Glow_Embers_{k}'); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(f'Glow_Embers_{k}', me); bpy.context.scene.collection.objects.link(o)
        o.data.materials.append(m_ember); o.parent = root
        parts.append(o)
    m_split = qb.teahouse_wood('M_QN03d_SplitWood', stain=(0.62, 0.48, 0.34), fresh=0.27)
    parts += build_firewood(root, m_split, bark_mat(), qb.rope_mat('M_QN03d_Rope'))
    meta = {'origin_axis': 'origin at the bottom centre of the brick stove; the firewood bundle lies off to -X', 'name_zh': '茶屋燒水的磚灶', 'size': '1.40 x 0.70 x 0.80 m (stove), firewood bundle 0.44 m long beside it',
            'note': '青灰磚一塊塊砌（順砌、錯半磚），灶面三塊厚木板、一大一小兩個灶口有鐵口圈，小灶口加三根承壺鐵條；正面兩個拱形添柴口，拱圈是楔形立磚，灶膛裡灰燼和炭火；'
                    '灰泥補塊、添柴口上方和灶面前緣的煙燻、牆腳潮痕做在材質裡。炭火是獨立的發光材質（Embers）。左邊一捆劈柴，草繩綁兩道。',
            'glow_tag': 'Embers', 'glow_strength': 4.0}
    return root, parts, [], meta


# 12-22: the Stove (from build_stove here) are built and exported by build_qn_r1222.py
ITEMS = {'Stove': build_stove}


def build(item):
    return ITEMS[item]()


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    root, parts, det, meta = build_stove()
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in parts for c in o.bound_box]
    print('CHECK Stove min', [round(min(p[i] for p in pts), 3) for i in range(3)], 'max', [round(max(p[i] for p in pts), 3) for i in range(3)],
          'tris', sum(len(o.data.polygons) for o in parts))
    BLEND_DIR.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / 'QN03d_Stove.blend'))
