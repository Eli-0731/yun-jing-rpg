# 12/17 廣場市集第二版：拿掉舊的 17 攤，換成 MS02 新攤；不排圓圈、不全面向樹——南邊兩排面對面像小街，其他一小群一小群面向來人的路，加油紙傘地攤、茶桌、招子、燈籠彩旗。第一版（圓圈）在 market_ring_r1.py。由 village_zones.py 的 market 旗標執行（接在 banks 之後）
import math, random as _r, numpy as np
from mathutils import Vector as _V, Matrix as _M
from mathutils.bvhtree import BVHTree as _B
ST = ZD + '../stall/'; Q_ = _r.Random(1224); bpy.context.view_layer.update()
def rt(o):
    while o.parent: o = o.parent
    return o
ctr = lambda o: sum((o.matrix_world @ _V(c) for c in o.bound_box), _V()) / 8
aw = [ctr(o) for o in bpy.data.objects if o.name.startswith('MS01_Awning')]; kill = []
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    r = rt(o).name
    if r.startswith('MKT_') or o.name.startswith('MS01'): kill.append(o); continue
    if r.startswith('PLAZA') and not o.name.startswith('PZ'):
        c = ctr(o)
        if math.hypot(c.x, c.y) > 11.8 and min(math.hypot(c.x - a.x, c.y - a.y) for a in aw) < 2.9: kill.append(o)
# 舊攤子上的 HPROP 貨品：附近有舊攤子、又不在任何一間房子（含門廊）範圍裡 → 一起拿掉
HB_ = {}
for o in bpy.data.objects:
    if o.type == 'MESH' and not o.hide_render:
        r = rt(o)
        if r.name.startswith(('HOUSE', 'ANNEX')):
            iv = HB_.setdefault(r.name, [r.matrix_world.inverted(), [1e9, -1e9, 1e9, -1e9]]); b = iv[1]
            for c in o.bound_box: p = iv[0] @ (o.matrix_world @ _V(c)); b[0], b[1], b[2], b[3] = min(b[0], p.x), max(b[1], p.x), min(b[2], p.y), max(b[3], p.y)
def inhouse(c): return any(b[0] - .1 < p.x < b[1] + .1 and b[2] - .1 < p.y < b[3] + .1 for p, b in ((iv @ c, b) for iv, b in HB_.values()))
np_ = 0
for o in bpy.data.objects:
    if o.type == 'MESH' and rt(o).name.startswith('HPROP'):
        c = ctr(o)
        if min(math.hypot(c.x - a.x, c.y - a.y) for a in aw) < 3.2 and not inhouse(c): kill.append(o); np_ += 1
print('MARKET old goods', np_, 'houses', len(HB_), flush=True)
from collections import Counter as _C
print('MARKET remove', len(kill), _C(re.sub(r'[_.\d]+$', '', o.name)[:16] for o in kill).most_common(40), flush=True)
for o in kill: bpy.data.objects.remove(o, do_unlink=True)
# 石板高度
Vs, Ts, v0 = [], [], 0
for o in bpy.data.objects:
    if o.type == 'MESH' and not o.hide_render and o.name.startswith(('PZ_Paving', 'PZ_Joint')):
        me = o.data; k = len(me.vertices); co = np.empty(k * 3, np.float32); me.vertices.foreach_get('co', co); M = np.array(o.matrix_world); Vs.append(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]); me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); Ts.append(t.reshape(-1, 3) + v0); v0 += k
BV = _B.FromPolygons(np.concatenate(Vs).tolist(), np.concatenate(Ts).tolist())
def gz(x, y): h = BV.ray_cast(_V((x, y, 3)), _V((0, 0, -1))); return h[0].z if h[0] else None
KD_ = {}
for k in ('dry', 'cloth', 'pottery', 'veg', 'wicker', 'flower', 'food'):
    with bpy.data.libraries.load(ST + f'MS02_Stall_{k}_b3_{k}.blend') as (s_, d_): d_.objects = list(s_.objects)
    KD_[k] = [(o, o.matrix_basis.copy()) for o in d_.objects if o is not None and o.type == 'MESH']
    nm = {}
    for o, _ in KD_[k]:      # 同一種材質只留一份
        for sl in o.material_slots:
            m = sl.material; b = m.name.split('.')[0]
            if b in ('MS02_Canopy',) or b.startswith('MS02_Canopy_'): continue
            g = bpy.data.materials.get(b)
            if g and g is not m: sl.material = g
cm = {k: next(o for o, _ in KD_[k] if o.name.split('.')[0].endswith('_Canopy') and '_tie_' not in o.name).material_slots[0].material for k in KD_}
# (x, y, 正面朝向角度, 種類, 換誰的布棚)
LAY = [(-5.4, -15.8, 8, 'cloth', None), (-5.6, -19.3, -8, 'dry', None), (-5.3, -22.7, -20, 'wicker', None), (5.5, -16.2, 174, 'veg', None), (5.3, -19.7, 188, 'pottery', None), (5.6, -23.1, 201, 'food', None),
       (14.7, 2.5, -80, 'cloth', 'food'), (13.6, 6.7, 196, 'pottery', 'wicker'), (9.2, 12.0, 285, 'veg', 'flower'), (-1.4, 15.0, -38, 'wicker', 'food'), (-5.3, 14.3, 266, 'food', 'veg'), (-13.2, 6.9, -62, 'dry', 'pottery'),
       (-12.7, -8.6, 58, 'flower', None), (12.6, -8.6, -72, 'food', 'cloth'), (14.8, -5.0, 78, 'flower', 'dry')]
PROP = [(10.4, 8.9, 250, 'UmbrellaGoods'), (-10.0, -11.3, 20, 'UmbrellaGoods'), (-14.4, 3.0, -20, 'UmbrellaFlowers'), (-6.9, 11.5, 0, 'TeaUmbrella'), (-9.6, 10.4, 40, 'TeaTable'), (-9.2, -15.8, 120, 'TeaUmbrella'), (-9.0, -23.6, -90, 'FlagMadder'), (9.0, -23.9, -90, 'FlagOchre'), (16.9, 4.9, -70, 'FlagIndigo'), (1.2, 16.6, -60, 'FlagMadder'), (-11.5, 8.8, -90, 'FlagIndigo'), (17.2, -6.4, -20, 'FlagOchre')]
seen = {}; nob = 0; foot = []
for i, (x, y, f_, k, c2) in enumerate(LAY):
    n = seen.get(k, 0); seen[k] = n + 1; a = f_; A = math.radians(f_ + 90); s = Q_.uniform(.97, 1.04)
    H = []
    for lx in (-1.16, 0, 1.16):
        for ly in (-1.1, -.66, .66): p = _M.Rotation(A, 3, 'Z') @ _V((lx, ly, 0)); z = gz(x + p.x, y + p.y); z is not None and H.append(z)
    z = float(np.median(H)) if H else ground_z(x, y); X = _M.Translation((x, y, z)) @ _M.Rotation(A, 4, 'Z') @ _M.Scale(s, 4)
    if n % 2: X = X @ _M.Scale(-1, 4, (1, 0, 0))
    e = bpy.data.objects.new('MARKET_%02d_%s' % (i, k), None); sc.collection.objects.link(e); e.matrix_world = X; foot.append((e, x, y, A)); print('MARKET', i, k, a, round(x, 1), round(y, 1), 'z', round(z, 3), 'spread', round(max(H) - min(H), 3) if H else 'no paving', flush=True)
    for o, mb in KD_[k]:
        q = bpy.data.objects.new('MARKET_%02d_%s' % (i, o.name.split('.')[0]), o.data); sc.collection.objects.link(q); q.parent = e; q.matrix_basis = mb; nob += 1
        for md in o.modifiers: g = q.modifiers.new(md.name, md.type); [setattr(g, at, getattr(md, at)) for at in (('levels', 'render_levels') if md.type == 'SUBSURF' else ('thickness',))]
        if c2 and q.material_slots and q.material_slots[0].material == cm[k]: q.material_slots[0].link = 'OBJECT'; q.material_slots[0].material = cm[c2]
with bpy.data.libraries.load(ST + 'MS03_Props_p3.blend') as (s_, d_): d_.objects = list(s_.objects)
PG = {}
for o in d_.objects:
    if o and o.type == 'MESH' and o.parent and o.parent.name.startswith('MS03'): PG.setdefault(o.parent.name.split('.')[0], []).append((o, o.matrix_basis.copy()))
for g_ in PG.values():
    for o, _ in g_:
        for sl in o.material_slots:
            g = bpy.data.materials.get(sl.material.name.split('.')[0]) if sl.material else None
            if g and g is not sl.material: sl.material = g
for i, (x, y, f_, k) in enumerate(PROP + [(0, 0, -90, 'Lines')]):
    A = math.radians(f_ + 90); H = [gz(x + dx, y + dy) for dx in (-.7, 0, .7) for dy in (-.6, 0, .6)]; H = [h for h in H if h is not None]; z = 0 if k == 'Lines' else float(np.median(H)) if H else ground_z(x, y)
    e = bpy.data.objects.new('MARKETP_%02d_%s' % (i, k), None); sc.collection.objects.link(e); e.matrix_world = _M.Translation((x, y, z)) @ _M.Rotation(A, 4, 'Z'); print('MARKET prop', k, x, y, 'z', round(z, 3), 'paved' if H else 'no paving', flush=True)
    for o, mb in PG['MS03_' + k]: q = bpy.data.objects.new('MARKETP_%02d_%s' % (i, o.name.split('.')[0]), o.data); sc.collection.objects.link(q); q.parent = e; q.matrix_basis = mb; nob += 1
    if k != 'Lines' and not k.startswith('Flag'): foot.append((e, x, y, A))
bpy.context.view_layer.update(); hit = []
for o in bpy.data.objects:      # 跟別的東西撞到嗎
    if o.type != 'MESH' or o.hide_render or o.name.startswith(('MARKET', 'PZ_', 'V_', 'Ground', 'Haze', 'Br', 'Leaf', 'Crown', 'MS02')) or max(o.dimensions) > 14: continue
    c = ctr(o)
    if min((o.matrix_world @ _V(b)).z for b in o.bound_box) > 2.7: continue
    for e, x, y, A in foot:
        p = _M.Rotation(-A, 3, 'Z') @ _V((c.x - x, c.y - y, 0))
        if abs(p.x) < 1.5 and -1.3 < p.y < .9:
            hit.append((e.name, o.name[:30], rt(o).name[:20]))
            if rt(o).name.startswith(('HPROP', 'PLAZA')) and not o.name.startswith('PZ'): o.hide_render = True
            break
print('MARKET objects', nob, 'hits', len(hit), hit[:40], 'DONE', flush=True)
SHOTS.update({'MR1': ((.6, -31.5, 1.8), (0, 0, 4.2), 26), 'MR2': ((8.2, -9.2, 1.7), (14.5, 6, 1.5), 24), 'MR3': ((0, -40, 17), (0, -7, 0), 26), 'MR4': ((1.6, 10.8, 1.75), (-9.5, 11.5, 1.3), 24), 'MR5': ((-1.2, -24.5, 1.7), (3.2, -14, 1.7), 24)})
