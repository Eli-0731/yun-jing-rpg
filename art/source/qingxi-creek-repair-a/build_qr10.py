# QR10 straw-bag cofferdam (A, Johnnnny0823) - docs/execution/2026-12-07/A-150h-creek-repair-states.md batch 3.
#   Hessian/straw sacks filled with earth, laid in two courses (3 + 2 rows in section), 0.6 m high, 3 m segments.
#   Each sack: pillow shape that sags onto what's under it, tied ears at both ends with straw tufts sticking out, wet dark lower half.
#   Pieces: Straight (sample), Bend (30 deg), End (stepped down, one burst sack spilling mud).
#   Two materials (sacks / spilled mud) baked separately; straw tufts in Detail_Straw (shared leaf atlas).
#   blender -b --factory-startup -P build_qr10.py -- <kit> <common> <out> [ID ...] [--force] [--cfg=json]
import bpy, bmesh, sys, os, math, json, random
from mathutils import Vector, noise
AV = sys.argv[sys.argv.index('--') + 1:]
KIT, COM, OUT = AV[:3]; ONLY = [a for a in AV[3:] if not a.startswith('--')]; FORCE = '--force' in AV
CFG = json.loads(next((a[6:] for a in AV if a.startswith('--cfg=')), '{}'))
sys.path.insert(0, KIT); sys.path.insert(0, COM)
import ct_mats as K, qs_common as Q
import look_v2 as V
PKG = 'docs/execution/2026-12-07/A-150h-creek-repair-states.md'
SL, SW, SH = .64, .46, .36                 # sack length / width / height (filled; v002c: profile pressed flat, so real height ~.22)
_s2 = open(os.path.join(COM, 'build_qr02.py'), encoding='utf-8').read(); exec(_s2[_s2.index('def frame('):_s2.index('def piece(')])
_s7 = open(os.path.join(COM, 'build_qr0708.py'), encoding='utf-8').read(); exec(_s7[_s7.index('def mesh_of('):_s7.index('def rammer_stone(')])


def sack_mat(name):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    # woven hessian: two crossed wave bands -> weave; base straw colour, dark wet band near the waterline, mud smears
    wv = []
    for dr in ('X', 'Z'):
        w = N.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = dr; w.inputs['Scale'].default_value = CFG.get('weave', 60)
        w.inputs['Distortion'].default_value = CFG.get('wdist', .5); w.inputs['Detail'].default_value = 3; L.new(ob, w.inputs['Vector']); wv.append(w.outputs['Fac'])
    weave = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', wv[0], wv[1]), K.mask(N, L, K.nz(N, L, 6, 3, .5, None, ob), .15, .55))   # patchy, worn in places (v002c: weave reads almost everywhere)
    c = K.ramp(N, L, K.nz(N, L, 4, 5, .6, None, ob), CFG.get('sackc', [(.25, (.11, .085, .05)), (.75, (.2, .155, .095))]))   # v002b review: earthy yellow hessian
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', weave, CFG.get('wk', .7)), c, (.12, .08, .03))
    oz = K.obj_z(N, L)
    wet = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', oz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 3, 4, .6, None, ob), .1)), CFG.get('wl', .09), CFG.get('wl', .09) + .08))   # only the bottom is soaked
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', wet, .85), c, (.06, .045, .03))
    mud = K.mask(N, L, K.nz(N, L, 5, 6, .7, None, ob), .55, .64)   # v002c: smears on every bag
    low = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', oz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 2.5, 5, .65, None, ob), .16)), .1, .3))
    mud = K.mth(N, L, 'MAXIMUM', mud, K.mth(N, L, 'MULTIPLY', low, K.mask(N, L, K.nz(N, L, 7, 5, .7, None, ob), .3, .5)))   # v002c review: mud caked on the lower half and where the bags touch the ground
    c = K.mix(N, L, mud, c, K.mix(N, L, 1, V.img(N, 'brown_mud_02_diff_2k.png', V.scan_vec(N, L, 1.2, False)[0]).outputs['Color'], (.42, .33, .24), 'MULTIPLY'))   # scanned mud smears, dark brown (v002c)
    L.new(c, B.inputs['Base Color'])
    L.new(K.mth(N, L, 'SUBTRACT', .95, K.mth(N, L, 'MULTIPLY', wet, .4)), B.inputs['Roughness'])
    L.new(K.bump(N, L, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', weave, K.mth(N, L, 'SUBTRACT', 1, mud)), K.mth(N, L, 'MULTIPLY', K.nz(N, L, 18, 4, .6, None, ob), .4)), 1.0, .005), B.inputs['Normal'])
    return m


def mud_mat(name):
    return V.mud(name, wet=.7)                                     # v002: scanned mud


def sack(bm, c, yaw, rr, burst=False):
    """pillow: superellipsoid squashed, top sags, ears pinched at both ends"""
    r = bmesh.ops.create_uvsphere(bm, u_segments=36, v_segments=20, radius=1)   # v002c: smooth silhouette
    sd = Vector((rr.uniform(0, 99), rr.uniform(0, 99), 0)); ca, sa = math.cos(yaw), math.sin(yaw)
    ln = SL * rr.uniform(.92, 1.06)
    for v in r['verts']:
        p = v.co.copy()
        q = (abs(p.x) ** 2.6 + abs(p.y) ** 4 + abs(p.z) ** 4) ** (1 / 4); p = p / max(q, 1e-4)
        ear = max(0, abs(p.x) - .64) / .36                                 # 0..1 towards the tied ends
        p.y *= 1 - .88 * ear ** .6; p.z *= 1 - .86 * ear ** .6        # gathered neck at both tied ends
        if p.z < 0: p.z *= .45                                            # v002c review: pressed flat underneath
        if p.z > .4: p.z = .4 + (p.z - .4) * .28                         # v002c review: flat top where the next bag presses on it
        if ear > 0: p.x *= 1 + .14 * ear                                  # ears stick out past the tie
        p += p * .025 * math.sin(p.x * 9 + sd.x) * (1 - ear)                    # lumpy fill / creases                         # top sags in the middle
        p += p * (.05 * noise.noise(p * 2.2 + sd) + .02 * noise.noise(p * 7 + sd))
        if burst and p.x > .2 and p.z > 0: p.z *= .5; p.y *= 1.15
        x, y, z = p.x * ln / 2, p.y * SW / 2, p.z * SH / 2 + SH * .2
        v.co = c + Vector((x * ca - y * sa, x * sa + y * ca, z))
    return ln


def build(pid, P):
    d = os.path.join(OUT, pid)
    if os.path.exists(os.path.join(d, f'{pid}_{Q.VER}.fbx')) and not FORCE: print('SKIP', pid); return
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.world = bpy.data.worlds.new('W')
    rr = random.Random(P['seed']); L = P['L']; ang = P.get('ang', 0)
    sm, mm = sack_mat(pid + '_SackProc'), mud_mat(pid + '_MudProc')
    bm = bmesh.new(); rbm = bmesh.new(); straw = []
    # courses: (z, row y offsets, length fraction)
    courses = [(0, (-.235, .235)), (SH * .5, (-.235, .235)), (SH * 1.0, (0,))]   # v002b: neat rows; v002c: flat-pressed bags, three courses
    for ci, (z, ys) in enumerate(courses):
        for y0 in ys:
            x = -L / 2 + (SL / 2 if ci % 2 == 0 else SL * .05) + rr.uniform(-.04, .04)
            while x < L / 2 - .1:
                if P.get('end'):
                    top = L / 2 - .3 - ci * .45                               # stepped down towards +X
                    if x > top: break
                t = (x + L / 2) / L                                           # bend: place along an arc
                if ang:
                    R = L / ang; th = t * ang - ang / 2
                    c = Vector(((R - y0) * math.sin(th), R - (R - y0) * math.cos(th), z)); yaw = th
                else:
                    c = Vector((x, y0, z)); yaw = 0
                c += Vector((0, rr.uniform(-.01, .01), 0)); yaw += rr.uniform(-.03, .03)
                burst = P.get('end') and ci == 0 and abs(y0) < .01 and x > L / 2 - 1.0 and not any(s[3] for s in straw)
                ln = sack(bm, c, yaw, rr, burst)
                for sgn in (-1, 1):
                    ax = Vector((math.cos(yaw), math.sin(yaw), 0)) * sgn
                    coil(rbm, c + ax * ln * .43 + Vector((0, 0, SH * .22)), ax, .05, 0, .06, 4.2, rr, .018)      # tie at the neck (v002c: thicker, more turns)
                    straw.append((c + Vector((math.cos(yaw), math.sin(yaw), 0)) * sgn * ln * .5 + Vector((0, 0, SH * .2)), c.z, yaw, False))
                if burst: straw[-1] = (straw[-1][0], straw[-1][1], yaw, True)
                x += ln * .96
    me = bpy.data.meshes.new(pid + '_Sacks'); bm.to_mesh(me); sacks = bpy.data.objects.new(pid + '_Sacks', me); bpy.context.scene.collection.objects.link(sacks)
    sacks.data.materials.append(sm); bpy.context.view_layer.objects.active = sacks
    md = sacks.modifiers.new('s', 'SUBSURF'); md.levels = 1; bpy.ops.object.modifier_apply(modifier='s')
    for f in sacks.data.polygons: f.use_smooth = True
    K.set_tv(sacks, [rr.random() for _ in sacks.data.vertices])
    parts = [sacks]; mats = ['Sacks']
    if P.get('end'):                                                   # mud spilling out of the burst sack onto the bed
        bc = next((s[0] for s in straw if s[3]), Vector((L / 2 - .8, 0, 0)))
        sp = K.rock(pid + '_Spill', (.7, .55, .12), mm, seed=11, round_=.9, cuts=3, crack=0, sub=3)
        sp.location = (bc.x + .15, bc.y - .25, .02); Q.apply_all(sp); bpy.ops.object.transform_apply(location=True); parts.append(sp); mats.append('Mud')
    ties = mesh_of(rbm, pid + '_Ties', rope_mat(pid + '_RopeProc'))
    col = Q.collision([sacks], pid, faces=120)
    baked = []
    for o, nm, tgt, tex in zip(parts, mats, (CFG.get('stris', 24000) * L / 3, 400), (2048, 512)):
        Q.decimate(o, min(1, tgt / Q.tris(o))); Q.uv_unwrap(o, margin=.004, angle=55)
        Q.bake(o, os.path.join(d, 'Textures', f'{pid}_{nm}'), tex, off=(P['seed'] % 31, len(nm) * 7, 0)); baked.append(o)
    baked.append(bake_group([ties], pid, 'Rope', 256, CFG.get('tie_tris', 1500 * L / 3), d, P['seed'])); mats.append('Rope')
    o = Q.join(baked, pid); Ls = Q.lods(o, pid)
    atlas = os.path.join(OUT, '_shared', 'QS_LeafAtlas.png'); os.makedirs(os.path.dirname(atlas), exist_ok=True)
    if not os.path.exists(atlas): Q.leaf_atlas(atlas)
    det = Q.ground_detail(pid + '_Detail_Straw', [tuple(p) for p, *_ in straw], rr, atlas, leaves=0, tufts=int(len(straw) * CFG.get('tpe', 1.0)),
                          h=CFG.get('strawh', .2), tuft_dry=.98, blades=(8, 14))
    info = {'name_zh': P['zh'], 'package': PKG, 'slot': 'A1_QingxiCreek_Cofferdam', 'state': 'worksite',
            'size_m': {'length': L, 'height': round(courses[-1][0] + SH * .62, 2), 'base_width': 1.3}, 'bend_deg': round(math.degrees(ang), 1),
            'orientation': 'runs along X, water held back on -Y', 'materials': mats,
            'texture_resolution_px': {f'{pid}_Sacks_*.png': [2048, 2048], f'{pid}_Rope_*.png': [256, 256]} | ({f'{pid}_Mud_*.png': [512, 512]} if P.get('end') else {})}
    Q.export(d, pid, info, Ls, col, details=[det], blend_dir=os.path.join(OUT, '_blend'))


PIECES = {
    'QR10_Straight': dict(zh='草袋圍堰 直段（3 m、三層、約 0.55 m 高）', seed=10011, L=3.0),
    'QR10_Bend': dict(zh='草袋圍堰 彎段（30°）', seed=10027, L=3.0, ang=math.radians(30)),
    'QR10_End': dict(zh='草袋圍堰 端頭（往下收、一個草袋破了漏泥）', seed=10043, L=2.0, end=True),
}
for pid, P in PIECES.items():
    if not ONLY or pid in ONLY: build(pid, P)
print('QR10 BUILD DONE')
