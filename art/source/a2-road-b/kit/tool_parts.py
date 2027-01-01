# 舊農具零件（QY07 起用，joshsu54）：彎木料、鍛鐵、磨亮的刃口、散開的繩頭
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix
import qy_common as Q
import qy03_parts as P
import bamboo_parts as BP
from qy_common import K
V, sm, fb = P.V, P.sm, K.fb


# ---------- 材質 ----------
def bent(m):
    """把木板材質的「物件座標」換成頂點上存的順木料座標（lco／lno）：木紋跟著彎的木頭走。"""
    for nd in list(m.node_tree.nodes):
        if nd.type == 'TEX_COORD':
            for sk, an in (('Object', 'lco'), ('Normal', 'lno')):
                ls = list(nd.outputs[sk].links); a = m.node_tree.nodes.new('ShaderNodeAttribute'); a.attribute_name = an
                for l in ls: m.node_tree.links.new(a.outputs['Vector'], l.to_socket)
    return m


def worn(m, col=(.400, .235, .130), rough=.32, amt=.84):
    """手和牛脖子天天磨的地方（頂點屬性 wr）：木紋淡掉、偏淺、發亮。"""
    N, L, B, c = Q._bc_src(m); M = lambda *a: K.mth(N, L, *a); a = N.new('ShaderNodeAttribute'); a.attribute_name = 'wr'; p = N.new('ShaderNodeAttribute'); p.attribute_name = 'lco'
    k = K.mask(N, L, M('ADD', a.outputs['Fac'], M('MULTIPLY', M('SUBTRACT', K.nz(N, L, 1, 5, .65, (34, 34, 7), p.outputs['Vector']), .5), .95)), .30, 1.05); st = K.nz(N, L, 1, 4, .6, (190, 190, 6), p.outputs['Vector']); lt = K.ramp(N, L, st, [(.3, tuple(x * .72 for x in col)), (.7, tuple(min(1, x * 1.22) for x in col))])
    L.new(K.mix(N, L, M('MULTIPLY', k, amt), c, lt), B.inputs['Base Color']); r = B.inputs['Roughness']; r0 = r.links[0].from_socket if r.is_linked else r.default_value; r0 = r0 if not isinstance(r0, float) else (r0,) * 3; L.new(K.mix(N, L, k, r0, (rough,) * 3), r); return m


def hemp(name, cols, fine=5.5):
    """粗麻繩：每一股都看得到順著搓的麻纖維，溝裡深、鼓起來的地方磨得淺；座標用 P.rope 存在頂點上的 ra／rb／rl。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); M = lambda *a: K.mth(N, L, *a); A = lambda n: (lambda a: (setattr(a, 'attribute_name', n), a.outputs['Fac'])[1])(N.new('ShaderNodeAttribute')); cv = N.new('ShaderNodeCombineXYZ'); L.new(A('ra'), cv.inputs[0]); L.new(A('rb'), cv.inputs[1]); L.new(M('MULTIPLY', A('rl'), 14.), cv.inputs[2]); ob = N.new('ShaderNodeTexCoord').outputs['Object']
    f = K.nz(N, L, fine, 4, .65, None, cv.outputs[0]); f2 = K.nz(N, L, fine * 2.6, 3, .6, None, cv.outputs[0]); bl = K.nz(N, L, 26, 4, .6, None, ob); s = M('ADD', M('ADD', M('MULTIPLY', f, .62), M('MULTIPLY', f2, .30)), M('ADD', M('MULTIPLY', M('SUBTRACT', bl, .5), .35), M('MULTIPLY', M('SUBTRACT', A('tv'), .5), .10)))
    c = K.ramp(N, L, s, [(.30, cols[0]), (.46, cols[1]), (.62, cols[2])]); ao = N.new('ShaderNodeAmbientOcclusion'); ao.samples = 6; ao.inputs['Distance'].default_value = .010; c = K.mix(N, L, M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, ao.outputs['AO'], .30, .80)), .8), c, K.mix(N, L, 1, c, (.30, .24, .18), 'MULTIPLY'))
    L.new(c, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .92; B.inputs['Specular IOR Level'].default_value = .2; L.new(K.bump(N, L, M('ADD', M('MULTIPLY', f, .6), M('MULTIPLY', f2, .4)), .9, .0016), B.inputs['Normal']); return m


def knot_ring(m):
    """一顆長在曲面上的樹節（頂點屬性 kd＝離節心多遠，0–1）：一圈圈深色的節紋，節心開裂發黑。"""
    N, L, B, c = Q._bc_src(m); M = lambda *a: K.mth(N, L, *a); a = N.new('ShaderNodeAttribute'); a.attribute_name = 'kd'; p = N.new('ShaderNodeTexCoord').outputs['Object']; kd = M('ADD', a.outputs['Fac'], M('MULTIPLY', M('SUBTRACT', K.nz(N, L, 70, 4, .6, None, p), .5), .16)); inn = M('SUBTRACT', 1, K.mask(N, L, kd, .72, .98)); fr = M('FRACT', M('MULTIPLY', kd, 4.6)); ln = M('MULTIPLY', K.mask(N, L, fr, .42, .72), M('SUBTRACT', 1, K.mask(N, L, fr, .86, .99)))
    c = K.mix(N, L, M('MULTIPLY', inn, .55), c, K.mix(N, L, 1, c, (.62, .50, .42), 'MULTIPLY')); c = K.mix(N, L, M('MULTIPLY', M('MULTIPLY', ln, inn), .85), c, (.040, .016, .008)); c = K.mix(N, L, M('MULTIPLY', M('SUBTRACT', 1, K.mask(N, L, kd, .10, .22)), .9), c, (.016, .008, .005)); L.new(c, B.inputs['Base Color']); return m


def slot_mark(m):
    """長圓的插繩孔（頂點屬性 sl：孔心 1.6、孔邊 .6 往外遞減到 0）：孔裡發黑，孔口一圈被繩子磨亮。格子不夠細時孔的輪廓靠貼圖畫清楚。"""
    N, L, B, c = Q._bc_src(m); M = lambda *a: K.mth(N, L, *a); a = N.new('ShaderNodeAttribute'); a.attribute_name = 'sl'; p = N.new('ShaderNodeTexCoord').outputs['Object']; e = M('ADD', a.outputs['Fac'], M('MULTIPLY', M('SUBTRACT', K.nz(N, L, 90, 3, .6, None, p), .5), .12))
    rim = M('MULTIPLY', K.mask(N, L, e, .34, .50), M('SUBTRACT', 1, K.mask(N, L, e, .56, .64))); c = K.mix(N, L, M('MULTIPLY', rim, .45), c, (.52, .31, .155)); c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, e, .58, .78), .93), c, (.020, .010, .006)); L.new(c, B.inputs['Base Color']); return m


def iron(name='QY07_Iron', rust=1.):
    """鍛鐵：黑褐的底、一塊塊橘褐的鏽；頂點屬性 sh＝被土磨亮的程度，亮面和鏽之間夾一點乾泥。"""
    m = bpy.data.materials.new(name); N, L, B = K.nodes(m); M = lambda *a: K.mth(N, L, *a); ob = N.new('ShaderNodeTexCoord').outputs['Object']; n = lambda s, d, r, st=None: K.nz(N, L, s, d, r, st, ob)
    a = N.new('ShaderNodeAttribute'); a.attribute_name = 'sh'; sh = a.outputs['Fac']
    base = K.ramp(N, L, n(34, 5, .65), [(.30, (.040, .026, .020)), (.52, (.095, .060, .043)), (.72, (.165, .108, .078))]); sp = K.mask(N, L, n(62, 5, .7), .53, .66); c = K.mix(N, L, M('MULTIPLY', sp, .75 * rust), base, K.ramp(N, L, n(90, 4, .6), [(.3, (.150, .058, .022)), (.7, (.300, .125, .046))]))
    c = K.mix(N, L, M('MULTIPLY', K.mask(N, L, n(11, 4, .6), .50, .66), .55), c, K.mix(N, L, 1, c, (.45, .42, .40), 'MULTIPLY'))
    e = M('ADD', sh, M('MULTIPLY', M('SUBTRACT', n(30, 6, .72), .5), .85)); mud = M('MULTIPLY', M('MULTIPLY', K.mask(N, L, e, .22, .36), M('SUBTRACT', 1, K.mask(N, L, e, .52, .66))), K.mask(N, L, n(45, 5, .7), .42, .56)); c = K.mix(N, L, M('MULTIPLY', mud, .8), c, (.330, .215, .110))
    k = K.mask(N, L, e, .50, .74); sc = n(1, 4, .7, (260, 260, 24)); c = K.mix(N, L, k, c, K.ramp(N, L, sc, [(.30, (.30, .275, .250)), (.52, (.56, .535, .505)), (.70, (.80, .78, .75))]))
    L.new(c, B.inputs['Base Color']); L.new(K.mix(N, L, k, K.mix(N, L, sp, (.62,) * 3, (.90,) * 3), (.34,) * 3), B.inputs['Roughness']); L.new(K.mix(N, L, k, K.mix(N, L, sp, (.28,) * 3, (.0,) * 3), (.62,) * 3), B.inputs['Metallic']); L.new(K.bump(N, L, M('ADD', n(48, 5, .7), M('MULTIPLY', sc, .25)), .55, .0026), B.inputs['Normal']); return m


# ---------- 幾何 ----------
def limb(name, ctl, mat, seed, side=(1, 0, 0), nu=20, ds=.03, sq=3.4, bump=.0020, cracks=(), bev=(.006, .006), caps=(1, 1), mod=None, att=None, sharp=38, keep=None):
    """沿曲線的木料（或鐵件）：ctl＝[(點, 半厚 h, 半寬 w)…]，w 沿 side、h 在彎的平面裡。
    斷面＝超橢圓（sq 2 圓、越大越方）；表面有斧痕的起伏；cracks＝[(第幾條稜, 起, 迄, 寬, 深)] 真的裂縫（公尺，沿長度）；兩頭倒圓；端面另一圈頂點才畫得出年輪。
    mod(t, x, y, w, h)→(x, y, wr) 改斷面；att(t, 角度)→dict 加頂點屬性。"""
    rr = random.Random(seed * 5.31); sd = rr.uniform(0, 90); tv = rr.random(); T = BP.smooth_path([c[0] for c in ctl], 8); HW = BP.smooth_path([V(c[1], c[2], c[3] if len(c) > 3 else sq) for c in ctl], 8); acc = [0.]
    for a, b in zip(T, T[1:]): acc.append(acc[-1] + (b - a).length)
    Ln = acc[-1]; S0 = Vector(side).normalized()
    def at(s):
        k = max(0, min(len(T) - 2, next((i for i in range(len(acc) - 1) if acc[i + 1] >= s), len(T) - 2))); f = (s - acc[k]) / max(1e-6, acc[k + 1] - acc[k]); d0 = (T[min(k + 1, len(T) - 1)] - T[k]); d1 = (T[min(k + 2, len(T) - 1)] - T[k + 1]) if k + 2 < len(T) else d0; dm = (T[k] - T[k - 1]) if k else d0
        d = (d0 * (1 - abs(f - .5)) + (d1 if f > .5 else dm) * abs(f - .5)).normalized(); return T[k].lerp(T[k + 1], f), HW[k].lerp(HW[k + 1], f), d
    n = max(3, int(round(Ln / ds))); body = [bev[0] + (Ln - bev[0] - bev[1]) * i / n for i in range(n + 1)]; rs = lambda b: [] if b < 1e-4 else [(b * (1 - math.cos(q * math.pi / 2 / m_)), math.sin(q * math.pi / 2 / m_)) for m_ in ((4 if b > .018 else 2),) for q in range(m_)]
    ss = [(s, b, bev[0]) for s, b in rs(bev[0])] + [(s, 1., 0.) for s in body] + [(Ln - s, b, bev[1]) for s, b in rs(bev[1])[::-1]]
    if keep: ss = [q for q in ss if keep(q[0])]
    bm = bmesh.new(); vl = bm.verts.layers; lc, ln = vl.float_vector.new('lco'), vl.float_vector.new('lno'); F = {k: vl.float.new(k) for k in ('tv', 'wr', 'sh', 'kd', 'sl')}; rings = []
    def mk(p, co, no, t, th, wr):
        q = bm.verts.new(p); q[lc] = co; q[ln] = no; q[F['tv']] = tv; q[F['kd']] = 1.; q[F['wr']] = wr
        if att:
            for k, x in att(t, th).items(): q[F[k]] = x
        return q
    for s, b_, bv in ss:
        c, hw, d = at(s); h, w, sq_ = hw; u = (S0 - d * S0.dot(d)).normalized(); v = u.cross(d); sec = []; t = s / Ln
        for k in range(nu):
            a = math.tau * k / nu; ca, sa = math.cos(a), math.sin(a); x, y = w * math.copysign(abs(ca) ** (2 / sq_), ca), h * math.copysign(abs(sa) ** (2 / sq_), sa); r = math.hypot(x, y); q = 1 + bump * (fb(V(x * 16 + sd, y * 16, s * 4.5), 1, 3) + .5 * fb(V(x * 50 + sd, y * 50, s * 16), 1, 2)) / max(.004, min(w, h)); x, y = x * q, y * q
            if bv and b_ < 1: k_ = max(.04, 1 - bv * (1 - b_) / max(r, .003)); x, y = x * k_, y * k_
            wr = 0.
            if mod: x, y, wr = mod(t, x, y, w, h)
            sec.append([x, y, wr])
        for k, s0, s1, wd, dp in cracks:
            am = sm(s, s0, s0 + .05) * (1 - sm(s, s1 - .05, s1)) * max(.25, .75 + .9 * fb(V(s * 9, k * 7 + sd, 0), 1, 2))
            if am <= 0 or bv: continue
            k = k % nu; x, y, _ = sec[k]
            for j in (-1, 1): e = sec[(k + j) % nu]; g = math.hypot(e[0] - x, e[1] - y); f_ = min(1, wd * am / 2 / g) if g else 1; f_ = f_ + (1 - f_) * (1 - min(1, am * 3)); e[0], e[1] = x + (e[0] - x) * f_, y + (e[1] - y) * f_
            r = math.hypot(x, y); sec[k][0], sec[k][1] = x * (1 - dp * am / r), y * (1 - dp * am / r)
        rings.append(([mk(c + u * x + v * y, (x, y, s), (0, 1, 0), t, math.tau * k / nu, wr) for k, (x, y, wr) in enumerate(sec)], c, sec, s))
    fl = None
    for (A, ca_, _, _), (C, cb_, _, _) in zip(rings, rings[1:]):
        for k in range(nu):
            q = (A[k], A[(k + 1) % nu], C[(k + 1) % nu], C[k]); f = bm.faces.new(q if not fl else q[::-1])
            if fl is None:
                f.normal_update()
                if f.calc_area() < 1e-9: continue                          # 沒面積的面判斷不出裡外，換下一個（判錯會整根翻面，遊戲裡看不見）
                if f.normal.dot(f.calc_center_median() - (ca_ + cb_) / 2) < 0: f.normal_flip(); fl = True
                else: fl = False
    for (R_, c, sec, s), sg, on in ((rings[0], -1, caps[0]), (rings[-1], 1, caps[1])):
        if not on: continue
        d = at(s)[2] * sg; cp = [mk(v.co.copy(), (x, y, s), (0, 0, 1), s / Ln, math.tau * k / nu, wr) for k, (v, (x, y, wr)) in enumerate(zip(R_, sec))]; f = bm.faces.new(cp); f.normal_update()
        if f.normal.dot(d) < 0: f.normal_flip()
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); Q.sharp_by_angle(o, sharp); return o


def displace(o, fn):
    """fn(世界座標, 法線)→(新座標, 屬性 dict 或 None)：挖槽、鼓木節。"""
    me = o.data; no = [v.normal.copy() for v in me.vertices]; at = {}
    for i, v in enumerate(me.vertices):
        r = fn(v.co.copy(), no[i])
        if r: v.co = r[0]; at.setdefault(i, r[1] or {})
    for i, d in at.items():
        for k, x in d.items(): me.attributes[k].data[i].value = x
    me.update(); return o


def hoop(name, c, R, r, mat, seed=1, n=(0, 1, 0), nu=9, nv=30, ry=None, att=None, sq=2.):
    """鍛打的鐵環（ry＝另一個方向的半徑，做長圓的鏈環）。"""
    rr = random.Random(seed); nn = Vector(n).normalized(); u = nn.orthogonal().normalized() if abs(nn.z) > .9 else V(0, 0, 1) - nn * nn.z; u.normalize(); v = nn.cross(u); sd = rr.uniform(0, 50); g = P.G().layers('sh'); rg = []
    for i in range(nv):
        a = math.tau * i / nv; pw = lambda x: math.copysign(abs(x) ** (2 / sq), x); d = u * pw(math.cos(a)) * (ry or R) + v * pw(math.sin(a)) * R; d1 = d.normalized(); q = r * (1 + .12 * fb(V(math.cos(a) * 2 + sd, math.sin(a) * 2, 0), 1, 2)); rg.append([g.v(Vector(c) + d + (d1 * math.cos(b) + nn * math.sin(b)) * q, sh=(att(a) if att else 0.)) for b in (math.tau * k / nu for k in range(nu))])
    g.loft(rg + [rg[0]]); return g.obj(name, mat, True)


def plate(name, S, nu, nv, th, mat, att=None):
    """彎的鐵板：S(u, v)→點，u、v∈0–1；兩面都有、邊緣收圓。"""
    b = bmesh.new(); sh = b.verts.layers.float.new('sh'); e = .012; pt = lambda u, v: Vector(S(u, v))
    def nrm(u, v): a = (pt(min(1, u + e), v) - pt(max(0, u - e), v)).cross(pt(u, min(1, v + e)) - pt(u, max(0, v - e))); return a.normalized()
    G = {}
    for i in range(nu + 1):
        for j in range(nv + 1):
            u, v = i / nu, j / nv; p, n = pt(u, v), nrm(u, v); ed = .35 if i in (0, nu) or j in (0, nv) else 1.
            for sg in (1, -1): q = b.verts.new(p + n * (th / 2 * sg * ed)); q[sh] = att(u, v) if att else 0.; G[sg, i, j] = q
    for i in range(nu):
        for j in range(nv):
            for sg in (1, -1): q = [G[sg, i, j], G[sg, i + 1, j], G[sg, i + 1, j + 1], G[sg, i, j + 1]]; b.faces.new(q if sg > 0 else q[::-1])
    bd = [(i, 0) for i in range(nu)] + [(nu, j) for j in range(nv)] + [(i, nv) for i in range(nu, 0, -1)] + [(0, j) for j in range(nv, 0, -1)]
    for a, c in zip(bd, bd[1:] + bd[:1]): b.faces.new((G[1, *a], G[-1, *a], G[-1, *c], G[1, *c]))
    o = K.mesh_obj(b, name, mat, True); Q.sharp_by_angle(o, 45); return o


def rivet(name, c, n, r, mat, h=None):
    """鉚釘頭：一顆扁圓的帽。"""
    g = P.G().layers('sh'); n = Vector(n).normalized(); u = n.orthogonal().normalized(); v = n.cross(u); h = h or r * .55; rg = [[g.v(Vector(c) + (u * math.cos(a) + v * math.sin(a)) * r * k + n * z, sh=0.) for a in (math.tau * q / 8 for q in range(8))] for k, z in ((1., -h * .6), (1., h * .25), (.72, h * .8), (.3, h))]; g.loft(rg); g.f(*rg[-1]); return g.obj(name, mat, True)


def frayed(name, p, d, r, l, n, mat, seed=1, spread=.5):
    """散開的繩頭：n 根細絲。"""
    rr = random.Random(seed); g = P.G().layers('tv'); d = Vector(d).normalized(); u = d.orthogonal().normalized(); v = d.cross(u)
    for i in range(n):
        a = rr.uniform(0, math.tau); q = math.sqrt(rr.random()); o = u * math.cos(a) + v * math.sin(a); L_ = l * rr.uniform(.55, 1.); w = r * rr.uniform(.16, .26); tv = rr.random(); pts = [Vector(p) + o * r * q * .6 - d * .004, Vector(p) + o * r * (q * .8 + spread * .5) + d * L_ * .5, Vector(p) + o * r * (q + spread * 1.6 * rr.uniform(.4, 1.3)) + d * L_ + V(0, 0, -.004)]; rg = []
        for k, c in enumerate(pts): t = (pts[min(k + 1, 2)] - pts[max(k - 1, 0)]).normalized(); e = t.orthogonal().normalized(); f = t.cross(e); rg.append([g.v(c + (e * math.cos(b) + f * math.sin(b)) * w * (1., .9, .35)[k], tv=tv) for b in (0, 2.1, 4.2)])
        g.loft(rg); g.f(*rg[-1])
    return g.obj(name, mat, True)


def ring_tag(o, start, nu=None):
    """記下每個點是第幾圈（rk，全部繩子不重複）、第幾股（pl＝股數×10＋股號）、這一股的第幾圈（ri），遠景版 rope_far() 用。要在刪面以前做：靠的是點的順序。"""
    me = o.data; n = len(me.vertices); rl = np.zeros(n, np.float32)
    if nu is None: me.attributes['rl'].data.foreach_get('value', rl); nu = int(np.argmax(np.abs(rl - rl[0]) > 1e-6)); q = rl[::nu]; st = q[1] - q[0]; cut = [0] + [i + 1 for i, d in enumerate(np.diff(q)) if abs(d - st) > 1e-3] + [len(q)]
    else: cut = [0, n // nu]
    pl, ri = np.empty(n, np.float32), np.empty(n, np.float32); m = len(cut) - 1
    for k, (a, b) in enumerate(zip(cut, cut[1:])): pl[a * nu:b * nu] = m * 10 + k; ri[a * nu:b * nu] = np.repeat(np.arange(b - a), nu) if (b - a) * nu == len(ri[a * nu:b * nu]) else 0
    Q.set_attr(o, 'rk', list(map(float, start + np.arange(n) // nu))); Q.set_attr(o, 'pl', list(map(float, pl))); Q.set_attr(o, 'ri', list(map(float, ri))); return start + n // nu + 1


def rope_far(o, every=2):
    """遠景的繩子：只留一股、加粗到原本的粗細（還是一條扭著的線），每隔一圈拿掉一圈；鐵環、竹圈（一股的）只抽圈。減完鎖住，不再給一般減面碰（細管子會塌成碎片）。"""
    bm = bmesh.new(); bm.from_mesh(o.data); g = bm.verts.layers.float; rk, pl, ri, lk = g['rk'], g['pl'], g['ri'], g['lk']; n0 = len(bm.faces)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v[rk] > .5 and round(v[pl]) % 10 > 0], context='VERTS'); C = {}
    for v in bm.verts:
        if v[rk] > .5: C.setdefault(round(v[rk]), []).append(v)
    for A in C.values():
        c = sum((v.co for v in A), V(0, 0, 0)) / len(A); k = {1: 1., 2: 1.55, 3: 1.75}.get(round(A[0][pl]) // 10, 1.)
        for v in A: v.co = c + (v.co - c) * k; v[lk] = 5.
    uv = bm.loops.layers.uv.active; U = lambda f, v: next(l[uv].uv for l in f.loops if l.vert is v); same = lambda e: round(e.verts[0][rk]) == round(e.verts[1][rk]); bad = {round(e.verts[0][rk]) for e in bm.edges if e.verts[0][rk] > .5 and same(e) and (len(e.link_faces) != 2 or any((U(e.link_faces[0], v) - U(e.link_faces[1], v)).length > 1e-5 for v in e.verts))}      # 這一圈剛好是貼圖島的邊：不能抽，會跨到空白處
    odd = lambda v: v[rk] > .5 and round(v[ri]) % every != 0 and round(v[rk]) not in bad; bmesh.ops.dissolve_edges(bm, edges=[e for e in bm.edges if len(e.link_faces) == 2 and odd(e.verts[0]) and same(e)], use_verts=True)
    bm.to_mesh(o.data); bm.free(); o.data.update(); print('ROPE_FAR', n0, '→', len(o.data.polygons), flush=True)


def rope_run(name, pts, r, mat, seed=1, n=6, tail=None, nu=4, seg=4):
    """粗麻繩走一段路徑（先平滑）；tail＝(長度, 幾根) 尾端散開。"""
    T = BP.smooth_path(pts, n); out = [P.rope(name, T, r, mat, nu=nu, seg=seg, pitch=8., seed=seed)]
    if tail: out.append(frayed(name + 'Fray', T[-1], T[-1] - T[-2], r, tail[0], tail[1], mat, seed))
    return out


def fuzz(name, objs_pts, r, mat, seed=1, per=90, l=(.008, .020)):
    """繩子上岔出來的細毛：objs_pts＝[(點, 切線)…]。"""
    rr = random.Random(seed); g = P.G().layers('tv')
    for p, t in objs_pts:
        for _ in range(per):
            o = V(rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, 1)); o = (o - t * o.dot(t)).normalized(); L_ = rr.uniform(*l); d = (o * rr.uniform(.4, 1) + t * rr.uniform(-1, 1)).normalized(); a = Vector(p) + o * r * .92; s = d.cross(o); s = (s if s.length > .05 else t).normalized() * .00055; tv = rr.random(); m = a + d * L_ * .5 + o * .001; q = [g.v(a - s, tv=tv), g.v(a + s, tv=tv), g.v(m + s * .8, tv=tv), g.v(m - s * .8, tv=tv), g.v(a + d * L_ + V(0, 0, -.003), tv=tv)]; g.f(q[0], q[1], q[2], q[3]); g.f(q[3], q[2], q[4])
    return g.obj(name, mat, False)
