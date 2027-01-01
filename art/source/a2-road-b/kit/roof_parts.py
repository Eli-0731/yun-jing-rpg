# 黑瓦屋面（板瓦、蓋瓦、滴水）：從 qy04.py 牛棚抽出來共用，土灶小瓦棚、神龕、穀倉用。qy04.py 本身不改，已經交件。
#   r = Roof(on, ups, nrm, ex, sl, nc)；on(x, s, h)＝屋面座標（橫向、沿坡往上、離望板高）→ 世界座標；r.lay(holes)；o = r.obj(名字, 材質)
#   遠景：run_build 的 lod_pre 裡 k == 2 時呼叫 far(o, nrm, ups)（一面坡一次；頂點屬性 slope 對得上才處理）
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
import qy_common as Q
import qy03_parts as P
from qy_common import K
V, fb = P.V, K.fb


class Roof:
    def __init__(self, on, ups, nrm, ex, sl, nc, step=.240, tln=.330, th=.017, lift=.028, seed=77, slope=1):
        self.on, self.ups, self.nrm, self.ex, self.sl, self.nc = on, V(*ups), V(*nrm), ex, sl, nc; self.pit = 2 * ex / nc; self.k = self.pit / .22; self.step, self.tln, self.th, self.lift = step, tln, th, lift
        self.xd = (on(1, sl / 2, 0) - on(-1, sl / 2, 0)).normalized(); f = V(self.ups.x, self.ups.y, 0); self.fw = f.normalized(); self.slope = slope
        self.rt = random.Random(seed); self.tid = 0; self.g = P.G().layers('tv', 'tr', 'tl', 'tu', 'ch', 'us', 'uu', 'vv', 'isl', 'iu', 'jv')

    def lay(self, holes=(), slid=.05, s0=-.035, top=.10):
        """整面鋪滿。holes＝(x, 沿坡, 半寬, 半長)。"""
        rt, inh = self.rt, lambda x, s, k=1.: any(((x - a) / (w * k)) ** 2 + ((s - b) / (l * k)) ** 2 < 1 for a, b, w, l in holes); NR = int((self.sl - top) / self.step); e = .055 * self.k
        for r_ in range(NR + 1):
            s = r_ * self.step + s0; m = s + self.tln * .35
            for j in range(self.nc):
                x = -self.ex + self.pit * (j + .5)
                if not inh(x, m): self.tile(False, x, s, under=inh(x, m, 2.1) or j in (0, self.nc - 1) or r_ in (0, NR), drip=r_ == 0)
            for j in range(self.nc + 1):
                x = max(-self.ex + e, min(self.ex - e, -self.ex + self.pit * j))
                if inh(x, m, 1.12): continue
                near = inh(x, m, 2.0); sl_ = rt.random() < slid and r_ > 0
                self.tile(True, x, s, under=near or r_ in (0, NR) or j in (0, self.nc) or sl_, rot=rt.uniform(-.16, .16) if near else rt.uniform(-.07, .07) if sl_ else 0., ds=-rt.uniform(.02, .055) if sl_ else rt.uniform(-.03, .015) if near else 0., dh=.012 if sl_ else .004 if near else 0., broken=(rt.choice((0, .8, -.8)) if near else 0.))
        return self

    def obj(self, name, mat):
        o = self.g.obj(name, mat, True); Q.sharp_by_angle(o, 42); Q.set_attr(o, 'slope', [float(self.slope)] * len(o.data.vertices)); self.uv(o); return o

    def tile(self, cover, x, s, under=False, rot=0., ds=0., dh=0., broken=0., drip=False):
        nu, nv = (11, 2) if cover else (6, 2); tv, tr, sd = self.rt.random(), self.rt.random(), self.rt.uniform(0, 99); rot += self.rt.uniform(-.014, .014); dx, ds = self.rt.uniform(-.004, .004), ds + self.rt.uniform(-.008, .008); wp = self.rt.uniform(-.0025, .0025); w = (self.pit * .873 if cover else self.pit * .932) * self.rt.uniform(.975, 1.02)
        cut = self.rt.uniform(.45, .7), self.rt.uniform(.2, .45) * self.rt.choice((-1, 1)); G_ = {}; cr, sr = math.cos(rot), math.sin(rot); self.tid += 1; T_ = float(self.tid); arc = (w / 2 / math.sin(1.2) * 1.2 if cover else w * .52)
        def pt(u, v, h, ext=0.):
            if cover: a = u * 1.2; xx = w / 2 * math.sin(a) / math.sin(1.2) * (1 - .08 * v); hh = self.k * .030 + self.k * .064 * (math.cos(a) - math.cos(1.2)) / (1 - math.cos(1.2)); off = V(math.sin(a), 0, math.cos(a))
            else: xx = w / 2 * u * (1 - .06 * v); hh = .004 + self.k * .034 * u * u; off = V(-.36 * u, 0, 1)
            y = (v - .5) * self.tln - ext; xx += off.x * h; hh += off.z * h + (1 - v) * self.lift + wp * u * (2 * v - 1) + dh
            return self.on(x + dx + xx * cr - y * sr, s + self.tln / 2 + ds + y * cr + xx * sr, hh)
        for sd_ in (1, 0):
            for j in range(nv + 1):
                if sd_ == 0 and j and not under: break
                for i in range(nu + 1):
                    u, v = i / nu * 2 - 1, j / nv; e = abs(u) > .99 or j == 0
                    if broken: v = min(v, cut[0] + cut[1] * u) if broken > 0 else max(v, 1 - cut[0] - cut[1] * u)
                    chip = .010 * max(0, fb(V(u * 3.3, sd, 1), 1, 2) - .12) if j == 0 else 0
                    G_[sd_, i, j] = self.g.v(pt(u, v, sd_ * self.th - (.003 if sd_ and e else 0), -chip), tv=tv, tr=tr, tl=v, tu=abs(u), ch=(.25 if j == nv else 0.) if cover else (1 - abs(u)) * .9, us=float(sd_ == 0), uu=u * arc, vv=v * self.tln, isl=T_, iu=i, jv=j)
        q = lambda *ks: self.g.f(*[G_[k_] for k_ in ks])
        for j in range(nv):
            for i in range(nu):
                q((1, i, j), (1, i + 1, j), (1, i + 1, j + 1), (1, i, j + 1))
                if under: q((0, i, j + 1), (0, i + 1, j + 1), (0, i + 1, j), (0, i, j))
            if under: q((0, 0, j), (1, 0, j), (1, 0, j + 1), (0, 0, j + 1)); q((1, nu, j), (0, nu, j), (0, nu, j + 1), (1, nu, j + 1))
        for i in range(nu):
            q((0, i, 0), (0, i + 1, 0), (1, i + 1, 0), (1, i, 0))
            if under: q((1, i, nv), (1, i + 1, nv), (0, i + 1, nv), (0, i, nv))
        if drip:                                                                        # 滴水：板瓦前緣往下垂的舌片
            rows = []
            for r_, (dn, ex_) in enumerate(((0., 0.), (.55, .008), (1., .010))):
                for b_ in (1, 0):
                    rows.append([self.g.v(pt(i / nu * 2 - 1, 0, b_ * self.th * .9 - .0, ex_ + (b_ - 1) * -.0) + self.fw * (0 if b_ else .011) + V(0, 0, -dn * self.k * .058 * (1 - abs(i / nu * 2 - 1) ** 2.2) - (.004 if r_ else 0)), tv=tv, tr=tr, tl=.05, tu=abs(i / nu * 2 - 1), ch=.55 * dn, us=2. + (b_ == 0), uu=(i / nu * 2 - 1) * arc, vv=-.05 - dn * .06, isl=T_, iu=i, jv=r_) for i in range(nu + 1)])
            f0, k0, f1, k1, f2, k2 = rows
            for A, C in ((f0, f1), (f1, f2)):
                for i in range(nu): self.g.f(A[i], C[i], C[i + 1], A[i + 1])
            for A, C in ((k0, k1), (k1, k2)):
                for i in range(nu): self.g.f(A[i + 1], C[i + 1], C[i], A[i])
            for i in range(nu): self.g.f(f2[i], k2[i], k2[i + 1], f2[i + 1])

    def uv(self, o):
        """每片瓦一座島：背面和前緣、兩側的厚度連著攤開，底面、滴水各自一座。"""
        import numpy as np
        me = o.data; n = len(me.vertices); A = {}
        for q in ('us', 'uu', 'vv', 'isl'): a = np.empty(n, np.float32); me.attributes[q].data.foreach_get('value', a); A[q] = a
        flip = []; me.update()                                                          # 一片片開口的殼，自動算法線有幾片會整片翻過去（遊戲裡是破洞）：逐面定方向
        ul = me.uv_layers.new(name='UVMap').data; us, uu, vv, isl = (A[q] for q in ('us', 'uu', 'vv', 'isl'))
        for p in me.polygons:
            vs = list(p.vertices); k = [round(us[v]) for v in vs]; t = int(isl[vs[0]]); ox, oy = (t % 40) * 1.2, (t // 40) * 1.6; top = [v for v, q in zip(vs, k) if q == 1 - 1]
            for li, v, q in zip(p.loop_indices, vs, k):
                x, y = float(uu[v]), float(vv[v])
                if set(k) == {1}: x = x * .5 + .4; y *= .5                                                     # 底面平常看不到，貼圖只給一半
                elif set(k) == {3}: x += .8
                elif set(k) == {2, 3}: y -= .012 * (q == 3)
                elif q == 1:                                                                       # 厚度：前緣往下攤、兩側往外攤
                    ys = {round(float(vv[w]), 4) for w in top}; side_ = len(ys) > 1 and len({round(float(uu[w]), 4) for w in top}) == 1
                    if side_: x += math.copysign(self.th, x)
                    else: y += self.th if y > self.tln * .5 else -self.th
                ul[li].uv = (x + ox, y + oy)
            ks = set(k); xs = [float(uu[v]) for v in vs]; ys = [float(vv[v]) for v in vs]; out = self.nrm if ks == {0} else -self.nrm if ks == {1} else -self.fw if ks == {2} else self.fw if ks == {3} else V(0, 0, -1) if ks == {2, 3} else (self.xd * math.copysign(1, xs[0]) if max(ys) - min(ys) > .05 else self.ups * (1 if sum(ys) / len(ys) > self.tln * .4 else -1))
            if p.normal.dot(out) < 0: flip.append(p.index)
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.reverse_faces(bm, faces=[bm.faces[i] for i in flip]); bm.to_mesh(me); bm.free(); print('TILE FLIP', len(flip), flush=True)
        o['uv_done'] = 1


def far(o, nrm, ups, slope=1):
    """最遠那級的瓦照結構重建（留幾條縱線、前緣厚度、滴水的正面），不交給一般減面（會碎成三角片）。"""
    nrm, ups = V(*nrm), V(*ups); fw = V(ups.x, ups.y, 0).normalized(); me = o.data; bm = bmesh.new(); bm.from_mesh(me); L = {q: bm.verts.layers.float[q] for q in ('us', 'isl', 'iu', 'jv', 'lk', 'slope')}; uvl = bm.loops.layers.uv.active; at = lambda v, q: round(v[L[q]])
    T, uv, mi, dead = {}, {}, 0, []
    for f in bm.faces:
        v0 = f.verts[0]
        if not at(v0, 'isl') or at(v0, 'slope') != slope: continue
        dead.append(f); mi = f.material_index; k = {at(l.vert, 'us') for l in f.loops}; k = 0 if k == {0} else 1 if k == {0, 1} else k.copy().pop() if len(k) == 1 else 9
        for l in f.loops: T.setdefault(at(v0, 'isl'), {})[at(l.vert, 'us'), at(l.vert, 'iu'), at(l.vert, 'jv')] = l.vert; uv.setdefault((l.vert, k), l[uvl].uv.copy())
    bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY'); made = 0
    def add_(vs, k, out):
        nonlocal made
        try: f = bm.faces.new(vs)
        except ValueError: return
        f.normal_update()
        if f.normal.dot(out) < 0: f.normal_flip()
        f.material_index = mi; f.smooth = False; made += len(vs) - 2
        for l in f.loops: l[uvl].uv = uv.get((l.vert, k)) or uv.get((l.vert, 0)) or uv.get((l.vert, 1)) or (0, 0); l.vert[L['lk']] = 5.
    for D_ in T.values():
        js = sorted({j for u, i, j in D_ if u == 0}); nu_ = max(i for u, i, j in D_)
        if len(js) > 1:
            j0, j1 = js[0], js[-1]; col = [i for i in range(nu_ + 1) if (0, i, j0) in D_ and (0, i, j1) in D_]; n = 5 if nu_ > 8 else 3
            if len(col) > n: col = [col[round(k * (len(col) - 1) / (n - 1))] for k in range(n)]
            for a, b in zip(col, col[1:]):
                add_([D_[0, a, j0], D_[0, b, j0], D_[0, b, j1], D_[0, a, j1]], 0, nrm)
                if all((1, q, j) in D_ for q in (a, b) for j in (j0, j1)): add_([D_[1, a, j0], D_[1, b, j0], D_[1, b, j1], D_[1, a, j1]], 1, -nrm); add_([D_[1, a, j1], D_[1, b, j1], D_[0, b, j1], D_[0, a, j1]], 1, ups)
                if nu_ > 8 and (1, a, j0) in D_ and (1, b, j0) in D_: add_([D_[1, a, j0], D_[1, b, j0], D_[0, b, j0], D_[0, a, j0]], 1, -ups)
        for a, b in ((0, 2), (2, 3), (3, 4), (4, 6)):
            q = [D_.get(k) for k in ((2, a, 0), (2, b, 0), (2, b, 2), (2, a, 2))]
            if all(q): add_(q, 2, -fw)
            q = [D_.get(k) for k in ((3, a, 0), (3, b, 0), (3, b, 2), (3, a, 2))]
            if all(q): add_(q, 3, fw)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(me); bm.free(); me.update(); print('ROOF FAR tiles', len(T), 'tris', made, 'total', Q.tris(o), flush=True)
