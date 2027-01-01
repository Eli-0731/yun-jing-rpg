# QY03 蜂箱共用零件：老圓木、舊木板、三股草繩、瓦、樹皮、黃泥補縫、蜂口的蠟漬。
#   每個零件都在自己的座標裡做：木料的長邊永遠是局部 Z，再用物件的變換擺到位；木紋方向才不會錯，也不必一個方向一種材質。
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
import qy_common as Q
from qy_common import K

fb = K.fb
def V(*a): return Vector(a)
def sm(x, a, b): t = max(0., min(1., (x - a) / (b - a))) if a != b else float(x > a); return t * t * (3 - 2 * t)
def adiff(a, b): return (a - b + math.pi) % (2 * math.pi) - math.pi


class G:
    """一個 bmesh ＋ 頂點屬性。"""
    def __init__(s): s.bm = bmesh.new(); s.L = {}
    def v(s, p, **kw):
        q = s.bm.verts.new(p)
        for k, x in kw.items():
            if k not in s.L: s.L[k] = s.bm.verts.layers.float.get(k) or s.bm.verts.layers.float.new(k)
            q[s.L[k]] = x
        return q
    def layers(s, *ks):                                                           # 先把屬性開好：中途新增圖層會讓手上的頂點失效
        for k in ks: s.L[k] = s.bm.verts.layers.float.get(k) or s.bm.verts.layers.float.new(k)
        return s
    def f(s, *vs):
        try: return s.bm.faces.new(vs)
        except ValueError: return None
    def loft(s, rings, closed=True):
        for A, C in zip(rings, rings[1:]):
            n = len(A)
            for k in range(n if closed else n - 1): s.f(A[k], A[(k + 1) % n], C[(k + 1) % n], C[k])
    def obj(s, name, mat, smooth=True, M=None):
        bmesh.ops.delete(s.bm, geom=[v for v in s.bm.verts if not v.link_faces], context='VERTS')
        o = K.mesh_obj(s.bm, name, mat, smooth)
        if M is not None: o.matrix_world = M
        return o


# ============ 材質 ============
def punch(N, L, n, M, c, g=1.24, k=1.36):
    """舊木頭的明暗拉開：順紋的深色長條（吸了水、長了黴的木筋），再整體壓暗部、提亮部。"""
    st = M('MULTIPLY', K.mask(N, L, n(1, 5, .7, (46, 46, 1.5)), .55, .68), K.mask(N, L, n(1, 3, .5, (7, 7, 1.8)), .4, .6)); c = K.mix(N, L, M('MULTIPLY', st, .55), c, K.mix(N, L, 1, c, (.32, .27, .23), 'MULTIPLY'))
    gm = N.new('ShaderNodeGamma'); gm.inputs['Gamma'].default_value = g; L.new(c, gm.inputs['Color']); return K.mix(N, L, 1, gm.outputs[0], (k, k, k), 'MULTIPLY')


def tint(m, col):
    N, L, B, c = Q._bc_src(m); L.new(K.mix(N, L, 1, c, col, 'MULTIPLY'), B.inputs['Base Color']); return m


def log_mat(name, cols, bark=((.046, .032, .022), (.15, .108, .076), (.29, .225, .165)), grey=.4, moss=.35, damp=.22, lich=1., endg=.35, endr=.42):
    """老圓木（局部 Z＝樹心）。頂點屬性：bk＝這裡還留著樹皮、en＝鋸開的端面、inn＝挖空的裡面、tv＝整根深淺。
    一層一層：整段深淺 → 順纖維粗細兩種紋 → 曬成銀灰的長條 → 乾裂 → 木節 → 殘皮（一塊塊縱裂的皮，邊上一圈紅褐內皮）→ 端面年輪和放射裂 → 雨痕、近地潮黑、苔。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    A = lambda n: (lambda a: (setattr(a, 'attribute_name', n), a.outputs['Fac'])[1])(N.new('ShaderNodeAttribute'))
    M = lambda op, a, b=None, c=False: K.mth(N, L, op, a, b, c)
    n = lambda s, d, r, st=None, v=ob: K.nz(N, L, s, d, r, st, v)
    bk, en, inn, tv = A('bk'), A('en'), A('inn'), A('tv')
    fib, fine, blot = n(1, 5, .62, (75, 75, 2.6)), n(1, 3, .6, (230, 230, 9)), n(1, 5, .6, (6, 6, 2.2))
    s = M('ADD', M('ADD', M('MULTIPLY', blot, .5), M('MULTIPLY', fib, .4)), M('MULTIPLY', M('SUBTRACT', tv, .5), .25)); s = M('ADD', s, .05)
    c = K.ramp(N, L, s, [(.3, cols[0]), (.5, cols[1]), (.7, cols[2])])
    ridge = M('ADD', M('MULTIPLY', fib, .6), M('MULTIPLY', fine, .4))
    sil = M('MULTIPLY', K.mask(N, L, n(1, 4, .6, (8, 8, 1.2)), .42, .62), grey)
    c = K.mix(N, L, sil, c, K.ramp(N, L, ridge, [(.32, (.07, .056, .042)), (.5, (.19, .16, .125)), (.68, (.33, .29, .235))]))
    c = K.mix(N, L, 1, c, K.ramp(N, L, ridge, [(.32, (.6, .57, .54)), (.5, (1, 1, 1)), (.68, (1.2, 1.17, 1.1))]), 'MULTIPLY')
    line = M('SUBTRACT', 1, K.mask(N, L, M('ABSOLUTE', M('SUBTRACT', n(1, 2, .45, (26, 26, .9)), .5)), .0, .012))
    crk = M('MULTIPLY', line, M('MULTIPLY', K.mask(N, L, n(1, 3, .5, (5, 5, 1.4)), .48, .58), M('SUBTRACT', 1, en)))
    c = K.mix(N, L, M('MULTIPLY', crk, .92), c, (.014, .01, .007))
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (7, 7, 3.2); L.new(ob, mp.inputs['Vector'])           # 木節
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1.; L.new(mp.outputs[0], vo.inputs['Vector'])
    kn = M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, vo.outputs['Distance'], .1, .19)), K.mask(N, L, K._sep_z(N, L, vo.outputs['Color']), .76, .78))
    c = K.mix(N, L, M('MULTIPLY', kn, .85), c, (.045, .026, .014))
    kv = M('ADD', A('kv'), M('MULTIPLY', M('SUBTRACT', n(1, 3, .6, (45, 45, 25)), .5), M('MULTIPLY', K.mask(N, L, A('kv'), .02, .2), .16))); kq = M('FRACT', M('MULTIPLY', kv, 7.)); on_ = K.mask(N, L, kv, .12, .3)
    c = K.mix(N, L, M('MULTIPLY', M('MULTIPLY', K.mask(N, L, kq, .45, .9), on_), .6), c, (.05, .03, .017)); c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, kv, .66, .8), .8), c, (.055, .028, .014)); kc = M('SUBTRACT', 1, K.mask(N, L, M('ABSOLUTE', M('SUBTRACT', kv, .66)), .015, .06)); c = K.mix(N, L, M('MULTIPLY', kc, .8), c, (.012, .008, .005))
    c = punch(N, L, n, M, c)
    # 殘皮
    wq = Q._vm(N, L, 'ADD', ob, Q._vm(N, L, 'MULTIPLY', Q._vm(N, L, 'SUBTRACT', Q.K_noise_col(N, L, ob, 9), (.5, .5, .5)), (.022, .022, .07)))
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (58, 58, 13); L.new(wq, mp.inputs['Vector'])
    vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 1.; L.new(mp.outputs[0], vo.inputs['Vector'])
    v2 = N.new('ShaderNodeTexVoronoi'); v2.inputs['Scale'].default_value = 1.; L.new(mp.outputs[0], v2.inputs['Vector'])
    brk_ = n(16, 4, .65); fis = M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, vo.outputs['Distance'], .015, .2)), K.mask(N, L, brk_, .36, .54)); fi2 = M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, M('ABSOLUTE', M('SUBTRACT', n(1, 3, .6, (85, 85, 9)), .5)), .0, .03)), .75); fis = M('MAXIMUM', fis, fi2); plate = K._sep_z(N, L, v2.outputs['Color'])
    bs = M('ADD', M('MULTIPLY', plate, .3), M('ADD', M('MULTIPLY', n(1, 6, .7, (70, 70, 22)), .5), M('MULTIPLY', n(5, 4, .6), .22)))
    cb = K.ramp(N, L, bs, [(.25, bark[0]), (.5, bark[1]), (.78, bark[2])])
    cb = K.mix(N, L, M('MULTIPLY', fis, .8), cb, (.018, .013, .009))
    li = M('MULTIPLY', K.mask(N, L, n(24, 5, .7), .545, .6), K.mask(N, L, n(5, 3, .6), .43, .56)); cb = K.mix(N, L, M('MULTIPLY', M('MULTIPLY', K.mask(N, L, n(7, 5, .68), .52, .66), K.mask(N, L, n(55, 3, .6), .35, .55)), .6 * lich), cb, (.085, .092, .03)); cb = K.mix(N, L, M('MULTIPLY', li, .8 * lich), cb, (.30, .31, .25))
    be = M('ADD', bk, M('MULTIPLY', M('SUBTRACT', n(26, 4, .6), .5), .3)); bm_ = K.mask(N, L, be, .42, .56)
    rim = M('MULTIPLY', K.mask(N, L, be, .2, .4), M('SUBTRACT', 1, bm_)); c = K.mix(N, L, M('MULTIPLY', rim, .6), c, (.075, .035, .017))
    c = K.mix(N, L, bm_, c, cb)
    # 端面：年輪、放射裂、吸髒
    sp = N.new('ShaderNodeSeparateXYZ'); L.new(ob, sp.inputs[0]); r = M('SQRT', M('ADD', M('MULTIPLY', sp.outputs[0], sp.outputs[0]), M('MULTIPLY', sp.outputs[1], sp.outputs[1])))
    rg = M('FRACT', M('DIVIDE', M('ADD', r, M('MULTIPLY', n(9, 3, .5), .02)), .0085)); late = K.mask(N, L, rg, .55, .9)
    ang = M('ARCTAN2', sp.outputs[1], sp.outputs[0]); cv = N.new('ShaderNodeCombineXYZ'); L.new(M('COSINE', ang), cv.inputs[0]); L.new(M('SINE', ang), cv.inputs[1]); L.new(M('MULTIPLY', r, .35), cv.inputs[2])
    rc = M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, M('ABSOLUTE', M('SUBTRACT', n(4.2, 1, .3, None, cv.outputs[0]), .5)), .0, .010)), K.mask(N, L, M('ADD', r, M('MULTIPLY', n(3, 2, .5, None, cv.outputs[0]), .1)), .07, .1))
    ce = K.mix(N, L, M('MULTIPLY', late, endr), K.ramp(N, L, n(8, 5, .6), [(.3, cols[1]), (.7, cols[2])]), cols[0]); ce = K.mix(N, L, endg, ce, (.09, .075, .058)); ce = K.mix(N, L, M('MULTIPLY', rc, .9), ce, (.012, .009, .006))
    c = K.mix(N, L, en, c, ce)
    gn = N.new('ShaderNodeNewGeometry'); pos = gn.outputs['Position']; wz = K._sep_z(N, L, pos)
    rain = M('MULTIPLY', K.mask(N, L, n(1, 5, .65, (20, 20, 1.6), pos), .5, .68), K.mask(N, L, n(3, 3, .5, None, pos), .4, .6)); c = K.mix(N, L, M('MULTIPLY', rain, .45), c, K.mix(N, L, 1, c, (.34, .31, .28), 'MULTIPLY'))
    if damp:
        dk = M('SUBTRACT', 1, K.mask(N, L, M('ADD', wz, M('MULTIPLY', n(8, 4, .6, None, pos), .14)), damp, damp + .22)); c = K.mix(N, L, M('MULTIPLY', dk, .62), c, K.mix(N, L, 1, c, (.32, .28, .24), 'MULTIPLY'))
    c = K.mix(N, L, inn, c, (.012, .008, .005)); L.new(c, B.inputs['Base Color'])
    h = M('SUBTRACT', M('SUBTRACT', M('MULTIPLY', ridge, 1.), M('MULTIPLY', crk, 2.2)), M('MULTIPLY', M('MULTIPLY', late, en), .3)); hb = M('ADD', M('MULTIPLY', n(1, 6, .7, (70, 70, 22)), 1.7), M('MULTIPLY', fis, -2.4))
    h = M('ADD', M('MULTIPLY', h, M('SUBTRACT', 1, bm_)), M('MULTIPLY', hb, bm_)); L.new(K.bump(N, L, h, .75, .004), B.inputs['Normal'])
    B.inputs['Roughness'].default_value = .88; B.inputs['Specular IOR Level'].default_value = .28
    if moss: K.mossify(m, moss, reach=.05)
    return m


def board_mat(name, cols, grey=.3, knots=.45, crack=.6, gap=.011, rain=.4, damp=0., dirt=.35, moss=0., late_k=.62, star=0.):
    """鋸開的舊木板（局部 Z＝木紋、X＝寬、Y＝厚）。
    木紋線：橫向座標加上木節的隆起再取等距線，線會繞著木節流過去、在木節外圍圍成眼睛形；線的粗細、間距、深淺都有變化。
    端面另外畫：年輪弧、短裂、吸髒。每塊板用 tv 和物件亂數錯開。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); tc = N.new('ShaderNodeTexCoord'); oi = N.new('ShaderNodeObjectInfo'); at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'; tv = at.outputs['Fac']
    M = lambda op, a, b=None, c=False: K.mth(N, L, op, a, b, c)
    seed = M('ADD', oi.outputs['Random'], M('MULTIPLY', tv, .37)); off = N.new('ShaderNodeCombineXYZ')
    for k_, q in enumerate((13.1, 7.3, 9.7)): L.new(M('MULTIPLY', seed, q), off.inputs[k_])
    ob = tc.outputs['Object']; p = Q._vm(N, L, 'ADD', ob, off.outputs[0]); n = lambda s, d, r, st=None, v=p: K.nz(N, L, s, d, r, st, v)
    sp = N.new('ShaderNodeSeparateXYZ'); L.new(p, sp.inputs[0]); across = M('ADD', sp.outputs[0], M('MULTIPLY', sp.outputs[1], .8))
    pj = N.new('ShaderNodeCombineXYZ'); L.new(M('MULTIPLY', across, 7.5), pj.inputs[0]); L.new(M('MULTIPLY', sp.outputs[2], 3.4), pj.inputs[1])      # 木節：平面上的格點，厚度方向不變
    vo = N.new('ShaderNodeTexVoronoi'); vo.voronoi_dimensions = '2D'; vo.inputs['Scale'].default_value = 1.; vo.inputs['Randomness'].default_value = .8; L.new(pj.outputs[0], vo.inputs['Vector']); pick = K.mask(N, L, K._sep_z(N, L, vo.outputs['Color']), 1 - knots - .01, 1 - knots + .01)
    kd = M('ADD', vo.outputs['Distance'], M('MULTIPLY', M('SUBTRACT', n(1, 3, .6, (40, 40, 18)), .5), .07)); G_ = M('MULTIPLY', M('EXPONENT', M('MULTIPLY', M('MULTIPLY', kd, kd), -11.)), pick)
    w1 = M('MULTIPLY', M('SUBTRACT', n(1, 3, .5, (3.2, 3.2, 1.1)), .5), .10); w2 = M('MULTIPLY', M('SUBTRACT', n(1, 3, .55, (24, 24, 5)), .5), .006)
    vv = M('DIVIDE', M('ADD', M('ADD', across, M('MULTIPLY', G_, .085)), M('ADD', w1, w2)), gap); fr = M('FRACT', vv); amp = K.mask(N, L, n(1, 3, .5, (13, 13, 1.7)), .3, .68)
    late = M('MULTIPLY', M('MULTIPLY', K.mask(N, L, fr, .35, .86), M('SUBTRACT', 1, K.mask(N, L, fr, .93, .995))), M('ADD', .25, M('MULTIPLY', amp, .75)))
    fib, fine, blot = n(1, 5, .65, (105, 105, 3)), n(1, 3, .6, (330, 330, 11)), n(1, 5, .6, (7, 7, 2))
    s = M('ADD', M('ADD', M('MULTIPLY', blot, .42), M('MULTIPLY', fib, .42)), M('ADD', M('MULTIPLY', M('SUBTRACT', tv, .5), .24), .08)); c = K.ramp(N, L, s, [(.3, cols[0]), (.5, cols[1]), (.72, cols[2])])
    c = K.mix(N, L, M('MULTIPLY', late, late_k), c, K.mix(N, L, 1, c, (.42, .34, .27), 'MULTIPLY')); ridge = M('ADD', M('MULTIPLY', fib, .55), M('MULTIPLY', fine, .45))
    c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(1, 4, .6, (9, 9, 1.4)), .4, .62), grey), c, K.ramp(N, L, ridge, [(.32, (.075, .06, .046)), (.5, (.2, .17, .135)), (.68, (.34, .30, .245))]))
    c = K.mix(N, L, 1, c, K.ramp(N, L, ridge, [(.32, (.68, .65, .62)), (.5, (1, 1, 1)), (.68, (1.17, 1.15, 1.1))]), 'MULTIPLY')
    kc = M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, kd, .05, .13)), pick); kr = M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, M('ABSOLUTE', M('SUBTRACT', kd, .125)), .008, .035)), pick)
    c = K.mix(N, L, M('MULTIPLY', kc, .8), c, tuple(v * .75 for v in cols[0])); c = K.mix(N, L, M('MULTIPLY', kr, .7), c, (.02, .012, .007))
    on = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Normal'], on.inputs[0]); en = K.mask(N, L, M('ABSOLUTE', on.outputs[2]), .6, .85); side = M('SUBTRACT', 1, en)
    line = M('SUBTRACT', 1, K.mask(N, L, M('ABSOLUTE', M('SUBTRACT', n(1, 2, .4, (30, 30, .9)), .5)), .0, .009)); crk = M('MULTIPLY', M('MULTIPLY', line, K.mask(N, L, n(1, 3, .5, (6, 6, 1.6)), .53, .61)), M('MULTIPLY', side, crack)); c = K.mix(N, L, M('MULTIPLY', crk, .95), c, (.012, .008, .005))
    so = N.new('ShaderNodeSeparateXYZ'); L.new(ob, so.inputs[0]); ex_, ey = M('ADD', so.outputs[0], M('MULTIPLY', M('SUBTRACT', M('FRACT', M('MULTIPLY', seed, 5.3)), .5), .2)), M('ADD', so.outputs[1], .05)
    er = M('FRACT', M('DIVIDE', M('ADD', M('SQRT', M('ADD', M('MULTIPLY', ex_, ex_), M('MULTIPLY', ey, ey))), M('MULTIPLY', n(12, 3, .5), .012)), .0052)); el = K.mask(N, L, er, .5, .9)
    ce = K.mix(N, L, M('MULTIPLY', el, .5), K.ramp(N, L, n(14, 4, .6), [(.3, tuple(v * .62 for v in cols[1])), (.7, tuple(v * .72 for v in cols[2]))]), cols[0])
    if star:                                                                         # 粗木頭的端面：一圈圈年輪從中心出來、幾道放射裂、邊上吸髒
        sx_, sy_ = M('ADD', so.outputs[0], M('MULTIPLY', M('SUBTRACT', M('FRACT', M('MULTIPLY', seed, 5.3)), .5), .045)), M('ADD', so.outputs[1], M('MULTIPLY', M('SUBTRACT', M('FRACT', M('MULTIPLY', seed, 9.1)), .5), .03)); rr_ = M('SQRT', M('ADD', M('MULTIPLY', sx_, sx_), M('MULTIPLY', sy_, sy_)))
        r2 = M('FRACT', M('DIVIDE', M('ADD', rr_, M('MULTIPLY', n(14, 3, .5), .016)), .0078)); l2 = K.mask(N, L, r2, .45, .85); an_ = M('ARCTAN2', sy_, sx_); cv = N.new('ShaderNodeCombineXYZ'); L.new(M('COSINE', an_), cv.inputs[0]); L.new(M('SINE', an_), cv.inputs[1]); L.new(M('ADD', M('MULTIPLY', rr_, 1.4), M('MULTIPLY', seed, 31.)), cv.inputs[2])
        ck_ = M('SUBTRACT', 1, K.mask(N, L, M('ABSOLUTE', M('SUBTRACT', K.nz(N, L, 1.9, 2, .45, None, cv.outputs[0]), .5)), .004, .022)); ce = K.mix(N, L, M('MULTIPLY', l2, .62), K.ramp(N, L, n(20, 5, .65), [(.3, tuple(v * .75 for v in cols[1])), (.7, tuple(v * .80 for v in cols[2]))]), tuple(v * 1.3 for v in cols[0])); ce = K.mix(N, L, M('MULTIPLY', ck_, star), ce, (.010, .007, .005))
    c = K.mix(N, L, M('MULTIPLY', en, .92), c, ce)
    c = punch(N, L, n, M, c)
    pos = N.new('ShaderNodeNewGeometry').outputs['Position']; wz = K._sep_z(N, L, pos)
    if dirt: c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(5, 5, .65, None, pos), .5, .7), dirt), c, K.mix(N, L, 1, c, (.42, .38, .33), 'MULTIPLY'))
    if rain: c = K.mix(N, L, M('MULTIPLY', M('MULTIPLY', K.mask(N, L, n(1, 5, .68, (26, 26, 2.4), pos), .52, .7), K.mask(N, L, n(4, 3, .5, None, pos), .42, .62)), rain), c, K.mix(N, L, 1, c, (.4, .36, .32), 'MULTIPLY'))
    if damp: c = K.mix(N, L, M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, M('ADD', wz, M('MULTIPLY', n(9, 4, .6, None, pos), .1)), damp, damp + .12)), .6), c, K.mix(N, L, 1, c, (.35, .31, .27), 'MULTIPLY'))
    L.new(c, B.inputs['Base Color']); h = M('ADD', M('SUBTRACT', M('MULTIPLY', ridge, .9), M('MULTIPLY', crk, 2.2)), M('MULTIPLY', M('MULTIPLY', late, side), .4)); h = M('ADD', h, M('MULTIPLY', kr, -.8)); L.new(K.bump(N, L, h, .6, .003), B.inputs['Normal'])
    B.inputs['Roughness'].default_value = .86; B.inputs['Specular IOR Level'].default_value = .28
    if moss: K.mossify(m, moss, reach=.06)
    return m


def inside_mat(name='QY03_Inside'):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    L.new(K.ramp(N, L, K.nz(N, L, 30, 3, .6, None, ob), [(.3, (.002, .0015, .001)), (.7, (.007, .0045, .0025))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95; return m


def mud_mat(name='QY03_Mud', dark=1.):
    """糊縫的黃泥：摻碎草，乾了一塊塊裂，指頭抹過的起伏在幾何上。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeNewGeometry').outputs['Position']
    q = lambda c: tuple(x * dark for x in c)
    c = K.ramp(N, L, K.nz(N, L, 11, 6, .65, None, ob), [(.3, q((.19, .105, .036))), (.52, q((.33, .2, .072))), (.72, q((.46, .31, .13)))])
    c = K.mix(N, L, 1, c, K._grains(N, L, ob, 420, .76, 1.2), 'MULTIPLY')
    fs = None
    for st in ((260, 260, 30), (40, 260, 260), (260, 40, 260)):
        f = K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 1, 2, .5, st, ob), .7, .74), .7); fs = f if fs is None else K.mth(N, L, 'MAXIMUM', fs, f)
    c = K.mix(N, L, fs, c, (.40, .33, .19))
    d3 = Q._vm(N, L, 'ADD', ob, Q._vm(N, L, 'MULTIPLY', Q._vm(N, L, 'SUBTRACT', Q.K_noise_col(N, L, ob, 22), (.5, .5, .5)), (.035, .035, .035)))
    vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 44; L.new(d3, vo.inputs['Vector'])
    ck = K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, vo.outputs['Distance'], .008, .05)), K.mask(N, L, K.nz(N, L, 12, 3, .6, None, ob), .5, .62)); c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', ck, .6), c, (.075, .042, .018)); c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 6, 5, .65, None, ob), .5, .7), .4), c, (.16, .115, .065))
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95; B.inputs['Specular IOR Level'].default_value = .22
    h = K.mth(N, L, 'ADD', K.nz(N, L, 60, 5, .65, None, ob), K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', ck, -1.2), K.mth(N, L, 'MULTIPLY', fs, .3))); L.new(K.bump(N, L, h, .7, .003), B.inputs['Normal']); return m


def straw_rope(name='QY03_Rope', col=((.09, .062, .03), (.25, .18, .092), (.42, .325, .185))):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']; at = N.new('ShaderNodeAttribute'); at.attribute_name = 'tv'
    s = K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', K.nz(N, L, 190, 4, .65, None, ob), .75), K.mth(N, L, 'MULTIPLY', at.outputs['Fac'], .25)); c = K.ramp(N, L, s, [(.32, col[0]), (.52, col[1]), (.74, col[2])])
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 12, 4, .6, None, ob), .5, .7), .4), c, (.07, .058, .042)); L.new(c, B.inputs['Base Color'])
    B.inputs['Roughness'].default_value = .93; L.new(K.bump(N, L, K.nz(N, L, 260, 3, .6, None, ob), .5, .001), B.inputs['Normal']); return m


def wax(m, holes, amt=1., col=((.045, .022, .007), (.19, .098, .017), (.50, .34, .055))):
    """蜂口周圍的蠟漬（世界座標）。holes＝[(孔心, 孔半寬, 孔半高, 往下流多長)]：
    孔邊一圈被蜂膠糊成黑褐、發亮 → 外圈蠟黃 → 邊緣散成一點點；下面幾道往下流的痕。"""
    N, L, B, c = Q._bc_src(m); pos = N.new('ShaderNodeNewGeometry').outputs['Position']; M = lambda op, a, b=None, cl=False: K.mth(N, L, op, a, b, cl)
    nl = B.inputs['Normal'].links[0].from_socket if B.inputs['Normal'].links else None
    rg = B.inputs['Roughness']; rg0 = rg.links[0].from_socket if rg.links else rg.default_value
    wob = M('MULTIPLY', M('SUBTRACT', K.nz(N, L, 34, 5, .7, None, pos), .5), .07); wob2 = M('MULTIPLY', M('SUBTRACT', K.nz(N, L, 9, 3, .5, None, pos), .5), .05); near, ring, drip = None, None, None
    mx = lambda a, b: b if a is None else M('MAXIMUM', a, b)
    for p, hw, hh, ln in holes:
        q = N.new('ShaderNodeSeparateXYZ'); L.new(Q._vm(N, L, 'SUBTRACT', pos, tuple(p)), q.inputs[0])
        lat = M('SQRT', M('ADD', M('MULTIPLY', q.outputs[0], q.outputs[0]), M('MULTIPLY', M('MULTIPLY', q.outputs[1], q.outputs[1]), .35)))
        dx, dz = M('MAXIMUM', M('SUBTRACT', lat, hw), 0), M('MAXIMUM', M('SUBTRACT', M('ABSOLUTE', q.outputs[2]), hh), 0)
        d = M('ADD', M('SQRT', M('ADD', M('MULTIPLY', dx, dx), M('MULTIPLY', dz, dz))), M('ADD', wob, wob2)); front = M('SUBTRACT', 1, K.mask(N, L, q.outputs[1], .12, .16))
        near = mx(near, M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, d, .0, .009)), front)); ring = mx(ring, M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, d, .008 * min(1, .3 + hw * 33), .05 * min(1, .3 + hw * 33))), front))
        below = M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, q.outputs[2], -.02, .0)), K.mask(N, L, M('ADD', q.outputs[2], M('MULTIPLY', K.nz(N, L, 1, 3, .5, (55, 55, 2), pos), ln * .8)), -ln * .6, -ln * .1))
        dr = M('MULTIPLY', M('MULTIPLY', below, M('SUBTRACT', 1, K.mask(N, L, lat, hw + .004, hw + .028))), K.mask(N, L, K.nz(N, L, 1, 3, .5, (75, 75, 2.2), pos), .36, .5)); drip = mx(drip, M('MULTIPLY', dr, front))
    spk = K.mask(N, L, K.nz(N, L, 60, 5, .7, None, pos), .42, .6); wm = M('MULTIPLY', M('MAXIMUM', M('MULTIPLY', ring, M('ADD', .3, M('MULTIPLY', spk, .7))), M('MULTIPLY', drip, 1.)), amt, True)
    cw = K.ramp(N, L, K.nz(N, L, 28, 5, .65, None, pos), [(.3, col[1]), (.68, col[2])]); c = K.mix(N, L, M('MULTIPLY', wm, .9), c, cw); c = K.mix(N, L, M('MULTIPLY', near, .8 * amt, True), c, col[0]); L.new(c, B.inputs['Base Color'])
    L.new(M('SUBTRACT', rg0, M('MULTIPLY', M('MAXIMUM', wm, near), .4)), rg); L.new(K.bump(N, L, M('MULTIPLY', wm, M('ADD', .6, K.nz(N, L, 90, 3, .6, None, pos))), .55, .003, nl), B.inputs['Normal'])


# ============ 幾何 ============
class Log:
    """中空老圓木：局部 Z＝樹心，z 從 0 到 H。surf(a, z) 給表面上的點和朝外方向，其他零件（泥、箍、蜂口）都貼著它做。"""
    def __init__(s, H, R0, R1, seed, bark=None, cracks=(), knots=(), lobes=.05, bend=.0, bth=.007, flare=0.):
        s.H, s.R0, s.R1, s.sd, s.bark, s.cracks, s.knots, s.lobes, s.bend, s.bth, s.flare = H, R0, R1, seed, bark, cracks, knots, lobes, bend, bth, flare
    def bk(s, a, z): return s.bark(a, z) if s.bark else 0.
    def path(s, cr, z): return cr[0] + .10 * fb(V(z * 3.1, s.sd, cr[0]), 1, 3)
    def r(s, a, z, crack=True):
        c, q = math.cos(a), math.sin(a); t = z / s.H
        r = (s.R0 + (s.R1 - s.R0) * t) * (1 + s.lobes * fb(V(c * .9, q * .9, z * 1.3 + s.sd), 1, 3)) + s.flare * (1 - sm(t, 0, .3))
        r += .0045 * fb(V(c * 5, q * 5, z * 1.7 + s.sd), 1, 3)
        for ka, kz, kr, kh in s.knots: r += kh * math.exp(-((adiff(a, ka) * r) ** 2 + (z - kz) ** 2) / kr ** 2)
        b = s.bk(a, z); r += s.bth * sm(b, .35, .6) * (1 + .5 * fb(V(c * 9, q * 9, z * 4 + s.sd), 1, 2))
        if crack:
            for cr in s.cracks:
                ca, z0, z1, w, dp = cr; f = math.sin(math.pi * max(0, min(1, (z - z0) / (z1 - z0)))) ** .6 if z0 < z < z1 else 0
                if f > .02:
                    d = abs(adiff(a, s.path(cr, z))) * r / (w * f)
                    if d < 1: r -= dp * f * (1 - d ** 1.4)
        return r
    def kv(s, a, z):
        return max([0.] + [1 - .5 * math.sqrt((adiff(a, k[0]) * s.R0) ** 2 * 1.15 + ((z - k[1]) * .72) ** 2) / k[2] for k in s.knots])
    def ax(s, z): t = z / s.H; return V(s.bend * math.sin(math.pi * t), .4 * s.bend * math.sin(2.2 * t), 0)
    def surf(s, a, z, h=0., crack=False, smooth=False):
        if smooth: bt, s.bth = s.bth, 0.; R = s.r(a, z, crack) + bt * .75 + h; s.bth = bt
        else: R = s.r(a, z, crack) + h
        return s.ax(z) + V(math.cos(a) * R, math.sin(a) * R, z)
    def mesh(s, name, mat, nu=96, nv=52, tv=.5, ends=('flat', 'flat'), wall=.045, deep=.02):
        """ends：flat 實心鋸面；open 中空（留 wall 厚的一圈，往裡凹 deep）。"""
        g = G().layers('tv', 'bk', 'en', 'inn', 'kv'); A = [(2 * math.pi * i / nu, None, 0.) for i in range(nu)]
        for cr in s.cracks:
            w = cr[3] / s.R0; A = [x for x in A if abs(adiff(x[0], cr[0])) > w * 1.9] + [(cr[0] + k * w, cr, k * w) for k in (-1.6, -1.02, -.6, -.25, .25, .6, 1.02, 1.6)]
        A.sort(key=lambda x: x[0] % (2 * math.pi)); rings = []
        def ang(x, z):
            if x[1]: return s.path(x[1], z) + x[2]
            a = x[0]
            for cr in s.cracks: a += (s.path(cr, z) - cr[0]) * math.exp(-(adiff(x[0], cr[0]) / .35) ** 2)
            return a
        zs = [0, .004] + [s.H * k / nv for k in range(1, nv)] + [s.H - .004, s.H]
        cut = lambda a, e: .0006 * fb(V(math.cos(a) * 3, math.sin(a) * 3, e * 7 + s.sd), 1, 3)      # 鋸面不是完全平
        for i, z in enumerate(zs):
            e = i in (0, len(zs) - 1); ring = []
            for x in A:
                a = ang(x, z); zz = z + (cut(a, i) if i in (0, 1, len(zs) - 1, len(zs) - 2) else 0); r = s.r(a, z) - (.004 if e else 0); ring.append(g.v(s.ax(z) + V(math.cos(a) * r, math.sin(a) * r, zz), tv=tv, bk=s.bk(a, z), en=0., kv=s.kv(a, z)))
            rings.append(ring)
        g.loft(rings)
        for e, (kind, ring, z, sg) in enumerate(((ends[0], rings[0], 0, 1), (ends[1], rings[-1], s.H, -1))):
            c = s.ax(z); prev = [g.v(v.co, tv=tv, en=1.) for v in ring]; n = len(ring); chain = [ring, prev]; mk = lambda k, dz, **kw: [g.v(c + V((v.co.x - c.x) * k, (v.co.y - c.y) * k, z + dz + .0004 * fb(V((v.co.x - c.x) * k * 22, (v.co.y - c.y) * k * 22, e * 5 + s.sd), 1, 2)), tv=tv, **kw) for v in ring]
            if kind == 'flat':
                for k in (.8, .6, .4, .2): chain.append(mk(k, 0, en=1.))
                g.loft(chain[1:] if sg < 0 else [q[::-1] for q in chain[1:]]); cc = g.v(c + V(0, 0, z), tv=tv, en=1.); last = chain[-1]
                for i in range(n): g.f(last[i], last[(i + 1) % n], cc)
            else:
                kw_ = 1 - wall / s.R0; chain += [mk((1 + kw_) / 2, 0, en=1.), mk(kw_ + .02, 0, en=1.), mk(kw_, sg * .006, en=.6, inn=.3), mk(kw_ - .02, sg * deep, inn=.8)]
                g.loft(chain[1:]); g.f(*chain[-1])
        bmesh.ops.remove_doubles(g.bm, verts=g.bm.verts, dist=1e-5)
        return g.obj(name, mat)


def plank(name, w, h, t, mat, seed, M=None, nx=5, dz=.06, cup=.0, warp=.004, wear=1., xl=None, xr=None, ends=.004, tv=None, ch0=.0035):
    """舊木板：局部 Z＝木紋、X＝寬、−Y＝正面，z 從 −h/2 到 h/2。xl/xr(z) 可給左右邊界（圓蓋板、斜邊）。
    稜邊磨圓、一段一段缺，板面微翹，兩頭鋸得不齊。"""
    rr = random.Random(seed * 7.77); tv = rr.random() if tv is None else tv; g = G().layers('tv', 'en'); sd = rr.uniform(0, 99); xl, xr = xl or (lambda z: -w / 2), xr or (lambda z: w / 2)
    nz = max(3, int(h / dz)); zs = [-h / 2 + h * k / nz for k in range(nz + 1)]; zs = [zs[0], zs[0] + .004] + zs[1:-1] + [zs[-1] - .004, zs[-1]]; rings = []; tw = rr.uniform(-1, 1) * warp; bw = rr.uniform(-1, 1) * warp
    for i, z in enumerate(zs):
        e = i in (0, len(zs) - 1); a, b = xl(z), xr(z); ch = lambda k: (ch0 + .006 * max(0, fb(V(z * 7 + k * 31, sd, 0), 1, 3)) * wear) * (1.7 if e else 1); ring = []
        c0, c1 = min(ch(0), (b - a) * .3), min(ch(1), (b - a) * .3); th = t / 2 - ((.0035 if t > .0075 else t * .2) if e else 0); c0, c1 = min(c0, t * .4), min(c1, t * .4)
        X = [a + c0 + (b - a - c0 - c1) * k / nx for k in range(nx + 1)]; sec = [(x, -th) for x in X] + [(b, -th + c1), (b, th - c1)] + [(x, th) for x in X[::-1]] + [(a, th - c0), (a, -th + c0)]
        for x, y in sec:
            u = x / max(w, .01) * 2; yy = y + cup * (u * u - .33) + tw * u * z / h * 2 + bw * math.cos(math.pi * z / h) + .0011 * fb(V(x * 22, y * 9 + sd, z * 5), 1, 2)
            ring.append(g.v((x, yy, z + (ends * fb(V(x * 18, sd, i > 2), 1, 2) if i < 2 or i > len(zs) - 3 else 0)), tv=tv))
        rings.append(ring)
    g.loft(rings); g.f(*rings[0][::-1]); g.f(*rings[-1]); o = g.obj(name, mat, True, M); Q.sharp_by_angle(o, 30); return o


def timber(name, p0, p1, w, h, mat, seed, up=(0, -1, 0), ch=.018, step=.13, bend=.006, crack=1., ns=3):
    """斧頭削方的木料：四個面微鼓、稜角有寬有窄地削掉一條、整根微彎；正面一道順著木紋走的乾裂。局部 Z＝木紋。"""
    rr = random.Random(seed * 3.3); p0, p1 = Vector(p0), Vector(p1); H = (p1 - p0).length; sd = rr.uniform(0, 99); tv = rr.random(); g = G().layers('tv')
    n = max(3, int(H / step)); zs = [0, .006] + [H * k / n for k in range(1, n)] + [H - .006, H]; rings = []; ba = rr.uniform(0, 6.3); xc = rr.uniform(-.3, .3)
    for i, z in enumerate(zs):
        e = i in (0, len(zs) - 1); t = z / H; a = w / 2 * (1 + .035 * fb(V(z * 1.7, sd, 0), 1, 2)) - .004 * e; b = h / 2 * (1 + .035 * fb(V(z * 1.7, sd, 7), 1, 2)) - .004 * e
        c = [ch * (1 + .9 * fb(V(z * 3.1 + 17 * q, sd, 3), 1, 3)) * (1.25 if e else 1) for q in range(4)]; bo = bend * math.sin(math.pi * t); ox, oy = bo * math.cos(ba), bo * math.sin(ba)
        wd = min(1, 2.6 * max(0, fb(V(z * 1.5, sd, 11), 1, 2) - .02)) * crack * sm(t, 0, .06) * sm(1 - t, 0, .06); xx = (xc + .22 * fb(V(z * 1.1, sd, 5), 1, 3)) * a
        fr = [(-a + c[0], -b), (xx - .003 - .005 * wd, -b), (xx, -b + .026 * wd), (xx + .003 + .005 * wd, -b), (a - c[1], -b)]
        def side(x0, y0, x1, y1): return [(x0 + (x1 - x0) * k / ns, y0 + (y1 - y0) * k / ns) for k in range(ns + 1)]
        sec = fr + side(a, -b + c[1], a, b - c[2]) + side(a - c[2], b, -a + c[3], b) + side(-a, b - c[3], -a, -b + c[0])
        ring = []
        for x, y in sec:
            q = .0035 * fb(V(x * 14 + sd, y * 14, z * 3.5), 1, 3); ring.append(g.v((x * (1 + q / a) + ox, y * (1 + q / b) + oy, z), tv=tv))
        rings.append(ring)
    g.loft(rings); g.f(*rings[0][::-1]); g.f(*rings[-1]); o = g.obj(name, mat, True, place(p0, p1 - p0, up)); Q.sharp_by_angle(o, 32); return o


def pole(name, p0, p1, r0, r1, mat, seed, nu=12, step=.13, bend=.012, bumps=3):
    """去皮的小圓木：微彎、粗細不勻、幾個枝節疙瘩，兩頭鋸平看得到年輪。"""
    rr = random.Random(seed * 1.9); p0, p1 = Vector(p0), Vector(p1); H = (p1 - p0).length; sd = rr.uniform(0, 99); tv = rr.random(); g = G().layers('tv', 'en', 'bk', 'inn', 'kv'); n = max(4, int(H / step)); ba = rr.uniform(0, 6.3)
    kn = [(rr.uniform(.08, .92) * H, rr.uniform(0, 6.3), rr.uniform(.12, .25)) for _ in range(bumps)]; zs = sorted({round(H * k / n, 4) for k in range(n + 1)} | {round(z, 4) for z, _, _ in kn}); rings = []
    for z in zs:
        t = z / H; r = (r0 + (r1 - r0) * t) * (1 + .08 * fb(V(z * 1.8, sd, 1), 1, 2)); b = bend * math.sin(math.pi * t) + .006 * fb(V(z * 1.4, sd, 9), 1, 2); ring = []
        for k in range(nu):
            a = 2 * math.pi * k / nu; q = r * (1 + .05 * fb(V(math.cos(a) * 1.3 + sd, math.sin(a) * 1.3, z * .9), 1, 3) + sum(h * math.exp(-((z - kz) / .035) ** 2 - (adiff(a, ka) / .5) ** 2) for kz, ka, h in kn))
            ring.append(g.v((q * math.cos(a) + b * math.cos(ba), q * math.sin(a) + b * math.sin(ba), z), tv=tv))
        rings.append(ring)
    g.loft(rings)
    for ring, s in ((rings[0], -1), (rings[-1], 1)):                                 # 端面另外一圈頂點，年輪才不會染到側面
        cap = [g.v(v.co, tv=tv, en=1.) for v in ring]; g.f(*(cap if s > 0 else cap[::-1]))
    o = g.obj(name, mat, True, Matrix.Translation(p0) @ (p1 - p0).to_track_quat('Z', 'Y').to_matrix().to_4x4()); bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update(); fl = []                    # 側面是開口的管子，自動算法線會隨機翻到裡面：照離中心的方向逐面定
    for q in bm.faces:
        c = q.calc_center_median(); t = c.z / H; b = bend * math.sin(math.pi * t); d = V(c.x - b * math.cos(ba), c.y - b * math.sin(ba), 0)
        if (q.normal.dot(d) if len(q.verts) == 4 else q.normal.z * (1 if t > .5 else -1)) < 0: fl.append(q)
    bmesh.ops.reverse_faces(bm, faces=fl); bm.to_mesh(o.data); bm.free(); Q.sharp_by_angle(o, 45); return o


def tile_age(m, amt=1.):
    """近看的瓦：一塊塊褪白、黑色水斑、灰白地衣斑、溝邊和下緣的苔。疊在 Q.clay_tile 後面（那個材質是給整片屋頂看的，貼近看太乾淨）。"""
    N, L, B, c = Q._bc_src(m); A = lambda q: (lambda a: (setattr(a, 'attribute_name', q), a.outputs['Fac'])[1])(N.new('ShaderNodeAttribute')); M = lambda op, a, b=None, q=False: K.mth(N, L, op, a, b, q)
    of = N.new('ShaderNodeCombineXYZ'); [L.new(M('MULTIPLY', A('tr'), q), of.inputs[i]) for i, q in enumerate((11.3, 5.9, 8.7))]; pos = Q._vm(N, L, 'ADD', N.new('ShaderNodeNewGeometry').outputs['Position'], of.outputs[0]); n = lambda s, d, r: K.nz(N, L, s, d, r, None, pos)      # 每片瓦自己的斑，接縫兩邊對不起來才看得出是一片片
    c = K.mix(N, L, 1, c, K.ramp(N, L, A('tr'), [(0, (.62, .63, .66)), (.4, (.92, .92, .92)), (.7, (1.12, 1.1, 1.06)), (1, (1.5, 1.44, 1.34))]), 'MULTIPLY')
    c = K.mix(N, L, 1, c, (.50, .49, .48), 'MULTIPLY'); c = K.mix(N, L, 1, c, K.ramp(N, L, n(48, 6, .72), [(.3, (.55, .54, .53)), (.5, (1, 1, 1)), (.7, (1.55, 1.5, 1.4))]), 'MULTIPLY')
    c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(15, 5, .68), .48, .62), .5 * amt), c, (.17, .165, .15)); c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(21, 5, .7), .54, .66), .75 * amt), c, (.022, .021, .02))
    li = M('MULTIPLY', K.mask(N, L, n(50, 5, .68), .55, .59), K.mask(N, L, n(7, 3, .6), .44, .56)); c = K.mix(N, L, M('MULTIPLY', li, .8 * amt), c, K.ramp(N, L, n(120, 2, .5), [(.35, (.20, .20, .165)), (.65, (.36, .355, .30))]))
    ed = M('MAXIMUM', M('SUBTRACT', 1, K.mask(N, L, A('tl'), .0, .06)), K.mask(N, L, A('tu'), .86, 1.)); c = K.mix(N, L, M('MULTIPLY', ed, .6), c, (.028, .026, .023))      # 瓦邊、下緣積髒
    up = K.mask(N, L, K._sep_z(N, L, N.new('ShaderNodeNewGeometry').outputs['Normal']), -.1, .5); mo = M('MULTIPLY', M('MULTIPLY', K.mask(N, L, M('ADD', n(9, 5, .7), M('MULTIPLY', n(60, 3, .6), .12)), .6, .7), up), .85 * amt); c = K.mix(N, L, mo, c, K.ramp(N, L, n(85, 3, .6), [(.3, (.03, .036, .01)), (.7, (.105, .11, .032))]))
    L.new(c, B.inputs['Base Color']); nl = B.inputs['Normal'].links[0].from_socket; h = M('ADD', M('ADD', n(48, 6, .72), M('MULTIPLY', li, .5)), M('MULTIPLY', mo, .9)); L.new(K.bump(N, L, h, .6, .003, nl), B.inputs['Normal']); return m


def rot_to(d, up=(0, 0, 1)):
    """把局部 Z 轉到 d，局部 −Y（正面）盡量朝 up。"""
    z = Vector(d).normalized(); y = -(Vector(up) - z * Vector(up).dot(z)).normalized(); x = y.cross(z); return Matrix((x, y, z)).transposed().to_4x4()


def place(c, d, up=(0, 0, 1)): return Matrix.Translation(Vector(c)) @ rot_to(d, up)


def patch(name, S, nu, nv, h, mat, tv=.5, sink=.003):
    """貼在別的表面上的一片泥：S(u, v) 回傳（點, 朝外），h(u, v) 是厚度（≤0 的地方沒有泥，邊緣沉進表面下）。"""
    g = G().layers('tv'); vs, hs = {}, {}
    for j in range(nv + 1):
        for i in range(nu + 1):
            p, n = S(i / nu, j / nv); q = h(i / nu, j / nv); hs[i, j] = q; vs[i, j] = g.v(p + n * max(q, -sink), tv=tv)
    for j in range(nv):
        for i in range(nu):
            k = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            if max(hs[q] for q in k) > 0: g.f(*(vs[q] for q in k))
    o = g.obj(name, mat); ps = o.data.polygons; tot = 0.                              # 單層片：整片朝外（recalc 對開口的片可能整片翻到裡面）
    for q in ps:
        c = q.center; k = min(((i / 6, j / 6) for i in range(7) for j in range(7)), key=lambda t: (S(*t)[0] - c).length_squared) if len(ps) < 60 or q.index % 23 == 0 else None
        if k: tot += q.normal.dot(S(*k)[1])
    if tot < 0: o.data.flip_normals()
    return o


def flake(name, L, a, z, w, l, seed, mat, lift=.012, th=.0045, nu=6, nv=10):
    """一片翹起來的老樹皮，貼在圓木 L 上：中間貼著、邊緣和下端翹開，邊不整齊。"""
    rr = random.Random(seed); g = G().layers('tv', 'bk'); V_ = {}; sd = rr.uniform(0, 99); tv = rr.random(); lo, hi = rr.uniform(.4, 1.3), rr.uniform(.2, .9); sk = rr.uniform(-.25, .25)
    for s_ in (0, 1):
        for j in range(nv + 1):
            for i in range(nu + 1):
                u, v = i / nu * 2 - 1, j / nv; e = 1 - .55 * abs(2 * v - 1) ** 2.2 + .28 * fb(V(v * 5, sd, u > 0), 1, 3); aa = a + (u * w / 2 * e + sk * (v - .5) * l * .5) / L.R0
                zz = z + (v - .5) * l + .012 * fb(V(u * 5, sd, v > .5), 1, 2) * (abs(2 * v - 1) ** 3); up = lift * (lo * sm(1 - v, .55, 1) + hi * sm(v, .7, 1) + .22 * u ** 4) + .0014 * fb(V(u * 3, v * 4, sd), 1, 2)
                p = L.surf(aa, max(.004, min(L.H - .004, zz)), smooth=True, h=.002 + up + s_ * th * (.45 if i in (0, nu) or j in (0, nv) else 1)); V_[s_, i, j] = g.v(p, tv=tv, bk=1.)
    for j in range(nv):
        for i in range(nu): g.f(V_[1, i, j], V_[1, i + 1, j], V_[1, i + 1, j + 1], V_[1, i, j + 1]); g.f(V_[0, i, j + 1], V_[0, i + 1, j + 1], V_[0, i + 1, j], V_[0, i, j])
        g.f(V_[0, 0, j], V_[1, 0, j], V_[1, 0, j + 1], V_[0, 0, j + 1]); g.f(V_[1, nu, j], V_[0, nu, j], V_[0, nu, j + 1], V_[1, nu, j + 1])
    for i in range(nu): g.f(V_[0, i, 0], V_[0, i + 1, 0], V_[1, i + 1, 0], V_[1, i, 0]); g.f(V_[1, i, nv], V_[1, i + 1, nv], V_[0, i + 1, nv], V_[0, i, nv])
    return g.obj(name, mat)


def branch(name, p0, p1, r0, r1, mat, seed, bark=.9, nu=14, bumps=3, bend=.006):
    """帶皮的樹枝料：微彎、幾個枝節疙瘩，兩頭鋸平。"""
    rr = random.Random(seed); p0, p1 = Vector(p0), Vector(p1); H = (p1 - p0).length
    L = Log(H, r0, r1, seed * 1.7, bark=lambda a, z: bark + .9 * fb(V(math.cos(a), math.sin(a), z * 5 + seed), 1, 3), knots=[(rr.uniform(0, 6.3), rr.uniform(.15, .9) * H, r0 * .55, r0 * .35) for _ in range(bumps)], lobes=.12, bend=bend, bth=.0022)
    o = L.mesh(name, mat, nu=nu, nv=max(6, int(H / .022)), tv=rr.random()); d = (p1 - p0).normalized(); o.matrix_world = Matrix.Translation(p0) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(rr.uniform(0, 6), 4, 'Z'); return o


def xlash(name, c, a, b_, ra, rb, mat, r=.0055, turns=3, seed=1, side=None, sep=None):
    """兩根料交叉處的十字綁：兩個斜向各繞幾圈，沿兩根料的外輪廓勒緊。side＝從 a 料指向 b 料的方向。"""
    a, b_ = Vector(a).normalized(), Vector(b_).normalized(); ex = Vector(side).normalized() if side else a.cross(b_).normalized(); out = []; hx = (((ra + rb) if sep is None else sep) + ra + rb) / 2 + r * .6
    for sg in (-1, 1):
        d = (a + b_ * sg).normalized(); n = ex.cross(d).normalized()
        for k in range(turns):
            off = (k - (turns - 1) / 2) * r * 2.05; pts = []; ha = math.sqrt(max(1e-5, (ra * 1.22) ** 2 - off ** 2)); hb = math.sqrt(max(1e-5, (rb * 1.22) ** 2 - off ** 2))
            for q in range(33):
                t = 2 * math.pi * q / 32; w = math.cos(t); wid = ((ha if w < 0 else hb) * (1.02 - .3 * math.exp(-(w / .45) ** 2)) + r); pts.append(Vector(c) + ex * (w * (hx + r * .9 * (sg > 0))) + d * (math.copysign(abs(math.sin(t)) ** .7, math.sin(t)) * wid) + n * off)
            out.append(rope(name, pts, r, mat, nu=4, seg=4, pitch=8., seed=seed + k + 10 * sg))
    return out


def knot(name, c, M, s, r, mat, seed=1):
    """繩結：三葉結的走法，縮成一團。"""
    pts = []
    for q in range(61):
        t = 2 * math.pi * q / 60; pts.append(Vector(c) + M @ (V(math.sin(t) + 2 * math.sin(2 * t), math.cos(t) - 2 * math.cos(2 * t), -1.5 * math.sin(3 * t)) * s / 3))
    return rope(name, pts, r, mat, nu=4, seg=5, seed=seed)


def ribbon(name, pts, nrm, w, t, mat, tv=.5):
    """扁竹片：沿路徑的矩形斷面，寬 w、厚 t；nrm(i) 給寬面朝外的方向。"""
    g = G().layers('tv', 'nd'); P_ = [Vector(p) for p in pts]; R_ = []; n = len(P_); acc = 0
    for i, p in enumerate(P_):
        if i: acc += (p - P_[i - 1]).length
        d = (P_[min(i + 1, n - 1)] - P_[max(i - 1, 0)]).normalized(); o = Vector(nrm(i)); o = (o - d * o.dot(d)).normalized(); s = d.cross(o); q = [(-w / 2, 0), (-w / 2, t * .5), (-w * .22, t), (w * .22, t), (w / 2, t * .5), (w / 2, 0)]
        R_.append([g.v(p + s * x + o * y, tv=tv, nd=acc) for x, y in q])
    g.loft(R_); g.f(*R_[0][::-1]); g.f(*R_[-1]); return g.obj(name, mat, True)


def cane_mat(name='QY03_Cane', col=((.11, .066, .02), (.29, .19, .06), (.47, .33, .12))):
    """劈開的竹片：順長度的細纖維、每 12 公分一個竹節（屬性 nd＝沿長度走了多遠），用久了發褐。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeTexCoord').outputs['Object']; A = lambda n: (lambda a: (setattr(a, 'attribute_name', n), a.outputs['Fac'])[1])(N.new('ShaderNodeAttribute'))
    s = K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', K.nz(N, L, 70, 4, .65, None, ob), .8), K.mth(N, L, 'MULTIPLY', A('tv'), .2)); c = K.ramp(N, L, s, [(.3, col[0]), (.5, col[1]), (.72, col[2])])
    fr = K.mth(N, L, 'ABSOLUTE', K.mth(N, L, 'SUBTRACT', K.mth(N, L, 'FRACT', K.mth(N, L, 'DIVIDE', K.mth(N, L, 'ADD', A('nd'), K.mth(N, L, 'MULTIPLY', A('tv'), .1)), .12)), .5)); c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mth(N, L, 'SUBTRACT', 1, K.mask(N, L, fr, .012, .035)), .75), c, (.06, .036, .016))
    c = K.mix(N, L, K.mth(N, L, 'MULTIPLY', K.mask(N, L, K.nz(N, L, 16, 4, .6, None, ob), .52, .7), .5), c, (.09, .07, .045)); L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .74; B.inputs['Specular IOR Level'].default_value = .3
    L.new(K.bump(N, L, K.nz(N, L, 150, 3, .6, None, ob), .35, .001), B.inputs['Normal']); return m


def frames(pts):
    """沿路徑平行移動的座標框，繩子不會突然扭一下。"""
    pts = [Vector(p) for p in pts]; n = len(pts); T = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]; u = T[0].orthogonal().normalized(); out = []
    for p, t in zip(pts, T): u = (u - t * u.dot(t)).normalized(); out.append((p, u, t.cross(u), t))
    return out


def resample(pts, step):
    pts = [Vector(p) for p in pts]; out = [pts[0]]; acc = 0.
    for a, b in zip(pts, pts[1:]):
        L_ = (b - a).length; k = step - acc
        while k <= L_: out.append(a.lerp(b, k / L_)); k += step
        acc = (acc + L_) % step
    if (out[-1] - pts[-1]).length > step * .3: out.append(pts[-1])
    return out


def rope(name, pts, r, mat, plies=3, pitch=6., nu=5, seg=7, seed=1, fuzz=0., taper=False):
    """三股搓的草繩：每股自己一條螺旋，股和股之間有溝；fuzz＝每公分幾根岔出來的草。"""
    rr = random.Random(seed); step = r * pitch / seg; P = frames(resample(pts, step)); g = G().layers('tv', 'ra', 'rb', 'rl'); rs = r * (.56 if plies == 3 else .54); off = r - rs      # ra／rb／rl＝這一股自己的座標（麻繩材質拿來畫纖維）
    for k in range(plies):
        tv = rr.random(); rings = []
        for i, (p, u, v, t) in enumerate(P):
            e = min(1, min(i, len(P) - 1 - i) / 4 + .35) if taper else 1.; a = 2 * math.pi * (i / seg + k / plies); c = p + (u * math.cos(a) + v * math.sin(a)) * off * e; rk = rs * e * (1 + .12 * fb(V(i * .3, k * 9, seed), 1, 2))
            rings.append([g.v(c + (u * math.cos(b) + v * math.sin(b)) * rk, tv=tv, ra=math.cos(b - i * step / r * .55), rb=math.sin(b - i * step / r * .55), rl=i * step + k) for b in (2 * math.pi * q / nu for q in range(nu))])
        g.loft(rings); g.f(*rings[0][::-1]); g.f(*rings[-1])
    o = g.obj(name, mat); return o


def straws(name, items, mat):
    """散草：items＝[(起點, 終點, 半寬)]，一條扁片。"""
    b = bmesh.new(); tv = []; rr = random.Random(5)
    for p0, p1, r in items: Q.ribbon_strand(b, Vector(p0), Vector(p1), r); tv += [rr.random()] * 4
    o = K.mesh_obj(b, name, mat); Q.set_attr(o, 'tv', tv); return o


def tile(name, w, l, arch, t, mat, seed, M, broken=0., nu=10, nv=6):
    """一片小青瓦：局部 X＝寬、Y＝長（−Y 是露出來的下緣）、拱面朝 +Z。頂點屬性照 Q.clay_tile。"""
    rr = random.Random(seed); g = G().layers('tv', 'tr', 'tl', 'tu', 'ch'); tv, tr = rr.random(), rr.random(); sd = rr.uniform(0, 99); V_ = {}; wp = rr.uniform(-.003, .003); cut = rr.uniform(.55, .8), rr.uniform(.2, .5) * rr.choice((-1, 1))
    for s_ in (0, 1):
        for j in range(nv + 1):
            for i in range(nu + 1):
                u, v = i / nu * 2 - 1, j / nv
                if broken: v = min(v, cut[0] + cut[1] * u * broken)
                ed = i in (0, nu) or j in (0, nv); ck = .0035 * max(0, fb(V(u * 4, v * 6, sd), 1, 3)) * ed
                x = u * w / 2 * (1 - .06 * v) * (1 - ck * 3); y = (v - .5) * l + (ck * 2 if j == 0 else 0); a = u * 1.05; z = arch * (math.cos(a) - math.cos(1.05)) / (1 - math.cos(1.05)) + (s_ - .5) * t * (.6 if ed else 1) + wp * u * (2 * v - 1) + .0012 * fb(V(u * 3, v * 4, sd), 1, 2)
                V_[s_, i, j] = g.v((x + (s_ - .5) * t * math.sin(a) * .8, y, z), tv=tv, tr=tr, tl=v, tu=abs(u), ch=0.)
    for j in range(nv):
        for i in range(nu): g.f(V_[1, i, j], V_[1, i + 1, j], V_[1, i + 1, j + 1], V_[1, i, j + 1]); g.f(V_[0, i, j + 1], V_[0, i + 1, j + 1], V_[0, i + 1, j], V_[0, i, j])
        g.f(V_[0, 0, j], V_[1, 0, j], V_[1, 0, j + 1], V_[0, 0, j + 1]); g.f(V_[1, nu, j], V_[0, nu, j], V_[0, nu, j + 1], V_[1, nu, j + 1])
    for i in range(nu): g.f(V_[0, i, 0], V_[0, i + 1, 0], V_[1, i + 1, 0], V_[1, i, 0]); g.f(V_[1, i, nv], V_[1, i + 1, nv], V_[0, i + 1, nv], V_[0, i, nv])
    o = g.obj(name, mat, True, M); Q.sharp_by_angle(o, 45); return o


def bark_piece(name, w, l, mat, seed, M, drop=lambda x, y: 0., curl=.012, th=.007, nu=22, nv=16, tear=1.):
    """一片壓平的杉樹皮：局部 X＝橫過纖維、Y＝順纖維；兩側捲起，兩頭撕得長短不一。drop(x, y)＝往下垂多少。"""
    rr = random.Random(seed); g = G().layers('tv'); V_ = {}; sd = rr.uniform(0, 99); tv = rr.random()
    def cuts():
        o = []
        while len(o) <= nu: o += [rr.choice((0, .006, .014, .026, .04)) * rr.uniform(.6, 1.) * tear] * rr.randint(1, 3)
        return o
    c0, c1 = cuts(), cuts(); lf = [rr.uniform(0, .01) for _ in range(nu + 1)]
    for s_ in (0, 1):
        for j in range(nv + 1):
            for i in range(nu + 1):
                u, v = i / nu * 2 - 1, j / nv; ra, rb = c0[i] * (1 - sm(v, 0, .12)), c1[i] * sm(v, .88, 1)
                x = u * w / 2 * (1 + .05 * fb(V(sd, v * 3, 1), 1, 2)) ; y = -l / 2 + v * l + ra - rb + .006 * fb(V(sd, u * 6, v > .5), 1, 2) * (j in (0, nv))
                z = curl * abs(u) ** 3 + .006 * fb(V(sd, u * 4, v * 1.3), 1, 2) + .0025 * fb(V(sd, u * 15, v * 3), 1, 2) + (s_ - .5) * th + (lf[i] * (sm(v, .85, 1) + 1 - sm(v, 0, .15))) - drop(x, y)
                V_[s_, i, j] = g.v((x, y, z), tv=tv)
    for j in range(nv):
        for i in range(nu): g.f(V_[1, i, j], V_[1, i + 1, j], V_[1, i + 1, j + 1], V_[1, i, j + 1]); g.f(V_[0, i, j + 1], V_[0, i + 1, j + 1], V_[0, i + 1, j], V_[0, i, j])
        g.f(V_[0, 0, j], V_[1, 0, j], V_[1, 0, j + 1], V_[0, 0, j + 1]); g.f(V_[1, nu, j], V_[0, nu, j], V_[0, nu, j + 1], V_[1, nu, j + 1])
    for i in range(nu): g.f(V_[0, i, 0], V_[0, i + 1, 0], V_[1, i + 1, 0], V_[1, i, 0]); g.f(V_[1, i, nv], V_[1, i + 1, nv], V_[0, i + 1, nv], V_[0, i, nv])
    return g.obj(name, mat, True, M)


def stone(name, c, s, seed, mat, rot=0., cuts=5, rnd=3., tv=None, tilt=(0, 0), n=10, flat=1.):
    """院子裡撿的石頭：圓鈍的扁塊，幾個壓平的面、大中小三層起伏（rnd 越小越圓）。"""
    rr = random.Random(seed * 1.37); b = bmesh.new(); bmesh.ops.create_cube(b, size=2); bmesh.ops.subdivide_edges(b, edges=list(b.edges), cuts=n - 1, use_grid_fill=True); sd = V(seed * 3.1, seed * 1.7, seed * 5.3)
    pl = [(V(rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-.7, .7)).normalized(), rr.uniform(.8, .97)) for _ in range(cuts)]; mx = max(s)
    for v in b.verts:
        p = v.co.copy(); p = p / (abs(p.x) ** rnd + abs(p.y) ** rnd + abs(p.z) ** rnd) ** (1 / rnd)
        for q, d in pl:
            e = p.dot(q) - d
            if e > 0: p -= q * e * .8
        w = V(p.x * s[0], p.y * s[1], p.z * s[2]) / 2; nn = V(p.x / s[0], p.y / s[1], p.z / s[2]).normalized(); w += nn * mx * (.036 * fb(w * 8 + sd, 1, 2) + .018 * fb(w * 26 + sd, 1, 3) + .009 * abs(fb(w * 60 + sd, 1, 2))); 
        if flat: t = s[2] / 2 * .9; w.z = w.z if abs(w.z) < t else math.copysign(t + (abs(w.z) - t) * .15, w.z)
        v.co = w
    o = K.mesh_obj(b, name, mat); Q.set_attr(o, 'tv', [rr.random() if tv is None else tv] * len(o.data.vertices)); Q.sharp_by_angle(o, 50); o.location = c; o.rotation_euler = (*tilt, rot); return o


def cutout(o, cutter):
    """用 cutter 在 o 上挖洞，洞壁是 cutter 的材質。"""
    bpy.context.view_layer.update(); md = o.modifiers.new('cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cutter; md.solver = 'EXACT'; md.use_self = True; b0 = Q.bounds([o])
    try: md.material_mode = 'TRANSFER'
    except (AttributeError, TypeError): pass
    from mathutils.kdtree import KDTree
    me = o.data; keep = {}; kd = KDTree(len(me.vertices)); [kd.insert(v.co, v.index) for v in me.vertices]; kd.balance()
    for nm in ('tv', 'bk', 'en', 'kv'):
        if nm in me.attributes: keep[nm] = [x.value for x in me.attributes[nm].data]
    n0 = len(o.data.polygons); Q.sel([o]); bpy.ops.object.modifier_apply(modifier='cut'); bpy.data.objects.remove(cutter); ix = [kd.find(v.co)[1] for v in o.data.vertices]
    for nm, vals in keep.items(): Q.set_attr(o, nm, [vals[i] for i in ix])
    lo_, hi_ = Q.bounds([o]); grew = max(max(b0[0][i] - lo_[i], hi_[i] - b0[1][i]) for i in range(3))
    if grew > .002: raise RuntimeError(f'挖洞失敗：{o.name} 長大了 {grew:.3f} m（模具被併進去）')
    print('CUT', o.name, n0, '->', len(o.data.polygons), [round(v, 3) for v in lo_], [round(v, 3) for v in hi_], flush=True); return o


def cull_hidden(objs, rays=90, far=.9, seed=4, only=None, gfar=None, big=1e9):
    """刪掉從外面怎麼看都看不到的面（箱子裡面、疊在一起的板、壓著的石頭）：每個面往半球射線，沒有一條出得去，而且隔壁的面也都出不去，才刪。貼圖留給看得到的面。"""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); VV, FF, own = [], [], []
    for o in objs:
        k = len(VV); mw = o.matrix_world; VV += [mw @ v.co for v in o.data.vertices]; FF += [[k + i for i in p.vertices] for p in o.data.polygons]
    T = BVHTree.FromPolygons(VV, FF); rr = random.Random(seed); D = [V(rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, 1)).normalized() for _ in range(rays)]; tot = n0 = 0
    def shut(c, n):
        for d in D:
            q = d if d.dot(n) > 0 else -d
            if d.dot(n) ** 2 < .0016 or (q.z < 0 and c.z / -q.z < (gfar or far)): continue                    # 太斜，或射到地面，都算看不到
            if T.ray_cast(c, q, far)[0] is None: return False
        return True
    for o in (objs if only is None else only):                                       # only＝只刪這幾件，其他的當遮擋物
        me = o.data; mw = o.matrix_world; R3 = mw.to_3x3().inverted().transposed(); hid = []
        for p in me.polygons:
            n = (R3 @ p.normal).normalized(); c0 = mw @ p.center; ok = c0.z < .004 and n.z < -.7; vs = [mw @ me.vertices[i].co for i in p.vertices]
            hid.append(ok or all(shut(c, n) for c in [c0 + n * .0008] + [c0.lerp(v, .7) + n * .0008 for v in vs[::max(1, len(vs) // 2)]]))
        n0 += len(hid)
        if not any(hid): continue
        b = bmesh.new(); b.from_mesh(me); b.faces.ensure_lookup_table(); dead = [f for f in b.faces if hid[f.index] and (f.calc_area() > big or all(hid[g.index] for e in f.edges for g in e.link_faces))]      # big：大面（整塊木板的背面）只看自己，不管隔壁
        tot += len(dead); bmesh.ops.delete(b, geom=dead, context='FACES'); b.to_mesh(me); b.free()
    print('CULL_HIDDEN', tot, '/', n0, flush=True)


def cutter(kind, M, a, b, d, mat, n=18):
    """kind：hole 橢圓孔（半寬 a、半高 b）、slot 圓角橫縫；沿局部 Z 深 d，稍微不規則。"""
    g = G(); rr = random.Random(a * 1e4 + b); ph = rr.uniform(0, 9); R_ = []
    for z, k in ((-.03, 1.), (d, .86)):
        ring = []
        for i in range(n):
            t = 2 * math.pi * i / n; e = 1. if kind == 'hole' else .45; c, s = math.cos(t), math.sin(t); w = 1 + .07 * math.sin(3 * t + ph) + .04 * math.sin(5 * t)
            ring.append(g.v((math.copysign(abs(c) ** e, c) * a * k * w, math.copysign(abs(s) ** e, s) * b * k * w, z)))
        R_.append(ring)
    g.loft(R_); g.f(*R_[0][::-1]); g.f(*R_[1]); return g.obj('Cutter', mat, False, M)


# ---------- 舊木頭的層次：稜角磨白、順紋的斑、接縫的黑垢（QY05 起用） ----------
def edge_wear(m, col, amt=.7, rad=.006, thr=(.90, .985)):
    """稜角被手摸、被撞掉表皮，露出淺色的木頭（用倒角法線和原法線的差找稜角）。"""
    N, L, B, c = Q._bc_src(m); M = lambda *a: K.mth(N, L, *a); bv = N.new('ShaderNodeBevel'); bv.samples = 6; bv.inputs['Radius'].default_value = rad
    ge = N.new('ShaderNodeNewGeometry'); d = Q._vm(N, L, 'DOT_PRODUCT', bv.outputs[0], ge.outputs['True Normal']); d = d.node.outputs['Value'] if hasattr(d, 'node') else d
    k = M('SUBTRACT', 1, K.mask(N, L, M('ADD', d, M('MULTIPLY', M('SUBTRACT', K.nz(N, L, 22, 5, .7, None, ge.outputs['Position']), .5), .16)), *thr)); k = M('MULTIPLY', k, amt)
    L.new(K.mix(N, L, k, c, K.mix(N, L, .55, K.mix(N, L, 1, c, (2.1, 1.9, 1.65), 'MULTIPLY'), col)), B.inputs['Base Color'])
    return m
def grime(m, dist=.045, amt=.8, col=(.30, .25, .21)):
    """板縫、木料交接的內角卡著灰和油垢，發黑（用 AO 找凹角，邊緣用雜點打散）。"""
    N, L, B, c = Q._bc_src(m); M = lambda *a: K.mth(N, L, *a); ao = N.new('ShaderNodeAmbientOcclusion'); ao.samples = 8; ao.inputs['Distance'].default_value = dist; ao.only_local = False
    p = N.new('ShaderNodeNewGeometry').outputs['Position']; k = M('SUBTRACT', 1, K.mask(N, L, M('ADD', ao.outputs['AO'], M('MULTIPLY', M('SUBTRACT', K.nz(N, L, 26, 5, .7, None, p), .5), .55)), .38, .92)); L.new(K.mix(N, L, M('MULTIPLY', k, amt), c, K.mix(N, L, 1, c, col, 'MULTIPLY')), B.inputs['Base Color']); return m
def fleck(m, col, amt=.6, dark=.5, ends=True):
    """順木紋一小條一小條磨掉表皮的淺色斑，和一片片吃進去的深色油垢：拉開明暗。"""
    N, L, B, c = Q._bc_src(m); M = lambda *a: K.mth(N, L, *a); ob = N.new('ShaderNodeTexCoord').outputs['Object']; oi = N.new('ShaderNodeObjectInfo'); off = N.new('ShaderNodeCombineXYZ'); L.new(M('MULTIPLY', oi.outputs['Random'], 17.), off.inputs[2]); p = Q._vm(N, L, 'ADD', ob, off.outputs[0])
    st = K.mask(N, L, K.nz(N, L, 1, 4, .6, (9, 9, 2.0), p), .50, .66); c = K.mix(N, L, M('MULTIPLY', st, dark), c, K.mix(N, L, 1, c, (.40, .35, .31), 'MULTIPLY'))
    k = M('MULTIPLY', K.mask(N, L, K.nz(N, L, 1, 4, .68, (120, 120, 13), p), .575, .66), K.mask(N, L, K.nz(N, L, 1, 3, .55, (8, 8, 3), p), .44, .60))
    if not ends: on = N.new('ShaderNodeSeparateXYZ'); L.new(ob.node.outputs['Normal'], on.inputs[0]); k = M('MULTIPLY', k, M('SUBTRACT', 1, K.mask(N, L, M('ABSOLUTE', on.outputs[2]), .5, .8)))
    L.new(K.mix(N, L, M('MULTIPLY', k, amt), c, col), B.inputs['Base Color']); return m
def polish(m, amt=.35):
    N, L, B, _ = Q._bc_src(m); r = B.inputs['Roughness']; r.default_value = max(.3, (r.default_value if not r.is_linked else .8) - amt); return m
def pits(m, amt=.7, col=(.30, .25, .21)):
    """順木紋的短暗痕：木頭表面細小的裂口和卡進去的髒。"""
    N, L, B, c = Q._bc_src(m); M = lambda *a: K.mth(N, L, *a); ob = N.new('ShaderNodeTexCoord').outputs['Object']; oi = N.new('ShaderNodeObjectInfo'); off = N.new('ShaderNodeCombineXYZ'); L.new(M('MULTIPLY', oi.outputs['Random'], 23.), off.inputs[2]); L.new(M('MULTIPLY', oi.outputs['Random'], 5.), off.inputs[0]); p = Q._vm(N, L, 'ADD', ob, off.outputs[0]); on = N.new('ShaderNodeSeparateXYZ'); L.new(ob.node.outputs['Normal'], on.inputs[0])
    k = M('MULTIPLY', M('MULTIPLY', K.mask(N, L, K.nz(N, L, 1, 3, .6, (170, 170, 8), p), .565, .64), K.mask(N, L, K.nz(N, L, 1, 3, .5, (11, 11, 3), p), .40, .56)), M('SUBTRACT', 1, K.mask(N, L, M('ABSOLUTE', on.outputs[2]), .5, .8))); L.new(K.mix(N, L, M('MULTIPLY', k, amt), c, K.mix(N, L, 1, c, col, 'MULTIPLY')), B.inputs['Base Color']); return m


def flat_merge(o, deg=3.2):
    """中距離版：先把平的、直的面併起來（不跨貼圖接縫），再交給一般減面。木板接縫上的點被鎖住，直接塌陷減不下來。"""
    n0 = Q.tris(o); bm = bmesh.new(); bm.from_mesh(o.data); L = bm.verts.layers.float.get('lk'); ok = lambda v: not L or round(v[L]) != 5                      # lk 5＝這一級也不准動
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(deg), use_dissolve_boundaries=False, verts=[v for v in bm.verts if ok(v)], edges=[e for e in bm.edges if ok(e.verts[0]) and ok(e.verts[1])], delimit={'UV', 'MATERIAL'})
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3]); bm.to_mesh(o.data); bm.free(); o.data.update(); print('LOD FLAT', n0, '→', Q.tris(o), flush=True)
