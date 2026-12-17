# 12/17 地面材質（草稀處露出泥土，不再是平的薄荷綠）、溪邊石牆頂的植物、村北路旁。由 village_zones.py 的 banks 旗標執行（接在 plaza2 之後）
_w = open(ZD + 'lawns.py', encoding='utf-8').read(); exec(compile(_w[:_w.index("# 木芙蓉、柚子、樹、竹")], 'lawn_defs', 'exec')); L_ = _r.Random(1223)
# ---------- 地面：只改偏綠的地方 ----------
m = bpy.data.materials['Ground']; N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); s = B.inputs['Base Color'].links[0].from_socket; img = next(n for n in N if n.type == 'TEX_IMAGE' and 'diff' in n.image.name); vc = next(n for n in N if n.type == 'VERTEX_COLOR')
def new(t, **k):
    q = N.new(t)
    for a, b in k.items(): setattr(q, a, b)
    return q
def rmix(f, a, b, mode='MIX'):
    q = new('ShaderNodeMix', data_type='RGBA', blend_type=mode); fi = next(i for i in q.inputs if i.type == 'VALUE'); ci = [i for i in q.inputs if i.type == 'RGBA']
    (setattr(fi, 'default_value', f) if isinstance(f, (int, float)) else L.new(f, fi))
    for i, v in zip(ci, (a, b)): (setattr(i, 'default_value', v) if isinstance(v, tuple) else L.new(v, i))
    return next(o for o in q.outputs if o.type == 'RGBA')
def mrange(src, a, b, c=0., d=1.): q = new('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); q.inputs['From Min'].default_value, q.inputs['From Max'].default_value, q.inputs['To Min'].default_value, q.inputs['To Max'].default_value = a, b, c, d; L.new(src, q.inputs['Value']); return q.outputs[0]
def math2(op, a, b): q = new('ShaderNodeMath', operation=op); [L.new(v, q.inputs[i]) if not isinstance(v, (int, float)) else setattr(q.inputs[i], 'default_value', v) for i, v in enumerate((a, b))]; return q.outputs[0]
ge = new('ShaderNodeNewGeometry')
def nz(sc_, det): q = new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = sc_; q.inputs['Detail'].default_value = det; L.new(ge.outputs['Position'], q.inputs['Vector']); return q.outputs[0]
sc3 = new('ShaderNodeSeparateColor'); L.new(vc.outputs['Color'], sc3.inputs[0]); green = mrange(math2('SUBTRACT', sc3.outputs[1], math2('MULTIPLY', sc3.outputs[0], .8)), .0, .018); B.inputs['Specular IOR Level'].default_value = .12      # 綠比紅多多少
hs = new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .82; hs.inputs['Value'].default_value = .62; L.new(s, hs.inputs['Color'])
earth = rmix(1., img.outputs['Color'], (.62, .56, .42, 1), 'MULTIPLY'); patch = math2('MULTIPLY', mrange(nz(.55, 6), .36, .60, .25, .85), mrange(nz(9, 5), .34, .60, .45, 1.))
L.new(rmix(green, s, rmix(patch, hs.outputs['Color'], earth)), B.inputs['Base Color'])
# ---------- 溪邊石牆：找到排石頭的點，頂層石頭後面長草和花 ----------
def lib(path, pref):
    with bpy.data.libraries.load(path, link=False) as (s_, d_): d_.objects = [q for q in s_.objects if q.startswith(pref)]
    G_ = {}
    for o in d_.objects:
        if o is not None and o.type == 'MESH' and o.parent: G_.setdefault(o.parent.name.split('.')[0], []).append((o.data, o.matrix_basis.copy()))
    return G_
FL, MS = lib(ZD + 'ZN10_Flowers_v002.blend', 'QP01'), lib(ZD + 'ZN09_Miscanthus_v002.blend', 'QP02'); KS = sorted(FL); PR = sorted(bpy.data.collections['VG_Protos'].objects, key=lambda o: o.name); MID, TALL = [PR[i] for i in (6, 7, 8, 9, 10, 20)], [PR[i] for i in (11, 12, 13, 19, 21)]; nq = 0
def put(ms, x, y, z, s):
    global nq
    Mx = Matrix.Translation((x, y, z)) @ Matrix.Rotation(L_.uniform(0, 6.283), 4, 'Z') @ Matrix.Scale(s, 4)
    for me, mw in ms: o = bpy.data.objects.new('ZONE_BANK_%05d' % nq, me); sc.collection.objects.link(o); o.matrix_world = Mx @ mw; nq += 1
one = lambda o: [(o.data, Matrix.Identity(4))]
CK = [(-118, 155), (-96, 112), (-78, 75), (-62, 42), (-51, 10), (-46, -20), (-40, -50), (-34, -80), (-42, -110)]
def ck(x, y):      # 離溪中線多遠、往岸上的方向
    best = (1e9, None)
    for (ax, ay), (bx, by) in zip(CK, CK[1:]):
        dx, dy = bx - ax, by - ay; t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy))); qx, qy = x - ax - t * dx, y - ay - t * dy; d = math.hypot(qx, qy)
        if d < best[0]: best = (d, (qx / max(d, 1e-6), qy / max(d, 1e-6)))
    return best
BR = (-46.3, -18); src = []
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render or not any(q.type == 'NODES' for q in o.modifiers) or o.data.polygons or o.name.startswith(('V_Ground', 'ZONE_EAST', 'V_Road')): continue
    for q in o.modifiers:
        if q.type == 'NODES' and q.node_group:
            for n in q.node_group.nodes:
                if n.type == 'COLLECTION_INFO' and n.inputs[0].default_value and any(re.match(r'^b\d\d', p.name) for p in n.inputs[0].default_value.objects): src.append(o)
print('BANK stone clouds', [(o.name, len(o.data.vertices)) for o in src], flush=True); cn = [0, 0]; used = {}; why = {}
def no(k): why[k] = why.get(k, 0) + 1
from collections import Counter; hitn = Counter()
BX2 = [q for q in BX if q[1] - q[0] < 9 and q[3] - q[2] < 9 and not re.match(r'^(V_|QP02|QP01|GREEN|WAYSIDE|ZONE_BANK|ZN17|ZN03|ISL|SH|VG04|TR06|UG)', q[4])]
for o in src:
    for v in o.data.vertices:
        p = o.matrix_world @ v.co
        if not (-84 < p.y < 66): continue
        d, dr = ck(p.x, p.y)
        if math.hypot(p.x - BR[0], p.y - BR[1]) < 3.4 or d > 9: no('far'); continue
        t_ = 0.; qx, qy = p.x, p.y      # 從石頭往岸上走到地面平了為止
        while t_ < 3 and ground_z(qx, qy) < -.16: t_ += .12; qx, qy = p.x + dr[0] * t_, p.y + dr[1] * t_
        if t_ >= 3: no('no top'); continue
        p = Vector((qx, qy, ground_z(qx, qy)))
        v_ = noise.noise(Vector((p.x * .33, p.y * .33, 6)))
        if L_.random() > .80 + v_ * 1.1: continue
        off = L_.uniform(-.22, .5); x, y = p.x + dr[0] * off, p.y + dr[1] * off; gz = ground_z(x, y); k = (int(x / .45), int(y / .45))
        if gz < -.5: no('gz'); continue
        if used.get(k, 0) > 2: no('used'); continue
        if kdr.find((x, y, 0))[2] < .5: no('road'); continue
        h_ = next((q[4] for q in BX2 if q[0] < x < q[1] and q[2] < y < q[3]), None)
        if h_: hitn[h_[:24]] += 1; no('box'); continue
        used[k] = used.get(k, 0) + 1; z = max(gz, min(p.z, gz + .12)) - .02; r_ = L_.random()
        if r_ < .10 + max(0, v_) * .35: put(FL[KS[int((noise.noise(Vector((x * .12, y * .12, 3))) * .5 + .5) * 2.3 * len(KS)) % len(KS)]], x, y, z, L_.uniform(.65, 1.05)); cn[1] += 1
        elif r_ > .965: put(MS[L_.choice([q for q in MS if 'Winter' not in q])], x, y, z, L_.uniform(.6, .95))
        else: put(one(L_.choice(TALL if L_.random() < .55 else MID)), x, y, z, L_.uniform(1.5, 2.7)); cn[0] += 1
print('BANK plants', cn, why, hitn.most_common(12), flush=True)
# ---------- 村北路旁 ----------
FU = [bpy.data.objects[n] for n in ('ZONE_EAST_Furong_00', 'ZONE_EAST_Furong_01')]; PO = bpy.data.objects['ZONE_EAST_Pomelo_01']; nt = 0
for x, y, r, kind, s in ((-1.6, 30.5, 1.4, 0, .95), (11.4, 33.5, 1.6, 2, .75), (0.5, 40.6, 1.3, 1, .9), (14.5, 25.5, 1.8, 3, .75), (-9.5, 33.5, 1.8, 3, .78)):
    q = spot(x, y, r)
    if q: tree((FU[0], FU[1], PO, KD[1 % len(KD)])[kind], q[0], q[1], s, 'ZONE_BANK_Tree_%d' % nt); nt += 1
for x, y, r, n_, w_ in ((9.6, 27.5, 1.8, 16, 'Purple'), (-1.5, 25.8, 1.6, 12, 'Yellow'), (0, 35.5, 1.6, 12, 'Ball'), (10.2, 38.5, 1.6, 12, 'Purple'), (9.5, 57, 1.8, 14, 'Yellow'), (0.5, 60, 1.6, 12, 'Ball')):
    for _ in range(n_):
        a, q = L_.uniform(0, 6.28), r * abs(L_.gauss(0, .5)); px, py = x + math.cos(a) * q * 1.4, y + math.sin(a) * q
        if clear(px, py, .3, .3): put(FL[L_.choice([k for k in KS if w_ in k])], px, py, ground_z(px, py) - .02, L_.uniform(.75, 1.1))
print('BANK trees', nt, 'objects', nq, 'DONE', flush=True)
