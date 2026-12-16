# ---- 12/05 大樟樹換回 11/30 z1nnz 通過的 cp50 原樣（高解析）：細葉、看得到紋路的樹皮、根埋在土裡並垂過樹台。台面補草、苔、小花；樹蔭下補反光 ----
_ct0 = time.time(); CHI = 'D:/chengtian/4-素材與快取/bark-sample/camphor_hi.blend'
if __import__('os').environ.get('GT_NEW') and bpy.data.collections.get('GT_CamphorHi'):   # 12/08 試放新樹：先拿掉存檔裡的舊樹、台面草、樹蔭補光
    _oc = bpy.data.collections['GT_CamphorHi']
    for o in list(_oc.objects) + [o for o in bpy.data.objects if o.name.startswith(('CamphorBounce', 'V_TerraceGreen'))]: bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(_oc)
if 'CrownLeaves' not in bpy.data.objects:
    for o in [o for o in bpy.data.objects if o.name.startswith('GT02_ElderCamphor')]: bpy.data.objects.remove(o, do_unlink=True)
    _GTN = __import__('os').environ.get('GT_NEW')   # 12/08 新樟樹（camphor_natural.py K，樹幹通到頂）試放：GT_NEW=broadleaf_K_n11.blend
    with bpy.data.libraries.load(_GTN or CHI, link=False) as (a_, b_):
        if _GTN: b_.objects = [n for n in a_.objects if n.startswith(('Limb', 'Twigs', 'Leaves'))]
        else: b_.objects = [n for n in a_.objects if n.startswith(('Root', 'Fib', 'Strand', 'Core', 'Burl', 'Small', 'Br', 'Gap', 'Center', 'Crown', 'Limb', 'Twig', 'Thin', 'Fine', 'Snake', 'Knot')) and not n.startswith(('CrownWoodG', 'CrownLeavesG'))]
    GCO = bpy.data.collections.new('GT_CamphorHi'); sc.collection.children.link(GCO)
    for o in b_.objects:
        if o and o.type == 'MESH': GCO.objects.link(o)
        elif o: bpy.data.objects.remove(o)
    if _GTN:
        _tp = bpy.data.objects['PZ01_Top']; _zt = max((_tp.matrix_world @ v.co).z for v in _tp.data.vertices if (_tp.matrix_world @ v.co).xy.length < 2.5)
        for o in GCO.objects: o.location.z += _zt
        print('GT_NEW placed, terrace top', round(_zt, 2), flush=True)
    bpy.context.view_layer.update(); print('CAMPHOR HI', len(GCO.objects), sum(len(o.data.polygons) for o in GCO.objects), [m.name for m in {m for o in GCO.objects for m in o.data.materials if m}], round(time.time() - _ct0), flush=True)
    miss = [i.filepath for i in bpy.data.images if i.source == 'FILE' and 'willow' in i.filepath and not __import__('os').path.exists(bpy.path.abspath(i.filepath))]; print('BARK MISSING', miss)
    bo_ = bpy.data.objects['PZ02_Benches']; c = np.empty(len(bo_.data.vertices) * 3, np.float32); bo_.data.vertices.foreach_get('co', c); c = c.reshape(-1, 3); an = np.degrees(np.arctan2(c[:, 1], c[:, 0]))      # 石椅讓開爬出來的根
    for lo_, hi_, rt in ((-157, -143, -9), (-120, -107, -27)):
        m = (an > lo_) & (an < hi_); t = math.radians(rt); x_, y_ = c[m, 0].copy(), c[m, 1].copy(); c[m, 0], c[m, 1] = x_ * math.cos(t) - y_ * math.sin(t), x_ * math.sin(t) + y_ * math.cos(t)
    bo_.data.vertices.foreach_set('co', c.ravel()); bo_.data.update()
    # 露在土面上的空心斷口：把根尖往土裡彎進去
    import bmesh
    tp_ = bpy.data.objects['PZ01_Top']; TT = BVHTree.FromPolygons([tp_.matrix_world @ v.co for v in tp_.data.vertices], [tuple(p.vertices) for p in tp_.data.polygons]); nt = 0
    def soil(x, y): h = TT.ray_cast(Vector((x, y, 5)), Vector((0, 0, -1)))[0] if math.hypot(x, y) < 9.4 else None; return h.z if h else .02
    # z1nnz 12/05「根都戳出去了」：根在石牆裡面就鑽進土裡；只留他喜歡那張圖左前方的兩條（RootX11、12），從牆頂上面爬過去
    def ss_(a, b, v): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
    for o in GCO.objects:
        if not o.name.startswith(('Root', 'Small', 'Fib', 'Strand')): continue
        me = o.data; c = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', c); c = c.reshape(-1, 3); Mo = np.array(o.matrix_world); wz = c @ Mo[:3, :3].T + Mo[:3, 3]; r_ = np.hypot(wz[:, 0], wz[:, 1]); lo = 1 - ss_(2.0, 3.2, wz[:, 2])
        if not ((r_ > 8.0) & (lo > 0)).any(): continue
        if o.name in ('RootX11', 'RootX12'): dz = .8 * (ss_(9.5, 10.5, r_) - ss_(10.15, 11.4, r_)) + .30 * ss_(8, 9, r_) * (1 - ss_(10.2, 11.2, r_)) - .8 * ss_(11.0, 12.1, r_)
        else: dz = -1.9 * ss_(7.9, 9.15, r_)
        wz[:, 2] += dz * lo; me.vertices.foreach_set('co', ((wz - Mo[:3, 3]) @ np.linalg.inv(Mo[:3, :3]).T).astype(np.float32).ravel()); me.update()
    for o in GCO.objects:
        if not o.name.startswith(('Root', 'Small', 'Fib', 'Strand')): continue
        me = o.data; nv_ = len(me.vertices); c = np.empty(nv_ * 3, np.float32); me.vertices.foreach_get('co', c); c = c.reshape(-1, 3); Mo = np.array(o.matrix_world); wz = c @ Mo[:3, :3].T + Mo[:3, 3]
        le = np.empty(len(me.loops), np.int32); me.loops.foreach_get('edge_index', le); cnt = np.bincount(le, minlength=len(me.edges)); ev = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', ev); be = ev.reshape(-1, 2)[cnt == 1]
        if not len(be): continue
        adj = {}
        for a, b in be.tolist(): adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
        seen = set(); ch = False
        for s0 in adj:
            if s0 in seen: continue
            st_ = [s0]; seen.add(s0); lp = []
            while st_:
                v = st_.pop(); lp.append(v)
                for q in adj[v]:
                    if q not in seen: seen.add(q); st_.append(q)
            P_ = wz[lp]; cc = P_.mean(0); rd = float(np.linalg.norm(P_ - cc, axis=1).max())
            if rd > .75 or cc[2] > 2.6 or math.hypot(cc[0], cc[1]) < 3.2: continue
            over = float(P_[:, 2].max()) - soil(float(cc[0]), float(cc[1]))
            if over < .0: continue
            R_ = max(1.1, rd * 3.5); d = np.linalg.norm(wz - cc, axis=1); w = np.clip(1 - d / R_, 0, 1); w = w * w * (3 - 2 * w); wz[:, 2] -= w * (over + .07); ch = True; nt += 1
        if ch: c2 = (wz - Mo[:3, 3]) @ np.linalg.inv(Mo[:3, :3]).T; me.vertices.foreach_set('co', c2.astype(np.float32).ravel()); me.update()
    print('ROOT TIPS', nt, round(time.time() - _ct0), flush=True)
    # 葉：不要反白，逆光會透；樹皮亮一點、暖一點
    for m in {m for o in GCO.objects for m in o.data.materials if m}:
        N, L = m.node_tree.nodes, m.node_tree.links; B = next(q for q in N if q.type == 'BSDF_PRINCIPLED'); ip = B.inputs['Base Color']; lf = m.name.startswith('Leaf'); src = ip.links[0].from_socket if ip.is_linked else tuple(ip.default_value)[:3]; c = K.mix(N, L, 1, src, (1.22, 1.19, 1.10) if lf else (1.36, 1.28, 1.16), 'MULTIPLY'); L.new(c, ip)
        if lf:
            B.inputs['Specular IOR Level'].default_value = .14; B.inputs['Roughness'].default_value = .68; B.inputs['Transmission Weight'].default_value = 0; tr = N.new('ShaderNodeBsdfTranslucent'); L.new(K.mix(N, L, 1, c, (1.5, 1.45, .8), 'MULTIPLY'), tr.inputs[0]); ms = N.new('ShaderNodeMixShader'); ms.inputs[0].default_value = .42; ot = next(q for q in N if q.type == 'OUTPUT_MATERIAL' and q.is_active_output); L.new(B.outputs[0], ms.inputs[1]); L.new(tr.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], ot.inputs[0])
    # 台面：根以外的地方長草、蕨、小花
    VV, FF, nb = [], [], 0
    for o in GCO.objects:
        if o.name.startswith('Crown') or min((o.matrix_world @ Vector(v)).z for v in o.bound_box) > 2.2: continue
        me = o.data; c = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', c); M_ = np.array(o.matrix_world); c = c.reshape(-1, 3) @ M_[:3, :3].T + M_[:3, 3]; ok = c[:, 2] < 2.4
        f = [tuple(p.vertices) for p in me.polygons if ok[p.vertices[0]]]; VV.append(c); FF += [tuple(i + nb for i in q) for q in f]; nb += len(c)
    RT = BVHTree.FromPolygons([tuple(v) for v in np.concatenate(VV)], FF); G3 = []; D_ = Vector((0, 0, -1)); CR_ = random.Random(77)
    for _ in range(11000):
        r_, a_ = 9.35 * math.sqrt(CR_.random()), CR_.uniform(0, 6.283); x, y = r_ * math.cos(a_), r_ * math.sin(a_); h = TT.ray_cast(Vector((x, y, 5)), D_)[0]
        if not h: continue
        q = RT.ray_cast(Vector((x, y, 2.4)), D_)[0]
        if q and q.z > h.z - .02: continue
        n_ = noise.noise(Vector((x * .45, y * .45, 3))); near = RT.find_nearest(h, .5)[0]; t = CR_.random()
        if t < .55 and n_ > -.25: G3.append((x, y, h.z - .015, CR_.uniform(0, 6.28), CR_.uniform(.7, 1.15), CR_.randrange(0, 9)))
        elif t < .70 and near: G3.append((x, y, h.z - .02, CR_.uniform(0, 6.28), CR_.uniform(.5, .85), CR_.randrange(13, 19)))
        elif t < .76 and n_ > .05: G3.append((x, y, h.z - .015, CR_.uniform(0, 6.28), CR_.uniform(.7, 1.1), CR_.randrange(19, 27)))
        elif t < .79: G3.append((x, y, h.z - .02, CR_.uniform(0, 6.28), CR_.uniform(.6, .9), CR_.randrange(9, 13)))
    scatter('V_TerraceGreen', G3, LC); print('TERRACE', len(G3), round(time.time() - _ct0), flush=True)
    # 樹蔭下：石板反上來的暖光（看不見的柔光）
    for k in range(6):
        a = 6.283 * (k + .5) / 6; l_ = bpy.data.lights.new(f'CamphorBounce{k}', 'POINT'); l_.shadow_soft_size = 2.5; l_.energy = 800; l_.color = (1, .90, .74); l_.specular_factor = 0; o = bpy.data.objects.new(l_.name, l_); sc.collection.objects.link(o); o.location = (14 * math.cos(a), 14 * math.sin(a), 3.6); o.rotation_euler = (Vector((0, 0, 11)) - o.location).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; o.visible_glossy = False
