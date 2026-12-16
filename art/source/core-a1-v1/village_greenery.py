# ---- 12/01 晚：核心組（不在協作者工作包裡的）——綠化、溪水、路面 ----
#   由 a1_village.py exec 進來（用它的 place_asset、HOUSES、CREEK、gh、VIEWS…）
GR = random.Random(2412)
UGD = 'undergrowth-c/'
SHRUBS = [UGD + 'SH01_v001.glb', UGD + 'SH02_v001.glb']
FERNS = [UGD + 'UG01_v001.glb', UGD + 'UG02_v001.glb', UGD + 'UG03_v001.glb']
LOW = [UGD + 'UG05_01_v001.glb', UGD + 'UG05_02_v001.glb', UGD + 'UG06_01_v001.glb', UGD + 'UG06_03_v001.glb', UGD + 'UG04_v001.glb']
_CAMS = [(Vector(v[2][:2]), Vector(v[3][:2])) for v in VIEWS if not v[0].startswith('OV')]


def _blocks_cam(x, y, r=1.2):
    """設計圖相機前 10 m 的視線上不放東西"""
    p = Vector((x, y))
    for cp, ct in _CAMS:
        d = (ct - cp).normalized(); t = (p - cp).dot(d)
        if 0 < t < 10 and (p - (cp + d * t)).length < 1.6 + r:
            return True
    return False


def _on_road(x, y, pad=.6):
    for (P_, hw) in ((ROAD_MAIN, 2.4), (LANE_HOME, 1.7), (PATH_WEST, 1.5), (PATH_EAST, 1.8), (PATH_NORTH, 1.4), (PATH_HERB, 1.1)):
        if poly_d(x, y, P_) < hw + pad:
            return True
    return math.hypot(x - PLAZA_C[0], y - PLAZA_C[1]) < PLAZA_R + .5


def _ok(x, y, r=1.0):
    return not (_blocks_cam(x, y, r) or _on_road(x, y) or _inside_house(x, y, .2) or poly_d(x, y, CREEK) < 6.3)


n_ = 0
# 1. 每棟房子的山牆和背面牆腳：一兩叢灌木＋蕨（設計圖的房子都半埋在綠裡）
for (x, y, w, d, st, f, tag) in HOUSES:
    rot = math.atan2(f[1] - y, f[0] - x) + math.pi / 2; c_, s_ = math.cos(rot), math.sin(rot)
    for (lx, ly) in ((-w / 2 - 1.0, d / 2 * GR.uniform(-.5, .8)), (w / 2 + 1.0, d / 2 * GR.uniform(-.5, .8)), (GR.uniform(-.4, .4) * w, d / 2 + 1.1)):
        if GR.random() < .25:
            continue
        px, py = x + lx * c_ - ly * s_, y + lx * s_ + ly * c_
        if not _ok(px, py, .8):
            continue
        rel = GR.choice(SHRUBS) if GR.random() < .6 else GR.choice(FERNS)
        place_asset(rel, (px, py, gh(px, py) - .03), GR.uniform(0, 6.28), GR.uniform(.75, 1.1), tag='GREEN'); n_ += 1
        for _ in range(GR.randint(1, 3)):
            qx, qy = px + GR.uniform(-1.2, 1.2), py + GR.uniform(-1.2, 1.2)
            if _ok(qx, qy, .4):
                place_asset(GR.choice(LOW + FERNS), (qx, qy, gh(qx, qy) - .02), GR.uniform(0, 6.28), GR.uniform(.8, 1.2), tag='GREEN'); n_ += 1
# 2. 溪岸頂：沿溪兩岸一路蕨、灌木、低草叢（設計圖溪岸都是綠的）
for i in range(len(CREEK) - 1):
    a_, b_ = Vector(CREEK[i]), Vector(CREEK[i + 1])
    if not (-80 < (a_.y + b_.y) / 2 < 20):
        continue
    L_ = (b_ - a_).length; dv = (b_ - a_).normalized(); nv = Vector((-dv.y, dv.x))
    t = GR.uniform(0, 2)
    while t < L_:
        for sd in (-1, 1):
            q = a_ + dv * t + nv * sd * GR.uniform(6.5, 8.5)
            if _blocks_cam(q.x, q.y, .8) or _on_road(q.x, q.y) or _inside_house(q.x, q.y, .3):
                continue
            r_ = GR.random()
            rel = GR.choice(FERNS) if r_ < .45 else (GR.choice(SHRUBS) if r_ < .65 else GR.choice(LOW))
            place_asset(rel, (q.x, q.y, gh(q.x, q.y) - .03), GR.uniform(0, 6.28), GR.uniform(1.0, 1.5), tag='BANKGREEN'); n_ += 1
        t += GR.uniform(1.0, 2.0)
print('GREENERY', n_)

# 3. 溪水：設計圖是清澈的藍綠水、看得到水底石頭 → 水變淺、半透明，水底鋪一層卵石；急流段（石頭多的地方）一條條白浪
wm_ = bpy.data.materials['Water']; Bw_ = next(n for n in wm_.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
Bw_.inputs['Base Color'].default_value = (.16, .36, .34, 1); Bw_.inputs['Transmission Weight'].default_value = .85; Bw_.inputs['Roughness'].default_value = .03
Bw_.inputs['IOR'].default_value = 1.33
bmb = bmesh.new(); btv = []
for p, dvec in pts[::1]:
    if not (-80 < p.y < 20):
        continue
    nrm = Vector((-dvec.y, dvec.x))
    for _ in range(6):
        c2 = p + nrm * GR.uniform(-4.3, 4.3) + dvec * GR.uniform(-.25, .25)
        s0 = GR.uniform(.08, .22)
        c = Vector((c2.x, c2.y, gh(p.x, p.y) + .55 + GR.uniform(-.05, .05)))
        boulder(bmb, c, s0 * 1.4, s0, s0 * .45, GR.uniform(0, 6.28), btv, GR.random())
bo = from_bm(bmb, 'V_CreekBed', M_ROCK)
at_ = bo.data.attributes.new('tv', 'FLOAT', 'POINT')
for i in range(len(bo.data.vertices)):
    at_.data[i].value = btv[i] if i < len(btv) else .5
# 水底：把溪床地面調成淺褐卵石色（不是黑）
bmf3 = bmesh.new()
# 急流：順著水流方向拉長的細白紋（一條條、彎彎的），集中在溪石多、溪道轉彎的段落；不是散點
for k, (p, dvec) in enumerate(pts):
    if not (-80 < p.y < 20):
        continue
    near = sum(1 for (c_, s0_, d_, wz0) in ROCKS_C if (Vector((c_.x, c_.y)) - Vector((p.x, p.y))).length < 3.0)
    if near < 2 and GR.random() > .06:
        continue
    nrm = Vector((-dvec.y, dvec.x)); wz_ = gh(p.x, p.y) + 1.05 + .012
    for j in range(GR.randint(1, 3)):
        off = GR.uniform(-3.6, 3.6); L_ = GR.uniform(.5, 1.6); wd = GR.uniform(.012, .035)
        prev = None; seg = 6
        verts = []
        for q in range(seg + 1):
            t = q / seg
            c = p + nrm * (off + .15 * math.sin(t * 3 + off)) + dvec * (t - .5) * L_
            w_ = wd * math.sin(math.pi * t) + .005
            verts.append((bmf3.verts.new((c.x + nrm.x * w_, c.y + nrm.y * w_, wz_)), bmf3.verts.new((c.x - nrm.x * w_, c.y - nrm.y * w_, wz_))))
        for q in range(seg):
            bmf3.faces.new((verts[q][0], verts[q][1], verts[q + 1][1], verts[q + 1][0]))
from_bm(bmf3, 'V_Rapids', M_FOAM)

# 4. 路面：設計圖是淺暖色土路（有碎石），不是深色泥 → 路的頂點色調亮
gC = bpy.data.objects['Ground']; me_ = gC.data
if me_.color_attributes:
    ca = me_.color_attributes[0]
    for li, l in enumerate(me_.loops):
        v = me_.vertices[l.vertex_index].co
        if poly_d(v.x, v.y, CREEK) < 4.6:
            ca.data[li].color = (.44, .40, .31, 1)   # 溪床淺卵石色，水才會清
        elif _on_road(v.x, v.y, 0) and math.hypot(v.x - PLAZA_C[0], v.y - PLAZA_C[1]) > PLAZA_R + .5:
            ca.data[li].color = (.46, .43, .37, 1)
        elif math.hypot(v.x - PLAZA_C[0], v.y - PLAZA_C[1]) > PLAZA_R + .5:   # 12/04 草地底色：黃綠，不是黑泥
            o_ = ca.data[li].color; ca.data[li].color = (o_[0] * .35 + .30 * .65, o_[1] * .35 + .32 * .65, o_[2] * .35 + .14 * .65, 1)
print('WATER ROAD DONE')

# 5. 老樟樹（GT02 遊戲版）在村子的光下整棵發黑：葉加亮、加透光，樹皮加亮
for m in bpy.data.materials:
    if not m.use_nodes or not (m.name.startswith(('GT02_Bark', 'GT02_Twig')) or m.name == 'Leaf' or m.name.startswith('Leaf.')):
        continue
    N_, L_ = m.node_tree.nodes, m.node_tree.links
    B_ = next((n for n in N_ if n.type == 'BSDF_PRINCIPLED'), None)
    if B_ is None:
        continue
    leaf = m.name.startswith('Leaf')
    k = 1.6 if leaf else 1.7
    if B_.inputs['Base Color'].is_linked:
        src_ = B_.inputs['Base Color'].links[0].from_socket
        hs = N_.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value = k; hs.inputs['Saturation'].default_value = .92 if leaf else 1.0
        L_.new(src_, hs.inputs['Color']); L_.new(hs.outputs['Color'], B_.inputs['Base Color'])
    else:
        c = B_.inputs['Base Color'].default_value; B_.inputs['Base Color'].default_value = (min(1, c[0] * k), min(1, c[1] * k), min(1, c[2] * k), 1)
    if leaf:
        B_.inputs['Transmission Weight'].default_value = .35
print('CAMPHOR BRIGHTENED')

# 6. 廣場石板偏灰白 → 設計圖是暖米黃、帶一點褐（只改石板，不改樹台石牆）
_pv = bpy.data.objects.get('PZ_Paving')
if _pv and not os.path.exists(A1 + 'plaza/PZ_Plaza_v003.blend'):   # v003 的石板自己有暖色
    for slot in _pv.material_slots:
        m = slot.material
        if m and m.use_nodes and not m.get('warmed'):
            m['warmed'] = 1; N_, L_ = m.node_tree.nodes, m.node_tree.links
            B_ = next((n for n in N_ if n.type == 'BSDF_PRINCIPLED'), None)
            if B_ and B_.inputs['Base Color'].is_linked:
                src_ = B_.inputs['Base Color'].links[0].from_socket
                mx = N_.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; mx.inputs[2].default_value = (1.0, .86, .66, 1)
                L_.new(src_, mx.inputs[1]); L_.new(mx.outputs[0], B_.inputs['Base Color'])
    print('PAVING WARMED')
