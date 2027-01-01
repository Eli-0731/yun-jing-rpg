"""jar_photo.py：GD33 酒罈堆 v002 的形體和材質。
罈子：罈身是一圈一圈轉出來的，輪廓從放大重畫的參考圖（art/references/GD33/hi/*.png）量；顏色把正、右、背、左四張圖攤平，接成一整圈（wrap()），接縫走兩張圖最像的地方，釉線的高低先對齊。
釉比露胎厚一點、直棱、崩掉的小點都照同一張圖推出高低，顏色跟起伏才對得上。
單位公尺；正面 −Y；x、z 用正面全景（front.png）換算：686 像素一公尺。不需要 bpy 的部分可以單獨跑：python jar_photo.py strips（產生攤平的長條圖）。"""
import functools, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(HERE, 'kit')) if p not in sys.path]
import photo_proj as PP
F = np.float32; sm = PP.sm; box = PP.box; PI = math.pi; LW = np.array((.3, .59, .11), F)
HI = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), 'art', 'references', 'GD33', 'hi'); CACHE = os.path.join(HERE, 'tex_src', 'proj')
SC = 686.; fx = lambda p: (np.asarray(p, float) - 770) / SC; fz = lambda p: (995 - np.asarray(p, float)) / SC

# ---------- 罈身的輪廓（高、半徑都除以最大半徑；從底量起，最後一點是罈頸） ----------
UP = [(1.2976, .981), (1.404, .952), (1.498, .900), (1.545, .865), (1.5916, .8226), (1.6385, .7707), (1.685, .707), (1.732, .617), (1.765, .520), (1.785, .420)]
PROF = {
    'L': [(0, .640), (.03, .668), (.115, .7225), (.22, .770), (.3246, .822), (.429, .859), (.534, .895), (.639, .927), (.743, .953), (.848, .979), (.953, .995), (1.0576, 1.), (1.162, .997)] + [(h + .012, r) for h, r in UP],
    'R': [(0, .622), (.03, .650), (.115, .705), (.2252, .764), (.332, .807), (.44, .850), (.547, .887), (.656, .9180), (.75, .944), (.843, .966), (.976, .986), (1.083, .998), (1.19, .998)] + UP,
    'T': [(0, .592), (.02, .606), (.078, .606), (.092, .598), (.105, .612), (.205, .686), (.308, .7476), (.412, .8046), (.515, .8595), (.619, .8997), (.722, .9335), (.826, .961), (.929, .980), (1.033, .995), (1.136, 1.), (1.24, .9968), (1.343, .982), (1.447, .948), (1.55, .889), (1.6536, .798), (1.706, .731), (1.757, .648), (1.81, .511), (1.845, .400)]}
RAD = {'L': .2784, 'R': .2719, 'T': .2733}


@functools.lru_cache(None)
def pic(n):
    """一張罈身圖：顏色、每一列的中心和半寬（從白底的輪廓量）。"""
    a = PP.read(os.path.join(HI, n + '.png')); k = PP.inside(a); k[:, :5] = k[:, -5:] = k[:5] = k[-5:] = False; h, w = k.shape; W, C = np.zeros(h), np.zeros(h)
    for y in range(h):
        r = np.nonzero(k[y])[0]
        if len(r) > 20: W[y], C[y] = (r[-1] - r[0]) / 2 + .5, (r[-1] + r[0]) / 2 + .5
    ok = W > 0; ys = np.arange(h); W, C = (box(np.interp(ys, ys[ok], q[ok])[:, None].astype(F), 3)[:, 0] for q in (W, C)); a = PP.fill(a, box((~k).astype(F), 3, 1) < .02); y0, y1 = ys[ok][0], ys[ok][-1]; e = int(np.argmax(np.where(ok, box(W[:, None].astype(F), 12)[:, 0], 0))); return a, W, C, y0, y1, e


AUTO = {'S': ('small', .0853, .93, .07, .478, 0.), 'P': ('bare', .0962, .97, .07, .0, .0), 'E1': ('emptyL', .1620, .935, .08, 0., 0.), 'E2': ('emptyR', .1610, .935, .08, 0., 0.)}
def measure(n, sv, kap, stop=0.):
    """直接從圖上的輪廓量側面線：(高, 半徑)，都除以最大半徑。kap＝圖是稍微從上往下看的，圓邊前面比兩側低多少（半徑的倍數）。stop＝罈頸收到多細就停。"""
    a, W, C, y0, y1, e = pic(n); R = W[e]; yb = y1 - kap * W[y1 - 8]; w0 = W[y0 + int(R * kap * 1.2)]; yt = y0 + kap * w0; y = np.arange(int(yb) - 1, int(yt) + 1, -1); r = W[y] / R; h = (yb - y) / R * sv
    if stop: k = int(np.argmax((r < .52) & (h > .6 * sv))); i = k + int(np.argmin(r[k:k + 40])); r, h = r[:i + 1], h[:i + 1]
    k = np.arange(0, len(h), max(1, len(h) // 60)); return np.stack([h[k] - h[0], r[k]], 1)


def bil(a, y, x):
    y, x = np.clip(y, 0, a.shape[0] - 1.01), np.clip(x, 0, a.shape[1] - 1.01); i, j = y.astype(int), x.astype(int); f, g = (y - i).astype(F), (x - j).astype(F)
    if a.ndim == 3: f, g = f[..., None], g[..., None]
    return (a[i, j] * (1 - f) + a[i + 1, j] * f) * (1 - g) + (a[i, j + 1] * (1 - f) + a[i + 1, j + 1] * f) * g


class Prof:
    """一個罈子的側面線：s＝沿著線的長度（底邊 0 → 罈頸 S），公尺。"""
    def __init__(s, pts, R, n=600):
        p = np.array(pts, float) * R; t = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; s.S = t[-1]; q = np.linspace(0, s.S, n); h, r = (np.interp(q, t, p[:, i]) for i in (0, 1)); g = lambda v: np.r_[v[:1], box(v[:, None].astype(F), 5)[1:-1, 0], v[-1:]]; s.q, s.h, s.r, s.R, s.H, s.lin = q, g(h), g(r), R, p[-1, 0], None
    def at(s, q): return np.interp(q, s.q, s.r), np.interp(q, s.q, s.h)
    def of_h(s, h): return np.interp(h, s.h, s.q)


@functools.lru_cache(None)
def body(j):
    if j in PROF: return Prof(PROF[j], RAD[j])
    n, R, sv, kap, stop, _ = AUTO[j]; p = measure(n, sv, kap, stop); P = Prof(p, R); P.lin = (n, sv, kap); return P


def bare(a):
    """露胎＝1、釉＝0：素胎帶黃（綠比藍多），釉偏紅（紅比綠多很多）、反光的地方偏藍；跟亮不亮無關。"""
    r = a[..., 0] + .05; return (sm(box((a[..., 1] - a[..., 2]) / r, 1, 1), .125, .155) * (1 - sm(box((a[..., 0] - a[..., 1]) / r, 1, 1), .300, .335))).astype(F)
def bx(a, ry, rx):
    """直向 ry、橫向 rx（繞一圈接起來）的模糊。"""
    for _ in range(2): p = np.pad(a, [(ry + 1, ry), (0, 0)] + [(0, 0)] * (a.ndim - 2), mode='edge'); c = np.cumsum(p, 0, dtype=np.float64); a = (c[2 * ry + 1:] - c[:-2 * ry - 1]) / (2 * ry + 1); p = np.pad(a, [(0, 0), (rx + 1, rx)] + [(0, 0)] * (a.ndim - 2), mode='wrap'); c = np.cumsum(p, 1, dtype=np.float64); a = ((c[:, 2 * rx + 1:] - c[:, :-2 * rx - 1]) / (2 * rx + 1)).astype(F)
    return a
TONE = {'glaze': (.300, .180, .148), 'bare': (.645, .500, .390)}; TONE_E = {'glaze': (.385, .288, .250), 'bare': (.760, .598, .458)}                              # 量正面全景：釉、露胎的中位色
def flat(a, m, k=(.90, .80), tone=TONE):
    """圖上自己的亮暗（肩膀的反光、兩側的暗邊）攤平，釉和露胎分開算，各自調到參考圖的中位色；一條一條的釉色留著。"""
    o = a * 0
    for w, ry, rx, e, c in ((1 - m, 26, 70, k[0], tone['glaze']), (m, 40, 80, k[1], tone['bare'])): q = (w > .8).astype(F); d = bx(q, ry, rx); d2 = bx(q, 130, 260); l = bx(a * q[..., None], ry, rx); l2 = bx(a * q[..., None], 130, 260); l = (l + l2 * .02) / (d + d2 * .02 + 1e-5)[..., None]; g = np.median(a[q > .5], 0); o += np.clip(a * np.clip(g / np.maximum(l, .02), .4, 2.2) ** e * (np.array(c, F) / g), 0, 1) * w[..., None]
    return o


AK = {'small': (.93, .07), 'bare': (.97, .095), 'emptyL': (.935, .08), 'emptyR': (.935, .08)}; KAP = {k: v[1] for k, v in AK.items()}
def lin(n, sv, kap, H):
    """量出來的罈子：高 → 圖上的列（直線），總高 H 對到圖的頂。"""
    a, W, C, y0, y1, e = pic(n); yb = y1 - kap * W[y1 - 8]; yt = y0 + kap * W[y0 + int(W[e] * kap * 1.2)]; return yb, H, max(yt, yb - H / sv * W[e])
def sector(n, P, th, mir=False):
    """把一張圖攤平：th＝每一直行離這張圖正中央幾度；回傳 (列 = 沿側面線, 行 = 角度) 的（顏色, 露胎）。"""
    a, W, C, y0, y1, e = pic(n); hq = P.h[int(np.argmax(P.r))]; w = W[y0:e] / W[e]; i0 = int(np.argmax(w > .44)); yn = float(np.interp(.5, w[i0:], np.arange(y0, e)[i0:])); hn = float(np.interp(.5, (P.r / P.R)[::-1][:260], P.h[::-1][:260])); s = np.sin(np.radians(-th if mir else th)); y = np.interp(P.h, [0, hq, hn, P.H], [y1 - 3, e, yn, yn - (P.H - hn) / hn * (y1 - yn) * .8]) if P.lin is None else np.interp(P.h / P.R, *(lambda m: (np.r_[0, m[1]], np.r_[m[0], m[2]]))(lin(n, *AK[n], P.H / P.R))); ys = np.arange(len(C)); X = np.interp(y, ys, C)[:, None] + np.interp(y, ys, W)[:, None] * .985 * s[None]; Y = y[:, None] + (KAP.get(n, .03) * P.r / P.R * W[e])[:, None] * np.cos(np.radians(th))[None] * (1. if P.lin else np.clip(1 - P.h / hq, 0, 1)[:, None]); return bil(a, Y, X), bil(bare(a), Y, X)


wd = lambda a: (a + 180) % 360 - 180
def stitch(th, S_, src, ov=16):
    """幾張已經攤平的圖（顏色＋最後一層遮罩）接成一整圈：在重疊的一段裡找一條兩邊顏色最接近的路當接縫，由下往上走。src 要照角度排好。"""
    m, n = len(src), S_[0].shape[0]; A = np.zeros((m, n, len(th)), F); E = [wd((src[(i + 1) % m][1] + src[i][1] + (360 if i == m - 1 else 0)) / 2) for i in range(m)]
    for i, q in enumerate(src): A[i][:, np.abs(wd(th - q[1])) <= 181 / m + 12] = 1
    for i in range(m):
        k = wd(th - E[i]); j = (i + 1) % m; hw = 180 / m; side = np.abs(k) < hw; A[i][:, side & (k > 0)] = 0; A[j][:, side & (k <= 0)] = 0
    for i in range(m):
        j = (i + 1) % m; cc = np.nonzero(np.abs(wd(th - E[i])) < ov)[0]; cc = cc[np.argsort(wd(th[cc] - E[i]))]; e = box(np.abs(S_[i][:, cc] - S_[j][:, cc]) @ np.array((1, 1, 1, .6), F), 1, 1) + .10 * np.linspace(-1, 1, len(cc))[None] ** 4; c = e.copy(); bk = np.zeros(e.shape, int); inf = np.full(2, 99.)
        for y in range(1, n): z = np.r_[inf, c[y - 1], inf]; p = np.stack([z[2 + k:2 + k + len(cc)] + .004 * abs(k) for k in (-2, -1, 0, 1, 2)]); a = p.argmin(0); bk[y] = a - 2; c[y] += p[a, np.arange(len(cc))]
        x = int(c[-1].argmin()); cut = np.zeros(n, int)
        for y in range(n - 1, -1, -1): cut[y] = x; x = int(np.clip(x + bk[y, x], 0, len(cc) - 1))
        t = sm(np.arange(len(cc))[None] - cut[:, None], -3, 3); A[:, :, cc] = 0; A[i][:, cc] = 1 - t; A[j][:, cc] = t
    o = sum(s * a[..., None] for s, a in zip(S_, A)) / np.maximum(A.sum(0), 1e-6)[..., None]; return o[..., :3], o[..., 3]
RIG = lambda n, c, mir: .15 if mir or (n[-5:] == '_side' and c < 0) else (3. if abs(c) != 90 else 1.2)      # 對齊接縫時誰讓誰：正面、背面不動，借來補左邊的圖讓


def wrap(P, src, px=1500, ov=16, tone=TONE, up=True):
    """罈身：幾張圖接成一整圈。src＝[(圖, 中心角度, 左右相反?)]（0＝正面、90＝右）；up＝露胎在下面（倒放的空罈在上面）。回傳 (顏色, 露胎)，第 0 列是底、第 0 行是背後（−180°）。"""
    N = int(round(2 * PI * P.R * px / 8)) * 8; th = (np.arange(N) + .5) / N * 360 - 180; src = sorted(src, key=lambda q: q[1]); m = len(src); S_, B = [], []; ov = min(ov, 90 - 180 / m + 4); half = min(180 / m + ov + 3, 86); q = P.q; z = q[:, None]
    for n, c, mir in src:                                                                # 照不到的那半邊用最邊邊那一行補著，不會用到
        a, b = sector(n, P, np.clip(wd(th - c), -half, half), mir); b = np.where(z > P.S * .86, 0, b) if up else b; S_.append(np.concatenate([flat(a, b, tone=tone), b[..., None]], 2)); B.append((b * (z < P.S * .80)).sum(0) * q[1] if up else P.S - (b * (z > P.S * .45)).sum(0) * q[1])
    if tone is not PLAIN:
        X = np.broadcast_to(np.arange(N, dtype=float), (len(q), N)); E = [wd((src[(i + 1) % m][1] + src[i][1] + (360 if i == m - 1 else 0)) / 2) for i in range(m)]; at = lambda i, e: float(np.median(B[i][np.abs(wd(th - e)) < 7])); D = np.zeros((m, 2))
        for i in range(m): j = (i + 1) % m; d = at(i, E[i]) - at(j, E[i]); wi, wj = RIG(*src[i]), RIG(*src[j]); D[i, 1] = -d * wj / (wi + wj); D[j, 0] = d * wi / (wi + wj)      # 每條接縫：兩張圖的釉線差多少
        for i, (n, c, mir) in enumerate(src): d = wd(th - c); w = D[i, 0] + (D[i, 1] - D[i, 0]) * sm(d, wd(E[i - 1] - c), wd(E[i] - c)); b = float(np.median(B[i][np.abs(d) < 45])); w = np.clip(w, -.45 * b, .45 * b); off = w[None] * np.interp(q, [0, b * .9, b * 1.35, max(P.S * .92, b * 1.4)] if up else [b * .45, b * .9, b + (P.S - b) * .15, b + (P.S - b) * .6], [0, 1, 1, 0])[:, None]; S_[i] = bil(S_[i], (z - off) / q[1], X)
    return stitch(th, S_, src, ov)
PLAIN = {'glaze': (.42, .322, .243), 'bare': (.42, .322, .243)}                              # 素燒小罐：整個都是素胎


SRC = {'L': [('jarL_front', 0, False), ('jarR_side', 90, False), ('jarL_back', 180, False), ('jarT_side', -90, True)],
       'R': [('jarR_front', 0, False), ('jarR_side', 90, False), ('jarR_back', 180, False), ('jarT_side', -90, False)],
       'T': [('jarT_front', 0, False), ('jarT_side', 90, False), ('jarT_back', 180, False), ('jarR_side', -90, True)],
       'S': [('small', 0, False), ('small', 122, False), ('small', -121, False)], 'P': [('bare', 0, False), ('bare', 119, False), ('bare', -122, False)],
       'E1': [('emptyL', 0, False), ('emptyR', 90, False), ('emptyL', 180, False), ('emptyR', -90, False)],
       'E2': [('emptyR', 0, False), ('emptyL', 90, False), ('emptyR', 180, False), ('emptyL', -90, False)]}


# ---------- 泥封、葉子：從上半部的局部圖攤平 ----------
# 每張圖：罈身中心 x、一公尺幾像素、泥封下緣 y、泥封中心 x、泥封半寬、泥封頂 y
TOPV = {'topT_front': (750, 2536, 256, 756.5, 481.5, 37), 'topT_back': (766.5, 2475, 260, 758, 473, 37), 'topT_side': (766, 2559, 284, 748.5, 502.5, 42), 'topL_front': (781.5, 2455, 262, 734.5, 451.5, 37), 'topL_back': (745, 2570, 268, 787, 465, 28), 'topR_front': (754.5, 2602, 285, 825, 459, 53), 'topR_back': (772, 2634, 270, 706, 456, 28), 'topR_side': (763, 2677, 256, 784, 491, 29)}
TOPS = {'L': [('topL_front', 0, False), ('topR_side', 90, False), ('topL_back', 180, False), ('topT_side', -90, True)],
        'R': [('topR_front', 0, False), ('topR_side', 90, False), ('topR_back', 180, False), ('topT_side', -90, False)],
        'T': [('topT_front', 0, False), ('topT_side', 90, False), ('topT_back', 180, False), ('topR_side', -90, True)]}
# 葉子張開的側面線：離繩子多遠 t → 半徑、比繩子低多少
LT = np.array([(0, .176, .002), (.03, .2055, .009), (.06, .2325, .0215), (.08, .2485, .0335), (.10, .2620, .0480), (.13, .2765, .0740), (.16, .2860, .1025), (.20, .2935, .1420), (.25, .2985, .1920)])
_lt = np.linspace(-.02, .27, 1451); _ls = [np.convolve(np.pad(np.interp(_lt, LT[:, 0], LT[:, i]) + (np.minimum(_lt, 0) * (.98 if i == 1 else .2)), 60, mode='edge'), np.ones(121) / 121, 'valid') for i in (1, 2)]      # 磨順，不要一節一節
lr = lambda t: np.interp(t, _lt, _ls[0]); lz = lambda t: -np.interp(t, _lt, _ls[1])
CAP = np.array([(.55, .0035), (.80, .001), (.905, .0005), (.950, .0060), (.978, .0146), (.997, .0233), (1., .0310), (.980, .0406), (.956, .0493), (.920, .0580), (.873, .0666), (.800, .0753), (.700, .0800), (.51, .0836), (.25, .0860), (0, .0868)])      # 泥封的側面線（半徑比例, 高）
top_pic = functools.lru_cache(None)(lambda n: PP.read(os.path.join(HI, n + '.png')))
MUD, LEAF = np.array((.910, .725, .428), F), np.array((.640, .556, .448), F)


def leafmask(a):
    """葉子＝1：灰橄欖色（紅綠差不多）或鏽斑（偏黃又亮）；釉一定偏紅或偏藍。"""
    r = a[..., 0] + .05; p = (a[..., 1] - a[..., 2]) / r; q = (a[..., 0] - a[..., 1]) / r; l = a @ LW; e = .062 + .048 * (1 - sm(l, .34, .50)); return np.maximum(sm(p - e, 0, .028) * (1 - sm(q, .19, .22)) * sm(l, .10, .16), sm(p, .15, .18) * sm(l, .30, .38))      # 越暗要越黃才算（罈身的反光也是灰灰的）
def tone(a, w, c, ry, rx, k):
    """照遮罩 w 把大片的亮暗攤平、中位色調成 c。"""
    q = (w > .7).astype(F); d = bx(q, ry, rx); d2 = bx(q, 90, 400); l = (bx(a * q[..., None], ry, rx) + bx(a * q[..., None], 90, 400) * .03) / (d + d2 * .03 + 1e-5)[..., None]; g = np.median(a[q > .5], 0); return np.clip(a * np.clip(g / np.maximum(l, .02), .5, 1.9) ** k * (c / g), 0, 1)


def run(m):
    """每一直行的葉子多長（幾格）：從繩子往下走，一直到下面都不是葉子（中間隔著一道暗縫不算斷）。"""
    m = np.maximum(m, box(m, 5, 2) > .42); L = np.zeros(m.shape[1])                       # 摺縫裡的黑影也算葉子
    for i in range(m.shape[1]):
        w = np.r_[m[:, i] > .5, np.zeros(60, bool)]; e = 34; g = 0
        for y in range(34, len(w) - 48):
            if w[y]: e, g = y, 0
            else: g += 1
            if g > 10 and w[y + 1:y + 47].sum() < 30: break
        L[i] = e
    return L
def closing(L, w):
    """窄於 w 格的缺口補平。"""
    n = len(L); c = np.r_[L[-60:], L, L[:60]]; f = lambda c, g: np.array([g(c[max(0, k - w // 2):k + w // 2 + 1]) for k in range(len(c))]); return f(f(c, np.max), np.min)[60:60 + n]


def patch(o, k, use):
    """不能用的格子（k＝假）：窄的（一橫排不到 60 格）拿左右兩邊的葉子鏡射過來、中間漸層接起來，寬的才用附近的顏色暈開。"""
    q = bx(PP.fill(o, k), 2, 2); r = np.where(k[..., None], o, q); n = o.shape[1]
    for y in np.nonzero((~k & use).any(1))[0]:
        b = ~k[y] & use[y]
        if b.all() or b.mean() > .5: continue
        s = np.nonzero(b & ~np.roll(b, 1))[0]
        for a in s:
            w = 1
            while b[(a + w) % n]: w += 1
            if w > 60: continue
            i = np.arange(w); L, R = (a - 1 - i) % n, (a + w + (w - 1 - i)) % n; okl, okr = k[y, L], k[y, R]; f = sm(i + .5, w * .35, w * .65); f = np.where(okl & okr, f, np.where(okr, 1., 0.)); j = (a + i) % n; ok = okl | okr; r[y, j] = np.where(ok[:, None], o[y, L] * (1 - f)[:, None] + o[y, R] * f[:, None], q[y, j])
    return r


@functools.lru_cache(None)
def skirt(j, px=1400, T=.235):
    """葉子一整圈：回傳 (顏色 [離繩子多遠, 角度], 每個角度多長)。"""
    N = int(2 * PI * .28 * px / 8) * 8; th = (np.arange(N) + .5) / N * 360 - 180; t = np.arange(int(T * px)) / px; src = sorted(TOPS[j], key=lambda q: q[1]); S_, Ls = [], []
    for n, c, mir in src:
        cx, s, yb, cc, _, _ = TOPV[n]; d = np.clip(wd(th - c), -66, 66); a = top_pic(n); X = (cc + (cx - cc) * sm(t, 0, .10))[:, None] + (lr(t) * s)[:, None] * np.sin(np.radians(-d if mir else d))[None]; Y = np.broadcast_to((yb + 3 - lz(t) * s)[:, None], X.shape); q = bil(a, np.maximum(Y, yb + 9), X); m = leafmask(q); S_.append(np.concatenate([q, m[..., None]], 2)); L = run(m)
        Ls.append(np.maximum(L, 12) / px)
    m = len(src); E = [wd((src[(i + 1) % m][1] + src[i][1] + (360 if i == m - 1 else 0)) / 2) for i in range(m)]; at = lambda i, e: float(np.median(Ls[i][np.abs(wd(th - e)) < 6])); K = np.ones((m, 2)); X = np.broadcast_to(np.arange(N, dtype=float), (len(t), N))
    for i in range(m): k = (i + 1) % m; a, b = at(i, E[i]), at(k, E[i]); wi, wj = RIG(*src[i]), RIG(*src[k]); g = (a * wi + b * wj) / (wi + wj); K[i, 1], K[k, 0] = np.clip(g / a, .65, 1.5), np.clip(g / b, .65, 1.5)
    for i, (n, c, mir) in enumerate(src): d = wd(th - c); w = np.where(d < 0, 1 + (K[i, 0] - 1) * sm(-d, 0, -wd(E[i - 1] - c)), 1 + (K[i, 1] - 1) * sm(d, 0, wd(E[i] - c))); S_[i] = bil(S_[i], np.arange(len(t))[:, None] / w[None], X); Ls[i] = Ls[i] * w
    P_ = [np.concatenate([q[..., :3], np.broadcast_to((t[:, None] < L[None])[..., None], q[..., :1].shape).astype(F)], 2) for q, L in zip(S_, Ls)]; o, w = stitch(th, P_, src); m = leafmask(o) * (w > .5); y = np.arange(len(t))[:, None]; g = m > .5; wide = lambda q, r, f: f(np.stack([np.roll(q, k, 1) for k in range(-r, r + 1)]), 0); g = wide(wide(g | (box(g.astype(F), 4, 1) > .5), 9, np.any), 9, np.all) | (y < 34)      # 摺縫的黑影（窄的）算葉子
    n = np.cumsum(np.concatenate([np.zeros((1, N)), ~g, np.ones((9, N))]), 0); n = n[8:8 + len(t)] - n[:len(t)] > 7.5; L = np.where(n.any(0), n.argmax(0), len(t)).astype(float); L = closing(np.sort(np.stack([np.roll(L, k) for k in range(-3, 4)]), 0)[3], 34); L = -closing(-L, 14)                # 往下走，第一次連著八格不是葉子就是葉緣
    out = y >= L[None]; near = bx(out.astype(F), 3, 3) > .02; red = ((o[..., 0] - o[..., 1]) / (o[..., 0] + .05) > .215) & (o @ LW < .40) & (y > 34); k = ~out & ~(near & (bx(m, 1, 1) < .93)) & ~red & g; o = patch(o, k, ~out); o = tone(o, (~out).astype(F), LEAF, 60, 110, .55); q = bx(L[None].astype(F), 0, 9)[0] / px; q = np.where(q > .15, .15 + (q - .15) * .55, q) / q; return bil(o, y / q[None], X), L * q / px


@functools.lru_cache(None)
def capstrip(j, px=1400):
    """泥封側面一整圈 [沿側面線, 角度]。"""
    R = .184; s = np.r_[0, np.cumsum(np.hypot(np.diff(CAP[:, 0]) * R, np.diff(CAP[:, 1])))]; n = int(s[-1] * px); q = np.arange(n) / px; r, h = np.interp(q, s, CAP[:, 0]), np.interp(q, s, CAP[:, 1]); N = int(2 * PI * R * px / 8) * 8; th = (np.arange(N) + .5) / N * 360 - 180; S_ = []; src = sorted(TOPS[j], key=lambda q: q[1])
    for n_, c, mir in src: cx, s_, yb, cc, hw, y0 = TOPV[n_]; d = np.clip(wd(th - c), -64, 64); X = cc + np.where(h < .01, np.maximum(r, .93), np.clip(r, .60, 1))[:, None] * hw * .985 * np.sin(np.radians(-d if mir else d))[None]; Y = np.broadcast_to((yb - 8 - np.clip(h, .004, .078) / .0868 * (yb - 8 - y0))[:, None], X.shape); a = bil(top_pic(n_), Y, X); S_.append(np.concatenate([a, a[..., :1] * 0], 2))
    o, _ = stitch(th, S_, src); return tone(o, np.ones(o.shape[:2], F), MUD, 60, 120, .30), q, r, h


# ---------- 攤平圖存檔（一種一份，程式這一段沒改就不重算） ----------
KEYS = ('L', 'R', 'T', 'S', 'P', 'E1', 'E2', 'kL', 'kR', 'kT', 'mud')
def _sig():
    import hashlib
    s = open(os.path.abspath(__file__), encoding='utf-8').read(); return hashlib.md5((s[:s.index('# ---------- 攤平圖' + '存檔')] + ''.join(f'{n}{os.path.getmtime(os.path.join(HI, n))}' for n in sorted(os.listdir(HI)) if n[-4:] == '.png')).encode()).hexdigest()[:10]
def relief(o, g):
    """罈身的高低（公尺，跟顏色同一格）：釉比素胎厚 1.3 公釐、流下來的邊再鼓一點；直棱；素胎的粗糙。"""
    l = o @ LW; b2 = bx(g, 1, 1); k = 1 - b2; bead = k * np.clip(bx(1 - g, 9, 9) * -1 + 1, 0, .6) * .0011; v = bx(l, 24, 2) - bx(l, 24, 16); clay = l - bx(l, 7, 7); return (k * .0013 + bead * sm(bx(g, 3, 3), 0, .05) + np.clip(v, -.06, .06) / .06 * .0009 * k + np.clip(clay, -.12, .12) * .0065 * g + np.clip(clay, -.1, .1) * .0012 * k).astype(F)
@functools.lru_cache(None)
def plate(k):
    """一張攤平圖：dict(rgb, g 露胎, h 高低公尺, L 葉長)。第 0 列是底（或繩子那一頭）、第 0 行是背後。"""
    f = os.path.join(CACHE, f'GD33_{k}_{_sig()}.npz')
    if os.path.exists(f): z = np.load(f); return {n: z[n].astype(F) for n in z.files}
    if k[0] == 'k': o, L = skirt(k[1]); c = capstrip(k[1])[0]; d = dict(rgb=o, L=L, cap=c)
    elif k == 'mud':                                                                     # 泥封頂面：圓的部分攤成正方形，外圈多抓一點
        a = PP.read(os.path.join(HI, 'mud_top.png')); q = PP.inside(a); ys, xs = np.nonzero(q); cy, cx, r = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2, (xs.max() - xs.min() + ys.max() - ys.min()) / 4 * .97; a = PP.fill(a, box((~q).astype(F), 6, 1) < .02); u = (np.arange(900) + .5) / 900 * 2 - 1; o = bil(a, cy - u[:, None] * r, cx + u[None] * r); w = (np.hypot(u[:, None], u[None]) < .97).astype(F); d = dict(rgb=PP.fill(tone(o, w, MUD, 60, 60, .30), w > .5))
    else: P = body(k); o, g = wrap(P, SRC[k], tone=PLAIN if k == 'P' else TONE_E if k[0] == 'E' else TONE, up=k[0] != 'E'); g = g if k != 'P' else g * 0 + 1; g = np.maximum(g, sm(bx(g, 16, 16), .70, .84)); o = o * (.74 + .26 * sm(np.arange(len(o)) / len(o) * P.S, .004, .050))[:, None, None].astype(F) if k in 'LRT' else o; d = dict(rgb=o, g=g, h=relief(o, g))
    os.makedirs(CACHE, exist_ok=True); tidy(f'GD33_{k}_', '.npz', ''); tmp = f[:-4] + f'_{os.getpid()}.npz'; np.savez(tmp, **{n: v.astype(np.float16) for n, v in d.items()}); os.replace(tmp, f); [png(k, n) for n in ('rgb', 'g', 'cap') if n in d]; return {n: v.astype(F) for n, v in d.items()}
def png(k, n, f=None):
    """給 Blender 讀的圖（上下翻過來：v 往上）。f＝存之前再處理。"""
    p = os.path.join(CACHE, f'GD33_{k}_{n}_{_sig()}.png'); tmp = p[:-4] + f'_{os.getpid()}.png'
    if os.path.exists(p): return p
    a = plate(k)[n]; PP.write((f(a) if f else a)[::-1], tmp); tidy(f'GD33_{k}_{n}_', '.png', tmp)
    try: os.replace(tmp, p)
    except OSError: os.remove(tmp)                                                       # 另一個程式先寫好了
    return p
def tidy(pre, ext, keep):
    """刪掉自己以前存的舊版（簽名不同的）。"""
    for q in os.listdir(CACHE):
        if q.startswith(pre) and q.endswith(ext) and _sig() not in q:
            try: os.remove(os.path.join(CACHE, q))
            except OSError: pass
def pick(a, u, v):
    """在攤平圖上取值：u 繞一圈 0…1（接起來）、v 0（底）…1（頂）。"""
    h, w = a.shape[:2]; x = (np.asarray(u) % 1) * w - .5; y = np.clip(np.asarray(v) * h - .5, 0, h - 1.01); j = np.floor(x).astype(int); g = (x - j).astype(F); i = y.astype(int); f_ = (y - i).astype(F); j0, j1 = j % w, (j + 1) % w
    if a.ndim == 3: f_, g = f_[..., None], g[..., None]
    return (a[i, j0] * (1 - f_) + a[i + 1, j0] * f_) * (1 - g) + (a[i, j1] * (1 - f_) + a[i + 1, j1] * f_) * g


# ---------- 擺放（y = 0 是長凳中線） ----------
ZB, ZT = .344, .8265                                                                         # 下面兩罈站在橫木上；上面那罈的底
PUT = {'L': (-.4257, -.021, ZB), 'R': (.1247, -.014, ZB), 'T': (-.145, .005, ZT), 'S': (.463, -.112, .339), 'P': (.601, .058, .339), 'E1': (.3200, -.452, 0.), 'E2': (.6408, -.410, 0.)}
ROPE_H = {'L': .4940, 'R': .4940, 'T': .5117}                                                # 草繩圈離罈底多高
CAPR = {'L': (.184, -.0165, -.004), 'R': (.176, .0255, -.004), 'T': (.191, -.0020, -.004)}    # 泥封的半徑、比罈子偏多少（x, y）
KS = .302                                                                                    # 小罐的泥封和葉子＝大罈的幾倍
H = .0024
sinc = lambda th: (np.sin(np.radians(th)), -np.cos(np.radians(th)))


def _mesh(name, X, Q, uvs, attrs, mat):
    import bpy
    me = bpy.data.meshes.new(name); me.vertices.add(len(X)); me.vertices.foreach_set('co', X.astype(F).ravel()); me.loops.add(Q.size); me.loops.foreach_set('vertex_index', Q.astype(np.int32).ravel()); me.polygons.add(len(Q)); me.polygons.foreach_set('loop_start', np.arange(0, Q.size, 4, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(Q), bool)); me.update(calc_edges=True)
    for n, u in uvs.items(): me.uv_layers.new(name=n).data.foreach_set('uv', u.astype(F).ravel())
    for n, a in attrs.items():
        if a.ndim == 2: me.attributes.new(n, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', a.astype(F).ravel())
        else: me.attributes.new(n, 'FLOAT', 'POINT').data.foreach_set('value', a.astype(F))
    if mat: me.materials.append(mat)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def cells(ni, nj, cj): return [q.ravel() for q in np.meshgrid(np.arange(ni - 1), np.arange(nj if cj else nj - 1), indexing='ij')]
def grid(name, X, Uc, V, cj, mat, hi, Rm=1., dn=1., keep=None, attrs=None, flip=False, SL=None):
    """X (ni, nj, 3)：第一軸往上、第二軸繞著走 → 面朝外。Uc (nj+1)＝繞一圈的位置 0…1（最後一個是接回來的 1）、V (ni 或 ni×nj+1)＝圖上的高。低模：貼圖座標＝(U·Rm, SL) 公尺。"""
    ni, nj = X.shape[:2]; i, j = cells(ni, nj, cj); b = (j + 1) % nj; ix = lambda a, c: a * nj + c; Q = np.stack([ix(i, j), ix(i, b), ix(i + 1, b), ix(i + 1, j)], 1); V2 = np.broadcast_to(V[:, None] if V.ndim == 1 else V, (ni, len(Uc))); uv = lambda f: np.stack([np.stack([f(a, c)[0], f(a, c)[1]], 1) for a, c in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))], 1); suv = uv(lambda a, c: (Uc[c], V2[a, c]))
    if flip: Q = Q[:, ::-1]; suv = suv[:, ::-1]
    if hi: return _mesh(name, X.reshape(-1, 3), Q, {'SUV': suv}, {k: np.broadcast_to(v, (ni, nj) + v.shape[2:]).reshape(ni * nj, *v.shape[2:]) for k, v in (attrs or {}).items()}, mat)
    S2_ = np.broadcast_to(SL[:, None] if SL.ndim == 1 else SL, (ni, len(Uc))); g = uv(lambda a, c: ((Uc[c] - .5) * Rm, S2_[a, c])); g = g[:, ::-1] if flip else g; return lowmesh(name, X.reshape(-1, 3), Q, g, np.ones(len(Q), bool) if keep is None else keep[i] & keep[i + 1], dn)
def lowmesh(name, X, Q, g, keep, dn):
    import bpy, tack_photo as T
    o = _mesh(name, X, Q, {'NUV': g}, {}, None); me = o.data; me.attributes.new('gk', 'INT', 'FACE').data.foreach_set('value', keep.astype(np.int32)); me.attributes.new('dn', 'FLOAT', 'FACE').data.foreach_set('value', np.broadcast_to(np.asarray(dn, F), len(Q)).copy()); T.weld(me); return o


# ---------- 材質 ----------
def img_mat(name, rgb, gain, rough, bump=.6, dist=.0011, sat=1., mask=None, top=None, spec=.3, tint=None, gamma=1.):
    """攤平圖當底色（貼圖座標 SUV）；mask＝露胎的圖（釉亮、素胎粗）；top＝第二張平面圖（座標 PUV，用多少＝屬性 wt）；凹凸用同一張圖的明暗。"""
    import bpy
    import scan_mats as SM
    from qy_common import K
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); M = lambda *a: K.mth(N, L, *a)
    def tex(f, uv, non=False): u = N.new('ShaderNodeUVMap'); u.uv_map = uv; x = N.new('ShaderNodeTexImage'); x.image = bpy.data.images.load(f, check_existing=True); x.interpolation = 'Cubic'; L.new(u.outputs[0], x.inputs[0]); x.extension = 'REPEAT' if uv == 'SUV' else 'EXTEND'; x.image.colorspace_settings.name = 'Non-Color' if non else 'sRGB'; return x.outputs['Color']
    c = tex(rgb, 'SUV')
    if top: c = K.mix(N, L, SM._attr(N, 'wt'), c, tex(top, 'PUV'))
    h = SM._lum(N, L, c); c = SM.adjust(N, L, c, gain, gamma, sat)
    if tint: a = N.new('ShaderNodeAttribute'); a.attribute_name = tint; c = K.mix(N, L, 1, c, a.outputs['Vector'], 'MULTIPLY')
    L.new(c, B.inputs['Base Color'])
    if mask: k = SM._lum(N, L, tex(mask, 'SUV', True)); L.new(M('ADD', rough[0], M('MULTIPLY', k, rough[1] - rough[0])), B.inputs['Roughness']); L.new(M('SUBTRACT', .5, M('MULTIPLY', k, .36)), B.inputs['Specular IOR Level'])
    else: B.inputs['Roughness'].default_value = rough[1]; B.inputs['Specular IOR Level'].default_value = spec
    L.new(K.bump(N, L, h, bump, dist), B.inputs['Normal']); return m
GAIN = {'jar': (.80, .78, .76), 'pot': (1.18, 1.22, 1.24), 'clay': (1.80, 1.70, 1.62), 'mud': (1.05, .92, .40), 'leaf': (.545, .500, .430), 'wood': (.69, .62, .565), 'rope': (1.50, 1.24, .84)}      # 圖上的顏色 → 底色（圖已經打過光，所以要壓暗）


# ---------- 罈身 ----------
def shape_r(k, th, s, P):
    """手拉坯的不圓：半徑差一兩公釐，每個罈子不一樣。"""
    import tack_photo as T
    q = np.stack([np.sin(np.radians(th)) * 2.2, np.cos(np.radians(th)) * 2.2, s / P.S * 2.4], -1); return P.R * .010 * T.vn(q, 1., sum(map(ord, k)) % 97, 2)
def rows_of(r, h, q, tol):
    """側面線上要放幾圈：折線離原線不超過 tol。回傳沿線的位置。"""
    k = np.zeros(len(q), bool); k[[0, -1]] = True; st = [(0, len(q) - 1)]; p = np.stack([r, h], 1)
    while st:
        a, b = st.pop()
        if b - a < 2: continue
        e = p[b] - p[a]; e = e / (np.linalg.norm(e) + 1e-12); d = p[a + 1:b] - p[a]; m = np.abs(d[:, 0] * e[1] - d[:, 1] * e[0]); i = int(m.argmax())
        if m[i] > tol: k[a + 1 + i] = True; st += [(a, a + 1 + i), (a + 1 + i, b)]
    return q[k]
def jar(k, hi, mat, disc=None, nc=64, tol=.0011):
    """一個罈身（底封起來）。k＝哪一個；空罈倒放，上面加一片凹下去一點的底。"""
    P = body(k); c = PUT[k]; d = plate(k); o = []; up = k[0] != 'E'; S1 = float(P.q[np.argmax((P.r < (.170 if P.R > .2 else .052)) & (P.q > P.S * .6))]) if up else P.S      # 上面被葉子蓋住的就不做
    if hi: th = (np.arange(int(2 * PI * P.R / H)) + .5); th = th / len(th) * 360 - 180; s = np.linspace(0, S1, int(S1 / H))
    else:
        th = np.arange(nc) / nc * 360 - 180; q = np.linspace(0, S1, 400); r, h = P.at(q); s = rows_of(r, h, q, tol); s = np.unique(np.r_[s, *[np.linspace(a, b, int(math.ceil((b - a) / (P.S * .16))) + 1) for a, b in zip(s[:-1], s[1:])]])
    r, h = P.at(s); n = np.stack([np.gradient(h, s), -np.gradient(r, s)], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); T_, S_ = np.meshgrid(th, s); u = (T_ + 180) / 360; e = shape_r(k, T_, S_, P)
    if hi: e = e + pick(d['h'], u, S_ / P.S)
    else: e = e + pick(bx(d['h'], 9, 14), u, S_ / P.S)
    R_ = r[:, None] + e * n[:, :1]; Z = h[:, None] + e * n[:, 1:]; sx, sy = sinc(T_); X = np.stack([c[0] + R_ * sx, c[1] + R_ * sy, c[2] + Z], -1); U = np.r_[th, th[0] + 360]; U = (U + 180) / 360; sm_ = float(np.interp(.5, np.linspace(0, 1, len(s)), s)); o.append(grid('Body' + k, X, U, s / P.S, True, mat, hi, 2 * PI * P.R * .955, SL=s))
    # 底（正放：平底；倒放：上面那片罈底，凹下去 4 公釐）
    rb = P.r[0] if up else P.r[-1]; z0 = c[2] if up else c[2] + P.H; m = 40 if hi else 1; rr = np.linspace(1, 0, (m if up else m) + 1)[:-1] if hi else np.array([1.]); n2 = len(th)
    if up: prof = [(rb, 0.), (rb * .5, .002), (.0, .002)]
    else: prof = [(rb, 0.), (rb - .0045, .0015), (rb - .009, 0.), (rb - .013, -.0042), (rb * .5, -.0052), (0., -.0055)]
    if hi: L = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(prof), axis=0).T))]; q = np.arange(0, L[-1], H); q = np.r_[q, L[-1]]; prof = np.stack([np.interp(q, L, np.array(prof)[:, i]) for i in (0, 1)], 1)
    prof = np.array(prof, float); T_, R2 = np.meshgrid(th, prof[:, 0]); e0 = shape_r(k, T_, T_ * 0 + (0 if up else P.S), P) * (R2 / rb); sx, sy = sinc(T_); R2 = R2 + e0; X = np.stack([c[0] + R2 * sx, c[1] + R2 * sy, z0 + np.repeat(prof[:, 1:], len(th), 1)], -1); name = ('Foot' if up else 'Base') + k; q = (X[..., :2] - np.array(c[:2]))
    if hi: import tack_photo as T; X[..., 2] += .0011 * T.vn(np.concatenate([X[..., :2], X[..., 2:] * 0], -1), .018, 5) * sm(np.arange(len(prof)) * H, .003, .02)[:, None]
    i, j = cells(len(prof), len(th), True); b = (j + 1) % len(th); ix = lambda a, z: a * len(th) + z; Q = np.stack([ix(i, j), ix(i, b), ix(i + 1, b), ix(i + 1, j)], 1); Q = Q[:, ::-1] if up else Q; X = X.reshape(-1, 3); q = q.reshape(-1, 2)
    if hi: o.append(_mesh(name, X, Q, {"SUV": (q / (.75, .29) + ({"E1": .13, "E2": .47}.get(k, .3), .5))[Q]}, {}, disc))
    else: o.append(lowmesh(name, X, Q, q[Q] + (.0, 3.), np.ones(len(Q), bool), .5 if up else 1.))
    return o


def pot(hi, mat, nc=32):
    """沒上釉的小罐：外面、捲口、裡面往下 7 公分（黑）。"""
    k = 'P'; P = body(k); c = PUT[k]; d = plate(k); r1, h1 = P.r[-1], P.H; inn = np.array([(r1, h1), (r1 - .0035, h1 + .0028), (r1 - .0080, h1 + .0015), (r1 - .0110, h1 - .0045), (r1 - .0125, h1 - .016), (r1 - .004, h1 - .034), (r1 + .010, h1 - .070), (.0, h1 - .075)]); q0 = P.q[::6] if hi else rows_of(P.r, P.h, P.q, .0009); prof = np.concatenate([np.stack(P.at(q0), 1)[:-1], inn]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(prof, axis=0).T))]; so = s[len(q0) - 1]
    if hi: q = np.arange(0, s[-1], .0016); prof = np.stack([np.interp(q, s, prof[:, i]) for i in (0, 1)], 1); s = q; th = np.arange(int(2 * PI * P.R / .0016)); th = (th + .5) / len(th) * 360 - 180
    else: th = np.arange(nc) / nc * 360 - 180
    T_, S_ = np.meshgrid(th, s); u = (T_ + 180) / 360; v = np.where(S_ < so, S_ / P.S, np.maximum(1 - (S_ - so) / P.S * .9, .3)); e = shape_r(k, T_, np.minimum(S_, P.S), P) + (pick(d['h'], u, v) * 1.2 if hi else 0); R_ = np.maximum(prof[:, :1] + e * (prof[:, :1] > .02), 0); sx, sy = sinc(T_); X = np.stack([c[0] + R_ * sx, c[1] + R_ * sy, c[2] + np.repeat(prof[:, 1:], len(th), 1)], -1); dark = 1 - .82 * sm(s, so + .010, so + .045); U = (np.r_[th, th[0] + 360] + 180) / 360; vv = np.where(s < so, s / P.S, np.maximum(1 - (s - so) / P.S * .9, .3)); o = [grid('PotP', X, U, vv, True, mat, hi, 2 * PI * P.R * .93, attrs={'dk': np.repeat(dark[:, None, None], 3, 2)} if hi else None, SL=s)]
    return o


# ---------- 泥封 ----------
def cap(k, hi, mat, nc=44):
    """一塊壓扁的黃泥：側面照局部圖、頂面照俯視圖；上面那罈的底壓到的地方被擠出去。k＝L、R、T，S＝小罐（用 T 的縮小）。"""
    import tack_photo as T
    j = 'T' if k == 'S' else k; f = KS if k == 'S' else 1.; R, dx, dy = CAPR[j]; c = np.array(PUT[k]) + (dx * f, dy * f, 0); d = plate('k' + j); z0 = PUT[k][2] + (ROPE_H[j] + .0012 if k != 'S' else SROPE + .0004); Rf = R * f; pr = np.stack([CAP[:, 0] * Rf, CAP[:, 1] * f], 1); s = np.r_[0, np.cumsum(np.hypot(*np.diff(pr, axis=0).T))]; ref = np.r_[0, np.cumsum(np.hypot(np.diff(CAP[:, 0]) * .184, np.diff(CAP[:, 1])))]
    if hi: q = np.r_[np.arange(0, s[-1], H if f == 1 else .0014), s[-1]]; th = np.arange(int(2 * PI * Rf / (H if f == 1 else .0014))); th = (th + .5) / len(th) * 360 - 180
    else: q = s[[1, 3, 5, 7, 9, 11, 13, 15]] if f == 1 else s[[1, 4, 7, 10, 12, 15]]; th = np.arange(nc) / nc * 360 - 180
    r, h = np.interp(q, s, pr[:, 0]), np.interp(q, s, pr[:, 1]); w = r / Rf; T_, Q_ = np.meshgrid(th, q); u = (T_ + 180) / 360; v = np.interp(q, s, ref) / ref[-1]; a = d['cap']; l = a @ LW; big = bx(l, 10, 14) - bx(l, 60, 90); fine = np.clip(l - bx(l, 8, 8), -.25, .12); side = 1 - sm(h / (CAP[-1, 1] * f), .78, .93); sx, sy = sinc(T_); P0 = np.stack([r[:, None] * sx, r[:, None] * sy, np.repeat(h[:, None], len(th), 1)], -1) / f; n = np.stack([np.gradient(h, q), -np.gradient(r, q)], 1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    e = .0085 * T.vn(P0, .085, 31 + ord(k), 1) + .0050 * T.vn(P0, .038, 7 + ord(k), 2) + pick(big, u, v[:, None] + 0 * u) * .020 * side[:, None]; tm = plate('mud')['rgb']; tl = tm @ LW; rot = {'L': .6, 'R': 2.5, 'T': 4.3, 'S': 1.3}[k]; ca, sa = math.cos(rot), math.sin(rot); px, py = P0[..., 0] / R, P0[..., 1] / R; pu, pv = (px * ca - py * sa) * .5 + .5, (px * sa + py * ca) * .5 + .5
    if hi: e = e + pick(fine, u, v[:, None] + 0 * u) * .011 * side[:, None] + np.where(side[:, None] < 1, bil(np.clip(tl - box(tl, 8), -.25, .12), pv * 899, pu * 899) * .011, 0) * (1 - side[:, None])
    e = e * f * (.30 + .70 * sm(P0[..., 2], .004, .034)); X = P0 * f + np.stack([n[:, :1] * sx, n[:, :1] * sy, np.repeat(n[:, 1:], len(th), 1)], -1) * e[..., None]; X = X + (c[0], c[1], z0)
    if k in 'LR':                                                                        # 上面那罈站在兩塊泥封中間，軟泥被它擠開
        t = PUT['T']; B = body('T'); zz = X[..., 2] - t[2]; rr = np.interp(zz, B.h, B.r, left=-1) + .0015; dd = X[..., :2] - np.array(t[:2]); dist = np.hypot(dd[..., 0], dd[..., 1]); g = np.where(dist < rr, rr - dist, 0); X[..., :2] += dd / np.maximum(dist, 1e-6)[..., None] * g[..., None]
    U = (np.r_[th, th[0] + 360] + 180) / 360; wt = 1 - side
    if hi:
        o = grid('Cap' + k, X, U, v, True, mat, True, attrs={'wt': np.repeat(wt[:, None], len(th), 1)}); me = o.data; lp = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lp); me.uv_layers.new(name='PUV').data.foreach_set('uv', np.stack([pu.ravel()[lp], pv.ravel()[lp]], 1).astype(F).ravel()); return [o]
    ni = len(q); i, j2 = cells(ni, len(th), True); b = (j2 + 1) % len(th); ix = lambda a, z: a * len(th) + z; Q = np.stack([ix(i, j2), ix(i, b), ix(i + 1, b), ix(i + 1, j2)], 1); it = int(np.argmax(wt > .3)) if (wt > .3).any() else ni - 2; it = max(1, min(it, ni - 2)); sd = i < it; uu = np.stack([np.stack([(U[c_] - .5) * 2 * PI * Rf * .97, q[a_]], 1) for a_, c_ in ((i, j2), (i, j2 + 1), (i + 1, j2 + 1), (i + 1, j2))], 1); rad = (q[-1] - q); pl = np.stack([rad[:, None] * sx, rad[:, None] * sy], -1).reshape(-1, 2)[Q] + (0, 2 + R * 2); return [lowmesh('Cap' + k, X.reshape(-1, 3), Q, np.where(sd[:, None, None], uu, pl), np.ones(len(Q), bool), 1.)]      # 側面一條、頂面一片
SROPE = .1710                                                                                # 小罐草繩圈的高


# ---------- 葉子 ----------
def rdp(x, y, tol, sx=1.):
    """一條曲線挑出最少的點，離原線不超過 tol。"""
    k = np.zeros(len(x), bool); k[[0, -1]] = True; st = [(0, len(x) - 1)]
    while st:
        a, b = st.pop()
        if b - a < 2: continue
        t = np.arange(a + 1, b); q = np.abs(y[t] - (y[a] + (y[b] - y[a]) * (x[t] - x[a]) / (x[b] - x[a]))); m = int(q.argmax())
        if q[m] > tol: k[a + 1 + m] = True; st += [(a, a + 1 + m), (a + 1 + m, b)]
    return np.nonzero(k)[0]
@functools.lru_cache(None)
def seams(k):
    """把一圈葉子分成一片一片：分界挑摺縫的黑線、葉緣的缺口（每片 15–33 度）；兩邊比起來亮的那一片疊在上面。回傳 [(起, 迄（圖上第幾行）, 左邊在上, 右邊在上)]。"""
    d = plate('k' + k); L, a = d['L'], d['rgb']; N = len(L); t = np.arange(len(a))[:, None] / 1400; w = ((t > L * .30) & (t < L * .96)).astype(F); m = ((a @ LW) * w).sum(0) / w.sum(0); s1 = lambda q, r: bx(q[None].astype(F), 0, r)[0]; c = ((s1(m, 3) - s1(m, 45)) / .05 + (s1(L, 4) - s1(L, 60)) / .022)[::4]; n = len(c); s0 = int(c.argmin()); c = np.roll(c, -s0); lo_, up, mid = (int(q / 360 * n) for q in (15, 33, 23)); B, pv = np.full(n + 1, 1e9), np.zeros(n + 1, int); B[0] = 0
    for i in range(lo_, n + 1): j = np.arange(max(0, i - up), i - lo_ + 1); v = B[j] + .35 * ((i - j - mid) / 8.) ** 2; g = int(v.argmin()); B[i], pv[i] = v[g] + c[i % n], j[g]
    b = [n]
    while b[-1] > 0: b.append(int(pv[b[-1]]))
    b = [(q + s0) * 4 for q in b[::-1]]; top = [m[np.arange(q - 18, q - 4) % N].mean() > m[np.arange(q + 4, q + 18) % N].mean() for q in b]; return [(b[i], b[i + 1], not top[i], bool(top[i + 1])) for i in range(len(b) - 1)]      # top＝這條界線左邊那片在上面
def blade(k, i, hi, rows=(0, .34, .70, 1.), step=2, nv=84):
    """第 i 片葉子：從繩子底下斜斜張開，被壓的那一邊伸進隔壁底下，尖端往外翹。回傳 (外面, 裡面, 圖上位置, 每行多長, 沿葉子的比例)。"""
    import tack_photo as T
    d = plate('k' + k); L, l = d['L'], d['rgb'] @ LW; N = len(L); ja, jb, oa, ob = seams(k)[i]; rd = np.random.default_rng(i * 7 + ord(k)); ea, eb = 2 if oa else 26, 2 if ob else 26; J_ = np.arange(ja - ea, jb + eb + 1); out = np.maximum(ja - J_, 0) + np.maximum(J_ - jb, 0); Lb = L[np.where(J_ < ja, 2 * ja - J_, np.where(J_ > jb, 2 * jb - J_, J_)) % N] * (1 - .14 * out / 26) * (1 - rd.uniform(.10, .20) * np.minimum(np.abs(2 * (J_ - ja) / (jb - ja) - 1), 1) ** 2.6)      # 兩邊收短一點，每片有自己的葉尖
    if hi: q = np.unique(np.r_[np.arange(0, len(J_), step), len(J_) - 1]); v = np.linspace(0, 1, nv)
    else:
        q = [0]
        for x in rdp(J_ / N, Lb, .0021)[1:]:
            if x - q[-1] >= 6: q.append(int(x))
        q[-1] = len(J_) - 1; q = np.array(q); g = np.diff(q); q = np.unique(np.r_[q, [int(q[m] + g[m] * h / n) for m in range(len(g)) for n in [math.ceil(g[m] / 62)] for h in range(1, n)]]).astype(int); v = np.array(rows)
    jj, Lj = J_[q], Lb[q]; th = (jj + .5) / N * 360 - 180; u = (jj + .5) / N; xi = np.clip((jj - ja) / (jb - ja), 0, 1); t = v[:, None] * Lj[None]; U2 = np.broadcast_to(u, t.shape); w = sm(t, 0, .07); pl = np.clip((bx(l, 42, 6) - bx(l, 60, 44)) / .060, -1, 1); c = PUT[k]; z0 = c[2] + ROPE_H[k]
    lift = (-.0015, .0045, .0105)[oa + ob] + rd.uniform(-.003, .004); eo = (.0046 if oa else -.0026) * (1 - sm(xi, 0, .45)) + (.0046 if ob else -.0026) * sm(xi, .55, 1) + rd.uniform(-.002, .002) * (xi * 2 - 1); o = eo * sm(t, .008, .07) + lift * np.clip(t / .16, 0, 1.4) ** 1.3 + np.clip((t - Lj + .045) / .045, 0, 1) ** 2 * w * rd.uniform(.003, .009) + pick(pl, U2, t / .235) * .0034 * w + .0028 * T.vn(np.stack([np.cos(np.radians(th)) * 1.6 + 0 * t, np.sin(np.radians(th)) * 1.6 + 0 * t, t * 9], -1), .42, 13 + ord(k), 2) * w - .0022 * w
    if hi: o = o + pick(np.clip(l - bx(l, 5, 5), -.12, .12), U2, t / .235) * .0075 * w
    e = .004; mr, mz = lr(t + e) - lr(t - e), lz(t + e) - lz(t - e); g = np.hypot(mr, mz); nr, nz = -mz / g, mr / g; r = (lr(t) + o * nr) * (1 + .5 * (1 / np.cos(np.radians(th - (th[0] + th[-1]) / 2)) - 1) * w); sx, sy = sinc(th); f = 1 - sm(t, 0, .10); A = np.stack([r * sx + CAPR[k][1] * .85 * f, r * sy + CAPR[k][2] * .85 * f, lz(t) + o * nz], -1); n = np.stack([nr * sx, nr * sy, nz], -1); tk = .0026
    ka = np.sqrt(1 - (1 - np.clip((Lj[None] - t) / (tk * 1.2), 0, 1)) ** 2) if hi else np.where(v[:, None] == 1, .35, 1.) + 0 * t; sd = np.minimum(q, q[-1] - q) / N * 2 * PI * r; ka = ka * (np.sqrt(1 - (1 - np.clip(sd / (tk * 1.2), 0, 1)) ** 2) if hi else (sd > 0)); B_ = A - n * (tk * (.5 + .5 * ka))[..., None]; A = A - n * (tk * .5 * (1 - ka))[..., None]; A, B_ = A + (c[0], c[1], z0), B_ + (c[0], c[1], z0)
    if k in 'LR':                                                                        # 上面那罈的底壓著的地方貼在底下；兩罈中間的葉子碰到就往下彎
        h = PUT['T']; rb = body('T').r[0]; xm = (PUT['L'][0] + PUT['R'][0]) / 2; s = 1 if k == 'L' else -1
        for X, x in ((A, .0015), (B_, .0035)): g = np.maximum((X[..., 0] - xm) * s + x, 0); X[..., 0] -= g * s; X[..., 2] -= g * .8; m = 1 - sm(np.hypot(X[..., 0] - h[0], X[..., 1] - h[1]), rb - .004, rb + .014); X[..., 2] = np.where(m > .02, np.minimum(X[..., 2], h[2] - (.0012 if X is A else .0036) + (1 - m) * .02), X[..., 2])
    return A, B_, u, Lj, v
@functools.lru_cache(None)
def shell(k):
    """葉子外面在 (角度, 離軸多遠, 比繩圈低多少) 上的點：給繩尾找位置。"""
    X = np.concatenate([blade(k, i, True, step=6, nv=48)[0].reshape(-1, 3) for i in range(len(seams(k)))]) - np.array(PUT[k]); return np.degrees(np.arctan2(X[:, 0], -X[:, 1])), np.hypot(X[:, 0], X[:, 1]), ROPE_H[k] - X[:, 2]
def leaf(k, hi, mat, tol=.0048, rows=(0, .5, 1.)):
    """大罈：一片一片疊著的乾葉子，厚 2.6 公釐，兩面都有。小罐：太小了，整圈做成一片（圖用上面那罈的縮小）。"""
    import tack_photo as T
    W = lambda A, B_, u, L, v, name, cj, f, hh: _leafmesh(np.concatenate([A, B_[::-1]])[::-1], u, L, v, name, cj, f, hi, mat, hh)
    if k != 'S': return [W(*blade(k, i, hi), f'Leaf{k}{i:02d}', False, 1., .235) for i in range(len(seams(k)))]
    f = KS; d = plate('kT'); L = d['L'] * .90; l = d['rgb'] @ LW; N = len(L); c = PUT[k]; z0 = c[2] + SROPE; pl = np.clip((bx(l, 42, 6) - bx(l, 60, 44)) / .060, -1, 1); lobe = np.clip((L - bx(L[None].astype(F), 0, 60)[0]) / .03, -1, 1)
    if hi: jj = np.arange(0, N, 4); v = np.linspace(0, 1, 40)
    else:
        i0 = int(np.argmin(L)); y2 = np.roll(L, -i0); q = rdp(np.arange(N + 1) / N, np.r_[y2, y2[0]], tol); jj = np.unique((q[:-1] + i0) % N); g = np.diff(np.r_[jj, jj[0] + N]); jj = np.unique(np.r_[jj, [int(jj[i] + g[i] * m / n) % N for i in range(len(jj)) for n in [math.ceil(g[i] * 22 / N)] for m in range(1, n)]]); keep = [jj[0]]
        for i in jj[1:]:
            if i - keep[-1] >= 16: keep.append(i)
        jj = np.array(keep); v = np.array(rows)
    th = (jj + .5) / N * 360 - 180; u = (jj + .5) / N; Lj = L[jj]; t = v[:, None] * Lj[None]; U2 = np.broadcast_to(u, t.shape); ps = pick(pl, U2, t / .235); w = sm(t, 0, .085); r = lr(t) - .0040 * w + ps * .0062 * w + .0045 * T.vn(np.stack([np.cos(np.radians(th)) * 1.6 + 0 * t, np.sin(np.radians(th)) * 1.6 + 0 * t, t * 9], -1), .42, 13 + ord(k), 2) * w; ed = np.clip((t - Lj + .045) / .045, 0, 1) ** 2 * w; r = r + ed * (.0060 + .0070 * lobe[jj][None]); z = lz(t) + ed * .0035 + ps * .0022 * w
    if hi: r = r + pick(np.clip(l - bx(l, 5, 5), -.12, .12), U2, t / .235) * .0075 * w
    sx, sy = sinc(th); q = 1 - sm(t, 0, .10); A = np.stack([r * sx + CAPR['T'][1] * .85 * q, r * sy + CAPR['T'][2] * .85 * q, z], -1) * f; e = .004; mr, mz = lr(t + e) - lr(t - e), lz(t + e) - lz(t - e); g = np.hypot(mr, mz); n_ = np.stack([-mz / g * sx, -mz / g * sy, mr / g], -1); tk = .0014; ka = np.sqrt(1 - (1 - np.clip((Lj[None] - t) / (tk * 1.2), 0, 1)) ** 2) if hi else np.where(v[:, None] == 1, .35, 1.) + 0 * t; B_ = A - n_ * (tk * (.5 + .5 * ka))[..., None]; A = A - n_ * (tk * .5 * (1 - ka))[..., None]
    return [W(A + (c[0], c[1], z0), B_ + (c[0], c[1], z0), np.r_[u, u[0] + 1], np.r_[Lj, Lj[0]], v, 'LeafS', True, f, .235)]
def _leafmesh(X, U, Lw, v, name, cj, f, hi, mat, tt):
    """外面、裡面兩層接成一片（葉尖相連）：第一軸從裡面的繩子端走到葉尖、再從外面走回繩子。"""
    ni, nj = len(v), X.shape[1]; vv = np.concatenate([v[:, None] * Lw[None], v[::-1][:, None] * Lw[None]])
    if hi: return grid(name, X, U, vv / tt, cj, mat, True, attrs={'dk': np.repeat(np.broadcast_to(np.r_[np.full(ni, .72), np.ones(ni)][:, None, None], (2 * ni, nj, 1)), 3, 2)})
    i, j = cells(2 * ni, nj, cj); b = (j + 1) % nj; ix = lambda a, c: a * nj + c; Q = np.stack([ix(i, j), ix(i, b), ix(i + 1, b), ix(i + 1, j)], 1); S = np.concatenate([vv[:ni] - .30, -vv[ni:]]) * f; g = np.stack([np.stack([(U[c] - .5) * 2 * PI * .262 * f, S[a, c]], 1) for a, c in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))], 1); return lowmesh(name, X.reshape(-1, 3), Q, g, i != ni - 1, np.where(i < ni - 1, .34, 1.))

# ---------- 長凳 ----------
WP = ('rack_front', 'rack_side', 'rack_back', 'rack_top', 'rack_side', 'rack_front', 'rack_top', 'rack_back', 'rack_side', 'railA', 'railB', 'railC', 'legA', 'rack_side', 'rack_top')      # 木頭用的圖槽；8＝木頭端面、9–12＝再放大一次的局部、13＝腿的正面、14＝橫木頂面補方銷的地方
def wslots():
    import copy
    o = []
    for i, n in enumerate(WP): v = copy.copy(wpic(n)); v.cf = (f'f{i}', lambda P: P); o.append(v)
    return o
@functools.lru_cache(None)
def wpic(n): return PP.View(os.path.join(HI, n + '.png'), (1, 0, 0, 0), (0, 1, 0, 0), clean=True)
def dodge(g0, face, f, i, *R):
    """某一面的圖上有一段（x 範圍）畫了別的東西（方銷和它的陰影）：那一段改用旁邊的木紋（往旁邊挪 d 像素），另外用一個圖槽 i，兩頭漸層接。R＝[(x0, x1, d)]。"""
    def g(t, a, b, ang, we, side):
        import tack_photo as T
        u = (a, b, -a, -b)[face]; q = f(t, u); x = q[..., 0]; w, dx = x * 0., x * 0.
        for x0, x1, d in R: e = sm(x, x0 - 9, x0 + 9) * (1 - sm(x, x1 - 9, x1 + 9)); w, dx = np.maximum(w, e), np.where(e > 0, d, dx)
        me = (1 - sm(np.abs(T.wrap180(ang - (-90 + 90 * face))), 33, 57)); o = [(j, uv, k * (1 - w * (me > 0)) if j == SLOT_TOP else k) for j, uv, k in g0(t, a, b, ang, we, side)]; return o + [(i, q + np.stack([dx, dx * 0], -1), me * (1 - we) * w)]
    return g
SLOT_TOP = 3                                                                                 # 橫木頂面用的圖槽
CROP = {9: (225, 680, 370), 10: (575, 680, 370), 11: (935, 680, 370), 12: (240, 768, 360)}      # 局部圖在 rack_front 上的左上角、寬
def zoomed(i, f):
    """rack_front 上的一條，改到第 i 張局部圖上取。"""
    x0, y0, w = CROP[i]; return lambda t, u: (f(t, u) - (x0, y0)) * (1536 / w)
def pieces(S, face, f, cuts):
    """某一面用好幾張局部圖接起來：cuts＝[(圖槽, 從 t, 到 t)]，接的地方漸層。其他面照 S。"""
    def g(t, a, b, ang, we, side):
        import tack_photo as T
        u = (a, b, -a, -b)[face]; w = (1 - sm(np.abs(T.wrap180(ang - (-90 + 90 * face))), 33, 57)) * (1 - we); return S(t, a, b, ang, we, side) + [(i, zoomed(i, f)(t, u), w * sm(t, t0 - .012, t0 + .012) * (1 - sm(t, t1 - .012, t1 + .012))) for i, t0, t1 in cuts]
    return g
tx = lambda x: (x + .787) * 1363 + 28                                                        # x（公尺）→ 俯視圖的像素
def bench(hi=True, mat=None, vs=None):
    """長凳：兩根橫木、四條腿（上端搭在橫木外面、插方銷）、兩頭短橫木、腳橫檔、斜撐、四排直鋪的板子。"""
    import tack_photo as T
    o = []; X, Y, Z = (1., 0, 0), (0, 1., 0), (0, 0, 1.); rect, strip, faces, flipx = T.rect, T.strip, T.faces, T.flipx; add = lambda n, *a, **k: o.append(T.bar(n, *a, vs, mat, hi, amp=.0036, crack=.011, **k)); wob = lambda P, N: .0046 * T.vn(P * (.35, 1, 1), .055, 5) + .0014 * T.vn(P, .02, 6); wz = lambda P, N: .0045 * T.vn(P * (1, 1, .35), .055, 8) + .0018 * T.vn(P, .02, 9); wb = lambda P, N: .0028 * T.vn(P * (.35, 1, 1), .05, 4) + .0010 * T.vn(P, .018, 6); xs = np.linspace(-.787, .767, 40)
    pf = ((108, 232, 140), (1928, 2066, -150)); end = lambda k: (8, 160 if k else 1375, 232, -122 if k else -122, 118)
    for sg in (-1, 1):
        fr = sg < 0; P = np.stack([xs, xs * 0 + sg * .2015 + .0025 * np.sin(xs * 4 + sg), .2950 + .0022 * np.sin(xs * 6 + sg * 2)], 1); ft, bk = rect(232, 761, 1298, 823, 'x', True), rect(1313, 768, 218, 838, 'x'); up = lambda a, b: rect(28, a, 2143, b, 'x', True); tp = up(558, 638) if fr else up(112, 200)
        S = {2: (3, tp), 1: (2, bk), 0: (6, up(112, 200) if fr else up(558, 638))}; add('RailF' if fr else 'RailB', P, Y, Z, .0535, .0490, .0125, dodge(pieces(faces(S, end(fr)), 3, ft, ((9, -1, .334), (10, .334, .667), (11, .667, 2))), 2, tp, 14, *pf), lo=(7, 1, 1), re=(.010, .010), shape=wob)
    zs = np.array([.3105, .285, .246, .20, .12, .05, 0.]); ou, inn = np.interp(-zs, (-.3105, -.24, 0), (.2660, .2560, .2630)), np.interp(-zs, (-.3105, -.24, 0), (.150, .150, .157)); T_ = lambda z: (.3105 - z) / .3105
    F1, F2 = {-1: strip([(0, 275, 782, 345, 782), (1, 273, 995, 349, 995)]), 1: strip([(0, 1196, 782, 1264, 782), (1, 1188, 995, 1262, 995)])}, {-1: strip([(0, 1198, 800, 1265, 800), (1, 1193, 1008, 1271, 1008)]), 1: strip([(0, 265, 802, 330, 802), (1, 262, 1008, 338, 1008)])}; SD = {-1: strip([(0, 47, 470, 293, 470), (T_(.246), 47, 362, 293, 362), (1, 32, 998, 293, 998)]), 1: strip([(0, 1243, 470, 1490, 470), (T_(.246), 1243, 362, 1490, 362), (1, 1240, 998, 1505, 998)])}
    for xc, sx in ((-.669, -1), (.665, 1)):
        for sg in (-1, 1): add('Leg' + 'FB'[sg > 0] + 'LR'[sx > 0], np.stack([zs * 0 + xc + .0015 * np.sin(zs * 20 + sg), sg * (ou + inn) / 2, zs], 1), X, Y, np.interp(-zs, (-.3105, 0), (.0525, .0555)), (ou - inn) / 2, .0095, faces({0: (12, zoomed(12, F1[sx])) if sg < 0 and sx < 0 else (13, SD[-sg]), 2: (2, F2[sx]), 1: (1, SD[sg]), 3: (4, flipx(SD[sg]))}, (8, 1375, 232, 110, 110)), lo=(3, 1, 1), re=(.006, .006), shape=wz)
        for sg in (-1, 1): x = xc + (-.007 if sx < 0 else .005); q = {(-1, -1): (0, 306.5, 809, 15.5, 15.5), (1, -1): (0, 1230.5, 809, 15.5, 15.5), (-1, 1): (2, 1233, 825, -16.5, 16.5), (1, 1): (2, 294.5, 826, -16.5, 16.5)}[sx, sg]; i = q[0]; add('Peg' + 'FB'[sg > 0] + 'LR'[sx > 0], [(x, sg * .2765, .2710), (x, sg * .2520, .2710)], X, Z, .0240, .0240, .0045, faces({k: (j, rect(1335, 198, 1424, 282)) for k, j in ((0, 1), (1, 4), (2, 8), (3, 3))}, q), lo=(1, 1, 1), re=(.0045, .001), h=.0018)
        for nm, x, z, hx, hz, y, q in (('Cross', -.7360 if sx < 0 else .7180, .2790, .034, .0225, (-.152, .152), (292, 214, 1243, 340)), ('Rung', xc, .1045, .0250, .0335, (-.160, .162), (297, 606, 1238, 776))): ys = np.linspace(*y, 12); add(nm + 'LR'[sx > 0], np.stack([ys * 0 + x, ys, z + .0015 * np.sin(ys * 11)], 1), X, Z, hx, hz, .0075, faces({1: (1, rect(*q, 'x')), 3: (4, rect(*q, 'x', True)), 2: (3, rect(300, 372, 760, 461, 'x')), 0: (0, rect(500, 770, 880, 815, 'x'))}, (8, 1375, 232, 60, 60)), lo=(2, 1, 1), re=(.003, .003), shape=wb)
        for sg in (-1, 1):                                                               # 斜撐
            a, b = np.array((-.6260 if sx < 0 else .6220, sg * .2050, .1250)), np.array((-.4240 if sx < 0 else .4200, sg * .2050, .2525)); d = (b - a) / np.linalg.norm(b - a); U = np.array((-d[2], 0, d[0])) * (1 if sx < 0 else -1)
            def br(p0, p1, w, m, swap):                                                  # 圖上斜的一條：中線兩端、半寬
                p0, p1 = np.array(p0, float), np.array(p1, float); e = (p1 - p0) / np.hypot(*(p1 - p0)); n = np.array((e[1], -e[0])) * (1 if m else -1); n = n if n[1] < 0 else -n; lo_, up_ = -n * w, n * w; l, r = (up_, lo_) if swap else (lo_, up_); return strip([(0, *(p0 + l), *(p0 + r)), (1, *(p1 + l), *(p1 + r))], .92)
            m = lambda p, s: p if s else (1536 - p[0], p[1]); m2 = lambda p, s: p if s else (1529 - p[0], p[1]); add('Brace' + 'FB'[sg > 0] + 'LR'[sx > 0], [a, (a + b) / 2, b], U, Y, .0240, .0280, .0065, faces({0: (12, zoomed(12, br((354, 903), (470, 827), 16, 1, False))) if sx < 0 else (0, br(m((354, 903), 0), m((470, 827), 0), 16, 1, False)), 2: (2, br(m2((345, 915), sx > 0), m2((466, 845), sx > 0), 19, 1, True)), 1: (3, rect(400, 372, 700, 461, 'x')), 3: (6, rect(900, 220, 1200, 296, 'x'))}, (8, 1375, 232, 60, 60)), lo=(1, 1, 1), re=(.002, .002), shape=wb)
    for r, (y, w, (p0, p1), jx) in enumerate(((.1160, .0620, (217, 298), .350), (.0430, .0840, (307, 363), -.355), (-.0410, .0840, (372, 461), .159), (-.1145, .0630, (469, 542), -.085))):
        for k, (a, b) in enumerate(((-.7580, jx - .0005), (jx + .0005, .7390))):
            q = np.linspace(a, b, 24); dz = .0012 * math.sin(r * 2.1 + k * 1.3); X0, X1 = np.clip((tx(a), tx(b)), 106, 2064); add(f'Board{r}{k}', np.stack([q, q * 0 + y, .3175 + dz + .0012 * np.sin(q * 7 + r)], 1), Y, Z, w / 2 - .0003, .0215, .0045, faces({2: (3, rect(X0, p0, X1, p1, 'x', True)), 0: (6, rect(X0, 372, X1, 461, 'x')), 1: (2, rect(1300 - r * 60, 772, 1300 - r * 60 - (b - a) * 686, 800, 'x')), 3: (0, rect(240 + r * 40, 800, 240 + r * 40 + (b - a) * 686, 820, 'x'))}, (8, (391, 630, 906, 1141)[3 - r], 176, 90, 32)), lo=(2, 1, 1), re=(.003, .003), shape=wb)
    return o


# ---------- 草繩 ----------
RR = .0080
def ringc(k): c, a = PUT[k], CAPR['T' if k == 'S' else k]; f = KS if k == 'S' else 1.; return np.array((c[0] + a[1] * f * .9, c[1] + a[2] * f * .9, c[2] + (SROPE if k == 'S' else ROPE_H[k])))
RING = {'L': (.1850, -7.7), 'R': (.1810, 8.9), 'T': (.1880, 18.6), 'S': (.0600, 4.)}           # 草繩圈半徑、繩結在正面偏右幾度
TAIL = {'T0': [(714, 84), (717, 105), (718, 130), (720, 158), (722, 187)], 'T1': [(724, 82), (733, 103), (744, 128), (751, 155), (757, 194)], 'T2': [(721, 88), (728, 128), (733, 160), (732, 195), (729, 232), (727, 264)], 'T3': [(727, 86), (738, 122), (746, 160), (747, 200), (744, 245), (742, 285), (741, 318)],
        'L0': [(446, 428), (438, 445), (430, 480), (425, 510), (420, 545), (417, 592)], 'L1': [(457, 428), (460, 450), (464, 480), (467, 512), (468, 536)], 'L2': [(454, 432), (457, 470), (463, 510), (463, 550), (457, 580), (453, 606)], 'L3': [(460, 432), (463, 470), (467, 515), (464, 555), (461, 590), (465, 633)],
        'R0': [(887, 430), (888, 450), (892, 485), (895, 510), (897, 534)], 'R1': [(899, 429), (907, 446), (917, 480), (925, 515), (931, 552)], 'R2': [(894, 434), (899, 470), (909, 510), (914, 550), (911, 590), (908, 618)], 'R3': [(898, 434), (905, 470), (916, 512), (920, 555), (917, 600), (914, 664)]}
def out_r(k, z, th):
    """離罈身中心軸多遠才不會插進葉子或罈身：z＝比草繩圈低多少（正數）；th＝哪個方向。"""
    a, r, h = shell(k); q = (np.abs(wd(a - th)) < 2.6) & (np.abs(h - z) < .006); return max(float(np.interp(ROPE_H[k] - z, body(k).h, body(k).r)) + .003, float(r[q].max()) + .0010 if q.any() else 0.)
def twine(p, r, ph):
    """一條繩尾拆成兩股：繞著中線轉，愈到尾巴愈鬆。"""
    p = np.array(p, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; u = np.linspace(0, s[-1], max(6, int(s[-1] / .007))); P = np.stack([np.interp(u, s, p[:, i]) for i in range(3)], 1); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); e = np.cross(d, (0, 1., 0)); e /= np.linalg.norm(e, axis=1, keepdims=True); f = np.cross(d, e); a = 2 * PI * u / .060 + ph; k = r * (.56 + .30 * sm(u, s[-1] - .045, s[-1])) * sm(u, -.01, .02); q = (e * np.cos(a)[:, None] + f * np.sin(a)[:, None]) * k[:, None]; return [[tuple(x) for x in P + q], [tuple(x) for x in P - q]]
def rope_paths():
    """{名字: (點, 半徑)}：三圈草繩、繩結、垂下來的繩尾（大罈的是兩股鬆鬆絞著，A、B）。"""
    TR = RR * .90
    o = {}
    for k, (R, a0) in RING.items():
        c = ringc(k); th = np.radians(np.linspace(0, 360, 38 if k != 'S' else 20)[:-1] + a0); r = RR if k != 'S' else .0042; o['Ring' + k] = ([(c[0] + (R + .0018 * math.sin(3 * q + 1)) * math.sin(q), c[1] - (R + .0018 * math.sin(3 * q + 1)) * math.cos(q), c[2] + r * .30 * math.sin(2 * q + 2)) for q in th], r)
        f = 1. if k != 'S' else .52; n = np.array((math.sin(math.radians(a0)), -math.cos(math.radians(a0)), 0)); e = np.array((-n[1], n[0], 0)); z = np.array((0, 0, 1.)); m = c + n * (R + r * 1.0)
        for i, (u, v, a, b, off) in enumerate(((e * .80 + z * .60, n, .0178, .0142, 0.), (e * .80 - z * .60, n, .0172, .0156, .0016), (z, n * .9 + e * .3, .0180, .0118, -.0020))): o[f'Knot{k}{i}'] = ([tuple(m + (u * a * math.cos(q) + v * b * math.sin(q) + n * off + e * .0016 * math.sin(2 * q + i)) * f) for q in np.linspace(0, 2 * PI, 14)[:-1]], .0078 * f)
    for n, q in TAIL.items():
        k = n[0]; c = PUT[k]; z0 = ringc(k)[2]; q = np.array(q, float); x, z = fx(q[:, 0]), fz(q[:, 1]); s = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]; m = max(6, int(s[-1] / .016)); u = np.linspace(0, s[-1] - .031, m); x, z = np.interp(u, s, x), np.interp(u, s, z); y = []; far = 0.
        for i in range(m): r = out_r(k, max(z0 - z[i], 0), math.degrees(math.asin(np.clip((x[i] - c[0]) / .28, -1, 1)))) + TR * (1.15 if n[1] in '01' else 1.75); far = max(r, far - .10 * (u[i] - u[i - 1] if i else 0)); d = x[i] - c[0]; rr = far + (RING[k][0] + RR * 1.6 - far) * (1. if i == 0 else 0.); z[0] = z0 - .004; y.append(c[1] - math.sqrt(max(rr * rr - d * d, .0004))); z[i] += .061 * (.29 - .10) * min(1, i / 3)
        [o.__setitem__(f'Tail{n}{h}', (q, TR * .60)) for h, q in zip('AB', twine(list(zip(x.tolist(), y, z.tolist())), TR, sum(map(ord, n)) * 1.7))]
    c = PUT['T']; q = []
    for a, p in ((-93, 82), (-93, 86), (-93, 94), (-93, 105), (-92.5, 120), (-92, 138), (-91.5, 156), (-91, 172), (-90.5, 188), (-90, 203)): r = max(out_r('T', ringc('T')[2] - float(fz(p)), a) + TR * 1.15, q[-1][3] - .001) if len(q) > 1 else (.189, .205)[len(q)]; q.append((c[0] + r * math.sin(math.radians(a)), c[1] - r * math.cos(math.radians(a)), float(fz(p)), r))
    [o.__setitem__(f'TailT9{h}', (x, TR * .60)) for h, x in zip('AB', twine([x[:3] for x in q], TR, .4))]
    c = PUT['S']; g = ringc('S'); o['TailS0'] = ([(g[0] + .001, g[1] - .0665, g[2] - .006), (g[0] - .004, g[1] - .0800, g[2] - .022), (g[0] - .006, g[1] - .0880, g[2] - .040)], .0036); o['TailS1'] = ([(g[0] + .006, g[1] - .0665, g[2] - .006), (g[0] + .011, g[1] - .0800, g[2] - .020), (g[0] + .015, g[1] - .0870, g[2] - .034)], .0036); return o
def frays(seed=6):
    """繩尾散開的草絲：[[(點, 粗細)…]…]。"""
    import random
    rd = random.Random(seed); it = []
    for n, (p, r) in rope_paths().items():
        if n[:4] != 'Tail': continue
        e = np.array(p[-1]); d = e - np.array(p[-2]); d /= np.linalg.norm(d); u = np.cross(d, (0, 1., 0)); u /= np.linalg.norm(u); w = np.cross(d, u); m = 9 if n[4] != 'S' else 6; f = r / .0069 * (1.45 if n[4] != 'S' else 1.)
        for i in range(m):                                                               # 一撮一撮往外鬆開、尖端再彎一點
            a = i * 2.4; k = math.sqrt((i + .5) / m); o_ = u * math.cos(a) + w * math.sin(a); q = o_ * r * k * .92; L = rd.uniform(.024, .044) * f; g = (u * math.cos(a) + w * math.sin(a) * .6) * k * rd.uniform(.0015, .0085) * f + u * rd.uniform(-.003, .003) * f; it.append([(e + q - d * .006, .0017 * f), (e + q + g * .35 + d * L * .5, .0014 * f), (e + q + g + d * L, .0006 * f)])
    return it



if __name__ == '__main__' and 'plates' in sys.argv:                                          # 先把攤平圖算好存起來（可以分幾個一起跑）
    for k in sys.argv[sys.argv.index('plates') + 1].split(','): d = plate(k); print(k, {n: v.shape for n, v in d.items()}, 'h' in d and np.percentile(d['h'], (1, 50, 99)).round(5), flush=True)
if __name__ == '__main__' and 'strips' in sys.argv:
    out = sys.argv[sys.argv.index('strips') + 1]
    for j in sys.argv[sys.argv.index('strips') + 2].split(','):
        if j[0] == 'k': o, L = skirt(j[1]); m = np.arange(len(o))[:, None] / 1400 < L[None]; PP.write(np.concatenate([o * (.25 + .75 * m[..., None]), capstrip(j[1])[0][::-1][:, np.arange(o.shape[1]) % 1616]], 0), os.path.join(out, f'strip_{j}.png')); print(j, o.shape, '葉長', np.percentile(L, (0, 10, 50, 90, 100)).round(3), flush=True); continue
        P = body(j); o, g = wrap(P, SRC[j], tone=PLAIN if j == 'P' else TONE, up=j[0] != 'E'); PP.write(np.concatenate([o[::-1], np.repeat(g[::-1, :, None], 3, 2)], 0), os.path.join(out, f'strip_{j}.png')); print(j, o.shape, 'S', round(P.S, 3), 'H', round(P.H, 3), flush=True)
