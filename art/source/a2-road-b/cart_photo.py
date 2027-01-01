"""cart_photo.py：GD35 板車貨物 v002 的形體。貨堆輪廓、布邊、皺摺從放大重畫的參考圖（art/references/GD35/hi/*_bare.png，去掉繩子的五個方向）量出來，顏色用同一批圖投影（photo_proj.py）；繩子另外照表面拉緊。
單位公尺；原點＝貨堆底部中心，z = 0 是車板面，正面 −Y。底寬照 VG05 車斗：兩側欄杆內緣 ±.293（離車板 .28–.40）。"""
import bpy, math, os
import numpy as np
from mathutils import Vector
import photo_proj as PP
import clay_sdf as C
import stone_photo as S2
from clay_sdf import Vol, sm, smin, smax, cr, poly2, line2, vnoise, blur, F
REF = S2.REF; CACHE = S2.CACHE; PI = math.pi
ZW = .325; RX = ((-.228, -.206), (.232, .246)); RR = .0158; SEAM = (-.238, .220)                                  # 腰繩高、兩道直繩（底下的 x、頂上的 x）、繩半徑、袋子之間的縫
KF = (1149., 764.5, 1185., 974.); KB = (1180., 777.5, 1183., 976.); KR = (1610., 511.5, 1697., 1420.); KL = (1620., 506.5, 1706., 1422.); KT = (1190., 770., 1285., 516.)       # 每張圖：橫向一公尺幾像素、中心、直向、底


# ---------- 圖 → 遮罩、起伏 ----------
def pline(v, P): X, Y = np.arange(v.w, dtype=F)[None, :] / 300, np.arange(v.h, dtype=F)[:, None] / 300; return line2(X, Y, np.array(P, float) / 300)[0] * 300       # line2、poly2 是照公尺寫的（最遠只算到 9），像素先縮小再放回來
def ppoly(v, P): X, Y = np.arange(v.w, dtype=F)[None, :] / 300, np.arange(v.h, dtype=F)[:, None] / 300; return poly2(X, Y, np.array(P, F) / 300) * 300
def red(a): r, g = a[..., 0], a[..., 1]; return sm((r - g) / (r + .03), .40, .52)
def hem_mask(a, k, holes=()):
    """紅布蓋到哪：每一直行最低的紅點以上都算布（污漬、補丁才不會變成洞）；holes＝真的破洞的框，照顏色分。"""
    m = PP.box(red(a) * k, 1, 1) > .5; h, w = m.shape; low = np.where(m.any(0), h - 1 - np.argmax(m[::-1], 0), 0); o = (np.arange(h)[:, None] <= low[None, :]).astype(F)
    for x0, y0, x1, y1 in holes: o[y0:y1, x0:x1] = np.minimum(o[y0:y1, x0:x1], PP.box(m[y0:y1, x0:x1].astype(F), 2, 1))
    return PP.box(o, 1, 1), low


def prep(v, px, amp=1., holes=(), flat=.30, patches=()):
    """px＝一公尺幾像素。fold：中等大小的明暗當起伏（暗＝凹）；順便把底色裡的大明暗拉平一點，光線才由遊戲決定。"""
    a, k = v.a, v.k; L = np.log(np.maximum(v.a @ np.array((.3, .59, .11), F), .02)); cl, low = hem_mask(a, k, holes) if not v.full_ else (np.ones(a.shape[:2], F), None); tan = np.clip(1 - red(a), 0, 1) * cl; base = PP.box(tan, 12)
    L = L - (np.median(L[(tan > .5) & (cl > .5)]) - np.median(L[(tan < .3) & (cl > .5)]) if (tan > .5).sum() > 2000 else 0) * np.clip(base, 0, 1) * cl                                   # 補丁比紅布亮，先扣掉
    s1, s2 = max(2, int(.006 * px)), int(.060 * px); W = PP.box(k.astype(F), s2) + 1e-3; q = PP.box(L, s1) - PP.box(L * k, s2) / W; q = np.clip(q, -.75, .45); fold = np.where(cl > .5, .0230, .0085) * q * amp
    for P in patches: d = ppoly(v, P); fold = fold * sm(np.abs(d + 4), 8, 46) + .0036 * (1 - sm(d, -4, 5)); cl = np.maximum(cl, d < 0)
    v.M['fold'] = PP.box(fold.astype(F), 2, 1); v.M['cl'] = cl.astype(F); g = np.exp(-flat * np.clip(PP.box(L, s1 * 2) - PP.box(L * k, s2) / W, -.8, .5)); v.a = np.clip(v.a * g[..., None], 0, 1).astype(F); v.tint = True; return v


def flap(v, edge, H, reach):
    """一片折過來的布：edge 是它垂下來的那條邊，邊以上最厚，往上慢慢貼回去。"""
    X, Y = np.arange(v.w, dtype=F)[None, :], np.arange(v.h, dtype=F)[:, None]; E = cr(np.array(edge, float), 6); d = pline(v, E); y = np.interp(X[0], E[:, 0], E[:, 1]); inx = sm(X, E[0, 0] - 55, E[0, 0] + 20) * (1 - sm(X, E[-1, 0] - 70, E[-1, 0] + 70)); v.M['flap'] = (H * np.exp(-(d / reach) ** 1.3) * sm(y[None, :] - Y, -13, 12) * inx).astype(F)


def views_load():
    p = lambda f: os.path.join(REF, 'GD35', 'hi', f + '_bare.png'); V = PP.View; mk = lambda f, U, W, d: V(p(f), U, W, d, clean=True)
    fr = mk('front', (KF[0], 0, 0, KF[1]), (0, 0, -KF[2], KF[3]), (0, -1, 0)); bk = mk('back', (-KB[0], 0, 0, KB[1]), (0, 0, -KB[2], KB[3]), (0, 1, 0)); rt = mk('side', (0, KR[0], 0, KR[1]), (0, 0, -KR[2], KR[3]), (1, 0, 0)); lf = mk('left', (0, -KL[0], 0, KL[1]), (0, 0, -KL[2], KL[3]), (-1, 0, 0)); tp = mk('top', (KT[0], 0, 0, KT[1]), (0, -KT[2], 0, KT[3]), (0, 0, 1))
    for v in (fr, bk, rt, lf, tp): v.full_ = v is tp
    q = lambda v, b: np.median(v.a[b[1]:b[3], b[0]:b[2]].reshape(-1, 3), 0); C0, S0 = q(fr, (450, 330, 700, 480)), q(fr, (600, 800, 900, 930))
    for v, c, k in ((bk, (300, 300, 600, 550), (600, 800, 900, 930)), (rt, (400, 300, 700, 650), (150, 1020, 450, 1340)), (lf, (450, 300, 740, 650), (560, 1020, 860, 1340)), (tp, (300, 250, 1200, 800), None)):      # 各方向的顏色對到正面那張：紅布、麻袋分開對
        g, m = C0 / q(v, c), PP.box(red(v.a), 3, 1)[..., None]; h = S0 / q(v, k) if k else g; v.a = np.clip(v.a * (g * m + h * (1 - m)), 0, 1).astype(F); print('MATCH', os.path.basename(v.file), '布', g.round(3), '袋', h.round(3), flush=True)
    prep(fr, KF[0], patches=([(196, 205), (438, 137), (486, 290), (212, 366)], [(1158, 350), (1320, 350), (1322, 455), (1158, 460)])); prep(bk, KB[0], holes=((1205, 492, 1352, 596),)); prep(rt, KR[0]); prep(lf, KL[0]); prep(tp, KT[0], 1.1)
    flap(rt, [(80, 552), (120, 575), (200, 648), (280, 700), (355, 742)], .017, 150); flap(lf, [(16, 545), (100, 543), (180, 565), (250, 605), (320, 660), (372, 700), (398, 738)], .019, 170)
    d = ppoly(lf, [(190, 575), (400, 742), (352, 800), (252, 860), (196, 900), (168, 1060), (60, 1130), (30, 900), (60, 575)]); lf.M['flap'] = lf.M['flap'] + (.011 * (1 - sm(d, -26, 3))).astype(F); return [fr, bk, rt, lf, tp]


# ---------- 貨堆 ----------
def outline(v, K, sgn):
    """圖上每一欄的最高點 → （水平位置, 高）。"""
    k = v.k; xs = np.arange(20, v.w - 20, 4); t = np.array([np.argmax(k[:, x]) if k[:, x].any() else v.h for x in xs], float); u = sgn * (xs - K[1]) / K[0]; z = (K[3] - t) / K[2]; q = z > .30; u, z = u[q], z[q]; o = np.argsort(u); return u[o], PP.box(z[o][:, None].astype(F), 3)[:, 0]


def pile(vs, h):
    v = Vol((-.655, -.335, 0), (.655, .335, .822), h); X, Y, Z = v.x[:, None, None], v.y[None, :, None], v.z[None, None, :]; n = v.n; z = v.z; I = np.interp
    a = I(z, (0, .02, .06, .15, .24, .30, .36, .44, .52, .70), (.572, .590, .601, .605, .604, .596, .600, .612, .614, .614)); b = I(z, (0, .02, .06, .15, .24, .285, ZW, .37, .42, .47, .53, .70), (.262, .276, .283, .285, .281, .272, .262, .272, .286, .297, .300, .300)); r = I(z, (0, .10, .30, .45, .60), (.050, .062, .085, .105, .120))
    a, b, r = [PP.box(q[:, None].astype(F), max(1, int(.012 / h)))[:, 0] for q in (a, b, r)]; qx, qy = np.abs(X) - (a - r)[None, None, :], np.abs(Y) - (b - r)[None, None, :]; w = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0) - r[None, None, :]
    zl = (1 - sm(z, .22, .36))[None, None, :]                              # 只有下面看得到麻袋的地方有縫
    for s in SEAM: w = w + (.024 * np.exp(-((X - s) / .017) ** 2) + .010 * np.exp(-((X - s) / .050) ** 2)) * zl * (np.abs(Y) > .15)
    w = w + (.022 * np.exp(-(Y / .015) ** 2) + .012 * np.exp(-(Y / .048) ** 2)) * zl * (np.abs(X) > .45)
    fu, fz = outline(vs[0], KF, 1); bu, bz = outline(vs[1], KB, -1); ru, rz = outline(vs[2], KR, 1); lu, lz = outline(vs[3], KL, -1); zx = (I(v.x, fu, fz) + I(v.x, bu, bz)) / 2; zy = (I(v.y, ru, rz) + I(v.y, lu, lz)) / 2; T = .800; k = .80
    zx, zy = zx * T / zx.max(), zy * T / zy.max(); edge = lambda u, m: .9 * np.maximum(np.abs(u) - m, 0); dx, dy = np.maximum(T - zx, 0) + edge(v.x, .60), np.maximum(T - zy, 0) + edge(v.y, .285); top = T - (dx[:, None] ** 2.1 + dy[None, :] ** 2.1) ** (1 / 2.1); top = PP.box(top.astype(F), max(1, int(.012 / h)))
    gx, gy = np.gradient(top, h); t = (Z - top[:, :, None]) / np.sqrt(1 + gx ** 2 + gy ** 2)[:, :, None]; d = smax(w.astype(F), t.astype(F), .060); d = smax(d, np.broadcast_to(-Z, n).astype(F), .030); d = d + .010 * (vnoise(n, h, .16, 7, 2) - .5); v.d = d.astype(F); return v


def rope_x(j, z): b, t = RX[j]; return b + (t - b) * np.clip(z / .78, 0, 1)
def weights(P, n):
    """哪張圖看得最正就用哪張（朝向的八次方），交接的地方才不會拉糊。"""
    w = np.stack([np.clip(q, 0, 1) ** 8 for q in (-n[:, 1], n[:, 1], n[:, 0], -n[:, 0], n[:, 2])], 1).astype(F); return S2.norm_w(w / np.maximum(w.max(1, keepdims=True), 1e-9))
def relief_fade(n):
    """圖上的明暗當起伏：只在正對著那張圖的面用足，轉角、往上翻的地方慢慢淡掉（兩張圖的明暗對不起來，硬接會拉出尖角）。"""
    h = np.hypot(n[:, 0], n[:, 1]); c = np.maximum(np.abs(n[:, 0]), np.abs(n[:, 1])) / np.maximum(h, 1e-4); return np.maximum(sm(c, .74, .95) * (1 - sm(n[:, 2], .25, .66)), sm(n[:, 2], .74, .95))


def thick(vs):
    def T(P, n, W):
        x, y, z = P.T; cl, fo = PP.blend(vs, W, 'cl', P), PP.blend(vs, W, 'fold', P) * relief_fade(n) + sum(PP.blend([vs[i]], sm(n[:, [0]] * sg, .20, .55), 'flap', P) * (1 - sm(n[:, 2], .30, .75)) for i, sg in ((2, 1), (3, -1))); g = np.exp(-((z - ZW) / .017) ** 2) * (np.abs(n[:, 2]) < .7); g2 = np.maximum(*[np.exp(-((x - rope_x(j, z)) / .017) ** 2) for j in (0, 1)]) * (np.abs(n[:, 0]) < .75); w = np.exp(-((z - ZW) / .050) ** 2) * (np.abs(n[:, 2]) < .7); w2 = np.maximum(*[np.exp(-((x - rope_x(j, z)) / .050) ** 2) for j in (0, 1)]) * (np.abs(n[:, 0]) < .75)
        t = .0075 * cl + fo * (1 - .55 * np.maximum(w, w2)) - .0075 * np.maximum(g, g2) * (.35 + .65 * cl) - .0040 * np.maximum(w, w2) * cl + .011 * cl * sm(ZW - z, .03, .10) * (1 - .8 * w2); return t * sm(z, 0, .02)
    return T


def cloth_mat(vs):
    """參考圖是柔光拍的，放進有太陽的場景會偏淺：紅布壓深一點、麻袋少一點（照 Unity 畫面跟參考圖的中位數量的）。"""
    def extra(N, L, c, h, M):
        sp = N.new('ShaderNodeSeparateColor'); L.new(c, sp.inputs[0]); r, g = sp.outputs[0], sp.outputs[1]; k = M('DIVIDE', M('SUBTRACT', M('DIVIDE', M('SUBTRACT', r, g), M('ADD', r, .01)), .50), .22, True); mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(k, mx.inputs[0]); mx.inputs[6].default_value = (.82, .82, .84, 1); mx.inputs[7].default_value = (.70, .63, .64, 1); v = N.new('ShaderNodeVectorMath'); v.operation = 'MULTIPLY'; L.new(c, v.inputs[0]); L.new(mx.outputs[2], v.inputs[1]); return v.outputs[0], h
    return PP.node_mat('GD_Load', vs, CACHE, tuple(f'w{j}' for j in range(len(vs))), rough=(.93, .99), bump=1., dist=.0022, extra=extra)


def make_load(h=.0032):
    vs = views_load(); v = pile(vs, h); o = S2.skin(v, 'hi', vs, weights, cloth_mat(vs), 51, rnd=0, lump=0., thick=thick(vs)); return o


# ---------- 繩子的貼圖 ----------
def rope_plate():
    """hi/rope.png（一條放大的三股繩）→ 展開圖：橫向＝繞繩子一圈，直向＝沿著繩長。三股一樣，轉 120° 跟原來相同，所以只取正面看得清楚的 ±60°，三份接成一圈。
    回傳 (檔名, 這張圖直向代表幾公尺)。"""
    src = os.path.join(REF, 'GD35', 'hi', 'rope.png'); f = os.path.join(CACHE, 'gd_rope_unroll.png'); a = PP.read(src); k = PP.inside(a); L = a @ np.array((.3, .59, .11), F); y = np.nonzero(k.mean(1) > .6)[0]; yc, R = (y.min() + y.max()) / 2, (y.max() - y.min()) / 2; w = a.shape[1]
    row = lambda q: L[int(yc + R * math.sin(q)) - 4:int(yc + R * math.sin(q)) + 5].mean(0); hp = lambda r: (lambda b: b - PP.box(b[:, None], 160)[:, 0])(PP.box(r[:, None].astype(F), 6)[:, 0]); c = hp(row(0)); ac = np.array([np.mean(c[:w - d] * c[d:]) for d in range(120, 480)]); S_ = 120 + int(np.argmax(ac)); N = int(w // S_) - 1
    u, b = hp(row(-PI / 3)), hp(row(PI / 3)); m = w - S_; sh = int(np.argmax([np.mean(u[:m] * b[d:d + m]) for d in range(S_)])); sh = sh - S_ if sh > S_ / 2 else sh                    # 理想的三股繩上下兩條邊剛好對上；差多少就斜著補多少
    q = [np.radians(d) for d in range(-72, 73, 4)]; pr = np.array([np.mean(L[int(yc + R * math.sin(x))]) for x in q]); pr = PP.box(pr[:, None].astype(F), 1)[:, 0]; G = np.clip((pr[len(q) // 2] / pr) ** .9, .7, 2.2); nu, nv = 1024, N * S_; ph = (np.arange(nu) + .5) / nu * 360; t = np.arange(nv, dtype=F)
    def look(sec, d):                                                                     # 沿著繩長可以一直接下去：尾巴那一段慢慢換成開頭前面那一段
        x = (t[:, None] + (sec % 3)[None, :] * S_ + sh * d[None, :] / 120.) % nv; y = np.broadcast_to((yc + R * np.sin(np.radians(d)))[None, :], x.shape); r = sm(x, nv - S_ * .3, nv)[..., None]
        return (_bil(a, y, x + S_) * (1 - r) + _bil(a, y, x + S_ - nv) * r) * np.interp(np.radians(d), q, G)[None, :, None]
    s0 = np.floor((ph + 60) / 120).astype(int); d0 = ph - s0 * 120; e = sm(np.abs(d0), 52, 60) * .5; o = look(s0, d0) * (1 - e)[None, :, None] + look(s0 + np.sign(d0).astype(int), np.clip(d0 - np.sign(d0) * 120, -70, 70)) * e[None, :, None]
    if not os.path.exists(f) or os.path.getmtime(f) < max(os.path.getmtime(src), os.path.getmtime(__file__)):
        l = o @ np.array((.3, .59, .11), F); wr = np.pad(l, 60, mode='wrap'); b = PP.box(wr, 11)[60:-60, 60:-60]; lo, hi = np.percentile(b, (2, 85)); H = np.clip((b - lo) / (hi - lo), 0, 1) ** .7 * .8 + np.clip((l - PP.box(wr, 4)[60:-60, 60:-60]) * .45, -.1, .1) + .1                                # 股的圓弧為主，麻絲只留一點（太強會把光吃掉、整條變黑）
        for q_, g_ in ((o, f), (H, f[:-4] + '_h.png')): z = g_[:-4] + '_%d.png' % os.getpid(); PP.write(q_[::-1], z); os.replace(z, g_)
    print('ROPE 直徑', int(2 * R), '股距', S_, '段數', N, '補斜', sh, flush=True); return f, nv * RR / R
def _bil(a, y, x):
    y, x = np.clip(y, 0, a.shape[0] - 1.01), np.clip(x, 0, a.shape[1] - 1.01); i, j = y.astype(int), x.astype(int); f, g = (y - i)[..., None], (x - j)[..., None]; return ((a[i, j] * (1 - f) + a[i + 1, j] * f) * (1 - g) + (a[i, j + 1] * (1 - f) + a[i + 1, j + 1] * f) * g).astype(F)


def rope_mat(gain=(1, 1, 1), name='GD_CartRope', gamma=1.):
    from qy_common import K
    import scan_mats as SM
    f, ln = rope_plate(); m = bpy.data.materials.new(name); N, L, B = K.nodes(m); m['guv'] = 'cord'; M = lambda *a: K.mth(N, L, *a); u = N.new('ShaderNodeUVMap'); u.uv_map = 'GUV'; sp = N.new('ShaderNodeSeparateXYZ'); L.new(u.outputs[0], sp.inputs[0]); cb = N.new('ShaderNodeCombineXYZ'); L.new(sp.outputs[0], cb.inputs[0]); L.new(M('DIVIDE', sp.outputs[1], ln), cb.inputs[1]); y = M('MULTIPLY', sp.outputs[1], 2 * PI / (ln * 2)); m['per'] = ln * 2
    t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f, check_existing=True); t.interpolation = 'Cubic'; L.new(cb.outputs[0], t.inputs[0]); c = SM.adjust(N, L, t.outputs['Color'], gain, gamma, 1.); v = M('ADD', 1., M('ADD', M('MULTIPLY', M('SINE', M('ADD', y, 1.)), .07), M('MULTIPLY', M('SINE', M('ADD', M('MULTIPLY', y, 3.), 2.)), .05))); sc = N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; L.new(c, sc.inputs[0]); L.new(v, sc.inputs['Scale']); c = sc.outputs[0]; L.new(c, B.inputs['Base Color']); th = N.new('ShaderNodeTexImage'); th.image = bpy.data.images.load(f[:-4] + '_h.png', check_existing=True); th.image.colorspace_settings.name = 'Non-Color'; th.interpolation = 'Cubic'; L.new(cb.outputs[0], th.inputs[0]); L.new(K.bump(N, L, th.outputs['Color'], 1., RR * .5), B.inputs['Normal']); B.inputs['Roughness'].default_value = .94; B.inputs['Specular IOR Level'].default_value = .12; return m


def rope_swatch(mat, k=2.7, step=.0225, at=(-.4, 0, -3), nu=8):
    """拉直、放大 k 倍的一段繩子，只拿來烘貼圖，整件的繩子都共用它。長度＝花紋重複一次＋一節。"""
    import scan_mats as SM
    n = math.ceil((mat['per'] + .034) / step); o = SM.cord('RopeSwatch', [(i * step, 0, 0) for i in range(n + 1)], RR, mat, nu, step); me = o.data; nf = len(me.polygons)
    for v in me.vertices: v.co = v.co * k + Vector(at)
    me.attributes.new('sw', 'INT', 'FACE').data.foreach_set('value', [1 + i for i in range(nf)]); return o
def rope_uv(so, target, per, step=.0225, nu=8):
    """每一節繩子照自己在繩上的位置（GUV 的 y，公尺），到樣本繩上取同一個位置的貼圖座標；節長跟樣本不一樣也接得起來。"""
    me, tm = so.data, target.data; g = lambda m, a: (lambda x: (m.attributes[a].data.foreach_get('value', x), x)[1])(np.empty(len(m.polygons), np.int32)); sw, ck = g(tm, 'sw'), g(me, 'ck'); tu = tm.uv_layers.active.data; T_ = {int(sw[p.index]) - 1: [tu[l].uv.copy() for l in p.loop_indices] for p in tm.polygons if sw[p.index] > 0}; n = len(T_) // nu; G, su = me.uv_layers['GUV'].data, me.uv_layers['UVMap'].data
    for p in me.polygons:
        l = list(p.loop_indices); y0, y1 = G[l[0]].uv.y, G[l[2]].uv.y; t0 = y0 % per; t1 = t0 + y1 - y0
        for c, (a, b), t in ((l[0], (0, 3), t0), (l[1], (1, 2), t0), (l[2], (1, 2), t1), (l[3], (0, 3), t1)): j = min(int(t / step), n - 1); q = T_[j * nu + int(ck[p.index])]; su[c].uv = q[a].lerp(q[b], t / step - j)


# ---------- 繩子 ----------
def hull(P):
    """二維凸包（逆時針）。"""
    P = sorted(set(map(tuple, np.round(P, 5)))); c = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); lo, up = [], []
    for p in P:
        while len(lo) > 1 and c(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in P[::-1]:
        while len(up) > 1 and c(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return np.array(lo[:-1] + up[:-1])
def along(P, s, close=False):
    """折線照等距 s 重取點，轉角磨圓。"""
    P = np.vstack([P, P[:1]]) if close else np.asarray(P); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, L[-1], max(8, int(L[-1] / s)) + 1); Q_ = np.stack([np.interp(t, L, P[:, i]) for i in range(P.shape[1])], 1); m = len(Q_)
    for _ in range(3): Q_ = (np.roll(Q_[:-1], 1, 0) + 2 * Q_[:-1] + np.roll(Q_[:-1], -1, 0)) / 4 if close else np.vstack([Q_[:1], (Q_[:-2] + 2 * Q_[1:-1] + Q_[2:]) / 4, Q_[-1:]]); Q_ = np.vstack([Q_, Q_[:1]]) if close else Q_
    return Q_


def rope_paths(o):
    """兩道直繩、一道腰繩、繩結、兩條繩尾的中心線。o＝貨堆高模。腰繩先綁，直繩壓在它上面（跟參考圖一樣）。"""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); T = BVHTree.FromObject(o, dg); out = {}; e = RR * .62; H0 = .36
    P = [(lambda q: (q[0].x, q[0].y))(T.ray_cast(Vector((0, 0, ZW)), Vector((math.cos(a), math.sin(a), 0)))) for a in np.radians(np.arange(0, 360, 1.5))]; Q_ = along(hull(np.array(P)), .015, True); nr = np.gradient(Q_, axis=0); nr[0] = nr[-1] = Q_[1] - Q_[-2]; nr = np.stack([nr[:, 1], -nr[:, 0]], 1); nr /= np.linalg.norm(nr, axis=1, keepdims=True); nr *= np.sign((Q_ * nr).sum(1))[:, None]
    out['Waist'] = [Vector((x + a * e * .8, y + b * e * .8, ZW + .004 * math.sin(math.atan2(y, x) * 3 + .5))) for (x, y), (a, b) in zip(Q_, nr)]
    for j in (0, 1):
        P = []
        for a in np.radians(np.arange(-60, 241, 2.5)):                                         # 從貨堆中心往外打一圈（底下不打）
            d = Vector((0, -math.cos(a), math.sin(a))); x = rope_x(j, .4)
            for _ in range(2): q = T.ray_cast(Vector((x, 0, H0)), d); x = rope_x(j, q[0].z) if q[0] else x
            if q[0]: P.append((q[0].y, q[0].z))
        H = hull(np.array(P)); t = np.arctan2(H[:, 1] - H0, -H[:, 0]); t = np.where(t < -PI / 2, t + 2 * PI, t); H = H[np.argsort(t)]; Q_ = along(H, .015); nr = np.gradient(Q_, axis=0); nr = np.stack([-nr[:, 1], nr[:, 0]], 1); nr /= np.linalg.norm(nr, axis=1, keepdims=True); nr *= np.sign(((Q_ - (0, H0)) * nr).sum(1))[:, None]
        Q_ = Q_ + nr * e; wz = np.array([(w.x, w.y) for w in out['Waist']])                                                                                                                  # 跨過腰繩的地方剛好壓在上面
        for sg in (-1, 1): m = wz[wz[:, 1] * sg > .15]; yw = np.interp(rope_x(j, ZW), *(lambda o: (m[o, 0], m[o, 1] * sg))(np.argsort(m[:, 0]))); f = Q_[:, 0] * sg > .10; now = np.interp(ZW, *(lambda g: (g[np.argsort(g[:, 1]), 1], g[np.argsort(g[:, 1]), 0] * sg))(Q_[f & (Q_[:, 1] < .55)])); Q_[f, 0] += sg * max(0, yw + RR * 1.85 - now) * np.exp(-((Q_[f, 1] - ZW) / .055) ** 2)
        out[f'Rope{j}'] = [Vector((rope_x(j, z) + .0025 * math.sin(z * 11 + j), y, max(z, RR * .9))) for y, z in Q_]
    q = T.ray_cast(Vector((0, .148, ZW + .006)), Vector((1, 0, 0)))[0]; K_ = Vector((q.x + RR * 1.7, .148, ZW + .010)); kn = []
    for t in np.linspace(0, 4 * PI, 66)[:-1]: b = 2.5 * t + .5; r_ = .0335 + .0165 * math.cos(b) + .0025 * math.sin(t * .5 + 1); kn.append(K_ + Vector((.0150 * math.sin(b), 1.08 * r_ * math.cos(t), .98 * r_ * math.sin(t))))
    out['Knot'] = kn + kn[:2]; X = lambda y, z: (lambda q: q[0].x if q[0] else K_.x - .02)(T.ray_cast(Vector((0, y, z)), Vector((1, 0, 0)))) + RR * .95
    out['Tail0'] = [K_ + Vector((.004, -.004, -.022)), Vector((K_.x + .010, .150, .268))] + [Vector((X(y, z) + dx, y, z)) for y, z, dx in ((.156, .232, .008), (.161, .205, .005), (.165, .182, .003))]
    out['Tail1'] = [K_ + Vector((.006, .014, -.020)), Vector((K_.x + .012, .180, .272))] + [Vector((X(y, z) + dx, y, z)) for y, z, dx in ((.200, .238, .008), (.214, .212, .005), (.223, .192, .003))]; return out
