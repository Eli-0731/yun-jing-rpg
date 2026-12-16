# ST05 村尾舊宅後院 v001（故事：後院有兩塊田，田邊立著幾根木樁，木頭上有一圈一圈的磨痕；第三道磨痕比其他的都深，深到木頭裂開了）
#   舊宅本身＝村子裡的 H16（村北1，門朝東對北路）；這裡只做後院，放在 H16 背面（西側）
#   座標：房子後牆在 y=0（沿 x），院子往 −Y；REF_ 開頭的東西（後牆、地面、人）只給渲染看，搬進村子時不帶
#   blender -b --factory-startup -P st05_yard.py -- [save] [render] [tag=v001]
import bpy, sys, math, random, bmesh
from mathutils import Vector, Matrix
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
A1 = 'D:/chengtian/4-素材與快取/a1-scene/'
OUT = A1 + 'story/ST05_old_house_yard/'; AV = sys.argv
TAG = next((a[4:] for a in AV if a.startswith('tag=')), 'v001')
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
FL = {}; exec(compile(open(A1 + 'field_lib.py', encoding='utf-8').read(), A1 + 'field_lib.py', 'exec'), FL)
R = random.Random(1205); sc = bpy.context.scene

# ---------- 材質 ----------
PW = bpy.data.materials.new('ST5_PostWood'); N, L, B = K.nodes(PW)                                  # r3：曬了很多年的原木（樹皮早掉了）：灰褐、密密的縱向乾裂
tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (75, 75, 4.5); L.new(tc.outputs['Object'], mp.inputs['Vector'])
vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 1.0; L.new(mp.outputs[0], vo.inputs['Vector'])
crk = K.mth(N, L, 'ADD', K.mask(N, L, vo.outputs['Distance'], .02, .05), K.mask(N, L, K.nz(N, L, 4, 3, .5), .62, .5), True)      # 只有一部分地方裂                                               # 0＝裂縫裡
g1 = K.nz(N, L, 1, 8, .65, (40, 40, 1.4)); g3 = K.nz(N, L, 2.5, 4, .6)
src = K.ramp(N, L, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', g1, .55), K.mth(N, L, 'MULTIPLY', g3, .45)), [(.35, (.075, .06, .045)), (.5, (.15, .125, .095)), (.65, (.25, .215, .17))])
src = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, crk), .8), src, (.025, .02, .015))
L.new(K.bump(N, L, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', crk, 1.0), K.mth(N, L, 'MULTIPLY', g1, .4)), .9, .006), B.inputs['Normal'])
gr = N.new('ShaderNodeAttribute'); gr.attribute_name = 'gr'; pm = N.new('ShaderNodeAttribute'); pm.attribute_name = 'pm'
c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', gr.outputs['Fac'], .85), src, (.085, .065, .048))                        # 磨痕：被手磨得深、亮
c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', pm.outputs['Fac'], .7), c, (.30, .26, .21))                              # 掌心常打的地方：磨淺一塊
zz = K.obj_z(N, L)
c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.mth(N, L, 'ADD', zz, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 9, 4, .6), .18)), .32, .12), .9), c,
          K.ramp(N, L, K.nz(N, L, 60, 5, .6), [(.3, (.03, .045, .012)), (.7, (.10, .13, .035))]))                   # 根部青苔
c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, zz, .45, .2), .5), c, (.045, .04, .03))                          # 根部潮濕
L.new(c, B.inputs['Base Color'])
L.new(K.mth(N, L, 'SUBTRACT', .9, K.mth(N, L, 'MULTIPLY', gr.outputs['Fac'], .4)), B.inputs['Roughness'])
WS = K.wallstone_mat('ST5_WallStone'); K.mossify(WS, .9, .15)
ST = K.stone('ST5_PathStone', ((.09, .085, .07), (.28, .26, .22)), .08, .7, .3, 90)
RID = bpy.data.materials.new('ST5_Ridge'); N, L, B = K.nodes(RID)                                                  # 田埂：乾土，表面長一點苔
c = K.ramp(N, L, K.nz(N, L, 12, 6, .65), [(.3, (.09, .07, .045)), (.7, (.20, .16, .10))])
c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 4, 5, .6), .5, .62), .7), c, (.06, .075, .025))
L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95; L.new(K.bump(N, L, K.nz(N, L, 40, 6, .6), .6, .01), B.inputs['Normal'])
STK = bpy.data.materials.new('ST5_DeadStalk'); N, L, B = K.nodes(STK)
L.new(K.ramp(N, L, K.nz(N, L, 30, 4, .6), [(.3, (.16, .12, .07)), (.7, (.34, .27, .16))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .8

# ---------- 1. 木樁（五根，第三根的第三道痕最深、裂開） ----------
PX = [-1.0 + 1.1 * i for i in range(5)]; PY = -5.75


def post(i, x, y):
    rr = random.Random(50 + i); r0 = rr.uniform(.105, .12); H = rr.uniform(1.45, 1.58); BUR = .3
    grooves = [(H - rr.uniform(.22, .28), .012), (H - rr.uniform(.46, .52), .014), (H - rr.uniform(.70, .76), .013)]       # 三道磨痕（由上往下）
    if i == 2: grooves[2] = (grooves[2][0], .042)                                                                          # 第三道：深到裂開
    if i == 4: grooves = grooves[:2]
    face = math.radians(-90 + rr.uniform(-25, 25))                                                                        # 打的那一面朝院子（−Y）
    checks = [(rr.uniform(0, 6.28), rr.uniform(-.2, .9), rr.uniform(.5, H), rr.uniform(.003, .007)) for _ in range(rr.randint(7, 11))]
    if i == 2: checks.append((face + .2, .05, H + .01, .009))                                                            # 裂縫：從那道深痕往上下裂
    zs = set(k * .035 for k in range(int((H + BUR) / .035) + 1))
    for gz, _ in grooves:
        for k in range(-8, 9): zs.add(gz + BUR + k * .006)
    zs = sorted(z for z in zs if 0 <= z <= H + BUR); NA = 160
    b = bmesh.new(); grl = b.verts.layers.float.new('gr'); pml = b.verts.layers.float.new('pm'); rows = []
    tilt = Vector((rr.uniform(-.02, .02), rr.uniform(-.02, .02)))
    for z_ in zs:
        z = z_ - BUR; row = []
        for k in range(NA):
            a = 2 * math.pi * k / NA; r = r0 * (1 + .03 * K.fb((math.cos(a), math.sin(a), z * 2 + i * 9), 1.2, 3)) * (1 - .04 * z / H)
            g_ = 0
            for gz, dp in grooves:
                t = (z - gz) / .028
                if abs(t) < 1:
                    w = (1 + math.cos(math.pi * t)) / 2; r -= dp * w * (1 + .3 * math.cos(a - face) * (dp > .03)); g_ = max(g_, w)
            for ca, z0, z1, dw in checks:                                                                                   # 縱向乾裂
                da = abs((a - ca + math.pi) % (2 * math.pi) - math.pi)
                wa = dw / r0
                if z0 < z < z1 and da < wa:
                    s = min(1, (z - z0) / .1, (z1 - z) / .1) if dw < .008 else 1; r -= (.05 if dw >= .008 else .022) * s * (1 - da / wa) ** 1.5
            pmv = 0
            if i == 3:
                da = abs((a - face + math.pi) % (2 * math.pi) - math.pi); dz = z - (H - .62)
                pmv = max(0, 1 - (da / .55) ** 2 - (dz / .14) ** 2); r -= .006 * pmv
            v = b.verts.new((x + math.cos(a) * r + tilt.x * z, y + math.sin(a) * r + tilt.y * z, z)); v[grl] = g_ * min(1, max(gd for _, gd in grooves) * 40) if g_ else 0; v[pml] = pmv; row.append(v)
        rows.append(row)
    for r0_, r1_ in zip(rows, rows[1:]):
        for k in range(NA): b.faces.new((r0_[k], r0_[(k + 1) % NA], r1_[(k + 1) % NA], r1_[k]))
    top = rows[-1]; cv = b.verts.new((x + tilt.x * H, y + tilt.y * H, H)); cv[grl] = 0; cv[pml] = 0                  # 頂面：放射狀乾裂（中心往外）
    radial = [rr.uniform(0, 6.28) for _ in range(rr.randint(4, 7))]
    for k in range(NA):
        b.faces.new((top[k], top[(k + 1) % NA], cv))
    mid = []
    for k in range(NA):
        a = 2 * math.pi * k / NA; v = top[k]; p = (v.co + cv.co) / 2
        if min(abs((a - q + math.pi) % (2 * math.pi) - math.pi) for q in radial) < .07: p.z -= .02
    o = K.mesh_obj(b, f'ST05_Post{i + 1}', PW)
    bmo = bmesh.new(); bmo.from_mesh(o.data)
    bmesh.ops.subdivide_edges(bmo, edges=[e for e in bmo.edges if all(v.co.z > H - .001 for v in e.verts)], cuts=3, use_grid_fill=False)
    for v in bmo.verts:
        if v.co.z > H - .001:
            a = math.atan2(v.co.y - y, v.co.x - x); d = (v.co.xy - Vector((x, y))).length
            if min(abs((a - q + math.pi) % (2 * math.pi) - math.pi) for q in radial) < .05 / max(d, .02) * .4 and d > .015: v.co.z -= .018
    bmo.to_mesh(o.data); bmo.free()
    return o


for i, x in enumerate(PX): post(i, x + R.uniform(-.08, .08), PY + R.uniform(-.1, .1))

# ---------- 2. 兩塊田：乾硬結皮的土、圓圓的田埂、枯稈、幾株野草 ----------
BEDS = [(.95, -2.25, 4.6, 1.3), (.95, -3.95, 4.6, 1.3)]       # 中心 x、y、長、寬
for j, (cx, cy, ln, wd) in enumerate(BEDS):
    g = FL['ground_patch'](f'ST05_FieldSoil{j}', (ln, wd), (cx, cy, .0), FL['M_SOIL'], 'Ground104/Ground104_2K-JPG_', .05, FL['TILE'], 5)
    b = bmesh.new(); pts = []                                                                    # 田埂：沿四邊的一條土埂
    hw, hl = wd / 2 + .12, ln / 2 + .12; NP = 160
    for k in range(NP):
        t = k / NP * 2 * (hw + hl) * 2; per = 2 * (hl * 2 + hw * 2)
        s = t % per
        if s < 2 * hl: p = Vector((cx - hl + s, cy - hw))
        elif s < 2 * hl + 2 * hw: p = Vector((cx + hl, cy - hw + s - 2 * hl))
        elif s < 4 * hl + 2 * hw: p = Vector((cx + hl - (s - 2 * hl - 2 * hw), cy + hw))
        else: p = Vector((cx - hl, cy + hw - (s - 4 * hl - 2 * hw)))
        pts.append(p)
    pts = pts[:NP]; rings = []
    for k, p in enumerate(pts):
        q = pts[(k + 1) % NP] - pts[k - 1]; n = Vector((-q.y, q.x)).normalized() if q.length else Vector((1, 0)); ring = []
        for m in range(9):
            a = math.pi * m / 8; rad = .12 * (1 + .25 * K.fb((p.x * 2, p.y * 2, j), 1, 3)); hh = .10 * (1 + .35 * K.fb((p.x * 3, p.y * 3, 5 + j), 1, 2))
            ring.append(b.verts.new((p.x + n.x * math.cos(a) * rad, p.y + n.y * math.cos(a) * rad, math.sin(a) * hh - .02 + .015 * K.fb((p.x * 9, p.y * 9, j), 1, 2))))
        rings.append(ring)
    for k in range(NP):
        for m in range(8): b.faces.new((rings[k][m], rings[k][m + 1], rings[(k + 1) % NP][m + 1], rings[(k + 1) % NP][m]))
    K.mesh_obj(b, f'ST05_Ridge{j}', RID)
    b = bmesh.new()                                                                                # 枯稈：去年留下的，倒的倒、斷的斷
    for _ in range(110):
        p = Vector((cx + R.uniform(-ln / 2 + .1, ln / 2 - .1), cy + R.uniform(-wd / 2 + .08, wd / 2 - .08), 0)); hgt = R.uniform(.12, .5)
        lean = Vector((R.uniform(-1, 1), R.uniform(-1, 1), 0)).normalized() * R.uniform(.1, .9) if R.random() < .6 else Vector()
        prev = None; NS = 5
        for s in range(NS + 1):
            t = s / NS; c_ = p + Vector((0, 0, hgt * t)) + lean * hgt * t * t; ring = [b.verts.new(c_ + Vector((math.cos(2 * math.pi * q / 4), math.sin(2 * math.pi * q / 4), 0)) * .0035 * (1 - .5 * t)) for q in range(4)]
            if prev:
                for q in range(4): b.faces.new((prev[q], prev[(q + 1) % 4], ring[(q + 1) % 4], ring[q]))
            prev = ring
    K.mesh_obj(b, f'ST05_Stalks{j}', STK)
weed = FL['grass_tuft'](3, 22, (.08, .22), (.36, .44, .2)); pts = []
for _ in range(60):
    if R.random() < .5: x, y = R.choice(BEDS)[0] + R.uniform(-2.3, 2.3), R.choice(BEDS)[1] + R.uniform(-.65, .65)
    else: x, y = R.uniform(-3.8, 3.9), R.uniform(-6.6, -.4)
    pts.append(((x, y, 0), R.uniform(0, 6.28), R.uniform(.6, 1.4)))
FL['scatter_copies'](weed, pts)

# ---------- 3. 後門石板路、乾砌石牆、水桶、鋤頭 ----------
DX = -2.6
y = -.35
while y > -6.4:
    s = R.uniform(.45, .6); o = K.cut_stone('ST05_PathSlab', (R.uniform(.55, .7), s, .07), ST, int(-y * 13), 1.2, .03); o.location = (DX + R.uniform(-.06, .06), y - s / 2, .0); o.rotation_euler.z = R.uniform(-.12, .12); y -= s + R.uniform(.12, .2)
WH = .95
for nm, w, loc, rz in (('ST05_WallBack', 8.4, (-4.2, -6.95, 0), 0), ('ST05_WallL', 6.6, (-4.25, -6.9, 0), math.pi / 2), ('ST05_WallR', 6.6, (4.25, -.3, 0), -math.pi / 2)):
    o = K.rubble_wall(nm, w, WH, WS, len(nm) + int(w * 10), .42, .18, .38); o.location = loc; o.rotation_euler.z = rz
BK = K.old_wood('ST5_BucketWood', 'Z', K.WOOD_GREY)
b = bmesh.new(); rows = []
for z, r in ((0, .17), (.02, .175), (.36, .2), (.38, .205)):
    rows.append([b.verts.new((math.cos(2 * math.pi * k / 20) * r * (1 + .02 * (k % 2)), math.sin(2 * math.pi * k / 20) * r, z)) for k in range(20)])
for r0_, r1_ in zip(rows, rows[1:]):
    for k in range(20): b.faces.new((r0_[k], r0_[(k + 1) % 20], r1_[(k + 1) % 20], r1_[k]))
b.faces.new(rows[0][::-1]); o = K.mesh_obj(b, 'ST05_Bucket', BK, False); o.location = (DX - .8, -.45, 0); m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = .015
IR = bpy.data.materials.new('ST5_Iron'); N, L, B = K.nodes(IR); L.new(K.ramp(N, L, K.nz(N, L, 20, 5, .6), [(.3, (.04, .03, .025)), (.7, (.16, .07, .03))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .75
for z in (.07, .3):
    b = bmesh.new(); bmesh.ops.create_cone(b, cap_ends=False, segments=24, radius1=.178 + z * .08, radius2=.178 + z * .08, depth=.025); o = K.mesh_obj(b, 'ST05_BucketHoop', IR); o.location = (DX - .8, -.45, z)
HW = K.old_wood('ST5_Handle', 'Z', K.WOOD_GREY)
b = bmesh.new(); bmesh.ops.create_cone(b, cap_ends=True, segments=10, radius1=.018, radius2=.016, depth=1.35); o = K.mesh_obj(b, 'ST05_HoeHandle', HW); o.location = (DX - 1.35, -.18, .62); o.rotation_euler = (math.radians(-14), math.radians(8), 0)
K.hewn_box('ST05_HoeBlade', (DX - 1.42, -.03, .06), (.2, .02, .16), IR, (math.radians(-14), 0, 0), .2)

# ---------- 只給渲染看：後牆＋後門、地面、人 ----------
PL = K.plaster_mat('REF_Plaster')
b = bmesh.new(); bmesh.ops.create_cube(b, size=1); bmesh.ops.scale(b, vec=(8.6, .4, 3.2), verts=b.verts); o = K.mesh_obj(b, 'REF_HouseBack', PL); o.location = (0, .2, 1.6)
K.hewn_box('REF_BackDoor', (DX, -.02, 1.0), (.85, .06, 2.0), K.old_wood('REF_DoorWood', 'Z'))
GD = bpy.data.materials.new('REF_GroundM'); N, L, B = K.nodes(GD); L.new(K.ramp(N, L, K.nz(N, L, 3, 6, .65), [(.3, (.07, .06, .04)), (.7, (.15, .13, .09))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95
b = bmesh.new(); bmesh.ops.create_grid(b, x_segments=4, y_segments=4, size=9); o = K.mesh_obj(b, 'REF_Ground', GD); o.location = (0, -3.5, -.012)

dg = bpy.context.evaluated_depsgraph_get(); print('TRIS', sum(sum(len(f.vertices) - 2 for f in o.evaluated_get(dg).data.polygons) for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render))
if 'save' in AV: bpy.ops.wm.save_as_mainfile(filepath=OUT + f'ST05_OldHouseYard_{TAG}.blend', compress=True)
if 'render' in AV:
    bpy.ops.mesh.primitive_cylinder_add(radius=.18, depth=1.75, location=(-3.2, -3.0, .875)); bpy.context.object.name = 'REF_Person'; bpy.context.object.data.materials.append(bpy.data.materials.new('p'))
    sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.62, .76, .95, 1); bg.inputs[1].default_value = 1.0
    bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 4.5; s.data.color = (1, .93, .82); s.data.angle = .012; s.rotation_euler = (math.radians(58), 0, math.radians(-150))
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 128; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for x in p.devices: x.use = True
    sc.cycles.device = 'GPU'; bpy.ops.object.camera_add(); c = bpy.context.object; sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = 1500, 1000
    for nm, loc, tg, ln in (('yard', (3.6, -6.3, 1.65), (-2.2, -.6, .9), 24), ('posts', (.9, -3.2, 1.4), (1.1, -5.8, .9), 30), ('crack', (1.3, -4.75, 1.2), (1.2, -5.75, .9), 50), ('top', (0, -3.4, 16), (0, -3.4, 0), 35)):
        c.location = loc; c.data.lens = ln; c.rotation_euler = (Vector(tg) - c.location).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = OUT + f'ST05_{TAG}_{nm}.png'; bpy.ops.render.render(write_still=True)
print('ST05 DONE')
