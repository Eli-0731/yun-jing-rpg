# A2 村外官道 GD33 酒罈堆（工作包 2026-12-21 B，joshsu54）。
#   v002：照放大重畫的參考圖（art/references/GD33/hi）重做，形體和材質在 jar_photo.py（木頭用 tack_photo.py 的方木函數、投影用 photo_proj.py）。
#   原點：外框底部中心、z = 0；正面 −Y。
#   blender -b -P art/source/a2-road-b/gd_jars.py -- look=<資料夾> tag=r1 [clay|low] [parts=jars,caps] [samples=24] [shots=a,b]
#   blender -b -P art/source/a2-road-b/gd_jars.py -- build
import bpy, bmesh, collections, os, sys, math, time
import numpy as np
from mathutils import Matrix, Vector as V
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'kit')]
import qy_common as Q
import clay_sdf as C
import photo_proj as PP
import scan_mats as SM
import prop_parts as D
import cart_photo as CP
import tack_photo as T
import jar_photo as J
from qy_common import K, arg, AV
SID, VER = 'GD33_WineJars', arg('ver', 'v002'); Q.clear(); only = arg('parts'); on = lambda n: not only or n in only.split(',')
low = 'low' in AV; hi, lo, STRAND = [], [], []; t0 = time.time()
co = lambda x: (lambda a: (x.data.vertices.foreach_get('co', a), a.reshape(-1, 3))[1])(np.empty(len(x.data.vertices) * 3, np.float32))


def yarns(name, items, mat, seed=5):
    """一根一根散開的草絲：三角柱，整根取繩子貼圖上的一點。"""
    r = np.random.default_rng(seed); X, fs, ax, sid = [], [], [], []
    for it in items:
        k = len(sid) // (3 * len(it)) + 1; sid += [k] * (3 * len(it)); n, m = len(X), len(it); q = [np.array(a, float) for a, _ in it]; ro = r.uniform(0, 2)
        for i, (_, w) in enumerate(it):
            d = q[min(i + 1, m - 1)] - q[max(i - 1, 0)]; d /= np.linalg.norm(d); u = np.cross(d, (.3, 1., .1)); u /= np.linalg.norm(u); v = np.cross(d, u)
            for t in (0, 2.094, 4.189): ax.append((u * math.cos(t + ro) + v * math.sin(t + ro)) * w); X.append(q[i] + ax[-1])
        fs += [(n + 3 * i + k_, n + 3 * i + (k_ + 1) % 3, n + 3 * i + 3 + (k_ + 1) % 3, n + 3 * i + 3 + k_) for i in range(m - 1) for k_ in range(3)] + [(n + 3 * m - 3, n + 3 * m - 2, n + 3 * m - 1)]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(a) for a in X], [], fs); me.materials.append(mat); me.attributes.new('ax', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.array(ax, np.float32).ravel()); me.attributes.new('sid', 'INT', 'POINT').data.foreach_set('value', np.array(sid, np.int32)); b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); me.polygons.foreach_set('use_smooth', [True] * len(fs))
    me.uv_layers.new(name='GUV').data.foreach_set('uv', [q for it in items for t in [(r.random(), r.random() * .2)] for _ in range((len(it) - 1) * 12 + 3) for q in t]); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def ropes(mat):
    o = []
    for k, (p, r) in J.rope_paths().items():
        n = k.rstrip('0123456789AB'); kind = n[:4]; p = p + p[:1] if kind in ('Ring', 'Knot') else p; x = SM.cord('GD33_Rope' + (kind if n[-1] != 'S' else 'Small'), p, r, mat, 6 if r > .006 else 4 if k[0] == 'T' else 5, {'R': .030, 'K': .0095, 'T': .0125}[k[0]] * (1 if n[4] != 'S' or k[0] == 'T' else .55)); u = x.data.uv_layers['GUV'].data; a = np.empty(len(u) * 2, np.float32); u.foreach_get('uv', a); a = a.reshape(-1, 2); a[:, 1] *= CP.RR / r; u.foreach_set('uv', a.ravel()); o.append(x)
    return o + [yarns('GD33_RopeFray', J.frays(), mat)]


# ---------- 材質 ----------
G = J.GAIN; MJ = {k: J.img_mat('GD_Jar' + k, J.png(k, 'rgb'), G['jar'], (.36, .93), .7, .0010, mask=J.png(k, 'g')) for k in ('L', 'R', 'T', 'S', 'E1', 'E2') if on('jars')}; MP = J.img_mat('GD_JarP', J.png('P', 'rgb'), G['pot'], (.9, .93), .8, .0010, tint='dk'); MD = J.img_mat('GD_JarClay', J.png('P', 'rgb'), G['clay'], (.9, .94), .8, .0010)
MC = {k: J.img_mat('GD_Mud' + k, J.png('k' + k, 'cap'), G['mud'], (.9, .95), .9, .0014, top=J.png('mud', 'rgb'), gamma=1.22) for k in 'LRT'}; ML = {k: J.img_mat('GD_Leaf' + k, J.png('k' + k, 'rgb'), G['leaf'], (.9, .88), .8, .0010, tint='dk', gamma=1.10) for k in 'LRT'}
VS = J.wslots(); WOOD = PP.node_mat('GD_JarWood', VS, J.CACHE, tuple(f'w{i}' for i in range(len(VS))), gain=G['wood'], rough=(.74, .97), bump=.6, dist=.0011); ROPE = CP.rope_mat(G['rope'], 'GD_JarRope', 1.05)
for h_ in ((True, False) if not low else (False,)):
    o = hi if h_ else lo
    if on('jars'):
        for k in ('L', 'R', 'T'): o += J.jar(k, h_, MJ[k], MD, 64)
        for k in ('E1', 'E2'): o += J.jar(k, h_, MJ[k], MD, 48)
        o += J.jar('S', h_, MJ['S'], MD, 32, .0008); o += J.pot(h_, MP, 32)
    if on('caps'):
        for k in 'LRTS': o += J.cap(k, h_, MC['T' if k == 'S' else k], 40 if k != 'S' else 24)
    if on('leaves'):
        for k in 'LRTS': o += J.leaf(k, h_, ML['T' if k == 'S' else k])
    if on('bench'): o += J.bench(h_, WOOD, VS)
if on('ropes'): STRAND += ropes(ROPE)
A = np.concatenate([co(x) for x in lo + STRAND]); cnt = {}
for x in lo + STRAND: k = x.name.split('.')[0]; cnt[k] = cnt.get(k, 0) + Q.tris(x)
S3 = A.max(0) - A.min(0); OFF = np.array(((A[:, 0].max() + A[:, 0].min()) / 2, (A[:, 1].max() + A[:, 1].min()) / 2, A[:, 2].min())); print('GD SIZE', SID, S3.round(3), A.min(0).round(3), A.max(0).round(3), 'LOW', sum(cnt.values()), cnt, 'HI', sum(len(x.data.polygons) for x in hi), round(time.time() - t0), 's', flush=True)
look = arg('look')
if look:
    os.makedirs(look, exist_ok=True); tag = arg('tag', 'r1'); [bpy.data.objects.remove(x) for x in (hi if low else lo)]
    if low or 'clay' in AV: Q.clay()
    Q.stage(wall=False, samples=int(arg('samples', 24)), sun=tuple(map(float, arg('sun', '46,10,-32').split(',')))); only = arg('shots'); D_ = 12.; px = lambda s, w: 36 * D_ * s / w; up = D_ * math.tan(math.radians(3.5)); f0, s0, b0 = (-.003, 0, .704), (0, -.12, .701), (0, 0, .704)
    SH = [('front', (f0[0], -D_, f0[2] + up), f0, px(686, 1536), (1536, 1024)), ('side', (D_, s0[1], s0[2] + up), s0, 36 * D_ * 990 / 1536, (1024, 1536)), ('back', (0, D_, b0[2] + up), b0, px(686, 1536), (1536, 1024)), ('ref34', (-1.9, -3.0, 1.9), (.03, -.08, .62), 50, (1300, 1080)), ('right34', (2.1, -2.6, 1.7), (.08, -.12, .60), 50, (1300, 1080)), ('back34', (-1.9, 2.9, 1.8), (0, -.05, .62), 50, (1300, 1080)),
          ('topT', (-.145 + .15, -2.2, 1.55), (-.145, 0, 1.28), 110, (1400, 1050)), ('leafL', (-.70, -1.9, 1.05), (-.43, -.1, .78), 100, (1400, 1100)), ('knotR', (.35, -1.6, 1.0), (.15, -.2, .74), 105, (1200, 1200)), ('empties', (.75, -2.1, .75), (.47, -.40, .24), 90, (1400, 900)), ('small', (.9, -1.3, .75), (.52, -.03, .43), 95, (1300, 1000)), ('benchl', (-1.5, -1.5, .55), (-.55, -.1, .20), 60, (1400, 1000)), ('under', (-.9, -1.5, .10), (-.1, 0, .25), 45, (1400, 800)), ('top', (-.1, -.9, 3.0), (-.05, -.12, .7), 60, (1400, 1100)), ('gap', (-.15, -1.6, .95), (-.15, -.05, .84), 90, (1400, 900)), ('end', (2.3, -.5, .9), (.75, -.02, .25), 70, (1200, 1100))]
    for n, a, b, l, r_ in SH:
        if (n in only.split(',')) if only else n in ('front', 'side', 'back', 'ref34'): Q.shoot(os.path.join(look, f'{SID}_{n}_{tag}.png'), a, b, l, r_)


# ---------- 烘焙、輸出 ----------
def view_share(objs, blockers, n=36):
    """每一片朝外看出去，有多少方向沒被擋住（只算比水平低 17 度以上的方向，玩家看得到的）。拿來決定貼圖給多大。"""
    from mathutils.bvhtree import BVHTree
    X, P, k = [], [], 0
    for x in blockers: c = co(x); X += [tuple(q) for q in c]; P += [tuple(k + v for v in p.vertices) for p in x.data.polygons]; k += len(c)
    B = BVHTree.FromPolygons([V(q) for q in X], P); g = np.arange(n * 2) + .5; ph, th = np.arccos(1 - g / n), np.pi * (1 + 5 ** .5) * g; D_ = [V(q) for q in np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1).tolist()]; o = []
    for x in objs:
        r = np.zeros(len(x.data.polygons))
        for i, p in enumerate(x.data.polygons): c, m = p.center + p.normal * .0015, p.normal; h = [d for d in D_ if d.dot(m) > .05]; r[i] = sum(d.z > -.30 and B.ray_cast(c, d, 1.2)[0] is None for d in h) / max(1, len(h))
        o.append(r)
    return o
if 'build' in AV:
    [x.data.transform(Matrix.Translation(V(tuple(-OFF)))) for x in hi + lo + STRAND]; bpy.context.view_layer.update(); FR = [x for x in STRAND if x.name == 'GD33_RopeFray']; RO = [x for x in STRAND if x not in FR]
    group = lambda x: 'Jar' if x.name[:4] in ('Body', 'Foot', 'Base', 'PotP') else 'Cover' if x.name[:3] in ('Cap', 'Lea') else 'Wood'
    for x, r in zip(lo, view_share(lo, lo + RO)):                                        # 看不太到的那幾面（葉子裡層、罈底、板子底下）貼圖縮小，省下來的給看得到的
        dn = np.empty(len(r), np.float32); at = x.data.attributes['dn'].data; at.foreach_get('value', dn); ar = np.array([p.area for p in x.data.polygons]); f = {q: float(np.clip(math.sqrt((r * ar)[dn == q].sum() / ar[dn == q].sum() / .42), .30, 1.)) for q in np.unique(dn)}; at.foreach_set('value', np.array([.15 if p.normal.z < -.9 and p.center.z < .006 else f[q] for q, p in zip(dn, x.data.polygons)], np.float32)); print('SHARE', x.name, {round(float(q), 2): round(w, 2) for q, w in f.items()}, flush=True)
    KR = 1.5; sr_hi = CP.rope_swatch(ROPE, KR); sr = sr_hi.copy(); sr.data = sr_hi.data.copy(); bpy.context.scene.collection.objects.link(sr); g = sr.data.uv_layers['GUV']; g.name = 'NUV'; a = np.empty(len(g.data) * 2, np.float32); g.data.foreach_get('uv', a); a = a.reshape(-1, 2) * (2 * math.pi * CP.RR * KR, KR); g.data.foreach_set('uv', a.ravel().astype(np.float32))      # 一段拉直的繩子，所有草繩共用
    sr.data.attributes.new('gk', 'INT', 'FACE').data.foreach_set('value', [1] * len(sr.data.polygons)); sr.data.attributes.new('dn', 'FLOAT', 'FACE').data.foreach_set('value', [1.] * len(sr.data.polygons))
    names = D.tag_parts([*lo, *STRAND, sr]); grid = lambda k: V((2. * (int(k) % 8), 2. * (int(k) // 8), 0)); GN = ('Wood', 'Jar', 'Cover'); HI = {g: [x for x in hi if group(x) == g] for g in GN}; LO = {g: [x for x in lo if group(x) == g] for g in GN}; HI['Cover'].append(sr_hi); LO['Cover'].append(sr); LO = {g: Q.join(v, 'GD33_' + g) for g, v in LO.items()}
    for x in LO.values(): u = x.data.uv_layers.new(name='UVMap'); x.data.uv_layers.active = u; u.active_render = True
    def unwrap(o):
        """照格子攤平的整片直接用（NUV，公尺）；端面、碎面自動攤；最後照看得到多少縮放。"""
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
    EX = {'Body': .0065, 'Foot': .006, 'Base': .006, 'PotP': .0055, 'CapL': .011, 'CapR': .011, 'CapT': .011, 'CapS': .004, 'Leaf': .009, 'Peg': .006, 'Boar': .007}; ext = lambda n: EX.get(n[:4], EX.get(n[:3], .009 if n != 'RopeSwatch' else .0055)) if n != 'LeafS' else .004
    def reach(H_, ids):
        """每種零件從多遠開始往回打：泥封、葉子的低模跟高模差得多，要遠一點。"""
        g = collections.defaultdict(set); [g[ext(names[j])].add(j) for j in ids]; return [([x for x in H_ if names.index(x.name.split('.')[0]) in j], j, e) for e, j in sorted(g.items())]
    def bake(objs, base, size, **k):
        o = objs[0]; g = next(q for q, x in LO.items() if x == o); H_ = HI[g]; [setattr(x, 'hide_render', x != o) for x in LO.values()]; X0 = co(o).copy(); c = np.empty(len(X0), np.float32); o.data.attributes['cid'].data.foreach_get('value', c); sh = np.array([grid(round(q)) for q in c], np.float32); st = {'apart': False}
        def pre(typ):                                                                    # 顏色、法線、粗糙度：每種零件拉開兩公尺再烘；接觸陰影要擺在一起烘
            w = typ != 'AO'
            if w == st['apart']: return
            st['apart'] = w; o.data.vertices.foreach_set('co', (X0 + sh * w).ravel()); o.data.update(); [setattr(x, 'location', grid(names.index(x.name.split('.')[0])) * w) for x in H_]; bpy.context.view_layer.update()
        m = C.bake_hi(H_, o, base, size, ext=.0065, unwrap=unwrap, pre=pre, sets=reach(H_, {round(float(q)) for q in np.unique(c)})); pre('AO'); [setattr(x, 'hide_render', False) for x in LO.values()]; return m
    Q.bake_atlas = bake; Q.tri_ngons = lambda objs: None; Q.apply_mods = lambda objs: None; Q.flatten = lambda objs, n: objs[0]
    def uvm(x): u = x.data.uv_layers.get('UVMap') or x.data.uv_layers.new(name='UVMap'); x.data.uv_layers.active = u; return u.data
    def swatch(target):
        """繩子樣本攤成的長方形，排進貼圖以後只有旋轉、縮放、平移：回傳 (繞一圈 0–1, 沿繩公尺) → 貼圖座標。"""
        t = target.data; a = np.zeros(len(t.polygons), np.int32); t.attributes['sw'].data.foreach_get('value', a); l = np.array([i for p in t.polygons if a[p.index] > 0 for i in p.loop_indices]); g = lambda n: (lambda q: (t.uv_layers[n].data.foreach_get('uv', q), q.reshape(-1, 2)[l])[1])(np.empty(len(t.loops) * 2, np.float32)); N_ = g('NUV'); M = np.linalg.lstsq(np.c_[N_, np.ones(len(N_))], g('UVMap'), rcond=None)[0]; w, h = N_.max(0); print('SWATCH', N_.max(0).round(3), '對不齊', float(np.abs(np.c_[N_, np.ones(len(N_))] @ M - g('UVMap')).max()), flush=True)
        return lambda u, y: np.c_[np.asarray(u) * w, np.clip(np.asarray(y) * KR, 0, h), np.ones(len(u))] @ M
    def lay_rope(so, target):                                                            # 每一節繩子照自己在繩上的位置，到樣本上取同一段；花紋每 per 公尺重複一次
        u = uvm(so); G = so.data.uv_layers['GUV'].data; g = np.empty(len(G) * 2, np.float32); G.foreach_get('uv', g); g = g.reshape(-1, 2).astype(float); y0 = np.repeat(np.minimum.reduceat(g[:, 1], np.arange(0, len(g), 4)), 4); u.foreach_set('uv', swatch(target)(g[:, 0], y0 % ROPE['per'] + g[:, 1] - y0).ravel().astype(np.float32))
    def lay_fray(so, target):                                                            # 草絲：整根取繩子樣本上的一點，挑中間偏亮的（股縫裡的暗色會變黑刺、最亮的會變白牙籤）
        im = PP.read(os.path.join(Q.REPO, 'art', 'exports', Q.KITDIR, SID, 'Textures', SID + '_Cover_Albedo.png')); H_, W2 = im.shape[:2]; rr = np.random.default_rng(4); f = swatch(target); s = np.empty(len(so.data.vertices), np.int32); so.data.attributes['sid'].data.foreach_get('value', s); pick = {}
        for k in np.unique(s): c = f(rr.uniform(.05, .95, 9), rr.uniform(.02, .3, 9)); v = [float(im[min(H_ - 1, int((1 - q[1]) * H_)), min(W2 - 1, int(q[0] * W2))].sum()) for q in c]; pick[int(k)] = c[np.argsort(v)[::-1][2 + rr.integers(3)]]
        l = np.empty(len(so.data.loops), np.int32); so.data.loops.foreach_get('vertex_index', l); uvm(so).foreach_set('uv', np.array([pick[int(k)] for k in s[l]], np.float32).ravel())
    ZS = .98                                                                             # 工作包上限高 1.4 公尺：烘好以後整件等比縮一點點
    def clean(g):
        for o in g.values():
            o.data.transform(Matrix.Scale(ZS, 4))
            b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[v for v in b.verts if v.co.z < -1], context='VERTS'); b.to_mesh(o.data); b.free()
            for n in ('GUV', 'NUV'):
                if o.data.uv_layers.get(n): o.data.uv_layers.remove(o.data.uv_layers[n])
            for n in ('sw', 'ck', 'cj', 'gk', 'dn'):
                if n in o.data.attributes: o.data.attributes.remove(o.data.attributes[n])
    KEEP = {1: (lambda k: k % 5 < 3, 1.35), 2: (lambda k: k % 4 == 0, 2.1)}
    def lod_pre(o, k):                                                                   # 草絲：整根抽掉、留下的加粗，不去壓它（壓了會變碎片）
        ok, f = KEEP[k]; b = bmesh.new(); b.from_mesh(o.data); I, A_ = b.verts.layers.int['sid'], b.verts.layers.float_vector['ax']; bmesh.ops.delete(b, geom=[v for v in b.verts if v[I] and not ok(v[I])], context='VERTS')
        for v in b.verts:
            if v[I]: v.co += v[A_] * (f - 1)
        b.to_mesh(o.data); b.free(); D.lod_by_part(o, k, names, RD)
    lods0 = Q.lods
    def lods(o, *a, **k):
        r = lods0(o, *a, **k)
        for x in r.values(): [x.data.attributes.remove(x.data.attributes[n]) for n in ('ax', 'sid') if n in x.data.attributes]
        return r
    Q.lods = lods
    RD = {n: (.50, .18) for n in names} | {n: (.55, .24) for n in names if n[:4] in ('Body', 'Leaf')} | {n: (.5, .2) for n in names if n[:3] == 'Cap'} | {n: (.6, .3) for n in names if n[:3] in ('Leg', 'Rai', 'Cro', 'Run', 'Bra')} | {n: (.55, .25) for n in names if n[:3] in ('Boa', 'Peg')} | {'GD33_RopeFray': (1, 1), 'GD33_RopeRing': (.5, .26), 'GD33_RopeTail': (.5, .24), 'GD33_RopeKnot': (.45, .16), 'GD33_RopeSmall': (.45, .16)}
    f_ = lambda a: tuple(float(q) * ZS for q in np.array(a) - OFF); cols = [(f_((-.787, -.267, OFF[2])), f_((.767, .267, .344))), (f_((-.712, -.305, .344)), f_((.405, .272, .915))), (f_((-.425, -.285, .8265)), f_((.136, .290, 1.425))), (f_((.158, -.614, OFF[2])), f_((.803, -.250, .320))), (f_((.375, -.200, .339)), f_((.700, .156, .548)))]
    info = dict(name_zh='村外官道 酒罈堆 GD33', work_pack='docs/execution/2026-12-21/B-102h-josh.md', placement='⑥ 小客棧旁（擺放由核心組做）', note='矮長凳上疊三個封泥大酒罈（兩下一上），旁邊一個小封泥罈、一個沒上釉的小罐；兩個空罈倒放在右前方。深褐流釉、下半露胎；黃泥封口、乾葉蓋、草繩打結。', reference='art/references/GD33/（Codex image_gen 出的三視圖和放大圖 hi/；選用與理由見 prompt.txt）',
                method='罈身照放大參考圖量輪廓轉出來，四面的圖攤平接成一整圈當顏色和高低（art/source/a2-road-b/gd_jars.py＋jar_photo.py）；泥封、葉子照拿掉繩子的局部圖攤平，葉緣一片一片照圖剪；木頭投影同一批圖；烘到低模；草繩共用一段樣本貼圖', double_sided='葉子有厚度，不需要雙面', origin_note='原點＝外框底部中心、z = 0 在最低點；正面朝 Blender −Y（Unity −Z）')
    RP = Q.join(RO, 'GD33_RopeAll'); top = (-.147, .001, 1.4245)
    d, L, cl = Q.run_build(SID, VER, [(g, [LO[g]], 2048) for g in GN], 2048, info, cols, [('Socket_Top', f_(top))], ratios=((1, .98), (2, .98)), strands=[(RP, 'Cover', lay_rope), (FR[0], 'Cover', lay_fray)], lod_pre=lod_pre, post=clean)
    for g in GN: [bpy.data.objects.remove(x) for x in HI[g]]
    Q.validate(d, SID, VER, {'size': tuple(float(q) * ZS for q in S3), 'materials': 3, 'ctol': .10, 'tol': .03})
