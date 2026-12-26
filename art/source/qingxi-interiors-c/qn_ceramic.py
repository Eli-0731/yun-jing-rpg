"""Shared ceramic helpers for the 12/07 QN batch-two pottery (QN03c tea set, QN04c pottery goods), lifted from
build_qn02d_jars.py: the stoneware glaze material (drips, crackle, unglazed foot, rim wear, glaze chips; driven by the
point attributes unglazed / rim_wear / glaze_chip), the hemp-cord and paper-seal materials, and revolve() (a thrown
profile in millimetres turned into a mesh). Import it after the build script has reset the scene.
"""
from math import cos, sin, tau, pi, atan2
import bpy
import bmesh
import numpy as np
from mathutils import Vector, noise


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / max(e1 - e0, 1e-8)))
    return t * t * (3.0 - 2.0 * t)


def set_attr(mesh, name, vals):
    a = mesh.attributes.new(name, 'FLOAT', 'POINT')
    a.data.foreach_set('value', np.array(vals, dtype=np.float32))


def make_ceramic_material(
    name: str,
    glaze_dark: tuple,
    glaze_mid: tuple,
    glaze_light: tuple,
    clay_col: tuple,
    rough_lo: float,
    rough_hi: float,
    crackle: float = 0.0,
    drip_strength: float = 0.45,
    speck_strength: float = 0.35,
    seed_off: float = 0.0,
):
    """Hand-thrown Chinese stoneware glaze with unglazed gritty clay foot ring (露胎), throwing ribs, drips, crackle & rim wear."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')

    tc = N.new('ShaderNodeTexCoord')
    obj_co = tc.outputs['Object']

    # Offset object coords by seed_off so each jar has distinct texture patterns
    mp_seed = N.new('ShaderNodeMapping')
    mp_seed.inputs['Location'].default_value = (seed_off * 1.7, seed_off * 2.3, seed_off * 0.9)
    L.new(obj_co, mp_seed.inputs['Vector'])
    co = mp_seed.outputs['Vector']

    attr_foot = N.new('ShaderNodeAttribute')
    attr_foot.attribute_name = 'unglazed'
    attr_rim = N.new('ShaderNodeAttribute')
    attr_rim.attribute_name = 'rim_wear'
    attr_chip = N.new('ShaderNodeAttribute')
    attr_chip.attribute_name = 'glaze_chip'

    # 1. Multi-scale mottled kiln-glaze noise (macro clouds + medium organic pooling — NOT uniform vertical stripes)
    n_macro = N.new('ShaderNodeTexNoise')
    n_macro.inputs['Scale'].default_value = 9.5
    n_macro.inputs['Detail'].default_value = 8.0
    n_macro.inputs['Roughness'].default_value = 0.68
    L.new(co, n_macro.inputs['Vector'])

    n_cloud = N.new('ShaderNodeTexNoise')
    n_cloud.inputs['Scale'].default_value = 26.0
    n_cloud.inputs['Detail'].default_value = 10.0
    n_cloud.inputs['Roughness'].default_value = 0.74
    L.new(co, n_cloud.inputs['Vector'])

    # 2. Subtle organic vertical glaze drips (mild stretch, masked softly so it doesn't look like vertical paint stripes)
    mp_drip = N.new('ShaderNodeMapping')
    mp_drip.inputs['Scale'].default_value = (18.0, 18.0, 5.5)
    L.new(co, mp_drip.inputs['Vector'])
    n_drip = N.new('ShaderNodeTexNoise')
    n_drip.inputs['Scale'].default_value = 1.6
    n_drip.inputs['Detail'].default_value = 8.0
    n_drip.inputs['Roughness'].default_value = 0.70
    L.new(mp_drip.outputs['Vector'], n_drip.inputs['Vector'])

    # 3. Fine stoneware iron-mineral speckles & kiln iron-spots (warped slightly for organic flecks)
    v_speck = N.new('ShaderNodeTexVoronoi')
    v_speck.inputs['Scale'].default_value = 220.0
    L.new(co, v_speck.inputs['Vector'])

    v_spot = N.new('ShaderNodeTexVoronoi')
    v_spot.inputs['Scale'].default_value = 95.0
    L.new(co, v_spot.inputs['Vector'])

    # 4. Horizontal wheel-throwing striations (stretched in XY, fine in Z)
    mp_rib = N.new('ShaderNodeMapping')
    mp_rib.inputs['Scale'].default_value = (2.2, 2.2, 130.0)
    L.new(co, mp_rib.inputs['Vector'])
    n_rib = N.new('ShaderNodeTexNoise')
    n_rib.inputs['Scale'].default_value = 1.15
    n_rib.inputs['Detail'].default_value = 6.0
    n_rib.inputs['Roughness'].default_value = 0.55
    L.new(mp_rib.outputs['Vector'], n_rib.inputs['Vector'])

    # 5. Gritty sandy clay texture for unglazed foot ring (露胎)
    n_clay = N.new('ShaderNodeTexNoise')
    n_clay.inputs['Scale'].default_value = 240.0
    n_clay.inputs['Detail'].default_value = 10.0
    n_clay.inputs['Roughness'].default_value = 0.80
    L.new(co, n_clay.inputs['Vector'])

    # Combine macro + medium kiln clouds + subtle vertical drip into glaze factor
    mix_mc = N.new('ShaderNodeMix')
    mix_mc.data_type = 'FLOAT'
    mix_mc.inputs['Factor'].default_value = 0.42
    L.new(n_macro.outputs['Fac'], mix_mc.inputs['A'])
    L.new(n_cloud.outputs['Fac'], mix_mc.inputs['B'])

    mix_f = N.new('ShaderNodeMix')
    mix_f.data_type = 'FLOAT'
    mix_f.inputs['Factor'].default_value = drip_strength * 0.45
    L.new(mix_mc.outputs['Result'], mix_f.inputs['A'])
    L.new(n_drip.outputs['Fac'], mix_f.inputs['B'])

    r_glaze = N.new('ShaderNodeValToRGB')
    el = r_glaze.color_ramp.elements
    el[0].position, el[0].color = 0.30, (*glaze_dark, 1.0)
    el[1].position, el[1].color = 0.72, (*glaze_light, 1.0)
    m_el = el.new(0.51)
    m_el.color = (*glaze_mid, 1.0)
    L.new(mix_f.outputs['Result'], r_glaze.inputs['Fac'])

    col = r_glaze.outputs['Color']

    # Medium-scale dark kiln mottling breakup
    r_mottle = N.new('ShaderNodeValToRGB')
    r_mottle.color_ramp.elements[0].position, r_mottle.color_ramp.elements[0].color = 0.28, (0.64, 0.62, 0.58, 1.0)
    r_mottle.color_ramp.elements[1].position, r_mottle.color_ramp.elements[1].color = 0.74, (1.22, 1.20, 1.16, 1.0)
    L.new(n_cloud.outputs['Fac'], r_mottle.inputs['Fac'])
    mix_mot = N.new('ShaderNodeMixRGB')
    mix_mot.blend_type = 'MULTIPLY'
    mix_mot.inputs['Fac'].default_value = 0.75
    L.new(col, mix_mot.inputs['Color1'])
    L.new(r_mottle.outputs['Color'], mix_mot.inputs['Color2'])
    col = mix_mot.outputs['Color']

    # Two scales of iron-mineral dark flecks & pinholes (crisp stoneware iron spots like jars-scene-01.png!)
    mr_sp = N.new('ShaderNodeMapRange')
    mr_sp.interpolation_type = 'SMOOTHSTEP'
    mr_sp.inputs['From Min'].default_value = 0.0
    mr_sp.inputs['From Max'].default_value = 0.18
    mr_sp.inputs['To Min'].default_value = speck_strength
    mr_sp.inputs['To Max'].default_value = 0.0
    L.new(v_speck.outputs['Distance'], mr_sp.inputs['Value'])

    mr_sp2 = N.new('ShaderNodeMapRange')
    mr_sp2.interpolation_type = 'SMOOTHSTEP'
    mr_sp2.inputs['From Min'].default_value = 0.0
    mr_sp2.inputs['From Max'].default_value = 0.12
    mr_sp2.inputs['To Min'].default_value = min(0.95, speck_strength * 1.15)
    mr_sp2.inputs['To Max'].default_value = 0.0
    L.new(v_spot.outputs['Distance'], mr_sp2.inputs['Value'])

    sp_max = N.new('ShaderNodeMath')
    sp_max.operation = 'MAXIMUM'
    L.new(mr_sp.outputs['Result'], sp_max.inputs[0])
    L.new(mr_sp2.outputs['Result'], sp_max.inputs[1])

    mix_sp = N.new('ShaderNodeMixRGB')
    L.new(sp_max.outputs['Value'], mix_sp.inputs['Fac'])
    L.new(col, mix_sp.inputs['Color1'])
    mix_sp.inputs['Color2'].default_value = (0.025, 0.017, 0.011, 1.0)
    col = mix_sp.outputs['Color']

    # Delicate hairline antique glaze craze (開片) — legible at closeup, soft patchy opacity, minimal bump
    crk_height = None
    if crackle > 0.01:
        v_crk = N.new('ShaderNodeTexVoronoi')
        v_crk.feature = 'DISTANCE_TO_EDGE'
        v_crk.inputs['Scale'].default_value = 128.0
        L.new(co, v_crk.inputs['Vector'])

        mr_crk = N.new('ShaderNodeMapRange')
        mr_crk.interpolation_type = 'SMOOTHSTEP'
        mr_crk.inputs['From Min'].default_value = 0.0
        mr_crk.inputs['From Max'].default_value = 0.028
        mr_crk.inputs['To Min'].default_value = crackle * 0.55
        mr_crk.inputs['To Max'].default_value = 0.0
        L.new(v_crk.outputs['Distance'], mr_crk.inputs['Value'])

        # Modulate craze visibility softly by macro cloud
        crk_mod = N.new('ShaderNodeMath')
        crk_mod.operation = 'MULTIPLY'
        L.new(mr_crk.outputs['Result'], crk_mod.inputs[0])
        L.new(n_macro.outputs['Fac'], crk_mod.inputs[1])

        mix_crk = N.new('ShaderNodeMixRGB')
        mix_crk.blend_type = 'MULTIPLY'
        L.new(crk_mod.outputs['Value'], mix_crk.inputs['Fac'])
        L.new(col, mix_crk.inputs['Color1'])
        mix_crk.inputs['Color2'].default_value = (0.38, 0.35, 0.28, 1.0)
        col = mix_crk.outputs['Color']
        crk_height = crk_mod.outputs['Value']

    # Subtle rim-glaze thinning strictly at very lip edge (NOT washing out lids!)
    mix_rim = N.new('ShaderNodeMixRGB')
    m_rim_f = N.new('ShaderNodeMath')
    m_rim_f.operation = 'MULTIPLY'
    m_rim_f.inputs[1].default_value = 0.24
    L.new(attr_rim.outputs['Fac'], m_rim_f.inputs[0])
    L.new(m_rim_f.outputs['Value'], mix_rim.inputs['Fac'])
    L.new(col, mix_rim.inputs['Color1'])
    mix_rim.inputs['Color2'].default_value = (clay_col[0] * 0.85, clay_col[1] * 0.80, clay_col[2] * 0.72, 1.0)
    col = mix_rim.outputs['Color']

    # Exposed gritty unglazed clay (foot ring + chipped spots) with organic wavy glaze-drip edge
    # Perturb the unglazed mask with drip noise so the glaze cutoff line undulates naturally!
    foot_pert = N.new('ShaderNodeMath')
    foot_pert.operation = 'ADD'
    L.new(attr_foot.outputs['Fac'], foot_pert.inputs[0])
    drip_off = N.new('ShaderNodeMapRange')
    drip_off.inputs['From Min'].default_value = 0.25
    drip_off.inputs['From Max'].default_value = 0.75
    drip_off.inputs['To Min'].default_value = -0.22
    drip_off.inputs['To Max'].default_value = 0.22
    L.new(n_drip.outputs['Fac'], drip_off.inputs['Value'])
    L.new(drip_off.outputs['Result'], foot_pert.inputs[1])

    mr_foot = N.new('ShaderNodeMapRange')
    mr_foot.interpolation_type = 'SMOOTHSTEP'
    mr_foot.inputs['From Min'].default_value = 0.44
    mr_foot.inputs['From Max'].default_value = 0.58
    L.new(foot_pert.outputs['Value'], mr_foot.inputs['Value'])

    raw_mask = N.new('ShaderNodeMath')
    raw_mask.operation = 'MAXIMUM'
    raw_mask.use_clamp = True
    L.new(mr_foot.outputs['Result'], raw_mask.inputs[0])
    L.new(attr_chip.outputs['Fac'], raw_mask.inputs[1])

    # Unglazed clay color with gritty sand-grain darkening
    r_clay = N.new('ShaderNodeValToRGB')
    r_clay.color_ramp.elements[0].position, r_clay.color_ramp.elements[0].color = 0.28, (clay_col[0] * 0.62, clay_col[1] * 0.60, clay_col[2] * 0.56, 1.0)
    r_clay.color_ramp.elements[1].position, r_clay.color_ramp.elements[1].color = 0.74, (clay_col[0] * 1.24, clay_col[1] * 1.20, clay_col[2] * 1.15, 1.0)
    L.new(n_clay.outputs['Fac'], r_clay.inputs['Fac'])

    mix_raw = N.new('ShaderNodeMixRGB')
    L.new(raw_mask.outputs['Value'], mix_raw.inputs['Fac'])
    L.new(col, mix_raw.inputs['Color1'])
    L.new(r_clay.outputs['Color'], mix_raw.inputs['Color2'])

    # Fast edge/crevice modulation via Pointiness (dedicated Cycles AO is baked cleanly during atlas bake)
    pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']
    r_pt = N.new('ShaderNodeValToRGB')
    pel = r_pt.color_ramp.elements
    pel[0].position, pel[0].color = 0.44, (0.68, 0.66, 0.64, 1.0)
    pel[1].position, pel[1].color = 0.58, (1.18, 1.16, 1.12, 1.0)
    pm = pel.new(0.50); pm.color = (1.0, 1.0, 1.0, 1.0)
    L.new(pt, r_pt.inputs['Fac'])
    mix_ao = N.new('ShaderNodeMixRGB')
    mix_ao.blend_type = 'MULTIPLY'
    mix_ao.inputs['Fac'].default_value = 0.55
    L.new(mix_raw.outputs['Color'], mix_ao.inputs['Color1'])
    L.new(r_pt.outputs['Color'], mix_ao.inputs['Color2'])

    L.new(mix_ao.outputs['Color'], B.inputs['Base Color'])
    B.inputs['Metallic'].default_value = 0.0

    # Roughness: glossy-satin aged glaze (rough_lo..rough_hi) vs matte gritty raw clay (0.88)
    r_glz_rgh = N.new('ShaderNodeMapRange')
    r_glz_rgh.inputs['From Min'].default_value = 0.25
    r_glz_rgh.inputs['From Max'].default_value = 0.78
    r_glz_rgh.inputs['To Min'].default_value = rough_lo
    r_glz_rgh.inputs['To Max'].default_value = rough_hi
    L.new(mix_f.outputs['Result'], r_glz_rgh.inputs['Value'])

    mix_rgh = N.new('ShaderNodeMix')
    mix_rgh.data_type = 'FLOAT'
    L.new(raw_mask.outputs['Value'], mix_rgh.inputs['Factor'])
    L.new(r_glz_rgh.outputs['Result'], mix_rgh.inputs['A'])
    mix_rgh.inputs['B'].default_value = 0.90
    L.new(mix_rgh.outputs['Result'], B.inputs['Roughness'])

    # Bump: horizontal throwing ribs + glaze drip thickness + gritty clay on unglazed foot + crackle lines
    b_glaze = N.new('ShaderNodeMath')
    b_glaze.operation = 'MULTIPLY_ADD'
    L.new(n_rib.outputs['Fac'], b_glaze.inputs[0])
    b_glaze.inputs[1].default_value = 0.42
    d_h = N.new('ShaderNodeMath'); d_h.operation = 'MULTIPLY'; d_h.inputs[1].default_value = 0.35
    L.new(n_drip.outputs['Fac'], d_h.inputs[0])
    L.new(d_h.outputs['Value'], b_glaze.inputs[2])

    if crk_height is not None:
        b_crk = N.new('ShaderNodeMath')
        b_crk.operation = 'SUBTRACT'
        L.new(b_glaze.outputs['Value'], b_crk.inputs[0])
        c_h = N.new('ShaderNodeMath'); c_h.operation = 'MULTIPLY'; c_h.inputs[1].default_value = 0.07
        L.new(crk_height, c_h.inputs[0])
        L.new(c_h.outputs['Value'], b_crk.inputs[1])
        b_glaze = b_crk

    # Subtle glaze pinhole micro-dimples + gritty exposed clay
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.42
    bump.inputs['Distance'].default_value = 0.0014
    # Add step down where glaze stops (exposed clay sits slightly recessed beneath thick glaze edge!)
    clay_h = N.new('ShaderNodeMath')
    clay_h.operation = 'MULTIPLY_ADD'
    L.new(n_clay.outputs['Fac'], clay_h.inputs[0])
    clay_h.inputs[1].default_value = 0.85
    clay_h.inputs[2].default_value = -0.35

    b_mix = N.new('ShaderNodeMix')
    b_mix.data_type = 'FLOAT'
    L.new(raw_mask.outputs['Value'], b_mix.inputs['Factor'])
    L.new(b_glaze.outputs['Value'], b_mix.inputs['A'])
    L.new(clay_h.outputs['Value'], b_mix.inputs['B'])

    L.new(b_mix.outputs['Result'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], B.inputs['Normal'])
    return mat


def make_paper_seal_material(name='M_QN02d_Jar_PaperSeal_Proc'):
    """Coarse unbleached fibrous blank pharmacy seal paper (strictly NO text)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    co = N.new('ShaderNodeTexCoord').outputs['Object']

    n1 = N.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = 28.0
    n1.inputs['Detail'].default_value = 8.0
    n1.inputs['Roughness'].default_value = 0.72
    L.new(co, n1.inputs['Vector'])

    n2 = N.new('ShaderNodeTexNoise')
    n2.inputs['Scale'].default_value = 180.0
    n2.inputs['Detail'].default_value = 10.0
    n2.inputs['Roughness'].default_value = 0.80
    L.new(co, n2.inputs['Vector'])

    r_p = N.new('ShaderNodeValToRGB')
    r_p.color_ramp.elements[0].position, r_p.color_ramp.elements[0].color = 0.28, (0.32, 0.24, 0.14, 1.0)
    r_p.color_ramp.elements[1].position, r_p.color_ramp.elements[1].color = 0.76, (0.54, 0.44, 0.29, 1.0)
    L.new(n1.outputs['Fac'], r_p.inputs['Fac'])

    r_f = N.new('ShaderNodeValToRGB')
    r_f.color_ramp.elements[0].position, r_f.color_ramp.elements[0].color = 0.32, (0.72, 0.68, 0.62, 1.0)
    r_f.color_ramp.elements[1].position, r_f.color_ramp.elements[1].color = 0.70, (1.08, 1.05, 1.00, 1.0)
    L.new(n2.outputs['Fac'], r_f.inputs['Fac'])

    mx = N.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs['Fac'].default_value = 0.85
    L.new(r_p.outputs['Color'], mx.inputs['Color1'])
    L.new(r_f.outputs['Color'], mx.inputs['Color2'])
    L.new(mx.outputs['Color'], B.inputs['Base Color'])
    B.inputs['Metallic'].default_value = 0.0
    B.inputs['Roughness'].default_value = 0.88

    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.45
    bump.inputs['Distance'].default_value = 0.001
    L.new(n2.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], B.inputs['Normal'])
    return mat


def make_hemp_cord_material(name='M_QN02d_Jar_HempCord_Proc'):
    """Twisted dry coarse hemp cord for Jar D's shoulder lugs."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    co = N.new('ShaderNodeTexCoord').outputs['Object']

    n1 = N.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = 140.0
    n1.inputs['Detail'].default_value = 10.0
    n1.inputs['Roughness'].default_value = 0.80
    L.new(co, n1.inputs['Vector'])

    r_c = N.new('ShaderNodeValToRGB')
    r_c.color_ramp.elements[0].position, r_c.color_ramp.elements[0].color = 0.30, (0.16, 0.12, 0.07, 1.0)
    r_c.color_ramp.elements[1].position, r_c.color_ramp.elements[1].color = 0.72, (0.38, 0.31, 0.20, 1.0)
    L.new(n1.outputs['Fac'], r_c.inputs['Fac'])

    L.new(r_c.outputs['Color'], B.inputs['Base Color'])
    B.inputs['Metallic'].default_value = 0.0
    B.inputs['Roughness'].default_value = 0.92
    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.72
    bump.inputs['Distance'].default_value = 0.0018
    L.new(n1.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], B.inputs['Normal'])
    return mat


def surface(name, verts, faces, owner, material, unglazed, rim_wear, glaze_chip):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    assert all(e.is_manifold for e in bm.edges), f'Non-manifold edge in {name}'
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    for face in mesh.polygons:
        face.use_smooth = True
    set_attr(mesh, 'unglazed', unglazed)
    set_attr(mesh, 'rim_wear', rim_wear)
    set_attr(mesh, 'glaze_chip', glaze_chip)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = owner
    mesh.materials.append(material)
    return obj


def densify_profile(pts, max_step_mm=6.5):
    """Subdivide long straight profile spans so horizontal throwing ribs & organic hand-thrown curvature read crisply."""
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        dist = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
        steps = max(1, int(round(dist / max_step_mm)))
        for s in range(1, steps + 1):
            t = s / steps
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def revolve(
    name, profile, owner, material,
    phase=0.0, handthrown=False, mouth_z=0.0, foot_cutoff_mm=14.0,
    rib_amp_mm=0.35, chip_angle=None, chip_z_mm=None, is_lid=False
):
    """Axisymmetric hand-thrown pottery revolution with subtle throwing ribs, foot-ring 露胎 mask, and optional glaze chip."""
    N_SEG = 80
    verts, faces, prev = [], [], []
    unglazed, rim_wear, glaze_chip = [], [], []

    for r, z in profile:
        count = N_SEG if r > 1e-4 else 1
        ring = []
        for i in range(count):
            a = tau * i / count
            fade = max(0.0, min(1.0, (mouth_z - z - 12.0) / 16.0, (z - 8.0) / 14.0)) if handthrown else 0.0
            # Subtle crisp wheel-throwing micro-ribs (high frequency, low amplitude — NO wavy silhouette ripples!)
            rib = 0.0
            if handthrown and fade > 0.05 and r > 22.0:
                rib = rib_amp_mm * fade * (0.60 * sin(z * 0.88 + phase) + 0.40 * sin(z * 1.95 - phase * 1.7))
            radius = r * (1.0 + fade * (0.007 * sin(3 * a + phase) + 0.004 * cos(2 * a - phase))) + rib
            ring.append(len(verts))
            verts.append((radius * cos(a) / 1000.0, radius * sin(a) / 1000.0, z / 1000.0))

            # Unglazed exposed stoneware clay mask (露胎) at bottom foot ring & lid underside seating plug ONLY!
            if is_lid:
                ug = 1.0 if z < -0.5 else 0.0
                rw = 0.35 * (1.0 - smoothstep(0.5, 3.0, abs(z - 1.5))) if z >= 0.0 else 0.0
            else:
                ug = 1.0 - smoothstep(foot_cutoff_mm - 3.0, foot_cutoff_mm + 3.5, z)
                rw = 0.45 * (1.0 - smoothstep(0.0, 6.0, abs(z - mouth_z)))

            # Organic tiny worn glaze fleck strictly at lip edge (no artificial square patches!)
            ch = 0.0
            if chip_angle is not None and chip_z_mm is not None and not is_lid:
                da = abs(atan2(sin(a - chip_angle), cos(a - chip_angle)))
                dz = abs(z - chip_z_mm)
                nv = noise.noise(Vector((cos(a) * 5.0, sin(a) * 5.0, z * 0.15)))
                if da < 0.07 and dz < 3.5 and nv > -0.1:
                    ch = (1.0 - smoothstep(0.02, 0.07, da)) * (1.0 - smoothstep(1.0, 3.5, dz))

            unglazed.append(ug)
            rim_wear.append(rw)
            glaze_chip.append(ch)

        if prev:
            for i in range(N_SEG):
                j = (i + 1) % N_SEG
                if len(prev) == 1:
                    faces.append((prev[0], ring[j], ring[i]))
                elif len(ring) == 1:
                    faces.append((prev[i], prev[j], ring[0]))
                else:
                    faces.append((prev[i], prev[j], ring[j], ring[i]))
        prev = ring

    return surface(name, verts, faces, owner, material, unglazed, rim_wear, glaze_chip)
