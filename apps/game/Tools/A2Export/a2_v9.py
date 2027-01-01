# A2 村外官道 真場景 v9（12/26 重寫）：路（車轍、水窪、碎石）、寬梯田＋田水＋一行行的稻、溪岸石頭、路邊野花芒草蕨類大石、遠處樹林丘陵
#   python bl.py <log> -b --factory-startup -P ../a2-plan/a2_v9.py -- out=v9a only=S1,F1 [res=.6] [spp=48] [save] [noshot]
import bpy, bmesh, sys, math, random, os, time
import numpy as np
from mathutils import Vector, Matrix, noise
T0 = time.time()
def st(m): print('A2S', round(time.time() - T0, 1), m, flush=True)
R0 = 'D:/chengtian/4-素材與快取/'; A2P = R0 + 'a2-plan/'
_s = open(A2P + 'a2_plan.py', encoding='utf-8').read(); exec(_s[:_s.index('def mat(')])
AR = dict(x.split('=', 1) for x in argv if '=' in x); OUT = A2P + 'scene/' + AR.get('out', 'v9') + '/'; os.makedirs(OUT, exist_ok=True); ONLY = AR['only'].split(',') if 'only' in AR else None
sys.path.insert(0, R0 + 'material-kit'); import ct_mats as K
FIELDS.append((12, -405, 19, 26)); RR = random.Random(1226); NR = np.random.default_rng(1226)
FARMS = [(72, -246), (80, -345)]; PUMP = (44, -266); WASH = (-138, -288); LTREE = (-62, -330); INN = (-36, -364); POINTS = [START, SHRINE, TEA, VIEW, *FARMS, PUMP, WASH, LTREE, INN]
FARMPATH = [(11, -300), (46, -300), (72, -296)]; CREEKPATH = [(-10, -290), (-32, -291), (-70, -293), (-110, -290), (-138, -288)]
def smooth(P, it=3, step=1.5):      # 折線磨圓、等距重取
    P = [np.array(p, float) for p in P]
    for _ in range(it): Q = [P[0]]; [Q.extend((a * .75 + b * .25, a * .25 + b * .75)) for a, b in zip(P[:-1], P[1:])]; Q.append(P[-1]); P = Q
    P = np.array(P); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; s = np.linspace(0, L[-1], max(2, int(L[-1] / step))); return np.stack([np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])], 1)
SROAD, SCREEK, SCHAN, SFARM, SCRP = (smooth(p) for p in (ROAD, CREEK, CHAN, FARMPATH, CREEKPATH))
def pd_np(X, Y, P):
    d = np.full(X.shape, 1e9, np.float32); X = X.astype(np.float32); Y = Y.astype(np.float32)
    for (ax, ay), (bx, by) in zip(P[:-1], P[1:]):
        dx, dy = float(bx - ax), float(by - ay); t = np.clip(((X - ax) * dx + (Y - ay) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1); np.minimum(d, (X - ax - t * dx) ** 2 + (Y - ay - t * dy) ** 2, out=d)
    return np.sqrt(d)
def creek_level():       # 溪水面高度（沿溪平滑、只往下游降）
    z = np.convolve(np.pad(lk(GZ, SCREEK[:, 0], SCREEK[:, 1]), 10, 'edge'), np.ones(21) / 21, 'valid') + 1.05; return np.minimum.accumulate(z) if z[0] > z[-1] else z
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def vn(X, Y, f, z=0., oct_=3):       # 平滑雜訊：粗格點算 noise 再內插（快）
    x0, x1, y0, y1 = X.min(), X.max(), Y.min(), Y.max(); s = .22 / f; gx, gy = np.arange(x0 - s, x1 + 2 * s, s), np.arange(y0 - s, y1 + 2 * s, s)
    G_ = np.array([[noise.fractal(Vector((a * f, b * f, z)), 1, 2, oct_) for b in gy] for a in gx], np.float32); u, v = (X - gx[0]) / s, (Y - gy[0]) / s; i, j = np.clip(u.astype(int), 0, len(gx) - 2), np.clip(v.astype(int), 0, len(gy) - 2); u, v = u - i, v - j
    return G_[i, j] * (1 - u) * (1 - v) + G_[i + 1, j] * u * (1 - v) + G_[i, j + 1] * (1 - u) * v + G_[i + 1, j + 1] * u * v
# ---------------- 地形 ----------------
st('terrain'); RES = .5; X0, X1, Y0, Y1 = -240, 180, -480, -110; xs = np.arange(X0, X1 + .01, RES); ys = np.arange(Y0, Y1 + .01, RES); NX, NY = len(xs), len(ys); GX, GY = np.meshgrid(xs, ys, indexing='ij')
DR, DC, DH = pd_np(GX, GY, SROAD), pd_np(GX, GY, SCREEK), pd_np(GX, GY, SCHAN); DP = np.minimum(pd_np(GX, GY, SFARM), pd_np(GX, GY, SCRP)); st('dist')
groad = lambda Y: np.where(Y > -200, 0., -9 * ss(-200, -410, Y))
B0 = groad(GY) + 3.0 * np.sin(GX * .045) * np.cos(GY * .03) * ss(30, 120, np.abs(GX + 5)) + 8.5 * ss(58, 150, GX) + 16 * ss(-172, -232, GX) + .55 * vn(GX, GY, .06, 3.) * ss(4, 14, DR) + 9 * ss(135, 180, GX)
B0 = B0 * ss(3.2, 11, DR) + groad(GY) * (1 - ss(3.2, 11, DR)); BANK = B0.copy(); B0 = B0 - 3.1 * (1 - ss(5.0, 12.2, DC + 1.5 * vn(GX, GY, .09, 9.))) - .95 * (1 - ss(1.0, 2.6, DH))
# ---- 房子的院子：地面整平、踩成泥地。(名稱, 位置, 正面朝向的點, 屋子＋雜物的範圍, 踩踏的院子範圍)，範圍是房子自己的座標，正面朝 -y
HOMES = [('A2_INN', INN, (0, -366), (-4.6, 6.8, -5.6, 3.6), (-4.0, 4.8, -7.8, -3.2)), ('A2_FARM', FARMS[0], (30, -245), (-9.4, 6.1, -4.6, 2.8), (-9.0, 6.3, -5.8, -2.1)), ('A2_FARM2', FARMS[1], (40, -338), (-5.6, 6.1, -4.6, 2.8), (-5.5, 6.3, -6.2, -2.1)), ('A2_TEA', TEA, (0, -287), (-3.3, 7.8, -3.0, 2.8), (-1.0, 7.0, -4.6, -2.6))]
def home_yaw(p, t): return math.atan2(t[1] - p[1], t[0] - p[0]) + math.pi / 2
def home_loc(h, x, y): r = home_yaw(h[1], h[2]); dx, dy = x - h[1][0], y - h[1][1]; return dx * math.cos(r) + dy * math.sin(r), -dx * math.sin(r) + dy * math.cos(r)
def rect_d(u, v, R): return np.hypot(np.maximum(np.maximum(R[0] - u, u - R[1]), 0), np.maximum(np.maximum(R[2] - v, v - R[3]), 0))
DHM = np.full(GX.shape, 99.); YARD = np.zeros(GX.shape)
PADS2 = [('VEG', (78, -366), (60, -366), (-11.6, 11.6, -5.8, 5.8), (-11.6, 11.6, -5.8, 5.8))]       # 菜園
PONDC = (-66, -374); PONDPATH = [(-29, -369.5), (-37, -371.4), (-46, -372.6), (-52, -373.8)]; BWC = (-75, -250)
BANKPATH = [(-137.5, -288.5), (-134.5, -296), (-130.5, -303.5), (-126, -313), (-121, -326)]; DP = np.minimum(np.minimum(DP, pd_np(GX, GY, smooth(PONDPATH))), pd_np(GX, GY, smooth(BANKPATH)))
for h_ in HOMES + PADS2:
    u_, v_ = home_loc(h_, GX, GY); d_ = rect_d(u_, v_, h_[3]); z_ = float(B0[d_ < .01].mean()); w_ = 1 - ss(.6, 6.5, d_); B0 = B0 * (1 - w_) + z_ * w_; BANK = BANK * (1 - w_) + z_ * w_; DHM = np.minimum(DHM, d_); YARD = np.maximum(YARD, 1 - ss(-.1, 1.1, d_ + .8 * vn(GX, GY, .6, 8.)))
    YARD = np.maximum(YARD, 1 - ss(-.2, 1.5, rect_d(u_, v_, h_[4]) + .9 * vn(GX, GY, .55, 5.)))
for fx, fy, fw, fh in FIELDS:       # 低地水田：四周坡面跟著田面走，不要挖成坑
    if fx > 45 or fx < -70: continue
    e_ = np.maximum(np.abs(GX - fx) - fw / 2, np.abs(GY - fy) - fh / 2); z_ = float(np.percentile(B0[e_ < 0], 40)); w_ = (1 - ss(1., 10., e_)) * ss(3.2, 9., DR); B0 = B0 * (1 - w_) + z_ * w_; BANK = BANK * (1 - w_) + z_ * w_
DBT = np.hypot(GX - LTREE[0], GY - LTREE[1]); w_ = 1 - ss(4, 13, DBT); z_ = float(B0[DBT < 4].mean()); B0 = B0 * (1 - w_) + z_ * w_; BANK = BANK * (1 - w_) + z_ * w_; DHM = np.minimum(DHM, np.maximum(DBT - 1.9, 0))       # 雷擊老樹
pa_ = np.arctan2(GY - PONDC[1], GX - PONDC[0]); pr_ = 1 + .16 * np.sin(2 * pa_ + .5) + .09 * np.sin(3 * pa_ + 2) + .05 * vn(GX, GY, .25, 12.); DPN = (np.hypot((GX - PONDC[0]) / 12.5, (GY - PONDC[1]) / 8.4) / pr_ - 1) * 9.5       # 荷塘：到岸邊的距離，裡面是負的
z_ = float(np.percentile(B0[DPN < 0], 35)); PONDZ = z_ - .24; w_ = 1 - ss(1.5, 11, DPN); B0 = B0 * (1 - w_) + z_ * w_; BANK = BANK * (1 - w_) + z_ * w_; B0 = B0 - 1.25 * (1 - ss(-3.4, .7, DPN + .5 * vn(GX, GY, .7, 6.))); DHM = np.minimum(DHM, np.maximum(DPN + .1, 0))
BWM = 1 - ss(-.6, .3, np.maximum(np.abs(GX - BWC[0]) - 13.5, np.abs(GY - BWC[1]) - 14.5) + 2.2 * vn(GX, GY, .09, 33.))       # 蕎麥花田
STEP = 1.0; TW = ss(43, 47, GX) * (1 - ss(142, 154, GX)) * ss(-420, -405, GY) * (1 - ss(-204, -192, GY)) * ss(2.4, 3.8, DH)
for fx, fy in FARMS: TW *= ss(9, 13, np.hypot(GX - fx, GY - fy))          # 農舍的平台不做田
TW *= ss(1.6, 3.2, DP); TW *= ss(1.2, 3.6, DHM)
q = (B0 + .35 * vn(GX, GY, .035, 21.)) / STEP; fl = np.floor(q); f = q - fl; PAD = fl * STEP; LIP = .30 * np.exp(-((f - .79) / .045) ** 2); TZ = PAD + LIP + ss(.84, 1., f) * STEP
FW = np.zeros_like(GX); FZ = np.zeros_like(GX); FB = np.zeros_like(GX)
for fx, fy, fw, fh in FIELDS:
    if fx > 45 or fx < -70: continue
    i, j = int((fx - X0) / RES), int((fy - Y0) / RES); z0 = float(BANK[i, j]) - .18; e = np.maximum(np.abs(GX - fx + .8 * np.sin(GY * .21)) - fw / 2, np.abs(GY - fy + .7 * np.sin(GX * .27)) - fh / 2); wi = 1 - ss(-.1, 1.6, e); FZ += wi * z0; FW += wi; FB = np.maximum(FB, np.exp(-((e + .25) / .32) ** 2))
FZ = FZ / np.maximum(FW, 1e-3); FW = np.clip(FW, 0, 1); FW *= ss(3.4, 5.2, DR); GZ = (B0 * (1 - TW) + TZ * TW) * (1 - FW) + (FZ + .26 * FB) * FW
WET = ((TW > .9) & (f < .76)) | ((FW > .97) & (FB < .12)); PADZ = np.where(FW > .5, FZ, PAD); BUND = ((TW > .5) & (f > .70) & (f < .9)) | ((FW > .4) & (FB > .3)); RISER = (TW > .5) & (f >= .84); TEAF = (GX > 105 + 6 * vn(GX, GY, .03, 88.)) & (TW > .3); WET &= ~TEAF       # 東邊高處種茶
HW = 2.85        # 路半寬
GZ = GZ - .16 * (1 - ss(HW - .5, HW + .35, DR + .35 * vn(GX, GY, .5, 2.)))       # 路面另外做細網格，底下的地面壓低
XB, YB = GX.ravel(), GY.ravel()
def lk(A, x, y):       # 格點查表（雙線性）
    u = np.clip((np.asarray(x, float) - X0) / RES, 0, NX - 1.001); v = np.clip((np.asarray(y, float) - Y0) / RES, 0, NY - 1.001); i, j = u.astype(int), v.astype(int); u, v = u - i, v - j; return A[i, j] * (1 - u) * (1 - v) + A[i + 1, j] * u * (1 - v) + A[i, j + 1] * (1 - u) * v + A[i + 1, j + 1] * u * v
def gh(x, y): return float(lk(GZ, x, y))
def grid_mesh(name, X, Y, Z, attrs, mat, mask=None):
    a, b = X.shape; me = bpy.data.meshes.new(name); me.vertices.add(a * b); me.vertices.foreach_set('co', np.stack([X, Y, Z], -1).astype(np.float32).ravel()); ii, jj = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing='ij'); k = (ii * b + jj).ravel(); Q = np.stack([k, k + b, k + b + 1, k + 1], 1)
    if mask is not None: Q = Q[mask.ravel()]
    me.loops.add(Q.size); me.loops.foreach_set('vertex_index', Q.ravel().astype(np.int32)); me.polygons.add(len(Q)); me.polygons.foreach_set('loop_start', np.arange(0, Q.size, 4, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(Q), bool)); me.update(calc_edges=True)
    for n, A in attrs.items(): me.attributes.new(n, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(A, np.float32).ravel())
    me.materials.append(mat); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
# ---------------- 地面材質 ----------------
PHG = R0 + 'polyhaven-ground/'; TX = 'D:/chengtian/tooling/textures/'
class MB:       # 小節點工具
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.N, s.L = s.m.node_tree.nodes, s.m.node_tree.links; s.B = next(n for n in s.N if n.type == 'BSDF_PRINCIPLED'); s.pos = s.N.new('ShaderNodeTexCoord').outputs['Object']; s.out = next(n for n in s.N if n.type == 'OUTPUT_MATERIAL')
    def set(s, i, v): s.L.new(v, i) if hasattr(v, 'links') else setattr(i, 'default_value', (*v, 1) if isinstance(v, tuple) and len(v) == 3 and i.type == 'RGBA' else v)
    def img(s, p, size, cs='sRGB'):
        mp = s.N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / size,) * 3; s.L.new(s.pos, mp.inputs['Vector']); t = s.N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=True); t.image.colorspace_settings.name = cs; s.L.new(mp.outputs[0], t.inputs['Vector']); return t.outputs['Color']
    def mix(s, f, a, b, mode='MIX'):
        m = s.N.new('ShaderNodeMixRGB'); m.blend_type = mode; s.set(m.inputs[0], f); s.set(m.inputs[1], a); s.set(m.inputs[2], b); return m.outputs[0]
    def mul(s, a, b): return s.mix(1., a, b, 'MULTIPLY')
    def attr(s, n): q_ = s.N.new('ShaderNodeAttribute'); q_.attribute_name = n; return q_.outputs['Fac']
    def nz(s, sc_, det=5, rough=.55): n = s.N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc_; n.inputs['Detail'].default_value = det; n.inputs['Roughness'].default_value = rough; s.L.new(s.pos, n.inputs['Vector']); return n.outputs['Fac']
    def ma(s, op, a, b=0.): m = s.N.new('ShaderNodeMath'); m.operation = op; s.set(m.inputs[0], a); s.set(m.inputs[1], b); return m.outputs[0]
    def rng(s, v, a, b, c=0., d=1.): m = s.N.new('ShaderNodeMapRange'); s.L.new(v, m.inputs['Value']); [setattr(m.inputs[k], 'default_value', x) for k, x in (('From Min', a), ('From Max', b), ('To Min', c), ('To Max', d))]; m.interpolation_type = 'SMOOTHSTEP'; return m.outputs[0]
    def edge(s, a, sc_, amp=1., lo=.42, hi=.62): return s.rng(s.ma('ADD', a, s.ma('MULTIPLY', s.ma('SUBTRACT', s.nz(sc_, 6), .5), amp)), lo, hi)
    def ramp(s, f_, pts):
        r = s.N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position, e[0].color = pts[0][0], (*pts[0][1], 1); e[1].position, e[1].color = pts[-1][0], (*pts[-1][1], 1)
        for p, c in pts[1:-1]: x = e.new(p); x.color = (*c, 1)
        s.L.new(f_, r.inputs[0]); return r.outputs['Color']
m = MB('A2_Ground'); mud = m.img(PHG + 'brown_mud_02_diff_2k.png', 2.4); mud2 = m.img(PHG + 'brown_mud_02_diff_2k.png', 5.3); peb = m.img(PHG + 'dry_river_pebbles_diff_2k.jpg', 1.5); g104 = m.img(TX + 'Ground104/Ground104_2K-JPG_Color.jpg', 1.7)
grass = m.mul(m.mul(m.ramp(m.nz(.05, 5), [(.32, (.045, .120, .012)), (.52, (.100, .185, .018)), (.72, (.200, .235, .032))]), m.mix(.55, mud, (.30, .30, .26))), (1.75, 1.60, 1.35))
rb2 = m.img(PHG + 'mud_cracked_dry_riverbed_002_diff_2k.jpg', 3.1); dirt = m.mix(m.rng(m.nz(.42, 6), .36, .64), m.mul(m.mix(.5, mud, mud2), (2.35, 1.66, 1.02)), m.mul(m.mix(.45, rb2, mud), (.78, .60, .40))); dirt = m.mix(m.ma('MULTIPLY', m.edge(m.attr('m_grav'), 2.2, .9), .85), dirt, m.mul(peb, (.62, .45, .31)))
dirt = m.mix(m.ma('MULTIPLY', m.attr('m_rut'), .92), dirt, m.mul(dirt, (.34, .29, .25)))
c = m.mix(m.edge(m.attr('m_mud'), 3, .6), grass, m.mul(m.img(TX + 'Ground036/Ground036_2K-JPG_Color.jpg', 1.6), (.26, .22, .16))); c = m.mix(m.edge(m.attr('m_road'), 1.5, 1.15), c, dirt); c = m.mix(m.edge(m.attr('m_bed'), 1.1, .9), c, m.mul(peb, (.62, .56, .44)))
m.L.new(c, m.B.inputs['Base Color']); m.L.new(m.rng(m.ma('ADD', m.attr('m_mud'), m.ma('MULTIPLY', m.attr('m_rut'), .55)), 0, 1, .93, .30), m.B.inputs['Roughness'])
bp_ = m.N.new('ShaderNodeBump'); bp_.inputs['Strength'].default_value = .9; bp_.inputs['Distance'].default_value = .045; m.L.new(m.mix(m.edge(m.attr('m_grav'), 2.2, .9), m.img(PHG + 'brown_mud_02_disp_2k.png', 2.4, 'Non-Color'), m.img(PHG + 'dry_river_pebbles_disp_2k.jpg', 1.5, 'Non-Color')), bp_.inputs['Height']); m.L.new(bp_.outputs['Normal'], m.B.inputs['Normal']); M_GR = m.m
sm = lambda A: A.astype(np.float32); Z_ = np.zeros_like(GX); mroad = 1 - ss(HW - .5, HW + .5, DR); mroad = np.maximum(mroad, 1 - ss(.55, 1.25, DP)); mroad = np.maximum(mroad, .80 * YARD); CLV = creek_level(); AW = np.full(GX.shape, 9.); ci, cj = np.nonzero(DC < 19); lev = np.empty(len(ci))
for a in range(0, len(ci), 4000): s_ = slice(a, a + 4000); lev[s_] = CLV[np.argmin((GX[ci[s_], cj[s_]][:, None] - SCREEK[:, 0]) ** 2 + (GY[ci[s_], cj[s_]][:, None] - SCREEK[:, 1]) ** 2, 1)]
wk = int(np.argmin(np.hypot(SCREEK[:, 0] - WASH[0], SCREEK[:, 1] - WASH[1]))); wd_ = SCREEK[wk] - np.array(WASH, float); wd_ /= np.hypot(*wd_); WLV = float(CLV[wk]); vv_ = np.arange(4, 16, .05); hh_ = np.array([float(lk(GZ, *(SCREEK[wk] - wd_ * v_))) for v_ in vv_]) - WLV; WO = SCREEK[wk] - wd_ * float(vv_[int(np.argmax(hh_ > min(.90, hh_.max() - .03)))]); wu, wv = (GX - WO[0]) * wd_[1] - (GY - WO[1]) * wd_[0], (GX - WO[0]) * wd_[0] + (GY - WO[1]) * wd_[1]       # 洗衣石階：u 沿岸、v 往水裡
print('A2S WASH water %.2f ground' % WLV, [(v_, round(float(lk(GZ, WO[0] + wd_[0] * v_, WO[1] + wd_[1] * v_)) - WLV, 2)) for v_ in (-1, 0, 1, 2, 3, 4, 5, 6)], flush=True)
cw = (1 - ss(1.2, 2.2, np.abs(wu))) * (wv > -.8) * (wv < 4.6); GZ = np.where(cw > 0, GZ * (1 - cw) + np.minimum(GZ, WLV + .80 - np.clip(wv, -.2, 9) * .46) * cw, GZ); AW[ci, cj] = GZ[ci, cj] - lev; WL_BED = 1 - ss(.04, .30, AW + .12 * vn(GX, GY, .5, 71.))
G = grid_mesh('A2_Ground', GX, GY, GZ, dict(m_road=mroad, m_mud=np.maximum(sm(WET & np.roll(WET, 1, 0) & np.roll(WET, -1, 0) & np.roll(WET, 1, 1) & np.roll(WET, -1, 1)), 1 - ss(-.5, .55, DPN)), m_bed=WL_BED, m_rut=Z_, m_grav=np.maximum(.25 * (DP < 1.2), .30 * YARD)), M_GR); st('ground %d' % GX.size)
# ---------------- 路面細網格：車轍、拱背、坑窪 ----------------
i0 = np.searchsorted(-SROAD[:, 1], 112); C0 = smooth(ROAD, 3, .11); C0 = C0[(C0[:, 1] < -112) & (C0[:, 1] > -478)]; TT = np.gradient(C0, axis=0); TT /= np.hypot(*TT.T)[:, None]; NN = np.stack([-TT[:, 1], TT[:, 0]], 1); W_ = np.linspace(-HW - .55, HW + .55, 72); S_ = np.arange(len(C0)) * .11
RX = C0[:, :1] + NN[:, :1] * W_[None]; RY = C0[:, 1:] + NN[:, 1:] * W_[None]; SS_, WW = np.meshgrid(S_, W_, indexing='ij')
wob = np.array([.16 * noise.noise(Vector((s * .09, 1, 0))) for s in S_])[:, None]; dep = np.array([.65 + .7 * noise.noise(Vector((s * .16, 5, 0))) for s in S_])[:, None]; dep2 = np.array([.65 + .7 * noise.noise(Vector((s * .16, 9, 0))) for s in S_])[:, None]
r1, r2 = np.exp(-((WW + .78 - wob) / .20) ** 4), np.exp(-((WW - .78 - wob) / .20) ** 4); hump = np.exp(-((WW + .78 - wob) / .34) ** 2) + np.exp(-((WW - .78 - wob) / .34) ** 2)
fine = vn(RX, RY, 2.6, 4., 4); mid = vn(RX, RY, .55, 6., 4); RZ = lk(BANK, RX, RY) * 0 + groad(RY) + .055 * (1 - (WW / HW) ** 2) + .025 * hump - .10 * np.clip(dep, .25, 1.3) * r1 - .10 * np.clip(dep2, .25, 1.3) * r2 + .013 * fine + .035 * mid
PUD = [];      # 水窪：車轍裡低的地方
for s in np.arange(6, S_[-1] - 6, 1.0):
    if RR.random() > .24: continue
    sd = RR.choice((-1, 1)); a = RR.uniform(.5, 1.5); w = RR.uniform(.20, .42); k = int(s / .11); w0 = sd * .78 + float(wob[k, 0]) + RR.uniform(-.1, .1); e = np.sqrt(((SS_ - s) / a) ** 2 + ((WW - w0) / w) ** 2) + .35 * fine; RZ -= .055 * (1 - ss(.55, 1.15, e)); PUD.append((k, w0, a, w))
EDGE = ss(HW - .1, HW + .5, np.abs(WW)); RZ = RZ * (1 - EDGE) + (lk(GZ, RX, RY) - .01) * EDGE
RD = grid_mesh('A2_Road', RX, RY, RZ, dict(m_road=1 - ss(HW - .55, HW + .45, np.abs(WW) + .3 * mid), m_mud=RX * 0, m_bed=RX * 0, m_rut=np.clip(r1 * np.clip(dep + .35, 0, 1) + r2 * np.clip(dep2 + .35, 0, 1), 0, 1), m_grav=np.clip(.30 + .55 * mid + .25 * np.exp(-(WW / .35) ** 2), 0, 1)), M_GR)
def rz(x, y):       # 路面高度（路上的東西用）
    k = int(np.argmin((C0[:, 0] - x) ** 2 + (C0[:, 1] - y) ** 2)); w = (x - C0[k, 0]) * NN[k, 0] + (y - C0[k, 1]) * NN[k, 1]; return float(RZ[k, int(np.clip(round((w - W_[0]) / (W_[1] - W_[0])), 0, 71))])
w_ = MB('A2_Puddle'); w_.B.inputs['Base Color'].default_value = (.030, .022, .014, 1); w_.B.inputs['Roughness'].default_value = .035; w_.B.inputs['Specular IOR Level'].default_value = .7; M_PUD = w_.m
bm = bmesh.new()
for k, w0, a, w in PUD:
    p = C0[k] + NN[k] * w0; i = int(np.clip(round((w0 - W_[0]) / (W_[1] - W_[0])), 0, 71)); z = float(RZ[k, i]) + .030; vs = []
    for t in range(20): an = t / 20 * 6.283; q_ = p + TT[k] * math.cos(an) * a * 1.15 + NN[k] * math.sin(an) * w * 1.15; vs.append(bm.verts.new((*q_, z)))
    bm.faces.new(vs)
K.mesh_obj(bm, 'A2_Puddles', M_PUD); st('road %d puddles %d' % (RX.size, len(PUD)))
# ---------------- 水：溪（越深越藍綠）、渠、田水 ----------------
def water_mat(name, deep, shallow_a, bump=.25, scale=(1.2, 3.2, 1)):
    w = MB(name); w.B.inputs['Base Color'].default_value = (*deep, 1); w.B.inputs['Roughness'].default_value = .04; mp = w.N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale; w.L.new(w.pos, mp.inputs['Vector']); n = w.N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 2.2; n.inputs['Detail'].default_value = 7; w.L.new(mp.outputs[0], n.inputs['Vector']); b = w.N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump; b.inputs['Distance'].default_value = .05; w.L.new(n.outputs['Fac'], b.inputs['Height']); w.L.new(b.outputs[0], w.B.inputs['Normal'])
    w.L.new(w.rng(w.attr('dep'), .02, 1.5, shallow_a, .90), w.B.inputs['Alpha']); return w.m
M_W = water_mat('A2_Water', (.005, .034, .040), .05, .42); M_PW = water_mat('A2_PaddyWater', (.040, .042, .030), .62, .05, (1, 1, 1))
def ribbon(name, P, half, lift, mat, zf):
    T = np.gradient(P, axis=0); T /= np.hypot(*T.T)[:, None]; N_ = np.stack([-T[:, 1], T[:, 0]], 1); w = np.linspace(-half, half, 25); X = P[:, :1] + N_[:, :1] * w; Y = P[:, 1:] + N_[:, 1:] * w; zc = lk(zf, P[:, 0], P[:, 1]); k = np.ones(21) / 21; zc = np.convolve(np.pad(zc, 10, 'edge'), k, 'valid') + lift; zc = np.minimum.accumulate(zc) if zc[0] > zc[-1] else zc; Z = np.repeat(zc[:, None], 25, 1); return grid_mesh(name, X, Y, Z, dict(dep=Z - lk(GZ, X, Y)), mat), P, zc
_, WP, WZ = ribbon('A2_Creek', SCREEK, 13.5, 1.05, M_W, GZ); ribbon('A2_Channel', SCHAN, 2.3, .80, M_W, GZ)
WETD = WET.copy(); WETD[1:] |= WET[:-1]; WETD[:-1] |= WET[1:]; WETD[:, 1:] |= WET[:, :-1]; WETD[:, :-1] |= WET[:, 1:]; cell = lambda A: A[:-1, :-1] & A[1:, :-1] & A[1:, 1:] & A[:-1, 1:]
flat4 = lambda A: np.maximum.reduce([A[:-1, :-1], A[1:, :-1], A[1:, 1:], A[:-1, 1:]]) - np.minimum.reduce([A[:-1, :-1], A[1:, :-1], A[1:, 1:], A[:-1, 1:]]) < .12       # 跨兩層田的格子不鋪水
pz = np.where(WET, PADZ, np.nan); pzz = pz.copy()
for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): r_ = np.roll(pz, (dx, dy), (0, 1)); pzz = np.where(np.isnan(pzz), r_, pzz)
OKW = ~np.isnan(pzz) & WETD; grid_mesh('A2_PaddyWater', GX, GY, np.nan_to_num(pzz) + .075, dict(dep=GX * 0 + .35), M_PW, cell(OKW) & flat4(np.nan_to_num(pzz))); M_PDW = water_mat('A2_PondWater', (.010, .026, .017), .30, .035, (1, 1, 1)); grid_mesh('A2_Pond', GX, GY, GX * 0 + PONDZ, dict(dep=PONDZ - GZ), M_PDW, cell(DPN < 1.6)); st('water')
exec(open(A2P + 'a2_v9b.py', encoding='utf-8').read())
