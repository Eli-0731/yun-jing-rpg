# A2 村外官道 GD37 馬具架（工作包 2026-12-21 B，joshsu54）。
#   v002：照放大重畫的參考圖（art/references/GD37/hi）重做，形體和材質在 tack_photo.py、投影在 photo_proj.py。
#   原點：外框底部中心、z = 0；正面 −Y。
#   blender -b -P art/source/a2-road-b/gd_tack.py -- look=<資料夾> tag=r1 [clay|low] [parts=frame,fork] [samples=24] [shots=a,b]
#   blender -b -P art/source/a2-road-b/gd_tack.py -- build
import bpy, bmesh, collections, os, sys, math, random
import numpy as np
from mathutils import Matrix, Vector as V
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'kit')]
import qy_common as Q
import clay_sdf as C
import photo_proj as PP
import scan_mats as SM
import prop_parts as D
import cart_photo as CP
import tack_photo as T
from qy_common import K, arg, AV
SID, VER = 'GD37_TackRack', arg('ver', 'v002'); Q.clear(); only = arg('parts'); on = lambda n: not only or n in only.split(',')
low = 'low' in AV; hi, lo = [], []
co = lambda x: (lambda a: (x.data.vertices.foreach_get('co', a), a.reshape(-1, 3))[1])(np.empty(len(x.data.vertices) * 3, np.float32))


TASSEL = np.array([(95, 128, 34, 144), (95, 160, 24, 168), (95, 195, 24, 204), (90, 250, 24, 268), (95, 282, 24, 298), (95, 305, 22, 314), (90, 335, 22, 353), (95, 358, 18, 367), (95, 385, 22, 412), (95, 447, 32, 466), (95, 475, 28, 488), (95, 500, 30, 515), (90, 525, 20, 537)], float)      # 攤平的毯子圖上，一撮一撮線穗的（根, 尖）
def yarns(name, items, mat, seed=5, rope=False):
    """一根一根的線穗：三角柱，每根貼圖上真的一撮線；rope＝麻繩散開的麻絲，整根取繩子貼圖上的一點。"""
    r = np.random.default_rng(seed); X, fs, px, ax, fu, sid = [], [], [], [], [], []
    for it in items:
        kt = r.integers(len(TASSEL)); k = TASSEL[kt]; e = k[2:] - k[:2]; sid += [len(sid) // (3 * len(it)) + 1] * (3 * len(it)); e2 = np.array((-e[1], e[0])) / np.hypot(*e); n, m = len(X), len(it); q = [np.array(a, float) for a, _ in it]; ro = r.uniform(0, 2)
        for i, (_, w) in enumerate(it):
            d = q[min(i + 1, m - 1)] - q[max(i - 1, 0)]; d /= np.linalg.norm(d); u = np.cross(d, (.3, 1., .1)); u /= np.linalg.norm(u); v = np.cross(d, u)
            for t in (0, 2.094, 4.189): ax.append((u * math.cos(t + ro) + v * math.sin(t + ro)) * w); X.append(q[i] + ax[-1]); fu.append((kt, .08 + .84 * i / (m - 1), .5 + .4 * math.cos(t))); px.append((*(k[:2] + e * (.08 + .84 * i / (m - 1)) + e2 * 4 * math.cos(t)), 0))
        fs += [(n + 3 * i + k_, n + 3 * i + (k_ + 1) % 3, n + 3 * i + 3 + (k_ + 1) % 3, n + 3 * i + 3 + k_) for i in range(m - 1) for k_ in range(3)] + [(n + 3 * m - 3, n + 3 * m - 2, n + 3 * m - 1)]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(a) for a in X], [], fs); me.materials.append(mat); me.attributes.new('ax', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.array(ax, np.float32).ravel()); me.attributes.new('fu', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.array(fu, np.float32).ravel()); me.attributes.new('sid', 'INT', 'POINT').data.foreach_set('value', np.array(sid, np.int32)); b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); me.polygons.foreach_set('use_smooth', [True] * len(fs))
    if rope: me.uv_layers.new(name='GUV').data.foreach_set('uv', [q for _ in items for t in [(r.random(), r.random() * .2)] for _ in range((len(items[0]) - 1) * 12 + 3) for q in t])
    else: me.attributes.new('f0', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.array(px, np.float32).ravel()); me.attributes.new('w0', 'FLOAT', 'POINT').data.foreach_set('value', np.ones(len(px), np.float32)); me.attributes.new('mo', 'FLOAT', 'POINT').data.foreach_set('value', np.ones(len(px), np.float32))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def ropes(mat, nu=6):
    """繩子：粗細跟 GD35 的不同，貼圖沿繩長的座標照比例放大，股紋才不會被拉長。"""
    o = []
    for k, (p, r) in T.rope_paths().items():
        p = p + p[:1] if k[:4] in ('Coil', 'Wrap', 'Knot') else p; x = SM.cord('GD37_Rope' + (k if k.startswith('Bind') else k.rstrip('0123456789')), p, r, mat, 5 if k.startswith('Bind') else nu, {'C': .021, 'W': .024, 'K': .010, 'B': .0125}.get(k[0], .018)); u = x.data.uv_layers['GUV'].data; a = np.empty(len(u) * 2, np.float32); u.foreach_get('uv', a); a = a.reshape(-1, 2); a[:, 1] *= CP.RR / r; u.foreach_set('uv', a.ravel()); o.append(x)
    rd = random.Random(6); it = []
    for k, n in (('End0', 30), ('End1', 24)):                                            # 繩尾散開的麻絲
        p, r = T.rope_paths()[k]; e = V(p[-1]); d = (e - V(p[-2])).normalized()
        for i in range(n): a = i * 2.4; m = math.sqrt((i + .5) / n); q = V((math.cos(a), math.sin(a), 0)) * r * m; L = rd.uniform(.022, .040); g = V((math.cos(a), math.sin(a), 0)) * r * m * rd.uniform(.35, .95); it.append([(e + q * .8 - d * .006, .0021), (e + q + g * .6 + d * L * .5, .0019), (e + q + g + d * L, .0013)])
    o.append(yarns('GD37_RopeFray', it, mat, rope=True)); return o


def worn(N, L, c, h, M):
    """舊毯子：花帶的淺色線磨得斷斷續續、整塊帶一點土色（參考圖正面那條花帶幾乎褪掉一半）。"""
    P = N.new('ShaderNodeNewGeometry').outputs['Position']; cl = lambda x: M('MINIMUM', M('MAXIMUM', x, 0.), 1.)
    def tex(s, d): n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = s; n.inputs['Detail'].default_value = d; L.new(P, n.inputs['Vector']); return n.outputs['Fac']
    li = cl(M('MULTIPLY', M('SUBTRACT', SM._lum(N, L, c), .10), 5.5)); flat = cl(M('ADD', SM._attr(N, 'w0'), SM._attr(N, 'w1'))); k = M('MULTIPLY', M('MULTIPLY', li, flat), cl(M('ADD', M('MULTIPLY', M('SUBTRACT', tex(26, 5), .36), 2.6), .12))); c = K.mix(N, L, M('MULTIPLY', k, .78), c, (.070, .068, .072)); return K.mix(N, L, M('MULTIPLY', flat, cl(M('ADD', M('MULTIPLY', M('SUBTRACT', tex(7, 3), .42), 2.2), .15))), c, (1.02, .88, .75), 'MULTIPLY'), h


V4 = {k: T.slots(*n) for k, n in (('W', T.WOODPIC), ('L', T.LEAPIC), ('C', T.BLK), ('I', T.IRPIC))}
def deep(g, m=.22): return lambda N, L, c, h, M: (K.mix(N, L, 1, c, M('POWER', M('DIVIDE', M('MAXIMUM', SM._lum(N, L, c), .004), m), g - 1), 'MULTIPLY'), h)      # 明暗拉開一點、顏色不變，裂縫才深
def tinted(f):
    """再乘上每個頂點自己的調色值（tn）：同一張圖，木腿、泥巴、頂塊在參考圖上深淺不一樣。"""
    def g(N, L, c, h, M): c, h = f(N, L, c, h, M); a = N.new('ShaderNodeAttribute'); a.attribute_name = 'tn'; return K.mix(N, L, 1, c, a.outputs['Vector'], 'MULTIPLY'), h
    return g
TN = {'Block': (1., .96, .86), 'ForkHandle': (1.20, 1.22, 1.20), 'ForkTineL': (1.1, 1.1, 1.1), 'ForkTineM': (1.1, 1.1, 1.1), 'ForkTineR': (1.1, 1.1, 1.1), 'SaddleFlap': (1., 1.08, 1.16), 'SaddlePad': (.62, .60, .62), 'ReinC': (.54, .52, .54), 'ReinE': (.80, .78, .78), 'ReinA': (.92, .85, .81), 'ReinB': (.85, .80, .80), 'ReinD': (1.1, 1.12, 1.1)}
def tint(o):
    """量參考圖跟試拍的中位色算出來的倍率：木腿上半暗一點、腳邊的泥再淡一點，每圈韁繩深淺不同。"""
    k = o.name.split('.')[0]; a = np.ones((len(o.data.vertices), 3), np.float32) * np.array(TN.get(k, (1, 1, 1)))
    if k[:3] == 'Leg': z = co(o)[:, 2:3]; t = np.clip((z - .15) / .16, 0, 1); t = t * t * (3 - 2 * t); a = np.array((.92, .97, .98)) * (1 - t) + np.array((.88, .86, .77)) * t
    o.data.attributes.new('tn', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', a.astype(np.float32).ravel())
MT = lambda n, k, g, r, b, d, e=None, sat=1.: T.material('GD_Tack' + n, V4[k], gain=g, rough=r, bump=b, dist=d, extra=e, sat=sat)
WOOD = MT('Wood', 'W', (.66, .61, .60), (.72, .97), .7, .0013, tinted(deep(1.28))); LEA = MT('Leather', 'L', (.60, .50, .46), (.52, .86), .7, .0012, tinted(deep(1.28, .15))); STR = MT('Strap', 'L', (.62, .60, .62), (.50, .84), .7, .0012); REI = MT('Rein', 'L', (.62, .60, .62), (.50, .84), .7, .0012, tinted(deep(1.18, .12))); CLO = MT('Cloth', 'C', (.67, .66, .67), (.95, 1.), 1., .0016, worn); FRI = MT('Fringe', 'C', (1.15, 1.10, 1.10), (.95, 1.), .4, .0006); IRO = MT('Iron', 'I', (.66, .615, .60), (.50, .85), .8, .0010, None, .72); ROPE = CP.rope_mat((1.82, 1.93, 1.89), 'GD_TackRope', 1.1)
SET = (('frame', T.frame, WOOD, 'W'), ('fork', T.fork, WOOD, 'W'), ('saddle', T.saddle, LEA, 'L'), ('blanket', T.blanket, CLO, 'C'), ('straps', T.straps, STR, 'L'), ('reins', T.reins, REI, 'L'), ('stirrups', T.stirrups, IRO, 'I'), ('buckles', T.buckles, IRO, 'I')); STRAND = []
for n, f, m, k in SET:
    if on(n): hi += [] if low else f(True, m, V4[k]); lo += f(False)
[tint(x) for x in hi if x.data.materials[0] in (WOOD, LEA, REI)]
if on('ropes'): STRAND += ropes(ROPE)
if on('blanket'): STRAND.append(yarns('GD37_Fringe', T.fringe(), FRI))
A = np.concatenate([co(x) for x in lo + STRAND]); cnt = {}
for x in lo + STRAND: k = x.name.split('.')[0]; cnt[k] = cnt.get(k, 0) + Q.tris(x)
S3 = A.max(0) - A.min(0); OFF = np.array(((A[:, 0].max() + A[:, 0].min()) / 2, (A[:, 1].max() + A[:, 1].min()) / 2, A[:, 2].min())); print('GD SIZE', SID, (A.max(0) - A.min(0)).round(3), A.min(0).round(3), A.max(0).round(3), 'LOW', sum(cnt.values()), cnt, 'HI', sum(len(x.data.polygons) for x in hi), flush=True)
look = arg('look')
if look:
    os.makedirs(look, exist_ok=True); tag = arg('tag', 'r1')
    [bpy.data.objects.remove(x) for x in (hi if low else lo)]
    if low or 'clay' in AV: Q.clay()
    Q.stage(wall=False, samples=int(arg('samples', 24)), sun=tuple(map(float, arg('sun', '46,10,-32').split(',')))); only = arg('shots'); m, B = .62, 1.30; D_ = B * 9; w = 36 * D_ / (B * 1.03); rs = (1200, 1180); cx = .035
    SH = [('tvfront', (cx, -D_, m), (cx, 0, m), w, rs), ('tvside', (-D_, 0, m), (0, 0, m), w, rs), ('tvback', (cx, D_, m), (cx, 0, m), w, rs), ('tvright', (D_, 0, m), (0, 0, m), w, rs), ('ref34', (-1.45, -2.3, 1.55), (.03, 0, .58), 50, (1200, 1080)), ('back34', (1.45, 2.3, 1.55), (.03, 0, .58), 50, (1200, 1080)), ('feet', (-1.15, -1.0, .55), (-.40, 0, .20), 50, (1200, 900)), ('apex', (-1.05, -.85, 1.35), (-.42, 0, .92), 55, (1200, 900)), ('fork', (.75, -1.25, 1.35), (.42, -.05, 1.0), 55, (1000, 1100)),
          ('saddle', (-.75, -1.25, 1.45), (0, 0, .95), 52, (1200, 900)), ('blanket', (.55, -1.25, .85), (.02, -.15, .72), 52, (1200, 900)), ('reins', (-.62, -1.1, .85), (-.30, -.15, .62), 58, (1000, 1200)), ('coil', (.62, -1.05, .85), (.33, -.15, .70), 58, (1000, 1200)), ('stirrup', (-.35, -1.0, .75), (-.05, -.2, .60), 52, (1200, 1100)), ('backs', (.35, 1.25, .95), (-.02, .1, .78), 52, (1200, 1000)), ('top', (0, -.65, 1.95), (0, 0, 1.0), 48, (1200, 1000)), ('endl', (-D_, 0, .85), (0, 0, .85), w * 2.1, (1100, 1200)), ('endr', (D_, 0, .85), (0, 0, .85), w * 2.1, (1100, 1200)), ('end34', (-1.35, -.75, 1.10), (-.12, 0, .84), 62, (1200, 1000)), ('under', (-.95, -.85, .30), (-.05, 0, .80), 58, (1200, 1000))]
    for n, a, b, l, r_ in SH:
        if (n in only.split(',')) if only else n in ('tvfront', 'tvside', 'tvback', 'ref34'): Q.shoot(os.path.join(look, f'{SID}_{n}_{tag}.png'), a, b, l, r_)


# ---------- 烘焙、輸出 ----------
def view_share(objs, blockers, n=36):
    """每一片朝外看出去，有多少方向沒被擋住（只算比水平低 17 度以上的方向，玩家看得到的）。拿來決定貼圖給多大。"""
    from mathutils.bvhtree import BVHTree
    X, P, k = [], [], 0
    for x in blockers: c = co(x); X += [tuple(q) for q in c]; P += [tuple(k + v for v in p.vertices) for p in x.data.polygons]; k += len(c)
    B = BVHTree.FromPolygons([V(q) for q in X], P); g = np.arange(n * 2) + .5; ph, th = np.arccos(1 - g / n), np.pi * (1 + 5 ** .5) * g; D_ = [V(q) for q in np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1).tolist()]; o = []
    for x in objs:
        r = np.zeros(len(x.data.polygons))
        for i, p in enumerate(x.data.polygons):
            c, m = p.center + p.normal * .0015, p.normal; h = [d for d in D_ if d.dot(m) > .05]; r[i] = sum(d.z > -.30 and B.ray_cast(c, d, 1.2)[0] is None for d in h) / max(1, len(h))
        o.append(r)
    return o
if 'build' in AV:
    [x.data.transform(Matrix.Translation(V(tuple(-OFF)))) for x in hi + lo + STRAND]; bpy.context.view_layer.update()
    FR = [x for x in STRAND if x.name in ('GD37_Fringe', 'GD37_RopeFray')]; RO = [x for x in STRAND if x not in FR]; WD = {'Beam', 'Block', 'Rail', 'Peg', 'Rod', 'LegLF', 'LegLB', 'LegRF', 'LegRB', 'CrossL', 'CrossLT', 'CrossR', 'CrossRT', 'ForkHandle', 'ForkTineL', 'ForkTineM', 'ForkTineR'}; wood = lambda x: x.name.split('.')[0] in WD
    for x, r in zip(lo, view_share(lo, lo + RO)):                                        # 看不太到的那幾面（毯子裡層、座墊底下）貼圖縮小，省下來的給看得到的
        dn = np.empty(len(r), np.float32); at = x.data.attributes['dn'].data; at.foreach_get('value', dn); ar = np.array([p.area for p in x.data.polygons]); f = {q: float(np.clip(math.sqrt((r * ar)[dn == q].sum() / ar[dn == q].sum() / .42), .30, 1.)) for q in np.unique(dn)}; at.foreach_set('value', np.array([.15 if p.normal.z < -.9 and p.center.z < .006 else f[q] for q, p in zip(dn, x.data.polygons)], np.float32)); print('SHARE', x.name, {round(float(q), 2): round(w, 2) for q, w in f.items()}, flush=True)
    # 樣本：一段拉直的繩子（所有繩子共用）、十三撮線穗的照片條（所有線穗共用）
    KR = 1.5; sr_hi = CP.rope_swatch(ROPE, KR); sr = sr_hi.copy(); sr.data = sr_hi.data.copy(); bpy.context.scene.collection.objects.link(sr); g = sr.data.uv_layers['GUV']; g.name = 'NUV'; a = np.empty(len(g.data) * 2, np.float32); g.data.foreach_get('uv', a); a = a.reshape(-1, 2) * (2 * math.pi * CP.RR * KR, KR); g.data.foreach_set('uv', a.ravel().astype(np.float32))
    W_, L_ = .0095, .068; me = bpy.data.meshes.new('FringeSwatch'); me.from_pydata([(k * .02 + c * W_ - .13, 1., -3 + a * L_) for k in range(len(TASSEL)) for a, c in ((0, 0), (0, 1), (1, 1), (1, 0))], [], [tuple(range(4 * k, 4 * k + 4)) for k in range(len(TASSEL))]); sf_hi = bpy.data.objects.new('FringeSwatch', me); bpy.context.scene.collection.objects.link(sf_hi); me.uv_layers.new(name='NUV').data.foreach_set('uv', [q for k in range(len(TASSEL)) for a, c in ((0, 0), (0, 1), (1, 1), (1, 0)) for q in (c * W_, a * L_)]); sf = sf_hi.copy(); sf.data = me.copy(); bpy.context.scene.collection.objects.link(sf)
    px = [(*(k[:2] + (k[2:] - k[:2]) * a + np.array((-(k[3] - k[1]), k[2] - k[0])) / np.hypot(*(k[2:] - k[:2])) * (c - .5) * 10), 0) for k in TASSEL for a, c in ((0, 0), (0, 1), (1, 1), (1, 0))]; me.attributes.new('f0', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.array(px, np.float32).ravel()); [me.attributes.new(q, 'FLOAT', 'POINT').data.foreach_set('value', np.ones(len(px), np.float32)) for q in ('w0', 'mo')]; me.materials.append(FRI); sf.data.attributes.new('fs', 'INT', 'FACE').data.foreach_set('value', list(range(1, len(TASSEL) + 1)))
    for x in (sr, sf): x.data.attributes.new('gk', 'INT', 'FACE').data.foreach_set('value', [1] * len(x.data.polygons)); x.data.attributes.new('dn', 'FLOAT', 'FACE').data.foreach_set('value', [1.] * len(x.data.polygons))
    names = D.tag_parts([*lo, *STRAND, sr, sf]); grid = lambda k: V((2. * (int(k) % 8), 2. * (int(k) // 8), 0)); HW, HT, LW, LT = ([x for x in q if wood(x) == w] for q, w in ((hi, True), (hi, False), (lo, True), (lo, False))); HW, HT, LW, LT = HW + [sr_hi], HT + [sf_hi], Q.join(LW + [sr], 'GD37_Wood'), Q.join(LT + [sf], 'GD37_Tack')
    for x in (LW, LT): u = x.data.uv_layers.new(name='UVMap'); x.data.uv_layers.active = u; u.active_render = True
    def unwrap(o):
        """照格子攤平的整片直接用（NUV，公尺）；端面、碎面自動攤；最後照看得到多少縮放。"""
        me = o.data; b = bmesh.from_edit_mesh(me); G = b.faces.layers.int['gk']; [f.select_set(f[G] == 0) for f in b.faces]; bmesh.update_edit_mesh(me); bpy.ops.uv.smart_project(angle_limit=math.radians(72), island_margin=.002, area_weight=.7, scale_to_bounds=False); b = bmesh.from_edit_mesh(me); G, N_, U_ = b.faces.layers.int['gk'], b.loops.layers.uv['NUV'], b.loops.layers.uv['UVMap']
        for f in b.faces:
            f.select_set(True)
            if f[G]:
                for l in f.loops: l[U_].uv = l[N_].uv
        bmesh.update_edit_mesh(me); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); b = bmesh.from_edit_mesh(me); DN, U_ = b.faces.layers.float['dn'], b.loops.layers.uv['UVMap']
        for f in b.faces:
            for l in f.loops: l[U_].uv = l[U_].uv * f[DN]
        bmesh.update_edit_mesh(me)
    EXT = {'Stirrup': .009, 'ReinKeep': .0035} | dict.fromkeys(('SaddleFlap', 'BlanketBase', 'BlanketMain', 'BlanketCapF', 'BlanketCapB', 'BlanketEndL', 'BlanketEndR', 'Buckle'), .013) | dict.fromkeys(WD, .009)
    def reach(H_, ids):
        """每種零件從多遠開始往回打：低模跟高模差得多的布、皮要遠一點，小扣環要近一點（一個一個量過）。"""
        g = collections.defaultdict(set); [g[EXT.get(names[j], .0055)].add(j) for j in ids]; return [([x for x in H_ if names.index(x.name.split('.')[0]) in j], j, e) for e, j in sorted(g.items())]
    def bake(objs, base, size, **k):
        o = objs[0]; H_, other = (HW, LT) if o == LW else (HT, LW); other.hide_render = True; o.hide_render = False; X0 = co(o).copy(); c = np.empty(len(X0), np.float32); o.data.attributes['cid'].data.foreach_get('value', c); sh = np.array([grid(round(q)) for q in c], np.float32); st = {'apart': False}
        def pre(typ):                                                                    # 顏色、法線、粗糙度：每種零件拉開兩公尺再烘；接觸陰影要擺在一起烘
            w = typ != 'AO'
            if w == st['apart']: return
            st['apart'] = w; o.data.vertices.foreach_set('co', (X0 + sh * w).ravel()); o.data.update(); [setattr(x, 'location', grid(names.index(x.name.split('.')[0])) * w) for x in H_]; bpy.context.view_layer.update()
        m = C.bake_hi(H_, o, base, size, ext=.0055, unwrap=unwrap, pre=pre, sets=reach(H_, {round(float(q)) for q in np.unique(c)})); pre('AO'); other.hide_render = False; return m
    Q.bake_atlas = bake; Q.tri_ngons = lambda objs: None; Q.apply_mods = lambda objs: None; Q.flatten = lambda objs, n: objs[0]
    def uvm(x): u = x.data.uv_layers.get('UVMap') or x.data.uv_layers.new(name='UVMap'); x.data.uv_layers.active = u; return u.data
    def quad_uv(target, at): t = target.data; a = np.zeros(len(t.polygons), np.int32); t.attributes[at].data.foreach_get('value', a); u = t.uv_layers['UVMap'].data; return {int(a[p.index]): [u[l].uv.copy() for l in p.loop_indices] for p in t.polygons if a[p.index] > 0}
    def swatch(target):
        """繩子樣本攤成的長方形，排進貼圖以後只有旋轉、縮放、平移：回傳 (繞一圈 0–1, 沿繩公尺) → 貼圖座標。"""
        t = target.data; a = np.zeros(len(t.polygons), np.int32); t.attributes['sw'].data.foreach_get('value', a); l = np.array([i for p in t.polygons if a[p.index] > 0 for i in p.loop_indices]); g = lambda n: (lambda q: (t.uv_layers[n].data.foreach_get('uv', q), q.reshape(-1, 2)[l])[1])(np.empty(len(t.loops) * 2, np.float32)); N_ = g('NUV'); M = np.linalg.lstsq(np.c_[N_, np.ones(len(N_))], g('UVMap'), rcond=None)[0]; w, h = N_.max(0); print('SWATCH', N_.max(0).round(3), '對不齊', float(np.abs(np.c_[N_, np.ones(len(N_))] @ M - g('UVMap')).max()), flush=True)
        return lambda u, y: np.c_[np.asarray(u) * w, np.clip(np.asarray(y) * KR, 0, h), np.ones(len(u))] @ M
    def lay_rope(so, target):                                                            # 每一節繩子照自己在繩上的位置，到樣本上取同一段；花紋每 per 公尺重複一次
        u = uvm(so); G = so.data.uv_layers['GUV'].data; g = np.empty(len(G) * 2, np.float32); G.foreach_get('uv', g); g = g.reshape(-1, 2).astype(float); y0 = np.repeat(np.minimum.reduceat(g[:, 1], np.arange(0, len(g), 4)), 4); u.foreach_set('uv', swatch(target)(g[:, 0], y0 % ROPE['per'] + g[:, 1] - y0).ravel().astype(np.float32))
    def lay_fray(so, target):                                                            # 麻絲：整根取繩子樣本上的一點，挑亮的（股縫裡的暗色會變黑刺）
        im = PP.read(os.path.join(Q.REPO, 'art', 'exports', Q.KITDIR, SID, 'Textures', SID + '_Wood_Albedo.png')); H_, W2 = im.shape[:2]; rr = np.random.default_rng(4); f = swatch(target); s = np.empty(len(so.data.vertices), np.int32); so.data.attributes['sid'].data.foreach_get('value', s); pick = {}
        for k in np.unique(s): c = f(rr.uniform(.05, .95, 7), rr.uniform(.02, .3, 7)); v = [float(im[min(H_ - 1, int((1 - q[1]) * H_)), min(W2 - 1, int(q[0] * W2))].sum()) for q in c]; pick[int(k)] = c[np.argsort(v)[::-1][rr.integers(3)]]
        l = np.empty(len(so.data.loops), np.int32); so.data.loops.foreach_get('vertex_index', l); uvm(so).foreach_set('uv', np.array([pick[int(k)] for k in s[l]], np.float32).ravel())
    def lay_fringe(so, target):
        q = quad_uv(target, 'fs'); u = uvm(so); f = np.empty(len(so.data.vertices) * 3, np.float32); so.data.attributes['fu'].data.foreach_get('vector', f); f = f.reshape(-1, 3)
        for l in so.data.loops: k, a, c = f[l.vertex_index]; A_, B_, C_, D2 = q[int(k) + 1]; u[l.index].uv = A_.lerp(B_, c).lerp(D2.lerp(C_, c), a)
    def clean(g):
        for o in g.values():
            b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[v for v in b.verts if v.co.z < -1], context='VERTS'); b.to_mesh(o.data); b.free()
            for n in ('GUV', 'NUV'):
                if o.data.uv_layers.get(n): o.data.uv_layers.remove(o.data.uv_layers[n])
            for n in ('sw', 'ck', 'cj', 'gk', 'dn', 'fs', 'f0', 'w0', 'mo', 'fu'):
                if n in o.data.attributes: o.data.attributes.remove(o.data.attributes[n])
    KEEP = {1: (lambda k: k % 5 < 3, 1.35), 2: (lambda k: k % 4 == 0, 2.1)}
    def lod_pre(o, k):                                                                   # 線穗、麻絲：整根抽掉、留下的加粗，不去壓它（壓了會變碎片）
        ok, f = KEEP[k]; b = bmesh.new(); b.from_mesh(o.data); I, A_ = b.verts.layers.int['sid'], b.verts.layers.float_vector['ax']; bmesh.ops.delete(b, geom=[v for v in b.verts if v[I] and not ok(v[I])], context='VERTS')
        for v in b.verts:
            if v[I]: v.co += v[A_] * (f - 1)
        b.to_mesh(o.data); b.free(); D.lod_by_part(o, k, names, RD)
    lods0 = Q.lods
    def lods(o, *a, **k):
        r = lods0(o, *a, **k)
        for x in r.values(): [x.data.attributes.remove(x.data.attributes[n]) for n in ('ax', 'sid') if n in x.data.attributes]
        return r
    Q.lods = lods
    RD = collections.defaultdict(lambda: (.50, .18)); RD.update({n: (.45, .15) for n in names if n[:3] in ('Leg', 'Cro')}); RD.update({n: (.7, .42) for n in names if n[:5] == 'Strap'}); RD.update({'GD37_Fringe': (1, 1), 'GD37_RopeFray': (1, 1), 'Buckle': (.50, .16), 'ReinKeep': (.50, 0), 'GD37_RopeCoil': (.50, .24), 'GD37_RopeWrap': (.50, .24), 'GD37_RopeBind': (.50, .22), 'Peg': (.55, .25), 'Block': (.7, .3)}); RD = dict(RD) | {n: RD[n] for n in names}
    f_ = lambda a: tuple(float(q) for q in np.array(a) - OFF); cols = [(f_((-.585, -.272, OFF[2])), f_((-.398, .272, 1.055))), (f_((.388, -.272, OFF[2])), f_((.610, .272, .935))), (f_((-.545, -.055, .830)), f_((.558, .055, .940))), (f_((-.285, -.235, .42)), f_((.290, .235, 1.160)))]
    info = dict(name_zh='村外官道 馬具架 GD37', work_pack='docs/execution/2026-12-21/B-102h-josh.md', placement='⑨ 馬棚裡（擺放由核心組做）', note='A 字木架，腳邊裹著乾泥；橫木上一副舊皮馬鞍、三層舊藍毯（垂下來有花帶和線穗）、皮帶、鐵馬鐙；左邊掛韁繩、右邊掛一捆麻繩，靠一把木草叉。', reference='art/references/GD37/（Codex image_gen 出的三視圖和放大圖 hi/；選用與理由見 prompt.txt）',
                method='零件照放大參考圖量尺寸、一圈一圈長出來（art/source/a2-road-b/gd_tack.py＋tack_photo.py）；顏色用同一批自己出的圖投影（photo_proj.py），正面、背面看得到的地方直接對正面圖、背面圖，烘到低模；繩子共用一段樣本貼圖', double_sided='布、皮都有厚度，不需要雙面', origin_note='原點＝外框底部中心、z = 0 在最低點；正面朝 Blender −Y（Unity −Z）')
    FY, FB = [x for x in FR if x.name == 'GD37_RopeFray'], [x for x in FR if x.name == 'GD37_Fringe']; RP = Q.join(RO, 'GD37_RopeAll')
    d, L, cl = Q.run_build(SID, VER, [('Wood', [LW], 2048), ('Tack', [LT], 2048)], 2048, info, cols, [('Socket_Saddle', f_((-.01, 0, .9391)))], ratios=((1, .98), (2, .98)), strands=[(RP, 'Wood', lay_rope), (FY[0], 'Wood', lay_fray), (FB[0], 'Tack', lay_fringe)], lod_pre=lod_pre, post=clean)
    for x in HW + HT: bpy.data.objects.remove(x)
    Q.validate(d, SID, VER, {'size': tuple(float(q) for q in S3), 'materials': 2, 'ctol': .10, 'tol': .03})
