# MS01 布篷攤（A1 青溪村廣場，概念圖 3 左右兩排）——核心組自己做（工作包沒人做，不等）
#   竹竿四根撐一片褪色米黃布篷（中間下垂、前緣垂一道布簾）、木板桌、桌下一層竹架
#   blender -b --factory-startup -P ms01_stall.py -- [variant 0|1|2] [render]
#   匯出 MS01_ClothStall_v<variant>.blend／.glb；render 時另存預覽 png
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Matrix

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
VAR = int(ARGS[0]) if ARGS else 0
OUT = 'D:/chengtian/4-素材與快取/a1-scene/'
R = random.Random(100 + VAR)
# 11/30 z1nnz「每個都要有不一樣的特色」→ 每個 VAR 是一種獨特的攤：布色、篷形、垂簾、柱子、桌子、側布、條紋、補丁各自組合
PAL = [(.46, .37, .24), (.40, .27, .12), (.13, .17, .26), (.33, .12, .07), (.25, .25, .13), (.52, .49, .42), (.38, .29, .19), (.30, .20, .22)]
CLOTH = PAL[VAR % len(PAL)]
ROOF = ['slope', 'ridge', 'flat', 'slope', 'ridge', 'long', 'flat'][VAR % 7]
HEM = ['hem', 'none', 'hem', 'deep', 'none', 'hem', 'deep'][(VAR * 3) % 7]
POLE = 'wood' if VAR % 3 == 1 else 'bamboo'
TABLE = 'bamboo' if VAR % 4 == 2 else 'plank'
SIDE = VAR % 5 in (1, 3)          # 一側掛遮陽布
STRIPE = VAR % 6 == 4             # 條紋布
PATCH = VAR % 4 == 1              # 補丁
print('STYLE', VAR, ROOF, HEM, POLE, TABLE, SIDE, STRIPE, PATCH, CLOTH)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col = sc.collection


def link(name, me, mat):
    o = bpy.data.objects.new(name, me); col.objects.link(o); me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    return o


# ---------- 材質 ----------
def mat_bamboo():
    m = bpy.data.materials.new('MS01_Bamboo'); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    tc = N.new('ShaderNodeTexCoord'); wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'
    wv.inputs['Scale'].default_value = 2.2; wv.inputs['Distortion'].default_value = .3
    L.new(tc.outputs['Object'], wv.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40; nz.inputs['Detail'].default_value = 6
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (.30, .24, .12, 1); cr.color_ramp.elements[1].color = (.58, .48, .28, 1)
    L.new(nz.outputs['Fac'], cr.inputs[0])
    ring = N.new('ShaderNodeValToRGB'); ring.color_ramp.elements[0].position = .93; ring.color_ramp.elements[0].color = (1, 1, 1, 1)
    ring.color_ramp.elements[1].position = .99; ring.color_ramp.elements[1].color = (.45, .38, .28, 1)
    L.new(wv.outputs['Fac'], ring.inputs[0])
    mx = N.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
    L.new(cr.outputs[0], mx.inputs[1]); L.new(ring.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .55
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .4; L.new(wv.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    return m


def mat_wood():
    m = bpy.data.materials.new('MS01_Wood'); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 14, 1)
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3; nz.inputs['Detail'].default_value = 10; nz.inputs['Distortion'].default_value = 2
    L.new(mp.outputs['Vector'], nz.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (.12, .08, .05, 1); cr.color_ramp.elements[1].color = (.34, .25, .16, 1)
    L.new(nz.outputs['Fac'], cr.inputs[0]); L.new(cr.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .8
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    return m


def mat_cloth():
    m = bpy.data.materials.new('MS01_Cloth'); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    tc = N.new('ShaderNodeTexCoord')
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 5
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    cr = N.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].color = (CLOTH[0] * .72, CLOTH[1] * .72, CLOTH[2] * .72, 1); cr.color_ramp.elements[1].color = (*CLOTH, 1)
    L.new(nz.outputs['Fac'], cr.inputs[0])
    wv = N.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 260; wv.inputs['Distortion'].default_value = 0   # 布紋
    L.new(tc.outputs['Object'], wv.inputs['Vector'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .12; L.new(wv.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    # 舊布：水漬、邊緣髒、褪色不均
    st = N.new('ShaderNodeTexNoise'); st.inputs['Scale'].default_value = 5.5; st.inputs['Detail'].default_value = 8; st.inputs['Roughness'].default_value = .7
    L.new(tc.outputs['Object'], st.inputs['Vector'])
    sr = N.new('ShaderNodeValToRGB'); sr.color_ramp.elements[0].position = .55; sr.color_ramp.elements[0].color = (1, 1, 1, 1)
    sr.color_ramp.elements[1].position = .72; sr.color_ramp.elements[1].color = (.62, .55, .45, 1)
    L.new(st.outputs['Fac'], sr.inputs[0])
    mx = N.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
    L.new(cr.outputs[0], mx.inputs[1]); L.new(sr.outputs[0], mx.inputs[2])
    out_c = mx.outputs[0]
    if STRIPE:
        sw = N.new('ShaderNodeTexWave'); sw.wave_profile = 'SAW' if False else 'SIN'; sw.bands_direction = 'X'; sw.inputs['Scale'].default_value = 3.5
        L.new(tc.outputs['Object'], sw.inputs['Vector'])
        sr2 = N.new('ShaderNodeValToRGB'); sr2.color_ramp.elements[0].position = .45; sr2.color_ramp.elements[1].position = .55
        sr2.color_ramp.elements[0].color = (1, 1, 1, 1); sr2.color_ramp.elements[1].color = (.35, .42, .62, 1)
        L.new(sw.outputs['Fac'], sr2.inputs[0])
        m3 = N.new('ShaderNodeMixRGB'); m3.blend_type = 'MULTIPLY'; m3.inputs[0].default_value = 1
        L.new(out_c, m3.inputs[1]); L.new(sr2.outputs[0], m3.inputs[2]); out_c = m3.outputs[0]
    if PATCH:
        vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1.4; L.new(tc.outputs['Object'], vo.inputs['Vector'])
        pr = N.new('ShaderNodeValToRGB'); pr.color_ramp.elements[0].position = .0; pr.color_ramp.elements[1].position = .02
        pr.color_ramp.interpolation = 'CONSTANT'
        sp = N.new('ShaderNodeSeparateColor'); L.new(vo.outputs['Color'], sp.inputs[0])
        gt = N.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = .86; L.new(sp.outputs[0], gt.inputs[0])
        m4 = N.new('ShaderNodeMixRGB'); m4.inputs[2].default_value = (CLOTH[0] * .6 + .1, CLOTH[1] * .6 + .08, CLOTH[2] * .6 + .05, 1)
        L.new(gt.outputs[0], m4.inputs[0]); L.new(out_c, m4.inputs[1]); out_c = m4.outputs[0]
    L.new(out_c, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .92
    try:
        b.inputs['Sheen Weight'].default_value = .4
        b.inputs['Transmission Weight'].default_value = .0
        b.inputs['Subsurface Weight'].default_value = .15
    except KeyError:
        pass
    return m


MB, MW, MC = mat_bamboo(), mat_wood(), mat_cloth()


def pole(name, a, b, r, mat, seg=10):
    bm = bmesh.new()
    a, b = Vector(a), Vector(b); d = (b - a); ln = d.length; z = d.normalized()
    x = z.cross(Vector((0, 0, 1)) if abs(z.z) < .9 else Vector((1, 0, 0))).normalized(); y = z.cross(x)
    nr = max(2, int(ln / .12)); rings = []
    for k in range(nr + 1):
        t = k / nr; c = a + d * t
        rr = r * (1 + .06 * (1 - t)) * (1.06 if (k % 4 == 0) else 1.0)   # 竹節
        rings.append([bm.verts.new(c + (x * math.cos(2 * math.pi * i / seg) + y * math.sin(2 * math.pi * i / seg)) * rr) for i in range(seg)])
    for k in range(nr):
        for i in range(seg):
            bm.faces.new((rings[k][i], rings[k][(i + 1) % seg], rings[k + 1][(i + 1) % seg], rings[k + 1][i]))
    bm.faces.new(rings[-1][::-1]); bm.faces.new(rings[0])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return link(name, me, mat)


def box(name, c, s, mat, bev=.008):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2])) + Vector(c)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=2, affect='EDGES')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return link(name, me, mat)


# ---------- 尺寸（公尺）：前緣朝 -Y ----------
W, D = 2.4 + R.uniform(-.35, .5), 1.6 + R.uniform(-.15, .3)
HF, HB = 2.15 + R.uniform(-.05, .1), 2.55 + R.uniform(-.05, .1)   # 前低後高，雨水往前流
if ROOF in ('flat', 'ridge'):
    HF = HB = 2.3 + R.uniform(-.05, .15)
if ROOF == 'long':
    D += .8; HF -= .15
TH = .78
x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
lean = lambda: (R.uniform(-.03, .03), R.uniform(-.03, .03), 0)
for i, (x, y, h) in enumerate([(x0, y0, HF), (x1, y0, HF), (x0, y1, HB), (x1, y1, HB)]):
    if POLE == 'wood':
        box(f'MS01_Pole{i}', (x, y, (h + .08) / 2), (.075, .075, h + .08), MW, .01)
    else:
        pole(f'MS01_Pole{i}', (x, y, 0), Vector((x, y, h + .08)) + Vector(lean()), .04, MB)
RIDGE = .38 + R.uniform(0, .12) if ROOF == 'ridge' else 0.0
if ROOF == 'ridge':
    for s_ in (-1, 1):
        pole(f'MS01_RidgePost{s_}', (s_ * W / 2, 0, 0), (s_ * W / 2, 0, HF + RIDGE + .06), .026, MB if POLE != 'wood' else MW)
    pole('MS01_Ridge', (x0 - .1, 0, HF + RIDGE), (x1 + .1, 0, HF + RIDGE), .022, MB)
pole('MS01_BeamF', (x0 - .08, y0, HF - .03), (x1 + .08, y0, HF - .03), .032, MB)
pole('MS01_BeamB', (x0 - .08, y1, HB - .03), (x1 + .08, y1, HB - .03), .032, MB)
pole('MS01_BeamL', (x0, y0 - .05, HF - .06), (x0, y1 + .05, HB - .06), .02, MB)
pole('MS01_BeamR', (x1, y0 - .05, HF - .06), (x1, y1 + .05, HB - .06), .02, MB)

# ---------- 布篷：細分平面，中間下垂、邊緣多出一點、前緣垂簾 ----------
NX, NY = 40, 28
bm = bmesh.new(); G = []
ox, oy = .14, .12
for j in range(NY + 1):
    row = []
    for i in range(NX + 1):
        u, v = i / NX, j / NY
        x = (x0 - ox) + (W + 2 * ox) * u; y = (y0 - oy) + (D + 2 * oy) * v
        z = HF + (HB - HF) * v
        inside = min(u, 1 - u) * 2, min(v, 1 - v) * 2
        z += RIDGE * (1 - abs(2 * v - 1))                                                           # 人字篷
        z -= (.16 if ROOF != 'flat' else .09) * math.sin(math.pi * u) * math.sin(math.pi * v)       # 中間下垂
        z -= .05 * (max(0, .12 - min(u, 1 - u)) / .12) ** 1.5 + .05 * (max(0, .12 - min(v, 1 - v)) / .12) ** 1.5   # 邊緣往下垂
        z += .012 * math.sin(u * 23 + v * 7) * math.sin(math.pi * u)                               # 細皺
        row.append(bm.verts.new((x, y, z)))
    G.append(row)
for j in range(NY):
    for i in range(NX):
        bm.faces.new((G[j][i], G[j][i + 1], G[j + 1][i + 1], G[j + 1][i]))
# 前緣垂簾（波浪下襬）
NZ = 8; prev = G[0]; FL = {'hem': .28, 'none': .05, 'deep': .55}[HEM] + R.uniform(0, .08)
for k in range(1, NZ + 1):
    t = k / NZ; row = []
    for i, v0 in enumerate(G[0]):
        u = i / NX
        sway = .02 * math.sin(u * 31 + VAR) * t
        drop = FL * t * (1 + .10 * math.sin(u * 17.3 + VAR * 2) * t + .06 * math.sin(u * 41 + 1.3) * t) + .03 * t * abs(math.sin(u * math.pi * 3))   # 下襬直、略不齊（不要整齊波浪）
        row.append(bm.verts.new(v0.co + Vector((0, -.015 * t + sway, -drop))))
    for i in range(NX):
        bm.faces.new((prev[i + 1], prev[i], row[i], row[i + 1]))
    prev = row
me = bpy.data.meshes.new('MS01_Awning'); bm.to_mesh(me); bm.free()
aw = link('MS01_Awning', me, MC)
sol = aw.modifiers.new('thick', 'SOLIDIFY'); sol.thickness = .006

# ---------- 桌子：四腳、桌板（幾片木板）、桌下竹層架 ----------
tw, td = W - .35, D - .55
for i, (x, y) in enumerate([(-tw / 2 + .05, -td / 2 + .05), (tw / 2 - .05, -td / 2 + .05), (-tw / 2 + .05, td / 2 - .05), (tw / 2 - .05, td / 2 - .05)]):
    box(f'MS01_Leg{i}', (x, y - .1, TH / 2 - .02), (.06, .06, TH - .04), MW)
np_ = 5
if TABLE == 'plank':
    for k in range(np_):
        w = td / np_
        box(f'MS01_Plank{k}', (R.uniform(-.01, .01), -td / 2 - .1 + w * (k + .5), TH - .015 + R.uniform(-.004, .004)), (tw + .08, w - .008, .035), MW, .006)
else:   # 竹片桌面
    for k in range(int(td / .045)):
        y = -td / 2 - .1 + .02 + k * .045
        pole(f'MS01_TopSlat{k}', (-tw / 2 - .04, y, TH - .01), (tw / 2 + .04, y, TH - .01), .02, MB, seg=8)
if SIDE:   # 一側垂遮陽布
    sx = x0 if VAR % 2 else x1
    bms = bmesh.new(); gg = []
    for j in range(9):
        row = []
        for i in range(13):
            yy = y0 + (y1 - y0) * i / 12; zz = (HF + (HB - HF) * i / 12) - .05 - 1.15 * j / 8
            row.append(bms.verts.new((sx + .03 * math.sin(i * 1.7 + j) , yy, zz)))
        gg.append(row)
    for j in range(8):
        for i in range(12):
            bms.faces.new((gg[j][i], gg[j][i + 1], gg[j + 1][i + 1], gg[j + 1][i]))
    mes = bpy.data.meshes.new('MS01_SideCloth'); bms.to_mesh(mes); bms.free()
    so_ = link('MS01_SideCloth', mes, MC); so_.modifiers.new('t', 'SOLIDIFY').thickness = .005
box('MS01_Apron', (0, -td / 2 - .1 + .01, TH - .08), (tw, .025, .09), MW)
for k in range(7):
    y = -td / 2 - .1 + .05 + (td - .1) * k / 6
    pole(f'MS01_Slat{k}', (-tw / 2 + .05, y, .22), (tw / 2 - .05, y, .22), .014, MB, seg=8)
for s_ in (-1, 1):
    pole(f'MS01_SlatRail{s_}', (s_ * (tw / 2 - .05), -td / 2 - .05, .2), (s_ * (tw / 2 - .05), td / 2 - .15, .2), .016, MB, seg=8)

# ---------- 11/30 z1nnz「店面沒有到很精緻」：繩綁接頭、側斜撐、後層架、掛桿＋鉤子、麻布桌圍、木秤 ----------
_rope = bpy.data.materials.new('MS01_Rope'); _rope.use_nodes = True
next(n for n in _rope.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.42, .34, .22, 1)


def lash(c, axis='z', r=.05, n=4, tag='Lash'):
    # 一個接頭用幾圈麻繩綁住
    for k in range(n):
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=.007, major_segments=14, minor_segments=4,
                                         location=(c[0], c[1], c[2] + (k - n / 2) * .016 * (1 if axis == 'z' else 0)),
                                         rotation=(0, 0, 0) if axis == 'z' else ((0, math.pi / 2, 0) if axis == 'x' else (math.pi / 2, 0, 0)))
        o = bpy.context.object; o.name = f'MS01_{tag}'; o.data.materials.append(_rope)
        for c_ in o.users_collection:
            c_.objects.unlink(o)
        col.objects.link(o)


for (x, y, h) in [(x0, y0, HF), (x1, y0, HF), (x0, y1, HB), (x1, y1, HB)]:
    lash((x, y, h - .06), 'z', .05)
    lash((x, y, h - .45), 'z', .047, 3)
# 側斜撐（左右各一根，前柱低處到後柱高處）
for s_, x in ((-1, x0), (1, x1)):
    pole(f'MS01_Brace{s_}', (x + s_ * .02, y0 + .03, .45), (x + s_ * .02, y1 - .03, HB - .5), .02, MB, seg=8)
# 後層架：桌子後半架高一層（擺得比較多、有層次）
_sy = (td / 2 - .1) - .16
for s_ in (-1, 1):
    pole(f'MS01_ShelfPost{s_}', (s_ * (tw / 2 - .1), _sy, TH), (s_ * (tw / 2 - .1), _sy, TH + .32), .018, MB, seg=8)
box('MS01_ShelfBoard', (0, _sy, TH + .32), (tw - .1, .3, .03), MW, .005)
# 掛桿：前樑下一根細竹，掛 4 個 S 鉤（場景裡掛貨用）
_hz = HF - max(.3, FL + .12)   # 掛桿在布簾下襬下面，掛貨才看得到
pole('MS01_HangRail', (x0 + .1, y0 + .04, _hz), (x1 - .1, y0 + .04, _hz), .014, MB, seg=8)
for s_ in (-1, 1):
    pole(f'MS01_HangTie{s_}', (s_ * (W / 2 - .1), y0 + .04, _hz), (s_ * (W / 2 - .1), y0 + .02, HF - .05), .004, _rope, seg=4)
for k in range(4):
    hx = x0 + .35 + k * (W - .7) / 3
    bpy.ops.mesh.primitive_torus_add(major_radius=.025, minor_radius=.004, major_segments=10, minor_segments=4, location=(hx, y0 + .04, _hz - .03), rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object; o.name = 'MS01_Hook'; o.data.materials.append(MW)
    for c_ in o.users_collection:
        c_.objects.unlink(o)
    col.objects.link(o)
# 麻布桌圍（偶數款）：從桌前緣垂下 0.3 m，下襬不齊
if VAR % 2 == 0:
    _burl = bpy.data.materials.new('MS01_Burlap'); _burl.use_nodes = True
    next(n for n in _burl.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.45, .36, .22, 1)
    bmc = bmesh.new(); gg = []
    for j in range(7):
        row = []
        for i in range(25):
            xx = -tw / 2 - .04 + (tw + .08) * i / 24
            zz = TH + .01 - .32 * j / 6 * (1 + .12 * math.sin(i * 1.9 + VAR))
            row.append(bmc.verts.new((xx, -td / 2 - .1 - .03 - .02 * math.sin(i * 2.3) * j / 6, zz)))
        gg.append(row)
    for j in range(6):
        for i in range(24):
            bmc.faces.new((gg[j][i], gg[j][i + 1], gg[j + 1][i + 1], gg[j + 1][i]))
    mec = bpy.data.meshes.new('MS01_TableCloth'); bmc.to_mesh(mec); bmc.free()
    link('MS01_TableCloth', mec, _burl).modifiers.new('t', 'SOLIDIFY').thickness = .005
# 木秤（每三款一把）：掛在左前柱的鉤上
if VAR % 3 == 0:
    sx_ = x0 + .25
    pole('MS01_ScaleBeam', (sx_ - .3, y0 + .04, _hz - .12), (sx_ + .3, y0 + .04, _hz - .1), .008, MW, seg=6)
    pole('MS01_ScaleStr', (sx_, y0 + .04, _hz - .03), (sx_, y0 + .04, _hz - .11), .003, _rope, seg=4)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=.1, depth=.015, location=(sx_ - .28, y0 + .04, _hz - .42))
    o = bpy.context.object; o.name = 'MS01_ScalePan'; o.data.materials.append(MW)
    for c_ in o.users_collection:
        c_.objects.unlink(o)
    col.objects.link(o)
    for a in range(3):
        aa = a * 2.09
        pole(f'MS01_PanStr{a}', (sx_ - .29, y0 + .04, _hz - .12), (sx_ - .28 + .09 * math.cos(aa), y0 + .04 + .09 * math.sin(aa), _hz - .42), .002, _rope, seg=4)
    pole('MS01_Weight', (sx_ + .2, y0 + .04, _hz - .14), (sx_ + .2, y0 + .04, _hz - .22), .02, MW, seg=8)

# ---------- 掛貨：每攤依賣的東西在掛桿上掛不同的貨（跟場景 _TH 同順序）----------
_TH = ['grain', 'pottery', 'baskets', 'herbs', 'chili', 'medicine', 'veg', 'cloth', 'tea', 'sundry',
       'beans', 'sorting', 'freshherb', 'sacks', 'redbean', 'mixed', 'soy', 'wholesale']
TH = _TH[VAR % len(_TH)]


def _m(name, col, rough=.7):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    return m


def _cone(name, a, b, r1, r2, mat, seg=6):
    a, b = Vector(a), Vector(b); d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r1, radius2=r2, depth=d.length, location=(a + b) / 2)
    o = bpy.context.object; o.name = name; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); o.data.materials.append(mat)
    for c_ in o.users_collection:
        c_.objects.unlink(o)
    col.objects.link(o)
    return o


def _ball(name, c, r, mat, sz=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=7, radius=r, location=c); o = bpy.context.object; o.name = name; o.scale = sz
    o.data.materials.append(mat)
    for c_ in o.users_collection:
        c_.objects.unlink(o)
    col.objects.link(o)
    return o


M_CH, M_GA, M_CO = _m('G_Chili', (.45, .04, .02), .45), _m('G_Garlic', (.78, .74, .66), .6), _m('G_Corn', (.78, .55, .1), .55)
M_HB = [_m('G_HerbG', (.15, .26, .07), .8), _m('G_HerbP', (.30, .17, .32), .8), _m('G_HerbY', (.55, .45, .15), .8)]
M_GD, M_BK, M_TX = _m('G_Gourd', (.62, .48, .22), .5), _m('G_Basket', (.55, .44, .26), .85), _m('G_Textile', (.22, .25, .42), .9)
M_TX2 = _m('G_Textile2', (.55, .22, .14), .9)
hooks = [x0 + .35 + k * (W - .7) / 3 for k in range(4)]
skip_first = VAR % 3 == 0   # 那款第一個鉤子掛秤


def chili_str(x):
    top = Vector((x, y0 + .04, _hz - .04))
    _cone('G_ChiliStr', top, top - Vector((0, 0, .75)), .004, .004, _rope, 4)
    for q in range(28):
        a = q * 2.39; p = top - Vector((0, 0, .06 + q * .025))
        d = Vector((math.cos(a), math.sin(a) * .7, -.8)).normalized()
        _cone('G_Chili', p, p + d * .1, .018, .003, M_CH)


def garlic_braid(x):
    top = Vector((x, y0 + .04, _hz - .04))
    for q in range(9):
        p = top - Vector((R.uniform(-.03, .03), 0, .1 + q * .055))
        _ball('G_Garlic', p, .035, M_GA, (1, 1, .85))


def herb_bundle(x, m):
    top = Vector((x, y0 + .04, _hz - .05))
    _cone('G_HerbTie', top, top - Vector((0, 0, .08)), .018, .018, _rope, 6)
    for q in range(18):
        a = q * 2.4; rr = .02 + .05 * (q % 4) / 3
        _cone('G_Herb', top - Vector((0, 0, .08)), top + Vector((math.cos(a) * rr * 1.7, math.sin(a) * rr, -R.uniform(.45, .62))), .014, .05, m, 4)


def corn_bunch(x):
    top = Vector((x, y0 + .04, _hz - .04))
    for q in range(5):
        a = q * 1.25
        p0 = top + Vector((math.cos(a) * .03, math.sin(a) * .03, -.08))
        _cone('G_Corn', p0, p0 + Vector((math.cos(a) * .05, math.sin(a) * .04, -.3)), .04, .022, M_CO, 8)


def gourd(x):
    top = Vector((x, y0 + .04, _hz - .04))
    _cone('G_GourdStr', top, top - Vector((0, 0, .1)), .004, .004, _rope, 4)
    _ball('G_GourdTop', top - Vector((0, 0, .15)), .055, M_GD); _ball('G_GourdBot', top - Vector((0, 0, .27)), .085, M_GD)


def small_basket(x):
    top = Vector((x, y0 + .04, _hz - .04))
    _cone('G_BasketStr', top, top - Vector((0, 0, .12)), .004, .004, _rope, 4)
    _cone('G_Basket', top - Vector((0, 0, .38)), top - Vector((0, 0, .14)), .1, .14, M_BK, 12)


if TH in ('herbs', 'medicine', 'freshherb', 'tea'):
    fill = [lambda x, i=i: herb_bundle(x, M_HB[i % 3]) for i in range(4)]
elif TH in ('chili', 'redbean', 'mixed'):
    fill = [chili_str, garlic_braid, chili_str, garlic_braid]
elif TH in ('grain', 'beans', 'soy', 'sacks', 'sorting', 'wholesale'):
    fill = [corn_bunch, corn_bunch, garlic_braid, corn_bunch]
elif TH in ('pottery', 'sundry'):
    fill = [gourd, small_basket, gourd, small_basket]
elif TH == 'baskets':
    fill = [small_basket] * 4
elif TH == 'veg':
    fill = [garlic_braid, gourd, garlic_braid, chili_str]
else:   # cloth：前樑上搭兩匹布垂下來
    fill = []
    for i, mt in enumerate((M_TX, M_TX2)):
        bmx = bmesh.new(); gg = []
        xc = x0 + .5 + i * (W - 1.0)
        for j in range(8):
            row = []
            for q in range(6):
                row.append(bmx.verts.new((xc - .25 + q * .1, y0 - .02 - .01 * math.sin(q * 2 + j), HF - .02 - .12 * j)))
            gg.append(row)
        for j in range(7):
            for q in range(5):
                bmx.faces.new((gg[j][q], gg[j][q + 1], gg[j + 1][q + 1], gg[j + 1][q]))
        mex = bpy.data.meshes.new('G_Drape'); bmx.to_mesh(mex); bmx.free()
        link('G_Drape', mex, mt).modifiers.new('t', 'SOLIDIFY').thickness = .006
for i, fx in enumerate(fill):
    if i == 0 and skip_first:
        continue
    fx(hooks[i])
print('HANG', VAR, TH)

# 拉繩：前兩根竹竿斜拉到地面木樁
for s_ in (-1, 1):
    pole(f'MS01_Rope{s_}', (s_ * (W / 2), y0, HF - .02), (s_ * (W / 2 + .5), y0 - .55, .05), .005, MW, seg=6)
    box(f'MS01_Stake{s_}', (s_ * (W / 2 + .5), y0 - .55, .06), (.04, .04, .14), MW)

# 原點：地面中心；整理成一個物件群組（根空物件）
root = bpy.data.objects.new(f'MS01_ClothStall_v{VAR}', None); col.objects.link(root)
for o in list(col.objects):
    if o is not root:
        o.parent = root

if 'render' in ARGS:
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.75, .78, .82, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .6
    sd = bpy.data.lights.new('S', 'SUN'); sd.energy = 3.5; sd.color = (1, .9, .75); so = bpy.data.objects.new('S', sd); col.objects.link(so)
    so.rotation_euler = (math.radians(50), 0, math.radians(-35))
    gp = bpy.data.meshes.new('G'); bmg = bmesh.new(); bmesh.ops.create_grid(bmg, x_segments=1, y_segments=1, size=6); bmg.to_mesh(gp); bmg.free()
    gm = bpy.data.materials.new('G'); gm.use_nodes = True
    next(n for n in gm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.35, .33, .3, 1)
    go = bpy.data.objects.new('G', gp); col.objects.link(go); gp.materials.append(gm)
    cam = bpy.data.cameras.new('C'); cam.lens = 35; co = bpy.data.objects.new('C', cam); col.objects.link(co); sc.camera = co
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
        for dv in pr.devices: dv.use = True
        sc.cycles.device = 'GPU'
    except Exception as e:
        print(e)
    sc.render.resolution_x, sc.render.resolution_y = 1200, 800
    for n, loc in (('front', (2.6, -5.2, 1.9)), ('back', (-3.4, 4.6, 2.6))):
        co.location = loc; co.rotation_euler = (Vector((0, 0, 1.1)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = OUT + f'ms01_v{VAR}_{n}.png'
        bpy.ops.render.render(write_still=True)
    for o in (so, go, co):
        bpy.data.objects.remove(o, do_unlink=True)

bpy.ops.wm.save_as_mainfile(filepath=OUT + f'MS01_ClothStall_v{VAR}.blend')
bpy.ops.export_scene.gltf(filepath=OUT + f'assets/MS01_ClothStall_v{VAR}.glb', export_format='GLB', export_apply=True)
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
print('MS01 DONE', VAR, 'tris~', tris, 'W', round(W, 2), 'D', round(D, 2))
