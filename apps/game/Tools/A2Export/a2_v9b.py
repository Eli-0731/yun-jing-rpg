# a2_v9.py 的後半：稻子、草、野花、蕨類、芒草、大石、樹、遠山、光、拍照
BS_ = R0 + 'bark-sample/'; A1S = R0 + 'a1-scene/'; ZD = A1S + 'zones/'
def load(path, pick_): 
    with bpy.data.libraries.load(path, link=False) as (s_, d_): d_.objects = [n for n in s_.objects if pick_(n)]
    return [o for o in d_.objects if o is not None]
def join(objs, name, coll, ground=True, scale=1.):       # 多個物件併成一個原型，底部中心放原點
    bpy.ops.object.select_all(action='DESELECT'); objs = [o for o in objs if o.type == 'MESH']
    for o in objs:
        if o.name not in sc.collection.objects: sc.collection.objects.link(o)
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw; o.hide_set(False); o.hide_viewport = False; o.select_set(True); o.data = o.data.copy()
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); co = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); lo, hi = np.percentile(co, 1, axis=0), np.percentile(co, 99, axis=0); off = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, co[:, 2].min() if ground else 0], np.float32)
    o.data.vertices.foreach_set('co', ((co - off) * scale).ravel()); o.data.update(); o.name = name; [c_.objects.unlink(o) for c_ in list(o.users_collection)]; coll.objects.link(o); return o
class Protos:       # 一組原型；名字排序＝Collection Info 的順序
    def __init__(s, name): s.c = bpy.data.collections.new(name); s.k = {}; s.n = 0; s.pts = []; s.name = name
    def add(s, key, objs, **kw): join(objs, '%s_%03d' % (s.name, s.n), s.c, **kw); s.k.setdefault(key, []).append(s.n); s.n += 1
    def put(s, key, x, y, sc_, z=None, sink=.03): s.pts.append((x, y, gh(x, y) - sink if z is None else z, RR.uniform(0, 6.283), sc_, RR.choice(s.k[key])))
    def done(s): o = VG['scatter'](s.name + '_S', s.pts, s.c); st('%s %d' % (s.name, len(s.pts))); return o
_vg = open(A1S + 'village_ground.py', encoding='utf-8').read(); VG = {'__name__': 'vg'}; exec(_vg[:_vg.index("if 'VIEWS' not in globals():")], VG)
def hsv(mat, h, s, v):       # 整個材質的顏色往某個方向推
    if not mat or not mat.use_nodes: return
    N, L = mat.node_tree.nodes, mat.node_tree.links
    for n in [n for n in N if n.type in ('BSDF_PRINCIPLED', 'BSDF_TRANSLUCENT', 'BSDF_DIFFUSE')]:
        i = n.inputs.get('Base Color') or n.inputs['Color']; q_ = N.new('ShaderNodeHueSaturation'); q_.inputs['Hue'].default_value, q_.inputs['Saturation'].default_value, q_.inputs['Value'].default_value = h, s, v
        if i.links: L.new(i.links[0].from_socket, q_.inputs['Color'])
        else: q_.inputs['Color'].default_value = i.default_value
        L.new(q_.outputs[0], i)
VIEWS = []
def view(n, loc, tgt, lens, res=(1536, 1024), ortho=None): VIEWS.append((n, loc, tgt, lens, res))
exec('\n'.join(l for l in open(A2P + 'a2_scene.py', encoding='utf-8').read().splitlines() if l.startswith("view('")))
view('XI', (-21, -356.5, 1.7), (-35, -364.6, 3.1), 28); view('XT', (-19.5, -293.5, 1.7), (-31, -283.6, 1.7), 28); view('XF', (55.5, -254, 1.7), (71, -247, 1.5), 28); view('XG', (62, -340, 1.7), (80, -345, 1.5), 28); view('XS', (-4, -428, 7), (16, -402, 0), 28); view('XP', (-51.5, -382.5, 1.7), (-66.5, -373.5, .1), 28); view('XL', (-52, -323, 1.7), (-61.4, -329.6, 3.3), 26); view('XB', (-95.5, -262, 1.8), (-74, -247, .4), 28); view('XE', (83.5, -266.5, 1.5), (87.5, -254, .5), 35); view('XS1', (52.5, -262.5, 1.6), (57, -256, 1.2), 35); view('XC', (103, -268, 2.4), (126, -240, 1.6), 28); view('XV', (70, -384, 2.6), (79, -365, .0), 28); view('XW', (-133.5, -291.5, 1.7), (-141.5, -285.5, -1.6), 28)      # 靠近看
VIEWS = [('T2', (-27.4, -284.9, 1.95), (-140, -297, 1), 26, v[4]) if v[0] == 'T2' else v for v in VIEWS]
SHOTS = ONLY or [v[0] for v in VIEWS if v[0] != 'D1']
def blocks_cam(x, y, r=1.4, far=9):
    p = Vector((x, y))
    for v in VIEWS:
        if v[0][0] in 'OX': continue
        cp, ct = Vector(v[1][:2]), Vector(v[2][:2]); d = (ct - cp).normalized(); t = (p - cp).dot(d)
        if -1 < t < far and (p - (cp + d * t)).length < 1.0 + r + t * .22: return True
    return False
nearpt = lambda x, y: np.min([np.hypot(x - a, y - b) for a, b in POINTS], axis=0); HOUSEP = [INN, *FARMS, TEA]
# ---------------- 稻子：一行一行，行距 0.34 m ----------------
_fl = open(A1S + 'field_lib.py', encoding='utf-8').read(); FL = {'__name__': 'fl'}; exec(_fl, FL); rc = bpy.data.collections.new('A2_Rice')
for k in range(6):
    o = FL['rice_hill'](300 + k); o.name = 'rice%02d' % k; [c_.objects.unlink(o) for c_ in list(o.users_collection)]; rc.objects.link(o)
hsv(bpy.data.materials.get('RiceBlade'), .545, 1.15, 1.35)
gm_ = bpy.data.materials.get('RiceGrain')
if gm_: next(n for n in gm_.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.26, .27, .05, 1)
rx, ry = np.meshgrid(np.arange(X0, 155, .34), np.arange(-430, -190, .27), indexing='ij'); rx = rx.ravel() + NR.uniform(-.035, .035, rx.size); ry = ry.ravel() + NR.uniform(-.035, .035, ry.size); i = ((rx - X0) / RES).round().astype(int); j = ((ry - Y0) / RES).round().astype(int); ok = WET[i, j] & (lk(sm(WET), rx, ry) > .85); FLOOD = vn(GX, GY, .028, 60., 2) > .24; ok &= ~FLOOD[i, j]      # 有幾塊田還沒插秧，只有水
rx, ry, i, j = rx[ok], ry[ok], i[ok], j[ok]; P = np.stack([rx, ry, PADZ[i, j] - .02, NR.uniform(0, 6.28, rx.size), NR.uniform(.98, 1.25, rx.size), NR.integers(0, 6, rx.size)], 1); VG['scatter']('A2_Rice_S', P, rc); st('rice %d' % len(P))
# ---------------- 原型：花、芒草、蕨、灌木、大石、卵石 ----------------
F = Protos('A2_Flora'); S = Protos('A2_Stone')
def group(path, scale=1.):
    O = load(path, lambda n: True); bpy.context.view_layer.update(); return {e.name: [c_ for c_ in O if c_.parent == e] for e in O if e.type == 'EMPTY'}
for n, ch in group(ZD + 'ZN10_Flowers_v002.blend').items(): F.add({'a': 'aster', 'b': 'ball', 'c': 'yellow', 'd': 'spike', 'e': 'pink'}[n[4]], ch)
for n, ch in group(ZD + 'ZN11_HerbBed_v002.blend').items(): F.add({'a': 'spike', 'b': 'white', 'c': 'yellow', 'd': 'pinklow', 'e': 'berry', 'f': 'herb'}[n[4]], ch)
for n, ch in group(ZD + 'ZN09_Miscanthus_v002.blend').items():
    if 'Winter' not in n: F.add('misc' if 'Young' not in n else 'misc_y', ch)
W_L = load(BS_ + 'd2_wood_lib.blend', lambda n: n.startswith('DR07_A_fern'))
W_G = [[o for o in W_L if o.name.startswith('DR07_A_fern%d' % k)] for k in range(5)]
for g_o in W_G: F.add('fern', g_o)
UGD = A1S + 'team-assets/undergrowth-c/'
for key, fs in (('low', ['UG05_01_v001', 'UG05_02_v001', 'UG06_01_v001', 'UG06_03_v001', 'UG04_v001', 'UG03_v001']),):
    for f_ in fs:
        b4 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=UGD + f_ + '.glb'); new = [o for o in bpy.data.objects if o not in b4]; ms = [o for o in new if o.type == 'MESH' and 'LOD0' in o.name]; bpy.context.view_layer.update(); [setattr(o, 'matrix_world', o.matrix_world.copy()) for o in ms]
        rm = [o.name for o in new if o not in ms]; F.add(key, ms); [bpy.data.objects.remove(bpy.data.objects[n_], do_unlink=True) for n_ in rm if n_ in bpy.data.objects]
for key, ns_ in (('shrub', ['BSg%d' % k for k in range(4)]), ('bushw', ['BSw%d' % k for k in range(3)]), ('bushp', ['BSp0', 'BSp1']), ('lowb', ['BSl%d' % k for k in range(3)])):
    for n_ in ns_: F.add(key, load(A2P + 'adds/A2_BUSH.blend', lambda q_, n_=n_: q_.startswith(n_ + '_')))
for o in load(A2P + 'boulder_lib.blend', lambda n: n.startswith('BD_')): S.add('big' if 'big' in o.name else 'mid', [o], ground=False)
PEBM = K.stone('A2_Pebble', ((.16, .135, .10), (.42, .36, .28)), .05, .0, .35, 130)
for k in range(9):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=.5); sd = Vector((k * 7.1, 3, k)); ax = (RR.uniform(.85, 1.25), RR.uniform(.65, .95), RR.uniform(.35, .6))
    for v in bm.verts: p = v.co * (1 + .28 * noise.fractal(v.co * 2.2 + sd, 1, 2, 3)); v.co = Vector((p.x * ax[0], p.y * ax[1], p.z * ax[2]))
    S.add('peb', [K.mesh_obj(bm, 'peb%d' % k, PEBM)], ground=False)
st('protos')
for mt in {s_.material for o in F.c.objects for s_ in o.material_slots if s_.material and ('fern' in s_.material.name.lower() or 'DR07' in s_.material.name)}: hsv(mt, .478, 1.10, 1.45)
for mt in [m_ for m_ in bpy.data.materials if m_.name.startswith('QP01_Leaf')]: hsv(mt, .485, 1.0, 1.7)
print('A2S mats', sorted({s_.material.name for o in F.c.objects for s_ in o.material_slots if s_.material})[:60], flush=True)
# ---------------- 撒法：先算每個點離路、溪、田多遠，再決定長什麼 ----------------
def sow(n, w, band=None, half=9.):       # w(點資訊)→機率；band＝只沿路或溪撒（密）
    if band is None: x, y = NR.uniform(-215, 150, n), NR.uniform(-465, -190, n)
    else: k = NR.integers(1, len(band) - 1, n); T_ = band[k + 1] - band[k - 1]; T_ = T_ / np.hypot(*T_.T)[:, None]; o_ = NR.uniform(-half, half, n); l_ = NR.uniform(-.8, .8, n); x = band[k, 0] - T_[:, 1] * o_ + T_[:, 0] * l_; y = band[k, 1] + T_[:, 0] * o_ + T_[:, 1] * l_
    d = dict(x=x, y=y, dr=lk(DR, x, y), dc=lk(DC, x, y), dh=lk(DH, x, y), dp=lk(DP, x, y), wet=lk(sm(WET), x, y), tw=lk(TW, x, y), bund=lk(sm(BUND), x, y), ris=lk(sm(RISER), x, y), pt=nearpt(x, y), fw=lk(FW, x, y), pn=lk(DPN, x, y), aw=lk(AW, x, y)); ok_ = (lk(BWM, x, y) < .3) & (d['dr'] > HW + .25) & (d['dp'] > 1.15) & (d['wet'] < .05) & (d['dh'] > 1.9) & (d['aw'] > .07) & (lk(DHM, x, y) > .5) & (lk(YARD, x, y) < .25) & (d['pt'] > 3.2); k = ok_ & (NR.uniform(0, 1, n) < w(d)); return x[k], y[k]
g_ = lambda v, c_, s_: np.exp(-((v - c_) / s_) ** 2); drift = lambda d, z, f_=.075: np.clip((vn(d['x'], d['y'], f_, z, 2) - .06) * 3.2, 0, 1)
ROCKS = []
def rocks(cx, cy, big, n):       # 一大帶幾小
    if big and not blocks_cam(cx, cy, 1.6, 7): s = RR.uniform(.42, .85); S.put('big', cx, cy, s * 1.25, sink=.10 * s); ROCKS.append((cx, cy, s * 1.3))
    for _ in range(n): a = RR.uniform(0, 6.28); r = RR.uniform(.7, 2.2); x, y = cx + math.cos(a) * r, cy + math.sin(a) * r; s = RR.uniform(.25, .6); (lk(DR, x, y) > HW + .5 and lk(WET.astype(float), x, y) < .1) and (S.put('mid', x, y, s * 1.3, sink=.06 * s), ROCKS.append((x, y, s * .6)))
s = 4.; sd = 1
while s < S_[-1] - 4:
    k = int(s / .11); w = sd * RR.uniform(4.3, 6.4); p = C0[k] + NN[k] * w; lk(WET.astype(float), *p) < .05 and lk(TW, *p) < .3 and rocks(p[0], p[1], RR.random() < .75, RR.randint(1, 4)); s += RR.uniform(5, 13); sd = -sd if RR.random() < .75 else sd
for k in range(0, len(SCREEK), 3):       # 溪岸水線：兩邊都有
    for sd in (-1, 1):
        if RR.random() < .85:
            T_ = SCREEK[min(k + 1, len(SCREEK) - 1)] - SCREEK[max(k - 1, 0)]; T_ = T_ / np.hypot(*T_); n_ = np.array([-T_[1], T_[0]]); p = SCREEK[k] + n_ * sd * RR.uniform(4.9, 7.2)
            if not blocks_cam(p[0], p[1], 1.2, 6): s = RR.uniform(.3, .95); S.put(RR.choice(('big', 'mid', 'mid')), p[0], p[1], s * 1.2, sink=.10 * s); ROCKS.append((p[0], p[1], s))
for x, y in zip(*sow(260, lambda d: (d['tw'] < .1) * .32)): rocks(x, y, RR.random() < .5, RR.randint(0, 3))
FL_N = 0
for x, y, r in ROCKS:       # 石頭腳邊長蕨、花、草
    for _ in range(int(2 + r * 5)):
        a = RR.uniform(0, 6.28); q_ = r * RR.uniform(.9, 1.7) + .2; u, v = x + math.cos(a) * q_, y + math.sin(a) * q_
        if lk(DR, u, v) > HW + .1 and lk(DHM, u, v) > .5 and lk(WET.astype(float), u, v) < .1 and lk(AW, u, v) > .06: F.put(RR.choice(('fern', 'fern', 'low', 'white', 'herb', 'spike', 'yellow')), u, v, RR.uniform(.55, .95))
def lay(n, w, keys, s0, s1, cam=0., band=None, half=9.):
    for x, y in zip(*sow(n, w, band, half)):
        if cam and blocks_cam(x, y, .5, cam): continue
        F.put(keys[RR.randrange(len(keys))], x, y, RR.uniform(s0, s1))
clump = lambda d, z, c0=.44: np.clip((vn(d['x'], d['y'], .055, z, 2) + .55 * vn(d['x'], d['y'], .28, z + 7, 2) - c0) * 4., 0, 1)       # 一叢一叢：大塊空地，偶爾一大叢
RB_, CB_ = SROAD, SCREEK
lay(42000, lambda d: .62 * g_(d['dr'], 3.30, .50) + .24 * g_(d['dr'], 4.5, 1.1), ['herb', 'low', 'low', 'white', 'herb', 'fern', 'herb'], .45, .9, band=RB_)      # 路緣一條密的
lay(26000, lambda d: .85 * g_(d['aw'], .28, .20) + .55 * g_(d['aw'], .9, .6), ['herb', 'low', 'fern', 'low', 'white'], .5, 1.0, band=CB_, half=16)
lay(9000, lambda d: .5 * g_(d['dp'], 1.55, .4), ['herb', 'low', 'white', 'fern'], .4, .8, band=SCRP, half=3)
for z, keys, s0, s1 in ((11., ['white'], .6, 1.), (23., ['pinklow', 'pink'], .65, 1.1), (37., ['spike', 'aster'], .65, 1.1), (51., ['yellow'], .55, .95), (67., ['white', 'ball', 'white', 'white'], .5, .75)):       # 野花一片一片
    lay(15000, lambda d, z=z: drift(d, z, .13) * (.55 * g_(d['dr'], 4.0, 1.3) + .22 * g_(d['dr'], 6.8, 1.8)), keys, s0, s1, band=RB_)
    lay(9000, lambda d, z=z: drift(d, z, .11) * .6 * g_(d['aw'], 1.1, .9), keys, s0, s1, band=CB_, half=16)
    lay(90000, lambda d, z=z: drift(d, z) * (.24 + .30 * (d['bund'] > .3) + .30 * (d['ris'] > .4) + .22 * g_(d['dp'], 1.9, 1.)) * (1 - .4 * (d['tw'] > .5)), keys, s0, s1)
lay(2600, lambda d: .13 * g_(d['aw'], .7, .5), ['misc', 'misc', 'misc_y'], .75, 1.25, 7, band=CB_, half=16); lay(3600, lambda d: .16 * g_(d['dr'], 5.6, 1.8) * drift(d, 81., .10), ['misc', 'misc', 'misc_y'], .7, 1.15, 7, band=RB_); lay(60000, lambda d: .020 * drift(d, 82., .04), ['misc', 'misc_y'], .75, 1.2, 7)
lay(5000, lambda d: .30 * g_(d['dr'], 4.6, 1.6) * drift(d, 90., .12), ['fern'], .65, 1.1, 2.5, band=RB_); lay(6000, lambda d: .40 * g_(d['aw'], .8, .6), ['fern'], .7, 1.2, 2.5, band=CB_, half=16); lay(60000, lambda d: .07 * drift(d, 90., .05) * (d['tw'] < .3) + .06 * (d['ris'] > .4), ['fern'], .7, 1.2, 2.5)
lay(4200, lambda d: .16 * g_(d['dr'], 6.6, 1.6) * drift(d, 97., .10), ['shrub', 'bushw', 'bushp', 'pink', 'lowb', 'fern'], .55, .95, 13, band=RB_); lay(9000, lambda d: .40 * g_(d['aw'], 1.9, .9), ['shrub', 'bushw', 'bushp', 'shrub', 'lowb', 'fern'], .7, 1.25, 12, band=CB_, half=19); lay(16000, lambda d: .85 * (d['aw'] > .8) * (d['aw'] < 3.6) * (.35 + drift(d, 63., .12)), ['shrub', 'shrub', 'bushw', 'fern', 'lowb', 'bushp', 'pink'], .75, 1.5, 12, band=CB_, half=21); lay(9000, lambda d: .30 * (d['aw'] > .35) * (d['aw'] < 2.6), ['lowb', 'fern', 'lowb', 'herb', 'white'], .7, 1.2, 6, band=CB_, half=19); lay(90000, lambda d: 1.1 * clump(d, 97.) * (d['tw'] < .2) * (d['x'] < 40), ['shrub', 'bushw', 'lowb', 'fern', 'bushp', 'pink'], .65, 1.2, 14); lay(60000, lambda d: .60 * clump(d, 97., .34) * (d['tw'] < .2), ['lowb', 'fern', 'fern', 'pinklow', 'white'], .6, 1.1, 6)
lay(160000, lambda d: .95 * g_(d['pn'], 1.05, .55), ['herb', 'low', 'fern', 'misc_y', 'low', 'white'], .5, .95); lay(120000, lambda d: .16 * g_(d['pn'], 1.7, .8), ['misc', 'bushw', 'lowb', 'fern', 'spike', 'shrub'], .55, .9)       # 塘邊
lay(110000, lambda d: .16 * (d['ris'] > .3) + .16 * (d['bund'] > .3) + .04, ['low', 'herb'], .5, .9)
# 每個走得到的觀景點，近處兩側各有一組石頭＋蕨＋花
for v in VIEWS:
    if v[0][0] in 'OXD': continue
    cp, ct = np.array(v[1][:2], float), np.array(v[2][:2], float); f_ = (ct - cp) / np.hypot(*(ct - cp)); s_ = np.array([-f_[1], f_[0]]); hw_ = 18 / v[3]
    for sd in (-1, 1):
        for d_ in (RR.uniform(4.2, 5.4), RR.uniform(8, 11)):
            p = cp + f_ * d_ + s_ * sd * d_ * hw_ * RR.uniform(.72, .92)
            if lk(DR, *p) < HW + 1.1 or lk(DHM, *p) < 1.5 or lk(WET.astype(float), *p) > .02 or lk(AW, *p) < .2 or lk(DH, *p) < 3 or lk(DP, *p) < 1.6 or lk(BWM, *p) > .1: continue
            z_ = RR.uniform(.55, .85); S.put('big', p[0], p[1], z_, sink=.16 * z_)
            for keys, n_, r0, r1, a, b in ((('bushw', 'shrub', 'bushp'), 1, 1.7, 2.3, .55, .8), (('lowb',), 2, 1.1, 2.2, .7, 1.), (('fern',), 5, .8, 1.7, .75, 1.1), (('white', 'white', 'herb'), 7, .7, 2.2, .7, 1.), (('spike', 'aster', 'pink'), 5, .9, 2.4, .7, 1.), (('low', 'herb', 'yellow'), 9, .7, 2.6, .6, .95)):
                c_ = RR.uniform(0, 6.28)
                for _ in range(n_): a_ = c_ + RR.gauss(0, .9); r_ = z_ * RR.uniform(r0, r1); u, w_ = p[0] + math.cos(a_) * r_, p[1] + math.sin(a_) * r_; lk(DR, u, w_) > HW + .15 and F.put(RR.choice(keys), u, w_, RR.uniform(a, b))
for sd in (-1, 1):       # 渠邊一排小石
    T_ = np.gradient(SCHAN, axis=0); T_ /= np.hypot(*T_.T)[:, None]
    for k in range(0, len(SCHAN)):
        for _ in range(2):
            if RR.random() < .72: p = SCHAN[k] + np.array([-T_[k, 1], T_[k, 0]]) * sd * RR.uniform(1.75, 2.2) + T_[k] * RR.uniform(-.7, .7); S.put('mid', p[0], p[1], RR.uniform(.24, .46), sink=.05)
# 溪邊卵石、路上碎石
x, y = NR.uniform(-175, -55, 260000), NR.uniform(-470, -180, 260000); kk = np.array([0]); from mathutils import kdtree; kd = kdtree.KDTree(len(WP)); [kd.insert((*p, 0), n) for n, p in enumerate(WP)]; kd.balance(); m_ = lk(DC, x, y) < 10; x, y = x[m_], y[m_]
for a, b, zg in zip(x, y, lk(GZ, x, y)):
    e = float(WZ[kd.find((a, b, 0))[1]]) - zg
    if -.05 < e < .5 and RR.random() < .6 or -.16 < e <= -.05 and RR.random() < .3: S.pts.append((a, b, zg - .02, RR.uniform(0, 6.28), RR.choice((.07, .1, .1, .16, .24)) * RR.uniform(.8, 1.4), RR.choice(S.k['peb'])))
for _ in range(5200):
    k = RR.randrange(40, len(C0) - 40); w = RR.choice((RR.gauss(0, .3), RR.gauss(1.9, .5), RR.gauss(-1.9, .5), RR.uniform(-2.7, 2.7))); 
    if abs(w) > 2.9: continue
    p = C0[k] + NN[k] * w; s_ = RR.choice((.03, .04, .05, .07, .11)) * RR.uniform(.8, 1.3); S.pts.append((p[0], p[1], float(RZ[k, int(np.clip(round((w - W_[0]) / (W_[1] - W_[0])), 0, 71))]) - s_ * .06, RR.uniform(0, 6.28), s_, RR.choice(S.k['peb'])))
bi_ = {i for k in ('shrub', 'bushw', 'bushp', 'lowb', 'misc', 'pink') for i in F.k[k]}; F.pts = [p for p in F.pts if not (p[5] in bi_ and (np.hypot(p[0] - WO[0] - wd_[0] * 2, p[1] - WO[1] - wd_[1] * 2) < 5.2 or any(np.hypot(p[0] - v[1][0], p[1] - v[1][1]) < 2.4 for v in VIEWS if v[0][0] != 'O')))]       # 洗衣石階和鏡頭正前方留空
F.done(); S.done()
# ---------------- 草 ----------------
gc, gids = VG['build_protos'](); GP = []
for mt in {s_.material for o in gc.objects for s_ in o.material_slots if s_.material}: hsv(mt, .482, 1.03, 1.10)
for o in F.c.objects:
    for s_ in o.material_slots:
        if s_.material and s_.material.name.startswith(('SH0', 'UG')) and not s_.material.get('w'): s_.material['w'] = 1; hsv(s_.material, .478, .95, 1.15)
def grass(x, y, s_, cut):
    ok_ = (lk(DR, x, y) > HW + .05) & (lk(DP, x, y) > .95) & (lk(sm(WET), x, y) < .42) & (lk(DH, x, y) > 1.75) & (lk(AW, x, y) > .10) & (lk(DHM, x, y) > .12) & (lk(BWM, x, y) < NR.uniform(.2, 1.6, len(x))) & (lk(YARD, x, y) < NR.uniform(.05, .75, len(x))); x, y, s_ = x[ok_], y[ok_], s_[ok_]; z = lk(GZ, x, y) - .01; b = vn(x, y, .6, 3.3, 1) if len(x) else x
    for a, c_, e, h, n_ in zip(x.tolist(), y.tolist(), z.tolist(), s_.tolist(), b.tolist()):
        if n_ < -.30 and RR.random() < cut: continue
        i_, t_ = VG['pick'](a, c_, gids); GP.append((a, c_, e, RR.uniform(0, 6.283), t_ * h, i_))
n = 330000; grass(NR.uniform(X0 + 5, 175, n), NR.uniform(-475, -125, n), np.full(n, 1.35), 0); n = 60000; x = NR.choice(XB[(RISER | BUND).ravel()], n) + NR.uniform(-.25, .25, n)
rb = np.flatnonzero((RISER | BUND).ravel()); k = NR.choice(rb, 190000); grass(XB[k] + NR.uniform(-.25, .25, len(k)), YB[k] + NR.uniform(-.25, .25, len(k)), np.full(len(k), 1.0), 0)
for v in VIEWS:
    if v[0] not in SHOTS or v[0].startswith('OV'): continue
    cp, ct = np.array(v[1][:2]), np.array(v[2][:2]); fw_ = (ct - cp) / np.hypot(*(ct - cp)); sd_ = np.array([-fw_[1], fw_[0]]); n = 230000; dd = .8 + 64 * NR.uniform(0, 1, n) ** 1.25; w = NR.uniform(-.85, .85, n) * (dd + 1); grass(cp[0] + fw_[0] * dd + sd_[0] * w, cp[1] + fw_[1] * dd + sd_[1] * w, .84 * (1 + np.maximum(0, dd - 14) * .022), .7)
if 'dump' in argv:       # 搬 Unity 用：整片均勻的草＋地形資料
    GP = []; n = 1150000; grass(NR.uniform(X0 + 3, X1 - 3, n), NR.uniform(Y0 + 3, Y1 - 3, n), NR.uniform(.85, 1.15, n), 0); k = NR.choice(rb, 150000); grass(XB[k] + NR.uniform(-.25, .25, len(k)), YB[k] + NR.uniform(-.25, .25, len(k)), np.full(len(k), 1.0), 0)
    CAMS = [[v[0], v[1][0], v[1][1], (rz(v[1][0], v[1][1]) if lk(DR, v[1][0], v[1][1]) < HW else gh(v[1][0], v[1][1])) + v[1][2], v[2][0], v[2][1], float(lk(BANK, v[2][0], v[2][1])) + v[2][2], v[3]] for v in VIEWS]; import json as js_; js_.dump([[c[0], *map(float, c[1:])] for c in CAMS], open(A2P + 'unity/out/cams.json', 'w'))
    np.savez_compressed(A2P + 'unity/fields.npz', GP=np.array(GP, np.float32), gids=np.array([[k_, *map(int, v_)] for k_, v_ in gids.items() if isinstance(v_, (list, tuple))], dtype=object), GZ=GZ, WET=WET, PADZ=PADZ, FLOOD=FLOOD, DR=DR, DC=DC, DH=DH, DP=DP, AW=AW, DHM=DHM, YARD=YARD, TW=TW, DPN=DPN, PONDZ=PONDZ, X0=X0, Y0=Y0, RES=RES, mroad=mroad, WL_BED=WL_BED, BWM=BWM, SROAD=SROAD, C0=C0, VIEWS=np.array([[v[0], *map(str, v[1]), *map(str, v[2]), str(v[3])] for v in VIEWS])); print('A2S DUMP', len(GP), flush=True); sys.exit(0)
VG['scatter']('A2_Grass', GP, gc); st('grass %d' % len(GP))
exec(open(A2P + 'a2_v9c.py', encoding='utf-8').read())
