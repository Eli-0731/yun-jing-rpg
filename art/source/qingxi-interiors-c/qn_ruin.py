"""Shared pieces for the QN06 / QN07 empty house (H13 巷6, outside 7 x 6 m): curved roof tiles and shards, a dirt
mound with tiles sunk in it, dry leaves, weed blades, cobweb threads, splintered timber ends.

Everything here builds into the current scene and returns objects with their transforms still on them (the item
export bakes them in). Units metres, Z up, front -Y. The room coordinates are the shell's: floor centre, z = 0 on the
floor surface; the wall centre lines are x = +-3.325 and y = +-2.825, the inside faces x = +-3.15 and y = +-2.65.
"""
from pathlib import Path
import math
import random
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, noise

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / 'docs/standards/material-kit'))
import qn_furn as F   # noqa: E402
import ct_mats as ct  # noqa: E402

# the room (inside faces) and the roof hole in the back-right corner, in room coordinates
IN_X, IN_Y = 3.15, 2.65
HOLE_C, HOLE_R = (3.05, 2.95), (1.70, 1.80)


def in_hole(x, y):
    """The roof hole in plan: a ragged blob on the back-right corner, open to the eave and the gable."""
    d = ((x - HOLE_C[0]) / HOLE_R[0]) ** 2 + ((y - HOLE_C[1]) / HOLE_R[1]) ** 2
    return d < 1.0 + 0.22 * noise.noise(Vector((x * 2.6, y * 2.6, 0.37))) + 0.08 * noise.noise(Vector((x * 9, y * 9, 1.3)))


# ------------------------------------------------------------------ materials
def web_mat(name='M_QN06_Cobweb'):
    """Old cobweb: grey-white silk furred with dust."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    n = F._nz(N, L, 60.0, detail=3, rough=0.5)
    L.new(F._ramp(N, L, n, [(0.3, (0.36, 0.35, 0.33)), (0.7, (0.60, 0.59, 0.56))]), B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.9
    return m


# ------------------------------------------------------------------ geometry
def mesh_from(bm, name, parent, mat, tv=0.5, smooth=True, seed=0, grain='X'):
    return F.finalize_bmesh(bm, name, parent, mat, grain_axis=grain, tv_val=tv, smooth=smooth, seed=seed)


def tile_piece(bm, L_=0.22, R=0.075, arc=2.0, t=0.011, jag=0.0, cut=0.0, rng=None, nu=3, nv=6):
    """One curved roof tile (a shell of a cone frustum, wider at one end) or a shard of one, into bm, in its own
    frame: along X, the hollow opening up (+Z, a 'pan' as it lies on the roof) centred on the origin.
    jag cuts the far end ragged, cut takes a bite out of one side (a shard). Returns the new verts."""
    rng = rng or random.Random(1)
    new = []
    lens = []
    for j in range(nv + 1):
        f = 1.0 - jag * (0.25 + 0.75 * rng.random()) if jag else 1.0
        if cut and j < nv * cut:
            f = min(f, 0.35 + 0.4 * rng.random())
        lens.append(L_ * f)
    rings = {}
    for layer, dr in ((0, 0.0), (1, t)):
        for j in range(nv + 1):
            th = -arc / 2 + arc * j / nv
            for i in range(nu + 1):
                u = lens[j] * i / nu - L_ / 2
                rr = (R + dr) * (1.0 + 0.10 * (u / L_))     # tapers toward the head
                v = bm.verts.new((u, rr * math.sin(th), R - rr * math.cos(th)))
                rings[(layer, j, i)] = v
                new.append(v)
    for j in range(nv):
        for i in range(nu):
            a, b, c, d = (rings[(0, j, i)], rings[(0, j + 1, i)], rings[(0, j + 1, i + 1)], rings[(0, j, i + 1)])
            bm.faces.new((a, b, c, d))
            a, b, c, d = (rings[(1, j, i)], rings[(1, j + 1, i)], rings[(1, j + 1, i + 1)], rings[(1, j, i + 1)])
            bm.faces.new((d, c, b, a))
    for j in range(nv):   # the two ends
        for i in (0, nu):
            bm.faces.new((rings[(0, j, i)], rings[(0, j + 1, i)], rings[(1, j + 1, i)], rings[(1, j, i)]))
    for i in range(nu):   # the two long edges
        for j in (0, nv):
            bm.faces.new((rings[(0, j, i)], rings[(0, j, i + 1)], rings[(1, j, i + 1)], rings[(1, j, i)]))
    return new


def place(verts, bm, M):
    bmesh.ops.transform(bm, matrix=M, verts=verts)


def tiles_object(name, parent, mat, specs, seed=0):
    """specs: [(matrix, kwargs for tile_piece)], all in one object; one tv per tile (its shade)."""
    rng = random.Random(seed)
    bm = bmesh.new()
    tv_of = {}
    for k, (M, kw) in enumerate(specs):
        vs = tile_piece(bm, rng=random.Random(seed * 131 + k), **kw)
        place(vs, bm, M)
        shade = rng.random()
        for v in vs:
            tv_of[v] = shade
    bm.verts.index_update()
    tvs = [tv_of.get(v, 0.5) for v in bm.verts]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    F.assign_grain_uv(me, 'X', seed=seed)
    F.set_point_attr(me, 'tv', tvs)
    F.set_point_attr(me, 'wear', [0.0] * len(me.vertices))
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    return o


def mound(name, parent, mat, cx, cy, rx, ry, h, seed=0, rings=12, seg=40, rough=0.025):
    """A low heap of dirt as a closed mesh (flat underside at z = 0.002), returns (object, height function)."""
    def hgt(x, y):
        d = math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
        if d >= 1.0:
            return 0.0
        base = h * (1 - d * d) ** 1.6
        return base + rough * (1 - d) * noise.noise(Vector((x * 7.0, y * 7.0, seed * 0.71)))
    bm = bmesh.new()
    top = [bm.verts.new((cx, cy, hgt(cx, cy) + 0.002))]
    grid = []
    for r in range(1, rings + 1):
        s = r / rings
        row = []
        for k in range(seg):
            a = math.tau * k / seg
            wob = 1.0 + 0.16 * noise.noise(Vector((math.cos(a) * 1.7, math.sin(a) * 1.7, seed * 0.3)))
            x, y = cx + rx * s * wob * math.cos(a), cy + ry * s * wob * math.sin(a)
            z = max(hgt(x, y), 0.0) if r < rings else 0.0
            row.append(bm.verts.new((x, y, z + 0.002)))
        grid.append(row)
    for k in range(seg):
        bm.faces.new((top[0], grid[0][k], grid[0][(k + 1) % seg]))
        for r in range(rings - 1):
            bm.faces.new((grid[r][k], grid[r + 1][k], grid[r + 1][(k + 1) % seg], grid[r][(k + 1) % seg]))
    bm.faces.new(list(reversed(grid[-1])))   # the flat underside
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return mesh_from(bm, name, parent, mat, seed=seed), hgt


def frame_on(x, y, z, nrm, yaw, tilt=(0.0, 0.0)):
    """A matrix that sets a piece down at (x, y, z) leaning with the surface normal, turned yaw about it."""
    up = Vector(nrm).normalized()
    q = Vector((0, 0, 1)).rotation_difference(up)
    R = q.to_matrix().to_4x4() @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(tilt[0], 4, 'X') @ Matrix.Rotation(tilt[1], 4, 'Y')
    return Matrix.Translation((x, y, z)) @ R


def heap_normal(hgt, x, y, e=0.02):
    return Vector((hgt(x - e, y) - hgt(x + e, y), hgt(x, y - e) - hgt(x, y + e), 2 * e))


def leaves(buf, rng, pts, size=(0.05, 0.09), lift=0.004, pitch=0.0):
    """Dry leaves lying on the floor (or a heap): pts = [(x, y, z, normal)], each curled and folded a little."""
    for (x, y, z, nrm) in pts:
        up = Vector(nrm).normalized()
        a = rng.uniform(0, math.tau)
        along = Vector((math.cos(a), math.sin(a), 0))
        along = (along - up * along.dot(up)).normalized()
        if pitch:   # tip lifted out of the dust at an angle: never lying in one plane with the dust or a neighbour
            along = (along + up * math.tan(rng.uniform(0.5, 1.0) * pitch)).normalized()
        side = along.cross(up)
        Ln = rng.uniform(*size)
        g = rng.uniform(0.75, 1.3)
        tint = (1.0 * g, 0.92 * g, 0.80 * g) if rng.random() < 0.7 else (0.75 * g, 0.62 * g, 0.48 * g)
        tip = (tint[0] * 0.85, tint[1] * 0.75, tint[2] * 0.7)
        org = Vector((x, y, z)) + up * lift - along * Ln * 0.5
        buf.leaf(org, along, side, up, Ln, Ln * rng.uniform(0.28, 0.42), ct.OVAL, fold=rng.uniform(0.15, 0.45),
                 curl=rng.uniform(-0.2, 0.35), droop=-rng.uniform(0.0, 0.12), tint=tint, tip=tip, nu=3, nv=2,
                 twist=rng.uniform(-0.4, 0.4))


def thread(bm, pts, r=0.0011, sides=3, roll=None, ref=None, cap=True):
    """A thin closed tube through pts (a web thread); triangular section, capped. Each tube is rolled about its own axis
    by its own angle (from its first point unless given), so neighbouring tubes never line their facets up in one plane."""
    rings = []
    if ref is not None:   # threads lying in one sheet: take the section frame from the sheet's normal (no facet ever faces it)
        ref = Vector(ref).normalized()
        roll = roll or 0.0
    if roll is None:
        p0, p1 = pts[0], pts[-1]
        roll = (abs(math.sin(p0.x * 1291.7 + p0.y * 713.3 + p0.z * 377.1 + p1.x * 517.9 + p1.y * 911.3 + p1.z * 229.7
                             + len(pts) * 0.7)) * math.tau)
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a0 = d.cross(ref) if ref is not None else d.orthogonal()
        a0 = a0.normalized() if a0.length > 1e-6 else d.orthogonal().normalized()
        b0 = d.cross(a0)
        a = a0 * math.cos(roll) + b0 * math.sin(roll)
        b = d.cross(a)
        rings.append([bm.verts.new(p + (a * math.cos(math.tau * k / sides) + b * math.sin(math.tau * k / sides)) * r)
                      for k in range(sides)])
    for i in range(len(rings) - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
    if cap:   # silk is left open: its end caps would lie flat against the thread it is tied to
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])


def sag_line(p0, p1, sag, n=8, droop=Vector((0, 0, -1))):
    return [p0.lerp(p1, i / n) + droop * sag * 4 * (i / n) * (1 - i / n) for i in range(n + 1)]


def splinters(parent, mat, end, axis, across, up, n=3, length=(0.05, 0.14), size=(0.014, 0.010), seed=0, name='Splinter'):
    """Jagged fibres sticking out of a broken timber end: thin wedges along `axis` from the end face."""
    rng = random.Random(seed)
    out = []
    for k in range(n):
        Ln = rng.uniform(*length)
        off = across * rng.uniform(-0.45, 0.45) * size[0] * 2.4 + up * rng.uniform(-0.4, 0.4) * size[1] * 3.0
        bm = bmesh.new()
        w, t = size[0] * rng.uniform(0.6, 1.2), size[1] * rng.uniform(0.6, 1.2)
        base = [(-w / 2, -t / 2), (w / 2, -t / 2), (w / 2, t / 2), (-w / 2, t / 2)]
        b0 = [bm.verts.new(Vector((0, 0, 0)) + Vector((1, 0, 0)) * 0 + Vector((0, x, z))) for x, z in base]
        tip = bm.verts.new((Ln, rng.uniform(-w, w) * 0.3, rng.uniform(-t, t) * 0.3))
        bm.faces.new(b0[::-1])
        for i in range(4):
            bm.faces.new((b0[i], b0[(i + 1) % 4], tip))
        R = Matrix((axis, across, up)).transposed().to_4x4()
        tilt = (Matrix.Rotation(rng.uniform(-0.18, 0.18), 4, 'Z') @ Matrix.Rotation(rng.uniform(-0.15, 0.15), 4, 'Y')
                @ Matrix.Rotation(rng.uniform(0, math.tau), 4, 'X'))   # each fibre rolled its own way: no two share a face plane
        bmesh.ops.transform(bm, matrix=Matrix.Translation(end + off - axis * rng.uniform(0.008, 0.026)) @ R @ tilt, verts=bm.verts)
        out.append(mesh_from(bm, f'{name}_{k}', parent, mat, seed=seed + k, smooth=False))
    return out


def weld(o, dist=1e-6):
    """Merge coincident verts (a blade's tip row collapses to a point), drop what that leaves degenerate."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-7, edges=bm.edges[:])
    bm.to_mesh(o.data); bm.free()
    return o


def film(name, parent, mat, x0, x1, y0, y1, keep, top=0.005, base=0.002, cell=0.20, seed=0):
    """A thin layer of settled dust on the floor (closed, base above the floor so it never fights it), over the grid cells
    keep(x, y) says; returns (object, top-height function). Its edge is ragged where the keep mask ends."""
    nx, ny = int(round((x1 - x0) / cell)), int(round((y1 - y0) / cell))
    xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
    ys = [y0 + (y1 - y0) * j / ny for j in range(ny + 1)]

    def zt(x, y):
        return top + 0.0015 * noise.noise(Vector((x * 3.0, y * 3.0, seed * 0.3)))
    on = [[keep((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2) for i in range(nx)] for j in range(ny)]
    bm = bmesh.new()
    V = {}

    def v(layer, i, j):
        k = (layer, i, j)
        if k not in V:
            jx = 0.35 * cell * noise.noise(Vector((xs[i] * 5, ys[j] * 5, 1.7 + seed))) if 0 < i < nx else 0.0
            jy = 0.35 * cell * noise.noise(Vector((xs[i] * 5, ys[j] * 5, 4.1 + seed))) if 0 < j < ny else 0.0
            x, y = xs[i] + jx, ys[j] + jy
            V[k] = bm.verts.new((x, y, zt(x, y) if layer else base))
        return V[k]
    for j in range(ny):
        for i in range(nx):
            if not on[j][i]:
                continue
            bm.faces.new((v(1, i, j), v(1, i + 1, j), v(1, i + 1, j + 1), v(1, i, j + 1)))
            bm.faces.new((v(0, i, j + 1), v(0, i + 1, j + 1), v(0, i + 1, j), v(0, i, j)))
            for (di, dj, a, b) in ((-1, 0, (i, j + 1), (i, j)), (1, 0, (i + 1, j), (i + 1, j + 1)),
                                   (0, -1, (i, j), (i + 1, j)), (0, 1, (i + 1, j + 1), (i, j + 1))):
                ii, jj = i + di, j + dj
                if 0 <= ii < nx and 0 <= jj < ny and on[jj][ii]:
                    continue
                bm.faces.new((v(0, *a), v(0, *b), v(1, *b), v(1, *a)))
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    return mesh_from(bm, name, parent, mat, seed=seed), zt


# ------------------------------------------------------------------ scanned materials (batch three, ambientCG CC0, outside the repo)
import qn_scan as S   # noqa: E402

LEAF_BOX = (0.048, 0.137, 0.460, 0.896)   # Leaf001: the left leaf in the image (u0, v0, u1, v1), its stem at the bottom


def _leaf_vec(N, L, uv='UVMap'):
    """A leaf card's UV (u along the leaf base -> tip, v across) onto the left leaf of Leaf001."""
    n = N.new('ShaderNodeUVMap'); n.uv_map = uv
    sp = N.new('ShaderNodeSeparateXYZ'); L.new(n.outputs['UV'], sp.inputs['Vector'])
    u0, v0, u1, v1 = LEAF_BOX
    x = F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', sp.outputs['Y'], u1 - u0), u0)
    y = F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', sp.outputs['X'], v1 - v0), v0)
    cb = N.new('ShaderNodeCombineXYZ'); L.new(x, cb.inputs['X']); L.new(y, cb.inputs['Y'])
    return cb.outputs['Vector']


def scan_leaf_mat(name, hue=0.5, sat=1.0, val=1.0, tint=(1, 1, 1), rough_add=0.0):
    """Leaf001 photographed leaf on each leaf card (veins, edge, colour), re-coloured (dry: toward brown), times the
    per-leaf 'Tint' attribute. Double-sided."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    t = S.pbr(N, L, 'Leaf001', _leaf_vec(N, L))
    c = S.huesat(N, L, t['Color'], hue=hue, sat=sat, val=val)
    c = F._mix(N, L, 1.0, c, tint, 'MULTIPLY')
    vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Tint'
    c = F._mix(N, L, 1.0, c, vc.outputs[0], 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    L.new(F._mth(N, L, 'ADD', S.to_fac(N, L, t['Roughness']), rough_add), B.inputs['Roughness'])
    L.new(F._bump(N, L, S.to_fac(N, L, t['Displacement']), strength=0.5, dist=0.0015), B.inputs['Normal'])
    m.use_backface_culling = False
    return m


def dry_leaf_mat(name='M_QN06_DryLeaf'):
    return scan_leaf_mat(name, hue=0.36, sat=0.55, val=0.62, tint=(1.05, 0.80, 0.55), rough_add=0.15)


def weed_mat(name='M_QN06_Weed'):
    return scan_leaf_mat(name, hue=0.5, sat=0.85, val=0.70)


def earth_mat(name='M_QN06_DustEarth', wet=0.0):
    """Ground103 dry dusty earth (box-projected, 0.9 m a tile), a few crumbs of white lime plaster on it."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    t = S.pbr(N, L, 'Ground103', S.box_vec(N, L, 0.9), box=True, blend=0.3)
    c = S.huesat(N, L, t['Color'], hue=0.5, sat=0.85, val=0.85)
    lime = F._mask(N, L, F._nz(N, L, 14.0, detail=3, rough=0.5), 0.66, 0.70)
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', lime, 0.35), c, (0.34, 0.32, 0.28))
    L.new(c, B.inputs['Base Color'])
    L.new(F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, t['Roughness']), 0.3), 0.68 - 0.3 * wet), B.inputs['Roughness'])
    L.new(F._bump(N, L, S.to_fac(N, L, t['Displacement']), strength=0.6, dist=0.006), B.inputs['Normal'])
    return m


def tile_scan_mat(name='M_QN06_TileScan'):
    """RoofingTiles001 old grey fired tile, box-projected large (2.4 m a tile, so a piece shows weathered ceramic, not
    the scan's tile rows), each piece a shade lighter or darker by its 'tv' attribute."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    t = S.pbr(N, L, 'RoofingTiles001', S.box_vec(N, L, 2.4), box=True, blend=0.3)
    c = S.huesat(N, L, t['Color'], hue=0.5, sat=0.55, val=0.62)
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, at.outputs['Fac'], [(0.0, (0.70, 0.70, 0.72)), (0.6, (1.0, 1.0, 1.0)), (1.0, (1.25, 1.12, 1.0))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    L.new(F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, t['Roughness']), 0.25), 0.62), B.inputs['Roughness'])
    L.new(F._bump(N, L, S.to_fac(N, L, t['Displacement']), strength=0.4, dist=0.003), B.inputs['Normal'])
    return m


def wicker_mat(name, asset='Wicker005', scale=(4.0, 4.0), hue=0.5, sat=0.85, val=0.9, binding=None, swap=False):
    """A woven straw / bamboo-strip scan along the piece's GrainUV; binding = colour of the hemp edge band where the
    'wear' attribute is 1 (the straw mat)."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    t = S.pbr(N, L, asset, S.uv_vec(N, L, 'GrainUV', scale=scale, swap=swap),
              keys=('Color', 'Roughness', 'Displacement', 'AmbientOcclusion'))
    c = S.huesat(N, L, t['Color'], hue=hue, sat=sat, val=val)
    # these scans keep the weave in the height and AO maps (the colour map is nearly flat): darken the gaps between
    # strands from both so the weave reads at room distance, not only in the bump
    h = S.to_fac(N, L, t['Displacement'])
    shade = F._mix(N, L, h, (0.42, 0.38, 0.33), (1.0, 1.0, 1.0))
    c = F._mix(N, L, 1.0, c, shade, 'MULTIPLY')
    c = F._mix(N, L, 1.0, c, t['AmbientOcclusion'], 'MULTIPLY')
    r = F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, t['Roughness']), 0.3), 0.6)
    if binding is not None:
        at = N.new('ShaderNodeAttribute'); at.attribute_name = 'wear'
        c = F._mix(N, L, at.outputs['Fac'], c, binding)
    L.new(c, B.inputs['Base Color'])
    L.new(r, B.inputs['Roughness'])
    L.new(F._bump(N, L, h, strength=0.8, dist=0.002), B.inputs['Normal'])
    return m


def scan_wood(o, mat, seed=0):
    """Give a kit timber (no GrainUV) a GrainUV along its longest local axis, so a Wood060 material reads along it."""
    import numpy as _np
    co = _np.array([v.co[:] for v in o.data.vertices])
    ext = co.max(0) - co.min(0) if len(co) else _np.ones(3)
    axis = 'XYZ'[int(_np.argmax(ext))]
    F.assign_grain_uv(o.data, grain_axis=axis, seed=seed)
    o.data.materials.clear()
    o.data.materials.append(mat)
    if 'tv' not in o.data.attributes:
        F.set_point_attr(o.data, 'tv', [0.5] * len(o.data.vertices))
        F.set_point_attr(o.data, 'wear', [0.0] * len(o.data.vertices))
    return o
