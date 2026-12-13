# QR09 repaired channel (A, Johnnnny0823) - docs/execution/2026-12-07/A-150h-creek-repair-states.md batch 3 (core does the weir piece).
#   The QS04 channel after repair: same section / ends / sockets as QS04 (plugs straight into it), but a patch of wall stones was
#   replaced with new pale dressed stones set in white lime mortar. Old stones keep their moss; new stones have none.
#   Pieces: Repaired_A (one patch on the left wall), Repaired_B (patches on both walls, one capstone replaced, mortar smears on the bed).
#   Three materials (old stone / new stone / mortar) baked separately and joined.
#   blender -b --factory-startup -P build_qr09.py -- <kit> <common> <out> [ID ...] [--force] [--cfg=json]
import bpy, bmesh, sys, os, math, json, random
from mathutils import Vector, noise
AV = sys.argv[sys.argv.index('--') + 1:]
KIT, COM, OUT = AV[:3]; ONLY = [a for a in AV[3:] if not a.startswith('--')]; FORCE = '--force' in AV
CFG = json.loads(next((a[6:] for a in AV if a.startswith('--cfg=')), '{}'))
sys.path.insert(0, KIT); sys.path.insert(0, COM)
import ct_mats as K, qs_common as Q
import look_v2 as V
src = open(os.path.join(COM, 'build_qs04.py'), encoding='utf-8').read()
exec(src[src.index('IW, WT, BED'):src.index('PIECES = {')])                 # wall(), bed(), constants from QS04
src = open(os.path.join(COM, 'build_qr0708.py'), encoding='utf-8').read()
NEW_STONE = CFG.get('newst', ((.13, .125, .11), (.36, .345, .31)))
exec(src[src.index('def new_stone_mat('):src.index('def bake_group(')])      # new_stone_mat() from QR08
PKG = 'docs/execution/2026-12-07/A-150h-creek-repair-states.md'


def mortar_mat(name):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    c = K.ramp(N, L, K.nz(N, L, 30, 5, .6, None, ob), [(.3, (.40, .39, .35)), (.7, (.58, .56, .51))])
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 6, 4, .6, None, ob), .5, .65), .4), c, (.2, .18, .15))   # splashes of dirt
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95
    L.new(K.bump(N, L, K.nz(N, L, 60, 4, .6, None, ob), .5, .002), B.inputs['Normal']); return m


def split_loose(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='LOOSE'); bpy.ops.object.mode_set(mode='OBJECT')
    return list(bpy.context.selected_objects)


def centre(o):
    mw = o.matrix_world; vs = [mw @ v.co for v in o.data.vertices]; return sum(vs, Vector()) / len(vs)


def build(pid, P):
    d = os.path.join(OUT, pid)
    if os.path.exists(os.path.join(d, f'{pid}_{Q.VER}.fbx')) and not FORCE: print('SKIP', pid); return
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.world = bpy.data.worlds.new('W')
    rr = random.Random(P['seed']); L = 4.0; x0, x1 = -L / 2, L / 2
    mat = Q.work_stone(pid + '_Proc', moss=CFG.get('moss', 1.0), wl=WL, reach=CFG.get('reach', .22))
    nm, mm = new_stone_mat(pid + '_NewProc'), mortar_mat(pid + '_MortarProc')
    old, new, mortar = [], [], []
    for side in (1, -1):
        parts = wall(pid + ('_WallL' if side > 0 else '_WallR'), x0, x1, side, mat, rr)
        patch = P['patches'].get(side)
        if not patch:
            old += parts; continue
        px0, px1, pz0, pz1 = patch
        rub = next(p for p in parts if p.name.endswith('_Rubble')); rest = [p for p in parts if p is not rub]
        for s in split_loose(rub):
            c = centre(s); edge = min(c.x - px0, px1 - c.x, c.z - pz0, pz1 - c.z)
            if edge > 0 and (edge > .12 or rr.random() < .6):                             # ragged outline
                for v in s.data.vertices: v.co.y -= side * .006                         # new stones sit a touch proud
                s.data.update(); new.append(s)
            else: old.append(s)
        for p in rest:                                                                 # capstones inside the patch: replaced too (B)
            c = centre(p)
            if P.get('cap') and p.name.find('_Cap') >= 0 and px0 < c.x < px1: new.append(p)
            else: old.append(p)
        yin = side * IW / 2
        mz1 = min(pz1, WALL_TOP - .015); mz0 = max(pz0 - .04, BED)
        bpy.ops.mesh.primitive_cube_add(size=1, location=((px0 + px1) / 2, yin + side * .035, (mz0 + mz1) / 2)); mo = bpy.context.object
        mo.scale = (px1 - px0 + .1, .02, mz1 - mz0); Q.apply_all(mo); bpy.ops.object.transform_apply(location=True); mortar.append(mo)
    old += bed(pid + '_Bed', x0, x1, mat, rr)
    for i in range(P.get('smears', 0)):                                                # lime droppings on the bed under the patch
        s = rr.uniform(.04, .09); c = K.rock(f'{pid}_Smear{i}', (s * 1.6, s, s * .18), mm, seed=rr.randint(1, 999), round_=.9, cuts=3, crack=0, sub=2)
        side = rr.choice([k for k in P['patches']]); px0, px1 = P['patches'][side][:2]
        c.location = (rr.uniform(px0, px1), side * rr.uniform(.25, .45), BED + .01); c.rotation_euler.z = rr.uniform(0, 6.28)
        Q.apply_all(c); bpy.ops.object.transform_apply(location=True); mortar.append(c)
    for o in old: o.data.materials.clear(); o.data.materials.append(mat)
    for o in new: o.data.materials.clear(); o.data.materials.append(nm); K.set_tv(o, [rr.random()] * len(o.data.vertices))
    for o in mortar: o.data.materials.clear(); o.data.materials.append(mm)
    baked = []
    for objs, nmx, tgt, tex in ((old, 'Old', 14000, 2048), (new, 'New', 3000, 1024), (mortar, 'Mortar', 400, 256)):
        o = Q.join(objs, f'{pid}_{nmx}'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        Q.decimate(o, min(1, tgt / Q.tris(o))); Q.uv_unwrap(o, margin=.004, angle=50)
        Q.bake(o, os.path.join(d, 'Textures', f'{pid}_{nmx}'), tex, off=(P['seed'] % 37, len(nmx) * 5, 0)); baked.append(o)
    o = Q.join(baked, pid); Ls = Q.lods(o, pid)
    cols = []
    for nmc, cx, cy, sx, sy, z0, z1 in (('WallL', 0, IW / 2 + WT / 2, L, WT, BED, TOP), ('WallR', 0, -(IW / 2 + WT / 2), L, WT, BED, TOP), ('Bed', 0, 0, L, IW, BED - .12, BED)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, cy, (z0 + z1) / 2)); b = bpy.context.object; b.scale = (sx, sy, z1 - z0); Q.apply_all(b)
        bpy.ops.object.transform_apply(location=True); b.name = f'{pid}_Collision_{nmc}'; cols.append(b)
    socks = [Q.socket('Socket_WaterSurface', (0, 0, WL)), Q.socket('Socket_FlowIn', (x0, 0, BED)), Q.socket('Socket_FlowOut', (x1, 0, BED))]
    info = {'name_zh': P['zh'], 'package': PKG, 'slot': 'A1_QingxiCreek_RepairedChannel', 'state': 'repaired',
            'interface': {'same_as': 'QS04_Straight', 'inner_width_m': IW, 'wall_thickness_m': WT, 'segment_length_m': L, 'ground_z': 0, 'bed_top_z': BED,
                          'wall_top_z': TOP, 'water_surface_z': WL, 'flow': '+X'},
            'patches': {('left (+Y)' if k > 0 else 'right (-Y)'): v for k, v in P['patches'].items()},
            'materials': ['Old (QS04 stone)', 'New (fresh dressed stone)', 'Mortar (lime)'],
            'texture_resolution_px': {f'{pid}_Old_*.png': [2048, 2048], f'{pid}_New_*.png': [1024, 1024], f'{pid}_Mortar_*.png': [256, 256]}}
    Q.export(d, pid, info, Ls, cols, sockets=socks, blend_dir=os.path.join(OUT, '_blend'))


PIECES = {
    'QR09_Repaired_A': dict(zh='修好的水渠 A（左牆中間補了一片新石、白灰縫）', seed=9011, patches={1: (-.6, .7, BED + .05, WALL_TOP - .02)}),
    'QR09_Repaired_B': dict(zh='修好的水渠 B（兩邊牆都補過、換了一塊蓋石、渠底掉了灰漿）', seed=9029, cap=True, smears=9,
                            patches={1: (-1.6, -.5, BED + .2, TOP), -1: (.3, 1.5, BED + .02, WALL_TOP - .1)}),
}
for pid, P in PIECES.items():
    if not ONLY or pid in ONLY: build(pid, P)
print('QR09 BUILD DONE')
