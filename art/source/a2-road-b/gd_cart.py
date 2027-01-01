# A2 村外官道（工作包 2026-12-21 B，joshsu54）：GD35 板車貨物 v002。
#   貨堆、布邊、皺摺從放大重畫的參考圖量出來、顏色用同一批圖投影（cart_photo.py、photo_proj.py）；繩子照表面拉緊，貼圖共用一段放大的繩子樣本。
#   原點：外框底部中心、z = 0（放在板車車板上）；正面 −Y。
#   blender -b -P art/source/a2-road-b/gd_cart.py -- look=<資料夾> tag=r1 [clay] [samples=24] [shots=a,b] [cart] [h=.005]
#   blender -b -P art/source/a2-road-b/gd_cart.py -- build
import bpy, bmesh, os, sys, math, random
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'kit')]
import qy_common as Q
import clay_sdf as C
import cart_photo as CP
import photo_proj as PP
import prop_parts as D
import scan_mats as SM
from qy_common import K, arg, AV
SID = 'GD35_CartLoad'; VER = arg('ver', 'v002'); Q.clear(); R = random.Random(35); V = Vector
hi = CP.make_load(float(arg('h', .0032))); paths = CP.rope_paths(hi); ROPE = CP.rope_mat((.84, .85, .92)); PER = ROPE['per']
ropes = [SM.cord('GD35_' + ('Rope' if 'Rope' in k else k.rstrip('01')), p, CP.RR * (.95 if k == 'Knot' else 1.), ROPE, 8, {'R': .0225, 'W': .0225, 'K': .0125, 'T': .016}[k[0]]) for k, p in paths.items()]


def wisps(name, items, mat, blunt=False):
    """線頭、散開的繩尾：每根是細長的三角柱，中間彎一下；blunt＝尾端是平的（一撮麻絲），不然收成尖的。items＝[(起點, 中點, 尾端, 半徑)]。"""
    co, fs = [], []; tri = lambda n: [(n + i, n + (i + 1) % 3, n + 3 + (i + 1) % 3, n + 3 + i) for i in range(3)]
    for a, b, c, r in items:
        a, b, c = V(a), V(b), V(c); d = (c - a).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); n = len(co)
        for p, k in ((a, 1.), (b, .9), (c, .62))[:3 if blunt else 2]: co += [p + (u * math.cos(t) + w * math.sin(t)) * r * k for t in (0, 2.094, 4.189)]
        fs += tri(n)
        if blunt: fs += tri(n + 3) + [(n + 6, n + 7, n + 8)]
        else: co.append(c); fs += [(n + 3 + i, n + 3 + (i + 1) % 3, n + 6) for i in range(3)]
    me = bpy.data.meshes.new(name); me.from_pydata(co, [], fs); me.materials.append(mat); me.polygons.foreach_set('use_smooth', [True] * len(fs)); me.uv_layers.new(name='GUV').data.foreach_set('uv', [q for k in range(len(items)) for t in [(R.random(), R.random())] for _ in range(27 if blunt else 21) for q in t]); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


tas = []
for k in ('Tail0', 'Tail1'):                                                             # 繩尾散開的麻絲
    e, d = paths[k][-1], (paths[k][-1] - paths[k][-2]).normalized()
    for q_ in range(42):                                                                 # 三股各散成一撮，尾端往外翻、長短不齊
        a, m = R.uniform(0, 6.283), math.sqrt((q_ + .5) / 42); q = V((abs(math.cos(a)) * .75 + .12, math.sin(a), 0)) * CP.RR * m * .95; g_ = math.radians(round(math.degrees(a) / 72) * 72 + R.gauss(0, 9)); L = R.uniform(.040, .064); s = V((abs(math.cos(g_)) * .6 + .1, math.sin(g_), 0)) * CP.RR * m * R.uniform(.55, 1.15); tas.append((e + q * .8 - d * .014, e + q + d * L * .45 + s * .62, e + q + d * L + s * .95, R.uniform(.0026, .0040)))
from mathutils.bvhtree import BVHTree
BV = BVHTree.FromObject(hi, bpy.context.evaluated_depsgraph_get()); fray = []
for f, K_, ax, sg, m, n in (('front', CP.KF, 0, 1, 1.20, 62), ('back', CP.KB, 0, -1, 1.20, 62), ('side', CP.KR, 1, 1, .56, 30), ('left', CP.KL, 1, -1, .56, 30)):       # 布邊脫出來的線：起點取圖上那條布邊
    a = PP.read(os.path.join(CP.REF, 'GD35', 'hi', f + '_bare.png')); low = CP.hem_mask(a, PP.inside(a))[1]
    for i in range(n):
        u = (i + R.random()) / n * m - m / 2; px = int(K_[1] + sg * u * K_[0]); row = low[max(0, min(a.shape[1] - 1, px))]
        if row <= 0: continue
        z = (K_[3] - row) / K_[2] + R.uniform(.004, .010); d = {'front': V((0, 1, 0)), 'back': V((0, -1, 0)), 'side': V((-1, 0, 0)), 'left': V((1, 0, 0))}[f]; o = (V((u, 0, z)) if ax == 0 else V((0, u, z))) - d * 2; h_ = BV.ray_cast(o, d)
        if h_[0] is None: continue
        L = R.uniform(.012, .026); t = V((-d.y, d.x, 0)); p = h_[0] - d * .0006; q = p + V((0, 0, -L * .55)) - d * .0025 + t * R.gauss(0, .003); fray.append((p, q, q + V((0, 0, -L * .45)) + d * R.uniform(-.002, .003) + t * R.gauss(0, .006), R.uniform(.0009, .0015)))
RED = bpy.data.materials.new('GD_Fray'); RED.use_nodes = True; b_ = next(n for n in RED.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b_.inputs['Base Color'].default_value = (.30, .055, .045, 1); b_.inputs['Roughness'].default_value = .95
TAS = wisps('GD35_TailFray', tas, ROPE, True); FRAY = wisps('GD35_Fray', fray, RED); ALL = [hi, *ropes, TAS, FRAY]
co = np.concatenate([np.array([v.co for v in o.data.vertices]) for o in ALL]); lo_, hi_ = co.min(0), co.max(0); off = np.array([(lo_[0] + hi_[0]) / 2, (lo_[1] + hi_[1]) / 2, lo_[2]], np.float32); S3 = hi_ - lo_
for o in ALL: o.data.transform(__import__('mathutils').Matrix.Translation(V([-float(q) for q in off]))); o.data.update()
nt = hi.data.materials[0].node_tree
for n in list(nt.nodes):                                                                 # 整件挪到原點以後，貼圖投影的座標要補回去
    if n.type == 'VECT_MATH' and n.operation == 'DOT_PRODUCT' and n.inputs[0].is_linked and n.inputs[0].links[0].from_node.type == 'NEW_GEOMETRY': PP.shift(nt, n, off)
bpy.context.view_layer.update(); mid = np.array([v.co.y for v in hi.data.vertices if .28 < v.co.z + off[2] < .40]) + off[1]; print('GD SIZE', SID, S3.round(3), 'OFF', off.round(3), '欄杆那一段寬', mid.min().round(3), mid.max().round(3), 'TRI', {o.name: Q.tris(o) for o in ALL[1:]}, flush=True)

look = arg('look')
if look:
    os.makedirs(look, exist_ok=True); tag = arg('tag', 'r1')
    if 'cart' in AV:                                                                     # 放上 VG05 板車看合不合（不是交付內容）
        old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, '..', '..', 'exports', 'yard-roadside-c', 'VG05_v001.glb'))
        for o in set(bpy.data.objects) - old:
            if o.name.startswith('UCX') or 'LOD1' in o.name or 'LOD2' in o.name: o.hide_render = True
            if o.parent is None: o.location += V((-.325, 0, -.54))
    if 'clay' in AV: Q.clay()
    Q.stage(wall=False, samples=int(arg('samples', 24)), sun=tuple(map(float, arg('sun', '46,10,-32').split(',')))); only = arg('shots'); m = float(S3[2]) / 2; B = float(S3[0]); D_ = B * 9; w = 36 * D_ / (B * 1.06); rs = (1100, 760)
    SH = [('tvfront', (0, -D_, m), (0, 0, m), w, rs), ('tvside', (D_, 0, m), (0, 0, m), w, rs), ('tvback', (0, D_, m), (0, 0, m), w, rs), ('tvleft', (-D_, 0, m), (0, 0, m), w, rs), ('tvtop', (0, -.02, D_), (0, 0, 0), w, rs), ('ref34', (1.35, -2.1, 1.35), (0, 0, .36), 46, (1100, 900)), ('ref34l', (-1.35, -2.1, 1.35), (0, 0, .36), 46, (1100, 900)), ('back34', (-1.35, 2.1, 1.35), (0, 0, .36), 46, (1100, 900)),
          ('knot', (1.45, -.10, .62), (.60, .10, .34), 52, (1100, 900)), ('patch', (-.62, -1.25, .95), (-.28, -.2, .52), 50, (1100, 900)), ('hem', (.35, -1.15, .55), (.10, -.2, .30), 52, (1100, 900)), ('corner', (1.15, -.95, .85), (.52, -.2, .45), 52, (1100, 900))]
    for n, a, b, l, r_ in SH:
        if (n in only.split(',')) if only else n in ('tvfront', 'tvside', 'tvback', 'ref34'): Q.shoot(os.path.join(look, f'{SID}_{n}_{tag}.png'), a, b, l, r_)

if 'build' in AV:
    ZC = CP.ZW - float(off[2]); lo = C.low(hi, int(arg('tris', 15000)), 'lo_all', sm=2); bm = bmesh.new(); bm.from_mesh(lo.data); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=(0, 0, ZC), plane_no=(0, 0, 1)); bmesh.ops.triangulate(bm, faces=bm.faces[:]); parts = []
    for nm, up in (('GD35_Cloth', True), ('GD35_Sack', False)):                           # 從腰繩底下分成兩半：上面紅布一套貼圖、下面麻袋和繩子一套；接縫藏在繩子後面
        b = bm.copy(); bmesh.ops.delete(b, geom=[f for f in b.faces if (f.calc_center_median().z > ZC) != up], context='FACES'); me = bpy.data.meshes.new(nm); b.to_mesh(me); b.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); o = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(o); parts.append(o)
    bm.free(); bpy.data.objects.remove(lo); up_, dn = parts; sw_hi = CP.rope_swatch(ROPE); sw = sw_hi.copy(); sw.data = sw_hi.data.copy(); bpy.context.scene.collection.objects.link(sw); dn.data.attributes.new('sw', 'INT', 'FACE'); sw.data.uv_layers['GUV'].name = 'UVMap'
    for o in parts: [o.data.uv_layers.remove(u) for u in list(o.data.uv_layers)]; o.data.uv_layers.new(name='UVMap')                                                                         # 兩邊同一個座標層，合併後才不會烘到別層去
    dn = Q.join([dn, sw], 'GD35_Sack')
    names = D.tag_parts([up_, *ropes, TAS, FRAY]); j = float(names.index('GD35_Cloth')); Q.set_attr(dn, 'cid', [j] * len(dn.data.vertices)); hid = {'Cloth': dn, 'Sack': up_}
    def bake(objs, base, size, **k):
        g = base.rsplit('_', 1)[-1]; hid[g].hide_render = True; objs[0].hide_render = False; m = C.bake_hi([hi] + ([sw_hi] if g == 'Sack' else []), objs[0], base, size, ext=.012); hid[g].hide_render = False; return m
    Q.bake_atlas = bake; Q.tri_ngons = lambda objs: None; Q.apply_mods = lambda objs: None; Q.flatten = lambda objs, n: objs[0]
    def spot(so, target, red):
        """線頭整根取一個點的顏色：紅線取布邊往上一點、麻絲取繩子樣本，各試幾個點挑亮的（溝裡、影子裡的顏色會變成黑刺）。"""
        me, tm = so.data, target.data; tm.calc_loop_triangles(); ul = tm.uv_layers.active.data; a = np.zeros(len(tm.polygons), np.int32); tm.attributes['sw'].data.foreach_get('value', a); su = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap'); me.uv_layers.active = su; pol = [p for p in tm.polygons if (a[p.index] == 0) == red]; T = BVHTree.FromPolygons([v.co for v in tm.vertices], [tuple(p.vertices) for p in pol]) if red else None; rr = random.Random(3); per, np_ = (7, 6) if red else (9, 7)
        im = PP.read(os.path.join(Q.REPO, 'art', 'exports', Q.KITDIR, SID, 'Textures', SID + '_Sack_Albedo.png')); H, W = im.shape[:2]
        def cand(g):
            p = pol[T.find_nearest(me.vertices[g].co + V((rr.gauss(0, .006), rr.gauss(0, .006), rr.uniform(.010, .034))))[2]] if red else rr.choice(pol); w = [rr.random() + .2 for _ in p.loop_indices]; s = sum(w); uv = sum((ul[l].uv * (k / s) for l, k in zip(p.loop_indices, w)), V((0, 0))); c = im[min(H - 1, int((1 - uv.y) * H)), min(W - 1, int(uv.x * W))]; return (float(c[0] - 1.4 * c[1]) * 2 + float(c[0]) if red else float(c.sum())), uv
        for g in range(0, len(me.vertices), per):
            uv = sorted((cand(g) for _ in range(9)), key=lambda q: -q[0])[rr.randrange(3)][1]
            for pl in me.polygons[g // per * np_:g // per * np_ + np_]:
                for l in pl.loop_indices: su.data[l].uv = uv
    def clean(g):
        o = g['Sack']; b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[v for v in b.verts if v.co.z < -1], context='VERTS'); b.to_mesh(o.data); b.free()
        for o in g.values():
            for n in ('GUV',):
                if o.data.uv_layers.get(n): o.data.uv_layers.remove(o.data.uv_layers[n])
            for n in ('sw', 'ck', 'cj'):
                if n in o.data.attributes: o.data.attributes.remove(o.data.attributes[n])
    lods0 = Q.lods
    def lods(o, *a, **k):                                                                # 上下兩半沿著腰繩底下焊回一個殼：不然影子裡會漏出一條光，遠景減面也會裂開
        me = o.data; b = bmesh.new(); b.from_mesh(me); L = b.verts.layers.float['cid']; vs = [v for v in b.verts if round(v[L]) == round(j) and abs(v.co.z - ZC) < 2e-4]; n = len(b.verts); bmesh.ops.remove_doubles(b, verts=vs, dist=3e-5); print('WELD', len(vs), n - len(b.verts), '開口邊', sum(e.is_boundary for e in b.edges if round(e.verts[0][L]) == round(j)), flush=True); b.to_mesh(me); b.free(); me.update(); return lods0(o, *a, **k)
    Q.lods = lods
    RP = Q.join(list(ropes), 'GD35_RopeAll'); RP.data.uv_layers.get('UVMap') or RP.data.uv_layers.new(name='UVMap'); RP.data.uv_layers.active = RP.data.uv_layers['UVMap']
    info = dict(name_zh='村外官道 板車上的貨 GD35', work_pack='docs/execution/2026-12-21/B-102h-josh.md', placement='① 起點，VG05 板車上（原點放在車板面上）（擺放由核心組做）', note='六個麻袋排三排，上面蓋一塊洗舊的紅布，角上折成一片，布邊扯破脫線、有破洞和兩塊補丁；兩直一橫的粗麻繩勒緊，右端打一個繩結、兩條散開的繩尾。底寬照 VG05 板車車斗。', reference='art/references/GD35/（Codex image_gen 出的三視圖和放大圖 hi/；選用與理由見 prompt.txt）',
                method='體素雕刻高模（art/source/a2-road-b/gd_cart.py＋cart_photo.py＋kit/clay_sdf.py），輪廓、布邊、皺摺、補丁照放大參考圖量；顏色用同一批自己出的圖投影（photo_proj.py）烘到低模；繩子照表面拉緊、共用一段樣本貼圖', double_sided='不需要雙面', origin_note='原點＝外框底部中心、z = 0 在最低點；正面朝 Blender −Y（Unity −Z）')
    f_ = lambda a: tuple(float(q) for q in np.array(a) - off); cols = [(f_((-.605, -.285, float(off[2]))), f_((.605, .285, .35))), (f_((-.61, -.30, .35)), f_((.61, .30, .77)))]
    d, L, cl = Q.run_build(SID, VER, [('Cloth', [up_], 2048), ('Sack', [dn], 2048)], 2048, info, cols, [], ratios=((1, .98), (2, .98)), strands=[(RP, 'Sack', lambda s, t: CP.rope_uv(s, t, PER)), (TAS, 'Sack', lambda s, t: spot(s, t, False)), (FRAY, 'Sack', lambda s, t: spot(s, t, True))], lod_pre=lambda o, k: D.lod_by_part(o, k, names, {'GD35_Cloth': (.50, .16), 'GD35_Rope': (.50, .25), 'GD35_Waist': (.50, .25), 'GD35_Knot': (.55, .25), 'GD35_Tail': (.5, .3), 'GD35_TailFray': (.45, 0), 'GD35_Fray': (.30, 0)}), post=clean)
    for o in (hi, sw_hi): bpy.data.objects.remove(o)
    Q.validate(d, SID, VER, {'size': tuple(float(q) for q in S3), 'materials': 2, 'ctol': .08, 'tol': .03})
