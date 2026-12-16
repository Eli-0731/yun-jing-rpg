# QR02 deadwood stuck in the creek (A, Johnnnny0823) - docs/execution/2026-12-07/A-150h-creek-repair-states.md batch 1.
#   4 pieces 1.5-5 m: washed-down trunk with root plate, broken trunk, branch tangle, forked branch. Bark mostly gone, wood bleached
#   by water, bark scraps left in the hollows; dry grass and leaves caught in forks (<ID>_Detail_Straw, shared leaf atlas).
#   Rocks are not part of it (place QS01 stones around it). Origin: bottom centre, lowest point at z=0, long axis along X.
#   blender -b --factory-startup -P build_qr02.py -- <kit> <common> <out> [ID ...] [--force] [--cfg=json]
import bpy, bmesh, sys, os, math, json, random
from mathutils import Vector, noise
AV = sys.argv[sys.argv.index('--') + 1:]
KIT, COM, OUT = AV[:3]; ONLY = [a for a in AV[3:] if not a.startswith('--')]; FORCE = '--force' in AV
CFG = json.loads(next((a[6:] for a in AV if a.startswith('--cfg=')), '{}'))
sys.path.insert(0, KIT); sys.path.insert(0, COM)
import ct_mats as K, qs_common as Q
import look_v2 as V
PKG = 'docs/execution/2026-12-07/A-150h-creek-repair-states.md'
_s7 = open(os.path.join(COM, 'build_qr0708.py'), encoding='utf-8').read(); exec(_s7[_s7.index('def bake_group('):_s7.index('def coil(')])
BLEACH = CFG.get('bleach', ((.115, .092, .064), (.31, .262, .195), (.5, .435, .335)))   # v002b review: grey-white, warm driftwood (x.62 by the qs_common wood patch)


def deadwood_mat(name, soaked=False):
    if soaked: return soaked_mat(name)
    m = K.old_wood(name, axis='X', cols=BLEACH, crack=1.2)
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); src = B.inputs['Base Color'].links[0].from_socket
    ob = N.new('ShaderNodeTexCoord').outputs['Object']
    bark = K.mask(N, L, K.nz(N, L, 2.2, 6, .65, None, ob), CFG.get('bark', .56), CFG.get('bark', .56) + .04)              # scraps of bark left
    c = src                                                         # v002: bark scraps are scanned bark, added below
    oz = K.obj_z(N, L)
    mud = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', oz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 5, 4, .6, None, ob), .05)), .03, .14))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', mud, .75), c, (.07, .055, .04))                                               # silt on the underside
    L.new(c, B.inputs['Base Color'])
    V.bark_over(m, K.mth(N, L, 'MULTIPLY', bark, K.mth(N, L, 'SUBTRACT', 1, mud)), scale=.5, dark=1.0)
    return m


SOAK = CFG.get('soak', ((.03, .026, .021), (.075, .064, .05), (.13, .112, .088)))   # v002c review: creek-soaked log, dark grey-brown


def soaked_mat(name):
    """v002c review (#175): a log that lay in the creek - scanned bark over most of it (no noise speckle), dark grey-brown,
    black where wet (lower half), moss on top; the bare wood showing through is dark too, not bleached"""
    m = K.old_wood(name, axis='X', cols=SOAK, crack=.8)
    N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    ob = N.new('ShaderNodeTexCoord').outputs['Object']
    bark = K.mask(N, L, K.nz(N, L, 1.6, 5, .6, None, ob), CFG.get('bark2', .3), CFG.get('bark2', .3) + .06)                # bark on ~85 %
    V.bark_over(m, bark, scale=CFG.get('bscale', .55), dark=CFG.get('bdark', .36))
    c = B.inputs['Base Color'].links[0].from_socket
    hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = CFG.get('bsat', .75); L.new(c, hs.inputs['Color']); c = hs.outputs[0]   # grey-brown, not red-brown
    oz = K.obj_z(N, L)
    wet = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', oz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 3, 5, .6, None, ob), .12)), .12, .4))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', wet, .8), c, (.3, .28, .26), 'MULTIPLY')                                       # soaked: near black below
    L.new(c, B.inputs['Base Color'])
    rg = B.inputs['Roughness'].links[0].from_socket if B.inputs['Roughness'].links else B.inputs['Roughness'].default_value
    L.new(K.mth(N, L, 'SUBTRACT', rg, K.mth(N, L, 'MULTIPLY', wet, .3)), B.inputs['Roughness'])
    K.mossify(m, CFG.get('lmoss', .9), reach=.2, lichen=.1, col=Q.QS01_MOSS)
    return m


def frame(t):
    up = Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))
    n = t.cross(up).normalized(); b = t.cross(n).normalized(); return n, b


def tube(bm, pts, rad, rr, seg=10, broken=(False, True), wob=.12, fib=0.):
    """bmesh tube along pts with radii rad; bark-ish wobble; broken ends get a jagged splintered cap"""
    sd = Vector((rr.uniform(0, 99), rr.uniform(0, 99), 0)); rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); n, b = frame(t); ring = []
        for k in range(seg):
            a = k / seg * 6.283
            w = 1 + wob * noise.noise(sd + Vector((i * .7, k * .9, 0))) + .05 * noise.noise(sd + Vector((i * 2.3, k * 2.9, 5)))
            w -= fib * (abs(noise.noise(sd + Vector((i * .06, k * 1.9, 9)))) ** .5 * .5 + (.5 if noise.noise(sd + Vector((i * .25, k * .45, 3))) > .25 else 0))   # fibre grooves + peeled steps
            ring.append(bm.verts.new(p + (n * math.cos(a) + b * math.sin(a)) * rad[i] * w))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(seg): bm.faces.new((rings[i][k], rings[i][(k + 1) % seg], rings[i + 1][(k + 1) % seg], rings[i + 1][k]))
    for end, ring, sgn in ((0, rings[0], -1), (1, rings[-1], 1)):
        p = pts[0] if end == 0 else pts[-1]; t = (pts[1] - pts[0]).normalized() if end == 0 else (pts[-1] - pts[-2]).normalized()
        r = rad[0] if end == 0 else rad[-1]
        if broken[end]:                                             # torn, not sawn: rings of splinters of very uneven length (review)
            for k, v in enumerate(ring): v.co += t * sgn * r * rr.uniform(0, 1.0) ** 2 * 2.2
            prev = ring
            for sc_ in (.7, .4):
                n_, b_ = frame(t); nr = []
                for k in range(seg):
                    a = k / seg * 6.283; ext = r * (.3 + rr.uniform(0, 1) ** 2.2 * 3.2)
                    nr.append(bm.verts.new(p + (n_ * math.cos(a) + b_ * math.sin(a)) * r * sc_ + t * sgn * ext))
                for k in range(seg):
                    f = (prev[k], prev[(k + 1) % seg], nr[(k + 1) % seg], nr[k]) if end == 1 else (prev[(k + 1) % seg], prev[k], nr[k], nr[(k + 1) % seg])
                    bm.faces.new(f)
                prev = nr
            ring = prev; c = bm.verts.new(p + t * sgn * r * rr.uniform(.6, 1.6))
        else:
            c = bm.verts.new(p + t * sgn * r * .15)
        for k in range(seg):
            f = (ring[k], ring[(k + 1) % seg], c) if end == 1 else (ring[(k + 1) % seg], ring[k], c)
            bm.faces.new(f)


def path(p0, d, ln, n, rr, bend=.15):
    d = d.normalized(); pts = [Vector(p0)]; side = d.cross(Vector((0, 0, 1))).normalized() if abs(d.z) < .9 else Vector((1, 0, 0))
    ph = rr.uniform(0, 6)
    for i in range(1, n + 1):
        t = i / n; off = side * bend * ln * math.sin(t * 2.5 + ph) * .3 + Vector((0, 0, 1)) * bend * ln * .15 * math.sin(t * 3.1 + ph)
        pts.append(Vector(p0) + d * ln * t + off * t)
    return pts


def piece(pid, P):
    rr = random.Random(P['seed']); bm = bmesh.new(); straw = []
    L, r0, r1 = P['L'], P['r0'], P['r1']
    trunk = path((-L / 2, 0, r0), Vector((1, 0, P.get('rise', .06))), L, max(10, int(L / .06)), rr, bend=P.get('bend', .1))
    n = len(trunk); rad = [r0 + (r1 - r0) * i / (n - 1) for i in range(n)]
    if P.get('roots') or P.get('rootball'): rad = [r * (1 + .9 * max(0, 1 - i / (n * .12)) ** 2) for i, r in enumerate(rad)]   # v002: trunk flares into the root plate
    tube(bm, trunk, rad, rr, seg=P.get('seg', 16), broken=(not (P.get('roots') or P.get('rootball')), True), fib=P.get('fib', .06), wob=P.get('twob', .12))
    soil, stones = None, []
    if P.get('rootball'):                                         # v002c review: one big tangled root mass with soil and stones caught in it
        B0 = trunk[0]; bmr = bmesh.new()
        for k in range(P['rootball']):
            a = rr.uniform(0, 6.283); rs = r0 * rr.uniform(.2, 1.6)         # v002c: roots start all over the plate face and hug it
            st0 = B0 + Vector((rr.uniform(-.32, .05), math.cos(a) * rs, math.sin(a) * rs))
            tng = Vector((0, -math.sin(a), math.cos(a))) * rr.choice((-1, 1)) * rr.uniform(.6, 1.4)
            d = Vector((rr.uniform(-.35, .1), math.cos(a) * .7, math.sin(a) * .7)) + tng
            ln = rr.uniform(.35, .9); rp = path(st0, d, ln, 9, rr, rr.uniform(1.0, 1.5))
            rr0 = r0 * rr.uniform(.07, .2); tube(bm, rp, [rr0 * (1 - .65 * i / 9) for i in range(10)], rr, seg=8, broken=(False, False), wob=.25)
            for q_i in range(2):                                   # rootlets curling back into the mass -> tangle, not a ring of spikes
                q = rp[rr.randint(3, 8)]; back = (B0 + Vector((-.3, 0, 0)) - q).normalized()
                d2 = (back + Vector((rr.uniform(-.7, .7), rr.uniform(-.7, .7), rr.uniform(-.7, .7)))).normalized()
                tp = path(q, d2, rr.uniform(.3, .75), 6, rr, .9); tube(bm, tp, [max(.012, rr0 * .45) * (1 - .5 * j / 6) for j in range(7)], rr, seg=6, broken=(False, False), wob=.2)
        cs = P.get('clump', (.6, 1.8, 1.55))
        soil = K.rock(pid + '_Soil', cs, V.mud(pid + '_SoilProc', wet=.4), seed=rr.randint(1, 99), round_=.95, cuts=4, crack=0, sub=4)
        soil.location = B0 + Vector((-.12, 0, -.05)); Q.apply_all(soil); bpy.ops.object.transform_apply(location=True)
        sm = Q.qs01_stone(pid + '_StoneProc', moss=.3, reach=.1)
        for k in range(P.get('nstones', 7)):
            a = rr.uniform(0, 6.283); sz = rr.uniform(.09, .22)
            sp = Vector((rr.uniform(-.38, -.05), math.cos(a) * cs[1] * .42, math.sin(a) * cs[2] * .42))
            so = K.rock(f'{pid}_Stone{k}', (sz * 1.3, sz, sz * .8), sm, seed=rr.randint(1, 999), round_=.35, cuts=8, crack=.3, sub=3)
            so.location = B0 + Vector((-.12, 0, -.05)) + sp; so.rotation_euler = (rr.uniform(0, 3), rr.uniform(0, 3), rr.uniform(0, 3))
            Q.apply_all(so); bpy.ops.object.transform_apply(location=True); stones.append(so)
    if P.get('roots'):                                            # root plate: stubs radiating around the base
        for k in range(P['roots']):
            a = k / P['roots'] * 6.283 + rr.uniform(-.4, .4)
            d = Vector((rr.uniform(-.9, .1), math.cos(a), max(math.sin(a), -.12) + rr.uniform(-.15, .25)))
            ln = rr.uniform(.8, 1.9); rp = path(trunk[0] + Vector((rr.uniform(.0, .3), 0, rr.uniform(-.1, .15))), d, ln, 8, rr, .55)
            rr0 = r0 * rr.uniform(.22, .48); tube(bm, rp, [rr0 * (1 - .9 * i / 8) for i in range(9)], rr, seg=9, broken=(False, False), wob=.3)   # roots taper, no splinter blades
            for q_i in range(3):                                   # v002: rootlets fork off each root (three-view root tangle)
                q = rp[rr.randint(2, 5)]; d2 = (d + Vector((rr.uniform(-.3, .2), rr.uniform(-.9, .9), rr.uniform(-.5, .7)))).normalized()
                tp = path(q, d2, ln * rr.uniform(.35, .6), 5, rr, .35); tube(bm, tp, [max(.008, rr0 * .4) * (1 - .8 * j / 5) for j in range(6)], rr, seg=5, wob=.2)
    for k in range(P.get('branches', 0)):                         # side branches, broken off
        i = rr.randint(int(n * .25), n - 3); t = (trunk[i + 1] - trunk[i]).normalized()
        a = rr.uniform(0, 6.283); d = (t * .8 + Vector((0, math.cos(a), .35 * abs(math.sin(a)) + .05))).normalized()
        if P.get('stubs'):                                        # v002c review: thick, short broken-off limbs; only a few thin curved twigs
            ln = rr.uniform(.22, .7) * P.get('blen', 1); bp = path(trunk[i], d, ln, 7, rr, .12)
            rb = rad[i] * rr.uniform(.4, .62); tube(bm, bp, [rb * (1 - .3 * j / 7) for j in range(8)], rr, seg=12, broken=(False, True), wob=.1, fib=.03)
            straw.append(trunk[i] + d * (rad[i] + .03) + Vector((0, 0, rad[i] * .6)))
            if rr.random() < .4:
                q = bp[rr.randint(3, 6)]; d2 = (d + Vector((rr.uniform(-.6, .6), rr.uniform(-.6, .6), .5))).normalized()
                tp = path(q, d2, rr.uniform(.35, .7), 7, rr, .7); tube(bm, tp, [max(.018, rb * .3) * (1 - .35 * j / 7) for j in range(8)], rr, seg=7, broken=(False, False), wob=.1)
            continue
        ln = rr.uniform(.5, 1.5) * P.get('blen', 1) * CFG.get('blenk', 1.6); bp = path(trunk[i], d, ln, 7, rr, .2)
        rb = rad[i] * rr.uniform(.3, .5); tube(bm, bp, [rb * (1 - .75 * j / 7) for j in range(8)], rr, seg=7, broken=(False, True), wob=.15)
        straw.append(trunk[i] + d * (rad[i] + .03) + Vector((0, 0, rad[i] * .6)))
        for q_i in range(CFG.get('twigs', 3) if ln > .6 else 1):    # twigs along the branch (denser, like the reference)
            q = bp[rr.randint(2, 6)]; d2 = (d + Vector((rr.uniform(-.8, .8), rr.uniform(-.8, .8), .35))).normalized()
            tl = ln * rr.uniform(.25, .5); tp = path(q, d2, tl, 5, rr, .25); tube(bm, tp, [max(.006, rb * .45) * (1 - .8 * j / 5) for j in range(6)], rr, seg=5, wob=.15)
    for k in range(P.get('ttw', 0)):                              # thin twigs straight off the trunk / stem
        i = rr.randint(2, n - 2); t = (trunk[i + 1] - trunk[i]).normalized(); a = rr.uniform(0, 6.283)
        d = (t * rr.uniform(.3, .9) + Vector((0, math.cos(a), .5 * abs(math.sin(a)) + .1))).normalized()
        tl = rr.uniform(.2, .55); tp = path(trunk[i], d, tl, 5, rr, .3)
        tube(bm, tp, [max(.005, rad[i] * .3) * (1 - .8 * j / 5) for j in range(6)], rr, seg=5, wob=.15)
    me = bpy.data.meshes.new(pid); bm.to_mesh(me); o = bpy.data.objects.new(pid, me); bpy.context.scene.collection.objects.link(o)
    extra = [x for x in [soil] + stones if x]
    if P.get('rootball'):                                         # root mass rests on the bed: what would go under the log's underside is pressed flat
        for ob_ in [o] + extra:
            for v in ob_.data.vertices:
                if v.co.z < -.04: v.co.z = -.04 + (v.co.z + .04) * .12
            ob_.data.update()
    if P.get('smooth'):
        for f in o.data.polygons: f.use_smooth = True
    for ob_ in [o] + extra: ob_.rotation_euler.z = P.get('rz', 0); Q.apply_all(ob_)
    zs = [v.co.z for v in o.data.vertices]; z0 = min(zs)
    for ob_ in [o] + extra:
        for v in ob_.data.vertices: v.co.z -= z0 + .03                # sits 3 cm into the gravel
        ob_.data.update()
    o['extra'] = [x.name for x in extra]
    cz = -z0 - .03; ca, sa = math.cos(P.get('rz', 0)), math.sin(P.get('rz', 0))
    straw = [Vector((s.x * ca - s.y * sa, s.x * sa + s.y * ca, s.z + cz)) for s in straw]
    under = [Vector((v.co.x, v.co.y, 0)) for v in o.data.vertices if v.co.z < .03][::7]          # grass/leaves piled against the underside
    return o, straw, under


def build(pid, P):
    d = os.path.join(OUT, pid)
    if os.path.exists(os.path.join(d, f'{pid}_{Q.VER}.fbx')) and not FORCE: print('SKIP', pid); return
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.world = bpy.data.worlds.new('W')
    rr = random.Random(P['seed'] + 1)
    o, straw, under = piece(pid, P)
    o.data.materials.append(deadwood_mat(pid + '_Proc', P.get('soaked')))
    extra = [bpy.data.objects[n] for n in o.get('extra', [])]
    col = Q.collision([o] + extra, pid, faces=120)
    tex = 2048 if P['L'] > 3 else 1024
    if extra:                                                     # v002c: wood / soil / stones baked separately, one mesh, three materials
        soil = [x for x in extra if x.name.endswith('_Soil')]; stones = [x for x in extra if '_Stone' in x.name]
        o.name = pid + '_Wood'
        parts = [bake_group([o], pid, 'Wood', tex, P['tris'], d, P['seed']), bake_group(soil, pid, 'Soil', 1024, P.get('soil_tris', 2500), d, P['seed']),
                 bake_group(stones, pid, 'Stone', 512, P.get('stone_tris', 1400), d, P['seed'])]
        o = Q.join(parts, pid)
    else:
        Q.decimate(o, min(1, P['tris'] / Q.tris(o))); Q.uv_unwrap(o, angle=60)
        Q.bake(o, os.path.join(d, 'Textures', pid), tex, off=(P['seed'] % 31, P['seed'] % 17, 0))
    Ls = Q.lods(o, pid)
    atlas = os.path.join(OUT, '_shared', 'QS_LeafAtlas.png'); os.makedirs(os.path.dirname(atlas), exist_ok=True)
    if not os.path.exists(atlas): Q.leaf_atlas(atlas)
    if CFG.get('straw2', 1):
        d1 = Q.ground_detail(f'{pid}_S1', [tuple(s) for s in straw] or [(0, 0, 0)], rr, atlas, leaves=4 * len(straw), tufts=CFG.get('tuftk', 3) * max(1, len(straw)), h=.3, tuft_dry=.95)
        d2 = Q.ground_detail(f'{pid}_S2', [tuple(u) for u in under] or [(0, 0, 0)], rr, atlas, leaves=int(12 * P['L']), tufts=2, h=.14, tuft_dry=.9)
        det = Q.join([d1, d2], f'{pid}_Detail_Straw')
    else:
        pts = [tuple(s) for s in straw] + [tuple(u) for u in under]
        det = Q.ground_detail(f'{pid}_Detail_Straw', pts or [(0, 0, 0)], rr, atlas, leaves=int(12 * P['L']), tufts=max(3, len(straw) + 2), h=.16, tuft_dry=.9)
    info = {'name_zh': P['zh'], 'package': PKG, 'slot': 'A1_QingxiCreek_Deadwood', 'state': 'broken (dry creek stage)',
            'size_m': {k: round(v, 2) for k, v in zip('xyz', o.dimensions)},
            'texture_resolution_px': ({f'{pid}_{s}.png': [tex, tex] for s in ('Albedo', 'Normal', 'ORM', 'MaskURP')} if not extra else
                                      {f'{pid}_Wood_*.png': [tex, tex], f'{pid}_Soil_*.png': [1024, 1024], f'{pid}_Stone_*.png': [512, 512]}),
            'detail_texture': '../_shared/QS_LeafAtlas.png (Detail_Straw: dry grass caught in forks + leaves under the log)'}
    Q.export(d, pid, info, Ls, col, details=[det], blend_dir=os.path.join(OUT, '_blend'))


PIECES = {
    'QR02_Trunk_Roots': dict(zh='倒木 大（5 m，帶糾結的大根團、夾泥土和石頭；泡過水的深灰褐樹皮，下半部濕黑，長苔）', seed=2011, L=5.0, r0=.42, r1=.2,
                             rootball=56, branches=5, stubs=True, tris=36000, rise=.07, seg=36, fib=.015, twob=.06, soaked=True, smooth=True),   # v002c review
    'QR02_Trunk_Broken': dict(zh='倒木 斷幹（3.5 m，兩頭斷裂）', seed=2027, L=3.5, r0=.3, r1=.21, branches=3, blen=.8, tris=10000, rz=.4, ttw=5, seg=18),
    'QR02_Branch_Tangle': dict(zh='斷枝 一團（2 m，幾根枝交纏）', seed=2039, L=2.0, r0=.1, r1=.05, branches=8, blen=1.0, tris=6000, seg=9, bend=.3, ttw=12),
    'QR02_Branch_Fork': dict(zh='斷枝 分叉（1.5 m，Y 字）', seed=2053, L=1.5, r0=.12, r1=.06, branches=1, blen=1.2, tris=3500, seg=9, bend=.2, ttw=7),
}
for pid, P in PIECES.items():
    if not ONLY or pid in ONLY: build(pid, P)
print('QR02 BUILD DONE')
