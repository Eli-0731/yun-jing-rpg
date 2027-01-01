"""wood_photo.py：GD07b 木拴馬樁 v002 的形體和材質。樁身輪廓、頂端的木刺、裂縫、樹節照放大參考圖（art/references/GD07/hi/wood_*_bare.png，拿掉鐵件的四個方向）雕，顏色用同一批圖投影；
鐵箍、鉚釘、扣環、鐵環另外雕，用鐵鏽底圖。單位公尺，正面 −Y（鐵環那一面），z = 0 是地面。雕刻工具在 kit/clay_sdf.py，投影在 photo_proj.py。"""
import bpy, math, os
import numpy as np
import clay_sdf as C
import photo_proj as PP
import stone_photo as S2
from clay_sdf import Vol, sm, smin, smax, cr, vnoise, blur, F
REF, CACHE = S2.REF, S2.CACHE; PI = math.pi; H = 1.300


# ---------- GD07b 木拴馬樁：木頭 ----------
class Side:
    """一個方向的圖：一列一列量左右輪廓，投影時照輪廓的比例對（四張圖的輪廓差一點也不會沾到白底）。sg＝圖往右是哪一軸的正負；fr＝(左, 右)：這一列以上是木刺，輪廓用這一列的往上直直接。"""
    def __init__(s, f, nm, ax, sg, d, fr):
        s.v = v = PP.View(os.path.join(REF, 'GD07', 'hi', f + '.png'), (1, 0, 0, 0), (0, 1, 0, 0), d, cf=(nm, s.uv), clean=True); k = v.k; r = np.flatnonzero(k.mean(1) > .02); s.y0, s.y1 = r[0], r[-1]; s.S = (s.y1 - s.y0) / H; s.ax, s.sg = ax, sg
        L, R = np.full(v.h, np.nan), np.full(v.h, np.nan)
        for y in range(s.y0, s.y1 + 1):
            q = np.flatnonzero(k[y])
            if len(q): L[y], R[y] = q[0], q[-1]
        c = np.flatnonzero(k.any(0)); s.top = np.interp(np.arange(v.w), c, np.argmax(k[:, c], 0)); e = PP.box(k.astype(F), 2, 1)[..., None]; e = np.clip(e * 2 - 1, 0, 1); v.a = v.a * e + PP.box(v.a, 6, 2) * (1 - e); v.tint = True
        l = v.a @ np.array((.3, .59, .11), F); m, b = PP.box(l, 7), PP.box(l, 55); up = 1 - sm(np.arange(v.h), 235, 290); v.a = np.clip(v.a * (1 + (np.clip((b / np.maximum(m, .02)) ** .75, .6, 2.2) - 1) * up[:, None])[..., None], 0, 1).astype(F); v.lum = v.a @ np.array((.3, .59, .11), F)      # 頂端木刺的明暗攤平：亮暗交給真的形狀，只留木紋
        L[:fr[0]] = np.nan; R[:fr[1]] = np.nan; L[s.y1 - 26:] = np.nan; R[s.y1 - 26:] = np.nan; i = np.arange(v.h); g = lambda a: PP.box(np.interp(i, i[np.isfinite(a)], a[np.isfinite(a)])[:, None].astype(F), 6, 2)[:, 0]; s.L, s.R = g(L), g(R); b = slice(int(s.y1 - .75 * s.S), int(s.y1 - .25 * s.S)); s.cx = float((s.L[b] + s.R[b]).mean() / 2); print('SIDE', f, 'px/m', round(s.S), '中線', round(s.cx), '半寬', round(float((s.R[b] - s.L[b]).mean() / 2 / s.S), 4), flush=True)
    def span(s, z):
        """高度 z 那一圈在這個軸上的範圍（公尺）。"""
        y = s.y1 - np.asarray(z) * s.S; i = np.arange(s.v.h); a, b = (np.interp(y, i, s.L) - s.cx) / s.S, (np.interp(y, i, s.R) - s.cx) / s.S; return (a, b) if s.sg > 0 else (-b, -a)
    def uv(s, P):
        z = P[:, 2]; a, b = s.lo_hi(z); t = (P[:, s.ax] - a) / (b - a); t = t if s.sg > 0 else 1 - t; y = s.y1 - z * s.S; i = np.arange(s.v.h); l, r = np.interp(y, i, s.L), np.interp(y, i, s.R); return np.stack([l + t * (r - l), y, z * 0], 1)
    def at(s, px, py):
        """圖上一點 → (這個軸的座標, z)。"""
        return s.sg * (np.asarray(px, float) - s.cx) / s.S, (s.y1 - np.asarray(py, float)) / s.S


# 頂端一根根的木刺：每張圖上面對鏡頭那一排，(x 像素, 半寬, 尖端 y)
TIP = dict(f=[(385, 9, 126), (408, 9, 112), (427, 11, 99), (462, 14, 65), (486, 8, 139), (517, 10, 113), (533, 7, 118), (553, 9, 72), (571, 9, 47), (596, 8, 51), (614, 10, 18)],
           l=[(424, 9, 160), (444, 9, 130), (464, 11, 105), (487, 11, 80), (506, 9, 64), (534, 10, 53), (557, 9, 124), (569, 6, 148), (592, 9, 103), (621, 8, 78)],
           b=[(402, 9, 26), (431, 12, 40), (466, 13, 57), (503, 6, 157), (536, 6, 176), (548, 10, 62), (568, 10, 78), (592, 12, 105), (618, 8, 104)],
           r=[(414, 9, 92), (427, 7, 112), (450, 7, 149), (468, 11, 57), (506, 9, 64), (531, 9, 84), (547, 8, 106), (569, 9, 108), (602, 8, 131)])
KNOT = dict(f=[(434, 864, 22, 1.), (615, 903, 7, .35)], l=[(441, 926, 13, .7), (552, 993, 6, .3)], b=[(467, 617, 21, 1.), (499, 988, 12, .6), (601, 1155, 12, .6)], r=[(589, 783, 26, 1.), (547, 396, 8, .4), (437, 885, 9, .4), (434, 986, 8, .35)])      # 樹節 (x, y, 半徑 像素, 凸多少)


def post_sides():
    q = dict(f=Side('wood_front_bare', 'pf', 0, 1, (0, -1, 0), (170, 70)), l=Side('wood_left_bare', 'pl', 1, -1, (-1, 0, 0), (185, 95)), b=Side('wood_back_bare', 'pb', 0, -1, (0, 1, 0), (75, 150)), r=Side('wood_right_bare', 'pr', 1, 1, (1, 0, 0), (80, 190))); z = np.linspace(-.05, H + .05, 700); i = lambda a: PP.box(a[:, None].astype(F), 4, 2)[:, 0]; E = {}
    for n, (a, b) in dict(x=('f', 'b'), y=('l', 'r')).items(): u, w = q[a].span(z), q[b].span(z); E[n] = i((u[0] + w[0]) / 2), i((u[1] + w[1]) / 2)
    for k, s in q.items(): e = E['x' if s.ax == 0 else 'y']; s.lo_hi = lambda zz, e=e: (np.interp(zz, z, e[0]), np.interp(zz, z, e[1]))
    for k, s in q.items(): s.v.M['th'] = post_rel(s, KNOT[k]); s.v.M['mo'] = np.clip(.35 + 1.4 * s.v.lum, 0, 1).astype(F)
    return q


def vbox(a, r):
    """只沿著直木紋的方向抹：裂縫連成一條，不會變成一串點。"""
    p = np.cumsum(np.pad(a, ((r + 1, r), (0, 0)), mode='edge'), 0, dtype=np.float64); return ((p[2 * r + 1:] - p[:-2 * r - 1]) / (2 * r + 1)).astype(F)


def post_rel(s, knots):
    """木頭表面的高低（公尺）：木紋、直裂縫（越黑越深）、樹節鼓起來、腳邊的泥疙瘩。"""
    v = s.v; L, hp = v.lum, v.M['hp']; X, Y = np.arange(v.w, dtype=F)[None, :], np.arange(v.h, dtype=F)[:, None]; mud = sm(Y, 1080, 1280); d = PP.box(L, 9) - PP.box(L, 1, 1); d = d * mud + vbox(d, 9) * (1 - mud); ck = sm(d, .055, .15); dk = 1 - sm(vbox(PP.box(L, 1, 1), 9), .06, .18); hp = hp * mud + (.35 * hp + .75 * vbox(hp, 9)) * (1 - mud); ck = PP.box(ck, 1, 1) * 1.3; h = hp * (.011 + .010 * mud) - ck * (.0045 * (1 - .5 * mud)) - dk * sm(d, .05, .12) * .008 * (1 - mud)
    big = PP.box(L, 5) - PP.box(L, 34); h = h + big * .012 * mud
    for x, y, r, a in knots: q = np.hypot((X - x), (Y - y) * .85); h = h + a * (.0115 * np.exp(-(q / (r * 2.1)) ** 2) + .0030 * (1 - sm(q, r * .86, r * 1.06)) - .0030 * np.exp(-((q - r * 1.12) / 2.6) ** 2))
    return h.astype(F)


def post_top(v, q, E, seed=5, fine=1.):
    """頂端：外圈每根木刺照圖上的位置和高度，尖、窄、往下變寬，中間是細縫；裡面一根根長到四張圖剪影的高度（左後低、右前高），前半中間爛成一個洞、洞後面留一根高的。fine＝細木纖維的參差（低模不要）。回傳每個 (x, y) 的高度。"""
    r_ = np.random.default_rng(seed); X, Y = v.x[:, None], v.y[None, :]; ax, bx, ay, by = (float(np.interp(1.16, *a)) for a in E); cx, cy, a_, b_ = (ax + bx) / 2, (ay + by) / 2, (bx - ax) / 2, (by - ay) / 2; T = np.full((len(v.x), len(v.y)), 1.10, F); G = np.full(T.shape, 9., F); n1 = vnoise([len(v.x), len(v.y), 1], v.h, .011, seed, 3, .6)[..., 0] - .5; hull = np.full(T.shape, 9., F)
    for k in 'fblr':
        o = q[k]; w = v.x if o.ax == 0 else v.y; h_ = (o.y1 - PP.box(np.interp(o.cx + o.sg * w * o.S, np.arange(o.v.w), o.top)[:, None].astype(F), 1, 1)[:, 0]) / o.S + .0015; hull = np.minimum(hull, h_[:, None] if o.ax == 0 else h_[None, :])
    at = lambda c: float(hull[np.clip(int((c[0] - v.lo[0]) / v.h), 0, T.shape[0] - 1), np.clip(int((c[1] - v.lo[1]) / v.h), 0, T.shape[1] - 1)])
    def tip(c, nr, w, wr, z, out=0.):
        """c 尖端、nr 朝外、w 半寬、wr 厚；out＝尖端縮在裡面時，往外一直連到樹皮的長度（整根斜著靠過去）。"""
        nonlocal T, G
        u, m = (X - c[0]) * -nr[1] + (Y - c[1]) * nr[0], (X - c[0]) * nr[0] + (Y - c[1]) * nr[1]; m = np.where(m > out, (m - out) * .8, np.where(m > 0, 0, -m)); a, b = np.abs(u + .0035 * n1) / w, m / wr; e = np.hypot(a, b); T = np.maximum(T, z - .030 * a ** 1.2 - .020 * b ** 1.5 - .16 * np.clip(e - 1.1, 0, None)); G = np.minimum(G, np.maximum(a, b * .8))
    g = .0215                                                                             # 裡面的：每 2.1 公分一根，尖端比剪影低 0～2.4 公分
    for ii in range(-6, 7):
        for jj in range(-6, 7):
            c = np.array((cx + (ii + r_.uniform(-.32, .32) + (jj % 2) * .5) * g, cy + (jj + r_.uniform(-.32, .32)) * g)); t = np.hypot((c[0] - cx) / a_, (c[1] - cy) / b_)
            if t > .72 or np.hypot((c[0] - PIT[0]) / (PIT[2] + .008), (c[1] - PIT[1]) / (PIT[3] + .006)) < 1: continue
            a = r_.uniform(0, 2 * PI); tip(c, (math.cos(a), math.sin(a)), r_.uniform(.009, .013), r_.uniform(.010, .015), at(c) - r_.uniform(0, .024))
    tip((.006, -.020), (0, 1.), .0135, .012, 1.293); tip((-.006, -.024), (0, 1.), .0085, .010, 1.268)      # 洞後面那根最高的
    e = np.hypot((X - PIT[0]) / PIT[2], (Y - PIT[1]) / PIT[3]) + .35 * n1; T = np.minimum(T, 1.105 + .06 * n1 + .20 * sm(e, .80, 1.35))
    for k, L in TIP.items():
        s = q[k]
        for px, w, py in L:
            u, z = s.at(px, py); t = (u - (cx if s.ax == 0 else cy)) / (a_ if s.ax == 0 else b_)
            if abs(t) > .86: continue
            c = math.sqrt(1 - t * t) * (-1 if k in 'fl' else 1); d = np.array((t, c) if s.ax == 0 else (c, t)); nr = np.array(dict(f=(0., -1.), b=(0., 1.), l=(-1., 0.), r=(1., 0.))[k]); p, out, w_ = np.array((cx + d[0] * a_, cy + d[1] * b_)) - nr * .008, 0., w / s.S * 1.12
            while at(p) < z - .002 and out < .110: p = p - nr * .002; out += .002              # 側面圖說外緣矮、正面圖說這根很高：尖端順著看的方向往裡縮，整根斜著連到外緣
            z = min(z, at(p)); tg = np.array((-nr[1], nr[0])); tip(p, nr, w_, .017, z, out)
            for sg in (-1, 1): q_ = r_.uniform(.45, .75); tip(p + tg * sg * w_ * q_ - nr * r_.uniform(0, .004), nr, w_ * .55, .012, z - r_.uniform(.010, .026), out)      # 旁邊再裂出兩小根
    T = np.minimum(T, hull + .004 - .024 * np.clip(G, 0, 1.3) ** 1.2)                                # 被剪影切到的地方，縫還是要留著
    if fine:                                                                                # 斷口的細木纖維：每束 6 公釐，高低差 1 公分
        c_ = .0062; I, J = np.floor((X - v.lo[0]) / c_).astype(int), np.floor((Y - v.lo[1]) / c_).astype(int); ni, nj = int(I.max()) + 3, int(J.max()) + 3; ox, oy, oz = (r_.random((ni + 1, nj + 1)) for _ in range(3)); bd, bz = np.full(T.shape, 9.), np.zeros(T.shape)
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1): i, j = np.clip(I + di, 0, ni), np.clip(J + dj, 0, nj); d = np.hypot(X - v.lo[0] - (I + di + .2 + .6 * ox[i, j]) * c_, Y - v.lo[1] - (J + dj + .2 + .6 * oy[i, j]) * c_); m = d < bd; bd = np.where(m, d, bd); bz = np.where(m, oz[i, j], bz)
        T = T + (fine * sm(T, 1.115, 1.15) * (.005 - .0105 * bz - .0050 * np.clip(bd / (c_ * .6), 0, 1.3) ** 1.5)).astype(F)
    return T.astype(F), (cx, cy)


PIT = (.002, -.066, .046, .027)                                                         # 爛空的洞：中心 x、y，半寬、半深（公尺）


def post_body(h=.0017, frs=1.):
    q = post_sides(); z = np.linspace(-.05, H + .05, 700); E = [(z, a) for s in ('f', 'l') for a in q[s].lo_hi(z)]; v = Vol((-.135, -.135, 0), (.135, .125, 1.302), h); X, Y = v.x[:, None, None], v.y[None, :, None]; e = [np.interp(v.z, *a).astype(F) for a in E]; cx, a = (e[0] + e[1]) / 2, (e[1] - e[0]) / 2; cy, b = (e[2] + e[3]) / 2, (e[3] - e[2]) / 2; p = PW
    tx, ty = np.abs(X - cx) / a, np.abs(Y - cy) / b; ro = (tx ** p + ty ** p) ** (1 / p) + 1e-6; r = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2); fib = vnoise([len(v.x), len(v.y), 1], h, .010, 9, 3, .6) - .5; mud = vnoise(v.n, h, .045, 12, 3, .55) - .5; low = 1 - sm(v.z, .10, .36); fine = vnoise([len(v.x), len(v.y), 1], h, .0046, 10, 2, .5) - .5; v.d = (r * (1 - 1 / ro) * .96 - .0030 * fib - .011 * mud * low - .0050 * fine * sm(v.z, 1.09, 1.13)).astype(F); del tx, ty, ro, r
    el = ((np.abs(X - CX) / AX) ** PW + (np.abs(Y - CY) / BY) ** PW) ** (1 / PW); w = (sm(v.z, BZ[0] - .012, BZ[0] - .001) * (1 - sm(v.z, BZ[1] + .002, BZ[1] + .055)))[None, None, :]; v.d = v.d + (w * np.clip((el - 1) * .112 + .0045 - v.d, 0, .03)).astype(F)      # 鐵箍勒著的地方不超出去
    T, c = post_top(v, q, E, fine=frs); g = np.gradient(T, h); k = 1 / np.sqrt(1 + np.minimum(g[0] ** 2 + g[1] ** 2, 90)); top = ((v.z[None, None, :] - T[..., None]) * k[..., None]).astype(F); v.d = smax(v.d, top, .003); v.d = np.maximum(v.d, -v.z[None, None, :])
    zz = v.z[None, None, :]; x0 = np.interp(zz, (.98, 1.03, 1.15, 1.30), (-.012, -.009, -.005, -.003)); w = np.interp(zz, (.985, 1.03, 1.15, 1.21, 1.30), (.0005, .0030, .0075, .0090, .013)); dp = np.interp(zz, (.985, 1.05, 1.15, 1.3), (.006, .026, .060, .075)); v.d = smax(v.d, -np.maximum(np.abs(X - x0 - .0025 * np.sin(zz * 60)) - w, e[3][None, None, :] - dp - Y).astype(F), .002)      # 背面從頂上裂下來的那道大縫
    W_ = np.array([(0, -1, 0), (-1, 0, 0), (0, 1, 0), (1, 0, 0)], float).T; tv = post_topview(c); vs = [q[s].v for s in 'flbr'] + [tv]
    def wf(P, n):
        w = np.clip(n @ W_, 0, 1) ** (6 + 10 * sm(P[:, 2:3], 1.06, 1.12)); r2 = np.hypot((P[:, 0] - PIT[0]) / PIT[2], (P[:, 1] - PIT[1]) / PIT[3]); t = np.maximum(sm(P[:, 2], 1.08, 1.10) * (1 - sm(r2, .95, 1.25)), sm(P[:, 2], 1.10, 1.13) * sm(n[:, 2], .60, .92)); w = w / np.maximum(w.sum(1, keepdims=True), 1e-6) * (1 - t)[:, None]; return S2.norm_w(np.concatenate([w, t[:, None]], 1))
    return v, vs, wf


def post_topview(c):
    """從上面看的圖：前面（−y）在下。"""
    f = os.path.join(REF, 'GD07', 'hi', 'wood_top.png'); a = PP.read(f); k = PP.inside(a); ys, xs = np.nonzero(k); S = (xs.max() - xs.min() + ys.max() - ys.min()) / 2 / .236; x0, y0 = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    def uv(P):
        """圖上的洞在正中間，模型的洞偏前面：洞裡的點對到圖的洞，其他的點往外推，落在木頭斷面上。"""
        x, y = P[:, 0] - c[0], P[:, 1] - c[1]; r = np.hypot(x, y) + 1e-6; k = (.062 + r * .46) / r; e = np.hypot((P[:, 0] - PIT[0]) / PIT[2], (P[:, 1] - PIT[1]) / PIT[3]) < 1.12; X = np.where(e, (P[:, 0] - PIT[0]) * .8, x * k); Y = np.where(e, (P[:, 1] - PIT[1]) * 1.2, y * k); return np.stack([x0 + X * S, y0 - Y * S, r * 0], 1)
    v = PP.View(f, (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1), cf=('pt', uv), clean=True); v.M['th'] = v.M['hp'] * .006; v.M['mo'] = np.ones_like(v.lum); print('TOP px/m', round(S), flush=True); return v


# ---------- 鐵件 ----------
AX, BY, CX, CY, BZ = .1205, .1088, .0, .0065, (1.0139, 1.0945)                             # 鐵箍：外緣半徑（正面、側面）、中心、上下緣（wood_front.png、wood_left.png 量的，1154 像素一公尺）
RC, RR, RT = (.0074, -.1153, .9142), .0782, .0150                                        # 鐵環：圓心、半徑、粗細


PW, RIV = 2.35, (-47, 52, -101, 101, 137, -137)                                          # 斷面方的程度；鉚釘的角度（0＝正面）


def band_at(deg):
    """鐵箍外面、從正面往右轉 deg 度的那一點和朝外的方向。"""
    q = math.radians(deg); x, y = math.sin(q), -math.cos(q); r = 1 / ((abs(x) / AX) ** PW + (abs(y) / BY) ** PW) ** (1 / PW); nr = np.array((math.copysign(abs(x) ** (PW - 1) / AX ** PW, x), math.copysign(abs(y) ** (PW - 1) / BY ** PW, y), 0)); return np.array((CX + r * x, CY + r * y, 1.0530)), nr / np.linalg.norm(nr)


HOOK = [(-.082, 1.0600), (-.104, 1.0640), (-.1245, 1.0610), (-.1385, 1.0450), (-.1425, 1.0200), (-.1390, .9950), (-.1290, .9760), (-.1120, .9655), (-.0920, .9640), (-.0720, .9680)]      # 扣環的中線（y, z）


def iron(h=.0017):
    """鐵箍（一圈扁鐵、六顆鉚釘）、彎成一圈的厚扣環、粗鐵環。"""
    v = Vol((-.136, -.166, .806), (.136, .130, 1.104), h); X, Y, Z = v.x[:, None, None], v.y[None, :, None], v.z[None, None, :]; n = v.n; hew = vnoise(n, h, .030, 5, 3, .55) - .5; fine = vnoise(n, h, .0075, 6, 3, .6) - .5
    d = np.hypot(X - CX, Y - CY); d = d * (1 - 1 / (((np.abs(X - CX) / AX) ** PW + (np.abs(Y - CY) / BY) ** PW) ** (1 / PW) + 1e-6)) * .97; t = .0135; zc, hz = (BZ[0] + BZ[1]) / 2, (BZ[1] - BZ[0]) / 2; wob = .0014 * np.sin(np.arctan2(X, -Y) * 3 + .8)
    v.d = smax(np.broadcast_to(np.maximum(d, -d - t), n).astype(F), np.broadcast_to(np.abs(Z - zc - wob) - hz, n).astype(F), .0050)
    for a in RIV:                                             # 鉚釘：半徑 1.55 公分的扁圓頭
        c, nr = band_at(a); tg = np.array((nr[1], -nr[0], 0)); v.ell(c - nr * .0010, (.0158, .0092, .0158), .0015, R=[tg, nr, (0, 0, 1)])
    dist, _ = C.line2(Y[0], Z[0], cr(HOOK, 5))
    v.d = smin(v.d, smax((np.abs(X - RC[0]) - .0195 - .0010 * np.sin(Z * 90)).astype(F), np.broadcast_to((dist - .0112)[None], n).astype(F), .0075), .0035)
    tl = math.radians(4); y1, z1 = Y - RC[1], Z - RC[2]; x1 = X - RC[0]; yy, zz = y1 * math.cos(tl) + z1 * math.sin(tl), -y1 * math.sin(tl) + z1 * math.cos(tl); ring = np.hypot(np.hypot(x1, zz) - RR, yy) - RT * (1 + .05 * np.sin(np.arctan2(x1, zz) * 5 + 1.)); v.d = np.minimum(v.d, ring.astype(F)); v.d = v.d - (.0022 * hew + .0012 * fine).astype(F); return v


# ---------- 低模：照路徑掃出來的鐵件（鐵環、鍊子、扣帶），面數省、輪廓圓 ----------
class Low:
    def __init__(s): s.v, s.f = [], []
    def sweep(s, P, U, W, prof, closed=False):
        """P＝路徑上的點，U、W＝每個點的截面兩軸，prof＝截面（一圈的點）。"""
        P, U, W = (np.asarray(a, float) for a in (P, U, W)); prof = np.asarray(prof, float); m, k, n = len(P), len(prof), len(s.v); s.v += [tuple(P[i] + U[i] * a + W[i] * b) for i in range(m) for a, b in prof]
        for i in range(m if closed else m - 1): s.f += [(n + i * k + j, n + i * k + (j + 1) % k, n + (i + 1) % m * k + (j + 1) % k, n + (i + 1) % m * k + j) for j in range(k)]
        if not closed: s.f += [tuple(range(n, n + k))[::-1], tuple(range(n + (m - 1) * k, n + m * k))]
    def ring(s, c, A, B, R, r, nu=22, nv=8):
        """圓環：在 A、B 兩軸的平面上。"""
        t = np.arange(nu) / nu * 2 * PI; A, B = np.array(A, float), np.array(B, float); U = np.cos(t)[:, None] * A + np.sin(t)[:, None] * B; q = np.arange(nv) / nv * 2 * PI; s.sweep(np.array(c) + U * R, U, np.tile(np.cross(A, B), (nu, 1)), np.stack([np.cos(q), np.sin(q)], 1) * r, True)
    def link(s, c, A, hl, R, r, nv=6, na=4):
        """鍊節：長圓環，直的方向是 z，A＝寬的方向；hl＝直段的一半，R＝兩頭半圓的半徑。"""
        A, Z = np.array(A, float), np.array((0, 0, 1.)); P, U = [], []
        for sg in (1, -1):
            for i in range(na + 1): t = PI * i / na; u = (A * math.cos(t) + Z * math.sin(t)) * sg; P.append(np.array(c) + Z * hl * sg + u * R); U.append(u)
        q = np.arange(nv) / nv * 2 * PI; s.sweep(P, U, np.tile(np.cross(A, Z), (len(P), 1)), np.stack([np.cos(q), np.sin(q)], 1) * r, True)
    def dome(s, c, nr, r, h, nu=10):
        """鉚釘頭：扁圓頂。"""
        nr = np.array(nr, float); u = np.cross(nr, (0, 0, 1.) if abs(nr[2]) < .9 else (1., 0, 0)); u /= np.linalg.norm(u); w = np.cross(nr, u); n = len(s.v); c = np.array(c, float)
        for a, b in ((1.02, -.25), (.93, .45), (.55, .88)): s.v += [tuple(c + (u * math.cos(t) + w * math.sin(t)) * r * a + nr * h * b) for t in np.arange(nu) / nu * 2 * PI]
        s.v.append(tuple(c + nr * h)); s.f += [(n + i * nu + j, n + i * nu + (j + 1) % nu, n + (i + 1) * nu + (j + 1) % nu, n + (i + 1) * nu + j) for i in range(2) for j in range(nu)] + [(n + 2 * nu + j, n + 2 * nu + (j + 1) % nu, n + 3 * nu) for j in range(nu)]
    def obj(s, name):
        import bmesh
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4]); b.to_mesh(me); b.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def fold(name, file, ax, S, box_, off=(0., 0.)):
    """看不到的方向（鐵件側邊、上下面）：拿同一張圖上一塊乾淨的地方，來回翻著鋪。ax＝用世界座標哪兩軸；box_＝那塊的範圍（像素）。"""
    x0, y0, x1, y1 = box_; f_ = lambda q, a, b: a + np.abs((q - a) % (2 * (b - a)) - (b - a)); d = [0., 0., 0.]; d[3 - ax[0] - ax[1]] = 1.
    return PP.View(file, (1, 0, 0, 0), (0, 1, 0, 0), d, cf=(name, lambda P: np.stack([f_(P[:, ax[0]] * S + off[0] + x0, x0, x1), f_(P[:, ax[1]] * S + off[1] + y0, y0, y1), P[:, 0] * 0], 1)), full=False, clean=True)


# ---------- GD40a 客棧招牌 ----------
SW, SH, ST = 1.600, .6654, .118                                                         # 寬、高、厚
SX, STOP, RZ, RC2, RB = .508, .720, .7406, .0563, .0127                                 # 吊環的左右位置、扣帶頂、環心高、環半徑、環粗
LZ = [(.7990, .0280)] + [(.8346 + .0416 * k, .0340) for k in range(5)]                    # 鍊節：中心高、半長（第一節扣著鐵環，短一點）
LW, LR = .0207, .0066                                                                   # 鍊節半寬、鐵線半徑
SFI, SBI = (124, 302, 1411, 743), (116, 282, 1418, 733)                                   # 正面、背面圖上，框的內緣（像素）


def sign_views():
    h = os.path.join(REF, 'GD40', 'hi'); f = PP.View(h + '/sign_front.png', (928.8, 0, 0, 767.), (0, 0, -928.8, 832.), (0, -1, 0), clean=True); b = PP.View(h + '/sign_back.png', (-940., 0, 0, 767.), (0, 0, -948.3, 823.), (0, 1, 0), clean=True)
    e = PP.View(h + '/sign_side.png', (0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0), clean=True); q = np.flatnonzero(e.k.mean(0) > .5); r = np.flatnonzero(e.k[:, int(q.mean())]); xc, S, yb, Sz = (q[0] + q[-1]) / 2, (q[-1] - q[0]) / ST, r[-1], (r[-1] - r[0]) / SH; print('SIGN SIDE', q[0], q[-1], r[0], r[-1], round(S), round(Sz), flush=True); mk = lambda sg: PP.View(h + '/sign_side.png', (0, S * sg, 0, xc), (0, 0, -Sz, yb), (sg, 0, 0), clean=True)
    lo_, hi_ = r[0] + .22 * (r[-1] - r[0]), r[-1] - .10 * (r[-1] - r[0]); fd = lambda x, o: lo_ + np.abs((x * Sz + o) % (2 * (hi_ - lo_)) - (hi_ - lo_)); lg = lambda nm, sg, o: PP.View(h + '/sign_side.png', (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, sg), cf=(nm, lambda P: np.stack([xc + sg * P[:, 1] * S, fd(P[:, 0], o), P[:, 0] * 0], 1)), clean=True)      # 上下兩條長邊：側邊的直木紋轉 90° 來回接
    vs = [f, b, mk(1), mk(-1), lg('stop', 1, 90.), lg('sbot', -1, 400.)]
    for v, I in ((f, SFI), (b, SBI)): v.M['th'], v.M['tc'], v.M['mo'] = sign_rel(v, I)
    for v in vs[2:]: v.M['th'] = v.M['hp'] * .010 - .0035 * sm(PP.box(v.lum, 11) - PP.box(v.lum, 1), .09, .22); v.M['mo'] = np.ones_like(v.lum); v.M['tc'] = np.zeros_like(v.lum)
    return vs


def sign_rel(v, I):
    """正面（背面）的高低圖：回紋的底凹 4.5 公釐、木板縫、裂縫往下刻，紅漆比木頭高一層。回傳（公尺，往外為正）和材質用的「裸木」遮罩。"""
    L = v.lum; a = v.a; X, Y = np.arange(v.w, dtype=F)[None, :], np.arange(v.h, dtype=F)[:, None]; q = np.nonzero(v.k); y0, y1, x0, x1 = q[0].min(), q[0].max(), q[1].min(), q[1].max(); step = lambda d: np.clip(d / 2 + .5, 0, 1); ins = lambda r: step(np.minimum(np.minimum(X - r[0], r[2] - X), np.minimum(Y - r[1], r[3] - Y))); pan = ins(I); belt = ins((x0 + 27, y0 + 17, x1 - 27, y1 - 17)) * (1 - ins((I[0] - 9, I[1] - 9, I[2] + 9, I[3] + 9)))
    rec = sm(PP.box(sm(PP.box(L, 14) - PP.box(L, 1, 1), -.006, .040), 1, 1), .34, .66); red = sm((a[..., 0] - a[..., 1]) / (a[..., 0] + .03), .30, .42) * pan; ck = sm(PP.box(L, 8) - PP.box(L, 1, 1), .075, .17) * (1 - belt); H_ = -.0045 * rec * belt + v.M['hp'] * (.0032 * pan + .0022 * (1 - pan)) - .0030 * ck + .0009 * PP.box(red, 1, 1)
    j = np.array([i for i in range(I[1] + 60, I[3] - 60)]); rw = PP.box(L[:, I[0] + 40:I[2] - 40].mean(1)[:, None].astype(F), 1, 1)[:, 0]; dp = PP.box(L[:, I[0] + 40:I[2] - 40].mean(1)[:, None].astype(F), 14)[:, 0] - rw; a1 = j[np.argmax(dp[j])]; j2 = j[np.abs(j - a1) > 60]; a2 = j2[np.argmax(dp[j2])]; s1, s2 = sorted((int(a1), int(a2))); print('SEAMS', os.path.basename(v.file), s1, s2, flush=True)
    cut = pan * .0060 * (np.exp(-((Y - s1) / 2.2) ** 2) + np.exp(-((Y - s2) / 2.2) ** 2)); st = pan * ((Y > s1) * (Y < s2) * -.0014 + (Y > s2) * .0006); r2 = sm(PP.box(sm(PP.box(L, 14) - PP.box(L, 1, 1), -.006, .040), 3, 1), .42, .58); return (H_ - cut + st).astype(F), (-.0045 * r2 * belt - cut * .7 + st).astype(F), np.clip(1 - .85 * PP.box(red, 1, 1), 0, 1).astype(F)


def sign_board(h=.0019, vs=None, clean=False):
    """clean＝只留回紋和木板縫的乾淨版，拿來減面當低模（面數才會用在回紋的邊上，不會浪費在木紋）。"""
    vs = vs or sign_views(); f = vs[0]; v = Vol((-SW / 2, -ST / 2, 0), (SW / 2, ST / 2, SH), h); X, Y, Z = v.x[:, None, None], v.y[None, :, None], v.z[None, None, :]; k = f.k; S = 928.8
    c = np.arange(f.w); ok = k.any(0); t = np.where(ok, np.argmax(k, 0), 0).astype(F); b = np.where(ok, f.h - 1 - np.argmax(k[::-1], 0), 0).astype(F); r = np.arange(f.h); rk = k.any(1); l_ = np.where(rk, np.argmax(k, 1), 0).astype(F); r_ = np.where(rk, f.w - 1 - np.argmax(k[:, ::-1], 1), 0).astype(F); g = lambda a, m: PP.box(np.interp(np.arange(len(a)), np.flatnonzero(m), a[m])[:, None].astype(F), 3)[:, 0]
    t, b, l_, r_ = g(t, ok), g(b, ok), g(l_, rk), g(r_, rk); px, pz = v.x * S + 767, 832 - v.z * S; zt, zb = (832 - np.interp(px, c, t)) / S, (832 - np.interp(px, c, b)) / S; xl, xr = (np.interp(pz, r, l_) - 767) / S, (np.interp(pz, r, r_) - 767) / S; d2 = np.maximum(np.maximum(v.z[None] - zt[:, None], zb[:, None] - v.z[None]), np.maximum(v.x[:, None] - xr[None], xl[None] - v.x[:, None])).astype(F)
    v.d = smax(np.broadcast_to(d2[:, None, :], v.n).astype(F), np.broadcast_to(np.abs(Y) - ST / 2, v.n).astype(F), .016)
    for I, vv, sg in ((SFI, f, -1), (SBI, vs[1], 1)):                                       # 木板比框低 2.4 公分
        xa, xb = sorted(((I[0] - 767) / vv.U[0], (I[2] - 767) / vv.U[0])); z0, z1 = (I[3] - vv.V[3]) / vv.V[2], (I[1] - vv.V[3]) / vv.V[2]; bx = np.maximum(np.maximum(np.maximum(xa - X, X - xb), np.maximum(z0 - Z, Z - z1)), ST / 2 - .024 - sg * Y); v.d = smax(v.d, -bx.astype(F), .003)
    D = np.stack([w.d for w in vs], 1); wf = lambda P, n: S2.norm_w(np.clip(n @ D, 0, 1) ** 6)
    if clean: return S2.skin(v, 'lo_src', vs, wf, None, 41, rnd=0, lump=0., thick=lambda P, n, W: PP.blend(vs, W, 'tc', P), band=(-.011, .0125))
    m = PP.node_mat('GD_SignWood', vs, CACHE, tuple(f'w{j}' for j in range(6)), gain=(.72, .70, .72), rough=(.80, .97), bump=.55, dist=.0015); return S2.skin(v, 'hi_board', vs, wf, m, 41, rnd=0, lump=.18, thick=lambda P, n, W: PP.blend(vs, W, 'th', P), band=(-.011, .0125))


def strap_path(n=9):
    """扣帶的中線（y, z）：正面貼著框往上、繞過頂上留一個拱、背面下來。"""
    y0, t = ST / 2 + .0050, STOP - .005; a = [(-y0, .5665), (-y0, .610), (-y0, .650)]; arc = [(-y0 * math.cos(q), .664 + (t - .664) * math.sin(q) ** .9) for q in np.linspace(.0, PI, n)]; return np.array(a + arc + [(-y, z) for y, z in a[::-1]])


def sign_iron(cx, seed, sg, h=.00125):
    """一邊的鐵件：扣帶＋鉚釘＋吊環＋六節鍊子。回傳高模。"""
    r = np.random.default_rng(seed); v = Vol((cx - .072, -ST / 2 - .020, .564), (cx + .072, ST / 2 + .020, 1.038), h); X, Y, Z = v.x[:, None, None] - cx, v.y[None, :, None], v.z[None, None, :]; n = v.n; big, fine = vnoise(n, h, .022, seed, 5, .55) - .5, vnoise(n, h, .0065, seed + 1, 3, .6) - .5
    P = cr(strap_path(), 6); dist, _ = C.line2(Y[0], Z[0], P); hw = .0335 - .0026 * sm(Z, .655, .668); zc = .565; pl = np.broadcast_to((dist - .0050)[None], n).astype(F); sd = np.broadcast_to(np.abs(X) - hw, n).astype(F); bt = np.broadcast_to(zc - Z, n).astype(F); e = np.maximum(np.abs(X) - hw + .011, 0), np.maximum(zc + .011 - Z, 0); cor = np.broadcast_to(np.hypot(*e) - .011, n).astype(F); v.d = smax(smax(smax(pl, sd, .003), bt, .002), cor, .002)
    for s_ in (-1, 1): v.ell((cx, s_ * (ST / 2 + .0085), .6100), (.0168, .0118, .0168), .0012)
    a = r.uniform(-.05, .05); x1, y1 = X * math.cos(a) + Y * math.sin(a), -X * math.sin(a) + Y * math.cos(a); v.d = np.minimum(v.d, (np.hypot(np.hypot(x1, Z - RZ) - RC2, y1) - RB).astype(F))
    for k, (z, hl) in enumerate(LZ):
        b = (PI / 2 if k % 2 == 0 else 0) + TW[sg][k]; u, w = X * math.cos(b) + Y * math.sin(b), -X * math.sin(b) + Y * math.cos(b); q = np.abs(np.hypot(u, np.maximum(np.abs(Z - z) - (hl - LW), 0)) - (LW - LR)); v.d = np.minimum(v.d, (np.hypot(q, w) - LR).astype(F))
    v.d = v.d - (.0011 * big + .0008 * fine).astype(F); return v


TW = {-1: (.06, -.09, .10, .05, -.12, .08), 1: (-.08, .05, -.05, .12, .07, -.10)}


def sign_iron_mat(cx, sg, name):
    """鐵件的顏色：放大圖正面、背面各投一次（左右兩組鏡射，不會一模一樣），側邊、上下面拿扣帶那塊來回鋪。"""
    f = os.path.join(REF, 'GD40', 'hi', 'sign_iron.png'); S = 2674.; Yp = lambda z: np.interp(z, (.50, .765, .8346, 1.0594), (1097 + .22 * S, 1097 - .045 * S, 782., 782 - .2248 * 2692)); cf = lambda s_: lambda P: np.stack([512.5 + s_ * (P[:, 0] - cx) * S, Yp(P[:, 2]), P[:, 0] * 0], 1); bx = (436, 1130, 588, 1330)
    vs = [PP.View(f, (1, 0, 0, 0), (0, 1, 0, 0), (0, -1, 0), cf=('ifr', cf(sg)), clean=True), PP.View(f, (1, 0, 0, 0), (0, 1, 0, 0), (0, 1, 0), cf=('ibk', cf(-sg)), clean=True), fold('isd', f, (1, 2), S, bx), fold('itp', f, (0, 1), S, bx, (60, 40))]; W = lambda P, n: S2.norm_w(np.stack([np.clip(-n[:, 1], 0, 1), np.clip(n[:, 1], 0, 1), np.abs(n[:, 0]), np.abs(n[:, 2])], 1) ** 5)
    for v in vs: v.M['mo'] = np.clip(1.2 - 1.6 * v.lum, 0, 1).astype(F)
    return vs, W, PP.node_mat(name, vs, CACHE, tuple(f'w{j}' for j in range(4)), gain=(.70, .70, .73), rough=(.55, .90), bump=.9, dist=.0014)


def sign_low_iron(cx, sg):
    L = Low(); P = strap_path(8); P[0, 1] = P[-1, 1] = .5655; T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; m = len(P); hw = [.0335 if z < .66 else .0310 for _, z in P]; pr = np.array([(-1, .4), (-.94, 1), (.94, 1), (1, .4), (1, -1), (-1, -1)], float)
    n = len(L.v)
    for i in range(m): L.v += [(cx + a * hw[i], P[i, 0] - T[i, 1] * b * .0050, P[i, 1] + T[i, 0] * b * .0050) for a, b in pr]
    k = len(pr); L.f += [(n + i * k + j, n + i * k + (j + 1) % k, n + (i + 1) * k + (j + 1) % k, n + (i + 1) * k + j) for i in range(m - 1) for j in range(k)] + [tuple(range(n, n + k))[::-1], tuple(range(n + (m - 1) * k, n + m * k))]
    for s_ in (-1, 1): L.dome((cx, s_ * (ST / 2 + .0098), .6100), (0, s_, 0), .0166, .0112)
    r = np.random.default_rng(71 if sg < 0 else 72); a = r.uniform(-.05, .05); L.ring((cx, 0, RZ), (math.cos(a), math.sin(a), 0), (0, 0, 1), RC2, RB, 24, 8)
    for k, (z, hl) in enumerate(LZ): b = (PI / 2 if k % 2 == 0 else 0) + TW[sg][k]; L.link((cx, 0, z), (math.cos(b), math.sin(b), 0), hl - LW, LW - LR, LR)
    return L.obj('lo_iron%d' % (sg > 0))



def make_sign(h=.0019):
    bv = sign_views(); hi = [sign_board(h, bv)]
    for sg in (-1, 1): vs, W, m = sign_iron_mat(sg * SX, sg, 'GD_SignIron%d' % (sg > 0)); v = sign_iron(sg * SX, 81 + sg, sg); hi.append(S2.skin(v, 'hi_iron%d' % (sg > 0), vs, W, m, 61 + sg, rnd=0, lump=0., thick=lambda P, n, W_: PP.blend(vs, W_, 'hp', P) * .0040, band=(-.006, .008), keep=True))
    top = LZ[-1][0] + LZ[-1][1]; return hi, dict(low=lambda: sign_board(.0019, bv, True), tris=10000, lod={'GD40a_Wood': (.45, .10), 'GD40a_Iron': (.60, .30)}, iron=lambda: [sign_low_iron(sg * SX, sg) for sg in (-1, 1)], col=[((-SW / 2, -ST / 2, 0), (SW / 2, ST / 2, SH))], sock=[('Socket_HangL', (-SX, 0, top - 2 * LR)), ('Socket_HangR', (SX, 0, top - 2 * LR))])


def muddy(N, L, c, h, M):
    """腳邊的泥：放大重畫的圖比參考圖淡，越靠近地面壓得越暗。"""
    q = N.new('ShaderNodeSeparateXYZ'); L.new(N.new('ShaderNodeNewGeometry').outputs['Position'], q.inputs[0]); k = M('DIVIDE', M('SUBTRACT', .46, q.outputs[2]), .34, True); s = N.new('ShaderNodeVectorMath'); s.operation = 'SCALE'; L.new(c, s.inputs[0]); L.new(M('SUBTRACT', 1., M('MULTIPLY', M('POWER', k, 1.5), .44)), s.inputs['Scale']); return s.outputs[0], h


def make_post(h=.0017):
    v, vs, wf = post_body(h); m = PP.node_mat('GD_PostWood', vs, CACHE, tuple(f'w{j}' for j in range(5)), gain=(.70, .665, .65), rough=(.72, .98), bump=.8, dist=.0020, extra=muddy); th = lambda P, n, W: PP.blend(vs, W, 'th', P) * (1 - .42 * sm(P[:, 2], 1.10, 1.16)); vl, _, wl = post_body(h, 0.); hi = [S2.skin(v, 'hi_post', vs, wf, m, 45, rnd=0, lump=.25, thick=th, band=(-.026, .020))]
    vi = iron(.0015); iv, W, mi = post_iron_mat(vi); hi.append(S2.skin(vi, 'hi_iron', iv, W, mi, 46, rnd=0, lump=0., thick=lambda P, n, W_: PP.blend(iv, W_, 'hp', P) * .0040, band=(-.006, .008), keep=True))
    return hi, dict(low=lambda: S2.skin(vl, 'lo_src', vs, wl, None, 45, rnd=0, lump=0., thick=th, band=(-.026, .020)), tris=9400, smooth=2, ext=.010, lod={'GD07b_Wood': (.48, .17), 'GD07b_Iron': (.60, .30)}, iron=lambda: [post_low_iron()], col=[((-.12, -.115, 0), (.12, .115, 1.27))], sock=[('Socket_Rope', (RC[0], RC[1], RC[2] - RR + RT))])


def post_iron_mat(vi):
    """鐵件的顏色：有鐵件的三張放大圖直接投影（先用鐵件自己的剪影把旁邊的木頭換成鐵的顏色，才不會沾到木紋）；右側拿左側鏡射，上下面拿鐵箍那塊來回鋪。"""
    h = os.path.join(REF, 'GD07', 'hi'); out = []
    for f, ax, sg, d in (('wood_front', 0, 1, (0, -1, 0)), ('wood_left', 1, -1, (-1, 0, 0)), ('wood_back', 0, -1, (0, 1, 0)), ('wood_left', 1, -1, (1, 0, 0))):
        v = PP.View(f'{h}/{f}.png', (1, 0, 0, 0), (0, 1, 0, 0), d, clean=True); r = np.flatnonzero(v.k.mean(1) > .02); S, y1 = (r[-1] - r[0]) / H, r[-1]; b = v.k[int(y1 - .75 * S):int(y1 - .25 * S)]; cx = float(np.mean([(np.flatnonzero(q)[0] + np.flatnonzero(q)[-1]) / 2 for q in b])); u = np.zeros(4); u[ax], u[3] = sg * S, cx; v.U, v.V = u, np.array((0, 0, -S, y1))
        sil = (vi.d < -.0034).any(1 - ax); xs = vi.x if ax == 0 else vi.y; I = np.clip(np.rint((sg * (np.arange(v.w) - cx) / S - xs[0]) / vi.h).astype(int), -1, len(xs)); J = np.clip(np.rint(((y1 - np.arange(v.h)) / S - vi.z[0]) / vi.h).astype(int), -1, len(vi.z)); ok = ((I >= 0) & (I < len(xs)))[None, :] & ((J >= 0) & (J < len(vi.z)))[:, None]; k = sil[np.clip(I, 0, len(xs) - 1)][:, np.clip(J, 0, len(vi.z) - 1)].T & ok & (PP.box(v.k.astype(F), 4, 1) > .995); a = PP.read(v.file); v.a = PP.fill(a, k); v.tint = True; v.lum = v.a @ np.array((.3, .59, .11), F); v.M['hp'] = PP.box(v.lum - PP.box(v.lum, 14), 1, 1); v.M['mo'] = np.clip(1.2 - 1.6 * v.lum, 0, 1).astype(F); out.append(v)
    b = out[0]; tb = fold('ptp', b.file, (0, 1), 1155., (385, 262, 480, 342)); tb.M['mo'] = np.full_like(tb.lum, .7); vs = out + [tb]; D = np.array([(0, -1, 0), (-1, 0, 0), (0, 1, 0), (1, 0, 0)], float).T; W = lambda P, n: S2.norm_w(np.concatenate([np.clip(n @ D, 0, 1), np.abs(n[:, 2:3])], 1) ** 5); return vs, W, PP.node_mat('GD_PostIron', vs, CACHE, tuple(f'w{j}' for j in range(5)), gain=(.485, .455, .445), rough=(.55, .90), bump=.9, dist=.0014)


def post_low_iron():
    L = Low(); n = len(L.v); nu = 30; pr = [(-.0165, 0), (-.0005, .0), (.0, .0045), (.0, .0761), (-.0005, .0806), (-.0165, .0806)]; a = np.arange(nu) / nu * 2 * PI
    for t in a: c, nr = band_at(math.degrees(t)); L.v += [(c[0] + nr[0] * q, c[1] + nr[1] * q, BZ[0] + z) for q, z in pr]
    k = len(pr); L.f += [(n + i * k + j, n + i * k + j + 1, n + (i + 1) % nu * k + j + 1, n + (i + 1) % nu * k + j) for i in range(nu) for j in range(k - 1)]
    for t in RIV: L.dome(*band_at(t), .0156, .0085)
    P = cr(HOOK, 2); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; m = len(P); pr = [(-.0195, -.6), (-.0195, .6), (-.0150, 1), (.0150, 1), (.0195, .6), (.0195, -.6), (.0150, -1), (-.0150, -1)]; n = len(L.v)
    for i in range(m): L.v += [(RC[0] + x, P[i, 0] - T[i, 1] * b * .0112, P[i, 1] + T[i, 0] * b * .0112) for x, b in pr]
    k = len(pr); L.f += [(n + i * k + j, n + i * k + (j + 1) % k, n + (i + 1) * k + (j + 1) % k, n + (i + 1) * k + j) for i in range(m - 1) for j in range(k)] + [tuple(range(n, n + k))[::-1], tuple(range(n + (m - 1) * k, n + m * k))]
    tl = math.radians(4); L.ring(RC, (1, 0, 0), (0, -math.sin(tl), math.cos(tl)), RR, RT, 28, 9); return L.obj('lo_iron')
