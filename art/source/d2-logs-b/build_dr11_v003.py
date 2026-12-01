# DR11 翻起的倒樹根盤 B v003（重做）：大樹倒下時連根掀起、立起來的一片扁圓根盤。
#   v002 審圖（Unity 預覽）：像一塊上面長草的土墩——泥丘厚 1.2 m、上緣苔簷往前蓋住正面、正面看不到放射粗根。
#   v003 從頭重寫，不再沿用 DR06 的泥丘零件：
#     - 根盤：寬約 3 m、高約 2.7 m 的扁圓盤，中心厚約 0.65 m、往邊緣收薄、邊緣圓，往後仰 14°，下緣埋進地面一點；
#     - 正面（原本的根底，朝 -X）：根頸一團、一截往前戳的斷主根，九根粗根從根頸放射到邊緣、
#       每根分出副根，邊緣外伸出淺色斷口；粗根之間是泥土、卡著石頭、貼著細根，下半垂著細根鬚；
#     - 背面（原本的林地地表，朝 +X）：苔與草皮；一截倒下的樹幹從背面中心伸出、落到地上、斷頭；
#     - 頂部的草只在邊緣一圈（背面翻過來的草皮露出一道邊），正面以裸根和泥土為主；
#     - 根盤前方地上一個掀起後留下的橢圓凹坑（約 2.9 × 2.0 m、深約 0.45 m），坑緣翻起的土唇、土塊、幾顆石頭；外圈貼回 z = 0。
#   一支程式從建模、烘貼圖（2048：Albedo／Normal／ORM／MaskURP）、植物、LOD、碰撞到匯出；遊戲網格就是建模網格（不做高模烘低模）。
# 座標沿用 DR11：朝外的根面向 -X、樹幹往 +X，z = 0 是地面；匯出前原點移到 LOD0 本體外框的底部中心。
# 用法（背景，不要加 --factory-startup）：
#   blender -b --python build_dr11_v003.py -- all          建模＋烘焙＋匯出＋審圖
#   blender -b --python build_dr11_v003.py -- grey <dir>   只建模、出灰模審圖（快）
import bpy, bmesh, math, os, sys, json, random, time
import numpy as np
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
ID, VER = 'DR11_RootPlate_B', 'v003'
DET = 'Detail_DR11_Plants'
EXP = f'{REPO}/art/exports/d2-logs-b/{ID}'
TEX = f'{EXP}/Textures_{VER}'
PREV = f'{REPO}/art/previews/d2-logs-b/{ID}/{VER}'
SIZE = 2048

# ---------------------------------------------------------------- 尺寸
W2, H2 = 1.50, 1.36          # 根盤半寬（Y）、半高（盤面內）
ZC = 1.22                    # 盤心離地（仰角前）
TF, TB = .30, .35            # 盤心正面、背面厚（合計 0.65 m）
TILT = 14.0                  # 往後（+X）仰
HUB = (0.0, -.10)            # 根頸在盤面上的位置（y, 盤內高度相對盤心）
PIT_C, PIT_A, PIT_B, PIT_D = -1.30, 1.00, 1.45, .0     # 凹坑中心 x、半長（X）、半寬（Y）、深
PIT_OUT = 1.55               # 地塊外緣（以凹坑半徑為 1）
TR_R, TR_L = .50, 4.30       # 樹幹半徑、從盤心量的長（樹幹軸線垂直盤面：這片盤就是樹的底部）


def rng(seed):
    return random.Random(seed)


def fbm(p, oct_=4, s=1.0):
    return noise.fractal(Vector(p) * s, .5, 2.0, oct_, noise_basis='PERLIN_ORIGINAL')


def sm(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


ROT = Matrix.Rotation(math.radians(TILT), 4, 'Y')


def outline(th):
    """盤緣半徑倍率：橢圓加不規則起伏，右下一個崩口、左上一個缺角。"""
    k = (1 + .055 * math.sin(3 * th + .7) + .035 * math.sin(7 * th + 2.1) + .025 * math.sin(13 * th + .4) + .018 * math.sin(23 * th + 1.7)
         + .016 * math.sin(37 * th + .9) + .010 * math.sin(53 * th + 2.6))
    for c, w, d in ((-.55, .32, .10), (2.35, .22, .06)):
        dd = (th - c + math.pi) % (2 * math.pi) - math.pi
        k -= d * math.exp(-(dd / w) ** 2)
    return k


def plate_pt(r, th, side):
    """盤面（仰角前的本地座標）：side=-1 正面、+1 背面。r 0..1、th 盤內角度（0 = +Y、90° = 上）。"""
    k = outline(th)
    y, zl = r * W2 * k * math.cos(th), r * H2 * k * math.sin(th)
    T = TF if side < 0 else TB
    prof = max(0.0, 1 - r ** 3.2) ** .42
    x = side * T * prof
    if side < 0:
        # 正面：中央略凹（根頸周圍原本的根底）、外圈一道唇；泥面起伏
        x += .07 * math.exp(-(r / .45) ** 2) - .03 * math.exp(-((r - .78) / .12) ** 2)
        x -= (.05 * fbm((y * 1.1, zl * 1.1, 3.1), 4) + .025 * fbm((y * 4, zl * 4, 5.3), 3)) * prof
    else:
        x += .03 * fbm((y * 1.1, zl * 1.1, 7.7), 3) * prof
    return Vector((x, y, ZC + zl))


def world(p):
    return ROT @ p


# ---------------------------------------------------------------- 網格工具
class MB:
    """收集頂點、面、每面材質、每角 UV（grain）、每點屬性，最後建成一個物件。"""

    def __init__(s):
        s.v, s.f, s.mi, s.uv, s.attr = [], [], [], [], {}

    def add_v(s, p, **a):
        s.v.append(tuple(p))
        for k, val in a.items():
            s.attr.setdefault(k, {})[len(s.v) - 1] = val
        return len(s.v) - 1

    def add_f(s, idx, m, uv=None):
        s.f.append(tuple(idx)); s.mi.append(m); s.uv.append(uv or [(0, 0)] * len(idx))

    def build(s, name, mats):
        me = bpy.data.meshes.new(name)
        me.from_pydata(s.v, [], s.f)
        me.update()
        for m in mats:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', s.mi)
        uvl = me.uv_layers.new(name='grain')
        flat = [c for fuv in s.uv for uv in fuv for c in uv]
        uvl.data.foreach_set('uv', flat)
        for k, d in s.attr.items():
            a = me.attributes.new(k, 'FLOAT', 'POINT')
            vals = np.zeros(len(s.v), np.float32)
            for i, val in d.items():
                vals[i] = val
            a.data.foreach_set('value', vals)
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        return o


def frames(pts):
    """沿路徑的平行移動座標系。"""
    T = [(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(len(pts))]
    a = Vector((0, 0, 1)) if abs(T[0].z) < .9 else Vector((1, 0, 0))
    N = [(a - T[0] * a.dot(T[0])).normalized()]
    for i in range(1, len(pts)):
        n = N[-1] - T[i] * N[-1].dot(T[i])
        N.append(n.normalized() if n.length > 1e-6 else N[-1])
    return T, N


def tube(mb, pts, rads, sides, mat, seed, cap0=False, cap1=None, lobes=0, amp=0.0, moss=None, flat=1.0, up=None):
    """沿路徑放樣成管（樹皮粗根）。grain UV：u 繞一圈、v 沿長度（公尺）。cap1=材質編號時尾端封淺色斷口。"""
    R = rng(seed)
    T, N = frames(pts)
    spin = R.uniform(0, 6.3)
    if up is not None:
        up = [Vector(u) for u in up]
        for _ in range(3):
            up = [(up[max(i - 1, 0)] + up[i] * 2 + up[min(i + 1, len(up) - 1)]).normalized() for i in range(len(up))]
    rings, L = [], 0.0
    prev_n = None
    for i, p in enumerate(pts):
        if i:
            L += (p - pts[i - 1]).length
        B = T[i].cross(N[i])
        n_, b_ = N[i], B
        if up is not None:                                   # 貼地的根：把扁的方向對著盤面法線
            u = up[i] - T[i] * up[i].dot(T[i])
            if u.length > 1e-6:
                n_ = u.normalized()
                if prev_n is not None and n_.dot(prev_n) < 0:
                    n_ = -n_
                prev_n = n_
                b_ = T[i].cross(n_)
        ring = []
        for j in range(sides):
            a = 2 * math.pi * j / sides
            am = amp[i] if isinstance(amp, (list, tuple)) else amp
            r = rads[i] * (1 + am * math.sin(lobes * a + spin + L * 2.3 * (0 if isinstance(amp, (list, tuple)) else 1)) + .06 * fbm((p.x * 3, p.y * 3, p.z * 3 + seed), 2))
            off = n_ * (math.cos(a) * r * flat) + b_ * (math.sin(a) * r)
            ring.append(mb.add_v(p + off, moss=(moss[i] if moss else 0.0)))
        rings.append((ring, L))
    for i in range(len(rings) - 1):
        (r0, l0), (r1, l1) = rings[i], rings[i + 1]
        for j in range(sides):
            j1 = (j + 1) % sides
            mb.add_f((r0[j], r0[j1], r1[j1], r1[j]), mat,
                     [(j / sides, l0), ((j + 1) / sides, l0), ((j + 1) / sides, l1), (j / sides, l1)])
    if cap0:
        r0 = rings[0][0]
        c = mb.add_v(pts[0] - T[0] * rads[0] * .3)
        v0, v1 = Vector(mb.v[r0[0]]), Vector(mb.v[r0[1]])
        flip = (v0 - Vector(mb.v[c])).cross(v1 - Vector(mb.v[c])).dot(-T[0]) < 0
        for j in range(sides):
            mb.add_f((r0[j], r0[(j + 1) % sides], c) if not flip else (r0[(j + 1) % sides], r0[j], c), mat, [(.5, .5), (.5, .5), (.5, .5)])
    if cap1 is not None:
        r1 = rings[-1][0]
        # 斷口：中心微凸、邊上三兩根木刺
        c = mb.add_v(pts[-1] + T[-1] * rads[-1] * .25)
        v0, v1 = Vector(mb.v[r1[0]]), Vector(mb.v[r1[1]])
        flip = (v0 - Vector(mb.v[c])).cross(v1 - Vector(mb.v[c])).dot(T[-1]) < 0
        for j in range(sides):
            a0, a1 = 2 * math.pi * j / sides, 2 * math.pi * (j + 1) / sides
            mb.add_f((r1[j], r1[(j + 1) % sides], c) if not flip else (r1[(j + 1) % sides], r1[j], c), cap1,
                     [(.5 + .5 * math.cos(a0), .5 + .5 * math.sin(a0)), (.5 + .5 * math.cos(a1), .5 + .5 * math.sin(a1)), (.5, .5)])
    return rings


def lump(mb, c, rx, ry, rz, mat, seed, sub=2, rot=None, rough=.25, attr=None, facet=0.0, uvp=False):
    """凹凸的團塊（石頭、土塊、根頸）。"""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    R = rng(seed)
    o = Vector((R.uniform(0, 50), R.uniform(0, 50), R.uniform(0, 50)))
    rot = rot or Matrix.Identity(3)
    idx = {}
    for v in bm.verts:
        d = v.co.normalized()
        k = 1 + rough * fbm(d * 1.6 + o, 3) - facet * max(0.0, max(abs(d.x), abs(d.y), abs(d.z)) - .75)  # 石頭削平成幾個面
        p = Vector((d.x * rx, d.y * ry, d.z * rz)) * k
        idx[v] = mb.add_v(c + rot @ p, **(attr or {}))
    for f in bm.faces:
        ids = [idx[v] for v in f.verts]
        us = [math.atan2(v.co.z, v.co.y) / (2 * math.pi) % 1.0 for v in f.verts]
        if max(us) - min(us) > .5:
            us = [u + 1 if u < .5 else u for u in us]
        if uvp:                                          # 平面投影（根頸：樹皮紋順著一個方向，不會繞成貝殼紋）
            mb.add_f(ids, mat, [(v.co.y * ry * .9 + v.co.x * rx * .4, v.co.z * rz * .9) for v in f.verts])
        else:
            mb.add_f(ids, mat, [(u, math.hypot(v.co.y, v.co.z) * .5 + v.co.x * .1) for u, v in zip(us, f.verts)])
    bm.free()


# ---------------------------------------------------------------- 材質（程序紋理，只用來烘焙和灰模）
def _mat(name, build_fn):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bs.outputs[0], out.inputs[0])
    build_fn(nt, bs)
    return m


def _n(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def _ramp(nt, fac, stops):
    r = _n(nt, 'ShaderNodeValToRGB')
    el = r.color_ramp.elements
    while len(el) > 2:
        el.remove(el[-1])
    for i, (pos, col) in enumerate(stops):
        e = el[i] if i < 2 else el.new(pos)
        e.position = pos
        e.color = (*col, 1)
    nt.links.new(fac, r.inputs[0])
    return r.outputs[0]


def _noise(nt, vec, scale, detail=6, rough=.55):
    n = _n(nt, 'ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = rough
    if vec is not None:
        nt.links.new(vec, n.inputs['Vector'])
    return n


def _attr(nt, name):
    a = _n(nt, 'ShaderNodeAttribute', attribute_name=name, attribute_type='GEOMETRY')
    return a.outputs['Fac']


def _mix(nt, fac, a, b):
    m = _n(nt, 'ShaderNodeMix', data_type='RGBA')
    nt.links.new(fac, m.inputs[0])
    for s, v in ((6, a), (7, b)):
        if isinstance(v, tuple):
            m.inputs[s].default_value = (*v, 1)
        else:
            nt.links.new(v, m.inputs[s])
    return m.outputs[2]


def _math(nt, op, a, b=None, clamp=True):
    m = _n(nt, 'ShaderNodeMath', operation=op, use_clamp=clamp)
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            m.inputs[i].default_value = v
        else:
            nt.links.new(v, m.inputs[i])
    return m.outputs[0]


def _bump(nt, bs, h, strength, dist=.02):
    b = _n(nt, 'ShaderNodeBump')
    b.inputs['Strength'].default_value = strength
    b.inputs['Distance'].default_value = dist
    nt.links.new(h, b.inputs['Height'])
    nt.links.new(b.outputs[0], bs.inputs['Normal'])


MOSS1, MOSS2 = (.055, .07, .018), (.12, .13, .04)


def mat_soil(nt, bs):
    """泥面：深褐、中褐斑，小砂礫，貼背面草皮那邊用 moss 屬性混苔。"""
    tc = _n(nt, 'ShaderNodeTexCoord').outputs['Object']
    n1 = _noise(nt, tc, 2.6, 6)
    base = _ramp(nt, n1.outputs['Fac'], [(.3, (.028, .019, .013)), (.72, (.075, .05, .032))])
    vor = _n(nt, 'ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 38
    nt.links.new(tc, vor.inputs['Vector'])
    grit = _math(nt, 'LESS_THAN', vor.outputs['Distance'], .12)
    base = _mix(nt, _math(nt, 'MULTIPLY', grit, .5), base, (.13, .105, .08))
    # 細根網：拉長的噪聲細線
    mp = _n(nt, 'ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (14, 3, 14)
    nt.links.new(tc, mp.inputs['Vector'])
    wv = _n(nt, 'ShaderNodeTexWave', wave_type='BANDS')
    wv.inputs['Scale'].default_value = 3.0
    wv.inputs['Distortion'].default_value = 9
    wv.inputs['Detail'].default_value = 4
    nt.links.new(mp.outputs[0], wv.inputs['Vector'])
    fibre = _math(nt, 'GREATER_THAN', wv.outputs['Fac'], .93)
    base = _mix(nt, _math(nt, 'MULTIPLY', fibre, .55), base, (.10, .075, .052))
    moss = _attr(nt, 'moss')
    mn = _noise(nt, tc, 7, 5)
    mw = _math(nt, 'SUBTRACT', _math(nt, 'MULTIPLY', moss, 1.6, False), _math(nt, 'MULTIPLY', mn.outputs['Fac'], .7), True)
    mcol = _ramp(nt, _noise(nt, tc, 11, 4).outputs['Fac'], [(.35, MOSS1), (.7, MOSS2)])
    nt.links.new(_mix(nt, mw, base, mcol), bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = .93
    h = _math(nt, 'ADD', _noise(nt, tc, 16, 8).outputs['Fac'], _math(nt, 'MULTIPLY', grit, .25), False)
    _bump(nt, bs, h, .55)


def mat_bark(nt, bs):
    """根與樹幹的樹皮：灰褐、沿 grain v 方向的長條紋和裂溝；moss 屬性長苔。"""
    uv = _n(nt, 'ShaderNodeUVMap', uv_map='grain').outputs[0]
    mp = _n(nt, 'ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (9, 1.4, 1)
    nt.links.new(uv, mp.inputs['Vector'])
    n1 = _noise(nt, mp.outputs[0], 3.5, 8, .6)
    base = _ramp(nt, n1.outputs['Fac'], [(.3, (.10, .088, .075)), (.72, (.24, .215, .185))])
    wv = _n(nt, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='X')
    wv.inputs['Scale'].default_value = 2.2
    wv.inputs['Distortion'].default_value = 6
    wv.inputs['Detail'].default_value = 3
    nt.links.new(mp.outputs[0], wv.inputs['Vector'])
    crack = _math(nt, 'GREATER_THAN', wv.outputs['Fac'], .82)
    base = _mix(nt, _math(nt, 'MULTIPLY', crack, .8), base, (.035, .028, .022))
    tc = _n(nt, 'ShaderNodeTexCoord').outputs['Object']
    soil = _noise(nt, tc, 5, 4)                       # 根上沾泥
    sw = _math(nt, 'GREATER_THAN', soil.outputs['Fac'], .6)
    base = _mix(nt, _math(nt, 'MULTIPLY', sw, .5), base, (.05, .034, .022))
    moss = _attr(nt, 'moss')
    mw = _math(nt, 'SUBTRACT', _math(nt, 'MULTIPLY', moss, 1.5, False), _math(nt, 'MULTIPLY', _noise(nt, tc, 8, 4).outputs['Fac'], .7), True)
    mcol = _ramp(nt, _noise(nt, tc, 12, 4).outputs['Fac'], [(.35, MOSS1), (.7, MOSS2)])
    nt.links.new(_mix(nt, mw, base, mcol), bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = .86
    h = _math(nt, 'SUBTRACT', n1.outputs['Fac'], _math(nt, 'MULTIPLY', crack, .5), False)
    _bump(nt, bs, h, .8)


def mat_wood(nt, bs):
    """斷口淺色木頭：淺黃褐，細纖維條紋。"""
    uv = _n(nt, 'ShaderNodeUVMap', uv_map='grain').outputs[0]
    mp = _n(nt, 'ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (30, 2, 1)
    nt.links.new(uv, mp.inputs['Vector'])
    n1 = _noise(nt, mp.outputs[0], 4, 6)
    base = _ramp(nt, n1.outputs['Fac'], [(.3, (.40, .31, .19)), (.7, (.62, .51, .35))])
    nt.links.new(base, bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = .8
    _bump(nt, bs, n1.outputs['Fac'], .5, .01)


def mat_stone(nt, bs):
    """石頭：灰，淡灰綠地衣斑；moss 屬性（朝上那面）長苔。"""
    tc = _n(nt, 'ShaderNodeTexCoord').outputs['Object']
    n1 = _noise(nt, tc, 4, 7)
    base = _ramp(nt, n1.outputs['Fac'], [(.25, (.06, .058, .052)), (.75, (.16, .155, .14))])
    vor = _n(nt, 'ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 9
    nt.links.new(tc, vor.inputs['Vector'])
    lich = _math(nt, 'LESS_THAN', vor.outputs['Distance'], .22)
    base = _mix(nt, _math(nt, 'MULTIPLY', lich, .4), base, (.15, .16, .11))
    moss = _attr(nt, 'moss')
    mw = _math(nt, 'SUBTRACT', _math(nt, 'MULTIPLY', moss, 1.4, False), _math(nt, 'MULTIPLY', _noise(nt, tc, 9, 4).outputs['Fac'], .8), True)
    nt.links.new(_mix(nt, mw, base, (.09, .10, .03)), bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = .82
    _bump(nt, bs, _noise(nt, tc, 14, 8).outputs['Fac'], .45)


def mat_ground(nt, bs):
    """凹坑與地塊：坑底濕暗土（wet）、坑唇翻起的乾土、外圈林地（floor：橄欖褐、落葉斑）。"""
    tc = _n(nt, 'ShaderNodeTexCoord').outputs['Object']
    n1 = _noise(nt, tc, 3, 6)
    dry = _ramp(nt, n1.outputs['Fac'], [(.35, (.055, .04, .027)), (.7, (.11, .08, .052))])
    wet = _ramp(nt, n1.outputs['Fac'], [(.35, (.022, .016, .012)), (.7, (.045, .032, .023))])
    floor = _ramp(nt, _noise(nt, tc, 5, 5).outputs['Fac'], [(.35, (.05, .052, .025)), (.7, (.10, .095, .045))])
    vor = _n(nt, 'ShaderNodeTexVoronoi')
    vor.inputs['Scale'].default_value = 16
    nt.links.new(tc, vor.inputs['Vector'])
    leaf = _math(nt, 'LESS_THAN', vor.outputs['Distance'], .18)
    floor = _mix(nt, _math(nt, 'MULTIPLY', leaf, .55), floor, (.22, .12, .045))
    c = _mix(nt, _attr(nt, 'wet'), dry, wet)
    ff = _math(nt, 'SUBTRACT', _math(nt, 'MULTIPLY', _attr(nt, 'floor'), 1.5, False), _math(nt, 'MULTIPLY', _noise(nt, tc, 6, 4).outputs['Fac'], .6), True)
    c = _mix(nt, ff, c, floor)
    nt.links.new(c, bs.inputs['Base Color'])
    rg = _mix(nt, _attr(nt, 'wet'), (.92, .92, .92), (.62, .62, .62))
    nt.links.new(rg, bs.inputs['Roughness'])
    _bump(nt, bs, _noise(nt, tc, 14, 8).outputs['Fac'], .5)


def mat_grass(nt, bs):
    uv = _n(nt, 'ShaderNodeUVMap', uv_map='grain').outputs[0]
    sep = _n(nt, 'ShaderNodeSeparateXYZ')
    nt.links.new(uv, sep.inputs[0])
    c = _ramp(nt, sep.outputs[1], [(0, (.10, .12, .04)), (1, (.40, .40, .16))])
    nt.links.new(c, bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = .8


def mat_grey(nt, bs):
    bs.inputs['Base Color'].default_value = (.5, .5, .5, 1)
    bs.inputs['Roughness'].default_value = .85


SOIL, BARK, WOOD, STONE, GROUND = range(5)


def body_mats():
    return [_mat('DR11v3_Soil', mat_soil), _mat('DR11v3_Bark', mat_bark), _mat('DR11v3_Wood', mat_wood),
            _mat('DR11v3_Stone', mat_stone), _mat('DR11v3_Ground', mat_ground)]


# ---------------------------------------------------------------- 根盤
NR, NA, NRB = 26, 112, 12


def plate(mb):
    """扁圓盤：正面 NR 圈、背面 NRB 圈，共用盤緣那一圈。moss：背面全苔，盤緣從背面翻過來一道（只在上半）。"""
    def moss_at(r, th, side):
        top = sm((math.sin(th) + .15) / .5)                  # 上半邊才有草皮
        if side > 0:
            return .55 + .45 * top
        return top * sm((r - .9) / .08)                       # 正面只有最外 8% 一圈

    rim = []
    for j in range(NA):
        th = 2 * math.pi * j / NA
        p = plate_pt(1.0, th, -1)
        rim.append(mb.add_v(world(p), moss=moss_at(1.0, th, 1) * .9))
    for side, nr in ((-1, NR), (1, NRB)):
        rings = []
        for i in range(1, nr):
            r = 1 - i / nr
            r = 1 - (1 - r) ** 1.0
            ring = []
            for j in range(NA):
                th = 2 * math.pi * j / NA
                ring.append(mb.add_v(world(plate_pt(r, th, side)), moss=moss_at(r, th, side)))
            rings.append(ring)
        c = mb.add_v(world(plate_pt(0.0, 0.0, side)), moss=moss_at(0, 0, side))
        prev = rim
        for ring in rings:
            for j in range(NA):
                j1 = (j + 1) % NA
                q = (prev[j], prev[j1], ring[j1], ring[j]) if side > 0 else (prev[j], ring[j], ring[j1], prev[j1])
                mb.add_f(q, SOIL)
            prev = ring
        for j in range(NA):
            j1 = (j + 1) % NA
            mb.add_f((prev[j], prev[j1], c) if side > 0 else (prev[j], c, prev[j1]), SOIL)


def front_bvh():
    """只有正面（量根貼著的泥面）。"""
    vs, fs = [], []
    n_r, n_a = 40, 160
    for i in range(n_r + 1):
        r = i / n_r
        for j in range(n_a):
            vs.append(world(plate_pt(r, 2 * math.pi * j / n_a, -1)))
    for i in range(n_r):
        for j in range(n_a):
            j1 = (j + 1) % n_a
            fs.append((i * n_a + j, i * n_a + j1, (i + 1) * n_a + j1, (i + 1) * n_a + j))
    return BVHTree.FromPolygons(vs, fs)


def on_face(S, r, th, lift):
    """盤面 (r, th) 上、離泥面 lift 的點，以及往外的法線。"""
    p = world(plate_pt(r, th, -1))
    loc, nrm, _, _ = S.find_nearest(p)
    out = ROT.to_3x3() @ Vector((-1, 0, 0))
    if nrm.dot(out) < 0:
        nrm = -nrm
    return loc + nrm * lift, nrm


def plate_dir(th):
    """盤面內的徑向（世界座標）。"""
    return ROT.to_3x3() @ Vector((0, math.cos(th), math.sin(th)))


# ---------------------------------------------------------------- 正面的根
def hub_point():
    r = math.hypot(HUB[0] / W2, HUB[1] / H2)
    th = math.atan2(HUB[1] / H2, HUB[0] / W2)
    return r, th


def roots(mb, S, R):
    """根頸、斷主根、十一根粗根（放射到盤緣、外伸斷口）；粗根之間卡石頭；副根、細根、中等粗根避開石頭；盤緣一圈短斷根。"""
    paths = []
    hr, hth = hub_point()
    hub, hn = on_face(S, hr, hth, .05)
    # 根頸：扁的一團，一半埋在泥裡
    rot = Matrix((hn, hn.orthogonal().normalized(), hn.cross(hn.orthogonal()).normalized())).transposed()
    lump(mb, hub - hn * .10, .24, .48, .44, BARK, 11, sub=3, rot=rot, rough=.28, uvp=True)
    # 斷主根：從根頸往前下方戳出約 0.4 m，越往外越細，斷頭淺色
    tip_dir = (hn + Vector((0, 0, -.55))).normalized()
    pts = [hub + hn * .04 + tip_dir * (.42 * t / 9) + Vector((0, .04 * math.sin(t * .7), 0)) for t in range(10)]
    tube(mb, pts, [.15 * (1 - .62 * (t / 9) ** 1.2) for t in range(10)], 12, BARK, 5, cap1=BARK, lobes=5, amp=.12)
    paths.append((pts, .19))
    for k, (dy, dz) in enumerate(((-.9, -.5), (.8, -.7), (-.2, -1.0))):   # 沉根：原本往下扎，扯斷後短短一截
        d = (hn * 1.1 + Vector((0, dy, dz)) * .6).normalized()
        b0 = hub + Vector((0, dy, dz)).normalized() * .22
        sp = [b0 + d * (.26 * t / 5) for t in range(6)]
        tube(mb, sp, [.07 * (1 - .5 * t / 5) for t in range(6)], 8, BARK, 60 + k, cap1=BARK, lobes=2, amp=.12)
        paths.append((sp, .08))
    # 粗根：角度大致平均、S 形擺、往外越細
    n = 11
    th0s = [2 * math.pi * (k + .5 + R.uniform(-.22, .22)) / n + .35 for k in range(n)]
    mains = []
    for k, th0 in enumerate(th0s):
        rad0 = R.uniform(.11, .175) if k % 3 else R.uniform(.075, .1)
        wig, ph, drift = R.uniform(.14, .26), R.uniform(0, 6.3), R.uniform(-.3, .3)
        m = 26
        rr = [hr * (1 - t) + .965 * t for t in (i / (m - 1) for i in range(m))]
        ths = [th0 + drift * t + wig * math.sin(4.4 * t + ph) * t ** .7 for t in (i / (m - 1) for i in range(m))]
        rads = [rad0 * (1 - .55 * t ** .8) * (1 + .12 * math.sin(9 * t + k)) for t in (i / (m - 1) for i in range(m))]
        pts, ups = [], []
        for i in range(m):
            q, nn = on_face(S, rr[i], ths[i], rads[i] * .05)
            if i < 3:                                        # 頭一段從根頸裡面出來
                q = hub.lerp(q, .45 + .2 * i) + hn * .03 * (2 - i)
            pts.append(q); ups.append(nn)
        tube(mb, pts, rads, 10, BARK, 100 + k, lobes=3, amp=.13, flat=.55, up=ups)
        paths.append((pts, rad0))
        mains.append((k, m, rr, ths, rads, pts, ups))
    # 石頭：卡在粗根之間
    placed = stones(mb, S, R, list(paths))

    def cut(pp, uu, rd, keep=4):
        """碰到石頭就停（根長到石頭邊上為止）；太短就不要。"""
        for i, q in enumerate(pp):
            if any((q - c).length < rs * .9 + rd[i] for c, rs in placed):
                pp, uu, rd = list(pp[:i]), list(uu[:i]), list(rd[:i])
                if len(pp) >= keep:
                    for j, f in zip((-3, -2, -1), (.8, .6, .45)):
                        rd[j] *= f
                    pp[-1] = pp[-1] - uu[-1] * rd[-1] * 2.0
                break
        return (pp, uu, rd) if len(pp) >= keep else None

    for k, m, rr, ths, rads, pts, ups in mains:
        # 盤緣外伸的斷口：沿徑向往外、稍往前，0.15–0.4 m（頂上的短、往後倒），淺色斷頭
        if R.random() < .85:
            d = (plate_dir(ths[-1]) * 1.0 + ups[-1] * .35).normalized()
            Lx = R.uniform(.15, .4) * (1 - .6 * max(0.0, math.sin(ths[-1])) ** 2)
            if math.sin(ths[-1]) > .5:
                d = (plate_dir(ths[-1]) + ups[-1] * .15).normalized()
            ext = [pts[-1] + d * (Lx * t / 5) + Vector((0, 0, -.06)) * (t / 5) ** 2 for t in range(6)]
            tube(mb, ext, [rads[-1] * (1 - .25 * t / 5) for t in range(6)], 8, BARK, 300 + k, cap1=WOOD, lobes=2, amp=.12)
        # 副根：兩到三根，從粗根中段岔出、斜著往盤緣
        for b in range(R.choice((2, 2, 3))):
            s0 = R.uniform(.22, .7)
            i0 = int(s0 * (m - 1))
            sgn = R.choice((-1, 1))
            mb_ = 16
            r_end = R.uniform(.8, .96)
            rr2 = [rr[i0] + (r_end - rr[i0]) * t for t in (i / (mb_ - 1) for i in range(mb_))]
            spr = R.uniform(.25, .45); bw = R.uniform(.03, .08); bph = R.uniform(0, 6.3)
            ths2 = [ths[i0] + sgn * (.08 + spr * t) * (1.1 - rr[i0]) + bw * math.sin(5 * t + bph) * t for t in (i / (mb_ - 1) for i in range(mb_))]
            r2 = rads[i0] * R.uniform(.42, .62)
            rads2 = [r2 * (1 - .7 * t) for t in (i / (mb_ - 1) for i in range(mb_))]
            pts2, ups2 = [], []
            for i in range(mb_):
                q, nn = on_face(S, rr2[i], ths2[i], rads2[i] * .08)
                pts2.append(q); ups2.append(nn)
            pts2[0] = pts[i0].lerp(pts2[1], .3)
            c_ = cut(pts2, ups2, rads2)
            if c_ is None:
                continue
            whole = len(c_[0]) == mb_
            pts2, ups2, rads2 = c_
            tube(mb, pts2, rads2, 7, BARK, 500 + 10 * k + b, lobes=2, amp=.12, flat=.7, up=ups2)
            paths.append((pts2, r2))
            for c3 in range(R.choice((1, 2))):                # 細根：從副根再岔出去
                if len(pts2) < 8:
                    break
                i3 = R.randint(3, len(pts2) - 5)
                sg3 = R.choice((-1, 1))
                L3 = R.uniform(.12, .3)
                r3 = rads2[i3] * .5
                p3, u3, rd3 = [], [], []
                for i in range(6):
                    t = i / 5
                    q, nn = on_face(S, min(.97, rr2[i3] + L3 * t * .6), ths2[i3] + sg3 * L3 * t / max(rr2[i3], .3) * .9, r3 * .15)
                    p3.append(q); u3.append(nn); rd3.append(r3 * (1 - .75 * t))
                p3[0] = pts2[i3]
                c_ = cut(p3, u3, rd3, 3)
                if c_:
                    tube(mb, c_[0], c_[2], 5, BARK, 800 + 10 * k + 3 * b + c3, flat=.75, up=c_[1])
            if whole and r_end > .93 and R.random() < .6:
                d = (plate_dir(ths2[-1]) + ups2[-1] * .3).normalized()
                ext = [pts2[-1] + d * (.18 * t / 4) for t in range(5)]
                tube(mb, ext, [rads2[-1]] * 5, 6, BARK, 700 + k, cap1=WOOD)
    # 中等粗的根：從盤面中段長出、往外，讓根網密一點
    for k in range(9):
        th0 = R.uniform(0, 2 * math.pi)
        r0 = R.uniform(.22, .5)
        rad = R.uniform(.045, .075)
        dr = R.uniform(.35, .6)
        tw, tph = R.uniform(.1, .3), R.uniform(0, 6.3)
        m = 14
        pp, uu, rd = [], [], []
        for i in range(m):
            t = i / (m - 1)
            q, nn = on_face(S, min(.965, r0 + dr * t), th0 + tw * math.sin(3 * t + tph), rad * .1)
            pp.append(q); uu.append(nn); rd.append(rad * (1 - .6 * t))
        pp[0] = pp[0] - uu[0] * rad * 1.6
        rd[0] *= .7
        c_ = cut(pp, uu, rd)
        if c_:
            tube(mb, c_[0], c_[2], 7, BARK, 1800 + k, lobes=2, amp=.12, flat=.6, up=c_[1])
            paths.append((c_[0], rad))
    # 根之間的小土塊：泥面不要太乾淨
    for k in range(12):
        for _ in range(30):
            r0, th = R.uniform(.25, .9), R.uniform(0, 2 * math.pi)
            rc = R.uniform(.05, .11)
            q, nn = on_face(S, r0, th, -rc * .12)
            if (q - hub).length > .6 and all((q - c).length > rs + rc for c, rs in placed) and all((q - p).length > rad + rc * .8 for pp_, rad in paths[:12] for p in pp_):
                rot = Matrix((nn, nn.orthogonal().normalized(), nn.cross(nn.orthogonal()).normalized())).transposed()
                lump(mb, q, rc * .32, rc, rc * R.uniform(.55, .9), SOIL, 2400 + k, sub=2, rot=rot, rough=.4, facet=.2, attr=dict(moss=0.0))
                break
    # 盤緣一圈短斷根（淺色斷口）
    for k in range(11):
        th = 2 * math.pi * (k + R.uniform(.1, .9)) / 11
        q, nn = on_face(S, .975, th, .0)
        d = (plate_dir(th) + nn * R.uniform(.1, .5) + Vector((0, 0, -.2))).normalized()
        Lx = R.uniform(.08, .22) * (1 - .5 * max(0.0, math.sin(th)))
        rd = R.uniform(.025, .055)
        ext = [q - d * .05 + d * (Lx * t / 4) for t in range(5)]
        tube(mb, ext, [rd * (1 - .45 * t / 4) for t in range(5)], 6, BARK, 1700 + k, cap1=WOOD, lobes=2, amp=.15)
    return paths, hub, hn


def rim_fringe(mb, R, n=150):
    """盤緣一圈扯斷的根：樹根有細枝一路伸進土裡，整片掀起時土從根上崩掉，盤的外輪廓是一圈粗細不一、
    往外戳出來的斷根（粗的斷口淺色、細的垂下來彎彎的），不是一道光滑的土邊。"""
    xa = ROT.to_3x3() @ Vector((1, 0, 0))                # 盤面法線（正面朝 -X）
    k = 0
    for i in range(n):
        th = 2 * math.pi * (i + R.uniform(0, 1)) / n
        thick = R.random() < .28
        side = R.uniform(-.7, .7)
        a0 = world(plate_pt(.86, th, -1)); b0 = world(plate_pt(.86, th, 1))
        q = a0.lerp(b0, .5 + .45 * side)
        if world(plate_pt(1.0, th, -1)).z < .18:         # 貼地那段不長（會插進地面）
            continue
        d = (plate_dir(th) + xa * R.uniform(-.35, .35)).normalized()
        if thick:
            L, rad, m, sides = R.uniform(.28, .6), R.uniform(.026, .05), 8, 6
            sag = L * R.uniform(.15, .45)
        else:
            L, rad, m, sides = R.uniform(.3, .85), R.uniform(.008, .018), 8, 4
            sag = L * R.uniform(.45, 1.1)
        w1, w2 = R.uniform(-.25, .25), R.uniform(0, 6.3)
        w3, w4 = R.uniform(-.15, .15), R.uniform(0, 6.3)
        fq = R.uniform(4, 8)
        side_v = d.cross(xa).normalized()
        pts = []
        for j in range(m):
            t = j / (m - 1)
            pp = (q + d * (L * t) + side_v * (w1 * L * math.sin(fq * t + w2) * t) + xa * (w3 * L * math.sin(fq * .7 * t + w4) * t)
                  + Vector((0, 0, -sag * t * t)))
            pp.z = max(pp.z, .03)
            pts.append(pp)
        rads = [rad * (1 - (.4 if thick else .8) * (j / (m - 1)) ** 1.2) for j in range(m)]
        k += 1
        tube(mb, pts, rads, sides, BARK, 3000 + k, cap1=(WOOD if thick else None), lobes=2 if thick else 0, amp=.12 if thick else 0)
        if thick and R.random() < .7:                     # 粗根上再岔出一兩根細的
            for b in range(R.randint(1, 2)):
                t0 = R.uniform(.35, .75)
                j0 = int(t0 * (m - 1))
                db = (d + side_v * R.choice((-1, 1)) * R.uniform(.5, 1)).normalized()
                Lb = R.uniform(.18, .4)
                bp = [pts[j0] + db * (Lb * t) + Vector((0, 0, -Lb * .5 * t * t)) for t in (x / 5 for x in range(6))]
                for bb in bp:
                    bb.z = max(bb.z, .03)
                tube(mb, bp, [rads[j0] * .45 * (1 - .75 * x / 5) for x in range(6)], 4, BARK, 3500 + k * 3 + b)


def fine_roots(mb, S, R, n=46):
    """貼著泥面的細根：短、彎，粗細 0.8–1.6 cm。"""
    for k in range(n):
        r0, th = R.uniform(.25, .9), R.uniform(0, 2 * math.pi)
        L = R.uniform(.12, .3)
        dth, dr = R.uniform(-.5, .5), R.choice((-1, 1)) * R.uniform(.3, 1)
        m = 7
        rad = R.uniform(.008, .016)
        pts, ups, rads = [], [], []
        for i in range(m):
            t = i / (m - 1)
            q, nn = on_face(S, min(.97, max(.12, r0 + dr * L * t)), th + dth * L * t / max(r0, .3), rad * .6)
            pts.append(q); ups.append(nn); rads.append(rad * (1 - .6 * t))
        tube(mb, pts, rads, 4, BARK, 900 + k, up=ups)


def hanging_roots(mb, S, R, n=20):
    """垂根：從正面下半、兩側盤緣垂下，0.25–0.75 m。"""
    for k in range(n):
        th = R.uniform(math.radians(195), math.radians(345)) if k < n * .7 else R.choice((R.uniform(-.5, .3), R.uniform(2.8, 3.6)))
        r0 = R.uniform(.62, .96)
        q, nn = on_face(S, r0, th, .01)
        L = R.uniform(.25, .75)
        rad = R.uniform(.010, .022)
        sway = Vector((R.uniform(-.1, .1), R.uniform(-.1, .1), 0))
        pts = []
        for i in range(9):
            t = i / 8
            p = q + nn * (.06 * math.sin(t * math.pi * .8)) + Vector((0, 0, -L * t)) + sway * t * t
            p.z = max(p.z, .03)
            pts.append(p)
        tube(mb, pts, [rad * (1 - .75 * i / 8) for i in range(9)], 4, BARK, 1100 + k)


def stones(mb, S, R, paths, n=5):  # noqa
    """卡在泥裡的灰石頭：放在粗根之間（離根中心線夠遠），一半埋進泥面。"""
    placed, tries = [], 0
    while len(placed) < n and tries < 2000:
        tries += 1
        r0, th = R.uniform(.35, .82), R.uniform(0, 2 * math.pi)
        rs = R.uniform(.16, .26)
        q, nn = on_face(S, r0, th, -rs * .36)
        clear = all((q - p).length > rad * .9 + rs * .8 for pts, rad in paths for p in pts)
        clear = clear and all((q - c).length > rs + r2 + .1 for c, r2 in placed)
        if not clear:
            continue
        rot = Matrix((nn, nn.orthogonal().normalized(), nn.cross(nn.orthogonal()).normalized())).transposed()
        lump(mb, q, rs * .78, rs, rs * R.uniform(.7, .95), STONE, 1300 + len(placed), sub=2, rot=rot, rough=.3, facet=.35,
             attr=dict(moss=0.0))
        placed.append((q, rs))
    return placed


# ---------------------------------------------------------------- 背面樹幹
def trunk_path(m):
    """樹幹中心線與半徑。根盤就是這棵樹的底部：樹幹從根頸（正面放射根的中心）正後方、
    沿盤面法線伸出（盤往後仰 14°，樹幹就往下 14°），一路往下直到躺在地上，再沿地面往前。
    根頸處張開到約兩倍半徑，接進盤裡。"""
    hy, hz = HUB
    rest = TR_R * .9                                     # 躺在地上時中心高（壓進土一點）
    k = .18
    pts, rads = [], []
    for i in range(m):
        t = i / (m - 1)
        sl = TR_L * t                                   # 從盤心中面量起
        q = world(Vector((sl, hy, ZC + hz)))
        z = rest + k * math.log1p(math.exp((q.z - rest) / k))      # 平順地落到地上
        pts.append(Vector((q.x, q.y - .18 * sm((t - .35) / .65), z)))
        flare = 1 + 1.05 * math.exp(-max(0.0, sl - .05) / .42)
        rads.append(TR_R * flare * (1 - .06 * sm(t)))
    return pts, rads


def trunk(mb, R):
    """樹幹（樹的下半截）：從根盤背面中心伸出，根頸張開成板根接進盤背，斷頭劈裂。"""
    pts, rads = trunk_path(30)
    # 根頸：6 道板根稜，在盤背最明顯、往樹幹上方 1.2 m 內漸平（樹倒前是地面上張開的樹基）
    L = [0.0]
    for i in range(1, len(pts)):
        L.append(L[-1] + (pts[i] - pts[i - 1]).length)
    amps = [.07 + .26 * math.exp(-max(0.0, l - .25) / .45) for l in L]
    rings = tube(mb, pts, rads, 18, BARK, 2001, lobes=6, amp=amps)
    # 斷頭：最後一圈前後錯開（斷得參差），再插一圈木刺
    tip, T = pts[-1], (pts[-1] - pts[-2]).normalized()
    last_ring = rings[-1][0]
    for j, vi in enumerate(last_ring):
        a = 2 * math.pi * j / len(last_ring)
        off = .10 * math.sin(3 * a + .6) + .06 * math.sin(7 * a + 2.0) + R.uniform(-.03, .03)
        mb.v[vi] = tuple(Vector(mb.v[vi]) + T * off)
    # 劈裂木片：大片、扁、淺色，上側多（倒下時上面被扯裂），往外張開、尖端參差
    side = Vector((0, 0, 1)).cross(T).normalized()
    upv = T.cross(side).normalized()
    if upv.z < 0:
        upv = -upv
    sc = rads[-1] / .38                                 # 木片跟著樹幹粗細放大
    for k in range(18):
        a = 2 * math.pi * k / 18 + R.uniform(-.12, .12)
        rad = rads[-1] * R.uniform(.55, .95)
        dirr = side * math.cos(a) + upv * math.sin(a)
        topw = .5 + .5 * math.sin(a)                       # 上側 1、下側 0
        base = tip + dirr * rad - T * .10
        L = R.uniform(.25, .45) + .55 * topw * R.uniform(.3, 1.0)
        spread = R.uniform(.03, .12)
        sp = [base + T * (L * i / 5) + dirr * (spread * L * (i / 5) ** 1.5) for i in range(6)]
        w = R.uniform(.09, .13) * sc
        tube(mb, sp, [w * (1 - .86 * (i / 5) ** 1.8) for i in range(6)], 6, WOOD, 2100 + k, flat=.2,
             up=[dirr] * 6, cap1=WOOD)
    c = mb.add_v(tip - T * .06)
    last = rings[-1][0]
    for j in range(len(last)):
        mb.add_f((last[j], last[(j + 1) % len(last)], c), WOOD)
    return pts, rads


# ---------------------------------------------------------------- 凹坑與地塊
def pit_h(x, y):
    """地塊高度。平地上也要看得出坑（場景地形不必挖洞）：坑緣翻起一圈約 0.26 m 的土唇（掀起時翻出來的土），
    坑底和外緣都在地面上 8 mm（不和地形重疊閃爍、坑底的濕土色露得出來）。回傳 (z, wet, floor)。"""
    dx, dy = (x - PIT_C) / PIT_A, y / PIT_B
    d = math.hypot(dx, dy) * (1 + .06 * fbm((x * .8, y * .8, 1.3), 3))
    bowl = -PIT_D * (1 - sm((d - .2) / .6))
    lw = .085 if d < 1.0 else .24                     # 內壁陡（挖開的坑）、外側緩（翻出來的土往外攤）
    lip = .28 * math.exp(-((d - 1.0) / lw) ** 2) * (1 + .4 * fbm((x * 2, y * 2, 4.4), 3))
    fade = 1 - sm((d - 1.2) / (PIT_OUT - 1.2))
    z = (bowl + lip + .015 * fbm((x * 3, y * 3, 9.1), 4)) * fade + .008 * (1 - fade)
    z = max(z, .008)
    if d >= PIT_OUT - .02:
        z = .008
    wet = 1 - sm((d - .4) / .4)
    floor = sm((d - 1.18) / .25)
    return z, wet, floor


def ground(mb, R):
    na, nr = 72, 36
    rings = []
    for i in range(nr + 1):
        s = (i / nr) ** 1.1 * PIT_OUT
        ring = []
        for j in range(na):
            a = 2 * math.pi * j / na
            x, y = PIT_C + s * PIT_A * math.cos(a), s * PIT_B * math.sin(a)
            z, wet, fl = pit_h(x, y)
            ring.append(mb.add_v((x, y, z), wet=wet, floor=fl))
        rings.append(ring)
    c = rings[0]
    for i in range(nr):
        for j in range(na):
            j1 = (j + 1) % na
            mb.add_f((rings[i][j], rings[i + 1][j], rings[i + 1][j1], rings[i][j1]), GROUND)   # 面朝上（Unity 單面）
    # 土塊、坑裡的石頭
    for k in range(18):
        a = R.uniform(0, 2 * math.pi)
        s = R.uniform(.88, 1.12)
        x, y = PIT_C + s * PIT_A * math.cos(a), s * PIT_B * math.sin(a)
        if x > -.35:                                          # 根盤正下方不放
            continue
        z = pit_h(x, y)[0]
        rc = R.uniform(.07, .17)
        lump(mb, Vector((x, y, z + rc * .2)), rc * 1.2, rc, rc * .7, SOIL, 1500 + k, sub=1, rough=.3, attr=dict(moss=0.0))
    for k in range(4):
        a, s = R.uniform(0, 2 * math.pi), R.uniform(.25, .75)
        x, y = PIT_C + s * PIT_A * math.cos(a), s * PIT_B * math.sin(a)
        z = pit_h(x, y)[0]
        rc = R.uniform(.08, .14)
        lump(mb, Vector((x, y, z + rc * .3)), rc * 1.1, rc, rc * .75, STONE, 1600 + k, sub=2, rough=.22, facet=.3, attr=dict(moss=0.0))


# ---------------------------------------------------------------- 植物：盤緣一圈草、坑外幾叢草
def grass(R, n_rim=210, n_floor=40):
    mb = MB()
    blades = []

    def blade(p, up, h, w, lean):
        side = up.orthogonal().normalized()
        side = (Matrix.Rotation(R.uniform(0, 6.3), 3, up) @ side).normalized()
        bend = (lean + Vector((R.uniform(-.3, .3), R.uniform(-.3, .3), 0))).normalized()
        ids = []
        for i in range(4):
            t = i / 3
            c = p + up * (h * t) + bend * (h * .35 * t * t)
            ww = w * (1 - .85 * t)
            ids.append((mb.add_v(c - side * ww), mb.add_v(c + side * ww), t))
        k = len(blades)
        for i in range(3):
            (a0, b0, t0), (a1, b1, t1) = ids[i], ids[i + 1]
            mb.add_f((a0, b0, b1, a1), 0, [(0, t0), (1, t0), (1, t1), (0, t1)])
        blades.append(k)

    # 盤緣（上半）：草從盤緣往上、往後長，一點往前垂
    for k in range(n_rim):
        th = R.uniform(math.radians(22), math.radians(158))
        r = R.uniform(.93, 1.0)
        side = 1 if R.random() < .75 else -1
        p = world(plate_pt(r, th, side))
        up = (plate_dir(th) * .7 + Vector((0, 0, .5)) + (ROT.to_3x3() @ Vector((.45, 0, 0)))).normalized()
        lean = (ROT.to_3x3() @ Vector((-.5, 0, 0)) + Vector((0, 0, -.2))) if R.random() < .3 else (up + ROT.to_3x3() @ Vector((.9, 0, 0))).normalized()
        for g in range(R.randint(2, 4)):
            q = p + Vector((R.uniform(-.04, .04), R.uniform(-.04, .04), R.uniform(-.01, .02)))
            blade(q - up * .02, up, R.uniform(.06, .15), R.uniform(.006, .011), lean)
    # 坑外林地上的草叢
    for k in range(n_floor):
        a = R.uniform(0, 2 * math.pi)
        s = R.uniform(1.25, 1.5)
        x, y = PIT_C + s * PIT_A * math.cos(a), s * PIT_B * math.sin(a)
        if x > .2:
            continue
        z = pit_h(x, y)[0]
        for g in range(R.randint(3, 5)):
            q = Vector((x + R.uniform(-.05, .05), y + R.uniform(-.05, .05), z - .01))
            blade(q, Vector((R.uniform(-.2, .2), R.uniform(-.2, .2), 1)).normalized(), R.uniform(.08, .2), R.uniform(.005, .009), Vector((0, 0, 1)))
    o = mb.build(DET + '_LOD0', [_mat('DR11v3_Grass', mat_grass)])
    return o


# ---------------------------------------------------------------- 組裝
def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def build():
    clear()
    R = rng(1103)
    mb = MB()
    plate(mb)
    S = front_bvh()
    paths, hub, hn = roots(mb, S, R)
    hanging_roots(mb, S, R)
    rim_fringe(mb, rng(311))
    trunk(mb, R)
    ground(mb, R)
    body = mb.build(ID + '_LOD0', body_mats())
    # 石頭、樹幹朝上那面長苔：頂點法線朝上的加 moss
    me = body.data
    mi = np.zeros(len(me.polygons), np.int32)
    me.polygons.foreach_get('material_index', mi)
    moss = np.zeros(len(me.vertices), np.float32)
    me.attributes['moss'].data.foreach_get('value', moss)
    vstone = np.zeros(len(me.vertices), bool)
    vbark_trunk = np.zeros(len(me.vertices), bool)
    co = np.zeros(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    for p in me.polygons:
        if p.material_index == STONE:
            vstone[list(p.vertices)] = True
        if p.material_index == BARK:
            vbark_trunk[list(p.vertices)] = True
    vbark_trunk &= co[:, 0] > .25
    nrm = np.zeros(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('normal', nrm)
    nrm = nrm.reshape(-1, 3)
    up = np.clip((nrm[:, 2] - .35) / .5, 0, 1)
    moss = np.where(vstone, np.maximum(moss, up * .55), moss)
    moss = np.where(vbark_trunk, np.maximum(moss, up * .85), moss)
    me.attributes['moss'].data.foreach_set('value', moss)
    for p in me.polygons:
        p.use_smooth = True
    gz = [p.normal.z for p in me.polygons if p.material_index == GROUND]
    print('ground faces up', sum(z > 0 for z in gz), '/', len(gz))
    assert sum(z > 0 for z in gz) > .97 * len(gz)
    det = grass(rng(77))
    for p in det.data.polygons:
        p.use_smooth = True
    return body, det


# ---------------------------------------------------------------- 審圖（灰模／材質）
def setup_render(eng='CYCLES', samples=48):
    sc = bpy.context.scene
    sc.render.engine = eng
    if eng == 'CYCLES':
        sc.cycles.samples = samples
        sc.cycles.use_denoising = True
        try:
            prefs = bpy.context.preferences.addons['cycles'].preferences
            prefs.compute_device_type = 'OPTIX'
            prefs.get_devices()
            for d in prefs.devices:
                d.use = True
            sc.cycles.device = 'GPU'
        except Exception as e:
            print('gpu', e)
    sc.render.resolution_x, sc.render.resolution_y = 1536, 1024
    sc.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in bpy.types.ColorManagedViewSettings.bl_rna.properties['view_transform'].enum_items] else 'Standard'
    w = bpy.data.worlds.get('DR11v3World') or bpy.data.worlds.new('DR11v3World')
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs['Color'].default_value = (.78, .76, .73, 1)
    bg.inputs['Strength'].default_value = .9
    sc.world = w
    sun = bpy.data.objects.get('DR11v3Sun')
    if sun is None:
        ld = bpy.data.lights.new('DR11v3Sun', 'SUN')
        ld.energy = 2.2
        ld.angle = math.radians(25)
        sun = bpy.data.objects.new('DR11v3Sun', ld)
        sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(50), 0, math.radians(-60))


def floor_and_ruler(grey):
    if 'DR11v3Floor' not in bpy.data.objects:
        me = bpy.data.meshes.new('DR11v3Floor')
        s = 40
        # 地面挖掉凹坑那一塊（地塊自己就是地）
        na = 72
        vs, fs = [], []
        for i, k in enumerate((PIT_OUT - .01, 3, 8, 20, s)):
            for j in range(na):
                a = 2 * math.pi * j / na
                vs.append((PIT_C + k * PIT_A * math.cos(a), k * PIT_B * math.sin(a), -.002))
        for i in range(4):
            for j in range(na):
                j1 = (j + 1) % na
                fs.append((i * na + j, i * na + j1, (i + 1) * na + j1, (i + 1) * na + j))
        me.from_pydata(vs, [], fs)
        f = bpy.data.objects.new('DR11v3Floor', me)
        bpy.context.scene.collection.objects.link(f)
        m = bpy.data.materials.new('DR11v3FloorM')
        m.use_nodes = True
        bs = m.node_tree.nodes['Principled BSDF']
        bs.inputs['Base Color'].default_value = (.42, .40, .37, 1)
        bs.inputs['Roughness'].default_value = .95
        me.materials.append(m)
        # 1.75 m 尺（灰色人形高度的圓柱）
        bpy.ops.mesh.primitive_cylinder_add(radius=.18, depth=1.75, location=(-1.2, 2.6, .875))
        rl = bpy.context.object
        rl.name = 'DR11v3Ruler'
        rm = bpy.data.materials.new('DR11v3RulerM')
        rm.use_nodes = True
        rm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.32, .33, .36, 1)
        rl.data.materials.append(rm)


VIEWS = {
    # 參考三視圖 B 正面：正對根面、眼高
    'front': dict(loc=(-11.5, 0, 1.45), at=(0, 0, 1.15), lens=50),
    # 參考情境圖右邊那一件：從左前方、眼高 1.7 m、約 10 m
    'tq': dict(loc=(-8.2, 5.6, 2.1), at=(.2, -.2, .95), lens=42),
    'side': dict(loc=(1.0, 14.0, 1.4), at=(1.0, 0, 1.0), lens=42),
    'back': dict(loc=(11.5, -6.5, 3.0), at=(1.1, 0, .9), lens=42),
    'top': dict(loc=(.6, 0, 17), at=(.6, 0, 0), lens=40),
    'close': dict(loc=(-4.6, 1.4, 1.5), at=(-.2, 0, 1.25), lens=40),
}


def shot(path, view, res=(1536, 1024)):
    v = VIEWS[view]
    cam = bpy.data.objects.get('DR11v3Cam')
    if cam is None:
        cam = bpy.data.objects.new('DR11v3Cam', bpy.data.cameras.new('DR11v3Cam'))
        bpy.context.scene.collection.objects.link(cam)
    cam.location = v['loc']
    d = Vector(v['at']) - Vector(v['loc'])
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = v['lens']
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def grey_review(body, det, out, views=('front', 'tq', 'side', 'back', 'top', 'close')):
    setup_render(samples=32)
    floor_and_ruler(True)
    g = _mat('DR11v3_Grey', mat_grey)
    saved = [list(o.data.materials) for o in (body, det)]
    mi = [np.zeros(len(o.data.polygons), np.int32) for o in (body, det)]
    for o, m in zip((body, det), mi):                       # 先記下每面的材質編號（清材質會把編號歸零）
        o.data.polygons.foreach_get('material_index', m)
    for o in (body, det):
        o.data.materials.clear()
        o.data.materials.append(g)
        o.data.polygons.foreach_set('material_index', np.zeros(len(o.data.polygons), np.int32))
    os.makedirs(out, exist_ok=True)
    for v in views:
        shot(f'{out}/{ID}_{VER}_grey_{v}.png', v)
    for o, mats, m in zip((body, det), saved, mi):
        o.data.materials.clear()
        for x in mats:
            o.data.materials.append(x)
        o.data.polygons.foreach_set('material_index', m)
        chk = np.zeros(len(o.data.polygons), np.int32)
        o.data.polygons.foreach_get('material_index', chk)
        assert (chk == m).all()
    print('material faces', np.bincount(mi[0]))


# ---------------------------------------------------------------- UV、烘焙
UVW = {SOIL: 1.0, BARK: 1.15, WOOD: 1.0, STONE: .9, GROUND: .42}
STRIP = .022                 # 圖集最下面一條給草


def atlas_uv(body):
    """依材質分組各自 smart project，照 3D 面積和權重縮放後一起排進 0..1（最下面留草那一條）。"""
    me = body.data
    uv = me.uv_layers.new(name='UVMap')
    me.uv_layers.active = uv
    uv.active_render = True
    bpy.context.view_layer.objects.active = body
    body.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bm = bmesh.from_edit_mesh(me)
    for mi, w in UVW.items():
        for f in bm.faces:
            f.select = f.material_index == mi
        bmesh.update_edit_mesh(me)
        bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=.003, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
        bm = bmesh.from_edit_mesh(me)
        ul = bm.loops.layers.uv['UVMap']
        a3 = sum(f.calc_area() for f in bm.faces if f.select)
        a2 = 0.0
        for f in bm.faces:
            if f.select:
                uvs = [l[ul].uv for l in f.loops]
                for i in range(1, len(uvs) - 1):
                    a2 += abs((uvs[i] - uvs[0]).cross(uvs[i + 1] - uvs[0])) / 2
        k = math.sqrt(a3 / max(a2, 1e-9)) * w
        for f in bm.faces:
            if f.select:
                for l in f.loops:
                    l[ul].uv *= k
        bmesh.update_edit_mesh(me)
    for f in bm.faces:
        f.select = True
    bmesh.update_edit_mesh(me)
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=.0025, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')
    uv = me.uv_layers['UVMap']
    d = np.zeros(len(me.loops) * 2, np.float32)
    uv.data.foreach_get('uv', d)
    d = d.reshape(-1, 2)
    d[:, 1] = STRIP + d[:, 1] * (1 - STRIP)
    uv.data.foreach_set('uv', d.ravel())
    assert d[:, 1].min() >= STRIP - 1e-4


def grass_uv(det):
    me = det.data
    g = me.uv_layers['grain']
    d = np.zeros(len(me.loops) * 2, np.float32)
    g.data.foreach_get('uv', d)
    d = d.reshape(-1, 2)
    uv = me.uv_layers.new(name='UVMap')
    out = np.zeros_like(d)
    out[:, 0] = .02 + d[:, 1] * .2           # 沿草長
    out[:, 1] = .004 + d[:, 0] * (STRIP - .008)
    uv.data.foreach_set('uv', out.ravel())
    me.uv_layers.active = uv
    uv.active_render = True


def bake(body, samples=64):
    sc = bpy.context.scene
    setup_render('CYCLES', samples)
    sc.render.bake.margin = 6
    sc.render.bake.margin_type = 'EXTEND'
    imgs = {}
    for kind, btype, color, kw, smp in (('BaseColor', 'DIFFUSE', True, dict(pass_filter={'COLOR'}), 4),
                                        ('Roughness', 'ROUGHNESS', False, {}, 1),
                                        ('Normal', 'NORMAL', False, dict(normal_space='TANGENT'), 4),
                                        ('AO', 'AO', False, {}, 96)):
        im = bpy.data.images.new(f'{ID}_{kind}', SIZE, SIZE, alpha=False, float_buffer=False, is_data=not color)
        im.colorspace_settings.name = 'sRGB' if color else 'Non-Color'
        for m in body.data.materials:
            nt = m.node_tree
            tn = next((n for n in nt.nodes if n.name == 'BAKE'), None) or _n(nt, 'ShaderNodeTexImage', name='BAKE')
            tn.image = im
            nt.nodes.active = tn
        sc.cycles.samples = smp
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        body.select_set(True)
        bpy.context.view_layer.objects.active = body
        t0 = time.time()
        bpy.ops.object.bake(type=btype, margin=6, use_clear=True, **kw)
        print('baked', kind, round(time.time() - t0), 's')
        imgs[kind] = im
    return imgs


def px(im):
    a = np.array(im.pixels[:], np.float32).reshape(SIZE, SIZE, 4)
    return a


def save_png(arr, path, color):
    im = bpy.data.images.new(os.path.basename(path), SIZE, SIZE, alpha=True, float_buffer=False, is_data=not color)
    im.colorspace_settings.name = 'sRGB' if color else 'Non-Color'
    im.pixels.foreach_set(np.clip(arr, 0, 1).astype(np.float32).ravel())
    im.filepath_raw = path
    im.file_format = 'PNG'
    im.save()
    bpy.data.images.remove(im)


def finish_textures(imgs):
    os.makedirs(TEX, exist_ok=True)
    h0 = int(STRIP * SIZE)
    base = px(imgs['BaseColor'])
    ao_ = np.maximum(px(imgs['AO'])[..., :1], .3)
    base[..., :3] *= .55 + .45 * ao_
    base[..., 3] = 1
    # 草那一條：沿 u（草長）由根部深橄欖綠到尖端淡黃綠，橫向中脈稍亮
    u = np.linspace(0, 1, SIZE)[None, :]
    t = np.clip((u - .02) / .2, 0, 1)
    c0, c1 = np.array([.10, .14, .04]), np.array([.36, .37, .14])
    g = c0[None, None, :] * (1 - t[..., None]) + c1[None, None, :] * t[..., None]
    v = np.linspace(0, 1, h0)[:, None]
    mid = 1 + .25 * np.exp(-((v - .5) / .2) ** 2)
    base[:h0, :, :3] = g * mid[..., None]
    save_png(base, f'{TEX}/{ID}_A_Albedo.png', True)
    nrm = px(imgs['Normal'])
    nrm[:h0, :, :3] = (.5, .5, 1.0)
    nrm[..., 3] = 1
    save_png(nrm, f'{TEX}/{ID}_A_Normal.png', False)
    rgh = px(imgs['Roughness'])[..., 0]
    rgh[:h0] = .82
    ao = np.maximum(px(imgs['AO'])[..., 0], .3)
    ao[:h0] = 1
    orm = np.ones((SIZE, SIZE, 4), np.float32)
    orm[..., 0], orm[..., 1], orm[..., 2] = ao, rgh, 0
    save_png(orm, f'{TEX}/{ID}_A_ORM.png', False)
    msk = np.zeros((SIZE, SIZE, 4), np.float32)
    msk[..., 1] = ao
    msk[..., 3] = 1 - rgh
    save_png(msk, f'{TEX}/{ID}_A_MaskURP.png', False)


def game_material(name, two_sided=False):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = _n(nt, 'ShaderNodeOutputMaterial')
    bs = _n(nt, 'ShaderNodeBsdfPrincipled')
    nt.links.new(bs.outputs[0], out.inputs[0])

    def tex(kind, color):
        t = _n(nt, 'ShaderNodeTexImage')
        p = f'{TEX}/{ID}_A_{kind}.png'
        t.image = bpy.data.images.load(p, check_existing=True)
        t.image.colorspace_settings.name = 'sRGB' if color else 'Non-Color'
        return t
    a = tex('Albedo', True)
    nt.links.new(a.outputs['Color'], bs.inputs['Base Color'])
    o = tex('ORM', False)
    sp = _n(nt, 'ShaderNodeSeparateColor')
    nt.links.new(o.outputs['Color'], sp.inputs[0])
    nt.links.new(sp.outputs[1], bs.inputs['Roughness'])
    nm = _n(nt, 'ShaderNodeNormalMap')
    nt.links.new(tex('Normal', False).outputs['Color'], nm.inputs['Color'])
    nt.links.new(nm.outputs[0], bs.inputs['Normal'])
    m.use_backface_culling = not two_sided
    return m


# ---------------------------------------------------------------- LOD、碰撞、匯出
def ntri(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def decimated(src, ratio, name):
    o = src.copy()
    o.data = src.data.copy()
    bpy.context.scene.collection.objects.link(o)
    o.name = o.data.name = name
    m = o.modifiers.new('dec', 'DECIMATE')
    m.ratio = ratio
    m.use_collapse_triangulate = True
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o], selected_editable_objects=[o]):
        bpy.ops.object.modifier_apply(modifier=m.name)
    return o


def thin_grass(det, keep, name, seed):
    """草的 LOD：整根挑掉（減面會把草葉縮成碎片）。每根 6 個三角形、8 個頂點連續排。"""
    o = det.copy()
    o.data = det.data.copy()
    bpy.context.scene.collection.objects.link(o)
    o.name = o.data.name = name
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    R = rng(seed)
    nb = len(bm.faces) // 3
    drop = set(i for i in range(nb) if R.random() > keep)
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in range(len(bm.faces)) if i // 3 in drop], context='FACES')
    bm.to_mesh(o.data)
    bm.free()
    return o


def collision():
    """碰撞殼：根盤（正背兩面 4 圈 × 20 角，邊緣封起）、根頸到斷主根一段、樹幹 8 邊。凹坑不擋（可以走進去）。"""
    mb = MB()
    na = 20
    rim = [mb.add_v(world(plate_pt(1.0, 2 * math.pi * j / na, -1))) for j in range(na)]
    for side in (-1, 1):
        prev = rim
        for r in (.7, .35):
            ring = [mb.add_v(world(plate_pt(r, 2 * math.pi * j / na, side)) + (ROT.to_3x3() @ Vector((side * .0, 0, 0)))) for j in range(na)]
            for j in range(na):
                j1 = (j + 1) % na
                mb.add_f((prev[j], prev[j1], ring[j1], ring[j]) if side > 0 else (prev[j], ring[j], ring[j1], prev[j1]), 0)
            prev = ring
        c = mb.add_v(world(plate_pt(0, 0, side)) + (ROT.to_3x3() @ Vector((side * .05, 0, 0))))
        for j in range(na):
            j1 = (j + 1) % na
            mb.add_f((prev[j], prev[j1], c) if side > 0 else (prev[j], c, prev[j1]), 0)
    pts, rads = trunk_path(30)
    keep = [0, 3, 6, 10, 15, 20, 25, 29]
    tube(mb, [pts[i] for i in keep], [rads[i] * .95 for i in keep], 8, 0, 1, cap0=True, cap1=0)
    o = mb.build(ID + '_Collision', [])
    while o.data.uv_layers:
        o.data.uv_layers.remove(o.data.uv_layers[0])
    return o


def finish(body, det):
    mat = game_material(f'M_{ID}_A')
    leaf = game_material(f'M_{ID}_Leaf', True)
    for o, m in ((body, mat), (det, leaf)):
        o.data.materials.clear()
        o.data.materials.append(m)
        o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons))
        if 'grain' in o.data.uv_layers:
            o.data.uv_layers.remove(o.data.uv_layers['grain'])
        for an in [a.name for a in o.data.attributes if a.name in ('moss', 'wet', 'floor')]:
            o.data.attributes.remove(o.data.attributes[an])
    lods = {0: [body, det]}
    t_b, t_d = ntri(body), ntri(det)
    for lv, tgt in ((1, .5), (2, .15)):
        r = tgt
        for it in range(4):
            b = decimated(body, r, f'{ID}_LOD{lv}')
            got = ntri(b) / t_b
            if abs(got - tgt) < .006 or it == 3:
                break
            bpy.data.objects.remove(b, do_unlink=True)
            r *= tgt / got
        d = thin_grass(det, tgt, f'{DET}_LOD{lv}', 50 + lv)
        lods[lv] = [b, d]
    for lst in lods.values():
        for o in lst:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
            dead = [f for f in bm.faces if f.calc_area() < 1e-9]
            if dead:
                bmesh.ops.delete(bm, geom=dead, context='FACES')
            bm.to_mesh(o.data)
            bm.free()
    col = collision()
    root = bpy.data.objects.new(ID, None)
    bpy.context.scene.collection.objects.link(root)
    allm = [o for lst in lods.values() for o in lst] + [col]
    for o in allm:
        o.parent = root
    # 原點：LOD0 本體外框 XY 中心
    co = np.zeros(len(body.data.vertices) * 3, np.float32)
    body.data.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    c = Vector((round(float(co[:, 0].min() + co[:, 0].max()) / 2, 4), round(float(co[:, 1].min() + co[:, 1].max()) / 2, 4), 0))
    for o in allm:
        o.data.transform(Matrix.Translation(-c))
        o.data.update()
    bpy.context.scene['dr_pivot'] = list(c)
    col.hide_render = True
    col.display_type = 'WIRE'
    os.makedirs(EXP, exist_ok=True)
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in allm + [root]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.fbx(filepath=f'{EXP}/{ID}_{VER}.fbx', use_selection=True, object_types={'MESH', 'EMPTY'},
                             apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True,
                             axis_forward='-Z', axis_up='Y', mesh_smooth_type='FACE', use_mesh_modifiers=True,
                             add_leaf_bones=False, bake_anim=False, path_mode='STRIP', embed_textures=False)
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in lods[0] + [root]:
        o.select_set(True)
    try:
        bpy.ops.export_scene.gltf(filepath=f'{EXP}/{ID}_{VER}.glb', use_selection=True, export_format='GLB', export_yup=True)
    except Exception as e:
        print('glb', e)
    info = {lv: {o.name: ntri(o) for o in lst} for lv, lst in lods.items()}
    info['collision'] = ntri(col)
    co = co - np.array(c)
    info['dims'] = [round(float(co[:, i].max() - co[:, i].min()), 4) for i in range(3)]
    info['min'] = [round(float(co[:, i].min()), 4) for i in range(3)]
    return lods, col, info


def tex_review(lods, out):
    """材質審圖：LOD0 用遊戲材質（烘好的貼圖），和灰模同鏡位。"""
    setup_render(samples=64)
    floor_and_ruler(False)
    c = Vector(bpy.context.scene.get('dr_pivot', (0, 0, 0)))
    bpy.data.objects[ID].location = c                         # 搬回建模座標，鏡位不用改
    for lv, lst in lods.items():
        for o in lst:
            o.hide_render = lv != 0
    for v in ('front', 'tq', 'side', 'back', 'close'):
        shot(f'{out}/{ID}_{VER}_tex_{v}.png', v)
    bpy.data.objects[ID].location = (0, 0, 0)


def main(args):
    t0 = time.time()
    mode = args[0] if args else 'all'
    body, det = build()
    print('built', ntri(body), ntri(det), round(time.time() - t0), 's')
    if mode == 'grey':
        out = args[1] if len(args) > 1 else PREV
        grey_review(body, det, out, tuple(args[2].split(',')) if len(args) > 2 else ('front', 'tq', 'side', 'back', 'top', 'close'))
        return
    os.makedirs(PREV, exist_ok=True)
    grey_review(body, det, PREV)
    bpy.ops.wm.save_as_mainfile(filepath=f'{HERE}/blend/{ID}_high_{VER}.blend', copy=True)
    atlas_uv(body)
    grass_uv(det)
    imgs = bake(body)
    finish_textures(imgs)
    print('textures', round(time.time() - t0), 's')
    lods, col, info = finish(body, det)
    for o in ('DR11v3Floor', 'DR11v3Ruler'):
        if o in bpy.data.objects:
            bpy.data.objects[o].hide_render = False
    tex_review(lods, PREV)
    for o in ('DR11v3Floor', 'DR11v3Ruler', 'DR11v3Cam', 'DR11v3Sun'):
        if o in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[o], do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=f'{HERE}/blend/{ID}_{VER}.blend', copy=True)
    info['seconds'] = round(time.time() - t0)
    json.dump(info, open(f'{PREV}/{ID}_{VER}_info.json', 'w'), indent=1)
    print('INFO', json.dumps(info))


if __name__ == '__main__' and '--' in sys.argv:
    main(sys.argv[sys.argv.index('--') + 1:])
