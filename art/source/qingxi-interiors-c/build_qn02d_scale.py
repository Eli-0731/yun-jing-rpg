"""QN02d 銅秤・小戥子（Small Brass Steelyard Scale）正式建模、材質、烘培、LOD、碰撞與匯出腳本。
參考：`art/references/QN02b/pharmacy-02.png`、`art/references/QN02c/pharmacy-01.png`、`art/references/QN02d/props-prompt.txt`。
執行方式：
  預覽模式：blender -b --factory-startup -P build_qn02d_scale.py -- --stage preview --round v1
  匯出模式：blender -b --factory-startup -P build_qn02d_scale.py -- --stage export
"""
from pathlib import Path
from math import cos, sin, tau, pi
import json
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Vector, noise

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


def make_brass_material(name='M_QN02d_Scale_Brass_Proc'):
    """Antique apothecary brass: burnished golden edges & spun pan polish vs darkened bronze patina in recesses."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')

    co = N.new('ShaderNodeTexCoord').outputs['Object']
    pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']
    attr_pat = N.new('ShaderNodeAttribute')
    attr_pat.attribute_name = 'patina'

    n_mac = N.new('ShaderNodeTexNoise')
    n_mac.inputs['Scale'].default_value = 22.0
    n_mac.inputs['Detail'].default_value = 8.0
    n_mac.inputs['Roughness'].default_value = 0.68
    L.new(co, n_mac.inputs['Vector'])

    n_fine = N.new('ShaderNodeTexNoise')
    n_fine.inputs['Scale'].default_value = 180.0
    n_fine.inputs['Detail'].default_value = 10.0
    n_fine.inputs['Roughness'].default_value = 0.72
    L.new(co, n_fine.inputs['Vector'])

    # Tarnish / patina mask driven by vertex patina + macro blotches + crevices
    pat_mul = N.new('ShaderNodeMath'); pat_mul.operation = 'MULTIPLY'
    L.new(attr_pat.outputs['Fac'], pat_mul.inputs[0])
    L.new(n_mac.outputs['Fac'], pat_mul.inputs[1])
    mr_pat = N.new('ShaderNodeMapRange'); mr_pat.interpolation_type = 'SMOOTHSTEP'
    mr_pat.inputs['From Min'].default_value = 0.14
    mr_pat.inputs['From Max'].default_value = 0.56
    L.new(pat_mul.outputs['Value'], mr_pat.inputs['Value'])

    # Burnished warm antique brass color
    r_br = N.new('ShaderNodeValToRGB')
    el = r_br.color_ramp.elements
    el[0].position, el[0].color = 0.28, (0.42, 0.28, 0.10, 1.0)
    el[1].position, el[1].color = 0.74, (0.78, 0.58, 0.24, 1.0)
    m_el = el.new(0.50); m_el.color = (0.60, 0.43, 0.16, 1.0)
    L.new(n_mac.outputs['Fac'], r_br.inputs['Fac'])

    # Dark bronze-brown tarnish in recesses
    mix_pat = N.new('ShaderNodeMixRGB')
    L.new(mr_pat.outputs['Result'], mix_pat.inputs['Fac'])
    L.new(r_br.outputs['Color'], mix_pat.inputs['Color1'])
    mix_pat.inputs['Color2'].default_value = (0.14, 0.092, 0.042, 1.0)

    # Edge burnish via Pointiness
    r_pt = N.new('ShaderNodeValToRGB')
    pel = r_pt.color_ramp.elements
    pel[0].position, pel[0].color = 0.45, (0.62, 0.58, 0.52, 1.0)
    pel[1].position, pel[1].color = 0.57, (1.28, 1.24, 1.15, 1.0)
    pm = pel.new(0.50); pm.color = (1.0, 1.0, 1.0, 1.0)
    L.new(pt, r_pt.inputs['Fac'])

    mix_col = N.new('ShaderNodeMixRGB'); mix_col.blend_type = 'MULTIPLY'; mix_col.inputs['Fac'].default_value = 0.75
    L.new(mix_pat.outputs['Color'], mix_col.inputs['Color1'])
    L.new(r_pt.outputs['Color'], mix_col.inputs['Color2'])
    L.new(mix_col.outputs['Color'], B.inputs['Base Color'])

    # Metallic: high on clean brass (0.92), lower on tarnished patina (0.38)
    mix_met = N.new('ShaderNodeMix'); mix_met.data_type = 'FLOAT'
    L.new(mr_pat.outputs['Result'], mix_met.inputs['Factor'])
    mix_met.inputs['A'].default_value = 0.92
    mix_met.inputs['B'].default_value = 0.36
    L.new(mix_met.outputs['Result'], B.inputs['Metallic'])

    # Roughness: 0.22-0.36 burnished brass vs 0.68 patina
    r_rgh = N.new('ShaderNodeMapRange')
    r_rgh.inputs['From Min'].default_value = 0.25; r_rgh.inputs['From Max'].default_value = 0.75
    r_rgh.inputs['To Min'].default_value = 0.20; r_rgh.inputs['To Max'].default_value = 0.38
    L.new(n_fine.outputs['Fac'], r_rgh.inputs['Value'])
    mix_rgh = N.new('ShaderNodeMix'); mix_rgh.data_type = 'FLOAT'
    L.new(mr_pat.outputs['Result'], mix_rgh.inputs['Factor'])
    L.new(r_rgh.outputs['Result'], mix_rgh.inputs['A'])
    mix_rgh.inputs['B'].default_value = 0.68
    L.new(mix_rgh.outputs['Result'], B.inputs['Roughness'])

    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.24
    bump.inputs['Distance'].default_value = 0.0008
    L.new(n_fine.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], B.inputs['Normal'])
    return mat


def make_wood_material(name: str, axis='X', dark=True):
    """Directional aged wood (dark walnut stand or warm aged ivory-boxwood graduated beam)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    co = N.new('ShaderNodeTexCoord').outputs['Object']
    pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']

    idx = 'XYZ'.index(axis)
    def st(along, across):
        v = [across, across, across]
        v[idx] = along
        return tuple(v)

    def wn(sc_xyz, sc, det, rgh):
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = sc_xyz
        L.new(co, mp.inputs['Vector'])
        tn = N.new('ShaderNodeTexNoise')
        tn.inputs['Scale'].default_value = sc; tn.inputs['Detail'].default_value = det; tn.inputs['Roughness'].default_value = rgh
        L.new(mp.outputs['Vector'], tn.inputs['Vector'])
        return tn.outputs['Fac']

    g1 = wn(st(3.2, 95.0), 1.6, 10.0, 0.66)
    g2 = wn(st(1.4, 28.0), 1.4, 5.0, 0.55)
    g3 = wn((6.0, 6.0, 6.0), 1.8, 4.0, 0.60)

    m1 = N.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; m1.inputs[1].default_value = 0.48; L.new(g1, m1.inputs[0])
    m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = 0.32; L.new(g2, m2.inputs[0])
    m3 = N.new('ShaderNodeMath'); m3.operation = 'MULTIPLY'; m3.inputs[1].default_value = 0.20; L.new(g3, m3.inputs[0])
    a1 = N.new('ShaderNodeMath'); a1.operation = 'ADD'; L.new(m1.outputs[0], a1.inputs[0]); L.new(m2.outputs[0], a1.inputs[1])
    a2 = N.new('ShaderNodeMath'); a2.operation = 'ADD'; L.new(a1.outputs[0], a2.inputs[0]); L.new(m3.outputs[0], a2.inputs[1])

    r_w = N.new('ShaderNodeValToRGB')
    el = r_w.color_ramp.elements
    if dark:
        el[0].position, el[0].color = 0.34, (0.028, 0.013, 0.006, 1.0)
        el[1].position, el[1].color = 0.68, (0.165, 0.082, 0.034, 1.0)
        me = el.new(0.51); me.color = (0.082, 0.038, 0.015, 1.0)
    else:
        # Warm aged boxwood / antique bone-ivory steelyard beam (high contrast with dark brass dots & dark walnut stand!)
        el[0].position, el[0].color = 0.32, (0.26, 0.19, 0.10, 1.0)
        el[1].position, el[1].color = 0.70, (0.56, 0.46, 0.30, 1.0)
        me = el.new(0.51); me.color = (0.42, 0.33, 0.19, 1.0)
    L.new(a2.outputs['Value'], r_w.inputs['Fac'])

    r_pt = N.new('ShaderNodeValToRGB')
    pel = r_pt.color_ramp.elements
    pel[0].position, pel[0].color = 0.45, (0.58, 0.55, 0.52, 1.0)
    pel[1].position, pel[1].color = 0.57, (1.28, 1.24, 1.18, 1.0)
    pm = pel.new(0.50); pm.color = (1.0, 1.0, 1.0, 1.0)
    L.new(pt, r_pt.inputs['Fac'])

    mx = N.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs['Fac'].default_value = 0.85
    L.new(r_w.outputs['Color'], mx.inputs['Color1'])
    L.new(r_pt.outputs['Color'], mx.inputs['Color2'])
    L.new(mx.outputs['Color'], B.inputs['Base Color'])

    B.inputs['Metallic'].default_value = 0.0
    r_rgh = N.new('ShaderNodeMapRange')
    r_rgh.inputs['From Min'].default_value = 0.3; r_rgh.inputs['From Max'].default_value = 0.7
    r_rgh.inputs['To Min'].default_value = 0.34 if not dark else 0.40
    r_rgh.inputs['To Max'].default_value = 0.58 if not dark else 0.68
    L.new(g2, r_rgh.inputs['Value'])
    L.new(r_rgh.outputs['Result'], B.inputs['Roughness'])

    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.36
    bump.inputs['Distance'].default_value = 0.0012
    L.new(g1, bump.inputs['Height'])
    L.new(bump.outputs['Normal'], B.inputs['Normal'])
    return mat


def make_cord_material(name='M_QN02d_Scale_Cord_Proc'):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    co = N.new('ShaderNodeTexCoord').outputs['Object']
    n1 = N.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = 180.0; n1.inputs['Detail'].default_value = 8.0; n1.inputs['Roughness'].default_value = 0.80
    L.new(co, n1.inputs['Vector'])
    r = N.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = 0.30, (0.16, 0.12, 0.068, 1.0)
    r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = 0.74, (0.40, 0.32, 0.20, 1.0)
    L.new(n1.outputs['Fac'], r.inputs['Fac'])
    L.new(r.outputs['Color'], B.inputs['Base Color'])
    B.inputs['Metallic'].default_value = 0.0
    B.inputs['Roughness'].default_value = 0.90
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.65; bump.inputs['Distance'].default_value = 0.0012
    L.new(n1.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], B.inputs['Normal'])
    return mat


def add_revolve_to_bm(bm, pat_list, center, axis, profile, n_seg=48):
    """Add a closed revolved lathe piece around Z or X into bmesh with per-vertex patina attribute."""
    # profile: list of (coord_along_axis, radius, patina)
    rings = []
    for pos, rad, pat in profile:
        if rad <= 1e-5:
            p = center + (Vector((0, 0, pos)) if axis == 'Z' else Vector((pos, 0, 0)))
            v = bm.verts.new(p)
            pat_list.append(pat)
            rings.append([v])
        else:
            ring = []
            for i in range(n_seg):
                a = tau * i / n_seg
                if axis == 'Z':
                    p = center + Vector((rad * cos(a), rad * sin(a), pos))
                else:
                    p = center + Vector((pos, rad * cos(a), rad * sin(a)))
                ring.append(bm.verts.new(p))
                pat_list.append(pat)
            rings.append(ring)

    for j in range(len(rings) - 1):
        r0, r1 = rings[j], rings[j + 1]
        if len(r0) == 1 and len(r1) > 1:
            for i in range(n_seg):
                k = (i + 1) % n_seg
                bm.faces.new((r0[0], r1[k], r1[i]))
        elif len(r1) == 1 and len(r0) > 1:
            for i in range(n_seg):
                k = (i + 1) % n_seg
                bm.faces.new((r0[i], r0[k], r1[0]))
        elif len(r0) > 1 and len(r1) > 1:
            for i in range(n_seg):
                k = (i + 1) % n_seg
                bm.faces.new((r0[i], r0[k], r1[k], r1[i]))


def add_tube_to_bm(bm, pts, rad, n_seg=10, closed=False, pat_list=None, pat_val=0.35, twist_amp=0.0):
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
            tw = 1.0 + twist_amp * sin(3 * a + idx * 1.1)
            ring.append(bm.verts.new(p + (side * cos(a) + up * sin(a)) * (rad * tw)))
            if pat_list is not None:
                pat_list.append(pat_val)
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


def add_hewn_block(bm, center, size, bevel=0.0022, seed=1.0):
    """Subtle hand-worn chamfered hardwood block (zero sterile CG sharp cube)."""
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res['verts']
    for v in verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    edges = list({e for v in verts for e in v.link_edges})
    bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=2, affect='EDGES', clamp_overlap=True)
    # Apply subtle hand-worn irregularity + translate
    all_v = list({v for f in bm.faces for v in f.verts if v.co.length < max(size) * 2})
    for v in verts:
        pass
    # Transform newly created geometry only via bounding pass
    return


def make_chamfered_box_obj(name, center, size, mat, parent, bevel=0.0025, wob=0.00035, seed=1.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES', clamp_overlap=True)
    for v in bm.verts:
        # Keep bottom z=-size[2]/2 flat so base rests cleanly at z=0
        if v.co.z > -size[2] * 0.45:
            nv = noise.noise(Vector((v.co.x * 28.0 + seed, v.co.y * 28.0 - seed, v.co.z * 28.0)))
            v.co += Vector((nv * wob, nv * wob * 0.8, nv * wob * 0.5))
        v.co += Vector(center)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free(); me.update()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    o.parent = parent
    me.materials.append(mat)
    return o


def build_scale():
    root = bpy.data.objects.new('QN02d_Scale', None)
    scene.collection.objects.link(root)
    root.empty_display_size = 0.025

    mat_brass = make_brass_material()
    mat_wood_x = make_wood_material('M_QN02d_Scale_WoodX_Proc', axis='X', dark=True)
    mat_wood_z = make_wood_material('M_QN02d_Scale_WoodZ_Proc', axis='Z', dark=True)
    mat_beam = make_wood_material('M_QN02d_Scale_Beam_Proc', axis='X', dark=True)   # 12-09: dark beam, as in scale-three-view-cand-4
    mat_cord = make_cord_material()

    # 12-09 (scale-three-view-cand-4): plain block base, square post, crossbar on top; the beam hangs on a cord
    # under the crossbar in front of the post (y = Y_HANG), not on a pivot through the post
    stand_x = 0.032
    base_lo = make_chamfered_box_obj(
        'Scale_Base', (stand_x, 0.0, 0.0165), (0.130, 0.086, 0.033),
        mat_wood_x, root, bevel=0.0030, wob=0.00035, seed=1.1
    )
    o_post = make_chamfered_box_obj(
        'Scale_Post', (stand_x, 0.0, 0.1595), (0.022, 0.022, 0.259),
        mat_wood_z, root, bevel=0.0022, wob=0.00030, seed=2.4
    )   # z 0.030 .. 0.289, 3 mm into the base
    fulc_x = -0.022  # where the steelyard beam hangs
    beam_z = 0.235   # beam centreline
    cross_z = 0.300
    o_arm = make_chamfered_box_obj(
        'Scale_Crossbar', (-0.002, -0.010, cross_z), (0.132, 0.040, 0.022),
        mat_wood_x, root, bevel=0.0024, wob=0.0002, seed=4.7
    )   # x -0.068 .. 0.064, y -0.030 .. 0.010, z 0.289 .. 0.311; sits 1 mm down over the post top

    # 3. Graduated aged boxwood/ivory steelyard beam (x from -0.150 short pan end to +0.178 long graduated tail)
    bm_beam = bmesh.new()
    beam_prof = [
        (-0.150, 0.0000, 0.0),
        (-0.149, 0.0046, 0.0),
        (-0.075, 0.0052, 0.0),
        (fulc_x, 0.0056, 0.0),
        ( 0.030, 0.0049, 0.0),
        ( 0.095, 0.0041, 0.0),
        ( 0.160, 0.0033, 0.0),
        ( 0.175, 0.0029, 0.0),
        ( 0.177, 0.0000, 0.0),
    ]
    dummy_b = []
    add_revolve_to_bm(bm_beam, dummy_b, Vector((0.0, 0.0, beam_z)), 'X', beam_prof, n_seg=24)
    bmesh.ops.recalc_face_normals(bm_beam, faces=bm_beam.faces)
    me_beam = bpy.data.meshes.new('Scale_Beam')
    bm_beam.to_mesh(me_beam); bm_beam.free(); me_beam.update()
    for p in me_beam.polygons:
        p.use_smooth = True
    o_beam = bpy.data.objects.new('Scale_Beam', me_beam)
    scene.collection.objects.link(o_beam); o_beam.parent = root; me_beam.materials.append(mat_beam)

    # 4. ALL Antique Brass hardware (pan, 3 rim eyelets, top suspension hook, fulcrum bracket/rings,
    #    beam end ferrules, 24 tiny inlaid graduation pin-dots [NO TEXT!], post brass collar, sliding counterweight)
    bm_br = bmesh.new()
    pat_br = []

    # 4a. Shallow dished antique brass weighing pan at (pan_x, 0, pan_z), diameter 0.112 m
    pan_x = -0.132
    pan_z = 0.070
    pan_prof = [
        (0.0000, 0.0000, 0.65),
        (0.0000, 0.0220, 0.58),
        (0.0018, 0.0360, 0.45),
        (0.0062, 0.0475, 0.35),
        (0.0135, 0.0545, 0.25),
        (0.0172, 0.0570, 0.14),  # rolled burnished rim lip
        (0.0188, 0.0562, 0.10),
        (0.0175, 0.0538, 0.12),
        (0.0128, 0.0508, 0.18),  # bright polished inside dish
        (0.0068, 0.0430, 0.15),
        (0.0032, 0.0310, 0.12),
        (0.0022, 0.0140, 0.12),
        (0.0020, 0.0000, 0.12),
    ]
    add_revolve_to_bm(bm_br, pat_br, Vector((pan_x, 0.0, pan_z)), 'Z', pan_prof, n_seg=48)

    # 4b. Three small forged brass rim eyelet loops at 120° around the pan rim
    eyelet_top_pts = []
    for k in range(3):
        ang = math.radians(30 + k * 120)
        ex = pan_x + 0.0558 * cos(ang)
        ey = 0.0558 * sin(ang)
        ez = pan_z + 0.0185
        # Vertical tiny brass loop ring sitting on the pan rim
        loop_pts = []
        r_vec = Vector((cos(ang), sin(ang), 0.0))
        t_vec = Vector((-sin(ang), cos(ang), 0.0))
        for j in range(12):
            th = tau * j / 12
            loop_pts.append(Vector((ex, ey, ez + 0.0028)) + r_vec * (0.0030 * cos(th)) + Vector((0, 0, 0.0030 * sin(th))))
        add_tube_to_bm(bm_br, loop_pts, rad=0.0011, n_seg=8, closed=True, pat_list=pat_br, pat_val=0.45)
        eyelet_top_pts.append(Vector((ex, ey, ez + 0.0052)))

    # 4c. Brass end ferrules & suspension collar on steelyard beam (left pan end, fulcrum, right tip)
    # Left end ferrule + pan hook collar
    add_revolve_to_bm(bm_br, pat_br, Vector((0.0, 0.0, beam_z)), 'X', [
        (-0.152, 0.0000, 0.35), (-0.151, 0.0066, 0.22), (-0.124, 0.0070, 0.22), (-0.123, 0.0052, 0.45)   # 12-09: >= 1.5 mm proud of the beam
    ], n_seg=24)
    # Right tip ferrule
    add_revolve_to_bm(bm_br, pat_br, Vector((0.0, 0.0, beam_z)), 'X', [
        (0.158, 0.0032, 0.45), (0.159, 0.0050, 0.20), (0.178, 0.0046, 0.18), (0.179, 0.0000, 0.25)
    ], n_seg=24)
    # Fulcrum brass pivot band + upper suspension ring linking cleanly into arm_z brass bracket
    add_revolve_to_bm(bm_br, pat_br, Vector((0.0, 0.0, beam_z)), 'X', [
        (fulc_x - 0.009, 0.0052, 0.55), (fulc_x - 0.008, 0.0074, 0.25),
        (fulc_x + 0.008, 0.0074, 0.25), (fulc_x + 0.009, 0.0052, 0.55),
    ], n_seg=24)
    # Brass suspension loop from fulcrum band up to arm_z bracket
    susp_ring = [Vector((fulc_x + 0.005 * cos(tau * j / 16), 0.0, beam_z + 0.011 + 0.008 * sin(tau * j / 16))) for j in range(16)]
    add_tube_to_bm(bm_br, susp_ring, rad=0.0014, n_seg=8, closed=True, pat_list=pat_br, pat_val=0.35)
    # Pan top brass ring under left ferrule (x = pan_x)
    pan_top_hook = Vector((pan_x, 0.0, beam_z - 0.013))
    hook_ring = [Vector((pan_x + 0.0055 * cos(tau * j / 14), 0.0, beam_z - 0.0085 + 0.0065 * sin(tau * j / 14))) for j in range(14)]
    add_tube_to_bm(bm_br, hook_ring, rad=0.0014, n_seg=8, closed=True, pat_list=pat_br, pat_val=0.32)

    # 4d. 22 tiny inlaid brass graduation pin-dots along the front (-Y) and top (+Z) of the tapered beam (NO TEXT!)
    for idx in range(22):
        gx = 0.002 + idx * 0.0070
        if abs(gx - 0.104) < 0.006:   # 12-09: no star-dot under the weight cord's loop (they touched within 1 mm)
            continue
        # Interpolate beam radius at gx
        t_b = (gx - fulc_x) / (0.175 - fulc_x)
        r_b = 0.0055 * (1.0 - t_b) + 0.0029 * t_b
        # Slightly larger marker pin every 5th graduation (traditional star-dot 秤星 rhythm, NO numerals!)
        pin_r = 0.00105 if (idx % 5 == 0) else 0.00070
        for ny, nz in ((-1.0, 0.0), (0.0, 1.0)):
            res = bmesh.ops.create_icosphere(bm_br, subdivisions=1, radius=pin_r)
            for v in res['verts']:
                v.co += Vector((gx, ny * (r_b + 0.0002), beam_z + nz * (r_b + 0.0002)))
                pat_br.append(0.12)

    # 4e. Sliding antique brass counterweight (秤砣) hanging at x = +0.104 m, z = 0.156 m
    wt_x = 0.104
    wt_z = 0.150
    wt_prof = [   # 12-09: pear-shaped weight (scale-three-view-cand-4)
        (0.0000, 0.0000, 0.50),
        (0.0000, 0.0060, 0.42),
        (0.0025, 0.0105, 0.25),
        (0.0085, 0.0128, 0.20),
        (0.0160, 0.0118, 0.22),
        (0.0235, 0.0078, 0.30),
        (0.0290, 0.0048, 0.38),
        (0.0325, 0.0036, 0.35),
        (0.0345, 0.0000, 0.35),
    ]
    add_revolve_to_bm(bm_br, pat_br, Vector((wt_x, 0.0, wt_z)), 'Z', wt_prof, n_seg=32)
    # Weight top brass eyelet loop
    wt_ring = [Vector((wt_x + 0.0036 * cos(tau * j / 12), 0.0, wt_z + 0.035 + 0.0036 * sin(tau * j / 12))) for j in range(12)]
    add_tube_to_bm(bm_br, wt_ring, rad=0.0011, n_seg=8, closed=True, pat_list=pat_br, pat_val=0.35)

    bmesh.ops.recalc_face_normals(bm_br, faces=bm_br.faces)
    me_br = bpy.data.meshes.new('Scale_Brass')
    bm_br.to_mesh(me_br); bm_br.free(); me_br.update()
    for p in me_br.polygons:
        p.use_smooth = True
    set_attr(me_br, 'patina', pat_br)
    o_brass = bpy.data.objects.new('Scale_Brass', me_br)
    scene.collection.objects.link(o_brass); o_brass.parent = root; me_br.materials.append(mat_brass)

    # 5. Braided hemp suspension cords (3 taut pan cords + sliding weight cord loop)
    bm_cd = bmesh.new()
    for pt_eye in eyelet_top_pts:
        # 5-point gentle taut cord from pan rim eyelet up to pan_top_hook
        cord_pts = [pt_eye.lerp(pan_top_hook + Vector((0, 0, -0.0022)), s / 6.0) for s in range(7)]   # 12-09: ends inside the ring's tube
        add_tube_to_bm(bm_cd, cord_pts, rad=0.0012, n_seg=8, closed=False, twist_amp=0.14)

    # Weight suspension cord: wraps around tapered beam at wt_x and drops to weight eyelet
    wt_loop = [Vector((wt_x, 0.0048 * cos(tau * j / 12), beam_z + 0.0048 * sin(tau * j / 12))) for j in range(12)]
    add_tube_to_bm(bm_cd, wt_loop, rad=0.0012, n_seg=8, closed=True, twist_amp=0.12)
    wt_drop = [
        Vector((wt_x, 0.0, beam_z - 0.0045)),
        Vector((wt_x, 0.0005, (beam_z + wt_z + 0.036) * 0.5)),
        Vector((wt_x, 0.0, wt_z + 0.037)),
    ]
    add_tube_to_bm(bm_cd, wt_drop, rad=0.0012, n_seg=8, closed=False, twist_amp=0.14)

    # hanging cord from the fulcrum ring up into the crossbar (12-09)
    add_tube_to_bm(bm_cd, [Vector((fulc_x, 0.0, beam_z + 0.0245)), Vector((fulc_x, 0.0, beam_z + 0.045)),
                           Vector((fulc_x, 0.0, cross_z - 0.006))], rad=0.0013, n_seg=8, closed=False, twist_amp=0.14)

    bmesh.ops.recalc_face_normals(bm_cd, faces=bm_cd.faces)
    me_cd = bpy.data.meshes.new('Scale_Cords')
    bm_cd.to_mesh(me_cd); bm_cd.free(); me_cd.update()
    for p in me_cd.polygons:
        p.use_smooth = True
    o_cord = bpy.data.objects.new('Scale_Cords', me_cd)
    scene.collection.objects.link(o_cord); o_cord.parent = root; me_cd.materials.append(mat_cord)

    # 6. Detail_* sub-object: two small spare brass calibration weights resting on the wooden base plinth (z=0.033)
    bm_det = bmesh.new()
    pat_det = []
    for wx, wy, sc in ((stand_x - 0.028, -0.016, 0.62), (stand_x - 0.013, -0.022, 0.45)):
        # Seat cleanly at z=0.0324 (0.6 mm into BaseHi top at 0.033 so 0 gap and >0.5 mm away from coplanar plane!)
        z0 = 0.0324
        sp_prof = [
            (0.0000, 0.0000, 0.55), (0.0000, 0.0095 * sc, 0.45),
            (0.0020 * sc, 0.0110 * sc, 0.25), (0.0150 * sc, 0.0102 * sc, 0.20),
            (0.0210 * sc, 0.0075 * sc, 0.28), (0.0250 * sc, 0.0082 * sc, 0.18),
            (0.0280 * sc, 0.0035 * sc, 0.30), (0.0290 * sc, 0.0000, 0.30),
        ]
        add_revolve_to_bm(bm_det, pat_det, Vector((wx, wy, z0)), 'Z', sp_prof, n_seg=24)
    bmesh.ops.recalc_face_normals(bm_det, faces=bm_det.faces)
    me_det = bpy.data.meshes.new('QN02d_Scale_Detail_SpareWeights_LOD0')
    bm_det.to_mesh(me_det); bm_det.free(); me_det.update()
    for p in me_det.polygons:
        p.use_smooth = True
    set_attr(me_det, 'patina', pat_det)
    o_det = bpy.data.objects.new('QN02d_Scale_Detail_SpareWeights_LOD0', me_det)
    scene.collection.objects.link(o_det); o_det.parent = root; me_det.materials.append(mat_brass)

    Y_HANG = -0.022   # everything that hangs sits in front of the post, under the crossbar's front half
    for o in (o_beam, o_brass, o_cord):
        o.location.y = Y_HANG
    main_parts = [base_lo, o_post, o_arm, o_beam, o_brass, o_cord]
    return root, main_parts, [o_det]


import math
root, main_parts, detail_parts = build_scale()

# Ensure bottom sits cleanly on z=0
bpy.context.view_layer.update()
min_z = min((o.matrix_world @ v.co).z for o in main_parts for v in o.data.vertices)
if abs(min_z) > 1e-5:
    for o in main_parts + detail_parts:
        o.location.z -= min_z
    bpy.context.view_layer.update()

if STAGE == 'preview':
    out_b = BLEND_DIR / f'QN02d_Scale_{ROUND_TAG}.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(out_b))
    print('SAVED SCALE PREVIEW:', out_b)

elif STAGE == 'export':
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / 'QN02d_Scale_Source.blend'))

    pre_img = PREVIEW_ROOT / 'QN02d_Scale_prebake_closeup.png'
    render_quick_view(main_parts + detail_parts, pre_img, az_deg=-22, el_deg=16, dist_mult=0.78, lens=55, res=(1024, 768))

    # Flatten transforms & join main parts into QN02d_Scale_LOD0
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
    main_lod0.name = 'QN02d_Scale_LOD0'
    main_lod0.data.name = 'QN02d_Scale_LOD0'

    bake_objs = [main_lod0] + detail_parts
    ensure_uv_non_overlapping(bake_objs, angle_deg=56.0, island_margin=0.013)

    tex_dir = TEXTURE_ROOT / 'QN02d_Scale'
    tex_paths = bake_pbr_atlas(bake_objs, tex_dir, prefix='QN02d_Scale', size=1024, samples=28, ao_samples=64, margin=8)

    mat_baked = make_baked_pbr_material('M_QN02d_Scale', tex_paths)
    for o in bake_objs:
        o.data.materials.clear()
        o.data.materials.append(mat_baked)

    post_img = PREVIEW_ROOT / 'QN02d_Scale_postbake_closeup.png'
    render_quick_view(bake_objs, post_img, az_deg=-22, el_deg=16, dist_mult=0.78, lens=55, res=(1024, 768))
    stitch_side_by_side([pre_img, post_img], PREVIEW_ROOT / 'QN02d_Scale_pre_vs_post_bake.png', target_h=768)

    main_lod1 = make_decimated_lod(main_lod0, 'QN02d_Scale_LOD1', 0.50, parent=root)
    main_lod2 = make_decimated_lod(main_lod0, 'QN02d_Scale_LOD2', 0.16, parent=root)
    all_det = list(detail_parts)
    for d0 in detail_parts:
        bn = d0.name.replace('_LOD0', '')
        all_det.append(make_decimated_lod(d0, f'{bn}_LOD1', 0.50, parent=root))
        all_det.append(make_decimated_lod(d0, f'{bn}_LOD2', 0.25, parent=root))

    col_obj = make_convex_collision([main_lod0], 'QN02d_Scale_Collision', parent=root, target_faces=40)

    lod0_img = PREVIEW_ROOT / 'QN02d_Scale_lod0_nodetail.png'
    lod1_img = PREVIEW_ROOT / 'QN02d_Scale_lod1_nodetail.png'
    render_quick_view([main_lod0], lod0_img, az_deg=-25, el_deg=16, dist_mult=1.55, lens=45, res=(960, 720))
    render_quick_view([main_lod1], lod1_img, az_deg=-25, el_deg=16, dist_mult=1.55, lens=45, res=(960, 720))
    stitch_side_by_side([lod0_img, lod1_img], PREVIEW_ROOT / 'QN02d_Scale_LOD0_vs_LOD1.png', target_h=720)

    exp_dir = EXPORT_ROOT / 'QN02d_Scale'
    info = export_asset_bundle(
        asset_id='QN02d_Scale',
        name_zh='小銅秤／戥子（連木座架、三繩銅盤、銅砣）',
        root_obj=root,
        lod0_objs=[main_lod0],
        lod1_objs=[main_lod1],
        lod2_objs=[main_lod2],
        detail_objs=all_det,
        col_obj=col_obj,
        tex_paths=tex_paths,
        tex_size=1024,
        min_tier='standard',
        origin_desc='bottom-center at z=0 under wooden plinth base, front facing -Y',
        note='藥鋪櫃檯用小銅秤／戥子：深色舊木階梯底座與立架、骨黃漸縮秤桿配銅星點刻度（無文字）、三條細麻繩懸吊淺圓銅秤盤與活動銅砣，座上附兩枚備用小銅砝碼（Detail_SpareWeights）。',
        reference='art/references/QN02d/props-prompt.txt (art/references/QN02b/pharmacy-02.png, art/references/QN02c/pharmacy-01.png)',
        export_dir=exp_dir,
    )
    print('EXPORTED SCALE:', info['lod_totals'], 'DIMS:', info['dimensions_m'])
