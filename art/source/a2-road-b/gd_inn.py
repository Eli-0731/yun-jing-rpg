# A2 村外官道 GD20 路邊小客棧（工作包 2026-12-21 B，joshsu54）。
#   v002：照放大重畫的參考圖（art/references/GD20/hi）整棟重做。牆面、石臺、木料的形狀和顏色都從圖上來（inn_photo.py）；重複的零件（瓦、椽頭、欄杆直條、窗）只做幾種，貼圖共用。
#   原點＝外框底部中心，z = 0 是門口外的地面；正面 −Y。
#   blender -b -P art/source/a2-road-b/gd_inn.py -- look=<資料夾> tag=r1 [clay|low] [parts=wall,stone] [samples=24] [shots=front,side]
#   blender -b -P art/source/a2-road-b/gd_inn.py -- build [only=<組>]
import bpy, bmesh, collections, os, sys, math, time
import numpy as np
from mathutils import Matrix, Vector as V
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'kit')]
import qy_common as Q
import clay_sdf as C
import photo_proj as PP
import scan_mats as SM
import prop_parts as D
import tack_photo as T
import jar_photo as JP
import inn_photo as I
from qy_common import K, arg, AV
SID, VER = 'GD20_RoadInn', arg('ver', 'v002'); Q.clear(); only = arg('parts'); on = lambda n: not only or n in only.split(','); PI = math.pi; t0 = time.time(); lap = lambda s: print('GD20 T', s, round(time.time() - t0, 1), flush=True)
low, look = 'low' in AV, arg('look'); BUILD, GO = 'build' in AV, arg('only'); MERGE = BUILD and 'parts' in AV; NEED = (False,) if low or MERGE else (True,) if look else (True, False)      # 試拍只做一種，烘焙兩種都做
_faces = T.faces
def faces1(S, E=None):
    """一根方木的四個面一定要用不同的圖槽，不然後面的會蓋掉前面的（那一面變黑）。"""
    if len({v[0] for v in S.values()}) < len(S): DUP.append({k: v[0] for k, v in S.items()})
    return _faces(S, E)
T.faces = faces1; DUP = []
JOIN = ('Win', 'Leaf', 'Door', 'Threshold', 'Shelf', 'CTop', 'CFoot', 'Bench', 'Rail', 'RPost', 'Bal')
def grp(g, n):
    """零件歸到哪一套貼圖：灰泥、木板、梁柱、門窗欄杆、石頭、瓦和雜物。"""
    return ('Lime' if n.startswith('Lime') else 'Plank') if g == 'Wall' else ('Joinery' if n.startswith(JOIN) else 'Frame') if g == 'Wood' else 'Stone' if g == 'Stone' else 'RoofProps'
REG = []                                                                                     # 每一種零件：(組, 名字, 高模, 低模, [複本的矩陣…])；第一個的位置就是它自己擺的地方
def part(g, name, fn, copies=(), cut=None, flip=(), lod=None):
    """cut＝{第幾個複本: [(點, 朝外的法線)…]}：超過那個平面的切掉；flip＝哪幾個複本要翻面（布的背面）。"""
    assert name not in [q['n'] for q in REG], name; r = dict(g=grp(g, name), n=name, hi=None, lo=None, c=[np.array(c, float) for c in copies], cut=cut or {}, flip=set(flip), lod=lod, at=np.eye(4))
    for h in NEED:
        if h and BUILD and GO != r['g']: continue                                                 # 分組烘：別組只要低模（當遮擋）
        o = fn(h)
        if o is None: continue
        o.name = name; r['hi' if h else 'lo'] = o
    REG.append(r); return r
def put(g, name, fn, Ms, cut=None, **k):
    """零件在自己的座標裡做，再擺到 Ms 的每一個位置；第一個位置就是拿來烘貼圖的那一件。"""
    r = part(g, name, fn, [np.array(m) @ np.linalg.inv(Ms[0]) for m in Ms[1:]], {i - 1: v for i, v in (cut or {}).items()}, **k); r['at'] = np.array(Ms[0], float); [x.data.transform(Matrix(r['at'].tolist())) for x in (r['hi'], r['lo']) if x]; return r
def frame(o, x, y, z, s=(1, 1, 1)): m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = np.array(x, float) * s[0], np.array(y, float) * s[1], np.array(z, float) * s[2], o; return m
nz_ = lambda v: np.array(v, float) / np.linalg.norm(v)
MIRX = np.diag([-1., 1, 1, 1])
def tr(x=0, y=0, z=0): m = np.eye(4); m[:3, 3] = x, y, z; return m
def about(c, M3):
    """繞著 c 這一點轉／縮放。"""
    m = np.eye(4); m[:3, :3] = M3; return tr(*c) @ m @ tr(*(-np.array(c, float)))
def rz(d): c, s = math.cos(math.radians(d)), math.sin(math.radians(d)); return np.array(((c, -s, 0), (s, c, 0), (0, 0, 1.)))


def again2(O, U, W, lu, lv, r, more=()):
    """兩個方向各鋪 r 段。"""
    o = [a @ b for b in again(O, W, lv, r[1]) for a in again(O, U, lu, r[0])]; return o[1:] + [np.array(q, float) @ m for q in more for m in o]
def again(O, W, lv, n):
    """沿 W 鋪 n 段、一正一反：每一段的矩陣，第一段是零件自己。"""
    W = np.array(W, float); w0 = float(W @ np.array(O, float)); L = lv / n; o = []
    for i in range(n):
        m = np.eye(4)
        if i % 2: m[:3, :3] -= 2 * np.outer(W, W); m[:3, 3] = W * ((i + 1) * L + 2 * w0)
        else: m[:3, 3] = W * i * L
        o.append(m)
    return o

# ---------- 牆 ----------
G = {'lime': (.80, .80, .80), 'plank': (.80, .80, .80), 'stone': (.70, .68, .68), 'room': (1.15, 1.10, 1.04)}
def wmat(n, k): return JP.img_mat('GD_I' + n, os.path.join(I.HI, n + '.png'), G[k], (.9, .93 if k != 'stone' else .90), .55, .0012, spec=.12 if k != 'stone' else .2)
if on('wall'):
    A = {}
    def W(name, n, k, *a, copies=(), **kw):
        if not os.path.exists(os.path.join(I.HI, n + '.png')): print('缺圖', n); return
        m = A.setdefault(n, wmat(n, k)) if True in NEED else None; part('Wall', name, lambda h: I.wall(name, n, *a, hi=h, mat=m if h else None, **kw), copies)
    zl, zh = I.ZB - .02, I.ZP0 + .03; yf, yb, xs = I.YG0 - .07, I.YG1 + .07, I.XG + .07; uf, ub, us = I.YU0 - .03, I.YU1 + .03, I.XU + .03; zu, zv = 3.95, 6.07; fx, fz = I.FX, I.FZ
    W('LimeF1', 'W1', 'lime', 'F', -3.99, -1.76, zl, zh, yf, [(fx(385), fx(510), fz(757), fz(648))], tri=1800); W('LimeF2', 'W2', 'lime', 'F', 1.86, 3.99, zl, zh, yf, [(fx(1020), fx(1139), fz(757), fz(648))], tri=1800)
    W('LimeS1', 'S1', 'lime', 'R', I.YS + .11, I.YG1 - .11, zl, zh, xs, tri=2600, copies=[MIRX]); W('LimeS2', 'S1b', 'lime', 'R', I.YG0 + .11, I.YS - .11, zl, zh, xs, tri=700, copies=[MIRX])
    W('LimeB1', 'B1', 'lime', 'B', 3.99, 1.31, zl, zh, yb, tri=1900); W('LimeB2', 'B2', 'lime', 'B', 1.09, -1.56, zl, zh, yb, tri=1900); W('LimeB3', 'B3', 'lime', 'B', -1.78, -3.99, zl, zh, yb, tri=1600)
    W('PlankF1', 'U1', 'plank', 'F', -3.73, -1.54, zu, zv, uf, [(fx(401), fx(511), fz(388), fz(294))], tri=1100); W('PlankF2', 'U2', 'plank', 'F', -1.34, 1.30, zu, zv, uf, [(fx(686), fx(829), fz(398), fz(292))], tri=1200); W('PlankF3', 'U3', 'plank', 'F', 1.50, 3.73, zu, zv, uf, [(fx(995), fx(1108), fz(388), fz(294))], tri=1100)
    W('PlankS', 'S2', 'plank', 'R', I.YU0 + .10, I.YU1 - .10, zu, zv, us, [(I.SY(638), I.SY(784), 5.02, 5.82)], tri=1500, copies=[MIRX]); W('PlankB1', 'BU1', 'plank', 'B', 3.73, 1.27, zu, zv, ub, [(I.BX(546) * .934, I.BX(424) * .934, 4.98, 5.82)], tri=1100); W('PlankB2', 'BU2', 'plank', 'B', 1.07, -1.53, zu, zv, ub, tri=700); W('PlankB3', 'BU3', 'plank', 'B', -1.73, -3.73, zu, zv, ub, [(I.BX(1118) * .934, I.BX(996) * .934, 4.98, 5.82)], tri=1000)
    lap('walls')

# ---------- 柱、樑、門窗、欄杆 ----------
X_, Y_, Z_ = (1., 0, 0), (0, 1., 0), (0, 0, 1.); fx, fz = I.FX, I.FZ
VS = I.slots() if True in NEED else None; WOOD = PP.node_mat('GD_InnWood', VS, I.CACHE, tuple(f'w{i}' for i in range(len(VS))), gain=(.80, .80, .80), rough=(.80, .97), bump=.6, dist=.0014) if VS else None
def B(name, a, b, U, V_, hw, hd, F_, copies=(), rc=.012, lo=(2, 1, 1), re=(.008, .008), h=.006, amp=.008, crack=.018, sd=1, sh=None, g='Wood'):
    a, b = np.array(a, float), np.array(b, float); n = max(3, round(np.linalg.norm(b - a) / .3)); p = a + (b - a) * np.linspace(0, 1, n)[:, None]; return part(g, name, lambda hi: T.bar(name, p, U, V_, hw, hd, rc, F_, VS, WOOD if hi else None, hi, lo=lo, re=re, shape=sh or I.wob(sd), amp=amp, crack=crack, h=h), copies)
def tim(k, a, b, hw, hd, **k_): return I.timber(k, float(np.linalg.norm(np.array(b, float) - np.array(a, float))), hw, hd, **k_)
def stretch(a, b, a2, b2, ax):
    """把 a→b 這一根（沿著 ax 軸）搬成 a2→b2，長度跟著改。"""
    a, b, a2, b2 = (np.array(q, float) for q in (a, b, a2, b2)); m = np.eye(4); s_ = (b2 - a2)[ax] / (b - a)[ax]; m[ax, ax] = s_; m[:3, 3] = (a2 + b2) / 2 - m[:3, :3] @ ((a + b) / 2); return m
if on('timber'):
    # 一樓：四根柱子做成不同的木頭，其他六根用同一份貼圖轉個方向
    z0, z1, g_ = I.ZB - .02, 3.42, I.PG; P = lambda n, k, x, y, copies: B(n, (x, y, z1), (x, y, z0), X_, Y_, g_, g_, tim(k, (0, 0, z1), (0, 0, z0), g_, g_), [tr(*np.subtract(q[:2], (x, y))) @ about((x, y, 0), rz(q[2])) for q in copies], rc=.016, sd=k, lo=(3, 1, 1))
    P('PostA', 0, -I.XG, I.YG0, [(I.XG, I.YG0, 90), (I.XG, I.YG1, 180), (-I.XG, I.YG1, 270)]); P('PostB', 1, I.XF[0], I.YG0, [(I.XK[0], I.YG1, 180)]); P('PostC', 3, I.XF[1], I.YG0, [(I.XK[1], I.YG1, 180)]); P('PostD', 4, I.XG, I.YS, [(-I.XG, I.YS, 180)])
    # 二樓
    z0, z1, g_ = 3.86, 6.44, I.PU; xu = I.XU; P('UPostA', 2, -xu + .03, I.YC, [(xu - .03, I.YC, 90), (-xu, I.YU0, 180), (xu, I.YU0, 270), (xu, I.YU1, 180), (-xu, I.YU1, 90)]); P('UPostB', 5, I.XUF[0], I.YC, [(I.XUF[1], I.YC, 180), (I.XUF[0], I.YU0, 90), (I.XUF[1], I.YU0, 270)]); P('UPostC', 0, I.XUK[0], I.YU1, [(I.XUK[1], I.YU1, 180)])
    # 樑：一間一段，夾在柱子中間
    zb = (I.ZP0 + I.ZP1) / 2; hb = (I.ZP1 - I.ZP0) / 2; g_ = I.PG - .01; yf = I.YG0 - .045; yb = I.YG1 + .045; q1, q2 = (-I.XG + g_, yf, zb), (I.XF[0] - g_, yf, zb); m1, m2 = (I.XF[0] + g_, yf, zb), (I.XF[1] - g_, yf, zb)
    back = lambda a, b: tr(0, yb - yf) @ about((0, yf, 0), rz(180)) if False else None
    def beams(n, k, a, b, hw, hd, U, V_, to, ax, **k_): B(n, a, b, U, V_, hw, hd, tim(k, a, b, hw, hd), [stretch(a, b, p, q, ax) for p, q in to], sd=k + 7, **k_)
    beams('BeamA', 1, q1, q2, hb, .085, Z_, Y_, [((I.XF[1] + g_, yf, zb), (I.XG - g_, yf, zb)), ((-I.XG + g_, yb, zb), (I.XK[1] - g_, yb, zb))], 0); beams('BeamB', 4, m1, m2, hb, .085, Z_, Y_, [((I.XK[1] + g_, yb, zb), (I.XK[0] - g_, yb, zb)), ((I.XK[0] + g_, yb, zb), (I.XG - g_, yb, zb))], 0)
    xs = I.XG + .045; s1, s2 = (xs, I.YS + g_, zb), (xs, I.YG1 - g_, zb); beams('BeamS', 2, s1, s2, hb, .085, Z_, (-1., 0, 0), [((-xs, I.YS + g_, zb), (-xs, I.YG1 - g_, zb))], 1); s1, s2 = (xs, I.YG0 + g_, zb), (xs, I.YS - g_, zb); beams('BeamT', 5, s1, s2, hb, .085, Z_, (-1., 0, 0), [((-xs, I.YG0 + g_, zb), (-xs, I.YS - g_, zb))], 1)
    zq = (I.ZQ0 + I.ZQ1) / 2; hq = (I.ZQ1 - I.ZQ0) / 2; g_ = I.PU - .01; yc = I.YC - .03; yu = I.YU0 - .03; yb = I.YU1 + .04; a, b = (-xu + g_ + .03, yc, zq), (I.XUF[0] - g_, yc, zq); beams('UBeamA', 0, a, b, hq, .08, Z_, Y_, [((I.XUF[1] + g_, yc, zq), (xu - g_ - .03, yc, zq)), ((-xu + g_, yu, zq), (I.XUF[0] - g_, yu, zq)), ((I.XUF[1] + g_, yu, zq), (xu - g_, yu, zq)), ((-xu + g_, yb, zq), (I.XUK[1] - g_, yb, zq)), ((I.XUK[0] + g_, yb, zq), (xu - g_, yb, zq))], 0)
    a, b = (I.XUF[0] + g_, yc, zq), (I.XUF[1] - g_, yc, zq); beams('UBeamB', 3, a, b, hq, .08, Z_, Y_, [((I.XUF[0] + g_, yu, zq), (I.XUF[1] - g_, yu, zq)), ((I.XUK[1] + g_, yb, zq), (I.XUK[0] - g_, yb, zq))], 0)
    xs = xu + .04; a, b = (xs, I.YU0 + g_, zq), (xs, I.YU1 - g_, zq); beams('UBeamS', 5, a, b, hq, .08, Z_, (-1., 0, 0), [((-xs, I.YU0 + g_, zq), (-xs, I.YU1 - g_, zq))], 1); a, b = (xs - .03, I.YC + g_, zq), (xs - .03, I.YU0 - g_, zq); beams('UBeamT', 1, a, b, hq, .08, Z_, (-1., 0, 0), [((-xs + .03, I.YC + g_, zq), (-xs + .03, I.YU0 - g_, zq))], 1)
    xs = xu + .055; zs = 4.045; a, b = (xs, I.YU0 + g_, zs), (xs, I.YU1 - g_, zs); beams('Sill', 3, a, b, .078, .07, Z_, (-1., 0, 0), [((-xs, I.YU0 + g_, zs), (-xs, I.YU1 - g_, zs))], 1); yb = I.YU1 + .055; a, b = (I.XUK[1] + g_, yb, zs), (I.XUK[0] - g_, yb, zs); beams('SillB', 0, a, b, .078, .07, Z_, Y_, [((-xu + g_, yb, zs), (I.XUK[1] - g_, yb, zs)), ((I.XUK[0] + g_, yb, zs), (xu - g_, yb, zs))], 0)
    # 門框
    y = I.YG0 - .070; a, b = (fx(656), y, fz(619.5)), (fx(875), y, fz(619.5)); beams('DoorHead', 2, a, b, .074, .085, Z_, Y_, [], 0); xj = (fx(650.5), fx(880)); a, b = (xj[0], y + .01, 3.18), (xj[0], y + .01, I.ZB); B('DoorJamb', a, b, X_, Y_, .066, .075, tim(5, a, b, .066, .075), [tr(xj[1] - xj[0])]); a, b = (fx(657), I.YG0 - .02, I.ZB + .02), (fx(874), I.YG0 - .02, I.ZB + .02); B('Threshold', a, b, Y_, Z_, .12, .030, tim(1, a, b, .12, .030))
    lap('timber')

def window(tag, l, j, foot, lf, sl, y, copies=(), lat=None):
    """木格窗。全部用正面全景的像素：l＝上楣 (x0, x1, y0, y1)，j＝兩邊立框 (外左, 外右, 寬)，foot＝立框下緣，lf＝窗扇外框 (x0, x1, y0, y1)，sl＝窗台 (x0, x1, y0, y1)。窗條照 win.png 的位置排，每根用圖上自己的那一段。"""
    rect, faces = T.rect, T.faces; o = []; ends = (4, *I.ENDS[0]); wx = lambda p: lf[0] + (p - 160) / (1096 - 160) * (lf[1] - lf[0]); wz = lambda p: lf[2] + (p - 186) / (1198 - 186) * (lf[3] - lf[2]); hz = lambda x0, x1, z0, z1, fl=False: rect(x0, z0, x1, z1, 'x', fl); vt = lambda x0, x1, z0, z1: rect(x0, z0, x1, z1, 'y')
    def H(n, x0, x1, z0, z1, yy, hd, st, k=0, **q): a, b = (fx(x0), yy, (fz(z0) + fz(z1)) / 2), (fx(x1), yy, (fz(z0) + fz(z1)) / 2); hw = (fz(z0) - fz(z1)) / 2; o.append((n, lambda hi, a=a, b=b, hw=hw: T.bar(tag + n, [a, np.add(a, b) / 2, b], Z_, Y_, hw, hd, .007, faces({0: (5, st), 2: (6, st), 1: (1, I.grain(k, 1.3, 2 * hd)), 3: (3, I.grain(k + 2, 1.3, 2 * hd))}, ends), VS, WOOD if hi else None, hi, lo=(1, 1, 1), re=(.004, .004), shape=I.wob(k + 3, .002, .0008), amp=.005, crack=.012, h=.005)))
    def U_(n, x0, x1, z0, z1, yy, hd, st, k=0): a, b = ((fx(x0) + fx(x1)) / 2, yy, fz(z0)), ((fx(x0) + fx(x1)) / 2, yy, fz(z1)); hw = (fx(x1) - fx(x0)) / 2; o.append((n, lambda hi, a=a, b=b, hw=hw: T.bar(tag + n, [a, np.add(a, b) / 2, b], X_, Y_, hw, hd, .006, faces({0: (5, st), 2: (6, st), 1: (1, I.grain(k, 1.1, 2 * hd)), 3: (3, I.grain(k + 2, 1.1, 2 * hd))}, ends), VS, WOOD if hi else None, hi, lo=(1, 1, 1), re=(.004, .004), shape=I.wob(k + 5, .0015, .0008), amp=.005, crack=.012, h=.005)))
    H('Lintel', l[0], l[1], l[2], l[3], y - .052, .070, hz(22, 1230, 64, 178, True), 1); H('Sill', sl[0], sl[1], sl[2], sl[3], y - .056, .074, hz(1230, 22, 64, 178), 4); U_('JambL', j[0], j[0] + j[2], l[3], foot, y - .012, .052, vt(82, 156, 186, 1194), 2); U_('JambR', j[1] - j[2], j[1], l[3], foot, y - .012, .052, vt(1102, 1170, 186, 1194), 3)
    y2 = y + .010; xm = (596, 660); U_('StileL', wx(160), wx(222), lf[2], lf[3], y2, .026, vt(162, 221, 192, 1140), 0); U_('StileM', wx(xm[0]), wx(xm[1]), lf[2], lf[3], y2, .027, vt(602, 657, 255, 1138), 1); U_('StileR', wx(1030), wx(1096), lf[2], lf[3], y2, .026, vt(1032, 1092, 255, 1138), 2); H('RailT', wx(222), wx(1030), wz(186), wz(252), y2 + .002, .024, hz(224, 1028, 190, 248, True), 3); H('RailB', wx(222), wx(1030), wz(1112), wz(1198), y2 + .002, .024, hz(222, 1030, 1146, 1196, True), 5)
    for q, (xa, xb) in enumerate(((222, 598), (658, 1030))):
        for i, (p0, p1) in enumerate((((302, 340), (402, 440), (501, 537)), ((732, 768), (828, 863), (925, 960)))[q]): c = (fx(wx(p0)) + fx(wx(p1))) / 2; o.append((f'BarV{q}{i}', lambda hi, c=c, p0=p0, p1=p1: I.slat(tag, (c, y2 + .008, fz(wz(248))), (c, y2 + .008, fz(wz(1116))), X_, Y_, .0165, .009, 5, vt(p0 + 1, p1 - 1, 258, 1108), VS, WOOD if hi else None, hi)))
        for i, (p0, p1) in enumerate(((353, 391), (485, 522), (619, 656), (738, 774), (856, 893), (985, 1021))): c = (fz(wz(p0)) + fz(wz(p1))) / 2; o.append((f'BarH{q}{i}', lambda hi, c=c, p0=p0, p1=p1, xa=xa, xb=xb: I.slat(tag, (fx(wx(xa)), y2 - .008, c), (fx(wx(xb)), y2 - .008, c), Z_, Y_, .0165, .009, 5, hz(xa + 4, xb - 4, p0 + 1, p1 - 1, True), VS, WOOD if hi else None, hi)))
    for n, fn in o: part('Wood', 'Win' + tag + n, fn, copies)
if on('win'):
    y = I.YG0 - .070; window('A', (372, 521, 631, 644), (381, 514, 8.4), 760.5, (390, 505, 645, 760), (372, 521, 759.5, 770), y, [tr(fx(1079.3) - fx(446.8))])
    y = I.YU0 - .030; L = (378, 532, 272, 287); c = fx(456); zc = 5.42; M = []
    M += [tr(fx(1051.5) - c)]                                                                # 二樓前面右窗
    for x, yy, r_, zz in ((I.XU + .030, I.SY(711), 90, 5.42), (-I.XU - .030, I.SY(711), -90, 5.42), (I.BX(485) * .934, I.YU1 + .030, 180, 5.40), (I.BX(1057) * .934, I.YU1 + .030, 180, 5.40)): M.append(tr(x, yy, zz) @ about((0, 0, 0), rz(r_)) @ tr(-c, -y, -zc))
    window('B', L, (390, 519, 8.), 410, (397.6, 514.6, 290, 392), (386, 523, 391.5, 400.5), y, M); window('M', (658, 854, 272, 287), (668, 843, 11.), 415, (682.5, 832.5, 287.5, 414), (668, 843, 414, 425), y)
    lap('win')

if on('door'):
    # 門扇：立框、橫檔、中間一整片直板（板縫照圖）；往外開到底，貼著牆
    rect, faces = T.rect, T.faces; px = lambda p: (p - 706) / 648.; pz = lambda p: 2.905 - (p - 52) / 648.; xh, yh = fx(671.5), I.YG0 - .205; M = tr(xh, yh) @ about((0, 0, 0), rz(4.)); X0, Y0 = tuple(M[:3, 0]), tuple(M[:3, 1]); at = lambda x, y, z: tuple((M @ np.array((x, y, z, 1.)))[:3]); mir = [tr(2 * (fx(671.5) + fx(862)) / 2) @ MIRX]
    def lf_(n, a, b, U, hw, hd, st, k, **q): B('Leaf' + n, at(*a), at(*b), U, Y0, hw, hd, faces({0: (9, st), 2: (10, st), 1: (1, I.grain(k, 2.2, 2 * hd)), 3: (3, I.grain(k + 1, 2.2, 2 * hd))}, (4, *I.ENDS[k % 4])), mir, rc=.006, lo=(1, 1, 1), re=(.004, .004), h=.005, amp=.006, sd=k, sh=I.wob(k, .0015, .0008), **q)
    lf_('Lip', (px(296), .010, pz(56)), (px(296), .010, pz(1478)), X0, (px(322) - px(272)) / 2, .017, rect(276, 56, 306, 1478), 0); lf_('StileL', (px(348), 0, pz(54)), (px(348), 0, pz(1480)), X0, (px(380) - px(315)) / 2, .028, rect(330, 56, 379, 1478), 1); lf_('StileR', (px(679), 0, pz(54)), (px(679), 0, pz(1480)), X0, (px(706) - px(652)) / 2, .028, rect(654, 56, 704, 1478), 4)
    for n, z0, z1, k in (('RailT', 55, 140, 2), ('RailM', 727, 836, 3), ('RailB', 1378, 1480, 5)): lf_(n, (px(379), .001, (pz(z0) + pz(z1)) / 2), (px(653), .001, (pz(z0) + pz(z1)) / 2), Z_, (pz(z0) - pz(z1)) / 2, .025, rect(382 + (40 if n == 'RailM' else 0), z0 + 3, 650, z1 - 3, 'x', True), k)
    lf_('Panel', (px(516), .004, pz(138)), (px(516), .004, pz(1380)), X0, (px(653) - px(379)) / 2, .013, rect(382, 144, 650, 1374), 0)
    lap('door')

if on('rail'):
    rect, faces = T.rect, T.faces; yr = I.YR; xp = [fx(320.5), fx(590), fx(925), 2 * 0 + 3.83]; xp[0] = -3.835; hz = lambda y0, y1, fl=True: rect(160, y0, 1238, y1, 'x', fl); L_ = xp[2] - xp[1]
    ZR = {'Top': (4.73, .052, .046, (164, 209)), 'Mid': (4.545, .040, .034, (273, 311)), 'Low': (4.080, .038, .036, (508, 545)), 'Edge': (3.895, .070, .066, (587, 656))}
    for i, (n, (z, hw, hd, (p0, p1))) in enumerate(ZR.items()):
        y = yr - (.010 if n == 'Edge' else 0); a, b = (xp[1] + .09, y, z), (xp[2] - .09, y, z); xs = xp[3]; to = [stretch(a, b, (xp[0] + .09, y, z), (xp[1] - .09, y, z), 0), stretch(a, b, (xp[2] + .09, y, z), (xp[3] - .09, y, z), 0)]; s_ = (I.YU0 - .10 - yr - .09) / (b[0] - a[0])
        for sg in (-1, 1): m = np.eye(4); c0 = np.array(((a[0] + b[0]) / 2, y, z)); R_ = rz(90 * sg); R_ = R_ @ np.diag((s_, 1, 1)); m[:3, :3] = R_; m[:3, 3] = np.array((sg * xs, (yr + .09 + I.YU0 - .10) / 2, z)) - R_ @ c0; to.append(m)
        B('Rail' + n, a, b, Z_, Y_, hw, hd, faces({0: (7, hz(p0, p1)), 2: (8, hz(p0, p1, False)), 1: (1, I.grain(i, 2.7, 2 * hd)), 3: (3, I.grain(i + 2, 2.7, 2 * hd))}, (4, *I.ENDS[i % 4])), to, rc=.010, lo=(3, 1, 1), re=(.002, .002), h=.0055, amp=.006, sd=i + 2)
    bx_ = [-3.425, -3.163, -2.900, -2.638, -2.375, -2.113, -1.850]; bm = list(np.linspace(xp[1] + .33, xp[2] - .33, 9)); br = list(np.linspace(xp[2] + .30, xp[3] - .32, 7)); allb = [(x, yr, 0) for x in bx_ + bm + br] + [(sg * xp[3], y, 90) for sg in (-1, 1) for y in np.linspace(yr + .33, I.YU0 - .36, 5)]; BP_ = [(240, 288), (390, 438), (688, 733), (954, 1000)]
    for k, (p0, p1) in enumerate(BP_):
        me = allb[k::4]; x, y, r_ = me[0]; a, b = (x, y, 4.512), (x, y, 4.110); B(f'Bal{k}', a, b, X_, Y_, .040, .024, faces({0: (7, rect(p0, 315, p1, 502)), 2: (8, rect(p0, 315, p1, 502, 'y', True)), 1: (1, I.grain(k, .4, .05)), 3: (3, I.grain(k + 1, .4, .05))}), [tr(q[0], q[1]) @ about((0, 0, 0), rz(q[2])) @ tr(-x, -y) for q in me[1:]], rc=.006, lo=(1, 1, 1), re=(.001, .001), h=.005, amp=.005, sd=k, sh=I.wob(k, .0015, .0006))
    for k, (i, p, tq) in enumerate(((1, (1246, 1364), [2]), (0, (34, 154), [3]))):           # 望柱、圓頭、底下的木墩
        x = xp[i]; F_ = faces({0: (7, rect(*(p[0], 140, p[1], 622))), 2: (8, rect(*(p[0], 140, p[1], 622), 'y', True)), 1: (1, I.grain(k + 1, 1.02, .21)), 3: (3, I.grain(k + 4, 1.02, .21))}, (4, *I.ENDS[k])); cp = [tr(xp[t] - x) for t in tq]; B(f'RPost{k}', (x, yr, 4.872), (x, yr, 3.86), X_, Y_, .106, .104, F_, cp, rc=.014, lo=(2, 1, 1), re=(.012, .004), h=.0055, amp=.006, sd=k + 4)
        r = [(4.868, .058), (4.878, .062), (4.888, .080), (4.900, .084), (4.910, .078), (4.918, .080), (4.940, .095), (4.968, .102), (4.995, .096), (5.018, .076), (5.034, .046), (5.041, .012)]; q = np.array(r)[::-1]; cx = (95, 1304)[1 - k]; f_ = lambda t, u, cx=cx, q=q: np.stack([cx + np.interp(t, np.linspace(0, 1, 12), q[:, 1]) / .102 * 62 * np.clip(u, -1, 1) * .93, np.interp(t, np.linspace(0, 1, 12), 48 + (5.041 - q[:, 0]) / .173 * 88)], -1)
        part('Wood', f'Ball{k}', lambda hi, x=x, q=q, f_=f_: T.bar(f'Ball{k}', np.stack([q[:, 0] * 0 + x, q[:, 0] * 0 + yr, q[:, 0]], 1), X_, Y_, q[:, 1], q[:, 1], q[:, 1], T.stick(7, f_, j=8, f2=f_), VS, WOOD if hi else None, hi, lo=(9, 1, 3), re=(.0005, .0005), rnd=True, amp=.004, crack=.01, h=.004), cp)
    a, b = (xp[1], I.YU0 + .02, 3.785), (xp[1], yr - .10, 3.785); B('Cant', a, b, X_, Z_, .095, .090, tim(3, a, b, .095, .09), [tr(xp[2] - xp[1]), tr(-3.79 - xp[1]), tr(3.79 - xp[1])], lo=(2, 1, 1), sd=9)
    a, b = (xp[1], yr - .195, 3.772), (xp[1], yr + .135, 3.772); part('Wood', 'CBlock', lambda hi: T.bar('CBlock', [a, np.add(a, b) / 2, b], X_, (0, 0, -1.), .158, .112, .020, faces({j: (j, I.grain(j + 1, .34, .3)) for j in range(4)}, (7, 1300, 716, 74, -76)), VS, WOOD if hi else None, hi, lo=(1, 1, 1), re=(.016, .010), shape=I.wob(6, .005, .002), amp=.008, h=.005), [tr(xp[2] - xp[1]), tr(-3.80 - xp[1]), tr(3.80 - xp[1])])
    lap('rail')

# ---------- 石臺、石階 ----------
if on('stone'):
    I.strips(); SM_ = {n: JP.img_mat('GD_I' + n, f, tuple(q * (.94 if n == 'ST' else 1.) for q in G['stone']), (.9, .92), .6, .0016, spec=.18) for n, f in (('G1', I.filled('G1')), ('ST', I.filled('ST')), ('GSs', I.FILES['GSs']), ('GBs', I.FILES['GBs']))} if True in NEED else {}
    def F_(name, n, A_, B_, z0, z1, deep, px, mit, copies=(), **k): part('Stone', name, lambda h: I.fold(name, n, A_, B_, z0, z1, deep, px, mit, hi=h, mat=SM_.get(n), **k), copies)
    x0, x1, y0, y1 = -I.XB, I.XB, I.YB0, I.YB1; sx = (.09 - 1.33, .09 + 1.33); H0 = I.ZB
    F_('BaseF1', 'G1', (x0, y0), (sx[0] + .03, y0), 0, H0, .74, (78, 1462, 344, 62), (True, False), tri=1500, md=.42); F_('BaseF2', 'G1', (sx[1] - .03, y0), (x1, y0), 0, H0, .74, (8, 1392, 852, 541), (False, True), tri=1500, md=.42); F_('BaseF0', 'G1', (sx[0] + .012, y0 - .004), (sx[1] - .012, y0 - .004), .40, H0, .74, (60, 1380, 660, 541), (False, False), tri=700)
    ym = (y0 + y1) / 2; F_('BaseS1', 'GSs', (x1, y0), (x1, ym), 0, H0, .42, (18, 1504, 402, 12), (True, False), [MIRX], tri=1300); F_('BaseS2', 'GSs', (x1, ym), (x1, y1), 0, H0, .42, (1504, 2990, 402, 12), (False, True), [MIRX], tri=1300); F_('BaseB1', 'GBs', (x1, y1), (0, y1), 0, H0, .42, (14, 1499.5, 236, 8), (True, False), tri=1600); F_('BaseB2', 'GBs', (0, y1), (x0, y1), 0, H0, .42, (1499.5, 2985, 236, 8), (False, True), tri=1600)
    for k, (hw, y, (p0, p1), (q0, q1)) in enumerate(((1.42, -3.480, (22, 1430), (638, 503)), (1.38, -3.200, (72, 1384), (494, 370)), (1.33, -2.920, (100, 1358), (358, 256)))):       # 由下往上三級
        z = .22 * (k + 1); F_(f'Step{k}', 'ST', (.09 - hw, y), (.09 + hw, y), .0 if k == 0 else z - .235, z, .42 if k < 2 else .26, (p0, p1, q0, q1), (True, True), tri=620 - 60 * k, h=.0060, back=.034, r=.040, md=.10)
        for sd, (a_, b_) in enumerate((((.09 - hw, max(y + .46, y0 + .10)), (.09 - hw, y)), ((.09 + hw, y), (.09 + hw, max(y + .46, y0 + .10))))): F_(f'StepE{k}{sd}', 'ST', a_, b_, .0 if k == 0 else z - .235, z, .10, (p0 + 20, p0 + 250, q0, q1) if sd else (p1 - 250, p1 - 20, q0, q1), (False, True) if sd == 0 else (True, False), tri=150, h=.0070, back=.034, r=.040)
    part('Stone', 'BaseTop', lambda h: I.panel('BaseTop', 'GSs', (x0 + .3, y0 + .3, H0 - .06), X_, Y_, x1 - x0 - .6, y1 - y0 - .6, (300, 2700, 390, 20), (3, 5), hi=h, mat=SM_.get('GSs'), dn=.12, h=.02)); lap('stone')

# ---------- 屋頂 ----------
RISE, RX, RYM = 1.55, 1.75, .26; ZT = .045
def side(ex, y0, y1, ze, run, rise, off, which):
    """屋簷的一邊：左端點、往右、往裡、往上坡的方向，和兩頭斜脊每往上一公尺收進去多少。off＝跑滿 run 的時候左右各收多少。"""
    A_, U, W = {'F': ((-ex, y0), X_, Y_), 'R': ((ex, y0), Y_, (-1., 0, 0)), 'B': ((ex, y1), (-1., 0, 0), (0, -1., 0)), 'L': ((-ex, y1), (0, -1., 0), X_)}[which]; LE = 2 * ex if which in 'FB' else y1 - y0; S_ = nz_(np.array(W) * run + np.array(Z_) * rise); return dict(A=np.array((*A_, ze)), U=np.array(U), W=np.array(W), S=S_, N=np.cross(U, S_), LE=LE, LS=math.hypot(run, rise), run=run, rise=rise, off=off)
UP = {k: side(I.EX2, I.FY0, I.FY1, I.ZE2, r, RISE, o, k) for k, r, o in (('F', RYM - I.FY0, (I.EX2 - RX,) * 2), ('R', I.EX2 - RX, (RYM - I.FY0, I.FY1 - RYM)), ('B', I.FY1 - RYM, (I.EX2 - RX,) * 2), ('L', I.EX2 - RX, (I.FY1 - RYM, RYM - I.FY0)))}
LOW = {k: side(I.EX1, I.EY0, I.EY1, I.ZE1, r, r * I.T1, (r, r), k) for k, r in (('F', 1.02), ('R', I.EX1 - I.XU + .02), ('B', I.EY1 - I.YU1 + .02), ('L', I.EX1 - I.XU + .02))}
def hips(q):
    """一圈四條斜脊：角的位置、往上的方向、直的「上」、水平的側向、長度。"""
    o = []
    for k, sd in (('F', 0), ('F', 1), ('B', 0), ('B', 1)):
        s_ = q[k]; c = s_['A'] + s_['U'] * (0 if sd == 0 else s_['LE']); v = s_['U'] * (1 if sd == 0 else -1) * s_['off'][sd] + s_['W'] * s_['run'] + np.array(Z_) * s_['rise']; y = nz_(v); x = nz_(np.cross(y, Z_)); o.append(dict(c=c, y=y, x=x, z=np.cross(x, y), L=float(np.linalg.norm(v))))
    return o
if on('tiles'):
    rs = np.random.default_rng(11); CV, PN = [[] for _ in range(12)], [[] for _ in range(12)]; DS = [[] for _ in range(4)]; lastk = {}
    MT = {n: JP.img_mat('GD_I' + n, I.dirty(n) if n[:4] == 'tile' else I.filled(n), g_, (.80, .82), .7, .0014, spec=.22) for n, g_ in (('tilecov', (.46, .485, .56)), ('tilepan', (.48, .495, .54)), ('ends', (.76, .66, .54)))} if True in NEED else {}
    for lay, q in (('U', UP), ('L', LOW)):
        for w, s_ in q.items():
            n = round(s_['LE'] / .336); p = s_['LE'] / n; nr = max(2, math.ceil((s_['LS'] + .03 - I.LC) / .345) + 1); st = (s_['LS'] + .03 - I.LC) / (nr - 1); O = s_['A'] + np.array(Z_) * ZT; aL, aR = s_['off'][0] / s_['LS'], s_['off'][1] / s_['LS']; pl = []
            for sg, a_, o_ in ((-1, s_['off'][0], 0.), (1, s_['off'][1], s_['LE'])): d = nz_(s_['U'] * -sg * a_ + s_['W'] * s_['run']); nn = np.cross(d, Z_); nn = nn if np.dot(nn, s_['U']) * sg > 0 else -nn; pl.append((s_['A'] + s_['U'] * o_, nn))
            for kind, bank, L, hw, xs in (('c', CV, I.LC, .105, [(i + .5) * p for i in range(n)]), ('p', PN, I.LP, .15, [i * p for i in range(n + 1)])):
                for i, x in enumerate(xs):
                    for j in range(nr):
                        t0_, t1_ = -.05 + j * st + (.012 if kind == 'p' else 0), 0; t1_ = t0_ + L; mid_ = (t0_ + t1_) / 2; dl, dr = x - aL * mid_, s_['LE'] - aR * mid_ - x
                        if min(dl, dr) < -.06: continue
                        zq = lambda t: float((O + s_['S'] * t)[2]); deck = lay == 'L' and w == 'F' and abs(float((O + s_['U'] * x)[0])) < I.XU + .06
                        if deck and zq(t0_) - .03 > 3.925: continue
                        c = [pl[g] for g, e in ((0, x - hw - aL * t1_), (1, s_['LE'] - aR * t1_ - x - hw)) if e < .0] + ([((0, 0, 3.925), (0, 0, 1.))] if deck and zq(t1_) + .13 > 3.925 else []); k = int(rs.integers(12))
                        while k in (lastk.get((kind, i - 1, j)), lastk.get((kind, i, j - 1))): k = int(rs.integers(12))
                        lastk[kind, i, j] = k; m = frame(O + s_['U'] * x + s_['S'] * t1_ + s_['N'] * (.018 if kind == 'c' else 0), s_['U'], s_['S'], s_['N']); m = m @ about((0, 0, 0), rz(rs.normal(0, .5))) @ tr(0, rs.normal(0, .004), rs.normal(0, .0015)); bank[k].append((m, c, (j == 0, lay == 'U', w == 'F')))
                        if kind == 'c' and j == 0 and min(x - aL * t0_, s_['LE'] - aR * t0_ - x) > .05: e = int(rs.integers(4)); DS[e].append(m @ tr(0, -I.LC - .002, -.004) @ about((0, 0, 0), np.diag([1, 1, 1.])))
    for nm, bank, fn, mk in (('Cover', CV, I.cover, 'tilecov'), ('Pan', PN, I.pan, 'tilepan')):
        for k, L in enumerate(bank): i0 = next(i for i, (_, c, f_) in enumerate(L) if not c and f_[1] and not f_[0]); L = [L[i0]] + L[:i0] + L[i0 + 1:]; put('Roof', f'{nm}{k:02d}', lambda h, k=k, fn=fn, mk=mk: fn(k, h, MT.get(mk)), [m for m, _, _ in L], {i: c for i, (_, c, _) in enumerate(L) if c}, lod=lambda q, k=k, fn=fn: fn(k, False, None, lod=q))
    for k, L in enumerate(DS): put('Roof', f'Disc{k}', lambda h, k=k: I.disc(k, h, MT.get('ends')), L, lod=lambda q, k=k: I.disc(k, False, None, lod=q))
    print('TILES', sum(map(len, CV)), sum(map(len, PN)), sum(map(len, DS)), flush=True); lap('tiles')
RV = I.rslots() if True in NEED else None; RM = PP.node_mat('GD_InnRidge', RV, I.CACHE, tuple(f'w{i}' for i in range(len(RV))), gain=(.78, .76, .76), sat=.85, rough=(.80, .97), bump=.6, dist=.0014) if RV else None
if on('ridge'):
    RL, BD, HN = [[] for _ in range(5)], [[] for _ in range(2)], [[] for _ in range(3)]; rs = np.random.default_rng(5); c_ = [0]
    def run_(c, x, y, z, L, up_, r, seg, h0, sb=.125, bz=-.075, horn=0, d0=.34, bs=(1, 1)):
        """一條脊：最外面一節翹起來的，往上一節一節；兩邊各一條細壓帶。"""
        o = np.array(c, float) + np.array(z) * up_; HN[horn].append(frame(o + np.array(y) * d0, x, y, z, (h0, h0, h0))); n = max(1, round((L - d0 + .03) / seg)); sg = (L - d0 + .03) / n
        for i in range(n):
            k = c_[0] % 5; c_[0] += 1; RL[k].append(frame(o + np.array(y) * (d0 - .03 + i * sg), x, y, z, (r / .096, (sg + .06) / .56, r / .096)) @ about((0, 0, 0), np.array(((1, 0, 0), (0, 1, 0), (0, 0, 1.)))))
            for e in (-1, 1): BD[(c_[0] + (e > 0)) % 2].append(frame(o + np.array(x) * sb * e + np.array(y) * (d0 - .10 + i * sg) + np.array(z) * bz, x, y, z, (bs[0], (sg + .012) / .56, bs[1])))
    for i, h in enumerate(hips(UP)): run_(h['c'] + np.array(Z_) * ZT, h['x'], h['y'], h['z'], h['L'] - .10, .165, .092, .50, .92, horn=i % 2)
    for i, h in enumerate(hips(LOW)): run_(h['c'] + np.array(Z_) * ZT, h['x'], h['y'], h['z'], h['L'] - .02, .165, .092, .46, .92, horn=(i + 1) % 2)
    zr = I.ZE2 + RISE + ZT + .125
    LX = RX + .20; crest = lambda x: .135 * (abs(x) / LX) ** 2.3; at_ = lambda x: np.array((x, RYM, zr + crest(x)))
    for sg in (-1, 1):
        def leg(xa, xb):
            """正脊上從外面 xa 到裡面 xb 的一段：位置和方向。"""
            a_, b_ = at_(sg * xa), at_(sg * xb); y = nz_(b_ - a_); x = np.array((0., -sg, 0)); z = np.cross(x, y); return a_, x, y, z * np.sign(z[2]), float(np.linalg.norm(b_ - a_))
        a_, x, y, z, _ = leg(LX, LX - .30); HN[2].append(frame(at_(sg * (LX - .30)), x, y, z, (1.02, .30 / .46 * 1.1, 1.02))); n = 5; e_ = np.linspace(LX - .27, 0, n + 1)
        for i in range(n):
            a_, x, y, z, l_ = leg(e_[i], e_[i + 1]); k = c_[0] % 5; c_[0] += 1; RL[k].append(frame(a_, x, y, z, (.122 / .096, (l_ + .06) / .56, .122 / .096)))
            for e in (-1, 1): BD[(c_[0] + (e > 0)) % 2].append(frame(a_ + x * .105 * e - np.array(Z_) * (.150 + crest(sg * e_[i]) * .35), x, y, z, (1.5, (l_ + .012) / .56, 1.7)))
        for e in (-1, 1): a_, x, y, z, l_ = leg(LX - .02, LX - .27); BD[e > 0].append(frame(a_ + x * .105 * e - np.array(Z_) * (.150 + crest(LX) * .35), x, y, z, (1.5, (l_ + .012) / .56, 1.7)))
    xs_ = np.linspace(-LX + .06, LX - .06, 13); st_ = T.rect(I.TRDG[4][0] + 78, I.TRDG[4][1] + 24, I.TRDG[4][2] - 14, I.TRDG[4][3] - 22, 'x', n=7); part('Roof', 'RidgeCore', lambda h: T.bar('Core', [(x, RYM, zr - .135 + crest(x) * .5) for x in xs_], Z_, Y_, .115, .100, .02, T.faces({0: (0, st_), 1: (1, st_), 2: (4, st_), 3: (5, st_)}), RV, RM if h else None, h, lo=(6, 1, 1), re=(.004, .004), amp=.004, crack=.01, h=.0065), [frame(h['c'] + np.array(Z_) * ZT + np.array(h['y']) * (.22 + (h['L'] - .42) / 2) + np.array(h['z']) * .050, h['y'], -np.array(h['x']), h['z'], ((h['L'] - .42) / (2 * LX - .12), .95, .62)) @ tr(0, -RYM, -(zr - .135)) for q in (UP, LOW) for h in hips(q)])      # 複本＝每一條斜脊底下的脊心，擋住脊和瓦之間的洞
    fix = lambda L: [m if np.linalg.det(m[:3, :3]) > 0 else m @ MIRX for m in L]
    for k, L in enumerate(RL): put('Roof', f'Roll{k}', lambda h, k=k: I.roll((0, 2, 4, 6, 7)[k], h, RM, RV), fix(L))
    for k, L in enumerate(BD): put('Roof', f'Band{k}', lambda h, k=k: I.band(k, h, RM, RV), fix(L))
    for k, L in enumerate(HN): put('Roof', f'Horn{k}', lambda h, k=k: I.horn((1, 5, 8)[k], h, RM, RV, **(dict(up=.075) if k < 2 else dict(up=.030, r=.118, r1=.140, pw=1.))), fix(L))
    lap('ridge')
if on('eave'):
    REND = [(656, 24, 19, -17), (868, 24, 21, -17), (1052, 24, 21, -17)]; RF_ = [[] for _ in range(3)]; FA = [[] for _ in range(2)]; c_ = 0
    for lay, q, zc, hh, zf in (('U', UP, 6.243, .043, 6.322), ('L', LOW, 3.312, .045, 3.400)):
        for w, s_ in q.items():
            d_ = {'F': (.86, .78), 'R': (.84, .84), 'B': (.80, .72), 'L': (.84, .84)}[w][0 if lay == 'U' else 1]; n = round(s_['LE'] / .462); p = s_['LE'] / n
            for i in range(n):
                x = (i + .5) * p
                if x < .30 or x > s_['LE'] - .30: continue
                c_ += 1; RF_[c_ % 3].append(frame((*(s_['A'] + s_['U'] * x + s_['W'] * .045)[:2], zc), s_['U'], s_['W'], Z_, (1, d_ / .84, 1)))
            m = 3 if w in 'FB' else 2
            for i in range(m): FA[(i + (w in 'BL')) % 2].append(frame((*(s_['A'] + s_['U'] * s_['LE'] * i / m + s_['W'] * .020)[:2], zf), s_['U'], s_['W'], Z_, (s_['LE'] / m / 3.03, 1, 1)))
            for i in range(m): FA[(i + (w in 'BL') + 1) % 2].append(frame((*(s_['A'] + s_['U'] * s_['LE'] * i / m + s_['W'] * .052)[:2], zf + (.088 if lay == 'U' else .073)), s_['U'], s_['W'], Z_, (s_['LE'] / m / 3.03, 1, 1.38 if lay == 'U' else 1.02)))      # 瓦口板：擋住簷板和瓦底之間的縫
    for w, s_ in UP.items():                                                                # 二樓牆頂一圈封板：擋住橫樑頂和簷底之間的縫，不然會看穿閣樓
        hl, hd, m = (I.XU, (I.YU1 - I.YU0) / 2, 3) if w in 'FB' else ((I.YU1 - I.YU0) / 2, I.XU, 2); o_ = np.array((0, (I.YU0 + I.YU1) / 2, 0)) - np.array(s_['U']) * hl - np.array(s_['W']) * hd
        for i in range(m): FA[i % 2].append(frame((*(o_ + np.array(s_['U']) * 2 * hl * i / m)[:2], 6.279), s_['U'], s_['W'], Z_, (2 * hl / m / 3.03, 1, 1.08)))
        for i in range(m if w == 'B' else 0): FA[(i + 1) % 2].append(frame((*(o_ + np.array(s_['U']) * 2 * hl * i / m)[:2], 3.914), s_['U'], s_['W'], Z_, (2 * hl / m / 3.03, 1, .95)))      # 後牆腳和下簷瓦頂之間
    for k, L in enumerate(RF_): put('Wood', f'Rafter{k}', lambda h, k=k: T.bar('R', [(0, 0, 0), (0, .42, 0), (0, .84, 0)], X_, Z_, .058, .043, .007, T.faces({j: (j, I.grain(k + j, .84, .11, .5, .2 * k)) for j in range(4)}, (15, *REND[k])), VS, WOOD if h else None, h, lo=(1, 1, 1), re=(.007, .004), shape=I.wob(k + 2, .003, .001), amp=.006, crack=.012, h=.0055), L)
    for k, L in enumerate(FA): put('Wood', f'Fascia{k}', lambda h, k=k: T.bar('F', [(3.03 * t, 0, 0) for t in np.linspace(0, 1, 9)], Z_, Y_, .042, .014, .006, T.faces({0: (9, T.rect(654, 60, 704, 1474, 'y', k == 1, 1)), 2: (10, T.rect(274, 60, 330, 1474)), 1: (1, I.grain(k, 3., .03)), 3: (3, I.grain(k + 1, 3., .03))}), VS, WOOD if h else None, h, lo=(3, 1, 1), re=(.002, .002), shape=I.wob(k + 8, .003, .001), amp=.005, crack=.012, h=.0065), L)
    if True in NEED: MS = wmat('S2', 'plank')
    def SO(name, O, U, W, lu, lv, reps, n='S2', bx=(98, 712, 742, 118), dn=.42, copies=()): part('Wall', name, lambda h: I.panel(name, n, O, U, W, lu / reps[0], lv / reps[1], bx, hi=h, mat=MS if h else None, h=.013, dn=dn), again2(O, U, W, lu, lv, reps, copies))
    # 屋簷底、陽台天花（朝下）：板子順著屋簷；先往裡（U）、再順著簷（W），U×W 朝下
    ex, ey0, ey1 = I.EX2 - .02, I.FY0 + .02, I.FY1 - .02; zz = 6.288; SO('SoffU1', (-ex, ey0, zz), Y_, X_, 1.75, 2 * ex, (1, 5)); SO('SoffU2', (-ex, I.YU1 - .1, zz), Y_, X_, ey1 - I.YU1 + .1, 2 * ex, (1, 5)); SO('SoffU3', (I.XU - .1, -1.12, zz), Y_, X_, 3.55, .85, (2, 1), copies=[tr(-(2 * I.XU + .65))])
    ex, ey0, ey1 = I.EX1 - .02, I.EY0 + .02, I.EY1 - .02; zz = 3.360; SO('SoffL1', (-ex, ey0, zz), Y_, X_, .82, 2 * ex, (1, 5)); SO('SoffL2', (-ex, I.YG1 - .1, zz), Y_, X_, ey1 - I.YG1 + .1, 2 * ex, (1, 5)); SO('SoffL3', (I.XG - .1, -2.08, zz), Y_, X_, 4.72, .88, (3, 1), copies=[tr(-(2 * I.XG + .68))])
    # 屋角疊起來的托木、斜撐、掛頭
    CU = [((s_ * (I.XU - .03), I.YC), (s_ * I.EX2, I.FY0)) for s_ in (-1, 1)] + [((s_ * I.XU, I.YU1), (s_ * I.EX2, I.FY1)) for s_ in (-1, 1)]; CL = [((s_ * I.XG, I.YG0), (s_ * I.EX1, I.EY0)) for s_ in (-1, 1)] + [((s_ * I.XG, I.YG1), (s_ * I.EX1, I.EY1)) for s_ in (-1, 1)]; fr = lambda p, z: (lambda y: frame((*p[0], z), np.cross(y, Z_), y, Z_))(nz_(np.array((*np.subtract(p[1], p[0]), 0.))))
    for k, r_ in enumerate((1.00, .82, .69, .55, .42)): put('Wood', f'Stack{k}', lambda h, k=k, r_=r_: T.bar('S', [(0, r_ * t, 0) for t in (0, .5, 1)], X_, Z_, .085, .066, .012, T.faces({j: (j, I.grain(k + j, r_, .16, .5, .15 * k)) for j in range(4)}, (4, *I.ENDS[k % 4])), VS, WOOD if h else None, h, lo=(1, 1, 1), re=(.004, .012), shape=I.wob(k + 12, .005, .0015), amp=.008, crack=.018, h=.006), [fr(p, 6.215 - .134 * k) for p in CU] + ([fr(p, 3.285 - .132 * k) @ np.diag([1, .94, 1, 1]) for p in CL] if k in (0, 1) else []))
    def strut(name, k, a_, b_, U, W, copies, w=.055): B(name, a_, b_, U, W, w, w, tim(k, a_, b_, w, w), copies, sd=k + 31, re=(.004, .004))
    br = []; p0 = np.array((I.XG, I.YG0, 0)); base_ = tr(*p0)
    for sx_, sy_, sw in ((1, 1, 0), (-1, 1, 0), (1, -1, 0), (-1, -1, 0), (1, 1, 1), (-1, 1, 1), (1, -1, 1), (-1, -1, 1)):
        c = np.array((sx_ * I.XG, I.YG0 if sy_ > 0 else I.YG1, 0)); R_ = np.diag((sx_, sy_, 1.)); R_ = R_ @ np.array(((0, -1, 0), (-1, 0, 0), (0, 0, 1.))) if sw else R_; m = np.eye(4); m[:3, :3] = R_; m[:3, 3] = c; br.append(m @ np.linalg.inv(base_))
    strut('BraceX', 2, (I.XG + .12, I.YG0, 2.74), (I.XG + .50, I.YG0, 3.24), nz_((.5, 0, -.38)), Y_, br[1:]); xs = I.XG + .125; strut('BraceS', 5, (xs, -2.07, 2.50), (xs, -1.30, 3.20), nz_((0, .70, -.77)), (-1., 0, 0), [MIRX], .058); xs = I.XU - .02; strut('BraceU', 0, (xs, I.YU0 - .10, 5.44), (xs, I.YU0 - .54, 6.02), nz_((0, .58, .44)), (-1., 0, 0), [MIRX], .050)
    PB = [(x, y, r_, z, l_) for x, y, r_, z, l_ in ((I.XUF[0] - .075, I.YC - PU_, 0, 6.19, .8), (I.XUF[1] - .075, I.YC - PU_, 0, 6.19, .8), (fx(348), I.YG0 - PG_, 0, 3.29, .75), (fx(563.5), I.YG0 - PG_, 0, 3.29, .8), (fx(961), I.YG0 - PG_, 0, 3.29, .75), (I.XG + PG_, -2.23, 90, 3.29, 1.35), (I.XG + PG_, .05, 90, 3.29, 1.55), (I.BX(658) * .934, I.YU1 + PU_, 180, 6.19, 1.05), (I.BX(300), I.YG1 + PG_, 180, 3.29, .95), (I.BX(630), I.YG1 + PG_, 180, 3.29, .9), (I.BX(944), I.YG1 + PG_, 180, 3.29, .9))] if False else None
    U2 = I.PU + .02; G2 = I.PG + .02; PB = [(I.XUF[0] - .085, I.YC - U2, 0, 6.20, .80), (I.XUF[1] - .085, I.YC - U2, 0, 6.20, .80), (fx(348), I.YG0 - G2, 0, 3.29, .72), (fx(563.5), I.YG0 - G2, 0, 3.29, .78), (fx(961), I.YG0 - G2, 0, 3.29, .72), (I.XG + G2, -2.23, 90, 3.29, 1.30), (I.XG + G2, .045, 90, 3.29, 1.50), (-I.XG - G2, -2.23, -90, 3.29, 1.30), (-I.XG - G2, .045, -90, 3.29, 1.50), (I.BX(645) * .934, I.YU1 + U2, 180, 6.20, 1.05), (I.BX(306), I.YG1 + G2, 180, 3.29, .85), (I.BX(632), I.YG1 + G2, 180, 3.29, .95), (I.BX(944), I.YG1 + G2, 180, 3.29, .90)]
    st = lambda *r: T.rect(*r)
    put('Wood', 'PendBlock', lambda h: T.bar('P', [(0, 0, .075), (0, 0, 0), (0, 0, -.085)], X_, Y_, (.088, .088, .082), (.062, .062, .056), .010, T.faces({0: (15, st(376, 14, 438, 88)), 1: (1, I.grain(1, .2, .1)), 2: (2, I.grain(2, .2, .1)), 3: (3, I.grain(3, .2, .1))}, (4, *I.ENDS[1])), VS, WOOD if h else None, h, lo=(1, 1, 1), re=(.004, .008), shape=I.wob(3, .003, .001), amp=.006, h=.0045), [tr(x, y, z) @ about((0, 0, 0), rz(r_)) @ tr(0, -.03) for x, y, r_, z, _ in PB])
    put('Wood', 'PendTongue', lambda h: T.bar('P', [(0, 0, 0), (0, 0, -.14), (0, 0, -.28)], X_, Y_, (.070, .066, .056), (.045, .042, .034), .012, T.faces({0: (15, st(364, 118, 418, 204)), 1: (1, I.grain(4, .3, .1)), 2: (2, I.grain(5, .3, .1)), 3: (3, I.grain(0, .3, .1))}, (4, *I.ENDS[2])), VS, WOOD if h else None, h, lo=(1, 1, 1), re=(.004, .012), shape=I.wob(4, .003, .001), amp=.006, h=.0045), [tr(x, y, z - .075) @ about((0, 0, 0), rz(r_)) @ tr(-.014, 0) @ np.diag([1, 1, l_, 1]) for x, y, r_, z, l_ in PB])
    lap('eave')

# ---------- 店裡、門楣上的灰泥、走廊地板 ----------
if on('room'):
    MR = wmat('S2', 'room') if True in NEED else None
    PL_ = (98, 712, 742, 118)
    def PA(name, O, U, W, lu, lv, reps, dn=.5, copies=(), bx=PL_, h=.012): part('Wall', name, lambda k: I.panel(name, 'S2', O, U, W, lu / reps[0], lv / reps[1], bx, hi=k, mat=MR if k else None, h=h, dn=dn), again2(O, U, W, lu, lv, reps, copies))
    yf = I.YG0 - .07; zc = 3.165; YI = -.30; x0, x1 = -1.52, 1.61
    PA('Floor', (x1, -2.24, I.ZB + .004), Y_, (-1., 0, 0), 1.94, x1 - x0, (1, 1), .8); PA('RoomBack', (x0, YI, I.ZB), X_, Z_, x1 - x0, 2.5, (2, 1), .55); PA('RoomSide', (x0, -2.1, I.ZB), Y_, Z_, 1.8, 2.5, (1, 1), .35, [about(((x0 + x1) / 2, 0, 0), np.diag([-1., 1, 1]))]); PA('RoomTop', (x0, -2.1, 3.14), Y_, X_, 1.8, x1 - x0, (1, 2), .25)
    PA('Deck', (I.XU + .02, I.YR + .03, I.ZF), Y_, (-1., 0, 0), I.YU0 - I.YR - .06, 2 * I.XU + .04, (1, 4), .8); PA('DeckU', (-I.XU - .02, I.YR + .03, 3.93), Y_, X_, I.YU0 - I.YR - .06, 2 * I.XU + .04, (1, 4), .4)
    W('LimeD0', 'D1', 'lime', 'F', -.90, 1.02, 3.02, 3.19, yf + .02, tri=160, h=.007)
    for sd, (c0, c1, d_) in enumerate(((-1.52, -.97, -1.55), (1.09, 1.61, 1.05))): W(f'LimeD{sd + 1}', ('W1', 'W2')[sd], 'lime', 'F', c0, c1, zl, zh, yf, tri=420, shift=d_)
    g = lambda k, L, w: I.grain(k, L, w); fc4 = lambda k, L, hw, hd: I.timber(k, L, hw, hd)
    def IT(name, k, a_, b_, U, W_, hw, hd, copies=(), **q): B(name, a_, b_, U, W_, hw, hd, fc4(k, float(np.linalg.norm(np.subtract(b_, a_))), hw, hd), copies, sd=k + 60, lo=(1, 1, 1), re=(.004, .004), h=.008, g='Wood', **q)
    IT('Shelf', 1, (-1.25, YI - .17, 2.588), (1.35, YI - .17, 2.588), Z_, Y_, .030, .16, [tr(0, 0, -.66)]); IT('ShelfPost', 4, (.265, YI - .30, 3.12), (.265, YI - .30, I.ZB), X_, Y_, .042, .035, [tr(-1.50), tr(1.05)]); CY = -1.36; IT('CTop', 2, (-.56, CY + .22, 1.755), (1.45, CY + .22, 1.755), Z_, Y_, .040, .29); IT('CFoot', 5, (-.52, CY - .012, .725), (1.42, CY - .012, .725), Z_, Y_, .065, .020); PA('CFront', (-.52, CY, I.ZB), X_, Z_, 1.94, 1.06, (1, 1), .8, bx=(98, 712, 510, 118), h=.008); PA('CSide', (-.52, CY + .48, I.ZB), (0, -1., 0), Z_, .48, 1.06, (1, 1), .5, bx=(98, 250, 510, 118))
    MJ = {n: JP.img_mat('GD_I' + n, I.filled(n), g_, r_, .7, .0012, spec=s_) for n, g_, r_, s_ in (('jar', (1.05, 1.0, 1.0), (.5, .62), .3), ('cups', (1., 1., 1.), (.6, .74), .25), ('lantern', (1.25, 1.18, 1.05), (.8, .85), .2))} if True in NEED else {}
    jar_ = lambda h: I.lathe('Jar', 'jar', (164, 98, 1042, 1186), .54, h, MJ.get('jar'), sides=16, axis=596, dn=1.); s1 = lambda x, y, z, q, r_=0: tr(x, y, z) @ about((0, 0, 0), rz(r_) * q); put('Props', 'Jar', jar_, [s1(-.515, CY + .22, 1.795, 1., 8), s1(-.036, CY + .24, 1.795, 1., 70), s1(.700, CY - .32, I.ZB + .006, 1.22, 200), s1(-.64, YI - .18, 2.618, .62, 120), s1(-.10, YI - .18, 2.618, .80, 250), s1(-1.0, YI - .18, 1.958, .74, 30), s1(.72, YI - .18, 1.958, .78, 160)])
    for k, (bx, H_, xs) in enumerate((((519, 429, 794, 705), .085, [(-.250, .13), (-.065, .12)]), ((37, 437, 457, 703), .100, [(.268, .13), (.300, .30)]), ((878, 307, 1133, 708), .150, [(.560, .15)]), ((1231, 310, 1485, 708), .225, [(.700, .15)]))): put('Props', f'Cup{k}', lambda h, bx=bx, H_=H_, k=k: I.lathe(f'Cup{k}', 'cups', bx, H_, h, MJ.get('cups'), sides=10, h=.0028, tol=.0025, dn=.8), [s1(x, CY + y, 1.795, 1., 40 * i) for i, (x, y) in enumerate(xs)])
    put('Props', 'Lantern', lambda h: I.lathe('Lantern', 'lantern', (144, 158, 880, 1376), .455, h, MJ.get('lantern'), sides=14, dn=1.), [tr(.547, -1.96, 2.42)])
    MF = JP.img_mat('GD_Iiron', I.filled('leaf'), (.72, .72, .74), (.5, .55), .7, .0010, spec=.45) if True in NEED else None
    def ring_(h):                                                                        # 門環：從門扇的圖上取鐵的顏色
        R_, r_ = .0475, .0082; nu, nv = (120, 24) if h else (12, 5); u, v = np.meshgrid(np.linspace(0, 2 * PI, nu + 1), np.linspace(0, 2 * PI, nv + 1), indexing='ij'); X = np.stack([(R_ + r_ * np.cos(v)) * np.sin(u), -r_ * np.sin(v), (1.12 * R_ + r_ * np.cos(v)) * np.cos(u)], -1); P_ = np.stack([378 + (R_ + r_ * .75 * np.cos(v)) * 648 * np.sin(u), 797 - (1.12 * R_ + r_ * .75 * np.cos(v)) * 648 * np.cos(u)], -1); o = I.shell_mesh('Ring', None, X, P_, 'leaf', MF, h, 1., np.linspace(0, 1, nu + 1) * 2 * PI * R_, np.linspace(0, 1, nv + 1)[None] * 2 * PI * r_ + 0 * u); return o
    q = np.array(at(px(378), -.044, pz(797))); put('Props', 'Ring', ring_, [tr(*q) @ about((0, 0, 0), rz(4)), tr(2 * (fx(671.5) + fx(862)) / 2) @ MIRX @ tr(*q) @ about((0, 0, 0), rz(4))]) if on('door') else None
    MD = JP.img_mat('GD_IDark', os.path.join(I.HI, 'win.png'), (.42, .42, .42), (.9, .95), .3, .001) if True in NEED else None; dk = lambda c, y, z, w, hh: (lambda h: I.panel('WinDark', 'win', (c - w / 2, y, z - hh / 2), X_, Z_, w, hh, (232, 294, 466, 408), (3, 3), hi=h, mat=MD, h=.05, dn=.08, rel=False)); D_ = I.YG0 + .03, I.YU0 + .06, I.YU1 - .06
    put('Wall', 'WinDark', dk(0, 0, 0, 1., 1.), [frame((c, y, z), x_, y_, Z_, (w, 1, hh)) for c, y, z, w, hh, x_, y_ in ((fx(447.5), D_[0], fz(702), 1.10, 1.06, X_, Y_), (fx(1079.5), D_[0], fz(702), 1.10, 1.06, X_, Y_), (fx(456), D_[1], fz(341), 1.06, .92, X_, Y_), (fx(1051.5), D_[1], fz(341), 1.06, .92, X_, Y_), (fx(757.5), D_[1], fz(350), 1.34, 1.14, X_, Y_), (I.BX(485) * .934, D_[2], 5.40, 1.06, .92, (-1., 0, 0), (0, -1., 0)), (I.BX(1057) * .934, D_[2], 5.40, 1.06, .92, (-1., 0, 0), (0, -1., 0)), (I.XU - .06, I.SY(711), 5.42, 1.06, .92, Y_, (-1., 0, 0)), (-I.XU + .06, I.SY(711), 5.42, 1.06, .92, (0, -1., 0), X_))])
    lap('room')

# ---------- 長凳、旗竿、酒旗 ----------
if on('props'):
    st = T.rect; bx0, bx1, by = fx(311), fx(588), -2.52; zt_ = I.ZB + .515; xc = (bx0 + bx1) / 2; BL = bx1 - bx0; q_ = BL / 1423.
    B('BenchTop', (bx0, by, zt_ - .042), (bx1, by, zt_ - .042), Z_, Y_, .042, .165, T.faces({0: (11, st(60, 362, 1470, 422, 'x', True)), 1: (12, st(52, 412, 1484, 613, 'x')), 2: (7, st(160, 166, 1238, 207, 'x')), 3: (8, st(160, 276, 1238, 309, 'x'))}, (4, *I.ENDS[1])), rc=.022, lo=(3, 1, 1), re=(.016, .016), sd=71, g='Wood')
    for k, (p0, p1, sg) in enumerate(((180, 286, 1), (1250, 1356, -1))):
        xt = bx0 + (((186 + 292) / 2 if sg > 0 else (1244 + 1346) / 2) - 54) * q_; xb = bx0 + (((172 + 280) / 2 if sg > 0 else (1256 + 1364) / 2) - 54) * q_; pt = np.array((xt, by - .085, zt_ - .075)); pb_ = np.array((xb, by - .150, I.ZB))
        if k == 0: B('BenchLeg', pt, pb_, X_, Y_, .088, .050, T.faces({0: (11, st(178, 432, 284, 670)), 2: (12, st(100, 414, 640, 611, 'x')), 1: (7, st(1250, 150, 1360, 600)), 3: (8, st(40, 150, 150, 600))}, (4, *I.ENDS[0])), [about((xc, by, 0), np.diag([-1., 1, 1])), about((xc, by, 0), np.diag([1., -1, 1])), about((xc, by, 0), np.diag([-1., -1, 1]))], rc=.012, lo=(1, 1, 1), re=(.004, .006), sd=72)
    B('BenchBar', (bx0 + 250 * q_, by - .05, zt_ - .105), (bx1 - 250 * q_, by - .05, zt_ - .105), Z_, Y_, .024, .018, T.faces({0: (11, st(300, 428, 1230, 462, 'x', True)), 2: (7, st(200, 276, 1200, 309, 'x')), 1: (1, I.grain(2, 1.4, .04)), 3: (3, I.grain(3, 1.4, .04))}, (4, *I.ENDS[2])), [tr(0, .10)], lo=(1, 1, 1), re=(.002, .002), sd=73)
    # 竹竿：一節一節，節上有圈稜
    MBv = [(lambda v: (setattr(v, 'cf', ('f0', lambda P: P)), v)[1])(PP.View(os.path.join(I.HI, 'bamboo.png'), (1, 0, 0, 0), (0, 1, 0, 0), clean=True))] if True in NEED else None; MB = PP.node_mat('GD_InnBamboo', MBv, I.CACHE, ('w0',), gain=(.80, .78, .74), rough=(.55, .80), bump=.6, dist=.0012) if MBv else None
    BM = [(147, 313, 225, 832), (537, 718, 112, 590), (537, 718, 590, 1118), (931, 1103, 255, 985)]
    def culm(k, h):
        """一節竹子：原點在下端，往 +Z 伸 1 公尺、半徑 1 公尺（擺的時候再縮）；兩頭鼓起來。"""
        x0, x1, y0, y1 = BM[k]; t = np.array((0, .012, .03, .06, .5, .94, .97, .988, 1)); w = np.array((1.08, 1.10, 1.02, .97, .96, .97, 1.02, 1.10, 1.08)); return T.bar(f'Culm{k}', np.stack([t * 0, t * 0, t * .60], 1), X_, Y_, w * .085, w * .085, w * .085, T.stick(0, T.rect(x0 + 6, y1, x1 - 6, y0)), MBv, MB if h else None, h, lo=(3, 1, 2), re=(.002, .002), rnd=True, amp=.003, crack=.008, h=.0048, ts=[.030, .570])
    px_, py_ = fx(1165), -3.345; zs_ = [-.02, .60, 1.09, 1.95, 2.80, 4.05, 4.72, 5.66]; zs_ = [0.] + [I.FZ(y) for y in (889, 834, 752, 680, 590, 499, 422, 352)] + [5.665]; CU_ = [[] for _ in range(4)]; rs = np.random.default_rng(3)
    for i, (z0, z1) in enumerate(zip(zs_[:-1], zs_[1:])): r0 = 1.03 + .10 * (1 - z0 / 5.7); xz = lambda z: px_ + .018 * math.sin(z * .9 + .4) - .018 * (z / 5.6); CU_[i % 4].append(frame((xz(z0), py_, z0), (1, 0, 0), (0, 1, 0), nz_((xz(z1) - xz(z0), 0, z1 - z0)), (r0, r0, (z1 - z0) / .60)) @ about((0, 0, 0), rz(rs.uniform(-60, 60))))
    za = I.FZ(366); ya = py_ - .140; ax_ = [fx(p) for p in (1123, 1170, 1228, 1311)]
    for i, (a_, b_) in enumerate(zip(ax_[:-1], ax_[1:])): CU_[(i + 1) % 4].append(frame((a_, ya, za), (0, 0, 1.), (0, 1., 0), (1., 0, 0) if False else (1., 0, 0), (.68, .68, (b_ - a_) / .60)))
    CU_ = [[m if np.linalg.det(m[:3, :3]) > 0 else m @ MIRX for m in L] for L in CU_]
    for k, L in enumerate(CU_): put('Props', f'Culm{k}', lambda h, k=k: culm(k, h), L)
    # 旗子
    fb = I.flag_shape(); FO = np.array((fx(1237), ya, I.FZ(377))); put('Props', 'Flag', lambda h: I.flag_mesh(fb, h, JP.img_mat('GD_IFlag', I.filled('FL'), (.78, .74, .74), (.95, .97), .8, .0011, spec=.1) if h else None), [tr(*FO), tr(FO[0], FO[1] + .005, FO[2])], flip=(0,))
    lap('props')
ROPES = []
if on('ropes'):
    import cart_photo as CP
    ROPE = CP.rope_mat((.90, .70, .44), 'GD_InnRope', 1.05); px_, py_ = fx(1165), -3.345; za = I.FZ(366); ya = py_ - .140; r = .0125
    def wrap_(name, c, u, v, w, a_, b_, turns, pitch, rad, n=26, ph=0.): t = np.linspace(0, turns * 2 * PI, int(turns * n) + 1) + ph; c, u, v, w = (np.array(q, float) for q in (c, u, v, w)); P_ = c + u * (a_ * np.cos(t))[:, None] + v * (b_ * np.sin(t))[:, None] + w * ((t - t.mean()) / (2 * PI) * pitch)[:, None]; o = SM.cord('GD20_Rope' + name, [tuple(p) for p in P_], rad, ROPE, 6, .024 if rad > .01 else .017); u_ = o.data.uv_layers['GUV'].data; g_ = np.empty(len(u_) * 2, np.float32); u_.foreach_get('uv', g_); g_ = g_.reshape(-1, 2); g_[:, 1] *= CP.RR / rad; u_.foreach_set('uv', g_.ravel()); ROPES.append(o)
    cx_ = px_ - .02; cy_ = (py_ + ya) / 2; ra, rb = .112, .175
    for sg in (-1, 1): wrap_('Pole', (cx_, cy_, za), nz_((1., 0, .52 * sg)), Y_, nz_((-.52 * sg, 0, 1.)), .120, rb, 2.95, .026, r, ph=.4)
    wrap_('Pole', (cx_, py_, za + .125), X_, Y_, Z_, .109, .109, 2.1, .026, r); wrap_('Pole', (cx_, py_, za - .125), X_, Y_, Z_, .109, .109, 2.1, .026, r); wrap_('Pole', (cx_, py_, 1.86), X_, Y_, Z_, .112, .112, 4.1, .027, r)
    for p in (1181, 1229, 1283): wrap_('Tie', (fx(p), ya, za - .010), nz_((.0, 0, 1.)), Y_, X_, .082, .066, 2.6, .021, .0085, ph=.8)
    lap('ropes')
OFF = np.array((0, .025, 0))                                                                 # 最後整棟移到外框的正中間
COLS_ = [((-I.XB, I.YB0, 0), (I.XB, I.YB1, I.ZB)), ((-I.XG - .14, I.YG0 - .14, I.ZB), (-.90, I.YG0 + .14, 3.42)), ((1.02, I.YG0 - .14, I.ZB), (I.XG + .14, I.YG0 + .14, 3.42)), ((-I.XG - .14, I.YG1 - .14, I.ZB), (I.XG + .14, I.YG1 + .14, 3.42)), ((-I.XG - .14, I.YG0, I.ZB), (-I.XG + .14, I.YG1, 3.42)), ((I.XG - .14, I.YG0, I.ZB), (I.XG + .14, I.YG1, 3.42)), ((-I.XU, I.YR, 3.42), (I.XU, I.YU0, I.ZF)), ((-I.XU, I.YU0, 3.42), (I.XU, I.YU1, 6.40)), ((-.56, -1.40, I.ZB), (1.45, -.30, 1.80))]

# ---------- 量尺寸、試拍 ----------
def bisect(me, planes):
    """超過平面的部分切掉；貼圖座標會跟著內插。"""
    m = bmesh.new(); m.from_mesh(me)
    for p, n in planes: g = m.verts[:] + m.edges[:] + m.faces[:]; bmesh.ops.bisect_plane(m, geom=g, plane_co=V(p), plane_no=V(n), clear_outer=True, dist=1e-5)
    m.to_mesh(me); m.free()
def every(r, k=None):
    o = r[k or ('lo' if low else 'hi')]; out = [o]
    for i, m in enumerate(r['c']):
        c, neg = r['cut'].get(i), (np.linalg.det(m[:3, :3]) < 0) != (i in r['flip']); G_ = m[:3, :3].T @ m[:3, :3]; own = bool(c or neg or np.abs(G_ - np.diag(np.diag(G_))).max() > 1e-4)      # 有斜切的矩陣，物件的位置／旋轉／縮放裝不下，要直接改網格
        q = bpy.data.objects.new(o.name + f'.c{i}', o.data.copy() if own else o.data); bpy.context.scene.collection.objects.link(q)
        if own:
            q.data.transform(Matrix(m.tolist())); neg and q.data.flip_normals(); c and bisect(q.data, c)
        else: q.matrix_world = Matrix(m.tolist())
        out.append(q)
    return out
print('重複圖槽', DUP, flush=True); assert not DUP
def blank(o):
    """這個零件有多少面積（平方公分）沒有任何一張圖蓋到，會變成全黑。"""
    me = o.data; ws = [a for a in me.attributes if a.name[0] == 'w' and a.name[1:].isdigit()]
    if not ws: return 0.
    n = len(me.vertices); t = np.zeros(n, np.float32); b = np.empty(n, np.float32)
    for a in ws: a.data.foreach_get('value', b); t += b
    q = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', q); A = np.empty(len(me.polygons), np.float32); me.polygons.foreach_get('area', A); s0 = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', s0); return float(A[np.minimum.reduceat(t[q], s0) < .15].sum() * 1e4)
if look: print('沒貼到圖（平方公分）', {r['n']: round(b, 1) for r in REG if r['hi'] for b in [blank(r['hi'])] if b > .5}, flush=True)
if look:
    ALL = [q for r in REG for q in every(r)] + ROPES; bpy.context.view_layer.update(); co = lambda x: (lambda a: (x.data.vertices.foreach_get('co', a), a.reshape(-1, 3))[1])(np.empty(len(x.data.vertices) * 3, np.float32)); lo_, hi_ = np.full(3, 9e9), np.full(3, -9e9); cnt = collections.Counter()
    for x in ALL: a = co(x); m = np.array(x.matrix_world); a = a @ m[:3, :3].T + m[:3, 3]; lo_, hi_ = np.minimum(lo_, a.min(0)), np.maximum(hi_, a.max(0)); cnt[x.name.split('.')[0]] += sum(len(p.vertices) - 2 for p in x.data.polygons) if low else len(x.data.polygons)
    print('GD SIZE', SID, (hi_ - lo_).round(3), lo_.round(3), hi_.round(3), 'SUM', sum(cnt.values()), dict(cnt), round(time.time() - t0), 's', flush=True); os.makedirs(look, exist_ok=True); tag = arg('tag', 'r1')
    if low or 'clay' in AV: Q.clay()
    Q.stage(wall=False, samples=int(arg('samples', 24)), sun=tuple(map(float, arg('sun', '46,10,-32').split(',')))); bpy.data.objects['REF_Ground'].scale = (5, 5, 1); sh = arg('shots'); D_ = 90.; ln = lambda px, w: 36 * D_ * px / w; up = D_ * math.tan(math.radians(2.)); big = (1536, 1024)
    fc = ((768 - 758.5) / 114.3, 0, .66 + (885 - 512) / 114.3); sc = (0, (512 - 195) / 145.5 - 2.2, .66 + (1268 - 768) / 149.6); bc = ((763 - 768) / 110.9, 0, .66 + (928 - 512) / 118.)
    SH = [('front', (fc[0], -D_, fc[2] + up), fc, ln(114.3, 1536), big), ('side', (D_, sc[1], sc[2] + up), sc, 36 * D_ * 147 / 1536, (1024, 1536)), ('back', (bc[0], D_, bc[2] + up), bc, ln(112, 1536), big), ('hero', (11.2, -14.6, 3.4), (.35, 0, 3.75), 38, (1500, 1050)), ('left34', (-11.5, -13.5, 5.6), (0, 0, 3.7), 38, (1500, 1050)), ('back34', (-12, 13.5, 6.), (0, 0, 3.7), 38, (1500, 1050)), ('door', (.3, -8.6, 2.15), (0, -1.5, 1.85), 36, (1500, 960)), ('winL', (-3.6, -5.6, 2.2), (-2.8, -2.2, 2.0), 36, (1300, 1050)), ('corner', (6.6, -6.4, 2.5), (3.6, -2.2, 3.7), 32, (1400, 1050)), ('balcony', (-6.2, -7.4, 5.6), (-1.7, -2.0, 4.8), 38, (1400, 1050)), ('roof', (8.5, -9.5, 10.5), (1.2, 0, 6.6), 40, (1400, 1050)), ('eave', (2.2, -6.8, 4.6), (2.4, -2.4, 6.2), 45, (1400, 1050)), ('base', (-4.6, -6.2, 1.5), (-3.2, -2.6, .6), 38, (1400, 900)), ('steps', (2.6, -6.0, 1.9), (.3, -2.8, .5), 38, (1400, 900)), ('sidewall', (8.5, -1.5, 2.2), (4.1, .6, 2.0), 36, (1400, 1050)), ('bwin', (1.6, 7.6, 5.5), (2.34, 2.5, 5.2), 45, (1300, 1050)), ('bbase', (-2.2, 7.2, 1.5), (-2.9, 2.7, .95), 40, (1300, 900)), ('ridge', (3.6, -7.0, 9.6), (.6, 0, 8.0), 50, (1400, 900)), ('rback', (5.5, 9.5, 9.6), (1.0, 0, 7.2), 40, (1400, 1000)), ('flag', (7.4, -8.6, 4.6), (4.3, -3.0, 4.2), 45, (1200, 1200)), ('gallery', (3.4, -4.6, 5.5), (-1.0, -1.9, 4.7), 26, (1400, 1000)), ('inside', (.1, -4.2, 1.9), (0, .2, 1.75), 26, (1400, 1000))]
    for n, a, b, l, r_ in SH:
        if (n in sh.split(',')) if sh else n in ('front', 'side', 'back', 'hero'): Q.shoot(os.path.join(look, f'{SID}_{n}_{tag}.png'), a, b, l, r_)
    lap('done')
# ---------- 烘焙、輸出 ----------
def co(x): a = np.empty(len(x.data.vertices) * 3, np.float32); x.data.vertices.foreach_get('co', a); return a.reshape(-1, 3)
def share(objs, blockers, n=36):
    """每個零件朝外看出去，有多少方向沒被擋住（只算玩家看得到的方向）；看不太到的，貼圖給小一點。"""
    from mathutils.bvhtree import BVHTree
    X, P, k = [], [], 0
    for x in blockers:
        c = co(x) @ np.array(x.matrix_world)[:3, :3].T + np.array(x.matrix_world)[:3, 3]; X.append(c); P += [tuple(k + v for v in p.vertices) for p in x.data.polygons]; k += len(c)
    T_ = BVHTree.FromPolygons(np.concatenate(X).tolist(), P); g = np.arange(n * 2) + .5; ph, th = np.arccos(1 - g / n), np.pi * (1 + 5 ** .5) * g; D_ = [V(q) for q in np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1).tolist()]; o = []; rs = np.random.default_rng(1)
    for x in objs:
        ps = x.data.polygons; a = np.array([p.area for p in ps]); idx = rs.choice(len(ps), min(60, len(ps)), p=a / a.sum(), replace=False) if len(ps) > 60 else range(len(ps)); q = w = 0.
        for i in idx: p = ps[int(i)]; c, m = p.center + p.normal * .003, p.normal; h = [d for d in D_ if d.dot(m) > .05]; q += p.area * sum(d.z > -.80 and T_.ray_cast(c, d, 2.5)[0] is None for d in h) / max(1, len(h)); w += p.area
        o.append(q / w)
    return o
if BUILD:
    import cart_photo as CP
    GN = ('Lime', 'Plank', 'Frame', 'Joinery', 'Stone', 'RoofProps'); BY = {r['n']: r for r in REG}; KR = 1.5
    OCC = [q for r in REG for q in every(r, 'lo')[1:]]; bpy.context.view_layer.update(); lap('copies')
    for r, w in zip(REG, share([r['lo'] for r in REG], [r['lo'] for r in REG] + OCC)):
        at = r['lo'].data.attributes['dn'].data; dn = np.empty(len(at), np.float32); at.foreach_get('value', dn); f = float(np.clip(math.sqrt(w / .42), .32, 1.)) * {'Flag': 1.15, 'Jar': 1.1, 'BaseTop': .12, 'WinDark': .1}.get(r['n'], 1.); f = f / float(dn.max()) if r['n'][:4] in ('Soff', 'Room', 'Deck', 'Floo') else f; at.foreach_set('value', dn * f); r['sh'] = w
    print('SHARE', {r['n']: round(r['sh'], 2) for r in REG if r['sh'] < .3}, flush=True); lap('share')
    sr_hi = CP.rope_swatch(ROPE, KR, at=(-.4, 0, -3)); sr = sr_hi.copy(); sr.data = sr_hi.data.copy(); bpy.context.scene.collection.objects.link(sr); g = sr.data.uv_layers['GUV']; g.name = 'NUV'; a = np.empty(len(g.data) * 2, np.float32); g.data.foreach_get('uv', a); a = a.reshape(-1, 2) * (2 * math.pi * CP.RR * KR, KR); g.data.foreach_set('uv', a.ravel().astype(np.float32)); I.flag(sr)
    names = D.tag_parts([*(r['lo'] for r in REG), *ROPES, sr]); idx = {n: i for i, n in enumerate(names)}; grid = lambda k: V((12. * (int(k) % 16), 10. * (int(k) // 16), 0))
    HI = {g: [r['hi'] for r in REG if r['g'] == g and r['hi']] for g in GN}; LO = {g: [r['lo'] for r in REG if r['g'] == g] for g in GN}; HI['RoofProps'].append(sr_hi); LO['RoofProps'].append(sr); LO = {g: Q.join(v, 'GD20_' + g) for g, v in LO.items()}
    for x in LO.values(): u = x.data.uv_layers.get('UVMap') or x.data.uv_layers.new(name='UVMap'); x.data.uv_layers.active = u; u.active_render = True
    def unwrap(o):
        """照格子攤平的整片直接用（NUV，公尺）；端面、碎面自動攤；最後照看得到多少縮放。"""
        me = o.data; b = bmesh.from_edit_mesh(me); G = b.faces.layers.int['gk']; [f.select_set(f[G] == 0) for f in b.faces]; bmesh.update_edit_mesh(me)
        if any(f.select for f in b.faces): bpy.ops.uv.smart_project(angle_limit=math.radians(72), island_margin=.002, area_weight=.7, scale_to_bounds=False)
        b = bmesh.from_edit_mesh(me); G, N_, U_ = b.faces.layers.int['gk'], b.loops.layers.uv['NUV'], b.loops.layers.uv['UVMap']
        for f in b.faces:
            f.select_set(True)
            if f[G]:
                for l in f.loops: l[U_].uv = l[N_].uv
        bmesh.update_edit_mesh(me); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); b = bmesh.from_edit_mesh(me); DN, U_ = b.faces.layers.float['dn'], b.loops.layers.uv['UVMap']
        for f in b.faces:
            for l in f.loops: l[U_].uv = l[U_].uv * f[DN]
        bmesh.update_edit_mesh(me)
    EX = (('Lime', .020), ('Plank', .016), ('Soff', .018), ('Room', .018), ('Deck', .018), ('Floor', .018), ('CFront', .014), ('CSide', .014), ('WinDark', .01), ('BaseTop', .07), ('Base', .026), ('Step', .024), ('Cover', .009), ('Pan', .010), ('Disc', .012), ('Horn', .012), ('Roll', .010), ('Jar', .008), ('Cup', .004), ('Ring', .004), ('Flag', .014), ('RopeSwatch', .0055))
    def ext(n): return .006 if n.startswith('Win') and 'Bar' in n else next((e for k, e in EX if n.startswith(k)), .011)
    def reach(H_, ids):
        """每種零件從多遠開始往回打：低模跟高模差得多的要遠一點。"""
        g = collections.defaultdict(set); [g[ext(names[j])].add(j) for j in ids]; return [([x for x in H_ if idx[x.name.split('.')[0]] in j], j, e) for e, j in sorted(g.items())]
    def common_ao(o, base, size):
        """柱子擺在好幾個地方、共用一張貼圖：接觸陰影每個位置各烘一次，取最亮的＝只留每個位置都有的。不然柱子上會有別處欄杆榫頭的黑塊。"""
        sc = bpy.context.scene; bk = sc.render.bake; wl = sc.world.light_settings; d0, wl.distance = wl.distance, .10; sc.cycles.samples = 48; bk.use_selected_to_active = True; o.hide_render = True; mt = bpy.data.materials.new('cao'); mt.use_nodes = True; tx = mt.node_tree.nodes.new('ShaderNodeTexImage'); mt.node_tree.nodes.active = tx; acc = np.zeros(size * size, np.float32); at, n_ = 0, 0
        for r in REG:
            for i, mm in enumerate(r['c']):
                q = OCC[at]; at += 1
                if r['g'] != 'Frame' or 'Post' not in r['n']: continue
                p = o.copy(); p.data = o.data.copy(); sc.collection.objects.link(p); b = bmesh.new(); b.from_mesh(p.data); L = b.verts.layers.float['cid']; bmesh.ops.delete(b, geom=[v for v in b.verts if round(v[L]) != idx[r['n']]], context='VERTS'); b.to_mesh(p.data); b.free(); M = Matrix(mm.tolist()); p.data.transform(M); p.data.materials.clear(); p.data.materials.append(mt); p.hide_render = False
                h = r['hi']; M0 = h.matrix_world.copy(); h.matrix_world = M @ M0; q.hide_render = True; im = bpy.data.images.new('cao', size, size); im.colorspace_settings.name = 'Non-Color'; tx.image = im; bpy.context.view_layer.update(); Q.sel([h, p], p); bpy.context.view_layer.objects.active = p
                bpy.ops.object.bake(type='AO', use_selected_to_active=True, cage_extrusion=.011, max_ray_distance=.033, margin=2, use_clear=True); a = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(a); acc = np.maximum(acc, a[::4]); n_ += 1
                h.matrix_world = M0; q.hide_render = False; tx.image = None; bpy.data.images.remove(im); me = p.data; bpy.data.objects.remove(p); bpy.data.meshes.remove(me)
        for suf, c in (('_ORM.png', 0), ('_MaskURP.png', 1)):
            im = bpy.data.images.load(base + suf); im.colorspace_settings.name = 'Non-Color'; a = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); a = a.reshape(-1, 4); k = acc > .002; old = a[:, c].copy(); a[k, c] = np.maximum(a[k, c], Q.AO_MIN + (1 - Q.AO_MIN) * acc[k]); Q._save(base + suf, tuple(a.T), size)
        print('COMMON_AO', n_, '個位置；柱子上原本最暗 5%', np.percentile(old[k], 5).round(3), '→', np.percentile(a[k, c], 5).round(3), flush=True); o.hide_render = False; wl.distance = d0; bk.use_selected_to_active = False
    def bake(objs, base, size, **k):
        o = objs[0]; g = next(q for q, x in LO.items() if x == o); H_ = HI[g]; oth = [x for x in LO.values() if x != o] + OCC; [setattr(x, 'hide_render', True) for x in oth]; X0 = co(o).copy(); c = np.empty(len(X0), np.float32); o.data.attributes['cid'].data.foreach_get('value', c); sh = np.array([grid(round(q)) for q in c], np.float32); st = {'apart': False}
        def pre(typ):                                                                    # 顏色、法線、粗糙度：每種零件拉開再烘；接觸陰影要擺回房子上，連複本一起擋
            w = typ != 'AO'
            if w == st['apart']: return
            st['apart'] = w; o.data.vertices.foreach_set('co', (X0 + sh * w).ravel()); o.data.update(); [setattr(x, 'location', grid(idx[x.name.split('.')[0]]) * w) for x in H_]; [setattr(x, 'hide_render', w) for x in oth]; bpy.context.view_layer.update()
        m = C.bake_hi(H_, o, base, size, ext=.012, unwrap=unwrap, pre=pre, sets=reach(H_, {round(float(q)) for q in np.unique(c)}), ao_sets=True, pack=dict(shape_method='CONCAVE', rotate=True, rotate_method='AXIS_ALIGNED', margin_method='SCALED', margin=.002)); pre('AO'); g == 'Frame' and common_ao(o, base, size); return m
    Q.bake_atlas = bake; Q.tri_ngons = lambda objs: None; Q.apply_mods = lambda objs: None; Q.flatten = lambda objs, n: objs[0]
    def uvm(x): u = x.data.uv_layers.get('UVMap') or x.data.uv_layers.new(name='UVMap'); x.data.uv_layers.active = u; return u.data
    def loops(x, n): q = np.empty(len(x.data.loops) * 2, np.float32); x.data.uv_layers[n].data.foreach_get('uv', q); return q.reshape(-1, 2)
    def lay_rope(so, target):
        """每一節繩子照自己在繩上的位置，到樣本上取同一段。"""
        t = target.data; a = np.zeros(len(t.polygons), np.int32); t.attributes['sw'].data.foreach_get('value', a); l = np.array([i for p in t.polygons if a[p.index] > 0 for i in p.loop_indices]); N_, U_ = loops(target, 'NUV')[l], loops(target, 'UVMap')[l]; M = np.linalg.lstsq(np.c_[N_, np.ones(len(N_))], U_, rcond=None)[0]; w, h = N_.max(0); print('SWATCH', N_.max(0).round(3), '對不齊', float(np.abs(np.c_[N_, np.ones(len(N_))] @ M - U_).max()), flush=True)
        g = loops(so, 'GUV').astype(float); y0 = np.repeat(np.minimum.reduceat(g[:, 1], np.arange(0, len(g), 4)), 4); y = y0 % ROPE['per'] + g[:, 1] - y0; uvm(so).foreach_set('uv', (np.c_[g[:, 0] * w, np.clip(y * KR, 0, h), np.ones(len(g))] @ M).ravel().astype(np.float32))
    # ---------- 複本、遠景 ----------
    RD = {n: (.50, .20) for n in names} | {n: (.45, .13) for n in names if n[:4] in ('Lime', 'Plan', 'Base', 'Step')} | {n: (.62, .26) for n in names if BY.get(n) and BY[n]['g'] in ('Frame', 'Joinery')} | {n: (1, 1) for n in names if n[:4] in ('Soff', 'Room', 'Deck', 'Floo', 'CFro', 'CSid', 'WinD', 'Base') and BY[n]['lo'] and n[:4] != 'Base' or n == 'BaseTop'} | {n: (1, 1) for n in names if n[:3] == 'Win' and 'Bar' in n} | {'Flag': (.6, .25), 'Jar': (.5, .22), 'GD20_RopePole': (.5, .14), 'GD20_RopeTie': (.5, .16), 'Ball0': (.4, .12), 'Ball1': (.4, .12), 'BenchTop': (.6, .3)} | {n: (.62, .46) for n in names if n[:4] in ('Roll', 'Band')} | {n: (.55, .34) for n in names if n[:4] == 'Horn'}
    KEEP_ = ('UVMap',)
    def strip_(x):
        """只留貼圖座標；烘焙用的輔助資料拿掉。"""
        [x.data.uv_layers.remove(x.data.uv_layers[n]) for n in [u.name for u in x.data.uv_layers] if n not in KEEP_]; [x.data.attributes.remove(x.data.attributes[n]) for n in ('sw', 'ck', 'cj', 'gk', 'dn') if n in x.data.attributes]
    def pieces(o):
        """合在一起的一組拆回一個一個零件（貼圖座標已經排好）。"""
        me = o.data; a = np.empty(len(me.vertices), np.float32); me.attributes['cid'].data.foreach_get('value', a); a = np.rint(a).astype(int); out = {}
        for c in np.unique(a):
            if names[c] == 'RopeSwatch': continue
            p = o.copy(); p.data = me.copy(); p.name = p.data.name = 'pc_' + names[c]; bpy.context.scene.collection.objects.link(p); b = bmesh.new(); b.from_mesh(p.data); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.verts[i] for i in np.flatnonzero(a != c)], context='VERTS'); b.to_mesh(p.data); b.free(); out[names[c]] = p
        return out
    def simpler(p, n, k):
        """第 k 級遠景：瓦片用自己的簡單版（貼圖座標照攤平的位置換算），其他減面。"""
        r = BY.get(n)
        if r and r['lod']:
            q = r['lod'](k); q.data.transform(Matrix(r['at'].tolist())); N0, U0, N1 = loops(p, 'NUV'), loops(p, 'UVMap'), loops(q, 'NUV'); U1 = np.zeros((len(N1), 3)); c0, c1 = N0[:, 0] > .5, N1[:, 0] > .5
            for w in (False, True):
                if (c1 == w).any(): M = np.linalg.lstsq(np.c_[N0[c0 == w], np.ones((c0 == w).sum())], U0[c0 == w], rcond=None)[0]; U1[c1 == w, :2] = np.c_[N1[c1 == w], np.ones((c1 == w).sum())] @ M
            uvm(q).foreach_set('uv', U1[:, :2].ravel().astype(np.float32)); q.data.materials.clear(); q.data.materials.append(p.data.materials[0]); Q.set_attr(q, 'cid', [float(idx[n])] * len(q.data.vertices)); return q
        q = p.copy(); q.data = p.data.copy(); bpy.context.scene.collection.objects.link(q); t = RD[n][k - 1]
        if t < 1: Q.decimate(q, t)
        return q
    def spread(P):
        """每個零件照自己的矩陣擺到每個位置，合成一個網格。"""
        out = []
        for n, p in P.items():
            r = BY.get(n); base = p.data; out.append(p)
            for i, m in enumerate(r['c'] if r else ()):
                q = bpy.data.objects.new(n, base.copy()); bpy.context.scene.collection.objects.link(q); q.data.transform(Matrix(m.tolist())); (np.linalg.det(m[:3, :3]) < 0) != (i in r['flip']) and q.data.flip_normals(); r['cut'].get(i) and bisect(q.data, r['cut'][i]); out.append(q)
        out = [q for q in out if len(q.data.polygons)]; [strip_(q) for q in out]; return Q.join(out, 'sp')
    LODM = {1: {}, 2: {}}
    def post(gobj):
        for g in GN:
            o = gobj[g]; P = pieces(o); S_ = {k: {n: simpler(p, n, k) for n, p in P.items()} for k in (1, 2)}
            for k in (1, 2): LODM[k][g] = spread(S_[k])
            j = spread(P); [q.data.transform(Matrix.Translation(V(OFF.tolist()))) for q in (j, LODM[1][g], LODM[2][g])]; old = o.data; o.data = j.data; bpy.data.objects.remove(j); bpy.data.meshes.remove(old); print('SPREAD', g, Q.tris(o), [Q.tris(LODM[k][g]) for k in (1, 2)], flush=True); lap(g)
    def lod_pre(o, k): j = Q.join([LODM[k][g] for g in GN], 'lodtmp'); old = o.data; o.data = j.data; bpy.data.objects.remove(j); bpy.data.meshes.remove(old)
    xd = (float(fx(671.5)) + float(fx(862))) / 2; st = lambda k, hw, y: ((.09 - hw, y, 0), (.09 + hw, I.YB0 + .02, .22 * k)); cols = [tuple(tuple(np.array(q, float) + OFF) for q in c) for c in COLS_ + [st(1, 1.42, -3.48), st(2, 1.38, -3.20)]]
    info = dict(name_zh='村外官道 路邊小客棧 GD20', work_pack='docs/execution/2026-12-21/B-102h-josh.md', placement='⑨ 路邊小客棧（擺放由核心組做；馬棚是另一件 GD21）', note='兩層木構：一樓白灰牆剝落露出黃土、木格窗、對開板門可以走進去（櫃台、酒架、竹燈籠）；二樓木板牆、外挑走廊；兩層黑瓦屋簷、毛石臺基三級石階；前廊一條長凳，右邊竹竿掛酒旗（旗上是酒罈圖案，沒有字）。', reference='art/references/GD20/（Codex image_gen 出的三視圖和放大圖 hi/；選用與理由見 prompt.txt）',
                method='牆板、毛石、旗子照放大參考圖上每一塊的位置雕，同一張圖當顏色和高低（art/source/a2-road-b/gd_inn.py＋inn_photo.py）；梁柱、門窗、欄杆投影同一批圖；瓦片、椽頭、窗、直條這類重複零件只做幾種、共用貼圖，擺好以後照斜脊切齊；烘到低模', double_sided='旗子兩面都有網格，不需要雙面材質', origin_note='原點＝外框底部中心、z = 0 是門口外的地面；正面朝 Blender −Y（Unity −Z）')
    RP = Q.join(ROPES, 'GD20_RopeAll') if not GO else None
    d, L, cl = Q.run_build(SID, VER, [(g, [LO[g]], 2048) for g in GN], 2048, info, cols, [('Socket_Curtain', (xd, I.YG0 - .15 + OFF[1], 2.90)), ('Socket_Sign', (xd, I.YR - .10 + OFF[1], 3.62))], ratios=((1, .98), (2, .98)), strands=[(RP, 'RoofProps', lay_rope)], lod_pre=lod_pre, post=post)
    [bpy.data.objects.remove(x) for v in HI.values() for x in v]
    Q.validate(d, SID, VER, {'size': (10.21, 7.15, 8.40), 'materials': 6, 'ctol': .02, 'tol': .03}); lap('all')
