# TR21 黃綠闊葉樹（BL_KIND=B）／TR22 圓冠中型樹（BL_KIND=M）——D2 設定圖 V1–V6 裡的兩種闊葉樹
#   BL_KIND=B blender -b --factory-startup -P broadleaf.py -- <tag> [quick] [seed] [save] [norender]
#   樹形用 tree_gen（天空島做法）；樹皮用掃描樹皮推進幾何（godtree_base.tube 的材質）
import os, sys, math, random
from mathutils import Vector, noise

KIND = os.environ.get('BL_KIND', 'B')
BASE = 'D:/chengtian/4-素材與快取/bark-sample/godtree_base.py'
src = open(BASE, encoding='utf-8').read()
exec(compile(src.split('# ---------------- 樹幹')[0], BASE, 'exec'))
SEED = int([a for a in ARGS if a.isdigit()][0]) if any(a.isdigit() for a in ARGS) else (11 if KIND == 'B' else 21)
noise.seed_set(SEED)
tail = src[src.index('# ---------------- 地面'):]
SPEC = {
    # 高、主幹半徑、葉片半長、調色盤（深→亮）
    'B': dict(H=16.0, TR=.50, LL=(.08, .12),
              PAL=((.04, .065, .018), (.09, .13, .03), (.18, .23, .05), (.32, .36, .07), (.45, .46, .10))),   # 黃綠偏飽和，不要奶白
    'M': dict(H=11.0, TR=.34, LL=(.07, .10),
              PAL=((.020, .050, .022), (.040, .090, .035), (.075, .150, .055), (.14, .23, .08), (.24, .33, .12))),
    # TR04 楓（12/06 核心示範版）：寬展分層樹冠、掃描楓葉照片卡 LeafSet027
    'J': dict(H=10.0, TR=.32, LL=(.065, .085),
              PAL=((.30, .05, .03), (.45, .09, .04), (.60, .16, .06), (.72, .26, .08), (.80, .38, .12))),
}[KIND]
TH = SPEC['H']


def gh(x, y):
    return fb((x, y, 0), .05, 3) * .4


_TG = 'C:/Users/User/AppData/Local/Temp/claude/5b1d5a1d6e0ced79/95010672-bf02-4e75-99c7-37774fc10d08/scratchpad/lifetree/tree_gen.py'
code = open(_TG, encoding='utf-8').read()
lm_src = code[code.index('def leaf_material'):code.index('def scene_and_render')]
code = code[:code.index('def bark_material')] + lm_src
code = code.replace("(.02 if level == 4 else .045)", "(.013 if level == 4 else .03)")
JV = os.environ.get('JV', 'A')   # A＝村口楓（AI 圖 6）、B＝溪邊斜生楓（AI 圖 4）
if KIND == 'J':
    # 12/07 使用者從 AI 圖挑 4 跟 6：粗壯微 S 形的主幹，約 2.5 m 分成 4–6 根主枝，主枝彎彎地往上往外撐開，
    # 樹冠比高還寬、一團團有空隙；B 版樹幹斜向一邊（溪），長枝往那邊拱出去下垂
    rep = [("kids = {0: 10, 1: 6,", "kids = {0: 6, 1: 7,"),
           ("spread = math.radians({0: rr.uniform(52, 78), 1: rr.uniform(36, 62),", "spread = math.radians({0: rr.uniform(38, 62), 1: rr.uniform(36, 58),"),
           ("if level == 0: spread *= (.55 + .45 * (1 - (t - t0) / (1 - t0)))", "if level == 0: spread *= (.75 + .25 * (1 - (t - t0) / (1 - t0)))"),
           ("cl = length * {0: rr.uniform(1.15, 1.4),", "cl = length * {0: rr.uniform(1.3, 1.6),"),
           ("cr = r_here * {0: rr.uniform(.42, .58),", "cr = r_here * {0: rr.uniform(.6, .74),"),
           ("elif level == 1: trop = UP * (.20 - .36 * t)", "elif level == 1: trop = UP * (.22 - .44 * t)" if JV == 'A' else "elif level == 1: trop = UP * (.14 - .6 * t)"),
           ("elif level == 2: trop = UP * (.10 - .2 * t)", "elif level == 2: trop = UP * (.04 - .2 * t)"),
           ("else: trop = UP * (-.05 - .22 * t)", "else: trop = UP * (.02 - .1 * t)"),
           ("* (.16 if level == 0 else .3 if level == 1 else .38)", "* (.14 if level == 0 else .28 if level == 1 else .3)")]
    if JV == 'B':
        rep.append(("if level == 0: trop = UP * .22", "if level == 0: trop = UP * .06"))
    for a_, b_ in rep:
        assert a_ in code, a_
        code = code.replace(a_, b_)
if KIND == 'M':
    # 圓冠：枝開角小一點、側枝短一點，樹冠收成圓團
    code = code.replace("cl = length * {0: rr.uniform(1.15, 1.4),", "cl = length * {0: rr.uniform(.95, 1.15),")
    code = code.replace("elif level == 1: trop = UP * (.20 - .36 * t)", "elif level == 1: trop = UP * (.24 - .30 * t)")
sv = sys.argv
sys.argv = ['x', '--', '.', str(SEED)]
TG = {}
exec(compile(code, _TG, 'exec'), TG)
sys.argv = sv
TG['noise'].seed_set(SEED)
TG['R'].seed(SEED)
TG.update(HEIGHT=TH, TRUNK_R=SPEC['TR'], LEAF_LEN=SPEC['LL'], PALETTE=SPEC['PAL'])
if KIND != 'J':
    TG['grow'](Vector((0, 0, -.3)), Vector((.08, .03, 1)), TH * (.5 if KIND == 'B' else .42), SPEC['TR'], 0, SEED)
else:
    # 12/07 照 AI 圖 6（A 村口楓）／圖 4（B 溪邊斜生楓）手擺主幹＋主枝骨架；小枝、葉子再用 tree_gen 長
    def crspline(ctrl, n, wob, sd):
        P_ = [Vector(c) for c in ctrl]; P_ = [P_[0] * 2 - P_[1]] + P_ + [P_[-1] * 2 - P_[-2]]
        out = []; rw = random.Random(sd)
        for i in range(1, len(P_) - 2):
            for k in range(n):
                t = k / n; p0, p1, p2, p3 = P_[i - 1], P_[i], P_[i + 1], P_[i + 2]
                q = .5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
                out.append(q)
        out.append(Vector(ctrl[-1]))
        off = Vector((rw.uniform(-50, 50), rw.uniform(-50, 50), rw.uniform(-50, 50)))
        return [q + noise.noise_vector(off + q * .6) * wob * min(1, i / 3) for i, q in enumerate(out)]
    if JV == 'A':
        TRUNK = [(0, 0, -.3), (.25, .05, 1.1), (-.12, 0, 2.0), (.08, .02, 2.8)]
        LIMBS = [  # 控制點（從分叉處出發），起點半徑
            ([(.0, .0, 2.7), (-1.4, .3, 3.9), (-3.4, .5, 4.9), (-5.6, .3, 5.2)], .2),
            ([(.0, .0, 2.8), (-.8, -.5, 4.4), (-2.1, -.9, 6.3), (-3.1, -1.3, 7.7)], .2),
            ([(.05, .0, 2.8), (.25, .3, 5.0), (.5, .5, 7.2), (.3, .6, 9.1)], .22),
            ([(.1, .0, 2.8), (1.0, -.4, 4.4), (2.5, -.7, 6.4), (3.6, -.9, 7.6)], .2),
            ([(.1, .0, 2.6), (1.6, .4, 3.8), (3.6, .8, 4.8), (5.7, 1.0, 5.1)], .18),
            ([(.0, .05, 2.7), (.2, 1.4, 4.1), (.4, 3.1, 5.5), (.5, 4.7, 6.1)], .17),
            ([(.0, -.05, 2.7), (-.2, -1.5, 4.0), (-.3, -3.2, 5.1), (-.3, -4.7, 5.5)], .17)]
    else:
        TRUNK = [(0, 0, -.3), (.9, 0, 1.8), (2.1, .1, 3.6), (3.1, .1, 4.9)]
        LIMBS = [
            ([(2.0, .1, 3.5), (4.2, .6, 5.8), (6.8, .9, 6.0), (9.0, 1.1, 4.4), (10.2, 1.2, 2.6)], .2),
            ([(2.6, .1, 4.2), (4.2, -1.3, 6.6), (6.4, -2.2, 6.9), (8.4, -2.7, 5.2), (9.4, -2.9, 3.4)], .18),
            ([(3.1, .1, 4.9), (4.0, .2, 7.2), (5.6, .4, 8.4), (7.6, .5, 7.8), (8.8, .6, 6.2)], .18),
            ([(1.7, .05, 3.0), (.9, .9, 4.8), (.1, 1.4, 6.0), (-.8, 1.6, 6.3)], .13),
            ([(2.3, .1, 3.9), (3.2, 2.0, 5.6), (5.0, 3.3, 5.9), (6.6, 3.9, 4.6), (7.4, 4.1, 3.2)], .15),
            ([(2.8, .1, 4.5), (3.6, -2.4, 5.6), (5.0, -3.6, 5.2), (6.0, -4.1, 3.8)], .13)]
    if JV == 'A':
        LIMBS = [([(c[0] * (1.3 if i else 1), c[1] * (1.3 if i else 1), c[2]) for i, c in enumerate(ctrl)], r) for ctrl, r in LIMBS]
    tp = crspline(TRUNK, 6, .1, SEED)
    TR0 = SPEC['TR']
    TG['branches'].append((0, tp, [TR0 * (1.25 - .55 * (i / (len(tp) - 1)) ** .7) for i in range(len(tp))]))
    rk = random.Random(SEED + 3)
    for li, (ctrl, r0) in enumerate(LIMBS):
        lp = crspline(ctrl, 6, .28, SEED + li * 11)
        n_ = len(lp); rad = [max(.02, r0 * 1.3 * (1 - .85 * (i / (n_ - 1)) ** .8)) for i in range(n_)]
        TG['branches'].append((1, lp, rad))
        L_ = sum((lp[i + 1] - lp[i]).length for i in range(n_ - 1))
        nk = int(L_ / .36)
        for k in range(nk):   # 沿主枝長出二級枝（往外、往上，B 版往下垂）
            t = .2 + .8 * (k + rk.uniform(.1, .9)) / nk; i = min(n_ - 2, int(t * (n_ - 1)))
            o = lp[i]; tan = (lp[i + 1] - lp[i]).normalized()
            side = TG['rotated'](TG['perp'](tan), tan, k * 2.39996 + rk.uniform(-.4, .4))
            cd = (tan * .55 + side * .8 + Vector((0, 0, .25 if JV == 'A' else -.3 * t))).normalized()
            TG['grow'](o, cd, rk.uniform(2.2, 3.3) * (1.15 - .4 * t), rad[i] * .55, 2, SEED * 7 + li * 100 + k)
# 根：短、粗、很快鑽進土裡（不要尖刺狀長根）
# z1nnz 11/21「樹根要調整一下」：根改成貼著樹幹往下展開的板根，直立扁平、順順地沒入土裡，不再像爪子
_rr = random.Random(SEED + 5)
ROOTS = []
_n = _rr.choice([5, 6, 7])
for _k in range(_n):
    _a = _k / _n * 6.283 + _rr.uniform(-.35, .35)
    _d = Vector((math.cos(_a), math.sin(_a), 0))
    _sd = Vector((-_d.y, _d.x, 0)) * _rr.uniform(-.25, .25)
    TRr = SPEC['TR']
    _L = _rr.uniform(.8, 1.5) * TRr / .5
    _h = _rr.uniform(.9, 1.4) * TRr / .5
    _pts = [_d * (TRr * .35) + Vector((0, 0, _h)),
            _d * (TRr * .85) + Vector((0, 0, _h * .45)),
            _d * (TRr + _L * .45) + _sd * .5 + Vector((0, 0, .06)),
            _d * (TRr + _L) + _sd + Vector((0, 0, -.25))]
    ROOTS.append((_pts, [TRr * .42, TRr * .34, TRr * .18, .04]))
# 主幹、主枝、根：用掃描樹皮推進幾何的 tube（有 UV、有凹凸）；細枝留 tree_gen 的網格
big = [b for b in TG['branches'] if b[0] <= 1]
TG['branches'][:] = [b for b in TG['branches'] if b[0] > 1]


LT = 'D:/chengtian/tooling/textures/LeafSet027/LeafSet027_2K-JPG_'


def photo_leaves(old):
    """把 5 頂點葉換成掃描楓葉照片卡：用原本每片葉的位置／方向／顏色，換成 3×3 圖集裡的一格"""
    import bmesh as _bm
    cols = old.color_attributes['LeafColour'].data
    V, F, UV, C = [], [], [], []
    rq = random.Random(SEED + 9)
    for k in range(len(old.vertices) // 5):
        b0 = old.vertices[k * 5].co; tip = old.vertices[k * 5 + 2].co; l = old.vertices[k * 5 + 1].co; r = old.vertices[k * 5 + 3].co
        y = (tip - b0); L = y.length * 1.25; y.normalize()
        x = (l - r).normalized(); w = L * .5
        from mathutils import Matrix as _M
        x = _M.Rotation(rq.uniform(-.7, .7), 3, y) @ x            # 每片繞葉柄轉一點，不要整片同向、側看變一條線
        nn = x.cross(y).normalized()
        base = b0 - y * L * .12; cup = nn * w * rq.uniform(.18, .32)   # 葉中脈拱起
        i = len(V)
        V += [base - x * w, base + cup * .4, base + x * w, base + x * w + y * L, base + y * L + cup * .6, base - x * w + y * L]
        F += [(i, i + 1, i + 4, i + 5), (i + 1, i + 2, i + 3, i + 4)]
        # 上層、外層多紅葉；內層多黃綠
        c = cols[k * 5].color
        redness = min(1, max(0, (c[0] - .2) * 1.6 + rq.uniform(-.25, .25)))
        cells = [(0, 2), (2, 2), (0, 1), (1, 2), (2, 1), (1, 1), (0, 0), (1, 0), (2, 0)]
        ci = cells[min(8, int(rq.random() * 3 + (1 - redness) * 3))] if rq.random() > .1 else cells[rq.randrange(9)]
        u0, v0 = ci[0] / 3 + .015, ci[1] / 3 + .005
        UV += [(u0, v0), (u0 + .15, v0), (u0 + .30, v0), (u0 + .30, v0 + .32), (u0 + .15, v0 + .32), (u0, v0 + .32)]
        g = .78 + .3 * min(1, (c[0] + c[1]) / 1.1) + rq.uniform(-.08, .08)
        C += [(min(1.6, g * 1.45), g * .42, g * .3, 1)] * 6
    me = bpy.data.meshes.new('MapleLeaves'); me.from_pydata([tuple(v) for v in V], [], F)
    uvl = me.uv_layers.new(name='UVMap'); uvl.data.foreach_set('uv', [c for f in F for vi in f for c in UV[vi]])
    att = me.color_attributes.new('Tint', 'FLOAT_COLOR', 'POINT'); att.data.foreach_set('color', [c for col in C for c in col])
    return me, len(F) // 2


def photo_leaf_mat():
    m = bpy.data.materials.new('MapleLeafPhoto'); m.use_nodes = True
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    def img(suf, cs):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(LT + suf + '.jpg'); t.image.colorspace_settings.name = cs; return t
    tc, to, tn, tr_ = img('Color', 'sRGB'), img('Opacity', 'Non-Color'), img('NormalGL', 'Non-Color'), img('Roughness', 'Non-Color')
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Tint'
    mu = nt.nodes.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs['Factor'].default_value = 1
    _ci = [i for i in mu.inputs if i.type == 'RGBA']; nt.links.new(tc.outputs['Color'], _ci[0]); nt.links.new(vc.outputs['Color'], _ci[1])
    nt.links.new(next(o for o in mu.outputs if o.type == 'RGBA'), b.inputs['Base Color'])
    nt.links.new(to.outputs['Color'], b.inputs['Alpha'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = .8
    nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    mr = nt.nodes.new('ShaderNodeMath'); mr.operation = 'MULTIPLY_ADD'; mr.inputs[1].default_value = .4; mr.inputs[2].default_value = .5
    nt.links.new(tr_.outputs['Color'], mr.inputs[0]); nt.links.new(mr.outputs[0], b.inputs['Roughness'])
    b.inputs['Specular IOR Level'].default_value = .3
    # 逆光透紅：半透明 BSDF 混 35%，顏色＝葉色提亮
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    tl = nt.nodes.new('ShaderNodeBsdfTranslucent'); hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value = 1.8; hs.inputs['Saturation'].default_value = 1.2
    nt.links.new(next(o for o in mu.outputs if o.type == 'RGBA'), hs.inputs['Color']); nt.links.new(hs.outputs['Color'], tl.inputs['Color'])
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = .35
    nt.links.new(b.outputs['BSDF'], mx.inputs[1]); nt.links.new(tl.outputs['BSDF'], mx.inputs[2])
    tp = nt.nodes.new('ShaderNodeBsdfTransparent'); m2 = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(to.outputs['Color'], m2.inputs['Fac']); nt.links.new(tp.outputs['BSDF'], m2.inputs[1]); nt.links.new(mx.outputs['Shader'], m2.inputs[2])
    nt.links.new(m2.outputs['Shader'], out.inputs['Surface'])
    return m


def interp(rad, t):
    x = t * (len(rad) - 1)
    i = min(len(rad) - 2, int(x))
    return rad[i] + (rad[i + 1] - rad[i]) * (x - i)


os.environ['GT_NUMIN'] = '16'
for i, (lev, pts, rad) in enumerate(big):
    rf = lambda t, rad=rad: interp(rad, t)
    ex = None
    if lev == 0:
        # 樹幹底部長出 5–7 道板根稜，往下越寬，順順地鋪進土裡（z1nnz 11/21：樹根要調整）
        _ph = [(_a, _rr.uniform(.7, 1.2)) for _a in [k_ / _n * 6.283 + _rr.uniform(-.3, .3) for k_ in range(_n)]]
        _H = 2.1 * SPEC['TR'] / .5

        def ex(ang, z, _ph=_ph, _H=_H):
            u = max(0.0, 1 - (z + .3) / _H)
            if u <= 0:
                return 0.0
            lobe = max(max(0.0, math.cos((ang - a) * 2.6)) ** 2.2 * w for a, w in _ph)
            return SPEC['TR'] * (2.4 * lobe * u ** 2.0 + .25 * u ** 2)
    os.environ['GT_NUMIN'] = '56' if lev == 0 else '16'
    objs.append(tube(f'Limb{i}', [tuple(p) for p in pts], radius=rf, flat=lambda t: 1.0, seed=i * 1.7 + SEED,
                     rib=.10 if lev == 0 else .05, twist=.04, extra=ex))
wood = TG['tube_mesh']()
uvw = wood.uv_layers.new(name='UV')
_lv = [wood.vertices[l.vertex_index].co for l in wood.loops]
uvw.data.foreach_set('uv', [c for co in _lv for c in ((co.x + co.y) * .9, co.z * .9)])
_mk = wood.color_attributes.new('Mask', 'BYTE_COLOR', 'CORNER')
_mk.data.foreach_set('color', [0, .5, .2, 1] * len(wood.loops))
wo = bpy.data.objects.new('Twigs', wood)
bpy.context.scene.collection.objects.link(wo)
wo.data.materials.append(MAT)
for o in objs:
    if not o.data.materials:
        o.data.materials.append(MAT)
lm, nleaf = TG['leaf_mesh']()
if KIND == 'J':
    lm, nleaf = photo_leaves(lm)
lo = bpy.data.objects.new('Leaves', lm)
bpy.context.scene.collection.objects.link(lo)
lo.data.materials.append(photo_leaf_mat() if KIND == 'J' else TG['leaf_material']())
zs = [v.co.z for v in lm.vertices]
print('KIND', KIND, 'LEAVES', nleaf, 'HEIGHT', round(max(zs), 1), 'TRIS', sum(len(p.vertices) - 2 for o in (wo, lo) for p in o.data.polygons))

if 'save' in ARGS:
    bpy.ops.wm.save_as_mainfile(filepath=f'D:/chengtian/4-素材與快取/bark-sample/broadleaf_{KIND}_{TAG}.blend')
if 'norender' in ARGS:
    raise SystemExit
tail = tail[:tail.index('# 1.75 m 人形尺')]
tail = tail.replace("primitive_grid_add(x_subdivisions=400, y_subdivisions=400, size=130)", "primitive_grid_add(x_subdivisions=200, y_subdivisions=200, size=100)")
tail = tail.replace("vol.inputs['Density'].default_value = .0055", "vol.inputs['Density'].default_value = .003")
exec(compile(tail, BASE, 'exec'))
hm = bpy.data.materials.new('Human')
hm.use_nodes = True
next(n for n in hm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (.75, .72, .66, 1)
bpy.ops.mesh.primitive_cylinder_add(radius=.22, depth=1.75, location=(3.5, -2.5, .875))
bpy.context.object.data.materials.append(hm)


def shot(n, loc, tgt, lens, res=(1200, 1200)):
    bpy.ops.object.camera_add(location=loc)
    c = bpy.context.object
    c.data.lens = lens
    c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = OUT + f'bl{KIND}_{TAG}_{n}.png'
    bpy.ops.render.render(write_still=True)


s = TH / 16
shot('full', (0, -40 * s, 5 * s), (0, 0, 8 * s), 32)
shot('crown', (14 * s, -16 * s, 6 * s), (0, 0, 10 * s), 30)
shot('base', (3.2 * s, -5.0 * s, 1.3), (0, 0, .9), 28, (1200, 900))
if KIND == 'J':
    lo.hide_render = True
    shot('bare', (0, -40 * s, 5 * s), (0, 0, 8 * s), 32)
