# ST09 土地祠祈願架＋故事那張祈願條 v001（序章：祠前插滿了香…起身時，石頭底下露出一角紙，是誰塞的祈願條，字已經被雨泡糊了，只剩兩個字還看得清楚：「回來」）
#   祈願架：兩根灰木柱（1.4 m 寬）、兩根竹竿＋一條垂下的麻繩，掛約 45 條紅紙條／紅布條（多數褪成粉紅、淡橘）、幾塊小木牌
#   ST09_KeySlip：放進村子時取代 ST01 神石底下那張沒字的紙條
#   座標：架子底面中心＝原點，沿 X，正面朝 −Y（跟 ST01 一樣），Z 往上；先跑 `python st09_text.py`
#   blender -b --factory-startup -P st09_slips.py -- [save] [render] [tag=v001]
import bpy, sys, math, random, bmesh
from mathutils import Vector
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
OUT = 'D:/chengtian/4-素材與快取/a1-scene/story/ST09_wish_slips/'; AV = sys.argv
TAG = next((a[4:] for a in AV if a.startswith('tag=')), 'v001')
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
R = random.Random(909); sc = bpy.context.scene
PX, H1, H2 = .70, 1.36, 1.02                     # 柱子 x、上竹竿高、下竹竿高

# ---------- 材質 ----------
PW = K.old_wood('ST9_PostWood', 'Z', ((.030, .027, .022), (.095, .085, .07), (.19, .17, .14)), 1.5); K.mossify(PW, .35, .4, 0)
BA = bpy.data.materials.new('ST9_Bamboo'); N, L, B = K.nodes(BA)                # 曬乾的老竹竿：黃褐、有節、竹皮縱紋
ob = N.new('ShaderNodeTexCoord').outputs['Object']
c = K.ramp(N, L, K.nz(N, L, 1, 6, .6, (1, 40, 40), ob), [(.3, (.12, .095, .055)), (.7, (.24, .19, .11))])
sx = N.new('ShaderNodeSeparateXYZ'); L.new(ob, sx.inputs[0]); nod = K.mth(N, L, 'SINE', K.mth(N, L, 'MULTIPLY', sx.outputs['X'], 2 * math.pi / .32))
c = K.mix(N, L, K.mask(N, L, nod, .985, 1.0), c, (.08, .055, .025))                    # 竹節
c = K.mix(N, L, K.mask(N, L, K.nz(N, L, 3, 5, .6, None, ob), .6, .75), c, (.12, .11, .09))   # 雨水灰斑
L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .55
HM = bpy.data.materials.new('ST9_Hemp'); N, L, B = K.nodes(HM)
L.new(K.ramp(N, L, K.nz(N, L, 120, 4, .6), [(.3, (.16, .12, .07)), (.7, (.34, .27, .17))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95

def slip_mat(name):
    """紙條／布條：顏色存在每條的 col 屬性（新的大紅、褪色粉紅、淡橘、泛黃紙）；被雨洗過的水漬、淡掉的墨、薄紙透光"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m)
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'col'
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'; su = N.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs['UV'], su.inputs[0])
    c = K.mix(N, L, 1, at.outputs['Color'], K.ramp(N, L, K.nz(N, L, 18, 6, .65), [(.3, (.78, .78, .8)), (.7, (1.15, 1.12, 1.08))]), 'MULTIPLY')
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 6, 4, .6), .58, .7), .6), c, (.62, .52, .40))          # 雨水把顏色洗淡的地方
    edge = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ABSOLUTE', K.mth(N, L, 'SUBTRACT', su.outputs['X'], .5)), .3, .5))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, edge), .35), c, (.2, .1, .07))                      # 邊緣髒
    ink = K.mth(N, L, 'MULTIPLY', edge, K.mask(N, L, K.nz(N, L, 1, 4, .6, (1, 3, 1), uv.outputs['UV']), .55, .7))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', ink, .45), c, (.06, .03, .03))                                                 # 淡掉的墨字
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .9
    B.inputs['Subsurface Weight'].default_value = .25; B.inputs['Subsurface Radius'].default_value = (.01, .004, .003); B.inputs['Subsurface Scale'].default_value = .02
    L.new(K.bump(N, L, K.nz(N, L, 40, 5, .6), .25, .002), B.inputs['Normal'])
    m.use_backface_culling = False
    return m
SM = slip_mat('ST9_Slip')
TG = K.old_wood('ST9_TagWood', 'Z', ((.05, .035, .02), (.16, .11, .065), (.30, .22, .14)), 1.0)
RS = bpy.data.materials.new('ST9_RedString'); N, L, B = K.nodes(RS); B.inputs['Base Color'].default_value = (.28, .025, .02, 1); B.inputs['Roughness'].default_value = .85

# ---------- 柱子、竹竿、麻繩 ----------
for x in (-PX, PX):
    o = K.hewn_box('ST09_Post', (x, 0, .6), (.11, .11, 1.8), PW, (0, 0, R.uniform(-.2, .2)), .6); o.location.z = .6        # 下面 .3 埋在土裡
def tube(name, pts, r, mat, NU=10):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
    cu.bevel_depth = r; cu.bevel_resolution = 2; cu.use_fill_caps = True
    o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); cu.materials.append(mat)
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.convert(target='MESH'); o.select_set(False)
    return o
for nm, z, r in (('ST09_PoleTop', H1, .016), ('ST09_PoleMid', H2, .014)):
    tube(nm, [(-PX - .12, -.07, z + .01), (0, -.07, z - .01), (PX + .12, -.07, z + .005)], r, BA)
SAG = lambda t: .80 + .03 * t - .20 * math.sin(math.pi * t)
rope = [(-PX + 1.4 * i / 30, -.07, SAG(i / 30)) for i in range(31)]
tube('ST09_Rope', rope, .006, HM)
for x in (-PX, PX):                                                                      # 柱子上綁竹竿的麻繩圈＋綁在柱頭的紅布
    for z in (H1, H2, .82):
        o = tube('ST09_Lash', [(x + .065 * math.cos(a), -.0 + .065 * math.sin(a), z - .02 + .04 * a / (6 * math.pi)) for a in [k * .4 for k in range(48)]], .004, HM)

# ---------- 紙條、布條 ----------
COLS = [((.22, .015, .012), 4), ((.30, .045, .035), 6), ((.42, .14, .11), 10), ((.48, .24, .18), 10), ((.50, .33, .22), 8), ((.46, .38, .26), 5)]   # 新紅…褪粉…淡橘…泛黃
CW = [c for c, w in COLS for _ in range(w)]
def slip(name, top, w, ln, seed, mat=SM, col=None, cloth=False):
    """一條：上面對摺一個小圈掛在竿上，往下垂；有一點捲、扭、隨風擺，下緣撕得不整齊"""
    b = bmesh.new(); nu, nv = 4, 22; vs = []; uvs = []
    sd = Vector((seed * 3.1, seed * 1.7, 0)); tw = R.uniform(-.8, .8); sway = R.uniform(-.12, .12); curl = R.uniform(.0, .025)
    tear = [R.uniform(.0, .03) for _ in range(nu)]; cr = R.uniform(.003, .007)
    for j in range(nv):
        t = j / (nv - 1); row = []
        for i in range(nu):
            u = i / (nu - 1); s = (u - .5) * w
            vl = t * ln - tear[i] * max(0, (t - .85) / .15)
            a = tw * t + .4 * K.fb(sd + Vector((0, t * 3, 0)), 1, 2)
            x = s * math.cos(a); y = s * math.sin(a) + curl * math.sin(math.pi * u) * (1 - .5 * t)
            off = Vector((sway * t * t * ln * 2, .03 * K.fb(sd + Vector((t * 2, 0, 0)), 1, 2) * t, 0))
            y += cr * K.fb(sd + Vector((u * 3, t * 10, 0)), 1, 2) * min(1, t * 6)   # 皺：揉過又被雨打濕
            p = top + Vector((x, y, -vl)) + off
            row.append(b.verts.new(p)); uvs.append((u, t))
        vs.append(row)
    for j in range(nv - 1):
        for i in range(nu - 1): b.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    o = K.mesh_obj(b, name, mat)
    me = o.data; uvl = me.uv_layers.new(name='UVMap')
    order = {v.co.to_tuple(5): k for k, v in enumerate(me.vertices)}
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index; uvl.data[li].uv = uvs[vi]
    ca = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); cc = col or R.choice(CW)
    for d in ca.data: d.color = (*cc, 1)
    s = o.modifiers.new('t', 'SOLIDIFY'); s.thickness = .0012 if cloth else .0006; s.offset = 0
    return o
n = 0
for z, x0, x1, step in ((H1, -PX + .08, PX - .08, .029), (H2, -PX + .08, PX - .08, .033)):
    x = x0
    while x < x1:
        w = R.uniform(.028, .048); ln = R.uniform(.16, .34) if z == H1 else R.uniform(.14, .28)
        if R.random() < .12: x += step; continue                                          # 幾個空位
        slip(f'ST09_Slip{n:02d}', Vector((x, -.07 + R.uniform(-.014, .014), z - .012)), w, ln, n, cloth=R.random() < .4); n += 1
        x += step * R.uniform(.8, 1.25)
for k in range(10):                                                                       # 掛在麻繩上的（跟著繩子垂）
    t = .08 + .84 * k / 9 + R.uniform(-.02, .02); x = -PX + 1.4 * t
    slip(f'ST09_Slip{n:02d}', Vector((x, -.07, SAG(t) - .008)), R.uniform(.03, .045), R.uniform(.14, .26), n); n += 1
# 小木牌（紅線吊著）
for k, (x, z) in enumerate(((-.5, H1), (-.12, H1), (.33, H1), (-.3, H2), (.48, H2), (.05, SAG(.54)))):
    ln = R.uniform(.05, .09)
    tube('ST09_TagString', [(x, -.07, z - .01), (x + .003, -.07, z - ln)], .0012, RS)
    K.hewn_box('ST09_Tag', (x + .003, -.07, z - ln - .04), (.038, .007, .075), TG, (0, 0, R.uniform(-.4, .4)), .2)
print('SLIPS', n)

# ---------- 故事那張：被雨泡過的泛黃紙條（放村子時取代 ST01 神石底下那張）----------
KM = bpy.data.materials.new('ST9_KeySlip'); N, L, B = K.nodes(KM)
c = K.ramp(N, L, K.nz(N, L, 9, 6, .65), [(.3, (.26, .20, .10)), (.7, (.40, .32, .18))])
c = K.mix(N, L, 1, c, K.ramp(N, L, K.nz(N, L, 4, 5, .6), [(.45, (1, 1, 1)), (.62, (.55, .45, .32))]), 'MULTIPLY')    # 水漬
c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 2.5, 3, .5), .56, .6), .8), c, (.12, .08, .04))   # 水漬圈的深邊      # 水漬圈
it = N.new('ShaderNodeTexImage'); it.image = bpy.data.images.load(OUT + 'ST09_keyslip_ink.png'); it.image.colorspace_settings.name = 'Non-Color'; it.extension = 'CLIP'
uvk = N.new('ShaderNodeUVMap'); uvk.uv_map = 'UVMap'; L.new(uvk.outputs['UV'], it.inputs['Vector'])
c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', it.outputs['Color'], .9), c, (.04, .03, .03))
L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .55            # 濕的，有一點光
B.inputs['Subsurface Weight'].default_value = .3; B.inputs['Subsurface Radius'].default_value = (.01, .006, .003); B.inputs['Subsurface Scale'].default_value = .02
L.new(K.bump(N, L, K.nz(N, L, 70, 4, .6), .2, .002), B.inputs['Normal'])
b = bmesh.new(); nu, nv = 4, 12; vs = []; uvs = []
for j in range(nv):
    t = j / (nv - 1); row = []
    for i in range(nu):
        u = i / (nu - 1); p = Vector(((u - .5) * .036, -t * .11, .0012 + .0025 * (1 + math.sin(t * 9)) * max(0, min(1, (t - .45) * 5)) + .0015 * K.fb((u * 3, t * 4, 2), 1, 2)))
        row.append(b.verts.new(p)); uvs.append((u, 1 - t))
    vs.append(row)
for j in range(nv - 1):
    for i in range(nu - 1): b.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
ko = K.mesh_obj(b, 'ST09_KeySlip', KM); me = ko.data; uvl = me.uv_layers.new(name='UVMap')
for poly in me.polygons:
    for li in poly.loop_indices: uvl.data[li].uv = uvs[me.loops[li].vertex_index]
ko.location = (1.3, -.3, 0)

# ---------- 只給渲染看 ----------
GD = bpy.data.materials.new('REF_GroundM'); N, L, B = K.nodes(GD); L.new(K.ramp(N, L, K.nz(N, L, 3, 6, .65), [(.3, (.06, .055, .03)), (.7, (.15, .13, .08))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95
bb = bmesh.new(); bmesh.ops.create_grid(bb, x_segments=2, y_segments=2, size=3); K.mesh_obj(bb, 'REF_Ground', GD)

dg = bpy.context.evaluated_depsgraph_get()
print('TRIS', sum(sum(len(f.vertices) - 2 for f in o.evaluated_get(dg).data.polygons) for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('ST09')))
if 'save' in AV: bpy.ops.wm.save_as_mainfile(filepath=OUT + f'ST09_WishSlips_{TAG}.blend', compress=True)
if 'render' in AV:
    sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.62, .7, .85, 1); bg.inputs[1].default_value = .9
    bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 3.2; s.data.color = (1, .88, .74); s.data.angle = .03; s.rotation_euler = (math.radians(60), 0, math.radians(-30))
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 128; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for x in p.devices: x.use = True
    sc.cycles.device = 'GPU'; bpy.ops.object.camera_add(); c = bpy.context.object; sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = 1500, 1000
    for nm, loc, tg, ln in (('front', (0, -3.6, 1.1), (0, 0, .95), 35), ('q', (2.2, -2.4, 1.5), (0, 0, 1.0), 35), ('close', (-.15, -.75, 1.25), (-.2, -.07, 1.15), 45), ('key', (1.3, -.45, .25), (1.3, -.36, 0), 50)):
        c.location = loc; c.data.lens = ln; c.rotation_euler = (Vector(tg) - c.location).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = OUT + f'ST09_{TAG}_{nm}.png'; bpy.ops.render.render(write_still=True)
print('ST09 DONE')
