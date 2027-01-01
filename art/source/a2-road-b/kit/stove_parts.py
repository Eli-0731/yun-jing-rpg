# 土灶零件（QY08 起用，joshsu54）：黃泥灶身（體素重建＋會剝落的泥殼）、土磚、燻黑、鐵鍋、木鍋蓋、劈柴、灰燼
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix
import qy_common as Q
import qy03_parts as P
import tool_parts as T
from qy_common import K
V, sm, fb = P.V, P.sm, K.fb


# ---------- 材質 ----------
def _at(N, n): a = N.new('ShaderNodeAttribute'); a.attribute_name = n; return a.outputs['Fac']


def soot(m, amt=.96, col=((.0068, .0063, .0063), (.024, .0205, .0190))):
    """燻黑（頂點屬性 so，0–1）：邊緣被雜點打散、先變褐再變黑。"""
    N, L, B, c = Q._bc_src(m); M = lambda *a: K.mth(N, L, *a); p = N.new('ShaderNodeNewGeometry').outputs['Position']; so = _at(N, 'so')
    e = M('ADD', so, M('MULTIPLY', M('ADD', M('MULTIPLY', M('SUBTRACT', K.nz(N, L, 4.2, 4, .6, None, p), .5), 1.1), M('MULTIPLY', M('SUBTRACT', K.nz(N, L, 15, 8, .76, None, p), .5), 1.5)), M('SUBTRACT', 1.0, M('MULTIPLY', M('ABSOLUTE', M('SUBTRACT', so, .5)), 1.6)))); br = K.mask(N, L, e, .04, .46); bk = K.mask(N, L, e, .24, .80)
    c = K.mix(N, L, M('MULTIPLY', br, .72), c, K.mix(N, L, 1, c, (.40, .31, .25), 'MULTIPLY')); c = K.mix(N, L, M('MULTIPLY', bk, amt), c, K.ramp(N, L, K.nz(N, L, 60, 5, .7, None, p), [(.35, col[0]), (.70, col[1])])); L.new(c, B.inputs['Base Color']); return m


def cob(name, cols, straw=(.80, .60, .30), foot=(.42, .36, .30), crack=1., top=(.66, .60, .56)):
    """抹灶的黃泥：稻草渣一根根看得到、手抹的弧痕、乾裂的長紋，下緣沾土；頂點屬性 ed＝離剝落的斷口多近。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); M = lambda *a: K.mth(N, L, *a); ob = N.new('ShaderNodeNewGeometry').outputs['Position']; n = lambda s, d, r, st=None: K.nz(N, L, s, d, r, st, ob)
    c = K.ramp(N, L, n(4.5, 7, .68), [(.32, cols[0]), (.50, cols[1]), (.68, cols[2])]); c = K.mix(N, L, 1, c, K._grains(N, L, ob, 300, .90, 1.09), 'MULTIPLY')
    c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(17, 6, .7), .52, .68), .45), c, K.mix(N, L, 1, c, (.68, .60, .52), 'MULTIPLY'))
    # 手抹的弧痕：幾個圓心的同心弧，一道一道
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 2.6; vo.inputs['Randomness'].default_value = 1.; L.new(Q._vm(N, L, 'ADD', ob, Q._vm(N, L, 'MULTIPLY', Q._vm(N, L, 'SUBTRACT', Q.K_noise_col(N, L, ob, 5), (.5, .5, .5)), (.10, .10, .10))), vo.inputs['Vector'])
    ar = M('FRACT', M('ADD', M('MULTIPLY', vo.outputs['Distance'], 9.5), M('MULTIPLY', n(9, 4, .6), .9))); arc = M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, M('ABSOLUTE', M('SUBTRACT', ar, .5)), .04, .30)), K.mask(N, L, n(3.2, 3, .5), .44, .60))
    c = K.mix(N, L, M('MULTIPLY', arc, .24), c, K.mix(N, L, 1, c, (1.22, 1.18, 1.10), 'MULTIPLY'))
    w1 = Q._vm(N, L, 'ADD', ob, Q._vm(N, L, 'MULTIPLY', Q._vm(N, L, 'SUBTRACT', Q.K_noise_col(N, L, ob, 16), (.5, .5, .5)), (.045, .045, .045))); wr = None      # 抹泥留下的短皺和一片片翹起的薄皮
    for sc, k in ((13, 1.), (27, .7)):
        q = M('SUBTRACT', 1, K.mask(N, L, M('ABSOLUTE', M('SUBTRACT', K.nz(N, L, sc, 3, .55, None, w1), .5)), .0, .035)); q = M('MULTIPLY', M('MULTIPLY', q, K.mask(N, L, n(sc * .45 + 2, 3, .5), .53, .66)), k); wr = q if wr is None else M('MAXIMUM', wr, q)
    fl = n(21, 5, .62); c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(2.6, 5, .66), .47, .66), .62), c, K.mix(N, L, 1, c, (.70, .56, .46), 'MULTIPLY')); c = K.mix(N, L, M('MULTIPLY', wr, .46), c, K.mix(N, L, 1, c, (.50, .38, .29), 'MULTIPLY')); c = K.mix(N, L, 1, c, K.ramp(N, L, fl, [(.34, (.80, .77, .73)), (.52, (1., 1., 1.)), (.68, (1.14, 1.12, 1.08))]), 'MULTIPLY')
    # 稻草渣：三個方向的短纖維，亮的一根、旁邊一道影
    fs = sh = None
    for i, st in enumerate(((30, 330, 380), (330, 380, 34), (340, 58, 120), (66, 290, 58))):
        q = n(1, 2, .5, st); f = K.mask(N, L, q, .650, .690); s_ = M('MULTIPLY', K.mask(N, L, q, .585, .640), M('SUBTRACT', 1, f)); fs = f if fs is None else M('MAXIMUM', fs, f); sh = s_ if sh is None else M('MAXIMUM', sh, s_)
    pr = K.mask(N, L, n(7, 3, .5), .34, .52); c = K.mix(N, L, M('MULTIPLY', M('MULTIPLY', sh, pr), .60), c, K.mix(N, L, 1, c, (.46, .38, .32), 'MULTIPLY')); c = K.mix(N, L, M('MULTIPLY', M('MULTIPLY', fs, pr), .70), c, straw)
    # 乾裂：粗細兩層長裂紋
    d3 = Q._vm(N, L, 'ADD', ob, Q._vm(N, L, 'MULTIPLY', Q._vm(N, L, 'SUBTRACT', Q.K_noise_col(N, L, ob, 7), (.5, .5, .5)), (.16, .16, .16))); ck = None
    for sc, w0, w1, a0, a1, k in ((4.6, .002, .0095, .51, .60, .9), (12., .003, .018, .545, .62, .7)):
        v2 = N.new('ShaderNodeTexVoronoi'); v2.feature = 'DISTANCE_TO_EDGE'; v2.inputs['Scale'].default_value = sc; L.new(d3, v2.inputs['Vector']); q = M('MULTIPLY', M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, v2.outputs['Distance'], w0, w1)), K.mask(N, L, n(3.1 + sc * .1, 3, .55), a0, a1)), k); ck = q if ck is None else M('MAXIMUM', ck, q)
    ck = M('MULTIPLY', ck, crack); c = K.mix(N, L, M('MULTIPLY', ck, .80), c, (.120, .055, .020))
    ed = _at(N, 'ed'); c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, M('ADD', ed, M('MULTIPLY', M('SUBTRACT', n(40, 5, .7), .5), .5)), .55, .95), .62), c, K.mix(N, L, 1, c, (.40, .32, .27), 'MULTIPLY'))
    wz = K._sep_z(N, L, ob); lo = M('SUBTRACT', 1, K.mask(N, L, M('ADD', wz, M('MULTIPLY', n(9, 5, .65), .16)), .10, .24)); c = K.mix(N, L, M('MULTIPLY', lo, .7), c, K.mix(N, L, 1, c, foot, 'MULTIPLY'))
    up = N.new('ShaderNodeSeparateXYZ'); L.new(N.new('ShaderNodeNewGeometry').outputs['True Normal'], up.inputs[0]); tp = M('MULTIPLY', K.mask(N, L, up.outputs[2], .55, .9), K.mask(N, L, M('ADD', n(6, 6, .7), .12), .42, .66)); c = K.mix(N, L, M('MULTIPLY', tp, .85), c, K.mix(N, L, 1, c, top, 'MULTIPLY'))      # 灶面：灰、油漬、手摸的髒
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .94; B.inputs['Specular IOR Level'].default_value = .22
    h = M('ADD', M('ADD', M('MULTIPLY', fl, 1.35), M('MULTIPLY', arc, .26)), M('ADD', M('ADD', M('MULTIPLY', ck, -1.4), M('MULTIPLY', wr, -.55)), M('MULTIPLY', M('MULTIPLY', fs, pr), .5))); L.new(K.bump(N, L, h, 1., .0075), B.inputs['Normal']); return m


def adobe(name, ochre, red):
    """土磚：摻草的泥坯，每塊深淺不同（tv），rd＝偏紅的程度；表面坑坑疤疤。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); M = lambda *a: K.mth(N, L, *a); ob = N.new('ShaderNodeNewGeometry').outputs['Position']; n = lambda s, d, r, st=None: K.nz(N, L, s, d, r, st, ob); tv, rd = _at(N, 'tv'), _at(N, 'rd')
    s = M('ADD', M('MULTIPLY', n(14, 7, .7), .72), M('MULTIPLY', tv, .30)); ra = lambda q: K.ramp(N, L, s, [(.34, q[0]), (.52, q[1]), (.72, q[2])])
    c = K.mix(N, L, K.mask(N, L, M('ADD', rd, M('MULTIPLY', M('SUBTRACT', n(8, 5, .65), .5), .5)), .3, .7), ra(ochre), ra(red)); c = K.mix(N, L, 1, c, K._grains(N, L, ob, 260, .72, 1.26), 'MULTIPLY')
    c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(34, 6, .72), .55, .66), .6), c, K.mix(N, L, 1, c, (.48, .40, .35), 'MULTIPLY')); f = None
    for st in ((38, 200, 240), (220, 240, 46)): q = K.mask(N, L, n(1, 2, .5, st), .69, .73); f = q if f is None else M('MAXIMUM', f, q)
    c = K.mix(N, L, M('MULTIPLY', f, .5), c, (.66, .47, .22)); wz = K._sep_z(N, L, ob); lo = M('SUBTRACT', 1, K.mask(N, L, M('ADD', wz, M('MULTIPLY', n(9, 5, .65), .16)), .08, .22)); c = K.mix(N, L, M('MULTIPLY', lo, .6), c, K.mix(N, L, 1, c, (.52, .46, .40), 'MULTIPLY'))
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95; B.inputs['Specular IOR Level'].default_value = .2; L.new(K.bump(N, L, M('ADD', n(38, 7, .74), M('MULTIPLY', n(130, 4, .7), .35)), .85, .006), B.inputs['Normal']); return m


def flat_mud(name, col, k=1.):
    """磚縫的深色泥。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); ob = N.new('ShaderNodeNewGeometry').outputs['Position']; L.new(K.ramp(N, L, K.nz(N, L, 40, 6, .7, None, ob), [(.3, tuple(x * .5 for x in col)), (.55, col), (.75, tuple(x * 1.5 for x in col))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .96; B.inputs['Specular IOR Level'].default_value = .2; L.new(K.bump(N, L, K.nz(N, L, 60, 6, .7, None, ob), .7, .005), B.inputs['Normal']); return m


def wok_mat(name='QY08_Wok'):
    """用了很多年的生鐵鍋：黑亮、一圈圈鑄紋，鍋沿一圈油垢和鏽斑；頂點屬性 gr＝油垢（鍋沿）、in＝鍋裡。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); M = lambda *a: K.mth(N, L, *a); ob = N.new('ShaderNodeTexCoord').outputs['Object']; n = lambda s, d, r, st=None: K.nz(N, L, s, d, r, st, ob); gr, inn = _at(N, 'gr'), _at(N, 'inn')
    c = K.ramp(N, L, n(16, 6, .68), [(.32, (.0055, .0050, .0048)), (.52, (.013, .0115, .0105)), (.72, (.034, .028, .024))]); ru = M('MULTIPLY', K.mask(N, L, M('ADD', n(24, 6, .72), M('MULTIPLY', gr, .10)), .585, .68), M('ADD', .10, M('MULTIPLY', gr, .62))); c = K.mix(N, L, ru, c, K.ramp(N, L, n(70, 4, .6), [(.3, (.070, .026, .010)), (.7, (.190, .078, .030))]))
    c = K.mix(N, L, M('MULTIPLY', M('MULTIPLY', gr, K.mask(N, L, n(30, 5, .7), .44, .60)), .6), c, (.085, .052, .024)); L.new(c, B.inputs['Base Color'])
    L.new(K.mix(N, L, inn, K.ramp(N, L, n(20, 5, .7), [(.35, (.46,) * 3), (.65, (.74,) * 3)]), K.ramp(N, L, n(13, 6, .72), [(.38, (.10,) * 3), (.62, (.26,) * 3)])), B.inputs['Roughness']); B.inputs['Specular IOR Level'].default_value = .55
    sp = N.new('ShaderNodeSeparateXYZ'); L.new(ob, sp.inputs[0]); r = M('SQRT', M('ADD', M('POWER', sp.outputs[0], 2.), M('POWER', sp.outputs[1], 2.))); L.new(K.bump(N, L, M('ADD', n(44, 6, .7), M('MULTIPLY', M('SINE', M('MULTIPLY', r, 170.)), .14)), .6, .0032), B.inputs['Normal']); return m


def ash_mat(name='QY08_Ash'):
    """灶膛裡的灰：tv 0 黑炭 → 1 白灰。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); M = lambda *a: K.mth(N, L, *a); ob = N.new('ShaderNodeNewGeometry').outputs['Position']; s = M('ADD', M('MULTIPLY', K.nz(N, L, 55, 6, .7, None, ob), .55), M('MULTIPLY', _at(N, 'tv'), .55)); c = K.ramp(N, L, s, [(.30, (.014, .012, .011)), (.48, (.095, .082, .070)), (.66, (.27, .24, .21)), (.85, (.50, .46, .42))]); L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .97; B.inputs['Specular IOR Level'].default_value = .15; L.new(K.bump(N, L, K.nz(N, L, 90, 6, .72, None, ob), .8, .004), B.inputs['Normal']); return m


# ---------- 灶身 ----------
def arch_pts(w, hs, h, n=14):
    """灶口輪廓（x, z）：直邊到 hs，上面橢圓拱到 h。"""
    return [(-w / 2, -.05)] + [(-w / 2 * math.cos(math.pi * i / n), hs + (h - hs) * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(w / 2, -.05)]


def arch_d(x, z, w, hs, h):
    """離灶口輪廓多遠（公尺；洞裡是負的）。"""
    if z < hs: return abs(x) - w / 2
    a, b = w / 2, h - hs; q = math.hypot(x / a, (z - hs) / b); return (q - 1) * min(a, b) if q > 1e-6 else -min(a, b)


def solid(boxes, arch, pot, vox=.0085, smooth=4):
    """灶身實體：幾個方塊聯集，挖出灶膛和放鍋的圓洞，體素重建後磨圓。arch＝(中心 x, 寬, 直邊高, 高, y 前, y 裡)；pot＝(x, y, 半徑, 底 z)。回傳 (點, 法線, 面)。"""
    bm = bmesh.new()
    for lo, hi in boxes:
        q = bmesh.ops.create_cube(bm, size=1)['verts']
        for v in q: v.co = V(*[(lo[i] + hi[i]) / 2 + v.co[i] * (hi[i] - lo[i]) for i in range(3)])
    o = K.mesh_obj(bm, 'TMP_Solid', bpy.data.materials.new('TMP')); bm = bmesh.new(); ax, w, hs, h, y0, y1 = arch; A = arch_pts(w, hs, h); r0, r1 = [bm.verts.new((ax + x, y0, z)) for x, z in A], [bm.verts.new((ax + x * .92, y1, z * .94)) for x, z in A]
    bm.faces.new(r0); bm.faces.new(r1[::-1]); [bm.faces.new((r0[i], r0[(i + 1) % len(A)], r1[(i + 1) % len(A)], r1[i])) for i in range(len(A))]; c1 = K.mesh_obj(bm, 'TMP_C1', o.data.materials[0])
    bm = bmesh.new(); px, py, pr, pz = pot; bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=pr * .8, radius2=pr, depth=1. - pz); c2 = K.mesh_obj(bm, 'TMP_C2', o.data.materials[0]); c2.location = (px, py, pz + (1. - pz) / 2); bpy.context.view_layer.update()
    rm = o.modifiers.new('r0', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = vox * 1.4                                          # 先把方塊融成一體再挖洞
    for c in (c1, c2): md = o.modifiers.new('c', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = c; md.solver = 'EXACT'
    rm = o.modifiers.new('r', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = vox; s = o.modifiers.new('s', 'SMOOTH'); s.factor = .5; s.iterations = smooth
    dg = bpy.context.evaluated_depsgraph_get(); me = o.evaluated_get(dg).to_mesh(); n = len(me.vertices); co, no = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); me.vertices.foreach_get('normal', no); F = [tuple(p.vertices) for p in me.polygons]
    for q in (o, c1, c2): bpy.data.objects.remove(q, do_unlink=True)
    print('SOLID', n, len(F), flush=True); return co.reshape(-1, 3), no.reshape(-1, 3), F


def shell(name, S, f, off, mat, attrs, ratio=.25, need=0.):
    """泥殼：S 的表面，f(每點)＞need 的地方才有；斷口的點拉到剛好的線上，不是格子鋸齒。off＝離表面多遠（每點）；attrs＝每點屬性。"""
    co, no, F = S; f = f - need; nb = {}; keep = [q for q in F if any(f[i] > 0 for i in q)]; out = {}
    for q in keep:
        for i in q:
            if f[i] <= 0: nb.setdefault(i, set()).update(j for j in q if f[j] > 0)
    for i, js in nb.items(): out[i] = np.mean([co[i] + (co[j] - co[i]) * (f[i] / (f[i] - f[j])) for j in js], axis=0) if js else co[i]
    bm = bmesh.new(); La = {k: bm.verts.layers.float.new(k) for k in attrs}; VM = {}
    def vert(i):
        if i not in VM:
            v = VM[i] = bm.verts.new(Vector(map(float, out.get(i, co[i]))) + Vector(map(float, no[i])) * float(off[i]))
            for k, a in attrs.items(): v[La[k]] = float(a[i])
        return VM[i]
    for q in keep:
        try: bm.faces.new([vert(i) for i in q])
        except ValueError: pass
    bmesh.ops.dissolve_degenerate(bm, dist=.0006, edges=bm.edges); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    md = o.modifiers.new('d', 'DECIMATE'); md.ratio = ratio; Q.sel([o]); bpy.ops.object.modifier_apply(modifier='d'); return o


def brick(g, c, s, seed, tv, rd, so=lambda p: 0., rot=0., rnd=.010, n=(7, 4, 3), M=None):
    """一塊土磚：圓鈍的方塊，稜角被雨打掉，面上高低不平。"""
    rr = random.Random(seed * 3.17); sd = rr.uniform(0, 99); hx, hy, hz = [q / 2 for q in s]; cr, sr = math.cos(rot), math.sin(rot); VM = {}; tw = rr.uniform(-.02, .02)
    def vt(i, j, k):
        if (i, j, k) in VM: return VM[i, j, k]
        f = lambda q, m, h: -h + 2 * h * q / m if 1 < q < m - 1 or m < 4 else (-h + (0, .35 * rnd * 2.2)[q == 1] if q <= 1 else h - (0, .35 * rnd * 2.2)[q == m - 1]); p = V(f(i, n[0], hx), f(j, n[2], hy), f(k, n[1], hz)); r = min(rnd * (1 + .8 * fb(V(i * .9 + sd, j * .9, k * .9), 1, 2)), hx * .6, hy * .6, hz * .6); r = max(.002, r)
        q = V(max(-hx + r, min(hx - r, p.x)), max(-hy + r, min(hy - r, p.y)), max(-hz + r, min(hz - r, p.z))); d = p - q; p = q + d.normalized() * r if d.length > r else p
        e = p.length; nn = V(p.x / hx, p.y / hy, p.z / hz).normalized(); p += nn * (.0042 * fb(V(p.x * 13 + sd, p.y * 13, p.z * 13), 1, 3) + .0022 * fb(V(p.x * 40 + sd, p.y * 40, p.z * 40), 1, 2)); p.z += tw * p.x; w = V(p.x * cr - p.y * sr, p.x * sr + p.y * cr, p.z); w = (M @ w if M else w) + V(*c); VM[i, j, k] = g.v(w, tv=tv, rd=rd, so=so(w)); return VM[i, j, k]
    a, b, d = n[0], n[2], n[1]
    for i in range(a):
        for k in range(d): g.f(vt(i, 0, k), vt(i + 1, 0, k), vt(i + 1, 0, k + 1), vt(i, 0, k + 1)); g.f(vt(i + 1, b, k), vt(i, b, k), vt(i, b, k + 1), vt(i + 1, b, k + 1))
        for j in range(b): g.f(vt(i, j + 1, 0), vt(i + 1, j + 1, 0), vt(i + 1, j, 0), vt(i, j, 0)); g.f(vt(i, j, d), vt(i + 1, j, d), vt(i + 1, j + 1, d), vt(i, j + 1, d))
    for j in range(b):
        for k in range(d): g.f(vt(0, j + 1, k), vt(0, j, k), vt(0, j, k + 1), vt(0, j + 1, k + 1)); g.f(vt(a, j, k), vt(a, j + 1, k), vt(a, j + 1, k + 1), vt(a, j, k + 1))


def trim(g, old, hid):
    """old 之後新加的面，hid(中心, 法線) 為真的（磚的背面、夾在牆裡的面）刪掉，貼圖留給看得到的。"""
    g.bm.normal_update(); dead = [f for f in g.bm.faces if f not in old and hid(f.calc_center_median(), f.normal)]; bmesh.ops.delete(g.bm, geom=dead, context='FACES'); return set(g.bm.faces)


def chimney(g, x0, x1, y0, y1, z0, z1, seed, so, ch=.088, red=.25, mort=.0065, split=.35):
    """土磚煙囪：一皮兩塊、上下交錯；最上兩皮圍成一圈，看得到煙道。"""
    rr = random.Random(seed); z = z0; k = 0; W, D = x1 - x0, y1 - y0; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; n = max(1, round((z1 - z0) / ch)); h = (z1 - z0) / n; jt = lambda: rr.uniform(-.0035, .0035)
    for k in range(n):
        zc = z0 + h * (k + .5); s_ = lambda: (rr.random(), 1. if rr.random() < red else rr.uniform(0, .35)); top = k >= n - 2; hh = h - mort; al = k % 2
        if top: t = .058; B = [((cx + jt(), y0 + t / 2 + jt()), (W if al else W - 2 * t - mort, t)), ((cx + jt(), y1 - t / 2 + jt()), (W if al else W - 2 * t - mort, t)), ((x0 + t / 2 + jt(), cy), (t, D - 2 * t - mort if al else D)), ((x1 - t / 2 + jt(), cy), (t, D - 2 * t - mort if al else D))]
        elif al: B = [((cx + jt(), y0 + D / 4 + jt()), (W, D / 2 - mort)), ((cx + jt(), y1 - D / 4 + jt()), (W, D / 2 - mort))]
        else: B = [((x0 + W / 4 + jt(), cy + jt()), (W / 2 - mort, D)), ((x1 - W / 4 + jt(), cy + jt()), (W / 2 - mort, D))]
        for (bx, by), (w, d) in B:
            if al and not top and rr.random() < split: q = rr.uniform(-.12, .12) * w; a, b = w / 2 + q - mort / 2, w / 2 - q - mort / 2; BB = [((bx - w / 2 + a / 2, by), (a, d)), ((bx + w / 2 - b / 2, by), (b, d))]
            else: BB = [((bx, by), (w, d))]
            for (px, py), (w_, d_) in BB: tv, rd = s_(); brick(g, (px, py, zc + rr.uniform(-.0015, .0015)), (w_, d_, hh), seed * 77 + k * 9 + len(g.bm.verts) % 97, tv, rd, so, rot=rr.uniform(-.012, .012), n=(6, 4, 4) if w_ < d_ * .8 else (7, 4, 4))


# ---------- 鍋、鍋蓋 ----------
def wok(name, c, R, z, mat, wall=.036, deep=.175):
    """生鐵大鍋：口沿往外翻一圈、外壁露出灶面一截。z＝口沿頂的高度。"""
    pr = [(0, -deep)] + [(R * .93 * math.sin(a), -deep + (deep - .012) * (1 - math.cos(a)) / (1 - math.cos(1.36)) if a < 1.36 else -.012) for a in (.18, .36, .54, .72, .9, 1.06, 1.2, 1.3, 1.36)]; pr = [(r * (R * .955) / pr[-1][0], q) for r, q in pr]; lip = [(R * .972, -.003), (R * .986, 0), (R * 1.004, -.0005), (R * 1.012, -.0045), (R * 1.004, -.0095), (R * .985, -.0125), (R * .955, -wall * .6), (R * .93, -wall), (R * .86, -wall - .05)]
    o = Q.lathe(name, pr + lip, mat, 56); o.location = (c[0], c[1], z); n = len(o.data.vertices); r_ = [math.hypot(v.co.x, v.co.y) for v in o.data.vertices]; Q.set_attr(o, 'gr', [sm(r, R * .90, R * .985) for r in r_]); Q.set_attr(o, 'inn', [1. - sm(i / n, .45, .56) for i in range(n)])
    for v in o.data.vertices: a = math.atan2(v.co.y, v.co.x); v.co.z += .0022 * math.sin(a * 2 + 1) + .0012 * math.sin(a * 5); k = 1 + .004 * math.sin(a * 3 + 2); v.co.x *= k; v.co.y *= k
    s = sum(p.normal.dot(V(0, 0, 1)) * p.area for p in o.data.polygons if p.center.z > -deep * .98 and p.center.z < -.02 and math.hypot(p.center.x, p.center.y) < R * .8)      # 鍋裡朝上
    if s < 0: o.data.flip_normals()
    Q.sharp_by_angle(o, 60); return o


def lid(name, M, R, mat, hmat, seed, nb=6, th=.020, ang=0., hl=.155, hh=.050):
    """拼板圓鍋蓋：nb 片木板、背面兩根橫檔、一個彎木把手。M＝蓋子中心（蓋面朝局部 +Z）；ang＝板子的走向。"""
    rr = random.Random(seed); out = []; W = 2 * R / nb; e = [-R] + [-R + W * i + rr.uniform(-.012, .012) for i in range(1, nb)] + [R]; Rz = Matrix.Rotation(ang, 4, 'Z')
    for i, (a, b) in enumerate(zip(e, e[1:])):
        a, b = a - (.0006 if i else 0), b + (.0006 if i < nb - 1 else 0); L_ = math.sqrt(max(1e-4, R * R - min(abs(a), abs(b)) ** 2)) if a * b > 0 else R; half = lambda z: math.sqrt(max(1e-7, R * R - z * z)); w = b - a; mid = (a + b) / 2; h = 2 * L_ - .004
        o = P.plank(name, w, h, th, mat, seed * 13 + i, nx=4, dz=.022, warp=.0016, wear=.7, xl=lambda z, a=a, m=mid: max(a, -half(z)) - m, xr=lambda z, b=b, m=mid: min(b, half(z)) - m, ends=.001, ch0=.0045); o.matrix_world = M @ Rz @ Matrix.Translation(V(mid, 0, th / 2 + rr.uniform(-.0012, .0012))) @ Matrix.Rotation(-math.pi / 2, 4, 'X'); out.append(o)
    for s in (-1, 1): w = 2 * math.sqrt(R * R - (.45 * R) ** 2) - .05; o = P.plank(name + 'Batten', .030, w, .016, mat, seed * 13 + 40 + s, nx=2, dz=.08); o.matrix_world = M @ Rz @ Matrix.Translation(V(0, s * .45 * R, -.007)) @ Matrix.Rotation(math.pi / 2, 4, 'Z') @ Matrix.Rotation(-math.pi / 2, 4, 'X'); out.append(o)
    b = bmesh.new(); n = 32                                                          # 板縫後面的底：不然太陽從縫裡漏進鍋裡，遊戲裡是一串亮點
    for z, sg in ((th * .5 + .002, 1), (th * .5 - .002, -1)):
        rg = [b.verts.new(M @ Rz @ V((R - .007) * math.cos(2 * math.pi * k / n), (R - .007) * math.sin(2 * math.pi * k / n), z)) for k in range(n)]; c = b.verts.new(M @ Rz @ V(0, 0, z)); [b.faces.new((c, rg[k], rg[(k + 1) % n]) if sg > 0 else (c, rg[(k + 1) % n], rg[k])) for k in range(n)]
    me = bpy.data.meshes.new(name + 'Core'); b.to_mesh(me); b.free(); o = bpy.data.objects.new(name + 'Core', me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); o['uv_k'] = .3; out.append(o)
    q = lambda x, z: M @ Rz @ V(x, 0, z + th); l = hl / 2; sd = (M @ Rz).to_3x3() @ V(0, 1, 0)
    out.append(T.limb(name + 'Handle', [(q(-l, -.004), .011, .014, 3), (q(-l * 1.0, hh * .45), .0105, .0135, 3), (q(-l * .86, hh * .86), .0105, .013, 3), (q(-l * .5, hh), .0105, .0135, 3), (q(l * .5, hh), .0105, .0135, 3), (q(l * .86, hh * .86), .0105, .013, 3), (q(l, hh * .45), .0105, .0135, 3), (q(l, -.004), .011, .014, 3)], hmat, seed + 5, side=tuple(sd), nu=14, ds=.014, bump=.0012, bev=(0, 0), att=lambda t, th_: dict(wr=sm(t, .30, .42) * sm(1 - t, .30, .42))))
    return out


# ---------- 柴、灰 ----------
def split_log(name, p0, p1, r, mat, seed, half=1.25, roll=0., bark=True, nb=8, ns=3, step=.035):
    """劈開的柴：一面圓的帶樹皮，另一面劈成兩個斜面，纖維撕得起起伏伏；兩頭鋸平看得到年輪。half＝樹皮那面的半張角。"""
    rr = random.Random(seed * 2.7); p0, p1 = V(*p0), V(*p1); H = (p1 - p0).length; sd, tv = rr.uniform(0, 99), rr.random(); g = P.G().layers('tv', 'en', 'bk', 'inn', 'kv'); n = max(5, int(H / step)); full = half >= math.pi - .01; ax = r * (0 if full else rr.uniform(-.10, .28)); ay = r * rr.uniform(-.3, .3) * (not full)
    A = [(math.cos(a), math.sin(a), 1.) for a in ((2 * math.pi * k / (nb + 6) for k in range(nb + 6)) if full else (-half + 2 * half * k / nb for k in range(nb + 1)))]; rings = []
    if not full:
        e1, e0 = A[-1], A[0]; pt = lambda u, w, k: (u[0] + (w[0] - u[0]) * k, u[1] + (w[1] - u[1]) * k, 0.); a_ = (-ax / r, ay / r); A = A + [pt(e1, a_, k) for k in (.04, .35, .68, 1.)][:ns + 1] + [pt(a_, e0, k) for k in (.32, .65, .96)]
    zs = [0, .003] + [H * k / n for k in range(1, n)] + [H - .003, H]
    for i, z in enumerate(zs):
        e = i in (0, len(zs) - 1); ring = []; t = z / H; b = .0025 * math.sin(math.pi * t); ro = r * (1 + .06 * fb(V(z * 4, sd, 2), 1, 2)) - .0015 * e
        for x, y, bk in A:
            q = .0045 * fb(V(x * 3 + sd, y * 3, z * 9), 1, 3) if bk else .0095 * fb(V(x * 4 + sd, y * 4, z * 4.5), 1, 4) + .0040 * fb(V(x * 16 + sd, y * 16, z * 9), 1, 2); k = 1 + q / r; ring.append(g.v((x * ro * k + b, y * ro * k, z), tv=tv, bk=bk if bark else 0., en=0.))
        rings.append(ring)
    g.loft(rings); m = len(A)
    for ring, s in ((rings[0], -1), (rings[-1], 1)): cap = [g.v(v.co + V(0, 0, s * .0008 * fb(V(v.co.x * 60, v.co.y * 60, sd), 1, 2)), tv=tv, en=1.) for v in ring]; cc = g.v(V(0, 0, ring[0].co.z) + (V(b, 0, 0) if full else V(b - ax + r * .16, ay, 0)), tv=tv, en=1.); [g.f(*((cap[i], cap[(i + 1) % m], cc) if s > 0 else (cap[(i + 1) % m], cap[i], cc))) for i in range(m)]
    o = g.obj(name, mat, True, Matrix.Translation(p0) @ (p1 - p0).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')); bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update(); fl = []
    for q in bm.faces:
        c = q.calc_center_median(); d = V(0, 0, 1 if c.z > H / 2 else -1) if len(q.verts) == 3 else V(c.x - (0 if full else r * .35), c.y, 0)
        if q.normal.dot(d) < 0: fl.append(q)
    bmesh.ops.reverse_faces(bm, faces=fl); bm.to_mesh(o.data); bm.free(); Q.sharp_by_angle(o, 38); return o


def ashes(name, ax, w, y0, y1, mat, seed, n=190, h=.045):
    """灶膛裡的灰堆：一層鼓起來的灰，上面散著炭塊和燒剩的小石頭。"""
    rr = random.Random(seed); g = P.G().layers('tv'); nx, ny = 14, 16; hz = lambda x, y: .008 + h * (1 - (2 * (x - ax) / w) ** 2 * .7) * (.55 + .45 * math.sin(math.pi * sm(y, y0 - .1, y1))) * sm(y, y0 - .01, y0 + .09) + .010 * fb(V(x * 22, y * 22, seed), 1, 3); Gd = [[g.v((ax - w / 2 + w * i / nx, y0 + (y1 - y0) * j / ny, hz(ax - w / 2 + w * i / nx, y0 + (y1 - y0) * j / ny)), tv=.30 + .5 * fb(V(i * .5, j * .5, seed), 1, 2)) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx): g.f(Gd[j][i], Gd[j][i + 1], Gd[j + 1][i + 1], Gd[j + 1][i])
    o = g.obj(name, mat); Q.face_up(o); out = [o]; b = bmesh.new(); tl = b.verts.layers.float.new('tv')
    for k in range(n):
        x, y = ax + rr.uniform(-.44, .44) * w, y0 + (y1 - y0) * rr.random() ** 1.6 * .8 + .012; s = rr.uniform(.006, .014) * (1.5 if rr.random() < .12 else 1); q = bmesh.ops.create_icosphere(b, subdivisions=1, radius=s)['verts']; tv = rr.choice((.0, .05, .30, .45, .55, .62, .70)); rt = Matrix.Rotation(rr.uniform(0, 6), 3, V(rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, 1)).normalized()); sq = (rr.uniform(.8, 1.7), rr.uniform(.6, 1.1), rr.uniform(.28, .6)); sd = rr.uniform(0, 99)
        for v in q: p = v.co * (1 + .9 * fb(V(v.co.x * 90 + sd, v.co.y * 90, v.co.z * 90), 1, 1)); v.co = rt @ V(p.x * sq[0], p.y * sq[1], p.z * sq[2]) + V(x, y, max(.01, hz(x, y)) + s * .35); v[tl] = tv
    o = K.mesh_obj(b, name + 'Bits', mat, False); out.append(o); return out


def slab(name, c, s, seed, mat, rot=0., n=18):
    """敲開的石板檯面：四邊敲得一口一口缺，上面大致平、起一兩層薄片，邊的斷面粗。"""
    rr = random.Random(seed * 1.3); sd = rr.uniform(0, 99); bm = bmesh.new(); tv = bm.verts.layers.float.new('tv'); hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2; ns = 2 * n; per = []
    for i in range(4 * n):
        k, t = divmod(i, n); t = t / n * 2 - 1; x, y = [(t, -1), (1, t), (-t, 1), (-1, -t)][k]; q = (abs(x) ** 9 + abs(y) ** 9) ** (1 / 9); per.append((x / q, y / q))
    m = len(per); chip = [.020 * max(0, fb(V(p[0] * 3.1 + sd, p[1] * 3.1, 0), 1, 3)) + .012 * abs(fb(V(p[0] * 8 + sd, p[1] * 8, 5), 1, 2)) for p in per]; rings = []; step = lambda x, y: .0045 * (fb(V(x * 7 + sd, y * 7, 9), 1, 3) > .10) + .0030 * (fb(V(x * 9 + sd, y * 9, 4), 1, 3) > .22)
    for z, ins in ((-1, .014), (-.86, .004), (-.45, .0), (0., .003), (.45, .001), (.84, .006), (1., .015)):
        rings.append([bm.verts.new(((hx - ins - chip[i] * (.6 + .5 * z)) * p[0] + .0042 * fb(V(p[0] * 9 + sd, p[1] * 9, z * 2.2), 1, 3), (hy - ins - chip[i] * (.6 + .5 * z)) * p[1] + .0042 * fb(V(p[0] * 9, p[1] * 9 + sd, z * 2.2), 1, 3), z * hz + .003 * fb(V(p[0] * 5, p[1] * 5, z * 3 + sd), 1, 2))) for i, p in enumerate(per)])
    for sg in (1, -1):
        last = rings[-1] if sg > 0 else rings[0]
        for k in (.93, .84, .74, .64, .54, .43, .32, .21, .10, .0):
            nw = [bm.verts.new((v.co.x * k / 1., v.co.y * k / 1., sg * hz + (sg > 0) * (.0035 * fb(V(v.co.x * k * 6 + sd, v.co.y * k * 6, 2), 1, 3) - step(v.co.x * k, v.co.y * k)))) for v in (rings[-1] if sg > 0 else rings[0])] if k else [bm.verts.new((0, 0, sg * hz))]
            for i in range(m):
                a, b = last[i], last[(i + 1) % m]; q = [a, b] + ([nw[(i + 1) % m], nw[i]] if k else [nw[0]]); bm.faces.new(q if sg > 0 else q[::-1])
            last = nw
    for A, C in zip(rings, rings[1:]):
        for i in range(m): bm.faces.new((A[i], A[(i + 1) % m], C[(i + 1) % m], C[i]))
    for v in bm.verts: v[tv] = .5
    o = K.mesh_obj(bm, name, mat); Q.sharp_by_angle(o, 40); o.location = c; o.rotation_euler = (0, 0, rot); return o
