# 12/18 村口：空草皮變成圍籬菜園、豆棚、路邊石頭、竹叢、野花。village_zones.py 的 entrance 旗標（從 l35 接著做）；沿用 lawns／lane 的工具
_w = open(ZD + 'lawns.py', encoding='utf-8').read(); _c = lambda a, b: _w[_w.index(a):_w.index(b)]
exec(compile(_w[:_w.index("# 木芙蓉、柚子、樹、竹")].replace('-100 < y0 < 40', '-120 < y0 < 40'), 'lawn_defs', 'exec')); L_ = _r.Random(1219)
exec(compile(_c("def garden(nm", "garden('C'"), 'garden_def', 'exec')); exec(compile(_c("def lib(path", "kd = lambda"), 'lib_def', 'exec')); kd = lambda w: [k for k in F_ if w in k]; npz = 5000
# 菜園：作物和大小都不同
ng = len(PLOT)
garden('E', 8.2, -100.0, 78, (-9.3, -4.2), ('Bed_01', 'Bed_02', 'Bed_03'), ('BokChoy', 'Scallion', 'SweetPotato', 'SweetPotatoStems'), 5.2, .70)
garden('F', -17.0, -90.0, 96, (5.85, 10.95), ('Bed_07', 'Bed_08', 'Bed_09'), ('Scallion', 'BokChoy', 'SweetPotato', 'SweetPotatoStems'), 5.4, .66)
garden('G', 13.8, -101.8, 60, (-5.85, -2.45), ('Bed_03', 'Bed_04'), ('BokChoy', 'Scallion', 'SweetPotato', 'SweetPotatoStems'), 3.4, .62)
garden('H', -20.2, -84.6, 20, (-5.85, -2.45), ('Bed_03', 'Bed_04'), ('SweetPotato', 'SweetPotatoStems', 'BokChoy'), 3.4, .62)
# 豆棚：比人高，給村口一點高低
def trellis(x, y, ang, LT):
    q = spot(x, y, 1.1, 3.0, .6)
    if not q: return
    Mt = Matrix.Translation((*q, ground_z(*q))) @ Matrix.Rotation(math.radians(ang) - math.pi / 2, 4, 'Z') @ Matrix.Diagonal((.75, 1, .98, 1)) @ Matrix.Translation((10.1, 0, 0))
    for k in ('Trellis', 'Twine', 'Vines'): o = bpy.data.objects.new('ZONE_ENT_T_' + k, VG['ZN04_' + k].data); sc.collection.objects.link(o); o.matrix_world = Mt @ Matrix.Diagonal((1, LT / 9.3, 1, 1))
    for k in ('SquashLeaves', 'Luffa'):
        me = copy_isl(VG['ZN04_' + k], -12, -8, -LT / 2, LT / 2)
        if me: o = bpy.data.objects.new('ZONE_ENT_T_' + k, me); sc.collection.objects.link(o); o.matrix_world = Mt
    PLOT.append((Vector((*q, 0)), Vector((math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0)), LT / 2, .5)); print('ENT trellis', [round(t, 1) for t in q], flush=True)
trellis(11.8, -98.4, 78, 3.2); trellis(-14.4, -86.6, 96, 3.6)
for nm in ('V_Ground2', 'V_GroundCover'):
    o = bpy.data.objects.get(nm)
    if o: bm = bmesh.new(); bm.from_mesh(o.data); kl = [v for v in bm.verts if v.co.y < -78 and inp(v.co.x, v.co.y)]; bmesh.ops.delete(bm, geom=kl, context='VERTS'); bm.to_mesh(o.data); bm.free()
kz = [o for o in bpy.data.objects if o.name.startswith(('ZONE_VERGE', 'ZONE_BANK')) and o.matrix_world.translation.y < -78 and inp(o.matrix_world.translation.x, o.matrix_world.translation.y)]
for o in kz: o.hide_render = True
# 竹叢：房子後面和鏡頭邊
cu = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('Bamboo_Clump') and '_Culms' in o.name); bl = bpy.data.objects[cu.name.replace('_Culms', '_Leaves')]; bb = [cu.matrix_world @ Vector(q) for q in cu.bound_box]; rf = Vector((sum(b.x for b in bb) / 8, sum(b.y for b in bb) / 8, min(b.z for b in bb)))
for x, y, s in ((18.6, -100.4, .74), (-22.6, -90.6, .72), (15.6, -78.6, .74), (-9.4, -84.2, .62)):
    q = spot(x, y, 1.2, 3.2, .8)
    if not q: continue
    T_ = Matrix.Translation((*q, ground_z(*q) - .03)) @ Matrix.Rotation(L_.uniform(0, 6.28), 4, 'Z') @ Matrix.Scale(s, 4) @ Matrix.Translation(-rf)
    for o in (cu, bl): c_ = o.copy(); c_.parent = None; sc.collection.objects.link(c_); c_.matrix_world = T_ @ o.matrix_world; c_.name = 'ZONE_ENT_Bam_' + o.name; c_.hide_render = False
    print('ENT bamboo', [round(t, 1) for t in q], flush=True)
# 路邊石頭：沿著路的真正邊緣，一段一段
ns = 0
for side in (-1, 1):
    y = -107.5
    while y < -84:
        x = 1.6
        while kdr.find((x, y, 0))[2] < .42 and abs(x - 1.6) < 9: x += side * .08
        s = L_.uniform(.13, .32); y += s * 1.8
        if abs(x - 1.6) >= 9 or noise.noise(Vector((x * .3, y * .22, side * 9))) < -.16: continue
        x += side * (s * .6 + L_.uniform(0, .12))
        if any(a - s < x < b + s and c - s < y < d + s for a, b, c, d, _ in BX): continue
        o = bpy.data.objects.new('ZONE_ENT_Stone_%03d' % ns, L_.choice(BD)); sc.collection.objects.link(o); ns += 1; o.scale = (s, s * L_.uniform(.75, 1), s * L_.uniform(.65, .95)); o.rotation_euler = (L_.uniform(-.25, .25), L_.uniform(-.25, .25), L_.uniform(0, 6.28)); o.location = (x, y, ground_z(x, y) + s * .22)
        if L_.random() < .42: px = x + side * L_.uniform(.2, .6); clear(px, y, .15, .2) and put(F_, L_.choice(kd(L_.choice(('Yellow', 'Purple', 'Ball')))), px, y, L_.uniform(.55, .95))
# 野花一片一片
for x, y, r, n_, w_ in ((12.0, -104.8, 2.0, 22, 'Purple'), (16.5, -103.5, 1.8, 16, 'Ball'), (5.4, -98.0, 1.2, 12, 'Pink'), (-12.6, -100.2, 1.6, 14, 'Yellow'), (-19.0, -94.4, 1.8, 18, 'Ball'), (-15.6, -80.8, 1.6, 12, 'Purple'), (15.8, -96.0, 1.4, 12, 'Yellow')):
    for _ in range(n_):
        a, q = L_.uniform(0, 6.28), r * abs(L_.gauss(0, .5)); px, py = x + math.cos(a) * q * 1.4, y + math.sin(a) * q
        if clear(px, py, .25, .3) and not inp(px, py): put(F_, L_.choice(kd(w_)), px, py, L_.uniform(.7, 1.1))
# 牆腳、路邊：緊貼矮牆和屋腳長出來的草和小花（進村第一眼）
PR_ = sorted(bpy.data.collections['VG_Protos'].objects, key=lambda o: o.name); TF = [PR_[i] for i in (6, 8, 9, 11, 12, 13, 19, 21)]; nw = 0; seen_ = {}
SB = []      # 放在路上的東西（故事物件、籃子）旁邊不長花
for o in bpy.data.objects:
    if o.type == 'MESH' and not o.hide_render and -3 < o.matrix_world.translation.x < 5.5 and -103 < o.matrix_world.translation.y < -82:
        r_ = o
        while r_.parent: r_ = r_.parent
        if r_.name.startswith('STORY') or o.name.startswith(('V_Basket', 'HPROP')): bb_ = [o.matrix_world @ Vector(q) for q in o.bound_box]; SB.append((min(v.x for v in bb_), max(v.x for v in bb_), min(v.y for v in bb_), max(v.y for v in bb_)))
for _ in range(9000):
    x, y = (L_.uniform(2.2, 5.0) if L_.random() < .55 else L_.uniform(-2.6, .4)), L_.uniform(-101, -84); k = (int(x / .24), int(y / .24))
    if k in seen_ or not clear(x, y, .10, -.06) or clear(x, y, .30, -.18) or noise.noise(Vector((x * .5, y * .45, 5))) < -.12: continue
    if any(q[0] - .6 < x < q[1] + .6 and q[2] - .6 < y < q[3] + .6 for q in SB): continue
    if -1.25 < x < 2.4 and y > -93: continue      # 路中間、籃子旁邊
    seen_[k] = 1; nw += 1
    if L_.random() < .30: put(F_, L_.choice(kd(('Purple', 'Yellow', 'Ball', 'Pink')[int((noise.noise(Vector((x * .2, y * .25, 8))) * .5 + .5) * 3.99)])), x, y, L_.uniform(.5, .85))
    else: o = bpy.data.objects.new('ZONE_ENT_Tuft_%03d' % nw, L_.choice(TF).data); sc.collection.objects.link(o); o.matrix_world = Matrix.Translation((x, y, ground_z(x, y) - .02)) @ Matrix.Rotation(L_.uniform(0, 6.28), 4, 'Z') @ Matrix.Scale(L_.uniform(.8, 1.7), 4)
    if nw > 190: break
print('ENT wall foot', nw, flush=True)
print('ENT gardens', len(PLOT) - ng, 'stones', ns, 'plants', npz - 5000, 'hidden', len(kz), 'DONE', flush=True)
