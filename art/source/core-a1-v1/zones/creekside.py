# 12/18 溪岸：不再像筆直水溝。牆頂平石板變參差、石頭變舊長苔、水邊堆大石塊、石縫和牆頭長草灌木往水面垂。village_zones.py 的 creek 旗標（從 l32 接著做）
_w = open(ZD + 'lawns.py', encoding='utf-8').read(); exec(compile(_w[:_w.index("# 木芙蓉、柚子、樹、竹")], 'lawn_defs', 'exec')); L_ = _r.Random(1218)
_b = open(ZD + 'banks.py', encoding='utf-8').read(); _q = lambda a, b: exec(compile(_b[_b.index(a):_b.index(b)], 'banks_part', 'exec'), globals())
m = bpy.data.materials['V_BankStone']; N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); s = B.inputs['Base Color'].links[0].from_socket
_q("def new(t", "sc3 = new("); _q("def lib(path", "BR = ("); nq = 50000; BR = (-46.3, -18)
BX2 = [q for q in BX if q[1] - q[0] < 9 and q[3] - q[2] < 9 and not re.match(r'^(V_(?!Wash|Laundry|Cloth)|QP02|QP01|GREEN|WAYSIDE|ZONE_BANK|ZN17|ZN03|ISL|ZONE_ISL|SH|VG04|TR06|UG|MARKETP_\d+_MS03_Lines)', q[4])]
inbox = lambda x, y, e=0.: any(q[0] - e < x < q[1] + e and q[2] - e < y < q[3] + e for q in BX2)
# ---------- 石頭材質：深一點、暖一點、朝上的面長苔 ----------
sx = new('ShaderNodeSeparateXYZ'); L.new(ge.outputs['Normal'], sx.inputs[0]); up = mrange(sx.outputs[2], .25, .8); mo = math2('MULTIPLY', math2('MULTIPLY', up, mrange(nz(1.1, 6), .40, .56)), mrange(nz(22, 4), .30, .58, .35, 1.))
old = rmix(mrange(nz(.7, 5), .35, .65), (.42, .39, .33, 1), (.74, .70, .60, 1)); L.new(rmix(math2('MULTIPLY', mo, .88), rmix(1., s, old, 'MULTIPLY'), rmix(nz(14, 3), (.030, .048, .012, 1), (.105, .125, .035, 1))), B.inputs['Base Color'])
# ---------- 牆頂石板：一段一段缺、歪、高低不齊 ----------
o = bpy.data.objects['V_BankWall']; me = o.data; S_, R_, I_ = me.attributes['siz'].data, me.attributes['rot'].data, me.attributes['pid'].data; W = []; cut = capn = 0
for i, v in enumerate(me.vertices):
    p = o.matrix_world @ v.co; d, dr = ck(p.x, p.y); n_ = noise.noise(Vector((p.x * .22, p.y * .22, 4))); W.append((p.copy(), dr, n_, I_[i].value >= 14))
    if W[-1][3]:
        capn += 1
        if L_.random() < .46 + n_ * 1.5: S_[i].value = .001; cut += 1; continue
        S_[i].value *= L_.uniform(.74, 1.16); a = R_[i].vector; R_[i].vector = (a[0] + L_.gauss(0, .07), a[1] + L_.gauss(0, .07), a[2] + L_.gauss(0, .20)); v.co.z -= L_.uniform(0, .10); v.co.x += L_.gauss(0, .05); v.co.y += L_.gauss(0, .05)
    else: a = R_[i].vector; R_[i].vector = (a[0] + L_.gauss(0, .035), a[1] + L_.gauss(0, .035), a[2] + L_.gauss(0, .07)); S_[i].value *= L_.uniform(.94, 1.12)
me.update(); print('CREEK caps', capn, 'cut', cut, flush=True)
# 石塊材質：島上石頭的深色版，水線以下更深、上面長苔
m = bpy.data.materials['ISL_Boulder'].copy(); m.name = 'CREEK_Boulder'; N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); i_ = B.inputs['Base Color']
s = i_.links[0].from_socket if i_.links else new('ShaderNodeRGB').outputs[0]; _q("ge = new(", "sc3 = new("); sx = new('ShaderNodeSeparateXYZ'); L.new(ge.outputs['Normal'], sx.inputs[0]); sp = new('ShaderNodeSeparateXYZ'); L.new(ge.outputs['Position'], sp.inputs[0])
wet = mrange(math2('ADD', sp.outputs[2], math2('MULTIPLY', nz(3, 4), .25)), -.98, -.72); mo = math2('MULTIPLY', math2('MULTIPLY', mrange(sx.outputs[2], .2, .75), mrange(nz(1.6, 6), .42, .56)), mrange(nz(26, 4), .30, .58, .35, 1.))
c_ = rmix(1., s, rmix(wet, (.26, .25, .21, 1), rmix(mrange(nz(1.1, 5), .35, .65), (.46, .42, .35, 1), (.74, .69, .59, 1))), 'MULTIPLY'); L.new(rmix(math2('MULTIPLY', mo, .85), c_, rmix(nz(14, 3), (.030, .048, .012, 1), (.105, .125, .035, 1))), i_); BM_ = m
# ---------- 水邊大石塊：一堆一堆，有大有小 ----------
BP = sorted({q.data for q in bpy.data.objects if q.name.startswith('ZONE_ISL_Rock')}, key=lambda d: d.name); DM = {}
for d in BP: c = np.empty(len(d.vertices) * 3, np.float32); d.vertices.foreach_get('co', c); c = c.reshape(-1, 3); DM[d] = float((c.max(0) - c.min(0)).max())
nb = 0; pts = []
def rock(x, y, z, w):
    global nb
    d = L_.choice(BP); q = bpy.data.objects.new('ZONE_CREEK_Rock_%04d' % nb, d); sc.collection.objects.link(q); q.material_slots[0].link = 'OBJECT'; q.material_slots[0].material = BM_; s_ = w / DM[d]; q.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(L_.uniform(0, 6.28), 4, 'Z') @ Matrix.Rotation(L_.gauss(0, .18), 4, 'X') @ Matrix.Diagonal((s_, s_, s_ * L_.uniform(.85, 1.2), 1)); nb += 1; pts.append((x, y, w))
for p, dr, n_, cap in W:
    if p.z > -1.35 or not (-104 < p.y < 70) or math.hypot(p.x - BR[0], p.y - BR[1]) < 3.6: continue
    n2 = noise.noise(Vector((p.x * .16, p.y * .16, 11)))
    if L_.random() > .48 + n2 * 1.7: continue
    w = L_.choice((.45, .6, .8, 1.0, 1.35, 1.8, 2.2)) * L_.uniform(.85, 1.15) * (1 + max(0, n2) * .5); off = .10 + w * L_.uniform(.15, .45); x, y = p.x - dr[0] * off, p.y - dr[1] * off
    if inbox(x, y, w * .4) or any(math.hypot(x - a, y - b) < (w + c) * .34 for a, b, c in pts): continue
    rock(x, y, -1.22 + w * L_.uniform(-.02, .14), w)
    for _ in range(L_.randint(0, 3)): a = L_.uniform(0, 6.28); q_ = w * L_.uniform(.5, .8); x2, y2 = x + math.cos(a) * q_, y + math.sin(a) * q_; inbox(x2, y2, .35) or rock(x2, y2, -1.26, w * L_.uniform(.25, .45))
print('CREEK rocks', nb, flush=True)
# ---------- 植物 ----------
def lean(ms, x, y, z, s_, dr, t):      # 往水面傾的
    global nq
    ax = Vector((-dr[1], dr[0], 0)); Mx = Matrix.Translation((x, y, z)) @ Matrix.Rotation(-t, 4, ax) @ Matrix.Rotation(L_.uniform(0, 6.283), 4, 'Z') @ Matrix.Scale(s_, 4)
    for me_, mw in ms: q = bpy.data.objects.new('ZONE_BANK_%05d' % nq, me_); sc.collection.objects.link(q); q.matrix_world = Mx @ mw; nq += 1
SHR = {}
for q in bpy.data.objects:
    if q.type == 'MESH' and 'Litter' not in q.data.name and not q.hide_render and q.data.polygons and q.data.materials and q.data.materials[0] and re.match(r'M_(SH01|SH02|UG01)', q.data.materials[0].name):
        k = q.data.materials[0].name[2:6]; SHR.setdefault(k, {}).setdefault(q.data, (q.matrix_world.to_scale().z, max(q.dimensions), len(q.data.polygons)))
for k in SHR: print('CREEK shrubs', k, [(d.name, [round(a, 2) for a in v]) for d, v in SHR[k].items()][:6], flush=True)
cn = [0, 0, 0, 0]; used = {}
for p, dr, n_, cap in W:
    if not (-104 < p.y < 70) or math.hypot(p.x - BR[0], p.y - BR[1]) < 3.0: continue
    n3 = noise.noise(Vector((p.x * .20, p.y * .20, 21))); fx, fy = p.x - dr[0] * .16, p.y - dr[1] * .16
    if cap:
        for _ in range(3):
            off = L_.uniform(-.12, .55); x, y = p.x + dr[0] * off, p.y + dr[1] * off; r_ = L_.random(); z = max(ground_z(x, y), -.12) - .02
            if inbox(x, y, .05) or kdr.find((x, y, 0))[2] < .4: continue
            if r_ < .58 + n3 * .6: lean(one(L_.choice(TALL if L_.random() < .6 else MID)), x, y, z, L_.uniform(1.6, 2.9), dr, L_.uniform(.1, .6)); cn[0] += 1
            elif r_ < .76 + n3 * .5: lean(FL[KS[int((noise.noise(Vector((x * .12, y * .12, 3))) * .5 + .5) * 2.3 * len(KS)) % len(KS)]], x, y, z, L_.uniform(.8, 1.25), dr, L_.uniform(0, .4)); cn[1] += 1
        k = (int(p.x / 1.7), int(p.y / 1.7))
        if n3 > -.22 and k not in used and L_.random() < .5:
            off = L_.uniform(.15, .8); x, y = p.x + dr[0] * off, p.y + dr[1] * off; t = L_.choice([q for q in SHR])
            if not inbox(x, y, .35) and kdr.find((x, y, 0))[2] > .9: used[k] = 1; d = L_.choice(list(SHR[t])); sz = SHR[t][d][1] / SHR[t][d][0]; lean([(d, Matrix.Identity(4))], x, y, ground_z(x, y) - .05, L_.uniform(.8, 1.45) / sz, dr, L_.uniform(0, .3)); cn[2] += 1
    elif p.z > -1.05 and L_.random() < .20 + n3 * .6 and not inbox(fx, fy, .02): lean(one(L_.choice(TALL + MID)), fx, fy, p.z - .06, L_.uniform(1.0, 2.1), dr, L_.uniform(.7, 1.25)); cn[3] += 1
print('CREEK plants', cn, 'objects', nq - 50000, 'DONE', flush=True)
