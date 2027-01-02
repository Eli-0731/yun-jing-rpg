"""stone_photo.py：GD03 斷碑（下截、上截）、GD07a 石拴馬樁的 v002。形體照放大的參考圖（art/references/<件>/hi/）描座標雕出來，青苔照圖上的位置長厚，顏色用同一批圖投影（photo_proj.py）。
單位公尺，正面 −Y，z = 0 是地面。雕刻工具在 kit/clay_sdf.py。"""
import bpy, bmesh, math, os
import numpy as np
import openvdb as vdb
import qy_common as Q
import clay_sdf as C
import photo_proj as PP
from clay_sdf import Vol, Face, sm, smin, smax, cr, poly2, line2, spiral, vnoise, blur, F
HERE = os.path.dirname(os.path.abspath(__file__)); REF = os.path.normpath(os.path.join(HERE, '..', '..', 'references')); CACHE = os.path.join(HERE, 'tex_src', 'proj'); PI = math.pi


# ---------- 石頭的細節 ----------
def facets(n, h, cell, seed, tilt=.6, jump=.25):
    """花崗岩斷面：一塊塊小平面，每塊斜的方向不同（Voronoi 分塊）。回傳高低（公尺，平均約 0）。n＝(nx, ny)。"""
    r = np.random.default_rng(seed); nx, ny = int(n[0] * h / cell) + 3, int(n[1] * h / cell) + 3; J = r.random((nx, ny, 2)); G = r.uniform(-tilt, tilt, (nx, ny, 2)); O = r.uniform(-jump, jump, (nx, ny)) * cell; X, Y = np.meshgrid(np.arange(n[0]) * h / cell + 1, np.arange(n[1]) * h / cell + 1, indexing='ij'); i0, j0 = X.astype(int), Y.astype(int); best = np.full(X.shape, 9.); Z = np.zeros(X.shape)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            i, j = np.clip(i0 + a, 0, nx - 1), np.clip(j0 + b, 0, ny - 1); dx, dy = X - i - J[i, j, 0], Y - j - J[i, j, 1]; q = dx * dx + dy * dy; k = q < best; best = np.where(k, q, best); Z = np.where(k, O[i, j] + (G[i, j, 0] * dx + G[i, j, 1] * dy) * cell, Z)
    return Z.astype(F)


def chips(v, edges, seed, k=.003):
    """沿著稜線敲掉一口一口：每一口是大球面削出來的淺凹。edges＝[(起點, 終點, 往外的方向, 幾口, 深度範圍)]；深度正比大小。"""
    r = np.random.default_rng(seed)
    for a, b, o, m, dp in edges:
        a, b, o = np.array(a, float), np.array(b, float), np.array(o, float); o /= np.linalg.norm(o); ax = (b - a) / np.linalg.norm(b - a)
        for _ in range(m):
            t = r.random(); dpt = dp[0] + (dp[1] - dp[0]) * r.random() ** 2.2; R = dpt * r.uniform(5, 11) + .016; q = o + ax * r.normal(0, .30) + np.cross(o, ax) * r.normal(0, .35); q /= np.linalg.norm(q); c = a + (b - a) * t + q * (R - dpt); wob = r.integers(0, 9999)
            sl = v.win(c - R, c + R, .004)
            if any(s.stop <= s.start for s in sl): continue
            X, Y, Z = v.x[sl[0]][:, None, None], v.y[sl[1]][None, :, None], v.z[sl[2]][None, None, :]; N = vnoise([X.shape[0], Y.shape[1], Z.shape[2]], v.h, .022, int(wob), 3, .6) - .5; s = np.sqrt((X - c[0]) ** 2 + (Y - c[1]) ** 2 + (Z - c[2]) ** 2) - R + .012 * N; v.d[sl] = smax(v.d[sl], -s.astype(F), k)


# ---------- 收尾：青苔、地衣、細起伏照圖長出來，取面，存頂點屬性 ----------
def skin(v, name, vs, wfn, mat, seed=1, rnd=1, lump=1., moss=(.0035, .0085), relief=.0028, bot=lambda P: P[:, 2], mocap=None, thick=None, band=None, keep=False):
    """v＝雕好的距離場；vs＝各方向的圖（photo_proj.View）；wfn(P, n)→每張圖的權重。"""
    bd = .085 if thick else .05; d, h, n = np.clip(v.d, -bd, bd), v.h, v.n
    if rnd: d = d * .45 + blur(d, rnd, 1) * .55
    d = d + lump * (.0030 * (vnoise(n, h, .050, seed + 2, 2) - .5) + .0016 * (vnoise(n, h, .012, seed + 3, 3, .6) - .5)); G = [np.gradient(blur(d, 3, 1), h, axis=a) for a in range(3)]
    I = np.nonzero((d > band[0]) & (d < band[1]) if band else (d > -.036) & (d < .062) if thick else np.abs(d) < .0155); P = np.stack([v.x[I[0]], v.y[I[1]], v.z[I[2]]], 1); nr = np.stack([g[I] for g in G], 1); del G; nr /= np.linalg.norm(nr, axis=1, keepdims=True) + 1e-6; sd = d[I]; Ps = P - nr * sd[:, None]; W = wfn(Ps, nr)
    if thick: d[I] = sd - thick(Ps, nr, W).astype(F); d = blur(d, 1, 1) * .5 + d * .5
    else:
        mo, mw, li, hp = (PP.blend(vs, W, k, Ps) for k in ('mo', 'mw', 'li', 'hp'))
        if mocap is not None: mo = mo * mocap(Ps, nr)
        c1, c2 = vnoise(n, h, .019, seed + 5, 2, .55)[I], vnoise(n, h, .0075, seed + 6, 2, .6)[I]; cush = np.clip(.15 + 1.5 * (c1 - .22), 0, 1.3) * (.72 + .56 * c2)                                  # 一團一團的苔
        T = mo ** 1.15 * (moss[0] + moss[1] * mw) * cush + mo * hp * .016 + li * .0013 + (1 - mo) * hp * relief; T = T * sm(bot(P), .0, .012); d[I] = sd - T.astype(F); d = blur(d, 1, 1) * .35 + d * .65
    g = vdb.FloatGrid(.05); g.copyFromArray(d); p, q = g.convertToQuads(0.); co = (p * h + v.lo).astype(F); me = bpy.data.meshes.new(name); me.vertices.add(len(co)); me.vertices.foreach_set('co', co.ravel()); me.loops.add(q.size); me.loops.foreach_set('vertex_index', q.astype(np.int32).ravel()); me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', np.arange(0, q.size, 4, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(q), bool)); me.update(calc_edges=True)
    b = bmesh.new(); b.from_mesh(me)
    if b.calc_volume(signed=True) < 0: [f.normal_flip() for f in b.faces]
    b.verts.ensure_lookup_table(); seen = np.zeros(len(b.verts), bool); isl = []                                                       # 掉出來的小碎塊丟掉
    for v0 in b.verts:
        if seen[v0.index]: continue
        st, c = [v0], []; seen[v0.index] = True
        while st:
            w = st.pop(); c.append(w)
            for e in w.link_edges:
                u = e.other_vert(w)
                if not seen[u.index]: seen[u.index] = True; st.append(u)
        isl.append(c)
    isl.sort(key=len); dead = [w for c in isl[:-1] if not keep or len(c) < 200 for w in c]; bmesh.ops.delete(b, geom=dead, context='VERTS'); b.to_mesh(me); b.free(); me.update()
    m = len(me.vertices); co = np.empty(m * 3, F); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); G = [np.gradient(blur(d, 4, 1), h, axis=a) for a in range(3)]; i = np.clip(np.rint((co - v.lo) / h).astype(int), 0, np.array(n) - 1).T; nr = np.stack([g[tuple(i)] for g in G], 1); del G; nr /= np.linalg.norm(nr, axis=1, keepdims=True) + 1e-6; W = wfn(co, nr); put(me, vs, W, co); me.materials.append(mat) if mat else None; o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); print('SKIN', name, 'grid', n, 'faces', len(me.polygons), 'islands', len(isl), flush=True); return o


def put(me, vs, W, co):
    for j in range(W.shape[1]): me.attributes.new(f'w{j}', 'FLOAT', 'POINT').data.foreach_set('value', W[:, j].astype(F))
    for v in vs:
        if v.cf and v.cf[0] not in me.attributes: me.attributes.new(v.cf[0], 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', v.cf[1](co).astype(F).ravel())
    for k in ('mo', 'li'): me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', PP.blend(vs, W, k, co).astype(F))


def norm_w(W): W = np.where(W < .02, 0, W); return W / np.maximum(W.sum(1, keepdims=True), 1e-6)


SUN = (.84, .87, .90)                                                                    # 參考圖是柔光拍的，放到有太陽的場景會偏亮；照 Unity 畫面跟三視圖的中位數壓深一點


# ---------- GD03a 下截 ----------
ZB = .2516; BX, BY, ST = .430, .200, .115; XL, XR = -.373, .385                          # 碑座高、半寬、半深；碑身半厚、左右緣
# 斷口前稜、後稜（x, z）：從 low_front.png／low_back.png 量，1093／1100 像素一公尺
AF = np.array([(165, 72), (210, 56), (250, 44), (300, 36), (330, 48), (345, 95), (385, 143), (400, 165), (430, 183), (470, 205), (500, 235), (525, 262), (580, 272), (615, 290), (650, 297), (680, 300), (700, 318), (725, 350), (755, 365), (800, 395), (835, 400), (855, 410), (880, 425), (905, 435), (925, 440)], float); AF = np.stack([(AF[:, 0] - 508) / 1093, (1473 - AF[:, 1]) / 1093], 1)
AB = np.array([(105, 500), (150, 505), (200, 492), (260, 478), (300, 452), (345, 432), (370, 398), (415, 372), (430, 345), (455, 292), (480, 255), (520, 225), (560, 196), (620, 160), (680, 130), (740, 88), (790, 50), (850, 28), (900, 36), (945, 66)], float); AB = np.stack([(558.6 - AB[:, 0]) / 1095, ZB + (1228 - AB[:, 1]) / 1100], 1)[::-1]


FN = np.array((.469, 0, .883))                                                         # 斷口大概的朝向（往低的那頭斜 28°）


AC = np.array([(97, 190), (112, 110), (135, 78), (165, 62), (200, 50), (230, 33), (260, 21), (310, 22), (350, 32), (385, 47), (410, 55), (430, 75), (455, 102), (475, 130), (500, 150), (530, 170), (555, 190), (570, 205), (600, 210), (625, 220), (650, 240), (670, 262), (700, 283), (740, 290), (770, 295), (795, 312), (815, 340), (840, 355), (870, 368), (895, 388), (905, 405), (925, 425), (938, 450)], float); AC = np.stack([(AC[:, 0] - 511) / 1093, (1431 - AC[:, 1]) / 1093], 1); AC[:, 1] += .020 * (1 - sm(AC[:, 0], -.17, -.05)) * sm(AC[:, 0], -.34, -.27)


AF[:, 1] = np.minimum(AF[:, 1], np.interp(AF[:, 0], AC[:, 0], AC[:, 1]) + .001)


def top_low(x, y):
    """斷口的高度：前稜、中間（正面圖看到的外輪廓）、後稜三條線接起來。"""
    a, c, b = (np.interp(x, q[:, 0], q[:, 1]) for q in (AF, AC, AB)); t1, t2 = sm(y, -ST, -.02), sm(y, -.02, ST); return a + (c - a) * t1 + (b - c) * t2 + .007 * (1 - np.clip(y / ST, -1, 1) ** 2)


def views_low():
    p = lambda f: os.path.join(REF, 'GD03', 'hi', f + '.png'); V = PP.View
    return [V(p('low_front'), (1072, 30, 0, 509), (0, -467, -1093, 1515 - 467 * BY), (0, -1, 0)),
            V(p('low_back'), (-1068, 0, 0, 558.6), (0, 400, -1100, 1228 + 1100 * ZB - 400 * ST), (0, 1, 0)), V(p('low_back'), (-1055, 0, 0, 536), (0, 400, -998, 1511 - 400 * BY), (0, 1, 0)),
            V(p('low_side'), (0, 1120, 0, 505), (0, 0, -1262, 1190 + 1262 * ZB), (1, 0, 0)), V(p('low_side'), (0, 1145, 0, 510), (780, 0, -1120, 1512 - 780 * BX), (1, 0, 0)),
            V(p('low_left'), (0, -1070, 0, 507), (0, 0, -844, 1130 + 844 * ZB), (-1, 0, 0)), V(p('low_left'), (0, -1055, 0, 502), (-965, 0, -1172, 1478 - 965 * BX), (-1, 0, 0)),
            V(p('break'), (1700 * .883, 0, -1700 * .469, 1180), (0, -1700, 0, 512), FN, full=True, clean=True)]


def weights_low(P, n):
    x, y, z = P.T; e = 6; f, b, r, l = (np.clip(q, 0, 1) ** e for q in (-n[:, 1], n[:, 1], n[:, 0], -n[:, 0])); up = sm(n[:, 2], .45, .75)
    out = np.maximum(np.maximum(-y - ST, y - ST), np.maximum(x - XR, XL - x)) > .004; base = sm(ZB + .030 - z, 0, .012) * np.where(out | (z < ZB - .01), 1, 0)
    q = np.stack([np.clip(-y - ST + .01, 0, 1), np.clip(y - ST + .01, 0, 1), np.clip(x - XR + .01, 0, 1) * 1.7, np.clip(XL + .01 - x, 0, 1) * 1.5], 1) + 1e-5; q = (q / q.max(1, keepdims=True)) ** 8                    # 碑座頂面：離哪一邊近就用哪一張
    nb = np.stack([f, b, r, l], 1); nb = nb / np.maximum(nb.sum(1, keepdims=True), 1e-4); lo = nb * (1 - up)[:, None] + q * up[:, None]
    fr = sm(n @ FN, .30, .62) * sm(z - top_low(x, y), -.034, -.012) * sm(x, -.345, -.305) * (z > .8)                                                                                                                  # 斷口
    W = np.zeros((len(P), 8), F); hi = nb * (1 - fr)[:, None]; W[:, 0] = lo[:, 0] * base + hi[:, 0] * (1 - base); W[:, 1] = hi[:, 1] * (1 - base); W[:, 2] = lo[:, 1] * base; W[:, 3] = hi[:, 2] * (1 - base); W[:, 4] = lo[:, 2] * base; W[:, 5] = hi[:, 3] * (1 - base); W[:, 6] = lo[:, 3] * base; W[:, 7] = fr * (1 - base); return norm_w(W)


def stele_low(h=.0029):
    v = Vol((-.452, -.222, 0), (.452, .222, 1.345), h); X, Y, Z = v.x[:, None, None], v.y[None, :, None], v.z[None, None, :]; n = v.n; x, y = v.x, v.y
    k2 = vnoise([n[0], n[1], 4], h, .060, 5, 3, .55)[:, :, 0] - .5; mid = (1 - np.abs(np.clip(y / ST, -1, 1)) ** 4)[None, :]; ends = (sm(x, XL, XL + .05) * sm(-x, -XR, -XR + .05))[:, None]; top = top_low(x[:, None], y[None, :]) + (.034 * k2 * mid + (1.0 * facets(n, h, .034, 6, .55, .20) + .5 * facets(n, h, .0130, 7, .55, .20)) * (.40 + .60 * mid) + .006 * (vnoise([n[0], n[1], 4], h, .0085, 15, 2, .6)[:, :, 0] - .5)) * (.3 + .7 * ends)
    # 左肩圓角（原來的碑額起點，風化過）
    sh = np.array([(-.42, 1.05), (-.376, 1.130), (-.372, 1.170), (-.362, 1.215), (-.345, 1.252), (-.318, 1.282), (-.27, 1.300), (-.10, 1.36)]); zs = np.interp(x, sh[:, 0], sh[:, 1]); hew = vnoise(n, h, .140, 3, 3, .5) - .5; rough = vnoise(n, h, .026, 9, 3, .6) - .5
    f = Face(v.x, v.z); old_writing(f); L_, R_ = np.interp(v.z, (.25, .5, .8, 1.0, 1.3), (XL + .002, XL - .003, XL + .002, XL - .004, XL + .001)), np.interp(v.z, (.25, .45, .53, .62, .81, .90, 1.0), (XR, XR - .001, XR - .005, XR + .001, XR - .005, XR, XR - .003))
    w = np.maximum(X - R_[None, None, :], L_[None, None, :] - X) - .0100 * hew - .006 * rough; q = np.maximum(-Y - ST + f.H[:, None, :], Y - ST) - .0045 * hew * 1.4 - .0022 * rough; b = smax(w.astype(F), np.broadcast_to(q, n).astype(F), .022); b = smax(b, np.broadcast_to((Z - zs[:, None, None]) * .72, n).astype(F), .055)
    b = smax(b, ((Z - top[:, :, None]) * .78).astype(F), .006)                                                                    # 斷口：稜要利
    bz = ZB + .004 * np.sin(X * 9) + .010 * (vnoise([n[0], n[1], 4], h, .10, 8, 2)[:, :, :1] - .5); r = .024; qx, qy, qz = np.abs(X) - (BX - r) + .010 * hew, np.abs(Y) - (BY - r) + .008 * hew, np.abs(Z - .10) - (bz - .10 - r * .8); base = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2) + np.minimum(np.maximum(np.maximum(qx, qy), qz), 0) - r - .005 * rough
    v.d = smin(base.astype(F), b.astype(F), .010); s = 1
    E = [((sx, sy, .30), (sx, sy, zt), (math.copysign(1, sx), math.copysign(1, sy), 0), m, (.004, .017)) for sx, sy, zt, m in ((XL, -ST, 1.18, 9), (XL, ST, 1.18, 8), (XR, -ST, .92, 9), (XR, ST, .88, 8))]
    E += [((-BX, sy * BY, ZB), (BX, sy * BY, ZB), (0, sy, 1), 9, (.004, .014)) for sy in (-1, 1)] + [((sx * BX, -BY, ZB), (sx * BX, BY, ZB), (sx, 0, 1), 5, (.004, .014)) for sx in (-1, 1)] + [((sx * BX, sy * BY, .02), (sx * BX, sy * BY, ZB), (sx, sy, 0), 4, (.004, .016)) for sx in (-1, 1) for sy in (-1, 1)]
    chips(v, E, 21); chips(v, [((XR, -ST, .800), (XR, -ST, .815), (1, -1, .2), 2, (.016, .020)), ((XR, -ST, .520), (XR, -ST, .540), (1, -1, .1), 2, (.014, .022)), ((XL, -ST, 1.12), (XL, -ST, 1.17), (-1, -1, .1), 2, (.012, .018))], 22)      # 圖上看得到的三處大崩口
    v.d = smax(v.d, np.broadcast_to(-Z, n).astype(F), 0); return v


def old_writing(f, seed=4):
    """碑面幾行直排的淺溝：一格一格的短筆畫，風化到只剩斷續的凹痕（不是任何字）。直行對著圖上的雨水溝。"""
    r = np.random.default_rng(seed); g = Face(f.u, f.v)
    for cx in (-.262, -.165, -.075, .020, .118, .215, .300):
        g.bead([(cx + .004 * math.sin(k * 2.1 + cx * 9), .30 + k * .12) for k in range(10)], .034, .0030, n=4, p=1.2)                                     # 一行一行磨下去的寬淺溝
        for cz in np.arange(.40, 1.30, .088):
            if cz > np.interp(cx, AF[:, 0], AF[:, 1]) - .03 or r.random() < .35: continue
            for k in range(r.integers(3, 6)):
                x, z = cx + r.uniform(-.016, .016), cz + r.uniform(-.026, .026); L = r.uniform(.012, .024); t = r.random(); e = (L, r.uniform(-.003, .003)) if t < .5 else (r.uniform(-.003, .003), L) if t < .78 else (L * .7, -L * .7 * r.choice((-1, 1))); g.bead([(x - e[0], z - e[1]), (x, z + .001), (x + e[0], z + e[1])], (.0075, .0062, .0040), .0042, n=3)
    w = vnoise([len(f.u), len(f.v), 4], .0029, .15, 11, 3, .6)[:, :, 0]; w2 = vnoise([len(f.u), len(f.v), 4], .0029, .020, 12, 2, .6)[:, :, 0]; f.H += g.H * (.35 + .65 * sm(w, .42, .62)) * (.35 + .65 * sm(w2, .34, .62))


def make_low(h=.0029):
    vs = views_low(); v = stele_low(h); mat = stone_mat('GD_Stele', vs, SUN)
    o = skin(v, 'hi', vs, weights_low, mat, 31); return o, dict(tris=10000, col=[((-BX, -BY, 0), (BX, BY, ZB + .01)), ((XL, -ST, ZB), (XR, ST, 1.12))])


# ---------- GD03b 上截 ----------
PU, UX, UZ = 1862., 766., 960.; TL = math.radians(15); TC, TS = math.cos(TL), math.sin(TL); TZ = -.021       # up_face.png 一公尺幾像素、中心；躺下來的斜度；埋進土裡多深
uq = lambda P: [((x - UX) / PU, (UZ - y) / PU) for x, y in P]
ZA, ZC, ZD = [np.array(uq(P)) for P in ([(20, 775), (30, 770), (60, 760), (110, 757), (160, 785), (200, 800), (250, 808), (300, 800), (350, 798), (400, 782), (450, 768), (500, 748), (550, 738), (590, 745), (630, 785), (655, 782), (690, 752), (740, 730), (800, 734), (830, 712), (860, 700), (900, 702), (930, 735), (970, 765), (1010, 775), (1060, 772), (1110, 782), (1160, 792), (1210, 800), (1250, 798), (1300, 784), (1350, 790), (1400, 808), (1450, 800), (1512, 795)],
    [(20, 845), (50, 845), (100, 865), (150, 875), (200, 885), (250, 895), (300, 870), (315, 852), (350, 865), (400, 870), (430, 890), (460, 905), (500, 900), (560, 890), (620, 870), (660, 850), (690, 880), (720, 895), (760, 885), (800, 895), (850, 870), (900, 840), (925, 815), (960, 835), (1000, 855), (1040, 860), (1080, 845), (1100, 830), (1140, 835), (1180, 820), (1220, 840), (1270, 860), (1320, 870), (1370, 885), (1410, 900), (1450, 880), (1490, 850), (1512, 850)],
    [(20, 925), (50, 930), (100, 945), (140, 953), (180, 948), (220, 942), (260, 940), (300, 935), (350, 938), (400, 952), (440, 962), (500, 960), (560, 953), (620, 945), (680, 952), (730, 940), (780, 930), (820, 935), (870, 940), (920, 930), (1000, 920), (1060, 925), (1100, 935), (1160, 945), (1210, 940), (1260, 942), (1320, 950), (1400, 955), (1450, 950), (1512, 930)])]


def top_up(x, y):
    """上截斷口的位置：碑面那條稜 → 往外斜 → 底下的稜 → 背面。"""
    a, c, d = (np.interp(x, q[:, 0], q[:, 1]) for q in (ZA, ZC, ZD)); t = (y + ST); k1, k2 = np.clip(t / .050, 0, 1), np.clip((t - .050) / .070, 0, 1); return (a + (c - a) * k1) * (t < .050) + (c + (d - c) * k2) * (t >= .050) + .010 * np.clip((t - .12) / .11, 0, 1)


def outline_up(v):
    """從 up_face.png 量輪廓（左右緣，一列一列），往內縮掉青苔的厚度。"""
    k = v.k; R_ = []; L_ = []
    for y in range(54, 940, 6):
        r = np.flatnonzero(k[y]); L_.append((r[0], y)); R_.append((r[-1], y))
    g = lambda q: np.stack([PP.box(np.array(q, F)[:, :1], 2, 2)[:, 0], np.array(q, F)[:, 1]], 1); P = np.concatenate([g(L_)[::-1], g(R_)]); P = np.array(uq(P)); c = np.array((0., .06)); d = P - c; r = np.linalg.norm(d, axis=1); th = np.arctan2(d[:, 1], d[:, 0]); ins = .0085 * sm(th, .25, .9) * sm(PI - th, .25, .9) + .002; return c + d * (1 - ins / r)[:, None]


def clouds_up(f):
    """碑額一圈浮雕雲紋：照 up_face.png 上的座標描。"""
    H = .0052; b = lambda P, h=H, e=1.: f.bead(uq([p[:2] for p in P]), np.array([p[2] for p in P]) * 2.25 / PU, h, n=5, p=.42)
    f.plate(uq([(775, 243), (800, 230), (825, 223), (850, 224), (872, 231), (890, 243), (903, 260), (920, 268), (945, 272), (966, 283), (975, 300), (968, 318), (950, 331), (925, 338), (900, 335), (884, 332), (876, 345), (868, 360), (845, 371), (810, 378), (775, 379), (742, 373), (718, 360), (702, 342), (690, 326), (712, 315), (740, 318), (752, 300), (748, 275)]), H * .8, .0085, H * .55, closed_n=4)
    f.plate(uq([(645, 262), (640, 240), (645, 215), (655, 190), (670, 168), (693, 151), (720, 142), (752, 137), (785, 138), (815, 145), (838, 156), (856, 170), (872, 184), (892, 198), (920, 207), (950, 208), (976, 206), (978, 212), (958, 222), (930, 231), (903, 229), (878, 222), (852, 218), (825, 214), (803, 219), (785, 232), (765, 246), (735, 256), (700, 262), (670, 266)]), H * .9, .0095, H * .65, closed_n=4)
    b([(700, 246, 12), (665, 250, 16), (630, 253, 17), (600, 258, 20), (575, 272, 21), (560, 295, 21), (566, 318, 21), (590, 333, 20), (618, 333, 19), (645, 318, 16), (668, 303, 15), (695, 300, 14), (722, 308, 15), (745, 322, 12)], H * 1.15)
    b([(577, 376, 3), (545, 383, 11), (508, 375, 16), (476, 352, 20), (445, 328, 21), (405, 319, 19), (365, 324, 21), (335, 345, 22), (325, 368, 18), (345, 383, 13), (378, 380, 13), (405, 390, 18), (408, 410, 22), (385, 430, 25), (340, 438, 22), (290, 433, 20), (245, 427, 17), (210, 437, 13), (180, 457, 8), (157, 473, 3)])
    b([(948, 394, 3), (985, 399, 10), (1015, 393, 14), (1045, 376, 17), (1075, 354, 18), (1105, 341, 17), (1140, 338, 17), (1172, 350, 10)]); f.plate(uq([(1085, 402), (1105, 390), (1135, 395), (1170, 415), (1210, 425), (1270, 422), (1300, 432), (1330, 448), (1355, 470), (1330, 468), (1300, 458), (1265, 455), (1230, 465), (1195, 472), (1150, 470), (1115, 455), (1092, 430)]), H * .85, .0085, H * .4, closed_n=4)
    b([(1250, 604, 7), (1268, 632, 14), (1293, 655, 17), (1330, 668, 18), (1368, 664, 16), (1398, 650, 9), (1412, 634, 3)], H * .8)


def stele_up(vs, h=.0024):
    v = Vol((-.408, -.128, -.012), (.408, .128, .498), h); X, Y, Z = v.x[:, None, None], v.y[None, :, None], v.z[None, None, :]; n = v.n; x, y = v.x, v.y; O = outline_up(vs[0]); f = Face(v.x, v.z); clouds_up(f)
    q2 = poly2(v.x[:, None], v.z[None, :], np.vstack([O, [(O[-1][0], -.08), (O[0][0], -.08)]])).astype(F); hew = vnoise(n, h, .120, 3, 3, .5) - .5; rough = vnoise(n, h, .022, 9, 3, .6) - .5; wear = .55 + .45 * vnoise([n[0], n[2], 4], h, .055, 14, 2)[:, :, 0]
    w = q2[:, None, :] - .006 * hew - .004 * rough; q = np.maximum(-Y - ST + (f.H * wear)[:, None, :], Y - ST) - .0040 * hew - .0018 * rough; b = smax(w.astype(F), np.broadcast_to(q, n).astype(F), .026)
    k2 = vnoise([n[0], n[1], 4], h, .055, 5, 3, .55)[:, :, 0] - .5; bot = top_up(x[:, None], y[None, :]) + .014 * k2 + .8 * facets(n, h, .030, 6, .55, .20) + .7 * facets(n, h, .0120, 7, .6, .22); b = smax(b, ((bot[:, :, None] - Z) * .72).astype(F), .005); v.d = b.astype(F)
    chips(v, [((-.385, -ST, .11), (-.30, -ST, .33), (-1, -1, .2), 5, (.004, .010)), ((.385, -ST, .11), (.32, -ST, .30), (1, -1, .2), 5, (.004, .010)), ((-.38, -ST, .10), (.38, -ST, .10), (0, -1, -1), 12, (.004, .012))], 23)
    v.d = smax(v.d, np.broadcast_to(Y * TC - Z * TS - TZ, n).astype(F), 0); return v, O


def make_up(h=.0024):
    p = lambda f: os.path.join(REF, 'GD03', 'hi', f + '.png'); V = PP.View; face = V(p('up_face'), (1830, 0, 0, UX), (0, 0, -PU, UZ), (0, -1, 0)); O0 = outline_up(face); O1 = cr(O0, 3); wrap = lambda a: np.where(a < -PI / 2, a + 2 * PI, a); th = wrap(np.arctan2(O1[:, 1] - .06, O1[:, 0])); ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(O1, axis=0), axis=1))]; o_ = np.argsort(th); th, ln = th[o_], ln[o_]; tot = ln.max(); print('RIM', round(float(tot), 3), flush=True)
    def cf(P):                                                                              # 沿著圓弧攤平：(弧長, 離碑面多深, 0)
        s = np.interp(wrap(np.arctan2(P[:, 2] - .06, P[:, 0])), th, ln); k = 125 * (1 - sm(P[:, 2], .13, .27)); return np.stack([s, 356 + k + (P[:, 1] + ST) * (300 - k) / .23, 0 * s], 1)           # 圓弧兩端沒有青苔：往下錯開，取石頭那一段
    Rm = np.array([[1, 0, 0], [0, TS, TC], [0, -TC, TS]]); sc = 1500 / tot                                                      # 立著 → 躺下：y→(0, s, −c)、z→(0, c, s)
    vs = [face, V(p('rim'), (sc, 0, 0, 16), (0, 1, 0, 0), cf=('rim', cf)), V(p('break'), (1862, 0, 0, 768), (0, 1862 * .707, -1862 * .707, 700), (0, -.7, -.7), full=True, clean=True)]
    def wf(P, n):
        x, y, z = P.T; f = sm(-n[:, 1], .34, .66); br = sm(top_up(x, y) + .022 - z, 0, .012) * sm(-n[:, 2] - .4 * n[:, 1], .10, .45); f = f * (1 - br * sm(.86 + n[:, 1], 0, .2)); W = np.stack([f, (1 - f) * (1 - br), (1 - f) * br], 1).astype(F); return norm_w(W)
    v, O = stele_up(vs, h); o = skin(v, 'hi', vs, wf, None, 33, moss=(.004, .0125), mocap=lambda P, n: np.where(np.abs(P[:, 0]) > .33, sm(P[:, 2], .17, .27), 1.), bot=lambda P: -P[:, 1] * TC + P[:, 2] * TS + TZ); M = np.eye(4); M[:3, :3] = Rm; M[2, 3] = TZ; import mathutils; o.data.transform(mathutils.Matrix(M.tolist()))
    for q in vs:                                                                            # 投影方向跟著轉
        if not q.cf:
            for k in ('U', 'V'): a = getattr(q, k); g = Rm @ a[:3]; setattr(q, k, np.r_[g, a[3] - g[2] * TZ])
    o.data.materials.clear(); o.data.materials.append(stone_mat('GD_SteleUp', vs, SUN, soil=.055)); return o, dict(tris=6000, col=[((-.385, -.10, 0), (.385, .44, .16))])


# ---------- GD07a 石拴馬樁 ----------
PA, PB, PH = .1685, .1480, 1.300; WX, WY = .1850, .1609; HZ = .838; BZ0, BZ1 = 1.0380, 1.1400                  # 圓柱半徑（正面、側面）、總高；八面柱半寬；穿繩孔高度；花帶上下
bq = lambda P: [((x - 767) / 754 * PI / 2 * PA, BZ1 - (y - 348) / 300 * (BZ1 - BZ0), *w) for x, y, *w in P]      # band.png 像素 → 攤平座標（弧長, 高）


def lotus_band(f):
    """花帶：正面一朵蓮花，兩邊藤蔓、捲葉。照 band.png 描右半邊，左邊鏡射；背面同一套。"""
    k = PI / 2 * PA / 754; H = .0072
    for c, m in ((0, 1), (0, -1), (PI * PA, 1), (PI * PA, -1), (-PI * PA, 1), (-PI * PA, -1)):
        T = lambda P: [(c + m * q[0], q[1]) for q in bq(P)]
        vis = lambda P: max(q[0] for q in P) > f.u[0] and min(q[0] for q in P) < f.u[-1]
        def bead(P, h=H, p=.42):
            Q_ = T(P)
            if vis(Q_): f.bead(Q_, np.array([q[2] for q in P]) * 2.2 * k, h, n=5, p=p)
        def plate(P, h, e, dome, n=4):
            Q_ = T(P); Q_ = Q_ if m > 0 else Q_[::-1]
            if vis(Q_): f.plate(Q_, h, e, dome, closed_n=n)
        bead([(800, 600, 4), (850, 606, 9), (900, 602, 14), (945, 585, 18), (980, 555, 21), (1010, 515, 23), (1040, 470, 24), (1070, 430, 25), (1110, 396, 27), (1150, 381, 28), (1190, 379, 28), (1230, 387, 27), (1270, 407, 26), (1300, 437, 25), (1325, 475, 25), (1345, 515, 25), (1368, 550, 25), (1395, 573, 25), (1425, 580, 25), (1455, 574, 24), (1480, 555, 20), (1490, 525, 17), (1480, 500, 15), (1458, 490, 13), (1440, 503, 11), (1440, 522, 9), (1456, 530, 7)])
        bead([(1490, 380, 3), (1455, 398, 13), (1425, 432, 18), (1412, 470, 18), (1412, 505, 14), (1422, 535, 4)], H * .8)
        plate([(1144 + 94 * math.cos(a), 547 + 86 * math.sin(a)) for a in np.arange(0, 2 * PI, PI / 10)], H * .75, .0045, H * .35, 2)
        G = T([(1165, 545), (1150, 534), (1130, 532), (1110, 543), (1098, 562), (1096, 585), (1102, 607), (1094, 628)])
        if vis(G): f.bead(G, .0052, H * .62, op='cut', n=5, p=.8)
        bead([(800, 612, 5), (830, 622, 13), (880, 625, 16), (940, 620, 20), (1000, 614, 22), (1040, 614, 20), (1075, 626, 13), (1108, 643, 2)], H * .8)
        bead([(1194, 636, 3), (1214, 626, 7), (1230, 602, 10), (1250, 577, 13), (1284, 566, 14), (1314, 573, 13), (1344, 591, 12), (1374, 614, 12), (1414, 632, 11), (1454, 631, 10), (1484, 622, 8), (1500, 617, 13)], H * .72)
        plate([(1296 + 22 * math.cos(a), 620 + 21 * math.sin(a)) for a in np.arange(0, 2 * PI, PI / 6)], H * .5, .003, H * .3, 2); bead([(1318, 632, 8), (1328, 612, 7), (1318, 594, 4)], H * .55)
        plate([(985, 414), (989, 440), (981, 480), (962, 520), (936, 532), (922, 495), (914, 455), (922, 430), (950, 417)], H * .55, .004, H * .22)
        plate([(892, 399), (906, 420), (921, 455), (928, 495), (922, 535), (905, 565), (875, 583), (840, 595), (815, 598), (846, 578), (862, 550), (866, 510), (858, 465), (846, 428), (858, 410), (875, 401)], H * .75, .0045, H * .38)
        if m > 0:
            R_ = [(790, 360), (815, 395), (838, 435), (855, 480), (863, 520), (860, 555), (845, 580), (820, 592), (790, 596)]; plate([(767, 336)] + R_ + [(1534 - x, y) for x, y in R_[::-1]], H * .95, .0065, H * .55); plate([(770 + 26 * math.cos(a), 620 + 27 * math.sin(a)) for a in np.arange(0, 2 * PI, PI / 6)], H * .5, .0075, H * .6, 2)


def views_post():
    p = lambda f: os.path.join(REF, 'GD07', 'hi', f + '.png'); V = PP.View
    def cf(P):                                                                              # 繞著樁攤平；背面跟正面同一張，在正側面折回來
        a = np.arctan2(P[:, 0] / PA, -P[:, 1] / PB); a = np.where(np.abs(a) > PI / 2, np.sign(a) * PI - a, a); return np.stack([a, P[:, 2], 0 * a], 1)
    fr = V(p('stone_front'), (1130, 0, -6.25, 512.8), (0, 0, -1153, 1518), (0, -1, 0)); bd = V(p('band'), (754 / (PI / 2), 0, 0, 767), (0, -300 / (BZ1 - BZ0), 0, 348 + 300 / (BZ1 - BZ0) * BZ1), cf=('band', cf), clean=True); PP.match(bd, (40, 350, 1490, 640), fr, (350, 208, 660, 318))
    o = [fr, V(p('stone_back'), (-1185, 0, 4., 509.5), (0, 0, -1158, 1520), (0, 1, 0)), V(p('stone_side'), (0, 1130, 0, 561.5), (0, 0, -1153, 1517), (1, 0, 0)), V(p('stone_left'), (0, -1270, 0, 469), (0, 0, -1153, 1517), (-1, 0, 0)),
            V(p('stone_side'), (0, 1120, 0, 511), (0, 0, -1153, 1517), (1, 0, 0)), V(p('stone_left'), (0, -1120, 0, 511), (0, 0, -1153, 1517), (-1, 0, 0)), V(p('stone_side'), (1153, 0, 0, 520), (0, 1153, 0, 600), (0, 0, 1)), bd]
    for v in o[:6]: PP.delight(v, 40, 190); PP.delight(v, 335, 752); PP.delight(v, 775, 1500)
    return o


def weights_post(P, n):
    x, y, z = P.T; ax, ay = np.abs(n[:, 0]), np.abs(n[:, 1]); hole = 1 - sm(np.hypot(x, z - HZ), .070, .078); cyl = sm(z, .640, .655)
    up = sm(np.abs(n[:, 2]), .80, .92) * np.maximum(hole, z > 1.0); s = np.where(hole > .5, 1 - sm(ay, .35, .62), sm(ax, .60, .80) * cyl + sm(ax, .80, .93) * (1 - cyl)) * (1 - up); fb = (1 - s) * (1 - up); f, r = (n[:, 1] < 0) * 1., (n[:, 0] > 0) * 1.
    r = np.where(hole > .5, (x > 0) * 1., r); b = sm(z, BZ0 - .0035, BZ0 - .001) * (1 - sm(z, BZ1 + .001, BZ1 + .0035)) * (np.hypot(x / PA, y / PB) > .9); W = np.stack([fb * f, fb * (1 - f), s * r * (1 - cyl), s * (1 - r) * (1 - cyl), s * r * cyl, s * (1 - r) * cyl, up, 0 * up], 1) * (1 - b)[:, None]; W[:, 7] = b; return norm_w(W.astype(F))


def post(h=.0024):
    v = Vol((-.190, -.166, 0), (.190, .166, PH + .004), h); X, Y, Z = v.x[:, None, None], v.y[None, :, None], v.z[None, None, :]; n = v.n; z = v.z; hew = vnoise(n, h, .100, 3, 3, .5) - .5; rough = vnoise(n, h, .020, 9, 3, .6) - .5; ky = Y * (PA / PB); r = np.hypot(X, ky); u = np.arctan2(X, -ky) * PA
    f = Face(np.arange(-PI * PA, PI * PA + h, h).astype(F), z); lotus_band(f); f.H *= (sm(z, BZ0 - .001, BZ0 + .002) * (1 - sm(z, BZ1 - .001, BZ1 + .002)))[None, :]; i = np.clip(np.round((u[:, :, 0] + PI * PA) / h).astype(int), 0, len(f.u) - 1); wear = .72 + .28 * vnoise([len(f.u), len(z), 4], h, .05, 8, 2)[:, :, 0]; rel = (f.H * wear)[i]
    g = lambda c, w: np.exp(-((z - c) / w) ** 2); prof = .0052 * sm(z, BZ0 - .002, BZ0 + .001) * (1 - sm(z, BZ1 - .001, BZ1 + .002)) + .0042 * g(BZ1 + .004, .0028) + .0030 * g(BZ0 - .006, .0030) - .0010 * g(BZ0 - .014, .006)                                          # 花帶底凹下去、上下各一道刻線
    zd = 1.148; dome = (np.sqrt((X / PA) ** 2 + (Y / PB) ** 2 + (np.maximum(Z - zd, 0) / (PH - zd)) ** 2 + 1e-9) - 1) * .148; cyl = np.where(Z > zd, dome, (r - PA) * .94) + prof[None, None, :] - rel; cyl = cyl - .0055 * hew * (1 - .7 * ((Z > 1.03) & (Z < 1.15))) - .0022 * rough * (1 - .6 * ((Z > 1.03) & (Z < 1.15)))
    ax, ay = np.abs(X), np.abs(Y); c = .0905; oc = np.maximum(np.maximum(ax - WX, ay - WY), (ax + ay - (WX + WY - c)) * .7071).astype(F); oc = oc - .0060 * hew - .0024 * rough; rho = np.sqrt((X / WX) ** 2 + (Y / WY) ** 2); oc = smax(oc, ((Z - (.6455 - .185 * (rho - 1)) - .006 * hew) * .70).astype(F), .0035)      # 下半削掉四角；肩膀像螺帽那樣倒角
    oc = smax(oc, ((-Z - .001) * 1. + .0).astype(F), .022); d = smin(oc, np.broadcast_to(np.maximum(cyl, .50 - Z), n).astype(F), .004)
    rh = np.hypot(X, Z - HZ) + .0012 * np.sin(np.arctan2(Z - HZ, X) * 3 + .6); hole = rh - .0435 - .030 * sm(np.abs(Y), .088, .150) ** 1.6 - .002 * sm(HZ - Z, 0, .05) * sm(np.abs(Y), .05, .15); v.d = smax(d, -np.broadcast_to(hole, n).astype(F), .006)                              # 穿繩孔，口子被繩子磨成喇叭形
    e = lambda x, y, z, o, m, dp, s=.006: ((x, y, z - s), (x, y, z + s), o, m, dp); fx, sy = WX - c, WY - c
    chips(v, [e(fx, -WY, .424, (.5, -1, .2), 2, (.007, .012)), e(fx - .03, -WY, .396, (0, -1, .1), 2, (.003, .005)), e(-fx, -WY, .249, (-.5, -1, .1), 1, (.005, .008)), e(-fx, -WY, .36, (-.5, -1, 0), 1, (.003, .006)), e(.022, -WY, .185, (0, -1, .1), 3, (.003, .006), .02), e(fx, -WY, .628, (.5, -1, 1), 2, (.006, .010)),
              e(WX, -sy, .384, (1, -.5, .1), 3, (.008, .014), .015), e(WX, sy, .60, (1, .5, .2), 2, (.007, .011)), e(WX, sy, .525, (1, .5, 0), 1, (.006, .009)), e(WX, sy, .30, (1, .5, 0), 2, (.005, .009), .02), e(fx, WY, .45, (.4, 1, 0), 5, (.005, .009), .045), e(-fx, WY, .272, (-.4, 1, 0), 2, (.008, .013)), e(-fx, WY, .39, (-.5, 1, 0), 1, (.005, .009)),
              e(-WX, sy, .455, (-1, .5, .1), 2, (.007, .012)), e(-WX, -sy, .41, (-1, -.5, 0), 2, (.004, .008)), e(-WX, -sy, .23, (-1, -.5, 0), 1, (.004, .007)), e(.05, PB, .955, (.2, 1, .1), 2, (.004, .007), .01)], 24)
    chips(v, [((sx * a, sy_ * b, .06), (sx * a, sy_ * b, .60), (sx * oa, sy_ * ob, 0), 4, (.0015, .0045)) for a, b, oa, ob in ((fx, WY, .4, 1), (WX, sy, 1, .4)) for sx in (-1, 1) for sy_ in (-1, 1)], 25); v.d = smax(v.d, np.broadcast_to(-Z, n).astype(F), 0); return v


def make_post(h=.0024):
    vs = views_post(); v = post(h); o = skin(v, 'hi', vs, weights_post, stone_mat('GD_Hitch', vs, (.78, .74, .76), grain=.18), 41, rnd=0, lump=.45, moss=(.003, .0065), relief=.0030); return o, dict(tris=9000, col=[((-WX, -WY, 0), (WX, WY, .65)), ((-PA, -PB, .65), (PA, PB, 1.27))], sock=[('Socket_Rope', (0., 0., HZ))])


def stone_mat(name, vs, gain=(1, 1, 1), sat=1., grain=.22, soil=0., **k):
    """投影來的顏色，再疊一層花崗岩底圖的細顆粒（圖放到遊戲裡才不會糊）；地衣、青苔自己的起伏加強。"""
    def extra(N, L, c, h, M):
        import scan_mats as SM
        from qy_common import K
        mo, li = SM._attr(N, 'mo'), SM._attr(N, 'li'); g = SM._lum(N, L, SM.two(N, L, 'granite', .17, False, .3)); st = M('SUBTRACT', 1., M('MAXIMUM', mo, li), True); f = M('ADD', 1., M('MULTIPLY', M('MULTIPLY', M('SUBTRACT', g, .30), 2.4 * grain), st)); s = N.new('ShaderNodeVectorMath'); s.operation = 'SCALE'; L.new(c, s.inputs[0]); L.new(f, s.inputs['Scale']); out = s.outputs[0]
        if soil: z = N.new('ShaderNodeSeparateXYZ'); L.new(N.new('ShaderNodeNewGeometry').outputs['Position'], z.inputs[0]); ns = N.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 26; ns.inputs['Detail'].default_value = 5; k_ = M('SUBTRACT', 1., M('DIVIDE', M('SUBTRACT', z.outputs[2], M('MULTIPLY', M('SUBTRACT', ns.outputs['Fac'], .35), soil * 1.3)), soil), True); k_ = M('MULTIPLY', M('POWER', k_, 1.2), M('SUBTRACT', 1., M('MULTIPLY', mo, .8))); mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; L.new(k_, mx.inputs[0]); L.new(out, mx.inputs[6]); mx.inputs[7].default_value = (.44, .31, .20, 1); out = mx.outputs[2]
        return out, M('ADD', M('MULTIPLY', h, M('ADD', 1., M('MULTIPLY', mo, 1.3))), M('MULTIPLY', M('MULTIPLY', g, st), .35 * grain))
    return PP.node_mat(name, vs, CACHE, tuple(f'w{j}' for j in range(len(vs))), gain, sat, extra=extra, **k)
