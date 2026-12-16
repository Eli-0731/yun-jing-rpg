# CH01 煙囪三款（12/17 核心組，使用者：「直接冒煙其實蠻奇怪的」）：原點＝煙囪中心碰到屋面的高度；往下 1.3 m 埋進屋裡、往上出屋面
#   a 石砌抹灰＋小雙坡瓦蓋　b 舊青磚＋兩片瓦斜搭　c 陶管（灶間）；MOUTH_* 空物件＝冒煙點。X＝屋脊方向
#   blender -b --factory-startup -P ch01_chimney.py -- [tag=v001] [save]
import bpy, bmesh, math, random, sys
from mathutils import Vector, Matrix, noise
A1 = 'D:/chengtian/4-素材與快取/a1-scene/'; OUT = A1 + 'ch01/'; AV = sys.argv; TAG = next((a[4:] for a in AV if a.startswith('tag=')), 'v001')
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sys.path.insert(0, A1); sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K, house_roof as HR
R = random.Random(29); sc = bpy.context.scene


def soot(m, z0, z1, amt=.85):      # 煙燻：越靠近出煙口越黑，往下拖成一道道
    N, L = m.node_tree.nodes, m.node_tree.links; B = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); src = B.inputs['Base Color'].links[0].from_socket
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'hh'; oc = N.new('ShaderNodeTexCoord').outputs['Object']
    h = K.mth(N, L, 'ADD', at.outputs['Fac'], K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', K.nz(N, L, 1, 6, .6, (9, 9, 1.6), oc), .5), .55)); k = K.mth(N, L, 'MULTIPLY', K.mask(N, L, h, z0, z1), amt)
    L.new(K.mix(N, L, k, src, (.022, .020, .018)), B.inputs['Base Color']); return m


def hh(o, dz=0.):      # 存每點離屋面高度（燻黑用；物件搬走也不會跑掉）
    a = o.data.attributes.new('hh', 'FLOAT', 'POINT'); M = o.matrix_basis
    for i, v in enumerate(o.data.vertices): a.data[i].value = (M @ v.co).z + dz
    return o


BR = bpy.data.materials.new('CH_Brick'); N, L, B = K.nodes(BR); at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'; oc = N.new('ShaderNodeTexCoord').outputs['Object']
c = K.ramp(N, L, at.outputs['Fac'], [(0, (.085, .085, .082)), (.4, (.145, .145, .138)), (.75, (.19, .18, .16)), (.93, (.235, .20, .155)), (1, (.21, .13, .09))])
f = K.nz(N, L, 34, 8, .7, None, oc); c = K.mix(N, L, 1, c, K.ramp(N, L, f, [(.32, (.52, .51, .49)), (.5, (1, 1, 1)), (.7, (1.4, 1.38, 1.3))]), 'MULTIPLY')
c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 5, 6, .65, None, oc), .55, .66), .5), c, (.42, .40, .35)); L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .93; L.new(K.bump(N, L, f, .8, .006), B.inputs['Normal'])
soot(BR, .72, 1.15); K.mossify(BR, .5, .05, .2)
MORT = K.plaster_mat('CH_Mortar', (.55, .51, .44)); soot(MORT, .8, 1.25)
PL = K.plaster_mat('CH_Plaster'); soot(PL, .78, 1.30, .8); WS = K.wallstone_mat('CH_WallStone'); soot(WS, .85, 1.35, .8)
CL = bpy.data.materials.new('CH_Clay'); N, L, B = K.nodes(CL); oc = N.new('ShaderNodeTexCoord').outputs['Object']; f = K.nz(N, L, 22, 8, .7, None, oc)
c = K.mix(N, L, 1, K.ramp(N, L, K.nz(N, L, 3.2, 6, .65, None, oc), [(.35, (.14, .075, .042)), (.55, (.235, .135, .078)), (.7, (.30, .20, .125))]), K.ramp(N, L, f, [(.35, (.6, .58, .55)), (.6, (1.15, 1.12, 1.08))]), 'MULTIPLY'); L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .86; L.new(K.bump(N, L, f, .5, .004), B.inputs['Normal']); soot(CL, .62, .98); K.mossify(CL, .45, .05, .15)
BLK = bpy.data.materials.new('CH_Inside'); N, L, B = K.nodes(BLK); B.inputs['Base Color'].default_value = (.010, .009, .008, 1); B.inputs['Roughness'].default_value = 1


_b = bmesh.new(); bmesh.ops.create_cube(_b, size=1); bmesh.ops.subdivide_edges(_b, edges=_b.edges[:], cuts=3, use_grid_fill=True); _b.verts.index_update(); PV = [v.co.copy() for v in _b.verts]; PF = [[v.index for v in f.verts] for f in _b.faces]; _b.free()


def bricks(name, w, d, z0, z1, mat, bh=.062, bl=.235, bt=.105, grow=lambda z: 0., th=.012):
    """一圈圈砌的磚：錯縫、每塊角度深淺不同、缺角"""
    bm = bmesh.new(); tv = []; n = int(round((z1 - z0) / (bh + th)))
    for r in range(n):
        z = z0 + (r + .5) * (bh + th); g = grow((z - z0) / (z1 - z0)); W, D = w + 2 * g, d + 2 * g
        for side in range(4):
            Ln = W if side % 2 == 0 else D; off = D / 2 if side % 2 == 0 else W / 2; a0 = -Ln / 2 + (0 if (r + side) % 2 else bt + th); a1 = Ln / 2 - (bt + th if (r + side) % 2 else 0); m = max(1, round((a1 - a0) / (bl + th))); st = (a1 - a0) / m
            for k in range(m):
                a = a0 + (k + .5) * st; v0 = len(bm.verts); kk = R.random(); sd = Vector((R.uniform(0, 99), r, k)); rot = Matrix.Rotation(side * math.pi / 2, 4, 'Z')
                T = rot @ Matrix.Translation((a, -off + bt / 2 + R.gauss(0, .0035), z + R.gauss(0, .0018))) @ Matrix.Rotation(R.gauss(0, .014), 4, 'Z') @ Matrix.Rotation(R.gauss(0, .010), 4, 'Y')
                vs = [bm.verts.new(q) for q in PV]
                for f_ in PF: bm.faces.new([vs[i] for i in f_])
                for v in vs:
                    p = v.co; e = sum(1 for q in p if abs(q) > .49); s = 1 - (.035 if e >= 2 else 0) - (.05 * max(0, noise.noise(sd + p * 2.2)) * 2 if e >= 2 else 0); p = Vector((p.x * (st - th) * (1 - (1 - s) * .35), p.y * bt * s, p.z * bh * s)); p += Vector([noise.noise(sd + p * 22 + Vector((q * 7, 0, 0))) * .0035 for q in range(3)]); v.co = T @ p
                tv += [(v, kk) for v in vs]
    bm.verts.index_update(); val = [0.] * len(bm.verts)
    for v, k in tv: val[v.index] = k
    o = K.mesh_obj(bm, name, mat); K.set_tv(o, val); o.data.set_sharp_from_angle(angle=math.radians(38)); return hh(o)


def box(name, c, s, mat, cut=8, amp=.006, rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cut, use_grid_fill=True)
    for v in bm.verts:
        p = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2])); e = sum(1 for q in v.co if abs(q) > .49); p *= 1 - (.03 if e >= 2 else 0); v.co = p + Vector([noise.noise(p * 5 + Vector((c[0] + q * 9, c[1], c[2]))) * amp for q in range(3)])
    o = K.mesh_obj(bm, name, mat); o.location = c; o.rotation_euler = rot; bpy.context.view_layer.update(); return hh(o)


def collar(name, w, d, slope, mat):      # 泛水：煙囪和瓦交接處糊一圈灰泥，跟著屋面斜
    bm = bmesh.new(); n = 72; rg = []
    for k, (g, h) in enumerate(((.0, .15), (.035, .10), (.10, .035), (.16, -.04))):
        ring = []
        for i in range(n):
            a = i / n * 2 * math.pi; c_, s_ = math.cos(a), math.sin(a); q = (abs(c_) ** 8 + abs(s_) ** 8) ** (1 / 8); x = c_ / q * (w / 2 + g * (1 + .35 * noise.noise(Vector((c_ * 2, s_ * 2, k * .3 + w))))); y = s_ / q * (d / 2 + g * (1 + .35 * noise.noise(Vector((c_ * 2, s_ * 2, 5 + k * .3)))))
            ring.append(bm.verts.new((x, y, y * slope + h + .010 * noise.noise(Vector((x * 9, y * 9, k))))))
        rg.append(ring)
    for k in range(3):
        for i in range(n): bm.faces.new((rg[k][i], rg[k][(i + 1) % n], rg[k + 1][(i + 1) % n], rg[k + 1][i]))
    return hh(K.mesh_obj(bm, name, mat))


def lathe(name, prof, mat, seed, seg=48, loc=(0, 0, 0)):
    bm = bmesh.new(); rg = [[bm.verts.new(((lambda a, q: (math.cos(a) * r * q, math.sin(a) * r * q, z))(i / seg * 2 * math.pi, 1 + .022 * noise.noise(Vector((math.cos(i / seg * 6.283) * 1.4, math.sin(i / seg * 6.283) * 1.4, z * 3 + seed)))))) for i in range(seg)] for r, z in prof]
    for k in range(len(prof) - 1):
        for i in range(seg): bm.faces.new((rg[k][i], rg[k][(i + 1) % seg], rg[k + 1][(i + 1) % seg], rg[k + 1][i]))
    o = K.mesh_obj(bm, name, mat); o.location = loc; bpy.context.view_layer.update(); return hh(o)


def tiles(name, L_): return HR._inst(name, L_, HR._protos(), Matrix.Identity(4))


def tile_at(p, yv, s, pid, roll=0.):      # 瓦：Y＝往上坡
    Y = Vector(yv).normalized(); X = Y.cross(Vector((0, 0, 1))).normalized(); Z = X.cross(Y); return (Vector(p), Matrix((X, Y, Z)).transposed() @ Matrix.Rotation(roll + R.gauss(0, .03), 3, 'Y') @ Matrix.Rotation(R.gauss(0, .03), 3, 'Z'), s, pid)


def mouth(name, z): e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = (0, 0, z); e.empty_display_size = .15


SL = -.62      # 屋面斜度（往 +Y 下坡），泛水用
# ---------- a：石砌抹灰 ----------
W, D, H = .80, .66, 1.12; a0 = set(bpy.data.objects)
for k, (w_, rz, off) in enumerate(((W, 0, (-W / 2, -D / 2)), (D, math.pi / 2, (W / 2, -D / 2)), (W, math.pi, (W / 2, D / 2)), (D, -math.pi / 2, (-W / 2, D / 2)))):
    for o, z in ((K.rubble_wall('CH01a_Stone', w_, H + 1.3, WS, 40 + k, .15, .10, .20), -1.3), (K.plaster_shell('CH01a_Plaster', w_, H + .58, PL, 50 + k * 3, .028, .022, (), .03, -.010), -.60)):
        o.location = (off[0], off[1], z); o.rotation_euler.z = rz; bpy.context.view_layer.update(); hh(o)
box('CH01a_Core', (0, 0, -.12), (W - .12, D - .12, 2.35), MORT, 4)
for k, (g, z) in enumerate(((.045, H + .030), (.095, H + .098))): box('CH01a_Corbel', (0, 0, z), (W + 2 * g, D + 2 * g, .066), BR, 10, .007); K.set_tv(bpy.context.scene.objects[-1], [.45 + .2 * k] * len(bpy.context.scene.objects[-1].data.vertices))
zt = H + .13; box('CH01a_Inside', (0, 0, zt + .085), (W - .20, D - .20, .17), BLK, 2)
for sx in (-1, 0, 1):
    for sy in (-1, 1): bricks_ = box('CH01a_Leg', (sx * (W / 2 - .05), sy * (D / 2 - .04), zt + .10), (.11, .10, .20), BR, 4, .005); K.set_tv(bricks_, [R.random()] * len(bricks_.data.vertices))
box('CH01a_Slab', (0, 0, zt + .222), (W + .20, D + .22, .048), BR, 10, .007); K.set_tv(sc.objects[-1], [.3] * len(sc.objects[-1].data.vertices))
I = []; zr = zt + .46; pt = .165; s_ = .56      # 小雙坡：每側三排
for s in (-1, 1):
    for c_ in range(7):
        for r in range(3):
            for tub in (0, 1):
                if not tub and c_ == 6: continue
                x = -3 * pt + (c_ + (0 if tub else .5)) * pt; y = s * (.50 - r * .145); z = zr - abs(y) * .40 + (.045 if tub else .012) - .03; I.append(tile_at((x, y, z), (0, -s, .40), s_, (R.randrange(12, 15) if tub else R.randrange(15, 17)) if r == 0 else (R.randrange(8) if tub else R.randrange(8, 12))))
for k in range(9): x = -.52 + k * .118; I.append(tile_at((x, 0, zr - .035 + .03 * (abs(x) / .5) ** 3), (1, 0, 0), .62, R.randrange(8)))
tiles('CH01a_Cap', I)
bm = bmesh.new(); vs = [bm.verts.new((x, y, z)) for x in (-W / 2 - .05, W / 2 + .05) for y, z in ((-D / 2 - .06, zt + .24), (D / 2 + .06, zt + .24), (0, zr - .03))]; bm.faces.new(vs[:3]); bm.faces.new(vs[3:][::-1])
for i, j in ((0, 1), (1, 2), (2, 0)): bm.faces.new((vs[i], vs[i + 3], vs[j + 3], vs[j]))
hh(K.mesh_obj(bm, 'CH01a_Fill', MORT, False)); mouth('MOUTH_a', zt + .13)
# ---------- b：舊青磚 ----------
W, D, H = .62, .52, 1.06; box('CH01b_Mortar', (0, 0, (H - 1.3) / 2 - .01), (W - .040, D - .040, H + 1.3), MORT, 6, .002)
bricks('CH01b_Brick', W, D, -1.3, H - .07, BR); bricks('CH01b_Top', W, D, H - .07, H + .078, BR, grow=lambda t: .022 + .042 * (t > .5)); box('CH01b_TopFill', (0, 0, H - .01), (W, D, .13), MORT, 4, .002); box('CH01b_Inside', (0, 0, H + .066), (W - .22, D - .22, .02), BLK, 2)
zt = H + .078; I = []
for sx in (-1, 1): o = box('CH01b_Prop', (sx * .235, 0, zt + .06), (.085, D * .86, .12), BR, 4, .005); K.set_tv(o, [R.random()] * len(o.data.vertices))
for s in (-1, 1):      # 兩排板瓦斜搭成「人」字
    for k in range(3):
        for q in range(2): I.append(tile_at((-.21 + .21 * k, s * (.30 - q * .125), zt + .125 + q * .085), (0, -s, .70), .98, R.randrange(8, 12), math.pi))
for k in range(4): I.append(tile_at((-.36 + .18 * k, 0, zt + .315), (1, 0, 0), .86, R.randrange(8)))
tiles('CH01b_Cap', I); mouth('MOUTH_b', zt + .08)
# ---------- c：陶管 ----------
W, D, H = .46, .42, .26; box('CH01c_Mortar', (0, 0, (H - 1.1) / 2 - .01), (W - .040, D - .040, H + 1.1), MORT, 6, .002); bricks('CH01c_Brick', W, D, -1.1, H, BR); box('CH01c_Bed', (0, 0, H + .012), (W * .92, D * .92, .05), MORT, 6, .010)
for k, (z, r) in enumerate(((H + .02, .150), (H + .355, .138))): lathe('CH01c_Pipe', [(r * .94, 0), (r, .02), (r * .985, .10), (r * .97, .28), (r * 1.0, .325), (r * 1.13, .338), (r * 1.15, .365), (r * 1.12, .385), (r * .96, .388), (r * .84, .37), (r * .82, .05)], CL, 3 + k * 5, loc=(R.gauss(0, .006), R.gauss(0, .006), z))
zt = H + .74; lathe('CH01c_Inside', [(.001, 0), (.118, .0)], BLK, 1, 24, (0, 0, zt - .06))
for a in (.4, 2.5, 4.6): o = box('CH01c_Pebble', (math.cos(a) * .118, math.sin(a) * .118, zt + .030), (.06, .055, .075), BR, 3, .010); K.set_tv(o, [R.random()] * len(o.data.vertices))
lathe('CH01c_Lid', [(.001, .085), (.07, .080), (.16, .045), (.215, .0), (.222, -.018), (.205, -.016), (.15, .022), (.001, .055)], CL, 9, 40, (0.01, 0, zt + .075)); mouth('MOUTH_c', zt + .03)

for k in 'abc':
    e = bpy.data.objects.new('CH01' + k + '_Chimney', None); sc.collection.objects.link(e)
    for o in [o for o in sc.objects if o is not e and o.parent is None and (o.name.startswith('CH01' + k) or o.name == 'MOUTH_' + k)]: o.parent = e
dg = bpy.context.evaluated_depsgraph_get(); T = {}
for i in dg.object_instances:
    if i.object.type == 'MESH': k = (i.parent.name if i.parent else i.object.name)[:5]; T[k] = T.get(k, 0) + sum(len(p.vertices) - 2 for p in i.object.data.polygons)
print('CH01 TRIS', T, flush=True)
if 'save' in AV: bpy.ops.wm.save_as_mainfile(filepath=OUT + f'CH01_Chimney_{TAG}.blend', compress=True)
# ---------- 預覽：三款插在一片斜瓦面上 ----------
for k, x in (('a', -1.9), ('b', 0), ('c', 1.7)): bpy.data.objects[f'CH01{k}_Chimney'].location = (x, 0, 0)
bpy.ops.mesh.primitive_plane_add(size=1); g = bpy.context.object; g.scale = (7, 4, 1); g.rotation_euler = (math.atan(SL), 0, 0); g.location.z = -.09; gm = bpy.data.materials.new('G'); N, L, B = K.nodes(gm); B.inputs['Base Color'].default_value = (.03, .028, .025, 1); g.data.materials.append(gm); I = []; n_ = math.hypot(1, SL)
for r in range(16):
    for c_ in range(24):
        for tub in (0, 1):
            y = 1.75 - r * .185 / n_ * 1.12; x = -3.3 + (c_ + (0 if tub else .5)) * .29
            if any(abs(x - q) < w2 - .06 and abs(y) < .16 for q, w2 in ((-1.9, .42), (0, .33), (1.7, .25))): continue
            I.append(tile_at((x, y, y * SL - .06 + (.07 if tub else .01)), (0, -1, -SL), .97, R.randrange(8) if tub else R.randrange(8, 12)))
tiles('PREV_Roof', I)
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.46, .62, .86, 1)
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(46), 0, math.radians(150))); bpy.context.object.data.energy = 4.6; bpy.context.object.data.angle = .026
sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
for d in pr.devices: d.use = True
sc.cycles.device = 'GPU'
def shot(n, loc, tgt, ln, res):
    bpy.ops.object.camera_add(location=loc); c = bpy.context.object; c.data.lens = ln; c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = OUT + f'CH01_{TAG}_{n}.png'; bpy.ops.render.render(write_still=True)
shot('all', (1.4, 7.2, 2.0), (-.1, 0, .55), 42, (1800, 1000))
for k, x in (('a', -1.9), ('b', 0), ('c', 1.7)): shot(k, (x + 1.1, 2.7, 1.5), (x, 0, .62), 40, (800, 900))
print('CH01 DONE')
