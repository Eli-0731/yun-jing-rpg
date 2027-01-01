# A2 村外官道 GD40b 半截門簾（工作包 2026-12-21 B，joshsu54）。
#   v002：照放大重畫的參考圖（art/references/GD40/hi/cur_front.png、cur_back.png）做：布邊、破洞從圖上描出來切，下緣和側邊的線頭一根一根照圖描，皺摺從圖上的明暗推，正反面顏色各用自己的圖投影。
#   原點：外框底部中心、z = 0 在最低的線頭；正面 −Y。
#   blender -b -P art/source/a2-road-b/gd_curtain.py -- look=<資料夾> tag=r1 [clay] [lod=1] [shots=a,b]     看的就是低模，直接貼投影
#   blender -b -P art/source/a2-road-b/gd_curtain.py -- build
import bpy, bmesh, os, sys, math, random
import numpy as np
from mathutils import Matrix, Vector as V
from mathutils.geometry import delaunay_2d_cdt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'kit')]
import qy_common as Q
import clay_sdf as C
import photo_proj as PP
import cart_photo as CP
import scan_mats as SM
import prop_parts as D
from photo_proj import box, sm, F
from qy_common import K, arg, AV
SID, VER, TEX = 'GD40b_DoorCurtain', arg('ver', 'v002'), int(arg('tex', 2048)); Q.clear(); rr = random.Random(40); PI = math.pi; LUM = np.array((.3, .59, .11), F)
HI = os.path.join(CP.REF, 'GD40', 'hi'); CACHE = CP.CACHE; os.makedirs(CACHE, exist_ok=True); S, X0, Y1 = 1168., 767., 998.   # 正面圖：一公尺幾像素、中線、最低的線頭
CF, CB = (575.4, 968.1), (564.5, 967.); TF, TB = (196.6, 572.4, 966.7, 1347.6), (186., 565., 972., 1365.)      # 開衩、綁繩在正面圖和背面圖上的位置（像素）
ROD, RR_, TH = (Y1 - 56.5) / S, 18.3 / S, .0028; SLIT = tuple((c - X0) / S for c in CF); ZS = (Y1 - 370) / S; TIE = [(x - X0) / S for x in TF]
px = lambda x, z: (np.asarray(x) * S + X0, Y1 - np.asarray(z) * S)


# ---------- 從圖上分出布和線頭 ----------
def loops(m):
    """黑白圖的邊界，一圈一圈的像素角點（外圈、破洞都有）。"""
    h, w = m.shape; q = np.pad(m, 1); nx = {}
    for dy, dx, a, b in ((-1, 0, (0, 0), (1, 0)), (0, 1, (1, 0), (1, 1)), (1, 0, (1, 1), (0, 1)), (0, -1, (0, 1), (0, 0))):
        ys, xs = np.nonzero(m & ~q[1 + dy:h + 1 + dy, 1 + dx:w + 1 + dx])
        for y, x in zip(ys.tolist(), xs.tolist()): nx.setdefault((x + a[0], y + a[1]), []).append((x + b[0], y + b[1]))
    out = []
    while nx:
        s = next(iter(nx)); p = s; L = []
        while p in nx:
            L.append(p); e = nx[p].pop()
            if not nx[p]: del nx[p]
            p = e
        out.append(np.array(L, float))
    return out


def simplify(P, tol):
    """折線減點（Douglas–Peucker），封閉。"""
    n = len(P); b = int(np.argmax(((P - P[0]) ** 2).sum(1))); keep = {0, b}; st = [(0, b), (b, n)]; Pc = np.vstack([P, P[:1]])
    while st:
        i, j = st.pop()
        if j - i < 2: continue
        d = Pc[j] - Pc[i]; q = Pc[i + 1:j] - Pc[i]; l = np.hypot(*d); e = np.abs(d[0] * q[:, 1] - d[1] * q[:, 0]) / l if l > 1e-9 else np.hypot(*q.T); k = int(np.argmax(e))
        if e[k] > tol: keep.add(i + 1 + k); st += [(i, i + 1 + k), (i + 1 + k, j)]
    return P[sorted(k % n for k in keep)]


def erode(m, r): return box((~m).astype(F), r, 1) < .5 / (2 * r + 1) ** 2
def grow(m, r): return box(m.astype(F), r, 1) > .5 / (2 * r + 1) ** 2


def cloth(a, ties, y0, y1):
    """布的範圍：抹糊再切，細的線頭會不見，邊是順的。y0、y1＝竹竿中線、下緣（像素）；綁繩蓋住的布補回來。"""
    full = a.min(2) < .86; yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]; sat = a[..., 2] - a[..., 0]; near = np.abs(xx - np.array(ties)[:, None, None]).min(0) < 19; wood = full & (yy < y1 + 24) & (sat < .02) & ((yy < y1 + 2) | near); m = box(box(((a.min(2) < .70) & ~wood & (yy > y0 + 2)).astype(F), 3, 2) > .62, 1, 1) > .5; m = box((grow(erode(m, 3), 3) & m).astype(F), 2, 2) > .5
    xs = np.flatnonzero(m[y1 + 60]); x0, x1 = xs[0], xs[-1]; q = box(((sat > -.03) & full).astype(F), 2, 1) > .6; q[:y0 + 3] = False; run = q.copy()
    for k in range(1, 9): run &= np.roll(q, -k, 0)                                          # 上緣：一行一行從上往下找，連著九個像素都是布色才算；抹順，免得有方形的缺口
    t = np.argmax(run, 0).astype(float); x = np.arange(m.shape[1]); ok = (x >= x0) & (x <= x1) & (np.abs(x[:, None] - np.array(ties)).min(1) > 23) & (t > 0) & (t < y1 + 50); t = np.interp(x, x[ok], t[ok]); t = np.median(np.stack([np.roll(t, k) for k in range(-9, 10)]), 0); t = box(t[:, None].astype(F), 4, 2)[:, 0]; top = yy < y1 + 60; m[top] = ((yy >= t[None]) & (xx >= x0 + 1) & (xx <= x1 - 1))[top]; return m, full, yy, xx


raw, rawB = PP.read(HI + '/cur_front.png'), PP.read(HI + '/cur_back.png'); lum = raw @ LUM; body, full, yy, xx = cloth(raw, TF, 56, 76); bodyB = cloth(rawB, TB, 83, 103)[0]; HH, WW = body.shape
hole = np.zeros_like(body)
for hx, hy, r in ((207, 787, 24), (433, 806, 12), (1060, 815, 14)): hole |= (np.hypot(xx - hx, yy - hy) < r) & (box(lum, 1, 1) < .16)
solid = body.copy(); body &= ~grow(hole, 1)


def edges(m, cuts):
    """每一列、每一片布的左右邊（像素），[片, 列, 左右]；回傳邊和兩條開衩的中線。"""
    E = np.zeros((3, HH, 2)); y = np.arange(HH)
    for p, (a, b) in enumerate(((0, cuts[0]), cuts, (cuts[1], WW))):
        s = m[:, int(round(a)):int(round(b))]; ok = s.sum(1) > 60
        for j, e in enumerate((round(a) + s.argmax(1), round(b) - s[:, ::-1].argmax(1))): e = np.interp(y, y[ok], e[ok]).astype(F); E[p, :, j] = box(e[:, None], 7, 1)[:, 0]
    return E, [(E[k, :, 1] + E[k + 1, :, 0]) / 2 for k in (0, 1)]


(EF, CUT), (EB, _) = edges(solid, CF), edges(bodyB, CB)
def panel(x, z): u, v = px(x, z); i = np.clip(v, 0, HH - 1).astype(int); return (u > CUT[0][i]).astype(int) + (u > CUT[1][i]).astype(int)
def back_uv(P):
    """背面圖跟正面差幾個像素：每一片、每一列照左右兩邊對位，高度照上緣、縫線、下緣對。"""
    u, v = px(P[:, 0], P[:, 2]); p = panel(P[:, 0], P[:, 2]); w = np.interp(v, (0, 37, 56.5, 75, 370, 885, 998, 1024), (20, 63, 83, 102, 404, 897, 1003, 1023)); o = np.zeros((len(P), 3)); r = np.arange(HH); o[:, 1] = w
    for k in range(3): q = p == k; f = lambda e, y: np.interp(y, r, e); a0, a1 = f(EF[k, :, 0], v[q]), f(EF[k, :, 1], v[q]); b0, b1 = f(EB[2 - k, :, 0], w[q]), f(EB[2 - k, :, 1], w[q]); o[q, 0] = b1 - (u[q] - a0) / (a1 - a0) * (b1 - b0)
    return o


def mirror_fill(a, k, n=30):
    """k 以外的地方：找最近的布，從那條邊翻過來補（織紋接得上）；更遠的用 PP.fill。"""
    h, w = k.shape; iy, ix = np.mgrid[0:h, 0:w]; ny, nx = np.where(k, iy, -9999), np.where(k, ix, -9999); d = np.where(k, 0, 1e9)
    for _ in range(n):
        for ax, st in ((0, 1), (0, -1), (1, 1), (1, -1)): cy, cx = np.roll(ny, st, ax), np.roll(nx, st, ax); e = np.where(cy > -999, (cy - iy) ** 2. + (cx - ix) ** 2., 1e9); b = e < d; ny, nx, d = np.where(b, cy, ny), np.where(b, cx, nx), np.where(b, e, d)
    ok = d < 1e8; my, mx = np.clip(2 * ny - iy, 0, h - 1), np.clip(2 * nx - ix, 0, w - 1); ny, nx = np.where(ok, ny, 0), np.where(ok, nx, 0); my, mx = np.where(ok, my, 0), np.where(ok, mx, 0); g = k[my, mx][..., None]; o = np.where(ok[..., None], np.where(g, a[my, mx], a[ny, nx]), a); return PP.fill(o, ok)


def prep(a, m, ties, y0, y1, name, amt=.5):
    """投影用的布：綁繩、白底用旁邊的布補滿；圖上畫的皺摺明暗減一半（另一半由真的皺摺來做）。"""
    k = erode(m, 1) & (a.min(2) < .66)
    for c in ties: k[y0:y1, int(c) - 22:int(c) + 23] = False
    b = mirror_fill(a, k); l = b @ LUM; g = np.clip(box(l, 9) / box(l, 70), .5, 1.8) ** -amt; f = os.path.join(CACHE, name); PP.write(b * g[..., None], f); return f


VF = PP.View(prep(raw, body, TF, 26, 94, 'gd40_cloth_f.png'), (S, 0, 0, X0), (0, 0, -S, Y1), (0, -1, 0), full=True, clean=True); VB = PP.View(prep(rawB, bodyB, TB, 50, 120, 'gd40_cloth_b.png'), (1, 0, 0, 0), (0, 1, 0, 0), (0, 1, 0), cf=('bk', back_uv), full=True, clean=True)


# ---------- 皺摺：圖上越亮的地方越朝上 ----------
def folds():
    k = erode(solid, 1)
    for c in TF: k[26:94, int(c) - 24:int(c) + 25] = False
    a = PP.fill(raw, k) @ LUM; k = grow(solid, 1).astype(F); g = lambda r: box(a * k, r) / np.maximum(box(k, r), .05); s = np.clip(g(9) / np.maximum(g(70), .03) - 1, -.5, .5) * box(k, 6); Z = np.zeros_like(a)
    for y in range(80, HH): Z[y] = Z[y - 1] * .9935 + 1.55 * s[y] / S
    return box(Z, 8) * sm(np.arange(HH), 84, 150)[:, None]


DM = folds(); PC = [(-.5410 + SLIT[0]) / 2, (SLIT[0] + SLIT[1]) / 2, (SLIT[1] + .5130) / 2]; YT = .0195      # YT＝綁繩那裡的布離竹竿中心多遠（貼在竹竿前面）
def depth(x, z, p):
    """布在這裡往前（−y）多少公尺；p＝第幾片。"""
    x, z = np.asarray(x, float), np.asarray(z, float); u, v = px(x, z); u, v = np.clip(u, 0, WW - 1.01), np.clip(v, 0, HH - 1.01); i, j = v.astype(int), u.astype(int); f, g = v - i, u - j; d = (DM[i, j] * (1 - f) + DM[i + 1, j] * f) * (1 - g) + (DM[i, j + 1] * (1 - f) + DM[i + 1, j + 1] * f) * g
    t = np.clip((ZS + .02 - z) / .50, 0, 1.2); q = (x - np.array(PC)[p]) / .18; n = np.min([np.abs(x - c) for c in TIE], 0); up = sm(z, ROD - .085, ROD - .018); tie = YT * (1 - sm(n, .045, .15)) * up; d = d * (1 - up * (1 - sm(n, .02, .10)))
    sw = np.array((.034, -.020, .022))[p] * t ** 1.35 + t * (np.array((.012, .016, -.014))[p] * np.sin(q * 2.2 + np.array((.4, -.8, .5))[p]) - np.array((.006, .010, .008))[p] * q * q); belly = .010 * np.cos(np.clip(q, -1, 1) * PI / 2) * sm(ROD - z, .03, .20); return d + sw + belly + tie


def add(name, co, fs, mat=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(c) for c in co], [], fs); me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons)); me.materials.append(mat) if mat else None; o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def cos(o): a = np.empty(len(o.data.vertices) * 3, F); o.data.vertices.foreach_get('co', a); return a.reshape(-1, 3)
def vat(o, n, v): o.data.attributes.new(n, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(v, F))
def attrs(o, w): co = cos(o); [vat(o, f'w{j}', np.full(len(co), w[j])) for j in range(2)]; o.data.attributes.new('bk', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', back_uv(co).astype(F).ravel()); vat(o, 'mo', np.ones(len(co)))


# ---------- 高模：三片布正反各一張細格子（四邊多留一點，低模的邊才烘得到） ----------
def dye(N, L, c, h, M):
    """藍的更藍、明暗拉開一點；灰的、曬白的不變色。"""
    l = SM._lum(N, L, c); sc = lambda a, k: (lambda n: (L.new(a, n.inputs[0]), setattr(n, 'operation', 'SCALE'), L.new(k, n.inputs['Scale']) if not isinstance(k, float) else setattr(n.inputs['Scale'], 'default_value', k), n.outputs[0])[-1])(N.new('ShaderNodeVectorMath')); g = N.new('ShaderNodeCombineXYZ'); [L.new(l, i) for i in g.inputs]
    a = N.new('ShaderNodeVectorMath'); a.operation = 'SUBTRACT'; L.new(sc(c, 1.30), a.inputs[0]); L.new(sc(g.outputs[0], .30), a.inputs[1]); x = N.new('ShaderNodeVectorMath'); x.operation = 'MAXIMUM'; L.new(a.outputs[0], x.inputs[0]); x.inputs[1].default_value = (.002, .002, .002); return sc(x.outputs[0], M('POWER', M('DIVIDE', M('MAXIMUM', l, .004), .07), .15)), h
CLOTH = PP.node_mat('GD_Curtain', [VF, VB], CACHE, ('w0', 'w1'), gain=(.67, .65, .70), rough=(.93, .99), bump=1., dist=.0016, extra=dye)
def sheets(h=.0055):
    out = []
    for p, (a, b) in enumerate(((-.565, SLIT[0] + .002), (SLIT[0] - .006, SLIT[1] + .006), (SLIT[1] - .002, .545))):
        for sd in (1, -1):
            x = np.linspace(a, b, int((b - a) / h) + 2); z = np.linspace(.045, ROD + .004, int(ROD / h)); Xg, Zg = np.meshgrid(x, z, indexing='ij'); co = np.stack([Xg, -depth(Xg, Zg, p) - sd * TH / 2, Zg], 2).reshape(-1, 3); n, m = Xg.shape; i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij'); q = (i * m + j).ravel(); f = np.stack([q, q + m, q + m + 1, q + 1], 1); o = add('hi_sheet', co, (f if sd > 0 else f[:, ::-1]).tolist(), CLOTH); attrs(o, (1, 0) if sd > 0 else (0, 1)); out.append(o)
    return out


# ---------- 低模：照布邊切三角形，正反兩面共用布邊的點 ----------
def cloth_low(cell=.022, tol=1.6, small=90):
    P, E = [], []
    for L in loops(body):
        a = .5 * abs(np.sum(L[:, 0] * np.roll(L[:, 1], -1) - np.roll(L[:, 0], -1) * L[:, 1]))
        if a < small: continue
        s = simplify(L, tol if a > 5e4 else min(tol, 2.5)); n = len(P); P += [((x - X0) / S, (Y1 - y) / S) for x, y in s]; E += [(n + i, n + (i + 1) % len(s)) for i in range(len(s))]
    far = erode(body, max(5, int(cell * S * .42))); r = np.random.default_rng(3)
    for i, x in enumerate(np.arange(-.57, .57, cell)):
        for z in np.arange(.05, .82, cell):
            q = (x + r.uniform(-.2, .2) * cell, z + ((i % 2) * .5 + r.uniform(-.2, .2)) * cell); u, v = px(*q)
            if 0 <= u < WW and 0 <= v < HH and far[int(v), int(u)]: P.append(q)
    for _ in range(8):                                                                   # 兩個布邊點直接相連的內部邊：正反面會共用同一條邊、貼圖也會在那裡斷開，中間補一點再切一次
        co, _, fs, *_ = delaunay_2d_cdt([V(p) for p in P], E, [], 0, 1e-6); co = np.array([tuple(c) for c in co]); fs = [list(f) for f in fs]; c = np.array([co[f].mean(0) for f in fs]); u, v = px(c[:, 0], c[:, 1]); ok = body[np.clip(v.astype(int), 0, HH - 1), np.clip(u.astype(int), 0, WW - 1)]; fs = [f if (co[f[1]] - co[f[0]])[0] * (co[f[2]] - co[f[0]])[1] - (co[f[1]] - co[f[0]])[1] * (co[f[2]] - co[f[0]])[0] > 0 else f[::-1] for f, k in zip(fs, ok) if k]; ec = {}
        for f in fs:
            for i in range(3): e = tuple(sorted((f[i], f[(i + 1) % 3]))); ec[e] = ec.get(e, 0) + 1
        r_ = {v for e, n in ec.items() if n == 1 for v in e}; bad = [e for e, n in ec.items() if n == 2 and e[0] in r_ and e[1] in r_]
        if not bad: break
        P += [tuple((co[a] + co[b]) / 2) for a, b in bad]
    print('CLOTH', len(fs), '布邊直連', len(bad), flush=True)
    rim = {v for e, n in ec.items() if n == 1 for v in e}; used = sorted({v for f in fs for v in f}); Z = depth(co[:, 0], co[:, 1], panel(co[:, 0], co[:, 1])); vs, fi, bi = [], {}, {}
    for v in used:
        x, z = co[v]; off = 0 if v in rim else TH / 2; fi[v] = len(vs); vs.append((x, -Z[v] - off, z))
        if v in rim: bi[v] = fi[v]
        else: bi[v] = len(vs); vs.append((x, -Z[v] + off, z))
    A, B = [tuple(fi[v] for v in f) for f in fs], [tuple(bi[v] for v in f[::-1]) for f in fs]
    o = add('GD40b_Cloth', vs, A + B); o.data.attributes.new('sd', 'INT', 'FACE').data.foreach_set('value', [1] * len(A) + [2] * len(B)); b = bmesh.new(); b.from_mesh(o.data); rm = {fi[v] for v in rim}
    for e in b.edges:
        if e.verts[0].index in rm and e.verts[1].index in rm and len(e.link_faces) == 2 and (e.link_faces[0].index < len(A)) != (e.link_faces[1].index < len(A)): e.smooth = False      # 布邊一律硬邊：正反面各算各的法線，不然邊上的法線會朝側面、烘出黑點
    b.to_mesh(o.data); b.free(); return o


# ---------- 線頭：照圖上那根線彎的細三角柱，全部共用五段放大的紗線樣本 ----------
NV, SWL, SWR = 5, .11, .0066
def threads():
    """布邊外面的線頭：一列一列往下跟，同一根連成一條折線。回傳 [(點…像素, 半寬, 顏色)]。"""
    t = full & ~grow(body, 1) & ~grow(hole, 6) & (yy > 440); T, live = [], []
    for y in range(440, HH - 1):
        d = np.diff(np.concatenate([[0], t[y].astype(np.int8), [0]])); a, b = np.flatnonzero(d == 1), np.flatnonzero(d == -1); new = []; used = set()
        for i, j in zip(a, b):
            if j - i > 26: continue
            c = (i + j - 1) / 2; best = None
            for k, (n, i0, j0) in enumerate(live):
                if i <= j0 + 1 and j >= i0 - 1 and k not in used and (best is None or abs(T[n][0][-1][0] - c) < abs(T[live[best][0]][0][-1][0] - c)): best = k
            if best is None: T.append([[(c, y)], [j - i]]); new.append((len(T) - 1, i, j))
            else: used.add(best); n = live[best][0]; T[n][0].append((c, y)); T[n][1].append(j - i); new.append((n, i, j))
        live = new
    out = []
    for P, w in T:
        if len(P) < 9: continue
        P = np.array(P, float); q = P.round().astype(int); c = raw[q[:, 1], q[:, 0]]; c = c[(c @ LUM) < .62]; c = np.median(c if len(c) else raw[q[:, 1], q[:, 0]], 0); P[:, 0] = box(P[:, :1].astype(F), 2, 1)[:, 0]; n = max(3, min(8, int(round(len(P) / 10)) + 1)); i = np.linspace(0, len(P) - 1, n).round().astype(int); out.append((P[i], min(2.4, max(1.0, float(np.median(w)) / 2)), c))
    low = HH - 1 - np.argmax(body[::-1], 0); rt = np.array(sorted(P[0][0] for P, *_ in out)); x = float(np.flatnonzero(body.any(0))[0]) + 5; n0 = len(out)
    while x < np.flatnonzero(body.any(0))[-1] - 4:                                          # 圖上太短、跟不到的：布邊補一排短鬚
        y = low[int(x)]
        if np.abs(rt - x).min() > 2.4 and y > 700: L = rr.uniform(8, 22) * (1.5 if rr.random() < .1 else 1); d = rr.gauss(0, .45); q = raw[y - 7:y - 1, max(0, int(x) - 2):int(x) + 3].reshape(-1, 3); out.append((np.array([(x, y - 1), (x + d * L * .5 + rr.gauss(0, 1.2), y + L * .5), (x + d * L * .7 + rr.gauss(0, 2.2), y + L)]), rr.uniform(.9, 1.4), np.median(q, 0) * .9))
        x += rr.uniform(2.6, 5.4)
    print('SHORT', len(out) - n0, flush=True); return out


def kmeans(X, k, n=30):
    X = np.asarray(X); c = X[np.argsort(X @ LUM)[np.linspace(0, len(X) - 1, k + 2).astype(int)[1:-1]]]
    for _ in range(n): j = ((X[:, None] - c[None]) ** 2).sum(2).argmin(1); c = np.array([X[j == i].mean(0) if (j == i).any() else c[i] for i in range(k)])
    return c, j


def fringe():
    """照長短分三組：A 最長的留到遠景，B 留到中景，C 只有近景。"""
    T = threads(); L_ = [abs(P[-1][1] - P[0][1]) + .5 * abs(P[-1][0] - P[0][0]) for P, *_ in T]; od = np.argsort(L_)[::-1]; grp = {int(i): 'A' if n < 34 else 'B' if n < 96 else 'C' for n, i in enumerate(od)}; col, kv = kmeans([t[2] for t in T], NV); G = {g: ([], [], [], []) for g in 'ABC'}
    for n, (P, w, _) in enumerate(T):
        vs, fs, at, cv = G[grp[n]]; x, z = (P[:, 0] - X0) / S, (Y1 - P[:, 1]) / S; p = int(panel(x[:1], z[:1])[0]); d0 = depth(x[0], z[0] + .004, p); Z = d0 + (depth(x, z, p) - depth(x[0], z[0], p)) * .5; j = np.array([rr.gauss(0, .0012) * i for i in range(len(P))]); c = [V((x[i], -(Z[i] + j[i]), z[i])) for i in range(len(P))]; c[0] = c[0] + (c[0] - c[1]).normalized() * .005; b = len(vs); r = w / S * 1.05; m = len(c); ph = rr.uniform(0, 2)
        for i in range(m): t = (c[min(m - 1, i + 1)] - c[max(0, i - 1)]).normalized(); u = t.cross(V((0, 1, 0))).normalized(); q = t.cross(u); k = r * (1 - .45 * i / (m - 1)); vs += [tuple(c[i] + (u * math.cos(a + ph) + q * math.sin(a + ph)) * k) for a in (0, 2.094, 4.189)]
        fs += [(b + i * 3 + a, b + i * 3 + (a + 1) % 3, b + i * 3 + 3 + (a + 1) % 3, b + i * 3 + 3 + a) for i in range(m - 1) for a in range(3)] + [(b + m * 3 - 3, b + m * 3 - 2, b + m * 3 - 1)]; at += [(int(kv[n]), a, i / (m - 1), (i + 1) / (m - 1)) for i in range(m - 1) for a in range(3)] + [(int(kv[n]), 0, .9, 1.)]; cv += [col[kv[n]]] * (m * 3)
    out = []
    for g, (vs, fs, at, cv) in G.items():
        o = add('GD40b_Fray' + g, vs, fs); o.data.polygons.foreach_set('use_smooth', [len(f) == 4 for f in fs])
        for i, k in enumerate(('yv', 'ya', 'y0', 'y1')): o.data.attributes.new(k, 'FLOAT', 'FACE').data.foreach_set('value', [float(a[i]) for a in at])
        o.data.attributes.new('Col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate([np.array(cv, F) ** 2.2, np.ones((len(cv), 1), F)], 1).ravel()); out.append(o)
    print('FRINGE', len(T), {g: len([1 for q in grp.values() if q == g]) for g in 'ABC'}, 'COL', col.round(2).tolist(), flush=True); return out, col


def swatches(col):
    """紗線樣本：低模三角柱、高模圓柱（兩股絞成）。放在 z = −3，烘完就刪。"""
    W_, H_ = 48, 256; v, u = np.mgrid[0:H_, 0:NV * W_]; k = u // W_; u = (u % W_) / W_; v = v / H_; r = np.random.default_rng(4); n = box(r.random((H_, NV * W_)).astype(F), 2, 1) * 1.; n = (n - n.mean()) / n.std(); s = box(np.repeat(r.random((H_, NV)), W_, 1).astype(F), 9, 1); g = (.66 + .44 * np.abs(np.cos(PI * (u * 2 + v * 9))) ** .7) * (1 + .07 * n) * (.72 + .56 * s) * (.78 + .22 * sm(v, 0, .12)); f = os.path.join(CACHE, 'gd40_yarn.png'); PP.write(np.array(col, F)[k] * g[..., None].astype(F), f)
    m = bpy.data.materials.new('GD_Yarn'); N, L, B = K.nodes(m); q = N.new('ShaderNodeUVMap'); q.uv_map = 'UVMap'; t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f, check_existing=True); L.new(q.outputs[0], t.inputs[0]); c = SM.adjust(N, L, t.outputs['Color'], (1.22, 1.20, 1.22), 1., 1.); L.new(c, B.inputs['Base Color']); L.new(K.bump(N, L, SM._lum(N, L, t.outputs['Color']), .8, .0012), B.inputs['Normal']); B.inputs['Roughness'].default_value = .95; B.inputs['Specular IOR Level'].default_value = .16; out = []
    for nm, nu, r_, nl in (('sw_hi', 14, SWR * .80, 24), ('sw_lo', 3, SWR, 1)):
        vs, fs, uv, at = [], [], [], []
        for k in range(NV):
            b = len(vs); y = -.4 + k * .05; vs += [(-.3 + SWL * i / nl, y + r_ * math.cos(2 * PI * j / nu + PI), -3 + r_ * math.sin(2 * PI * j / nu + PI)) for i in range(nl + 1) for j in range(nu)]
            for i in range(nl):
                for j in range(nu): fs.append((b + i * nu + j, b + i * nu + (j + 1) % nu, b + (i + 1) * nu + (j + 1) % nu, b + (i + 1) * nu + j)); uv += [((k + a / nu) / NV, 1 - c_ / nl) for a, c_ in ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))]; at.append(1 + k * 3 + j)
        o = add(nm, vs, fs, m); o.data.uv_layers.new(name='UVMap').data.foreach_set('uv', [q for a in uv for q in a]); nu == 3 and o.data.attributes.new('sw', 'INT', 'FACE').data.foreach_set('value', at); out.append(o)
    return out


def yarn_uv(so, target):
    """每根線頭照自己的種類、哪一面、哪一段，到樣本上取貼圖座標。"""
    me, tm = so.data, target.data; g = lambda m, a, t=F: (lambda x: (m.attributes[a].data.foreach_get('value', x), x)[1])(np.empty(len(m.polygons), t)); sw = g(tm, 'sw', np.int32); tu = tm.uv_layers.active.data; Tq = {int(sw[p.index]) - 1: [tu[l].uv.copy() for l in p.loop_indices] for p in tm.polygons if sw[p.index] > 0}; yv, ya, y0, y1 = (g(me, k) for k in ('yv', 'ya', 'y0', 'y1')); su = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        q = Tq[int(yv[p.index]) * 3 + int(ya[p.index])]; A, B_ = (lambda t: q[0].lerp(q[3], t)), (lambda t: q[1].lerp(q[2], t)); a, b = float(y0[p.index]), float(y1[p.index]); c = [A(a), B_(a), B_(b), A(b)] if len(p.vertices) == 4 else [A(a), B_(a), A(b).lerp(B_(b), .5)]
        for l, t in zip(p.loop_indices, c): su.data[l].uv = t


# ---------- 竹竿：從圖上剪下來拉直，正面、背面各半圈 ----------
def strip(a, ties, name):
    """拉直的竹竿：綁繩和布蓋住的地方拿左右的竹子翻過來補；上亮下暗的明暗攤平六成。"""
    f = a.min(2) < .86; top = np.argmax(f, 0).astype(float); x = np.arange(WW); ok = (x > 48) & (x < 1486) & (np.abs(x[:, None] - np.array(ties)).min(1) > 26); t = box(np.interp(x, x[ok], top[ok])[:, None].astype(F), 12, 2)[:, 0]; R = np.arange(2, 36); y = t[None] + R[:, None]; i = np.floor(y).astype(int); g = (y - i)[..., None].astype(F); s = a[i, x[None]] * (1 - g) + a[i + 1, x[None]] * g
    for r in range(len(R)):
        bad = ~((s[r, :, 0] - s[r, :, 2] > .04) & (s[r].min(1) < .8)) | (np.abs(x[:, None] - np.array(ties)).min(1) < 24) | (x < 46) | (x > 1488); bad = box(bad[:, None].astype(F), 3, 1)[:, 0] > .3; d = np.diff(np.concatenate([[0], bad.astype(np.int8), [0]]))
        for p, q in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)):
            if q - p > 220 or (p > 0 and q < WW and q - p < 1): continue
            for u in range(p, q):
                l, r_ = 2 * p - 1 - u, 2 * q - u; L_ok, R_ok = l >= 48, r_ < 1486; w = float(sm((u - p) / max(1, q - p), .35, .65)); w = 1. if not L_ok else 0. if not R_ok else w; s[r, u] = s[r, max(48, min(WW - 1, l))] * (1 - w) + s[r, min(1485, max(0, r_))] * w
    l = np.median((s @ LUM)[:, 60:1470], 1); g = (np.median(l) / l) ** .6; f = os.path.join(CACHE, name); PP.write(s * g[:, None, None].astype(F), f); return f, t


(fr_f, top_f), (fr_b, _) = strip(raw, TF, 'gd40_rod_f.png'), strip(rawB, TB, 'gd40_rod_b.png'); NODE = [(x - X0) / S for x in (361, 700, 794, 1105, 1190)]; cz = lambda x: ROD + (38.2 - float(np.interp(x * S + X0, np.arange(WW), top_f))) / S
def rod(nx, nr, name, mats=None):
    """竹竿：竹節鼓一圈，兩頭是空心的（洞是第二個材質）。"""
    a, b = (43 - X0) / S, (1491 - X0) / S; xs = np.unique(np.concatenate([np.linspace(a, b, nx), *[[n - .0045, n, n + .0045] for n in NODE]])); xs = np.concatenate([[a, a + .0022], xs[(xs > a + .003) & (xs < b - .003)], [b - .0022, b]]); co, mi = [], []
    for x in xs: k = RR_ * (1 + sum(.075 * math.exp(-((x - n) / .0040) ** 2) for n in NODE) - (.09 if x in (a, b) else 0)); co += [(x, -math.cos(t) * k, cz(x) + math.sin(t) * k) for t in np.arange(nr) / nr * 2 * PI]
    n = len(xs); fs = [(i * nr + j, (i + 1) * nr + j, (i + 1) * nr + (j + 1) % nr, i * nr + (j + 1) % nr) for i in range(n - 1) for j in range(nr)]; mi = [0] * len(fs)
    for x, sg, base in ((a, 1, 0), (b, -1, (n - 1) * nr)):                                  # 端面：竹壁一圈、往裡 1.4 公分的洞
        k = len(co)
        for r, dx in ((.58, 0.), (.52, .014)): co += [(x + sg * dx, -math.cos(t) * RR_ * r, cz(x) + math.sin(t) * RR_ * r) for t in np.arange(nr) / nr * 2 * PI]
        rg = [(base + j, base + (j + 1) % nr, k + (j + 1) % nr, k + j) for j in range(nr)] + [(k + j, k + (j + 1) % nr, k + nr + (j + 1) % nr, k + nr + j) for j in range(nr)] + [tuple(range(k + nr, k + 2 * nr))]; fs += rg if sg > 0 else [f[::-1] for f in rg]; mi += [1] * nr + [2] * (nr + 1)
    o = add(name, co, fs)
    if mats: [o.data.materials.append(m) for m in mats]; o.data.polygons.foreach_set('material_index', mi)
    return o


def rod_uv(back):
    def uv(P): t = np.degrees(np.arctan2(P[:, 2] - np.array([cz(x) for x in P[:, 0]]), P[:, 1] if back else -P[:, 1])); return np.stack([771.5 - P[:, 0] * 1165. if back else P[:, 0] * S + X0, 17 - np.clip(t, -90, 90) / 90 * 15.5, t * 0], 1)
    return uv


def plain(name, col, rough=.9): m = bpy.data.materials.new(name); N, L, B = K.nodes(m); B.inputs['Base Color'].default_value = (*col, 1); B.inputs['Roughness'].default_value = rough; B.inputs['Specular IOR Level'].default_value = .16; return m
RV = [PP.View(f, (1, 0, 0, 0), (0, 1, 0, 0), d, cf=(n, rod_uv(b)), full=True, clean=True) for f, d, n, b in ((fr_f, (0, -1, 0), 'rf', False), (fr_b, (0, 1, 0), 'rb', True))]
RM = [PP.node_mat('GD_Rod', RV, CACHE, ('w0', 'w1'), gain=(.84, .84, .86), rough=(.70, .92), bump=.9, dist=.0014), plain('GD_RodEnd', (.24, .15, .080)), plain('GD_RodHole', (.018, .012, .008))]
def rod_attrs(o):
    co = cos(o); w = sm(-co[:, 1], -.003, .003); vat(o, 'w0', w); vat(o, 'w1', 1 - w); vat(o, 'mo', np.full(len(co), .6)); [o.data.attributes.new(v.cf[0], 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', v.cf[1](co).astype(F).ravel()) for v in RV]; return o


# ---------- 綁繩：從布前面下去、穿過布、從竹竿後面繞上來，三圈多 ----------
TR = .0042; yf = YT + TH / 2 + TR + .0006; yb = RR_ + TR + .0006; LOOP = C.cr([(-yf + .0006, -.0150), (-yf, -.0010), (-.0178, .0150), (-.0010, RR_ + TR + .0008), (.0152, .0136), (yb, 0), (.0186, -.0125), (.0095, -.0212), (-.0080, -.0252), (-.0195, -.0225)], 8, True); LS = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.vstack([LOOP, LOOP[:1]]), axis=0).T))])
def loop_at(s):
    s = (s % 1.) * LS[-1]; P = np.vstack([LOOP, LOOP[:1]]); return float(np.interp(s, LS, P[:, 0])), float(np.interp(s, LS, P[:, 1]))
def tie_path(c, turns=3, n=28):
    o = []; m = int(turns * n)
    for i in range(m + 1): y, z = loop_at(.862 + i / n); w = (i / m - .5) * .0205; k = .5 + .5 * np.clip(z / .02, -1, 1); o.append(V((c + w * (.78 + .30 * k) + .0009 * math.sin(i * 1.3), y - .0012 * math.sin(i * .9) * (z > 0), cz(c) + z)))
    return o
def tie_low(c, name, n=14):
    """低模的綁繩：一條帶三道稜的寬帶子繞一圈。"""
    pr = [(-.0148, -.5), (-.0136, .7), (-.0068, .30), (0, .95), (.0068, .30), (.0136, .7), (.0148, -.5), (0, -.9)]; k = len(pr); P = [V((0, *loop_at(i / n))) for i in range(n)]; co = []
    for i in range(n):
        t = (P[(i + 1) % n] - P[i - 1]).normalized(); w = t.cross(V((1, 0, 0))); w = w if w.dot(P[i] - V((0, 0, -.003))) > 0 else -w; h = .78 + .30 * (.5 + .5 * max(-1, min(1, P[i].z / .02))); co += [tuple(P[i] + V((c + a * h, 0, cz(c))) + w * b * TR) for a, b in pr]
    o = add(name, co, [(i * k + j, i * k + (j + 1) % k, (i + 1) % n * k + (j + 1) % k, (i + 1) % n * k + j) for i in range(n) for j in range(k)]); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free(); return o


ROPE = CP.rope_mat((1.00, 1.28, 1.80), 'GD_TieRope'); lod = int(arg('lod', 0)); CELL = ((.022, 1.6, 90), (.036, 3.4, 500), (.075, 8., 6000)); hi = sheets() + [rod_attrs(rod(260, 40, 'hi_rod', RM))] + [SM.cord('hi_tie', tie_path(c), TR, ROPE, 8, .006) for c in TIE]
lo_c, lo_r, lo_t = cloth_low(*CELL[lod]), rod(9, 10, 'GD40b_Rod'), [tie_low(c, 'GD40b_Tie') for c in TIE]; FR, YCOL = fringe(); LOW = [lo_c, lo_r, *lo_t, *FR]; print('FOLD', DM.min().round(4), DM.max().round(4), 'LOW', {x.name: Q.tris(x) for x in LOW}, sum(Q.tris(x) for x in LOW), flush=True)
co = np.concatenate([cos(x) for x in LOW]); lo_, hi_ = co.min(0), co.max(0); off = np.array([0., (lo_[1] + hi_[1]) / 2, lo_[2]]); off[0] = (lo_[0] + hi_[0]) / 2; S3 = hi_ - lo_; print('GD SIZE', SID, S3.round(3), 'OFF', off.round(4), flush=True); T_ = Matrix.Translation(V([-float(q) for q in off])); done = set()
look = arg('look')
if look:                                                                                 # 低模直接貼投影：布分正反兩張，竹竿和繩子用高模
    n = len(lo_c.data.polygons) // 2; P = cos(lo_c); fs = [tuple(p.vertices) for p in lo_c.data.polygons]; prev = [add('pv', P, fs[:n], CLOTH), add('pv', P, fs[n:], CLOTH)]; attrs(prev[0], (1, 0)); attrs(prev[1], (0, 1)); prev[1].data.transform(Matrix.Translation((0, .0004, 0))); YM = plain('GD_YarnLook', (1, 1, 1), .95); N, L = YM.node_tree.nodes, YM.node_tree.links; a = N.new('ShaderNodeAttribute'); a.attribute_name = 'Col'; sc = N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs['Scale'].default_value = 1.2; L.new(a.outputs['Color'], sc.inputs[0]); L.new(sc.outputs[0], next(q for q in N if q.type == 'BSDF_PRINCIPLED').inputs['Base Color'])
    for x in FR: x.data.materials.append(YM)
    [bpy.data.objects.remove(x) for x in hi if x.name.startswith('hi_sheet')]; [bpy.data.objects.remove(x) for x in [lo_c, lo_r, *lo_t]]; hi = [x for x in bpy.data.objects if x.type == 'MESH']; LOW = []
for x in hi + LOW:
    x.data.transform(T_); x.data.update()
    for m in x.data.materials:
        if m and m.name not in done:
            done.add(m.name)
            for n in list(m.node_tree.nodes):
                if n.type == 'VECT_MATH' and n.operation == 'DOT_PRODUCT' and n.inputs[0].is_linked and n.inputs[0].links[0].from_node.type == 'NEW_GEOMETRY': PP.shift(m.node_tree, n, off)
if look:
    os.makedirs(look, exist_ok=True); tag = arg('tag', 'r1'); bpy.context.view_layer.update()
    if 'clay' in AV: Q.clay()
    Q.stage(wall=False, samples=int(arg('samples', 16)), sun=tuple(map(float, arg('sun', '46,10,-32').split(',')))); only = arg('shots'); m = float(S3[2]) / 2; B = float(S3[0]); D_ = B * 9; w = 36 * D_ / (B * 1.06); rs = (1200, 860)
    SH = [('tvfront', (0, -D_, m), (0, 0, m), w, rs), ('tvside', (D_, 0, m), (0, 0, m), w, rs), ('tvback', (0, D_, m), (0, 0, m), w, rs), ('ref34', (.95, -1.55, .95), (0, 0, .42), 46, rs), ('back34', (-.95, 1.55, .95), (0, 0, .42), 46, rs), ('hem', (-.62, -.62, .30), (-.38, 0, .16), 55, rs), ('tie', (-.05, -.42, .95), (-.18, 0, .76), 60, rs), ('tieb', (.05, .42, .95), (.16, 0, .76), 60, rs), ('end', (.95, -.45, .95), (.56, 0, .76), 60, rs), ('patch', (.62, -.62, .42), (.36, 0, .22), 55, rs)]
    for n, a, b, l, r_ in SH:
        if (n in only.split(',')) if only else n in ('tvfront', 'tvback', 'tvside', 'ref34'): Q.shoot(os.path.join(look, f'{SID}_{n}_{tag}.png'), a, b, l, r_)

# ---------- 烘焙、輸出 ----------
if 'build' in AV:
    names = D.tag_parts(LOW); hs, ls = swatches(YCOL); Q.set_attr(ls, 'cid', [float(names.index('GD40b_Rod'))] * len(ls.data.vertices)); hi.append(hs)
    for x in [lo_c, lo_r, *lo_t, ls]: [x.data.uv_layers.remove(u) for u in list(x.data.uv_layers)]; x.data.uv_layers.new(name='UVMap')
    lo = Q.join([lo_c, lo_r, *lo_t, ls], 'lo_all'); Q.bake_atlas = lambda objs, base, size, **k: C.bake_hi(hi, objs[0], base, size, ext=.006, unwrap=flat, sets=[([x for x in hi if x.name[:len(k)] == k or (k == 'hi_rod' and x == hs)], {names.index(n)}) for k, n in (('hi_sheet', 'GD40b_Cloth'), ('hi_rod', 'GD40b_Rod'), ('hi_tie', 'GD40b_Tie'))]); Q.tri_ngons = lambda objs: None; Q.apply_mods = lambda objs: None; Q.flatten = lambda objs, n: objs[0]; fray = Q.join(FR, 'GD40b_FrayAll'); FIT = {}
    def flat(o):
        """布的正反面各攤成一整塊（直接用 x、z），其他零件自動攤，再調成同樣的密度。"""
        def sel(f): b = bmesh.from_edit_mesh(o.data); L = b.faces.layers.int['sd']; [q.select_set(f(q[L])) for q in b.faces]; bmesh.update_edit_mesh(o.data); return b, L
        sel(lambda k: k == 0); bpy.ops.uv.smart_project(angle_limit=math.radians(72), island_margin=.002, area_weight=.7, scale_to_bounds=False); b, L = sel(lambda k: True); ul = b.loops.layers.uv.active
        for q in b.faces:
            if q[L]:
                for l in q.loops: l[ul].uv = (l.vert.co.x if q[L] == 1 else 3 - l.vert.co.x, l.vert.co.z)
        bmesh.update_edit_mesh(o.data); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale()
    def pieces(me):
        """三片布、正反兩面，一共六塊：每個面屬於哪一塊（相連的面算同一塊），附上每塊的面心和面積。"""
        sd = np.zeros(len(me.polygons), np.int32); me.attributes['sd'].data.foreach_get('value', sd); up = {}
        def root(a):
            while up.setdefault(a, a) != a: up[a] = up[up[a]]; a = up[a]
            return a
        for p in me.polygons:
            if sd[p.index]: v = [(int(sd[p.index]), i) for i in p.vertices]; [up.__setitem__(root(a), root(v[0])) for a in v[1:]]
        o = {}; [o.setdefault(root((int(sd[p.index]), p.vertices[0])), []).append(p) for p in me.polygons if sd[p.index]]; return o
    def clean(g):
        o = g['Curtain']; b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[v for v in b.verts if v.co.z < -1], context='VERTS'); b.to_mesh(o.data); b.free(); me = o.data; ul = me.uv_layers.active.data; er = 0.; out = 0.
        for r, ps in pieces(me).items():                                                # 布的貼圖座標是平面投影：一塊一塊反推公式，遠景的布照同一個公式貼
            q = [(tuple(me.vertices[me.loops[l].vertex_index].co[i] for i in (0, 2)) + (1.,), tuple(ul[l].uv)) for p in ps for l in p.loop_indices]; A, U = np.array([a for a, _ in q]), np.array([u for _, u in q]); k = np.ones(len(A), bool)
            for _ in range(40): M, *_ = np.linalg.lstsq(A[k], U[k], rcond=None); e = np.abs(A @ M - U).max(1); k = e < max(.0015, float(np.percentile(e[k], 96)))     # 只靠一個點連著的小三角形會被另外放到別處，先排除
            er = max(er, float(e[k].max())); out = max(out, 1 - k.mean()); FIT[r] = (r[0], np.array([tuple(p.center) for p in ps])[:, (0, 2)], M)
        print('FIT', len(FIT), '塊，最大誤差', er, '另外放的', round(out, 4), flush=True)
        if er > .003 or out > .04: raise SystemExit('布的貼圖不是平的')
        for n in ('sw', 'yv', 'ya', 'y0', 'y1', 'Col'):
            if n in me.attributes: me.attributes.remove(me.attributes[n])
    RD = {'GD40b_Cloth': (0, 0), 'GD40b_Rod': (.70, .38), 'GD40b_Tie': (.62, .30), 'GD40b_FrayA': (1, 1), 'GD40b_FrayB': (1, 0), 'GD40b_FrayC': (0, 0)}
    def lodp(o, k):
        D.lod_by_part(o, k, names, RD); c = cloth_low(*CELL[k]); c.data.transform(T_); Q.set_attr(c, 'cid', [float(names.index('GD40b_Cloth'))] * len(c.data.vertices)); me = c.data; u = me.uv_layers.new(name='UVMap').data
        for r, ps in pieces(me).items():
            cs = np.array([tuple(p.center) for p in ps])[:, (0, 2)]; ar = np.array([p.area for p in ps]); cand = [f for f in FIT.values() if f[0] == r[0]]; near = np.array([[np.hypot(*(f[1] - c_).T).min() for f in cand] for c_ in cs]).argmin(1); M = cand[int(np.bincount(near, ar, len(cand)).argmax())][2]       # 這一塊是哪一片布：面積過半的說了算
            for p in ps:
                for l in p.loop_indices: v = me.vertices[me.loops[l].vertex_index].co; u[l].uv = np.array((v.x, v.z, 1.)) @ M
        me.materials.append(o.data.materials[0]); j = o.copy(); j.data = o.data.copy(); bpy.context.scene.collection.objects.link(j); j = Q.join([j, c], o.name + '_c'); old = o.data; o.data = j.data; bpy.data.objects.remove(j); bpy.data.meshes.remove(old); print('LOD CLOTH', k, Q.tris(o), flush=True)
    f_ = lambda a: tuple(float(q) for q in np.array(a) - off); info = dict(name_zh='村外官道 客棧門簾 GD40b', work_pack='docs/execution/2026-12-21/B-102h-josh.md', placement='⑨ 客棧門口（擺放由核心組做）', note='三片藍布半截門簾，下半曬白、邊緣抽絲、破了幾個洞、一塊補丁，用麻繩綁在竹竿上。沒有字、沒有圖案。', reference='art/references/GD40/（Codex image_gen 出的三視圖和放大圖 hi/；選用與理由見 prompt.txt）',
                method='布邊、破洞、線頭從放大參考圖描出來（art/source/a2-road-b/gd_curtain.py），皺摺由圖上的明暗推算；顏色用同一批自己出的圖投影（photo_proj.py）烘到低模；線頭共用一小塊紗線樣本貼圖', double_sided='布是有厚度的，不需要雙面', origin_note='原點＝外框底部中心、z = 0 在最低點；正面朝 Blender −Y（Unity −Z）')
    d, L, cl = Q.run_build(SID, VER, [('Curtain', [lo])], TEX, info, [(f_((-.62, -.022, ROD - .022)), f_((.62, .022, ROD + .022)))], [('Socket_PoleL', f_((-.62, 0, cz(-.61)))), ('Socket_PoleR', f_((.62, 0, cz(.61))))], ratios=((1, .98), (2, .98)), strands=[(fray, 'Curtain', yarn_uv)], lod_pre=lodp, post=clean)
    for x in hi: bpy.data.objects.remove(x)
    Q.validate(d, SID, VER, {'size': tuple(float(q) for q in S3), 'materials': 1, 'ctol': .06, 'tol': .03})
