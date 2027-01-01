# QY10 醬缸台、臘味竿的零件：流釉陶缸、竹編斗笠蓋、拼板木蓋、亂石砌的牆面、臘肉、香腸、蘿蔔乾
#   頂點屬性：dv 繞缸的方向（公尺，第三軸是每只錯開的種子）、hz 高度 0–1、zm 高度（公尺）、cq 缺口座標、ly 臘肉由皮到瘦、lk 香腸節
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
import qy_common as Q
import qy03_parts as P
import bamboo_parts as BP
from qy_common import K
V, fb, sm = P.V, K.fb, P.sm


def _at(N, n, vec=False): a = N.new('ShaderNodeAttribute'); a.attribute_name = n; return a.outputs['Vector' if vec else 'Fac']


def spline(q, n):
    """把控制點接成平滑的輪廓（n＝段數）。"""
    q = [V(a, b, 0) for a, b in q]; q = [q[0] * 2 - q[1]] + q + [q[-1] * 2 - q[-2]]; out = []; m = len(q) - 3
    for i in range(n + 1):
        t = i / n * m; k = min(int(t), m - 1); f = t - k; a, b, c, d = q[k:k + 4]; p = .5 * ((2 * b) + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3); out.append((max(p.x, 0), p.y))
    return out


# ============ 材質 ============
def glaze(name, cols, band, drip, line=None, amber=0., gloss=.24, wear=1., clay=((.120, .070, .044), (.300, .195, .128))):
    """流釉的陶缸：cols＝底釉深／中／亮，band＝肩上一圈厚釉的顏色，drip＝(顏色, 多少, 流多長) 粗的一道道，line＝(顏色, 多少, 流多長) 細細的淺色流痕。
    再疊：順著流的細紋 → 琥珀色的薄釉 → 下半身磨掉的釉 → 鏽點 → 缺口露胎 → 圈足不上釉。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); M = lambda *a: K.mth(N, L, *a); p = N.new('ShaderNodeTexCoord').outputs['Object']; dv, hz, zm = _at(N, 'dv', True), _at(N, 'hz'), _at(N, 'zm'); n = lambda s, d, r, st=None: K.nz(N, L, s, d, r, st, p)
    w = N.new('ShaderNodeCombineXYZ'); L.new(M('MULTIPLY', M('SUBTRACT', n(11, 3, .5), .5), .030), w.inputs[0]); L.new(M('MULTIPLY', M('SUBTRACT', n(14, 3, .5), .5), .030), w.inputs[1]); dw = Q._vm(N, L, 'ADD', dv, w.outputs[0]); q = lambda s, d=2, r=.5: K.nz(N, L, s, d, r, None, dw)
    s = M('ADD', M('ADD', M('MULTIPLY', n(6.5, 5, .66), .45), M('MULTIPLY', q(38, 4, .7), .33)), M('MULTIPLY', n(75, 5, .74), .22)); c = K.ramp(N, L, s, [(.36, cols[0]), (.50, cols[1]), (.65, cols[2])])
    if amber: c = K.mix(N, L, M('MULTIPLY', M('MULTIPLY', K.mask(N, L, M('ADD', n(4.2, 4, .62), M('MULTIPLY', M('SUBTRACT', q(26, 3, .6), .5), .5)), .53, .66), K.mask(N, L, hz, .28, .60)), amber), c, K.ramp(N, L, n(40, 5, .7), [(.34, (.190, .072, .024)), (.66, (.450, .215, .085))]))
    ring = M('SINE', M('ADD', M('MULTIPLY', zm, 520.), M('MULTIPLY', n(5, 2, .5), 9.))); c = K.mix(N, L, 1, c, K.ramp(N, L, M('ADD', .5, M('MULTIPLY', ring, .5)), [(.0, (.95, .945, .94)), (1., (1.03, 1.03, 1.03))]), 'MULTIPLY')
    c = K.mix(N, L, M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, M('ADD', hz, M('MULTIPLY', M('SUBTRACT', n(9, 5, .7), .5), .35)), .02, .34)), .55), c, K.mix(N, L, 1, c, (.50, .44, .38), 'MULTIPLY'))      # 下面髒一圈
    H = M('MULTIPLY', 0., 0.)
    def flow(fr, thr, top, ln, off):
        """一道道往下流：哪裡有一道看 fr，流到多低看另一層慢的雜訊；末端圓圓的一滴。"""
        v_ = Q._vm(N, L, 'ADD', dw, (off, off * .7, off * 1.3)); a = K.nz(N, L, fr, 1, .4, None, v_); b = K.nz(N, L, fr * .45, 2, .6, None, Q._vm(N, L, 'ADD', v_, (3.1, 7.7, 1.9))); e = M('SUBTRACT', top, M('MULTIPLY', K.mask(N, L, b, .30, .72), ln)); t = K.mask(N, L, M('SUBTRACT', hz, e), 0., .10); th = M('ADD', thr, M('MULTIPLY', M('SUBTRACT', 1, t), .10))
        return M('MULTIPLY', K.mask(N, L, M('SUBTRACT', a, th), .0, .022), K.mask(N, L, M('SUBTRACT', hz, e), -.004, .006))
    if line:
        col, amt, ln = line; k = M('MAXIMUM', flow(78, .590, .97, ln, 1.3), M('MULTIPLY', flow(140, .605, .93, ln * .8, 5.1), .80)); k = M('MULTIPLY', k, K.mask(N, L, n(1, 5, .74, (90, 90, 24)), .36, .50)); c = K.mix(N, L, M('MULTIPLY', k, amt), c, K.ramp(N, L, n(60, 4, .7), [(.34, tuple(x * .55 for x in col)), (.62, col)])); H = M('ADD', H, M('MULTIPLY', k, .55))
    col, amt, ln = drip; bd = K.mask(N, L, M('SUBTRACT', hz, M('SUBTRACT', .885, M('MULTIPLY', M('SUBTRACT', q(34, 3, .6), .42), .40))), -.004, .030); k = M('MAXIMUM', bd, M('MAXIMUM', flow(74, .548, .93, ln, 9.7), M('MULTIPLY', flow(132, .574, .95, ln * .85, 12.3), .92))); c = K.mix(N, L, M('MULTIPLY', k, amt), c, K.ramp(N, L, M('ADD', M('MULTIPLY', n(50, 5, .7), .6), M('MULTIPLY', q(80, 3, .6), .4)), [(.34, band), (.66, col)])); H = M('ADD', H, k)
    sc = M('MULTIPLY', K.mask(N, L, M('ADD', n(13, 7, .78), M('MULTIPLY', M('SUBTRACT', .42, hz), .16)), .570, .61), .66 * wear); cc = K.ramp(N, L, n(70, 5, .72), [(.34, clay[0]), (.64, clay[1])]); c = K.mix(N, L, sc, c, cc)
    sp = M('MULTIPLY', K.mask(N, L, n(190, 4, .74), .62, .69), K.mask(N, L, n(10, 4, .6), .42, .60)); c = K.mix(N, L, M('MULTIPLY', sp, .75), c, (.300, .165, .080))
    ln_ = N.new('ShaderNodeVectorMath'); ln_.operation = 'LENGTH'; L.new(_at(N, 'cq', True), ln_.inputs[0]); e = M('ADD', ln_.outputs['Value'], M('MULTIPLY', M('SUBTRACT', n(55, 5, .7), .5), 1.1)); ck = M('SUBTRACT', 1, K.mask(N, L, e, .86, .95)); rim = M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, e, 1.0, 1.35)), M('SUBTRACT', 1, ck)); c = K.mix(N, L, M('MULTIPLY', rim, .55), c, cc); c = K.mix(N, L, ck, c, K.ramp(N, L, n(90, 5, .74), [(.34, (.105, .066, .044)), (.52, (.260, .180, .125)), (.68, (.440, .330, .245))]))
    ft = M('SUBTRACT', 1, K.mask(N, L, M('ADD', hz, M('MULTIPLY', M('SUBTRACT', n(16, 4, .7), .5), .06)), .018, .034)); c = K.mix(N, L, M('MULTIPLY', ft, .85), c, K.mix(N, L, .5, cc, (.075, .060, .045)))
    dn = N.new('ShaderNodeNewGeometry'); up = K.mask(N, L, K._sep_z(N, L, dn.outputs['Normal']), .25, .85); c = K.mix(N, L, M('MULTIPLY', M('MULTIPLY', up, K.mask(N, L, n(30, 5, .7), .42, .62)), .38), c, (.230, .195, .150))                                      # 肩上的灰
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.samples = 12; ao.inputs['Distance'].default_value = .045; c = K.mix(N, L, M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, ao.outputs['AO'], .25, .85)), .65), c, (.022, .016, .012))
    L.new(c, B.inputs['Base Color']); r = M('ADD', gloss, M('MULTIPLY', M('SUBTRACT', n(24, 5, .7), .38), .34)); r = M('ADD', r, M('MULTIPLY', M('MAXIMUM', M('MAXIMUM', sc, ck), ft), .48)); L.new(M('MINIMUM', M('MAXIMUM', r, .14), .92), B.inputs['Roughness']); B.inputs['Specular IOR Level'].default_value = .5
    h = M('ADD', M('ADD', M('MULTIPLY', H, .55), M('MULTIPLY', ring, .028)), M('SUBTRACT', M('MULTIPLY', n(48, 4, .6), .45), M('MULTIPLY', M('ADD', M('MULTIPLY', ck, 3.2), M('MULTIPLY', sc, .30)), 1.))); L.new(K.bump(N, L, h, .55, .0030), B.inputs['Normal']); return m


def terra(name='QY10_Terra', cols=((.095, .034, .019), (.215, .078, .044), (.370, .165, .105))):
    """倒扣的紅陶盆：沒上釉，拉坯的細圈，泛白的水漬、磕掉的小口。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); M = lambda *a: K.mth(N, L, *a); p = N.new('ShaderNodeTexCoord').outputs['Object']; n = lambda s, d, r, st=None: K.nz(N, L, s, d, r, st, p); zm = _at(N, 'zm')
    c = K.ramp(N, L, M('ADD', M('MULTIPLY', n(14, 6, .7), .55), M('MULTIPLY', n(90, 5, .72), .45)), [(.36, cols[0]), (.50, cols[1]), (.65, cols[2])]); bl = K.mask(N, L, n(20, 7, .78), .54, .64); c = K.mix(N, L, M('MULTIPLY', bl, .30), c, (.450, .300, .235)); c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(8, 6, .74), .54, .66), .55), c, (.120, .060, .042))
    ring = M('SINE', M('MULTIPLY', zm, 900.)); L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .78; B.inputs['Specular IOR Level'].default_value = .35; L.new(K.bump(N, L, M('ADD', M('ADD', n(70, 5, .7), M('MULTIPLY', ring, .12)), M('MULTIPLY', bl, .2)), .6, .0020), B.inputs['Normal']); return m


def sauce(name='QY10_Sauce'):
    """缸裡的醬：黑褐發亮，浮著一塊塊豆渣。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); M = lambda *a: K.mth(N, L, *a); p = N.new('ShaderNodeTexCoord').outputs['Object']; n = lambda s, d, r: K.nz(N, L, s, d, r, None, p); h = M('ADD', M('MULTIPLY', n(34, 6, .74), .6), M('MULTIPLY', n(120, 4, .7), .4))
    L.new(K.ramp(N, L, h, [(.38, (.012, .006, .004)), (.52, (.050, .021, .011)), (.68, (.170, .080, .038))]), B.inputs['Base Color']); L.new(M('ADD', .12, M('MULTIPLY', K.mask(N, L, h, .44, .62), .45)), B.inputs['Roughness']); L.new(K.bump(N, L, h, .7, .006), B.inputs['Normal']); return m


def by_stone(m, lo=(.80, .86, .94), hi=(1.24, 1.05, .82)):
    """每一塊石頭顏色不同：有的偏灰藍、有的帶鐵鏽黃（讀 tv）。"""
    N, L, B, c = Q._bc_src(m); L.new(K.mix(N, L, 1, c, K.ramp(N, L, _at(N, 'tv'), [(.0, lo), (.5, (1., 1., 1.)), (1., hi)]), 'MULTIPLY'), B.inputs['Base Color']); return m


def meat_mat(name='QY10_Meat'):
    """臘肉：外皮琥珀褐、一層肥的發黃透亮、中間夾一線瘦、裡面瘦肉曬成黑紅，油亮亮的。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); M = lambda *a: K.mth(N, L, *a); p = _at(N, 'mc', True); n = lambda s, d, r, st=None: K.nz(N, L, s, d, r, st, p); ly = M('ADD', _at(N, 'ly'), M('ADD', M('MULTIPLY', M('SUBTRACT', n(1, 4, .6, (22, 22, 7)), .5), .50), M('MULTIPLY', M('SUBTRACT', n(1, 4, .7, (90, 90, 40)), .5), .14)))
    fib = n(1, 5, .72, (60, 60, 15)); lean = K.ramp(N, L, M('ADD', M('MULTIPLY', fib, .55), M('MULTIPLY', n(34, 6, .74), .45)), [(.36, (.011, .005, .004)), (.48, (.042, .011, .008)), (.60, (.115, .028, .017)), (.72, (.260, .085, .042))]); vein = M('SUBTRACT', 1, K.mask(N, L, M('ABSOLUTE', M('SUBTRACT', n(1, 5, .62, (20, 20, 8)), .5)), .0, .030)); lean = K.mix(N, L, M('MULTIPLY', M('MULTIPLY', vein, K.mask(N, L, n(9, 3, .5), .50, .62)), .42), lean, (.400, .180, .080))
    fat = K.ramp(N, L, M('ADD', M('MULTIPLY', n(1, 5, .7, (44, 44, 9)), .6), M('MULTIPLY', n(80, 4, .7), .4)), [(.34, (.270, .110, .034)), (.50, (.530, .275, .105)), (.68, (.740, .500, .270))]); rind = K.ramp(N, L, n(26, 6, .72), [(.33, (.080, .026, .009)), (.50, (.255, .095, .028)), (.68, (.470, .220, .075))])
    bd = lambda a, b, e=.05: M('MULTIPLY', K.mask(N, L, ly, a - e, a + e), M('SUBTRACT', 1, K.mask(N, L, ly, b - e, b + e))); c = K.mix(N, L, K.mask(N, L, ly, -.66, -.55), rind, fat); c = K.mix(N, L, M('MULTIPLY', bd(-.40, -.31, .030), .86), c, K.ramp(N, L, fib, [(.36, (.160, .030, .022)), (.62, (.420, .130, .085))])); k = K.mask(N, L, ly, -.20, -.11); c = K.mix(N, L, k, c, lean); c = K.mix(N, L, M('MULTIPLY', M('MULTIPLY', bd(.34, .50, .04), K.mask(N, L, n(1, 4, .6, (16, 16, 6)), .50, .60)), .62), c, fat)
    c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(13, 7, .76), .53, .66), .72), c, (.022, .010, .008)); tp = _at(N, 'tp'); c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, M('ADD', tp, M('MULTIPLY', M('SUBTRACT', n(30, 5, .7), .5), .8)), .45, .85), .70), c, (.034, .014, .009))
    L.new(c, B.inputs['Base Color']); L.new(M('ADD', .18, M('MULTIPLY', n(40, 5, .7), .34)), B.inputs['Roughness']); B.inputs['Specular IOR Level'].default_value = .5; L.new(K.bump(N, L, M('ADD', M('MULTIPLY', fib, 1.), M('ADD', M('MULTIPLY', n(46, 6, .75), .8), M('MULTIPLY', vein, -.3))), .75, .0050), B.inputs['Normal']); return m


def sausage_mat(name='QY10_Sausage'):
    """香腸：腸衣皺皺的暗紅，裡面一粒粒白油，兩節之間擰緊發黑。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); M = lambda *a: K.mth(N, L, *a); p = _at(N, 'mc', True); n = lambda s, d, r, st=None: K.nz(N, L, s, d, r, st, p); c = K.ramp(N, L, M('ADD', M('MULTIPLY', n(38, 5, .7), .6), M('MULTIPLY', n(150, 4, .7), .4)), [(.35, (.045, .008, .007)), (.50, (.145, .021, .016)), (.66, (.310, .064, .042))])
    vr = N.new('ShaderNodeTexVoronoi'); vr.inputs['Scale'].default_value = 165; L.new(p, vr.inputs['Vector']); f = M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, M('ADD', vr.outputs['Distance'], M('MULTIPLY', M('SUBTRACT', n(170, 3, .6), .5), .4)), .22, .36)), K.mask(N, L, K._sep_z(N, L, vr.outputs['Color']), .46, .56)); c = K.mix(N, L, M('MULTIPLY', f, .62), c, (.560, .310, .210))
    lk = K.mask(N, L, _at(N, 'lk'), .45, .95); c = K.mix(N, L, M('MULTIPLY', lk, .80), c, (.050, .014, .010)); L.new(c, B.inputs['Base Color']); L.new(M('ADD', .28, M('MULTIPLY', n(60, 4, .7), .30)), B.inputs['Roughness']); wr = n(1, 5, .74, (60, 60, 200)); L.new(K.bump(N, L, M('ADD', wr, M('MULTIPLY', f, .35)), .65, .0032), B.inputs['Normal']); return m


def radish_mat(name='QY10_Radish'):
    """蘿蔔乾條：曬縮了，米黃皺皺的，邊上發褐。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); M = lambda *a: K.mth(N, L, *a); p = _at(N, 'mc', True); n = lambda s, d, r, st=None: K.nz(N, L, s, d, r, st, p); f = n(1, 5, .72, (190, 190, 22)); s = M('ADD', M('ADD', M('MULTIPLY', f, .5), M('MULTIPLY', n(40, 5, .7), .5)), M('MULTIPLY', M('SUBTRACT', _at(N, 'tv'), .5), .16))
    c = K.ramp(N, L, s, [(.34, (.225, .108, .035)), (.47, (.485, .295, .128)), (.62, (.710, .510, .275))]); c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(22, 6, .74), .56, .70), .60), c, (.220, .105, .036)); ao = N.new('ShaderNodeAmbientOcclusion'); ao.samples = 12; ao.inputs['Distance'].default_value = .03; c = K.mix(N, L, M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, ao.outputs['AO'], .15, .75)), .62), c, (.130, .060, .020))
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .74; B.inputs['Specular IOR Level'].default_value = .35; L.new(K.bump(N, L, f, .8, .0035), B.inputs['Normal']); return m


# ============ 缸 ============
BELLY = [(.655, 0), (.70, .03), (.800, .16), (.910, .34), (.985, .54), (1., .665), (.965, .79), (.875, .885), (.800, .925)]
ROUND = [(.690, 0), (.735, .03), (.850, .16), (.950, .33), (1., .52), (.990, .66), (.940, .79), (.870, .885), (.820, .925)]
def jar(name, c, R, H, mat, seed, prof=BELLY, n=52, m=20, chip=None, deep=.10, rim=.80, wob=.013, lean=(0, 0)):
    """一只缸：外身 → 縮口 → 翻出來的厚唇 → 裡面往下一截。chip＝(方向角, 高 0–1, 半寬, 半高)，釉崩掉露出陶胎。"""
    rr = random.Random(seed); sd = rr.uniform(0, 40); pf = [(r * R, z * H) for r, z in spline(prof, m)]; lip = [(rim - .030, .940), (rim - .022, .954), (rim + .022, .963), (rim + .040, .977), (rim + .032, .992), (rim, 1.), (rim - .045, .996), (rim - .068, .980), (rim - .070, .950)]; pf += [(r * R, z * H) for r, z in lip] + [((rim - .055) * R, H * .90), ((rim + .02) * R, H * (.90 - deep))]
    b = bmesh.new(); vl = b.verts.layers; dl, ql = vl.float_vector.new('dv'), vl.float_vector.new('cq'); hl, zl, tl = (vl.float.new(k) for k in ('hz', 'zm', 'tv')); tv = rr.random(); rg = []
    for i, (r, z) in enumerate(pf):
        ring = []
        for k in range(n):
            a = math.tau * k / n; ca, sa = math.cos(a), math.sin(a); u = r * (1 + wob * fb(V(ca * 1.1 + sd, sa * 1.1, z * 4), 1, 2) + wob * .30 * fb(V(ca * 4, sa * 4 + sd, z * 30), 1, 2)); q = V(u * ca, u * sa, z + R * .012 * fb(V(ca * 1.6 + sd, sa * 1.6, 7), 1, 2) * sm(z, H * .7, H)); v = b.verts.new(q); v[dl] = (ca * R, sa * R, sd); v[hl] = z / H if i <= m + len(lip) else .5; v[zl] = z; v[tl] = tv
            if chip: d = P.adiff(a, chip[0]); e = V(abs(d) * R / chip[2], abs(z - chip[1] * H) / chip[3], 0) if abs(d) < 1.6 else V(9, 9, 0); v[ql] = V(min(e.x, 9), min(e.y, 9), 0); v.co -= V(ca, sa, 0) * .0045 * (1 - sm(e.length, .5, 1.1))
            else: v[ql] = V(9, 9, 0)
            ring.append(v)
        rg.append(ring)
    for A, C in zip(rg, rg[1:]): [b.faces.new((A[k], A[(k + 1) % n], C[(k + 1) % n], C[k])) for k in range(n)]
    me = bpy.data.meshes.new(name); [setattr(f, 'smooth', True) for f in b.faces]; b.to_mesh(me); b.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); o.location = c; o.rotation_euler = (lean[0], lean[1], 0); return o


def bowl(name, c, R, h, mat, seed, n=40):
    """倒扣的陶盆：寬唇在下、底朝上，底上一圈圈足。"""
    pf = [(.90, .10), (.95, .02), (1.02, .0), (1.06, .035), (1.055, .11), (1.0, .15), (.925, .17), (.915, .26), (.90, .45), (.855, .68), (.79, .84), (.70, .945), (.60, .985), (.56, .955), (.52, .950), (.49, .985), (.46, .955), (.25, .945), (.0, .94)]; b = bmesh.new(); zl, tl = b.verts.layers.float.new('zm'), b.verts.layers.float.new('tv'); rg = []; rr = random.Random(seed); sd = rr.uniform(0, 30)
    for r, z in pf:
        ring = []
        for k in range(n if r else 1): a = math.tau * k / n; u = r * R * (1 + .012 * fb(V(math.cos(a) * 1.3 + sd, math.sin(a) * 1.3, z * 2), 1, 2)); v = b.verts.new((u * math.cos(a), u * math.sin(a), z * h)); v[zl] = z * h; v[tl] = .5; ring.append(v)
        rg.append(ring)
    for A, C in zip(rg, rg[1:]): [b.faces.new((A[k], A[(k + 1) % n], C[(k + 1) % n], C[k]) if len(C) > 1 else (A[k], A[(k + 1) % n], C[0])) for k in range(n)]
    me = bpy.data.meshes.new(name); [setattr(f, 'smooth', True) for f in b.faces]; b.to_mesh(me); b.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); o.location = c; Q.sharp_by_angle(o, 45); return o


def disc(name, c, R, mat, seed, amp=.004, n=30):
    """缸裡的醬面。"""
    g = P.G().layers('tv'); cen = g.v(V(0, 0, 0), tv=.5); last = None
    for k in (.2, .4, .6, .8, 1.):
        ring = [g.v(V(R * k * math.cos(a), R * k * math.sin(a), amp * fb(V(math.cos(a) * k * 3 + seed, math.sin(a) * k * 3, 0), 1, 3)), tv=.5) for a in (math.tau * i / n for i in range(n))]
        for i in range(n): g.f(*((cen, ring[i], ring[(i + 1) % n]) if last is None else (last[i], ring[i], ring[(i + 1) % n], last[(i + 1) % n])))
        last = ring
    o = g.obj(name, mat); Q.face_up(o); o.location = c; return o


# ============ 竹斗笠蓋 ============
def tube(b, pts, r, nu, rr, closed=False, frame=None, tv=None, node=.31):
    """加一根管子到 Buf（竹子材質的座標一起給）。frame(i)→(u, v) 兩個垂直方向。"""
    tv = rr.random() if tv is None else tv; sd = rr.uniform(0, 50); no = rr.uniform(0, .3); al = 0.; rg = []
    for i, p in enumerate(pts):
        if i: al += (p - pts[i - 1]).length
        u, v = frame(i); q = r(i) if callable(r) else r; rg.append([b.v(p + (u * math.cos(a) + v * math.sin(a)) * q, (math.cos(a) * q + sd, math.sin(a) * q + sd * .7, al + sd), tv=tv, nd=((al + no) % node) - node / 2) for a in (math.tau * k / nu for k in range(nu))])
    for i in range(len(rg) if closed else len(rg) - 1):
        A, C = rg[i], rg[(i + 1) % len(rg)]; cc = (pts[i] + pts[(i + 1) % len(pts)]) / 2
        for k in range(nu): b.out((A[k], A[(k + 1) % nu], C[(k + 1) % nu], C[k]), cc)
    if not closed:
        for ring, c, o in ((rg[0], pts[0], pts[1]), (rg[-1], pts[-1], pts[-2])): b.out(ring, o)


def hat(name, c, R, h, WV, RIM, DK, seed, nr=26, p=.0125, over=0, tilt=(0, 0), amp=.0021, ties=16, knob=.0125):
    """斗笠：一圈圈篾片繞著放射的竹骨一上一下編（每圈接兩三段，寬窄、鬆緊都不一樣），外緣竹圈用細篾綁一圈，尖頂纏一個小結。
    over＝外面再壓幾根從尖頂拉到邊的竹骨。底下有一層深色的裡子，不會透光。"""
    rr = random.Random(seed); T_ = Matrix.Translation(Vector(c)) @ Matrix.Rotation(tilt[0], 4, 'X') @ Matrix.Rotation(tilt[1], 4, 'Y'); R3 = T_.to_3x3(); sl = math.hypot(R, h); cs, sn = R / sl, h / sl; out = []; bow = .035 * h
    def S(r, a, o=0.): x = r / R; z = h * (1 - x) + bow * math.sin(math.pi * x); return T_ @ V((r + o * sn) * math.cos(a), (r + o * sn) * math.sin(a), z + o * cs)
    b = Buf_ = BP.Buf(); NR = max(4, int((sl - .024) / p)); ri = [(.018 + (sl - .026) * (i + .5) / NR) * cs for i in range(NR)]; cnt = lambda r: nr if r > .43 * R else nr // 2; a0 = rr.uniform(0, 6)
    def strip(P_, n_):
        for (A, B_), (C, D) in zip(P_, P_[1:]):
            f = b.bm.faces.new((A, B_, D, C)); f.normal_update()
            if f.normal.dot(n_) < 0: f.normal_flip()
    up = R3 @ V(0, 0, 1)
    for i, r in enumerate(ri):                                                       # 一圈圈的篾片
        N_ = cnt(r); seg = rr.choice((2, 2, 3)) if r > .3 * R else 1; st = [rr.randrange(0, N_) for _ in range(1)][0]; per = N_ // seg
        for g in range(seg):
            j0 = st + g * per; j1 = j0 + per + (1 if seg > 1 else 0); w = p * cs * rr.uniform(.40, .53); dr = rr.uniform(-.0016, .0016); sk = rr.uniform(-.0022, .0022); tv = rr.random(); sd = rr.uniform(0, 60); no = rr.uniform(0, .3); L_ = []; al = 0.
            for t in range((j1 - j0) * 2 + 1):
                j = j0 + t / 2; a = a0 + math.tau * j / N_; k = int(j) if t % 2 == 0 else None; o = (amp if (k + i) % 2 else -amp) if k is not None else 0.; o += rr.uniform(-.0003, .0003); q = r + dr + sk * (t / max(1, 2 * (j1 - j0)) - .5) * 2; al = q * math.tau * (j - j0) / N_
                L_.append(tuple(b.v(S(min(R - .001, max(.006, q + s * w)), a, o), (s * w + sd, sd * .7, al + sd), tv=tv, nd=((al + no) % .31) - .155, wk=5. if t % 2 else 6. if t % 4 == 2 else 1.) for s in (-1, 1)))
            strip(L_, up)
    for k in range(nr):                                                              # 放射的竹骨
        a = a0 + math.tau * k / nr + rr.uniform(-.012, .012); inner = k % 2 == 0; w0 = rr.uniform(.0030, .0042); tv = rr.random(); sd = rr.uniform(0, 60); L_ = []
        for i, r in enumerate(ri):
            if not inner and r <= .43 * R: continue
            kk = k if cnt(r) == nr else k // 2; o = (-amp if (kk + i) % 2 else amp); wd = w0 * (.55 + .45 * min(1, r / (.5 * R))) * (1.15 if r > .43 * R else 1.); al = r / cs; L_.append(tuple(b.v(S(r, a + s * wd / max(r, .012), o), (s * wd + sd, sd * .7, al + sd), tv=tv, nd=((al + sd) % .31) - .155, wk=7.) for s in (-1, 1)))
        if len(L_) > 1: strip(L_, up)
    for k in range(over):                                                            # 壓在外面的竹骨
        a = a0 + math.tau * (k + .5) / over + rr.uniform(-.05, .05); pts = [S(r, a, .0030 + .0006 * (q % 2)) for q, r in enumerate((.008, .25 * R, .5 * R, .75 * R, R - .001))]; d = (pts[-1] - pts[0]).normalized(); sd_ = R3 @ V(-math.sin(a), math.cos(a), 0); nn = sd_.cross(d); tube(b, pts, .0030, 5, rr, frame=lambda i: (sd_, nn), tv=rr.uniform(.0, .5))
    out.append(b.raw(name + 'Weave', WV)); b = BP.Buf(); fr = lambda i, n_: (R3 @ V(math.cos(math.tau * i / n_), math.sin(math.tau * i / n_), 0), up)
    nv = max(30, int(R * 220)); out_ = lambda R_, z, r: tube(b, [T_ @ V(R_ * math.cos(math.tau * i / nv), R_ * math.sin(math.tau * i / nv), z + .0012 * math.sin(i * 1.9)) for i in range(nv)], r, 6, rr, True, lambda i: fr(i, nv)); out_(R + .0005, .0010, .0056); out_(R - .0045, -.0070, .0042)
    b2 = b; b = BP.Buf()
    for k in range(ties):                                                            # 綁邊的細篾
        a = math.tau * k / ties + rr.uniform(-.07, .07); d = R3 @ V(math.cos(a), math.sin(a), 0); s_ = R3 @ V(-math.sin(a), math.cos(a), 0) * rr.uniform(-.35, .35); cc = T_ @ V((R - .003) * math.cos(a), (R - .003) * math.sin(a), -.002); n_ = 8; pt = [cc + (d * math.cos(math.tau * i / n_) * .0095 + up * math.sin(math.tau * i / n_) * .0125 + s_ * .010 * math.sin(math.tau * i / n_)) for i in range(n_)]; ax = R3 @ V(-math.sin(a), math.cos(a), 0); tube(b, pt, .0019, 4, rr, True, lambda i: ((pt[i] - cc).normalized(), ax), tv=rr.uniform(0, .6))
    out.append(b.raw(name + 'Tie', RIM, True)); b = b2
    top = [(.0, -.004), (.90, -.002), (1., .0035), (.86, .0085), (.62, .0105), (.66, .0135), (.44, .0185), (.12, .0205)]; pr = [T_ @ V(0, 0, h - knob * .55 + z * knob / .0125) for r, z in top[1:]]; X, Y = R3 @ V(1, 0, 0), R3 @ V(0, 1, 0); tube(b, pr, lambda i: top[i + 1][0] * knob, 10, rr, frame=lambda i: (X, Y), tv=.3); out.append(b.raw(name + 'Rim', RIM, True))
    b = bmesh.new(); n_ = 32; mk = lambda r, o: [b.verts.new(S(r, math.tau * i / n_, o)) for i in range(n_)]; ou = [mk(r, -amp - .0008) for r in (R - .004, .5 * R, .012)]; inn = [mk(r, -amp - .0030) for r in (.012, .5 * R, R - .004)]; rg = ou + inn
    for A, C in zip(rg, rg[1:]): [b.faces.new((A[k], A[(k + 1) % n_], C[(k + 1) % n_], C[k])) for k in range(n_)]
    b.faces.new(ou[-1]); b.faces.new(inn[0][::-1]); bmesh.ops.delete(b, geom=[f for f in b.faces if set(f.verts) == set(ou[-1] + inn[0])], context='FACES'); me = bpy.data.meshes.new(name + 'Back'); b.to_mesh(me); b.free(); o = bpy.data.objects.new(name + 'Back', me); bpy.context.scene.collection.objects.link(o); me.materials.append(DK); o['uv_k'] = .3; out.append(o); return out


# ============ 木蓋 ============
def lid(name, c, R, th, mat, seed, nb=5, ang=0., bar=None, tilt=(0, 0), band=0., along=False):
    """拼板的圓木蓋，上面一條木把手：bar＝(長, 寬, 高)。band＝底下再墊一層小一點的圓板。"""
    rr = random.Random(seed); M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(tilt[0], 4, 'X') @ Matrix.Rotation(tilt[1], 4, 'Y') @ Matrix.Rotation(ang, 4, 'Z'); out = []
    def layer(R, z, th, sfx, sd0):
        W = 2 * R / nb; e = [-R] + [-R + W * i + rr.uniform(-.10, .10) * W for i in range(1, nb)] + [R]
        for i, (a, b) in enumerate(zip(e, e[1:])):
            L_ = math.sqrt(max(1e-4, R * R - min(abs(a), abs(b)) ** 2)) if a * b > 0 else R; half = lambda q: math.sqrt(max(1e-7, R * R - q * q)); mid = (a + b) / 2; o = P.plank(name + sfx, b - a, 2 * L_ - .003, th, mat, sd0 + i, nx=3, dz=.022, warp=.0014, wear=.8, xl=lambda q, a=a, m=mid: max(a + .0006, -half(q)) - m, xr=lambda q, b=b, m=mid: min(b - .0006, half(q)) - m, ends=.0004, ch0=.0022); o.matrix_world = M @ Matrix.Translation(V(mid, 0, z + th / 2 + rr.uniform(-.0007, .0007))) @ Matrix.Rotation(-math.pi / 2, 4, 'X'); out.append(o)
        b = bmesh.new(); n = 28
        for q, sg in ((z + th * .5 + .002, 1), (z + th * .5 - .002, -1)):
            rg = [b.verts.new(M @ V((R - .006) * math.cos(math.tau * k / n), (R - .006) * math.sin(math.tau * k / n), q)) for k in range(n)]; b.faces.new(rg if sg > 0 else rg[::-1])
        me = bpy.data.meshes.new(name + 'Core'); b.to_mesh(me); b.free(); o = bpy.data.objects.new(name + 'Core', me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); o['uv_k'] = .3; out.append(o)
    if band: layer(R - .010, -band, band - .001, 'Under', seed * 13 + 50)
    layer(R, 0., th, 'Top', seed * 13)
    if bar: l, w, h = bar; q = lambda x: M @ (V(0, x, 0) if along else V(x, 0, 0)) + M.to_3x3() @ V(0, 0, th + h / 2 - .001); out.append(P.timber(name + 'Bar', q(-l / 2), q(l / 2), w, h, mat, seed * 13 + 90, up=tuple(M.to_3x3() @ V(0, 0, 1)), ch=.004, step=.05, bend=.001, crack=.4))
    return out


# ============ 亂石砌的一圈牆 ============
def rubble(name, x0, x1, y0, y1, z0, z1, mat, seed, front=(), step=.0105, depth=.036, size=(.085, .060), rc=.030, keep=.42, ms=None):
    """石台的四面：大小石頭擠在一起砌，縫往裡凹、長苔。front＝[(x, z, 半寬, 半高)…] 正面照圖擺；其他三面自己排。整圈一張皮，轉角的石頭會包過去。"""
    rr = random.Random(seed); W, D = x1 - x0, y1 - y0; PE = 2 * (W + D); S = [(a - x0, z, w, h, rr.uniform(-.25, .25)) for a, z, w, h in front]; tries = 0
    def wrap(d): return (d + PE / 2) % PE - PE / 2
    while tries < 5000:
        tries += 1; k = 1. if tries < 900 else .68 if tries < 2400 else .45; w, h = size[0] * k * rr.uniform(.8, 1.35), size[1] * k * rr.uniform(.85, 1.25); s, z = rr.uniform(W + .03 if front else 0, PE - .03), rr.uniform(z0 + h * .5, z1 - h * .5)
        if all((wrap(s - q[0]) / (w + q[2])) ** 2 + ((z - q[1]) / (h + q[3])) ** 2 > .72 for q in S): S.append((s, z, w, h, rr.uniform(-.35, .35)))
    tone = [rr.random() for _ in S]; pro = [rr.uniform(.72, 1.15) for _ in S]
    def at(s):                                                                       # 沿著四邊走一圈的位置和朝外的方向，轉角磨圓
        s %= PE; E = ((x0, y0, 1, 0, W), (x1, y0, 0, 1, D), (x1, y1, -1, 0, W), (x0, y1, 0, -1, D))
        for ax, ay, dx, dy, L_ in E:
            if s <= L_ + 1e-9:
                p, n = V(ax + dx * s, ay + dy * s, 0), V(dy, -dx, 0)
                for t, sg in ((s, -1), (L_ - s, 1)):
                    if t < rc: f = (1 - t / rc); a = f * math.pi / 4; n2 = V(dx, dy, 0) * sg; p = p - n * rc * (1 - math.cos(a)) * 1.0 - n2 * (rc * math.sin(a) - (rc - t)) ; n = (n * math.cos(a) + n2 * math.sin(a)).normalized()
                return p, n
            s -= L_
    nx, nz = int(PE / step), max(6, int((z1 - z0) / step)); g = bmesh.new(); tl, ml, sl = (g.verts.layers.float.new(k) for k in ('tv', 'ms', 'so')); G = []; so = seed * 3.7
    for i in range(nx):
        s = PE * i / nx; p0, n = at(s); col = []
        for j in range(nz + 1):
            z = z0 + (z1 - z0) * j / nz; q = V(s * 13, z * 13, so); u, w = s + .016 * fb(q, 1, 3), z + .013 * fb(q + V(9, 4, 2), 1, 3); d1 = d2 = 9.; k1 = 0
            for k, (a, b, sw, sh, ro) in enumerate(S):
                dx, dz = wrap(u - a), w - b
                if abs(dx) > .34: continue
                X, Z = (dx * math.cos(ro) + dz * math.sin(ro)) / sw, (-dx * math.sin(ro) + dz * math.cos(ro)) / sh; d = (abs(X) ** 2.6 + abs(Z) ** 2.6) ** (1 / 2.6)
                if d < d1: d1, d2, k1 = d, d1, k
                elif d < d2: d2 = d
            t = max(0., min(1., (d2 - d1) / .52)); e = sm(t, .0, .46) * (1 - .75 * sm(d1, .98, 1.35)); hh = depth * e * pro[k1] * (.62 + .38 * (1 - min(1, d1) ** 2)) + .0050 * e * fb(V(s * 26, z * 26, so + k1), 1, 3) + .0022 * fb(V(s * 70, z * 70, so), 1, 2); v = g.verts.new(p0 + n * (hh - depth) + V(0, 0, z)); jt = 1 - e
            v[tl] = tone[k1]; v[ml] = max(0., min(1., jt * .84 + (.30 * fb(V(s * 5, z * 5, so + 3), 1, 3)) + (ms(s, z) if ms else 0.))); v[sl] = .55 * jt; col.append(v)
        G.append(col)
    for i in range(nx):
        A, C = G[i], G[(i + 1) % nx]
        for j in range(nz): g.faces.new((A[j], C[j], C[j + 1], A[j + 1]))
    me = bpy.data.meshes.new(name); [setattr(f, 'smooth', True) for f in g.faces]; g.to_mesh(me); g.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat)
    m = o.modifiers.new('thin', 'DECIMATE'); m.ratio = keep; m.use_collapse_triangulate = True; Q.apply_mods([o]); return o


# ============ 掛著的東西 ============
def _tag(b, *ks): vl = b.verts.layers; return [vl.float_vector.new('mc')] + [vl.float.new(k) for k in ks]


PROFS = (((.0, .11), (.034, .50), (.12, .88), (.40, 1.), (.75, .97), (.92, .78), (1., .42)), ((.0, .12), (.034, .54), (.07, .72), (.20, .86), (.55, .92), (.80, 1.), (.94, .80), (1., .44)), ((.0, .10), (.034, .44), (.07, .62), (.22, .95), (.50, 1.), (.72, .82), (.90, .62), (1., .30)))


def meat(name, top, w, l, t, mat, seed, side=-1, bend=.0, yaw=0., shift=0., prof=((.0, .30), (.05, .62), (.14, .92), (.35, 1.), (.62, .98), (.84, .90), (.95, .66), (1., .34)), nz=30, nu=24):
    """一條臘肉：頂端穿繩的地方縮起來、中段厚、下端收圓；side＝皮在哪一邊，shift 大一點看到的瘦肉就多，bend＝往皮那邊彎多少。"""
    rr = random.Random(seed); sd = V(rr.uniform(0, 60), rr.uniform(0, 60), rr.uniform(0, 60)); b = bmesh.new(); mc, ly, tp = _tag(b, 'ly', 'tp'); M = Matrix.Translation(Vector(top)) @ Matrix.Rotation(yaw, 4, 'Z'); rg = []; pf = lambda v: next(a[1] + (c[1] - a[1]) * sm(v, a[0], c[0]) for a, c in zip(prof, prof[1:]) if v <= c[0] + 1e-9)
    for i in range(nz + 1):
        v = i / nz; k = pf(v) * (1 + .16 * fb(V(v * 4.5, 7, 0) + sd, 1, 2)); cx = side * -bend * math.sin(math.pi * v) + .012 * fb(V(v * 3, 0, 0) + sd, 1, 2); ring = []
        for j in range(nu):
            a = math.tau * j / nu; ca, sa = math.cos(a), math.sin(a); e = .60; x, y = math.copysign(abs(ca) ** e, ca), math.copysign(abs(sa) ** e, sa); q = V(x * w / 2 * k, y * t / 2 * (.45 + .55 * k), 0); lean = sm(-x * side * -1 + shift, -.3, .5); nn = V(ca, sa, 0); f = V(q.x * 1.3, q.y * 1.3, -v * l * .62); q += nn * (.0105 * fb(f * 6 + sd, 1, 2) * (.30 + .8 * lean) + .0105 * fb(f * 19 + sd, 1, 3) * (.12 + lean) + .0040 * fb(f * 70 + sd, 1, 2) * (.3 + lean)); vt = b.verts.new(M @ V(cx + q.x, q.y, -v * l)); vt[mc] = V(q.x + sd.x, q.y + sd.y, -v * l + sd.z); vt[ly] = -x * side * -1 * 1. + shift; vt[tp] = 1 - sm(v, .0, .10); ring.append(vt)
        rg.append(ring)
    for A, C in zip(rg, rg[1:]): [b.faces.new((A[k], C[k], C[(k + 1) % nu], A[(k + 1) % nu])) for k in range(nu)]
    b.faces.new(rg[0]); b.faces.new(rg[-1][::-1]); o = K.mesh_obj(b, name, mat); Q.sharp_by_angle(o, 60); return o


def sausage(name, top, w, l, r, mat, seed, link=.069, nu=10, yaw=0.):
    """一掛香腸：對折垂下來的 U 字，一節一節擰開。"""
    rr = random.Random(seed); sd = rr.uniform(0, 60); b = bmesh.new(); mc, lk = _tag(b, 'lk'); M = Matrix.Translation(Vector(top)) @ Matrix.Rotation(yaw, 4, 'Z'); st = l - w / 2; tot = 2 * st + math.pi * w / 2; N_ = int(round(tot / link)); n = N_ * 7; rg = []; js = [rr.uniform(-.0045, .0045) for _ in range(N_ + 2)]; jr = [rr.uniform(.90, 1.10) for _ in range(N_ + 1)]
    def path(s):
        if s < st: f = s / st; return V(-w / 2 * sm(f, -.22, .42), 0, -s), V(0, 0, -1)
        if s < st + math.pi * w / 2: a = (s - st) / (w / 2); return V(-math.cos(a) * w / 2, 0, -st - math.sin(a) * w / 2), V(math.sin(a), 0, -math.cos(a))
        q = tot - s; f = q / st; return V(w / 2 * sm(f, -.22, .42), 0, -q), V(0, 0, 1)
    for i in range(n + 1):
        s = tot * i / n; f = s / tot * N_; k = min(N_ - 1, int(f)); u = f - k; q = abs(math.sin(math.pi * u)) ** .55; ra = r * jr[k] * (.52 + .48 * q); p, d = path(s); X = V(0, 1, 0).cross(d).normalized(); j = js[k] * (1 - u) + js[k + 1] * u; p = p + X * j + V(0, j * .8, 0); rg.append([])
        for m in range(nu): a = math.tau * m / nu; e = X * math.cos(a) + V(0, 1, 0) * math.sin(a); v = b.verts.new(M @ (p + e * ra * (1 + .10 * fb(V(math.cos(a) * 1.6 + sd, math.sin(a) * 1.6, s * 40), 1, 2)))); v[mc] = V(math.cos(a) * ra + sd, math.sin(a) * ra, s + sd); v[lk] = 1 - q; rg[-1].append(v)
    for A, C in zip(rg, rg[1:]): [b.faces.new((A[k], A[(k + 1) % nu], C[(k + 1) % nu], C[k])) for k in range(nu)]
    b.faces.new(rg[0]); b.faces.new(rg[-1]); return K.mesh_obj(b, name, mat)


def radish(name, c, w, l, mat, seed, n=20, ns=11):
    """一把蘿蔔乾條：一條條穿在竹籤上垂下來，曬得扭扭曲曲、長短不齊。"""
    rr = random.Random(seed); b = bmesh.new(); mc, tv_ = _tag(b, 'tv')
    for i in range(n):
        x = (i + .5) / n - .5; L_ = l * rr.uniform(.58, 1.) * (1 - .35 * (2 * x) ** 2); px, py = x * w + rr.uniform(-.005, .005), rr.uniform(-.014, .014); fx, fy = x * w * rr.uniform(-.55, .25), rr.uniform(-.022, .022); wd, tk = rr.uniform(.0078, .0135), rr.uniform(.0034, .0056); tw = rr.uniform(-10, 10); ph = [rr.uniform(0, 6.3) for _ in range(4)]; sd = rr.uniform(0, 80); tv = rr.random(); rg = []; am = rr.uniform(.005, .013)
        for k in range(ns + 1):
            v = k / ns; p = Vector(c) + V(px + fx * v + am * math.sin(v * 9 + ph[0]) * sm(v, 0, .25), py + fy * v + am * math.sin(v * 8 + ph[1]) * sm(v, 0, .25), .010 - v * L_); a = tw * v + ph[2]; q = (1. if 0 < k < ns else .45) * (1 + .42 * math.sin(v * 21 + ph[3])); X, Y = V(math.cos(a), math.sin(a), 0), V(-math.sin(a), math.cos(a), 0); ring = []
            for sx, sy in ((-1, 0), (-.35, -1), (.4, -.9), (1, 0), (.35, 1), (-.4, .9)): vt = b.verts.new(p + X * sx * wd * q + Y * sy * tk * q); vt[mc] = V(sx * wd + sd, sy * tk, v * L_ + sd); vt[tv_] = tv; ring.append(vt)
            rg.append(ring)
        for A, C in zip(rg, rg[1:]): [b.faces.new((A[k], C[k], C[(k + 1) % 6], A[(k + 1) % 6])) for k in range(6)]
        b.faces.new(rg[0]); b.faces.new(rg[-1][::-1])
    bmesh.ops.recalc_face_normals(b, faces=b.faces); me = bpy.data.meshes.new(name); [setattr(f, 'smooth', True) for f in b.faces]; b.to_mesh(me); b.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); return o


def hat_lod(o, k):
    """斗笠照編法減面：中距離把每格中間那條橫邊併掉；遠景再併一半、拿掉放射的竹骨（後面有深色裡子，不會透）。減好的不准再塌。"""
    bm = bmesh.new(); bm.from_mesh(o.data); wk, lk = bm.verts.layers.float.get('wk'), bm.verts.layers.float.get('lk')
    if not wk: bm.free(); return
    at = lambda e, q: all(round(v[wk]) == q for v in e.verts)
    if k == 2: bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(round(v[wk]) == 7 for v in f.verts)], context='FACES')
    for q in ((5,) if k == 1 else (5, 6)): bmesh.ops.dissolve_edges(bm, edges=[e for e in bm.edges if at(e, q) and len(e.link_faces) == 2], use_verts=True, use_face_split=False)
    hb = bm.verts.layers.float.get('hb')
    for v in bm.verts:
        if round(v[wk]) in (1, 5, 6, 7): v[lk] = 5.
        if k == 2 and hb and v[hb] > .5: v.co.z -= .011                                  # 遠景的篾片拉直了，裡子往下退，才不會從格子裡透出來變成黑洞
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.to_mesh(o.data); bm.free(); o.data.update()
