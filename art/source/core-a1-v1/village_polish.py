# ---- 12/05 第二輪（核心組）：攤子讓開樹台、草地重鋪、路邊長高草雜草野花、遠山重做（岩壁＋空氣層）、擋鏡頭的樹拿掉 ----
#   a1_village.py 在 village_road／village_water 之後 exec；單獨測：blender -b village/A1_village.blend -P village_polish.py -- pol=P3,K5  → village/pol_P3.png
import bpy, math, random, sys, time
import numpy as np
from mathutils import Vector, Matrix, noise
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
_pt0 = time.time(); PR_ = random.Random(1206); PRN = np.random.default_rng(1206); _A1 = 'D:/chengtian/4-素材與快取/a1-scene/'; _PTEST = 'ONLY' not in globals()
_ORDER = 'K2,E1,E2,P1,K4,H3,A1,T1,P3,K5,X1,X2,N1'.split(',')
if _PTEST:
    _s = open('D:/chengtian/4-素材與快取/bark-sample/a1_plan.py', encoding='utf-8').read(); _g = {'math': math}; exec(_s[_s.index('# ---------------- 平面配置'):_s.index('# ---------------- 地形')], _g)
    for k_ in ('ROAD_MAIN', 'LANE_HOME', 'PATH_WEST', 'PATH_EAST', 'PATH_NORTH', 'PATH_HERB', 'FOOTPATHS', 'CREEK', 'CHANNEL', 'PLAZA_C', 'PLAZA_R', 'YARD_C', 'YARD_R', 'HOUSES', 'HERB', 'ALCH', 'MILL', 'PAVILION', 'PAV2', 'VIEWS'): globals()[k_] = _g[k_]
    sc = bpy.context.scene
    ONLY = next((a_[4:].split(',') for a_ in sys.argv if a_.startswith('pol=')), ['P3'])
_gs = open(_A1 + 'village_ground.py', encoding='utf-8').read(); exec(_gs[_gs.index('_R = random'):_gs.index("if 'VIEWS' not in globals()")])
if _PTEST:
    for o in list(bpy.data.objects):
        if o.name.startswith(('V_Ground2', 'V_Edge2')): bpy.data.objects.remove(o)
_rs = open(_A1 + 'village_road.py', encoding='utf-8').read(); exec(_rs[_rs.index('RD = [('):_rs.index('# 網格：')]); exec(_rs[_rs.index('def edge_in('):_rs.index('E_, *_r = edge_in')])
from mathutils.bvhtree import BVHTree
gob = bpy.data.objects['Ground']; _gm = gob.data; GT = BVHTree.FromPolygons([v.co.copy() for v in _gm.vertices], [tuple(p.vertices) for p in _gm.polygons])
def gz(x, y):
    h = GT.ray_cast(Vector((x, y, 60)), Vector((0, 0, -1))); return h[0].z if h[0] else 0.
_V = {v[0]: v for v in VIEWS}
_KO = {'K1': ((-50.5, -41, 2.2), (-28, -15, 3.2), 22), 'P4': ((-17.3, 3.4, 2.2), (0, 0, 6.0), 17)}
_CV = {k: (Vector((_KO.get(k, (v[2], v[3]))[0])), Vector(_KO.get(k, (v[2], v[3]))[1])) for k, v in _V.items() if not k.startswith('OV')}

# 1. 攤子：P2、P3、P4 看樹台的視線讓開；前景左邊各留一攤（設計圖 P3、P4 左邊那攤）。貨物跟著攤子一起搬
MOVE = {12: (14.5, -8.7, (.45, 1)), 11: (12.1, -13.2, (1, .05)), 13: (15.2, 10.2, (-1, -.55)), 8: (-13.6, 10.0, (-.45, -1)), 7: (-13.0, -12.3, (-1, 0)), 16: (8.3, 16.0, (-.55, -1))}
bpy.context.view_layer.update(); loose = [o for o in bpy.data.objects if o.parent is None and o.name.startswith('HPROP')]; mv = 0
for k_, (nx, ny, f_) in MOVE.items():
    s_ = bpy.data.objects.get(f'A1_Stall{k_}')
    if not s_ or s_.get('moved2') == str((nx, ny)): continue
    s_['moved2'] = str((nx, ny)); W0 = s_.matrix_world.copy(); c0 = W0.translation.copy(); rz = math.atan2(f_[1], f_[0]) + math.pi / 2
    W1 = Matrix.Translation((nx, ny, c0.z)) @ Matrix.Rotation(rz, 4, 'Z'); D_ = W1 @ W0.inverted()
    for o in loose:
        t = o.matrix_world.translation
        if (W0.inverted() @ t).xy.length < 2.15 and t.z < c0.z + 3.2: o.matrix_world = D_ @ o.matrix_world; mv += 1
    s_.matrix_world = W1
print('STALLS', mv, flush=True)

# 2. 鏡頭正前方的樹拿掉；樹葉不要螢光綠
rm = 0
for o in list(bpy.data.objects):
    if o.name.startswith('V_FOREST') and o.parent is None:
        p = o.matrix_world.translation
        if any((p.xy - c_.xy).length < 13 for c_, t_ in _CV.values()):
            for ch in list(o.children_recursive): bpy.data.objects.remove(ch)
            bpy.data.objects.remove(o); rm += 1
for o in list(bpy.data.objects):      # 鏡頭腳邊的大蕨、灌木
    if o.name.startswith(('GREEN', 'BANKGREEN')) and any((o.matrix_world.translation.xy - c_.xy).length < 3.6 for c_, t_ in _CV.values()):
        for ch in [o] + list(o.children_recursive): ch.hide_render = True
        rm += 1
print('NEARTREES', rm)
# 樹台北面的石階（設計圖 P2）：南面那組轉半圈、縮窄
st_ = bpy.data.objects.get('PZ01_Steps')
if st_ and 'PZ01_StepsN' not in bpy.data.objects:
    s2_ = st_.copy(); s2_.name = 'PZ01_StepsN'; sc.collection.objects.link(s2_); s2_.parent = None; s2_.matrix_world = Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Diagonal((.72, 1.0, 1, 1)) @ st_.matrix_world
# 老樟樹冠反白：葉面不要那麼亮、帶一點黃
for m in bpy.data.materials:
    if m.use_nodes and (m.name == 'Leaf' or m.name.startswith('Leaf.')) and not m.get('lit3'):
        m['lit3'] = 1; N, L = m.node_tree.nodes, m.node_tree.links; B = next((q for q in N if q.type == 'BSDF_PRINCIPLED'), None)
        if not B: continue
        B.inputs['Specular IOR Level'].default_value = .18
        if not B.inputs['Roughness'].is_linked: B.inputs['Roughness'].default_value = .75
        ip = B.inputs['Base Color']
        if ip.is_linked: L.new(K.mix(N, L, 1, ip.links[0].from_socket, (.88, .80, .48), 'MULTIPLY'), ip)
        print('CAMPHORLEAF', m.name)
# 演武場：涼棚、旗桿換成 TS01、TS02；粗模兵器架拿掉
TSB = _A1 + 'ts01/TS01_Shelter_v001.blend'
if 'TS01_Shelter' not in bpy.data.objects:
    for o in list(bpy.data.objects):
        if o.name.startswith(('V_Shelter', 'V_Thatch', 'V_Flag', 'V_Rack', 'V_Staff')): bpy.data.objects.remove(o)
    with bpy.data.libraries.load(TSB) as (a_, b_): b_.objects = list(a_.objects)
    for o in b_.objects: sc.collection.objects.link(o)
    for n_, (x_, y_), rz_ in (('TS01_Shelter', (50.5, 9.5), 0), ('TS02_Flagpole', (43.5, 6.0), -.35)): o = bpy.data.objects[n_]; o.location = (x_, y_, gz(x_, y_)); o.rotation_euler.z = rz_
bpy.context.view_layer.update()
for m in bpy.data.materials:
    if m.use_nodes and 'TR03_Leaves' in m.name and not m.get('lit2'):
        m['lit2'] = 1; N, L = m.node_tree.nodes, m.node_tree.links
        for r_ in [n for n in N if n.type == 'VALTORGB' and len(n.color_ramp.elements) == 3]:
            for e_, c_ in zip(r_.color_ramp.elements, ((1.10, 1.06, .98), (1.45, 1.27, 1.06), (1.85, 1.46, 1.10))): e_.color = (*c_, 1)
        for mx_ in [n for n in N if n.type == 'MIX_RGB' and n.blend_type == 'MULTIPLY' and abs(n.inputs[2].default_value[0] - 2.6) < .05]: mx_.inputs[2].default_value = (1.55, 1.42, 1.10, 1)

for m in bpy.data.materials:      # 柳葉：深一點的柳綠，不要泛白
    if m.use_nodes and m.name.startswith('M_TreeV2_Leaf') and not m.get('wl3'):
        m['wl3'] = 1; N = m.node_tree.nodes
        for n in N:
            if n.type == 'VALTORGB': n.color_ramp.elements[0].color = (.050, .100, .016, 1); n.color_ramp.elements[-1].color = (.165, .235, .045, 1)
            if n.type == 'BSDF_PRINCIPLED': n.inputs['Specular IOR Level'].default_value = .2; n.inputs['Roughness'].default_value = .65; print('WILLOW MAT', m.name, n.inputs['Base Color'].is_linked, [l.from_node.type for l in n.inputs['Base Color'].links])
# 3. 草地底色：深一點的黃綠褐（草縫裡看到的是土和枯草，不是灰綠水泥）
ca = _gm.color_attributes[0]; nC = len(ca.data); VC = np.zeros(nC * 4, np.float32); ca.data.foreach_get('color', VC); VC = VC.reshape(-1, 4)
li = np.zeros(len(_gm.loops), np.int32); _gm.loops.foreach_get('vertex_index', li); co = np.zeros(len(_gm.vertices) * 3, np.float32); _gm.vertices.foreach_get('co', co); co = co.reshape(-1, 3); vi = li if ca.domain == 'CORNER' else np.arange(nC)
gx, gy = co[vi, 0].astype(float), co[vi, 1].astype(float); cd = pd(gx, gy, CREEK)[0]; gr_ = (VC[:, 1] > VC[:, 0] - .02) & (cd > 5.2); n1 = vn(gx, gy, .05, 41, 4)[:, None]
VC[gr_, :3] = (np.array([.115, .118, .042]) * (1 + .22 * n1) + np.array([.02, .004, 0]) * np.clip(n1, 0, 1))[gr_]; _pb = [[o.matrix_world @ Vector(q) for q in o.bound_box] for o in bpy.data.objects if o.name.startswith('V_Paddy')]
PAD = [((min(q.x for q in b) + max(q.x for q in b)) / 2, (min(q.y for q in b) + max(q.y for q in b)) / 2, (max(q.x for q in b) - min(q.x for q in b)) / 2 + .55, (max(q.y for q in b) - min(q.y for q in b)) / 2 + .55) for b in _pb]; print('PADDY', [[round(q, 1) for q in p_] for p_ in PAD])
def door(x, y):      # 門口前面踩出來的地
    m = np.zeros(x.shape, bool)
    for hx, hy, w, d, st, f, tag in HOUSES:
        r = math.atan2(f[1] - hy, f[0] - hx) + math.pi / 2; c, s = math.cos(r), math.sin(r); lx, ly = (x - hx) * c + (y - hy) * s, -(x - hx) * s + (y - hy) * c; k = .25 * vn(x, y, .9, 71, 3); m |= (np.abs(lx) < w * .36 + 2 * k) & (ly < 0) & (ly > -d / 2 - 2.7 + 3 * k)
    return m
gr_ = (cd > 5.2) & (np.hypot(gx - PLAZA_C[0], gy - PLAZA_C[1]) > 23.8) & (edge_in(gx, gy)[0] < -.05) & ~door(gx, gy) & ~((np.abs(gx - HERB[0]) < HERB[2] / 2 + .3) & (np.abs(gy - HERB[1]) < HERB[3] / 2 + .3)); VC[gr_, :3] = (np.array([.115, .118, .042]) * (1 + .22 * n1) + np.array([.02, .004, 0]) * np.clip(n1, 0, 1))[gr_]
m_ = _gm.materials[0]; N, L = m_.node_tree.nodes, m_.node_tree.links; B = next(q for q in N if q.type == 'BSDF_PRINCIPLED'); vc_ = next(q for q in N if q.type == 'VERTEX_COLOR')      # 地面材質：不再疊深灰泥貼圖
if not m_.get('g3'): m_['g3'] = 1; oc = N.new('ShaderNodeTexCoord').outputs['Object']; f1, f2 = K.nz(N, L, 2.6, 8, .68, None, oc), K.nz(N, L, 22, 6, .7, None, oc); c_ = K.mix(N, L, 1, vc_.outputs[0], K.ramp(N, L, f1, [(.33, (.55, .52, .48)), (.5, (1, 1, 1)), (.68, (1.5, 1.45, 1.35))]), 'MULTIPLY'); c_ = K.mix(N, L, 1, c_, K.ramp(N, L, f2, [(.34, (.68, .66, .62)), (.5, (1, 1, 1)), (.66, (1.3, 1.28, 1.2))]), 'MULTIPLY'); L.new(c_, B.inputs['Base Color']); L.new(K.bump(N, L, f2, .7, .015, K.bump(N, L, f1, .8, .05)), B.inputs['Normal']); B.inputs['Roughness'].default_value = .95
er_ = ~gr_ & (cd > 5.2) & (np.hypot(gx - PLAZA_C[0], gy - PLAZA_C[1]) > 23.5); VC[er_, :3] = (np.array([.150, .108, .060]) * (1 + .25 * n1))[er_]      # 路、門口、田邊：夯土色，不要灰水泥
bd_ = cd <= 5.2; VC[bd_, :3] = (.040, .042, .028); ca.data.foreach_set('color', VC.ravel())
for m in bpy.data.materials:      # 竹葉偏藍 → 暖一點的黃綠
    if m.use_nodes and m.name.startswith('Bamboo_') and not m.get('warm2'):
        m['warm2'] = 1; N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); ip = B.inputs['Base Color']; k_ = (1.75, 1.35, .62) if 'Leaf' in m.name else (1.35, 1.12, .70)
        if ip.is_linked: L.new(K.mix(N, L, 1, ip.links[0].from_socket, k_, 'MULTIPLY'), ip)
        else: ip.default_value = (*[min(1, a * b) for a, b in zip(ip.default_value, k_)], 1)
        print('BAMBOOMAT', m.name, ip.is_linked)

# 4. 草：一整塊一整塊的草皮（每塊 420 片葉，高矮混），再混闊葉、三葉草、野花；越遠越大塊
def weed(name, h, n):      # 路邊、牆腳的高草：直立的莖，葉子一路互生，頂上一串小花穗
    b = K.LeafBuf()
    for _ in range(n):
        out, d, s, up = _frame(_R.uniform(0, 6.28), _R.uniform(.05, .45)); L_ = h * _R.uniform(.55, 1.1); a0 = _R.uniform(0, 6.28); base = Vector((_R.uniform(-.13, .13), _R.uniform(-.13, .13), -.01)); g = _R.uniform(.8, 1.2)
        for q in (0, 1.57):
            s2 = (s * math.cos(q) + up * math.sin(q)).normalized(); b.leaf(base, d, s2, d.cross(s2), L_, .003, lambda u: 1 - .6 * u, 0, 0, 0, (.8, .8, .6), (1, 1, .7), 3, 1)
        k = int(9 + L_ * 22)
        for j in range(k):
            t = .06 + .9 * j / k; o2, d2, sd, u2 = _frame(a0 + j * 2.4, _R.uniform(.8, 2.2)); sz = .13 * (1 - .65 * t) * _R.uniform(.7, 1.15) * (h / .5) ** .5
            b.leaf(base + d * L_ * t, d2, sd, u2, sz, sz * .19, K.OVAL, .3, .1, _R.uniform(.2, .6), (.65 * g, .75 * g, .65 * g), (1.25 * g, 1.2 * g, .8 * g), 5, 2, _R.uniform(-.4, .4))
    return _finish(b, name, [G_BROAD], [])


if 'VL_Protos' not in bpy.data.collections:
    LC = bpy.data.collections.new('VL_Protos'); obs = [patch(f'l{k:02d}', _R.uniform(.10, .15), 430, .40, .10) for k in range(5)] + [patch(f'l{k:02d}', _R.uniform(.19, .28), 400, .38, .14) for k in range(5, 9)] + [patch(f'l{k:02d}', _R.uniform(.42, .62), 170, .20, .22) for k in range(9, 13)]
    obs += [weed(f'l{k:02d}', _R.uniform(.35, .75), _R.randint(5, 9)) for k in range(13, 19)]; Y = (.85, .52, .02)
    obs += [plantain(f'l{k:02d}', _R.randint(9, 14), _R.uniform(.12, .2), _R.uniform(.022, .036)) for k in range(19, 21)] + [clover(f'l{k:02d}', 110, .3) for k in range(21, 23)]
    obs += [wildflower('l23', 16, .30, (1.1, 1.1, 1.1), Y, 11, .014, 4), wildflower('l24', 13, .26, (1.2, .85, .06), Y, 6, .013, 4), wildflower('l25', 15, .38, (.62, .42, .95), Y, 10, .015, 5), wildflower('l26', 12, .3, (1.1, .62, .72), (.9, .8, .4), 5, .013, 4)]
    for o in obs:
        for c in list(o.users_collection): c.objects.unlink(o)
        LC.objects.link(o)
LC = bpy.data.collections['VL_Protos']; print('LAWN PROTOS', round(time.time() - _pt0), flush=True)
VEG_ = [(-12, -84), (20, -98), (21, -44), (52, -55), (-7, 43)]
def allow(x, y):      # 可以長草的地方；同時回傳離路、離牆多遠
    e = edge_in(x, y)[0]; dp = np.hypot(x - PLAZA_C[0], y - PLAZA_C[1]); wall = np.full(x.shape, 9.); ok = (e < -.12) & (dp > 24.0) & (pd(x, y, CREEK)[0] > 6.25) & (pd(x, y, CHANNEL)[0] > 1.25)
    for hx, hy, w, d, st, f, tag in list(HOUSES) + [(ALCH[0], ALCH[1], 7, 5.5, 1, (-16, -66), 'al')]:
        r = math.atan2(f[1] - hy, f[0] - hx) + math.pi / 2; c, s = math.cos(r), math.sin(r); lx, ly = (x - hx) * c + (y - hy) * s, -(x - hx) * s + (y - hy) * c
        qx, qy = np.abs(lx) - w / 2, np.abs(ly) - d / 2; dd = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0); wall = np.minimum(wall, dd)
    for a, b in VEG_: ok &= ~((np.abs(x - a) < 2.7) & (np.abs(y - b) < 2.0))
    ok &= ~((np.abs(x - HERB[0]) < HERB[2] / 2 + .3) & (np.abs(y - HERB[1]) < HERB[3] / 2 + .3)) & ~door(x, y) & (np.hypot(x - PAVILION[0], y - PAVILION[1]) > 3.6) & (np.hypot(x - PAV2[0], y - PAV2[1]) > 3.6) & (np.hypot(x - MILL[0], y - MILL[1]) > 4.4)
    for a, b, c, d in PAD: ok &= ~((np.abs(x - a) < c) & (np.abs(y - b) < d))
    return ok & (wall > .22), e, wall, dp


old = bpy.data.objects.get('V_GroundCover')
if old: old.hide_render = True; old.hide_viewport = True
G2 = []; CNT = {}; B = next(q for q in G_BROAD.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'); B.inputs['Roughness'].default_value = .7; B.inputs['Specular IOR Level'].default_value = .2
for code in ONLY:
    if code not in _CV: continue
    cp, ct = _CV[code]; fw = (ct.xy - cp.xy).normalized(); sd = Vector((-fw.y, fw.x)); n = 52000
    u = PRN.random(n); dd = np.where(u < .16, 1 + 9 * np.sqrt(u / .16), 10 * 13. ** ((u - .16) / .84)); wd = .90 + .2 * np.clip((10 - dd) / 10, 0, 1); lt = PRN.uniform(-1, 1, n) * wd * (dd + 1.2)
    x, y = cp.x + fw.x * dd + sd.x * lt, cp.y + fw.y * dd + sd.y * lt; ok, e, wall, dp = allow(x, y)
    cam_ = np.full(n, 99.)
    for c2, t2 in _CV.values():
        f_ = (t2.xy - c2.xy).normalized(); a_ = (x - c2.x) * f_.x + (y - c2.y) * f_.y; b_ = np.abs(-(x - c2.x) * f_.y + (y - c2.y) * f_.x); cam_ = np.minimum(cam_, np.where((a_ > -1) & (b_ < 1.2 + a_ * 1.0), np.hypot(x - c2.x, y - c2.y), 99))
    bare = vn(x, y, .45, 51, 3); ok &= ~((bare < -.42) & (PRN.random(n) < .7)); x, y, dd, e, wall, dp, cam_ = [a[ok] for a in (x, y, dd, e, wall, dp, cam_)]; m = len(x)
    hi, fl, cl, ty = vn(x, y, .13, 52, 3), vn(x, y, .20, 53, 3), vn(x, y, .3, 54, 3), vn(x, y, .10, 55, 2); r = PRN.random(m); far = 1 + np.clip(dd - 12, 0, 80) * .022
    rim = np.clip(1 - np.minimum(np.minimum(-e, wall), np.where(dp < 27, dp - 24, 9)) / 1.5, 0, 1) * np.clip(.55 + 1.3 * cl, 0, 1)      # 路邊、牆腳、廣場外圈：沒人踩到，長得高
    pid = PRN.integers(0, 5, m); sz = PRN.uniform(.8, 1.2, m)
    q = (hi > .02) & (r < .75) & (cam_ > 7); pid[q] = PRN.integers(5, 9, q.sum())
    q = (PRN.random(m) < .05 + .05 * (cl > .1)) & (dd < 45); pid[q] = PRN.integers(19, 23, q.sum())
    q = PRN.random(m) < .012 + .10 * np.clip(fl - .08, 0, 1) * 3; pid[q] = 23 + np.clip(((ty[q] + .5) * 4).astype(int), 0, 3); far = np.where(q, 1 + (far - 1) * .3, far)
    q = (PRN.random(m) < rim * .34) & (cam_ > 5.5); w_ = PRN.random(m); pid = np.where(q, np.where(w_ < .40, PRN.integers(9, 13, m), np.where(w_ < .66, PRN.integers(13, 19, m), 23 + np.clip(((ty + .5) * 4).astype(int), 0, 3))), pid); sz = np.where(q, PRN.uniform(.75, 1.25, m), sz)
    keep = ~((dd < 3.2) & (pid >= 9) & (pid < 19)); sz = sz * far
    for a, b, s_, p_, d_ in zip(x[keep], y[keep], sz[keep], pid[keep], dd[keep]):      # 好幾個鏡頭重疊的地方不要疊成叢林：每格最多幾塊
        g_ = .42 * s_ if p_ < 23 else .30; kk = (int(a // .5), int(b // .5)); t_ = CNT.get(kk, 0.)
        if t_ > 2.6: continue
        CNT[kk] = t_ + g_ * g_ * 2.4; G2.append((a, b, gz(a, b) - .012, PR_.uniform(0, 6.28), s_, p_))
if G2: scatter('V_Ground2', G2, LC)
print('GROUND2', len(G2), round(time.time() - _pt0), flush=True)
for m_, dk, lt_ in (('VG_Blade', None, None),):
    pass

wm_ = bpy.data.materials['Water']; next(q for q in wm_.node_tree.nodes if q.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.34, .62, .60, 1)      # 水深一點，不要泛白
# 5. 遠山重做：細網格、一層層稜線、山頂灰色岩壁；樹只長在不陡的地方；越遠越藍、山谷有薄霧（設計圖 P1、K4）
ho_ = bpy.data.objects.get('V_Hills'); NA, NR = 1500, 340
if ho_ and not ho_.get('v3'):
    ho_['v3'] = 1; j = np.arange(NR + 1) / NR; rr = 228 + 1520 * j ** 1.45; an = np.arange(NA) * 2 * math.pi / NA; RR_, AA = np.meshgrid(rr, an, indexing='ij'); hx, hy = (RR_ * np.cos(AA)).ravel(), (RR_ * np.sin(AA) - 40).ravel(); hr_ = RR_.ravel(); n_ = len(hx)
    def ridge(f_, s_, oc=6, gain=.46):
        wx, wy = hx + 70 * vn(hx, hy, f_ * 1.3, s_ + 1, 4), hy + 70 * vn(hx, hy, f_ * 1.3, s_ + 2, 4); v = np.zeros(n_); a, t, w = 1., 0., 1.
        for k in range(oc): r_ = (1 - np.abs(vn(wx, wy, f_ * 2.1 ** k, s_ + 3 + k, 1) * 1.15)).clip(0, 1) ** 1.45; v += a * r_ * w; w = np.clip(r_ * 1.4, .2, 1); t += a; a *= gain
        return np.clip(v / t * 1.35 - .18, 0, 1.1)
    l1, l2, l3 = sst(240, 430, hr_) * (6 + 46 * ridge(.0050, 2)), sst(470, 800, hr_) * (14 + 175 * ridge(.0029, 12)), sst(850, 1330, hr_) * (30 + 300 * ridge(.0019, 25)); H = l1 + l2 + l3 - .3 + 2 * sst(228, 260, hr_)
    rk = sst(.04, .16, vn(hx, hy, .0075, 61, 3) + .28 * sst(60, 260, H) - .04) * sst(45, 110, H)      # 岩壁：把坡切成一階階陡崖
    st = 26 + 8 * vn(hx, hy, .004, 62, 2); ph = (H + 9 * vn(hx, hy, .02, 63, 3)) / st; fr = ph - np.floor(ph); Hc = (np.floor(ph) + sst(.50, .72, fr)) * st; H = H * (1 - rk * .8) + Hc * rk * .8 + rk * (5 * vn(hx, hy, .045, 64, 4) + 2.2 * vn(hx, hy, .13, 65, 3)) + 1.5 * vn(hx, hy, .03, 66, 3) * sst(250, 320, hr_)
    i0 = np.arange(NR)[:, None] * NA + np.arange(NA)[None]; i1 = np.arange(NR)[:, None] * NA + (np.arange(NA)[None] + 1) % NA; F = np.stack([i0, i1, i1 + NA, i0 + NA], 2).reshape(-1, 4).astype(np.int32); F = F[:, ::-1]
    me = bpy.data.meshes.new('V_Hills3'); me.vertices.add(n_); me.vertices.foreach_set('co', np.stack([hx, hy, H], 1).astype(np.float32).ravel()); me.loops.add(len(F) * 4); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', (np.arange(len(F)) * 4).astype(np.int32)); me.update(); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    nr = np.zeros(n_ * 3, np.float32); me.vertices.foreach_get('normal', nr); nz_ = np.abs(nr.reshape(-1, 3)[:, 2]); print('HILL NZ', round(float(nr[2]), 2), np.percentile(nz_, [5, 25, 50]).round(2))
    rock = rk * sst(.86, .70, nz_) if False else np.clip(rk * (1 - sst(.66, .84, nz_)) * 1.4, 0, 1); td = np.clip(1 - rock * 1.5, 0, 1) * np.clip(1 + 1.2 * vn(hx, hy, .012, 67, 3), .35, 1.4)
    for k_, v_ in (('rock', rock), ('td', td * .0062)): me.attributes.new(k_, 'FLOAT', 'POINT').data.foreach_set('value', v_.astype(np.float32))
    HM = bpy.data.materials.new('V_Hill3'); N, L, B = K.nodes(HM); oc = N.new('ShaderNodeNewGeometry').outputs['Position']; at_ = N.new('ShaderNodeAttribute'); at_.attribute_name = 'rock'; mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, .22); L.new(oc, mp.inputs['Vector'])
    s1, s2 = K.nz(N, L, .11, 9, .68, None, mp.outputs[0]), K.nz(N, L, .035, 5, .6, None, oc); rc = K.ramp(N, L, s1, [(.33, (.075, .070, .062)), (.5, (.20, .185, .16)), (.68, (.36, .335, .29))]); rc = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.ramp(N, L, s2, [(.48, (0,) * 3), (.62, (1,) * 3)]), .55), rc, (.085, .10, .035))
    gc_ = K.ramp(N, L, K.nz(N, L, .3, 6, .65, None, oc), [(.35, (.022, .035, .012)), (.65, (.060, .080, .026))]); L.new(K.mix(N, L, at_.outputs['Fac'], gc_, rc), B.inputs['Base Color']); B.inputs['Roughness'].default_value = 1; B.inputs['Specular IOR Level'].default_value = 0; L.new(K.bump(N, L, s1, 1, 3.0), B.inputs['Normal'])
    me.materials.append(HM); ho_.data = me
    for md in ho_.modifiers:
        if md.type != 'NODES': continue
        g_ = md.node_group; dn = next((q for q in g_.nodes if q.bl_idname == 'GeometryNodeDistributePointsOnFaces'), None)
        if dn:
            na = g_.nodes.new('GeometryNodeInputNamedAttribute'); na.data_type = 'FLOAT'; na.inputs['Name'].default_value = 'td'; g_.links.new(na.outputs['Attribute'], dn.inputs['Density'])
    print('HILLS3', n_, round(time.time() - _pt0), flush=True)

# 空氣層：不用體積霧（會讓整片天空變白），直接照距離把遠處混成藍灰，山谷低處多一層薄霧
hz = bpy.data.objects.get('Haze')
if hz: hz.hide_render = True
if 'AirFog' not in bpy.data.node_groups:
    g = bpy.data.node_groups.new('AirFog', 'ShaderNodeTree'); g.interface.new_socket('S', in_out='INPUT', socket_type='NodeSocketShader'); g.interface.new_socket('S', in_out='OUTPUT', socket_type='NodeSocketShader'); N, L = g.nodes, g.links; gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput')
    cam = N.new('ShaderNodeCameraData'); d = cam.outputs['View Distance']; far = K.mth(N, L, 'SUBTRACT', 1, K.mth(N, L, 'EXPONENT', K.mth(N, L, 'DIVIDE', d, -1350)))
    pz = N.new('ShaderNodeSeparateXYZ'); ge = N.new('ShaderNodeNewGeometry'); L.new(ge.outputs['Position'], pz.inputs[0]); nzv = K.nz(N, L, .006, 5, .6, None, ge.outputs['Position'])
    zz = K.mth(N, L, 'SUBTRACT', pz.outputs['Z'], K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', nzv, .42), 220)); low = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, zz, 5, 70)); lowf = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'MULTIPLY', low, K.mask(N, L, d, 260, 800)), .62)
    f = K.mth(N, L, 'SUBTRACT', 1, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, far), K.mth(N, L, 'SUBTRACT', 1, lowf))); lp = N.new('ShaderNodeLightPath'); f = K.mth(N, L, 'MULTIPLY', f, lp.outputs['Is Camera Ray'])
    em = N.new('ShaderNodeEmission'); L.new(K.mix(N, L, lowf, (.33, .49, .70), (.74, .82, .90)), em.inputs['Color']); em.inputs['Strength'].default_value = .62; ms = N.new('ShaderNodeMixShader'); L.new(f, ms.inputs[0]); L.new(gi.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], go.inputs[0])
AF = bpy.data.node_groups['AirFog']
for m in bpy.data.materials:
    if not m.use_nodes or m.get('air') or not (m.name.startswith(('V_Hill', 'Ground', 'Bamboo', 'VG_', 'V_RoadEarth', 'M_TR03'))): continue
    ot = next((q for q in m.node_tree.nodes if q.type == 'OUTPUT_MATERIAL' and q.is_active_output), None)
    if not ot or not ot.inputs['Surface'].is_linked: continue
    m['air'] = 1; s_ = ot.inputs['Surface'].links[0].from_socket; q = m.node_tree.nodes.new('ShaderNodeGroup'); q.node_tree = AF; m.node_tree.links.new(s_, q.inputs[0]); m.node_tree.links.new(q.outputs[0], ot.inputs['Surface'])
# 天空只改鏡頭看到的顏色（打光不變）
w = sc.world; next(q for q in w.node_tree.nodes if q.type == 'BACKGROUND' and q.inputs['Strength'].default_value > 1.2).inputs['Strength'].default_value = 2.1; N, L = w.node_tree.nodes, w.node_tree.links
if not w.get('sky2'):
    w['sky2'] = 1; ow = next(q for q in N if q.type == 'OUTPUT_WORLD'); bg0 = ow.inputs['Surface'].links[0].from_socket; tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sp.inputs[0])
    bg = N.new('ShaderNodeBackground'); L.new(K.ramp(N, L, sp.outputs['Z'], [(0, (.60, .72, .84)), (.10, (.40, .58, .80)), (.45, (.12, .28, .58))]), bg.inputs['Color']); bg.inputs['Strength'].default_value = .85; lp = N.new('ShaderNodeLightPath'); ms = N.new('ShaderNodeMixShader'); L.new(lp.outputs['Is Camera Ray'], ms.inputs[0]); L.new(bg0, ms.inputs[1]); L.new(bg.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], ow.inputs['Surface'])
sc.view_settings.exposure = .68
exec(open(_A1 + 'village_camphor.py', encoding='utf-8').read())
if not bpy.data.collections.get('QR_Tiles'):      # 12/05 屋頂重做：一片片的舊瓦、屋面微凹、兩端翹
    exec(open(_A1 + 'house_roof.py', encoding='utf-8').read()); bpy.context.view_layer.update()
    for q_, h_ in enumerate(sorted([o for o in bpy.data.objects if o.name.startswith('HOUSE_')], key=lambda o: o.name)):
        hk_ = [o for o in h_.children_recursive if o.type == 'MESH']
        if any('_Roof' in o.name and '_deck' in o.name for o in hk_): reroof(hk_, h_.matrix_world.copy(), int(''.join(c for c in next(o.name for o in hk_ if '_deck' in o.name)[:3] if c.isdigit()) or 77))
    print('ROOFS', round(time.time() - _pt0), flush=True)
if not bpy.data.materials.get('QP_Rubble'):      # 12/06 核心 10 棟的石牆腳：亂石、依地形露出約 0.7 m
    exec(open(_A1 + 'house_plinth.py', encoding='utf-8').read()); bpy.context.view_layer.update()
    for h_ in [o for o in bpy.data.objects if o.name.startswith('HOUSE_')]:
        hk_ = [o for o in h_.children_recursive if o.type == 'MESH']; ft_ = [o for o in hk_ if '_Foot' in o.name]
        if ft_ and ft_[0].name[:3] in ('H01', 'H03', 'H06', 'H07', 'H10', 'H14', 'H15', 'H18', 'H22', 'H23'): plinth(hk_, h_.matrix_world.copy(), int(ft_[0].name[1:3]), gz)
    print('PLINTHS', round(time.time() - _pt0), flush=True)
exec(open(_A1 + 'village_market.py', encoding='utf-8').read())
print('POLISH DONE', round(time.time() - _pt0), flush=True)
if _PTEST:
    cl_ = sorted([o for o in bpy.data.objects if o.type == 'CAMERA'], key=lambda o: o.name); sc.cycles.samples = 48; sc.cycles.device = 'GPU'; pf = bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type = 'OPTIX'; pf.get_devices()
    for d_ in pf.devices: d_.use = True
    _V['S1'] = ('S1', '', (-2.2, -27.4, 1.7), (-6.6, -23.6, 1.2), 26); _V['S2'] = ('S2', '', (1.8, -27.2, 1.7), (5.8, -23.6, 1.2), 26); _V['C3'] = ('C3', '', (-1.5, -21, 3.8), (0, 0, 5.2), 17); _V['CE'] = ('CE', '', (19, -4, 3.2), (0, 0, 2.6), 20); _V['CN'] = ('CN', '', (3, 19, 3.2), (0, 0, 2.6), 20); _V['CW'] = ('CW', '', (-19, 3, 3.2), (0, 0, 2.6), 20)
    for q in ONLY:
        v = list(_V[q]); v[2:5] = _KO.get(q, v[2:5]); c = bpy.data.objects.new('PolCam', bpy.data.cameras.new('PolCam')); sc.collection.objects.link(c); c.location = v[2]; c.data.lens = v[4]; c.data.clip_end = 4000; c.rotation_euler = (Vector(v[3]) - Vector(v[2])).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c
        sc.render.resolution_x, sc.render.resolution_y = 1536, 1024; sc.render.filepath = _A1 + f'village/pol_{q}.png'; bpy.ops.render.render(write_still=True)
    print('POLTEST DONE')
