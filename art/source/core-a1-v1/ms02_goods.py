# MS02 其他六種攤子的貨（12/17）：cloth 布莊、pottery 陶器、veg 菜、wicker 竹器、flower 花草藥、food 蒸籠熱食。由 ms02_stall.py 讀進去執行
SZ = .36      # 下層架高度
def strip(k, P, w, fold=.25, nrm=None, tint=None):      # 葉子、玉米殼：中間有摺的長條
    b = bd(k); P = [Ve(p) for p in P]; n = len(P); b0 = len(b['V']); t0 = R.random() if tint is None else tint; ref = Ve(nrm) if nrm else Ve((0, 0, 1))
    for i, p in enumerate(P):
        d = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized(); s = d.cross(ref); s = s.normalized() if s.length > 1e-3 else d.orthogonal().normalized(); u = s.cross(d).normalized(); t = i / (n - 1); ww = w * (math.sin(PI * min(1, t * .9 + .09)) ** .7)
        for q in (-1, -.5, 0, .5, 1): b['V'].append(p + s * ww * q + u * abs(q) * ww * fold); b['C'].append((t0, t, 1 - abs(q))); b['T'].append((q * w, t))
    b['F'] += [(b0 + i * 5 + j, b0 + i * 5 + j + 1, b0 + i * 5 + j + 6, b0 + i * 5 + j + 5) for i in range(n - 1) for j in range(4)]
def sweep(prof, s): return [(r * s, z * s) for r, z in prof]
def smooth(prof, n=6):
    P2 = []
    for i in range(len(prof) - 1):
        p0, p1, p2, p3 = prof[max(0, i - 1)], prof[i], prof[i + 1], prof[min(len(prof) - 1, i + 2)]
        for t in range(n): u = t / n; P2.append((max(.0005, .5 * (2 * p1[0] + (p2[0] - p0[0]) * u + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * u * u + (3 * p1[0] - p0[0] - 3 * p2[0] + p3[0]) * u ** 3)), .5 * (2 * p1[1] + (p2[1] - p0[1]) * u + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * u * u + (3 * p1[1] - p0[1] - 3 * p2[1] + p3[1]) * u ** 3)))
    return P2 + [(max(.0005, prof[-1][0]), prof[-1][1])]
def tilt(a=.12): return Matrix.Rotation(U(0, 6.28), 3, 'Z') @ Matrix.Rotation(U(-a, a), 3, 'X')
# ---------- 布 ----------
def folded(c, w, d, h, k, rot=0.):      # 摺好的一疊布：前面看得到一層層的摺邊
    b = bd(k); M_ = Matrix.Rotation(rot, 3, 'Z'); c = Ve(c); lay = max(2, int(h / .011)); z = 0
    for q in range(lay):
        hh = h / lay; b0 = len(b['V']); sx, sy = U(-.004, .004), U(-.004, .004); nx, na = 14, 12
        for i in range(nx + 1):
            for j in range(na):
                a = 2 * PI * j / na; e = .0 if 0 < i < nx else .006; yy = math.copysign(abs(math.cos(a)) ** .35, math.cos(a)) * (d / 2 - e); zz = math.copysign(abs(math.sin(a)) ** .8, math.sin(a)) * (hh / 2 * .98 - e * .2); x = (i / nx - .5) * w; b['V'].append(c + M_ @ Ve((x + sx, yy + sy, z + hh / 2 + zz + .0016 * math.sin(i * 1.1 + q)))); b['C'].append((.5, i / nx, 0)); b['T'].append((x, yy + zz * 2 + q * .13))
        b['F'] += [(b0 + i * na + j, b0 + i * na + (j + 1) % na, b0 + (i + 1) * na + (j + 1) % na, b0 + (i + 1) * na + j) for i in range(nx) for j in range(na)] + [tuple(b0 + j for j in reversed(range(na))), tuple(b0 + nx * na + j for j in range(na))]; z += hh
    return z
def roll(a, b_, r, k):      # 一捲布：兩頭看得到一圈圈
    a, b_ = Ve(a), Ve(b_); d = (b_ - a).normalized(); u = d.orthogonal().normalized(); v = d.cross(u); tube(k, [a.lerp(b_, t) for t in (0, .02, .25, .5, .75, .98, 1)], [r * .97, r, r * 1.01, r * .99, r * 1.01, r, r * .97], 28)
    for e, s in ((a, -1), (b_, 1)): tube(k, [e + d * s * .002 + (u * math.cos(t * .5) + v * math.sin(t * .5)) * r * (.12 + .84 * t / 60) for t in range(61)], r * .045, 5)
def hangcloth(x0, w, L, k, sd, y, z, L2=.35):      # 搭在橫竿上的一幅布
    b = bd(k); b0 = len(b['V']); nu, nv = 44, 72; Lt = L + L2
    def S(u, s): h = abs(s - L2); side = -1 if s > L2 else 1; f = min(1, h * 3); return Ve((x0 + (u - .5) * w * (1 - .05 * f) + .01 * math.sin(h * 5 + sd), y + side * (.052 * min(1, h / .05) ** .5) - f * (.026 * math.sin(u * 11 + sd) + .012 * math.sin(u * 23 + sd * 3)) * (1 if side < 0 else .5), z + .052 * math.sqrt(max(0, 1 - min(1, h / .05) ** 2)) - max(0, h - .02)))
    for i in range(nu + 1):
        for j in range(nv + 1): b['V'].append(S(i / nu, Lt * j / nv)); b['C'].append((.5, j / nv, 0)); b['T'].append((i / nu * w, Lt * j / nv))
    b['F'] += [(b0 + i * (nv + 1) + j, b0 + (i + 1) * (nv + 1) + j, b0 + (i + 1) * (nv + 1) + j + 1, b0 + i * (nv + 1) + j + 1) for i in range(nu) for j in range(nv)]
    for _ in range(int(w / .007)): p = S(U(0, 1), Lt); tube(k, [p + Ve((0, 0, .004)), p + Ve((U(-.005, .005), U(-.004, .004), -U(.012, .035)))], .0011, 4)
def yarn(c, r, k):      # 線球
    c = Ve(c); blob(k, c, (r * .94,) * 3, None, .5, 14, 9)
    for _ in range(11): u = Ve((U(-1, 1), U(-1, 1), U(-1, 1))).normalized(); v = u.orthogonal().normalized(); w = u.cross(v); o = U(-.5, .5); [tube(k, [c + (u * (o + q * .09) + (v * math.cos(a) + w * math.sin(a)) * math.sqrt(max(0, 1 - (o + q * .09) ** 2))) * r for a in [2 * PI * i / 20 for i in range(21)]], r * .05, 4, cap=False) for q in range(3)]
# ---------- 陶瓷 ----------
BOWL = [(0, 0), (.032, 0), (.034, .012), (.058, .022), (.078, .048), (.086, .072), (.083, .073), (.072, .048), (.050, .026), (.001, .018)]
PLATE = [(0, 0), (.06, 0), (.062, .008), (.105, .020), (.130, .034), (.128, .037), (.10, .025), (.055, .013), (.001, .012)]
VASE = [(0, 0), (.055, 0), (.06, .01), (.088, .08), (.098, .15), (.080, .22), (.045, .27), (.036, .31), (.042, .345), (.058, .36), (.050, .358), (.034, .33), (.03, .28)]
BOTTLE = [(0, 0), (.05, 0), (.055, .01), (.082, .06), (.080, .12), (.045, .18), (.022, .22), (.018, .29), (.026, .31), (.020, .308), (.013, .28)]
POT = [(0, 0), (.07, 0), (.075, .01), (.112, .06), (.122, .11), (.105, .155), (.078, .175), (.082, .185), (.06, .20), (.025, .212), (.012, .216), (.016, .232), (.018, .242), (.001, .25)]
URN = [(0, 0), (.085, 0), (.095, .012), (.14, .10), (.17, .20), (.165, .30), (.13, .37), (.125, .385), (.15, .40), (.152, .415), (.135, .412), (.115, .39), (.12, .30)]
FPOT = [(0, 0), (.075, 0), (.08, .008), (.092, .07), (.104, .13), (.118, .135), (.12, .155), (.112, .157), (.104, .14), (.09, .12), (.001, .118)]
def pot(prof, c, s, k, a=.0): lathe(k, smooth(sweep(prof, s), 5), c, 44, lambda a_, z: 1 + .006 * math.sin(2 * a_) + .002 * math.sin(z * 190 / s), M=tilt(a) if a else None)
def teapot(c, s, k, rot):
    pot(POT, c, s, k); c = Ve(c); o = Ve((math.cos(rot), math.sin(rot), 0)); tube(k, [c + (o * x + Ve((0, 0, z))) * s for x, z in ((.10, .075), (.145, .085), (.175, .125), (.195, .175), (.215, .185))], [.026 * s, .022 * s, .016 * s, .012 * s, .012 * s], 12)
    tube(k, [c + (-o * (.105 + .075 * math.sin(a)) + Ve((0, 0, .11 + .062 * math.cos(a)))) * s for a in [PI * i / 14 for i in range(15)]], .0095 * s, 8)
def bowls(c, s, n, k):
    for i in range(n): pot(BOWL, Ve(c) + Ve((U(-.003, .003), U(-.003, .003), i * .026 * s)), s, k)
# ---------- 菜 ----------
def cabbage(c, s, n=17):
    b = bd('Cabbage'); c = Ve(c); M_ = tilt(.5); nu, nv = 9, 9
    for l in range(n):
        t = l / (n - 1); r = (.080 + .020 * t) * s; ph = l * 2.39996; end = .04 + 1.25 * t ** 3; hw = 1.45 - .25 * t; b0 = len(b['V']); tt = R.random()
        for i in range(nu + 1):
            for j in range(nv + 1): u, v = i / nu * 2 - 1, j / nv; th = PI * (.97 - v * (.97 - end * .42)); cu = t ** 3 * max(0, v - .72) * .14 * s; e = hw * (math.sin(PI * min(1, v * .72 + .12)) ** .5); a = ph + u * e; rr = r * (1 + .03 * math.sin(u * 14 + l) * v + .05 * abs(u) ** 2) + cu; b['V'].append(c + M_ @ Ve((rr * math.sin(th) * math.cos(a), rr * math.sin(th) * math.sin(a), r * 1.0 + rr * math.cos(th) * 1.02))); b['C'].append((tt, v * (.55 + .45 * t), 1 - abs(u))); b['T'].append((u * .05, v * .12))
        b['F'] += [(b0 + i * (nv + 1) + j, b0 + (i + 1) * (nv + 1) + j, b0 + (i + 1) * (nv + 1) + j + 1, b0 + i * (nv + 1) + j + 1) for i in range(nu) for j in range(nv)]
def leaves(p, d, n, L, k='Leaf', w=.018):
    d = Ve(d).normalized()
    for _ in range(n): s = (d + Ve((U(-1, 1), U(-1, 1), U(-.3, .7))) * .45).normalized(); l = L * U(.7, 1.1); tube('LeafStem', [p, p + s * l * .55], [.0034, .002], 5); strip(k, [p + s * l * t + Ve((0, 0, -l * .28 * max(0, t - .4) ** 2 * 3)) for t in (.28, .42, .56, .7, .85, 1.)], w * U(.8, 1.2), .35)
def root(k, p, d, L, r, lf=7, LL=.13):      # 白蘿蔔、紅蘿蔔
    p, d = Ve(p), Ve(d).normalized(); bn = d.orthogonal() * U(-.02, .02); tube(k, [p + d * L * t + bn * math.sin(PI * t) for t in (0, .02, .08, .25, .5, .72, .88, .97, 1.04)], [r * q for q in (.35, .72, .95, 1, .92, .70, .42, .16, .04)], 14); leaves(p, -d, lf, LL)
def eggplant(p, d, s): p, d = Ve(p), Ve(d).normalized(); bn = d.orthogonal().normalized() * .03 * s; tube('Eggplant', [p + d * .24 * s * t + bn * math.sin(PI * t) for t in (0, .05, .15, .35, .6, .8, .93, 1)], [q * s for q in (.010, .019, .024, .030, .037, .036, .024, .004)], 14); tube('LeafStem', [p - d * .035 * s, p - d * .01 * s, p + d * .006 * s, p + d * .022 * s], [.004, .005, .022 * s, .0235 * s], 8)
def cuke(p, d, s): p, d = Ve(p), Ve(d).normalized(); bn = d.orthogonal().normalized() * .025 * s; tube('Cuke', [p + d * .23 * s * t + bn * math.sin(PI * t) for t in [i / 12 for i in range(13)]], [s * .019 * (math.sin(PI * min(1, max(.04, i / 12 * .96 + .02))) ** .35) * U(.95, 1.05) for i in range(13)], 12)
def pumpkin(c, s): lathe('Pumpkin', [(r * s, z * s) for r, z in ((.001, .012), (.05, .002), (.10, .018), (.128, .055), (.125, .095), (.09, .125), (.045, .128), (.012, .115), (.001, .113))], c, 72, lambda a, z: 1 - .10 * abs(math.cos(a * 5)) ** 3, M=tilt(.15)); tube('LeafStem', [Ve(c) + Ve((0, 0, .11 * s)), Ve(c) + Ve((.006, 0, .15 * s)), Ve(c) + Ve((.022, .01, .175 * s))], [.012 * s, .008 * s, .010 * s], 6)
def corn(p, d, s=1.):
    p, d = Ve(p), Ve(d).normalized(); u = d.orthogonal().normalized(); v = d.cross(u)
    for i in range(22):
        t = i / 21; r = .021 * s * (1 - .55 * t ** 3)
        for j in range(12): a = 2 * PI * j / 12 + (i % 2) * 0; blob('Corn', p + d * (.03 + .145 * t) * s + (u * math.cos(a) + v * math.sin(a)) * r, (.0062 * s,) * 3, None, None, 6, 3)
    for q in range(5): a = q * 1.256 + U(-.2, .2); o = u * math.cos(a) + v * math.sin(a); strip('Husk', [p + o * .012 * s, p + o * .030 * s + d * .02 * s, p + o * (.06 + U(0, .02)) * s - d * .03 * s, p + o * .065 * s - d * .10 * s, p + o * .05 * s - d * .16 * s], .016 * s, .3, o)
def scallion(p, d, n, L=.34):
    p, d = Ve(p), Ve(d).normalized(); s = d.cross(Ve((0, 0, 1))).normalized()
    for i in range(n): o = s * (i - n / 2) * .011 + Ve((0, 0, U(0, .022))); q = U(.9, 1.1); tube('Scallion', [p + o, p + o + d * .05, p + o + d * L * .5 * q, p + o * 1.6 + d * L * .8 * q, p + o * 2.2 + d * L * q + Ve((0, 0, -.01))], [.0068, .0056, .0050, .0042, .0012], 7)
    loops(p + d * L * .36 + Ve((0, 0, .012)), d, n * .0060 + .006, .020, 3, .0025, .005, 'Straw')
def fill(c, r, h, n, f, under='Soil'): dome(under, Ve(c) - Ve((0, 0, .004)), r, h, .5); heap(c, r * .9, h, n, f)
# ---------- 竹器 ----------
def hat(c, r, M_=None):      # 斗笠
    basket(c, [(r, 0), (r * .72, r * .14), (r * .42, r * .30), (r * .10, r * .52)], 52, 20, .0034, M_, tint=U(.5, .95)); e = M_ or Matrix.Identity(3); P = [Ve(c) + e @ Ve((r * math.cos(a), r * math.sin(a), 0)) for a in [2 * PI * i / 60 for i in range(61)]]; tube('Wicker', P, .0075, 6, cap=False, tint=.3)
def rnd(r, h, b=.78): return [(r * b, 0), (r * .92, h * .25), (r * 1.02, h * .62), (r, h)]
# ---------- 熱食 ----------
def steamer(c, r, n, lid=True):      # 蒸籠：竹片箍、一層層、蓋子是編的
    c = Ve(c); z = 0
    for i in range(n): lathe('Bamboo', [(r * .9, .004), (r, 0), (r * 1.005, .02), (r, .068), (r * .95, .070), (r * .94, .01)], c + Ve((U(-.003, .003), U(-.003, .003), z)), 56, M=tilt(.0)); [tube('Wicker', [c + Ve((r * 1.012 * math.cos(a), r * 1.012 * math.sin(a), z + dz)) for a in [2 * PI * q / 56 for q in range(57)]], .0055, 6, cap=False, tint=.35) for dz in (.012, .058)]; z += .071
    if lid: basket(c + Ve((0, 0, z)), [(r * 1.02, 0), (r * 1.0, .025), (r * .7, .052), (r * .04, .066)], 40, 13, .0044, tint=.7); tube('Wicker', [c + Ve((.035 * math.cos(a), 0, z + .060 + .032 * math.sin(a))) for a in [PI * i / 10 for i in range(11)]], .006, 6, tint=.3)
    return z
def bun(p, n_=None): ph = U(0, 6); lathe('Bun', [(.001, 0), (.030, 0), (.038, .010), (.038, .022), (.028, .036), (.012, .043), (.005, .047), (.001, .043)], Ve(p), 26, lambda a, z: 1 + (.06 * math.sin(a * 11 + ph + z * 60) if z > .014 else 0), M=tilt(.12))
def lantern(x, s=1.):      # 竹編紙燈籠，裡面有光
    p = hang(x); c = p - Ve((0, 0, .20 * s)); lathe('Lamp', [(.045 * s, -.11 * s), (.075 * s, -.085 * s), (.086 * s, 0), (.075 * s, .085 * s), (.045 * s, .11 * s)], c, 28, tint=.5)
    for i in range(14): a = 2 * PI * i / 14; tube('Wicker', [c + Ve((r * s * 1.02 * math.cos(a), r * s * 1.02 * math.sin(a), z * s)) for r, z in ((.046, -.11), (.076, -.085), (.087, 0), (.076, .085), (.046, .11))], .0026, 5, tint=.4)
    for r, z in ((.047, -.112), (.077, -.08), (.088, -.03), (.088, .03), (.077, .08), (.047, .112)): tube('Wicker', [c + Ve((r * s * math.cos(a), r * s * math.sin(a), z * s)) for a in [2 * PI * i / 32 for i in range(33)]], .004 if abs(z) > .1 else .0026, 5, cap=False, tint=.3)
    tube('Rope', [p + Ve((0, 0, .01)), c + Ve((0, 0, .11 * s))], .0035, 5); tube('TassR', [c - Ve((0, 0, .112 * s)), c - Ve((0, 0, .15 * s))], [.004, .009], 8); [tube('TassR', [c + Ve((U(-.006, .006), U(-.006, .006), -.15 * s)), c + Ve((U(-.014, .014), U(-.014, .014), -U(.22, .25) * s))], .0012, 4) for _ in range(26)]
def haws(c, h=1.15):      # 糖葫蘆草把
    c = Ve(c); tube('Bamboo', [c, c + Ve((0, 0, h * .55))], .017, 12); tube('Straw', [c + Ve((0, 0, h * t)) for t in (.5, .54, .75, .96, 1.)], [.045, .085, .092, .082, .04], 24)
    for _ in range(260): a, z = U(0, 6.28), U(.51, .99) * h; o = Ve((math.cos(a), math.sin(a), 0)); tube('Straw', [c + o * .086 + Ve((0, 0, z)), c + o * U(.092, .102) + Ve((U(-.01, .01), U(-.01, .01), z - U(.03, .07)))], .0016, 4)
    for z in (.56, .75, .93): loops(c + Ve((0, 0, h * z)), (0, 0, 1), .094, .094, 4, .004, .007)
    for i in range(20):
        a = i * 2.4; o = Ve((math.cos(a), math.sin(a), .75)).normalized(); q = c + Ve((0, 0, h * (.60 + .36 * i / 20))) + Ve((math.cos(a), math.sin(a), 0)) * .07; tube('Wicker', [q, q + o * .27], .0022, 5)
        for j in range(6): blob('Haw', q + o * (.085 + j * .033), (.0165, .0165, .0155), rmat(), U(.3, .9), 12, 7)
# ======================== 各攤的擺法 ========================
FP = []      # 花：(x, y, z, 大小, 花種關鍵字)
def fpot(x, y, z, s, kw, k='Clay'): pot(FPOT, (x, y, z), s, k); lathe('Soil', [(.001, .128 * s), (.09 * s, .126 * s)], (x, y, z), 20); FP.append((x, y, z + .12 * s, s, kw))
if K == 'cloth':
    cs = ['Indigo', 'Madder', 'Ochre', 'Hemp', 'TeaG', 'IndigoP', 'Plum']
    for x, w, k, sd in ((-.86, .46, 'IndigoP', 1), (-.34, .42, 'Madder', 2.2), (.16, .44, 'Indigo', 3.1), (.66, .40, 'Ochre', 4.3), (1.04, .26, 'TeaG', 5.)): hangcloth(x, w, 1.28, k, sd, D - .09, ZB)
    for x, w, L, k, sd in ((-.98, .20, .62, 'Madder', 1.4), (-.74, .20, .52, 'Ochre', 2.4), (.98, .22, .66, 'Indigo', .4)): hangcloth(x, w, L, k, sd, -D - .10, ZF, .22)
    i = 0
    for x, y, n in ((-.98, -.42, 4), (-.60, -.46, 5), (-.98, -.06, 5), (-.60, -.08, 3), (.98, -.44, 5), (.98, -.06, 4)):
        z = T
        for q in range(n): z += folded((x + U(-.008, .008), y + U(-.008, .008), z), U(.30, .33), U(.25, .28), U(.030, .048), cs[(i * 3 + q * 2) % 7], U(-.05, .05))
        i += 1
    r_ = .052      # 布捲堆成金字塔
    for lv in range(3):
        for q in range(5 - lv): x = .06 + (q - (4 - lv) / 2) * r_ * 2.05; z = T + r_ + lv * r_ * 1.76; roll((x, -.66 + U(-.02, .02), z), (x, .02 + U(-.02, .02), z), r_, cs[(q * 2 + lv * 3) % 7])
    runner(.62, .36, .46, .34, 'Indigo', 1.7); c = Ve((.52, -.34, T)); basket(c, tray(.17, .08), 30, 9, .005, tint=.6); dome('Soil', c + Ve((0, 0, .02)), .14, .02)
    for i in range(9): a = i * 2.4; q = .10 * math.sqrt(i / 9); yarn(c + Ve((q * math.cos(a), q * math.sin(a), .055 + .030 * (i < 3))), .040, cs[i % 7])
    for x in (-.8, -.35, .15, .62, .98): folded((x, -.30, SZ), .34, .30, U(.10, .18), cs[int(x * 10) % 7], U(-.08, .08))
    for bx, by in ((-1.02, -1.10), (1.42, -.82)):
        basket((bx, by, 0), rnd(.20, .36, .8), 34, 16, .0066, tint=.5)
        for i in range(7): a = i * .9; o = Ve((math.cos(a), math.sin(a), 0)) * (.11 if i else 0); roll(Ve((bx, by, .03)) + o * .8, Ve((bx, by, U(.62, .86))) + o * 1.3, .042, cs[(i * 2 + 1) % 7])
    jar((.50, -1.06, 0), .95, 'GlazeB', J); pot(URN, (.95, -1.10, 0), .80, 'Clay'); FP0 = (-1.62, -.50)
elif K == 'pottery':
    G = ['GlazeB', 'GlazeO', 'Celadon', 'Clay', 'WhiteG']
    for i, (x, s, p) in enumerate(((-1.02, .95, VASE), (-.78, .9, BOTTLE), (-.54, .85, URN), (-.22, 1.0, VASE), (.04, 1.0, BOTTLE), (.32, .82, URN), (.62, 1.05, VASE), (.88, .95, BOTTLE), (1.10, .9, VASE))): pot(p, (x, .26 + U(-.03, .03), T), s, G[(i * 2 + 1) % 5])
    for i, (x, n) in enumerate(((-1.02, 5), (-.80, 7), (.18, 6), (.40, 4), (1.08, 5))): bowls((x, -.62 + U(-.02, .02), T), 1.05, n, G[(i * 3 + 2) % 5])
    teapot((-.46, -.50, T), 1.0, 'Clay', 2.6); teapot((-.08, -.52, T), .95, 'Celadon', .4); teapot((.74, -.48, T), 1.0, 'GlazeB', 2.9); teapot((-.75, -.18, T), .85, 'GlazeO', 2.2)
    for i in range(6): a = -.3 + i * .1; pot(PLATE, (-.38 + i * .035, -.12, T + .004 * i), .95, G[2 + i % 3])
    for x, y in ((.12, -.18), (.22, -.24), (.32, -.17), (.24, -.10), (.42, -.22)): pot(BOWL, (x, y, T), .55, 'WhiteG')
    pot(URN, (.62, -.12, T), .50, 'Celadon'); pot(URN, (.92, -.14, T), .55, 'GlazeO'); pot(VASE, (1.12, -.20, T), .7, 'Clay')
    for i, x in enumerate((-.95, -.60, -.25, .20, .58, .95)): pot([J, URN, POT][i % 3], (x, -.26, SZ), [.58, .70, 1.2][i % 3], G[i % 5])
    jar((-.60, -1.12, 0), 1.30, 'GlazeB', J); jar((-.08, -1.14, 0), 1.02, 'GlazeO', J); pot(URN, (.36, -1.08, 0), 1.0, 'Clay'); jar((.86, -1.10, 0), 1.18, 'Celadon', J); pot(URN, (1.40, -.96, 0), 1.25, 'GlazeB'); pot(URN, (1.52, -.46, 0), 1.0, 'Clay'); jar((-1.08, -1.04, 0), .85, 'Clay', J)
    for x, s in ((-.80, .42), (-.52, .36), (.48, .40), (.82, .44)):
        p = hang(x); pot(POT if x < 0 else VASE, p - Ve((0, 0, .02 + s * .40)), s * 1.35, G[int(abs(x) * 10) % 5]); tube('Rope', [p, p - Ve((0, 0, .06))], .005, 6)
    runner(-.22, .34, .30, .30, 'Hemp', 2.2); FP0 = None
elif K == 'veg':
    for i, (x, y) in enumerate(((-1.0, -.60), (-.78, -.52), (-1.0, -.36), (-.78, -.28), (-.89, -.45))): cabbage((x, y, T + (.11 if i == 4 else 0)), 1.12)
    c = Ve((-.26, -.50, T)); basket(c, tray(.30, .10), 38, 10, .0055, tint=.6); dome('WickerIn', c + Ve((0, 0, .04)), .26, .04)
    for i in range(26): sg = 1 if i % 2 else -1; q = i // 2; root('Carrot', c + Ve((sg * (.19 - .02 * (q % 3)), -.19 + .031 * q, .085 + .026 * (i % 2) + .012 * (q % 2))), (-sg, U(-.12, .12), -.04), U(.20, .26), U(.018, .025), 5, .10)
    c = Ve((.36, -.50, T)); basket(c, tray(.28, .095), 38, 10, .0055, tint=.4); dome('WickerIn', c + Ve((0, 0, .04)), .25, .05)
    for i in range(22): eggplant(c + Ve((-.13 + .03 * (i % 3), -.21 + .019 * i, .080 + .030 * (i % 3))), (1, U(-.25, .25), U(-.06, .06)), U(.85, 1.1))
    c = Ve((.95, -.48, T)); basket(c, tray(.26, .09), 34, 10, .0055, tint=.7); dome('WickerIn', c + Ve((0, 0, .04)), .22, .05)
    for i in range(24): cuke(c + Ve((-.12 + .02 * (i % 3), -.19 + .0165 * i, .078 + .026 * (i % 3))), (1, U(-.2, .2), U(-.05, .05)), U(.9, 1.15))
    for i in range(4): scallion((-.46 + .25 * i, .04, T + .012), (U(-.15, .15), 1, .02), 16)
    for x, y, s in ((-1.0, .18, 1.05), (-.74, .25, .85), (1.02, .20, 1.1), (.76, .28, .9)): pumpkin((x, y, T), s)
    for x in (-.8, -.3, .25, .75): pumpkin((x, -.26, SZ), U(.95, 1.2))
    c = Ve((-.62, -1.10, 0)); basket(c, rnd(.27, .27), 40, 12, .0068, tint=.5); dome('WickerIn', c + Ve((0, 0, .17)), .25, .05)
    for i in range(12): a = i * 2.4; q = .17 * math.sqrt((i + .5) / 12); root('Radish', c + Ve((q * math.cos(a), q * math.sin(a), .42 + U(-.03, .03))), (U(-.25, .25) - .4 * math.cos(a), U(-.25, .25), -1), U(.26, .32), U(.032, .042), 8, .20)
    c = Ve((.08, -1.12, 0)); basket(c, rnd(.29, .22), 40, 10, .0068, tint=.35); dome('WickerIn', c + Ve((0, 0, .13)), .27, .05); [cabbage(c + Ve((.15 * math.cos(a), .15 * math.sin(a), .16)), 1.1) for a in (0.4, 2.0, 3.5, 5.1)]; cabbage(c + Ve((0, 0, .29)), 1.15)
    c = Ve((.76, -1.10, 0)); basket(c, rnd(.25, .25), 38, 11, .0066, tint=.65); fill(c + Ve((0, 0, .20)), .23, .09, 26, lambda p, n: corn(p - lie(n) * .05, lie(n), .95))
    for x, s in ((1.30, 1.7), (1.52, 1.35)): pumpkin((x, -.86 + .34 * (x > 1.4), 0), s)
    for x in (-.86, -.56, .62, .92):
        p = hang(x)
        for i in range(9): a = i * 2.4; o = Ve((math.cos(a), math.sin(a), 0)); corn(p + o * .025 - Ve((0, 0, .06 + .030 * i)), o * .42 + Ve((0, 0, -1)), 1.05)
    p = hang(-.02); [tube('Iron', [p, p - Ve((0, 0, .05))], .0035, 6)]; lathe('Brass', [(.001, -.034), (.05, -.032), (.10, -.018), (.128, .003), (.134, .006), (.130, .009), (.10, -.012), (.05, -.026), (.001, -.028)], (p.x, p.y, p.z - .46), 48); [tube('Rope', [p - Ve((0, 0, .04)), Ve((p.x + .131 * math.cos(a), p.y + .131 * math.sin(a), p.z - .454))], .0032, 6) for a in (.5, 2.07, 3.64, 5.21)]; FP0 = None
elif K == 'wicker':
    for x, y, r, n in ((-.98, -.40, .20, 4), (-.50, -.48, .22, 3), (1.02, -.42, .19, 5)):      # 疊起來的竹篩
        for i in range(n): basket((x + U(-.01, .01), y + U(-.01, .01), T + i * .034), tray(r * U(.97, 1.02), .075), 34, 9, .0052, tint=U(.2, .9))
    for x, y, r, h, hd in ((-.02, -.50, .15, .17, .16), (.36, -.52, .13, .20, .14), (.68, -.46, .12, .14, .13), (-.72, .20, .19, .30, 0), (-.24, .18, .17, .34, .18), (.22, .20, .18, .25, 0), (.68, .18, .16, .32, .17), (1.06, .18, .14, .24, .15), (-1.06, .20, .13, .22, .14)): basket((x, y, T), rnd(r, h, U(.7, .88)), int(26 + r * 50), int(h / .021), .0060, tint=U(.15, .9)); hd and handle((x, y, T + h - .01), r, hd)
    for x in (-.85, -.35, .15, .62, 1.0): basket((x, -.28, SZ), rnd(.17, .22, .8), 30, 11, .006, tint=U(.2, .9))
    for x, s in ((-.92, .15), (-.60, .13), (-.28, .16), (.52, .14), (.86, .16)): p = hang(x); basket(p - Ve((0, 0, .18 + s)), rnd(s * .85, s * 1.1, .7), 26, 8, .005, tint=U(.3, .9)); handle(p - Ve((0, 0, .19 - s * .1)), s * .85, .17 - s * .1, .006)
    p = hang(.14); hat(p - Ve((0, .02, .22)), .20, Matrix.Rotation(math.radians(84), 3, 'X'))
    for i, (x, y) in enumerate(((-.62, -1.12), (.98, -1.08))):
        for q in range(3 - i): hat((x, y, .015 + q * .055), .235)
    M_ = Matrix.Rotation(-.15, 3, 'Z') @ Matrix.Rotation(math.radians(75), 3, 'X'); basket((.26, -1.06, .335), [(.02, 0), (.15, .002), (.28, .006), (.32, .05)], 52, 25, .0054, M_, tint=.8); basket((-.12, -1.10, .25), [(.02, 0), (.11, .002), (.20, .006), (.235, .045)], 42, 19, .0052, M_, tint=.35)
    basket((-1.16, -1.06, 0), [(.15, 0), (.17, .18), (.21, .40), (.25, .56)], 40, 24, .0070, tint=.5); basket((1.50, -.62, 0), [(.20, 0), (.235, .15), (.24, .35), (.20, .50)], 42, 22, .0070, tint=.7); basket((1.46, -1.10, 0), rnd(.19, .24), 34, 11, .0066, tint=.3)
    FP0 = None
elif K == 'flower':
    ks = [('Herb', 'Violet'), ('Millet', None), ('Herb', 'Rose'), ('Straw', 'Cream'), ('Herb', None), ('Herb', 'Violet'), ('Herb', 'Rose'), ('Straw', 'Orange')]
    for i in range(8): bundle(-.98 + i * .28, ks[i][0], 56, U(.36, .46), U(.07, .09), ks[i][1])
    kw = ['Purple', 'White', 'Pink', 'Yellow', 'Blue', 'Ball']
    for i, (x, y, s) in enumerate(((-1.02, .22, 1.), (-.72, .26, .9), (-.42, .20, 1.05), (-.10, .25, .95), (.22, .22, 1.), (.54, .26, .9), (.84, .20, 1.05), (1.12, .24, .9))): fpot(x, y, T, s, kw[i % 6], ['Clay', 'GlazeO', 'Celadon'][i % 3])
    for i, (x, y, s) in enumerate(((-.90, -1.08, 1.5), (-.50, -1.16, 1.2), (.62, -1.12, 1.35), (1.04, -1.06, 1.6), (1.46, -.92, 1.3), (1.52, -.44, 1.5), (-1.56, -.80, 1.6), (-1.58, -.32, 1.3))): fpot(x, y, 0, s, kw[(i * 5 + 1) % 6], ['Clay', 'GlazeB', 'Clay', 'GlazeO'][i % 4])
    for i, (x, r, k, h) in enumerate(((-.94, .22, 'Rose', .06), (-.46, .23, 'Cream', .06), (.02, .22, 'Orange', .055), (.50, .23, 'HerbLeaf', .07), (.98, .22, 'Violet', .06))):
        c = Ve((x, -.50, T)); basket(c, tray(r, .08), 34, 9, .0052, tint=U(.3, .8)); dome(k, c + Ve((0, 0, .040)), r * .88, h)
        for q in range(420): a, rr = q * 2.4, r * .84 * math.sqrt((q + .5) / 420); p = c + Ve((rr * math.cos(a), rr * math.sin(a), .046 + h * (1 - (rr / r / .9) ** 1.7))); d = Ve((U(-1, 1), U(-1, 1), U(-.1, .5))).normalized(); strip(k, [p, p + d * .009, p + d * .018], U(.004, .007), .4)
    for x in (-.8, -.4, 0, .4, .8): basket((x, -.26, SZ), rnd(.15, .20, .8), 28, 10, .0058, tint=U(.2, .8)); dome('HerbLeaf', (x, -.26, SZ + .13), .14, .05); [strip('HerbLeaf', [Ve((x, -.26, SZ + .17)) + Ve((U(-.12, .12), U(-.12, .12), U(-.02, .03))) + Ve((U(-.02, .02), U(-.02, .02), .008 * q)) for q in range(3)], .008) for _ in range(90)]
    c = Ve((.04, -1.10, 0)); basket(c, rnd(.24, .30), 38, 13, .0066, tint=.6); handle(c + Ve((0, 0, .28)), .24, .30, .010); FP += [(.04 + .10 * math.cos(a), -1.10 + .10 * math.sin(a), .20, 1.4, kw[q % 6]) for q, a in enumerate((0, 1.5, 3., 4.6))]; dome('Soil', c + Ve((0, 0, .2)), .22, .03); FP0 = None
elif K == 'food':
    steamer((-.84, -.36, T), .23, 4); steamer((-.36, -.42, T), .20, 3); z = steamer((.10, -.40, T), .22, 2, False)
    for i in range(7): a = i * 1.047; bun((.10 + (.125 * math.cos(a) if i else 0), -.40 + (.125 * math.sin(a) if i else 0), T + z - .012))
    steamer((-.62, .16, T), .20, 5); steamer((-.14, .20, T), .18, 2)
    for x, y, n in ((.52, -.62, 6), (.70, -.50, 8), (.52, -.38, 5)): bowls((x, y, T), .92, n, 'WhiteG')
    teapot((.98, -.50, T), 1.05, 'Clay', 2.5); teapot((.92, -.10, T), 1.15, 'GlazeB', 2.8); [pot(BOWL, (x, y, T), .52, 'Celadon') for x, y in ((1.12, -.28), (1.22, -.36), (1.14, -.72), (1.02, -.74))]
    c = Ve((.42, .10, T)); basket(c, tray(.22, .07), 32, 8, .0052, tint=.6); dome('WickerIn', c + Ve((0, 0, .02)), .2, .02); [bun(c + Ve((.14 * math.sqrt(i / 11) * math.cos(i * 2.4), .14 * math.sqrt(i / 11) * math.sin(i * 2.4), .030 + .032 * (i < 4)))) for i in range(12)]
    pot(VASE, (1.14, .22, T), .62, 'Clay'); [tube('Wicker', [Ve((1.14, .22, T + .10)), Ve((1.14 + U(-.035, .035), .22 + U(-.035, .035), T + .40))], .0028, 5) for _ in range(26)]
    for x in (-.85, -.40, .10): steamer((x, -.26, SZ), .19, 3, False)
    jar((.58, -.26, SZ), .60, 'GlazeO', J, 0); jar((.96, -.26, SZ), .58, 'GlazeB', J, 0)
    lathe('Clay', smooth([(.15, 0), (.17, .01), (.185, .12), (.20, .26), (.22, .36), (.215, .385), (.17, .38), (.16, .30)], 5), (-1.54, -.50, 0), 48); lathe('Iron', smooth([(.001, .33), (.14, .34), (.20, .39), (.245, .46), (.255, .47), (.25, .475), (.20, .42)], 4), (-1.54, -.50, 0), 48); steamer((-1.54, -.50, .465), .22, 3); lathe('Ember', [(.001, .10), (.15, .10)], (-1.54, -.50, 0), 20)
    for i in range(26): a = U(0, 6.28); p = Ve((-1.50 + U(-.05, .05), -1.04 + U(-.06, .06), .03 + .030 * (i // 5))); d = Ve((1, U(-.25, .25), U(-.05, .05))); tube('Log', [p - d * .20, p, p + d * .20], [.020, .022, .019], 8)
    haws((1.52, -.82, 0), 1.75); sack((-.45, -1.10, 0), .95, 'BeanY', 560, 1.3); jar((.12, -1.08, 0), 1.0, 'GlazeB', J); basket((.66, -1.06, 0), rnd(.22, .26), 34, 12, .0064, tint=.5); fill((.66, -1.06, .20), .20, .07, 40, lambda p, n: garlic(p + n * .012, lie(n), 1.2))
    lantern(-.86); lantern(.88); lantern(-.40, .85); runner(.30, .36, .40, .34, 'Madder', 1.1); FP0 = None
#@MAT
def m_grad(n, st, rough=.55, var=.3, bs=.25, bf=60, spec=.4):      # 顏色沿長度變（菜葉從白到綠、蘿蔔頂端帶綠）
    m, N, L, b, s, nz, bump, uv = base(n); f = mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', s[1], 1 - var), mth(N, L, 'MULTIPLY', mth(N, L, 'ADD', mth(N, L, 'MULTIPLY', nz(40, 5), .6), mth(N, L, 'MULTIPLY', s[0], .4)), var)); L.new(ramp(N, L, f, st), b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = spec; bump(nz(bf, 5), bs, .003); return m
MT.update(IndigoP=m_cloth('IndigoP', [(.3, (.020, .034, .080)), (.7, (.062, .105, .22))]), Madder=m_cloth('Madder', [(.3, (.095, .020, .014)), (.55, (.215, .052, .034)), (.72, (.31, .100, .066))]), Ochre=m_cloth('Ochre', [(.3, (.25, .135, .030)), (.7, (.50, .32, .105))]), TeaG=m_cloth('TeaG', [(.3, (.060, .075, .036)), (.7, (.185, .205, .115))]), Plum=m_cloth('Plum', [(.3, (.065, .026, .055)), (.7, (.185, .095, .150))]),
    Celadon=m_glaze('Celadon', (.085, .125, .090), (.175, .235, .175), (.31, .37, .285)), WhiteG=m_glaze('WhiteG', (.36, .35, .31), (.53, .515, .465), (.65, .635, .585)), Clay=simple('Clay', [(.25, (.115, .052, .026)), (.5, (.225, .112, .060)), (.8, (.34, .195, .115))], .82, .35, .2, .5, 60),
    Cabbage=m_grad('Cabbage', [(.10, (.62, .64, .46)), (.38, (.42, .53, .22)), (.62, (.17, .30, .065)), (.9, (.075, .165, .035))], .5), Leaf=m_grad('Leaf', [(.1, (.11, .20, .035)), (.9, (.055, .125, .022))], .55), LeafStem=simple('LeafStem', [(.3, (.12, .19, .045)), (.7, (.26, .33, .105))], .6), Radish=m_grad('Radish', [(.10, (.30, .40, .14)), (.26, (.66, .67, .52)), (.9, (.76, .74, .66))], .45, .2), Carrot=m_grad('Carrot', [(.1, (.33, .095, .012)), (.5, (.58, .175, .022)), (.9, (.48, .155, .03))], .5),
    Eggplant=simple('Eggplant', [(.2, (.014, .004, .020)), (.8, (.060, .013, .070))], .2, .6, .5, .1), Cuke=simple('Cuke', [(.3, (.030, .085, .014)), (.7, (.105, .20, .040))], .45, .4, .4, .7, 160), Pumpkin=simple('Pumpkin', [(.3, (.27, .085, .014)), (.55, (.46, .175, .030)), (.8, (.40, .23, .07))], .45, .3, .4, .5, 50), Corn=simple('Corn', [(.2, (.50, .27, .028)), (.8, (.74, .50, .10))], .35, .8), Husk=m_grad('Husk', [(.1, (.50, .44, .22)), (.9, (.60, .50, .30))], .8), Scallion=m_grad('Scallion', [(.08, (.70, .70, .58)), (.25, (.40, .52, .20)), (.5, (.085, .20, .035)), (.9, (.05, .135, .024))], .45, .15),
    Rose=simple('Rose', [(.3, (.26, .035, .075)), (.7, (.55, .165, .22))], .75), Cream=simple('Cream', [(.3, (.56, .46, .27)), (.7, (.76, .69, .52))], .75), Orange=simple('Orange', [(.3, (.46, .145, .015)), (.7, (.68, .33, .045))], .75), HerbLeaf=simple('HerbLeaf', [(.3, (.060, .085, .024)), (.7, (.185, .205, .075))], .8),
    Bun=simple('Bun', [(.3, (.62, .56, .46)), (.7, (.77, .73, .65))], .65, .3, .3, .12), TassR=simple('TassR', [(.3, (.16, .012, .010)), (.7, (.34, .035, .025))], .8), Haw=simple('Haw', [(.3, (.19, .006, .006)), (.8, (.40, .022, .014))], .10, .7, .6, .05), Log=simple('Log', [(.3, (.06, .038, .022)), (.7, (.185, .125, .075))], .9, .4, .2, .8, 70))
def glow(n, c, e): m, N, L, b = nodes(n); b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = e; return m
MT.update(Lamp=glow('Lamp', (.95, .56, .20), 1.5), Ember=glow('Ember', (.9, .18, .03), 3.))
