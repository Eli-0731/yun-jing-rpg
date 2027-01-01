# A2 ⑧ 雷擊老樹（照設計圖 L1）：一半活著、樹冠茂密；另一半被劈開、燒黑、參差斷掉。劈裂面朝 -x，原點在樹幹中央地面。斷碑是 Josh 的 GD03，這裡不做
#   python bl.py <log> -b --factory-startup -P ../a2-plan/adds/bolt.py -- [shot]
import sys; sys.path.insert(0, 'D:/chengtian/4-素材與快取/a2-plan/houses')
import bpy
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
from hk import *
AD = 'D:/chengtian/4-素材與快取/a2-plan/adds/'; PB = 'D:/chengtian/4-素材與快取/polyhaven-bark/jolcham_oak_bark_01_'; BS = 'D:/chengtian/4-素材與快取/bark-sample/'
im = bpy.data.images.load(PB + 'disp_2k.png'); im.colorspace_settings.name = 'Non-Color'; DW, DH_ = im.size; px = np.empty(DW * DH_ * 4, np.float32); im.pixels.foreach_get(px); DISP = px.reshape(DH_, DW, 4)[:, :, 0]; DISP = (DISP - DISP.mean()) / (DISP.std() + 1e-6); TILE = 2.3
def bark_h(u, v):       # 掃描樹皮高度（u、v 公尺）
    i = (v / TILE % 1 * DH_).astype(int) % DH_; j = (u / TILE % 1 * DW).astype(int) % DW; return np.clip(DISP[i, j], -2.2, 2.2)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def n3(X, Y, Zz, f, oc=3): return np.array([noise.fractal(Vector((a * f, b * f, c * f)), 1, 2, oc) for a, b, c in zip(np.ravel(X), np.ravel(Y), np.ravel(Zz))]).reshape(np.shape(X))


def mat_bolt():
    """bark 1＝樹皮、0＝裸木；burn 0–1 燒焦；moss 青苔。UV＝公尺，v 順著木紋"""
    m = MB('A2_Bolt'); bk, bu, mo = m.at('bark'), m.at('burn'), m.at('moss'); d = m.img(PB + 'diff_2k.png', TILE, uv=True); d = m.mul(d, (.66, .53, .41)); d = m.mix(m.rng(m.nz(.9, 6), .45, .7, 0, .5), d, m.mul(d, (.62, .60, .56)))
    def g(su, sv, det=5, dist=0.):
        mp = m.N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (su, sv, 1); m.L.new(m.uv, mp.inputs[0]); n = m.N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = det; n.inputs['Distortion'].default_value = dist; m.L.new(mp.outputs[0], n.inputs['Vector']); return n.outputs['Fac']
    gr = g(34, 1.1, 6, .4); w = m.mix(m.rng(gr, .36, .64), (.060, .030, .013), (.270, .160, .078)); w = m.mix(m.rng(m.nz(2.3, 6), .42, .7, 0, .6), w, m.mul(w, (.52, .47, .44)))
    vo = m.N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; mp = m.N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (30, 9.5, 1); m.L.new(m.uv, mp.inputs[0]); m.L.new(mp.outputs[0], vo.inputs['Vector']); vo.inputs['Scale'].default_value = 1; ck = m.rng(m.ma('ADD', vo.outputs[0], m.ma('MULTIPLY', m.ma('SUBTRACT', m.nz(60, 4), .5), .10)), -.01, .10)
    ch = m.mix(ck, (.0022, .0020, .0020), m.mix(m.nz(9, 6), (.007, .0065, .0065), (.030, .027, .025))); ch = m.mix(m.rng(m.nz(5, 6), .60, .74, 0, .6), ch, (.085, .078, .072))       # 白灰
    b2 = m.rng(m.ma('ADD', bu, m.ma('MULTIPLY', m.ma('SUBTRACT', m.nz(7, 5), .5), .8)), .40, .62); b1 = m.rng(m.ma('ADD', bu, m.ma('MULTIPLY', m.ma('SUBTRACT', m.nz(4, 5), .5), .6)), .12, .50)
    c = m.mix(m.rng(m.ma('ADD', bk, m.ma('MULTIPLY', m.ma('SUBTRACT', m.nz(16, 4), .5), .5)), .42, .58), w, d); c = m.mix(m.ma('MULTIPLY', b1, .72), c, m.mul(c, (.30, .24, .20))); c = m.mix(b2, c, ch)
    ms = m.rng(m.ma('ADD', m.ma('MULTIPLY', mo, .62), m.ma('ADD', m.ma('MULTIPLY', m.nz(1.6, 6), .55), m.ma('MULTIPLY', m.nz(12, 5), .32))), .80, 1.02); c = m.mix(m.ma('MULTIPLY', ms, .85), c, m.mix(m.nz(38, 4), (.020, .030, .005), (.075, .088, .012)))
    m.col(c, .9); m.bump(m.ma('ADD', m.mix(bk, m.ma('MULTIPLY', gr, .9), m.img(PB + 'disp_2k.png', TILE, 'Non-Color', uv=True)), m.ma('MULTIPLY', m.ma('MULTIPLY', ck, b2), .8)), .75, .016); return m.m


T = Acc('BOLT_Trunk', mat_bolt()); NA, NZ = 420, 330
# ---- 活的那一半：極座標樹幹，板根、縱溝；朝 -x 的一面被劈掉 ----
TOP = 4.75; z = np.linspace(-.25, 1, NZ); z = np.where(z < 0, z, z * TOP); a = np.linspace(0, 2 * math.pi, NA); Zz, An = np.meshgrid(z, a, indexing='ij'); zc = np.clip(Zz, 0, TOP)
R = np.interp(zc, [0, .5, 1.2, 2.4, 3.6, 4.2, 4.55, TOP], [1.34, 1.12, .96, .87, .76, .62, .42, .02]); fl = np.zeros_like(R); LOB = [(.15, .55), (1.0, .42), (1.75, .62), (2.55, .36), (3.75, .40), (4.45, .60), (5.35, .46)]
for t0, h in LOB: d = np.abs((An - t0 + math.pi) % (2 * math.pi) - math.pi); fl += 1.25 * h * np.exp(-(d / .26) ** 2) * np.exp(-zc / .42) + .10 * np.exp(-(d / .20) ** 2) * np.exp(-((zc - 1.2) / 1.6) ** 2)
An2 = An + .22 * zc; fl += .13 * np.maximum(0, np.sin(An2 * 5 + .8)) * ss(.2, 1., zc) * ss(TOP, 3.2, zc) + .055 * np.sin(An2 * 9 + zc * .9 + 1.3 * np.sin(zc * 1.2)) * ss(.0, .6, zc) * ss(TOP, 3.4, zc) + .10 * n3(np.cos(An) * 1.1, np.sin(An) * 1.1, zc * .7, 1.1, 4)
R = (R + fl * ss(TOP, 4.3, zc)); cut = .16 + .10 * n3(np.zeros_like(R), np.sin(An) * R, zc * .35, 2.6, 4) + .035 * np.abs(np.sin(np.sin(An) * R * 19 + 2 * np.sin(zc * 1.7))) + .85 * ss(3.0, 4.5, zc + .35 * np.sin(np.sin(An) * R * 6)); cs = -np.cos(An); rc = np.where(cs > .05, cut / np.maximum(cs, .05), 99.)
isc = rc < R; Rr = np.minimum(R, rc); arc = An * 1.0; bh = bark_h(arc, Zz) * .017 * (~isc); edge = np.clip((R - rc) / .16, -1, 1); Rr = Rr + bh
ax = lambda z_: (.26 * np.sin(z_ * .95) + .02 * z_, .16 * np.sin(z_ * 1.15 + .4) - .06); X0_, Y0_ = ax(zc); P = np.stack([X0_ + Rr * np.cos(An), Y0_ + Rr * np.sin(An), Zz], -1)
bark = np.where(isc, 0., 1.); burn = np.where(isc, .42 + .5 * n3(P[..., 1], P[..., 2], P[..., 0], .9, 4) + .30 * ss(1.4, 3.6, zc), np.exp(-np.clip(rc - R, 0, 9) / .10) * .55 * (cs > .05)); moss = (1 - ss(.0, 1.5, zc)) * .75 + .22 * (np.sin(An) > .2)
T.add(P.reshape(-1, 3), grid_f(NZ, NA)[:, ::-1], np.stack([np.where(isc, P[..., 1], arc), Zz], -1).reshape(-1, 2), .5, bark=bark.ravel(), burn=np.clip(burn, 0, 1).ravel(), moss=(moss * bark).ravel())
# ---- 燒焦的那一半：往外倒的殼，頂端參差、中間空心 ----
NA2, NT = 300, 190; a = np.linspace(0, 2 * math.pi, NA2); jag = 2.75 + .55 * np.sin(a * 2 + .6) + .42 * np.abs(np.sin(a * 6.5 + 1)) + np.array([.42 * noise.noise(Vector((math.cos(t) * 5, math.sin(t) * 5, 2))) + .30 * abs(noise.noise(Vector((math.cos(t) * 14, math.sin(t) * 14, 5)))) for t in a]) + .75 * np.exp(-((a - 2.75) / .22) ** 2) + .4 * np.exp(-((a - 3.7) / .14) ** 2)
T1 = np.linspace(-.08, 1, NT); T2 = np.linspace(1, .42, 60)
def shell(t, inner):
    TT, A_ = np.meshgrid(t, a, indexing='ij'); H = TT * jag[None, :]; hh = np.clip(H, 0, 9); ex, ey = .40 - .035 * hh, .80 - .075 * hh; r = 1 / np.sqrt((np.cos(A_) / ex) ** 2 + (np.sin(A_) / ey) ** 2); r *= 1 + .16 * n3(np.cos(A_) * 1.3, np.sin(A_) * 1.3, hh * .6, 1.3, 4)
    out_ = -np.cos(A_); r = r + .55 * np.exp(-hh / .33) * (.35 + .65 * np.clip(out_, 0, 1)) * (1 + .5 * np.sin(A_ * 5 + 1)); r = r + .022 * np.sin(np.sin(A_) * 26 + 2.5 * np.sin(hh * 1.4)) + np.where(inner, 0, bark_h(A_ * .8, H) * .012)
    if inner: r = r * .74 - .015
    x = -.80 - .17 * hh - .035 * hh ** 2 + r * np.cos(A_); y = .03 + .04 * np.sin(hh * 1.3) + r * np.sin(A_); Q = np.stack([x, y, H], -1); bk = np.clip(out_ * 1.6 + .2, 0, 1) * (1 - ss(.5, 1.7, hh + .5 * n3(Q[..., 1], Q[..., 2], Q[..., 0], 1.4, 3))) * (not inner)
    bn = np.clip(.35 + .30 * hh + .35 * n3(Q[..., 1], Q[..., 2], Q[..., 0], 1.1, 3) + (.25 if inner else 0) - .25 * (out_ < 0), 0, 1.); T.add(Q.reshape(-1, 3), grid_f(len(t), NA2)[:, ::-1], np.stack([A_ * .75, H], -1).reshape(-1, 2), .5, bark=bk.ravel(), burn=bn.ravel(), moss=(bk * .8 * (1 - ss(0, .8, hh))).ravel())
shell(T1, False); shell(T2, True)
# ---- 管子：根、枯枝、斷木 ----
def tube(pts, rad, sides=18, bark=1., burn=0., moss=.0, rel=.010, seed=0.):
    P_ = [V3(*p) for p in pts]; n = len(P_); acc = 0; V, U = [], []
    for i, p in enumerate(P_):
        t = nrm(P_[min(i + 1, n - 1)] - P_[max(i - 1, 0)]); s = nrm(np.cross(t, Z if abs(t[2]) < .9 else V3(1, 0, 0))); u = np.cross(s, t); acc += np.linalg.norm(p - P_[i - 1]) if i else 0; an = np.linspace(0, 2 * math.pi, sides + 1); r = rad[i] * (1 + .13 * np.array([noise.noise(Vector((math.cos(q) * 1.4 + seed, math.sin(q) * 1.4, acc * 2.4))) for q in an])) + bark_h(an * max(rad[i], .04) + seed, np.full(sides + 1, acc)) * min(rel, rad[i] * .10)
        V += [p + (s * math.cos(q) + u * math.sin(q)) * r_ for q, r_ in zip(an, r)]; U += [(q * max(rad[i], .04) + seed, acc + seed) for q in an]
    F = _caps_(V, U, n, sides); f = lambda x: np.repeat(np.linspace(*x, n), sides + 1).tolist() + [x[0], x[1]] if isinstance(x, tuple) else x
    T.add(V, F, U, .5, bark=f(bark), burn=f(burn), moss=f(moss))
def _caps_(V, U, n, m):
    F = grid_f(n, m + 1)
    for e in (0, n - 1): st = e * (m + 1); V.append(np.mean(V[st:st + m], axis=0)); U.append((.1, .1)); c = len(V) - 1; F = np.vstack([F, [[c, st + j + (1 if e == 0 else 0), st + j + (0 if e == 0 else 1), -1] for j in range(m)]])
    return F
Rn = random.Random(5)
for k, (t0, h) in enumerate(LOB + [(2.95, .4), (3.35, .45)]):       # 根：貼地、半埋、尾端鑽進土裡
    L = Rn.uniform(1.5, 2.7) * (1.15 if h > .5 else .85); r0 = .17 + .16 * h; d = t0; p = V3(math.cos(t0) * .95, math.sin(t0) * .95, 0) + (V3(-.45, 0, 0) if k > 6 else 0); pts, rad = [], []; n = 34
    for i in range(n): s = i / (n - 1); r = r0 * (1 - s) ** .8 + .018; pts.append((p[0], p[1], r * (.22 - .75 * s ** 2) + .02 * math.sin(s * 11 + k))); rad.append(r); d += .10 * math.sin(s * 7 + k * 2) + Rn.uniform(-.05, .05); p = p + V3(math.cos(d), math.sin(d), 0) * L / n
    tube(pts, rad, 26, 1. if k <= 6 else .6, 0. if k <= 6 else .45, .48, .014, k * 1.3)
    if h > .4:
        i = int(n * .45); q = V3(*pts[i]); e = d + Rn.choice((-.8, .8)); pp, rr = [], []
        for j in range(18): s = j / 17; r = rad[i] * .62 * (1 - s) ** .8 + .012; pp.append((q[0], q[1], r * (.1 - .9 * s * s))); rr.append(r); q = q + V3(math.cos(e), math.sin(e), 0) * L * .42 / 18; e += Rn.uniform(-.09, .09)
        tube(pp, rr, 16, 1., 0., .45, .010, k + .5)
def dead(p, d, L, r, lv=0, burn=.8):       # 枯枝：彎折、分叉、尾端斷掉
    p, d = V3(*p), nrm(V3(*d)); n = max(6, int(L / .07)); pts, rad = [p.copy()], [r]; kink = V3(0, 0, 0)
    for i in range(1, n):
        if i % max(3, n // 5) == 0: kink = V3(*(Rn.gauss(0, .16) for _ in range(3))) + Z * .03
        d = nrm(d + kink * .30 + V3(*(Rn.gauss(0, .03) for _ in range(3)))); p = p + d * L / n; pts.append(p.copy()); rad.append(r * (1 - .78 * i / n) + .003)
        if lv < 3 and i > n * .22 and Rn.random() < (.16 if lv == 0 else .13): s = nrm(np.cross(d, V3(*(Rn.gauss(0, 1) for _ in range(3))))); dead(p, d * .62 + s * .85 + Z * .10, L * Rn.uniform(.30, .52), rad[-1] * .66, lv + 1, burn)
    tube(pts, rad, 12 if lv == 0 else 8 if lv == 1 else 6, 0., (burn, burn * .75), 0., .006, Rn.uniform(0, 9))
dead((-.30, .10, 3.45), (-1, .10, .42), 3.3, .150); dead((-.25, -.35, 3.75), (-.85, -.50, .75), 2.8, .125); dead((-.30, .45, 3.9), (-.8, .60, .7), 2.2, .10); dead((-1.55, .28, 3.05), (-.35, .30, 1), 1.05, .075, 1, 1.); dead((-1.42, -.40, 2.55), (-.8, -.5, .45), .95, .07, 1, 1.)
for x, y, rz, L, r in ((-2.9, -1.1, .5, 1.7, .13), (-2.3, 1.7, 2.2, 1.15, .10), (-3.5, .7, -.5, .8, .08), (-1.7, -2.3, 1.2, .7, .07)):       # 落在地上的焦木
    pts = [(x + math.cos(rz) * L * (s - .5), y + math.sin(rz) * L * (s - .5) + .05 * math.sin(s * 5), r * .55 + .03 * math.sin(s * 4)) for s in np.linspace(0, 1, 22)]; tube(pts, [r * (1 - .25 * s) for s in np.linspace(0, 1, 22)], 18, .25, .75, .25, .010, x)
for _ in range(46):       # 碎木片
    q, r_ = Rn.uniform(0, 6.28), Rn.uniform(.2, 2.4); c = V3(-1.9 + math.cos(q) * r_, math.sin(q) * r_, .012); rz = Rn.uniform(0, 3.14); L = Rn.uniform(.10, .42); d = V3(math.cos(rz), math.sin(rz), Rn.uniform(-.03, .10)); w = Rn.uniform(.012, .04); s = V3(-d[1], d[0], 0); h = Rn.uniform(.008, .02); V = [c - d * L / 2 - s * w * .3, c - d * L / 2 + s * w, c + d * L / 2 + s * w * .25, c + d * L * .56, c + d * L * .3 - s * w]; V = V + [v + Z * h for v in V]; T.add(V, [[5, 6, 7, 9], [7, 8, 9, -1], [0, 1, 6, 5], [1, 2, 7, 6], [2, 3, 8, 7], [3, 4, 9, 8], [4, 0, 5, 9]], [(v[0] * 1., v[1] * 1.) for v in V], .5, bark=0., burn=Rn.choice((.1, .3, .9, 1.)), moss=0.)
C = finish([(T, None)], 'A2_BOLT')
# ---- 樹冠：沿用掃描葉大樹，抬高、轉向，主幹那一段拿掉 ----
with bpy.data.libraries.load(BS + 'broadleaf_J_wa1.blend', link=False) as (s_, d_): d_.objects = [n for n in s_.objects if n.startswith(('Limb', 'Twigs', 'Leaves')) and n != 'Limb0']
for o in d_.objects: o.name = 'BOLT_' + o.name; C.objects.link(o); o.rotation_euler.z = math.pi * .98; o.scale = (1.0, 1.0, .94); o.location = (.42, .05, 2.25)
def thin(o, test):       # 劈掉的那一側下層沒有枝葉，枯枝才露得出來
    import bmesh
    bpy.context.view_layer.update(); M = np.array(o.matrix_world); me = o.data; n = len(me.vertices); V = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; k = test(V)
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.flatnonzero(k)], context='VERTS'); bm.to_mesh(me); bm.free()
low = lambda V: (V[:, 0] < -.9) & (V[:, 2] < 6.6 + .35 * np.sin(V[:, 1] * 2.1) + .25 * np.sin(V[:, 0] * 3.3)) & (np.abs(V[:, 1]) < 5.5)
for o in d_.objects:
    if 'Leaves' in o.name or 'Twigs' in o.name: thin(o, low)
for mt in {s.material for o in d_.objects if 'Leaves' in o.name for s in o.material_slots}:       # 葉色跟場景其他大樹一致
    b = next(n for n in mt.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); L = b.inputs['Base Color'].links
    if L: src = L[0].from_socket; h = mt.node_tree.nodes.new('ShaderNodeHueSaturation'); h.inputs['Hue'].default_value = .466; h.inputs['Saturation'].default_value = .95; h.inputs['Value'].default_value = .95; mt.node_tree.links.new(src, h.inputs['Color']); mt.node_tree.links.new(h.outputs[0], b.inputs['Base Color'])
bpy.ops.wm.save_as_mainfile(filepath=AD + 'A2_BOLT.blend')
if 'shot' in sys.argv:
    import hk; hk.HD = AD; hk.studio([('bolt_front', (-3.5, -21, 1.7), (0, 0, 5.4), 30, (1240, 830)), ('bolt_near', (-4.6, -6.0, 1.7), (-.45, 0, 1.95), 30, (1240, 830)), ('bolt_cut', (-6.3, 1.6, 1.7), (-.4, 0, 2.1), 32, (1240, 830))])
