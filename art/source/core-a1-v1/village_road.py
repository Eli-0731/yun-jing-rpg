# ---- 12/05 土路（核心組）：有車轍、路拱、腳印坑、碎石、半埋的石板，邊緣被草咬進來。疊在 Ground 上面一層細網格 ----
#   由 a1_village.py exec 進來；單獨測試：blender -b village/A1_village.blend -P village_road.py -- road=X1,E1,N1
import bpy, math, random, sys, time
import numpy as np
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree
sys.path.insert(0, 'D:/chengtian/4-素材與快取/material-kit')
import ct_mats as K
_rt0 = time.time(); RR = random.Random(1205); _TEST = 'VIEWS' not in globals()
if _TEST:
    _s = open('D:/chengtian/4-素材與快取/bark-sample/a1_plan.py', encoding='utf-8').read(); _g = {'math': math}; exec(_s[_s.index('# ---------------- 平面配置'):_s.index('# ---------------- 地形')], _g)
    for k_ in ('ROAD_MAIN', 'LANE_HOME', 'PATH_WEST', 'PATH_EAST', 'PATH_NORTH', 'PATH_HERB', 'FOOTPATHS', 'CREEK', 'CHANNEL', 'PLAZA_C', 'PLAZA_R', 'YARD_C', 'YARD_R', 'HOUSES'): globals()[k_] = _g[k_]
    sc = bpy.context.scene
    _gs = open('D:/chengtian/4-素材與快取/a1-scene/village_ground.py', encoding='utf-8').read(); exec(_gs[_gs.index('def scatter('):_gs.index('def pick(')])
RD = [(ROAD_MAIN, 3.0, 1), (LANE_HOME, 2.4, .8), (PATH_WEST, 2.0, .6), (PATH_EAST, 2.5, .7), (PATH_NORTH, 2.3, .5), (PATH_HERB, 2.2, .3)] + [(f, .95, 0) for f in FOOTPATHS]


def vn(x, y, f, seed, oc=4, g=.5):      # 快速數值雜訊（−1…1）
    out = np.zeros_like(x); a, t = 1., 0.
    for k in range(oc):
        u, v = x * f + seed * 17.3 + k * 5.1, y * f + seed * 9.7; i, j = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64); p, q = u - i, v - j; p = p * p * (3 - 2 * p); q = q * q * (3 - 2 * q)
        def h(i, j):
            n = (i * 374761393 + j * 668265263 + int(seed * 1013) + k * 7919) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffff) / 32767.5 - 1
        out += a * ((h(i, j) * (1 - p) + h(i + 1, j) * p) * (1 - q) + (h(i, j + 1) * (1 - p) + h(i + 1, j + 1) * p) * q); t += a; a *= g; f *= 2.03
    return out / t


def sst(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def pd(x, y, P):      # 到折線的帶正負號距離、沿線長度
    best = np.full(x.shape, 1e9); sg = np.zeros_like(x); sl = np.zeros_like(x); acc = 0
    for a, b in zip(P[:-1], P[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy); t = np.clip(((x - a[0]) * dx + (y - a[1]) * dy) / L ** 2, 0, 1); ex, ey = x - a[0] - t * dx, y - a[1] - t * dy; d = np.hypot(ex, ey); m = d < best
        best = np.where(m, d, best); sg = np.where(m, np.sign(dx * ey - dy * ex), sg); sl = np.where(m, acc + t * L, sl); acc += L
    return best, sg, sl


# 網格：只留路、演武場附近的格子
ST = .075; XS = np.arange(-78, 70, ST); YS = np.arange(-206, 72, ST)
gob = bpy.data.objects['Ground']; _me = gob.data; GT = BVHTree.FromPolygons([v.co.copy() for v in _me.vertices], [tuple(p.vertices) for p in _me.polygons])
def gz(x, y):
    h = GT.ray_cast(Vector((x, y, 60)), Vector((0, 0, -1))); return h[0].z if h[0] else 0.
CX, CY = np.meshgrid(XS[::8], YS[::8], indexing='ij'); near = np.zeros(CX.shape, bool)
def edge_in(x, y):      # 正＝在路裡（公尺），已含不規則邊緣；同時給車轍座標
    e = np.full(x.shape, -9.); u = np.zeros_like(x); w = np.zeros_like(x); c = np.zeros_like(x); sl = np.zeros_like(x)
    for k, (P, hw, cart) in enumerate(RD):
        d, sg, s = pd(x, y, P); v = hw - d; m = v > e; e = np.where(m, v, e); u = np.where(m, d * sg, u); w = np.where(m, hw, w); c = np.where(m, cart, c); sl = np.where(m, s + k * 300, sl)
    dy = YARD_R + .3 - np.hypot(x - YARD_C[0], y - YARD_C[1]); m = dy > e; e = np.where(m, dy, e); c = np.where(m, 0, c); w = np.where(m, 9, w)
    e = e + .42 * vn(x, y, .55, 3, 4, .55) + .10 * vn(x, y, 3.1, 4, 3)
    dp = np.hypot(x - PLAZA_C[0], y - PLAZA_C[1]) - 23.6; e = np.minimum(e, dp + .3 * vn(x, y, 1.2, 6, 3))
    cd, _, _ = pd(x, y, CREEK); e = np.where(cd < 6.6, np.minimum(e, (cd - 6.3)), e); return e, u, w, c, sl, dp
E_, *_r = edge_in(CX, CY); ii, jj = np.nonzero(E_ > -1.2)
vid = -np.ones((len(XS) + 9, len(YS) + 9), np.int64); cell = np.zeros((len(XS), len(YS)), bool)
for i, j in zip(ii, jj): cell[max(0, i * 8 - 4):i * 8 + 4, max(0, j * 8 - 4):j * 8 + 4] = True
X, Y = np.meshgrid(XS, YS, indexing='ij'); I, J = np.nonzero(cell); x, y = X[I, J], Y[I, J]; e, u, w, c, sl, dp = edge_in(x, y); k = e > -.45; I, J, x, y, e, u, w, c, sl, dp = [a[k] for a in (I, J, x, y, e, u, w, c, sl, dp)]
vid[I, J] = np.arange(len(I)); a = vid[I, J]; b = vid[I + 1, J]; d = vid[I + 1, J + 1]; f = vid[I, J + 1]; m = (b >= 0) & (d >= 0) & (f >= 0); F = np.stack([a[m], b[m], d[m], f[m]], 1)
gzv = np.array([gz(p, q) for p, q in zip(x, y)])
wob = .16 * vn(sl, sl * 0, .16, 11, 3) + .06 * vn(x, y, .9, 12, 2); r1 = np.exp(-((np.abs(u + wob) - .72) / .17) ** 2); rd = np.clip(.75 + .6 * vn(x, y, .23, 13, 3), .15, 1.4); rut = r1 * rd * c
rid = np.exp(-((np.abs(np.abs(u + wob) - .72) - .27) / .10) ** 2) * rd * c; ins = sst(-.1, .55, e); lump = vn(x, y, 1.7, 14, 5, .55); fine = vn(x, y, 9, 15, 3)
hole = np.clip(vn(x, y, 3.6, 16, 2) - .42, 0, 1)      # 腳印、蹄印一樣的小坑
h = .052 * sst(-.28, .22, e) - .05 * (1 - sst(-.45, -.1, e)) + .028 * ins * (1 - np.clip(np.abs(u) / np.maximum(w, .1), 0, 1) ** 2) + ins * (-.062 * rut + .024 * rid + .020 * lump + .0055 * fine - .07 * hole)
z = gzv + h + .006; me = bpy.data.meshes.new('V_RoadSurface'); me.vertices.add(len(x)); me.vertices.foreach_set('co', np.stack([x, y, z], 1).astype(np.float32).ravel()); me.loops.add(len(F) * 4); me.loops.foreach_set('vertex_index', F.ravel().astype(np.int32)); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', (np.arange(len(F)) * 4).astype(np.int32)); me.update(); me.validate()
me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
wet = np.clip(rut * .75 + np.clip(-lump, 0, 1) * .35 + hole * 1.6, 0, 1)
for n_, v_ in (('wet', wet), ('edge', 1 - sst(-.05, .75, e)), ('dry', np.clip(.5 + .5 * lump + .4 * rid, 0, 1))): me.attributes.new(n_, 'FLOAT', 'POINT').data.foreach_set('value', v_.astype(np.float32))
# 材質：暖褐夯土，乾的高處偏淺黃、車轍偏深；細砂粒、小石子、細裂
MR = bpy.data.materials.new('V_RoadEarth'); N, L, B = K.nodes(MR); oc = N.new('ShaderNodeTexCoord').outputs['Object']
def at(n): q = N.new('ShaderNodeAttribute'); q.attribute_name = n; return q.outputs['Fac']
big = K.nz(N, L, .35, 5, .6, None, oc); mid = K.nz(N, L, 2.6, 8, .68, None, oc); gr = K.nz(N, L, 60, 4, .75, None, oc)
col = K.ramp(N, L, K.mth(N, L, 'ADD', K.mth(N, L, 'MULTIPLY', mid, .62), K.mth(N, L, 'MULTIPLY', big, .38)), [(.36, (.070, .046, .025)), (.47, (.125, .085, .045)), (.57, (.185, .132, .074)), (.70, (.275, .205, .122))])
col = K.mix(N, L, 1, col, K.ramp(N, L, gr, [(.32, (.62, .58, .53)), (.5, (1, 1, 1)), (.70, (1.35, 1.32, 1.28))]), 'MULTIPLY')
col = K.mix(N, L, 1, col, K.ramp(N, L, at('wet'), [(0, (1.06, 1.05, 1.03)), (.5, (.72, .68, .63)), (1, (.48, .44, .40))]), 'MULTIPLY'); col = K.mix(N, L, 1, col, K.ramp(N, L, at('dry'), [(.2, (.88, .86, .84)), (.9, (1.16, 1.15, 1.12))]), 'MULTIPLY')
vr = N.new('ShaderNodeTexVoronoi'); vr.inputs['Scale'].default_value = 34; vr.inputs['Randomness'].default_value = 1; L.new(oc, vr.inputs['Vector']); pr = N.new('ShaderNodeSeparateColor'); L.new(vr.outputs['Color'], pr.inputs[0])
pb = K.mth(N, L, 'MULTIPLY', K.ramp(N, L, vr.outputs['Distance'], [(.16, (1,) * 3), (.34, (0,) * 3)]), K.ramp(N, L, pr.outputs[0], [(.45, (0,) * 3), (.50, (1,) * 3)]))      # 嵌在土裡的小石子
col = K.mix(N, L, K.mth(N, L, 'MULTIPLY', pb, .8), col, K.ramp(N, L, pr.outputs[1], [(0, (.10, .078, .05)), (.5, (.21, .17, .115)), (1, (.34, .285, .205))]))
col = K.mix(N, L, K.mth(N, L, 'MULTIPLY', at('edge'), .55), col, K.ramp(N, L, mid, [(.4, (.075, .068, .030)), (.65, (.16, .135, .062))])); L.new(col, B.inputs['Base Color']); B.inputs['Roughness'].default_value = .92; B.inputs['Specular IOR Level'].default_value = .25
fine_ = K.nz(N, L, 14, 8, .72, None, oc); col = K.mix(N, L, 1, col, K.ramp(N, L, fine_, [(.36, (.66, .64, .60)), (.5, (1, 1, 1)), (.66, (1.28, 1.25, 1.20))]), 'MULTIPLY'); L.new(col, B.inputs['Base Color']); n1 = K.bump(N, L, fine_, .8, .018, K.bump(N, L, mid, .8, .05)); n2 = K.bump(N, L, gr, .5, .004, n1); L.new(K.bump(N, L, pb, .8, .008, n2), B.inputs['Normal'])
ob = bpy.data.objects.new('V_RoadSurface', me); sc.collection.objects.link(ob); me.materials.append(MR); print('ROAD', len(x), len(F), round(time.time() - _rt0), flush=True)
# 碎石、半埋石頭、石板：原型＋實例
PM = K.stone('V_RoadPebble', ((.095, .072, .046), (.31, .245, .165)), .05, .0, .0, 180); pc = bpy.data.collections.new('VR_Protos'); SMT = K.stone('V_RoadSlab', ((.080, .066, .048), (.235, .198, .150)), .045, .12, .0, 150)
import bmesh
def mk(nm, sz, seed, sub, mat, flat=0):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); R0 = random.Random(seed); cuts = [(Vector((R0.gauss(0, 1), R0.gauss(0, 1), R0.gauss(0, .8))).normalized(), R0.uniform(.60, .88)) for _ in range(9)]
    for v in bm.verts:
        p = v.co.copy()
        if flat:
            a = math.atan2(p.y, p.x); rr = min(1.15, min(.72 / max(.05, math.cos(a - t)) for t in [6.283 * i / 6 + random.Random(seed * 9 + i).uniform(-.35, .35) for i in range(6)])) ; q = math.hypot(p.x, p.y); s = (q / max(q, abs(p.z), 1e-6)); s = min(1, q * 1.55); p = Vector((math.cos(a) * rr * s, math.sin(a) * rr * s, math.copysign(min(1, abs(p.z) * 2.2 + .05), p.z)))
        else:
            for n_, d_ in cuts:
                t = p.dot(n_) - d_
                if t > 0: p -= n_ * t * .9
        p *= 1 + .06 * noise.noise(p * 2.3 + Vector((seed, 0, 0))) + .025 * noise.noise(p * 7 + Vector((0, seed, 0))); v.co = Vector((p.x * sz[0], p.y * sz[1], p.z * sz[2]))
    ms = bpy.data.meshes.new(nm); bm.to_mesh(ms); bm.free(); o = bpy.data.objects.new(nm, ms); K.set_tv(o, [R0.random()] * len(ms.vertices)); ms.materials.append(mat)
    for p_ in ms.polygons: p_.use_smooth = True
    pc.objects.link(o)
for q in range(10): mk(f'r{q:02d}', (RR.uniform(.8, 1.3), RR.uniform(.7, 1), RR.uniform(.42, .7)), q + 3, 3, PM)
for q in range(10, 18): mk(f'r{q:02d}', (RR.uniform(.85, 1.2), RR.uniform(.75, 1), RR.uniform(.08, .12)), q + 3, 5, SMT, 1)
def zr(px, py): i, j = int(round((px - XS[0]) / ST)), int(round((py - YS[0]) / ST)); v = vid[i, j] if 0 <= i < vid.shape[0] and 0 <= j < vid.shape[1] else -1; return (z[v], v) if v >= 0 else (None, -1)
P_ = []; S_ = []; idx = np.arange(len(x)); rnd = np.random.default_rng(5)
cl = vn(x, y, .8, 21, 3); pw = np.clip(.25 + cl, .03, 1) * (.35 + 1.5 * (1 - sst(.0, .9, e)) + .6 * rid) * (e > -.2); pw /= pw.sum()
for v in rnd.choice(idx, 150000, p=pw): s = RR.uniform(.005, .016) if RR.random() < .86 else RR.uniform(.016, .042); P_.append((x[v] + RR.uniform(-.04, .04), y[v] + RR.uniform(-.04, .04), z[v] + s * .12, RR.uniform(0, 6.28), s, RR.randrange(10)))
ew = ((e > -.25) & (e < .25) & (w < 5)).astype(float); ew *= np.clip(vn(x, y, .33, 22, 3) + .12, 0, 1); ew /= ew.sum(); used = []
for v in rnd.choice(idx, 2600, p=ew):      # 路邊半埋的石頭，一段有一段沒有
    s = RR.uniform(.06, .13) if RR.random() < .75 else RR.uniform(.14, .26)
    if any((x[v] - a_) ** 2 + (y[v] - b_) ** 2 < (s + c_) ** 2 * 1.1 for a_, b_, c_ in used[-500:]): continue
    used.append((x[v], y[v], s)); P_.append((x[v], y[v], gzv[v] + s * .16, RR.uniform(0, 6.28), s, RR.randrange(10)))
sw = (e > .35) * (w < 5) * (np.exp(-np.clip(dp, 0, 99) / 4.2) * 1.0 + .02 * np.clip(vn(x, y, .25, 23, 2) - .1, 0, 1)); sw = sw / sw.sum(); used = []; ns = 0
for v in rnd.choice(idx, 5200, p=sw):      # 靠近廣場：半埋的石板，越遠越少
    s = RR.uniform(.22, .48)
    if any((x[v] - a_) ** 2 + (y[v] - b_) ** 2 < ((s + c_) * .98) ** 2 for a_, b_, c_ in used): continue
    zq = [zr(x[v] + a_ * s * .7, y[v] + b_ * s * .7)[0] for a_, b_ in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    if None in zq or max(zq) - min(zq) > .14: continue
    used.append((x[v], y[v], s)); S_.append((x[v], y[v], (sum(zq) / 4 + z[v]) / 2 - s * .10 + RR.uniform(-.006, .006), RR.uniform(0, 6.28), s, 10 + RR.randrange(8))); ns += 1
so_ = scatter('V_RoadStones', P_ + S_, pc)
rv_ = np.zeros(len(so_.data.vertices) * 3, np.float32); so_.data.attributes['rot'].data.foreach_get('vector', rv_); rv_ = rv_.reshape(-1, 3)
for q, p_ in enumerate(S_):      # 石板順著地面的坡度斜
    k_ = len(P_) + q; d_ = p_[4] * .7; zz_ = lambda a_, b_: zr(a_, b_)[0]; nx_, ny_ = (zz_(p_[0] - d_, p_[1]) - zz_(p_[0] + d_, p_[1])) / (2 * d_), (zz_(p_[0], p_[1] - d_) - zz_(p_[0], p_[1] + d_)) / (2 * d_); c_, s_ = math.cos(p_[3]), math.sin(p_[3]); rv_[k_, 0] = -(-s_ * nx_ + c_ * ny_); rv_[k_, 1] = c_ * nx_ + s_ * ny_
so_.data.attributes['rot'].data.foreach_set('vector', rv_.ravel())
# 草從兩邊伸進來、路中間車轍之間一小撮
gc = bpy.data.collections.get('VG_Protos')
if gc:
    gw = ((e > -.45) & (e < .30)) * np.clip(.45 + vn(x, y, 1.1, 31, 3), 0, 1) + .10 * ((np.abs(u + wob) < .35) & (c > 0) & (e > .4)) * np.clip(vn(x, y, .5, 32, 3) - .05, 0, 1); gw = gw / gw.sum(); T_ = []
    for v in rnd.choice(idx, 30000, p=gw): m_ = e[v] > .3; T_.append((x[v], y[v], z[v] - .012, RR.uniform(0, 6.28), RR.uniform(.45, .75) if m_ else RR.uniform(.7, 1.15), RR.choice((0, 1, 2, 3, 4, 5, 14, 17)) if m_ or RR.random() < .62 else RR.choice((6, 7, 8, 9, 10, 15, 16, 18, 19, 21))))
    scatter('V_RoadGrass', T_, gc)
print('ROADSTONES', len(P_), ns, round(time.time() - _rt0), flush=True)
if _TEST: exec(open('D:/chengtian/4-素材與快取/a1-scene/village_water.py', encoding='utf-8').read())
if _TEST:
    cs = next((a_[5:].split(',') for a_ in sys.argv if a_.startswith('road=')), ['X1']); cl_ = sorted([o for o in bpy.data.objects if o.type == 'CAMERA'], key=lambda o: o.name); order = 'K2,E1,E2,P1,K4,H3,A1,T1,P3,K5,X1,X2,N1'.split(',')
    sc.cycles.samples = 48; sc.cycles.device = 'GPU'; pf = bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type = 'OPTIX'; pf.get_devices()
    for d_ in pf.devices: d_.use = True
    for q in cs: sc.camera = cl_[order.index(q)]; sc.render.filepath = f'D:/chengtian/4-素材與快取/a1-scene/village/road_{q}.png'; bpy.ops.render.render(write_still=True)
