"""clay_sdf.py：灰陶構件的雕刻工具。形體用 numpy 距離場疊出來（負＝裡面），OpenVDB 取面當高模，再減面成低模，細節（法線、顏色、粗糙、遮蔽）從高模烘到低模。"""
import bpy, bmesh, math, os, random
import numpy as np
import openvdb as vdb
import qy_common as Q
from qy_common import K
F = np.float32; PI = math.pi


def sm(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def smin(a, b, k):
    if k <= 0: return np.minimum(a, b)
    h = np.clip(1 - np.abs(a - b) / k, 0, None); return np.minimum(a, b) - h * h * k * .25
def smax(a, b, k): return -smin(-a, -b, k)


def cr(P_, n=8, closed=False):
    """Catmull-Rom 平滑曲線；點可以帶任意多欄（座標、寬度…）。"""
    P_ = np.asarray(P_, float); m = len(P_); g = lambda i: P_[i % m] if closed else P_[min(max(i, 0), m - 1)]; o = []
    for i in range(m if closed else m - 1):
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for j in range(n): t = j / n; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed: o.append(P_[-1])
    return np.array(o)


def spiral(cx, cz, r0, r1, a0, a1, n=44): t = np.linspace(0, 1, n); a = np.radians(a0 + (a1 - a0) * t); r = r0 + (r1 - r0) * t; return np.stack([cx + r * np.cos(a), cz + r * np.sin(a)], 1)


def line2(U, W, P_, w=None):
    """點到折線的距離；w＝每個節點的寬，回傳最近處的寬。"""
    best = np.full(np.broadcast(U, W).shape, 9., F); wb = np.zeros_like(best); w = np.full(len(P_), 1.) if w is None else np.broadcast_to(w, len(P_))
    for i in range(len(P_) - 1):
        a, b = P_[i][:2], P_[i + 1][:2]; e = b - a; L2 = max(float(e @ e), 1e-12); t = np.clip(((U - a[0]) * e[0] + (W - a[1]) * e[1]) / L2, 0, 1); d = np.hypot(U - a[0] - t * e[0], W - a[1] - t * e[1]); k = d < best; best = np.where(k, d, best); wb = np.where(k, w[i] + (w[i + 1] - w[i]) * t, wb)
    return best.astype(F), wb.astype(F)


def poly2(U, W, P_):
    """封閉多邊形的有號距離。"""
    P_ = np.asarray(P_, float); Pc = np.vstack([P_, P_[:1]]); d, _ = line2(U, W, Pc); ins = np.zeros(d.shape, bool)
    for a, b in zip(Pc, Pc[1:]):
        if a[1] == b[1]: continue
        ins ^= ((a[1] > W) != (b[1] > W)) & (U < (b[0] - a[0]) * (W - a[1]) / (b[1] - a[1]) + a[0])
    return np.where(ins, -d, d).astype(F)


class Face:
    """一個面上的浮雕高度圖（公尺）。"""
    def __init__(s, u, v): s.u, s.v = u, v; s.H = np.zeros((len(u), len(v)), F); s.U, s.V = u[:, None], v[None, :]
    def _w(s, P_, m): P_ = np.asarray(P_); i0, i1 = np.searchsorted(s.u, (P_[:, 0].min() - m, P_[:, 0].max() + m)); j0, j1 = np.searchsorted(s.v, (P_[:, 1].min() - m, P_[:, 1].max() + m)); return (slice(i0, i1), slice(j0, j1)), s.U[i0:i1], s.V[:, j0:j1]
    def put(s, sl, h, op):
        A = s.H[sl]; s.H[sl] = np.maximum(A, h) if op == 'max' else A + h if op == 'add' else A - h
    def bead(s, P_, w, h, op='max', p=.5, n=6, base=0., flat=0.):
        """一條泥條：w 寬（可每點不同）、h 高；p 越小越飽滿；op＝max 疊、add 加、cut 刻溝。"""
        P_ = np.asarray(P_, float); w = np.broadcast_to(np.asarray(w, float), len(P_)) if np.ndim(w) == 0 or len(np.atleast_1d(w)) == len(P_) else np.interp(np.linspace(0, 1, len(P_)), np.linspace(0, 1, len(w)), w)
        C = cr(np.column_stack([P_[:, :2], w]), n) if n > 1 else np.column_stack([P_[:, :2], w]); sl, U, W = s._w(C, float(w.max()) + .004)
        if U.size == 0 or W.size == 0: return
        d, wb = line2(U, W, C, C[:, 2]); q = np.clip((d / np.maximum(wb / 2, 1e-5) - flat) / (1 - flat), 0, 1); b = (1 - q * q) ** p * (np.clip(wb / float(w.max()), .25, 1) ** .6); s.put(sl, b * h + base * (b > 0), op)
    def plate(s, P_, h, e=.003, dome=.0, op='max', closed_n=0, base=0.):
        """一塊浮起來的板：邊緣 e 寬的圓肩，中間再鼓 dome。"""
        P_ = cr(P_, closed_n, True) if closed_n else np.asarray(P_, float); sl, U, W = s._w(P_, .004)
        if U.size == 0 or W.size == 0: return
        d = poly2(U, W, P_); m = max(1e-4, float(-d.min())); s.put(sl, (h * np.sqrt(np.clip(1 - (1 - np.clip(-d / e, 0, 1)) ** 2, 0, 1)) + dome * np.sqrt(np.clip(-d / m, 0, 1)) + base) * (d < 0), op); return d


class Vol:
    """一塊距離場。四周多留 9 mm：青苔最多往外長 6 mm，留不夠會被切出破洞。"""
    def __init__(s, lo, hi, h):
        s.h = h; p = max(5, math.ceil(.0088 / h)); s.lo = np.array(lo, float) - p * h; s.n = [int(math.ceil((hi[i] - lo[i]) / h)) + 2 * p + 1 for i in range(3)]; s.x, s.y, s.z = [(s.lo[i] + h * np.arange(s.n[i])).astype(F) for i in range(3)]; s.d = np.full(s.n, .4, F)
    def win(s, lo, hi, m=0.): o = [] ; [o.append(slice(*np.searchsorted(a, (lo[i] - m, hi[i] + m)))) for i, a in enumerate((s.x, s.y, s.z))]; return tuple(o)
    def op(s, fn, lo=None, hi=None, k=0., cut=False):
        sl = s.win(lo, hi, k + 4 * s.h) if lo is not None else tuple(slice(0, q) for q in s.n)
        if any(q.stop <= q.start for q in sl): return
        b = np.asarray(fn(s.x[sl[0]][:, None, None], s.y[sl[1]][None, :, None], s.z[sl[2]][None, None, :]), F); a = s.d[sl]; s.d[sl] = smax(a, -b, k) if cut else smin(a, b, k)
    def ext(s, fn, lo, hi, k=.003, ku=0.):
        """XZ 平面的形狀往 y 兩邊擠出：fn(U, Z) 回傳（平面距離, 半厚度）；lo、hi＝(x, z) 範圍。"""
        sl = s.win((lo[0], s.y[0], lo[1]), (hi[0], s.y[-1] + 1, hi[1]), 4 * s.h); sl = (sl[0], slice(None), sl[2])
        if sl[0].stop <= sl[0].start or sl[2].stop <= sl[2].start: return
        q, T = fn(s.x[sl[0]][:, None], s.z[sl[2]][None, :]); s.d[sl] = smin(s.d[sl], smax(np.asarray(q, F)[:, None, :], np.abs(s.y)[None, :, None] - (np.zeros_like(q) + T).astype(F)[:, None, :], k), ku)
    def ell(s, c, r, k=0., cut=False, R=None, ex=2.):
        """橢球（可旋轉 R、可方一點 ex）。"""
        c, r = np.array(c, float), np.array(r, float); m = float(r.max()) if R is not None else r
        def f(X, Y, Z):
            p = [X - c[0], Y - c[1], Z - c[2]]
            if R is not None: p = [R[i][0] * p[0] + R[i][1] * p[1] + R[i][2] * p[2] for i in range(3)]
            q = sum(np.abs(p[i] / r[i]) ** ex for i in range(3)) ** (1 / ex); g = np.sqrt(sum((p[i] / r[i] ** 2) ** 2 for i in range(3))) + 1e-6; q2 = np.sqrt(sum((p[i] / r[i]) ** 2 for i in range(3))) + 1e-6
            return (q - 1) * np.minimum(q2 / g, float(r.max()))
        s.op(f, c - m, c + m, k, cut)
    def tube(s, P_, r, k=0., cut=False, n=6, sq=1.):
        """沿空間曲線的泥條，半徑可漸變。"""
        P_ = np.asarray(P_, float)
        if len(P_) < 2: print('TUBE 沒貼到表面', len(P_), flush=True); return
        r = np.interp(np.linspace(0, 1, len(P_)), np.linspace(0, 1, len(np.atleast_1d(r))), np.atleast_1d(r)); C = cr(np.column_stack([P_, r]), n) if n > 1 else np.column_stack([P_, r])
        def f(X, Y, Z):
            b = np.full(np.broadcast(X, Y, Z).shape, 9., F)
            for A, B in zip(C, C[1:]): e = B[:3] - A[:3]; t = np.clip(((X - A[0]) * e[0] + (Y - A[1]) * e[1] + (Z - A[2]) * e[2]) / max(float(e @ e), 1e-12), 0, 1); b = np.minimum(b, np.sqrt((X - A[0] - t * e[0]) ** 2 + (Y - A[1] - t * e[1]) ** 2 + (Z - A[2] - t * e[2]) ** 2) - (A[3] + (B[3] - A[3]) * t))
            return b
        m = float(C[:, 3].max()); s.op(f, C[:, :3].min(0) - m, C[:, :3].max(0) + m, k, cut)
    def leaf(s, p, f, nrm, L, W, th, lift, k=0., crease=.0011, tip=.8, base=None, off=0., tilt=0.):
        """一片羽毛：根貼著身體、尖翹起來，中間一條羽軸。base＝身體的距離場，給了就順著身體的弧度彎。"""
        p, f, nrm = (np.asarray(q, float) for q in (p, f, nrm)); f = f - nrm * (f @ nrm); f /= np.linalg.norm(f) + 1e-9; w = np.cross(nrm, f); c = p + f * L * .5; m = L * .62 + W
        def g(X, Y, Z):
            a, b_, q = [(X - p[0]) * v[0] + (Y - p[1]) * v[1] + (Z - p[2]) * v[2] for v in (f, w, nrm)]; t = np.clip(a / L, 0, 1); hw = W * np.sqrt(np.clip(np.sin(PI * np.clip(.16 + .84 * t, 0, 1) ** tip), 0, 1)) * .5; u = np.abs(b_) / np.maximum(hw, 1e-4)
            if base is not None: q = np.where(np.abs(q) < .024, base[s.win(c - m, c + m, k + 4 * s.h)] - off, 9.)
            barb = .00035 * np.sin((np.abs(b_) * 1.0 - a * .8) * 2600) * (u > .25)                # 斜斜的羽枝
            pl = smax(np.abs(b_) - hw, np.abs(a - L / 2) - L / 2, .001) * .8
            if base is not None:                                                               # 底下填實到身體裡，只留上面的羽片形狀；tilt＝像疊瓦一樣斜著疊
                tp = lift * t ** 1.3 - .10 * W * np.clip(u, 0, 1.2) ** 2 - tilt * b_ + th * (.60 + .40 * np.clip(1 - u, 0, 1)) + crease * np.exp(-(b_ / .0010) ** 2) + barb; return smax(pl, np.maximum(q - tp, -(q + off + .004)), .0006)
            return smax(pl, np.abs(q - lift * t ** 1.3 + (.22 if base is None else .10) * W * np.clip(u, 0, 1.2) ** 2) - th * (.60 + .40 * np.clip(1 - u, 0, 1)) - crease * np.exp(-(b_ / .0010) ** 2) - barb, .0006)
        s.op(g, c - m, c + m, k)
    def side(s, P_, sg, inset=0.):
        """側視圖上的點（y, z）投到 x＝sg 那一側的表面。"""
        o = []
        for q in P_:
            j, k = (int(np.clip(round((q[i] - s.lo[i + 1]) / s.h), 0, s.n[i + 1] - 1)) for i in (0, 1)); ins = np.nonzero(s.d[:, j, k] < 0)[0]
            if len(ins): o.append((s.x[ins[-1] if sg > 0 else ins[0]] - sg * inset, q[0], q[1], *q[2:]))
        return np.array(o)
    def end(s, P_, sg, inset=0.):
        """端面圖上的點（y, z）投到朝 sg·x 的表面。"""
        o = []
        for q in P_:
            j, k = (int(np.clip(round((q[i] - s.lo[i + 1]) / s.h), 0, s.n[i + 1] - 1)) for i in (0, 1)); ins = np.nonzero(s.d[:, j, k] < 0)[0]
            if len(ins): o.append((s.x[ins[-1] if sg > 0 else ins[0]] - sg * inset, q[0], q[1], *q[2:]))
        return np.array(o)
    def rear(s, P_, inset=0.):
        """背視圖上的點（x, z）投到朝 +y 的表面。"""
        o = []
        for q in P_:
            i, k = int(round((q[0] - s.lo[0]) / s.h)), int(round((q[1] - s.lo[2]) / s.h)); ins = np.nonzero(s.d[i, :, k] < 0)[0]
            if len(ins): o.append((q[0], s.y[ins[-1]] - inset, q[1], *q[2:]))
        return np.array(o)
    def front(s, P_, inset=0.):
        """正視圖上的點（x, z）投到朝 −y 的表面。"""
        o = []
        for q in P_:
            i, k = int(round((q[0] - s.lo[0]) / s.h)), int(round((q[1] - s.lo[2]) / s.h)); ins = np.nonzero(s.d[i, :, k] < 0)[0]
            if len(ins): o.append((q[0], s.y[ins[0]] + inset, q[1], *q[2:]))
        return np.array(o)


def _up(a, n, c, ax):
    x = np.arange(n) / c; i = np.floor(x).astype(int); f = (x - i).astype(F); f = f * f * (3 - 2 * f); sh = [1] * a.ndim; sh[ax] = n; f = f.reshape(sh); return np.take(a, i, ax) * (1 - f) + np.take(a, i + 1, ax) * f


def vnoise(n, h, cell, seed, oct=3, g=.5):
    """整塊距離場大小的雜訊，0…1，平均 .5。"""
    r = np.random.default_rng(seed); o = 0.; A = 0.
    for q in range(oct):
        c = max(1., cell / 2 ** q / h); a = r.random([int(m / c) + 3 for m in n]).astype(F)
        for ax in (1, 0, 2): a = _up(a, n[ax], c, ax)
        o = o + a * g ** q; A += g ** q
    return o / A


def blur(d, r, it=2):
    for _ in range(it):
        for ax in range(3):
            p = np.pad(d, [(r + 1, r) if i == ax else (0, 0) for i in range(3)], mode='edge'); c = np.cumsum(p, ax, dtype=np.float64); n = d.shape[ax]; d = ((np.take(c, np.arange(2 * r + 1, n + 2 * r + 1), ax) - np.take(c, np.arange(0, n), ax)) / (2 * r + 1)).astype(F)
    return d


def finish(v, name, mat, seed=1, moss=1., chip=1., top=None, rnd=1, lump=1., keep=None, chk=None, fresh=None):
    """收尾：稜角磨圓、崩口、手捏的起伏、青苔堆厚，再取面；凹凸、青苔、崩口存成頂點屬性給材質用。keep＝青苔遮罩、chk＝崩口遮罩（函數）、fresh＝斷口遮罩（函數，存進 ch）。"""
    d, h, n = v.d, v.h, v.n; d = np.clip(d, -.05, .05)
    if rnd: d = d * .4 + blur(d, rnd, 1) * .6
    m = max(2, round(.0045 / h)); cv = blur(d, m) - d; N1 = vnoise(n, h, .034, seed, 4, .55); near = np.abs(d) < .012
    ins = np.nonzero(d < 0); bb = [(a.min(), a.max()) for a in ins]; q = [np.minimum(np.abs(np.arange(n[i]) - bb[i][0]), np.abs(np.arange(n[i]) - bb[i][1])).reshape([-1 if j == i else 1 for j in range(3)]) * h for i in range(3)]      # 只崩外框的稜：離外框兩個方向都近的地方
    ed = np.maximum(np.minimum(q[0], q[1]), np.minimum(np.maximum(q[0], q[1]), q[2])); ed = 1 - sm(ed, .010, .030)
    if chk is not None: ed = ed * np.asarray(chk(v.x[:, None, None], v.y[None, :, None], v.z[None, None, :]), F)
    if chip > 0:                                                                            # 崩口：把稜角整塊削掉（大範圍抹平後的面），斷面再帶一點碎
        bd = blur(d, max(2, round(.0065 * chip / h)), 2); cut = np.clip(bd - d + .0022 * (vnoise(n, h, .012, seed + 1, 3) - .5), 0, .03) * sm(N1, .52, .56) * ed * (bd > d); d1 = d + cut * 1.35; ch = sm(cut, .0005, .0014) * near; d = d1
    else: ch = np.zeros_like(d)
    if fresh is not None: ch = np.maximum(ch, np.asarray(fresh(v.x[:, None, None], v.y[None, :, None], v.z[None, None, :]), F) * near)
    d = d + lump * (.0020 * (vnoise(n, h, .040, seed + 2, 2) - .5) + .0008 * (vnoise(n, h, .010, seed + 3, 2) - .5))
    gz = np.gradient(blur(d, max(1, round(.0035 / h)), 1), h, axis=2); gn = np.sqrt(np.gradient(d, h, axis=0) ** 2 + np.gradient(d, h, axis=1) ** 2 + gz ** 2) + 1e-6; up = gz / gn; N2 = vnoise(n, h, .060, seed + 4, 4, .58)
    mo = sm(up, .35, .85) * sm(N2 + .10 * (moss - 1) + .10 * (vnoise(n, h, .012, seed + 7, 3, .6) - .5), .44, .60) * near
    if keep is not None: mo = mo * np.asarray(keep(v.x[:, None, None], v.y[None, :, None], v.z[None, None, :]), F)
    if fresh is not None: mo = mo * (1 - .92 * ch)
    mo = np.clip(mo, 0, 1).astype(F)
    if moss > 0: d = d - mo * (.0008 + .0052 * vnoise(n, h, .0062, seed + 5, 2, .6) ** 1.4)
    cv = blur(d, m) - d; cb = blur(d, max(3, round(.012 / h))) - d
    g = vdb.FloatGrid(.05); g.copyFromArray(d); p, q = g.convertToQuads(0.)
    def samp(a):
        i = np.floor(p).astype(int); f = (p - i).astype(F); i = np.minimum(i, np.array(n) - 2); o = 0.
        for a0 in (0, 1):
            for a1 in (0, 1):
                for a2 in (0, 1): o = o + a[i[:, 0] + a0, i[:, 1] + a1, i[:, 2] + a2] * (f[:, 0] if a0 else 1 - f[:, 0]) * (f[:, 1] if a1 else 1 - f[:, 1]) * (f[:, 2] if a2 else 1 - f[:, 2])
        return o.astype(F)
    me = bpy.data.meshes.new(name); co = (p * h + v.lo).astype(F); me.vertices.add(len(co)); me.vertices.foreach_set('co', co.ravel()); me.loops.add(q.size); me.loops.foreach_set('vertex_index', q.astype(np.int32).ravel()); me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', np.arange(0, q.size, 4, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(q), bool)); me.update(calc_edges=True)
    for k, a in (('cv', cv), ('cb', cb), ('mo', mo), ('ch', ch.astype(F))): me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', samp(a))
    b = bmesh.new(); b.from_mesh(me); vol = b.calc_volume(signed=True)
    if vol < 0: [f.normal_flip() for f in b.faces]
    seen, isl = set(), []                                                                # 雕刻時掉出來的小碎塊丟掉
    b.verts.ensure_lookup_table()
    for v0 in b.verts:
        if v0.index in seen: continue
        st, c = [v0], []; seen.add(v0.index)
        while st:
            w = st.pop(); c.append(w)
            for e in w.link_edges:
                u = e.other_vert(w)
                if u.index not in seen: seen.add(u.index); st.append(u)
        isl.append(c)
    isl.sort(key=len); dead = [w for c in isl[:-1] if len(c) < len(isl[-1]) * .02 for w in c]; bmesh.ops.delete(b, geom=dead, context='VERTS'); b.to_mesh(me); b.free(); me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); print('SCULPT', name, 'grid', n, 'faces', len(me.polygons), 'islands', len(isl), flush=True); return o


def _at(N, n): a = N.new('ShaderNodeAttribute'); a.attribute_name = n; return a.outputs['Fac']


def unfold(me, T, rounds=14):
    """減面會留下翻折過去的三角形（背面朝外，畫面上是黑三角）：先試轉邊，不行就把頂點往鄰居中間挪再貼回表面。每一步都要讓周圍的翻折變少才留下。回傳修前、修後的數量。"""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); A0 = 1e-9
    def q_(f): return f.normal.dot(T.find_nearest(f.calc_center_median())[1]) if f.calc_area() > A0 else .05
    def cost(F_): return sum(max(0., .05 - q_(f)) for f in F_)
    def ring(vs): return {f for v in vs for f in v.link_faces}
    first = None
    for r in range(rounds):
        bm.normal_update(); bad = [f for f in bm.faces if q_(f) < .05 - 1e-6]; first = len(bad) if first is None else first
        if not bad: break
        for f in bad:
            if not f.is_valid or q_(f) >= .05 - 1e-6: continue
            for e in sorted(f.edges, key=lambda e: -e.calc_length()):
                if len(e.link_faces) != 2: continue
                a, b = [next(v for v in g.verts if v not in e.verts) for g in e.link_faces]
                if a is b or bm.edges.get((a, b)): continue                                # 對面兩點已經連著：硬轉會疊出兩條一樣的邊
                w0 = cost(e.link_faces); n = bmesh.utils.edge_rotate(e, True)
                if n is None: continue
                [g.normal_update() for g in n.link_faces]
                if cost(n.link_faces) < w0 - .02: break
                m = bmesh.utils.edge_rotate(n, False); [g.normal_update() for g in m.link_faces] if m else None; break
            if not f.is_valid or q_(f) >= .05 - 1e-6: continue
            for v in list(f.verts):
                L = [e.other_vert(v).co for e in v.link_edges]; c = sum(L[1:], L[0].copy()) / len(L); old = v.co.copy(); w0 = cost(v.link_faces)
                for k in (.35, .7, 1.):
                    q = T.find_nearest(old.lerp(c, k))[0]
                    if (q - old).length > .004: break
                    v.co = q; [g.normal_update() for g in v.link_faces]
                    if cost(v.link_faces) < w0 - .01: break
                    v.co = old; [g.normal_update() for g in v.link_faces]
    bm.normal_update(); left = sum(1 for f in bm.faces if q_(f) < .05 - 1e-6); bm.to_mesh(me); bm.free(); me.update(); return first, left


def low(hi, n, name, sm=4):
    """高模減到約 n 個三角面。"""
    o = hi.copy(); o.data = hi.data.copy(); o.name = name; bpy.context.scene.collection.objects.link(o)
    for k in [a.name for a in o.data.attributes if a.domain == 'POINT' and a.data_type == 'FLOAT']: o.data.attributes.remove(o.data.attributes[k])
    sm_ = o.modifiers.new('s', 'SMOOTH'); sm_.factor = .5; sm_.iterations = sm; Q.sel([o]); bpy.ops.object.modifier_apply(modifier='s')      # 先抹掉砂粒、青苔毛邊，面才會用在輪廓上
    from mathutils.bvhtree import BVHTree; dg = bpy.context.evaluated_depsgraph_get(); T = BVHTree.FromObject(o, dg)
    md = o.modifiers.new('d', 'DECIMATE'); md.ratio = min(1., n / max(1, len(o.data.polygons) * 2)); md.use_collapse_triangulate = True; Q.sel([o]); bpy.ops.object.modifier_apply(modifier='d'); k = 0
    for q in o.data.vertices:                                                             # 減面偶爾會把點推出表面變成尖刺：離表面超過 0.6 mm 的吸回去
        p, _, _, d = T.find_nearest(q.co)
        if d is not None and d > .0006: q.co = p; k += 1
    o.data.update(); print('SNAP', name, k, '翻折', *unfold(o.data, T), flush=True); return o


def shrink_floor(lo, k=.12):
    """貼地、朝正下方的面看不到：UV 縮小，貼圖留給看得到的地方。編輯模式裡呼叫。"""
    b = bmesh.from_edit_mesh(lo.data); u = b.loops.layers.uv.active; z0 = min(v.co.z for v in b.verts); F_ = [f for f in b.faces if f.normal.z < -.95 and max(v.co.z for v in f.verts) < z0 + .004]
    if not F_: return
    c = sum((l[u].uv for f in F_ for l in f.loops), F_[0].loops[0][u].uv * 0) / sum(len(f.loops) for f in F_); S_ = set(F_); edge = {v for f in F_ for v in f.verts if any(g not in S_ for g in v.link_faces)}
    for f in F_:
        for l in f.loops: l[u].uv = c + (l[u].uv - c) * k
    bmesh.update_edit_mesh(lo.data); print('FLOOR UV', len(F_), flush=True)


def fill_empty(base):
    """貼圖上沒有用到的地方本來是黑的：遠景模型減面後跨過接縫的三角形、縮小好幾級的貼圖都會沾到，變成黑點、黑邊。用旁邊的顏色一層一層補滿；法線補成平的，前後翻掉的翻回朝外。"""
    import OpenImageIO as oi
    from OpenImageIO import ImageBuf, ROI
    rd = lambda f: ImageBuf(f).get_pixels(oi.FLOAT).astype(F); al = rd(base + '_Albedo.png'); k = al[..., :3].max(2) > .002; orm = rd(base + '_ORM.png'); k &= orm[..., 1] > .002
    def pull(a, k):
        W, C = [k.astype(F)], [a * k[..., None]]
        while C[-1].shape[0] > 2: g = lambda x: x.reshape(x.shape[0] // 2, 2, x.shape[1] // 2, 2, -1).sum((1, 3)); c, w = g(C[-1]), g(W[-1])[..., 0]; q = np.minimum(w, 1); C.append(c / np.maximum(w, 1e-6)[..., None] * q[..., None]); W.append(q)
        o = C[-1] / np.maximum(W[-1], 1e-6)[..., None]
        for c, w in zip(C[-2::-1], W[-2::-1]): o = c + np.repeat(np.repeat(o, 2, 0), 2, 1) * (1 - w)[..., None]
        return o
    for suf in ('Albedo', 'Normal', 'ORM'):
        f = f'{base}_{suf}.png'; b = ImageBuf(f); a = b.get_pixels(oi.FLOAT).astype(F); n = a.shape[2]
        if suf == 'Normal':                                                              # 射線偶爾從背面打到：左右、上下的值都對，只有前後翻了；Unity 只存兩軸看不出來，Blender 會露出黑點
            v = a[..., :3] * 2 - 1; flip = int(((v[..., 2] < 0) & k).sum()); v[..., 2] = np.maximum(np.abs(v[..., 2]), .12); a[..., :3] = v / np.maximum(np.linalg.norm(v, axis=2, keepdims=True), 1e-6) * .5 + .5; print('NORMAL 翻回', flip, flush=True)
        o = pull(a, k) if suf != 'Normal' else np.where(k[..., None], a, np.array((.5, .5, 1., 1.), F)[:n]); q = ImageBuf(oi.ImageSpec(a.shape[1], a.shape[0], n, oi.FLOAT)); q.set_pixels(ROI(), np.ascontiguousarray(np.clip(o, 0, 1).astype(F))); q.set_write_format(oi.UINT8); q.write(f)
        if suf == 'ORM': m = np.zeros((*o.shape[:2], 4), F); m[..., 1] = o[..., 0]; m[..., 3] = 1 - o[..., 1]
    sp = oi.ImageSpec(m.shape[1], m.shape[0], 4, oi.FLOAT); sp['oiio:UnassociatedAlpha'] = 1; q = ImageBuf(sp); q.set_pixels(ROI(), np.ascontiguousarray(np.clip(m, 0, 1))); q.set_write_format(oi.UINT8); q.write(base + '_MaskURP.png')              # A 是光滑度、不是透明度：不能讓存檔程式先乘再除，精度會掉光；直接從 ORM 重組
    print('FILL', os.path.basename(base), '用到', round(float(k.mean()), 3), flush=True)


def bake_hi(hi, lo, base, size, ext=.004, samples=8, unwrap=None, pre=None, sets=None, ao_sets=False, pack=None):
    """高模 → 低模：Albedo、Normal、ORM、MaskURP。hi 可以給好幾個物件。unwrap＝自己攤平的函數（編輯模式裡呼叫），不給就自動攤。pre(種類)＝每張烘之前先做的事（例如把零件拉開）。
    sets＝[(高模物件, 低模零件編號 cid, 往外多遠開始打)…]：顏色、法線、粗糙度一組一組烘，相鄰的零件不會互相沾到（第三項可省）；接觸陰影還是全部擺在一起烘。ao_sets＝接觸陰影也照 sets 的距離分組打（擺在一起，只是每組從多遠開始打不一樣）。pack＝排貼圖的方法（零件上百個時，預設的精細排法要排十幾分鐘）。"""
    import time
    T0 = time.time(); his = list(hi) if isinstance(hi, (list, tuple)) else [hi]
    Q.gpu(); sc = bpy.context.scene; lo.data.materials.clear(); m = bpy.data.materials.new('bk'); m.use_nodes = True; lo.data.materials.append(m); t = m.node_tree.nodes.new('ShaderNodeTexImage'); m.node_tree.nodes.active = t
    if not lo.data.uv_layers: lo.data.uv_layers.new(name='UVMap')
    Q.sel([lo]); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); unwrap(lo) if unwrap else bpy.ops.uv.smart_project(angle_limit=math.radians(72), island_margin=.002, area_weight=.7, scale_to_bounds=False); shrink_floor(lo); bpy.ops.uv.pack_islands(**(pack or dict(shape_method='CONCAVE', rotate=True, rotate_method='ANY', margin_method='FRACTION', margin=.0022))); bpy.ops.object.mode_set(mode='OBJECT')
    subs = []
    def split():
        for hs, ids, *e in sets: p = lo.copy(); p.data = lo.data.copy(); sc.collection.objects.link(p); b = bmesh.new(); b.from_mesh(p.data); L = b.verts.layers.float['cid']; bmesh.ops.delete(b, geom=[v for v in b.verts if round(v[L]) not in ids], context='VERTS'); b.to_mesh(p.data); b.free(); subs.append((list(hs), p, e[0] if e else ext))
    wl = sc.world or bpy.data.worlds.new('bake'); sc.world = wl; d0 = wl.light_settings.distance; wl.light_settings.distance = .10; bk = sc.render.bake; bk.use_selected_to_active = True; bk.cage_extrusion = ext; bk.max_ray_distance = ext * 3; bk.margin = 6
    for suf, typ, cs in (('Albedo', 'DIFFUSE', 'sRGB'), ('Normal', 'NORMAL', 'Non-Color'), ('Roughness', 'ROUGHNESS', 'Non-Color'), ('AO', 'AO', 'Non-Color')):
        pre and pre(typ)
        if typ == 'AO' and ao_sets:
            for _, p, _ in subs: me = p.data; bpy.data.objects.remove(p); bpy.data.meshes.remove(me)
            subs.clear()
        sets and not subs and (typ != 'AO' or ao_sets) and split(); sc.cycles.samples = 48 if typ == 'AO' else samples; im = bpy.data.images.new('bk_' + suf, size, size); im.colorspace_settings.name = cs; t.image = im; runs = subs if subs and (typ != 'AO' or ao_sets) else [(his, lo, ext)]
        for x in [lo] + [r[1] for r in subs]: x.hide_render = x not in [r[1] for r in runs]
        for j, (hs, p, e) in enumerate(runs):
            Q.sel([*hs, p], p); bpy.context.view_layer.objects.active = p; kw = dict(use_selected_to_active=True, cage_extrusion=e, max_ray_distance=e * 3, margin=6 if len(runs) == 1 else 0, use_clear=j == 0); bpy.ops.object.bake(type=typ, pass_filter={'COLOR'}, **kw) if typ == 'DIFFUSE' else bpy.ops.object.bake(type=typ, **kw)
        im.filepath_raw = f'{base}_{suf}.png'; im.file_format = 'PNG'; im.save(); t.image = None; bpy.data.images.remove(im); print('BAKED', suf, len(runs), round(time.time() - T0, 1), flush=True)
    for _, p, _ in subs: me = p.data; bpy.data.objects.remove(p); bpy.data.meshes.remove(me)
    lo.hide_render = False; wl.light_settings.distance = d0; bk.use_selected_to_active = False; ao, rg = Q.AO_MIN + (1 - Q.AO_MIN) * Q._px(base + '_AO.png'), Q._px(base + '_Roughness.png'); z0, one = np.zeros_like(ao), np.ones_like(ao); Q._save(base + '_ORM.png', (ao, rg, z0, one), size); Q._save(base + '_MaskURP.png', (z0, ao, z0, 1 - rg), size); os.remove(base + '_AO.png'); os.remove(base + '_Roughness.png')
    fill_empty(base); b = Q.baked_mat(os.path.basename(base) + '_Mat', base); lo.data.materials.clear(); lo.data.materials.append(b); return b
