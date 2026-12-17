"""茶屋第四輪補的擺設（QN03e–QN03n），照 art/references/QN03e … QN03n 的三視圖與 prompt.txt。

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn03e.py -- <item> [<item> ...]   (each saved to blend/<ID>_<item>_preview.blend)
  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn_items_export.py -- build_qn03e <item> [...]

ITEM_SPEC gives every item its own ID (prefix), atlas size, collision and reference; build(<item>) builds it in the
current scene (origin bottom centre z = 0, front -Y, a wall piece's back on +Y) and returns (root, parts, details, meta).

  QN03e TeaShelf        櫃檯後靠牆的茶葉架（2.4 x 0.4 x 2.0 m，三格五層、直拼背板）
  QN03f Jar_A Jar_B Jar_Cloth Tin_A Tin_B Tube Basket BowlStack SaucerStack   架上的茶葉罐、碗疊
  QN03g PegRail Sieve   牆上的木釘排（蓑衣、斗笠、茶簍、麻繩、布袋）和大竹匾
  QN03h PriceBoard      木價目牌（九塊空白木牌、紅頭、紅流蘇）
  QN03i HangLamp        方紙燈籠（油紙、竹木框、錫油盞）
  QN03j BlindRoll       捲起的竹簾
  QN03k Vat Bucket      灶邊的大水缸（木蓋、葫蘆瓢）和木水桶
  QN03l Counter         青磚砌的櫃檯（木檯面、裡側兩層格和一個抽屜）
  QN03m Kettle_Copper Kettle_Iron Kettle_Tin   灶上的燒水大壺
  QN03n Gongfu          老闆自己用的一組功夫茶具（舊木茶盤）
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
import qn_furn as F          # noqa: E402
import qn_ceramic as C       # noqa: E402
import qn_scan as S          # noqa: E402
import build_qn03b as qb     # noqa: E402
import build_qn03c as qc     # noqa: E402
import build_qn03d as qd     # noqa: E402

BLEND_DIR = HERE / 'blend'
MM = 0.001


def _ref(id_, f):
    return f'art/references/{id_}/prompt.txt ({f})'


ITEM_SPEC = {
    'TeaShelf': ('QN03e', 2048, True, _ref('QN03e', 'teashelf-three-view-cand-2.png')),
    'Counter': ('QN03l', 2048, True, _ref('QN03l', 'counter-three-view-cand-2.png')),
    'Vat': ('QN03k', 1024, True, _ref('QN03k', 'watervat-three-view-cand-2.png')),
    'Bucket': ('QN03k', 1024, False, _ref('QN03k', 'watervat-three-view-cand-2.png')),
    'Kettle_Copper': ('QN03m', 1024, False, _ref('QN03m', 'kettles-three-view-cand-2.png')),
    'Kettle_Iron': ('QN03m', 1024, False, _ref('QN03m', 'kettles-three-view-cand-2.png')),
    'Kettle_Tin': ('QN03m', 1024, False, _ref('QN03m', 'kettles-three-view-cand-2.png')),
    'PriceBoard': ('QN03h', 1024, False, _ref('QN03h', 'priceboard-three-view-cand-1.png')),
    'HangLamp': ('QN03i', 1024, False, _ref('QN03i', 'hanglamp-three-view-cand-2.png')),
    'BlindRoll': ('QN03j', 1024, False, _ref('QN03j', 'blindroll-three-view-cand-2.png')),
    'Jar_A': ('QN03f', 1024, False, _ref('QN03f', 'canisters-three-view-cand-1.png')),
    'Jar_B': ('QN03f', 1024, False, _ref('QN03f', 'canisters-three-view-cand-1.png')),
    'Jar_Cloth': ('QN03f', 1024, False, _ref('QN03f', 'canisters-three-view-cand-1.png')),
    'Tin_A': ('QN03f', 1024, False, _ref('QN03f', 'canisters-three-view-cand-1.png')),
    'Tin_B': ('QN03f', 1024, False, _ref('QN03f', 'canisters-three-view-cand-1.png')),
    'Tube': ('QN03f', 1024, False, _ref('QN03f', 'canisters-three-view-cand-1.png')),
    'Basket': ('QN03f', 1024, False, _ref('QN03f', 'canisters-three-view-cand-1.png')),
    'BowlStack': ('QN03f', 1024, False, _ref('QN03f', 'canisters-three-view-cand-1.png')),
    'SaucerStack': ('QN03f', 1024, False, _ref('QN03f', 'canisters-three-view-cand-1.png')),
    'Gongfu': ('QN03n', 1024, False, _ref('QN03n', 'gongfu-three-view-cand-3.png')),
    'PegRail': ('QN03g', 2048, False, _ref('QN03g', 'wallhang-three-view-cand-1.png')),
    'Sieve': ('QN03g', 1024, False, _ref('QN03g', 'wallhang-three-view-cand-1.png')),
}


# ---------------------------------------------------------------- shared helpers
def soot_from(m, z0, z1, strength=0.9, col=(0.018, 0.015, 0.012), axis='Z', invert=False):
    """Darken a material toward soot above z0 (full by z1), broken up by noise: smoke rises from the stove and settles on
    the tops of things. invert=True darkens below instead (a kettle's bottom in the fire)."""
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    lk = next(l for l in L if l.to_socket == B.inputs['Base Color'])
    base = lk.from_socket
    tc = N.new('ShaderNodeTexCoord').outputs['Object']
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc, sep.inputs['Vector'])
    blot = F._nz(N, L, 7.0, detail=6, rough=0.66)
    z = F._mth(N, L, 'ADD', sep.outputs[axis], F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', blot, 0.5), (z1 - z0) * 0.9))
    k = F._mask(N, L, z, z0, z1)
    if invert:
        k = F._mth(N, L, 'SUBTRACT', 1.0, k)
    out = F._mix(N, L, F._mth(N, L, 'MULTIPLY', k, strength), base, col)
    L.remove(lk)
    L.new(out, B.inputs['Base Color'])
    return m


def rope_tube(name, pts, r, mat, parent, sides=7):
    """A cord along pts that reads the Rope001 scan the way loop_around does (u = length / two girths)."""
    o = qc.tube(name, pts, [r] * len(pts), mat, parent, sides=sides)
    uv = o.data.uv_layers['GrainUV'].data
    girth = 2 * math.pi * r
    us = [d.uv.x for d in uv]
    u0 = min(us)
    for d in uv:
        d.uv = ((d.uv.x - u0) * 0.8 / (2 * girth), d.uv.y * 0.8 / girth)
    return o


def ring_tube(name, c, r, tr, mat, parent, axis='Z', n=40, sides=8):
    """A closed hoop of radius r round centre c in the plane normal to axis."""
    c = Vector(c)
    pts = []
    for i in range(n + 1):
        a = 2 * math.pi * i / n
        if axis == 'Z':
            p = Vector((r * math.cos(a), r * math.sin(a), 0))
        elif axis == 'Y':
            p = Vector((r * math.cos(a), 0, r * math.sin(a)))
        else:
            p = Vector((0, r * math.cos(a), r * math.sin(a)))
        pts.append(c + p)
    return qc.tube(name, pts, [tr] * len(pts), mat, parent, sides=sides, cap=False)


def disc_planks(name, parent, mat, R, t, n=4, gap=0.003, z0=0.0, seed=1):
    """A round lid of n planks running along X, each a strip of the circle with its own wobble (a vat or bucket lid)."""
    parts = []
    w = 2 * R / n
    for i in range(n):
        y0, y1 = -R + i * w + gap / 2, -R + (i + 1) * w - gap / 2
        pts = []
        steps = 18
        # outline: the circle arc on the +X side from y0 to y1, then back on the -X side
        def xr(y):
            return math.sqrt(max(R * R - y * y, 0.0))
        ys = [y0 + (y1 - y0) * s / steps for s in range(steps + 1)]
        right = [(xr(y), y) for y in ys]
        left = [(-xr(y), y) for y in reversed(ys)]
        outline = [p for p in right + left]
        bm = bmesh.new()
        sd = seed * 13 + i
        top = [bm.verts.new((x, y, z0 + t + 0.0012 * noise.noise(Vector((x * 9, y * 9, sd))))) for x, y in outline]
        bot = [bm.verts.new((x, y, z0)) for x, y in outline]
        m_ = len(outline)
        bm.faces.new(top)
        bm.faces.new(list(reversed(bot)))
        for j in range(m_):
            j2 = (j + 1) % m_
            bm.faces.new((bot[j], bot[j2], top[j2], top[j]))
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > 0.6], offset=0.0018, segments=1,
                        affect='EDGES', clamp_overlap=True)
        parts.append(F.finalize_bmesh(bm, f'{name}_{i}', parent, mat, grain_axis='X', tv_val=0.3 + 0.15 * i, smooth=False,
                                      seed=sd, wear_fn=lambda co: 0.5 if math.hypot(co.x, co.y) > R - 0.02 else 0.05))
    return parts


def iron_mat(name):
    m = qb.iron_mat(name)
    return m


def gourd_mat(name):
    """A dried bottle gourd: smooth honey-tan skin, darker blotches, a matt waxy sheen (the bamboo scan, smoothed)."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    bb = S.pbr(N, L, 'Bamboo002C', S.box_vec(N, L, 0.9), box=True)
    n1 = F._nz(N, L, 9.0, detail=5, rough=0.6)
    n2 = F._nz(N, L, 55.0, detail=3, rough=0.5)
    c = S.huesat(N, L, bb['Color'], hue=0.47, sat=0.9, val=1.2)
    c = F._mix(N, L, 1.0, c, (1.0, 0.70, 0.36), 'MULTIPLY')
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', F._mask(N, L, n1, 0.55, 0.75), 0.6), c, (0.16, 0.09, 0.04))
    c = F._mix(N, L, 0.2, c, F._ramp(N, L, n2, [(0.3, (0.85, 0.85, 0.85)), (0.7, (1, 1, 1))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    L.new(F._mth(N, L, 'ADD', 0.42, F._mth(N, L, 'MULTIPLY', n2, 0.15)), B.inputs['Roughness'])
    L.new(F._bump(N, L, n2, strength=0.12, dist=0.001), B.inputs['Normal'])
    return m


# ---------------------------------------------------------------- QN03l counter
CL, CD, CH = 1.80, 0.60, 0.95
C_TOP = 0.070
C_BODY = CH - C_TOP
C_WALL = 0.115            # one brick's width, the front and the two ends


def counter_brick_mat(name):
    """The stove's scanned blue-grey brick with no stoke-hole soot; the plaster coat is real geometry (plaster_coat)."""
    qd_soot = qd.soot_layers
    qd.soot_layers = lambda N, L, sep, n1, c: c
    try:
        m = qd.brick_mat(name)
    finally:
        qd.soot_layers = qd_soot
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    lk = next(l for l in L if l.to_socket == B.inputs['Base Color'])
    n1 = F._nz(N, L, 4.0, detail=6, rough=0.62)
    c = F._mix(N, L, 1.0, lk.from_socket, (0.86, 0.80, 0.72), 'MULTIPLY')   # the stove's blue-grey warmed toward the three-view's dirty grey
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', F._mask(N, L, n1, 0.45, 0.75), 0.35), c, (0.16, 0.13, 0.10))
    L.remove(lk)
    L.new(c, B.inputs['Base Color'])
    return m


def plaster_mat(name):
    """Scanned lime plaster (Plaster007), greyed by hands and dust low down, a little soot-yellow up under the top."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    tc = N.new('ShaderNodeTexCoord').outputs['Object']
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc, sep.inputs['Vector'])
    pl = S.pbr(N, L, 'Plaster007', S.box_vec(N, L, 0.7, (0.3, 0.1, 0.0)), box=True)
    n1 = F._nz(N, L, 6.0, detail=6, rough=0.65)
    c = F._mix(N, L, 1.0, S.huesat(N, L, pl['Color'], sat=0.75, val=0.95), (0.80, 0.73, 0.60), 'MULTIPLY')
    low = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, F._mth(N, L, 'ADD', sep.outputs['Z'], F._mth(N, L, 'MULTIPLY', n1, 0.2)), 0.35, 0.80))
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', low, 0.5), c, (0.42, 0.38, 0.32), 'MULTIPLY')
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', F._mask(N, L, n1, 0.55, 0.85), 0.25), c, (0.55, 0.48, 0.36), 'MULTIPLY')
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.008
    c = F._mix(N, L, 0.7, c, F._ramp(N, L, ao.outputs['AO'], [(0.2, (0.35, 0.32, 0.28)), (0.9, (1, 1, 1))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    L.new(F._mth(N, L, 'ADD', 0.80, F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, pl['Roughness']), 0.15)), B.inputs['Roughness'])
    L.new(F._bump(N, L, S.to_fac(N, L, pl['Displacement']), strength=0.6, dist=0.002), B.inputs['Normal'])
    return m


def plaster_coat(name, parent, mat, faces, seed=1, step=0.014, thick=0.012, sink=0.0035):
    """The lime coat over brick faces, as real islands: a grid over each face keeps the cells where the coat has held
    (high up, ragged edge from two noises), the islands' rims are jittered and the coat is given its thickness, the back
    sunk into the brick joints so it bridges them. faces = (origin, along unit, out unit, length, height)."""
    bm = bmesh.new()
    rng = random.Random(seed)
    sd = Vector((seed * 1.7, seed * 2.9, seed * 0.6))
    allplane = {}
    for (o, ua, uo, length, height) in faces:
        o, ua, uo = Vector(o), Vector(ua), Vector(uo)
        up = Vector((0, 0, 1))
        nu, nv = int(length / step), int(height / step)

        def keep(i, j):
            p = o + ua * ((i + 0.5) * length / nu) + up * ((j + 0.5) * height / nv)
            big = 0.5 + 0.5 * noise.noise(p * 2.6 + sd)
            fine = 0.5 + 0.5 * noise.noise(p * 26.0 + sd * 3.0)
            zz = p.z + (big - 0.5) * 0.85 + (fine - 0.5) * 0.06
            return zz > 0.52 and p.z < height - 0.004
        cells = {(i, j) for i in range(nu) for j in range(nv) if keep(i, j)}
        cells = {c for c in cells if sum((c[0] + a, c[1] + b) in cells for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) >= 2}
        vid = {}
        plane = {}

        def v(i, j):
            if (i, j) not in vid:
                p = o + ua * (i * length / nu) + up * (j * height / nv) + uo * (qd.PROUD + thick - sink)
                vid[(i, j)] = bm.verts.new(p)
                plane[vid[(i, j)]] = (ua, up, uo)
            return vid[(i, j)]
        for (i, j) in cells:   # wound so the face normal is ua x up = uo, out of the wall
            bm.faces.new((v(i, j), v(i + 1, j), v(i + 1, j + 1), v(i, j + 1)))
        allplane.update(plane)
    # the free rim: smooth the grid staircase away along the boundary (a few passes), then wander it with a smooth
    # noise so the edge is a scalloped tear, not a saw
    rim_edges = [e for e in bm.edges if e.is_boundary]
    rim = {v_ for e in rim_edges for v_ in e.verts}
    nb = {v_: [e.other_vert(v_) for e in v_.link_edges if e.is_boundary] for v_ in rim}
    for _ in range(4):
        new_co = {}
        for v_ in rim:
            if len(nb[v_]) == 2:
                new_co[v_] = v_.co * 0.4 + (nb[v_][0].co + nb[v_][1].co) * 0.3
        for v_, c_ in new_co.items():
            v_.co = c_
    for v_ in rim:
        ua, up, uo = allplane[v_]
        w = v_.co * 9.0 + sd
        v_.co += (ua * noise.noise(w) + up * noise.noise(w + Vector((5.2, 1.3, 7.7)))) * step * 0.8
    for v_ in bm.verts:   # a lumpy hand-laid coat: two scales of relief, thinner toward the torn rim
        ua, up, uo = allplane[v_]
        edge_k = 0.45 if v_ in rim else 1.0
        v_.co += uo * edge_k * (0.0022 * noise.noise(v_.co * 11.0 + sd) + 0.0010 * noise.noise(v_.co * 45.0 + sd))
    front = list(bm.faces)
    ext = bmesh.ops.extrude_face_region(bm, geom=front, use_keep_orig=True)
    newv = {g for g in ext['geom'] if isinstance(g, bmesh.types.BMVert)}
    back = [g for g in ext['geom'] if isinstance(g, bmesh.types.BMFace) and all(v_ in newv for v_ in g.verts)]
    for v_ in newv:   # the copy goes back into the wall: the coat's back, sunk into the joints
        uo_ = next((allplane[e.other_vert(v_)][2] for e in v_.link_edges if e.other_vert(v_) in allplane), Vector((0, -1, 0)))
        v_.co -= uo_ * thick
    bmesh.ops.reverse_faces(bm, faces=back)
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    return F.finalize_bmesh(bm, name, parent, mat, grain_axis='X', tv_val=0.5, smooth=False, seed=seed)


def brick_skin(bm, tvs, rng, faces):
    """Running-bond bricks on flat faces: each face = (origin, along unit, out unit, length, height); bricks are cut to
    the face, 18 mm deep, standing 6 mm proud of it."""
    bl, bh0 = qd.BRICK
    J = qd.JOINT
    for (o, ua, uo, length, height) in faces:
        o, ua, uo = Vector(o), Vector(ua), Vector(uo)
        up = Vector((0, 0, 1))
        n_c = max(1, round(height / (bh0 + J)))
        ch = height / n_c
        bh = ch - J
        for k in range(n_c):
            cz = ch * k + J / 2 + bh / 2
            off = 0.0 if k % 2 == 0 else (bl + J) / 2
            x = -off
            while x < length:
                x0, x1 = max(x, 0.0) + J / 2, min(x + bl, length) - J / 2
                if x1 - x0 > 0.03:
                    vb = len(bm.verts)
                    r = bmesh.ops.create_cube(bm, size=1.0)
                    jz = rng.uniform(-0.0012, 0.0012)
                    out = rng.uniform(-0.0015, 0.0015) + qd.PROUD - qd.SKIN / 2
                    tilt = rng.uniform(-0.01, 0.01)
                    for v in r['verts']:
                        lx, ly, lz = v.co.x * (x1 - x0), v.co.y * qd.SKIN, v.co.z * bh
                        lz += lx * tilt
                        v.co = o + ua * ((x0 + x1) / 2 + lx) + uo * (out + ly) + up * (cz + jz + lz)
                    if ua.cross(uo).dot(up) < 0:   # a mirrored basis turns the cube inside out: flip it back
                        bmesh.ops.reverse_faces(bm, faces=list({f for v in r['verts'] for f in v.link_faces}))
                    bmesh.ops.bevel(bm, geom=list({e for v in r['verts'] for e in v.link_edges}), offset=0.0035, segments=1,
                                    affect='EDGES', clamp_overlap=True)
                    tvs.extend([min(1.0, max(0.0, rng.gauss(0.5, 0.2)))] * (len(bm.verts) - vb))
                x += bl + J


def build_counter():
    root = F.make_empty('QN03l_Counter_Root')
    m_b = counter_brick_mat('M_QN03l_Brick')
    m_core = qd.core_mat('M_QN03l_Mortar') if False else None
    m_w = qb.teahouse_wood('M_QN03l_Top', stain=(0.50, 0.37, 0.26), burnished=True,
                           rings=[(-0.52, -0.05, 0.045, 0.005, 0.8), (0.31, 0.06, 0.038, 0.004, 0.6), (0.62, -0.10, 0.041, 0.004, 0.5)])
    m_in = qb.teahouse_wood('M_QN03l_Inner', stain=(0.46, 0.35, 0.25))
    parts = []
    rng = random.Random(23)
    # brick skins: the front (-Y) and the two ends; the back (server side, +Y) is open shelving in wood
    bm = bmesh.new(); tvs = []
    hx, hy = CL / 2, CD / 2
    faces = [((-hx, -hy, 0.0), (1, 0, 0), (0, -1, 0), CL, C_BODY),
             ((-hx, hy - 0.002, 0.0), (0, -1, 0), (-1, 0, 0), CD - 0.002 - qd.SKIN + qd.PROUD, C_BODY),
             ((hx, -hy + qd.SKIN - qd.PROUD, 0.0), (0, 1, 0), (1, 0, 0), CD - 0.002 - qd.SKIN + qd.PROUD, C_BODY)]
    brick_skin(bm, tvs, rng, faces)
    # the back edges of the two end walls: a column of headers (brick ends) facing the server
    for x0 in (-hx + 0.006, hx - C_WALL):
        brick_skin(bm, tvs, rng, [((x0, hy - qd.SKIN + qd.PROUD, 0.0), (1, 0, 0), (0, 1, 0), C_WALL - qd.SKIN + qd.PROUD, C_BODY)])
    me = bpy.data.meshes.new('Bricks'); bm.to_mesh(me); bm.free()
    me.materials.append(m_b)
    qd.scan_uv_per_brick(me)
    F.set_point_attr(me, 'tv', tvs[:len(me.vertices)] + [0.5] * max(0, len(me.vertices) - len(tvs)))
    ob = bpy.data.objects.new('Bricks', me); bpy.context.scene.collection.objects.link(ob); ob.parent = root
    parts.append(ob)
    parts.append(plaster_coat('Plaster', root, plaster_mat('M_QN03l_Plaster'), faces, seed=4))
    # the mortar core behind the skins: front wall and the two end walls, one brick thick
    m_mortar = qd.core_mat('M_QN03l_Core')
    # 4 mm behind the bricks' backs (no shared plane); the end cores 3 mm lower than the front one where they cross
    cw = C_WALL - 0.008   # the core's face 4 mm in front of the bricks' backs: they sit in it, no shared plane, none loose
    # heights kept off the brick courses' tops and bottoms (~4 mm in from 0 and C_BODY) and off each other
    zf, ze = (0.0, C_BODY - 0.008), (0.0015, C_BODY - 0.0105)
    for nm, c, s in (('Core_Front', (0, -hy + 0.008 + cw / 2, sum(zf) / 2), (CL - 0.06, cw, zf[1] - zf[0])),
                     ('Core_L', (-hx + 0.008 + cw / 2, 0.0, sum(ze) / 2), (cw, CD - 0.03, ze[1] - ze[0])),
                     ('Core_R', (hx - 0.008 - cw / 2, 0.0, sum(ze) / 2), (cw, CD - 0.03, ze[1] - ze[0]))):
        bmc = bmesh.new(); bmesh.ops.create_cube(bmc, size=1.0)
        for v in bmc.verts:
            v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
        parts.append(F.finalize_bmesh(bmc, nm, root, m_mortar, grain_axis='X', loc=c))
    # the inside, seen from the server's side: a plank lining on the back of the front wall, a floor board, a shelf,
    # and a drawer box at the top right
    xi0, xi1 = -hx + C_WALL, hx - C_WALL
    wi = xi1 - xi0
    yl = -hy + C_WALL + 0.0095   # the lining's back 1.5 mm off the core's back face: touching (QA tolerance 2 mm), no shared plane
    n_pl = 7
    for i in range(n_pl):
        x0 = xi0 + wi * i / n_pl + 0.0015
        x1 = xi0 + wi * (i + 1) / n_pl - 0.0015
        parts.append(F.hewn_timber(root, f'Lining_{i}', ((x0 + x1) / 2, yl, 0.045 + (C_BODY - 0.05) / 2),
                                   (x1 - x0, 0.016, C_BODY - 0.05), m_in, grain_axis='Z', bevel=0.002, wobble=0.0, seed=300 + i))
    sh_d = CD - C_WALL - 0.02
    yc = yl + 0.008 + sh_d / 2 + 0.002
    parts.append(qb.slab('Floor', root, m_in, (wi - 0.006, sh_d - 0.012, 0.028), (0, yc - 0.006, 0.045 + 0.014), grain='X', step=0.05, seed=320,
                         wear_fn=lambda co: 0.3))
    parts.append(qb.slab('Shelf_Mid', root, m_in, (wi - 0.006, sh_d, 0.026), (0, yc, 0.43), grain='X', step=0.05, seed=321,
                         sag=0.006, wear_fn=lambda co: 0.5 if co.y > sh_d / 2 - 0.03 else 0.15))
    zs = 0.66
    parts.append(qb.slab('Shelf_Top', root, m_in, (wi - 0.006, sh_d, 0.024), (0, yc, zs), grain='X', step=0.05, seed=322,
                         sag=0.004, wear_fn=lambda co: 0.5 if co.y > sh_d / 2 - 0.03 else 0.15))
    # posts at the open back corners of the shelving, and a short upright that walls off the drawer bay
    for k, x in enumerate((xi0 + 0.025, xi1 - 0.025)):
        parts.append(F.hewn_timber(root, f'BackPost_{k}', (x, hy - 0.028, 0.0 + (C_BODY) / 2), (0.05, 0.05, C_BODY), m_in,
                                   grain_axis='Z', bevel=0.005, wobble=0.001, seed=330 + k, ground_flat=True,
                                   wear_fn=lambda co: 0.6 if co.z > 0.25 else 0.2))
    xd1 = xi0 + 0.36
    parts.append(F.hewn_timber(root, 'DrawerDivider', (xd1 + 0.012, yc, (zs + 0.006 + C_BODY + 0.003) / 2),
                               (0.022, sh_d - 0.01, C_BODY + 0.003 - zs - 0.006), m_in, grain_axis='Z', bevel=0.003, seed=335))
    # drawer: front panel, sides, bottom, a turned knob
    dx0 = xi0 + 0.054   # the drawer starts clear of the back post
    dw, dh = xd1 - dx0 - 0.006, C_BODY - zs - 0.045
    dz = zs + 0.013 + 0.004 + dh / 2
    yfront = hy - 0.012
    m_dr = qb.teahouse_wood('M_QN03l_Drawer', stain=(0.50, 0.37, 0.26), burnished=True)
    parts.append(F.hewn_timber(root, 'Drawer_Front', ((dx0 + xd1 - 0.006) / 2, yfront - 0.004, dz), (dw, 0.020, dh), m_dr, grain_axis='X',
                               bevel=0.004, wobble=0.0008, seed=340, wear_fn=lambda co: 0.7 if abs(co.x) < 0.05 else 0.25))
    for k, sx in enumerate((-1, 1)):
        parts.append(F.hewn_timber(root, f'Drawer_Side_{k}', ((dx0 + xd1 - 0.006) / 2 + sx * (dw / 2 - 0.012), yfront - 0.158, dz - 0.004),
                                   (0.012, 0.30, dh - 0.02), m_dr, grain_axis='Y', bevel=0.002, seed=341 + k))
    knob = F.make_lathe_bmesh([(0.0, 0.0), (0.012, 0.0), (0.013, 0.006), (0.016, 0.014), (0.017, 0.022), (0.012, 0.030), (0.0, 0.031)],
                              sides=16, wobble_amp=0.0004, seed=7)
    bmesh.ops.rotate(knob, verts=knob.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(-math.pi / 2, 3, 'X'))
    parts.append(F.finalize_bmesh(knob, 'Drawer_Knob', root, m_dr, grain_axis='Y', smooth=True, seed=345,
                                  loc=((dx0 + xd1 - 0.006) / 2, yfront + 0.004, dz), wear_fn=0.9))
    # the top: three thick boards, 25 mm over the front and ends, flush at the back, the front edge polished by hands
    widths = (0.22, 0.24, 0.20)
    ytop = -hy - 0.025
    tot = sum(widths)
    depth = CD + 0.025
    y = ytop
    for k, w in enumerate(widths):
        ww = depth * w / tot
        parts.append(qb.slab(f'Top_{k}', root, m_w, (CL + 0.05, ww - 0.003, C_TOP), (0, y + ww / 2, C_BODY + C_TOP / 2), grain='X',
                             round_r=0.012 if k == 0 else 0.006, step=0.03, seed=360 + k,
                             wear_fn=(lambda co: 1.0 if co.y < -0.06 else 0.35) if k == 0 else (lambda co: 0.35)))
        y += ww
    meta = {'name_zh': '青磚櫃檯', 'size': '1.80 x 0.60 x 0.95 m', 'collision': True,
            'note': '正面和兩端青磚砌、外抹灰泥，上半段灰泥還在、下半段剝落露磚，腳邊潮黑；三塊厚木板檯面，前緣被手磨亮、有幾圈茶漬；'
                    '站人那一側（+Y）是木板襯裡、一層隔板和右上一個抽屜。'}
    return root, parts, [], meta


# ---------------------------------------------------------------- QN03e tea shelf
def build_teashelf():
    W, D, H = 2.40, 0.40, 2.00
    post = 0.080
    root = F.make_empty('QN03e_TeaShelf_Root')
    m = qb.teahouse_wood('M_QN03e_Wood', stain=(0.72, 0.56, 0.40))
    soot_from(m, 1.55, 2.05, strength=0.75)
    parts = []
    px, py = W / 2 - post / 2, D / 2 - post / 2
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        parts.append(F.hewn_timber(root, f'Post_{i}', (sx * px, sy * py, H / 2 - 0.01), (post, post, H - 0.02), m, grain_axis='Z',
                                   bevel=0.006, wobble=0.0016, seed=10 + i, tv=0.35 + 0.1 * i, ground_flat=True,
                                   wear_fn=lambda co: 0.5 if co.y < -0.1 and 0.6 < co.z < 1.6 else 0.15))
    levels = (0.12, 0.52, 0.92, 1.32, 1.70)
    plank_t = 0.034
    rail = (0.036, 0.050)
    dv_t = 0.030
    xdiv = (-W / 6 + 0.0, W / 6)
    rng = random.Random(5)
    for k, z in enumerate(levels):
        zr = z - plank_t / 2 - rail[1] / 2
        for sx in (-1, 1):   # side rails through both posts; their tenons stand 25 mm proud at the front and the back
            parts.append(F.hewn_timber(root, f'Rail_{k}{sx}', (sx * px, 0.0, zr), (rail[0], D + 0.05, rail[1]), m, grain_axis='Y',
                                       bevel=0.004, wobble=0.0012, seed=30 + 2 * k + (sx > 0)))
        # a long front rail under each shelf (the shelf boards rest on it and on the back boards' ledger)
        parts.append(F.hewn_timber(root, f'FrontRail_{k}', (0.0, -py, zr), (W - 2 * post - 0.004, 0.030, rail[1] - 0.006), m,
                                   grain_axis='X', bevel=0.004, wobble=0.001, seed=60 + k))
        zp = zr + rail[1] / 2 + plank_t / 2 + 0.001
        bays = [(-W / 2 + post - 0.004, xdiv[0] - dv_t / 2), (xdiv[0] + dv_t / 2, xdiv[1] - dv_t / 2), (xdiv[1] + dv_t / 2, W / 2 - post + 0.004)]
        for b, (x0, x1) in enumerate(bays):
            sag = (0.006 if k else 0.002) + 0.006 * rng.random()
            parts.append(qb.slab(f'Shelf_{k}_{b}', root, m, (x1 - x0 - 0.004, D - 0.05, plank_t), ((x0 + x1) / 2, -0.008, zp), grain='X',
                                 round_r=0.006, step=0.04, seed=80 + 3 * k + b, sag=sag,
                                 wear_fn=lambda co: 0.75 if co.z > 0 and co.y < -0.15 else 0.12))
    # the top board, overhanging 20 mm all round
    parts.append(qb.slab('Top', root, m, (W + 0.04, D + 0.03, 0.040), (0.0, 0.0, H - 0.02 + 0.020), grain='X', round_r=0.008,
                         step=0.05, seed=120, wear_fn=lambda co: 0.2))
    # two vertical dividers from the bottom shelf up to the top
    for k, x in enumerate(xdiv):
        z0, z1 = levels[0] + plank_t / 2, H - 0.022
        parts.append(F.hewn_timber(root, f'Divider_{k}', (x, -0.008, (z0 + z1) / 2), (dv_t, D - 0.05, z1 - z0), m, grain_axis='Z',
                                   bevel=0.004, wobble=0.001, seed=130 + k,
                                   wear_fn=lambda co: 0.6 if co.y < -0.15 else 0.1))
    # vertical back planks on the back, between the back posts
    yb = D / 2 - 0.013
    n_b = 11
    x0b, x1b = -W / 2 + post - 0.01, W / 2 - post + 0.01
    for i in range(n_b):
        xa = x0b + (x1b - x0b) * i / n_b - 0.004
        xb = x0b + (x1b - x0b) * (i + 1) / n_b + 0.004   # neighbours overlap 8 mm, staggered 5 mm in depth: no slits
        hb = H - 0.074 - 0.008 * (i % 2)   # odd planks 4 mm shorter at each end: no shared top / bottom planes
        parts.append(F.hewn_timber(root, f'Back_{i}', ((xa + xb) / 2, yb + 0.005 * (i % 2), 0.05 + 0.004 * (i % 2) + hb / 2), (xb - xa, 0.016, hb),
                                   m, grain_axis='Z', bevel=0.002, wobble=0.0012, seed=140 + i, tv=0.2 + 0.06 * (i % 5)))
    # a short wooden peg and a bent iron nail on the left front post (three-view side view)
    m_i = iron_mat('M_QN03e_Iron')
    peg = F.make_lathe_bmesh([(0.0, 0.0), (0.011, 0.0), (0.012, 0.030), (0.010, 0.060), (0.013, 0.068), (0.0, 0.072)], sides=12,
                             wobble_amp=0.0004, seed=3)
    bmesh.ops.rotate(peg, verts=peg.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(-math.pi / 2, 3, 'Y'))
    parts.append(F.finalize_bmesh(peg, 'Peg', root, m, grain_axis='X', smooth=True, seed=150, loc=(-W / 2 + 0.002, -py, 1.25), wear_fn=0.8))
    nail = qc.tube('Nail', [(-W / 2 + 0.004, -py + 0.01, 1.55), (-W / 2 - 0.028, -py + 0.01, 1.555), (-W / 2 - 0.034, -py + 0.01, 1.575)],
                   [0.003, 0.0028, 0.0026], m_i, root, sides=8)
    parts.append(nail)
    meta = {'name_zh': '茶葉架（櫃檯後靠牆，三格五層）', 'size': '2.40 x 0.40 x 2.00 m', 'collision': True,
            'origin_axis': 'origin on the frame centre; the wooden peg on the left front post sticks 0.07 m out to -X',
            'note': '四支方立柱、側檔出頭榫；五層層板（0.12／0.52／0.92／1.32／1.70 m）被兩塊直隔板分成三格，長板中段微下垂；直拼背板；'
                    '前緣磨亮、頂部被灶煙燻黑；左前柱上一根木釘和一根彎鐵釘。正面朝 -Y，背面貼牆。'}
    return root, parts, [], meta


# ---------------------------------------------------------------- QN03k vat and bucket
def vat_glaze(name):
    """The vat's brown-black glaze (qc 'black' with the brown flow), mineral rings left by the water line, glaze rubbed
    off the rim, a damp dark foot."""
    m = qc.glaze(name, 'black', 3.3, flow=((0.070, 0.042, 0.024), 0.64, 0.30, 0.70))
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    lk = next(l for l in L if l.to_socket == B.inputs['Base Color'])
    base = lk.from_socket
    tc = N.new('ShaderNodeTexCoord').outputs['Object']
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc, sep.inputs['Vector'])
    wob = F._nz(N, L, 6.0, detail=7, rough=0.7)
    fine = F._nz(N, L, 60.0, detail=4, rough=0.7)
    # the water line wanders (the level was never the same twice) and breaks up: a ragged line, not a painted band
    z = F._mth(N, L, 'ADD', sep.outputs['Z'], F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', wob, 0.5), 0.11))
    rings = None
    gaps = F._mask(N, L, F._nz(N, L, 3.0, detail=4, rough=0.6), 0.36, 0.48)
    for zc, w, s in ((0.32, 0.011, 0.85), (0.29, 0.026, 0.28)):
        k = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, F._mth(N, L, 'ABSOLUTE', F._mth(N, L, 'SUBTRACT', z, zc)), w * 0.4, w))
        k = F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'MULTIPLY', k, s), gaps)
        rings = k if rings is None else F._mth(N, L, 'MAXIMUM', rings, k)
    # scale is chalky and patchy: below the rings a pale haze where the water stood for years
    patch = F._nz(N, L, 9.0, detail=6, rough=0.62)   # below the line the scale is in blotches, not a band
    haze = F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, z, 0.12, 0.31)), F._mask(N, L, patch, 0.52, 0.66))
    rings = F._mth(N, L, 'MAXIMUM', rings, F._mth(N, L, 'MULTIPLY', haze, 0.55))
    rings = F._mth(N, L, 'MULTIPLY', rings, F._mask(N, L, fine, 0.30, 0.55))
    c = F._mix(N, L, rings, base, (0.36, 0.34, 0.29))
    foot = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, sep.outputs['Z'], 0.02, 0.09))
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', foot, 0.6), c, (0.04, 0.035, 0.03))
    L.remove(lk)
    L.new(c, B.inputs['Base Color'])
    rl = B.inputs['Roughness'].links[0].from_socket
    L.new(F._mix(N, L, rings, F._mth(N, L, 'ADD', rl, 0.14), (0.92, 0.92, 0.92)), B.inputs["Roughness"])
    return m


def build_vat():
    root = F.make_empty('QN03k_Vat_Root')
    mat = vat_glaze('M_QN03k_Vat_Glaze')
    # wall (mm): a broad belly, the shoulder rolling in to a thick rolled rim
    wall = [(238, 6), (258, 20), (305, 90), (352, 200), (368, 310), (358, 420), (330, 520), (296, 595), (278, 640), (272, 660)]
    wall = C.densify_profile(wall, max_step_mm=12.0)
    foot = wall[0][0]
    outside = [(0, 4), (foot - 10, 4), (foot - 8, 0), (foot - 2, 0), (foot + 2, 4), *wall[1:]]
    rim = [(268, 666), (290, 672), (304, 684), (306, 696), (298, 705), (282, 708), (262, 702), (252, 690), (248, 676)]
    inner = [(r - 20, z) for r, z in reversed(wall) if 40 < z < 655]
    prof = outside + rim + inner + [(foot - 30, 36), (0, 36)]
    body = C.revolve('Vat_Body', C.densify_profile(prof, max_step_mm=12.0), root, mat, phase=0.7, handthrown=True,
                     mouth_z=710, foot_cutoff_mm=8.0, rib_amp_mm=0.9)
    parts = [body]
    m_w = qb.teahouse_wood('M_QN03k_Lid', stain=(0.86, 0.70, 0.52))
    R = 0.334
    lid_z = 0.7085
    parts += disc_planks('Lid', root, m_w, R, 0.022, n=7, z0=lid_z, seed=5)
    for k, y in enumerate((-0.13, 0.13)):
        parts.append(F.hewn_timber(root, f'Batten_{k}', (y, 0.0, lid_z + 0.022 + 0.009), (0.042, 0.50, 0.022), m_w, grain_axis='Y',
                                   bevel=0.004, wobble=0.0008, seed=40 + k))
    # a bridge handle across the middle, along Y, standing on two little blocks
    for k, x in enumerate((-0.085, 0.085)):   # a U bridge across the planks (three-view), the hand goes under it
        parts.append(F.hewn_timber(root, f'HandleFoot_{k}', (x, 0.0, lid_z + 0.022 + 0.030), (0.030, 0.034, 0.060), m_w, grain_axis='Z',
                                   bevel=0.003, seed=50 + k))
    parts.append(F.hewn_timber(root, 'Handle', (0.0, 0.0, lid_z + 0.022 + 0.060 + 0.013), (0.23, 0.036, 0.026), m_w, grain_axis='X',
                               bevel=0.007, seed=55, wear_fn=lambda co: 0.9))
    # the gourd ladle lying across the lid: a half bottle-gourd bowl and a long bamboo handle
    m_g = gourd_mat('M_QN03k_Gourd')
    bowl_prof = [(0.0, 0.0), (0.030, 0.003), (0.052, 0.016), (0.062, 0.036), (0.060, 0.050), (0.056, 0.052), (0.054, 0.040),
                 (0.048, 0.020), (0.028, 0.009), (0.0, 0.006)]
    bmg = F.make_lathe_bmesh(bowl_prof, sides=24, wobble_amp=0.0015, seed=9)
    ladle_x, ladle_y = -0.17, -0.06
    lid_top = lid_z + 0.022 + 0.022
    o_b = F.finalize_bmesh(bmg, 'Ladle_Bowl', root, m_g, grain_axis='Z', smooth=True, seed=60, loc=(ladle_x, ladle_y, lid_top - 0.0005))
    parts.append(o_b)
    hs = Vector((ladle_x + 0.055, ladle_y + 0.006, lid_top + 0.040))
    he = Vector((0.30, 0.09, lid_top + 0.012))
    handle = [hs + (he - hs) * (i / 10) + Vector((0, 0, 0.012 * math.sin(math.pi * i / 10))) for i in range(11)]
    parts.append(qc.tube('Ladle_Handle', handle, [0.011 - 0.003 * i / 10 for i in range(11)], qc.bamboo_mat('M_QN03k_LadleBamboo'),
                         root, sides=10))
    meta = {'name_zh': '大水缸（木蓋、葫蘆瓢）', 'size': '0.66 x 0.66 x 0.79 m', 'collision': True,
            'note': '高約 0.70 m 的黑褐釉粗陶缸，口沿捲邊、釉被磨掉；缸身三四道白色水垢圈、下半一層灰白水漬，腳邊潮黑。'
                    '四塊木板拼的圓蓋、兩根橫檔、中間一道提把；蓋上擱一把葫蘆瓢（半個葫蘆、竹柄）。'}
    return root, parts, [], meta


def build_bucket():
    root = F.make_empty('QN03k_Bucket_Root')
    m = qb.teahouse_wood('M_QN03k_Bucket_Wood', stain=(0.92, 0.74, 0.55))
    # water darkens the inside and the lower outside
    soot_from(m, 0.10, 0.22, strength=0.45, col=(0.10, 0.075, 0.05), invert=True)
    m_i = iron_mat('M_QN03k_Hoop')
    m_r = qb.rope_mat('M_QN03k_Rope')
    parts = []
    n = 18
    r0, r1, H = 0.135, 0.150, 0.30   # radius at the foot, at the mouth; staves flare a little
    t = 0.016
    ear = (0, n // 2)
    for i in range(n):
        a0 = 2 * math.pi * i / n + 0.0012
        a1 = 2 * math.pi * (i + 1) / n - 0.0012
        h = H + (0.07 if i in ear else 0.0)
        bm = bmesh.new()
        ring = []
        for (rb, z) in ((r0, 0.0), (r0 + (r1 - r0) * 0.5, H * 0.5), (r1, H), (r1 + (r1 - r0) * (h - H) / H, h)):
            row = []
            for a in (a0, a1):
                for rr in (rb, rb - t):
                    row.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
            ring.append(row)
        for A, Bv in zip(ring, ring[1:]):
            o0, i0, o1, i1 = A
            O0, I0, O1, I1 = Bv
            bm.faces.new((o0, o1, O1, O0)); bm.faces.new((i1, i0, I0, I1))
            bm.faces.new((i0, o0, O0, I0)); bm.faces.new((o1, i1, I1, O1))
        o0, i0, o1, i1 = ring[0]
        bm.faces.new((o0, i0, i1, o1))
        o0, i0, o1, i1 = ring[-1]
        bm.faces.new((o0, o1, i1, i0))
        if i in ear:   # a hole through the ear for the rope
            pass
        parts.append(F.finalize_bmesh(bm, f'Stave_{i}', root, m, grain_axis='Z', tv_val=0.2 + 0.6 * random.Random(i).random(),
                                      smooth=False, seed=200 + i, wear_fn=lambda co: 0.5 if co.z > H - 0.02 else 0.05))
    # the floor, let into a groove 25 mm up
    bmf = F.make_lathe_bmesh([(0.0, 0.025), (r0 - t + 0.006, 0.025), (r0 - t + 0.006, 0.043), (0.0, 0.043)], sides=36, seed=4)
    parts.append(F.finalize_bmesh(bmf, 'Floor', root, m, grain_axis='X', smooth=False, seed=230))
    for k, z in enumerate((0.055, H - 0.06)):
        rr = r0 + (r1 - r0) * z / H + 0.004
        parts.append(ring_tube(f'Hoop_{k}', (0, 0, z), rr, 0.0055, m_i, root, n=48, sides=6))
    # rope handle through the two ears
    ax = Vector((1, 0, 0))
    e0 = Vector((r1 - 0.006, 0, H + 0.045))
    e1 = Vector((-r1 + 0.006, 0, H + 0.045))
    handle = [e0 + Vector((0.012, 0, -0.008)), e0 + Vector((0.004, 0, 0.012))]
    handle += [Vector((r1 * 0.95 * math.cos(math.pi * s / 16), 0.006 * math.sin(2 * math.pi * s / 16), H + 0.05 + 0.15 * math.sin(math.pi * s / 16)))
               for s in range(1, 16)]
    handle += [e1 + Vector((-0.004, 0, 0.012)), e1 + Vector((-0.012, 0, -0.008))]
    parts.append(rope_tube('RopeHandle', handle, 0.0065, m_r, root))
    meta = {'name_zh': '木水桶（鐵箍、麻繩提把）', 'size': '0.31 x 0.31 x 0.42 m', 'collision': False,
            'collision_note': 'a small bucket beside the vat; the vat carries the collision',
            'note': '十八片桶板、兩道鐵箍，兩片桶板高出當耳、麻繩提把穿過；下半和裡面被水泡得深。'}
    return root, parts, [], meta


# ---------------------------------------------------------------- QN03m kettles
def hammered(m, scale=38.0, dist=0.0045):
    """Make the copper scan's hammer marks read: larger, deeper facets (qc.copper_mat's voronoi + bump)."""
    for n in m.node_tree.nodes:
        if n.type == 'TEX_VORONOI':
            n.inputs['Scale'].default_value = scale
        if n.type == 'BUMP':
            n.inputs['Distance'].default_value = dist
            n.inputs['Strength'].default_value = 0.85
    return m


def dent(obj, centre, radius, depth):
    """Push a body's surface in round a point (a knock), smooth falloff (object metres)."""
    c = Vector(centre)
    for v in obj.data.vertices:
        d = (v.co - c).length
        if d < radius:
            k = (1 - (d / radius) ** 2) ** 2
            n = Vector((v.co.x, v.co.y, 0.0))
            if n.length > 1e-6:
                v.co -= n.normalized() * depth * k
    obj.data.update()


def build_kettle_copper():
    root = F.make_empty('QN03m_Kettle_Copper_Root')
    cu = hammered(qc.copper_mat('M_QN03m_Copper', soot_top=0.15))
    cu_lid = hammered(qc.copper_mat('M_QN03m_CopperLid', soot_top=-1.0))   # the lid is modelled at its own origin: no soot
    m_i = iron_mat('M_QN03m_IronBail')
    # a tall straight-sided hammered copper kettle, 0.40 m with its bail; the body narrows a little to the shoulder
    wall = [(96, 4), (101, 10), (104, 40), (104, 120), (100, 200), (95, 226), (86, 240), (74, 248), (66, 252)]
    body, lid = qc.thrown_pot('KC', root, cu, wall, 60, 256,
                              [(1.10, 3), (1.05, 6), (0.86, 10), (0.62, 14), (0.40, 18), (0.20, 21), (0.24, 25), (0.34, 30), (0.30, 35), (0.16, 38), (0, 39)],
                              phase=0.2, rib=0.0, foot_cutoff=0.0)
    lid.data.materials[0] = cu_lid
    for c_, r_, d_ in (((0.03, -0.10, 0.12), 0.040, 0.008), ((-0.06, 0.08, 0.17), 0.032, 0.006), ((0.09, 0.05, 0.07), 0.030, 0.005)):
        dent(body, c_, r_, d_)
    parts = [body, lid]
    # a straight conical spout from the middle of the body, rising at about 45 degrees (three-view cand-2)
    a, b = Vector((-0.092, 0, 0.100)), Vector((-0.190, 0, 0.214))
    sp = [a + (b - a) * (i / 10) for i in range(11)]
    parts.append(qc.tube('Spout', sp, [0.024 - 0.013 * i / 10 for i in range(11)], cu, root, sides=16))
    for k, sx in enumerate((-1, 1)):   # strap lugs riveted to the shoulder at +-Y, an iron bail through them
        c = Vector((0, sx * 0.092, 0.236))
        parts.append(qc.tube(f'Lug_{k}', [c + Vector((0, -sx * 0.006, -0.014)), c + Vector((0, sx * 0.004, 0.004)), c + Vector((0, sx * 0.004, 0.024))],
                             [0.007, 0.0065, 0.0055], cu_lid, root, sides=10))
    bail = [Vector((0.0, 0.098 * math.cos(t), 0.258 + 0.150 * math.sin(t))) for t in (math.pi * i / 30 for i in range(31))]
    parts.append(qc.tube('Bail', bail, [0.0048] * 31, m_i, root, sides=10))
    meta = {'origin_axis': 'origin on the body axis (bottom centre of the kettle); the spout reaches out to -X',
            'name_zh': '錘紋銅燒水壺（高身直嘴）', 'size': '0.30 x 0.21 x 0.41 m',
            'note': '直身微收的錘紋銅壺，身上三處撞凹；直的錐形壺嘴從腰部斜上；鐵提樑掛在兩個肩耳上；下半截燻黑往上漸淡，蓋子和肩部是暗紅銅色。'}
    return root, parts, [], meta


# ---------------------------------------------------------------- QN03h price board
def tag_paint_mat(name):
    """Pale worn tag wood with a faded red painted head band, where the vertex attribute 'paint' is 1."""
    m = qb.teahouse_wood(name, stain=(0.95, 0.86, 0.70))
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    lk = next(l for l in L if l.to_socket == B.inputs['Base Color'])
    # sun- and hand-bleached tag faces: the old wood pulled toward pale grey-beige, keeping half its grain
    base = F._mix(N, L, 0.42, lk.from_socket, (0.27, 0.22, 0.15))
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'paint'
    fine = F._nz(N, L, 45.0, detail=5, rough=0.7)
    edge = F._mask(N, L, F._mth(N, L, 'ADD', at.outputs['Fac'], F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', fine, 0.5), 0.35)), 0.45, 0.55)
    red = F._ramp(N, L, fine, [(0.3, (0.10, 0.018, 0.012)), (0.7, (0.17, 0.035, 0.022))])
    worn = F._mask(N, L, fine, 0.62, 0.70)   # paint rubbed through to wood in flecks
    k = F._mth(N, L, 'MULTIPLY', edge, F._mth(N, L, 'SUBTRACT', 1.0, F._mth(N, L, 'MULTIPLY', worn, 0.8)))
    c = F._mix(N, L, k, base, red)
    L.remove(lk)
    L.new(c, B.inputs['Base Color'])
    return m


def red_cord_mat(name):
    """Faded red cotton cord for the tassels: the rope scan, re-coloured."""
    m = qb.rope_mat(name)
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    lk = next(l for l in L if l.to_socket == B.inputs['Base Color'])
    c = F._mix(N, L, 1.0, lk.from_socket, (0.78, 0.15, 0.12), 'MULTIPLY')
    c = S.huesat(N, L, c, hue=0.5, sat=1.1, val=0.95)
    L.remove(lk)
    L.new(c, B.inputs['Base Color'])
    return m


def tassel(name, root, mat, top, rng, n=6, Lg=0.11):
    """A cotton tassel: a turned bundle (a loop on top, a wrapped neck, a skirt flaring and fraying), plus a few loose
    strands standing off its surface (no strand lies along another: they never share a plane)."""
    top = Vector(top)
    prof = [(0.0025, 0.0), (0.0045, -0.006), (0.0050, -0.014), (0.0070, -0.016), (0.0072, -0.024), (0.0056, -0.026),
            (0.0080, -0.045), (0.0125, -0.08), (0.0155, -Lg)]
    bm = F.make_lathe_bmesh(prof, sides=14, wobble_amp=0.0008, wobble_freq=40.0, seed=int(rng.random() * 1000))
    for v in bm.verts:   # a ragged hem
        if v.co.z < -Lg + 0.001:
            v.co.z += rng.uniform(0.0, 0.016)
    parts = [F.finalize_bmesh(bm, f'{name}_bundle', root, mat, grain_axis='Z', smooth=True, loc=top)]
    for j in range(n):
        a = 2 * math.pi * (j + rng.uniform(-0.2, 0.2)) / n
        r0, r1 = 0.0095, 0.019 + rng.uniform(0.0, 0.006)
        ln = Lg * rng.uniform(0.85, 1.05)
        pts = [top + Vector((r0 * math.cos(a), r0 * math.sin(a), -0.05)),
               top + Vector((r1 * math.cos(a + 0.15), r1 * math.sin(a + 0.15), -ln))]
        parts.append(qc.tube(f'{name}_s{j}', pts, [0.0016, 0.0011], mat, root, sides=5))
    return parts


def build_priceboard():
    root = F.make_empty('QN03h_PriceBoard_Root')
    W = 1.40
    m = qb.teahouse_wood('M_QN03h_Board', stain=(0.40, 0.29, 0.20))
    m_t = tag_paint_mat('M_QN03h_Tag')
    m_i = iron_mat('M_QN03h_Iron')
    m_c = red_cord_mat('M_QN03h_Tassel')
    rng = random.Random(17)
    parts = []
    # origin: bottom centre of the hanging tags' lowest point is awkward on a wall piece; the rail's back is on +Y at y=0
    bz = 0.515   # board centre height above the asset origin (the tags and tassels hang below)
    parts.append(qb.slab('Board', root, m, (W, 0.120, 0.034), (0.0, -0.017, bz), grain='X', round_r=0.006, step=0.04, seed=3,
                         wear_fn=lambda co: 0.25))
    for o in parts[-1:]:
        o.rotation_euler = (math.pi / 2, 0, 0)
        o.location = (0.0, -0.017, bz)
    # two iron hanger plates on the top edge, a hole each
    for k, x in enumerate((-0.58, 0.58)):
        bm = bmesh.new()
        prof = [(-0.022, 0.0), (0.022, 0.0), (0.022, 0.030)] + [(0.022 * math.cos(math.pi * i / 10), 0.030 + 0.022 * math.sin(math.pi * i / 10)) for i in range(1, 10)] + [(-0.022, 0.030)]
        f_ = [bm.verts.new((px, 0.0, pz)) for px, pz in prof]
        b_ = [bm.verts.new((px, 0.005, pz)) for px, pz in prof]   # 5 mm plate: the nail seats and the ring stay off both faces
        n_ = len(prof)
        bm.faces.new(list(reversed(f_))); bm.faces.new(b_)
        for j in range(n_):
            j2 = (j + 1) % n_
            bm.faces.new((f_[j], f_[j2], b_[j2], b_[j]))
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        # the plate lies on the board's front face (y = -0.034), 20 mm of it down over the board, nailed twice
        parts.append(F.finalize_bmesh(bm, f'Hanger_{k}', root, m_i, grain_axis='X', smooth=False, seed=10 + k, loc=(x, -0.0372, bz + 0.040)))
        parts.append(ring_tube(f'HangerHole_{k}', (x, -0.0382, bz + 0.040 + 0.032), 0.007, 0.0026, m_i, root, axis='Y', n=14, sides=6))
    # nine tags on small iron S-hooks from screw eyes under the board
    n = 9
    tw, th, tt = 0.104, 0.300, 0.011   # wider than the prompt's 6 cm: the three-view's tags nearly touch
    for i in range(n):
        x = -W / 2 + 0.11 + (W - 0.22) * i / (n - 1)
        ang = rng.uniform(-0.035, 0.035)
        yaw = rng.uniform(-0.06, 0.06)
        hook_top = Vector((x, -0.020, bz - 0.060))
        parts.append(ring_tube(f'Eye_{i}', hook_top + Vector((0, 0, -0.004)), 0.0062, 0.0024, m_i, root, axis='X', n=12, sides=6))
        hk = [hook_top + Vector((0, 0, -0.010)), hook_top + Vector((0, 0.004, -0.018)), hook_top + Vector((0, 0.0, -0.026)),
              hook_top + Vector((0, -0.004, -0.032)), hook_top + Vector((0, 0.0, -0.038))]
        parts.append(qc.tube(f'Hook_{i}', hk, [0.0024] * 5, m_i, root, sides=6))
        # the tag: a board with a cut corner chamfer at the top, a hole at the top, hanging from the hook
        bm = bmesh.new()
        ch = 0.012
        outline = [(-tw / 2, -th), (tw / 2, -th), (tw / 2, -ch), (tw / 2 - ch, 0.0), (-tw / 2 + ch, 0.0), (-tw / 2, -ch)]
        f_ = [bm.verts.new((px, -tt / 2, pz)) for px, pz in outline]
        b_ = [bm.verts.new((px, tt / 2, pz)) for px, pz in outline]
        n_ = len(outline)
        bm.faces.new(f_); bm.faces.new(list(reversed(b_)))
        for j in range(n_):
            j2 = (j + 1) % n_
            bm.faces.new((f_[j2], f_[j], b_[j], b_[j2]))
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        # subdivide so the paint band and the wear have vertices
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 0.05], cuts=10, use_grid_fill=False)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > 1.2], offset=0.0012, segments=1, affect='EDGES', clamp_overlap=True)
        rot = Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(ang, 3, 'Y')
        for v in bm.verts:
            v.co = rot @ v.co
        o = F.finalize_bmesh(bm, f'Tag_{i}', root, m_t, grain_axis='Z', tv_val=rng.random(), smooth=False, seed=40 + i,
                             loc=hook_top + Vector((0, 0, -0.036)))
        F.set_point_attr(o.data, 'paint', [1.0 if v.co.z > -0.055 - 0.004 * (i % 3) else 0.0 for v in o.data.vertices])
        parts.append(o)
        tip = o.location + rot @ Vector((0, 0, -th))
        parts += tassel(f'Tassel_{i}', root, m_c, tip + Vector((0, 0, 0.004)), rng)
    meta = {'name_zh': '木價目牌（九塊空白木牌）', 'size': '1.40 x 0.04 x 0.47 m',
            'origin': 'bottom of the lowest tassel at z=0, under the board centre; the board back is on +Y (y = 0) against the wall',
            'note': '一塊 1.4 m 深色木橫板、兩片鐵掛耳；下面九個小鐵鉤掛九塊空白淺色木牌（6 × 28 公分），牌頭一段褪色紅漆、底下紅流蘇，牌面不寫字，掛的角度各差一點。'}
    return root, parts, [], meta


# ---------------------------------------------------------------- scan-backed small materials
TEXROOT = S.TEX


def _have(asset):
    return (TEXROOT / asset / f'{asset}_2K-JPG_Color.jpg').exists()


IRON_TILE, TIN_TILE = 0.55, 0.38   # metres of kettle per scan tile (CC0 ambientCG Metal052C / Metal062C, 2K)


def _xyz(N, L):
    tc = N.new('ShaderNodeTexCoord').outputs['Object']
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc, sep.inputs['Vector'])
    return tc, sep


def _vor(N, L, vec, scale, feature='SMOOTH_F1', rand=1.0):
    v = N.new('ShaderNodeTexVoronoi')
    v.feature = feature
    v.inputs['Scale'].default_value = scale
    v.inputs['Randomness'].default_value = rand
    L.new(vec, v.inputs['Vector'])
    return v.outputs['Distance']


def _stretch(N, L, vec, sc):
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = sc
    L.new(vec, mp.inputs['Vector'])
    return mp.outputs['Vector']


def _radius(N, L, sep):
    """Distance from the body axis (object XY)."""
    x2 = F._mth(N, L, 'MULTIPLY', sep.outputs['X'], sep.outputs['X'])
    y2 = F._mth(N, L, 'MULTIPLY', sep.outputs['Y'], sep.outputs['Y'])
    return F._mth(N, L, 'SQRT', F._mth(N, L, 'ADD', x2, y2))


def _near(N, L, tc, p, r0, r1):
    """1 within r0 of point p, falling to 0 by r1 (object space)."""
    d = N.new('ShaderNodeVectorMath'); d.operation = 'DISTANCE'
    L.new(tc, d.inputs[0]); d.inputs[1].default_value = p
    return F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, d.outputs['Value'], r0, r1))


def _lerp(N, L, k, a, b):
    """a + (b - a) * k for floats or sockets."""
    return F._mth(N, L, 'ADD', a, F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', b, a), k))


def _fire_soot(N, L, tc, sep, z_top, r_max, licks=0.05):
    """How sooty a point is from the stove fire under it: full low on the body, its upper edge licked up in tongues
    (vertically stretched noise) and frayed (fine noise), fading off parts that reach out past r_max (spout, ears)."""
    tongue = F._nz(N, L, 9.0, detail=4, rough=0.6, vec=_stretch(N, L, tc, (1.0, 1.0, 0.22)))
    fray = F._nz(N, L, 60.0, detail=5, rough=0.7)
    z = F._mth(N, L, 'SUBTRACT', sep.outputs['Z'], F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', tongue, 0.5), licks * 2.2))
    z = F._mth(N, L, 'SUBTRACT', z, F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', fray, 0.5), 0.022))
    k = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, z, z_top - 0.014, z_top + 0.006))
    out = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, _radius(N, L, sep), r_max, r_max + 0.035))
    return F._mth(N, L, 'MULTIPLY', k, out, clamp=True), z


def cast_iron_mat(name, soot_top=None, polish_above=None, scale_at=None, steam_ring=None, r_body=0.16):
    """Old sand-cast iron kettle, three scales on a real scan's pitting (Metal047B):
    small - a dense 3-4 mm sand-cast nodule skin with 1 mm grain, the scan's pits between;
    medium - 2-3 cm casting waviness and rust blooms where water stood;
    large - 5-10 cm patina zones, black-brown to brown.
    Every stain has a cause: soot from the fire below (soot_top), a lime crust where water runs from the spout root
    (scale_at), a steam ring of mineral at the lid seam (steam_ring = (r, z)), hand polish on the bail's grip
    (polish_above); crevices (AO) hold grime."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    tc, sep = _xyz(N, L)
    sc = S.pbr(N, L, 'Metal052C', S.box_vec(N, L, IRON_TILE), box=True, blend=0.3, keys=('Color', 'Roughness', 'Metalness', 'Displacement'))
    pit = F._mask(N, L, S.to_fac(N, L, sc['Displacement']), 0.36, 0.52)   # small: the scan's rough cast skin, its height stretched to 0-1
    nod = _vor(N, L, tc, 240.0)                              # + a 4 mm sand grain on it
    nod2 = _vor(N, L, tc, 560.0)                             # and a 2 mm crinkle
    crown = F._mask(N, L, F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', pit, 0.7), F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', 0.35, nod), 0.6)), 0.55, 0.80)
    grain = F._nz(N, L, 950.0, detail=2, rough=0.5)
    mid = F._nz(N, L, 30.0, detail=5, rough=0.62)            # medium
    big = F._nz(N, L, 4.5, detail=3, rough=0.55)             # large
    # colour: large zones, then medium blooms, then the crowns catching brown, the pits black
    c = F._ramp(N, L, big, [(0.30, (0.021, 0.018, 0.016)), (0.55, (0.032, 0.025, 0.020)), (0.75, (0.048, 0.033, 0.023))])
    bloom = F._mth(N, L, 'MULTIPLY', F._mask(N, L, mid, 0.60, 0.74), F._mask(N, L, big, 0.40, 0.62), clamp=True)
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', bloom, 0.75), c, (0.135, 0.062, 0.030))
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', crown, 0.55), c, (0.092, 0.056, 0.034))
    c = F._mix(N, L, 0.55, c, S.huesat(N, L, sc['Color'], sat=0.0, val=1.9), 'MULTIPLY')   # the scan's own light and dark
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', F._mask(N, L, pit, 0.30, 0.08), 0.6), c, (0.012, 0.010, 0.009))
    met = F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, sc['Metalness']), _lerp(N, L, crown, 0.35, 0.6))
    rough = F._mth(N, L, 'ADD', _lerp(N, L, crown, 0.78, 0.55), F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', S.to_fac(N, L, sc['Roughness']), 0.5), 0.25))
    rough = _lerp(N, L, bloom, rough, 0.95)
    met = _lerp(N, L, bloom, met, 0.05)
    if polish_above is not None:   # the bail's grip, rubbed by hands: crowns go to bare dark-grey iron
        g = F._mth(N, L, 'MULTIPLY', F._mask(N, L, sep.outputs['Z'], polish_above, polish_above + 0.03), _lerp(N, L, crown, 0.45, 1.0))
        c = F._mix(N, L, g, c, (0.16, 0.15, 0.14))
        met = _lerp(N, L, g, met, 0.80)
        rough = _lerp(N, L, g, rough, 0.36)
    if soot_top is not None:
        k, _ = _fire_soot(N, L, tc, sep, soot_top, r_body, licks=0.035)
        c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', k, 0.9), c, (0.016, 0.014, 0.013))
        met = _lerp(N, L, k, met, 0.04)
        rough = _lerp(N, L, k, rough, 0.97)
    lime = None
    if scale_at is not None:       # water run off the spout root: a crust at the root, dribbling down
        x0, z0 = scale_at
        ybw = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, F._mth(N, L, 'ABSOLUTE', sep.outputs['Y']), 0.018, 0.05))
        xin = F._mask(N, L, F._mth(N, L, 'MULTIPLY', sep.outputs['X'], -1.0), -x0 - 0.022, -x0 - 0.008)
        zin = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, sep.outputs['Z'], z0 + 0.01, z0 + 0.035))
        drip = F._nz(N, L, 22.0, detail=5, rough=0.7, vec=_stretch(N, L, tc, (1.0, 1.0, 0.25)))
        onbody = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, _radius(N, L, sep), r_body - 0.006, r_body + 0.004))
        lime = F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'MULTIPLY', ybw, xin, clamp=True), F._mth(N, L, 'MULTIPLY', zin, onbody), clamp=True)
        lime = F._mth(N, L, 'MULTIPLY', lime, F._mask(N, L, F._mth(N, L, 'ADD', drip, F._mth(N, L, 'MULTIPLY', grain, 0.3)), 0.48, 0.62), clamp=True)
        lime = F._mth(N, L, 'ADD', lime, F._mth(N, L, 'MULTIPLY', _near(N, L, tc, (x0, 0.0, z0), 0.006, 0.02), F._mask(N, L, mid, 0.45, 0.6)), clamp=True)
    if steam_ring is not None:     # mineral left by steam round the lid seam
        r0, z0 = steam_ring
        ring = F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, F._mth(N, L, 'ABSOLUTE', F._mth(N, L, 'SUBTRACT', _radius(N, L, sep), r0)), 0.0015, 0.005)),
                      F._mask(N, L, sep.outputs['Z'], z0 - 0.010, z0 - 0.004), clamp=True)
        ring = F._mth(N, L, 'MULTIPLY', ring, F._mask(N, L, F._mth(N, L, 'ADD', mid, F._mth(N, L, 'MULTIPLY', grain, 0.25)), 0.55, 0.70), clamp=True)
        lime = ring if lime is None else F._mth(N, L, 'MAXIMUM', lime, ring)
    if lime is not None:
        c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', lime, 0.55), c, (0.30, 0.28, 0.245))
        met = _lerp(N, L, lime, met, 0.0)
        rough = _lerp(N, L, lime, rough, 0.93)
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.015
    c = F._mix(N, L, 0.7, c, F._ramp(N, L, ao.outputs['AO'], [(0.35, (0.40, 0.38, 0.36)), (0.92, (1, 1, 1))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    L.new(met, B.inputs['Metallic'])
    L.new(rough, B.inputs['Roughness'])
    fine = F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', pit, 0.15), F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', nod, -0.8), F._mth(N, L, 'MULTIPLY', nod2, -0.7)))
    if lime is not None:
        fine = F._mth(N, L, 'ADD', fine, F._mth(N, L, 'MULTIPLY', lime, 0.5))
    nb = F._bump(N, L, mid, strength=0.22, dist=0.004)
    L.new(F._bump(N, L, fine, strength=0.9, dist=0.0012, normal=nb), B.inputs['Normal'])
    return m


def tin_mat(name, soot_top=None, r_body=0.135, tip=None, steam_ring=None, handled=None):
    """Old pewter-tin kettle on a real scan's pitting (Metal047B), three scales:
    small - the scan's pits, 1 mm grain and fine circumferential wiping scratches;
    medium - 1.5-4 cm grey oxide mottling, matt, with brighter rubbed patches between;
    large - top to bottom: bright pewter, a straw-to-brown heat tint over the fire line, black soot below (soot_top)
    licking up in tongues and fading off the spout.
    Causes: the fire (soot, tint), water (a lime crust at the spout tip), steam (the lid seam ring), hands (handled: a
    list of (point, radius) rubbed bright)."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    tc, sep = _xyz(N, L)
    sc = S.pbr(N, L, 'Metal062C', S.box_vec(N, L, TIN_TILE), box=True, blend=0.3, keys=('Color', 'Roughness', 'Metalness', 'Displacement'))
    pit = F._mask(N, L, S.to_fac(N, L, sc['Displacement']), 0.34, 0.51)
    grain = F._nz(N, L, 800.0, detail=2, rough=0.5)
    scr = F._nz(N, L, 4.0, detail=3, rough=0.5, vec=_stretch(N, L, tc, (9.0, 9.0, 160.0)))   # wipes round the belly
    scratch = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, F._mth(N, L, 'ABSOLUTE', F._mth(N, L, 'SUBTRACT', scr, 0.5)), 0.004, 0.018))
    scratch = F._mth(N, L, 'MULTIPLY', scratch, F._mask(N, L, F._nz(N, L, 11.0, detail=2), 0.55, 0.72), clamp=True)
    m1 = F._nz(N, L, 16.0, detail=6, rough=0.62)   # medium oxide
    m2 = F._nz(N, L, 38.0, detail=5, rough=0.65)
    big = F._nz(N, L, 3.5, detail=3, rough=0.55)   # large
    fleck = F._nz(N, L, 130.0, detail=4, rough=0.6)   # small: oxide flecks
    ox = F._mth(N, L, 'MAXIMUM', F._mask(N, L, m1, 0.44, 0.60), F._mth(N, L, 'MULTIPLY', F._mask(N, L, m2, 0.50, 0.64), 0.8))
    ox = F._mth(N, L, 'MULTIPLY', ox, F._mask(N, L, big, 0.15, 0.45), clamp=True)
    ox = F._mth(N, L, 'MAXIMUM', ox, F._mth(N, L, 'MULTIPLY', F._mask(N, L, fleck, 0.60, 0.70), 0.6))
    lum = S.to_fac(N, L, sc['Color'])   # the scan: pitted old silver with dark corrosion clusters, its light and dark kept
    c = F._ramp(N, L, lum, [(0.40, (0.075, 0.070, 0.064)), (0.62, (0.24, 0.235, 0.22)), (0.90, (0.47, 0.465, 0.44))])
    c = F._mix(N, L, 1.0, c, F._ramp(N, L, big, [(0.3, (0.80, 0.79, 0.76)), (0.7, (1.0, 0.98, 0.94))]), 'MULTIPLY')
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', ox, 0.6), c, (0.15, 0.145, 0.135))
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', scratch, 0.25), c, (0.60, 0.59, 0.56))
    met = F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, sc['Metalness']), _lerp(N, L, ox, 0.95, 0.6))
    rough = F._mth(N, L, 'ADD', _lerp(N, L, ox, 0.18, 0.45), F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, sc['Roughness']), 0.45))
    rough = _lerp(N, L, F._mth(N, L, 'MULTIPLY', scratch, 0.5), rough, 0.22)
    if handled:
        h = None
        for p_, r_ in handled:
            k_ = _near(N, L, tc, p_, r_ * 0.4, r_)
            h = k_ if h is None else F._mth(N, L, 'MAXIMUM', h, k_)
        h = F._mth(N, L, 'MULTIPLY', h, F._mask(N, L, m2, 0.30, 0.55), clamp=True)
        c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', h, 0.8), c, (0.58, 0.57, 0.54))
        met = _lerp(N, L, h, met, 0.92)
        rough = _lerp(N, L, h, rough, 0.24)
    if soot_top is not None:
        k, z = _fire_soot(N, L, tc, sep, soot_top, r_body, licks=0.05)
        # heat tint: a band above the soot line, straw then brown nearer the fire, patchy
        band = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, z, soot_top + 0.002, soot_top + 0.045))
        band = F._mth(N, L, 'MULTIPLY', band, F._mask(N, L, F._mth(N, L, 'ADD', F._mth(N, L, 'ADD', m1, F._mth(N, L, 'MULTIPLY', m2, 0.5)), F._mth(N, L, 'MULTIPLY', lum, -0.6)), 0.15, 0.55), clamp=True)
        band = F._mth(N, L, 'MULTIPLY', band, F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, _radius(N, L, sep), r_body, r_body + 0.035)), clamp=True)
        tint = F._ramp(N, L, F._mask(N, L, z, soot_top - 0.01, soot_top + 0.045), [(0.0, (0.12, 0.075, 0.032)), (0.5, (0.28, 0.19, 0.075)), (1.0, (0.38, 0.32, 0.20))])
        c = F._mix(N, L, band, c, tint)
        met = _lerp(N, L, band, met, 0.62)
        rough = _lerp(N, L, band, rough, 0.50)
        sootc = F._ramp(N, L, F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', pit, 0.6), F._mth(N, L, 'MULTIPLY', m2, 0.4)), [(0.2, (0.007, 0.0065, 0.006)), (0.8, (0.014, 0.0125, 0.011))])
        c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', k, 0.97), c, sootc)
        met = _lerp(N, L, k, met, 0.05)
        rough = _lerp(N, L, k, rough, _lerp(N, L, pit, 0.97, 0.80))
    lime = None
    if tip is not None:            # the spout's mouth: water dries to a white crust on the lip and just under it
        lime = F._mth(N, L, 'MULTIPLY', _near(N, L, tc, tip, 0.006, 0.022), F._mask(N, L, F._mth(N, L, 'ADD', m2, F._mth(N, L, 'MULTIPLY', grain, 0.3)), 0.38, 0.58), clamp=True)
    if steam_ring is not None:
        r0, z0 = steam_ring
        ring = F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, F._mth(N, L, 'ABSOLUTE', F._mth(N, L, 'SUBTRACT', _radius(N, L, sep), r0)), 0.0015, 0.005)),
                      F._mask(N, L, sep.outputs['Z'], z0 - 0.010, z0 - 0.004), clamp=True)
        ring = F._mth(N, L, 'MULTIPLY', ring, F._mask(N, L, F._mth(N, L, 'ADD', m2, F._mth(N, L, 'MULTIPLY', grain, 0.25)), 0.52, 0.68), clamp=True)
        lime = ring if lime is None else F._mth(N, L, 'MAXIMUM', lime, ring)
    if lime is not None:
        c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', lime, 0.85), c, (0.56, 0.54, 0.49))
        met = _lerp(N, L, lime, met, 0.0)
        rough = _lerp(N, L, lime, rough, 0.92)
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.012
    c = F._mix(N, L, 0.75, c, F._ramp(N, L, ao.outputs['AO'], [(0.35, (0.35, 0.33, 0.31)), (0.92, (1, 1, 1))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    L.new(met, B.inputs['Metallic'])
    L.new(rough, B.inputs['Roughness'])
    fine = F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', pit, 1.0), F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', grain, 0.06), F._mth(N, L, 'MULTIPLY', scratch, -0.10)))
    if lime is not None:
        fine = F._mth(N, L, 'ADD', fine, F._mth(N, L, 'MULTIPLY', lime, 0.5))
    nb = F._bump(N, L, m1, strength=0.10, dist=0.003)
    L.new(F._bump(N, L, fine, strength=0.45, dist=0.0008, normal=nb), B.inputs['Normal'])
    return m


def cloth_mat(name, col=(0.30, 0.25, 0.18), uv='GrainUV', tile=0.25):
    """Coarse plain-weave cloth: the downloaded Fabric063 scan when there, else the Paper001 scan's fibres (both CC0
    photo sets), dyed to col, grimy in the folds (AO)."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    asset = 'Fabric063' if _have('Fabric063') else 'Paper001'   # a coarse hessian-like plain weave, 40 cm a tile
    if asset == 'Fabric063':
        tile = 0.40
    fb = S.pbr(N, L, asset, S.box_vec(N, L, tile), box=True, blend=0.3)
    lum = N.new('ShaderNodeRGBToBW'); L.new(fb['Color'], lum.inputs[0])
    lo, hi = ((0.17, 0.38) if asset == 'Fabric063' else (0.1, 0.9))   # each scan's own light range stretched over the dye
    c = F._mix(N, L, 1.0, F._ramp(N, L, lum.outputs[0], [(lo, (0.50, 0.50, 0.50)), (hi, (1.15, 1.15, 1.15))]), col, 'MULTIPLY')
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.02
    c = F._mix(N, L, 0.7, c, F._ramp(N, L, ao.outputs['AO'], [(0.2, (0.40, 0.37, 0.33)), (0.9, (1, 1, 1))]), 'MULTIPLY')
    n1 = F._nz(N, L, 8.0, detail=5, rough=0.6)
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', F._mask(N, L, n1, 0.55, 0.80), 0.3), c, (0.20, 0.17, 0.13), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    L.new(F._mth(N, L, 'ADD', 0.82, F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, fb['Roughness']), 0.15)), B.inputs['Roughness'])
    h = F._mask(N, L, S.to_fac(N, L, fb['Displacement']), 0.18, 0.64) if asset == 'Fabric063' else S.to_fac(N, L, fb['Displacement'])
    L.new(F._bump(N, L, h, strength=0.6, dist=0.0012), B.inputs['Normal'])
    return m


def wicker_mat(name, asset='Wicker005', tile=0.20, tint=(0.95, 0.78, 0.52), val=0.85, uv=False):
    """Scanned basket weave (Wicker005 / Wicker013), toned to old honey-brown bamboo, dust in the weave (AO)."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    vec = S.uv_vec(N, L, 'GrainUV', scale=(1.0 / tile, 1.0 / tile)) if uv else S.box_vec(N, L, tile)
    wk = S.pbr(N, L, asset, vec, box=not uv, blend=0.3)
    lum = N.new('ShaderNodeRGBToBW'); L.new(wk['Color'], lum.inputs[0])
    c = F._ramp(N, L, lum.outputs[0], [(0.08, (0.020, 0.013, 0.008)), (0.45, (0.16, 0.10, 0.055)), (0.85, (0.42, 0.30, 0.17))])
    c = F._mix(N, L, 1.0, c, tuple(t * val for t in tint), 'MULTIPLY')
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.015
    c = F._mix(N, L, 0.75, c, F._ramp(N, L, ao.outputs['AO'], [(0.2, (0.35, 0.32, 0.28)), (0.9, (1, 1, 1))]), 'MULTIPLY')
    n1 = F._nz(N, L, 6.0, detail=5, rough=0.6)
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', F._mask(N, L, n1, 0.5, 0.8), 0.35), c, (0.30, 0.25, 0.18), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    L.new(F._mth(N, L, 'ADD', 0.62, F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, wk['Roughness']), 0.3)), B.inputs['Roughness'])
    L.new(F._bump(N, L, S.to_fac(N, L, wk['Displacement']), strength=0.9, dist=0.003), B.inputs['Normal'])
    return m


def paper_mat(name):
    """Aged oiled lantern paper: the Paper001 scan yellowed, darker patches where it was mended (attribute 'patch'),
    soot at the top; slightly glossy from the oil."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    pp = S.pbr(N, L, 'Paper001', S.box_vec(N, L, 0.35), box=True, blend=0.3)
    lum = N.new('ShaderNodeRGBToBW'); L.new(pp['Color'], lum.inputs[0])
    c = F._mix(N, L, 1.0, F._ramp(N, L, lum.outputs[0], [(0.2, (0.62, 0.60, 0.58)), (0.9, (1.05, 1.03, 1.0))]), (0.46, 0.30, 0.11), 'MULTIPLY')
    n1 = F._nz(N, L, 5.0, detail=6, rough=0.65)
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', F._mask(N, L, n1, 0.5, 0.75), 0.45), c, (0.45, 0.30, 0.13), 'MULTIPLY')
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'patch'
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', at.outputs['Fac'], 0.55), c, (0.50, 0.38, 0.22), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.55
    L.new(F._bump(N, L, S.to_fac(N, L, pp['Displacement']), strength=0.5, dist=0.001), B.inputs['Normal'])
    soot_from(m, 0.30, 0.42, strength=0.8, col=(0.06, 0.045, 0.03))
    return m


def plane_grid(name, parent, mat, w, h, nx, ny, xf, attrs=None, holes=(), thick=0.0):
    """A w x h sheet in local XZ (x across, z up from 0), nx x ny cells, mapped by the 4x4 matrix xf; holes = cells
    to leave out. attrs: name -> fn(x, z) per vertex."""
    bm = bmesh.new()
    vs = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            vs[(i, j)] = bm.verts.new((-w / 2 + w * i / nx, 0.0, h * j / ny))
    for i in range(nx):
        for j in range(ny):
            if (i, j) in holes:
                continue
            bm.faces.new((vs[(i, j)], vs[(i + 1, j)], vs[(i + 1, j + 1)], vs[(i, j + 1)]))
    for v in list(bm.verts):
        if not v.link_faces:
            bm.verts.remove(v)
    if thick:
        res = bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=thick)
    raw = [(v.co.x, v.co.z) for v in bm.verts]
    for v in bm.verts:
        v.co = xf @ v.co
    o = F.finalize_bmesh(bm, name, parent, mat, grain_axis='Z', smooth=False)
    for k, fn in (attrs or {}).items():
        F.set_point_attr(o.data, k, [float(fn(x, z)) for x, z in raw[:len(o.data.vertices)]])
    return o


# ---------------------------------------------------------------- QN03i hanging lamp
def build_hanglamp():
    root = F.make_empty('QN03i_HangLamp_Root')
    rng = random.Random(41)
    m_w = qb.teahouse_wood('M_QN03i_Wood', stain=(0.42, 0.31, 0.21))
    soot_from(m_w, 0.36, 0.48, strength=0.9)
    m_b = qc.bamboo_mat('M_QN03i_Bamboo')
    m_p = paper_mat('M_QN03i_Paper')
    m_r = qb.rope_mat('M_QN03i_Rope')
    m_i = iron_mat('M_QN03i_Iron')
    m_t = tin_mat('M_QN03i_Tin')
    W, H = 0.30, 0.40
    parts = []
    hp = W / 2 - 0.011
    for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        parts.append(F.hewn_timber(root, f'Post_{k}', (sx * hp, sy * hp, H / 2), (0.022, 0.022, H), m_w, grain_axis='Z', bevel=0.003,
                                   wobble=0.0008, seed=10 + k, ground_flat=True))
    # bamboo rails round the top and the bottom of the paper, lashed at the corners
    for zi, z in enumerate((0.045, H - 0.035)):
        for k in range(4):
            a = k * math.pi / 2
            d = Vector((math.cos(a), math.sin(a), 0))
            t = Vector((-d.y, d.x, 0))
            c = d * (hp + 0.013) + Vector((0, 0, z))
            parts.append(qc.tube(f'Rail_{zi}{k}', [c - t * (W / 2 + 0.012), c + t * (W / 2 + 0.012)], [0.0075, 0.0075], m_b, root, sides=10))
        for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
            for j in range(3):
                parts.append(ring_tube(f'Lash_{zi}{k}{j}', (sx * (hp + 0.004), sy * (hp + 0.004), z - 0.008 + j * 0.008), 0.024, 0.0022, m_r,
                                       root, n=14, sides=5))
    # four paper panels between the posts, wrinkled, two with a tear, mended patches
    for k in range(4):
        a = k * math.pi / 2 - math.pi / 2   # k=0 faces -Y (front)
        d = Vector((math.cos(a), math.sin(a), 0))
        xf = Matrix.Translation(d * (hp - 0.002) + Vector((0, 0, 0.012))) @ Matrix.Rotation(a + math.pi / 2, 4, 'Z')
        nx, ny = 14, 18
        holes = set()
        if k in (0, 2):   # a torn corner: a few cells out near one top or side corner
            i0 = 11 if k == 0 else 1
            holes = {(i0, 14), (i0 + 1, 14), (i0 + 1, 15), (i0, 13)} if k == 0 else {(1, 4), (2, 4), (1, 5)}
        pw = 2 * hp - 0.018
        patches = [(rng.uniform(-0.08, 0.06), rng.uniform(0.05, 0.28), rng.uniform(0.04, 0.07), rng.uniform(0.04, 0.08)) for _ in range(2)]
        o = plane_grid(f'Paper_{k}', root, m_p, pw, H - 0.03, nx, ny, xf, holes=holes,
                       attrs={'patch': lambda x, z, P=patches: 1.0 if any(abs(x - px) < pw_ / 2 and abs(z - pz) < ph / 2 for px, pz, pw_, ph in P) else 0.0})
        for v in o.data.vertices:   # wrinkles: a soft bulge plus crinkle, in and out of the panel
            n = d * (0.004 * noise.noise(v.co * 18.0 + Vector((k, 0, 0))) + 0.003 * math.sin(math.pi * (v.co.z - 0.012) / (H - 0.03)))
            v.co += n
        o.data.update()
        parts.append(o)
    # the top cap: a low wooden pyramid, soot black, an iron ring on top
    bm = bmesh.new()
    b0, b1, z0, z1 = W / 2 + 0.022, 0.06, H, H + 0.055
    bot = [bm.verts.new((x, y, z0)) for x, y in ((-b0, -b0), (b0, -b0), (b0, b0), (-b0, b0))]
    lip = [bm.verts.new((x, y, z0 + 0.014)) for x, y in ((-b0, -b0), (b0, -b0), (b0, b0), (-b0, b0))]
    top = [bm.verts.new((x, y, z1)) for x, y in ((-b1, -b1), (b1, -b1), (b1, b1), (-b1, b1))]
    bm.faces.new(list(reversed(bot)))
    for A, Bv in ((bot, lip), (lip, top)):
        for j in range(4):
            j2 = (j + 1) % 4
            bm.faces.new((A[j], A[j2], Bv[j2], Bv[j]))
    bm.faces.new(top)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.003, segments=1, affect='EDGES', clamp_overlap=True)
    parts.append(F.finalize_bmesh(bm, 'Cap', root, m_w, grain_axis='X', smooth=False, seed=30))
    parts.append(ring_tube('TopRing', (0, 0, z1 + 0.018), 0.017, 0.0035, m_i, root, axis='Y', n=16, sides=6))
    # hemp rope up to an iron S-hook, a knot near the bottom
    rp = [Vector((0, 0, z1 + 0.032 + 0.80 * i / 12)) + Vector((0.004 * math.sin(i * 1.3), 0.0, 0.0)) for i in range(13)]
    parts.append(rope_tube('Rope', rp, 0.0075, m_r, root))
    parts.append(ring_tube('Knot', (0, 0, z1 + 0.07), 0.009, 0.006, m_r, root, n=12, sides=6))
    s_hook = [Vector((0, 0, z1 + 0.83)), Vector((0.0, 0.012, z1 + 0.85)), Vector((0, 0.0, z1 + 0.87)), Vector((0, -0.012, z1 + 0.885)),
              Vector((0, 0.0, z1 + 0.90)), Vector((0, 0.010, z1 + 0.89))]
    parts.append(qc.tube('SHook', s_hook, [0.004] * 6, m_i, root, sides=8))
    # two crossed sticks under the paper carry the tin oil cup
    for k, ax in enumerate(((1, 0, 0), (0, 1, 0))):
        a, b = Vector(ax) * -(hp + 0.012), Vector(ax) * (hp + 0.012)
        parts.append(qc.tube(f'Cross_{k}', [a + Vector((0, 0, 0.020 + 0.009 * k)), b + Vector((0, 0, 0.020 + 0.009 * k))], [0.0055, 0.0055], m_b, root, sides=8))
    cup = F.make_lathe_bmesh([(0.0, 0.0), (0.030, 0.0), (0.036, 0.004), (0.038, 0.020), (0.035, 0.022), (0.033, 0.006), (0.0, 0.006)], sides=24, seed=3)
    parts.append(F.finalize_bmesh(cup, 'OilCup', root, m_t, grain_axis='Z', smooth=True, seed=31, loc=(0, 0, 0.0335)))
    parts.append(qc.tube('Wick', [(0.0, 0.0, 0.040), (0.010, 0.0, 0.052), (0.018, 0.0, 0.060)], [0.0025, 0.0022, 0.0018], m_r, root, sides=6))
    meta = {'name_zh': '方紙燈籠（油紙、竹木框、錫油盞）', 'size': '0.34 x 0.34 x 1.36 m',
            'origin': 'bottom centre of the lantern at z=0; the S-hook on top (z = 1.36 m) goes on a beam nail',
            'note': '四根木角柱、上下兩圈竹條用麻繩綁；四面泛黃油紙有皺、兩處破角、幾塊補丁；木頂蓋燻黑、鐵環；'
                    '0.8 m 麻繩打一個結接鐵 S 鉤；底下兩根交叉竹條托著錫油盞和燈芯。白天不點，不做發光。'}
    return root, parts, [], meta


# ---------------------------------------------------------------- QN03j rolled bamboo blind
def build_blindroll():
    root = F.make_empty('QN03j_BlindRoll_Root')
    rng = random.Random(77)
    W = 1.80
    m_b = qc.bamboo_mat('M_QN03j_Bamboo')
    N, L = m_b.node_tree.nodes, m_b.node_tree.links   # sun-faded on the window: grey-tan, not honey
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    lk = next(l for l in L if l.to_socket == B.inputs['Base Color'])
    c = F._mix(N, L, 0.55, lk.from_socket, (0.20, 0.17, 0.13))
    L.remove(lk); L.new(c, B.inputs['Base Color'])
    m_r = qb.rope_mat('M_QN03j_Rope')
    m_c = cloth_mat('M_QN03j_Binding', col=(0.16, 0.20, 0.30))
    m_i = iron_mat('M_QN03j_Iron')
    parts = []
    R_out, R_in, turns, st = 0.072, 0.030, 3.0, 0.0034
    zc = R_out                       # the roll's axis height above the origin (the roll's bottom)
    flat_top = zc + 0.24             # flat blind from the roll up to the binding
    # the roll: an Archimedean spiral strip extruded along X, so the ends show the coils
    bm = bmesh.new()
    n_a = int(turns * 36)
    xs = [-W / 2 + W * i / 24 for i in range(25)]
    spiral = []
    for k in range(n_a + 1):
        t = k / n_a
        a = -math.pi / 2 + 2 * math.pi * turns * t
        r = R_in + (R_out - R_in) * t
        spiral.append((r, a))
    rows = []
    for x in xs:
        row_o, row_i = [], []
        for r, a in spiral:
            row_o.append(bm.verts.new((x, r * math.cos(a), zc + r * math.sin(a))))
            row_i.append(bm.verts.new((x, (r - st) * math.cos(a), zc + (r - st) * math.sin(a))))
        rows.append((row_o, row_i))
    for (o0, i0), (o1, i1) in zip(rows, rows[1:]):
        for k in range(n_a):
            bm.faces.new((o0[k], o0[k + 1], o1[k + 1], o1[k]))
            bm.faces.new((i0[k + 1], i0[k], i1[k], i1[k + 1]))
    for side, (oo, ii) in ((0, rows[0]), (1, rows[-1])):
        for k in range(n_a):
            q = (oo[k], ii[k], ii[k + 1], oo[k + 1])
            bm.faces.new(q if side == 0 else tuple(reversed(q)))
    for side in range(2):   # close the spiral strip's two long edges along X
        k = 0 if side == 0 else n_a
        for (o0, i0), (o1, i1) in zip(rows, rows[1:]):
            q = (o0[k], i0[k], i1[k], o1[k])
            bm.faces.new(q if side else tuple(reversed(q)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts.append(F.finalize_bmesh(bm, 'Roll', root, m_b, grain_axis='X', smooth=True, seed=3))
    # the flat blind from the roll's outer end (at its front bottom... the strip leaves the roll at the front) up to the binding:
    # horizontal split-bamboo slats, 4.5 mm pitch, woven on vertical strings
    bm = bmesh.new()
    y0 = -R_out + 0.002
    z = zc + 0.004
    i = 0
    while z < flat_top - 0.004:
        lo = 0.0 if rng.random() > 0.06 else rng.uniform(-0.04, 0.0)   # a few slats a little short or long
        for (cy, cz) in ((y0, z),):
            r = bmesh.ops.create_cube(bm, size=1.0)
            for v in r['verts']:
                v.co = Vector((v.co.x * (W + lo * 2 * rng.choice((-1, 1))), cy + v.co.y * 0.0026, cz + v.co.z * 0.0042))
        z_last = z
        z += 0.0068   # 2.6 mm gaps between the laths: the blind reads as slats, not a board
        i += 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts.append(F.finalize_bmesh(bm, 'Slats', root, m_b, grain_axis='X', smooth=False, seed=5))
    for k in range(13):   # weaving strings down the front and the back of the slats
        x = -W / 2 + 0.06 + (W - 0.12) * k / 12
        for sgn in (-1, 1):
            # a square cord turned 45 degrees: no face of it is parallel to a lath, one corner sunk 0.4 mm into every lath
            bmw = bmesh.new(); bmesh.ops.create_cube(bmw, size=1.0)
            zb, zt = zc + 0.004 - 0.0034, z_last + 0.0034   # both ends in a gap between laths, clear of their faces
            for v in bmw.verts:
                v.co = Vector((v.co.x * 0.0018, v.co.y * 0.0018, v.co.z * (zt - zb)))
            bmesh.ops.rotate(bmw, verts=bmw.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 4, 3, 'Z'))
            parts.append(F.finalize_bmesh(bmw, f'Weave_{k}{sgn}', root, m_r, grain_axis='Z', smooth=False,
                                          loc=(x, y0 + sgn * 0.0022, (zt + zb) / 2)))
    # broken slats sticking out of the roll's ends
    for k in range(5):
        side = rng.choice((-1, 1))
        tt = rng.uniform(0.3, 0.95)   # a point on the spiral strip itself, so the lath comes out of a coil
        a = -math.pi / 2 + 2 * math.pi * turns * tt
        r = R_in + (R_out - R_in) * tt - st / 2
        ln = rng.uniform(0.03, 0.07)
        p0 = Vector((side * (W / 2 - 0.004), r * math.cos(a), zc + r * math.sin(a)))
        p1 = p0 + Vector((side * ln, rng.uniform(-0.01, 0.01), rng.uniform(-0.012, 0.012)))
        parts.append(qc.tube(f'Broken_{k}', [p0, p1], [0.0006, 0.0005], m_b, root, sides=4))
    # top binding of faded blue cloth folded over the top edge, a batten inside it
    parts.append(F.hewn_timber(root, 'Binding', (0.0, y0, flat_top + 0.018), (W + 0.012, 0.012, 0.038), m_c, grain_axis='X', bevel=0.004,
                               wobble=0.0012, seed=7))
    # two hooks above and the two lifting cords: down the front, under the roll, up the back
    for k, x in enumerate((-0.56, 0.56)):
        hook_z = flat_top + 0.12
        parts.append(qc.tube(f'Hook_{k}', [(x, y0, hook_z + 0.03), (x, y0, hook_z), (x, y0 - 0.010, hook_z - 0.008), (x, y0 - 0.014, hook_z + 0.004)],
                             [0.0035] * 4, m_i, root, sides=8))
        # front leg: start at the hook, go straight down to the roll's front, round under, up the back
        front = [Vector((x, -R_out - 0.004, z_)) for z_ in (hook_z - 0.004, flat_top - 0.02, zc + 0.03)]
        path = front + [Vector((x, -(R_out + 0.004) * math.cos(a), zc - (R_out + 0.004) * math.sin(a))) for a in [math.pi * j / 12 for j in range(1, 12)]]
        path += [Vector((x, R_out + 0.004, zc + 0.02)), Vector((x, R_out * 0.5, flat_top - 0.03)), Vector((x, y0 + 0.004, hook_z - 0.006))]
        parts.append(rope_tube(f'Cord_{k}', path, 0.0035, m_r, root))
    meta = {'name_zh': '捲起的竹簾（藍布包邊、麻繩吊）', 'size': '1.84 x 0.13 x 0.47 m',
            'origin': 'bottom centre of the roll at z=0; the two hooks on top (z = 0.43 m) go under a beam or a lintel',
            'note': '細竹篾橫條用麻線編，捲成直徑約 12 公分的捲（兩端看得到一圈圈的捲紋），上面留 24 公分平垂；上緣褪色藍布包邊；'
                    '兩條麻繩從鐵鉤下來繞過捲底吊著；幾根斷篾從捲的兩端翹出來。'}
    return root, parts, [], meta


# ---------------------------------------------------------------- QN03f tea jars and stacks
qc.GLAZES.setdefault('zisha', ((0.090, 0.040, 0.030), (0.170, 0.080, 0.058), (0.250, 0.130, 0.095), (0.20, 0.10, 0.07), 0.48, 0.66, 0.0, 0.0, 0.55))


def _jar(tag, glaze_key, seed, wall, neck, h, cap, flow=None, zh='', note='', size=''):
    root = F.make_empty(f'QN03f_{tag}_Root')
    mat = qc.glaze(f'M_QN03f_{tag}_Glaze', glaze_key, seed, flow=flow)
    if glaze_key == 'brown':   # the three-view's jars are a deep glossy red-brown
        N, L = mat.node_tree.nodes, mat.node_tree.links
        B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
        lk = next(l for l in L if l.to_socket == B.inputs['Base Color'])
        c = F._mix(N, L, 1.0, lk.from_socket, (0.55, 0.40, 0.32), 'MULTIPLY')
        L.remove(lk); L.new(c, B.inputs['Base Color'])
    body, lid = qc.thrown_pot(tag, root, mat, wall, neck, h, cap, phase=seed * 0.37, rib=0.5)
    return root, [body, lid], [], {'name_zh': zh, 'note': note, 'size': size}


def build_jar_a():
    return _jar('Jar_A', 'brown', 11.3,
                [(58, 6), (66, 14), (88, 50), (104, 110), (106, 160), (98, 210), (82, 250), (62, 276), (52, 286)], 44, 292,
                [(1.12, 3), (1.04, 7), (0.66, 10), (0.42, 13), (0.28, 17), (0.32, 24), (0.36, 28), (0.26, 31), (0, 32)],
                flow=((0.36, 0.30, 0.20), 0.262, 0.200, 0.290), zh='褐釉高茶葉罐 A',
                note='高約 0.32 m（含蓋）的褐釉粗陶罐，肩部淡色垂流往下拉、細開片，底足露胎；平蓋帶鈕。', size='0.21 x 0.21 x 0.32 m')


def build_jar_b():
    return _jar('Jar_B', 'brown', 13.9,
                [(62, 6), (70, 14), (92, 46), (104, 96), (104, 150), (96, 200), (80, 236), (60, 262), (50, 272)], 42, 278,
                [(1.12, 3), (1.04, 7), (0.70, 11), (0.44, 15), (0.30, 18), (0.34, 25), (0.38, 29), (0.26, 33), (0, 34)],
                flow=((0.30, 0.24, 0.16), 0.250, 0.170, 0.275), zh='褐釉茶葉罐 B（較矮胖）',
                note='比 A 矮胖、肩較寬，垂流拉得更長、顏色較深；蓋鈕高一點。', size='0.21 x 0.21 x 0.31 m')


def build_tube():
    """A bamboo tea tube: one internode of a thick culm cut below a node, a turned wooden stopper, a cane binding."""
    root = F.make_empty('QN03f_Tube_Root')
    m_b = qc.bamboo_mat('M_QN03f_Tube_Bamboo')
    m_c = qc.bamboo_mat('M_QN03f_Tube_Cane', dark=True)
    m_w = qb.teahouse_wood('M_QN03f_Tube_Stopper', stain=(0.40, 0.27, 0.17))
    R, H = 0.040, 0.300
    prof = [(0.0, 0.0), (R - 0.002, 0.0), (R, 0.004), (R + 0.0025, 0.012), (R, 0.020), (R * 0.985, 0.08), (R * 0.98, 0.20),
            (R * 0.99, 0.270), (R + 0.002, 0.284), (R, 0.292), (R, H), (R - 0.004, H), (R - 0.004, 0.024), (0.0, 0.024)]
    bm = F.make_lathe_bmesh(prof, sides=28, wobble_amp=0.0006, seed=8)
    o = F.finalize_bmesh(bm, 'Culm', root, m_b, grain_axis='Z', smooth=True, seed=81)
    parts = [o]
    st = F.make_lathe_bmesh([(0.0, H - 0.030), (R - 0.0045, H - 0.030), (R - 0.0045, H + 0.004), (R + 0.003, H + 0.006), (R + 0.003, H + 0.020),
                             (R - 0.004, H + 0.028), (0.012, H + 0.030), (0.012, H + 0.040), (0.0, H + 0.042)], sides=24, wobble_amp=0.0004, seed=9)
    parts.append(F.finalize_bmesh(st, 'Stopper', root, m_w, grain_axis='Z', smooth=True, seed=82, wear_fn=0.6))
    for j in range(3):
        parts.append(ring_tube(f'Cane_{j}', (0, 0, 0.215 + j * 0.006), R * 0.98 + 0.0018, 0.0022, m_c, root, n=28, sides=5))
    return root, parts, [], {'name_zh': '竹茶筒（木塞）', 'size': '0.09 x 0.09 x 0.34 m',
                             'note': '一節粗竹，底下留竹節當底，上端近口處一個竹節環；車木木塞；腰上纏三圈深色藤。'}


def build_basket():
    """A small lidded tea basket woven of bamboo strips (the Wicker005 scan on a turned body), two bamboo hoops, a
    lid with a cane loop handle."""
    root = F.make_empty('QN03f_Basket_Root')
    m_k = wicker_mat('M_QN03f_Basket_Wicker', 'Wicker005', tile=0.16, tint=(1.0, 0.95, 0.85))
    m_b = qc.bamboo_mat('M_QN03f_Basket_Hoop')
    m_c = qc.bamboo_mat('M_QN03f_Basket_Cane', dark=True)
    body = F.make_lathe_bmesh([(0.0, 0.0), (0.058, 0.0), (0.064, 0.008), (0.070, 0.060), (0.071, 0.105), (0.067, 0.110),
                               (0.064, 0.106), (0.064, 0.012), (0.0, 0.010)], sides=40, wobble_amp=0.0012, seed=5)
    parts = [F.finalize_bmesh(body, 'Body', root, m_k, grain_axis='Z', smooth=True, seed=91)]
    lid = F.make_lathe_bmesh([(0.0, 0.142), (0.030, 0.140), (0.060, 0.130), (0.075, 0.118), (0.076, 0.100), (0.072, 0.098), (0.071, 0.114),
                              (0.058, 0.124), (0.028, 0.133), (0.0, 0.135)], sides=40, wobble_amp=0.001, seed=6)
    parts.append(F.finalize_bmesh(lid, 'Lid', root, m_k, grain_axis='Z', smooth=True, seed=92))
    for j, (z, r) in enumerate(((0.012, 0.066), (0.102, 0.0775))):
        parts.append(ring_tube(f'Hoop_{j}', (0, 0, z), r, 0.0035, m_b, root, n=40, sides=6))
    arc = [Vector((0.022 * math.cos(math.pi * i / 10), 0.0, 0.140 + 0.020 * math.sin(math.pi * i / 10))) for i in range(11)]
    parts.append(qc.tube('Loop', arc, [0.003] * 11, m_c, root, sides=6))
    return root, parts, [], {'name_zh': '竹編小茶簍（有蓋）', 'size': '0.16 x 0.16 x 0.16 m',
                             'note': '竹篾編的圓筒小簍，口和底各一道竹圈，有蓋，蓋頂一個藤圈提手；編紋是 Wicker005 掃描。'}


def cone_bowl(tag, root, mat, R=56.0, H=52.0, Rf=22.0, phase=0.0, chip=None):
    """A flared tea bowl (mm) whose straight conical wall lets them nest: foot ring, cone, rounded rim, 3.2 mm wall."""
    t = 3.2
    out = [(0, 2.5), (Rf - 4, 2.5), (Rf - 3.5, 0), (Rf, 0), (Rf + 0.6, 5), (Rf + 2, 7)]
    wall = [(Rf + 2 + (R - Rf - 2) * s_, 7 + (H - 9) * s_) for s_ in (i / 8 for i in range(1, 9))]
    rim = [(R + 0.4, H - 1.0), (R - 0.4, H), (R - t + 0.6, H - 0.4), (R - t, H - 1.8)]
    inner = [(max(r - t * 1.25, 0.5), z) for r, z in reversed(wall) if 9 < z < H - 3]
    prof = C.densify_profile(out + wall + rim + inner + [(Rf - 1, 8.5), (0, 8.5)], max_step_mm=4.0)
    o = C.revolve(f'{tag}_Bowl', prof, root, mat, phase=phase, handthrown=True, mouth_z=H, foot_cutoff_mm=6.5,
                  rib_amp_mm=0.25, chip_angle=chip[0] if chip else None, chip_z_mm=H if chip else None)
    if chip:
        a0, depth = chip
        gc = o.data.attributes['glaze_chip'].data
        for v in o.data.vertices:
            a = math.atan2(v.co.y, v.co.x)
            da = abs(math.atan2(math.sin(a - a0), math.cos(a - a0)))
            if da < 0.22 and v.co.z > (H - depth - 2) * MM:
                k = (1 - da / 0.22) ** 1.3
                v.co.z = min(v.co.z, (H - depth * k) * MM + (v.co.z - H * MM) * 0.3)
                gc[v.index].value = max(gc[v.index].value, min(1.0, k * 1.6))
        o.data.update()
    return o


def build_bowlstack():
    """Eight coarse pale tea bowls nested in a stack, each turned a little, the top one chipped."""
    root = F.make_empty('QN03f_BowlStack_Root')
    rng = random.Random(29)
    parts = []
    for i in range(8):
        key = 'cream' if i % 3 else 'celadon'
        mat = qc.glaze(f'M_QN03f_Stack_{i}', key, 20.0 + i * 1.3)
        chip = (math.radians(rng.uniform(0, 360)), 7.0) if i == 7 else None
        o = cone_bowl(f'Stack_{i}', root, mat, phase=i * 0.9, chip=chip)
        # 11.5 mm a bowl: the foot clears the floor below by 3 mm, the cone walls stand ~5 mm apart
        o.location = (rng.uniform(-0.0008, 0.0008), rng.uniform(-0.0008, 0.0008), i * 0.0115)
        o.rotation_euler = (0, 0, rng.uniform(0, 6.28))
        parts.append(o)
    return root, parts, [], {'name_zh': '茶碗疊（八只）', 'size': '0.11 x 0.11 x 0.13 m',
                             'note': '八只粗胎米白／青釉茶碗疊在一起，每只轉個角度，最上面一只口沿缺角。'}


def build_saucerstack():
    root = F.make_empty('QN03f_SaucerStack_Root')
    rng = random.Random(31)
    parts = []
    for i in range(7):
        mat = qc.glaze(f'M_QN03f_Saucer_{i}', 'cream' if i % 2 else 'celadon', 40.0 + i)
        prof = [(0, 2), (34, 2), (35, 0), (39, 0), (40, 3), (52, 6), (60, 12), (63, 14.5), (61, 15.5), (57, 13), (46, 8.5), (36, 6.5), (0, 6.5)]
        o = C.revolve(f'Saucer_{i}', C.densify_profile(prof, max_step_mm=4.0), root, mat, phase=i * 0.7, handthrown=True,
                      mouth_z=15.5, foot_cutoff_mm=3.0, rib_amp_mm=0.15)
        o.location = (rng.uniform(-0.0012, 0.0012), rng.uniform(-0.0012, 0.0012), i * 0.0080)
        o.rotation_euler = (0, 0, rng.uniform(0, 6.28))
        parts.append(o)
    return root, parts, [], {'name_zh': '小碟疊（七只）', 'size': '0.13 x 0.13 x 0.07 m', 'note': '七只淺碟疊起來，米白和青釉相間。'}


# ---------------------------------------------------------------- QN03n gongfu set
def build_gongfu():
    root = F.make_empty('QN03n_Gongfu_Root')
    rng = random.Random(61)
    parts = []
    BL, BW, BT = 0.60, 0.35, 0.050
    # the tea board: one thick old slab, a shallow tray sunk in its top, drain grooves cut along it, tea-stained
    m_w = qb.teahouse_wood('M_QN03n_Board', stain=(0.40, 0.27, 0.17), burnished=True,
                           rings=[(-0.17, 0.06, 0.042, 0.005, 0.9), (0.05, 0.07, 0.036, 0.004, 0.7), (0.14, -0.05, 0.028, 0.004, 0.8),
                                  (-0.04, -0.09, 0.022, 0.003, 0.6)])
    cuts = [((-0.25, y), (0.25, y), 0.0035) for y in (-0.105, -0.075, -0.045, -0.015, 0.015)]
    board = qb.slab('Board', root, m_w, (BL, BW, BT), (0.0, 0.0, BT / 2), grain='X', round_r=0.014, step=0.012, seed=3, cuts=cuts,
                    dip=0.0045, wear_fn=lambda co: 0.6 if abs(co.x) > 0.27 or abs(co.y) > 0.15 else 0.2)
    parts.append(board)
    top = BT - 0.0045 * 0.6
    # the small purple-clay pot (unglazed zisha), back left
    mz = qc.glaze('M_QN03n_Zisha', 'zisha', 70.1)
    body, lid = qc.thrown_pot('Pot', root, mz, [(26, 4), (32, 8), (44, 20), (50, 36), (48, 52), (40, 64), (30, 70), (24, 73)], 20, 77,
                              [(1.12, 2.5), (1.04, 5), (0.60, 7), (0.34, 9), (0.24, 11), (0.28, 16), (0.31, 19), (0.22, 21), (0, 21)],
                              phase=1.4, rib=0.0, foot_cutoff=0.0)
    pot_c = Vector((-0.19, 0.075, top))
    sp = qc.bezier((-0.044, 0, 0.028), (-0.060, 0, 0.030), (-0.066, 0, 0.046), (-0.078, 0, 0.060), n=10)
    spout = qc.tube('Pot_Spout', sp, [0.008 - 0.004 * i / 10 for i in range(11)], mz, root, sides=12)
    hd = qc.tube('Pot_Handle', qc.bezier((0.044, 0, 0.056), (0.078, 0, 0.066), (0.082, 0, 0.026), (0.044, 0, 0.022), n=14), [0.0048] * 15, mz, root, sides=10)
    for o in (body, lid, spout, hd):
        o.location = Vector(o.location) + pot_c
        parts.append(o)
    # the gaiwan: saucer, bowl, lid, in the middle at the back
    mc = qc.glaze('M_QN03n_Gaiwan', 'cream', 71.3)
    gw = Vector((-0.02, 0.07, top))
    sau = C.revolve('Gaiwan_Saucer', C.densify_profile([(0, 2), (26, 2), (27, 0), (31, 0), (32, 3), (44, 6), (52, 11), (54, 13), (52, 14), (48, 11.5),
                                                        (36, 7), (28, 6), (0, 6)], max_step_mm=4.0),
                    root, mc, phase=0.3, handthrown=True, mouth_z=14, foot_cutoff_mm=3.0, rib_amp_mm=0.1)
    sau.location = gw
    bwl = qc.bowl('Gaiwan', root, mc, 92, 52, 34, phase=0.8)
    bwl.location = gw + Vector((0, 0, 0.0062))
    lid_g = C.revolve('Gaiwan_Lid', C.densify_profile([(0, 30), (8, 29), (9, 26), (14, 25), (30, 20), (42, 12), (44, 9), (42, 8.5), (40, 10.5),
                                                       (28, 17.5), (13, 22.5), (8, 23), (7, 26), (0, 26.5)], max_step_mm=3.5),
                      root, mc, phase=1.1, handthrown=False, mouth_z=0.0, is_lid=True)
    lid_g.location = gw + Vector((0, 0, 0.0062 + 0.044))
    parts += [sau, bwl, lid_g]
    # the fairness pitcher, back right: open brown clay jug with a pinched spout and an ear handle
    mp = qc.glaze('M_QN03n_Pitcher', 'zisha', 72.7)
    pc = Vector((0.15, 0.07, top))
    pit = C.revolve('Pitcher', C.densify_profile([(0, 2.5), (30, 2.5), (31, 0), (35, 0), (37, 6), (42, 25), (43, 50), (41, 66), (42, 72), (43, 74),
                                                  (40.5, 74.5), (39, 70), (39, 50), (38, 25), (33, 7), (0, 6)], max_step_mm=4.0),
                    root, mp, phase=2.1, handthrown=True, mouth_z=74.5, foot_cutoff_mm=0.0, rib_amp_mm=0.0)
    for v in pit.data.vertices:   # pinch a spout out of the rim toward -X
        a = math.atan2(v.co.y, v.co.x)
        da = abs(math.atan2(math.sin(a - math.pi), math.cos(a - math.pi)))
        if da < 0.55 and v.co.z > 0.050:
            k = (1 - da / 0.55) ** 2 * ((v.co.z - 0.050) / 0.025) ** 1.5
            v.co.x -= 0.012 * k
            v.co.z += 0.004 * k
    pit.data.update()
    pit.location = pc
    ph = qc.tube('Pitcher_Handle', qc.bezier((0.040, 0, 0.060), (0.066, 0, 0.062), (0.066, 0, 0.022), (0.040, 0, 0.020), n=14), [0.0055] * 15,
                 mp, root, sides=10)
    ph.location = pc
    parts += [pit, ph]
    # six tiny cups in a row at the front, two pale crackle, four brown clay, the third one chipped
    for i in range(6):
        key = 'cream' if i < 2 else 'zisha'
        m = qc.glaze(f'M_QN03n_Cup_{i}', key, 73.0 + i)
        chip = (math.radians(rng.uniform(200, 340)), 5.0) if i == 3 else None
        o = qc.bowl(f'Cup_{i}', root, m, 56, 40, 26, phase=i * 0.8, chip=chip)
        o.location = Vector((-0.20 + 0.068 * i, -0.075 + rng.uniform(-0.006, 0.006), top))
        o.rotation_euler = (0, 0, rng.uniform(0, 6.28))
        parts.append(o)
    # the bamboo scoop lying at the right front: half a split culm, a tapering handle
    m_b = qc.bamboo_mat('M_QN03n_Scoop')
    bm = bmesh.new()
    n_l, n_a = 14, 10
    rows = []
    for i in range(n_l + 1):
        u = i / n_l
        x = -0.07 + 0.14 * u
        r = 0.016 if u < 0.55 else 0.016 * (1 - (u - 0.55) / 0.45 * 0.65)
        span = math.pi if u < 0.55 else math.pi * (1 - (u - 0.55) / 0.45 * 0.6)
        ring_o, ring_i = [], []
        for j in range(n_a + 1):
            a = -span / 2 + span * j / n_a
            ring_o.append(bm.verts.new((x, r * math.sin(a), r - r * math.cos(a))))
            ring_i.append(bm.verts.new((x, (r - 0.002) * math.sin(a), r - (r - 0.002) * math.cos(a) + 0.0006)))
        rows.append((ring_o, ring_i))
    for (o0, i0), (o1, i1) in zip(rows, rows[1:]):
        for j in range(n_a):
            bm.faces.new((o0[j + 1], o0[j], o1[j], o1[j + 1]))
            bm.faces.new((i0[j], i0[j + 1], i1[j + 1], i1[j]))
        for j in (0, n_a):
            q = (o0[j], i0[j], i1[j], o1[j])
            bm.faces.new(q if j == 0 else tuple(reversed(q)))
    for k, (oo, ii) in enumerate((rows[0], rows[-1])):
        for j in range(n_a):
            q = (oo[j], oo[j + 1], ii[j + 1], ii[j])
            bm.faces.new(q if k == 0 else tuple(reversed(q)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sc = F.finalize_bmesh(bm, 'Scoop', root, m_b, grain_axis='X', smooth=True, seed=66,
                          loc=(0.21, -0.03, top + 0.0003), rot=(0, 0, math.radians(68)))
    parts.append(sc)
    meta = {'name_zh': '功夫茶具（舊木茶盤）', 'size': '0.60 x 0.35 x 0.13 m',
            'origin': 'bottom centre of the tea board at z=0 (on a counter or a table top)',
            'note': '一塊 0.60 × 0.35 m 的厚舊木茶盤，盤面微凹、五道排水淺槽、幾圈茶漬，沒有銅格；後排小紫砂壺、米白開片蓋碗、'
                    '紫砂公道杯，前排六個小杯（兩個米白、四個紫砂，第四個缺口），右邊一支竹茶則。'}
    return root, parts, [], meta


# ---------------------------------------------------------------- QN03g wall peg rail and the big sieve
def fibre_mat(name, col=(0.47, 0.315, 0.165)):
    """Palm fibre for the coir rain cape: the downloaded thatch scan (ThatchedRoof001A) when there, else the rope scan,
    both read along each strand's GrainUV, toned to weathered brown."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    asset = 'ThatchedRoof001A' if _have('ThatchedRoof001A') else 'Rope001'
    fb = S.pbr(N, L, asset, S.uv_vec(N, L, 'GrainUV', scale=(0.6, 2.5), swap=True))
    lum = N.new('ShaderNodeRGBToBW'); L.new(fb['Color'], lum.inputs[0])
    lo, hi = ((0.28, 0.50) if asset == 'ThatchedRoof001A' else (0.1, 0.9))
    c = F._mix(N, L, 1.0, F._ramp(N, L, lum.outputs[0], [(lo, (0.18, 0.17, 0.16)), (hi, (1.55, 1.45, 1.32))]), col, 'MULTIPLY')
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.03
    c = F._mix(N, L, 0.8, c, F._ramp(N, L, ao.outputs['AO'], [(0.2, (0.30, 0.27, 0.24)), (0.9, (1, 1, 1))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = 0.9
    h = F._mask(N, L, S.to_fac(N, L, fb['Displacement']), 0.35, 0.74) if asset == 'ThatchedRoof001A' else S.to_fac(N, L, fb['Displacement'])
    L.new(F._bump(N, L, h, strength=0.8, dist=0.002), B.inputs['Normal'])
    return m


def fringe_tier(name, root, mat, cx, ztop, width, length, depth, rng, n=70, curve=0.0, y0=-0.02, frame=None, edge=0.0):
    """One tier of a coir cape as ONE sheet: a 3 cm band along the top (flat against the cape's spine at y = y0), below it
    the sheet is slit into n strands that bow out from the wall (depth), sway and end ragged. Neighbouring strands share
    no faces (no z-fighting) and the tier is one piece hanging from its band. GrainUV runs down each strand."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('GrainUV')
    band = 0.03
    xs = [cx - width / 2 + width * k / n for k in range(n + 1)]
    top = [bm.verts.new((x, y0, ztop)) for x in xs]
    mid = [bm.verts.new((x, y0 - 0.002, ztop - band)) for x in xs]
    for k in range(n):   # the band
        f = bm.faces.new((top[k], top[k + 1], mid[k + 1], mid[k]))
        for lp, uv in zip(f.loops, ((k / n, 0), ((k + 1) / n, 0), ((k + 1) / n, band), (k / n, band))):
            lp[uvl].uv = (uv[0] * width / 0.8, uv[1] / 0.8)
    seg = 5
    for k in range(n):   # the strands, each starting on the band's lower edge (shared vertices), slit from its neighbours
        u = (k + 0.5) / n
        if frame:   # a backing sheet bows as the front sheet does at the same x
            u = ((xs[k] + xs[k + 1]) / 2 - (frame[0] - frame[1] / 2)) / frame[1]
        ln = (length - band) * rng.uniform(0.70, 1.15)
        bow = depth * (edge + (1.0 - edge) * math.sin(math.pi * u))   # edge > 0: the ends bow out too (a collar round the shoulders)
        sway = rng.uniform(-1, 1)
        jitter_y = 0.0 if frame else 0.006 * (k % 3)   # neighbouring strands in three layers 6 mm apart (a backing sheet: one layer)
        if frame:
            sway = 0.0
        rows = [(mid[k], mid[k + 1])]
        for s_ in range(1, seg + 1):
            t = s_ / seg
            ta = ln * t / (length - band)   # how far down the tier, the same for every strand at one height: layers never cross
            y = y0 - 0.002 - bow * ta ** 0.8 - (jitter_y + (0.0 if frame else 0.003)) * min(1.0, 4 * ta) - 0.01 * ta * ta
            z = ztop - band - ln * t
            dx = 0.006 * max(0.0, t - 0.25) ** 2 * sway + curve   # no sway up top, where neighbouring strands are still close * t * (u - 0.5) + 0.06 * t * (u - 0.5)
            shrink = (xs[k + 1] - xs[k]) * 0.5 * (0.04 + 0.30 * t * t)   # wide down most of the strand, a frayed tip
            rows.append((bm.verts.new((xs[k] + shrink + dx, y, z)), bm.verts.new((xs[k + 1] - shrink + dx, y - (0.0 if frame else 0.0015), z))))
        u0 = rng.random()
        for s_, ((a0, a1), (b0, b1)) in enumerate(zip(rows, rows[1:])):
            f = bm.faces.new((a0, a1, b1, b0))
            for lp, uv in zip(f.loops, ((0, s_ / seg), (1, s_ / seg), (1, (s_ + 1) / seg), (0, (s_ + 1) / seg))):
                lp[uvl].uv = (u0 + uv[0] * 0.05, (band + uv[1] * ln) / 0.8)
    o = F.finalize_bmesh(bm, name, root, mat, grain_axis='Z', smooth=True, keep_existing_uv=True)
    return o


def uv_small(o, f):
    """Tag every face of o to get f (linear) of its usual share of the baked atlas (see build_qn_items_export.py)."""
    at = o.data.attributes.new('uv_small', 'FLOAT', 'FACE')
    at.data.foreach_set('value', [f] * len(o.data.polygons))
    return o


def coir_cape(root, m_f, m_in, m_r, x0, rz, tip, rng):
    """A palm-fibre (coir) rain cape hung from a peg, after the three-view: a rope ring on a loop over the peg, a tie under
    the ring, an open front, and four tiers of fibre tufts that flare out like a bell, ragged at each tier's edge.

    The body is a half-bell shell (its back on the wall plane y = -0.02) in dark fibre, so what shows between tufts is a
    woven body, not the wall. Each tuft is a 2-6 cm strip of fibre in three strands: rooted on the shell, it leans out as
    it hangs (slope p) and its three strands part and end ragged. Tufts in a row take one of three slopes in turn (10, 16,
    21 degrees), so neighbours are never parallel (no z-fighting) and every root is on the shell (nothing floats); the row
    below starts behind the row above. A few lean out further (29 degrees), never two side by side, to break the silhouette."""
    parts = []
    yb = -0.02
    ztop, H = rz - 0.15, 0.78
    axis = lambda z: Vector((x0, yb, z))

    def frame(sv, z):   # shell point at s in [-1, 1] (0 = front centre, +-1 = against the wall), height z
        v = max(0.0, min(1.0, (ztop - z) / H))
        hw = 0.07 + 0.15 * (1.0 - math.exp(-v / 0.12))   # smooth shoulders (no kink for a tuft's root to straddle)
        dp = 0.032 + 0.09 * (1.0 - math.exp(-v / 0.15))
        th = sv * math.pi / 2
        return Vector((x0 + hw * math.sin(th), yb - dp * math.cos(th), z))

    def normal(sv, z):
        e = 1e-3
        n = (frame(sv + e, z) - frame(sv - e, z)).cross(frame(sv, z + e) - frame(sv, z - e))
        n.normalize()
        return n if n.dot(frame(sv, z) - axis(z)) > 0 else -n

    def face_out(f):
        f.normal_update()
        c = f.calc_center_median()
        if f.normal.dot(c - axis(c.z)) < 0:
            f.normal_flip()

    # the body
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('GrainUV')
    NS, NZ = 36, 32   # rows closer together at the shoulders, where the bell turns: the faces must follow the curve the tufts root on
    grid = [[bm.verts.new(frame(-0.98 + 1.96 * i / NS, ztop + 0.01 - (H + 0.01) * (j / NZ) ** 1.5)) for i in range(NS + 1)] for j in range(NZ + 1)]
    for j in range(NZ):
        for i in range(NS):
            f = bm.faces.new((grid[j][i], grid[j + 1][i], grid[j + 1][i + 1], grid[j][i + 1]))
            face_out(f)
            for lp in f.loops:
                lp[uvl].uv = ((ztop - lp.vert.co.z) / 0.8, (lp.vert.co.x - x0) / 0.8 + 0.3)
    parts.append(uv_small(qc.link('Cape_Body', bm, m_in, root, recalc=False), 0.5))

    # the tufts
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('GrainUV')

    def quad(a0, a1, b0, b1, ta, tb, ua, ub):
        f = bm.faces.new((a0, a1, b1, b0))
        face_out(f)
        for lp in f.loops:
            vv = lp.vert
            lp[uvl].uv = ((tb if vv in (b0, b1) else ta) / 0.8, ub if vv in (a1, b1) else ua)

    NQ = 5   # strands a tuft
    arcs = {}

    def arc_at(z):   # the body's girth (front half, wall to wall) at height z
        key = round(z, 3)
        if key not in arcs:
            arcs[key] = sum((frame(-0.97 + 1.94 * (k + 1) / 40, z) - frame(-0.97 + 1.94 * k / 40, z)).length for k in range(40))
        return arcs[key]

    def tuft(sc, half, z0, L, p):
        """half: half the tuft's width at its root, in s. Down the tuft its width in s shrinks as the body widens, so a tuft
        keeps its real width (2-5 cm) instead of spreading into a palm leaf over the shoulders."""
        sway = rng.uniform(-0.25, 0.25) * half
        u0 = rng.random()
        a0 = arc_at(z0)
        g = lambda t: a0 / arc_at(z0 - L * t)

        def pt(sv, t):
            a = abs(sv)   # ease into the body's edge instead of a hard clamp, which would fold strips onto one line
            if a > 0.94:
                sv = math.copysign(0.94 + 0.045 * (1.0 - math.exp(-(a - 0.94) / 0.045)), sv)
            z = z0 - L * t
            return frame(sv, z) + normal(sv, z) * (p * L * t + 0.08 * L * t * t)   # leans out, curling a little more at the end

        # the shared body of the tuft: five strands side by side down to t = 0.6
        ts = (0.0, 0.1, 0.2, 0.3, 0.45, 0.6)   # short segments: over the shoulders a long straight one would cut into the row behind
        rows = []
        for t in ts:
            hw = half * (1.0 - 0.15 * t) * g(t)
            c = sc + sway * t * t * g(t)
            rows.append([bm.verts.new(pt(c - hw + 2 * hw * q / NQ, t)) for q in range(NQ + 1)])
        us = [u0 + 0.05 * q for q in range(NQ + 1)]
        for r in range(len(ts) - 1):
            for q in range(NQ):
                quad(rows[r][q], rows[r][q + 1], rows[r + 1][q], rows[r + 1][q + 1], L * ts[r], L * ts[r + 1], us[q], us[q + 1])
        # then each strand parts from the others and ends ragged
        fan = rng.uniform(0.15, 0.4)   # one fan for the whole tuft: its strands part in order and never cross
        for q in range(NQ):
            ln = rng.uniform(0.85, 1.15)
            prev, tp = (rows[-1][q], rows[-1][q + 1]), 0.6
            for t in (0.7, 0.8, 0.9, 1.0):
                k = (t - 0.6) / 0.4
                tt = 0.6 + (t - 0.6) * ln
                hwt = half * 0.91 * g(tt)
                l0 = sc + sway * 0.36 * g(tt) - hwt + 2 * hwt * q / NQ
                l1 = l0 + 2 * hwt / NQ
                spread = (q - (NQ - 1) / 2) * fan * hwt / ((NQ - 1) / 2)
                shrink = (l1 - l0) * 0.4 * k
                sh = spread * k + sway * g(tt) * (tt * tt - 0.36)
                cur = (bm.verts.new(pt(l0 + shrink + sh, tt)), bm.verts.new(pt(l1 - shrink + sh, tt)))
                quad(prev[0], prev[1], cur[0], cur[1], L * tp, L * tt, us[q], us[q + 1])
                prev, tp = cur, tt

    # tiers: (top, length, rows). The shoulder tier has three rows, each starting behind the one above: the tufts keep their
    # width, and the rows below fill in where the shoulders widen.
    tiers = [(rz - 0.14, 0.30, 3), (rz - 0.36, 0.25, 2), (rz - 0.54, 0.25, 2), (rz - 0.72, 0.22, 2)]
    shifts = (0.0, 0.5, 0.25)
    slopes = (0.18, 0.28, 0.38)   # 10, 16, 21 degrees: neighbours at least 5 degrees apart
    for zt, ln, nrows in tiers:
        for row in range(nrows):   # rows 6 cm apart, each shifted along
            z0 = zt - 0.06 * row
            n = max(14, int(arc_at(z0) / 0.024))
            step = 1.94 / n
            for k in range(n):
                sc = -0.97 + step * (k + 0.5 + shifts[row])
                if abs(sc) < 0.045 or abs(sc) + step * 0.85 > 0.99:   # the open front; nothing past the body's edge
                    continue
                p = 0.55 if (k % 6 == 1 and rng.random() < 0.6) else slopes[k % 3]   # strays, never side by side
                L = (ln - 0.03 * row) * rng.uniform(0.93, 1.07) * (1.08 if abs(sc) > 0.7 else 1.0)   # a tier ends in one ragged edge
                tuft(sc, step * 0.85, z0, L, p)
    parts.append(uv_small(qc.link('Cape_Tufts', bm, m_f, root, recalc=False), 0.5))

    # the rope ring the cape hangs by, the loop over the peg, and the tie under the ring
    rc = Vector((x0, -0.064, rz - 0.115))
    parts.append(ring_tube('Cape_Ring', rc, 0.048, 0.011, m_r, root, axis='Y', n=28, sides=10))
    for side in (-1, 1):
        parts.append(rope_tube(f'Cape_Loop_{side + 1}', [rc + Vector((side * 0.014, 0.0, 0.046)), Vector((x0 + side * 0.012, -0.085, rz - 0.03)),
                                                      tip + Vector((side * 0.010, 0.0, 0.012)), tip + Vector((side * 0.002, 0.0, 0.016))],
                               0.005, m_r, root))
    zf = rz - 0.20
    ft = frame(0.0, zf) + normal(0.0, zf) * 0.004
    parts.append(rope_tube('Cape_Tie', [ft + Vector((-0.03, 0.0, 0.012)), ft + Vector((-0.012, -0.004, 0.0)), ft + Vector((0.012, -0.004, 0.0)),
                                        ft + Vector((0.03, 0.0, 0.012))], 0.003, m_r, root))
    for side in (-1, 1):
        parts.append(rope_tube(f'Cape_TieEnd_{side + 1}', [ft + Vector((side * 0.004, -0.004, 0.0)), ft + Vector((side * 0.010, -0.006, -0.04)),
                                                            ft + Vector((side * 0.006, -0.007, -0.08))], 0.0026, m_r, root))
    return parts


def build_pegrail():
    root = F.make_empty('QN03g_PegRail_Root')
    rng = random.Random(53)
    parts = []
    W = 1.60
    rz = 1.70   # the rail's height: the origin is on the floor under the rail's centre, the back of the rail on y = 0
    m_w = qb.teahouse_wood('M_QN03g_Rail', stain=(0.50, 0.38, 0.27))
    m_i = iron_mat('M_QN03g_Iron')
    parts.append(F.hewn_timber(root, 'Rail', (0.0, -0.020, rz), (W, 0.040, 0.075), m_w, grain_axis='X', bevel=0.006, wobble=0.0015, seed=3))
    for k, x in enumerate((-0.70, 0.70)):
        parts.append(qb.nail_head(f'Spike_{k}', root, m_i, (x, -0.040, rz), (0, -1, 0), r=0.008, h=0.004, seed=5 + k))
    pegs = [-0.62, -0.10, 0.32, 0.56, 0.74]
    for k, x in enumerate(pegs):
        pg = F.make_lathe_bmesh([(0.0, 0.0), (0.013, 0.0), (0.014, 0.05), (0.012, 0.095), (0.016, 0.105), (0.0, 0.11)], sides=12,
                                wobble_amp=0.0005, seed=10 + k)
        bmesh.ops.rotate(pg, verts=pg.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2 + 0.25, 3, 'X'))
        parts.append(F.finalize_bmesh(pg, f'Peg_{k}', root, m_w, grain_axis='Y', smooth=True, seed=20 + k, loc=(x, -0.038, rz - 0.005),
                                      wear_fn=0.7))
    def peg_axis(x, along=0.085):   # a point on a peg's axis, `along` metres out from the rail face
        return Vector((x, -0.038 - along * math.cos(0.25), rz - 0.005 + along * math.sin(0.25)))
    peg_tip = lambda x: peg_axis(x) + Vector((0, 0, 0.004))
    # 1) the coir rain cape on the first peg (see coir_cape): a rope ring over the peg, a dark woven body, four tiers of fibre tufts
    m_f = fibre_mat('M_QN03g_Coir')
    m_in = fibre_mat('M_QN03g_CoirInner', col=(0.11, 0.07, 0.04))
    m_r = qb.rope_mat('M_QN03g_Rope')
    parts += coir_cape(root, m_f, m_in, m_r, pegs[0], rz, peg_axis(pegs[0]), rng)
    # 2) the conical bamboo rain hat on the second peg, hanging flat against the wall by its chin cord
    m_h = wicker_mat('M_QN03g_Hat', 'Wicker013', tile=0.22, tint=(1.0, 0.95, 0.85), val=1.15)
    x1 = pegs[1]
    R, Hh = 0.27, 0.14
    hat = F.make_lathe_bmesh([(0.0, Hh + 0.012), (0.020, Hh), (0.12, Hh * 0.55), (0.24, Hh * 0.16), (R, 0.0), (R + 0.004, -0.004),
                              (R - 0.004, -0.006), (0.24, Hh * 0.16 - 0.006), (0.12, Hh * 0.55 - 0.006), (0.020, Hh - 0.006), (0.0, Hh + 0.004)],
                             sides=48, wobble_amp=0.002, seed=31)
    bmesh.ops.rotate(hat, verts=hat.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'X'))   # crown out from the wall (-Y)
    hat_c = Vector((x1, -0.03, rz - 0.07 - R))
    o_hat = F.finalize_bmesh(hat, 'Hat', root, m_h, grain_axis='Z', smooth=True, seed=32, loc=hat_c)
    for v in o_hat.data.vertices:   # the lathe's z went to -y: push it so the rim rests on the wall plane
        pass
    parts.append(o_hat)
    cord = [peg_tip(x1), hat_c + Vector((-0.10, -0.04, 0.16)), hat_c + Vector((-0.12, -0.05, -0.05)), hat_c + Vector((-0.02, -0.06, -0.20)),
            hat_c + Vector((0.04, -0.05, -0.24))]
    parts.append(rope_tube('Hat_Cord', cord, 0.0028, m_r, root))
    # 3) the deep tea-picking basket on the third peg by its rope strap
    m_k = wicker_mat('M_QN03g_Basket', 'Wicker005', tile=0.18, tint=(1.0, 0.95, 0.85))
    x2 = pegs[2]
    bk_c = Vector((x2, -0.15, rz - 0.42))
    bkt = F.make_lathe_bmesh([(0.0, 0.004), (0.085, 0.004), (0.092, 0.014), (0.105, 0.12), (0.120, 0.26), (0.124, 0.28), (0.118, 0.282),
                              (0.114, 0.262), (0.099, 0.12), (0.086, 0.014), (0.0, 0.012)], sides=40, wobble_amp=0.0018, seed=41)
    parts.append(F.finalize_bmesh(bkt, 'Basket', root, m_k, grain_axis='Z', smooth=True, seed=42, loc=bk_c))
    m_hb = qc.bamboo_mat('M_QN03g_BasketHoop')
    for j, (z, r) in enumerate(((0.012, 0.094), (0.276, 0.126))):
        parts.append(ring_tube(f'Basket_Hoop_{j}', bk_c + Vector((0, 0, z)), r, 0.0045, m_hb, root, n=40, sides=6))
    strap = [bk_c + Vector((-0.115, 0.0, 0.25)), bk_c + Vector((-0.10, 0.03, 0.34)), peg_tip(x2) + Vector((-0.012, 0.0, 0.01)),
             peg_tip(x2) + Vector((0.012, 0.0, 0.01)), bk_c + Vector((0.10, 0.03, 0.34)), bk_c + Vector((0.115, 0.0, 0.25))]
    parts.append(rope_tube('Basket_Strap', strap, 0.0065, m_r, root))
    # 4) a coil of hemp rope over the fourth peg: loops hanging in a bunch
    x3 = pegs[3]
    for j in range(7):
        rr = 0.105 + 0.007 * j
        top = peg_tip(x3) + Vector((rng.uniform(-0.004, 0.004), 0.009 * (j - 3), 0.004))
        yaw = math.radians(12.0 * (j - 3))   # each loop in its own plane, fanned round the peg
        loop = []
        for i in range(25):
            lx, lz = rr * 0.55 * math.sin(math.pi * 2 * i / 24), -rr * (1 - math.cos(math.pi * 2 * i / 24))
            loop.append(top + Vector((lx * math.cos(yaw), lx * math.sin(yaw), lz)))
        parts.append(rope_tube(f'Coil_{j}', loop, 0.0095, m_r, root))
    parts.append(rope_tube('Coil_Tie', [peg_tip(x3) + Vector((-0.02, -0.01, -0.04)), peg_tip(x3) + Vector((0.0, -0.022, -0.05)),
                                        peg_tip(x3) + Vector((0.02, -0.01, -0.04))], 0.006, m_r, root))
    # 5) a small cloth bag on the fifth peg, tied at the neck
    m_c = cloth_mat('M_QN03g_Bag', col=(0.40, 0.34, 0.25))
    x4 = pegs[4]
    bag_c = Vector((x4, -0.10, rz - 0.30))
    bag = F.make_lathe_bmesh([(0.0, 0.0), (0.050, 0.006), (0.075, 0.040), (0.082, 0.100), (0.070, 0.160), (0.040, 0.205), (0.018, 0.225),
                              (0.022, 0.250), (0.030, 0.272), (0.0, 0.280)], sides=28, wobble_amp=0.012, wobble_freq=7.0, seed=51)
    for v in bag.verts:   # gathered folds above and below the tie
        a = math.atan2(v.co.y, v.co.x)
        k = max(0.0, 1 - abs(v.co.z - 0.228) / 0.07)
        f = 1 + 0.25 * k * math.sin(9 * a)
        v.co.x *= f; v.co.y *= f
    for v in bag.verts:   # flatten against the wall a little and sag
        v.co.y *= 0.65
    parts.append(F.finalize_bmesh(bag, 'Bag', root, m_c, grain_axis='Z', smooth=True, seed=52, loc=bag_c))
    parts.append(ring_tube('Bag_Tie', bag_c + Vector((0, 0, 0.228)), 0.020, 0.004, m_r, root, n=16, sides=6))
    parts.append(rope_tube('Bag_Loop', [bag_c + Vector((-0.012, 0.0, 0.232)), peg_tip(x4) + Vector((-0.01, 0.0, 0.01)),
                                        peg_tip(x4) + Vector((0.01, 0.0, 0.01)), bag_c + Vector((0.012, 0.0, 0.232))], 0.0035, m_r, root))
    meta = {'origin_axis': 'origin under the rail centre; the coir cape on the first peg hangs a little past the rail end at -X',
            'name_zh': '牆上木釘排（蓑衣、斗笠、茶簍、麻繩、布袋）', 'size': '1.60 x 0.30 x 1.12 m (hanging 0.67-1.78 m above the floor)',
            'origin': 'bottom of the lowest hanging thing (the cape hem) at z=0, under the rail centre; the rail is 0.90 m above it, its back on y = 0 against the wall (in the tea house the origin is 0.80 m above the floor)',
            'note': '1.6 m 木橫條兩根大鐵釘釘在牆上，五根斜上的木釘；由左到右掛：棕櫚蓑衣（四層披片）、竹編斗笠（下巴繩掛在釘上）、'
                    '深竹茶簍（麻繩背帶）、一捆麻繩、一個綁口的舊布袋。'}
    return root, parts, [], meta


def build_sieve():
    """The big round flat bamboo winnowing tray (0.8 m), hung by its rim on a nail: woven floor (Wicker013), a rim of two
    bamboo hoops bound with cane, a cross brace on the back."""
    root = F.make_empty('QN03g_Sieve_Root')
    R = 0.40
    m_k = wicker_mat('M_QN03g_Sieve_Weave', 'Wicker013', tile=0.30, tint=(1.0, 0.95, 0.85), val=1.15)
    m_b = qc.bamboo_mat('M_QN03g_SieveHoop')
    m_c = qc.bamboo_mat('M_QN03g_SieveCane', dark=True)
    m_i = iron_mat('M_QN03g_SieveNail')
    parts = []
    # built lying flat (the dish up +Z), then stood up against the wall (dish toward -Y)
    dish = F.make_lathe_bmesh([(0.0, 0.010), (0.20, 0.012), (0.34, 0.020), (R - 0.01, 0.034), (R - 0.01, 0.030), (0.34, 0.014), (0.20, 0.006),
                               (0.0, 0.004)], sides=64, wobble_amp=0.002, seed=61)
    parts.append(F.finalize_bmesh(dish, 'Dish', root, m_k, grain_axis='X', smooth=True, seed=62))
    for j, z in enumerate((0.030, 0.042)):
        parts.append(ring_tube(f'Hoop_{j}', (0, 0, z), R - 0.004 + 0.002 * j, 0.0065, m_b, root, n=72, sides=7))
    for k in range(10):
        a = 2 * math.pi * k / 10
        c = Vector(((R - 0.002) * math.cos(a), (R - 0.002) * math.sin(a), 0.036))
        t = Vector((-math.sin(a), math.cos(a), 0))
        nrm = Vector((math.cos(a), math.sin(a), 0))
        for j in range(3):
            pts = [c + t * (j * 0.006 - 0.006) + nrm * 0.011 * math.cos(math.pi * i / 6) + Vector((0, 0, 0.016 * math.sin(math.pi * i / 6)))
                   for i in range(-6, 7)]
            parts.append(qc.tube(f'Bind_{k}{j}', pts, [0.0018] * len(pts), m_c, root, sides=5))
    for k, ang in enumerate((0.0, math.pi / 2)):   # the cross brace under the floor
        d = Vector((math.cos(ang), math.sin(ang), 0))
        parts.append(qc.tube(f'Brace_{k}', [d * -(R - 0.03) + Vector((0, 0, 0.0)), d * (R - 0.03) + Vector((0, 0, 0.0))],
                             [0.006, 0.006], m_b, root, sides=7))
    stand = Matrix.Translation((0, -0.06, R + 0.004)) @ Matrix.Rotation(math.pi / 2, 4, "X")
    for o in parts:
        o.matrix_world = stand @ o.matrix_world
    parts.append(qc.tube('Nail', [(0.0, 0.0, 2 * R + 0.0115), (0.0, -0.112, 2 * R + 0.0115), (0.0, -0.118, 2 * R + 0.0195)], [0.004, 0.0035, 0.0035],
                         m_i, root, sides=8))
    meta = {'name_zh': '大竹匾（掛牆）', 'size': '0.82 x 0.10 x 0.91 m',
            'origin': 'bottom centre of the tray at z=0 against the wall (its back on y ~ 0); hung from its rim on a nail',
            'note': '直徑 0.8 m 的淺竹匾，盤面是 Wicker013 編紋，口沿兩道竹圈用藤條綁十處，背面一個十字竹撐；掛在一根鐵釘上。'}
    return root, parts, [], meta


# ---------------------------------------------------------------- QN03m iron and tin kettles
def build_kettle_iron():
    root = F.make_empty('QN03m_Kettle_Iron_Root')
    fe = cast_iron_mat('M_QN03m_Iron', soot_top=0.07, scale_at=(-0.140, 0.062))
    fe_lid = cast_iron_mat('M_QN03m_IronLid', polish_above=0.245)
    wall = [(96, 4), (112, 12), (140, 42), (151, 76), (146, 108), (124, 134), (96, 148), (76, 153)]
    body, lid = qc.thrown_pot('KI', root, fe, wall, 64, 158,
                              [(1.10, 3), (1.05, 6), (0.80, 9), (0.50, 12), (0.24, 14), (0.20, 18), (0.30, 22), (0.26, 26), (0, 27)],
                              phase=0.6, rib=0.0, foot_cutoff=0.0)
    lid.data.materials[0] = fe_lid
    parts = [body, lid]
    sp = qc.bezier((-0.140, 0, 0.060), (-0.165, 0, 0.066), (-0.178, 0, 0.084), (-0.190, 0, 0.098), n=10)
    parts.append(qc.tube('Spout', sp, [0.020 - 0.010 * i / 10 for i in range(11)], fe, root, sides=14))
    for k, sx in enumerate((-1, 1)):   # two lug ears on the shoulder at +-Y, a loose iron ring bail through them
        c = Vector((0, sx * 0.112, 0.140))
        parts.append(ring_tube(f'Lug_{k}', c + Vector((0, sx * 0.006, 0.016)), 0.016, 0.0055, fe_lid, root, axis='X', n=16, sides=8))
    bail = [Vector((0.0, 0.118 * math.cos(t), 0.170 + 0.105 * math.sin(t))) for t in (math.pi * i / 30 for i in range(31))]
    parts.append(qc.tube('Bail', bail, [0.0058] * 31, fe_lid, root, sides=10))
    meta = {'origin_axis': 'origin on the body axis (bottom centre); the spout reaches out to -X', 'name_zh': '矮胖鑄鐵燒水壺',
            'size': '0.34 x 0.30 x 0.28 m',
            'note': '寬扁的鑄鐵壺，粗砂面、短嘴，肩上兩個耳環掛一根鐵環提樑；全身燻黑、下半更黑，耳和提樑被手磨出鐵色。'}
    return root, parts, [], meta


def build_kettle_tin():
    root = F.make_empty('QN03m_Kettle_Tin_Root')
    tn = tin_mat('M_QN03m_Tin', soot_top=0.13, r_body=0.135, tip=(-0.235, 0.0, 0.180), steam_ring=(0.066, 0.202),
                 handled=[((0.0, 0.10, 0.18), 0.035), ((0.0, -0.10, 0.18), 0.035)])
    tn_lid = tin_mat('M_QN03m_TinLid', handled=[((0.0, 0.0, 0.016), 0.045)])
    m_w = qb.teahouse_wood('M_QN03m_TinKnob', stain=(0.42, 0.27, 0.16), burnished=True)
    m_b = qc.bamboo_mat('M_QN03m_TinBail')
    m_c = qc.bamboo_mat('M_QN03m_TinCane', dark=True)
    wall = [(82, 4), (100, 12), (124, 48), (130, 96), (122, 146), (102, 176), (78, 194), (64, 200)]
    body, lid = qc.thrown_pot('KT', root, tn, wall, 56, 204,
                              [(1.10, 3), (1.05, 6), (0.86, 10), (0.60, 14), (0.32, 17), (0.16, 19), (0, 20)],
                              phase=0.9, rib=0.0, foot_cutoff=0.0)
    lid.data.materials[0] = tn_lid
    for c_, r_, d_ in (((0.05, -0.11, 0.10), 0.035, 0.006), ((-0.08, 0.06, 0.15), 0.030, 0.005)):
        dent(body, c_, r_, d_)
    parts = [body, lid]
    kb = F.make_lathe_bmesh([(0.0, 0.0), (0.010, 0.0), (0.012, 0.008), (0.022, 0.016), (0.024, 0.026), (0.016, 0.034), (0.0, 0.036)],
                            sides=18, wobble_amp=0.0005, seed=4)
    parts.append(F.finalize_bmesh(kb, 'Knob', root, m_w, grain_axis='Z', smooth=True, seed=11, loc=(0, 0, 0.204 + 0.018), wear_fn=0.8))
    # a gooseneck spout from low on the belly
    sp = qc.bezier((-0.118, 0, 0.055), (-0.185, 0, 0.060), (-0.170, 0, 0.165), (-0.235, 0, 0.180), n=18)
    parts.append(qc.tube('Spout', sp, [0.016 - 0.010 * i / 18 for i in range(19)], tn, root, sides=14))
    for k, sx in enumerate((-1, 1)):   # hinge lugs riveted at +-Y, a bamboo bail wrapped in cane
        c = Vector((0, sx * 0.098, 0.182))
        parts.append(qc.tube(f'Lug_{k}', [c + Vector((0, -sx * 0.004, -0.012)), c + Vector((0, sx * 0.004, 0.006)), c + Vector((0, sx * 0.004, 0.028))],
                             [0.0065, 0.006, 0.005], tn_lid, root, sides=10))
    bail = [Vector((0.0, 0.102 * math.cos(t), 0.212 + 0.150 * math.sin(t))) for t in (math.pi * i / 30 for i in range(31))]
    parts.append(qc.tube('Bail', bail, [0.0075] * 31, m_b, root, sides=10))
    for k in range(9):
        i0 = 4 + k * 3
        seg = bail[i0 - 1:i0 + 2]
        parts.append(qc.tube(f'Wrap_{k}', seg, [0.0090] * len(seg), m_c, root, sides=10))
    meta = {'origin_axis': 'origin on the body axis (bottom centre); the gooseneck spout reaches out to -X', 'name_zh': '圓肚錫燒水壺（竹提樑）',
            'size': '0.36 x 0.26 x 0.37 m',
            'note': '圓肚錫壺，鵝頸長嘴從腹下伸出、身上兩處凹痕；木鈕蓋；竹提樑纏九道藤；下半截燻黑往上漸淡，錫面灰暗有手摸的亮處。'}
    return root, parts, [], meta


# ---------------------------------------------------------------- QN03f cloth-covered jar and tin canisters
def build_jar_cloth():
    root = F.make_empty('QN03f_Jar_Cloth_Root')
    mat = qc.glaze('M_QN03f_Jar_Cloth_Glaze', 'celadon', 17.9)
    N, L = mat.node_tree.nodes, mat.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    lk = next(l for l in L if l.to_socket == B.inputs['Base Color'])
    c = F._mix(N, L, 0.55, lk.from_socket, (0.13, 0.135, 0.11))   # the three-view's jar is a muddy grey-green, not jade
    L.remove(lk); L.new(c, B.inputs['Base Color'])
    m_c = cloth_mat('M_QN03f_Jar_Cloth_Cloth', col=(0.44, 0.36, 0.25))
    m_r = qb.rope_mat('M_QN03f_Jar_Cloth_String')
    wall = [(62, 6), (74, 14), (104, 56), (118, 100), (112, 140), (90, 168), (70, 180), (62, 186)]
    wall = C.densify_profile(wall, max_step_mm=6.0)
    foot = wall[0][0]
    out = [(0, 3), (foot - 6, 3), (foot - 5, 0), (foot - 1, 0), (foot + 1, 2), *wall[1:]]
    rim = [(66, 190), (70, 196), (68, 201), (62, 202), (56, 198), (54, 188), (58, 178)]
    inner = [(r - 5, z) for r, z in reversed(wall) if 12 < z < 172]
    body = C.revolve('Jar_Cloth_Body', C.densify_profile(out + rim + inner + [(foot - 7, 10), (0, 10)], max_step_mm=6.0), root, mat,
                     phase=0.9, handthrown=True, mouth_z=202, foot_cutoff_mm=12.0, rib_amp_mm=0.5)
    parts = [body]
    # the cloth: a dome over the mouth, gathered at the neck by the string, a skirt falling in folds to the shoulder
    rng = random.Random(7)
    prof = [(0.002, 0.216), (0.030, 0.214), (0.056, 0.208), (0.075, 0.198), (0.0705, 0.188), (0.073, 0.180), (0.095, 0.170), (0.116, 0.152),
            (0.124, 0.141)]
    bm = F.make_lathe_bmesh(prof, sides=48, wobble_amp=0.0, seed=7)
    for v in bm.verts:
        r = math.hypot(v.co.x, v.co.y)
        if r > 0.07:   # folds and an uneven hem below the string
            a = math.atan2(v.co.y, v.co.x)
            f = 0.006 * math.sin(7 * a + 0.7) + 0.004 * math.sin(11 * a + 2.1)
            v.co.x += math.cos(a) * f
            v.co.y += math.sin(a) * f
            if v.co.z < 0.15:
                v.co.z += 0.022 * (0.5 + 0.5 * math.sin(3 * a + 1.3)) + 0.008 * math.sin(9 * a)
    res = bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=-0.0025)
    parts.append(F.finalize_bmesh(bm, 'Cloth', root, m_c, grain_axis='Z', smooth=True, seed=72))
    for j in range(2):
        parts.append(ring_tube(f'String_{j}', (0, 0, 0.184 + j * 0.004), 0.0768, 0.0022, m_r, root, n=40, sides=5))
    parts.append(rope_tube('String_End', [(0.073, -0.018, 0.184), (0.084, -0.032, 0.170), (0.090, -0.042, 0.140)], 0.0022, m_r, root))
    return root, parts, [], {'name_zh': '青釉矮罐（布蒙口、麻線綁）', 'size': '0.24 x 0.24 x 0.22 m',
                             'note': '矮胖青灰釉罐，口上蒙一塊粗布、麻線綁兩圈，布邊垂到肩上一褶一褶，線頭垂下來。'}


def _tin(tag, R, H, seed, dents):
    root = F.make_empty(f'QN03f_{tag}_Root')
    m = tin_mat(f'M_QN03f_{tag}_Tin')
    prof = [(0.0, 0.0), (R - 0.003, 0.0), (R, 0.003), (R, H - 0.030), (R - 0.006, H - 0.020), (R - 0.006, H - 0.004), (0.0, H - 0.004)]
    prof = [(r, z) for (r, z) in C.densify_profile([(r * 1000, z * 1000) for r, z in prof], max_step_mm=6.0)]
    prof = [(r / 1000, z / 1000) for r, z in prof]
    bm = F.make_lathe_bmesh(prof, sides=64, wobble_amp=0.0004, seed=seed)
    body = F.finalize_bmesh(bm, 'Body', root, m, grain_axis='Z', smooth=True, seed=seed)
    lid = F.make_lathe_bmesh([(0.0, H + 0.012), (R - 0.010, H + 0.012), (R - 0.004, H + 0.008), (R + 0.002, H + 0.002), (R + 0.002, H - 0.026),
                              (R - 0.001, H - 0.027), (R - 0.0035, H - 0.024), (R - 0.0035, H + 0.006), (0.0, H + 0.008)], sides=64, wobble_amp=0.0004, seed=seed + 1)
    o_lid = F.finalize_bmesh(lid, 'Lid', root, m, grain_axis='Z', smooth=True, seed=seed + 1)
    for c_, r_, d_ in dents:
        dent(body, c_, r_, d_)
    return root, [body, o_lid], [], {}


def build_tin_a():
    root, parts, det, _ = _tin('Tin_A', 0.056, 0.190, 3, [((0.03, -0.05, 0.08), 0.03, 0.006), ((-0.05, 0.02, 0.14), 0.025, 0.004)])
    return root, parts, det, {'name_zh': '錫茶葉罐 A', 'size': '0.12 x 0.12 x 0.20 m',
                              'note': '直筒錫罐、套蓋，灰暗錫面有兩處撞凹和手摸的亮處。'}


def build_tin_b():
    root, parts, det, _ = _tin('Tin_B', 0.050, 0.205, 7, [((-0.04, -0.035, 0.11), 0.028, 0.007)])
    return root, parts, det, {'name_zh': '錫茶葉罐 B（較細高）', 'size': '0.11 x 0.11 x 0.22 m',
                              'note': '比 A 細高，一處深一點的凹痕。'}


ITEMS = {
    'TeaShelf': build_teashelf,
    'Counter': build_counter,
    'Vat': build_vat,
    'Bucket': build_bucket,
    'Kettle_Copper': build_kettle_copper,
    'PriceBoard': build_priceboard,
    'HangLamp': build_hanglamp,
    'BlindRoll': build_blindroll,
    'Jar_A': build_jar_a, 'Jar_B': build_jar_b, 'Jar_Cloth': build_jar_cloth, 'Tin_A': build_tin_a, 'Tin_B': build_tin_b,
    'Tube': build_tube, 'Basket': build_basket, 'BowlStack': build_bowlstack, 'SaucerStack': build_saucerstack,
    'Gongfu': build_gongfu,
    'PegRail': build_pegrail, 'Sieve': build_sieve,
    'Kettle_Iron': build_kettle_iron, 'Kettle_Tin': build_kettle_tin,
}


# hanging pieces are modelled where they hang; their origin goes to their lowest point (validate_qn: LOD0 starts at z = 0),
# and the room puts them that much higher (the meta's 'hang_z_m' says how far the hook or rail is above the origin)
SNAP = ('PegRail', 'BlindRoll', 'PriceBoard')


def clean(o):
    """Lathed parts start and end on the axis with a ring of coincident vertices, and a few strips collapse to zero
    height: merge what coincides and dissolve what has no area (validate_qn's mesh QA fails on both)."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-10], context='FACES')
    bm.to_mesh(o.data); bm.free()
    o.data.update()


def build(item):
    root, parts, det, meta = ITEMS[item]()
    for o in parts + det:
        if o.type == 'MESH':
            clean(o)
    if item in SNAP:
        bpy.context.view_layer.update()
        z0 = min((o.matrix_world @ v.co).z for o in parts for v in o.data.vertices)
        root.location.z -= z0
        meta['snap_note'] = f'origin moved {z0:+.3f} m to the lowest point'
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
