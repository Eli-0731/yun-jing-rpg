# 樹：闊葉三種、柿子、杉松四種、竹子四叢、雷擊老樹；最遠一級是立牌（場景裡拍的樹，兩片十字）
exec(open(UD + 'texlib.py', encoding='utf-8').read()); src = open(UD + 'g_flora.py', encoding='utf-8').read(); exec(src[src.index('def tmp_obj'):src.index("pk = Pack('flora')")])
def sky(m, k=1.1, res=26, src=None):
    """天空可見度（葉子互相擋光）：格子裡累積葉面積，往上和四個斜上方向看出去有多密 → 頂點 alpha"""
    s = src or m; lo, hi = s.P.min(0) - .05, s.P.max(0) + .05; d = (hi - lo).max() / res; sh = np.ceil((hi - lo) / d).astype(int) + 2; G = np.zeros(sh); c = s.P[s.F].mean(1); i = ((c - lo) / d).astype(int); np.add.at(G, tuple(i.T), tri_area(s)); G /= d * d; j = np.clip(((m.P - lo) / d).astype(int), 0, sh - 1); v = 0
    for dx, dy, dz, w in ((0, 0, 1, 2.), (1, 0, 1, 1), (-1, 0, 1, 1), (0, 1, 1, 1), (0, -1, 1, 1), (1, 0, .3, .7), (-1, 0, .3, .7), (0, 1, .3, .7), (0, -1, .3, .7)):
        t = np.zeros(len(j)); L = math.sqrt(dx * dx + dy * dy + dz * dz)
        for q in range(1, res): a = j + np.round(np.array([dx, dy, dz]) / max(abs(dx), abs(dy), dz) * q).astype(int); ok = ((a >= 0) & (a < sh)).all(1); t[ok] += G[tuple(a[ok].T)] * .5
        v = v + w * np.exp(-k * t * .5)
    m.C[:, 3] = np.clip(v / 8.8, 0, 1); return m
WORK.world.use_nodes = True
def impostor(name, objs, off, res=768):
    """白天光下拍兩面 → 顏色×遮蔽、透明；回傳十字立牌網格"""
    T = [];
    for o in objs: t = D.objects.new('IM_' + o.name, o.data); WORK.collection.objects.link(t); t.matrix_world = o.matrix_world.copy(); [setattr(t.material_slots[i], 'link', 'OBJECT') or setattr(t.material_slots[i], 'material', s.material) for i, s in enumerate(o.material_slots)]; T.append(t)
    bpy.context.view_layer.update(); B = np.concatenate([np.array([(t.matrix_world @ __import__('mathutils').Vector(c))[:] for c in t.bound_box]) for t in T]); lo, hi = B.min(0), B.max(0); lo[2] = max(lo[2], -.05); r = max(abs(lo[:2]).max(), abs(hi[:2]).max()); H = hi[2]; S = max(2 * r, H) * 1.02
    bg = next(n for n in WORK.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (1, 1, 1, 1); bg.inputs['Strength'].default_value = 1.; WORK.render.film_transparent = True; WORK.view_settings.view_transform = 'Raw' if 'Raw' in [i.name for i in WORK.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Standard'; WORK.render.resolution_x = WORK.render.resolution_y = res; WORK.cycles.samples = 24; WORK.cycles.max_bounces = 4; WORK.render.image_settings.file_format = 'OPEN_EXR'; WORK.render.image_settings.color_mode = 'RGBA'
    A = np.zeros((res, res * 2, 4), np.float32); cd = D.cameras.new('im'); cd.type = 'ORTHO'; cd.ortho_scale = S; cam = D.objects.new('im', cd); WORK.collection.objects.link(cam); WORK.camera = cam
    for i, (p, rz) in enumerate((((0, -60, H / 2), 0), ((60, 0, H / 2), math.pi / 2))):
        cam.location = p; cam.rotation_euler = (math.pi / 2, 0, rz); WORK.render.filepath = TEX + '_im.exr'; bpy.ops.render.render(write_still=True, scene=WORK.name); im = D.images.load(TEX + '_im.exr'); A[:, i * res:(i + 1) * res] = img_np(im); D.images.remove(im)
    a = A[:, :, 3:]; A[:, :, :3] = np.where(a > .02, A[:, :, :3] / np.maximum(a, .02), 0); save_png('imp_' + name, dilate(A, 12)); [D.objects.remove(t, do_unlink=True) for t in T]; D.objects.remove(cam, do_unlink=True); WORK.cycles.samples = 1
    h = S / 2; z0, z1 = H / 2 - h, H / 2 + h; P = np.array([(-h, 0, z0), (h, 0, z0), (h, 0, z1), (-h, 0, z1), (0, -h, z0), (0, h, z0), (0, h, z1), (0, -h, z1)], np.float32); U = np.array([(0, 0), (.5, 0), (.5, 1), (0, 1), (.5, 0), (1, 0), (1, 1), (.5, 1)], np.float32); c = np.array([0, 0, H * .45]); N = P - c; N /= np.linalg.norm(N, axis=1, keepdims=True); N[:, 2] = np.abs(N[:, 2]) * .4 + .45; N /= np.linalg.norm(N, axis=1, keepdims=True)
    F = np.array([(0, 1, 2), (0, 2, 3), (4, 5, 6), (4, 6, 7)]); return M(P, N.astype(np.float32), np.ones((8, 4), np.float32), U, F, np.zeros(4, np.int64))
def tint_of(o, m, k='Tint'):       # 頂點色改用 Tint 屬性（葉照片另外乘）
    a = o.data.color_attributes.get(k); return a
def leafmesh(o):
    t = D.objects.new('LF', o.data.copy()); WORK.collection.objects.link(t); t.matrix_world = o.matrix_world.copy(); me = t.data; a = me.color_attributes.get('Tint'); b = me.color_attributes.new('BK', a.data_type if a else 'FLOAT_COLOR', a.domain if a else 'POINT')
    n = len(b.data); q = np.ones(n * 4, np.float32); (a.data.foreach_get('color', q) if a else None); me.color_attributes['BK'].data.foreach_set('color', q); bpy.context.view_layer.update(); r = to_np(t, {}); D.objects.remove(t, do_unlink=True); return r
def split(name, ms, X, imp, **kw):       # ms＝[(材質, [M…], leafy)]；加立牌
    for mat, L, leafy in ms: pk.kind(name + '_' + mat, mat, L, X, leafy=leafy, cull=.085, size=kw['size'], fill=kw.get('fill', .5), ppt=kw.get('ppt', 2.6), collide='trunk' if not leafy else None)
    pk.kind(name + '_imp', 'imp_' + name, [imp], X, leafy=True, cull=.004, size=kw['size']); pk.kinds[-1]['maxrel'] = .085
def vcol_wood(objs, ratios, tgt=None):       # 有 UV 樹皮圖的木頭：頂點色給 1（貼圖自己有色）
    T = []
    for o in objs: t = D.objects.new('WD', o.data.copy()); WORK.collection.objects.link(t); t.matrix_world = o.matrix_world.copy(); T.append(t)
    bpy.context.view_layer.update(); R_ = []
    for r in ratios: m = M.cat([to_np(t, {}, dec=(r if isinstance(r, float) else r(t))) for t in T]); m.C[:] = 1; m.G[:] = 0; R_.append(m)
    drop(T); return R_
pk = Pack('trees')
for nm, cn, lf in (('wa1', 'A2_T_wa1', 'leaf_broad'), ('wb1', 'A2_T_wb1', 'leaf_broad'), ('wc1', 'A2_T_wc1', 'leaf_broad'), ('pk4', 'A2_Persimmon', 'leaf_persimmon')):
    O = meshes(cn); X = coll_inst(cn); lo = next(o for o in O if o.name.startswith('Leaves')); tw = [o for o in O if o.name.startswith('Twigs')]; li = [o for o in O if o.name.startswith('Limb')]; full = leafmesh(lo); one = leaves(full, 1, uvcard=True)
    LL = [ball_normals(sky(leaves(full, f, g, uvcard=True, seed=i), src=one), .55, .3) for i, (f, g) in enumerate(((1., 1.), (.40, 1.5), (.16, 2.2), (.055, 3.3)))]
    k = {'A2_Persimmon': 3.}.get(cn, 1.); W1 = vcol_wood(li, (.035 * k, .010 * k, .003 * k)); W2 = vcol_wood(tw, (.07, .015)); WW = [M.cat([W1[0], W2[0]]), M.cat([W1[1], W2[1]]), W1[2]]; [sky(w, src=one) for w in WW]; ms = [('bark_persimmon' if nm == 'pk4' else 'bark_oak', WW, False), (lf, LL, True)]
    if nm == 'pk4':
        r, names, T = grab([o for o in O if o.name.startswith('Persimmons')]); l = comps(r.F, len(r.P), r.P); n = l.max() + 1; P3 = [shrink(r.sub((np.arange(n) % q == 0)[l[r.F[:, 0]]]), t) for q, t in ((1, 16000), (2, 4500), (5, 900))]; P3[1].P = P3[1].P; ms.append(('veg', P3, True)); drop(T)
    split(nm, ms, X, impostor(nm, O, None), size=float(full.P[:, 2].max()))
# ---- 杉、松：針葉束 → 一片片針葉小枝卡片 ----
RAMP = lambda t: np.stack([np.interp(t, [0, .55, 1], c) for c in ((.008, .034, .105), (.024, .068, .140), (.007, .012, .024))], 1)
for k in 'ABCD':
    cn = 'A2_CF_' + k; O = meshes(cn); X = coll_inst(cn); nd = next(o for o in O if 'Needles' in o.name); wd = next(o for o in O if 'Wood' in o.name); n = len(nd.data.vertices); V = np.empty(n * 3, np.float32); nd.data.vertices.foreach_get('co', V); V = V.reshape(-1, 13, 4, 3); tn = np.empty(n, np.float32); nd.data.attributes['tone'].data.foreach_get('value', tn); tn = tn.reshape(-1, 13, 4)[:, 0, 0]
    B = V[:, :, 0].mean(1); D_ = (V[:, :, 2] - V[:, :, 0]).mean(1); ln = np.linalg.norm(D_, axis=1); D_ /= ln[:, None] + 1e-9
    e = np.roll(B, -1, 0) - B; dl = np.linalg.norm(e, axis=1); cont = dl < .14; e[~cont] = D_[~cont]; e /= np.linalg.norm(e, axis=1, keepdims=True) + 1e-9; e = e * .8 + D_ * .45; e /= np.linalg.norm(e, axis=1, keepdims=True)
    def cards(step, L, W, seed):
        r = np.random.default_rng(seed); i = np.arange(r.integers(step), len(B), step) if step < 6 else np.sort(r.choice(len(B), len(B) // step, replace=False)); b, d = B[i], e[i]; u = np.array([0, 0, 1.]) + r.normal(0, .55, (len(i), 3)); s = np.cross(d, u); s /= np.linalg.norm(s, axis=1, keepdims=True) + 1e-9; q = r.uniform(.85, 1.2, (len(i), 1)); b0 = b - d * L * .32 * q; b1 = b + d * L * .68 * q; s = s * W * .5 * q
        P = np.stack([b0 - s, b0 + s, b1 + s, b1 - s], 1).reshape(-1, 3); fn = np.cross(d, s); fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-9; fn = np.where(fn[:, 2:] < 0, -fn, fn); U = np.tile(np.array([(.08, .03), (.92, .03), (.92, 1), (.08, 1)], np.float32), (len(i), 1)); C = np.ones((len(i), 4)); C[:, :3] = RAMP(np.clip(tn[i] + .10, 0, 1)) * 1.45; j = np.arange(len(P)).reshape(-1, 4)
        return M(P.astype(np.float32), np.repeat(fn, 4, 0).astype(np.float32), np.repeat(C, 4, 0).astype(np.float32), U, np.concatenate([j[:, [0, 1, 2]], j[:, [0, 2, 3]]]), np.zeros(len(j) * 2, np.int64))
    big = 1. if k != 'D' else .8; st = {'A': 3, 'B': 4, 'C': 4, 'D': 2}[k]; one = cards(st, .36 * big, .26 * big, 0); LL = [ball_normals(sky(m, .8, src=one), .5, .35) for m in (one, cards(st * 2, .46 * big, .33 * big, 1), cards(st * 5, .66 * big, .47 * big, 2), cards(st * 14, 1.02 * big, .72 * big, 3))]
    WW = vcol_wood([wd], (.6, .18, .05)); [sky(w, .8, src=one) for w in WW]; split('cf' + k, [('bark_pine', WW, False), ('needle', LL, True)], X, impostor('cf' + k, O, None), size=float(V[..., 2].max()))
# ---- 竹子 ----
for k in range(4):
    cn = 'A2_Bamboo%d' % k; O = meshes(cn); X = coll_inst(cn); lf, nl, T1 = grab([o for o in O if 'Leaves' in o.name]); cu, nc, T2 = grab([o for o in O if 'Culms' in o.name]); one = leaves(lf); LL = [ball_normals(sky(leaves(lf, f, g, seed=i), .8, src=one), .45, .3) for i, (f, g) in enumerate(((1., 1.), (.36, 1.55), (.11, 2.6), (.03, 4.2)))]; mt = {}; CU = [M.cat([to_np(t, mt, dec=r) for t in T2]) for r in (1., .4, .12)]; [sky(c, .8, src=one) for c in CU]; off = np.array(D.collections[cn].instance_offset)
    split('bam%d' % k, [('culm', CU, False), ('bamleaf', LL, True)], X, impostor('bam%d' % k, O, None), size=float(lf.P[:, 2].max())); drop(T1 + T2)
# ---- 雷擊老樹 ----
O = meshes('A2_ADD_BOLT'); X = coll_inst('A2_ADD_BOLT'); tr, nt, T = grab([o for o in O if o.name.startswith('BOLT_Trunk')]); mt = {}; TK = [M.cat([to_np(t, mt, dec=r) for t in T]) for r in (.32, .08, .02)]; lo = next(o for o in O if 'Leaves' in o.name); full = leafmesh(lo); one = leaves(full, 1, uvcard=True); LL = [ball_normals(sky(leaves(full, f, g, uvcard=True, seed=i), src=one), .55, .3) for i, (f, g) in enumerate(((1., 1.), (.40, 1.5), (.16, 2.2), (.055, 3.3)))]
W1 = vcol_wood([o for o in O if 'Limb' in o.name], (.035, .010, .003)); W2 = vcol_wood([o for o in O if 'Twigs' in o.name], (.07, .015)); WW = [M.cat([W1[0], W2[0]]), M.cat([W1[1], W2[1]]), W1[2]]; [sky(w, src=one) for w in WW + TK]; split('bolt', [('bolt', TK, False), ('bark_oak', WW, False), ('leaf_broad', LL, True)], X, impostor('bolt', O, None), size=float(full.P[:, 2].max())); drop(T)
pk.done()
