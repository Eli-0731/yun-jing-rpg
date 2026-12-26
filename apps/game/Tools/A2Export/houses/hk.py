# A2 房屋工具（12/26 重做）：真的一片片筒瓦、會剝落的灰泥、手工木料、石塊、陶罐、酒旗
import bpy, math, random, os, sys, numpy as np
from mathutils import Vector, Matrix, noise
HD = 'D:/chengtian/4-素材與快取/a2-plan/houses/'; sys.path.insert(0, HD)
from hk_mat import *
RG = np.random.default_rng(7); RR = random.Random(7)
def V3(*a): return np.array(a, float)
def nrm(v): return v / (np.linalg.norm(v) + 1e-12)
Z = V3(0, 0, 1)


class Acc:
    """同一種材質的面累積起來，最後變成一個物件"""
    def __init__(s, name, mat): s.name, s.mat = name, mat; s.V, s.F, s.U, s.T, s.E = [], [], [], [], {}; s.n = 0

    def add(s, V, F, U=None, tone=None, **ex):
        V = np.asarray(V, np.float32); F = np.asarray(F, np.int64)
        if F.shape[1] == 3: F = np.pad(F, ((0, 0), (0, 1)), constant_values=-1)
        s.F.append(np.where(F >= 0, F + s.n, -1)); s.V.append(V); s.U.append(np.zeros((len(V), 2), np.float32) if U is None else np.asarray(U, np.float32))
        tone = RG.uniform() if tone is None else tone; s.T.append(np.full(len(V), tone, np.float32) if np.isscalar(tone) else np.asarray(tone, np.float32))
        for k, v in ex.items(): s.E.setdefault(k, []).append((s.n, np.asarray(v, np.float32) * np.ones(len(V), np.float32)))
        s.n += len(V)

    def obj(s, col, angle=None):
        if not s.V: return None
        V, F, U, T = (np.concatenate(x) for x in (s.V, s.F, s.U, s.T)); tri = F[:, 3] < 0; cnt = np.where(tri, 3, 4); li = F.ravel()[F.ravel() >= 0]
        me = bpy.data.meshes.new(s.name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(len(li)); me.loops.foreach_set('vertex_index', li.astype(np.int32))
        me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(cnt)[:-1]].astype(np.int32)); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', U[li].ravel()); me.attributes.new('tone', 'FLOAT', 'POINT').data.foreach_set('value', T)
        for k, L in s.E.items():
            A = np.zeros(len(V), np.float32)
            for i, v in L: A[i:i + len(v)] = v
            me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', A)
        me.materials.append(s.mat)
        if angle: me.set_sharp_from_angle(angle=math.radians(angle))
        o = bpy.data.objects.new(s.name, me); col.objects.link(o); return o


def grid_f(a, b): i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing='ij'); k = (i * b + j).ravel(); return np.stack([k, k + b, k + b + 1, k + 1], 1)
def nf(P, f, seed=0., amp=1.): return np.array([noise.noise_vector(Vector(p) * f + Vector((seed, seed * 1.7, 3.1))) for p in P]) * amp


# ---------------- 木料 ----------------
def _caps(V, U, F, n, m, uo):
    for e in (0, n - 1):
        st = e * (m + 1); V.append(np.mean(V[st:st + m], axis=0)); U.append((uo[0] + .1, uo[1] + .1)); ci = len(V) - 1
        F = np.vstack([F, [[ci, st + j + (1 if e == 0 else 0), st + j + (0 if e == 0 else 1), -1] for j in range(m)]])
    return F


def beam(A, a, b, w, h, up=(0, 0, 1), wob=.006, ch=.012, tone=None, seg=.16):
    """方木：切角、微彎、手工刨痕。w 橫向、h 沿 up"""
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); t = (b - a) / L; up = np.array(up, float)
    if abs(t @ nrm(up)) > .95: up = V3(1, 0, 0) if abs(t[0]) < .9 else V3(0, 1, 0)
    s = nrm(np.cross(t, up)); u = np.cross(s, t); n = max(2, int(L / seg) + 1); c = min(ch, w * .3, h * .3); W, H = w / 2, h / 2
    prof = np.array([(-W + c, -H), (0, -H), (W - c, -H), (W, -H + c), (W, 0), (W, H - c), (W - c, H), (0, H), (-W + c, H), (-W, H - c), (-W, 0), (-W, -H + c)])
    m = len(prof); sd = RG.uniform(0, 99); V, U = [], []; per = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([prof, prof[:1]]), axis=0), axis=1))]; uo = RG.uniform(0, 5, 2)
    for i in range(n):
        x = i / (n - 1); k = math.sin(math.pi * x) * wob * 2.2; q1, q2 = noise.noise(Vector((x * L * .7, sd, 0))), noise.noise(Vector((x * L * .7, sd, 9))); c0 = a + t * L * x + (s * q1 + u * q2) * k
        for j in range(m + 1):
            p = prof[j % m]; q = c0 + s * p[0] + u * p[1]; q = q + (s * p[0] / W + u * p[1] / H) * wob * .8 * noise.noise(Vector((q[0] * 3.1 + sd, q[1] * 3.1, q[2] * 3.1))); V.append(q); U.append((per[j] + uo[0], x * L + uo[1]))
    F = _caps(V, U, grid_f(n, m + 1), n, m, uo); A.add(V, F, U, RG.uniform(.15, .85) if tone is None else tone)


def pole(A, a, b, r0, r1=None, sides=12, wob=.01, tone=None, seg=.18):
    a, b = np.array(a, float), np.array(b, float); r1 = r0 if r1 is None else r1; L = np.linalg.norm(b - a); t = (b - a) / L; s = nrm(np.cross(t, Z if abs(t[2]) < .9 else V3(1, 0, 0))); u = np.cross(s, t)
    n = max(2, int(L / seg) + 1); sd = RG.uniform(0, 99); V, U = [], []; uo = RG.uniform(0, 5, 2)
    for i in range(n):
        x = i / (n - 1); r = r0 + (r1 - r0) * x; c0 = a + t * L * x + s * wob * 3 * noise.noise(Vector((x * L * .8, sd, 0))) + u * wob * 3 * noise.noise(Vector((x * L * .8, sd, 7)))
        for j in range(sides + 1):
            an = j / sides * 2 * math.pi; rr = r * (1 + .10 * noise.noise(Vector((math.cos(an) * 1.2 + sd, math.sin(an) * 1.2, x * L * 2.2)))); V.append(c0 + (s * math.cos(an) + u * math.sin(an)) * rr); U.append((an * r + uo[0], x * L + uo[1]))
    F = _caps(V, U, grid_f(n, sides + 1), n, sides, uo); A.add(V, F, U, RG.uniform(.15, .85) if tone is None else tone)


def lathe(A, c, prof, sides=28, tone=None, wob=.012, tilt=None):
    sd = RG.uniform(0, 99); V, U = [], []; M = Matrix.Identity(3) if tilt is None else Matrix.Rotation(tilt[0], 3, Vector((math.cos(tilt[1]), math.sin(tilt[1]), 0)))
    for r, z in prof:
        for j in range(sides + 1):
            an = j / sides * 2 * math.pi; rr = r * (1 + wob * noise.noise(Vector((math.cos(an) + sd, math.sin(an), z * 3)))); p = M @ Vector((rr * math.cos(an), rr * math.sin(an), z)); V.append(np.array(c, float) + np.array(p)); U.append((an * .2, z))
    A.add(V, grid_f(len(prof), sides + 1)[:, ::-1], U, tone)


def stone(A, c, size, seed=None, rough=.10, rot=0., cut=.14):
    """石塊：圓角方塊加起伏"""
    n = 9; g = np.linspace(-1, 1, n); V, F = [], []; k = 0; sd = RG.uniform(0, 99) if seed is None else seed; cr, sr = math.cos(rot), math.sin(rot); lim = 1 - cut * 1.6; rd = cut * 1.6
    for ax in range(3):
        for sg in (-1, 1):
            a, b = np.meshgrid(g, g, indexing='ij'); P = np.zeros((n * n, 3)); P[:, ax] = sg; P[:, (ax + 1) % 3] = a.ravel(); P[:, (ax + 2) % 3] = b.ravel()
            q = np.maximum(np.abs(P) - lim, 0); ln = np.linalg.norm(q, axis=1, keepdims=True); P = np.where(ln > 0, np.sign(P) * (np.minimum(np.abs(P), lim) + q / np.maximum(ln, 1e-6) * np.minimum(ln, rd)), P)
            P = P + nf(P, 1.1, sd, rough) + nf(P, 3.4, sd + 5, rough * .35); P = P * np.array(size) / 2
            V.append(np.stack([P[:, 0] * cr - P[:, 1] * sr, P[:, 0] * sr + P[:, 1] * cr, P[:, 2]], 1) + np.array(c)); f = grid_f(n, n); F.append((f if sg > 0 else f[:, ::-1]) + k); k += n * n
    A.add(np.concatenate(V), np.concatenate(F))


# ---------------- 會剝落的灰泥牆 ----------------
def voro(u, v, s, seed):
    """抖動格子 Voronoi：每個點屬於哪塊碎片 → 碎片中心、亂數"""
    r = np.random.default_rng(seed); J = r.uniform(.08, .92, (256, 256, 2)); H = r.uniform(0, 1, (256, 256)); a, b = u / s, v / s; ia, ib = np.floor(a).astype(int), np.floor(b).astype(int)
    best = np.full(u.shape, 9.); C = np.zeros((*u.shape, 2)); h = np.zeros(u.shape)
    for da in (-1, 0, 1):
        for db in (-1, 0, 1):
            x, y = ia + da, ib + db; p = J[x & 255, y & 255]; cx, cy = x + p[..., 0], y + p[..., 1]; d = np.hypot(a - cx, b - cy); m = d < best
            best = np.where(m, d, best); C[m] = np.stack([cx, cy], -1)[m] * s; h = np.where(m, H[x & 255, y & 255], h)
    return C, h


def wall(A, o, ux, L, H, holes=(), seed=0, peel=.42, res=.0125, th=.022, low=.25):
    """o 左下角、ux 水平方向（牆面朝 ux×z）；holes=[(u0,u1,v0,v1)]；peel 剝落比例"""
    o = np.array(o, float); ux = nrm(np.array(ux, float)); nn = np.cross(ux, Z); nu, nv = int(L / res) + 1, int(H / res) + 1; u, v = np.meshgrid(np.linspace(0, L, nu), np.linspace(0, H, nv), indexing='ij')
    gu, gv = np.meshgrid(np.linspace(0, L, int(L / .07) + 2), np.linspace(0, H, int(H / .07) + 2), indexing='ij')
    fn = lambda f, z, oc: np.array([noise.fractal(Vector((x * f + seed * 3.3, y * f, z)), 1, 2, oc) for x, y in zip(gu.ravel(), gv.ravel())]).reshape(gu.shape)
    lo_, wa = fn(.95, 1., 3), fn(4.5, 5., 2)
    def itp(G, a, b):
        x = np.clip(a / L * (G.shape[0] - 1), 0, G.shape[0] - 1.001); y = np.clip(b / H * (G.shape[1] - 1), 0, G.shape[1] - 1.001); i, j = x.astype(int), y.astype(int); x, y = x - i, y - j
        return G[i, j] * (1 - x) * (1 - y) + G[i + 1, j] * x * (1 - y) + G[i, j + 1] * (1 - x) * y + G[i + 1, j + 1] * x * y
    w1, w2 = itp(wa, u, v) * .010, itp(wa, L - u, v) * .010
    def patch(s_, sdd):
        C, h = voro(u + w1 + 40, v + w2 + 40, s_, seed * 10 + sdd); cu, cv = np.clip(C[..., 0] - 40, 0, L), np.clip(C[..., 1] - 40, 0, H)
        return itp(lo_, cu, cv) * .62 + (h - .5) * 1.10 - low * np.exp(-cv / .55) - .10 * np.exp(-np.minimum(cu, L - cu) / .22)
    P1, P2, P3 = patch(.125, 1), patch(.066, 2), patch(.26, 3); M = ((P1 > np.quantile(P1, peel * .62)) & (P2 > np.quantile(P2, peel * .50)) & (P3 > np.quantile(P3, peel * .30))).astype(float); p = np.pad(M, 1, 'edge'); K = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] + 2 * M) / 6
    d = th * K + .010 * itp(lo_, u, v) + .005 * itp(wa, u, v); X = o + ux * u[..., None] + Z * v[..., None] + nn * d[..., None]; X[0] -= ux * d[0][:, None]; X[-1] += ux * d[-1][:, None]; F = grid_f(nu, nv); ok = np.ones(len(F), bool); uc, vc = u.ravel()[F].mean(1), v.ravel()[F].mean(1)
    for a, b, c, e in holes: ok &= ~((uc > a) & (uc < b) & (vc > c) & (vc < e))
    A.add(X.reshape(-1, 3), F[ok], np.stack([u.ravel(), v.ravel()], 1), .5, pl=K.ravel())


# ---------------- 筒瓦屋面 ----------------
def _tile(r0, r1, L, seg=8, th=.013, a0=0., a1=math.pi, lift=.012):       # 蓋瓦：半圓筒，下端露出厚度
    an = np.linspace(a0, a1, seg + 1); V = []
    for r, y, z in ((r0 - th, 0, lift), (r0, 0, lift), (r0, L * .12, lift * .9), (r1, L, 0)): V += [(-r * math.cos(t), y, r * math.sin(t) + z) for t in an]
    return np.array(V), grid_f(4, seg + 1)[:, ::-1]
def _pan(w, dep, L, seg=6, lift=.010):
    x = np.linspace(-1, 1, seg + 1); V = []
    for y, z in ((0, lift - .014), (0, lift), (L, 0)): V += [(q * w / 2, y, -dep * (1 - q * q) + z) for q in x]
    return np.array(V), grid_f(3, seg + 1)
CT, CF = _tile(.092, .080, .345, 9, .017, lift=.016); PT, PF = _pan(.275, .052, .345, lift=.013)
DT = np.array([(0, 0, 0)] + [(-.088 * math.cos(t), 0, .088 * math.sin(t)) for t in np.linspace(-.25, math.pi + .25, 15)]); DF = np.array([[0, i, i + 1, -1] for i in range(1, 15)])      # 瓦當


def roof_face(A, e0, e1, r0, r1, sag=.05, lift=.10, w=.300, ex=.265, moss=.5, B=None):
    """e0→e1 簷口（從外面看左→右），r0、r1 上端兩點（同一點＝三角面）。B＝屋面底下的木板"""
    e0, e1, r0, r1 = (np.array(p, float) for p in (e0, e1, r0, r1)); W = np.linalg.norm(e1 - e0); u = (e1 - e0) / W; m0 = r0 - e0; m0 = m0 - u * (m0 @ u); S = np.linalg.norm(m0); s = m0 / S; n = np.cross(u, s); al, ar = (r0 - e0) @ u, W - (r1 - e0) @ u
    off = lambda a, b: Z[None] * ((-sag * 4 * (b / S) * (1 - b / S) + lift * (np.abs(a / W - .5) * 2) ** 5 * np.maximum(0, 1 - b / S * 1.6)))[:, None]
    bmax = lambda a: S * min(1, a / al if al > 1e-6 else 1, (W - a) / ar if ar > 1e-6 else 1); k = max(1, int(W / w)); w = W / k; Q = {'c': ([], [], [], []), 'p': ([], [], [], [])}; cnt = {'c': 0, 'p': 0}
    def put(q, T, F, a, b, jit, tone, mo):
        r = RG.normal(0, 1, 5) * jit; x = T[:, 0] + T[:, 1] * r[0] * .035; z = T[:, 2] + T[:, 1] * r[1] * .02 + T[:, 0] * r[2] * .05; aa, bb = a + x + r[3] * .004, b + T[:, 1] + r[4] * .006
        V = e0 + u * aa[:, None] + s * bb[:, None] + n * z[:, None] + off(np.clip(aa, 0, W), np.clip(bb, 0, S)); F = np.pad(F, ((0, 0), (0, 4 - F.shape[1])), constant_values=-1)
        Q[q][0].append(V); Q[q][1].append(np.where(F >= 0, F + cnt[q], -1)); Q[q][2].append(np.full(len(V), np.clip(tone, 0, 1))); Q[q][3].append(np.full(len(V), mo)); cnt[q] += len(V)
    for i in range(k + 1):
        a = i * w; bm = bmax(min(max(a, .02), W - .02)); b = -.05; tc = RG.uniform(.2, .8); put('c', DT, DF, a, b - .004, .5, tc, .2)
        while b < bm - .05:
            if RG.uniform() > .012: put('c', CT, CF, a, b, 1., tc + RG.normal(0, .22), moss + .30 * RG.normal() + .25 * (1 - b / S))
            b += ex
        if i < k:
            a += w / 2; bm = bmax(a); b = -.07; tc = RG.uniform(.1, .6)
            while b < bm - .02: put('p', PT, PF, a, b, .6, tc + RG.normal(0, .15), moss + .35 + .3 * RG.normal()); b += ex
    for q in 'cp': A.add(np.concatenate(Q[q][0]), np.concatenate(Q[q][1]), None, np.concatenate(Q[q][2]), mo=np.concatenate(Q[q][3]))
    if B is not None:
        q = 12; g, uv = [], []
        for t in np.linspace(0, 1, 7):
            for x in np.linspace(0, 1, q): a = al * t + (W - (al + ar) * t) * x; g.append(e0 + u * a + s * S * t - n * .055 + off(np.array([a]), np.array([S * t]))[0]); uv.append((x * W, t * S))
        B.add(g, grid_f(7, q)[:, ::-1], uv, .2)
    return dict(e0=e0, u=u, s=s, n=n, S=S, W=W, off=off, al=al, ar=ar)


def ridge(A, a, b, r=.12, ex=.26, moss=.6, cap=True, M=None, sag=0., lift=0.):
    """脊：一節節大筒瓦，底下墊灰；a 是簷口那一頭。sag、lift 跟屋面同一組數字，脊才會貼著瓦"""
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); T, F = _tile(r, r * .90, .34, 11, .020, -.25, math.pi + .25, .018); tc = RG.uniform(.3, .7)
    path = lambda x: a + (b - a) * x + Z * (-sag * 4 * x * (1 - x) + lift * max(0., 1 - x * 1.6)); n = int(L / ex) + 1
    for i in range(n):
        x = i * ex / L; p, q = path(x), path(min(1.02, x + .05)); t = nrm(q - p); s = nrm(np.cross(t, Z)); up = np.cross(s, t); e = RG.normal(0, 1, 2) * .012
        A.add(p + s * (T[:, 0] + T[:, 1] * e[0])[:, None] + t * T[:, 1][:, None] + up * (T[:, 2] + T[:, 1] * e[1] + r * .30)[:, None], F, None, float(np.clip(tc + RG.normal(0, .2), 0, 1)), mo=moss + .3 * RG.normal())
        if M is not None:
            for sd in (-1, 1): g = p + s * sd * r * .62; M.add([g + up * r * .35, g + s * sd * r * .55 - up * r * .55, g + s * sd * r * .55 - up * r * .55 + t * (ex + .06), g + up * r * .35 + t * (ex + .06)], [[0, 1, 2, 3] if sd < 0 else [3, 2, 1, 0]], [(0, 0), (.1, 0), (.1, .3), (0, .3)], .4)
        if i == 0 and cap: D = DT * (r / .088) * 1.08; A.add(p - t * .012 + s * D[:, 0][:, None] + up * (D[:, 2] + r * .30 + .016)[:, None], DF, None, .6, mo=.2)


def rafters(A, rf, zdrop=.095, sp=.40, inn=1.2, w=.075, h=.095):
    """簷下椽子，頭露在簷口外"""
    n = max(1, int(rf['W'] / sp))
    for i in range(n + 1):
        a = min(max(rf['W'] * i / n, .10), rf['W'] - .10); b1 = min(inn, rf['S'] * min(1, a / rf['al'] if rf['al'] > 1e-6 else 1, (rf['W'] - a) / rf['ar'] if rf['ar'] > 1e-6 else 1))
        if b1 < .25: continue
        P = lambda b: rf['e0'] + rf['u'] * a + rf['s'] * b - rf['n'] * zdrop + rf['off'](np.array([a]), np.array([max(0., b)]))[0]
        beam(A, P(-.02), P(b1), w * RG.uniform(.9, 1.1), h, up=tuple(rf['n']), wob=.004, ch=.010, seg=.4)


# ---------------- 組件 ----------------
def window(W, D, c, ux, w, h, nx=4, ny=6, fr=.125, dep=.12, double=True):
    """木格窗：粗框＋雙扇格子，後面一片暗底"""
    c = np.array(c, float); ux = nrm(np.array(ux, float)); nn = np.cross(ux, Z); P = lambda u, v, d=0.: c + ux * u + Z * v + nn * d; o = .045
    for sg in (-1, 1): beam(W, P(sg * (w / 2 + fr / 2), -h / 2 - fr * .6, o), P(sg * (w / 2 + fr / 2), h / 2 + fr * .6, o), fr, dep, up=tuple(nn), wob=.004)
    beam(W, P(-w / 2 - fr * 1.45, h / 2 + fr / 2, o + .012), P(w / 2 + fr * 1.45, h / 2 + fr / 2, o + .012), dep + .02, fr * 1.05, wob=.004); beam(W, P(-w / 2 - fr * 1.3, -h / 2 - fr / 2, o + .015), P(w / 2 + fr * 1.3, -h / 2 - fr / 2, o + .015), dep + .04, fr * .95, wob=.004)
    N = nx * (2 if double else 1)
    if double: beam(W, P(0, -h / 2, .02), P(0, h / 2, .02), .075, .06, up=tuple(nn), wob=.002)
    for i in range(1, N):
        if double and i == nx: continue
        x = -w / 2 + w * i / N; beam(W, P(x, -h / 2, .008), P(x, h / 2, .008), .040, .034, up=tuple(nn), wob=.003, ch=.006)
    for j in range(1, ny + 1): y = -h / 2 + h * j / (ny + 1); beam(W, P(-w / 2, y, .020), P(w / 2, y, .020), .034, .040, wob=.003, ch=.006)
    b = -.16; D.add([P(-w / 2 - .05, -h / 2 - .05, b), P(w / 2 + .05, -h / 2 - .05, b), P(w / 2 + .05, h / 2 + .05, b), P(-w / 2 - .05, h / 2 + .05, b)], [[0, 1, 2, 3]], [(0, 0), (1, 0), (1, 1), (0, 1)])


JAR = [(0., 0), (.13, 0), (.185, .06), (.225, .17), (.232, .27), (.205, .37), (.150, .435), (.118, .455), (.128, .475), (.135, .490), (.120, .497), (.105, .480), (.10, .44)]
def jar(A, c, s=1., tall=1., tone=None, L=None):
    lathe(A, c, [(r * s, z * s * tall) for r, z in JAR], 26, tone)
    if L is not None: lathe(L, np.array(c, float) + Z * .47 * s * tall, [(.15 * s, -.05 * s), (.165 * s, -.03 * s), (.150 * s, .03 * s), (.09 * s, .085 * s), (0., .10 * s)], 22)


def bench(A, c, L, rot=0., h=.46, w=.32):
    c = np.array(c, float); u = V3(math.cos(rot), math.sin(rot), 0); v = V3(-u[1], u[0], 0); beam(A, c - u * L / 2 + Z * h, c + u * L / 2 + Z * h, w, .065, wob=.006)
    for e in (-1, 1):
        for sd in (-1, 1): beam(A, c + u * e * (L / 2 - .20) + v * sd * (w * .32) + Z * (h - .03), c + u * e * (L / 2 - .06) + v * sd * (w * .55), .070, .060, wob=.004)
        beam(A, c + u * e * (L / 2 - .15) - v * w * .42 + Z * h * .45, c + u * e * (L / 2 - .15) + v * w * .42 + Z * h * .45, .045, .05)


def basket(A, c, r=.24, h=.30, tone=.6):
    """編籃：上下交錯的篾"""
    n = 30; c = np.array(c, float)
    for j in range(int(h / .022)):
        z = j * .022; rr = r * (.80 + .30 * math.sin(math.pi * min(1, z / h * .85 + .12))); V = []
        for i in range(n * 2 + 1):
            an = i / (n * 2) * 2 * math.pi; q = rr + .006 * (1 if (i // 2 + j) % 2 else -1)
            for d, e in ((0, 0), (.007, .010), (0, .021)): V.append(c + V3(math.cos(an) * (q + d), math.sin(an) * (q + d), z + e))
        A.add(V, grid_f(n * 2 + 1, 3), None, float(np.clip(tone + RG.normal(0, .12), 0, 1)))
    lathe(A, c + Z * (h - .01), [(r * .98, 0), (r * 1.06, .012), (r * 1.02, .03), (r * .95, .02)], 30, .4)


def banner(A, top, ux, w, h, fold=.05, seed=1., wave=.8):
    top = np.array(top, float); ux = nrm(np.array(ux, float)); nn = np.cross(ux, Z); a, b = 40, 54; V, U = [], []
    for i in range(a):
        for j in range(b):
            x, y = i / (a - 1), j / (b - 1); d = fold * y ** .7 * (math.sin(x * 7.5 + y * 2.2 + seed) * .6 + .6 * noise.noise(Vector((x * 2.2 + seed, y * 2.4, 1)))) + .10 * wave * y * y
            V.append(top + ux * (x - .5) * w * (1 - .03 * y) + Z * (-y * h + .03 * h * (x - .5) ** 2 * y) + nn * d); U.append((x, 1 - y))
    A.add(V, grid_f(a, b), U, .5)


def finish(accs, name):
    c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    for a, ang in accs: a.obj(c, angle=ang)
    print('HK', name, {a.name: a.n for a, _ in accs}, flush=True); return c


def hip_roof(T, W, G, ex, ey, ez, rx, ry, rz, sag, lift, moss, inn, top=True, tr=.135, hr=.125):
    """四坡頂：簷口半寬 ex,ey、高 ez；脊半長 rx、高 rz"""
    C = [(-ex, -ey, ez), (ex, -ey, ez), (ex, ey, ez), (-ex, ey, ez)]; Q = [(-rx, -ry, rz), (rx, -ry, rz), (rx, ry, rz), (-rx, ry, rz)]
    for i in range(4): j = (i + 1) % 4; f = roof_face(T, C[i], C[j], Q[i], Q[j], sag, lift, moss=moss, B=W); rafters(W, f, inn=inn)
    for i in range(4): c, t = np.array(C[i], float), np.array(Q[i], float); d = nrm(t - c); ridge(T, c - d * .04 + Z * .045, t + Z * .05, hr, M=G, moss=moss, sag=sag, lift=lift)
    if top: ridge(T, (-rx - .17, 0, rz + .07), (rx + .17, 0, rz + .07), tr, M=G, moss=moss - .05)


def slate_face(A, e0, e1, r0, r1, sag=.04, lift=.05, w=.21, ex=.155, moss=.5, B=None):
    """石板瓦：一片片薄板錯縫疊，邊角缺損"""
    e0, e1, r0, r1 = (np.array(p, float) for p in (e0, e1, r0, r1)); W = np.linalg.norm(e1 - e0); u = (e1 - e0) / W; m0 = r0 - e0; m0 = m0 - u * (m0 @ u); S = np.linalg.norm(m0); s = m0 / S; n = np.cross(u, s); al, ar = (r0 - e0) @ u, W - (r1 - e0) @ u
    off = lambda a, b: Z[None] * ((-sag * 4 * (b / S) * (1 - b / S) + lift * (np.abs(a / W - .5) * 2) ** 5 * np.maximum(0, 1 - b / S * 1.6)))[:, None]
    F0 = np.array([[0, 1, 2, 3], [4, 7, 6, 5], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]])[:, ::-1]; b, r = -.06, 0
    while b < S - .03:
        t = max(0., b) / S; a, a1 = al * t - (.10 if r % 2 else 0), W - ar * t
        while a < a1 - .02:
            q = w * RG.uniform(.75, 1.3); x0, x1 = max(a, al * t - .02), min(a + q - .006, a1 + .02); a += q
            if x1 - x0 < .04: continue
            L, th, j = ex * 1.75, RG.uniform(.012, .022), RG.normal(0, 1, 6); y0 = b + j[0] * .010; c = [(x0, y0 + abs(j[1]) * .010), (x1, y0 + abs(j[2]) * .010), (x1 - .004, b + L), (x0 + .004, b + L)]; V = []
            for up in (th, 0.):
                for k, (x, y) in enumerate(c): g = (.030 if k < 2 else .002) + up + j[3] * .003 + (x - x0) * j[4] * .012; V.append(e0 + u * x + s * y + n * g + off(np.array([np.clip(x, 0, W)]), np.array([np.clip(y, 0, S)]))[0])
            A.add(V, F0, None, float(np.clip(.5 + .3 * j[5], 0, 1)), mo=moss + .30 * RG.normal() + .25 * (1 - b / S))
        b += ex; r += 1
    if B is not None:
        q = 12; g, uv = [], []
        for t in np.linspace(0, 1, 7):
            for x in np.linspace(0, 1, q): a = al * t + (W - (al + ar) * t) * x; g.append(e0 + u * a + s * S * t - n * .02 + off(np.array([a]), np.array([S * t]))[0]); uv.append((x * W, t * S))
        B.add(g, grid_f(7, q)[:, ::-1], uv, .2)
    return dict(e0=e0, u=u, s=s, n=n, S=S, W=W, off=off, al=al, ar=ar)


def course(A, a, b, z, h, d, out, lo=.42, hi=.86, rough=.085):
    """一排石塊，外側朝 (方向×z)"""
    a, b = V3(*a), V3(*b); L = np.linalg.norm(b - a); u = (b - a) / L; n = np.cross(np.append(u, 0), Z)[:2]; x = 0
    while x < L - .08: l = min(RG.uniform(lo, hi), L - x); l = L - x if L - x - l < .22 else l; p = a + u * (x + l / 2) + n * (out + RG.uniform(-.015, .015)); stone(A, (*p, z + RG.uniform(-.010, .010)), (l * .985, d, h), rot=math.atan2(u[1], u[0]) + RG.uniform(-.015, .015), rough=rough); x += l


def rect(hx, hy): return [((-hx, -hy), (hx, -hy)), ((hx, -hy), (hx, hy)), ((hx, hy), (-hx, hy)), ((-hx, hy), (-hx, -hy))]


def log(BK, EN, a, b, r):
    """柴：樹皮＋兩端年輪"""
    a, b = np.array(a, float), np.array(b, float); pole(BK, a, b, r, r * RG.uniform(.90, 1.), 14, .0); t = nrm(b - a); s = nrm(np.cross(t, Z)); u = np.cross(s, t); m = 16; ox, oy = RG.normal(0, .12, 2)
    for p, sg, r_ in ((a, -1, r), (b, 1, r)):
        V, q = [], []
        for k in range(5):
            f = k / 4
            for j in range(m + 1): an = j / m * 2 * math.pi; V.append(p + t * sg * .004 + (s * (math.cos(an) * f + ox * (1 - f)) + u * (math.sin(an) * f + oy * (1 - f))) * r_ * .97); q.append(f)
        F = grid_f(5, m + 1); EN.add(V, F if sg < 0 else F[:, ::-1], None, RG.uniform(), rr=np.array(q))


def studio(shots, az=-32., elev=27.):
    sc = bpy.context.scene; ns = {'__name__': 'look'}; exec(open(R0 + 'a2-plan/a2_look.py', encoding='utf-8').read(), ns); ns['look'](sc, az=az, elev=elev); bpy.ops.mesh.primitive_plane_add(size=300)
    g = MB('HK_G'); g.col(g.mix(g.nz(.6, 6), (.10, .13, .03), (.20, .16, .07)), .95); g.bump(g.nz(9, 6), .6, .05); bpy.context.object.data.materials.append(g.m)
    sc.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
    for d in pr.devices: d.use = d.type != 'CPU'
    sc.cycles.device = 'GPU'; sc.cycles.samples = 72; sc.cycles.use_denoising = True
    for n, loc, tgt, ln, res in shots:
        c = bpy.data.objects.new(n, bpy.data.cameras.new(n)); sc.collection.objects.link(c); c.location = loc; c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = ln
        sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = HD + n + '.png'; bpy.ops.render.render(write_still=True); print('HK SHOT', n, flush=True)
