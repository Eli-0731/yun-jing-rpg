# a2_v9.py 第三段：樹、竹、遠處丘陵樹林、光、拍照
def lib_coll(path, pick_, cname):
    c = bpy.data.collections.new(cname); [c.objects.link(o) for o in load(path, pick_)]; return c
TREES = [lib_coll(BS_ + 'broadleaf_J_%s.blend' % f, lambda n: n.startswith(('Leaves', 'Limb', 'Twigs', 'Root', 'Trunk')), 'A2_T_' + f) for f in ('wa1', 'wb1', 'wc1')]
for mt in {s_.material for c_ in TREES for o in c_.objects if o.name.startswith('Leaves') for s_ in o.material_slots}: hsv(mt, .466, .95, .95)
BAMBS = []
for k_ in range(4):
    c_ = lib_coll(A1S + 'a1_bamboo.blend', lambda n, k_=k_: n.startswith('Bamboo_Clump%d' % k_), 'A2_Bamboo%d' % k_); e_ = next((o for o in c_.objects if o.type == 'EMPTY'), None)
    if e_: c_.instance_offset = e_.location.copy()
    BAMBS.append(c_)
for mt in {s_.material for c_ in BAMBS for o in c_.objects for s_ in o.material_slots if s_.material}: hsv(mt, .484, 1.18, .66)
if 'A2_Boulder' in bpy.data.materials: hsv(bpy.data.materials['A2_Boulder'], .5, 1.0, .74)
RR.seed(1226)       # 樹的位置固定，不受前面撒花影響
def dry(x, y):       # 找最近的乾地：不在水田、渠、路、院子裡
    for r_ in np.arange(0, 16, .5):
        for a_ in np.arange(0, 6.28, .5 / max(r_, .5)):
            u, v = x + r_ * math.cos(a_), y + r_ * math.sin(a_)
            if lk(DHM, u, v) > 2.5 and lk(DR, u, v) > 4.5 and lk(DH, u, v) > 3.2 and lk(DP, u, v) > 2 and lk(TEAF.astype(float), u, v) < .1 and max(lk(sm(WET), u + p_, v + q_) for p_ in (-1, 0, 1) for q_ in (-1, 0, 1)) < .05: return u, v
    return None
def put(c_, x, y, s_, nm, z=None):
    e = bpy.data.objects.new(nm, None); e.instance_type = 'COLLECTION'; e.instance_collection = c_; sc.collection.objects.link(e); e.location = (x, y, (gh(x, y) if z is None else z) - .08); e.rotation_euler.z = RR.uniform(0, 6.283); e.scale = (s_,) * 3; return e
def free(x, y, r): return lk(DR, x, y) > 5.5 + r * .3 and lk(DC, x, y) > 11.5 and lk(AW, x, y) > 1.2 and lk(DH, x, y) > 3.5 and nearpt(x, y) > 9 and lk(DHM, x, y) > 4.5 and lk(DBT, x, y) > 14.5 and lk(BWM, x, y) < .02 and lk(TW, x, y) < .15 and lk(FW, x, y) < .05 and lk(DP, x, y) > 3
kind = lambda x, y: min(2, max(0, int((noise.noise(Vector((x * .03, y * .03, 4.2))) + RR.uniform(-.45, .45) + .5) * 3))); TP = []
CONE = []
for k_ in 'ABCD': c_ = bpy.data.collections.new('A2_CF_' + k_); [c_.objects.link(o) for o in load(A2P + 'conifer_lib.blend', lambda n: n.startswith('CF_%s_' % k_))]; CONE.append(c_)
SPR = load(A1S + 'team-assets/x', lambda n: 0) if 0 else None
def shades(x, y):       # 影子會蓋到房子的地方不種樹（太陽在南南東）
    for h_ in HOMES:
        dx, dy = x - h_[1][0], y - h_[1][1]; t_ = dx * .407 - dy * .914
        if 0 < t_ < 30 and abs(dx * -.914 - dy * .407) < 8.5: return True
    for sx_, sy_, r_ in ((*PONDC, 13), (4, -414, 12), (-18, -296, 9), (-48, -321, 9), (32, -264, 9)):       # 荷塘、起點、茶亭前、老樹前、水渠前的草地要曬得到太陽
        dx, dy = x - sx_, y - sy_; t_ = dx * .407 - dy * .914
        if 0 < t_ < 30 and abs(dx * -.914 - dy * .407) < r_: return True
    return False
def tree(x, y, s_, gap=7, cam=30, pine=.24):
    if shades(x, y): return
    for v in VIEWS:       # 觀景點正前方 15 公尺內不要有樹冠垂下來
        if v[0][0] == 'O': continue
        cp, ct = np.array(v[1][:2], float), np.array(v[2][:2], float); f_ = (ct - cp) / np.hypot(*(ct - cp)); d_ = np.array([x, y]) - cp; t_ = float(d_ @ f_)
        if -5 < t_ < 15 and abs(d_[0] * -f_[1] + d_[1] * f_[0]) < max(t_, 0) * .62 + 5.5: return
    if not (X0 + 4 < x < X1 - 4 and Y0 + 4 < y < Y1 - 4) or not free(x, y, 4) or blocks_cam(x, y, 4, cam) or any((x - a) ** 2 + (y - b) ** 2 < gap * gap for a, b in TP): return
    TP.append((x, y)); pn = noise.noise(Vector((x * .035, y * .035, 77.))) * .9 + pine > RR.random() * .9; put(RR.choice(CONE), x, y, s_ * RR.uniform(.72, 1.05), 'A2_CONE_%03d' % len(TP)) if pn else put(TREES[kind(x, y)], x, y, s_, 'A2_TREE_%03d' % len(TP))
for x, y in [(-40, -250), (30, -215), (-30, -340), (-45, -390), (-70, -290), (-9, -318), (17, -238), (-18, -262), (15, -352), (-24, -418), (14, -420)]: tree(x, y, RR.uniform(.85, 1.2))
for k in range(170):
    x, y = RR.uniform(-125, 36), RR.uniform(-440, -205)
    if noise.noise(Vector((x * .03, y * .03, 31.))) > -.05: tree(x, y, RR.uniform(.45, .95), 6, 24, .34)
for cx, cy, n in [(-60, -262, 8), (-78, -322, 8), (-100, -240, 9), (-92, -382, 9), (-48, -302, 5), (-120, -332, 8), (-196, -300, 22), (-192, -380, 20), (-196, -240, 18), (-205, -340, 14), (-100, -440, 10), (-60, -430, 7), (140, -250, 14), (142, -320, 14), (140, -400, 12), (60, -440, 8), (25, -445, 5), (90, -205, 8), (-60, -205, 6)]:
    for k in range(n): tree(cx + RR.gauss(0, 11), cy + RR.gauss(0, 11), RR.uniform(.75, 1.25), 5.5)
for x, y, s_ in [(SHRINE[0] + 6, SHRINE[1] + 4, 1.45), (TEA[0] - 10, TEA[1] + 6, 1.15), (-38.5, -299.5, 1.2)]: put(TREES[1], x, y, s_, 'A2_TREE_KEY')
for x, y, s_, k in [(58, -238, .95, 1), (63, -230, .75, 0), (88, -252, .85, 2), (18, -226, .7, 1), (70, -334, .8, 0), (-52, -352, 1.0, 0)]: (p_ := dry(x, y)) and put(CONE[k], *p_, s_, 'A2_CONE_KEY')
nb = 0
for cx, cy, n in [(-160, -286, 6), (-163, -300, 5), (-158, -268, 5), (-46, -279, 5), (-41, -298, 5), (33, -326, 4), (32, -309, 4), (-62, -232, 5), (-19, -409, 6), (50, -212, 3), (-55, -242, 4), (-52, -358, 5), (-20, -421, 5), (26, -398, 4)]:
    for k in range(n):
        x, y = cx + RR.uniform(-4, 4), cy + RR.uniform(-4, 4)
        if lk(DR, x, y) > 5 and lk(DHM, x, y) > 2.2 and lk(BWM, x, y) < .02 and lk(AW, x, y) > .9 and lk(WET.astype(float), x, y) < .1 and not blocks_cam(x, y, 1, 10): put(RR.choice(BAMBS), x, y, RR.uniform(.8, 1.1), 'A2_BAMBOO'); nb += 1
st('trees %d bamboo %d' % (len(TP), nb))
# 遠處：四周接一圈矮丘陵，長滿樹（之後的區域也會蓋在這裡，不是假背景）
FX = np.arange(-900, 860.1, 12.); FY = np.arange(-1150, 420.1, 12.); U, V = np.meshgrid(FX, FY, indexing='ij'); ex = np.maximum(np.maximum(X0 - U, U - X1), np.maximum(Y0 - V, V - Y1)); inn = lk(GZ, U, V); hill = 10 + 34 * np.clip(vn(U, V, .0052, 140., 3) + .42, 0, 1.2) * ss(60, 420, ex); FZ_ = np.where(ex <= 0, -40, inn * (1 - ss(0, 160, ex)) + (hill - 9) * ss(0, 160, ex)) - .25; FZ_ -= 14 * ss(30, 8, np.abs(U + 105 + (V + 480) * .12)) * (V < -470)
grid_mesh('A2_Far', U, V, FZ_, dict(m_road=U * 0, m_mud=U * 0, m_bed=U * 0, m_rut=U * 0, m_grav=U * 0), M_GR); nf = 0
fz = lambda x, y: float(np.interp(0, [0], [0])) if 0 else float(FZ_[int((x + 900) / 12), int((y + 1150) / 12)])
for _ in range(15000):
    x, y = RR.uniform(-760, 720), RR.uniform(-1000, 300); e = max(X0 - x, x - X1, Y0 - y, y - Y1)
    if e < 5 or (y > -112 and abs(x) < 95 and y < 95): continue
    if noise.noise(Vector((x * .012, y * .012, 55.))) < -.20 - .25 * (e > 120) or (e > 320 and RR.random() < .3): continue
    put(RR.choice(CONE) if RR.random() < .30 else TREES[RR.randrange(3)], x, y, RR.uniform(.8, 1.3), 'A2_FAR', min(fz(x, y), fz(min(x + 12, 850), y), fz(x, min(y + 12, 410)))); nf += 1
st('far trees %d' % nf)
if os.path.exists(A2P + 'a2_v9d.py'): exec(open(A2P + 'a2_v9d.py', encoding='utf-8').read())
# ---------------- 光、霧、拍照 ----------------
_lk = {}; exec(open(A2P + 'a2_look.py', encoding='utf-8').read(), dict(__name__='x', **{}), _lk) if 0 else None
ns = {'__name__': 'look'}; exec(open(A2P + 'a2_look.py', encoding='utf-8').read(), ns)
vol = bpy.data.materials.new('A2_Haze'); vol.use_nodes = True; nt = vol.node_tree; [nt.nodes.remove(n) for n in list(nt.nodes)]; pv = nt.nodes.new('ShaderNodeVolumePrincipled'); o_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(pv.outputs[0], o_.inputs['Volume']); bpy.ops.mesh.primitive_cube_add(size=1); fb = bpy.context.object; fb.name = 'A2_Haze'; fb.data.materials.append(vol)
ns['look'](sc, **{k: float(AR[k]) for k in ('elev', 'az', 'sun', 'sky', 'haze', 'expo', 'top') if k in AR}); sc.render.engine = 'CYCLES'
try:
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
    for d in pr.devices: d.use = d.type != 'CPU'
    sc.cycles.device = 'GPU'
except Exception as e: print('A2S gpu', e)
sc.cycles.samples = int(AR.get('spp', 48)); sc.cycles.use_denoising = True; sc.cycles.volume_step_rate = 4; sc.cycles.max_bounces = 8; sc.render.use_persistent_data = True; r = float(AR.get('res', .6))
if 'save' in argv: bpy.ops.wm.save_as_mainfile(filepath=OUT + 'A2_scene.blend'); st('saved')
for n, loc, tgt, lens, res in VIEWS:
    if n not in SHOTS or 'noshot' in argv: continue
    cam = bpy.data.objects.new(n, bpy.data.cameras.new(n)); sc.collection.objects.link(cam); on = lk(DR, loc[0], loc[1]) < HW; cam.location = (loc[0], loc[1], (rz(loc[0], loc[1]) if on else gh(loc[0], loc[1])) + loc[2]); t = Vector((tgt[0], tgt[1], float(lk(BANK, tgt[0], tgt[1])) + tgt[2])); cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens; cam.data.clip_end = 4000
    sc.camera = cam; sc.render.resolution_x, sc.render.resolution_y = int(res[0] * r), int(res[1] * r); sc.render.filepath = OUT + n + '.png'; bpy.ops.render.render(write_still=True); st('SHOT ' + n)
st('DONE')
