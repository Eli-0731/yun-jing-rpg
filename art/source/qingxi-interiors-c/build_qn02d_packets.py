"""QN02d 包好的藥包一串（Wrapped Medicine Packets String）正式建模、材質、烘培、LOD、碰撞與匯出腳本。
參考：`art/references/QN02d/props-prompt.txt`、`art/references/QN02c/pharmacy-01.png`（粗纖維素色包藥紙）。
嚴禁任何文字、印章或紅墨。
執行方式：
  預覽模式：blender -b --factory-startup -P build_qn02d_packets.py -- --stage preview --round v1
  匯出模式：blender -b --factory-startup -P build_qn02d_packets.py -- --stage export
"""
from pathlib import Path
from math import cos, sin, tau, pi, radians, exp
import json
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, noise

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_qn02d_common import (
    SOURCE_DIR, REPO_ROOT, PREVIEW_ROOT, TEXTURE_ROOT, EXPORT_ROOT, REF_ROOT, BLEND_DIR,
    enable_cycles_gpu, ensure_uv_non_overlapping, bake_pbr_atlas, make_baked_pbr_material,
    tri_count, make_decimated_lod, make_convex_collision, stitch_side_by_side,
    render_quick_view, export_asset_bundle,
)

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
STAGE = 'preview'
ROUND_TAG = 'v1'
if '--stage' in argv:
    STAGE = argv[argv.index('--stage') + 1]
if '--round' in argv:
    ROUND_TAG = argv[argv.index('--round') + 1]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'


def set_attr(mesh, name, vals):
    a = mesh.attributes.new(name, 'FLOAT', 'POINT')
    a.data.foreach_set('value', np.array(vals, dtype=np.float32))


def make_coarse_paper_material(name='M_QN02d_Packets_Paper_Proc'):
    """Unbleached handmade coarse herbal wrapping paper (毛邊紙/草紙): warm straw-tan fibers, tiny bark chaff specks, fold grime, NO text."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')

    co = N.new('ShaderNodeTexCoord').outputs['Object']
    pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']
    attr_tone = N.new('ShaderNodeAttribute'); attr_tone.attribute_name = 'pkt_tone'
    attr_crease = N.new('ShaderNodeAttribute'); attr_crease.attribute_name = 'crease'

    # 3-scale handmade paper texture: macro aging mottling, medium fiber web, fine chaff flecks
    n_mac = N.new('ShaderNodeTexNoise')
    n_mac.inputs['Scale'].default_value = 18.0; n_mac.inputs['Detail'].default_value = 6.0; n_mac.inputs['Roughness'].default_value = 0.65
    L.new(co, n_mac.inputs['Vector'])

    n_fib = N.new('ShaderNodeTexNoise')
    n_fib.inputs['Scale'].default_value = 135.0; n_fib.inputs['Detail'].default_value = 10.0; n_fib.inputs['Roughness'].default_value = 0.78
    L.new(co, n_fib.inputs['Vector'])

    n_crk = N.new('ShaderNodeTexNoise')
    n_crk.inputs['Scale'].default_value = 46.0; n_crk.inputs['Detail'].default_value = 8.0; n_crk.inputs['Roughness'].default_value = 0.72
    L.new(co, n_crk.inputs['Vector'])

    v_chaff = N.new('ShaderNodeTexVoronoi')
    v_chaff.inputs['Scale'].default_value = 210.0
    L.new(co, v_chaff.inputs['Vector'])

    # Base warm pale-oat/straw unbleached paper ramp (matching pharmacy-01.png paper stack)
    r_p = N.new('ShaderNodeValToRGB')
    el = r_p.color_ramp.elements
    el[0].position, el[0].color = 0.28, (0.34, 0.235, 0.115, 1.0)   # 12-09: warmer buff-tan kraft, as packets-three-view-cand-4
    el[1].position, el[1].color = 0.74, (0.60, 0.45, 0.25, 1.0)
    m_el = el.new(0.50); m_el.color = (0.47, 0.34, 0.18, 1.0)
    L.new(n_mac.outputs['Fac'], r_p.inputs['Fac'])

    # Per-packet slight tonal variation (from vertex attr pkt_tone in 0.88..1.10)
    cb_t = N.new('ShaderNodeCombineXYZ')
    for i in range(3):
        L.new(attr_tone.outputs['Fac'], cb_t.inputs[i])
    mix_t = N.new('ShaderNodeMixRGB'); mix_t.blend_type = 'MULTIPLY'; mix_t.inputs['Fac'].default_value = 1.0
    L.new(r_p.outputs['Color'], mix_t.inputs['Color1'])
    L.new(cb_t.outputs['Vector'], mix_t.inputs['Color2'])

    # Fine handmade paper fibers
    r_f = N.new('ShaderNodeValToRGB')
    r_f.color_ramp.elements[0].position, r_f.color_ramp.elements[0].color = 0.28, (0.78, 0.74, 0.68, 1.0)
    r_f.color_ramp.elements[1].position, r_f.color_ramp.elements[1].color = 0.72, (1.10, 1.08, 1.04, 1.0)
    L.new(n_fib.outputs['Fac'], r_f.inputs['Fac'])
    mix_f = N.new('ShaderNodeMixRGB'); mix_f.blend_type = 'MULTIPLY'; mix_f.inputs['Fac'].default_value = 0.85
    L.new(mix_t.outputs['Color'], mix_f.inputs['Color1'])
    L.new(r_f.outputs['Color'], mix_f.inputs['Color2'])

    # Tiny natural plant-chaff / straw flecks in unbleached rural paper
    mr_ch = N.new('ShaderNodeMapRange'); mr_ch.interpolation_type = 'SMOOTHSTEP'
    mr_ch.inputs['From Min'].default_value = 0.0; mr_ch.inputs['From Max'].default_value = 0.14
    mr_ch.inputs['To Min'].default_value = 0.55; mr_ch.inputs['To Max'].default_value = 0.0
    L.new(v_chaff.outputs['Distance'], mr_ch.inputs['Value'])
    mix_ch = N.new('ShaderNodeMixRGB')
    L.new(mr_ch.outputs['Result'], mix_ch.inputs['Fac'])
    L.new(mix_f.outputs['Color'], mix_ch.inputs['Color1'])
    mix_ch.inputs['Color2'].default_value = (0.16, 0.11, 0.055, 1.0)

    # Darken slightly in twine-cinch grooves & folded seam creases + brighten folded paper ridge slightly
    mix_cr = N.new('ShaderNodeMixRGB'); mix_cr.blend_type = 'MULTIPLY'
    L.new(attr_crease.outputs['Fac'], mix_cr.inputs['Fac'])
    L.new(mix_ch.outputs['Color'], mix_cr.inputs['Color1'])
    mix_cr.inputs['Color2'].default_value = (0.64, 0.58, 0.50, 1.0)

    r_pt = N.new('ShaderNodeValToRGB')
    pel = r_pt.color_ramp.elements
    pel[0].position, pel[0].color = 0.45, (0.72, 0.68, 0.62, 1.0)
    pel[1].position, pel[1].color = 0.56, (1.16, 1.14, 1.10, 1.0)
    pm = pel.new(0.50); pm.color = (1.0, 1.0, 1.0, 1.0)
    L.new(pt, r_pt.inputs['Fac'])

    mix_out = N.new('ShaderNodeMixRGB'); mix_out.blend_type = 'MULTIPLY'; mix_out.inputs['Fac'].default_value = 0.70
    L.new(mix_cr.outputs['Color'], mix_out.inputs['Color1'])
    L.new(r_pt.outputs['Color'], mix_out.inputs['Color2'])
    L.new(mix_out.outputs['Color'], B.inputs['Base Color'])

    B.inputs['Metallic'].default_value = 0.0
    r_rgh = N.new('ShaderNodeMapRange')
    r_rgh.inputs['From Min'].default_value = 0.25; r_rgh.inputs['From Max'].default_value = 0.75
    r_rgh.inputs['To Min'].default_value = 0.84; r_rgh.inputs['To Max'].default_value = 0.96
    L.new(n_fib.outputs['Fac'], r_rgh.inputs['Value'])
    L.new(r_rgh.outputs['Result'], B.inputs['Roughness'])

    # Crisp paper crinkle + fine fiber bump
    b_sum = N.new('ShaderNodeMath'); b_sum.operation = 'MULTIPLY_ADD'
    L.new(n_crk.outputs['Fac'], b_sum.inputs[0]); b_sum.inputs[1].default_value = 0.55
    L.new(n_fib.outputs['Fac'], b_sum.inputs[2])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.45; bump.inputs['Distance'].default_value = 0.0014
    L.new(b_sum.outputs['Value'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], B.inputs['Normal'])
    return mat


def make_twine_material(name='M_QN02d_Packets_Twine_Proc'):
    """Coarse twisted rough dry hemp twine."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    co = N.new('ShaderNodeTexCoord').outputs['Object']

    n1 = N.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = 160.0; n1.inputs['Detail'].default_value = 10.0; n1.inputs['Roughness'].default_value = 0.82
    L.new(co, n1.inputs['Vector'])
    n2 = N.new('ShaderNodeTexNoise')
    n2.inputs['Scale'].default_value = 34.0; n2.inputs['Detail'].default_value = 6.0; n2.inputs['Roughness'].default_value = 0.65
    L.new(co, n2.inputs['Vector'])

    r_tw = N.new('ShaderNodeValToRGB')
    el = r_tw.color_ramp.elements
    el[0].position, el[0].color = 0.28, (0.24, 0.16, 0.07, 1.0)   # 12-09: golden hemp
    el[1].position, el[1].color = 0.74, (0.58, 0.43, 0.22, 1.0)
    me = el.new(0.50); me.color = (0.42, 0.30, 0.14, 1.0)
    L.new(n1.outputs['Fac'], r_tw.inputs['Fac'])

    r_mac = N.new('ShaderNodeValToRGB')
    r_mac.color_ramp.elements[0].position, r_mac.color_ramp.elements[0].color = 0.30, (0.72, 0.68, 0.62, 1.0)
    r_mac.color_ramp.elements[1].position, r_mac.color_ramp.elements[1].color = 0.72, (1.16, 1.12, 1.06, 1.0)
    L.new(n2.outputs['Fac'], r_mac.inputs['Fac'])

    mx = N.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs['Fac'].default_value = 0.8
    L.new(r_tw.outputs['Color'], mx.inputs['Color1'])
    L.new(r_mac.outputs['Color'], mx.inputs['Color2'])
    L.new(mx.outputs['Color'], B.inputs['Base Color'])

    B.inputs['Metallic'].default_value = 0.0
    B.inputs['Roughness'].default_value = 0.93
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.75; bump.inputs['Distance'].default_value = 0.0018
    L.new(n1.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], B.inputs['Normal'])
    return mat


def build_folded_packet(name, z_bot, sx, sy, sz, yaw_deg, tone, seed, mat_paper, parent):
    """Build one hand-folded pillowed herbal paper packet with diagonal envelope fold lip & twine cinch grooves."""
    nx, ny, nz = 14, 10, 6
    bm = bmesh.new()
    vm = {}
    hx, hy = sx * 0.5, sy * 0.5

    def V(i, j, k):
        if (i, j, k) not in vm:
            u = i / nx * 2.0 - 1.0  # -1..1
            v = j / ny * 2.0 - 1.0
            w = k / nz              # 0..1
            x = u * hx
            y = v * hy
            z = w * sz

            # 1. Organic herb-stuffing pillow bulge (plumper in center, slightly pinched near folded corners)
            r_in = max(0.0, 1.0 - (u * u * 0.55 + v * v * 0.55))
            bulge_z = (w - 0.5) * 2.0  # -1 bottom, +1 top
            z += bulge_z * sz * 0.07 * r_in   # 12-09: flatter, squarer parcels

            # Soft rounded pillowed sides (not a sharp box!)
            side_bulge = sin(w * pi)
            x *= (0.97 + 0.035 * side_bulge)
            y *= (0.97 + 0.035 * side_bulge)
            # 12-09: envelope folds - an X of creases on the front and back faces, a diagonal flap seam on the ends
            if j in (0, ny):
                d = abs(abs(u) - abs(2.0 * w - 1.0) * 0.55)
                y -= (1.0 if v > 0 else -1.0) * 0.0016 * exp(-((d / 0.07) ** 2))
            if i in (0, nx):
                d = abs(v - (2.0 * w - 1.0))
                x -= (1.0 if u > 0 else -1.0) * 0.0012 * exp(-((d / 0.10) ** 2))

            # Pinched folded-paper end corners (traditional folded paper ear creases at |u|~1, |v|~1)
            corner_pinch = (u * u) * (v * v)
            z = z * (1.0 - 0.12 * corner_pinch) + sz * 0.5 * (0.12 * corner_pinch)

            # 2. Hemp twine cinch grooves pressing inward across X=0 and Y=0!
            cinch_x = exp(-((x / 0.009) ** 2))
            cinch_y = exp(-((y / 0.009) ** 2))
            cinch = max(cinch_x, cinch_y)
            # Push surface gently inward along top/bottom/sides under the tight twine
            if w > 0.80:
                z -= 0.0022 * cinch
            elif w < 0.20:
                z += 0.0014 * cinch
            if abs(u) > 0.85:
                x -= (1.0 if u > 0 else -1.0) * 0.0024 * cinch_y
            if abs(v) > 0.85:
                y -= (1.0 if v > 0 else -1.0) * 0.0024 * cinch_x

            # 3. Hand-folded paper diagonal overlap crease step across the top & subtle organic paper crinkle
            if w > 0.85 and v > (0.18 * u - 0.06):
                # Subtle stepped folded top flap edge (~1.4 mm lift so real shadow reads across folded parcel!)
                flap_edge = min(1.0, max(0.0, (v - (0.18 * u - 0.06)) / 0.12))
                z += 0.0015 * flap_edge

            nv = noise.noise(Vector((x * 32.0 + seed * 3.1, y * 32.0 - seed * 1.7, z * 32.0)))
            crk = 0.00085 * nv * (0.25 if (w < 0.08 and z_bot < 0.001) else 1.0)
            x += crk * 0.7
            y += crk * 0.7
            z += crk

            if z_bot < 0.001 and w < 0.05:
                z = max(0.0, z)  # bottom packet rests cleanly at z=0

            vm[(i, j, k)] = bm.verts.new((x, y, z))
        return vm[(i, j, k)]

    for k in (0, nz):
        for i in range(nx):
            for j in range(ny):
                bm.faces.new((V(i, j, k), V(i + 1, j, k), V(i + 1, j + 1, k), V(i, j + 1, k)))
    for j in (0, ny):
        for i in range(nx):
            for k in range(nz):
                bm.faces.new((V(i, j, k), V(i + 1, j, k), V(i + 1, j, k + 1), V(i, j, k + 1)))
    for i in (0, nx):
        for j in range(ny):
            for k in range(nz):
                bm.faces.new((V(i, j, k), V(i, j + 1, k), V(i, j + 1, k + 1), V(i, j, k + 1)))

    # Apply yaw + subtle organic tilt & lift to z_bot
    rot = Matrix.Rotation(radians(yaw_deg), 4, 'Z')
    tilt = Matrix.Rotation(radians(1.2 * sin(seed * 2.1)), 4, 'X') if z_bot > 0.005 else Matrix.Identity(4)
    xform = Matrix.Translation((0.0018 * sin(seed * 1.7), 0.0015 * cos(seed * 2.3), z_bot)) @ rot @ tilt
    bmesh.ops.transform(bm, matrix=xform, verts=bm.verts[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Vertex attributes: pkt_tone and crease (darkens inside twine cinch & fold steps)
    tone_v, crease_v = [], []
    for v in bm.verts:
        tone_v.append(tone)
        c_groove = max(exp(-((v.co.x / 0.011) ** 2)), exp(-((v.co.y / 0.011) ** 2)))
        crease_v.append(min(1.0, c_groove * 0.72))

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free(); me.update()
    for p in me.polygons:
        p.use_smooth = True
    set_attr(me, 'pkt_tone', tone_v)
    set_attr(me, 'crease', crease_v)

    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    o.parent = parent
    me.materials.append(mat_paper)
    return o


def add_twine_tube(bm, pts, rad=0.0022, n_seg=10, closed=False):
    rings = []
    n_p = len(pts)
    for idx, p in enumerate(pts):
        p_prev = pts[(idx - 1) % n_p] if closed else pts[max(0, idx - 1)]
        p_next = pts[(idx + 1) % n_p] if closed else pts[min(n_p - 1, idx + 1)]
        tang = (p_next - p_prev).normalized()
        ref = Vector((0, 0, 1)) if abs(tang.z) < 0.88 else Vector((1, 0, 0))
        side = tang.cross(ref).normalized()
        up = side.cross(tang).normalized()
        ring = []
        for k in range(n_seg):
            a = tau * k / n_seg
            tw = 1.0 + 0.16 * sin(3 * a + idx * 0.95)
            ring.append(bm.verts.new(p + (side * cos(a) + up * sin(a)) * (rad * tw)))
        rings.append(ring)
    span = n_p if closed else n_p - 1
    for i in range(span):
        ni = (i + 1) % n_p
        for k in range(n_seg):
            nk = (k + 1) % n_seg
            bm.faces.new((rings[i][k], rings[i][nk], rings[ni][nk], rings[ni][k]))
    if not closed:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])


def build_packets():
    root = bpy.data.objects.new('QN02d_Packets', None)
    scene.collection.objects.link(root)
    root.empty_display_size = 0.025

    mat_paper = make_coarse_paper_material()
    mat_twine = make_twine_material()

    # 4 distinct hand-folded herb packets stacked tightly (slight overlap 1.5 mm so zero air gaps & zero coplanar overlap!)
    pkt_specs = [
        ('Packet_0', 0.0000, 0.118, 0.088, 0.036, -3.2, 0.93, 1.1),
        ('Packet_1', 0.0330, 0.113, 0.084, 0.035,  4.1, 1.03, 2.7),
        ('Packet_2', 0.0650, 0.116, 0.091, 0.036, -2.5, 0.97, 4.3),
        ('Packet_3', 0.0980, 0.110, 0.082, 0.034,  3.4, 1.05, 6.2),
    ]
    packets = [build_folded_packet(nm, zb, sx, sy, sz, yw, tn, sd, mat_paper, root)
               for nm, zb, sx, sy, sz, yw, tn, sd in pkt_specs]

    top_z = 0.1320   # 12-09: stack settled by the deeper overlaps
    # Hemp twine cross-binding + top knot + upright hanging loop (z up to ~0.232 m)
    bm_tw = bmesh.new()

    # Loop 1: X-Z vertical wrap around the 4-packet stack (cinched snugly into the Y=0 side grooves)
    loop_xz = [
        Vector((-0.056, 0.000, 0.005)),
        Vector(( 0.000, 0.000, 0.005)),
        Vector(( 0.056, 0.000, 0.005)),
        Vector(( 0.061, 0.001, 0.022)),
        Vector(( 0.059, 0.000, 0.054)),
        Vector(( 0.060,-0.001, 0.086)),
        Vector(( 0.058, 0.001, 0.120)),
        Vector(( 0.051, 0.000, top_z + 0.001)),
        Vector(( 0.022, 0.000, top_z + 0.003)),
        Vector(( 0.000, 0.000, top_z + 0.004)),
        Vector((-0.022, 0.000, top_z + 0.003)),
        Vector((-0.051, 0.000, top_z + 0.001)),
        Vector((-0.058,-0.001, 0.120)),
        Vector((-0.060, 0.001, 0.086)),
        Vector((-0.059, 0.000, 0.054)),
        Vector((-0.061,-0.001, 0.022)),
    ]
    add_twine_tube(bm_tw, loop_xz, rad=0.0023, closed=True)

    # Loop 2: Y-Z vertical wrap perpendicular to Loop 1 (cinched snugly into X=0 grooves)
    loop_yz = [
        Vector((0.000, -0.041, 0.005)),
        Vector((0.000,  0.000, 0.005)),
        Vector((0.000,  0.041, 0.005)),
        Vector((0.001,  0.046, 0.022)),
        Vector((0.000,  0.044, 0.054)),
        Vector((-0.001, 0.045, 0.086)),
        Vector((0.001,  0.043, 0.120)),
        Vector((0.000,  0.036, top_z + 0.002)),
        Vector((0.000,  0.000, top_z + 0.005)),
        Vector((0.000, -0.036, top_z + 0.002)),
        Vector((-0.001,-0.043, 0.120)),
        Vector((0.001, -0.045, 0.086)),
        Vector((0.000, -0.044, 0.054)),
        Vector((-0.001,-0.046, 0.022)),
    ]
    add_twine_tube(bm_tw, loop_yz, rad=0.0023, closed=True)

    # Top cinched knot wrap + upright hanging finger/hook loop (z up to 0.232 m!)
    knot_ring = [Vector((0.0075 * cos(tau * j / 14), 0.0075 * sin(tau * j / 14), top_z + 0.0065 + 0.0015 * sin(2 * tau * j / 14))) for j in range(14)]
    add_twine_tube(bm_tw, knot_ring, rad=0.0025, closed=True)

    hang_loop = []
    for j in range(24):
        th = pi * j / 23  # arch from left of knot up to z=0.232 and back to right of knot
        x = -cos(th) * (0.0075 * (1.0 - sin(th)) + 0.019 * sin(th))   # both ends start on the knot ring
        y = 0.004 * sin(2 * th)
        z = top_z + 0.0065 + 0.052 * sin(th)   # 12-09: shorter, rounder loop as in the reference
        hang_loop.append(Vector((x, y, z)))
    add_twine_tube(bm_tw, hang_loop, rad=0.0022, closed=False)

    bmesh.ops.recalc_face_normals(bm_tw, faces=bm_tw.faces)
    me_tw = bpy.data.meshes.new('Packets_Twine')
    bm_tw.to_mesh(me_tw); bm_tw.free(); me_tw.update()
    for p in me_tw.polygons:
        p.use_smooth = True
    o_tw = bpy.data.objects.new('Packets_Twine', me_tw)
    scene.collection.objects.link(o_tw); o_tw.parent = root; me_tw.materials.append(mat_twine)

    # Detail_* sub-object: loose knotted twine tails dangling down the front + small blank paper tie-slip tucked under knot (NO TEXT!)
    bm_det = bmesh.new()
    tail_a = [
        Vector((-0.004, -0.005, top_z + 0.007)),
        Vector((-0.014, -0.022, top_z + 0.006)),
        Vector((-0.024, -0.039, top_z - 0.004)),
        Vector((-0.029, -0.046, top_z - 0.022)),
        Vector((-0.026, -0.049, top_z - 0.038)),
    ]
    tail_b = [
        Vector(( 0.004, -0.005, top_z + 0.007)),
        Vector(( 0.015, -0.020, top_z + 0.005)),
        Vector(( 0.022, -0.038, top_z - 0.008)),
        Vector(( 0.019, -0.045, top_z - 0.025)),
    ]
    add_twine_tube(bm_det, tail_a, rad=0.0020, closed=False)
    add_twine_tube(bm_det, tail_b, rad=0.0020, closed=False)
    bmesh.ops.recalc_face_normals(bm_det, faces=bm_det.faces)
    me_det = bpy.data.meshes.new('QN02d_Packets_Detail_TwineTails_LOD0')
    bm_det.to_mesh(me_det); bm_det.free(); me_det.update()
    for p in me_det.polygons:
        p.use_smooth = True
    o_det = bpy.data.objects.new('QN02d_Packets_Detail_TwineTails_LOD0', me_det)
    scene.collection.objects.link(o_det); o_det.parent = root; me_det.materials.append(mat_twine)

    # Socket_HangLoop Empty at top of hanging twine loop for optional hook mounting
    sock = bpy.data.objects.new('Socket_HangLoop', None)
    scene.collection.objects.link(sock)
    sock.parent = root
    sock.location = (0.0, 0.0, top_z + 0.094)
    sock.empty_display_size = 0.015

    return root, packets + [o_tw], [o_det], sock


root, main_parts, detail_parts, sock = build_packets()
bpy.context.view_layer.update()
min_z = min((o.matrix_world @ v.co).z for o in main_parts for v in o.data.vertices)
if abs(min_z) > 1e-5:
    for o in main_parts + detail_parts + [sock]:
        o.location.z -= min_z
    bpy.context.view_layer.update()

if STAGE == 'preview':
    out_b = BLEND_DIR / f'QN02d_Packets_{ROUND_TAG}.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(out_b))
    print('SAVED PACKETS PREVIEW:', out_b)

elif STAGE == 'export':
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / 'QN02d_Packets_Source.blend'))

    pre_img = PREVIEW_ROOT / 'QN02d_Packets_prebake_closeup.png'
    render_quick_view(main_parts + detail_parts, pre_img, az_deg=-24, el_deg=22, dist_mult=0.80, lens=55, res=(1024, 768))

    bpy.context.view_layer.update()
    for o in main_parts + detail_parts:
        mw = o.matrix_world.copy()
        o.parent = root
        o.matrix_world = mw
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    bpy.ops.object.select_all(action='DESELECT')
    for o in main_parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = main_parts[0]
    bpy.ops.object.join()
    main_lod0 = bpy.context.view_layer.objects.active
    main_lod0.name = 'QN02d_Packets_LOD0'
    main_lod0.data.name = 'QN02d_Packets_LOD0'

    bake_objs = [main_lod0] + detail_parts
    ensure_uv_non_overlapping(bake_objs, angle_deg=56.0, island_margin=0.013)

    tex_dir = TEXTURE_ROOT / 'QN02d_Packets'
    tex_paths = bake_pbr_atlas(bake_objs, tex_dir, prefix='QN02d_Packets', size=1024, samples=28, ao_samples=64, margin=8)

    mat_baked = make_baked_pbr_material('M_QN02d_Packets', tex_paths)
    for o in bake_objs:
        o.data.materials.clear()
        o.data.materials.append(mat_baked)

    post_img = PREVIEW_ROOT / 'QN02d_Packets_postbake_closeup.png'
    render_quick_view(bake_objs, post_img, az_deg=-24, el_deg=22, dist_mult=0.80, lens=55, res=(1024, 768))
    stitch_side_by_side([pre_img, post_img], PREVIEW_ROOT / 'QN02d_Packets_pre_vs_post_bake.png', target_h=768)

    main_lod1 = make_decimated_lod(main_lod0, 'QN02d_Packets_LOD1', 0.50, parent=root)
    main_lod2 = make_decimated_lod(main_lod0, 'QN02d_Packets_LOD2', 0.16, parent=root)
    all_det = list(detail_parts)
    for d0 in detail_parts:
        bn = d0.name.replace('_LOD0', '')
        all_det.append(make_decimated_lod(d0, f'{bn}_LOD1', 0.50, parent=root))
        all_det.append(make_decimated_lod(d0, f'{bn}_LOD2', 0.25, parent=root))

    col_obj = make_convex_collision([main_lod0], 'QN02d_Packets_Collision', parent=root, target_faces=32)

    lod0_img = PREVIEW_ROOT / 'QN02d_Packets_lod0_nodetail.png'
    lod1_img = PREVIEW_ROOT / 'QN02d_Packets_lod1_nodetail.png'
    render_quick_view([main_lod0], lod0_img, az_deg=-28, el_deg=22, dist_mult=1.50, lens=45, res=(960, 720))
    render_quick_view([main_lod1], lod1_img, az_deg=-28, el_deg=22, dist_mult=1.50, lens=45, res=(960, 720))
    stitch_side_by_side([lod0_img, lod1_img], PREVIEW_ROOT / 'QN02d_Packets_LOD0_vs_LOD1.png', target_h=720)

    exp_dir = EXPORT_ROOT / 'QN02d_Packets'
    info = export_asset_bundle(
        asset_id='QN02d_Packets',
        name_zh='包好的藥包一串（粗草紙四疊＋麻繩十字捆綁提環）',
        root_obj=root,
        lod0_objs=[main_lod0],
        lod1_objs=[main_lod1],
        lod2_objs=[main_lod2],
        detail_objs=all_det,
        col_obj=col_obj,
        tex_paths=tex_paths,
        tex_size=1024,
        min_tier='high',
        origin_desc='bottom-center at z=0 under bottom folded paper packet (Socket_HangLoop at top twine loop z=0.23m), front facing -Y',
        note='四疊手折鼓脹粗草紙藥包（每包厚薄折角各異、嚴禁文字印章），以粗麻繩十字勒緊並留頂端提掛環，附繩尾散結細節（Detail_TwineTails）。可直立擺櫃檯或掛於牆鉤。',
        reference='art/references/QN02d/props-prompt.txt (art/references/QN02c/pharmacy-01.png)',
        export_dir=exp_dir,
    )
    info['sockets_blender_xyz'] = {'Socket_HangLoop': [round(c, 4) for c in sock.location]}
    (exp_dir / 'model_info.json').write_text(json.dumps(info, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('EXPORTED PACKETS:', info['lod_totals'], 'DIMS:', info['dimensions_m'])
