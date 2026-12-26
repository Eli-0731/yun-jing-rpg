# 灰泥牆：高模的剝落顏色和起伏烘到大貼圖（一面牆一個長方形，中間留 24 像素），模型只剩平面
exec(open(UD + 'texlib.py', encoding='utf-8').read()); HP = 'D:/chengtian/4-素材與快取/a2-plan/houses/'; pk = Pack('walls')
def rec(path, a, b, extra={}):
    s = open(HP + path, encoding='utf-8').read(); t = s[s.index(a):s.index(b)]; R_ = []
    def wall(A, o, ux, L, H, holes=(), *k, **q): R_.append((np.array(o, float), np.array(ux, float) / np.linalg.norm(ux), L, H, list(holes)))
    ns = dict(wall=wall, WALL=None, np=np, math=math, **extra); exec(t, ns); return R_
def low(R_, S):
    s = S; 
    while True:       # 找放得下的比例：高度遞減、一排一排放
        k = s; x = y = 24; rh = 0; pos = {}; ok = True
        for i in sorted(range(len(R_)), key=lambda i: -R_[i][3]):
            w, h = R_[i][2] * k, R_[i][3] * k
            if x + w + 24 > RES_: x = 24; y += rh + 24; rh = 0
            if x + w + 24 > RES_ or y + h + 24 > RES_: ok = False; break
            pos[i] = (x, y); x += w + 24; rh = max(rh, h)
        if ok: break
        s *= .985
    V, F, U = [], [], []
    for i, (o, ux, L, H, holes) in enumerate(R_):
        nn = np.cross(ux, [0, 0, 1.]); us = sorted({0., L, *[min(max(h[j], 0), L) for h in holes for j in (0, 1)]}); vs = sorted({0., H, *[min(max(h[j], 0), H) for h in holes for j in (2, 3)]})
        for a, b in zip(us[:-1], us[1:]):
            for c, d in zip(vs[:-1], vs[1:]):
                m, n = (a + b) / 2, (c + d) / 2
                if any(h[0] < m < h[1] and h[2] < n < h[3] for h in holes): continue
                q = len(V); V += [tuple(o + ux * u + np.array([0, 0, v]) + nn * .012) for u, v in ((a, c), (b, c), (b, d), (a, d))]; U += [((pos[i][0] + u * k) / RES_, (pos[i][1] + v * k) / RES_) for u, v in ((a, c), (b, c), (b, d), (a, d))]; F.append((q, q + 1, q + 2, q + 3))
    me = D.meshes.new('low'); me.from_pydata(V, [], F); u = me.uv_layers.new(name='UVMap'); li = [l.vertex_index for l in me.loops]; u.data.foreach_set('uv', np.array(U, np.float32)[li].ravel()); me.update(); o = D.objects.new('low', me); WORK.collection.objects.link(o); log('  low', len(F), 'px/m %.0f' % k); return o
for nm, cn, args in (('INN', 'A2_INN_C', ('inn.py', 'BX, BY, UX', '# ---- 木構')), ('FARM', 'A2_FARM_C', ('farm.py', 'BX, BY, H =', 'window(WOOD', {'V2': False})), ('FARM2', 'A2_FARM2_C', ('farm.py', 'BX, BY, H =', 'window(WOOD', {'V2': True}))):
    RES_ = 4096 if nm == 'INN' else 2048; lo = low(rec(*args), 420.); hs = next(o for o in meshes(cn) if 'Wall' in o.name); hi = D.objects.new('hi', hs.data.copy()); WORK.collection.objects.link(hi); mt = hs.material_slots[0].material
    for kind in ('EMIT', 'NORMAL'):
        hi.data.materials[0] = emit(mt) if kind == 'EMIT' else mt; m = D.materials.new('lowm'); m.use_nodes = True; im = D.images.new('bk', RES_, RES_, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; [setattr(q, 'select', False) for q in m.node_tree.nodes]; n.select = True; m.node_tree.nodes.active = n; lo.data.materials.clear(); lo.data.materials.append(m)
        bpy.ops.object.select_all(action='DESELECT'); hi.select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active = lo; WORK.cycles.samples = 1 if kind == 'EMIT' else 8
        bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=.08, max_ray_distance=.18, margin=12, **(dict(normal_space='TANGENT') if kind == 'NORMAL' else {})); A = img_np(im).copy(); A[:, :, 3] = 1; save_png('wall_' + nm + ('' if kind == 'EMIT' else '_n'), A, srgb_=kind == 'EMIT'); D.images.remove(im)
    q = to_np(lo, {}); q.C[:] = 1; pk.kind(nm + '_wall', 'wall_' + nm, [q], coll_inst(cn), size=9., cull=.004, collide='mesh'); drop([hi, lo])
pk.done()
