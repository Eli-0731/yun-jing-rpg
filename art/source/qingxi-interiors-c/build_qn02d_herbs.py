"""QN02d 吊在樑上的乾藥草三款（Hanging Dried Medicinal Herbs A/B/C）正式建模、材質、烘培、LOD 與匯出腳本。
參考：`art/references/QN02b/pharmacy-02.png`（右上角三束並排倒吊乾藥草）、`docs/standards/material-kit/images/leaf.jpg`、`art/references/QN02d/props-prompt.txt`。
三款完全獨立品種、高度、輪廓與褪色乾燥色系：
  - QN02d_Herb_A（~0.46 m）：乾草根／鬚根束（枯黃淡褐扭曲根鬚與脆葉）
  - QN02d_Herb_B（~0.52 m）：乾艾草／闊葉束（76+ 片真實立體彎折捲邊乾葉，褪色灰橄欖綠混枯褐尖，絕不用平面葉片卡）
  - QN02d_Herb_C（~0.40 m）：乾棗／藥果枝串（48+ 顆乾皺深褐棗紅藥果＋枯枝＋少量乾捲萼葉）
小吊掛藥草不建碰撞體（collision: false），頂端設 `Socket_HangTie` 空物件明確標註懸掛點。
"""
from pathlib import Path
from math import cos, sin, tau, pi, exp, radians
import random
import json
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler, noise

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_qn02d_common import (
    SOURCE_DIR, REPO_ROOT, PREVIEW_ROOT, TEXTURE_ROOT, EXPORT_ROOT, REF_ROOT, BLEND_DIR,
    enable_cycles_gpu, ensure_uv_non_overlapping, bake_pbr_atlas, make_baked_pbr_material,
    tri_count, make_decimated_lod, stitch_side_by_side,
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


def make_hemp_cord_mat(name='M_Herb_HempCord'):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; N, L = nt.nodes, nt.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    co = N.new('ShaderNodeTexCoord').outputs['Object']
    n1 = N.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = 175.0; n1.inputs['Detail'].default_value = 10.0; n1.inputs['Roughness'].default_value = 0.82
    L.new(co, n1.inputs['Vector'])
    r = N.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = 0.28, (0.14, 0.10, 0.055, 1.0)
    r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = 0.74, (0.37, 0.29, 0.17, 1.0)
    L.new(n1.outputs['Fac'], r.inputs['Fac'])
    L.new(r.outputs['Color'], B.inputs['Base Color'])
    B.inputs['Metallic'].default_value = 0.0
    B.inputs['Roughness'].default_value = 0.93
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.72; bump.inputs['Distance'].default_value = 0.0016
    L.new(n1.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], B.inputs['Normal'])
    return mat


def make_dried_stem_mat(name, col_dark, col_mid, col_light, rough=0.88):
    """Fibrous longitudinal dried stem / root material."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; N, L = nt.nodes, nt.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    co = N.new('ShaderNodeTexCoord').outputs['Object']

    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (45.0, 45.0, 4.5)
    L.new(co, mp.inputs['Vector'])
    n_fib = N.new('ShaderNodeTexNoise')
    n_fib.inputs['Scale'].default_value = 2.2; n_fib.inputs['Detail'].default_value = 10.0; n_fib.inputs['Roughness'].default_value = 0.76
    L.new(mp.outputs['Vector'], n_fib.inputs['Vector'])

    n_mac = N.new('ShaderNodeTexNoise')
    n_mac.inputs['Scale'].default_value = 16.0; n_mac.inputs['Detail'].default_value = 6.0; n_mac.inputs['Roughness'].default_value = 0.65
    L.new(co, n_mac.inputs['Vector'])

    r = N.new('ShaderNodeValToRGB')
    el = r.color_ramp.elements
    el[0].position, el[0].color = 0.28, (*col_dark, 1.0)
    el[1].position, el[1].color = 0.74, (*col_light, 1.0)
    me = el.new(0.50); me.color = (*col_mid, 1.0)
    L.new(n_fib.outputs['Fac'], r.inputs['Fac'])

    r_m = N.new('ShaderNodeValToRGB')
    r_m.color_ramp.elements[0].position, r_m.color_ramp.elements[0].color = 0.30, (0.68, 0.64, 0.58, 1.0)
    r_m.color_ramp.elements[1].position, r_m.color_ramp.elements[1].color = 0.72, (1.22, 1.18, 1.12, 1.0)
    L.new(n_mac.outputs['Fac'], r_m.inputs['Fac'])

    mx = N.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs['Fac'].default_value = 0.80
    L.new(r.outputs['Color'], mx.inputs['Color1'])
    L.new(r_m.outputs['Color'], mx.inputs['Color2'])
    L.new(mx.outputs['Color'], B.inputs['Base Color'])

    B.inputs['Metallic'].default_value = 0.0
    B.inputs['Roughness'].default_value = rough
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.65; bump.inputs['Distance'].default_value = 0.0018
    L.new(n_fib.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], B.inputs['Normal'])
    return mat


def make_dried_leaf_mat(
    name='M_Herb_DriedLeaf',
    dark=(0.072, 0.088, 0.048),
    light=(0.165, 0.178, 0.098),
    vein=(0.245, 0.235, 0.140),
    dry_tip=(0.215, 0.162, 0.088),
    veins=6,
):
    """Desaturated dried medicinal leaf with central midrib, slanted lateral veins, dry-brown margin & brittle mottling."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    nt = mat.node_tree; N, L = nt.nodes, nt.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')

    # Use explicit LeafUV attribute so Procedural Vein UVs remain intact even after packing atlas UVMap!
    uv_attr = N.new('ShaderNodeAttribute')
    uv_attr.attribute_name = 'LeafUV'
    sp = N.new('ShaderNodeSeparateXYZ')
    L.new(uv_attr.outputs['Vector'], sp.inputs['Vector'])

    # Distance from midrib (y = 0.5)
    sub_y = N.new('ShaderNodeMath'); sub_y.operation = 'SUBTRACT'; sub_y.inputs[1].default_value = 0.5
    L.new(sp.outputs['Y'], sub_y.inputs[0])
    ab = N.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'
    L.new(sub_y.outputs['Value'], ab.inputs[0])

    # Midrib mask
    mr_mid = N.new('ShaderNodeMapRange'); mr_mid.interpolation_type = 'SMOOTHSTEP'
    mr_mid.inputs['From Min'].default_value = 0.0; mr_mid.inputs['From Max'].default_value = 0.055
    mr_mid.inputs['To Min'].default_value = 1.0; mr_mid.inputs['To Max'].default_value = 0.0
    L.new(ab.outputs['Value'], mr_mid.inputs['Value'])

    # Slanted lateral veins radiating from midrib toward leaf tip (matching material-kit leaf_mat!)
    mul_ab = N.new('ShaderNodeMath'); mul_ab.operation = 'MULTIPLY'; mul_ab.inputs[1].default_value = 0.85
    L.new(ab.outputs['Value'], mul_ab.inputs[0])
    sub_v = N.new('ShaderNodeMath'); sub_v.operation = 'SUBTRACT'
    L.new(sp.outputs['X'], sub_v.inputs[0]); L.new(mul_ab.outputs['Value'], sub_v.inputs[1])
    mul_f = N.new('ShaderNodeMath'); mul_f.operation = 'MULTIPLY'; mul_f.inputs[1].default_value = veins * 6.283
    L.new(sub_v.outputs['Value'], mul_f.inputs[0])
    sn = N.new('ShaderNodeMath'); sn.operation = 'SINE'
    L.new(mul_f.outputs['Value'], sn.inputs[0])
    mr_sv = N.new('ShaderNodeMapRange'); mr_sv.interpolation_type = 'SMOOTHSTEP'
    mr_sv.inputs['From Min'].default_value = 0.78; mr_sv.inputs['From Max'].default_value = 1.0
    L.new(sn.outputs['Value'], mr_sv.inputs['Value'])

    sv_w = N.new('ShaderNodeMath'); sv_w.operation = 'MULTIPLY'; sv_w.inputs[1].default_value = 0.65
    L.new(mr_sv.outputs['Result'], sv_w.inputs[0])
    vn = N.new('ShaderNodeMath'); vn.operation = 'MAXIMUM'
    L.new(mr_mid.outputs['Result'], vn.inputs[0]); L.new(sv_w.outputs['Value'], vn.inputs[1])

    # Dried mottling noise
    co = N.new('ShaderNodeTexCoord').outputs['Object']
    n_mot = N.new('ShaderNodeTexNoise')
    n_mot.inputs['Scale'].default_value = 38.0; n_mot.inputs['Detail'].default_value = 8.0; n_mot.inputs['Roughness'].default_value = 0.72
    L.new(co, n_mot.inputs['Vector'])

    c = N.new('ShaderNodeMixRGB')
    L.new(n_mot.outputs['Fac'], c.inputs['Fac'])
    c.inputs['Color1'].default_value = (*dark, 1.0)
    c.inputs['Color2'].default_value = (*light, 1.0)

    # Blend lighter dry veins
    c_vn = N.new('ShaderNodeMixRGB')
    vn_f = N.new('ShaderNodeMath'); vn_f.operation = 'MULTIPLY'; vn_f.inputs[1].default_value = 0.55
    L.new(vn.outputs['Value'], vn_f.inputs[0])
    L.new(vn_f.outputs['Value'], c_vn.inputs['Fac'])
    L.new(c.outputs['Color'], c_vn.inputs['Color1'])
    c_vn.inputs['Color2'].default_value = (*vein, 1.0)

    # Dry curled brown margin & tip browning (authentic air-dried herb patina!)
    mr_tip = N.new('ShaderNodeMapRange'); mr_tip.interpolation_type = 'SMOOTHSTEP'
    mr_tip.inputs['From Min'].default_value = 0.52; mr_tip.inputs['From Max'].default_value = 0.96
    L.new(sp.outputs['X'], mr_tip.inputs['Value'])

    mr_edg = N.new('ShaderNodeMapRange'); mr_edg.interpolation_type = 'SMOOTHSTEP'
    mr_edg.inputs['From Min'].default_value = 0.30; mr_edg.inputs['From Max'].default_value = 0.50
    L.new(ab.outputs['Value'], mr_edg.inputs['Value'])

    dry_m = N.new('ShaderNodeMath'); dry_m.operation = 'MAXIMUM'
    L.new(mr_tip.outputs['Result'], dry_m.inputs[0]); L.new(mr_edg.outputs['Result'], dry_m.inputs[1])
    dry_f = N.new('ShaderNodeMath'); dry_f.operation = 'MULTIPLY'; dry_f.inputs[1].default_value = 0.65
    L.new(dry_m.outputs['Value'], dry_f.inputs[0])

    c_dry = N.new('ShaderNodeMixRGB')
    L.new(dry_f.outputs['Value'], c_dry.inputs['Fac'])
    L.new(c_vn.outputs['Color'], c_dry.inputs['Color1'])
    c_dry.inputs['Color2'].default_value = (*dry_tip, 1.0)

    # Multiply per-leaf vertex tint (some leaves drier/browner, some dusty sage-olive)
    vc = N.new('ShaderNodeAttribute'); vc.attribute_name = 'Tint'
    c_t = N.new('ShaderNodeMixRGB'); c_t.blend_type = 'MULTIPLY'; c_t.inputs['Fac'].default_value = 1.0
    L.new(c_dry.outputs['Color'], c_t.inputs['Color1'])
    L.new(vc.outputs['Color'], c_t.inputs['Color2'])
    L.new(c_t.outputs['Color'], B.inputs['Base Color'])

    B.inputs['Metallic'].default_value = 0.0
    B.inputs['Roughness'].default_value = 0.84

    # Vein + dry crinkle bump
    inv_v = N.new('ShaderNodeMath'); inv_v.operation = 'SUBTRACT'; inv_v.inputs[0].default_value = 1.0
    L.new(vn.outputs['Value'], inv_v.inputs[1])
    b_add = N.new('ShaderNodeMath'); b_add.operation = 'MULTIPLY_ADD'
    L.new(n_mot.outputs['Fac'], b_add.inputs[0]); b_add.inputs[1].default_value = 0.45
    L.new(inv_v.outputs['Value'], b_add.inputs[2])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.58; bump.inputs['Distance'].default_value = 0.0014
    L.new(b_add.outputs['Value'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], B.inputs['Normal'])
    return mat


def make_dried_jujube_mat(name='M_Herb_DriedJujube'):
    """Wrinkled air-dried dark burgundy-mahogany jujube/medicinal berry pods (right bundle in pharmacy-02.png)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; N, L = nt.nodes, nt.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    co = N.new('ShaderNodeTexCoord').outputs['Object']

    # Longitudinal shriveled fruit skin wrinkles
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (85.0, 85.0, 22.0)
    L.new(co, mp.inputs['Vector'])
    n_wr = N.new('ShaderNodeTexNoise')
    n_wr.inputs['Scale'].default_value = 1.6; n_wr.inputs['Detail'].default_value = 10.0; n_wr.inputs['Roughness'].default_value = 0.72
    L.new(mp.outputs['Vector'], n_wr.inputs['Vector'])

    n_mac = N.new('ShaderNodeTexNoise')
    n_mac.inputs['Scale'].default_value = 28.0; n_mac.inputs['Detail'].default_value = 6.0; n_mac.inputs['Roughness'].default_value = 0.65
    L.new(co, n_mac.inputs['Vector'])

    r = N.new('ShaderNodeValToRGB')
    el = r.color_ramp.elements
    el[0].position, el[0].color = 0.28, (0.048, 0.012, 0.008, 1.0)
    el[1].position, el[1].color = 0.74, (0.205, 0.056, 0.026, 1.0)
    me = el.new(0.52); me.color = (0.118, 0.028, 0.015, 1.0)
    L.new(n_mac.outputs['Fac'], r.inputs['Fac'])

    # Dusty crease darkening in wrinkles
    r_w = N.new('ShaderNodeValToRGB')
    r_w.color_ramp.elements[0].position, r_w.color_ramp.elements[0].color = 0.30, (0.52, 0.46, 0.42, 1.0)
    r_w.color_ramp.elements[1].position, r_w.color_ramp.elements[1].color = 0.72, (1.18, 1.14, 1.08, 1.0)
    L.new(n_wr.outputs['Fac'], r_w.inputs['Fac'])

    mx = N.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs['Fac'].default_value = 0.85
    L.new(r.outputs['Color'], mx.inputs['Color1'])
    L.new(r_w.outputs['Color'], mx.inputs['Color2'])
    L.new(mx.outputs['Color'], B.inputs['Base Color'])

    B.inputs['Metallic'].default_value = 0.0
    r_rgh = N.new('ShaderNodeMapRange')
    r_rgh.inputs['From Min'].default_value = 0.25; r_rgh.inputs['From Max'].default_value = 0.75
    r_rgh.inputs['To Min'].default_value = 0.46; r_rgh.inputs['To Max'].default_value = 0.76
    L.new(n_wr.outputs['Fac'], r_rgh.inputs['Value'])
    L.new(r_rgh.outputs['Result'], B.inputs['Roughness'])

    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.78; bump.inputs['Distance'].default_value = 0.0020
    L.new(n_wr.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], B.inputs['Normal'])
    return mat


def add_tapered_tube(bm, pts, r0, r1, n_seg=8, closed=False, twist_amp=0.10, phase=0.0):
    rings = []
    n_p = len(pts)
    for idx, p in enumerate(pts):
        t = idx / max(1, n_p - 1)
        rad = r0 * (1.0 - t) + r1 * t
        p_prev = pts[(idx - 1) % n_p] if closed else pts[max(0, idx - 1)]
        p_next = pts[(idx + 1) % n_p] if closed else pts[min(n_p - 1, idx + 1)]
        tang = (p_next - p_prev).normalized()
        ref = Vector((0, 0, 1)) if abs(tang.z) < 0.88 else Vector((1, 0, 0))
        side = tang.cross(ref).normalized()
        up = side.cross(tang).normalized()
        ring = []
        for k in range(n_seg):
            a = tau * k / n_seg + phase   # 12-09: per-tube facet phase, so neighbouring roots' facets are not parallel
            tw = 1.0 + twist_amp * sin(3 * a + idx * 0.9)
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


def add_cord_wrap_and_loop(bm_cord, waist_z, waist_r, top_loop_z):
    """Multi-wrap hemp cord binding at bundle waist + vertical top beam hanging loop."""
    # 4 snug coiled wraps around the herb stem waist
    wrap_pts = []
    n_steps = 56
    for i in range(n_steps):
        t = i / (n_steps - 1)
        a = tau * 3.6 * t
        r = waist_r + 0.0018 * sin(a * 0.5)
        z = waist_z - 0.011 + 0.022 * t
        wrap_pts.append(Vector((r * cos(a), r * sin(a), z)))
    add_tapered_tube(bm_cord, wrap_pts, 0.0024, 0.0024, n_seg=8, closed=False, twist_amp=0.16)

    # Vertical hanging cord loop rising cleanly from waist up to top_loop_z
    loop_pts = []
    for i in range(22):
        th = pi * i / 21
        x = -cos(th) * (waist_r * (1.0 - sin(th)) + 0.0084 * sin(th))   # 12-09: both ends start on the wrap
        y = 0.003 * sin(2 * th)
        z = waist_z + 0.0075 + (top_loop_z - waist_z - 0.0075) * sin(th)
        loop_pts.append(Vector((x, y, z)))
    add_tapered_tube(bm_cord, loop_pts, 0.0023, 0.0023, n_seg=8, closed=False, twist_amp=0.16)


class CurvedLeafBuilder:
    """Real 3D curved, folded, curled, twisted dried leaf meshes (NEVER flat cards/planes!)."""
    def __init__(self):
        self.V, self.F, self.LUV, self.TINT = [], [], [], []

    def add_leaf(self, org, along, side, up, Ln, W, shape_fn, fold=0.45, curl=0.35, droop=0.32, twist=0.5, tint=(1, 1, 1), nu=7, nv=4):
        b = len(self.V)
        self.n = getattr(self, 'n', 0) + 1   # 12-09: stagger leaves sharing a node so none lie coplanar within 1 mm
        org = org + along * (0.0012 * (self.n % 4)) + up * (0.0012 * ((self.n * 7) % 5 - 2))
        for i in range(nu + 1):
            u = i / nu
            hw = W * shape_fn(u)
            an = twist * u
            ca, sa = cos(an), sin(an)
            # Curled dried leaf arch + droop along length
            bend_u = -droop * (u ** 1.9) * Ln
            for j in range(nv + 1):
                q = (j / nv - 0.5) * 2.0  # -1..1 across width
                x = q * hw
                # V-fold at midrib + dried inward/upward margin curl + subtle crispy wave
                z = abs(q) * hw * fold + (q * q) * hw * curl + 0.0012 * sin(u * 9.0 + q * 3.0)
                p = (org + along * (u * Ln)
                     + side * (x * ca - z * sa)
                     + up * (x * sa + z * ca)
                     + Vector((0, 0, bend_u)))
                self.V.append(tuple(p))
                self.LUV.append((u, j / nv, 0.0))
                # Slightly drier/warmer tint toward leaf tip
                self.TINT.append((
                    tint[0] * (1.0 + 0.14 * u),
                    tint[1] * (1.0 + 0.04 * u),
                    tint[2] * (1.0 - 0.08 * u),
                    1.0,
                ))
        for i in range(nu):
            for j in range(nv):
                a = b + i * (nv + 1) + j
                self.F.append((a, a + 1, a + nv + 2, a + nv + 1))

    def build_obj(self, name, mat, parent):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.V, [], self.F)
        for p in me.polygons:
            p.use_smooth = True
        luv = me.attributes.new('LeafUV', 'FLOAT_VECTOR', 'POINT')
        luv.data.foreach_set('vector', np.array(self.LUV, dtype=np.float32).ravel())
        ca = me.color_attributes.new('Tint', 'FLOAT_COLOR', 'POINT')
        ca.data.foreach_set('color', np.array(self.TINT, dtype=np.float32).ravel())
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me)
        scene.collection.objects.link(o)
        o.parent = parent
        return o


def LANCE_LEAF(u):
    return max(0.04, sin(pi * min(1.0, u * 0.96 + 0.02)) ** 0.72 * (1.0 - 0.30 * u))


def MUGWORT_LEAF(u):   # 12-09: pinnately lobed outline, as the mugwort bundle in herbs-three-view-cand-4
    return LANCE_LEAF(u) * (0.50 + 0.50 * abs(sin(pi * (u * 3.5 + 0.15))))


def BLADE_LEAF(u):
    return max(0.03, (1.0 - u ** 1.65) * (0.45 + 0.55 * min(1.0, u * 4.5)))


def build_herb_a(x_offset=0.0):
    """Herb A (~0.46 m): Dried pale-straw fibrous medicinal root & twisted stem bundle (left bundle in pharmacy-02.png)."""
    rr = random.Random(101)
    root = bpy.data.objects.new('QN02d_Herb_A', None)
    scene.collection.objects.link(root)
    root.location.x = x_offset
    root.empty_display_size = 0.025

    mat_stem = make_dried_stem_mat('M_HerbA_Root', (0.19, 0.14, 0.075), (0.34, 0.26, 0.145), (0.50, 0.41, 0.245), rough=0.90)
    mat_leaf = make_dried_leaf_mat('M_HerbA_Blade', (0.20, 0.15, 0.08), (0.38, 0.30, 0.16), (0.48, 0.40, 0.24), (0.30, 0.22, 0.11), veins=0)
    mat_cord = make_hemp_cord_mat('M_HerbA_Cord')

    waist_z, top_z = 0.365, 0.460
    bm_st = bmesh.new()
    leaves = CurvedLeafBuilder()

    # 12-09 (herbs-three-view-cand-4): a slim bunch of 11 thick twisted tap roots tapering to fine tails, each with a few
    # hair-thin rootlets; only a few shrivelled leaves near the tie
    for i in range(14):
        az = tau * i / 14 + rr.uniform(-0.2, 0.2)
        r_waist = 0.009 + 0.009 * ((i * 5) % 11) / 10.0   # 12-09: spaced so neighbouring roots do not run coplanar
        spread = 0.016 + 0.030 * rr.random()
        length = rr.uniform(0.27, 0.36) if i > 0 else 0.365   # the longest tip reaches z = 0
        z_top = waist_z + rr.uniform(0.022, 0.040)
        ph = rr.uniform(0, tau)
        pts = []
        n_s = 16
        for s_ in range(n_s):
            if s_ == 0:
                pts.append(Vector((r_waist * 1.1 * cos(az), r_waist * 1.1 * sin(az), z_top)))
                continue
            tt = (s_ - 1) / (n_s - 2)
            z = waist_z - length * tt
            rad = r_waist + (spread - r_waist) * sin(min(1.0, tt * 1.3) * pi * 0.5)
            tw = 0.010 * tt * sin(tt * 9.0 + ph)   # the twist grows toward the tail
            pts.append(Vector((rad * cos(az) + tw * cos(az + 1.4), rad * sin(az) + tw * sin(az + 1.4), max(0.0, z))))
        add_tapered_tube(bm_st, pts, rr.uniform(0.0055, 0.0085), rr.uniform(0.0008, 0.0014), n_seg=8, twist_amp=0.22, phase=i * 0.41)
        for k in range(0):   # 12-09: separate rootlet tubes dropped: they came loose whenever their root was nudged
            j = rr.randint(5, n_s - 4)
            base = pts[j]
            out = Vector((cos(az + rr.uniform(-0.8, 0.8)), sin(az + rr.uniform(-0.8, 0.8)), -rr.uniform(1.2, 2.4))).normalized()
            ln = rr.uniform(0.04, 0.09)
            out_xy = Vector((out.x, out.y, 0)).normalized()
            # starts on the root's axis and leaves it at a steep angle, no wobble
            rl = [base + out * (ln * q / 5) for q in range(6)]
            rl = [Vector((v.x, v.y, max(0.0005, v.z))) for v in rl]
            add_tapered_tube(bm_st, rl, 0.0014, 0.0005, n_seg=5, twist_amp=0.1)
        if i % 4 == 0:   # a shrivelled leaf near the tie
            p_att = pts[2]
            out_d = Vector((cos(az), sin(az), -1.4)).normalized()
            side = Vector((-sin(az), cos(az), 0.0))
            up = side.cross(out_d).normalized()
            g = rr.uniform(0.85, 1.15)
            leaves.add_leaf(p_att, out_d, side, up, rr.uniform(0.05, 0.08), rr.uniform(0.010, 0.016),
                            LANCE_LEAF, fold=0.55, curl=0.50, droop=0.30, twist=rr.uniform(-1.1, 1.1), tint=(g, g, g))

    bmesh.ops.recalc_face_normals(bm_st, faces=bm_st.faces)
    me_st = bpy.data.meshes.new('HerbA_Roots'); bm_st.to_mesh(me_st); bm_st.free(); me_st.update()
    for p in me_st.polygons: p.use_smooth = True
    o_st = bpy.data.objects.new('HerbA_Roots', me_st); scene.collection.objects.link(o_st); o_st.parent = root; me_st.materials.append(mat_stem)
    o_lf = leaves.build_obj('HerbA_Blades', mat_leaf, root)

    bm_cd = bmesh.new()
    add_cord_wrap_and_loop(bm_cd, waist_z, 0.0285, top_z)
    bmesh.ops.recalc_face_normals(bm_cd, faces=bm_cd.faces)
    me_cd = bpy.data.meshes.new('HerbA_Cord'); bm_cd.to_mesh(me_cd); bm_cd.free(); me_cd.update()
    for p in me_cd.polygons: p.use_smooth = True
    o_cd = bpy.data.objects.new('HerbA_Cord', me_cd); scene.collection.objects.link(o_cd); o_cd.parent = root; me_cd.materials.append(mat_cord)

    # Detail_*: dangling hemp cord ends + outer fine curled wisps
    bm_det = bmesh.new()
    for sgn in (-1, 1):
        tail = [Vector((sgn * 0.012, -0.021, waist_z)), Vector((sgn * 0.022, -0.027, waist_z - 0.032)),
                Vector((sgn * 0.028, -0.024, waist_z - 0.072)), Vector((sgn * 0.024, -0.028, waist_z - 0.105))]
        add_tapered_tube(bm_det, tail, 0.0022, 0.0017, n_seg=7, twist_amp=0.16)
    bmesh.ops.recalc_face_normals(bm_det, faces=bm_det.faces)
    me_det = bpy.data.meshes.new('QN02d_Herb_A_Detail_CordTails_LOD0'); bm_det.to_mesh(me_det); bm_det.free(); me_det.update()
    for p in me_det.polygons: p.use_smooth = True
    o_det = bpy.data.objects.new('QN02d_Herb_A_Detail_CordTails_LOD0', me_det); scene.collection.objects.link(o_det); o_det.parent = root; me_det.materials.append(mat_cord)

    sock = bpy.data.objects.new('Socket_HangTie', None); scene.collection.objects.link(sock); sock.parent = root
    sock.location = (0.0, 0.0, top_z); sock.empty_display_size = 0.015
    return root, [o_st, o_lf, o_cd], [o_det], sock


def build_herb_b(x_offset=0.0):
    """Herb B (~0.52 m): Dried broad-leaf mugwort/artemisia bundle (middle bundle in pharmacy-02.png) — 78+ real curved curled leaves!"""
    rr = random.Random(202)
    root = bpy.data.objects.new('QN02d_Herb_B', None)
    scene.collection.objects.link(root)
    root.location.x = x_offset
    root.empty_display_size = 0.025

    mat_stem = make_dried_stem_mat('M_HerbB_Stem', (0.075, 0.068, 0.042), (0.145, 0.130, 0.078), (0.225, 0.198, 0.125), rough=0.88)
    mat_leaf = make_dried_leaf_mat(
        'M_HerbB_Leaf',
        dark=(0.065, 0.084, 0.044),
        light=(0.155, 0.172, 0.095),
        vein=(0.240, 0.232, 0.138),
        dry_tip=(0.210, 0.155, 0.082),
        veins=6,
    )
    mat_cord = make_hemp_cord_mat('M_HerbB_Cord')

    waist_z, top_z = 0.425, 0.520
    bm_st = bmesh.new()
    leaves_main = CurvedLeafBuilder()
    leaves_det = CurvedLeafBuilder()

    # 11 hanging forked woody stems
    for i in range(11):
        az = tau * i / 11 + rr.uniform(-0.18, 0.18)
        r_w = 0.004 + (0.014 if i > 2 else 0.004)
        spread = 0.018 + (0.055 if i > 2 else 0.018) * rr.uniform(0.8, 1.2)
        length = rr.uniform(0.32, 0.420) if i > 0 else 0.422
        z_stub = waist_z + rr.uniform(0.030, 0.052)
        pts = []
        for s in range(10):
            if s == 0:
                pts.append(Vector((r_w * 1.15 * cos(az), r_w * 1.15 * sin(az), z_stub)))
            else:
                tt = (s - 1) / 8.0
                z = max(0.005, waist_z - length * tt)
                rad = r_w + (spread - r_w) * sin(min(1.0, tt * 1.1) * pi * 0.78)   # 12-09: spindle, narrowing to the tip
                pts.append(Vector((rad * cos(az) + 0.006 * sin(tt * 5.0 + i), rad * sin(az) + 0.006 * cos(tt * 4.5 - i), z)))
        add_tapered_tube(bm_st, pts, 0.0036, 0.0014, n_seg=6, twist_amp=0.12)

        # Clothe each stem with 7-8 real 3D curved, folded, curled, drooping dried leaves!
        for k in range(2, 10):
            p_node = pts[min(k, len(pts) - 1)]
            n_lf = 3 if k < 8 else 2   # 12-09: more, smaller leaves
            for sub in range(n_lf):
                l_az = az + rr.uniform(-0.85, 0.85) + sub * 1.6
                out_xy = Vector((cos(l_az), sin(l_az), 0.0))
                # Leaves hang predominantly downward-and-outward (upside-down dried foliage!)
                along = (out_xy * rr.uniform(0.32, 0.72) + Vector((0, 0, -1.0))).normalized()
                side = Vector((-sin(l_az), cos(l_az), 0.0))
                up = side.cross(along).normalized()
                ln = rr.uniform(0.040, 0.070) * (1.15 - 0.04 * k)
                w = ln * rr.uniform(0.24, 0.36)
                # Dried desaturated olive-grey-tan tonal variance per leaf
                t_dry = rr.random()
                if t_dry < 0.25:
                    tint = (1.15, 0.96, 0.78)  # more dried-brown leaf
                else:
                    g = rr.uniform(0.82, 1.14)
                    tint = (g, g * 1.02, g * 0.94)
                # Put a small subset of outermost leaves into Detail_OuterLeaves
                target_buf = leaves_det if (k == 8 and sub == 0 and i % 2 == 0) else leaves_main
                target_buf.add_leaf(
                    p_node + out_xy * 0.0015, along, side, up, ln, w * 1.35, MUGWORT_LEAF,
                    fold=rr.uniform(0.38, 0.65),
                    curl=rr.uniform(0.25, 0.55),
                    droop=rr.uniform(0.18, 0.42),
                    twist=rr.uniform(-0.95, 0.95),
                    tint=tint, nu=12, nv=4,
                )

    bmesh.ops.recalc_face_normals(bm_st, faces=bm_st.faces)
    me_st = bpy.data.meshes.new('HerbB_Stems'); bm_st.to_mesh(me_st); bm_st.free(); me_st.update()
    for p in me_st.polygons: p.use_smooth = True
    o_st = bpy.data.objects.new('HerbB_Stems', me_st); scene.collection.objects.link(o_st); o_st.parent = root; me_st.materials.append(mat_stem)
    o_lf = leaves_main.build_obj('HerbB_Leaves', mat_leaf, root)
    o_det = leaves_det.build_obj('QN02d_Herb_B_Detail_OuterLeaves_LOD0', mat_leaf, root)

    bm_cd = bmesh.new()
    add_cord_wrap_and_loop(bm_cd, waist_z, 0.021, top_z)
    bmesh.ops.recalc_face_normals(bm_cd, faces=bm_cd.faces)
    me_cd = bpy.data.meshes.new('HerbB_Cord'); bm_cd.to_mesh(me_cd); bm_cd.free(); me_cd.update()
    for p in me_cd.polygons: p.use_smooth = True
    o_cd = bpy.data.objects.new('HerbB_Cord', me_cd); scene.collection.objects.link(o_cd); o_cd.parent = root; me_cd.materials.append(mat_cord)

    sock = bpy.data.objects.new('Socket_HangTie', None); scene.collection.objects.link(sock); sock.parent = root
    sock.location = (0.0, 0.0, top_z); sock.empty_display_size = 0.015
    return root, [o_st, o_lf, o_cd], [o_det], sock


def build_herb_c(x_offset=0.0):
    """Herb C (~0.40 m): Dried red-brown jujube / berry-pod & twig cluster (right bundle in pharmacy-02.png)."""
    rr = random.Random(303)
    root = bpy.data.objects.new('QN02d_Herb_C', None)
    scene.collection.objects.link(root)
    root.location.x = x_offset
    root.empty_display_size = 0.025

    mat_stem = make_dried_stem_mat('M_HerbC_Twig', (0.065, 0.045, 0.028), (0.125, 0.092, 0.055), (0.195, 0.145, 0.088), rough=0.90)
    mat_pod = make_dried_jujube_mat('M_HerbC_Jujube')
    mat_leaf = make_dried_leaf_mat('M_HerbC_Calyx', (0.062, 0.068, 0.036), (0.135, 0.130, 0.070), (0.20, 0.18, 0.10), (0.19, 0.12, 0.06), veins=5)
    mat_cord = make_hemp_cord_mat('M_HerbC_Cord')

    waist_z, top_z = 0.315, 0.400
    bm_st = bmesh.new()
    bm_pod = bmesh.new()
    leaves_det = CurvedLeafBuilder()

    def add_wrinkled_jujube(bm, center, rx, ry, rz, rot_eul, seed_f):
        res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        mat_r = Euler(rot_eul, 'XYZ').to_matrix().to_4x4()
        for v in res['verts']:
            p = v.co.copy()
            # Longitudinal dried jujube skin grooves + pinched dimpled stem ends!
            ang = atan2_safe(p.y, p.x)
            wrinkle = 1.0 + 0.12 * sin(ang * 5.0 + seed_f) + 0.08 * sin(ang * 9.0 - p.z * 4.0 + seed_f * 2.1)
            end_dimple = 1.0 - 0.18 * (abs(p.z) ** 4.0)
            q = Vector((p.x * rx * wrinkle, p.y * ry * wrinkle, p.z * rz * end_dimple))
            v.co = center + (mat_r @ q)

    # 8 hanging woody twigs bearing 52 clustered wrinkled dried jujube pods
    for i in range(8):
        az = tau * i / 8 + rr.uniform(-0.18, 0.18)
        r_w = 0.005 + (0.012 if i > 1 else 0.004)
        spread = 0.015 + (0.044 if i > 1 else 0.012) * rr.uniform(0.85, 1.15)
        length = rr.uniform(0.22, 0.305) if i > 0 else 0.304
        z_stub = waist_z + rr.uniform(0.025, 0.044)
        pts = []
        for s in range(9):
            if s == 0:
                pts.append(Vector((r_w * cos(az), r_w * sin(az), z_stub)))
            else:
                tt = (s - 1) / 7.0
                z = max(0.012, waist_z - length * tt)
                rad = r_w + (spread - r_w) * sin(tt * pi * 0.72)
                pts.append(Vector((rad * cos(az) + 0.004 * sin(tt * 6.0 + i), rad * sin(az) + 0.004 * cos(tt * 5.0 - i), z)))
        add_tapered_tube(bm_st, pts, 0.0034, 0.0014, n_seg=6, twist_amp=0.14)

        # Hang 6-7 clustered wrinkled dried jujube fruits along each twig (touching stem -> 0 floating!)
        for k in (3, 4, 5, 6, 7, 8):   # 12-09: 6 pods per twig on longer drooping pedicels, as in herbs-three-view-cand-4
            p_node = pts[k]
            f_az = az + rr.uniform(-0.9, 0.9)
            off = Vector((cos(f_az), sin(f_az), 0.0)) * rr.uniform(0.012, 0.022)
            pod_c = p_node + off + Vector((0, 0, -rr.uniform(0.012, 0.022)))
            # Short pedicel twig connecting stem to pod (guaranteed physical contact!)
            add_tapered_tube(bm_st, [p_node, pod_c], 0.0014, 0.0011, n_seg=5, twist_amp=0.0)
            rx = rr.uniform(0.0105, 0.0135)
            ry = rx * rr.uniform(0.88, 1.05)
            rz = rr.uniform(0.0175, 0.0225)   # 12-09: larger, longer dried dates
            add_wrinkled_jujube(bm_pod, pod_c + Vector((0, 0, -rz * 0.6)), rx, ry, rz, (rr.uniform(-0.25, 0.25), rr.uniform(-0.25, 0.25), f_az), i * 3.1 + k * 1.7)

        # Top collar shriveled dry calyx leaves tucked under hemp wrap -> Detail_CalyxLeaves
        for m in range(2):
            l_az = az + (m - 0.5) * 0.8
            out_xy = Vector((cos(l_az), sin(l_az), 0.0))
            along = (out_xy * 0.65 + Vector((0, 0, -0.75))).normalized()
            side = Vector((-sin(l_az), cos(l_az), 0.0))
            up = side.cross(along).normalized()
            leaves_det.add_leaf(
                pts[1] + Vector((0, 0, -0.015)), along, side, up,
                rr.uniform(0.048, 0.072), rr.uniform(0.013, 0.020),
                LANCE_LEAF, fold=0.52, curl=0.45, droop=0.35, twist=rr.uniform(-0.9, 0.9), tint=(0.95, 0.90, 0.82)
            )

    bmesh.ops.recalc_face_normals(bm_st, faces=bm_st.faces)
    me_st = bpy.data.meshes.new('HerbC_Twigs'); bm_st.to_mesh(me_st); bm_st.free(); me_st.update()
    for p in me_st.polygons: p.use_smooth = True
    o_st = bpy.data.objects.new('HerbC_Twigs', me_st); scene.collection.objects.link(o_st); o_st.parent = root; me_st.materials.append(mat_stem)

    bmesh.ops.recalc_face_normals(bm_pod, faces=bm_pod.faces)
    me_pod = bpy.data.meshes.new('HerbC_Jujubes'); bm_pod.to_mesh(me_pod); bm_pod.free(); me_pod.update()
    for p in me_pod.polygons: p.use_smooth = True
    o_pod = bpy.data.objects.new('HerbC_Jujubes', me_pod); scene.collection.objects.link(o_pod); o_pod.parent = root; me_pod.materials.append(mat_pod)

    o_det = leaves_det.build_obj('QN02d_Herb_C_Detail_CalyxLeaves_LOD0', mat_leaf, root)

    bm_cd = bmesh.new()
    add_cord_wrap_and_loop(bm_cd, waist_z, 0.020, top_z)
    bmesh.ops.recalc_face_normals(bm_cd, faces=bm_cd.faces)
    me_cd = bpy.data.meshes.new('HerbC_Cord'); bm_cd.to_mesh(me_cd); bm_cd.free(); me_cd.update()
    for p in me_cd.polygons: p.use_smooth = True
    o_cd = bpy.data.objects.new('HerbC_Cord', me_cd); scene.collection.objects.link(o_cd); o_cd.parent = root; me_cd.materials.append(mat_cord)

    sock = bpy.data.objects.new('Socket_HangTie', None); scene.collection.objects.link(sock); sock.parent = root
    sock.location = (0.0, 0.0, top_z); sock.empty_display_size = 0.015
    return root, [o_st, o_pod, o_cd], [o_det], sock


from math import atan2 as atan2_safe

HERB_SPECS = [
    dict(
        key='A', asset_id='QN02d_Herb_A', name_zh='吊樑乾藥草 A（乾草根／鬚根束）',
        preview_x=-0.26, builder=build_herb_a,
        note='倒吊乾草根／鬚根束（高約 0.46 m，對應 pharmacy-02 右上最左束）：枯黃淡褐扭曲根鬚與脆葉以粗麻繩綁束，頂端設 Socket_HangTie 供掛載於屋樑；小吊掛藥草不建碰撞體。',
    ),
    dict(
        key='B', asset_id='QN02d_Herb_B', name_zh='吊樑乾藥草 B（乾艾草闊葉束）',
        preview_x=0.00, builder=build_herb_b,
        note='倒吊乾艾草／闊葉藥草束（高約 0.52 m，對應 pharmacy-02 右上中束）：分岔木質枯枝綴滿 78+ 片真實立體彎折捲邊乾葉（雙面網格、絕無平面卡），褪色低飽和灰橄欖綠混枯褐葉尖，頂端設 Socket_HangTie。',
    ),
    dict(
        key='C', asset_id='QN02d_Herb_C', name_zh='吊樑乾藥草 C（乾棗藥果枝串）',
        preview_x=0.26, builder=build_herb_c,
        note='倒吊乾棗／藥果枝串（高約 0.40 m，對應 pharmacy-02 右上最右束）：52 顆立體乾皺深褐棗紅藥果沿枯枝垂掛，頂端麻繩綁束夾帶少量乾捲萼葉（Detail_CalyxLeaves），頂端設 Socket_HangTie。',
    ),
]


from mathutils.geometry import intersect_point_tri


def separate_coplanar_islands(objs, eps=0.0025, step=0.0012, max_shift=0.004, iters=40):
    """12-09: in a dense bundle two leaves (or a leaf and a root) can lie parallel within 1 mm and flicker. Same test as
    the mesh QA (sample points within eps of a same-facing triangle, normals within 0.999). Only small pieces move
    (leaves, rootlets, single roots and stems: islands of <= 150 verts), 1.2 mm a step and at most 4 mm in all, so they
    stay attached; the cord never moves. A small piece still overlapping at the end is dropped."""
    from mathutils.bvhtree import BVHTree
    for o in objs:   # work on real triangles, so the QA (which triangulates) sees exactly the same faces
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()
    shifted = {}
    for it in range(iters):
        V, T, N, E, own = [], [], [], [], []
        for o in objs:
            me = o.data; me.calc_loop_triangles(); base = len(V); off = o.matrix_world.translation
            V += [v.co + off for v in me.vertices]; own += [(o, v.index) for v in me.vertices]
            T += [tuple(base + i for i in t.vertices) for t in me.loop_triangles]
            N += [t.normal.copy() for t in me.loop_triangles]
            E += [(base + e.vertices[0], base + e.vertices[1]) for e in me.edges]
        parent = list(range(len(V)))
        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]; x = parent[x]
            return x
        for e0, e1 in E:
            a_, b_ = find(e0), find(e1)
            if a_ != b_:
                parent[a_] = b_
        size = {}
        for vi in range(len(V)):
            r = find(vi); size[r] = size.get(r, 0) + 1
        isl = [find(t[0]) for t in T]
        small = lambda r: size[r] <= 150   # leaves, rootlets, single roots and stems; never the cord
        bvh = BVHTree.FromPolygons(V, T, epsilon=0.0)
        moves, stuck = {}, set()
        for ti, t in enumerate(T):
            a, b, c = (V[i] for i in t)
            n = N[ti]
            cen = (a + b + c) / 3
            for p_ in (cen, cen.lerp(a, .6), cen.lerp(b, .6), cen.lerp(c, .6)):
                for _, _, tj, _ in bvh.find_nearest_range(p_, eps):
                    if tj is None or tj == ti or set(t) & set(T[tj]) or n.dot(N[tj]) < 0.995:
                        continue
                    a2 = V[T[tj][0]]
                    q = p_ - N[tj] * N[tj].dot(p_ - a2)
                    if intersect_point_tri(q, *(V[i] for i in T[tj])) is None:
                        continue
                    away = -1.0 if (q - p_).dot(n) <= 0 else 1.0   # direction that takes tj away from ti
                    for r, d in ((isl[tj], N[tj] * step * away), (isl[ti], N[tj] * step * -away)):
                        if small(r) and r not in moves:
                            if shifted.get(r, 0.0) + step <= max_shift:
                                moves[r] = d
                            else:
                                stuck.add(r)
                            break
        if not moves and not stuck:
            return
        if not moves or it == iters - 1:
            drop = {r for r in stuck | set(moves) if size[r] <= 70}   # only leaf-sized pieces may go; roots and stems stay
            by_obj = {}
            for vi in range(len(V)):
                if find(vi) in drop:
                    o, li = own[vi]; by_obj.setdefault(o, set()).add(li)
            for o, ids in by_obj.items():
                bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
                bmesh.ops.delete(bm, geom=[bm.verts[i] for i in ids], context='VERTS')
                bm.to_mesh(o.data); bm.free(); o.data.update()
            print('[SEP] dropped', len(drop), 'small piece(s) still overlapping')
            return
        for vi in range(len(V)):
            r = find(vi)
            if r in moves:
                o, li = own[vi]; o.data.vertices[li].co += moves[r]
        for r in moves:
            shifted[r] = shifted.get(r, 0.0) + step
        for o in objs:
            o.data.update()


def drop_floating_small(objs, tol=0.0005):
    """12-09: after the nudging, delete any small piece (<= 150 verts) that no longer touches another piece."""
    from mathutils.bvhtree import BVHTree
    V, T, E, own = [], [], [], []
    for o in objs:
        me = o.data; me.calc_loop_triangles(); base = len(V); off = o.matrix_world.translation
        V += [v.co + off for v in me.vertices]; own += [(o, v.index) for v in me.vertices]
        T += [tuple(base + i for i in t.vertices) for t in me.loop_triangles]
        E += [(base + e.vertices[0], base + e.vertices[1]) for e in me.edges]
    parent = list(range(len(V)))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for e0, e1 in E:
        a_, b_ = find(e0), find(e1)
        if a_ != b_:
            parent[a_] = b_
    groups = {}
    for vi in range(len(V)):
        groups.setdefault(find(vi), []).append(vi)
    tri_isl = [find(t[0]) for t in T]
    bvh = BVHTree.FromPolygons(V, T, epsilon=0.0)
    drop = set()
    for r, vs in groups.items():
        if len(vs) > 150:
            continue
        if any(tj is not None and tri_isl[tj] != r for vi in vs for _, _, tj, _ in bvh.find_nearest_range(V[vi], tol)):
            continue
        mine = [t for t, ri in zip(T, tri_isl) if ri == r]   # also touching when its faces cut another piece's (a pod round a stalk end)
        if mine and any(tri_isl[j] != r for _, j in BVHTree.FromPolygons(V, mine, epsilon=0.0).overlap(bvh)):
            continue
        drop.add(r)
    by_obj = {}
    for r in drop:
        for vi in groups[r]:
            o, li = own[vi]; by_obj.setdefault(o, set()).add(li)
    for o, ids in by_obj.items():
        bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.verts[i] for i in ids], context='VERTS')
        bm.to_mesh(o.data); bm.free(); o.data.update()
    if drop:
        print('[SEP] dropped', len(drop), 'small piece(s) left floating')


def ground_bundle_to_z0(main_parts, detail_parts, sock):
    bpy.context.view_layer.update()
    separate_coplanar_islands(main_parts + detail_parts)
    drop_floating_small(main_parts + detail_parts)
    bpy.context.view_layer.update()
    min_z = min((o.matrix_world @ v.co).z for o in main_parts + detail_parts for v in o.data.vertices)
    if abs(min_z) > 1e-5:
        for o in main_parts + detail_parts + [sock]:
            o.location.z -= min_z
        bpy.context.view_layer.update()


if STAGE == 'preview':
    for sp in HERB_SPECS:
        r, mp, dp, sk = sp['builder'](x_offset=sp['preview_x'])
        ground_bundle_to_z0(mp, dp, sk)
    out_b = BLEND_DIR / f'QN02d_Herbs_{ROUND_TAG}.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(out_b))
    print('SAVED HERBS PREVIEW:', out_b)

elif STAGE == 'export':
    # Save combined 3-herb procedural source
    for sp in HERB_SPECS:
        r, mp, dp, sk = sp['builder'](x_offset=sp['preview_x'])
        ground_bundle_to_z0(mp, dp, sk)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / 'QN02d_Herbs_Source.blend'))

    for sp in HERB_SPECS:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.unit_settings.system = 'METRIC'

        asset_id = sp['asset_id']
        root, main_parts, detail_parts, sock = sp['builder'](x_offset=0.0)
        ground_bundle_to_z0(main_parts, detail_parts, sock)

        pre_img = PREVIEW_ROOT / f'{asset_id}_prebake_closeup.png'
        render_quick_view(main_parts + detail_parts, pre_img, az_deg=-22, el_deg=10, dist_mult=0.78, lens=55, res=(1024, 768))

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
        ensure_uv_non_overlapping(bake_objs, angle_deg=60.0, island_margin=0.010)

        tex_dir = TEXTURE_ROOT / asset_id
        tex_paths = bake_pbr_atlas(bake_objs, tex_dir, prefix=asset_id, size=1024, samples=24, ao_samples=48, margin=8)

        # Double-sided material so real 3D curved dried leaves render crisply from both sides!
        mat_baked = make_baked_pbr_material(f'M_{asset_id}', tex_paths, double_sided=True)
        for o in bake_objs:
            o.data.materials.clear()
            o.data.materials.append(mat_baked)

        post_img = PREVIEW_ROOT / f'{asset_id}_postbake_closeup.png'
        render_quick_view(bake_objs, post_img, az_deg=-22, el_deg=10, dist_mult=0.78, lens=55, res=(1024, 768))
        stitch_side_by_side([pre_img, post_img], PREVIEW_ROOT / f'{asset_id}_pre_vs_post_bake.png', target_h=768)

        main_lod1 = make_decimated_lod(main_lod0, f'{asset_id}_LOD1', 0.50, parent=root)
        main_lod2 = make_decimated_lod(main_lod0, f'{asset_id}_LOD2', 0.16, parent=root)
        all_det = list(detail_parts)
        for d0 in detail_parts:
            bn = d0.name.replace('_LOD0', '')
            all_det.append(make_decimated_lod(d0, f'{bn}_LOD1', 0.50, parent=root))
            all_det.append(make_decimated_lod(d0, f'{bn}_LOD2', 0.25, parent=root))

        lod0_img = PREVIEW_ROOT / f'{asset_id}_lod0_nodetail.png'
        lod1_img = PREVIEW_ROOT / f'{asset_id}_lod1_nodetail.png'
        render_quick_view([main_lod0], lod0_img, az_deg=-24, el_deg=12, dist_mult=1.50, lens=45, res=(960, 720))
        render_quick_view([main_lod1], lod1_img, az_deg=-24, el_deg=12, dist_mult=1.50, lens=45, res=(960, 720))
        stitch_side_by_side([lod0_img, lod1_img], PREVIEW_ROOT / f'{asset_id}_LOD0_vs_LOD1.png', target_h=720)

        exp_dir = EXPORT_ROOT / asset_id
        info = export_asset_bundle(
            asset_id=asset_id,
            name_zh=sp['name_zh'],
            root_obj=root,
            lod0_objs=[main_lod0],
            lod1_objs=[main_lod1],
            lod2_objs=[main_lod2],
            detail_objs=all_det,
            col_obj=None,  # Small ceiling-hung herbs omit collision per spec
            tex_paths=tex_paths,
            tex_size=1024,
            min_tier='high',
            origin_desc=f'bottom-center at z=0 for inspection; ceiling-beam hanging tie pivot Socket_HangTie at z={sock.location.z:.4f}m, front facing -Y',
            note=sp['note'],
            reference='art/references/QN02d/props-prompt.txt (art/references/QN02b/pharmacy-02.png top-right)',
            export_dir=exp_dir,
        )
        info['sockets_blender_xyz'] = {'Socket_HangTie': [round(c, 4) for c in sock.location]}
        (exp_dir / 'model_info.json').write_text(json.dumps(info, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print('EXPORTED', asset_id, info['lod_totals'], 'DIMS:', info['dimensions_m'])

    # Combined baked 3-herb lineup .blend for Round 3 render_item.py check
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for sp in HERB_SPECS:
        glb = EXPORT_ROOT / sp['asset_id'] / f'{sp["asset_id"]}.glb'
        before = set(bpy.context.scene.objects)
        bpy.ops.import_scene.gltf(filepath=str(glb))
        for o in bpy.context.scene.objects:
            if o not in before and o.parent is None:
                o.location.x = sp['preview_x']
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / 'QN02d_Herbs_v3_baked.blend'))
    print('SAVED COMBINED BAKED HERBS LINEUP')
