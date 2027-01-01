"""parts_bake.py：「少數幾種零件＋很多複本」的烘焙和遠景流程（GD21 馬棚 v003 用；GD20 小客棧的 gd_inn.py 裡是同一套的前一版）。
每種零件只做一次高模和低模；低模攤平、烘好貼圖之後，再照每個位置的矩陣或變形函數擺出去，所以重複的零件共用同一塊貼圖。
part()＝登記一種零件；look_all()＝試拍用的全部複本；run()＝烘焙、三級 LOD、輸出。"""
import bpy, bmesh, collections, math, time
import numpy as np
from mathutils import Matrix, Vector as V
import qy_common as Q, clay_sdf as C, prop_parts as D, inn_photo as I
import cart_photo as CP

REG = []; T0 = time.time()
def lap(s): print('T', s, round(time.time() - T0, 1), flush=True)
def part(g, name, fn, copies=(), lod=None, dn=1., ext=None, rd=None, ao=True, first=True, cut=None, flip=(), need=(True, False), only=None, full=False, occ=True):
    """g＝貼圖組；fn(hi)→物件；copies＝其他位置（4×4 矩陣，或「座標→座標」的函數）；first＝零件自己也算一個位置，False＝只當底稿，成品只擺 copies；
    cut＝{第幾個複本: [(點, 法線)…]}（照平面切掉）；lod(k)→遠景自己的簡單版；dn＝貼圖要多細；ext＝從多遠往回打；rd＝(LOD1, LOD2) 留多少面；ao＝False：接觸陰影不烘（攤平的草束）；occ＝False：不把影子烘到別人身上（散草束：鏡射的那一邊沒有它，會多一塊暗的）；full＝貼圖大小不因為自己那個位置被擋住就縮（別的複本看得到）。"""
    assert name not in [q['n'] for q in REG], name; r = dict(g=g, n=name, hi=None, lo=None, c=list(copies), lod=lod, dn=dn, ext=ext, rd=rd, ao=ao, first=first, cut=cut or {}, flip=set(flip), full=full, occ=occ)
    for h in need:
        if h and only and only != g: continue                                             # 分組烘：別組只要低模（當遮擋）
        o = fn(h); o.name = o.data.name = name; r['hi' if h else 'lo'] = o
    REG.append(r); return r
def co(x): a = np.empty(len(x.data.vertices) * 3, np.float32); x.data.vertices.foreach_get('co', a); return a.reshape(-1, 3)
def put_co(me, X): me.vertices.foreach_set('co', np.asarray(X, np.float32).ravel()); me.update()
def bisect(me, planes):
    b = bmesh.new(); b.from_mesh(me)
    for p, n in planes: bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=p, plane_no=n, clear_outer=True)
    b.to_mesh(me); b.free()
def move(o, m, flip=False):
    """把一個零件（自己的網格）擺到位：矩陣或函數；左右相反的矩陣要把面翻回來。"""
    if callable(m): X = co(o); Y = m(X); put_co(o.data, Y); flip != bool(getattr(m, 'mirror', False)) and o.data.flip_normals()
    else: m = np.array(m, float); o.data.transform(Matrix(m.tolist())); (np.linalg.det(m[:3, :3]) < 0) != flip and o.data.flip_normals()
    return o
def every(r, k):
    """這種零件的全部位置（真的複本，不是實例）。"""
    o = r[k]; out = [o] if r['first'] else []
    for i, m in enumerate(r['c']): q = bpy.data.objects.new(r['n'], o.data.copy()); bpy.context.scene.collection.objects.link(q); move(q, m, i in r['flip']); r['cut'].get(i) and bisect(q.data, r['cut'][i]); out.append(q)
    if not r['first']: o.hide_render = True; o.location = (0, 0, -50)
    return out
def share(objs, blockers, n=36):
    """每個零件朝外看出去，有多少方向沒被擋住（只算玩家看得到的方向）；看不太到的，貼圖給小一點。"""
    from mathutils.bvhtree import BVHTree
    X, P, k = [], [], 0
    for x in blockers: c = co(x); X.append(c); P += [tuple(k + v for v in p.vertices) for p in x.data.polygons]; k += len(c)
    T_ = BVHTree.FromPolygons(np.concatenate(X).tolist(), P); g = np.arange(n * 2) + .5; ph, th = np.arccos(1 - g / n), np.pi * (1 + 5 ** .5) * g; D_ = [V(q) for q in np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1).tolist()]; o = []; rs = np.random.default_rng(1)
    for x in objs:
        ps = x.data.polygons; a = np.array([p.area for p in ps]); idx = rs.choice(len(ps), 60, p=a / a.sum(), replace=False) if (a > 0).sum() > 60 else range(len(ps)); q = w = 0.
        for i in idx: p = ps[int(i)]; c, m = p.center + p.normal * .003, p.normal; h = [d for d in D_ if d.dot(m) > .05]; q += p.area * sum(d.z > -.80 and T_.ray_cast(c, d, 2.5)[0] is None for d in h) / max(1, len(h)); w += p.area
        o.append(q / max(w, 1e-9))
    return o
def loops(x, n): q = np.empty(len(x.data.loops) * 2, np.float32); x.data.uv_layers[n].data.foreach_get('uv', q); return q.reshape(-1, 2)
def uvm(x): u = x.data.uv_layers.get('UVMap') or x.data.uv_layers.new(name='UVMap'); x.data.uv_layers.active = u; return u.data
def tris(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)


def unwrap(o):
    """照格子攤平的整片直接用（NUV，公尺）；端面、碎面自動攤；最後照 dn（看得到多少）縮放。"""
    me = o.data; b = bmesh.from_edit_mesh(me); G = b.faces.layers.int['gk']; [f.select_set(f[G] == 0) for f in b.faces]; bmesh.update_edit_mesh(me)
    if any(f.select for f in b.faces): bpy.ops.uv.smart_project(angle_limit=math.radians(72), island_margin=.002, area_weight=.7, scale_to_bounds=False)
    b = bmesh.from_edit_mesh(me); G, N_, U_ = b.faces.layers.int['gk'], b.loops.layers.uv['NUV'], b.loops.layers.uv['UVMap']
    for f in b.faces:
        f.select_set(True)
        if f[G]:
            for l in f.loops: l[U_].uv = l[N_].uv
    bmesh.update_edit_mesh(me); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); b = bmesh.from_edit_mesh(me); DN, U_ = b.faces.layers.float['dn'], b.loops.layers.uv['UVMap']
    for f in b.faces:
        for l in f.loops: l[U_].uv = l[U_].uv * f[DN]
    bmesh.update_edit_mesh(me)
PACK = dict(shape_method='CONCAVE', rotate=True, rotate_method='AXIS_ALIGNED', margin_method='SCALED', margin=.002)


def run(SID, VER, groups, info, colliders, sockets, ropes, rope, spec, only=None, vis=(.42, .32), rk=1.5):
    """groups＝[(組, 貼圖大小)]；ropes＝(全部繩子, 哪一組)；rope＝繩子材質；spec＝validate 的條件。"""
    BY = {r['n']: r for r in REG}; GN = [g for g, _ in groups]; GR = ropes[1]
    ALL = [(r, q) for r in REG for q in every(r, 'lo')[1 if r['first'] else 0:]]; OCA, OCC = [q for _, q in ALL], [q for r, q in ALL if r['occ']]; [setattr(q, 'hide_render', True) for r, q in ALL if not r['occ']]; bpy.context.view_layer.update(); lap('copies')
    bb = np.concatenate([co(x) for x in [r['lo'] for r in REG if r['first']] + OCA + ropes[0]]); OFF = V((-(bb[:, 0].min() + bb[:, 0].max()) / 2, -(bb[:, 1].min() + bb[:, 1].max()) / 2, 0)); print('OFF', tuple(round(v, 4) for v in OFF), '外框', (bb.max(0) - bb.min(0)).round(3), bb[:, 2].min().round(4), flush=True)      # 最後整座移到外框正中間
    colliders = [tuple(tuple(V(q) + OFF) for q in c) for c in colliders]; sockets = [(n, tuple(V(p) + OFF)) for n, p in sockets]
    for r, w in zip(REG, share([r['lo'] for r in REG], [r['lo'] for r in REG if r['first']] + OCA)):
        at = r['lo'].data.attributes['dn'].data; dn = np.empty(len(at), np.float32); at.foreach_get('value', dn); f = r['dn'] * (float(np.clip(math.sqrt(w / vis[0]), vis[1], 1.)) if r['first'] and not r['full'] else 1.); at.foreach_set('value', dn * f); r['sh'] = w
    print('SHARE', {r['n']: round(r['sh'], 2) for r in REG if r['sh'] < .3 and r['first']}, flush=True)
    sr_hi = CP.rope_swatch(rope, rk, at=(-.4, 0, -3)); sr = sr_hi.copy(); sr.data = sr_hi.data.copy(); bpy.context.scene.collection.objects.link(sr); g = sr.data.uv_layers['GUV']; g.name = 'NUV'; a = np.empty(len(g.data) * 2, np.float32); g.data.foreach_get('uv', a); a = a.reshape(-1, 2) * (2 * math.pi * CP.RR * rk, rk); g.data.foreach_set('uv', a.ravel().astype(np.float32)); I.flag(sr)
    names = D.tag_parts([*(r['lo'] for r in REG), *ropes[0], sr]); idx = {n: i for i, n in enumerate(names)}; grid = lambda k: V((12. * (int(k) % 16), 10. * (int(k) // 16), 0))
    HI = {g: [r['hi'] for r in REG if r['g'] == g and r['hi']] for g in GN}; LO = {g: [r['lo'] for r in REG if r['g'] == g] for g in GN}; HI[GR].append(sr_hi); LO[GR].append(sr)
    for v in (HI, LO):                                                                    # 只當底稿的零件（草束）先收回原點，烘的時候才對得上
        for x in [x for q in v.values() for x in q]: x.location = (0, 0, 0); x.hide_render = False
    LO = {g: Q.join(v, SID[:4] + '_' + g) for g, v in LO.items()}
    for x in LO.values(): u = x.data.uv_layers.get('UVMap') or x.data.uv_layers.new(name='UVMap'); x.data.uv_layers.active = u; u.active_render = True
    ext = lambda n: .0055 if n == 'RopeSwatch' else (BY[n]['ext'] or .011); flat = {idx[r['n']] for r in REG if not r['ao']}
    def reach(H_, ids):
        g = collections.defaultdict(set); [g[ext(names[j])].add(j) for j in ids]; return [([x for x in H_ if idx[x.name.split('.')[0]] in j], j, e) for e, j in sorted(g.items())]
    def bake(objs, base, size, **k):
        o = objs[0]; g = next(q for q, x in LO.items() if x == o); H_ = HI[g]; oth = [x for x in LO.values() if x != o] + OCC; [setattr(x, 'hide_render', True) for x in oth]; X0 = co(o).copy(); c = np.empty(len(X0), np.float32); o.data.attributes['cid'].data.foreach_get('value', c); c = np.rint(c).astype(int); sh = np.array([grid(q) for q in c], np.float32); fl = np.isin(c, list(flat))[:, None]; st = {'apart': None}
        def pre(typ):                                                                    # 顏色、法線、粗糙度：每種零件拉開再烘；接觸陰影要擺回原位，連複本一起擋（攤平的底稿一直拉開）
            w = typ != 'AO'
            if w == st['apart']: return
            st['apart'] = w; m = (fl | w) * 1.; put_co(o.data, X0 + sh * m); [setattr(x, 'location', grid(idx[x.name.split('.')[0]]) * (1. if w or idx[x.name.split('.')[0]] in flat else 0.)) for x in H_]; [setattr(x, 'hide_render', w) for x in oth]; bpy.context.view_layer.update()
        m = C.bake_hi(H_, o, base, size, ext=.012, unwrap=unwrap, pre=pre, sets=reach(H_, set(np.unique(c).tolist())), ao_sets=True, pack=PACK); put_co(o.data, X0); [setattr(x, 'location', (0, 0, 0)) for x in H_]; return m
    Q.bake_atlas = bake; Q.tri_ngons = lambda objs: None; Q.apply_mods = lambda objs: None; Q.flatten = lambda objs, n: objs[0]
    def lay_rope(so, target):
        """每一節繩子照自己在繩上的位置，到樣本上取同一段。"""
        t = target.data; a = np.zeros(len(t.polygons), np.int32); t.attributes['sw'].data.foreach_get('value', a); l = np.array([i for p in t.polygons if a[p.index] > 0 for i in p.loop_indices]); N_, U_ = loops(target, 'NUV')[l], loops(target, 'UVMap')[l]; M = np.linalg.lstsq(np.c_[N_, np.ones(len(N_))], U_, rcond=None)[0]; w, h = N_.max(0); print('SWATCH', N_.max(0).round(3), '對不齊', float(np.abs(np.c_[N_, np.ones(len(N_))] @ M - U_).max()), flush=True)
        g = loops(so, 'GUV').astype(float); y0 = np.repeat(np.minimum.reduceat(g[:, 1], np.arange(0, len(g), 4)), 4); y = y0 % rope['per'] + g[:, 1] - y0; uvm(so).foreach_set('uv', (np.c_[g[:, 0] * w, np.clip(y * rk, 0, h), np.ones(len(g))] @ M).ravel().astype(np.float32))
    def tidy(x): [x.data.uv_layers.remove(x.data.uv_layers[n]) for n in [u.name for u in x.data.uv_layers] if n != 'UVMap']; [x.data.attributes.remove(x.data.attributes[n]) for n in ('sw', 'ck', 'cj', 'gk', 'dn') if n in x.data.attributes]
    def pieces(o):
        """合在一起的一組拆回一個一個零件（貼圖座標已經排好）。"""
        me = o.data; a = np.empty(len(me.vertices), np.float32); me.attributes['cid'].data.foreach_get('value', a); a = np.rint(a).astype(int); out = {}
        for c in np.unique(a):
            if names[c] == 'RopeSwatch': continue
            p = o.copy(); p.data = me.copy(); p.name = p.data.name = 'pc_' + names[c]; bpy.context.scene.collection.objects.link(p); b = bmesh.new(); b.from_mesh(p.data); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.verts[i] for i in np.flatnonzero(a != c)], context='VERTS'); b.to_mesh(p.data); b.free(); out[names[c]] = p
        return out
    def simpler(p, n, k):
        """第 k 級遠景：有自己簡單版的（貼圖座標照攤平的位置換算）用簡單版，其他減面；留 0＝這一級不要。"""
        r = BY.get(n)
        if r and r['lod']:
            q = r['lod'](k)
            if q is None: return None
            N0, U0, N1 = loops(p, 'NUV'), loops(p, 'UVMap'), loops(q, 'NUV'); M = np.linalg.lstsq(np.c_[N0, np.ones(len(N0))], U0, rcond=None)[0]; uvm(q).foreach_set('uv', (np.c_[N1, np.ones(len(N1))] @ M).ravel().astype(np.float32)); q.data.materials.clear(); q.data.materials.append(p.data.materials[0]); Q.set_attr(q, 'cid', [float(idx[n])] * len(q.data.vertices)); return q
        t = ((r and r['rd']) or ((.5, .15) if r is None else (.5, .2)))[k - 1]
        if t <= 0: return None
        q = p.copy(); q.data = p.data.copy(); bpy.context.scene.collection.objects.link(q); t < 1 and Q.decimate(q, t); return q
    def spread(P, k):
        """每種零件擺到每個位置，合成一個網格。遠景時，複本多的可以只擺一部分（複本函數上的 .lod＝到第幾級為止還要）。"""
        out = []
        for n, p in P.items():
            if p is None: continue
            r = BY.get(n); base = p.data
            for i, m in enumerate(r['c'] if r else ()):
                if getattr(m, 'lod', 9) < k: continue
                q = bpy.data.objects.new(n, base.copy()); bpy.context.scene.collection.objects.link(q); move(q, m, i in r['flip']); r['cut'].get(i) and bisect(q.data, r['cut'][i]); out.append(q)
            if r is None or r['first']: out.append(p)
        out = [q for q in out if len(q.data.polygons)]; [tidy(q) for q in out]; return Q.join(out, 'sp') if len(out) > 1 else out[0]
    LODM = {1: {}, 2: {}}
    def post(gobj):
        for g in GN:
            o = gobj[g]; P = pieces(o); S_ = {k: {n: simpler(p, n, k) for n, p in P.items()} for k in (1, 2)}
            for k in (1, 2): LODM[k][g] = spread(S_[k], k)
            j = spread(P, 0); [q.data.transform(Matrix.Translation(OFF)) for q in (j, LODM[1][g], LODM[2][g])]; old = o.data; o.data = j.data; bpy.data.objects.remove(j); bpy.data.meshes.remove(old); print('SPREAD', g, tris(o), [tris(LODM[k][g]) for k in (1, 2)], flush=True); lap(g)
    def lod_pre(o, k): j = Q.join([LODM[k][g] for g in GN], 'lodtmp'); old = o.data; o.data = j.data; bpy.data.objects.remove(j); bpy.data.meshes.remove(old)
    RP = Q.join(ropes[0], SID[:4] + '_RopeAll') if not only else None
    d, L, cl = Q.run_build(SID, VER, [(g, [LO[g]], s) for g, s in groups], 2048, info, colliders, sockets, ratios=((1, .98), (2, .98)), strands=[(RP, GR, lay_rope)], lod_pre=lod_pre, post=post)
    [bpy.data.objects.remove(x) for v in HI.values() for x in v]; Q.validate(d, SID, VER, spec); lap('all')
