# 12/18 照設計圖修結構：K3 橋頭（燈柱、石板路）、X3 曬稻架、A1 花圃石邊與大樹、T1 木樁石草與竹簍。village_zones.py 的 detail2 旗標，從 l39 接著做
import random as _r2
_w = open(ZD + 'lawns.py', encoding='utf-8').read()
exec(compile(_w[:_w.index("# 木芙蓉、柚子、樹、竹")].replace('-100 < y0 < 40', '-160 < y0 < 40'), 'lawn_defs', 'exec')); R2 = _r2.Random(1220)
from mathutils.bvhtree import BVHTree as _BT
_rs = bpy.data.objects['V_RoadSurface']; _rm = _rs.matrix_world.copy(); _rb = _BT.FromPolygons([_rm @ v.co for v in _rs.data.vertices], [tuple(q.vertices) for q in _rs.data.polygons]); print('D2 road bvh', len(_rs.data.polygons), flush=True)
def surf(x, y):      # 路面比 Ground 高 5–10 cm，東西要放在路面上；BVH 只建一次
    g = ground_z(x, y); h_ = _rb.ray_cast(Vector((x, y, g + 1.5)), Vector((0, 0, -1)), 1.7)
    return max(g, h_[0].z) if h_[0] else g
PR_ = sorted(bpy.data.collections['VG_Protos'].objects, key=lambda o: o.name); TF = [PR_[i] for i in (6, 8, 9, 11, 12, 13, 19, 21)]
def tuft(x, y, s, nm): o = bpy.data.objects.new(nm, R2.choice(TF).data); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation((x, y, surf(x, y) - .02)) @ Matrix.Rotation(R2.uniform(0, 6.28), 4, 'Z') @ Matrix.Scale(s, 4)
def rock(x, y, s, nm, dz=0): o = bpy.data.objects.new(nm, R2.choice(BD)); sc.collection.objects.link(o); o.scale = (s, s * R2.uniform(.72, 1), s * R2.uniform(.6, .9)); o.rotation_euler = (R2.uniform(-.2, .2), R2.uniform(-.2, .2), R2.uniform(0, 6.28)); o.location = (x, y, surf(x, y) + s * .12 + dz); return o
def finish(bm, nm, mat, uv=1.0):       # 世界座標做好的石頭：補 UV、材質、平滑
    me = bpy.data.meshes.new(nm); ul = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        f.smooth = True; n = f.normal
        for l in f.loops: c = l.vert.co; l[ul].uv = ((c.x, c.y) if abs(n.z) > .6 else (c.y, c.z) if abs(n.x) > abs(n.y) else (c.x, c.z)); l[ul].uv *= uv
    bm.to_mesh(me); bm.free(); me.materials.append(mat); me.set_sharp_from_angle(angle=.7); o = bpy.data.objects.new(nm, me); sc.collection.objects.link(o); print('D2', nm, len(me.polygons), mat.name, flush=True); return o
# ---- K3 橋頭
brd = bpy.data.objects['BR01_Deck']; mdk = brd.data.materials[0]; print('D2 deck mat', mdk.name, [n.type for n in mdk.node_tree.nodes][:14], [u.name for u in brd.data.uv_layers], [a.name for a in brd.data.attributes], flush=True)
hid = []
for o in bpy.data.objects:      # 橋本身已經有燈柱，拿掉旁邊重複的一盞
    if o.name.startswith('V_Lamp') or o.type == 'LIGHT':
        t = sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8 if o.type == 'MESH' else o.matrix_world.translation
        if (t.xy - Vector((-37.2, -17.0))).length < .62 and not (o.parent and o.parent.name.startswith('BRIDGE')): o.hide_render = True; o.hide_viewport = True; hid.append(o.name)
print('D2 lamp hidden', hid, flush=True)
lm = [o for o in bpy.data.objects if (o.name.startswith('V_Lamp') and o.name.endswith('.002')) or o.name == 'Point.002']      # 站在溪水裡的燈移回岸上
pb = [bpy.data.objects['V_LampPost.002'].matrix_world @ Vector(c) for c in bpy.data.objects['V_LampPost.002'].bound_box]; lx, ly, lz = sum(v.x for v in pb) / 8, sum(v.y for v in pb) / 8, min(v.z for v in pb)
for o in lm: o.matrix_world = Matrix.Translation((-35.5 - lx, 0, surf(-35.5, ly) - .12 - lz)) @ o.matrix_world
print('D2 lamp 002 moved', len(lm), [round(t, 2) for t in (lx, ly, lz)], flush=True)
E0 = Vector((-38.95, -15.65)); AX = Vector((.952, .305)); PX_ = Vector((-.305, .952)); CE = []
for i in range(-1, 17):
    for j in range(-4, 5): CE.append(Vector((i * .60 + (j % 2) * .28 + R2.uniform(-.15, .15), j * .50 + R2.uniform(-.13, .13))))
bmp = bmesh.new(); ns = 0
for a_, c in enumerate(CE):
    w_ = 1.35 + max(0, c.x - 1) * .05; ed = abs(c.y) / w_
    if c.x < .15 or ed > 1.0 or c.x > 9.2 or (c.x > 5.5 and R2.random() < (c.x - 5.5) * .24) or (ed > .75 and R2.random() < .25): continue
    pl = [c + Vector(q) for q in ((-.7, -.7), (.7, -.7), (.7, .7), (-.7, .7))]
    for b_, d in enumerate(CE):      # Voronoi：一塊一塊貼合但每塊不同
        if b_ == a_ or (d - c).length > 1.5: continue
        m_ = (c + d) / 2; n_ = (d - c).normalized(); m_ = m_ - n_ * .018; out = []
        for k in range(len(pl)):
            p, q = pl[k], pl[(k + 1) % len(pl)]; dp, dq = (p - m_).dot(n_), (q - m_).dot(n_)
            if dp <= 0: out.append(p)
            if dp * dq < 0: out.append(p + (q - p) * (dp / (dp - dq)))
        pl = out
        if len(pl) < 3: break
    if len(pl) < 3: continue
    ring = []      # 邊緣細分 + 不規則
    for k in range(len(pl)):
        p, q = pl[k], pl[(k + 1) % len(pl)]; n_ = max(1, int((q - p).length / .07))
        for t in range(n_): v = p.lerp(q, t / n_); v = v + (c - v) * (.02 + .05 * max(0, noise.noise(Vector((v.x * 7, v.y * 7, a_))))); ring.append(v)
    cw = E0 + AX * c.x + PX_ * c.y; z0 = surf(cw.x, cw.y) + R2.uniform(.012, .035); tx, ty = R2.uniform(-.02, .02), R2.uniform(-.02, .02); lay = []
    for s_, z_ in ((1, -.09), (1, -.012), (.965, 0), (.72, .004), (.40, .005)):
        row = []
        for v in ring:
            u = c + (v - c) * s_; g = E0 + AX * u.x + PX_ * u.y; row.append(bmp.verts.new((g.x, g.y, z0 + z_ + (u - c).x * tx + (u - c).y * ty + (noise.noise(Vector((g.x * 5, g.y * 5, 2))) * .010 if s_ < 1 else 0))))
        lay.append(row)
    for r0, r1 in zip(lay, lay[1:]):
        for k in range(len(ring)): k2 = (k + 1) % len(ring); bmp.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
    cc = bmp.verts.new((cw.x, cw.y, z0 + .006))
    for k in range(len(ring)): bmp.faces.new((lay[-1][k], lay[-1][(k + 1) % len(ring)], cc))
    ns += 1
bmp.normal_update(); finish(bmp, 'ZONE_D2_BridgePave', bpy.data.materials['PZ_Flag2']); print('D2 paving slabs', ns, flush=True)
for o in bpy.data.objects:      # 石板上的草和花收掉
    if o.name.startswith(('ZONE_VERGE', 'ZONE_BANK', 'ZONE_LAWN_Pl')) and not o.hide_render:
        q = o.matrix_world.translation.xy - E0; a, b = q.dot(AX), q.dot(PX_)
        if -.2 < a < 8.5 and abs(b) < 1.55: o.hide_render = True
for k in range(46):
    a = R2.uniform(.2, 8.8); b = R2.choice((-1, 1)) * (1.5 + a * .05 + R2.uniform(0, .5)); p = E0 + AX * a + PX_ * b
    if 2.0 < a < 3.4: continue      # 石獅子
    (rock(p.x, p.y, R2.uniform(.10, .26), 'ZONE_D2_BrRock_%02d' % k) if R2.random() < .36 else tuft(p.x, p.y, R2.uniform(.8, 1.5), 'ZONE_D2_BrTuft_%02d' % k))
# ---- K1 擋在大樹前的竹叢移到旁邊
gb = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent and o.parent.name == 'V_Bamboo48_0']; rt = bpy.data.objects['V_Bamboo48_0']
bb = [gb[0].matrix_world @ Vector(c) for c in gb[0].bound_box]; gx, gy = sum(v.x for v in bb) / 8, sum(v.y for v in bb) / 8; q = spot(-31.5, -10.5, 1.0, 4.5, .9); print('D2 bamboo48', [round(t, 1) for t in (gx, gy)], '->', q, flush=True)
if q: rt.matrix_world = Matrix.Translation((q[0] - gx, q[1] - gy, ground_z(*q) - ground_z(gx, gy))) @ rt.matrix_world
# ---- X3 曬稻架移開涼亭前面
rk = [o for o in bpy.data.objects if o.name.startswith('ZONE_FIELD_QF02b_6')]
for o in rk:
    if o.parent is None: p = o.matrix_world.translation; nx, ny = 17.6, -148.6; b = [o.matrix_world @ Vector(c) for c in o.bound_box]; cx, cy = sum(v.x for v in b) / 8, sum(v.y for v in b) / 8; dz = surf(nx, ny) - surf(cx, cy); o.matrix_world = Matrix.Translation((nx - cx, ny - cy, dz)) @ o.matrix_world; print('D2 rack', o.name, round(dz, 2), flush=True)
# ---- A1 花圃：一塊一塊石頭砌的邊；大樹移到旁邊
mst = bpy.data.materials['V_BankStone']; bms = bmesh.new(); nb = 0
def block(c, l, d, h, ang):
    global nb
    t = bmesh.new(); bmesh.ops.create_cube(t, size=1); bmesh.ops.subdivide_edges(t, edges=t.edges[:], cuts=3, use_grid_fill=True); sd = R2.uniform(0, 99)
    M_ = Matrix.Translation(c) @ Matrix.Rotation(ang + R2.uniform(-.05, .05), 4, 'Z') @ Matrix.Rotation(R2.uniform(-.04, .04), 4, 'X')
    for v in t.verts:
        q = v.co * 2; e = max(0, abs(q.x) + abs(q.y) + abs(q.z) - 2.0); q = q * (1 - .085 * e) / 2; q = Vector((q.x * l, q.y * d, q.z * h)); q += noise.noise_vector(q * 9 + Vector((sd, 0, 0))) * .014; v.co = M_ @ q
    me = bpy.data.meshes.new('t'); t.to_mesh(me); t.free(); bms.from_mesh(me); bpy.data.meshes.remove(me); nb += 1
for nm in ('V_HerbBed', 'V_HerbBed.001', 'V_HerbBed.002'):
    o = bpy.data.objects[nm]; b = [o.matrix_world @ Vector(c) for c in o.bound_box]; x0, x1, y0, y1, zt = min(v.x for v in b), max(v.x for v in b), min(v.y for v in b), max(v.y for v in b), max(v.z for v in b); print('D2 bed', nm, [round(t, 2) for t in (x0, x1, y0, y1, zt)], flush=True)
    for side in range(4):
        p, q = [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))][side]; p, q = Vector(p), Vector(q); L0 = (q - p).length; dr = (q - p) / L0; t = -.06
        while t < L0:
            l = min(R2.uniform(.24, .46), L0 + .08 - t); c = p + dr * (t + l / 2); h = R2.uniform(.20, .27); g = surf(c.x, c.y); block(Vector((c.x, c.y, max(g, zt - .25) + h / 2 - .05 + R2.uniform(-.01, .015))), l * .965, R2.uniform(.15, .20), h + .08, math.atan2(dr.y, dr.x)); t += l
            if R2.random() < .20 and side in (0, 1): tuft(c.x + R2.uniform(-.1, .1), c.y + (-.16 if side == 0 else 0), R2.uniform(.5, .9), 'ZONE_D2_BedTuft')
bms.normal_update(); finish(bms, 'ZONE_D2_BedStones', mst); print('D2 bed stones', nb, flush=True)
tr = [o for o in bpy.data.objects if o.name.startswith('ZONE_LAWN_Tree_08')]; tw = next(o for o in bpy.data.objects if o.name.startswith('FOREST_X259_W.002')); c0 = sum((tw.matrix_world @ Vector(c) for c in tw.bound_box), Vector()) / 8; nx, ny = -5.6, -71.4
for o in tr:
    if o.parent is None: o.matrix_world = Matrix.Translation((nx - c0.x, ny - c0.y, surf(nx, ny) - surf(c0.x, c0.y))) @ o.matrix_world; print('D2 tree', o.name, 'clear', clear(nx, ny, .8), 'road', round(kdr.find((nx, ny, 0))[2], 2), flush=True)
# ---- T1 練武場：木樁底下石頭和草、圍籬外石塊、棚下竹簍
np_ = 0
for o in list(bpy.data.objects):
    if o.hide_render or o.type != 'MESH': continue
    if o.name.startswith(('V_TrainPost', 'V_YardPost')):
        b = [o.matrix_world @ Vector(c) for c in o.bound_box]; cx, cy = sum(v.x for v in b) / 8, sum(v.y for v in b) / 8; tp = o.name.startswith('V_TrainPost')
        for k in range(R2.randint(7, 10) if tp else R2.randint(1, 3)):
            a = k / 8 * 6.28 + R2.uniform(-.3, .3) if tp else R2.uniform(0, 6.28); d = R2.uniform(.23, .33); rock(cx + math.cos(a) * d, cy + math.sin(a) * d, R2.uniform(.09, .17), 'ZONE_D2_PostRock_%03d' % np_); np_ += 1
        for k in range(4 if tp else 2): a = R2.uniform(0, 6.28); d = R2.uniform(.28, .42); tuft(cx + math.cos(a) * d, cy + math.sin(a) * d, R2.uniform(.45, .85), 'ZONE_D2_PostTuft')
BK = {}
for o in bpy.data.objects:
    if o.type == 'MESH' and any(k in o.name for k in ('Basket', 'basket')) and 'Detail' not in o.name and not o.hide_render and len(o.data.polygons) > 300:
        b = [Vector(c) for c in o.bound_box]; z = [o.matrix_world.to_scale()[i] for i in range(3)]; dm = [(max(v[i] for v in b) - min(v[i] for v in b)) * z[i] for i in range(3)]
        if .28 < dm[2] < .9 and .25 < dm[0] < .9 and o.data.name not in BK: BK[o.data.name] = (o, dm)
print('D2 baskets', [(k, [round(t, 2) for t in v[1]], len(v[0].data.polygons)) for k, v in list(BK.items())[:14]], flush=True); bk = [v[0] for v in BK.values()]
if bk:
    for k, (x, y) in enumerate(((47.9, 11.0), (48.5, 11.15), (48.2, 10.45), (51.0, 11.0), (51.6, 11.1), (53.4, 10.6), (53.1, 11.1), (47.75, 8.6))):
        s = bk[k % len(bk)]; b = [s.matrix_world @ Vector(c) for c in s.bound_box]; c = sum(b, Vector()) / 8; o = bpy.data.objects.new('ZONE_D2_Basket_%d' % k, s.data); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation((x, y, surf(x, y) - .01)) @ Matrix.Rotation(R2.uniform(0, 6.28), 4, 'Z') @ Matrix.Scale(R2.uniform(.9, 1.2), 4) @ Matrix.Translation((-c.x, -c.y, -min(v.z for v in b))) @ s.matrix_world
print('D2 post rocks', np_, 'DONE', flush=True)
