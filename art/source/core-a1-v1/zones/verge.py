# 12/17 全村：山牆木板改窄改舊、牆腳野草野花、爬牆藤、蔥的顏色。由 village_zones.py 的 verge 旗標執行（接在 lane 之後）
import random as _r, re, numpy as np
from mathutils import noise
V_ = _r.Random(1220); dg = bpy.context.evaluated_depsgraph_get()
_src = open('D:/chengtian/4-素材與快取/bark-sample/a1_plan.py', encoding='utf-8').read(); _ns = {}; _hs = _src[_src.index('HOUSES = ['):]; exec(_hs[:_hs.index('\n]') + 2], _ns); HOUSES = _ns['HOUSES']
# ---------- 山牆木板：往上緣收窄到約 0.2 m、材質換成灰褐舊木 ----------
OLD = {}
def aged(m):
    if m.name in OLD: return OLD[m.name]
    k = m.copy(); k.name = 'BargeOld_' + m.name; OLD[m.name] = k; N, L = k.node_tree.nodes, k.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); i = B.inputs['Base Color']
    if not i.is_linked: return k
    s = i.links[0].from_socket; hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .62; hs.inputs['Value'].default_value = .58; L.new(s, hs.inputs['Color'])
    tc = N.new('ShaderNodeTexCoord'); no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 2.6; no.inputs['Detail'].default_value = 6; L.new(tc.outputs['Object'], no.inputs['Vector']); mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .42; mr.inputs['From Max'].default_value = .68; mr.inputs['To Max'].default_value = .5; L.new(no.outputs[0], mr.inputs['Value'])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; cs = [q for q in mx.inputs if q.type == 'RGBA']; L.new(mr.outputs[0], mx.inputs['Factor'] if not mx.inputs['Factor'].is_linked else mx.inputs[0]); L.new(hs.outputs['Color'], cs[0]); cs[1].default_value = (.13, .12, .105, 1); L.new(next(q for q in mx.outputs if q.type == 'RGBA'), i); return k
nb = bad = 0; done = set()
for o in [o for o in bpy.data.objects if o.type == 'MESH' and 'BargeBig' in o.name]:
    me = o.data
    if me.name in done: continue
    done.add(me.name); P = np.array([v.co for v in me.vertices]); C = P - P.mean(0); w_, E = np.linalg.eigh(C.T @ C); t = E[:, 2]; n_ = E[:, 0]; u = np.cross(n_, t); u = u if u[2] > 0 else -u; n = len(P)
    if n % 8 or abs(u[2]) < .4: bad += 1; continue
    R = P.reshape(-1, 8, 3); h = R @ u; top = h.max(1, keepdims=True); wd = float((top[:, 0] - h.min(1)).mean())
    if wd > .26: R = R + ((h - top) * (.205 / wd - 1))[..., None] * u
    me.vertices.foreach_set('co', R.reshape(-1).astype(np.float32)); me.update(); nb += 1
    for i, m in enumerate(me.materials):
        if m and not m.name.startswith('BargeOld_'): me.materials[i] = aged(m)
print('VERGE boards', nb, 'skipped', bad, 'last width', round(wd, 2), flush=True)
for m in bpy.data.materials:
    if m.name.startswith('ZN04_ScallionLeaf') and m.node_tree:
        for q in m.node_tree.nodes:
            if q.type == 'MIX' and q.data_type == 'RGBA':
                for i in q.inputs:
                    if i.type == 'RGBA' and not i.is_linked and i.default_value[1] > .9 and i.default_value[0] < .75: i.default_value = (.50, .56, .42, 1)
# ---------- 牆腳 ----------
for o in [o for o in bpy.data.objects if o.name.startswith('ZONE_LANE_Foot_')]: bpy.data.objects.remove(o, do_unlink=True)
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
ISH = lambda s: bool(re.match(r'^(H\d\d|A[123])_', s)) or s.startswith(('QP_Plinth', 'ZONE_WALL'))
DOOR = []
for o in bpy.data.objects:
    if o.type == 'MESH' and re.search(r'Door|Step|Gate|Stair', o.name) and max(o.dimensions) < 4: q = sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8; DOOR.append((q.x, q.y))
PR = sorted(bpy.data.collections['VG_Protos'].objects, key=lambda o: o.name); LOW, TALL = [PR[i] for i in (6, 7, 8, 9, 10, 20)], [PR[i] for i in (11, 12, 13, 19, 21, 22)]
with bpy.data.libraries.load(ZD + 'ZN10_Flowers_v002.blend', link=False) as (s_, d_): d_.objects = [q for q in s_.objects if q.startswith('QP01') and '_S' in q]
FL = {}
for o in d_.objects:
    if o is not None and o.type == 'MESH' and o.parent: FL.setdefault(o.parent.name.split('.')[0], []).append((o.data, o.matrix_basis.copy()))
KS = sorted(FL); ITEMS = []; GRID = {}; cnt = nf = 0
VEGB = [[o.matrix_world @ Vector(c) for c in o.bound_box] for o in bpy.data.objects if o.type == 'MESH' and ('ZN04_' in o.name or 'LANE_A_Bed' in o.name or 'LANE_B_Bed' in o.name or o.name.startswith('V_SoilBed')) and max(o.dimensions) < 10]
VEGB = [(min(v.x for v in b), max(v.x for v in b), min(v.y for v in b), max(v.y for v in b)) for b in VEGB]
from mathutils.bvhtree import BVHTree
CAND = []      # 只收房子、牆、地上的東西；草、樹、竹、屋頂不收
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.data.polygons or o.hide_render or o.name.startswith(('V_Ground', 'Ground', 'V_Road', 'ZONE_EAST_Road', 'FOREST', 'V_Bamboo', 'Bamboo', 'ZONE_LANE_Tree', 'ZONE_LANE_Bam', 'ZONE_EAST_Bam', 'ZONE_LANE_Pomelo', 'ZONE_EAST_Pomelo', 'QR_Roof', 'V_Forest', 'GT', 'ZONE_LIFE', 'ZONE_LANE_Vine')): continue
    b = [o.matrix_world @ Vector(c) for c in o.bound_box]; x0, x1, y0, y1, z0 = min(v.x for v in b), max(v.x for v in b), min(v.y for v in b), max(v.y for v in b), min(v.z for v in b)
    if x1 - x0 < 26 and y1 - y0 < 26 and z0 < ground_z((x0 + x1) / 2, (y0 + y1) / 2) + 1.2: CAND.append((o, x0, x1, y0, y1))
print('VERGE cand', len(CAND), flush=True); TREE = [None, None, None]
def near_tree(cx, cy, r=10.5):
    Vs, Ts, Ob, n0, f0 = [], [], [], 0, 0
    for o, x0, x1, y0, y1 in CAND:
        if x1 < cx - r or x0 > cx + r or y1 < cy - r or y0 > cy + r: continue
        me = o.data; nv_ = len(me.vertices); co = np.empty(nv_ * 3, np.float32); me.vertices.foreach_get('co', co); M = np.array(o.matrix_world); Vs.append(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
        me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); Ts.append(t.reshape(-1, 3) + n0); n0 += nv_; f0 += len(Ts[-1]); Ob.append((f0, o.name))
    TREE[0] = BVHTree.FromPolygons(np.concatenate(Vs).tolist(), np.concatenate(Ts).tolist()); TREE[1] = np.array([q[0] for q in Ob]); TREE[2] = [q[1] for q in Ob]
def bcast(o, d, dist):
    l, n, i, _ = TREE[0].ray_cast(o, d, dist); return (False, None, None, '') if l is None else (True, l, n, TREE[2][int(np.searchsorted(TREE[1], i, side='right'))])
def foot(p, n_):
    global cnt, nf
    q = p + n_ * abs(V_.gauss(.06, .2)) + n_ * .06; v_ = noise.noise(Vector((q.x * .5, q.y * .5, 4)))      # 一叢一叢，不要像滾邊
    if V_.random() > .74 + v_ * 1.5 or any((q.x - a) ** 2 + (q.y - b) ** 2 < 1.0 for a, b in DOOR) or any(a < q.x < b and c < q.y < d for a, b, c, d in VEGB): return
    k = (int(q.x / .2), int(q.y / .2))
    if any((q.x - a) ** 2 + (q.y - b) ** 2 < .03 for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in GRID.get((k[0] + i, k[1] + j), ())): return
    gz = ground_z(q.x, q.y); h = bcast(Vector((q.x, q.y, gz + .9)), Vector((0, 0, -1)), 2)
    if h[0] and h[1].z - gz > .2: return
    GRID.setdefault(k, []).append((q.x, q.y)); cnt += 1; Mx = Matrix.Translation((q.x, q.y, gz - .01)) @ Matrix.Rotation(V_.uniform(0, 6.28), 4, 'Z')
    if V_.random() < .07 + max(0, v_) * .3: kk = KS[int((noise.noise(Vector((q.x * .15, q.y * .15, 9))) * .5 + .5) * 2.2 * len(KS)) % len(KS)]; s = V_.uniform(.6, .95); ms = FL[kk]; nf += 1
    else: o_ = V_.choice(TALL if V_.random() < .35 + v_ else LOW); s = V_.uniform(.9, 1.7); ms = [(o_.data, Matrix.Identity(4))]
    for me, mw in ms: ITEMS.append((cnt, me, Mx @ Matrix.Scale(s, 4) @ mw))      # 先記下來，全部射線打完再一次放
def ray(o, d, dist):
    ok, l, n, ob = bcast(o, d, dist)
    if ok and ISH(ob):
        n2 = Vector((n.x, n.y, 0))
        if n2.length > .6: n2.normalize(); foot(Vector((l.x, l.y, 0)), n2 if n2.dot(d) < 0 else -n2)
per = []
for hi, (x, y, w, dd, fl_, face, nm) in enumerate(HOUSES + [(77.6, -20.4, 8, 6, 1, (70, -18), '茶農家')]):
    c = Vector((x, y, 0)); f = (Vector((face[0], face[1], 0)) - c).normalized(); pp = Vector((-f.y, f.x, 0)); c0 = cnt; near_tree(x, y)
    for d, sd in ((f, pp), (-f, pp), (pp, f), (-pp, f)):
        for st_ in (8.5, 5.6):
            t = -8.5
            while t < 8.5: t += .12; p = c + d * st_ + sd * t; p.z = ground_z(p.x, p.y) + .28; ray(p, -d, st_)
    per.append(cnt - c0); print('VERGE house', hi + 1, cnt - c0, flush=True)
HITS = []
print('VERGE plants', cnt, 'flowers', nf, per, flush=True)
# ---------- 爬牆藤：再多幾戶 ----------
VA = next(o for o in bpy.data.objects if o.name.startswith('ZONE_LIFE_02_QB02a')); VD = next(o for o in bpy.data.objects if o.name.startswith('ZONE_LIFE_07_QB02d')); nv = 0; OLDV = [o.matrix_world.translation.xy for o in bpy.data.objects if o.name.startswith(('ZONE_LIFE_0', 'ZONE_LANE_Vine')) and o.parent is None]
for src, hi, dk, lat, s in ((VA, 0, 'N', -1.2, 1), (VD, 1, 'E', -2.0, .9), (VA, 3, 'S', 1.4, 1), (VA, 6, 'N', -1.6, 1), (VD, 14, 'E', -2.8, .95), (VA, 16, 'S', .9, 1), (VA, 17, 'N', -.8, .9), (VA, 20, 'S', 1.5, 1), (VA, 22, 'N', 1.2, 1), (VD, 23, 'E', 1.8, .9), (VA, 24, 'N', -1.3, 1), (VA, 25, 'S', 0, .9)):
    x, y, w, dd, fl_, face, nm = HOUSES[hi]; near_tree(x, y); c = Vector((x, y, 0)); f = (Vector((face[0], face[1], 0)) - c).normalized(); pp = Vector((-f.y, f.x, 0)); d, sd = {'E': (f, pp), 'S': (-pp, f), 'N': (pp, f)}[dk]; hit = None
    for zz in (1.3, .9, 1.9, 2.4):
        for st_ in (8, 6, 5):
            p = c + d * st_ + sd * lat; p.z = ground_z(p.x, p.y) + zz; ok, l, n, ob = bcast(p, -d, st_)
            if ok and re.match(r'^H\d\d_', ob) and abs(n.z) < .3 and Vector((n.x, n.y, 0)).normalized().dot(d) > .7: hit = hit or (l, Vector((n.x, n.y, 0)).normalized())
    if not hit or any((hit[0].xy - q).length < 2 for q in OLDV) or (dk == 'E' and any((hit[0].x - a) ** 2 + (hit[0].y - b) ** 2 < 1.6 for a, b in DOOR)): print('VERGE vine skip', hi + 1, flush=True); continue
    HITS.append((src, hit, s))
for src, hit, s in HITS:
    r = dup_tree(src); r.name = 'ZONE_VERGE_Vine_%d' % nv; nv += 1; r.location = (hit[0].x + hit[1].x * .01, hit[0].y + hit[1].y * .01, ground_z(hit[0].x, hit[0].y)); r.rotation_euler = (0, 0, math.atan2(hit[1].x, -hit[1].y)); r.scale = (s * (-1 if nv % 2 else 1), 1, s)
for i, me, M in ITEMS: o = bpy.data.objects.new('ZONE_VERGE_%05d' % i, me); sc.collection.objects.link(o); o.matrix_world = M
print('VERGE vines', nv, 'DONE', flush=True)
