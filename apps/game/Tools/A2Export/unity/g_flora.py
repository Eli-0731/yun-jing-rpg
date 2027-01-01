# 花草灌木、荷花、蕎麥、茶樹、石頭
def solid_lods(T, mats, ratios): return [M.cat([to_np(t, mats, dec=r) for t in T]) for r in ratios]
def plant(pk, name, objs, X, caps=(30000, 9000, 1500, 260), ball=.55, mat='veg', six=True, **kw):
    m, names, T = grab(objs); l = comps(m.F, len(m.P), m.P); n = l.max() + 1; fl = l[m.F[:, 0]]; nt = np.bincount(fl, minlength=n); L_ = []
    ext = np.zeros((n, 3)); lo = np.full((n, 3), 1e9); hi = -lo.copy()
    for i in range(3): np.minimum.at(lo[:, i], l, m.P[:, i]); np.maximum.at(hi[:, i], l, m.P[:, i])
    H = m.P[:, 2].max() - m.P[:, 2].min(); ga = np.zeros(n); np.add.at(ga, fl, tri_area(m)); long_ = ((hi - lo).max(1) > .30 * H) | ((ga < .10 * ((hi - lo) ** 2).sum(1)) & (nt >= 8))       # 長莖、細長葉（一條）：不能壓成菱形
    inner = np.array(['Inner' in (names[g] or '') for g in range(len(names))])[m.G]; big = long_[fl] | inner; A = m.sub(big & ~inner); B = m.sub(~big); I = m.sub(inner)
    nb = len(np.unique(comps(B.F, len(B.P), B.P))) if len(B.F) else 0; na = len(A.F)
    for i, cap in enumerate(caps):
        parts = []; ra = max(60, cap * (.30 if nb else 1))
        if na: parts.append(strips(A, ra, i))
        if len(I.F): parts.append(shrink(I, max(40, cap * .06)))
        left = max(40, cap - sum(len(p.F) for p in parts))
        if nb: q6 = i < 2 and six; f = min(1, left / ((4 if q6 else 2) * nb)); parts.append((leaf6 if q6 else leaves)(B, f, min(3.2, f ** -.46), seed=i))
        L_.append(ball_normals(M.cat(parts), ball))
    pk.kind(name, mat, L_, X, leafy=True, **kw); drop(T)
def tmp_obj(m):       # numpy → 暫時物件（用減面修改器）
    me = D.meshes.new('t'); me.from_pydata(m.P.tolist(), [], m.F.tolist()); a = me.color_attributes.new('BK', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', m.C.astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', np.ones(len(m.F), bool)); u = me.uv_layers.new(name='UVMap'); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li); u.data.foreach_set('uv', m.U[li].astype(np.float32).ravel()); me.update(); o = D.objects.new('t', me); WORK.collection.objects.link(o); return o
def weld(m, q=20000): _, fi, bi = np.unique(np.round(m.P * q).astype(np.int64), axis=0, return_index=True, return_inverse=True); F = bi.reshape(-1)[m.F]; k = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); return M(m.P[fi], m.N[fi], m.C[fi], m.U[fi], F[k], m.G[k])
def shrink(m, target):
    if len(m.F) <= target: return m
    w = weld(m); o = tmp_obj(w); r = to_np(o, {'x': 0}, dec=max(.002, target / len(w.F))); r.G[:] = m.G[0]; me = o.data; D.objects.remove(o, do_unlink=True); D.meshes.remove(me); return r
def strips(m, target, seed):       # 長條：先抽掉幾根並放寬，再減面
    l = comps(m.F, len(m.P), m.P); n = l.max() + 1; per = max(4, len(m.F) / n * .30); f = min(1, target / (per * n))
    if f < 1:
        r = np.random.default_rng(seed + 9); keep = r.random(n) < f; keep[r.integers(n)] = True; m = m.sub(keep[l[m.F[:, 0]]]); l = comps(m.F, len(m.P), m.P); n = l.max() + 1; g = min(3.5, f ** -.6); cnt = np.bincount(l, minlength=n); ax = np.zeros((n, 3)); c = np.stack([np.bincount(l, m.P[:, i], n) / cnt for i in range(3)], 1)
        m.P = widen(m, l, n, g).astype(np.float32)
    return shrink(m, target)
def widen(m, l, n, g):
    v = m.U[:, 1]; a0 = np.full(n, 1e9); a1 = -a0; np.minimum.at(a0, l, v); np.maximum.at(a1, l, v)
    if np.median(a1 - a0) > .3:       # 有順著葉子走的 UV：用它分段（會垂下來的長葉不能用高度分）
        k = l * 24 + np.clip(((v - a0[l]) / np.maximum(a1[l] - a0[l], 1e-6) * 23.99).astype(int), 0, 23); cnt = np.bincount(k, minlength=n * 24); c = np.stack([np.bincount(k, m.P[:, i], n * 24) / np.maximum(cnt, 1) for i in range(3)], 1); return c[k] + (m.P - c[k]) * g
    return widen_z(m, l, n, g)
def widen_z(m, l, n, g):       # 每條沿著自己的截面方向放寬：把頂點推離附近中心線（用同高度的平均近似）
    z = m.P[:, 2]; lo = np.full(n, 1e9); hi = -lo; np.minimum.at(lo, l, z); np.maximum.at(hi, l, z); b = np.clip(((z - lo[l]) / np.maximum(hi[l] - lo[l], 1e-6) * 8).astype(int), 0, 7); k = l * 8 + b; cnt = np.bincount(k, minlength=n * 8); c = np.stack([np.bincount(k, m.P[:, i], n * 8) / np.maximum(cnt, 1) for i in range(3)], 1); d = m.P - c[k]; d[:, 2] = 0; return c[k] * [1, 1, 0] + d * g + np.stack([0 * z, 0 * z, z], 1)

pk = Pack('flora'); KEYS = {'A2_Flora_S': 'A2_Flora', 'A2_Lotus_S': 'A2_Lotus', 'A2_Buckwheat_S': 'A2_Buckwheat', 'A2_TeaBush_S': 'A2_TeaBush'}
for on, cn in KEYS.items():
    X, pid = mats_of(D.objects[on]); O = meshes(cn)
    for i, o in enumerate(O):
        k = pid == i
        if not k.any(): continue
        us = [m for m in o.data.materials if m and is_uv(m) and m.name.startswith('M_')]
        if us: continue       # GLB 貼圖的另外處理
        caps = (12000, 6500, 2600, 700) if i in (16, 17, 18) and cn == 'A2_Flora' else {'A2_Buckwheat': (3000, 700, 160, 40), 'A2_TeaBush': (6000, 1500, 380, 90), 'A2_Lotus': (1600, 420, 110)}.get(cn, (30000, 9000, 1500, 260)); plant(pk, o.name.replace('A2_', ''), [o], X[k], caps, six=cn != 'A2_TeaBush', ball=0 if cn == 'A2_Lotus' else .6 if cn == 'A2_TeaBush' else .45, cull={'A2_Buckwheat': .0025, 'A2_TeaBush': .003}.get(cn, .008))
X, pid = mats_of(D.objects['A2_Stone_S'])
for i, o in enumerate(meshes('A2_Stone')):
    k = pid == i
    if not k.any(): continue
    big = len(o.data.polygons) > 1000; mats = {}; T = bake_vc([o]); bpy.context.view_layer.update(); r = (.22, .06, .012) if big else (1., .30)
    pk.kind(o.name.replace('A2_', ''), 'rock' if big else 'pebble', solid_lods(T, mats, r), X[k], cull=.006 if big else .004, shadow=big, collide='mesh' if big else None); drop(T)
pk.done()
