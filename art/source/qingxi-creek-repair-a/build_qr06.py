# QR06 pile-and-wattle revetment (A, Johnnnny0823) - docs/execution/2026-12-07/A-150h-creek-repair-states.md batch 2.
#   A row of piles driven into the bank (1.2 m above ground, 0.4 m below), branches woven between them, stones packed behind (+Y = bank side,
#   -Y = water side). Pile heads broomed from the hammer. 4 m segments, piles every ~0.75 m, ends flat at x = -2 / +2.
#   Pieces: New (sample: fresh wood, no moss), Old (grey, half rotten, 3 piles snapped, wattle gaps, stones spilling out), End (2 m end piece).
#   One mesh, three materials (piles / wattle / stones), each with its own baked textures.
#   blender -b --factory-startup -P build_qr06.py -- <kit> <common> <out> [ID ...] [--force] [--cfg=json]
import bpy, bmesh, sys, os, math, json, random
from mathutils import Vector, noise
AV = sys.argv[sys.argv.index('--') + 1:]
KIT, COM, OUT = AV[:3]; ONLY = [a for a in AV[3:] if not a.startswith('--')]; FORCE = '--force' in AV
CFG = json.loads(next((a[6:] for a in AV if a.startswith('--cfg=')), '{}'))
sys.path.insert(0, KIT); sys.path.insert(0, COM)
import ct_mats as K, qs_common as Q
import look_v2 as V
src = open(os.path.join(COM, 'build_qr02.py'), encoding='utf-8').read()
exec(src[src.index('def frame(t):'):src.index('def piece(pid, P):')])          # frame(), tube(), path() from QR02
PKG = 'docs/execution/2026-12-07/A-150h-creek-repair-states.md'
FRESH = CFG.get('fresh', ((.1, .062, .03), (.26, .17, .09), (.42, .3, .18)))     # v002b review: warm brown, not grey
AGED = CFG.get('aged', ((.075, .048, .026), (.2, .135, .075), (.33, .24, .15)))
H, BURY = 1.2, .4


def wood_mat(name, axis, cols, moss=0):
    m = K.old_wood(name, axis=axis, cols=cols, crack=1.0)
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); src_ = B.inputs['Base Color'].links[0].from_socket
    ob = N.new('ShaderNodeTexCoord').outputs['Object']
    bark = K.mask(N, L, K.nz(N, L, 3, 6, .65, None, ob), CFG.get('bark', .52), CFG.get('bark', .52) + .05)
    c = src_                                                        # v002: bark is scanned bark, added below
    oz = K.obj_z(N, L)
    mud = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', oz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 5, 4, .6, None, ob), .06)), .02, .18))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', mud, .8), c, (.06, .045, .03))                                                   # wet mud at the foot
    L.new(c, B.inputs['Base Color'])
    V.bark_over(m, K.mth(N, L, 'MULTIPLY', bark, K.mth(N, L, 'SUBTRACT', 1, mud)), scale=.5, dark=1.0)
    if moss: K.mossify(m, moss, reach=.08, lichen=.2, col=Q.MOSS_COL)
    return m


def build(pid, P):
    d = os.path.join(OUT, pid)
    if os.path.exists(os.path.join(d, f'{pid}_{Q.VER}.fbx')) and not FORCE: print('SKIP', pid); return
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.world = bpy.data.worlds.new('W')
    rr = random.Random(P['seed']); L = P['L']; old = P.get('old', False)
    cols = AGED if old else FRESH
    mp, mw = wood_mat(pid + '_PileProc', 'Z', cols, moss=.6 if old else 0), wood_mat(pid + '_WattleProc', 'X', cols, moss=.4 if old else 0)
    ms = Q.qs01_granite(pid + '_StoneProc', moss=.9 if old else .5, reach=.12)
    npile = int(round(L / .75)) + 1; xs = [-L / 2 + .06 + (L - .12) * i / (npile - 1) for i in range(npile)]
    snapped = set(rr.sample(range(1, npile - 1), min(3, npile - 2))) if old else set()
    # piles
    bm = bmesh.new(); tops = []
    for i, x in enumerate(xs):
        r = rr.uniform(.09, .115); top = H + rr.uniform(-.06, .05)          # ~20 cm piles (review)
        if i in snapped: top = rr.uniform(.35, .7)
        if P.get('end') and i == npile - 1: top = H * .75
        lean = Vector((rr.uniform(-.03, .03), rr.uniform(-.05, .02), 1)).normalized()
        pts = [Vector((x, 0, -BURY)) + lean * (top + BURY) * k / 12 for k in range(13)]
        tube(bm, pts, [r * (1 - .08 * k / 12) for k in range(13)], rr, seg=14, broken=(False, True), wob=.1, fib=.05)   # split, splintered heads
        tops.append(top)
    me = bpy.data.meshes.new(pid + '_Piles'); bm.to_mesh(me); piles = bpy.data.objects.new(pid + '_Piles', me); bpy.context.scene.collection.objects.link(piles)
    piles.data.materials.append(mp)
    # wattle: branches weave in front of / behind alternate piles, course by course
    bm = bmesh.new(); z = .06; course = 0
    while z < H - .12:
        x0 = -L / 2 - .05; nseg = 0
        while x0 < L / 2:
            ln = rr.uniform(1.4, 2.6); x1 = min(L / 2 + .05, x0 + ln); pts = []
            for k in range(int((x1 - x0) / .06) + 1):
                x = x0 + (x1 - x0) * k / int((x1 - x0) / .06)
                ph = (x - xs[0]) / (xs[1] - xs[0]) * math.pi + course * math.pi
                pts.append(Vector((x, .125 * math.cos(ph), z + .02 * math.sin(x * 5 + course))))
            # old: gaps where piles snapped or wattle rotted away
            gap = (rr.random() < .25) or (old and rr.random() < .3 and z > .3)          # sparse wattle: stones show through (review)
            if not gap and len(pts) > 2:
                rb = rr.uniform(.014, .04); tube(bm, pts, [rb * (1 - .35 * k / len(pts)) for k in range(len(pts))], rr, seg=7, broken=(True, True), wob=.18)
            if x1 >= L / 2 + .049: break
            x0 = x1 - rr.uniform(.1, .3); nseg += 1
        z += rr.uniform(.09, .17) * CFG.get('wgap', 1.0); course += 1
    me = bpy.data.meshes.new(pid + '_Wattle'); bm.to_mesh(me); wattle = bpy.data.objects.new(pid + '_Wattle', me); bpy.context.scene.collection.objects.link(wattle)
    wattle.data.materials.append(mw)
    # stones packed behind (+Y), top course peeking over; old: some spilled out on the water side
    stones = []; zt = H - .1 if not P.get('end') else None
    for i in range(int(L * CFG.get('stn', 40))):
        x = rr.uniform(-L / 2 + .08, L / 2 - .08); zmax = (H - .12) if not P.get('end') else (H - .12) * (1 - .5 * max(0, (x + L / 2) / L - .4))
        zz = rr.uniform(0, zmax); s = rr.uniform(.18, .34) * CFG.get('stk', 1.0)
        st = K.rock(f'{pid}_St{i}', (s * 1.2, s, s * .8), ms, seed=rr.randint(1, 999), round_=.55, cuts=7, crack=.5, sub=3)
        st.location = (x, .17 + s * .45 + rr.uniform(0, .12), zz + s * .3); st.rotation_euler = (rr.uniform(0, 3), rr.uniform(0, 3), rr.uniform(0, 3))
        Q.apply_all(st); bpy.ops.object.transform_apply(location=True); K.set_tv(st, [rr.random()] * len(st.data.vertices)); stones.append(st)
    if old:
        for i in range(7):
            s = rr.uniform(.15, .25); st = K.rock(f'{pid}_Sp{i}', (s * 1.2, s, s * .8), ms, seed=rr.randint(1, 999), round_=.45, cuts=7, crack=.5, sub=2)
            x = rr.choice([xs[j] for j in snapped] or xs) + rr.uniform(-.3, .3)
            st.location = (x, -rr.uniform(.15, .7), s * .3); st.rotation_euler = (rr.uniform(0, 3), rr.uniform(0, 3), rr.uniform(0, 3))
            Q.apply_all(st); bpy.ops.object.transform_apply(location=True); K.set_tv(st, [rr.random()] * len(st.data.vertices)); stones.append(st)
    for o in stones: o.data.materials.clear(); o.data.materials.append(ms)
    stone = Q.join(stones, pid + '_Stones')
    col = Q.collision([piles, wattle], pid, faces=60) + Q.collision([stone], pid + '_Fill', faces=80)
    tex = P.get('tex', 1024); baked = []
    for o, nm, tgt in ((piles, 'Piles', 5000 * L / 4), (wattle, 'Wattle', 6000 * L / 4), (stone, 'Stones', 5000 * L / 4)):
        Q.decimate(o, min(1, tgt / Q.tris(o))); Q.uv_unwrap(o, angle=60)
        Q.bake(o, os.path.join(d, 'Textures', f'{pid}_{nm}'), tex, off=(P['seed'] % 29, len(nm), 0)); baked.append(o)
    o = Q.join(baked, pid)
    Ls = Q.lods(o, pid)
    info = {'name_zh': P['zh'], 'package': PKG, 'slot': 'A1_QingxiCreek_PileRevetment', 'state': 'old (broken stage)' if old else 'worksite (new)',
            'size_m': {'length': L, 'pile_height_above_ground': H, 'pile_depth_below_ground': BURY},
            'orientation': '-Y = water side, +Y = bank side (stones), ends flat at x = ±L/2',
            'materials': ['Piles (grain along Z)', 'Wattle (grain along X)', 'Stones'],
            'texture_resolution_px': {f'{pid}_{n}_{s}.png': [tex, tex] for n in ('Piles', 'Wattle', 'Stones') for s in ('Albedo', 'Normal', 'ORM', 'MaskURP')}}
    Q.export(d, pid, info, Ls, col, blend_dir=os.path.join(OUT, '_blend'))


PIECES = {
    'QR06_New': dict(zh='木樁護岸 新（剛打好、木頭新、沒有苔）', seed=6011, L=4.0),
    'QR06_Old': dict(zh='木樁護岸 舊（爛掉一半、三根樁斷、石頭從縫裡漏出來）', seed=6029, L=4.0, old=True),
    'QR06_End': dict(zh='木樁護岸 端頭（2 m，往岸上收低）', seed=6043, L=2.0, end=True),
}
for pid, P in PIECES.items():
    if not ONLY or pid in ONLY: build(pid, P)
print('QR06 BUILD DONE')
