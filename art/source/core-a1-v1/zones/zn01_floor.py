# 12/14 Z1 曬穀場（核心組）：夯土地＋邊石＋竹蓆曬穀×5＋穀耙
#   blender -b --factory-startup -P zn01_floor.py -- <tag> [save]
#   → zones/ZN01_ThreshingFloor_<tag>.blend（save）＋ zones/zn01_<tag>_A.png / _B.png（近看、斜上）
import bpy, bmesh, math, random, sys
from mathutils import Vector, Matrix, noise
TX = 'D:/chengtian/tooling/textures/'; ZD = 'D:/chengtian/4-素材與快取/a1-scene/zones/'
AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TAG = AV[0] if AV else 'v001'
R = random.Random(1214)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
PW, PD, PZ = 20.0, 12.0, .06          # 曬穀場 長、寬、比四周高多少


def link(o):
    sc.collection.objects.link(o); return o


def nodes(m):
    m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); return nt, b


def img(nt, path, cs, vec):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True); t.image.colorspace_settings.name = cs
    t.projection = 'BOX'; t.projection_blend = .3; nt.links.new(vec, t.inputs['Vector']); return t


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
def mat_earth(swept=False):
    """夯土：Ground104 乾土掃描，曬白、被掃平；走得多的中間偏淺偏光，邊上偏暗"""
    m = bpy.data.materials.new('ZN01_RammedEarth' if swept else 'PREVIEW_Earth'); nt, b = nodes(m)
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / 1.8,) * 3
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); v = mp.outputs['Vector']; P = TX + 'Ground104/Ground104_2K-JPG_'
    mp2 = nt.nodes.new('ShaderNodeMapping'); mp2.inputs['Scale'].default_value = (1 / 2.3,) * 3; mp2.inputs['Rotation'].default_value = (0, 0, 1.571)
    mp2.inputs['Location'].default_value = (.37, .61, 0); nt.links.new(tc.outputs['Object'], mp2.inputs['Vector']); v2 = mp2.outputs['Vector']
    msk = nt.nodes.new('ShaderNodeTexNoise'); msk.inputs['Scale'].default_value = .35; msk.inputs['Detail'].default_value = 2; nt.links.new(tc.outputs['Object'], msk.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .44; mr.inputs['From Max'].default_value = .56; nt.links.new(msk.outputs['Fac'], mr.inputs['Value']); MK = mr.outputs['Result']
    def two(suf, cs):
        a_ = img(nt, P + suf, cs, v); b2 = img(nt, P + suf, cs, v2); return mixc(nt, a_.outputs['Color'], b2.outputs['Color'], 'MIX', MK)
    class _W:
        def __init__(s_, o): s_.outputs = {'Color': o}
    c = _W(two('Color.jpg', 'sRGB')); ao = _W(two('AmbientOcclusion.jpg', 'Non-Color')); rg = _W(two('Roughness.jpg', 'Non-Color')); nm_ = _W(two('NormalGL.jpg', 'Non-Color'))
    # 大片深淺（不是整片同一個顏色）
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .12; nz.inputs['Detail'].default_value = 3
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .35; cr.color_ramp.elements[1].position = .65
    cr.color_ramp.elements[0].color = (.50, .44, .36, 1); cr.color_ramp.elements[1].color = (.70, .63, .52, 1)
    nt.links.new(nz.outputs['Fac'], cr.inputs['Fac'])
    col = mixc(nt, mixc(nt, c.outputs['Color'], ao.outputs['Color']), cr.outputs['Color'])
    if swept:   # 掃平的夯土：貼圖只留三成，其餘是勻的灰黃土色；大片淺淺的深淺
        col = mixc(nt, col, (.16, .125, .072), 'MIX', .28)
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 1.0 if swept else .62; hs.inputs['Value'].default_value = 1.05
    nt.links.new(col, hs.inputs['Color']); nt.links.new(hs.outputs['Color'], b.inputs['Base Color'])
    ma = nt.nodes.new('ShaderNodeMath'); ma.operation = 'ADD'; ma.inputs[1].default_value = .08; ma.use_clamp = True
    nt.links.new(rg.outputs['Color'], ma.inputs[0]); nt.links.new(ma.outputs[0], b.inputs['Roughness'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = .2 if swept else .35
    nt.links.new(nm_.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


def mat_granite():
    """邊石：Granite002B 掃描花崗岩（跟 QS01 同一套），風化偏暗、邊角沾土"""
    m = bpy.data.materials.new('ZN01_Granite'); nt, b = nodes(m)
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / .9,) * 3
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); v = mp.outputs['Vector']; P = TX + 'Granite002B/Granite002B_2K-JPG_'
    c = img(nt, P + 'Color.jpg', 'sRGB', v); nm_ = img(nt, P + 'NormalGL.jpg', 'Non-Color', v)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    lo = nt.nodes.new('ShaderNodeMapRange'); lo.inputs['From Min'].default_value = -.08; lo.inputs['From Max'].default_value = .06
    lo.inputs['To Min'].default_value = 1; lo.inputs['To Max'].default_value = 0; lo.clamp = True; nt.links.new(sep.outputs['Z'], lo.inputs['Value'])
    col = mixc(nt, c.outputs['Color'], (.36, .34, .30))
    col = mixc(nt, col, (.30, .24, .17), 'MIX', lo.outputs['Result'])      # 貼地那段沾土
    nt.links.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .82
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.2
    nt.links.new(nm_.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


def mat_weave():
    """竹蓆：2/2 斜紋人字編，篾寬 2.4 cm；橫篾、直篾顏色略不同，篾縫暗，篾面有纖維"""
    m = bpy.data.materials.new('ZN01_BambooMat'); nt, b = nodes(m); L = nt.links
    uvn = nt.nodes.new('ShaderNodeUVMap'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(uvn.outputs['UV'], sep.inputs['Vector'])
    W = .024

    def math_(op, a, b_=None, clamp=False):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for k, x in enumerate((a, b_)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[k].default_value = x
            else: L.new(x, n.inputs[k])
        return n.outputs[0]
    u = math_('DIVIDE', sep.outputs['X'], W); v = math_('DIVIDE', sep.outputs['Y'], W)
    i = math_('FLOOR', u); j = math_('FLOOR', v)
    s = math_('FLOORED_MODULO', math_('ADD', i, j), 4.0); over = math_('LESS_THAN', s, 2.0)     # 1＝橫篾在上
    fu = math_('FRACT', u); fv = math_('FRACT', v)
    # 篾縫：在上面那根篾的邊
    def edge(f):
        return math_('MULTIPLY', math_('SUBTRACT', 1.0, math_('ABSOLUTE', math_('SUBTRACT', math_('MULTIPLY', f, 2.0), 1.0))), 14.0, True)
    eh = edge(fv); ev = edge(fu)
    eg = nt.nodes.new('ShaderNodeMix'); eg.data_type = 'FLOAT'; L.new(over, eg.inputs['Factor']); L.new(ev, eg.inputs[2]); L.new(eh, eg.inputs[3])
    gap = eg.outputs[0]
    # 纖維：沿篾的方向拉長的雜訊
    def fiber(stretch):
        cm = nt.nodes.new('ShaderNodeCombineXYZ'); L.new(math_('MULTIPLY', sep.outputs['X'], stretch[0]), cm.inputs['X']); L.new(math_('MULTIPLY', sep.outputs['Y'], stretch[1]), cm.inputs['Y'])
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = 6; L.new(cm.outputs['Vector'], n.inputs['Vector']); return n.outputs['Fac']
    fh = fiber((25, 900)); fvv = fiber((900, 25))
    fm = nt.nodes.new('ShaderNodeMix'); fm.data_type = 'FLOAT'; L.new(over, fm.inputs['Factor']); L.new(fvv, fm.inputs[2]); L.new(fh, fm.inputs[3])
    # 每根篾一個深淺
    hn = nt.nodes.new('ShaderNodeTexWhiteNoise'); hn.noise_dimensions = '1D'
    sel = nt.nodes.new('ShaderNodeMix'); sel.data_type = 'FLOAT'; L.new(over, sel.inputs['Factor']); L.new(i, sel.inputs[2]); L.new(math_('ADD', j, 517.0), sel.inputs[3])
    L.new(sel.outputs[0], hn.inputs['W'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (.24, .17, .075, 1); cr.color_ramp.elements[1].color = (.42, .32, .15, 1)
    tone = math_('ADD', math_('MULTIPLY', hn.outputs['Value'], .5), math_('MULTIPLY', fm.outputs[0], .5))
    L.new(tone, cr.inputs['Fac'])
    # 舊竹蓆：大片曬過的偏灰、髒污
    dn = nt.nodes.new('ShaderNodeTexNoise'); dn.inputs['Scale'].default_value = 2.2; L.new(uvn.outputs['UV'], dn.inputs['Vector'])
    col = mixc(nt, cr.outputs['Color'], (.26, .23, .19), 'MIX', math_('MULTIPLY', dn.outputs['Fac'], .35))
    col = mixc(nt, col, (.05, .035, .018), 'MIX', math_('MULTIPLY', gap, .7))
    L.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .62
    bm_ = nt.nodes.new('ShaderNodeBump'); bm_.inputs['Distance'].default_value = .002
    L.new(math_('SUBTRACT', math_('ADD', math_('MULTIPLY', fm.outputs[0], .3), .7), gap), bm_.inputs['Height']); L.new(bm_.outputs['Normal'], b.inputs['Normal'])
    return m


def mat_grain():
    """稻穀：zn_graintile.py 用真穀粒模型拍的 16 cm 貼圖（顏色＋法線），再疊一小片一小片的乾濕深淺"""
    m = bpy.data.materials.new('ZN01_Grain'); nt, b = nodes(m); L = nt.links; P = ZD + 'tex/Grain_'
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / .16,) * 3
    L.new(tc.outputs['Object'], mp.inputs['Vector']); v = mp.outputs['Vector']
    c = img(nt, P + 'Color.png', 'sRGB', v); nm_ = img(nt, P + 'NormalGL.png', 'Non-Color', v)
    cl = nt.nodes.new('ShaderNodeTexNoise'); cl.inputs['Scale'].default_value = 9; cl.inputs['Detail'].default_value = 4; L.new(tc.outputs['Object'], cl.inputs['Vector'])
    clr = nt.nodes.new('ShaderNodeValToRGB'); clr.color_ramp.elements[0].color = (.72, .60, .40, 1); clr.color_ramp.elements[1].color = (.98, .84, .58, 1); L.new(cl.outputs['Fac'], clr.inputs['Fac'])
    L.new(mixc(nt, c.outputs['Color'], clr.outputs['Color']), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .55
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 1.0; L.new(nm_.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m


def mat_wood():
    m = bpy.data.materials.new('ZN01_OldWood'); nt, b = nodes(m); L = nt.links
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (40, 40, 2.5); L.new(tc.outputs['Object'], mp.inputs['Vector'])
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3; n.inputs['Detail'].default_value = 8; L.new(mp.outputs['Vector'], n.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (.10, .07, .045, 1); cr.color_ramp.elements[1].color = (.30, .23, .15, 1)
    L.new(n.outputs['Fac'], cr.inputs['Fac']); L.new(cr.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .78
    bm_ = nt.nodes.new('ShaderNodeBump'); bm_.inputs['Distance'].default_value = .002; L.new(n.outputs['Fac'], bm_.inputs['Height']); L.new(bm_.outputs['Normal'], b.inputs['Normal'])
    return m


M_EARTH, M_GRAN, M_WEAVE, M_GRAIN, M_WOOD = mat_earth(True), mat_granite(), mat_weave(), mat_grain(), mat_wood()
M_PREV = mat_earth()


def mesh(name, verts, faces, mat, smooth=True, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    if uv:
        ul = me.uv_layers.new(name='UVMap'); ul.data.foreach_set('uv', [c for l in me.loops for c in uv(me.vertices[l.vertex_index].co)])
    me.materials.append(mat)
    for p in me.polygons: p.use_smooth = smooth
    o = bpy.data.objects.new(name, me); return link(o)


def grid(nx, ny, fn):
    vs = []; fs = []
    for jy in range(ny + 1):
        for ix in range(nx + 1): vs.append(fn(ix / nx, jy / ny))
    for jy in range(ny):
        for ix in range(nx):
            a = jy * (nx + 1) + ix; fs.append((a, a + 1, a + nx + 2, a + nx + 1))
    return vs, fs


# ---------------- 夯土地 ----------------
def pad_h(x, y):
    """中間微微拱起（排水），表面有很淺的起伏和踩出來的凹"""
    ex = min(PW / 2 - abs(x), PD / 2 - abs(y))
    return PZ + .025 * min(1, ex / 4) + .006 * noise.noise(Vector((x * .9, y * .9, 3))) + .003 * noise.noise(Vector((x * 4, y * 4, 7)))
NX, NY = 160, 96
vs, fs = grid(NX, NY, lambda a, b_: ((a - .5) * PW, (b_ - .5) * PD, pad_h((a - .5) * PW, (b_ - .5) * PD)))
pad = mesh('ZN01_Pad', vs, fs, M_EARTH)
# 邊上往下收的土坡（接到四周地面，不會浮著）
ring = []; K = 4 * 64
def perim(t):
    L_ = 2 * (PW + PD); s = t * L_
    if s < PW: return (-PW / 2 + s, -PD / 2), (0, -1)
    s -= PW
    if s < PD: return (PW / 2, -PD / 2 + s), (1, 0)
    s -= PD
    if s < PW: return (PW / 2 - s, PD / 2), (0, 1)
    s -= PW; return (-PW / 2, PD / 2 - s), (-1, 0)
vs = []; fs = []
for k in range(K):
    (x, y), (nx_, ny_) = perim(k / K); w = .55 + .25 * noise.noise(Vector((x * .5, y * .5, 1)))
    vs += [(x - nx_ * .02, y - ny_ * .02, PZ - .005), (x + nx_ * w * .5, y + ny_ * w * .5, PZ * .35), (x + nx_ * w, y + ny_ * w, -.06)]
for k in range(K):
    a, b_ = k * 3, ((k + 1) % K) * 3
    fs += [(a, b_, b_ + 1, a + 1), (a + 1, b_ + 1, b_ + 2, a + 2)]
mesh('ZN01_PadSkirt', vs, fs, M_EARTH)

# ---------------- 邊石：一圈半埋的方整花崗岩，有的歪、有的缺 ----------------
bmS = bmesh.new()
def stone(cx, cy, ln, wd, ht, rz, tilt):
    m4 = Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(tilt, 4, 'X')
    ret = bmesh.ops.create_cube(bmS, size=1, matrix=m4 @ Matrix.Diagonal((ln, wd, ht, 1)) @ Matrix.Translation((0, 0, 0)))
    vv = ret['verts']
    for v_ in vv:
        lv = (m4.inverted() @ v_.co)
        if lv.z > 0: v_.co += Vector((R.uniform(-.015, .015), R.uniform(-.015, .015), R.uniform(-.02, .008)))   # 頂面不平
        else: v_.co += Vector((R.uniform(-.03, .03), R.uniform(-.03, .03), 0))
    bmesh.ops.bevel(bmS, geom=[e for e in bmS.edges if all(x in vv for x in e.verts)], offset=.012, segments=1, affect='EDGES')
L_ = 2 * (PW + PD); s = 0.0; nst = 0
while s < L_ - .3:
    ln = R.uniform(.38, .62)
    if R.random() < .05: s += ln * .8; continue                               # 偶爾缺一塊
    (x, y), (nx_, ny_) = perim((s + ln / 2) / L_)
    rz = math.atan2(ny_, nx_) + math.pi / 2 + R.uniform(-.06, .06)
    off = .16 + R.uniform(-.03, .04)
    stone(x + nx_ * off, y + ny_ * off, ln - .025, R.uniform(.2, .28), R.uniform(.22, .3), rz, R.uniform(-.06, .06))
    s += ln; nst += 1
for v_ in bmS.verts: v_.co.z += PZ - .12                                     # 上面露出 1–8 cm
me = bpy.data.meshes.new('ZN01_EdgeStones'); bmS.to_mesh(me); bmS.free(); me.materials.append(M_GRAN)
ost = link(bpy.data.objects.new('ZN01_EdgeStones', me))
print('STONES', nst)

# ---------------- 竹蓆＋稻穀 ----------------
MW, MD = 3.2, 2.2
def mat_surface(seed, lift):
    """竹蓆自己的形狀：不是平板——中間微凹，四角往上翹（曬久了），有一兩道摺痕"""
    rr = random.Random(seed); cs = [rr.uniform(.02, .08) * (1 if rr.random() < .8 else 0) for _ in range(4)]; fold = rr.uniform(-.3, .3)
    def h(x, y):
        u, v = x / (MW / 2), y / (MD / 2)
        corner = max(0, abs(u) - .7) / .3 * max(0, abs(v) - .6) / .4
        k = (0 if u < 0 else 1) + (0 if v < 0 else 2)
        z = .004 + cs[k] * corner ** 1.6 + .006 * noise.noise(Vector((x * 1.3 + seed, y * 1.3, 2)))
        z += .006 * math.exp(-((u - fold) * 12) ** 2)                            # 摺痕
        return z + lift
    return h


def make_mat(tag, cx, cy, rz, seed, fill):
    """fill: 'full' 鋪滿耙溝、'heap' 堆在一邊、'empty' 空的"""
    h = mat_surface(seed, PZ + .03)
    root = link(bpy.data.objects.new('ZN01_' + tag, None)); root.location = (cx, cy, 0); root.rotation_euler.z = rz
    vs, fs = grid(96, 66, lambda a, b_: ((a - .5) * MW, (b_ - .5) * MD, h((a - .5) * MW, (b_ - .5) * MD)))
    sh = mesh('ZN01_' + tag + '_Mat', vs, fs, M_WEAVE, uv=lambda co: (co.x + MW / 2, co.y + MD / 2)); sh.parent = root
    sol = sh.modifiers.new('t', 'SOLIDIFY'); sol.thickness = .004; sol.offset = -1
    # 包邊竹條（比蓆面高一點）
    bmB = bmesh.new()
    for (ax, ay, bx, by) in ((-1, -1, 1, -1), (1, -1, 1, 1), (1, 1, -1, 1), (-1, 1, -1, -1)):
        n_ = 24
        for k in range(n_):
            t0, t1 = k / n_, (k + 1) / n_
            p0 = Vector((ax + (bx - ax) * t0, ay + (by - ay) * t0, 0)) * .5; p1 = Vector((ax + (bx - ax) * t1, ay + (by - ay) * t1, 0)) * .5
            p0.x *= MW; p0.y *= MD; p1.x *= MW; p1.y *= MD
            p0.z = h(p0.x, p0.y) + .006; p1.z = h(p1.x, p1.y) + .006
            d = (p1 - p0); mid = (p0 + p1) / 2
            bmesh.ops.create_cube(bmB, size=1, matrix=Matrix.Translation(mid) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, 'Z') @ Matrix.Rotation(math.atan2(d.z, d.xy.length), 4, 'Y').inverted() @ Matrix.Diagonal((d.length + .004, .032, .012, 1)))
    me = bpy.data.meshes.new('ZN01_' + tag + '_Rim'); bmB.to_mesh(me); bmB.free(); me.materials.append(M_WEAVE)
    rim = link(bpy.data.objects.new('ZN01_' + tag + '_Rim', me)); rim.parent = root
    if fill == 'empty':
        return root
    # 稻穀層
    gx, gy = MW / 2 - .14, MD / 2 - .14; ph = R.uniform(0, 6); ang = R.choice((0, math.pi / 2)) if fill == 'full' else 0
    def gz(x, y):
        u, v = x / gx, y / gy
        edge = max(0.0, min(1.0, (1 - max(abs(u), abs(v)) + .04 * noise.noise(Vector((x * 6, y * 6, seed)))) * 9))
        if fill == 'full':
            c_ = x * math.cos(ang) + y * math.sin(ang); l_ = -x * math.sin(ang) + y * math.cos(ang)
            # 耙齒拖出的細溝：9 cm 一道，耙的路線會彎；兩段耙痕之間有交疊的接縫
            c2 = c_ + .05 * math.sin(l_ * 1.7 + ph) + .02 * noise.noise(Vector((l_ * .8, seed, 1)))
            k_ = (c2 / .09) % 1.0; tine = 1 - abs(k_ * 2 - 1) ** .6
            band = .5 + .5 * math.sin(c_ / .62 * math.pi + ph * 2)           # 一耙寬約 60 cm，耙跟耙之間深淺不同
            t = .02 + .007 * tine * (.6 + .4 * band) + .004 * noise.noise(Vector((x * 3, y * 3, seed + 5)))
        else:   # 收成一堆：一邊高、一邊剩薄薄一層
            d = math.hypot((x - gx * .45) / 1.0, (y + gy * .1) / .8)
            t = max(.006, .32 * max(0, 1 - d) ** 1.4) + .004 * noise.noise(Vector((x * 3, y * 3, seed + 5)))
        return h(x, y) + .003 + t * edge
    vs, fs = grid(300, 208, lambda a, b_: ((a - .5) * 2 * gx, (b_ - .5) * 2 * gy, gz((a - .5) * 2 * gx, (b_ - .5) * 2 * gy)))
    gr = mesh('ZN01_' + tag + '_Grain', vs, fs, M_GRAIN); gr.parent = root
    # 掉在蓆外地上的零星穀粒
    bmG = bmesh.new()
    for _ in range(140):
        a_ = R.uniform(0, 6.283); rr_ = R.uniform(0, 1) ** 2 * .5
        side = R.randrange(4); px = (R.uniform(-1, 1) * MW / 2) if side < 2 else (MW / 2 + rr_) * (1 if side == 2 else -1)
        py = ((MD / 2 + rr_) * (1 if side == 0 else -1)) if side < 2 else R.uniform(-1, 1) * MD / 2
        bmesh.ops.create_icosphere(bmG, subdivisions=1, radius=1, matrix=Matrix.Translation((px, py, PZ + .025 + .002)) @ Matrix.Rotation(a_, 4, 'Z') @ Matrix.Diagonal((.0036, .0016, .0014, 1)))
    me = bpy.data.meshes.new('ZN01_' + tag + '_Spill'); bmG.to_mesh(me); bmG.free(); me.materials.append(M_GRAIN)
    sp = link(bpy.data.objects.new('ZN01_' + tag + '_Spill', me)); sp.parent = root
    return root


MATS = [('MatA', -5.8, 3.0, .02, 1, 'full'), ('MatB', -2.1, 3.1, -.03, 2, 'full'), ('MatF', 1.6, 2.9, .015, 6, 'full'), ('MatG', 5.3, 3.05, -.02, 7, 'full'),
        ('MatC', -5.7, .3, .05, 3, 'heap'), ('MatD', -1.9, .35, -.02, 4, 'full'), ('MatH', 1.75, .25, .03, 8, 'full'),
        ('MatI', -4.0, -2.45, -.04, 9, 'full'), ('MatJ', -.3, -2.4, .02, 10, 'full'), ('MatE', 3.5, -2.55, .07, 5, 'empty')]
for tag, cx, cy, rz, sd, fill in MATS:
    make_mat(tag, cx, cy, rz, sd, fill)

# ---------------- 穀耙（木）：擱在 MatB 邊上，柄伸到地上 ----------------
bmR = bmesh.new()
def box(c, size, rot=Matrix()):
    bmesh.ops.create_cube(bmR, size=1, matrix=Matrix.Translation(c) @ rot @ Matrix.Diagonal((*size, 1)))
board = Vector((-2.1 + .6, 3.1 - .5, PZ + .03 + .055))
box(board, (.06, .62, .09))                                                    # 耙板
for k in range(7): box(board + Vector((-.045, -.27 + k * .09, -.045)), (.03, .025, .045))   # 耙齒
hd = Vector((1, -.15, .06)).normalized(); rt = Vector((1, 0, 0)).rotation_difference(hd).to_matrix().to_4x4()
bmesh.ops.create_cone(bmR, cap_ends=True, segments=10, radius1=.018, radius2=.016, depth=1.75, matrix=Matrix.Translation(board + hd * .9) @ rt @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
me = bpy.data.meshes.new('ZN01_Rake'); bmR.to_mesh(me); bmR.free(); me.materials.append(M_WOOD)
for p in me.polygons: p.use_smooth = False
link(bpy.data.objects.new('ZN01_Rake', me))

# ---------------- 預覽：周圍一圈地面＋天光 ----------------
if 'noground' not in AV:
    vs, fs = grid(40, 30, lambda a, b_: ((a - .5) * 40, (b_ - .5) * 30, -.06))
    g = mesh('PREVIEW_Ground', vs, fs, M_PREV)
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
    bpy.ops.wm.save_as_mainfile(filepath=ZD + f'ZN01_ThreshingFloor_{TAG}.blend', compress=True)
    for o in [o for o in bpy.data.objects if o.name.startswith(('PREVIEW_', 'Sun'))]: o.hide_render = False
if 'norender' not in AV:
    cam = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); sc.camera = cam
    for k, (loc, tg, ln) in {'A': ((-.6, -3.6, 1.55), (-3.6, 1.0, .05), 30), 'B': ((9, -13, 7.5), (-1, 0, 0), 28)}.items():
        cam.location = loc; cam.data.lens = ln; cam.rotation_euler = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = ZD + f'zn01_{TAG}_{k}.png'; bpy.ops.render.render(write_still=True); print('SHOT', k, flush=True)
print('ZN01 DONE')
