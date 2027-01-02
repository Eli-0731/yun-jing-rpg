"""QN05d: the sacks. Reference: art/references/QN05d/sacks-r5-cand-1.png (jute sewn up the side, ears at the bottom corners, patched, black where it
stands; two open with the mouth rolled outwards, one tied, one lying).
The bags are sewn flat and filled: position based dynamics on the closed tube, the grain presses like a heavy liquid up to its level, the floor
and the cord hold it. numpy only, always the same result; kept in tooling/bake-cache/qn5."""
from math import sin, cos, pi, hypot, radians
import hashlib
import inspect
import random
import numpy as np
import qn5_kit as K
from qn5_kit import V, P, G
import qn5_mats as MM
from mathutils import noise, Matrix

ID = 'QN05d'
REF = 'art/references/QN05d/sacks-r5-cand-1.png'


def settle(X, du, dv, held, level, push=(0, 0, 1), steps=180, iters=22, weld=True, fill=90.0, bend=.10, squeeze=None, floor=0.0, limp=None, tag=''):
    """X (nu, nv, 3): a tube, closed in u. du, dv: the cloth's mesh size. Row 0 is the seam at the bottom: point i is sewn to its opposite."""
    key = hashlib.sha256(b''.join(np.ascontiguousarray(q).tobytes() for q in (X, held, np.array([du, dv, level, steps, iters, weld, fill, bend, floor, *push], float), np.zeros(1) if limp is None else limp)) + inspect.getsource(settle).encode() + tag.encode()).hexdigest()[:20]
    f = K.CACHE / f'sack-{key}.npy'
    if f.exists():
        return np.load(f)
    X = X.astype(np.float64).copy()
    nu, nv = X.shape[:2]
    w = np.where(held, 0.0, 1.0)[..., None]
    I, J = np.arange(nu), np.arange(nv)
    sets = []
    def add(i, j, di, dj, L, k):
        a, b = np.meshgrid(i, j, indexing='ij')
        a, b = a.ravel(), b.ravel()
        a2, b2 = (a + di) % nu, b + dj
        ok = (b2 >= 0) & (b2 < nv)
        a, b, a2, b2 = a[ok], b[ok], a2[ok], b2[ok]
        wa, wb = w[a, b], w[a2, b2]
        s = wa + wb
        g = s[:, 0] > 0
        sets.append((a[g] * nv + b[g], a2[g] * nv + b2[g], (wa / np.maximum(s, 1e-9))[g] * k, (wb / np.maximum(s, 1e-9))[g] * k, L))
    dg = hypot(du, dv)
    for p in (0, 1):
        add(I[p::2], J, 1, 0, du, 1.0)
        add(I, J[p::2], 0, 1, dv, 1.0)
        add(I[p::2], J, 1, 1, dg, .30)
        add(I[p::2], J, 1, -1, dg, .30)
    for p in (0, 1, 2, 3):
        q = I[(I % 4 == p) | (I % 4 == (p + 1) % 4)] if False else I[p::4]
        add(I[p::4], J, 2, 0, 2 * du, bend)
        add(I, J[p::4], 0, 2, 2 * dv, bend)
    dt = 1 / 60
    P_ = X.copy()
    op = (nu - I) % nu                                                                     # sewn to
    lim = np.ones((nu, nv, 1)) if limp is None else limp[..., None]
    for n in range(steps):
        ramp = min(1.0, .5 + n / (steps * .35))
        v = (X - P_) * (.94 if n < steps * .8 else .80)
        on = X[..., 2] < floor + .002
        v[on, :2] *= .35
        P_[...] = X
        N = np.cross(np.roll(X, -1, 0) - np.roll(X, 1, 0), np.gradient(X, axis=1) * 2) / (4 * du * dv)     # area weighted, outwards
        pr = np.clip(level - X[..., 2], 0, None)[..., None] * fill * ramp
        X += w * (v + (N * pr * lim + np.array([0, 0, -9.81]) * lim) * dt * dt)
        F_ = X.reshape(-1, 3)
        for _ in range(iters):
            for a, b, wa, wb, L0 in sets:
                d = F_[b] - F_[a]
                ln = np.sqrt((d * d).sum(-1, keepdims=True))
                d *= (ln - L0) / np.maximum(ln, 1e-9)
                F_[a] += wa * d
                F_[b] -= wb * d
            if weld:
                m = (X[:, 0] + X[op, 0]) / 2
                X[:, 0] = m
            lo = X[..., 2] < floor
            X[lo, 2] = floor
            if squeeze is not None:
                squeeze(X)
    print(f'SACK {nu}x{nv}: last step {np.abs(X - P_).max() * 1000:.2f} mm, round {np.linalg.norm(np.roll(X, -1, 0) - X, axis=-1).sum(0).max():.3f} of {nu * du:.3f} m, size', (X.reshape(-1, 3).max(0) - X.reshape(-1, 3).min(0)).round(3))
    K.CACHE.mkdir(parents=True, exist_ok=True)
    np.save(f, X)
    return X


def normals(X):
    n = np.cross(np.roll(X, -1, 0) - np.roll(X, 1, 0), np.gradient(X, axis=1))
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)


def crumple(X, seed, du, top=0.0, body=.0055, lumps=.006, j1=None, floor=True):
    """Folds the filling alone does not give: drawn down from the mouth or the neck (top: how deep, m), creases across the belly, dents of a hand."""
    nu, nv = X.shape[:2]
    j1 = nv if j1 is None else j1
    N = normals(X)
    d = np.zeros((nu, nv))
    sd = seed * 3.7
    rid = lambda v: 1 - abs(noise.noise(V(v))) * 2.6
    for i in range(nu):
        t = 2 * pi * i / nu
        cx, cy = cos(t) * nu * du / (2 * pi), sin(t) * nu * du / (2 * pi)                     # metres round the cloth
        for j in range(nv):
            h = j * du
            q = min(1.0, j / max(1, j1 - 1))
            f1 = rid((cx * 15 + .6 * noise.noise(V((h * 6, cx, sd))), cy * 15, sd + h * 2.2)) - .45
            f2 = rid((cx * 7 + h * 5, cy * 7 - h * 3, sd + 9 + h * 9)) - .45
            lp = noise.noise(V((cx * 5.5, cy * 5.5, sd + 20 + h * 5.5)))
            d[i, j] = top * f1 * q ** 2.2 + body * f2 * (.35 + .65 * min(1, 4 * q)) + lumps * lp
    fl = np.clip((X[..., 2] - .006) / .06, 0, 1) if floor else 1.0
    e = np.ones(nv); e[:2] = .0; e[max(0, j1 - 1):] = 0
    return X + N * (d * fl * e[None])[..., None]


def sheet(b, X, du, dv, v0=0.0, flip=False, tv=.5, inside=False, at=(0.0, 0.0), small=1.0, rub=None, seam=.12):
    """The tube as faces; GrainUV = the flat cloth, cut open at the seam (u = 0)."""
    nu, nv = X.shape[:2]
    s = int(seam * nu)
    K.grid(b, lambda i, j: V(X[(i + s) % nu, j]), nu, nv - 1, lambda i, j: ((i + s) * du, v0 + j * dv), lambda i, j: (at[0] + i * du, at[1] + v0 + j * dv), tv, flip=flip, close=True, small=small,
           wear=(lambda i, j: float(rub[(i + s) % nu, j])) if rub is not None else None, at=(lambda i, j: dict(moss=1.0)) if inside else None)


def hollow(X):
    """Where folds stick out: > 0 on a fold's back."""
    N = normals(X)
    L = (np.roll(X, 1, 0) + np.roll(X, -1, 0)) / 2 - X
    L[:, 1:-1] += (X[:, 2:] + X[:, :-2]) / 2 - X[:, 1:-1]
    return np.clip(-(L * N).sum(-1) / .0016, 0, 1)


def at_(X, a, h):
    """Point and normal on the tube at share a round and row h (fractions)."""
    nu, nv = X.shape[:2]
    i, j = (a % 1.0) * nu, min(max(h, 0), nv - 1.001)
    i0, j0 = int(i), int(j)
    f, g = i - i0, j - j0
    q = lambda Y: (Y[i0 % nu, j0] * (1 - f) + Y[(i0 + 1) % nu, j0] * f) * (1 - g) + (Y[i0 % nu, j0 + 1] * (1 - f) + Y[(i0 + 1) % nu, j0 + 1] * f) * g
    N = normals(X)
    return V(q(X)), V(q(N)).normalized()


def stitches(b, X, a, h0, h1, n, seed, r=.0016, span=.010, du=.01):
    """Coarse thread over the seam that runs up at share a."""
    rng = random.Random(seed)
    nu = X.shape[0]
    for k in range(n):
        h = h0 + (h1 - h0) * (k + .5) / n + rng.uniform(-.1, .1)
        s = span / (nu * du)
        pts = []
        for f, out in ((-1, -.0015), (-.5, .0022), (.5, .0022), (1, -.0015)):
            p, q = at_(X, a + f * s, h + f * .34 * rng.uniform(.8, 1.2))
            pts.append(p + q * out)
        K.rope(b, pts, r, 4, rng.uniform(.2, .8), k * .2)


def patch(b, t, X, a, h, wu, wh, seed, du, dv, turn=.05):
    """Another bit of cloth sewn on, following the sack; thread round it into t."""
    rng = random.Random(seed)
    nu = X.shape[0]
    n = 5
    def q(x, y):
        x, y = x * cos(turn) - y * sin(turn), x * sin(turn) + y * cos(turn)
        x += .0035 * noise.noise(V((x * 30, y * 30, seed))); y += .0035 * noise.noise(V((x * 30, y * 30, seed + 9)))
        return at_(X, a + x / (nu * du), h + y / dv)
    def pt(i, j):
        x, y = (i / n - .5) * wu, (j / n - .5) * wh
        p, m = q(x, y)
        e = i in (0, n) or j in (0, n)
        return p + m * (.0004 if e else .0040)
    K.grid(b, pt, n, n, lambda i, j: (seed + i / n * wu, seed + j / n * wh), lambda i, j: (i / n * wu + 3.0 + .3 * seed, j / n * wh), .5, at=lambda i, j: dict(edge=0.0))
    run = [(-1 + 2 * (k + .5) / 6, -1, 0, 1) for k in range(6)] + [(1, -1 + 2 * (k + .5) / 6, -1, 0) for k in range(6)] + [(1 - 2 * (k + .5) / 6, 1, 0, -1) for k in range(6)] + [(-1, 1 - 2 * (k + .5) / 6, 1, 0) for k in range(6)]
    for x, y, ix, iy in run:
        pts = []
        for f, o in ((-.006, -.001), (.001, .0042), (.006, .0060), (.011, .0025)):
            p, m = q(x * wu / 2 + ix * f + rng.uniform(-.002, .002) * abs(iy), y * wh / 2 + iy * f + rng.uniform(-.002, .002) * abs(ix))
            pts.append(p + m * o)
        K.rope(t, pts, .0014, 4, rng.uniform(.2, .8), rng.uniform(0, 3))


def start_tube(nu, nv, du, dv, top, ztop, half):
    """Flat at the bottom seam, round at the mouth: where the sewn bag stands before it is filled."""
    X = np.zeros((nu, nv, 3))
    th = 2 * pi * np.arange(nu) / nu
    W = nu * du / 2                                                                          # width of the flat bag
    flat = np.stack([(W / 2) * (1 - 2 * np.abs(((np.arange(nu) / nu) + .0) % 1.0 * 2 - 1)) * -1, np.zeros(nu)], -1)   # -W/2 .. W/2 and back
    for j in range(nv):
        k = min(1.0, j / (nv * .45))
        k = k * k * (3 - 2 * k)
        rnd = np.stack([top[0] * np.cos(th + pi), top[1] * np.sin(th + pi)], -1)
        xy = flat * (1 - k) + rnd * k
        xy[:, 1] += .004 * np.sin(th + pi) * (1 - k)
        X[:, j, :2] = xy
        X[:, j, 2] = .012 + (ztop - .012) * j / (nv - 1)
    return X


def open_sack(M, seed, W, H, mouth, level, collar, nu=96, patches=(), lean=(0, 0), res=1):
    """W: width of the flat bag, H: cloth from the bottom seam to where the mouth starts to roll out, mouth: (half width, half depth, height)."""
    du = 2 * W / nu
    nv = int(round(H / du)) + 1
    dv = H / (nv - 1)
    X = start_tube(nu, nv, du, dv, mouth, mouth[2], W / 2)
    X[:, :, 0] += lean[0] * np.linspace(0, 1, nv); X[:, :, 1] += lean[1] * np.linspace(0, 1, nv)
    th = 2 * pi * np.arange(nu) / nu + pi
    rim = np.array([1 + .05 * noise.noise(V((2.1 * cos(t), 2.1 * sin(t), seed))) * 2 for t in th])
    X[:, -1, 0] = lean[0] + mouth[0] * np.cos(th) * rim; X[:, -1, 1] = lean[1] + mouth[1] * np.sin(th) * rim
    X[:, -1, 2] = mouth[2] + np.array([.022 * noise.noise(V((1.7 * cos(t), 1.7 * sin(t), seed + 5))) for t in th])
    held = np.zeros((nu, nv), bool); held[:, -1] = True
    X = settle(X, du, dv, held, level, tag='open')
    X = crumple(X, seed, du, top=.016, body=.010, lumps=.010)
    c = b = K.buf()
    sheet(b, X, du, dv, rub=hollow(X))
    # the mouth rolled outwards: up over the grain, round, and down over the sack
    top = X[:, -1]
    cx = top.mean(0)
    rows = 11
    R = np.zeros((nu, rows + 1, 3))
    for i, t in enumerate(th):
        o = np.array([cos(t) / mouth[0], sin(t) / mouth[1], 0]); o /= np.linalg.norm(o)
        f = lambda s, k: noise.noise(V((s * cos(t), s * sin(t), seed * 1.7 + k)))
        up, rr = collar[0] * (1 + .35 * f(2.2, 1)), .019 * (1 + .45 * f(2.8, 2))
        dn = collar[1] * (1 + .30 * f(1.9, 3) + .12 * f(7, 4))
        fold = .0075 * f(5.5, 6)
        for j in range(rows + 1):
            s = j / rows
            if s < .25:
                q = s / .25; p = top[i] + np.array([0, 0, up * q]) - o * .006 * sin(pi * q)
            elif s < .60:
                q = (s - .25) / .35 * pi; p = top[i] + np.array([0, 0, up]) + o * rr * (1 - cos(q)) + np.array([0, 0, rr * .9 * sin(q)])
            else:
                q = (s - .60) / .40; p = top[i] + np.array([0, 0, up - dn * q]) + o * (2 * rr + .006 * sin(pi * q) + .010 * q * (1 + f(3.3, 8)))
            R[i, j] = p + o * fold * min(1, s * 3)
    Nn = normals(X)                                                                           # never into the sack below it
    for i in range(nu):
        for j in range(rows + 1):
            if j / rows >= .60:
                near = np.argmin(np.abs(X[i, :, 2] - R[i, j, 2]))
                o = np.array([cos(th[i]) / mouth[0], sin(th[i]) / mouth[1], 0]); o /= np.linalg.norm(o)
                d = (R[i, j] - X[i, near]) @ o
                if d < .006:
                    R[i, j] += o * (.006 - d)
    for _ in range(2):
        R[:, 4:] = (np.roll(R, 1, 0) + 2 * R + np.roll(R, -1, 0))[:, 4:] / 4
    cl = (collar[0] + .06 + collar[1]) / rows
    sheet(b, R, du, cl, v0=H, rub=hollow(R) * .9 + .1, flip=False)
    # the cloth's other side: inside the mouth, down below the grain, and under the turned-down edge
    hem = []
    for i in range(nu):
        o = np.array([cos(th[i]), sin(th[i]), 0])
        hem.append([R[i, -1], R[i, -1] - o * .0035 + [0, 0, .0005], R[i, -1] - o * .0045 + [0, 0, .016]])
    sheet(b, np.array(hem), du, .01, v0=H + cl * rows + .05, small=.6, rub=np.full((nu, 3), .9))
    inn = []
    for i in range(nu):
        o = np.array([cos(th[i]), sin(th[i]), 0])
        inn.append([top[i] - o * (.0035 + .012 * k) - [0, 0, .045 * k] + [0, 0, collar[0] * .25 * (1 - k)] for k in (0, 1)] )
    inn = np.array(inn)
    ins = np.stack([R[:, 3] * .0 + R[:, 3] - np.stack([np.cos(th), np.sin(th), 0 * th], -1) * .0005, R[:, 1] - np.stack([np.cos(th), np.sin(th), 0 * th], -1) * .0035, inn[:, 0], inn[:, 1]], 1)
    sheet(b, ins, du, .03, v0=H + cl * rows + .12, inside=True, small=.8)
    t = K.buf()
    stitches(t, X, .12, 2, nv - 3, int(H / .019), seed, du=du)
    for k, (a, h, wu, wh, tu) in enumerate(patches):
        patch(b, t, X, a, h * (nv - 1), wu, wh, seed + k + 1, du, dv, tu)
    return [b.obj(f'Sack{seed}', M['cloth'], 0), t.obj(f'Thread{seed}', M['thread'], 0)], X, top


def scoop(M, at, yaw, tilt, L=.150, W=.096, seed=5, roll=0.0):
    """A scoop cut from one piece: a round-backed trough, closed behind, with a turned handle."""
    b = K.buf()
    nu, nv, t = 8, 8, .006
    def q(i, j, off):
        s, a = j / nv, pi * (i / nu)
        wd = W / 2 * (1 - .12 * s - .30 * max(0, s - .72) / .28) - off
        dp = .040 * (1 + .10 * s) - off
        x = -L * (1 - s) + (off if s > .99 else 0) * -1
        return V((x, -wd * cos(a), -dp * sin(a) * (1 - .25 * max(0, .25 - s) / .25) + .0))
    uv = lambda o: (lambda i, j: (j / nv * L + o, i / nu * W * 1.3))
    bu = lambda o: (lambda i, j: (j / nv * L + o, i / nu * W * 1.3))
    wr = lambda i, j: .8 if j == 0 or i in (0, nu) else .3
    o_ = K.grid(b, lambda i, j: q(i, j, 0), nu, nv, uv(0), bu(0), .5, flip=True, wear=wr)
    i_ = K.grid(b, lambda i, j: q(i, j, t), nu, nv, uv(.4), bu(.4), .55, wear=wr)
    def strip(A, B, rev, w0):
        for k in range(len(A) - 1):
            f = (A[k], A[k + 1], B[k + 1], B[k])
            b.face(f[::-1] if rev else f, None, [(0, 0), (.1, 0), (.1, .1), (0, .1)], buv=[(.9 + w0, k * .01), (.9 + w0, k * .01 + .01), (.906 + w0, k * .01 + .01), (.906 + w0, k * .01)][::-1 if rev else 1], small=.8)
    strip([r[0] for r in o_], [r[0] for r in i_], False, 0)
    strip([r[0] for r in o_[:1]] and o_[0], i_[0], True, .02)
    strip(o_[-1], i_[-1], False, .04)
    for A, fl, o2 in ((o_, True, 0.0), (i_, False, .1)):                                      # the closed back
        r = [b.vert(b.v[x[-1]], .45) for x in A]
        f = r if fl else r[::-1]
        b.face(f, [(b.v[i][1], b.v[i][2]) for i in f], [(b.v[i][1] / .1, b.v[i][2] / .1) for i in f], smooth=False, buv=[(1.0 + o2 + b.v[i][1], b.v[i][2] + .2) for i in f])
    a = K.done(b, 'Scoop', M['box'], 40)
    h = K.timber('ScoopHandle', M['box'], [(-.010, 0, -.0125), (.050, 0, -.008), (.115, 0, .004), (.140, 0, .008)], .025, .023, ch=.007, seg=.03, seed=seed, tv=.5, rough=.0006, corner=2, wear=lambda p: .9)
    R = Matrix.Translation(V(at)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(tilt, 4, 'Y') @ Matrix.Rotation(roll, 4, 'X')
    for o in (a, h):
        o.data.transform(R)
    return [a, h]


def mats():
    return dict(cloth=MM.sackcloth('Sacking'), thread=G.cord('SackThread', base=(.215, .150, .085), r=.0015, pitch=.012, strands=2, dirt=.7), cord=G.cord('SackCord', base=(.330, .225, .100), r=.0042, pitch=.026),
                box=MM.wood('Scoop', base=(.155, .100, .060), foot=None, grime=.5, weather=.05, along=.7, across=.4, checks=.3))


def sacks(kinds=('soy', 'red'), sd=(4, 9), at=((-.235, .030), (.235, -.060)), names=('黃豆', '紅豆')):
    """Two open sacks that lean on each other, the lower one with the scoop in it."""
    M = mats()
    a, Xa, ta = open_sack(M, sd[0], .56, .610, (.160, .145, .425), .355, (.030, .085), patches=((.37, .66, .105, .100, .07),), lean=(.010, .012))
    b, Xb, tb = open_sack(M, sd[1], .47, .400, (.146, .128, .265), .205, (.034, .070), patches=((.36, .66, .095, .085, -.06),), nu=88, lean=(-.012, .0))
    da, db = V((*at[0], 0)), V((*at[1], 0))
    sb = scoop(M, (.070, .030, .352), .55, -.40, seed=7)
    for o in a:
        o.data.transform(Matrix.Translation(da))
    for o in b + sb:
        o.data.transform(Matrix.Translation(db))
    hp = []
    for X, t, d, kind, slot, sd, dome, lv in ((Xa, ta, da, kinds[0], 0, 1, .030, .436), (Xb, tb, db, kinds[1], 1, 2, .024, .276)):
        pl = [(t[i][0] * .985 + d.x, t[i][1] * .985 + d.y) for i in range(0, len(t), 4)]
        c = V((sum(p[0] for p in pl) / len(pl), sum(p[1] for p in pl) / len(pl)))
        rm = max(hypot(p[0] - c.x, p[1] - c.y) for p in pl)
        def hf(x, y, c=c, rm=rm, dome=dome, lv=lv, sd=sd):
            r = hypot(x - c.x, y - c.y) / rm
            z = lv + dome * (1 - r * r) + .006 * noise.noise(V((x * 13, y * 13, sd))) + .003 * noise.noise(V((x * 40, y * 40, sd)))
            if sd == 2:
                z += .012 * max(0, 1 - hypot(x - d_s.x, y - d_s.y) / .07)
            return z
        d_s = db + V((.02, -.01, 0))
        rng = random.Random(sd)
        places = []
        for _ in range(70):
            an, r = rng.uniform(0, 2 * pi), rm * .86 * rng.uniform(0, 1) ** .5
            x, y = c.x + r * cos(an) * .94, c.y + r * sin(an) * .88
            places.append((x, y, hf(x, y) + .0022))
        hp.append((pl, hf, kind, slot, places, sd))

    def level(k):
        o = []
        for pl, hf, kind, slot, places, sd in hp:
            o.append(K.heap(f'{kind}{k}', kind, slot, 2, pl, hf, (7, 4, 2)[k], px=1280))
            if k < 2:
                o.append(K.loose(f'{kind}L{k}', kind, slot, places[::(1, 2)[k]], px=1280, seed=sd, rows=(3, 1)[k], seg=(7, 5)[k]))
        return o
    return dict(name_zh='開口麻袋（%s、%s）' % names, note='兩個麻袋的形狀是裝滿豆子壓出來的：底角撐出兩隻耳朵、袋口往外捲。側邊粗線縫合，各補過一塊布。豆子自己排的，同一種大小一致。',
                origin='兩袋中間的地面，z=0；正面 -Y', reference=REF, groups={'Cloth': a + b, 'Wood': sb}, atlas={'Cloth': 1024, 'Wood': 512}, tiled={'Grain': dict(level=level, px=1280, slots=list(kinds))},
                sharpen={'Cloth': .5}, sharpen_normal={'Cloth': .3}, ao_floor={'Cloth': .2}, boxes=[((x - .25, y - .25, 0), (x + .25, y + .23, h)) for (x, y), h in zip(at, (.46, .31))],
                close=[((-.15, -.95, .95), (-.22, -.05, .38)), ((.45, -.75, .80), (.22, -.08, .24)), ((-.45, -.85, .35), (-.2, -.1, .20))])


def gathered(nu, nv, du, dv, jn, rn, folds, seed, ztop, W):
    """A full sack tied at row jn: flat seam below, round, drawn into folds at the neck, the rest stands up as a ruffle."""
    th = 2 * pi * np.arange(nu) / nu + pi
    X = start_tube(nu, nv, du, dv, (W / pi * .92, W / pi * .80), .1, W / 2)
    wv = np.sin(folds * th + 1.3 * np.sin(2 * th + seed) + .8 * np.sin(3 * th))
    w2 = np.sin((folds - 4) * th + 1.5 * np.sin(2 * th + seed) + .9 * np.sin(3 * th)); w2 = np.sign(w2) * np.abs(w2) ** .75 * (1 + .35 * np.sin(2 * th + 2.1 * seed))
    for j in range(nv):
        s = j / jn
        if j <= jn:
            k = max(0.0, (s - .55) / .45); k = k * k * (3 - 2 * k)
            r0, am = None, rn * .60 * k
            r = np.hypot(X[:, j, 0], X[:, j, 1])
            r = r * (1 - k) + rn * k + wv * am
            z = .012 + (ztop - .012) * (s if s < .55 else .55 + .45 * ((s - .55) / .45) ** .9)
        else:
            q = (j - jn) / (nv - 1 - jn)
            r = rn * (1 + .25 * sin(pi * min(1, q * 1.6))) + .062 * q ** 1.25 * (1 + .30 * np.cos(th - 4.4)) + wv * rn * .60 * (1 - q) ** 1.5 + w2 * (rn * .5 + .004) * min(1, 1.6 * q) + .007 * q * np.sin(4 * th + seed)
            z = ztop + (nv - 1 - jn) * dv * (q * .84 - .30 * q ** 3 * (1 + .5 * np.cos(th - 4.4))) + .010 * q * np.sin(3 * th + 2 * seed)
        if j <= jn and s < .5:
            X[:, j, 2] = z
            continue
        X[:, j, 0], X[:, j, 1] = r * np.cos(th), r * np.sin(th)
        X[:, j, 2] = z
    held = np.zeros((nu, nv), bool); held[:, jn:] = True
    return X, held


def tied(M, seed, W, H, rn, ztop, level, tail, nu=96, folds=11, lying=False, patches=(), swing=(0, 0)):
    du = 2 * W / nu
    jn = int(round(H / du)); nt = int(round(tail / du)); nv = jn + nt + 1
    dv = du
    X, held = gathered(nu, nv, du, dv, jn, rn, folds, seed, ztop, W)
    if lying:
        body = jn * dv
        X[:, :jn, 2] = X[:, :jn, 2] * (body / ztop); X[:, jn:, 2] += body - ztop
        X = X[:, :, (2, 0, 1)].copy()
        X[..., 2] = np.maximum(X[..., 2] + .085, .004)
        held[:] = False
        off = X[:, jn:] - X[:, jn:jn + 1].mean(0, keepdims=True)
        def neck(Y):                                                                          # keeps its shape, goes where the bag draws it
            c = Y[:, jn].mean(0); c[1] *= .9; c[2] = .078
            Y[:, jn:] = c + off
        X = settle(X, du, dv, held, level, bend=.12, fill=420.0, squeeze=neck, tag=f'lying{seed}')
        X[:, jn + 1:, 2] = np.maximum(X[:, jn + 1:, 2], .003)
    else:
        X[..., 0] += swing[0] * np.clip(np.arange(nv) / jn, 0, None)[None] ** 2; X[..., 1] += swing[1] * np.clip(np.arange(nv) / jn, 0, None)[None] ** 2
        X = settle(X, du, dv, held, level, bend=.12, tag='tied')
    X = crumple(X, seed, du, top=.020, body=.011, lumps=.009, j1=jn)
    b, t = K.buf(), K.buf()
    sheet(b, X, du, dv, rub=hollow(X))
    N = normals(X)
    sheet(b, (X[:, jn + 1:] - N[:, jn + 1:] * .0022)[:, ::-1], du, dv, v0=H + tail + .04, inside=True, small=.8, rub=np.full((nu, nt), .2))
    lip = np.stack([X[:, -1], X[:, -1] - N[:, -1] * .0022], 1)
    sheet(b, lip, du, .004, v0=H + tail * 2 + .08, rub=np.ones((nu, 2)))
    stitches(t, X, .12, 2, jn - 8, int(H / .021), seed, du=du)
    for k, (a, h, wu, wh, tu) in enumerate(patches):
        patch(b, t, X, a, h * jn, wu, wh, seed + k + 1, du, dv, tu)
    c = V(X[:, jn].mean(0)); ax = (V(X[:, min(nv - 1, jn + 3)].mean(0)) - V(X[:, jn - 3].mean(0))).normalized()
    s = ax.cross(V((.1, .9, .2))).normalized(); w = ax.cross(s)
    R_ = float(np.linalg.norm(X[:, jn] - np.array(c), axis=-1).max())
    cd = K.buf()
    n = 62
    pts = [c + ax * (.0085 * 2.6 * (k / n - .5)) + (s * cos(2 * pi * 2.6 * k / n) + w * sin(2 * pi * 2.6 * k / n)) * (R_ + .0030 + .0012 * sin(k)) for k in range(n + 1)]
    K.rope(cd, pts, .0052, 6, .5)
    o = (V((0, -1, 0)) if not lying else V((0, -.75, .65))); o = (o - ax * o.dot(ax)).normalized()
    p = c + o * (R_ + .010)
    import gd30
    gd30.knot(cd, p, o, seed, .012)
    for q in range(3):                                                                       # the cord's ends, frayed
        f = V((.35 * (q - 1) + .2, 0, 0))
        L = .085 + .02 * q
        g = [p, p + o * .014 + f * .03, p + o * .020 + f * .10 - V((0, 0, L * .45)), p + o * .012 + f * .16 - V((0, 0, L if not lying else min(L, p.z - .006)))]
        K.rope(cd, P.smooth_line([V(x) for x in g], 4), lambda t_: .0040 * (1 - .45 * t_), 5, .5, q * .3)
    return [b.obj(f'Tied{seed}', M['cloth'], 0), t.obj(f'TiedThread{seed}', M['thread'], 0), K.P.outward(cd.obj(f'TiedCord{seed}', M['cord'], 0))], X


def sacks_tied():
    M = mats()
    a, _ = tied(M, 14, .50, .68, .034, .535, .455, .130, patches=((.37, .60, .105, .100, .05),), swing=(.02, .01))
    b, _ = tied(M, 23, .46, .60, .032, .500, .235, .120, lying=True, folds=10, patches=((.66, .42, .095, .090, .1),))
    for o in a:
        o.data.transform(Matrix.Translation(V((-.23, .10, 0))))
    for o in b:
        o.data.transform(Matrix.Translation(V((-.13, -.27, 0))) @ Matrix.Rotation(.12, 4, 'Z'))
    return dict(name_zh='綁口麻袋（一立一倒）', note='一袋站著、一袋倒在前面，口用草繩紮緊，束口的皺褶是布真的收攏出來的。',
                origin='兩袋中間的地面，z=0；正面 -Y', reference=REF, groups={'Cloth': a + b}, atlas={'Cloth': 1024}, sharpen={'Cloth': .5}, sharpen_normal={'Cloth': .3}, ao_floor={'Cloth': .2},
                boxes=[((-.46, -.08, 0), (.02, .30, .60)), ((-.14, -.50, 0), (.48, -.06, .24))], close=[((.15, -1.15, .95), (-.22, .08, .45)), ((.55, -.95, .55), (.15, -.25, .10))])


ITEMS = {'Sacks': sacks, 'Sacks_B': lambda: sacks(('mung', 'rice'), (12, 17), ((.225, .045), (-.240, -.050)), ('綠豆', '米')), 'SacksTied': sacks_tied}
