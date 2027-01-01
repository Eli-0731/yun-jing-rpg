"""tack_photo.py：GD37 馬具架 v002 的形體和材質。
每根木頭、皮帶都是「一圈截面沿著中線走」（bar），馬鞍、毯子是「一片有厚度的板」（shell）；高模和低模用同一個函數，只差格數。尺寸從放大重畫的參考圖（art/references/GD37/hi/*.png）量。
顏色：每個面對到圖上自己的那一段（左右邊緣照圖上量的點走，剛好貼到木頭邊），不是從一個方向硬投影；圖上的明暗再推成高低起伏。
單位公尺；正面 −Y；x = 0 是兩個支架中間，z = 0 是地面。正面圖 810 像素一公尺、側面圖 1270 像素一公尺。"""
import bpy, copy, functools, math, os
import numpy as np
import photo_proj as PP
import stone_photo as S2
from clay_sdf import cr, sm, F
HI = os.path.join(S2.REF, 'GD37', 'hi'); CACHE = S2.CACHE; PI = math.pi; H = .0025
fx = lambda p: (np.asarray(p, float) - 745) / 810
fz = lambda p: (1013 - np.asarray(p, float)) / 810
sy = lambda p: (510 - np.asarray(p, float)) / 1270
sz = lambda p: (1520 - np.asarray(p, float)) / 1270


# ---------- 圖 ----------
@functools.lru_cache(None)
def pic(n):
    v = PP.View(os.path.join(HI, n + '.png'), (1, 0, 0, 0), (0, 1, 0, 0), clean=True)
    if n in TINT: v.a = np.clip(v.a * np.array(TINT[n], F), 0, 1); v.tint = True
    return v
TINT = {'saddle_top': (.96, 1.02, 1.08), 'saddle_side': (1.145, 1.215, 1.29), 'blanket_flat': (1.07, 1.07, 1.07)}      # 量中位色調成跟正面圖一樣
def slots(*ns):
    """材質的幾個圖槽：f0、f1…是每個頂點在那張圖上的像素位置，w0、w1…是用多少。"""
    o = []
    for i, n in enumerate(ns): v = copy.copy(pic(n)); v.cf = (f'f{i}', lambda P: P); o.append(v)
    return o
def material(name, vs, **k): return PP.node_mat(name, vs, CACHE, tuple(f'w{i}' for i in range(len(vs))), **k)


def vn(P, cell, seed, oct=2):
    """任意位置的雜訊，−.5…+.5。"""
    T = np.random.default_rng(seed).random((32, 32, 32)); o = 0.; A = 0.
    for q in range(oct):
        x = np.asarray(P, float) / (cell / 2 ** q) + 7.3 * q + 100; i = np.floor(x).astype(int); f = x - i; f = f * f * (3 - 2 * f); i &= 31; j = (i + 1) & 31; g = 0.
        for a, u in ((i[..., 0], 1 - f[..., 0]), (j[..., 0], f[..., 0])):
            for b, v in ((i[..., 1], 1 - f[..., 1]), (j[..., 1], f[..., 1])): g = g + u * v * (T[a, b, i[..., 2]] * (1 - f[..., 2]) + T[a, b, j[..., 2]] * f[..., 2])
        o = o + g * .5 ** q; A += .5 ** q
    return o / A - .5


# ---------- 網格 ----------
def quads(nu, nv, cu, cv): i, j = (q.ravel() for q in np.meshgrid(np.arange(nu if cu else nu - 1), np.arange(nv if cv else nv - 1), indexing='ij')); a, b = (i + 1) % nu, (j + 1) % nv; return np.stack([i * nv + j, i * nv + b, a * nv + b, a * nv + j], 1)
def grid_uv(P, cu, cv, keep=None):
    """低模的貼圖座標：一格一格照實際長度攤成一整塊長方形，接縫只有一條。keep＝哪幾圈要（端面那幾圈交給自動攤）。"""
    nu, nv = P.shape[:2]; E = np.concatenate([P, P[:, :1]], 1) if cv else P; S = np.concatenate([np.zeros((nu, 1)), np.cumsum(np.linalg.norm(np.diff(E, axis=1), axis=2), 1)], 1); S = S - S[:, -1:] / 2; C = P.mean(1); C = np.concatenate([C, C[:1]]) if cu else C; T = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    i, j = (q.ravel() for q in np.meshgrid(np.arange(nu if cu else nu - 1), np.arange(nv if cv else nv - 1), indexing='ij')); a = (i + 1) % nu; return np.stack([np.stack([S[k, l], T[t]], 1) for k, l, t in ((i, j, i), (i, j + 1, i), (a, j + 1, i + 1), (a, j, i + 1))], 1), np.ones(len(i), bool) if keep is None else keep[i] & keep[a]
def vnorm(X, Q):
    d = np.cross(X[Q[:, 2]] - X[Q[:, 0]], X[Q[:, 3]] - X[Q[:, 1]]); i = Q.ravel(); N = np.stack([np.bincount(i, np.repeat(d[:, a], 4), len(X)) for a in range(3)], 1); return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
def volume(X, Q): a, b, c, d = (X[Q[:, i]] for i in range(4)); return float((a * (np.cross(b, c) + np.cross(c, d))).sum())
def poly(*P, soft=4.):
    """圖上幾個多邊形（像素）裡面＝1、外面＝0，邊往內漸層。"""
    def one(q, A):
        A = np.array(A, float); d = np.full(len(q), 1e9); ins = np.zeros(len(q), bool)
        for a, b in zip(A, np.roll(A, -1, 0)): e = b - a; t = np.clip((q - a) @ e / (e @ e), 0, 1); d = np.minimum(d, np.hypot(*(q - a - t[:, None] * e).T)); ins ^= ((a[1] > q[:, 1]) != (b[1] > q[:, 1])) & (q[:, 0] < (b[0] - a[0]) * (q[:, 1] - a[1]) / (b[1] - a[1] + 1e-12) + a[0])
        return sm(np.where(ins, d, 0), 0, soft)
    return lambda q: np.max([one(q, A) for A in P], 0)
PF = lambda X: np.stack([745 + X[:, 0] * 810, 1013 - X[:, 2] * 810], 1)                    # 位置 → 正面圖像素
PB = lambda X: np.stack([803 - X[:, 0] * 820, 1018 - X[:, 2] * 810], 1)                    # 位置 → 背面圖像素（背面圖整個偏 3.4 公分，跟正面對齊）
PBS = lambda X: np.stack([np.interp(X[:, 0], (-.30, -.279, -.141, .180, .257, .28), (1048, 1027, 926, 648, 546, 516)), 1018 - X[:, 2] * 810], 1)      # 背面圖的馬鞍比正面圖寬，分段對齊


def emit(name, X, Q, vs=None, maps=(), mat=None, amp=.012, crack=.02, pj=(), g=None, dn=1.):
    """頂點＋四邊面 → 物件。maps＝[(圖槽, 像素座標, 權重)]；高模照圖上的明暗推出起伏：暗的凹、很暗的裂縫再深一點。"""
    X = X.astype(float)
    if volume(X, Q) < 0: Q = Q[:, ::-1]; g = g and (g[0][:, ::-1], g[1])
    if vs:
        if pj:                                                                           # pj＝[(圖槽, −1 正面／+1 背面, 位置→像素, 遮罩, 朝向門檻)]
            N, tot, add = vnorm(X, Q)[:, 1], 0., []
            for i, sg, to, mk, a, b in pj: q = to(X); w = sm(sg * N, a, b) * sm(sg * X[:, 1], .002, .02); k = w > 0; w[k] *= mk(q[k]); add.append((i, q, w)); tot = tot + w
            maps = [(i, uv, w * (1 - np.minimum(tot, 1))) for i, uv, w in maps] + add
        maps = [(i, np.concatenate([uv, uv[:, :1] * 0], 1), w) for i, uv, w in maps]; W = sum(w for _, _, w in maps) + 1e-9; h = sum(np.where(w > 1e-3, vs[i].samp('hp', uv), 0) * w for i, uv, w in maps) / W; X = X + vnorm(X, Q) * (h * amp - crack * np.clip(-h - .05, 0, .25))[:, None]
    me = bpy.data.meshes.new(name); me.vertices.add(len(X)); me.vertices.foreach_set('co', X.astype(F).ravel()); me.loops.add(Q.size); me.loops.foreach_set('vertex_index', Q.astype(np.int32).ravel()); me.polygons.add(len(Q)); me.polygons.foreach_set('loop_start', np.arange(0, Q.size, 4, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(Q), bool)); me.update(calc_edges=True)
    if vs:
        for i, uv, w in maps: me.attributes.new(f'f{i}', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', uv.astype(F).ravel()); me.attributes.new(f'w{i}', 'FLOAT', 'POINT').data.foreach_set('value', w.astype(F))
        lum = sum(np.where(w > 1e-3, vs[i].samp('rgb', uv) @ np.array((.3, .59, .11), F), 0) * w for i, uv, w in maps) / W; me.attributes.new('mo', 'FLOAT', 'POINT').data.foreach_set('value', np.clip(1.25 - 1.7 * lum, 0, 1).astype(F)); me.materials.append(mat)
    else:
        me.uv_layers.new(name='NUV').data.foreach_set('uv', g[0].astype(F).ravel()); me.attributes.new('gk', 'INT', 'FACE').data.foreach_set('value', g[1].astype(np.int32)); me.attributes.new('dn', 'FLOAT', 'FACE').data.foreach_set('value', np.broadcast_to(np.asarray(dn, F), len(Q)).copy()); weld(me)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def weld(me, d=2e-5):
    """低模：端面收到中心的那一圈點併成一個，拿掉沒有面積的面。"""
    import bmesh
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=d); bmesh.ops.dissolve_degenerate(b, edges=b.edges[:], dist=1e-6); bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4]); b.to_mesh(me); b.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.update()


# ---------- 一圈截面沿著中線走 ----------
def ring(ns, nc, rnd=False):
    """圓角矩形的一圈：點 = U·(A1·(hw−rc) + A2·rc) + V·(B1·(hd−rc) + B2·rc)。四個面依序朝 −V、+U、+V、−U；回傳 (A1, A2, B1, B2, 法線角)。"""
    o = []
    for k, (su, sv) in enumerate(((1, -1), (1, 1), (-1, 1), (-1, -1))):
        pu, pv = ((-1, -1), (1, -1), (1, 1), (-1, 1))[k]; a0 = -90 + 90 * k; ca, sa = math.cos(math.radians(a0)), math.sin(math.radians(a0))
        if not rnd: o += [(pu + (su - pu) * j / ns, ca, pv + (sv - pv) * j / ns, sa, a0) for j in range(1, ns)]
        for j in range(nc if rnd else nc + 1): a = a0 + 90 * j / nc; o.append((su, math.cos(math.radians(a)), sv, math.sin(math.radians(a)), a))
    return np.array(o, float).T


def bar(name, path, U, V, hw, hd, rc, maps, vs, mat, hi=True, lo=(4, 1, 1), re=(.006, .006), rnd=False, shape=None, amp=.0050, crack=.012, h=H, ts=None, pj=()):
    """path (m, 3)＝中線；U、V＝截面兩軸（固定或每點一個）；hw、hd＝半寬；rc＝角的圓半徑；re＝兩頭收圓的半徑；lo＝低模的（段數, 每邊格數, 角格數）。maps(t, a, b, 角, 端, 哪一頭)→[(圖槽, 像素, 權重)]。"""
    path = np.asarray(path, float); m = len(path); br = lambda q, n=1: np.broadcast_to(np.asarray(q, float), (m, n) if n > 1 else (m,)); U, V, hw, hd, rc = br(U, 3), br(V, 3), br(hw), br(hd), br(rc); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; T = L[-1]
    if hi: ns, nc = max(1, math.ceil(2 * float((np.maximum(hw, hd) - rc).max()) / h)), max(3, math.ceil(float(rc.max()) * PI / 2 / h)); nb = max(3, math.ceil(T / h)); nr = max(3, math.ceil(max(re) * 1.6 / h)); nk = max(3, math.ceil(float(np.maximum(hw, hd).max()) / h))
    else: nb, ns, nc = lo; nr, nk = 1, 1
    A1, A2, B1, B2, ang = ring(ns, nc, rnd); R = []                                          # 每一圈：(沿線位置, 內縮, 收到中心的比例, 端面角)
    f0 = [(90 - 90 * j / nr) for j in range(nr + 1)]; R += [(0., re[0], j / nk, 90., 0) for j in range(nk)] + [(re[0] * (1 - math.sin(math.radians(p))), re[0] * (1 - math.cos(math.radians(p))), 1., p, 0) for p in f0]; body = [re[0] + (T - re[0] - re[1]) * j / nb for j in range(1, nb)] if ts is None or hi else [q for q in ts]; R += [(q, 0., 1., 0., 0 if q < T / 2 else 1) for q in body]; R += [(T - re[1] * (1 - math.sin(math.radians(p))), re[1] * (1 - math.cos(math.radians(p))), 1., p, 1) for p in f0[::-1]] + [(T, re[1], j / nk, 90., 1) for j in range(nk - 1, -1, -1)]
    s, e, k, pe, side = (np.array(q, float)[:, None] for q in zip(*R)); I = lambda q: np.interp(s[:, 0], L, q)[:, None]; I3 = lambda q: np.stack([np.interp(s[:, 0], L, q[:, i]) for i in range(3)], 1)[:, None, :]
    w_, d_, r_ = I(hw) - e, I(hd) - e, np.minimum(np.maximum(I(rc) - e * .5, .0004), np.minimum(I(hw) - e, I(hd) - e)); a, b = (A1 * (w_ - r_) + A2 * r_) * k, (B1 * (d_ - r_) + B2 * r_) * k; u, v = I3(U), I3(V); u = u / np.linalg.norm(u, axis=2, keepdims=True); v = v / np.linalg.norm(v, axis=2, keepdims=True); P = I3(path) + u * a[..., None] + v * b[..., None]
    if shape is not None: N = u * np.cos(np.radians(ang))[None, :, None] + v * np.sin(np.radians(ang))[None, :, None]; P = P + N * (shape(P, N) * k * np.cos(np.radians(pe)))[..., None]
    X, Q = P.reshape(-1, 3), quads(*P.shape[:2], False, True); M = [(i, uv.reshape(-1, 2), np.broadcast_to(w, a.shape).ravel()) for i, uv, w in maps(np.broadcast_to(s / T, a.shape), a / I(hw), b / I(hd), np.broadcast_to(ang, a.shape), sm(pe, 35, 62), side)] if hi else ()
    return emit(name, X, Q, vs if hi else None, M, mat, amp, crack, pj, None if hi else grid_uv(P, False, True, pe[:, 0] < 46))


wrap180 = lambda a: (a + 180) % 360 - 180
def strip(nodes, inset=.95):
    """圖上的一條：nodes＝[(t, 左緣 x, 左緣 y, 右緣 x, 右緣 y)]；(t, u) → 像素，u 從 −1（左）到 +1（右）。"""
    n = np.array(nodes, float); n = n[np.argsort(n[:, 0])]
    def f(t, u): q = [np.interp(t, n[:, 0], n[:, i]) for i in range(1, 5)]; k = (np.clip(u, -1, 1) * inset + 1) / 2; return np.stack([q[0] + (q[2] - q[0]) * k, q[1] + (q[3] - q[1]) * k], -1)
    return f
def rect(x0, y0, x1, y1, ax='y', flip=False, n=1.):
    """圖上一個框當一條：ax＝t 沿著哪個方向走；n＝來回重複幾次。"""
    def f(t, u): t = np.abs((t * n + 1) % 2 - 1) if n > 1 else t; u = -u if flip else u; k = (np.clip(u, -1, 1) * .95 + 1) / 2; return np.stack([x0 + (x1 - x0) * k, y0 + (y1 - y0) * t], -1) if ax == 'y' else np.stack([x0 + (x1 - x0) * t, y1 + (y0 - y1) * k], -1)
    return f
def faces(S, E=None):
    """方木：S＝{面: (圖槽, 條)}，面 0–3 依序朝 −V、+U、+V、−U；E＝(圖槽, 端面中心 x, y, 半寬像素, 半高像素)。"""
    def g(t, a, b, ang, we, side):
        o = [(i, f(t, (a, b, -a, -b)[k]), (1 - sm(np.abs(wrap180(ang - (-90 + 90 * k))), 33, 57)) * (1 - we)) for k, (i, f) in S.items()]
        if E: i, cx, cy, rx, ry = E; o.append((i, np.stack([cx + a * rx * np.where(side > .5, -1, 1), cy - b * ry], -1), np.broadcast_to(we, a.shape)))
        return o
    return g
def stick(i, f, E=None, turn=0., j=None, f2=None):
    """圓木：一條圖從正面往兩邊鋪到背後（到背面中線折回來，沒有接縫）；給 j、f2 就背面用另一張。"""
    def g(t, a, b, ang, we, side):
        d = wrap180(ang + 90 + turn); u = np.where(np.abs(d) <= 90, d, np.sign(d) * (180 - np.abs(d))) / 90; o = [(i, f(t, u if f2 is None else np.clip(d / 90, -1, 1)), (1. if f2 is None else 1 - sm(np.abs(d), 78, 102)) * (1 - we))]
        if f2 is not None: q = wrap180(ang - 90 + turn); o.append((j, f2(t, np.clip(-q / 90, -1, 1)), (1 - sm(np.abs(q), 78, 102)) * (1 - we)))
        if E: k, cx, cy, rx, ry = E; o.append((k, np.stack([cx + b * rx * np.where(side > .5, 1, -1), cy - a * ry], -1), np.broadcast_to(we, a.shape)))
        return o
    return g


# ---------- 木架 ----------
ROD = {-.350: (.803, .8227), .374: (.803, .8698)}                                           # 橫插銷的高度：(後端, 前端)
def rod_top(x, y): a, b = ROD[x]; return a + (b - a) * (.088 - np.asarray(y, float)) / .324 + .0205
WOODPIC = ('frame_front', 'frame_side', 'frame_back', 'frame_side', 'frame_side', 'front')
# 前腿在正面圖上的左右緣（像素），左、右兩組支架
LF = np.array([(275, 365, 425), (320, 360, 424), (360, 353, 423), (400, 347, 421), (500, 333, 413), (600, 321, 405), (700, 310, 396), (780, 299, 389), (860, 289, 385), (900, 284, 384), (940, 276, 381), (970, 271, 379), (1005, 272, 375)], float)
RF = np.array([(315, 1058, 1117), (360, 1060, 1125), (400, 1063, 1130), (500, 1070, 1142), (600, 1078, 1152), (700, 1085, 1160), (780, 1090, 1169), (860, 1097, 1183), (900, 1101, 1189), (940, 1105, 1198), (970, 1107, 1205), (1005, 1110, 1210)], float)
LB = np.array([(285, 1104, 1160), (400, 1108, 1176), (500, 1114, 1192), (600, 1121, 1205), (700, 1129, 1219), (780, 1136, 1231), (860, 1143, 1242), (900, 1147, 1248), (940, 1150, 1257), (1005, 1154, 1262)], float)       # 背面圖：左右相反
RB = np.array([(340, 389, 448), (400, 379, 445), (500, 366, 440), (600, 355, 434), (700, 345, 429), (780, 339, 426), (860, 330, 424), (900, 325, 423), (940, 319, 421), (1005, 314, 417)], float)
CZ, CZ_UP = .2385, .0275                                                                     # 兩頭短橫木的高度（中心）；比側面圖直接換算的高多少（照柱頂對齊以後的位置）
# 腿在側面圖上的外緣、內緣（離中線幾像素，兩條腿平均）
SL = np.array([(300, 80, 0), (340, 88, 0), (400, 100, 0), (430, 106, 6), (520, 125, 23), (600, 143, 38.5), (700, 166, 57), (800, 188, 76), (900, 210.5, 93), (1000, 232.5, 111), (1100, 254.5, 128.5), (1190, 274.5, 145), (1300, 299.5, 161), (1340, 310, 166), (1380, 318, 172), (1420, 327.5, 175.5), (1460, 336.5, 187), (1505, 341, 192)], float)


def leg_y(z): return np.interp(-np.asarray(z, float), -sz(SL[:, 0]), SL[:, 1] / 1270)          # 前腿的正面離中線多遠


def mud(P, N):
    """木頭表面大一點的高低，加上腳邊裹的泥。"""
    z = P[..., 2]; k = 1 - sm(z, .055, .205); return .0032 * vn(P * (1, 1, .28), .045, 3) + k * (.0125 * vn(P, .034, 11) + .0065 * vn(P, .014, 12) + .0022)
def wobble(P, N): return .0040 * vn(P, .055, 5) + .0016 * vn(P, .02, 6)


def leg(name, E, sg, G, hi, mat, vs, side, foot=1.):
    """一條腿：E＝正面圖的左右緣、G＝(圖槽, 那張圖的左右緣)、sg＝−1 前腿、+1 後腿；side＝(外側面、內側面)各用側面圖的哪條腿。"""
    z0 = fz(E[0, 0]); zs = np.r_[z0, [q for q in np.linspace(z0, 0, 26)[1:-1]], 0.]; x = lambda i: np.interp(-zs, -fz(E[:, 0]), fx(E[:, i])); a, b = x(1), x(2); o, n = (np.interp(-zs, -sz(SL[:, 0]), SL[:, i] / 1270) for i in (1, 2)); C = np.stack([(a + b) / 2, sg * (o + n) / 2, zs], 1); t_ = lambda y, conv: (z0 - conv(y)) / z0
    front = strip([(t_(q[0], fz), q[1], q[0], q[2], q[0]) for q in G[1]])
    def sd(leg_, flip):                                                                  # 側面圖上的左腿（+1）或右腿（−1）
        rows = [q for q in SL if sz(q[0]) < z0 + .02]; up = lambda r: sz(r) + CZ_UP * float(np.interp(r, (1000, 1100, 1190, 1310, 1420, 1505), (0, .62, 1, 1, .5, 0)))      # 圖上榫頭畫在哪，跟著短橫木抬到同一個高度
        e = [(t_(q[0], up), 510 - leg_ * q[1], q[0], 510 - leg_ * max(q[2], 4), q[0]) for q in rows]; e = [(t, min(p, r), y, max(p, r), y2) for t, p, y, r, y2 in e]; return strip([(t, r, y, p, y2) for t, p, y, r, y2 in e] if flip else e, .92)
    fa = {0 if sg < 0 else 2: (G[0], front), 3: (1, sd(side[0], False)), 1: (3, sd(side[1], True)), 2 if sg < 0 else 0: (2 if G[0] == 0 else 0, G[2])}; zl = (.70, .52, .34, .205, .165, .125, .085, .045); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; ts = [float(np.interp(-q, -zs, L)) for q in zl]
    return bar(name, C, (1, 0, 0), (0, 1, 0), (b - a) / 2, (o - n) / 2, .0135, faces(fa, (4, 507, 395, 44, 44)), vs, mat, hi, (8, 1, 1), (.006, .003), shape=mud, ts=ts)


def flipx(f): return lambda t, u: f(t, -u)
def beam_px(x):
    """橫木在正面圖上被腿、插銷擋到的地方，改拿旁邊的木紋鏡射過來。"""
    p = 745 + x * 810; p = np.where((p > 392) & (p < 492), 984 - p, p); return np.where((p > 1022) & (p < 1088), 2044 - p, p)
def beam_bk(x): p = 772 - x * 822; p = np.where((p > 1080) & (p < 1126), 2160 - p, p); return p


def frame(hi=True, mat=None, vs=None):
    """木架：橫木、兩組 A 字腿、頂塊、下橫桿、插銷。"""
    o = []; X, Y, Z = (1., 0, 0), (0, 1., 0), (0, 0, 1.); add = lambda n, *a, **k: o.append(bar(n, *a, vs, mat, hi, **k)); x0, x1 = fx(303.5), fx(1198.5); zb = .8846; rb = .0545
    f = lambda t, u: np.stack([beam_px(x0 + (x1 - x0) * t), 296.5 - u * 43], -1); g = lambda t, u: np.stack([beam_bk(x0 + (x1 - x0) * t), 305.5 - u * 40], -1); xs = np.linspace(x0, x1, 40)
    add('Beam', np.stack([xs, .0022 * np.sin(xs * 7 + 1), zb + .0016 * np.sin(xs * 9)], 1), Z, Y, rb * (1 + .018 * np.sin(xs * 13)), rb, rb, stick(0, f, (4, 507, 395, 49, 49), j=2, f2=g), lo=(7, 1, 3), re=(.013, .013), rnd=True, shape=wobble)
    lb, rb_ = strip([((.911 - fz(q[0])) / .911, q[1], q[0], q[2], q[0]) for q in LB]), strip([((.862 - fz(q[0])) / .862, q[1], q[0], q[2], q[0]) for q in RB]); lf, rf = strip([((.911 - fz(q[0])) / .911, q[1], q[0], q[2], q[0]) for q in LF]), strip([((.862 - fz(q[0])) / .862, q[1], q[0], q[2], q[0]) for q in RF])
    o += [leg('LegLF', LF, -1, (0, LF, rb_), hi, mat, vs, (-1, 1)), leg('LegLB', LF, 1, (2, LB, rf), hi, mat, vs, (1, -1)), leg('LegRF', RF, -1, (0, RF, lb), hi, mat, vs, (1, -1)), leg('LegRB', RF, 1, (2, RB, lf), hi, mat, vs, (-1, 1))]
    zs = np.array([1.059, 1.0512, 1.0394, 1., .96, .9291, .899]); hd = np.interp(-zs, -np.array([1.059, 1.0512, 1.0394, 1., .9291, .899]), np.array([56, 58, 62.5, 70.5, 88, 95.5]) / 1270)                          # 頂塊：正面有榫眼、側面看得到兩條腿的接縫；下面蓋住腿的頂端，側面看是同一根
    sd = [(0, 449, 178, 565, 178), (.123, 444, 200, 569, 200), (.369, 436, 250, 577, 250), (.762, 421, 330, 593, 330), (1, 415, 377, 605, 377)]
    add('Block', np.stack([zs * 0 + fx(400), zs * 0, zs], 1), X, Y, .0436, hd, .011, faces({0: (0, strip([(0, 367, 156, 435, 156), (.79, 367, 255, 435, 255), (1, 367, 228, 435, 228)])), 2: (2, strip([(0, 1090, 170, 1160, 170), (.79, 1090, 263, 1160, 263), (1, 1090, 236, 1160, 236)])), 3: (1, strip(sd)), 1: (3, strip([(t, r, y, l, y) for t, l, y, r, _ in sd]))}, (4, 507, 395, 40, 40)), lo=(3, 1, 1), re=(.009, .0015), shape=wobble)
    xs = np.linspace(-.505, .490, 60); tp = np.interp(xs, (-.476, -.452, .438, .462), (.2710, .2785, .2785, .2710)); cz = CZ; add('Rail', np.stack([xs, xs * 0, (tp + .2015) / 2 + .002 * np.sin(xs * 8)], 1), Z, Y, (tp - .2015) / 2, .0345, .011, faces({0: (0, rect(388, 788, 1092, 849, 'x')), 2: (2, flipx(lambda t, u: rect(428, 795, 1138, 856, 'x')(1 - t, u))), 1: (1, rect(345, 1207, 692, 1252, 'x', n=2.6)), 3: (3, rect(345, 1252, 692, 1297, 'x', n=2.6))}), lo=(4, 1, 1), re=(.004, .004), shape=wobble, ts=(.037, .065, .36, .64, .935, .961))
    for nm, x, sg, yb in (('CrossL', -.502, -1, (510 - 340, 510 - 695)), ('CrossR', .487, 1, (165, -180))):
        out, inn = (0, 2) if sg < 0 else (2, 0); add(nm, [(x, y, cz) for y in np.linspace(.146, -.146, 8)], Z, X, .0370, .0265, .010, faces({out: (1, rect(345, 1207, 692, 1299, 'x') if sg < 0 else flipx(lambda t, u: rect(345, 1207, 692, 1299, 'x')(1 - t, u))), inn: (3, flipx(rect(345, 1207, 692, 1299, 'x'))), 1: (2, rect(440, 795, 760, 826, 'x')), 3: (0, rect(480, 820, 800, 849, 'x'))}), lo=(2, 1, 1), shape=wobble)
        for y, bx in ((.1535, (281, 1203, 339, 1299)), (-.1610, (689, 1203, 752, 1299))):   # 露在腿外面的榫頭
            xo = float(np.interp(-cz, -fz((LF if sg < 0 else RF)[:, 0]), fx((LF if sg < 0 else RF)[:, 1 if sg < 0 else 2]))) + sg * .0085; add(nm + 'T', [(xo, y, cz - .0005), (xo - sg * .022, y, cz - .0005)], Y, Z, .0238, .0375, .007, faces({k: (1, rect(bx[0], bx[1], bx[2], bx[3])) for k in (0,)} | {1: (3, rect(bx[0], bx[1], bx[2], bx[3])), 2: (2, rect(1195, 643, 1232, 692)), 3: (0, rect(297, 640, 340, 688))}, (4, (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2, (27 if sg < 0 else -27), 44)), lo=(1, 1, 1), re=(.004, .002), h=.0018)
    for x, s2, bf, bb in ((fx(321), -1, (297, 637, 345, 689), (1193, 641, 1233, 693)), (fx(1144), 1, (1120, 645, 1168, 697), (340, 647, 386, 699))):                                      # 腿上的方插銷，前後各一
        for sg, (i, q) in ((-1, (0, bf)), (1, (2, bb))): add('Peg', [(x, sg * .203, .431), (x, sg * .150, .431)], X, Z, .0290, .0325, .007, faces({0: (1, rect(281, 1203, 339, 1299)), 1: (3, rect(689, 1203, 752, 1299)), 2: (5, rect(300, 640, 342, 686)), 3: (4, rect(281, 1203, 339, 1299))}, (i, (q[0] + q[2]) / 2, (q[1] + q[3]) / 2, (q[2] - q[0]) / 2 - 1, (q[3] - q[1]) / 2 - 1)), lo=(1, 1, 1), re=(.0055, .002), h=.0018)
    for x, (za, zb_) in ROD.items(): add('Rod', [(x, .088, za), (x, -.236, zb_)], X, Z, .0172, .0205, .0145, faces({0: (1, rect(215, 447, 380, 523, 'x')), 1: (3, rect(215, 447, 380, 523, 'x')), 2: (4, rect(215, 447, 380, 523, 'x')), 3: (5, rect(310, 300, 430, 335, 'x'))}, (0, 461 if x < 0 else 1052.5, 347 if x < 0 else 308.5, 13, 14 if x < 0 else 16)), lo=(2, 1, 1), re=(.004, .008), h=.0018)
    return o


# ---------- 草叉 ----------
def frames(P, up=(0, -1, 0)):
    """曲線的截面軸：U＝side、V＝往前。"""
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); V = np.array(up, float) - T * (T @ np.array(up, float))[:, None]; V /= np.linalg.norm(V, axis=1, keepdims=True); return np.cross(T, V), -V
FORK0, FORK1 = np.array((.640, -.181, 0.)), np.array((.4325, -.0560, 1.022))
TINE = {'TineL': [(998, 46, 2.6), (1002, 62, 5), (1007, 80, 6.4), (1012.5, 100, 7.4), (1019, 130, 8.2), (1025, 150, 9), (1035, 166, 9.6), (1050, 176, 10), (1068, 180, 10), (1080, 186, 9)], 'TineM': [(1038, 21, 2.6), (1043, 35, 5), (1049.5, 50, 6.4), (1060.5, 80, 7.4), (1065, 100, 8.2), (1071, 130, 9), (1077, 155, 9.6), (1084, 185, 10)], 'TineR': [(1080, 8, 2.6), (1086, 22, 5), (1098, 50, 6.8), (1108, 80, 7.8), (1112, 100, 8.2), (1115, 128, 9), (1110, 148, 9.6), (1100, 165, 10), (1087, 178, 9.5)]}
def fork(hi=True, mat=None, vs=None):
    o = []; P = np.stack([FORK0 + (FORK1 - FORK0) * t + np.array((.0022, .0015, 0)) * math.sin(t * 9) for t in np.linspace(0, 1, 24)]); U, V = frames(P); h_ = strip([(0, 1235, 1002, 1262, 996), (.02, 1230, 985, 1261, 978), (.30, 1190, 790, 1220, 783), (.60, 1148, 575, 1176, 569), (.92, 1090, 305, 1116, 299), (.94, 1088, 290, 1114, 284), (1, 1086, 262, 1112, 257)], .74); r = .0160 * (1 + .05 * np.sin(np.arange(24) * 1.7)); o.append(bar('ForkHandle', P, U, V, r, r, r, stick(5, h_, (4, 507, 395, 40, 40), j=4, f2=rect(338, 800, 382, 1080, n=2.6)), vs, mat, hi, (6, 1, 2), (.005, .004), True, lambda P, N: wobble(P, N) * .45, amp=.007, crack=.012, h=.002))
    for k, q in TINE.items():
        q = cr(np.array(q, float), 6); z = fz(q[:, 1]); P = np.stack([fx(q[:, 0]) + .0155, -.0560 - .16 * np.maximum(z - 1.02, 0) - .55 * np.maximum(z - 1.05, 0) ** 2, z], 1); U, V = frames(P); L = np.r_[0, np.cumsum(np.hypot(*np.diff(q[:, :2], axis=0).T))]
        o.append(bar('Fork' + k, P, U, V, q[:, 2] / 810, q[:, 2] / 810, q[:, 2] / 810, stick(1, rect(*{'TineL': (336, 800, 384, 1080), 'TineM': (640, 810, 688, 1090), 'TineR': (300, 960, 348, 1190)}[k])), vs, mat, hi, (7, 1, 2), (.0030, .002), True, None, amp=.0022, crack=.004, h=.0016))
    return o


# ---------- 有厚度的板、封閉的圈 ----------
def resample(P, n): L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, L[-1], n); return np.stack([np.interp(t, L, P[:, i]) for i in range(P.shape[1])], 1)
def ticks(n, L, e): return np.r_[0, np.linspace(e, L - e, n), L] / L
def shell(name, S, LU, LV, th, out, inn, vs, mat, up, hi=True, lo=(8, 10), h=H, rb=None, welt=0., amp=.010, crack=.012, tu=None, tv=None, pj=()):
    """一片有厚度的板。S(u, v)→外面那一側的位置（u、v 是 0…1 的格子）；LU、LV＝大約的邊長；四邊收圓、welt＝邊上凸起的滾邊；up＝外面大致朝哪。out、inn(u, v)→外面、裡面的 [(圖槽, 像素, 權重)]。"""
    rb = rb or th * .9; e = rb * .75; u, v = (np.linspace(0, 1, max(4, int(L / h))) if hi else (t if t is not None else ticks(n, L, e)) for L, n, t in ((LU, lo[0], tu), (LV, lo[1], tv))); nu, nv = len(u), len(v); U_, V_ = np.meshgrid(u, v, indexing='ij'); M = S(U_, V_)
    N = np.cross(np.gradient(M, axis=0), np.gradient(M, axis=1)); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-12; c = M[nu // 2, nv // 2]; N *= np.sign(float(N[nu // 2, nv // 2] @ np.array(up(c) if callable(up) else up, float)))
    du = np.r_[0, np.cumsum(np.linalg.norm(np.diff(M, axis=0), axis=2).mean(1))]; dv = np.concatenate([np.zeros((nu, 1)), np.cumsum(np.linalg.norm(np.diff(M, axis=1), axis=2), 1)], 1); d = np.minimum(np.minimum(du, du[-1] - du)[:, None], np.minimum(dv, dv[:, -1:] - dv)); k = np.sqrt(1 - (1 - np.clip(d / rb, 0, 1)) ** 2); w_ = welt * np.exp(-((d - rb * 1.1) / (rb * .85)) ** 2)
    A = (M - N * (th / 2 * (1 - k) - w_)[..., None]).reshape(-1, 3); B = (M - N * (th / 2 + (th / 2 + w_ * .3) * k)[..., None]).reshape(-1, 3); n = nu * nv; edge = np.zeros((nu, nv), bool); edge[[0, -1]] = True; edge[:, [0, -1]] = True; ix = np.arange(n) + n; ix[edge.ravel()] = np.arange(n)[edge.ravel()]; q = quads(nu, nv, False, False); Q = np.concatenate([q, ix[q][:, ::-1]]); X = np.concatenate([A, B]); use = np.unique(Q); re = np.zeros(2 * n, int); re[use] = np.arange(len(use)); M_ = []; g = None
    if not hi: a = grid_uv(M, False, False)[0]; b = a[:, ::-1] * (-1, 1) - (a[..., 0].max() * 2 + .05, 0); g = (np.concatenate([a, b]), np.ones(2 * len(q), bool)); dn = np.r_[np.ones(len(q)), np.full(len(q), .34)]      # 裡面那一側看不到多少，貼圖縮小
    if hi:
        a = {i: (uv, w) for i, uv, w in out(U_, V_)}; b = {i: (uv, w) for i, uv, w in inn(U_, V_)}; z2, z1 = np.zeros((n, 2)), np.zeros(n)
        for i in sorted(set(a) | set(b)): f = lambda t: (t[i][0].reshape(-1, 2), np.broadcast_to(t[i][1], (nu, nv)).ravel()) if i in t else ((a if i in a else b)[i][0].reshape(-1, 2), z1); (p, w), (p2, w2) = f(a), f(b); M_.append((i, np.concatenate([p, p2])[use], np.concatenate([w, w2])[use].astype(float)))
    return emit(name, X[use], re[Q], vs if hi else None, M_, mat, amp, crack, pj, g, 1. if hi else dn)
def hoop(name, path, U, V, hw, hd, rc, maps, vs, mat, hi=True, lo=(16, 1, 1), h=.0016, amp=.006, crack=.01, rnd=False):
    """封閉的一圈（馬鐙、扣環、韁繩圈）。"""
    m = len(path); br = lambda q, k=1: np.broadcast_to(np.asarray(q, float), (m, k) if k > 1 else (m,)).astype(float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([path, path[:1]]), axis=0), axis=1))]; n = max(12, int(L[-1] / h)) if hi else lo[0]; s = np.arange(n) / n * L[-1]; cy = lambda q: np.interp(s, L, np.r_[q, q[:1]]); I3 = lambda q: np.stack([cy(q[:, i]) for i in range(3)], 1)
    hw, hd, rc = (cy(br(q))[:, None] for q in (hw, hd, rc)); ns, nc = (max(1, math.ceil(2 * float((np.maximum(hw, hd) - rc).max()) / h)), max(3, math.ceil(float(rc.max()) * 1.57 / h))) if hi else lo[1:]; A1, A2, B1, B2, ang = ring(ns, nc, rnd); a, b = A1 * (hw - rc) + A2 * rc, B1 * (hd - rc) + B2 * rc; u, v = (lambda q: q / np.linalg.norm(q, axis=1, keepdims=True))(I3(br(U, 3))), (lambda q: q / np.linalg.norm(q, axis=1, keepdims=True))(I3(br(V, 3))); P = I3(np.asarray(path, float))[:, None] + u[:, None] * a[..., None] + v[:, None] * b[..., None]
    M = [(i, uv.reshape(-1, 2), np.broadcast_to(w, a.shape).ravel()) for i, uv, w in maps(P, np.broadcast_to((s / L[-1])[:, None], a.shape), a / hw, b / hd, np.broadcast_to(ang, a.shape))] if hi else (); return emit(name, P.reshape(-1, 3), quads(n, P.shape[1], True, True), vs if hi else None, M, mat, amp, crack, (), None if hi else grid_uv(P, True, True))


# ---------- 馬鞍 ----------
LEAPIC = ('saddle_top', 'saddle_end', 'saddle_side', 'front', 'back')
ip = lambda x, xs, ys: np.interp(x, xs, ys)
ARY = np.array([0, .043, .076, .108, .134, .152, .163, .1645, .157]); ARZ = np.array([1.150, 1.1436, 1.1254, 1.095, 1.053, 1.003, .947, .9135, .889])            # 鞍橋的外緣（側面圖）：從頂點往下
ARC = {'Pommel': (ARZ, (-.279, -.274, -.260, -.236, -.206, -.186, -.172, -.163, -.156), (-.162, -.162, -.1625, -.161, -.157, -.1485, -.135, -.127, -.128), (.104, .100, .088, .070, .054, .044, .036, .030, .024), (1, .93, .70, .45, .20, 0, 0, 0, 0)),
       'Cantle': (1.128 - (1.150 - ARZ) * .816, (.257, .257, .257, .256, .249, .230, .212, .201, .192), (.176, .176, .175, .172, .169, .167, .165, .164, .164), (.085, .082, .074, .062, .052, .044, .036, .030, .024), (.45, .42, .35, .22, .10, 0, 0, 0, 0))}
TOPSH = np.array([(0, .48), (.13, .13), (.42, 0), (.667, .115), (.93, .67), (1, 1), (.675, .865), (.31, .71), (.077, .73)]); SIDSH = np.array([(0, .5), (.14, .12), (.5, 0), (.88, .12), (1, .55), (1, .97), (.62, 1), (.25, .93), (.04, .84)])      # 截面九個點（橫向 0–1 從外唇到座面側、徑向 0–1 從外緣往內）
def arch(which, s):
    """鞍橋外緣上的點和朝內的法線；s −1（前下）… 0（頂）… 1（後下）。"""
    z = ARC[which][0]; k = np.arange(-8, 9); C_ = cr(np.stack([np.r_[-ARY[:0:-1], ARY], np.r_[z[:0:-1], z]], 1), 12); C_ = resample(C_, 400); n = np.gradient(C_, axis=0); n /= np.linalg.norm(n, axis=1, keepdims=True); n = np.stack([n[:, 1], -n[:, 0]], 1); n *= np.sign((n * (np.array((0, .93)) - C_)).sum(1).mean()); t = np.linspace(-1, 1, 400); f = lambda q: np.interp(s, t, q); return np.stack([f(C_[:, 0]), f(C_[:, 1])], -1), np.stack([f(n[:, 0]), f(n[:, 1])], -1)
def arc_s(which):
    """八個量測點在弧長上的位置 0…1。"""
    z = ARC[which][0]; C_ = cr(np.stack([ARY, z], 1), 12); L = np.r_[0, np.cumsum(np.hypot(*np.diff(C_, axis=0).T))]; return L[::12] / L[-1]
AT = {'Pommel': [(80, 55, 292), (140, 26, 290), (200, 18, 286), (260, 24, 281), (320, 68, 279), (380, 92, 281), (440, 109, 285), (500, 123, 290), (560, 135, 297), (620, 144, 304), (680, 153, 315), (740, 163, 325), (800, 176, 338), (860, 193, 355), (920, 218, 382), (985, 268, 374)],
      'Cantle': [(80, 1481, 1240), (140, 1510, 1243), (200, 1518, 1246), (260, 1515, 1249), (320, 1482, 1249), (380, 1454, 1245), (440, 1434, 1241), (500, 1418, 1237), (560, 1404, 1231), (620, 1391, 1222), (680, 1381, 1212), (740, 1371, 1203), (800, 1357, 1192), (860, 1339, 1174), (920, 1313, 1149), (985, 1264, 1160)]}      # 俯視圖上鞍橋的外唇、座面側（像素）
POF = [(520, 124), (530, 101), (548, 87), (570, 85), (585, 93), (600, 121), (612, 151), (625, 201), (639, 262), (640, 289), (621, 292), (609, 270), (598, 230), (589, 205), (576, 181), (561, 161), (546, 144), (525, 136)]; CAF = [(890, 281), (905, 282), (925, 240), (938, 200), (950, 140), (953, 113), (944, 101), (930, 99), (916, 103), (903, 124), (900, 155), (897, 200), (889, 255)]                      # 正面圖上兩個鞍橋
POB = [(1024, 119), (1017, 101), (1000, 91), (985, 90), (970, 96), (956, 116), (946, 141), (927, 171), (922, 186), (926, 215), (929, 245), (917, 274), (935, 277), (957, 240), (974, 215), (984, 181), (999, 146), (1017, 131)]; CAB = [(549, 121), (561, 109), (585, 103), (599, 111), (617, 141), (631, 166), (639, 200), (651, 240), (659, 270), (640, 278), (626, 262), (608, 232), (591, 190), (576, 165), (561, 145), (551, 135)]
SEF = [(620, 173), (640, 177), (660, 179), (700, 188), (766, 193), (820, 189), (850, 181), (875, 167), (898, 151), (896, 180), (891, 230), (886, 255), (872, 268), (840, 276), (800, 288), (770, 289), (735, 281), (703, 272), (668, 268), (652, 255), (643, 232), (635, 205)]; SEB = [(629, 160), (650, 181), (700, 191), (780, 201), (860, 193), (900, 185), (917, 181), (921, 220), (920, 250), (905, 268), (875, 276), (840, 271), (780, 262), (740, 265), (700, 277), (672, 271), (655, 257), (646, 220)]
FLF = [(703, 284), (735, 290), (800, 294), (846, 284), (851, 330), (853, 400), (848, 412), (838, 418), (780, 421), (720, 420), (706, 414), (700, 402), (701, 340)]; ROF = [(539, 226), (541, 206), (553, 194), (553, 172), (562, 164), (580, 166), (592, 190), (598, 225), (612, 260), (622, 294), (612, 292), (598, 262), (590, 238), (565, 232)]; ROB = [(1004, 224), (988, 212), (985, 190), (975, 215), (957, 245), (940, 278), (950, 272), (965, 245), (985, 236), (1003, 236)]
def bridge(which, hi, mat, vs, h=.0022):
    z, xl, xr, dr, tw = ARC[which]; q = arc_s(which); ns = int(1.32 * .5 / h) if hi else 18; s = np.linspace(-1, 1, ns + 1) if hi else np.r_[-1, -.965, np.linspace(-.90, .90, 23), .965, 1]; a = np.abs(s); f = lambda y: np.interp(a, q, y); sh = TOPSH[None] * f(tw)[:, None, None] + SIDSH[None] * (1 - f(tw))[:, None, None]; m = 9 * (14 if hi else 1); nk = np.arange(m) / (m / 9)
    c_ = 14 if hi else 2; sh = np.stack([cr(p, c_, True) for p in sh]); m = sh.shape[1]; nk = np.arange(m) / c_
    x = f(xl)[:, None] + (f(xr) - f(xl))[:, None] * sh[..., 0]; r = f(dr)[:, None] * sh[..., 1]; O, n = arch(which, s); e = np.clip((1 - a) / .040, 0, 1); k = np.sqrt(1 - (1 - e) ** 2)[:, None]; k = k if hi else np.where(a[:, None] > .999, 0, np.where(a[:, None] > .96, .82, 1)); x = x.mean(1, keepdims=True) + (x - x.mean(1, keepdims=True)) * k; r = r.mean(1, keepdims=True) + (r - r.mean(1, keepdims=True)) * k; P = np.stack([x, O[:, None, 0] + n[:, None, 0] * r, O[:, None, 1] + n[:, None, 1] * r], -1); P = P + (.0022 * vn(P, .05, 21) * k)[..., None] * np.array((1, 0, 0)); M = ()
    if hi:
        A = np.array(AT[which], float); y = 50 + np.broadcast_to(a[:, None], x.shape) * 935; L = np.r_[np.zeros((1, len(s))), np.cumsum(np.hypot(np.diff(x, axis=1), np.diff(r, axis=1)), 1).T].T; at = lambda c: L[:, int(c * 14)][:, None]; c = np.clip((L - at(.35)) / (at(4.6) - at(.35) + 1e-9), 0, 1); u = np.interp(y, A[:, 0], A[:, 1]); w = np.interp(y, A[:, 0], A[:, 2]); T_ = np.stack([u + (w - u) * (.035 + .93 * c), y], -1); wt = sm(nk, .25, .85) * (1 - sm(nk, 4.35, 4.95)); wt = np.broadcast_to(wt, x.shape)
        g = np.where(nk >= 4.6, (9.35 - nk) / 4.75, (.35 - nk) / 4.75); rr_ = np.clip(np.interp(np.clip(g, -.05, 1), (-.05, 0, .10, .38, 1), (.004, .008, .20, 1.0, 1.42)), 0, 2); wc = f((.0886, .085, .078, .066, .052, .043, .034, .028, .022)); ri = np.where(rr_ <= 1, rr_ * wc[:, None], wc[:, None] + (rr_ - 1) * .055); O1, n1 = arch('Pommel', s); E = np.stack([767 - (O1[:, None, 0] + n1[:, None, 0] * ri) * 3080, 22 + ((1.150 - O1[:, None, 1]) / .86 - n1[:, None, 1] * ri / .93) * 3080], -1); M = [(0, T_.reshape(-1, 2), wt.ravel()), (1, E.reshape(-1, 2), 1 - wt.ravel())]
    return emit('Saddle' + which, P.reshape(-1, 3), quads(*x.shape, False, True), vs if hi else None, M, mat, .005, .006, ((3, -1, PF, poly(POF if which == 'Pommel' else CAF, soft=13.), .46, .80), (4, 1, PBS, poly(POB if which == 'Pommel' else CAB, soft=13.), .46, .80)), None if hi else grid_uv(P, False, True))


SEATV = cr([(0, 0), (.040, .0045), (.080, .0155), (.130, .0355), (.161, .0595), (.185, .0835), (.200, .1150), (.2090, .1500), (.2125, .185)], 8); SEATL = np.r_[0, np.cumsum(np.hypot(*np.diff(SEATV, axis=0).T))]      # 座面橫切面：(離中線, 從頂線往下多少)
HF = np.array([(638, 215), (643, 238), (649, 255), (660, 265), (680, 270), (703, 273), (735, 282), (770, 289), (800, 286), (828, 278), (855, 272), (873, 266), (882, 255), (888, 238), (891, 215)], float); HB = np.array([(638, 222), (641, 243), (648, 262), (660, 270), (670, 272), (698, 268), (727, 261), (764, 259), (802, 263), (840, 273), (866, 267), (882, 245), (888, 232), (891, 215)], float); ZT = np.array([(617, 180), (626, 176), (640, 176), (660, 180), (700, 188), (766, 193), (820, 189), (850, 180), (875, 170), (886, 165), (893, 164)], float)
def seat_pos(u, v):
    w = np.abs(v * 2 - 1); front = v < .5; xt, xh = fx(617) + (fx(893) - fx(617)) * u, fx(638) + (fx(891) - fx(638)) * u; x = xt + (xh - xt) * w ** 1.5; zt = fz(ip(xt, fx(ZT[:, 0]), ZT[:, 1])); zh = np.where(front, fz(ip(xh, fx(HF[:, 0]), HF[:, 1])), fz(ip(xh, fx(HB[:, 0]), HB[:, 1]))); q = w * ip(np.maximum(zt - zh, .01), SEATV[:, 1], SEATL); y, d = ip(q, SEATL, SEATV[:, 0]), ip(q, SEATL, SEATV[:, 1]); P = np.stack([x, np.where(front, -y, y), zt - d], -1); return P + np.array((0, 0, 1.)) * (.0035 * vn(P, .07, 31) * (1 - w ** 4))[..., None]
def seat_px(u, v):
    w = np.abs(v * 2 - 1); u = np.where(v < .5, u, 1 - u); xl, xr = ip(w, (0, .15, .4, .6, .8, .93, 1), (287, 278, 285, 302, 324, 348, 372)), ip(w, (0, .15, .4, .6, .8, .93, 1), (1243, 1241, 1236, 1220, 1198, 1176, 1150)); yt = ip(u, (0, .07, .15, .3, .5, .7, .85, .93, 1), (170, 156, 166, 210, 237, 210, 166, 156, 170)); yb = ip(u, (0, .1, .2, .35, .5, .65, .8, .9, 1), (902, 913, 906, 930, 948, 933, 906, 913, 902)); return np.stack([xl + (xr - xl) * u, yt + (yb - yt) * w], -1)
def flap_pos(u, v):
    """座墊下面的掛片；上緣收到座墊後面，不會從皮面穿出來。"""
    xl, xr = fx(706) + (fx(699.5) - fx(706)) * v, fx(845) + (fx(853) - fx(845)) * v; x = xl + (xr - xl) * u; r = .021; d = np.minimum(x - xl, xr - x); zb = fz(421.5) + np.where(d < r, r - np.sqrt(np.maximum(r * r - (r - np.minimum(d, r)) ** 2, 0)), 0) + .003 * np.abs(u - .5) * 2; z = .925 + (zb - .925) * v; y = -ip(-z, -np.array([.930, .920, .905, .897, .880, .860, .80, .72]), [.176, .180, .188, .1932, .1985, .2022, .2065, .2090]);  return np.stack([x, y - .0022 * np.sin(u * 6) * v, z], -1)
def saddle(hi=True, mat=None, vs=None):
    o = [bridge('Pommel', hi, mat, vs), bridge('Cantle', hi, mat, vs)]; one = np.ones; dark = lambda u, v: [(1, np.stack([500 + 520 * u, 330 + 60 * np.sin(v * PI)], -1), one(u.shape))]
    o.append(shell('SaddleSeat', seat_pos, .33, .60, .0075, lambda u, v: [(0, seat_px(u, v), one(u.shape))], dark, vs, mat, (0, 0, 1), hi, (12, 15), .0019, .0065, .0022, .0065, .010, pj=((3, -1, PF, poly(SEF), .36, .66), (4, 1, PBS, poly(SEB), .36, .66)), tv=np.r_[0, .012, .05, .10, .16, .23, .31, .40, .5, .60, .69, .77, .84, .90, .95, .988, 1.]))
    def fpx(u, v): P = flap_pos(u, v); return [(2, np.stack([569 + (P[..., 0] - fx(699.5)) * (1070 - 569) / (fx(853) - fx(699.5)), 1006 - (P[..., 2] - fz(422)) * 2345], -1), one(u.shape))]
    o.append(shell('SaddleFlap', flap_pos, .19, .20, .0070, fpx, dark, vs, mat, (0, -1, 0), hi, (6, 5), .0018, .006, .0016, .005, .008, pj=((3, -1, PF, poly(FLF), .5, .8),), tu=np.r_[0, .025, .06, .12, .5, .88, .94, .975, 1.], tv=np.r_[0, .10, .20, .32, .50, .70, .88, .95, .985, 1.]))
    for nm, sg, xt, xf in (('Pommel', -1, -.212, -.166), ('Cantle', 1, .222, .206)):    # 鞍橋底下：一圈棕色軟墊、前後各兩片疊起來的黑皮墊，順著毯子往下
        ph = np.linspace(-1.27, 1.27, 40); w = np.abs(ph) / 1.27; P = np.stack([xt + (xf - xt) * w ** 2.2, .118 * np.sin(ph), .900 + .136 * np.cos(ph) + .0010 * np.sin(ph * 7)], 1); U = np.stack([ph * 0, np.sin(ph) / .118, np.cos(ph) / .136], 1); q = .0245 * (1 - .34 * w ** 2)
        o.append(bar('Cushion' + nm, P, U, (1, 0, 0), q, .0200 * (1 - .25 * w ** 3), q * .86, lambda t, a, b, ang, we, side: [(1, cushion_px(t * 2 - 1, a), np.ones(t.shape))], vs, mat, hi, (12, 1, 2), (.010, .010), amp=.008, h=.0022))
        def web(u, v):                                                                   # 鞍橋拱和軟墊之間封起來，斜著看不會透光
            s = (u * 2 - 1) * .86; a = np.abs(s); O, n = arch(nm, s); f = lambda q: np.interp(a, arc_s(nm), q); r = f(ARC[nm][3]) * .70; A = np.stack([f((np.array(ARC[nm][1]) + ARC[nm][2]) / 2), O[..., 0] + n[..., 0] * r, O[..., 1] + n[..., 1] * r], -1); return A + (np.stack([xt + (xf - xt) * a ** 2.2, .118 * np.sin(s * 1.27), .900 + .136 * np.cos(s * 1.27)], -1) - A) * v[..., None]
        wpx = lambda u, v: [(1, cushion_px((u * 2 - 1) * .86, 1. - 1.2 * v), np.ones(u.shape))]; o.append(shell('SaddleWeb', web, .42, .05, .008, wpx, wpx, vs, mat, (sg, 0, 0), hi, (14, 2), tu=np.linspace(0, 1, 15), tv=np.r_[0, .5, 1.]))
        c = cr(CS, 8); n = np.gradient(c, axis=0); n = np.stack([-n[:, 1], n[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True)
        for sd in (-1, 1):
            for j, (off, y0, z1, r, hx) in enumerate(((.0105, .012, .888, .0112, .0205), (.0300, .030, .902, .0118, .0185))):
                q = c + n * off; q = resample(q[(q[:, 0] > y0) & (q[:, 1] > z1)], 28); T_ = np.gradient(q, axis=0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True); t = np.linspace(0, 1, 28); f = .70 + .30 * np.sin(np.clip(t * 1.25 + .05, 0, 1) * PI); x = xt + sg * (.008 - .010 * j) + (xf - xt) * t ** 1.5 + .0025 * np.sin(t * 9 + j * 2 + sd); P = np.stack([x, sd * q[:, 0], q[:, 1] + .0012 * np.sin(t * 13 + j)], 1); yy = 668 + 74 * j + (150 if sd > 0 else 0); m = rect(632 + 40 * j, yy, 1004, yy + 104, 'x', sd > 0)
                o.append(bar('SaddlePad', P, np.stack([t * 0, -sd * T_[:, 1], T_[:, 0]], 1), (1, 0, 0), r * f, hx * f, r * f * .92, stick(2, m, turn=0. if sg < 0 else 180.), vs, mat, hi, (8, 1, 2), (.007, .007), amp=.007, crack=.012, h=.0020, pj=((3, -1, PF, poly(ROF, soft=8.), .10, .45), (4, 1, PB, poly(ROB, soft=8.), .10, .45)) if nm == 'Pommel' else ()))
    return o
CUSH = strip([(0, 773, 296, 773, 406), (.17, 660, 322, 690, 421), (.34, 562, 380, 610, 461), (.52, 484, 473, 543, 524), (.68, 435, 562, 488, 597), (.84, 400, 650, 452, 658), (1, 368, 742, 404, 734)], .92)
def cushion_px(t, a):
    """軟墊的顏色：端面圖上鞍橋裡面那一圈。t −1…+1 從正面側到背面側、a 往外 +1。"""
    q = CUSH(np.abs(t), -a); return np.stack([np.where(t >= 0, q[..., 0], 1546 - q[..., 0]), q[..., 1]], -1)


# ---------- 毯子：三層布搭在橫木上 ----------
BLK = ('blanket_flat', 'blanket_flat', 'front', 'back')
CS = np.array([(0, .985), (.05, .978), (.09, .955), (.125, .915), (.15, .86), (.168, .79), (.18, .72), (.188, .66), (.192, .61), (.194, .55)])                  # 主層的橫切面（側面圖）
CU = np.array([(0, .952), (.03, .946), (.055, .918), (.064, .88), (.067, .80), (.069, .70), (.071, .62), (.072, .55)])                                        # 底層：貼著橫木
PIN = (-.1105, .176)
# 每層布下緣的像素：F＝正面圖、B＝背面圖，(x 公尺, 像素)
HM = {'mainF': [(-.24, 513), (-.18, 518), (-.13, 520), (-.093, 506), (-.055, 509), (-.006, 523), (.043, 533), (.093, 540), (.142, 541), (.173, 539), (.198, 525), (.212, 512), (.28, 500)], 'mainB': [(-0.2660, 505), (-0.2280, 512), (-0.1160, 520), (-0.0560, 525), (0.0040, 528), (0.0770, 531), (0.1380, 528), (0.1990, 505), (0.2940, 500)],
      'capF': [(-.268, 420), (-.23, 419), (-.20, 424), (-.17, 432), (-.14, 437), (-.10, 438)], 'capB': [(-0.2501, 438), (-0.2099, 442), (-0.1672, 448), (-0.1184, 456), (-0.0819, 460), (-0.0331, 461), (0.0401, 460), (0.0767, 456), (0.1072, 446), (0.1377, 437), (0.1864, 436), (0.2108, 433), (0.2474, 424), (0.2657, 418), (0.2840, 417)],
      'baseF': [(-.28, 498), (-.23, 505), (.1, 500), (.212, 502), (.24, 492), (.29, 484)], 'baseB': [(-0.2720, 478), (-0.2460, 484), (-0.2160, 490), (0.1840, 500), (0.2240, 498), (0.3040, 490)]}
# 左右兩邊的位置隨高度變：(正面那半, 背面那半)，各是 [(z, x)]
EDGE = {'base': (([(.955, -.262), (.93, -.258), (.89, -.243), (.85, -.235), (.60, -.235)], [(.955, -.262), (.90, -.258), (.80, -.258), (.64, -.269)]), ([(.955, .262), (.86, .262), (.79, .268), (.73, .278), (.65, .284)], [(.955, .262), (.90, .280), (.60, .300)])),
        'main': (([(.985, -.222), (.60, -.226)], [(.985, -.222), (.80, -.224), (.60, -.232)]), ([(.985, .255), (.93, .262), (.85, .259), (.76, .241), (.69, .222), (.61, .212)], [(.985, .255), (.85, .262), (.60, .226)])),
        'cap': (([(.97, -.224), (.955, -.231), (.88, -.243), (.78, -.252), (.72, -.254)], [(.955, -.222), (.79, -.244), (.71, -.253)]), ([(.97, -.106)], [(.98, .255), (.86, .2657), (.71, .272)]))}
def hem(k, x): n = np.array(HM[k], float); x = np.asarray(x, float); q = np.stack([x, x * 0 + len(k) + n[0, 1] * .37, x * 0], -1); return (fz if k.endswith('F') else lambda p: (1018 - p) / 810)(ip(x, n[:, 0], n[:, 1])) + .011 * vn(q, .042, 61) + .007 * vn(q, .013, 62)
def side_x(E, z, f): g = lambda t: ip(-z, -np.array(t)[:, 0], np.array(t)[:, 1]); return np.where(f, g(E[0]), g(E[1]))
def ripple(x, y, z):
    """布的皺摺：越往下垂越明顯；前面被兩條皮帶壓住的地方凹進去，右邊有一道折起來的直摺、沿著布邊斜下去。"""
    f = y < 0; k = sm(.99 - z, .04, .34); q = x + .10 * (z - .8); g = .0085 * np.sin(q * 39 + np.where(f, .6, 2.4)) + .0050 * np.sin(q * 83 + np.where(f, 2.0, .4)) + .0140 * vn(np.stack([q, np.where(f, 0, 3.) + x * 0, z * .5], -1), .085, 41); e = side_x(EDGE['main'][1], z, f); g = g + np.where(f, .018 * np.exp(-((x - e + .020) / .013) ** 2) - .012 * np.exp(-((x - e + .048) / .014) ** 2) + .010 * np.exp(-((x + .215) / .02) ** 2) - .008 * np.exp(-((x + .165) / .018) ** 2), 0); p = sum(np.exp(-((x - c) / .022) ** 2) for c in PIN) * .5; return g * k * (1 - .8 * np.where(f, p, 0))
def drape(C_, ed, hf, hb, off=0., amp=1., top=None):
    """一塊布：u 沿橫木、v 從前面的下緣翻過頂上到後面的下緣。hf、hb＝前後下緣；top＝只有一面時，從多高開始。"""
    c = cr(C_, 8); n = np.gradient(c, axis=0); n = np.stack([-n[:, 1], n[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); L = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; lz = lambda z: np.interp(-z, -c[:, 1], L); EL, ER = EDGE[ed]
    def S(u, v):
        f = v < .5 if top is None else np.full(np.shape(v), bool(hf)); z = np.full(np.shape(v), .80); t0 = 0. if top is None else lz(top)
        for _ in range(4):                                                               # 左右邊隨高度變，來回算幾次就準了
            x0, x1 = side_x(EL, z, f), side_x(ER, z, f); x = x0 + (x1 - x0) * u
            if top is None: s = lz(hem(hb, x)) * v - lz(hem(hf, x)) * (1 - v); f = s < 0; sg = np.where(f, -1., 1.)
            else: sg = -1. if hf else 1.; s = t0 + (lz(hem(hf or hb, x)) - t0) * v
            a = np.abs(s); y, z, ny, nz = (np.interp(a, L, q) for q in (c[:, 0], c[:, 1], n[:, 0], n[:, 1]))
        d = off + ripple(x, sg * np.maximum(y, .001), z) * amp; return np.stack([x + .004 * np.sin(z * 17 + 1) * sm(.95 - z, 0, .3), sg * (y + ny * d), z + nz * d], -1)
    return S
def cloth_px(y0=30, y1=1000, d0=0., d1=1., rev=False):
    """攤平的毯子圖：橫向是垂掛方向（兩頭有菱形花帶），直向沿著橫木；一塊布只用到一部分高度，花紋大小才對。"""
    return lambda u, v: np.stack([118 + 1308 * ((1 - v if rev else v) * (d1 - d0) + d0), 30 + np.abs((y0 + (y1 - y0) * u * 1.45 - 30 + 965) % 1930 - 965)], -1)
LAY = {'BlanketBase': (CU, 'base', 'baseF', 'baseB', 0., .55, None), 'BlanketMain': (CS, 'main', 'mainF', 'mainB', 0., 1., None), 'BlanketCapF': (CS, 'cap', 'capF', None, .0105, 1., .962), 'BlanketCapB': (CS, 'cap', None, 'capB', .0105, 1., .962)}
# 正面圖、背面圖上每層布看得到的地方（扣掉皮帶、側片、馬鞍、線穗）
CLF = {'BlanketCapF': [[(566, 231), (583, 236), (592, 250), (600, 266), (609, 285), (616, 298), (641, 300), (641, 360), (632, 362), (632, 398), (641, 400), (641, 435), (620, 434), (600, 429), (580, 422), (560, 418), (542, 419), (543, 380), (550, 300), (560, 242)]], 'BlanketMain': [[(563, 432), (600, 440), (641, 446), (641, 518), (600, 515), (564, 510)], [(670, 278), (699, 287), (700, 330), (697, 395), (700, 418), (718, 428), (780, 430), (838, 427), (852, 420), (858, 404), (856, 330), (850, 285), (867, 279), (870, 320), (873, 352), (873, 392), (879, 400), (883, 440), (879, 445), (879, 470), (885, 480), (887, 535), (860, 538), (820, 536), (780, 530), (740, 520), (700, 506), (671, 496), (671, 400), (674, 396), (674, 366), (670, 362)], [(897, 284), (925, 277), (945, 232), (956, 240), (955, 330), (943, 395), (925, 470), (917, 510), (915, 480), (914, 445), (908, 436), (904, 395), (906, 392), (906, 362), (900, 350)]], 'BlanketBase': [[(958, 345), (963, 372), (971, 420), (974, 480), (945, 485), (921, 495), (929, 468), (945, 400)]]}
CLB = {'BlanketCapB': [[(594, 252), (612, 250), (632, 280), (659, 284), (660, 330), (654, 335), (654, 360), (660, 364), (660, 435), (630, 432), (600, 423), (583, 417), (585, 380), (587, 330)], [(692, 284), (740, 274), (780, 270), (840, 276), (884, 284), (886, 335), (886, 365), (890, 400), (893, 454), (870, 459), (830, 460), (770, 459), (740, 455), (715, 445), (692, 436), (692, 365), (694, 360), (694, 335)], [(914, 284), (940, 281), (960, 245), (985, 252), (1000, 350), (1008, 437), (975, 441), (940, 447), (924, 451), (921, 400), (921, 372), (920, 340), (914, 330)]], 'BlanketBase': [[(560, 250), (588, 262), (580, 330), (576, 400), (578, 440), (612, 450), (612, 497), (558, 489), (558, 400)], [(1004, 262), (1018, 250), (1022, 330), (1024, 420), (1024, 486), (1000, 477), (1012, 445), (1014, 420)]]}
def gather(sg):
    """毯子兩頭往裡收的那一面：參考圖從側面看是厚厚一疊直摺，不是一條布邊。u 從正面到背面、v 從橫木往下；sg −1 左頭、+1 右頭。"""
    E = EDGE['main'][0 if sg < 0 else 1]; c = cr(CS, 8)
    def S(u, v):
        t = u * 2 - 1; q = np.stack([t * .17, t * 0 + sg, t * 0], -1); zb = .606 - .012 * np.exp(-(t / .22) ** 2) + .011 * vn(q, .042, 63) + .007 * vn(q, .013, 64); z = .966 + (zb - .966) * v; yl = np.interp(-z, -c[:, 1], c[:, 0]) - .0095; a = np.abs(t); w = sm(1 - a, 0, .09); k = sm(.95 - z, 0, .30)
        tt = t + .10 * vn(np.stack([t * .17, z * .35, t * 0 + 5. * sg], -1), .06, 65); g = -np.cos((1 - np.abs(tt) - .085) / .268 * 2 * PI) * (.0050 + .0075 * k) + .0070 * vn(np.stack([t * .17, z * .5, t * 0 + sg], -1), .07, 66); xe = side_x(E, z, np.ones(z.shape, bool)) * (1 - u) + side_x(E, z, np.zeros(z.shape, bool)) * u
        return np.stack([xe - sg * (.0030 + (.0065 + g) * w + .012 * np.exp(-((a - .56) / .16) ** 2) * k), t * yl * (1 - .03 * k * np.sin(z * 30 + t * 9)), z], -1)
    return S
def layer(k):
    if k[:10] == 'BlanketEnd': return gather(-1 if k[-1] == 'L' else 1)
    C_, ed, hf, hb, off, amp, top = LAY[k]; return drape(C_, ed, hf, hb, off, amp, top)
def blanket(hi=True, mat=None, vs=None):
    o = []; one = np.ones
    for nm, LU, LV, px, lo, up in (('BlanketEndL', .40, .34, cloth_px(100, 880, 0, .31, True), (24, 5), (-1, 0, 0)), ('BlanketEndR', .40, .34, cloth_px(420, 1200, 0, .31, True), (24, 5), (1, 0, 0)), ('BlanketBase', .55, .72, cloth_px(30, 1000, .16, .79), (8, 14), (0, 0, 1)), ('BlanketMain', .49, .92, cloth_px(40, 990, 0, .79), (16, 23), (0, 0, 1)), ('BlanketCapF', .15, .27, cloth_px(60, 365, 0, .30, True), (6, 9), (0, -1, 0)), ('BlanketCapB', .51, .27, cloth_px(990, 40, .70, 1.), (15, 9), (0, 1, 0))):
        pj = [(i, sg, to, poly(*T_[nm]), .12, .40) for i, sg, to, T_ in ((2, -1, PF, CLF), (3, 1, PB, CLB)) if nm in T_]; o.append(shell(nm, layer(nm), LU, LV, .0068, lambda u, v, px=px: [(0, px(u, v), one(u.shape))], lambda u, v, px=px: [(1, px(1 - u, v), one(u.shape))], vs, mat, up, hi, lo, .0026, .0045, .0010, .008, .008, pj=pj))
    return o
def fringe(seed=37):
    """下緣的線穗：一撮一撮、長短不齊、有的歪。回傳每根 [(點, 半徑)…]，低模、高模共用。"""
    r = np.random.default_rng(seed); o = []
    for k, v, L, sp, keep in (('BlanketMain', 0, .45, .0058, None), ('BlanketMain', 1, .44, .0066, None), ('BlanketCapF', 1, .15, .0058, None), ('BlanketCapB', 1, .52, .0060, None), ('BlanketBase', 0, .52, .0075, (.02, .82)), ('BlanketBase', 1, .57, .0075, (.10, .92)), ('BlanketEndL', 1, .38, .0082, None), ('BlanketEndR', 1, .38, .0090, None)):
        S = layer(k); u = np.arange(sp * .5, L, sp) / L; u = u + r.normal(0, sp * .22 / L, len(u)); long_ = .5 + .5 * np.sin(u * 23 + v * 2 + seed)
        for a, g in zip(np.clip(u, .004, .996), long_):
            if keep and keep[0] < a < keep[1]: continue
            p = S(np.array([a]), np.array([float(v)]))[0]; sg = np.sign(p[1]); p = p + (np.array((0, -sg * .0034, .004)) if k[:10] != 'BlanketEnd' else np.array((.0034 if k[-1] == 'L' else -.0034, 0, .004))); ln = .016 + .017 * g + r.exponential(.007); w = r.uniform(.0024, .0037); dx, dy = r.normal(0, .0058), sg * r.uniform(-.001, .006); o.append([(p, w), (p + (dx * .5 + r.normal(0, .0016), dy * .3, -ln * .5), w * 1.05), (p + (dx, dy, -ln), w * .75)])
    return o


# ---------- 皮帶、馬鐙、扣環 ----------
IRPIC = ('front', 'front', 'back', 'back')
STR = np.array([(.965, .160), (.945, .174), (.930, .181), (.915, .190), (.90, .1985), (.86, .2095), (.80, .2145), (.72, .2175), (.64, .2245), (.56, .2340), (.505, .2410)])                # 皮帶離中線多遠（側面圖）
SPX = {'FL': ('front', [(272, 646, 669), (300, 645, 668), (400, 643, 667), (500, 641, 666), (604, 641, 667)]), 'FR': ('front', [(275, 870, 893), (340, 874, 898), (400, 882, 905), (500, 888, 911), (560, 889, 914), (604, 891, 917)]), 'BL': ('back', [(278, 893, 915), (400, 896, 921), (500, 899, 925), (603, 901, 927)]), 'BR': ('back', [(280, 661, 686), (400, 663, 690), (500, 664, 691), (575, 667, 690), (612, 676, 679)]), 'BS': ('back', [(508, 619, 645), (560, 620, 646), (610, 621, 647)])}
wx = lambda f, p: fx(p) if f == 'front' else -(np.asarray(p, float) - 803) / 820
wz = lambda f, p: fz(p) if f == 'front' else (1018 - np.asarray(p, float)) / 810
def strap_y(z, k=0.): return np.interp(-np.asarray(z), -STR[:, 0], STR[:, 1]) + k
def straps(hi=True, mat=None, vs=None):
    o = []
    for nm, (f, n) in SPX.items():
        n = np.array(n, float); sg = -1. if f == 'front' else 1.; slot = 3 if f == 'front' else 4; y = np.linspace(n[0, 0], n[-1, 0], 30); l, r = np.interp(y, n[:, 0], n[:, 1]), np.interp(y, n[:, 0], n[:, 2]); z = wz(f, y); x = wx(f, (l + r) / 2); hid = nm == 'BS'; k = -.024 if hid else 0.; top = 0 if hid else 1; z0 = np.r_[.958, .945, .930, z] if top else np.r_[z[0] + .03, z]; x0 = np.r_[[x[0]] * (3 if top else 1), x]; P = np.stack([x0, sg * strap_y(z0, k), z0], 1); hw = np.r_[[(r - l)[0]] * (3 if top else 1), r - l] / 1620.; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; st = strip([(q / L[-1], a, c, b, c) for q, a, b, c in zip(L, *(np.r_[[q_] * (3 if top else 1), k_] for q_, k_ in ((l[0], l), (r[0], r), (y[0] + 4, y))))], .97)
        o.append(bar('Strap' + nm, P, (1, 0, 0), (0, 1, 0), hw, .0030, .0026, faces({0: (slot, st), 2: (2, rect(640, 640, 720, 900)), 1: (1, rect(500, 330, 520, 430)), 3: (1, rect(500, 330, 520, 430))}) if sg < 0 else faces({2: (slot, st), 0: (2, rect(640, 640, 720, 900)), 1: (1, rect(500, 330, 520, 430)), 3: (1, rect(500, 330, 520, 430))}), vs, mat, hi, (7, 1, 1), (.002, .002), amp=.006, crack=.02, h=.0016))
        if nm != 'BR':                                                                   # 皮帶下端繞過馬鐙上緣、折回來
            c = P[-1]; q = [c + (0, sg * dy, dz) for dy, dz in ((0, .024), (.0035, .012), (.003, -.001), (-.005, -.0085), (-.013, -.001), (-.0135, .012), (-.010, .028))]; q = cr(q, 5); T_ = np.gradient(q, axis=0); V = np.cross((1, 0, 0), T_); o.append(bar('Strap' + nm + 'Loop', q, (1, 0, 0), V, hw[-1] * 1.01, .0030, .0026, faces({k: (slot, strip([(0, l[-1], y[-1] - 26, r[-1], y[-1] - 26), (1, l[-1], y[-1] - 2, r[-1], y[-1] - 2)], .97)) for k in (0,)} | {2: (2, rect(640, 640, 720, 760)), 1: (1, rect(500, 330, 520, 430)), 3: (1, rect(500, 330, 520, 430))}), vs, mat, hi, (6, 1, 1), (.001, .001), amp=.006, h=.0016))
    return o
STIR = [('front', 648.5, 636), ('front', 898, 639), ('back', 644, 644), ('back', 905, 638)]
def stirrups(hi=True, mat=None, vs=None):
    o = []; C_ = np.array([(0, -41.5), (22, -38), (36, -23), (44, 0), (47.5, 22), (47, 35), (38, 38), (18, 38)], float); C_ = np.vstack([C_, C_[:0:-1] * (-1, 1)]); c = cr(C_, 6, True); n = len(c); y = c[:, 1]; hw = np.interp(y, (-42, -10, 20, 33, 38), (7.6, 7.8, 8.6, 11, 12.2)) / 810; hd = np.interp(y, (-42, -20, 10, 38), (.0105, .0125, .0190, .0255)); T_ = np.roll(c, -1, 0) - np.roll(c, 1, 0); N = np.stack([T_[:, 1], -T_[:, 0]], 1); N /= np.linalg.norm(N, axis=1, keepdims=True)
    for j, (f, cx, cy) in enumerate(STIR):
        sg = -1. if f == 'front' else 1.; mx = 1. if f == 'front' else -1.; X0, Z0 = wx(f, cx), wz(f, cy); Y0 = sg * (strap_y(Z0 + .05, -.024 if j == 2 else 0) - .0045); P = np.stack([X0 + mx * c[:, 0] / 810, np.full(n, Y0) + sg * .006 * (y + 41) / 80, Z0 - y / 810], 1); U = np.stack([mx * N[:, 0], N[:, 0] * 0, -N[:, 1]], 1); s = 0 if f == 'front' else 2
        def mp(P_, t, a, b, ang, cx=cx, cy=cy, X0=X0, Z0=Z0, mx=mx, s=s):
            fl = np.abs(np.sin(np.radians(ang))); w = sm(fl, .55, .84); A = np.stack([cx + mx * (P_[..., 0] - X0) * 810 * .975, cy - (P_[..., 2] - Z0) * 810 * .975], -1); q = np.arange(len(c)); ti = t[:, 0] * len(c); I = lambda k: np.interp(ti, np.r_[q, len(c)], np.r_[k, k[:1]]); r = np.clip(b, -1, 1) * 5.5; B = np.stack([cx + (I(c[:, 0])[:, None] + I(N[:, 0])[:, None] * r), cy + (I(c[:, 1])[:, None] + I(N[:, 1])[:, None] * r)], -1); return [(s, A, w), (s + 1, B, 1 - w)]
        o.append(hoop('Stirrup', P, U, (0, 1, 0), hw, hd, .0048, mp, vs, mat, hi, (18, 1, 1)))
    return o
BUCK = [('front', 655.5, 381, 15.5, 11.5), ('front', 654.5, 547.5, 13, 16), ('front', 893.5, 374.5, 16, 15.5), ('front', 899.5, 453.5, 15, 11.5), ('back', 674.5, 345, 16, 12.5), ('back', 907, 345.5, 15.5, 11), ('back', 914, 484, 14.5, 15), ('back', 634, 583, 13, 11)]
def buckle(o, C_, U, W, N, a, b, px, slot, hi, mat, vs, r=.0025):
    """一個鐵絲彎的方扣，中間一根扣針。U＝皮帶寬、W＝沿皮帶往上、N＝朝外；a、b＝半寬半高（公尺）；px＝圖上那顆扣環的中心。"""
    C_, U, W, N = (np.array(q, float) for q in (C_, U, W, N)); q = .005; c = np.array([(sx * (a - q) + q * math.cos(t), sz_ * (b - q) + q * math.sin(t)) for sx, sz_, t0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for t in np.radians((t0, t0 + 45, t0 + 90))]); T_ = np.roll(c, -1, 0) - np.roll(c, 1, 0); n = np.stack([T_[:, 1], -T_[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); cx, cy = px
    o.append(hoop('Buckle', C_ + c[:, :1] * U + c[:, 1:] * W, n[:, :1] * U + n[:, 1:] * W, N, r, r * 1.08, r, lambda P_, t, a_, b_, ang: [(slot, np.stack([cx + ((P_ - C_) @ U) * 790, cy - ((P_ - C_) @ W) * 790], -1), np.ones(t.shape))], vs, mat, hi, (12, 1, 1), .0008, .001, .002, True))
    o.append(bar('Buckle', [C_ + W * b + N * .002, C_ + U * .001 + N * .0035, C_ - W * (b + .002) + N * .001], U, N, .0018, .0016, .0015, lambda t, a_, b_, ang, we, side: [(slot, np.stack([cx + a_ * 1.5, cy - b * 810 + 1620 * b * t], -1), np.ones(t.shape))], vs, mat, hi, (2, 1, 1), (.0008, .0008), amp=.001, crack=0, h=.0009))
def buckles(hi=True, mat=None, vs=None):
    o = []
    for f, cx, cy, a, b in BUCK: sg = -1. if f == 'front' else 1.; Z0 = wz(f, cy); buckle(o, (wx(f, cx), sg * (strap_y(Z0, -.024 if cx == 634 else 0) + .0048), Z0), (-sg, 0, 0), (0, 0, 1), (0, sg, 0), a / 810, b / 810, (cx, cy), 0 if f == 'front' else 2, hi, mat, vs)
    for k, x, z, a, b, t in REINB: C_, U, W, N = rein_at(k, x, z); buckle(o, C_ + N * .0040, U, W, N, a, b, t, 0, hi, mat, vs, .0022)
    return o


# ---------- 韁繩 ----------
# 每一圈：(在插銷上的 y, 半寬, 正面圖上的中線像素，第一點在插銷正上方)
REIN = {'C': (-.122, .0086, [(472, 325), (488, 340), (504, 391), (521, 455), (534, 522), (540, 598), (542, 658), (538, 703), (523, 737), (501, 748), (478, 741), (463, 718), (457, 688), (459, 650), (464, 590), (463, 522), (459, 447), (456, 372), (459, 337)]),
        'A': (-.143, .0088, [(466, 324), (447, 330), (433, 347), (418, 410), (407, 477), (401, 538), (401, 583), (408, 616), (420, 634), (439, 645), (463, 650), (486, 643), (512, 628), (531, 605), (540, 575), (540, 538), (531, 477), (516, 421), (500, 372), (484, 338)]),
        'E': (-.164, .0084, [(466, 324), (449, 332), (436, 357), (426, 402), (420, 455), (422, 522), (437, 560), (459, 582), (486, 586), (508, 571), (519, 538), (517, 496), (508, 447), (494, 391), (482, 345)]),
        'B': (-.184, .0084, [(465, 324), (452, 334), (441, 361), (431, 410), (425, 466), (430, 519), (445, 545), (467, 557), (489, 557), (507, 541), (512, 507), (504, 455), (490, 402), (479, 345)])}
REIND = (-.205, .0092, [(454, 512), (453, 470), (451, 420), (450, 372), (456, 337), (466, 324), (476, 338), (478, 372), (474, 455), (472, 538), (468, 575), (467, 616), (464, 656)])      # 最前面那條：跨過插銷，左短右長
REINB = [('D', None, 615, .0125, .0145, (655.5, 381)), ('A', 1, 598, .0125, .0160, (654.5, 547.5)), ('D', None, 420, .0115, .0125, (893.5, 374.5))]
REINK = [('D', None, 548, .013), ('D', None, 650, .013), ('A', -1, 617, .013), ('D0', None, 505, .012), ('C', 1, 610, .012), ('E', 0, 0, .012)]
def tape(A, B, inset=.88):
    """圖上一段皮帶：A、B＝左右兩緣的點（像素）。回傳 (條, 長度像素)。"""
    A, B = resample(np.array(A, float), 24), resample(np.array(B, float), 24); C_ = (A + B) / 2; L = np.r_[0, np.cumsum(np.hypot(*np.diff(C_, axis=0).T))]; return strip([(q / L[-1], *a, *b) for q, a, b in zip(L, A, B)], inset), L[-1]
TAPE = {'U': tape([(453, 662), (454, 682), (457, 700), (463, 719), (474, 737), (487, 746), (500, 749), (514, 746), (526, 738), (537, 723), (542, 705), (545, 685), (546, 662), (545, 645)], [(469, 662), (470, 682), (473, 697), (479, 713), (487, 727), (496, 738), (503, 741), (510, 738), (517, 727), (523, 713), (526, 700), (528, 681), (529, 662), (529, 645)]),
        'L': tape([(424, 396), (419, 415), (414, 440), (409, 480), (404, 503), (401, 540), (401, 575), (403, 596)], [(437, 396), (434, 415), (430, 440), (421, 480), (416, 503), (410, 540), (410, 575), (413, 596)]),
        'M': tape([(473.5, 384), (471.5, 400), (469.5, 430), (467.8, 460), (465.8, 480), (464.6, 500), (463.4, 530)], [(480.5, 384), (481, 400), (480.6, 430), (480, 460), (479.6, 480), (479, 500), (478.5, 530)]), 'T': tape([(441, 392), (443, 430), (446, 470), (448, 512)], [(454, 392), (457, 430), (459, 470), (460, 512)])}      # 底下那圈、左邊那股、最前面那條、左邊短頭
def rein_line(k):
    """一圈韁繩的中線和寬度方向：跨過插銷的那一段平貼在插銷上，往下 11 公分內轉成正面朝前；最下面再斜一點。"""
    y0, hw, q = REIND if k == 'D' else REIN[k]; c = cr(np.array(q, float), 6, k != 'D'); x, z = fx(c[:, 0]), fz(c[:, 1]); z = z + (float(rod_top(-.350, y0)) + .0030 - fz(324)) * sm(z, .74, .84); d = sm(z.max() - z, .012, .105); m = len(c); T_ = np.gradient(c, axis=0) if k == 'D' else np.roll(c, -1, 0) - np.roll(c, 1, 0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True); N = np.stack([T_[:, 1], np.zeros(m), T_[:, 0]], 1); rank = ('C', 'A', 'E', 'B', 'D').index(k); y = -np.maximum(-y0, leg_y(z) + .008 + .0085 * rank) - .004 * d * np.sin(np.arange(m) / m * 6.28 + rank)
    P = np.stack([x, y, z], 1); al = np.radians(6 + 82 * d - 34 * sm(np.abs(T_[:, 0]), .35, .95) * d * (k != 'D') + 5 * np.sin(np.arange(m) / m * 12.6 + rank)); U = N * np.sin(al)[:, None] + np.array((0, 1, 0)) * np.cos(al)[:, None]
    if k == 'D': U = N * np.sin(al)[:, None] * np.where(N[:, :1] > 0, 1, 1) + np.array((0, 1, 0)) * np.cos(al)[:, None]
    T3 = np.gradient(P, axis=0) if k == 'D' else np.roll(P, -1, 0) - np.roll(P, 1, 0); T3 /= np.linalg.norm(T3, axis=1, keepdims=True); U -= T3 * (U * T3).sum(1, keepdims=True); U /= np.linalg.norm(U, axis=1, keepdims=True); return P, U, np.cross(T3, U), T3, hw
def rein_at(k, side, py):
    """某一條上某個高度的位置和方向：side −1／+1＝左邊或右邊那股、0＝最低點；D0＝前面那條的短頭。"""
    P, U, V, T_, _ = rein_line(k[0]); z = P[:, 2]; m = len(P); ok = np.ones(m, bool)
    if k[0] == 'D': top = int(z.argmax()); ok = np.arange(m) < top if k == 'D0' else np.arange(m) > top
    elif side: ok = (P[:, 0] - P[:, 0].mean()) * side > 0
    i = int(np.where(ok, z if side == 0 else np.abs(z - fz(py)), 9).argmin()); N = V[i] * (-1 if V[i, 1] > 0 else 1); W = T_[i] * (1 if T_[i, 2] > 0 else -1); return P[i], np.cross(W, N), W, N
def reins(hi=True, mat=None, vs=None):
    o = []
    def px(j, L):
        """皮帶面：每圈用正面圖上不同的一段（深色、兩邊磨出淺線），來回鋪；起點錯開。"""
        f, n = TAPE['ULULU'[j]]; return lambda t, a: [(3, f(np.abs((t * max(1., L * 810 / n) + j * .37 + 1) % 2 - 1), a * (1 if j % 2 else -1)), np.ones(np.shape(t)))]
    def px_d(t, a, P=rein_line('D')[0]):
        """最前面那條：看得到的那兩段直接對到圖上自己的位置，扣洞才會在對的地方；上面、下面用旁邊的折回來。"""
        q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s_ = np.asarray(t) * q[-1]; y = 1013 - np.interp(s_, q, P[:, 2]) * 810; left = s_ < q[P[:, 2].argmax()]; back = lambda y, y0, y1: y0 + np.abs((y - y0 + (y1 - y0)) % (2 * (y1 - y0)) - (y1 - y0)); return [(3, np.where(left[..., None], TAPE['T'][0]((back(y, 392, 512) - 392) / 120, a), TAPE['M'][0]((back(y, 386, 530) - 384) / 146, a)), np.ones(np.shape(t)))]
    for j, k in enumerate(('C', 'A', 'E', 'B', 'D')):
        P, U, V, T_, hw = rein_line(k); L = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum()); m = px(j, L)
        if k == 'D': o.append(bar('ReinD', P, U, V, hw, .0028, .0022, lambda t, a, b, ang, we, side: px_d(t, a), vs, mat, hi, (15, 1, 1), (.003, .003), amp=.0026, crack=.007, h=.0013))
        else: o.append(hoop('Rein' + k, P, U, V, hw, .0028, .0022, lambda P_, t, a, b, ang, m=m: m(t, a), vs, mat, hi, (30, 1, 1), .0013, .0026, .007))
    for j, (k, side, py, hh) in enumerate(REINK):                                         # 皮環：把疊在一起的兩股束住
        C_, U, W, N = rein_at(k, side, py); m = px(j % 5, .09); hw = .0112; hn = .0075 if k in ('A', 'E', 'D') else .0050; th = np.linspace(0, 2 * PI, 12, endpoint=False); e = lambda t, p=.55: np.sign(t) * np.abs(t) ** p; c = np.stack([hw * e(np.cos(th)), hn * e(np.sin(th))], 1); n = np.stack([np.cos(th) / hw, np.sin(th) / hn], 1); n /= np.linalg.norm(n, axis=1, keepdims=True)
        o.append(hoop('ReinKeep', C_ - N * (hn - .0045) + c[:, :1] * U + c[:, 1:] * N, W, n[:, :1] * U + n[:, 1:] * N, hh * .55, .0021, .0017, lambda P_, t, a, b, ang, m=m: m(t, a), vs, mat, hi, (10, 1, 1), .0013, .004, .010))
    return o


# ---------- 麻繩（中心線；貼圖共用 GD35 那段放大的三股繩） ----------
RR = .0104
def rope_paths():
    """右邊插銷上掛的一捆繩、兩條打結的繩尾、橫木上繞的四圈、草叉頭上綁的一圈圈。回傳 {名字: (點, 半徑)}。"""
    o = {}; X0 = .3625
    for i, (a, zb, y0, dx) in enumerate(((.0310, .6480, -.100, .001), (.0790, .5985, -.119, -.002), (.0650, .6110, -.137, .003), (.0510, .6270, -.156, -.004), (.0720, .5930, -.175, .001), (.0575, .6170, -.193, .004), (.0430, .6390, -.211, -.002))):
        q = [(.012, 0), (-.30, .010), (-.70, .060), (-.95, .155), (-1., .27), (-.93, .40), (-.72, .52), (-.40, .60), (0, .632), (.40, .60), (.72, .52), (.93, .40), (1., .27), (.95, .155), (.70, .060), (.30, .010)]; zt = float(rod_top(.374, y0)) + RR; k = (zt - zb) / .632; yb = -.008 * math.sin(i * 1.9); y = lambda z, j: -max(-y0 - yb * math.sin(j * .7), float(leg_y(z)) + .0140 + .0100 * i) + (.004 if 0 < j < 8 else -.004) * (z < zt - .02)
        o[f'Coil{i}'] = ([(X0 + dx + u * a + (.374 - X0) * max(0, 1 - d * 9), y(zt - d * k, j), zt - d * k) for j, (u, d) in enumerate(q)], RR)
    o['Tail0'] = ([(.336, -.172, .640), (.333, -.178, .600), (.330, -.183, .555), (.330, -.185, .515)], RR); o['Tail1'] = ([(.358, -.186, .640), (.359, -.190, .600), (.358, -.193, .560), (.356, -.193, .527)], RR)
    for j, (x, y, z) in enumerate(((.331, -.186, .5035), (.3555, -.193, .5165))):       # 繩結：兩圈繞在一起
        o[f'Knot{j}'] = ([(x + .0098 * math.cos(t) * (1 + .16 * math.sin(2.5 * t)), y + .0092 * math.sin(t), z + .0082 * math.sin(2.5 * t + j)) for t in np.linspace(0, 4 * PI, 22)[:-1]], RR * .80)
    o['End0'] = ([(.333, -.186, .497), (.336, -.187, .478), (.337, -.188, .461)], RR * 1.06); o['End1'] = ([(.355, -.193, .510), (.349, -.194, .493), (.345, -.194, .480)], RR * .95)
    for j, x in enumerate((.327, .3735, -.353, -.315)): R = .0545 + RR * .86; o[f'Wrap{j}'] = ([(x + .0016 * math.sin(t * 2 + j), -R * math.cos(t), .8846 + R * math.sin(t)) for t in np.linspace(-1.9, 2 * PI - 1.9, 15)[:-1]], RR)
    d = FORK1 - FORK0; ax = d / np.linalg.norm(d); u = np.cross(ax, (0, 1., 0)); u /= np.linalg.norm(u); w = np.cross(ax, u); c = lambda h: FORK0 + ax * h; T_ = np.linalg.norm(d); n = 8.2; o['Bind'] = ([tuple(c(T_ - .092 + .086 * (t / (2 * PI * n)) + .0016 * math.sin(t * .37)) + (u * math.cos(t) + w * math.sin(t)) * (.0222 + .0014 * math.sin(t * .31))) for t in np.linspace(0, 2 * PI * n, int(n * 12))], .0058); o['BindX'] = ([tuple(c(T_ + a) + u * b + w * e) for a, b, e in ((-.012, .021, .010), (.006, .019, .017), (.026, .006, .021), (.041, -.012, .016), (.030, -.024, .002), (.008, -.021, -.010))], .0058)
    return o
