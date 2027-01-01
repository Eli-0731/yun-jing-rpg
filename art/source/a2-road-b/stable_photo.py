"""stable_photo.py：GD21 馬棚 v003 的形體——照放大重畫的參考圖（art/references/GD21/hi/*.png）做。
圓木柱、橫木、草料槽、墊石：一圈截面沿著中線走，四面各投影一張圖（tack_photo.bar）；茅草簷：照圖上每一根草尖的輪廓剪，再彎到屋簷上；草束、散草、竹竿只做幾種，擺很多份。
同一張圖當顏色、也當高低。單位公尺；正面 −Y；z = 0 是地面。"""
import bpy, copy, math, os
import numpy as np
from mathutils import Vector as V
from mathutils.geometry import delaunay_2d_cdt
import photo_proj as PP, inn_photo as I, tack_photo as T, jar_photo as JP
F = np.float32; PI = math.pi; sm = I.sm; box = I.box; LW = I.LW; bil = I.bil; X_, Y_, Z_ = (1., 0, 0), (0, 1., 0), (0, 0, 1.)
INN = I.HI; HI = os.path.join(os.path.dirname(os.path.dirname(INN)), 'GD21', 'hi'); I.HI = T.HI = HI; pic = I.pic                # 共用函數改讀馬棚的圖
# ---------- 尺寸（正面圖 352.5、側面圖 356 像素一公尺；寬、深照工作包的格子放大，粗細和高度照圖） ----------
PX, YF, YB, SL = 1.88, -1.375, 1.465, .24                                                    # 柱中線、屋面坡度
KX, KY = 1.15, .00376
zt = lambda y: 2.525 - SL * (np.asarray(y, float) - YF)                                        # 茅草頂面
ZPF, ZPB = 2.275, 1.593                                                                      # 前、後簷樑中心
YH = (-1.62, -1.217, -.277, .655, 1.567)                                                     # 五根橫壓的竹竿


LUM = np.array((.3, .59, .11), F)
def like(a, k, R_):
    """依亮度校色：同樣亮度的草，紅綠、藍綠的比例改成參考圖那一塊（R_＝參考像素）的，明暗紋理不動。"""
    e = np.linspace(.10, .92, 14); m = a[k]; L = a @ LUM; o = np.ones_like(a)
    def cur(v, c): l = v @ LUM; g = [np.abs(l - q) < .05 for q in e]; ok = [i for i, q in enumerate(g) if q.sum() > 200]; return np.interp(e, e[ok], [v[g[i], c].mean() / v[g[i], 1].mean() for i in ok])
    for c in (0, 2): o[..., c] = np.interp(L, e, cur(R_, c) / cur(m, c))
    b = a * o; return (b * (L / np.maximum(b @ LUM, 1e-4))[..., None]).astype(F)
SIDE = ((.470, .180, .520, .222), (.600, .245, .660, .280))                                   # 側面參考圖上全是草的兩塊
def straw_pic(n):
    """茅草的圖：草和草之間漏出來的白底也要補掉（不只外圍），邊上半白的像素也不要，不然草尖會有一粒一粒的白點；補成暗的，像草縫裡的陰影。存成檔案給材質用。"""
    f = os.path.join(I.CACHE, f'GD21g_{n}_{int(os.path.getmtime(os.path.join(HI, n + ".png")))}.png')
    if (n, True) not in I._A:
        a = PP.read(os.path.join(HI, n + '.png')); w = (a.min(2) > .85) & (a.max(2) - a.min(2) < .07); s_ = (a.max(2) - a.min(2)) / np.maximum(a.max(2), .02); L = a @ LUM; q = box(w.astype(F), 4, 1); e = np.linspace(.15, .95, 17); d = q < .001
        ex = np.interp(L, e, [np.median(s_[d & (np.abs(L - v) < .06)]) if (d & (np.abs(L - v) < .06)).sum() > 50 else 0 for v in e]); k = ~((box(w.astype(F), 1, 1) > .03) & (a.min(2) > .50) | (q > .004) & (L > .42) & (s_ < .80 * ex)); b = a
        if n in ('TG', 'TF1', 'TF2'):                                                          # 側草照側面參考圖；前簷越靠兩頭越像側草（同一叢草轉過去），不然灰邊會像撕破的紙壓在金草上
            r = PP.read(os.path.join(HI, 'side.png')); h_, w_ = r.shape[:2]; b = like(a, k & (q < .5), np.concatenate([r[int(y0 * h_):int(y1 * h_), int(x0 * w_):int(x1 * w_)].reshape(-1, 3) for x0, y0, x1, y1 in SIDE]))
            if n != 'TG': x = np.arange(a.shape[1], dtype=F); u = (1 - sm(x if n == 'TF1' else a.shape[1] - 1 - x, 235, 430))[None, :, None]; b = (a + (b * np.array((.935, .926, .918), F) - a) * u).astype(F)
        I._A[n, True] = ((PP.fill(b, k) * (1 - .42 * box((~k).astype(F), 1, 2))[..., None]).astype(F), k)
    if not os.path.exists(f):
        os.makedirs(I.CACHE, exist_ok=True); t = f[:-4] + '_%d.png' % os.getpid(); PP.write(I._A[n, True][0], t)
        try: os.replace(t, f)
        except OSError: os.remove(t)
    return f


def comb(a, r=8, s=8):
    """順著草的方向抹平：每一點量附近草的走向，沿著走向取平均。草是一條一條的長稜，不會因為草上的深淺斑變成一顆一顆。"""
    gy, gx = np.gradient(box(a, 1, 1)); A, B, C = (box(q.astype(F), s, 2) for q in (gx * gx, gy * gy, gx * gy)); th = .5 * np.arctan2(2 * C, A - B) + PI / 2; dx, dy = np.cos(th), np.sin(th); y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]] + .5
    return (sum(bil(a, y + t * dy, x + t * dx) for t in range(-r, r + 1, 2)) / (r + 1)).astype(F)
def h_thatch(n):
    """茅草：每一根草是一條小圓稜，草和草之間的暗縫凹下去；一層壓一層的地方看大片明暗。屋面（TT）的草直，凹凸再輕一點，不然像毛皮。"""
    straw_pic(n); a, k = pic(n, True); tt = n == 'TT'; L = comb(a @ LW, *((14, 16) if tt else (8, 8))); q = L - box(L, 3, 1); g = L - box(L, 14, 2); w = box(L, 6, 1) - box(L, 46, 2)
    return ((.0007 if tt else .0008) * np.clip(q, -.10, .10) / .10 + (.0009 if tt else .0018) * np.clip(g, -.16, .16) / .16 + .0080 * np.clip(w, -.12, .12) / .12).astype(F)
def h_under(n): a, _ = pic(n); L = a @ LW; q = box(L, 2, 1) - box(L, 9, 2); g = box(L, 9, 2) - box(L, 60, 2); return (.0032 * np.clip(q, -.14, .14) / .14 + .011 * np.clip(g, -.10, .10) / .10).astype(F)
def h_ground(n):
    """地面：草疊在泥上面，亮的草高、暗的泥低；蹄印是大片的暗凹。"""
    a, _ = pic(n); L = a @ LW; q = L - box(L, 4, 1); s = np.clip(a[..., 0] - a[..., 2], 0, .5); w = box(L, 14, 2) - box(L, 60, 2)
    return (.007 * np.clip(q, -.12, .18) / .18 + .010 * sm(box(s, 5, 1), .10, .34) + .016 * np.clip(w, -.08, .05) / .08).astype(F)
def h_hay(n): a, _ = pic(n); L = comb(a @ LW, 6, 4); q = L - box(L, 5, 1); g = L - box(L, 30, 2); return (.0020 * np.clip(q, -.14, .14) / .14 + .0055 * np.clip(g, -.2, .2) / .2).astype(F)
I.KIND.update(TV=h_under, TF=h_thatch, TB=h_thatch, TG=h_thatch, TT=h_thatch, TC=h_thatch, TU=h_thatch, GL=h_ground, GR=h_ground, GA=h_ground, HY=h_hay)


# ---------- 木料的圖槽 ----------
WS = ('P1', 'P1', 'P2', 'P2', 'RL', 'RL', 'RL', 'RL', 'LE'); BS = ('TRF', 'TRF', 'TRB', 'TRB', 'TRS', 'TRS', 'LE', 'RL', 'RL'); SS = ('SP', 'SP', 'SP', 'SP', 'SPT', 'SPT')
def slots(ns):
    o, C_ = [], {}
    for i, n in enumerate(ns): C_[n] = C_.get(n) or PP.View(os.path.join(HI, n + '.png'), (1, 0, 0, 0), (0, 1, 0, 0), clean=True); v = copy.copy(C_[n]); v.cf = (f'f{i}', lambda P: P); o.append(v)
    return o
ENDS = [(430, 221, 188, 184), (1098, 230, 155, 172), (450, 757, 158, 148), (1120, 735, 158, 135)]      # LE.png 四個圓木端面：中心、半寬、半高
def edges(n, a0, a1, ax='y', step=48, s0=0, s1=None):
    """一根圓木在圖上的左右緣（ax='y'：直的；'x'：橫的）。回傳 [(t, 左緣 x, y, 右緣 x, y)]、寬度（像素）、中線偏移（像素）。"""
    a = pic(n)[0]; k = (a[:, a0:a1] if ax == 'y' else a[a0:a1].transpose(1, 0, 2)).min(2) < .88; s1 = s1 or k.shape[0]; ys = np.linspace(s0 + 6, s1 - 7, max(3, (s1 - s0) // step)).astype(int); lo = np.array([np.median([k[y + j].argmax() for j in (-5, -2, 0, 2, 5)]) for y in ys]) + a0; hi = np.array([np.median([k.shape[1] - k[y + j, ::-1].argmax() for j in (-5, -2, 0, 2, 5)]) for y in ys]) + a0
    t = (ys - s0) / (s1 - s0); t[0], t[-1] = 0, 1; return [(q, l, y, r, y) if ax == 'y' else (q, y, l, y, r) for q, l, r, y in zip(t, lo, hi, ys)], hi - lo, (lo + hi) / 2
PS = {}                                                                                      # 名字 → (條, t, 寬, 中線)
def ps(n):
    if n not in PS:
        f, a0, a1, ax = {'A': ('P1', 50, 345, 'y'), 'B': ('P1', 365, 650, 'y'), 'C': ('P1', 690, 960, 'y'), 'D': ('P2', 40, 320, 'y'), 'E': ('P2', 375, 660, 'y'), 'F': ('P2', 690, 1010, 'y'), **{str(i): ('RL', *r, 'x') for i, r in enumerate(((22, 145), (185, 305), (345, 465), (512, 640), (680, 805), (845, 970)))}}[n]; e, w, c = edges(f, a0, a1, ax); PS[n] = (T.strip(e, .97), np.array([q[0] for q in e]), w, c)
    return PS[n]
def rep(f, n, a=0., b=1., rev=False): return lambda t, u: f((lambda q: 1 - q if rev else q)(a + (b - a) * np.abs((t * n + 1) % 2 - 1) if n > 1 else a + (b - a) * t), u)
def wob(sd, A, B): return lambda P, N: A * T.vn(P * (1, 1, .45), .10, sd) + B * T.vn(P, .035, sd + 3)


# ---------- 圓木 ----------
PPM = {'A': 835.5, 'B': 835.5, 'C': 736., 'D': 917., 'E': 917., 'F': 1076.}
def post(name, fr, rt, bk, lf, x, y, z1, z0, lean, sd, hi, mat, vs):
    """一根柱子：四個方向各看到哪張圖的哪一根；粗細、歪扭照圖。"""
    t = np.linspace(0, 1, 13); w = lambda n: np.interp(t, ps(n)[1], ps(n)[2]) / PPM[n] / 2; c = lambda n: np.interp(t, ps(n)[1], ps(n)[3] - ps(n)[3].mean()) / PPM[n]; f, s = (fr if fr in 'AB' else bk), (rt if rt in 'CF' else lf); hw, hd = w(f), np.clip(w(s), .90 * w(f), 1.08 * w(f)); k = np.sin(t * PI)
    p = np.stack([x + c(f) * .8 + lean[0] * (1 - t), y + c(s) * .5 + lean[1] * (1 - t) + .008 * k * math.sin(sd), z1 + (z0 - z1) * t], 1)
    return T.bar(name, p, X_, Y_, hw, hd, np.minimum(hw, hd), T.faces({0: (0, ps(fr)[0]), 1: (1, ps(rt)[0]), 2: (2, ps(bk)[0]), 3: (3, ps(lf)[0])}, (8, *ENDS[sd % 4])), vs, mat if hi else None, hi, lo=(15, 1, 3), re=(.006, .003), rnd=True, shape=wob(sd, .017, .0055), amp=.013, crack=.034, h=.0046)
def log(name, a, b, r, k, hi, mat, vs, n=1, sag=0., lo=(4, 1, 2), e=0, sd=0, r1=None, sq=1., h=.0050, amp=.009, t0=0., t1=1.):
    """一根細圓木 a→b：四面各用橫木圖的一根。n＝圖沿著長度來回幾次；sag＝中間垂多少；sq＝上下壓扁。"""
    a, b = np.array(a, float), np.array(b, float); t = np.linspace(0, 1, 9); d = (b - a) / np.linalg.norm(b - a); u = np.cross(d, Z_); u = np.array(X_) if np.linalg.norm(u) < .1 else u / np.linalg.norm(u); v = np.cross(u, d); rs = np.random.default_rng(sd + 50); q = r + ((r1 or r) - r) * t; q = q * (1 + .07 * np.interp(t, np.linspace(0, 1, 5), rs.uniform(-1, 1, 5))); p = a + (b - a) * t[:, None] - v * (sag * 4 * t * (1 - t))[:, None] + u * (.35 * r * np.interp(t, np.linspace(0, 1, 4), np.r_[0, rs.uniform(-1, 1, 2), 0]))[:, None]; K = [str((k + j) % 6) for j in range(4)]
    return T.bar(name, p, u, v, q, q * sq, np.minimum(q, q * sq), T.faces({j: (4 + j, rep(ps(K[j])[0], n, t0, t1, j % 2 == 1)) for j in range(4)}, (8, *ENDS[(e + sd) % 4])), vs, mat if hi else None, hi, lo=lo, re=(.005, .005), rnd=True, shape=wob(sd + 20, .006, .0025), amp=amp, crack=.022, h=h)
def beam(name, a, b, r, K, hi, mat, vs, n=2, lo=(5, 1, 3), sd=0):
    """粗的樑：用柱子的圖橫過來。"""
    a, b = np.array(a, float), np.array(b, float); t = np.linspace(0, 1, 9); d = (b - a) / np.linalg.norm(b - a); u = np.cross(d, Z_); u /= np.linalg.norm(u); v = np.cross(u, d); rs = np.random.default_rng(sd + 90); q = r * (1 + .05 * np.interp(t, np.linspace(0, 1, 5), rs.uniform(-1, 1, 5))); p = a + (b - a) * t[:, None]; return T.bar(name, p, u, v, q, q, q, T.faces({j: (j, rep(ps(K[j])[0], n, 0, .80, j % 2 == 1)) for j in range(4)}, (8, *ENDS[sd % 4])), vs, mat if hi else None, hi, lo=lo, re=(.008, .008), rnd=True, shape=wob(sd + 40, .008, .003), amp=.011, crack=.026, h=.0056)


# ---------- 草料槽、墊石 ----------
TF_ = {'L': (72, 1504, 70, 312), 'R': (52, 1392, 587, 824)}; TB_ = {'L': (38, 1318, 64, 352), 'R': (14, 1288, 572, 862)}      # 槽身在圖上的 (左, 右, 上, 下)
def slab(name, a, b, hh, hd, fr, bk, hi, mat, vs, up=Z_, lo=(1, 1, 1), sd=0, e=0, rc=.007, h=.0050):
    """一整面槽板 a→b（中線）：正面、背面各一張圖；上下邊是老木頭。fr、bk＝(圖槽, 左, 右, 上, 下)。"""
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.linalg.norm(b - a); up = np.array(up, float); n = np.cross(d, up)
    R = lambda q: (q[0], lambda t, u: np.stack([q[1] + (q[2] - q[1]) * t, (q[3] + q[4]) / 2 - (q[4] - q[3]) / 2 * .975 * u], -1)); S = lambda k: (lambda t, u: ps(k)[0](t, u * .5)); f2 = R(bk); F_ = {2: R(fr), 0: (f2[0], lambda t, u: f2[1](t, -u)), 1: (7, S('1')), 3: (8, S('4'))}
    return T.bar(name, np.linspace(a, b, 5), up, n, hh, hd, rc, T.faces(F_, (6, *ENDS[e])), vs, mat if hi else None, hi, lo=lo, re=(.004, .004), shape=wob(sd + 60, .004, .0012), amp=.008, crack=.024, h=h)
def leg(name, a, b, w, d, k, hi, mat, vs, sd=0):
    """短木腳：四面用側面圖那根立木和槽腳。"""
    st = (4, T.rect(292, 120, 426, 976)); s2 = (5, T.rect(426, 120, 292, 976)); f = {0: (0, T.rect(112, 330, 178, 466)), 1: (1, T.rect(798, 330, 858, 466)), 2: (2, T.rect(96, 372, 174, 498)), 3: (3, T.rect(1142, 372, 1222, 498))}; f = {0: st, 1: s2, 2: (0, f[0][1]), 3: (2, f[2][1])} if k else f
    return T.bar(name, np.linspace(np.array(a, float), np.array(b, float), 4), X_, Y_, w, d, .009, T.faces(f, (6, *ENDS[sd % 4])), vs, mat if hi else None, hi, lo=(1, 1, 1), re=(.004, .004), shape=wob(sd + 70, .004, .0012), amp=.007, crack=.02, h=.0045)
SPF = [(66, 716, 196, 334), (822, 1478, 202, 338), (66, 716, 738, 862), (816, 1474, 738, 866)]; SPC = [(368, 507, 312, 300), (1156, 507, 312, 300)]
def pad(name, k, c, hw, hd, H, hi, mat, vs, sd=0):
    """墊柱腳的扁石頭。"""
    f = {j: (j, (lambda q: (lambda t, u: np.stack([(q[0] + q[1]) / 2 + (q[1] - q[0]) / 2 * .96 * u, q[3] + (q[2] - q[3]) * t], -1)))(SPF[(j + k) % 4])) for j in range(4)}; cx, cy, rx, ry = SPC[k % 2]
    return T.bar(name, np.array([(c[0], c[1], z) for z in np.linspace(0, H, 5)]), X_, Y_, np.array((1.02, 1.03, 1.02, .98, .92)) * hw, np.array((1.02, 1.03, 1.02, .98, .92)) * hd, .085, T.faces(f, (4 + k % 2, cx, cy, rx, ry)), vs, mat if hi else None, hi, lo=(2, 2, 2), re=(.004, .030), shape=lambda P, N: .022 * T.vn(P, .16, sd + 5) + .008 * T.vn(P, .05, sd + 6), amp=.016, crack=.03, h=.0050)


# ---------- 茅草：照圖的輪廓剪 ----------
def grown(k, iters=4000):
    """只留最大的一整片，不連著的碎草丟掉。"""
    lab = np.zeros(k.shape, bool); ys, xs = np.nonzero(k); i = np.argmin(np.abs(xs - np.median(xs)) + np.abs(ys - np.median(ys))); lab[ys[i], xs[i]] = True
    for _ in range(iters):
        n = lab.copy(); n[1:] |= lab[:-1]; n[:-1] |= lab[1:]; n[:, 1:] |= lab[:, :-1]; n[:, :-1] |= lab[:, 1:]; n &= k
        if (n == lab).all(): break
        lab = n
    return lab
_M = {}
def mask(n, x0, x1, y0, y1, thin=1):
    """圖上一塊的草的範圍；thin＝比這更細的單根草先不算輪廓（低模不可能一根一根做）。"""
    K = (n, x0, x1, y0, y1, thin)
    if K not in _M: a = pic(n)[0][y0:y1, x0:x1]; k = (a.min(2) < .86) | (a.max(2) - a.min(2) > .13); k = box(k.astype(F), thin, 1) > .5 if thin else k; _M[K] = grown(k)
    return _M[K]
def cdt(m, tol, cell=0, seed=2, rows=()):
    """遮罩 → 三角形：點（像素）、面。cell＝裡面多加的格點間距；rows＝額外切開的橫線（要沿著彎的地方）。"""
    P, E = [], []
    for L in I.loops_(m):
        a = abs(np.sum(L[:, 0] * np.roll(L[:, 1], -1) - np.roll(L[:, 0], -1) * L[:, 1])) / 2
        if a < 160: continue
        s = I.rdp_(L, tol); n = len(P); s = [tuple(q) for q in s]; out = []
        for p, q in zip(s, s[1:] + s[:1]):                                                 # 長邊在 rows 的高度多切一點，彎的時候才順
            out.append(p); c = [(p[0] + (q[0] - p[0]) * (r - p[1]) / (q[1] - p[1]), r) for r in rows if min(p[1], q[1]) + 8 < r < max(p[1], q[1]) - 8]; out += sorted(c, key=lambda w: abs(w[1] - p[1]))
        P += out; E += [(n + i, n + (i + 1) % len(out)) for i in range(len(out))]
    h, w = m.shape
    if cell:
        far = box((~m).astype(F), max(3, cell // 3), 1) < .002; rs = np.random.default_rng(seed)
        for i, x in enumerate(np.arange(cell // 2, w, cell)):
            for y in np.arange(cell // 2, h, cell): q = (x + rs.uniform(-.15, .15) * cell, y + (i % 2) * cell / 2 + rs.uniform(-.15, .15) * cell); P += [q] if q[0] < w and q[1] < h and far[int(q[1]), int(q[0])] else []
        for r in rows:                                                                       # 彎的地方：裡面也沿著橫線排點，三角形才不會跨過彎角
            for x in np.arange(cell * .4, w, cell * .8): q = (x + rs.uniform(-.2, .2) * cell, float(r)); P += [q] if 0 <= r < h and q[0] < w and far[int(q[1]), int(q[0])] else []
    vc, _, fs, *_ = delaunay_2d_cdt([V(p) for p in P], E, [], 0, 1e-6); vc = np.array([tuple(c) for c in vc]); c = np.array([vc[list(f)].mean(0) for f in fs]).astype(int); fs = [list(f) for f, (x, y) in zip(fs, c) if m[min(max(y, 0), h - 1), min(max(x, 0), w - 1)]]; cr = lambda f: (vc[f[1]] - vc[f[0]])[0] * (vc[f[2]] - vc[f[0]])[1] - (vc[f[1]] - vc[f[0]])[1] * (vc[f[2]] - vc[f[0]])[0]; return vc, [f if cr(f) < 0 else f[::-1] for f in fs]
LOOK = False                                                                                 # 試拍：茅草直接用低模＋原圖（跟成品的輪廓一樣，也省記憶體）
def prev(o, mat, a, b, c, d):
    """試拍用：攤平座標（公尺）→ 圖上的位置，貼上原圖。"""
    me = o.data; q = np.empty(len(me.loops) * 2, F); me.uv_layers['NUV'].data.foreach_get('uv', q); q = q.reshape(-1, 2) * (a, c) + (b, d); me.uv_layers.new(name='SUV').data.foreach_set('uv', q.astype(F).ravel()); me.materials.clear(); me.materials.append(mat); return o
def sheet(name, n, win, to3, S, hi, mat, tol=9., cell=90, h=2.3, dn=1., rows=(), amp=1., out=(0, -1, 0)):
    """一整片茅草。win＝圖上 (左, 右, 上, 下)；to3(px, py)→位置；S＝圖上幾個像素＝一公尺（攤平用）。高模比輪廓大一圈，低模的邊才烘得到。"""
    x0, x1, y0, y1 = win; m = mask(n, x0, x1, y0, y1); hh, w = pic(n)[0].shape[:2]
    if hi and LOOK: return prev(sheet(name, n, win, to3, S, False, None, tol, cell, h, dn, rows), mat, S / w, x0 / w, S / hh, 1 - y0 / hh)
    if hi:
        x, y = np.arange(x0, x1 - 1, h), np.arange(y0, y1 - 1, h)[::-1]; X, Y = np.meshgrid(x, y, indexing='ij'); g = box(m.astype(F), 6, 1)[np.clip(Y.astype(int) - y0, 0, y1 - y0 - 1), np.clip(X.astype(int) - x0, 0, x1 - x0 - 1)] > .02; P = to3(X, Y); du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1); N = np.cross(du, dv); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-12; P = P + N * (bil(I.height(n), Y, X) * amp)[..., None]; return I.patch(name, P, g, np.stack([X / w, 1 - Y / hh], -1), None, mat)
    vc, fs = cdt(m, tol, cell, rows=rows); P = to3(vc[:, 0] + x0, vc[:, 1] + y0); return flat(name, P, fs, vc / S * (1, -1), dn)
def flat(name, P, fs, uv, dn=1.):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(q) for q in np.asarray(P, float)], [], fs); me.polygons.foreach_set('use_smooth', [True] * len(fs)); me.uv_layers.new(name='NUV').data.foreach_set('uv', np.array([uv[v] for f in fs for v in f], F).ravel()); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); import bmesh; b = bmesh.new(); b.from_mesh(me); bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS'); b.to_mesh(me); b.free(); return I.flag(o, dn)
def curve(P):
    """一條折線 (y, z) → 給弧長、回傳位置；頭尾照最後的方向延長。"""
    P = np.array(P, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; d = np.linspace(0, s[-1], 80); q = np.stack([np.interp(d, s, P[:, i]) for i in (0, 1)], 1)
    for _ in range(6): q[1:-1] = q[1:-1] * .5 + (q[:-2] + q[2:]) * .25
    e = (q[-1] - q[-3]) / np.linalg.norm(q[-1] - q[-3]); L = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; return lambda t: tuple(np.interp(t, L, q[:, i]) + np.maximum(0, t - L[-1]) * e[i] for i in (0, 1))
FP = curve([(-1.585, 2.590), (-1.680, 2.618), (-1.792, 2.578), (-1.862, 2.455), (-1.892, 2.310), (-1.888, 2.160), (-1.868, 2.030), (-1.840, 1.900)])      # 前簷：從屋面往前翻下來
BP = curve([(1.44, float(zt(1.44)) + .012), (1.60, float(zt(1.60)) + .010), (1.715, float(zt(1.715)) - .025), (1.790, 1.690), (1.830, 1.580), (1.845, 1.450)])      # 後簷
def front3(left):
    """正面圖 → 前簷。"""
    def f(px, py): X, Y = (50 if left else 742) + np.asarray(px, float) * 744 / 1536, 8 + np.asarray(py, float) * 496 / 1024; x = (X - 767.5) / 352.5 * KX; y, z = FP(np.maximum(0, (Y - 24) / 352.5 * .92)); e = np.maximum(0, np.abs(x) - 1.72); return np.stack([x - np.sign(x) * .25 * e ** 1.5, y + .42 * e ** 1.35, z], -1)
    return f
def back3(left):
    """背面圖 → 後簷（只用最下面一段）；背面圖左右相反。"""
    def f(px, py): X, Y = (12 if left else 756) + np.asarray(px, float) * 768 / 1536, 8 + np.asarray(py, float) * 512 / 1024; x = (767 - X) / 356 * 1.087; y, z = BP(np.maximum(0, (Y - 205) / 356 * 1.30)); e = np.maximum(0, np.abs(x) - 1.75); return np.stack([x - np.sign(x) * .25 * e ** 1.5, y - .42 * e ** 1.35, z], -1)
    return f
def gable3(px, py):
    """側面圖 → 右邊的草邊：從屋面往外、往下垂。"""
    X, Y = 236 + np.asarray(px, float) * 1070 / 1536, 4 + np.asarray(py, float) * 516 / 741; y = YF + (X - 410) * KY; d = (Y - (25 + (X - 275) * .309)) / 356; e = np.maximum(0, -1.62 - y); g = np.maximum(0, y - 1.60); return fit(np.stack([1.905 + .62 * np.maximum(d, -.03) ** 1. * (1 - .35 * np.clip(d, 0, 1)) - .55 * e ** 1.3 - .4 * g ** 1.3, y, zt(np.maximum(y, -1.70)) + .034 - d * .96], -1))
TCX = {1: [(8, 78), (88, 158), (163, 233), (245, 318), (324, 392), (402, 472), (476, 550), (556, 630)], 2: [(6, 78), (84, 160), (160, 234), (236, 304), (314, 388), (390, 466), (466, 538), (538, 622)]}; TCS = 1536 / 630.
def clump(k, hi, mat, tol=4., thin=1, S=900., h=3.0, len_=440):
    """一束茅草，攤平：原點在上端中間，往 −Z 垂、正面朝 −Y。"""
    n, i = ('TC1', k) if k < 8 else ('TC2', k - 8); a, b = (int(q * TCS) for q in TCX[int(n[2])][i]); a, b = max(0, a), min(1535, b); m = mask(n, a, b, 0, 1023, thin).copy(); top = np.nonzero(m)[0].max() - len_; m[:top] = False; ys, xs = np.nonzero(m); cx = xs[ys < top + 60].mean(); hh, w = pic(n)[0].shape[:2]; to = lambda px, py: np.stack([(np.asarray(px, float) - a - cx) / S, np.zeros(np.shape(px)), -(np.asarray(py, float) - top) / S], -1)
    if hi and LOOK: return prev(clump(k, False, None, tol, thin, S, h, len_), mat, S / w, a / w, S / hh, 1.)
    if hi: x, y = np.arange(a, b, h), np.arange(top, ys.max() + 4, h)[::-1]; X, Y = np.meshgrid(x, y, indexing='ij'); g = box(m.astype(F), 6, 1)[np.clip(Y.astype(int), 0, 1022), np.clip(X.astype(int) - a, 0, b - a - 1)] > .02; P = to(X, Y); P[..., 1] -= bil(box(I.height(n), 2, 1), Y, X) * .42; return I.patch(f'Clump{k:02d}', P, g, np.stack([X / w, 1 - Y / hh], -1), None, mat)
    L = ys.max() - top; vc, fs = cdt(m, tol, 0, rows=[top + L * q for q in (.30, .58)]); return flat(f'Clump{k:02d}', to(vc[:, 0] + a, vc[:, 1]), fs, np.stack([vc[:, 0] / S, -vc[:, 1] / S], 1))
def golden(k):
    """這一束草偏黃的程度（舊的偏灰、新的偏黃）。"""
    n, i = ('TC1', k) if k < 8 else ('TC2', k - 8); a, b = (int(q * TCS) for q in TCX[int(n[2])][i]); a, b = max(0, a), min(1535, b); m = mask(n, a, b, 0, 1023, 1); q = pic(n)[0][:m.shape[0], a:a + m.shape[1]][m]; return float(np.median((q[:, 0] - q[:, 2]) / np.maximum(q[:, 0], .02)))
def fit(P):
    """最外圈的草收在工作包的格子裡（5 × 4 公尺）：越靠外壓得越緊。"""
    P = np.array(P, float); q = lambda v, a, b: np.where(v > a, a + (b - a) * np.tanh((v - a) / (b - a)), v); P[..., 0] = np.sign(P[..., 0]) * q(np.abs(P[..., 0]), 2.26, 2.47); P[..., 1] = q(P[..., 1], 1.76, 1.965); P[..., 1] = -q(-P[..., 1], 1.80, 1.985); return P
def fan(ang, dy, left, out=0., lod=9):
    """側邊的草再疊一層：繞著屋面的邊轉 ang 度（＋＝往外翹）、前後錯開 dy。"""
    z_ = lambda y: zt(np.maximum(y, -1.70)) + .034
    def f(X): x, y, z = X.T; a = math.radians(ang) * (.12 + .88 * sm(y, -1.60, -1.05)); c, q = np.cos(a), np.sin(a); dx, dz = x - 1.905, z - z_(y); return fit(np.stack([(-1 if left else 1) * (1.905 + out + dx * c - dz * q), y + dy, z_(y + dy) + dx * q + dz * c], 1))
    f.mirror = left; f.lod = lod; return f
def curt(left, front, k=.62, lean=.32, out=0., lod=9):
    """後簷那片草簷搬到側邊當下層：外側的一頭對齊屋角，往下垂、草尖往後斜。"""
    ts = np.linspace(0, 1.3, 520); tb = np.stack(BP(ts), 1)
    def f(X):
        s_ = np.abs(X[:, 0]); e = np.maximum(0, s_ - 1.75); y = X[:, 1] + .42 * e ** 1.35; t = np.array([ts[np.argmin((tb[:, 0] - a) ** 2 + (tb[:, 1] - b) ** 2)] for a, b in zip(y, X[:, 2])]) * k; Y = (.36 - s_ if front else -.42 + s_) + lean * t; return fit(np.stack([(-1 if left else 1) * (1.878 + out + .13 * (1 - np.exp(-t / .12)) + .10 * t), Y, zt(np.maximum(Y, -1.70)) + .020 - t], 1))
    f.mirror = False; f.lod = lod; return f
def edge(C_, t, back=False):
    """簷口曲線上一點：位置、往下的方向、朝外的方向（y, z）。"""
    p, q = (np.array([float(v) for v in C_(t + d)]) for d in (0, .02)); T_ = (q - p) / np.linalg.norm(q - p); return p, T_, np.array((-T_[1], T_[0])) if back else np.array((T_[1], -T_[0]))
def hang(P, D0, D1, W, sx=1., sl=1., L=.46, lod=9):
    """把攤平的草束彎到位：從 P 開始朝 D0，到尾端朝 D1；W＝寬的方向。"""
    P, D0, D1, W = (np.array(q, float) for q in (P, D0, D1, W)); D0, D1, W = (q / np.linalg.norm(q) for q in (D0, D1, W)); L = L * sl
    def f(X):
        v = -X[:, 2:3] * sl; q = np.clip(v / L, 0, 1.4); T_ = D0 + (D1 - D0) * q; C = P + D0 * v + (D1 - D0) * v * q / 2; T_ = T_ / np.linalg.norm(T_, axis=1, keepdims=True); N = np.cross(np.broadcast_to(W, T_.shape), T_); return fit(C + W * X[:, :1] * sx + N * -X[:, 1:2])      # 正面朝 W×T
    f.lod = lod; f.mirror = sx < 0; return f


# ---------- 屋面、底面、地面、乾草：平的一塊 ----------
def slope(u, v): c = 1 / math.hypot(1, SL); return np.stack([u, -1.62 + v * c, zt(-1.62 + v * c)], -1)
SINK = .026
def sunk(v): return SINK * (1 - sm(v, .03, .18))
def top(name, n, x0, x1, v0, bx, hi, mat, h=.0030, tri=420, S=780., dn=1.):
    """屋面的一塊草：x0→x1（右邊），從離屋脊 v0 公尺往下坡鋪；圖是 S 像素一公尺。最前緣壓低一點塞進前簷底下，才不會戳穿前簷（後面幾段用 rise() 補回來）。"""
    if hi and LOOK: hh, w = pic(n)[0].shape[:2]; k = (bx[1] - bx[0]) / (x1 - x0); return prev(top(name, n, x0, x1, v0, bx, False, None, tri=tri, S=S), mat, k / w, (bx[0] - x0 * k) / w, S / hh, 1 - (bx[2] - v0 * S) / hh)
    lv = (bx[3] - bx[2]) / S; h = h if hi else .035; nu, nv = math.ceil((x1 - x0) / h) + 1, math.ceil(lv / h) + 1; U, W = np.meshgrid(np.linspace(x0, x1, nu), np.linspace(v0 + lv, v0, nv), indexing='ij'); px, py = bx[0] + (U - x0) / (x1 - x0) * (bx[1] - bx[0]), bx[2] + (W - v0) * S; H = I.height(n); D = bil(H if hi else box(H, 9, 2), py, px); P = slope(U, W) + np.array((0, SL, 1.)) / math.hypot(1, SL) * D[..., None]; P[..., 2] -= sunk(W); hh, w = pic(n)[0].shape[:2]
    o = I.patch(name, P, None, np.stack([px / w, 1 - py / hh], -1) if hi else None, None if hi else np.stack([U, -W], -1), mat)
    if not hi: I.thin(o, tri); replan(o, lambda c: np.stack([c[:, 0], -(c[:, 1] + 1.62) * math.hypot(1, SL)], 1)); I.flag(o, dn)
    o.data.flip_normals(); return o                                                        # 格子是由下坡往上坡排的，要翻成朝天
def rise(m):
    """屋面第二、三段的位置：矩陣 m，並把最前緣壓低的那一點補回來。"""
    m = np.array(m, float)
    def f(X): v = (X[:, 1] + 1.62) * math.hypot(1, SL); return (X + np.stack([0 * v, 0 * v, sunk(v)], 1)) @ m[:3, :3].T + m[:3, 3]
    f.mirror = bool(np.linalg.det(m[:3, :3]) < 0); return f
def replan(o, f):
    """減面以後，攤平的座標照位置重算（減面會把它弄歪）。"""
    me = o.data; me.materials.clear(); c = np.empty(len(me.vertices) * 3, F); me.vertices.foreach_get('co', c); l = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', l); me.uv_layers['NUV'].data.foreach_set('uv', f(c.reshape(-1, 3))[l].astype(F).ravel())
GX, GY0, GY1 = 2.16, -1.80, 1.62
def ground_pic(ov=300):
    """左右兩張地面圖融成一張（GA.png）：重疊的地方先調成一樣的色調，再讓亮的草壓在泥上面，不留直線接縫。參考圖整片都是乾草：後半密的草轉過來鋪滿前半，靠外緣才越來越薄、露出泥。"""
    f = os.path.join(HI, 'GA.png')
    if os.path.exists(f): return
    a, b = pic('GL')[0], pic('GR')[0]; h, w = a.shape[:2]; m = 60; A, B = a[:, w - ov:], b[:, :ov]; la, lb = (np.stack([box(q[..., c], 90, 2).mean(1) for c in range(3)], -1)[:, None] for q in (A, B)); t = np.linspace(1, 0, w)[None, :, None] ** 1.5; k = np.sqrt(lb / la); a = a * (1 + (k - 1) * t[:, ::-1]); b = b * (1 + (1 / k - 1) * t); A, B = a[:, w - ov:], b[:, :ov]; x = np.linspace(0, 1, ov)[None]; y = np.arange(h)[:, None] * 1.; n = T.vn(np.stack([np.broadcast_to(x * ov, (h, ov)), np.broadcast_to(y, (h, ov)), 0 * x * y], -1) / 100., .9, 5); r = np.clip((x - .5) * 2.2 + .5 + n * .5, 0, 1); ha, hb = (np.clip(q @ LW - box(q @ LW, 6, 1) + .8 * (q[..., 0] - q[..., 2]), -.2, .6) for q in (A, B)); g = sm(r - .5 + (hb - ha) * .55 * (1 - np.abs(2 * r - 1)), -.018, .018)[..., None]; o = np.concatenate([a[:, :w - ov], A * (1 - g) + B * g, b[:, ov:]], 1).astype(F)
    L = o @ LW; o = o * np.clip(np.median(L[:len(L) // 3]) / (box(L, 90, 3) + .01), .78, 1.30)[..., None] ** .9                  # 大片明暗調平，轉過來鋪的時候才不會一格一格
    H_, W_ = o.shape[:2]; n_ = int(.34 * H_); D = o[int(.015 * H_):int(.015 * H_) + n_]; y, x = np.mgrid[0:H_, 0:W_].astype(F); q_ = np.stack([x, y, 0 * x], -1); n1, n2 = T.vn(q_ / 60., .9, 8), T.vn(q_ / 330., .9, 4); lay = o.copy()
    for S_, y0 in ((D[::-1, ::-1], int(.325 * H_)), (D[::-1], int(.610 * H_))):
        y1 = min(H_, y0 + n_); q = S_[:y1 - y0]; p = lay[y0:y1]; r = np.clip((y[y0:y1] - y0 - .028 * H_ * (1.1 + n1[y0:y1] * .6 + n2[y0:y1] * .5)) / (.012 * H_) + .5, 0, 1) * (y[y0:y1] > y0 + 2); hp, hq = (np.clip(v @ LW - box(v @ LW, 6, 1) + .8 * (v[..., 0] - v[..., 2]), -.2, .6) for v in (p, q)); g = sm(r - .5 + (hq - hp) * .55 * (1 - np.abs(2 * r - 1)), -.03, .03)[..., None]; lay[y0:y1] = p * (1 - g) + q * g
    c = 1.02 - 1.0 * sm(y / H_ + .030 * n1 + .020 * n2, .85, .955) - .42 * sm(n2, .30, .75) * sm(y / H_, .42, .60); L = lay @ LW; lo, hi = np.percentile(L[:n_], (10, 90)); k = sm(np.clip((L - lo) / (hi - lo), 0, 1) + 2 * (c - .5), .30, .70)[..., None]; PP.write((o * (1 - k) + lay * k).astype(F), f)
def ground_z(X, Y, D):
    """地面的高低和邊界：外圈慢慢低到貼地，邊是不規則的。回傳 (高, 離邊多遠)。"""
    P = np.stack([X, Y, 0 * X], -1); r = .28 * T.vn(P, .46, 7) + .13 * T.vn(P, .15, 8) + .05 * T.vn(P, .055, 3); d = np.minimum(np.minimum(GX - np.abs(X), Y - GY0), GY1 - Y) - .19 + r; return np.maximum(.0012, (.032 + .015 * T.vn(P, .5, 9) + D) * sm(d, 0, .34) + .0012), d
def ground(hi, mat, h=.0062):
    """整塊地面：鋪滿的乾草，外緣露泥。"""
    if hi and LOOK: return prev(ground(False, None), mat, 1 / (2 * GX), .5, 1 / (GY1 - GY0), 1 - GY1 / (GY1 - GY0))
    n = 'GA'; H = I.height(n); hh, w = H.shape; px, py = lambda X: (X + GX) / (2 * GX) * (w - 1), lambda Y: (GY1 - Y) / (GY1 - GY0) * (hh - 1)
    if hi:
        X, Y = np.meshgrid(np.linspace(-GX, GX, round(2 * GX / h) + 1), np.linspace(GY0, GY1, round((GY1 - GY0) / h) + 1), indexing='ij'); Z, d = ground_z(X, Y, bil(H, py(Y), px(X))); return I.patch('Ground', np.stack([X, Y, Z], -1), d > -.012, np.stack([px(X) / w, 1 - py(Y) / hh], -1), None, mat)
    q = .010; X, Y = np.meshgrid(np.arange(-GX, GX, q) + q / 2, np.arange(GY1, GY0, -q) - q / 2); m = ground_z(X, Y, 0 * X)[1] > 0; vc, fs = cdt(m, 1.5, 15); x, y = vc[:, 0] * q - GX, GY1 - vc[:, 1] * q; Z, _ = ground_z(x[None], y[None], bil(box(H, 14, 2), py(y), px(x))[None]); return flat('Ground', np.stack([x, y, Z[0]], 1), fs, np.stack([x, y], 1))
TX0, TX1, TY0, TY1, TZ0, TZ1 = .095, 1.735, .800, 1.255, .290, .655                              # 草料槽：右半的左右、前後、上下
def heap_z(k, X, Y):
    """乾草堆的高度（不含草的細凹凸）和離槽邊多遠的權重。X＝離中線多遠（左右兩堆都是正的）。"""
    a, b, c, d = TX0 + .02, TX1 - .02, TY0 + .012, TY1 - .012; u, v = (X - a) / (b - a), (Y - c) / (d - c); e = sm(np.minimum(u, 1 - u) * (b - a), -.01, .17) * sm(np.minimum(v, 1 - v) * (d - c), -.03, .11); q = [(.24, .52, .115), (.62, .46, .135), (.86, .55, .085)] if k else [(.18, .5, .10), (.45, .55, .12), (.78, .46, .14)]; B = sum(w * np.exp(-((u - i) / .17) ** 2 - ((v - j) / .42) ** 2) for i, j, w in q)
    return TZ1 - .050 + e * (.118 + B * .92 + .024 * T.vn(np.stack([X * (1 if k else -1), Y, 0 * X], -1), .16, 11 + k)), e
def heap(k, hi, mat, h=.0040, tri=520):
    """槽裡堆起來的乾草：兩三個圓丘，邊上低到槽口下面一點。"""
    sg = 1 if k else -1; h = h if hi else .032; a, b, c, d = TX0 + .02, TX1 - .02, TY0 + .012, TY1 - .012; X, Y = np.meshgrid(np.linspace(a, b, math.ceil((b - a) / h) + 1), np.linspace(c, d, math.ceil((d - c) / h) + 1), indexing='ij'); Z0, e = heap_z(k, X, Y); P = np.stack([X * sg, Y, 0 * X], -1); rf = lambda v, a_, b_: a_ + (b_ - a_) * np.abs(((v - a_) / (b_ - a_) + 1) % 2 - 1); px, py = rf(30 + X * 1240, 12, 1524), rf(20 + (Y - c) * 1240 + (450 if k else 0), 12, 1012); H = I.height('HY'); D = bil(box(H, 2, 1) if hi else box(H, 12, 2), py, px); P[..., 2] = Z0 + D * (.3 + .7 * e)
    if sg < 0: P = P[::-1]; px, py, X, Y = (q_[::-1] for q_ in (px, py, X, Y))
    o = I.patch(('HeapL', 'HeapR')[k], P, None, np.stack([px / 1536, 1 - py / 1024], -1) if hi else None, None if hi else np.stack([X * sg, Y], -1), mat)
    if not hi: I.thin(o, tri); replan(o, lambda c_: c_[:, :2]); I.flag(o)
    return o
SW = [(236, 250), (352, 366), (1012, 1026), (1376, 1390)]                                     # 散草：TC1 圖上直的一小條
def straw(k, hi, mat, L=.24, w=.0024):
    """一根散草：扁的小稜，沿 +X 躺著。"""
    x0, x1 = SW[k]; t = np.linspace(0, 1, 40 if hi else 3); c = np.linspace(-1, 1, 5 if hi else 3); A, B = np.meshgrid(t, c, indexing='ij'); q = w * (1 - .55 * A ** 3); P = np.stack([A * L, B * q, .0022 * (1 - np.abs(B)) + .006 * np.sin(A * PI)], -1); px, py = (x0 + x1) / 2 + B * (x1 - x0) / 2, 240 + 400 * A; o = I.patch(f'Straw{k}', P, None, np.stack([px / 1536, 1 - py / 1024], -1) if hi else None, None if hi else np.stack([A * L, B * w * 1.4], -1), mat); return o if hi else I.flag(o)


# ---------- 竹竿 ----------
BM = [(127, 305, 125, 895), (494, 677, 127, 898), (863, 1046, 127, 898), (1234, 1413, 124, 898)]      # BB.png 四根老竹竿，各取一整節
def bamboo_slot(): v = PP.View(os.path.join(HI, 'BB.png'), (1, 0, 0, 0), (0, 1, 0, 0), clean=True); v.cf = ('f0', lambda P: P); return [v]
def culm(k, hi, vs, mat):
    """一節竹子：原點在一端，往 +Z 伸 .52 公尺、半徑 .033；兩頭有節。"""
    x0, x1, y0, y1 = BM[k]; t = np.array((0, .014, .035, .07, .5, .93, .965, .986, 1)); w = .033 * np.array((1.07, 1.10, 1.02, .97, .96, .97, 1.02, 1.10, 1.07)); return T.bar(f'Culm{k}', np.stack([t * 0, t * 0, t * .52], 1), X_, Y_, w, w, w, T.stick(0, T.rect(x0 + 6, y1, x1 - 6, y0)), vs, mat if hi else None, hi, lo=(3, 1, 2), re=(.0015, .0015), rnd=True, amp=.0022, crack=.006, h=.0040, ts=[.022, .498])
def hole(hi, vs, mat, R=.0335):
    """竹竿的斷口：一圈竹肉、中間是深褐的洞（權重給一點點，不能是純黑：純黑會被當成沒烘到，補成竹肉色）。原點在圓心，朝 −Y；洞只凹 5 公釐，整圈放在竹竿端面前面（再深會被端面擋住）。"""
    r = np.array((.001, .30, .60, .62, .66, .82, .93, .96, 1.04)) if hi else np.array((.001, .62, .66, .96, 1.04)); y = np.array((.0052, .0052, .0050, .0035, .0006, -.0006, .0000, .0010, .0085)) if hi else np.array((.0050, .0050, 0., .0004, .0085)); a = np.linspace(0, 2 * PI, (41 if hi else 13))[:-1]; P = np.stack([R * r[:, None] * np.cos(a), np.broadcast_to(y[:, None], (len(r), len(a))), R * r[:, None] * np.sin(a)], -1); X = P.reshape(-1, 3); Q = T.quads(len(r), len(a), False, True)[:, ::-1]; g = np.repeat(np.where(r > .63, 1., 4e-6), len(a)); px = np.stack([np.tile(1300 + 45 * np.cos(a), len(r)), np.repeat(560 + 45 * r, len(a))], 1)
    me = bpy.data.meshes.new('Hole'); me.from_pydata([tuple(q) for q in X], [], [tuple(int(v) for v in q) for q in Q]); me.polygons.foreach_set('use_smooth', [True] * len(Q)); o = bpy.data.objects.new('Hole', me); bpy.context.scene.collection.objects.link(o)
    if hi: me.attributes.new('f0', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.c_[px, px[:, :1] * 0].astype(F).ravel()); me.attributes.new('w0', 'FLOAT', 'POINT').data.foreach_set('value', g.astype(F)); me.attributes.new('mo', 'FLOAT', 'POINT').data.foreach_set('value', (1 - g).astype(F)); me.materials.append(mat); return o
    me.uv_layers.new(name='NUV').data.foreach_set('uv', np.array([(X[v][0], X[v][2]) for q in Q for v in q], F).ravel()); return I.flag(o)


def muddy(N, L, c, h, M):
    """柱腳被泥水泡黑：越靠地面越暗，邊界高高低低。"""
    from qy_common import K
    P = N.new('ShaderNodeNewGeometry').outputs['Position']; z = N.new('ShaderNodeSeparateXYZ'); L.new(P, z.inputs[0]); t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 7.; t.inputs['Detail'].default_value = 4.; L.new(P, t.inputs['Vector']); f = M('DIVIDE', M('SUBTRACT', M('ADD', .22, M('MULTIPLY', t.outputs['Fac'], .42)), z.outputs[2]), .22); f = M('MINIMUM', M('MAXIMUM', f, 0.), 1.); v = N.new('ShaderNodeCombineXYZ'); [L.new(M('SUBTRACT', 1., M('MULTIPLY', f, k)), v.inputs[i]) for i, k in enumerate((.60, .63, .64))]; m = N.new('ShaderNodeVectorMath'); m.operation = 'MULTIPLY'; L.new(c, m.inputs[0]); L.new(v.outputs[0], m.inputs[1]); return m.outputs[0], h
