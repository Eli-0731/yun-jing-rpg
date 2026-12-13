# QS05 bridge-head posts + rails, QS06 low rubble walls, QS07 flower-bed edges (A, Johnnnny0823)
#   docs/execution/2026-12-04/A-150h-stone-and-water.md batch 3. Same stone family as QS01/QS04 (qs_common.work_stone).
#   blender -b --factory-startup -P build_qs567.py -- <kit> <common> <out> [ID ...] [--force] [--cfg=json]
import bpy, sys, os, math, json, random
from mathutils import Vector
AV = sys.argv[sys.argv.index('--') + 1:]
KIT, COM, OUT = AV[:3]; ONLY = [a for a in AV[3:] if not a.startswith('--')]; FORCE = '--force' in AV
CFG = json.loads(next((a[6:] for a in AV if a.startswith('--cfg=')), '{}'))
sys.path.insert(0, KIT); sys.path.insert(0, COM)
import ct_mats as K, qs_common as Q
import look_v2 as V
PKG = 'docs/execution/2026-12-04/A-150h-stone-and-water.md'


def tv(o, v): K.set_tv(o, [v] * len(o.data.vertices))


def fix(o):
    Q.apply_all(o); bpy.ops.object.transform_apply(location=True)


def block(name, size, loc, mat, rr, chip=1.0, taper=0.0, rot=0.0):
    o = K.cut_stone(name, size, mat, seed=rr.randint(1, 999), chip=chip, res=.025)
    if taper:                                                    # narrower at the top (z), keeps the bottom
        zs = [v.co.z for v in o.data.vertices]; z0, z1 = min(zs), max(zs)
        for v in o.data.vertices:
            k = 1 - taper * (v.co.z - z0) / (z1 - z0); v.co.x *= k; v.co.y *= k
        o.data.update()
    o.location = loc; o.rotation_euler.z = rot; Q.apply_all(o); tv(o, rr.random()); return o


def finish(pid, parts, mat, tex, target, info, cols=None, hulls=None, details=(), dsoil=None, socks=()):
    for o in parts:
        o.data.materials.clear(); o.data.materials.append(mat)
    if hulls and cols is None: cols = Q.collision(None, pid, hulls=hulls)      # before the join removes the leg objects
    o = Q.join(parts, pid); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    Q.decimate(o, min(1, target / Q.tris(o))); Q.uv_unwrap(o, margin=.005, angle=50)
    d = os.path.join(OUT, pid)
    seed = sum(map(ord, pid))
    Q.bake(o, os.path.join(d, 'Textures', pid), tex, off=(seed % 37, seed % 29, 0))
    det = list(details)
    if dsoil is not None:
        Q.uv_unwrap(dsoil); Q.bake(dsoil, os.path.join(d, 'Textures', pid + '_Soil'), 512); dsoil.name = f'{pid}_Detail_Soil'; det.append(dsoil)
    Ls = Q.lods(o, pid)
    cl = cols if cols is not None else Q.collision([o], pid, hulls=hulls)
    info['texture_resolution_px'] = {f'{pid}_{s}.png': [tex, tex] for s in ('Albedo', 'Normal', 'ORM', 'MaskURP')}
    if dsoil is not None: info['texture_resolution_px'].update({f'{pid}_Soil_{s}.png': [512, 512] for s in ('Albedo', 'Normal', 'ORM', 'MaskURP')})
    info.setdefault('package', PKG)
    Q.export(d, pid, info, Ls, cl, details=det, sockets=list(socks), blend_dir=os.path.join(OUT, '_blend'))


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.world = bpy.data.worlds.new('W')


def box_col(pid, nm, c, s):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); b = bpy.context.object; b.scale = s; Q.apply_all(b)
    bpy.ops.object.transform_apply(location=True); b.name = f'{pid}_Collision_{nm}'; return b


# ---------------- QS05 posts ----------------
def post(pid, P):
    rr = random.Random(P['seed']); mat = Q.work_stone(pid + '_Proc', moss=CFG.get('moss5', 1.1), reach=.12, lichen=.25)
    h = P.get('h', 1.1); parts = []
    parts.append(block(pid + '_Base', (.58, .58, .16), (0, 0, .08 - .03), mat, rr, chip=.8))
    sh = h - .16 - .06 - .18 + .03
    parts.append(block(pid + '_Shaft', (.45, .45, sh), (0, 0, .13 + sh / 2), mat, rr, chip=P.get('chip', 1.0) * CFG.get('chip5', .35), taper=.1))
    zc = .13 + sh
    parts.append(block(pid + '_Neck', (.37, .37, .07), (0, 0, zc + .03), mat, rr, chip=.4))
    cap = block(pid + '_Cap', (.52, .52, .18), (0, 0, zc + .06 + .09), mat, rr, chip=P.get('chip', 1.0) * 1.3, rot=rr.uniform(-.03, .03))
    if P.get('broken'):                                          # a corner of the cap knocked off
        cut = K.rock(pid + '_Cut', (.34, .3, .3), mat, seed=7, round_=.2, cuts=6, crack=0, sub=3)
        cut.location = (.25, -.24, zc + .06 + .17); Q.apply_all(cut)
        md = cap.modifiers.new('b', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cut; md.solver = 'EXACT'; Q.apply_all(cap)
        bpy.data.objects.remove(cut); tv(cap, .4)
    parts.append(cap)
    top = zc + .06 + .18
    socks = [Q.socket('Socket_RailL', (-.225, 0, 0)), Q.socket('Socket_RailR', (.225, 0, 0))]
    info = {'name_zh': P['zh'], 'slot': 'A1_QingxiVillage_BridgeHeadPost', 'size_m': {'x': .58, 'y': .58, 'z': round(top, 3)},
            'rail_interface': 'rails (QS05_Rail_*) are 1.5 m between post side faces; Socket_RailL/R at the post side faces, ground level'}
    finish(pid, parts, mat, 1024, 3000, info, socks=socks)


def rail(pid, P):
    rr = random.Random(P['seed']); mat = Q.work_stone(pid + '_Proc', moss=CFG.get('moss5', 1.1), reach=.12, lichen=.25)
    L = 1.5; parts = []
    parts.append(block(pid + '_Sill', (L, .2, .16), (0, 0, .05), mat, rr, chip=.9))
    parts.append(block(pid + '_Top', (L, .2, .14), (0, 0, .76), mat, rr, chip=1.1))
    for x in (-.25, .25) if not P.get('three') else (-.42, 0, .42):
        parts.append(block(f'{pid}_Bal{x}', (.13, .13, .57), (x + rr.uniform(-.02, .02), 0, .41), mat, rr, chip=.7))
    info = {'name_zh': P['zh'], 'slot': 'A1_QingxiVillage_BridgeHeadRail', 'size_m': {'x': L, 'y': .2, 'z': .83},
            'fits': 'between two QS05 posts: rail ends at x = ±0.75 touch the post side faces (posts 0.45 wide, centres 1.95 m apart)'}
    cols = [box_col(pid, 'Body', (0, 0, .42), (L, .2, .84))]
    finish(pid, parts, mat, 1024, 2400, info, cols=cols)


# ---------------- QS06 low rubble walls ----------------
def facet(o, rr, n=4, cut=.22):
    """knock flat split faces onto every stone of a rubble mesh: per island, n random planes clip the bulge (angular, less pillow-like)"""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); seen = set()
    for v0 in bm.verts:
        if v0.index in seen: continue
        isl, st = [], [v0]; seen.add(v0.index)
        while st:
            v = st.pop(); isl.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w.index not in seen: seen.add(w.index); st.append(w)
        c = sum((v.co for v in isl), Vector()) / len(isl)
        ext = max((v.co - c).length for v in isl)
        for _ in range(n):
            nv = Vector((rr.uniform(-1, 1), rr.uniform(-1, -.2), rr.uniform(-.6, 1))).normalized()     # facing out of the wall face / top
            dd = max((v.co - c).dot(nv) for v in isl) * (1 - rr.uniform(.4, 1) * cut)
            for v in isl:
                k = (v.co - c).dot(nv)
                if k > dd: v.co -= nv * (k - dd)
    bm.to_mesh(o.data); bm.free(); o.data.update()


def rubble_run(name, L, h, mat, rr, t=.4):
    w = K.rubble_wall(name, L, h - .1, mat, seed=rr.randint(1, 999), t=t, lo=CFG.get('lo6', .22), hi=CFG.get('hi6', .5))
    if CFG.get('facet6', 1): facet(w, rr, n=CFG.get('facets', 7), cut=CFG.get('cut6', .5))
    w.location = (-L / 2, -t / 2, -.05); fix(w)
    tops = []; x = -L / 2 + .1
    while x < L / 2 - .1:
        s = rr.uniform(.24, .4) * CFG.get('top6', 1.3)
        r = K.rock(f'{name}_T{len(tops)}', (s * 1.2, t * rr.uniform(.8, 1.0), s * rr.uniform(.45, .7)), mat, seed=rr.randint(1, 999), round_=CFG.get('round6', .35), cuts=8, crack=.4, sub=3)
        r.location = (x + s * .5, rr.uniform(-.03, .03), h - .1 - .05 + s * .2 + rr.uniform(-.03, .04)); r.rotation_euler.z = rr.uniform(-.2, .2)
        fix(r); tv(r, rr.random()); tops.append(r); x += s * 1.05
    core = K.cut_stone(name + '_Core', (L - .2, t * .45, h - .28), mat, seed=3, chip=0, res=.5)    # hidden hearting so faceted joints don't show daylight
    core.location = (0, 0, (h - .28) / 2 - .04); fix(core); tv(core, .05)
    return [w, core] + tops


def wall(pid, P):
    rr = random.Random(P['seed']); mat = Q.work_stone(pid + '_Proc', moss=CFG.get('moss6', .85), reach=.2, lichen=.3)
    kind = P['kind']; h = P.get('h', .7); parts = []; hulls = None
    if kind in ('straight', 'bend', 'collapsed'):
        parts = rubble_run(pid, 4.0, h, mat, rr)
        if kind == 'collapsed':
            for o in parts:
                for v in o.data.vertices:
                    w = o.matrix_world @ v.co; k = max(0, 1 - abs(w.x + .3) / 1.3)
                    if w.z > .12: v.co.z = .12 + (v.co.z - .12) * (1 - .8 * k)
                o.data.update()
            for i in range(9):
                s = rr.uniform(.18, .34)
                r = K.rock(f'{pid}_F{i}', (s * 1.2, s, s * .7), mat, seed=rr.randint(1, 999), round_=.7, cuts=6, crack=.4, sub=3)
                r.location = (rr.uniform(-1.4, .8), -rr.uniform(.35, 1.1), s * .25); r.rotation_euler = (rr.uniform(-.4, .4), rr.uniform(-.4, .4), rr.uniform(0, 6))
                Q.apply_all(r); tv(r, rr.random()); parts.append(r)
        if kind == 'bend':
            for o in parts: Q.bend_obj(o, P['ang'], 4.0)
    elif kind == 'corner':                                       # L: leg A along +X, leg B along +Y, outer corner at origin
        a = rubble_run(pid + 'A', 2.0, h, mat, rr); b = rubble_run(pid + 'B', 1.6, h, mat, rr)
        for o in a: o.location = (1.0, .2, 0); Q.apply_all(o); bpy.ops.object.transform_apply(location=True)
        for o in b: o.rotation_euler.z = math.pi / 2; o.location = (.2, 1.2, 0); Q.apply_all(o); bpy.ops.object.transform_apply(location=True)
        parts = a + b; hulls = [a, b]
    elif kind == 'end':
        parts = rubble_run(pid, 2.0, h, mat, rr)
        for o in parts:                                          # end at +X steps down
            for v in o.data.vertices:
                w = o.matrix_world @ v.co; k = max(0, (w.x - .3) / .7)
                if w.z > .2: v.co.z = .2 + (v.co.z - .2) * (1 - .35 * k)
            o.data.update()
    info = {'name_zh': P['zh'], 'slot': 'A1_QingxiVillage_LowRubbleWall', 'height_m': h, 'thickness_m': .4,
            'kind': kind, 'bend_deg': round(math.degrees(P.get('ang', 0)), 1), 'joins': 'straight/bend/collapsed: ends at x = -2 and the far end; corner legs end at x = 2.2 and y = 2.2'}
    finish(pid, parts, mat, 2048 if kind != 'end' else 1024, 9000 if kind != 'end' else 5000, info, hulls=hulls)


# ---------------- QS07 flower-bed edges ----------------
def edge_run(name, L, mat, rr, h=.35, t=.2):
    w = K.rubble_wall(name, L, h + .04, mat, seed=rr.randint(1, 999), t=t, lo=CFG.get('lo7', .06), hi=CFG.get('hi7', .11))
    w.location = (-L / 2, -t / 2, -.04); fix(w); return [w]


def bed_edge(pid, P):
    rr = random.Random(P['seed']); mat = Q.work_stone(pid + '_Proc', moss=CFG.get('moss7', .9), reach=.08, lichen=.2)
    kind = P['kind']; hulls = None
    if kind == 'straight':
        parts = edge_run(pid, 2.0, mat, rr); soil = Q.soil_block(pid + '_Soil', -1, 1, .1, .7, .29, rr)
    elif kind == 'end':
        parts = edge_run(pid, 1.0, mat, rr)
        parts.append(block(pid + '_EndPost', (.24, .24, .42), (.5 + .06, 0, .19), mat, rr, chip=.9))
        soil = Q.soil_block(pid + '_Soil', -.5, .44, .1, .7, .29, rr)
    else:                                                        # corner: outer corner at origin, legs 1 m along +X and +Y, soil inside
        a = edge_run(pid + 'A', 1.0, mat, rr); b = edge_run(pid + 'B', .8, mat, rr)
        for o in a: o.location = (.5, .1, 0); bpy.ops.object.select_all(action='DESELECT'); Q.sel(o); bpy.ops.object.transform_apply(location=True)
        for o in b: o.rotation_euler.z = math.pi / 2; o.location = (.1, .6, 0); Q.apply_all(o); bpy.ops.object.transform_apply(location=True)
        parts = a + b; hulls = [a, b]; soil = Q.soil_block(pid + '_Soil', .2, 1.0, .2, 1.0, .29, rr)
    soil.data.materials.append(Q.soil_mat(pid + '_SoilProc'))
    info = {'name_zh': P['zh'], 'slot': 'A1_QingxiVillage_FlowerBedEdge', 'height_m': .35, 'thickness_m': .2, 'kind': kind,
            'soil': f'{pid}_Detail_Soil: dark soil fill on the +Y (inside) side, top z ≈ 0.29, own 512 textures'}
    finish(pid, parts, mat, 1024, 3000, info, hulls=hulls, dsoil=soil)


PIECES = {
    'QS05_Post_A': (post, dict(zh='橋頭石柱 完整 A', seed=501)),
    'QS05_Post_B': (post, dict(zh='橋頭石柱 完整 B（石面紋不同）', seed=509)),
    'QS05_Post_Chipped': (post, dict(zh='橋頭石柱 崩角（柱頭缺一角）', seed=521, broken=True, chip=1.6)),
    'QS05_Post_Short': (post, dict(zh='橋頭石柱 矮柱（0.75 m）', seed=523, h=.75)),
    'QS05_Rail_A': (rail, dict(zh='橋頭石欄杆 1.5 m（兩根小柱）', seed=541)),
    'QS05_Rail_B': (rail, dict(zh='橋頭石欄杆 1.5 m（三根小柱）', seed=547, three=True)),
    'QS06_Straight_A': (wall, dict(zh='低亂石牆 直段 A（0.7 m）', seed=601, kind='straight', h=.7)),
    'QS06_Straight_B': (wall, dict(zh='低亂石牆 直段 B（0.6 m）', seed=613, kind='straight', h=.6)),
    'QS06_Straight_C': (wall, dict(zh='低亂石牆 直段 C（0.8 m）', seed=617, kind='straight', h=.8)),
    'QS06_Bend30_L': (wall, dict(zh='低亂石牆 彎 30°（往左）', seed=631, kind='bend', ang=math.radians(30))),
    'QS06_Bend30_R': (wall, dict(zh='低亂石牆 彎 30°（往右）', seed=641, kind='bend', ang=-math.radians(30))),
    'QS06_Corner': (wall, dict(zh='低亂石牆 直角轉角', seed=653, kind='corner')),
    'QS06_End': (wall, dict(zh='低亂石牆 收尾（往端部降低）', seed=661, kind='end')),
    'QS06_Collapsed': (wall, dict(zh='低亂石牆 倒塌段（中間塌、石頭滾到路邊）', seed=673, kind='collapsed')),
    'QS07_Straight_A': (bed_edge, dict(zh='花圃矮石邊 直段 A', seed=701, kind='straight')),
    'QS07_Straight_B': (bed_edge, dict(zh='花圃矮石邊 直段 B', seed=709, kind='straight')),
    'QS07_Straight_C': (bed_edge, dict(zh='花圃矮石邊 直段 C', seed=719, kind='straight')),
    'QS07_Corner_A': (bed_edge, dict(zh='花圃矮石邊 轉角 A', seed=727, kind='corner')),
    'QS07_Corner_B': (bed_edge, dict(zh='花圃矮石邊 轉角 B', seed=733, kind='corner')),
    'QS07_End': (bed_edge, dict(zh='花圃矮石邊 收尾（端部方石）', seed=743, kind='end')),
}

for pid, (fn, P) in PIECES.items():
    if ONLY and pid not in ONLY: continue
    if os.path.exists(os.path.join(OUT, pid, f'{pid}_{Q.VER}.fbx')) and not FORCE: print('SKIP', pid); continue
    reset(); fn(pid, P)
print('QS567 BUILD DONE')
