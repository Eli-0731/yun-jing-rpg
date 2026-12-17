# 12/17 村子右側（東側）：地形、環狀小路、茶田起點、柚子園、竹屋小院、野花坡。由 village_zones.py 的 east 旗標執行
#   規劃圖 annex/村東規劃_提案_1217.png
import numpy as np, random as _r, json, re, glob, sys, time
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit'); import ct_mats as K
from mathutils import noise
E_ = _r.Random(1218); _t0 = time.time()
ss = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
LOOP = [(37, -71.5), (48, -72), (60, -73), (69.5, -73.5), (75.5, -68), (73, -57), (70, -46), (71.5, -36), (70.5, -26), (67.5, -16), (66.4, -7), (64.5, -1)]
UP = [(67.9, -17.6), (73, -14.6), (79, -11.2), (85.3, -8.6)]
def smooth(P, n=8):
    p = [P[0]] + P + [P[-1]]; o = []
    for i in range(1, len(p) - 2):
        for k in range(n): t = k / n; o.append(tuple(.5 * (2 * p[i][j] + (p[i + 1][j] - p[i - 1][j]) * t + (2 * p[i - 1][j] - 5 * p[i][j] + 4 * p[i + 1][j] - p[i + 2][j]) * t * t + (3 * p[i][j] - p[i - 1][j] - 3 * p[i + 1][j] + p[i + 2][j]) * t ** 3) for j in (0, 1)))
    return o + [P[-1]]
LOOP, UP = smooth(LOOP), smooth(UP)
def pdn(x, y, P):
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float)); d = np.full(x.shape, 1e9)
    for (ax, ay), (bx, by) in zip(P, P[1:]): dx, dy = bx - ax, by - ay; t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1); d = np.minimum(d, np.hypot(x - ax - t * dx, y - ay - t * dy))
    return d
# ---------- 茶田：用隊友的等高線組裝（前 NR 層），轉到面向村子 ----------
TP = 'D:/chengtian/3-PR審查用/core-a1-upload/art/exports/tea-terraces-b/'; LAY = json.load(open(TP + 'showcase/showcase-layout.json', encoding='utf-8')); NR = 6
TO, TH_ = Vector((92, -13, 1.40)), math.radians(-70); ct, st = math.cos(TH_), math.sin(TH_); HF = np.array(LAY['hill_front_line_flat_xy']).reshape(-1, 2)
def loc(x, y): dx, dy = np.asarray(x, float) - TO.x, np.asarray(y, float) - TO.y; return dx * ct + dy * st, -dx * st + dy * ct
def front(u): return np.interp(u, HF[:, 0], HF[:, 1])
UMIN, UMAX = -25., 39.
def hill(x, y):      # 回傳（坡高、權重）
    u, v = loc(x, y); f = v - front(u); n_ = np.array([noise.fractal(Vector((a * .05, b * .05, 3.3)), 1, 2, 3) for a, b in zip(np.ravel(x), np.ravel(y))]).reshape(np.shape(u))
    edge = np.maximum(ss(14.5, 17, -u), ss(30.5, 33, u)); h = np.maximum(0, f / 4 - .10 + .15 * edge); h = np.where(f > NR * 4 - 1.2, np.maximum(h, h + (NR - .02 - h) * ss(NR * 4 - 1.2, NR * 4 + .4, f)), h); h = np.where(f > NR * 4 + .4, NR + (f - NR * 4 - .4) * .10, h)
    h = h * (1 + .12 * n_ * ss(NR * 4 + 2, NR * 4 + 12, f)); out = np.maximum(np.maximum(UMIN - 1 - u, u - UMAX - 1), 0); return h * (1 - ss(0, 17, out)) * (1 - ss(NR * 4 + 18, NR * 4 + 52, f)), f, u, out
def in_tea(x, y, m=0.):      # 每一層長度不同，照實際有梯田的範圍算
    u, v = loc(x, y); f = v - front(u); r = np.clip(np.floor(f / 4), 0, NR - 1).astype(int); lo = np.array([-17, -25, -17, -25, -25, -17])[r]; hi = np.array([39, 31, 39, 39, 31, 39])[r]
    return (f > -.5 - m) & (f < NR * 4 + .6 + m) & (u > lo + .6 - m) & (u < hi - .6 + m)
INR = lambda x, y: (x > 58) & (x < 178) & (y > -98) & (y < 66)
g = bpy.data.objects['Ground']; bm = bmesh.new(); bm.from_mesh(g.data)
fs = [f for f in bm.faces if (lambda c: 78 < c.x < 152 and -62 < c.y < 42)(f.calc_center_median())]; print('EAST faces', len(fs), round(sum(f.calc_area() for f in fs) / max(1, len(fs)), 2), flush=True)
if len(fs) < 60000: bmesh.ops.subdivide_edges(bm, edges=list({e for f in fs for e in f.edges}), cuts=2, use_grid_fill=True); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
bm.to_mesh(g.data); bm.free(); g.data.update(); _GBVH.clear(); ground_z(0, 0)
MOV = []
for o in bpy.data.objects:
    if o.parent is not None or o.type not in ('MESH', 'EMPTY', 'LIGHT'): continue
    if o.type == 'MESH':
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if max(b.x for b in bb) - min(b.x for b in bb) > 30: continue
        c = sum(bb, Vector()) / 8
    else: c = o.matrix_world.translation
    if 58 < c.x < 178 and -98 < c.y < 66: MOV.append((o, c.x, c.y, ground_z(c.x, c.y)))
n = len(g.data.vertices); co = np.empty(n * 3, np.float32); g.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); m = INR(co[:, 0], co[:, 1]); x, y, z = (co[m, i].astype(float) for i in range(3)); h, f, u, out = hill(x, y)
w = np.clip(h / .5, 0, 1); co[m, 2] = z * (1 - w) + np.maximum(z, TO.z + h) * w; g.data.vertices.foreach_set('co', co.ravel()); g.data.update(); _GBVH.clear(); print('EAST ground max', round(float(co[m, 2].max()), 2), round(time.time() - _t0), flush=True)
# ---------- 清場、把其他東西跟著地面抬高 ----------
ORCH = [(78.5, -49.5), (84, -48.5), (89.5, -49.5), (78, -55), (83.5, -54), (89, -55), (79, -60.5), (84.5, -60), (90, -60.5), (82, -65.8), (88, -65.6), (66, -52.5), (66.8, -59)]
FUR = [(55, -75.4), (64.5, -70.4), (73, -78.5), (66.4, -29.0), (63.4, -11.5), (77.5, -37.5), (45, -74.5), (68.2, -42.2)]
def road_d(x, y): return min(float(pdn(x, y, LOOP)[0]), float(pdn(x, y, UP)[0]))
rm = mv = 0
for o, cx, cy, z0 in MOV:
    nm = o.name; plant = nm.startswith(('Bamboo', 'V_Bamboo', 'V_Grove', 'FOREST_', 'QP', 'GREEN', 'WAYSIDE'))
    if plant:
        big = nm.startswith('FOREST_'); r = 5.5 if big else 2.6
        if (not big and 70 < cx < 98 and -37 < cy < 6) or road_d(cx, cy) < r or bool(in_tea(cx, cy, 3.5 if big else 1.5)) or any(math.hypot(cx - a, cy - b) < (7 if big else 4.2) for a, b in ORCH + FUR) or (big and 60 < cx < 84 and -24 < cy < -3) or (big and 46 < cx < 72 and -45 < cy < -22):
            for q in list(o.children_recursive) + [o]: bpy.data.objects.remove(q, do_unlink=True)
            rm += 1; continue
    d = ground_z(cx, cy) - z0
    if abs(d) > .02: o.location.z += d; mv += 1
print('EAST removed', rm, 'moved', mv, flush=True)
for nm in ('V_Ground2', 'V_Ground2_E', 'V_GroundCover', 'V_GroundCover_E'):      # 草：路上、茶田裡拿掉，其他貼回地面
    o = bpy.data.objects.get(nm)
    if not o: continue
    k = len(o.data.vertices); P = np.empty(k * 3, np.float32); o.data.vertices.foreach_get('co', P); P = P.reshape(-1, 3); s_ = np.nonzero((P[:, 0] > 34) & (P[:, 0] < 178) & (P[:, 1] > -98) & (P[:, 1] < 66))[0]; X, Y = P[s_, 0], P[s_, 1]
    kill = (np.minimum(pdn(X, Y, LOOP), pdn(X, Y, UP)) < 1.02 + .22 * np.sin(X * 1.7 + Y * 2.3)) | in_tea(X, Y)
    for i in s_[~kill]: P[i, 2] = ground_z(float(P[i, 0]), float(P[i, 1]))
    o.data.vertices.foreach_set('co', P.ravel()); bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in s_[kill]], context='VERTS'); bm.to_mesh(o.data); bm.free(); print('EAST grass', nm, len(s_), 'cut', int(kill.sum()), flush=True)
# ---------- 草地往東接過去，補掉原本方形的硬邊 ----------
for nm in ('V_Ground2_E', 'V_GroundCover_E'):
    src = bpy.data.objects.get(nm)
    if not src: continue
    k = len(src.data.vertices); P = np.empty(k * 3, np.float32); src.data.vertices.foreach_get('co', P); P = P.reshape(-1, 3); bx = (P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max()); inb = (P[:, 0] > 60) & (P[:, 0] < 90) & (P[:, 1] > -60) & (P[:, 1] < -28); den = inb.sum() / (30 * 32); print('EAST src', nm, [round(float(v), 1) for v in bx], 'den', round(float(den), 1), flush=True)
    rg = np.random.default_rng(7); N_ = int(den * (136 - 44) * (26 + 92)); X, Y = rg.uniform(44, 136, N_), rg.uniform(-92, 26, N_); nn_ = np.array([noise.fractal(Vector((a * .12, b * .12, 9)), 1, 2, 3) for a, b in zip(X, Y)])
    edge = np.minimum.reduce([(136 - X) / 16, (Y + 92) / 12, (26 - Y) / 14, np.ones(N_)]); near_ = np.zeros(N_, bool); near_ |= (X < bx[1] - .5) & (Y < bx[3] - .5) & (Y > bx[2] + .5) & (X > bx[0])
    keep = ~near_ & (rg.random(N_) < np.clip(edge + nn_ * .9, 0, 1)) & ~in_tea(X, Y) & (np.minimum(pdn(X, Y, LOOP), pdn(X, Y, UP)) > 1.1) & (np.hypot(X - 52, Y) > 13.9) & ~((X < 56) & (Y > 12)); X, Y = X[keep], Y[keep]
    Z = np.array([ground_z(float(a), float(b)) for a, b in zip(X, Y)]); me = bpy.data.meshes.new('ZONE_EAST_' + nm); me.vertices.add(len(X)); me.vertices.foreach_set('co', np.stack([X, Y, Z], 1).astype(np.float32).ravel()); pk = rg.choice(np.nonzero(inb)[0], len(X))
    for at in src.data.attributes:
        if at.domain != 'POINT' or at.name in ('position',) or at.name.startswith('.'): continue
        key, wd, dt = {'FLOAT': ('value', 1, np.float32), 'INT': ('value', 1, np.int32), 'FLOAT_VECTOR': ('vector', 3, np.float32), 'FLOAT_COLOR': ('color', 4, np.float32)}.get(at.data_type, (None, 0, None))
        if key is None: continue
        buf = np.empty(k * wd, dt); at.data.foreach_get(key, buf); me.attributes.new(at.name, at.data_type, 'POINT').data.foreach_set(key, buf.reshape(k, wd)[pk].ravel())
    o = bpy.data.objects.new('ZONE_EAST_' + nm, me); sc.collection.objects.link(o)
    for q in src.modifiers:
        if q.type == 'NODES': o.modifiers.new('GN', 'NODES').node_group = q.node_group
    print('EAST new grass', nm, len(X), flush=True)
HX, HY = 77.6, -20.4; FD = Vector((-1, .28, 0)).normalized(); sd_ = Vector((-FD.y, FD.x, 0)); YARD = [tuple((Vector((HX, HY, 0)) + FD * 4.9 + sd_ * q).xy) for q in (-3.4, 0, 3.8)]      # 茶農家門前的泥土埕
# ---------- 小路：沿用村裡土路的做法 ----------
_s = open(A1 + 'village_road.py', encoding='utf-8').read()
for a, b in ((_s[_s.index("RD = ["):_s.index("\n", _s.index("RD = ["))], "RD = [(EAST_LOOP, 1.15, .45), (EAST_UP, .95, .1), (EAST_YARD, 2.1, 0)]"), ("XS = np.arange(-78, 70, ST); YS = np.arange(-206, 72, ST)", "XS = np.arange(34, 96, ST); YS = np.arange(-80, 4, ST)"),
             ("    dy = YARD_R + .3 -", "    dy = -99 + 0 * x if True else YARD_R + .3 -"), ("'V_RoadSurface'", "'ZONE_EAST_Road'"), ("'V_RoadStones'", "'ZONE_EAST_RoadStones'"), ("'V_RoadGrass'", "'ZONE_EAST_RoadGrass'"), ("150000", "42000"), ("rnd.choice(idx, 30000", "rnd.choice(idx, 9000"), ("rnd.choice(idx, 2600", "rnd.choice(idx, 1500"), ("if _TEST: exec(open", "if False: exec(open"), ("\nif _TEST:\n    cs =", "\nif False:\n    cs =")):
    assert a in _s, a[:60]; _s = _s.replace(a, b)
RG = {'bpy': bpy, '__name__': 'east_road', 'EAST_LOOP': LOOP, 'EAST_UP': UP, 'EAST_YARD': YARD}; exec(compile(_s, 'east_road', 'exec'), RG); rd = bpy.data.objects['ZONE_EAST_Road']; om = bpy.data.materials.get('V_RoadEarth')
if om: rd.data.materials[0] = om
def road_top(x, y): return ground_z(x, y)
# ---------- 茶田模型 ----------
PRO = {}
def tea(idn):
    if idn in PRO: return PRO[idn]
    fb = [p['fbx'] for p in LAY['pieces'] if p['id'] == idn]; path = TP + fb[0].replace('.fbx', '.glb') if fb else glob.glob(TP + idn + '/*.glb')[0]; before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); new = [o for o in bpy.data.objects if o not in before]; bpy.context.view_layer.update()
    PRO[idn] = [(o.data, o.matrix_world.copy()) for o in new if o.type == 'MESH' and 'Collision' not in o.name and not re.search(r'LOD[1-9]', o.name)]
    for o in new: bpy.data.objects.remove(o, do_unlink=True)
    return PRO[idn]
RT = Matrix.Translation(TO) @ Matrix.Rotation(TH_, 4, 'Z'); nt = 0
def put_tea(idn, p, rz, mir=False, tag='TEA'):
    global nt
    M = RT @ Matrix.Translation(p) @ Matrix.Rotation(rz, 4, 'Z') @ (Matrix.Diagonal((-1, 1, 1, 1)) if mir else Matrix.Identity(4))
    for me, mw in tea(idn): o = bpy.data.objects.new('ZONE_EAST_%s_%s_%03d' % (tag, idn, nt), me); sc.collection.objects.link(o); o.matrix_world = M @ mw; nt += 1
for p in LAY['pieces']:
    if p['row'] < NR: put_tea(p['id'], p['position_m'], math.radians(p['rotation_z_deg']), p.get('mirror_x', False))
put_tea('TE03_Stair', (-6.5 + 0, -2.0, 0), 0)
sw = RT @ Vector((-6.5, -4.6, 0)); print('EAST tea', nt, 'stair foot', [round(v, 1) for v in sw], flush=True)
for p in ((-4.2, -.6, 1.02), (9.0, 12.6, 3.02), (-9.2, 8.1, 3.02)): put_tea('TE04_Basket', p, E_.uniform(0, 6))
# ---------- 樹 ----------
def tset(f, extra):
    with bpy.data.libraries.load('D:/chengtian/4-素材與快取/bark-sample/broadleaf_J_%s.blend' % f, link=False) as (s_, d_): d_.objects = [q for q in s_.objects if q.startswith(('Leaves', 'Limb', 'Twigs', 'Root', extra))]
    obs = [o for o in d_.objects if o is not None]; wd = [o for o in obs if o.name.startswith(('Limb', 'Twigs', 'Root'))]; rest = [o for o in obs if o not in wd]
    for o in obs: sc.collection.objects.link(o)
    bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT')
    for o in wd: o.select_set(True)
    bpy.context.view_layer.objects.active = wd[0]; bpy.ops.object.convert(target='MESH'); bpy.ops.object.join(); w_ = bpy.context.view_layer.objects.active; out_ = [(o.data, o.matrix_world.copy(), o.name.split('.')[0]) for o in [w_] + rest]
    for o in [w_] + rest: bpy.data.objects.remove(o, do_unlink=True)
    return out_
AF = bpy.data.node_groups['AirFog']
def leaf_fix(m, hue, sat, val):      # 跟樹林同一套色調、空氣層只加在葉子上
    if m.get('olive') or 'Leaf' not in m.name: return
    m['olive'] = 1; N, L = m.node_tree.nodes, m.node_tree.links; mu = next(q for q in N if q.type == 'MIX' and q.data_type == 'RGBA'); ou = next(q for q in mu.outputs if q.type == 'RGBA'); tg = [l.to_socket for l in ou.links]; hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Hue'].default_value, hs.inputs['Saturation'].default_value, hs.inputs['Value'].default_value = hue, sat, val; L.new(ou, hs.inputs['Color'])
    for t in tg: L.new(hs.outputs['Color'], t)
    ot = next(q for q in N if q.type == 'OUTPUT_MATERIAL'); mx = ot.inputs['Surface'].links[0].from_node; q = N.new('ShaderNodeGroup'); q.node_tree = AF; L.new(mx.inputs[2].links[0].from_socket, q.inputs[0]); L.new(q.outputs[0], mx.inputs[2]); m['air'] = 1
SY, SF = [tset(f, 'Pomelos') for f in ('yz3', 'yz3b')], [tset(f, 'FurongFlowers') for f in ('fr5', 'fr5b')]
for S_, a in ((SY, (.452, 1.0, 1.05)), (SF, (.450, .92, 1.05))):
    for s_ in S_:
        for me, _, nm in s_:
            for mt in me.materials: leaf_fix(mt, *a)
def put_t(S_, x, y, sz, nm):
    e = bpy.data.objects.new(nm, None); sc.collection.objects.link(e); e.location = (x, y, ground_z(x, y) - .04); e.scale = (sz,) * 3; e.rotation_euler.z = E_.uniform(0, 6.283)
    for me, mw, t in S_: c = bpy.data.objects.new(nm + '_' + t, me); sc.collection.objects.link(c); c.parent = e; c.matrix_basis = mw
for i, (x, y) in enumerate(ORCH): put_t(SY[i % 2], x + E_.uniform(-.6, .6), y + E_.uniform(-.6, .6), E_.uniform(.78, 1.0), 'ZONE_EAST_Pomelo_%02d' % i)
for i, (x, y) in enumerate(FUR): put_t(SF[i % 2], x, y, E_.uniform(.85, 1.12), 'ZONE_EAST_Furong_%02d' % i)
# ---------- 野花、石頭、芒草 ----------
def lib(path, pref):
    with bpy.data.libraries.load(path, link=False) as (s_, d_): d_.objects = [q for q in s_.objects if q.startswith(pref)]
    obs = [o for o in d_.objects if o is not None]; G_ = {}
    for o in obs:
        if o.type == 'MESH' and o.parent: G_.setdefault(o.parent.name.split('.')[0], []).append((o.data, o.matrix_basis.copy()))
    for o in obs: bpy.data.objects.remove(o, do_unlink=True)
    return G_
FL, MS = lib(ZD + 'ZN10_Flowers_v002.blend', 'QP01'), lib(ZD + 'ZN09_Miscanthus_v002.blend', 'QP02'); FK = sorted({k.rsplit('_', 1)[0] for k in FL}); print('EAST flowers', FK, sorted(MS), flush=True); nf = 0
def put_p(G_, k, x, y, s):
    global nf
    Mx = Matrix.Translation((x, y, ground_z(x, y) - .02)) @ Matrix.Rotation(E_.uniform(0, 6.283), 4, 'Z') @ Matrix.Scale(s, 4)
    for me, mw in G_[k]: o = bpy.data.objects.new('ZONE_EAST_Fl_%04d' % nf, me); sc.collection.objects.link(o); o.matrix_world = Mx @ mw; nf += 1
BUSY = []
for o in sc.collection.all_objects:
    if o.type != 'MESH' or o.name.startswith(('ZONE_EAST_V', 'ZONE_EAST_Road', 'ZONE_EAST_Pomelo', 'ZONE_EAST_Furong', 'ZONE_EAST_Fl', 'V_Ground', 'Ground', 'FOREST', 'Bamboo')): continue
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; x0, x1, y0, y1 = min(b.x for b in bb), max(b.x for b in bb), min(b.y for b in bb), max(b.y for b in bb)
    if x1 > 36 and x0 < 120 and x1 - x0 < 25 and y1 - y0 < 25 and y1 > -96 and y0 < 20: BUSY.append((x0, x1, y0, y1))
def free(x, y, r=.6): return road_d(x, y) > 1.5 + r and not bool(in_tea(x, y, .3)) and not any(a - r < x < b + r and c - r < y < d + r for a, b, c, d in BUSY) and not any(math.hypot(x - a, y - b) < 1.0 for a, b in ORCH + FUR)
def drift(cx, cy, r, n_, kinds):      # 一片一片、同種群聚；中間密、邊緣稀
    for _ in range(n_):
        a, q = E_.uniform(0, 6.283), r * abs(E_.gauss(0, .5)); x, y = cx + math.cos(a) * q * 1.5, cy + math.sin(a) * q
        if free(x, y, .35): k = E_.choice(kinds); put_p(FL, k + ('_L' if E_.random() < .6 else '_S'), x, y, E_.uniform(.8, 1.25))
def kd(*w): return [k for k in FK for a in w if a in k] or FK
for cx, cy, r, n_, w_ in ((54, -79, 3.6, 34, ('Purple',)), (62, -77.5, 3.2, 30, ('Pink', 'Ball')), (69.5, -81, 4.2, 38, ('Yellow',)), (78, -77, 3.6, 32, ('Purple', 'Ball')), (58, -85.5, 3.6, 28, ('Yellow', 'Ball')), (83, -83, 3.6, 28, ('Pink',)), (47.5, -77.5, 2.6, 18, ('Yellow',)), (74, -87, 3., 20, ('Purple',)),
                        (79.5, -70.2, 2., 12, ('Ball',)), (73.8, -50, 1.5, 10, ('Purple',)), (69, -33, 1.6, 10, ('Pink',)), (68.4, -20, 1.8, 12, ('Yellow',)), (81.5, -31, 1.8, 12, ('Purple',)), (63.2, -66.6, 1.8, 10, ('Ball',)), (86, -35.5, 2.2, 14, ('Yellow', 'Ball')), (81.5, -28, 2.6, 18, ('Pink', 'Purple')), (76.5, -31, 2.0, 14, ('Ball',)), (87, -29, 2.2, 14, ('Purple',))): drift(cx, cy, r, n_, kd(*w_))
for cx, cy in ((51, -83), (66, -86.5), (81, -88), (88.5, -74), (87, -80), (79.5, -42), (84.5, -39), (61, -20), (59, -81)):
    for _ in range(E_.randrange(2, 5)):
        x, y = cx + E_.gauss(0, 1.1), cy + E_.gauss(0, .9)
        if free(x, y, .7): put_p(MS, E_.choice([k for k in MS if 'Winter' not in k]), x, y, E_.uniform(.8, 1.15))
BD = [me for me in bpy.data.meshes if me.name.startswith('ISL_BoulderProto')]; nr = 0
def rock(x, y, s):
    global nr
    o = bpy.data.objects.new('ZONE_EAST_Rock_%03d' % nr, E_.choice(BD)); sc.collection.objects.link(o); o.scale = (s, s * E_.uniform(.8, 1.1), s * E_.uniform(.7, 1)); o.rotation_euler = (E_.uniform(-.2, .2), E_.uniform(-.2, .2), E_.uniform(0, 6.28)); o.location = (x, y, ground_z(x, y) + s * .12); nr += 1
for x, y, s in ((57.5, -78.4, 1.15), (66.2, -79.3, 1.35), (74.6, -83.6, 1.5), (50.2, -80.6, .9), (81, -79.2, 1.05), (62.4, -88, 1.2), (88.2, -69, 1.0), (79.6, -40.3, 1.1), (83.6, -35.2, .8), (77.8, -72.6, .85), (61.4, -14.2, .8), (80.2, -29.6, 1.0), (86.8, -31, 1.2)):
    if not free(x, y, s * .6): continue
    rock(x, y, s)
    for _ in range(E_.randrange(1, 4)): a = E_.uniform(0, 6.28); rock(x + math.cos(a) * s * 1.35, y + math.sin(a) * s * 1.3, s * E_.uniform(.25, .5))
print('EAST plants', nf, 'rocks', nr, flush=True)
# ---------- 竹屋小院：屋後竹叢、菜畦、矮籬 ----------
cu = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('Bamboo_Clump') and '_Culms' in o.name); bl = bpy.data.objects[cu.name.replace('_Culms', '_Leaves')]; bb = [cu.matrix_world @ Vector(c) for c in cu.bound_box]; rf = Vector((sum(b.x for b in bb) / 8, sum(b.y for b in bb) / 8, min(b.z for b in bb))); nb = 0
for x, y in ((50.0, -25.6), (52.6, -23.2), (55.8, -22.4), (48.8, -29.2), (49.4, -33.2), (59.2, -22.0), (62.8, -22.8)):
    x += E_.uniform(-.5, .5); y += E_.uniform(-.5, .5); T_ = Matrix.Translation((x, y, ground_z(x, y) - .03)) @ Matrix.Rotation(E_.uniform(0, 6.28), 4, 'Z') @ Matrix.Scale(E_.uniform(.75, 1.05), 4) @ Matrix.Translation(-rf)
    for o in (cu, bl): c = o.copy(); c.parent = None; sc.collection.objects.link(c); c.matrix_world = T_ @ o.matrix_world; c.name = 'ZONE_EAST_Bam_' + o.name; nb += 1
with bpy.data.libraries.load(ZD + 'ZN04_VegGarden_v004.blend', link=False) as (s_, d_): d_.objects = [q for q in s_.objects if q.startswith('ZN04_') and q != 'ZN04_Ground']
vg = [o for o in d_.objects if o is not None]; root = bpy.data.objects.new('ZONE_EAST_Veg', None); sc.collection.objects.link(root)
CX0, CXV = -6.7, 4.3      # 取菜園左半：絲瓜棚＋四畦菜
for o in vg: sc.collection.objects.link(o)
bpy.context.view_layer.update()
for o in vg:
    vs = [o.matrix_world @ v.co for v in o.data.vertices]; lo, hi = min(v.x for v in vs), max(v.x for v in vs)
    if hi < CX0 - CXV or lo > CX0 + CXV: bpy.data.objects.remove(o, do_unlink=True); continue
    if lo < CX0 - CXV or hi > CX0 + CXV:
        bm = bmesh.new(); bm.from_mesh(o.data); seen = set(); kill = []      # 整株整株拿掉，不切半
        for v in bm.verts:
            if v in seen: continue
            st_, isl = [v], []
            seen.add(v)
            while st_:
                q = st_.pop(); isl.append(q)
                for e in q.link_edges:
                    w2 = e.other_vert(q)
                    if w2 not in seen: seen.add(w2); st_.append(w2)
            if abs(sum(q.co.x for q in isl) / len(isl) - CX0) > CXV: kill += isl
        bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(o.data); bm.free()
    o.parent = root
root.location = (55.5 - CX0 * .95, -37.6, ground_z(55.5, -37.6)); root.rotation_euler.z = 0; root.scale = (.95, .62, .95)
FN = {k: next((o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('ZONE_YardFence_') and k in o.name), None) for k in ('QP04a_Straight_A', 'QP04a_Straight_B')}; print('EAST fence', {k: (v.name, [round(q, 2) for q in v.dimensions], [round(q, 2) for q in v.data.vertices[0].co]) for k, v in FN.items() if v}, flush=True)
F0 = next(v for v in FN.values() if v); fl = max(c[0] for c in F0.bound_box) - min(c[0] for c in F0.bound_box); fx = (max(c[0] for c in F0.bound_box) + min(c[0] for c in F0.bound_box)) / 2; nfz = 0
for a, b in (((50.4, -42.2), (60.8, -42.2)), ((60.8, -42.2), (60.8, -39.6)), ((50.4, -42.2), (50.4, -33.8)), ((66.8, -40.6), (67.6, -31.6)), ((67.6, -25.4), (64.6, -21.6))):
    a, b = Vector(a), Vector(b); L_ = (b - a).length; k = max(1, round(L_ / fl)); d = (b - a) / k; ang = math.atan2(d.y, d.x)
    for i in range(k):
        c = a + d * (i + .5); o = bpy.data.objects.new('ZONE_EAST_Fence_%02d' % nfz, [v for v in FN.values() if v][nfz % len([v for v in FN.values() if v])].data); sc.collection.objects.link(o); s_ = d.length / fl; o.matrix_world = Matrix.Translation((c.x, c.y, ground_z(c.x, c.y) - .02)) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Diagonal((s_, 1, 1, 1)) @ Matrix.Translation((-fx, 0, 0)); nfz += 1
# ---------- 茶農家：H20 同款，門口曬茶 ----------
hr = next(o for o in bpy.data.objects if o.name.startswith('HOUSE_溪西 漁戶')); hk = [o for o in hr.children_recursive if o.type == 'MESH']; inv = hr.matrix_world.inverted(); hc = hr.matrix_world.translation      # 直接用村裡現在的漁戶（舊瓦、石腳都是最新的）
src_ = hk + [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(('QR_Roof', 'QP_Plinth')) and o not in hk and (sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8 - hc).xy.length < 4]
root = bpy.data.objects.new('ZONE_EAST_TeaHouse', None); sc.collection.objects.link(root); root.location = (HX, HY, ground_z(HX, HY) + hc.z - ground_z(hc.x, hc.y)); fw = (hr.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized(); root.rotation_euler.z = math.atan2(FD.y, FD.x) + math.pi / 2
for o in src_: c = bpy.data.objects.new('ZONE_EAST_TH_' + o.name, o.data); sc.collection.objects.link(c); c.parent = root; c.matrix_basis = inv @ o.matrix_world; [c.modifiers.new('GN', 'NODES').__setattr__('node_group', q.node_group) for q in o.modifiers if q.type == 'NODES']
print('EAST house', len(hk), len(src_), [o.name for o in src_ if o not in hk], 'mods', {q.type for o in src_ for q in o.modifiers}, 'front', tuple(round(v, 2) for v in fw), 'scale', tuple(hr.scale), flush=True)
def put_g(idn, x, y, rz, dz=.01):
    for me, mw in tea(idn): o = bpy.data.objects.new('ZONE_EAST_Dry_' + idn, me); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation((x, y, ground_z(x, y) + dz)) @ Matrix.Rotation(rz, 4, 'Z') @ mw
TRAY = []; RV = [v.co.copy() for v in rd.data.vertices if (v.co.xy - Vector((HX, HY))).length < 9]
for i in range(5):
    for j in range(2):
        q = Vector((HX, HY, 0)) + FD * (5.2 + j * 1.0) + sd_ * (-3.4 + i * 1.5 + E_.uniform(-.08, .08)); TRAY.append(q.xy.copy()); put_g('TE04_Tray', q.x, q.y, root.rotation_euler.z + E_.uniform(-.12, .12), max([v.z for v in RV if (v.xy - q.xy).length < .62], default=ground_z(q.x, q.y)) - ground_z(q.x, q.y) + .006)
for a, b in ((5.0, 4.4), (5.6, 4.7), (4.4, 4.0)): q = Vector((HX, HY, 0)) + FD * a + sd_ * b; put_g('TE04_Basket', q.x, q.y, E_.uniform(0, 6))
for nm in ('V_Ground2', 'V_GroundCover', 'ZONE_EAST_V_Ground2_E', 'ZONE_EAST_V_GroundCover_E', 'V_Ground2_E', 'V_GroundCover_E'):      # 屋裡、曬茶埕不長草
    o = bpy.data.objects.get(nm)
    if not o: continue
    bm = bmesh.new(); bm.from_mesh(o.data); kl = []
    for v in bm.verts:
        d = Vector((v.co.x - HX, v.co.y - HY, 0))
        if d.length < 10: a, b = d.dot(FD), d.dot(sd_); (kl.append(v) if (-3.6 < a < 7.2 and abs(b) < 5.1) else None)
        if 51.2 < v.co.x < 59.8 and -40.6 < v.co.y < -34.6: kl.append(v)
    bmesh.ops.delete(bm, geom=list(set(kl)), context='VERTS'); bm.to_mesh(o.data); bm.free()
for nm in ('ZONE_EAST_RoadGrass', 'ZONE_EAST_RoadStones'):      # 曬茶盤上不長草、不壓石頭
    o = bpy.data.objects.get(nm)
    if o: bm = bmesh.new(); bm.from_mesh(o.data); kl = [v for v in bm.verts if any((v.co.xy - t).length < .8 for t in TRAY)]; print('EAST tray clear', nm, len(kl), flush=True); bmesh.ops.delete(bm, geom=kl, context='VERTS'); bm.to_mesh(o.data); bm.free()
print('EAST bamboo', nb, 'fence', nfz, 'DONE', round(time.time() - _t0), flush=True)
