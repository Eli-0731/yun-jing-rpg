# 12/18 K4 水磨坊：換成 QB01（照 K4 做的磨坊＋水輪），石頭基座、落水、小水閘、岸石、草花、藤。village_zones.py 的 mill 旗標，從 l42 接著做
import random as _r3
_w = open(ZD + 'lawns.py', encoding='utf-8').read()
_w = _w[:_w.index("# 木芙蓉、柚子、樹、竹")]; assert '-60 < x0 < 62' in _w and '-100 < y0 < 40' in _w
for h in ('MILLHOUSE', 'WATERWHEEL', 'MILLSTONES'):      # 舊磨坊收起來（不刪）
    r = bpy.data.objects[h]; pv = [r] + list(r.children_recursive)
    for o in pv: o.hide_render = True; o.hide_viewport = True
bpy.context.view_layer.update(); exec(compile(_w.replace('-60 < x0 < 62', '-110 < x0 < 62').replace('-100 < y0 < 40', '-100 < y0 < 120'), 'lawn_defs', 'exec')); BX = [b for b in BX if b[4].split('.')[0] not in ('V_Hills', 'Creek')]
R3 = _r3.Random(1221); PR_ = sorted(bpy.data.collections['VG_Protos'].objects, key=lambda o: o.name); TF = [PR_[i] for i in (6, 8, 9, 11, 12, 13, 19, 21)]; _f = open(ZD + 'lawns.py', encoding='utf-8').read(); exec(compile(_f[_f.index('def lib(path'):_f.index('kd = lambda')], 'lib_def', 'exec')); npz = 8000; kd = lambda w: [k for k in F_ if w in k]
from mathutils.bvhtree import BVHTree as _BT
_cr = bpy.data.objects['Creek'].evaluated_get(bpy.context.evaluated_depsgraph_get()); _cm = _cr.to_mesh(); _cb = _BT.FromPolygons([_cr.matrix_world @ v.co for v in _cm.vertices], [tuple(q.vertices) for q in _cm.polygons]); _cr.to_mesh_clear()
def water(x, y): h = _cb.ray_cast(Vector((x, y, 40)), Vector((0, 0, -1)), 80); return h[0].z if h[0] else -99
def wnear(x, y):      # 水面比溪床窄：岸邊用最近的水面高度
    z = water(x, y)
    if z > -50: return z
    h = _cb.find_nearest(Vector((x, y, ground_z(x, y)))); return h[0].z if h[0] and (h[0].xy - Vector((x, y))).length < 3.2 else -99
wl = water(-71.5, 69.4); Z0 = wl + .35; DROP = .56; H_ = Matrix.Translation((-65.5, 70.7, Z0)) @ Matrix.Rotation(math.radians(-60), 4, 'Z'); print('ML water', round(wl, 2), flush=True)
def bring(p, tag, M):
    T = A1 + 'team-assets/qingxi-mill-vines-b/' + p; b = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=T); n = [o for o in bpy.data.objects if o not in b]; bpy.context.view_layer.update(); kp = []
    for o in n:
        if o.type == 'MESH' and not any(k in o.name for k in ('LOD1', 'LOD2', 'UCX', 'Collision')): kp.append((o, o.matrix_world.copy()))
    rt = bpy.data.objects.new(tag, None); sc.collection.objects.link(rt); rt.matrix_world = M
    for o, mw in kp: o.parent = rt; o.matrix_parent_inverse = Matrix(); o.matrix_local = mw
    for o in n:
        if o not in [k[0] for k in kp]: bpy.data.objects.remove(o, do_unlink=True)
    for im in bpy.data.images:
        if 'QB01' in im.name and im.source == 'FILE' and not im.packed_file and os.path.exists(bpy.path.abspath(im.filepath)): im.pack()
    print('ML', tag, [o.name for o, _ in kp], flush=True); return rt
bring('QB01a_MillHouse/QB01a_MillHouse_v005.fbx', 'QB01_MILL', H_)
WM_ = H_ @ Matrix.Translation((-1.55, -5.35, 1.75 - DROP)) @ Matrix.Rotation(math.radians(-90), 4, 'Z'); bring('QB01b_WaterWheel/QB01b_WaterWheel_v001.fbx', 'QB01_WHEEL', WM_)
# ---- 石頭基座、水閘
mst = bpy.data.materials['V_BankStone']; bms = bmesh.new(); nb = 0
def block(c, l, d, h, ang):
    global nb
    t = bmesh.new(); bmesh.ops.create_cube(t, size=1); bmesh.ops.subdivide_edges(t, edges=t.edges[:], cuts=3, use_grid_fill=True); sd = R3.uniform(0, 99)
    M_ = Matrix.Translation(c) @ Matrix.Rotation(ang + R3.uniform(-.07, .07), 4, 'Z') @ Matrix.Rotation(R3.uniform(-.05, .05), 4, 'X')
    for v in t.verts: q = v.co * 2; e = max(0, abs(q.x) + abs(q.y) + abs(q.z) - 2.0); q = q * (1 - .09 * e) / 2; q = Vector((q.x * l, q.y * d, q.z * h)); q += noise.noise_vector(q * 6 + Vector((sd, 0, 0))) * .03; v.co = M_ @ q
    me = bpy.data.meshes.new('t'); t.to_mesh(me); t.free(); bms.from_mesh(me); bpy.data.meshes.remove(me); nb += 1
def wall(p, q, ztop, thick, low=-.15):      # 沿 p→q 一層一層往下砌到地面或水底
    p, q = Vector(p), Vector(q); L0 = (q - p).length; dr = (q - p) / L0; z = ztop
    while z > ztop - 3:
        h = R3.uniform(.24, .38); t = -R3.uniform(0, .3); any_ = False
        while t < L0:
            l = R3.uniform(.38, .85); c = p + dr * (t + l / 2); t += l
            if ground_z(c.x, c.y) + low < z: block(Vector((c.x, c.y, z - h / 2)), l * .97, thick * R3.uniform(.85, 1.15), h * .98, math.atan2(dr.y, dr.x)); any_ = True
        z -= h
        if not any_: break
w2 = lambda x, y: (H_ @ Vector((x, y, 0))).to_2d()
wall(w2(-3.2, -4.15), w2(3.3, -4.15), Z0 + .06, .5); wall(w2(-3.1, -4.3), w2(-3.1, 4.2), Z0 + .06, .45); wall(w2(3.1, -4.3), w2(3.1, 4.2), Z0 + .04, .45)
pr = (WM_ @ Vector((.72, 0, 0))).to_2d(); ud = (H_.to_3x3() @ Vector((1, 0, 0))).to_2d(); wall(pr - ud * .5, pr + ud * .5, Z0 - DROP + .05, .7)
fl = Vector((.46, -.89)).normalized(); ac = Vector((-fl.y, fl.x)); GC = Vector((-64.6, 54.0)) - ac * 1.7; wg = water(*GC); print('ML gate water', round(wg, 2), flush=True)
for s_ in (-1, 1): wall(GC + ac * s_ * 1.05, GC + ac * s_ * (7.4 if s_ > 0 else 4.6), wg + .20, .8); wall(GC + ac * s_ * 1.05 - fl * .5, GC + ac * s_ * 1.05 + fl * .5, wg + .75, .7)
bms.normal_update(); me = bpy.data.meshes.new('ZONE_MILL_Stones'); ul = bms.loops.layers.uv.new('UVMap')
for f in bms.faces:
    f.smooth = True; n = f.normal
    for l in f.loops: c = l.vert.co; l[ul].uv = (c.x, c.y) if abs(n.z) > .6 else (c.y, c.z) if abs(n.x) > abs(n.y) else (c.x, c.z)
bms.to_mesh(me); bms.free(); me.materials.append(mst); me.set_sharp_from_angle(angle=.7); o = bpy.data.objects.new('ZONE_MILL_Stones', me); sc.collection.objects.link(o); print('ML stones', nb, flush=True)
wd = next(o for o in bpy.data.objects if o.name.startswith('QB01a_MillHouse_LOD0')); mwd = bpy.data.objects['BR01_LampPost'].data.materials[0]
def beam(c, l, d, h, ang, nm):
    t = bmesh.new(); bmesh.ops.create_cube(t, size=1); bmesh.ops.scale(t, vec=(l, d, h), verts=t.verts); bmesh.ops.bevel(t, geom=t.edges[:], offset=.012, segments=2, affect='EDGES'); me = bpy.data.meshes.new(nm); t.to_mesh(me); t.free(); me.materials.append(mwd); o = bpy.data.objects.new(nm, me); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Rotation(R3.uniform(-.02, .02), 4, 'Y')
an = math.atan2(ac.y, ac.x)
for s_ in (-1, 1): p = GC + ac * s_ * .78; beam((p.x, p.y, wg + .45), .17, .17, 3.1, an, 'ZONE_MILL_GatePost')
beam((GC.x, GC.y, wg + 1.72), 2.3, .16, .17, an, 'ZONE_MILL_GateTop'); beam((GC.x, GC.y, wg + 1.12), 1.9, .12, .12, an, 'ZONE_MILL_GateBar')
for k in range(4): beam((GC.x, GC.y, wg - .18 + k * .25), 1.42, .05, .235, an, 'ZONE_MILL_GateBoard')
# ---- 落水：水槽出口沿著水輪外緣往下
mw_ = bpy.data.materials.new('MILL_Fall'); mw_.use_nodes = True; N, L = mw_.node_tree.nodes, mw_.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); ou = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
uv = N.new('ShaderNodeUVMap'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (9, .8, 1); L.new(uv.outputs[0], mp.inputs[0]); nz_ = N.new('ShaderNodeTexNoise'); nz_.inputs['Scale'].default_value = 3.2; nz_.inputs['Detail'].default_value = 5; L.new(mp.outputs[0], nz_.inputs['Vector'])
rp = N.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = .40; rp.color_ramp.elements[1].position = .66; rp.color_ramp.elements[0].color = (.06, .06, .06, 1); rp.color_ramp.elements[1].color = (.85, .85, .85, 1); L.new(nz_.outputs[0], rp.inputs[0]); L.new(rp.outputs[0], B.inputs['Alpha']); B.inputs['Base Color'].default_value = (.80, .88, .90, 1); B.inputs['Roughness'].default_value = .18
def sheet(nm, path, w, M, n=10):
    bm = bmesh.new(); ul = bm.loops.layers.uv.new('UVMap'); rows = []; acc = 0
    for i, (y, z) in enumerate(path):
        if i: acc += math.dist(path[i], path[i - 1])
        ww = w * (1 + .10 * acc); rows.append([(bm.verts.new(M @ Vector((-ww / 2 + ww * k / n, y + noise.noise(Vector((k * .8, i * .5, w * 9))) * .07, z + noise.noise(Vector((k * .6, i * .4, 4))) * .04))), (k / n * w, acc)) for k in range(n + 1)])
    for a, b in zip(rows, rows[1:]):
        for k in range(n):
            q = (a[k], a[k + 1], b[k + 1], b[k]); f = bm.faces.new([t[0] for t in q]); f.smooth = True
            for l, t in zip(f.loops, q): l[ul].uv = t[1]
    me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free(); me.materials.append(mw_); o = bpy.data.objects.new(nm, me); sc.collection.objects.link(o)
zb = wl - (WM_.translation.z) - .05; arc = [(-.2, 1.66), (.2, 1.62), (.42, 1.57)] + [(1.60 * math.sin(a), 1.60 * math.cos(a)) for a in [.36 + k * .13 for k in range(1, 9)]]; y1 = arc[-1][0]; zz = arc[-1][1]
fall = arc + [(y1 + .05 + .10 * t, zz + (zb - zz) * t) for t in [k / 12 for k in range(1, 13)]]
sheet('ZONE_MILL_FallA', fall, .46, WM_); sheet('ZONE_MILL_FallB', [(y + .06, z - .02) for y, z in fall[2:]], .30, WM_)
gM = Matrix.Translation((GC.x, GC.y, wg)) @ Matrix.Rotation(math.atan2(fl.y, fl.x) - math.pi / 2, 4, 'Z'); sheet('ZONE_MILL_GateFall', [(-.05, .82), (.08, .80), (.20, .62), (.28, .35), (.34, .05), (.50, -.02), (.9, .0)], 1.4, gM)
FM = []
# ---- 藤蔓
def dup(o, par=None):
    c = o.copy(); sc.collection.objects.link(c); c.parent = par; c.hide_render = False
    for k in o.children: d = dup(k, c); d.matrix_parent_inverse = k.matrix_parent_inverse.copy()
    return c
vs_ = bpy.data.objects['ZONE_LANE_Vine_3']
for k, (x, y, s) in enumerate(((-3.06, 3.3, 1.25), (-3.06, 1.9, 1.0), (-3.06, -3.2, .7), (2.7, -4.08, .8))):
    p = H_ @ Vector((x, y, 0)); n = H_.to_3x3() @ Vector(((-1, 0, 0) if x < 0 else (0, -1, 0))); r = dup(vs_); r.name = 'ZONE_MILL_Vine_%d' % k; r.location = (p.x + n.x * .02, p.y + n.y * .02, Z0 + .05); r.rotation_euler = (0, 0, math.atan2(n.x, -n.y)); r.scale = (s * (-1 if k % 2 else 1), 1, s)
# ---- 岸石、草、花、灌木
bpy.context.view_layer.update(); hb = [H_ @ Vector(c) for c in ((-3.4, -4.6, 0), (3.4, -4.6, 0), (3.4, 4.5, 0), (-3.4, 4.5, 0))]; Hi = H_.inverted()
def inhouse(x, y, m=0): q = Hi @ Vector((x, y, 0)); return abs(q.x) < 3.4 + m and -5.9 - m < q.y < 4.5 + m
BP = sorted({q.data for q in bpy.data.objects if q.name.startswith('ZONE_ISL_Rock')}, key=lambda d: d.name); BM_ = bpy.data.materials['CREEK_Boulder']; DM = {d: max((max(v.co[i] for v in d.vertices) - min(v.co[i] for v in d.vertices)) for i in range(3)) for d in BP}; RK = []
def brock(x, y, w):
    if inhouse(x, y, w * .3) or any(math.hypot(x - a, y - b) < (w + c) * .36 for a, b, c in RK): return
    d = R3.choice(BP); q = bpy.data.objects.new('ZONE_MILL_Rock_%03d' % len(RK), d); sc.collection.objects.link(q); q.material_slots[0].link = 'OBJECT'; q.material_slots[0].material = BM_; s = w / DM[d]
    q.matrix_world = Matrix.Translation((x, y, ground_z(x, y) + w * R3.uniform(.04, .16))) @ Matrix.Rotation(R3.uniform(0, 6.28), 4, 'Z') @ Matrix.Rotation(R3.gauss(0, .16), 4, 'X') @ Matrix.Diagonal((s, s, s * R3.uniform(.8, 1.1), 1)); RK.append((x, y, w))
SL = []
for k in range(26000):
    x, y = R3.uniform(-90, -50), R3.uniform(43, 98); d = wnear(x, y) - ground_z(x, y)
    if -.30 < d < .55: SL.append((x, y, d))
print('ML shoreline', len(SL), flush=True)
for x, y, d in SL:
    n_ = noise.noise(Vector((x * .20, y * .20, 3)))
    if R3.random() < .20 + n_ * .9: brock(x, y, R3.choice((.35, .5, .6, .8, 1.0, 1.3, 1.7, 2.2)) * R3.uniform(.85, 1.2))
    if len(RK) > 330: break
for _ in range(700):      # 溪裡露出水面的石頭和石頭後面的白水
    x, y = R3.uniform(-84, -58), R3.uniform(46, 90); d = wnear(x, y) - ground_z(x, y)
    if not .5 < d < 1.3 or noise.noise(Vector((x * .25, y * .25, 17))) < .02: continue
    n0 = len(RK); brock(x, y, d * R3.uniform(1.5, 2.3))
    if len(RK) > n0: FM.append((x + .46 * d, y - .89 * d, d * .8))
    if len(FM) > 30: break
fo = bmesh.new(); ufo = fo.loops.layers.uv.new('UVMap')      # 落水處的白沫
for cx, cy, r0 in ((*(WM_ @ Vector((0, y1 + .3, 0))).to_2d(), .75), (*(GC + fl * .8), 1.0)):
    for k in range(80 if r0 < .9 else 110):
        a = R3.uniform(0, 6.28); d = abs(R3.gauss(0, .5)) * r0; x, y = cx + math.cos(a) * d, cy + math.sin(a) * d; z = wnear(x, y) + .015; s = R3.uniform(.05, .17); vs = [fo.verts.new((x + math.cos(t * 1.047) * s * R3.uniform(.6, 1.2), y + math.sin(t * 1.047) * s * R3.uniform(.6, 1.2), z + R3.uniform(0, .02))) for t in range(6)]; f = fo.faces.new(vs)
        for l in f.loops: l[ufo].uv = (l.vert.co.x * .3, l.vert.co.y * 4)
me = bpy.data.meshes.new('ZONE_MILL_Foam'); fo.to_mesh(me); fo.free(); me.materials.append(bpy.data.materials['V_Foam']); sc.collection.objects.link(bpy.data.objects.new('ZONE_MILL_Foam', me))
ng_ = nf_ = 0
for _ in range(60000):
    x, y = R3.uniform(-90, -48), R3.uniform(42, 97); gz_ = ground_z(x, y); d = wnear(x, y) - gz_
    if d > .10 and d < 50 or inhouse(x, y) or any(math.hypot(x - a, y - b) < c * .36 for a, b, c in RK): continue
    near = min(1, 14 / max(6, math.hypot(x + 75, y - 80))); n_ = noise.noise(Vector((x * .30, y * .30, 7)))
    if R3.random() > near * (.62 + n_ * .9): continue
    if R3.random() < (.17 if n_ > .0 else .05): put(F_, R3.choice(kd(('Purple', 'Ball', 'Yellow', 'Pink')[int((noise.noise(Vector((x * .16, y * .16, 8))) * .5 + .5) * 3.99)])), x, y, R3.uniform(.7, 1.25)); nf_ += 1
    else: o = bpy.data.objects.new('ZONE_MILL_Tuft', R3.choice(TF).data); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation((x, y, gz_ - .03)) @ Matrix.Rotation(R3.uniform(0, 6.28), 4, 'Z') @ Matrix.Scale(R3.uniform(1.3, 2.7) * (1.15 if d > -.7 else .9), 4); ng_ += 1
    if ng_ > 8500: break
SH = {}
for q in bpy.data.objects:
    if q.type == 'MESH' and re.match(r'(SH01|SH02|UG03|UG05)\w*_Body_LOD0', q.name) and not q.hide_render: SH.setdefault(q.data.name, q)
SH = list(SH.values()); ns_ = 0
for _ in range(900):
    x, y = R3.uniform(-86, -52), R3.uniform(46, 92); d = wnear(x, y) - ground_z(x, y)
    if (d > -.15 and d < 50) or inhouse(x, y, .4) or noise.noise(Vector((x * .2, y * .2, 31))) < .05 or math.hypot(x + 77, y - 83) < 3.2: continue
    s = R3.choice(SH); o = bpy.data.objects.new('ZONE_MILL_Shrub', s.data); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation((x, y, ground_z(x, y) - .04)) @ Matrix.Rotation(R3.uniform(0, 6.28), 4, 'Z') @ Matrix.Diagonal((*(s.matrix_world.to_scale() * R3.uniform(.75, 1.2)), 1)); ns_ += 1
    if ns_ > 85: break
for x, y in ((-3.5, 2.6), (-3.45, .6), (-3.5, -1.6), (-3.4, 4.0)):      # 牆腳
    p = H_ @ Vector((x - .25, y, 0)); s = R3.choice(SH); o = bpy.data.objects.new('ZONE_MILL_Shrub', s.data); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation((p.x, p.y, max(ground_z(p.x, p.y), Z0 - .3))) @ Matrix.Diagonal((*(s.matrix_world.to_scale() * .7), 1))
print('ML rocks', len(RK), 'tufts', ng_, 'flowers', nf_, 'shrubs', ns_, 'DONE', flush=True)
