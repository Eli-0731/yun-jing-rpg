# 由 house_upgrade.py 在存檔前 exec：8. 掛串、籃子、竹篩記成清單（村子用協作者成品擺）；9. 藤葉、花、盆栽換成真的葉子和花
for o in [o for o in bpy.data.objects if o.name.startswith('H18_Vine')] if SLOT != 'H18' else []: bpy.data.objects.remove(o, do_unlink=True)
# ---- 7b. 幾個怪東西：直立的脊瓦桿躺平、特大燈籠縮到正常大小 ----
for o in [o for o in bpy.data.objects if o.type == 'MESH' and base(o) == 'RidgeCap']:
    a, b = bb(o)
    if b.z - a.z > 2:
        rb = [bb(x) for x in bpy.data.objects if x.type == 'MESH' and base(x) == 'RidgeBase']; alongy = not rb or rb[0][1].y - rb[0][0].y > rb[0][1].x - rb[0][0].x; c = (a + b) / 2
        M = Matrix.Translation(c) @ Matrix.Rotation(math.pi / 2, 4, 'X' if alongy else 'Y') @ Matrix.Translation(-c); o.matrix_world = M @ o.matrix_world; bpy.context.view_layer.update(); print(SLOT, 'RIDGECAP FLAT')
for g in [o for o in bpy.data.objects if o.type == 'MESH' and base(o) == 'LanternGlow']:
    a, b = bb(g)
    if b.z - a.z > .8:
        c = (a + b) / 2; grp = [o for o in bpy.data.objects if o.type == 'MESH' and base(o) in ('LanternGlow', 'LanternCap', 'LanternGrid') and ((sum(bb(o), Vector()) / 2 - c).xy.length < .9)]
        top = max(bb(o)[1].z for o in grp); pv = Vector((c.x, c.y, top)); M = Matrix.Translation(pv) @ Matrix.Scale(.40, 4) @ Matrix.Translation(-pv)
        for o in grp: o.matrix_world = M @ o.matrix_world
        bpy.context.view_layer.update(); print(SLOT, 'LANTERN', len(grp))
DIM = json.load(open(A1 + 'team-assets/dims.json')); VB = 'village-houses-b/'; PROPS = []
def put(asset, loc, rz=0.0, s=1.0, tilt=0.0): PROPS.append([VB + asset + '_v001.glb', [round(v, 4) for v in loc], round(rz, 3), round(s, 3), round(tilt, 3)])
def kinds(p): return sorted(k for k in DIM if k.startswith(p))
GOODS = [k for k in DIM if k.startswith(('ST01_Beans', 'ST01_Rice', 'ST01_Herb', 'ST01_ChiliTray', 'ST01_Eggplant', 'ST01_Gourd', 'ST01_Radish', 'ST01_SweetPotato', 'ST01_Pumpkin', 'ST01_BambooShoot'))]
def fill(kk, loc, s):      # 竹盤、圓籃裡放貨（豆、米、藥材、瓜菜）
    tray = 'Tray' in kk; rad = DIM[kk][1][0] * s * (.86 if tray else .74)
    if R.random() > (.85 if tray else .55): return
    g = R.choice([k for k in GOODS if 'ChiliTray' not in k and (tray or 'Beans' in k or 'Rice' in k or 'Sweet' in k or 'Gourd' in k)]); gw = max(DIM[g][1][0], -DIM[g][0][0], DIM[g][1][1], -DIM[g][0][1])
    gs = min(1.25, rad / gw) if tray or not ('Beans' in g or 'Rice' in g) else rad / gw
    put(g, (loc[0], loc[1], loc[2] + (.022 * s if tray else DIM[kk][1][2] * s * .78)), R.uniform(0, 6.28), gs)
def outn(c):      # 靠哪面牆 → 朝外的方向
    best = None
    for w in WALL:
        k = 1 if w['ax'] == 'y' else 0; d = (c[k] - w['face']) * w['out']; u = c[1 - k]; um = max(abs(p[0]) for p in w['poly']) + .6
        if d > -.15 and abs(u) < um and (best is None or d < best[0]): best = (d, Vector((0, w['out'], 0)) if k else Vector((w['out'], 0, 0)), w)
    return best
def rzof(n): return math.atan2(n.y, n.x) + math.pi / 2


def cluster(names, r):
    obs = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(P) and base(o) in names]; C = []
    for o in obs:
        a, b = bb(o); c = (a + b) / 2
        for q in C:
            if math.hypot(q['c'].x - c.x, q['c'].y - c.y) < r and a.z < q['b'].z + .25 and b.z > q['a'].z - .25:
                q['a'] = Vector([min(q['a'][i], a[i]) for i in range(3)]); q['b'] = Vector([max(q['b'][i], b[i]) for i in range(3)]); q['c'] = (q['a'] + q['b']) / 2; q['o'].append(o); break
        else: C.append(dict(a=a, b=b, c=c, o=[o]))
    return C


for names, r, pre, hmin, hmax in ((('Chili',), .26, 'YP08_ChiliString', .6, 1.05), (('Corn', 'Husk'), .20, 'YP08_CornBunch', .55, .8), (('Bunch', 'BunchTip', 'Herb'), .24, 'YP08_HerbBundle', .5, .75)):
    ks = kinds(pre)
    for q in cluster(names, r):
        h = min(max(q['b'].z - q['a'].z, hmin), hmax); k = R.choice(ks); s = h / DIM[k][1][2]; s = min(max(s, .8), 1.45) * UP.get('hang_s', 1)      # 12/06 設計圖掛串特別大的房子（H09）
        wq = outn(q['c']); uu = (q['c'].x if abs(wq[1].y) > .5 else q['c'].y) if wq else 0
        if not (wq and wq[0] < .45 and any(h[0] - .05 < uu < h[1] + .05 and h[2] < q['c'].z < h[3] + .1 for h in wq[2]['holes'])):      # 貼牆的掛串不擋窗
            put(k, (q['c'].x, q['c'].y, q['b'].z + .05 - DIM[k][1][2] * s), R.uniform(0, 6.28), s)
        for o in q['o']: bpy.data.objects.remove(o, do_unlink=True)
for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(P)]:
    k = base(o)
    if k in ('SBsk', 'Bskt', 'HBsk', 'Basket', 'BeanBsk'):
        a, b = bb(o); c = (a + b) / 2; w_ = max(b.x - a.x, b.y - a.y)
        if k == 'HBsk': kk = R.choice(kinds('BK01_CarryBasket')); s = .75
        elif k == 'BeanBsk': kk = R.choice(kinds('BK01_ShallowTray')); s = w_ / (DIM[kk][1][0] * 2)
        else: kk = R.choice(kinds('BK01_RoundBasket') if k == 'Basket' or R.random() < .5 else kinds('BK01_ShallowTray')); s = min(1.1, w_ * (1.15 if k == 'Basket' else 1.05) / (DIM[kk][1][0] * 2))
        put(kk, (c.x, c.y, a.z if k != 'HBsk' else b.z - DIM[kk][1][2] * s), R.uniform(0, 6.28), s)
        if k != 'HBsk': fill(kk, (c.x, c.y, a.z), s)
        bpy.data.objects.remove(o, do_unlink=True)
for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0] and 'Bean' in o.data.materials[0].name]: bpy.data.objects.remove(o, do_unlink=True)
if any(base(o) == 'BargeBig' for o in bpy.data.objects):
    for o in [o for o in bpy.data.objects if base(o) == 'Barge']: bpy.data.objects.remove(o, do_unlink=True)
for o in [o for o in bpy.data.objects if o.type == 'MESH' and base(o) == 'StallArm']:      # 沒接到東西的直立短桿
    a, b = bb(o)
    if b.z - a.z > 1 and (b - a).xy.length < .2 and a.z > .9: bpy.data.objects.remove(o, do_unlink=True)
for o in [o for o in bpy.data.objects if o.type == 'MESH' and (base(o) == 'SieveRim' or o.name.startswith('Cylinder')) and o.data.materials and 'Straw' in o.data.materials[0].name]:   # 圓竹篩
    a, b = bb(o); c = (a + b) / 2; d = b - a; wd = max(d.x, d.y)
    if base(o) != 'SieveRim' and wd > .4:
        q = outn(c)
        if q:
            n = q[1]; kk = R.choice(kinds('YP08_Sieve')); s = min(1.35, max(1, wd / (DIM[kk][1][0] * 2))); lean = d.z < wd * 1.02 and min(d.x, d.y) > .12 and a.z < .5
            f = Vector(c); ki = 1 if abs(n.y) > .5 else 0; f[ki] = q[2]['face'] + n[ki] * (.05 if not lean else .24); f.z = c.z - DIM[kk][1][2] * s / 2 if not lean else max(0, a.z)
            put(kk, f, rzof(n), s, -.28 if lean else 0)
    bpy.data.objects.remove(o, do_unlink=True)

# ---- 9. 藤葉、花、盆栽 ----
LF = K.leaf_mat(P + 'VineLeaf', (.030, .062, .014), (.085, .145, .032), (.17, .23, .07), 4, .25, .5); PT = K.leaf_mat(P + 'Petal', (.60, .56, .55), (.78, .74, .72), (.5, .42, .4), 0, .35, .6)
def IVY(u): return max(.03, (math.sin(math.pi * min(1, u * .92 + .06)) ** .6) * (1.12 - .85 * u) * (1 + .16 * math.sin(u * 13)))


# 12/06 藤葉改用照片掃描常春藤（ambientCG LeafSet017，CC0，6 片：有蟲洞、乾邊、深淺不一），跟樹皮、石頭同等級
LTEX = 'D:/chengtian/tooling/textures/LeafSet017/LeafSet017_2K-JPG_'
LCELL = [(.04, .44, .67, .99), (.58, .92, .67, .99), (.04, .44, .32, .64), (.58, .92, .32, .64), (.04, .44, .01, .31), (.58, .92, .01, .31)]      # u0,u1,v0,v1（葉柄在下）
def photo_leaf_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    def img(k, col):
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(LTEX + k + '.jpg', check_existing=True)
        if not col: t.image.colorspace_settings.name = 'Non-Color'
        return t
    c = img('Color', True); o = img('Opacity', False); r = img('Roughness', False); nm = img('NormalGL', False)
    vc = N.new('ShaderNodeVertexColor'); vc.layer_name = 'Tint'
    mu = N.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs['Factor'].default_value = 1
    L.new(c.outputs['Color'], mu.inputs['A']); L.new(vc.outputs['Color'], mu.inputs['B'])
    L.new(mu.outputs['Result'], B.inputs['Base Color']); L.new(o.outputs['Color'], B.inputs['Alpha']); ra = N.new('ShaderNodeMath'); ra.operation = 'MULTIPLY_ADD'; ra.inputs[1].default_value = .5; ra.inputs[2].default_value = .45; L.new(r.outputs['Color'], ra.inputs[0]); L.new(ra.outputs[0], B.inputs['Roughness'])      # 陽光下不要一片銀白反光
    if 'Specular IOR Level' in B.inputs: B.inputs['Specular IOR Level'].default_value = .25
    nmap = N.new('ShaderNodeNormalMap'); nmap.inputs['Strength'].default_value = .8; L.new(nm.outputs['Color'], nmap.inputs['Color']); L.new(nmap.outputs['Normal'], B.inputs['Normal'])
    for k_, v_ in (('Subsurface Weight', 0.), ('Transmission Weight', .08)):      # 逆光透一點
        if k_ in B.inputs: B.inputs[k_].default_value = v_
    return m
LFP = photo_leaf_mat(P + 'VineLeafPhoto')


def leaves(pts, name, up=.35):            # pts＝[(位置, 朝外, 大小)]
    b = K.LeafBuf()
    for c, n, s in pts:
        t = Vector((-n.y, n.x, 0)); a = R.gauss(0, .75); al = (Vector((0, 0, -math.cos(a))) + t * math.sin(a) + n * R.uniform(.15, .7)).normalized(); sd = al.cross(n + Vector((0, 0, up))).normalized(); u_ = sd.cross(al)
        if u_.dot(n) < 0: u_ = -u_
        g = R.uniform(.85, 1.1); yl = R.random() < .06; t0 = (1.15 * g, 1.0 * g, .5 * g) if yl else (.82 * g, .95 * g, .62 * g)      # 照片葉偏淡，壓暖壓濃一點
        cell = R.choice(LCELL); s2 = s * 1.45; n0 = len(b.UV)
        b.leaf(c, al, sd, u_, s2, s2 * .5, lambda u: 1., .16, -.06, .14, t0, tuple(q * 1.05 for q in t0), 5, 4, R.uniform(-.25, .25))
        u0, u1, v0, v1 = cell
        b.UV[n0:] = [(u0 + (u1 - u0) * vv, v0 + (v1 - v0) * uu) for uu, vv in b.UV[n0:]]
    return b.build(name, LFP)


def blooms(pts, name, col):
    b = K.LeafBuf()
    for c, n, s in pts:
        d = (n + Vector((R.uniform(-.6, .6), R.uniform(-.6, .6), R.uniform(-.4, .8)))).normalized(); x = d.orthogonal().normalized(); y = d.cross(x); g = R.uniform(.8, 1.15)
        for k in range(5):
            a = 1.2566 * k; o2 = x * math.cos(a) + y * math.sin(a); al = (o2 + d * R.uniform(.1, .5)).normalized(); sd = d.cross(o2).normalized()
            b.leaf(c, al, sd, sd.cross(al) * -1, s, s * .42, K.OVAL, .15, .1, .1, tuple(q * g * .75 for q in col), tuple(q * g for q in col), 3, 2)
        b.leaf(c, d, x, y, s * .35, s * .10, K.OVAL, 0, 0, 0, (1.1, .8, .2), (1.1, .8, .2), 2, 1)
    return b.build(name, PT)


def islands(o):
    b = bmesh.new(); b.from_mesh(o.data); b.transform(o.matrix_world); seen = set(); out = []
    for v in b.verts:
        if v in seen: continue
        st = [v]; seen.add(v); g = []
        while st:
            q = st.pop(); g.append(q.co.copy())
            for e in q.link_edges:
                w_ = e.other_vert(q)
                if w_ not in seen: seen.add(w_); st.append(w_)
        c = sum(g, Vector()) / len(g); out.append((c, max((p - c).length for p in g)))
    b.free(); return out


FC = {'VineFlower': (.95, .50, .72), 'Bloom': (1.0, .78, .25)}; nb = 0; LPT = []; FLW = []      # FLW＝花團（位置、朝外、大小、顏色）
def fcol(o):
    m = o.data.materials[0] if o.data.materials else None; n = (m.name if m else '') .lower()
    if 'yellow' in n: return (1.0, .80, .18)   # 12/07 H11 黃花
    return (.62, .50, 1.0) if any(k in n for k in ('purple', 'violet', 'blue', 'lilac')) else (1.0, .52, .78)
for o in [o for o in bpy.data.objects if o.type == 'MESH' and (o.name.startswith(P) or o.name.startswith('H18_Vine')) and base(o) in ('VineLeaf', 'VineFlower', 'Bush', 'Bloom')]:
    k = base(o); isl = islands(o); nm = f'{P}{k}N{nb}'; nb += 1; pts = []
    if not isl: bpy.data.objects.remove(o, do_unlink=True); continue
    if k in ('VineLeaf', 'VineFlower'):
        for c, r_ in isl:
            q = outn(c)
            if k == 'VineFlower': FLW.append([c, None, r_, fcol(o)])
            if not q or q[0] > .6 or abs(c.x if abs(q[1].y) > .5 else c.y) > max(abs(p[0]) for p in q[2]['poly']) + .10 or not _pip((c.x if abs(q[1].y) > .5 else c.y) * .96, c.z + .22, q[2]['poly']) and c.z > 1.2: continue
            n = q[1]; t = Vector((-n.y, n.x, 0))
            u_ = c.x if abs(n.y) > .5 else c.y
            if k == 'VineLeaf' and any(h[0] + .12 < u_ < h[1] - .12 and h[2] + .1 < c.z < h[3] - .05 for h in q[2]['holes']): continue     # 窗、門上不長葉
            if k == 'VineFlower' and any(h[0] < u_ < h[1] and h[2] < c.z < h[3] for h in q[2]['holes']): continue
            if k == 'VineLeaf':
                LPT.append((c, n))
                for _ in range(3): pts.append((c + t * R.uniform(-.10, .10) + Vector((0, 0, R.uniform(-.10, .10))) + n * R.uniform(0, .07), n, max(.085, r_) * R.uniform(.6, 1.1)))
            else: FLW[-1][1] = n
    else:
        cc = sum((c for c, _ in isl), Vector()) / len(isl)
        for c, r_ in isl:
            n = Vector((c.x - cc.x, c.y - cc.y, 0)); n = n.normalized() if n.length > .01 else Vector((0, -1, 0))
            if k == 'Bush':
                for _ in range(5): pts.append((c + Vector((R.uniform(-.06, .06), R.uniform(-.06, .06), R.uniform(-.05, .05))), (n + Vector((R.uniform(-.8, .8), R.uniform(-.8, .8), 0))).normalized(), R.uniform(.06, .11)))
            else: pts.append((c + n * .04, n, R.uniform(.028, .04)))
    bpy.data.objects.remove(o, do_unlink=True)
    if pts: leaves(pts, nm, 1.2 if k == 'Bush' else .35) if k in ('VineLeaf', 'Bush') else blooms(pts, nm, FC[k])
if FLW and LPT:            # 一團四到七朵，長在葉子外面；原本在牆外的花移回牆上的藤
    by = {}; cen = [R.choice(LPT)[0] for _ in range(max(3, len(FLW) // 25))]
    LP2 = sorted(LPT, key=lambda p: min((p[0] - c).length for c in cen) + R.uniform(0, .25))[:max(8, int(len(LPT) * .55))]
    for c, n, r_, col in FLW:
        if n is None: c, n = R.choice(LP2)
        if noise.noise(c * 2.1 + Vector((3, 7, 1))) + R.uniform(-.22, .22) < .06 or R.random() < .30: continue      # 一片有花、一片全是葉
        t = Vector((-n.y, n.x, 0)); alt = R.random()
        if alt < .30: col = (.66, .52, 1.0)
        elif alt < .38: col = (1.0, .86, .92)
        for _ in range(R.randint(4, 7)):
            by.setdefault(col, []).append((c + t * R.gauss(0, .055) + Vector((0, 0, R.gauss(0, .065))) + n * R.uniform(.07, .16), n, min(.052, max(.034, r_ * .9)) * R.uniform(.8, 1.2)))
    for i, (col, pts) in enumerate(by.items()): blooms(pts, f'{P}VineFlowerN{nb + i}', col)
    nb += len(by); print(SLOT, 'FLOWER CLUSTERS', len(FLW), 'BLOOMS', sum(map(len, by.values())))
for o in [o for o in bpy.data.objects if o.type == 'MESH' and base(o) == 'VineStem']:      # 藤莖：橫過窗門的、長到牆外的切掉
    b = bmesh.new(); b.from_mesh(o.data); kill = []
    for v in b.verts:
        c = o.matrix_world @ v.co; q = outn(c); u_ = (c.x if abs(q[1].y) > .5 else c.y) if q else 0
        if not q or abs(u_) > max(abs(p[0]) for p in q[2]['poly']) + .03 or any(h[0] < u_ < h[1] and h[2] < c.z < h[3] for h in q[2]['holes']): kill.append(v)
    bmesh.ops.delete(b, geom=kill, context='VERTS'); b.to_mesh(o.data); b.free()
# 陶罐、布篷、燈籠的材質
pm = bpy.data.materials.new(P + 'Pottery'); N, L, B = K.nodes(pm); oc = N.new('ShaderNodeTexCoord').outputs['Object']; oi = N.new('ShaderNodeObjectInfo').outputs['Random']
c_ = K.ramp(N, L, K.nz(N, L, 5, 8, .65, None, oc), [(.3, (.030, .017, .011)), (.55, (.085, .043, .023)), (.75, (.16, .085, .045))]); c_ = K.mix(N, L, 1, c_, K.ramp(N, L, oi, [(0, (.55, .52, .5)), (.5, (1, 1, 1)), (1, (1.5, 1.35, 1.2))]), 'MULTIPLY')
c_ = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 26, 5, .6, None, oc), .62, .68), .5), c_, (.20, .16, .11)); L.new(c_, B.inputs['Base Color'])
L.new(K.ramp(N, L, K.nz(N, L, 4, 5, .6, None, oc), [(.35, (.28,) * 3), (.65, (.62,) * 3)]), B.inputs['Roughness']); L.new(K.bump(N, L, K.nz(N, L, 1, 4, .6, (3, 3, 60)), .35, .006), B.inputs['Normal'])
for m in bpy.data.materials:
    if m.name.startswith('QX_Pot') or m.name.startswith('H18_Pot'): m.user_remap(pm)
    elif 'Cloth' in m.name and m.use_nodes:
        N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); oc = N.new('ShaderNodeTexCoord').outputs['Object']; blue = 'Blue' in m.name
        c_ = K.ramp(N, L, K.nz(N, L, 1.4, 8, .65, None, oc), [(.32, (.018, .028, .062) if blue else (.30, .24, .165)), (.5, (.032, .048, .10) if blue else (.47, .40, .295)), (.7, (.065, .085, .15) if blue else (.58, .51, .39))])
        c_ = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, .9, 5, .7, (5, 1.2, 1.2), oc), .56, .72), .5), c_, (.55, .48, .4), 'MULTIPLY'); L.new(c_, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95
        wv = N.new('ShaderNodeTexWave'); wv.bands_direction = 'X'; wv.inputs['Scale'].default_value = 60; L.new(oc, wv.inputs['Vector']); w2 = N.new('ShaderNodeTexWave'); w2.bands_direction = 'DIAGONAL'; w2.inputs['Scale'].default_value = 45; L.new(oc, w2.inputs['Vector'])
        L.new(K.bump(N, L, K.mth(N, L, 'ADD', wv.outputs['Fac'], w2.outputs['Fac']), .25, .002), B.inputs['Normal'])
    elif 'Glow' in m.name and m.use_nodes:
        N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); oc = N.new('ShaderNodeTexCoord').outputs['Object']
        for nm_ in ('Base Color', 'Emission Color'):
            for l in list(B.inputs[nm_].links): L.remove(l)
        B.inputs['Base Color'].default_value = (.22, .09, .025, 1); L.new(K.ramp(N, L, K.nz(N, L, 4, 4, .6, None, oc), [(.3, (.8, .22, .02)), (.7, (1, .42, .06))]), B.inputs['Emission Color']); B.inputs['Emission Strength'].default_value = .75      # 12/06 白天也要看得出燈籠暖光
json.dump(PROPS, open(DST[:-6] + '_props.json', 'w')); print(SLOT, 'PROPS', len(PROPS), 'GREEN', nb)

# ---- 布篷、篷桿穿進屋簷的壓到簷下 ----
FAS = [bb(o) for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(P) and base(o).endswith('Fascia')]
for o in [o for o in bpy.data.objects if o.type == 'MESH' and base(o) in ('Canopy', 'StallArm', 'StallPost', 'CanopyTie', 'Rope')]:
    a, b = bb(o); q = outn((a + b) / 2)
    if not q: continue
    ki = 1 if abs(q[1].y) > .5 else 0; sg = q[1][ki]; f = [(x, y) for x, y in FAS if ((x[ki] + y[ki]) / 2) * sg > abs(q[2]['face']) + .2 and x[1 - ki] - .5 < (a[1 - ki] + b[1 - ki]) / 2 < y[1 - ki] + .5]
    if not f: continue
    zf = min(x.z for x, y in f) - .04; ye = max(max(abs(x[ki]), abs(y[ki])) for x, y in f) + .12; mi = o.matrix_world.inverted()
    grp = [[v for v in o.data.vertices]] if base(o) == 'Canopy' else None
    vs = [(v, o.matrix_world @ v.co) for v in o.data.vertices]
    if base(o) == 'Canopy':
        for v, c in vs:
            if abs(c[ki]) < ye and c.z > zf: c.z = zf; v.co = mi @ c
            elif c.z > zf: c.z = zf; v.co = mi @ c
    elif base(o) == 'StallArm':
        top = max(c.z for _, c in vs); cut = [x for x in vs if abs(abs(x[1][ki]) - min(abs(c[ki]) for _, c in vs)) < .2]
        zc = sum(c.z for _, c in cut) / len(cut)
        if zc > zf - .05:
            for v, c in cut: c.z -= zc - zf + .02; v.co = mi @ c
# ---- 10. 布篷前緣：一格一格的方塊邊改成一整條微微起伏的垂邊 ----
for o in bpy.data.objects:
    if o.type == 'MESH' and base(o) == 'Canopy':
        b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        low = [v for v in b.verts if v.is_boundary and len(v.link_faces) == 1 and any(abs(e.other_vert(v).co.z - v.co.z) > .15 for e in v.link_edges)]
        tops = {}
        for v in low:
            for e in v.link_edges:
                w_ = e.other_vert(v)
                if w_.co.z - v.co.z > .15: tops.setdefault(w_, []).append(v)
        for t, vs in tops.items():
            z = min(v.co.z for v in vs) if len(vs) == 1 else sum(v.co.z for v in vs) / len(vs)
            m = vs[0].co.copy(); m.z = z
            for v in vs: v.co = m
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4); bmesh.ops.subdivide_edges(b, edges=b.edges[:], cuts=1, use_grid_fill=True)
        for v in b.verts: v.co.z += .012 * noise.noise(v.co * 2.5); v.co.y += .01 * noise.noise(v.co * 3.5 + Vector((5, 5, 5)))
        for f in b.faces: f.smooth = True
        b.to_mesh(o.data); b.free(); s = o.modifiers.new('ss', 'SUBSURF'); s.levels = s.render_levels = 1
        while o.modifiers[0].type != 'SUBSURF': o.modifiers.move(len(o.modifiers) - 1, 0)

# ---- 11. 燈籠掛在上面的屋簷、布篷、樑底下，不穿過去 ----
bpy.context.view_layer.update(); LB = ('LanternGlow', 'LanternCap', 'LanternGrid', 'LanternCord'); CV = []
from mathutils.bvhtree import BVHTree
for o in bpy.data.objects:
    if o.type == 'MESH' and base(o) not in LB and 'Cord' not in o.name and any(k in o.name for k in ('Roof', 'Canopy', 'Beam', 'Porch', 'deck', 'pan', 'Eave', 'StallArm')):
        CV.append(BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [list(f.vertices) for f in o.data.polygons]))
HD = [BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices], [list(f.vertices) for f in o.data.polygons]) for o in bpy.data.objects if o.type == 'MESH' and base(o) != 'DoorBrace' and 'Door' in o.name and not any(k in o.name for k in ('DoorRing', 'DoorStud'))]
for g in [o for o in bpy.data.objects if o.type == 'MESH' and base(o) == 'LanternGlow']:
    a, b = bb(g); c = (a + b) / 2; grp = [o for o in bpy.data.objects if o.type == 'MESH' and base(o) in LB and (sum(bb(o), Vector()) / 2 - c).xy.length < max(.45, (b - a).x * .9)]
    body = [o for o in grp if base(o) != 'LanternCord']; cord = [o for o in grp if base(o) == 'LanternCord']; top = max(bb(o)[1].z for o in body); hs = [h[0].z for h in (t.ray_cast(Vector((c.x, c.y, 1.2)), Vector((0, 0, 1)), 4) for t in CV) if h[0]]
    if not hs:            # 上面沒東西可掛：往牆移到屋簷下
        q = outn(c)
        for i in range(1, 40):
            if not q: break
            d = -q[1] * .06 * i; hs = [h[0].z for h in (t.ray_cast(Vector((c.x + d.x, c.y + d.y, 1.2)), Vector((0, 0, 1)), 4) for t in CV) if h[0]]
            if hs:
                d = -q[1] * (.06 * i + .12)
                for o in grp: o.matrix_world = Matrix.Translation(d) @ o.matrix_world
                bpy.context.view_layer.update(); break
        if not hs: print(SLOT, 'LANTERN NOROOF', round(c.x, 2), round(c.y, 2), round(top, 2)); continue
    z = min(hs); dz = min(0, z - .12 - top)
    for o in body: o.matrix_world = Matrix.Translation((0, 0, dz)) @ o.matrix_world
    for o in cord:
        x, y = bb(o); mi = o.matrix_world.inverted(); zm = (x.z + y.z) / 2
        for v in o.data.vertices: q = o.matrix_world @ v.co; q.z = z + .02 if q.z > zm else top + dz - .02; v.co = mi @ q
    print(SLOT, 'LANTERN FIT', round(dz, 2), len(body), len(cord))
for o in [o for o in bpy.data.objects if o.type == 'MESH' and base(o) == 'DoorBrace']:      # 門罩斜撐：頂端頂在門罩底下，不穿出去
    vs = [o.matrix_world @ v.co for v in o.data.vertices]; zt = max(v.z for v in vs); tp = [v for v in vs if v.z > zt - .12]; c = sum(tp, Vector()) / len(tp)
    hs = [h[0].z for h in (t.ray_cast(Vector((c.x, c.y, 1.2)), Vector((0, 0, 1)), 4) for t in CV + HD) if h[0]]
    if hs and min(hs) - .03 < zt: o.matrix_world = Matrix.Translation((0, 0, min(hs) - .03 - zt)) @ o.matrix_world
# ---- 12. 竹竿：重做成有竹節、微彎、順向細紋的竹子（原本是圓柱貼稻草圖） ----
bmb = bpy.data.materials.new(P + 'Bamboo'); N, L, B = K.nodes(bmb); uvn = N.new('ShaderNodeUVMap').outputs[0]; at = N.new('ShaderNodeVertexColor'); at.layer_name = 'Node'; oi = N.new('ShaderNodeObjectInfo').outputs['Random']
c_ = K.ramp(N, L, K.nz(N, L, 1, 6, .62, (1.6, 34, 1), uvn), [(.28, (.20, .135, .055)), (.5, (.36, .265, .12)), (.72, (.50, .40, .21))])
c_ = K.mix(N, L, 1, c_, K.ramp(N, L, oi, [(0, (.62, .60, .58)), (.5, (.95, .95, .92)), (1, (.95, 1.04, .80))]), 'MULTIPLY')
c_ = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 1, 5, .7, (3, 12, 1), uvn), .60, .70), .55), c_, (.10, .060, .028))
sp = N.new('ShaderNodeSeparateColor'); L.new(at.outputs['Color'], sp.inputs[0])
c_ = K.mix(N, L, K.mth(N, L, 'MULTIPLY', sp.outputs[0], .75), c_, (.075, .045, .022)); c_ = K.mix(N, L, K.mth(N, L, 'MULTIPLY', sp.outputs[1], .45), c_, (.56, .52, .42)); L.new(c_, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .52
L.new(K.bump(N, L, K.nz(N, L, 1, 5, .6, (2, 90, 1), uvn), .3, .0015), B.inputs['Normal'])


def bamboo(name, a, b, r):
    ax = (b - a); ln = ax.length; ax.normalize(); x = ax.orthogonal().normalized(); y = ax.cross(x); NU = 14; ts = []; t = R.uniform(.06, .22)
    nd = []
    while t < ln - .04: nd.append(t); t += R.uniform(.24, .36)
    for q in nd: ts += [q - .05, q - .016, q - .006, q, q + .006, q + .016, q + .05]
    ts = sorted({round(q, 4) for q in ts + [0, ln] + [ln * i / 8 for i in range(9)] if 0 <= q <= ln}); sag = R.uniform(-.012, .012) * ln; sg2 = R.uniform(-.008, .008) * ln; vs, fs, uv, col = [], [], [], []
    for q in ts:
        d = min((abs(q - n_) for n_ in nd), default=1); bd = [q - n_ for n_ in nd if -.05 <= q - n_ < -.008]; k = math.sin(math.pi * q / ln); rr = r * (1.04 - .10 * q / ln) * (1 + .13 * math.exp(-(d / .009) ** 2)); o_ = a + ax * q + x * sag * k + y * sg2 * k
        for i in range(NU + 1):
            g = 6.28318 * i / NU; vs.append(o_ + (x * math.cos(g) + y * math.sin(g)) * rr); uv.append((q, g * r)); col.append((math.exp(-(d / .010) ** 2), 1.0 if bd else 0.0, 0, 1))
    m_ = NU + 1
    for j in range(len(ts) - 1):
        for i in range(NU): fs.append((j * m_ + i, j * m_ + i + 1, (j + 1) * m_ + i + 1, (j + 1) * m_ + i))
    fs += [tuple(range(NU))[::-1], tuple((len(ts) - 1) * m_ + i for i in range(NU))]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in vs], [], fs); u = me.uv_layers.new(name='UVMap'); ca = me.color_attributes.new('Node', 'FLOAT_COLOR', 'POINT')
    for l in me.loops: u.data[l.index].uv = uv[l.vertex_index]
    for i, c in enumerate(col): ca.data[i].color = c
    for f in me.polygons: f.use_smooth = len(f.vertices) == 4
    me.materials.append(bmb); o = bpy.data.objects.new(name, me); sc_ = bpy.context.scene.collection; sc_.objects.link(o); return o


nbm = 0
for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0] and 'Straw' in o.data.materials[0].name and 'Lantern' not in o.name]:
    V = [o.matrix_world @ v.co for v in o.data.vertices]
    if len(V) < 12: continue
    a_, b_ = bb(o); far = max(V, key=lambda p: (p - V[0]).length); e2 = max(V, key=lambda p: (p - far).length); ln = (far - e2).length
    if ln < .5: continue
    ax = (far - e2).normalized(); A_ = [p for p in V if (p - e2).dot(ax) < ln * .12]; B_ = [p for p in V if (far - p).dot(ax) < ln * .12]; ca_, cb_ = sum(A_, Vector()) / len(A_), sum(B_, Vector()) / len(B_); ax = (cb_ - ca_).normalized()
    r_ = max(((p - ca_) - ax * (p - ca_).dot(ax)).length for p in V)
    if r_ > ln * .12 or r_ > .12: continue
    nm = o.name; bpy.data.objects.remove(o, do_unlink=True); bamboo(nm, ca_, cb_, max(.014, r_ * .92)); nbm += 1
print(SLOT, 'BAMBOO', nbm)
