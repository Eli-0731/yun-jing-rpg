# 承天材質工具 v1（2026-12-04，核心組）——我們做青溪村、古樹林用的做法，整理成可以直接拿去用的函式
#   用法（在你的建模腳本開頭）：
#     import sys; sys.path.insert(0, '<repo>/docs/standards/material-kit'); from ct_mats import *
#   貼圖在同資料夾 textures/（Poly Haven，CC0）。每種材質長什麼樣：看 images/，或自己跑 swatches.py
#   單位公尺、Z 朝上。每個函式的說明寫了「調它會怎樣」。
import bpy, bmesh, math, random, os
import numpy as np
from mathutils import Vector, Matrix, Euler, noise

TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'textures')


# ============ 0. 節點小工具 ============
def nodes(m):
    m.use_nodes = True
    return m.node_tree.nodes, m.node_tree.links, next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


def ramp(N, L, src, cols):
    """cols = [(位置, (r,g,b)), ...]；回傳顏色輸出"""
    r = N.new('ShaderNodeValToRGB')
    e = r.color_ramp.elements
    e[0].position, e[0].color = cols[0][0], (*cols[0][1], 1)
    e[1].position, e[1].color = cols[-1][0], (*cols[-1][1], 1)
    for p, c in cols[1:-1]:
        x = e.new(p)
        x.color = (*c, 1)
    L.new(src, r.inputs[0])
    return r.outputs['Color']


def mask(N, L, src, lo, hi):
    """把雜訊切成遮罩：低於 lo＝0、高於 hi＝1。lo、hi 越近，邊界越銳利"""
    n = N.new('ShaderNodeMapRange')
    n.interpolation_type = 'SMOOTHSTEP'
    n.inputs['From Min'].default_value, n.inputs['From Max'].default_value = lo, hi
    L.new(src, n.inputs['Value'])
    return n.outputs[0]


def nz(N, L, scale, detail=6, rough=.6, stretch=None, vec=None):
    """雜訊；stretch=(x,y,z) 把它拉長（木紋、雨痕、樹皮溝都是靠這個）"""
    if vec is None:
        vec = N.new('ShaderNodeTexCoord').outputs['Object']
    if stretch:
        mp = N.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = stretch
        L.new(vec, mp.inputs['Vector'])
        vec = mp.outputs[0]
    t = N.new('ShaderNodeTexNoise')
    t.inputs['Scale'].default_value = scale
    t.inputs['Detail'].default_value = detail
    t.inputs['Roughness'].default_value = rough
    L.new(vec, t.inputs['Vector'])
    return t.outputs['Fac']


def mth(N, L, op, a, b=None, clamp=False):
    n = N.new('ShaderNodeMath')
    n.operation = op
    n.use_clamp = clamp
    for i, q in enumerate((a, b)):
        if q is None:
            continue
        if isinstance(q, (int, float)):
            n.inputs[i].default_value = q
        else:
            L.new(q, n.inputs[i])
    return n.outputs[0]


def mix(N, L, fac, a, b, mode='MIX'):
    n = N.new('ShaderNodeMixRGB')
    n.blend_type = mode
    for i, q in enumerate((fac, a, b)):
        if isinstance(q, (int, float)):
            n.inputs[i].default_value = q
        elif isinstance(q, tuple):
            n.inputs[i].default_value = (*q, 1)
        else:
            L.new(q, n.inputs[i])
    return n.outputs[0]


def bump(N, L, h, strength=.5, dist=.01, normal=None):
    b = N.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = strength
    b.inputs['Distance'].default_value = dist
    L.new(h, b.inputs['Height'])
    if normal is not None:
        L.new(normal, b.inputs['Normal'])
    return b.outputs['Normal']


def tex_img(N, file, cs):
    t = N.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(os.path.join(TEX, file), check_existing=True)
    t.image.colorspace_settings.name = cs
    return t


def scan(N, L, name, size, strength=1.0):
    """掃描貼圖（盒狀投影，不用展 UV）；size＝一張貼圖蓋幾公尺。回傳 (顏色, 粗糙度, 法線)"""
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / size,) * 3
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    out = []
    for suf, cs in (('diff', 'sRGB'), ('rough', 'Non-Color'), ('nor_gl', 'Non-Color')):
        t = tex_img(N, f'{name}_{suf}_1k.jpg', cs)
        t.projection = 'BOX'
        t.projection_blend = .25
        L.new(mp.outputs[0], t.inputs['Vector'])
        out.append(t.outputs['Color'])
    nm = N.new('ShaderNodeNormalMap')
    nm.inputs['Strength'].default_value = strength
    L.new(out[2], nm.inputs['Color'])
    return out[0], out[1], nm.outputs['Normal']


def _sep_z(N, L, src):
    s = N.new('ShaderNodeSeparateXYZ')
    L.new(src, s.inputs[0])
    return s.outputs['Z']


def normal_z(N, L):
    return _sep_z(N, L, N.new('ShaderNodeNewGeometry').outputs['Normal'])


def obj_z(N, L):
    return _sep_z(N, L, N.new('ShaderNodeTexCoord').outputs['Object'])


def mesh_obj(bm, name, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat)
    return o


def fb(p, s, o=4):
    return noise.fractal(Vector(p) * s, 1.0, 2.0, o, noise_basis='PERLIN_ORIGINAL')


def set_tv(o, vals):
    """每塊石頭、每片瓦一個 0–1 的值，材質用它調深淺"""
    a = o.data.attributes.new('tv', 'FLOAT', 'POINT')
    a.data.foreach_set('value', np.array(vals, np.float32))


# ============ 1. 舊木：木紋一定順著木料的長邊 ============
WOOD_DARK = ((.034, .017, .008), (.125, .064, .029), (.23, .13, .064))     # 門窗、樑柱（深褐）
WOOD_GREY = ((.07, .055, .042), (.20, .165, .13), (.36, .31, .25))         # 曬了很多年的棚架、圍籬（灰褐）
BAMBOO_OLD = ((.16, .12, .05), (.36, .28, .13), (.52, .43, .24))           # 舊竹（枯黃）


def old_wood(name, axis='Z', cols=WOOD_DARK, crack=1.0):
    """axis＝這根木料的長邊方向（'X'/'Y'/'Z'，物件自己的座標）。直料和橫料要用兩個材質，不能共用。
    三層紋路：細木紋（38 倍拉長）＋粗木紋＋整塊深淺；再加裂縫、稜角磨白。"""
    m = bpy.data.materials.new(name)
    N, L, B = nodes(m)
    i = 'XYZ'.index(axis)

    def st(along, across):
        v = [across] * 3
        v[i] = along
        return tuple(v)
    g1 = nz(N, L, 1, 8, .65, st(1.6, 38))      # 細木紋
    g2 = nz(N, L, 1, 4, .5, st(.9, 11))        # 粗木紋
    g3 = nz(N, L, 2.3, 4, .6)                  # 整塊深淺
    s = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', g1, .45), mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', g2, .3), mth(N, L, 'MULTIPLY', g3, .25)))
    c = ramp(N, L, s, [(.36, cols[0]), (.5, cols[1]), (.66, cols[2])])
    c = mix(N, L, crack, c, ramp(N, L, g1, [(.36, (.25, .22, .20)), (.42, (1, 1, 1))]), 'MULTIPLY')       # 深色裂縫
    pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']
    c = mix(N, L, 1, c, ramp(N, L, pt, [(.46, (.6, .6, .6)), (.5, (1, 1, 1)), (.56, (1.45, 1.4, 1.3))]), 'MULTIPLY')   # 凹處髒、稜角磨淺
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .85
    L.new(bump(N, L, g1, .7, .006), B.inputs['Normal'])
    return m


def hewn_box(name, c, s, mat, rot=(0, 0, 0), wob=1.0):
    """手削木料：八角斷面、粗細沿長度變、微彎、表面有刀痕。c 中心、s 尺寸（最長那邊就是木料方向）"""
    s = list(s)
    k = s.index(max(s))
    i, j = [a for a in range(3) if a != k]
    Ln, si, sj = s[k], s[i], s[j]
    sd = Vector((c[0] * 3.1 + Ln, c[1] * 2.3, c[2] * 1.7))
    ch = min(si, sj) * .16
    sec = [(-si / 2 + ch, -sj / 2), (si / 2 - ch, -sj / 2), (si / 2, -sj / 2 + ch), (si / 2, sj / 2 - ch),
           (si / 2 - ch, sj / 2), (-si / 2 + ch, sj / 2), (-si / 2, sj / 2 - ch), (-si / 2, -sj / 2 + ch)]
    n = max(4, int(Ln / .07))
    bm = bmesh.new()
    rings = []
    for q in range(n + 1):
        t = q / n
        sw = 1 + wob * (.07 * noise.noise(sd + Vector((t * 3, 0, 0))) + .035 * noise.noise(sd + Vector((t * 11, 5, 0))))
        bi = wob * .012 * Ln * math.sin(math.pi * t) * noise.noise(sd + Vector((0, 9, 0)))
        ring = []
        for a, b in sec:
            p = [0, 0, 0]
            p[k] = -Ln / 2 + Ln * t
            p[i] = a * sw + bi + wob * .004 * noise.noise(sd + Vector((t * 20, a * 30, b * 30)))
            p[j] = b * sw + wob * .004 * noise.noise(sd + Vector((t * 20, b * 30, a * 30 + 3)))
            ring.append(bm.verts.new(p))
        rings.append(ring)
    for q in range(n):
        for e in range(8):
            bm.faces.new((rings[q][e], rings[q][(e + 1) % 8], rings[q + 1][(e + 1) % 8], rings[q + 1][e]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    o = mesh_obj(bm, name, mat, False)
    o.location = c
    o.rotation_euler = rot       # 幾何留在物件自己的座標，木紋才會跟著木料一起轉
    return o


# ============ 2. 石頭：形狀先對（大面、崩角），再上看得見的顆粒 ============
GRANITE = ((.085, .075, .06), (.25, .225, .18))
LIMESTONE = ((.13, .12, .10), (.34, .31, .26))
SLATE = ((.045, .05, .052), (.17, .18, .18))


def _grains(N, L, vec, scale, lo, hi):
    """一格一格的礦物顆粒，每格一個隨機值"""
    vo = N.new('ShaderNodeTexVoronoi')
    vo.inputs['Scale'].default_value = scale
    L.new(vec, vo.inputs['Vector'])
    wn = N.new('ShaderNodeTexWhiteNoise')
    wn.noise_dimensions = '3D'
    L.new(vo.outputs['Position'], wn.inputs['Vector'])
    mr = N.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = lo, hi
    L.new(wn.outputs['Value'], mr.inputs['Value'])
    return mr.outputs[0]


def stone(name, cols=GRANITE, speck=.10, moss=.5, streak=.55, grain=110):
    """speck＝礦物顆粒強度（要看得見，不要低於 .08）；grain＝顆粒密度（110 約 0.8 公分一顆）；moss 0–1；streak＝雨痕。
    顆粒疊三種大小、邊界扭過，再加坑洞和中尺度斑塊——只用一種大小會像水磨石地磚。"""
    m = bpy.data.materials.new(name)
    N, L, B = nodes(m)
    ob = N.new('ShaderNodeTexCoord').outputs['Object']
    wp = N.new('ShaderNodeTexNoise')                                    # 把座標扭一下，顆粒邊界才不會是直線多邊形
    wp.inputs['Scale'].default_value = 60
    wp.inputs['Detail'].default_value = 5
    L.new(ob, wp.inputs['Vector'])
    vm = N.new('ShaderNodeVectorMath')
    vm.operation = 'MULTIPLY_ADD'
    L.new(wp.outputs['Color'], vm.inputs[0])
    vm.inputs[1].default_value = (.016, .016, .016)
    L.new(ob, vm.inputs[2])
    v = vm.outputs[0]
    c = ramp(N, L, nz(N, L, 4, 10, .7), [(.32, cols[0]), (.68, cols[1])])                                             # 大斑駁
    c = mix(N, L, 1, c, ramp(N, L, nz(N, L, 17, 10, .75), [(.34, (.42, .40, .37)), (.5, (1, 1, 1)), (.68, (1.5, 1.46, 1.38))]), 'MULTIPLY')   # 中斑塊
    c = mix(N, L, mask(N, L, normal_z(N, L), .6, .95), c, (.06, .052, .04), 'SCREEN')                                 # 朝上的面曬白
    rain = mth(N, L, 'MULTIPLY', mask(N, L, nz(N, L, 1, 4, .6, (14, 14, 1.2)), .55, .75), streak)
    c = mix(N, L, rain, c, (.45, .42, .38), 'MULTIPLY')                                                               # 雨水直直沖出的深痕
    k = speck * 10
    g = mth(N, L, 'ADD', _grains(N, L, v, grain * .55, -.22 * k, .22 * k), mth(N, L, 'ADD', _grains(N, L, v, grain * 1.2, -.36 * k, .36 * k), _grains(N, L, v, grain * 3, -.28 * k, .28 * k)))
    g = mth(N, L, 'ADD', g, 1)
    cb = N.new('ShaderNodeCombineXYZ')
    for q in range(3):
        L.new(g, cb.inputs[q])
    c = mix(N, L, 1, c, cb.outputs[0], 'MULTIPLY')                                                                    # 礦物顆粒：大中小三層
    pit = mth(N, L, 'SUBTRACT', 1, mask(N, L, nz(N, L, 48, 6, .7), .34, .43))                                         # 小坑洞
    c = mix(N, L, mth(N, L, 'MULTIPLY', pit, .75), c, (.018, .016, .012))
    c = mix(N, L, mth(N, L, 'MULTIPLY', mask(N, L, nz(N, L, 9, 9, .7), .60, .66), .7), c, (.035, .035, .028))          # 深色地衣塊
    c = mix(N, L, mth(N, L, 'MULTIPLY', mask(N, L, nz(N, L, 13, 8, .7, None, v), .63, .68), .5), c, (.30, .30, .25))    # 灰白地衣塊
    pt = N.new('ShaderNodeNewGeometry').outputs['Pointiness']
    c = mix(N, L, 1, c, ramp(N, L, pt, [(.44, (.45, .42, .38)), (.5, (1, 1, 1)), (.58, (1.35, 1.3, 1.22))]), 'MULTIPLY')   # 縫裡髒、稜線淺
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .88
    h = mth(N, L, 'SUBTRACT', mth(N, L, 'ADD', nz(N, L, 17, 12, .75), mth(N, L, 'MULTIPLY', g, .12)), mth(N, L, 'MULTIPLY', pit, .35))
    L.new(bump(N, L, h, .9, .016), B.inputs['Normal'])                                                                # 凹凸用同一批雜訊，顏色和起伏才對得上
    if moss:
        mossify(m, moss, reach=.1)
    return m


def rock(name, size, mat, seed=1, round_=.5, cuts=9, crack=1.0, sub=6):
    """一顆石頭。round_ 0＝崩裂的山石（大平面、銳稜）、1＝溪裡滾圓的石頭；cuts＝幾個大平面；sub＝細分（6≈4 萬面）"""
    rr = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    sd = Vector((seed * 7.3, seed * 1.9, seed * 4.1))
    pl = [(Vector((rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, .8))).normalized(), rr.uniform(.62, .86) + .1 * round_) for _ in range(cuts)]
    hard = 1 - .65 * round_
    for v in bm.verts:
        p = v.co.copy()
        p *= 1 + .22 * fb(p + sd, .8, 2)
        for n, d in pl:                                   # 用大平面把球切出「面」——石頭看起來像石頭的關鍵
            k = p.dot(n) - d - .05 * fb(p + sd, 1.6, 2)
            if k > 0:
                p -= n * k * hard
        r = p.normalized()
        p += r * (.035 * fb(p + sd, 3, 4) * (1.2 - .6 * round_))
        p -= r * crack * .05 * max(0, 1 - abs(fb(p + sd * 2, 1.5, 3)) * 14) * (1 - round_ * .7)      # 裂縫＝雜訊等於 0 的那條線往內凹
        p += r * .008 * fb(p + sd, 14, 4)
        v.co = Vector((p.x * size[0] / 2, p.y * size[1] / 2, p.z * size[2] / 2))
    return mesh_obj(bm, name, mat)


def cut_stone(name, size, mat, seed=1, chip=1.0, res=.022):
    """打鑿過的方石（石階、石柱、石凳、臼）：面不平、邊有大小崩角，不是均勻倒角"""
    sd = Vector((seed * 5.1, seed * 2.7, seed))
    n = [max(2, int(size[k] / res)) for k in range(3)]
    h = Vector(size) / 2
    mn = min(size)
    bm = bmesh.new()
    vm = {}

    def V(i, j, k):
        if (i, j, k) not in vm:
            vm[(i, j, k)] = bm.verts.new((size[0] * (i / n[0] - .5), size[1] * (j / n[1] - .5), size[2] * (k / n[2] - .5)))
        return vm[(i, j, k)]
    for k in (0, n[2]):
        for i in range(n[0]):
            for j in range(n[1]):
                bm.faces.new((V(i, j, k), V(i + 1, j, k), V(i + 1, j + 1, k), V(i, j + 1, k)))
    for j in (0, n[1]):
        for i in range(n[0]):
            for k in range(n[2]):
                bm.faces.new((V(i, j, k), V(i + 1, j, k), V(i + 1, j, k + 1), V(i, j, k + 1)))
    for i in (0, n[0]):
        for j in range(n[1]):
            for k in range(n[2]):
                bm.faces.new((V(i, j, k), V(i, j + 1, k), V(i, j + 1, k + 1), V(i, j, k + 1)))
    for v in bm.verts:
        p0 = v.co.copy()
        p = p0.copy()
        d = sorted(h[q] - abs(p0[q]) for q in range(3))
        w = mn * (.05 + .30 * max(0, fb(p0 + sd, 3.2, 3) * chip + .05))                    # 沿著邊忽大忽小的崩角
        k = max(0, 1 - (d[0] + d[1]) / max(w, 1e-4))
        inward = Vector([-math.copysign(1, p0[q]) if h[q] - abs(p0[q]) < w else 0 for q in range(3)])
        if inward.length and k > 0:
            p += inward.normalized() * k * w * .6
        out = Vector([math.copysign(1, p0[q]) if h[q] - abs(p0[q]) < 1e-5 else 0 for q in range(3)])
        if out.length:
            out.normalize()
        chis = abs(fb(p0 + sd, 11, 2))                                                    # 一鑿一鑿的小面
        p += out * (.012 * fb(p0 + sd, 3.5, 3) - .010 * chis + .003 * fb(p0 + sd, 30, 3))
        v.co = p
    return mesh_obj(bm, name, mat)


# ============ 3. 白灰牆：灰泥是一層有厚度的殼，剝掉的地方真的露出石頭 ============
def plaster_mat(name='CT_Plaster', tint=(.80, .75, .65)):
    m = bpy.data.materials.new(name)
    N, L, B = nodes(m)
    pc, pr, pn = scan(N, L, 'rough_plaster_broken', 2.2)
    big = mask(N, L, nz(N, L, .35, 4, .5), .42, .6)                                                          # 大尺度換色，打散貼圖重複
    hs = N.new('ShaderNodeHueSaturation')
    hs.inputs['Saturation'].default_value = .42        # 掃描的灰泥偏橘，村子是米白牆 → 降飽和
    hs.inputs['Value'].default_value = 1.12
    L.new(pc, hs.inputs['Color'])
    c = mix(N, L, .5, mix(N, L, big, hs.outputs[0], tint), hs.outputs[0], 'OVERLAY')
    c = mix(N, L, 1, c, ramp(N, L, nz(N, L, 3, 4, .5, (7, 7, .22)), [(.58, (1, 1, 1)), (.8, (.72, .66, .56))]), 'MULTIPLY')    # 雨水痕：橫向密、直向拉長
    c = mix(N, L, 1, c, ramp(N, L, nz(N, L, 14, 6, .7), [(.58, (1, 1, 1)), (.68, (.58, .52, .44))]), 'MULTIPLY')                # 小崩點
    c = mix(N, L, 1, c, ramp(N, L, nz(N, L, 2.2, 8, .7), [(.45, (1, 1, 1)), (.75, (.74, .66, .54))]), 'MULTIPLY')                  # 黃褐水漬
    low = mth(N, L, 'MULTIPLY', mth(N, L, 'SUBTRACT', 1, mask(N, L, obj_z(N, L), .1, .9)), .55)
    c = mix(N, L, low, c, (.30, .25, .18))                                                                                      # 牆腳濺泥
    L.new(c, B.inputs['Base Color'])
    L.new(pr, B.inputs['Roughness'])
    L.new(pn, B.inputs['Normal'])
    return m


def wallstone_mat(name='CT_WallStone'):
    m = bpy.data.materials.new(name)
    N, L, B = nodes(m)
    c, r, n = scan(N, L, 'japanese_stone_wall', 1.6, 1.4)
    at = N.new('ShaderNodeAttribute')
    at.attribute_name = 'tv'
    c = mix(N, L, 1, c, ramp(N, L, at.outputs['Fac'], [(0, (.55, .50, .43)), (.5, (.82, .76, .66)), (1, (1.05, .98, .88))]), 'MULTIPLY')    # 每塊深淺不同
    L.new(c, B.inputs['Base Color'])
    L.new(r, B.inputs['Roughness'])
    L.new(n, B.inputs['Normal'])
    return m


def rubble_wall(name, w, h, mat, seed=1, t=.2, lo=.13, hi=.30):
    """石砌牆身（正面朝 −Y，左下角在原點）：一塊塊石頭，錯縫、大小不一、每塊都鼓一點"""
    rr = random.Random(seed)
    bm = bmesh.new()
    tv = []
    z = 0
    while z < h - .04:
        rh = min(rr.uniform(lo, hi * .8), h - z)
        x = -rr.uniform(0, .15)
        while x < w - .03:
            ln = rr.uniform(lo * 1.1, hi * 1.5)
            a, b = max(0, x), min(w, x + ln)
            x += ln
            if b - a < .06:
                continue
            r = bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
            sd = Vector((rr.uniform(0, 99), rr.uniform(0, 99), 0))
            dx, dz, jy, k = b - a - .010, rh - .010, rr.uniform(-.018, .012), rr.random()
            for v in r['verts']:
                p = v.co
                q = (abs(p.x) ** 6 + abs(p.y) ** 6 + abs(p.z) ** 6) ** (1 / 6)      # 超橢圓：圓角的方石
                p = p / q
                p = p * (1 + .07 * fb(p + sd, 1.1, 3))
                v.co = Vector(((a + b) / 2 + p.x * dx / 2, t / 2 + jy + p.y * t / 2, z + rh / 2 + p.z * dz / 2))
                tv.append(k)
        z += rh
    o = mesh_obj(bm, name, mat)
    set_tv(o, tv)
    return o


def plaster_shell(name, w, h, mat, seed=3, thick=.025, cell=.03, holes=(), peel=.0, y=-.004):
    """灰泥殼：格子面片，依雜訊挖掉剝落處，再加厚度。peel 大＝剝得多（-.1 很新、.1 很破）；holes=[(x0,x1,z0,z1)] 門窗洞"""
    sd = Vector((seed * 13.1, seed * 7.7, seed * 3.3))
    bm = bmesh.new()
    vm = {}

    def V(i, k):
        if (i, k) not in vm:
            vm[(i, k)] = bm.verts.new((i * cell, y, k * cell))
        return vm[(i, k)]
    for i in range(round(w / cell)):
        for k in range(round(h / cell)):
            u, z = (i + .5) * cell, (k + .5) * cell
            p = Vector((u, 0, z)) + sd
            if any(a < u < b and c < z < d for a, b, c, d in holes):
                continue
            # 下面剝得多、上面剝得少；三個尺度的雜訊：大片、缺角、碎邊
            nv = .5 + .5 * noise.noise(p * .8) + .22 * noise.noise(p * 4.5) + .10 * noise.noise(p * 11) + .05 * noise.noise(p * 23) + .14 - .30 * min(1, z / 1.5) + peel
            if nv < .62:
                bm.faces.new((V(i, k), V(i + 1, k), V(i + 1, k + 1), V(i, k + 1)))
    for _ in range(5):                                                                        # 缺口的鋸齒磨順
        new = {}
        for v in bm.verts:
            nb = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
            if len(nb) == 2 and 1e-4 < v.co.x < w - 1e-4 and 1e-4 < v.co.z < h - 1e-4:
                new[v] = (v.co * 2 + nb[0].co + nb[1].co) / 4
        for v, p in new.items():
            v.co = p
    for v in bm.verts:
        v.co.y -= .010 * fb(v.co + sd, 1.5, 3) + .003 * noise.noise(v.co * 18) + (.006 * max(0, noise.noise(v.co * 6)) if v.is_boundary else 0)
    o = mesh_obj(bm, name, mat)
    s = o.modifiers.new('thick', 'SOLIDIFY')
    s.thickness = thick
    s.offset = 0
    b = o.modifiers.new('edge', 'BEVEL')
    b.width = .004
    b.segments = 1
    b.limit_method = 'ANGLE'
    return o


# ============ 4. 屋瓦：一片一片疊，每片顏色、角度都差一點 ============
def tile_mat(name='CT_Tile', moss=.6):
    m = bpy.data.materials.new(name)
    N, L, B = nodes(m)
    at = N.new('ShaderNodeAttribute')
    at.attribute_name = 'tv'
    c = ramp(N, L, at.outputs['Fac'], [(0, (.020, .021, .024)), (.5, (.052, .053, .056)), (.85, (.095, .093, .09)), (1, (.15, .125, .10))])     # 每片一個深淺；偶爾一片偏褐
    c = mix(N, L, .75, c, ramp(N, L, nz(N, L, 11, 8, .7), [(.3, (.45, .45, .45)), (.7, (1.5, 1.48, 1.42))]), 'MULTIPLY')
    c = mix(N, L, mth(N, L, 'MULTIPLY', mask(N, L, nz(N, L, 34, 4, .5), .60, .66), .55), c, (.24, .24, .21))          # 灰白地衣點
    L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .78
    L.new(bump(N, L, nz(N, L, 45, 8), .5, .004), B.inputs['Normal'])
    if moss:
        mossify(m, moss, col=((.035, .045, .012), (.15, .155, .04)))
    return m


def tile_roof(name, w, slope, ang, mat, seed=1, pitch=.22, expo=.10, TL=.24):
    """一面屋頂（屋脊在 z=0、往 −Y 往下斜 ang 度）：板瓦凹、筒瓦鼓，上排壓下排，末端有瓦當和滴水"""
    rr = random.Random(seed)
    bm = bmesh.new()
    tv = []
    a = math.radians(ang)
    dn = Vector((0, -math.cos(a), -math.sin(a)))
    up = Vector((0, -math.sin(a), math.cos(a)))
    ax = Vector((1, 0, 0))
    rows = int((slope - TL) / expo) + 1
    cols = int(w / pitch)

    def sag(u, v):                  # 屋面微凹、中間微垂——老屋頂不是一塊平板
        return -.035 * math.sin(math.pi * max(0, min(1, u / w))) * v / slope - .05 * math.sin(math.pi * min(1, v / slope))

    def shell(uc, v0, W, rise, tub, k, lift, cap):
        yaw = rr.uniform(-.02, .02)
        layers = []
        for off in (0, -.015):      # 上下兩層＝瓦的厚度
            for j in range(4):
                t = j / 3
                ring = []
                for i in range(9):
                    th = math.pi * i / 8
                    x = -math.cos(th) * W / 2 * (1 + .1 * (t - .5))
                    z = math.sin(th) * rise * (1 if tub else -1)
                    ring.append(bm.verts.new(ax * (uc + x + yaw * t) + dn * (v0 + TL * t) + up * (z + off + lift + .028 * t + sag(uc, v0 + TL * t))))
                    tv.append(k)
                layers.append(ring)
        o_, i_ = layers[:4], layers[4:]
        for j in range(3):
            for i in range(8):
                bm.faces.new((o_[j][i], o_[j][i + 1], o_[j + 1][i + 1], o_[j + 1][i]))
                bm.faces.new((i_[j + 1][i], i_[j + 1][i + 1], i_[j][i + 1], i_[j][i]))
            for e in (0, 8):
                bm.faces.new((o_[j][e], o_[j + 1][e], i_[j + 1][e], i_[j][e]))
        for i in range(8):
            for j in (0, 3):
                bm.faces.new((o_[j][i], o_[j][i + 1], i_[j][i + 1], i_[j][i]))
        if cap:                     # 瓦當（筒瓦端的圓片）／滴水（板瓦端垂下的舌片）
            c0 = ax * uc + dn * (v0 + TL + .004) + up * (lift + .028 + sag(uc, v0 + TL))
            f, b = [], []
            for q in range(14):
                th = 2 * math.pi * q / 14
                if tub:
                    d = ax * math.cos(th) * W / 2 * 1.08 + up * math.sin(th) * W / 2 * 1.08
                else:
                    d = ax * math.cos(th) * W / 2 * .95 + up * (math.sin(th) * .05 - .045)
                f.append(bm.verts.new(c0 + d + dn * .012))
                b.append(bm.verts.new(c0 + d))
                tv.extend((k, k))
            bm.faces.new(f)
            bm.faces.new(b[::-1])
            for q in range(14):
                bm.faces.new((f[q], f[(q + 1) % 14], b[(q + 1) % 14], b[q]))
    # 注意頂點建立順序：tv 必須和頂點一一對應（上面瓦當是 f、b 交錯，值相同所以沒關係）
    for r in range(rows):
        e = r == rows - 1
        for c in range(cols + 1):
            if c < cols and rr.random() > .006:
                shell((c + .5) * pitch + rr.uniform(-.006, .006), r * expo + rr.uniform(-.008, .008), pitch * .86, .035, False, rr.random(), rr.uniform(-.003, .003) - r * .0015, e)
            if rr.random() > .004:
                shell(c * pitch + rr.uniform(-.006, .006), r * expo + rr.uniform(-.008, .008), pitch * .42, .045, True, rr.random(), .012 + rr.uniform(-.004, .004) - r * .0015, e)
    o = mesh_obj(bm, name, mat)
    set_tv(o, tv)
    return o


# ============ 5. 樹皮：掃描的高低真的推出幾何，凹處暗、凸處磨白、背面長苔 ============
_disp = {}


def _dsample(name, u, v):
    if name not in _disp:
        im = bpy.data.images.load(os.path.join(TEX, f'{name}_disp_1k.jpg'), check_existing=True)
        im.colorspace_settings.name = 'Non-Color'
        W, H = im.size
        a = np.array(im.pixels[:], np.float32).reshape(H, W, -1)[:, :, 0]
        lo, hi = np.percentile(a, (2, 98))
        _disp[name] = np.clip((a - lo) / (hi - lo), 0, 1)
    d = _disp[name]
    H, W = d.shape
    x, y = (u % 1) * W, (v % 1) * H
    x0, y0 = int(x) % W, int(y) % H
    fx, fy = x - int(x), y - int(y)
    x1, y1 = (x0 + 1) % W, (y0 + 1) % H
    return float((d[y0, x0] * (1 - fx) + d[y0, x1] * fx) * (1 - fy) + (d[y1, x0] * (1 - fx) + d[y1, x1] * fx) * fy)


def bark_mat(name='CT_Bark', tex='bark_brown_02', value=.75, warm=(1.0, .88, .76), moss=(.030, .042, .011), moss2=(.12, .14, .035)):
    """配 bark_tube 用：頂點色 Mask 的 R＝苔、G＝樹皮高低。value＝整體明暗"""
    m = bpy.data.materials.new(name)
    N, L, B = nodes(m)
    t = {s: tex_img(N, f'{tex}_{s}_1k.jpg', cs).outputs[0] for s, cs in (('diff', 'sRGB'), ('rough', 'Non-Color'), ('nor_gl', 'Non-Color'))}
    vc = N.new('ShaderNodeVertexColor')
    vc.layer_name = 'Mask'
    sp = N.new('ShaderNodeSeparateColor')
    L.new(vc.outputs[0], sp.inputs[0])
    hs = N.new('ShaderNodeHueSaturation')
    hs.inputs['Saturation'].default_value = .85
    hs.inputs['Value'].default_value = value
    L.new(t['diff'], hs.inputs['Color'])
    c = mix(N, L, 1, hs.outputs[0], warm, 'MULTIPLY')
    c = mix(N, L, 1, c, ramp(N, L, sp.outputs[1], [(.15, (.35, .33, .30)), (.5, (1, 1, 1)), (.85, (1.5, 1.46, 1.38))]), 'MULTIPLY')       # 溝底暗、稜上淺
    c = mix(N, L, mth(N, L, 'MULTIPLY', mask(N, L, nz(N, L, 24, 5), .60, .67), sp.outputs[1]), c, (.42, .45, .40))                         # 稜上灰白地衣
    mr = mask(N, L, sp.outputs[0], .45, .62)
    mn = nz(N, L, 90, 8)
    c = mix(N, L, mr, c, ramp(N, L, mn, [(.3, moss), (.75, moss2)]))
    L.new(c, B.inputs['Base Color'])
    nm = N.new('ShaderNodeNormalMap')
    nm.inputs['Strength'].default_value = 1.4
    L.new(t['nor_gl'], nm.inputs['Color'])
    L.new(bump(N, L, mth(N, L, 'MULTIPLY', mn, mr), .6, .01, nm.outputs[0]), B.inputs['Normal'])
    L.new(mix(N, L, mr, t['rough'], (.95, .95, .95)), B.inputs['Roughness'])
    return m


def bark_tube(name, pts, r0, r1, mat, seed=1.0, tex='bark_brown_02', tile=1.1, amp=.06, NU=160, flare=.0, step=.016, moss=1.0):
    """沿 pts 的樹幹／樹根／枝。amp＝樹皮溝深（公尺；老樹 .05–.08、小枝 .01）；flare＝基部往外張開多少；
    斷面不是圓的：有縱向、慢慢扭轉的起伏。moss 0＝沒有苔"""
    P = [Vector(p) for p in pts]
    n = len(P)
    spl = []
    for i in range(n - 1):
        a, b, c, d = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, n - 1)]
        for k in range(24):
            t = k / 24
            spl.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    spl.append(P[-1])
    ln = [0]
    for i in range(1, len(spl)):
        ln.append(ln[-1] + (spl[i] - spl[i - 1]).length)
    tot = ln[-1]
    NV = max(4, int(tot / step))
    rep = max(1, round(2 * math.pi * (r0 + r1) / 2 / tile))
    ring = []
    j = 0
    for k in range(NV + 1):
        s = tot * k / NV
        while j < len(ln) - 2 and ln[j + 1] < s:
            j += 1
        ring.append((spl[j].lerp(spl[j + 1], (s - ln[j]) / max(ln[j + 1] - ln[j], 1e-6)), s))
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UV')
    col = bm.loops.layers.color.new('Mask')
    V, M, U = [], [], []
    side = None
    for k, (c, s) in enumerate(ring):
        t = k / NV
        ax = (ring[min(k + 1, NV)][0] - ring[max(k - 1, 0)][0]).normalized()
        if side is None:
            side = ax.cross(Vector((0, 1, 0)) if abs(ax.y) < .9 else Vector((1, 0, 0))).normalized()
        else:
            side = (side - ax * side.dot(ax)).normalized()
        nu = ax.cross(side)
        base = math.exp(-s / (r0 * 1.3))
        r = (r0 + (r1 - r0) * t ** 1.1) * (1 + flare * base)
        rv, rm, ru = [], [], []
        for i in range(NU):
            th = 2 * math.pi * i / NU
            tw = th + s * .25 + seed
            rib = fb((math.cos(tw) * 1.7, math.sin(tw) * 1.7, s * .22 + seed), 1, 3)                  # 縱向像筋肉的起伏
            rr_ = r * (1 + (.18 + .45 * base * min(1, flare)) * rib + .08 * fb((c.x + math.cos(th), math.sin(th), c.z + seed), 1.2, 2))
            u, v = i / NU * rep, s / tile
            d = _dsample(tex, u, v) - .5
            rr_ += d * amp * min(1, r / .12)                                                          # 掃描的高低推出幾何
            o = side * math.cos(th) + nu * math.sin(th)
            p = c + o * rr_
            mo = 0
            if moss:
                mo = .30 + .45 * max(0, o.z) + .22 * base + .20 * o.y + fb(p, 1.3, 3) * .75 + fb(p, 7, 3) * .3 - d * .30 - .3 * (1 - moss)
                mo = max(0, min(1, (mo - .34) / .3))
                p += o * mo * .010                                                                    # 苔有厚度
            rv.append(bm.verts.new(p))
            rm.append((mo, d + .5, 0, 1))
            ru.append((u, v))
        V.append(rv)
        M.append(rm)
        U.append(ru)
    for k in range(NV):
        for i in range(NU):
            i2 = (i + 1) % NU
            f = bm.faces.new((V[k][i], V[k][i2], V[k + 1][i2], V[k + 1][i]))
            for lp, (a, b_, w) in zip(f.loops, ((k, i, 0), (k, i2, i2 == 0), (k + 1, i2, i2 == 0), (k + 1, i, 0))):
                lp[uvl].uv = (rep if w else U[a][b_][0], U[a][b_][1])
                lp[col] = M[a][b_]
    return mesh_obj(bm, name, mat)


# ============ 6. 葉和草：每片葉是彎的小網格，有中脈、側脈、透光 ============
def leaf_mat(name, dark=(.035, .075, .012), light=(.10, .17, .03), vein=(.22, .28, .08), veins=7, trans=.25, gloss=.5):
    """UV：u 沿葉長、v 橫向。veins＝側脈幾對（0＝禾草的平行脈）；trans＝透光（逆光時葉子會亮，草才會「活」）。頂點色 Tint 會乘上去。"""
    m = bpy.data.materials.new(name)
    N, L, B = nodes(m)
    uv = N.new('ShaderNodeTexCoord').outputs['UV']
    sp = N.new('ShaderNodeSeparateXYZ')
    L.new(uv, sp.inputs[0])
    ab = mth(N, L, 'ABSOLUTE', mth(N, L, 'SUBTRACT', sp.outputs['Y'], .5))
    mid = mth(N, L, 'SUBTRACT', 1, mask(N, L, ab, 0, .05))                                       # 中脈
    if veins:                                                                                     # 側脈：從中脈往葉尖斜出去
        w = mth(N, L, 'MULTIPLY', mth(N, L, 'SUBTRACT', sp.outputs['X'], mth(N, L, 'MULTIPLY', ab, .9)), veins * 6.283)
        sv = mask(N, L, mth(N, L, 'SINE', w), .80, 1.0)
    else:
        sv = mask(N, L, mth(N, L, 'SINE', mth(N, L, 'MULTIPLY', sp.outputs['Y'], 9 * 6.283)), .55, 1.0)
    vn = mth(N, L, 'MAXIMUM', mid, mth(N, L, 'MULTIPLY', sv, .6))
    c = mix(N, L, nz(N, L, 9, 6, .6, None, uv), dark, light)
    c = mix(N, L, mth(N, L, 'MULTIPLY', vn, .6), c, vein)
    c = mix(N, L, mask(N, L, ab, .32, .5), c, (.55, .5, .4), 'MULTIPLY')                          # 葉緣暗一圈
    vc = N.new('ShaderNodeVertexColor')
    vc.layer_name = 'Tint'
    c = mix(N, L, 1, c, vc.outputs[0], 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    L.new(bump(N, L, mth(N, L, 'SUBTRACT', 1, vn), .6, .002), B.inputs['Normal'])
    B.inputs['Roughness'].default_value = gloss
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    tr = N.new('ShaderNodeBsdfTranslucent')
    L.new(mix(N, L, 1, c, (1.5, 1.6, .7), 'MULTIPLY'), tr.inputs['Color'])
    mx = N.new('ShaderNodeMixShader')
    mx.inputs['Fac'].default_value = trans
    L.new(B.outputs[0], mx.inputs[1])
    L.new(tr.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs['Surface'])
    return m


class LeafBuf:
    """累積很多葉片，最後 build() 成一個物件"""
    def __init__(self):
        self.V, self.F, self.UV, self.C = [], [], [], []

    def leaf(self, org, along, side, up, Ln, W, shape, fold=.3, curl=0., droop=.2, tint=(1, 1, 1), tip=None, nu=8, nv=4, twist=0.):
        """shape(u)＝半寬比例；fold 沿中脈對折；droop 葉尖下垂；tint→tip＝從葉基到葉尖的顏色（乘在材質上）"""
        b = len(self.V)
        tip = tip or tint
        for i in range(nu + 1):
            u = i / nu
            hw = W * shape(u)
            an = twist * u
            for j in range(nv + 1):
                q = (j / nv - .5) * 2
                x = q * hw
                z = abs(q) * hw * fold + q * q * hw * curl
                p = org + along * (u * Ln) + side * (x * math.cos(an) - z * math.sin(an)) + up * (x * math.sin(an) + z * math.cos(an)) - Vector((0, 0, droop * u ** 2.2 * Ln))
                self.V.append(tuple(p))
                self.UV.append((u, j / nv))
                self.C.append((*[tint[k] * (1 - u) + tip[k] * u for k in range(3)], 1))
        for i in range(nu):
            for j in range(nv):
                a = b + i * (nv + 1) + j
                self.F.append((a, a + 1, a + nv + 2, a + nv + 1))

    def build(self, name, mat):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.V, [], self.F)
        uv = me.uv_layers.new(name='UVMap')
        idx = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get('vertex_index', idx)
        uv.data.foreach_set('uv', np.array(self.UV, np.float32)[idx].ravel())
        ca = me.color_attributes.new('Tint', 'FLOAT_COLOR', 'POINT')
        ca.data.foreach_set('color', np.array(self.C, np.float32).ravel())
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        return o


def BLADE(u):          # 禾草：基部窄、中段最寬、收成尖
    return (1 - u ** 1.8) * (.55 + .45 * min(1, u * 5))


def OVAL(u):           # 闊葉：橢圓收尖
    return max(.02, math.sin(math.pi * min(1, u * .97 + .02)) ** .75 * (1 - .25 * u))


def grass(buf, pos, rr, h=.35, n=34, spread=.05, dry=.12, w=.006):
    """一叢禾草：高矮分三層、往外彎、根部暗、葉尖偏黃，混 dry 比例的枯葉"""
    for _ in range(n):
        az = rr.uniform(0, 6.283)
        lay = rr.choice((1, 1, .75, .5))
        hh = h * lay * rr.uniform(.8, 1.15)
        lean = rr.uniform(.1, .75) * (1.25 - lay * .5)
        out = Vector((math.cos(az), math.sin(az), 0))
        d = (out * lean + Vector((0, 0, 1))).normalized()
        side = Vector((-math.sin(az), math.cos(az), 0))
        up = side.cross(d).normalized()
        g = rr.uniform(.85, 1.35)
        if rr.random() < dry:
            t0, t1 = (3.2 * g, 1.9 * g, 1.6 * g), (4.0 * g, 2.5 * g, 2.2 * g)
        else:
            t0, t1 = (.7 * g, .62 * g, .6 * g), (1.45 * g, 1.2 * g, .9 * g)
        buf.leaf(Vector(pos) + out * rr.uniform(0, spread) * (1.3 - lay * .4), d, side, up, hh, w * rr.uniform(.7, 1.3), BLADE, .55, 0,
                 rr.uniform(.12, .5), t0, t1, 9, 2, rr.uniform(-.8, .8))


# ============ 7. 苔：長在朝上、低處、凹處；一片片、有絨毛顆粒，不是綠漆 ============
def mossify(m, amount=1.0, reach=.0, lichen=0., col=((.040, .050, .013), (.17, .18, .048))):
    """接在任何材質後面。amount 多少；reach＝往側面爬多少（0 只長朝上的面）；lichen＝灰白地衣小斑"""
    N, L = m.node_tree.nodes, m.node_tree.links
    B = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    pos = N.new('ShaderNodeNewGeometry').outputs['Position']
    inp = B.inputs['Base Color']
    src = inp.links[0].from_socket if inp.links else tuple(inp.default_value)[:3]
    nrm = B.inputs['Normal'].links[0].from_socket if B.inputs['Normal'].links else None
    up = mask(N, L, normal_z(N, L), .15 - reach * 2, .75 - reach)
    v = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', up, .28 * amount), nz(N, L, 1.6, 9, .68, None, pos))
    mk = mask(N, L, v, .70, .80)
    fz = nz(N, L, 70, 6, .6, None, pos)                 # 苔絨顆粒
    if lichen:
        sp = mth(N, L, 'MULTIPLY', mask(N, L, nz(N, L, 22, 3, .5, None, pos), .55, .62), mask(N, L, nz(N, L, 1.6, 3, .5, None, pos), .34, .54))
        src = mix(N, L, mth(N, L, 'MULTIPLY', sp, lichen, True), src, (.50, .52, .46))
    L.new(mix(N, L, mk, src, ramp(N, L, fz, [(.3, col[0]), (.72, col[1])])), inp)
    h = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', mk, .6), mth(N, L, 'MULTIPLY', mth(N, L, 'MULTIPLY', fz, mk), 1.2))
    L.new(bump(N, L, h, .8, .012, nrm), B.inputs['Normal'])
    return m


# ============ 8. 烘成貼圖（進 Unity 前一定要做：Unity 讀不到程序材質）============
def bake_set(o, out, size=2048, samples=16, margin=12):
    """物件要先套用修改器、展好不重疊的 UV。輸出 <out>_Albedo.png、_Normal.png、_Roughness.png、_AO.png"""
    sc = bpy.context.scene
    eng = sc.render.engine
    sc.render.engine = 'CYCLES'
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    sc.render.bake.margin = margin
    for suf, typ, cs in (('Albedo', 'DIFFUSE', 'sRGB'), ('Normal', 'NORMAL', 'Non-Color'), ('Roughness', 'ROUGHNESS', 'Non-Color'), ('AO', 'AO', 'Non-Color')):
        sc.cycles.samples = 96 if typ == 'AO' else samples
        im = bpy.data.images.new('bk_' + suf, size, size)
        im.colorspace_settings.name = cs
        tmp = []
        for s in o.material_slots:
            t = s.material.node_tree.nodes.new('ShaderNodeTexImage')
            t.image = im
            s.material.node_tree.nodes.active = t
            tmp.append((s.material, t))
        if typ == 'DIFFUSE':
            bpy.ops.object.bake(type=typ, pass_filter={'COLOR'})
        else:
            bpy.ops.object.bake(type=typ)
        im.filepath_raw = f'{out}_{suf}.png'
        im.file_format = 'PNG'
        im.save()
        for m, t in tmp:
            m.node_tree.nodes.remove(t)
    sc.render.engine = eng
