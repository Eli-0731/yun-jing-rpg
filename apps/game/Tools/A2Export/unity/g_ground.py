# 草（整片均勻）、稻子、帶 GLB 貼圖的地被
exec(open(UD + 'texlib.py', encoding='utf-8').read()); src = open(UD + 'g_flora.py', encoding='utf-8').read(); exec(src[src.index('def tmp_obj'):src.index("pk = Pack('flora')")]); exec('def sky' + open(UD + 'g_trees.py', encoding='utf-8').read().split('WORK.world.use_nodes')[0].split('def sky')[1])
pk = Pack('ground'); Z_ = np.load(UD + 'fields.npz', allow_pickle=True); GP = Z_['GP']
def simple(P):       # x,y,z,rot,scale → 3×4
    n = len(P); X = np.zeros((n, 3, 4), np.float32); c, q = np.cos(P[:, 3]) * P[:, 4], np.sin(P[:, 3]) * P[:, 4]; X[:, 0, 0] = c; X[:, 0, 1] = -q; X[:, 1, 0] = q; X[:, 1, 1] = c; X[:, 2, 2] = P[:, 4]; X[:, :, 3] = P[:, :3]; return X.reshape(n, 12)
O = meshes('VG_Protos'); GZ_, x0_, y0_, rs_ = Z_['GZ'], float(Z_['X0']), float(Z_['Y0']), float(Z_['RES'])
q_ = GP[(GP[:, 5] >= 14) & (GP[:, 5] <= 22)]; q_ = np.repeat(q_, 4, 0); q_[:, :2] += RG.normal(0, .42, (len(q_), 2)); i_ = np.clip(((q_[:, 0] - x0_) / rs_).round().astype(int), 0, GZ_.shape[0] - 1); j_ = np.clip(((q_[:, 1] - y0_) / rs_).round().astype(int), 0, GZ_.shape[1] - 1); ok_ = (Z_['DR'][i_, j_] > 3.1) & (Z_['WET'][i_, j_] == 0) & (Z_['DP'][i_, j_] > 1.2) & (Z_['DHM'][i_, j_] > .4) & (Z_['AW'][i_, j_] > .12) & (Z_['DH'][i_, j_] > 1.9); q_ = q_[ok_]; i_, j_ = i_[ok_], j_[ok_]; u_, v_ = np.clip((q_[:, 0] - x0_) / rs_, 0, GZ_.shape[0] - 1.01), np.clip((q_[:, 1] - y0_) / rs_, 0, GZ_.shape[1] - 1.01); a_, b_ = u_.astype(int), v_.astype(int); u_, v_ = u_ - a_, v_ - b_
q_[:, 2] = GZ_[a_, b_] * (1 - u_) * (1 - v_) + GZ_[a_ + 1, b_] * u_ * (1 - v_) + GZ_[a_, b_ + 1] * (1 - u_) * v_ + GZ_[a_ + 1, b_ + 1] * u_ * v_; q_[:, 3] = RG.uniform(0, 6.28, len(q_)); q_[:, 4] *= RG.uniform(.8, 1.25, len(q_)); GP = np.concatenate([GP, q_]); log('clover + flowers', len(q_))
for i, o in enumerate(O):
    k = GP[:, 5].astype(int) == i
    if not k.any(): continue
    m, names, T = grab([o]); drop(T); m.G[:] = 0; blade = 'Blade' in (names[0] or ''); n0 = len(m.F)
    if blade: L = [strips(m, 560, 0), strips(m, 130, 1), strips(m, 40, 2)]
    else: L = [shrink(m, 420) if n0 > 420 else m, shrink(m, 110), shrink(m, 30)]
    [ball_normals(sky(q, 1.4, 14), .6, 1.2) for q in L]; pk.kind('Grass_%02d' % i, 'grass', L, simple(GP[k]), leafy=True, size=.45, cull=.0036, dist=(11, 26), shadow=False)
X, pid = mats_of(D.objects['A2_Rice_S'])
for i, o in enumerate(meshes('A2_Rice')):
    k = pid == i; m, names, T = grab([o]); print('AX rice mats', names, np.bincount(m.G)); drop(T); tex = np.array(['Blade' in (n or '') for n in names])[m.G]; B, G = m.sub(tex), m.sub(~tex); B.G[:] = 0
    t = o.data.color_attributes.get('Tint'); B.C[:, :3] = 1.; L = [strips(B, q, j) for j, q in enumerate((252, 150, 48, 14))]; [ball_normals(sky(q, 1., 14), .5, 1.) for q in L]; kw = dict(leafy=True, size=.95, cull=.0022, dist=(9, 22, 50), shadow=False)
    pk.kind('Rice_%d_b' % i, 'leaf_rice', L, X[k], **kw)
    if len(G.F): L = [leaves(G, f, g, seed=j) for j, (f, g) in enumerate(((1., 1.), (.26, 1.8), (.07, 3.2), (.018, 5.6)))]; [ball_normals(sky(q, 1., 14), .5, 1.) for q in L]; pk.kind('Rice_%d_g' % i, 'rice', L, X[k], **kw)
X, pid = mats_of(D.objects['A2_Flora_S'])
for i, o in enumerate(meshes('A2_Flora')):
    us = [m for m in o.data.materials if m and m.name.startswith('M_')]; k = pid == i
    if not us or not k.any(): continue
    nm = us[0].name.split('_')[1] + ('_' + us[0].name.split('_')[2] if us[0].name.split('_')[2].isdigit() else ''); al = next(n.image for n in us[0].node_tree.nodes if n.type == 'TEX_IMAGE' and 'Albedo' in n.image.name); A = scaled(al, 1024); save_png('glb_' + nm, A, srgb_=False); save_nor('glb_' + nm + '_n', nor_img(us[0]), 1024)
    t = D.objects.new('q', o.data.copy()); WORK.collection.objects.link(t); L = [to_np(t, {}, dec=r) for r in (1., .35, .08)]; [setattr(q, 'C', np.ones_like(q.C)) for q in L]; [q.G.fill(0) for q in L]; [sky(q, 1., 14) for q in L]; pk.kind('GF_' + nm, 'glb_' + nm, L, X[k], leafy=True, cull=.01); drop([t])
pk.done()
