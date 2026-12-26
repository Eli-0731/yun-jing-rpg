# 房子、動物、棧板、石階、菜園、A1 借來的道具（草垛、板車、石板橋、竹籬、土地祠）
exec(open(UD + 'texlib.py', encoding='utf-8').read()); src = open(UD + 'g_flora.py', encoding='utf-8').read(); exec(src[src.index('def tmp_obj'):src.index("pk = Pack('flora')")]); exec('def sky' + open(UD + 'g_trees.py', encoding='utf-8').read().split('WORK.world.use_nodes')[0].split('def sky')[1])
pk = Pack('props')
TR = {'HK_Wood': 'wood', 'HK_Slab': 'slab', 'A2_Boulder': 'rock', 'HK_FlagJar': 'flag_jar', 'HK_FlagTea': 'flag_tea', 'HK_Ember': 'ember', 'HK_Tile': 'tile', 'HK_Awning': 'cloth', 'HK_ClothCream': 'cloth', 'HK_ClothRust': 'cloth', 'SC_Cloth': 'cloth', 'SC_Cloth2': 'cloth', 'WS_Cloth': 'cloth', 'WS_Cloth2': 'cloth', 'HK_Iron': 'gloss', 'HK_Pot': 'gloss', 'HK_Cup': 'gloss'}
for a, b in (('flag_jar', 'flag_jar.png'), ('flag_tea', 'flag_tea.png')): im = D.images.load(R_ + b) if (R_ := 'D:/chengtian/4-素材與快取/a2-plan/houses/') else None; save_png(a, dilate(img_np(im).copy()) if 0 else scaled(im, 1024), srgb_=False)
def base(n): n = n or ''; return n.rsplit('.', 1)[0] if n[-4:-3] == '.' and n[-3:].isdigit() else n
def walls(o, X, nm):       # 灰泥牆：高模顏色和起伏烘到貼圖，模型只剩平面
    me = o.data; n = len(me.vertices); m = to_np(o, {}); l = comps(m.F, len(m.P), None); return m, l
def group(cn, objs, X, ratios=(1., .30, .09, .025), size=None, cull=.012, skip=()):
    objs = [o for o in objs if not any(s in o.name for s in skip)]
    if not objs or not len(X): return
    T = bake_vc(objs); bpy.context.view_layer.update(); by = {}
    lo = np.min([np.array(t.bound_box).min(0) for t in T], 0); hi = np.max([np.array(t.bound_box).max(0) for t in T], 0); size = size or float(max(hi - lo))
    for i, r in enumerate(ratios):
        for t in T:
            nt = sum(p.loop_total - 2 for p in t.data.polygons); q = r if nt * r > 60 else min(1., 60 / max(nt, 1)); mt = {}; m = to_np(t, mt, dec=q if q < .999 else None); names = {v: k for k, v in mt.items()}
            for g in np.unique(m.G): k = TR.get(base(names[g]), 'veg' if 'Leaf' in names[g] else 'plain'); s = m.sub(m.G == g); s.G[:] = 0; by.setdefault(k, [[] for _ in ratios])[i].append(s)
    for k, L in by.items():
        L = [M.cat(q) for q in L]
        if k == 'wood':       # 木紋用貼圖：頂點色改成「比中間色深或淺多少」
            mean = np.array(json.load(open(TEX + 'info.json'))['wood']['mean']); 
            for q in L: lum = q.C[:, :3].mean(1) / mean.mean(); q.C[:, :3] = np.clip(smooth_v(q, lum), .35, 1.9)[:, None] * .5; q.U = q.U / 3.
        if k in ('flag_jar', 'flag_tea', 'ember'): [q.C.__setitem__((slice(None), slice(0, 3)), 1.) for q in L]
        for q in L: q.C[:, 3] = 1
        pk.kind(cn + '_' + k, k, L, X, size=size, cull=cull, ppt=2.2, fill=.45, collide='mesh')
    drop(T)
def smooth_v(q, v):       # 沿三角形鄰居平均幾次（貼圖自己有細紋，頂點色只留大塊深淺）
    n = len(q.P); w = weld_id(q.P); m = w.max() + 1; x = np.bincount(w, v, m) / np.bincount(w, minlength=m); E = np.concatenate([q.F[:, [0, 1]], q.F[:, [1, 2]], q.F[:, [2, 0]]]); a, b = w[E[:, 0]], w[E[:, 1]]; d = np.bincount(a, minlength=m) + np.bincount(b, minlength=m) + 1.
    for _ in range(6): x = (x + np.bincount(a, x[b], m) + np.bincount(b, x[a], m)) / d
    return x[w]
def weld_id(P): return np.unique(np.round(P * 5000).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1)
RA = {'A2_INN_C': (.8, .25, .07, .02), 'A2_FARM_C': (1., .28, .08, .02), 'A2_FARM2_C': (1., .28, .08, .02), 'A2_TEA_C': (1., .4, .12, .03)}
for cn in ('A2_INN_C', 'A2_FARM_C', 'A2_FARM2_C', 'A2_TEA_C'): group(cn[3:-2], [o for o in meshes(cn) if 'Wall' not in o.name], coll_inst(cn), RA[cn], cull=.01)
for cn in ('PIER', 'WASH'): group(cn, meshes('A2_ADD_' + cn), coll_inst('A2_ADD_' + cn), (1., .35, .10), cull=.01)
for cn in ('DKa', 'DKb', 'DKc', 'DKd', 'EGa', 'EGb', 'EGc', 'SCa', 'SCb'): group(cn, meshes('A2_ADD_' + cn), coll_inst('A2_ADD_' + cn), (1., .35, .12), cull=.006)
# GLB 道具：原貼圖
def glb(cn, nm, ratios=(1., .3, .08)):
    X = coll_inst(cn); by = {}
    for o in meshes(cn):
        t = D.objects.new('g', o.data.copy()); WORK.collection.objects.link(t); t.matrix_world = o.matrix_world.copy(); bpy.context.view_layer.update()
        for i, s in enumerate(o.material_slots): t.data.materials[i] = s.material
        for i, r in enumerate(ratios):
            mt = {}; m = to_np(t, mt, dec=r if r < .999 else None); names = {v: k for k, v in mt.items()}
            for g in np.unique(m.G): s = m.sub(m.G == g); s.G[:] = 0; s.C[:] = 1; by.setdefault(names[g], [[] for _ in ratios])[i].append(s)
        drop([t])
    for j, (mn, L) in enumerate(by.items()):
        mat = D.materials[mn]; al = next((n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and any(k in n.image.name for k in ('Albedo', 'BaseColor'))), None); q = '%s%s' % (nm, j or ''); A = scaled(al, 2048 if al.size[0] > 1024 else 1024); cut = 'VG04' in mn
        if not cut: A[:, :, 3] = 1
        save_png('glb_' + q, dilate(A) if cut else A, srgb_=False); nr = nor_img(mat); (save_nor('glb_' + q + '_n', nr, 1024) if nr else None); pk.kind('%s_%d' % (nm, j), 'glb_' + q, [M.cat(x) for x in L], X, cull=.01, ppt=2.2, collide='mesh')
for cn, nm in (('A2_FS01', 'shrine'), ('A2_QP04A', 'fenceA'), ('A2_QP04B', 'fenceB'), ('A2_QP04C', 'fenceC'), ('A2_VG04_1', 'hay1'), ('A2_VG04_2', 'hay2'), ('A2_VG05', 'cart'), ('A2_XB01', 'bridge')): glb(cn, nm)
# 菜園：大片葉菜切小塊，用葉貼圖或頂點色
X = coll_inst('A2_VEG'); LF = {'ZN04_Scallion': 'leaf_scallion', 'ZN04_SquashLeaves': 'leaf_squash', 'ZN04_SweetPotato': 'leaf_sweetpotato'}
for o in meshes('A2_VEG'):
    b = base(o.name)
    if b in LF:
        m = to_np(o, {}); m.P = m.P; m.C[:] = 1; m.G[:] = 0; full = m; L = [leaves(full, f, g, uvcard=True, seed=i) if 'Scallion' not in b else strips(full, t, i) for i, (f, g, t) in enumerate(((1., 1., 24000), (.35, 1.6, 7000), (.10, 2.8, 1800)))]; [ball_normals(sky(q, 1., 20), .3, 1.) for q in L]; pk.kind('VEG_' + b, LF[b], L, X, leafy=True, cull=.012, ppt=1.5)
    elif 'BokChoy' in b: m, names, T = grab([o]); drop(T); m.G[:] = 0; pk.kind('VEG_' + b, 'veg', [shrink(m, 60000), shrink(m, 14000), shrink(m, 3000)], X, leafy=True, cull=.012, ppt=1.5)
group('VEGP', [o for o in meshes('A2_VEG') if base(o.name) not in LF and 'BokChoy' not in o.name], X, (.6, .2, .05), cull=.012)
pk.done()
