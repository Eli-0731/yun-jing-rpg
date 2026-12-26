# A2 → Unity 匯出（12/26）。每種原型一份網格（幾個精細度）＋座標表；材質底色用 Cycles EMIT 烘到頂點色；有 UV 圖的材質另外烘成一張處理過的貼圖
#   python bl.py <log> -b ../a2-plan/scene/v21/A2_scene.blend -P ../a2-plan/unity/a2x.py -- 群組,群組
import bpy, bmesh, sys, os, json, struct, math, time, numpy as np
UD = 'D:/chengtian/4-素材與快取/a2-plan/unity/'; OUT = UD + 'out/'; TEX = UD + 'tex/'; os.makedirs(OUT, exist_ok=True); os.makedirs(TEX, exist_ok=True)
sc = bpy.context.scene; D = bpy.data; T0 = time.time(); RG = np.random.default_rng(5)
def log(*a): print('AX %.1f' % (time.time() - T0), *a, flush=True)
WORK = D.scenes.new('A2X'); WORK.render.engine = 'CYCLES'; WORK.cycles.samples = 1; WORK.cycles.use_denoising = False
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices(); [setattr(d, 'use', d.type != 'CPU') for d in pr.devices]; WORK.cycles.device = 'GPU'
except Exception as e: log('gpu', e)
bpy.context.window.scene = WORK; W_ = D.worlds.new('A2X'); WORK.world = W_

# ---------------- 材質 → 只發出底色 ----------------
EM = {}; UVM = {}
def is_uv(m):       # 用模型自己的 UV 貼圖的材質（樹皮、照片葉、GLB）
    if not m or not m.node_tree: return False
    N = m.node_tree.nodes; im = [n for n in N if n.type == 'TEX_IMAGE' and n.image]
    if not im: return False
    def uvdriven(t):
        if t.projection == 'BOX': return False
        i = t.inputs['Vector']
        while i.is_linked:
            n = i.links[0].from_node; so = i.links[0].from_socket
            if n.type == 'UVMAP' or (n.type == 'TEX_COORD' and so.name == 'UV'): return True
            if n.type == 'TEX_COORD': return False
            nx = [q for q in n.inputs if q.is_linked and q.type == 'VECTOR'] or [q for q in n.inputs if q.is_linked]
            if not nx: return n.type not in ('NEW_GEOMETRY',)
            i = nx[0]
        return True
    return any(uvdriven(t) for t in im)
def emit(m):
    """複製材質，把主要 Principled 的底色接到 Emission"""
    if m.name in EM: return EM[m.name]
    c = m.copy(); c.name = 'EM_' + m.name; nt = c.node_tree; N, L = nt.nodes, nt.links; P = next((n for n in N if n.type == 'BSDF_PRINCIPLED'), None); e = N.new('ShaderNodeEmission'); o = next((n for n in N if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None) or N.new('ShaderNodeOutputMaterial')
    if P is None:
        q = next((n for n in N if n.type in ('EMISSION', 'BSDF_DIFFUSE') and n != e), None); s = q.inputs['Color'] if q else None
    else: s = P.inputs['Base Color']; es = P.inputs['Emission Strength'].default_value
    if s is None: e.inputs['Color'].default_value = (.5, .5, .5, 1)
    elif s.is_linked: L.new(s.links[0].from_socket, e.inputs['Color'])
    else: e.inputs['Color'].default_value = s.default_value
    e.inputs['Strength'].default_value = 1; L.new(e.outputs[0], o.inputs['Surface']); [L.remove(l) for i in ('Volume', 'Displacement') for l in list(o.inputs[i].links)]; EM[m.name] = c; return c
def srgb(x): x = np.clip(x, 0, 1); return np.where(x <= .0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - .055)


def bake_vc(objs):
    """烘底色到頂點色 'BK'（一次多個物件，保留各自的座標）；回傳暫時物件清單"""
    T = []
    for o in objs:
        me = o.data.copy(); t = D.objects.new('BK_' + o.name, me); WORK.collection.objects.link(t); t.matrix_world = o.matrix_world.copy(); [t.modifiers.remove(m) for m in list(t.modifiers)]
        if not me.materials: me.materials.append(D.materials.get('A2X_grey') or D.materials.new('A2X_grey'))
        for i in range(len(me.materials)):
            m = o.material_slots[i].material if i < len(o.material_slots) and o.material_slots[i].material else me.materials[i]; me.materials[i] = m; t.material_slots[i].link = 'DATA'
        a = me.color_attributes.get('BK') or me.color_attributes.new('BK', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = a; T.append(t)
    orig = [[m for m in t.data.materials] for t in T]
    for t in T:
        for i, m in enumerate(t.data.materials): t.data.materials[i] = emit(m) if m and m.node_tree else m
    bpy.ops.object.select_all(action='DESELECT'); [t.select_set(True) for t in T]; bpy.context.view_layer.objects.active = T[0]
    WORK.render.bake.margin = 0; bpy.ops.object.bake(type='EMIT', target='VERTEX_COLORS')
    for t, ms in zip(T, orig):
        for i, m in enumerate(ms): t.data.materials[i] = m
    return T


class M:       # numpy 網格：位置、法線、顏色(線性)、UV、面（三角形）、每面材質
    __slots__ = 'P N C U F G'.split()
    def __init__(s, P, N, C, U, F, G): s.P, s.N, s.C, s.U, s.F, s.G = P, N, C, U, F, G
    def sub(s, fm):
        F = s.F[fm]; u, inv = np.unique(F, return_inverse=True); return M(s.P[u], s.N[u], s.C[u], s.U[u], inv.reshape(-1, 3).astype(np.int64), s.G[fm])
    @staticmethod
    def cat(L):
        L = [m for m in L if len(m.F)]
        if not L: return M(np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 4)), np.zeros((0, 2)), np.zeros((0, 3), np.int64), np.zeros(0, np.int64))
        o = np.cumsum([0] + [len(m.P) for m in L[:-1]]); return M(*(np.concatenate([getattr(m, k) for m in L]) for k in 'PNCU'), np.concatenate([m.F + k for m, k in zip(L, o)]), np.concatenate([m.G for m in L]))


def to_np(o, mats, colour=True, dec=None, smooth_angle=None):
    """物件 → M（角點展開後合併相同頂點）。dec＝減面比例"""
    if dec is not None and dec < .999: md = o.modifiers.new('d', 'DECIMATE'); md.ratio = dec; md.use_collapse_triangulate = True; dg = bpy.context.evaluated_depsgraph_get(); dg.update(); ev = o.evaluated_get(dg); me = ev.to_mesh()
    else: ev = None; me = o.data
    me.calc_loop_triangles(); nl, nv, nt = len(me.loops), len(me.vertices), len(me.loop_triangles); lt = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('loops', lt); vi = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', vi); V = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); N = np.empty(nl * 3, np.float32); me.corner_normals.foreach_get('vector', N); N = N.reshape(-1, 3)
    pi = np.empty(nt, np.int32); me.loop_triangles.foreach_get('material_index', pi); C = np.ones((nl, 4), np.float32) * (.5, .5, .5, 1); U = np.zeros((nl, 2), np.float32); a = me.color_attributes.get('BK')
    if a is not None: q = np.empty(len(a.data) * 4, np.float32); a.data.foreach_get('color', q); q = q.reshape(-1, 4); C = q[vi] if a.domain == 'POINT' else q
    ul = me.uv_layers.active
    if ul is not None and len(ul.data): q = np.empty(nl * 2, np.float32); ul.data.foreach_get('uv', q); U = q.reshape(-1, 2)
    ms = [m.name if m else 'grey' for m in me.materials] or ['grey']; G = np.array([mats.setdefault(n, len(mats)) for n in ms])[np.clip(pi, 0, len(ms) - 1)]
    MW = np.array(o.matrix_world); P = V @ MW[:3, :3].T + MW[:3, 3]; NM = np.linalg.inv(MW[:3, :3]).T; N = N @ NM.T; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    lt = lt.reshape(-1, 3); used, inv = np.unique(lt, return_inverse=True); key = np.concatenate([vi[used][:, None], np.round(N[used] * 40).astype(np.int32), np.round(U[used] * 4096).astype(np.int32)], 1); _, fi, bi = np.unique(key, axis=0, return_index=True, return_inverse=True); k = used[fi]
    F = bi.reshape(-1)[inv.reshape(-1)].reshape(-1, 3)
    if np.linalg.det(MW[:3, :3]) < 0: F = F[:, ::-1]
    r = M(P[vi[k]].astype(np.float32), N[k].astype(np.float32), C[k], U[k], F.astype(np.int64), G.astype(np.int64))
    if ev is not None: ev.to_mesh_clear(); o.modifiers.remove(md)
    return r


def comps(F, n, P=None):
    """連通塊編號；給 P 的話位置相同的頂點也算連在一起"""
    if P is not None: _, w = np.unique(np.round(P * 20000).astype(np.int64), axis=0, return_inverse=True); w = w.reshape(-1); F = w[F]; m = w.max() + 1
    else: w = None; m = n
    p = np.arange(m); E = np.concatenate([F[:, :2], F[:, 1:]])
    while True:
        a, b = p[E[:, 0]], p[E[:, 1]]; lo, hi = np.minimum(a, b), np.maximum(a, b); k = lo != hi
        if not k.any(): break
        np.minimum.at(p, hi[k], lo[k])
        while True:
            q = p[p]
            if (q == p).all(): break
            p = q
    p = p if w is None else p[w]; _, l = np.unique(p, return_inverse=True); return l.reshape(-1)


def tri_area(m): a, b, c = (m.P[m.F[:, i]] for i in range(3)); return .5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)


def leaves(m, frac=1., grow=1., uvcard=False, seed=0, ball=.0, width=1.):
    """每一片葉（連通塊）變成 4 點 2 面的菱形／卡片；frac 留下比例、grow 放大、width 只放寬"""
    if not len(m.F): return m
    l = comps(m.F, len(m.P), m.P); n = l.max() + 1; r = np.random.default_rng(seed); keep = r.random(n) < frac if frac < 1 else np.ones(n, bool)
    if not keep.any(): keep[r.integers(n)] = True
    cnt = np.bincount(l, minlength=n).astype(float); c = np.stack([np.bincount(l, m.P[:, i], n) / cnt for i in range(3)], 1); col = np.stack([np.bincount(l, m.C[:, i], n) / cnt for i in range(4)], 1); nor = np.stack([np.bincount(l, m.N[:, i], n) for i in range(3)], 1); od = np.argsort(l, kind='stable'); st = np.r_[0, np.cumsum(np.bincount(l, minlength=n))[:-1]]
    def amax(v):       # 每塊裡 v 最大的頂點
        o = np.lexsort((-v, l)); return o[st]
    ga = np.zeros(n); fl = l[m.F[:, 0]]; np.add.at(ga, fl, tri_area(m)); g = np.full(n, -1); g[fl] = m.G
    if uvcard:
        u0, v0 = m.U[:, 0], m.U[:, 1]; Q = [amax(-u0 - v0), amax(u0 - v0), amax(u0 + v0), amax(-u0 + v0)]; X = np.stack([m.P[i] for i in Q], 1); UU = np.stack([m.U[i] for i in Q], 1)
    else:
        p1 = amax(((m.P - c[l]) ** 2).sum(1)); A = m.P[p1]; p2 = amax(((m.P - A[l]) ** 2).sum(1)); B = m.P[p2]; ax = B - A; L_ = np.linalg.norm(ax, axis=1, keepdims=True) + 1e-9; ax /= L_; d = m.P - A[l]; pr_ = d - ax[l] * (d * ax[l]).sum(1)[:, None]; p3 = amax((pr_ ** 2).sum(1)); s = pr_[p3]; sl = np.linalg.norm(s, axis=1, keepdims=True); s = np.where(sl > 1e-7, s / np.maximum(sl, 1e-7), np.cross(ax, nor)); s /= np.linalg.norm(s, axis=1, keepdims=True) + 1e-9
        w = np.clip(ga[:, None] / L_, .0008, None); mid = A + ax * L_ * .45 + (c - (A + ax * ((c - A) * ax).sum(1)[:, None])); X = np.stack([A, mid + s * w, B, mid - s * w], 1); UU = np.zeros((n, 4, 2)); UU[:, 1, 0] = .5; UU[:, 1, 1] = .5; UU[:, 3, 0] = -.5; UU[:, 3, 1] = .5; UU[:, 2, 1] = 1
    k = np.flatnonzero(keep & (g >= 0)); X, UU, col, nor, cc, g = X[k], UU[k], col[k], nor[k], c[k], g[k]
    if width != 1: mc = (X[:, 0] + X[:, 2]) / 2; X[:, 1] = mc + (X[:, 1] - mc) * width; X[:, 3] = mc + (X[:, 3] - mc) * width
    X = cc[:, None] + (X - cc[:, None]) * grow; fn = np.cross(X[:, 2] - X[:, 0], X[:, 1] - X[:, 3]); fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12; fn = np.where((fn * nor).sum(1)[:, None] < 0, -fn, fn); q = np.arange(len(k) * 4).reshape(-1, 4)
    return M(X.reshape(-1, 3).astype(np.float32), np.repeat(fn, 4, 0).astype(np.float32), np.repeat(col, 4, 0).astype(np.float32), UU.reshape(-1, 2).astype(np.float32), np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]), np.r_[g, g])


def leaf6(m, frac=1., grow=1., seed=0):
    """每片葉／花瓣變成 6 點 4 面：兩段寬度和彎度照原本的形狀量，花瓣才會圓、不會變菱形尖刺"""
    if not len(m.F): return m
    l = comps(m.F, len(m.P), m.P); n = l.max() + 1; r = np.random.default_rng(seed); keep = r.random(n) < frac if frac < 1 else np.ones(n, bool)
    if not keep.any(): keep[r.integers(n)] = True
    cnt = np.bincount(l, minlength=n).astype(float); mean = lambda V, k=l, q=n, c_=cnt: np.stack([np.bincount(k, V[:, i], q) / np.maximum(c_, 1) for i in range(V.shape[1])], 1); c = mean(m.P); col = mean(m.C); nor = mean(m.N); st = np.r_[0, np.cumsum(np.bincount(l, minlength=n))[:-1]]
    amax = lambda v: np.lexsort((-v, l))[st]
    g = np.full(n, -1); fl = l[m.F[:, 0]]; g[fl] = m.G; A = m.P[amax(((m.P - c[l]) ** 2).sum(1))]; B = m.P[amax(((m.P - A[l]) ** 2).sum(1))]; ax = B - A; L_ = np.linalg.norm(ax, axis=1, keepdims=True) + 1e-9; ax = ax / L_; d = m.P - A[l]; t = (d * ax[l]).sum(1) / L_[l, 0]; pr_ = d - ax[l] * (d * ax[l]).sum(1)[:, None]
    s = pr_[amax((pr_ ** 2).sum(1))]; sl = np.linalg.norm(s, axis=1, keepdims=True); s = np.where(sl > 1e-7, s / np.maximum(sl, 1e-7), np.cross(ax, nor)); s = s / (np.linalg.norm(s, axis=1, keepdims=True) + 1e-9); u = np.cross(ax, s); a = (pr_ * s[l]).sum(1); h = (pr_ * u[l]).sum(1); R = []
    for lo, hi, tt in ((.10, .52, .30), (.48, .92, .72)):
        q = (t > lo) & (t < hi); k = l[q]; mx = np.full(n, -1e9); mn = np.full(n, 1e9); np.maximum.at(mx, k, a[q]); np.minimum.at(mn, k, a[q]); hc = np.bincount(k, h[q], n) / np.maximum(np.bincount(k, minlength=n), 1); bad = mx < mn; w = np.where(bad, L_[:, 0] * .18, 0); mx = np.where(bad, w, mx); mn = np.where(bad, -w, mn); o = A + ax * L_ * tt + u * hc[:, None]; R += [o + s * mx[:, None], o + s * mn[:, None]]
    X = np.stack([A, R[0], R[1], R[2], R[3], B], 1); k = np.flatnonzero(keep & (g >= 0)); X = c[k][:, None] + (X[k] - c[k][:, None]) * grow; nor = nor[k]; fn = np.cross(X[:, 5] - X[:, 0], X[:, 1] - X[:, 2]); fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12; fn = np.where((fn * nor).sum(1)[:, None] < 0, -fn, fn); q = np.arange(len(k) * 6).reshape(-1, 6); m_ = len(k)
    C6 = np.repeat(col[k], 6, 0); UU = np.tile(np.array([[0, 0], [.5, .3], [-.5, .3], [.5, .72], [-.5, .72], [0, 1.]]), (m_, 1))
    return M(X.reshape(-1, 3).astype(np.float32), np.repeat(fn, 6, 0).astype(np.float32), C6.astype(np.float32), UU.astype(np.float32), np.concatenate([q[:, [0, 1, 2]], q[:, [1, 3, 4]], q[:, [1, 4, 2]], q[:, [3, 5, 4]]]), np.tile(g[k], 4))


def ball_normals(m, k=.65, up=.25):
    """葉子法線往外圓（樹冠、灌木打光才會一團一團，不會碎）"""
    if not len(m.P): return m
    lo, hi = np.percentile(m.P, 2, 0), np.percentile(m.P, 98, 0); c = (lo + hi) / 2; c[2] = lo[2] + (hi[2] - lo[2]) * .35; d = (m.P - c) / ((hi - lo) / 2 + 1e-6); d[:, 2] += up; d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; s = np.where((m.N * d).sum(1)[:, None] < 0, -m.N, m.N); n = s * (1 - k) + d * k; m.N = (n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)).astype(np.float32); return m


# ---------------- 輸出 ----------------
class Pack:
    def __init__(s, name): s.name = name; s.f = open(OUT + name + '.a2m', 'wb'); s.f.write(b'A2M1' + struct.pack('<i', 0)); s.n = 0; s.kinds = []; s.inst = []; s.info = {}
    def mesh(s, name, m):
        """Blender (x,y,z) → Unity (x,z,y)，三角形反向"""
        nb = name.encode(); P = m.P[:, [0, 2, 1]].astype('<f4'); N = m.N[:, [0, 2, 1]].astype('<f4'); C = np.empty((len(P), 4), np.uint8); C[:, :3] = np.round(srgb(m.C[:, :3]) * 255); C[:, 3] = np.round(np.clip(m.C[:, 3], 0, 1) * 255); F = m.F[:, ::-1].astype('<u4')
        s.f.write(struct.pack('<iii', len(nb), len(P), F.size) + nb + P.tobytes() + N.tobytes() + C.tobytes() + m.U.astype('<f4').tobytes() + F.tobytes()); s.n += 1; return name
    def kind(s, name, mat, lods, X, leafy=False, size=None, shadow=True, fill=.6, cull=.006, ppt=3., collide=None, dist=None):
        """lods＝[M…]（精細→粗）；X＝(n,12) 3×4 矩陣（Blender 座標）；mat＝Unity 材質代號"""
        lods = [m for m in lods if len(m.F)]
        if not lods or not len(X): return
        P = lods[0].P; lo, hi = P.min(0), P.max(0); size = float(max(hi - lo)) if size is None else size; nm = [s.mesh('%s_L%d' % (name, i), m) for i, m in enumerate(lods)]; thr = [float(math.sqrt(ppt * len(m.F) / fill) / 1440) for m in lods[:-1]]; thr = [max(t, cull * (1.5 + len(thr) - i)) for i, t in enumerate(thr)] + [cull]
        if dist: thr = [size * 1.18 / d for d in dist[:len(lods) - 1]] + [cull]       # 直接指定幾公尺換一級
        s.kinds.append(dict(name=name, mat=mat, lods=nm, thr=thr, leafy=bool(leafy), shadow=bool(shadow), size=size, start=sum(len(x) for x in s.inst), count=len(X), collide=collide, tris=[len(m.F) for m in lods])); s.inst.append(to_unity(X)); log(' ', name, mat, 'tris', [len(m.F) for m in lods], 'x', len(X), 'thr', [round(t, 3) for t in thr])
    def done(s):
        s.f.seek(4); s.f.write(struct.pack('<i', s.n)); s.f.close(); X = np.concatenate(s.inst) if s.inst else np.zeros((0, 12)); X.astype('<f4').tofile(OUT + s.name + '.inst'); json.dump(dict(kinds=s.kinds, info=s.info), open(OUT + s.name + '.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0); log('PACK', s.name, 'meshes', s.n, 'kinds', len(s.kinds), 'inst', len(X), 'MB %.1f' % (os.path.getsize(OUT + s.name + '.a2m') / 1e6))


def to_unity(X):       # 矩陣換座標：S·M·S，S 交換 y、z
    A = X.reshape(-1, 3, 4); A = A[:, [0, 2, 1]][:, :, [0, 2, 1, 3]]; return A.reshape(-1, 12)
def mats_of(o):       # 散布點 → 每個原型的矩陣
    me = o.data; n = len(me.vertices); V = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); r = np.empty(n * 3, np.float32); me.attributes['rot'].data.foreach_get('vector', r); r = r.reshape(-1, 3)[:, 2]; s = np.empty(n, np.float32); me.attributes['siz'].data.foreach_get('value', s); p = np.empty(n, np.int32); me.attributes['pid'].data.foreach_get('value', p)
    X = np.zeros((n, 3, 4)); c, q = np.cos(r) * s, np.sin(r) * s; X[:, 0, 0] = c; X[:, 0, 1] = -q; X[:, 1, 0] = q; X[:, 1, 1] = c; X[:, 2, 2] = s; X[:, :, 3] = V; return X.reshape(n, 12), p
def coll_inst(name):       # 集合實例的矩陣（含 instance_offset）
    c = D.collections[name]; off = np.eye(4); off[:3, 3] = -np.array(c.instance_offset); return np.array([(np.array(o.matrix_world) @ off)[:3].ravel() for o in sc.objects if o.instance_type == 'COLLECTION' and o.instance_collection == c])
def meshes(c): return sorted((o for o in D.collections[c].objects if o.type == 'MESH' and len(o.data.polygons)), key=lambda o: o.name)
def drop(T): [D.objects.remove(t, do_unlink=True) for t in T]


def grab(objs, dec=None):
    """烘色並轉成 numpy；回傳 M 和材質名稱表"""
    mats = {}; T = bake_vc(objs); bpy.context.view_layer.update(); r = M.cat([to_np(t, mats, dec=dec) for t in T]); names = [None] * len(mats)
    for k, v in mats.items(): names[v] = k
    return r, names, T


GROUPS = sys.argv[sys.argv.index('--') + 1].split(',') if '--' in sys.argv else []
for g in GROUPS: log('GROUP', g); exec(compile(open(UD + 'g_%s.py' % g, encoding='utf-8').read(), 'g_' + g, 'exec'))
log('ALL DONE')
