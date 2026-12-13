# QS02 roadside moss boulders (A, Johnnnny0823) - docs/execution/2026-12-04/A-150h-stone-and-water.md batch 1.
#   6 stones 0.8-2.0 m, buried a third, thick moss cap with broken edge (stone shows 30-40 %), lichen rosettes, ring of leaf litter + grass
#   at the foot in <ID>_Detail_Ground (can be switched off on low tier). Grey roadside granite (dry, no waterline).
#   blender -b --factory-startup -P build_qs02.py -- <kit dir> <common dir> <out dir> [ID ...] [--force] [--cfg=json]
import bpy, sys, os, math, json, random
from mathutils import Vector
AV = sys.argv[sys.argv.index('--') + 1:]
KIT, COM, OUT = AV[:3]; ONLY = [a for a in AV[3:] if not a.startswith('--')]; FORCE = '--force' in AV
CFG = json.loads(next((a[6:] for a in AV if a.startswith('--cfg=')), '{}'))
sys.path.insert(0, KIT); sys.path.insert(0, COM)
import ct_mats as K, qs_common as Q
import look_v2 as V

COLS = CFG.get('cols', ((.052, .052, .048), (.16, .155, .145)))
MOSS_COL = ((.020, .028, .008), (.080, .092, .030))
# id, zh, L, W, visible H, bury, seed, round_, cuts, moss, reach
STONES = [
    ('QS02_A', '路邊大苔石 一（寬，苔帽厚）', 2.0, 1.4, .95, .45, 211, .22, 10, 1.55, .25),
    ('QS02_B', '路邊大苔石 二（高斜切）', 1.5, 1.1, 1.05, .45, 223, .18, 11, 1.4, .20),
    ('QS02_C', '路邊大苔石 三（扁臥）', 1.8, 1.25, .62, .32, 239, .25, 9, 1.6, .30),
    ('QS02_D', '路邊苔石 四（中，尖背）', 1.15, .9, .72, .32, 251, .15, 10, 1.45, .22),
    ('QS02_E', '路邊苔石 五（小圓）', .85, .75, .48, .24, 263, .35, 8, 1.5, .28),
    ('QS02_F', '路邊苔石 六（小，崩一角）', .95, .7, .55, .26, 277, .12, 12, 1.35, .18),
]


def roadside_stone(name, moss, reach):
    m = K.stone(name, COLS, speck=.11, moss=0, streak=.5, grain=100)
    K.mossify(m, CFG.get('mossk', .75) * moss, reach=reach, lichen=CFG.get('lichen', .35), col=MOSS_COL)
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    oz = K.obj_z(N, L); src = B.inputs['Base Color'].links[0].from_socket
    # soil splash at the foot (rain splashes mud up 0-12 cm above ground)
    spl = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', oz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 7, 5, .6), .06)), .02, .13)), .7)
    L.new(K.mix(N, L, spl, src, (.075, .058, .04)), B.inputs['Base Color'])
    return m


def build(spec):
    sid, zh, l, w, h, bury, seed, rd, cuts, moss, reach = spec
    d = os.path.join(OUT, sid)
    if os.path.exists(os.path.join(d, f'{sid}_{Q.VER}.fbx')) and not FORCE: print('SKIP', sid); return
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.world = bpy.data.worlds.new('W')
    m = roadside_stone(sid + '_Proc', moss, reach)
    full = h + bury
    o = K.rock(sid, (l, w, full), m, seed=seed, round_=rd, cuts=cuts, crack=1.0, sub=6)
    zs = [v.co.z for v in o.data.vertices]; z0, z1 = min(zs), max(zs); sz = full / (z1 - z0)
    for v in o.data.vertices:
        v.co.z = (v.co.z - z0) * sz - bury
        if v.co.z < 0: k = 1 - .12 * v.co.z / bury; v.co.x *= k; v.co.y *= k
    o.data.update()
    tex = 2048 if h > .9 else 1024
    target = 6000 if tex == 2048 else 3200
    Q.decimate(o, min(1, target / Q.tris(o))); Q.uv_unwrap(o)
    Q.bake(o, os.path.join(d, 'Textures', sid), tex, off=(seed * 3.1 % 37, seed * 1.7 % 41, 0))
    L = Q.lods(o, sid)
    col = Q.collision([o], sid)
    # ground ring for litter: points on the soil line around the stone
    rr = random.Random(seed)
    ring = []
    for i in range(48):
        a = i / 48 * 6.283; dvec = Vector((math.cos(a), math.sin(a), 0))
        r = max((Vector((v.co.x, v.co.y, 0)).dot(dvec) for v in o.data.vertices if abs(v.co.z) < .05), default=l / 2)
        ring.append((dvec.x * (r + .04), dvec.y * (r + .04), 0))
    atlas = os.path.join(OUT, '_shared', 'QS_LeafAtlas.png'); os.makedirs(os.path.dirname(atlas), exist_ok=True); Q.leaf_atlas(atlas)
    det = Q.ground_detail(f'{sid}_Detail_Ground', ring, rr, atlas, leaves=int(CFG.get('litter', 2.2) * (30 + 30 * l)), tufts=int(CFG.get('litter', 2.2) * (3 + 3 * l)))
    info = {'name_zh': zh, 'package': 'docs/execution/2026-12-04/A-150h-stone-and-water.md', 'slot': 'A1_QingxiVillage_RoadsideMossStone', 'minTier': 'standard',
            'size_m': {'x': round(o.dimensions.x, 3), 'y': round(o.dimensions.y, 3), 'above_ground': round(h, 3), 'below_ground': bury},
            'texture_resolution_px': {f'{sid}_{s}.png': [tex, tex] for s in ('Albedo', 'Normal', 'ORM', 'MaskURP')},
            'detail_texture': '../_shared/QS_LeafAtlas.png (512, sRGB, alpha unused; vertex colour Tint rgb = leaf tint, a = wind weight)'}
    Q.export(d, sid, info, L, col, details=[det], blend_dir=os.path.join(OUT, '_blend'))


for s in STONES:
    if not ONLY or s[0] in ONLY: build(s)
print('QS02 BUILD DONE')
