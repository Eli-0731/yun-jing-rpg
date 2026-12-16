# ST03 村口三根燈柱 v001（故事：村口立著三根燈柱，前兩盞是普通油燈；第三盞燈罩是青銅的，紋路看不出是字還是花，裡面沒有油，卻一直亮著淡淡的青光）
#   照 three-view.png：方石座＋倒角、方石柱、蓮瓣柱頭；六角青銅燈罩（上帶卷草／中板團花／下帶卷葉，真的鏤空）、翹角六角頂、蓮苞寶頂；銅綠積在凹處
#   先跑 python st03_pattern.py 產生鏤空遮罩
#   blender -b --factory-startup -P st03_lamps.py -- [save] [render]
import bpy, sys, math, random, bmesh
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
OUT = 'D:/chengtian/4-素材與快取/a1-scene/story/ST03_bronze_lamp/'; AV = sys.argv
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
R = random.Random(1203); sc = bpy.context.scene


def loadmask(nm):
    im = bpy.data.images.load(OUT + f'ST03_pierce_{nm}.png'); w, h = im.size; px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px)
    return px.reshape(h, w, 4)[:, :, 0].copy()        # 第 0 列＝圖的最下面


MK = {n: loadmask(n) for n in ('top', 'mid', 'bot')}

# ---------- 材質 ----------
ST = K.stone('ST3_Stone', ((.11, .10, .085), (.32, .30, .26)), .10, .7, .6, 90)
BZ = bpy.data.materials.new('ST3_Bronze'); N, L, B = K.nodes(BZ)
geo = N.new('ShaderNodeNewGeometry')
cav = K.mask(N, L, geo.outputs['Pointiness'], .52, .47)                                  # 凹處
ver = K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', cav, .75), K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 9, 6, .65), .45, .62), .7), True)
ver = K.mth(N, L, 'MAXIMUM', ver, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 40, 4, .6), .55, .6), .8))      # 細碎銅綠斑
ver = K.mth(N, L, 'SUBTRACT', K.mth(N, L, 'ADD', ver, .5), K.mth(N, L, 'MULTIPLY', K.mask(N, L, geo.outputs['Pointiness'], .53, .6), .8), True)     # r4：大多是銅綠，只有凸邊磨出銅色
metal = K.ramp(N, L, K.nz(N, L, 20, 5, .6), [(.3, (.16, .09, .04)), (.7, (.36, .22, .10))])
patina = K.ramp(N, L, K.nz(N, L, 30, 5, .6), [(.3, (.035, .075, .06)), (.7, (.10, .19, .15))])
L.new(K.mix(N, L, ver, metal, patina), B.inputs['Base Color'])
L.new(K.mth(N, L, 'SUBTRACT', 1, ver), B.inputs['Metallic'])
L.new(K.mth(N, L, 'ADD', .32, K.mth(N, L, 'MULTIPLY', ver, .5)), B.inputs['Roughness'])
L.new(K.bump(N, L, K.nz(N, L, 60, 6, .6), .25, .002), B.inputs['Normal'])
GL = bpy.data.materials.new('ST3_Glow'); N, L, B = K.nodes(GL)                          # 燈罩裡：沒有油、自己亮的淡青光
B.inputs['Base Color'].default_value = (.05, .12, .10, 1); B.inputs['Roughness'].default_value = .6
B.inputs['Emission Color'].default_value = (.20, .85, .62, 1)
L.new(K.mth(N, L, 'ADD', .25, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 6, 3, .5), .35)), B.inputs['Emission Strength'])
WD = K.old_wood('ST3_Wood')
PP = bpy.data.materials.new('ST3_Paper'); N, L, B = K.nodes(PP)                          # 油燈紙罩
L.new(K.ramp(N, L, K.nz(N, L, 15, 6, .6), [(.3, (.62, .48, .30)), (.7, (.80, .66, .42))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .8
B.inputs['Emission Color'].default_value = (1, .45, .14, 1)
L.new(K.mth(N, L, 'ADD', .45, K.mth(N, L, 'MULTIPLY', K.nz(N, L, 4, 3, .5), .3)), B.inputs['Emission Strength'])
try: B.inputs['Transmission Weight'].default_value = .3
except KeyError: pass
PP.use_backface_culling = False


def box(name, c, s, mat, chip=.6, seed=1):
    o = K.cut_stone(name, s, mat, seed, chip, .02); o.location = c; return o


# ---------- 石柱（三根一樣） ----------
def post(X, seed):
    box('ST03_Plinth', (X, 0, .18), (.52, .52, .36), ST, .9, seed)
    box('ST03_PlinthTop', (X, 0, .40), (.42, .42, .08), ST, .5, seed + 1)
    box('ST03_Shaft', (X, 0, 1.15), (.22, .22, 1.42), ST, .35, seed + 2)
    box('ST03_CapBase', (X, 0, 1.885), (.27, .27, .05), ST, .3, seed + 3)
    box('ST03_Cap', (X, 0, 1.96), (.30, .30, .10), ST, .3, seed + 4)
    box('ST03_CapTop', (X, 0, 2.03), (.33, .33, .04), ST, .3, seed + 5)
    for f in range(4):                                                                     # 蓮瓣：每面 3 瓣
        a = f * math.pi / 2; n = Vector((math.cos(a), math.sin(a), 0)); t = Vector((-n.y, n.x, 0))
        for k in (-1, 0, 1):
            b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=16, v_segments=10, radius=1)
            for v in b.verts:
                v.co = Vector((v.co.x * .042, max(v.co.y, -.2) * .018, v.co.z * .05))
                if v.co.z > 0: v.co.x *= 1 - .6 * (v.co.z / .05) ** 2                          # 瓣尖
            o = K.mesh_obj(b, 'ST03_Petal', ST)
            o.location = Vector((X, 0, 1.96)) + n * .15 + t * k * .092; o.rotation_euler = (0, 0, a - math.pi / 2)


# ---------- 翹角屋頂（n 邊） ----------
def roof(name, X, z0, ns, r0, r1, h, lift, mat, th=.014, ph=0.):
    b = bmesh.new(); NU, NT = 24, 18; rows = []
    for it in range(NT + 1):
        t = it / NT; row = []
        for k in range(ns):
            for iu in range(NU):
                s = iu / NU; a0 = ph + k * 2 * math.pi / ns; a1 = a0 + 2 * math.pi / ns
                p0 = Vector((math.cos(a0), math.sin(a0))); p1 = Vector((math.cos(a1), math.sin(a1))); q = p0.lerp(p1, s)
                rr = r0 * (1 - t) + r1 * t; ss = abs(2 * s - 1)
                z = z0 + h * t ** 1.8 + lift * ss ** 4 * (1 - t) ** 2.2
                rr *= 1 + .10 * ss ** 4 * (1 - t) ** 2                                            # 角往外伸
                row.append(b.verts.new((X + q.x * rr, q.y * rr, z)))
        rows.append(row)
    M = len(rows[0])
    for r0_, r1_ in zip(rows, rows[1:]):
        for k in range(M): b.faces.new((r0_[k], r0_[(k + 1) % M], r1_[(k + 1) % M], r1_[k]))
    o = K.mesh_obj(b, name, mat); m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = th; m.offset = -1
    for k in range(ns):                                                                     # 脊：沿著角
        a = ph + k * 2 * math.pi / ns; pts = []
        for it in range(NT + 1):
            t = it / NT; rr = (r0 * (1 - t) + r1 * t) * (1 + .10 * (1 - t) ** 2); pts.append(Vector((X + math.cos(a) * rr, math.sin(a) * rr, z0 + h * t ** 1.8 + lift * (1 - t) ** 2.2 + .012)))
        cu = bpy.data.curves.new('rg', 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
        cu.bevel_depth = .007; cu.use_fill_caps = True; cu.bevel_resolution = 2
        ro = bpy.data.objects.new(name + 'Ridge', cu); bpy.context.collection.objects.link(ro); ro.data.materials.append(mat)


def lathe(name, X, prof, mat, seg=32, rib=0, ribamp=0.):
    b = bmesh.new(); rows = []
    for (r, z) in prof:
        row = []
        for k in range(seg):
            a = 2 * math.pi * k / seg; rr = r * (1 + ribamp * (abs(math.cos(a * rib / 2)) ** 3 - .3) if rib else 1)
            row.append(b.verts.new((X + math.cos(a) * rr, math.sin(a) * rr, z)))
        rows.append(row)
    for r0, r1 in zip(rows, rows[1:]):
        for k in range(seg): b.faces.new((r0[k], r0[(k + 1) % seg], r1[(k + 1) % seg], r1[k]))
    return K.mesh_obj(b, name, mat)


# ---------- 青銅燈罩 ----------
def pierce(b, A, Bv, z0, z1, mk, res):
    """一面鏤空板：A→B 沿邊、z0→z1 高；遮罩白的格子留下"""
    h, w = mk.shape; nu = res; nv = max(4, int(res * (z1 - z0) / (Bv - A).length)); vs = {}
    def V(i, j):
        if (i, j) not in vs: p = A.lerp(Bv, i / nu); vs[(i, j)] = b.verts.new((p.x, p.y, z0 + (z1 - z0) * j / nv))
        return vs[(i, j)]
    for i in range(nu):
        for j in range(nv):
            u, v = (i + .5) / nu, (j + .5) / nv
            if mk[min(h - 1, int(v * h)), min(w - 1, int(u * w))] > .5: b.faces.new((V(i, j), V(i + 1, j), V(i + 1, j + 1), V(i, j + 1)))


def bronze_lamp(X):
    r = .27; Z0 = 2.05; zb, zm, zt = .075, .23, .075; ph = math.pi / 6
    C = [Vector((X + math.cos(ph + k * math.pi / 3) * r, math.sin(ph + k * math.pi / 3) * r)) for k in range(6)]
    b = bmesh.new()
    for k in range(6):
        A, Bv = C[k], C[(k + 1) % 6]; z = Z0
        for nm, hh in (('bot', zb), ('mid', zm), ('top', zt)):
            pierce(b, A, Bv, z, z + hh, MK[nm], 200); z += hh
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6)
    for _ in range(4):                                                                     # 鋸齒邊磨順：只動開口邊上的點
        bd = [v for v in b.verts if any(e.is_boundary for e in v.link_edges)]
        bmesh.ops.smooth_vert(b, verts=bd, factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    o = K.mesh_obj(b, 'ST03_BronzeShade', BZ); m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = .007; m.offset = 0
    ZT = Z0 + zb + zm + zt
    for k in range(6):                                                                     # 角柱
        p = C[k] * 1.0; bb = bmesh.new(); bmesh.ops.create_cube(bb, size=1); bmesh.ops.scale(bb, vec=(.024, .024, ZT - Z0 + .01), verts=bb.verts)
        o = K.mesh_obj(bb, 'ST03_BronzePost', BZ); o.location = (p.x, p.y, (Z0 + ZT) / 2); o.rotation_euler.z = ph + k * math.pi / 3
        bv = o.modifiers.new('b', 'BEVEL'); bv.width = .004; bv.segments = 2
    for zz, rr, hh in ((Z0 - .02, r + .03, .03), (Z0 + zb, r + .005, .012), (Z0 + zb + zm, r + .005, .012), (ZT + .01, r + .025, .025)):     # 橫框、底座、頂框
        lathe('ST03_BronzeRing', X, [(rr * .96, zz - hh / 2), (rr, zz - hh / 2 + .004), (rr, zz + hh / 2 - .004), (rr * .96, zz + hh / 2)], BZ, 6).rotation_euler.z = 0
    for o in [o for o in bpy.data.objects if o.name.startswith('ST03_BronzeRing')]:
        pass
    # 六角 lathe 的角要對上燈罩的角
    for o in bpy.data.objects:
        if o.name.startswith('ST03_BronzeRing') and 'rot' not in o:
            o['rot'] = 1; me = o.data
            for v in me.vertices:
                p = Vector((v.co.x - X, v.co.y)); p.rotate(Matrix.Rotation(ph, 2)); v.co.x, v.co.y = X + p.x, p.y
    lathe('ST03_BronzeBase', X, [(.0, Z0 - .05), (.10, Z0 - .05), (.16, Z0 - .035), (.17, Z0 - .035)], BZ, 6)
    gb = bmesh.new()                                                                       # 裡面發光的內罩
    bmesh.ops.create_cone(gb, cap_ends=True, segments=6, radius1=r * .78, radius2=r * .78, depth=zb + zm + zt - .02)
    o = K.mesh_obj(gb, 'ST03_GlowCore', GL, smooth=False); o.location = (X, 0, (Z0 + ZT) / 2); o.rotation_euler.z = ph
    bpy.ops.object.light_add(type='POINT', location=(X, 0, (Z0 + ZT) / 2)); l = bpy.context.object; l.name = 'ST03_GlowLight'
    l.data.energy = 6; l.data.color = (.3, 1, .75); l.data.shadow_soft_size = .15
    roof('ST03_BronzeRoof', X, ZT + .022, 6, .40, .07, .17, .035, BZ, .02, ph)
    zr = ZT + .022 + .17
    lathe('ST03_Finial', X, [(.075, zr - .01), (.08, zr + .01), (.045, zr + .035), (.05, zr + .045), (.065, zr + .075), (.07, zr + .10), (.055, zr + .13), (.03, zr + .155), (.008, zr + .175), (0, zr + .18)], BZ, 48, 8, .18)


# ---------- 普通油燈 ----------
def oil_lamp(X, seed):
    w, Z0, H = .30, 2.05, .44; c = Vector((X, 0, 0))
    K.hewn_box('ST03_OilBase', (X, 0, Z0 - .01), (w + .06, w + .06, .03), WD)
    K.hewn_box('ST03_OilTop', (X, 0, Z0 + H + .01), (w + .05, w + .05, .03), WD)
    for sx in (-1, 1):
        for sy in (-1, 1):
            K.hewn_box('ST03_OilPost', (X + sx * w / 2, sy * w / 2, Z0 + H / 2), (.028, .028, H), WD)
    for f in range(4):
        a = f * math.pi / 2; n = Vector((math.cos(a), math.sin(a), 0)); t = Vector((-n.y, n.x, 0))
        bb = bmesh.new(); bmesh.ops.create_grid(bb, x_segments=8, y_segments=12, size=.5)
        for v in bb.verts:
            u, vv = v.co.x, v.co.y; v.co = c + n * (w / 2 - .004) + t * u * (w - .02) + Vector((0, 0, Z0 + H / 2 + vv * (H - .02))) + n * .002 * math.sin(vv * 30)
        K.mesh_obj(bb, 'ST03_OilPaper', PP)
        for zz in (Z0 + H * .33, Z0 + H * .66):                                             # 紙罩上的細木格
            K.hewn_box('ST03_OilBar', tuple(c + n * (w / 2 + .004) + Vector((0, 0, zz))), (.012 if abs(n.x) > .5 else w, w if abs(n.x) > .5 else .012, .012), WD)
    bpy.ops.object.light_add(type='POINT', location=(X, 0, Z0 + H * .45)); l = bpy.context.object; l.name = 'ST03_OilLight'
    l.data.energy = 12; l.data.color = (1, .55, .22); l.data.shadow_soft_size = .08
    roof('ST03_OilRoof', X, Z0 + H + .025, 4, .32, .05, .12, .03, WD, .016, math.pi / 4)
    lathe('ST03_OilKnob', X, [(.04, Z0 + H + .14), (.045, Z0 + H + .16), (.025, Z0 + H + .20), (0, Z0 + H + .215)], WD, 16)


XS = (-5.2, -2.6, 0.0)          # 沿路排：前兩盞油燈，第三盞青銅燈
post(XS[0], 11); oil_lamp(XS[0], 1)
post(XS[1], 21); oil_lamp(XS[1], 2)
post(XS[2], 31); bronze_lamp(XS[2])

# 地面：石板路邊的土
GR = bpy.data.materials.new('ST3_Ground'); N, L, B = K.nodes(GR)
L.new(K.ramp(N, L, K.nz(N, L, 5, 6, .65), [(.3, (.06, .05, .035)), (.7, (.14, .12, .085))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .9
L.new(K.bump(N, L, K.nz(N, L, 25, 6, .6), .4, .01), B.inputs['Normal'])
b = bmesh.new(); bmesh.ops.create_grid(b, x_segments=60, y_segments=30, size=1)
for v in b.verts: v.co = Vector((-2.6 + v.co.x * 9, v.co.y * 5, .015 * K.fb((v.co.x * 9, v.co.y * 5, 0), .7, 3)))
K.mesh_obj(b, 'ST03_Ground', GR)

dg = bpy.context.evaluated_depsgraph_get(); print('TRIS', sum(sum(len(f.vertices) - 2 for f in o.evaluated_get(dg).data.polygons) for o in bpy.data.objects if o.type == 'MESH'))
if 'save' in AV: bpy.ops.wm.save_as_mainfile(filepath=OUT + 'ST03_VillageLamps_' + next((a[4:] for a in AV if a.startswith('tag=')), 'v001') + '.blend', compress=True)
TAG = next((a[4:] for a in AV if a.startswith('tag=')), 'v001')
if 'render' in AV:
    bpy.ops.mesh.primitive_cylinder_add(radius=.18, depth=1.75, location=(.9, -.9, .875)); bpy.context.object.data.materials.append(bpy.data.materials.new('p'))
    sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND')
    bpy.ops.object.light_add(type='SUN'); s = bpy.context.object
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 128; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for x in p.devices: x.use = True
    sc.cycles.device = 'GPU'; bpy.ops.object.camera_add(); c = bpy.context.object; sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = 1400, 1000
    for mode in ('day', 'dusk'):
        if mode == 'day':
            bg.inputs[0].default_value = (.62, .76, .95, 1); bg.inputs[1].default_value = 1.0; s.data.energy = 4.5; s.data.color = (1, .95, .86); s.data.angle = .012; s.rotation_euler = (math.radians(50), 0, math.radians(-35))
            shots = (('front', (0, -4.2, 1.5), (0, 0, 1.35), 35), ('head', (.75, -1.05, 2.55), (0, 0, 2.3), 45), ('q', (1.6, -2.6, 2.4), (0, 0, 1.6), 30))
        else:
            bg.inputs[0].default_value = (.06, .08, .16, 1); bg.inputs[1].default_value = .5; s.data.energy = .25; s.data.color = (1, .55, .35); s.rotation_euler = (math.radians(86), 0, math.radians(-120))
            shots = (('row', (2.4, -5.0, 1.7), (-2.6, 0, 1.6), 30), ('dhead', (.75, -1.05, 2.55), (0, 0, 2.3), 45))
        for nm, loc, tg, ln in shots:
            c.location = loc; c.data.lens = ln; c.rotation_euler = (Vector(tg) - c.location).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = OUT + f'ST03_{TAG}_{nm}.png'; bpy.ops.render.render(write_still=True)
print('ST03 DONE')
