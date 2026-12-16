# ---- 12/05 溪水（核心組）：清澈、看得到溪底卵石；岸頂和水線長草、蕨；遠山改成緩而高的層山。接在 village_road.py 後面 ----
WR = random.Random(77); _wm = bpy.data.materials['Water']; N, L = _wm.node_tree.nodes, _wm.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
for l_ in [l for l in L if l.to_node == B]: L.remove(l_)
B.inputs['Base Color'].default_value = (.46, .74, .66, 1); B.inputs['Transmission Weight'].default_value = 1; B.inputs['Roughness'].default_value = .025; B.inputs['IOR'].default_value = 1.33; B.inputs['Alpha'].default_value = 1; B.inputs['Specular IOR Level'].default_value = .5
oc = N.new('ShaderNodeNewGeometry').outputs['Position']; a1_ = K.nz(N, L, 1.1, 3, .5, None, oc); a2_ = K.nz(N, L, 5.5, 4, .55, None, oc); L.new(K.bump(N, L, a2_, .30, .018, K.bump(N, L, a1_, .32, .07)), B.inputs['Normal'])
# 溪水裡的光：讓陽光穿過水面照到溪底（不算焦散，影子光線直接過）
lp = N.new('ShaderNodeLightPath'); tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (.62, .86, .78, 1); ms_ = N.new('ShaderNodeMixShader'); ot = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); L.new(lp.outputs['Is Shadow Ray'], ms_.inputs[0]); L.new(B.outputs[0], ms_.inputs[1]); L.new(tr.outputs[0], ms_.inputs[2]); L.new(ms_.outputs[0], ot.inputs['Surface'])
for o_ in bpy.data.objects:
    if o_.name.startswith('V_CreekBed'): o_.hide_render = True
ch_ = bpy.data.objects.get('Channel')
if ch_:      # 水渠伸進溪裡的那一段水面拿掉（兩層水疊在一起會特別綠）
    bm_ = bmesh.new(); bm_.from_mesh(ch_.data); kill = [f_ for f_ in bm_.faces if pd(np.array([f_.calc_center_median().x]), np.array([f_.calc_center_median().y]), CREEK)[0][0] < 5.2]; print('CHANNEL CUT', len(kill), len(bm_.faces)); bmesh.ops.delete(bm_, geom=kill, context='FACES'); bm_.to_mesh(ch_.data); bm_.free()
# 溪底：顏色壓暗成濕的砂石色，鋪滿大小卵石
ca_ = _me.color_attributes[0]; VC_ = np.zeros(len(_me.loops) * 4, np.float32); ca_.data.foreach_get('color', VC_); VC_ = VC_.reshape(-1, 4); lv_ = np.zeros(len(_me.loops), np.int32); _me.loops.foreach_get('vertex_index', lv_); co_ = np.zeros(len(_me.vertices) * 3, np.float32); _me.vertices.foreach_get('co', co_); co_ = co_.reshape(-1, 3)
cdv = pd(co_[:, 0].astype(float), co_[:, 1].astype(float), CREEK)[0]; bedm = cdv[lv_] < 5.2
if ca_.domain == 'CORNER': VC_[bedm] = (.085, .085, .055, 1); ca_.data.foreach_set('color', VC_.ravel())
CM = K.stone('V_CreekCobble', ((.028, .026, .018), (.135, .118, .080)), .05, .0, .1, 120); CM.node_tree.nodes; N2, L2 = CM.node_tree.nodes, CM.node_tree.links; B2 = next(n for n in N2 if n.type == 'BSDF_PRINCIPLED'); oi2 = N2.new('ShaderNodeObjectInfo'); f2 = B2.inputs['Base Color'].links[0].from_socket; L2.new(K.mix(N2, L2, 1, f2, K.ramp(N2, L2, oi2.outputs['Random'], [(0, (.55, .52, .46)), (.45, (1, .92, .78)), (.8, (1.25, 1.2, 1.1)), (1, (2.0, 1.9, 1.7))]), 'MULTIPLY'), B2.inputs['Base Color']); cc = bpy.data.collections.new('VW_Protos'); pc_keep = pc; pc = cc
for q in range(9): mk(f'c{q:02d}', (WR.uniform(.85, 1.25), WR.uniform(.75, 1), WR.uniform(.40, .62)), q + 40, 3, CM)
pc = pc_keep; W_ = []; T_ = []; seg = []
for a_, b_ in zip(CREEK[:-1], CREEK[1:]):
    d_ = Vector((b_[0] - a_[0], b_[1] - a_[1])); n_ = int(d_.length / .5)
    for k_ in range(n_): seg.append((Vector(a_) + d_ * k_ / n_, d_.normalized()))
seg = [q for q in seg if -125 < q[0].y < 85]
for k_ in range(34000):
    p_, d_ = WR.choice(seg); n_ = Vector((-d_.y, d_.x)); off = WR.uniform(-4.75, 4.75); q = p_ + n_ * off + d_ * WR.uniform(-.3, .3); t_ = WR.random(); s = WR.uniform(.05, .12) if t_ < .72 else WR.uniform(.12, .24) if t_ < .96 else WR.uniform(.26, .46)
    if s > .12 and noise.noise(Vector((q.x * .3, q.y * .3, 2))) < -.05: s *= .5
    W_.append((q.x, q.y, gz(q.x, q.y) + s * .12, WR.uniform(0, 6.28), s, WR.randrange(9)))
scatter('V_CreekCobbles', W_, cc)
# 溪岸石牆：一塊塊鑿過的石頭（舊的是貼磚紋的方盒），錯縫疊、往上略收，頂上大塊壓頂石
bo_ = bpy.data.objects.get('CreekBank')
if bo_: bo_.hide_render = True; bo_.hide_viewport = True
BM_ = K.stone('V_BankStone', ((.050, .045, .034), (.20, .175, .130)), .05, .0, .45, 130); K.mossify(BM_, .45, .12); wc = bpy.data.collections.new('VB_Protos'); LN = []
for q in range(22):
    cap = q >= 14; sz = (WR.uniform(.62, 1.05), WR.uniform(.74, .92), WR.uniform(.15, .20)) if cap else (WR.uniform(.34, .86), WR.uniform(.42, .56), WR.uniform(.225, .275)); o_ = K.cut_stone(f'b{q:02d}', sz, BM_, 300 + q, 2.0, .03); LN.append(sz)
    for c_ in list(o_.users_collection): c_.objects.unlink(o_)
    wc.objects.link(o_); Pz = [v.co.z for v in o_.data.vertices]; zc = (min(Pz) + max(Pz)) / 2
    for v in o_.data.vertices: v.co.z -= zc
B_ = []; run = [(p_, d_) for p_, d_ in seg if -76 < p_.y < 16]
for sd in (-1, 1):
    for cr in range(8):
        t = WR.uniform(0, .5)
        while t < len(run) * .5 - .6:
            q = WR.randrange(14, 22) if cr == 0 else WR.randrange(14); l_ = LN[q][0]; p_, d_ = run[min(len(run) - 1, int((t + l_ / 2) / .5))]; n_ = Vector((-d_.y, d_.x)); gq = p_ + n_ * sd * 6.4; zt = gz(gq.x, gq.y) + .03; z_ = zt + .075 if cr == 0 else zt - .02 - .12 - (cr - 1) * .238; fr = (t + l_ / 2) / .5 % 1 * .5
            off = 5.22 if cr == 0 else 5.12 - .055 * cr
            if cr == 0 or z_ > gz(p_.x, p_.y) - .05: pp = p_ + d_ * fr + n_ * sd * (off + WR.uniform(-.035, .035)); B_.append((pp.x, pp.y, z_ + WR.uniform(-.008, .008), math.atan2(d_.y, d_.x) + WR.uniform(-.035, .035) + (math.pi if WR.random() < .5 else 0), WR.uniform(.98, 1.04), q))
            t += l_ * 1.0 + .012
scatter('V_BankWall', B_, wc); print('BANK', len(B_), flush=True)
# 岸頂：草從石頭後面垂出來；水線和石縫小草、蕨
if gc:
    for p_, d_ in seg:
        n_ = Vector((-d_.y, d_.x))
        for sd in (-1, 1):
            den = .55 + .9 * noise.noise(Vector((p_.x * .22, p_.y * .22, 6 + sd)))
            for k_ in range(int(max(0, den) * 16)):
                off = WR.choice((4.95, 5.25, 5.6, 5.75, 6.0, 6.2)) + WR.uniform(-.12, .12); q = p_ + n_ * sd * off + d_ * WR.uniform(-.25, .25); gq = p_ + n_ * sd * 6.4; top = gz(gq.x, gq.y) + (.12 if off < 5.62 else .0)
                T_.append((q.x, q.y, top - .01, WR.uniform(0, 6.28), WR.uniform(.8, 1.5), WR.choice((0, 1, 2, 3, 6, 7, 8, 9, 10, 10, 11, 12, 13, 14, 15, 17, 19, 21, 22) if off > 5.5 else (0, 1, 2, 3, 4, 5, 6, 7, 17, 18))))
    scatter('V_BankPlants', T_, gc)
# 遠山：緩、寬、高，一層比一層高（設計圖 E1、P1）
ho_ = bpy.data.objects.get('V_Hills')
if ho_:
    n_ = len(ho_.data.vertices); H_ = np.zeros(n_ * 3, np.float32); ho_.data.vertices.foreach_get('co', H_); H_ = H_.reshape(-1, 3); hx, hy = H_[:, 0].astype(float), H_[:, 1].astype(float); hr_ = np.hypot(hx, hy + 40)
    def ridge(f_, s_):
        wx, wy = hx + 60 * vn(hx, hy, f_ * 1.3, s_ + 1, 3), hy + 60 * vn(hx, hy, f_ * 1.3, s_ + 2, 3); v = np.zeros(n_); a, t = 1., 0.
        for k in range(5): r_ = 1 - np.abs(vn(wx, wy, f_ * 2 ** k, s_ + 3 + k, 1)); v += a * (r_ ** 1.5 if k else r_ ** 1.2); t += a; a *= .42
        return np.clip((v / t - .38) / .62, 0, 1)
    H_[:, 2] = -.3 + 2 * sst(230, 262, hr_) + sst(235, 480, hr_) * (8 + 52 * ridge(.0042, 2)) + sst(470, 820, hr_) * (15 + 165 * ridge(.0026, 12)) + sst(860, 1350, hr_) * (30 + 330 * ridge(.0017, 25)); ho_.data.vertices.foreach_set('co', H_.ravel()); ho_.data.update()
print('WATER V2', len(W_), len(T_), flush=True)
