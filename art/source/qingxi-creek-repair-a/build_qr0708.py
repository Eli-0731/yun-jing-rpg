# QR07 pile-driving frame + hand rammers, QR08 freshly quarried stone piles (A, Johnnnny0823)
#   docs/execution/2026-12-07/A-150h-creek-repair-states.md batch 2 (worksite).
#   QR07_Frame: tripod of three old poles (apex 3.5 m), thick hemp lashing, pulley, stone rammer hanging on the rope, haul rope tied off on a leg.
#   QR07_Rammer_A/B: hand rammer = round stone with two holes, wooden handles through them, handles polished where gripped.
#   QR08_Pile_A-D: new pale granite blocks with parallel chisel marks, no moss; log rollers underneath, iron crowbar (A, D).
#   Each material group (wood, rope, stone, iron) is baked on its own and joined: one mesh, several materials.
#   blender -b --factory-startup -P build_qr0708.py -- <kit> <common> <out> [ID ...] [--force] [--cfg=json]
import bpy, bmesh, sys, os, math, json, random
from mathutils import Vector, noise
AV = sys.argv[sys.argv.index('--') + 1:]
KIT, COM, OUT = AV[:3]; ONLY = [a for a in AV[3:] if not a.startswith('--')]; FORCE = '--force' in AV
CFG = json.loads(next((a[6:] for a in AV if a.startswith('--cfg=')), '{}'))
sys.path.insert(0, KIT); sys.path.insert(0, COM)
import ct_mats as K, qs_common as Q
import look_v2 as V
src = open(os.path.join(COM, 'build_qr02.py'), encoding='utf-8').read()
exec(src[src.index('def frame(t):'):src.index('def piece(pid, P):')])          # frame(), tube(), path()
PKG = 'docs/execution/2026-12-07/A-150h-creek-repair-states.md'
NEW_STONE = CFG.get('newst', ((.105, .09, .072), (.26, .225, .18)))   # core v002 (12/17): darker - read chalk-white in daylight;        # v002c review: QS01's warm granite, freshly split (lighter, no moss)
WARM = CFG.get('warm', ((.075, .048, .026), (.2, .135, .075), (.33, .24, .15)))   # warm brown wood (review: not grey / black)
OLD = CFG.get('old', ((.045, .03, .018), (.12, .082, .048), (.21, .15, .095)))    # v002c review: darker, weathered wood for the tripod and rammer handles


def mesh_of(bm, name, mat):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat); return o


def rope_mat(name):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    w = N.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'DIAGONAL'; w.inputs['Scale'].default_value = 60; w.inputs['Distortion'].default_value = 2
    L.new(ob, w.inputs['Vector'])
    c = K.ramp(N, L, w.outputs['Fac'], [(.2, (.10, .075, .04)), (.8, (.30, .23, .13))])
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 4, 4, .6, None, ob), .45, .6), .5), c, (.08, .065, .045))      # dirt
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .92
    L.new(K.bump(N, L, w.outputs['Fac'], .8, .004), B.inputs['Normal']); return m


def iron_mat(name):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    rust = K.mask(N, L, K.nz(N, L, 9, 6, .65, None, ob), .5, .62)
    L.new(K.mix(N, L, rust, (.035, .035, .037), (.16, .07, .03)), B.inputs['Base Color'])
    L.new(K.mth(N, L, 'ADD', .45, K.mth(N, L, 'MULTIPLY', rust, .45)), B.inputs['Roughness'])
    B.inputs['Metallic'].default_value = .85; L.new(K.bump(N, L, K.nz(N, L, 40, 4, .6, None, ob), .5, .003), B.inputs['Normal']); return m


def new_stone_mat(name):
    """fresh quarried granite: pale, no moss; parallel chisel grooves in object space"""
    m = V.stone(name, NEW_STONE, moss=0, lichen=0, joint=0, flat=.8, grain=160, speck=.1, val=.95, sat=.06)
    N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    ob = N.new('ShaderNodeTexCoord').outputs['Object']
    mp = N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(45)); L.new(ob, mp.inputs['Vector'])
    w = N.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'X'; w.wave_profile = 'SAW'; w.inputs['Scale'].default_value = CFG.get('chisel', 30)
    w.inputs['Distortion'].default_value = .6; w.inputs['Detail'].default_value = 1.0; L.new(mp.outputs['Vector'], w.inputs['Vector'])
    grooves = K.mth(N, L, 'MULTIPLY', K.mask(N, L, w.outputs['Fac'], .78, .92), K.mask(N, L, K.nz(N, L, 3, 3, .6, None, ob), .3, .42))   # v002b: parallel chisel lines (review)
    old_n = B.inputs['Normal'].links[0].from_node
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .9; bp.inputs['Distance'].default_value = .008
    L.new(grooves, bp.inputs['Height']); L.new(old_n.outputs['Normal'], bp.inputs['Normal']); L.new(bp.outputs['Normal'], B.inputs['Normal'])
    srcc = B.inputs['Base Color'].links[0].from_socket
    L.new(K.mix(N, L, K.mth(N, L, 'MULTIPLY', grooves, .45), srcc, (.5, .48, .45), 'MULTIPLY'), B.inputs['Base Color'])
    return m


def bake_group(objs, pid, nm, tex, tgt, d, seed):
    o = Q.join(objs, f'{pid}_{nm}') if len(objs) > 1 else objs[0]
    Q.decimate(o, min(1, tgt / max(Q.tris(o), 1))); Q.uv_unwrap(o, angle=60)
    Q.bake(o, os.path.join(d, 'Textures', f'{pid}_{nm}'), tex, off=(seed % 23, len(nm) * 3, 0)); return o


def coil(bm, centre, axis, r, z0, z1, turns, rr, rr_=.013):
    axis = axis.normalized(); n, b = frame(axis); pts = []
    steps = int(turns * 14)
    for i in range(steps + 1):
        t = i / steps; a = t * turns * 6.283
        pts.append(centre + axis * (z0 + (z1 - z0) * t) + (n * math.cos(a) + b * math.sin(a)) * (r + rr.uniform(-.004, .004)))
    tube(bm, pts, [rr_] * len(pts), rr, seg=6, broken=(False, False), wob=.05)


def rammer_stone(name, mat, rr, r=.2, h=.36):
    """dressed stone drum: cylinder with bevelled rims, chipped edges and a slightly uneven face"""
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=28, location=(0, 0, h / 2)); o = bpy.context.object; o.name = name
    md = o.modifiers.new('b', 'BEVEL'); md.width = r * .18; md.segments = 3
    sb = o.modifiers.new('s', 'SUBSURF'); sb.levels = 2; sb.subdivision_type = 'SIMPLE'
    bpy.context.view_layer.objects.active = o
    for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
    sd = rr.uniform(0, 50)
    for v in o.data.vertices:
        n = noise.noise(v.co * 6 + Vector((sd, 0, 0))); n2 = noise.noise(v.co * 18 + Vector((0, sd, 0)))
        rim = max(0, 1 - min(abs(v.co.z), abs(v.co.z - h)) / (h * .2))
        v.co += v.normal * (n * .012 + n2 * .004 - max(0, n2) * .03 * rim * CFG.get('chip7', 1))
    o.data.update(); o.data.materials.append(mat); return o


def frame_piece(pid, P, d):
    rr = random.Random(P['seed'])
    wm = K.old_wood(pid + '_WoodProc', axis='Z', cols=OLD, crack=1.3); rm = rope_mat(pid + '_RopeProc'); sm = Q.qs01_granite(pid + '_StoneProc', moss=.4, reach=.08)
    im = iron_mat(pid + '_IronProc')
    apex = Vector((0, 0, 3.5)); feet = [Vector((1.3 * math.cos(a), 1.3 * math.sin(a), -.05)) for a in (math.radians(-90 + 60), math.radians(-90 - 60), math.radians(90))]
    bm = bmesh.new()
    for f in feet:
        top = apex + (apex - f).normalized() * .28                     # legs cross and stick out past the lashing
        pts = [f + (top - f) * k / 16 for k in range(17)]
        tube(bm, pts, [.13 - .025 * k / 16 for k in range(17)], rr, seg=14, broken=(False, False), wob=.06, fib=.03)   # thick poles (review)
    legs = mesh_of(bm, pid + '_Legs', wm)
    bm = bmesh.new()
    coil(bm, apex, Vector((0, 0, 1)), .21, -.24, .06, 9, rr, .03)           # thick lashing round the crossing, several turns
    for f in feet: coil(bm, apex, (apex - f), .155, -.1, .1, 3, rr, .027)      # frapping turns over each leg (X-wrap look)
    for f in feet:                                                         # rope wraps at the feet (stakes)
        dvec = (apex - f).normalized(); coil(bm, f, dvec, .15, .15, .34, 5, rr, .025)
    pul = apex + Vector((0, 0, -.42))
    hook = Vector((0, 0, 1.25))
    tube(bm, [pul + Vector((.11, 0, 0)) + (hook + Vector((.03, 0, .42)) - pul - Vector((.11, 0, 0))) * k / 10 for k in range(11)], [.017] * 11, rr, seg=6, broken=(False, False), wob=.02)
    f0 = feet[0] + (apex - feet[0]) * .3                                   # haul line from the pulley down to a leg, tied off
    tube(bm, [pul + Vector((-.11, 0, 0)) + (f0 - pul - Vector((-.11, 0, 0))) * k / 14 + Vector((0, 0, -.12 * math.sin(math.pi * k / 14))) for k in range(15)], [.017] * 15, rr, seg=6, broken=(False, False), wob=.02)
    coil(bm, f0, (apex - feet[0]), .15, -.06, .06, 3, rr, .022)
    # rope cradle round the hanging rammer
    hs, hh = .22, .42; zb = hook.z - .42 - hh                               # square rammer: half size, height, bottom z (review: square stone, rope tied in a cross)
    for ax in (0, 1):                                                      # two bands round under the bottom, crossing
        e = .012; pts = []
        for (u, z_) in ((-hs - e, zb + hh + e), (-hs - e, zb - e), (hs + e, zb - e), (hs + e, zb + hh + e)):
            pts.append(Vector((u, 0, z_)) if ax == 0 else Vector((0, u, z_)))
        seg_pts = []
        for i in range(3):
            for k in range(8): seg_pts.append(pts[i] + (pts[i + 1] - pts[i]) * k / 8)
        seg_pts.append(pts[3]); tube(bm, seg_pts, [.019] * len(seg_pts), rr, seg=6, broken=(False, False), wob=.02)
    ring = [Vector(((hs + .013) * (1 if k in (0, 3, 4) else -1), (hs + .013) * (1 if k in (0, 1, 4) else -1), zb + hh * .55)) for k in range(5)]
    tube(bm, [ring[i // 6] + (ring[i // 6 + 1] - ring[i // 6]) * (i % 6) / 6 for i in range(24)] + [ring[4]], [.018] * 25, rr, seg=6, broken=(False, False), wob=.02)
    knot = Vector((0, 0, hook.z - .1))
    for cx, cy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):                    # four slings from the top corners to the knot under the hook
        c0 = Vector((cx * hs, cy * hs, zb + hh + .01)); tube(bm, [c0 + (knot - c0) * k / 8 for k in range(9)], [.018] * 9, rr, seg=6, broken=(False, False), wob=.02)
    coil(bm, knot, Vector((0, 0, 1)), .035, -.04, .06, 4, rr, .022)
    rope = mesh_of(bm, pid + '_Rope', rm)
    st = K.cut_stone(pid + '_Rammer', (2 * hs, 2 * hs, hh), sm, seed=rr.randint(1, 99), chip=.8, res=.025); st.location = (0, 0, zb + hh / 2); Q.apply_all(st); bpy.ops.object.transform_apply(location=True)
    tv = [rr.random()] * len(st.data.vertices); K.set_tv(st, tv)
    bpy.ops.mesh.primitive_cylinder_add(radius=.17, depth=.09, vertices=32, location=pul, rotation=(math.pi / 2, 0, 0)); wheel = bpy.context.object   # wooden pulley
    bpy.ops.mesh.primitive_cube_add(size=1, location=pul + Vector((0, 0, .12))); strap = bpy.context.object; strap.scale = (.05, .1, .34)
    for o in (wheel, strap): Q.apply_all(o); bpy.ops.object.transform_apply(location=True)
    wheel.data.materials.append(wm); strap.data.materials.append(im)
    st.data.materials.clear(); st.data.materials.append(sm)
    col = Q.collision(None, pid, hulls=[[legs]], faces=100)
    parts = [bake_group([legs, wheel], pid, 'Wood', 2048, 7000, d, P['seed']), bake_group([rope], pid, 'Rope', 1024, 7000, d, P['seed']),
             bake_group([st], pid, 'Stone', 1024, 1500, d, P['seed']), bake_group([strap], pid, 'Iron', 256, 200, d, P['seed'])]
    return parts, col, {'height_m': 3.5, 'footprint_m': 2.6, 'hanging_rammer_bottom_z': round(zb, 2)}, ('Wood', 2048), ['Wood', 'Rope', 'Stone', 'Iron']


def hand_rammer(pid, P, d):
    rr = random.Random(P['seed'])
    sm = Q.qs01_granite(pid + '_StoneProc', moss=0)
    hm = K.old_wood(pid + '_HandleProc', axis='X', cols=CFG.get('hcols', OLD), crack=1.5)                        # v002c review: old, dark, cracked
    Bh = next(n for n in hm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); N, L = hm.node_tree.nodes, hm.node_tree.links
    ob = N.new('ShaderNodeTexCoord').outputs['Object']; sep = N.new('ShaderNodeSeparateXYZ'); L.new(ob, sep.inputs[0])
    grip = K.mask(N, L, K.mth(N, L, 'ABSOLUTE', sep.outputs['X']), .2, .3)                                                 # polished where held (|x| > .25)
    L.new(K.mth(N, L, 'SUBTRACT', .9, K.mth(N, L, 'MULTIPLY', grip, .6)), Bh.inputs['Roughness'])
    srcc = Bh.inputs['Base Color'].links[0].from_socket
    L.new(K.mix(N, L, K.mth(N, L, 'MULTIPLY', grip, .5), srcc, (.15, .095, .05)), Bh.inputs['Base Color'])   # v002c: hand-worn smooth, glossy honey-brown grips
    st = rammer_stone(pid + '_Stone', sm, rr, P.get('r', .2), .38); K.set_tv(st, [.5] * len(st.data.vertices)); st.data.materials.clear(); st.data.materials.append(sm)
    hs = []; bm = bmesh.new(); hz = .38 * .55
    for k in range(2):
        a = (math.pi / 2 * k) if P.get('cross') else 0; y = 0 if P.get('cross') else (-.06 if k == 0 else .06)
        z = hz + (.07 * k if P.get('cross') else 0); dv = Vector((math.cos(a), math.sin(a), 0)); c = Vector((-math.sin(a) * y, math.cos(a) * y, z))
        tube(bm, [c + dv * (-.42 + .84 * i / 12) for i in range(13)], [.03] * 13, rr, seg=10, broken=(False, False), wob=.05, fib=.03)
    hs.append(mesh_of(bm, pid + '_Handles', hm))
    col = Q.collision([st], pid, faces=80)
    parts = [bake_group([st], pid, 'Stone', 1024, 1800, d, P['seed']), bake_group(hs, pid, 'Handles', 512, 900, d, P['seed'])]
    return parts, col, {'stone_diameter_m': 2 * P.get('r', .2), 'stone_height_m': .38, 'handle_length_m': .84}, ('Stone', 1024), ['Stone', 'Handles']


def stone_pile(pid, P, d):
    rr = random.Random(P['seed']); sm = new_stone_mat(pid + '_StoneProc'); wm = K.old_wood(pid + '_WoodProc', axis='X', cols=WARM, crack=1.0)
    blocks = []; logs = []
    for i, (sx, sy, sz, x, y, z, rz) in enumerate(P['blocks']):
        b = K.cut_stone(f'{pid}_B{i}', (sx, sy, sz), sm, seed=rr.randint(1, 999), chip=rr.uniform(.3, .6), res=.03)   # hard arrises (review)
        b.location = (x, y, z + sz / 2); b.rotation_euler = (rr.uniform(-.06, .06), rr.uniform(-.06, .06), rz)
        Q.apply_all(b); bpy.ops.object.transform_apply(location=True); K.set_tv(b, [rr.random()] * len(b.data.vertices)); blocks.append(b)
    for i in range(int(P['blocks'][0][0] * 10)):                      # chips and spalls around the foot
        s = rr.uniform(.05, .14); c = K.rock(f'{pid}_C{i}', (s * 1.4, s, s * .6), sm, seed=rr.randint(1, 999), round_=.1, cuts=7, crack=0, sub=2)
        a = rr.uniform(0, 6.28); rad = rr.uniform(.5, 1.2) * P['blocks'][0][0]
        c.location = (rad * math.cos(a), rad * math.sin(a), s * .2); c.rotation_euler = (rr.uniform(0, 1), rr.uniform(0, 1), a)
        Q.apply_all(c); bpy.ops.object.transform_apply(location=True); K.set_tv(c, [rr.random()] * len(c.data.vertices)); blocks.append(c)
    bm = bmesh.new()
    for (x, y, ln) in P.get('logs', []):
        tube(bm, [Vector((x, y - ln / 2 + ln * k / 10, .08)) for k in range(11)], [.08] * 11, rr, seg=12, broken=(False, False), wob=.06)
    if bm.verts: lg = mesh_of(bm, pid + '_Logs', wm); logs.append(lg)
    parts_bake = [bake_group(blocks, pid, 'Stone', 2048 if P['blocks'][0][0] > .8 else 1024, 7000, d, P['seed'])]
    if logs: parts_bake.append(bake_group(logs, pid, 'Wood', 512, 1500, d, P['seed']))
    if P.get('bar'):
        bm = bmesh.new(); p0 = Vector(P['bar'][0]); p1 = Vector(P['bar'][1])
        p1 = p0 + (p1 - p0) * 1.25                                   # v002b review: wooden lever pole, not an iron bar
        tube(bm, [p0 + (p1 - p0) * k / 14 for k in range(15)], [.034 - .008 * k / 14 for k in range(15)], rr, seg=10, broken=(False, False), wob=.05)
        bar = mesh_of(bm, pid + '_Pole', K.old_wood(pid + '_PoleProc', axis='Z', cols=WARM, crack=.7)); parts_bake.append(bake_group([bar], pid, 'Pole', 512, 600, d, P['seed']))
    col = Q.collision([parts_bake[0]], pid, faces=150)
    return parts_bake, col, {'blocks': len(P['blocks'])}, ('Stone', 2048 if P['blocks'][0][0] > .8 else 1024), [p.name.split('_')[-1] for p in parts_bake]


PIECES = {
    'QR07_Frame': (frame_piece, dict(zh='打樁架（三根木頭綁成、頂上滑輪、吊著石夯）', seed=7011)),
    'QR07_Rammer_A': (hand_rammer, dict(zh='手提石夯 A（兩根平行把手）', seed=7027)),
    'QR07_Rammer_B': (hand_rammer, dict(zh='手提石夯 B（兩根十字把手、石頭大一點）', seed=7039, cross=True, r=.22)),
    'QR08_Pile_A': (stone_pile, dict(zh='新開的石塊堆 A（大塊墊在圓木上、撬棍靠著）', seed=8011,
                    blocks=[(1.1, .7, .55, 0, 0, .16, .05), (.7, .5, .45, -.65, .45, 0, -.3), (.6, .45, .4, .6, .5, 0, .4), (.55, .5, .35, .1, .1, .71, .2), (.5, .4, .3, -.6, -.4, 0, .6)],
                    logs=[(-.3, 0, 1.0), (.35, 0, 1.0)], bar=((.95, -.45, 0), (.6, -.15, 1.35)))),
    'QR08_Pile_B': (stone_pile, dict(zh='新開的石塊堆 B（中堆，幾塊疊起來）', seed=8027,
                    blocks=[(.8, .55, .45, 0, 0, 0, 0), (.6, .5, .4, .5, .35, 0, .5), (.55, .45, .35, -.1, .05, .45, -.2), (.45, .4, .3, -.55, .3, 0, .9)])),
    'QR08_Pile_C': (stone_pile, dict(zh='新開的石板一疊（扁長石板疊三層）', seed=8039,
                    blocks=[(1.4, .55, .16, 0, 0, 0, 0), (1.3, .5, .15, .05, .02, .16, .04), (1.2, .5, .15, -.03, -.02, .31, -.05), (.6, .45, .3, 1.1, .5, 0, .7)])),
    'QR08_Pile_D': (stone_pile, dict(zh='新開的石塊 散放（兩塊在圓木上準備拖走、撬棍丟地上）', seed=8053,
                    blocks=[(.9, .6, .5, 0, 0, .16, .1), (.5, .4, .35, 1.0, .6, 0, .8)], logs=[(-.25, 0, .9), (.3, 0, .9), (.9, -.2, .9)],
                    bar=((-1.0, -.6, .02), (.4, -.9, .02)))),
}

for pid, (fn, P) in PIECES.items():
    if ONLY and pid not in ONLY: continue
    d = os.path.join(OUT, pid)
    if os.path.exists(os.path.join(d, f'{pid}_{Q.VER}.fbx')) and not FORCE: print('SKIP', pid); continue
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.world = bpy.data.worlds.new('W')
    parts, col, size, (main, tex), mats = fn(pid, P, d)
    o = Q.join(parts, pid); Ls = Q.lods(o, pid)
    info = {'name_zh': P['zh'], 'package': PKG, 'slot': 'A1_QingxiCreek_Worksite', 'state': 'worksite', 'size': size,
            'materials': mats, 'texture_resolution_px': {f'{pid}_{m}_*.png': 'see Textures/' for m in mats}}
    Q.export(d, pid, info, Ls, col, blend_dir=os.path.join(OUT, '_blend'))
print('QR0708 BUILD DONE')
