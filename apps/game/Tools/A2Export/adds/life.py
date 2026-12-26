# A2 新加的東西：荷塘（荷葉、荷花、花苞、蓮蓬、小棧板）、鴨子、白鷺、稻草人。各做成原型，場景再擺
#   python bl.py <log> -b --factory-startup -P ../a2-plan/adds/life.py -- [shot]
import sys; sys.path.insert(0, 'D:/chengtian/4-素材與快取/a2-plan/houses')
import bpy
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
from hk import *
import hk
AD = 'D:/chengtian/4-素材與快取/a2-plan/adds/'; Rn = random.Random(12); N1 = lambda *p: noise.noise(Vector(p)); PR = []


def mat_leaf():
    m = MB('LT_Leaf'); a, r = m.at('ang'), m.at('rho'); v = m.ma('ABSOLUTE', m.ma('SINE', m.ma('MULTIPLY', a, 10.5))); vein = m.ma('MULTIPLY', m.rng(v, .13, .02), m.rng(r, .04, .3)); fine = m.rng(m.ma('ABSOLUTE', m.ma('SINE', m.ma('ADD', m.ma('MULTIPLY', a, 42.), m.ma('MULTIPLY', r, 6.)))), .25, .02)
    c = m.mix(m.at('tone'), (.018, .062, .022), (.075, .135, .034)); c = m.mix(m.rng(m.nz(7, 5), .4, .7, 0, .5), c, m.mul(c, (1.35, 1.25, .9))); c = m.mix(m.ma('MULTIPLY', vein, .7), c, (.130, .185, .070)); c = m.mix(m.ma('MULTIPLY', fine, .22), c, (.10, .16, .06)); c = m.mix(m.rng(m.ma('ADD', r, m.ma('MULTIPLY', m.nz(9, 4), .25)), 1.03, 1.16), c, (.17, .105, .025))
    m.col(c, .42); m.bump(m.ma('ADD', m.ma('MULTIPLY', vein, -1.), m.ma('MULTIPLY', m.nz(40, 3), .25)), .5, .006); t = m.N.new('ShaderNodeBsdfTranslucent'); m.L.new(m.mul(c, (1.5, 1.6, .7)), t.inputs[0]); mx = m.N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .30; out = next(n for n in m.N if n.type == 'OUTPUT_MATERIAL'); m.L.new(m.B.outputs[0], mx.inputs[1]); m.L.new(t.outputs[0], mx.inputs[2]); m.L.new(mx.outputs[0], out.inputs[0]); return m.m


def mat_petal():
    m = MB('LT_Petal'); r = m.at('rho'); c = m.mix(m.rng(r, .30, 1.0), (.62, .50, .46), (.62, .125, .205)); c = m.mix(m.rng(m.ma('ABSOLUTE', m.ma('SINE', m.ma('MULTIPLY', m.at('ang'), 30.))), .3, .0, 0, .35), c, m.mul(c, (.9, .55, .65))); m.col(c, .55); t = m.N.new('ShaderNodeBsdfTranslucent'); m.L.new(c, t.inputs[0]); mx = m.N.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .35; out = next(n for n in m.N if n.type == 'OUTPUT_MATERIAL'); m.L.new(m.B.outputs[0], mx.inputs[1]); m.L.new(t.outputs[0], mx.inputs[2]); m.L.new(mx.outputs[0], out.inputs[0]); return m.m


ML, MP = mat_leaf(), mat_petal(); MS = mat_plain('LT_Stem', (.050, .085, .022), (.11, .150, .045), 30, .6); MY = mat_plain('LT_Core', (.30, .24, .04), (.46, .36, .07), 40, .7); MG = mat_plain('LT_Pod', (.09, .13, .035), (.17, .21, .06), 20, .7)
W, W2 = mat_plain('BD_White', (.50, .49, .46), (.64, .63, .60), 26, .8, .5, .006), mat_plain('BD_Brown', (.085, .050, .026), (.22, .140, .075), 34, .8, .5, .006); HD_ = mat_plain('BD_Green', (.008, .035, .018), (.02, .085, .040), 30, .45); YL = mat_plain('BD_Bill', (.42, .22, .02), (.55, .32, .04), 9, .5); BKL = mat_plain('BD_Black', (.012, .012, .012), (.03, .03, .028), 9, .5)
STR = mat_plain('HK_Straw', (.13, .078, .024), (.23, .145, .050), 30, .85); BAM = mat_plain('HK_BambooDry', (.11, .072, .024), (.22, .15, .055), 12, .6); RB = mat_plain('SC_Cloth', (.018, .026, .042), (.070, .082, .100), 3.5, .97, .8, .006); RB.use_backface_culling = False; PT = mat_plain('SC_Patch', (.20, .060, .035), (.30, .095, .055), 5, .95, .4, .004); WD = mat_wood()


def proto(name, *mats): A = [Acc(name + '_' + m.name.split('_')[-1], m) for m in mats]; PR.append((name, A)); return A


def disc(A, c, r, rise, wave, seed, notch=False, tone=.5):
    n, k = 11, 56; V, ra, an_ = [], [], []
    for i in range(n):
        for j in range(k + 1):
            q, a = i / (n - 1), j / k * 2 * math.pi; e = 1 + .05 * math.sin(a * 5 + seed) + .06 * N1(math.cos(a) * 2 + seed, math.sin(a) * 2, 1); rr = r * q * e; z = rise * q ** 1.7 - .012 * math.exp(-(q / .12) ** 2) + wave * q ** 2.2 * (math.sin(a * 3 + seed) * .55 + .7 * N1(math.cos(a) * 1.6 + seed, math.sin(a) * 1.6, q * 2)); V.append((c[0] + rr * math.cos(a), c[1] + rr * math.sin(a), c[2] + z)); ra.append(q); an_.append(a)
    A.add(V, grid_f(n, k + 1), None, tone, rho=np.array(ra), ang=np.array(an_))


for k in range(4): L, = proto('LTpad%d' % k, ML); disc(L, (0, 0, .012), (.20, .27, .24, .31)[k], .006, .006, k * 3.1, tone=(.35, .7, .5, .9)[k])
for k in range(6):
    L, S = proto('LTleaf%d' % k, ML, MS); h = (.28, .45, .62, .78, .92, .55)[k]; lx, ly = Rn.uniform(-.10, .10), Rn.uniform(-.10, .10); r = (.30, .36, .33, .40, .34, .26)[k]; P = [V3(lx * t ** 1.6, ly * t ** 1.6, -.5 + (h + .5) * t) for t in np.linspace(0, 1, 9)]
    for a, b in zip(P[:-1], P[1:]): pole(S, a, b, .0085, .0075, 7, 0, .5, seg=9)
    sh = L.n; disc(L, (lx, ly, h), r, (.07, .11, .05, .13, .09, .16)[k], .055, k * 5.3 + 1, tone=(.3, .5, .65, .4, .8, .95)[k]); q = L.V[-1]; tx, ty = lx * 1.6, ly * 1.6; q[:, 2] -= (q[:, 0] - lx) * tx * 1.8 + (q[:, 1] - ly) * ty * 1.8
def petal(A, c, az, op, L, w, cup):
    f = V3(math.cos(az), math.sin(az), 0); s = V3(-f[1], f[0], 0); V, ra, an_ = [], [], []; n, k = 10, 9
    for i in range(n):
        t = i / (n - 1); an = op * (1 - .45 * t) if op > .9 else op * (.55 + .6 * t);
        if i == 0: p = c + f * .012; pz = p
        else: p = p + (f * math.sin(an) + Z * math.cos(an)) * L / (n - 1)
        ww = w * (math.sin(math.pi * min(1, t * .93 + .07)) ** .75) * (1 - .25 * t) + .003; nn = f * math.cos(an) - Z * math.sin(an)
        for j in range(k): q = j / (k - 1) * 2 - 1; V.append(p + s * q * ww - nn * (cup * (1 - q * q) * ww - cup * ww) ); ra.append(t); an_.append(q)
    A.add(V, grid_f(n, k), None, .5, rho=np.array(ra), ang=np.array(an_))
for k in range(3):
    P_, S, Y = proto('LTflower%d' % k, MP, MS, MY); h = (.72, .95, 1.08)[k]; c = V3(.05 * k - .04, .03, h); op = (1.25, .85, .62)[k]; z0 = V3(0, 0, -.5)
    for t in range(7): pole(S, z0 + (c - z0) * t / 7, z0 + (c - z0) * (t + 1) / 7, .0075, .007, 7, 0, .5, seg=9)
    for ring, (n, o_, L) in enumerate(((7, op, .125), (7, op * .78, .118), (5, op * .5, .095))):
        for j in range(n): petal(P_, c + Z * .004 * ring, j / n * 6.283 + ring * .45 + Rn.uniform(-.06, .06), o_ + Rn.uniform(-.08, .08), L * Rn.uniform(.94, 1.05), .040 - .005 * ring, .55)
    lathe(Y, c + Z * .008, [(0, 0), (.013, .004), (.022, .032), (.021, .038), (0, .040)], 14)
    for j in range(34): a = j * 2.4; r = .020; pole(Y, c + V3(math.cos(a) * r, math.sin(a) * r, .012), c + V3(math.cos(a) * .040, math.sin(a) * .040, .036 + .008 * (j % 3)), .0012, sides=4, wob=0, seg=9)
P_, S = proto('LTbud0', MP, MS); c = V3(0, 0, .82)
for t in range(6): pole(S, (0, 0, -.5 + 1.32 * t / 6), (0, 0, -.5 + 1.32 * (t + 1) / 6), .007, sides=7, wob=0, tone=.5, seg=9)
for j in range(7): petal(P_, c, j / 7 * 6.283, .20, .115, .036, .9)
G, S = proto('LTpod0', MG, MS); pole(S, (0, 0, -.5), (0, .02, .78), .007, sides=7, wob=.004); lathe(G, (0, .02, .775), [(0, 0), (.012, .004), (.030, .034), (.046, .058), (.047, .064), (.040, .062), (0, .060)], 22)
for a, r in [(0, 0)] + [(i / 6 * 6.28, .017) for i in range(6)] + [(i / 11 * 6.28 + .3, .033) for i in range(11)]: lathe(G, (r * math.cos(a), .02 + r * math.sin(a), .832), [(.006, 0), (.0062, .004), (.003, .007), (0, .0075)], 8, .05)
# ---- 小棧板 ----
A, = proto('PIER', WD)
for y in (-.1, 1.5, 3.0):
    for x in (-.62, .62): pole(A, (x, y, -1.5), (x + Rn.uniform(-.03, .03), y, .52 + Rn.uniform(0, .2) if y > 1 else .3), .062, .055, 11)
for x in (-.55, .55): beam(A, (x, -.6, .24), (x, 3.25, .24), .10, .12)
y = -.55
while y < 3.2: w = Rn.uniform(.15, .21); beam(A, (-.80 + Rn.uniform(-.05, .05), y + w / 2, .325), (.80 + Rn.uniform(-.05, .05), y + w / 2 + Rn.uniform(-.012, .012), .325), w * .95, .042, tone=Rn.uniform(.1, .95)); y += w + .008
# ---- 鴨子、白鷺：沿脊線放樣 ----
def loft(A, K, m=16, tone=None):
    """K＝[(中心xyz, 半寬, 半高)]，朝 +x"""
    V = []
    for i, (p, w, h) in enumerate(K):
        g = nrm(V3(*K[min(i + 1, len(K) - 1)][0]) - V3(*K[max(i - 1, 0)][0])); l = nrm(np.cross(Z if abs(g[2]) < .97 else V3(-1, 0, 0), g)); u = np.cross(g, l)
        for j in range(m + 1): a = j / m * 2 * math.pi; V.append(V3(*p) + l * math.cos(a) * w + u * math.sin(a) * h)
    A.add(V, grid_f(len(K), m + 1), None, tone)
def feather(A, p, d, L, w, up, tone=None): p, d = V3(*p), nrm(V3(*d)); s = nrm(np.cross(d, V3(*up))); A.add([p - s * w * .4, p + s * w * .4, p + d * L * .55 + s * w, p + d * L, p + d * L * .55 - s * w], [[0, 1, 2, 4], [4, 2, 3, -1]], None, tone)
def duck(name, body, head, male, neck=0., s=1.):
    B, H, Y, BK = proto(name, body, head, YL, BKL); x = .12 * neck
    loft(B, [((-.235 * s, 0, .085 * s), .004, .004), ((-.20 * s, 0, .075 * s), .035 * s, .018 * s), ((-.14 * s, 0, .045 * s), .075 * s, .055 * s), ((-.05 * s, 0, .025 * s), .096 * s, .085 * s), ((.05 * s, 0, .025 * s), .090 * s, .085 * s), ((.12 * s, 0, .045 * s), .062 * s, .070 * s), ((.15 * s, 0, .080 * s), .038 * s, .045 * s)], 18)
    N_ = [((.135 * s, 0, .070 * s), .040 * s, .046 * s), (((.150 + x * .3) * s, 0, .125 * s), .027 * s, .030 * s), (((.158 + x * .6) * s, 0, .175 * s), .023 * s, .026 * s), (((.170 + x) * s, 0, (.215 - .03 * neck) * s), .030 * s, .032 * s), (((.200 + x) * s, 0, (.225 - .04 * neck) * s), .027 * s, .027 * s), (((.222 + x) * s, 0, (.218 - .045 * neck) * s), .014 * s, .014 * s)]; loft(H, N_, 14); e = N_[-1][0]
    loft(Y, [((e[0] - .006, 0, e[2]), .012 * s, .010 * s), ((e[0] + .022 * s, 0, e[2] - .008 * s), .014 * s, .006 * s), ((e[0] + .045 * s, 0, e[2] - .012 * s), .013 * s, .004 * s), ((e[0] + .052 * s, 0, e[2] - .012 * s), .003, .002)], 10)
    for sg in (-1, 1):
        lathe(BK, V3(e[0] - .024 * s, sg * .0255 * s, e[2] + .008 * s), [(0, -.004), (.0045, 0), (0, .004)], 8)
        for k in range(9): feather(B, ((.07 - .022 * k) * s, sg * (.092 - .004 * abs(k - 3)) * s, (.070 + .004 * k) * s), (-1, -.10 * sg, .02 + .02 * k), .13 * s, .022 * s, (0, sg, .3), .15 + .09 * (k % 3))
    for k in range(-2, 3): feather(B, (-.19 * s, k * .012 * s, .080 * s), (-1, k * .16, .35), .085 * s, .014 * s, (0, 0, 1), .2)
    if male:
        P = [V3(-.20 * s, 0, .09 * s), V3(-.225 * s, 0, .115 * s), V3(-.215 * s, 0, .135 * s), V3(-.20 * s, 0, .130 * s)]; [pole(BK, a, b, .006 * s, .004 * s, 6, 0, seg=9) for a, b in zip(P[:-1], P[1:])]
duck('DKa', W2, HD_, True); duck('DKb', W2, W2, False, .5, .94); duck('DKc', W, W, False, 0., 1.08); duck('DKd', W2, W2, False, -.3, .55)
def egret(name, neck, s=1., step=0.):
    B, BK, Y = proto(name, W, BKL, YL); h = .40 * s
    loft(B, [((-.30 * s, 0, h + .02 * s), .006, .004), ((-.24 * s, 0, h + .035 * s), .032 * s, .018 * s), ((-.13 * s, 0, h + .075 * s), .058 * s, .050 * s), ((-.02 * s, 0, h + .105 * s), .064 * s, .070 * s), ((.07 * s, 0, h + .125 * s), .052 * s, .060 * s), ((.125 * s, 0, h + .150 * s), .030 * s, .036 * s)], 16)
    P = [V3(.11 * s, 0, h + .145 * s)] + [V3(x * s, 0, h + z * s) for x, z in neck]; Q = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for t in np.linspace(0, 1, 6, endpoint=False): Q.append(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    n = len(Q); loft(B, [(q, (.030 - .016 * min(1, i / n * 1.8)) * s + .001, (.034 - .019 * min(1, i / n * 1.8)) * s + .001) for i, q in enumerate(Q)], 12); hd = P[-1]; d = nrm(P[-1] - P[-2]); d = nrm(V3(max(d[0], .45), 0, min(d[2], -.05) if P[-1][2] < P[-2][2] else -.12)); loft(B, [(hd - d * .035 * s, .010 * s, .012 * s), (hd - d * .010 * s, .020 * s, .021 * s), (hd + d * .018 * s, .017 * s, .017 * s), (hd + d * .038 * s, .008 * s, .008 * s)], 12); loft(Y, [(hd + d * .034 * s, .0085 * s, .0085 * s), (hd + d * .08 * s, .005 * s, .005 * s), (hd + d * .135 * s, .001, .001)], 8)
    for sg in (-1, 1):
        lathe(BK, hd + d * .012 * s + V3(0, sg * .017 * s, .004 * s), [(0, -.003), (.0038 * s, 0), (0, .003)], 7); a = V3(-.03 * s, sg * .026 * s, h + .055 * s); k = V3((-.055 + sg * step * .5) * s, sg * .028 * s, h * .52); f = V3((-.02 + sg * step) * s, sg * .030 * s, .012); pole(BK, a, k, .0075 * s, .0055 * s, 8, 0); pole(BK, k, f, .0065 * s, .005 * s, 8, 0)
        for t in (-.45, 0, .45, 3.14): pole(BK, f, f + V3(math.cos(t), math.sin(t), -.06) * (.055 if t < 3 else .03) * s, .004 * s, .002 * s, 5, 0)
        for j in range(8): feather(B, ((.05 - .035 * j) * s, sg * (.060 - .003 * j) * s, h + (.135 - .012 * j) * s), (-1, -.08 * sg, -.24), .17 * s, .024 * s, (0, sg, .35), .3 + .08 * (j % 4))
    for j in range(5): feather(B, (-.08 * s, (j - 2) * .010 * s, h + .128 * s), (-1, (j - 2) * .06, -.36), .25 * s, .007 * s, (0, 0, 1), .8)
egret('EGa', [(.165, .22), (.150, .33), (.175, .44), (.205, .50)]); egret('EGb', [(.21, .20), (.225, .29), (.30, .27), (.36, .16)], .96, .08); egret('EGc', [(.150, .19), (.105, .27), (.140, .345), (.190, .355)], 1.04, .05)
# ---- 稻草人 ----
def scare(name, cloth, seed, lean):
    ST, B, C, P = proto(name, STR, BAM, cloth, PT); r = random.Random(seed); pole(B, (0, 0, -.3), (lean, 0, 1.86), .030, .026, 9, .012); pole(B, (-.78, .02, 1.36 + r.uniform(-.05, .05)), (.80, .02, 1.36 + r.uniform(-.05, .05)), .022, .019, 9, .012)
    def tuft(p, d, n, L, sp): p, d = V3(*p), nrm(V3(*d)); [pole(ST, p + V3(*(r.gauss(0, .018) for _ in range(3))), p + nrm(d + V3(*(r.gauss(0, sp) for _ in range(3)))) * L * r.uniform(.6, 1.15), .0042, .0018, 5, .008, seg=.12) for _ in range(n)]
    tuft((-.74, .02, 1.36), (-1, 0, -.25), 46, .26, .22); tuft((.76, .02, 1.36), (1, 0, -.25), 46, .26, .22); tuft((lean * .5, 0, .82), (0, 0, -1), 110, .52, .16)
    a, b = 44, 30; V = []       # 舊袍：一圈筒狀，肩、袖
    for i in range(b):
        t = i / (b - 1); z = 1.47 - .72 * t; w, d = .20 + .10 * t + .05 * math.sin(t * 3) - .055 * math.exp(-((t - .58) / .09) ** 2), .13 + .11 * t - .03 * math.exp(-((t - .58) / .09) ** 2)
        for j in range(a + 1): q = j / a * 2 * math.pi; f = 1 + .10 * t * math.sin(q * 7 + seed) + .06 * N1(math.cos(q) * 2 + seed, math.sin(q) * 2, t * 2); V.append((lean * z / 1.9 + w * f * math.cos(q), d * f * math.sin(q), z - (.03 * abs(math.sin(q * 5 + seed)) + .05 * max(0, N1(q * 2, seed, 3))) * (t > .97)))
    C.add(V, grid_f(b, a + 1)[:, ::-1], None, .5)
    for sg in (-1, 1):
        V = []
        for i in range(18):
            t = i / 17; x = sg * (.10 + .60 * t);
            for j in range(21): q = j / 20 * 2 * math.pi; rr = .085 + .035 * t; V.append((x, .02 + rr * math.cos(q) * (1 + .06 * math.sin(q * 3 + t * 9)), 1.375 + rr * math.sin(q) * 1.05 - (.10 + .10 * t) * max(0, -math.sin(q)) * (.4 + t) + .012 * math.sin(t * 13)))
        C.add(V, grid_f(18, 21) if sg < 0 else grid_f(18, 21)[:, ::-1], None, .55)
    for q in range(4): lathe(ST, (lean * .55, 0, 1.03 + .012 * q), [(.205, 0), (.222, .004), (.222, .013), (.205, .016)], 34, .25 + .1 * q, .03)       # 草繩腰帶
    lathe(C, (lean * .93, 0, 1.42), [(.10, .02), (.075, .06), (.05, .09)], 20, .3); lathe(ST, (lean, 0, 1.50), [(0, 0), (.06, .01), (.105, .07), (.115, .14), (.095, .21), (.05, .25), (0, .26)], 24, .7, .05); hx = lean * 1.02       # 頭、斗笠
    for j in range(9): t = j / 9; lathe(ST if j % 2 else B, (hx, 0, 1.70 + .02), [(.34 * (1 - t) + .005, .19 * t - .012), (.34 * (1 - t) - .035, .19 * t + .014), (.34 * (1 - t) - .045, .19 * t + .008)], 34, .3 + .06 * j, .02)
    lathe(ST, (hx, 0, 1.70), [(.338, 0), (.17, .10), (.02, .195), (0, .20)], 34, .45, .02)
scare('SCa', RB, 3, .07); scare('SCb', mat_plain('SC_Cloth2', (.050, .034, .018), (.125, .088, .050), 3.5, .97, .8, .006), 8, -.05)
c = bpy.data.collections.new('A2_LIFE'); bpy.context.scene.collection.children.link(c)
for n, A in PR:
    for a in A: a.obj(c, angle=50 if not n.startswith('LT') else None)
print('HK A2_LIFE', len(PR), 'protos', sum(a.n for _, A in PR for a in A), flush=True)
bpy.ops.wm.save_as_mainfile(filepath=AD + 'A2_LIFE.blend')
if 'shot' in sys.argv:       # 排成一排拍
    X = 0
    for n, A in PR:
        g = [o for o in c.objects if o.name.startswith(n + '_')]; w = max((max(v.co.x for v in o.data.vertices) for o in g), default=.3) - min((min(v.co.x for v in o.data.vertices) for o in g), default=-.3); row = 0 if n[:2] == 'LT' else 1 if n[:2] in ('DK', 'EG') else 2
        X = {0: 0, 1: 0, 2: 0} if X == 0 else X; X[row] += w / 2
        for o in g: o.location = (X[row], -row * 60, .5 if n[:2] == 'LT' else .1 if n[:2] in ('DK',) else 0)
        X[row] += w / 2 + .12
    hk.HD = AD; hk.studio([('life_lotus', (X[0] / 2, -5.2, 1.5), (X[0] / 2, 0, .85), 24, (1500, 560)), ('life_birds', (X[1] / 2, -62.6, .75), (X[1] / 2, -60, .33), 30, (1500, 620)), ('life_scare', (X[2] / 2 - .3, -125.6, 1.5), (X[2] / 2, -120, .95), 32, (1500, 760))])
