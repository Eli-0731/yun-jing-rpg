# MS02 廣場攤販樣品（12/17）：照設計圖 P1 左邊那一攤重做。竹竿粗、有竹節和綁繩；薄布篷用布料模擬；貨品都是一個個真的模型
#   blender -b --factory-startup -P ms02_stall.py -- [tag] [quick]
import bpy, sys, math, random
from mathutils import Vector as Ve, Matrix, noise
AV = sys.argv[sys.argv.index('--') + 1:]; TAG = AV[0]; QUICK = 'quick' in AV; K = next((a[5:] for a in AV if a.startswith('kind=')), 'dry'); KS_ = ['dry', 'cloth', 'pottery', 'veg', 'wicker', 'flower', 'food']; KI = KS_.index(K); GS = open('D:/chengtian/4-素材與快取/a1-scene/ms02_goods.py', encoding='utf-8').read().split('#@MAT')
OUT = 'D:/chengtian/4-素材與快取/a1-scene/stall/'; R = random.Random(17 + KI * 101); U = R.uniform; PI = math.pi
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
# ---------- 一種材質一個網格：頂點帶 (亂數, 沿長度, 標記) 和 UV ----------
B = {}
def bd(k): return B.setdefault(k, dict(V=[], F=[], C=[], T=[]))
def tube(k, P, r, seg=8, mark=None, cap=True, tint=None):
    b = bd(k); P = [Ve(p) for p in P]; n = len(P); rr = r if hasattr(r, '__len__') else [r] * n; t0 = R.random() if tint is None else tint; b0 = len(b['V']); L = 0
    up = None
    for i, p in enumerate(P):
        d = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        if up is None: up = d.orthogonal().normalized()
        up = (up - d * up.dot(d)).normalized(); s = d.cross(up)
        if i: L += (p - P[i - 1]).length
        for j in range(seg):
            a = 2 * PI * j / seg; b['V'].append(p + (up * math.cos(a) + s * math.sin(a)) * rr[i]); b['C'].append((t0, i / max(1, n - 1), mark[i] if mark else 0)); b['T'].append((j / seg * 2 * PI * max(rr[i], .004), L))
    for i in range(n - 1):
        for j in range(seg): q = b0 + i * seg; b['F'].append((q + j, q + (j + 1) % seg, q + seg + (j + 1) % seg, q + seg + j))
    if cap: b['F'] += [tuple(b0 + j for j in reversed(range(seg))), tuple(b0 + (n - 1) * seg + j for j in range(seg))]
def lathe(k, prof, c, seg=48, wob=None, tint=None, M=None):
    b = bd(k); b0 = len(b['V']); t0 = R.random() if tint is None else tint; n = len(prof); zs = [z for _, z in prof]; lo, hi = min(zs), max(zs); c = Ve(c)
    for i, (r, z) in enumerate(prof):
        for j in range(seg):
            a = 2 * PI * j / seg; w = wob(a, z) if wob else 1; v = Ve((r * w * math.cos(a), r * w * math.sin(a), z)); v = M @ v if M else v; b['V'].append(c + v); b['C'].append((t0, (z - lo) / max(hi - lo, 1e-5), 0)); b['T'].append((a * .2, z))
    for i in range(n - 1):
        for j in range(seg): q = b0 + i * seg; b['F'].append((q + j, q + (j + 1) % seg, q + seg + (j + 1) % seg, q + seg + j))
def blob(k, c, s, M=None, tint=None, seg=8, ring=5):
    b = bd(k); b0 = len(b['V']); t0 = R.random() if tint is None else tint; c = Ve(c)
    for i in range(ring + 1):
        th = PI * i / ring
        for j in range(seg): a = 2 * PI * j / seg; v = Ve((s[0] * max(math.sin(th), .02) * math.cos(a), s[1] * max(math.sin(th), .02) * math.sin(a), s[2] * math.cos(th))); b['V'].append(c + (M @ v if M else v)); b['C'].append((t0, i / ring, 0)); b['T'].append((a, th))
    for i in range(ring):
        for j in range(seg): q = b0 + i * seg; b['F'].append((q + j, q + seg + j, q + seg + (j + 1) % seg, q + (j + 1) % seg))
def rmat(): return Matrix.Rotation(U(0, 6.28), 3, 'Z') @ Matrix.Rotation(U(-.5, .5), 3, 'X') @ Matrix.Rotation(U(-.5, .5), 3, 'Y')
# ---------- 竹竿、綁繩 ----------
def bamboo(a, b, r, k='Bamboo', bow=.006):
    a, b = Ve(a), Ve(b); L = (b - a).length; step = U(.24, .33); off = U(.05, step); P, rr, mk = [], [], []; n = max(8, int(L / .02)); nrm = (b - a).orthogonal().normalized(); ph = U(0, 6)
    for i in range(n + 1):
        t = i / n; s = t * L; q = ((s + off) % step); dn = min(q, step - q); P.append(a.lerp(b, t) + nrm * bow * math.sin(PI * t * 1.3 + ph)); rr.append(r * (1 - .10 * t) * (1 + .10 * math.exp(-(dn / .011) ** 2) - .015 * math.cos(2 * PI * q / step))); mk.append(math.exp(-(dn / .012) ** 2))
    tube(k, P, rr, 16, mk)
def loops(c, ax, r1, r2, n, w=.0075, sp=.0125, k='Rope'):      # 繞在柱子上的繩圈
    c, ax = Ve(c), Ve(ax).normalized(); u = ax.orthogonal().normalized(); v = ax.cross(u); P = []
    for i in range(n * 18 + 1): a = 2 * PI * i / 18; P.append(c + ax * (i / 18 - n / 2) * sp + u * r1 * math.cos(a) + v * r2 * math.sin(a) + Ve((U(-1, 1), U(-1, 1), U(-1, 1))) * .0008)
    tube(k, P, w, 7)
def cross(c, r, dy):      # 十字交叉綁法
    c = Ve(c)
    for s in (1, -1):
        for q in range(3):
            d = Ve((1, 0, s)).normalized(); n_ = Ve((1, 0, -s)).normalized(); P = [c + n_ * (q - 1) * .015 + d * math.cos(a) * r * 1.75 + Ve((0, 1, 0)) * math.sin(a) * (dy + .010) for a in [2 * PI * i / 26 for i in range(27)]]; tube('Rope', P, .0075, 7)
    for _ in range(2):
        P = [c + Ve((U(-.02, .02), -dy, -.02))]
        for _ in range(5): P.append(P[-1] + Ve((U(-.012, .012), -U(0, .006), -U(.02, .035))))
        tube('Rope', P, .005, 6)
W, D, RP = 1.16, .66, .058; ZF, ZB = 1.94, 2.66; ZT = .78
for x in (-W, W): bamboo((x, -D, 0), (x + U(-.01, .01), -D, ZF + .14), RP); bamboo((x, D, 0), (x, D, ZB + .12), RP * .95)
bamboo((-W - .26, -D - .10, ZF), (W + .28, -D - .10, ZF + .01), .047); bamboo((-W - .24, -D + .02, ZF + .155), (W + .26, -D + .02, ZF + .165), .050); bamboo((-W - .22, D - .09, ZB), (W + .22, D - .09, ZB), .046)
for x in (-W, W): bamboo((x * 1.055, -D - .22, ZF + .03), (x * 1.055, D + .16, ZB + .02), .036); cross((x, -D - .05, ZF), .075, .105); cross((x, D - .045, ZB), .07, .10); loops((x, -D, ZF - .13), (0, 0, 1), RP + .006, RP + .006, 4)
for x in (-.42, .40): bamboo((x, -D - .05, ZF + .20), (x, D - .02, ZB + .06), .024)
# ---------- 桌子：竹框、竹片桌面、下層架 ----------
TF, TB = -D - .14, D - .16
for z, r in ((ZT - .045, .042), (.30, .032)):
    for y in (TF + .02, TB): bamboo((-W - .12, y, z), (W + .14, y, z), r)
    for x in (-W - .02, 0, W + .02): bamboo((x, TF - .05, z - .05), (x, TB + .06, z - .05), r * .8)
for x in (-W + .13, 0.02, W - .13): bamboo((x, TF + .05, 0), (x, TF + .05, ZT - .08), .036); bamboo((x, TB - .03, 0), (x, TB - .03, ZT - .08), .034); loops((x, TF + .05, ZT - .13), (0, 0, 1), .042, .042, 3); loops((x, TF + .05, .255), (0, 0, 1), .041, .041, 3)
y = TF - .012
while y < TB + .04: r = U(.017, .021); bamboo((-W - .10 + U(-.03, .03), y, ZT - r * .5), (W + .12 + U(-.03, .03), y, ZT - r * .5), r, 'Bamboo', .002); y += r * 2.02
y = TF + .05
while y < TB: bamboo((-W + U(-.05, .02), y, .335), (W + U(-.02, .05), y, .335), .014); y += .062
for x in (-W - .07, W + .08): loops((x, TF + .02, ZT - .045), (1, 0, 0), .049, .049, 4); loops((x, TF + .02, .30), (1, 0, 0), .038, .038, 3)
# ---------- 竹編：經條不動，緯條一上一下真的穿過去 ----------
def basket(c, prof, stakes=34, rows=15, w=.0058, M=None, k='Wicker', tint=None):
    c = Ve(c); tt = R.random() if tint is None else tint; N_ = len(prof) - 1
    def pr(t): f = min(max(t, 0), .9999) * N_; i = int(f); a, b = prof[i], prof[i + 1]; return a[0] + (b[0] - a[0]) * (f - i), a[1] + (b[1] - a[1]) * (f - i)
    X = lambda v: c + (M @ v if M else v)
    for s in range(stakes): a = 2 * PI * s / stakes; tube(k, [X(Ve((pr(i / 9)[0] * math.cos(a), pr(i / 9)[0] * math.sin(a), pr(i / 9)[1]))) for i in range(10)], w, 5, tint=min(1, max(0, tt + U(-.2, .2))))
    for q in range(rows):
        t = (q + .5) / rows; r, z = pr(t); P = []
        for i in range(stakes * 4 + 1): a = 2 * PI * i / (stakes * 4); r2 = r + w * 1.15 * math.cos(stakes * a / 2 + PI * q); P.append(X(Ve((r2 * math.cos(a), r2 * math.sin(a), z + U(-.0006, .0006)))))
        tube(k, P, w * 1.12 if rows < 12 else w, 5, cap=False, tint=min(1, max(0, tt + U(-.25, .25))))
    r1, z = pr(1.)
    for o, dz in ((-.9, 0), (.9, .001), (0, .010)): tube(k, [X(Ve(((r1 + o * w) * math.cos(a), (r1 + o * w) * math.sin(a), z + dz))) for a in [2 * PI * i / 72 for i in range(73)]], w * 1.35, 7, cap=False, tint=tt * .6)
    P = []      # 收口的纏邊
    for i in range(stakes * 12 + 1): a = 2 * PI * i / (stakes * 12); e = i / 12 * 2 * PI; r2 = r1 + w * 2.4 * math.cos(e); P.append(X(Ve((r2 * math.cos(a), r2 * math.sin(a), z + .004 + w * 2.6 * math.sin(e)))))
    tube(k, P, w * .62, 4, cap=False, tint=tt * .4)
    lathe('WickerIn', [(.001, prof[0][1] + .002)] + [(p[0] - w * .9, p[1] + (.002 if i == 0 else 0)) for i, p in enumerate(prof)], c, 40, M=M, tint=tt)
def handle(c, r, h, w=.008):
    c = Ve(c)
    for o in (-.009, .009): tube('Wicker', [c + Ve((r * math.cos(a), o, h * math.sin(a))) for a in [PI * i / 22 for i in range(23)]], w, 6, tint=.4)
def tray(r, h): return [(r * .72, 0), (r * .86, h * .18), (r * .95, h * .52), (r, h)]
# ---------- 貨 ----------
def chili(c, d, L=.085, k='Chili', tint=None):
    c, d = Ve(c), Ve(d).normalized(); s = Matrix.Rotation(U(0, 6.28), 3, d) @ d.orthogonal().normalized(); bn = U(.12, .42) * L; tt = R.random() if tint is None else tint; r = U(.0062, .0088); P = [c + d * L * t + s * bn * math.sin(PI * t * .8) * t for t in [i / 6 for i in range(7)]]
    tube(k, P, [r * .62 * U(.9, 1.1), r * U(.85, 1.1), r * 1.02 * U(.8, 1.1), r * .9 * U(.8, 1.15), r * .68 * U(.8, 1.2), r * .4, r * .08], 6, tint=tt); tube('Stem', [c - d * .018 + s * .004, c - d * .006, c + d * .004], [.0016, .002, r * .72], 5)
def heap(c, r, h, n, f):
    c = Ve(c)
    for i in range(n): q = math.sqrt((i + .5) / n); a = i * 2.39996 + U(-.2, .2); z = h * (1 - q ** 1.7); p = c + Ve((q * r * math.cos(a), q * r * math.sin(a), z)); f(p, Ve((q * h * 1.5 * math.cos(a), q * h * 1.5 * math.sin(a), r)).normalized())
def dome(k, c, r, h, tint=.5): lathe(k, [(max(.001, r * t), h * (1 - t ** 1.7) - .006) for t in [i / 8 for i in range(9)]], c, 30, lambda a, z: 1 + .02 * math.sin(a * 5), tint)
def lie(n_): t = n_.orthogonal().normalized(); return (Matrix.Rotation(U(0, 6.28), 3, n_) @ t + n_ * U(-.12, .30)).normalized()      # 躺在堆面上的隨機方向
T = ZT + .012
def chl(a, b):
    def f(p, n): d = lie(n); chili(p - d * .03, d, U(a, b))
    return f
if K == 'dry':
    c = Ve((-.52, TF + .36, T)); basket(c, tray(.36, .105), 44, 11, .0056, tint=.45); dome('Chili', c + Ve((0, 0, .055)), .325, .085, .4); heap(c + Ve((0, 0, .062)), .30, .085, 420, chl(.065, .095))
def slice_(p, n):      # 曬乾的筍片／蘿蔔片：彎的薄片
    d = lie(n); s = n.cross(d).normalized(); L, w, b = U(.028, .042), U(.012, .019), U(.15, .5); q = bd('Slice'); b0 = len(q['V']); t0 = R.random()
    for side in (1, -1):
        for i in range(6):
            for j in range(4): u, v = i / 5 * 2 - 1, j / 3 * 2 - 1; e = math.sqrt(max(0, 1 - (u * .96) ** 2)); q['V'].append(p + d * L * u + s * w * v * e + n * (b * .03 * (u * u) + .012 * v * v * b + .0016 * side + .008)); q['C'].append((t0, abs(v), 0)); q['T'].append((u * L, v * w))
    for i in range(5):
        for j in range(3): a = b0 + i * 4 + j; q['F'] += [(a, a + 4, a + 5, a + 1), (a + 24, a + 25, a + 29, a + 28)]
        for j in (0, 3): a = b0 + i * 4 + j; q['F'].append((a, a + 4, a + 28, a + 24) if j == 3 else (a, a + 24, a + 28, a + 4))
if K == 'dry':
    c = Ve((.36, TF + .30, T)); basket(c, tray(.29, .095), 38, 10, .0054, tint=.7); dome('Slice', c + Ve((0, 0, .05)), .262, .065, .3); heap(c + Ve((0, 0, .058)), .245, .068, 240, slice_)
def bean(k, s): return lambda p, n: blob(k, p, (s * U(1.1, 1.35), s * U(.8, .95), s * .8), rmat(), None, 7, 4)
if K == 'dry':
    c = Ve((.92, TF + .20, T)); basket(c, tray(.185, .07), 30, 8, .005, tint=.6); dome('BeanR', c + Ve((0, 0, .036)), .165, .042); heap(c + Ve((0, 0, .040)), .158, .042, 420, bean('BeanR', .0068))
    for x, y, r, h, n, tt in ((-.96, .22, .17, .26, 12, .3), (-.10, .24, .185, .30, 14, .65), (.33, .27, .14, .21, 11, .45), (-.52, .30, .16, .22, 11, .8)): basket((x, y, T), [(r * .74, 0), (r * .84, h * .35), (r * .95, h * .72), (r, h)], 30, n, .0062, tint=tt)      # 後排高籃
    handle((.33, .27, T + .20), .14, .20); handle((-.10, .24, T + .29), .185, .17)
    dome('BeanY', (-.10, .24, T + .262), .178, .085); heap((-.10, .24, T + .268), .172, .085, 620, bean('BeanY', .0072)); dome('Chili', (-.96, .22, T + .215), .160, .085); heap((-.96, .22, T + .222), .145, .09, 190, chl(.06, .085))
def shroom(p, n):      # 香菇：傘面朝上，有裂紋
    r = U(.017, .027); d = (n + Ve((U(-.6, .6), U(-.6, .6), 0))).normalized(); lathe('Shroom', [(.001, r * .62), (r * .5, r * .55), (r * .85, r * .30), (r, r * .02), (r * .93, -r * .10), (r * .6, r * .06), (r * .16, r * .08), (r * .14, -r * .5), (.001, -r * .52)], p + n * .008, 14, lambda a, z: 1 + .05 * math.sin(a * 3 + p.x * 90), M=d.to_track_quat('Z', 'Y').to_matrix())
if K == 'dry':
    c = Ve((.72, .20, T)); basket(c, tray(.24, .085), 34, 9, .0054, tint=.35); dome('Soil', c + Ve((0, 0, .046)), .215, .06); heap(c + Ve((0, 0, .052)), .20, .075, 120, shroom)
    c = Ve((-.95, -.12, T)); basket(c, tray(.15, .06), 26, 7, .0048, tint=.8); dome('BeanY', c + Ve((0, 0, .03)), .132, .038); heap(c + Ve((0, 0, .034)), .126, .038, 300, bean('BeanY', .0066))
    c = Ve((1.06, .30, T))
    for i in range(3): basket(c + Ve((0, 0, .055 * i)), [(.10, 0), (.12, .08), (.138, .16)], 26, 8, .0056, tint=.3 + .2 * i)
def garlic(c, d, s=1.):
    c, d = Ve(c), Ve(d).normalized(); M = d.to_track_quat('Z', 'Y').to_matrix(); ph = U(0, 6); lathe('Garlic', [(r * s, z * s) for r, z in ((.0005, -.019), (.009, -.0205), (.020, -.016), (.0262, -.005), (.0245, .006), (.0165, .017), (.0085, .027), (.0050, .040), (.0042, .062), (.0030, .078))], c, 28, lambda a, z: .88 + .20 * abs(math.sin(3 * a + ph)) ** .6 * (1 if z < .02 * s else .4), M=M)
if K == 'dry':
    lathe('Soil', [(.001, .17), (.145, .165)], (-.52, .30, T), 24); heap((-.52, .30, T + .185), .125, .07, 60, lambda p, n: garlic(p + n * .012, lie(n), U(.85, 1.1)))
# ---------- 吊掛：辣椒串、蒜辮、桿秤盤 ----------
HB = Ve((0, -D - .10, ZF))
def hang(x): y = HB.y; loops((x, y, ZF + .003), (1, 0, 0), .054, .054, 2, .006, .012); tube('Rope', [(x, y - .02, ZF - .05), (x + .003, y - .008, ZF - .09), (x, y, ZF - .13)], .006, 6); return Ve((x, y, ZF - .12))
if K == 'dry':
    for x, n, Ln in ((-.84, 260, .60), (-.62, 190, .47)):
        p = hang(x); tube('Rope', [p, p - Ve((0, 0, Ln))], .007, 6)
        for i in range(n): t = (i + .5) / n; a = i * 2.4; sp = .25 + .6 * (1 - t) + U(0, .3); o = Ve((math.cos(a), math.sin(a), 0)); chili(p - Ve((0, 0, Ln * t)) + o * .012, o * sp * 1.05 + Ve((U(-.15, .15), U(-.15, .15), -1)), U(.095, .135))
    for x, n, Ln in ((-.36, 52, .44), (-.15, 44, .50)):
        p = hang(x)
        for q in range(3): tube('Straw', [p + Ve((.012 * math.sin(i * .9 + q * 2.1), .010 * math.cos(i * .9 + q * 2.1), -Ln * i / 18)) for i in range(19)], .006, 6)
        for i in range(n): t = (i + .5) / n; a = i * 2.2; o = Ve((math.cos(a), math.sin(a), -.45)); garlic(p - Ve((0, 0, .04 + (Ln - .04) * t)) + o * U(.026, .046), -o + Ve((U(-.3, .3), U(-.3, .3), .45)), U(.82, 1.2))
    p = hang(.52); tube('Iron', [p + Ve((.016 * math.sin(a), 0, -.02 + .016 * math.cos(a))) for a in [2 * PI * i / 16 * .85 for i in range(17)]], .0035, 6); z0 = p.z - .46
    lathe('Brass', [(.001, -.034), (.05, -.032), (.10, -.018), (.128, .003), (.134, .006), (.130, .009), (.10, -.012), (.05, -.026), (.001, -.028)], (p.x, p.y, z0), 48)
    for q in range(4): a = q * PI / 2 + .5; tube('Rope', [p - Ve((0, 0, .04)), Ve((p.x + .131 * math.cos(a), p.y + .131 * math.sin(a), z0 + .006))], .0032, 6)
def bundle(x, k, n, L, sp, flower=None):      # 乾草束
    p = hang(x); loops(p - Ve((0, 0, .035)), (0, 0, 1), .019, .019, 4, .004, .007)
    for i in range(n):
        a = U(0, 6.28); q = math.sqrt(R.random()); o = Ve((math.cos(a), math.sin(a), 0)) * q; l = L * U(.8, 1.05); P = [p + o * .014 + Ve((0, 0, .02)), p + o * .014 - Ve((0, 0, .05)), p + o * (.02 + sp * .4) - Ve((0, 0, l * .45)), p + o * (.02 + sp) - Ve((0, 0, l))]; tube(k, P, [.0022, .002, .0018, .001], 4)
        for j in range(12): t = U(.42, 1.02); v = P[2].lerp(P[3], (t - .45) / .55) if t > .45 else P[2]; blob(flower or k, v + Ve((U(-1, 1), U(-1, 1), U(-1, 1))) * .009, (.0075, .0075, .006) if flower else (.0048, .0048, .0095), rmat(), None, 5, 3)
if K == 'dry':
    bundle(.80, 'Millet', 60, .40, .085); bundle(.99, 'Herb', 60, .38, .075, 'Violet')
# ---------- 桌巾：粗麻布搭在桌沿，抽絲的下襬 ----------
def runner(x0, w, A, Dp, k, sd):
    b = bd(k); b0 = len(b['V']); nu, nv = 60, 70
    def S(u, s): h = max(0, s - A); fo = (.020 * math.sin(u * 13 + sd) + .010 * math.sin(u * 29 + sd * 2)) * min(1, h * 4); return Ve((x0 + (u - .5) * w * (1 + .04 * h) + .015 * math.sin(s * 6 + sd) * h * 3, (TF - .036) + (A - s if s < A else -.012 * min(1, h / .03) - fo - .010), T + .006 + .004 * noise.noise(Ve((u * 8, s * 8, sd))) - h))
    for i in range(nu + 1):
        for j in range(nv + 1): b['V'].append(S(i / nu, (A + Dp) * j / nv)); b['C'].append((.5, j / nv, 0)); b['T'].append((i / nu * w, (A + Dp) * j / nv))
    b['F'] += [(b0 + i * (nv + 1) + j, b0 + (i + 1) * (nv + 1) + j, b0 + (i + 1) * (nv + 1) + j + 1, b0 + i * (nv + 1) + j + 1) for i in range(nu) for j in range(nv)]
    for i in range(int(w / .006)): p = S(U(0, 1), A + Dp); L = U(.012, .05); tube(k, [p + Ve((0, 0, .004)), p + Ve((U(-.004, .004), U(-.003, .003), -L * .5)), p + Ve((U(-.01, .01), U(-.006, .006), -L))], .0011, 4)
if K == 'dry':
    runner(.02, .40, .42, .40, 'Hemp', 1.); runner(.80, .34, .36, .30, 'Indigo', 2.6)
# ---------- 地上：麻袋、陶罐、竹桶、盆花 ----------
def sack(c, s, k, hs, rot):
    sd = Ve((rot * 3, 2, 5)); H = .42 * s; R0 = .205 * s; P = [(.001, 0), (R0 * .8, 0), (R0 * 1.02, .02), (R0 * 1.14, .08), (R0 * 1.18, .16), (R0 * 1.12, .25), (R0 * 1.0, H * .8), (R0 * .95, H * .9), (R0 * 1.0, H * .96), (R0 * 1.10, H * .975), (R0 * 1.17, H * .945), (R0 * 1.18, H * .90), (R0 * 1.14, H * .87), (R0 * 1.10, H * .90), (R0 * 1.06, H * .985), (R0 * 1.0, H * 1.0), (R0 * .95, H * .985), (R0 * .91, H * .9)]; P2 = []
    for (a, b), (e, d) in zip(P, P[1:]): P2 += [(a + (e - a) * t / 4, b + (d - b) * t / 4) for t in range(4)]
    def wob(a, z): q = Ve((math.cos(a), math.sin(a), 0)); u = min(1, z / H); return 1 + .055 * math.sin(a * 11 + rot + 2 * noise.noise(sd + q * 1.5)) * max(0, 1 - abs(u - .80) * 1.7) + .24 * noise.noise(sd + q * 1.2 + Ve((0, 0, z * 4))) + .09 * noise.noise(sd + q * 2.6 + Ve((0, 0, z * 15)))
    lathe('Burlap', P2 + [P[-1]], c, 84, wob, .5); z = c[2] + H * .90; dome(k, (c[0], c[1], z), R0 * .90, .055 * s); heap((c[0], c[1], z + .003), R0 * .87, .055 * s, hs, bean(k, .0082))
if K == 'dry':
    sack((-.16, -1.10, 0), 1.0, 'BeanY', 620, 1.); sack((.33, -1.06, 0), .90, 'BeanR', 560, 2.4)
def jar(c, s, k, prof, lugs=4):
    P2 = []
    for i in range(len(prof) - 1):
        p0, p1, p2, p3 = prof[max(0, i - 1)], prof[i], prof[i + 1], prof[min(len(prof) - 1, i + 2)]
        for t in range(6): u = t / 6; P2.append(tuple(s * max(0, .5 * (2 * p1[q] + (p2[q] - p0[q]) * u + (2 * p0[q] - 5 * p1[q] + 4 * p2[q] - p3[q]) * u * u + (3 * p1[q] - p0[q] - 3 * p2[q] + p3[q]) * u ** 3)) for q in (0, 1)))
    lathe(k, [(max(.0005, r), z) for r, z in P2], c, 72, lambda a, z: 1 + .006 * math.sin(2 * a) + .0025 * math.sin(z * 170))
    for q in range(lugs): a = q * 2 * PI / lugs + .5; o = Ve((math.cos(a), math.sin(a), 0)); t = Ve((-math.sin(a), math.cos(a), 0)); tube(k, [Ve(c) + o * s * (.176 + .026 * math.sin(PI * i / 12)) + t * .034 * s * math.cos(PI * i / 12) + Ve((0, 0, s * (.372 + .020 * math.sin(PI * i / 12)))) for i in range(13)], .0105 * s, 8)
J = [(0, 0), (.115, 0), (.125, .012), (.165, .10), (.205, .21), (.212, .30), (.180, .375), (.118, .425), (.104, .445), (.112, .47), (.128, .485), (.126, .497), (.112, .497), (.100, .47), (.095, .42)]
if K == 'dry':
    jar((.86, -1.02, 0), 1.18, 'GlazeB', J); jar((1.36, -.98, 0), .78, 'GlazeO', J); jar((-.62, -.30, .36), .60, 'GlazeO', J, 0); jar((-.25, -.28, .36), .56, 'GlazeB', J, 0); jar((.22, -.30, .36), .62, 'GlazeB', J, 0); jar((.70, -.28, .36), .54, 'GlazeO', J, 0)
    BX = (1.55, -.40, 0)      # 竹片桶
    for i in range(22): a = 2 * PI * i / 22; bamboo((BX[0] + .165 * math.cos(a), BX[1] + .165 * math.sin(a), 0), (BX[0] + .185 * math.cos(a), BX[1] + .185 * math.sin(a), U(.60, .63)), .022, 'Bamboo', .001)
    for z in (.10, .33, .54): loops((BX[0], BX[1], z), (0, 0, 1), .196 + z * .03, .196 + z * .03, 4, .0075, .013, 'Wicker')
    basket((-1.62, -.62, 0), [(.15, 0), (.175, .12), (.19, .24), (.20, .30)], 32, 15, .0064, tint=.5); lathe('Soil', [(.001, .26), (.1, .262), (.19, .25)], (-1.62, -.62, 0), 30)
    M = Matrix.Rotation(.2, 3, 'Z') @ Matrix.Rotation(math.radians(76), 3, 'X'); basket((-.92, -1.04, .292), [(.02, 0), (.13, .002), (.24, .006), (.278, .045)], 48, 22, .0052, M, tint=.75)      # 立著的大竹篩
FP, FP0 = [], (-1.62, -.62)
exec(compile(GS[0], 'ms02_goods.py', 'exec'))
# ---------- 材質 ----------
def nodes(n): m = bpy.data.materials.new('MS02_' + n); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = next(x for x in N if x.type == 'BSDF_PRINCIPLED'); return m, N, L, b
def ramp(N, L, f, st):
    r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
    while len(e) < len(st): e.new(.5)
    for i, (p, c) in enumerate(st): e[i].position = p; e[i].color = (*c, 1)
    L.new(f, r.inputs[0]); return r.outputs[0]
def mth(N, L, op, a, b):
    q = N.new('ShaderNodeMath'); q.operation = op
    for i, v in enumerate((a, b)):
        if isinstance(v, (int, float)): q.inputs[i].default_value = v
        else: L.new(v, q.inputs[i])
    return q.outputs[0]
def mixc(N, L, f, a, b, mode='MIX'):
    q = N.new('ShaderNodeMix'); q.data_type = 'RGBA'; q.blend_type = mode; fi = next(i for i in q.inputs if i.type == 'VALUE'); ci = [i for i in q.inputs if i.type == 'RGBA']
    for i, v in zip([fi] + ci, (f, a, b)):
        if isinstance(v, tuple): i.default_value = (*v, 1)
        elif isinstance(v, (int, float)): i.default_value = v
        else: L.new(v, i)
    return next(o for o in q.outputs if o.type == 'RGBA')
def base(n):
    m, N, L, b = nodes(n); at = N.new('ShaderNodeAttribute'); at.attribute_name = 'Col'; s = N.new('ShaderNodeSeparateColor'); L.new(at.outputs['Color'], s.inputs[0]); uv = N.new('ShaderNodeTexCoord')
    def nz(sc_, det=5, st=None, co='Object'):
        q = N.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = sc_; q.inputs['Detail'].default_value = det; src = uv.outputs[co]
        if st: mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = st; L.new(src, mp.inputs[0]); src = mp.outputs[0]
        L.new(src, q.inputs['Vector']); return q.outputs[0]
    def bump(h, s_, d): q = N.new('ShaderNodeBump'); q.inputs['Strength'].default_value = s_; q.inputs['Distance'].default_value = d; L.new(h, q.inputs['Height']); L.new(q.outputs[0], b.inputs['Normal'])
    return m, N, L, b, s.outputs, nz, bump, uv
def simple(n, st, rough=.6, var=.5, spec=.4, bs=.25, bf=140):      # 每件貨顏色不同 + 細斑
    m, N, L, b, s, nz, bump, uv = base(n); f = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', s[0], var), mth(N, L, 'MULTIPLY', nz(55, 4), 1 - var)); L.new(ramp(N, L, f, st), b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec; bump(nz(bf, 4), bs, .002); return m
def m_bamboo():
    m, N, L, b, s, nz, bump, uv = base('Bamboo'); st = nz(1, 7, (95, 2.2, 1), 'UV'); bl = nz(4.5, 9); f = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', st, .42), mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', bl, .42), mth(N, L, 'MULTIPLY', s[0], .16)))
    c = ramp(N, L, f, [(.32, (.060, .034, .016)), (.44, (.165, .098, .043)), (.56, (.285, .185, .085)), (.72, (.42, .305, .165))]); c = mixc(N, L, mth(N, L, 'MULTIPLY', s[2], .78), c, (.062, .034, .016)); L.new(c, b.inputs['Base Color']); L.new(ramp(N, L, st, [(.3, (.62,) * 3), (.7, (.40,) * 3)]), b.inputs['Roughness']); bump(mth(N, L, 'SUBTRACT', st, mth(N, L, 'MULTIPLY', s[2], .5)), .45, .004); return m
def m_wicker(n, k):
    m, N, L, b, s, nz, bump, uv = base(n); f = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', s[0], .55), mth(N, L, 'MULTIPLY', nz(9, 6), .45)); L.new(ramp(N, L, f, [(.22, tuple(k * v for v in (.11, .058, .022))), (.5, tuple(k * v for v in (.30, .180, .075))), (.78, tuple(k * v for v in (.50, .350, .165)))]), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .62; bump(nz(1, 4, (300, 6, 1), 'UV'), .3, .002); return m
def m_cloth(n, st, pat=None, weave=420, trans=.0):
    m, N, L, b, s, nz, bump, uv = base(n); sp = N.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs['UV'], sp.inputs[0]); sn = lambda a, k: mth(N, L, 'SINE', mth(N, L, 'MULTIPLY', a, k), 0)
    wv = mth(N, L, 'MULTIPLY', mth(N, L, 'ADD', sn(sp.outputs[0], weave * 6.283), sn(sp.outputs[1], weave * 6.283)), .25)
    th = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', nz(1, 4, (260, 5, 1), 'UV'), .5), mth(N, L, 'MULTIPLY', nz(1, 4, (5, 260, 1), 'UV'), .5)); f = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', nz(3.2, 8), .62), mth(N, L, 'MULTIPLY', th, .38)); c = ramp(N, L, f, st)
    if pat:      # 藍染白花
        M1 = lambda op, a, b=0: mth(N, L, op, a, b); u_, v_ = sp.outputs[0], sp.outputs[1]; w_ = M1('MULTIPLY', M1('SUBTRACT', nz(60, 3, None, 'UV'), .5), .10); S_ = 9.
        def flower(ou, ov, k, r0):      # 一格一朵：k 瓣、花心、外圈
            fx = M1('ADD', M1('SUBTRACT', M1('FRACT', M1('ADD', M1('MULTIPLY', u_, S_), ou)), .5), w_); fy = M1('ADD', M1('SUBTRACT', M1('FRACT', M1('ADD', M1('MULTIPLY', v_, S_), ov)), .5), w_); r = M1('SQRT', M1('ADD', M1('MULTIPLY', fx, fx), M1('MULTIPLY', fy, fy))); a = M1('ARCTAN2', fy, fx)
            pe = M1('MULTIPLY', M1('ADD', M1('MULTIPLY', M1('ABSOLUTE', M1('COSINE', M1('MULTIPLY', a, k / 2))), .62), .38), r0); return M1('MULTIPLY', M1('LESS_THAN', r, pe), M1('GREATER_THAN', M1('ABSOLUTE', M1('SUBTRACT', r, r0 * .32)), r0 * .07))
        g = M1('MAXIMUM', flower(0, 0, 8, .36), flower(.5, .5, 4, .20)); g = M1('MAXIMUM', g, M1('MAXIMUM', flower(.5, 0, 4, .09), flower(0, .5, 4, .09))); p_ = M1('MULTIPLY', g, ramp(N, L, nz(45, 5, None, 'UV'), [(.36, (.30,) * 3), (.52, (.92,) * 3)])); c = mixc(N, L, p_, c, (.50, .48, .42) if n != 'Canopy_cloth' else (.30, .325, .345))
    L.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .92; b.inputs['Specular IOR Level'].default_value = .12; bump(mth(N, L, 'ADD', wv, mth(N, L, 'MULTIPLY', th, .8)), .5, .0022)
    if trans: t = N.new('ShaderNodeBsdfTranslucent'); L.new(c, t.inputs[0]); mx = N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = trans; o = next(x for x in N if x.type == 'OUTPUT_MATERIAL'); L.new(b.outputs[0], mx.inputs[1]); L.new(t.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0])
    return m
def m_glaze(n, a, b_, c_):
    m, N, L, b, s, nz, bump, uv = base(n); dr = nz(1, 8, (20, 20, 1.5)); f = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', dr, .62), mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', nz(7, 6), .28), mth(N, L, 'MULTIPLY', s[1], .10))); L.new(ramp(N, L, f, [(.42, a), (.54, b_), (.70, c_)]), b.inputs['Base Color']); L.new(ramp(N, L, nz(9, 5), [(.35, (.12,) * 3), (.7, (.30,) * 3)]), b.inputs['Roughness']); bump(nz(1, 3, (5, 5, 60)), .2, .003); return m
def m_garlic():      # 紙一樣的外皮：直的細紋、有的帶紫
    m, N, L, b, s, nz, bump, uv = base('Garlic'); st = nz(1, 4, (110, 4, 1), 'UV'); c = ramp(N, L, mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', st, .6), mth(N, L, 'MULTIPLY', s[0], .4)), [(.25, (.36, .25, .20)), (.42, (.56, .46, .36)), (.62, (.70, .62, .50))]); c = mixc(N, L, ramp(N, L, mth(N, L, 'MULTIPLY', s[0], st), [(.36, (0,) * 3), (.55, (.45,) * 3)]), c, (.27, .12, .16)); c = mixc(N, L, ramp(N, L, s[1], [(.55, (0,) * 3), (.9, (.8,) * 3)]), c, (.42, .32, .19)); L.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .5; bump(st, .5, .003); return m
MT = dict(Bamboo=m_bamboo(), Wicker=m_wicker('Wicker', 1.), WickerIn=m_wicker('WickerIn', .42), Hemp=m_cloth('Hemp', [(.3, (.17, .118, .066)), (.52, (.33, .245, .150)), (.7, (.47, .37, .245))]), Indigo=m_cloth('Indigo', [(.3, (.022, .036, .085)), (.7, (.060, .095, .20))], True),
    Burlap=m_cloth('Burlap', [(.3, (.135, .088, .045)), (.5, (.275, .190, .105)), (.72, (.42, .315, .19))], None, 260), Rope=simple('Rope', [(.25, (.135, .078, .030)), (.7, (.36, .235, .110))], .85), Straw=simple('Straw', [(.3, (.30, .22, .11)), (.7, (.58, .47, .28))], .8),
    Chili=simple('Chili', [(.20, (.030, .004, .004)), (.45, (.115, .008, .006)), (.70, (.215, .014, .008)), (.88, (.30, .040, .014))], .42, .68, .35, 1.0, 230), Shroom=simple('Shroom', [(.25, (.050, .026, .013)), (.5, (.145, .080, .040)), (.75, (.33, .22, .125))], .7, .4, .3, .6, 90), Stem=simple('Stem', [(.3, (.10, .085, .03)), (.7, (.24, .22, .09))], .7), Slice=simple('Slice', [(.25, (.42, .30, .15)), (.5, (.64, .51, .31)), (.75, (.78, .68, .48))], .65, .6),
    Garlic=m_garlic(), BeanR=simple('BeanR', [(.25, (.055, .010, .008)), (.6, (.165, .028, .018)), (.85, (.30, .075, .04))], .24, .8), BeanY=simple('BeanY', [(.25, (.36, .21, .055)), (.55, (.56, .37, .12)), (.8, (.70, .52, .23))], .38, .8),
    Millet=simple('Millet', [(.3, (.42, .26, .05)), (.7, (.72, .52, .17))], .7), Herb=simple('Herb', [(.3, (.06, .09, .022)), (.7, (.17, .21, .06))], .75), Violet=simple('Violet', [(.3, (.20, .08, .30)), (.7, (.46, .27, .58))], .7), Iron=simple('Iron', [(.3, (.03, .027, .024)), (.7, (.09, .07, .05))], .5), Soil=simple('Soil', [(.3, (.035, .022, .013)), (.7, (.09, .058, .033))], .95),
    GlazeB=m_glaze('GlazeB', (.010, .005, .003), (.040, .016, .007), (.20, .085, .022)), GlazeO=m_glaze('GlazeO', (.055, .020, .006), (.185, .080, .020), (.40, .205, .060)))
MT['Brass'] = simple('Brass', [(.3, (.20, .115, .035)), (.7, (.46, .30, .11))], .34); next(x for x in MT['Brass'].node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs['Metallic'].default_value = .85
exec(compile(GS[1], 'ms02_goods_mat.py', 'exec'))
root = bpy.data.objects.new('MS02_Stall_' + K, None); sc.collection.objects.link(root); tot = 0
def mk(name, b, mat):
    global tot
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in b['V']], [], b['F']); me.materials.append(mat); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', [q for c in b['C'] for q in (*c, 1)]); ul = me.uv_layers.new(name='UVMap'); vi = [0] * len(me.loops); me.loops.foreach_get('vertex_index', vi); ul.data.foreach_set('uv', [q for i in vi for q in b['T'][i]]); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.parent = root; tot += sum(len(p.vertices) - 2 for p in me.polygons); return o
for k, b in B.items(): mk('MS02_' + K + '_' + k, b, MT[k])
# ---------- 布篷：布料模擬，綁在前後兩根橫竿上 ----------
nu, nv = (96, 72); x0, x1 = -W - .20, W + .22; Y0, Z0 = D + .10, ZB + .065; Y1, Z1 = -D - .03, ZF + .225; OV = .20; Ls = math.hypot(Y0 - Y1, Z0 - Z1); b = dict(V=[], F=[], C=[], T=[]); pin = []; TIE = (x0 + .05, -.78, -.30, .22, .70, x1 - .05)
for i in range(nu + 1):
    for j in range(nv + 1):
        s = j / nv * (Ls + OV); u = x0 + (x1 - x0) * i / nu; edge = .012 * noise.noise(Ve((u * 5, 3, 1))) if j == nv else 0
        if s <= Ls: t = s / Ls; p = Ve((u, Y0 + (Y1 - Y0) * t, Z0 + (Z1 - Z0) * t + .03 * math.sin(PI * t) + .010 * noise.noise(Ve((u * 3, t * 4, 2)))))
        else: h = s - Ls; p = Ve((u, Y1 - min(h, .06) - .004 * noise.noise(Ve((u * 6, h, 4))), Z1 - max(0, h - .05) + edge))
        b['V'].append(p); b['C'].append((.5, j / nv, 0)); b['T'].append((u, s)); ti = min(abs(u - q) for q in TIE); pin.append(1. if (j < 2) or (abs(s - Ls) < .03 and ti < .03) else 0.)
b['F'] = [(i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1) for i in range(nu) for j in range(nv)]
CN = dict(dry=None, cloth=('Indigo', [(.32, (.020, .032, .070)), (.5, (.058, .090, .175)), (.7, (.115, .155, .250))]), pottery=('', [(.33, (.085, .028, .018)), (.5, (.215, .072, .044)), (.68, (.33, .150, .095))]), veg=('', [(.33, (.075, .080, .040)), (.5, (.185, .190, .105)), (.68, (.31, .305, .190))]), wicker=('', [(.33, (.22, .165, .095)), (.5, (.42, .345, .225)), (.68, (.56, .48, .34))]), flower=('', [(.33, (.34, .28, .20)), (.5, (.58, .51, .40)), (.68, (.71, .65, .54))]), food=('', [(.33, (.19, .095, .022)), (.5, (.38, .225, .070)), (.68, (.53, .365, .150))]))[K]
if K == 'dry': MT['Canopy'] = m_cloth('Canopy', [(.34, (.155, .098, .050)), (.44, (.33, .235, .135)), (.53, (.48, .375, .245)), (.66, (.60, .50, .355))], None, 300, .25)
else: MT['Canopy'] = m_cloth('Canopy_' + K, CN[1], bool(CN[0]), 300, .25)
cl = mk('MS02_' + K + '_Canopy', b, MT['Canopy']); vg = cl.vertex_groups.new(name='pin')
for i, w in enumerate(pin):
    if w: vg.add([i], w, 'ADD')
BO = bpy.data.objects['MS02_' + K + '_Bamboo']; BO.modifiers.new('col', 'COLLISION'); BO.collision.thickness_outer = .006
md = cl.modifiers.new('cloth', 'CLOTH'); S = md.settings; S.vertex_group_mass = 'pin'; S.mass = .25; S.quality = 8; S.tension_stiffness = 25; S.compression_stiffness = 12; S.bending_stiffness = .12; S.shrink_min = -.055; md.collision_settings.distance_min = .006; md.point_cache.frame_end = 60
for f in range(1, 61): sc.frame_set(f)
dg = bpy.context.evaluated_depsgraph_get(); co = [v.co.copy() for v in cl.evaluated_get(dg).data.vertices]; cl.modifiers.clear(); BO.modifiers.clear()
for v, c in zip(list(cl.data.vertices), co): v.co = c
print('CANOPY z', round(min(c.z for c in co), 2), round(max(c.z for c in co), 2), flush=True)
sb = cl.modifiers.new('sub', 'SUBSURF'); sb.levels = sb.render_levels = 1; so = cl.modifiers.new('thick', 'SOLIDIFY'); so.thickness = .0025
B.clear()      # 前緣抽絲、綁篷布的繩
for i in range(nu * 5): a = co[(i // 5) * (nv + 1) + nv].lerp(co[(i // 5 + 1) * (nv + 1) + nv], (i % 5) / 5); tube('Canopy', [a + Ve((0, 0, .004)), a + Ve((U(-.004, .004), U(-.004, .004), -U(.008, .022)))], .0010, 4)
for q in TIE: loops((q, -D + .02, ZF + .165), (1, 0, 0), .062, .062, 3, .006, .011)
for k, b in B.items(): mk('MS02_' + K + '_tie_' + k, b, MT[k])
# 盆花：用現成的紫花
with bpy.data.libraries.load('D:/chengtian/4-素材與快取/a1-scene/zones/ZN10_Flowers_v002.blend') as (s_, d_): d_.objects = [q for q in s_.objects if q.startswith('QP01')]
g = {}
for o in d_.objects:
    if o and o.type == 'MESH' and o.parent: g.setdefault(o.parent.name, []).append(o)
print('FLOWERS', sorted(g))
if FP0: FP += [(FP0[0] + .075 * math.cos(i * 1.7), FP0[1] + .075 * math.sin(i * 1.7), .25, 0, 'Purple') for i in range(8)]
if FP0 and K != 'dry': basket((*FP0, 0), [(.15, 0), (.175, .12), (.19, .24), (.20, .30)], 32, 15, .0064, tint=.5); lathe('Soil', [(.001, .26), (.1, .262), (.19, .25)], (*FP0, 0), 30); [mk('MS02_' + K + '_fb_' + k, b, MT[k]) for k, b in B.items() if k in ('Wicker', 'WickerIn', 'Soil')]
for i, (x, y, z, s_, kw_) in enumerate(FP):
    ks_ = [k for k in sorted(g) if kw_ in k] or sorted(g); kn = ks_[i % len(ks_)]
    for o in g[kn]:
        for q_ in range(1 if not s_ else 2): q = bpy.data.objects.new('MS02_' + K + '_Flower%d' % i, o.data); sc.collection.objects.link(q); q.parent = root; q.matrix_world = Matrix.Translation((x + (.03 * s_ * math.cos(q_ * 3.1 + i)), y + .03 * s_ * math.sin(q_ * 3.1 + i), z)) @ Matrix.Rotation(i * 1.3 + q_ * 2, 4, 'Z') @ Matrix.Scale(.62 if not s_ else .50 * s_ ** .5, 4) @ o.matrix_basis
print('TRIS', tot, flush=True); bpy.ops.wm.save_as_mainfile(filepath=OUT + f'MS02_Stall_{K}_{TAG}.blend', compress=True)
# ---------- 出圖 ----------
me = bpy.data.meshes.new('floor'); me.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)]); fo = bpy.data.objects.new('floor', me); sc.collection.objects.link(fo); fm, N, L, bb = nodes('Floor'); tc = N.new('ShaderNodeTexCoord'); vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 1.7; L.new(tc.outputs['Object'], vo.inputs['Vector']); n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 5; n1.inputs['Detail'].default_value = 9; L.new(tc.outputs['Object'], n1.inputs['Vector'])
L.new(mixc(N, L, ramp(N, L, vo.outputs[0], [(.012, (0,) * 3), (.04, (1,) * 3)]), (.07, .058, .045), ramp(N, L, n1.outputs[0], [(.3, (.21, .175, .14)), (.7, (.40, .35, .29))])), bb.inputs['Base Color']); bb.inputs['Roughness'].default_value = .85; me.materials.append(fm)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.55, .68, .85, 1); bg.inputs[1].default_value = .75
sl = bpy.data.lights.new('sun', 'SUN'); sl.energy = 4.2; sl.color = (1, .93, .82); sl.angle = .012; so_ = bpy.data.objects.new('sun', sl); sc.collection.objects.link(so_); so_.rotation_euler = (math.radians(46), 0, math.radians(-38))
sc.render.engine = 'CYCLES'; sc.cycles.samples = 48 if QUICK else 160; sc.cycles.use_denoising = True
try:
    pf = bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type = 'OPTIX'; pf.get_devices(); [setattr(d, 'use', True) for d in pf.devices]; sc.cycles.device = 'GPU'
except Exception as e: print('GPU?', e)
sc.render.resolution_x, sc.render.resolution_y = 1400, 1000; sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except TypeError as e: print('LOOK', e)
for nm, loc, tgt, ln in (('front', (-2.2, -4.3, 1.75), (0, -.2, 1.12), 34), ('goods', (-1.35, -2.5, 1.72), (-.10, -.45, 1.02), 38), ('right', (2.9, -3.7, 1.7), (.15, -.25, 1.1), 34)):
    cd = bpy.data.cameras.new(nm); cd.lens = ln; c = bpy.data.objects.new(nm, cd); sc.collection.objects.link(c); c.location = loc; c.rotation_euler = (Ve(tgt) - Ve(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = c; sc.render.filepath = OUT + f'{TAG}_{nm}.png'; bpy.ops.render.render(write_still=True); print('SHOT', nm, flush=True)
