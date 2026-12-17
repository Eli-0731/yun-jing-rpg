# 12/18 N1 入村路、T2 練武場外側、X2 村外大路：石板、柴堆、路緣石、大石頭、花叢、灌木；煙改成連續的。village_zones.py 的 road3 旗標，從 l46 接著做
import random as _r4
_w = open(ZD + 'lawns.py', encoding='utf-8').read(); _d = _w[_w.index('def lib(path'):_w.index('kd = lambda')]; _w = _w[:_w.index("# 木芙蓉、柚子、樹、竹")]
exec(compile(_w.replace('-60 < x0 < 62', '-60 < x0 < 80').replace('-100 < y0 < 40', '-200 < y0 < 80'), 'lawn_defs', 'exec')); exec(compile(_d, 'lib_def', 'exec')); npz = 12000; kd = lambda w: [k for k in F_ if w in k]
R4 = _r4.Random(1222); PR_ = sorted(bpy.data.collections['VG_Protos'].objects, key=lambda o: o.name); TF = [PR_[i] for i in (6, 8, 9, 11, 12, 13, 19, 21)]
from mathutils.bvhtree import BVHTree as _BT
_rm = RS.matrix_world.copy(); _rb = _BT.FromPolygons([_rm @ v.co for v in RS.data.vertices], [tuple(q.vertices) for q in RS.data.polygons])
def surf(x, y): g = ground_z(x, y); h_ = _rb.ray_cast(Vector((x, y, g + 1.5)), Vector((0, 0, -1)), 1.7); return max(g, h_[0].z) if h_[0] else g
def onroad(x, y): return _rb.ray_cast(Vector((x, y, ground_z(x, y) + 1.5)), Vector((0, 0, -1)), 1.7)[0] is not None
def blocked(x, y, r): return any(a - r < x < b + r and c - r < y < d + r for a, b, c, d, _ in BX)
def edges(y, x0):      # 路在這個 y 的左右邊
    if not onroad(x0, y): return None
    a = b = x0
    while onroad(a - .1, y) and x0 - a < 8: a -= .1
    while onroad(b + .1, y) and b - x0 < 8: b += .1
    return a, b
def tuft(x, y, s): o = bpy.data.objects.new('ZONE_R3_Tuft', R4.choice(TF).data); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation((x, y, surf(x, y) - .03)) @ Matrix.Rotation(R4.uniform(0, 6.28), 4, 'Z') @ Matrix.Scale(s, 4)
BP = sorted({q.data for q in bpy.data.objects if q.name.startswith('ZONE_ISL_Rock')}, key=lambda d: d.name); BM_ = bpy.data.materials['CREEK_Boulder']; DM = {d: max((max(v.co[i] for v in d.vertices) - min(v.co[i] for v in d.vertices)) for i in range(3)) for d in BP}; RK = []
def brock(x, y, w):
    if blocked(x, y, w * .4) or any(math.hypot(x - a, y - b) < (w + c) * .4 for a, b, c in RK): return
    d = R4.choice(BP); q = bpy.data.objects.new('ZONE_R3_Rock_%03d' % len(RK), d); sc.collection.objects.link(q); q.material_slots[0].link = 'OBJECT'; q.material_slots[0].material = BM_; s = w / DM[d]
    q.matrix_world = Matrix.Translation((x, y, surf(x, y) + w * R4.uniform(.06, .15))) @ Matrix.Rotation(R4.uniform(0, 6.28), 4, 'Z') @ Matrix.Rotation(R4.gauss(0, .14), 4, 'X') @ Matrix.Diagonal((s, s, s * R4.uniform(.8, 1.05), 1)); RK.append((x, y, w))
SH = {}
for q in bpy.data.objects:
    if q.type == 'MESH' and re.match(r'(SH01|SH02|UG03|UG05)\w*_Body_LOD0', q.name) and not q.hide_render: SH.setdefault(q.data.name, q)
SH = list(SH.values())
def shrub(x, y, k=1.0):
    if blocked(x, y, .3) or onroad(x, y): return
    s = R4.choice(SH); o = bpy.data.objects.new('ZONE_R3_Shrub', s.data); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation((x, y, ground_z(x, y) - .04)) @ Matrix.Rotation(R4.uniform(0, 6.28), 4, 'Z') @ Matrix.Diagonal((*(s.matrix_world.to_scale() * R4.uniform(.8, 1.15) * k), 1))
def drift(x, y, r, n, w):
    for _ in range(n):
        a, q = R4.uniform(0, 6.28), r * abs(R4.gauss(0, .5)); px, py = x + math.cos(a) * q, y + math.sin(a) * q * 1.4
        if not onroad(px, py) and not blocked(px, py, .12): put(F_, R4.choice(kd(w)), px, py, R4.uniform(.7, 1.15))
def verge(y0, y1, x0, st=1.0):      # 路緣：石頭、草、零星花
    y = y0; n = 0
    while y < y1:
        y += R4.uniform(.16, .42) / st; e = edges(y, x0)
        if not e: continue
        for s_, x in ((-1, e[0]), (1, e[1])):
            if noise.noise(Vector((s_ * 7, y * .28, 5))) < -.18: continue
            if R4.random() < .42: brock(x + s_ * R4.uniform(.05, .4), y, R4.choice((.22, .28, .35, .45, .6)) * R4.uniform(.85, 1.15)); n += 1
            for _ in range(2): px = x + s_ * R4.uniform(.05, 1.1); blocked(px, y, .08) or tuft(px, y + R4.uniform(-.2, .2), R4.uniform(.8, 1.7))
            if R4.random() < .16: px = x + s_ * R4.uniform(.25, 1.0); blocked(px, y, .12) or put(F_, R4.choice(kd(R4.choice(('Ball', 'Yellow', 'Purple')))), px, y, R4.uniform(.6, .95))
    print('R3 verge', y0, y1, n, flush=True)
# ---- N1 石板：一片一片，留著土路
def paving(nm, x0, y0, y1, hw, thr):
    CE = []; ny = int((y1 - y0) / .52)
    for i in range(ny):
        for j in range(-6, 7): CE.append(Vector((x0 + j * .62 + (i % 2) * .3 + R4.uniform(-.16, .16), y0 + i * .52 + R4.uniform(-.14, .14))))
    kt = KDTree(len(CE)); [kt.insert((c.x, c.y, 0), i) for i, c in enumerate(CE)]; kt.balance(); bm = bmesh.new(); ul = bm.loops.layers.uv.new('UVMap'); ns = 0
    for a_, c in enumerate(CE):
        e = edges(c.y, x0)
        if not e or not e[0] + .35 < c.x < e[1] - .35 or noise.noise(Vector((c.x * .42, c.y * .22, 13))) < thr + abs(c.x - (e[0] + e[1]) / 2) * .10: continue
        pl = [c + Vector(q) for q in ((-.7, -.7), (.7, -.7), (.7, .7), (-.7, .7))]
        for co, b_, ds in kt.find_range((c.x, c.y, 0), 1.5):
            if b_ == a_: continue
            d = CE[b_]; n_ = (d - c).normalized(); m_ = (c + d) / 2 - n_ * .022; out = []
            for k in range(len(pl)):
                p, q = pl[k], pl[(k + 1) % len(pl)]; dp, dq = (p - m_).dot(n_), (q - m_).dot(n_)
                if dp <= 0: out.append(p)
                if dp * dq < 0: out.append(p + (q - p) * (dp / (dp - dq)))
            pl = out
            if len(pl) < 3: break
        if len(pl) < 3: continue
        ring = []
        for k in range(len(pl)):
            p, q = pl[k], pl[(k + 1) % len(pl)]; n_ = max(1, int((q - p).length / .08))
            for t in range(n_): v = p.lerp(q, t / n_); ring.append(v + (c - v) * (.03 + .08 * max(0, noise.noise(Vector((v.x * 6, v.y * 6, a_))))))
        z0 = surf(c.x, c.y) + R4.uniform(.004, .026); tx, ty = R4.uniform(-.02, .02), R4.uniform(-.02, .02); lay = []
        for s_, z_ in ((1, -.08), (1, -.012), (.96, 0), (.65, .004)): lay.append([bm.verts.new(((u := c + (v - c) * s_).x, u.y, z0 + z_ + (u.x - c.x) * tx + (u.y - c.y) * ty + (noise.noise(Vector((u.x * 5, u.y * 5, 2))) * .009 if s_ < 1 else 0))) for v in ring])
        for r0, r1 in zip(lay, lay[1:]):
            for k in range(len(ring)): k2 = (k + 1) % len(ring); bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
        cc = bm.verts.new((c.x, c.y, z0 + .005))
        for k in range(len(ring)): bm.faces.new((lay[-1][k], lay[-1][(k + 1) % len(ring)], cc))
        ns += 1
    for f in bm.faces:
        f.smooth = True
        for l in f.loops: l[ul].uv = l.vert.co.xy
    bm.normal_update(); me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free(); me.materials.append(bpy.data.materials['PZ_Flag2']); me.set_sharp_from_angle(angle=.7); sc.collection.objects.link(bpy.data.objects.new(nm, me)); print('R3 paving', ns, flush=True)
xc = next((x for x in (4.5, 4, 5, 3.5, 5.5, 3, 6) if edges(56, x) and edges(40, x)), 4.5); print('R3 road', xc, [(y, [round(t, 1) for t in (edges(y, xc) or (0, 0))]) for y in (28, 36, 44, 52, 58, 62)], flush=True)
paving('ZONE_R3_Pave', xc, 26, 61, 3, -.06); verge(25, 62, xc, 1.2)
# ---- N1 柴堆：圓木一根根疊，上面蓋木板
lg = bpy.data.meshes['MS02_food_Log']; lb = [max(v.co[i] for v in lg.vertices) - min(v.co[i] for v in lg.vertices) for i in range(3)]; lm = Vector([(max(v.co[i] for v in lg.vertices) + min(v.co[i] for v in lg.vertices)) / 2 for i in range(3)]); la = max(range(3), key=lambda i: lb[i]); print('R3 log', [round(t, 2) for t in lb], la, flush=True)
def pile(x, y, ang, n=9, rows=6):
    z0 = surf(x, y); T = Matrix.Translation((x, y, z0)) @ Matrix.Rotation(ang, 4, 'Z'); al = Matrix.Identity(4) if la == 0 else Matrix.Rotation(-math.pi / 2, 4, 'Z') if la == 1 else Matrix.Rotation(math.pi / 2, 4, 'Y'); k_ = 0
    for r in range(rows):
        for i in range(n - (r % 2)):
            dm = R4.uniform(.135, .175); o = bpy.data.objects.new('ZONE_R3_Log', lg); sc.collection.objects.link(o); th = min(lb[(la + 1) % 3], lb[(la + 2) % 3]); ax = [dm / th] * 3; ax[la] = R4.uniform(.60, .68) / lb[la]
            o.matrix_world = T @ Matrix.Translation((R4.uniform(-.04, .04), (i - (n - 1) / 2 + (r % 2) * .5) * .165, .10 + r * .145)) @ Matrix.Rotation(R4.uniform(-.06, .06), 4, 'Z') @ al @ Matrix.Rotation(R4.uniform(0, 6.28), 4, 'XYZ'[la]) @ Matrix.Diagonal((*ax, 1)) @ Matrix.Translation(-lm); k_ += 1
    mw = bpy.data.objects['BR01_LampPost'].data.materials[0]; W_ = n * .165 + .14
    def bar(c, d, nm, tilt=0): bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=d, verts=bm.verts); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.01, segments=2, affect='EDGES'); me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free(); me.materials.append(mw); o = bpy.data.objects.new(nm, me); sc.collection.objects.link(o); o.matrix_world = T @ Matrix.Translation(c) @ Matrix.Rotation(tilt, 4, 'Y')
    for sx in (-.36, .36):
        for sy in (-1, 1): bar((sx, sy * W_ / 2, .58 + sx * .2), (.07, .07, 1.2 + sx * .4), 'ZONE_R3_PilePost')
    for i in range(int(W_ / .17) + 2): bar((0, (i - (int(W_ / .17) + 1) / 2) * .175, 1.20 + R4.uniform(-.008, .008)), (1.12 + R4.uniform(-.05, .05), .165, .028), 'ZONE_R3_PileRoof', -.2)
    BX.append((x - .9, x + .9, y - .9, y + .9, 'pile')); print('R3 pile', k_, round(x, 1), round(y, 1), flush=True)
def freespot(x, y, r, reach=3.0):
    for k in range(500):
        q = reach * (k / 500) ** .5; a = k * 2.4; px, py = x + math.cos(a) * q, y + math.sin(a) * q
        if not blocked(px, py, r) and not any(onroad(px + math.cos(t) * r, py + math.sin(t) * r) for t in (0, 1.57, 3.14, 4.71)): return px, py
    print('R3 no room', x, y, flush=True)
e = edges(58, xc) or (2, 7); q = freespot(e[0] - 1.0, 58.4, .75)
if q: pile(q[0], q[1], math.pi / 2 if False else 0)
e2 = edges(34, xc) or (2, 7); q2 = freespot(e2[1] + 1.1, 35.0, .75)
if q2: pile(q2[0], q2[1], math.pi, 7, 5)
for y, s_, w in ((57.2, 1, 1.35), (60.4, -1, 1.15), (55.0, 1, .7), (46.5, -1, .8), (37.5, 1, 1.1), (31.0, -1, 1.2), (28.5, 1, .8)):
    e = edges(y, xc)
    if e: brock((e[1] if s_ > 0 else e[0]) + s_ * .75, y, w)
for y, s_, r, n, w in ((58.6, 1, .9, 20, 'Purple'), (56.0, 1, .9, 16, 'Ball'), (60.8, -1, .9, 18, 'Ball'), (56.4, -1, .7, 10, 'Pink'), (41.0, 1, 1.0, 16, 'Pink'), (37.0, -1, 1.1, 18, 'Purple'), (31.5, 1, 1.1, 18, 'Yellow'), (27.5, -1, .9, 14, 'Ball')):
    e = edges(y, xc)
    if e: drift((e[1] if s_ > 0 else e[0]) + s_ * 1.1, y, r, n, w)
for _ in range(34):
    y = R4.uniform(26, 62); e = edges(y, xc); s_ = R4.choice((-1, 1))
    if e: shrub((e[1] if s_ > 0 else e[0]) + s_ * R4.uniform(.9, 2.2), y, .8)
# ---- T2 練武場外側：圍籬外石頭、灌木、花
PO = []
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.startswith('V_YardPost') and not o.hide_render: b = [o.matrix_world @ Vector(c) for c in o.bound_box]; PO.append(Vector((sum(v.x for v in b) / 8, sum(v.y for v in b) / 8)))
CY = sum(PO, Vector((0, 0))) / len(PO); print('R3 yard', [round(t, 1) for t in CY], len(PO), [round(f(p[i] for p in PO), 1) for i in (0, 1) for f in (min, max)], flush=True)
for p in PO:
    d = (p - CY).normalized(); t_ = Vector((-d.y, d.x)); n_ = noise.noise(Vector((p.x * .25, p.y * .25, 2)))
    for _ in range(3):
        q = p + d * R4.uniform(.4, 1.9) + t_ * R4.uniform(-.8, .8)
        if onroad(*q): continue
        if R4.random() < .42 + n_: brock(q.x, q.y, R4.choice((.35, .5, .7, 1.0, 1.4)) * R4.uniform(.85, 1.15))
        elif R4.random() < .5: shrub(q.x, q.y, .85)
    if n_ > -.1: drift(*(p + d * 1.2), .8, 7, ('Purple', 'Pink', 'Ball', 'Yellow')[int((noise.noise(Vector((p.x * .12, p.y * .12, 9))) * .5 + .5) * 3.99)])
# ---- X2 村外大路：路緣、左邊石頭坎、大樹
xs = next((x for x in (0, -1, 1, -2, 2, -3, -4) if edges(-160, x)), 0); print('R3 X2 road', xs, [(y, [round(t, 1) for t in (edges(y, xs) or (0, 0))]) for y in (-176, -168, -160, -150, -140, -125)], flush=True); verge(-177, -112, xs, .9)
for _ in range(90):
    y = R4.uniform(-176, -126); e = edges(y, xs)
    if not e: continue
    n_ = noise.noise(Vector((y * .16, 3, 3)))
    if R4.random() < .55 + n_: brock(e[0] - R4.uniform(.7, 1.7), y, R4.choice((.5, .7, .9, 1.2)) * R4.uniform(.85, 1.15))
    else: shrub(e[0] - R4.uniform(1.0, 3.2), y, 1.0)
for y, s_, n, w in ((-172, -1, 22, 'Ball'), (-166, -1, 20, 'Purple'), (-157, 1, 18, 'Yellow'), (-150, -1, 18, 'Pink'), (-143, 1, 16, 'Ball'), (-134, -1, 16, 'Purple')):
    e = edges(y, xs)
    if e: drift((e[1] if s_ > 0 else e[0]) + s_ * 1.6, y, 1.6, n, w)
tr = next(o for o in bpy.data.objects if o.name.startswith('ZONE_LAWN_Tree_08') and o.parent is None); e = edges(-167, xs) or (-3, 3); q = freespot(e[0] - 3.4, -167.5, .9, 4)
def dup(o, par=None):
    c = o.copy(); sc.collection.objects.link(c); c.parent = par
    for k in o.children: d = dup(k, c); d.matrix_parent_inverse = k.matrix_parent_inverse.copy()
    return c
if q:
    w_ = next(k for k in tr.children_recursive if '_W' in k.name); vb = [w_.matrix_world @ v.co for v in list(w_.data.vertices)[::max(1, len(w_.data.vertices) // 20000)]]; zm = min(v.z for v in vb); lo = [v for v in vb if v.z < zm + .6]; rf = Vector((sum(v.x for v in lo) / len(lo), sum(v.y for v in lo) / len(lo), ground_z(sum(v.x for v in lo) / len(lo), sum(v.y for v in lo) / len(lo))))
    c = dup(tr); c.name = 'ZONE_R3_Tree_X2'; c.matrix_world = Matrix.Translation((q[0], q[1], ground_z(*q))) @ Matrix.Rotation(2.1, 4, 'Z') @ Matrix.Scale(1.18, 4) @ Matrix.Translation(-rf) @ tr.matrix_world; print('R3 tree', [round(t, 1) for t in q], flush=True)
# ---- 煙：濃度是 shader 裡一串球取最大值；相鄰兩顆離太遠就在中間補過渡的球，煙才會連成一條
def follow(n, op): return next((l.to_node for l in n.outputs[0].links if l.to_node.type == 'MATH' and l.to_node.operation == op), None) or next((l.to_node for l in n.outputs['Value'].links if l.to_node.type == 'MATH' and l.to_node.operation == op), None)
def const(n): return next(k for k, q in enumerate(n.inputs[:2]) if not q.is_linked)
for m in list(bpy.data.materials):
    if not m.users or not m.name.startswith(('SM01a_SmokeThin_Vol', 'SM01b_SmokeCooking_Vol')): continue
    N, L = m.node_tree.nodes, m.node_tree.links; SP = []
    for d in [n for n in N if n.type == 'VECT_MATH' and n.operation == 'DISTANCE']:
        dv = follow(d, 'DIVIDE'); sb = follow(dv, 'SUBTRACT') if dv else None
        if not sb: continue
        pw = follow(sb, 'POWER'); ml = follow(pw or sb, 'MULTIPLY')
        if ml and not any(q.is_linked for q in (dv.inputs[const(dv)],)): SP.append((Vector(d.inputs[const(d)].default_value), dv.inputs[const(dv)].default_value, d, dv, sb, pw, ml))
    SP.sort(key=lambda t: t[0].z); print('R3 smoke', m.name, [([round(v, 2) for v in t[0]], round(t[1], 2)) for t in SP][:8], flush=True); add = 0
    last = max((n for n in N if n.type == 'MATH' and n.operation == 'MAXIMUM'), key=lambda n: int(n.name.split('.')[1]) if '.' in n.name else 0); tg = [l.to_socket for l in last.outputs[0].links]; cur = last.outputs[0]
    for A, B_ in zip(SP, SP[1:]):
        g = (B_[0] - A[0]).length; rm = min(A[1], B_[1]); n_ = min(4, int(g / (rm * .42)))
        for k in range(1, n_ + 1):
            t = k / (n_ + 1); src = A; d, dv, sb, ml = [N.new(x.bl_idname) for x in (A[2], A[3], A[4], A[6])]; d.operation = 'DISTANCE'; dv.operation, sb.operation, ml.operation = 'DIVIDE', 'SUBTRACT', 'MULTIPLY'
            cd = const(A[2]); d.inputs[cd].default_value = A[0].lerp(B_[0], t); L.new(A[2].inputs[1 - cd].links[0].from_socket, d.inputs[1 - cd]); dv.inputs[1].default_value = A[1] + (B_[1] - A[1]) * t; L.new(d.outputs['Value'], dv.inputs[0])
            cs = const(A[4]); sb.use_clamp = A[4].use_clamp; sb.inputs[cs].default_value = A[4].inputs[cs].default_value; L.new(dv.outputs[0], sb.inputs[1 - cs]); o_ = sb.outputs[0]
            if A[5]: pw = N.new(A[5].bl_idname); pw.operation = 'POWER'; pw.inputs[1].default_value = A[5].inputs[1].default_value; L.new(o_, pw.inputs[0]); o_ = pw.outputs[0]
            q0, q1 = [x[6].inputs[const(x[6])].default_value if any(not i_.is_linked for i_ in x[6].inputs[:2]) else 1. for x in (A, B_)]; ml.inputs[1].default_value = q0 + (q1 - q0) * t; L.new(o_, ml.inputs[0]); mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L.new(cur, mx.inputs[0]); L.new(ml.outputs[0], mx.inputs[1]); cur = mx.outputs[0]; add += 1
    for q in tg: L.new(cur, q)
    print('R3 smoke added', add, 'of', len(SP), flush=True)
print('R3 rocks', len(RK), 'DONE', flush=True)
