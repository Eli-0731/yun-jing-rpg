# 12/17 全村空草坪：每塊不同用途。由 village_zones.py 的 lawns 旗標執行（接在 verge 之後）
_l = open(ZD + 'lane.py', encoding='utf-8').read(); exec(compile(_l[:_l.index("c, f, pp, w, dd = frame(9)")], 'lane_defs', 'exec'))
_i = _l.index('def inp(x, y)'); exec(compile(_l[_i:_l.index('\n', _i)], 'inp_def', 'exec'))
_a, _b = _l.index("# ---------- 矮籬、石頭邊"), _l.index("fence((32.9, -59.7)"); exec(compile(_l[_a:_b].replace("ZONE_LANE_Fence", "ZONE_LAWN_Fence"), 'fence_defs', 'exec'))
_a = _l.index("BD = [me for me"); _b = _l.index("edge((29.0, -60.95)"); exec(compile(_l[_a:_b].replace("ZONE_LANE_Stone", "ZONE_LAWN_Stone"), 'edge_defs', 'exec'))
_a = _l.index("FR = [o for o"); _b = _l.index("for i, (x, y, s) in enumerate(((16.4"); exec(compile(_l[_a:_b], 'tree_defs', 'exec'))
L_ = _r.Random(1221); BX = []
for o in bpy.data.objects:      # 已經有東西的地方（草和地面不算）
    if o.type != 'MESH' or not o.data.polygons or o.name.startswith(('Ground', 'V_Ground', 'V_Road', 'V_Plaza', 'ZONE_VERGE', 'GT', 'V_Bamboo', 'Bamboo', 'FOREST', 'V_Forest', 'ZONE_EAST_V')): continue
    b = [o.matrix_world @ Vector(c) for c in o.bound_box]; x0, x1, y0, y1 = min(v.x for v in b), max(v.x for v in b), min(v.y for v in b), max(v.y for v in b)
    if x1 - x0 < 16 and y1 - y0 < 16 and min(v.z for v in b) < 4 and -60 < x0 < 62 and -100 < y0 < 40: BX.append((x0, x1, y0, y1, o.name))
RS = bpy.data.objects.get('V_RoadSurface'); from mathutils.kdtree import KDTree
rp_ = [RS.matrix_world @ v.co for v in list(RS.data.vertices)[::9]]; kdr = KDTree(len(rp_)); [kdr.insert((q.x, q.y, 0), i) for i, q in enumerate(rp_)]; kdr.balance()
def clear(x, y, r, road=.5):
    if kdr.find((x, y, 0))[2] < r * .6 + road: return False
    return not any(a - r < x < b + r and c - r < y < d + r for a, b, c, d, _ in BX)
def spot(x, y, r, reach=3.5, road=.5):      # 在想要的位置附近找真的空的點
    for k in range(400):
        q = reach * (k / 400) ** .5; a = k * 2.4; px, py = x + math.cos(a) * q, y + math.sin(a) * q
        if clear(px, py, r, road): BX.append((px - r, px + r, py - r, py + r, 'new')); return px, py
    print('LAWN no room', x, y, r, flush=True); return None
# 木芙蓉、柚子、樹、竹
FU = [bpy.data.objects[n] for n in ('ZONE_EAST_Furong_00', 'ZONE_EAST_Furong_01')]; PO = bpy.data.objects['ZONE_EAST_Pomelo_01']
PSM = sorted([o for o in bpy.data.objects if o.parent is None and re.search('Persimmon|Shi_|PK', o.name)], key=lambda o: o.name) if 're' in globals() else []
print('LAWN persimmon', [o.name for o in PSM][:6], flush=True); nt = 0
for x, y, r, kind, s in ((6.0, -35.2, 1.6, 'PO', .72), (35.4, -9.6, 2.0, 'W0', .78), (39.8, -19.0, 1.5, 'FU', 1.0), (32.6, -18.6, 1.3, 'FU', .9), (-38.6, 8.0, 1.5, 'W1', .78), (-37.2, -11.4, 1.3, 'FU', .95), (-18.6, -40.4, 1.5, 'PO', .7), (17.2, -61.6, 1.4, 'FU', .95), (-12.2, -71.6, 1.7, 'W2', .72), (-21.0, -68.6, 1.4, 'PO', .78), (-56.5, -13.0, 1.6, 'W1', .75), (-58.5, 14.0, 1.6, 'W2', .8), (7.4, -78.2, 1.4, 'FU', 1.0)):
    q = spot(x, y, r)
    if q: src = KD[int(kind[1]) % len(KD)] if kind[0] == 'W' else (PO if kind == 'PO' else FU[nt % 2]); tree(src, q[0], q[1], s * L_.uniform(.94, 1.06), 'ZONE_LAWN_Tree_%02d_%s' % (nt, kind)); nt += 1
# 菜園兩塊（主路東、主路西南），作物不同
def garden(nm, x, y, ang, win, beds, crops, ln, sx):
    hw = (win[1] - win[0]) / 2 * sx; R_ = max(ln / 2, hw); q = spot(x, y, R_ * .8, 3.0, .7)
    if not q: return
    c = Vector((*q, 0)); a = math.radians(ang); veg(nm, beds, crops, win[0], win[1], ln, c, a, sx); u, v = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)); P = [c + u * i * (ln / 2 + .45) + v * j * (hw + .4) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4):
        if i != 2: fence(P[i].xy, P[(i + 1) % 4].xy)
    O = [p_ + (p_ - c).normalized() * .35 for p_ in P]; edge(O[0].xy, O[1].xy, .12, .24); edge(O[1].xy, O[2].xy, .12, .24); print('LAWN garden', nm, [round(t, 1) for t in q], flush=True)
garden('C', 6.4, -41.6, 82, (-9.3, -4.2), ('Bed_01', 'Bed_02', 'Bed_03'), ('Scallion', 'SweetPotato', 'SweetPotatoStems', 'BokChoy'), 4.6, .62)
garden('D', -14.6, -77.6, 8, (5.85, 10.95), ('Bed_07', 'Bed_08', 'Bed_09'), ('Scallion', 'SweetPotato', 'SweetPotatoStems', 'BokChoy'), 5.6, .7)
for nm in ('V_Ground2', 'V_GroundCover', 'V_Ground2_E', 'V_GroundCover_E'):
    o = bpy.data.objects.get(nm)
    if o: bm = bmesh.new(); bm.from_mesh(o.data); kl = [v for v in bm.verts if inp(v.co.x, v.co.y)]; bmesh.ops.delete(bm, geom=kl, context='VERTS'); bm.to_mesh(o.data); bm.free()
# 野花、芒草、大石：每塊草坪一到兩叢
def lib(path, pref):
    with bpy.data.libraries.load(path, link=False) as (s_, d_): d_.objects = [q for q in s_.objects if q.startswith(pref)]
    G_ = {}
    for o in d_.objects:
        if o is not None and o.type == 'MESH' and o.parent: G_.setdefault(o.parent.name.split('.')[0], []).append((o.data, o.matrix_basis.copy()))
    return G_
F_, M_ = lib(ZD + 'ZN10_Flowers_v002.blend', 'QP01'), lib(ZD + 'ZN09_Miscanthus_v002.blend', 'QP02'); npz = 0
def put(G_, k, x, y, s):
    global npz
    Mx = Matrix.Translation((x, y, ground_z(x, y) - .02)) @ Matrix.Rotation(L_.uniform(0, 6.28), 4, 'Z') @ Matrix.Scale(s, 4)
    for me, mw in G_[k]: o = bpy.data.objects.new('ZONE_LAWN_Pl_%04d' % npz, me); sc.collection.objects.link(o); o.matrix_world = Mx @ mw; npz += 1
kd = lambda w: [k for k in F_ if w in k]
for x, y, r, n_, w_ in ((35, -14, 2.4, 26, 'Purple'), (38.5, -7.5, 2.0, 18, 'Yellow'), (30.5, -13, 1.6, 12, 'Ball'), (5.2, -46.5, 1.5, 12, 'Pink'), (-35, -7.5, 2.2, 22, 'Ball'), (-31, 3.5, 2.0, 16, 'Purple'), (-16, -44, 1.8, 14, 'Yellow'), (16.4, -58.2, 1.5, 10, 'Purple'), (-8.5, -75, 1.8, 14, 'Purple'), (-24, -73, 2.4, 20, 'Yellow'), (9, -74, 1.5, 10, 'Ball'), (-57, -6, 2.2, 16, 'Yellow'), (-56, 18, 2.0, 14, 'Pink')):
    for _ in range(n_):
        a, q = L_.uniform(0, 6.28), r * abs(L_.gauss(0, .5)); px, py = x + math.cos(a) * q * 1.4, y + math.sin(a) * q
        if clear(px, py, .3, .3): put(F_, L_.choice(kd(w_)), px, py, L_.uniform(.75, 1.15))
nk = 0
for x, y, s in ((33.2, -11.8, .75), (37.6, -16.6, .9), (-34.6, -5.0, .85), (-38.6, -9.0, .65), (-17.2, -42.6, .6), (-22.5, -71.0, .8), (16.0, -59.8, .55), (-55.2, -9.4, .8)):
    q = spot(x, y, s * .9, 1.8, .4)
    if not q: continue
    for k in range(L_.randrange(2, 4)):
        s2 = s if k == 0 else s * L_.uniform(.3, .55); a = L_.uniform(0, 6.28); d = 0 if k == 0 else s * 1.3; px, py = q[0] + math.cos(a) * d, q[1] + math.sin(a) * d; o = bpy.data.objects.new('ZONE_LAWN_Rock_%02d' % nk, L_.choice(BD)); sc.collection.objects.link(o); nk += 1; o.scale = (s2, s2 * .9, s2 * .8); o.rotation_euler = (L_.uniform(-.2, .2), L_.uniform(-.2, .2), L_.uniform(0, 6.28)); o.location = (px, py, ground_z(px, py) + s2 * .12)
    if L_.random() < .6: put(M_, L_.choice([k for k in M_ if 'Winter' not in k]), q[0] + s * 1.2, q[1] + s * .6, L_.uniform(.7, 1))
# ---------- 樹幹裡藏著的範本（舊樟樹、竹叢）隱藏；矮石牆頂的青苔壓暗、不要鋪滿 ----------
hd = 0
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.startswith(('TR03_', 'Bamboo_Clump')):
        q = sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8
        if abs(q.x) < 2 and abs(q.y) < 2: o.hide_render = True; o.hide_set(True); hd += 1
m = bpy.data.materials['QX_StoneScan']
for q in m.node_tree.nodes:
    if q.type == 'MIX_RGB':
        for i in q.inputs:
            if i.type == 'RGBA' and not i.is_linked and abs(i.default_value[1] - .15) < .01: i.default_value = (.060, .066, .028, 1)
    if q.type == 'VALTORGB' and q.color_ramp.elements[0].color[0] < .01 and q.color_ramp.elements[-1].color[0] > .99: q.color_ramp.elements[-1].color = (.55, .55, .55, 1)
for m in bpy.data.materials:
    if m.name.startswith('ZN04_ScallionLeaf') and m.node_tree:
        for q in m.node_tree.nodes:
            if q.type == 'MIX' and q.data_type == 'RGBA':
                for i in q.inputs:
                    if i.type == 'RGBA' and not i.is_linked and .4 < i.default_value[0] < .75: i.default_value = (.34, .36, .27, 1)
print('LAWN hidden protos', hd, flush=True)
print('LAWN trees', nt, 'plants', npz, 'rocks', nk, 'fence', nf, 'DONE', flush=True)
