"""QN02d 藥碾子（Medicine Grinder）正式建模、材質、烘培、LOD、碰撞與匯出腳本。
執行方式：
  Round 預覽模式（只建高模與程序材質，存 Source .blend，供 render_item.py 驗收）：
    blender -b --factory-startup -P build_qn02d_grinder.py -- --stage preview --round v1
  完整烘培與匯出模式（展 UV、烘 1024 PBR/ORM/MaskURP、建 LOD0/1/2 與碰撞、產出對照圖與 .blend/.fbx/.glb）：
    blender -b --factory-startup -P build_qn02d_grinder.py -- --stage export
"""
from pathlib import Path
from math import cos, sin, tau, pi, copysign, exp, atan2, hypot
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

# Parse args after '--'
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


def smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / max(edge1 - edge0, 1e-8)))
    return t * t * (3.0 - 2.0 * t)


def make_cast_iron_material(name='M_QN02d_Grinder_CastIron_Proc'):
    """3-scale sand-cast iron with warm recess rust/dust + bright polished rolling friction track."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')

    tc = N.new('ShaderNodeTexCoord')
    obj_co = tc.outputs['Object']

    # Vertex attributes: wear (bright friction polish), recess (rust/dust accumulation)
    attr_wear = N.new('ShaderNodeAttribute')
    attr_wear.attribute_name = 'wear'
    attr_rec = N.new('ShaderNodeAttribute')
    attr_rec.attribute_name = 'recess'

    # Fast geometric crevice accent via Pointiness (avoids 16x ray slowdown of shader AO; real AO is baked in dedicated AO pass)
    geom = N.new('ShaderNodeNewGeometry')
    pt = geom.outputs['Pointiness']

    # 3-scale sand-cast noise (macro, medium orange-peel, fine micro-pitting)
    n_macro = N.new('ShaderNodeTexNoise')
    n_macro.inputs['Scale'].default_value = 13.0
    n_macro.inputs['Detail'].default_value = 6.0
    n_macro.inputs['Roughness'].default_value = 0.65
    L.new(obj_co, n_macro.inputs['Vector'])

    n_med = N.new('ShaderNodeTexNoise')
    n_med.inputs['Scale'].default_value = 88.0
    n_med.inputs['Detail'].default_value = 10.0
    n_med.inputs['Roughness'].default_value = 0.72
    L.new(obj_co, n_med.inputs['Vector'])

    # Warp coordinates slightly with medium noise so sand-cast pits are organic & irregular (never uniform dots)
    n_warp = N.new('ShaderNodeTexNoise')
    n_warp.inputs['Scale'].default_value = 45.0
    n_warp.inputs['Detail'].default_value = 4.0
    L.new(obj_co, n_warp.inputs['Vector'])
    vm_warp = N.new('ShaderNodeVectorMath')
    vm_warp.operation = 'MULTIPLY_ADD'
    L.new(n_warp.outputs['Color'], vm_warp.inputs[0])
    vm_warp.inputs[1].default_value = (0.0045, 0.0045, 0.0045)
    L.new(obj_co, vm_warp.inputs[2])
    pit_co = vm_warp.outputs['Vector']

    v_pit = N.new('ShaderNodeTexVoronoi')
    v_pit.inputs['Scale'].default_value = 260.0
    L.new(pit_co, v_pit.inputs['Vector'])

    n_fine = N.new('ShaderNodeTexNoise')
    n_fine.inputs['Scale'].default_value = 160.0   # 12-08: was 480 / detail 8, finer than a 1024 texel -> baked into glittery specks
    n_fine.inputs['Detail'].default_value = 4.0
    n_fine.inputs['Roughness'].default_value = 0.75
    L.new(obj_co, n_fine.inputs['Vector'])

    # Longitudinal brushed-metal friction scratches along X (for inner trough bed & wheel rim)
    mp_streak = N.new('ShaderNodeMapping')
    mp_streak.inputs['Scale'].default_value = (4.0, 220.0, 220.0)
    L.new(obj_co, mp_streak.inputs['Vector'])
    n_streak = N.new('ShaderNodeTexNoise')
    n_streak.inputs['Scale'].default_value = 1.8
    n_streak.inputs['Detail'].default_value = 8.0
    n_streak.inputs['Roughness'].default_value = 0.60
    L.new(mp_streak.outputs['Vector'], n_streak.inputs['Vector'])

    # Base deep charcoal cast-iron color ramp (matching grinder-scene-01.png)
    r_iron = N.new('ShaderNodeValToRGB')
    el = r_iron.color_ramp.elements
    el[0].position, el[0].color = 0.28, (0.032, 0.030, 0.029, 1.0)
    el[1].position, el[1].color = 0.74, (0.088, 0.084, 0.080, 1.0)
    mid = el.new(0.52)
    mid.color = (0.056, 0.053, 0.051, 1.0)
    L.new(n_macro.outputs['Fac'], r_iron.inputs['Fac'])

    # Multiply medium grain variation onto cast iron
    r_med = N.new('ShaderNodeValToRGB')
    r_med.color_ramp.elements[0].position, r_med.color_ramp.elements[0].color = 0.28, (0.60, 0.58, 0.56, 1.0)
    r_med.color_ramp.elements[1].position, r_med.color_ramp.elements[1].color = 0.72, (1.28, 1.26, 1.23, 1.0)
    L.new(n_med.outputs['Fac'], r_med.inputs['Fac'])

    mix_iron = N.new('ShaderNodeMixRGB')
    mix_iron.blend_type = 'MULTIPLY'
    mix_iron.inputs['Fac'].default_value = 0.85
    L.new(r_iron.outputs['Color'], mix_iron.inputs['Color1'])
    L.new(r_med.outputs['Color'], mix_iron.inputs['Color2'])

    # Dark pitting specks from warped Voronoi (irregular foundry pitting)
    mr_pit = N.new('ShaderNodeMapRange')
    mr_pit.interpolation_type = 'SMOOTHSTEP'
    mr_pit.inputs['From Min'].default_value = 0.0
    mr_pit.inputs['From Max'].default_value = 0.28
    mr_pit.inputs['To Min'].default_value = 1.0
    mr_pit.inputs['To Max'].default_value = 0.0
    L.new(v_pit.outputs['Distance'], mr_pit.inputs['Value'])

    mix_pit = N.new('ShaderNodeMixRGB')
    mix_pit.blend_type = 'MIX'
    m_pit_fac = N.new('ShaderNodeMath')
    m_pit_fac.operation = 'MULTIPLY'
    m_pit_fac.inputs[1].default_value = 0.42
    L.new(mr_pit.outputs['Result'], m_pit_fac.inputs[0])
    L.new(m_pit_fac.outputs['Value'], mix_pit.inputs['Fac'])
    L.new(mix_iron.outputs['Color'], mix_pit.inputs['Color1'])
    mix_pit.inputs['Color2'].default_value = (0.015, 0.014, 0.013, 1.0)

    # Subtle restrained warm dark-umber rust in recessed crevices & lower fillets (matching grinder-scene-01.png)
    n_rust = N.new('ShaderNodeTexNoise')
    n_rust.inputs['Scale'].default_value = 32.0
    n_rust.inputs['Detail'].default_value = 9.0
    n_rust.inputs['Roughness'].default_value = 0.74
    L.new(obj_co, n_rust.inputs['Vector'])

    rust_mul = N.new('ShaderNodeMath')
    rust_mul.operation = 'MULTIPLY'
    L.new(attr_rec.outputs['Fac'], rust_mul.inputs[0])
    L.new(n_rust.outputs['Fac'], rust_mul.inputs[1])

    rust_map = N.new('ShaderNodeMapRange')
    rust_map.interpolation_type = 'SMOOTHSTEP'
    rust_map.inputs['From Min'].default_value = 0.22
    rust_map.inputs['From Max'].default_value = 0.56
    rust_map.inputs['To Min'].default_value = 0.0
    rust_map.inputs['To Max'].default_value = 0.56
    L.new(rust_mul.outputs['Value'], rust_map.inputs['Value'])

    # Suppress rust where heavily worn/polished
    inv_wear = N.new('ShaderNodeMath')
    inv_wear.operation = 'SUBTRACT'
    inv_wear.inputs[0].default_value = 1.0
    L.new(attr_wear.outputs['Fac'], inv_wear.inputs[1])
    rust_fac = N.new('ShaderNodeMath')
    rust_fac.operation = 'MULTIPLY'
    rust_fac.use_clamp = True
    L.new(rust_map.outputs['Result'], rust_fac.inputs[0])
    L.new(inv_wear.outputs['Value'], rust_fac.inputs[1])

    # Warm dark burnt-umber iron-oxide patina (matches grinder-scene-01.png!)
    r_rust_col = N.new('ShaderNodeValToRGB')
    r_rust_col.color_ramp.elements[0].position, r_rust_col.color_ramp.elements[0].color = 0.25, (0.092, 0.044, 0.018, 1.0)
    r_rust_col.color_ramp.elements[1].position, r_rust_col.color_ramp.elements[1].color = 0.78, (0.185, 0.088, 0.034, 1.0)
    L.new(n_med.outputs['Fac'], r_rust_col.inputs['Fac'])

    mix_rust = N.new('ShaderNodeMixRGB')
    L.new(rust_fac.outputs['Value'], mix_rust.inputs['Fac'])
    L.new(mix_pit.outputs['Color'], mix_rust.inputs['Color1'])
    L.new(r_rust_col.outputs['Color'], mix_rust.inputs['Color2'])

    # Polished steel/iron friction track color (bright silvery metallic with brushed X-streaks)
    r_pol = N.new('ShaderNodeValToRGB')
    r_pol.color_ramp.elements[0].position, r_pol.color_ramp.elements[0].color = 0.26, (0.17, 0.165, 0.16, 1.0)   # 12-08: darker, the three-view wheel is dark iron, not silver
    r_pol.color_ramp.elements[1].position, r_pol.color_ramp.elements[1].color = 0.74, (0.30, 0.29, 0.28, 1.0)
    L.new(n_streak.outputs['Fac'], r_pol.inputs['Fac'])

    # Modulate wear slightly with streak noise for organic brushed edges
    wear_mod = N.new('ShaderNodeMath')
    wear_mod.operation = 'MULTIPLY'
    wear_mod.use_clamp = True
    L.new(attr_wear.outputs['Fac'], wear_mod.inputs[0])
    r_wmod = N.new('ShaderNodeMapRange')
    r_wmod.inputs['From Min'].default_value = 0.2
    r_wmod.inputs['From Max'].default_value = 0.8
    r_wmod.inputs['To Min'].default_value = 0.78
    r_wmod.inputs['To Max'].default_value = 1.20
    L.new(n_streak.outputs['Fac'], r_wmod.inputs['Value'])
    L.new(r_wmod.outputs['Result'], wear_mod.inputs[1])

    mix_final_col = N.new('ShaderNodeMixRGB')
    L.new(wear_mod.outputs['Value'], mix_final_col.inputs['Fac'])
    L.new(mix_rust.outputs['Color'], mix_final_col.inputs['Color1'])
    L.new(r_pol.outputs['Color'], mix_final_col.inputs['Color2'])

    # Subtle edge highlight / crevice darken via Pointiness (instant, no extra rays!)
    r_pt = N.new('ShaderNodeValToRGB')
    pel = r_pt.color_ramp.elements
    pel[0].position, pel[0].color = 0.44, (0.62, 0.60, 0.58, 1.0)
    pel[1].position, pel[1].color = 0.58, (1.28, 1.26, 1.22, 1.0)
    pm = pel.new(0.50)
    pm.color = (1.0, 1.0, 1.0, 1.0)
    L.new(pt, r_pt.inputs['Fac'])
    mix_pt = N.new('ShaderNodeMixRGB')
    mix_pt.blend_type = 'MULTIPLY'
    mix_pt.inputs['Fac'].default_value = 0.75
    L.new(mix_final_col.outputs['Color'], mix_pt.inputs['Color1'])
    L.new(r_pt.outputs['Color'], mix_pt.inputs['Color2'])

    L.new(mix_pt.outputs['Color'], B.inputs['Base Color'])

    # Metallic: base cast iron ~0.72, rust drops to ~0.12, polished track rises to ~0.94
    m_base_met = N.new('ShaderNodeMapRange')
    m_base_met.inputs['From Min'].default_value = 0.0
    m_base_met.inputs['From Max'].default_value = 1.0
    m_base_met.inputs['To Min'].default_value = 0.15   # 12-08: oxidised, dark cast iron (was 0.72; 0.35 still read light grey)
    m_base_met.inputs['To Max'].default_value = 0.12
    L.new(rust_fac.outputs['Value'], m_base_met.inputs['Value'])

    mix_met = N.new('ShaderNodeMix')
    mix_met.data_type = 'FLOAT'
    L.new(wear_mod.outputs['Value'], mix_met.inputs['Factor'])
    L.new(m_base_met.outputs['Result'], mix_met.inputs['A'])
    mix_met.inputs['B'].default_value = 0.55
    L.new(mix_met.outputs['Result'], B.inputs['Metallic'])

    # Roughness: cast iron 0.50-0.72, rust 0.88, polished track 0.15-0.25
    r_rgh_var = N.new('ShaderNodeMapRange')
    r_rgh_var.inputs['From Min'].default_value = 0.25
    r_rgh_var.inputs['From Max'].default_value = 0.78
    r_rgh_var.inputs['To Min'].default_value = 0.48
    r_rgh_var.inputs['To Max'].default_value = 0.72
    L.new(n_med.outputs['Fac'], r_rgh_var.inputs['Value'])

    mix_rgh_rust = N.new('ShaderNodeMix')
    mix_rgh_rust.data_type = 'FLOAT'
    L.new(rust_fac.outputs['Value'], mix_rgh_rust.inputs['Factor'])
    L.new(r_rgh_var.outputs['Result'], mix_rgh_rust.inputs['A'])
    mix_rgh_rust.inputs['B'].default_value = 0.88

    r_pol_rgh = N.new('ShaderNodeMapRange')
    r_pol_rgh.inputs['From Min'].default_value = 0.25
    r_pol_rgh.inputs['From Max'].default_value = 0.75
    r_pol_rgh.inputs['To Min'].default_value = 0.14
    r_pol_rgh.inputs['To Max'].default_value = 0.25
    L.new(n_streak.outputs['Fac'], r_pol_rgh.inputs['Value'])

    mix_rgh_final = N.new('ShaderNodeMix')
    mix_rgh_final.data_type = 'FLOAT'
    L.new(wear_mod.outputs['Value'], mix_rgh_final.inputs['Factor'])
    L.new(mix_rgh_rust.outputs['Result'], mix_rgh_final.inputs['A'])
    L.new(r_pol_rgh.outputs['Result'], mix_rgh_final.inputs['B'])
    L.new(mix_rgh_final.outputs['Result'], B.inputs['Roughness'])

    # Bump: strong 3-scale sand-cast pitting on unpolished surfaces, fine brushed lines on polished track
    b_cast_1 = N.new('ShaderNodeMath')
    b_cast_1.operation = 'MULTIPLY_ADD'
    L.new(n_med.outputs['Fac'], b_cast_1.inputs[0])
    b_cast_1.inputs[1].default_value = 0.55
    L.new(n_fine.outputs['Fac'], b_cast_1.inputs[2])

    b_cast_2 = N.new('ShaderNodeMath')
    b_cast_2.operation = 'SUBTRACT'
    L.new(b_cast_1.outputs['Value'], b_cast_2.inputs[0])
    pit_h = N.new('ShaderNodeMath')
    pit_h.operation = 'MULTIPLY'
    pit_h.inputs[1].default_value = 0.30
    L.new(mr_pit.outputs['Result'], pit_h.inputs[0])
    L.new(pit_h.outputs['Value'], b_cast_2.inputs[1])

    # Dampen cast pitting in worn polished areas, blend in subtle brushed streak height
    b_blend = N.new('ShaderNodeMix')
    b_blend.data_type = 'FLOAT'
    L.new(wear_mod.outputs['Value'], b_blend.inputs['Factor'])
    L.new(b_cast_2.outputs['Value'], b_blend.inputs['A'])
    streak_h = N.new('ShaderNodeMath')
    streak_h.operation = 'MULTIPLY'
    streak_h.inputs[1].default_value = 0.22
    L.new(n_streak.outputs['Fac'], streak_h.inputs[0])
    L.new(streak_h.outputs['Value'], b_blend.inputs['B'])

    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.40   # 12-08: was 0.85
    bump.inputs['Distance'].default_value = 0.0018
    L.new(b_blend.outputs['Result'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], B.inputs['Normal'])
    return mat


def make_handle_wood_material(name='M_QN02d_Grinder_Wood_Proc'):
    """Turned dark aged walnut/jujube hardwood with Y-aligned wood grain, oil-burnished grip sheen & groove grime."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')

    tc = N.new('ShaderNodeTexCoord')
    obj_co = tc.outputs['Object']

    attr_grip = N.new('ShaderNodeAttribute')
    attr_grip.attribute_name = 'grip_polish'
    attr_grime = N.new('ShaderNodeAttribute')
    attr_grime.attribute_name = 'groove_grime'

    # 3-scale directional wood grain strictly along Y (handle length axis)
    def stretched_noise(scale_xyz, n_scale, detail, rough):
        mp = N.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = scale_xyz
        L.new(obj_co, mp.inputs['Vector'])
        tn = N.new('ShaderNodeTexNoise')
        tn.inputs['Scale'].default_value = n_scale
        tn.inputs['Detail'].default_value = detail
        tn.inputs['Roughness'].default_value = rough
        L.new(mp.outputs['Vector'], tn.inputs['Vector'])
        return tn.outputs['Fac']

    g_fine = stretched_noise((120.0, 4.5, 120.0), 1.6, 10.0, 0.68)
    g_mid = stretched_noise((36.0, 2.2, 36.0), 1.4, 6.0, 0.55)
    g_macro = stretched_noise((8.0, 3.0, 8.0), 2.0, 4.0, 0.60)

    # Combine 3 grain scales
    s1 = N.new('ShaderNodeMath'); s1.operation = 'MULTIPLY'; s1.inputs[1].default_value = 0.48
    L.new(g_fine, s1.inputs[0])
    s2 = N.new('ShaderNodeMath'); s2.operation = 'MULTIPLY'; s2.inputs[1].default_value = 0.32
    L.new(g_mid, s2.inputs[0])
    s3 = N.new('ShaderNodeMath'); s3.operation = 'MULTIPLY'; s3.inputs[1].default_value = 0.20
    L.new(g_macro, s3.inputs[0])
    a1 = N.new('ShaderNodeMath'); a1.operation = 'ADD'
    L.new(s1.outputs['Value'], a1.inputs[0]); L.new(s2.outputs['Value'], a1.inputs[1])
    a2 = N.new('ShaderNodeMath'); a2.operation = 'ADD'
    L.new(a1.outputs['Value'], a2.inputs[0]); L.new(s3.outputs['Value'], a2.inputs[1])

    # Rich aged dark walnut/jujube wood palette matching grinder-scene-01.png & material-kit wood.jpg
    r_wood = N.new('ShaderNodeValToRGB')
    el = r_wood.color_ramp.elements
    el[0].position, el[0].color = 0.33, (0.028, 0.012, 0.005, 1.0)
    el[1].position, el[1].color = 0.69, (0.185, 0.095, 0.040, 1.0)
    m_el = el.new(0.51)
    m_el.color = (0.095, 0.044, 0.018, 1.0)
    L.new(a2.outputs['Value'], r_wood.inputs['Fac'])

    # Fine dark pores/micro-cracks
    r_crack = N.new('ShaderNodeValToRGB')
    r_crack.color_ramp.elements[0].position, r_crack.color_ramp.elements[0].color = 0.32, (0.30, 0.24, 0.20, 1.0)
    r_crack.color_ramp.elements[1].position, r_crack.color_ramp.elements[1].color = 0.40, (1.0, 1.0, 1.0, 1.0)
    L.new(g_fine, r_crack.inputs['Fac'])

    mix_crk = N.new('ShaderNodeMixRGB')
    mix_crk.blend_type = 'MULTIPLY'
    mix_crk.inputs['Fac'].default_value = 0.9
    L.new(r_wood.outputs['Color'], mix_crk.inputs['Color1'])
    L.new(r_crack.outputs['Color'], mix_crk.inputs['Color2'])

    # Hand-oil darkened warm patina on palm grip + darker grime in turned grooves & near hub
    mix_grip = N.new('ShaderNodeMixRGB')
    mix_grip.blend_type = 'MULTIPLY'
    L.new(attr_grip.outputs['Fac'], mix_grip.inputs['Fac'])
    L.new(mix_crk.outputs['Color'], mix_grip.inputs['Color1'])
    mix_grip.inputs['Color2'].default_value = (0.76, 0.70, 0.62, 1.0)

    mix_grime = N.new('ShaderNodeMixRGB')
    mix_grime.blend_type = 'MULTIPLY'
    L.new(attr_grime.outputs['Fac'], mix_grime.inputs['Fac'])
    L.new(mix_grip.outputs['Color'], mix_grime.inputs['Color1'])
    mix_grime.inputs['Color2'].default_value = (0.34, 0.30, 0.26, 1.0)

    L.new(mix_grime.outputs['Color'], B.inputs['Base Color'])
    B.inputs['Metallic'].default_value = 0.0

    # Roughness: hand-oiled grip 0.28, unpolished ends/hub 0.62, dusty grooves 0.84
    r_base = N.new('ShaderNodeMapRange')
    r_base.inputs['From Min'].default_value = 0.0
    r_base.inputs['From Max'].default_value = 1.0
    r_base.inputs['To Min'].default_value = 0.62
    r_base.inputs['To Max'].default_value = 0.28
    L.new(attr_grip.outputs['Fac'], r_base.inputs['Value'])

    mix_rgh = N.new('ShaderNodeMix')
    mix_rgh.data_type = 'FLOAT'
    L.new(attr_grime.outputs['Fac'], mix_rgh.inputs['Factor'])
    L.new(r_base.outputs['Result'], mix_rgh.inputs['A'])
    mix_rgh.inputs['B'].default_value = 0.86
    L.new(mix_rgh.outputs['Result'], B.inputs['Roughness'])

    bump = N.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.42
    bump.inputs['Distance'].default_value = 0.0014
    L.new(g_fine, bump.inputs['Height'])
    L.new(bump.outputs['Normal'], B.inputs['Normal'])
    return mat


def set_point_attr(mesh, attr_name, values):
    attr = mesh.attributes.new(attr_name, 'FLOAT', 'POINT')
    attr.data.foreach_set('value', np.array(values, dtype=np.float32))


def build_trough_with_integral_feet(mat_iron, parent):
    """Build single seamless boat-shaped cast-iron trough with integrally cast flared arched saddle feet."""
    # Angular samples around the hull cross-section loop
    N_ANG = 128

    def boat_xy(t, a, b):
        cx, sy = cos(t), sin(t)
        x = copysign(abs(cx) ** 0.82, cx)
        y = copysign(abs(sy) ** 0.84, sy)
        return a * x, b * y, x

    # Profile stations: (a, b, z_base, rise, is_outer, foot_blend)
    # Rings 0..7 form the outer underside & flared cast wall; rings 8..10 form the rounded thickened lip;
    # rings 11..16 descend into the inner cavity and grinding track bed.
    stations = [
        # Outer bottom & keel (these smoothly flare downward into the two integrally cast saddle feet!)
        (0.165, 0.022, 0.023, 0.009, True,  1.00),
        (0.186, 0.032, 0.025, 0.011, True,  1.00),
        (0.204, 0.041, 0.029, 0.014, True,  0.90),
        (0.220, 0.048, 0.038, 0.018, True,  0.55),
        (0.236, 0.055, 0.052, 0.023, True,  0.18),
        (0.250, 0.061, 0.069, 0.028, True,  0.00),
        (0.258, 0.065, 0.082, 0.030, True,  0.00),
        # Thick rounded rim lip (matching grinder-scene-01.png)
        (0.261, 0.0675, 0.088, 0.031, False, 0.00),
        (0.258, 0.0660, 0.0925, 0.031, False, 0.00),
        (0.251, 0.0600, 0.0915, 0.030, False, 0.00),
        (0.245, 0.0550, 0.086, 0.029, False, 0.00),
        # Inner trough walls tapering down to the wheel grinding bed
        (0.236, 0.050, 0.074, 0.026, False, 0.00),
        (0.222, 0.044, 0.060, 0.020, False, 0.00),
        (0.204, 0.036, 0.049, 0.010, False, 0.00),
        (0.184, 0.027, 0.045, 0.002, False, 0.00),
        (0.170, 0.020, 0.044, 0.000, False, 0.00),
        (0.155, 0.012, 0.044, 0.000, False, 0.00),
    ]

    verts = []
    wear_vals = []
    recess_vals = []
    rings = []

    for r_idx, (a, b, z_base, rise, is_outer, f_blend) in enumerate(stations):
        ring_ids = []
        for i in range(N_ANG):
            t = tau * i / N_ANG
            x, y, xn = boat_xy(t, a, b)
            z = z_base + rise * (abs(xn) ** 3.8)

            # Subtle cast-iron organic unevenness on outer wall & lip (zero on inner rolling bed!)
            cast_wob = 0.0
            if r_idx <= 10:
                nv = noise.noise(Vector((x * 16.0 + 3.1, y * 16.0 - 1.7, z * 16.0)))
                cast_wob = 0.0007 * nv
                x += cast_wob * (1.0 if x >= 0 else -1.0) * 0.5
                y += cast_wob * (1.0 if y >= 0 else -1.0) * 0.7
                z += cast_wob * 0.6

            # Integrally cast flared saddle feet centered at x = +/- 0.148 m (100% C1-smooth, zero crease discontinuity!)
            foot_w = 0.0
            if f_blend > 0.0:
                dx_foot = min(abs(x - 0.148), abs(x + 0.148))
                # Smooth cast fillet along X: flat foot pad width ~0.036 m, gentle S-curve fillet out to 0.052 m
                wx = 1.0 - smoothstep(0.017, 0.052, dx_foot)
                # Gentle underside arch cutout at y=0, smoothly reaching 0 on outer foot pads |y| >= 0.025
                arch_z = 0.012 * (1.0 - smoothstep(0.010, 0.026, abs(y)))
                foot_w = wx * f_blend
                if foot_w > 0.0005:
                    splay = 1.0 + 0.16 * foot_w * smoothstep(0.014, 0.036, abs(y))
                    y *= splay
                    z = z * (1.0 - foot_w) + arch_z * foot_w
                    z = max(0.0, z)

            # Compute wear (polished track) & recess (rust/dust) vertex attributes
            wear = 0.0
            recess = 0.0
            if r_idx >= 12:
                # Inner rolling track: bright gleaming longitudinal brushed polish where wheel rides!
                track_x = 1.0 - smoothstep(0.145, 0.215, abs(x))
                track_y = 1.0 - smoothstep(0.016, 0.034, abs(y))
                bed_w = 1.0 if r_idx >= 13 else 0.45
                wear = 1.0 * track_x * track_y * bed_w
                # Warm dark rust/herb dust tucked at far trough corners and base of side walls
                recess = max(0.0, (1.0 - track_y) * 0.52 + smoothstep(0.16, 0.22, abs(x)) * 0.65)
            elif r_idx in (8, 9):
                # Rim crest gets subtle hand/tool rub
                wear = 0.14 * (1.0 - 0.4 * abs(xn))
                recess = 0.16
            elif r_idx == 11:
                recess = 0.36
            else:
                # Outer hull & foot fillet recesses — restrained dark oxidation in lower foot crevices
                recess = 0.22 + 0.45 * (foot_w * (1.0 - smoothstep(0.0, 0.014, z)) if f_blend > 0 else 0.0)
                if r_idx in (2, 3, 4) and foot_w > 0.20:
                    recess = max(recess, 0.56)

            ring_ids.append(len(verts))
            verts.append((x, y, z))
            wear_vals.append(min(1.0, max(0.0, wear)))
            recess_vals.append(min(1.0, max(0.0, recess)))
        rings.append(ring_ids)

    faces = []
    for j in range(len(rings) - 1):
        for i in range(N_ANG):
            k = (i + 1) % N_ANG
            faces.append((rings[j][i], rings[j][k], rings[j + 1][k], rings[j + 1][i]))

    # Close outer underside centerline and inner trough bed cleanly with quad/fan strips
    # Outer bottom center strip (avoid n-gon distortion by using center verts along X!)
    # Even simpler & cleaner: stitch bottom ring 0 across Y (i vs N_ANG - i) so it's 100% pure quads with zero poles!
    def stitch_flat_cap(ring_ids, flip=False):
        half = N_ANG // 2
        # i=0 is +X tip, i=half is -X tip; upper half i in [1..half-1] pairs with lower half N_ANG - i
        # Triangles at both tips, quads across the middle
        for i in range(half):
            i1 = i + 1
            j0 = (N_ANG - i) % N_ANG
            j1 = (N_ANG - i1) % N_ANG
            if i == 0:
                tri = (ring_ids[0], ring_ids[i1], ring_ids[j1])
                faces.append(tri[::-1] if flip else tri)
            elif i1 == half:
                tri = (ring_ids[i], ring_ids[half], ring_ids[j0])
                faces.append(tri[::-1] if flip else tri)
            else:
                quad = (ring_ids[i], ring_ids[i1], ring_ids[j1], ring_ids[j0])
                faces.append(quad[::-1] if flip else quad)

    stitch_flat_cap(rings[0], flip=True)
    stitch_flat_cap(rings[-1], flip=False)

    mesh = bpy.data.meshes.new('QN02d_Grinder_Trough')
    mesh.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True

    set_point_attr(mesh, 'wear', wear_vals)
    set_point_attr(mesh, 'recess', recess_vals)

    obj = bpy.data.objects.new('QN02d_Grinder_Trough', mesh)
    scene.collection.objects.link(obj)
    obj.parent = parent
    obj.data.materials.append(mat_iron)
    return obj


def build_wheel(mat_iron, parent):
    """Build thick cast-iron medicine grinding wheel with recessed web, polished rolling rim & stepped hub collar."""
    N_ANG = 96
    # Profile (y, r, wear, recess) — dark cast-iron web & rim faces, bright polished rolling tread ONLY!
    profile = [
        (-0.0255, 0.0092, 0.06, 0.42),  # hub collar outer lip
        (-0.0255, 0.0175, 0.10, 0.32),
        (-0.0230, 0.0205, 0.12, 0.28),
        (-0.0185, 0.0218, 0.08, 0.42),  # stepped hub shoulder
        (-0.0140, 0.0245, 0.04, 0.58),  # hub-to-web fillet (subtle rust recess)
        (-0.0110, 0.0300, 0.02, 0.38),  # recessed dark cast-iron web face
        (-0.0108, 0.0470, 0.02, 0.36),
        (-0.0125, 0.0540, 0.04, 0.55),  # web-to-rim inner fillet (subtle rust recess)
        (-0.0160, 0.0585, 0.08, 0.22),  # dark cast-iron outer rim face
        (-0.0168, 0.0655, 0.14, 0.12),  # dark outer rim corner (subtle rub)
        (-0.0138, 0.0688, 0.58, 0.04),  # worn rolling bevel
        (-0.0090, 0.0700, 0.90, 0.00),  # bright polished rolling tread!
        (0.0000,  0.0700, 0.94, 0.00),
        (0.0090,  0.0700, 0.90, 0.00),
        (0.0138,  0.0688, 0.58, 0.04),
        (0.0168,  0.0655, 0.14, 0.12),
        (0.0160,  0.0585, 0.08, 0.22),
        (0.0125,  0.0540, 0.04, 0.55),
        (0.0108,  0.0470, 0.02, 0.36),
        (0.0110,  0.0300, 0.02, 0.38),
        (0.0140,  0.0245, 0.04, 0.58),
        (0.0185,  0.0218, 0.08, 0.42),
        (0.0230,  0.0205, 0.12, 0.28),
        (0.0255,  0.0175, 0.10, 0.32),
        (0.0255,  0.0092, 0.06, 0.42),
    ]
    verts, wear_vals, recess_vals, rings = [], [], [], []
    for y, r, w, rec in profile:
        ring = []
        for i in range(N_ANG):
            a = tau * i / N_ANG
            x = r * sin(a)
            z = -r * cos(a)
            # Subtle casting imperfection on web & collar (NOT on rolling tread r>=0.068!)
            if r < 0.067:
                nv = noise.noise(Vector((x * 28.0 + 4.2, y * 28.0, z * 28.0 - 2.1)))
                y_off = 0.00035 * nv
            else:
                y_off = 0.0
            ring.append(len(verts))
            verts.append((x, y + y_off, z))
            wear_vals.append(w)
            recess_vals.append(rec)
        rings.append(ring)

    faces = []
    n_r = len(rings)
    for j in range(n_r):
        nj = (j + 1) % n_r
        for i in range(N_ANG):
            k = (i + 1) % N_ANG
            faces.append((rings[j][i], rings[j][k], rings[nj][k], rings[nj][i]))

    mesh = bpy.data.meshes.new('QN02d_Grinder_Wheel')
    mesh.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True

    set_point_attr(mesh, 'wear', wear_vals)
    set_point_attr(mesh, 'recess', recess_vals)

    obj = bpy.data.objects.new('QN02d_Grinder_Wheel', mesh)
    scene.collection.objects.link(obj)
    obj.parent = parent
    obj.data.materials.append(mat_iron)
    return obj


def build_handle(mat_wood, parent):
    """Build lathe-turned hardwood transverse handle with authentic double end-grooves per ref."""
    N_ANG = 48
    # Half-profile from y=0 to y=+0.168 (mirrored symmetrically across y=0): (y, r, grip_polish, groove_grime)
    half = [
        (0.000, 0.0090, 0.00, 0.85),
        (0.025, 0.0091, 0.05, 0.80),
        (0.036, 0.0093, 0.15, 0.55),
        (0.055, 0.0096, 0.35, 0.25),
        (0.082, 0.0108, 0.68, 0.08),
        (0.106, 0.0128, 0.92, 0.04),
        (0.128, 0.0148, 0.98, 0.05),
        (0.141, 0.0154, 0.90, 0.12),
        # First turned decorative lathe groove (visible in grinder-scene-01 & three-view!)
        (0.1455, 0.0149, 0.55, 0.35),
        (0.1475, 0.0136, 0.15, 0.85),
        (0.1495, 0.0148, 0.55, 0.35),
        (0.1520, 0.0150, 0.65, 0.22),
        # Second turned decorative lathe groove
        (0.1540, 0.0134, 0.15, 0.85),
        (0.1560, 0.0145, 0.50, 0.35),
        # Rounded pommel tip
        (0.1605, 0.0142, 0.45, 0.20),
        (0.1645, 0.0124, 0.35, 0.18),
        (0.1672, 0.0085, 0.28, 0.16),
        (0.1685, 0.0038, 0.25, 0.15),
    ]
    full = [(-y, r, gp, gr) for y, r, gp, gr in reversed(half[1:])] + half

    verts, grip_vals, grime_vals, rings = [], [], [], []
    # Cap vertex at -Y tip
    v_start = len(verts)
    verts.append((0.0, -0.1692, 0.0))
    grip_vals.append(0.25)
    grime_vals.append(0.15)

    for y, r, gp, gr in full:
        ring = []
        for i in range(N_ANG):
            a = tau * i / N_ANG
            # Tiny hand-turned organic variation (0.18 mm) outside the hub bore
            wob = 0.00018 * noise.noise(Vector((cos(a) * 2.5, y * 18.0 + 7.1, sin(a) * 2.5))) if abs(y) > 0.032 else 0.0
            rr = r + wob
            ring.append(len(verts))
            verts.append((rr * sin(a), y, -rr * cos(a)))
            grip_vals.append(gp)
            grime_vals.append(gr)
        rings.append(ring)

    v_end = len(verts)
    verts.append((0.0, 0.1692, 0.0))
    grip_vals.append(0.25)
    grime_vals.append(0.15)

    faces = []
    for i in range(N_ANG):
        k = (i + 1) % N_ANG
        faces.append((v_start, rings[0][k], rings[0][i]))
    for j in range(len(rings) - 1):
        for i in range(N_ANG):
            k = (i + 1) % N_ANG
            faces.append((rings[j][i], rings[j][k], rings[j + 1][k], rings[j + 1][i]))
    for i in range(N_ANG):
        k = (i + 1) % N_ANG
        faces.append((rings[-1][i], rings[-1][k], v_end))

    mesh = bpy.data.meshes.new('QN02d_Grinder_Handle')
    mesh.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True

    set_point_attr(mesh, 'grip_polish', grip_vals)
    set_point_attr(mesh, 'groove_grime', grime_vals)

    obj = bpy.data.objects.new('QN02d_Grinder_Handle', mesh)
    scene.collection.objects.link(obj)
    obj.parent = parent
    obj.data.materials.append(mat_wood)
    return obj


def build_detail_hub_hardware(mat_iron, parent):
    """Dark forged-iron axle retention collar washers & locking cotter pins on both sides of the hub (Detail_*)."""
    bm = bmesh.new()
    wear_v, rec_v = [], []

    for side in (-1.0, 1.0):
        # Smooth beveled forged-iron collar washer embedded 1.3 mm into hub (zero gap, >0.5 mm from hub plane so 0 coplanar QA)
        prof = [
            (side * 0.0242, 0.0091, 0.06, 0.65),
            (side * 0.0242, 0.0148, 0.08, 0.55),
            (side * 0.0268, 0.0160, 0.12, 0.42),
            (side * 0.0294, 0.0160, 0.12, 0.42),
            (side * 0.0308, 0.0144, 0.10, 0.48),
            (side * 0.0308, 0.0091, 0.06, 0.62),
        ]
        if side < 0:
            prof = list(reversed(prof))
        N = 32
        rings = []
        for yv, rv, wv, recv in prof:
            ring = []
            for i in range(N):
                a = tau * i / N
                ring.append(bm.verts.new((rv * sin(a), yv, -rv * cos(a))))
                wear_v.append(wv)
                rec_v.append(recv)
            rings.append(ring)
        for j in range(len(rings)):
            nj = (j + 1) % len(rings)
            for i in range(N):
                k = (i + 1) % N
                bm.faces.new((rings[j][i], rings[j][k], rings[nj][k], rings[nj][i]))

        # Small forged iron cotter/wedge pin passing vertically through axle collar
        yc = side * 0.0332
        res = bmesh.ops.create_cube(bm, size=1.0)
        for v in res['verts']:
            v.co.x *= 0.0034
            v.co.y = v.co.y * 0.0036 + yc
            v.co.z *= 0.0240
            wear_v.append(0.12)
            rec_v.append(0.55)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new('QN02d_Grinder_Detail_HubHardware_LOD0')
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True
    set_point_attr(mesh, 'wear', wear_v)
    set_point_attr(mesh, 'recess', rec_v)

    obj = bpy.data.objects.new('QN02d_Grinder_Detail_HubHardware_LOD0', mesh)
    scene.collection.objects.link(obj)
    obj.parent = parent
    obj.data.materials.append(mat_iron)
    return obj


def verify_rolling_fit(trough, wheel, handle, rolling_root):
    def bvh(o, shift=Vector((0, 0, 0))):
        pts = [o.matrix_world @ v.co + shift for v in o.data.vertices]
        return BVHTree.FromPolygons(pts, [list(p.vertices) for p in o.data.polygons])

    bpy.context.view_layer.update()
    shell = bvh(trough)
    for i in range(41):
        x = -0.13 + i * 0.0065
        rolling_root.location.x = x
        wheel.rotation_euler.y = x / 0.070
        bpy.context.view_layer.update()
        assert not shell.overlap(bvh(handle)), f'手柄碰槽：{x:.4f}'
        assert not shell.overlap(bvh(wheel, Vector((0, 0, 0.0004)))), f'碾輪碰壁：{x:.4f}'
        assert shell.overlap(bvh(wheel, Vector((0, 0, -0.0004)))), f'輪底懸空：{x:.4f}'
    rolling_root.location.x = 0.016
    wheel.rotation_euler.y = 0.0
    bpy.context.view_layer.update()


def build_grinder():
    root = bpy.data.objects.new('QN02d_Grinder', None)
    scene.collection.objects.link(root)
    root.empty_display_size = 0.03

    mat_iron = make_cast_iron_material()
    mat_wood = make_handle_wood_material()

    trough = build_trough_with_integral_feet(mat_iron, root)

    rolling = bpy.data.objects.new('Rolling_Assembly', None)
    scene.collection.objects.link(rolling)
    rolling.parent = root
    rolling.location = (0.016, 0.0, 0.114)
    rolling.empty_display_size = 0.02

    wheel = build_wheel(mat_iron, rolling)
    handle = build_handle(mat_wood, rolling)
    detail_hw = build_detail_hub_hardware(mat_iron, rolling)

    # Verify exact 41-position rolling clearance & trough contact
    verify_rolling_fit(trough, wheel, handle, rolling)

    # Check exact bottom Z = 0
    bpy.context.view_layer.update()
    min_z = min((trough.matrix_world @ v.co).z for v in trough.data.vertices)
    if abs(min_z) > 1e-5:
        root.location.z -= min_z
        bpy.context.view_layer.update()

    report = {
        '鐵槽長度_m': 0.522,
        '碾輪直徑_m': 0.140,
        '握柄全長_m': 0.338,
        '測試行程_m': [-0.13, 0.13],
        '檢查位置數': 41,
        '輪底接觸容差_m': 0.0004,
        '碾輪及木柄行程檢查': '通過',
    }
    (PREVIEW_ROOT / 'grinder-fit.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8'
    )
    return root, trough, rolling, wheel, handle, detail_hw


root, trough, rolling, wheel, handle, detail_hw = build_grinder()

if STAGE == 'preview':
    src_blend = BLEND_DIR / f'QN02d_Grinder_{ROUND_TAG}.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(src_blend))
    print('SAVED PREVIEW BLEND:', src_blend)
elif STAGE == 'export':
    # Save procedural source master first
    src_blend = BLEND_DIR / 'QN02d_Grinder_Source.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(src_blend))

    # 1. Render pre-bake closeup (procedural materials) for pre- vs post-bake verification
    pre_closeup = PREVIEW_ROOT / 'grinder_prebake_closeup.png'
    render_quick_view(
        [trough, wheel, handle, detail_hw],
        pre_closeup,
        az_deg=-22, el_deg=18, dist_mult=0.72, lens=55, res=(1024, 768)
    )

    # 2. Apply transforms & join main structural meshes (trough + wheel + handle) into QN02d_Grinder_LOD0,
    #    and flatten detail_hw to root as QN02d_Grinder_Detail_HubHardware_LOD0
    bpy.context.view_layer.update()
    for o in (trough, wheel, handle, detail_hw):
        mw = o.matrix_world.copy()
        o.parent = root
        o.matrix_world = mw
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.data.objects.remove(rolling, do_unlink=True)

    bpy.ops.object.select_all(action='DESELECT')
    for o in (trough, wheel, handle):
        o.select_set(True)
    bpy.context.view_layer.objects.active = trough
    bpy.ops.object.join()
    main_lod0 = bpy.context.view_layer.objects.active
    main_lod0.name = 'QN02d_Grinder_LOD0'
    main_lod0.data.name = 'QN02d_Grinder_LOD0'

    # 3. Pack clean non-overlapping [0, 1] UVs across main_lod0 + detail_hw
    ensure_uv_non_overlapping([main_lod0, detail_hw], angle_deg=56.0, island_margin=0.016)

    # 4. Bake 1024 PBR Atlas (Albedo, Normal, ORM, MaskURP)
    tex_dir = TEXTURE_ROOT / 'QN02d_Grinder'
    tex_paths = bake_pbr_atlas(
        [main_lod0, detail_hw],
        tex_dir,
        prefix='QN02d_Grinder',
        size=1024,
        samples=32,
        ao_samples=64,
        margin=10,
    )

    # 5. Swap to single clean baked PBR material
    mat_baked = make_baked_pbr_material('M_QN02d_Grinder', tex_paths)
    for o in (main_lod0, detail_hw):
        o.data.materials.clear()
        o.data.materials.append(mat_baked)

    # 6. Render post-bake closeup & stitch pre- vs post-bake comparison
    post_closeup = PREVIEW_ROOT / 'grinder_postbake_closeup.png'
    render_quick_view(
        [main_lod0, detail_hw],
        post_closeup,
        az_deg=-22, el_deg=18, dist_mult=0.72, lens=55, res=(1024, 768)
    )
    stitch_side_by_side(
        [pre_closeup, post_closeup],
        PREVIEW_ROOT / 'QN02d_Grinder_pre_vs_post_bake.png',
        target_h=768,
    )

    # 7. Build LOD1 (~50%) and LOD2 (~15%) for main + detail, plus convex collision
    main_lod1 = make_decimated_lod(main_lod0, 'QN02d_Grinder_LOD1', 0.50, parent=root)
    main_lod2 = make_decimated_lod(main_lod0, 'QN02d_Grinder_LOD2', 0.15, parent=root)
    det_lod1 = make_decimated_lod(detail_hw, 'QN02d_Grinder_Detail_HubHardware_LOD1', 0.50, parent=root)
    det_lod2 = make_decimated_lod(detail_hw, 'QN02d_Grinder_Detail_HubHardware_LOD2', 0.25, parent=root)

    col_obj = make_convex_collision([main_lod0], 'QN02d_Grinder_Collision', parent=root, target_faces=48)

    # 8. Render LOD0 vs LOD1 (without Detail_*) comparison image per quality-tiers-v1.md
    lod0_img = PREVIEW_ROOT / 'grinder_lod0_nodetail.png'
    lod1_img = PREVIEW_ROOT / 'grinder_lod1_nodetail.png'
    render_quick_view([main_lod0], lod0_img, az_deg=-30, el_deg=20, dist_mult=1.55, lens=45, res=(960, 720))
    render_quick_view([main_lod1], lod1_img, az_deg=-30, el_deg=20, dist_mult=1.55, lens=45, res=(960, 720))
    stitch_side_by_side(
        [lod0_img, lod1_img],
        PREVIEW_ROOT / 'QN02d_Grinder_LOD0_vs_LOD1.png',
        target_h=720,
    )

    # 9. Export .blend, .fbx, .glb, textures, and model_info.json
    exp_dir = EXPORT_ROOT / 'QN02d_Grinder'
    info = export_asset_bundle(
        asset_id='QN02d_Grinder',
        name_zh='藥碾子（船形鑄鐵槽＋碾輪木柄）',
        root_obj=root,
        lod0_objs=[main_lod0],
        lod1_objs=[main_lod1],
        lod2_objs=[main_lod2],
        detail_objs=[detail_hw, det_lod1, det_lod2],
        col_obj=col_obj,
        tex_paths=tex_paths,
        tex_size=1024,
        min_tier='standard',
        origin_desc='bottom-center at z=0 under cast-iron feet, front facing -Y',
        note='船形鑄鐵藥碾子（長 0.52 m），一體鑄造拱底外撇雙腳，厚鑄鐵碾輪與車製雙槽硬木橫柄，含軸心墊圈銷釘細節件（Detail_HubHardware）。槽底摩擦軌與輪緣磨亮，凹處帶鐵鏽與砂鑄顆粒。',
        reference='art/references/QN02d/grinder-prompt.txt (grinder-three-view-01.png, grinder-scene-01.png)',
        export_dir=exp_dir,
    )
    print('EXPORT COMPLETE:', json.dumps(info['lod_totals']), 'DIMS:', info['dimensions_m'])
