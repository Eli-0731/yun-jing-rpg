# QS01 creek-bank boulders - full build: 12 stones (L3 M4 S5) + 3 piles.
#   A (Johnnnny0823), docs/execution/2026-12-04/A-150h-stone-and-water.md batch 1. Material locked after rounds r1-r8 (see previews/rounds).
#   origin = bottom centre at ground (z=0), front = Blender -Y. Mesh continues below ground (large .40 m) so it sits in uneven soil.
#   Waterline: Socket_Waterline at z = .30 m on every stone (one old water level; core QR12 water weeds sit on it).
#   blender -b --factory-startup -P build_qs01.py -- <kit dir> <out dir> [ID ...] [--force]
import bpy, sys, os, math, json, random, bmesh
import numpy as np
from mathutils import Vector
AV = sys.argv[sys.argv.index('--') + 1:]
KIT, OUT = AV[0], AV[1]; ONLY = [a for a in AV[2:] if not a.startswith('--')]; FORCE = '--force' in AV
sys.path.insert(0, KIT); sys.path.insert(0, 'D:/AI-Workspace/qs01')
import ct_mats as K
import qs_common as _Q                                            # v002: patches K.stone with the scanned stone

WL = .30
COLS = ((.046, .041, .034), (.135, .118, .097))
MOSS_COL = ((.022, .028, .009), (.075, .08, .03))
VER = 'v002'

# id, name_zh, L, W, H(visible), bury, seed, round_, cuts, moss, tint, tex
STONES = [
    ('QS01_L1', '溪岸大石 大一（寬平頂）', 2.45, 1.75, 1.25, .40, 11, .28, 11, 1.05, (1, 1, 1), 2048),
    ('QS01_L2', '溪岸大石 大二（高聳斜切）', 1.95, 1.55, 1.55, .40, 71, .22, 10, .95, (1.04, 1.0, .95), 2048),
    ('QS01_L3', '溪岸大石 大三（長低臥石）', 2.60, 1.35, .95, .40, 89, .32, 9, 1.15, (.96, .97, 1.0), 2048),
    ('QS01_M1', '溪岸大石 中一', 1.45, 1.05, .80, .30, 23, .30, 10, 1.0, (1.05, 1.0, .95), 1024),
    ('QS01_M2', '溪岸大石 中二（扁）', 1.55, 1.20, .58, .28, 37, .25, 9, 1.1, (.95, .97, 1.0), 1024),
    ('QS01_M3', '溪岸大石 中三（尖頂）', 1.10, .95, .95, .30, 103, .20, 10, .9, (1, .98, .95), 1024),
    ('QS01_M4', '溪岸大石 中四（圓）', 1.25, 1.10, .70, .28, 131, .45, 8, 1.05, (1.02, 1, .97), 1024),
    ('QS01_S1', '溪岸小石 一', .85, .60, .45, .16, 41, .35, 9, 1.0, (1, 1, 1), 1024),
    ('QS01_S2', '溪岸小石 二（扁）', .70, .55, .28, .12, 53, .40, 8, 1.1, (1.05, 1, .95), 1024),
    ('QS01_S3', '溪岸小石 三（圓）', .55, .48, .34, .12, 67, .55, 7, .95, (.95, .95, .97), 1024),
    ('QS01_S4', '溪岸小石 四（三角）', .75, .50, .40, .14, 149, .25, 10, 1.0, (1.02, .98, .94), 1024),
    ('QS01_S5', '溪岸小石 五（長）', .90, .42, .30, .12, 163, .38, 8, 1.15, (.97, .98, 1.0), 1024),
]
# pile: one large + two medium + three small, three different arrangements (id, members[(stone, x, y, rotZ deg)])
PILES = [
    ('QS01_Pile1', '石堆一（大石在後，中小石往溪心散開）', [('QS01_L1', 0, 0, 0), ('QS01_M1', 1.75, .55, 40), ('QS01_M2', -1.7, .65, -25), ('QS01_S1', 1.05, 1.35, 70), ('QS01_S2', -.75, 1.45, 15), ('QS01_S3', 2.55, -.35, 100)]),
    ('QS01_Pile2', '石堆二（兩中石夾著大石，小石在前排一線）', [('QS01_L2', 0, 0, 30), ('QS01_M3', -1.45, -.2, -10), ('QS01_M4', 1.5, -.15, 60), ('QS01_S4', -.6, 1.15, 20), ('QS01_S5', .55, 1.2, -35), ('QS01_S1', 1.6, 1.0, 140)]),
    ('QS01_Pile3', '石堆三（長臥石沿岸，中小石疊在一端）', [('QS01_L3', 0, 0, 8), ('QS01_M2', 1.9, .35, 75), ('QS01_M4', -1.95, -.3, 20), ('QS01_S2', 1.2, 1.05, 10), ('QS01_S3', 2.65, 1.0, 55), ('QS01_S5', -.9, .95, -20)]),
]


def creek_stone(name, tint, moss):
    cols = tuple(tuple(c[i] * tint[i] for i in range(3)) for c in COLS)
    m = K.stone(name, cols, speck=.11, moss=0, streak=.35, grain=95)
    K.mossify(m, moss, reach=.12, lichen=.08, col=MOSS_COL)
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    ob = N.new('ShaderNodeTexCoord').outputs['Object']; oz = K.obj_z(N, L)
    src = B.inputs['Base Color'].links[0].from_socket
    edge = K.mth(N, L, 'ADD', oz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 4, 5, .6, None, ob), .10))
    wet = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, edge, WL + .02, WL + .16))                       # below the old water level: soaked
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', wet, .75), src, (.30, .27, .22), 'MULTIPLY')
    stain = K.mth(N, L, 'MULTIPLY', K.mask(N, L, edge, WL - .02, WL + .06), K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, edge, WL + .08, WL + .16)))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', stain, .45), c, (.16, .11, .06))                         # brown stain line at the band edge
    alg = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', oz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 9, 5, .6, None, ob), .08)), WL - .04, WL + .03)),
                  K.mask(N, L, oz, WL - .17, WL - .09))
    alg = K.mth(N, L, 'MULTIPLY', alg, K.mask(N, L, K.nz(N, L, 3.5, 4, .6, None, ob), .42, .62))      # broken into patches, not a belt
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', alg, .6), c, K.ramp(N, L, K.nz(N, L, 40, 5, .6, None, ob), [(.3, (.016, .022, .008)), (.7, (.040, .052, .018))]))   # algae under the line
    L.new(c, B.inputs['Base Color'])
    L.new(K.mth(N, L, 'SUBTRACT', .88, K.mth(N, L, 'MULTIPLY', wet, .40)), B.inputs['Roughness'])
    return m


def make_stone(sid, l, w, h, bury, seed, rd, cuts, moss, tint):
    m = creek_stone(sid + '_Proc', tint, moss)
    full = h + bury
    o = K.rock(sid, (l, w, full), m, seed=seed, round_=rd, cuts=cuts, crack=.8, sub=6)
    me = o.data
    zs = [v.co.z for v in me.vertices]; z0, z1 = min(zs), max(zs); sz = full / (z1 - z0)
    for v in me.vertices:
        v.co.z = (v.co.z - z0) * sz - bury
        if v.co.z < 0:                                   # below ground flares out slightly so the soil line never shows an undercut
            k = 1 - .15 * v.co.z / bury
            v.co.x *= k; v.co.y *= k
    me.update()
    return o


def sel(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o


def decimate(o, ratio):
    md = o.modifiers.new('dec', 'DECIMATE'); md.ratio = ratio; sel(o); bpy.ops.object.modifier_apply(modifier='dec')


def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def build(spec):
    sid, zh, l, w, h, bury, seed, rd, cuts, moss, tint, tex = spec
    d = os.path.join(OUT, sid); td = os.path.join(d, 'Textures'); os.makedirs(td, exist_ok=True)
    if os.path.exists(os.path.join(d, f'{sid}_{VER}.fbx')) and not FORCE:
        print('SKIP', sid); return
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.world = bpy.data.worlds.new('W')
    o = make_stone(sid, l, w, h, bury, seed, rd, cuts, moss, tint)
    # game mesh: decimate the 80k-tri sculpt to a budget, then bake the procedural material onto it
    target = 7000 if tex == 2048 else (3500 if h > .5 else 1800)
    decimate(o, min(1, target / tris(o)))
    o.name = f'{sid}_LOD0'
    sel(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=.006); bpy.ops.object.mode_set(mode='OBJECT')
    off = Vector((seed * 3.7 % 40, seed * 2.3 % 40, 0))         # shift noise per stone (x/y only: wet band reads object z)
    for v in o.data.vertices: v.co += off
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU'
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'CUDA'; p.get_devices()
    for x in p.devices: x.use = True
    base = os.path.join(td, sid)
    K.bake_set(o, base, tex, samples=16, margin=8)
    for v in o.data.vertices: v.co -= off
    # pack ORM (R AO, G rough, B metal=0) and MaskURP (R metal, G AO, A smoothness)
    def px(path):
        im = bpy.data.images.load(path); im.colorspace_settings.name = 'Non-Color'
        a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(-1, 4)[:, 0]
    def save(path, chans):
        im = bpy.data.images.new('pk', tex, tex, alpha=True); im.colorspace_settings.name = 'Non-Color'
        im.pixels.foreach_set(np.stack(chans, 1).astype(np.float32).ravel()); im.filepath_raw = path; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
    ao = px(base + '_AO.png'); rg = px(base + '_Roughness.png'); z0 = np.zeros_like(ao); one = np.ones_like(ao)
    save(base + '_ORM.png', (ao, rg, z0, one))
    save(base + '_MaskURP.png', (z0, ao, z0, 1 - rg))
    os.remove(base + '_AO.png'); os.remove(base + '_Roughness.png')
    # baked material
    m = bpy.data.materials.new(sid + '_Mat'); N, L, B = K.nodes(m)
    for suf, inp, cs in (('Albedo', 'Base Color', 'sRGB'), ('Normal', 'Normal', 'Non-Color'), ('ORM', None, 'Non-Color')):
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{base}_{suf}.png'); t.image.colorspace_settings.name = cs
        if suf == 'Normal':
            nm = N.new('ShaderNodeNormalMap'); L.new(t.outputs[0], nm.inputs['Color']); L.new(nm.outputs[0], B.inputs['Normal'])
        elif suf == 'ORM':
            sp = N.new('ShaderNodeSeparateColor'); L.new(t.outputs[0], sp.inputs[0]); L.new(sp.outputs[1], B.inputs['Roughness'])
        else:
            L.new(t.outputs[0], B.inputs[inp])
    o.data.materials.clear(); o.data.materials.append(m)
    lods = {'LOD0': o}
    for k, r in ((1, .5), (2, .15)):
        c = o.copy(); c.data = o.data.copy(); c.name = f'{sid}_LOD{k}'; sc.collection.objects.link(c); decimate(c, r); lods[f'LOD{k}'] = c
    col = o.copy(); col.data = o.data.copy(); col.name = f'{sid}_Collision'; sc.collection.objects.link(col)
    sel(col); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.convex_hull(); bpy.ops.object.mode_set(mode='OBJECT')
    decimate(col, min(1, 180 / max(tris(col), 1))); col.data.materials.clear()
    so = bpy.data.objects.new('Socket_Waterline', None); so.location = (0, 0, WL); sc.collection.objects.link(so)
    for x in list(lods.values()) + [col, so]:
        pass
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.fbx(filepath=os.path.join(d, f'{sid}_{VER}.fbx'), use_selection=True, apply_scale_options='FBX_SCALE_UNITS',
                             axis_forward='-Z', axis_up='Y', path_mode='RELATIVE', mesh_smooth_type='FACE', add_leaf_bones=False)
    bpy.ops.export_scene.gltf(filepath=os.path.join(d, f'{sid}_{VER}.glb'), use_selection=True, export_apply=True)
    dims = [round(v, 3) for v in o.dimensions]
    zmin = min(v.co.z for v in o.data.vertices); zmax = max(v.co.z for v in o.data.vertices)
    info = {'asset': sid, 'version': VER, 'name_zh': zh, 'package': 'docs/execution/2026-12-04/A-150h-stone-and-water.md', 'author': 'A (Johnnnny0823)',
            'slot': 'A1_QingxiVillage_CreekStone', 'origin': 'bottom centre at ground z=0; front -Y (Blender) / -Z (FBX)',
            'size_m': {'x': dims[0], 'y': dims[1], 'above_ground': round(zmax, 3), 'below_ground': round(-zmin, 3)},
            'waterline_z_m': WL, 'sockets': ['Socket_Waterline'],
            'budget_per_lod': {k: {'triangles': tris(v), 'materials': 1} for k, v in lods.items()},
            'collision': {'object': f'{sid}_Collision', 'type': 'convex MeshCollider', 'triangles': tris(col)},
            'texture_resolution_px': {f'{sid}_{s}.png': [tex, tex] for s in ('Albedo', 'Normal', 'ORM', 'MaskURP')},
            'textures': 'Albedo sRGB; Normal OpenGL (Unity: mark as Normal map); ORM = R AO, G roughness, B metallic; MaskURP = R metallic, G AO, A smoothness'}
    json.dump(info, open(os.path.join(d, 'model_info.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, '_blend', f'{sid}_{VER}.blend'), compress=True)
    print('BUILT', sid, info['budget_per_lod'], flush=True)


def build_pile(pid, zh, members):
    d = os.path.join(OUT, pid); os.makedirs(d, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    lods = {}
    for i, (sid, x, y, r) in enumerate(members):
        bpy.ops.import_scene.fbx(filepath=os.path.join(OUT, sid, f'{sid}_{VER}.fbx'))
        for o in list(bpy.context.selected_objects):
            if o.type == 'EMPTY' and 'Waterline' in o.name and i: bpy.data.objects.remove(o); continue
            if o.parent is None:
                o.location.x += x; o.location.y += y; o.rotation_euler.z += math.radians(r)
            o.name = f'{pid}_{i}_{o.name.split(".")[0]}'
    for o in sc.objects:                            # relative texture paths point at ../<stone>/Textures
        pass
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.fbx(filepath=os.path.join(d, f'{pid}_{VER}.fbx'), use_selection=True, apply_scale_options='FBX_SCALE_UNITS',
                             axis_forward='-Z', axis_up='Y', path_mode='RELATIVE', mesh_smooth_type='FACE', add_leaf_bones=False)
    info = {'asset': pid, 'version': VER, 'name_zh': zh, 'type': 'layout of QS01 stones (one large, two medium, three small)',
            'members': [{'stone': s, 'x': x, 'y': y, 'rotZ_deg': r} for s, x, y, r in members],
            'note': 'Same meshes and textures as the single stones; in Unity prefer building the pile prefab from the single-stone prefabs with these offsets.'}
    json.dump(info, open(os.path.join(d, 'model_info.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print('BUILT', pid, flush=True)


os.makedirs(os.path.join(OUT, '_blend'), exist_ok=True)
for s in STONES:
    if not ONLY or s[0] in ONLY:
        build(s)
for pid, zh, mem in PILES:
    if not ONLY or pid in ONLY:
        build_pile(pid, zh, mem)
print('QS01 BUILD DONE')
