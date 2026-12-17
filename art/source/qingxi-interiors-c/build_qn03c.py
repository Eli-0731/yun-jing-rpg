"""QN03c 茶屋茶具 10 件：茶壺 3、茶碗 4（D 有缺口）、茶盤 2、大銅水壺 1。
對照 art/references/QN03c/teaset-three-view-cand-3.png 與 prompt.txt。

  blender -b --factory-startup -P art/source/qingxi-interiors-c/build_qn03c.py -- --lineup <round>   (十件排一排，存 blend/QN03c_Lineup.blend)
  build(<item>) 在目前場景建好那一件（原點底部中心 z = 0、正面 -Y），回傳 (root, main_objs, detail_objs, meta)。

陶器沿用藥罐的拉坯做法（qn_ceramic.revolve：毫米剖面、手拉坯細紋、露胎底足、口沿磨損、垂流與開片釉），
壺嘴、壺把、提樑是掃掠管（tube）。圓竹盤的盤底是真的一上一下編的竹篾，方木盤沿用 QN03b 的舊木。
"""
from pathlib import Path
import math
import random
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, noise

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import qn_furn as F         # noqa: E402
import qn_ceramic as C      # noqa: E402
import qn_scan as S         # noqa: E402

BLEND_DIR = HERE / 'blend'
MM = 0.001


# ---------------------------------------------------------------- materials
GLAZES = {   # glaze_dark, glaze_mid, glaze_light, clay, rough_lo, rough_hi, crackle, drip, speck
    'brown':   ((0.045, 0.019, 0.007), (0.125, 0.055, 0.018), (0.30, 0.24, 0.14), (0.42, 0.34, 0.24), 0.16, 0.40, 0.25, 0.85, 0.40),
    'celadon': ((0.090, 0.110, 0.080), (0.185, 0.215, 0.160), (0.300, 0.320, 0.250), (0.38, 0.31, 0.22), 0.18, 0.40, 0.70, 0.45, 0.40),
    'black':   ((0.014, 0.011, 0.009), (0.040, 0.028, 0.018), (0.140, 0.090, 0.045), (0.42, 0.34, 0.24), 0.14, 0.36, 0.0, 0.55, 0.45),
    'cream':   ((0.300, 0.265, 0.200), (0.470, 0.430, 0.350), (0.580, 0.545, 0.460), (0.40, 0.33, 0.24), 0.24, 0.48, 0.85, 0.25, 0.55),
    'tea':     ((0.120, 0.070, 0.030), (0.300, 0.220, 0.130), (0.520, 0.460, 0.360), (0.40, 0.33, 0.24), 0.22, 0.46, 0.35, 0.80, 0.50),
}


def glaze(name, key, seed, flow=None):
    """flow = (colour, z_from, z_to, z_top): a second, paler (or darker) glaze poured over the top that runs down from
    z_from in uneven fingers as far as z_to (object metres), as on the three-view's brown teapot."""
    d, m, l, c, r0, r1, cr, dr, sp = GLAZES[key]
    mat = C.make_ceramic_material(name, d, m, l, c, r0, r1, crackle=cr, drip_strength=dr, speck_strength=sp, seed_off=seed)
    if flow:
        col, z_from, z_to, z_top = flow
        N, L = mat.node_tree.nodes, mat.node_tree.links
        B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
        link_ = next(l for l in L if l.to_socket == B.inputs['Base Color'])
        base = link_.from_socket
        tc = N.new('ShaderNodeTexCoord').outputs['Object']
        sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc, sep.inputs['Vector'])
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (95.0, 95.0, 2.0)
        mp.inputs['Location'].default_value = (seed, seed * 0.7, 0.0)
        L.new(tc, mp.inputs['Vector'])
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.0; nz.inputs['Detail'].default_value = 3.0
        L.new(mp.outputs['Vector'], nz.inputs['Vector'])
        finger = F._mask(N, L, nz.outputs['Fac'], 0.42, 0.66)
        edge = F._mth(N, L, 'SUBTRACT', z_from, F._mth(N, L, 'MULTIPLY', finger, z_from - z_to))
        fl = F._mask(N, L, F._mth(N, L, 'SUBTRACT', sep.outputs['Z'], edge), -0.0015, 0.0025)
        fl = F._mth(N, L, 'MULTIPLY', fl, F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, sep.outputs['Z'], z_top, z_top + 0.004)))
        thick = F._nz(N, L, 40.0, detail=4, rough=0.6)
        fc = F._mix(N, L, 0.45, col, F._ramp(N, L, thick, [(0.3, (0.75, 0.75, 0.75)), (0.7, (1.1, 1.08, 1.04))]), 'MULTIPLY')
        out = F._mix(N, L, F._mth(N, L, 'MULTIPLY', fl, 0.92), base, fc)
        L.remove(link_)
        L.new(out, B.inputs['Base Color'])
    # Keep the kiln colours; the CC0 ceramic surface contributes variation,
    # gloss and shallow relief, never the red hue of the original tile.
    N,L = mat.node_tree.nodes,mat.node_tree.links
    B = next(n for n in N if n.type=='BSDF_PRINCIPLED')
    tile = .38 if 'QN04c' in name else .18
    pbr = S.pbr(N,L,'GlazedTerracotta001',S.box_vec(N,L,tile,(seed*.31,seed*.19,seed*.07)),box=True)
    bw = N.new('ShaderNodeRGBToBW')
    L.new(pbr['Color'],bw.inputs[0])
    lum = bw.outputs[0]
    factor = F._ramp(N,L,lum,[(.036,(.55,.49,.43)),(.112,(.91,.90,.86)),(.245,(1.33,1.29,1.21))])
    col = B.inputs['Base Color'].links[0].from_socket
    toned = F._mix(N,L,.69,col,factor,'MULTIPLY')
    if key in ('green','celadon','greyg'):
        toned = F._mix(N,L,1.,toned,(.62,.81,.68),'MULTIPLY')
    elif key not in ('cream',):
        toned = F._mix(N,L,1.,toned,(.79,.74,.73),'MULTIPLY')
    L.new(toned,B.inputs['Base Color'])
    rough = B.inputs['Roughness'].links[0].from_socket
    L.new(F._mix(N,L,.12,rough,pbr['Roughness']),B.inputs['Roughness'])
    normal = B.inputs['Normal'].links[0].from_socket
    L.new(F._bump(N,L,pbr['Displacement'],.32,.00065,normal=normal),B.inputs['Normal'])
    return mat


def copper_mat(name='M_QN03c_Copper', soot_top=0.11):
    """Scanned dirty old copper (Metal047B, box-projected) with hammer dents, a matt soot coat on the lower body up to
    soot_top."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    tc = N.new('ShaderNodeTexCoord').outputs['Object']
    cu = S.pbr(N, L, 'Metal047B', S.box_vec(N, L, 0.30), box=True, blend=0.3,
               keys=('Color', 'Roughness', 'Metalness', 'Displacement'))
    vor = N.new('ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 55.0
    vor.feature = 'SMOOTH_F1'
    L.new(tc, vor.inputs['Vector'])
    c = S.huesat(N, L, cu['Color'], hue=0.49, sat=1.25, val=1.55)   # the scan is a dull brown; the three-view's kettle is warm copper
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc, sep.inputs['Vector'])
    blot = F._nz(N, L, 26.0, detail=6, rough=0.68)
    soot = F._mth(N, L, 'SUBTRACT', 1.0, F._mask(N, L, F._mth(N, L, 'ADD', sep.outputs['Z'],
                                                             F._mth(N, L, 'MULTIPLY', F._mth(N, L, 'SUBTRACT', blot, 0.5), 0.16)),
                                                   soot_top - 0.05, soot_top + 0.03))
    c = F._mix(N, L, F._mth(N, L, 'MULTIPLY', soot, 0.92), c, (0.035, 0.030, 0.027))
    L.new(c, B.inputs['Base Color'])
    keep = F._mth(N, L, 'SUBTRACT', 1.0, F._mth(N, L, 'MULTIPLY', soot, 0.85))
    L.new(F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, cu['Metalness']), keep), B.inputs['Metallic'])
    r_scan = F._mth(N, L, 'ADD', 0.30, F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, cu['Roughness']), 0.35))
    L.new(F._mth(N, L, 'ADD', F._mth(N, L, 'MULTIPLY', r_scan, F._mth(N, L, 'SUBTRACT', 1.0, soot)),
                 F._mth(N, L, 'MULTIPLY', soot, 0.88)), B.inputs['Roughness'])
    hgt = F._mth(N, L, 'ADD', vor.outputs['Distance'], F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, cu['Displacement']), 0.5))
    L.new(F._bump(N, L, hgt, strength=0.55, dist=0.002), B.inputs['Normal'])   # hammer dents + the scan's pitting
    return m


def bamboo_mat(name='M_QN03c_Bamboo', dark=False):
    """Scanned old bamboo (Bamboo002C) along GrainUV at its real size (2.6 m a tile), the culm running down each strip,
    hoop and handle; the cane (lashings and wraps) is the same scan darkened."""
    m = bpy.data.materials.new(name)
    N, L, B = F._nodes(m)
    bb = S.pbr(N, L, 'Bamboo002C', S.uv_vec(N, L, 'GrainUV', scale=(0.31, 0.31), swap=True))
    n1 = F._nz(N, L, 12.0, detail=5, rough=0.6)
    c = S.huesat(N, L, bb['Color'], hue=0.45, sat=1.15, val=0.95) if not dark else S.huesat(N, L, bb['Color'], hue=0.44, sat=1.1, val=0.50)
    c = F._mix(N, L, 1.0, c, (1.0, 0.74, 0.42), 'MULTIPLY')   # the olive scan to the three-view's honey-brown aged bamboo
    c = F._mix(N, L, 0.25, c, F._ramp(N, L, n1, [(0.3, (0.80, 0.78, 0.74)), (0.7, (1.0, 1.0, 1.0))]), 'MULTIPLY')
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 0.01
    c = F._mix(N, L, 0.6, c, F._ramp(N, L, ao.outputs['AO'], [(0.3, (0.45, 0.42, 0.38)), (0.9, (1, 1, 1))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    L.new(F._mth(N, L, 'ADD', 0.45, F._mth(N, L, 'MULTIPLY', S.to_fac(N, L, bb['Roughness']), 0.30)), B.inputs['Roughness'])
    L.new(F._bump(N, L, S.to_fac(N, L, bb['Displacement']), strength=0.35, dist=0.0008), B.inputs['Normal'])
    return m


# ---------------------------------------------------------------- geometry
def link(name, bm, mat, parent, attrs=None, smooth=True, recalc=True):
    me = bpy.data.meshes.new(name)
    if recalc:   # thin, tilted pieces built with explicit winding pass recalc=False (the heuristic can turn them inside out)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    me.materials.append(mat)
    n = len(me.vertices)
    for k in ('unglazed', 'rim_wear', 'glaze_chip'):
        v = (attrs or {}).get(k, 0.0)
        C.set_attr(me, k, [float(v(me.vertices[i].co)) if callable(v) else float(v) for i in range(n)])
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    return o


def tube(name, pts, radii, mat, parent, sides=12, attrs=None, cap=True):
    """Sweep a circle (radius per point) along pts (metres) with parallel-transport frames; closed ends."""
    pts = [Vector(p) for p in pts]
    bm = bmesh.new()
    t0 = (pts[1] - pts[0]).normalized()
    u = t0.orthogonal().normalized()
    rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        u = (u - t * u.dot(t)).normalized()
        v = t.cross(u)
        r = radii[i]
        rings.append([bm.verts.new(p + (u * math.cos(2 * math.pi * j / sides) + v * math.sin(2 * math.pi * j / sides)) * r)
                      for j in range(sides)])
    # GrainUV along the sweep (metres / 0.8, as F.assign_grain_uv), u = length, v = round the girth; random start
    uvl = bm.loops.layers.uv.new('GrainUV')
    rng = random.Random(name)
    u0, v0 = rng.random(), rng.random()
    acc = [0.0]
    for p0, p1 in zip(pts, pts[1:]):
        acc.append(acc[-1] + (p1 - p0).length)
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        for j in range(sides):
            j2 = (j + 1) % sides
            f = bm.faces.new((a[j], a[j2], b[j2], b[j]))
            for lp, (ii, jj) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                lp[uvl].uv = (u0 + acc[ii] / 0.8, v0 + 2 * math.pi * radii[ii] * jj / sides / 0.8)
    if cap:
        for ring, rev, p, ii in ((rings[0], True, pts[0], 0), (rings[-1], False, pts[-1], len(pts) - 1)):
            c = bm.verts.new(p)
            for j in range(sides):
                j2 = (j + 1) % sides
                f = bm.faces.new((c, ring[j2], ring[j]) if rev else (c, ring[j], ring[j2]))
                for lp in f.loops:
                    lp[uvl].uv = (u0 + acc[ii] / 0.8, v0)
    return link(name, bm, mat, parent, attrs)


def bezier(p0, p1, p2, p3, n=16):
    p0, p1, p2, p3 = map(Vector, (p0, p1, p2, p3))
    return [p0 * (1 - t) ** 3 + p1 * 3 * t * (1 - t) ** 2 + p2 * 3 * t * t * (1 - t) + p3 * t ** 3 for t in (i / n for i in range(n + 1))]


def r_at(wall, z):
    """Outside radius (mm) of a wall profile at height z (mm)."""
    for (r0, z0), (r1, z1) in zip(wall, wall[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / max(z1 - z0, 1e-6)
    return wall[-1][0]


def thrown_pot(tag, root, mat, wall, neck, h, cap, phase=0.3, foot_cutoff=12.0, rib=0.35, chip=None):
    """Body + seated lid, the pharmacy-jar construction scaled for teapots and the kettle (all in mm)."""
    wall = C.densify_profile(wall, max_step_mm=5.0)
    foot = wall[0][0]
    outside = [(0, 3), (foot - 6, 3), (foot - 5, 0), (foot - 1, 0), (foot + 1, 2), *wall[1:]]
    lip = neck + 3.5
    rim = [(neck, h - 6), (neck + 2.5, h - 4.5), (lip, h - 2), (lip - 0.7, h - 0.5),
           (neck + 0.4, h), (neck - 2.2, h - 0.5), (neck - 3.5, h - 2), (neck - 3.5, h - 8)]
    inner = [(r - 4, z) for r, z in reversed(wall) if 10 < z < h - 9]
    body = C.revolve(f'{tag}_Body', outside + rim + inner + [(foot - 6, 10), (0, 10)], root, mat, phase=phase,
                     handthrown=True, mouth_z=h, foot_cutoff_mm=foot_cutoff, rib_amp_mm=rib,
                     chip_angle=chip[0] if chip else None, chip_z_mm=chip[1] if chip else None)
    plug = neck - 5.5
    under = [(0, 2), (plug - 3, 2), (plug - 3, -4), (plug - 2, -6), (plug - 0.8, -6),
             (plug, -5), (plug, 0.7), (neck + 0.4, 0.0), (lip + 1, 0.8), (lip + 2.5, 1.6)]
    lid = C.revolve(f'{tag}_Lid', under + [(f * neck, z) for f, z in cap], root, mat, phase=phase * 1.7,
                    handthrown=False, mouth_z=0.0, is_lid=True)
    lid.location.z = h * MM
    return body, lid


def bowl(tag, root, mat, D, H, foot_d, phase, chip=None):
    """A small thrown tea bowl (mm): foot ring, flaring wall, rounded rim, inner well; chip = (angle, depth mm)."""
    R, Rf = D / 2, foot_d / 2
    t = 3.2
    out = [(0, 2.5), (Rf - 4, 2.5), (Rf - 3.5, 0), (Rf, 0), (Rf + 0.6, 5.5), (Rf + 2, 7)]
    wall = [(Rf + 2 + (R - Rf - 2) * math.sin(s * math.pi / 2) ** 0.65, 7 + (H - 9) * s) for s in (i / 10 for i in range(1, 11))]   # round belly, near-upright lip
    rim = [(R + 0.4, H - 1.2), (R - 0.6, H), (R - t + 0.6, H - 0.4), (R - t, H - 1.8)]
    inner = [(max(r - t, 0.5), z) for r, z in reversed(wall) if z < H - 3 and z > 9]
    prof = C.densify_profile(out + wall + rim + inner + [(Rf - 2, 8.5), (0, 8.5)], max_step_mm=4.0)
    o = C.revolve(f'{tag}_Bowl', prof, root, mat, phase=phase, handthrown=True, mouth_z=H, foot_cutoff_mm=6.5,
                  rib_amp_mm=0.25, chip_angle=chip[0] if chip else None, chip_z_mm=H if chip else None)
    if chip:   # a real V notch out of the rim, raw clay on its faces (glaze_chip attribute)
        a0, depth = chip
        me = o.data
        gc = me.attributes['glaze_chip'].data
        for v in me.vertices:
            a = math.atan2(v.co.y, v.co.x)
            da = abs(math.atan2(math.sin(a - a0), math.cos(a - a0)))
            if da < 0.24 and v.co.z > (H - depth - 2) * MM:
                k = (1 - da / 0.24) ** 1.3
                v.co.z = min(v.co.z, (H - depth * k) * MM + (v.co.z - H * MM) * 0.3)
                gc[v.index].value = max(gc[v.index].value, min(1.0, k * 1.6))
        me.update()
    return o


# ---------------------------------------------------------------- items
def build_teapot_a():
    root = F.make_empty('QN03c_Teapot_A_Root')
    mat = glaze('M_QN03c_Teapot_A_Glaze', 'brown', 1.3, flow=((0.26, 0.27, 0.19), 0.100, 0.064, 0.118))
    wall = [(46, 6), (52, 10), (66, 22), (76, 40), (79, 60), (76, 80), (66, 98), (54, 110), (46, 116)]
    body, lid = thrown_pot('Teapot_A', root, mat, wall, 38, 122,
                           [(1.10, 3), (1.04, 6), (0.62, 9), (0.40, 11), (0.24, 13), (0.30, 19), (0.34, 23), (0.30, 27), (0.18, 29), (0, 29)],
                           phase=0.4, rib=0.45)
    parts = [body, lid]
    # spout toward -X from the belly, rising
    sp = bezier((-0.066, 0, 0.040), (-0.098, 0, 0.044), (-0.112, 0, 0.074), (-0.130, 0, 0.100), n=14)
    parts.append(tube('Spout', sp, [0.013 - 0.0075 * i / 14 for i in range(15)], mat, root, sides=14,
                      attrs={'rim_wear': lambda co: 0.5 if co.x < -0.126 else 0.0}))
    # two shoulder lugs (+-X) and an overhead bamboo handle with cane wraps
    bam, cane = bamboo_mat('M_QN03c_Teapot_A_Bamboo'), bamboo_mat('M_QN03c_Teapot_A_Cane', dark=True)
    for k, sx in enumerate((-1, 1)):
        x0 = sx * 0.052
        lug = [Vector((x0 - sx * 0.006, 0, 0.100)), Vector((x0 + sx * 0.004, 0, 0.114)), Vector((x0 + sx * 0.012, 0, 0.124)),
               Vector((x0 + sx * 0.010, 0, 0.134)), Vector((x0 + sx * 0.000, 0, 0.130))]
        parts.append(tube(f'Lug_{k}', lug, [0.0048] * 5, mat, root, sides=10))
    arc = [Vector((0.062 * math.cos(t), 0, 0.128 + 0.110 * math.sin(t))) for t in (math.pi * i / 28 for i in range(29))]
    parts.append(tube('Handle', arc, [0.0055] * 29, bam, root, sides=12))
    for k, i0 in enumerate((2, 7, 14, 21, 26)):
        seg = arc[i0 - 1:i0 + 2]
        parts.append(tube(f'Wrap_{k}', seg, [0.0068] * len(seg), cane, root, sides=12))
    meta = {'origin_axis': 'origin on the body axis (bottom centre of the pot); the spout reaches out to -X', 'name_zh': '褐釉提樑茶壺（茶壺 A）', 'note': '圓胖壺身，褐釉肩部淡色垂流、細開片，底足露胎；肩上兩個陶耳，竹提樑纏五道藤。'}
    return root, parts, [], meta


def build_teapot_b():
    root = F.make_empty('QN03c_Teapot_B_Root')
    mat = glaze('M_QN03c_Teapot_B_Glaze', 'celadon', 4.1, flow=((0.30, 0.32, 0.24), 0.060, 0.040, 0.071))
    wall = [(44, 6), (50, 9), (66, 17), (78, 30), (81, 40), (77, 50), (64, 60), (50, 66), (38, 70)]
    body, lid = thrown_pot('Teapot_B', root, mat, wall, 32, 75,
                           [(1.10, 3), (1.04, 6), (0.62, 8), (0.36, 10), (0.20, 12), (0.24, 17), (0.27, 20), (0.20, 22), (0, 22)],
                           phase=1.1, rib=0.3)
    parts = [body, lid]
    a_sp = math.radians(225)
    d = Vector((math.cos(a_sp), math.sin(a_sp), 0))
    sp = bezier(d * 0.066 + Vector((0, 0, 0.030)), d * 0.094 + Vector((0, 0, 0.032)), d * 0.104 + Vector((0, 0, 0.052)),
                d * 0.118 + Vector((0, 0, 0.066)), n=12)
    parts.append(tube('Spout', sp, [0.011 - 0.006 * i / 12 for i in range(13)], mat, root, sides=14))
    a_h = math.radians(315)
    e = Vector((math.cos(a_h), math.sin(a_h), 0))
    hp = [e * (0.070 + 0.085 * i / 10) + Vector((0, 0, 0.036 + 0.020 * i / 10)) for i in range(11)]
    parts.append(tube('SideHandle', hp, [0.0105 - 0.0018 * i / 10 for i in range(11)], mat, root, sides=12))
    meta = {'name_zh': '青灰釉側把茶壺（茶壺 B）', 'note': '矮扁壺身，青灰釉開片明顯、肩部釉色流淡；壺嘴和側把成九十度。'}
    return root, parts, [], meta


def build_teapot_c():
    root = F.make_empty('QN03c_Teapot_C_Root')
    mat = glaze('M_QN03c_Teapot_C_Glaze', 'black', 6.7)
    wall = [(30, 5), (35, 8), (47, 19), (53, 34), (52, 50), (45, 62), (35, 70), (26, 74)]
    body, lid = thrown_pot('Teapot_C', root, mat, wall, 23, 79,
                           [(1.12, 2.5), (1.04, 5), (0.60, 7), (0.36, 9), (0.26, 11), (0.30, 16), (0.33, 19), (0.24, 21), (0, 21)],
                           phase=2.2, rib=0.25)
    parts = [body, lid]
    sp = bezier((-0.046, 0, 0.026), (-0.064, 0, 0.028), (-0.072, 0, 0.046), (-0.084, 0, 0.060), n=10)
    parts.append(tube('Spout', sp, [0.0085 - 0.0045 * i / 10 for i in range(11)], mat, root, sides=12))
    hp = bezier((0.046, 0, 0.058), (0.078, 0, 0.066), (0.082, 0, 0.026), (0.046, 0, 0.022), n=16)
    parts.append(tube('EarHandle', hp, [0.0052] * 17, mat, root, sides=10))
    meta = {'name_zh': '黑釉小茶壺（茶壺 C）', 'note': '粗陶小壺，黑釉、腹部釉薄處透出褐色，底足露胎；耳形壺把。'}
    return root, parts, [], meta


def _bowl_item(key, glaze_key, seed, D, H, foot, chip=None, zh='', note='', flow=None):
    root = F.make_empty(f'QN03c_Bowl_{key}_Root')
    mat = glaze(f'M_QN03c_Bowl_{key}_Glaze', glaze_key, seed, flow=flow)
    o = bowl(f'Bowl_{key}', root, mat, D, H, foot, phase=seed, chip=chip)
    return root, [o], [], {'name_zh': zh, 'note': note}


def build_bowl_a():
    return _bowl_item('A', 'cream', 7.1, 84, 52, 36, zh='茶碗 A（米白開片）', note='米白釉、開片細密，口沿微磨。')


def build_bowl_b():
    return _bowl_item('B', 'celadon', 8.3, 80, 50, 34, zh='茶碗 B（青釉）', note='青釉開片，口沿薄處淡、足部露胎。')


def build_bowl_c():
    return _bowl_item('C', 'tea', 9.5, 82, 54, 35, zh='茶碗 C（茶褐垂流）', note='淡褐底釉上一圈深褐垂流，從口沿往下流。',
                      flow=((0.16, 0.08, 0.03), 0.050, 0.022, 0.060))


def build_bowl_d():
    return _bowl_item('D', 'cream', 10.7, 86, 51, 37, chip=(math.radians(60), 9.0), zh='茶碗 D（口沿缺角）',
                      note='米白開片，口沿缺一角（真的 V 形缺口，缺口露出胎土）。')


def build_tray_a():
    """Round woven bamboo tray: over-under strips for the floor, two bamboo hoops and four cane lashings for the rim."""
    root = F.make_empty('QN03c_Tray_A_Root')
    bam, cane = bamboo_mat('M_QN03c_Tray_A_Bamboo'), bamboo_mat('M_QN03c_Tray_A_Cane', dark=True)
    R, w, gap, t = 0.150, 0.011, 0.0025, 0.0016
    amp = t / 2 + 0.0007   # over-under: 1.4 mm clear at each crossing point, locked into each other around it
    pitch = w + gap
    parts = []
    n = int(R / pitch)
    z0 = amp + t / 2   # the low points of the weave sit on the floor
    for axis in ('X', 'Y'):
        for j in range(-n, n + 1):
            c = j * pitch
            half = math.sqrt(max(R * R - c * c, 0)) - 0.0005   # strip ends reach the upright ribs
            for _ in range(3):   # never end within 1.5 mm of a crossing strip's edge (parallel faces 1 mm apart z-fight)
                if any(abs(half - (i * pitch + e)) < 0.0015 for i in range(-n - 1, n + 2) for e in (-w / 2, w / 2)):
                    half -= 0.003
            if half < 0.02:
                continue
            bm = bmesh.new()
            ns = max(8, int(2 * half / (pitch / 6)))   # six stations a pitch: a smooth over-under, not a zig-zag
            # build as a flat ribbon with thickness: 4 verts per station
            sts = []
            for i in range(ns + 1):
                s = -half + 2 * half * i / ns
                ph = (s / pitch) * math.pi + (j % 2) * math.pi + (0 if axis == 'X' else math.pi)
                z = z0 + amp * math.cos(ph)
                ring = []
                for (ao, zo) in ((-w / 2, t / 2), (w / 2, t / 2), (w / 2, -t / 2), (-w / 2, -t / 2)):
                    p = (s, c + ao, z + zo) if axis == 'X' else (c + ao, s, z + zo)
                    ring.append(bm.verts.new(p))
                sts.append(ring)
            for a, b in zip(sts, sts[1:]):
                for k in range(4):
                    k2 = (k + 1) % 4
                    bm.faces.new((a[k], a[k2], b[k2], b[k]))
            bm.faces.new(list(reversed(sts[0]))); bm.faces.new(sts[-1])
            strip = link(f'Strip_{axis}{j}', bm, bam, root, smooth=False)
            F.assign_grain_uv(strip.data, grain_axis=axis, seed=(j + 40) * (1 if axis == 'X' else 7))   # the culm runs down the strip
            parts.append(strip)
    for k, (rr, zz, tr) in enumerate(((R + 0.002, 0.012, 0.0055), (R + 0.004, 0.026, 0.0050))):
        ring = [Vector((rr * math.cos(a), rr * math.sin(a), zz)) for a in (2 * math.pi * i / 72 for i in range(73))]
        parts.append(tube(f'Hoop_{k}', ring, [tr] * 73, bam, root, sides=10))
    # a low wall of upright strips between the floor and the hoops
    wall_n = 64
    for i in range(wall_n):
        a = 2 * math.pi * i / wall_n
        p0 = Vector((R * math.cos(a), R * math.sin(a), 0.003))
        p1 = Vector(((R + 0.003) * math.cos(a), (R + 0.003) * math.sin(a), 0.030))
        parts.append(tube(f'Rib_{i}', [p0, (p0 + p1) / 2, p1], [0.0022] * 3, bam, root, sides=6))
    import build_qn03b as qb
    for k in range(4):   # cane lashings: four turns wrapped round both hoops, at the four quarters
        a = math.pi / 4 + k * math.pi / 2
        lash = qb.loop_around(f'Lash_{k}', root, cane, 0.0085, 0.0128, (0, 0, 0), axis='X', tube=0.0016, turns=4,
                              pitch=0.0042, round_r=0.004, seed=80 + k)
        lash.data.transform(Matrix.Translation((-0.0063, 0, 0)))   # centre the helix on its own length
        lash.data.transform(Matrix.Rotation(a + math.pi / 2, 4, 'Z'))
        lash.location = ((R + 0.003) * math.cos(a), (R + 0.003) * math.sin(a), 0.0195)
        parts.append(lash)
    meta = {'name_zh': '圓竹編茶盤（茶盤 A）', 'note': '直徑約 0.31 m；盤底是一上一下真的編起來的竹篾，口緣兩道竹圈、四處藤條綁。'}
    return root, parts, [], meta


def build_tray_b():
    import build_qn03b as qb
    root = F.make_empty('QN03c_Tray_B_Root')
    m = qb.teahouse_wood('M_QN03c_Tray_B_Wood', stain=(0.58, 0.45, 0.32),
                         rings=[(-0.06, 0.02, 0.030, 0.004, 0.8), (0.09, -0.03, 0.028, 0.004, 0.6)])
    L_, W_, H_, t = 0.36, 0.22, 0.040, 0.012
    parts = []
    for i, (w, cy) in enumerate(((0.104, -0.051), (0.104, 0.054))):
        parts.append(qb.slab(f'Floor_{i}', root, m, (L_ - 2 * t + 0.008, w, 0.010), (0, cy, 0.014), grain='X', round_r=0.002,   # 9 mm off the floor line, clear of every frame bevel row
                             step=0.02, seed=600 + i))
    for i, (cx, cy, ax, ln) in enumerate(((0, -(W_ - t) / 2, 'X', L_), (0, (W_ - t) / 2, 'X', L_),
                                          (-(L_ - t) / 2 + 0.003, 0, 'Y', W_ - 2 * t + 0.006), ((L_ - t) / 2 - 0.003, 0, 'Y', W_ - 2 * t + 0.006))):
        # the end pieces sit between the long sides, 6 mm lower at the top and 3 mm up off the floor: no shared planes
        size = (ln, t, H_) if ax == 'X' else (t, ln, H_ - 0.009)
        parts.append(F.hewn_timber(root, f'Side_{i}', (cx, cy, H_ / 2 if ax == 'X' else 0.003 + (H_ - 0.009) / 2), size, m, grain_axis=ax,
                                   bevel=0.003, wobble=0.0007, seed=610 + i, ground_flat=(ax == 'X')))
    meta = {'name_zh': '長方木茶盤（茶盤 B）', 'note': '0.36 × 0.22 m，兩塊底板、四邊框，盤底兩圈茶漬。'}
    return root, parts, [], meta


def build_kettle():
    root = F.make_empty('QN03c_Kettle_Root')
    cu = copper_mat('M_QN03c_Kettle_Copper', soot_top=0.115)
    wall = [(86, 4), (93, 9), (100, 28), (103, 80), (101, 140), (92, 168), (76, 184), (60, 192), (54, 196)]
    body, lid = thrown_pot('Kettle', root, cu, wall, 48, 202,
                           [(1.10, 3), (1.04, 7), (0.70, 13), (0.40, 17), (0.18, 19), (0.22, 26), (0.30, 30), (0.24, 34), (0, 35)],
                           phase=0.0, rib=0.0, foot_cutoff=0.0)
    parts = [body, lid]
    sp = bezier((0.094, 0, 0.050), (0.135, 0, 0.060), (0.150, 0, 0.140), (0.205, 0, 0.215), n=18)
    parts.append(tube('Spout', sp, [0.017 - 0.0095 * i / 18 for i in range(19)], cu, root, sides=16))
    ang = math.radians(25)   # the bail spans the kettle across the front view, turned 25 deg off the spout so they never meet
    ax_ = Vector((math.cos(ang), math.sin(ang), 0))   # lugs near +-X, high on the shoulder, well above the spout root
    for k, sgn in enumerate((-1, 1)):   # lug loops on the shoulder, the bail hooks through them
        c = ax_ * sgn * 0.080 + Vector((0, 0, 0.176))
        lug = [c - ax_ * sgn * 0.006 + Vector((0, 0, -0.010)), c + ax_ * sgn * 0.002 + Vector((0, 0, 0.004)), c + ax_ * sgn * 0.004 + Vector((0, 0, 0.022))]
        parts.append(tube(f'Lug_{k}', lug, [0.0065, 0.0060, 0.0050], cu, root, sides=10))
    bail = [ax_ * 0.086 * math.cos(t) + Vector((0, 0, 0.198 + 0.125 * math.sin(t))) for t in (math.pi * i / 30 for i in range(31))]
    parts.append(tube('Bail', bail, [0.0042] * 31, cu, root, sides=10))
    meta = {'origin_axis': 'origin on the body axis (bottom centre of the kettle); the spout reaches out to +X', 'name_zh': '大銅水壺', 'note': '高約 0.32 m（含提樑），鎚打紋銅身、深色氧化斑，下半被灶火燻黑；長嘴、兩個肩耳掛提樑。'}
    return root, parts, [], meta


ITEMS = {'Teapot_A': build_teapot_a, 'Teapot_B': build_teapot_b, 'Teapot_C': build_teapot_c,
         'Bowl_A': build_bowl_a, 'Bowl_B': build_bowl_b, 'Bowl_C': build_bowl_c, 'Bowl_D': build_bowl_d,
         'Tray_A': build_tray_a, 'Tray_B': build_tray_b, 'Kettle': build_kettle}


def build(item):
    return ITEMS[item]()


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    bpy.ops.wm.read_factory_settings(use_empty=True)
    x = 0.0
    for name, fn in ITEMS.items():
        root, parts, det, meta = fn()
        bpy.context.view_layer.update()
        xs = [(o.matrix_world @ Vector(c)).x for o in parts for c in o.bound_box]
        w = max(xs) - min(xs)
        root.location.x = x - min(xs) + 0.0
        x += w + 0.06
        zs = [(o.matrix_world @ Vector(c)).z for o in parts for c in o.bound_box]
        print('ITEM', name, 'w', round(w, 3), 'h', round(max(zs) - min(zs), 3), 'tris', sum(len(o.data.polygons) for o in parts))
    for o in bpy.data.objects:
        if o.type == 'EMPTY' and o.parent is None:
            o.location.x -= x / 2
    BLEND_DIR.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / 'QN03c_Lineup.blend'))
