# A2 新加的內容（12/26，都不在隊友工作包裡）：雷擊老樹、荷塘、蕎麥花田、山坡茶園、菜園、柿子樹、白鷺、稻草人
ADD = A2P + 'adds/'; LIB = {}
def pick(lib, pre):
    return load(ADD + lib + '.blend', lambda n: n.startswith(pre + '_'))
def group_c(lib, pre): c_ = bpy.data.collections.new('A2_ADD_' + pre); [c_.objects.link(o) for o in pick(lib, pre)]; return c_
BT = group_c('A2_BOLT', 'BOLT'); at(BT, LTREE[0], LTREE[1], math.radians(123.7), dz=-.04)
# 荷塘
LT = Protos('A2_Lotus')
for key, names in (('pad', ['LTpad%d' % k for k in range(4)]), ('leaf', ['LTleaf%d' % k for k in range(6)]), ('flower', ['LTflower%d' % k for k in range(3)]), ('bud', ['LTbud0', 'LTpod0'])):
    for n_ in names: LT.add(key, pick('A2_LIFE', n_), ground=False)
n = 5200; x, y = NR.uniform(PONDC[0] - 17, PONDC[0] + 17, n), NR.uniform(PONDC[1] - 12, PONDC[1] + 12, n); d_ = lk(DPN, x, y); cl = vn(x, y, .17, 44., 2) + .24 - .55 * np.exp(-((x + 56) / 5.) ** 2 - ((y + 374.5) / 3.2) ** 2); Q_ = []
for a, b, d, c_ in zip(x, y, d_, cl):
    if d > -.75 or c_ < .02: continue
    key = 'leaf' if c_ > .16 and RR.random() < .72 else 'pad'; r_ = .36 if key == 'leaf' else .46
    if any((a - u) ** 2 + (b - v) ** 2 < r_ * r_ for u, v, k_ in Q_ if k_ == key): continue
    Q_.append((a, b, key)); LT.put(key, a, b, RR.uniform(.8, 1.25), z=PONDZ + (0 if key == 'leaf' else .004))
    if key == 'leaf' and RR.random() < .17: LT.put('flower' if RR.random() < .68 else 'bud', a + RR.uniform(-.2, .2), b + RR.uniform(-.2, .2), RR.uniform(.9, 1.2), z=PONDZ + RR.uniform(-.05, .10))
LT.done()
at(group_c('A2_LIFE', 'PIER'), -51.6, -374.2, math.pi / 2, z=PONDZ + .06)
for n_, x, y, r_ in (('DKa', -57.5, -376.6, .9), ('DKb', -58.4, -377.3, 1.2), ('DKd', -59.1, -376.5, 2.4), ('DKd', -59.4, -377.1, 2.8), ('DKc', -56.6, -371.9, 3.7), ('DKd', -58.9, -377.9, 2.7)): at(LIB.setdefault(n_, None) or LIB.__setitem__(n_, group_c('A2_LIFE', n_)) or LIB[n_], x, y, r_, z=PONDZ + .015)
# 洗衣石階
at(group_c('A2_WASH', 'WASH'), WO[0], WO[1], math.atan2(wd_[1], wd_[0]) - math.pi / 2, z=WLV + .99)
# 蕎麥花田
BW = Protos('A2_Buckwheat'); [BW.add('bw', pick('A2_CROPS', 'BWa%d' % k)) for k in range(5)]
x, y = np.meshgrid(np.arange(-93, -57, .25), np.arange(-268, -232, .25), indexing='ij'); x = x.ravel() + NR.uniform(-.10, .10, x.size); y = y.ravel() + NR.uniform(-.10, .10, y.size); m_ = (lk(BWM, x, y) > NR.uniform(.35, .95, x.size)) & (vn(x, y, .35, 9., 3) + .52 > NR.uniform(0, .55, x.size))
for a, b in zip(x[m_], y[m_]): BW.put('bw', a, b, RR.uniform(.85, 1.18), sink=.02)
BW.done()
# 山坡茶園：沿等高線一排一排
TE = Protos('A2_TeaBush'); [TE.add('tea', pick('A2_CROPS', 'TBa%d' % k), ground=False) for k in range(4)]; i0 = int((100 - X0) / RES); xq = xs[i0:]
for y in np.arange(-402, -196, .50):
    j = (y - Y0) / RES; j0 = int(j); ql = np.maximum.accumulate(q[i0:, j0] * (1 - j + j0) + q[i0:, j0 + 1] * (j - j0)) + np.arange(len(xq)) * 1e-6
    for lv in np.arange(math.floor(ql[0]), ql[-1], 1.):
        for f_ in (.10, .29, .48, .67):
            if not ql[0] < lv + f_ < ql[-1]: continue
            x = float(np.interp(lv + f_, ql, xq))
            if lk(TEAF.astype(float), x, y) > .9 and lk(TW, x, y) > .92 and lk(DHM, x, y) > 3: TE.put('tea', x + RR.gauss(0, .03), y + RR.gauss(0, .05), RR.uniform(.88, 1.12), sink=.03)
TE.done()
# 菜園（A1 做過的那片）、柿子樹
VC = bpy.data.collections.new('A2_VEG'); [VC.objects.link(o) for o in load(ZD + 'ZN04_VegGarden_v004.blend', lambda n: n.startswith('ZN04') and n != 'ZN04_Ground')]; h_ = PADS2[0]; at(VC, *h_[1], home_yaw(h_[1], h_[2]), dz=-.01)
PK = lib_coll(BS_ + 'broadleaf_J_pk4.blend', lambda n: True, 'A2_Persimmon')
for x, y, s_, r_ in ((80.5, -238.5, .95, .4), (90, -337, .85, 2.2), (69.5, -352.5, .8, 4.), (-44, -354, .8, 1.)): (p_ := dry(x, y)) and at(PK, *p_, r_, s_, dz=-.05)
# 白鷺站在還沒插秧的水田裡；稻草人站在稻田中間
wi = np.argwhere(WET & FLOOD & (np.hypot(GX - 60, GY + 270) < 75)); RR.shuffle(P_ := [tuple(w) for w in wi]); EG = []
for i, j in P_:
    x, y = xs[i], ys[j]
    if len(EG) >= 11: break
    if not WET[max(0, i - 2):i + 3, max(0, j - 2):j + 3].all() or any((x - a) ** 2 + (y - b) ** 2 < (5 if len(EG) % 3 else 60) for a, b in EG): continue
    EG.append((x, y)); n_ = RR.choice(('EGa', 'EGb', 'EGc')); LIB.get(n_) or LIB.__setitem__(n_, group_c('A2_LIFE', n_)); at(LIB[n_], x, y, RR.uniform(0, 6.28), RR.uniform(.92, 1.08), z=float(PADZ[i, j]) + .02)
for n_, x, y, r_ in (('SCa', 13, -402, 2.4), ('SCb', 57, -256, 1.9), ('SCa', 21, -290, 1.2)):
    LIB.get(n_) or LIB.__setitem__(n_, group_c('A2_LIFE', n_)); at(LIB[n_], x, y, r_, 1.08)
st('adds tea %d bw %d lotus %d egrets %d' % (len(TE.pts), len(BW.pts), len(LT.pts), len(EG)))
