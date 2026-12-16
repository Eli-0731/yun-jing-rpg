# 12/15 Z4 溪西菜園（核心組）：土畦＋地瓜葉、蔥、青江菜、絲瓜棚；中間一條小路從楓樹旁穿過
#   blender -b --factory-startup -P zn04_garden.py -- <tag> [save] [norender]
#   → zones/ZN04_VegGarden_<tag>.blend（save）＋ zones/zn04_<tag>_A/B/C.png
#   座標：原點＝菜園中心（村子裡放在 −64, −49）；+x 往東（溪），+y 往北。楓樹在 (3, 3)，這裡不種。
import bpy, bmesh, math, random, sys
from mathutils import Vector, Matrix, noise
TX = 'D:/chengtian/tooling/textures/'; ZD = 'D:/chengtian/4-素材與快取/a1-scene/zones/'
AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TAG = AV[0] if AV else 'v001'
R = random.Random(1215)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
GW, GD = 23.0, 12.0          # 菜園東西、南北
BL = 9.0                      # 畦長（南北向）


def link(o):
    sc.collection.objects.link(o); return o


def nodes(m):
    m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); return nt, b


def img(nt, path, cs, vec=None, box=False):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True); t.image.colorspace_settings.name = cs
    if box: t.projection = 'BOX'; t.projection_blend = .3
    if vec is not None: nt.links.new(vec, t.inputs['Vector'])
    return t


def mixc(nt, a, b_, mode='MULTIPLY', fac=1.0):
    m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = mode
    if isinstance(fac, float): m.inputs['Factor'].default_value = fac
    else: nt.links.new(fac, m.inputs['Factor'])
    ci = [i for i in m.inputs if i.type == 'RGBA']
    for k, v in enumerate((a, b_)):
        if isinstance(v, tuple): ci[k].default_value = (*v, 1)
        else: nt.links.new(v, ci[k])
    return next(o for o in m.outputs if o.type == 'RGBA')


# ---------------- 材質 ----------------
def mat_soil(name, tint, scale=1.6, nstr=.5):
    """菜畦土：Ground104 掃描乾土，翻過、澆過水的偏深偏潤；Ground036 濕泥用在畦溝"""
    m = bpy.data.materials.new(name); nt, b = nodes(m)
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / scale,) * 3
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); v = mp.outputs['Vector']; P = TX + 'Ground104/Ground104_2K-JPG_'
    c = img(nt, P + 'Color.jpg', 'sRGB', v, True); ao = img(nt, P + 'AmbientOcclusion.jpg', 'Non-Color', v, True)
    rg = img(nt, P + 'Roughness.jpg', 'Non-Color', v, True); nm_ = img(nt, P + 'NormalGL.jpg', 'Non-Color', v, True)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .5; nz.inputs['Detail'].default_value = 3
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .35; cr.color_ramp.elements[1].position = .7
    cr.color_ramp.elements[0].color = (*[t * .72 for t in tint], 1); cr.color_ramp.elements[1].color = (*tint, 1)
    nt.links.new(nz.outputs['Fac'], cr.inputs['Fac'])
    col = mixc(nt, mixc(nt, c.outputs['Color'], ao.outputs['Color']), cr.outputs['Color'])
    nt.links.new(col, b.inputs['Base Color'])
    ma = nt.nodes.new('ShaderNodeMath'); ma.operation = 'ADD'; ma.inputs[1].default_value = .35; ma.use_clamp = True     # 土不反光（逆光時不會發白）
    nt.links.new(rg.outputs['Color'], ma.inputs[0]); nt.links.new(ma.outputs[0], b.inputs['Roughness'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nstr
    nt.links.new(nm_.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


def mat_atlas(name, setname, tint=(1, 1, 1), rough=.55, trans=.28):
    """掃描葉片圖集（ambientCG LeafSet/Foliage）：顏色＋透明＋法線，加一點透光"""
    m = bpy.data.materials.new(name); nt, b = nodes(m); P = TX + f'{setname}/{setname}_2K-JPG_'
    uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    c = img(nt, P + 'Color.jpg', 'sRGB', uv.outputs['UV']); op = img(nt, P + 'Opacity.jpg', 'Non-Color', uv.outputs['UV'])
    nmi = img(nt, P + 'NormalGL.jpg', 'Non-Color', uv.outputs['UV'])
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'Tint'
    col = mixc(nt, mixc(nt, c.outputs['Color'], tint), at.outputs['Color'])
    nt.links.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = .6
    nt.links.new(nmi.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(col, tr.inputs['Color'])
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = trans
    nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    tp = nt.nodes.new('ShaderNodeBsdfTransparent'); mx2 = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(op.outputs['Color'], mx2.inputs[0]); nt.links.new(tp.outputs[0], mx2.inputs[1]); nt.links.new(mx.outputs[0], mx2.inputs[2])
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); nt.links.new(mx2.outputs[0], out.inputs['Surface'])
    return m


def mat_bokchoy():
    """青江菜：葉柄淺綠白、葉片深綠帶光澤；用 UV.x（0 葉柄 → 1 葉尖）分顏色，葉脈用 Wave"""
    m = bpy.data.materials.new('ZN04_BokChoy'); nt, b = nodes(m)
    uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'; sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(uv.outputs['UV'], sp.inputs[0])
    cr = nt.nodes.new('ShaderNodeValToRGB'); E = cr.color_ramp.elements
    E[0].position = .0; E[0].color = (.50, .62, .36, 1); E[1].position = .46; E[1].color = (.36, .52, .22, 1)
    e2 = E.new(.53); e2.color = (.03, .1, .02, 1); e3 = E.new(1.0); e3.color = (.035, .11, .022, 1)
    nt.links.new(sp.outputs['X'], cr.inputs['Fac'])
    # 中肋：葉片中間一條淺色
    ab = nt.nodes.new('ShaderNodeMath'); ab.operation = 'SUBTRACT'; ab.inputs[1].default_value = .5; nt.links.new(sp.outputs['Y'], ab.inputs[0])
    ab2 = nt.nodes.new('ShaderNodeMath'); ab2.operation = 'ABSOLUTE'; nt.links.new(ab.outputs[0], ab2.inputs[0])
    rb = nt.nodes.new('ShaderNodeMapRange'); rb.inputs['From Min'].default_value = .0; rb.inputs['From Max'].default_value = .05
    rb.inputs['To Min'].default_value = .55; rb.inputs['To Max'].default_value = 0; nt.links.new(ab2.outputs[0], rb.inputs['Value'])
    col = mixc(nt, cr.outputs['Color'], (.42, .56, .28), 'MIX', rb.outputs['Result'])
    # 側脈：斜的細紋
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 9; wv.inputs['Distortion'].default_value = 2; wv.inputs['Detail'].default_value = 1
    vm = nt.nodes.new('ShaderNodeVectorMath'); vm.operation = 'ADD'; nt.links.new(uv.outputs['UV'], vm.inputs[0])
    nt.links.new(ab2.outputs[0], vm.inputs[1]); nt.links.new(vm.outputs[0], wv.inputs['Vector'])
    wr = nt.nodes.new('ShaderNodeMapRange'); wr.inputs['From Min'].default_value = .85; wr.inputs['From Max'].default_value = 1; wr.inputs['To Max'].default_value = .18
    nt.links.new(wv.outputs['Fac'], wr.inputs['Value'])
    col = mixc(nt, col, (.3, .42, .2), 'MIX', wr.outputs['Result'])
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'Tint'; col = mixc(nt, col, at.outputs['Color'])
    nt.links.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .34
    bm_ = nt.nodes.new('ShaderNodeBump'); bm_.inputs['Strength'].default_value = .25; nt.links.new(wr.outputs['Result'], bm_.inputs['Height'])
    nt.links.new(bm_.outputs['Normal'], b.inputs['Normal'])
    tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); nt.links.new(col, tr.inputs['Color'])
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .2
    nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); nt.links.new(mx.outputs[0], out.inputs['Surface'])
    return m


def mat_simple(name, col, rough=.6, noise_s=0, ncol=None):
    m = bpy.data.materials.new(name); nt, b = nodes(m); b.inputs['Roughness'].default_value = rough
    if noise_s:
        tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = noise_s
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*col, 1); cr.color_ramp.elements[1].color = (*ncol, 1)
        nt.links.new(nz.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value = (*col, 1)
    return m


M_BED = mat_soil('ZN04_BedSoil', (.30, .21, .14), 1.4, .6)          # 翻過的土，偏深
M_BEDF = mat_soil('ZN04_BedSoilFresh', (.23, .16, .11), 1.1, .8)    # 剛鋤過的畦，更深更粗
M_PATH = mat_soil('ZN04_PathSoil', (.44, .36, .27), 1.8, .35)       # 踩實的畦溝、小路
M_PREV = mat_soil('PREVIEW_Earth', (.72, .66, .55), 1.8, .35)
M_SWP = mat_atlas('ZN04_SweetPotatoLeaf', 'LeafSet029', (.78, .86, .66), .5)
M_SQL = mat_atlas('ZN04_SquashLeaf', 'LeafSet025', (.62, .74, .5), .55)
M_SCL = mat_atlas('ZN04_ScallionLeaf', 'Foliage006', (.7, .95, .7), .4, .2)
M_BOK = mat_bokchoy()
M_BAM = mat_simple('ZN04_BambooPole', (.22, .17, .09), .5, 6, (.34, .27, .14))
M_TWINE = mat_simple('ZN04_Twine', (.38, .3, .18), .8)
M_LUF = mat_simple('ZN04_Luffa', (.12, .24, .06), .45, 14, (.22, .36, .1))
M_STEM = mat_simple('ZN04_Stem', (.18, .3, .09), .6)
M_SPST = mat_simple('ZN04_SweetPotatoStem', (.24, .14, .12), .6)


class MB:
    """收集頂點/面/UV/Tint，最後一次建成一個物件（快）"""
    def __init__(s, name, mat): s.name, s.mat, s.v, s.f, s.uv, s.t = name, mat, [], [], [], []

    def add(s, verts, faces, uvs, tint=(1, 1, 1)):
        o = len(s.v); s.v += verts; s.uv += uvs; s.t += [tint] * len(verts)
        s.f += [tuple(i + o for i in f) for f in faces]

    def build(s, smooth=True):
        me = bpy.data.meshes.new(s.name); me.from_pydata([tuple(v) for v in s.v], [], s.f); me.update()
        ul = me.uv_layers.new(name='UVMap'); ul.data.foreach_set('uv', [c for l in me.loops for c in s.uv[l.vertex_index]])
        ca = me.color_attributes.new('Tint', 'FLOAT_COLOR', 'POINT')
        for i, t in enumerate(s.t): ca.data[i].color = (*t, 1)
        me.materials.append(s.mat)
        for p in me.polygons: p.use_smooth = smooth
        print('MESH', s.name, len(s.f), flush=True)
        return link(bpy.data.objects.new(s.name, me))


def grid_mesh(name, nx, ny, fn, mat):
    vs = []; fs = []
    for jy in range(ny + 1):
        for ix in range(nx + 1): vs.append(fn(ix / nx, jy / ny))
    for jy in range(ny):
        for ix in range(nx):
            a = jy * (nx + 1) + ix; fs.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update(); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    return link(bpy.data.objects.new(name, me))


# ---------------- 地面：整片踩實的土（畦溝、小路），邊緣不規則接草地 ----------------
def edge_noise(x, y):
    return noise.noise(Vector((x * .35, y * .35, 7.1))) * .9
grid_mesh('ZN04_Ground', 115, 60, lambda a, b_: (Vector(((a - .5) * GW, (b_ - .5) * GD, 0))
          + Vector((0, 0, .012 + noise.noise(Vector(((a - .5) * GW * 1.3, (b_ - .5) * GD * 1.3, 2))) * .015
                    - .05 * max(0, max(abs(a - .5) * 2, abs(b_ - .5) * 2) - .88) / .12))), M_PATH)
# 地面四邊往下收（埋進草地裡，不會浮一塊板子）

# ---------------- 土畦：南北向，拱起，頂上有土塊 ----------------
BEDS = [  # (x, 種什麼)；x＝畦中線
    (-10.1, 'trellis'), (-8.4, 'sweetpotato'), (-6.7, 'scallion'), (-5.0, 'bokchoy'), (-3.3, 'seedling'), (-1.6, 'bare'),
    # 1.0 是中間小路（楓樹西邊）
    (5.0, 'sweetpotato'), (6.7, 'scallion'), (8.4, 'bokchoy'), (10.1, 'bokchoy')]
BW, BH = 1.15, .2


def bed_h(u, x0, seed):
    """u：橫向 −1..1；回傳高度"""
    s = 1 - abs(u) ** 3.2
    return BH * max(0, s)


def make_bed(x0, kind, k):
    y0, y1 = -BL / 2 + R.uniform(-.2, .1), BL / 2 + R.uniform(-.1, .2)
    def f(a, b_):
        u = a * 2 - 1; y = y0 + (y1 - y0) * b_
        end = min(1, (y - y0) / .35, (y1 - y) / .35)                         # 兩頭圓收
        x = x0 + u * (BW / 2 + .12) + noise.noise(Vector((x0, y * .4, 1))) * .05
        h = bed_h(u, x0, k) * max(0, end) ** .5
        p = Vector((x, y, 0))
        h += noise.noise(p * 7.5 + Vector((0, 0, k))) * .018 + noise.noise(p * 22) * .007          # 土塊
        if kind == 'bare': h += abs(math.sin(y * 9.5 + noise.noise(p * 2) * 1.5)) * .02 * (1 - abs(u) ** 2)  # 剛鋤過的橫紋
        return (x, y, h - .02)
    o = grid_mesh(f'ZN04_Bed_{k:02d}', 22, 140, f, M_BEDF if kind in ('bare', 'seedling') else M_BED)
    return o, y0, y1


def bed_top(x0, y):
    return BH - .02


# ---------------- 葉片卡：沿長度彎的四邊形條 ----------------
LS029 = [(0.041, 0.705, 0.301, 0.957), (0.707, 0.715, 0.965, 0.953), (0.357, 0.693, 0.646, 0.949), (0.697, 0.346, 0.980, 0.652),
         (0.352, 0.354, 0.652, 0.645), (0.070, 0.363, 0.291, 0.629), (0.016, 0.014, 0.316, 0.316)]
LS029_Y = [(0.414, 0.057, 0.635, 0.283), (0.760, 0.076, 0.947, 0.262)]       # 黃斑葉，少量
LS025 = [(0.018, 0.693, 0.307, 0.986), (0.367, 0.684, 0.643, 0.982), (0.695, 0.699, 0.986, 0.975), (0.684, 0.340, 0.988, 0.660),
         (0.016, 0.361, 0.307, 0.652), (0.371, 0.369, 0.635, 0.645), (0.014, 0.041, 0.318, 0.322), (0.355, 0.035, 0.650, 0.312), (0.701, 0.025, 0.971, 0.303)]
F006 = [(0.529, 0.541, 0.551, 0.975), (0.211, 0.568, 0.242, 0.949), (0.078, 0.043, 0.111, 0.945), (0.383, 0.553, 0.412, 0.930),
        (0.223, 0.008, 0.254, 0.473), (0.385, 0.025, 0.414, 0.473), (0.523, 0.020, 0.557, 0.455), (0.795, 0.045, 0.852, 0.457)]


def card(mb, M, L, W, cell, mode, bend=.15, cup=.1, nx=4, ny=2, tint=(1, 1, 1)):
    """mode 'base-left'：葉基在格子左邊（LeafSet029，尖朝右）；'center'：葉柄接在中間（LeafSet025 圓葉）；'blade'：葉基在下（Foliage006）
       卡片本地：x 沿葉長 0..L，y 橫向，z 往上彎"""
    u0, v0, u1, v1 = cell; vs = []; uvs = []
    for i in range(nx + 1):
        a = i / nx
        for j in range(ny + 1):
            c = j / ny * 2 - 1
            if mode == 'center': x = (a - .5) * L
            else: x = a * L
            y = c * W / 2
            z = -bend * (a if mode != 'center' else abs(a - .5) * 2) ** 2 * L + cup * abs(c) ** 2 * W
            vs.append(M @ Vector((x, y, z)))
            if mode == 'blade': uvs.append((u0 + (j / ny) * (u1 - u0), v0 + a * (v1 - v0)))
            else: uvs.append((u0 + a * (u1 - u0), v0 + (j / ny) * (v1 - v0)))
    fs = []
    for i in range(nx):
        for j in range(ny):
            q = i * (ny + 1) + j; fs.append((q, q + ny + 1, q + ny + 2, q + 1))
    mb.add(vs, fs, uvs, tint)


def tube(mb, pts, r0, r1, sides=5, tint=(1, 1, 1)):
    """細莖：沿點列的細管"""
    vs = []; uvs = []; n = len(pts)
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        a_ = t.orthogonal().normalized(); b_ = t.cross(a_); r = r0 + (r1 - r0) * i / (n - 1)
        for k in range(sides):
            th = k / sides * 2 * math.pi; vs.append(p + (a_ * math.cos(th) + b_ * math.sin(th)) * r); uvs.append((k / sides, i / (n - 1)))
    fs = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for i in range(n - 1) for k in range(sides)]
    mb.add(vs, fs, uvs, tint)


def frame(pos, yaw, pitch, roll=0):
    return Matrix.Translation(pos) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(-pitch, 4, 'Y') @ Matrix.Rotation(roll, 4, 'X')


def jitter_tint(a=.12):
    k = R.uniform(1 - a, 1 + a * .6); return (k * R.uniform(.95, 1.05), k, k * R.uniform(.9, 1.05))


MB_SWP = MB('ZN04_SweetPotato', M_SWP); MB_SWS = MB('ZN04_SweetPotatoStems', M_SPST)
MB_SCL = MB('ZN04_Scallion', M_SCL); MB_BOK = MB('ZN04_BokChoy', M_BOK)
MB_SQL = MB('ZN04_SquashLeaves', M_SQL); MB_VINE = MB('ZN04_Vines', M_STEM)
MB_BAM = MB('ZN04_Trellis', M_BAM); MB_TW = MB('ZN04_Twine', M_TWINE); MB_LUF = MB('ZN04_Luffa', M_LUF)


def sweetpotato(x0, y0, y1):
    """地瓜葉：葉柄 10–20 cm 從地面爬藤上冒出來，葉面朝上微傾；整畦鋪滿，邊上垂下畦溝"""
    n = int((y1 - y0) * BW * 150)
    for _ in range(n):
        u = R.uniform(-1.12, 1.12); y = R.uniform(y0 + .1, y1 - .1); x = x0 + u * BW / 2
        z = bed_h(max(-1, min(1, u)), x0, 0) - .02 if abs(u) <= 1 else -.01
        ph = R.uniform(.06, .2) * (1 - .4 * max(0, abs(u) - .8))
        top = Vector((x, y, z + ph)); yaw = R.uniform(0, 2 * math.pi)
        tube(MB_SWS, [Vector((x - math.cos(yaw) * .05, y - math.sin(yaw) * .05, z)), top + Vector((0, 0, -.02)), top], .0035, .0025, 4)
        cell = R.choice(LS029_Y) if R.random() < .05 else R.choice(LS029); L = R.uniform(.11, .16)
        card(MB_SWP, frame(top, yaw, R.uniform(-.15, .45), R.uniform(-.25, .25)), L, L * (cell[3] - cell[1]) / (cell[2] - cell[0]), cell, 'base-left', .25, .25, tint=jitter_tint())


def scallion(x0, y0, y1):
    """蔥：一畦 5 行，每 9 cm 一叢 3–6 根；管狀葉用對折的兩片卡做出厚度"""
    for row in range(5):
        xr = x0 + (row - 2) * .2
        y = y0 + .25 + R.uniform(0, .05)
        while y < y1 - .25:
            base = Vector((xr + R.uniform(-.02, .02), y, BH - .03))
            for _ in range(R.randint(3, 6)):
                cell = R.choice(F006); L = R.uniform(.3, .5); yaw = R.uniform(0, 2 * math.pi); pit = math.radians(R.uniform(68, 86))
                M = frame(base, yaw, pit)
                tnt = jitter_tint(.1)
                card(MB_SCL, M, L, .014, cell, 'blade', R.uniform(.05, .25), 0, 5, 1, tnt)
                card(MB_SCL, M @ Matrix.Rotation(math.pi / 2, 4, 'X'), L * .98, .012, cell, 'blade', R.uniform(.05, .2), 0, 5, 1, tnt)
            y += R.uniform(.08, .11)


def bokchoy_plant(base, size, k):
    """一棵青江菜：8–12 片葉，葉柄寬扁向上，葉片橢圓微凹，外圈往外翻"""
    nl = R.randint(8, 12); ga = R.uniform(0, 6.28)
    for i in range(nl):
        yaw = ga + i * 2.39996; inner = i / nl                   # 黃金角
        pl = size * R.uniform(.4, .5); bl = size * R.uniform(.55, .72) * (1 - .3 * inner); bw = bl * R.uniform(.72, .85)
        tilt = math.radians(80 - 45 * (1 - inner) + R.uniform(-6, 6))    # 外圈 35°、內圈直立
        M = frame(base, yaw, tilt)
        nx, ny = 9, 4; vs = []; uvs = []
        for a_i in range(nx + 1):
            a = a_i / nx; x = a * (pl + bl)
            if x < pl: w = .022 * size / .3 + .012 * a
            else:
                t = (x - pl) / bl; w = bw * .5 * (math.sin(math.pi * min(1, .15 + t * .7)) ** .5 if t < .75 else math.sqrt(max(0, 1 - ((t - .75) / .25) ** 2)) * math.sin(math.pi * .675) ** .5)
            for j in range(ny + 1):
                c = j / ny * 2 - 1
                z = -.35 * (a ** 2) * (pl + bl) * (1 - inner * .6) + (abs(c) ** 2) * w * .45     # 往外翻＋葉片凹
                vs.append(M @ Vector((x, c * w, z))); uvs.append((x / (pl + bl) * .9 + .0, (c + 1) / 2))
        fs = [(i_ * (ny + 1) + j, (i_ + 1) * (ny + 1) + j, (i_ + 1) * (ny + 1) + j + 1, i_ * (ny + 1) + j + 1) for i_ in range(nx) for j in range(ny)]
        MB_BOK.add(vs, fs, uvs, jitter_tint(.08))


def bokchoy(x0, y0, y1, young=False):
    rows = 4 if not young else 5; sp = .27 if not young else .16
    for row in range(rows):
        xr = x0 + (row - (rows - 1) / 2) * (BW - .2) / (rows - 1); y = y0 + .3 + (row % 2) * sp / 2
        while y < y1 - .3:
            if R.random() > .06:
                s = R.uniform(.2, .3) if not young else R.uniform(.07, .12)
                bokchoy_plant(Vector((xr + R.uniform(-.03, .03), y + R.uniform(-.03, .03), BH - .03)), s, 0)
            y += sp * R.uniform(.92, 1.08)


def trellis(x0, y0, y1):
    """絲瓜棚：竹竿兩兩交叉成人字，頂上一根橫竿；藤爬上竿子，葉子在頂上最密，掛幾條絲瓜"""
    ys = []; y = y0 + .3
    while y < y1: ys.append(y); y += 1.1
    H = 1.95; poles = []
    for y in ys:
        for sgn in (-1, 1):
            b_ = Vector((x0 + sgn * .5 + R.uniform(-.03, .03), y + R.uniform(-.05, .05), -.15))
            t = Vector((x0 - sgn * .08, y, H + R.uniform(-.05, .08)))
            tube(MB_BAM, [b_, b_.lerp(t, .5), t + (t - b_).normalized() * .18], .018, .014, 6); poles.append((b_, t))
        tube(MB_TW, [Vector((x0 - .05, y, H - .06)), Vector((x0, y + .02, H - .03)), Vector((x0 + .05, y, H - .06))], .006, .006, 4)
    tube(MB_BAM, [Vector((x0, ys[0] - .3, H + .02)), Vector((x0, (ys[0] + ys[-1]) / 2, H + .05)), Vector((x0, ys[-1] + .3, H + .02))], .02, .018, 6)
    for sgn in (-1, 1):       # 兩邊中間一根橫竿
        tube(MB_BAM, [Vector((x0 + sgn * .3, ys[0] - .2, H * .45)), Vector((x0 + sgn * .3, ys[-1] + .2, H * .45))], .012, .012, 5)
    # 藤：每根竿子一條，螺旋往上；到頂後沿橫竿亂走
    for (b_, t) in poles:
        pts = []; n = 14
        for i in range(n + 1):
            a = i / n; p = b_.lerp(t, a * .95); th = a * 7 + R.uniform(0, 1)
            pts.append(p + Vector((math.cos(th) * .03, math.sin(th) * .03, 0)) + Vector((0, 0, .15 if i == 0 else 0)))
        tube(MB_VINE, pts, .006, .004, 4)
        for i in range(2, n + 1):          # 沿藤長葉，越高越多
            for _ in range(2 + int(i / n * 4)):
                p = pts[i] + Vector((R.uniform(-.12, .12), R.uniform(-.12, .12), R.uniform(-.05, .05)))
                yaw = R.uniform(0, 6.28); cell = R.choice(LS025); L = R.uniform(.14, .22)
                card(MB_SQL, frame(p, yaw, R.uniform(-.35, .5), R.uniform(-.3, .3)), L, L, cell, 'center', .12, .18, 4, 4, jitter_tint(.14))
    # 棚頂一層葉
    for _ in range(int((ys[-1] - ys[0] + .6) * 150)):
        y = R.uniform(ys[0] - .3, ys[-1] + .3); sgn = R.choice((-1, 1)); a = R.uniform(.55, 1.05)
        p = Vector((x0 + sgn * (.5 - .58 * a) + R.uniform(-.1, .1), y, -.15 + a * (H + .15) + R.uniform(.0, .12)))
        cell = R.choice(LS025); L = R.uniform(.15, .24)
        card(MB_SQL, frame(p, R.uniform(0, 6.28), R.uniform(-.2, .6), R.uniform(-.4, .4)), L, L, cell, 'center', .12, .18, 4, 4, jitter_tint(.14))
    # 絲瓜：從棚下垂，長 35–50 cm，有稜
    for _ in range(11):
        y = R.uniform(ys[0], ys[-1]); sgn = R.choice((-1, 1)); a = R.uniform(.6, .9)
        top = Vector((x0 + sgn * (.5 - .58 * a), y, -.15 + a * (H + .15) - .05)); L = R.uniform(.35, .5)
        tube(MB_VINE, [top + Vector((0, 0, .08)), top], .004, .004, 4)
        lean = Vector((R.uniform(-.06, .06), R.uniform(-.06, .06), -1)).normalized(); pts = [top + lean * L * i / 8 for i in range(9)]
        vs = []; uvs = []; sides = 10
        for i, p in enumerate(pts):
            a_ = i / 8; r = .042 * math.sin(math.pi * min(1, .12 + a_ * .92)) ** .6 + .006
            for k in range(sides):
                th = k / sides * 6.283; rr = r * (1 - .12 * (k % 2))       # 稜
                vs.append(p + Vector((math.cos(th) * rr, math.sin(th) * rr, 0))); uvs.append((k / sides, a_))
        fs = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for i in range(8) for k in range(sides)]
        MB_LUF.add(vs, fs, uvs)


for k, (x0, kind) in enumerate(BEDS):
    o, y0, y1 = make_bed(x0, kind, k)
    if kind == 'sweetpotato': sweetpotato(x0, y0, y1)
    elif kind == 'scallion': scallion(x0, y0, y1)
    elif kind == 'bokchoy': bokchoy(x0, y0, y1)
    elif kind == 'seedling': bokchoy(x0, y0, y1, True)
    elif kind == 'trellis':
        trellis(x0, y0, y1)
        sweetpotato(x0, y0 + 2, y0 + 3.2)      # 棚下零星
for mb in (MB_SWP, MB_SWS, MB_SCL, MB_BOK, MB_SQL, MB_VINE, MB_BAM, MB_TW, MB_LUF):
    if mb.f: mb.build()

# ---------------- 預覽：楓樹位置用一根棕柱代表；四周地面＋天光 ----------------
if 'noground' not in AV:
    grid_mesh('PREVIEW_Ground', 50, 34, lambda a, b_: ((a - .5) * 46, (b_ - .5) * 32, -.03), M_PREV)
    bpy.ops.mesh.primitive_cylinder_add(radius=.35, depth=6, location=(3, 3, 3)); link_ = bpy.context.object; link_.name = 'PREVIEW_MapleTrunk'
sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (.62, .76, .95, 1); bg.inputs[1].default_value = 1.0          # 跟 house_day.py 同一套白天光
sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 4.5; sun.color = (1, .95, .86); sun.angle = .012; so = link(bpy.data.objects.new('Sun', sun))
so.rotation_euler = (math.radians(47), 0, math.radians(-34))
try: sc.render.engine = 'CYCLES'
except TypeError: pass
try:
    pf = bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type = 'OPTIX'; pf.get_devices()
    for x in pf.devices: x.use = True
    sc.cycles.device = 'GPU'
except Exception as e: print(e)
sc.cycles.samples = 96; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 1600, 900
sc.view_settings.view_transform = 'AgX'
if 'save' in AV:
    for o in [o for o in bpy.data.objects if o.name.startswith(('PREVIEW_', 'Sun'))]: o.hide_render = True
    bpy.ops.wm.save_as_mainfile(filepath=ZD + f'ZN04_VegGarden_{TAG}.blend', compress=True)
    for o in [o for o in bpy.data.objects if o.name.startswith(('PREVIEW_', 'Sun'))]: o.hide_render = False
if 'norender' not in AV:
    cam = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); sc.camera = cam
    shots = {'A': ((-4.1, -6.2, 1.5), (-6.5, -1.0, .1), 30),        # 南頭畦溝裡往北看：青江菜、蔥、地瓜葉
             'B': ((12, -14, 9), (-1, 0, 0), 26),                   # 東南高處：整片菜園
             'C': ((-7.6, -3.2, 1.6), (-10.1, -.5, 1.2), 28)}       # 瓜棚
    only = next((a[5:].split(',') for a in AV if a.startswith('only=')), list(shots))
    for k in only:
        loc, tg, ln = shots[k]
        cam.location = loc; cam.data.lens = ln; cam.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = ZD + f'zn04_{TAG}_{k}.png'; bpy.ops.render.render(write_still=True); print('SHOT', k, flush=True)
print('ZN04 DONE')
