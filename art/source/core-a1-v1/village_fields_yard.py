# ---- 12/01 自己做：稻田、藥田畦、演武場（換掉方塊），由 a1_village.py exec 進來 ----
FR2 = random.Random(1212)
# 12/07：稻田／藥田改用 field_lib（掃描泥土、掃描草葉稻叢、Poly Haven 花草；field_test.py f6 使用者說「田很不錯」）
FL = {}
exec(compile(open(A1 + 'field_lib.py', encoding='utf-8').read(), A1 + 'field_lib.py', 'exec'), FL)


def gn_scatter(target, inst_obj, density, name, scale=(.8, 1.2), seed=0):
    """在 target 的面上撒點，把 inst_obj 實例化上去（隨機轉向、縮放）"""
    md = target.modifiers.new(name, 'NODES')
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = ng.nodes, ng.links
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    dp = N.new('GeometryNodeDistributePointsOnFaces'); dp.inputs['Density'].default_value = density; dp.inputs['Seed'].default_value = seed
    oi = N.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = inst_obj
    ip = N.new('GeometryNodeInstanceOnPoints')
    rr = N.new('FunctionNodeRandomValue'); rr.data_type = 'FLOAT_VECTOR'
    _vin = [i for i in rr.inputs if i.type == 'VECTOR']
    _vin[0].default_value = (-.12, -.12, 0); _vin[1].default_value = (.12, .12, 6.28)
    _vout = next(o for o in rr.outputs if o.type == 'VECTOR')
    rs = N.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'
    _fin = [i for i in rs.inputs if i.type == 'VALUE' and i.name in ('Min', 'Max')]
    _fin[0].default_value = scale[0]; _fin[1].default_value = scale[1]
    _fout = next(o for o in rs.outputs if o.type == 'VALUE')
    jg = N.new('GeometryNodeJoinGeometry')
    L.new(gi.outputs[0], dp.inputs['Mesh']); L.new(dp.outputs['Points'], ip.inputs['Points'])
    L.new(oi.outputs['Geometry'], ip.inputs['Instance']); L.new(_vout, ip.inputs['Rotation']); L.new(_fout, ip.inputs['Scale'])
    L.new(gi.outputs[0], jg.inputs[0]); L.new(ip.outputs[0], jg.inputs[0]); L.new(jg.outputs[0], go.inputs[0])
    md.node_group = ng


# ======== 稻田：方塊 Rice 換成 田埂＋水田泥面＋一叢叢垂穗的金黃稻 ========
M_PADDY = mat_simple('V_PaddyMud', [(.3, (.08, .065, .04)), (.7, (.15, .12, .07))], 6, .25, .2)
M_RICE = mat_simple('V_Rice', [(.25, (.22, .2, .04)), (.6, (.45, .34, .07)), (.85, (.6, .45, .12))], 3, .6, .1)
M_RIDGE = mat_simple('V_Ridge', [(.3, (.12, .1, .05)), (.7, (.2, .2, .08))], 8, .9, .5)
FIELD_SPOTS = []
rclump = FL['rice_hill'](0); rclump.name = 'V_RiceHill'   # 不能叫 Rice…（下面迴圈會把 Rice 開頭的方塊全刪掉）   # 一叢稻：掃描稻葉 18 片＋5 根細長穀粒垂穗（舊的方片＋圓珠稻 12/07 換掉）
rclump.hide_render = True; rclump.location = (0, 0, -50)
ridge_tuft = FL['grass_tuft'](3); ridge_tuft.hide_render = True; ridge_tuft.location = (0, 0, -50)
for o in list(bpy.data.objects):
    if not o.name.startswith('Rice'):
        continue
    cx, cy = o.location.x, o.location.y; sx, sy = o.dimensions.x, o.dimensions.y
    bpy.data.objects.remove(o, do_unlink=True)
    z0 = max(gh(cx + dx_ * sx / 2, cy + dy_ * sy / 2) for dx_ in (-1, 0, 1) for dy_ in (-1, 0, 1)) + .04   # 12/07 原本 -.05 被地形蓋住，看到的是地面
    FIELD_SPOTS.append((cx, cy, z0, sx, sy))
    # 泥水面
    bpy.ops.mesh.primitive_plane_add(size=1, location=(cx, cy, z0)); pd = bpy.context.object; pd.name = 'V_Paddy'; pd.scale = (sx - .7, sy - .7, 1)
    bpy.ops.object.transform_apply(scale=True); link(pd, FL['M_MUD'])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(cx, cy, z0 + .03)); wt = bpy.context.object; wt.name = 'V_PaddyWater'; wt.scale = (sx - .7, sy - .7, 1)
    bpy.ops.object.transform_apply(scale=True); link(wt, FL['M_WATER'])
    # 田埂：四邊圓背土埂，上面長草
    for (ax, ay, bx, by) in ((-1, -1, 1, -1), (1, -1, 1, 1), (1, 1, -1, 1), (-1, 1, -1, -1)):
        A_ = Vector((cx + ax * sx / 2, cy + ay * sy / 2, z0)); B_ = Vector((cx + bx * sx / 2, cy + by * sy / 2, z0))
        cyl('V_RiceRidge', A_, B_, .32, FL['M_SOIL'], 10)
        ALL[-1].scale.z = .55
        gn_scatter(ALL[-1], ridge_tuft, 9.0, 'RidgeGrass', (.7, 1.3), FR2.randint(0, 999))   # 田埂長草（掃描草葉）
    # 12/07 轉角：圓土墩把兩段田埂接起來（原本方方切斷）
    for (ax, ay) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        bmc = bmesh.new()
        bmesh.ops.create_uvsphere(bmc, u_segments=12, v_segments=8, radius=.34,
                                  matrix=Matrix.Translation((cx + ax * sx / 2, cy + ay * sy / 2, z0)))
        oc_ = from_bm(bmc, 'V_RiceRidgeCorner', FL['M_SOIL']); oc_.scale.z = .55   # 跟田埂同樣壓扁
        gn_scatter(oc_, ridge_tuft, 9.0, 'RidgeGrass', (.7, 1.3), FR2.randint(0, 999))
    # 稻：撒在泥面上
    gn_scatter(pd, rclump, 20.0, 'RiceScatter', (.9, 1.15), FR2.randint(0, 999))   # 一叢一叢插：每平方公尺約 11 叢

# ======== 藥田畦：方塊 HerbRow 換成 土畦＋竹籬分格＋紫花、綠藥草 ========
M_LAVB = mat_simple('V_HerbLav', [(.3, (.3, .17, .45)), (.7, (.5, .32, .66))], 20, .6, .1)
M_HERBL = mat_simple('V_HerbLeaf', [(.3, (.12, .2, .06)), (.7, (.3, .4, .12))], 10, .6, .2)
bm = bmesh.new()   # 紫花叢
for k in range(18):
    a = FR2.uniform(0, 6.28); r = FR2.uniform(0, .18); hh = FR2.uniform(.35, .55)
    b0 = Vector((math.cos(a) * r, math.sin(a) * r, 0)); top = b0 + Vector((math.cos(a) * .08, math.sin(a) * .08, hh))
    bmesh.ops.create_cone(bm, segments=4, radius1=.004, radius2=.003, depth=hh, matrix=Matrix.Translation((b0 + top) / 2) @ (top - b0).to_track_quat('Z', 'Y').to_matrix().to_4x4())
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=.022, matrix=Matrix.Translation(top) @ Matrix.Diagonal((1, 1, 3.5, 1)))
lav = from_bm(bm, 'V_LavClump', M_LAVB); lav.hide_render = True; lav.location = (0, 0, -50)
bm = bmesh.new()   # 綠藥草叢（闊葉）
for k in range(10):
    a = k / 10 * 6.28; L_ = FR2.uniform(.18, .3)
    d = Vector((math.cos(a), math.sin(a), 0)); s_ = Vector((-d.y, d.x, 0))
    p0 = Vector((0, 0, .02)); p2 = d * L_ + Vector((0, 0, FR2.uniform(.15, .3)))
    vv = [bm.verts.new(v) for v in (p0, p0.lerp(p2, .5) + s_ * L_ * .25, p2, p0.lerp(p2, .5) - s_ * L_ * .25)]; bm.faces.new(vv)
hrb = from_bm(bm, 'V_HerbClump', M_HERBL); hrb.hide_render = True; hrb.location = (0, 0, -50)
try:
    _pw = FL['load_ph']('periwinkle_plant'); _ce = FL['load_ph']('celandine_01'); _da = FL['load_ph']('dandelion_01')
    PH_PLANTS = [(_pw[0], _da[0]), (_ce[0], _pw[-1]), (_pw[-1], _ce[0])]   # 每畦一主一副：紫花長春花／黃花白屈菜／蒲公英
except Exception as e_:
    print('PH plants missing', e_); PH_PLANTS = []
HERB_SPOTS = []
k_ = 0
for o in list(bpy.data.objects):
    if not o.name.startswith('HerbRow'):
        continue
    cx, cy = o.location.x, o.location.y; sx, sy = o.dimensions.x, o.dimensions.y
    bpy.data.objects.remove(o, do_unlink=True)
    z0 = gh(cx, cy)
    HERB_SPOTS.append((cx, cy, z0, sx, sy))
    box('V_HerbBed', (cx, cy, z0 + .08), (sx, sy - .1, .22), FL['M_SOIL'] if PH_PLANTS else M_SOIL, bev=.08)   # 12/07 掃描乾土
    bpy.ops.mesh.primitive_plane_add(size=1, location=(cx, cy, z0 + .19)); bt = bpy.context.object; bt.name = 'V_HerbBedTop'; bt.scale = (sx - .2, sy - .3, 1)
    bpy.ops.object.transform_apply(scale=True); link(bt, FL['M_SOIL'] if PH_PLANTS else M_SOIL)
    if PH_PLANTS:   # 12/07：掃描花草（Poly Haven）取代舊的方片藥草／圓珠紫花
        _pl = PH_PLANTS[k_ % len(PH_PLANTS)]
        gn_scatter(bt, _pl[0], 22.0, 'HerbScatter', (1.6, 2.2), k_)
        gn_scatter(bt, _pl[1], 10.0, 'HerbScatter2', (1.4, 2.0), k_ + 50)
    else:
        gn_scatter(bt, lav if k_ % 3 == 0 else hrb, 6.0, 'HerbScatter', (.8, 1.2), k_)
    # 畦邊竹籬
    for sgn in (-1, 1):
        y_ = cy + sgn * (sy / 2 + .05)
        n_ = int(sx / .3)
        for j in range(n_ + 1):
            x_ = cx - sx / 2 + j * sx / n_
            cyl('V_HerbPicket', (x_, y_, z0), (x_, y_, z0 + .45 + FR2.uniform(-.04, .04)), .015, M_STRAW, 5)
        cyl('V_HerbRail', (cx - sx / 2, y_, z0 + .3), (cx + sx / 2, y_, z0 + .3), .015, M_STRAW, 5)
    k_ += 1

for o in list(bpy.data.objects):
    if o.name.startswith('Fence') and o.type == 'MESH':
        bpy.data.objects.remove(o, do_unlink=True)

# ======== 演武場：方塊圍籬、木樁、涼棚、旗子換掉 ========
for o in list(bpy.data.objects):
    if o.name.startswith(('YardFence', 'YardShelter', 'FlagCloth')) or (o.name.startswith('Flag') and o.type == 'MESH') or o.name.startswith('Post'):
        bpy.data.objects.remove(o, do_unlink=True)
zy = gh(*YARD_C)
# 圍籬：圓木樁（頂端削尖、綁麻繩）＋兩道橫木，西側開口
pts_ = []
for k in range(64):
    a = k / 64 * 2 * math.pi
    if abs(math.atan2(math.sin(a - math.pi), math.cos(a - math.pi))) < .25:
        pts_.append(None); continue
    pts_.append((YARD_C[0] + YARD_R * math.cos(a), YARD_C[1] + YARD_R * math.sin(a)))
for k, p_ in enumerate(pts_):
    if p_ is None:
        continue
    z = gh(*p_); hh = 1.15 + FR2.uniform(-.08, .08)
    cyl('V_YardPost', (p_[0], p_[1], z - .1), (p_[0], p_[1], z + hh), .085, M_LOG, 10)
    lathe('V_YardPostTip', [(.085, 0), (.06, .08), (0, .16)], (p_[0], p_[1], z + hh), M_LOG, 10)
    q_ = pts_[(k + 1) % len(pts_)]
    if q_ is not None:
        for hz in (.45, .9):
            cyl('V_YardRail', (p_[0], p_[1], z + hz), (q_[0], q_[1], gh(*q_) + hz), .045, M_WD, 8)
    if k % 4 == 0:
        lathe('V_YardRope', [(.09, -.04), (.1, 0), (.09, .04)], (p_[0], p_[1], z + .9), M_STRAW, 12)
# 旗桿＋紅旗（布有波浪）
fx, fy = YARD_C[0] - 8, YARD_C[1] + 8; fz = gh(fx, fy)
cyl('V_FlagPole', (fx, fy, fz - .2), (fx, fy, fz + 7.2), .07, M_WD, 10)
lathe('V_FlagTop', [(0, 0), (.08, .05), (0, .25)], (fx, fy, fz + 7.2), M_WD2, 10)
M_FLAG = mat_simple('V_FlagRed', [(.3, (.42, .06, .04)), (.7, (.6, .1, .06))], 6, .85, .1)
bm = bmesh.new(); nu, nv = 16, 8; FW, FH = 1.8, 1.25
vv = [[bm.verts.new((fx + .05 + FW * i / nu, fy + .12 * math.sin(i / nu * 6.28 * 1.2 + j * .2) * (i / nu), fz + 6.9 - FH * j / nv - .1 * (i / nu) ** 2)) for j in range(nv + 1)] for i in range(nu + 1)]
for i in range(nu):
    for j in range(nv):
        bm.faces.new((vv[i][j], vv[i + 1][j], vv[i + 1][j + 1], vv[i][j + 1]))
fo = from_bm(bm, 'V_Flag', M_FLAG); fo.modifiers.new('s', 'SOLIDIFY').thickness = .01
for k in range(7):
    a = k / 7 * 2 * math.pi + .3; rr_ = 6.5 + FR2.uniform(-1, 1)
    px_, py_ = YARD_C[0] + rr_ * math.cos(a), YARD_C[1] + rr_ * math.sin(a); pz_ = gh(px_, py_); hh = FR2.uniform(1.4, 2.0)
    cyl('V_TrainPost', (px_, py_, pz_ - .2), (px_, py_, pz_ + hh), .16, M_LOG, 14)
    lathe('V_TrainPostTop', [(.16, 0), (.12, .04), (0, .06)], (px_, py_, pz_ + hh), M_LOG, 14)
    for hz in (hh - .35, hh - .25):
        lathe('V_TrainRope', [(.17, -.04), (.185, 0), (.17, .04)], (px_, py_, pz_ + hz), M_STRAW, 16)
# 茅草涼棚：四根柱、斜頂（厚茅草層）＋兵器架
M_THATCH = mat_simple('V_Thatch', [(.3, (.28, .22, .12)), (.7, (.48, .4, .22))], 60, .95, .7)
sx_, sy_ = YARD_C[0] + 3, YARD_C[1] + 10.2; sz_ = gh(sx_, sy_)
for dx in (-2.8, 2.8):
    for dy in (-1.5, 1.5):
        cyl('V_ShelterPost', (sx_ + dx, sy_ + dy, sz_), (sx_ + dx, sy_ + dy, sz_ + (2.4 if dy < 0 else 2.9)), .1, M_LOG, 10)
for dy, hz in ((-1.5, 2.4), (1.5, 2.9)):
    cyl('V_ShelterBeam', (sx_ - 3.1, sy_ + dy, sz_ + hz), (sx_ + 3.1, sy_ + dy, sz_ + hz), .1, M_LOG, 10)
bm = bmesh.new()
for layer in range(4):   # 一層層茅草片，往下垂邊
    y0 = sy_ - 2.0 + layer * .95; y1 = y0 + 1.3
    z0 = sz_ + 2.35 + (y0 - (sy_ - 2.0)) / 3.6 * .6 + .08; z1 = z0 + .45
    for i in range(30):
        x = sx_ - 3.3 + i * 6.6 / 30; jit = FR2.uniform(-.06, .06)
        v = [bm.verts.new((x, y0 + jit, z0 - .12)), bm.verts.new((x + .24, y0 + jit, z0 - .12)), bm.verts.new((x + .24, y1, z1)), bm.verts.new((x, y1, z1))]
        bm.faces.new(v)
th = from_bm(bm, 'V_Thatch', M_THATCH); th.modifiers.new('s', 'SOLIDIFY').thickness = .12
# 兵器架：兩根柱一根橫木，靠著幾根長棍
rx_, ry_ = YARD_C[0] + 9, YARD_C[1] + 6; rz_ = gh(rx_, ry_)
for dx in (-1.1, 1.1):
    cyl('V_RackPost', (rx_ + dx, ry_, rz_), (rx_ + dx, ry_, rz_ + 1.6), .06, M_WD, 8)
cyl('V_RackBar', (rx_ - 1.25, ry_, rz_ + 1.45), (rx_ + 1.25, ry_, rz_ + 1.45), .05, M_WD, 8)
for k in range(7):
    x = rx_ - .9 + k * .3
    cyl('V_Staff', (x, ry_ + .45, rz_), (x + FR2.uniform(-.05, .05), ry_ - .02, rz_ + 1.95), .025, M_WD2, 6)
print('FIELDS YARD DONE')

# ======== 矮石牆：民居巷、村口的房子前院一圈乾砌石牆（圓鈍石塊三層、頂上長草），中間留門口 ========
bmw = bmesh.new(); wtv = []; wall_tops = []


def dry_wall(A_, B_, h=.5):
    A_, B_ = Vector(A_), Vector(B_); L_ = (B_ - A_).length
    if L_ < .5:
        return
    dv = (B_ - A_).normalized(); rz = math.atan2(dv.y, dv.x)
    z_ = 0.0; row = 0
    while z_ < h - .1:
        hh = FR2.uniform(.14, .2); t = FR2.uniform(0, .2) if row % 2 else 0
        while t < L_:
            ln = min(FR2.uniform(.25, .45), L_ - t)
            p = A_ + dv * (t + ln / 2)
            c = Vector((p.x, p.y, gh(p.x, p.y) + z_ + hh * .5))
            M_ = Matrix.Translation(c) @ Matrix.Rotation(rz + FR2.uniform(-.06, .06), 4, 'Z') @ Matrix.Rotation(FR2.uniform(-.06, .06), 4, 'X') @ Matrix.Diagonal((ln * .95, FR2.uniform(.3, .4), hh * .95, 1))
            r_ = bmesh.ops.create_cube(bmw, size=1, matrix=M_)
            for v_ in r_['verts']:
                v_.co += Vector((FR2.uniform(-.02, .02), FR2.uniform(-.02, .02), FR2.uniform(-.015, .015)))
            wtv.extend([FR2.random()] * 8)
            t += ln * .92
        z_ += hh * .85; row += 1
    wall_tops.append((A_, B_, h))


for hid in ('H08', 'H09', 'H10', 'H11', 'H12', 'H13', 'H14', 'H15', 'H23', 'H24'):
    x, y, w, d, st, f, tag = HOUSES[int(hid[1:]) - 1]
    rot = math.atan2(f[1] - y, f[0] - x) + math.pi / 2; c, s_ = math.cos(rot), math.sin(rot)
    W_ = lambda lx, ly: (x + lx * c - ly * s_, y + lx * s_ + ly * c)
    yd = -d / 2 - 2.6     # 前院深 2.6 m（剛好到路邊）
    gap = 1.0             # 門口開口半寬
    for (a_, b_) in (((-w / 2 - .3, -d / 2 + .3), (-w / 2 - .3, yd)), ((w / 2 + .3, -d / 2 + .3), (w / 2 + .3, yd)),
                     ((-w / 2 - .3, yd), (-gap, yd)), ((gap, yd), (w / 2 + .3, yd))):
        A__, B__ = W_(*a_), W_(*b_)
        if any(math.hypot(cm[2][0] - (A__[0] + B__[0]) / 2, cm[2][1] - (A__[1] + B__[1]) / 2) < 6 for cm in VIEWS):
            continue   # 設計圖相機站的地方不擋
        dry_wall(A__, B__)
wo = from_bm(bmw, 'V_DryWall', M_ST)
at = wo.data.attributes.new('tv', 'FLOAT', 'POINT')
for i in range(len(wo.data.vertices)):
    at.data[i].value = wtv[i] if i < len(wtv) else .5
_wb = wo.modifiers.new('bv', 'BEVEL'); _wb.width = .03; _wb.segments = 2; _wb.limit_method = 'NONE'
bmt = bmesh.new()   # 牆頂草
for (A_, B_, h) in wall_tops:
    L_ = (B_ - A_).length; n_ = int(L_ / .25)
    for k in range(n_):
        p = A_.lerp(B_, (k + FR2.random()) / max(1, n_)); base = Vector((p.x, p.y, gh(p.x, p.y) + h - .05))
        for _ in range(FR2.randint(2, 5)):
            a = FR2.uniform(0, 6.28); hh = FR2.uniform(.08, .22)
            dv = Vector((math.cos(a) * .4, math.sin(a) * .4, 1)).normalized(); sd = Vector((-math.sin(a), math.cos(a), 0)) * .008
            v = [bmt.verts.new(base - sd), bmt.verts.new(base + sd), bmt.verts.new(base + dv * hh)]; bmt.faces.new(v)
from_bm(bmt, 'V_WallGrass', M_BG)
print('DRY WALLS', len(wall_tops))

# ======== 石堰＋水渠石板橋：方塊換掉；方塊麻袋拿掉 ========
for o in list(bpy.data.objects):
    if o.name.startswith(('Sack', 'Weir', 'SlabBridge')) and o.type == 'MESH':
        bpy.data.objects.remove(o, do_unlink=True)
# 石堰：斜跨溪的一道低石牆（兩層大塊石，頂面平），下游一階一階的跌水石
_wx, _wy = WEIR; _wa = math.radians(-20); _wd = Vector((math.cos(_wa), math.sin(_wa))); _wn = Vector((-_wd.y, _wd.x))
_wz0 = gh(_wx, _wy); _wl = gh(_wx, _wy) + 1.05
bmw2 = bmesh.new(); wtv2 = []
for row, (zt, off, sc_) in enumerate(((_wl + .15, 0, 1.0), (_wl - .25, -.7, .9), (_wl - .6, -1.3, .8))):
    t = -5.2
    while t < 5.2:
        ln = FR2.uniform(.6, 1.0)
        c = Vector((_wx, _wy)) + _wd * (t + ln / 2) + _wn * off
        h_ = zt - _wz0 + .3
        M_ = Matrix.Translation((c.x, c.y, _wz0 - .3 + h_ / 2)) @ Matrix.Rotation(_wa + FR2.uniform(-.05, .05), 4, 'Z') @ Matrix.Diagonal((ln * .96, .75 * sc_, h_, 1))
        r_ = bmesh.ops.create_cube(bmw2, size=1, matrix=M_)
        for v_ in r_['verts']:
            v_.co += Vector((FR2.uniform(-.04, .04), FR2.uniform(-.04, .04), FR2.uniform(-.03, .02)))
        wtv2.extend([FR2.random()] * 8)
        t += ln
wo2 = from_bm(bmw2, 'V_Weir', M_ST)
_at = wo2.data.attributes.new('tv', 'FLOAT', 'POINT')
for i in range(len(wo2.data.vertices)):
    _at.data[i].value = wtv2[i]
_b = wo2.modifiers.new('bv', 'BEVEL'); _b.width = .04; _b.segments = 2; _b.limit_method = 'NONE'
# 跌水白浪：每階下緣一條
bmf2 = bmesh.new()
for off, zz in ((-.45, _wl - .02), (-1.05, _wl - .4), (-1.7, _wl - .7)):
    for k in range(40):
        t = FR2.uniform(-5, 5); c = Vector((_wx, _wy)) + _wd * t + _wn * (off + FR2.uniform(-.15, .15))
        bmesh.ops.create_icosphere(bmf2, subdivisions=1, radius=FR2.uniform(.08, .18), matrix=Matrix.Translation((c.x, c.y, zz)) @ Matrix.Diagonal((1.8, 1, .25, 1)))
from_bm(bmf2, 'V_WeirFoam', M_FOAM)
# 水渠石板橋：兩塊長石板架在兩邊石墩上
_sx, _sy = SLAB_BRIDGE; _sz = gh(_sx, _sy)
for dx in (-1.6, 1.6):
    box('V_SlabPier', (_sx + dx, _sy, _sz - .1), (.7, 1.8, .6), M_ST, bev=.04); set_attr(ALL[-1], 'tv', lambda co: FR2.random())
for dy in (-.42, .42):
    box('V_Slab', (_sx, _sy + dy, _sz + .25), (4.2, .8, .16), M_ST, (0, 0, FR2.uniform(-.02, .02)), bev=.03); set_attr(ALL[-1], 'tv', lambda co: .55)
print('WEIR DONE')
