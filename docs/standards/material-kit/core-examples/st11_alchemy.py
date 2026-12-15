# ST11 竹屋前煉藥角 v001（第一章：柳知微住在村東的竹屋……教她怎麼採溪邊的草藥，怎麼煉一爐調息散）
#   竹棚（四根老竹柱、剖半竹片屋面、後高前低）＋泥磚灶上三足青銅小丹爐、工作桌（藥束、藥罐、小銅秤、藥包）、
#   石臼木杵（樹墩上）、竹架三層竹匾曬藥、棚樑吊藥束、藥簍、矮凳、木炭、柴
#   座標：底面中心＝原點，正面朝 −Y（朝巷子），背面靠房子；放村裡 H11（巷4）門口左前方
#   blender -b --factory-startup -P st11_alchemy.py -- [save] [render] [tag=v001]
import bpy, sys, math, random, bmesh
from mathutils import Vector, Matrix
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
OUT = 'D:/chengtian/4-素材與快取/a1-scene/story/ST11_alchemy_corner/'; AV = sys.argv
TAG = next((a[4:] for a in AV if a.startswith('tag=')), 'v001')
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
R = random.Random(1111); sc = bpy.context.scene

def lathe(name, prof, mat, n=36):
    b = bmesh.new(); rings = []
    for r, z in prof:
        rings.append([b.verts.new((0, 0, z))] if r < 1e-5 else [b.verts.new((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z)) for k in range(n)])
    for a, c in zip(rings, rings[1:]):
        if len(a) == 1 and len(c) == 1: continue
        for k in range(n):
            if len(a) == 1: b.faces.new((a[0], c[k], c[(k + 1) % n]))
            elif len(c) == 1: b.faces.new((a[k], a[(k + 1) % n], c[0]))
            else: b.faces.new((a[k], a[(k + 1) % n], c[(k + 1) % n], c[k]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces); return K.mesh_obj(b, name, mat)
def tube(name, pts, r0, r1, mat, nu=10, cap=True):
    b = bmesh.new(); rings = []; n = len(pts); pts = [Vector(p) for p in pts]
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized(); u = d.orthogonal().normalized(); v = d.cross(u); r = r0 + (r1 - r0) * i / (n - 1)
        rings.append([b.verts.new(p + r * (math.cos(2 * math.pi * k / nu) * u + math.sin(2 * math.pi * k / nu) * v)) for k in range(nu)])
    for a, c in zip(rings, rings[1:]):
        for k in range(nu): b.faces.new((a[k], a[(k + 1) % nu], c[(k + 1) % nu], c[k]))
    if cap: b.faces.new(rings[0][::-1]); b.faces.new(rings[-1])
    return K.mesh_obj(b, name, mat)
def btube(name, p0, p1, r, mat, node=.34, nu=12):
    """竹竿：每 node 一個節，節上微微鼓起一圈"""
    p0 = Vector(p0); p1 = Vector(p1); L_ = (p1 - p0).length; n = max(2, int(L_ / .025)); ph = R.uniform(0, node); pts = []; rs = []
    for i in range(n + 1):
        t = i / n; d = (t * L_ + ph) % node; pts.append(p0.lerp(p1, t)); rs.append(r * (1 + .10 * math.exp(-((min(d, node - d)) / .012) ** 2)))
    b = bmesh.new(); rings = []; dv = (p1 - p0).normalized(); u = dv.orthogonal().normalized(); v = dv.cross(u)
    for p, rr in zip(pts, rs): rings.append([b.verts.new(p + rr * (math.cos(2 * math.pi * k / nu) * u + math.sin(2 * math.pi * k / nu) * v)) for k in range(nu)])
    for a, c in zip(rings, rings[1:]):
        for k in range(nu): b.faces.new((a[k], a[(k + 1) % nu], c[(k + 1) % nu], c[k]))
    b.faces.new(rings[0][::-1]); b.faces.new(rings[-1]); o = K.mesh_obj(b, name, mat); K.set_tv(o, [R.random()] * len(o.data.vertices)); return o
def weave_mat(name, lo, hi, plane='XY', scale=60):
    """竹編：一經一緯上下交錯（棋盤決定哪條在上），每條篾片深淺不同"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    sx = N.new('ShaderNodeSeparateXYZ'); L.new(ob, sx.inputs[0])
    a = sx.outputs['X'] if plane == 'XY' else K.mth(N, L, 'ADD', sx.outputs['X'], sx.outputs['Y'])
    bb = sx.outputs['Y'] if plane == 'XY' else sx.outputs['Z']
    pa = K.mth(N, L, 'ABSOLUTE', K.mth(N, L, 'SINE', K.mth(N, L, 'MULTIPLY', a, scale)))
    pb = K.mth(N, L, 'ABSOLUTE', K.mth(N, L, 'SINE', K.mth(N, L, 'MULTIPLY', bb, scale)))
    ck = K.mth(N, L, 'MODULO', K.mth(N, L, 'ADD', K.mth(N, L, 'FLOOR', K.mth(N, L, 'MULTIPLY', a, scale / math.pi)), K.mth(N, L, 'FLOOR', K.mth(N, L, 'MULTIPLY', bb, scale / math.pi))), 2)
    h = K.mix(N, L, ck, pa, pb)
    wn = N.new('ShaderNodeTexWhiteNoise'); cx = N.new('ShaderNodeCombineXYZ')
    L.new(K.mix(N, L, ck, K.mth(N, L, 'FLOOR', K.mth(N, L, 'MULTIPLY', bb, scale / math.pi)), K.mth(N, L, 'FLOOR', K.mth(N, L, 'MULTIPLY', a, scale / math.pi))), cx.inputs[0]); L.new(cx.outputs[0], wn.inputs['Vector'])
    c = K.ramp(N, L, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', wn.outputs['Value'], .6), K.mth(N, L, 'MULTIPLY', K.nz(N, L, 4, 4, .6, None, ob), .4)), [(.2, lo), (.8, hi)])
    c = K.mix(N, L, 1, c, K.ramp(N, L, h, [(.0, (.35, .35, .35)), (.6, (1, 1, 1))]), 'MULTIPLY')
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .6
    L.new(K.bump(N, L, h, .6, .002), B.inputs['Normal']); m.use_backface_culling = False; return m
def colattr(o, c):
    ca = o.data.color_attributes.new('col', 'FLOAT_COLOR', 'POINT')
    for d in ca.data: d.color = (*c, 1)

# ---------- 材質 ----------
def bamboo_mat(name, lo, hi, node=.30):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'                      # 每根竹子深淺不同（set_tv）
    c = K.ramp(N, L, K.mth(N, L, 'ADD', K.nz(N, L, 1, 6, .6, (30, 30, 1), ob), K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', at.outputs['Fac'], .5), .5)), [(.25, lo), (.75, hi)])
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 2.5, 5, .65, None, ob), .55, .72), .7), c, (.10, .095, .08))       # 雨水灰斑
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 9, 4, .6, None, ob), .62, .75), .5), c, (.05, .06, .02))           # 黴斑
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .5
    L.new(K.bump(N, L, K.nz(N, L, 1, 4, .5, (90, 90, 1), ob), .2, .001), B.inputs['Normal']); return m
BAM = bamboo_mat('ST11_Bamboo', (.19, .15, .08), (.40, .32, .17)); K.mossify(BAM, .2, .3, 0)
SLAT = bamboo_mat('ST11_RoofSlat', (.06, .055, .04), (.17, .15, .11)); K.mossify(SLAT, .55, .5, .3)
WD = K.old_wood('ST11_Wood', 'X', K.WOOD_GREY, 1.3)
WDZ = K.old_wood('ST11_WoodZ', 'Z', K.WOOD_GREY, 1.3)
ROPE = bpy.data.materials.new('ST11_Rope'); N, L, B = K.nodes(ROPE)
L.new(K.ramp(N, L, K.nz(N, L, 150, 4, .6), [(.3, (.13, .10, .06)), (.7, (.28, .22, .14))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95
def mud_mat(name):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    c = K.ramp(N, L, K.nz(N, L, 5, 6, .65, None, ob), [(.3, (.16, .11, .07)), (.7, (.29, .21, .14))])
    c = K.mix(N, L, 1, c, K._grains(N, L, ob, 400, .8, 1.15), 'MULTIPLY')
    sz = N.new('ShaderNodeSeparateXYZ'); L.new(ob, sz.inputs[0])
    sxx = N.new('ShaderNodeSeparateXYZ'); L.new(ob, sxx.inputs[0])
    dxy = N.new('ShaderNodeVectorMath'); dxy.operation = 'DISTANCE'; L.new(ob, dxy.inputs[0]); dxy.inputs[1].default_value = (-.48, .18, .74)
    top = K.mth(N, L, 'MAXIMUM', K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.mth(N, L, 'ADD', sz.outputs['Z'], K.mth(N, L, 'MULTIPLY', K.nz(N, L, 10, 4, .6, None, ob), .12)), .66, .76), K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', dxy.outputs['Value'], K.mth(N, L, 'MULTIPLY', K.nz(N, L, 6, 4, .6, None, ob), .1)), .18, .34))),
        K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ABSOLUTE', K.mth(N, L, 'ADD', sxx.outputs['X'], .48)), .1, .28)),
              K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, sxx.outputs['Y'], -.2, -.05)), K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, K.mth(N, L, 'ADD', sz.outputs['Z'], K.mth(N, L, 'MULTIPLY', K.nz(N, L, 8, 4, .6, None, ob), .15)), .4, .7)))))     # 火門往上燻一片＋頂面
    c = K.mix(N, L, K.mth(N, L, 'MINIMUM', K.mth(N, L, 'MULTIPLY', top, 1.3), 1), c, (.012, .010, .009))
    vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 6; L.new(ob, vo.inputs['Vector'])
    cr = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, vo.outputs['Distance'], 0, .015)), K.mask(N, L, K.nz(N, L, 3, 3, .5, None, ob), .5, .58))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', cr, .8), c, (.05, .035, .025))
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .92
    L.new(K.bump(N, L, K.mth(N, L, 'ADD', K.nz(N, L, 30, 5, .6, None, ob), K.mth(N, L, 'MULTIPLY', cr, -1)), .5, .004), B.inputs['Normal']); return m
MUD = mud_mat('ST11_MudBrick')
BRZ = bpy.data.materials.new('ST11_Bronze'); N, L, B = K.nodes(BRZ); ob = N.new('ShaderNodeTexCoord').outputs['Object']
pat = K.mask(N, L, K.mth(N, L, 'ADD', K.nz(N, L, 7, 6, .65, None, ob), K.mth(N, L, 'MULTIPLY', N.new('ShaderNodeNewGeometry').outputs['Pointiness'], -1.2)), -.25, -.05)   # 凹處長銅綠，凸處磨出銅色
c = K.mix(N, L, pat, (.30, .17, .07), K.ramp(N, L, K.nz(N, L, 20, 4, .6, None, ob), [(.3, (.05, .10, .08)), (.7, (.14, .24, .19))]))
c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 4, 4, .6, None, ob), .55, .7), .6), c, (.02, .02, .018))            # 底下燻黑
L.new(c, B.inputs['Base Color']); L.new(K.mix(N, L, pat, (.35, .35, .35), (.8, .8, .8)), B.inputs['Roughness']); L.new(K.mix(N, L, pat, (.9, .9, .9), (.1, .1, .1)), B.inputs['Metallic'])
L.new(K.bump(N, L, K.nz(N, L, 60, 4, .6, None, ob), .3, .001), B.inputs['Normal'])
CER = bpy.data.materials.new('ST11_JarGlaze'); N, L, B = K.nodes(CER); ob = N.new('ShaderNodeTexCoord').outputs['Object']
at = N.new('ShaderNodeAttribute'); at.attribute_name = 'col'
c = K.mix(N, L, 1, at.outputs['Color'], K.ramp(N, L, K.nz(N, L, 8, 4, .6, None, ob), [(.3, (.75, .75, .75)), (.7, (1.1, 1.1, 1.1))]), 'MULTIPLY')
sz = N.new('ShaderNodeSeparateXYZ'); L.new(ob, sz.inputs[0]); foot = K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, sz.outputs['Z'], .012, .02))
c = K.mix(N, L, foot, c, (.30, .22, .15)); L.new(c, B.inputs['Base Color']); L.new(K.mix(N, L, foot, (.15, .15, .15), (.8, .8, .8)), B.inputs['Roughness'])
HERB = bpy.data.materials.new('ST11_Herb'); N, L, B = K.nodes(HERB); ob = N.new('ShaderNodeTexCoord').outputs['Object']
at = N.new('ShaderNodeAttribute'); at.attribute_name = 'col'
c = K.mix(N, L, 1, at.outputs['Color'], K.ramp(N, L, K.nz(N, L, 60, 5, .65, None, ob), [(.3, (.6, .6, .6)), (.7, (1.2, 1.15, 1.05))]), 'MULTIPLY')
L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .85
B.inputs['Subsurface Weight'].default_value = .15; B.inputs['Subsurface Radius'].default_value = (.005, .005, .002); B.inputs['Subsurface Scale'].default_value = .01
HERB.use_backface_culling = False
PAP = bpy.data.materials.new('ST11_Paper'); N, L, B = K.nodes(PAP); L.new(K.ramp(N, L, K.nz(N, L, 20, 4, .6), [(.3, (.30, .23, .13)), (.7, (.42, .34, .20))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .9
CHR = bpy.data.materials.new('ST11_Charcoal'); N, L, B = K.nodes(CHR); B.inputs['Base Color'].default_value = (.018, .016, .015, 1); B.inputs['Roughness'].default_value = .8
EMB = bpy.data.materials.new('ST11_Ember'); N, L, B = K.nodes(EMB); ob = N.new('ShaderNodeTexCoord').outputs['Object']
vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 25; L.new(ob, vo.inputs['Vector'])
B.inputs['Base Color'].default_value = (.02, .018, .016, 1); B.inputs['Emission Color'].default_value = (1, .25, .04, 1)
L.new(K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, vo.outputs['Distance'], 0, .06)), 3), B.inputs['Emission Strength'])
STN = K.stone('ST11_Stone', ((.07, .068, .062), (.15, .145, .135), (.24, .23, .215)), .05, .5, .4, 160)
BRASS = bpy.data.materials.new('ST11_Brass'); N, L, B = K.nodes(BRASS); B.inputs['Base Color'].default_value = (.35, .24, .09, 1); B.inputs['Metallic'].default_value = 1; B.inputs['Roughness'].default_value = .4

# ---------- 竹棚 ----------
W, DF, DB, HF, HB = 1.15, -.80, .80, 2.10, 2.45              # 半寬、前後柱 y、前後柱高
posts = []
for x in (-W, W):
    for y, h in ((DF, HF), (DB, HB)):
        o = btube('ST11_Post', (x + R.uniform(-.02, .02), y, -.25), (x, y + R.uniform(-.015, .015), h + .06), .055, BAM); posts.append(o)
for y, h in ((DF, HF), (DB, HB)):                                                        # 前後橫樑
    btube('ST11_Beam', (-W - .2, y, h - .02), (W + .2, y, h - .03), .042, BAM)
for x in (-W, W):                                                                        # 兩側斜樑
    btube('ST11_Rafter', (x, DF - .3, HF + .05 - .3 * (HB - HF) / (DB - DF)), (x, DB + .25, HB + .05 + .25 * (HB - HF) / (DB - DF)), .036, BAM)
for k in range(5):
    xx = -W + .38 * (k + 1)
    btube('ST11_Purlin', (xx, DF - .3, HF + .05 - .3 * (HB - HF) / (DB - DF)), (xx, DB + .25, HB + .05 + .25 * (HB - HF) / (DB - DF)), .022, BAM)
TH_ = bpy.data.materials.new('ST11_Thatch'); N, L, B = K.nodes(TH_); ob = N.new('ShaderNodeTexCoord').outputs['Object']
st = K.nz(N, L, 1, 6, .7, (60, 2.5, 60), ob)                                              # 草莖沿坡向的細紋
c = K.ramp(N, L, st, [(.25, (.10, .075, .04)), (.5, (.30, .22, .11)), (.75, (.50, .39, .20))])
c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 2, 5, .6, None, ob), .5, .7), .7), c, (.09, .085, .07))          # 雨淋灰黑
c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 5, 5, .6, None, ob), .62, .74), .6), c, (.05, .07, .025))        # 青苔
L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .9
L.new(K.bump(N, L, st, .8, .01), B.inputs['Normal']); TH_.use_backface_culling = False
SLP = (HB - HF) / (DB - DF); y0, y1 = DF - .38, DB + .3; x0, x1 = -W - .3, W + .3
def rz(y): return HF + .10 + (y - DF) * SLP
b = bmesh.new(); NX, NY = 36, 16; g = []
for j in range(NY + 1):
    y = y0 + (y1 - y0) * j / NY; row = []
    for i in range(NX + 1):
        x = x0 + (x1 - x0) * i / NX; z = rz(y) + .07 + .035 * K.fb(Vector((x * 2, y * 2, 0)), 1, 3) - .03 * math.sin(math.pi * i / NX) * 0
        row.append(b.verts.new((x, y, z)))
    g.append(row)
for j in range(NY):
    for i in range(NX): b.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
o = K.mesh_obj(b, 'ST11_Thatch', TH_); sm = o.modifiers.new('t', 'SOLIDIFY'); sm.thickness = .16; sm.offset = -1
bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='t')
straws = []
def straw(p0, p1, r=.0028):
    bb_ = bmesh.new(); d = (p1 - p0).normalized(); u = d.orthogonal().normalized() * r; v = d.cross(u.normalized()) * r
    A = [bb_.verts.new(p0 + u), bb_.verts.new(p0 - .5 * u + .87 * v), bb_.verts.new(p0 - .5 * u - .87 * v)]
    Bv = [bb_.verts.new(p1 + u * .6), bb_.verts.new(p1 + (-.5 * u + .87 * v) * .6), bb_.verts.new(p1 + (-.5 * u - .87 * v) * .6)]
    for k in range(3): bb_.faces.new((A[k], A[(k + 1) % 3], Bv[(k + 1) % 3], Bv[k]))
    straws.append(K.mesh_obj(bb_, 'ST11_Straw', TH_))
for k in range(1100):                                                                       # 前緣、兩側垂下的草
    side = R.random()
    if side < .6: x = R.uniform(x0, x1); y = y0 + R.uniform(0, .06); dirv = Vector((R.uniform(-.25, .25), -R.uniform(.2, .6), -1))
    else: x = (x0 if side < .8 else x1) + R.uniform(-.02, .02); y = R.uniform(y0, y1); dirv = Vector(((-1 if side < .8 else 1) * R.uniform(.2, .6), R.uniform(-.3, .3), -1))
    p0 = Vector((x, y, rz(y) + .05 + R.uniform(-.07, .05))); straw(p0, p0 + dirv.normalized() * R.uniform(.08, .26), R.uniform(.002, .0035))
for k in range(700):                                                                       # 屋面上翹出來的草
    x = R.uniform(x0, x1); y = R.uniform(y0, y1 - .05); p0 = Vector((x, y, rz(y) + .085 + .03 * K.fb(Vector((x * 2, y * 2, 0)), 1, 3)))
    straw(p0, p0 + Vector((R.uniform(-.12, .12), -1, -SLP + R.uniform(-.02, .06))).normalized() * R.uniform(.15, .35), .0022)
with bpy.context.temp_override(active_object=straws[0], selected_editable_objects=straws, object=straws[0]): bpy.ops.object.join()
straws[0].name = 'ST11_Straws'
for x in (-W, W):                                                                        # 綁繩
    for y, h in ((DF, HF), (DB, HB)):
        tube('ST11_Lash', [(x + .05 * math.cos(a), y + .05 * math.sin(a), h - .07 + .05 * a / (6 * math.pi)) for a in [k * .45 for k in range(44)]], .005, .005, ROPE, 6, False)

# ---------- 泥磚灶＋丹爐 ----------
SX, SY = -.48, .18
bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
bmesh.ops.scale(bm, vec=(.88, .66, .74), verts=bm.verts); bmesh.ops.translate(bm, vec=(SX, SY, .37), verts=bm.verts)
bmesh.ops.bevel(bm, geom=list(bm.edges), offset=.06, segments=3, affect='EDGES')
o = K.mesh_obj(bm, 'ST11_Stove', MUD, False)
def cutter(kind):
    b2 = bmesh.new()
    if kind == 'cyl':
        bmesh.ops.create_cone(b2, cap_ends=True, segments=24, radius1=.13, radius2=.13, depth=.6); bmesh.ops.rotate(b2, verts=b2.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'X'))
    else:
        bmesh.ops.create_cube(b2, size=1); bmesh.ops.scale(b2, vec=(.26, .6, .15), verts=b2.verts); bmesh.ops.translate(b2, vec=(0, 0, -.075), verts=b2.verts)
    me = bpy.data.meshes.new('c'); b2.to_mesh(me); b2.free(); c = bpy.data.objects.new('cut', me); sc.collection.objects.link(c); c.location = (SX, SY - .3, .28); return c
for kind in ('cyl', 'box'):
    c = cutter(kind); m = o.modifiers.new('b', 'BOOLEAN'); m.object = c; m.operation = 'DIFFERENCE'; m.solver = 'EXACT'
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(c)
print('STOVE VERTS', len(o.data.vertices))
ss = o.modifiers.new('s', 'SUBSURF'); ss.subdivision_type = 'SIMPLE'; ss.levels = ss.render_levels = 3
tx = bpy.data.textures.new('stv', 'CLOUDS'); tx.noise_scale = .12; dm = o.modifiers.new('d', 'DISPLACE'); dm.texture = tx; dm.strength = .018; dm.mid_level = .5
K.hewn_box('ST11_StoveLip', (SX, SY - .3, .095), (.36, .08, .05), STN, (0, 0, 0), .5)
for k in range(8):
    K.rock(f'ST11_Ember{k}', (R.uniform(.03, .05), R.uniform(.03, .045), R.uniform(.02, .03)), EMB, k, .4, 2, 0, 1).location = (SX + R.uniform(-.08, .08), SY - .12 + R.uniform(-.08, .1), .17)
ding = [(.0, .0), (.12, .0), (.17, .04), (.195, .11), (.19, .19), (.205, .205), (.20, .215), (.18, .205), (.17, .12), (.0, .10)]
D0 = .74; o = lathe('ST11_Ding', ding, BRZ, 40); o.location = (SX, SY, D0 + .07)
for k in range(3):                                                                       # 三足
    a = 2 * math.pi * k / 3 + .3
    tube('ST11_DingLeg', [(SX + .11 * math.cos(a), SY + .11 * math.sin(a), D0 + .1), (SX + .13 * math.cos(a), SY + .13 * math.sin(a), D0 + .04), (SX + .14 * math.cos(a), SY + .14 * math.sin(a), D0)], .022, .016, BRZ, 10)
for s in (-1, 1):                                                                        # 立耳
    tube('ST11_DingEar', [(SX + s * .17, SY, D0 + .27), (SX + s * .17, SY, D0 + .34), (SX + s * .12, SY, D0 + .345), (SX + s * .12, SY, D0 + .28)], .012, .012, BRZ, 8)
lid = [(.0, .285), (.195, .285), (.19, .3), (.12, .33), (.05, .345), (.04, .36), (.055, .38), (.03, .40), (.0, .405)]
o = lathe('ST11_DingLid', lid, BRZ, 40); o.location = (SX, SY, D0 - .0)
for z, r in ((D0 + .26, .197), (D0 + .19, .195), (D0 + .135, .19)):                       # 紋飾帶
    tube('ST11_DingBand', [(SX + r * math.cos(2 * math.pi * k / 48), SY + r * math.sin(2 * math.pi * k / 48), z) for k in range(49)], .0045, .0045, BRZ, 6, False)

for nm, loc in (('ST11_VFX_Smoke', (SX, SY, D0 + .42)), ('ST11_VFX_Fire', (SX, SY - .2, .18)), ('ST11_Interact_Ding', (SX, SY - .3, .9)), ('ST11_Interact_Table', (.55, -.25, .8))):
    e = bpy.data.objects.new(nm, None); sc.collection.objects.link(e); e.location = loc

# ---------- 工作桌 ----------
TX, TY, TH = .55, .30, .72
K.hewn_box('ST11_TableTop', (TX, TY, TH - .03), (1.0, .52, .06), WD, (0, 0, 0), .6)
for dx in (-.42, .42):
    for dy in (-.2, .2): K.hewn_box('ST11_TableLeg', (TX + dx, TY + dy, (TH - .06) / 2), (.06, .06, TH - .06), WDZ, (0, 0, 0), .4)
K.hewn_box('ST11_TableStretch', (TX, TY + .2, .14), (.84, .04, .04), WD, (0, 0, 0), .3)
JC = [(.20, .12, .07), (.32, .26, .18), (.10, .10, .09), (.35, .30, .24), (.15, .09, .05)]
for k, (x, y, h) in enumerate(((.20, .48, .16), (.30, .50, .12), (.12, .42, .10), (.85, .48, .18), (.72, .50, .11))):     # 藥罐
    r = h * .38; o = lathe('ST11_Jar', [(.0, 0), (r * .7, 0), (r, h * .25), (r, h * .7), (r * .6, h * .88), (r * .55, h), (.0, h)], CER, 24); o.location = (x, y, TH); colattr(o, JC[k])
def bundle(name, base, length, ang, col, n=26, spread=.03, up=False, leaves=3, flower=None):
    """一束草藥：一把細莖＋葉，中間紮一圈麻繩"""
    objs = []; d = Vector((math.cos(ang), math.sin(ang), 0)) if not up else Vector((0, 0, -1))
    for i in range(n):
        off = Vector((R.uniform(-spread, spread), R.uniform(-spread, spread), R.uniform(-spread, spread) * (0 if not up else 1))) * .6
        ln = length * R.uniform(.75, 1.05); bend = Vector((0, 0, -.02)) if not up else Vector((R.uniform(-.02, .02), R.uniform(-.02, .02), 0))
        p0 = Vector(base) + off; p2 = p0 + d * ln + off * 1.8 + bend
        objs.append(tube(name + '_s', [p0, p0.lerp(p2, .5) + bend * .5, p2], .0018, .0012, HERB, 4, False))
        for j in range(leaves):                                                              # 乾葉
            t = R.uniform(.35, 1); c = p0.lerp(p2, t); b = bmesh.new(); w = R.uniform(.007, .013); l = R.uniform(.022, .04)
            q = Matrix.Rotation(R.uniform(0, 6.28), 3, 'Z') @ Matrix.Rotation(R.uniform(-1, 1), 3, 'X')
            vs = [b.verts.new(c + q @ Vector(v)) for v in ((0, 0, 0), (w, l * .5, .003), (0, l, 0), (-w, l * .5, .003))]; b.faces.new(vs)
            objs.append(K.mesh_obj(b, name + '_l', HERB))
        if flower:
            b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=1, radius=R.uniform(.005, .009)); fo = K.mesh_obj(b, name + '_f', HERB); fo.location = p2; objs.append(fo); fo['fl'] = 1
    ctx = {'active_object': objs[0], 'selected_editable_objects': objs, 'object': objs[0]}
    with bpy.context.temp_override(**ctx): bpy.ops.object.join()
    o = objs[0]; o.name = name; colattr(o, col)
    tube(name + '_Tie', [Vector(base) + d * length * .18 + .022 * Vector((math.cos(a) * (abs(d.y) + (d.z != 0)), math.sin(a) * abs(d.x) + math.cos(a) * 0, math.sin(a) * (d.z == 0))) for a in [k * .5 for k in range(14)]], .003, .003, ROPE, 5, False)
    return o
HC = [(.20, .22, .08), (.30, .26, .12), (.16, .20, .07), (.36, .30, .14), (.24, .17, .08)]
for k, (x, y, a) in enumerate(((.25, .18, .2), (.48, .12, -.1), (.70, .22, .35))):
    bundle(f'ST11_HerbBundle{k}', (TX - .55 + x + .3, TY - .25 + y, TH + .015), .26, a, HC[k])
for k in range(4):                                                                       # 紙包
    px, py, pz = TX - .1 + k * .07, TY - .12 + R.uniform(-.02, .02), TH + .012 + (.02 if k == 2 else 0); ra = R.uniform(-.3, .3)
    K.hewn_box('ST11_Packet', (px, py, pz), (.06, .045, .022), PAP, (0, 0, ra), .1)
    ca_, sa_ = math.cos(ra), math.sin(ra)
    tube('ST11_PacketTie', [(px - .031 * ca_, py - .031 * sa_, pz + .012), (px + .031 * ca_, py + .031 * sa_, pz + .012)], .0012, .0012, ROPE, 4)
    tube('ST11_PacketTie', [(px + .024 * sa_, py - .024 * ca_, pz + .012), (px - .024 * sa_, py + .024 * ca_, pz + .012)], .0012, .0012, ROPE, 4)
BWL = CER
for k, (x, y, col, it) in enumerate(((TX + .05, TY + .08, (.30, .26, .20), (.45, .06, .05)), (TX - .3, TY - .05, (.22, .20, .17), (.20, .26, .09)))):
    o = lathe('ST11_HerbBowl', [(.0, 0), (.04, 0), (.075, .03), (.085, .045), (.08, .046), (.07, .03), (.0, .012)], CER, 28); o.location = (x, y, TH); colattr(o, col)
    for i in range(45):                                                                    # 碗裡的乾果／碎葉
        b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=1, radius=R.uniform(.006, .01)); g = K.mesh_obj(b, 'ST11_BowlItem', HERB)
        a = R.uniform(0, 6.28); rr = .06 * math.sqrt(R.random()); g.location = (x + rr * math.cos(a), y + rr * math.sin(a), TH + .03 + R.uniform(0, .015) * (1 - rr / .06)); g.scale = (1, 1, .7); colattr(g, tuple(v * R.uniform(.7, 1.2) for v in it))
for k, (x, y, a) in enumerate(((.05, .34, 2.9), (.35, -.1, 1.5))):
    bundle(f'ST11_HerbBundleB{k}', (TX - .55 + x + .3, TY - .25 + y, TH + .02), .24, a, HC[3 + k], 30, .03, leaves=4)
# 小銅秤（桿秤）
tube('ST11_ScaleBeam', [(TX + .15, TY - .16, TH + .25), (TX + .42, TY - .16, TH + .25)], .003, .003, WD, 6)
tube('ST11_ScaleCord', [(TX + .2, TY - .16, TH + .25), (TX + .2, TY - .16, TH + .14)], .0012, .0012, ROPE, 4)
o = lathe('ST11_ScalePan', [(.0, 0), (.035, .002), (.045, .012), (.0, .006)], BRASS, 20); o.location = (TX + .2, TY - .16, TH + .135)
tube('ST11_ScaleWeightCord', [(TX + .36, TY - .16, TH + .25), (TX + .36, TY - .16, TH + .19)], .001, .001, ROPE, 4)
o = lathe('ST11_ScaleWeight', [(.0, 0), (.012, .003), (.012, .02), (.0, .024)], BRASS, 12); o.location = (TX + .36, TY - .16, TH + .17)
tube('ST11_ScaleHook', [(TX + .26, TY - .16, TH + .25), (TX + .26, TY - .16, TH + .30), (TX + .26, TY + .12, TH + .30)], .002, .002, BRASS, 5)

# ---------- 石臼（樹墩上）----------
MX, MY = .15, -1.15
tube('ST11_Stump', [(MX, MY, -.05), (MX, MY, .42)], .19, .17, WDZ, 16)
mort = [(.0, 0), (.15, 0), (.16, .04), (.155, .2), (.145, .22), (.11, .22), (.10, .12), (.0, .07)]
o = lathe('ST11_Mortar', mort, STN, 28); o.location = (MX, MY, .42)
tube('ST11_Pestle', [(MX + .02, MY + .02, .52), (MX + .12, MY + .07, .82)], .022, .018, WD, 10)
for k in range(10):                                                                       # 臼裡碾碎的藥
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=1, radius=.012); o = K.mesh_obj(b, 'ST11_Ground', HERB); o.location = (MX + R.uniform(-.06, .06), MY + R.uniform(-.06, .06), .55); colattr(o, (.22, .18, .08))

# ---------- 曬藥竹架（右邊、棚外）----------
RX, RY = 1.85, -.05
for dx in (-.42, .42):
    for dy in (-.3, .3): btube('ST11_RackPost', (RX + dx, RY + dy, -.15), (RX + dx * .92, RY + dy * .9, 1.45), .026, BAM)
WV = weave_mat('ST11_TrayWeave', (.17, .13, .07), (.38, .30, .17), 'XY', 150)
WVB = weave_mat('ST11_BasketWeave', (.15, .12, .06), (.36, .28, .15), 'XZ', 110)
TRAYS = []
for k, z in enumerate((.42, .82, 1.22)):
    for dy in (-.28, .28): btube('ST11_RackBar', (RX - .5, RY + dy * (1 - z * .07), z), (RX + .5, RY + dy * (1 - z * .07), z), .016, BAM)
    o = lathe('ST11_Tray', [(.0, .0), (.40, .0), (.42, .045), (.40, .05), (.38, .008), (.0, .008)], WV, 40); o.location = (RX + R.uniform(-.04, .04), RY, z + .016); TRAYS.append((o.location.copy(), k))

HC2 = [[(.25, .26, .10), (.33, .30, .14), (.20, .23, .09)], [(.38, .24, .12), (.30, .18, .09), (.44, .32, .18)], [(.40, .36, .22), (.30, .28, .16), (.22, .26, .10)]]
for loc, k in TRAYS:                                                                      # 竹匾上攤開的藥：葉片／根片
    for i in range(260 if k != 1 else 200):
        a = R.uniform(0, 6.28); rr = .36 * math.sqrt(R.random()); c = loc + Vector((rr * math.cos(a), rr * math.sin(a), .012 + R.uniform(0, .01)))
        b = bmesh.new(); w = R.uniform(.010, .02) if k != 1 else R.uniform(.014, .024); l = R.uniform(.03, .055) if k != 1 else R.uniform(.02, .03)
        q = Matrix.Rotation(R.uniform(0, 6.28), 3, 'Z') @ Matrix.Rotation(R.uniform(-.3, .3), 3, 'X')
        vs = [b.verts.new(c + q @ Vector((w * math.sin(t) * (1 + .15 * math.cos(3 * t)), l * .5 * math.cos(t), .004 * math.sin(t) ** 2))) for t in [2 * math.pi * k_ / 8 for k_ in range(8)]]; b.faces.new(vs)
        o = K.mesh_obj(b, 'ST11_DryLeaf', HERB); colattr(o, R.choice(HC2[k]))
dl = [o for o in bpy.data.objects if o.name.startswith('ST11_DryLeaf')]
with bpy.context.temp_override(active_object=dl[0], selected_editable_objects=dl, object=dl[0]): bpy.ops.object.join()
dl[0].name = 'ST11_DryLeaves'

# ---------- 棚樑吊藥束、地上雜物 ----------
for k, x in enumerate((-.8, -.45, .25, .6, .9)):
    z = HF - .05
    tube('ST11_HangCord', [(x, DF, z), (x, DF, z - .14)], .0015, .0015, ROPE, 4, False)
    bundle(f'ST11_HangBundle{k}', (x, DF, z - .14), .32, 0, [(.10, .16, .05), (.14, .20, .06), (.30, .28, .14), (.12, .17, .05), (.33, .26, .14)][k], 40, .035, up=True, leaves=5)
bk = lathe('ST11_Basket', [(.0, 0), (.14, 0), (.19, .12), (.21, .34), (.19, .35), (.0, .02)], WVB, 28); bk.location = (-1.35, -.95, 0); bk.rotation_euler = (.0, .0, .4)
bundle('ST11_BasketHerbs', (-1.35, -.95, .3), .16, 0, (.18, .24, .08), 18, .06, up=False)
K.hewn_box('ST11_StoolTop', (.1, -.45, .32), (.42, .22, .04), WD, (0, 0, .15), .4)
for dx in (-.16, .16): K.hewn_box('ST11_StoolLeg', (.1 + dx * math.cos(.15), -.45 + dx * math.sin(.15), .15), (.04, .18, .3), WD, (0, 0, .15), .3)
for k in range(16):
    K.rock(f'ST11_Charcoal{k}', (R.uniform(.035, .06), R.uniform(.025, .04), R.uniform(.025, .04)), CHR, 30 + k, .3, 3, 0, 1).location = (-.42 + R.uniform(-.13, .13), -.75 + R.uniform(-.09, .09), .03 + R.uniform(0, .05) * (1 - abs(k - 7) / 8))
K.hewn_box('ST11_Mat', (-.42, -.75, .004), (.44, .3, .008), WVB, (0, 0, .08), .1)
for k in range(11):                                                                       # 柴堆（灶左前）
    a = R.uniform(-.06, .06); z = .045 + (k // 4) * .08; x = -1.0 + (k % 4) * .085 - .13 + (.04 if k // 4 == 1 else 0)
    tube('ST11_Firewood', [(x, -.05 - .3, z), (x + a, -.05 + .3, z + R.uniform(-.01, .01))], .04, .038, WD, 9)

# ---------- 只給渲染看 ----------
GD = bpy.data.materials.new('REF_GroundM'); N, L, B = K.nodes(GD); L.new(K.ramp(N, L, K.nz(N, L, 3, 6, .65), [(.3, (.07, .06, .035)), (.7, (.17, .14, .09))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95
bb = bmesh.new(); bmesh.ops.create_grid(bb, x_segments=2, y_segments=2, size=4); K.mesh_obj(bb, 'REF_Ground', GD)
PLW = K.plaster_mat('REF_WallM'); b = bmesh.new(); bmesh.ops.create_cube(b, size=1); o = K.mesh_obj(b, 'REF_HouseWall', PLW); o.scale = (6, .3, 3.2); o.location = (0, 1.25, 1.6)

dg = bpy.context.evaluated_depsgraph_get()
print('TRIS', sum(sum(len(f.vertices) - 2 for f in o.evaluated_get(dg).data.polygons) for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('ST11')))
if 'save' in AV: bpy.ops.wm.save_as_mainfile(filepath=OUT + f'ST11_AlchemyCorner_{TAG}.blend', compress=True)
if 'render' in AV:
    sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.62, .7, .85, 1); bg.inputs[1].default_value = .9
    bpy.ops.object.light_add(type='SUN'); s = bpy.context.object; s.data.energy = 3.2; s.data.color = (1, .88, .74); s.data.angle = .04; s.rotation_euler = (math.radians(55), 0, math.radians(-35))
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 128; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for x in p.devices: x.use = True
    sc.cycles.device = 'GPU'; bpy.ops.object.camera_add(); c = bpy.context.object; sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = 1500, 1000
    for nm, loc, tg, ln in (('front', (.6, -5.6, 1.6), (.3, 0, 1.0), 30), ('q', (3.6, -3.6, 2.2), (.2, 0, .9), 30), ('stove', (-.1, -1.5, 1.2), (-.45, .15, .85), 40), ('table', (.9, -.9, 1.35), (.55, .3, .75), 38), ('rack', (2.4, -1.6, 1.3), (1.85, -.05, .85), 36)):
        c.location = loc; c.data.lens = ln; c.rotation_euler = (Vector(tg) - c.location).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = OUT + f'ST11_{TAG}_{nm}.png'; bpy.ops.render.render(write_still=True)
print('ST11 DONE')
