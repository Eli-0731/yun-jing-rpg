"""inn_photo.py：GD20 小客棧 v002——每一面牆、每一段毛石臺基都照放大重畫的參考圖（art/references/GD20/hi/*.png）雕，圖上哪一塊灰泥剝落、哪一條板縫、哪一塊石頭，模型上就在同一個位置。
同一張圖當顏色、也當高低；柱、樑、欄杆、窗、門扇用同一批圖投影（tack_photo.bar）；瓦片、椽頭、欄杆直條這類重複的零件只做幾種，貼圖共用。
單位公尺；正面 −Y；z = 0 是門口外的地面。不需要 bpy 的部分可以單獨跑：python inn_photo.py heights <圖名…>"""
import os, sys, math, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(HERE, 'kit')) if p not in sys.path]
import photo_proj as PP
F = np.float32; sm = PP.sm; box = PP.box; PI = math.pi; LW = np.array((.3, .59, .11), F)
HI = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), 'art', 'references', 'GD20', 'hi'); CACHE = os.path.join(HERE, 'tex_src', 'proj')
# ---------- 尺寸（量正面、側面、背面三張放大圖） ----------
FX = lambda p: (np.asarray(p, float) - 758.5) / 114.3; FZ = lambda p: ZB + (885 - np.asarray(p, float)) / 114.3                                # 正面圖像素 → x、z
SY = lambda p: (np.asarray(p, float) - 195) / 145.5 - 2.20; BX = lambda p: (763 - np.asarray(p, float)) / 110.9                                  # 側面圖 → y；背面圖 → x
ZB = .660                                                                                    # 石台面＝一樓地面（三級、每級 .22）
XB, YB0, YB1 = 4.50, -2.80, 3.08                                                            # 石台
XG, YG0, YG1, YS = 4.100, -2.200, 2.720, -1.180; PG = .140                                   # 一樓角柱、前後牆、側面中間那根；柱子半寬
XF, XK = (-1.650, 1.740), (1.200, -1.670)                                                   # 一樓前面、後面中間兩根柱
XU, YU0, YU1, YC = 3.830, -1.200, 2.500, -2.140; PU = .125; XUF, XUK = (-1.440, 1.400), (1.170, -1.630)      # 二樓
ZP0, ZP1 = 3.170, 3.360                                                                      # 一樓樑的下緣、上緣
YR = -3.020; ZF = 3.980; ZQ0, ZQ1 = 6.030, 6.240                                                          # 二樓樓面、二樓樑
ZE1, EX1, EY0, EY1, T1 = 3.420, 4.900, -2.900, 3.350, .500                                   # 下簷：望板面高、外框、坡度
ZE2, EX2, FY0, FY1, T2 = 6.370, 4.600, -2.850, 3.210, .510                                   # 上簷


# ---------- 圖 → 顏色、高低 ----------
_A = {}
def pic(n, white=False):
    """white＝白底的圖：輪廓外面用附近的顏色補滿。回傳 (顏色, 輪廓內)。"""
    if (n, white) not in _A:
        a = PP.read(os.path.join(HI, n + '.png')); k = np.ones(a.shape[:2], bool)
        if white: k = PP.inside(a); a = PP.fill(a, box((~k).astype(F), 3, 1) < .02)
        _A[n, white] = (a, k)
    return _A[n, white]
def h_lime(n):
    """灰泥牆：白灰殼比底下的黃土高 14 公釐，裂縫凹進去；牆腳灰黑的潮漬跟白灰一樣高、再鼓一點。"""
    a, _ = pic(n); L = a @ LW; q = a[..., 2] / (a[..., 0] + .02); y = np.linspace(0, 1, a.shape[0])[:, None]; lo = sm(y, .70, .86); lime = sm(box(q, 1, 1), .55, .68) * sm(box(L, 1, 1), .34 - .12 * lo, .46 - .12 * lo); m = sm(box(lime, 3, 2), .36, .64) * .6 + .4 * box(sm(box(lime, 8, 1), .5, .7) * lime, 1, 1); hp = L - box(L, 9); damp = sm(y, .78, .92) * (1 - sm(box(L, 14), .34, .50)); m = np.maximum(m, box(damp, 6, 1))
    return (.014 * m + .012 * damp * sm(box(L, 16), .10, .40) + .010 * np.clip(box(hp, 1, 1), -.12, .12) - .030 * np.clip(-hp - .07, 0, .20) - .014).astype(F)
def h_plank(n):
    """直木板牆：板縫凹 11 公釐，每片板子前後差一點點，木紋、節疤照明暗。"""
    a, _ = pic(n); L = a @ LW; V = box(np.repeat(np.repeat(box(L[::4, ::1], 1, 1), 1, 0), 1, 1), 1, 1); r = 9; p = np.cumsum(np.pad(L, ((r + 1, r), (0, 0)), mode='edge'), 0, dtype=np.float64); V = ((p[2 * r + 1:] - p[:-2 * r - 1]) / (2 * r + 1)).astype(F); w = 13; c = np.cumsum(np.pad(V, ((0, 0), (w + 1, w)), mode='edge'), 1, dtype=np.float64); hv = V - ((c[:, 2 * w + 1:] - c[:, :-2 * w - 1]) / (2 * w + 1)).astype(F); gap = sm(-hv, .05, .115); hp = L - box(L, 8)
    g = gap[int(.62 * len(gap)):int(.97 * len(gap))].mean(0); lab = np.cumsum((g > .45) & (np.roll(g, 1) <= .45)); rs = np.random.default_rng(len(n) * 7 + ord(n[-1])); off = rs.uniform(-.0035, .0035, lab.max() + 1)[lab]
    return (-.011 * gap + .009 * np.clip(box(hp, 1, 1), -.12, .12) - .020 * np.clip(-hp - .08, 0, .2) * (1 - gap) + off[None, :]).astype(F)
def seams(n):
    """石頭之間的縫：深色的泥和青苔。"""
    a, k = pic(n, True); L = a @ LW; mo = PP.moss_mask(a); dk = 1 - sm(box(L, 1, 1), .17, .30); return np.clip(np.maximum(box(mo, 2, 1), dk) + (~k), 0, 1).astype(F)
def h_stone(n, px=340.):
    """毛石：離縫越遠越鼓（最多鼓 5 公分），表面照明暗高低；縫裡凹、長青苔的地方填起來一點。"""
    a, k = pic(n, True); L = a @ LW; s = seams(n); m = 1 - s; d = np.zeros_like(m); r = 1.
    for f, w in ((.010, .30), (.022, .32), (.045, .38)): q = max(1, int(f * px)); d = d + w * sm(box(m, q), .50, 1.) * (m if f < .02 else 1)
    hp = L - box(L, 11); return (.050 * d * (.35 + .65 * m) + .020 * np.clip(box(hp, 1, 1), -.12, .12) - .030 * np.clip(-hp - .08, 0, .2)).astype(F)
KIND = {'W': h_lime, 'D': h_lime, 'S1': h_lime, 'B': h_lime, 'U': h_plank, 'S2': h_plank, 'BU': h_plank, 'G': h_stone, 'ST': h_stone}
def kind(n): return KIND[max((k for k in KIND if n.startswith(k)), key=len)]
def _sig(): return hashlib.md5(open(__file__, 'rb').read().split(b'# ---------- \xe7\x89\x86\xe9\x9d\xa2')[0]).hexdigest()[:8]
_H = {}
def height(n):
    if n not in _H:
        f = os.path.join(CACHE, f'GD20h_{n}_{_sig()}_{int(os.path.getmtime(os.path.join(HI, n + ".png")))}.npy')
        if os.path.exists(f): _H[n] = np.load(f)
        else:
            os.makedirs(CACHE, exist_ok=True); _H[n] = kind(n)(n); t = f[:-4] + '_%d.npy' % os.getpid(); np.save(t, _H[n])
            try: os.replace(t, f)
            except OSError: os.remove(t)
    return _H[n]
def bil(a, y, x):
    y, x = np.clip(np.asarray(y, float) - .5, 0, a.shape[0] - 1.001), np.clip(np.asarray(x, float) - .5, 0, a.shape[1] - 1.001); i, j = y.astype(int), x.astype(int); f, g = (y - i).astype(F), (x - j).astype(F); return (a[i, j] * (1 - f) + a[i + 1, j] * f) * (1 - g) + (a[i, j + 1] * (1 - f) + a[i + 1, j + 1] * f) * g


# ---------- 牆面 ----------
CROP = dict(W1=('front', 258, 582, 604, 928), W2=('front', 930, 582, 1276, 928), D1=('front', 585, 590, 971, 976), U1=('front', 296, 232, 628, 564), U2=('front', 582, 232, 962, 612), U3=('front', 905, 232, 1237, 564), R1=('front', 300, 378, 642, 606), S1=('side', 318, 876, 894, 1260), S1b=('side', 160, 876, 427, 1276), S2=('side', 304, 425, 924, 838), B1=('back', 285, 600, 625, 940), B2=('back', 618, 600, 958, 940), B3=('back', 930, 600, 1240, 910), BU1=('back', 285, 255, 697, 530), BU2=('back', 582, 255, 994, 530), BU3=('back', 832, 255, 1244, 530))      # 每張局部圖是從哪張全景的哪一塊放大的
ZP = {'front': ([0, .66, 8.4], [960.4, 885, 0.4]), 'side': ([0, .66, 3.17, 3.36, 4.10, 6.03, 6.24, 8.4], [1375, 1268, 888, 862, 752, 465, 432, 113]), 'back': ([0, .66, 3.17, 3.36, 4.10, 6.03, 6.24, 8.4], [1005, 928, 623, 600, 515, 292, 270, 16])}      # 高度 → 全景圖的 y
def to_px(n, c, z):
    """牆上的位置（沿牆的 x 或 y、高度 z）→ 局部圖的像素。"""
    src, x0, y0, x1, y1 = CROP[n]; h, w = pic(n)[0].shape[:2]; X = {'front': lambda c: 758.5 + c * 114.3, 'side': lambda c: 195 + (c + 2.20) * 145.5, 'back': lambda c: 763 - c * 110.9 / (.934 if n[:2] == 'BU' else 1)}[src](np.asarray(c, float)); Y = np.interp(z, *ZP[src]); fold_ = lambda p, m: np.where(p > m, 2 * m - p, np.where(p < 1, 2 - p, p)); py = (Y - y0) / (y1 - y0) * h; m = (np.interp(ZB - .02, *ZP[src]) - y0) / (y1 - y0) * h; py = np.where(py > .6 * h, .6 * h + (py - .6 * h) * (.4 * h - 3) / (m - .6 * h), py) if h - 3 < m < 1.2 * h else py; return fold_((X - x0) / (x1 - x0) * w, w - 1.), fold_(py, h - 1.)      # 圖比牆短一點：下面四成拉長；其他不夠的地方照鏡子折回來
def along(side, base, c, D, z): return {'F': lambda: np.stack([c, base - D, z], -1), 'B': lambda: np.stack([c, base + D, z], -1), 'R': lambda: np.stack([base + D, c, z], -1)}[side]()
def mesh(name, X, Q, uvs=None, attrs=None, mat=None): import jar_photo as JP; return JP._mesh(name, X, Q, uvs or {}, attrs or {}, mat)
def patch(name, X, keep=None, suv=None, nuv=None, mat=None):
    """X (ni, nj, 3)：i 往右、j 往上 → 面朝外。suv＝圖上位置（0–1），nuv＝攤平的公尺。"""
    ni, nj = X.shape[:2]; i, j = (q.ravel() for q in np.meshgrid(np.arange(ni - 1), np.arange(nj - 1), indexing='ij'))
    if keep is not None: k = keep[i, j] & keep[i + 1, j] & keep[i, j + 1] & keep[i + 1, j + 1]; i, j = i[k], j[k]
    ix = lambda a, b: a * nj + b; Q = np.stack([ix(i, j), ix(i + 1, j), ix(i + 1, j + 1), ix(i, j + 1)], 1); P = X.reshape(-1, 3); u = np.unique(Q); m = np.zeros(len(P), np.int64); m[u] = np.arange(len(u)); Q = m[Q]; o = mesh(name, P[u], Q, {k: v.reshape(-1, 2)[u][Q].reshape(-1, 2) for k, v in (('SUV', suv), ('NUV', nuv)) if v is not None}, None, mat); return o
def thin(o, n):
    """低模：把密的格子減到 n 個三角形。"""
    import bpy, qy_common as K_
    t = sum(len(p.vertices) - 2 for p in o.data.polygons); md = o.modifiers.new('d', 'DECIMATE'); md.ratio = min(1, n / t); md.use_collapse_triangulate = True; K_.sel([o]); bpy.ops.object.modifier_apply(modifier='d'); return o
def flag(o, dn=1.):
    me = o.data; me.attributes.new('gk', 'INT', 'FACE').data.foreach_set('value', np.ones(len(me.polygons), np.int32)); me.attributes.new('dn', 'FLOAT', 'FACE').data.foreach_set('value', np.full(len(me.polygons), dn, F)); return o
def wall(name, n, side, c0, c1, z0, z1, base, holes=(), hi=True, mat=None, h=.006, tri=1500, dn=1., shift=0.):
    """一塊牆板。c0→c1＝從外面看由左到右；holes＝(c 小, c 大, z 下, z 上)。"""
    h = h if hi else .020; nu, nz = math.ceil(abs(c1 - c0) / h) + 1, math.ceil((z1 - z0) / h) + 1; C, Z = np.meshgrid(np.linspace(c0, c1, nu), np.linspace(z0, z1, nz), indexing='ij'); px, py = to_px(n, C + shift, Z); H = height(n); D = bil(H if hi else box(H, 4, 1), py, px); X = along(side, base, C, D, Z); keep = np.ones(C.shape, bool)
    for a, b, c, d in holes: keep &= ~((C > a) & (C < b) & (Z > c) & (Z < d))
    hh, w = pic(n)[0].shape[:2]; o = patch(name, X, keep, np.stack([px / w, 1 - py / hh], -1) if hi else None, None if hi else np.stack([np.abs(C - c0), Z], -1), mat)
    if not hi:
        thin(o, tri); me = o.data; me.materials.clear(); co = np.empty(len(me.vertices) * 3, F); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); l = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', l); a = co[:, 1] if side == 'R' else co[:, 0]; me.uv_layers['NUV'].data.foreach_set('uv', np.stack([np.abs(a - c0), co[:, 2]], 1)[l].astype(F).ravel()); flag(o, dn)
    return o


# ---------- 毛石臺基、石階 ----------
def fold(name, n, A, B, z0, z1, deep, px, mit=(False, False), hi=True, mat=None, h=.0065, tri=900, amp=1., back=.040, r=.050, dn=1., seed=0, md=9.):
    """一段石牆：A→B＝從外面看由左到右（平面上的兩點），z0–z1 是立面，過了頂上的圓角再往裡鋪 deep 公尺（同一張圖倒過來接，立面的石縫一直接到頂面）。
    px＝圖上 (左, 右, 下, 上) 像素；mit＝哪一頭是轉角（四十五度對接，兩邊在轉角的高低一樣，接得起來）；md＝斜接到多深為止（隔壁那一段只鋪這麼深，再裡面由這一段鋪滿）。"""
    H = height(n); h = h if hi else .030; hh, w = pic(n, True)[0].shape[:2]; A, B = np.array(A, float), np.array(B, float); L = np.linalg.norm(B - A); d = (B - A) / L; o = np.array((d[1], -d[0])); zt = z1 - .030; T_ = (zt - r - z0) + r * PI / 2 + (deep - r); ns, nt = math.ceil(L / h) + 1, math.ceil(T_ / h) + 1; t = np.linspace(0, T_, nt); v = zt - r - z0; ph = np.clip((t - v) / r, 0, PI / 2); q = np.where(t < v, 0, r * (1 - np.cos(ph))) + np.maximum(0, t - v - r * PI / 2); z = np.where(t < v, z0 + t, zt - r + r * np.sin(ph)); qm = np.minimum(q, md); a0, a1 = (qm if mit[0] else q * 0), (L - qm if mit[1] else L + q * 0); S = a0[None] + (a1 - a0)[None] * np.linspace(0, 1, ns)[:, None]; x0, x1, y0, y1 = px; sy = (y0 - y1) / (z1 - z0)
    yy = np.where(t < v + r * PI / 4, y0 + (y1 - y0) * np.minimum(1, t / (v + r * PI / 4)), y1 + (t - v - r * PI / 4) * sy); lim = y0 - y1; e = (yy - y1) % (2 * lim); yy = y1 + np.where(t < v + r * PI / 4, yy - y1, np.minimum(e, 2 * lim - e)); X_, Y_ = x0 + (x1 - x0) * S / L, np.broadcast_to(yy[None], S.shape); D = bil(H if hi else box(H, 5, 1), Y_, X_) * amp * (1 - .45 * np.sin(ph))[None]
    we = np.maximum((1 - sm(S - a0[None], 0, .09)) if mit[0] else 0 * S, (1 - sm(a1[None] - S, 0, .09)) if mit[1] else 0 * S); hc, ec = .026, .030; D = D * (1 - we) + hc * we - ec * we ** 2 * np.cos(ph)[None]; sg = (-(we if mit[0] else 0 * S) * (S < L / 2) + (we if mit[1] else 0 * S) * (S >= L / 2)) * (hc - ec * we ** 2) * np.cos(ph)[None]; c, sn = np.cos(ph)[None], np.sin(ph)[None]; out = -q[None] + D * c - back * np.where(q > 0, np.cos(ph), 1)[None] - back * (1 - np.where(q > 0, np.cos(ph), 1))[None]
    P = A[None, None] + d * (S + sg - back * 0)[..., None] + o * out[..., None]; X = np.concatenate([P, (z[None] + D * sn)[..., None]], 2); ob = patch(name, X, None, np.stack([X_ / w, 1 - Y_ / hh], -1) if hi else None, None if hi else np.stack([S, np.broadcast_to(t[None], S.shape)], -1), mat)
    if not hi: thin(ob, tri); flag(ob, dn)
    return ob


# ---------- 木料：每一面從哪張圖的哪一條來 ----------
WS = ('posts', 'posts', 'posts', 'posts', 'ends', 'win', 'win', 'R1', 'R1', 'leaf', 'leaf', 'bench', 'benchtop', 'U1', 'U1', 'BU3', 'win', 'win')      # 圖槽；同一張圖出現好幾次，是因為相鄰的兩面在稜角上要各自有座標
def slots():
    import copy
    o = []; C_ = {}
    for i, n in enumerate(WS):
        p = os.path.join(HI, n + '.png'); p = p if os.path.exists(p) else os.path.join(HI, 'U2.png'); C_[n] = C_.get(n) or PP.View(p, (1, 0, 0, 0), (0, 1, 0, 0), clean=True); v = copy.copy(C_[n]); v.cf = (f'f{i}', lambda P: P); o.append(v)
    return o
POSTX = [(62, 190), (216, 346), (372, 500), (526, 655), (681, 808), (834, 963)]; POSTH = 1024      # posts.png 六根老木柱的左右緣
PXM = 480.                                                                                   # 木紋的比例：圖上幾個像素＝一公尺
def grain(k, L, w, u=.5, a=.3):
    """第 k 根老木頭上，長 L、寬 w 公尺的一條；太長就來回接。"""
    import tack_photo as T
    x0, x1 = POSTX[k % 6]; hw = min(w * PXM / 2, (x1 - x0) / 2 - 4); c = float(np.clip(x0 + (x1 - x0) * u, x0 + hw + 4, x1 - hw - 4)); n = max(1, round(L * PXM / POSTH / 1.35)); ln = min(POSTH - 8, L * PXM / n); y0 = 4 + a * (POSTH - 8 - ln); return T.rect(c - hw, y0, c + hw, y0 + ln, 'y', False, n)
ENDS = [(231, 307, 161, -159), (592, 308, 157, -159), (949, 307, 157, -159), (1306, 307, 158, -159)]      # ends.png 四個方木端面：中心、半寬
def timber(k, L, hw, hd, front=None, u=.5, e=None):
    """方木四個面：各用一根不同的老木頭；front＝{面: (圖槽, 條)} 換成別張圖。"""
    import tack_photo as T
    S = {j: (j, grain(k + (0, 2, 3, 5)[j], L, 2 * (hw if j % 2 == 0 else hd), u, (k * .37 + j * .29) % 1)) for j in range(4)}; S.update(front or {}); q = ENDS[(k if e is None else e) % 4]; return T.faces(S, (4, *q))
PLK = [(129, 243), (246, 378), (380, 512), (674, 835), (838, 954), (956, 1060)]              # U1 圖下半部六片直木板的左右緣
def boards(k, L, hw, hd):
    """鋪板：正面、背面用二樓牆板的圖，側面用老木頭。"""
    import tack_photo as T
    p, q = PLK[k % 6], PLK[(k + 3) % 6]; return T.faces({0: (13, T.rect(p[0] + 4, 700, p[1] - 4, 1240, 'y', False, 2)), 2: (14, T.rect(q[0] + 4, 700, q[1] - 4, 1240, 'y', True, 2)), 1: (1, grain(k, L, 2 * hd)), 3: (3, grain(k + 2, L, 2 * hd))}, (4, *ENDS[k % 4]))
def wob(sd, A=.004, B=.0012):
    import tack_photo as T
    return lambda P, N: A * T.vn(P * .35, .11, sd) + B * T.vn(P, .035, sd + 3)
def slat(name, a, b, U, V_, hw, hd, slot, st, vs, mat, hi, h=.0045):
    """窗格的細木條：高模四面都有，低模只做看得到的三面（正面 −V、左右）。st＝正面在圖上的一條。"""
    import tack_photo as T
    a, b, U, V_ = (np.array(q, float) for q in (a, b, U, V_))
    if hi: return T.bar(name, [a, (a + b) / 2, b], U, V_, hw, hd, .0035, T.faces({0: (slot, st), 1: (slot + 1, st), 2: (16, st), 3: (17, st)}), vs, mat, True, re=(.0008, .0008), amp=.0035, crack=.008, h=h)
    X = np.array([[p - U * hw + V_ * hd, p - U * hw - V_ * hd, p + U * hw - V_ * hd, p + U * hw + V_ * hd] for p in (a, b)]); L = np.linalg.norm(b - a); w = np.r_[0, 2 * hd, 2 * hd + 2 * hw, 4 * hd + 2 * hw]; n = np.stack([np.broadcast_to(w[None], (2, 4)), np.array([[0.] * 4, [L] * 4])], -1); X = X.transpose(1, 0, 2) if np.dot(np.cross(X[0, 2] - X[0, 1], X[1, 1] - X[0, 1]), -V_) > 0 else X.transpose(1, 0, 2)[::-1]; n = n.transpose(1, 0, 2); o = patch(name, X, None, None, n); return flag(o)


# ---------- 瓦 ----------
TCOV = [(48, 27, 248, 479), (297, 26, 496, 479), (544, 27, 743, 479), (792, 27, 991, 480), (1039, 27, 1239, 479), (1288, 27, 1489, 479), (48, 539, 249, 992), (296, 540, 496, 992), (544, 539, 743, 992), (791, 540, 992, 992), (1039, 540, 1239, 992), (1287, 540, 1491, 992)]
TPAN = [(47, 38, 252, 488), (297, 38, 500, 488), (545, 38, 747, 487), (794, 38, 996, 486), (1039, 39, 1241, 486), (1286, 39, 1486, 485), (49, 540, 254, 987), (297, 540, 500, 987), (545, 540, 747, 986), (794, 540, 994, 987), (1038, 540, 1241, 987), (1284, 540, 1486, 988)]
TRDG = [(37, 116, 493, 282), (540, 117, 996, 283), (1044, 116, 1501, 283), (37, 424, 494, 592), (541, 424, 997, 593), (1045, 425, 1502, 593), (37, 737, 495, 909), (541, 737, 998, 909), (1044, 738, 1502, 909)]
DISC = [(227, 719, 156, -160), (591, 719.5, 157, -160), (946.5, 719.5, 156, -159), (1308, 720, 158, -161)]
RC, LC, LP, PW = .096, .440, .430, .138                                                       # 筒瓦半徑、長，板瓦長、半寬
def soft(a):
    """石階：前緣磨得太白，壓下來。"""
    L = box(a @ LW, 2, 1); return a * (1 - .40 * sm(L, .50, .82))[..., None]
def even(a):
    """脊瓦的圖：每一節上亮下暗的打光抹平。"""
    a = a.copy()
    for x0, y0, x1, y1 in TRDG:
        for u0, u1 in ((x0 - 8, x0 + 62), (x0 + 62, x1 + 8)): q = a[y0 - 6:y1 + 6, u0:u1]; r = np.median(q @ LW, 1); k = np.ones(15) / 15; r = np.convolve(np.pad(r, 7, mode='edge'), k, 'valid'); q *= np.clip(np.median(r) / np.maximum(r, .02), .5, 1.9)[:, None, None]
    return np.clip(a, 0, 1)
def filled(n):
    """白底的圖把輪廓外補滿，存成檔案給材質用。"""
    f = os.path.join(CACHE, f'GD20f_{n}_{int(os.path.getmtime(os.path.join(HI, n + ".png")))}.png')
    if not os.path.exists(f):
        os.makedirs(CACHE, exist_ok=True); t = f[:-4] + '_%d.png' % os.getpid(); PP.write(even(pic(n, True)[0]) if n == 'tileridge' else soft(pic(n, True)[0]) if n == 'ST' else pic(n, True)[0], t)
        try: os.replace(t, f)
        except OSError: os.remove(t)
    return f
def dirty(n):
    """瓦溝積灰：筒瓦貼著板瓦的兩側、板瓦被筒瓦夾住的兩邊壓暗；露在外面的地方對比拉開一點。"""
    f = filled(n); o = f[:-4] + '_dirt3.png'
    if not os.path.exists(o):
        a = pic(n, True)[0].copy(); m = a.mean((0, 1)); a = np.clip(m + (a - m) * 1.18, .01, 1.); x = np.arange(a.shape[1]) + .5
        for x0, y0, x1, y1 in (TCOV if n == 'tilecov' else TPAN): u = np.abs(x - (x0 + x1) / 2) / ((x1 - x0) / 2 - 7); k = 1 - (.52 * sm(u, .60, .90) if n == 'tilecov' else .60 * sm(u, .30, .72)); q = slice(max(0, y0 - 14), y1 + 14), slice(max(0, x0 - 12), x1 + 12); a[q] = a[q] * k[q[1]][None, :, None]
        t = o[:-4] + '_%d.png' % os.getpid(); PP.write(a, t); os.replace(t, o)
    return o
def h_flat(n, k=.012):
    """瓦、陶、布這類平滑的東西：只有表面的坑和裂。"""
    a, _ = pic(n, True); L = a @ LW; hp = L - box(L, 9); return (k * np.clip(box(hp, 1, 1), -.12, .12) - 1.6 * k * np.clip(-hp - .08, 0, .2)).astype(F)
KIND.update(tile=h_flat, jar=h_flat, cups=h_flat, lantern=h_flat, FL=h_flat, leaf=h_flat, win=h_flat)
def shell_mesh(name, R, X, P, n, mat, hi, dn=1., SL=None, W=None):
    """一片片網格：X (列, 行, 3)、P (列, 行, 2)＝圖上像素；低模另外給攤平的公尺（SL 沿著走、W 橫著走）。"""
    hh, w = pic(n, True)[0].shape[:2]; X = X.transpose(1, 0, 2); P = P.transpose(1, 0, 2); o = patch(name, X, None, np.stack([P[..., 0] / w, 1 - P[..., 1] / hh], -1) if hi else None, None if hi else np.stack([np.broadcast_to(W, X.shape[1::-1]).T if np.ndim(W) == 1 else W.T, np.broadcast_to(SL[:, None], X.shape[1::-1]).T], -1), mat); return o if hi else flag(o, dn)
def cover(k, hi, mat, h=.0052, lod=0):
    """筒瓦：原點在上端、往 −Y（下坡）伸 LC；下端有一圈唇，再收進去一點看得到厚度。"""
    x0, y0, x1, y1 = TCOV[k]; cx, hw = (x0 + x1) / 2, (x1 - x0) / 2 - 7; th = np.linspace(-104, 104, (math.ceil(RC * 3.7 / h) if hi else (6, 4, 3)[lod]) + 1); s = np.linspace(0, LC, math.ceil(LC / h) + 1) if hi else np.array(((0, LC - .056, LC - .048, LC), (0, LC - .050, LC), (0, LC))[lod]); r = RC * (.885 + .10 * s / LC) + .0075 * sm(s, LC - .055, LC - .047) * (1 - .35 * sm(s, LC - .012, LC)); v = y0 + 7 + (y1 - y0 - 13) * s / LC
    if not lod: s = np.r_[s, LC + .001, LC - .040]; r = np.r_[r, r[-1] - .021, r[-1] - .023]; v = np.r_[v, y1 - 11, y1 - 26]
    t = np.radians(th)[None]; f = .45 * np.sin(t) + .55 * th[None] / 104; px, py = np.broadcast_to(cx + hw * f, (len(s), len(th))), np.broadcast_to(v[:, None], (len(s), len(th))); D = bil(height('tilecov'), py, px) * (s < LC)[:, None] if hi else 0.; R = np.broadcast_to(r[:, None] + D, px.shape)
    X = np.stack([R * np.sin(t), np.broadcast_to(-s[:, None], R.shape), R * np.cos(t)], -1); sl = np.r_[0, np.cumsum(np.hypot(np.diff(s), np.diff(r)))]; return shell_mesh(f'Cover{k:02d}', None, X[::-1], np.stack([px, py], -1)[::-1], 'tilecov', mat, hi, 1., -sl[::-1], th / 104 * RC * 1.82)
def pan(k, hi, mat, h=.0056, lod=0):
    """板瓦：中間凹，下端厚唇翹起來壓在下一片上面。"""
    x0, y0, x1, y1 = TPAN[k]; cx, hw = (x0 + x1) / 2, (x1 - x0) / 2 - 7; u = np.linspace(-1, 1, (math.ceil(2 * PW / h) if hi else (4, 2, 2)[lod]) + 1)[None]; s = np.linspace(0, LP, math.ceil(LP / h) + 1) if hi else np.array((0, LP - .030, LP)); q = s / LP; drop = np.r_[.010 * sm(s, LP - .020, LP) ** 2, .017, .027, .029] if hi else np.array((0, 0, .004, .027)); s = np.r_[s, LP + .001, LP - .001, LP - .030] if hi else np.r_[s, LP]; q = np.r_[q, 1.004, 1.012, 1.012] if hi else np.r_[q, 1.]
    if lod: i = ((0, 2, 3), (0, 2))[lod - 1]; s, q, drop = s[list(i)], q[list(i)], drop[list(i)]
    S = np.broadcast_to(s[:, None], (len(s), u.shape[1])); U_ = np.broadcast_to(u, S.shape); py = y0 + 12 + (y1 - 9 - 24 * U_ ** 2 - y0 - 12) * np.minimum(q, 1)[:, None]; px = cx + hw * .93 * U_; D = bil(height('tilepan'), py, px) * (np.arange(len(s)) < len(s) - 3)[:, None] if hi else 0.; Z = .046 * U_ ** 2 + .024 * np.minimum(s / LP, 1)[:, None] - drop[:, None] + D
    X = np.stack([PW * U_, -S, Z], -1); sl = np.r_[0, np.cumsum(np.hypot(np.diff(s), np.diff(Z[:, 0]) if not hi else np.diff(drop)))]; return shell_mesh(f'Pan{k:02d}', None, X[::-1], np.stack([px, py], -1)[::-1], 'tilepan', mat, hi, 1., -sl[::-1], u[0] * PW * 1.05)
def disc(k, hi, mat, r=.099, h=.0045, lod=0):
    """瓦當：圓盤加三圈同心凸線；原點在圓心，朝 −Y。"""
    cx, cy, rx, ry = DISC[k]; nr, na = (math.ceil(r / h), 84) if hi else (1, (12, 9, 6)[lod]); q = np.linspace(0, 1, nr + 1); prof = lambda p: .010 * sm(p, .74, .80) * (1 - sm(p, .955, 1.)) + .006 * sm(p, .50, .54) * (1 - sm(p, .60, .64)) + .006 * sm(p, .27, .31) * (1 - sm(p, .37, .41)) + .006 * (1 - sm(p, .16, .20)); a = np.linspace(0, 2 * PI, na + 1); R = np.r_[q, 1.0, 1.0] if hi else np.r_[q, 1.0]; Y = np.r_[-.010 - prof(q) if hi else np.full(len(q), -.016), 0., .03] if hi else np.r_[-.012, -.016, .025]
    P = np.stack([cx + np.minimum(R, .97)[:, None] * rx * np.cos(a), cy + np.minimum(R, .97)[:, None] * ry * np.sin(a)], -1); X = np.stack([r * R[:, None] * np.cos(a), np.broadcast_to(Y[:, None], (len(R), len(a))), r * R[:, None] * np.sin(a)], -1); X[:, -1] = X[:, 0]; o = shell_mesh(f'Disc{k}', None, X, P, 'ends', mat, hi, 1., np.r_[0, np.cumsum(np.hypot(np.diff(R * r), np.diff(Y)))], np.zeros(len(a))) if hi else None
    if hi: return o
    import bpy                                                                               # 低模：正面一個圓盤（從中心放射）、外面一圈邊
    v = [(0, -.012, 0)] + [(r * math.cos(t), -.016, r * math.sin(t)) for t in a[:-1]] + [(r * math.cos(t), .025, r * math.sin(t)) for t in a[:-1]]; n = na; fs = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + ([(1 + i, 1 + n + i, 1 + n + (i + 1) % n, 1 + (i + 1) % n) for i in range(n)] if lod < 2 else []); v = v if lod < 2 else v[:n + 1]; me = bpy.data.meshes.new(f'Disc{k}'); me.from_pydata(v, [], fs); me.polygons.foreach_set('use_smooth', [True] * len(fs)); uv = me.uv_layers.new(name='NUV'); g = []
    for i in range(n): g += [(0, 0), (r * math.cos(a[i]), r * math.sin(a[i])), (r * math.cos(a[i + 1]), r * math.sin(a[i + 1]))]
    for i in range(n if lod < 2 else 0): g += [(1 + a[i] * r, .041), (1 + a[i] * r, 0), (1 + a[i + 1] * r, 0), (1 + a[i + 1] * r, .041)]
    uv.data.foreach_set('uv', np.array(g, F).ravel()); o = bpy.data.objects.new(f'Disc{k}', me); bpy.context.scene.collection.objects.link(o); [e.__setattr__('use_edge_sharp', True) for e in me.edges if max(e.vertices) <= n and 0 not in e.vertices]; return flag(o)
RS = ('tileridge', 'tileridge', 'ends', 'tilecov', 'tileridge', 'tileridge')                                           # 脊瓦的圖槽
def rslots():
    import copy
    o = []
    for i, n in enumerate(RS): v = PP.View(filled(n) if n == 'tileridge' else os.path.join(HI, n + '.png'), (1, 0, 0, 0), (0, 1, 0, 0), clean=True); v.cf = (f'f{i}', lambda P: P); o.append(v)
    return o
def roll(k, hi, mat, vs, L=.56, r=.096):
    """脊上的一節圓瓦：原點在下端、往 +Y（上坡）伸，下端一圈粗的。"""
    import tack_photo as T
    x0, y0, x1, y1 = TRDG[k]; t = np.array((0, .06, .115, .16, .5, 1.)); w = r * np.array((1.13, 1.17, 1.13, 1.00, .975, .95)); f = T.strip([(0, x0 + 5, y0 + 6, x0 + 5, y1 - 6), (.115, x0 + 50, y0 + 6, x0 + 50, y1 - 6), (.16, x0 + 72, y0 + 20, x0 + 72, y1 - 16), (1, x0 + (x1 - x0) * .93, y0 + 20, x0 + (x1 - x0) * .93, y1 - 16)]); o = T.bar(f'Roll{k}', np.stack([t * 0, t * L, t * 0], 1), (1., 0, 0), (0, 0, -1.), w, w, w, T.stick(0, f, (2, *DISC[k % 4])), vs, mat if hi else None, hi, lo=(4, 1, 1), re=(.004, .004), rnd=True, amp=.004, crack=.010, h=.0052, ts=[.115 * L, .16 * L]); return cull(o, hi)
def cull(o, hi, d=(0, 0, -1.), lim=.80, ends=True):
    """低模：朝下、看不到的面拿掉。"""
    import bmesh
    if hi: return o
    b = bmesh.new(); b.from_mesh(o.data); b.normal_update(); bmesh.ops.delete(b, geom=[q for q in b.faces if q.normal.dot(d) > lim], context='FACES'); b.to_mesh(o.data); b.free(); return o
def band(k, hi, mat, vs, L=.56):
    """脊兩邊壓著瓦的細條。"""
    import tack_photo as T
    x0, y0, x1, y1 = TRDG[(k * 4 + 3) % 9]; st = T.rect(x0 + 78, y0 + 24, x1 - 14, y1 - 22, 'x', k % 2 == 1); o = T.bar(f'Band{k}', [(0, 0, 0), (0, L / 2, 0), (0, L, 0)], (1., 0, 0), (0, 0, -1.), .036, .034, .018, T.faces({0: (0, st), 1: (1, st), 2: (4, st), 3: (5, st)}), vs, mat if hi else None, hi, lo=(1, 1, 1), re=(.006, .006), shape=wob(k + 20, .003, .001), amp=.004, crack=.01, h=.0055); return cull(o, hi)
def horn(k, hi, mat, vs, L=.46, r=.100, r1=.150, up=.070, pw=1.5):
    """屋角翹起來的一節：越往外越粗、往上翹，端面有圈紋。原點在裡面那頭，往 −Y（外）伸。"""
    import tack_photo as T
    t = np.linspace(0, 1, 9); x0, y0, x1, y1 = TRDG[k]; w = r + (r1 - r) * t ** pw; f = T.strip([(0, x1 - 12, y0 + 20, x1 - 12, y1 - 16), (.84, x0 + 78, y0 + 20, x0 + 78, y1 - 16), (.92, x0 + 50, y0 + 7, x0 + 50, y1 - 7), (1, x0 + 6, y0 + 7, x0 + 6, y1 - 7)]); p = np.stack([t * 0, -t * L, up * t ** 2], 1); d = np.gradient(p, axis=0); n = np.stack([d[:, 0] * 0, d[:, 2], -d[:, 1]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); g0 = T.stick(0, f, (2, *DISC[k % 4]))
    def ringed(P, N): q = np.linalg.norm(P - p[-1], axis=-1) / r1; return 0 * q
    o = T.bar(f'Horn{k}', p, (1., 0, 0), -n, w, w, w, g0, vs, mat if hi else None, hi, lo=(6, 1, 2), re=(.006, .010), rnd=True, amp=.006, crack=.012, h=.0052, shape=ringed); return o


# ---------- 平面的一塊（天花、地板、櫃台、屋簷底） ----------
def panel(name, n, O, U, W, lu, lv, bx, reps=(1, 1), hi=True, mat=None, h=.010, amp=1., dn=1., rel=True):
    """從 O 往 U（右）、W（上）鋪一塊；bx＝圖上 (左, 右, 下, 上)；reps＝左右、上下來回接幾次。正面朝 U×W。"""
    O, U, W = (np.array(q, float) for q in (O, U, W)); nu, nv = (math.ceil(lu / h) + 1, math.ceil(lv / h) + 1) if hi else (2, 2); a, b = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing='ij'); g = lambda t, k: np.abs((t * k + 1) % 2 - 1) if k > 1 else t; px, py = bx[0] + (bx[1] - bx[0]) * g(a, reps[0]), bx[2] + (bx[3] - bx[2]) * g(b, reps[1]); D = bil(height(n), py, px) * amp if hi and rel else 0 * a
    hh, w = pic(n)[0].shape[:2]; o = patch(name, O + U * (a * lu)[..., None] + W * (b * lv)[..., None] + np.cross(U, W) * D[..., None], None, np.stack([px / w, 1 - py / hh], -1) if hi else None, None if hi else np.stack([a * lu, b * lv], -1), mat); return o if hi else flag(o, dn)


# ---------- 陶罐、燈籠、杯碗：照圖的輪廓轉一圈 ----------
def lathe(name, n, bx, H_, hi, mat, sides=14, tol=.003, h=.005, dn=1., axis=None, white=True):
    a = pic(n)[0]; x0, y0, x1, y1 = bx; k = a[y0:y1, x0:x1].min(2) < .86; cx = (x1 - x0) / 2 if axis is None else axis - x0; S = H_ / (y1 - y0); L_ = np.where(k.any(1), cx - k.argmax(1), 0); R_ = np.where(k.any(1), k.shape[1] - k[:, ::-1].argmax(1) - cx, 0); r = box(((L_ + R_) / 2)[:, None].astype(F), 3, 1)[:, 0]; y = np.arange(y1 - y0, dtype=float)
    r, y = r[2:-2] - 2.5, y[2:-2]; r = np.r_[0, r, 0]; y = np.r_[y[0], y, y[-1]]; r, y = r[::-1], y[::-1]; z = (y1 - y0 - y) * S; sl = np.r_[0, np.cumsum(np.hypot(np.diff(r), np.diff(y)))] * S
    if hi: q = np.linspace(0, sl[-1], math.ceil(sl[-1] / h) + 1); na = math.ceil(2 * PI * r.max() * S / h)
    else: import jar_photo as JP; ok = JP.rows_of(r * S, z, sl, tol); q = np.asarray(ok if np.asarray(ok).dtype != bool else sl[ok], float); na = sides
    rr, yy = np.interp(q, sl, r), np.interp(q, sl, y); t = np.linspace(-PI, PI, na + 1); d = np.where(np.abs(t) <= PI / 2, t, np.sign(t) * (PI - np.abs(t))); f = .45 * np.sin(d) + .55 * d / (PI / 2); px, py = x0 + cx + rr[:, None] * f[None] * .985, np.broadcast_to((y0 + yy)[:, None], (len(q), na + 1)); D = bil(height(n), py, px) * sm(rr, 3, 20)[:, None] if hi else 0.; R = np.broadcast_to(rr[:, None] * S + D, (len(q), na + 1))
    X = np.stack([R * np.sin(t), -R * np.cos(t), np.broadcast_to(((y1 - y0 - yy) * S)[:, None], R.shape)], -1); X[:, -1] = X[:, 0]; o = shell_mesh(name, None, X, np.stack([px, py], -1), n, mat, hi, dn, q, t[None] * rr[:, None] * S)
    if not hi:
        import bmesh
        b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); b.to_mesh(o.data); b.free()
    return o


# ---------- 石臺：兩段接成一長條的圖 ----------
def strips():
    """側面、背面的石臺各分兩段放大，左右接成一張長條圖。"""
    for n, src, y0, y1, hh in (('GSs', 'GS', 48, 548, 412), ('GBs', 'GB', 168, 618, 250)):
        a, _ = pic(src, True); p, q = a[y0:y0 + hh], a[y1:y1 + hh]; w = 40; k = np.linspace(0, 1, w)[None, :, None].astype(F); o = np.concatenate([p[:, :-w], p[:, -w:] * (1 - k) + q[:, :w] * k, q[:, w:]], 1); f = os.path.join(CACHE, f'GD20_{n}.png'); os.makedirs(CACHE, exist_ok=True); PP.write(o, f); b = o; _A[n, True] = _A[n, False] = (b, np.ones(b.shape[:2], bool)); KIND[n] = h_stone; H = h_stone(n); _H[n] = H; FILES[n] = f
FILES = {}
def where(n): return FILES.get(n) or os.path.join(HI, n + '.png')


# ---------- 旗子：照圖的輪廓剪 ----------
FLX, FLY, FLS = 320., 232., 661.                                                             # FL.png 上旗子的中線、上緣、一公尺幾個像素
def flag_shape():
    """布的範圍（去掉竹竿、繩結和很細的線頭）。"""
    a = pic('FL')[0]; r, g, b = a[..., 0], a[..., 1], a[..., 2]; y = np.arange(a.shape[0])[:, None]; k = (a.min(2) < .80) & (y > 226); k &= box(k.astype(F), 4, 1) > .30; m = k.copy(); st = [(400, 100)]; lab = np.zeros(k.shape, bool); lab[600, 100] = k[600, 100]
    for _ in range(4000):                                                                # 從布中間往外長，不連著的碎片丟掉
        n = lab.copy(); n[1:] |= lab[:-1]; n[:-1] |= lab[1:]; n[:, 1:] |= lab[:, :-1]; n[:, :-1] |= lab[:, 1:]; n &= k
        if (n == lab).all(): break
        lab = n
    return lab
def flag_at(px, py):
    """布的起伏：上緣綁著的三個地方貼著竹竿，往下慢慢飄起來。"""
    x, z = (np.asarray(px, float) - FLX) / FLS, -(np.asarray(py, float) - FLY) / FLS; t = np.clip(-z / 1.5, 0, 1); q = sm(t, 0, .35); y = -.030 * q * np.sin(x * 9.5 + t * 2.0 + .6) - .016 * q * np.sin(x * 19 - t * 3) - .050 * t ** 1.6 + .012 * np.sin(z * 7 + 1) * q; return np.stack([x, y, z], -1)
def loops_(m):
    """遮罩的邊界，一圈一圈的整數格點。"""
    h, w = m.shape; p = np.pad(m, 1); E = {}
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        if not p[y, x + 1]: E.setdefault((x, y), []).append((x + 1, y))
        if not p[y + 2, x + 1]: E.setdefault((x + 1, y + 1), []).append((x, y + 1))
        if not p[y + 1, x]: E.setdefault((x, y + 1), []).append((x, y))
        if not p[y + 1, x + 2]: E.setdefault((x + 1, y), []).append((x + 1, y + 1))
    out = []
    while E:
        s = next(iter(E)); c = s; L = []
        while c in E: n = E[c].pop(); E.pop(c) if not E[c] else None; L.append(c); c = n
        out.append(np.array(L, float))
    return out
def rdp_(P, tol):
    n = len(P); Q = np.r_[P, P[:1]]; j = int(np.argmax(np.hypot(*(P - P[0]).T))); keep = {0, j, n}; st = [(0, j), (j, n)]
    while st:
        a, b = st.pop()
        if b - a < 2: continue
        d = Q[b] - Q[a]; l = np.hypot(*d); q = Q[a + 1:b] - Q[a]; e = np.abs(d[0] * q[:, 1] - d[1] * q[:, 0]) / l if l > 1e-9 else np.hypot(*q.T); i = int(e.argmax())
        if e[i] > tol: keep.add(a + 1 + i); st += [(a, a + 1 + i), (a + 1 + i, b)]
    return P[sorted(k % n for k in keep - {n})]
def flag_mesh(m, hi, mat, h=3., tol=2.4, cell=52):
    """高模：密格子（輪廓外多留三圈，低模的邊才烘得到）；低模：照輪廓切三角形，只做正面，背面烘完再複製。"""
    import bpy
    from mathutils import Vector as V
    from mathutils.geometry import delaunay_2d_cdt
    hh, w = m.shape
    if hi:
        ys, xs = np.nonzero(m); x = np.arange(xs.min() - 9, xs.max() + 10, h); y = np.arange(ys.min() - 9, ys.max() + 10, h)[::-1]; X, Y = np.meshgrid(x, y, indexing='ij'); g = box(m.astype(F), 6, 1)[np.clip(Y.astype(int), 0, hh - 1), np.clip(X.astype(int), 0, w - 1)] > .02; P = flag_at(X, Y); P[..., 1] -= bil(height('FL'), Y, X) * .6; return patch('Flag', P, g, np.stack([X / w, 1 - Y / hh], -1), None, mat)
    P, E = [], []
    for L in loops_(m):
        a = abs(np.sum(L[:, 0] * np.roll(L[:, 1], -1) - np.roll(L[:, 0], -1) * L[:, 1])) / 2
        if a < 90: continue
        s = rdp_(L, tol); n = len(P); P += [tuple(q) for q in s]; E += [(n + i, n + (i + 1) % len(s)) for i in range(len(s))]
    far = box((~m).astype(F), 18, 1) < .002; rs = np.random.default_rng(2)
    for i, x in enumerate(np.arange(20, w, cell)):
        for y in np.arange(FLY + 20, hh, cell): q = (x + rs.uniform(-8, 8), y + (i % 2) * cell / 2 + rs.uniform(-8, 8)); P += [q] if q[0] < w and q[1] < hh and far[int(q[1]), int(q[0])] else []
    co, _, fs, *_ = delaunay_2d_cdt([V(p) for p in P], E, [], 0, 1e-6); co = np.array([tuple(c) for c in co]); c = np.array([co[list(f)].mean(0) for f in fs]).astype(int); fs = [list(f) for f, (x, y) in zip(fs, c) if m[min(y, hh - 1), min(x, w - 1)]]; fs = [f if (co[f[1]] - co[f[0]])[0] * (co[f[2]] - co[f[0]])[1] - (co[f[1]] - co[f[0]])[1] * (co[f[2]] - co[f[0]])[0] < 0 else f[::-1] for f in fs]
    me = bpy.data.meshes.new('Flag'); me.from_pydata([tuple(q) for q in flag_at(co[:, 0], co[:, 1])], [], fs); me.polygons.foreach_set('use_smooth', [True] * len(fs)); me.uv_layers.new(name='NUV').data.foreach_set('uv', np.array([(co[v][0] / FLS, -co[v][1] / FLS) for f in fs for v in f], F).ravel()); b = bpy.data.objects.new('Flag', me); bpy.context.scene.collection.objects.link(b); import bmesh as bm_; q = bm_.new(); q.from_mesh(me); bm_.ops.delete(q, geom=[v for v in q.verts if not v.link_faces], context='VERTS'); q.to_mesh(me); q.free(); return flag(b)


if __name__ == '__main__' and sys.argv[1:2] == ['heights']:
    for n in sys.argv[2:]: h = height(n); lo, hi = np.percentile(h, (.5, 99.5)); g = (h - lo) / (hi - lo); gy, gx = np.gradient(h * 340); s = np.clip(.62 + (gx + gy) * .55, 0, 1); PP.write(np.concatenate([pic(n)[0], np.repeat(g[..., None], 3, 2), np.repeat(s[..., None], 3, 2)], 1), sys.argv[1] and os.path.join(os.environ.get('OUT', '.'), f'h_{n}.png')); print(n, h.shape, (lo * 1000).round(1), (hi * 1000).round(1))
