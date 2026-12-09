"""QN02d 四款陶藥罐（Ceramic Medicine Jars A/B/C/D）正式建模、釉面材質、烘培、LOD、碰撞與匯出腳本。
執行方式：
  預覽陣列模式（四款並排存 Source .blend 供對照渲染）：
    blender -b --factory-startup -P build_qn02d_jars.py -- --stage preview --round v1
  完整烘培與匯出模式（各款獨立原點 0,0,0 展 UV、烘 1024 PBR/ORM/MaskURP、LOD0/1/2、碰撞、對照圖與 .blend/.fbx/.glb）：
    blender -b --factory-startup -P build_qn02d_jars.py -- --stage export
"""
from pathlib import Path
from math import cos, sin, tau, pi, atan2
import json
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree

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
    scene.collection.objects.link(obj)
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


def build_chunky_clay_ear(owner, material, side):
    """Chunky hand-pinched clay shoulder lug ear fused smoothly into Jar D's shoulder (fixing thin wire look from blockout)."""
    verts, faces = [], []
    ug, rw, ch = [], [], []
    N_U = 28
    N_V = 16
    for j in range(N_U + 1):
        t = j / N_U
        # Arch curve starting embedded deep in shoulder (r~73 at z=133) -> bulging out to r~93 at z=149 -> embedding back at r~61 at z=162
        arch = sin(pi * t)
        x = side * (74.0 - 13.0 * t + 18.5 * arch)
        z = 132.5 + 30.0 * t + 3.5 * sin(pi * t)
        tangent = Vector((side * (-13.0 + 18.5 * pi * cos(pi * t)), 0.0, 30.0 + 3.5 * pi * cos(pi * t))).normalized()
        normal = Vector((tangent.z, 0.0, -tangent.x))
        # Flare the clay attachment pads wider where the lug is pinched onto the jar wall (t near 0 or 1)!
        pad_flare = 1.0 + 0.55 * ((1.0 - arch) ** 2.2)
        rad_thick = 5.4 * (1.0 + 0.25 * (1.0 - arch))      # chunky ~10.8 mm radial clay thickness
        side_width = 8.6 * pad_flare                       # chunky ~17.2 mm width along Y, flaring to ~26 mm at shoulder pads
        for k in range(N_V):
            a = tau * k / N_V
            # Pinched flattened-oval handmade clay strap section with slight thumb-pressed ridge
            ca, sa = cos(a), sin(a)
            pinch = 1.0 - 0.10 * cos(2 * a)
            v = Vector((x, 0.0, z)) + normal * (rad_thick * ca * pinch) + Vector((0.0, side_width * sa, 0.0))
            verts.append(tuple(v / 1000.0))
            ug.append(0.0)
            rw.append(0.55 * arch)  # outer lug arch gets slight rub wear
            ch.append(0.0)
        if j:
            for k in range(N_V):
                m = (k + 1) % N_V
                faces.append(((j - 1) * N_V + k, (j - 1) * N_V + m, j * N_V + m, j * N_V + k))

    # Cap both embedded ends cleanly with center vert (manifold!)
    c0 = len(verts)
    p0 = sum((Vector(verts[k]) for k in range(N_V)), Vector()) / N_V
    verts.append(tuple(p0)); ug.append(0.0); rw.append(0.0); ch.append(0.0)
    c1 = len(verts)
    base = N_U * N_V
    p1 = sum((Vector(verts[base + k]) for k in range(N_V)), Vector()) / N_V
    verts.append(tuple(p1)); ug.append(0.0); rw.append(0.0); ch.append(0.0)
    for k in range(N_V):
        m = (k + 1) % N_V
        faces.append((c0, m, k))
        faces.append((base + k, base + m, c1))

    return surface(f'QN02d_Jar_D_Ear_{"R" if side > 0 else "L"}', verts, faces, owner, material, ug, rw, ch)


def build_jar_a_paper_seal(owner, mat_paper):
    """Thin pasted coarse unbleached blank paper seal strip hugging Jar A's lid-to-shoulder seam (Detail_*, NO text)."""
    pts = [
        (225.4, 42.0), (224.4, 53.8), (221.4, 57.5), (217.5, 57.6),
        (213.8, 55.6), (208.5, 56.0), (202.8, 66.6), (197.0, 72.8),
        (185.0, 74.1), (171.0, 74.1),
    ]
    bm = bmesh.new()
    half_w = 0.0115  # 23 mm wide thin paper seal strip
    thick = 0.00075  # 0.75 mm (> 0.5 mm QA coplanar plane threshold, visually crisp paper seal)
    N_W = 5
    top_grid, bot_grid = [], []
    for z_mm, r_mm in pts:
        t_row, b_row = [], []
        for j in range(N_W):
            u = (j / (N_W - 1) - 0.5) * 2.0
            ang = -pi / 2 + u * (half_w / max(r_mm / 1000.0, 0.03))
            crk = 0.00028 * noise.noise(Vector((u * 5.0, z_mm * 0.09, 1.3)))
            r_in = r_mm / 1000.0 + crk
            r_out = r_in + thick
            z = z_mm / 1000.0 + 0.00022 * sin(u * pi)
            t_row.append(bm.verts.new((r_out * cos(ang), r_out * sin(ang), z)))
            b_row.append(bm.verts.new((r_in * cos(ang), r_in * sin(ang), z)))
        top_grid.append(t_row)
        bot_grid.append(b_row)

    for i in range(len(pts) - 1):
        for j in range(N_W - 1):
            bm.faces.new((top_grid[i][j], top_grid[i][j + 1], top_grid[i + 1][j + 1], top_grid[i + 1][j]))
            bm.faces.new((bot_grid[i + 1][j], bot_grid[i + 1][j + 1], bot_grid[i][j + 1], bot_grid[i][j]))
        bm.faces.new((top_grid[i][0], top_grid[i + 1][0], bot_grid[i + 1][0], bot_grid[i][0]))
        bm.faces.new((top_grid[i + 1][-1], top_grid[i][-1], bot_grid[i][-1], bot_grid[i + 1][-1]))
    for j in range(N_W - 1):
        bm.faces.new((top_grid[0][j + 1], top_grid[0][j], bot_grid[0][j], bot_grid[0][j + 1]))
        bm.faces.new((top_grid[-1][j], top_grid[-1][j + 1], bot_grid[-1][j + 1], bot_grid[-1][j]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new('QN02d_Jar_A_Detail_PaperSeal_LOD0')
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new('QN02d_Jar_A_Detail_PaperSeal_LOD0', mesh)
    scene.collection.objects.link(obj)
    obj.parent = owner
    obj.data.materials.append(mat_paper)
    return obj


def build_jar_d_hemp_cord(owner, mat_cord):
    """Braided hemp cord tied around Jar D's neck and threaded cleanly through both chunky shoulder lug holes (Detail_*)."""
    bm = bmesh.new()

    def add_tube(center_pts, rad=0.0028, closed=False, n_seg=10):
        rings = []
        n_p = len(center_pts)
        for idx, p in enumerate(center_pts):
            p_prev = center_pts[(idx - 1) % n_p] if closed else center_pts[max(0, idx - 1)]
            p_next = center_pts[(idx + 1) % n_p] if closed else center_pts[min(n_p - 1, idx + 1)]
            tang = (p_next - p_prev).normalized()
            ref = Vector((0, 0, 1)) if abs(tang.z) < 0.85 else Vector((1, 0, 0))
            side = tang.cross(ref).normalized()
            up = side.cross(tang).normalized()
            ring = []
            for k in range(n_seg):
                a = tau * k / n_seg
                # Subtle twisted 3-ply hemp bump in geometry
                twist = 1.0 + 0.14 * sin(3 * a + idx * 0.9)
                ring.append(bm.verts.new(p + (side * cos(a) + up * sin(a)) * (rad * twist)))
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

    # Neck tie loop snug around neck groove at z=169 mm (r=57.5 mm)
    neck_pts = []
    for i in range(44):
        a = tau * i / 44
        r = 0.0585 + 0.0005 * sin(3 * a)
        z = 0.1685 + 0.0012 * cos(2 * a)
        neck_pts.append(Vector((r * cos(a), r * sin(a), z)))
    add_tube(neck_pts, rad=0.0029, closed=True)

    # Second loop hugging Jar D's lid crown, lip edge, neck groove, and passing cleanly through both lug ear holes!
    arch_pts = [
        Vector((-0.079, -0.007, 0.149)),
        Vector((-0.081,  0.000, 0.149)),
        Vector((-0.079,  0.007, 0.149)),
        Vector((-0.068,  0.005, 0.163)),
        Vector((-0.061,  0.002, 0.174)),
        Vector((-0.062,  0.001, 0.184)),
        Vector((-0.052,  0.000, 0.191)),
        Vector((-0.036,  0.000, 0.1965)),
        Vector((-0.018,  0.000, 0.2000)),
        Vector(( 0.000,  0.000, 0.2016)),
        Vector(( 0.018,  0.000, 0.2000)),
        Vector(( 0.036,  0.000, 0.1965)),
        Vector(( 0.052,  0.000, 0.191)),
        Vector(( 0.062, -0.001, 0.184)),
        Vector(( 0.061, -0.002, 0.174)),
        Vector(( 0.068, -0.005, 0.163)),
        Vector(( 0.079, -0.007, 0.149)),
        Vector(( 0.081,  0.000, 0.149)),
        Vector(( 0.079,  0.007, 0.149)),
    ]
    add_tube(arch_pts, rad=0.0022, closed=False)

    # Smooth tied knot & gently curved dangling cord ends on the front (-Y) neck (zero sharp pinch!)
    knot_pts = [
        Vector((-0.012, -0.059, 0.1685)),
        Vector((-0.004, -0.0622, 0.1678)),
        Vector(( 0.002, -0.0628, 0.1650)),
        Vector((-0.002, -0.0645, 0.1595)),
        Vector((-0.007, -0.0672, 0.1520)),
        Vector((-0.011, -0.0695, 0.1455)),
    ]
    add_tube(knot_pts, rad=0.0023, closed=False)
    tail2 = [
        Vector(( 0.000, -0.0625, 0.1675)),
        Vector(( 0.006, -0.0645, 0.1640)),
        Vector(( 0.010, -0.0672, 0.1575)),
        Vector(( 0.013, -0.0702, 0.1490)),
    ]
    add_tube(tail2, rad=0.0022, closed=False)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new('QN02d_Jar_D_Detail_HempCord_LOD0')
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new('QN02d_Jar_D_Detail_HempCord_LOD0', mesh)
    scene.collection.objects.link(obj)
    obj.parent = owner
    obj.data.materials.append(mat_cord)
    return obj


# Four genuinely distinct jar specifications matching jars-three-view-01.png & jars-scene-01.png
JAR_SPECS = [
    dict(
        key='A',
        asset_id='QN02d_Jar_A',
        name_zh='陶藥罐 A（深褐直筒階肩罐）',
        preview_x=-0.326,
        target_h_mm=240,
        wall=[(63, 7), (68, 12), (71, 28), (72, 66), (73, 175),
              (72, 193), (70, 199), (65, 201), (63, 205), (52, 208)],
        neck=51,
        h=217,
        cap=[(1.09, 4), (1.02, 7), (0.50, 8), (0.34, 9), (0.28, 10),
             (0.29, 17), (0.33, 19), (0.32, 22), (0.26, 23), (0, 23)],
        mat_cfg=dict(
            glaze_dark=(0.042, 0.019, 0.007),
            glaze_mid=(0.112, 0.052, 0.018),
            glaze_light=(0.195, 0.098, 0.036),
            clay_col=(0.40, 0.33, 0.24),
            rough_lo=0.18,
            rough_hi=0.42,
            crackle=0.0,
            drip_strength=0.45,
            speck_strength=0.42,
            seed_off=1.1,
        ),
        foot_cutoff=13.5,
        rib_amp=0.18,
        chip_angle=-1.15,
        chip_z=198.0,
        note='高 240 mm 深褐鐵釉直筒階肩儲藥罐，含可取下鈕蓋、圈足露胎、拉坯微紋與素紙封條（Detail_PaperSeal，無文字）。',
    ),
    dict(
        key='B',
        asset_id='QN02d_Jar_B',
        name_zh='陶藥罐 B（青灰寬腹矮罐）',
        preview_x=-0.113,
        target_h_mm=160,
        wall=[(60, 7), (66, 11), (76, 21), (91, 42), (98, 61),
              (99, 75), (96, 90), (88, 103), (75, 116), (65, 121)],
        neck=65,
        h=132,
        cap=[(1.12, 4), (1.08, 7), (0.93, 11), (0.73, 17), (0.50, 20),
             (0.25, 22), (0.17, 24), (0.15, 27), (0, 28)],
        mat_cfg=dict(
            glaze_dark=(0.075, 0.095, 0.068),
            glaze_mid=(0.155, 0.182, 0.135),
            glaze_light=(0.255, 0.278, 0.215),
            clay_col=(0.36, 0.30, 0.22),
            rough_lo=0.18,
            rough_hi=0.40,
            crackle=0.68,
            drip_strength=0.35,
            speck_strength=0.42,
            seed_off=3.7,
        ),
        foot_cutoff=13.0,
        rib_amp=0.14,
        chip_angle=-1.85,
        chip_z=131.0,
        note='高 160 mm 青灰釉開片矮圓腹寬口陶藥罐，含淺拱鈕蓋、圈足露胎、細開片積垢與口沿微磨露胎。',
    ),
    dict(
        key='C',
        asset_id='QN02d_Jar_C',
        name_zh='陶藥罐 C（深色窄頸梨形罐）',
        preview_x=0.110,
        target_h_mm=280,
        wall=[(48, 7), (54, 12), (63, 25), (75, 48), (81, 73),
              (82, 92), (78, 114), (68, 143), (56, 168), (47, 188),
              (40, 206), (38, 216)],
        neck=38,
        h=231,
        cap=[(1.15, 4), (1.10, 7), (0.91, 10), (0.66, 15), (0.34, 19),
             (0.20, 22), (0.13, 27), (0.18, 32), (0.18, 36), (0.12, 42),
             (0.05, 48), (0, 49)],
        mat_cfg=dict(
            glaze_dark=(0.016, 0.012, 0.009),
            glaze_mid=(0.042, 0.029, 0.017),
            glaze_light=(0.108, 0.068, 0.032),
            clay_col=(0.42, 0.34, 0.24),
            rough_lo=0.14,
            rough_hi=0.38,
            crackle=0.0,
            drip_strength=0.35,
            speck_strength=0.45,
            seed_off=6.4,
        ),
        foot_cutoff=14.5,
        rib_amp=0.15,
        chip_angle=None,
        chip_z=None,
        note='高 280 mm 深鐵黑茶末斑釉梨形窄頸藥罐，含尖鈕拱蓋、明顯窯變茶末斑與淺土色露胎圈足。',
    ),
    dict(
        key='D',
        asset_id='QN02d_Jar_D',
        name_zh='陶藥罐 D（淺灰雙耳卵形罐）',
        preview_x=0.330,
        target_h_mm=200,
        wall=[(47, 7), (52, 11), (59, 23), (70, 48), (79, 76),
              (83, 99), (83, 114), (80, 132), (72, 150), (63, 162), (54, 167)],
        neck=53,
        h=180,
        cap=[(1.15, 4), (1.10, 7), (0.94, 11), (0.72, 15), (0.43, 18),
             (0.20, 19), (0, 20)],
        mat_cfg=dict(
            glaze_dark=(0.205, 0.168, 0.118),
            glaze_mid=(0.330, 0.282, 0.212),
            glaze_light=(0.450, 0.398, 0.315),
            clay_col=(0.38, 0.31, 0.22),
            rough_lo=0.26,
            rough_hi=0.54,
            crackle=0.0,
            drip_strength=0.40,
            speck_strength=0.82,
            seed_off=9.2,
        ),
        foot_cutoff=13.5,
        rib_amp=0.22,
        chip_angle=-1.75,
        chip_z=176.0,
        note='高 200 mm 淺灰米黃粗陶雙耳卵形罐，含厚實手捏穿繩肩耳、矮碟蓋、清晰手拉坯紋與麻繩綁蓋細節（Detail_HempCord）。',
    ),
]


def build_single_jar(spec, x_offset=0.0):
    key = spec['key']
    root = bpy.data.objects.new(spec['asset_id'], None)
    scene.collection.objects.link(root)
    root.empty_display_size = 0.025
    root.location.x = x_offset

    mat_cer = make_ceramic_material(f'M_{spec["asset_id"]}_Proc', **spec['mat_cfg'])
    wall = densify_profile(spec['wall'], max_step_mm=6.5)
    foot = spec['wall'][0][0]
    neck = spec['neck']
    h = spec['h']

    outside = [(0, 3), (foot - 8, 3), (foot - 7, 0), (foot - 1, 0), (foot + 1, 2), *wall]
    lip = neck + 4
    # Gently rounded hand-thrown stoneware lip crest (realistic pottery rim + avoids flat coplanar contact with lid)
    rim = [(neck, h - 7), (neck + 3, h - 5), (lip, h - 2), (lip - 0.8, h - 0.6),
           (neck + 0.5, h), (neck - 2.6, h - 0.6), (neck - 4, h - 2), (neck - 4, h - 9)]
    inner = [(r - 5, z) for r, z in reversed(spec['wall']) if z > 12 and z < h - 10]

    vessel = revolve(
        f'{spec["asset_id"]}_Body',
        outside + rim + inner + [(foot - 7, 12), (0, 12)],
        root, mat_cer,
        phase=ord(key) * 0.7 + 0.4,
        handthrown=True,
        mouth_z=h,
        foot_cutoff_mm=spec['foot_cutoff'],
        rib_amp_mm=spec['rib_amp'],
        chip_angle=spec['chip_angle'],
        chip_z_mm=spec['chip_z'],
        is_lid=False,
    )

    plug = neck - 6.5
    # Lid underside slightly concave-beveled around contact ring so it seats at z=h with 0 coplanar faces
    underside = [(0, 2), (plug - 4, 2), (plug - 4, -5), (plug - 3, -7), (plug - 1, -7),
                 (plug, -6), (plug, 0.8), (neck + 0.5, 0.0), (lip + 1, 0.9), (lip + 3, 1.8)]
    crown = [(r * neck, z) for r, z in spec['cap']]
    lid = revolve(
        f'{spec["asset_id"]}_Lid',
        underside + crown,
        root, mat_cer,
        phase=ord(key) * 1.1,
        handthrown=False,
        mouth_z=0.0,
        is_lid=True,
    )
    lid.location.z = h / 1000.0

    ears = []
    if key == 'D':
        ears = [build_chunky_clay_ear(root, mat_cer, s) for s in (-1, 1)]

    # Verify lid seating & ear attachment via BVH
    bpy.context.view_layer.update()
    def bvh(o, dz=0.0):
        pts = [o.matrix_world @ v.co + Vector((0, 0, dz)) for v in o.data.vertices]
        return BVHTree.FromPolygons(pts, [list(p.vertices) for p in o.data.polygons])

    wt = bvh(vessel)
    assert not wt.overlap(bvh(lid, 0.0003)), f'{key} 蓋擦壁'
    assert wt.overlap(bvh(lid, -0.0003)), f'{key} 蓋未就座'
    for e in ears:
        assert wt.overlap(bvh(e)), f'{key} 耳腳未接上罐肩'

    # Check exact height before optional Detail_* additions
    main_parts = [vessel, lid] + ears
    all_z = [(o.matrix_world @ v.co).z for o in main_parts for v in o.data.vertices]
    height_mm = round((max(all_z) - min(all_z)) * 1000.0, 2)
    assert abs(height_mm - spec['target_h_mm']) < 0.6, f'{key} height {height_mm} != {spec["target_h_mm"]}'

    detail_parts = []
    if key == 'A':
        mat_p = make_paper_seal_material()
        detail_parts.append(build_jar_a_paper_seal(root, mat_p))
    elif key == 'D':
        mat_c = make_hemp_cord_material()
        detail_parts.append(build_jar_d_hemp_cord(root, mat_c))

    fit_info = dict(
        款=key, 含蓋高_mm=height_mm, 口內徑_mm=2 * (neck - 4),
        蓋裙單側名義間隙_mm=2.5, 就座檢查='通過'
    )
    return root, main_parts, detail_parts, fit_info


if STAGE == 'preview':
    results = []
    for spec in JAR_SPECS:
        _, _, _, fit = build_single_jar(spec, x_offset=spec['preview_x'])
        results.append(fit)
    (PREVIEW_ROOT / 'jars-fit.json').write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + '\n', encoding='utf-8'
    )
    out_blend = BLEND_DIR / f'QN02d_Jars_{ROUND_TAG}.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    print('SAVED JARS PREVIEW BLEND:', out_blend)

elif STAGE == 'export':
    # Save 4-jar procedural master scene first
    results = []
    for spec in JAR_SPECS:
        _, _, _, fit = build_single_jar(spec, x_offset=spec['preview_x'])
        results.append(fit)
    (PREVIEW_ROOT / 'jars-fit.json').write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + '\n', encoding='utf-8'
    )
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / 'QN02d_Jars_Source.blend'))

    # Export each jar cleanly centered at its own origin (0, 0, 0) in a fresh scene!
    for spec in JAR_SPECS:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.unit_settings.system = 'METRIC'

        asset_id = spec['asset_id']
        root, main_parts, detail_parts, _ = build_single_jar(spec, x_offset=0.0)

        # Pre-bake closeup
        pre_img = PREVIEW_ROOT / f'{asset_id}_prebake_closeup.png'
        render_quick_view(main_parts + detail_parts, pre_img, az_deg=-24, el_deg=16, dist_mult=0.82, lens=55, res=(1024, 768))

        # Apply transforms on all parts & join main_parts into <asset_id>_LOD0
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
        main_lod0.name = f'{asset_id}_LOD0'
        main_lod0.data.name = f'{asset_id}_LOD0'

        bake_objs = [main_lod0] + detail_parts
        ensure_uv_non_overlapping(bake_objs, angle_deg=55.0, island_margin=0.011)

        # Downweight whole UV islands belonging to hidden hollow interior cavity / underside base (0.32x)
        # so visible exterior glaze gets ~2x texel density at 1024x1024 without tearing any island!
        me = main_lod0.data
        uv_data = me.uv_layers.active.data
        nf = len(me.polygons)
        par = list(range(nf))
        def _fd(x):
            while par[x] != x:
                par[x] = par[par[x]]
                x = par[x]
            return x
        key_owner = {}
        for fi, poly in enumerate(me.polygons):
            for li in poly.loop_indices:
                vi = me.loops[li].vertex_index
                u, v = uv_data[li].uv
                k = (vi, round(u * 1e4), round(v * 1e4))
                if k in key_owner:
                    par[_fd(fi)] = _fd(key_owner[k])
                else:
                    key_owner[k] = fi
        isl_faces = {}
        for fi in range(nf):
            isl_faces.setdefault(_fd(fi), []).append(fi)
        for faces_idx in isl_faces.values():
            hidden_cnt = 0
            for fi in faces_idx:
                poly = me.polygons[fi]
                rad_vec = Vector((poly.center.x, poly.center.y, 0.0))
                is_inner = (rad_vec.length > 0.005 and poly.normal.dot(rad_vec.normalized()) < -0.20)
                is_under = (poly.normal.z < -0.60 and poly.center.z < 0.025)
                if is_inner or is_under:
                    hidden_cnt += 1
            if hidden_cnt > len(faces_idx) * 0.6:
                loops = [li for fi in faces_idx for li in me.polygons[fi].loop_indices]
                c_uv = sum((uv_data[li].uv.copy() for li in loops), Vector((0.0, 0.0))) / len(loops)
                for li in loops:
                    uv_data[li].uv = c_uv + (uv_data[li].uv - c_uv) * 0.32

        bpy.ops.object.select_all(action='DESELECT')
        for o in bake_objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = main_lod0
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(
            udim_source='CLOSEST_UDIM',
            rotate=True,
            scale=False,
            margin_method='SCALED',
            margin=0.011,
        )
        bpy.ops.object.mode_set(mode='OBJECT')

        # Normalize UV bounding box cleanly into [0.008, 0.992] so visible glaze uses full 1024x1024 resolution
        all_uv = []
        for o in bake_objs:
            ul = o.data.uv_layers.active.data
            arr = np.empty(len(ul) * 2, dtype=np.float32)
            ul.foreach_get('uv', arr)
            all_uv.append(arr.reshape(-1, 2))
        stacked = np.vstack(all_uv)
        mn_u, mx_u = stacked.min(axis=0), stacked.max(axis=0)
        sc_u = min(0.984 / max(mx_u[0] - mn_u[0], 1e-6), 0.984 / max(mx_u[1] - mn_u[1], 1e-6))
        for o, arr in zip(bake_objs, all_uv):
            normed = (arr - mn_u) * sc_u + 0.008
            o.data.uv_layers.active.data.foreach_set('uv', normed.ravel())

        tex_dir = TEXTURE_ROOT / asset_id
        tex_paths = bake_pbr_atlas(
            bake_objs, tex_dir, prefix=asset_id, size=1024, samples=28, ao_samples=64, margin=8
        )

        mat_baked = make_baked_pbr_material(f'M_{asset_id}', tex_paths)
        for o in bake_objs:
            o.data.materials.clear()
            o.data.materials.append(mat_baked)

        post_img = PREVIEW_ROOT / f'{asset_id}_postbake_closeup.png'
        render_quick_view(bake_objs, post_img, az_deg=-24, el_deg=16, dist_mult=0.82, lens=55, res=(1024, 768))
        stitch_side_by_side([pre_img, post_img], PREVIEW_ROOT / f'{asset_id}_pre_vs_post_bake.png', target_h=768)

        main_lod1 = make_decimated_lod(main_lod0, f'{asset_id}_LOD1', 0.50, parent=root)
        main_lod2 = make_decimated_lod(main_lod0, f'{asset_id}_LOD2', 0.15, parent=root)
        all_det = list(detail_parts)
        for d0 in detail_parts:
            base_nm = d0.name.replace('_LOD0', '')
            all_det.append(make_decimated_lod(d0, f'{base_nm}_LOD1', 0.50, parent=root))
            all_det.append(make_decimated_lod(d0, f'{base_nm}_LOD2', 0.25, parent=root))

        col_obj = make_convex_collision([main_lod0], f'{asset_id}_Collision', parent=root, target_faces=36)

        lod0_img = PREVIEW_ROOT / f'{asset_id}_lod0_nodetail.png'
        lod1_img = PREVIEW_ROOT / f'{asset_id}_lod1_nodetail.png'
        render_quick_view([main_lod0], lod0_img, az_deg=-26, el_deg=18, dist_mult=1.50, lens=45, res=(960, 720))
        render_quick_view([main_lod1], lod1_img, az_deg=-26, el_deg=18, dist_mult=1.50, lens=45, res=(960, 720))
        stitch_side_by_side([lod0_img, lod1_img], PREVIEW_ROOT / f'{asset_id}_LOD0_vs_LOD1.png', target_h=720)

        exp_dir = EXPORT_ROOT / asset_id
        info = export_asset_bundle(
            asset_id=asset_id,
            name_zh=spec['name_zh'],
            root_obj=root,
            lod0_objs=[main_lod0],
            lod1_objs=[main_lod1],
            lod2_objs=[main_lod2],
            detail_objs=all_det,
            col_obj=col_obj,
            tex_paths=tex_paths,
            tex_size=1024,
            min_tier='high',
            origin_desc='bottom-center at z=0 under unglazed foot ring, front facing -Y',
            note=spec['note'],
            reference='art/references/QN02d/jars-prompt.txt (jars-three-view-01.png, jars-scene-01.png)',
            export_dir=exp_dir,
        )
        print('EXPORTED', asset_id, info['lod_totals'], 'DIMS:', info['dimensions_m'])

    # Build a clean combined baked lineup .blend by re-importing all 4 exported GLBs for Round 3 render_item.py check
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for spec in JAR_SPECS:
        glb = EXPORT_ROOT / spec['asset_id'] / f'{spec["asset_id"]}.glb'
        before = set(bpy.context.scene.objects)
        bpy.ops.import_scene.gltf(filepath=str(glb))
        added = [o for o in bpy.context.scene.objects if o not in before]
        for o in added:
            if o.parent is None:
                o.location.x = spec['preview_x']
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / 'QN02d_Jars_v3_baked.blend'))
    print('SAVED COMBINED BAKED LINEUP:', BLEND_DIR / 'QN02d_Jars_v3_baked.blend')
