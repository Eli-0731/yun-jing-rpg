# 12/17 民居巷樣板：圍籬菜園、南牆瓜棚、屋後樹和竹、牆腳野草野花、爬牆藤。由 village_zones.py 的 lane 旗標執行
import random as _r, time
from mathutils import noise
L_ = _r.Random(1219); dg = bpy.context.evaluated_depsgraph_get()
_src = open('D:/chengtian/4-素材與快取/bark-sample/a1_plan.py', encoding='utf-8').read(); _ns = {}; _hs = _src[_src.index('HOUSES = ['):]; exec(_hs[:_hs.index('\n]') + 2], _ns); HOUSES = _ns['HOUSES']
ISH = lambda n: (n[:1] == 'H' and n[1:3].isdigit()) or n.startswith(('QP_Plinth', 'ZONE_WALL', 'HOUSE_', 'ANNEX', 'ZONE_ANNEX'))
def frame(hi): x, y, w, dd, fl, face, nm = HOUSES[hi]; c = Vector((x, y, 0)); f = (Vector((face[0], face[1], 0)) - c).normalized(); return c, f, Vector((-f.y, f.x, 0)), w, dd
def cast(o, d, dist=9):
    ok, l, n, _, ob, _ = sc.ray_cast(dg, o, d, distance=dist); return (l, Vector((n.x, n.y, 0)), ob.name) if ok else None
def wall(hi, d, side, lat, z=1.3):
    c, f, pp, w, dd = frame(hi)
    for zz in (z, z - .5, z + .6, z + 1.2):
        o = c + d * 8 + side * lat; o.z = ground_z(o.x, o.y) + zz; o = o - d * 0
        for start in (8, 6.5, 5.5):
            p = c + d * start + side * lat; p.z = ground_z(p.x, p.y) + zz; h = cast(p, -d)
            if h and h[2][:1] == 'H' and h[2][1:3].isdigit() and h[1].length > .8 and h[1].normalized().dot(d) > .6: return h[0], h[1].normalized()
    print('LANE no wall', hi + 1, flush=True); return None
PLOT = []
def copy_isl(src, x0, x1, y0, y1):      # 取菜園的一個窗口：整株整株保留
    me = src.data.copy(); bm = bmesh.new(); bm.from_mesh(me); seen = set(); kill = []
    for v in bm.verts:
        if v in seen: continue
        st_, isl = [v], []; seen.add(v)
        while st_:
            q = st_.pop(); isl.append(q)
            for e in q.link_edges:
                w2 = e.other_vert(q)
                if w2 not in seen: seen.add(w2); st_.append(w2)
        mx, my = sum(q.co.x for q in isl) / len(isl), sum(q.co.y for q in isl) / len(isl)
        if not (x0 < mx < x1 and y0 < my < y1): kill += isl
    bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(me); n = len(bm.verts); bm.free(); return me if n else None
with bpy.data.libraries.load(ZD + 'ZN04_VegGarden_v004.blend', link=False) as (s_, d_): d_.objects = [q for q in s_.objects if q.startswith('ZN04_') and q != 'ZN04_Ground']
VG = {o.name.split('.')[0]: o for o in d_.objects if o is not None}
def veg(name, beds, crops, x0, x1, ln, c, ang, sx):      # 畦沿 y；ln＝畦長；c＝中心；ang＝畦的方向
    M = Matrix.Translation((c.x, c.y, ground_z(c.x, c.y) + .0)) @ Matrix.Rotation(ang - math.pi / 2, 4, 'Z') @ Matrix.Diagonal((sx, 1, .95, 1)) @ Matrix.Translation((-(x0 + x1) / 2, 0, 0))
    for k in beds: o = bpy.data.objects.new('ZONE_LANE_%s_%s' % (name, k), VG['ZN04_' + k].data); sc.collection.objects.link(o); o.matrix_world = M @ Matrix.Diagonal((1, ln / 9.1, 1, 1))
    for k in crops:
        me = copy_isl(VG['ZN04_' + k], x0, x1, -ln / 2 + .15, ln / 2 - .15)
        if me: o = bpy.data.objects.new('ZONE_LANE_%s_%s' % (name, k), me); sc.collection.objects.link(o); o.matrix_world = M
    PLOT.append((c.copy(), Vector((math.cos(ang), math.sin(ang), 0)), ln / 2 + .15, (x1 - x0) / 2 * sx + .1))
c, f, pp, w, dd = frame(9); S = -pp; hA = wall(9, S, f, 0.); print('LANE H10 south wall', hA, flush=True)
aA = math.atan2(f.y, f.x); wl = Vector((hA[0].x, hA[0].y, 0))
trel = wl + S * .62 + f * .75; LT = 4.0      # 瓜棚靠著南牆
Mt = Matrix.Translation((trel.x, trel.y, ground_z(trel.x, trel.y))) @ Matrix.Rotation(aA - math.pi / 2, 4, 'Z') @ Matrix.Diagonal((.75, 1, .98, 1)) @ Matrix.Translation((10.1, 0, 0))
for k in ('Trellis', 'Twine', 'Vines'): o = bpy.data.objects.new('ZONE_LANE_T_' + k, VG['ZN04_' + k].data); sc.collection.objects.link(o); o.matrix_world = Mt @ Matrix.Diagonal((1, LT / 9.3, 1, 1))
for k in ('SquashLeaves', 'Luffa'):
    me = copy_isl(VG['ZN04_' + k], -12, -8, -LT / 2, LT / 2)
    if me: o = bpy.data.objects.new('ZONE_LANE_T_' + k, me); sc.collection.objects.link(o); o.matrix_world = Mt
veg('A', ('Bed_07', 'Bed_08'), ('BokChoy', 'Scallion', 'SweetPotato', 'SweetPotatoStems'), 5.85, 9.2, 4.6, wl + S * 2.05 + f * .55, aA, .56)
veg('B', ('Bed_03', 'Bed_04'), ('BokChoy', 'Scallion', 'SweetPotato', 'SweetPotatoStems'), -5.85, -2.45, 3.0, Vector((25.3, -43.6, 0)), math.radians(18), .58)
# ---------- 矮籬、石頭邊 ----------
FN = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('ZONE_YardFence_H10_QP04a_Straight')]; FN = list({o.data.name: o for o in FN}.values()); fl = 1.9; nf = 0
def fence(a, b):
    global nf
    a, b = Vector((*a, 0)), Vector((*b, 0)); k = max(1, round((b - a).length / fl)); d = (b - a) / k
    for i in range(k):
        q = a + d * (i + .5); src = FN[nf % len(FN)]; bx = [v[0] for v in src.bound_box]; cx, ln = (max(bx) + min(bx)) / 2, max(bx) - min(bx); o = bpy.data.objects.new('ZONE_LANE_Fence_%02d' % nf, src.data); sc.collection.objects.link(o); nf += 1
        o.matrix_world = Matrix.Translation((q.x, q.y, ground_z(q.x, q.y) - .02)) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, 'Z') @ Matrix.Diagonal((d.length / ln, 1, .9, 1)) @ Matrix.Translation((-cx, 0, 0))
fence((32.9, -59.7), (33.5, -57.9)); fence((23.7, -42.6), (26.2, -42.0)); fence((26.2, -42.0), (27.2, -44.6))
BD = [me for me in bpy.data.meshes if me.name.startswith('ISL_BoulderProto')]; nr = 0
def edge(a, b, s0=.13, s1=.26):
    global nr
    a, b = Vector((*a, 0)), Vector((*b, 0)); t = 0.; L0 = (b - a).length; d = (b - a) / L0
    while t < L0:
        s = L_.uniform(s0, s1); q = a + d * (t + s) + Vector((-d.y, d.x, 0)) * L_.uniform(-.06, .06); o = bpy.data.objects.new('ZONE_LANE_Stone_%03d' % nr, L_.choice(BD)); sc.collection.objects.link(o); nr += 1
        o.scale = (s, s * L_.uniform(.75, 1), s * L_.uniform(.7, .95)); o.rotation_euler = (L_.uniform(-.25, .25), L_.uniform(-.25, .25), L_.uniform(0, 6.28)); o.location = (q.x, q.y, ground_z(q.x, q.y) + s * .25); t += s * 1.75
edge((29.0, -60.95), (33.1, -60.0)); edge((33.1, -60.0), (33.75, -57.9)); edge((26.45, -41.9), (27.45, -44.6)); edge((23.7, -42.35), (26.45, -41.8))
# ---------- 菜園裡的草清掉 ----------
def inp(x, y): return any(abs((Vector((x, y, 0)) - c_).dot(u_)) < a_ and abs((Vector((x, y, 0)) - c_).dot(Vector((-u_.y, u_.x, 0)))) < b_ for c_, u_, a_, b_ in PLOT)
for nm in ('V_Ground2', 'V_GroundCover', 'V_Ground2_E', 'V_GroundCover_E'):
    o = bpy.data.objects.get(nm)
    if o: bm = bmesh.new(); bm.from_mesh(o.data); kl = [v for v in bm.verts if 20 < v.co.x < 36 and -63 < v.co.y < -40 and inp(v.co.x, v.co.y)]; bmesh.ops.delete(bm, geom=kl, context='VERTS'); bm.to_mesh(o.data); bm.free(); print('LANE grass', nm, len(kl), flush=True)
# ---------- 屋後的樹和竹 ----------
FR = [o for o in bpy.data.objects if o.name.startswith('FOREST_') and o.type == 'EMPTY' and len(o.children) == 2]; KD = list({o.children[0].data.name: o for o in FR}.values())
def tree(src, x, y, s, nm): c_ = dup_tree(src); c_.name = nm; c_.location = (x, y, ground_z(x, y) - .05); c_.scale = (s,) * 3; c_.rotation_euler.z = L_.uniform(0, 6.28)
for i, (x, y, s) in enumerate(((16.4, -51.6, .78), (49.4, -40.6, .80), (50.6, -78.4, .62))): tree(KD[i % len(KD)], x, y, s, 'ZONE_LANE_Tree_%d' % i)
tree(bpy.data.objects['ZONE_EAST_Pomelo_00'], 36.0, -42.9, .74, 'ZONE_LANE_Pomelo')
cu = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('Bamboo_Clump') and '_Culms' in o.name); bl = bpy.data.objects[cu.name.replace('_Culms', '_Leaves')]; bb = [cu.matrix_world @ Vector(q) for q in cu.bound_box]; rf = Vector((sum(b.x for b in bb) / 8, sum(b.y for b in bb) / 8, min(b.z for b in bb)))
for x, y, s in ((42.4, -69.2, .82), (46.6, -69.9, .70), (46.2, -42.4, .85)):
    T_ = Matrix.Translation((x, y, ground_z(x, y) - .03)) @ Matrix.Rotation(L_.uniform(0, 6.28), 4, 'Z') @ Matrix.Scale(s, 4) @ Matrix.Translation(-rf)
    for o in (cu, bl): q = o.copy(); q.parent = None; sc.collection.objects.link(q); q.matrix_world = T_ @ o.matrix_world; q.name = 'ZONE_LANE_Bam_' + o.name
# ---------- 爬牆藤 ----------
VA = next(o for o in bpy.data.objects if o.name.startswith('ZONE_LIFE_02_QB02a')); VD = next(o for o in bpy.data.objects if o.name.startswith('ZONE_LIFE_07_QB02d')); nv = 0
for src, hi, dk, lat, s in ((VA, 9, 'S', -2.35, 1.0), (VA, 11, 'E', 2.6, .9), (VD, 8, 'E', -2.3, .9), (VA, 10, 'S', 1.2, .95)):
    c, f, pp, w, dd = frame(hi); d, sd = {'E': (f, pp), 'S': (-pp, f), 'N': (pp, f)}[dk]; h = wall(hi, d, sd, lat)
    if not h: continue
    r = dup_tree(src); r.name = 'ZONE_LANE_Vine_%d' % nv; nv += 1; r.location = (h[0].x + h[1].x * .01, h[0].y + h[1].y * .01, ground_z(h[0].x, h[0].y)); r.rotation_euler = (0, 0, math.atan2(h[1].x, -h[1].y)); r.scale = (s * (-1 if nv % 2 else 1), 1, s)
# ---------- 牆腳、路邊的野草和小花 ----------
PR = sorted(bpy.data.collections['VG_Protos'].objects, key=lambda o: o.name); WD = [PR[i] for i in (6, 7, 8, 9, 10, 11, 12, 13, 19, 20, 21)]
with bpy.data.libraries.load(ZD + 'ZN10_Flowers_v002.blend', link=False) as (s_, d_): d_.objects = [q for q in s_.objects if q.startswith('QP01') and '_S' in q]
FL = {}
for o in d_.objects:
    if o is not None and o.type == 'MESH' and o.parent: FL.setdefault(o.parent.name.split('.')[0], []).append((o.data, o.matrix_basis.copy()))
CN = []; np_ = 0; KS = sorted(FL)
def foot(p, n_):
    global np_
    q = p + n_ * L_.uniform(.10, .42); v_ = noise.noise(Vector((q.x * .55, q.y * .55, 4)))
    if L_.random() > .5 + v_ * 1.2 or inp(q.x, q.y): return
    gz = ground_z(q.x, q.y); h = sc.ray_cast(dg, Vector((q.x, q.y, gz + 1.0)), Vector((0, 0, -1)), distance=2)
    if not h[0] or h[1].z - gz > .22 or (h[4].name.startswith(('V_RoadSurface', 'V_Plaza')) and (q - p).length > .3) or any(k in h[4].name for k in ('Step', 'Door', 'Stone')): return
    if any((q.x - a) ** 2 + (q.y - b) ** 2 < .05 for a, b in CN): return
    CN.append((q.x, q.y)); Mx = Matrix.Translation((q.x, q.y, max(gz, h[1].z - .08) - .01)) @ Matrix.Rotation(L_.uniform(0, 6.28), 4, 'Z')
    if L_.random() < .13 + max(0, v_) * .3: k = KS[int((noise.noise(Vector((q.x * .2, q.y * .2, 9))) * .5 + .5) * len(KS)) % len(KS)]; s = L_.uniform(.6, .95); ms = FL[k]
    else: o_ = L_.choice(WD); s = L_.uniform(.9, 1.6); ms = [(o_.data, Matrix.Identity(4))]
    for me, mw in ms: o = bpy.data.objects.new('ZONE_LANE_Foot_%04d' % np_, me); sc.collection.objects.link(o); o.matrix_world = Mx @ Matrix.Scale(s, 4) @ mw; np_ += 1
for hi in range(7, 13):
    c, f, pp, w, dd = frame(hi)
    for d, sd in ((f, pp), (-f, pp), (pp, f), (-pp, f)):
        t = -6.5
        while t < 6.5:
            t += .17
            if d is f and abs(t) < 1.2: continue
            p = c + d * 8 + sd * t; p.z = ground_z(p.x, p.y) + .3; h = cast(p, -d)
            if h and ISH(h[2]) and h[1].length > .6: foot(Vector((h[0].x, h[0].y, 0)), h[1].normalized())
RDL = [(23, -35), (25.5, -39), (28, -43.5), (31, -47.5), (33.6, -52), (34.6, -57), (36, -61), (34.6, -66), (31.5, -70)]      # 從路中間往兩邊找牆
for (ax, ay), (bx, by) in zip(RDL, RDL[1:]):
    a, b = Vector((ax, ay, 0)), Vector((bx, by, 0)); L0 = (b - a).length; d = (b - a) / L0; t = 0
    while t < L0:
        t += .16
        for sg in (1, -1):
            n_ = Vector((-d.y, d.x, 0)) * sg; p = a + d * t; p.z = ground_z(p.x, p.y) + .22; h = cast(p, n_, 8)
            if h and ISH(h[2]) and h[1].length > .6: foot(Vector((h[0].x, h[0].y, 0)), h[1].normalized())
print('LANE foot plants', len(CN), 'vines', nv, 'fence', nf, 'stones', nr, 'DONE', flush=True)
