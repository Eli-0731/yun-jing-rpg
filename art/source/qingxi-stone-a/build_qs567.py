# QS05 bridge-head posts + rails, QS06 low rubble walls, QS07 flower-bed edges (A, Johnnnny0823)
#   docs/execution/2026-12-04/A-150h-stone-and-water.md batch 3. Same stone family as QS01/QS04 (qs_common.work_stone).
#   blender -b --factory-startup -P build_qs567.py -- <kit> <common> <out> [ID ...] [--force] [--cfg=json]
import bpy, sys, os, math, json, random, bmesh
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
        if o.get('keepmat'): continue                            # joint soil/moss backing keeps its own material (baked into the same maps)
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


# ---------------- v002b (PR #174 review 2026-12-14): one granite for QS05-07 = the QS01 creek-boulder stone ----------------
WARM = CFG.get('warm', (1.05, 1.02, .95))                         # v002c review: warm grey with a beige cast (H2/H3), not cold grey


def granite(name, moss=1.0, reach=.12, warm=(1, 1, 1)):
    m = Q.qs01_stone(name, moss=moss, reach=reach, warm=tuple(warm[i] * WARM[i] for i in range(3)))   # v002c: QS01's own material
    orange_lichen(m, CFG.get('olich', 1.0)); return m


def orange_lichen(m, amt):
    """v002c review: orange-yellow crustose lichen spots (H2/H3) - small round patches, mostly on up- and outward-facing stone"""
    if not amt: return
    N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    gm = N.new('ShaderNodeNewGeometry'); sz = N.new('ShaderNodeSeparateXYZ'); L.new(gm.outputs['Normal'], sz.inputs[0])
    face = K.mask(N, L, sz.outputs['Z'], -.5, .3)                                                   # tops and faces, not undersides
    spots = K.mask(N, L, K.nz(N, L, 26, 3, .55), .62, .66)                                           # small crusty patches (v002c: were paint-blob sized)
    clus = K.mask(N, L, K.nz(N, L, 2.2, 3, .5), .42, .6)                                           # patches cluster in places
    fac = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', spots, clus), K.mth(N, L, 'MULTIPLY', face, .7 * amt))
    tone = K.mix(N, L, K.mask(N, L, K.nz(N, L, 30, 2, .5), .4, .6), (.42, .23, .06), (.5, .34, .1))   # orange to ochre within a patch
    c = B.inputs['Base Color'].links[0].from_socket
    L.new(K.mix(N, L, fac, c, tone), B.inputs['Base Color'])


def joint_mat(name):
    return Q.joint_mat(name, CFG.get('jmoss', .75))


def backing(name, size, loc, rr):
    o = K.cut_stone(name, size, joint_mat(name + 'M'), seed=rr.randint(1, 99), chip=0, res=.25); o.location = loc; fix(o); tv(o, .5); o['keepmat'] = 1
    return o


# ---------------- QS05 posts ----------------
def post(pid, P):
    rr = random.Random(P['seed']); mat = granite(pid + '_Proc', moss=CFG.get('moss5', .9))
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
    rr = random.Random(P['seed']); mat = granite(pid + '_Proc', moss=CFG.get('moss5', .9))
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
            if _ == 0: nv = Vector((rr.uniform(-.15, .15), -1, rr.uniform(-.15, .15))).normalized()    # v002c: one flat split face to the front
            else: nv = Vector((rr.uniform(-1, 1), rr.uniform(-1, .3), rr.uniform(-.8, 1))).normalized()  # facing out of the wall face / top / ends
            dd = max((v.co - c).dot(nv) for v in isl) * (1 - rr.uniform(.5, 1) * cut)
            for v in isl:
                k = (v.co - c).dot(nv)
                if k > dd: v.co -= nv * (k - dd)
    bm.to_mesh(o.data); bm.free(); o.data.update()


def stone_bm(bm, tvs, c, d, rr, ex=3.2, val=None):
    """one rubble stone: superellipsoid (ex low = blunt-cornered block, not a pillow) with lumpy faces; c centre, d full size"""
    r = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1); sd = Vector((rr.uniform(0, 99), rr.uniform(0, 99), rr.uniform(0, 99))); k = rr.random() if val is None else val
    for v in r['verts']:
        p = v.co; q = (abs(p.x) ** ex + abs(p.y) ** ex + abs(p.z) ** ex) ** (1 / ex); p = p / q
        p = p * (1 + .035 * K.fb(p + sd, 1.3, 3))
        v.co = Vector((c[0] + p.x * d[0] / 2, c[1] + p.y * d[1] / 2, c[2] + p.z * d[2] / 2)); tvs.append(k)


def dry_rubble(name, L, h, mat, rr, t=.4):
    """dry-laid field-stone wall face (front -Y, x from -L/2): courses of big stones of very different size, small
    chinking stones wedged into the gaps between and above them (review H3: big and small stones mixed)"""
    bm = bmesh.new(); tvs = []; z = 0
    while z < h - .06:
        rh = min(rr.uniform(.13, .3), h - z)
        x = -L / 2 - rr.uniform(0, .2)
        while x < L / 2:
            ln = rr.uniform(.2, .66) if rr.random() < .8 else rr.uniform(.1, .17)
            sh = rh * rr.uniform(.8, 1.02); gap = rr.uniform(.012, .05)
            a, b = max(-L / 2, x), min(L / 2, x + ln)
            if b - a > .06:
                dep = t * rr.uniform(.75, 1.0)
                stone_bm(bm, tvs, ((a + b) / 2, rr.uniform(-.02, .015), z + sh / 2), ((b - a) * 1.06, dep, sh * 1.06), rr, ex=4)
                if rh - sh > .04 and b - a > .14:                  # chinks on top of a short stone
                    cx = a + .03
                    while cx < b - .06:
                        cs = rr.uniform(.05, min(.13, rh - sh + .02)); stone_bm(bm, tvs, (cx + cs * .6, -.06 + rr.uniform(-.01, .02), z + sh + cs * .38), (cs * 1.25, cs * 1.1, cs * .8), rr, ex=2.6); cx += cs * 1.3 + rr.uniform(.01, .05)
            if gap > .03 and x + ln < L / 2 - .05:                 # a chink stone in the vertical joint
                cs = gap * rr.uniform(1.3, 1.8); stone_bm(bm, tvs, (x + ln + gap / 2, -.09, z + rh * rr.uniform(.3, .7)), (cs, cs * 1.2, cs * rr.uniform(.8, 1.3)), rr, ex=2.6)
            x += ln + gap
        z += rh
    o = K.mesh_obj(bm, name, mat); K.set_tv(o, tvs)
    o.location = (0, 0, -.05); fix(o); facet(o, rr, n=CFG.get('facets', 7), cut=CFG.get('cut6', .42)); return o     # v002c review: 2-3 flat faces per stone, broken edges


def rubble_run(name, L, h, mat, rr, t=.4):
    w = dry_rubble(name, L, h - .1, mat, rr, t=t); ztop = max(v.co.z for v in w.data.vertices)
    tops = []; x = -L / 2 + rr.uniform(0, .05)
    while x < L / 2 - .08:                                       # coping: flat, angular slabs laid flat on the wall top (review H3)
        s = min(rr.uniform(.3, .62), L / 2 - x)
        if s < .12: break
        th = rr.uniform(.085, .14)
        r = K.cut_stone(f'{name}_T{len(tops)}', (s - .02, t * rr.uniform(.95, 1.1), th), mat, seed=rr.randint(1, 999), chip=CFG.get('chip6', 1.6), res=.03)
        r.location = (x + s / 2, rr.uniform(-.03, .03), ztop - .03 + th / 2 + rr.uniform(0, .015))
        r.rotation_euler = (rr.uniform(-.05, .05), rr.uniform(-.06, .06), rr.uniform(-.08, .08))
        fix(r); tv(r, rr.random()); tops.append(r); x += s + rr.uniform(.005, .025)
    core = backing(name + '_Core', (L - .04, t * .5, h - .2), (0, .05, (h - .2) / 2 - .05), rr)   # soil + moss hearting seen in the joints
    return [w, core] + tops


def wall(pid, P):
    rr = random.Random(P['seed']); mat = granite(pid + '_Proc', moss=CFG.get('moss6', 1.0), reach=.2)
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
                r = K.rock(f'{pid}_F{i}', (s * 1.3, s, s * .6), mat, seed=rr.randint(1, 999), round_=.1, cuts=9, crack=.4, sub=3)   # v002c: angular fallen stones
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
    """dressed edging: two or three courses of flat-faced rectangular blocks, small chipped arrises, tight joints (review A1/A2)"""
    parts = []; z = -.04; top = h + .0; nc = rr.choice((2, 3)) if CFG.get('courses', 0) == 0 else CFG['courses']
    hs = [rr.uniform(.8, 1.2) for _ in range(nc)]; hs = [(top - z) * v / sum(hs) for v in hs]
    for ci, ch in enumerate(hs):
        x = -L / 2 - (rr.uniform(.05, .18) if ci % 2 else 0)
        while x < L / 2 - .02:
            ln = rr.uniform(.24, .44); a, b = max(-L / 2, x), min(L / 2, x + ln)
            if b - a > .07:
                o = K.cut_stone(f'{name}_B{len(parts)}', (b - a - .012, t * rr.uniform(.92, 1.0), ch - .01), mat, seed=rr.randint(1, 999), chip=CFG.get('chip7', .3), res=.025)
                o.location = ((a + b) / 2, rr.uniform(-.006, .006), z + ch / 2); o.rotation_euler.z = rr.uniform(-.012, .012); fix(o); tv(o, rr.random()); parts.append(o)
            x += ln
        z += ch
    parts.append(backing(name + '_Core', (L - .02, t * .5, h - .02), (0, .03, (h - .02) / 2 - .04), rr))
    return parts


def bed_edge(pid, P):
    rr = random.Random(P['seed']); mat = granite(pid + '_Proc', moss=CFG.get('moss7', .8), reach=.1, warm=(1.1, 1.0, .84))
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
