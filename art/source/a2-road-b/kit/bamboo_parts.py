# 竹子共用零件：老竹材質、彎竹竿、人字紋竹蓆、繩圈（QY06 起用；前半從 qy02b.py 抽出，做法相同）
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
import qy_common as Q
import qy03_parts as P
from qy_common import K
V, sm = P.V, P.sm


def bamboo(name, lo, mid, hi, grey=.5, mold=1., moss=.0, gloss=.62, damp=.3, fs=1., fq=520, slit=0., alg=0., och=0., gk=1., var=1.):
    """老竹。座標讀頂點屬性 sc（橫向、每根錯開、沿長度，公尺），竹節讀 nd（離最近竹節多遠），inn＝剖開的內面，tv＝每根深淺。
    一層一層：大片深淺 → 順纖維細紋 → 竹節一圈黑、節下灰白 → 曬裂的長縫 → 黴斑 → 潮濕、苔。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m)
    def at(n, vec=False): a = N.new('ShaderNodeAttribute'); a.attribute_name = n; return a.outputs['Vector' if vec else 'Fac']
    sc, tv, nd, inn = at('sc', True), at('tv'), at('nd'), at('inn')
    M = lambda op, a, b=None, c=False: K.mth(N, L, op, a, b, c)
    n = lambda s, d, r, st: K.nz(N, L, s, d, r, st, sc)
    fib, fine, blot = n(1, 4, .6, (170, 170, 2.4)), n(1, 3, .6, (fq, fq, 7)), n(1, 5, .6, (14, 14, 3.2))
    s = M('ADD', M('ADD', M('MULTIPLY', blot, .5 * var), M('MULTIPLY', fib, .32)), M('MULTIPLY', M('SUBTRACT', tv, .5), .34 * var))
    s = M('ADD', s, .09 + .25 * (1 - var))
    c = K.ramp(N, L, s, [(.3, lo), (.5, mid), (.72, hi)])
    c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(1, 4, .6, (9, 9, 1.6)), .42, .62), grey), c, K.ramp(N, L, fib, [(.3, (.105 * gk, .096 * gk, .08 * gk)), (.7, (.225 * gk, .21 * gk, .18 * gk))]))   # 曬灰
    if och: c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(1, 5, .65, (30, 30, 6)), .53, .62), och), c, K.ramp(N, L, fib, [(.3, (.3, .165, .035)), (.7, (.56, .35, .085))]))      # 竹青磨掉、露出的橘黃斑
    ci = K.ramp(N, L, M('ADD', M('MULTIPLY', fib, .6), M('MULTIPLY', fine, .4)), [(.35, (.085, .06, .034)), (.5, (.17, .125, .073)), (.66, (.27, .21, .135))])
    c = K.mix(N, L, inn, c, ci)
    c = K.mix(N, L, 1, c, K.ramp(N, L, fine, [(.3, (1 - .2 * fs, 1 - .21 * fs, 1 - .23 * fs)), (.7, (1 + .14 * fs, 1 + .13 * fs, 1 + .1 * fs))]), 'MULTIPLY')
    if slit:                                                                         # 一條竹篾裡再裂成幾絲：細長的深溝
        sl = M('SUBTRACT', 1, K.mask(N, L, M('ABSOLUTE', M('SUBTRACT', n(1, 1, .3, (105, 105, .5)), .5)), .006, .04)); c = K.mix(N, L, M('MULTIPLY', sl, slit), c, K.mix(N, L, 1, c, (.2, .17, .14), 'MULTIPLY'))
    an = M('ADD', M('ABSOLUTE', nd), M('MULTIPLY', M('SUBTRACT', n(1, 3, .6, (60, 60, 30)), .5), .014))                   # 竹節
    c = K.mix(N, L, M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, an, .003, .02)), .5), c, (.05, .038, .024))
    c = K.mix(N, L, M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, M('ABSOLUTE', nd), .001, .0035)), .8), c, (.03, .022, .014))
    cr = M('ABSOLUTE', M('SUBTRACT', n(1, 2, .4, (75, 75, 1.1)), .5)); crk = M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, cr, .003, .011)), K.mask(N, L, n(1, 2, .5, (12, 12, 2)), .52, .6))
    c = K.mix(N, L, M('MULTIPLY', crk, .85), c, (.028, .02, .013))
    spk = M('MULTIPLY', K.mask(N, L, n(1, 4, .7, (120, 120, 70)), .57, .66), K.mask(N, L, n(1, 4, .6, (11, 11, 5)), .5, .66))
    c = K.mix(N, L, M('MULTIPLY', spk, .8 * mold, True), c, (.034, .03, .022))
    pos = N.new('ShaderNodeNewGeometry'); wz = K._sep_z(N, L, pos.outputs['Position']); nzz = K._sep_z(N, L, pos.outputs['Normal'])
    dk = M('SUBTRACT', 1, K.mask(N, L, M('ADD', wz, M('MULTIPLY', K.nz(N, L, 7, 4, .6, None, pos.outputs['Position']), .2)), .04 + damp * .4, .1 + damp))
    c = K.mix(N, L, M('MULTIPLY', dk, .68), c, K.mix(N, L, 1, c, (.3, .27, .23), 'MULTIPLY'))
    if alg:                                                                          # 離地近的一段長青苔
        ag = M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, M('ADD', wz, M('MULTIPLY', K.nz(N, L, 6, 4, .6, None, pos.outputs['Position']), .3)), .28, .62)), K.mask(N, L, K.nz(N, L, 24, 5, .7, None, pos.outputs['Position']), .47, .6))
        c = K.mix(N, L, M('MULTIPLY', ag, alg), c, (.07, .08, .022))
    if moss:
        ch = at('ch'); w = pos.outputs['Position']
        g = M('MULTIPLY', K.mask(N, L, M('ADD', K.nz(N, L, 4.2, 5, .65, None, w), M('MULTIPLY', ch, -.2)), .5, .64), K.mask(N, L, nzz, .1, .5))
        g = M('MULTIPLY', g, K.mask(N, L, K.nz(N, L, 60, 4, .7, None, w), .36, .56))
        c = K.mix(N, L, M('MULTIPLY', g, moss, True), c, K.ramp(N, L, K.nz(N, L, 90, 3, .6, None, w), [(.3, (.022, .03, .009)), (.7, (.075, .085, .026))]))
        li = M('MULTIPLY', K.mask(N, L, K.nz(N, L, 38, 5, .7, None, w), .56, .63), M('MULTIPLY', K.mask(N, L, K.nz(N, L, 5, 3, .6, None, w), .46, .6), K.mask(N, L, nzz, .2, .5)))
        c = K.mix(N, L, M('MULTIPLY', li, .7), c, (.36, .36, .3))                      # 灰白地衣
        dirt = M('MULTIPLY', ch, K.mask(N, L, K.nz(N, L, 9, 4, .6, None, w), .35, .6)); c = K.mix(N, L, M('MULTIPLY', M('MAXIMUM', dirt, M('MULTIPLY', ch, .55)), .85), c, (.034, .027, .018))   # 仰瓦溝心積灰
    wp = pos.outputs['Position']; rain = M('MULTIPLY', K.mask(N, L, K.nz(N, L, 1, 5, .65, (17, 17, 1.7), wp), .5, .66), K.mask(N, L, K.nz(N, L, 2.6, 3, .5, None, wp), .38, .6))   # 雨痕、煙塵：一道道往下的深色
    c = K.mix(N, L, M('MULTIPLY', rain, .55), c, K.mix(N, L, 1, c, (.36, .34, .31), 'MULTIPLY'))
    L.new(c, B.inputs['Base Color'])
    L.new(M('ADD', gloss, M('MULTIPLY', M('ADD', inn, spk), .22), True), B.inputs['Roughness']); B.inputs['Specular IOR Level'].default_value = .35
    h = M('ADD', M('ADD', M('MULTIPLY', fib, .7), M('MULTIPLY', fine, .3)), M('MULTIPLY', crk, -1.6))
    L.new(K.bump(N, L, h, min(1, .45 * fs), .0025), B.inputs['Normal']); m.use_backface_culling = False
    return m


class Buf:
    """一個 bmesh ＋竹子材質要的頂點屬性。"""
    def __init__(s):
        s.bm = bmesh.new(); vl = s.bm.verts.layers
        s.sc = vl.float_vector.new('sc'); s.f = {k: vl.float.new(k) for k in ('tv', 'nd', 'inn', 'ch', 'wk', 'uvk', 'lodx', 'cid', 'vid', 'dup')}; s.cur = None   # wk：竹編的減面記號（1 浮在上面的中線、2 上面的邊、3 壓在下面的中線、4 下面的邊）
    def v(s, p, sc, **kw):
        q = s.bm.verts.new(p); q[s.sc] = sc
        if s.cur: q[s.f['vid']], q[s.f['dup']], q[s.f['uvk']] = s.cur[0] + s.cur[3], s.cur[1], s.cur[2]; s.cur[3] += 1
        for k, x in kw.items(): q[s.f[k]] = x
        return q
    def share(s, cls, idx, dup, uvk=1.):
        """接下來加的點屬於第 cls 類的第 idx 個樣本；dup＝這是分身：不烘，烘好後照點的編號（vid）抄樣本的 UV。"""
        s.cur = [float((cls * 40 + idx) * 200), float(dup), uvk, 0]
    def out(s, vs, c):
        """加一個面，法線背著 c（管子的中心）。"""
        f = s.bm.faces.new(vs); f.normal_update()
        if f.normal.dot(f.calc_center_median() - c) < 0: f.normal_flip()
        return f
    def raw(s, name, mat, smooth=False):
        """照建好的面向輸出。K.mesh_obj 會重算法線：一片片分開的面沒有裡外可算，會隨機翻面，遊戲裡（背面不畫）就變成破洞。"""
        me = bpy.data.meshes.new(name)
        for f in s.bm.faces: f.smooth = smooth
        s.bm.to_mesh(me); s.bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); return o
    def obj(s, name, mat, smooth=True):
        bmesh.ops.delete(s.bm, geom=[v for v in s.bm.verts if not v.link_faces], context='VERTS')
        return K.mesh_obj(s.bm, name, mat, smooth)


def split_dup(o):
    """把分身的面拆成另一個物件（留在場景裡擋光，但不進貼圖）。"""
    if 'dup' not in o.data.attributes: return None
    c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); n = []
    for q, want in ((o, 0), (c, 1)):
        bm = bmesh.new(); bm.from_mesh(q.data); L = bm.verts.layers.float['dup']; bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v[L] > .5) != bool(want)], context='VERTS'); n.append(len(bm.faces)); bm.to_mesh(q.data); bm.free(); q.data.update()
    print('SPLIT_DUP', o.name, n, flush=True); return c


def join_dup(o, dups):
    """分身併回來：換成烘好的材質，每個面照 vid 抄同一個樣本面的 UV。"""
    mt = o.data.materials[0]; nm = o.data.uv_layers.active.name; keep = o.name
    for d in dups:
        d.data.materials.clear(); d.data.materials.append(mt)
        for l in list(d.data.uv_layers): d.data.uv_layers.remove(l)
        d.data.uv_layers.new(name=nm)
        for p in d.data.polygons: p.material_index = 0
    o = Q.join([o] + dups, keep); bm = bmesh.new(); bm.from_mesh(o.data); vi, du, uv = bm.verts.layers.float['vid'], bm.verts.layers.float['dup'], bm.loops.layers.uv.active; F, W = {}, {}; miss = 0; key = lambda f: frozenset(round(v[vi]) for v in f.verts)
    for f in bm.faces:
        if f.verts[0][vi] > 0 and f.verts[0][du] < .5: m = {round(l.vert[vi]): l[uv].uv.copy() for l in f.loops}; F[key(f)] = m; W.update(m)
    for f in bm.faces:
        if f.verts[0][du] < .5: continue
        m = F.get(key(f)); miss += m is None
        for l in f.loops: l[uv].uv = (m or W)[round(l.vert[vi])]
    bm.to_mesh(o.data); bm.free(); o.data.update(); print('JOIN_DUP', len(F), 'miss', miss, Q.tris(o), flush=True); return o


def rings_of(Ln, rr, gap=(.2, .3), first=None):
    """沿長度的環：竹節前後加密。回傳 [(t 公尺, 離竹節距離, 半徑倍率)]"""
    nodes, z = [], rr.uniform(.05, .2) if first is None else first
    while z < Ln - .02: nodes.append(z); z += rr.uniform(*gap)
    out = [(0., None, 1.)]
    for nz_ in nodes:
        for d, k in ((-.009, .99), (.0012, 1.075), (.011, 1.)):
            if .004 < nz_ + d < Ln - .004: out.append((nz_ + d, d, k))
    out.append((Ln, None, 1.))
    out.sort(key=lambda q: q[0]); res = [out[0]]
    for q in out[1:]:
        while q[0] - res[-1][0] > .2: res.append((res[-1][0] + (q[0] - res[-1][0]) / math.ceil((q[0] - res[-1][0]) / .19), None, 1.))
        res.append(q)
    nn = lambda t: min((t - a for a in nodes), key=abs, default=.1)
    return [(t, max(-.1, min(.1, nn(t))), k) for t, _d, k in res]


def smooth_path(pts, n=6):
    """Catmull-Rom 平滑過每一點。"""
    C = [Vector(p) for p in pts]
    if len(C) < 3: return C
    C = [C[0] * 2 - C[1]] + C + [C[-1] * 2 - C[-2]]; out = []
    for i in range(1, len(C) - 2):
        a, b, c, d = C[i - 1:i + 3]
        for q in range(n): t = q / n; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [C[-2]]


def cane(name, pts, r0, r1, mat, rr, gap=(.17, .26), nu=0, hollow=True, wob=.004):
    """沿路徑的竹竿：竹節鼓一圈、頭粗尾細、微微不直；鋸口看得到竹壁和空心。"""
    nu = nu or (12 if r0 > .022 else 9 if r0 > .013 else 7); T = smooth_path(pts); acc = [0.]
    for a, b_ in zip(T, T[1:]): acc.append(acc[-1] + (b_ - a).length)
    Ln = acc[-1]; b = Buf(); sd = rr.uniform(0, 50); tv = rr.random(); ba = rr.uniform(0, 6.3); rg = []; u = None
    def at(t):
        k = max(0, min(len(T) - 2, next((i for i in range(len(acc) - 1) if acc[i + 1] >= t), len(T) - 2))); f = (t - acc[k]) / max(1e-6, acc[k + 1] - acc[k]); return T[k].lerp(T[k + 1], f), (T[k + 1] - T[k]).normalized()
    def ring(t, nd, r, inn=0., push=0.):
        nonlocal u
        c, d = at(max(0, min(Ln, t))); u = d.orthogonal().normalized() if u is None else (u - d * u.dot(d)).normalized(); v = d.cross(u); c = c + d * push + (u * math.cos(ba) + v * math.sin(ba)) * wob * math.sin(math.pi * t / Ln)
        return [b.v(c + r * (math.cos(a) * u + math.sin(a) * v), (math.cos(a) * r + sd, math.sin(a) * r, t + sd), tv=tv, nd=nd, inn=inn) for a in (2 * math.pi * k / nu for k in range(nu))]
    for t, nd, k in rings_of(Ln, rr, gap): rg.append(ring(t, nd, (r0 + (r1 - r0) * t / Ln) * k))
    for A, C in zip(rg, rg[1:]):
        for k in range(nu): b.bm.faces.new((A[k], A[(k + 1) % nu], C[(k + 1) % nu], C[k]))
    for t, s_, r, A in ((0, 1, r0, rg[0]), (Ln, -1, r1, rg[-1])):
        if hollow and r > .012:
            I, J = ring(t, .1, r * .72, 1.), ring(t, .1, r * .68, 1., s_ * r * .9)
            for k in range(nu):
                q = (k + 1) % nu; b.bm.faces.new((A[k], I[k], I[q], A[q])); b.bm.faces.new((I[k], J[k], J[q], I[q]))
            b.bm.faces.new(J)
        else: b.bm.faces.new(ring(t, .1, r, 1.))
    bmesh.ops.recalc_face_normals(b.bm, faces=b.bm.faces); o = b.obj(name, mat); Q.sharp_by_angle(o, 50); return o


def twill(name, S, W, H, p, mat, seed, holes=(), amp=.0034, zig=.03, mask=None):
    """人字紋竹蓆：篾片斜 45 度，壓二挑二，每條都真的一上一下。S(a, s) → (世界座標, 朝外的法線)。
    浮在外面的段只做朝外的面、壓到裡面的段只做朝內的面：兩側都看得到、不用雙面材質，面數也不會加倍。"""
    rr = random.Random(seed); b = Buf(); e = math.sqrt(.5); N_ = int((W + H) / p) + 4; pos = lambda i, j: ((i - j) * p * e, (i + j) * p * e)
    top = lambda a: H + zig * (.5 * P.fb(V(a * 9, seed, 1), 1, 2) - .2)
    def ok(i, j): a, s = pos(i + .5, j + .5); return .0 < a < W and .0 < s < top(a) and (mask is None or mask(a, s))
    def torn(i, j, keep): a, s = pos(i + .5, j + .5); return any(((a - h[0]) / h[2]) ** 2 + ((s - h[1]) / h[3]) ** 2 < keep for h in holes)
    over = lambda i, j: (i - j) % 4 < 2
    def strip(cells, along_i):
        w = p * rr.uniform(.455, .492); sd = rr.uniform(0, 50); tv = rr.random(); no = rr.uniform(0, .3); jit = rr.uniform(-.0008, .0008); R = []
        for n_, (i, j) in enumerate(cells):
            up = over(i, j) == along_i; at_ = lambda q: over(*cells[q]) == along_i if 0 <= q < len(cells) else None
            for f in [g for g, q in ((.22, n_ - 1), (.78, n_ + 1)) if at_(q) != up]:                     # 同一面連著兩格的中間不用再切
                t = (i if along_i else j) + f; o = (amp if up else -amp) + rr.uniform(-.0004, .0004); q = []
                for x in (-1, 1):
                    ii, jj = (t, j + .5 + (x * w + jit) / p) if along_i else (i + .5 + (x * w + jit) / p, t); a, s = pos(ii, jj); a, s = max(-.004, min(W + .004, a)), max(-.004, s); P0, n = S(a, s); q.append((P0 + n * o, (x * w + sd, sd * .7, t * p + sd)))
                R.append((up, q, n, t * p))
        for (u0, q0, n0, d0), (u1, q1, n1, d1) in zip(R, R[1:]):
            d0, d1 = ((d0 + no) % .31) - .155, ((d0 + no) % .31) - .155 + d1 - d0                       # 竹節：同一段兩頭連續算，不要在繞圈的地方多出一節
            for sg in ((1,) if u0 and u1 else (-1,) if not (u0 or u1) else (1, -1)):
                vs = [b.v(q[0], q[1], tv=tv, nd=d, wk=(1. if u0 else 2.) if u0 == u1 else 3.) for q, d in ((q0[0], d0), (q0[1], d0), (q1[1], d1), (q1[0], d1))]; f = b.bm.faces.new(vs); f.normal_update()
                if f.normal.dot(n0) * sg < 0: f.normal_flip()
    def runs(line, along_i):
        cur = []; keep = 1. if along_i or rr.random() < .45 else rr.choice((.0, .25, .5))
        for c in line + [None]:
            if c is not None and ok(*c) and not torn(*c, keep) and rr.random() > .002: cur.append(c)
            else:
                if len(cur) > 1: strip(cur, along_i)
                cur = []
    lo = -int(W / p) - 3
    for j in range(lo, N_): runs([(i, j) for i in range(lo, N_)], True)
    for i in range(lo, N_): runs([(i, j) for j in range(lo, N_)], False)
    return b.raw(name, mat)


def loops(name, c, ax, rx, ry, turns, r, mat, seed=1, pw=.75, tail=.05, pitch=2.0, side=None, three=None, step=0., nu=4):
    """繞在一起的繩圈：ax＝繞的軸，rx／ry＝兩個方向的半徑；最後垂一小截繩頭。"""
    rr = random.Random(seed); ax = Vector(ax).normalized(); u = (Vector(side) - ax * Vector(side).dot(ax)).normalized() if side else ax.orthogonal().normalized(); v = ax.cross(u); pts = []; n = 18; tl = [rr.uniform(-.35, .35) for _ in range(int(turns) + 3)]
    for i in range(int(turns * n) + 1):
        a = i / n * math.tau; j = int(i / n); f = i / n - j; cs, sn = math.cos(a), math.sin(a); k = rr.uniform(.98, 1.03)
        pts.append(Vector(c) + u * (math.copysign(abs(cs) ** pw, cs) * rx * k) + v * (math.copysign(abs(sn) ** pw, sn) * ry * k) + ax * ((i / n - turns / 2) * r * pitch + (tl[j] * (1 - f) + tl[j + 1] * f) * r * 2 * sn))
    if tail: d = (pts[-1] - pts[-2]).normalized(); pts += [pts[-1] + d * .02 + V(0, 0, -.012), pts[-1] + d * .026 + V(0, 0, -tail)]
    if r > .0065 if three is None else three: return P.rope(name, pts, r, mat, nu=4, seg=4, pitch=8.5, seed=seed, taper=True)
    return cord(name, pts, r, mat, seed, nu, step)


def cord(name, pts, r, mat, seed=1, nu=4, step=0.):
    """細草繩：一根管子，粗細一鼓一鼓的（三股太細看不出來，省面數）。"""
    rr = random.Random(seed * 3); g = P.G().layers('tv'); tv = rr.random(); T = P.resample(pts, step or r * 3.4); rings = []
    for i, (p, u, v, t) in enumerate(P.frames(T)): q = r * (1.12 if i % 2 else .86) * (.45 if i in (0, len(T) - 1) else 1); rings.append([g.v(p + (u * math.cos(a) + v * math.sin(a)) * q, tv=tv) for a in (math.tau * k / nu + i * .5 for k in range(nu))])
    g.loft(rings); g.f(*rings[0][::-1]); g.f(*rings[-1]); o = g.obj(name, mat, True); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o


def backing_mat(name='QY_MatBack'):
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); p = N.new('ShaderNodeTexCoord').outputs['Object']; L.new(K.ramp(N, L, K.nz(N, L, 60, 4, .6, None, p), [(.3, (.040, .021, .008)), (.7, (.115, .064, .024))]), B.inputs['Base Color']); B.inputs['Roughness'].default_value = .95; return m


def backing(name, S, W, H, mat, holes=(), step=.11, top=.032):
    """竹蓆夾層的深色底片：篾片之間 2–3 mm 的細縫後面有東西擋著，遊戲裡不會一條條透光。兩面都做；破口的地方留空。"""
    H1 = H - top; b = Buf()
    def lines(a0, a1, cuts):
        q = sorted({a0, a1, *[c for c in cuts if a0 < c < a1]}); out = [q[0]]
        for x in q[1:]: n = max(1, math.ceil((x - out[-1]) / step)); a = out[-1]; out += [a + (x - a) * k / n for k in range(1, n + 1)]
        return out
    A, Z = lines(.006, W - .006, [h[0] + s * h[2] * 1.05 for h in holes for s in (-1, 1)]), lines(.006, H1, [h[1] + s * h[3] * 1.05 for h in holes for s in (-1, 1)]); G = {}
    for sd in (1, -1):
        for i, a in enumerate(A):
            for j, z in enumerate(Z): P0, n = S(a, z); G[sd, i, j] = b.v(P0 + n * .0004 * sd, (a, 0, z))
        for i in range(len(A) - 1):
            for j in range(len(Z) - 1):
                ca, cz = (A[i] + A[i + 1]) / 2, (Z[j] + Z[j + 1]) / 2
                if any(abs(ca - h[0]) < h[2] and abs(cz - h[1]) < h[3] for h in holes): continue
                q = [G[sd, i, j], G[sd, i + 1, j], G[sd, i + 1, j + 1], G[sd, i, j + 1]]; f = b.bm.faces.new(q); f.normal_update()
                if f.normal.dot(S(ca, cz)[1]) * sd < 0: f.normal_flip()
    o = b.raw(name, mat); o['uv_k'] = .16; return o


def cone_back(name, S, R_, mat, holes=(), nr=9, na=36, inset=lambda r: 0.):
    """斗笠夾層的深色底片：圓的，兩面都做，破口留空。"""
    b = Buf(); G = {}
    for sd in (1, -1):
        for i in range(nr + 1):
            for j in range(na): a = math.tau * j / na; r = max(.006, (R_ - .004) * i / nr); q, z = R_ + r * math.sin(a), R_ + r * math.cos(a); P0, n = S(q, z); G[sd, i, j] = b.v(P0 + n * (.0004 * sd - inset(r)), (q, 0, z))
        for i in range(nr):
            for j in range(na):
                r, a = (R_ - .004) * (i + .5) / nr, math.tau * (j + .5) / na; q, z = R_ + r * math.sin(a), R_ + r * math.cos(a)
                if any(abs(q - h[0]) < h[2] * 1.3 and abs(z - h[1]) < h[3] * 1.3 for h in holes): continue
                f = b.bm.faces.new([G[sd, i, j], G[sd, i, (j + 1) % na], G[sd, i + 1, (j + 1) % na], G[sd, i + 1, j]]); f.normal_update()
                if f.normal.dot(S(q, z)[1]) * sd < 0: f.normal_flip()
    o = b.raw(name, mat); o['uv_k'] = .3; return o
