# A2 村外官道 GD21 馬棚（工作包 2026-12-21 B，joshsu54）。
#   v003：照放大重畫的參考圖（art/references/GD21/hi）整座重做。形體在 stable_photo.py，烘焙和複本在 parts_bake.py。
#   原點＝外框底部中心，z = 0 在地面；正面（馬進出）朝 −Y。上限 5 × 4 × 2.8 m。
#   blender -b -P art/source/a2-road-b/gd_stable.py -- look=<資料夾> tag=r1 [clay|low] [parts=logs,stall,thatch,ground,ropes] [samples=24] [shots=front,side]
#   blender -b -P art/source/a2-road-b/gd_stable.py -- build only=<Logs|Stall|Thatch|Ground>（可以分開跑），全部烘好再 build parts
import bpy, collections, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'kit')]
import qy_common as Q
import photo_proj as PP, scan_mats as SM, tack_photo as T, jar_photo as JP, cart_photo as CP, inn_photo as I
import parts_bake as B, stable_photo as S
from stable_photo import PX, YF, YB, SL, zt, ZPF, ZPB, YH, X_, Y_, Z_, FP, BP
from qy_common import arg, AV
SID, VER = 'GD21_HorseStable', arg('ver', 'v003'); Q.clear(); only = arg('parts'); on = lambda n: not only or n in only.split(','); PI = math.pi
low, look = 'low' in AV, arg('look'); BUILD, GO = 'build' in AV, arg('only'); MERGE = BUILD and 'parts' in AV; NEED = (False,) if low or MERGE else (True,) if look else (True, False); HI_ = True in NEED; S.LOOK = bool(look) and 'full' not in AV
_faces = T.faces
def faces1(S_, E=None): assert len({v[0] for v in S_.values()}) == len(S_), S_.keys(); return _faces(S_, E)       # 四個面一定要用不同的圖槽
T.faces = faces1
def P_(g, n, fn, copies=(), **k): return B.part(g, n, fn, copies, need=NEED, only=GO, **k)
def tr(x=0, y=0, z=0): m = np.eye(4); m[:3, 3] = x, y, z; return m
def about(c, M3): m = np.eye(4); m[:3, :3] = M3; return tr(*c) @ m @ tr(*(-np.array(c, float)))
def rot(ax, d): c, s = math.cos(math.radians(d)), math.sin(math.radians(d)); i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[ax]; m = np.eye(3); m[i, i] = m[j, j] = c; m[i, j], m[j, i] = -s, s; return m
nz = lambda v: np.array(v, float) / np.linalg.norm(v)
def frame(o, z, x=None, s=1.):
    """把局部的 +Z 轉到 z 方向、原點放到 o。"""
    z = nz(z); x = nz(np.cross(Y_, z) if x is None and abs(z[1]) < .9 else np.cross(z, X_) if x is None else x); x = nz(x - z * (x @ z)); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x * s, np.cross(z, x) * s, z * s, o; return m
MIRX = np.diag([-1., 1, 1, 1])
rs = np.random.default_rng(21)

# ---------- 木架 ----------
if on('logs'):
    VS = S.slots(S.WS) if HI_ else None; W = PP.node_mat('GD_StableWood', VS, S.I.CACHE, tuple(f'w{i}' for i in range(len(S.WS))), gain=(.80, .78, .77), rough=(.86, .92), bump=.7, dist=.0016, extra=S.muddy) if HI_ else None; H0 = .145
    P_('Logs', 'PostFL', lambda h: S.post('PostFL', 'A', 'C', 'D', 'F', -PX, YF, 2.215, H0, (.025, .012), 0, h, W, VS), dn=1.15); P_('Logs', 'PostFR', lambda h: S.post('PostFR', 'B', 'C', 'E', 'F', PX, YF, 2.215, H0, (-.018, .0), 1, h, W, VS), dn=1.15)
    P_('Logs', 'PostBL', lambda h: S.post('PostBL', 'A', 'C', 'E', 'F', -PX, YB, 1.545, H0, (.020, -.012), 2, h, W, VS)); P_('Logs', 'PostBR', lambda h: S.post('PostBR', 'B', 'F', 'D', 'C', PX, YB, 1.545, H0, (-.022, .0), 3, h, W, VS))
    P_('Logs', 'PostC', lambda h: S.log('PostC', (.0, YB, 1.56), (.004, YB + .01, 0), .053, 2, h, W, VS, lo=(4, 1, 2), sd=3)); P_('Logs', 'StubF', lambda h: S.log('StubF', (.030, -.55, 1.03), (.022, -.555, 0), .060, 0, h, W, VS, lo=(4, 1, 2), sd=4, t1=.6)); P_('Logs', 'StubB', lambda h: S.log('StubB', (.0, YB + .112, 1.23), (.0, YB + .120, 0), .058, 4, h, W, VS, lo=(4, 1, 2), sd=5, t0=.3))
    P_('Logs', 'PlateF', lambda h: S.beam('PlateF', (-2.03, YF, ZPF), (2.03, YF, ZPF), .074, 'ABDE', h, W, VS, n=2, sd=1)); P_('Logs', 'PlateB', lambda h: S.beam('PlateB', (-2.03, YB, ZPB), (2.03, YB, ZPB), .072, 'DEAB', h, W, VS, n=2, sd=2))
    P_('Logs', 'TieF', lambda h: S.log('TieF', (-PX - .135, YF + .004, 1.990), (PX + .135, YF + .004, 1.990), .049, 0, h, W, VS, n=2, sd=6, lo=(5, 1, 2))); P_('Logs', 'SideBeam', lambda h: S.log('SideBeam', (PX, YF - .195, 1.925), (PX, -.10, 1.945), .072, 3, h, W, VS, n=1, sd=7, lo=(4, 1, 2)), [MIRX])
    rf = lambda y, d: float(zt(y)) - .110 - .026 - d
    P_('Logs', 'RafterS', lambda h: S.log('RafterS', (PX, -1.66, rf(-1.66, .048)), (PX, 1.70, rf(1.70, .048)), .049, 1, h, W, VS, n=2, sd=8, lo=(4, 1, 2)), [MIRX]); P_('Logs', 'RafterA', lambda h: S.log('RafterA', (.56, -1.66, rf(-1.66, .042)), (.56, 1.70, rf(1.70, .042)), .043, 4, h, W, VS, n=2, sd=9, lo=(4, 1, 2)), [tr(-1.72), tr(.56) @ about((.56, 0, 0), np.diag([-1., 1, 1]))]); P_('Logs', 'RafterB', lambda h: S.log('RafterB', (.0, -1.66, rf(-1.66, .042)), (.0, 1.70, rf(1.70, .042)), .045, 5, h, W, VS, n=2, sd=10, lo=(4, 1, 2)), [tr(-.575)])
    c_ = 1 / math.hypot(1, SL); sy = lambda v, d=0.: np.array((0, -1.72 + v * c_, float(zt(-1.72 + v * c_)) - d)); vs_ = [.14 + .462 * i for i in range(8)]; p0 = sy(vs_[0], .122)
    P_('Logs', 'Purlin', lambda h: S.log('Purlin', (-1.97, p0[1], p0[2]), (1.97, p0[1], p0[2]), .0170, 2, h, W, VS, n=2, sd=11, lo=(1, 1, 1)), [tr(*(sy(v, .122) - p0)) @ (about((0, 0, 0), np.diag([-1., 1, 1])) if i % 2 else np.eye(4)) for i, v in enumerate(vs_[1:])], dn=.6)
    br = lambda a, b, s=1.: frame(np.array(a, float), np.array(b, float) - np.array(a, float), s=s * np.linalg.norm(np.array(b, float) - np.array(a, float)) / .66); BRC = [br((PX - .10, YF, 1.47), (PX - .555, YF, 1.95)), br((-PX + .10, YF, 1.48), (-PX + .56, YF, 1.955)), br((PX, YF + .10, 1.45), (PX, YF + .59, 1.915)), br((-PX, YF + .10, 1.45), (-PX, YF + .59, 1.915)), br((PX - .09, YB, 1.12), (PX - .46, YB, 1.535)), br((-PX + .09, YB, 1.12), (-PX + .46, YB, 1.535))]
    r_ = P_('Logs', 'Brace', lambda h: S.log('Brace', (0, 0, 0), (0, 0, .66), .044, 3, h, W, VS, lo=(2, 1, 2), sd=12, sq=.84, t1=.5), [m @ np.linalg.inv(BRC[0]) for m in BRC[1:]]); [B.move(x, BRC[0]) for x in (r_['hi'], r_['lo']) if x]
    for i, (z, r, k) in enumerate(((.885, .050, 0), (.655, .048, 1), (.362, .046, 2))): P_('Logs', f'Rail{i}', lambda h, i=i, z=z, r=r, k=k: S.log(f'Rail{i}', (PX + .008, YF + .05, z), (PX + .008, YB - .05, z + (.012, -.010, .006)[i]), r, k, h, W, VS, n=2, sd=14 + i, sag=.006, lo=(5, 1, 2)), [MIRX if i != 1 else about((-PX, YF + .05, .655), rot('x', -1.3)) @ MIRX])
    BR = [((.05, YB + .012, 1.130), .045, 3), ((.05, YB + .010, .890), .044, 5)]
    for i, (a, r, k) in enumerate(BR):
        q = [about((0, 0, 0), np.diag([-1., 1, 1])) @ tr(0, 0, (.008, -.012)[i])] + [tr(.030 + dx, -.53, z) @ about((0, 0, 0), rot('z', 90) * 1.13) @ tr(*(-np.array(a))) for dx, z in (((-.004, .90), (.004, .355)) if i == 0 else ((.0, .625),))]
        P_('Logs', f'BRail{i}', lambda h, i=i, a=a, r=r, k=k: S.log(f'BRail{i}', a, (PX - .04, a[1], a[2] + (.006, -.008)[i]), r, k, h, W, VS, n=1, sd=18 + i, sag=.005, lo=(4, 1, 2)), q)
    B.lap('logs')

# ---------- 草料槽、墊石、乾草 ----------
if on('stall'):
    VB = S.slots(S.BS) if HI_ else None; MB_ = PP.node_mat('GD_StableBoard', VB, S.I.CACHE, tuple(f'w{i}' for i in range(len(S.BS))), gain=(1.0, .96, .92), rough=(.88, .93), bump=.7, dist=.0015) if HI_ else None; x0, x1, y0, y1, z0, z1 = S.TX0, S.TX1, S.TY0, S.TY1, S.TZ0, S.TZ1; zc, hh = (z0 + z1) / 2, (z1 - z0) / 2
    for s_, sg in (('R', 1), ('L', -1)):
        o_ = 'L' if s_ == 'R' else 'R'; fa, fb = ((x0, y0, zc), (x1, y0, zc)) if sg > 0 else ((-x1, y0, zc), (-x0, y0, zc)); ba, bb = ((x1, y1, zc), (x0, y1, zc)) if sg > 0 else ((-x0, y1, zc), (-x1, y1, zc))
        P_('Stall', 'BinF' + s_, lambda h, a=fa, b=fb, s_=s_, o_=o_: S.slab('BinF' + s_, a, b, hh, .0155, (0, *S.TF_[s_]), (2, *S.TB_[s_]), h, MB_, VB, sd=1 + (s_ == 'L')), dn=1.1); P_('Stall', 'BinB' + s_, lambda h, a=ba, b=bb, s_=s_, o_=o_: S.slab('BinB' + s_, a, b, hh, .0155, (2, *S.TB_[o_]), (0, *S.TF_[o_]), h, MB_, VB, sd=3 + (s_ == 'L')))
    P_('Stall', 'BinE', lambda h: S.slab('BinE', (x1 - .016, y0 + .012, zc), (x1 - .016, y1 - .012, zc), hh - .004, .0150, (4, 432, 774, 122, 438), (5, 432, 774, 122, 438), h, MB_, VB, sd=5), [MIRX, tr(-(x1 - x0) + .032), tr(-(x1 - x0) + .032 - 2 * x0 - .0)])
    P_('Stall', 'BinS', lambda h: S.leg('BinS', (x1 + .020, y0 + .022, .702), (x1 + .020, y0 + .022, 0.), .021, .034, 1, h, MB_, VB, sd=1), [MIRX, tr(0, y1 - y0 - .046, -.0), MIRX @ tr(0, y1 - y0 - .046, 0)]); lx = [(x0 + .11, y0 + .048), ((x0 + x1) / 2 + .02, y0 + .048), (x1 - .16, y0 + .048), (x0 + .16, y1 - .048), (x1 - .22, y1 - .048)]
    P_('Stall', 'BinLeg', lambda h: S.leg('BinLeg', (*lx[0], .32), (*lx[0], 0.), .033, .030, 0, h, MB_, VB, sd=2), [tr(a - lx[0][0], b - lx[0][1]) for a, b in lx[1:]] + [MIRX @ tr(a - lx[0][0], b - lx[0][1]) for a, b in lx])
    VP = S.slots(S.SS) if HI_ else None; MP = PP.node_mat('GD_StableStone', VP, S.I.CACHE, tuple(f'w{i}' for i in range(len(S.SS))), gain=(.70, .69, .68), rough=(.88, .94), bump=.8, dist=.0016) if HI_ else None
    P_('Stall', 'PadA', lambda h: S.pad('PadA', 0, (-PX, YF), .236, .215, .155, h, MP, VP, 1), [about((0, (YF + YB) / 2, 0), rot('z', 180))], ext=.022); P_('Stall', 'PadB', lambda h: S.pad('PadB', 1, (PX, YF), .240, .210, .150, h, MP, VP, 2), [about((0, (YF + YB) / 2, 0), rot('z', 180))], ext=.022)
    MH = JP.img_mat('GD_StableHay', os.path.join(S.HI, 'HY.png'), (1.22, 1.06, .77), (.92, .97), .7, .0016, spec=.08) if HI_ else None; [P_('Stall', n, lambda h, k=k: S.heap(k, h, MH), ext=.030) for k, n in enumerate(('HeapL', 'HeapR'))]; B.lap('stall')

# ---------- 茅草 ----------
TO = {'TF': (.545, .498, .428), 'TT': (.292, .184, .082), 'TB': (.358, .256, .150), 'TG': (.470, .359, .242), 'TC': (.365, .281, .194)}
def tone(n, to=None, k=.75):
    """幾張草的圖一張偏灰、一張偏橘，中位色拉到差不多。"""
    S.straw_pic(n); a, m = S.pic(n, True); q = np.median(a[m][::97], 0); return tuple((np.array(to or TO[n[:2]]) / q) ** k * 1.06)
def tmat(n, g=1., **k):
    """g＝對比（中位色不變，暗的更暗、亮的更亮）。"""
    if not HI_: return None
    t = np.array(tone(n, **k)); a, m = S.pic(n, True); t /= (np.median(a[m][::97], 0) ** 2.2) ** (g - 1); return JP.img_mat('GD_St' + n, S.straw_pic(n), tuple(t), (.92, .97), .7, .0014, spec=.08, gamma=g)
if on('thatch'):
    for s_, n, k, win in (('L', 'TF1', True, (0, 1484, 0, 760)), ('R', 'TF2', False, (53, 1536, 0, 760))): P_('Thatch', 'Hood' + s_, lambda h, n=n, k=k, win=win, s_=s_: S.sheet('Hood' + s_, n, win, S.front3(k), 640., h, tmat(n) if h else None, tol=3.0, cell=120, rows=(40, 95, 150, 205, 260, 330, 420, 540)), [tr(0, .058, -.030) @ MIRX], cut={0: [((0, -1.612, 0), (0, 1., 0))]}, dn=1.2, ext=.045, rd=(.5, .2))      # 第二層只到屋脊竹竿底下
    for s_, n, k, win in (('R', 'TB1', True, (0, 1511, 388, 800)), ('L', 'TB2', False, (23, 1536, 388, 800))): P_('Thatch', 'Eave' + s_, lambda h, n=n, k=k, win=win, s_=s_: S.sheet('Eave' + s_, n, win, S.back3(k), 660., h, tmat(n, 1.28) if h else None, tol=3.0, cell=120, rows=(60, 105, 150, 200, 260)), [tr(0, -.050, -.028) @ MIRX, S.curt(False, s_ == 'R'), S.curt(True, s_ == 'L')], ext=.045, rd=(.5, .2))
    P_('Thatch', 'GableR', lambda h: S.sheet('GableR', 'TG', (0, 1536, 0, 741), S.gable3, 382., h, tmat('TG') if h else None, tol=2.2, cell=80, h=2.6, rows=(60, 140, 220)), [MIRX, S.fan(24, .11, False), S.fan(21, -.05, True)], ext=.040, rd=(.5, .2), dn=1.05)
    LT = 1.312; mt = lambda: tmat('TT', 1.55); half = about((.985, 0, 0), np.diag([-1., 1, 1])); dv = np.array((0, LT * 1 / math.hypot(1, SL), -SL * LT / math.hypot(1, SL)))
    P_('Thatch', 'Top', lambda h: S.top('Top', 'TT', 0., 1.97, 0., (6, 1530, 0, 1023), h, mt() if h else None), [MIRX @ half, S.rise(tr(*dv) @ half), S.rise(tr(*dv) @ MIRX), S.rise(tr(*(2 * dv))), S.rise(MIRX @ half @ tr(*(2 * dv)))], cut={3: [((0, 1.60, 0), (0, 1., 0))], 4: [((0, 1.60, 0), (0, 1., 0))]}, ext=.032, dn=.85, full=True, ao=False, rd=(.4, .12))      # 接觸陰影只算自己：六個位置共用一張，前簷和竹竿的影子印上去會變成沒來由的黑帶
    c_ = 1 / math.hypot(1, SL); O = np.array((1.97, -1.72, float(zt(-1.72)) - .110)); U_, W_ = np.array((-1., 0, 0)), np.array((0, c_, -SL * c_)); LU, LV = 1.97, 1.18
    def tile(i, j): m = np.eye(4); u = 1 - 2 * (i % 2); M3 = np.eye(3) - (1 - u) * np.outer(U_, U_); m[:3, :3] = M3; m[:3, 3] = O + U_ * LU * (i + (i % 2)) + W_ * LV * j - M3 @ O; return m
    P_('Thatch', 'Under', lambda h: I.panel('Under', 'TV', O, U_, W_, LU, LV, (6, 1530, 1020, 4), hi=h, mat=tmat('TV', to=(.570, .420, .240), k=1.) if h else None, h=.0045, amp=.8), [tile(i, j) for j in range(3) for i in range(2) if i or j], ext=.020, dn=.70, rd=(1, 1), full=True, ao=False)
    # 草束：頭埋進草裡、中段慢慢浮出來，只用來打破平整的地方
    CL = [[] for _ in range(16)]; ST = [[] for _ in range(4)]; J = lambda a: rs.uniform(-a, a); lv_ = lambda: int(rs.choice([0, 1, 2], p=(.45, .33, .22)))
    GOLD = sorted(range(16), key=lambda k: -S.golden(k)); GOLD, GREY = GOLD[:8], GOLD[8:]                                # 後面、兩側、屋面的草偏黃，前簷偏灰，照參考圖
    def add(P, D0, D1, W_, sl, pk=GOLD): CL[int(rs.choice(pk))].append(S.hang(P, D0, D1, W_, (1 if rs.random() < .5 else -1) * rs.uniform(.75, 1.10), sl, L=.44 / .9 * 1., lod=lv_()))
    def whisk(P, d, up, s_): d = nz(d); w = nz(np.cross(up, d)); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = d * s_, w * s_, np.cross(d, w) * s_, P; e = np.array(P) + d * .24 * s_; m[:3, 3] += S.fit(e) - e; ST[int(rs.integers(4))].append(m)      # 一根岔出來的草
    YZ = lambda x, v: np.array((x, v[0], v[1])); bend = lambda x, y, lim, sg: y + sg * .42 * max(0, abs(x) - lim) ** 1.35
    for C_, bk, rows, lim in ((FP, False, ((8, .19, .80), (10, .32, .84)), 1.72), (BP, True, ((10, .10, .70),), 1.75)):
        for n_, s0, sl in rows:
            for i in range(n_): x = -1.76 + 3.52 * (i + .5 + J(.46)) / n_; t_ = s0 + J(.05); p, T0, N0 = S.edge(C_, t_, bk); _, T1, N1 = S.edge(C_, t_ + .34, bk); p = p - N0 * .019; add((x, bend(x, p[0], lim, -1 if bk else 1), p[1]), YZ(J(.10), T0 + .165 * N0), YZ(J(.14) + .10 * x, T1 + .08 * N1), nz((-1 if bk else 1, J(.08), J(.16))), sl * rs.uniform(.86, 1.12), GOLD if bk else GREY)
        for i in range(46): x = -2.02 + 4.04 * (i + .5 + J(.5)) / 46; t_ = rs.uniform(*((.30, .50) if not bk else (.12, .24))); p, T0, N0 = S.edge(C_, t_, bk); whisk((x, bend(x, p[0], lim, -1 if bk else 1), p[1]), YZ(J(.45) + .16 * x, T0 + rs.uniform(.05, .45) * N0), YZ(0, N0), rs.uniform(.7, 1.35))
    for sg in (1, -1):                                                                      # 兩側
        for i in range(11): y = -1.36 + 2.66 * (i + .5 + J(.45)) / 11; d = rs.uniform(.0, .05); add((sg * (1.885 + .62 * d), y, float(zt(y)) + .026 - d), nz((sg * .72, .30 + J(.12), -.42)), nz((sg * (.42 + J(.12)), .34 + J(.15), -.82)), nz((J(.12), sg, -.22)), .60 * rs.uniform(.8, 1.15))
        for i in range(50): y = -1.80 + 3.55 * (i + .5 + J(.5)) / 50; d = rs.uniform(.05, .16); whisk((sg * (1.905 + .62 * d), y, float(zt(y)) + .03 - d), (sg * rs.uniform(.3, 1.), .30 + J(.45), -rs.uniform(.2, .9)), (sg * .7, 0, .7), rs.uniform(.6, 1.1))
    for v in (1.05, 1.70, 2.30, 2.85):                                                      # 屋面
        for i in range(3): x = -1.8 + 3.6 * (i + .5 + J(.5)) / 3; w = v + J(.12); y = -1.62 + w * c_; add((x, y, float(zt(y)) - .008), nz((J(.10), 1, -SL + .085)), nz((J(.16), 1, -SL - .02)), nz((-1, J(.12), J(.05))), .58 * rs.uniform(.8, 1.15))
    mc = {(n, g): tmat(n, to=None if g else tuple(.93 * q for q in TO['TF']), k=.95) for n in ('TC1', 'TC2') for g in (True, False)} if HI_ else {}      # 一半偏金（後面、兩側、屋面），一半跟前簷同色
    for k in range(16): P_('Thatch', f'Clump{k:02d}', lambda h, k=k: S.clump(k, h, mc.get(('TC1' if k < 8 else 'TC2', k in GOLD))), CL[k], first=False, ao=False, ext=.014, dn=1.3, occ=False, lod=lambda q, k=k: S.clump(k, False, None, tol=12., thin=2) if q < 2 else None)
    B.lap('thatch')

# ---------- 竹竿、草繩 ----------
XF = lambda s: np.interp(s, (.068, .444), (1., 0)); FX = np.array([(-1.705, -.765, .030, .837, 1.77), (-1.812, -.80, .030, .899, 1.861)]); BX_ = np.array([(-1.667, -.803, .006, .815, 1.706), (-1.896, -.904, .006, .876, 1.908)])
bar_c = lambda y: np.array((0, y, float(zt(y)) + .024)); F2, F3 = (np.array((0, float(FP(s)[0]) - .030, float(FP(s)[1]) + .010)) for s in (.265, .465)); BARS = [(F3, 2.19), (F2, 2.13), (bar_c(YH[0]) + (0, 0, .024), 2.05), (bar_c(YH[1]), 2.07), (bar_c(YH[2]), 2.12), (bar_c(YH[3]), 2.17), (bar_c(YH[4]), 2.21)]
if on('poles'):
    VC = S.bamboo_slot() if HI_ else None; MC = PP.node_mat('GD_StableBamboo', VC, S.I.CACHE, ('w0',), gain=(0.980, 0.884, 0.744), rough=(.74, .90), bump=.6, dist=.0010) if HI_ else None; CU, HO = [[] for _ in range(4)], []
    def cane(a, b, r=1., n=None):
        """一根長竹竿：一節一節接，粗細從頭到尾慢慢變。"""
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); d = (b - a) / L; n = n or max(1, round(L / .54)); c = np.r_[0, np.cumsum(rs.uniform(.86, 1.14, n))]; c = c / c[-1] * L; f = rs.random() < .5; k0 = int(rs.integers(4))
        for i in range(n):
            q = r * (1.06 - .12 * (i / max(1, n - 1) if f else 1 - i / max(1, n - 1))); m = frame(a + d * c[i], d); m[:3, 0] *= q; m[:3, 1] *= q; m[:3, 2] *= (c[i + 1] - c[i]) / .52; CU[(k0 + i) % 4].append(m @ about((0, 0, 0), rot('z', rs.uniform(-70, 70))))
        for p, e, i in ((a, d, 0), (b, -d, n - 1)): q = r * (1.06 - .12 * (i / max(1, n - 1) if f else 1 - i / max(1, n - 1))); m = frame(p - e * .0075, -e); HO.append(m @ about((0, 0, 0), rot('x', -90)) @ np.diag([q, q, q, 1.]))
    for c, hx in BARS: t = J(.004) if on('thatch') else 0.; cane(c + (-hx, 0, t), c + (hx - .02, 0, -t))
    for sg in (-1, 1): ya, yb = -1.810, 1.830; cane((sg * 1.985, ya, float(zt(ya)) + .087), (sg * 1.985, yb, float(zt(yb)) + .087), .98)
    for x in FX[1]: p = np.array((x, F3[1] - .036, F3[2] - .062)); cane(p, p + (0, .30, .02), 1.0, 1)
    for x in BX_[1]: y = YH[4] + .125; p = np.array((x, y, float(zt(y)) - .030)); cane(p, p + (0, -.34, .34 * SL), 1.0, 1)
    ok = lambda m: m if np.linalg.det(m[:3, :3]) > 0 else m @ MIRX
    for k in range(4): r_ = P_('Thatch', f'Culm{k}', lambda h, k=k: S.culm(k, h, VC, MC), [ok(m) @ np.linalg.inv(ok(CU[k][0])) for m in CU[k][1:]], dn=1.0, ext=.006, rd=(.62, .25)); [B.move(x, ok(CU[k][0])) for x in (r_['hi'], r_['lo']) if x]
    r_ = P_('Thatch', 'Hole', lambda h: S.hole(h, VC, MC), [ok(m) @ np.linalg.inv(ok(HO[0])) for m in HO[1:]], ext=.008, rd=(1, .5)); [B.move(x, ok(HO[0])) for x in (r_['hi'], r_['lo']) if x]; B.lap('poles')
ROPES = []; ROPE = CP.rope_mat((1.14, 1.01, .84), 'GD_StableRope', 1.0)
def cord(n, P, rad, nu=4, step=None):
    P = np.array(P, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; o = SM.cord('GD21_Rope' + n, [tuple(p) for p in P], rad, ROPE, nu, step or L[-1] / max(1, round(L[-1] / .024))); u = o.data.uv_layers['GUV'].data; g = np.empty(len(u) * 2, np.float32); u.foreach_get('uv', g); g = g.reshape(-1, 2); g[:, 1] *= CP.RR / rad; u.foreach_set('uv', g.ravel()); ROPES.append(o)
def coil(n, c, u, v, w, a, b, turns, pitch, rad, ph=0., nn=13): t = np.linspace(0, turns * 2 * PI, int(turns * nn) + 1) + ph; c, u, v, w = (np.array(q, float) for q in (c, u, v, w)); cord(n, c + u * (a * np.cos(t))[:, None] + v * (b * np.sin(t))[:, None] + w * ((t - t.mean()) / (2 * PI) * pitch)[:, None], rad)
if on('ropes'):
    R0 = .0104; RB = .033 + R0 * .8; col = lambda j, i: FX[1][j] + (FX[0][j] - FX[1][j]) * (i / 2) if i <= 2 else BX_[0][j] + (BX_[1][j] - BX_[0][j]) * (i - 3) / 3
    for j in range(5):
        for i, (c, _) in enumerate(BARS):
            x = col(j, i); p = np.array((x, c[1], c[2])); up = nz((0, -1., .25)) if i < 2 else nz((0, SL, 1.)); al = nz(np.cross(up, X_))                # up＝離開草面、al＝順著草面
            for k_, sg in enumerate((-1, 1)): w = nz(np.array(X_) + .46 * sg * al); u = nz(al - .46 * sg * np.array(X_)); coil('Tie', p + np.array(X_) * J(.004), u, up, w, (RB + k_ * R0 * 1.1) * 1.12, RB + k_ * R0 * 1.1, 2.55, .0225, R0, ph=.4 + rs.uniform(0, .5), nn=10)
            if i:                                                                          # 三股繩子順著草面拉到上一根
                c1 = BARS[i - 1][0]; q = np.array((col(j, i - 1), c1[1], c1[2])); t = np.linspace(0, 1, 5 if i < 4 else 8); base = q + (p - q) * t[:, None]
                if i <= 2: s_ = np.interp(t, (0, 1), ((.465, .265)[i - 1], (.265, .060)[i - 1])); yy, zz = FP(s_); base[:, 1], base[:, 2] = yy - .014, zz + .006
                else: base[:, 2] = zt(base[:, 1]) + .017
                for k_, sg in enumerate((-1, 0, 1)): b_ = base + np.array(X_) * (sg * .0185 + .004 * np.sin(t * PI * 2 + j + k_ * 2))[:, None] + up * (.004 if sg == 0 else 0.); b_[0] = q + np.array(X_) * sg * .020; b_[-1] = p + np.array(X_) * sg * .020; cord('Run', b_, R0 * .96, 4, .07)
    for sg in (-1, 1):
        for y in YH: c = np.array((sg * 1.985, y, float(zt(y)) + .024 + .031)); d = nz((0, 1., -SL)); coil('Tie', c, X_, np.cross(d, X_) * -1, d, .046, .080, 3.1, .0230, R0 * 1.08, ph=.6, nn=11)
    B.lap('ropes')

# ---------- 地面、散草 ----------
if on('ground'):
    S.ground_pic(); mg = JP.img_mat('GD_StGround', os.path.join(S.HI, 'GA.png'), (1.62, 1.60, 1.50), (.90, .97), .8, .0016, spec=.12) if HI_ else None; P_('Ground', 'Ground', lambda h: S.ground(h, mg), ext=.035, rd=(.5, .16), dn=1.)
    if not on('thatch'): ST = [[] for _ in range(4)]
    def drop(p, a, tilt, s, w=1.): ST[int(rs.integers(4))].append((tr(*p) @ about((0, 0, 0), rot('z', a) @ rot('y', tilt) @ rot('x', rs.uniform(-20, 20)) @ np.diag([s, s * w, s * w]))))      # w＝寬一點
    e_ = np.stack([rs.uniform(-1.98, 1.98, 620), rs.triangular(-1.68, -.1, 1.45, 620)], 1); z_ = S.ground_z(e_[:, :1], e_[:, 1:], np.zeros((len(e_), 1)))[0][:, 0]; [drop((x, y, z + .010 + rs.uniform(0, .012)), rs.uniform(0, 360), rs.uniform(-5, 2), rs.uniform(.60, 1.20)) for (x, y), z in zip(e_, z_)]
    e_ = np.stack([rs.uniform(-2.15, 2.15, 2600), rs.uniform(-1.92, 1.62, 2600)], 1); d_ = S.ground_z(e_[:, :1], e_[:, 1:], np.zeros((len(e_), 1)))[1][:, 0]; [drop((x, y, .005 + rs.uniform(0, .004)), rs.uniform(0, 360), rs.uniform(-1, 1), rs.uniform(.55, 1.05)) for x, y in e_[(d_ < .04) & (d_ > -.15)][:130]]      # 踩到外面的散草，讓地面的邊不像一塊墊子
    n_ = 2600; k_, x0, y0, th, q_ = rs.integers(0, 2, n_), rs.uniform(S.TX0 + .05, S.TX1 - .05, n_), rs.uniform(S.TY0 + .03, S.TY1 - .03, n_), rs.uniform(0, 2 * PI, n_), rs.uniform(.42, 1.0, n_); L_ = .24 * q_; x1, y1 = x0 + np.cos(th) * L_, y0 + np.sin(th) * L_; hz = lambda x, y: np.where(k_, *(S.heap_z(k, np.clip(x, S.TX0 + .02, S.TX1 - .02), np.clip(y, S.TY0 + .012, S.TY1 - .012))[0] for k in (1, 0)))      # 草堆上的散草：貼著草堆的表面，草尖往外翹一點，邊緣才不會像一塊麵包
    z0, z1 = hz(x0, y0), hz(x1, y1); pt = np.arctan2(z1 - z0, L_) + np.radians(rs.uniform(-1, 19, n_)); in_ = (x1 > S.TX0 + .03) & (x1 < S.TX1 - .03) & (y1 > S.TY0 + .02) & (y1 < S.TY1 - .02); ok_ = np.flatnonzero(in_ | (np.minimum(z0, z0 + L_ * np.sin(pt)) > S.TZ1 + .012))[:620]
    for i in ok_: sg = 1 if k_[i] else -1; drop((sg * x0[i], y0[i], z0[i] + .004), math.degrees(math.atan2(math.sin(th[i]), sg * math.cos(th[i]))), -math.degrees(pt[i]), q_[i], 1.7)
    ms = JP.img_mat('GD_StStraw', S.straw_pic('TC1'), (.86, .78, .58), (.9, .95), .6, .001, spec=.1) if HI_ else None
    for k in range(4): P_('Ground', f'Straw{k}', lambda h, k=k: S.straw(k, h, ms), ST[k], first=False, ao=False, ext=.006, dn=1.2, rd=(1, 0))
    B.lap('ground')

COLS_ = [((x - .13, y - .13, 0), (x + .13, y + .13, z)) for x in (-PX, PX) for y, z in ((YF, 2.35), (YB, 1.66))] + [((s_ * PX - .06, YF + .13, 0), (s_ * PX + .06, YB - .13, .95)) for s_ in (-1, 1)] + [((-.05, -.62, 0), (.10, S.TY0, 1.05)), ((-PX + .13, S.TY0 - .02, 0), (PX - .13, YB + .17, 1.18))]
COLS_ += [((-2.28, a, float(zt(b)) - .17), (2.28, b, float(zt(a)) + .06)) for a, b in ((-1.88, -.70), (-.70, .55), (.55, 1.84))]      # 屋頂分三段，貼著斜面（鏡頭、投射物）
SOCK_ = [('Socket_StallL', (-.95, -.25, .03)), ('Socket_StallR', (.95, -.25, .03)), ('Socket_Trough', (0, (S.TY0 + S.TY1) / 2, S.TZ1 + .15)), ('Socket_Tack', (PX, YF - .16, 1.62))]
if BUILD:
    info = dict(name_zh='路邊客棧馬棚 GD21', work_pack='docs/execution/2026-12-21/B-102h-josh.md', placement='⑨ 路邊小客棧西側（擺放由核心組做）', note='開放木架馬棚：四根老圓木柱墊在扁石上，有縱溝、裂縫、樹節，柱腳被泥水泡黑；單坡厚茅草頂前高後低，前簷翻下來一大片，四邊草尖參差；五根曬灰的老竹竿橫壓、兩根順坡、前簷再兩根，草繩一結一結綁住；正面全開，中間一道隔欄分兩格，兩側各三根橫木，後面兩根；靠後兩段長木板草料槽堆滿乾草；地上鋪滿一層乾草，靠外緣才變薄、露出泥。沒有馬。', reference='art/references/GD21/（設計圖 A2_I1 的客棧側棚＋Codex image_gen 的三視圖和放大圖 hi/；選用與理由見 prompt.txt）',
                method='照放大參考圖做（art/source/a2-road-b/gd_stable.py＋stable_photo.py）：圓木、槽、石頭四面各投影一張圖，同一張圖當顏色和高低；草簷照圖上每一根草尖的輪廓剪成網格再彎到位；重複的零件只做幾種、共用貼圖；烘到低模（parts_bake.py）', double_sided='茅草要雙面（Unity：Thatch 材質 Render Face = Both）', origin_note='原點＝外框底部中心，z = 0 在地面；正面（馬進出）朝 Blender −Y（Unity −Z）')
    B.run(SID, VER, [('Logs', 2048), ('Stall', 2048), ('Thatch', 2048), ('Ground', 2048)], info, COLS_, SOCK_, (ROPES, 'Thatch'), ROPE, {'size': (4.72, 3.92, 2.75), 'materials': 4, 'ctol': .02, 'tol': .05}, only=GO)

# ---------- 量尺寸、試拍 ----------
if look:
    ALL = [q for r in B.REG for q in B.every(r, 'lo' if low else 'hi')] + ROPES; bpy.context.view_layer.update(); lo_, hi_ = np.full(3, 9e9), np.full(3, -9e9); cnt = collections.Counter()
    for x in ALL: a = B.co(x); lo_, hi_ = np.minimum(lo_, a.min(0)), np.maximum(hi_, a.max(0)); cnt[x.name.split('.')[0]] += B.tris(x)
    print('GD SIZE', SID, (hi_ - lo_).round(3), lo_.round(3), hi_.round(3), 'SUM', sum(cnt.values()), dict(cnt), flush=True); os.makedirs(look, exist_ok=True); tag = arg('tag', 'r1')
    print('朝向', {r['n']: tuple(np.round(np.average([p.normal[:] for p in r['lo'].data.polygons], 0, [p.area for p in r['lo'].data.polygons]), 2)) for r in B.REG if r['lo'] and r['n'][:3] in ('Hoo', 'Eav', 'Gab', 'Top', 'Und', 'Gro', 'Hea', 'Clu', 'Str')}, flush=True)
    if low:
        for g in dict.fromkeys(r['g'] for r in B.REG): A = {r['n']: sum(p.area for p in r['lo'].data.polygons) * r['dn'] ** 2 for r in B.REG if r['g'] == g}; t = sum(A.values()); print('AREA', g, round(t, 2), '2048 時每公尺', round(2048 * math.sqrt(.75 / t)), {k: round(v, 2) for k, v in sorted(A.items(), key=lambda q: -q[1])[:12]}, flush=True)
    if low or 'clay' in AV: Q.clay()
    Q.stage(wall=False, samples=int(arg('samples', 24)), sun=tuple(map(float, arg('sun', '46,10,-32').split(',')))); bpy.data.objects['REF_Ground'].scale = (3, 3, 1); sh = arg('shots'); D_ = 15.; ln = lambda px, w: 36 * D_ * px / w; up = .0; big = (1536, 1024)
    SH = [('front', (0, -D_, 1.38 + up), (0, 0, 1.38), ln(318, 1536), big), ('side', (D_, 0, 1.38 + up), (0, 0, 1.38), ln(352, 1536), big), ('back', (0, D_, 1.38 + up), (0, 0, 1.38), ln(318, 1536), big), ('hero', (4.6, -5.6, 1.75), (.1, 0, 1.28), 34, (1500, 1050)), ('back34', (-5.2, 5.4, 2.5), (0, 0, 1.3), 36, (1500, 1050)), ('eye', (-1.3, -4.8, 1.65), (.2, 0, 1.45), 28, (1500, 1050)), ('hood', (1.2, -4.0, 1.9), (.7, -1.6, 2.2), 40, (1400, 900)), ('corner', (3.7, -3.4, 1.9), (1.8, -1.2, 2.1), 40, (1400, 1050)), ('cornerf', (-2.05, -5.2, 2.15), (-2.0, -1.6, 2.45), 105, (1200, 900)), ('cornerl', (-4.6, -2.1, 2.2), (-2.0, -1.45, 2.42), 80, (1200, 900)), ('cornerr', (2.05, -5.2, 2.15), (2.0, -1.6, 2.45), 105, (1200, 900)), ('post', (-2.9, -3.0, 1.2), (-1.85, -1.35, .95), 38, (1050, 1400)), ('bin', (.6, -1.5, 1.45), (.55, 1.0, .62), 26, (1400, 1000)), ('under', (-.9, -2.3, 1.15), (.5, .8, 2.15), 24, (1400, 1000)), ('roof', (3.4, 4.2, 4.6), (.2, .1, 2.1), 40, (1400, 1050)), ('floor', (.9, -3.6, 1.7), (.3, -.4, .05), 30, (1400, 1000)), ('gable', (5.2, .2, 1.7), (1.9, .2, 1.9), 38, (1500, 900))]
    for n, a, b, l, r_ in SH:
        if (n in sh.split(',')) if sh else n in ('front', 'side', 'back', 'hero'): Q.shoot(os.path.join(look, f'{SID}_{n}_{tag}.png'), a, b, l, r_)
    B.lap('done')
